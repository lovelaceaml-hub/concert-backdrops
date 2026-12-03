"""Encode the local Cycles sequence and add the catalog-verified audio excerpt."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

EXPECTED_AUDIO = "dbfc1a9f5b8118ab76bcabf16d9b0e30bfe07bea140d4405ff4087b6d2ea8781"


def probe(path):
    return json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format",
        "-of", "json", str(path),
    ]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path)
    parser.add_argument("recording", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if hashlib.sha256(args.recording.read_bytes()).hexdigest() != EXPECTED_AUDIO:
        parser.error("The recording does not match Song 5's concert source")
    frames = sorted(args.frames.glob("frame-*.png"))
    if [path.name for path in frames] != [f"frame-{i:04}.png" for i in range(1800)]:
        parser.error("Expected every locally rendered frame from frame-0000.png to frame-1799.png")
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-n",
        "-framerate", "60", "-start_number", "0", "-i", str(args.frames / "frame-%04d.png"),
        "-ss", "121.40", "-i", str(args.recording), "-t", "30.000",
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "fast",
        "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", str(args.output),
    ], check=True)
    final = probe(args.output)
    video, audio = final["streams"]
    if (video["width"], video["height"], video["codec_name"],
            video["nb_frames"], video["avg_frame_rate"], audio["codec_name"],
            final["format"]["duration"]) != (1920, 1080, "h264", "1800", "60/1", "aac", "30.000000"):
        raise ValueError(f"Unexpected final duration, frame count, or audio for {args.output}")
    print("Verified 1,800 frames, 1920x1080 at 60 fps, 30 seconds with concert audio.")


if __name__ == "__main__":
    main()
