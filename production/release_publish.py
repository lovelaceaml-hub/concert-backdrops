"""Publish verified edition files from same-volume staging with rollback on errors."""

from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import shutil
from tempfile import mkdtemp
import unicodedata


def destination_key(path):
    # Standard macOS volumes fold case and Unicode normalization.
    return unicodedata.normalize("NFD", str(path.resolve())).casefold()


@contextmanager
def _folder_lock(folder):
    """Serialize publishers that write into the same folder, across threads and processes."""
    descriptor = os.open(folder, os.O_RDONLY)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield descriptor
    finally:
        os.close(descriptor)


def _sync(descriptor):
    try:
        os.fsync(descriptor)
    except OSError:
        pass


def publish(outputs):
    """Move every staged file onto its destination, or leave all destinations as they were.

    outputs is a list of (staged, destination) pairs in one folder. Originals are kept as
    hard links (or copies) until every replace succeeds; on failure the changed destinations
    are restored in reverse order and destinations that did not exist are removed again.
    """
    outputs = [(Path(staged), Path(destination)) for staged, destination in outputs]
    if not outputs:
        return
    destinations = [destination.absolute() for _, destination in outputs]
    if len({destination_key(path) for path in destinations}) != len(destinations):
        raise ValueError("Two outputs would be published to the same file")
    folder = destinations[0].parent
    if any(destination.parent != folder for destination in destinations):
        raise ValueError("All outputs of one delivery must be published into one folder")
    for staged, _ in outputs:
        if not staged.is_file():
            raise FileNotFoundError(f"Staged output {staged} is missing")

    with _folder_lock(folder) as descriptor:
        holding = Path(mkdtemp(prefix=".release-backup-", dir=folder))
        backups = []
        try:
            for number, destination in enumerate(destinations):
                backup = holding / f"{number}-{destination.name}"
                try:
                    os.link(destination, backup)
                except FileNotFoundError:
                    backup = None
                except OSError:
                    shutil.copy2(destination, backup)
                backups.append(backup)
        except BaseException:
            shutil.rmtree(holding, ignore_errors=True)
            raise

        touched = []
        try:
            for (staged, _), destination, backup in zip(outputs, destinations, backups):
                # Record first: restoring an unchanged destination is harmless.
                touched.append((destination, backup))
                os.replace(staged, destination)
        except BaseException as error:
            problems = []
            for destination, backup in reversed(touched):
                try:
                    if backup is None:
                        destination.unlink(missing_ok=True)
                    else:
                        os.replace(backup, destination)
                except OSError as failure:
                    problems.append(f"{destination}: {failure}")
            _sync(descriptor)
            if problems:
                raise RuntimeError(
                    f"Publish failed and rollback was incomplete; originals kept in {holding}: "
                    + "; ".join(problems)
                ) from error
            shutil.rmtree(holding, ignore_errors=True)
            raise
        _sync(descriptor)
        shutil.rmtree(holding, ignore_errors=True)
