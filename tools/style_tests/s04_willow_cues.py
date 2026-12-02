"""Writes Song 4's section cues (cues.py for engine/live.py, cues.csv for show software) from the scene file's
CUES. Song times; a suggestion until someone confirms them against the music."""
import csv
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCENE = HERE.parent.parent / "engine" / "songs" / (os.environ.get("SONG", "s04_bridge") + ".py")


def rows():
    """The CUES list and TOTAL, read by running the scene file's timing part only (no engine needed)."""

    sys.path.insert(0, str(SCENE.parent.parent))
    os.environ.setdefault("FEATURES", "/nonexistent")
    import importlib.util as u
    spec = u.spec_from_file_location(SCENE.stem, SCENE)
    m = u.module_from_spec(spec)
    spec.loader.exec_module(m)
    return [(c[0], round(float(c[1]), 4)) for c in m.CUES], float(m.TOTAL)


def write(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cues, total = rows()
    lines = ['"""Section cues for I\'m Sorry, Please Forgive Me (The Bridge of Kind Words; unverified until reviewed)."""',
             "# Paste CUES into a song file in engine/songs/ to step through sections in engine/live.py.",
             f"TOTAL = {round(total, 4)}", "CUES = ["]
    lines += [f"    ({n!r}, {t!r}, None)," for n, t in cues] + ["]", ""]
    (out / "cues.py").write_text("\n".join(lines), encoding="utf-8")
    with (out / "cues.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["name", "start_seconds", "start_timecode_60fps"])
        for n, t in cues:
            f = int(round(t * 60))
            w.writerow([n, f"{t:.4f}", f"{f // 216000:02d}:{f // 3600 % 60:02d}:{f // 60 % 60:02d}:{f % 60:02d}"])


if __name__ == "__main__":
    write(sys.argv[1] if len(sys.argv) > 1 else ".")
    print("cues written")
