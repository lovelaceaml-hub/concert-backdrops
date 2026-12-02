"""Song 08 campaign redesign (concert bible section 0, 2026-12-02): concept stills for "Favor That Reaches Every Home".

One home's window at sunset, warm with a mother's love and a carnation on the sill; kind words pass from it to the
next home in speech bubbles (also in other languages), each window they reach lights up, blossoms open along the
street, and by evening the whole valley glows and the thanks rise to the sky. New drawing code.

    python tools/style_tests/s08/design/campaign_stills.py --out project-docs/concert-bible/songs/s08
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
from p3d import words as PW  # noqa: E402

W, H = 1920, 1080
FONTS = os.path.join(ROOT, "fonts")
SERIF_I = os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf")
JOST = os.path.join(FONTS, "jost-latin-500-normal.ttf")
CJK = [p for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
       if os.path.exists(p)]


def hx(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def c8(h, a=255):
    return tuple(int(255 * v) for v in hx(h)) + (int(a),)


def sky(img, stops):
    ys = np.linspace(0, 1, H)
    for (a, ca), (b, cb) in zip(stops[:-1], stops[1:]):
        m = (ys >= a) & (ys <= b)
        u = ((ys[m] - a) / (b - a))[:, None]
        img[m] = (hx(ca) * (1 - u) + hx(cb) * u)[:, None, :]


def hills(d, base, amp, col, f, ph):
    pts = [(x, base - amp * (0.5 + 0.5 * math.sin(x * f + ph)) - 0.3 * amp * math.sin(x * f * 2.7 + 1)) for x in range(0, W + 21, 20)]
    d.polygon(pts + [(W, H), (0, H)], fill=col)
    return pts


def house(d, gd, x, y, s, lit, wall="#3a2a44", roof="#2a1a34", warm="#ffe6b8"):
    """A small house (silhouette) with a window: dark, or warm with a mother's love."""
    w, h = 90 * s, 64 * s
    d.polygon([(x - w / 2, y), (x + w / 2, y), (x + w / 2, y - h), (x, y - h - 40 * s), (x - w / 2, y - h)], fill=c8(wall))
    d.polygon([(x - w / 2 - 8 * s, y - h + 2), (x, y - h - 44 * s), (x + w / 2 + 8 * s, y - h + 2)], fill=c8(roof))
    ww, wh = 26 * s, 24 * s
    for dx in (-18 * s, 18 * s):
        box = (x + dx - ww / 2, y - h * 0.62 - wh / 2, x + dx + ww / 2, y - h * 0.62 + wh / 2)
        if lit > 0:
            d.rectangle(box, fill=c8(warm, 255 * min(lit, 1)))
            gd.ellipse((box[0] - 50 * s, box[1] - 40 * s, box[2] + 50 * s, box[3] + 40 * s), fill=c8("#b07a40", 255 * lit))
        else:
            d.rectangle(box, fill=c8("#1a1424"))


def carnation(d, x, y, s, col="#EE62A6"):
    d.line([(x, y), (x + 4 * s, y + 70 * s)], fill=c8("#5a8a4a"), width=max(int(4 * s), 1))
    d.ellipse((x + 4 * s, y + 30 * s, x + 26 * s, y + 40 * s), fill=c8("#6aa05a"))
    for k in range(14):
        a = k * 2 * math.pi / 14
        r = (10 + 6 * (k % 2)) * s
        d.ellipse((x + r * math.cos(a) - 9 * s, y + r * math.sin(a) * 0.8 - 9 * s, x + r * math.cos(a) + 9 * s,
                   y + r * math.sin(a) * 0.8 + 9 * s), fill=c8(col if k % 3 else "#f6a0c8"))
    d.ellipse((x - 8 * s, y - 8 * s, x + 8 * s, y + 8 * s), fill=c8("#d84a8a"))


