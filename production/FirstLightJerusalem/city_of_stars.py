"""A city drawn in light. Every course, arch, terrace and leaf is a collection of stars."""

import numpy as np
from math import pi

R = np.random.default_rng(42122)


def river(z):
    return 1.65 * np.sin(np.asarray(z) * 0.094) + 0.00094 * (np.asarray(z) + 6.0) ** 2 - 0.36


def make_city():
    cloud = []

    def put(x, y, z, kind, spread=0.035):
        x, y, z = np.broadcast_arrays(x, y, z)
        p = np.stack((x, y, z), -1).reshape(-1, 3)
        n = len(p)
        p += R.normal(0.0, spread, (n, 3))
        seeds = R.random((n, 3))
        cloud.append(np.c_[p, np.full(n, kind), seeds])

    def line(a, b, density=8, kind=0, w=0.036):
        a, b = np.array(a), np.array(b)
        t = R.random(max(3, int(np.linalg.norm(a - b) * density)))
        p = a + (b - a) * t[:, None]
        put(*p.T, kind, w)

    def ring(x, y, z, rx, rz, kind, density=14):
        t = R.random(int(pi * (rx + rz) * density)) * 2 * pi
        put(x + rx * np.cos(t), y + R.normal(0, 0.026, len(t)), z + rz * np.sin(t), kind)

    # Twelve gateways. Each polished opening is a single nacreous pearl, described by curved rows of stars.
    for wall in range(4):
        angle = wall * pi / 2
        c, s = np.cos(angle), np.sin(angle)

        def gatepts(x, y, z, k, w=0.025):
            put(x * c + z * s, y, -x * s + z * c, k, w)

        for x0 in [-27, 0, 27]:
            rad = 5.05 if x0 == 0 else 3.75
            for j in range(12):
                a = R.random(240) * pi
                v = j / 11
                rr = rad + 0.80 * v
                gatepts(
                    x0 + rr * np.cos(a),
                    0.35 + (rad + 0.8 * v) * 0.93 * np.sin(a) + 3.4,
                    43.0 + 0.69 * np.sin(pi * v),
                    2,
                    0.024,
                )
                for side in (-1, 1):
                    t = R.random(88)
                    gatepts(
                        x0 + side * (rr + 0.15 * (1 - t) ** 2),
                        0.35 + 3.4 * t,
                        43.0 + 0.69 * np.sin(pi * v),
                        2,
                    )
            for side in (-1, 1):
                t = R.random(1800)
                a = R.uniform(0, 2 * pi, len(t))
                gatepts(
                    x0 + side * (rad + 0.38) + 0.44 * np.cos(a),
                    0.36 + 3.42 * t,
                    43.0 + 0.4 * np.sin(a),
                    2,
                    0.035,
                )
        # Open tracery between gates, twelve subdued gemstone threads through the jasper footings.
        for j in range(12):
            x = R.uniform(-44, 44, 880)
            gatepts(x, -1.62 + j * 0.133, 43.0 - j * 0.031, 4 + j / 18, 0.052)
        for x1, x2 in [(-43, -32), (-22, -6), (6, 22), (32, 43)]:
            for y in (0.42, 1.05, 2.25, 3.48):
                x = R.uniform(x1, x2, int((x2 - x1) * 23))
                gatepts(x, y, 43.0, 1, 0.055)
            for xx in np.arange(x1 + 0.45, x2, 0.96):
                tt = R.random(20)
                gatepts(xx + 0.16 * np.sin(tt * pi), 0.65 + 2.66 * tt, 43.0, 1, 0.04)
    # Open terraced neighbourhoods with arcades, shallow domes and clerestory windows.
    # Their lights cluster along the river in the same four spiral bands as the award scene.
    for side in (-1, 1):
        for row in range(3):
            for step, z in enumerate(np.linspace(-38, 34, 10)):
                x = side * (9.2 + row * 10.25 + 1.6 * np.sin(step * 0.86 + row)) + river(z) * 0.48
                z = z + 1.8 * np.sin(row + step * 1.78)
                crest = np.exp(-(((z + 24) / 21) ** 2))
                h = (1.7 + row * 1.12 + crest * (5.0 + 3.3 * row)) * R.uniform(0.82, 1.22)
                rx = R.uniform(2.2, 3.6)
                rz = R.uniform(2.3, 3.6)
                num = 10 if row == 0 else 14
                terrace = 0.23 + row * 0.66
                for yy, k in [
                    (terrace, 1),
                    (terrace + 0.34, 0),
                    (terrace + h * 0.58, 0),
                    (terrace + h, 2),
                    (terrace + h + 0.28, 0),
                ]:
                    ring(x, yy, z, rx, rz, k)
                for j in range(num):
                    a = j * 2 * pi / num
                    w = 2 * pi / num
                    xx = x + rx * np.cos(a)
                    zz = z + rz * np.sin(a)
                    line((xx, terrace, zz), (xx, terrace + h, zz), 9, 0)
                    t = R.random(66)
                    aa = a + w * t
                    put(
                        x + rx * np.cos(aa),
                        terrace + h * (0.59 + 0.37 * np.sin(t * pi)),
                        z + rz * np.sin(aa),
                        0,
                    )
                rise = rx * (0.46 + 0.28 * crest)
                for j in range(10):
                    aa = j * pi / 5.0
                    u = np.linspace(0, pi / 2, 64)
                    put(
                        x + rx * np.cos(u) * np.cos(aa),
                        terrace + h + 0.32 + rise * np.sin(u),
                        z + rz * np.cos(u) * np.sin(aa),
                        1,
                    )
                if (step + row) % 3 == 1:
                    ring(x, terrace + h + rise * 0.60, z, rx * 0.83, rz * 0.83, 1)
                    line((x, terrace + h + rise, z), (x, terrace + h + rise + 1.25, z), 17, 2)
    # Recessed crown of light rising in a broad amphitheatre behind the water's source.
    for tier in range(13):
        t = R.uniform(-1.42, 1.42, 1300)
        radius = 27.0 - tier * 1.62
        put(
            radius * np.sin(t),
            2.1 + tier * 0.87 + 1.4 * np.cos(t),
            -28.0 - 7.4 * np.cos(t) + tier * 0.12,
            0,
        )
        t = R.uniform(-1.42, 1.42, 680)
        put(
            radius * np.sin(t),
            1.74 + tier * 0.87 + 1.4 * np.cos(t),
            -28.0 - 7.4 * np.cos(t) + tier * 0.12,
            2,
        )
    for side in (-1, 1):
        for j in range(15):
            x = side * (1.25 + j * 1.48)
            z = -30.0 - 4.3 * np.cos(j * 0.23)
            h = 3.3 + 16.7 * np.exp(-((j / 8.0) ** 2))
            u = np.linspace(0, 1, 110)
            for n in (-1, 1):
                put(x + n * 0.57 * np.sin(u * pi) ** 0.8, 2.0 + h * u, z + 0.73 * np.sin(u * pi), 0)
    # The river flows from the central light, under open arches. Bands move through its particles in the shader.
    z = R.uniform(-36, 54, 36000)
    x = R.normal(0, 1, len(z))
    width = 1.35 + 0.9 * (z + 36) / 90.0
    put(river(z) + width * np.tanh(x) * 1.38, 0.18 + R.normal(0, 0.071, len(z)), z, 3, 0.014)
    for side in (-1, 1):
        for j in (0, 1, 2, 3):
            z = R.uniform(-34, 45, 1500)
            put(
                river(z) + side * ((1.35 + 0.9 * (z + 36) / 90) * 1.40 + j * 0.29),
                0.23 + j * 0.043,
                z,
                0,
            )
        for j, z in enumerate(np.linspace(-23.0, 36.0, 9)):
            x = river(z) + side * (4.08 + 0.7 * np.cos(j))
            h = 2.5 + 0.42 * (j % 3)
            line((x, 0.22, z), (x + 0.13, h, z), 32, 0, 0.047)
            for k in range(21):
                a = (k + j) * 2.4
                t = (k + 0.35) / 21
                rad = 1.55 * (1.0 - 0.52 * t)
                yt = h * (0.44 + 0.61 * t)
                length = np.array([rad * np.cos(a), 0.64 + 0.4 * (1 - t), rad * np.sin(a)])
                u = R.random(67)
                branch = np.array([x, yt, z]) + u[:, None] * length + [0, 0, 0]
                put(*branch.T, 0)
                tip = np.array([x, yt, z]) + length
                leaves = R.normal(0, 1, (42, 3)) * [0.22, 0.12, 0.23] + tip
                put(*leaves.T, 1, 0.021)
    for z in (-14.0, 8.0, 29.0):
        x = river(z)
        for k in (-1, 1):
            u = np.linspace(-1, 1, 280)
            put(x + 3.75 * u, 1.0 + 0.83 * (1 - u * u), z + k * 0.40, 2)
            put(x + 3.75 * u, 0.37 + 0.69 * (1 - u * u), z + k * 0.44, 0)
    # Wisps detach from the awards and follow the current through the centre gate.
    z = R.uniform(-34, 77, 9000)
    u = R.random(len(z))
    put(
        river(z) + 2.8 * np.sin(0.15 * z + 3.0 * u) + R.normal(0, 0.41, len(z)),
        0.55 + 1.25 * u + 1.15 * (1 + np.sin(0.105 * z + 0.5 * u)),
        z,
        6,
        0.12,
    )
    return np.concatenate(cloud).astype("f4")
