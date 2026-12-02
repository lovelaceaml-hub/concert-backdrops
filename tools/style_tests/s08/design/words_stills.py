"""Song 08 redesign (concert bible section 0, 2026-12-02): concept stills where the Words of Mother's Love are the
story. Frames come from the hill renderer (tools/style_tests/s08/hill/hill.py, the setting the words transform);
each word is set large across the picture in its exact campaign wording and colour (engine/p3d/words.py).

    python tools/style_tests/s08/design/words_stills.py --out project-docs/concert-bible/songs/s08
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "hill"))
sys.path.insert(0, os.path.join(ROOT, "engine"))
import hill as Hm  # noqa: E402
from p3d import words as PW  # noqa: E402

FONTS = os.path.join(ROOT, "fonts")


def big_word(pic, label, dim=0.45):
    """The expression large across the picture: its name in spaced capitals in its colour, its words in Cormorant
    italic, lit with its glow colour; the scene behind is softened so it reads from the back of a hall."""
    e = PW.EXPRESSIONS[PW.LABELS.index(label)]
    col = e["color"]
    glow = e.get("glow", col)
    W, H = pic.size
    base = np.asarray(pic, np.float32) / 255.0
    lf = ImageFont.truetype(os.path.join(FONTS, "jost-latin-500-normal.ttf"), 46)
    f = ImageFont.truetype(os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf"), 128)
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    lab = "  ".join(label.upper())
    n = len(e["lines"])
    y0 = H * 0.5 - (n * 150) / 2 - 40
    rgb = tuple(int(col.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    grgb = tuple(int(glow.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    d.text((W / 2, y0), lab, font=lf, fill=grgb + (255,), anchor="mm")
    for j, line in enumerate(e["lines"]):
        d.text((W / 2, y0 + 120 + 150 * j), line, font=f, fill=(255, 248, 236, 255), anchor="mm")
    a = np.asarray(txt, np.float32) / 255.0
    halo = np.asarray(txt.getchannel("A").filter(ImageFilter.GaussianBlur(28)), np.float32) / 255.0
    halo2 = np.asarray(txt.getchannel("A").filter(ImageFilter.GaussianBlur(70)), np.float32) / 255.0
    g = np.array(grgb, np.float32) / 255.0
    img = base * (1 - dim * np.clip(halo2 * 3, 0, 1))[..., None]
    img = img + g * (0.9 * halo + 0.5 * halo2)[..., None]
    img = img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
    # a thin line of its colour beneath, like a stroke of light
    return Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    t_cmp, t_gra = Hm.T["praise"] + 3.0, Hm.GRA[0] + 3.0
    Hm.CMP = Hm.GRA = (1e9, 1e9)          # the renderer's own small captions off: the big words replace them
    R = Hm.Renderer()
    shots = [("still-1.jpg", Hm.T["entry"] + 1.5, "Encouragement"),     # the hope given as the favor begins to pour
             ("still-2.jpg", t_cmp, "Compliment"),       # the overlooked pools seen and lit
             ("still-3.jpg", t_gra, "Gratitude")]             # thanks rise, peace over the whole hill
    for name, t, label in shots:
        pic = big_word(R.frame(t), label)
        p = os.path.join(a.out, name)
        pic.save(p, quality=86, optimize=True)
        print(p, os.path.getsize(p) // 1024, "KB")


if __name__ == "__main__":
    main()
