"""Pixel-measured concert lettering and the aligned, transparent corner signature."""

from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
import numpy as np

WORK = Path("/private/tmp/s10-radiance")
AWARDS = {
    "H2177": ("LONDON  /  2018", "Green Apple Gold Award", "ASEZ • Environmental Best Practice"),
    "H2184": (
        "THE GREEN ORGANISATION  /  2020",
        "Green World Gold Award",
        "ASEZ • Greenship Network",
    ),
    "H2268": (
        "GLOBAL CHOIR COMPETITION  /  2022",
        "UNCCD Executive Secretary’s Award",
        "ASEZ • United Nations Convention to Combat Desertification",
    ),
}


def block(cards, key, rows, root, maxw=1600):
    fonts = root / "tools/mgl/type"
    scale = 1.5
    names = {
        "sans": "jost-latin-500-normal.ttf",
        "serif": "cormorant-garamond-latin-600-normal.ttf",
        "italic": "cormorant-garamond-latin-600-italic.ttf",
    }
    pieces = []
    for text, style, sz in rows:
        font = ImageFont.truetype(str(fonts / names[style]), round(sz * scale))
        lines = [""]
        for word in text.split():
            trial = (lines[-1] + " " + word).strip()
            if lines[-1] and font.getlength(trial) > maxw * scale:
                lines.append(word)
            else:
                lines[-1] = trial
        for line in lines:
            b = font.getbbox(line)
            stroke = round(scale * (2.0 if sz >= 60 else 1.65))
            im = Image.new("RGBA", (b[2] - b[0] + 12, b[3] - b[1] + 12))
            ImageDraw.Draw(im).text(
                (6 - b[0], 6 - b[1]),
                line,
                font=font,
                fill=(255, 226, 158) if style == "sans" and sz < 47 else (255, 252, 242),
                stroke_width=stroke,
                stroke_fill=(26, 19, 43, 225),
            )
            pieces.append(im)
    gap = round(5 * scale)
    canvas = Image.new(
        "RGBA",
        (max(p.width for p in pieces), sum(p.height for p in pieces) + gap * (len(pieces) - 1)),
    )
    y = 0
    for im in pieces:
        canvas.alpha_composite(
            im, ((canvas.width - im.width) // 2 if key in ("song-title", "event") else 0, y)
        )
        y += im.height + gap
    tex = cards.C.texture(canvas.size, 4, canvas.tobytes())
    tex.build_mipmaps()
    tex.repeat_x = tex.repeat_y = False
    cards.g[key] = (tex, canvas.width / canvas.height)
    if not hasattr(cards, "sizes"):
        cards.sizes = {}
    cards.sizes[key] = np.array(canvas.size) / scale


def place(cards, key, x, y, alpha, center=False):
    w, h = cards.sizes[key]
    left = x - w / 2 if center else x
    cards.show(key, ((left + w / 2) / 960 - 1, 1 - (y - h / 2) / 540), w / 960, alpha)


def story_assets(cards, root, cues, tag):
    for j, (_, __, top, title) in enumerate(cues):
        block(cards, (tag, j), [(top, "sans", 44), (title, "serif", 82)], root)


def sign_assets(cards, root):
    block(
        cards,
        "concert-sign",
        [
            ("Our Mother Saves the World", "serif", 58),
            ("The Words of Mother’s Love That Bring Peace", "italic", 47),
        ],
        root,
    )


def signature(cards, t):
    from procession import WINDOWS

    for a, b in WINDOWS:
        if a < t < b:
            h = cards.sizes["concert-sign"][1]
            q = float(np.clip(min((t - a) / 0.75, (b - t) / 0.85), 0.0, 1.0))
            place(cards, "concert-sign", 241, 963 + h / 2, q * q * (3 - 2 * q))


def award_assets(cards, root, labels):
    for key, old in labels.items():
        top, name, who = AWARDS.get(key, old)
        block(
            cards,
            ("honor", key),
            [(top, "sans", 43), (name, "serif", 83), (who, "sans", 45)],
            root,
            maxw=770,
        )


def book_assets(cards, root):
    for key, rows in [
        (
            "event",
            [
                ("HEALING CONCERT", "sans", 53),
                ("The Words of Mother’s Love", "serif", 109),
                ("That Bring Peace", "italic", 103),
                ("LAS VEGAS", "sans", 54),
            ],
        ),
        ("song-title", [("Our Mother", "serif", 125), ("Saves the World", "italic", 125)]),
    ]:
        block(cards, key, rows, root, maxw=1710)
