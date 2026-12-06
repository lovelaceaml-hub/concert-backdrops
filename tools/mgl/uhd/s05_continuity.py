"""Reconstruct five short transitions from their two native exposure anchors."""
from pathlib import Path
import subprocess
import sys

# Absolute frame pairs, inclusive. At each camera handoff the first and last
# exposures are intact. At the last two handoffs the text changes optical depth.
# Restrict interpolation to the seven intermediate frames of each transition.
ANCHORS = [(831, 839), (2032, 2040), (2631, 2639), (7705, 7713), (8020, 8028)]
SECTION_FRAMES = 168


def soften(section, destination, first, last):
    local = first % SECTION_FRAMES
    span = last - first
    graph = (
        "[0:v]split=4[h][l][r][t];"
        f"[h]trim=end_frame={local},setpts=PTS-STARTPTS[head];"
        f"[l]trim=start_frame={local}:end_frame={local+1},setpts=PTS-STARTPTS,"
        f"loop=loop={span-1}:size=1:start=0,setpts=N/(60*TB)[left];"
        f"[r]trim=start_frame={local+span}:end_frame={local+span+1},setpts=PTS-STARTPTS,"
        f"loop=loop={span-1}:size=1:start=0,setpts=N/(60*TB)[right];"
        f"[left][right]blend=all_expr='A+(B-A)*clip(T*60/{span},0,1)':shortest=1[mid];"
        f"[t]trim=start_frame={local+span},setpts=PTS-STARTPTS[tail];"
        "[head][mid][tail]concat=n=3:v=1:a=0,setpts=N/(60*TB)[v]"
    )
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "2", "-i", str(section),
        "-filter_complex_threads", "2", "-filter_complex", graph, "-map", "[v]",
        "-r", "60", "-an", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "14",
        "-preset", "veryfast", "-threads", "4", "-profile:v", "high", "-g", "120",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-movflags", "+faststart", str(destination),
    ], check=True)


if __name__ == "__main__":
    inputs, outputs = map(Path, sys.argv[1:])
    outputs.mkdir(parents=True, exist_ok=True)
    for first, last in ANCHORS:
        index = first // SECTION_FRAMES
        assert index == last // SECTION_FRAMES
        name = f"part{index:03}.mp4"
        soften(inputs/name, outputs/name, first, last)
