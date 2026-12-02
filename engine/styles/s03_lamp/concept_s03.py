#!/usr/bin/env python3
"""Song 3, I Reminisce About Your Love: concept stills for the fresh design "The Lamp in the Window" (2026-12-02).

New code, no old design or film used. Three 1920x1080 stills for Anthony's approval of the design:
  1  the world opens (verse 1, the Gratitude words): late night, a deep windowsill with one oil lamp burning, the
     curtain, and beyond the open window a dark meadow where scattered memories glow faintly like fireflies
  2  the biggest moment (chorus 1, "engraved deep in my heart"): the fireflies stream home from the whole meadow in
     long curving ribbons and gather above the lamp into a great heart of light
  3  just before the ending: the lamp's flame has risen out of the window into the night sky as a sphere of warm
     light (about to become the Earth); the nine expression lights begin to circle it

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


def words(img, label, lines, color, y):
    d = ImageDraw.Draw(img)
    cx = W / 2
    f1, f2 = font("cormorant-garamond-latin-500-italic", 62), font("jost-latin-500-normal", 24)
    track = "  ".join(label.upper())
    d.text((cx, y), track, font=f2, fill=color, anchor="ma")
    for i, ln in enumerate(lines):
        d.text((cx, y + 40 + 70 * i), ln, font=f1, fill=(255, 244, 226), anchor="ma")


def heart_pts(n):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    x = 16 * np.sin(t) ** 3
    y = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    return x / 34.0, -y / 34.0


def still_1():
    c = Canvas()
    c.sky()
    c.stars(seed=1)
    meadow(c, glow_x=0.42 * W, glow_k=0.6)
    fireflies(c, 70, 4, (150, 0.62 * H, W - 420, 0.84 * H), k=0.55)
    window(c, lamp_k=1.0)
    img = c.finish()
    words(img, "Gratitude", ["\u201cThank you. It\u2019s all thanks to you.", "You\u2019ve worked hard.\u201d"],
          (242, 178, 94), 150)
    return img


def still_2():
    c = Canvas()
    c.sky(warm=0.6)
    c.stars(seed=2, n=500)
    meadow(c, glow_x=0.42 * W, glow_k=1.2)
    lx, ly = 0.42 * W, 0.77 * H
    hx, hy, hs = 0.5 * W, 0.36 * H, 520
    r = np.random.default_rng(9)
    # ribbons of fireflies streaming home from the meadow, curving up into the heart
    for s in range(9):
        sx, sy = r.random() * W, 0.66 * H + r.random() * 0.15 * H
        hx_t, hy_t = heart_pts(9)
        tx, ty = hx + hs * hx_t[s], hy + hs * hy_t[s]
        for j in range(60):
            u = j / 59.0
            mx, my = (sx + tx) / 2 + (r.random() - 0.5) * 60, min(sy, ty) - 160
            x = (1 - u) ** 2 * sx + 2 * (1 - u) * u * mx + u * u * tx
            y = (1 - u) ** 2 * sy + 2 * (1 - u) * u * my + u * u * ty
            c.dot(x + r.normal(0, 6), y + r.normal(0, 6), 2.0, rgb(P["firefly"]), 0.5 + 1.2 * u)
    hx_, hy_ = heart_pts(420)
    for i in range(420):
        j = r.normal(0, 4, 2)
        col = rgb(NINE[i % 9]) * 0.35 + rgb(P["honey"]) * 0.65
        c.dot(hx + hs * hx_[i] + j[0], hy + hs * hy_[i] + j[1], 2.4, col, 1.6)
    c.glow(hx, hy + 30, 260, 220, rgb(P["lamp"]), 0.22)
    window(c, lamp_k=1.6)
    del lx, ly
    return c.finish()


def still_3():
    c = Canvas()
    c.sky(warm=0.2)
    c.stars(seed=3, n=900, ymax=0.7)
    meadow(c, glow_x=0.42 * W, glow_k=0.5)
    fireflies(c, 260, 6, (150, 0.62 * H, W - 420, 0.84 * H), k=0.9, colors=NINE)
    ex, ey, er = 0.5 * W, 0.34 * H, 150
    c.glow(ex, ey, er * 1.05, er * 1.05, rgb(P["lamp"]), 1.4)
    c.glow(ex, ey, er * 0.6, er * 0.6, rgb("#fff3dc"), 1.2)
    c.glow(ex, ey, er * 2.6, er * 2.6, rgb(P["lamp"]), 0.25)
    # a thread of light from the lamp up to the sphere (the flame has risen)
    lx, ly = 0.42 * W, 0.77 * H
    for j in range(120):
        u = j / 119.0
        x = lx + (ex - lx) * u + 30 * math.sin(u * 7)
        y = ly + (ey + er - ly) * u
        c.dot(x, y, 1.8, rgb(P["honey"]), 0.6 * (1 - u) + 0.2)
    for i in range(9):
        a = 2 * np.pi * i / 9 + 0.4
        x, y = ex + 1.9 * er * math.cos(a), ey + 0.75 * er * math.sin(a)
        c.dot(x, y, 9, rgb(NINE[i]), 2.6)
        for k in range(1, 14):
            a2 = a - 0.035 * k
            c.dot(ex + 1.9 * er * math.cos(a2), ey + 0.75 * er * math.sin(a2), 4, rgb(NINE[i]), 1.4 * (1 - k / 14))
    window(c, lamp_k=0.6, flame=False)
    return c.finish()


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for i, f in enumerate((still_1, still_2, still_3), 1):
        p = os.path.join(out, f"still-{i}.jpg")
        f().save(p, quality=86, optimize=True)
        print(p, os.path.getsize(p) // 1024, "KB")
