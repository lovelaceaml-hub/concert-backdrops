"""Render a Song 11 60 fps frame range with ModernGL scenery and Remotion text."""

import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent
MGL = HERE.parent
sys.path.insert(0, str(MGL))
import kit  # noqa: E402
from s11 import LetteringAir, brand, shot_camera_time  # noqa: E402


def project(lens, p):
    off = np.asarray(p) - lens.pos
    depth = off @ lens.f
    if depth < 0.25:
        return None
    px = 540 / (lens.tan * depth)
    return (960 + px * (off @ lens.r), 540 - px * (off @ lens.u))


def render_props(score, first, end, fps):
    cuts = [cut["frame"] for cut in score["shots"]]
    tracks = [kit.Track(cut["camera"]) for cut in score["shots"]]

    def view(t):
        index = max(0, bisect_right(cuts, round(t * 60)) - 1)
        shot = score["shots"][index]
        return kit.lens_at(tracks[index], shot_camera_time(shot, t), 16 / 9), shot["view"]

    cues = score["expressions"] + score["passages"]
    lights = [LetteringAir(cue, view(cue["enter"])[0]) for cue in cues]
    projections = [{} for _ in cues]
    church = {}
    emblem = {}
    cx = score["zion"]["centre_x"] + 0.60
    z = score["zion"]["church_z"] + 3.79
    sign = [
        (cx - 3.55, 11.30, z),
        (cx + 3.55, 11.30, z),
        (cx + 3.55, 10.07, z),
        (cx - 3.55, 10.07, z),
    ]
    badge = [
        (cx - 1.02, 9.87, z),
        (cx + 1.02, 9.87, z),
        (cx + 1.02, 7.83, z),
        (cx - 1.02, 7.83, z),
    ]
    step = 60 // fps
    for frame in range(first, end, step):
        t = frame / 60
        lens, shot = view(t)
        for i, light in enumerate(lights):
            if light.enter <= t <= light.end:
                projections[i][frame] = light.project(lens)
        if shot in ("lake", "path", "zion", "performance") and lens.pos[2] > z + 1:
            quad = [project(lens, coord) for coord in sign]
            if all(p is not None for p in quad) and math.dist(quad[0], quad[1]) >= 37:
                church[frame] = quad
                emblem[frame] = [project(lens, coord) for coord in badge]
    return {
        "startFrame": first,
        "frames": (end - first) // step,
        "fps": fps,
        "projections": projections,
        "churchSign": church,
        "churchEmblem": emblem,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--frames", default="0:16980", help="FIRST:END on the 60 fps picture clock"
    )
    parser.add_argument(
        "--scale", type=float, default=1.0, help="e.g. 0.5 for 960 x 540"
    )
    parser.add_argument(
        "--background",
        type=Path,
        help="reuse a verified scenery-only clip for this frame range",
    )
    parser.add_argument("--concurrency", default="2")
    parser.add_argument("--fps", type=int, default=60, choices=(10, 15, 30, 60))
    parser.add_argument("--log", default="warn")
    parser.add_argument(
        "--browser-executable", type=Path, help="use an installed stable Chrome"
    )
    args = parser.parse_args()
    first, end = map(int, args.frames.split(":"))
    score = json.loads((MGL / "presets" / "s11.json").read_text())
    if not (0 <= first < end <= score["output"]["seconds"] * 60):
        parser.error("frame range falls outside the film")
    step = 60 // args.fps
    if first % step or end % step:
        parser.error("the preview frame range must align to its output frame rate")
    units = round(60 * args.scale)
    if not 1 <= units <= 60:
        parser.error("scale must produce an output between 32 x 18 and 1920 x 1080")
    width, height = 32 * units, 18 * units
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="song11-remotion-") as temp:
        work = Path(temp)
        public = work / "public"
        public.mkdir()
        shutil.copytree(MGL / "type", public / "type")
        shutil.copy2(HERE / "church-emblem.png", public / "church-emblem.png")
        brand.logo_image(height=490, ss=3).save(public / "emblem.png")
        scenery = work / "scenery.mp4"
        if args.background:
            shutil.copy2(args.background, scenery)
        else:
            size = f"{width}x{height}"
            subprocess.run(
                [
                    sys.executable,
                    str(MGL / "s11.py"),
                    str(scenery),
                    "--frames",
                    f"{first // step}:{end // step}",
                    "--size",
                    size,
                    "--fps",
                    str(args.fps),
                    *(("--subframes", "1") if args.fps < 60 else ()),
                ],
                check=True,
            )
        props = work / "props.json"
        props.write_text(
            json.dumps(
                {
                    **render_props(score, first, end, args.fps),
                    "width": width,
                    "height": height,
                }
            )
        )
        type_plate = work / "lettering.mov"
        subprocess.run(
            [
                str(HERE / "node_modules" / ".bin" / "remotion"),
                "render",
                "index.jsx",
                "Song11",
                str(type_plate),
                f"--public-dir={public}",
                f"--props={props}",
                f"--concurrency={args.concurrency}",
                "--codec=prores",
                "--prores-profile=4444",
                "--pixel-format=yuva444p10le",
                "--image-format=png",
                "--color-space=bt709",
                f"--log={args.log}",
                *(
                    [f"--browser-executable={args.browser_executable}"]
                    if args.browser_executable
                    else []
                ),
            ],
            check=True,
            cwd=HERE,
        )
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-y",
                "-i",
                str(scenery),
                "-i",
                str(type_plate),
                "-filter_complex",
                "[0:v][1:v]overlay=shortest=1:format=auto,format=yuv420p",
                "-an",
                "-c:v",
                "libx264",
                "-crf",
                "15",
                "-preset",
                "fast",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-movflags",
                "+faststart",
                str(output),
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
