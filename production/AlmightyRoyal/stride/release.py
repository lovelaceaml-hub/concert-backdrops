"""Splice the stride insert into its previous edition and cut the 12 second excerpt.

Usage: release.py 60|30 [--starlight]. Importing this module does nothing.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from royal_release import splice
from deliver import folder, ff, packets
from release_tools import require, staged


def release(rate, native=False):
    w = Path("/private/tmp/s11-king-light" if native else "/private/tmp/s11-stride")
    source = "Chariot Motion Revision" if native else "The Royal Procession"
    title = "Starlight Procession" if native else "Chariot Motion Revision"
    excerpt = "Starlight Chariots" if native else "Chariot Motion"
    suffix = " 1080p60" if rate == 60 else ""
    insert = w / "insert.mp4"
    if rate == 30:
        small = w / "insert-30.mp4"
        ff(
            "-hwaccel",
            "videotoolbox",
            "-hwaccel_output_format",
            "videotoolbox_vld",
            "-i",
            insert,
            "-vf",
            "fps=30,scale_vt=w=1280:h=720",
            "-c:v",
            "h264_videotoolbox",
            "-profile:v",
            "main",
            "-bf",
            "0",
            "-b:v",
            "3600k",
            "-g",
            "60",
            "-video_track_timescale",
            "60000",
            small,
        )
        insert = small
    final = folder / ("Almighty God - " + title + suffix + ".mp4")
    previous = folder / ("Almighty God - " + source + suffix + ".mp4")
    splice(previous, insert, 148, 156, final, rate, w)
    if rate == (60 if native else 30):
        with staged(folder / (excerpt + " - 12 second excerpt.mp4")) as temp:
            ff(
                "-ss",
                146,
                "-i",
                final,
                "-t",
                12,
                "-map",
                "0:v",
                "-map",
                "0:a",
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                temp,
            )
            require(packets(temp), "The excerpt has no pictures")


if __name__ == "__main__":
    release(int(sys.argv[1]), "--starlight" in sys.argv)
