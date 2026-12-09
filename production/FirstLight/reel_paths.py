"""Where the First Light reel renderers write and where the finishers read.

Render and finish for an edition must agree on one folder, and choir re-renders live in
its choir subfolder so they never collide with, or get skipped because of, the main reels.
"""

import os
from pathlib import Path

WORK_VARIABLE = "FIRST_LIGHT_REELS"
FIRST_LIGHT_WORK = Path("/private/tmp/s10-firstlight")
ZION_OPENING_WORK = Path("/private/tmp/s10-zion")

FRAMES = 13620
REEL_FRAMES = 600
REELS = 23
CHOIR_REELS = (2, 3, 5, 8, 9, 12, 15)


def work_dir(default):
    """The reel folder: FIRST_LIGHT_REELS when it is set, otherwise the edition default."""
    return Path(os.environ.get(WORK_VARIABLE) or default).expanduser()


def choir_dir(work):
    return Path(work) / "choir"


def reel_path(work, index, choir=False):
    """The finished reel for one 600-frame span, in the main or the choir folder."""
    return (choir_dir(work) if choir else Path(work)) / f"p{index:02}.mp4"


def reel_frames(index):
    return min(REEL_FRAMES, FRAMES - REEL_FRAMES * index)
