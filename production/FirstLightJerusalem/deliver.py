"""Conform First Light to the original recording and certify every retained picture."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import ENGINE

import importlib.util
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "prior_spiral", here.parent / "FirstLightSpiral/deliver.py"
)
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
ff, probe = old.ff, old.probe
prefix = "First-Light-New-Jerusalem"
w = Path("/private/tmp/s10-glory")
base = old.master
out = old.out
master = out / (prefix + "-1080p60.mp4")
types = ENGINE / "tools/mgl/type"
encode = [
    "-an",
    "-c:v",
    "h264_videotoolbox",
    "-profile:v",
    "high",
    "-g",
    "120",
    "-bf",
    "0",
    "-b:v",
    "27M",
    "-video_track_timescale",
    "15360",
]


def count(p):
    return int(probe(p)["streams"][0]["nb_frames"])


def caption_image(name, heading, sentence, top=False):
    y = 94 if top else 817
    x = 98 if top else 146
    mask = Image.new("L", (1920, 1080))
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle(
        (
            x - 75,
            y - 40,
            x + (410 if top else min(1320, 44 + len(sentence) * 18)),
            y + (154 if top else 132),
        ),
        48,
        fill=114,
    )
    panel = Image.new("RGBA", mask.size, (12, 12, 28))
    panel.putalpha(mask.filter(ImageFilter.GaussianBlur(46)))
    draw = ImageDraw.Draw(panel)
    small = ImageFont.truetype(str(types / "jost-latin-500-normal.ttf"), 24)
    roman = ImageFont.truetype(
        str(types / "cormorant-garamond-latin-600-normal.ttf"), 39 if top else 48
    )
    at = x
    for ch in heading:
        draw.text(
            (at, y),
            ch,
            font=small,
            fill=(250, 219, 163, 255),
            stroke_width=1,
            stroke_fill=(34, 29, 38, 185),
        )
        at += small.getlength(ch) + 2.8
    draw.text(
        (x, y + 35),
        sentence,
        font=roman,
        fill=(255, 251, 243, 255),
        stroke_width=1,
        stroke_fill=(31, 24, 32, 215),
    )
    path = w / (name + ".png")
    panel.save(path)
    return path


def conform(name, src, n, words=None):
    dest = w / (name + ".mp4")
    if dest.exists() and count(dest) == n:
        return dest
    frames = count(src)
    args = ["-i", src]
    graph = f"[0:v]settb=1/60000,setpts=(PTS-STARTPTS)*{n}/{frames},fps=60,tpad=stop_mode=clone:stop_duration=0.08,trim=end_frame={n}"
    if words:
        words_path = caption_image(name, *words)
        args += ["-loop", "1", "-framerate", "60", "-i", words_path]
        graph += f"[plate];[1:v]format=rgba,fade=in:st=0.12:d=0.35:alpha=1,fade=out:st={n / 60 - 0.55}:d=0.4:alpha=1[ink];[plate][ink]overlay=0:0:format=yuv420"
    graph += ",format=yuv420p[v]"
    ff(
        *args,
        "-filter_complex_threads",
        "2",
        "-filter_complex",
        graph,
        "-map",
        "[v]",
        "-frames:v",
        n,
        *encode,
        dest,
    )
    assert count(dest) == n
    return dest


def early():
    conform("spiral", old.w / "spiral-entrance.mp4", 279)
    conform(
        "clear-citation",
        w / "clear-01.mp4",
        275,
        ("BUSAN   /   2002", "Welcoming athletes\nto the FESPIC Games.", True),
    )
    conform("clear-medal", w / "clear-03.mp4", 250)
    conform(
        "brazil",
        old.w / "shot-20.mp4",
        280,
        ("BRAZIL", "Volunteers support schools and protect the environment."),
    )
    conform(
        "mother",
        old.w / "shot-24.mp4",
        244,
        ("WORLD MISSION SOCIETY CHURCH OF GOD", "We give glory to Heavenly Mother."),
    )


def galaxy_entry():
    dest = w / "busan-to-spiral.mp4"
    if dest.exists() and count(dest) == 995:
        return
    graph = (
        "[0:v]settb=1/60000,setpts=(PTS-STARTPTS)*740/716,fps=60,settb=1/60[a];"
        "[1:v]settb=1/60000,setpts=(PTS-STARTPTS)*297/279,fps=60,tpad=stop_mode=clone:stop_duration=0.12,settb=1/60[b];"
        "[a][b]xfade=transition=fade:duration=0.70:offset=11.633333333,format=yuv420p[v]"
    )
    ff(
        "-i",
        w / "scene-717.mp4",
        "-i",
        w / "spiral.mp4",
        "-filter_complex_threads",
        "2",
        "-filter_complex",
        graph,
        "-map",
        "[v]",
        "-frames:v",
        995,
        *encode,
        dest,
    )
    assert count(dest) == 995


def finale():
    scene = w / "starlight-finish.mp4"
    approach = w / "final-approach.mp4"
    if not approach.exists():
        ff(
            "-i",
            scene,
            "-map",
            "0:v",
            "-frames:v",
            1015,
            "-c:v",
            "copy",
            "-video_track_timescale",
            15360,
            approach,
        )
    assert count(approach) == 1015
    closing = w / "glory-to-card.mp4"
    if closing.exists() and count(closing) == 90:
        return
    partial = w / f"closing-{os.getpid()}.partial.mp4"
    graph = "[0:v]fps=60,settb=1/60,setpts=PTS-STARTPTS[a];[1:v]fps=60,settb=1/60,setpts=PTS-STARTPTS[b];[a][b]xfade=transition=fade:duration=1.5:offset=0,format=yuv420p[v]"
    ff(
        "-ss",
        1015 / 60,
        "-i",
        scene,
        "-ss",
        "207.25",
        "-i",
        base,
        "-filter_complex_threads",
        "2",
        "-filter_complex",
        graph,
        "-map",
        "[v]",
        "-frames:v",
        90,
        *encode,
        partial,
    )
    assert count(partial) == 90
    partial.replace(closing)


def assemble():
    existing = old.rows()
    replacements = {
        717: (1712, "busan-to-spiral"),
        1712: (2026, "scene-1712"),
        2026: (2301, "clear-citation"),
        2301: (2551, "clear-medal"),
        3187: (3476, "scene-3187"),
        3932: (4283, "starlight-3932"),
        5328: (5498, "scene-5328"),
        5498: (5661, "scene-5498"),
        7494: (7750, "scene-7494"),
        7750: (7941, "starlight-7750"),
        8538: (8818, "brazil"),
        9238: (9507, "scene-9238"),
        9507: (9762, "starlight-9507"),
        10150: (10394, "mother"),
        10802: (10995, "starlight-10802"),
        11420: (12435, "final-approach"),
        12435: (12525, "glory-to-card"),
    }
    for index, shot in enumerate(old.shots):
        if index < 5 or shot["focus"] in ("gallery", "finale"):
            continue
        a, b = shot["first_frame"], shot["end_frame"]
        assert a not in replacements
        replacements[a] = (b, f"clear-{index:02}")
    clock = 0
    parts = []
    edits = []
    kept = []
    cursor = 0
    while cursor < 13620:
        if cursor in replacements:
            end, name = replacements[cursor]
            p = w / (name + ".mp4")
            skip = 0
            assert count(p) == end - cursor
        else:
            a, b, p, skip = next(row for row in existing if row[0] <= cursor < row[1])
            skip += cursor - a
            end = min([b] + [k for k in replacements if cursor < k < b])
            kept.append((cursor, end))
        parts.append(p)
        edits.append((end - cursor, clock + skip))
        clock += count(p)
        cursor = end
    dest = w / master.name
    old.join(parts, dest, edits, base)
    previous, current = old.pictures(base), old.pictures(dest)
    assert len(previous) == len(current) == 13620
    for a, b in kept:
        assert current[a:b] == previous[a:b], (a, b)
    assert old.edit.deliver.audio(dest) == old.edit.deliver.audio(base)
    assert float(probe(dest)["format"]["duration"]) == 227.0
    ff("-xerror", "-hwaccel", "videotoolbox", "-i", dest, "-f", "null", "-")
    dest.replace(master)
    print(
        "Verified original audio and",
        sum(b - a for a, b in kept),
        "identical original pictures.",
        flush=True,
    )


def publish():
    sample = w / (prefix + "-Preview.mp4")
    ff(
        "-ss",
        10995 / 60,
        "-i",
        master,
        "-t",
        "25.5",
        "-map",
        "0:v",
        "-map",
        "0:a",
        "-vf",
        "fps=30,scale=960:540",
        "-c:v",
        "h264_videotoolbox",
        "-b:v",
        "3300k",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        sample,
    )
    ff("-xerror", "-i", sample, "-f", "null", "-")
    assert count(sample) == 765
    sample.replace(out / sample.name)
    playback = w / "playback.mp4"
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
        2,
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
        playback,
    )
    old.small.prefix = prefix
    old.small.base = base
    old.small.out = out
    old.small.verify_and_publish(playback)


if __name__ == "__main__":
    if "--prep" in sys.argv:
        early()
    elif "--publish" in sys.argv:
        publish()
    else:
        early()
        galaxy_entry()
        finale()
        assemble()
        publish()
