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
        return
    temporary = movie.with_suffix(".partial.mp4")
    original = probe(recording, "a:0")
    assert float(original["duration"]) > 212
    run("ffmpeg", "-v", "error", "-y", "-safe", "0", "-f", "concat", "-i", str(concat),
        "-i", str(recording), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
        "-c:a", "aac", "-b:a", "320k", "-af", "apad", "-t", f"{FRAMES/60:.5f}", "-movflags",
        "+faststart", str(temporary))
    check_video(temporary, FRAMES)
    score = probe(temporary, "a:0")
    assert abs(float(score["duration"])-FRAMES/60) < .05
    run("ffmpeg", "-v", "error", "-xerror", "-i", str(temporary), "-f", "null", "-")
    for sec in CHECK_SECONDS:
        run("ffmpeg", "-v", "error", "-y", "-ss", str(sec), "-i", str(temporary), "-frames:v", "1",
            "-q:v", "2", str(work/"review"/f"at-{sec:03d}s.jpg"))
    temporary.replace(movie)


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
