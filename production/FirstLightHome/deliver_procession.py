"""Conform the processional takes to the original score; verify the theatrical and review files."""

import shlex
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import deliver as d
import procession as design

work = design.WORK
base = d.out / "First-Light-Spectrum-1080p60.mp4"
prefix = "First-Light-Procession"
master = d.out / (prefix + "-1080p60.mp4")
# Original sections that are musical performances, in presentation frames.
shows = {2947, 3387, 4843, 5498, 6936, 9882, 10802}
count = lru_cache(None)(d.count)


def assemble():
    d.w = work
    entry = d.xfade(
        "inward-ultra-entry",
        work / "inward-opening.mp4",
        995,
        work / "ultra/avenue-1712.mp4",
        0,
        28,
    )
    closing = d.xfade("inward-arrival-card", work / "inward-home.mp4", 1070, d.base, 12490, 75)
    d.edit.base = base
    cuts = d.edit.stored_edits()
    lines = (Path("/private/tmp/s10-awardflight") / (base.stem + ".txt")).read_text().splitlines()
    paths = [Path(shlex.split(s)[1]) for s in lines if s.startswith("file")]
    lengths = [round(float(s.split()[1]) * 60) for s in lines if s.startswith("duration")]
    assert len(paths) == len(cuts) == len(lengths)
    clock = source_clock = n = 0
    parts = []
    edits = []
    retained = []

    def add(path, start, frames):
        nonlocal clock
        length = count(path)
        assert 0 <= start and start + frames <= length, (path, start, frames, length)
        parts.append(path)
        edits.append((frames, clock + start))
        clock += length

    for original, size, (dur, source) in zip(paths, lengths, cuts):
        a = n
        b = n + dur
        start = source - source_clock
        n = b
        source_clock += size
        route = design.route_at(a)
        if a == 1712:
            add(entry, 0, dur)
            continue
        if route:
            ra, rb, _ = route
            if a == max(ra, 1740):
                add(work / "ultra" / f"avenue-{ra}.mp4", a - ra, rb - a)
            assert b <= rb
            continue
        if a in shows:
            add(work / "chorus" / f"ensemble-{a}.mp4", 0, dur)
        elif original.stem.startswith(("honors-", "detail-")):
            add(work / "ultra" / original.name, start, dur)
        elif a in (717, 11420):
            add(work / original.name, start, dur)
        elif a == 12490:
            add(closing, 0, dur)
        else:
            add(original, start, dur)
            retained.append((a, b))
    assert n == sum(x for x, _ in edits) == 13620
    tmp = work / master.name
    d.old.join(parts, tmp, edits, base)
    before = d.old.pictures(base)
    after = d.old.pictures(tmp)
    assert len(before) == len(after) == 13620 and all(
        before[a:b] == after[a:b] for a, b in retained
    )
    assert d.audio(base) == d.audio(tmp)
    print("Master assembled and verified against score and retained pictures", flush=True)
    return tmp


def decode(p):
    d.ff(
        "-xerror",
        "-hwaccel",
        "videotoolbox",
        "-hwaccel_output_format",
        "videotoolbox_vld",
        "-i",
        p,
        "-f",
        "null",
        "-",
    )


def copy(p, preview=False):
    out = work / ("preview.mp4" if preview else "playback.mp4")
    times = ["-ss", 12.0] if preview else []
    length = ["-t", 37.0] if preview else []
    d.ff(
        *times,
        "-hwaccel",
        "videotoolbox",
        "-hwaccel_output_format",
        "videotoolbox_vld",
        "-i",
        p,
        *length,
        "-map",
        "0:v",
        "-map",
        "0:a",
        "-filter_threads",
        2,
        "-vf",
        ("fps=30" if preview else "fps=30,scale_vt=w=1280:h=720"),
        "-c:v",
        "h264_videotoolbox",
        "-profile:v",
        "main",
        "-b:v",
        "8200k" if preview else "2110k",
        "-g",
        60,
        "-c:a",
        "aac" if preview else "copy",
        "-movflags",
        "+faststart",
        out,
    )
    info = d.probe(out)
    assert int(info["streams"][0]["nb_frames"]) == (1110 if preview else 6810) and float(
        info["format"]["duration"]
    ) == (37.0 if preview else 227.0)
    assert info["streams"][0]["height"] == (1080 if preview else 720)
    if not preview:
        assert d.audio(out) == d.audio(base) and out.stat().st_size < 70000000
    decode(out)
    out.replace(d.out / (prefix + ("-Opening.mp4" if preview else ".mp4")))
    print("Verified", out.name, flush=True)


if __name__ == "__main__":
    tmp = assemble()
    assert float(d.probe(tmp)["format"]["duration"]) == 227.0
    with ThreadPoolExecutor(max_workers=3) as ex:
        checks = [ex.submit(decode, tmp), ex.submit(copy, tmp)]
        opening = d.out / (prefix + "-Opening.mp4")
        if opening.exists():
            info = d.probe(opening)
            track = info["streams"][0]
            assert (track["width"], track["height"], int(track["nb_frames"])) == (1920, 1080, 1110)
            assert float(info["format"]["duration"]) == 37.0
        else:
            checks.append(ex.submit(copy, tmp, True))
        for job in checks:
            job.result()
    tmp.replace(master)
    print("Delivered all three files.", flush=True)
