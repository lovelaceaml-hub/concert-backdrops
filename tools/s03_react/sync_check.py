#!/usr/bin/env python3
"""Song 03 sync check: do the picture's light peaks land on the measured hits?

    python tools/s03_react/sync_check.py CLIP.mp4 FIRST_FRAME [--fps 60] [--families timpani,cymbal,snare]

Reads a rendered clip (frames FIRST_FRAME.. of the song at 60 fps), measures each frame's highlight light (the
mean of the brightest 2 percent of pixels, so a ring, a burst or a flash shows even in a busy frame) and, for
every hit of the chosen families inside the clip (engine/songs/s03_rich_kit/react_s03.npz), finds the frame
where the light rises most within 4 frames of the hit. Prints the offset of each, in frames.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def frame_light(path, w=480, h=270):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], check=True, capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    flat = f.reshape(len(f), -1)
    k = int(flat.shape[1] * 0.02)
    return np.sort(flat, axis=1)[:, -k:].mean(axis=1), flat.mean(axis=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("first", type=int)
    ap.add_argument("--fps", type=float, default=60.0)
    ap.add_argument("--families", default="timpani,cymbal,snare")
    ap.add_argument("--smin", type=float, default=0.4)
    a = ap.parse_args()
    sys.path.insert(0, str(ROOT / "engine" / "songs"))
    from s03_rich_kit.react import MusicReact
    R = MusicReact()
    hi, mean = frame_light(a.clip)
    n = len(hi)
    t0, t1 = a.first / a.fps, (a.first + n) / a.fps
    rise = np.diff(hi, prepend=hi[0])
    offs = []
    for fam in a.families.split(","):
        for ht, st in R.hits(fam, t0 + 0.1, t1 - 0.1, a.smin):
            hf = int(round(ht * a.fps)) - a.first
            lo, up = max(hf - 4, 1), min(hf + 5, n)
            best = lo + int(np.argmax(rise[lo:up]))
            offs.append(best - hf)
            print(f"{fam:8s} hit {ht:8.3f}s (frame {hf + a.first})  light rises most at frame {best + a.first}"
                  f"  offset {best - hf:+d}  (rise {rise[best]:.1f})")
    if offs:
        o = np.abs(np.array(offs))
        print(f"hits {len(offs)}: within 1 frame {int((o <= 1).sum())}, exact {int((o == 0).sum())}, "
              f"median |offset| {np.median(o):.1f} frames")


if __name__ == "__main__":
    main()
