"""Assemble the First Light master and viewing copy."""

from reel_delivery import finish
from reel_paths import CHOIR_REELS, FIRST_LIGHT_WORK, work_dir

if __name__ == "__main__":
    # Same folder render.py writes to, including an explicit FIRST_LIGHT_REELS.
    finish(work_dir(FIRST_LIGHT_WORK), "First-Light", "First Light", CHOIR_REELS)
