"""Conform the three revised passages into the existing picture edit and check every locked frame."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "FirstLightAwardFlight"))
import deliver
from splice import ff, join, probe
from picture_hash import pictures

tmp = Path("/private/tmp/s10-starlight")
out = deliver.base.parent
prefix = "First-Light-Through-the-Awards"
cuts = [(2761, 3187, "korea"), (6207, 6466, "us"), (9986, 10376, "uk")]
old = out / "First-Light-Award-Flight-1080p60.mp4"
master = tmp / (prefix + "-1080p60.mp4")
small = tmp / (prefix + ".mp4")
excerpt = tmp / (prefix + "-Preview.mp4")


def publish(p):
    final = out / p.name
    assert not final.exists(), final
    p.rename(final)
    print("Verified and delivered", final, flush=True)


def preview():
    manifest = tmp / "through-awards-concat.txt"
    manifest.write_text(
        "".join(f"file '{tmp / k}.mp4'\nduration {(b - a) / 60:.9f}\n" for a, b, k in cuts)
    )
    # Gentle, short gain ramps only at the three joins in the stand-alone excerpt.
    graph = []
    for i, (a, b, k) in enumerate(cuts):
        length = (b - a) / 60
        graph.append(
            f"[1:a]atrim=start_sample={a * 800}:end_sample={b * 800},asetpts=PTS-STARTPTS,afade=t=in:d=0.018,afade=t=out:st={length - 0.03}:d=0.03[a{i}]"
        )
    graph.append("[a0][a1][a2]concat=n=3:v=0:a=1[music]")
    ff(
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        manifest,
        "-i",
        old,
        "-filter_complex",
        ";".join(graph),
        "-map",
        "0:v",
        "-map",
        "[music]",
        "-vf",
        "scale=1280:720",
        "-c:v",
        "h264_videotoolbox",
        "-profile:v",
        "high",
        "-b:v",
        "3500k",
        "-g",
        "60",
        "-c:a",
        "aac",
        "-b:a",
        "224k",
        "-movflags",
        "+faststart",
        excerpt,
    )
    v = probe(excerpt)["streams"][0]
    assert int(v["nb_frames"]) == 1075
    ff("-xerror", "-hwaccel", "videotoolbox", "-i", excerpt, "-f", "null", "-")
    publish(excerpt)


def conform():
    parts, edits = deliver.prepare()
    for i, (a, b, k) in enumerate(deliver.timeline):
        if (a, b, k) in cuts:
            parts[i] = tmp / (k + ".mp4")
            assert int(probe(parts[i])["streams"][0]["nb_frames"]) == b - a
    join(parts, master, edits, deliver.base)
    ref = pictures(old)
    actual = pictures(master)
    assert len(ref) == len(actual) == 13620
    changed = {i for i, (a, b) in enumerate(zip(ref, actual)) if a != b}
    expected = {i for a, b, k in cuts for i in range(a, b)}
    assert changed == expected, (len(changed), len(expected))
    assert deliver.audio(master) == deliver.audio(old)
    print(
        "Verified 12545 protected video frames, 1075 revised frames and identical AAC payload.",
        flush=True,
    )
    publish(master)


def playback():
    deliver.master = out / master.name
    deliver.small = small
    deliver.playback()
    publish(small)


if __name__ == "__main__":
    preview()
    conform()
    playback()
