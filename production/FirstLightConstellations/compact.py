import subprocess as sp
import sys
from finish import base, deliver, master, out, prefix, probe, work


def verify_and_publish(compact):
    info = probe(compact)
    track = info["streams"][0]
    assert (track["width"], track["height"], int(track["nb_frames"])) == (1280, 720, 6810)
    assert float(info["format"]["duration"]) == 227 and deliver.audio(compact) == deliver.audio(
        base
    )
    assert compact.stat().st_size < 70_000_000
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
            "-xerror",
            "-hwaccel",
            "videotoolbox",
            "-i",
            str(compact),
            "-f",
            "null",
            "-",
        ],
        check=True,
    )
    compact.replace(out / (prefix + ".mp4"))
    print("Compact full playback verified.", flush=True)


if __name__ == "__main__":
    compact = work / "light.mp4"
    if "--verify" not in sys.argv:
        sp.run(
            [
                "taskpolicy",
                "-b",
                "nice",
                "-n",
                "19",
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-y",
                "-hwaccel",
                "videotoolbox",
                "-hwaccel_output_format",
                "videotoolbox_vld",
                "-i",
                str(master),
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
                "1900k",
                "-maxrate",
                "2900k",
                "-bufsize",
                "5600k",
                "-g",
                "60",
                "-c:a",
                "copy",
                "-movflags",
                "+faststart",
                str(compact),
            ],
            check=True,
        )
    verify_and_publish(compact)
