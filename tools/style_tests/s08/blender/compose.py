"""Song 8 film: turn Blender's frames into a video part. Adds a gentle glow, a soft vignette, the fade from
black, the dim under the title card and the settle into the ending, then screen-blends the shared bookends layer
(title card, corner logo, Earth-to-emblem ending, end card from engine/concert_bookends.py) on top.

    python tools/style_tests/s08/blender/compose.py --timeline timeline.json --frames frames --range 0 450 \
        --out part00.mp4 [--bookends bk.mp4]
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image
from scipy import ndimage

W, H = 1920, 1080


def ss(a, b, x):
    u = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--frames", required=True)
    ap.add_argument("--range", nargs=2, type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--bookends", default="")
    ap.add_argument("--stills", default="", help="write PNGs to this folder instead of a video")
    a = ap.parse_args()
    tl = json.load(open(a.timeline))
    T, BKP, fps = tl["T"], tl["BKP"], tl["fps"]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vign = (1.0 - 0.22 * ((xx / W - 0.5) ** 2 * 1.4 + (yy / H - 0.5) ** 2 * 2.0))[..., None]
    bk = None
    if a.bookends:
        bk = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.bookends, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                              stdout=subprocess.PIPE)
    ff = None
    if not a.stills:
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", str(fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                               "-c:v", "libx264", "-preset", "medium", "-crf", "10", "-pix_fmt", "yuv420p", "-g", "120",
                               "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                               "-color_range", "tv", a.out], stdin=subprocess.PIPE)
    else:
        os.makedirs(a.stills, exist_ok=True)
    t0 = time.time()
    f0, f1 = a.range
    for f in range(f0, f1):
        t = f / fps
        img = np.asarray(Image.open(os.path.join(a.frames, f"f{f:05d}.png")).convert("RGB"), np.float32) / 255.0
        # glow from the brightest light only (the words stay readable)
        q = np.clip(img[::4, ::4] - 0.78, 0, None)
        bl = ndimage.gaussian_filter(q, (4, 4, 0)) * 0.8 + ndimage.gaussian_filter(q, (14, 14, 0)) * 0.9
        bl = np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(bl[..., c])).resize((W, H), Image.BILINEAR))
                       for c in range(3)], -1)
        img = img + bl * 0.9
        settle = 1.0 - 0.75 * ss(T["climax"] + 1.5, T["climax"] + 6.5, t)
        card = 1.0 - 0.5 * (1 - ss(BKP["title"][2] - 1.0, BKP["title"][3] + 0.6, t))
        expo = (0.0 + 1.0 * ss(0.0, 3.0, t)) * settle * card
        img = np.clip(img * vign * expo, 0, 1)
        if bk is not None:
            raw = bk.stdout.read(W * H * 3)
            if len(raw) == W * H * 3:
                b = np.clip((np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.float32) / 255.0 - 0.012) / 0.988,
                            0, 1)
                img = 1.0 - (1.0 - img) * (1.0 - b)
        out = (img * 255 + 0.5).astype(np.uint8)
        if ff:
            ff.stdin.write(out.tobytes())
        else:
            Image.fromarray(out).save(os.path.join(a.stills, f"c{f:05d}.png"))
        if (f - f0) % 120 == 0:
            print(f"compose {f} ({f - f0}/{f1 - f0}) {time.time() - t0:.0f}s", flush=True)
    if ff:
        ff.stdin.close()
        if ff.wait() != 0:
            sys.exit("ffmpeg failed")
    print("done", a.out, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
