"""Stage 3b: clean the raw long-format extract and derive the analysis table.

Rules implemented here (each one is written to docs/CHANGE_LOG.md):
* raw files are never modified;
* observations are pivoted from long to wide (one row per region and survey
  year) without dropping any observation;
* Eurostat status flags are retained as textual columns, values are kept;
* derived indicators are computed with explicit zero-division protection;
* an internal consistency check compares the legal-form total with the sum of
  its components.

The module depends on the standard library only, so cleaning remains
reproducible even when no third-party analysis package is installed.
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests

from . import config
from .logging_utils import change_log, log_event

RAW_CSV = config.RAW_DIR / "farm_structure_raw_v1.csv"
GEO_LABELS_JSON = config.RAW_DIR / "geo_labels_v1.json"
CLEAN_CSV = config.PROCESSED_DIR / f"farm_structure_clean_{config.CLEAN_VERSION}.csv"
QUALITY_CSV = config.PROCESSED_DIR / "data_quality_summary_v1.csv"

COUNTRY_NAMES = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus",
    "CZ": "Czechia", "DE": "Germany", "DK": "Denmark", "EE": "Estonia",
    "EL": "Greece", "ES": "Spain", "FI": "Finland", "FR": "France",
    "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IT": "Italy",
    "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia", "MT": "Malta",
    "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania",
    "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia",
}

INDICATORS = [
    "n_farms", "uaa_ha", "so_eur_total", "awu", "lsu",
    "n_natural_person_holdings", "n_legal_person_holdings",
    "n_group_holdings", "n_common_land_units", "n_large_farms_ge100k",
]
DERIVED = [
    "avg_farm_size_ha", "so_per_farm_eur", "so_per_ha_eur",
    "family_farm_share_pct", "large_farm_share_pct", "awu_per_farm",
    "lsu_per_ha",
]
OUT_COLUMNS = (
    ["geo", "region_name", "country_code", "country_name", "time"]
    + INDICATORS + DERIVED
    + ["flag_any", "n_flagged_observations"]
)


def load_geo_labels() -> Dict[str, str]:
    """Return NUTS code -> English label, cached in data/raw/."""
    if GEO_LABELS_JSON.exists():
        with GEO_LABELS_JSON.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    url = f"{config.API_ROOT}/codelist/ESTAT/GEO/latest?format=json"
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    labels = response.json()["category"]["label"]
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    with GEO_LABELS_JSON.open("w", encoding="utf-8") as handle:
        json.dump(labels, handle, ensure_ascii=False, indent=1)
    return labels


def _to_float(value: str) -> Optional[float]:
    if value is None:
        return None
    text = str(value).strip()
    if text.lower() in config.MISSING_MARKERS:
        return None
    # Values exported in tabular form may carry a trailing flag, e.g. "123 p".
    head = text.split()[0] if text.split() else text
    try:
        return float(head.replace(" ", ""))
    except ValueError:
        return None


def _safe_ratio(numerator: Optional[float],
                denominator: Optional[float]) -> Optional[float]:
    if numerator is None or denominator in (None, 0):
        return None
    return numerator / denominator


def read_raw() -> Tuple[List[Dict[str, str]], Dict[str, int]]:
    if not RAW_CSV.exists():
        raise FileNotFoundError(
            f"Raw extract missing: {RAW_CSV}. Run src.download first."
        )
    with RAW_CSV.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    counts = defaultdict(int)
    for row in rows:
        counts[row["query"]] += 1
    return rows, dict(counts)


def pivot_long_to_wide(rows: List[Dict[str, str]]) -> List[Dict[str, object]]:
    """Pivot observations into one record per (geo, time)."""
    table: Dict[Tuple[str, str], Dict[str, object]] = {}
    flags: Dict[Tuple[str, str], List[str]] = defaultdict(list)
    missing_markers = 0

    for row in rows:
        key = (row["geo"], row["time"])
        record = table.setdefault(key, {"geo": row["geo"], "time": row["time"]})
        value = _to_float(row["value"])
        if value is None:
            missing_markers += 1
        flag = (row.get("flag") or "").strip()
        if flag:
            flags[key].append(f"{row['query']}:{flag}")

        if row["query"] == "main_indicators":
            mapping = {"HLD": "n_farms", "HA": "uaa_ha", "AWU": "awu",
                       "LSU": "lsu", "EUR": "so_eur_total"}
            column = mapping.get(row["unit"])
            if column:
                record[column] = value
        elif row["query"] == "legal_form":
            mapping = {
                "PER_NTL": "n_natural_person_holdings",
                "PER_LEG": "n_legal_person_holdings",
                "HLD_GRP": "n_group_holdings",
                "UNIT_CML": "n_common_land_units",
            }
            column = mapping.get(row["leg_form"])
            if column:
                record[column] = value
        elif row["query"] == "size_class" and row["so_eur"] == "KE_GE100":
            record["n_large_farms_ge100k"] = value

    for key, record in table.items():
        record["flag_any"] = ";".join(sorted(set(flags.get(key, []))))
        record["n_flagged_observations"] = len(flags.get(key, []))
    log_event("clean.pivot",
              detail=f"{len(rows)} observations -> {len(table)} region-year rows")
    return [table[key] for key in sorted(table)]


def add_derived(records: List[Dict[str, object]]) -> List[Dict[str, object]]:
    for record in records:
        farms = record.get("n_farms")
        uaa = record.get("uaa_ha")
        output = record.get("so_eur_total")
        record["avg_farm_size_ha"] = _safe_ratio(uaa, farms)
        record["so_per_farm_eur"] = _safe_ratio(output, farms)
        record["so_per_ha_eur"] = _safe_ratio(output, uaa)
        family = _safe_ratio(record.get("n_natural_person_holdings"), farms)
        large = _safe_ratio(record.get("n_large_farms_ge100k"), farms)
        record["family_farm_share_pct"] = family * 100 if family is not None else None
        record["large_farm_share_pct"] = large * 100 if large is not None else None
        record["awu_per_farm"] = _safe_ratio(record.get("awu"), farms)
        record["lsu_per_ha"] = _safe_ratio(record.get("lsu"), uaa)
    return records


def legal_form_consistency(records: List[Dict[str, object]]) -> Dict[str, float]:
    """Compare total holdings with the sum of the legal-form components."""
    comparable = 0
    matching = 0
    deviations = []
    for record in records:
        total = record.get("n_farms")
        parts = [record.get(column) for column in
                 ("n_natural_person_holdings", "n_legal_person_holdings",
                  "n_group_holdings", "n_common_land_units")]
        if total is None or any(part is None for part in parts):
            continue
        comparable += 1
        component_sum = sum(parts)  # type: ignore[arg-type]
        deviation = abs(component_sum - total) / total if total else None
        if deviation is not None:
            deviations.append(deviation)
            if deviation < 0.01:
                matching += 1
    share = matching / comparable * 100 if comparable else 0.0
    detail = (f"{comparable} region-year rows comparable; {matching} match the "
              f"total within 1 percent ({share:.1f} percent)")
    if deviations:
        detail += f"; median relative deviation {sorted(deviations)[len(deviations)//2]:.4f}"
    log_event("clean.legal_form_consistency", detail=detail)
    return {"comparable_rows": comparable, "matching_rows": matching,
            "matching_share_pct": share}


def is_current_region(code: str, label: str,
                      prefixes_with_regions: set[str]) -> bool:
    """Keep only current NUTS 2 regions.

    Two groups of codes are removed:
    * country placeholders that end in "00" (e.g. LT00) when the same country
      also reports genuine NUTS 2 regions; single-region member states such as
      Estonia (EE00) or Malta (MT00) keep their code so that EU coverage is
      not reduced;
    * codes superseded by later NUTS versions; Eurostat marks these in the
      codelist label with a version suffix such as "(NUTS 2013)".
    """
    if code.endswith("00") and code[:2] in prefixes_with_regions:
        return False
    for marker in ("NUTS 2013", "NUTS 2010", "NUTS 2006", "NUTS 2003"):
        if marker in (label or ""):
            return False
    return True


def write_clean(records: List[Dict[str, object]],
                labels: Dict[str, str]) -> Dict[str, int]:
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    kept: List[Dict[str, object]] = []
    dropped_placeholder = 0
    dropped_obsolete = 0
    prefixes_with_regions = {str(record["geo"])[:2] for record in records
                             if not str(record["geo"]).endswith("00")}
    for record in records:
        code = str(record["geo"])
        label = labels.get(code, "")
        if not is_current_region(code, label, prefixes_with_regions):
            if code.endswith("00"):
                dropped_placeholder += 1
            else:
                dropped_obsolete += 1
            continue
        kept.append(record)
        record["region_name"] = label
        record["country_code"] = code[:2]
        record["country_name"] = COUNTRY_NAMES.get(code[:2], "")
    with CLEAN_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUT_COLUMNS)
        writer.writeheader()
        for record in kept:
            writer.writerow({column: ("" if record.get(column) is None
                                      else record.get(column))
                             for column in OUT_COLUMNS})
    log_event("clean.region_filter",
              detail=(f"{len(kept)} rows kept; {dropped_placeholder} rows dropped "
                      f"as country placeholders; {dropped_obsolete} rows dropped "
                      f"as superseded NUTS versions"))
    return {"kept": len(kept), "dropped_placeholder": dropped_placeholder,
            "dropped_obsolete": dropped_obsolete}


def quality_summary(records: List[Dict[str, object]],
                    raw_counts: Dict[str, int]) -> List[Dict[str, object]]:
    total_rows = len(records)
    summary: List[Dict[str, object]] = []
    for column in INDICATORS + DERIVED:
        present = sum(1 for record in records if record.get(column) is not None)
        summary.append({
            "indicator": column,
            "rows": total_rows,
            "non_missing": present,
            "missing": total_rows - present,
            "missing_pct": round((total_rows - present) / total_rows * 100, 2)
            if total_rows else "",
        })
    flagged_rows = sum(1 for record in records if record.get("n_flagged_observations"))
    with QUALITY_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0].keys()))
        writer.writeheader()
        writer.writerows(summary)

    by_year = defaultdict(int)
    for record in records:
        by_year[str(record["time"])] += 1
    detail = (
        f"raw observations: {sum(raw_counts.values())} "
        f"({', '.join(f'{k}={v}' for k, v in sorted(raw_counts.items()))}); "
        f"cleaned rows: {total_rows}; rows with flags: {flagged_rows}; "
        f"rows per year: {', '.join(f'{k}={v}' for k, v in sorted(by_year.items()))}"
    )
    log_event("clean.quality_summary", detail=detail)
    return summary


def run() -> Dict[str, object]:
    rows, raw_counts = read_raw()
    records = pivot_long_to_wide(rows)
    records = add_derived(records)
    consistency = legal_form_consistency(records)
    labels = load_geo_labels()
    filter_counts = write_clean(records, labels)
    kept_records = [record for record in records
                    if record.get("region_name") not in (None, "")]
    summary = quality_summary(kept_records, raw_counts)

    missing_lines = "\n".join(
        f"- {item['indicator']}: {item['missing']} of {item['rows']} rows "
        f"missing ({item['missing_pct']} percent)"
        for item in summary
    )
    change_log(
        "Stage 3 - download and cleaning",
        (
            f"Raw extract: {sum(raw_counts.values())} observations "
            f"({', '.join(f'{k}={v}' for k, v in sorted(raw_counts.items()))}).\n\n"
            f"Pivoted to {len(records)} region-year rows, one row per NUTS 2 "
            "region and survey year.\n\n"
            f"Region filter: {filter_counts['kept']} rows kept, "
            f"{filter_counts['dropped_placeholder']} rows dropped as country "
            f"placeholders (codes ending in 00) and "
            f"{filter_counts['dropped_obsolete']} rows dropped because the "
            "codelist label marks them as superseded NUTS versions "
            "(NUTS 2003, 2006, 2010 or 2013). The raw extract is unchanged.\n\n"
            "Values were parsed as numeric; Eurostat status flags were kept in "
            "the columns flag_any and n_flagged_observations and were not used "
            "to remove values.\n\n"
            "Derived indicators use zero-division protection; a ratio is left "
            "empty when the denominator is zero or missing.\n\n"
            f"Legal-form consistency: {consistency['matching_rows']} of "
            f"{consistency['comparable_rows']} comparable rows match the "
            f"published total within 1 percent "
            f"({consistency['matching_share_pct']:.1f} percent).\n\n"
            "Missing values per indicator:\n"
            f"{missing_lines}\n"
        ),
    )
    return {"rows": filter_counts["kept"], "input_rows": len(records),
            "output": str(CLEAN_CSV), **consistency}


if __name__ == "__main__":
    print(run())
