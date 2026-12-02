#!/usr/bin/env python3
"""Song 3, I Reminisce About Your Love: concept stills for the redesign "The Words That Warm the House"
(2026-12-02, after Anthony's direction that every film is about the Words of Mother's Love bringing peace).

The setting (a room at late night, a window over a sleeping town) only exists to be transformed by four words:
Apology, Inclusiveness, Gratitude, Consideration. Three 1920x1080 stills:
  1  the world opens, cold and dark; the Apology is given and its light lights the lamp
  2  the biggest moment: Gratitude is given and every window of the town lights up
  3  just before the ending: peace; the four words' light circles the light rising from the house

    python engine/styles/s03_lamp/concept_s03.py OUT_DIR
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
FONTS = os.path.join(ROOT, "fonts")
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#8C9FEA"]
P = dict(sky_top="#070a22", sky_mid="#17163a", sky_low="#3a2340", meadow="#0d0d16", wall="#1c1214",
         sill="#3a2418", lamp="#ffb45a", honey="#ffd58a", ember="#ff8a3d", curtain="#4a2a2c", firefly="#ffe6a0")


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name + ".ttf"), size)


class Canvas:
    def __init__(self):
        self.base = np.zeros((H, W, 3), np.float32)
        self.light = np.zeros((H, W, 3), np.float32)      # additive light, bloomed at the end

    def sky(self, warm=0.0):
        y = np.linspace(0, 1, H)[:, None, None]
        top, mid, low = rgb(P["sky_top"]), rgb(P["sky_mid"]), rgb(P["sky_low"]) * (1 + 0.6 * warm)
        c = np.where(y < 0.55, top + (mid - top) * (y / 0.55), mid + (low - mid) * ((y - 0.55) / 0.45))
        self.base[:] = np.broadcast_to(c, (H, W, 3))

    def stars(self, n=700, seed=1, ymax=0.62):
        r = np.random.default_rng(seed)
        xs, ys = r.integers(0, W, n), (r.random(n) ** 1.4 * ymax * H).astype(int)
        b = r.random(n) ** 3
        for x, yv, k in zip(xs, ys, b):
            self.light[yv, x] += 0.35 + 1.6 * k
        for x, yv, k in zip(xs[:40], ys[:40], b[:40]):
            self.dot(x, yv, 2.2, rgb("#dfe6ff"), 0.6 + k)

    def dot(self, x, y, r, col, k=1.0):
        x0, x1 = int(max(x - 3 * r, 0)), int(min(x + 3 * r + 1, W))
        y0, y1 = int(max(y - 3 * r, 0)), int(min(y + 3 * r + 1, H))
        if x0 >= x1 or y0 >= y1:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1]
        g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * r * r))[..., None]
        self.light[y0:y1, x0:x1] += g * col * k

    def poly(self, pts, col, layer="base", alpha=1.0):
        im = Image.new("L", (W, H), 0)
        ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=255)
        m = (np.asarray(im, np.float32) / 255.0)[..., None] * alpha
        if layer == "base":
            self.base = self.base * (1 - m) + col * m
        else:
            self.light += col * m

    def glow(self, x, y, rx, ry, col, k):
        yy, xx = np.mgrid[0:H, 0:W]
        g = np.exp(-(((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2))[..., None]
        self.light += g * col * k

    def finish(self):
        L = self.light
        out = self.base + L
        for rad, k in ((6, 0.5), (24, 0.35), (80, 0.25)):
            im = Image.fromarray(np.clip(L / 4.0 * 255, 0, 255).astype(np.uint8))
            b = np.asarray(im.filter(ImageFilter.GaussianBlur(rad)), np.float32) / 255.0 * 4.0
            out += b * k
        out = 1.0 - np.exp(-out * 1.25)                   # soft filmic curve
        return Image.fromarray(np.clip(out ** (1 / 1.05) * 255, 0, 255).astype(np.uint8))


def meadow(c, glow_x=None, glow_k=1.0, seed=3):
    """The dark meadow beyond the window: rolling ground, grass lit warm where the lamp reaches."""
    xs = np.linspace(0, W, 60)
    ys = 0.64 * H + 30 * np.sin(xs / 310.0) + 18 * np.sin(xs / 97.0 + 1)
    c.poly(np.vstack([np.stack([xs, ys], 1), [[W, H], [0, H]]]), rgb(P["meadow"]))
    r = np.random.default_rng(seed)
    im = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(2600):
        x = r.random() * W
        y0 = np.interp(x, xs, ys) + r.random() ** 0.7 * (H - np.interp(x, xs, ys))
        h = 8 + 40 * r.random() * (y0 / H)
        lean = (r.random() - 0.5) * 12
        k = 0.25 if glow_x is None else 0.18 + glow_k * math.exp(-((x - glow_x) / 420.0) ** 2 - ((y0 - 0.8 * H) / 260.0) ** 2)
        col = tuple(int(v * 255 * min(k, 1.0)) for v in rgb(P["honey"]) * 0.55)
        d.line((x, y0, x + lean, y0 - h), fill=col, width=1)
    c.light += np.asarray(im, np.float32) / 255.0 * 0.9


def window(c, lamp_k=1.0, flame=True):
    """The near wall with a deep open window: the sill across the bottom, the curtain at the right, the lamp on
    the sill at left of centre. Everything here is foreground (darker, larger, close to the lens)."""
    wall = rgb(P["wall"])
    # what lies beyond the window shows only through the opening (not on the wall, the sill or the curtain)
    op = Image.new("L", (W, H), 0)
    dd = ImageDraw.Draw(op)
    dd.rectangle((120, 70, W - 140, int(0.845 * H)), fill=255)
    for i in range(7):
        x0 = W - 140 - 260 + i * 36
        dd.polygon([(x0, 70), (x0 + 40, 70), (x0 + 70 + 25 * math.sin(i), 0.845 * H), (x0 + 20, 0.845 * H)], fill=0)
    c.light *= (np.asarray(op.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255.0)[..., None]
    # wall around the window opening (top and sides), lit warm by the lamp
    c.poly([[0, 0], [W, 0], [W, 70], [0, 70]], wall)
    c.poly([[0, 0], [120, 0], [120, H], [0, H]], wall)
    c.poly([[W - 140, 0], [W, 0], [W, H], [W - 140, H]], wall)
    # the sill
    c.poly([[0, 0.86 * H], [W, 0.86 * H], [W, H], [0, H]], rgb(P["sill"]) * 0.55)
    c.poly([[0, 0.845 * H], [W, 0.845 * H], [W, 0.865 * H], [0, 0.865 * H]], rgb(P["sill"]) * 1.1)
    # the curtain at the right, its folds lit by the lamp
    for i in range(7):
        x0 = W - 140 - 260 + i * 36
        pts = [[x0, 70], [x0 + 40, 70], [x0 + 70 + 25 * math.sin(i), 0.845 * H], [x0 + 20, 0.845 * H]]
        c.poly(pts, rgb(P["curtain"]) * (0.45 + 0.18 * (i % 2)))
    lx, ly = 0.42 * W, 0.80 * H
    # the lamp: a glass chimney on a small brass base
    c.poly([[lx - 46, ly + 52], [lx + 46, ly + 52], [lx + 30, ly + 30], [lx - 30, ly + 30]], rgb("#6a4a22"))
    c.poly([[lx - 22, ly + 30], [lx + 22, ly + 30], [lx + 30, ly - 40], [lx + 14, ly - 92], [lx - 14, ly - 92],
            [lx - 30, ly - 40]], rgb("#ffcf8a"), layer="light", alpha=0.10 * lamp_k)
    if flame:
        c.glow(lx, ly - 30, 9, 26, rgb(P["honey"]), 2.6 * lamp_k)
        c.glow(lx, ly - 22, 4, 12, rgb("#fff6e0"), 3.0 * lamp_k)
    c.glow(lx, ly - 30, 420, 330, rgb(P["lamp"]), 0.30 * lamp_k)
    c.glow(lx, ly + 40, 700, 90, rgb(P["lamp"]), 0.22 * lamp_k)          # light pooled on the sill
    c.glow(W - 260, 0.45 * H, 140, 380, rgb(P["ember"]), 0.10 * lamp_k)  # warm on the curtain
    return lx, ly - 30


def fireflies(c, n, seed, box, k=1.0, colors=None):
    r = np.random.default_rng(seed)
    cols = [rgb(x) for x in (colors or [P["firefly"]])]
    for i in range(n):
        x = box[0] + r.random() * (box[2] - box[0])
        y = box[1] + r.random() * (box[3] - box[1])
        c.dot(x, y, 1.6 + 2.5 * r.random(), cols[i % len(cols)], (0.5 + 1.4 * r.random() ** 2) * k)


def big_words(img, label, lines, color, y, size=92):
    """The words fill the screen: large Cormorant Garamond in the expression's colour (a warm white core), its
    label in spaced capitals above; a soft halo of the colour behind them."""
    col = tuple(int(c * 255) for c in rgb(color))
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    f1 = font("cormorant-garamond-latin-500-italic", size)
    f2 = font("jost-latin-500-normal", 38)
    cx = W / 2
    for i, ln in enumerate(lines):
        hd.text((cx, y + 70 + int(size * 1.08) * i), ln, font=f1, fill=col + (255,), anchor="ma")
    halo = halo.filter(ImageFilter.GaussianBlur(18))
    base = img.convert("RGBA")
    base.alpha_composite(halo)
    d = ImageDraw.Draw(base)
    d.text((cx, y), "  ".join(label.upper()), font=f2, fill=col + (255,), anchor="ma")
    core = tuple(int(255 * (0.3 + 0.7 * c)) for c in rgb(color))
    for i, ln in enumerate(lines):
        d.text((cx, y + 70 + int(size * 1.08) * i), ln, font=f1, fill=core + (255,), anchor="ma")
    return base.convert("RGB")


def town(c, lit=0.0, seed=21, colors=None):
    """The sleeping town on the hills beyond the window: house silhouettes; `lit` share of their windows warm."""
    r = np.random.default_rng(seed)
    for k in range(70):
        x = 140 + r.random() * (W - 420)
        base = 0.66 * H + 26 * math.sin(x / 310.0) + 14 * math.sin(x / 97.0 + 1) + 8
        w, h = 20 + 26 * r.random(), 16 + 18 * r.random()
        c.poly([[x, base], [x + w, base], [x + w, base - h], [x + w / 2, base - h - 10], [x, base - h]],
               rgb("#06050c"))
        if r.random() < lit:
            col = rgb(colors[k % len(colors)]) if colors else rgb(P["lamp"])
            c.glow(x + w / 2, base - h / 2, 4, 3, col, 2.2)
            c.glow(x + w / 2, base - h / 2, 26, 18, col, 0.12)


def rain(c, k=1.0, seed=31):
    r = np.random.default_rng(seed)
    im = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(int(900 * k)):
        x, y = r.random() * W, r.random() * H
        d.line((x, y, x - 6, y + 34), fill=(90, 100, 130), width=1)
    c.light += np.asarray(im, np.float32) / 255.0 * 0.6


def frost_and_crack(c, healed=False):
    """Frost at the window's edges (cold); healed: the frost gone."""
    x0, x1, y0, y1 = 120, W - 140, 70, int(0.845 * H)
    pts = [(560, 140), (640, 260), (610, 330), (720, 450), (690, 560), (780, 640)]
    if not healed:
        yy, xx = np.mgrid[0:H, 0:W]
        e = np.minimum.reduce([xx - x0, x1 - xx, yy - y0, y1 - yy]).astype(np.float32)
        r = np.random.default_rng(3).random((H, W)).astype(np.float32)
        m = ((e > 0) & (e < 160)) * np.exp(-np.clip(e, 0, None) / 70.0) * (0.5 + 0.5 * r)
        c.light += m[..., None] * rgb("#9fb6d8") * 0.35
    del pts


