"""Reuse the concert edit lists, copy the protected packets, and verify the complete master."""

from pathlib import Path
import sys, json, subprocess as sp

HERE = Path(__file__).resolve().parent
# The original splicing module imports its own deliver.py; import the established finish module first.
prev = HERE.parent / "FirstLightConstellations"
sys.path.insert(0, str(prev))
import finish as edit
from splice import ff, probe

work = Path("/private/tmp/s10-overture")
prefix = "First-Light-Overture"
edit.base = edit.out / "First-Light-Constellations-1080p60.mp4"
edit.flat = work / "reference-track.mp4"
edit.work = work
edit.prefix = prefix
edit.master = edit.out / (prefix + "-1080p60.mp4")
shots = json.loads((HERE / "timeline.json").read_text())
original_prepare = edit.prepare


def timeline():
    keep = [row for row in original_prepare() if row[2].name.startswith("keep-")]
    additions = [
        (s["first_frame"], s["end_frame"], work / f"shot-{i:02}.mp4", 0)
        for i, s in enumerate(shots)
    ]
    rows = sorted(keep + additions)
    assert (
        rows[0][0] == 0
        and rows[-1][1] == 13620
        and all(a[1] == b[0] for a, b in zip(rows, rows[1:]))
    )
    return rows


edit.prepare = timeline


def preview():
    # A continuous excerpt preserves the original musical phrase, approach and departure.
    start, end = 4, 6
    pieces = [work / f"shot-{i:02}.mp4" for i in range(start, end + 1)]
    manifest = work / "preview-sequence.ffconcat"
    manifest.write_text("".join(f"file '{f}'\n" for f in pieces))
    a = shots[start]["first_frame"]
    b = shots[end]["end_frame"]
    cut = work / (prefix + "-Preview.mp4")
    first = shots[0]
    lead = (first["end_frame"] - first["first_frame"]) / 60
    excerpt = (b - a) / 60
    graph = f"[0:v]fps=30,scale=960:540,setpts=PTS-STARTPTS[v0];[1:v]fps=30,scale=960:540,setpts=PTS-STARTPTS[v1];[2:a]atrim=start={first['first_frame'] / 60}:duration={lead},asetpts=PTS-STARTPTS,afade=t=out:st={lead - 0.06}:d=0.06[a0];[2:a]atrim=start={a / 60}:duration={excerpt},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st={excerpt - 0.05}:d=0.05[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]"
    ff(
        "-i",
        work / "shot-00.mp4",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        manifest,
        "-i",
        edit.base,
        "-filter_complex_threads",
        "3",
        "-filter_complex",
        graph,
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-c:v",
        "h264_videotoolbox",
        "-b:v",
        "3700k",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        cut,
    )
    assert abs(float(probe(cut)["format"]["duration"]) - lead - excerpt) < 0.09
    ff("-xerror", "-i", cut, "-f", "null", "-")
    cut.replace(edit.out / cut.name)


def compact():
    from compact import verify_and_publish
    import compact as small

    small.prefix = prefix
    small.base = edit.base
    small.out = edit.out
    p = work / "light.mp4"
    sp.run(
        [
            "taskpolicy",
            "-b",
            "nice",
            "-n",
            "19",
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-hwaccel",
            "videotoolbox",
            "-hwaccel_output_format",
            "videotoolbox_vld",
            "-i",
            str(edit.master),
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
            "60",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            str(p),
        ],
        check=True,
    )
    verify_and_publish(p)


if __name__ == "__main__":
    if "--prep" in sys.argv:
        edit.prepare()
    elif "--preview" in sys.argv:
        preview()
    elif "--small" in sys.argv:
        compact()
    else:
        edit.assemble()
        compact()
