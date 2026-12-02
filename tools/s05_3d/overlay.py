#!/usr/bin/env python3
"""Song 5 "Blessings above the clouds": lays the shared 2D bookends over the rendered 3D frames and encodes a part.

The concert's shared pieces stay identical across the nine songs, so they are drawn the same way as before
(engine/songs/s05_pond_cards.py, the shared layout): the opening title card over the clouds before sunrise, the corner
logo in the calm stretches (with a soft shade so its white letters read on the bright morning), and the ending:
the sky's light settles into the pastel end-card sky while the Earth forms, the nine expression lights circle
it, it becomes the globe of the emblem, and the end card holds through the calm 15 seconds.

    python3 tools/s05_3d/overlay.py --frames 0 120 --src work/s05_film/frames --out work/s05_film/part00.mp4
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "engine"))
import timeline as TL                              # noqa: E402
import paper as PP                                 # noqa: E402
from songs import s05_pond_cards as CARDS2D         # noqa: E402
from songs import s05_square as SQ                  # noqa: E402  (its end-card sky and glow, shared look)

T, R, ss = TL.T, TL.R, TL.ss


def nine_start(i):
    """Where each of the nine lights rises from: the clouds at the bottom of the frame."""
    return 960 + (i - 4) * 70, 760 - 25 * abs(i - 4)


def bloom(img, k=0.32, thresh=0.72):
    """A soft glow round the brightest light (the sun, the lit words, the petals), as a lens would."""
    hh, ww = img.shape[:2]
    hi = np.clip((img - thresh) / (1 - thresh), 0, 1)
    small = Image.fromarray((hi * 255).astype(np.uint8)).resize((ww // 8, hh // 8), Image.BILINEAR)
    from PIL import ImageFilter
    a = np.asarray(small.filter(ImageFilter.GaussianBlur(6)).resize((ww, hh), Image.BILINEAR), np.float32) / 255.0
    b = np.asarray(small.filter(ImageFilter.GaussianBlur(18)).resize((ww, hh), Image.BILINEAR), np.float32) / 255.0
    g = (0.6 * a + 0.4 * b) * k
    img[:] = 1 - (1 - img) * (1 - g)
    return img


def compose(img, t):
    P = PP.Paper(k=1.0)
    P.img = img
    k, hh, ww = 1.0, img.shape[0], img.shape[1]
    bloom(img)
    # ---- the ending: the morning settles into the end card's pastel sky
    wash = 0.55 * ss(T["gather"], T["gather"] + 4.0, t) + 0.45 * ss(T["morph"] - 0.4, T["done"], t)
    if wash > 0.003:
        img[:] = img * (1 - wash) + SQ.card_sky(k, hh, ww, t) * wash
    gk = ss(T["gather"], T["gather"] + 4.0, t) * (1 - ss(T["morph"], T["done"], t))
    if gk > 0:
        SQ.glow(img, 960 * k, CARDS2D.EMB_C[1] * k, 160 * k, "#FFF0C8", 0.4 * gk)
    # ---- the title card over the clouds before sunrise
    CARDS2D.draw_title_card(P, t, R, *T["title"])
    CARDS2D.orbit_lights(P, t, R, T, nine_start)
    CARDS2D.draw_world_to_emblem(P, t, R, T)
    CARDS2D.draw_end_card(P, t, T)
    # ---- the corner logo with a soft shade under its white lettering
    ck = max(ss(a, a + 1.2, t) * (1 - ss(b - 1.0, b, t)) for a, b in TL.CORNER)
    if ck > 0.01:
        y0, x1 = int(760 * k), int(900 * k)
        yy_, xx_ = np.ogrid[y0:hh, 0:x1]
        g = np.exp(-(((xx_ - 300 * k) / (420 * k)) ** 2 + ((yy_ - 1000 * k) / (150 * k)) ** 2)).astype(np.float32)
        img[y0:hh, :x1] *= 1 - (0.42 * ck * g)[..., None] * np.array([1.0, 1.0, 0.9], np.float32)
    CARDS2D.draw_corner(P, t, TL.CORNER)
    # the first frames come up out of black; nothing undefined reaches the picture
    if t < 0.6:
        img *= ss(0.0, 0.6, t)
    np.nan_to_num(img, copy=False, nan=0.5, posinf=1.0, neginf=0.0)
    return P.rgb8()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", nargs=2, type=int, required=True)
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--crf", default="14")
    a = ap.parse_args()
    f0, f1 = a.frames
    f1 = min(f1, TL.NFRAMES)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(TL.FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", a.crf, "-pix_fmt", "yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", a.out]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(f0, f1):
        im = Image.open(os.path.join(a.src, f"f{f:05d}.png")).convert("RGB")
        if im.size != (1920, 1080):
            im = im.resize((1920, 1080), Image.LANCZOS)
        img = np.asarray(im, np.float32) / 255.0
        p.stdin.write(compose(img.copy(), f / TL.FPS).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg failed")
    print("PART", a.out, f1 - f0, "frames")


if __name__ == "__main__":
    main()
