from pathlib import Path
import subprocess as sp

p = next((Path.home() / "Downloads").glob("Almighty God Who Knows the Future*Handoff Review.mp4"))
w = Path("/private/tmp/s10-awardflight")
for k, at, frames in [("c2", 26.25, 289), ("c4", 247.85, 256)]:
    temp = w / (k + "-transfer.mp4")
    dest = w / (k + ".mp4")
    sp.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-ss",
            str(at),
            "-i",
            str(p),
            "-map",
            "0:v",
            "-frames:v",
            str(frames),
            "-an",
            "-c:v",
            "h264_videotoolbox",
            "-profile:v",
            "high",
            "-b:v",
            "23M",
            "-g",
            "120",
            "-bf",
            "0",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            str(temp),
        ],
        check=True,
    )
    temp.rename(dest)
    print(k, at, frames, flush=True)
