"""Architecture for the cube, its twelve foundations, pearl gates and river."""

import numpy as np
from math import pi


def geometry():
    rng = np.random.default_rng(211222)
    pts = []
    polys = []
    gems = np.array(
        [
            [0.24, 0.99, 0.83],
            [0.10, 0.35, 1],
            [0.39, 0.78, 1],
            [0.06, 0.94, 0.48],
            [1, 0.69, 0.44],
            [1, 0.24, 0.20],
            [1, 0.83, 0.23],
            [0.50, 1, 0.68],
            [0.94, 0.59, 0.17],
            [0.63, 0.99, 0.32],
            [0.27, 0.51, 1],
            [0.80, 0.32, 1],
        ]
    )
    gold = np.array([1, 0.66, 0.28])
    pearl = np.array([0.96, 0.91, 1])
    silver = np.array([0.63, 0.85, 1])
    water = np.array([0.17, 0.88, 1.0])

    def points(p, col, lum=1.0, kind=0):
        p = np.asarray(p)
        p = p.reshape(-1, 3)
        n = len(p)
        pts.append(
            np.c_[p, np.broadcast_to(col, (n, 3)), rng.random(n), np.full(n, lum), np.full(n, kind)]
        )

    def line(a, b, col, lum=0.8, rate=42):
        a, b = np.asarray(a), np.asarray(b)
        n = max(2, int(np.linalg.norm(a - b) * rate))
        points(np.linspace(a, b, n), col, lum)

    def poly(v, col):
        for j in range(1, len(v) - 1):
            for i in [0, j, j + 1]:
                polys.append([*v[i], *col])

    def surround(p, zface):
        p = np.asarray(p)
        x, y = p[..., 0], p[..., 1]
        f = np.full_like(x, 8.0)
        return np.stack(((x, f, -x, -f)[zface], y, (f, -x, -f, x)[zface]), -1)

    for side in range(4):

        def path2(x, y):
            return surround(np.stack(np.broadcast_arrays(x, y), axis=-1), side)

        def line2(a, b, col, lum=0.8, rate=42):
            line(path2(*a), path2(*b), col, lum, rate)

        for j, col in enumerate(gems):
            y = 0.065 + j * 0.078
            line2((-8, y), (8, y), col, 0.91, 74)
            # Each course has small brilliant-cut, colored stones all along the face.
            for x in np.arange(-7.85, 8, 0.34):
                line2((x - 0.12, y), (x, y + 0.038), col, 0.70)
        for x in [-8, -7.92, 7.92, 8]:
            line2((x, 0.91), (x, 16), gold, 1.12, 75)
        for y in [15.79, 15.94, 16]:
            line2((-8, y), (8, y), pearl if y == 16 else gold, 0.90, 76)
        # Three lofty pointed loggias carry the language of the pearl gates to the top.
        # Their traceries are interrupted by open sky, preserving depth in the wide shot.
        for nave, axis in enumerate([-5.25, 0, 5.25]):
            hue = gems[(side * 3 + nave) % 12]
            u = np.linspace(0, 1, 190)
            for hand in [-1, 1]:
                for offset, strength in [(0, 0.87), (0.095, 0.46)]:
                    xx = axis + hand * ((2.36 - offset) * (1 - u * u))
                    yy = 9.8 + 4.46 * u + (1 - u) * offset
                    points(path2(xx, yy), 0.60 * gold + 0.40 * hue, strength)
                    line2((xx[0], 2.0), (xx[0], yy[0]), 0.65 * gold + 0.35 * hue, 0.54, 54)
            ang = np.linspace(0, 2 * pi, 360)
            rr = 0.46 + 0.19 * np.cos(8 * ang)
            for rad in [0.72, 1.0]:
                points(
                    path2(axis + np.cos(ang) * rr * rad, 12.65 + rr * rad * np.sin(ang)),
                    pearl * 0.58 + hue * 0.42,
                    0.64,
                )
            for xpost in [-2.42, 2.42]:
                for k in [-1, 1]:
                    line2((axis + xpost + k * 0.18, 10.03), (axis + xpost, 12.01), gold, 0.54)
                line2((axis + xpost, 11.9), (axis + xpost, 13.01), pearl, 0.47)
        # Each corner is a tiered, faceted watchtower rising to the upper cornice.
        # Repeated galleries tie the full height of the walls into the city.
        for h in [3.5, 6.4, 10.0, 13.7]:
            for x in np.arange(-7.9, 8.0, 0.62):
                crown = h + 0.35 * np.sin(np.linspace(0, pi, 35))
                points(path2(x + 0.28 * np.cos(np.linspace(0, pi, 35)), crown), gold, 0.28)
            for x in [-7.7, -5.25, 0, 5.25, 7.7]:
                line2((x, h - 0.47), (x, h + 0.23), pearl, 0.4, 50)
        for x in [-7.83, 7.83]:
            for h in np.arange(1.3, 16, 0.41):
                wd = 0.14 + 0.44 * (1 - h / 16)
                line2((x - wd, h), (x + wd, h), gold, 0.76, 80)
                line2((x - wd, h), (x, h + 0.43), pearl, 0.5, 50)
                line2((x + wd, h), (x, h + 0.43), pearl, 0.5, 50)
        # Delicate jasper facets let the interior towers be seen from across the galaxy.
        for x in np.arange(-7.5, 8, 1.0):
            line2((x, 15.9), (x + 0.48, 15.12), silver, 0.42, 34)
            line2((x + 0.48, 15.12), (x + 1.0, 15.9), silver, 0.38, 34)
        for x in np.linspace(-7.8, 7.8, 30):
            for y0 in np.arange(2.9, 15.4, 2.9):
                line2((x, y0), (np.clip(x + 0.46, -8, 8), y0 + 1.1), silver, 0.12, 20)
        for x in [-5.25, 0, 5.25]:
            theta = np.linspace(0, pi, 300)
            for j in range(10):
                rr = 1.05 + 0.035 * j
                col = pearl if j % 3 else gold
                points(path2(x + rr * np.cos(theta), 1.68 + rr * np.sin(theta)), col * 0.90, 0.91)
                for k in [-1.0, 1.0]:
                    line2((x + k * rr, 0.88), (x + k * rr, 1.68), col, 0.76, 75)
            for hand in [-1, 1]:
                # Pearl leaves on the open gateposts have nacre highlights in changing hues.
                a = rng.uniform(0, 2 * pi, 1550)
                v = rng.uniform(-1, 1, len(a))
                cx = x + hand * 1.18
                xx = cx + 0.146 * np.sqrt(1 - v * v) * np.cos(a)
                p = path2(xx, 1.53 + v * 0.52)
                p += (
                    np.array([(0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0)])[side]
                    * ((0.14 * np.sqrt(1 - v * v) * np.sin(a))[:, None])
                )
                points(p, np.clip(pearl + 0.09 * np.c_[np.sin(a), v, -np.sin(a)], 0, 1), 0.60)
        # A broad processional parapet is open where the three gates are located.
        for x0, x1 in [(-8, -6.59), (-3.91, -1.34), (1.34, 3.91), (6.59, 8)]:
            for y in [1, 1.55, 1.63]:
                line2((x0, y), (x1, y), gold, 0.74, 65)
            for x in np.linspace(x0, x1, max(2, int((x1 - x0) * 7))):
                line2((x, 1), (x, 1.53), gold, 0.51)
    # Floor, gold avenues and tall districts, with an open axial sightline into the city.
    poly([[-8, 0.98, -8], [-8, 0.98, 8], [8, 0.98, 8], [8, 0.98, -8]], [0.033, 0.021, 0.022])
    for x in np.arange(-7.7, 8, 0.55):
        line((x, 1.005, -7.9), (x, 1.005, 7.9), gold, 0.30, 26)
        line((-7.9, 1.006, x), (7.9, 1.006, x), gold, 0.26, 26)
    for x in np.arange(-7.0, 7.15, 1.12):
        for z in np.arange(-6.95, 7.15, 1.10):
            if abs(x) < (1.65 if z > -4.8 else 0.75):
                continue
            R = (x * x + (z + 1.3) ** 2) ** 0.5
            h = 0.8 + max(0, 6.2 - R) * 0.85 + rng.uniform(0.45, 2.8)
            h += max(0, abs(x) + abs(z) - 9) * 1.15
            cx = x + rng.uniform(-0.13, 0.13)
            cz = z + rng.uniform(-0.13, 0.13)
            rad = rng.uniform(0.25, 0.45)
            levels = rng.integers(2, 5)
            sides = int(rng.choice([4, 6, 8]))
            ring = np.array(
                [
                    [np.cos(2 * pi * k / sides + 0.22), np.sin(2 * pi * k / sides + 0.22)]
                    for k in range(sides)
                ]
            )
            prev = 1.02
            for j in range(levels):
                y = 1.03 + h * (j + 1) / levels
                rr = rad * (1.0 - 0.18 * j)
                A = np.c_[cx + rr * ring[:, 0], np.full(sides, prev), cz + rr * ring[:, 1]]
                B = A.copy()
                B[:, 1] = y
                for k in range(sides):
                    m = (k + 1) % sides
                    c = gold * 0.64 + silver * 0.36 if (j + k) % 5 else silver
                    poly([A[k], A[m], B[m], B[k]], (0.014 + 0.030 * (0.5 + 0.5 * ring[k, 0])) * c)
                    line(A[k], B[k], c, 0.57, 42)
                    line(B[k], B[m], gold, 0.90, 50)
                    if j == 0 or levels < 3:
                        for v in [0.31, 0.67]:
                            start = A[k] * (1 - v) + A[m] * v
                            end = B[k] * (1 - v) + B[m] * v
                            line(start + [0, 0.09, 0], end - [0, 0.09, 0], silver, 0.30, 23)
                prev = y
            top = [cx, prev + rad * (2.6 + rng.random() * 4.5), cz]
            for b in B:
                line(b, top, pearl, 0.71)
    # A luminous stepped spire rises from the head of the river, entirely inside the cube.
    for y0, y1, r0, r1 in [
        (1, 3, 1.4, 0.98),
        (3, 6, 0.98, 0.73),
        (6, 9, 0.73, 0.42),
        (9, 12, 0.42, 0.26),
        (12, 14, 0.26, 0.12),
        (14, 15.55, 0.12, 0),
    ]:
        theta = np.arange(24) * pi / 12
        a = np.c_[r0 * np.cos(theta), np.full(24, y0), -4.8 + r0 * np.sin(theta)]
        b = np.c_[r1 * np.cos(theta + 0.045), np.full(24, y1), -4.8 + r1 * np.sin(theta + 0.045)]
        for k in range(24):
            m = (k + 1) % 24
            line(a[k], b[k], pearl, 1.1)
            line(a[k], a[m], gold, 1.3)
            poly([a[k], a[m], b[m], b[k]], [0.10, 0.083, 0.062])
    for j in range(68):
        z = np.linspace(-4.7, 12.0, 530)
        u = j / 67 - 0.5
        center = 0.35 * np.sin((z + 4.7) * 0.46) * np.sin((8.0 - z) * 0.26)
        width = 0.68 + 1.47 * (z + 4.7) / 16.7
        x = center + u * width + 0.029 * np.sin(z * 3.9 + j * 0.78)
        col = water if j % 5 else gold
        points(
            np.c_[x, np.full_like(x, 1.04 + 0.008 * np.sin(j)), z],
            col,
            0.28 if j not in (0, 67) else 0.86,
            1,
        )
    # Distant points and disk become the original single galaxy in this new camera scale.
    from primary import primary

    gal, _ = primary()
    choose = rng.choice(len(gal), min(114000, len(gal)), replace=False)
    g = gal[choose]
    p = g[:, :3] * 9.6
    p[:, 1] -= 1.1
    colors = (0.41 + 0.59 * rng.random((len(g), 1))) * np.where(g[:, 4, None] > 0.63, gold, silver)
    points(p, colors, 0.57, 2)
    d = rng.normal(size=(16500, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    points(d * rng.uniform(100, 230, (len(d), 1)), silver * 0.7, 0.9, 2)
    return np.asarray(np.concatenate(pts), "f4"), np.asarray(polys, "f4")
