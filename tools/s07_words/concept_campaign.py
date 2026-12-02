#!/usr/bin/env python3
"""Song 7 design (2026-12-02, "reflect the campaign"): three concept stills for
project-docs/concert-bible/songs/s07.md. "Where love reaches, no one is alone": a hillside neighbourhood at golden
afternoon; warm words go out from one home to its neighbours, to a home gone dim, to the far towns, until the
whole world is reached at dusk. Carnations, blossoms and leaves drift; kind words travel as speech bubbles of
light in many languages. Everything drawn by this file (numpy, PIL). No people.

    python tools/s07_words/concept_campaign.py --outdir project-docs/concert-bible/songs/s07
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FONTS = os.path.join(ROOT, "fonts")
sys.path.insert(0, os.path.join(ROOT, "tools", "s07_flock"))
import s07_flock as F  # noqa: E402  (text blocks and soft light only)

W, H = 1920, 1080
F.W, F.H = W, H
rgb = F.rgb
GREETING, CONSIDERATION, RESPECT_GLOW, CONCESSION = "#EA5A5E", "#EE62A6", "#97A5FA", "#62B2FA"
WORDS = {
    "Greeting": (["“How are you?”"], GREETING),
    "Consideration": (["“Can I give you a hand", "with anything?”"], CONSIDERATION),
    "Respect": (["“I’d love to hear more", "about your thoughts.”"], RESPECT_GLOW),
    "Concession": (["“Please, after you.”"], CONCESSION),
}
HELLOS = ["¿Cómo estás?", "Comment ça va ?", "Tudo bem?", "Habari yako?", "Kumusta ka?",
          "Wie geht’s?", "Come stai?", "How are you?", "Cheer up!", "Gracias", "Merci", "Asante"]


def font(name, px):
    return ImageFont.truetype(os.path.join(FONTS, name), int(px))


def sky(top, mid, hor, sun=(0.78, 0.30), sun_col="#fff1cf", glow=0.6):
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    u = np.clip(yy / 0.62, 0, 1)[..., None]
    c = np.where(u < 0.5, rgb(top) + (rgb(mid) - rgb(top)) * F.smooth(u / 0.5),
                 rgb(mid) + (rgb(hor) - rgb(mid)) * F.smooth((u - 0.5) / 0.5))
    img = np.broadcast_to(c, (H, W, 3)).copy()
    xs = np.arange(W, dtype=np.float32)[None, :]
    d2 = ((xs - sun[0] * W) ** 2 + ((yy * H - sun[1] * H) * 1.4) ** 2) / W ** 2
    g = np.exp(-d2 / 0.02) * glow + np.exp(-d2 / 0.0008) * 0.9
    img += g[..., None] * rgb(sun_col) * (1 - img)
    return img


def hills(img, rows, seed=3):
    """rows: [(base y share, amplitude, colour, haze)] back to front; returns the ridge lines (pixels)."""
    rng = np.random.default_rng(seed)
    xs = np.arange(W) / W
    ridges = []
    for (by, amp, col, haze) in rows:
        ph = rng.random(4) * 6.28
        r = by - amp * (0.5 + 0.3 * np.sin(xs * 5.1 + ph[0]) + 0.15 * np.sin(xs * 11 + ph[1])
                        + 0.05 * np.sin(xs * 29 + ph[2]))
        ry = (r * H).astype(np.float32)
        yy = np.arange(H, dtype=np.float32)[:, None]
        m = np.clip((yy - ry[None, :]) / 2.0, 0, 1)
        shade = np.clip((yy - ry[None, :]) / (H * 0.25), 0, 1)
        c = rgb(col) * (1 - 0.18 * shade[..., None])
        c = c * (1 - haze) + img * haze
        img[:] = img * (1 - m[..., None]) + c * m[..., None]
        ridges.append(ry)
    return ridges


def houses(img, specs, lit):
    """specs: [(x, y, size)] foot of the house in pixels; lit: brightness of each window 0..1 (None = dark)."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    wins = []
    for (x, y, s), k in zip(specs, lit):
        w, h = 1.3 * s, 0.9 * s
        d.rectangle([x - w / 2, y - h, x + w / 2, y], fill=(250, 238, 220, 255))
        d.polygon([(x - w / 2 - 0.12 * s, y - h), (x + w / 2 + 0.12 * s, y - h), (x, y - h - 0.6 * s)],
                  fill=(196, 112, 92, 255))
        d.rectangle([x - w / 2, y - 0.05 * s, x + w / 2, y], fill=(222, 206, 186, 255))
        wx, wy = x - 0.25 * s, y - 0.55 * h
        ws = 0.24 * s
        c = (255, 214, 140, 255) if k else (110, 112, 130, 255)
        d.rectangle([wx - ws / 2, wy - ws / 2, wx + ws / 2, wy + ws / 2], fill=c)
        d.rectangle([x + 0.18 * s, y - 0.5 * h, x + 0.38 * s, y], fill=(150, 98, 82, 255))
        wins.append((wx, wy, ws, k))
    a = np.asarray(ov, np.float32) / 255.0
    img *= 1 - a[..., 3:]
    img += a[..., :3] * a[..., 3:]
    for (wx, wy, ws, k) in wins:
        if k:
            F.add_light(img, wx, wy, ws * 1.2, rgb("#ffd48a"), 0.9 * k)
            F.add_light(img, wx, wy, ws * 4.0, rgb("#ffc070"), 0.25 * k)
    return wins


