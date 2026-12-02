"""Song 6 rich film: section cues of the film for show software (cues.csv) and engine/live.py (cues.py).

Same formats as tools/music_sync cues, but the sections are the film's own story sections (song file SECTIONS,
times in seconds of the recording; the hold is the last cue). Run from engine/:
    SONG=s06_bloom python ../tools/s06_rich/export_cues.py <out folder>   (SONG: the Song 6 film file)
"""
import csv
import os
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.dirname(os.getcwd()))
from tools.music_sync.cues import format_cues_python, seconds_to_timecode  # noqa: E402

import importlib  # noqa: E402

R = importlib.import_module("songs." + os.environ.get("SONG", "s06_rich_seeds"))


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cues = [(name.capitalize(), round(float(t), 4), None) for t, name in R.SECTIONS]
    (out / "cues.py").write_text(format_cues_python(cues, source_name="Heavenly Mother Tells us to be Grains.m4a "
                                                    "(film sections)", duration_seconds=R.TOTAL),
                                 encoding="utf-8")
    with (out / "cues.csv").open("w", encoding="utf-8", newline="") as h:
        w = csv.writer(h, lineterminator="\n")
        w.writerow(["name", "start_seconds", "start_timecode_60fps"])
        for name, start, _ in cues:
            w.writerow([name, f"{start:.4f}", seconds_to_timecode(start, fps=60)])
    print((out / "cues.csv").read_text())


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../work/s06_rich_seeds/cues")
