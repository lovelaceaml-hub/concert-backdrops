"""Construct beveled award objects, sculpted banners, cut crystal and relief engraving."""

from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

work = Path("/private/tmp/s10-awardflight")
rng = np.random.default_rng(4552)
gold = (1.12, 0.61, 0.16)
brass = (0.47, 0.22, 0.068)
ivory = (0.86, 0.84, 0.67)
slate = (0.016, 0.027, 0.071)
blue = (0.04, 0.16, 0.71)
crystal = (0.30, 0.52, 0.74)
silver = (0.61, 0.73, 0.91)
red = (1.10, 0.14, 0.048)


class Object:
    def __init__(self):
        self.faces = []
        self.particles = []

    def tri(self, a, b, c, col, mat=0):
        a, b, c = np.array(a), np.array(b), np.array(c)
        n = np.cross(b - a, c - a)
        area = np.linalg.norm(n) / 2
        if area < 1.0e-9:
            return
        n = n / (2 * area)
        self.faces.extend([np.r_[p, n, col, mat] for p in [a, b, c]])
        count = min(6500, int(area * (255 if mat != 3 else 75)) + 1)
        uv = rng.random((count, 2))
        uv[uv.sum(1) > 1] = 1.0 - uv[uv.sum(1) > 1]
        xyz = a + uv[:, :1] * (b - a) + uv[:, 1:] * (c - a)
        self.points(xyz, np.array(col) * (0.70 if mat not in (1, 2) else 1.35), 0.018, 0)

    def quad(self, a, b, c, d, col, mat=0):
        self.tri(a, b, c, col, mat)
        self.tri(a, c, d, col, mat)

    def points(self, p, c, size=0.022, kind=1):
        p = np.asarray(p)
        n = len(p)
        if n:
            self.particles.append(
                np.c_[
                    p,
                    np.broadcast_to(c, (n, 3)),
                    np.broadcast_to(size, (n,)),
                    np.full(n, kind),
                    rng.random((n, 2)),
                ]
            )

    def line(self, a, b, col=gold, width=0.027):
        a, b = np.array(a), np.array(b)
        n = max(3, int(np.linalg.norm(a - b) * 78))
        u = np.linspace(0, 1, n)[:, None]
        self.points(a + (b - a) * u, col, width)

    def box(self, x, y, z, w, h, d, col, mat=0):
        p = np.array(
            [
                [x + i * w / 2, y + j * h / 2, z + k * d / 2]
                for k in [-1, 1]
                for j in [-1, 1]
                for i in [-1, 1]
            ]
        )
        for ids in [
            (4, 5, 7, 6),
            (1, 0, 2, 3),
            (0, 4, 6, 2),
            (5, 1, 3, 7),
            (6, 7, 3, 2),
            (0, 1, 5, 4),
        ]:
            self.quad(*p[list(ids)], col, mat)

    def bevel(self, x, y, z, w, h):
        # Seven rails with different depths produce actual shadow-box moulding in motion.
        contours = [
            (0, 0, brass),
            (0.035, 0.064, gold),
            (0.068, 0.091, ivory),
            (0.10, 0.062, brass),
            (0.145, 0.036, gold),
            (0.174, 0.080, gold),
            (0.197, 0.031, brass),
        ]

        def rim(inset, depth):
            return np.array(
                [
                    [x + sx * (w / 2 - inset), y + sy * (h / 2 - inset), z + depth]
                    for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                ]
            )

        for (i, d, c), (ii, dd, _) in zip(contours, contours[1:]):
            A = rim(i, d)
            B = rim(ii, dd)
            for j in range(4):
                k = (j + 1) % 4
                self.quad(A[j], A[k], B[k], B[j], c, 1)
                if i in (0, 0.068, 0.174):
                    self.line(A[j], A[k], c, 0.023)
        self.box(x, y, z - 0.09, w, h, 0.18, slate)

    def document(self, x, y, z, w, h):
        self.box(x, y, z, w, h, 0.045, (0.10, 0.13, 0.18), 3)

    def engrave(self, img, quad, x, y, z, w, h, mode="ink", colour=ivory, threshold=0.10):
        # Rectify the source for tracing. Only raised vertices and their ink classes enter the renderer.
        im = (
            Image.open(work / img)
            .convert("RGB")
            .transform((600, 620), Image.Transform.QUAD, quad, Image.Resampling.BICUBIC)
        )
        pix = np.asarray(im, dtype="f4") / 255
        v = pix.mean(2)
        if mode == "white":
            strength = np.clip((v - 0.43) * 1.55, 0, 1)
        else:
            strength = np.maximum((gaussian_filter(v, 6) - v) * 2.4, (0.87 - v) * 0.62)
        if mode == "white":
            strength *= np.clip((pix[:, :, 0] - 0.11) * 4.0, 0, 1)
        yy, xx = np.where(strength > threshold)
        val = strength[yy, xx]
        take = rng.random(len(xx)) < np.clip(val * 0.63, 0.10, 0.79)
        yy = yy[take]
        xx = xx[take]
        val = val[take]
        if not len(xx):
            return
        src = pix[yy, xx]
        tint = np.broadcast_to(colour, (len(xx), 3)).copy()
        warm = (src[:, 0] > src[:, 2] * 1.42 + 0.07) & (src[:, 1] < src[:, 0] * 0.85)
        tint[warm] = red
        tint *= np.clip(val[:, None] * 1.16, 0.43, 1.29)
        self.points(
            np.c_[x + (xx / 599 - 0.5) * w, y + (0.5 - yy / 619) * h, z + 0.008 + val * 0.015],
            tint * (0.25 if mode == "white" else 1.0),
            0.012 if mode == "white" else 0.014,
            2,
        )

    def pole(self, x, y, z, r, h, c):
        ring = np.linspace(0, 2 * np.pi, 25)
        pt = lambda a, l: (x + r * np.cos(a), y + l, z + r * np.sin(a))
        for a, b in zip(ring, ring[1:]):
            self.quad(pt(a, 0), pt(b, 0), pt(b, h), pt(a, h), c, 1)

    def disc(self, x, y, z, r, d, face=gold):
        ang = np.linspace(0, 2 * np.pi, 81)
        ring = lambda a, rr, zz: np.array([x + rr * np.cos(a), y + rr * np.sin(a), zz])
        for a, b in zip(ang, ang[1:]):
            p, q = ring(a, r, z), ring(b, r, z)
            self.quad(p, q, ring(b, r, z - d), ring(a, r, z - d), brass, 1)
            self.tri((x, y, z), ring(a, r * 0.90, z + 0.022), ring(b, r * 0.90, z + 0.022), face, 1)
            self.quad(p, q, ring(b, r * 0.90, z + 0.022), ring(a, r * 0.90, z + 0.022), gold, 1)
            self.line(p, q, ivory, 0.018)

    def results(self):
        return np.asarray(self.faces, "f4"), np.vstack(self.particles).astype("f4")


