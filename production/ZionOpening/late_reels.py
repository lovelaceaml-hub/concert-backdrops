"""Rebuild touched reels with the original first-light negatives for unchanged shots."""

import subprocess, sys
from render import Film, work
from camera import START, D
from concert_runtime import RenderError
from reel_paths import FIRST_LIGHT_WORK
from stage import SHOTS
import numpy as np

film = Film(1920, 1080)
negative = FIRST_LIGHT_WORK
new_frames = np.array(
    [D[max(0, np.searchsorted(START, n / 60, side="right") - 1)][0] in SHOTS for n in range(13620)]
)
for idx in range(int(sys.argv[1]), int(sys.argv[2])):
    dst = work / f"p{idx:02}.mp4"
    if dst.exists():
        continue
    start = idx * 600
    length = min(600, 13620 - start)
    fnum = 0
    temp = work / f"negative-{idx}.mp4"
    out = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1920x1080",
        "-r",
        "60",
        "-i",
        "-",
        "-an",
        "-filter_threads",
        "2",
        "-vf",
        "vflip,scale=out_color_matrix=bt709,format=nv12",
        "-c:v",
        "h264_videotoolbox",
        "-profile:v",
        "high",
        "-b:v",
        "24M",
        "-g",
        "120",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        str(temp),
    ]
    with subprocess.Popen(out, stdin=subprocess.PIPE) as enc:
        while fnum < length:
            custom = new_frames[start + fnum]
            s = fnum
            while fnum < length and new_frames[start + fnum] == custom:
                fnum += 1
            if custom:
                for j in range(s, fnum):
                    enc.stdin.write(film.frame((start + j) / 60))
            else:
                inp = negative / f"p{idx:02}.mp4"
                # FFmpeg seeks to the exact requested source frame and streams flipped camera negatives.
                cmd = [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-hwaccel",
                    "videotoolbox",
                    "-ss",
                    f"{s / 60:.9f}",
                    "-i",
                    str(inp),
                    "-an",
                    "-frames:v",
                    str(fnum - s),
                    "-filter_threads",
                    "2",
                    "-vf",
                    "vflip",
                    "-pix_fmt",
                    "rgb24",
                    "-f",
                    "rawvideo",
                    "-",
                ]
                enc.stdin.flush()
                subprocess.run(cmd, stdout=enc.stdin, check=True)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Hardware encoding failed.")
    n = int(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=nb_frames",
                "-of",
                "csv=p=0",
                str(temp),
            ]
        )
    )
    if n != length:
        raise RenderError(f"{temp} has {n} frames, expected {length}")
    if not dst.exists():
        temp.rename(dst)
    print(idx, "ready", flush=True)
