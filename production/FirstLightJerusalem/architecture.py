"""Instanced concert terrace and seating, in the original conductor’s world coordinates."""

import numpy as np
from math import pi, sin, cos
from collections import defaultdict


def unit(a):
    a = np.asarray(a)
    return a / max(1e-9, np.linalg.norm(a))


def yaw(a):
    return np.array([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])


def meshes():
    def lathe(rings, facets, smooth=False):
        out = []
        for (r0, y0), (r1, y1) in zip(rings, rings[1:]):
            for j in range(facets):
                face = []
                for k, y, r in [(j, y0, r0), (j + 1, y0, r0), (j + 1, y1, r1), (j, y1, r1)]:
                    a = 2 * pi * k / facets + (pi / 4 if facets == 4 else 0)
                    face.append(np.array([r * cos(a), y, r * sin(a)]))
                nor = (
                    unit(np.cross(face[3] - face[0], face[1] - face[0]))
                    if r0 * r1 > 1.0e-8
                    else np.array([0.0, -1.0 if r0 == 0 else 1.0, 0.0])
                )
                for k in (0, 1, 2, 0, 2, 3):
                    p = face[k]
                    n = unit(p) if smooth else nor
                    out.append([*p, *n])
        return np.array(out, "f4")

    boxes = lathe([(0, -0.5), (0.7071, -0.5), (0.7071, 0.5), (0, 0.5)], 4)
    arch = []
    prof = (
        [(-0.5, 0), (-0.5, 0.48)]
        + [(0.5 * cos(pi - j * pi / 36), 0.48 + 0.52 * sin(j * pi / 36)) for j in range(1, 37)]
        + [(0.5, 0)]
    )
    for i in range(len(prof) - 1):
        a, b = np.array(prof[i]), np.array(prof[i + 1])
        dx, dy = unit(b - a)
        nn = np.array([-dy, dx])
        rings = []
        for t, xy in enumerate([a, b]):
            prev = np.array(prof[max(0, i + t - 1)])
            nxt = np.array(prof[min(len(prof) - 1, i + t + 1)])
            dx, dy = unit(nxt - prev)
            nn = np.array([-dy, dx])
            rings.append(
                [
                    (
                        np.array(
                            [
                                *(xy + nn * 0.102 * cos(k * 2 * pi / 16)),
                                0.185 * sin(k * 2 * pi / 16),
                            ]
                        ),
                        np.array([*(nn * cos(k * 2 * pi / 16)), sin(k * 2 * pi / 16)]),
                    )
                    for k in range(16)
                ]
            )
        for k in range(16):
            for row, col in [
                (0, k),
                (1, k),
                (1, (k + 1) % 16),
                (0, k),
                (1, (k + 1) % 16),
                (0, (k + 1) % 16),
            ]:
                pt, n = rings[row][col]
                arch.append([*pt, *n])
    return {
        "box": boxes,
        "round": lathe(
            [(0.5 * cos(a), 0.5 * sin(a)) for a in np.linspace(-pi / 2, pi / 2, 15)], 24, True
        ),
        "tower": lathe(
            [
                (0, -0.5),
                (0.46, -0.5),
                (0.50, -0.42),
                (0.46, 0.29),
                (0.37, 0.39),
                (0.23, 0.46),
                (0, 0.5),
            ],
            8,
        ),
        "spire": lathe([(0, -0.5), (0.45, -0.5), (0.50, -0.32), (0.29, 0.17), (0, 0.5)], 8),
        "column": lathe(
            [
                (0, -0.5),
                (0.50, -0.5),
                (0.50, -0.46),
                (0.38, -0.44),
                (0.33, 0.40),
                (0.48, 0.45),
                (0.48, 0.5),
                (0, 0.5),
            ],
            16,
        ),
        "arch": np.array(arch, "f4"),
    }


pale = (1.0, 0.86, 0.57)


