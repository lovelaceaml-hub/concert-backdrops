#!/usr/bin/env python3
"""Song 5 design (concert bible section 0, 2026-12-02): three concept stills of "Good Morning, Square".

A small town square before sunrise: the bakery, the cafe, the school gate, the bus stop, a round carnation garden
in the middle. A kind morning word leaves the bakery as a speech bubble; wherever a kind word lands, the sunrise
arrives there too: a street lamp hands its light to the sun, a shop front warms, an awning opens, a ring of the
garden blooms. The words pass between the everyday places people meet, then to other places in other languages,
until the morning light circles the whole Earth, which becomes the globe the emblem's heart holds. Soft luminous painting, no people.
Pure numpy and Pillow.

    python3 tools/s05_design/stills.py [out_dir]     writes still-1.jpg (the first kind word), still-2.jpg (the
                                                     biggest moment), still-3.jpg (just before the ending), 1920x1080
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


def big_words(C, label, lines, col, bright_sky, y=300, size=112):
    """An expression given large: its label in spaced capitals and its exact campaign wording in its own colour,
    filling the upper picture (Anthony, 2026-12-02: the words are the story, never a small caption)."""
    fonts = os.path.join(ROOT, "fonts")
    img = Image.fromarray((np.clip(C.img, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lf = ImageFont.truetype(os.path.join(fonts, "jost-latin-500-normal.ttf"), int(size * 0.32))
    pf = ImageFont.truetype(os.path.join(fonts, "cormorant-garamond-latin-600-italic.ttf"), size)
    c = rgb(col)
    text = c                                    # the exact campaign colour, on any sky
    tc = tuple(int(v * 255) for v in text) + (255,)
    d.text((W / 2, y - size * 0.95), "  ".join(label.upper()), font=lf, fill=tc, anchor="ms")
    for i, ln in enumerate(lines):
        d.text((W / 2, y + i * size * 1.08), ln, font=pf, fill=tc, anchor="ms")
    a = np.asarray(lay, np.float32)[..., 3] / 255.0
    halo = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(size * 0.28)),
                      np.float32) / 255.0
    hcol = np.array([1.0, 0.98, 0.95]) if bright_sky else np.clip(c * 0.8, 0, 1)
    base = np.asarray(img, np.float32)[..., :3] / 255.0
    h = np.clip(halo * 1.8, 0, 1)[..., None] * (0.85 if bright_sky else 0.55)
    base = base * (1 - h) + hcol * h
    out = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    out = Image.alpha_composite(out, lay)
    C.img = np.asarray(out.convert("RGB"), np.float32) / 255.0


# ================================================================= the three stills


# ================================================================= the town and its pieces

CJK = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"     # only for the other-language bubbles in these stills


def font(name, size):
    return ImageFont.truetype(os.path.join(ROOT, "fonts", name), size)


def carnation(C, x, y, r, col, k=1.0):
    """The campaign's flower: a ruffled bloom of layered frilled petals."""
    if r < 1:
        return
    rng = np.random.default_rng(int(x * 7 + y))
    C.glow(x, y, r * 1.4, col, 0.25 * k)
    for ring, (rr, n) in enumerate(((1.0, 9), (0.72, 7), (0.45, 5))):
        polys = []
        for i in range(n):
            a = 2 * math.pi * i / n + ring * 0.4 + rng.uniform(-0.1, 0.1)
            t = np.linspace(-0.55, 0.55, 14)
            frill = 1 + 0.18 * np.sin(t * 40 + i)
            px = x + r * rr * frill * np.sin(a + t) * 1.05
            py = y - r * rr * frill * np.cos(a + t) * 0.8
            polys.append(np.concatenate([[[x, y]], np.stack([px, py], 1)]))
        C.fill(polys, mixc(col, "#FFFFFF", 0.12 * ring), 1.0)


