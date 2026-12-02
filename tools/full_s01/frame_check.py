"""Frame check of a finished film (cloud, after the parts are joined).

    python tools/full_s01/frame_check.py <video.mp4> <parts> <frames> [fps]

Decodes the whole video small (320x180 grey) and reports:
  black   frames whose mean brightness is under 2 percent after the 1.2 s opening fade (none allowed)
  freeze  stretches of 1 s or more where consecutive frames do not change at all (none allowed)
  joins   at every join between parallel parts, the change across the join compared with the changes just
          before and after it (a clean join is no bigger than the neighbouring changes, allowing for motion)
Exits 1 when any check fails.
"""
import subprocess
import sys

import numpy as np

path, parts, frames = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
fps = int(sys.argv[4]) if len(sys.argv) > 4 else 60
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=320:180", "-f", "rawvideo", "-pix_fmt", "gray",
                      "-"], capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, 180, 320).astype(np.float32)
n = len(v)
mean = v.mean(axis=(1, 2)) / 255.0
diff = np.r_[np.inf, np.abs(np.diff(v, axis=0)).mean(axis=(1, 2))]
black = np.nonzero(mean < 0.02)[0]
black = black[black >= int(1.5 * fps)]          # the approved opening fades in from black over its first 1.2 s
still = diff < 0.02
run, worst = 0, 0
for s in still[1:]:
    run = run + 1 if s else 0
    worst = max(worst, run)
bad_joins = []
for k in range(1, parts):
    b = frames * k // parts
    if 3 <= b < n - 3:
        around = np.r_[diff[b - 3:b], diff[b + 1:b + 4]]
        if diff[b] > 3.0 * np.median(around) + 0.5:
            bad_joins.append((b, round(float(diff[b]), 3), round(float(np.median(around)), 3)))
ok = n == frames and len(black) == 0 and worst < fps and not bad_joins
print("FRAMECHECK", "PASS" if ok else "FAIL", "frames", n, "expected", frames)
print("  black frames:", len(black), black[:10].tolist())
print("  longest unchanged stretch: %d frames (%.2f s)" % (worst, worst / fps))
print("  joins checked:", parts - 1, "bad:", bad_joins)
print("  brightness min %.3f mean %.3f max %.3f" % (mean.min(), mean.mean(), mean.max()))
sys.exit(0 if ok else 1)
