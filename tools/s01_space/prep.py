"""Song 1 in 3D (Blender): prepare the data the Blender scene reads, with the ordinary Python (no bpy).

  - the letters of the starlight words as point lattices (engine/p3d/words.glyphs), in em
  - the official emblem as an RGBA image (engine/p3d/brand.logo_rgba) and the corner signature
  - the nine expression symbols as strokes
  - the music sync (beats, downbeats, sections, loudness) as plain numbers

    python tools/s01_space/prep.py work/s01_space
"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "engine"))

from p3d import brand as BR  # noqa: E402
from p3d import brand_symbols as SY  # noqa: E402
from p3d.words import EXPRESSIONS, glyphs  # noqa: E402

THEME = ["The Words of Mother’s Love", "That Bring Peace"]
TITLE = ["All You Stars of Zion"]
SUBTITLE = ["The Words of Mother’s Love Healing Concert"]
TAGLINE = ["The Words of Mother’s Love That Bring Peace"]


def main(out):
    os.makedirs(out, exist_ok=True)
    words = {}
    for e in EXPRESSIONS:
        if e["label"] in ("Greeting", "Compliment", "Encouragement"):
            words[e["label"]] = (e["label"], e["lines"], e["color"])
    words["Theme"] = ("", THEME, "#FFE9C4")
    words["Title"] = ("", TITLE, "#FFF4E4", "title")
    words["Subtitle"] = ("", SUBTITLE, "#FFE9C4")
    words["Tagline"] = ("", TAGLINE, "#FFE9C4")
    arr = {}
    meta = {}
    for key, spec in words.items():
        label, lines, color = spec[:3]
        g = glyphs(label, lines, n=26000 if key != "Subtitle" else 16000, n_label=4000,
                   font=spec[3] if len(spec) > 3 else None)
        arr[key + "_xy"] = np.stack([g["x"], g["y"]], 1).astype(np.float32)
        arr[key + "_lab"] = np.asarray(g["lab"], bool)
        meta[key] = dict(label=label, lines=lines, color=color, width=float(g["width"]),
                         x0=float(g["x0"]), x1=float(g["x1"]), y0=float(g["y0"]), y1=float(g["y1"]))
    for name in SY.SYMBOLS:
        st = SY.strokes(name)
        arr["sym_" + name] = np.concatenate([np.c_[s, np.full(len(s), k)] for k, s in enumerate(st)]).astype(
            np.float32)
    meta["symbols"] = list(SY.SYMBOLS)
    meta["symbol_colors"] = [BR.EXPRESSION_COLORS[n] for n in SY.SYMBOLS]
    np.savez_compressed(os.path.join(out, "data.npz"), **arr)
    img = BR.logo_image(height=900)
    g = np.asarray(BR.logo_rgba(900, parts=["globe"]))[..., 3] > 40
    ys, xs = np.nonzero(g)
    H, W = g.shape
    meta["emblem_globe"] = [float(((xs.min() + xs.max()) / 2 - W / 2) / H), float((H / 2 - (ys.min() + ys.max()) / 2) / H),
                            float((ys.max() - ys.min()) / 2 / H)]
    img.save(os.path.join(out, "emblem.png"))
    meta["title"], meta["subtitle"], meta["tagline"] = TITLE, SUBTITLE, TAGLINE
    with open(os.path.join(out, "meta.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print("prepared", out, sorted(arr)[:6], "...")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "work", "s01_space"))