def blossom_tree(C, x, y, s, k, col="#F7B6C8"):
    C.fill([[(x - 5 * s, y), (x + 5 * s, y), (x + 2 * s, y - 60 * s), (x - 2 * s, y - 60 * s)]], "#5A3E4A")
    rng = np.random.default_rng(int(x))
    for i in range(int(26 * k) + 1):
        cx, cy = x + rng.normal(0, 38 * s), y - 75 * s + rng.normal(0, 22 * s)
        C.fill([ellipse(cx, cy, rng.uniform(12, 22) * s, rng.uniform(10, 18) * s)],
               mixc(col, "#E9789A", rng.uniform(0, 0.5)), 0.95)


def petals_drift(C, n, box, seed, cols=("#F7B6C8", "#EA5A5E", "#FFE3EC", "#9CCB8A")):
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    for i in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        C.fill([petal(x, y, rng.uniform(9, 16), rng.uniform(3, 5), rng.uniform(0, 6.3))], cols[i % len(cols)], 0.9)


def bubble(C, cx, cy, w, h, tail_to, alpha=0.92, col="#FFF8EC"):
    """A soft speech bubble (the campaign site's kind-word bubbles) with its tail toward tail_to."""
    r = h * 0.5
    a = np.linspace(-math.pi / 2, math.pi / 2, 20)
    right = np.stack([cx + w / 2 - r + r * np.cos(a), cy + r * np.sin(a)], 1)
    left = np.stack([cx - w / 2 + r - r * np.cos(a), cy - r * np.sin(a)], 1)
    body = np.concatenate([right, left])
    tx, ty = tail_to
    ang = math.atan2(ty - cy, tx - cx)
    bx, by = cx + 0.25 * w * math.cos(ang), cy + 0.45 * h * math.copysign(1, math.sin(ang))
    tail = [(bx - 26, by), (bx + 26, by), (tx, ty)]
    C.glow(cx, cy, h * 0.6, "#FFF0D8", 0.25 * alpha, sx=w / h, sy=1.0)
    C.fill([body, tail], "#DDA48E", 0.8 * alpha, blur=4.0)     # a warm soft rim so it reads on a bright sky
    C.fill([body, tail], col, alpha, blur=1.0)