def petals(d, rng, n, cols, box):
    x0, y0, x1, y1 = box
    for _ in range(n):
        x, y = x0 + (x1 - x0) * rng.random(), y0 + (y1 - y0) * rng.random()
        r = 4 + 6 * rng.random()
        a = rng.random() * math.pi
        pts = [(x + r * math.cos(a + t) * (1 if i % 2 == 0 else 0.45), y + r * math.sin(a + t) * (1 if i % 2 == 0 else 0.45))
               for i, t in enumerate(np.linspace(0, 2 * math.pi, 9)[:-1])]
        d.polygon(pts, fill=c8(cols[int(rng.integers(len(cols)))], 220))


def bubble(d, gd, x, y, text, font, col, tail=None, pad=26, bg="#fff8ee", alpha=235):
    """A speech bubble like the campaign site's, with a little tail toward `tail`."""
    lines = text.split("\n")
    probe = ImageDraw.Draw(Image.new("L", (4, 4)))
    tw = max(probe.textlength(l, font=font) for l in lines)
    lh = font.size * 1.15
    w, h = tw + 2 * pad, lh * len(lines) + 1.4 * pad
    box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    gd.rounded_rectangle((box[0] - 18, box[1] - 18, box[2] + 18, box[3] + 18), radius=h / 2, fill=c8(col, 255))
    d.rounded_rectangle(box, radius=min(h / 2, 46), fill=c8(bg, alpha), outline=c8(col), width=4)
    if tail:
        tx, ty = tail
        d.polygon([(x - 18, box[3] - 2), (x + 18, box[3] - 2), (tx, ty)], fill=c8(bg, alpha))
    for j, l in enumerate(lines):
        d.text((x, box[1] + 0.7 * pad + lh * (j + 0.5)), l, font=font, fill=c8("#3a2a4a"), anchor="mm")


def big_words(d, gd, label, cy, size=92):
    """The expression large in its exact wording, on a soft cream bubble edged in its campaign colour."""
    e = PW.EXPRESSIONS[PW.LABELS.index(label)]
    f = ImageFont.truetype(SERIF_I, size)
    lf = ImageFont.truetype(JOST, 34)
    text = "\n".join(e["lines"])
    bubble(d, gd, W / 2, cy, text, f, e.get("glow", e["color"]), tail=(W / 2 + 120, cy + 190), pad=44, alpha=242)
    lab = "  ".join(label.upper())
    d.text((W / 2, cy - 108 - (len(e["lines"]) - 1) * 52), lab, font=lf, fill=c8(e["color"]), anchor="mm",
           stroke_width=6, stroke_fill=c8("#fff8ee"))


def finish(img, glow_im, vign=0.25):
    g = np.asarray(glow_im, np.float32)[..., :3] / 255.0
    g = ndimage.gaussian_filter(g, (22, 22, 0)) + 0.5 * ndimage.gaussian_filter(g, (60, 60, 0))
    img = img + 0.55 * g
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - vign * ((xx / W - 0.5) ** 2 * 1.4 + (yy / H - 0.5) ** 2 * 2.0)
    return np.clip(img * v[..., None], 0, 1)


def compose(base, layer):
    a = np.asarray(layer, np.float32) / 255.0
    return base * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]


def lang_font(size, text):
    if any(ord(c) > 0x2FFF for c in text) and CJK:
        return ImageFont.truetype(CJK[0], size)
    return ImageFont.truetype(JOST, size)


