"""Write Song 1's full-video cue markers for show software (cues.csv) and engine/live.py (cues.py).

The markers are the film's own sections (engine/songs/s01_full.py CUES), which sit on downbeats from the Music sync
of the recording. Times are on the video's clock (0.0 = the first frame = the start of the recording).

    python tools/full_s01/write_cues.py [--song s01_full] [--out tools/full_s01]
"""
from __future__ import annotations

import argparse
import csv
import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def timecode(seconds: float, fps: int = 60) -> str:
    n = int(round(seconds * fps))
    ff, s = n % fps, n // fps
    return f"{s // 3600:02d}:{(s // 60) % 60:02d}:{s % 60:02d}:{ff:02d}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--song", default="s01_full")
    ap.add_argument("--out", type=Path, default=ROOT / "tools" / "full_s01")
    a = ap.parse_args()
    sys.path.insert(0, str(ROOT / "engine"))
    S = importlib.import_module(f"songs.{a.song}")
    a.out.mkdir(parents=True, exist_ok=True)
    lines = ['"""Song 1 full video: section cues on the video clock (from engine/songs/%s.py CUES)."""' % a.song,
             f"TOTAL = {S.TOTAL!r}", "CUES = ["]
    lines += [f"    ({n!r}, {t!r}, {e!r})," for n, t, e in S.CUES] + ["]", ""]
    (a.out / "cues.py").write_text("\n".join(lines), encoding="utf-8")
    with (a.out / "cues.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["name", "start_seconds", "start_timecode_60fps", "frame_60fps"])
        for n, t, _ in S.CUES:
            w.writerow([n, f"{t:.3f}", timecode(t), int(round(t * 60))])
    print(f"wrote {a.out / 'cues.py'} and {a.out / 'cues.csv'} ({len(S.CUES)} cues)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
