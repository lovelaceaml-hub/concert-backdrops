"""Song 9 (campaign film): bake the kind-word speech bubbles into points (engine/songs/s09_bubbles.npz).

Each bubble is the word in a rounded speech bubble, as points on the lit pixels (x right, y up, metres, about
0.64 m of text height at scale 1). Baked once so the cloud render needs no extra fonts (Korean and Japanese).
The words are the campaign's everyday kind words in several languages (no song lyrics).

    python tools/s09_home/make_bubbles.py
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LATIN = os.path.join(ROOT, "fonts", "jost-latin-500-normal.ttf")
KO = "/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf"
JP = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
WORDS = [("How are you?", LATIN), ("고마워요", KO), ("Gracias", LATIN), ("ありがとう", JP), ("Merci", LATIN),
         ("Cheer Up", LATIN), ("Thank you", LATIN), ("Obrigado", LATIN), ("안녕하세요", KO), ("Danke", LATIN),
         ("Grazie", LATIN), ("こんにちは", JP), ("It's okay", LATIN), ("After you", LATIN)]


def glyphs(text, font, px=80, keep=0.5, seed=0):
    f = ImageFont.truetype(font, px)
    x0, y0, x1, y1 = f.getbbox(text)
    W, H = x1 - x0 + px, y1 - y0 + px
    im = Image.new("L", (W, H + px // 2), 0)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((3, 3, W - 4, H - 4), radius=px // 2, outline=255, width=max(3, px // 12))
    d.polygon([(W * 0.24, H - 5), (W * 0.17, H + px // 2 - 3), (W * 0.36, H - 5)], fill=255)
    d.text((px // 2 - x0, px // 2 - y0), text, font=f, fill=255)
    a = np.asarray(im) > 128
    ys, xs = np.nonzero(a)
    r = np.random.default_rng(seed).random(len(xs)) < keep
    s = 0.8 / px
    return np.stack([(xs[r] - W / 2) * s, -(ys[r] - H / 2) * s], 1).astype(np.float32)


def main():
    pts, idx = [], []
    for k, (w, f) in enumerate(WORDS):
        g = glyphs(w, f, seed=k)
        pts.append(g)
        idx.append(np.full(len(g), k, np.int16))
        print(f"{k:2d} {len(g):6d} points")
    out = os.path.join(ROOT, "engine", "songs", "s09_bubbles.npz")
    np.savez_compressed(out, pts=np.concatenate(pts), word=np.concatenate(idx))
    print(out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
