"""Shared engine location and native 60 fps frame writer for standalone edition scripts."""

import ctypes as ct
import os
import subprocess
from functools import cache
from pathlib import Path

ENGINE = Path(
    os.environ.get(
        "CONCERT_BACKDROPS_ROOT",
        Path.home() / ".codex/worktrees/song-10-new-film/concert-backdrops",
    )
).expanduser()
ROOT = Path(__file__).resolve().parents[1]


class RenderError(RuntimeError):
    """A native render or encode call, or a helper process, reported failure."""


def require_success(status, action):
    """Raise RenderError unless a native call returned 0 or a child process exited 0.

    Call the operation outside any assert: `python -O` removes assert statements
    together with the calls inside them, so the render would silently not happen.
    """
    if status != 0:
        raise RenderError(f"{action} failed with status {status!r}")
    return status


@cache
def native_library():
    """Build from the checked-in Objective-C when needed, then declare its C interface."""
    target = ".build/native/concert.dylib"
    subprocess.run(["make", "-s", "-C", str(ROOT), target], check=True)
    library = ct.CDLL(str(ROOT / target))
    library.startFilm.argtypes = [ct.c_char_p, ct.c_int, ct.c_int]
    library.submitFilmFrame.argtypes = [ct.c_uint]
    library.endFilm.argtypes = []
    library.playShot.argtypes = [ct.c_char_p, ct.c_char_p, ct.c_int, ct.c_int, ct.c_uint]
    return library
