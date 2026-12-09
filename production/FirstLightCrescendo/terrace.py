"""An open obsidian concert terrace with luminous inlaid orbits and a suspended spiral canopy."""

import numpy as np
from architecture import Architecture


def foundation():
    g = Architecture()
    stone = (0.028, 0.057, 0.13)
    pearl = (0.68, 0.69, 0.8)
    g.put("disc", [0, -0.44, 10.0], [41.0, 0.86, 43.0], stone, 10)
    for j in range(4):
        z = 4.35 - j * 1.30
        y = 0.60 + j * 0.55
        g.box([0, y / 2, z], [23.9 - j * 0.35, y, 1.52], stone, 10)
        g.box([0, y - 0.06, z + 0.76], [23.9 - j * 0.35, 0.047, 0.035], pearl, 11)
    return g


def canopy():
    r = np.random.default_rng(608)
    parts = []

    def send(x, y, z, kind, width):
        xyz = np.stack(np.broadcast_arrays(x, y, z), -1)
        xyz += r.normal(0, width, xyz.shape)
        n = len(xyz)
        parts.append(np.c_[xyz, np.full(n, kind), r.random((n, 3))])

    # Tapered luminous ribs rise from the outside of the orchestra and curve behind the choir.
    for side in (-1, 1):
        for k in range(8):
            u = r.uniform(0, 1, 1400)
            x = side * (19.0 + k * 0.33 - 14.0 * u + 1.3 * np.sin(np.pi * u))
            y = 0.18 + (9.6 + 0.6 * k) * np.sin(u * np.pi * 0.51)
            z = 15.0 - 29.0 * u - 1.15 * k
            send(x, y, z, float(k % 3), 0.039)
        for k in range(3):
            a = r.uniform(-np.pi, np.pi, 2300)
            send(20.50 * np.cos(a), -0.13 - 0.12 * k, 10.0 + 21.5 * np.sin(a), float(k), 0.026)
    return np.concatenate(parts).astype("f4")


def disk():
    out = []
    for i in range(120):
        a, b = 2 * np.pi * np.array([i, i + 1]) / 120
        x, z = 0.5 * np.cos([a, b]), 0.5 * np.sin([a, b])
        for ix, j, iy, n in [(0, 0, 1, 1), (1, 0, 1, 1), (0, 1, 1, 1)]:
            out.append([x[ix] if not j else 0, 0.5, z[ix] if not j else 0, 0, 1, 0])
        for ix, y in [(0, -0.5), (1, -0.5), (1, 0.5), (0, -0.5), (1, 0.5), (0, 0.5)]:
            out.append([x[ix], y, z[ix], 2 * x[ix], 0, 2 * z[ix]])
    return np.array(out, "f4")
