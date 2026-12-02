#!/usr/bin/env python3
"""Writes Song 03's live cues (the story's parts, engine/songs/s03_rich.py CUES) for the show software:
cues.csv (name, start seconds, 60 fps timecode) and cues.py (CUES for engine/live.py).

    OUT_FPS=60 SONG=s03_rich python tools/s03_react/cues.py OUT_DIR
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine"))
os.environ.setdefault("SONG", "s03_rich")
import song as S  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)


def tc(t, fps=60):
    f = int(round(t * fps))
    return "%02d:%02d:%02d:%02d" % (f // (3600 * fps), f // (60 * fps) % 60, f // fps % 60, f % fps)


rows = ["name,start_seconds,start_timecode_60fps"] + [f'"{n}",{t:.4f},{tc(t)}' for n, t, _ in S.CUES]
(out / "cues.csv").write_text("\n".join(rows) + "\n")
py = ['"""Song 03 rich film: live section cues (the story\'s parts, from the measured music times)."""',
      f"TOTAL = {S.TOTAL}", "CUES = ["] + [f"    ({n!r}, {t:.3f}, None)," for n, t, _ in S.CUES] + ["]"]
(out / "cues.py").write_text("\n".join(py) + "\n")
print((out / "cues.csv").read_text())
