"""Assemble the 60 fps master on the original frame clock and verify its preserved shots and audio."""

from pathlib import Path
import importlib.util, sys

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "jerusalem_conform", here.parent / "FirstLightJerusalem/deliver.py"
)
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
old = prior.old
base = prior.master
w = Path("/private/tmp/s10-crescendo")
out = old.out
prefix = "First-Light-Crescendo"
master = out / (prefix + "-1080p60.mp4")
prior.w = w
prior.base = base
prior.master = master
prior.prefix = prefix


def annotations():
    prior.conform(
        "busan",
        w / "flight-01.mp4",
        275,
        ("BUSAN   /   2002", "Welcoming athletes\nto the FESPIC Games.", True),
    )
    prior.conform(
        "brazil",
        w / "flight-20.mp4",
        280,
        ("BRAZIL", "Volunteers support schools and protect the environment."),
    )
    prior.conform(
        "mother",
        w / "flight-24.mp4",
        244,
        ("WORLD MISSION SOCIETY CHURCH OF GOD", "We give glory to Heavenly Mother."),
    )


def assemble():
    fixed = {
        717: (1712, "busan-to-spiral"),
        1712: (2026, "scene-1712"),
        2026: (2301, "busan"),
        2301: (2551, "flight-03"),
        3187: (3476, "scene-3187"),
        3932: (4283, "starlight-3932"),
        5328: (5498, "scene-5328"),
        5498: (5661, "scene-5498"),
        7494: (7750, "scene-7494"),
        7750: (7941, "starlight-7750"),
        9238: (9507, "scene-9238"),
        9507: (9762, "starlight-9507"),
        10802: (10995, "scene-10802"),
        11420: (12435, "final-approach"),
        12435: (12525, "glory-to-card"),
    }
    for i in (5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 19, 20, 21, 23, 24, 25, 27):
        shot = old.shots[i]
        fixed[shot["first_frame"]] = (
            shot["end_frame"],
            {20: "brazil", 24: "mother"}.get(i, f"flight-{i:02}"),
        )
    rows = old.rows()
    parts = []
    edits = []
    kept = []
    a = 0
    clock = 0
    while a < 13620:
        if a in fixed:
            b, name = fixed[a]
            p = w / (name + ".mp4")
            skip = 0
            assert prior.count(p) == b - a, (name, b - a)
        else:
            start, end, p, skip = next(row for row in rows if row[0] <= a < row[1])
            b = min([end] + [q for q in fixed if a < q < end])
            skip += a - start
            kept.append((a, b))
        parts.append(p)
        edits.append((b - a, clock + skip))
        clock += prior.count(p)
        a = b
    temp = w / master.name
    old.join(parts, temp, edits, base)
    before, after = old.pictures(base), old.pictures(temp)
    assert len(before) == len(after) == 13620
    assert all(before[a:b] == after[a:b] for a, b in kept)
    assert old.edit.deliver.audio(base) == old.edit.deliver.audio(temp)
    assert float(old.probe(temp)["format"]["duration"]) == 227
    old.ff("-xerror", "-hwaccel", "videotoolbox", "-i", temp, "-f", "null", "-")
    temp.replace(master)
    print(
        "Verified master, original audio, and",
        sum(b - a for a, b in kept),
        "retained pictures.",
        flush=True,
    )


def publish():
    preview = w / (prefix + "-Preview.mp4")
    start = 10752
    length = (12522 - start) / 60
    old.ff(
        "-ss",
        start / 60,
        "-i",
        master,
        "-t",
        length,
        "-map",
        "0:v",
        "-map",
        "0:a",
        "-vf",
        "fps=30,scale=960:540",
        "-c:v",
        "h264_videotoolbox",
        "-b:v",
        "3500k",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        preview,
    )
    assert prior.count(preview) == 885
    old.ff("-xerror", "-i", preview, "-f", "null", "-")
    preview.replace(out / preview.name)
    playback = w / "playback.mp4"
    old.ff(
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
        "2110k",
        "-maxrate",
        "3300k",
        "-bufsize",
        "6600k",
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
    if "--annotate" in sys.argv:
        annotations()
    elif "--publish" in sys.argv:
        publish()
    else:
        annotations()
        if not (w / "spiral.mp4").exists():
            (w / "spiral.mp4").symlink_to("/private/tmp/s10-glory/spiral.mp4")
        prior.galaxy_entry()
        prior.base = old.master
        prior.finale()
        assemble()
        publish()
