"""Assemble the Zion Opening master and viewing copy."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "FirstLight"))
from reel_delivery import finish
from reel_paths import ZION_OPENING_WORK, work_dir

if __name__ == "__main__":
    # Same folder render.py writes to, including an explicit FIRST_LIGHT_REELS.
    finish(work_dir(ZION_OPENING_WORK), "Zion-Opening", "Zion Opening")
