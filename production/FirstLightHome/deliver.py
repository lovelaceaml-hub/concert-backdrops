"""Frame-exact assembly against Crescendo, including the unchanged concert recording."""

from pathlib import Path
import importlib.util, json, sys, subprocess as sp

here = Path(__file__).resolve().parent
prod = here.parent
spec = importlib.util.spec_from_file_location(
    "base_delivery", prod / "FirstLightJerusalem/deliver.py"
)
delivery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(delivery)
old = delivery.old
edit = old.edit
ff = old.ff
probe = old.probe
count = delivery.count
w = Path("/private/tmp/s10-home")
previous = Path("/private/tmp/s10-crescendo")
out = old.out
prefix = "First-Light-Follow-One-Spark"
base = out / "First-Light-Crescendo-1080p60.mp4"
master = out / (prefix + "-1080p60.mp4")
shots = json.loads((prod / "FirstLightOverture/timeline.json").read_text())


def audio(path):
    return sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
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


def clip(n):
    if n in (1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27):
        return w / "fidelity" / f"honors-{n:02}.mp4"
    return w / f"award-{n:02}.mp4"


def xfade(name, first, start, second, second_start, frames):
    p = w / (name + ".mp4")
    if p.exists() and count(p) == frames:
        return p
    graph = f"[0:v]fps=60,settb=1/60,setpts=PTS-STARTPTS[a];[1:v]fps=60,settb=1/60,setpts=PTS-STARTPTS[b];[a][b]xfade=transition=fade:duration={(frames - 1) / 60:.8f}:offset=0,format=yuv420p[v]"
    ff(
        "-hwaccel",
        "videotoolbox",
        "-ss",
        start / 60,
        "-i",
        first,
        "-hwaccel",
        "videotoolbox",
        "-ss",
        second_start / 60,
        "-i",
        second,
        "-filter_complex_threads",
        2,
        "-filter_complex",
        graph,
        "-map",
        "[v]",
        "-frames:v",
        frames,
        *delivery.encode,
        p,
    )
    assert count(p) == frames
    return p


def base_sections():
    edit.base = base
    table = edit.stored_edits()
    flat = w / "source-pictures.mp4"
    if not flat.exists():
        ff(
            "-ignore_editlist",
            1,
            "-i",
            base,
            "-map",
            "0:v",
            "-c",
            "copy",
            "-video_track_timescale",
            15360,
            flat,
        )
    meta = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v",
                "-show_packets",
                "-show_entries",
                "packet=pts,flags",
                "-of",
                "json",
                str(flat),
            ]
        )
    )
    keyframes = [int(p["pts"]) // 256 for p in meta["packets"] if "K" in p["flags"]]
    clock = 0
    rows = []
    for frames, src in table:
        rows.append((clock, clock + frames, src))
        clock += frames
    assert clock == 13620
    return rows, flat, keyframes


def assemble():
    delivery.w = w
    for name, i, words in [
        ("brazil", 20, ("BRAZIL", "Volunteers support schools and protect the environment.")),
        (
            "mother",
            24,
            ("WORLD MISSION SOCIETY CHURCH OF GOD", "We give glory to Heavenly Mother."),
        ),
    ]:
        delivery.conform(name, clip(i), count(clip(i)), words)
    entry = xfade("inward-awards-entry", w / "inward-opening.mp4", 1712 - 717, clip(1), 0, 28)
    close = xfade("inward-arrival-card", w / "inward-home.mp4", 12490 - 11420, base, 12490, 75)
    # Three small editorial trims re-place intact moving ensemble performances on the score.
    new = {
        717: (1712, w / "inward-opening.mp4", 0),
        1712: (1740, entry, 0),
        1740: (2026, clip(1), 28),
        2026: (2301, clip(3), 0),
        2301: (2551, w / "medal-exit.mp4", 0),
        2551: (2947, clip(5), 0),
        2947: (3187, previous / "scene-1712.mp4", 20),
        3932: (4283, Path("/private/tmp/s10-inside/shot-08.mp4"), 0),
        3187: (3387, w / "inward-statement.mp4", 0),
        5241: (5498, w / "inward-return.mp4", 0),
        7398: (7941, w / "inward-climb.mp4", 0),
        9090: (9494, w / "inward-river.mp4", 0),
        9494: (9882, clip(23), 0),
        9882: (10150, previous / "scene-9238.mp4", 0),
        11420: (12490, w / "inward-home.mp4", 0),
        12490: (12565, close, 0),
    }
    # Preserve the original order of the remaining recognitions and gallery passages.
    for i in (7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 19, 20, 21, 24, 25, 27):
        a, b = shots[i]["first_frame"], shots[i]["end_frame"]
        b = {11: 5241, 17: 7398, 21: 9090}.get(i, b)
        path = {20: w / "brazil.mp4", 24: w / "mother.mp4"}.get(i, clip(i))
        new[a] = (b, path, 0)
    rows, flat, keys = base_sections()
    kept = []
    parts = []
    edits = []
    clock = 0
    a = 0
    while a < 13620:
        if a in new:
            b, p, skip = new[a]
        else:
            start, end, src = next(item for item in rows if item[0] <= a < item[1])
            b = min([end] + [q for q in new if a < q < end])
            src += a - start
            key = max(q for q in keys if q <= src)
            skip = src - key
            p = w / f"keep-{a}-{b}.mp4"
            if not p.exists():
                edit.cut(flat, key, skip + (b - a), p)
            kept.append((a, b))
        total = count(p)
        assert b - a + skip <= total, (a, b, p, total, skip)
        parts.append(p)
        edits.append((b - a, clock + skip))
        clock += total
        a = b
    tmp = w / master.name
    old.join(parts, tmp, edits, base)
    before, after = old.pictures(base), old.pictures(tmp)
    assert len(before) == len(after) == 13620
    assert all(before[a:b] == after[a:b] for a, b in kept)
    verify_audio_and_decode(tmp)
    print(
        "Master verified. Original audio and",
        sum(b - a for a, b in kept),
        "protected picture packets match.",
        flush=True,
    )


def verify_audio_and_decode(tmp):
    assert audio(base) == audio(tmp)
    assert float(probe(tmp)["format"]["duration"]) == 227.0
    ff(
        "-xerror",
        "-hwaccel",
        "videotoolbox",
        "-hwaccel_output_format",
        "videotoolbox_vld",
        "-i",
        tmp,
        "-f",
        "null",
        "-",
    )
    tmp.replace(master)


def publish():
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
        p,
    )
    old.small.prefix = prefix
    old.small.base = base
    old.small.out = out
    old.small.verify_and_publish(p)


if __name__ == "__main__":
    if "--publish" not in sys.argv:
        assemble()
    publish()
