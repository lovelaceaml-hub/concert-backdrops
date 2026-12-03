"""Encode the complete local Cycles frame sequence with the concert recording."""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

RECORDING = "b0b0de6a6f29a6dfc9dbdab935f8049360f05e77896f89cb52b68365f6f61d71"
FPS = 60
FRAMES = 1800
REVIEW = (0, 300, 600, 900, 1200, 1500, 1740)
TITLE = "Song 06 - Heavenly Mother Tells Us to Be Grains - 30-second sample v2.mp4"


def probe(file):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(file)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)["streams"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, required=True)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if hashlib.sha256(args.audio.read_bytes()).hexdigest() != RECORDING:
        parser.error("Audio must be the catalogued Song 6 concert recording")

    frames = sorted(p.name for p in args.frames.glob("[0-9][0-9][0-9][0-9].png"))
    expected = [f"{i:04d}.png" for i in range(FRAMES)]
    if frames != expected:
        missing = [name for name in expected if name not in set(frames)]
        parser.error(f"Expected 1,800 contiguous native frames. Missing {len(missing)} beginning with {missing[:4]}")

    args.out.mkdir(parents=True, exist_ok=True)
    output = args.out / TITLE
    temporary = output.with_suffix(".part.mp4")
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-framerate", str(FPS), "-start_number", "0", "-i", str(args.frames / "%04d.png"),
        "-ss", "38.18", "-i", str(args.audio), "-map", "0:v:0", "-map", "1:a:0",
        "-t", "30", "-af", "afade=t=in:st=0:d=0.20,afade=t=out:st=28.9:d=1.1",
        "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
        "-threads", "4", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(temporary),
    ], check=True)
    video, audio = probe(temporary)
    if (int(video["nb_frames"]), video["width"], video["height"], video["r_frame_rate"],
        video["duration"], audio["duration"], video["codec_name"], audio["codec_name"]) != (
        FRAMES, 1920, 1080, "60/1", "30.000000", "30.000000", "h264", "aac"
    ):
        raise ValueError("The encode does not match the required delivery format")
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(temporary), "-f", "null", "-"], check=True)
    temporary.replace(output)
    for frame in REVIEW:
        shutil.copyfile(args.frames / f"{frame:04d}.png", args.out / f"{frame // FPS:02d}s.png")
    print(output)


if __name__ == "__main__":
    main()
