"""Sculpted state chariot with swept wing panels, open throne, four greys and heraldic textiles."""

from math import sin, cos, pi
import numpy as np
from royal import Mesh, pale, gold, pearl, jade

bronze = (0.45, 0.22, 0.07)
velvet = (0.39, 0.040, 0.14)
enamel = (0.040, 0.19, 0.31)
ivory = (0.91, 0.79, 0.60)


class StateChariot(Mesh):
    def ribbon(self, pts, radius, color, part=0):
        self.path([np.array(p) for p in pts], radius, color, part)

    def wreath_wheel(self, x, z):
        o = np.array([x, 0.98, z])
        k = 1 if z < 0 else 2

        def pt(r, a, side=0):
            return o + [side, r * cos(a), r * sin(a)]

        sign = np.sign(x)
        for r, width, color in [
            (0.90, 0.078, bronze),
            (0.952, 0.041, pale),
            (0.813, 0.026, gold),
            (0.32, 0.04, pale),
        ]:
            self.ribbon([pt(r, j * pi / 36) for j in range(73)], width, color, k)
        for j in range(16):
            a = j * pi / 8
            self.ribbon(
                [pt(0.15, a), pt(0.42, a + 0.095), pt(0.65, a + 0.085), pt(0.85, a + 0.025)],
                0.040,
                pale,
                k,
            )
            if j % 2 == 0:
                self.oval(pt(0.68, a + 0.08, 0.038 * sign), (0.052, 0.06, 0.06), jade, k)
        self.oval(o, (0.21, 0.23, 0.23), pale, k)
        self.oval(o + [sign * 0.163, 0, 0], (0.095, 0.13, 0.13), enamel, k)

    def wing(self, side):
        # Each side rises toward the back in overlapping gilt feathers over a deep blue enamel hull.
        def sidewall(u, v):
            z = -1.46 + 3.08 * u
            bottom = 1.05 + 0.30 * (2 * u - 1) ** 2
            crest = 1.94 + 0.91 * u * u + 0.17 * cos(2 * pi * u)
            return np.array(
                [side * (0.92 + 0.34 * v + 0.11 * sin(pi * u)), bottom + (crest - bottom) * v, z]
            )

        for j in range(36):
            a, b = j / 36, (j + 1) / 36
            L, R, T, Q = sidewall(a, 0), sidewall(b, 0), sidewall(a, 1), sidewall(b, 1)
            self.triangle(L, R, Q, enamel)
            self.triangle(L, Q, T, enamel)
            self.rod(T, Q, 0.047, pale)
            self.rod(L, R, 0.06, gold)
        for j in range(13):
            u = j / 13
            A = sidewall(0.03 + u * 0.84, 0.13)
            T = sidewall(min(0.99, u * 0.84 + 0.18), 0.93)
            A[0] += side * 0.08
            T[0] += side * 0.07
            C = (T + A) / 2 + np.array([side * 0.055, 0.084, 0])
            v = np.array([0, 0.12, -0.065])
            self.triangle(A, C - v, T, gold)
            self.triangle(A, T, C + v, pale)
            self.rod(A, T, 0.015, bronze)
        for j in range(9):
            p = sidewall((j + 0.5) / 9, 0.47)
            p[0] += side * 0.118
            self.oval(p, (0.037, 0.062, 0.056), jade if j % 2 else (0.62, 0.11, 0.23))

    def royal_horse(self, x, depth, lead):
        before = len(self.v)
        self.horse(x)
        # Velvet caparisons with shaped hems, gold tassels, silver headpieces and upright feather plumes.
        for side in [-1, 1]:

            def drape(u, v):
                hem = 0.67 + 0.15 * cos(u * pi * 3) ** 2
                return (
                    x + side * (0.345 + 0.095 * sin(v * pi) + 0.06 * v),
                    1.87 - v * hem,
                    -4.08 + 1.05 * u,
                )

            for j in range(12):
                u, v = j / 12, (j + 1) / 12
                A, B, C, D = drape(u, 0), drape(v, 0), drape(v, 1), drape(u, 1)
                self.triangle(A, B, C, velvet if lead else enamel)
                self.triangle(A, C, D, velvet if lead else enamel)
                self.rod(C, D, 0.025, pale)
                if j % 3 == 1:
                    self.rod(C, (C[0], C[1] - 0.13, C[2]), 0.022, gold, r2=0.01)
            q = np.array([x + side * 0.46, 1.52, -3.58])
            for ang in range(4):
                a = ang * pi / 2
                self.oval(q + [0, 0.074 * cos(a), 0.074 * sin(a)], (0.018, 0.064, 0.04), gold)
            self.oval(q, (0.025, 0.047, 0.047), jade)
            self.ribbon(
                [
                    (x + side * 0.23, 2.43, -4.90),
                    (x + side * 0.32, 2.15, -4.52),
                    (x + side * 0.38, 1.66, -4.13),
                ],
                0.029,
                pale,
            )
        self.rod((x, 2.74, -4.68), (x, 3.08, -4.65), 0.037, gold, r2=0.021)
        for j in range(6):
            self.oval(
                (x + 0.018 * j, 2.98 + 0.043 * j, -4.65 + 0.073 * j),
                (0.060 - 0.006 * j, 0.115, 0.060),
                pearl if lead else pale,
                lean=0.69,
            )
        for row in self.v[before:]:
            row[2] += depth

    def sovereign(self):
        # The royal portrait is modelled in the seat, a full head above the fan back.
        skin = (0.72, 0.47, 0.30)
        hair = (0.20, 0.102, 0.055)
        for sign in [-1, 1]:
            self.oval((sign * 0.25, 1.77, 0.20), (0.25, 0.24, 0.49), velvet)
            self.oval((sign * 0.25, 1.52, -0.13), (0.17, 0.33, 0.15), enamel)
            self.oval((sign * 0.25, 1.24, -0.26), (0.18, 0.115, 0.26), gold)
        self.oval((0, 2.29, 0.54), (0.52, 0.65, 0.38), velvet)
        self.oval((0, 2.68, 0.53), (0.67, 0.19, 0.38), ivory)
        for i in range(25):
            a = pi + pi * i / 24
            self.oval(
                (0.63 * cos(a), 2.67 - 0.07 * sin(-a), 0.53 + 0.32 * sin(a)),
                (0.057, 0.090, 0.058),
                pearl,
            )
        for sign in [-1, 1]:
            self.ribbon(
                [(sign * 0.51, 2.63, 0.49), (sign * 0.56, 2.30, 0.27), (sign * 0.44, 2.43, 0.05)],
                0.155,
                velvet,
            )
            self.oval((sign * 0.44, 2.42, 0.015), (0.105, 0.108, 0.115), skin)
            self.ribbon(
                [(sign * 0.31, 2.80, 0.33), (sign * 0.18, 2.49, 0.18), (0, 2.37, 0.17)], 0.040, gold
            )
        self.oval((0, 2.38, 0.13), (0.105, 0.12, 0.055), jade)
        self.oval((0, 3.07, 0.50), (0.235, 0.291, 0.22), skin)
        self.oval((0, 3.20, 0.57), (0.24, 0.19, 0.22), hair)
        self.oval((0, 3.035, 0.284), (0.056, 0.072, 0.073), skin)
        self.oval((0, 2.937, 0.344), (0.16, 0.132, 0.108), hair)
        for sign in [-1, 1]:
            self.oval((sign * 0.089, 3.11, 0.302), (0.023, 0.014, 0.022), hair)
        # Eight open crown points, garnets, pearl tips and crossing arches.
        for j in range(32):
            a, b = j * pi / 16, (j + 1) * pi / 16

            def gem(t, h, r):
                return np.array([r * cos(t), 3.30 + h, 0.50 + r * sin(t)])

            self.rod(gem(a, 0, 0.254), gem(b, 0, 0.254), 0.043, gold)
            if j % 4 == 0:
                self.triangle(
                    gem(a - 0.28, 0.018, 0.25), gem(a, 0.26, 0.30), gem(a + 0.28, 0.018, 0.25), pale
                )
                self.oval(gem(a, 0.248, 0.29), (0.035, 0.046, 0.035), pearl)
                self.oval(gem(a, 0.068, 0.261), (0.040, 0.044, 0.034), (0.67, 0.055, 0.12))
        for a in (0, pi / 2):
            self.ribbon(
                [
                    (cos(a) * 0.250 * cos(t), 3.34 + 0.29 * sin(t), 0.5 + sin(a) * 0.250 * cos(t))
                    for t in np.linspace(0, pi, 11)
                ],
                0.018,
                gold,
            )
        self.oval((0, 3.66, 0.5), (0.050, 0.073, 0.050), pale)
        self.rod((-0.45, 2.08, -0.01), (-0.55, 3.23, -0.07), 0.033, pale)
        self.oval((-0.55, 3.28, -0.07), (0.076, 0.12, 0.076), jade)
        self.oval((0.44, 2.57, -0.035), (0.146, 0.145, 0.143), gold)

    def carriage(self):
        for x in [-1.30, 1.30]:
            # One ceremonial wheel per side keeps the long wing profile legible in silhouette.
            self.wreath_wheel(x, 0.68)
            self.wing(np.sign(x))
        self.rod((-1.40, 0.98, 0.68), (1.40, 0.98, 0.68), 0.12, bronze)
        for side in [-1, 1]:
            self.ribbon(
                [
                    (side * 1.20, 1.36, 1.38),
                    (side * 0.93, 1.26, 0.44),
                    (side * 0.86, 1.30, -1.42),
                    (side * 0.56, 1.27, -3.21),
                    (side * 0.58, 1.42, -6.17),
                ],
                0.067,
                gold,
            )
            self.rod((side * 1.03, 1.08, -1.12), (side * 1.03, 1.08, 1.45), 0.09, gold)
        self.oval((0, 1.30, 0.05), (1.16, 0.22, 1.61), bronze)
        self.oval((0, 1.61, 0.53), (0.71, 0.31, 0.75), velvet)
        # A scalloped fan throne with alternating enamel panels, raised gold rays and pearl finials.
        hub = np.array([0, 1.72, 1.30])

        def fan(a):
            return np.array(
                [1.01 * cos(a), 2.47 + 0.96 * sin(a) + 0.075 * cos(10 * a), 1.37 + 0.085 * sin(a)]
            )

        for j in range(40):
            a, b = j * pi / 40, (j + 1) * pi / 40
            self.triangle(hub, fan(a), fan(b), velvet if j // 4 % 2 else (0.28, 0.045, 0.19))
            self.rod(fan(a), fan(b), 0.050, pale)
            if j % 4 == 0:
                self.rod(hub, fan(a), 0.022, gold)
                self.oval(fan(a), (0.063, 0.083, 0.061), pearl)
        for side in [-1, 1]:
            # Curved staffs hold split silk standards just behind the seated sovereign.
            x = side * 0.97
            self.ribbon([(x, 1.53, 1.25), (x, 2.68, 1.35), (side * 1.20, 3.72, 1.30)], 0.037, gold)
            p = np.array([side * 1.20, 3.72, 1.30])
            self.oval(p, (0.083, 0.13, 0.085), pale)
            for j in range(13):

                def silk(u, v):
                    h = 0.64 + 0.22 * sin(1.5 * pi * u) ** 2
                    return p + np.array(
                        [side * 0.19 * u + 0.045 * sin(u * 5), -0.10 + u * 0.05 - v * h, 0.86 * u]
                    )

                a, b = j / 13, (j + 1) / 13
                A, B, C, D = silk(a, 0), silk(b, 0), silk(b, 1), silk(a, 1)
                self.triangle(A, B, C, velvet if side < 0 else enamel)
                self.triangle(A, C, D, velvet if side < 0 else enamel)
                self.rod(C, D, 0.02, pale)
            self.rod((side * 0.64, 1.71, 0.39), (side * 0.70, 2.25, 0.22), 0.080, gold)
            self.oval((side * 0.70, 2.24, 0.22), (0.14, 0.13, 0.17), pale)
        self.sovereign()
        for depth in [0.0, -2.48]:
            for side in [-1, 1]:
                self.royal_horse(side * (0.66 if depth == 0 else 0.73), depth, depth < 0)
