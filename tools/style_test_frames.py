#!/usr/bin/env python3
"""Motion check of a finished style test or film: decodes it small and compares every frame with the next.

    python3 tools/style_test_frames.py <video> <fps> <parts> [--sheet sheet.jpg]
    python3 tools/style_test_frames.py <video> <fps> --joins 120,245,380   (parts of unequal length)

Reports identical neighbours (frozen frames), the step at every part join compared with the steps around it
(a seam shows as a join step far above its neighbours), and the darkest frame. Exit 1 on a frozen run of more
than half a second outside the first and last second, or a join step above 6 times its neighbours' median.
"""
import subprocess
import sys

import numpy as np

f, fps = sys.argv[1], int(sys.argv[2])
joins = None
if sys.argv[3] == "--joins":
    joins = [int(x) for x in sys.argv[4].split(",") if x.strip()]
    parts = len(joins) + 1
else:
    parts = int(sys.argv[3])
w, h = 320, 180
p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray",
                      "-"], stdout=subprocess.PIPE)
prev, diffs, means, k = None, [], [], 0
while True:
    b = p.stdout.read(w * h)
    if len(b) < w * h:
        break
    a = np.frombuffer(b, np.uint8).astype(np.int16)
    means.append(float(a.mean()))
    if prev is not None:
        diffs.append(float(np.abs(a - prev).mean()))
    prev, k = a, k + 1
p.wait()
d = np.array(diffs)
n = k
print(f"frames decoded {n}; median step {np.median(d):.4f}; darkest frame mean {min(means):.1f} at {int(np.argmin(means))}")
frozen = d == 0.0
runs, run = [], 0
for i, z in enumerate(frozen):
    # only the steps outside the first and last second count, so a run that starts in the opening is still
    # caught once it has lasted half a second inside the checked stretch
    run = run + 1 if (z and fps <= i < n - fps) else 0
    if run == int(fps * 0.5):
        runs.append(i)
print(f"identical neighbours {int(frozen.sum())}; frozen runs over 0.5 s {len(runs)} {runs[:10]}")
bad = []
for j in range(1, parts):
    b = joins[j - 1] if joins else n * j // parts      # first frame of part j: the step from b-1 to b is d[b-1]
    around = np.concatenate([d[max(b - 12, 0):b - 1], d[b:b + 11]])
    ratio = d[b - 1] / max(float(np.median(around)), 1e-3)
    if ratio > 6.0:
        bad.append((b, round(ratio, 1)))
    print(f"join {j} at frame {b}: step {d[b - 1]:.4f}, neighbours' median {np.median(around):.4f}, ratio {ratio:.2f}")
print("SEAMS", "PASS" if not bad else f"FAIL {bad}", "FROZEN", "PASS" if not runs else "FAIL")
sys.exit(1 if (bad or runs) else 0)
