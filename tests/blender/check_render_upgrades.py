"""Check optical source isolation, parallel frame equality and p3d depth."""

import argparse
import os
from pathlib import Path
import sys

import numpy as np
import OpenEXR

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "engine/blender"), str(ROOT / "engine")]
from post import exr_channels, read_passes, selective_glow


def check_glints():
    beauty = np.full((256, 256, 3), 0.8, dtype="f4")
    black = np.zeros_like(beauty)
    assert np.array_equal(selective_glow(beauty, {"Glint": black}), beauty)
    source = black.copy()
    source[128, 128] = (8, 3, 1)
    four = selective_glow(black, {"Glint": source})
    eight = selective_glow(black, {"HeroGlint": source})
    assert four[128, 130, 0] > four[130, 130, 0]
    assert eight[128, 132, 0] > eight[132, 132, 0] > eight[132, 133, 0]
    assert np.allclose(eight[132, 132] / eight[132, 132, 2], (8, 3, 1), atol=1e-5)
    print("Emitter isolation, four arms and weaker tinted hero diagonals passed")


def compare_parts(first, second):
    with OpenEXR.File(str(first), separate_channels=True) as a, OpenEXR.File(str(second), separate_channels=True) as b:
        left, right = exr_channels(a), exr_channels(b)
        assert left.keys() == right.keys()
        for name, channel in left.items():
            assert np.array_equal(channel.pixels, right[name].pixels), f"Parts differ in {name}"
        print(f"Frame {first.stem} identical across {len(left)} EXR channels")


def check_depth(path):
    from render import Renderer
    import song

    rgb, depth, _ = read_passes(path, require_depth=True)
    height, width = depth.shape
    renderer = Renderer(width, height)
    frame = int(path.stem)
    results = []
    for z in (depth, np.full_like(depth, np.inf), np.full_like(depth, 0.00001)):
        renderer.set_film_plate(rgb, z, 0, song.FILM_DEPTH_SCALE, sky_look=song.FILM_SKY_LOOK)
        results.append(renderer.frame(frame / song.FPS, frame))
    visible, far, near = results
    actual = np.max(np.abs(far - visible), axis=2) > 1e-4
    full = np.max(np.abs(far - near), axis=2) > 1e-4
    assert 0 < actual.sum() <= full.sum(), "The p3d scene needs visible foreground occlusion at this time"
    print(f"Frame {frame} actual Blender Z affected {actual.sum()} pixels. Near-plane control affected {full.sum()}.")


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--parts", nargs=2, type=Path)
    args.add_argument("--depth", type=Path, help="bookend overlap frame, with SONG and FEATURES set")
    options = args.parse_args()
    check_glints()
    if options.parts:
        compare_parts(*options.parts)
    if options.depth:
        os.environ.setdefault("OUT_FPS", "60")
        check_depth(options.depth)


if __name__ == "__main__":
    main()
