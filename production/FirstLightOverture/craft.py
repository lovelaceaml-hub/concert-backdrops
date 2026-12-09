"""Construct stepped shadow boxes, mounted documents, and beveled relief from the official exhibits."""

from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
from scipy.ndimage import (
    gaussian_filter,
    binary_propagation,
    binary_fill_holes,
    distance_transform_edt,
    map_coordinates,
)

REF = Path("/private/tmp/s10-overture/references")


def art(key):
    p = REF / (key + "-0.ref")
    if key == "US":
        return Image.open(REF / "US.ref").convert("RGBA")
    if key in ("BRA", "PER"):
        return Image.open(REF / (key + ".ref")).convert("RGBA")
    return Image.open(p).convert("RGBA")


def remove_white(im):
    ar = np.array(im.convert("RGBA"))
    rgb = ar[:, :, :3]
    blank = (rgb.min(2) > 231) & (np.ptp(rgb.astype(float), 2) < 19)
    seed = np.zeros_like(blank)
    seed[[0, -1]] = blank[[0, -1]]
    seed[:, [0, -1]] = blank[:, [0, -1]]
    mask = binary_fill_holes(~binary_propagation(seed, mask=blank))
    ar[:, :, 3] = (255 * mask).astype("u1")
    im = Image.fromarray(ar)
    return im.crop(im.getbbox())


def isolate(im, points):
    w, h = im.size
    alpha = Image.new("L", (w, h))
    ImageDraw.Draw(alpha).polygon(
        [(round(x * w / 250), round(y * h / 200)) for x, y in points], fill=255
    )
    original = np.asarray(im.getchannel("A"))
    outline = np.asarray(alpha)
    im = im.copy()
    im.putalpha(Image.fromarray(np.minimum(original, outline)))
    return im.crop(im.getbbox())


def source(key):
    if key == "UK":
        return Image.open("/private/tmp/s10-honors/H99001.ref").convert("RGBA")
    if key == "H745":
        im = Image.open("/private/tmp/s10-awardflight/korea-hi.jpg")
        return remove_white(im.crop((930, 0, 1708, 872)))
    if key == "H1612":
        im = art("BRA")
        w, h = im.size
        # The church's exhibit photograph includes a floor reflection below the presentation case.
        return isolate(
            im,
            [
                (23, 32),
                (159, 34),
                (162, 57),
                (208, 53),
                (212, 59),
                (235, 58),
                (237, 172),
                (234, 176),
                (196, 170),
                (166, 164),
                (153, 165),
                (23, 169),
            ],
        )
    if key == "H2573":
        im = art("PER")
        return isolate(
            im, [(18, 0), (112, 15), (112, 86), (143, 86), (143, 161), (105, 163), (18, 169)]
        )
    if key == "H2655":
        im = art(key)
        return im.crop(
            (
                int(0.018 * im.width),
                int(0.042 * im.height),
                int(0.963 * im.width),
                int(0.945 * im.height),
            )
        )
    return art(key)


def polished(im):
    # Work with premultiplied alpha so a white photographic surround never leaks onto an edge.
    hi = im.convert("RGBa")
    size = tuple(round(v * 1680 / max(hi.size)) for v in hi.size)
    hi = hi.resize(size, Image.Resampling.LANCZOS).convert("RGBA")
    rgb = hi.convert("RGB").filter(ImageFilter.UnsharpMask(radius=1.3, percent=103, threshold=3))
    rgb.putalpha(hi.getchannel("A"))
    return rgb


