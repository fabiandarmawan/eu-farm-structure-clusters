"""Stage 3a: download Farm Structure Survey data from the Eurostat API.

Raw payloads are written once to ``data/raw/`` and treated as read-only.
Re-running the module does not overwrite existing raw files; it re-uses them
and rebuilds the combined long-format CSV instead.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import re
from pathlib import Path
from typing import Dict, List

from . import config, eurostat_api
from .logging_utils import log_event

ACCESS_DATE = dt.date.today().isoformat()
NUTS2_PATTERN = re.compile(r"^[A-Z]{2}[A-Z0-9]{2}$")
LONG_CSV = config.RAW_DIR / "farm_structure_raw_v1.csv"
ACCESS_LOG = config.RAW_DIR / "access_log_v1.json"
LONG_COLUMNS = ["query", "geo", "time", "unit", "leg_form", "so_eur",
                "farmtype", "statinfo", "uaarea", "value", "flag"]


def discover_regions() -> List[str]:
    """Return every EU-27 NUTS 2 region code that reports holdings data."""
    filters = {
        "freq": "A", "statinfo": "TOTAL", "leg_form": "TOTAL",
        "farmtype": "TOTAL", "so_eur": "TOTAL", "uaarea": "TOTAL",
        "unit": "HLD", "geo": None,
    }
    result = eurostat_api.fetch(filters)
    codes = sorted({str(r["geo"]) for r in result.records if r["geo"]})
    regions = [
        code for code in codes
        if NUTS2_PATTERN.match(code)
        and code[:2] in config.EU27
        and not code[2:].startswith(("X", "Z"))
    ]
    log_event(
        "download.discover_regions",
        detail=(f"{len(codes)} geo codes returned, {len(regions)} kept as EU-27 "
                f"NUTS 2 regions"),
    )
    return regions


def run() -> Dict[str, int]:
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    regions = discover_regions()
    if not regions:
        raise eurostat_api.EurostatError("No NUTS 2 regions discovered.")

    summary: Dict[str, int] = {"regions": len(regions)}
    access_entries = []

    rows: List[Dict[str, object]] = []
    for query_name, spec in config.QUERIES.items():
        filters = dict(spec["filters"])
        filters["geo"] = "+".join(regions)
        raw_path = config.RAW_DIR / f"ef_m_farmleg_{query_name}_{ACCESS_DATE}.json"

        if raw_path.exists():
            with raw_path.open("r", encoding="utf-8") as handle:
                records = json.load(handle)
            log_event("download.reuse_raw",
                      detail=f"{raw_path.name}: {len(records)} records reused")
        else:
            result = eurostat_api.fetch(filters)
            eurostat_api.save_raw(result.records, raw_path)
            records = result.records
            access_entries.append({
                "query": query_name,
                "file": raw_path.name,
                "url": eurostat_api._build_url(filters, "2010", "2023"),
                "observations": result.n_observations,
                "flagged_observations": result.n_flags,
                "dataset_updated": result.updated,
                "accessed": dt.datetime.now().isoformat(timespec="seconds"),
            })
            log_event("download.fetch",
                      detail=(f"{query_name}: {result.n_observations} "
                              f"observations, {result.n_flags} flagged"))

        for record in records:
            row = dict(record)
            row["query"] = query_name
            rows.append(row)
        summary[query_name] = len(records)

    with LONG_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=LONG_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in LONG_COLUMNS})

    if access_entries:
        previous = []
        if ACCESS_LOG.exists():
            with ACCESS_LOG.open("r", encoding="utf-8") as handle:
                previous = json.load(handle)
        with ACCESS_LOG.open("w", encoding="utf-8") as handle:
            json.dump(previous + access_entries, handle, indent=1,
                      ensure_ascii=False)

    summary["rows"] = len(rows)
    log_event("download.complete",
              detail=(f"{len(rows)} rows written to {LONG_CSV.name} for "
                      f"{len(regions)} regions"))
    return summary


if __name__ == "__main__":
    print(run())