def blossom(d, x, y, r, col, rot):
    for k in range(5):
        a = rot + k * 2 * math.pi / 5
        cx, cy = x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55
        d.ellipse([cx - r * 0.5, cy - r * 0.5, cx + r * 0.5, cy + r * 0.5], fill=col)
    d.ellipse([x - r * 0.22, y - r * 0.22, x + r * 0.22, y + r * 0.22], fill=(255, 226, 150, 255))


def carnation(d, x, y, r, col):
    rng = np.random.default_rng(int(x * 7 + y))
    for k in range(14):
        a = rng.random() * 6.28
        rr = r * (0.3 + 0.7 * rng.random())
        cx, cy = x + math.cos(a) * rr * 0.5, y + math.sin(a) * rr * 0.4
        pts = [(cx + math.cos(a + j * 0.9) * r * 0.42 * (1 + 0.25 * (j % 2)),
                cy + math.sin(a + j * 0.9) * r * 0.34 * (1 + 0.25 * (j % 2))) for j in range(7)]
        d.polygon(pts, fill=col)
    d.line([(x, y + r * 0.4), (x + r * 0.1, y + r * 1.8)], fill=(96, 150, 92, 255), width=max(2, int(r * 0.12)))


def drift(img, n, seed, zone=(0, 0, 1, 1), carnations=4):
    """Blossom petals, carnations and leaves drifting on the air."""
    rng = np.random.default_rng(seed)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i in range(n):
        x = (zone[0] + (zone[2] - zone[0]) * rng.random()) * W
        y = (zone[1] + (zone[3] - zone[1]) * rng.random()) * H
        r = 6 + 16 * rng.random() ** 2
        kind = rng.random()
        if kind < 0.5:
            col = [(255, 214, 222, 230), (255, 236, 228, 230), (246, 186, 204, 230)][i % 3]
            blossom(d, x, y, r, col, rng.random() * 6.28)
        elif kind < 0.8:
            a = rng.random() * 6.28
            pts = [(x + math.cos(a) * r, y + math.sin(a) * r * 0.5), (x + math.cos(a + 1.6) * r * 0.35,
                   y + math.sin(a + 1.6) * r * 0.35), (x - math.cos(a) * r, y - math.sin(a) * r * 0.5),
                   (x + math.cos(a - 1.6) * r * 0.35, y + math.sin(a - 1.6) * r * 0.35)]
            d.polygon(pts, fill=(132, 186, 116, 220))
        else:
            d.ellipse([x - r * 0.4, y - r * 0.4, x + r * 0.4, y + r * 0.4], fill=(255, 248, 230, 200))
    for i in range(carnations):
        x = (zone[0] + (zone[2] - zone[0]) * rng.random()) * W
        y = (zone[1] + (zone[3] - zone[1]) * rng.random()) * H
        carnation(d, x, y, 22 + 14 * rng.random(), [(240, 96, 110, 240), (250, 150, 170, 240)][i % 2])
    ov = ov.filter(ImageFilter.GaussianBlur(0.6))
    a = np.asarray(ov, np.float32) / 255.0
    img *= 1 - a[..., 3:]
    img += a[..., :3] * a[..., 3:]


