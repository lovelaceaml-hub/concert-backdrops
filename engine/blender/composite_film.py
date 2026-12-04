"""Finish a Cycles frame range against its p3d bookends on the local machine.

Set SONG, OUT_FPS=60 and FEATURES as for engine/render.py. Use the colour config
from the same Blender release that wrote the EXRs.
"""

import argparse
import json
import os
from pathlib import Path
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from post import agx_display, bloom, display_rgb, read_passes, selective_glow


def join_weight(seconds, join):
    u = np.clip((seconds - join[0]) / (join[1] - join[0]), 0.0, 1.0)
    return float(u * u * (3.0 - 2.0 * u))


def fit_plate(rgb, depth, w, h, sharpen=0.35):
    """Scale a reduced-size Cycles plate (the films render at 75 percent) to the finishing size.

    Colour is resized in scene-linear light with a Lanczos filter and given the same light unsharp mask the
    earlier PNG path used; depth takes the nearest sample so no edge invents a depth between two surfaces."""
    if rgb.shape[:2] == (h, w):
        return rgb, depth
    from scipy.ndimage import gaussian_filter

    size = (w, h)
    out = np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(rgb[..., c]), mode="F")
                               .resize(size, Image.Resampling.LANCZOS)) for c in range(3)], axis=-1)
    out = np.maximum(out, 0.0)
    if sharpen:
        out = np.maximum(out + sharpen * (out - gaussian_filter(out, (1.0, 1.0, 0))), 0.0)
    near = np.asarray(Image.fromarray(np.ascontiguousarray(depth), mode="F").resize(size, Image.Resampling.NEAREST))
    return out.astype("f4"), near.astype("f4")


def baseline(path, overlay):
    """Apply the existing PNG bloom and screen blend for comparison."""
    if not path.is_file():
        raise FileNotFoundError(path)
    from io import BytesIO

    buffered = BytesIO()
    bloom(path, buffered)
    buffered.seek(0)
    rgb = np.asarray(Image.open(buffered), dtype=np.uint16)
    # The legacy workflow sends each input through H.264 before joining.
    # Work on the source pixels so codec noise cannot bias the comparison.
    return (255 - ((255 - rgb) * (255 - overlay.astype(np.uint16)) + 127) // 255).astype(np.uint8)


def comparison(before, after, frame):
    width, height = 1920, 1080
    output = Image.new("RGB", (width, height), (14, 13, 20))
    draw = ImageDraw.Draw(output)
    font = ImageFont.load_default(size=26)
    for i, (label, rgb) in enumerate((("Before", before), ("After", after))):
        image = Image.fromarray(rgb)
        image.thumbnail((width // 2, height), Image.Resampling.LANCZOS)
        left = i * (width // 2)
        top = (height - image.height) // 2
        output.paste(image, (left, top))
        draw.text((left + 30, top - 52), label, font=font, fill=(244, 232, 220))
    draw.text((30, height - 70), f"Source frame {frame:06d}  |  {frame / 60:.3f} s",
              font=font, fill=(225, 213, 211))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exr", type=Path, required=True)
    parser.add_argument("--before", type=Path, help="legacy Blender PNG directory for side-by-side output")
    parser.add_argument("--ocio", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--range", type=int, nargs=2, metavar=("START", "END"), help="absolute frames, end exclusive")
    parser.add_argument("--frames", type=int, nargs="+", help="specific frames for still comparisons")
    parser.add_argument("--size", type=int, nargs=2, default=(1920, 1080))
    args = parser.parse_args()
    if (args.range is None) == (args.frames is None):
        parser.error("select exactly one of --range and --frames")
    os.environ.setdefault("OUT_FPS", "60")
    from render import Renderer
    import song

    if song.FPS != 60:
        parser.error("this film pipeline requires OUT_FPS=60")
    w, h = args.size
    args.out.mkdir(parents=True, exist_ok=True)
    upgraded = Renderer(w, h)
    original = Renderer(w, h, ctx=upgraded.ctx) if args.before else None
    display = agx_display(args.ocio)
    black = np.zeros((h, w, 3), dtype="f4")
    no_depth = np.full((h, w), np.inf, dtype="f4")
    stats = []
    for frame in args.frames if args.frames is not None else range(*args.range):
        seconds = frame / song.FPS
        mix = join_weight(seconds, song.FILM_JOIN)
        opening = getattr(song, "FILM_OPEN", None)
        if opening and seconds < opening[1]:
            mix = 1.0 - join_weight(seconds, opening)
        name = f"{frame:06d}"
        start = time.perf_counter()
        needs_plate = mix < 1.0
        if needs_plate:
            rgb, depth, sources = read_passes(args.exr / f"{name}.exr", require_depth=True)
            rgb = selective_glow(rgb, sources)
            rgb, depth = fit_plate(rgb, depth, w, h)
        else:
            rgb, depth = black, no_depth
        upgraded.set_film_plate(rgb, depth, mix, song.FILM_DEPTH_SCALE, sky_look=song.FILM_SKY_LOOK)
        after = display_rgb(upgraded.frame(seconds, frame), display)
        if upgraded.film_cards is not None:
            after = upgraded.film_cards.apply(after, seconds)
        after_time = time.perf_counter() - start
        before_time = None
        if original:
            start = time.perf_counter()
            overlay = np.frombuffer(original.frame(seconds, frame), dtype=np.uint8).reshape(h, w, 3)
            path = args.before / f"{name}.png"
            before = baseline(path, overlay) if path.is_file() or needs_plate else overlay
            before_time = time.perf_counter() - start
            output = comparison(before, after, frame)
        else:
            output = Image.fromarray(after)
        output.save(args.out / f"{name}.png")
        stats.append(dict(frame=frame, before_seconds=before_time, after_seconds=after_time))
        print(f"FINISH {name} {after_time:.3f}s", flush=True)
    (args.out / "timings.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    main()
