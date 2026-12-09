"""Sample the actual perimeter, frame moulding, lettering and engraving as individual stars."""

import numpy as np
from PIL import Image
from scipy.ndimage import (
    gaussian_filter,
    sobel,
    map_coordinates,
    binary_erosion,
    binary_propagation,
    binary_closing,
    binary_fill_holes,
)


def trace(rgba, seed, amount=4600):
    im = Image.fromarray(rgba).convert("RGBA")
    im.thumbnail((480, 480))
    pix = np.asarray(im)
    rgb = pix[:, :, :3].astype("f4") / 255
    mask = pix[:, :, 3] > 90
    h, w = mask.shape
    lum = rgb @ np.array([0.29, 0.56, 0.15])
    l = gaussian_filter(lum, 0.83)
    gx = sobel(l, axis=1)
    gy = sobel(l, axis=0)
    mag = np.hypot(gx, gy)
    y, x = np.indices(l.shape)
    dy = gy / (mag + 1e-8)
    dx = gx / (mag + 1e-8)
    ridges = (mag >= map_coordinates(mag, [y + dy, x + dx], order=1)) & (
        mag >= map_coordinates(mag, [y - dy, x - dx], order=1)
    )
    outline = mask & ~binary_erosion(mask)
    interior = ridges & mask & ~outline & (mag > max(0.095, np.quantile(mag[mask], 0.52)))
    rng = np.random.default_rng(seed)

    def sample(sel, count):
        yy, xx = np.where(sel)
        if len(xx) == 0:
            return np.empty((0, 2))
        k = rng.choice(len(xx), count, replace=count > len(xx))
        return np.c_[yy[k], xx[k]] + rng.uniform(-0.48, 0.48, (count, 2))

    n = int(amount * 0.26)
    edges = sample(outline, n)
    core = sample(interior, amount - n)
    coords = np.vstack((edges, core))
    scale = 3.7 / max(h, w * 0.84)
    cy, cx = coords.T
    depth = 0.105 + 0.042 * map_coordinates(lum, [cy, cx], order=1, mode="nearest")
    # Return edge of the frame on the near perimeter gives depth in banking shots.
    depth[:n] -= (rng.random(n) < 0.29) * 0.17
    xyz = np.c_[(cx - (w - 1) * 0.5) * scale, ((h - 1) * 0.5 - cy) * scale, depth]
    return np.c_[xyz, rng.random((len(xyz), 4))].astype("f4")


def thumbnail(path):
    im = Image.open(path).convert("RGBA")
    im.thumbnail((400, 400))
    pix = np.array(im)
    if np.min(pix[:, :, 3]) > 220:
        light = pix[:, :, :3].min(2) > 226
        seed = np.zeros_like(light)
        seed[[0, -1]] = light[[0, -1]]
        seed[:, [0, -1]] = light[:, [0, -1]]
        mask = binary_fill_holes(
            binary_closing(~binary_propagation(seed, mask=light), iterations=1)
        )
        if 0.28 < mask.mean() < 0.96:
            pix[:, :, 3] = mask * 255
    yy, xx = np.where(pix[:, :, 3] > 110)
    return pix[yy.min() : yy.max() + 1, xx.min() : xx.max() + 1]
