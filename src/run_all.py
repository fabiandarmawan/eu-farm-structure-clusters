"""Single entry point: rebuild every artefact from the raw layer.

Usage
-----
    python -m src.run_all

The command is idempotent: existing raw files are re-used, processed files are
regenerated, and every stage appends its decisions to docs/CHANGE_LOG.md.
If the Eurostat API answers with HTTP 429 the run stops after writing the
state to STATUS.md, as required by the project rules.
"""

from __future__ import annotations

import datetime as dt
import sys
import time
from typing import Callable, Dict, List, Tuple

from . import clean, cluster, config, download, export, features
from .eurostat_api import RateLimitError
from .logging_utils import log_event

STAGES: List[Tuple[str, Callable[[], Dict[str, object]]]] = [
    ("download", download.run),
    ("clean", clean.run),
    ("features", features.run),
    ("cluster", cluster.run),
    ("export", export.run),
]


STAGE_CHECKS = [
    ("1. Scaffold", config.ROOT / "src" / "config.py"),
    ("2. Data discovery", config.DOCS_DIR / "DATA_SOURCES.md"),
    ("3. Download and clean",
     config.PROCESSED_DIR / "farm_structure_clean_v1.csv"),
    ("4. Features", config.PROCESSED_DIR / "features_v1.csv"),
    ("5. Clustering", config.OUTPUTS_DIR / "cluster_assignments_v1.csv"),
    ("6. Streamlit app and Power BI export",
     config.OUTPUTS_DIR / "powerbi_ready_v1.csv"),
    ("7. Tests and reproducibility", config.ROOT / "tests" / "test_pipeline.py"),
    ("8. Documentation", config.DOCS_DIR / "METHODOLOGY.md"),
]


def write_status(state: str, completed: List[str], blocker: str = "") -> None:
    lines = [
        "# Project Status",
        "",
        f"Last pipeline run: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"State: {state}",
        "",
        "## Stage checklist",
        "",
    ]
    for label, marker in STAGE_CHECKS:
        lines.append(f"- [{'x' if marker.exists() else ' '}] {label}")
    lines += [
        "",
        "## Stages executed in this run",
        "",
    ]
    lines += [f"- {name}: completed" for name in completed] or ["- none"]
    if blocker:
        lines += ["", "## Blocker", "", blocker]
    lines += [
        "",
        "## Artefacts",
        "",
        "- data/raw/farm_structure_raw_v1.csv (read-only extract)",
        "- data/processed/farm_structure_clean_v1.csv",
        "- data/processed/features_v1.csv",
        "- outputs/cluster_assignments_v1.csv",
        "- outputs/cluster_profiles_v1.csv",
        "- outputs/cluster_metrics_v1.csv",
        "- outputs/powerbi_ready_v1.csv",
        "",
    ]
    (config.ROOT / "STATUS.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    completed: List[str] = []
    started = time.time()
    for name, stage in STAGES:
        try:
            result = stage()
        except RateLimitError as error:
            message = f"Eurostat rate limit reached during stage {name}: {error}"
            log_event("run_all.rate_limit", detail=message)
            write_status("stopped on rate limit", completed, message)
            print(message)
            return 2
        except Exception as error:  # noqa: BLE001 - report and stop
            message = f"Stage {name} failed: {type(error).__name__}: {error}"
            log_event("run_all.error", detail=message)
            write_status("stopped on error", completed, message)
            print(message)
            return 1
        completed.append(name)
        print(f"[{name}] {result}")
    elapsed = time.time() - started
    write_status("all stages completed", completed)
    print(f"Pipeline finished in {elapsed:.1f} seconds.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
