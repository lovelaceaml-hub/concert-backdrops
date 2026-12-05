"""Render a Song 10 60 fps frame range with ModernGL scenery and Remotion text."""

import argparse
import numpy as np
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from os import environ

HERE = Path(__file__).resolve().parent
MGL = HERE.parent
sys.path.insert(0, str(MGL))
import kit  # noqa: E402
import s10  # noqa: E402, F401
from p3d import brand  # noqa: E402


def verify_picture(path, width, height, fps, count):
    """Check input plate dimensions, rate and frame count before compositing."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,avg_frame_rate,nb_frames", "-of", "json",
         str(path)], check=True, capture_output=True, text=True,
    )
    picture = json.loads(probe.stdout)["streams"][0]
    expected = (width, height, f"{fps}/1", count)
    actual = (picture["width"], picture["height"], picture["avg_frame_rate"],
              int(picture.get("nb_frames", 0)))
    if actual != expected:
        raise RuntimeError(f"Scenery is {actual}; expected {expected}")


def world_projections(score, first, end, step):
    """Project a fixed world point and a unit baseline during each complete thought."""
    camera = json.loads((MGL / "presets" / "s10.json").read_text())["camera"]
    track = kit.Track(camera)
    aspect = 16 / 9
    states = {}
    for thought in score["thoughts"]:
        start = thought["start"]
        stop = start + thought["enter"] + thought["hold"] + thought["exit"]
        if stop <= first or start >= end:
            continue
        anchor_lens = kit.lens_at(track, start / 60, aspect)
        x, y = thought["at"]
        distance = thought["depth"]
        unit = distance * anchor_lens.tan / 540
        anchor = anchor_lens.pos + anchor_lens.f * distance
        anchor = anchor + unit * ((x - 960) * anchor_lens.r + (540 - y) * anchor_lens.u)
        right = anchor + 220 * unit * anchor_lens.r
        def project(lens, point):
            relative = point - lens.pos
            depth = max(.25, float(relative @ lens.f))
            factor = 540 / (lens.tan * depth)
            return 960 + factor * (relative @ lens.r), 540 - factor * (relative @ lens.u)
        half = 525 if thought["role"] == "phrase" else 440
        for frame in range(first, end, step):
            if not start <= frame < stop:
                continue
            lens = kit.lens_at(track, frame / 60, aspect)
            px, py = project(lens, anchor)
            right_x, right_y = project(lens, right)
            distance_x, distance_y = right_x - px, right_y - py
            scale = float(np.clip(math.hypot(distance_x, distance_y) / 220, .78, 1.10))
            # Stabilize apparent travel while it stays attached to the scene point.\n            px = float(np.clip(px, x - 170, x + 170))\n            py = float(np.clip(py, y - 44, y + 46))\n            # Keep the projected sign inside the stage-safe area.
            safe = half * scale + 42
            states[frame] = {
                "x": round(float(np.clip(px, safe, 1920 - safe)), 3),
                "y": round(float(np.clip(py, 170, 443)), 3),
                "scale": round(scale, 4),
                "angle": round(float(np.clip(math.degrees(math.atan2(distance_y, distance_x)), -3.0, 3.0)), 3),
            }
    return states


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--frames", default="0:16980", help="FIRST:END on the 60 fps picture clock"
    )
    parser.add_argument(
        "--scale", type=float, default=2.0, help="2 for native UHD or 0.5 for a 960 x 540 proof"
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
    score = json.loads((HERE / "score.json").read_text())
    if not (0 <= first < end <= score["output"]["seconds"] * 60):
        parser.error("frame range falls outside the film")
    step = 60 // args.fps
    if first % step or end % step:
        parser.error("the preview frame range must align to its output frame rate")
    units = round(60 * args.scale)
    if not 1 <= units <= 120:
        parser.error("scale must produce an output between 32 x 18 and 3840 x 2160")
    width, height = 32 * units, 18 * units
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="song10-remotion-") as temp:
        work = Path(temp)
        public = work / "public"
        public.mkdir()
        shutil.copytree(MGL / "type", public / "type")
        brand.logo_image(height=980 if units > 60 else 490, ss=3).save(public / "emblem.png")
        scenery = work / "scenery.mp4"
        if args.background:
            shutil.copy2(args.background, scenery)
        else:
            size = f"{width}x{height}"
            subprocess.run(
                [
                    sys.executable,
                    str(MGL / "s10.py"),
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
                env={**environ, "S10_REMOTION_TYPE": "1"},
            )
        verify_picture(scenery, width, height, args.fps, (end - first) // step)
        props = work / "props.json"
        props.write_text(
            json.dumps(
                {
                    "startFrame": first,
                    "frames": (end - first) // step,
                    "fps": args.fps,
                    "width": width,
                    "height": height,
                    "projection": world_projections(score, first, end, step),
                }
            )
        )
        type_plate = work / "lettering.mov"
        subprocess.run(
            [
                str(HERE / "node_modules" / ".bin" / "remotion"),
                "render",
                "index.jsx",
                "Song10",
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
                "-profile:v",
                "high",
                "-g",
                str(args.fps * 2),
                "-preset",
                "slow",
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
