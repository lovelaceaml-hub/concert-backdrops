"""Verify Song 8's checked visual stream was copied intact into the music master."""
import json
from pathlib import Path
import subprocess
import sys


def probe(path):
    output = subprocess.check_output([
        "ffprobe", "-v", "error", "-count_packets", "-show_streams", "-show_format", "-of", "json", str(path)
    ])
    return json.loads(output)


def picture_digest(path):
    return subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0", "-c", "copy",
        "-f", "hash", "-hash", "sha256", "-"
    ], text=True).strip()


def check(silent, music, fps, size):
    width, height = map(int, size.split("x"))
    versions = [probe(path) for path in (silent, music)]
    for result, expected_streams in zip(versions, (["video"], ["video", "audio"]), strict=True):
        assert [s["codec_type"] for s in result["streams"]] == expected_streams, result
        video = result["streams"][0]
        assert (video["codec_name"], video["width"], video["height"]) == ("h264", width, height), video
        assert video["r_frame_rate"] == f"{fps}/1" and int(video["nb_read_packets"]) == fps*224, video
        assert abs(float(result["format"]["duration"])-224) < .06, result["format"]
    audio = versions[1]["streams"][1]
    assert audio["codec_name"] == "aac" and 208.9 < float(audio["duration"]) < 209.26, audio
    assert picture_digest(silent) == picture_digest(music), "The video changed when the recording was attached"
    print(f"Verified {width}×{height} at {fps} fps, {fps*224} frames, 224 seconds, identical picture in both copies.")
    print(f"Verified AAC for {float(audio['duration']):.3f} seconds and a silent final hold.")


if __name__ == "__main__":
    first, second, fps_arg, resolution = sys.argv[1:]
    check(Path(first), Path(second), int(fps_arg), resolution)
