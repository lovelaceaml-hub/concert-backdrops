"""Directional gait atlas sampled from the animated Song 11 pilgrims and crowned kings."""

from pathlib import Path
import sys
import numpy as np
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geometry import cast
from royal import Mesh

work = Path("/private/tmp/s11-tides")
angles = 12
levels = 3
side = 96
extent = 3.0
body_origin = 0.96


def regalia(rng):
    mesh = Mesh()
    mesh.regalia()
    vertices = np.asarray(mesh.v, "f4").reshape(-1, 3, 11)
    faces = vertices[:, :, :3]
    area = np.linalg.norm(np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]), axis=1)
    weight = area.astype("f8") * np.where(vertices[:, 0, 9] == 6, 3.0, 1.0)
    j = rng.choice(len(faces), 5800, p=weight / weight.sum())
    u = rng.random((len(j), 1)) ** 0.5
    v = rng.random((len(j), 1))
    p = (1 - u) * faces[j, 0] + u * (1 - v) * faces[j, 1] + u * v * faces[j, 2]
    return p, vertices[j, 0, 6:9], vertices[j, 0, 9]


def bake(tag):
    data = np.load(cast / (tag + ".npz"))
    xyz = data["xyz"].copy()
    xyz[:, :, [0, 2]] *= -1
    rng = np.random.default_rng(2182)
    grain = np.asarray(data["seed"]).reshape(-1)
    energy = 0.22 + 0.70 * grain**4 + 0.34 * np.asarray(data["edge"]).reshape(-1)
    base = (
        np.ones((len(grain), 3)) if tag == "pilgrim" else np.tile([1, 0.78, 0.46], (len(grain), 1))
    )
    shades = base * energy[:, None]
    if tag == "king":
        props, col, parts = regalia(rng)
        prop_light = (0.17 + 0.55 * rng.random(len(col)) ** 2)[:, None]
        prop_col = col * (0.7 + 1.2 * (parts == 6)[:, None]) + 0.08
        shades = np.vstack([shades, prop_col * prop_light])
    atlas = []
    for elev in np.radians([0, 24, 50]):
        for az in np.arange(angles) * 2 * np.pi / angles:
            eye = np.array([np.sin(az) * np.cos(elev), np.sin(elev), np.cos(az) * np.cos(elev)])
            right = np.array([np.cos(az), 0, -np.sin(az)])
            up = np.cross(eye, right)
            for i, body in enumerate(xyz):
                points = body
                if tag == "king":
                    accessory = props.copy()
                    train = parts == 5
                    accessory[train, 0] += (
                        0.064
                        * accessory[train, 2]
                        * np.sin(i * 2 * np.pi / len(xyz) + accessory[train, 2] * 2.4)
                    )
                    accessory[~train, 1] += np.percentile(body[:, 1], 99.65) - 1.68
                    points = np.vstack([body, accessory])
                q = points - [0, body_origin, 0]
                uv = (0.5 + np.column_stack((q @ right, q @ up)) / extent) * (side - 1)
                x, y = np.clip(uv.T, 0, side - 1.001)
                ix, iy = x.astype(int), y.astype(int)
                depth = q @ eye
                weight = (0.70 + 0.27 * np.tanh(depth * 4))[:, None]
                vals = shades * weight
                dst = np.zeros((side * side, 3), "f4")
                for dx, dy in [(0, 0), (1, 0), (0, 1), (1, 1)]:
                    a = (1 - abs(ix + dx - x)) * (1 - abs(iy + dy - y))
                    key = (iy + dy) * side + ix + dx
                    for k in range(3):
                        dst[:, k] += np.bincount(key, weights=vals[:, k] * a, minlength=side * side)
                dst = dst.reshape(side, side, 3)
                glow = gaussian_filter(dst, (1.05, 1.05, 0))
                spec = np.maximum(dst - 0.30, 0)
                light = 1 - np.exp(-(0.62 * dst + 0.20 * glow + 0.38 * spec))
                alpha = 1 - np.exp(-(0.63 * dst.max(2) + 0.26 * glow.max(2)))
                atlas.append((np.clip(np.dstack((light, alpha)), 0, 1) * 255 + 0.5).astype("u1"))
    np.save(work / (tag + "-gait.npy"), np.asarray(atlas))


if __name__ == "__main__":
    work.mkdir(exist_ok=True)
    for tag in ("pilgrim", "king"):
        bake(tag)