class Architecture:
    def __init__(self):
        self.parts = defaultdict(list)
        self.shift = np.zeros(3)
        self.rot = np.eye(3)

    def put(self, key, xyz, size, color, mat, rotation=None):
        basis = self.rot @ (np.eye(3) if rotation is None else rotation) @ np.diag(size)
        xyz = self.shift + self.rot @ xyz
        self.parts[key].append(np.r_[np.c_[basis, xyz].ravel(), color, mat])

    def box(self, xyz, size, col, mat=1):
        self.put("box", xyz, size, col, mat)

    def rod(self, a, b, r, col, mat):
        a, b = np.array(a), np.array(b)
        v = unit(b - a)
        u = unit(np.cross(v, [0, 0, 1] if abs(v[2]) < 0.95 else [1, 0, 0]))
        rot = np.stack([u, v, np.cross(u, v)], 1)
        self.put("column", (a + b) / 2, [r, np.linalg.norm(b - a), r], col, mat, rot)


def hall():
    g = Architecture()
    wood = (0.32, 0.145, 0.062)
    brass = (0.66, 0.42, 0.18)
    blue = (0.066, 0.105, 0.15)
    # A sprung wood floor, four choir tiers, and individual low orchestral risers.
    g.box([0, -0.43, 12.4], [42.0, 0.82, 39.0], wood, 8)
    for k in range(4):
        z = 4.35 - 1.3 * k
        y = 0.6 + 0.55 * k
        g.box([0, y / 2, z], [24.8 - k * 0.44, y, 1.54], wood, 8)
        g.box([0, y - 0.08, z + 0.78], [24.8 - k * 0.44, 0.055, 0.042], brass, 2)
    for side in [-1, 1]:
        for j in range(9):
            z = -5.0 + j * 4.0
            x = side * (17.2 + 0.02 * j * j)
            g.box([x, 2.86, z], [0.62, 5.72, 3.72], blue, 1)
            for m in [-1.38, -0.79, 0, 0.79, 1.38]:
                g.put("column", [x - side * 0.34, 3.12, z + m], [0.14, 6.24, 0.14], brass, 2)
            g.put("column", [x, 8.0, z], [0.62, 16.0, 0.62], (0.58, 0.43, 0.31), 1)
            g.rod([x, 15.8, z], [side * 9.5, 18.4, z], 0.42, brass, 2)
            g.rod([side * 9.5, 18.4, z], [0, 19.2, z], 0.22, brass, 2)
            if j % 2 == 0:
                g.put("round", [x - side * 0.45, 6.15, z], [0.34, 0.67, 0.34], (1.0, 0.68, 0.32), 6)
        for xx in [12.9, 15.2]:
            g.box([side * xx, -0.008, 11.0], [0.07, 0.06, 36.0], brass, 2)
    # Curved acoustic shell, open above the brass rails onto the stars.
    for j in range(21):
        theta = (j - 10) * 0.072
        x = 20 * sin(theta)
        z = -6.7 + 14 * (1 - cos(theta))
        h = 4.6 + 2.0 * (1 - cos(2 * theta))
        rot = yaw(-theta)
        g.put("box", [x, h / 2, z], [1.34, h, 0.40], (0.14, 0.105, 0.12), 8, rot)
        for k in [-0.53, 0.53]:
            g.rod([x + k, 0, z + 0.23], [x + k, h + 0.24, z + 0.23], 0.08, brass, 2)
        if j % 2 == 0:
            g.put("round", [x, h + 0.26, z], [0.24, 0.29, 0.24], pale, 6)
    # Brass footlights and thin recessed inlays lead the eye to the conductor.
    for x in np.linspace(-17, 17, 37):
        g.put(
            "round",
            [x, 0.025, 28.8 - (x / 17.0) ** 2 * 1.7],
            [0.19, 0.07, 0.19],
            (1.0, 0.63, 0.26),
            6,
        )
    return g
