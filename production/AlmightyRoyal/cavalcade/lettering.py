import subprocess as sp, numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from models import work
from waves import source as src


def sample(times):
    out = []
    for t in times:
        raw = sp.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                str(t),
                "-i",
                src,
                "-frames:v",
                "1",
                "-vf",
                "crop=1040:190:0:850",
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        out.append(np.frombuffer(raw, "u1").reshape(190, 1040, 3))
    return np.median(out, axis=0) / 255


def bake_lettering():
    a = sample(np.arange(124.4, 128.5, 0.40))
    b = sample([9, 18, 24, 33, 69, 109, 116, 146, 175, 198, 230])
    l = a.min(2)
    # High-pass of the stable lettering excludes the moving field under the caption.
    text = np.clip((l - gaussian_filter(l, 2.8) - 0.03) * 6.0, 0, 1)
    Y, X = np.indices(l.shape)
    text *= (X > 282) & (X < 1020) & (Y > 30) & (Y < 139)
    logo = np.clip(((b.max(2) - b.min(2)) * 0.74 + b.min(2) - 0.15) * 3.8, 0, 1)
    logo *= (X > 91) & (X < 283) & (Y > 17) & (Y < 153)
    layer = np.zeros((1080, 1920, 2), "u1")
    layer[850:1040, :1040] = (
        np.stack(
            (
                gaussian_filter(maximum_filter(logo, 3), 0.85),
                gaussian_filter(maximum_filter(text, 2), 0.35),
            ),
            2,
        )
        * 255
    ).astype("u1")
    np.save(work / "titles.npy", layer)
