"""edgebib: reproducible bibliometric pipeline for the edge-security investigation."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config"
DATA = ROOT / "data"
OUTPUTS = ROOT / "outputs"

__version__ = "1.0.0"
