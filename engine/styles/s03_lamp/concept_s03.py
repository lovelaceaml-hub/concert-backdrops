#!/usr/bin/env python3
"""Song 3, I Reminisce About Your Love: concept stills for "Where Her Love Reaches" (campaign redesign,
2026-12-02, after Anthony: "it should designed to reflect the campaign: https://heavenlymotherslove.org/en").

One home at late night, warm lamplight in its window; remembering Mother's love, the love is passed on: kind words
float from window to window (in many languages), carnations bloom in the window boxes, petals and leaves drift,
and the warm cream light spreads down the street, over the town, and round the whole world, where the heart holds
the globe. Three 1920x1080 stills:
  1  the world opens: one lit window on a quiet street; Apology, the first kind word, said at home
  2  the biggest moment (chorus 1): the whole street aglow, kind words passing between houses; Gratitude
  3  just before the ending: the love has reached the world; a globe of warm lit windows, petals and the nine colours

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
CREAM, CORAL, ROSE, GOLD, LEAF, LAV = "#FFF4E4", "#F7686F", "#F4A7B9", "#F6CE46", "#7CC47F", "#A9B8F0"
JP = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
KO = "/usr/share/fonts/opentype/unifont/unifont.otf"


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name + ".ttf"), size)


class Canvas:
    def __init__(self):
        self.base = np.zeros((H, W, 3), np.float32)
        self.light = np.zeros((H, W, 3), np.float32)

    def sky(self, top="#1c1c48", mid="#3a3466", low="#c98f8a"):
        y = np.linspace(0, 1, H)[:, None, None]
        a, b, c = rgb(top), rgb(mid), rgb(low)
        col = np.where(y < 0.5, a + (b - a) * (y / 0.5), b + (c - b) * ((y - 0.5) / 0.5))
        self.base[:] = np.broadcast_to(col, (H, W, 3))

    def stars(self, n=400, seed=1, ymax=0.5):
        r = np.random.default_rng(seed)
        for x, y, k in zip(r.integers(0, W, n), (r.random(n) ** 1.5 * ymax * H).astype(int), r.random(n) ** 3):
            self.light[y, x] += 0.3 + 1.2 * k

    def dot(self, x, y, rad, col, k=1.0):
        x0, x1 = int(max(x - 3 * rad, 0)), int(min(x + 3 * rad + 1, W))
        y0, y1 = int(max(y - 3 * rad, 0)), int(min(y + 3 * rad + 1, H))
        if x0 >= x1 or y0 >= y1:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1]
        g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * rad * rad))[..., None]
        self.light[y0:y1, x0:x1] += g * rgb(col) * k

    def glow(self, x, y, rx, ry, col, k):
        yy, xx = np.mgrid[0:H, 0:W]
        self.light += np.exp(-(((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2))[..., None] * rgb(col) * k

    def poly(self, pts, col, k=1.0):
        im = Image.new("L", (W, H), 0)
        ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=255)
        m = (np.asarray(im, np.float32) / 255.0)[..., None] * k
        self.base = self.base * (1 - m) + rgb(col) * m

    def finish(self):
        out = self.base + self.light
        for rad, k in ((5, 0.45), (22, 0.32), (70, 0.22)):
            im = Image.fromarray(np.clip(self.light / 4.0 * 255, 0, 255).astype(np.uint8))
            out += np.asarray(im.filter(ImageFilter.GaussianBlur(rad)), np.float32) / 255.0 * 4.0 * k
        out = 1.0 - np.exp(-out * 1.3)
        return Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8))


def house(c, x, base, w, h, lit, seed, roof="#141226", body="#1e1a30", box=True):
    """A house front: walls, a pitched roof, two windows; lit windows glow cream with a carnation window box."""
    r = np.random.default_rng(seed)
    c.poly([[x, base], [x + w, base], [x + w, base - h], [x, base - h]], body)
    c.poly([[x - 8, base - h], [x + w + 8, base - h], [x + w / 2, base - h - 0.45 * w]], roof)
    for i, wx in enumerate((x + 0.2 * w, x + 0.6 * w)):
        ww, wh = 0.2 * w, 0.28 * h
        wy = base - 0.68 * h
        on = lit[i]
        c.poly([[wx, wy], [wx + ww, wy], [wx + ww, wy + wh], [wx, wy + wh]], "#0c0b18")
        if on > 0:
            c.poly([[wx, wy], [wx + ww, wy], [wx + ww, wy + wh], [wx, wy + wh]], "#ffe2b0", k=min(on, 1.0))
            c.glow(wx + ww / 2, wy + wh / 2, ww * 1.4, wh * 1.3, "#ffcf8a", 0.35 * on)
            if box:
                for j in range(5):
                    fx = wx + (j + 0.5) * ww / 5 + r.normal(0, 2)
                    c.dot(fx, wy + wh + 4 + r.normal(0, 2), 3.2, [CORAL, ROSE, CORAL, "#ffffff", ROSE][j], 1.2 * on)
                    c.dot(fx + 3, wy + wh + 8, 2.0, LEAF, 0.6 * on)


def street(c, lit_share, seed=4):
    """Rows of houses along the street, nearer rows larger (a little depth)."""
    r = np.random.default_rng(seed)
    order = 0
    for yb, s, n_w in ((0.66, 0.55, 60), (0.74, 0.8, 120), (0.86, 1.2, 210)):
        x = -60 + r.random() * 40
        while x < W:
            w = n_w * (0.8 + 0.4 * r.random())
            h = w * (0.7 + 0.3 * r.random())
            lit = [1.0 if r.random() < lit_share else 0.0, 1.0 if r.random() < lit_share else 0.0]
            house(c, x, yb * H, w, h, lit, seed=order, box=s > 0.7)
            x += w + 18 * s + r.random() * 30
            order += 1


def petals(c, n, seed, box=(0, 0, W, H), k=1.0):
    r = np.random.default_rng(seed)
    for _ in range(n):
        x = box[0] + r.random() * (box[2] - box[0])
        y = box[1] + r.random() * (box[3] - box[1])
        col = [CORAL, ROSE, "#FFD7DE", LEAF, CREAM][r.integers(0, 5)]
        c.dot(x, y, 2.5 + 3.5 * r.random(), col, (0.5 + 0.8 * r.random()) * k)


def bubble(img, x, y, text, fnt, col=(255, 244, 228), alpha=215, tail=1):
    """A kind word passing between houses, in the campaign's speech-bubble shape."""
    d = ImageDraw.Draw(img, "RGBA")
    tw = d.textlength(text, font=fnt)
    pw, ph = tw + 36, fnt.size + 24
    d.rounded_rectangle((x - pw / 2, y - ph / 2, x + pw / 2, y + ph / 2), radius=ph / 2, fill=col + (alpha,))
    tx = x - tail * pw * 0.25
    d.polygon([(tx - 8, y + ph / 2 - 2), (tx + 8, y + ph / 2 - 2), (tx - 4 * tail, y + ph / 2 + 14)],
              fill=col + (alpha,))
    d.text((x, y + 1), text, font=fnt, fill=(80, 52, 70, 255), anchor="mm")


