"""Procedural geometry in world units. The geographic input consists of vector polygons."""

from pathlib import Path
import json
import numpy as np
from scipy.interpolate import PchipInterpolator
from PIL import Image, ImageDraw

TAU = 2 * np.pi


def unit(v):
    a = np.array(v, dtype=float)
    return a / max(1e-10, np.linalg.norm(a))


class Mesh:
    def __init__(self):
        self.rows = []

    def tri(self, a, b, c, m):
        a, b, c = [np.asarray(v, "f") for v in (a, b, c)]
        self.rows.append(
            np.column_stack(
                (np.array([a, b, c]), np.tile(unit(np.cross(b - a, c - a)), (3, 1)), np.full(3, m))
            )
        )

    def grid(self, p, m, normals=None):
        p = np.asarray(p)
        n1, n2 = p.shape[:2]
        idx = np.arange(n1 * n2).reshape(n1, n2)
        ids = np.stack(
            [idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, :-1], idx[1:, 1:], idx[:-1, 1:]],
            axis=-1,
        ).reshape(-1, 3)
        xyz = p.reshape(-1, 3)[ids]
        n = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1)[:, None], 1e-10)
        nn = (
            np.repeat(n[:, None, :], 3, axis=1)
            if normals is None
            else np.asarray(normals).reshape(-1, 3)[ids]
        )
        if np.isscalar(m):
            mat = np.full(xyz.shape[:2], m)
        else:
            mat = np.repeat(np.repeat(np.asarray(m).ravel(), 2), 3).reshape(-1, 3)
        self.rows.append(np.concatenate([xyz, nn, mat[..., None]], axis=2).reshape(-1, 7))

    def tube(self, path, r, m, ns=12):
        p = np.array(path, dtype=float)
        d = np.gradient(p, axis=0)
        d /= np.maximum(1e-10, np.linalg.norm(d, axis=1)[:, None])
        ref = np.eye(3)[np.argmin(np.mean(abs(d), axis=0))]
        V = np.cross(d, ref)
        V /= np.maximum(1e-10, np.linalg.norm(V, axis=1)[:, None])
        W = np.cross(d, V)
        q = np.linspace(0, TAU, ns + 1)
        norm = V[:, None] * np.cos(q)[None, :, None] + W[:, None] * np.sin(q)[None, :, None]
        self.grid(p[:, None] + norm * np.asarray(r).reshape(-1, 1, 1), m, norm)

    def ball(self, center, rad, m, ns=36):
        iy = np.linspace(-np.pi / 2, np.pi / 2, ns // 2 + 1)
        ix = np.linspace(0, TAU, ns + 1)
        y, x = np.meshgrid(iy, ix, indexing="ij")
        n = np.stack([np.cos(y) * np.cos(x), np.sin(y), np.cos(y) * np.sin(x)], axis=2)
        self.grid(np.asarray(center) + n * np.asarray(rad), m, n / np.asarray(rad))

    def line(self, a, b, r, m):
        self.tube([a, b], r, m)

    def data(self):
        return np.vstack(self.rows).astype("f4")


def violin():
    m = Mesh()
    # Measured violin silhouette: lower bouts, inward C bouts, shoulders and the neck heel.
    Y = [
        -2.14,
        -2.10,
        -1.94,
        -1.67,
        -1.41,
        -1.24,
        -1.13,
        -1.00,
        -0.83,
        -0.65,
        -0.54,
        -0.43,
        -0.26,
        -0.08,
        0.08,
        0.18,
        0.21,
    ]
    X = [
        0.02,
        0.32,
        0.67,
        0.80,
        0.79,
        0.71,
        0.66,
        0.49,
        0.45,
        0.49,
        0.63,
        0.62,
        0.64,
        0.52,
        0.32,
        0.17,
        0.06,
    ]
    f = PchipInterpolator(Y, X)
    y = np.linspace(Y[0], Y[-1], 145)
    w = f(y)
    x = np.linspace(-1, 1, 47)
    yy, xx = np.meshgrid(y, x, indexing="ij")
    ww = w[:, None]
    front = 0.13 + 0.14 * (1.0 - xx**2) * np.sin(np.pi * (yy - y.min()) / np.ptp(y)) ** 0.62
    m.grid(np.stack([xx * ww, yy, front], axis=2), 1)
    m.grid(np.stack([xx * ww, yy, front * -0.73], axis=2), 1)
    for sign in [-1, 1]:
        path = np.c_[w * sign, y, np.full(len(y), 0.13)]
        m.grid(np.stack([path, path - [0, 0, 0.24]], axis=1), 1)
        m.tube(path, 0.021, 4)
        m.tube(path - [0, 0, 0.24], 0.016, 4)
        m.tube(path * [0.948, 1, 1] + [0, 0, 0.019], 0.009, 2)
        # Curved f holes and their round eyes on the front plate.
        s = np.linspace(0, 1, 52)
        xx = sign * (0.30 + 0.11 * s + 0.052 * np.sin(s * TAU + 0.2))
        yy = -1.30 + 0.78 * s
        zz = (
            0.13
            + 0.14 * (1.0 - (xx / f(yy)) ** 2) * np.sin(np.pi * (yy - y.min()) / np.ptp(y)) ** 0.62
            + 0.006
        )
        m.tube(np.c_[xx, yy, zz], 0.017 + 0.014 * np.sin(np.pi * s) ** 2, 2)
        m.ball([xx[0], yy[0], zz[0]], [0.037, 0.043, 0.013], 2)
    m.tube([[0, 0.0, 0.04], [0, 1.58, 0.17], [0, 1.75, 0.20]], [0.115, 0.08, 0.077], 1, 20)
    m.tube([[0, -0.54, 0.30], [0, 1.56, 0.26]], [0.120, 0.085], 2, 16)
    m.ball([0, -1.65, 0.265], [0.122, 0.37, 0.064], 2)
    m.ball([-0.40, -1.87, 0.197], [0.30, 0.16, 0.06], 2)
    m.ball([0, 1.85, 0.19], [0.15, 0.23, 0.13], 1)
    a = np.linspace(0, TAU * 1.8, 84)
    rr = np.linspace(0.118, 0.015, len(a))
    m.tube(np.c_[rr * np.cos(a), 1.87 + rr * np.sin(a), np.full(len(a), 0.312)], 0.020, 4)
    for i in range(4):
        yy = 1.43 + i * 0.092
        s = (-1) ** i
        m.line([0, yy, 0.19], [s * 0.22, yy + 0.025, 0.19], 0.025, 2)
        m.ball([s * 0.24, yy + 0.025, 0.19], [0.066, 0.042, 0.054], 2)
    for i in range(2):
        m.line([-0.14 + i * 0.28, -0.95, 0.251], [-0.12 + i * 0.24, -0.95, 0.44], 0.025, 6)
    m.ball([0, -0.95, 0.419], [0.18, 0.040, 0.035], 6)
    for i in range(4):
        x = (i - 1.5) * 0.051
        m.tube(
            [[x * 0.66, -1.73, 0.313], [x, -0.94, 0.456 - abs(x) * 0.1], [x * 0.60, 1.55, 0.344]],
            [0.006, 0.0055, 0.0048],
            3,
            8,
        )
    # The bow and its horsehair move together over the strings on the beat.
    m.tube(
        [[-1.38, -0.79, 0.51], [-0.72, -0.75, 0.486], [0.73, -0.64, 0.491], [1.39, -0.60, 0.535]],
        0.015,
        8,
    )
    m.tube([[-1.35, -0.79, 0.474], [1.37, -0.61, 0.474]], 0.008, 8)
    m.ball([-1.23, -0.78, 0.49], [0.13, 0.028, 0.05], 8)
    return m


def harp():
    m = Mesh()
    s = np.linspace(0, 1, 120)
    top = np.c_[
        -1.84 + 3.15 * s, 2.12 + 0.45 * np.cos(s * np.pi) - 0.27 * np.sin(s * TAU), np.zeros(len(s))
    ]
    low = np.c_[-1.81 + 3.15 * s, -1.86 + 3.37 * s, np.zeros(len(s))]
    m.tube(top, 0.107 + 0.04 * (1.0 - s), 0, 22)
    m.tube(low, 0.24 - 0.15 * s, 1, 28)
    m.tube([top[0], [-1.9, 0.34, 0], low[0]], [0.17, 0.13, 0.23], 0, 24)
    for side in [-1, 1]:
        m.tube(top + [0, 0.055, 0.1 * side], 0.025, 4)
        m.tube(low + [0, 0.09, 0.11 * side], 0.018, 4)
    for i in range(43):
        u = 0.035 + i * 0.0218
        j = round(u * (len(s) - 1))
        m.line(low[j], top[j], 0.010 if i % 7 == 0 else 0.006, 4 if i % 7 == 0 else 3)
        m.ball(top[j] + [0, 0.01, 0.08], [0.025, 0.026, 0.053], 4, 12)
    for side in [-1, 1]:
        a = np.linspace(0, TAU * 2.5, 130)
        r = 0.14 * (1 - a / a[-1]) + 0.016
        m.tube(
            np.c_[-1.85 + r * np.cos(a), 2.56 + r * np.sin(a), np.full(len(a), side * 0.15)],
            0.021,
            4,
        )
    m.ball([-1.80, -1.96, 0], [0.64, 0.14, 0.46], 4)
    return m


def staves():
    m = Mesh()
    z = np.linspace(-29, 29, 160)
    for row in range(5):
        m.tube(np.c_[np.full(len(z), (row - 2) * 0.36), np.zeros(len(z)), z], 0.021, 4, 8)
    # Engraved noteheads, stems, beams and flags, lifted out of the staves into space.
    for idx, z0 in enumerate(np.arange(-27, 28, 1.7)):
        x = 0.18 * [-4, -1, 1, 3, 2, 0, 3, 4, 2, 1, -2, -3, 0, 2, 4, 5][idx % 16]
        m.ball([x, 0.07, z0], [0.23, 0.10, 0.16], 0, 24)
        m.line([x + 0.18, 0.08, z0], [x + 0.18, 1.16, z0], 0.027, 0)
        s = np.linspace(0, 1, 24)
        m.tube(
            np.c_[
                np.full(len(s), x + 0.18), 1.16 - 0.34 * s + 0.07 * np.sin(s * np.pi), z0 + 0.47 * s
            ],
            0.052 - 0.035 * s,
            4,
            8,
        )
    return m


def earth():
    data = json.loads(Path(__file__).with_name("land.geojson").read_text())
    # Classify spherical mesh faces from the source polygons; the movie samples only geometry.
    atlas = Image.new("L", (2160, 1080))
    draw = ImageDraw.Draw(atlas)
    for feature in data["features"]:
        g = feature["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            for i, r in enumerate(poly):
                draw.polygon([((x + 180) * 6, (90 - y) * 6) for x, y in r], fill=1 if i == 0 else 0)
    nx, ny = 480, 240
    la = np.linspace(-np.pi / 2, np.pi / 2, ny + 1)
    lo = np.linspace(-np.pi, np.pi, nx + 1)
    y, x = np.meshgrid(la, lo, indexing="ij")
    n = np.stack([np.cos(y) * np.sin(x), np.sin(y), np.cos(y) * np.cos(x)], axis=2)
    mask = np.asarray(atlas)[
        np.linspace(1078, 1, ny).astype(int)[:, None], np.linspace(2, 2157, nx).astype(int)
    ]
    m = Mesh()
    m.grid(n * 4.15, 9 + mask, n)
    return m


def hall(voices=False):
    m = Mesh()
    offset = 3.2 if voices else 0.0
    # A fan of gold organ pipes with dark open mouths, point crowns, collars, and fluted feet.
    for side in [-1, 1]:
        for i in range(21):
            u = i / 20
            x = side * (2.9 + 7.0 * u)
            z = -13.0 + 1.9 * u * u + offset
            h = 1.9 + 3.7 * u + 1.5 * (0.5 + 0.5 * np.cos(i * 0.76))
            r = 0.135 + 0.042 * u
            v = np.linspace(0, TAU, 25)
            top = np.c_[x + r * np.cos(v), h + 0.21 * np.sin(v), z + r * np.sin(v)]
            low = np.c_[x + r * np.cos(v), np.full(len(v), 0.72), z + r * np.sin(v)]
            m.grid(np.stack([low, top]), 0)
            m.tube(top, 0.014, 4, 8)
            for y0 in [0.77, 1.36, 1.42]:
                m.tube(
                    np.c_[
                        x + (r + 0.011) * np.cos(v),
                        np.full(len(v), y0),
                        z + (r + 0.011) * np.sin(v),
                    ],
                    0.018,
                    4,
                    8,
                )
            m.tube([[x, 0.14, z], [x, 0.74, z]], [r * 0.23, r], 4, 12)
            m.tri([x - r * 0.75, 1.38, z + r], [x + r * 0.75, 1.38, z + r], [x, 1.64, z + r], 2)
        # A high slender gilt tracery unfurls behind the far edges, opening at the centre.
        v = np.linspace(0, 1, 110)
        for k in (0, 1, 2):
            coords = np.c_[
                side * (2.2 + 8.8 * v + 0.2 * k),
                1.18 + 4.8 * v**0.68 + 0.24 * k + 0.34 * np.sin(v * TAU),
                -13.55 + offset + 1.8 * v,
            ]
            m.tube(coords, 0.055 if k == 0 else 0.023, 4, 12)
    # Curving recessed ebony floor with a narrow inlaid edge picked out by passing light.
    x = np.linspace(-8, 8, 90)
    for j in range(6):
        z = (1.65 if voices else 1.7) - j * 2.48 - 0.038 * x * x
        y = (-0.24 + 0.26 * j) if voices else (-0.23 + 0.095 * j)
        p = np.c_[x, np.full(len(x), y), z]
        q = p.copy()
        q[:, 2] -= 2.5
        m.grid(np.stack([p, q]), 5)
        m.tube(p, 0.012, 4, 8)
    return m
