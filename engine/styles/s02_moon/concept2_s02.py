"""Song 02, The Rose: concept stills for the redesign "The Words That Thaw" (concert bible section 0, 2026-12-02).

The film is about three Words of Mother's Love bringing peace to a moonlit winter: Respect gathers the cold,
separate shards into one ring of light; Inclusiveness heals the cracked ice into a calm mirror; Encouragement
thaws the whole winter, and a rose of light opens where its light entered the snow.

Concept stills only (for Anthony's approval of the design): the moonlit world comes from film_s02m.py; the shards,
cracks, thaw, ring and the large screen-filling words are drawn over it here.

    python engine/styles/s02_moon/concept2_s02.py --out project-docs/concert-bible/songs/s02
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
FONTS = os.path.join(ROOT, "fonts")
W, H = 1920, 1080

# exact campaign wording and colours (engine/p3d/words.py)
RESPECT = ("RESPECT", ["“I’d love to hear more", "about your thoughts.”"], "#667AF6", "#97A5FA")
INCLUSIVENESS = ("INCLUSIVENESS", ["“It’s okay. I understand.”"], "#5ABA5A", None)
ENCOURAGEMENT = ("ENCOURAGEMENT", ["“I’ll pray (or root) for you.", "Everything will go well.”"], "#9E6AF6", None)


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def base(t, keep_rose=False):
    """The moonlit world of film_s02m at time t, without its old small caption and old rose (redrawn here)."""
    import film_s02m as F
    P = F.Painter(W, H, bookends=False)
    st = F.PLAN.state

    def state(tt):
        u = st(tt)
        u["phrase"] = None
        if not keep_rose:
            u["uRose"] = (0.0, 0.0, 0.0, 0.0)
        return u
    F.PLAN.state = state
    try:
        out = P.frame(t)
    finally:
        F.PLAN.state = st
    return np.frombuffer(out, np.uint8).reshape(H, W, 3)[::-1].astype(np.float32)


def glow_layer(draw_fn, blur):
    m = Image.new("L", (W, H), 0)
    draw_fn(ImageDraw.Draw(m))
    a = np.asarray(m, np.float32) / 255.0
    g = np.asarray(m.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255.0
    return a, g


def add_light(img, mask, colour, k):
    return 255.0 - (255.0 - img) * (1.0 - np.clip(mask * k, 0, 1)[..., None] * (rgb(colour) / 255.0))


def big_words(img, word, alpha=1.0, cy=0.36):
    """The expression filling the screen: its label in Jost capitals, its exact wording large in Cormorant."""
    label, lines, col, glow = word
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    f_lab = ImageFont.truetype(os.path.join(FONTS, "jost-latin-500-normal.ttf"), 46)
    f_txt = ImageFont.truetype(os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf"), 118 if len(lines) > 1 else 132)
    y = H * cy - (len(lines) * 128 + 70) / 2
    lab = " ".join(label)
    d.text(((W - d.textlength(lab, font=f_lab)) / 2, y), lab, font=f_lab, fill=255)
    y += 78
    for ln in lines:
        d.text(((W - d.textlength(ln, font=f_txt)) / 2, y), ln, font=f_txt, fill=255)
        y += 128
    a = np.asarray(m, np.float32) / 255.0
    g = np.asarray(m.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255.0
    img = img * (1.0 - 0.45 * np.clip(g * 2.0, 0, 1)[..., None] * alpha)                   # a soft shade behind
    img = add_light(img, g, glow or col, 0.9 * alpha)
    c = rgb(col) * 0.75 + 255.0 * 0.25 if glow is None else rgb(glow)
    return img * (1.0 - a[..., None] * alpha) + c[None, None, :] * a[..., None] * alpha


def shards(img, gather, warm):
    """The cold pictures of love: harsh shards of ice, apart; Respect turns them toward each other into a ring."""
    out = img
    cx, cy, R = W * 0.5, H * 0.66, 210
    homes = [(W * 0.16, H * 0.70), (W * 0.50, H * 0.80), (W * 0.84, H * 0.69), (W * 0.30, H * 0.86), (W * 0.70, H * 0.86)]
    for i, (hx, hy) in enumerate(homes):
        ang = -math.pi / 2 + 2 * math.pi * i / len(homes)
        rx, ry = cx + R * 1.6 * math.cos(ang), cy + R * 0.45 * math.sin(ang)
        x, y = hx + (rx - hx) * gather, hy + (ry - hy) * gather
        tilt = (0.5 - (i % 2)) * 0.6 * (1 - gather) + (math.atan2(cy - y, cx - x) + math.pi / 2) * 0.3 * gather
        hgt = 280 * (1 - 0.45 * gather)

        def poly(d, x=x, y=y, tilt=tilt, hgt=hgt):
            pts = [(-40, 0), (-22, -hgt * 0.55), (-6, -hgt), (10, -hgt * 0.62), (24, -hgt * 0.78), (44, 0)]
            ct, st = math.cos(tilt), math.sin(tilt)
            d.polygon([(x + px * ct - py * st, y + px * st + py * ct) for px, py in pts], fill=255)
        a, g = glow_layer(poly, 10)
        col = "#BFD3F0" if warm < 0.5 else "#C9CCFA"
        out = out * (1 - a[..., None] * 0.85) + rgb(col)[None, None] * a[..., None] * 0.85
        out = add_light(out, g, col, 0.7)

        def facet(d, x=x, y=y, tilt=tilt, hgt=hgt):                     # a hard bright edge down the shard
            ct, st = math.cos(tilt), math.sin(tilt)
            d.line([(x + 2 * ct, y + 2 * st), (x - (-6) * 0 + 6 * st * 0 - (-hgt) * st * 0.97, y - hgt * ct * 0.97)], fill=255, width=3)
        fa, _ = glow_layer(facet, 2)
        out = add_light(out, fa, "#FFFFFF", 0.9)
    if gather > 0.5:
        def ring(d):
            d.ellipse([cx - R * 1.6, cy - R * 0.45, cx + R * 1.6, cy + R * 0.45], outline=255, width=6)
        a, g = glow_layer(ring, 18)
        out = add_light(out, g, "#97A5FA", 1.1 * (gather - 0.5) * 2)
        out = add_light(out, a, "#E4E8FF", 0.8 * (gather - 0.5) * 2)
    return out


def thaw(img, amount):
    """Encouragement's light: violet warmth falling into the snow and spreading as the ice melts."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    seed = (W * 0.40, H * 0.80)
    d = np.hypot((xx - seed[0]) / W, (yy - seed[1]) / H * 1.6)
    warm = np.clip(1.0 - d / (0.15 + 0.7 * amount), 0, 1) ** 1.5 * (yy > H * 0.5)
    img = img * (1 - 0.25 * warm[..., None]) + np.array([255, 205, 225], np.float32) * 0.25 * warm[..., None]
    rng = np.random.default_rng(3)
    m = Image.new("L", (W, H), 0)
    d2 = ImageDraw.Draw(m)
    for _ in range(260):
        x = seed[0] + rng.normal(0, 260)
        y = rng.uniform(H * 0.30, seed[1])
        r = rng.uniform(1.5, 4.5)
        d2.ellipse([x - r, y - r, x + r, y + r], fill=255)
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(2)), np.float32) / 255.0
    return add_light(img, a, "#B79BFA", 1.2 * amount)


