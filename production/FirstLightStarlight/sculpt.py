"""Geometry for four objects along the flight. Coordinates are measured in award heights."""

import numpy as np
from PIL import Image
from render import work
from models import Object, korea as korea, us, uk, gold, silver
from pathlib import Path
from scipy.ndimage import map_coordinates

assets = Path("/private/tmp/s10-starlight")


def crystal():
    f, p = uk().results()
    # Isolate the engraved, domed crystal and its clear foot from the presentation case.
    faces = f.reshape(-1, 3, 10)
    f = faces[(faces[:, :, 0].min(1) > 0.30) & (faces[:, :, 0].max(1) < 1.65)].reshape(-1, 10)
    p = p[(p[:, 0] > 0.33) & (p[:, 0] < 1.61) & (p[:, 2] > -0.19)]
    for a in (f, p):
        a[:, 0] -= 0.98
        a[:, :3] *= 1.51
    return f, p


def american():
    # Isolate the medal and its striped ribbon mounted above the certificate.
    f, p = us().results()
    faces = f.reshape(-1, 3, 10)
    keep = (
        (faces[:, :, 2].min(1) > 0.094)
        & (faces[:, :, 0].max(1) < 0)
        & (faces[:, :, 1].min(1) > 2.44)
    )
    f = faces[keep].reshape(-1, 10)
    p = p[(p[:, 2] > 0.095) & (p[:, 0] < 0) & (p[:, 1] > 2.44)]
    # Reconstruct the enamel shield and eagle relief from the face of the awarded medal.
    pic = np.asarray(Image.open(work / "award_us_group.png").convert("RGB"), float) / 255
    angles = np.linspace(0, 2 * np.pi, 145)
    shells = []
    for r in np.linspace(0.001, 1, 28):
        sx = 485.6 + 36.0 * r * np.cos(angles)
        sy = 144.8 - 35.2 * r * np.sin(angles)
        col = np.array([map_coordinates(pic[:, :, k], (sy, sx), order=1) for k in range(3)]).T
        lum = col @ np.array([0.3, 0.54, 0.16])
        vertex = np.c_[
            -0.95 + 0.335 * r * np.cos(angles),
            2.89 + 0.335 * r * np.sin(angles),
            0.256 + 0.023 * lum + 0.007 * np.cos(r * 13.0),
        ]
        shells.append((vertex, col))
    faces = []
    values = []
    for (a, ac), (b, bc) in zip(shells, shells[1:]):
        faces.extend((np.stack((a[:-1], b[:-1], b[1:]), 1), np.stack((a[:-1], b[1:], a[1:]), 1)))
        values.extend(((ac[:-1] + bc[:-1] + bc[1:]) / 3, (ac[:-1] + bc[1:] + ac[1:]) / 3))
    poly = np.vstack(faces)
    cols = np.vstack(values) ** 1.8
    normals = np.cross(poly[:, 1] - poly[:, 0], poly[:, 2] - poly[:, 0])
    normals /= np.maximum(1.0e-8, np.linalg.norm(normals, axis=1)[:, None])
    emboss = np.concatenate(
        (
            poly,
            np.repeat(normals[:, None, :], 3, axis=1),
            np.repeat(cols[:, None, :], 3, axis=1),
            np.zeros((*poly.shape[:2], 1)),
        ),
        axis=2,
    )
    f = np.vstack((f, emboss.reshape(-1, 10))).astype("f4")
    rng = np.random.default_rng(266)
    centers = poly.mean(1)
    mask = rng.random(len(centers)) < 1.2 * np.linalg.norm(centers[:, :2] - [-0.95, 2.89], axis=1)
    sampled = centers[mask]
    sampled[:, 2] += 0.001
    p = np.vstack(
        (
            p,
            np.c_[
                sampled,
                cols[mask],
                np.full(len(sampled), 0.004),
                np.full(len(sampled), 2),
                rng.random((len(sampled), 2)),
            ],
        )
    ).astype("f4")
    for a in (f, p):
        a[:, :3] = (a[:, :3] - [-0.95, 2.53, 0.18]) * 4.05
    return f, p


