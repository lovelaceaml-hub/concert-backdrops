"""Checks and staged publishing shared by the Almighty Royal delivery scripts.

Every check raises DeliveryError explicitly, so it still runs under ``python -O``.
Deliveries are written beside their destination and renamed into place only after
they pass, so a failed run never leaves a truncated file over the previous good one.
"""

from contextlib import contextmanager
import importlib.util
import os
from pathlib import Path
import sys
from uuid import uuid4

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
from release_publish import publish as publish


class DeliveryError(RuntimeError):
    """A delivery failed verification; nothing was published."""


def require(condition, message):
    if not condition:
        raise DeliveryError(message)


def staging_path(destination):
    """A hidden name in the destination folder, so the final rename stays on one volume."""
    destination = Path(destination)
    return destination.with_name(f".{destination.stem}.staging-{uuid4().hex}{destination.suffix}")


@contextmanager
def staged(destination):
    """Yield a staging path; on success rename it onto destination, on failure remove it."""
    destination = Path(destination)
    temp = staging_path(destination)
    temp.unlink(missing_ok=True)
    try:
        yield temp
        require(temp.is_file(), f"Nothing was written for {destination.name}")
        os.replace(temp, destination)
    finally:
        temp.unlink(missing_ok=True)


def tides_release():
    """Load tides/release.py as a private module.

    stride/ and tides/ both contain a release.py, so ``import release`` returns whichever
    folder happens to be first on sys.path, or whichever was imported first. Each caller
    gets its own copy because callers set module globals (work, sections, hd, phone).
    """
    spec = importlib.util.spec_from_file_location("tides_release", HERE / "tides" / "release.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def render_folder(work):
    """Native pass renders, the coronation take and the matte are written to work/grand."""
    work = Path(work)
    return work / "grand" if (work / "grand").is_dir() else work