def bubble(img, x, y, text, col, size=26, alpha=1.0, tail=(0, 1)):
    """A speech bubble of light carrying a kind word between homes."""
    f = font("jost-latin-500-normal.ttf", size)
    tw = f.getlength(text)
    w, h = tw + size * 1.2, size * 1.8
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    c = tuple(int(v * 255) for v in rgb(col))
    d.rounded_rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], radius=h / 2, fill=(255, 250, 242, int(235 * alpha)),
                        outline=c + (int(255 * alpha),), width=3)
    d.polygon([(x - 8, y + h / 2 - 2), (x + 8, y + h / 2 - 2), (x + tail[0] * 14, y + h / 2 + 14)],
              fill=(255, 250, 242, int(235 * alpha)))
    d.text((x - tw / 2, y - size * 0.62), text, font=f, fill=(150, 70, 70, int(255 * alpha)))
    glow = np.asarray(ov.filter(ImageFilter.GaussianBlur(10)), np.float32) / 255.0
    img += (1 - np.clip(img, 0, 1)) * glow[..., 3:] * rgb(col) * 0.5 * alpha
    a = np.asarray(ov, np.float32) / 255.0
    img *= 1 - a[..., 3:]
    img += a[..., :3] * a[..., 3:]


def arc(img, a, b, col, k=1.0, lift=0.25, width=3.0):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pts = []
    for u in np.linspace(0, 1, 60):
        x = a[0] + (b[0] - a[0]) * u
        y = a[1] + (b[1] - a[1]) * u - math.sin(math.pi * u) * abs(b[0] - a[0]) * lift
        pts.append((x, y))
    c = tuple(int(v * 255) for v in rgb(col))
    d.line(pts, fill=c + (int(230 * k),), width=int(width))
    glow = np.asarray(ov.filter(ImageFilter.GaussianBlur(7)), np.float32) / 255.0
    img += (1 - np.clip(img, 0, 1)) * glow[..., 3:] * rgb(col) * 1.2
    al = np.asarray(ov, np.float32)[..., 3:] / 255.0
    img *= 1 - al
    img += al * rgb(col)


def neighbourhood(img, ridges, n, seed, y_from, y_to, size=(26, 70), lit_share=0.0, dark_ones=()):
    rng = np.random.default_rng(seed)
    specs = []
    for i in range(n):
        x = rng.random() * W
        r = ridges[min(int(rng.random() * len(ridges)), len(ridges) - 1)]
        y = float(r[int(x) % W]) + 6 + rng.random() * 30
        if not (y_from * H < y < y_to * H):
            continue
        s = size[0] + (size[1] - size[0]) * (y - y_from * H) / ((y_to - y_from) * H)
        specs.append((x, y, s))
    specs.sort(key=lambda q: q[1])
    lit = [1.0 if (rng.random() < lit_share and i not in dark_ones) else 0.0 for i in range(len(specs))]
    return specs, lit


def text(img, name, y=0.22, size=None):
    lines, col = WORDS[name]
    blk = F.text_block(lines, label=name, label_color=col, glow_color=col,
                       size=size or (150 if len(lines) == 1 else 116))
    # a warm cream wash behind the words (the campaign's light), so they read on any sky
    F.put_text(img, blk, 0.5, y, 1.0, 1.0, 1.6)


def still_1():
    """Golden afternoon: a quiet hillside neighbourhood; one home is warm (a carnation on its sill); the rest are
    dim, and one far home sits alone. A first kind word leaves the warm home."""
    img = sky("#9cb7d6", "#f5dcb6", "#f8e6c8", sun=(0.80, 0.26))
    ridges = hills(img, [(0.52, 0.10, "#cdb7c2", 0.55), (0.60, 0.08, "#b6c79e", 0.35), (0.70, 0.07, "#a9c08c", 0.15),
                         (0.86, 0.08, "#9bb57e", 0.0)])
    specs, lit = neighbourhood(img, ridges[1:], 60, 4, 0.50, 0.95, lit_share=0.0)
    wins = houses(img, specs, lit)
    hx, hy = W * 0.30, H * 0.93
    houses(img, [(hx, hy, 150)], [1.0])
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for k in range(3):
        carnation(d, hx - 70 + k * 18, hy - 132, 16, (240, 96, 110, 255))
    a = np.asarray(ov, np.float32) / 255.0
    img *= 1 - a[..., 3:]
    img += a[..., :3] * a[..., 3:]
    F.add_light(img, hx - 40, hy - 120, 120, rgb("#ffcf8a"), 0.35)
    drift(img, 26, 8, zone=(0.05, 0.35, 0.6, 0.95), carnations=2)
    bubble(img, hx + 230, hy - 330, "How are you?", GREETING, size=30)
    arc(img, (hx + 40, hy - 160), (hx + 230, hy - 300), GREETING, lift=0.2, width=3)
    return img