def still(kind):
    rng = np.random.default_rng(int(kind))
    img = np.zeros((H, W, 3), np.float32)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d, gd = ImageDraw.Draw(lay), ImageDraw.Draw(gl)
    if kind == "1":
        # sunset: one home's window, warm cream with a mother's love; a carnation on the sill; the neighbour's
        # window is still dark; the first kind words travel from this home to the next
        sky(img, [(0, "#4a3a7a"), (0.4, "#c0607a"), (0.62, "#f59a6a"), (0.78, "#ffd08a"), (1, "#ffe6b8")])
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        img += hx("#fff0c8") * (np.exp(-(np.hypot(xx - 1400, yy - 620) / 300) ** 2) * 0.6)[..., None]
        hills(d, 700, 90, c8("#6a4a7a"), 0.004, 1.0)
        hills(d, 820, 60, c8("#4a3058"), 0.006, 2.0)
        house(d, gd, 520, 900, 3.2, 1.0, wall="#5a3a50", roof="#3a2238")
        house(d, gd, 1260, 840, 1.7, 0.0)
        house(d, gd, 1600, 800, 1.2, 0.0)
        carnation(d, 470, 790, 1.0)
        carnation(d, 520, 800, 0.9, "#F2B25E")
        carnation(d, 570, 792, 1.0, "#f6a0c8")
        petals(d, rng, 60, ["#f6a0c8", "#ffd0a0", "#ffffff", "#8ac070"], (300, 200, 1500, 900))
        big_words(d, gd, "Encouragement", 300, 80)
        bubble(d, gd, 1180, 560, "Cheer up!", lang_font(40, "Cheer up!"), "#9E6AF6", tail=(1250, 640))
        bubble(d, gd, 1520, 520, "¡Ánimo!", lang_font(36, "¡Ánimo!"), "#9E6AF6", tail=(1590, 600))
    elif kind == "2":
        # dusk: the street down the hill, window after window lit, blossoms out, praise passing between homes
        sky(img, [(0, "#2a2a6a"), (0.45, "#8a4a86"), (0.7, "#e07a7a"), (0.85, "#f5b080"), (1, "#ffd8a8")])
        hills(d, 640, 80, c8("#5a3a6a"), 0.004, 3.0)
        street = [(160 + 220 * i, 980 - 46 * i) for i in range(8)]
        for i, (x, y) in enumerate(street):
            house(d, gd, x, y, 1.6 - 0.1 * i, 1.0 if i < 7 else 0.4)
            if i % 2 == 0:
                for k in range(5):
                    bx, by = x + 70 + 18 * k, y - 120 - 20 * math.sin(k)
                    d.ellipse((bx - 22, by - 22, bx + 22, by + 22), fill=c8(["#f6a0c8", "#ffd0e0", "#EE62A6"][k % 3], 235))
        petals(d, rng, 120, ["#f6a0c8", "#ffd0a0", "#ffffff", "#8ac070", "#EE62A6"], (0, 150, W, 1000))
        big_words(d, gd, "Compliment", 330, 86)
        for (x, y, t) in ((300, 610, "すごいね！"), (880, 560, "¡Eres increíble!"), (1500, 600, "Bravo!")):
            bubble(d, gd, x, y, t, lang_font(36, t), "#8C9FEA", tail=(x + 30, y + 70))
    else:
        # glowing evening: the whole valley lit; thanks rise from every home to the sky; the world begins to show
        sky(img, [(0, "#0e1440"), (0.5, "#2a2e6a"), (0.75, "#6a4a86"), (0.9, "#c07a86"), (1, "#f0b090")])
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.hypot(xx - W / 2, (yy - 3200) * 1.0)
        rim = np.exp(-((r - 2500) / 18) ** 2)
        img += hx("#9ad0ff") * (rim * 0.8)[..., None]
        for _ in range(500):
            x, y = rng.random() * W, 120 + rng.random() * 560
            if y < 700:
                d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(255, 246, 228, int(150 * rng.random())))
        hills(d, 760, 70, c8("#2a2048"), 0.003, 1.0)
        for i in range(70):
            x, y = rng.random() * W, 800 + rng.random() * 260
            s = 0.4 + 0.8 * (y - 800) / 260
            house(d, gd, x, y, s, 1.0, wall="#241a34", roof="#180f24")
        for i in range(40):
            x, y = rng.random() * W, 300 + rng.random() * 450
            t = ["Thank you", "ありがとう", "Gracias", "Merci", "Obrigado", "Danke", "Grazie"][i % 7]
            f = lang_font(20 + int(10 * rng.random()), t)
            if abs(x - W / 2) < 560 and 180 < y < 520:
                continue
            bubble(d, gd, x, y, t, f, "#F2B25E", pad=14, alpha=200)
        big_words(d, gd, "Gratitude", 330, 82)
    img = compose(img, lay)
    return Image.fromarray((finish(img, gl) * 255 + 0.5).astype(np.uint8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for k in "123":
        p = os.path.join(a.out, f"still-{k}.jpg")
        still(k).save(p, quality=86, optimize=True)
        print(p, os.path.getsize(p) // 1024, "KB")


if __name__ == "__main__":
    main()
