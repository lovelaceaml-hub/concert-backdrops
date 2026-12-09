"""Assemble the Procession branch pictures, corrected performance/award takes, and moving entrances."""

import argparse
import hashlib
import os
import shutil
import subprocess as sp
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "FirstLightAwardFlight"))
sys.path.append(str(here.parent))
from release_publish import destination_key, publish
from splice import ff, probe
from picture_hash import pictures, require

work = (
    Path(os.environ.get("FIRST_LIGHT_WORK", "/private/tmp/firstlight-return"))
    .expanduser()
    .resolve()
)
output = (
    Path(os.environ.get("FIRST_LIGHT_OUTPUTS", here.parents[1] / "outputs")).expanduser().resolve()
)
title = "First-Light-Spiral-Homecoming"
original = output / "First-Light-Procession-1080p60.mp4"
revised = output / "First-Light-City-of-Light-1080p60.mp4"
# Approved delivery, recorded in outputs/First-Light-Spiral-Homecoming-Delivery.json.
# A rebuild must reproduce the master byte for byte before anything is published.
APPROVED_MASTER_SHA256 = "34413d70b2435738035a1c33fcb96a2f40c1a3253923b57f6fbd587bd4a9fdce"
PUBLISHED_COPY_SHA256 = "ccebc3200d90bcbef2434ee0cf377f600cc809e4648b16262982858f7c4b02fb"
RATE = 60
FRAMES = 227 * RATE
# For the original master, source is the storage frame before its edit list.
# The original's edit list maps that storage frame to presentation frame `start`,
# so its presented pictures line up with this timeline index for index.
# The last card starts partway into a GOP. Re-encode only its first 58
# frames, then resume copying the original compressed pictures at the IDR.
timeline = [
    (0, 717, original, 0),
    (717, 1712, work / "opening.mp4", 0),
    (1712, 1740, work / "award-entry.mp4", 0),
    (1740, 9090, revised, 1740),
    (9090, 9494, work / "arrival.mp4", 0),
    (9494, 10150, revised, 9494),
    (10150, 10394, work / "river.mp4", 0),
    (10394, 11420, revised, 10394),
    (11420, 12490, original, 11910),
    (12490, 12565, original, 13055),
    (12565, 12623, original, 13192),
    (12623, 13620, original, 13250),
]
REENCODED = 12565


def frames(path):
    return int(probe(path)["streams"][0]["nb_frames"])


def validate_timeline(entries=timeline, total=FRAMES):
    position = 0
    for start, end, _, first in entries:
        require(start == position, f"Timeline gap or overlap at frame {start}")
        require(end > start and first >= 0, f"Invalid timeline entry at frame {start}")
        position = end
    require(position == total, f"Timeline ends at {position}, expected {total}")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(16 << 20):
            h.update(chunk)
    return h.hexdigest()


def scratch_dir():
    """Private scratch for one run, so concurrent or stale runs never share cuts."""
    work.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="homecoming-", dir=work))


def concat_line(path, count):
    quoted = str(path).replace("'", "'\\''")
    return f"file '{quoted}'\nduration {count / RATE:.9f}\n"


def segment(entry, scratch):
    start, end, src, first = entry
    if src.parent == work and frames(src) == end - start:
        return src
    dest = scratch / f"cut-{start}.mp4"
    mode = ["-ignore_editlist", "1"] if src == original else []
    encode = ["-c:v", "copy"]
    if start == REENCODED:
        encode = [
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "10",
            "-bf",
            "0",
            "-threads",
            "3",
            "-profile:v",
            "high",
            "-pix_fmt",
            "yuv420p",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
        ]
    ff(
        *mode,
        "-ss",
        f"{first / 60:.9f}",
        "-i",
        src,
        "-map",
        "0:v:0",
        "-frames:v",
        end - start,
        *encode,
        "-video_track_timescale",
        "15360",
        dest,
    )
    return dest


def audio_hash(path):
    return sp.check_output(
        ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-c", "copy", "-f", "hash", "-"]
    )


def decode(path):
    ff("-xerror", "-hwaccel", "videotoolbox", "-i", path, "-f", "null", "-")


def bridge_into_awards(dest=None):
    # Rejoin the existing moving award shot over its original 28-frame musical pickup.
    ff(
        "-ss",
        f"{995 / 60:.9f}",
        "-i",
        work / "opening.mp4",
        "-ss",
        f"{1712 / 60:.9f}",
        "-i",
        revised,
        "-filter_complex",
        "[0:v]setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];"
        "[a][b]blend=all_expr=A*(1-min(1\\,T*60/27))+B*min(1\\,T*60/27)",
        "-an",
        "-frames:v",
        28,
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "12",
        "-bf",
        "0",
        "-threads",
        "3",
        "-profile:v",
        "high",
        "-video_track_timescale",
        "15360",
        dest or work / "award-entry.mp4",
    )


