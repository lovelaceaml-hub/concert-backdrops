"""Conform the screenshot edit against Through the Awards, using the actual encoded spin and original handles."""

from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "FirstLightAwardFlight"))
import deliver
from splice import join, cut, probe, ff
from picture_hash import pictures

w = Path("/private/tmp/s10-locked")
older = Path("/private/tmp/s10-awardflight")
awards = Path("/private/tmp/s10-starlight")
base = deliver.base
out = base.parent
old = out / "First-Light-Through-the-Awards-1080p60.mp4"
title = "First-Light-Concert-Edit"
# The pictured wing crosses the valley from 2:12.350 to 2:15.300.
target = (7941, 8118)
spin = 5040
symbol_ranges = [
    (4777, 5024),
    (6721, 6980),
    (8900, 9238),
    (10376, 10646),
    (11869, 12143),
    (12143, 13620),
]


def source_edit(mode):
    replacements = [(a, b, w / f"clean-{a}.mp4", 0) for a, b in symbol_ranges]
    replacements.append((4283, 4503, base, 6990))
    cast = Path("/private/tmp/s10-orbit/ensemble2.mp4")
    if mode == "choir":
        replacements.extend([(7941, 8118, base, spin), (5498, 5661, cast, 30)])
    else:
        replacements.extend([(7941, 8025, cast, 48), (8025, 8118, base, spin)])
    return replacements


def timeline(mode):
    overrides = source_edit(mode)
    retained = [
        (a, b, (awards if k in ["korea", "us", "uk"] else older) / (k + ".mp4"), 0)
        for a, b, k in deliver.shots
    ]
    all_starts = sorted({0, 13620, *[n for a, b, _, _ in overrides + retained for n in (a, b)]})
    segments = []
    for a, b in zip(all_starts, all_starts[1:]):
        origin = base
        start = a
        for lo, hi, p, offset in retained + overrides:
            if lo <= a and b <= hi:
                origin = p
                start = offset + a - lo
        segments.append((a, b, origin, start))
    return segments


def pack(item):
    a, b, origin, start = item
    n = b - a
    if start == 0 and origin != base and int(probe(origin)["streams"][0]["nb_frames"]) == n:
        return origin, 0
    key = start // 120 * 120
    preroll = start - key
    p = w / f"{origin.stem}-{key}-{start + n}.mp4"
    if not p.exists():
        tmp = p.with_suffix(".tmp.mp4")
        cut(origin, key, n + preroll, tmp)
        tmp.rename(p)
    return p, preroll


def main(mode):
    sections = timeline(mode)
    with ThreadPoolExecutor(3) as pool:
        handles = list(pool.map(pack, sections))
    parts = []
    edits = []
    pos = 0
    for (a, b, _, _), (p, extra) in zip(sections, handles):
        parts.append(p)
        edits.append((b - a, pos + extra))
        pos += extra + b - a
    master = w / (title + "-1080p60.mp4")
    join(parts, master, edits, base)
    oldpic = pictures(old)
    newpic = pictures(master)
    assert len(oldpic) == len(newpic) == 13620
    changed = {i for i, (o, n) in enumerate(zip(oldpic, newpic)) if o != n}
    allowed = {i for a, b, p, start in source_edit(mode) for i in range(a, b)}
    assert not changed - allowed, (len(changed - allowed), min(changed - allowed, default=None))
    spinbegin = 7941 if mode == "choir" else 8025
    assert newpic[spinbegin:8118] == oldpic[spin : spin + 8118 - spinbegin]
    assert newpic[4283:4503] == oldpic[6990:7210]
    assert deliver.audio(old) == deliver.audio(master)
    assert float(probe(master)["format"]["duration"]) == 227.0
    master.rename(out / master.name)
    print(
        "Master verified:",
        13620 - len(allowed),
        "protected frames;",
        8118 - spinbegin,
        "existing spiral frames;",
        len(changed),
        "changed pictures",
        flush=True,
    )
    # The short review includes both galaxy inserts and the ensemble in performance order.
    clips = []
    music = []
    for i, (left, right) in enumerate([(4254, 4530), (5460, 5682), (7914, 8148)]):
        subparts = []
        subedits = []
        clock = 0
        for a, b, p, start in sections:
            l = max(left, a)
            r = min(right, b)
            if l >= r:
                continue
            part, skip = pack((l, r, p, start + l - a))
            subparts.append(part)
            subedits.append((r - l, clock + skip))
            clock += r - l + skip
        pic = w / f"final-preview-{i}.mp4"
        join(subparts, pic, subedits)
        clips.extend(["-i", pic])
        music.append((left, right))
    graph = []
    for i, (l, r) in enumerate(music):
        graph.extend(
            [
                f"[{i}:v]fps=30,scale=960:540,setpts=PTS-STARTPTS[v{i}]",
                f"[3:a]atrim=start_sample={l * 800}:end_sample={r * 800},asetpts=PTS-STARTPTS[a{i}]",
            ]
        )
    graph.append("[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][a]")
    excerpt = w / (title + "-Preview.mp4")
    ff(
        *clips,
        "-i",
        old,
        "-filter_complex_threads",
        "3",
        "-filter_complex",
        ";".join(graph),
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-c:v",
        "h264_videotoolbox",
        "-b:v",
        "2200k",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        excerpt,
    )
    assert (
        abs(float(probe(excerpt)["format"]["duration"]) - sum(r - l for l, r in music) / 60) < 0.05
    )
    excerpt.rename(out / excerpt.name)
    deliver.master = out / master.name
    deliver.small = w / (title + ".mp4")
    deliver.playback()
    deliver.small.rename(out / deliver.small.name)


if __name__ == "__main__":
    main(sys.argv[1])