def korea():
    m = Object()
    x = -0.35
    m.bevel(x, 2.22, 0, 2.90, 4.12)
    m.document(x, 2.22, 0.036, 2.22, 3.34)
    # Form of the 2015 group citation, including the twin phoenixes, the official seals and script.
    m.engrave("korea-hi.jpg", (73, 74, 73, 531, 387, 531, 387, 74), x, 2.22, 0.066, 2.22, 3.34)
    # The royal-blue ceremonial standard projects into the aisle. Its pole, folds and tassels have independent depth.
    m.pole(1.53, 0.17, -0.18, 0.035, 4.45, gold)
    m.pole(1.53, 0.015, -0.18, 0.30, 0.10, brass)
    m.pole(1.53, 0.115, -0.18, 0.22, 0.07, gold)

    def flag(u, v):
        return np.array(
            [
                1.55 + 1.44 * u,
                4.41 - 1.09 * u - v * (2.95 - 0.31 * u),
                -0.12
                + 0.30 * np.sin(2.5 * u + 0.25) * np.sin(v * 2.5 + 0.3)
                + 0.12 * np.sin(9 * u) * v,
            ]
        )

    for i in range(34):
        for j in range(19):
            u = i / 34
            v = j / 19
            co = np.array(blue) * (0.60 + 0.34 * np.cos(u * 11.0))
            m.quad(
                flag(u, v),
                flag(u + 1 / 34, v),
                flag(u + 1 / 34, v + 1 / 19),
                flag(u, v + 1 / 19),
                co,
            )
    for u in np.linspace(0, 1, 104):
        p = flag(u, 1.0)
        m.line(p, p + (0.005, -0.15 - 0.036 * np.sin(u * 11), 0.014), gold, 0.017)
    for v in np.linspace(0.04, 0.99, 90):
        m.points([flag(0.025, v) + [0, 0, 0.014]], gold, 0.037)
    # Trace the gold embroidery on the actual standard onto its rippled surface.
    im = np.array(Image.open(work / "award_korea1_v230106.jpg").convert("RGB"))
    yy, xx = np.mgrid[: im.shape[0], : im.shape[1]]
    mask = (
        (xx > 729)
        & (xx < 802)
        & (yy > 149)
        & (yy < 289)
        & (im[:, :, 0] > 100)
        & (im[:, :, 0].astype(float) > 1.09 * im[:, :, 2])
        & (im[:, :, 1] > 77)
    )
    Y, X = np.where(mask)
    points = [
        flag(0.16 + 0.65 * (a - 729) / 73, 0.23 + 0.58 * (b - 149) / 140) + [0, 0, 0.034]
        for a, b in zip(X, Y)
    ]
    m.points(points, gold, 0.018)
    return m


