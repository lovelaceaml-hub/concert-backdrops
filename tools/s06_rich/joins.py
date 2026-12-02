"""Checks the joins between the parallel render parts of a finished film: at each join the picture must change
about as much as on the frames just before it (no jump, no repeated frame). Prints one line per join and a verdict.

python tools/s06_rich/joins.py <film.mp4> <parts> <frames>
"""
import subprocess
import sys

import numpy as np

W, H = 320, 180


def frames(path, a, b):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-map", "0:v", "-vf",
                                   f"select='between(n\\,{a}\\,{b})',scale={W}:{H}", "-vsync", "0", "-f", "rawvideo",
                                   "-pix_fmt", "gray", "-"])
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)


def main(path, parts, total):
    parts, total = int(parts), int(total)
    bad = 0
    for k in range(1, parts):
        a = total * k // parts
        f = frames(path, a - 3, a + 1)
        if len(f) < 5:
            print("join", k, "frame", a, "could not read")
            bad += 1
            continue
        d = [float(np.mean(np.abs(f[i + 1] - f[i]))) for i in range(4)]
        before = max(np.mean(d[:2]), 0.05)
        jump, repeat = d[2] > 4.0 * before + 1.5, d[2] == 0.0 and before > 0.05
        ok = not (jump or repeat)
        bad += not ok
        print(f"join {k:2d} frame {a:5d}  change before {before:.2f}  at join {d[2]:.2f}  {'ok' if ok else 'CHECK'}")
    print("JOINS", "PASS" if bad == 0 else f"CHECK ({bad})")


if __name__ == "__main__":
    main(*sys.argv[1:4])
