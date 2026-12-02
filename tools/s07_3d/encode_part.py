"""Song 7 3D film: lay the shared bookends over the Blender frames of one part and encode it (1080p60).

The title card, corner logo and Earth-to-emblem ending come from the engine (engine/concert_bookends.py via
engine/songs/s07_bookends.py), composed exactly as the earlier Song 7 films did (tools/s07_flock compose()).
Frames from 235 s on have no Blender picture: the shared Earth ending fills them.

    S07_BOOKENDS=1 FEATURES=... python tools/s07_3d/encode_part.py --range 0 120 --frames out/frames --out part.mp4
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "s07_flock"))
import s07_flock as F  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--range", nargs=2, type=int, required=True)
    ap.add_argument("--frames", default="out/frames")
    ap.add_argument("--out", default="out/part.mp4")
    ap.add_argument("--res", type=int, default=1080)
    ap.add_argument("--crf", type=int, default=16)
    a = ap.parse_args()
    H = a.res
    W = H * 16 // 9
    F.H, F.W = H, W
    bk = F.Bookends() if os.environ.get("S07_BOOKENDS") == "1" else None
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "60",
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf), "-pix_fmt", "yuv420p",
           "-x264-params", "keyint=120:min-keyint=1", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", a.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    A, B = a.range
    black = np.zeros((H, W, 3), np.float32)
    for f in range(A, B):
        t = f / 60.0
        p = os.path.join(a.frames, f"f{f:05d}.png")
        if os.path.exists(p):
            world = np.asarray(Image.open(p).convert("RGB"), np.float32) / 255.0
        elif t >= F.BK_WORLD + 0.5:
            world = black
        else:
            raise SystemExit(f"missing Blender frame {f}")
        if bk is not None and bk.needed(t):
            world = F.compose(world, bk.frame(t), t)
        ff.stdin.write((np.clip(world, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    ff.stdin.close()
    sys.exit(ff.wait())


if __name__ == "__main__":
    main()
