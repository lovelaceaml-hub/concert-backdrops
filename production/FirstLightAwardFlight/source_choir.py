from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import ENGINE

import os, numpy as np

root = ENGINE
sys.path[:0] = [str(root / "engine"), str(root / "tools/mgl")]
os.environ["FEATURES"] = str(root / "tools/s11_cloud/inputs/features.npz")
os.environ["S11_MUSIC_FX_OFF"] = "1"
import songs

songs.__path__.append(str(root / "tools/s11_full2"))
import songs.s11_full2 as ref

stage = ref.S_STAGE


class Found(Exception):
    pass


class Collect:
    def add(self, name, obj, **kwargs):
        if name == "song books":
            self.books = obj
            self.choir = obj.choir
            raise Found


c = Collect()
try:
    stage.add(c)
except Found:
    pass
t = 80.8
c.choir.g = lambda t: 1.0
b = c.choir.sample(t) + c.books.sample(t)
# The three front-row soloists use the original high-detail singing prototype.
for hero in stage._heroes():
    hero.g = lambda t: 1.0
    parts = hero.sample(t)
    if parts:
        b += parts
groups = []
offset = np.array([0, stage.CHOIR_STEPS[0][0], stage.CHOIR_STEPS[0][1]])
for v in b:
    p = v["pos"] - offset
    n = len(p)
    if n < 120:
        continue

    def expand(k, shape, default):
        return np.broadcast_to(v.get(k, default), shape)

    col = expand("color", (n, 3), 1)
    is_book = np.mean(col[:, 0]) > np.mean(col[:, 2]) * 1.2
    groups.append(
        np.column_stack(
            [
                p,
                col,
                expand("size", (n,), 0.01),
                expand("alpha", (n,), 1),
                np.full(n, float(is_book)),
            ]
        )
    )
a = np.concatenate(groups).astype("f4")
np.save("/private/tmp/s10-awardflight/choir.npy", a)
print(
    "Original singers:",
    len(stage.CHOIR_ALL),
    "points",
    len(a),
    "range",
    a.min(0),
    a.max(0),
    flush=True,
)
