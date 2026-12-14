"""Stage 6b: export a flat, analysis-ready table for Power BI.

Column names are explicit and stable, units are part of the name, and the
cluster identifier from the 2020 k-means solution is attached to every row of
a region so that time series and segments can be combined without further
joins.
"""

from __future__ import annotations

import csv
from typing import Dict, List

from . import config
from .logging_utils import change_log, log_event

CLEAN_CSV = config.PROCESSED_DIR / f"farm_structure_clean_{config.CLEAN_VERSION}.csv"
ASSIGNMENTS_CSV = config.OUTPUTS_DIR / "cluster_assignments_v1.csv"
EXPORT_CSV = config.OUTPUTS_DIR / "powerbi_ready_v1.csv"

RENAME = {
    "geo": "RegionCode",
    "region_name": "RegionName",
    "country_code": "CountryCode",
    "country_name": "CountryName",
    "time": "SurveyYear",
    "n_farms": "NumberOfFarms",
    "uaa_ha": "UtilisedAgriculturalAreaHa",
    "so_eur_total": "StandardOutputEur",
    "awu": "AnnualWorkUnits",
    "lsu": "LivestockUnits",
    "n_large_farms_ge100k": "FarmsStandardOutput100kEurOrMore",
    "avg_farm_size_ha": "AverageFarmSizeHa",
    "so_per_farm_eur": "StandardOutputPerFarmEur",
    "so_per_ha_eur": "StandardOutputPerHaEur",
    "family_farm_share_pct": "FamilyFarmSharePct",
    "large_farm_share_pct": "LargeFarmSharePct",
    "awu_per_farm": "AnnualWorkUnitsPerFarm",
    "lsu_per_ha": "LivestockUnitsPerHa",
}


def run() -> Dict[str, object]:
    with CLEAN_CSV.open("r", encoding="utf-8-sig", newline="") as handle:
        clean = list(csv.DictReader(handle))
    with ASSIGNMENTS_CSV.open("r", encoding="utf-8-sig", newline="") as handle:
        assignments = {row["geo"]: row for row in csv.DictReader(handle)}

    rows: List[Dict[str, object]] = []
    for record in clean:
        assignment = assignments.get(record["geo"], {})
        row = {target: record.get(source, "") for source, target in RENAME.items()}
        row["ClusterId"] = assignment.get("cluster_kmeans", "")
        row["ClusterHierarchicalId"] = assignment.get("cluster_hierarchical", "")
        row["ClusterSurveyYear"] = assignment.get("time", "")
        row["IsHungary"] = "Yes" if record["country_code"] == "HU" else "No"
        row["IsFrance"] = "Yes" if record["country_code"] == "FR" else "No"
        rows.append(row)

    config.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    columns = list(rows[0].keys())
    with EXPORT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    change_log(
        "Stage 6 - Power BI export",
        (
            f"Wrote {len(rows)} rows and {len(columns)} columns to "
            f"{EXPORT_CSV.name}. Column names carry their unit; boolean "
            "country flags IsHungary and IsFrance were added for slicers. "
            "Regions without a cluster assignment (outside the 2020 "
            "complete-case sample) keep an empty ClusterId.\n"
        ),
    )
    log_event("export.run", detail=f"{len(rows)} rows, {len(columns)} columns")
    return {"rows": len(rows), "columns": len(columns)}


if __name__ == "__main__":
    print(run())
