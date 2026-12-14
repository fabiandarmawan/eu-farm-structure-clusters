"""Lightweight logging helpers.

Two destinations are used:
* ``outputs/pipeline.log`` - machine-readable run log (stage, timestamp, detail)
* ``docs/CHANGE_LOG.md``   - human-readable record of every cleaning decision
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from . import config


def _timestamp() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log_event(stage: str, detail: str = "") -> None:
    config.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    path = config.OUTPUTS_DIR / "pipeline.log"
    with path.open("a", encoding="utf-8") as handle:
        handle.write(f"{_timestamp()}\t{stage}\t{detail}\n")


def _ensure_change_log() -> Path:
    config.DOCS_DIR.mkdir(parents=True, exist_ok=True)
    path = config.DOCS_DIR / "CHANGE_LOG.md"
    if not path.exists():
        path.write_text(
            "# Change Log\n\n"
            "Chronological record of every cleaning and transformation step. "
            "Each entry states what changed, how many rows or cells were "
            "affected, and why the step was taken.\n",
            encoding="utf-8",
        )
    return path


def change_log(heading: str, body: str) -> None:
    """Append one section to docs/CHANGE_LOG.md."""
    path = _ensure_change_log()
    with path.open("a", encoding="utf-8") as handle:
        handle.write(f"\n## {heading}\n\n{_timestamp()}\n\n{body}\n")
    log_event("change_log", heading)
