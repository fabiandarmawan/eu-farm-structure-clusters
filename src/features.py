"""Stage 4: build the region-level feature matrix for clustering.

Design decisions (recorded in docs/DECISIONS_FOR_REVIEW.md):
* the cross-section uses the 2020 Farm Structure Survey round because it is
  the most complete round in the extract (240 of 299 regions report all
  indicators);
* heavily right-skewed size variables are log10 transformed before
  standardisation;
* shares and per-farm ratios are kept on their natural scale;
* regions with any missing feature in the selected round are excluded from
  clustering and reported; no imputation is applied.
"""

from __future__ import annotations

import csv
import math
from typing import Dict, List, Optional

from . import config
from .logging_utils import change_log, log_event

CLEAN_CSV = config.PROCESSED_DIR / f"farm_structure_clean_{config.CLEAN_VERSION}.csv"
FEATURES_CSV = config.PROCESSED_DIR / f"features_{config.FEATURES_VERSION}.csv"
FEATURE_YEAR = "2020"

# name -> (source column, transformation)
FEATURE_SPECS = {
    "log10_n_farms": ("n_farms", "log10"),
    "log10_uaa_ha": ("uaa_ha", "log10"),
    "log10_so_eur": ("so_eur_total", "log10"),
    "log10_avg_farm_size_ha": ("avg_farm_size_ha", "log10"),
    "log10_so_per_ha_eur": ("so_per_ha_eur", "log10"),
    "log1p_lsu_per_ha": ("lsu_per_ha", "log1p"),
    "family_farm_share_pct": ("family_farm_share_pct", "identity"),
    "large_farm_share_pct": ("large_farm_share_pct", "identity"),
}

# Labour intensity (annual working units per farm) is deliberately excluded:
# the indicator is not reported for the 21 Spanish regions, for both Lithuanian
# regions and for both Slovenian regions in the 2020 round, so including it
# would remove 25 of 240 regions from the clustering. The trade-off is recorded
# in docs/DECISIONS_FOR_REVIEW.md.
EXCLUDED_FEATURE = "awu_per_farm"

TRANSFORM_DESCRIPTIONS = {
    "log10": "base-10 logarithm; applied to right-skewed size variables",
    "log1p": "log(1 + x); applied to the skewed livestock density ratio",
    "identity": "no transformation; share or ratio already on a bounded scale",
}


def read_clean() -> List[Dict[str, str]]:
    with CLEAN_CSV.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _number(value: Optional[str]) -> Optional[float]:
    if value is None or str(value).strip() == "":
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _transform(value: Optional[float], kind: str) -> Optional[float]:
    if value is None:
        return None
    if kind == "identity":
        return value
    if kind == "log10":
        return math.log10(value) if value > 0 else None
    if kind == "log1p":
        return math.log1p(value) if value >= 0 else None
    raise ValueError(f"Unknown transformation: {kind}")


def build(year: str = FEATURE_YEAR) -> List[Dict[str, object]]:
    rows = [row for row in read_clean() if row["time"] == year]
    features: List[Dict[str, object]] = []
    for row in rows:
        record: Dict[str, object] = {
            "geo": row["geo"],
            "region_name": row["region_name"],
            "country_code": row["country_code"],
            "country_name": row["country_name"],
            "time": row["time"],
        }
        for feature, (source, kind) in FEATURE_SPECS.items():
            record[feature] = _transform(_number(row.get(source)), kind)
        features.append(record)
    return features


def complete_cases(features: List[Dict[str, object]]) -> List[Dict[str, object]]:
    return [record for record in features
            if all(record.get(feature) is not None for feature in FEATURE_SPECS)]


def standardise(features: List[Dict[str, object]]) -> Dict[str, float]:
    """Z-score the feature columns in place; return mean and sd per feature."""
    stats: Dict[str, float] = {}
    for feature in FEATURE_SPECS:
        values = [float(record[feature]) for record in features]
        mean = sum(values) / len(values)
        variance = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
        sd = math.sqrt(variance) if variance > 0 else 1.0
        stats[f"{feature}_mean"] = mean
        stats[f"{feature}_sd"] = sd
        for record in features:
            record[f"z_{feature}"] = (float(record[feature]) - mean) / sd
    return stats


def run() -> Dict[str, object]:
    all_regions = build()
    complete = complete_cases(all_regions)
    stats = standardise(complete)

    columns = (["geo", "region_name", "country_code", "country_name", "time"]
               + list(FEATURE_SPECS)
               + [f"z_{feature}" for feature in FEATURE_SPECS])
    with FEATURES_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for record in complete:
            writer.writerow({column: record.get(column) for column in columns})

    dropped = sorted(set(r["geo"] for r in all_regions)
                     - set(r["geo"] for r in complete))
    transform_lines = "\n".join(
        f"- {feature}: {TRANSFORM_DESCRIPTIONS[kind]} (source: {source})"
        for feature, (source, kind) in FEATURE_SPECS.items()
    )
    change_log(
        "Stage 4 - feature construction",
        (
            f"Selection: survey round {FEATURE_YEAR} "
            f"({len(all_regions)} regions available).\n\n"
            "Transformations applied:\n"
            f"{transform_lines}\n\n"
            f"Complete-case filter: {len(complete)} of {len(all_regions)} "
            f"regions kept; {len(dropped)} regions excluded because at least "
            "one feature is missing (no imputation).\n\n"
            "Standardisation: z-scores computed with the sample standard "
            "deviation across the retained regions; means and standard "
            "deviations are stored in the cluster metrics output.\n"
        ),
    )
    log_event("features.build",
              detail=(f"{len(complete)} regions, {len(FEATURE_SPECS)} features, "
                      f"year {FEATURE_YEAR}"))
    return {"regions_total": len(all_regions), "regions_used": len(complete),
            "excluded": dropped, "stats": stats, "year": FEATURE_YEAR}


if __name__ == "__main__":
    result = run()
    print({k: v for k, v in result.items() if k != "stats"})