class Exhibit:
    def __init__(self, im):
        self.img = polished(im)
        w, h = self.img.size
        sc = 3.7 / max(h, 0.84 * w)
        self.width = w * sc
        self.height = h * sc
        self.parts = []

    def point(self, u, v, z, mat):
        u, v, z, mat = np.broadcast_arrays(u, v, z, mat)
        return np.stack(((u - 0.5) * self.width, (0.5 - v) * self.height, z, u, v, mat), -1)

    def quad(self, a, b, c, d):
        self.parts.append(np.stack([a, b, c, a, c, d], axis=-2).reshape(-1, 6))

    def ring(self, rects):
        for (a, z, mat), (b, zz, _) in zip(rects, rects[1:]):
            for j in range(4):
                aj, bj = self.point(*a[j], z, mat), self.point(*a[(j + 1) % 4], z, mat)
                ai, bi = self.point(*b[j], zz, mat), self.point(*b[(j + 1) % 4], zz, mat)
                self.quad(aj, bj, bi, ai)

    def rect(self, box, z, mat):
        a, b, c, d = box
        points = [self.point(x, y, z, mat) for x, y in [(a, b), (c, b), (c, d), (a, d)]]
        self.quad(*points)

    def frame(self, box, thickness=0.05, baseline=0.0):
        x0, y0, x1, y1 = box

        def rim(v):
            x = v * thickness / self.width
            y = v * thickness / self.height
            return [(x0 + x, y0 + y), (x1 - x, y0 + y), (x1 - x, y1 - y), (x0 + x, y1 - y)]

        profile = [
            (0, -0.12, 3),
            (0, 0.04, 2),
            (0.09, 0.09, 2),
            (0.19, 0.094, 3),
            (0.24, 0.063, 2),
            (0.39, 0.078, 2),
            (0.77, 0.021, 3),
            (0.83, 0.040, 2),
            (0.91, 0.042, 2),
            (1, 0.011, 3),
            (1, -0.043, 3),
        ]
        self.ring([(rim(v), baseline + z, m) for v, z, m in profile])

    def panel(self, box, z=0.034):
        self.rect(box, z - 0.012, 3.0)
        self.rect(box, z, 5.0)

    def relief(self, material=0, depth=0.22):
        sm = self.img.copy()
        sm.thumbnail((590, 590))
        r = np.array(sm) / 255.0
        alpha = r[:, :, 3]
        mask = alpha > 0.47
        hh, ww = mask.shape
        y, x = np.indices(mask.shape)
        rgb = r[:, :, :3]
        lum = rgb @ np.array([0.28, 0.57, 0.15])
        dist = distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1] / max(ww, hh)
        enrichment = np.minimum(1, np.maximum(0, (rgb[:, :, 0] - rgb[:, :, 2]) * 1.9))
        height = (
            0.040
            + 0.046 * gaussian_filter(lum, 1.0)
            + 0.15 * enrichment
            + 0.072 * np.exp(-(((dist - 0.017) / 0.012) ** 2))
        )
        # Broad separate planes for a projecting device, moulding and backdrop.
        if self.kind == "H2573":
            height += 0.21 * (x / ww > 0.56)
        if self.kind == "UK":
            height += 0.19 * np.exp(-(((x / ww - 0.615) / 0.15) ** 4))
        if self.kind == "H1612":
            height += 0.12 * (x / ww > 0.67)
        if self.kind == "H2655":
            height += 0.18 * (x / ww > 0.67)
        if self.kind == "H745":
            height += 0.14 * (x / ww > 0.49) * np.sin(x / ww * 27.0) * np.sin(y / hh * 3.0)
        nx = int(154 * ww / max(ww, hh)) + 12
        ny = int(154 * hh / max(ww, hh)) + 12
        u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny))
        z = map_coordinates(height, [v * (hh - 1), u * (ww - 1)], order=1)
        mesh = self.point(u, v, z, material)
        a, b, c, d = mesh[:-1, :-1], mesh[:-1, 1:], mesh[1:, 1:], mesh[1:, :-1]
        self.quad(a, b, c, d)
        # The sidewall follows subpixel crossings of the original silhouette. It has its own return and chamfer.
        alpha = np.pad(gaussian_filter(alpha, 0.52), 1)
        codes = (
            (alpha[:-1, :-1] > 0.47).astype("u1")
            + 2 * (alpha[:-1, 1:] > 0.47)
            + 4 * (alpha[1:, 1:] > 0.47)
            + 8 * (alpha[1:, :-1] > 0.47)
        )
        pairs = {
            1: [(3, 0)],
            2: [(0, 1)],
            3: [(3, 1)],
            4: [(1, 2)],
            5: [(3, 0), (1, 2)],
            6: [(0, 2)],
            7: [(3, 2)],
            8: [(2, 3)],
            9: [(2, 0)],
            10: [(0, 1), (2, 3)],
            11: [(2, 1)],
            12: [(1, 3)],
            13: [(1, 0)],
            14: [(0, 3)],
        }
        corners = np.array([[0, 0], [1, 0], [1, 1], [0, 1]])
        for code, edges in pairs.items():
            yy, xx = np.where(codes == code)
            if not len(yy):
                continue

            def pt(e):
                a, b = corners[e], corners[(e + 1) % 4]
                lo, hi = alpha[yy + a[1], xx + a[0]], alpha[yy + b[1], xx + b[0]]
                amount = (0.47 - lo) / (hi - lo)
                u = (xx - 1 + a[0] + amount * (b[0] - a[0])) / (ww - 1)
                v = (yy - 1 + a[1] + amount * (b[1] - a[1])) / (hh - 1)
                z = map_coordinates(height, [v * (hh - 1), u * (ww - 1)], order=1, mode="nearest")
                return u, v, z

            for e, ee in edges:
                u, v, z = pt(e)
                x, y, zz = pt(ee)
                self.quad(
                    self.point(u, v, z, 2),
                    self.point(x, y, zz, 2),
                    self.point(x, y, zz - 0.024, 2),
                    self.point(u, v, z - 0.024, 2),
                )
                self.quad(
                    self.point(u, v, z - 0.024, 3),
                    self.point(x, y, zz - 0.024, 3),
                    self.point(x, y, -depth, 3),
                    self.point(u, v, -depth, 3),
                )

    def mount(self, key):
        # Panel dimensions are measured on the corresponding Church archive record.
        self.rect((0, 0, 1, 1), -0.048, 4)
        self.frame((0, 0, 1, 1), self.width * 0.058)
        if key in ("H19", "H63"):
            self.panel((0.123, 0.110, 0.574, 0.883), 0.032)
            self.rect((0.641, 0.325, 0.873, 0.680), 0.062, 0)
            self.frame((0.635, 0.318, 0.880, 0.686), self.width * 0.009, 0.025)
        elif key == "H2246":
            self.panel((0.084, 0.300, 0.530, 0.859))
            self.panel((0.577, 0.141, 0.910, 0.872))
            self.medal((0.307, 0.195), (0.051, 0.080))
        elif key == "H2268":
            self.panel((0.077, 0.228, 0.541, 0.781))
            self.panel((0.567, 0.132, 0.921, 0.881))
        else:
            self.panel((0.103, 0.370, 0.530, 0.878))
            self.panel((0.566, 0.190, 0.890, 0.875))
            self.rect((0.299, 0.068, 0.345, 0.18), 0.065, 0)
            self.medal((0.323, 0.274), (0.078, 0.110))

    def medal(self, cc, rr):
        cx, cy = cc
        rx, ry = rr
        phase = np.linspace(0, 2 * np.pi, 121)

        def ring(s, h, m):
            return self.point(cx + rx * s * np.cos(phase), cy + ry * s * np.sin(phase), h, m)

        for (r, z, mat), (rr, zz, _) in zip(
            [(1, -0.009, 3), (1, 0.078, 2), (0.96, 0.103, 2), (0.91, 0.094, 7)],
            [(1, 0.078, 2), (0.96, 0.103, 2), (0.91, 0.094, 7), (0.0, 0.13, 7)],
        ):
            a = ring(r, z, mat)
            b = ring(rr, zz, mat)
            self.quad(a[:-1], a[1:], b[1:], b[:-1])


def build(key):
    e = Exhibit(source(key))
    e.kind = key
    if key in ("H19", "H63", "H758", "H2177", "H2184", "H2246", "H2268"):
        e.mount(key)
    else:
        e.relief()
    return np.concatenate(e.parts).astype("f4"), np.array(e.img), None, e.width, e.height