def rose(img, cx, cy, s, colours):
    """The rose of light that opens where Encouragement's light entered the snow, with the three words' colours
    woven round it."""
    out = img
    GA = 2.39996323
    for j in range(70):
        i = 69 - j
        a = i * GA
        rr = 4.6 * s * math.sqrt(i + 0.6)
        px, py = cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.8
        inner = i / 69.0
        ln = (3 + 8 * inner ** 0.8) * s
        col = (np.array([140, 26, 56]) * (1 - inner ** 0.8) + np.array([250, 210, 225]) * inner ** 0.8)

        def petal(d, px=px, py=py, a=a, ln=ln):
            d.ellipse([px - ln, py - ln * 0.7, px + ln, py + ln * 0.7], fill=255)
        m, g = glow_layer(petal, 3)
        out = out * (1 - m[..., None] * 0.9) + col[None, None] * m[..., None] * 0.9
    for k, colr in enumerate(colours):
        def rib(d, k=k):
            pts = [(cx + math.cos(u) * (250 + 22 * math.sin(3 * u + k * 2.1)),
                    cy + math.sin(u) * (95 + 12 * math.sin(3 * u + k * 2.1)) - 20 * k) for u in np.linspace(0, 6.29, 120)]
            d.line(pts, fill=255, width=4)
        a, g = glow_layer(rib, 8)
        out = add_light(out, g, colr, 0.9)
        out = add_light(out, a, colr, 0.7)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="project-docs/concert-bible/songs/s02")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    stills = {}
    # 1: the cold, divided winter: harsh shards of ice apart under the moon (before Respect)
    stills["still-1"] = shards(base(20.0), 0.0, 0.0)
    # 2: the biggest moment: Encouragement fills the screen; its violet light falls and the snow begins to thaw
    img = thaw(base(171.0), 0.55)
    img = shards(img, 1.0, 1.0)
    stills["still-2"] = big_words(img, ENCOURAGEMENT)
    # 3: just before the ending: the thawed world; the rose of light with the three words' colours; the moon
    #    is becoming the Earth
    img = thaw(base(203.0), 1.0)
    stills["still-3"] = rose(img, W * 0.40, H * 0.68, 5.2, ["#667AF6", "#5ABA5A", "#9E6AF6"])
    for name, im in stills.items():
        path = os.path.join(a.out, name + ".jpg")
        pic = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
        q = 90
        while True:
            pic.save(path, quality=q, optimize=True)
            if os.path.getsize(path) < 400_000 or q < 50:
                break
            q -= 5
        print(path, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    main()
