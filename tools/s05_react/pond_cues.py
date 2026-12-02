#!/usr/bin/env python3
"""Song 5's scenes as show cues (cues.csv at 60 fps timecode, cues.py for engine/live.py). Numbers and scene names
only. Works for any Song 5 film with a SECTIONS list ("Good Morning, Square" s05_square, the earlier s05_pond).

    python3 tools/s05_react/pond_cues.py <out_dir> [song module, default s05_square]
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "engine"))


def tc(sec, fps=60):
    n = int(round(sec * fps))
    return f"{n // (fps * 3600):02d}:{(n // (fps * 60)) % 60:02d}:{(n // fps) % 60:02d}:{n % fps:02d}"


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    import paper
    song = sys.argv[2] if len(sys.argv) > 2 else "s05_square"
    m = paper.load(song)
    with open(os.path.join(out, "cues.csv"), "w") as f:
        f.write("name,start_seconds,start_timecode_60fps\n")
        for t, n in m.SECTIONS:
            f.write(f"{n},{t:.4f},{tc(t)}\n")
    with open(os.path.join(out, "cues.py"), "w") as f:
        f.write(f'"""Song 5 scene cues (engine/songs/{song}.py), for engine/live.py."""\n')
        f.write(f"TOTAL = {m.TOTAL}\nCUES = [\n")
        for t, n in m.SECTIONS:
            f.write(f"    ({n!r}, {round(t, 4)!r}, {round(m.TOTAL, 4) if n == 'Calm hold' else None!r}),\n")
        f.write("]\n")
    print(open(os.path.join(out, "cues.csv")).read())


if __name__ == "__main__":
    main()
