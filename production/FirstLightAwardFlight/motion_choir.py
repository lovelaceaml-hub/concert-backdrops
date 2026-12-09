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
import nine_reference_p3d.crowd as crowd

# Bake a short native singing loop for this wide view. Retain the production
# skeletons, skin weights, cloth, hair, gesture, seed and placement of every singer.
import nine_reference_p3d.cloth as cloth

cloth.PREROLL = 0.10
crowd.PRE = 0.12
crowd.CROSS = 0.04
crowd.FPS = 6.0
orig_bake = crowd._Proto._bake


def chorus_pose(proto):
    print("Fitting source singer", proto.seed, flush=True)
    proto.spec = dict(proto.spec, loop=0.50)
    return orig_bake(proto)


crowd._Proto._bake = chorus_pose
stage = ref.S_STAGE
print("Source module", stage.Choir.__mro__[1].__module__, flush=True)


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
cast = stage._heroes()
for person in cast:
    person.g = lambda t: 1.0


def capture(t):
    b = c.choir.sample(t) + c.books.sample(t)
    for hero in cast:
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
        isbook = np.mean(col[:, 0]) > np.mean(col[:, 2]) * 1.2
        groups.append(
            np.column_stack(
                [
                    p,
                    col,
                    expand("size", (n,), 0.01),
                    expand("alpha", (n,), 1),
                    np.full(n, float(isbook)),
                ]
            )
        )
    return np.concatenate(groups).astype("f4")


path = Path("/private/tmp/s10-awardflight")
a = capture(80.0)
print("Original production casts and songbooks sampled", len(stage.CHOIR_ALL), len(a), flush=True)
np.save(path / "choir-motion-base.npy", a)
b = capture(80.22)
assert len(b) == len(a)
np.save(path / "choir-motion-offset.npy", (b[:, :3] - a[:, :3]).astype("f4"))
print(
    "Moving-pose displacement",
    np.percentile(np.linalg.norm(b[:, :3] - a[:, :3], axis=1), [50, 95, 99]),
    flush=True,
)
