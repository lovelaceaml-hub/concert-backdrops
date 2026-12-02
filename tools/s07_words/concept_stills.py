#!/usr/bin/env python3
"""Song 7 redesign (2026-12-02, "the words come first"): three concept stills for
project-docs/concert-bible/songs/s07.md. The sea of clouds (tools/s07_flock) is only the setting; the subject is
the Words of Mother's Love and the peace they bring: lonely lights far apart, joined by Greeting, carried by
Consideration, heard by Respect, and sent home together by Concession.

    python tools/s07_words/concept_stills.py --outdir project-docs/concert-bible/songs/s07
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "s07_flock"))
import s07_flock as F  # noqa: E402
from music_react_s07 import React  # noqa: E402

WORDS = {   # exact campaign wording and colours (engine/p3d/words.py)
    "Greeting": (["“How are you?”"], "#EA5A5E", "#EA5A5E"),
    "Consideration": (["“Can I give you a hand", "with anything?”"], "#EE62A6", "#EE62A6"),
    "Respect": (["“I’d love to hear more", "about your thoughts.”"], "#667AF6", "#97A5FA"),
    "Concession": (["“Please, after you.”"], "#62B2FA", "#62B2FA"),
}


def lights_layout(n=34, seed=5):
    r = np.random.default_rng(seed)
    z = 7 + 90 * r.random(n) ** 1.4                    # resting on the cloud tops, far apart
    x = (r.random(n) - 0.5) * (1.0 * z + 8)
    return np.c_[x, z]


def proj(cam, x, z, y=0.25):
    h, pitch, side, roll, f = cam
    dy, dz = y - h, z
    cp, sp = math.cos(pitch), math.sin(pitch)
    yc = dy * cp + dz * sp
    zc = -dy * sp + dz * cp
    return F.W / 2 + f * (x - side) / zc, F.H * 0.5 - f * yc / zc, f / zc


def paint_lines(img, segs, width):
    """Lines painted in their true colours with a soft glow (light alone would wash out on golden clouds)."""
    from PIL import ImageDraw, ImageFilter
    ov = Image.new("RGBA", (F.W, F.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for (a, b, col, w) in segs:
        c = tuple(int(v * 255) for v in F.rgb(col)) + (235,)
        d.line([a, b], fill=c, width=max(1, int(w * width)))
    glow = np.asarray(ov.filter(ImageFilter.GaussianBlur(6)), np.float32) / 255.0
    L = np.asarray(ov, np.float32) / 255.0
    img += (1 - np.clip(img, 0, 1)) * glow[..., :3] * glow[..., 3:] * 1.2
    al = L[..., 3:]
    img *= 1 - al
    img += L[..., :3] * al


def draw_lights(img, cam, pts, warm, threads=(), path=0.0):
    """warm: 0 cold and alone .. 1 warm gold; threads: colours of the light that joins them (one per word given);
    path: 0 scattered .. 1 gathered into one wide river of light flowing to the sun (home)."""
    order = np.argsort(pts[:, 1])
    P = []
    for rank, i in enumerate(order):
        x, z = pts[i]
        if path > 0:
            x = x * (1 - 0.8 * path) + (1.2 * math.sin(rank * 0.9)) * path
        P.append(proj(cam, x, z))
    segs = []
    for k, colr in enumerate(threads):
        for i in range(len(P)):
            if path > 0.5:
                js = [i + 1, i + 2] if i + 2 < len(P) else ([i + 1] if i + 1 < len(P) else [])
            else:
                d = sorted(((P[i][0] - P[m][0]) ** 2 + (P[i][1] - P[m][1]) ** 2, m) for m in range(len(P)) if m != i)
                js = [d[k % 3][1]]
            for j in js:
                a, b = P[i], P[j]
                off = (k - (len(threads) - 1) / 2) * max(1.5, min(a[2], b[2]) * 0.03)
                segs.append(((a[0], a[1] + off), (b[0], b[1] + off), colr, max(1.0, min(a[2], b[2]) * 0.02)))
    if segs:
        paint_lines(img, segs, 1.0)
    for (sx, sy, s) in P:
        c = F.rgb("#8fb0f0") * (1 - warm) + F.rgb("#ffcf70") * warm
        F.add_light(img, sx, sy, max(3.0, s * 0.06), F.rgb("#fff6e4"), 1.4)
        F.add_light(img, sx, sy, max(10.0, s * 0.30), c, 0.45 + 0.4 * warm)
    return P


def still(t, words=None, warm=0.0, threads=(), path=0.0, haze=0.0):
    Wd = F.World()
    img, hy, cam = F.render_world(Wd, t)
    if haze > 0:   # the cold of loneliness: the gold drained to a grey-blue chill
        img = img * (1 - 0.6 * haze) + F.rgb("#4c5878") * 0.6 * haze
    draw_lights(img, cam, lights_layout(), warm, threads, path)
    if words:
        lines, col, glow = WORDS[words]
        blk = F.text_block(lines, label=words, label_color=glow, glow_color=glow, size=180 if len(lines) == 1 else 140)
        F.put_text(img, blk, 0.5, 0.30, 1.0, 1.0, 1.8)
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", required=True)
    a = ap.parse_args()
    F.R = React()
    F.H, F.W = 1080, 1920
    os.makedirs(a.outdir, exist_ok=True)
    shots = [
        # 1: the opening of the world: lonely lights far apart, cold, a grey wind over the golden clouds
        ("still-1.jpg", still(30.0, None, warm=0.0, haze=0.8)),
        # 2: the biggest moment: Concession fills the sky; the lights give way and flow home together
        ("still-2.jpg", still(178.0, "Concession", warm=1.0, threads=("#EA5A5E", "#EE62A6", "#97A5FA", "#62B2FA"),
                              path=0.75)),
        # 3: just before the ending: dusk, every light warm and joined, the four colours woven between them
        ("still-3.jpg", still(226.0, None, warm=1.0, threads=("#EA5A5E", "#EE62A6", "#97A5FA", "#62B2FA"),
                              path=1.0)),
    ]
    for name, arr in shots:
        p = os.path.join(a.outdir, name)
        Image.fromarray(arr).save(p, quality=82)
        print(p, os.path.getsize(p) // 1024, "KB")


if __name__ == "__main__":
    main()
