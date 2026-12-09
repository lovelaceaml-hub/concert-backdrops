from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import ENGINE

import os
import numpy as np

root = ENGINE
work = Path("/private/tmp/almighty-procession")
sys.path[:0] = [str(root), str(root / "engine"), str(root / "tools/mgl")]
os.environ["FEATURES"] = str(root / "tools/s11_cloud/inputs/features.npz")
os.environ["S11_MUSIC_FX_OFF"] = "1"
os.environ["P3D_CACHE"] = str(work / "cast-cache")
import songs

songs.__path__.append(str(root / "tools/s11_full2"))
import songs.s11_full2 as song

proc = song.S_PROC


def bake():
    from p3d.crowd import Crowd

    for name, kind, person, points in [
        ("pilgrim", "walk", "woman", 2100),
        ("king", "walk", "man", 3600),
        ("kneel", "kneel", "man", 3600),
    ]:
        path = work / (name + ".npz")
        if path.exists():
            continue
        c = Crowd(
            n=1,
            people={person: 1.0},
            kinds=(kind,),
            points=points,
            seed=31.0,
            mirror=False,
            scale=1.0,
        )
        proto = c.protos[0]
        proto.spec["garment"] = "robe"
        proto.spec["hair"] = "short" if person == "man" else "covered"
        proto.bake()
        verts, dt = proto.seg["loop"]
        # Stage then rename: the exists() check above would reuse a truncated cache forever.
        staged = path.with_suffix(".wip.npz")
        try:
            with staged.open("wb") as out:
                np.savez(
                    out, xyz=verts, dt=dt, size=proto.size, seed=proto.seed_pt, edge=proto.edge
                )
            staged.replace(path)
        finally:
            staged.unlink(missing_ok=True)
        print(name, verts.shape, flush=True)


if __name__ == "__main__":
    bake()