def peruvian():
    # The official medal has a fluted sunburst, an enamel wreath and a sculpted clasp.
    # Sample the ceremonial piece into concentric raised geometry, including its irregular perimeter.
    ref = (
        np.asarray(Image.open(assets / "peru.png").convert("RGB").crop((503, 365, 739, 692)), float)
        / 255
    )
    metal = Object()
    yy, xx = np.indices(ref.shape[:2])
    r, g, b = ref.transpose(2, 0, 1)
    goldmask = (r > g * 0.95) & (g > b * 1.13) & (r > 0.34)
    cx, cy = 115, 246
    angles = np.linspace(0, 2 * np.pi, 241)
    radii = []
    for theta in angles:
        radi = np.arange(42, 72, 0.25)
        X = np.rint(cx + radi * np.cos(theta)).astype(int)
        Y = np.rint(cy - radi * np.sin(theta)).astype(int)
        found = radi[goldmask[Y, X]]
        radii.append(found[-1] if len(found) else 60)
    radii = np.asarray(radii)
    radii[-1] = radii[0]

    def polar(ang, percent, radius):
        x = cx + np.cos(ang) * radius * percent
        y = cy - np.sin(ang) * radius * percent
        color = np.array(
            [map_coordinates(ref[:, :, j], (y, x), order=1, mode="nearest") for j in range(3)]
        ).T
        lum = color @ np.array([0.3, 0.55, 0.15])
        z = (
            0.08
            + 0.08 * (1 - percent)
            + 0.11 * lum
            + 0.07 * np.exp(-(((percent - 0.48) / 0.11) ** 2))
        )
        return np.stack(((x - cx) * 0.022, 1.45 + (cy - y) * 0.022, z), axis=1), color

    rings = [polar(angles, k, radii) for k in np.linspace(0.001, 1, 31)]
    # Dense triangular relief with independent facet normals. Batch-build the medal face.
    vertices = []
    colors = []
    for (a, ca), (b, cb) in zip(rings, rings[1:]):
        vertices.extend([np.stack((a[:-1], b[:-1], b[1:]), 1), np.stack((a[:-1], b[1:], a[1:]), 1)])
        colors.extend([(ca[:-1] + cb[:-1] + cb[1:]) / 3, (ca[:-1] + cb[1:] + ca[1:]) / 3])
    pts = np.vstack(vertices)
    tint = np.vstack(colors) ** 1.65 * np.array([1.12, 0.96, 0.78])
    norm = np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0])
    norm /= np.maximum(1.0e-8, np.linalg.norm(norm, axis=1)[:, None])
    detail = np.concatenate(
        [
            pts,
            np.repeat(norm[:, None, :], 3, axis=1),
            np.repeat(tint[:, None, :], 3, axis=1),
            np.full((*pts.shape[:2], 1), 0.4),
        ],
        axis=2,
    ).reshape(-1, 10)
    edge = rings[-1][0]
    for a, b in zip(edge, edge[1:]):
        c = b.copy()
        d = a.copy()
        c[2] = d[2] = -0.12
        metal.quad(a, b, c, d, (0.47, 0.24, 0.07), 1)
        metal.line(a, b, gold, 0.03)
    for frac in [0.46, 0.55, 0.61]:
        ring, col = polar(angles, frac, radii * 0 + 65)
        metal.points(ring + [0, 0, 0.014], col * 1.5, 0.034)
    rng = np.random.default_rng(1480)
    centers = pts.mean(1)
    dist = np.linalg.norm(centers[:, :2] - [0, 1.45], axis=1)
    sample = rng.random(len(centers)) < 0.32 * dist
    metal.points(centers[sample] + [0, 0, 0.009], tint[sample], 0.020, 2)

    # Trace each side of the neck ribbon and the eagle clasp as physical relief.
    def trace(mask, ys, depth, colour):
        prev = None
        for y in ys:
            idx = np.flatnonzero(mask[y])
            if len(idx) < 2:
                continue
            lo, hi = idx[0], idx[-1]
            u = np.linspace(0, 1, 13)
            x = lo + (hi - lo) * u
            Z = depth + 0.095 * np.sin(u * np.pi) + 0.035 * np.cos(u * np.pi * 4)
            row = np.c_[(x - cx) * 0.022, np.full_like(x, 1.45 + (cy - y) * 0.022), Z]
            if prev is not None:
                for j in range(12):
                    tone = np.array(colour) * (0.64 + 0.23 * np.cos(j * 0.85))
                    metal.quad(prev[j], prev[j + 1], row[j + 1], row[j], tone)
                for j in [0, 2, 11, 12]:
                    metal.line(prev[j], row[j], silver, 0.016)
            prev = row

    rows = np.array(
        [
            [7, 17, 66],
            [34, 21, 70],
            [62, 28, 76],
            [91, 40, 83],
            [113, 53, 91],
            [132, 70, 99],
            [148, 89, 107],
            [157, 104, 112],
        ]
    )
    left = (xx >= np.interp(yy, rows[:, 0], rows[:, 1])) & (
        xx <= np.interp(yy, rows[:, 0], rows[:, 2])
    )
    trace(left, range(7, 158, 2), 0, (0.63, 0.68, 0.76))
    trace(left[:, ::-1], range(7, 158, 2), 0, (0.63, 0.68, 0.76))
    # Pierced eagle clasp, cut along the outline of the official piece.
    for y in range(136, 185, 2):
        for x in range(88, 144, 2):
            if not goldmask[y, x]:
                continue
            col = ref[y, x] ** 1.7
            X = (x - cx) * 0.022
            Y = 1.45 + (cy - y) * 0.022
            Z = 0.12 + 0.075 * col.mean()
            metal.quad(
                (X, Y, Z), (X + 0.044, Y, Z), (X + 0.044, Y - 0.044, Z), (X, Y - 0.044, Z), col
            )
    f, p = metal.results()
    f = np.vstack((f, detail)).astype("f4")
    for a in (f, p):
        a[:, :3] *= 0.75
    return f, p