def stream(c, a, b, color, n=160, k=1.0, seed=5, lift=-120):
    """Light flowing from the words to what they heal (the visible cause of the change)."""
    r = np.random.default_rng(seed)
    for j in range(n):
        u = j / (n - 1)
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + lift
        x = (1 - u) ** 2 * a[0] + 2 * (1 - u) * u * mx + u * u * b[0] + r.normal(0, 6)
        y = (1 - u) ** 2 * a[1] + 2 * (1 - u) * u * my + u * u * b[1] + r.normal(0, 6)
        c.dot(x, y, 2.0, rgb(color), (0.4 + 1.0 * u) * k)


def still_1():
    """Verse 1, the Apology is given: a cold, dark room, rain and frost on a cracked window, the lamp unlit; the
    words fill the picture and their yellow light flows down to the lamp's wick, which is just catching."""
    c = Canvas()
    c.sky()
    c.stars(seed=1, n=200)
    meadow(c, glow_x=None)
    town(c, lit=0.0)
    rain(c, 1.0)
    frost_and_crack(c, healed=False)
    lx, ly = window(c, lamp_k=0.25)
    stream(c, (W / 2, 470), (lx, ly), "#F6CE46", k=0.9)
    img = c.finish()
    return big_words(img, "Apology", ["\u201cI\u2019m sorry.", "It must have been hard on you.\u201d"], "#F6CE46", 110, size=124)


