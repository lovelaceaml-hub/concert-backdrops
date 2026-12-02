#!/usr/bin/env python3
"""Song 02, The Rose, "The Moonlit Rose Garden": lays the shared bookends over the 60 fps frames and encodes a part.

The shared pieces (title card, corner logo, the Earth with the nine expression lights becoming the emblem, the end
card) are drawn by the engine exactly as for the other songs (engine/songs/s02_moon_bookends.py via
engine/styles/s02_moon/film_s02m.py's Bookends) and added as light over the garden (screen blend), only while one
is on screen.

    python3 engine/styles/s02_garden/overlay_s02.py --frames 0 120 --src work/f60 --out out/part000.mp4
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "engine", "styles", "s02_moon"))
import timeline_s02 as TL                          # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", nargs=2, type=int, required=True, help="60 fps frames [a, b)")
    ap.add_argument("--src", required=True, help="folder of g%%05d.png 60 fps frames")
    ap.add_argument("--out", required=True)
    ap.add_argument("--crf", default="14")
    ap.add_argument("--no-bookends", action="store_true")
    a = ap.parse_args()
    import film_s02m as F                          # the shared bookends renderer
    bk = None if a.no_bookends else F.Bookends(1920, 1080)
    f0, f1 = a.frames
    f1 = min(f1, TL.NFRAMES)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(TL.FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", a.crf, "-pix_fmt", "yuv420p", "-g", "60",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", a.out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    last = None
    for f in range(f0, f1):
        path = os.path.join(a.src, "g%05d.png" % f)
        if os.path.exists(path):
            im = Image.open(path).convert("RGB")
            if im.size != (1920, 1080):
                im = im.resize((1920, 1080), Image.LANCZOS)
            last = np.asarray(im, np.float32)
        elif last is None:
            raise SystemExit("missing frame %s" % path)
        img = last.copy()
        t = f / TL.FPS
        if bk is not None and bk.active(t):
            ov = bk.layer(t)[::-1]                    # its layer comes bottom-up; our frames are top-down
            img = 255.0 - (255.0 - img) * (255.0 - ov) / 255.0
        if t < 0.6:                                   # the first frames come up out of black
            img *= TL.ss(0.0, 0.6, t)
        p.stdin.write(np.clip(img, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg failed")
    print("PART", a.out, f1 - f0, "frames", flush=True)


if __name__ == "__main__":
    main()
