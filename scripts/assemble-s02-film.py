#!/usr/bin/env python3
"""Validate the native Song 2 film and mux the complete concert score."""
import json
import subprocess
import sys
from pathlib import Path

FRAMES = 13638
CHUNK = 120
CHECK_SECONDS = (0, 4, 11, 34, 42, 71, 78, 96, 117, 149, 165, 173, 178, 185,
                 192, 198, 203, 209, 216, 226)
NAME = "Song 02 - The Rose - Enhanced Full Concert Film.mp4"


def run(*args):
    subprocess.run(args, check=True)


def probe(path, selector):
    return json.loads(subprocess.check_output(
        ("ffprobe", "-v", "error", "-select_streams", selector, "-show_streams", "-of", "json", str(path))
    ))["streams"][0]


def check_video(path, count):
    stream = probe(path, "v:0")
    fields = ("width", "height", "avg_frame_rate", "nb_frames")
    found = tuple(stream[k] for k in fields)
    if found != (1920, 1080, "60/1", str(count)):
        raise ValueError(f"{path}: expected 1920×1080 at 60 fps with {count} frames, found {found}")


def audio_hash(path):
    return subprocess.check_output(("ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0",
                                    "-c:a", "copy", "-f", "hash", "-hash", "sha256", "-"))


def check_cadence(path):
    pts = subprocess.check_output(("ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "packet=pts", "-of", "csv=p=0", str(path)), text=True)
    clock = probe(path, "v:0")["time_base"]
    numerator, denominator = (int(n) for n in clock.split("/"))
    ticks, residue = divmod(denominator, numerator*60)
    if residue or sorted(int(n) for n in pts.splitlines()) != list(range(0, FRAMES*ticks, ticks)):
        raise ValueError("The assembled picture does not advance at a constant native 60 fps")


def main(work, recording):
    parts = []
    for frame in range(0, FRAMES, CHUNK):
        filename = work / "parts" / f"{frame:05d}.mp4"
        check_video(filename, min(CHUNK, FRAMES-frame))
        parts.append("file 'parts/" + filename.name + "'\n")
    concat = work/"native-ranges.txt"
    concat.write_text("".join(parts))
    movie = work/NAME
    if movie.exists():
        check_video(movie, FRAMES)
        check_cadence(movie)
        if audio_hash(movie) != audio_hash(recording):
            raise ValueError("The output audio packets differ from the concert recording")
        return
    temporary = movie.with_suffix(".partial.mp4")
    original = probe(recording, "a:0")
    assert float(original["duration"]) > 212
    run("ffmpeg", "-v", "error", "-y", "-safe", "0", "-f", "concat", "-i", str(concat),
        "-i", str(recording), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
        "-c:a", "copy", "-movflags", "+faststart", str(temporary))
    check_video(temporary, FRAMES)
    check_cadence(temporary)
    if audio_hash(temporary) != audio_hash(recording):
        raise ValueError("The output audio packets differ from the concert recording")
    run("ffmpeg", "-v", "error", "-xerror", "-i", str(temporary), "-f", "null", "-")
    for sec in CHECK_SECONDS:
        run("ffmpeg", "-v", "error", "-y", "-ss", str(sec), "-i", str(temporary), "-frames:v", "1",
            "-q:v", "2", str(work/"review"/f"at-{sec:03d}s.jpg"))
    temporary.replace(movie)


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