def still_2():
    """The biggest moment, the long lift: "Please, after you." The kind words travel town to town; streams of
    warm light give way to each other at the crossings and flow on; blossoms fill the air."""
    img = sky("#8ea3cf", "#f3c9a4", "#f8dcb6", sun=(0.62, 0.40), glow=0.8)
    ridges = hills(img, [(0.55, 0.08, "#c9a9b8", 0.5), (0.63, 0.07, "#b9b98e", 0.3), (0.74, 0.07, "#a4b884", 0.1),
                         (0.90, 0.06, "#97ae78", 0.0)])
    specs, lit = neighbourhood(img, ridges, 140, 9, 0.48, 0.98, size=(14, 56), lit_share=1.0)
    wins = houses(img, specs, lit)
    rng = np.random.default_rng(3)
    pts = [(w[0], w[1]) for w in wins]
    for i in range(0, len(pts) - 1, 3):
        j = min(len(pts) - 1, i + 1 + int(rng.random() * 6))
        arc(img, pts[i], pts[j], [GREETING, CONSIDERATION, RESPECT_GLOW, CONCESSION][i % 4], lift=0.18, width=2.5)
    for k, tx in enumerate(HELLOS[:7]):
        bubble(img, W * (0.08 + 0.13 * k), H * (0.50 + 0.06 * math.sin(k * 1.7)), tx,
               [GREETING, CONSIDERATION, RESPECT_GLOW, CONCESSION][k % 4], size=22)
    drift(img, 70, 12, zone=(0, 0.35, 1, 1), carnations=6)
    text(img, "Concession", y=0.20)
    return img


def still_3():
    """Just before the ending, dusk: from high above, every town is warm, kind words join them across the land,
    and the horizon curves: the whole world is reached (it is about to gather into the Earth and the emblem)."""
    img = sky("#3d4478", "#c58aa0", "#f2c39a", sun=(0.5, 0.47), sun_col="#ffd9a8", glow=0.9)
    yy = np.arange(H, dtype=np.float32)[:, None]
    xs = np.arange(W, dtype=np.float32)[None, :]
    curve = H * 0.50 + ((xs - W / 2) / W) ** 2 * H * 0.35
    land = np.clip((yy - curve) / 3.0, 0, 1)
    depth = np.clip((yy - curve) / (H * 0.5), 0, 1)
    lc = rgb("#7a6b86") * (1 - depth[..., None]) + rgb("#5d5a78") * depth[..., None]
    img[:] = img * (1 - land[..., None]) + lc * land[..., None]
    rng = np.random.default_rng(21)
    towns = []
    for i in range(46):
        x = rng.random() * W
        y = float(curve[0, int(x)]) + (0.02 + 0.45 * rng.random() ** 1.3) * H
        if y > H:
            continue
        towns.append((x, y, 1.0 + 3.0 * (y - H * 0.5) / (H * 0.5)))
    for i, (x, y, s) in enumerate(towns):
        d = sorted(((x - a) ** 2 + (y - b) ** 2, j) for j, (a, b, _) in enumerate(towns) if j != i)
        for _, j in d[:2]:
            arc(img, (x, y), towns[j][:2], [GREETING, CONSIDERATION, RESPECT_GLOW, CONCESSION][(i + j) % 4], k=0.8,
                lift=0.12, width=1.5 + s * 0.6)
    for (x, y, s) in towns:
        for m in range(int(4 + 3 * s)):
            F.add_light(img, x + (rng.random() - 0.5) * 30 * s, y + (rng.random() - 0.5) * 10 * s, 1.5 + s * 0.6,
                        rgb("#ffd48a"), 1.0)
        F.add_light(img, x, y, 14 * s, rgb("#ffc070"), 0.35)
    drift(img, 40, 31, zone=(0, 0.05, 1, 0.6), carnations=4)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", required=True)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    for name, fn in (("still-1.jpg", still_1), ("still-2.jpg", still_2), ("still-3.jpg", still_3)):
        img = fn()
        p = os.path.join(a.outdir, name)
        Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p, quality=84)
        print(p, os.path.getsize(p) // 1024, "KB")


if __name__ == "__main__":
    main()
