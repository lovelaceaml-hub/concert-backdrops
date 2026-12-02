"""Song 08 fresh design (concert bible, 2026-12-02): concept stills for "The Overflowing Hill".

A hillside of terraced water pools at sunset. Favor pours from the sky into the highest pool; it fills and spills
over its lip into the next, and the next, until the whole hill brims with light (the signature motion: the
overflow cascade). New code; nothing taken from earlier films.

    python tools/style_tests/s08/design/concept.py --out project-docs/concert-bible/songs/s08
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from p3d import brand as B  # noqa: E402
from p3d import words as PW  # noqa: E402

W, H = 1920, 1080
FONTS = os.path.join(ROOT, "fonts")
NINE = [B.EXPRESSION_COLORS[k] for k in B.LABELS]


def hx(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def grad(stops, n):
    ys = np.linspace(0, 1, n)
    out = np.zeros((n, 3), np.float32)
    for (a, ca), (b, cb) in zip(stops[:-1], stops[1:]):
        m = (ys >= a) & (ys <= b)
        u = ((ys[m] - a) / max(b - a, 1e-6))[:, None]
        out[m] = hx(ca) * (1 - u) + hx(cb) * u
    return out


# time of light: 0 = sunset, 1 = glowing evening
SKIES = {
    0.0: [(0.0, "#3b2a6e"), (0.35, "#b0507a"), (0.62, "#f2875a"), (0.80, "#ffc070"), (1.0, "#ffe0a0")],
    0.5: [(0.0, "#22285e"), (0.40, "#6a3a7a"), (0.70, "#d0607a"), (0.88, "#f59a68"), (1.0, "#ffc888")],
    1.0: [(0.0, "#0c1236"), (0.45, "#1e2a62"), (0.75, "#4a3a7e"), (0.92, "#a05a86"), (1.0, "#e08a7a")],
}
HZ = 430


def sky(img, tl, sun):
    g = grad(SKIES[tl], HZ + 60)
    img[:HZ + 60] = g[:, None, :]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if sun is not None:
        sx, sy, r = sun
        d = np.hypot(xx - sx, yy - sy)
        img += hx("#ffb860")[None, None] * (np.exp(-(d / 260) ** 2) * 0.55)[..., None] * (yy < HZ + 40)[..., None]
        img += hx("#fff0c8")[None, None] * np.clip((r - d) / 2.0, 0, 1)[..., None] * (yy < HZ + 6)[..., None]
    # long lit clouds
    rng = np.random.default_rng(3)
    cl = np.zeros((H, W), np.float32)
    for k in range(9):
        y0 = 90 + 230 * rng.random()
        x0, ln = rng.random() * W, 500 + 700 * rng.random()
        th = 6 + 14 * rng.random()
        m = np.exp(-((yy - y0 - 0.04 * (xx - x0)) / th) ** 2) * np.exp(-((xx - x0) / ln) ** 2)
        cl += m
    cl = np.clip(ndimage.gaussian_filter(cl, 3), 0, 1)
    lit = hx("#ffb08a") if tl < 0.6 else hx("#9a6aa0")
    img[:] = img * (1 - 0.6 * cl[..., None]) + lit * (0.6 * cl[..., None])
    return xx, yy


def mountains(img, xx, yy, tl):
    for k, (base, amp, col, f) in enumerate(((HZ + 8, 70, "#5a3a6a", 0.004), (HZ + 30, 45, "#3a2650", 0.007))):
        x = np.arange(W)
        ridge = base - amp * (0.5 + 0.5 * np.sin(x * f + k * 2)) - 25 * np.sin(x * f * 3.1 + 1)
        m = yy > ridge[None, :]
        c = hx(col) * (1.0 - 0.45 * tl)
        img[m] = img[m] * 0.15 + c * 0.85


def terraces(img, xx, yy, tl, fill, glow, rng):
    """Curved terraces of water stepping down a hill toward the viewer. fill: 0..1 per terrace (light it holds)."""
    n = len(fill)
    x = np.arange(W, dtype=np.float32)
    lips = []
    for k in range(n):
        u = (k + 1) / (n + 1)
        top = HZ + 30 + (H - HZ) * u ** 1.45
        # contour arcs round a hill whose crest is right of centre: the ends bend down and away
        lip = top + (40 + 160 * u) * ((x - 1250) / 1300) ** 2 - 40 * u * np.exp(-((x - 1250) / 500) ** 2) \
            + 6 * np.sin(x * (0.006 + 0.002 * k) + 1.7 * k)
        lips.append(lip)
    lips.append(np.full(W, H + 400.0))
    sky_row = ndimage.gaussian_filter1d(img[HZ - 5], 40, axis=0)
    for k in range(n):
        top, nxt = lips[k], lips[k + 1]
        depth = nxt - top
        pool_h = 0.66 * depth
        bot = top + pool_h
        inpool = (yy >= top[None, :]) & (yy < bot[None, :])
        wall = (yy >= bot[None, :]) & (yy < nxt[None, :])
        v = np.clip((yy - top[None, :]) / np.maximum(pool_h[None, :], 1), 0, 1)
        # water: the sky's colour mirrored and darkened toward the near edge; fine ripples
        refl = sky_row[None, :, :] * (0.75 - 0.35 * v[..., None]) * (1 - 0.35 * tl)
        rip = 0.5 + 0.5 * np.sin(yy * (1.3 - 0.08 * k) + 2.5 * np.sin(xx * 0.013 + k))
        spec = (rip ** 12) * (0.35 + 0.65 * fill[k]) * (1 - v)
        # the light it holds glows from the far lip down into the water
        held = fill[k] * np.exp(-v * 2.2)
        col = refl + hx("#ffc86a") * (0.55 * held)[..., None] + hx("#fff2d0") * (0.35 * spec)[..., None]
        img[inpool] = col[inpool]
        glow[inpool] += (hx("#d08a38") * (0.28 * held)[..., None])[inpool]
        # the terrace wall: earth and grass, lit along its top, dark at its foot
        wv = np.clip((yy - bot[None, :]) / np.maximum((depth - pool_h)[None, :], 1), 0, 1)
        wc = (hx("#3a2438") * (1 - wv[..., None]) + hx("#160c18") * wv[..., None]) * (1 - 0.35 * tl)
        img[wall] = wc[wall]
        # the bright lip at the far edge of each pool
        lipm = np.exp(-((yy - top[None, :]) / 1.6) ** 2)
        img += hx("#ffe6b8") * (lipm * (0.45 + 0.55 * fill[k]))[..., None]
        # overflow: fine streaks of light spilling over the near edge where the pool is full
        if fill[k] > 0.55:
            amt = (fill[k] - 0.55) / 0.45
            for j in range(4):
                cx = (0.08 + 0.84 * rng.random()) * W
                wd = 60 + 160 * rng.random()
                env = np.exp(-((xx - cx) / wd) ** 4) * amt
                streak = (0.5 + 0.5 * np.sin(xx * 0.9 + 3 * np.sin(xx * 0.05))) ** 3
                fall = np.clip(1 - wv * 0.7, 0, 1)
                a = (env * streak * fall)[..., None] * wall[..., None]
                img += hx("#fff0c8") * a * 0.9
                glow += hx("#ffae40") * (env * fall * wall)[..., None] * 0.25
    return lips


def floaters(img, glow, lips, yy, xx, rng, n, k=1.0):
    """Small lights in the nine colours drifting on the pools (scattered, never a row)."""
    for j in range(n):
        t = int(rng.integers(0, len(lips) - 2))
        x = (0.05 + 0.9 * rng.random()) * W
        y = lips[t][int(x)] + 6 + 14 * rng.random() * (t + 1)
        c = hx(NINE[j % 9])
        r = np.hypot(xx - x, (yy - y) * 1.8)
        img += c[None, None] * (np.exp(-(r / (5 + 2 * t)) ** 2) * 1.1 * k)[..., None]
        glow += c[None, None] * (np.exp(-(r / (30 + 6 * t)) ** 2) * 0.45 * k)[..., None]


def olive(img, x0, y0, s, tl):
    """A small olive tree silhouette, backlit."""
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(8)

    def br(x, y, a, ln, w, dep):
        x1, y1 = x + math.cos(a) * ln, y - math.sin(a) * ln
        d.line([(x, y), (x1, y1)], fill=255, width=max(int(w), 1))
        if dep < 5:
            for da in (-0.5, 0.45):
                br(x1, y1, a + da + (rng.random() - 0.5) * 0.3, ln * 0.72, w * 0.68, dep + 1)
        else:
            for _ in range(6):
                ox, oy = (rng.random() - 0.5) * 30 * s, (rng.random() - 0.5) * 18 * s
                d.ellipse((x1 + ox - 9 * s, y1 + oy - 4 * s, x1 + ox + 9 * s, y1 + oy + 4 * s), fill=255)
    br(x0, y0, math.pi / 2, 70 * s, 12 * s, 0)
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(0.8)), np.float32)[..., None] / 255.0
    img[:] = img * (1 - m) + hx("#24142a") * m
    edge = np.clip(m - ndimage.gaussian_filter(m[..., 0], 2)[..., None], 0, 1)
    img += hx("#ffb070") * edge * 1.4


def sparks(img, glow, rng, n, y0, y1, cols):
    for _ in range(n):
        x, y = rng.random() * W, y0 + (y1 - y0) * rng.random() ** 0.7
        c = hx(cols[rng.integers(len(cols))])
        r = 1.5 + 2.5 * rng.random()
        xi, yi = int(x), int(y)
        if 3 <= xi < W - 3 and 3 <= yi < H - 3:
            img[yi - 1:yi + 2, xi - 1:xi + 2] += c * 0.8
            glow[yi - 6:yi + 7, xi - 6:xi + 7] += c * 0.15 * r


def words(pic, label, y):
    e = PW.EXPRESSIONS[PW.LABELS.index(label)]
    d = ImageDraw.Draw(pic)
    f = ImageFont.truetype(os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf"), 62)
    lf = ImageFont.truetype(os.path.join(FONTS, "jost-latin-500-normal.ttf"), 26)
    t = "  ".join(label.upper())
    d.text((W / 2, y), label.upper(), font=lf, fill=tuple(int(255 * v) for v in hx(e["color"])) + (255,), anchor="mm")
    for j, line in enumerate(e["lines"]):
        d.text((W / 2, y + 60 + 70 * j), line, font=f, fill=(255, 246, 230), anchor="mm",
               stroke_width=1, stroke_fill=(120, 70, 40))


def finish(img, glow, vign=0.3):
    g = ndimage.gaussian_filter(glow, (14, 14, 0)) + 0.5 * ndimage.gaussian_filter(glow, (50, 50, 0))
    img = img + g
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - vign * ((xx / W - 0.5) ** 2 * 1.4 + (yy / H - 0.5) ** 2 * 2.0)
    return Image.fromarray((np.clip(img * v[..., None], 0, 1) * 255 + 0.5).astype(np.uint8))


def still(kind):
    rng = np.random.default_rng({"1": 1, "2": 2, "3": 3}[kind])
    img = np.zeros((H, W, 3), np.float32)
    glow = np.zeros((H, W, 3), np.float32)
    if kind == "1":            # sunset: favor pours into the highest pool
        xx, yy = sky(img, 0.0, (760, HZ - 8, 46))
        mountains(img, xx, yy, 0.0)
        fill = [1.0, 0.7, 0.25, 0.05, 0.0, 0.0, 0.0]
        lips = terraces(img, xx, yy, 0.0, fill, glow, rng)
        # the column of favor pouring from the sky into the top pool
        col = np.exp(-((xx - 1180) / 38) ** 2) * (yy < lips[0][1180] + 4)
        img += hx("#fff0c0") * (col * 0.9)[..., None]
        glow += hx("#ffb848") * (np.exp(-((xx - 1180) / 120) ** 2) * (yy < lips[0][1180]) * 0.5)[..., None]
        sparks(img, glow, rng, 260, 0, lips[0][1180], ["#ffe6a0", "#ffd070"])
        floaters(img, glow, lips, yy, xx, rng, 6, 0.6)
        olive(img, 300, lips[1][300] - 2, 1.2, 0.0)
        return finish(img, glow)
    if kind == "2":            # the biggest moment: thanksgiving; every pool brims and spills; lights rise
        xx, yy = sky(img, 0.5, (900, HZ + 14, 40))
        mountains(img, xx, yy, 0.5)
        fill = [1.0, 1.0, 0.95, 0.85, 0.75, 0.65, 0.6]
        lips = terraces(img, xx, yy, 0.5, fill, glow, rng)
        floaters(img, glow, lips, yy, xx, rng, 18)
        sparks(img, glow, rng, 900, 120, H, ["#F2B25E", "#ffe6a0", "#ffd070", "#F6CE46"])
        pic = finish(img, glow, 0.25)
        words(pic, "Gratitude", 175)
        return pic
    # just before the ending: glowing evening; the hill's light gathers upward; the horizon begins to curve
    xx, yy = sky(img, 1.0, None)
    st = rng.random((500, 3))
    for x, y, s in st:
        if y * HZ < HZ - 20:
            xi, yi = int(x * W), int(y * (HZ - 20))
            img[yi, xi] += 0.4 + 0.6 * s
    mountains(img, xx, yy, 1.0)
    lips = terraces(img, xx, yy, 1.0, [0.9] * 7, glow, rng)
    floaters(img, glow, lips, yy, xx, rng, 14, 0.8)
    # a ribbon of light rising from the hill to a bright point, the nine colours circling it
    cx, cy = W / 2, 250
    for i in range(9):
        a = 2 * math.pi * i / 9
        x, y = cx + 260 * math.cos(a), cy + 70 * math.sin(a)
        r = np.hypot(xx - x, yy - y)
        img += hx(NINE[i]) * (np.exp(-(r / 12) ** 2) * 1.2)[..., None]
        glow += hx(NINE[i]) * (np.exp(-(r / 50) ** 2) * 0.6)[..., None]
    r = np.hypot(xx - cx, yy - cy)
    disc = np.clip((95 - r) / 2, 0, 1)[..., None]
    shade = np.clip(0.55 + 0.5 * ((cx - xx) * 0.6 + (cy - yy)) / 95.0, 0.2, 1.2)[..., None]
    land = ((np.sin(xx * 0.09) + np.cos(yy * 0.11 + xx * 0.03)) > 0.7)[..., None]
    earth = np.where(land, hx("#5fae6a"), hx("#2f70d0")) * shade + hx("#a8d8ff") * np.clip(r / 95.0, 0, 1)[..., None] ** 4
    img[:] = img * (1 - disc) + earth * disc
    glow += hx("#6a9ae0") * (np.exp(-(r / 120) ** 2) * 0.6)[..., None]
    rib = np.exp(-((xx - cx - 40 * np.sin(yy * 0.01)) / (18 + (yy - cy) * 0.06)) ** 2) * (yy > cy) * (yy < lips[0][W // 2])
    img += hx("#ffd890") * (rib * 0.7)[..., None]
    return finish(img, glow, 0.35)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for k in ("1", "2", "3"):
        p = os.path.join(a.out, f"still-{k}.jpg")
        still(k).save(p, quality=86, optimize=True)
        print(p, os.path.getsize(p) // 1024, "KB")


if __name__ == "__main__":
    main()
