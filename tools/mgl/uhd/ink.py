"""Generate Remotion ink masks for world-space text, then run the original scene."""
import argparse
import json
import math
from pathlib import Path
import runpy
import shutil
import sys

from PIL import Image, ImageDraw


MASK_WIDTH, MASK_HEIGHT = 4096, 3072
original = ImageDraw.ImageDraw.text


def ink_key(text, font, anchor):
    return Path(font.path).name, font.size, anchor or "la", text


def campaign_text(text, font, anchor, kwargs):
    return (
        bool(text.strip())
        and font is not None and getattr(font, "path", None)
        and Path(font.path).parent.name == "type"
        and anchor in (None, "la", "lt")
        and not kwargs
    )


def capture(source, scene, output, height):
    import lettering

    output.mkdir(parents=True, exist_ok=True)
    public_fonts = output / "fonts"
    public_fonts.mkdir(exist_ok=True)
    cfg = json.loads((source / "tools/mgl/presets" / (scene + ".json")).read_text())
    requests = {}

    def collect(draw, xy, text, fill=None, font=None, anchor=None, *args, **kwargs):
        if not args and campaign_text(text, font, anchor, kwargs):
            key = ink_key(text, font, anchor)
            if key not in requests:
                x, y, right, bottom = font.getbbox(text, anchor=key[2])
                left = min(0, x) - 4
                top = min(0, y) - 4
                requests[key] = {
                    "originX": left, "originY": top,
                    "width": math.ceil(right - left + 5),
                    "height": math.ceil(bottom - top + 5),
                    "ascent": font.getmetrics()[0],
                }
        return original(draw, xy, text, fill, font, anchor, *args, **kwargs)

    # Match the native 2160-line scene's texture density, without setting up GL.
    letters = lettering.Lettering.__new__(lettering.Lettering)
    letters.k, letters.fonts = height / 1080, {}
    letters._texture = lambda _: None
    ImageDraw.ImageDraw.text = collect
    try:
        for block in cfg["words"]:
            for line in block["lines"]:
                if "text" in line:
                    for word in line["text"].split(" "):
                        letters.word(word, line.get("font", "serif"), line["size"], line.get("track", 0))
        if scene == "s02":
            from s02_silk import make_page

            for cue in cfg["readings"]:
                make_page(cue)
                if "mode" not in cue:
                    make_page(cue, paragraph=True)
    finally:
        ImageDraw.ImageDraw.text = original

    pages = [[]]
    x = y = row_height = 0
    for key, rectangle in sorted(requests.items(), key=lambda item: -item[1]["height"]):
        w, h = rectangle["width"], rectangle["height"]
        if w > MASK_WIDTH or h > MASK_HEIGHT:
            raise ValueError(f"Line too large for the ink atlas: {key[:3]}")
        if x + w > MASK_WIDTH:
            x, y, row_height = 0, y + row_height, 0
        if y + h > MASK_HEIGHT:
            pages.append([])
            x = y = row_height = 0
        pages[-1].append(dict(rectangle, key=key, x=x, y=y))
        x += w
        row_height = max(row_height, h)
    for font in {key[0] for key in requests}:
        shutil.copyfile(lettering.TYPE / font, public_fonts / font)
    (output / "atlas.json").write_text(json.dumps(
        {"width": MASK_WIDTH, "height": MASK_HEIGHT, "pages": pages},
        ensure_ascii=False,
    ), encoding="utf8")
    print(f"Prepared {len(requests)} exact text masks in {len(pages)} Remotion atlas pages.")


def run(source, scene, atlas, args):
    spec = json.loads((atlas / "atlas.json").read_text())
    masks = {}
    for i, page in enumerate(spec["pages"]):
        with Image.open(atlas / f"page-{i}.png") as sheet:
            if sheet.size != (spec["width"], spec["height"]):
                raise ValueError("Remotion returned an incorrectly sized atlas page")
            sheet = sheet.convert("L")
            for glyph in page:
                x, y, w, h = (glyph[k] for k in ("x", "y", "width", "height"))
                alpha = sheet.crop((x, y, x + w, y + h))
                if not alpha.getbbox():
                    raise ValueError(f"Remotion returned blank campaign lettering: {glyph['key']!r}")
                masks[tuple(glyph["key"])] = (alpha, glyph["originX"], glyph["originY"])

    def print_ink(draw, xy, text, fill=None, font=None, anchor=None, *positional, **kwargs):
        if positional or not campaign_text(text, font, anchor, kwargs):
            return original(draw, xy, text, fill, font, anchor, *positional, **kwargs)
        key = ink_key(text, font, anchor)
        if key not in masks:
            raise ValueError(f"Missing native Remotion mask for {key!r}")
        alpha, x, y = masks[key]
        draw._image.paste(fill, (int(xy[0]) + x, int(xy[1]) + y), alpha)

    ImageDraw.ImageDraw.text = print_ink
    entry = source / "tools/mgl" / f"{scene}.py"
    sys.argv = [str(entry), *args]
    try:
        runpy.run_path(str(entry), run_name="__main__")
    finally:
        ImageDraw.ImageDraw.text = original


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["capture", "run"])
    parser.add_argument("source", type=Path)
    parser.add_argument("scene", choices=["stars", "s02"])
    parser.add_argument("atlas", type=Path)
    parser.add_argument("--ink-height", type=int, default=2160)
    known, args = parser.parse_known_args()
    root = known.source.resolve()
    sys.path.insert(0, str(root / "tools/mgl"))
    if known.action == "capture":
        capture(root, known.scene, known.atlas, known.ink_height)
    else:
        run(root, known.scene, known.atlas, args)


if __name__ == "__main__":
    main()
