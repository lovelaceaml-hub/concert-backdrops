import sys
from score import cuts, here, ranges, work
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(here.parent / "FirstLightLocked"))
import conform
from splice import join, probe, ff
from picture_hash import pictures

out = conform.out
baseline = out / "First-Light-Concert-Edit-1080p60.mp4"
prefix = "First-Light-A-World-of-Awards"


def assemble():
    base = conform.timeline("choir")
    segments = []

    def original(a, b):
        for l, r, p, s in base:
            start = max(a, l)
            stop = min(b, r)
            if start < stop:
                segments.append((start, stop, p, s + start - l, False))

    pos = 0
    for i, (a, b, k, group) in enumerate(cuts):
        if pos < a:
            original(pos, a)
        segments.append((a, b, work / f"shot-{i:02}.mp4", 0, True))
        pos = b
    original(pos, 13620)

    def handle(row):
        a, b, p, s, new = row
        if new:
            assert int(probe(p)["streams"][0]["nb_frames"]) == b - a, p
            return p, 0
        return conform.pack((a, b, p, s))

    with ThreadPoolExecutor(3) as pool:
        packs = list(pool.map(handle, segments))
    clock = 0
    parts = []
    edits = []
    for (a, b, *_), (p, skip) in zip(segments, packs):
        parts.append(p)
        edits.append((b - a, clock + skip))
        clock += b - a + skip
    master = work / (prefix + "-1080p60.mp4")
    join(parts, master, edits, conform.base)
    ref = pictures(baseline)
    rend = pictures(master)
    assert len(ref) == len(rend) == 13620
    modified = {n for a, b in ranges for n in range(a, b)}
    assert all(v == ref[n] for n, v in enumerate(rend) if n not in modified)
    assert conform.deliver.audio(master) == conform.deliver.audio(baseline)
    assert float(probe(master)["format"]["duration"]) == 227.0
    master.replace(out / master.name)
    print(
        "Verified award runtime",
        len(modified) / 60,
        "seconds; protected frames",
        13620 - len(modified),
        "and original audio.",
        flush=True,
    )


def excerpt():
    # Give the viewer three complete musical gestures including the pullback at the crest.
    snippets = [(5, 0.15, 3.8), (19, 0.55, 4.8), (24, 0.5, 3.5), (28, 0.1, 7.55)]
    inputs = []
    filters = []
    length = 0
    for j, (i, off, d) in enumerate(snippets):
        a, b, _, _ = cuts[i]
        inputs += ["-ss", off, "-t", d, "-i", work / f"shot-{i:02}.mp4"]
        filters += [
            f"[{j}:v]fps=30,scale=960:540,setpts=PTS-STARTPTS[v{j}]",
            f"[4:a]atrim=start={a / 60 + off}:duration={d},asetpts=PTS-STARTPTS,afade=t=in:d=0.025,afade=t=out:st={d - 0.025}:d=.025[a{j}]".replace(
                "d=.025", "d=0.025"
            ),
        ]
        length += d
    filters += ["".join(f"[v{j}][a{j}]" for j in range(4)) + "concat=n=4:v=1:a=1[v][a]"]
    temp = work / (prefix + "-Preview.mp4")
    ff(
        *inputs,
        "-i",
        baseline,
        "-filter_complex_threads",
        "3",
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-c:v",
        "h264_videotoolbox",
        "-b:v",
        "2500k",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        temp,
    )
    assert abs(float(probe(temp)["format"]["duration"]) - length) < 0.09
    temp.replace(out / temp.name)


if __name__ == "__main__":
    assemble()
    excerpt()
    conform.deliver.master = out / (prefix + "-1080p60.mp4")
    conform.deliver.small = work / (prefix + ".mp4")
    conform.deliver.playback()
    conform.deliver.small.replace(out / conform.deliver.small.name)
