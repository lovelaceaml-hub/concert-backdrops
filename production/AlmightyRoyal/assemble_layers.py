"""Join the native overlay passes into registered-layers.mp4 with map.i32 and mix.f32.

Usage: assemble_layers.py [work]. work defaults to /private/tmp/almighty-regal and receives
map.i32, mix.f32, layers.txt and registered-layers.mp4. The passes are read from
work/grand, where registered.py and royal_take.py write them (or from work itself when
there is no grand folder). Importing this module does nothing.
"""

import json
from pathlib import Path
import subprocess
import sys

from release_tools import render_folder, require
from royal_passes import passes

WORK = Path("/private/tmp/almighty-regal")


def pass_sources(renders, plan=passes):
    """Return (path, first frame, end frame) for each pass, preferring the coronation take."""
    sources = []
    for a, b, _, key in plan:
        path = renders / ("native-" + key + ".mp4")
        if key == "carriages" and (renders / "coronation.mp4").exists():
            path = renders / "coronation.mp4"
        sources.append((path, a, b))
    return sources


def count_frames(path):
    info = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets"]
            + ["-show_entries", "stream=nb_read_packets", "-of", "json", str(path)]
        )
    )
    return int(info["streams"][0]["nb_read_packets"])


def check_lengths(sources, count=count_frames):
    """Each pass must be exactly b - a frames. conform.m only checks the total, so one pass
    short and another long would silently shift every insert in between."""
    for path, a, b in sources:
        require(path.is_file(), f"Missing overlay pass {path}")
        frames = count(path)
        require(frames == b - a, f"{path.name} has {frames} frames, expected {b - a} ({a}..{b})")


def main(work=WORK):
    import numpy as np

    sources = pass_sources(render_folder(work))
    check_lengths(sources)
    mapping = np.full(16500, -1, dtype="i4")
    mix = np.zeros((16500, 4), dtype="f4")
    index = 0
    manifest = []
    for path, a, b in sources:
        mapping[a:b] = np.arange(index, index + b - a)
        index += b - a
        n = np.arange(b - a)
        mix[a:b, 0] = np.clip(np.minimum(n + 1, b - a - n) / 9, 0, 1)
        manifest.append(f"file '{path}'\nduration {(b - a) / 60:.12f}\n")
    mapping.tofile(work / "map.i32")
    mix.tofile(work / "mix.f32")
    listing = work / "layers.txt"
    listing.write_text("".join(manifest))
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(listing),
            "-map",
            "0:v",
            "-c",
            "copy",
            "-video_track_timescale",
            "60000",
            str(work / "registered-layers.mp4"),
        ],
        check=True,
    )
    require(count_frames(work / "registered-layers.mp4") == index, "Joined layers lost frames")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else WORK)
