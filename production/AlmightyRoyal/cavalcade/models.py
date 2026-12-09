"""Bake stage-space surfaces from the production cast and the four-in-hand horse asset."""

from pathlib import Path
import numpy as np
from scipy.spatial import Delaunay
from starlight import Car
from horse_walk import Gait
from royal import Mesh
from geometry import cast

work = Path("/private/tmp/s11-cavalcade")


def cluster(poses, tri, step, parts):
    keys = np.c_[np.round(poses[0] / step), parts]
    _, first, ids = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    short = ids[tri]
    good = (
        (short[:, 0] != short[:, 1]) & (short[:, 1] != short[:, 2]) & (short[:, 0] != short[:, 2])
    )
    short = short[good]
    _, order = np.unique(np.sort(short, axis=1), axis=0, return_index=True)
    return poses[:, first, :], short[order], first


def shell(points, r):
    t = Delaunay(points)
    p = points[t.simplices].astype("f8")
    d = p[:, 1:] - p[:, :1]
    ok = np.abs(np.linalg.det(d)) > 1e-11
    rad = np.full(len(d), 100.0)
    rad[ok] = np.linalg.norm(
        np.linalg.solve(2 * d[ok], (d[ok] ** 2).sum(2)[..., None])[:, :, 0], axis=1
    )
    inside = rad < r
    near = t.neighbors
    faces = []
    for i in range(4):
        mask = inside & ((near[:, i] < 0) | ~inside[np.maximum(near[:, i], 0)])
        f = np.delete(t.simplices[mask], i, axis=1)
        v = points[f]
        dot = (
            np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
            * (points[t.simplices[mask, i]] - v[:, 0])
        ).sum(1)
        f[dot > 0] = f[dot > 0, ::-1]
        faces.append(f)
    return np.concatenate(faces)


def save(name, poses, tri, attrs):
    frames = []
    for p in poses:
        a, b, c = p[tri].transpose(1, 0, 2)
        n = np.zeros_like(p)
        fn = np.cross(b - a, c - a)
        for column in tri.T:
            np.add.at(n, column, fn)
        n /= np.maximum(1e-6, np.linalg.norm(n, axis=1, keepdims=True))
        frames.append(n)
    np.savez(
        work / (name + ".npz"),
        p=poses.astype("f4"),
        n=np.array(frames, "f4"),
        tri=tri.astype("i4"),
        attr=attrs.astype("f4"),
    )


def cast_mesh(tag):
    from p3d.crowd import Crowd

    if tag == "escort":
        c = Crowd(
            n=1,
            people={"man": 1.0},
            kinds=("walk",),
            points=4000,
            seed=31.0,
            mirror=False,
            scale=1.0,
        )
        proto = c.protos[0]
        proto.spec.update(garment="tunic", hair="short")
        proto.bake()
        poses = proto.seg["loop"][0].copy()
    else:
        poses = np.load(cast / (tag + ".npz"))["xyz"].copy()
    poses[:, :, [0, 2]] *= -1
    tri = shell(poses[0], 0.108)
    for name, step in [("near", 0.033), ("mid", 0.080), ("far", 0.148)]:
        p, f, idx = cluster(poses, tri, step, np.zeros(len(poses[0])))
        attrs = np.ones((len(idx), 4))
        attrs[:, 3] = 0
        save(tag + name, p, f, attrs)


def objects():
    for tag, m in [("coach", Car()), ("regalia", Mesh())]:
        if tag == "coach":
            m.build()
        else:
            m.regalia()
        a = np.array(m.v, "f4")
        palette, keys = np.unique(np.round(a[:, 6:10], 3), axis=0, return_inverse=True)
        for tier, step in [("near", 0.036), ("mid", 0.095)]:
            p, tri, i = cluster(a[None, :, :3], np.arange(len(a)).reshape(-1, 3), step, keys)
            save(tag + tier, p, tri, a[i, 6:10])
    g = Gait()
    pos = g.xyz[0]
    attrs = np.ones((len(pos), 4), "f4")
    attrs[:, :3] = [0.68, 0.81, 0.94]
    attrs[:, 3] = 0
    attrs[pos[:, 1] < 0.27, :3] = [0.49, 0.56, 0.71]
    for tier, step in [("near", 0.038), ("mid", 0.095)]:
        p, f, i = cluster(g.xyz, g.walk["tri"], step, np.zeros(len(pos)))
        save("horse" + tier, p, f, attrs[i])


def build():
    work.mkdir(exist_ok=True)
    for tag in ("king", "pilgrim", "escort"):
        cast_mesh(tag)
    objects()
