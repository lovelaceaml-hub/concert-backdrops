"""Assemble the numbered camera renders and check the entire movie and soundtrack."""

import os
from pathlib import Path
import json, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import require_success

work = Path("/private/tmp/s10-starlight/render")
out = Path(sys.argv[1]).resolve()
staged = work / "finished.mp4"
expected = 13620


def run(*a):
    subprocess.run(a, check=True)


def probe(f):
    return json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(f)]
        )
    )


parts = [work / f"p{i:02}.mp4" for i in range(23)]
# The final two crescendo reels use the high overhead galaxy reveal.
from time import sleep, monotonic

deadline = monotonic() + 120.0
for i in (19, 20):
    reel = work.parent / "crescendo" / f"p{i:02}.mp4"
    while not reel.is_file() and monotonic() < deadline:
        sleep(0.5)
    parts[i] = reel
for n, p in enumerate(parts):
    s = probe(p)["streams"][0]
    assert (s["width"], s["height"], s["avg_frame_rate"], int(s["nb_frames"])) == (
        1920,
        1080,
        "60/1",
        min(600, 13620 - n * 600),
    ), (n, s)
manifest = work / "edits.txt"
manifest.write_text("".join(f"file '{p}'\n" for p in parts))
score = os.environ.get("CONCERT_SONG10_SCORE", "/private/tmp/song10-concert-review/score.m4a")
run(
    "ffmpeg",
    "-nostdin",
    "-loglevel",
    "error",
    "-y",
    "-f",
    "concat",
    "-safe",
    "0",
    "-i",
    str(manifest),
    "-i",
    score,
    "-map",
    "0:v",
    "-map",
    "1:a",
    "-c:v",
    "copy",
    "-af",
    "apad=whole_dur=227",
    "-c:a",
    "aac",
    "-b:a",
    "192k",
    "-t",
    "227",
    "-metadata",
    "title=Our Mother Saves the World | Star Symphony",
    "-movflags",
    "+faststart",
    str(staged),
)
info = probe(staged)
v, a = info["streams"]
assert (
    int(v["nb_frames"]) == expected
    and v["avg_frame_rate"] == "60/1"
    and abs(float(a["duration"]) - 227) < 0.001
)


def waveform(f):
    return np.frombuffer(
        subprocess.check_output(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-i",
                str(f),
                "-map",
                "0:a",
                "-ac",
                "1",
                "-ar",
                "48000",
                "-f",
                "f32le",
                "-",
            ]
        ),
        "f4",
    )


original, decoded = waveform(score), waveform(staged)
correlation = float(np.corrcoef(original, decoded[: len(original)])[0, 1])
silence = float(np.abs(decoded[len(original) + 4800 :]).max())
assert correlation > 0.998 and silence < 0.0001, (correlation, silence)
# Decode every frame. Check visual continuity within each second and inspect selected shots at delivery size.
raw = subprocess.Popen(
    [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-i",
        str(staged),
        "-an",
        "-vf",
        "scale=144:81",
        "-pix_fmt",
        "gray",
        "-f",
        "rawvideo",
        "-",
    ],
    stdout=subprocess.PIPE,
)
images = []
levels = []
changes = []
cnt = 0
while True:
    block = raw.stdout.read(144 * 81)
    if not block:
        break
    assert len(block) == 144 * 81
    frame = np.frombuffer(block, "uint8").astype("int16")
    if cnt % 60 == 0:
        if images:
            changes.append(float(abs(frame - images[-1]).mean()))
        images = [frame]
        levels.append(float(frame.mean()))
    cnt += 1
require_success(raw.wait(), "Master picture decode")
assert cnt == expected and min(levels) > 3, (cnt, min(levels))
times = [
    0.5,
    3.4,
    9,
    14.8,
    23,
    28,
    42,
    57,
    66,
    78,
    88,
    112,
    127,
    135,
    152,
    169,
    183,
    189,
    196,
    205,
    210,
    222,
]
sheet = Image.new("RGB", (360 * 4, 223 * ((len(times) + 3) // 4)))
d = ImageDraw.Draw(sheet)
for i, t in enumerate(times):
    pic = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            str(t),
            "-i",
            str(staged),
            "-frames:v",
            "1",
            "-vf",
            "scale=360:203",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    xy = (i % 4 * 360, i // 4 * 223)
    sheet.paste(Image.frombytes("RGB", (360, 203), pic), xy)
    d.text((xy[0] + 4, xy[1] + 205), f"{t:.1f} seconds")
sheet.save(work / "encoded-review.jpg", quality=94)
print(
    {
        "frames": cnt,
        "seconds": info["format"]["duration"],
        "soundtrack_match": correlation,
        "silent_tail_peak": silence,
        "lowest_average_luma": min(levels),
        "one_second_motion_median": float(np.median(changes)),
        "end_card_motion_median": float(np.median(changes[-13:])),
    },
    flush=True,
)
assert not out.exists()
staged.rename(out)
print(out, flush=True)
