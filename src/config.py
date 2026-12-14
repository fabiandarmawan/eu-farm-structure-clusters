"""Central configuration for the EU Farm-Structure Explorer pipeline.

All paths are resolved relative to the repository root so that the pipeline
runs identically from any working directory.
"""

from pathlib import Path

# Repository layout -----------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
OUTPUTS_DIR = ROOT / "outputs"
DOCS_DIR = ROOT / "docs"
TESTS_DIR = ROOT / "tests"

# Eurostat dissemination API --------------------------------------------------
API_ROOT = "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1"
DATASET = "ef_m_farmleg"
DATASET_LABEL = (
    "Farm indicators by legal status of the holding, utilised agricultural "
    "area, type and economic size of the farm and NUTS 2 region"
)
DATASET_DOI = "10.2908/EF_M_FARMLEG"

# Survey years disseminated for ef_m_farmleg (FSS rounds).
SURVEY_YEARS = ["2010", "2013", "2016", "2020", "2023"]

# Units used by the dataset.
UNITS = ["HLD", "HA", "AWU", "LSU", "EUR"]

# EU-27 member states (country prefixes kept for NUTS 2 region selection).
EU27 = [
    "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR",
    "HR", "HU", "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO",
    "SE", "SI", "SK",
]

# Versioning of processed artefacts (incremented on structural changes only).
CLEAN_VERSION = "v1"
FEATURES_VERSION = "v1"
CLUSTER_VERSION = "v1"

# Query definitions -----------------------------------------------------------
# Each entry describes one API request. The resulting raw JSON file is stored
# under data/raw/ and never modified afterwards.
QUERIES = {
    "main_indicators": {
        "description": (
            "Totals per region and survey year for holdings (HLD), utilised "
            "agricultural area (HA), annual working units (AWU), livestock "
            "units (LSU) and standard output (EUR)."
        ),
        "filters": {
            "freq": "A",
            "statinfo": "TOTAL",
            "leg_form": "TOTAL",
            "farmtype": "TOTAL",
            "so_eur": "TOTAL",
            "uaarea": "TOTAL",
            "unit": "+".join(UNITS),
            "geo": None,  # filled at run time with the discovered region list
        },
    },
    "legal_form": {
        "description": (
            "Number of holdings by legal form, used to derive the share of "
            "family farms (physical/natural persons, sole proprietorships)."
        ),
        "filters": {
            "freq": "A",
            "statinfo": "TOTAL",
            "leg_form": "PER_NTL+PER_LEG+HLD_GRP+UNIT_CML",
            "farmtype": "TOTAL",
            "so_eur": "TOTAL",
            "uaarea": "TOTAL",
            "unit": "HLD",
            "geo": None,
        },
    },
    "size_class": {
        "description": (
            "Number of holdings by standard-output class, used to derive the "
            "share of large farms (standard output of 100 000 EUR or more)."
        ),
        "filters": {
            "freq": "A",
            "statinfo": "TOTAL",
            "leg_form": "TOTAL",
            "farmtype": "TOTAL",
            "so_eur": "KE_GE100",
            "uaarea": "TOTAL",
            "unit": "HLD",
            "geo": None,
        },
    },
}

# Attribute codes that Eurostat uses to flag observations. Numeric values are
# accompanied by these status flags in the SDMX response.
FLAG_LABELS = {
    "b": "break in time series",
    "c": "confidential",
    "d": "definition differs",
    "e": "estimated",
    "f": "forecast",
    "n": "not significant",
    "p": "provisional",
    "r": "revised",
    "s": "Eurostat estimate",
    "u": "low reliability",
    "z": "not applicable",
}

# Missing-value markers that may appear in tabular exports.
MISSING_MARKERS = {":", "", "na", "n/a", "nan", "-"}
