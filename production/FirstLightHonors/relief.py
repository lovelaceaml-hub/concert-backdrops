"""Sculpt faceted relief and its return edges from the registered outline of each award."""

import numpy as np
from PIL import Image
from scipy.ndimage import (
    binary_propagation,
    binary_fill_holes,
    binary_closing,
    gaussian_filter,
    distance_transform_edt,
)
from score import work


def build(key):
    device = key.startswith("D")
    im = Image.open(work / (("H" + key[1:] if device else key) + ".ref")).convert("RGBA")
    if device:
        from PIL import ImageDraw

        base = {"D19": (267, 225), "D63": (267, 225), "D1612": (334, 225), "D2655": (353, 225)}[key]
        paths = {
            "D19": [
                (178, 84),
                (189, 82),
                (203, 86),
                (218, 82),
                (225, 84),
                (225, 106),
                (211, 110),
                (213, 116),
                (222, 121),
                (218, 134),
                (211, 144),
                (199, 148),
                (187, 139),
                (183, 127),
                (186, 117),
                (193, 110),
                (178, 110),
            ],
            "D63": [
                (186, 81),
                (215, 81),
                (215, 97),
                (210, 105),
                (204, 111),
                (207, 115),
                (217, 118),
                (213, 125),
                (220, 129),
                (211, 132),
                (211, 139),
                (204, 136),
                (199, 145),
                (194, 137),
                (186, 140),
                (188, 133),
                (181, 129),
                (188, 124),
                (184, 118),
                (194, 117),
                (196, 109),
                (189, 102),
            ],
            "D1612": [
                (228, 91),
                (231, 84),
                (243, 82),
                (253, 87),
                (260, 93),
                (277, 98),
                (290, 105),
                (289, 125),
                (261, 113),
                (258, 129),
                (268, 137),
                (270, 147),
                (264, 159),
                (250, 164),
                (237, 158),
                (234, 149),
                (238, 137),
                (248, 131),
                (247, 115),
                (239, 119),
                (229, 114),
                (223, 105),
            ],
            "D2655": [
                (244, 62),
                (261, 51),
                (270, 36),
                (281, 46),
                (292, 49),
                (296, 60),
                (336, 57),
                (336, 164),
                (343, 185),
                (339, 193),
                (233, 194),
                (233, 177),
                (239, 164),
                (236, 96),
                (237, 70),
            ],
        }
        mask = Image.new("L", im.size)
        ImageDraw.Draw(mask).polygon(
            [(int(x * im.width / base[0]), int(y * im.height / base[1])) for x, y in paths[key]],
            fill=255,
        )
        from PIL import ImageChops

        im.putalpha(ImageChops.multiply(im.getchannel("A"), mask))
        im = im.crop(im.getbbox())
    im.thumbnail((1120, 1120) if key[0] in "HD" else (360, 360))
    rgba = np.array(im)
    rgb = rgba[:, :, :3].astype(float) / 255
    mask = rgba[:, :, 3] > 110
    if mask.all():
        paper = rgb.min(2) > 0.88
        seed = np.zeros_like(paper)
        seed[[0, -1], :] = paper[[0, -1], :]
        seed[:, [0, -1]] = paper[:, [0, -1]]
        margin = binary_propagation(seed, mask=paper)
        cut = binary_fill_holes(binary_closing(~margin, iterations=2))
        if 0.27 < cut.mean() < 0.94:
            mask = cut
    if not mask.any():
        mask[:] = True
    y, x = np.nonzero(mask)
    ys = slice(y.min(), y.max() + 1)
    xs = slice(x.min(), x.max() + 1)
    rgba = rgba[ys, xs].copy()
    mask = mask[ys, xs]
    rgba[:, :, 3] = mask * 255
    hh, ww = mask.shape
    scale = 3.7 / max(hh, ww * 0.84)
    wt = ww * scale
    ht = hh * scale
    nx = 56 if key[0] in "HD" else 30
    ny = max(13, min(75, round(nx * hh / ww)))
    u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1))
    ix = np.rint(u * (ww - 1)).astype(int)
    iy = np.rint((1 - v) * (hh - 1)).astype(int)
    rgb = rgba[:, :, :3].astype(float) / 255
    lum = rgb @ np.array([0.25, 0.60, 0.15])
    dist = distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1] / max(ww, hh)
    height = (
        0.045 + 0.065 * gaussian_filter(lum, 1) + 0.075 * np.exp(-(((dist - 0.024) / 0.014) ** 2))
    )
    if device or key in ("H2655", "H2573"):
        height += (
            0.13
            * (0.5 + 0.5 * np.cos((np.indices(mask.shape)[1] / ww - 0.5) * 3.7))
            * np.clip(dist * 7, 0, 1)
        )
    z = height[iy, ix]
    P = np.stack(((u - 0.5) * wt, (v - 0.5) * ht, z), 2)
    pts = np.concatenate((P, u[:, :, None], (1 - v)[:, :, None], np.zeros((*u.shape, 1))), axis=2)
    cells = mask[
        np.rint((iy[1:, 1:] + iy[:-1, :-1]) * 0.5).astype(int),
        np.rint((ix[1:, 1:] + ix[:-1, :-1]) * 0.5).astype(int),
    ]
    ids = np.arange((nx + 1) * (ny + 1)).reshape(ny + 1, nx + 1)
    a, b, c, d = ids[:-1, :-1], ids[:-1, 1:], ids[1:, 1:], ids[1:, :-1]
    ind = np.stack((a, b, c, a, c, d), axis=2)[cells].reshape(-1)
    front = pts.reshape(-1, 6)
    back = front.copy()
    back[:, 2] = -0.14
    back[:, 5] = 1
    geom = [front[ind], back[ind[::-1]]]
    bordered = np.pad(cells, 1)
    for E, F, adj in [
        (a, b, bordered[:-2, 1:-1]),
        (b, c, bordered[1:-1, 2:]),
        (c, d, bordered[2:, 1:-1]),
        (d, a, bordered[1:-1, :-2]),
    ]:
        edges = cells & ~adj
        A = front[E[edges]].copy()
        B = front[F[edges]].copy()
        C = back[F[edges]].copy()
        D = back[E[edges]].copy()
        for e in (A, B, C, D):
            e[:, 5] = 1
        geom.append(np.stack((A, B, C, A, C, D), 1).reshape(-1, 6))
    rng = np.random.default_rng(int(key[1:]) + 788)
    yy, xx = np.nonzero(mask)
    gradient = np.hypot(*np.gradient(lum))
    weight = 0.12 + np.minimum(2.5, gradient * 14) + 1.5 * np.exp(-dist / 0.012)
    take = rng.choice(
        len(xx), 1750 if key[0] in "HD" else 490, p=weight[yy, xx] / weight[yy, xx].sum()
    )
    xx = xx[take]
    yy = yy[take]
    xyz = np.c_[
        (xx / max(1, ww - 1) - 0.5) * wt, (0.5 - yy / max(1, hh - 1)) * ht, height[yy, xx] + 0.009
    ]
    grain = np.c_[xyz, rgb[yy, xx], rng.random((len(xx), 4))]
    return np.vstack(geom).astype("f4"), rgba, np.repeat(grain.astype("f4"), 6, axis=0), wt, ht
