"""Join the silent Cycles shards and add the verified private recording."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

RECORDING = "b0b0de6a6f29a6dfc9dbdab935f8049360f05e77896f89cb52b68365f6f61d71"
FPS = 60
FRAMES = 1800
SHARDS = 90
REVIEW = (0, 300, 600, 900, 1200, 1500, 1740)


def probe(file):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(file)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shards", type=Path, required=True)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if hashlib.sha256(args.audio.read_bytes()).hexdigest() != RECORDING:
        parser.error("Audio must be the catalogued Song 6 concert recording")

    args.out.mkdir(parents=True, exist_ok=True)
    entries = []
    render_seconds = 0.0
    for part in range(SHARDS):
        bundle = args.shards / f"s06-v2-{part}"
        segment = bundle / "part.mp4"
        stats = probe(segment)
        streams = stats["streams"]
        if len(streams) != 1:
            raise ValueError(f"Unexpected streams in {segment}")
        stream = streams[0]
        if (stream["width"], stream["height"], stream["r_frame_rate"], int(stream["nb_frames"])) != (
            1920, 1080, "60/1", 20
        ):
            raise ValueError(f"Invalid frame specification in {segment}")
        log = (bundle / "render.log").read_text()
        recorded = re.findall(r"FRAME (\d+) ELAPSED ([\d.]+)", log)
        if [int(n) for n, _ in recorded] != list(range(part * 20, part * 20 + 20)):
            raise ValueError(f"Frame log does not match shard {part}")
        render_seconds += float(recorded[-1][1])
        path = str(segment.resolve()).replace("'", "'\\''")
        entries.append(f"file '{path}'\nduration 0.333333333333")
        for frame in REVIEW:
            if frame // 20 == part:
                shutil.copyfile(bundle / f"{frame:04d}.png", args.out / f"{frame // FPS:02d}s.png")

    concat = args.out / "segments.ffconcat"
    concat.write_text("ffconcat version 1.0\n" + "\n".join(entries) + "\n")
    output = args.out / "Song 06 - Heavenly Mother Tells Us to Be Grains - 30-second sample v2.mp4"
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-safe", "0", "-f", "concat", "-i", str(concat),
        "-ss", "38.18", "-i", str(args.audio), "-map", "0:v:0", "-map", "1:a:0",
        "-t", "30", "-af", "afade=t=in:st=0:d=0.20,afade=t=out:st=28.9:d=1.1",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(output),
    ], check=True)
    final = probe(output)
    video, audio = final["streams"]
    if (int(video["nb_frames"]), video["r_frame_rate"], video["duration"], audio["duration"]) != (
        FRAMES, "60/1", "30.000000", "30.000000"
    ):
        raise ValueError(f"Final duration mismatch: {final}")
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(output), "-f", "null", "-"], check=True)
    print(f"{output.name}: {FRAMES} native frames; {render_seconds:.1f} aggregate render seconds")


if __name__ == "__main__":
    main()
