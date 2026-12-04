"""Assemble the native Song 8 scene frames with bloom and the concert recording."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

COUNT = 1800
SIZE = (1920, 1080)
RECORDING = "7ae86d29fcda41c42f89f960fde0fe8f4573f7b73b2249e327bdbf174db7c81c"


def bloom(frame):
    small = frame.resize((480, 270), Image.Resampling.BOX)
    r, g, b = small.split()
    peak = ImageChops.lighter(ImageChops.lighter(r, g), b)
    highlight = ImageChops.multiply(small, Image.merge("RGB", (peak, peak, peak))
                                   .point(lambda n: max(0, n - 178) * 1.23))
    local = highlight.filter(ImageFilter.GaussianBlur(2.5))
    broad = highlight.filter(ImageFilter.GaussianBlur(8.8))
    glow = ImageChops.add(local, broad, scale=1.36)
    return ImageChops.screen(frame, glow.resize(SIZE, Image.Resampling.BILINEAR))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path)
    parser.add_argument("recording", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    frames = [args.frames / f"frame-{n:04d}.png" for n in range(1, COUNT + 1)]
    missing = [p.name for p in frames if not p.is_file()]
    if missing:
        parser.error(f"{len(missing)} missing scene frames, starting at {missing[0]}")
    if hashlib.sha256(args.recording.read_bytes()).hexdigest() != RECORDING:
        parser.error("the recording does not match the Song 8 concert source")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_name(args.output.stem + ".partial.mp4")
    command = [
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
        "-video_size", "1920x1080", "-framerate", "60", "-i", "-", "-ss", "177.35",
        "-i", str(args.recording), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264",
        "-preset", "fast", "-crf", "18", "-threads", "4", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "320k", "-af", "afade=t=in:d=0.12,afade=t=out:st=29.55:d=0.45",
        "-t", "30", "-movflags", "+faststart", str(temporary),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for index, path in enumerate(frames):
            with Image.open(path) as source:
                if source.size != SIZE:
                    raise ValueError(f"{path} has size {source.size}, expected {SIZE}")
                encoder.stdin.write(bloom(source.convert("RGB")).tobytes())
            if index % 120 == 0:
                print(f"Encoded {index + 1}/{COUNT} frames", flush=True)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg encode failed")

    report = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(temporary)]))
    video, audio = report["streams"]
    assert (video["codec_name"], video["width"], video["height"], video["avg_frame_rate"],
            int(video["nb_frames"])) == ("h264", *SIZE, "60/1", COUNT)
    assert audio["codec_name"] == "aac" and float(report["format"]["duration"]) == 30.0
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(temporary), "-f", "null", "-"], check=True)
    temporary.replace(args.output)


if __name__ == "__main__":
    main()
