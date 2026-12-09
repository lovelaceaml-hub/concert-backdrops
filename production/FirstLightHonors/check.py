"""Decode award footage and detect uniformly black lighting tiles against the star field."""

from pathlib import Path
import subprocess as sp
import numpy as np
from scipy.ndimage import label, find_objects


def scan(p):
    buf = sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-threads",
            "2",
            "-i",
            str(p),
            "-vf",
            "fps=8,scale=320:180:flags=area,format=rgb24",
            "-an",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    frames = np.frombuffer(buf, np.uint8).reshape(-1, 180, 320, 3)
    issues = []
    for i, fr in enumerate(frames):
        blank = np.max(fr, axis=2) < 5
        lab, num = label(blank)
        for j, box in enumerate(find_objects(lab)):
            if box is None:
                continue
            ys, xs = box
            h = ys.stop - ys.start
            w = xs.stop - xs.start
            if min(h, w) >= 8 and np.mean(lab[box] == j + 1) > 0.87:
                issues.append((i, ys.start, xs.start, h, w))
    return issues


if __name__ == "__main__":
    import sys

    for arg in sys.argv[1:]:
        r = scan(Path(arg))
        print(Path(arg).name, len(r), r[:3], flush=True)
