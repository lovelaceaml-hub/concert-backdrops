"""Composite the Song 11 lockup and bright promo typography on native 3D frames.

Placement follows tools/s11_full2/s11_cards.py and engine/titles.py's promo card.
"""
import argparse
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine"))
sys.path.insert(0, str(ROOT / "engine/blender"))
from p3d import brand
from post import bloom

SONG = "May No One Ever Feel Lonely"
THEME = "The Words of Mother’s Love That Bring Peace"


def ease(x):
    x = min(1, max(0, x))
    return x*x*(3-2*x)


class Typography:
    def __init__(self, size):
        self.w, self.h = size
        self.s = self.h / 1080
        self.size = size
        self.concert = self.lockup("concert")
        self.title = self.lockup("song")
        self.corner = self.lockup("corner")
        self.end = self.lockup("end")
        rng = np.random.default_rng(17)
        y, x = np.nonzero(np.array(self.title.getchannel("A")) > 180)
        idx = rng.choice(len(x), min(4200, len(x)), replace=False)
        self.dust = np.column_stack((x[idx], y[idx], rng.random((len(idx), 4))))

    def font(self, family, weight, size, italic=False):
        style = "italic" if italic else "normal"
        path = ROOT / "fonts" / f"{family}-latin-{weight}-{style}.ttf"
        return ImageFont.truetype(str(path), max(4, round(size*self.s)))

    def lockup(self, kind):
        img = Image.new("RGBA", self.size)
        draw = ImageDraw.Draw(img)
        cx = self.w / 2
        s = self.s
        cream, gold, coral, navy, blue = "#FFF6E8", "#F6D38B", "#F35763", "#272751", "#0345A5"
        cg, jo, of = "cormorant-garamond", "jost", "outfit"

        def center(y, text, family, weight, size, color, italic=False, track=0):
            font = self.font(family, weight, size, italic)
            if track == 0:
                draw.text((cx, y*s), text, font=font, fill=color, anchor="mt")
                return
            x = cx - (font.getlength(text) + track*s*(len(text)-1))/2
            for i, letter in enumerate(text):
                draw.text((x + font.getlength(text[:i]) + track*s*i, y*s), letter,
                          font=font, fill=color, anchor="lt")

        def logo(width, center_y, x=None):
            height = width * s / brand.LOGO_ASPECT
            im = brand.logo_image(height=round(height), pad=0.025)
            img.alpha_composite(im, (round(x*s) if x is not None else round(cx-im.width/2),
                                     round(center_y*s - im.height/2)))

        if kind == "concert":
            logo(192, 319)
            center(412, "HEALING CONCERT", jo, 500, 30, gold, track=9)
            center(469, "The Words of Mother’s Love", cg, 500, 96, cream)
            center(565, "That Bring Peace", cg, 500, 72, cream, italic=True)
            draw.line((cx-62*s, 655*s, cx+62*s, 655*s), fill=gold, width=max(1, round(2*s)))
            center(683, "LAS VEGAS", jo, 400, 26, gold, track=8)
        elif kind == "song":
            center(347, "May No One", cg, 600, 128, cream)
            center(485, "Ever Feel Lonely", cg, 500, 109, cream, italic=True)
            draw.line((cx-80*s, 635*s, cx+80*s, 635*s), fill=gold, width=max(1, round(2*s)))
        elif kind == "corner":
            logo(172.8, 925, x=93)
            for y, value, weight, size, it in [(889, SONG, 600, 42, False),(937, THEME, 500, 34, True)]:
                draw.text((292*s,y*s), value, font=self.font(cg,weight,size,it), fill=cream,
                          anchor="lt", stroke_width=max(1,round(s)), stroke_fill="#3A2939")
        else:
            logo(267, 233)
            center(339, "HEALING CONCERT", of, 600, 28, coral, track=9)
            center(391, "The Words of", of, 500, 73, navy)
            center(483, "Mother’s Love", of, 800, 171, coral)
            center(673, "That Bring Peace", of, 800, 122, blue)
        return img

    @staticmethod
    def paste(frame, layer, alpha):
        if alpha <= 0.001:
            return
        if alpha < .999:
            layer = layer.copy()
            layer.putalpha(layer.getchannel("A").point(lambda p: round(p*alpha)))
        frame.alpha_composite(layer)

    def sparks(self, frame, progress):
        if not 0 < progress < 1:
            return
        layer = Image.new("RGBA", self.size)
        draw = ImageDraw.Draw(layer)
        amount = math.sin(math.pi*progress)
        for x, y, r, theta, weight, radius in self.dust:
            d = 18 + 115 * r
            x = x + math.cos(theta*math.tau)*d*amount*self.s
            y = y + math.sin(theta*math.tau)*d*amount*self.s - 19*self.s*amount
            a = round(155*amount*(.28+.72*weight))
            rr = (.45 + radius*1.55)*self.s
            draw.ellipse((x-rr,y-rr,x+rr,y+rr), fill=(255,232,185,a))
        frame.alpha_composite(layer)

    def frame(self, source, index):
        img = source.convert("RGBA")
        t = index / 60
        if t < 8:
            concert = 1-ease((t-3.25)/.73)
            title = ease((t-3.64)/.81)*(1-ease((t-7.12)/.84))
            self.paste(img, self.concert, concert)
            self.paste(img, self.title, title)
            self.sparks(img, (t-3.55)/1.0)
            self.sparks(img, (t-7.03)/.95)
        elif t < 21:
            gain = ease((t-12.20)/.42)*(1-ease((t-15.14)/.45))
            self.paste(img, self.corner, gain)
        if 27.22 < t < 28.60:
            flare = ease((t-27.22)/.78) * (1-ease((t-28.0)/.60))
            img = Image.blend(img, Image.new("RGBA", self.size, (255,242,226,255)), .83*flare)
            if t >= 27.48:
                card = ease((t-27.48)/.58)
                self.paste(img, self.end, card)
        elif t >= 28.60:
            self.paste(img, self.end, 1)
        return img.convert("RGB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    cards = None
    for path in sorted(args.source.glob("*.png")):
        target = args.destination / path.name
        bloom(path, target)
        with Image.open(target) as image:
            if cards is None:
                cards = Typography(image.size)
            frame = cards.frame(image, int(path.stem))
        frame.save(target)


if __name__ == "__main__":
    main()
