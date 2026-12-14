"""Thin client for the Eurostat dissemination API (SDMX 2.1, SDMX-JSON).

The module intentionally depends only on the Python standard library and
``requests`` so that the download stage remains independent from the analysis
stack.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional
from urllib.parse import quote

import requests

from . import config


class EurostatError(RuntimeError):
    """Raised when the Eurostat API returns an unexpected response."""


class RateLimitError(EurostatError):
    """Raised on HTTP 429 responses; the pipeline must stop, not retry."""


@dataclass
class FetchResult:
    records: List[Dict[str, object]]
    updated: str
    dataset_label: str
    n_observations: int
    n_flags: int


def _build_url(filters: Dict[str, Optional[str]], start: str, end: str) -> str:
    # Dimension order fixed by the dataset structure.
    order = ["freq", "statinfo", "leg_form", "farmtype", "so_eur", "uaarea",
             "unit", "geo"]
    parts = []
    for dim in order:
        value = filters.get(dim)
        parts.append(quote(str(value)) if value else "")
    key = ".".join(parts)
    return (
        f"{config.API_ROOT}/data/{config.DATASET}/{key}"
        f"?startPeriod={start}&endPeriod={end}&format=json"
    )


def fetch(filters: Dict[str, Optional[str]], start: str = "2010",
          end: str = "2023", timeout: int = 120,
          attempts: int = 2) -> FetchResult:
    """Download one SDMX-JSON payload and decode it into flat records.

    A single transient failure is retried once. HTTP 429 raises
    :class:`RateLimitError` immediately (no retry loop).
    """
    url = _build_url(filters, start, end)
    last_error: Optional[Exception] = None
    for attempt in range(1, attempts + 1):
        response = requests.get(url, timeout=timeout,
                                headers={"Accept": "application/json"})
        if response.status_code == 429:
            raise RateLimitError("Eurostat returned HTTP 429 (rate limit).")
        if response.status_code == 200:
            payload = response.json()
            return _decode(payload)
        last_error = EurostatError(
            f"Eurostat HTTP {response.status_code}: {response.text[:400]}"
        )
        if attempt < attempts:
            time.sleep(2)
    raise last_error  # type: ignore[misc]


def _decode(payload: dict) -> FetchResult:
    if "value" not in payload:
        raise EurostatError("Response contains no observations.")

    dim_ids: List[str] = payload["id"]
    sizes: List[int] = payload["size"]
    dimensions = payload["dimension"]
    codes: List[List[str]] = [
        list(dimensions[d]["category"]["index"].keys()) for d in dim_ids
    ]

    # Flat index -> multi-index (row-major, last dimension varies fastest).
    strides = [1] * len(sizes)
    for i in range(len(sizes) - 2, -1, -1):
        strides[i] = strides[i + 1] * sizes[i + 1]

    # Observation flags, when present (attribute id contains OBS_FLAG).
    flags: Dict[int, str] = {}
    attributes = payload.get("attribute") or {}
    for attr_id, attr in attributes.items():
        if "OBS" not in attr_id.upper():
            continue
        values = attr.get("value") or {}
        if not isinstance(values, dict):
            continue
        for obs_index, flag_code in values.items():
            try:
                flags[int(obs_index)] = str(flag_code)
            except (TypeError, ValueError):
                continue

    records: List[Dict[str, object]] = []
    for obs_index, raw_value in payload["value"].items():
        idx = int(obs_index)
        coordinates = {}
        remainder = idx
        for dim, size, stride in zip(dim_ids, sizes, strides):
            position = (remainder // stride) % size
            coordinates[dim] = codes[dim_ids.index(dim)][position]
        records.append({
            "geo": coordinates.get("geo"),
            "time": coordinates.get("time"),
            "unit": coordinates.get("unit"),
            "leg_form": coordinates.get("leg_form"),
            "so_eur": coordinates.get("so_eur"),
            "farmtype": coordinates.get("farmtype"),
            "statinfo": coordinates.get("statinfo"),
            "uaarea": coordinates.get("uaarea"),
            "value": raw_value,
            "flag": flags.get(idx, ""),
        })

    return FetchResult(
        records=records,
        updated=payload.get("updated", ""),
        dataset_label=payload.get("label", config.DATASET_LABEL),
        n_observations=len(records),
        n_flags=sum(1 for r in records if r["flag"]),
    )


def save_raw(payload_records: Iterable[Dict[str, object]], path: Path) -> None:
    """Persist decoded records as JSON so the raw layer stays self-describing."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(list(payload_records), handle, ensure_ascii=False, indent=1)
