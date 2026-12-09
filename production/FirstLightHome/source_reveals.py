"""Export the corrected opening and the featured citation from the new animated reels."""

from pathlib import Path
import importlib.util

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("spark_delivery", here / "deliver.py")
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


def preview(name, args, expected):
    target = d.out / (d.prefix + "-" + name + ".mp4")
    temp = d.w / "outlines" / target.name
    d.ff(
        *args,
        "-c:v",
        "h264_videotoolbox",
        "-b:v",
        "4M",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        temp,
    )
    assert abs(float(d.probe(temp)["format"]["duration"]) - expected) < 0.045
    d.ff("-xerror", "-hwaccel", "videotoolbox", "-i", temp, "-f", "null", "-")
    temp.replace(target)


def citation():
    preview(
        "Citation",
        [
            "-hwaccel",
            "videotoolbox",
            "-i",
            d.clip(5),
            "-ss",
            2551 / 60,
            "-i",
            d.base,
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-t",
            396 / 60,
            "-vf",
            "fps=30,scale=1280:720",
        ],
        396 / 60,
    )


def opening():
    duration = (2026 - 717) / 60
    graph = "[0:v]fps=30,scale=960:540,settb=1/30,setpts=PTS-STARTPTS[a];[1:v]fps=30,scale=960:540,settb=1/30,setpts=PTS-STARTPTS[b];[a][b]xfade=transition=fade:duration=0.45:offset=16.583333,format=yuv420p[v]"
    preview(
        "Opening",
        [
            "-hwaccel",
            "videotoolbox",
            "-i",
            d.w / "inward-opening.mp4",
            "-hwaccel",
            "videotoolbox",
            "-i",
            d.clip(1),
            "-ss",
            717 / 60,
            "-i",
            d.base,
            "-t",
            duration,
            "-filter_complex_threads",
            2,
            "-filter_complex",
            graph,
            "-map",
            "[v]",
            "-map",
            "2:a",
        ],
        duration,
    )


if __name__ == "__main__":
    citation()
    opening()
