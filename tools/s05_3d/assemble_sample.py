"""Join the 60 silent Cycles shards and mux the catalog-verified audio excerpt."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

EXPECTED_AUDIO = "dbfc1a9f5b8118ab76bcabf16d9b0e30bfe07bea140d4405ff4087b6d2ea8781"


def probe(path):
    return json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format",
        "-of", "json", str(path),
    ]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("recording", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if hashlib.sha256(args.recording.read_bytes()).hexdigest() != EXPECTED_AUDIO:
        parser.error("The recording does not match Song 5's concert source")
    parts = sorted(args.artifacts.rglob("part-*.mp4"))
    if [p.name for p in parts] != [f"part-{i:02}.mp4" for i in range(60)]:
        parser.error("Expected one video shard for each of the 60 parts")
    for path in parts:
        streams = probe(path)["streams"]
        if len(streams) != 1:
            raise ValueError(f"Expected a silent video shard: {path}")
        video = streams[0]
        signature = (video["codec_name"], video["width"], video["height"],
                     video["avg_frame_rate"], video["nb_frames"])
        if signature != ("h264", 1920, 1080, "60/1", "30"):
            raise ValueError(f"Unexpected shard format for {path}: {signature}")

    with tempfile.TemporaryDirectory(prefix="s05-sample-mux-") as temp:
        folder = Path(temp)
        for part in parts:
            (folder / part.name).symlink_to(part.resolve())
        listing = folder / "shards.ffconcat"
        listing.write_text("ffconcat version 1.0\n" + "".join(
            f"file {part.name}\n" for part in parts))
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "concat", "-i", str(listing),
            "-ss", "121.40", "-i", str(args.recording), "-t", "30.000",
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(args.output),
        ], check=True)
    final = probe(args.output)
    video, audio = final["streams"]
    if (video["nb_frames"], video["avg_frame_rate"], audio["codec_name"],
            final["format"]["duration"]) != ("1800", "60/1", "aac", "30.000000"):
        raise ValueError(f"Unexpected final duration, frame count, or audio for {args.output}")
    timings = [json.loads(path.read_text()) for path in args.artifacts.rglob("timing-*.json")]
    if len(timings) == 60:
        print(f"Aggregate Blender time: {sum(t['seconds'] for t in timings):.1f} seconds")
    print("Verified 1,800 frames, 1920x1080 at 60 fps, 30 seconds with concert audio.")


if __name__ == "__main__":
    main()
