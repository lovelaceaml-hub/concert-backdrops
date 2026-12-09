"""Model the brass carriage, moving teams, ceremonial crowns and embroidered mantles."""

import numpy as np
from math import pi, sin, cos

gold = (0.89, 0.48, 0.10)
pale = (1.1, 0.84, 0.40)
pearl = (0.83, 0.88, 0.90)
wine = (0.38, 0.035, 0.11)
lapis = (0.055, 0.10, 0.39)
jade = (0.045, 0.42, 0.36)


def norm(v):
    return v / max(np.linalg.norm(v), 1e-8)


class Mesh:
    def __init__(self):
        self.v = []

    def triangle(self, a, b, c, color, part=0, shine=0.45):
        a, b, c = map(np.asarray, (a, b, c))
        n = norm(np.cross(b - a, c - a))
        self.v.extend([[*p, *n, *color, part, shine] for p in (a, b, c)])

    def rod(self, a, b, r, col, part=0, shine=0.8, n=7, r2=None):
        a, b = map(np.asarray, (a, b))
        axis = norm(b - a)
        ref = np.array([1.0, 0.0, 0.0]) if abs(axis[0]) < 0.8 else np.array([0.0, 0.0, 1.0])
        u = norm(np.cross(axis, ref))
        v = np.cross(axis, u)
        r2 = r if r2 is None else r2
        pts = [u * cos(2 * pi * i / n) + v * sin(2 * pi * i / n) for i in range(n + 1)]
        for p, q in zip(pts, pts[1:]):
            self.triangle(a + p * r, b + p * r2, b + q * r2, col, part, shine)
            self.triangle(a + p * r, b + q * r2, a + q * r, col, part, shine)

    def oval(self, at, sz, col, part=0, shine=0.4, lean=0, seg=12, rings=7):
        at = np.array(at)

        def pt(i, j):
            a = -pi / 2 + i * pi / rings
            b = j * 2 * pi / seg
            v = np.array([cos(a) * cos(b) * sz[0], sin(a) * sz[1], cos(a) * sin(b) * sz[2]])
            return (
                at
                + v * np.array([1, cos(lean), cos(lean)])
                + np.array([0, -v[2] * sin(lean), v[1] * sin(lean)])
            )

        for i in range(rings):
            for j in range(seg):
                a, b, c, d = pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)
                # Inverse-transpose the ellipsoid normals for smooth muscle and jewel highlights.
                for vertex in (a, b, c, a, c, d):
                    local = vertex - at
                    y = local[1] * cos(lean) + local[2] * sin(lean)
                    z = -local[1] * sin(lean) + local[2] * cos(lean)
                    nn = np.array([local[0], y, z]) / np.square(sz)
                    ny, nz = nn[1], nn[2]
                    nn[1] = ny * cos(lean) - nz * sin(lean)
                    nn[2] = ny * sin(lean) + nz * cos(lean)
                    self.v.append([*vertex, *norm(nn), *col, part, shine])

    def path(self, pts, r, col, part=0):
        for a, b in zip(pts, pts[1:]):
            self.rod(a, b, r, col, part)

    def wheel(self, x, z):
        off = np.array([x, 0.82, z])
        p = lambda r, a: off + [0, r * cos(a), r * sin(a)]
        k = 1 if z < 0 else 2
        for j in range(48):
            a = 2 * pi * j / 48
            b = 2 * pi * (j + 1) / 48
            self.rod(p(0.77, a), p(0.77, b), 0.065, gold, k, n=6)
        for j in range(14):
            a = j * 2 * pi / 14
            self.rod(off, p(0.765, a), 0.028, pale, k, r2=0.018)
        self.oval(off, (0.16, 0.16, 0.16), gold, k)

    def horse(self, x):
        ivory = (0.76, 0.70, 0.58)
        mane = (0.82, 0.60, 0.33)

        def p(y, z, dx=0):
            return (x + dx, y, z - 3.7)

        self.oval(p(1.58, 0), (0.36, 0.47, 0.86), ivory)
        self.oval(p(1.71, -0.49), (0.32, 0.52, 0.48), ivory)
        self.oval(p(2.12, -0.72), (0.23, 0.65, 0.31), ivory, lean=-0.48)
        self.oval(p(2.57, -1.02), (0.195, 0.25, 0.43), ivory, lean=-0.23)
        self.oval(p(2.45, -1.35), (0.145, 0.135, 0.195), (0.49, 0.37, 0.30))
        self.oval(p(1.73, 0.85), (0.13, 0.45, 0.18), mane, lean=0.45)
        for side in (-1, 1):
            self.rod(
                p(2.72, -0.88, 0.105 * side), p(2.99, -0.86, 0.16 * side), 0.075, ivory, r2=0.014
            )
            self.oval(p(2.63, -1.08, 0.17 * side), (0.034, 0.04, 0.052), (0.035, 0.017, 0.022))
            self.path(
                [
                    p(2.72, -0.84, 0.14 * side),
                    p(2.55, -1.1, 0.19 * side),
                    p(2.44, -1.35, 0.14 * side),
                ],
                0.022,
                gold,
            )
            self.path(
                [
                    p(2.43, -1.30, 0.15 * side),
                    p(1.99, -0.4, 0.28 * side),
                    p(1.84, 1.25, 0.37 * side),
                    (0.5 * side, 1.74, -0.8),
                ],
                0.016,
                gold,
            )
            for k, z in enumerate((-0.51, 0.54)):
                part = 3 + (k + (side > 0)) % 2
                self.rod(
                    p(1.42, z, 0.20 * side),
                    p(0.94, z + 0.10, 0.24 * side),
                    0.135,
                    ivory,
                    part,
                    r2=0.085,
                )
                self.rod(
                    p(0.94, z + 0.10, 0.24 * side),
                    p(0.44, z - 0.035, 0.25 * side),
                    0.078,
                    ivory,
                    part,
                    r2=0.048,
                )
                self.rod(
                    p(0.44, z - 0.035, 0.25 * side),
                    p(0.17, z + 0.01, 0.25 * side),
                    0.052,
                    ivory,
                    part,
                    r2=0.048,
                )
                self.oval(
                    p(0.135, z - 0.045, 0.25 * side), (0.087, 0.085, 0.12), (0.29, 0.23, 0.21), part
                )
        for j in range(12):
            self.oval(p(2.67 - 0.053 * j, -0.78 + 0.028 * j), (0.085, 0.095, 0.105), mane)
        self.oval(p(1.95, 0.13), (0.37, 0.15, 0.46), wine)
        self.rod(p(1.57, -0.29, -0.35), p(1.57, -0.29, 0.35), 0.04, gold)

    def carriage(self):
        for x in (-1.07, 1.07):
            for z in (-0.85, 0.85):
                self.wheel(x, z)
        for z in (-0.85, 0.85):
            self.rod((-1.09, 0.82, z), (1.09, 0.82, z), 0.088, gold)
        pts = []
        for j in range(64):
            a = j * 2 * pi / 64
            pts.append(np.array([0.96 * cos(a), 1.15, 1.38 * sin(a)]))
        for j, p in enumerate(pts):
            q = pts[(j + 1) % 64]
            h = 0.72 + 0.19 * sin(j * pi / 32)
            k = 0.72 + 0.19 * sin((j + 1) * pi / 32)
            self.triangle([0, 1.15, 0], p, q, lapis)
            self.triangle(p, q, q + [0, k, 0], wine)
            self.triangle(p, q + [0, k, 0], p + [0, h, 0], wine)
            self.rod(p, q, 0.057, gold)
            self.rod(p + [0, h, 0], q + [0, k, 0], 0.063, pale)
            if j % 4 == 0:
                self.rod(p, p + [0, h, 0], 0.032, gold)
                self.oval(p * 1.015 + [0, h * 0.5, 0], (0.065, 0.094, 0.065), jade)
        for x in (-0.72, 0.72):
            self.rod((x, 1.22, -0.7), (x * 0.93, 1.23, -3.5), 0.049, gold)
            for z in (-0.86, 0.86):
                self.rod((x, 1.16, z), (x, 3.32, z), 0.043, pale)
                self.oval((x, 3.35, z), (0.085, 0.15, 0.085), gold)
        for j in range(32):
            a, b = j * pi / 16, (j + 1) * pi / 16
            P = lambda t: np.array([1.15 * cos(t), 3.39, 1.53 * sin(t)])
            self.triangle(P(a), [0, 3.96, 0], P(b), wine if j % 4 < 2 else (0.48, 0.09, 0.14))
            self.rod(P(a), P(b), 0.048, pale)
            if j % 4 == 0:
                self.rod(P(a), [0, 3.96, 0], 0.025, gold)
            self.rod(P(a), P(a) + [0, -(0.13 + 0.10 * (j % 2)), 0], 0.023, gold, r2=0.005)
        self.oval((0, 4.03, 0), (0.12, 0.17, 0.12), pale)
        self.horse(-0.62)
        self.horse(0.62)

    def regalia(self):
        # A scalloped, lined train swings from the shoulders. Gold embroidery follows its edge.
        for j in range(22):
            a = j / 22
            b = (j + 1) / 22

            def pt(v, h):
                return np.array(
                    [
                        (v - 0.5) * (1.22 - 0.55 * h),
                        (1.42 * h + 0.09 * (1 - h)),
                        0.14 + 1.17 * (1 - h) ** 1.3 + 0.075 * sin(6 * pi * v) * (1 - h),
                    ]
                )

            for k in range(7):
                h = k / 7
                l = (k + 1) / 7
                col = (
                    gold
                    if k == 0 or j in (0, 21)
                    else (wine if j % 5 < 3 else (0.28, 0.018, 0.065))
                )
                self.triangle(pt(a, h), pt(a, l), pt(b, l), col, 5)
                self.triangle(pt(a, h), pt(b, l), pt(b, h), col, 5)
            if j % 3 == 0:
                self.path([pt(a, 0.14), pt(a + 0.025, 0.25), pt(a, 0.39)], 0.016, pale, 5)
        for j in range(30):
            a = j * pi / 15
            b = (j + 1) * pi / 15
            p = lambda t, h, r: np.array([r * cos(t), 1.70 + h, r * sin(t) - 0.015])
            self.rod(p(a, 0, 0.162), p(b, 0, 0.162), 0.039, gold, 6)
            self.rod(p(a, 0.068, 0.173), p(b, 0.068, 0.173), 0.021, pale, 6)
            if j % 3 == 0:
                self.triangle(
                    p(a - 0.15, 0.04, 0.17), p(a, 0.27, 0.195), p(a + 0.15, 0.04, 0.17), pale, 6
                )
                self.oval(
                    p(a, 0.13, 0.178),
                    (0.032, 0.043, 0.032),
                    jade if j % 2 else (0.8, 0.065, 0.11),
                    6,
                )
        self.rod((0.39, 0.36, -0.08), (0.41, 1.75, -0.15), 0.028, gold, 6)
        self.oval((0.41, 1.83, -0.15), (0.083, 0.11, 0.08), pale, 6)