def still_2():
    """Chorus 1, Gratitude is given: the room is warm, the window mended with a gold seam; the words fill the
    picture and their orange light streams out over the town, whose windows light up one after another."""
    c = Canvas()
    c.sky(warm=0.6)
    c.stars(seed=2, n=500)
    meadow(c, glow_x=0.42 * W, glow_k=1.0)
    town(c, lit=0.75)
    frost_and_crack(c, healed=True)
    lx, ly = window(c, lamp_k=1.5)
    for s, tx in enumerate((300, 640, 980, 1300)):
        stream(c, (W / 2, 470), (tx, 0.63 * H), "#F2B25E", n=90, k=0.8, seed=s, lift=-60)
    img = c.finish()
    return big_words(img, "Gratitude", ["\u201cThank you. It\u2019s all thanks to you.", "You\u2019ve worked hard.\u201d"],
                     "#F2B25E", 110, size=104)


def still_3():
    """Just before the ending: peace. The storm has gone, every window of the town glows, the room is warm, and
    the light of the four words (yellow, green, orange, pink) circles a sphere of warm light rising from the house
    (it becomes the Earth)."""
    c = Canvas()
    c.sky(warm=0.3)
    c.stars(seed=3, n=900, ymax=0.7)
    meadow(c, glow_x=0.42 * W, glow_k=0.8)
    town(c, lit=1.0, colors=["#ffb45a", "#F6CE46", "#5ABA5A", "#F2B25E", "#EE62A6"])
    frost_and_crack(c, healed=True)
    ex, ey, er = 0.5 * W, 0.30 * H, 120
    c.glow(ex, ey, er, er, rgb(P["lamp"]), 1.3)
    c.glow(ex, ey, er * 0.55, er * 0.55, rgb("#fff3dc"), 1.1)
    for i, col in enumerate(("#F6CE46", "#5ABA5A", "#F2B25E", "#EE62A6")):
        for k in range(60):
            a = 2 * np.pi * (i / 4 + k / 240.0)
            c.dot(ex + 2.1 * er * math.cos(a), ey + 0.7 * er * math.sin(a), 4, rgb(col), 1.6 * (k / 60))
    window(c, lamp_k=1.2)
    return c.finish()


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for i, f in enumerate((still_1, still_2, still_3), 1):
        p = os.path.join(out, f"still-{i}.jpg")
        f().save(p, quality=86, optimize=True)
        print(p, os.path.getsize(p) // 1024, "KB")
