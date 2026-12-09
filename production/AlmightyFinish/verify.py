"""Mux the recorded performance unchanged and verify the concert presentation clock.

Usage: verify.py source graded destination rate. Importing this module does nothing.
"""

from pathlib import Path
from fractions import Fraction
import json, subprocess as sp, sys


class DeliveryError(RuntimeError):
    """The muxed film failed verification and was not published."""


def require(condition, message):
    # Explicit raise: `python -O` strips assert statements.
    if not condition:
        raise DeliveryError(message)


def ff(*args):
    return sp.check_output(["ffmpeg", "-nostdin", "-v", "error", *map(str, args)])


def probe(*args):
    return json.loads(sp.check_output(["ffprobe", "-v", "error", *map(str, args), "-of", "json"]))


def audio_hash(path):
    return ff("-i", path, "-map", "0:a:0", "-c", "copy", "-f", "hash", "-hash", "sha256", "-")


def check(temp, source, rate):
    streams = probe("-show_streams", "-show_format", temp)
    vid = next(x for x in streams["streams"] if x["codec_type"] == "video")
    require(
        int(vid["nb_frames"]) == 275 * rate and Fraction(vid["avg_frame_rate"]) == rate,
        f"Unexpected frame count or rate: {vid['nb_frames']} at {vid['avg_frame_rate']}",
    )
    require(
        abs(float(vid["duration"]) - 275) < 0.001
        and abs(float(streams["format"]["duration"]) - 275) < 0.001,
        "The film is not 275 seconds long",
    )
    require(
        (vid["width"], vid["height"]) == ((1920, 1080) if rate == 60 else (1280, 720)),
        f"Unexpected size {vid['width']}x{vid['height']}",
    )
    packets = probe("-select_streams", "v:0", "-show_packets", "-show_entries", "packet=pts", temp)[
        "packets"
    ]
    require(
        all(int(p["pts"]) == i * (60000 // rate) for i, p in enumerate(packets))
        and len(packets) == rate * 275,
        "Picture timestamps are not on the concert clock",
    )
    require(audio_hash(temp) == audio_hash(source), "The original soundtrack changed")
    return vid


def main(source, graded, destination, rate):
    require(not destination.exists(), f"{destination} already exists")
    temp = destination.with_suffix(".checking.mp4")
    try:
        ff(
            "-y",
            "-i",
            graded,
            "-i",
            source,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c",
            "copy",
            "-video_track_timescale",
            60000,
            "-movflags",
            "+faststart",
            temp,
        )
        vid = check(temp, source, rate)
        temp.rename(destination)
    finally:
        temp.unlink(missing_ok=True)
    print(
        destination,
        vid["nb_frames"],
        rate,
        "fps, all timestamps and AAC packets verified.",
        flush=True,
    )


if __name__ == "__main__":
    source, graded, destination = map(Path, sys.argv[1:4])
    main(source, graded, destination, int(sys.argv[4]))