def words(img, label, lines, color, y, size=86):
    """An expression, large and in its colour, over a soft dark veil so it reads over the scene."""
    base = img.convert("RGBA")
    f1, f2 = font("cormorant-garamond-latin-500-italic", size), font("jost-latin-500-normal", 32)
    cx = W / 2
    veil = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(veil).ellipse((cx - 820, y - 60, cx + 820, y + 110 + size * 1.08 * len(lines)),
                                 fill=(30, 20, 40, 120))
    base.alpha_composite(veil.filter(ImageFilter.GaussianBlur(50)))
    col = tuple(int(v * 255) for v in rgb(color))
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    for i, ln in enumerate(lines):
        hd.text((cx, y + 56 + int(size * 1.08) * i), ln, font=f1, fill=col + (255,), anchor="ma")
    base.alpha_composite(halo.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(base)
    d.text((cx, y), "  ".join(label.upper()), font=f2, fill=col + (255,), anchor="ma")
    core = tuple(int(255 * (0.35 + 0.65 * v)) for v in rgb(color))
    for i, ln in enumerate(lines):
        d.text((cx, y + 56 + int(size * 1.08) * i), ln, font=f1, fill=core + (255,), anchor="ma")
    return base.convert("RGB")


def still_1():
    """One lit window on a quiet street at late night: the first kind word is said at home (Apology)."""
    c = Canvas()
    c.sky()
    c.stars(seed=1)
    street(c, lit_share=0.0)
    house(c, 560, 0.86 * H, 260, 230, [1.0, 1.0], seed=99)
    c.glow(690, 0.86 * H - 150, 260, 160, "#ffcf8a", 0.30)
    petals(c, 26, 3, box=(420, 520, 980, 900), k=0.7)
    img = c.finish()
    return words(img, "Apology", ["“I’m sorry.", "It must have been hard on you.”"], "#F6CE46", 120)


def still_2():
    """Chorus 1: the whole street aglow, carnations in every window box, kind words floating from house to house
    in many languages, petals and leaves drifting (Gratitude)."""
    c = Canvas()
    c.sky(top="#2a2452", mid="#5a4474", low="#f0b49a")
    c.stars(seed=2, n=200)
    street(c, lit_share=0.92)
    petals(c, 220, 5, box=(0, 360, W, H))
    img = c.finish()
    img = words(img, "Gratitude", ["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"],
                "#F2B25E", 90, size=80)
    jp, ko = ImageFont.truetype(JP, 30), ImageFont.truetype(KO, 30)
    lat = font("jost-latin-500-normal", 28)
    for x, y, t, f, tail in ((300, 470, "Gracias", lat, 1), (760, 520, "ありがとう", jp, -1),
                             (1180, 455, "고마워요", ko, 1), (1620, 505, "Merci", lat, -1),
                             (520, 640, "It’s okay", lat, -1), (1420, 640, "Danke", lat, 1),
                             (980, 690, "Obrigado", lat, 1)):
        bubble(img, x, y, t, f, tail=tail)
    return img


def still_3():
    """Just before the ending: the love has reached the whole world. A globe dotted with warm lit windows, a soft
    heart of light round it, petals and leaves, the nine colours beginning to circle it."""
    c = Canvas()
    c.sky(top="#1e1c4a", mid="#3c3468", low="#d89a90")
    c.stars(seed=3, n=700, ymax=0.8)
    ex, ey, er = W / 2, 0.47 * H, 230
    yy, xx = np.mgrid[0:H, 0:W]
    disc = (((xx - ex) ** 2 + (yy - ey) ** 2) < er ** 2)[..., None]
    c.base = np.where(disc, rgb("#1a2a5a") * 0.9 + 0.1 * rgb(LAV), c.base)
    r = np.random.default_rng(7)
    for _ in range(900):
        a, rr = r.random() * 2 * np.pi, er * math.sqrt(r.random()) * 0.97
        c.dot(ex + rr * math.cos(a), ey + rr * math.sin(a) * 0.98, 1.6, "#ffe2b0", 0.9)
    c.glow(ex, ey, er * 1.25, er * 1.25, "#ffcf8a", 0.25)
    t = np.linspace(0, 2 * np.pi, 400)
    hx, hy = 16 * np.sin(t) ** 3, -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    for x, y in zip(hx, hy):
        c.dot(ex + x * 24, ey + 30 + y * 24, 3.0, ROSE, 0.7)
    for i, col in enumerate(NINE):
        a = 2 * np.pi * i / 9 + 0.3
        for k in range(26):
            a2 = a - 0.03 * k
            c.dot(ex + 1.6 * er * math.cos(a2), ey + 0.55 * er * math.sin(a2), 6 if k == 0 else 3, col,
                  2.2 if k == 0 else 1.0 * (1 - k / 26))
    petals(c, 160, 9)
    return c.finish()


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for i, f in enumerate((still_1, still_2, still_3), 1):
        p = os.path.join(out, f"still-{i}.jpg")
        f().save(p, quality=86, optimize=True)
        print(p, os.path.getsize(p) // 1024, "KB")
