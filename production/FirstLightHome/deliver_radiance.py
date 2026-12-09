"""Build a standard fast-start film with a continuous H.264 track and the concert audio."""

import os

os.environ["FIRST_LIGHT_RADIANCE"] = "1"
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp
import deliver as d
import deliver_procession as existing
from radiant_titles import WORK

base = d.out / "First-Light-Procession-1080p60.mp4"
title = "First-Light-City-of-Light"
items = [
    (0, "holy-bookend"),
    (717, "inward-opening"),
    (1712, "entrance-dissolve"),
    (1740, "ultra/avenue-1712", 28),
    (2947, "score-trails/ensemble-2947"),
    (3187, "inward-statement"),
    (3387, "score-trails/ensemble-3387"),
    (3476, "ultra/honors-07"),
    (3932, "inward-fringe"),
    (4503, "ultra/honors-09"),
    (4747, "ultra/detail-09"),
    (4843, "score-trails/ensemble-4843"),
    (5006, "ultra/honors-11"),
    (5241, "inward-return"),
    (5498, "score-trails/ensemble-5498"),
    (5661, "inward-bank"),
    (5918, "ultra/avenue-5918"),
    (6936, "score-trails/ensemble-6936"),
    (7127, "ultra/honors-17"),
    (7398, "inward-climb"),
    (7941, "inward-turn"),
    (8118, "ultra/avenue-8118"),
    (9090, "holy-arrival"),
    (9494, "ultra/honors-23"),
    (9882, "score-trails/ensemble-9882"),
    (10150, "holy-river"),
    (10394, "ultra/honors-25"),
    (10659, "ultra/detail-25"),
    (10802, "score-trails/ensemble-10802"),
    (10995, "ultra/honors-27"),
    (11268, "ultra/detail-27"),
    (11420, "holy-finale"),
]


def assembly():
    d.w = WORK
    d.xfade(
        "entrance-dissolve", WORK / "inward-opening.mp4", 995, WORK / "ultra/avenue-1712.mp4", 0, 28
    )
    entries = []
    for i, (a, name, *skip) in enumerate(items):
        b = items[i + 1][0] if i + 1 < len(items) else 13620
        dur = b - a
        p = WORK / (name + ".mp4")
        length = d.count(p)
        start = skip[0] if skip else 0
        assert start + dur <= length, (a, p, start, dur, length)
        if dur != length:
            trimmed = WORK / f"conform-{a}.mp4"
            if start:
                d.ff("-ss", start / 60, "-i", p, "-frames:v", dur, *d.delivery.encode, trimmed)
            else:
                d.ff(
                    "-i",
                    p,
                    "-an",
                    "-frames:v",
                    dur,
                    "-c:v",
                    "copy",
                    "-video_track_timescale",
                    15360,
                    trimmed,
                )
            assert d.count(trimmed) == dur
            p = trimmed
        entries.append(f"file '{p}'\nduration {dur / 60:.9f}\n")
    manifest = WORK / "city-conform.txt"
    manifest.write_text("".join(entries))
    output = WORK / (title + "-1080p60.mp4")
    d.ff(
        "-f",
        "concat",
        "-safe",
        0,
        "-i",
        manifest,
        "-i",
        base,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c",
        "copy",
        "-video_track_timescale",
        15360,
        "-movflags",
        "+faststart",
        output,
    )
    tr = d.probe(output)
    assert int(tr["streams"][0]["nb_frames"]) == 13620 and float(tr["format"]["duration"]) == 227.0
    assert d.audio(output) == d.audio(base)
    timestamps = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v",
            "-show_packets",
            "-show_entries",
            "packet=pts",
            "-of",
            "csv=p=0",
            str(output),
        ]
    )
    pts = list(map(int, timestamps.split()))
    assert len(pts) == 13620 and all(value == i * 256 for i, value in enumerate(pts))
    return output


def excerpt(master):
    path = WORK / "climax.mp4"
    d.ff(
        "-ss",
        11420 / 60,
        "-i",
        master,
        "-t",
        22.0,
        "-map",
        "0:v",
        "-map",
        "0:a",
        "-vf",
        "fps=30",
        "-c:v",
        "h264_videotoolbox",
        "-profile:v",
        "high",
        "-b:v",
        "9M",
        "-c:a",
        "aac",
        "-movflags",
        "+faststart",
        path,
    )
    assert d.count(path) == 660
    existing.decode(path)
    path.replace(d.out / (title + "-Finale.mp4"))


if __name__ == "__main__":
    src = assembly()
    existing.work = WORK
    existing.prefix = title
    existing.base = base
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [
            pool.submit(existing.decode, src),
            pool.submit(existing.copy, src),
            pool.submit(excerpt, src),
        ]
        for j in jobs:
            j.result()
    src.replace(d.out / (title + "-1080p60.mp4"))
    print("Verified full master, playback copy and finale.", flush=True)
