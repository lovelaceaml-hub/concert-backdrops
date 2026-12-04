#!/usr/bin/env python3
"""Join the 60 native Cycles video chunks and add the verified concert audio."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path


AUDIO_SHA256 = "45ba01babded6297abef3ea531154c7e3c6a75a690af370461457a5e82cb19f9"
SOURCE_IN = "164.46"


def run(*args):
    subprocess.run(args, check=True)


def probe(path):
    return json.loads(subprocess.check_output(
        ("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parts", type=Path, help="Directory containing the downloaded s02-native-* artifacts")
    parser.add_argument("audio", type=Path, help="Catalogued original Song 2 recording")
    parser.add_argument("output", type=Path)
    parser.add_argument("--frames", type=Path, required=True)
    args = parser.parse_args()
    with args.audio.open("rb") as audio:
        if hashlib.file_digest(audio, "sha256").hexdigest() != AUDIO_SHA256:
            parser.error("the recording does not match the selected Song 2 concert source")
    chunks = {}
    for path in args.parts.rglob("*.mp4"):
        if not path.stem.isdigit():
            continue
        index = int(path.stem)
        if index in chunks:
            parser.error(f"duplicate native render chunk {index}")
        video = probe(path)["streams"]
        if len(video) != 1 or video[0]["codec_type"] != "video" or (
            video[0]["width"], video[0]["height"], video[0]["avg_frame_rate"], video[0]["nb_frames"]
        ) != (1920, 1080, "60/1", "30"):
            parser.error(f"unexpected frame count, resolution, or frame rate in {path}")
        chunks[index] = path.resolve()
    if set(chunks) != set(range(60)):
        parser.error("expected all 60 distinct native render chunks")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        concat = Path(tmp) / "concat.txt"
        paths = [str(chunks[i]).replace("'", "'\\''") for i in range(60)]
        concat.write_text("".join(f"file '{p}'\n" for p in paths), encoding="utf-8")
        run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
            "-ss", SOURCE_IN, "-i", str(args.audio), "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-af",
            "afade=t=in:d=0.4,afade=t=out:st=28.9:d=1.1",
            "-t", "30", "-movflags", "+faststart", str(args.output))
    video, audio = probe(args.output)["streams"]
    if video["nb_frames"] != "1800" or video["duration"] != "30.000000" or audio["codec_type"] != "audio":
        raise SystemExit("Unexpected final video frame count, duration, or audio stream")
    run("ffmpeg", "-v", "error", "-i", str(args.output), "-f", "null", "-")
    args.frames.mkdir(parents=True, exist_ok=True)
    for seconds in (0, 5, 10, 15, 20, 25, 29):
        run("ffmpeg", "-v", "error", "-y", "-ss", str(seconds), "-i", str(args.output),
            "-frames:v", "1", "-q:v", "3", str(args.frames / f"at-{seconds:02d}s.jpg"))


if __name__ == "__main__":
    main()
