"""Unit and integration tests for the farm-structure pipeline.

The tests read the artefacts produced by ``python -m src.run_all`` and check
schema, uniqueness, coverage and numerical consistency. Run with:

    python -m pytest -q
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CLEAN_CSV = ROOT / "data" / "processed" / "farm_structure_clean_v1.csv"
FEATURES_CSV = ROOT / "data" / "processed" / "features_v1.csv"
ASSIGNMENTS_CSV = ROOT / "outputs" / "cluster_assignments_v1.csv"
METRICS_CSV = ROOT / "outputs" / "cluster_metrics_v1.csv"
EXPORT_CSV = ROOT / "outputs" / "powerbi_ready_v1.csv"


def read(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


@pytest.fixture(scope="session")
def clean_rows():
    return read(CLEAN_CSV)


@pytest.fixture(scope="session")
def feature_rows():
    return read(FEATURES_CSV)


@pytest.fixture(scope="session")
def assignment_rows():
    return read(ASSIGNMENTS_CSV)


def test_artefacts_exist():
    for path in (CLEAN_CSV, FEATURES_CSV, ASSIGNMENTS_CSV, METRICS_CSV,
                 EXPORT_CSV):
        assert path.exists(), f"missing artefact: {path}"


def test_clean_schema(clean_rows):
    expected = {"geo", "region_name", "country_code", "country_name", "time",
                "n_farms", "uaa_ha", "avg_farm_size_ha", "family_farm_share_pct",
                "large_farm_share_pct", "flag_any"}
    assert expected.issubset(clean_rows[0].keys())
    assert len(clean_rows) > 500


def test_no_duplicate_region_year(clean_rows):
    keys = {(row["geo"], row["time"]) for row in clean_rows}
    assert len(keys) == len(clean_rows), "duplicate region-year rows detected"


def test_region_codes_are_nuts2(clean_rows):
    for row in clean_rows:
        assert len(row["geo"]) == 4, f"unexpected region code {row['geo']}"
        assert row["geo"][:2].isalpha()


def test_derived_indicators_are_consistent(clean_rows):
    checked = 0
    for row in clean_rows:
        farms = row["n_farms"]
        uaa = row["uaa_ha"]
        size = row["avg_farm_size_ha"]
        if farms and uaa and size:
            expected = float(uaa) / float(farms)
            assert math.isclose(float(size), expected, rel_tol=1e-6)
            checked += 1
    assert checked > 500


def test_features_are_standardised(feature_rows):
    z_columns = [name for name in feature_rows[0] if name.startswith("z_")]
    assert z_columns, "no standardised columns found"
    for column in z_columns:
        values = [float(row[column]) for row in feature_rows]
        mean = sum(values) / len(values)
        variance = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
        assert abs(mean) < 1e-6, f"{column} mean is {mean}"
        assert abs(math.sqrt(variance) - 1) < 1e-6, f"{column} sd is not 1"


def test_clusters_cover_all_feature_regions(feature_rows, assignment_rows):
    feature_regions = {row["geo"] for row in feature_rows}
    assigned_regions = {row["geo"] for row in assignment_rows}
    assert feature_regions == assigned_regions
    clusters = {row["cluster_kmeans"] for row in assignment_rows}
    assert "" not in clusters, "empty cluster identifier"
    assert len(clusters) == len(set(clusters))


def test_cluster_metrics_are_valid():
    rows = read(METRICS_CSV)
    assert len(rows) >= 2
    best = max(rows, key=lambda row: float(row["silhouette"]))
    assert -1 <= float(best["silhouette"]) <= 1
    inertia = [float(row["inertia"]) for row in rows]
    assert inertia == sorted(inertia, reverse=True), "inertia must decrease with k"


def test_export_has_unique_columns():
    rows = read(EXPORT_CSV)
    assert rows, "export is empty"
    columns = list(rows[0].keys())
    assert len(columns) == len(set(columns))
    assert "ClusterId" in columns and "IsHungary" in columns


def test_hungary_and_france_present(clean_rows):
    countries = {row["country_code"] for row in clean_rows}
    assert {"HU", "FR"}.issubset(countries)
    hungary = [row for row in clean_rows if row["country_code"] == "HU"]
    assert len(hungary) >= 8
