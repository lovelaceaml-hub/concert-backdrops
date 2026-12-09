"""Conform the new camera takes to the exact picture edits and original First Light recording."""

import shlex
from pathlib import Path
import deliver as delivery
import spectrum

base = delivery.master
work = delivery.w / "spectrum"
prefix = "First-Light-Spectrum"
master = delivery.out / (prefix + "-1080p60.mp4")
manifest = Path("/private/tmp/s10-awardflight") / (base.stem + ".txt")
hues = {
    "medal-exit": (0.030, -0.018, 0.075),
    "shot-08": (-0.055, 0.045, 0.052),
    "award-14": (0.085, -0.045, 0.018),
    "brazil": (-0.043, 0.067, 0.023),
    "mother": (0.058, -0.035, 0.056),
}


def light_bridges():
    for line in manifest.read_text().splitlines():
        if not line.startswith("file "):
            continue
        src = Path(shlex.split(line)[1])
        if src.stem not in hues:
            continue
        dest = work / src.name
        if dest.exists():
            continue
        r, g, b = hues[src.stem]
        vf = f"colorbalance=rm={r}:gm={g}:bm={b}:pl=1,eq=saturation=1.12,format=yuv420p"
        # Keep titles and award highlights neutral on the existing moving bridges.
        hue_shift = {"award-14": -12, "brazil": 16, "mother": -15}
        if src.stem in hue_shift:
            vf = f"hue=h={hue_shift[src.stem]}:s=1.12"
        tmp = dest.with_suffix(".partial.mp4")
        delivery.ff(
            "-hwaccel",
            "videotoolbox",
            "-i",
            src,
            "-filter_threads",
            2,
            "-vf",
            vf,
            *delivery.delivery.encode,
            tmp,
        )
        assert delivery.count(tmp) == delivery.count(src)
        tmp.replace(dest)


def conform():
    light_bridges()
    delivery.w = work
    delivery.xfade(
        "inward-awards-entry", work / "inward-opening.mp4", 995, work / "honors-01.mp4", 0, 28
    )
    delivery.xfade("inward-arrival-card", work / "inward-home.mp4", 1070, delivery.base, 12490, 75)
    delivery.edit.base = base
    cuts = delivery.edit.stored_edits()
    src = [
        Path(shlex.split(line)[1])
        for line in manifest.read_text().splitlines()
        if line.startswith("file ")
    ]
    assert len(cuts) == len(src)
    media = []
    edits = []
    kept = []
    source_clock = clock = cursor = 0

    def append(path, start, frames):
        nonlocal clock
        length = delivery.count(path)
        assert 0 <= start < length and start + frames <= length, (path, start, frames, length)
        media.append(path)
        edits.append((frames, clock + start))
        clock += length

    for (duration, source), original in zip(cuts, src):
        start = source - source_clock
        artist = work / original.name
        if original.stem.startswith("inward-") or original.stem.startswith("honors-"):
            assert artist.exists(), artist
        path = artist if artist.exists() else original
        if original.stem == "award-12":
            path = work / "inward-bank.mp4"
        if cursor in (4843, 6936):
            path = work / f"stage-{cursor}.mp4"
            start = 0
        if original.stem in ("honors-09", "honors-25", "honors-27"):
            ix = int(original.stem[-2:])
            turn = spectrum.INSERTS[ix] - cursor
            append(path, start, turn)
            append(work / f"detail-{ix:02}.mp4", 0, duration - turn)
        else:
            append(path, start, duration)
        if original == path:
            kept.append((cursor, cursor + duration))
        cursor += duration
        source_clock += delivery.count(original)
    assert cursor == 13620
    tmp = work / master.name
    delivery.old.join(media, tmp, edits, base)
    before, after = delivery.old.pictures(base), delivery.old.pictures(tmp)
    assert len(before) == len(after) == 13620 and all(before[a:b] == after[a:b] for a, b in kept)
    delivery.master = master
    delivery.prefix = prefix
    delivery.base = base
    delivery.verify_audio_and_decode(tmp)
    print(
        "Master verified:",
        cursor,
        "frames and",
        sum(b - a for a, b in kept),
        "matching retained picture packets. Original audio verified.",
        flush=True,
    )
    delivery.publish()


if __name__ == "__main__":
    conform()
