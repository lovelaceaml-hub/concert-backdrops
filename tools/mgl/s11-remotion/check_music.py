"""Check that the listening master preserves the exact silent picture track."""

import json
from pathlib import Path
import subprocess
import sys


def probe(path):
    return json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                path,
            ]
        )
    )


def picture_hash(path):
    return subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            path,
            "-map",
            "0:v:0",
            "-c",
            "copy",
            "-f",
            "hash",
            "-hash",
            "sha256",
            "-",
        ],
        text=True,
    ).strip()


def main(silent, listening):
    music_end = (
        float(
            json.loads((Path(__file__).parents[1] / "presets/s11.json").read_text())[
                "output"
            ]["seconds"]
        )
        - 15
    )
    original, paired = probe(silent), probe(listening)
    audio = [stream for stream in paired["streams"] if stream["codec_type"] == "audio"]
    if (
        any(stream["codec_type"] == "audio" for stream in original["streams"])
        or len(audio) != 1
    ):
        raise SystemExit(
            "Silent and with-music masters have incorrect audio stream counts"
        )
    expected_hash = picture_hash(silent)
    if picture_hash(listening) != expected_hash:
        raise SystemExit("The with-music version changed the picture packets")
    duration = float(paired["format"]["duration"])
    audio_end = float(audio[0]["start_time"]) + float(audio[0]["duration"])
    if abs(duration - (music_end + 15)) > 0.001 or abs(audio_end - music_end) > 0.025:
        raise SystemExit(
            f"Unexpected picture or audio duration: {duration}, {audio_end}"
        )
    print(
        json.dumps(
            {
                "picture_sha256": expected_hash,
                "picture_seconds": duration,
                "audio_end_seconds": audio_end,
                "silent_tail_seconds": duration - audio_end,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main(*sys.argv[1:])