def text(C, x, y, s, size, col, fontfile, alpha=1.0):
    img = Image.fromarray((np.clip(C.img, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((x, y), s, font=ImageFont.truetype(fontfile, size),
                             fill=tuple(int(v * 255) for v in rgb(col)) + (int(255 * alpha),), anchor="mm")
    C.img = np.asarray(Image.alpha_composite(img, lay).convert("RGB"), np.float32) / 255.0


def small_bubble(C, x, y, s, tail_to, col, cjk=False, size=34):
    f = CJK if cjk else os.path.join(ROOT, "fonts", "cormorant-garamond-latin-600-italic.ttf")
    w = max(150, len(s) * size * (0.95 if cjk else 0.5) + 60)
    bubble(C, x, y, w, size * 1.9, tail_to, 0.88)
    text(C, x, y - 2, s, size, col, f)


# ================================================================= the square

def building(C, x0, x1, y, h, wall, lit, floors=3, awning=None, night=1.0, gable=False):
    """A narrow town building on the square: rows of windows (lit 0..1 warms them), a shop front with an awning."""
    roofc = mixc(wall, "#5A3A52", 0.45)
    C.fill([[(x0, y), (x1, y), (x1, y - h), (x0, y - h)]], wall)
    if gable:
        C.fill([[(x0 - 6, y - h), (x1 + 6, y - h), ((x0 + x1) / 2, y - h - (x1 - x0) * 0.4)]], roofc)
    else:
        C.fill([[(x0 - 6, y - h), (x1 + 6, y - h), (x1 + 6, y - h - 14), (x0 - 6, y - h - 14)]], roofc)
    w = x1 - x0
    n = max(2, int(w // 70))
    fh = (h - 110) / floors
    for f in range(floors):
        for k in range(n):
            cx = x0 + w * (k + 0.5) / n
            cy = y - 110 - fh * (f + 0.5)
            L = lit if (f + k) % 2 == 0 else lit * 0.6
            col = mixc(mixc(wall, "#2A2850", 0.55), "#FFD79A", L)
            if L > 0:
                C.glow(cx, cy, 20, "#FFC27A", 0.35 * L * night)
            C.fill([[(cx - 13, cy + 20), (cx + 13, cy + 20), (cx + 13, cy - 20), (cx - 13, cy - 20)]], col)
            C.fill([[(cx - 17, cy + 20), (cx + 17, cy + 20), (cx + 17, cy + 25), (cx - 17, cy + 25)]],
                   mixc(wall, "#000000", 0.25))
    sf = mixc(mixc(wall, "#2A2850", 0.6), "#FFD9A6", lit)                          # the shop window
    C.fill([[(x0 + 14, y), (x1 - 14, y), (x1 - 14, y - 78), (x0 + 14, y - 78)]], sf)
    if lit > 0:
        C.glow((x0 + x1) / 2, y - 40, w * 0.35, "#FFB870", 0.4 * lit * night, sx=1.6, sy=0.6)
    if awning:
        n_st = max(4, int(w // 26))
        for k in range(n_st):
            a0 = x0 + 6 + (w - 12) * k / n_st
            a1 = x0 + 6 + (w - 12) * (k + 1) / n_st
            C.fill([[(a0, y - 84), (a1, y - 84), (a1 + 4, y - 60), (a0 - 4 + 4, y - 60)]],
                   awning if k % 2 == 0 else mixc("#FFF4E4", wall, 0.15 * night))


def lamp(C, x, y, on):
    C.fill([[(x - 3, y), (x + 3, y), (x + 3, y - 170), (x - 3, y - 170)]], "#3E3656")
    C.fill([ellipse(x, y - 178, 11, 14)], mixc("#4A4266", "#FFE6B0", on))
    if on > 0:
        C.glow(x, y - 178, 26, "#FFD08A", 0.9 * on)
        C.glow(x, y - 10, 70, "#FFC27A", 0.12 * on, sx=2.0, sy=0.3)


def flower_garden(C, cx, cy, rx, ry, bloom, night):
    """The round carnation garden in the middle of the square; bloom 0..1 opens it ring by ring from the centre."""
    C.fill([ellipse(cx, cy, rx + 14, ry + 6)], mixc("#8C7C88", "#E8D8C8", 1 - night * 0.7))
    C.fill([ellipse(cx, cy, rx, ry)], mixc("#2E4A3E", "#5E9A62", 1 - night * 0.6))
    rng = np.random.default_rng(7)
    rings = 4
    for ring in range(rings, -1, -1):
        on = np.clip(bloom * (rings + 1) - ring, 0, 1)
        n = 6 + ring * 7
        for k in range(n):
            a = 2 * math.pi * k / n + ring * 0.3
            fx = cx + rx * (ring + 0.3) / (rings + 1) * math.cos(a)
            fy = cy + ry * (ring + 0.3) / (rings + 1) * math.sin(a) - 6
            C.fill([petal(fx, fy + 8, 14, 3.5, rng.uniform(-0.5, 0.5))], mixc("#2E5A48", "#6FB26A", 0.3 + 0.5 * on))
            if on > 0:
                carnation(C, fx, fy, 9 * on, ("#EA5A5E", "#F49AB4", "#FFFFFF", "#EE62A6")[(k + ring) % 4], on)
    if bloom > 0:
        C.glow(cx, cy - 20, rx * 0.5, "#FFB0A0", 0.2 * bloom, sx=1.8, sy=0.6)


SHOPS = [(-20, 230, 360, "#5A4E80", "#EA5A5E", True), (230, 470, 300, "#4E4C7A", None, False),
         (470, 760, 400, "#584A7C", "#5ABA5A", False), (760, 1150, 330, "#4C4A7A", None, True),
         (1150, 1390, 420, "#5C4C7C", "#F2B25E", False), (1390, 1660, 310, "#504A7A", "#62B2FA", True),
         (1660, 1940, 380, "#564A7C", None, False)]
DAY_WALLS = ["#F4D9C6", "#EFE2CE", "#F6E3C8", "#EADBD2", "#F5D6C2", "#F1E4D0", "#F3DCCB"]


def square(C, lit, garden, lamps, night, y=640, trees=0.0):
    for i, (x0, x1, h, wall, aw, gable) in enumerate(SHOPS):
        wcol = mixc(wall, DAY_WALLS[i], (1 - night) * 0.9 + 0.35 * lit[i] * night)
        building(C, x0, x1, y, h, wcol, lit[i], floors=2 + (h > 340), awning=aw, night=night, gable=gable)
    if trees > 0:
        for tx in (120, 640, 1290, 1800):
            blossom_tree(C, tx, y + 70, 1.5, trees)
    stone = mixc("#3E3862", "#EADCCB", 1 - night * 0.85)
    C.fill([[(-20, y), (W + 20, y), (W + 20, H), (-20, H)]], stone)
    for k in range(1, 9):                                    # paving lines in perspective
        yy = y + (H - y) * (k / 9) ** 1.6
        C.fill([[(-20, yy), (W + 20, yy), (W + 20, yy + 1.5), (-20, yy + 1.5)]], mixc(stone, "#000000", 0.08), 0.8)
    for i, (x0, x1, *_r) in enumerate(SHOPS):
        if lit[i] > 0:
            C.glow((x0 + x1) / 2, y + 60, 160, "#FFB98A", 0.14 * lit[i] * night, sx=1.6, sy=0.35)
    flower_garden(C, 960, y + 240, 420, 110, garden, night)
    for i, lx in enumerate((300, 760, 1160, 1620)):
        lamp(C, lx, y + (120 if lx in (760, 1160) else 160), lamps[i])


# ================================================================= the three stills

def still_1():
    """The first kind word (about 0:16): the square still asleep before sunrise, street lamps still on; the
    bakery on the corner is the only warm window, and the morning greeting floats out of it as a large bubble:
    GREETING, "How are you?". One small ring of carnations has opened in the garden."""
    C = Canvas()
    C.gradient([(0, "#2F2C62"), (300, "#7C6496"), (560, "#E9B2A4"), (640, "#FFE2BE"), (H, "#3A3460")])
    rng = np.random.default_rng(5)
    for _ in range(60):
        C.glow(rng.uniform(0, W), rng.uniform(0, 260), 1.6, "#FFFFFF", rng.uniform(0.2, 0.6))
    square(C, [1.0, 0.15, 0, 0, 0, 0, 0], 0.22, [1, 1, 1, 1], 1.0)
    rng = np.random.default_rng(9)
    for i in range(16):            # warm sparks trailing from the bakery toward the next door
        u = i / 15
        x, yy = 140 + 330 * u, 520 - 120 * math.sin(math.pi * u) + rng.normal(0, 6)
        C.glow(x, yy, 3 + 2 * u, "#FFD6A0", 0.8)
    bubble(C, 1000, 250, 980, 300, (200, 520), 0.9)
    big_words(C, "Greeting", ["\u201cHow are you?\u201d"], "#EA5A5E", True, y=292, size=132)
    return C


def still_2():
    """The biggest moment (about 1:47): the sun is up over the square; the lamps are out, every window and shop
    front warm, awnings bright, the carnation garden in full bloom, blossom trees in flower, petals in the air;
    kind words pass between the shops in other languages; COMPLIMENT fills the sky above."""
    C = Canvas()
    C.gradient([(0, "#8FB4E8"), (260, "#F8D8C8"), (520, "#FFEED2"), (640, "#FFF4DE"), (H, "#E8C6B0")])
    C.glow(1560, 560, 260, "#FFD9A0", 0.35)
    C.glow(1560, 560, 90, "#FFF2C8", 0.6)
    C.fill([ellipse(1560, 560, 48, 48)], np.array([1.6, 1.5, 1.25], np.float32), 1.0)
    square(C, [1] * 7, 1.0, [0, 0, 0, 0], 0.12, trees=1.0)
    petals_drift(C, 90, (0, 330, W, 1000), 21)
    small_bubble(C, 250, 470, "\u00bfC\u00f3mo est\u00e1s?", (130, 560), "#EA5A5E")
    small_bubble(C, 640, 520, "\uc798 \uc9c0\ub0c8\uc5b4\uc694?", (600, 610), "#EA5A5E", cjk=True, size=30)
    small_bubble(C, 1270, 500, "Cheer up!", (1270, 600), "#9E6AF6")
    small_bubble(C, 1720, 420, "\u304a\u5143\u6c17\u3067\u3059\u304b?", (1780, 560), "#EA5A5E", cjk=True,
                 size=28)
    bubble(C, 960, 230, 1120, 330, (900, 470), 0.9)
    big_words(C, "Compliment", ["\u201cYou\u2019re amazing.", "You\u2019re doing great!\u201d"], "#364E96", True,
              y=222, size=100)
    return C


def still_3():
    """Just before the ending (about 2:28): the camera has risen above the rooftops; kind words in many
    languages and carnation petals rise from the square and gather into the Earth, the morning light wrapping
    it; the nine expression lights circle it, ready to become the globe the emblem's heart holds."""
    C = Canvas()
    C.gradient([(0, "#9CC0EE"), (420, "#FBE3D2"), (760, "#FFF3DC"), (H, "#F2D2BC")])
    square(C, [1] * 7, 1.0, [0, 0, 0, 0], 0.12, y=1000, trees=1.0)
    cx, cy, r = 960, 360, 140
    rng = np.random.default_rng(3)
    for i in range(110):
        u = rng.random()
        x0, y0 = rng.uniform(100, 1820), rng.uniform(760, 900)
        x, y = x0 + (cx - x0) * u ** 0.6, y0 + (cy - y0) * u ** 0.6
        if i % 3 == 0:
            C.fill([petal(x, y, 12, 4, rng.uniform(0, 6.3))], ("#F7B6C8", "#EA5A5E", "#9CCB8A")[i % 3], 0.9)
        else:
            C.glow(x, y, 2.5 + 2 * u, "#FFD9A0", 0.8 * (0.4 + u))
    for (bx, by, s, col, cj) in ((560, 640, "Bless you", "#EE62A6", False),
                                 (1380, 650, "\uace0\ub9c8\uc6cc\uc694", "#F2B25E", True),
                                 (620, 520, "Gracias", "#F2B25E", False)):
        small_bubble(C, bx, by, s, (bx + (cx - bx) * 0.3, by + 40), col, cjk=cj, size=34)
    C.glow(cx, cy, r * 1.1, "#FFE8C0", 0.35)
    C.fill_grad([ellipse(cx, cy, r, r, n=120)], "#9FD2FF", "#3E86D6", cy - r, cy + r, 1.0)
    rng2 = np.random.default_rng(11)
    blobs = [ellipse(cx + rng2.uniform(-80, 70), cy + rng2.uniform(-80, 80), rng2.uniform(20, 52),
                     rng2.uniform(14, 38)) for _ in range(9)]
    land = C.mask(blobs) * C.mask([ellipse(cx, cy, r - 2, r - 2, n=120)])
    C.img = C.img * (1 - land[..., None] * 0.85) + rgb("#6CC07A") * land[..., None] * 0.85
    C.glow(cx - 50, cy - 60, 60, "#FFFFFF", 0.25)
    C.glow(cx + r * 0.7, cy - r * 0.2, r * 0.6, "#FFE0A8", 0.35)
    for i, c in enumerate(NINE):
        a = 2 * math.pi * i / 9 + 0.4
        x, y = cx + 1.9 * r * math.cos(a), cy + 0.55 * r * math.sin(a) - 0.2 * r * math.cos(a)
        C.glow(x, y, 16, c, 0.9)
        C.fill([ellipse(x, y, 9, 11)], mixc(c, "#FFFFFF", 0.3), 1.0)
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
