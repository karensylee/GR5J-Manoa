"""Project paths. Inputs that live outside this repository are located through environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NREM = Path(os.environ.get("NREM_DIR", ROOT.parent))
GIS = Path(os.environ.get("MANOA_GIS", ROOT.parents[1] / "data/hydrology-manoa"))
FP, HW10, HW12 = NREM / "FinalPresentation", NREM / "HW10", NREM / "HW12"
