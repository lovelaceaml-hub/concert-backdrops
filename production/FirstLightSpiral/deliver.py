"""Conform the new flight, three architecture-free ensemble shots and the untouched source packets."""

from pathlib import Path
import sys, subprocess as sp, json

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "FirstLightConstellations"))
import finish as edit
from splice import ff, probe, join
from picture_hash import pictures
from compact import verify_and_publish
import compact as small

w = Path("/private/tmp/s10-inside")
out = edit.out
prefix = "First-Light-Inside-the-Spiral"
source = out / "First-Light-1080p60.mp4"
base = out / "First-Light-Overture-1080p60.mp4"
edit.work = w
edit.flat = w / "reference.mp4"
edit.base = base
shots = edit.shots = json.loads((here.parent / "FirstLightOverture/timeline.json").read_text())
master = out / (prefix + "-1080p60.mp4")


def entry():
    params = json.loads((w / "entrance.json").read_text())
    dest = w / "spiral-entrance.mp4"
    # Both plates initially share the same physical star coordinates, lens and viewing direction.
    # Blend between them as the incoming camera leaves the source orbit.
    reel = w / "entry-final.mp4"
    if not reel.exists():
        reel = w / "shot-00.mp4"
    if dest.exists() and dest.stat().st_size > 0 and dest.stat().st_mtime >= reel.stat().st_mtime:
        try:
            if int(probe(dest)["streams"][0]["nb_frames"]) == 256:
                return
        except (sp.CalledProcessError, KeyError):
            pass
    graph = "[0:v]trim=end_frame=80,settb=1/60,setpts=PTS-STARTPTS[orig];[1:v]trim=start_frame=42,settb=1/60,setpts=PTS-STARTPTS[new];[orig][new]xfade=transition=fade:duration=0.633333333:offset=0.7,format=yuv420p[v]"
    temp = w / "match-dissolve.mp4"
    ff(
        "-ss",
        params["source"],
        "-t",
        "1.35",
        "-i",
        source,
        "-i",
        reel,
        "-filter_complex_threads",
        "2",
        "-filter_complex",
        graph,
        "-map",
        "[v]",
        "-an",
        "-frames:v",
        "256",
        "-c:v",
        "h264_videotoolbox",
        "-profile:v",
        "high",
        "-g",
        120,
        "-bf",
        0,
        "-b:v",
        "28M",
        "-video_track_timescale",
        15360,
        temp,
    )
    assert int(probe(temp)["streams"][0]["nb_frames"]) == 256
    temp.replace(dest)


def rows():
    work = []
    for a, b, p, skip in edit.prepare():
        if a == 717:
            p = w / "spiral-entrance.mp4"
        elif a in (3187, 5498, 7494):
            p = w / f"ensemble-{a}.mp4"
            skip = 0
        elif p.stem in ("shot-17", "shot-19", "shot-21"):
            p = w / p.name.replace("shot-", "retimed-")
        work.append((a, b, p, skip))
    return work


def assemble():
    clock = 0
    edits = []
    parts = []
    kept = []
    for a, b, p, skip in rows():
        assert int(probe(p)["streams"][0]["nb_frames"]) == b - a + skip, p
        edits.append((b - a, clock + skip))
        parts.append(p)
        clock += b - a + skip
        if p.name.startswith("keep-"):
            kept.append((a, b))
    dest = w / master.name
    join(parts, dest, edits, base)
    before, after = pictures(base), pictures(dest)
    assert len(before) == len(after) == 13620
    assert all(before[a:b] == after[a:b] for a, b in kept)
    assert sum(b - a for a, b in kept) == 3618
    assert edit.deliver.audio(dest) == edit.deliver.audio(base)
    assert float(probe(dest)["format"]["duration"]) == 227.0
    dest.replace(master)
    print("Verified 3618 protected frames and original soundtrack", flush=True)


def compact():
    small.prefix = prefix
    small.base = base
    small.out = out
    p = w / "playback.mp4"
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
        "2050k",
        "-maxrate",
        "3200k",
        "-bufsize",
        "6400k",
        "-g",
        60,
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        p,
    )
    verify_and_publish(p)


def preview():
    p = w / (prefix + "-Preview.mp4")
    start = 717 / 60
    dur = (1712 - 717) / 60
    manifest = w / "preview.ffconcat"
    pieces = [w / "spiral-entrance.mp4", w / "shot-01.mp4", w / "shot-02.mp4"]
    manifest.write_text("".join(f"file '{part}'\n" for part in pieces))
    ff(
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        manifest,
        "-ss",
        start,
        "-i",
        base,
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-t",
        dur,
        "-vf",
        "fps=30,scale=960:540",
        "-c:v",
        "h264_videotoolbox",
        "-b:v",
        "3600k",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        p,
    )
    ff("-xerror", "-i", p, "-f", "null", "-")
    p.replace(out / p.name)


if __name__ == "__main__":
    if "--prep" in sys.argv:
        rows()
    elif "--entry" in sys.argv:
        entry()
    elif "--preview" in sys.argv:
        entry()
        preview()
    else:
        entry()
        assemble()
        preview()
        compact()
