import sys
from pathlib import Path
from film import timeline, orchestra, work

# deliver, picture_hash and splice are AwardFlight's; do not rely on film's imports to add this.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "FirstLightAwardFlight"))
import deliver
from picture_hash import pictures
from splice import ff, probe

out = deliver.base.parent
old = out / "First-Light-Through-the-Awards-1080p60.mp4"


def take(k):
    if k in ["korea", "us", "uk"]:
        return Path("/private/tmp/s10-starlight") / (k + ".mp4")
    if k in ["c1", "c2", "c3", "c4", "c5"]:
        return Path("/private/tmp/s10-awardflight") / (k + ".mp4")
    return work / (k + ".mp4")


def extract():
    source = next(
        (Path.home() / "Downloads").glob("Almighty God Who Knows the Future*Handoff Review.mp4")
    )
    for a, b, k, t in orchestra:
        ff(
            "-ss",
            t,
            "-i",
            source,
            "-map",
            "0:v",
            "-vf",
            (
                "crop=1440:810:332:252,scale=1920:1080"
                if k == "ensemble1"
                else "crop=1512:850:360:192,scale=1920:1080"
            ),
            "-frames:v",
            b - a,
            "-an",
            "-c:v",
            "h264_videotoolbox",
            "-profile:v",
            "high",
            "-b:v",
            "24M",
            "-bf",
            "0",
            "-g",
            "120",
            "-video_track_timescale",
            "15360",
            work / (k + "-clean.mp4"),
        )
        (work / (k + "-clean.mp4")).replace(take(k))


def finish():
    if "prepared" not in sys.argv:
        extract()
    prefix = "First-Light-Earth-and-Orchestra"
    master = work / (prefix + "-1080p60.mp4")
    play = work / (prefix + ".mp4")
    manifest = work / "film.txt"
    lines = []
    # Carry the original titles into the orbital flight through a two-second matched dissolve.
    from splice import cut

    cut(deliver.base, 0, 600, work / "intro.mp4")
    if "prepared" not in sys.argv:
        ff(
            "-ss",
            10,
            "-i",
            deliver.base,
            "-ss",
            10,
            "-i",
            take("orbit0"),
            "-filter_complex_threads",
            "3",
            "-filter_complex",
            "[0:v][1:v]xfade=transition=fade:duration=2:offset=0,format=yuv420p[v]",
            "-map",
            "[v]",
            "-frames:v",
            120,
            "-an",
            "-c:v",
            "h264_videotoolbox",
            "-b:v",
            "24M",
            "-bf",
            "0",
            "-g",
            "120",
            work / "dissolve-fast.mp4",
        )
    cut(take("orbit0"), 720, 1712 - 720, work / "orbit-tail.mp4")
    sections = [
        (0, 600, "intro"),
        (600, 720, "dissolve-fast"),
        (720, 1712, "orbit-tail"),
    ] + timeline[1:]
    for a, b, k in sections:
        p = take(k)
        assert int(probe(p)["streams"][0]["nb_frames"]) == b - a, (k, a, b)
        lines.append(f"file '{p}'\nduration {(b - a) / 60:.9f}\n")
    manifest.write_text("".join(lines))
    ff(
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        manifest,
        "-i",
        old,
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c",
        "copy",
        "-video_track_timescale",
        "15360",
        "-movflags",
        "+faststart",
        master,
    )
    actual = pictures(master)
    ref = pictures(old)
    assert len(actual) == len(ref) == 13620 and deliver.audio(master) == deliver.audio(old)
    for a, b, k in timeline:
        if k.startswith("c") or k in ["korea", "us", "uk"]:
            assert actual[a:b] == ref[a:b], k
    assert float(probe(master)["format"]["duration"]) == 227
    master.rename(out / master.name)
    print("master, soundtrack and original inserts verified", flush=True)
    deliver.master = out / master.name
    deliver.small = play
    deliver.playback()
    play.rename(out / play.name)
    print("Playback delivered", flush=True)


if __name__ == "__main__":
    if "extract" in sys.argv:
        extract()
    else:
        finish()
