"""Writes the Song 9 rich film's section cues for show software (cues.csv) and for engine/live.py (cues.py).

    SONG=s09_rich python tools/s09_rich/export_cues.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "engine"))
os.environ.setdefault("SONG", "s09_sea")
import song as S  # noqa: E402

out = os.path.join(ROOT, "project-docs", "backdrops", os.environ.get("CUE_DIR", S.SONG_NAME.replace("_", "-")))
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "cues.csv"), "w") as f:      # the same columns as the earlier Song 9 export
    f.write("name,start_seconds,start_timecode_60fps\n")
    for name, t, end in S.CUES:
        fr = int(round(t * 60))
        f.write(f"{name},{t:.4f},{fr // 216000:02d}:{fr // 3600 % 60:02d}:{fr // 60 % 60:02d}:{fr % 60:02d}\n")
with open(os.path.join(out, "cues.py"), "w") as f:
    f.write(f'"""Section cues of the Song 09 film (engine/songs/{S.SONG_NAME}.py), from the cloud Music sync.\n\n'
            "Unverified until someone listens at rehearsal. Times are seconds of the video (= the soloist recording;\n"
            "the 15 s hold starts at 276.0 and loops). The song module defines the same CUES for engine/live.py.\"\"\"\n")
    f.write(f"TOTAL = {S.TOTAL}\nCUES = [\n")
    for name, t, end in S.CUES:
        f.write(f"    ({name!r}, {round(t, 2)}, {None if end is None else round(end, 2)}),\n")
    f.write("]\n")
print("wrote", out)