def us():
    m = Object()
    m.bevel(0, 2.05, 0, 5.05, 3.46)
    m.document(-0.95, 1.70, 0.042, 2.12, 1.65)
    m.document(1.15, 2.06, 0.042, 1.71, 2.32)
    # Actual shadow box has two panels with a suspended gold award above the left certificate.
    m.engrave(
        "award_us_group.png",
        (368, 177, 368, 352, 595, 352, 595, 177),
        -0.95,
        1.70,
        0.064,
        2.12,
        1.65,
    )
    m.engrave(
        "award_us_group.png",
        (623, 108, 623, 353, 801, 353, 801, 108),
        1.15,
        2.06,
        0.064,
        1.71,
        2.32,
    )
    cx = -0.95
    cy = 2.89
    for s in [-1, 1]:
        xs = cx + s * 0.22
        for k, cc in enumerate([(0.72, 0.027, 0.039), ivory, blue]):
            a = (xs + s * (k - 1) * 0.044, 3.57, 0.16)
            b = (cx + s * 0.024 + s * (k - 1) * 0.043, 3.23, 0.21)
            m.quad(a, np.array(a) + [0.054, 0, 0], np.array(b) + [0.054, 0, 0], b, cc)
    m.disc(cx, cy, 0.205, 0.345, 0.11)
    m.engrave(
        "award_us_group.png",
        (463, 110, 463, 174, 507, 174, 507, 110),
        cx,
        cy,
        0.235,
        0.42,
        0.49,
        "ink",
        (0.84, 0.44, 0.10),
        0.17,
    )
    for a in np.linspace(0, 2 * np.pi, 115):
        m.points([(cx + 0.286 * np.cos(a), cy + 0.286 * np.sin(a), 0.255)], ivory, 0.016)
    return m


def uk():
    m = Object()
    m.bevel(-0.98, 2.22, -0.34, 2.91, 4.17)
    m.document(-0.98, 2.22, -0.29, 2.27, 3.57)
    m.engrave(
        "queen.jpg", (154, 150, 154, 668, 480, 647, 480, 179), -0.98, 2.22, -0.255, 2.27, 3.57
    )
    # An arched, thick crystal with hand-beveled shoulders, a transparent foot and a crown engraved in the face.
    x = 0.98
    z = 0.43
    w = 1.13
    h = 2.38
    y = 0.17
    outline = (
        [(-w * 0.5, 0), (w * 0.5, 0), (w * 0.5, h)]
        + [(w * 0.5 * np.cos(a), h + 0.47 * np.sin(a)) for a in np.linspace(0, np.pi, 26)[1:]]
        + [(-w * 0.5, 0)]
    )
    for a, b in zip(outline, outline[1:]):
        cv = lambda v, depth, scale: np.array([x + v[0] * scale, y + v[1], depth])
        pf, qf = cv(a, z, 1.0), cv(b, z, 1.0)
        pb, qb = cv(a, z - 0.52, 1.0), cv(b, z - 0.52, 1.0)
        m.quad(pf, qf, qb, pb, crystal, 4)
        m.line(pf, qf, (0.83, 1.08, 1.4), 0.041)
        m.line(pb, qb, silver, 0.026)
        m.tri((x, y + h * 0.49, z), pf, qf, (0.11, 0.19, 0.28), 4)
        m.line(cv(a, z - 0.055, 0.92), cv(b, z - 0.055, 0.92), silver, 0.020)
    m.box(x, y - 0.005, z - 0.23, 1.24, 0.19, 0.66, silver, 4)
    # The actual crystal and case bear the same crown and inscription. The case provides the legible trace.
    crown = (726, 431, 726, 621, 882, 621, 882, 431)
    m.engrave("queen.jpg", crown, x, 1.76, z + 0.025, 0.96, 1.02, "white", (0.99, 1.15, 1.30), 0.17)
    m.engrave(
        "queen.jpg",
        (735, 598, 735, 656, 890, 656, 890, 598),
        x,
        1.06,
        z + 0.027,
        0.9,
        0.31,
        "white",
        ivory,
        0.14,
    )
    m.box(2.22, 1.39, -0.25, 1.09, 2.48, 0.62, (0.115, 0.073, 0.38))
    m.engrave("queen.jpg", crown, 2.22, 1.58, 0.07, 0.81, 0.88, "white", (0.72, 0.62, 0.96), 0.18)
    return m
