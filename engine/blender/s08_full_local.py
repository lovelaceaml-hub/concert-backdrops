"""Render, resume, and encode Song 8 on a single Codex machine."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import time

from PIL import Image
from s08_sample_encode import bloom, RECORDING, SIZE

FPS = 60
COUNT = math.ceil((209.0841 + 15) * FPS)
CHUNK = 120
ROOT = Path(__file__).resolve().parents[2]


def probe(path):
    return json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]
    ))


def complete(path, count):
    try:
        stream = probe(path)["streams"][0]
        return (stream["codec_name"], stream["width"], stream["height"],
                stream["avg_frame_rate"], int(stream["nb_frames"])) == ("h264", *SIZE, "60/1", count)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError):
        return False


def encode(path, files):
    args = [
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
        "-video_size", "1920x1080", "-framerate", "60", "-i", "-", "-an",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
        "-crf", "16", "-threads", "1", str(path),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as pipe:
        try:
            for frame in files:
                with Image.open(frame) as image:
                    if image.size != SIZE:
                        raise ValueError(f"{frame}: expected {SIZE}, got {image.size}")
                    pipe.stdin.write(bloom(image.convert("RGB")).tobytes())
        finally:
            pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError(f"encoder failed for {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync", type=Path, required=True)
    parser.add_argument("--recording", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--samples", type=int, default=1)
    a = parser.parse_args()
    a.work = a.work.resolve()
    a.recording = a.recording.resolve()
    a.sync = a.sync.resolve()
    a.out = a.out.resolve()
    if hashlib.sha256(a.recording.read_bytes()).hexdigest() != RECORDING:
        parser.error("the input does not match the Song 8 concert recording")
    binary = subprocess.check_output(
        [sys.executable, "scripts/install-blender.py", "--check"], cwd=ROOT, text=True).strip()
    parts = a.work / "parts"
    logs = a.work / "logs"
    for folder in (parts, logs, a.out.parent):
        folder.mkdir(parents=True, exist_ok=True)
    bounds = list(range(0, COUNT, CHUNK))

    def chunk(start):
        stop = min(start + CHUNK, COUNT)
        part = parts/f"part-{start:05}.mp4"
        if part.exists() and complete(part, stop-start):
            print(f"Reuse verified frames {start} to {stop-1}", flush=True)
            return part
        frames = a.work/f"frames-{start:05}"
        files = [frames/f"frame-{n:04}.jpg" for n in range(start+1, stop+1)]
        temp = parts/f"transient-{start:05}.mp4"
        for attempt in range(1, 4):
            try:
                first_missing = stop
                for index, frame in enumerate(files):
                    try:
                        with Image.open(frame) as im:
                            assert im.size == SIZE
                            im.load()
                    except (OSError, AssertionError):
                        first_missing = start+index
                        break
                if first_missing < stop:
                    with (logs/f"{start:05}.log").open("ab", buffering=0) as log:
                        run = [binary, "-b", "-t", str(a.threads), "--python-exit-code", "1",
                               "-P", "engine/blender/s08_full.py", "--",
                               "--sync", str(a.sync), "--out", str(frames),
                               "--start", str(first_missing), "--stop", str(stop),
                               "--samples", str(a.samples)]
                        subprocess.run(run, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
                encode(temp, files)
                if not complete(temp, stop-start):
                    raise RuntimeError(f"invalid packet count in {temp}")
                temp.replace(part)
                shutil.rmtree(frames)
                print(f"Verified frames {start} to {stop-1}", flush=True)
                return part
            except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
                print(f"Frames {start} to {stop-1}, attempt {attempt}: {exc}", flush=True)
                if attempt == 3:
                    raise
                time.sleep(4*attempt)

    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        results = list(pool.map(chunk, bounds))
    listing = a.work/"concat.txt"
    listing.write_text("".join(f"file parts/{p.name}\n" for p in sorted(results)))
    temp = a.out.with_name(a.out.stem + ".partial.mp4")
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(listing),
                    "-i",str(a.recording),"-map","0:v:0","-map","1:a:0","-c:v","copy",
                    "-c:a","aac","-b:a","320k","-af","apad","-t",f"{COUNT/FPS:.6f}",
                    "-movflags","+faststart",str(temp)],check=True)
    assert complete(temp,COUNT), "the combined picture has an incorrect format or cadence"
    info=probe(temp)
    audio,= [s for s in info["streams"] if s["codec_type"]=="audio"]
    assert audio["codec_name"]=="aac" and float(audio["duration"]) >= COUNT/FPS-0.036
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(temp),"-f","null","-"],check=True)
    temp.replace(a.out)
    print(f"Verified {COUNT} native 1080p60 frames with complete score: {a.out}",flush=True)


if __name__=="__main__":
    main()
