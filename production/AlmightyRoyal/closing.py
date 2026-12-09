"""Recover the approved Song 11 lockup and its night palette from the delivered card."""

from pathlib import Path
import numpy as np, subprocess
from scipy.ndimage import minimum_filter, gaussian_filter, maximum_filter
from PIL import Image

w = Path("/private/tmp/almighty-regal")
src = (
    Path(__file__).resolve().parents[2]
    / "outputs/Almighty God Review/Almighty God - Marching Cut 1080p60.mp4"
)
raw = subprocess.check_output(
    [
        "ffmpeg",
        "-v",
        "error",
        "-ss",
        "265",
        "-i",
        str(src),
        "-frames:v",
        "1",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
)
im = np.frombuffer(raw, "u1").reshape(1080, 1920, 3).astype("f4") / 255.0
# Diacritics, counters and the thin tagline retain their original antialiasing.
small = (
    np.asarray(
        Image.fromarray((im * 255).astype("u1")).resize((480, 270), Image.Resampling.BILINEAR)
    ).astype("f4")
    / 255.0
)
bg = gaussian_filter(
    maximum_filter(minimum_filter(small, size=(12, 12, 1)), size=(12, 12, 1)), (1.7, 1.7, 0)
)
bg = (
    np.asarray(
        Image.fromarray((bg * 255).astype("u1")).resize((1920, 1080), Image.Resampling.BICUBIC)
    ).astype("f4")
    / 255.0
)
delta = (im - bg).max(axis=2)
yy, xx = np.mgrid[:1080, :1920]
bounds = np.zeros(delta.shape, dtype=bool)
for x0, x1, y0, y1 in [
    (818, 1102, 105, 298),
    (750, 1170, 295, 344),
    (720, 1200, 348, 429),
    (420, 1500, 437, 598),
    (486, 1435, 604, 732),
    (610, 1310, 746, 856),
    (527, 1393, 868, 937),
]:
    bounds[y0:y1, x0:x1] = 1
a = np.clip((delta - 0.018) / 0.25, 0, 1) * bounds
a = np.maximum(
    a, ((xx > 834) & (xx < 1085) & (yy > 123) & (yy < 285) & (im[:, :, 0] > 0.37)).astype("f4")
)
rgb = np.clip(bg + (im - bg) / np.maximum(a[:, :, None], 0.001), 0, 1)
art = np.dstack([rgb, a])
(w / "cardtype.rgba").write_bytes((art * 255).astype("u1").tobytes())
