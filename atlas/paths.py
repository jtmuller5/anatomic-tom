"""Where things live."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CANONICAL = ROOT / "data" / "canonical" / "muscles.csv"
RECORDS = ROOT / "data" / "records"
ATLAS = ROOT / "data" / "atlas"


def sources_dir() -> Path:
    """The saved source texts. Not in git; set ATLAS_SOURCES in a fresh clone."""
    path = Path(os.environ.get("ATLAS_SOURCES") or ROOT / "research" / "sources")
    if not path.is_dir():
        raise SystemExit(f"no saved sources at {path}; set ATLAS_SOURCES to the folder that holds them")
    return path
