from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import ENGINE

import subprocess
from PIL import Image

here = Path(__file__).resolve().parent
work = Path("/private/tmp/almighty-regal")
root = ENGINE
sys.path.insert(0, str(root / "engine"))
from p3d import brand

source = here.parents[1] / "outputs/Almighty God Review/Almighty God - Marching Cut 1080p60.mp4"
# The source globe itself supplies the surface at the handover to the tracked 3-D disc.
frame = subprocess.check_output(
    [
        "ffmpeg",
        "-threads",
        "2",
        "-v",
        "error",
        "-ss",
        "255.20",
        "-i",
        str(source),
        "-frames:v",
        "1",
        "-pix_fmt",
        "rgba",
        "-f",
        "rawvideo",
        "-",
    ]
)
assert len(frame) == 1920 * 1080 * 4
(work / "earth.rgba").write_bytes(frame)
# A single atlas stores each official emblem piece in its registered 640-square cell.
atlas = Image.new("RGBA", (1280, 1280))
for i, parts in enumerate(
    [["heart_l", "heart_r"], ["ring", "grid"], ["branch_l", "branch_r"], ["globe"]]
):
    im = brand.logo_image(height=370, pad=0, ss=2, parts=parts)
    atlas.paste(im, (i % 2 * 640 + (640 - im.width) // 2, i // 2 * 640 + (640 - im.height) // 2))
(work / "mark.rgba").write_bytes(atlas.tobytes())
