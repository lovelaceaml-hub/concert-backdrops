#!/usr/bin/env python3
"""Song 5 design (concert bible, 2026-12-02): three concept stills of "The Sunrise Pond of Blessing", drawn fresh.

A lotus pond at sunrise, seen low across the water: blessings travel as rays of the rising sun, a bowed bud is
lifted and opens into a bright face of light, flowers turn to listen, the whole pond blooms in the nine colours,
and the light gathers into the Earth for the shared ending. Soft luminous painting (gradients, mist, glow), no
paper and no people. Pure numpy and Pillow.

    python3 tools/s05_design/stills.py [out_dir]     writes still-1.jpg (the world opens), still-2.jpg (the biggest
                                                     moment), still-3.jpg (just before the ending), 1920x1080
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W, H = 1920, 1080
SS = 2
HORIZON = 600.0
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]


def rgb(h):
    if not isinstance(h, str):
        return np.asarray(h, np.float32)
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def mixc(a, b, k):
    a = rgb(a) if isinstance(a, str) else a
    b = rgb(b) if isinstance(b, str) else b
    return a * (1 - k) + b * k


class Canvas:
    def __init__(self):
        self.img = np.zeros((H, W, 3), np.float32)

    def gradient(self, stops):
        """Vertical gradient: stops [(y, colour), ...]."""
        y = np.arange(H, dtype=np.float32)
        ys = [s[0] for s in stops]
        cols = np.stack([rgb(s[1]) if isinstance(s[1], str) else s[1] for s in stops])
        for c in range(3):
            self.img[:, :, c] = np.interp(y, ys, cols[:, c])[:, None]

    def mask(self, polys, blur=0.0):
        m = Image.new("L", (W * SS, H * SS), 0)
        d = ImageDraw.Draw(m)
        for p in polys:
            d.polygon([(float(x) * SS, float(y) * SS) for x, y in p], fill=255)
        m = m.resize((W, H), Image.BOX)
        if blur > 0:
            m = m.filter(ImageFilter.GaussianBlur(blur))
        return np.asarray(m, np.float32) / 255.0

    def fill(self, polys, col, alpha=1.0, blur=0.0):
        m = self.mask(polys, blur)[..., None] * alpha
        c = rgb(col) if isinstance(col, str) else np.asarray(col, np.float32)
        self.img = self.img * (1 - m) + c * m

    def fill_grad(self, polys, top_col, bot_col, y0, y1, alpha=1.0, blur=0.0):
        m = self.mask(polys, blur)[..., None] * alpha
        y = np.clip((np.arange(H, dtype=np.float32) - y0) / max(y1 - y0, 1), 0, 1)[:, None, None]
        c = rgb(top_col) * (1 - y) + rgb(bot_col) * y
        self.img = self.img * (1 - m) + c * m

    def glow(self, x, y, r, col, k, sx=1.0, sy=1.0):
        x0, x1 = int(max(x - 3 * r * sx, 0)), int(min(x + 3 * r * sx, W))
        y0, y1 = int(max(y - 3 * r * sy, 0)), int(min(y + 3 * r * sy, H))
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        g = np.exp(-(((xx - x) / sx) ** 2 + ((yy - y) / sy) ** 2) / (2 * r * r)) * k
        c = rgb(col) if isinstance(col, str) else np.asarray(col, np.float32)
        self.img[y0:y1, x0:x1] += c * g[..., None]

    def screen(self, layer, k=1.0):
        self.img = 1 - (1 - self.img) * (1 - np.clip(layer, 0, 1) * k)

    def out(self):
        a = np.maximum(self.img, 0)
        a = np.where(a < 0.8, a, 0.8 + 0.2 * (1 - np.exp(-(a - 0.8) / 0.2)))   # highlights roll off, never clip flat
        return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def petal(cx, cy, length, width, ang, n=24):
    """A pointed lotus petal from its base (cx, cy) along angle ang (radians, 0 = up)."""
    t = np.linspace(0, math.pi, n)
    x = np.concatenate([width * np.sin(t), -width * np.sin(t[::-1])])
    y = np.concatenate([-length * (1 - np.cos(t)) / 2, -length * (1 - np.cos(t[::-1])) / 2])
    x = x * (1 - 0.35 * (-y / length) ** 3)        # narrower toward the tip
    c, s = math.cos(ang), math.sin(ang)
    return np.stack([cx + x * c - y * s, cy + x * s + y * c], 1)


def ellipse(cx, cy, rx, ry, n=80, notch=0.0):
    a = np.linspace(0, 2 * math.pi, n)
    pts = np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)
    if notch > 0:     # the cut in a lily pad
        keep = np.abs(((a - notch) + math.pi) % (2 * math.pi) - math.pi) > 0.22
        pts = np.concatenate([[[cx, cy]], pts[keep]])
    return pts


def lotus(C, x, y, size, open_k, tint, glow_k=0.0, bow=0.0, face=0.0):
    """A lotus from a closed bud (open_k 0) to a full flower (1); bow tilts a weighed-down bud; face turns it."""
    stem_top = (x + 40 * bow * size / 100 + face * 10, y - 0.0)
    if glow_k > 0:
        C.glow(x, y - size * 0.45, size * 0.9, mixc(tint, "#FFF1C9", 0.5), glow_k * 0.6)
    rows = [(0.55 + 0.45 * open_k, 7, 0.95, 0.30), (0.25 + 0.55 * open_k, 6, 0.85, 0.27), (0.05 + 0.30 * open_k, 5, 0.70, 0.22)]
    base_ang = bow * 0.9 + face * 0.25
    for spread, n, L, wdt in rows:
        for i in range(n):
            u = (i + 0.5) / n - 0.5
            ang = base_ang + u * 2.4 * spread
            p = petal(stem_top[0], stem_top[1], size * L, size * wdt * (0.6 + 0.4 * open_k), ang)
            C.fill_grad([p], mixc("#FFFFFF", tint, 0.35), mixc(tint, "#FFF6EE", 0.10), y - size, y, 1.0)
            # a soft line down the middle of each petal
            mid = petal(stem_top[0], stem_top[1], size * L * 0.92, size * wdt * 0.12, ang)
            C.fill([mid], mixc(tint, "#FFFFFF", 0.6), 0.35)
    if open_k > 0.4:
        C.glow(stem_top[0], stem_top[1] - size * 0.25, size * 0.28, "#FFE08A", 0.9 * open_k)
        C.fill([ellipse(stem_top[0], stem_top[1] - size * 0.22, size * 0.12, size * 0.07)], "#F6CE46", 1.0)


def pad(C, x, y, r, col, rim):
    C.fill([ellipse(x, y, r, r * 0.26, notch=0.6)], col, 1.0)
    C.fill([ellipse(x - r * 0.08, y - r * 0.04, r * 0.82, r * 0.18, notch=0.6)], mixc(col, rim, 0.35), 0.6)


def water_shimmer(C, y0, sun_x, col, k, seed=1):
    """Horizontal glints on the water, gathered into a path under the sun."""
    rng = np.random.default_rng(seed)
    layer = np.zeros((H, W, 3), np.float32)
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    for _ in range(900):
        y = y0 + (H - y0) * rng.random() ** 1.6
        depth = (y - y0) / (H - y0)
        spread = 60 + 700 * depth
        x = sun_x + rng.normal(0, spread) if rng.random() < 0.7 else rng.uniform(0, W)
        L = (6 + 40 * depth) * rng.uniform(0.4, 1.2)
        d.line([(x - L, y), (x + L, y)], fill=int(120 + 135 * rng.random()), width=max(1, int(1 + 3 * depth)))
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
    layer += m[..., None] * (rgb(col) if isinstance(col, str) else col)
    C.screen(layer, k)


def mist(C, y, thick, k, col="#FFF1EA", seed=2):
    rng = np.random.default_rng(seed)
    polys = []
    for i in range(9):
        cx = rng.uniform(-100, W + 100)
        polys.append(ellipse(cx, y + rng.normal(0, thick * 0.3), rng.uniform(250, 520), thick * rng.uniform(0.3, 0.6)))
    C.fill(polys, col, k, blur=thick * 0.6)


def sun(C, x, y, r, rays_k, n_rays=0, rot=0.0):
    C.glow(x, y, r * 4.0, "#FFB46A", 0.22)
    C.glow(x, y, r * 1.6, "#FFE2A0", 0.45)
    if n_rays:
        layer = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(layer)
        for i in range(n_rays):
            a = rot + i * 2 * math.pi / n_rays
            w = 0.035 + 0.02 * (i % 3)
            L = 1700
            d.polygon([(x, y), (x + L * math.cos(a - w), y + L * math.sin(a - w)),
                       (x + L * math.cos(a + w), y + L * math.sin(a + w))], fill=90 + 40 * (i % 2))
        m = np.asarray(layer.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255.0
        C.screen(m[..., None] * rgb("#FFE6B8"), rays_k)
    C.fill([ellipse(x, y, r, r)], np.array([1.7, 1.6, 1.3], np.float32), 1.0)


def reflect(C, y_line, strength=0.35, blur=3.0):
    """Mirrors everything above the waterline into the water, softened."""
    above = C.img[int(y_line - (H - y_line)):int(y_line)][::-1]
    h = above.shape[0]
    region = C.img[int(y_line):int(y_line) + h]
    im = Image.fromarray((np.clip(above, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))
    refl = np.asarray(im, np.float32) / 255.0
    fade = np.linspace(1, 0.2, h)[:, None, None]
    region[:] = region * (1 - strength * fade) + refl[:region.shape[0]] * strength * fade


def words(C, label, line1, line2, col, y=170, alpha=1.0):
    fonts = os.path.join(ROOT, "fonts")
    img = Image.fromarray((np.clip(C.img, 0, 1) * 255).astype(np.uint8))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lf = ImageFont.truetype(os.path.join(fonts, "jost-latin-500-normal.ttf"), 26)
    pf = ImageFont.truetype(os.path.join(fonts, "cormorant-garamond-latin-600-italic.ttf"), 56)
    c = tuple(int(v * 255) for v in rgb(col))
    d.text((W / 2, y), "  ".join(label.upper()), font=lf, fill=c + (int(255 * alpha),), anchor="ms")
    d.text((W / 2, y + 66), line1, font=pf, fill=(255, 250, 240, int(255 * alpha)), anchor="ms")
    d.text((W / 2, y + 128), line2, font=pf, fill=(255, 250, 240, int(255 * alpha)), anchor="ms")
    halo = lay.filter(ImageFilter.GaussianBlur(10))
    img = Image.alpha_composite(img.convert("RGBA"), Image.fromarray(
        (np.asarray(halo, np.float32) * np.array([1, 1, 1, 0.9])).astype(np.uint8)))
    img = Image.alpha_composite(img, lay)
    C.img = np.asarray(img.convert("RGB"), np.float32) / 255.0


# ================================================================= the three stills

def still_1():
    """The world opens (about 0:12): the last stars over a misty pond, the first line of gold on the horizon,
    closed buds asleep on the water; on the left one bud bowed low under a heavy, dark dewdrop."""
    C = Canvas()
    C.gradient([(0, "#1E1B4E"), (300, "#4A2F78"), (520, "#B5658E"), (HORIZON, "#F3A27A"), (HORIZON + 1, "#3C3A72"),
                (H, "#18173E")])
    rng = np.random.default_rng(5)
    for _ in range(220):
        x, y = rng.uniform(0, W), rng.uniform(0, 430) ** 1.0
        C.glow(x, y, rng.uniform(0.6, 1.6), "#FFFFFF", rng.uniform(0.3, 1.0) * (1 - y / 520))
    C.glow(1180, HORIZON, 120, "#FFB070", 0.7, sx=4.0, sy=0.35)
    C.fill([np.array([[0, HORIZON], [W, HORIZON], [W, HORIZON + 2.5], [0, HORIZON + 2.5]])], "#FFD49A", 0.9)
    C.fill([ellipse(500, 590, 700, 40), ellipse(1500, 594, 620, 30)], "#2A2550", 0.9)       # far low shore
    reflect(C, HORIZON, 0.45, 4)
    water_shimmer(C, HORIZON, 1180, "#F7B98E", 0.35)
    mist(C, 640, 70, 0.30, "#C9A6C8")
    for (x, y, r) in ((300, 870, 120), (720, 760, 80), (1220, 800, 100), (1640, 900, 140), (980, 700, 55)):
        pad(C, x, y, r, "#24456A", "#6E8FB4")
    for (x, y, s) in ((760, 735, 60), (1200, 776, 72), (1020, 690, 40), (1580, 860, 96)):
        lotus(C, x, y, s, 0.0, "#E9A6C0")
    lotus(C, 330, 850, 110, 0.0, "#B79AB8", bow=0.85)            # the bowed bud
    C.fill([ellipse(392, 840, 26, 30)], "#4B4A72", 0.95)          # the heavy dark drop weighing on it
    C.glow(392, 836, 18, "#9C9AC8", 0.25)
    mist(C, 900, 90, 0.18, "#B696C0", seed=4)
    return C


def still_2():
    """The biggest moment (about 2:20, the loudest measured hit): the sun clears the mist in a great fan of rays,
    the whole pond is in bloom in the nine colours, every flower turned to the light, petals of light lifting,
    with no words on screen (the picture is the answer to the prayer)."""
    C = Canvas()
    C.gradient([(0, "#5B8FD8"), (260, "#F4B6B0"), (470, "#FFD7A0"), (HORIZON, "#FFF0C8"), (HORIZON + 1, "#F2C4A0"),
                (H, "#7E86C0")])
    sun(C, 960, 470, 70, 0.45, n_rays=26, rot=0.05)
    C.fill([ellipse(480, 596, 700, 24), ellipse(1480, 598, 600, 20)], "#C89AA8", 0.7)
    reflect(C, HORIZON, 0.55, 3)
    water_shimmer(C, HORIZON, 960, "#FFF0C8", 0.55)
    rng = np.random.default_rng(8)
    pads = [(x, y, r) for x, y, r in ((200, 930, 150), (560, 820, 110), (860, 720, 70), (1080, 730, 80),
                                      (1380, 830, 120), (1730, 940, 150), (700, 980, 130), (1250, 990, 120),
                                      (420, 700, 60), (1520, 705, 66))]
    for x, y, r in pads:
        pad(C, x, y, r, "#3F7D6B", "#BFE0B0")
    flowers = [(250, 900, 120), (590, 800, 92), (880, 705, 58), (1060, 712, 64), (1350, 810, 100), (1700, 905, 124),
               (740, 960, 110), (1220, 965, 104), (440, 690, 48)]
    for i, (x, y, s) in enumerate(flowers):
        lotus(C, x, y, s, 1.0, mixc(NINE[i], "#FFFFFF", 0.25), glow_k=0.3, face=(960 - x) / 900)
    # petals of light lifting on the music
    for i in range(160):
        x = rng.uniform(80, W - 80)
        y = rng.uniform(200, 900)
        c = NINE[i % 9]
        C.glow(x, y, rng.uniform(2, 5), mixc(c, "#FFFFFF", 0.3), 0.8)
    return C


def still_3():
    """Just before the ending (about 2:28): the pond quiets, the flowers' light rises and gathers above the water
    into a glowing sphere (the world), and the nine expression lights circle it in their colours."""
    C = Canvas()
    C.gradient([(0, "#6FA3E6"), (300, "#F6C9C4"), (HORIZON, "#FFE6C2"), (HORIZON + 1, "#F4D2B8"), (H, "#9AA6D6")])
    C.glow(1500, 300, 90, "#FFE9B8", 0.25)
    C.fill([ellipse(1500, 300, 50, 50)], np.array([1.7, 1.6, 1.3], np.float32), 1.0)
    reflect(C, HORIZON, 0.5, 3)
    water_shimmer(C, HORIZON, 1500, "#FFF0C8", 0.45)
    for (x, y, r) in ((260, 930, 150), (640, 820, 100), (1300, 830, 110), (1700, 940, 150)):
        pad(C, x, y, r, "#3F7D6B", "#BFE0B0")
    for i, (x, y, s) in enumerate(((290, 900, 110), (660, 800, 84), (1320, 810, 92), (1690, 905, 116))):
        lotus(C, x, y, s, 1.0, mixc(NINE[(i * 2) % 9], "#FFFFFF", 0.3), glow_k=0.2)
    cx, cy, r = 960, 330, 120
    rng = np.random.default_rng(3)
    for i in range(120):       # the light rising from the pond toward the sphere
        u = rng.random()
        x0, y0 = rng.uniform(200, 1720), rng.uniform(780, 1000)
        x, y = x0 + (cx - x0) * u ** 0.6, y0 + (cy - y0) * u ** 0.6
        C.glow(x, y, 2.5 + 2 * u, "#FFE3A6", 0.7 * (0.4 + u))
    C.glow(cx, cy, r * 0.9, "#FFF0C8", 0.3)
    C.fill_grad([ellipse(cx, cy, r, r, n=120)], "#9FD2FF", "#3E86D6", cy - r, cy + r, 1.0)
    rng2 = np.random.default_rng(11)    # soft land shapes on the sphere (the Earth forming)
    blobs = [ellipse(cx + rng2.uniform(-70, 60), cy + rng2.uniform(-70, 70), rng2.uniform(18, 46), rng2.uniform(12, 34))
             for _ in range(9)]
    clip = C.mask([ellipse(cx, cy, r - 2, r - 2, n=120)])
    land = C.mask(blobs) * clip
    C.img = C.img * (1 - land[..., None] * 0.85) + rgb("#6CC07A") * land[..., None] * 0.85
    C.glow(cx - 40, cy - 50, 50, "#FFFFFF", 0.25)
    for i, c in enumerate(NINE):
        a = 2 * math.pi * i / 9 + 0.4
        x, y = cx + 1.9 * r * math.cos(a), cy + 0.55 * r * math.sin(a) - 0.2 * r * math.cos(a)
        C.glow(x, y, 14, c, 0.9)
        C.fill([ellipse(x, y, 8, 10)], mixc(c, "#FFFFFF", 0.3), 1.0)
    return C


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "project-docs", "concert-bible", "songs", "s05")
    os.makedirs(out, exist_ok=True)
    for i, fn in enumerate((still_1, still_2, still_3), 1):
        p = os.path.join(out, f"still-{i}.jpg")
        q = 88
        while True:
            fn().out().save(p, quality=q, optimize=True)
            if os.path.getsize(p) < 400_000 or q < 50:
                break
            q -= 6
        print(p, os.path.getsize(p) // 1024, "KB")


if __name__ == "__main__":
    main()
