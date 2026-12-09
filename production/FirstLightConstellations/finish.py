from pathlib import Path
import importlib.util
import json, struct, subprocess as sp, sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "FirstLightAwardFlight"))
from splice import ff, probe, cut, join, kids, atoms
from picture_hash import pictures

# Home's deliver.py is cached as "deliver" when Home scripts import this file through
# Spiral's deliver.py, so load AwardFlight's copy by path under its own name.
_spec = importlib.util.spec_from_file_location(
    "awardflight_deliver", here.parent / "FirstLightAwardFlight/deliver.py"
)
deliver = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(deliver)

out = here.parents[1] / "outputs"
work = Path("/private/tmp/s10-constellations")
base = out / "First-Light-A-World-of-Awards-1080p60.mp4"
flat = Path("/private/tmp/s10-awardflight/prior-storage.mp4")
prefix = "First-Light-Constellations"
master = out / (prefix + "-1080p60.mp4")
shots = json.loads((here.parent / "FirstLightHonors/edition.json").read_text())["shots"]


def stored_edits():
    with base.open("rb") as f:
        while head := f.read(8):
            length, typ = struct.unpack(">I4s", head)
            if typ == b"moov":
                video = next(
                    p
                    for t, p in atoms(f.read(length - 8))
                    if t == b"trak" and kids(kids(p)[b"mdia"])[b"hdlr"][8:12] == b"vide"
                )
                table = kids(kids(video)[b"edts"])[b"elst"]
                return [
                    (dt // 1000, src // 256)
                    for dt, src, _, _ in struct.iter_unpack(">Iihh", table[8:])
                ]
            f.seek(length - 8, 1)


def prepare():
    work.mkdir(parents=True, exist_ok=True)
    if not flat.exists():
        ff(
            "-ignore_editlist",
            "1",
            "-i",
            base,
            "-map",
            "0:v",
            "-c",
            "copy",
            "-video_track_timescale",
            "15360",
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
    keys = [int(p["pts"]) // 256 for p in meta["packets"] if "K" in p["flags"]]
    sections = []
    a = 0
    for frames, start in stored_edits():
        end = a + frames
        i = next(
            (i for i, s in enumerate(shots) if s["first_frame"] == a and s["end_frame"] == end),
            None,
        )
        if i is None:
            assert not any(s["first_frame"] < end and s["end_frame"] > a for s in shots)
            key = max(k for k in keys if k <= start)
            extra = start - key
            file = work / f"keep-{a}.mp4"
            if not file.exists():
                cut(flat, key, frames + extra, file)
        else:
            file = work / f"shot-{i:02}.mp4"
            extra = 0
        sections.append((a, end, file, extra))
        a = end
    assert a == 13620
    return sections


def assemble():
    sections = prepare()
    clock = 0
    edits = []
    parts = []
    for a, b, p, skip in sections:
        assert int(probe(p)["streams"][0]["nb_frames"]) == b - a + skip
        parts.append(p)
        edits.append((b - a, clock + skip))
        clock += b - a + skip
    temp = work / master.name
    join(parts, temp, edits, base)
    before = pictures(base)
    after = pictures(temp)
    assert len(after) == len(before) == 13620
    protected = 0
    for a, b, p, _ in sections:
        if p.name.startswith("keep"):
            assert before[a:b] == after[a:b]
            protected += b - a
        else:
            assert all(x != y for x, y in zip(before[a:b], after[a:b]))
    assert protected == 4326 and deliver.audio(temp) == deliver.audio(base)
    assert abs(float(probe(temp)["format"]["duration"]) - 227) < 0.001
    temp.replace(master)
    print("Master verified; 4,326 protected frames and original audio.", flush=True)


def preview():
    # Present an entire outline-to-material transformation with approach and departure.
    first, last = 5, 6
    total = 0
    args = []
    filters = []
    for j, i in enumerate([first, last, 28]):
        s = shots[i]
        d = (s["end_frame"] - s["first_frame"]) / 60 if i != 6 else 2.5
        args += ["-t", f"{d:.9f}", "-i", work / f"shot-{i:02}.mp4"]
        start = s["first_frame"] / 60
        filters += [
            f"[{j}:v]fps=30,scale=960:540,setpts=PTS-STARTPTS[v{j}]",
            f"[3:a]atrim=start={start}:duration={d},asetpts=PTS-STARTPTS,afade=t=in:d=0.022,afade=t=out:st={d - 0.025}:d=0.025[a{j}]",
        ]
        total += d
    filters += ["[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][a]"]
    p = work / (prefix + "-Preview.mp4")
    ff(
        *args,
        "-i",
        base,
        "-filter_complex_threads",
        "2",
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-c:v",
        "h264_videotoolbox",
        "-b:v",
        "3000k",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        p,
    )
    assert abs(float(probe(p)["format"]["duration"]) - total) < 0.08
    ff("-xerror", "-i", p, "-f", "null", "-")
    p.replace(out / p.name)


if __name__ == "__main__":
    if "--prepare" in sys.argv:
        prepare()
    else:
        assemble()
        preview()
        sp.run([sys.executable, str(here / "compact.py")], check=True)