def ensure_bridge(scratch):
    bridge = work / "award-entry.mp4"
    if bridge.exists() and frames(bridge) == 28:
        return
    staged = scratch / bridge.name
    bridge_into_awards(staged)
    require(frames(staged) == 28, "Award bridge is not 28 frames")
    os.replace(staged, bridge)


def verify_pictures(master, parts):
    result = pictures(master)
    require(len(result) == FRAMES, f"Master has {len(result)} pictures, expected {FRAMES}")
    # Every timeline frame, including the re-encoded card and the new takes,
    # must be exactly the picture conformed into that position.
    require(len(parts) == len(timeline), "Conformed parts do not match the timeline")
    for (a, b, _, _), part in zip(timeline, parts):
        require(
            pictures(part, allow_offset=True) == result[a:b], f"Conformed picture mismatch at {a}"
        )
    # Copied frames must also be the source's own presented pictures. For the
    # original this proves each storage offset in `first` matches its edit list.
    for src in (original, revised):
        ref = pictures(src)
        require(len(ref) == FRAMES, f"{src.name} has {len(ref)} pictures, expected {FRAMES}")
        for a, b, path, _ in timeline:
            if path == src and a != REENCODED:
                require(ref[a:b] == result[a:b], f"Frame mismatch at {a}")


def assemble_master(scratch):
    ensure_bridge(scratch)
    with ThreadPoolExecutor(3) as pool:
        parts = list(pool.map(partial(segment, scratch=scratch), timeline))
    manifest = []
    for (a, b, _, _), path in zip(timeline, parts):
        require(frames(path) == b - a, f"{path} is not {b - a} frames")
        manifest.append(concat_line(path, b - a))
    sequence = scratch / "conform.txt"
    sequence.write_text("".join(manifest))
    master = scratch / (title + "-1080p60.mp4")
    ff(
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        sequence,
        "-i",
        original,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c",
        "copy",
        "-video_track_timescale",
        "15360",
        "-movflags",
        "+faststart",
        master,
    )
    require(float(probe(master)["format"]["duration"]) == 227, "Master is not 227 seconds")
    verify_pictures(master, parts)
    score = audio_hash(original)
    require(score == audio_hash(master), "Master music differs from the Procession score")
    print("Conform, original pictures, and music verified.", flush=True)
    return master, score


def viewing_copy(master, score, scratch):
    small = scratch / (title + ".mp4")
    with ThreadPoolExecutor(2) as pool:
        check = pool.submit(decode, master)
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
            "-vf",
            "fps=30,scale_vt=w=1280:h=720",
            "-c:v",
            "h264_videotoolbox",
            "-profile:v",
            "main",
            "-b:v",
            "2110k",
            "-g",
            "60",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            small,
        )
        check.result()
    require(frames(small) == 6810, "Viewing copy is not 6810 frames")
    require(audio_hash(small) == score, "Viewing copy music differs from the score")
    decode(small)
    return small


def install(entries, destination, *, restore=True):
    """Stage both movies on the destination volume, then publish the verified pair."""
    protected = {destination_key(original), destination_key(revised)}
    with tempfile.TemporaryDirectory(prefix=".homecoming-", dir=destination) as folder:
        replacements = []
        for built, digest, name, approved in entries:
            dest = destination / name
            require(destination_key(dest) not in protected, f"Refusing to overwrite source {dest}")
            if restore and dest.is_file() and sha256(dest) == approved:
                continue
            copy = Path(folder) / name
            shutil.copy2(built, copy)
            require(sha256(copy) == digest, f"Staged copy of {name} is corrupt")
            replacements.append((copy, dest))
        publish(replacements)
    return bool(replacements)


def main(edit_output=None):
    destination = output if edit_output is None else Path(edit_output).expanduser().resolve()
    if edit_output is not None:
        require(
            destination_key(destination) != destination_key(output),
            "Choose a separate directory for a new edit",
        )
        destination.mkdir(parents=True, exist_ok=True)
        require(
            not output.exists() or not destination.samefile(output),
            "Choose a separate directory for a new edit",
        )
    validate_timeline()
    scratch = scratch_dir()
    try:
        master, score = assemble_master(scratch)
        digest = sha256(master)
        if edit_output is None:
            require(
                digest == APPROVED_MASTER_SHA256,
                f"Restored master differs from the approved SHA-256: {digest}",
            )
        small = viewing_copy(master, score, scratch)
        small_sha = sha256(small)
        install(
            [
                (master, digest, master.name, digest),
                (small, small_sha, small.name, PUBLISHED_COPY_SHA256),
            ],
            destination,
            restore=edit_output is None,
        )
    except BaseException:
        print(f"Scratch kept for inspection: {scratch}", file=sys.stderr, flush=True)
        raise
    shutil.rmtree(scratch)
    print("Full master and playback copy decoded and delivered.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--edit-output", type=Path, help="write a newly edited film to a separate directory"
    )
    main(parser.parse_args().edit_output)
