from splice import work, base, cut, join, probe, ff
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp

shots = [
    (1712, 2026, "c1"),
    (2761, 3187, "korea"),
    (3187, 3476, "c2"),
    (5328, 5661, "c3"),
    (6207, 6466, "us"),
    (7494, 7750, "c4"),
    (9238, 9507, "c5"),
    (9986, 10376, "uk"),
]
out = base.parent
master = work / "First-Light-Award-Flight-1080p60.mp4"
small = work / "First-Light-Award-Flight.mp4"


def media(lo, hi, tag):
    return (lo, hi, tag)


timeline = []
last = 0
for lo, hi, k in shots:
    if last < lo:
        timeline.append(media(last, lo, None))
    timeline.append(media(lo, hi, k))
    last = hi
timeline.append(media(last, 13620, None))


def prepare():
    parts = []
    edits = []
    clock = 0
    for a, b, k in timeline:
        if k:
            p = work / f"{k}.mp4"
            lead = 0
        else:
            # The preceding intra frame is stored as decoder preroll and hidden by the timeline edit.
            key = a // 120 * 120
            lead = a - key
            p = work / f"negative-{key}-{b}.mp4"
            if not p.exists():
                stage = p.with_suffix(".partial.mp4")
                cut(base, key, b - key, stage)
                stage.rename(p)
        parts.append(p)
        edits.append((b - a, clock + lead))
        clock += b - a + lead
    return parts, edits


def frames(name):
    data = sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-threads",
            "4",
            "-i",
            str(name),
            "-map",
            "0:v",
            "-filter_threads",
            "2",
            "-vf",
            "scale=192:108:flags=neighbor,format=yuv420p",
            "-fps_mode",
            "passthrough",
            "-f",
            "framemd5",
            "-",
        ]
    )
    rows = [l.split(b",") for l in data.splitlines() if not l.startswith(b"#")]
    assert len(rows) == 13620 and all(int(r[2]) == i for i, r in enumerate(rows)), (name, len(rows))
    return [r[-1] for r in rows]


def audio(name):
    return sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(name),
            "-map",
            "0:a",
            "-c",
            "copy",
            "-f",
            "hash",
            "-hash",
            "sha256",
            "-",
        ]
    )


def audit_master():
    from picture_hash import pictures

    ref = pictures(base)
    actual = pictures(master)
    assert len(ref) == len(actual) == 13620
    for a, b, k in timeline:
        if not k:
            assert ref[a:b] == actual[a:b], (
                "protected frames",
                a,
                b,
                next(
                    (i + a for i, (x, y) in enumerate(zip(ref[a:b], actual[a:b])) if x != y), None
                ),
            )
        else:
            assert sum(x != y for x, y in zip(ref[a:b], actual[a:b])) > 0.98 * (b - a)
    assert audio(master) == audio(base)
    print(
        "Exact source timing, audio and",
        sum(b - a for a, b, k in timeline if not k),
        "unchanged H.264 pictures verified.",
        flush=True,
    )


def playback():
    # Conform the edit list to a simple delivery track for players that stream a lower bitrate.
    ff(
        "-hwaccel",
        "videotoolbox",
        "-hwaccel_output_format",
        "videotoolbox_vld",
        "-i",
        master,
        "-map",
        "0:v",
        "-map",
        "0:a",
        "-filter_threads",
        "2",
        "-vf",
        "fps=30,scale_vt=w=1280:h=720",
        "-c:v",
        "h264_videotoolbox",
        "-profile:v",
        "main",
        "-b:v",
        "2400k",
        "-maxrate",
        "3400k",
        "-bufsize",
        "6800k",
        "-g",
        "60",
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        small,
    )
    d = probe(small)
    assert (
        int(d["streams"][0]["nb_frames"]) == 6810
        and abs(float(d["format"]["duration"]) - 227) < 0.001
        and audio(small) == audio(base)
    )
    ff("-xerror", "-hwaccel", "videotoolbox", "-i", small, "-f", "null", "-")
    print("Playback copy decoded from start to finish.", flush=True)


if __name__ == "__main__":
    import sys

    parts, edits = prepare()
    if "--prep" in sys.argv:
        (work / "original-checksums.dat").write_bytes(b"\n".join(frames(base)))
        sys.exit()
    for (a, b, k), p in zip(timeline, parts):
        assert p.exists() and (not k or int(probe(p)["streams"][0]["nb_frames"]) == b - a), p
    join(parts, master, edits, audio=base)
    d = probe(master)
    assert abs(float(d["format"]["duration"]) - 227) < 0.001
    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = [pool.submit(audit_master), pool.submit(playback)]
        for f in tasks:
            f.result()
    for p in (master, small):
        dest = out / p.name
        assert not dest.exists()
        p.rename(dest)
        print(dest, flush=True)
