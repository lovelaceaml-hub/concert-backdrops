"""Trace the moving master’s featured inscription into luminous points on the 3D plaque."""

from pathlib import Path
import subprocess as sp
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter


def register(honors):
    w = Path("/private/tmp/s10-home")
    cache = w / "outlines/citation-letters.npz"
    if cache.exists():
        record = np.load(cache)
        return record["uv"], record["rgb"]
    a, b = 2600, 2908
    camera = honors.np.r_[0, np.cumsum(0.52 + 0.69 * honors.ENV + 0.50 * honors.PULSE)]
    samples = []
    take = w / "honors/original-2600.mp4"
    film = Path(__file__).resolve().parents[2] / "outputs/First-Light-A-World-of-Awards-1080p60.mp4"
    for n in (2751, 2763, 2775, 2787, 2799):
        u = (n - a) / (b - a)
        s = float(0.30 * u + 0.70 * (camera[n] - camera[a]) / (camera[b] - camera[a]))
        ease = honors.ease
        eye = np.array(
            [
                2.3 - 3.9 * ease(s) + 1.4 * np.sin(s * np.pi),
                1.55 + 1.65 * ease(s) - 1.45 * (1 - s),
                10.3 - 4.4 * ease(s / 0.83) - 1.65 * ease((s - 0.70) / 0.30),
            ]
        )
        aim = np.array([-0.90 + 0.64 * s, 2.05 + 0.33 * s, 0.0])
        fov = 44.3 - 3.2 * ease(s / 0.78) + 5.3 * ease((s - 0.78) / 0.22)
        roll = -(3.6 * np.sin(s * np.pi * 1.4) - 1.2)
        vp = honors.matrix(eye, aim, fov, roll)[4] @ honors.model(
            0.42, 0.10, 0.02, 1.0, 17 - 27 * s
        )
        corners = (
            np.array(
                [
                    [x, y, 0.086, 1]
                    for x, y in [(-1.46, 3.89), (-1.46, 0.55), (0.76, 0.55), (0.76, 3.89)]
                ]
            )
            @ vp.T
        )
        xy = (corners[:, :2] / corners[:, 3:]) * [960.0, -540.0] + [960.0, 540.0]
        raw = sp.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-hwaccel",
                "videotoolbox",
                "-ss",
                str((n - a if take.exists() else n) / 60),
                "-i",
                str(take if take.exists() else film),
                "-frames:v",
                "1",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-",
            ]
        )
        im = Image.frombytes("RGB", (1920, 1080), raw)
        samples.append(
            np.asarray(
                im.transform(
                    (430, 645), Image.Transform.QUAD, tuple(xy.ravel()), Image.Resampling.BICUBIC
                ),
                dtype=float,
            )
        )
    pix = np.median(samples, axis=0)
    Image.fromarray(pix.astype("u1")).save(w / "outlines/registered-inscription.jpg")
    # Capture relief, type and seals from the photographed performance, excluding the frame.
    base = gaussian_filter(pix, (7.0, 7.0, 0))
    signal = pix - base
    bright = signal.mean(2)
    red = signal[:, :, 0] - signal[:, :, 2]
    rng = np.random.default_rng(7445)
    stroke = np.maximum(bright, red * 0.85)
    mask = (stroke > 3.3) & (rng.random(stroke.shape) < np.clip(stroke / 32, 0.10, 0.92))
    mask[:4] = mask[-4:] = False
    mask[:, :4] = mask[:, -4:] = False
    y, x = np.where(mask)
    density = np.clip(stroke[y, x] / 75, 0.12, 1.12)
    col = np.tile([0.92, 0.89, 0.82], (len(x), 1)) * density[:, None]
    inkred = red[y, x] > bright[y, x] + 4
    col[inkred] = density[inkred, None] * [1.05, 0.11, 0.055]
    uv = np.c_[x / 429 - 0.5, 0.5 - y / 644]
    np.savez(cache, uv=uv, rgb=col)
    return uv, col


def install(honors):
    import models

    uv, rgb = register(honors)
    original = models.Object.engrave

    def engrave(obj, img, quad, x, y, z, w, h, *args, **kwargs):
        if img != "korea-hi.jpg":
            return original(obj, img, quad, x, y, z, w, h, *args, **kwargs)
        obj.points(
            np.c_[x + w * uv[:, 0], y + h * uv[:, 1], np.full(len(uv), z + 0.016)], rgb, 0.014, 2
        )

    models.Object.engrave = engrave
