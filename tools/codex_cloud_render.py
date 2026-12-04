#!/usr/bin/env python3
"""Render independent frame ranges on one Codex Cloud machine and mux the score."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
import json
import os
from pathlib import Path
import subprocess
import sys


def cpu_count():
    available = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()
    quota_path = Path("/sys/fs/cgroup/cpu.max")
    if quota_path.is_file():
        quota, period = quota_path.read_text().split()
        if quota != "max":
            available = min(available or 1, max(1, int(quota) // int(period)))
    return available or 1


def inspect(path, count, width, height, fps):
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path),
    ])
    streams = json.loads(result)["streams"]
    if len(streams) != 1 or streams[0]["codec_type"] != "video":
        raise ValueError(f"{path}: each range must contain just one video stream")
    media = streams[0]
    if (media["width"], media["height"], Fraction(media["r_frame_rate"]),
        int(media.get("nb_frames", 0))) != (width, height, fps, count):
        raise ValueError(f"{path}: wrong dimensions, frame rate or frame count")
    return tuple(media.get(field) for field in (
        "codec_name", "profile", "pix_fmt", "time_base", "sample_aspect_ratio",
        "color_range", "color_space", "color_transfer", "color_primaries",
    ))


def render_range(renderer, audio, first, last, path, env):
    with path.with_suffix(".log").open("wb") as log:
        result = subprocess.run([
            sys.executable, str(renderer), "--audio", str(audio), "--range", str(first),
            str(last), "--output", str(path),
        ], stdout=log, stderr=subprocess.STDOUT, env=env, check=False)
    if result.returncode:
        raise RuntimeError(f"Range {first}–{last} failed. See {log.name}")
    return path


def stitch(parts, audio, output, source_start, audio_duration, frame_count, fps):
    manifest = output.parent / f"{output.stem}-ranges.txt"
    manifest.write_text("".join(
        "file '" + str(path).replace("'", "'\\''") + "'\n" for path in parts
    ))
    temporary = output.with_suffix(".partial.mp4")
    try:
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(manifest),
            "-ss", str(source_start), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0",
            "-af", f"atrim=duration={audio_duration},afade=t=in:d=0.18,apad",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", str(frame_count/fps),
            "-map_metadata", "-1", "-movflags", "+faststart", str(temporary),
        ], check=True)
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--renderer", required=True, type=Path)
    parser.add_argument("--audio", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--cuts", nargs="+", type=int, required=True,
                        help="Increasing frame boundaries including zero and the final exclusive frame")
    parser.add_argument("--source-start", type=float, default=0.)
    parser.add_argument("--audio-duration", type=float)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--workers", type=int)
    parser.add_argument("--reuse-part", nargs=2, action="append", default=[], metavar=("INDEX", "FILE"),
                        help="Reuse a matching video-only range from this source, indexed from zero")
    args = parser.parse_args()
    cuts = args.cuts
    if len(cuts) < 2 or cuts[0] != 0 or any(a >= b for a, b in zip(cuts, cuts[1:])):
        parser.error("--cuts must start at zero and increase strictly")
    if min(args.width,args.height,args.fps) <= 0 or args.source_start < 0:
        parser.error("Use positive video dimensions and frame rate and a nonnegative audio start")
    end_time = cuts[-1]/args.fps
    duration = end_time if args.audio_duration is None else args.audio_duration
    if not 0 < duration <= end_time:
        parser.error("--audio-duration must be positive and fit within the video")
    renderer, audio = args.renderer.resolve(strict=True), args.audio.resolve(strict=True)
    output = args.output.resolve()
    if output.suffix.lower() != ".mp4":
        parser.error("--output must have an .mp4 extension")
    work = output.parent / f"{output.stem}-parts"
    work.mkdir(parents=True, exist_ok=True)
    ranges = list(zip(cuts,cuts[1:]))
    parts = [work / f"part-{i:03d}.mp4" for i in range(len(ranges))]
    reused = set()
    for index, path in args.reuse_part:
        i = int(index)
        if not 0 <= i < len(parts) or i in reused:
            parser.error("Each --reuse-part index must be valid and unique")
        reused.add(i)
        parts[i] = Path(path).resolve(strict=True)

    cpus = cpu_count()
    workers = args.workers if args.workers is not None else cpus
    if workers <= 0:
        parser.error("--workers must be positive")
    workers = min(workers, cpus, max(1, len(ranges)-len(reused)))
    env = os.environ.copy()
    env["LIBGL_ALWAYS_SOFTWARE"] = "1"
    env["OPENBLAS_NUM_THREADS"] = "1"
    env.setdefault("LP_NUM_THREADS", str(max(1, (cpus-1)//workers)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = [
            pool.submit(render_range, renderer, audio, first,last,parts[i],env)
            for i, (first,last) in enumerate(ranges) if i not in reused
        ]
        for job in jobs:
            print(job.result(), flush=True)

    traits = [
        inspect(path,last-first,args.width,args.height,args.fps)
        for path, (first,last) in zip(parts,ranges)
    ]
    if len(set(traits)) != 1 or traits[0][0] != "h264":
        raise ValueError("The ranges must have matching H.264 format, timing and color settings")
    stitch(parts,audio,output,args.source_start,duration,cuts[-1],args.fps)
    print(output)


if __name__ == "__main__":
    main()
