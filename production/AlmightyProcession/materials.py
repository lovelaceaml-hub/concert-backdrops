"""Build the animated cast surfaces and art assets used by the procession inserts."""

import numpy as np
from source import song, work
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp
from scipy.spatial import Delaunay
from PIL import Image

codes = "kr us br ph in gb jp fr it ca de ar ng co nl es gh pe mx".split()


def flag(code):
    svg = work / (code + ".svg")
    png = work / (code + ".png")
    if not png.exists():
        sp.run(
            [
                "curl",
                "-fsSL",
                "--retry",
                "2",
                "--max-time",
                "20",
                f"https://cdn.jsdelivr.net/npm/flag-icons@7.3.2/flags/4x3/{code}.svg",
                "-o",
                str(svg),
            ],
            check=True,
        )
        sp.run(
            ["sips", "-s", "format", "png", str(svg), "--out", str(png)],
            stdout=sp.DEVNULL,
            check=True,
        )
    return np.asarray(Image.open(png).convert("RGB").resize((256, 192), Image.Resampling.LANCZOS))


def shell(tag, sparse=False):
    a = np.load(work / (tag + ".npz"))["xyz"]
    rng = np.random.default_rng(1267)
    P = a[0]
    idx = rng.choice(len(P), min(440 if sparse else 1450, len(P)), replace=False)
    Q = P[idx].astype("f8")
    tet = Delaunay(Q, qhull_options="QJ").simplices
    A = Q[tet]
    edges = A[:, 1:] - A[:, :1]
    det = np.abs(np.linalg.det(edges))
    tet = tet[det > 1e-9]
    edges = edges[det > 1e-9]
    cen = np.linalg.solve(2 * edges, np.sum(edges * edges, axis=2)[:, :, None]).squeeze(-1)
    valid = np.linalg.norm(cen, axis=1) < (0.20 if sparse else 0.14)
    tri = np.sort(
        np.concatenate(
            [tet[valid][:, [a, b, c]] for a, b, c in [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)]]
        ),
        axis=1,
    )
    faces, count = np.unique(tri, axis=0, return_counts=True)
    faces = idx[faces[count == 1]]
    # Drop triangles spanning limbs as their independently rigged positions separate through a stride.
    motion = a[::3, faces]
    maxlen = max(0.42 if sparse else 0.34, 0.38 if tag == "kneel" else 0.0)
    keep = (
        (np.linalg.norm(motion[:, :, 0] - motion[:, :, 1], axis=-1).max(0) < maxlen)
        & (np.linalg.norm(motion[:, :, 1] - motion[:, :, 2], axis=-1).max(0) < maxlen)
        & (np.linalg.norm(motion[:, :, 2] - motion[:, :, 0], axis=-1).max(0) < maxlen)
    )
    np.save(work / (tag + ("-low" if sparse else "") + "-shell.npy"), faces[keep].astype("i4"))


def city():
    rng = np.random.default_rng(124)
    pts = []
    cols = []
    sizes = []

    def put(p, col, size):
        pts.append(p)
        cols.append(np.broadcast_to(col, p.shape))
        sizes.append(np.broadcast_to(size, (len(p),)))

    for group in song.S_CHURCH._church()[:2]:
        for item in group:
            a = np.asarray(item["pos"])
            n = len(a)
            c = np.broadcast_to(np.asarray(item["color"]), (n, 3))
            b = np.asarray(item.get("pos2", a))
            for f in [0.05, 0.33, 0.66, 0.95]:
                p = (
                    a + (b - a) * f - np.array([0, song.S_CHURCH.CH_Y0, song.FACADE_Z])
                ) * 0.195 + [0, 11.4, -74]
                put(p, c * 0.85 + 0.025, 0.063)
    for j in range(6):
        angle = np.linspace(0, 2 * np.pi, 1650)
        r = 31 - 4.35 * j
        Y = 1.82 * j
        put(
            np.c_[r * np.cos(angle), np.full(len(angle), Y), -75 + 0.52 * r * np.sin(angle)],
            np.array([0.74, 0.42, 0.19]) * 0.52,
            0.074,
        )
        angle = rng.uniform(0, 2 * np.pi, 1700)
        put(
            np.c_[
                r * np.cos(angle),
                Y + rng.uniform(0, 1.5, len(angle)),
                -75 + 0.52 * r * np.sin(angle),
            ],
            rng.uniform(0.16, 0.56, (len(angle), 1)) * [0.77, 0.84, 1.0],
            0.085,
        )
    P = np.vstack(pts)
    np.save(
        work / "zion.npy",
        np.c_[P, np.vstack(cols), np.concatenate(sizes), rng.uniform(0, 0.64, len(P))].astype("f4"),
    )


if __name__ == "__main__":
    with ThreadPoolExecutor(5) as pool:
        np.save(work / "standards.npy", np.stack(list(pool.map(flag, codes))))
    for name in ("pilgrim", "king", "kneel"):
        shell(name)
    shell("pilgrim", True)
    city()
