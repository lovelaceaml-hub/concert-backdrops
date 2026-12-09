"""The four logarithmic arms and the warm stellar bulge from the First Light swarm."""

import numpy as np


def coordinates(a, b):
    radius = 0.28 + a[:, 0] ** 0.72 * 19.0
    arm = np.floor(a[:, 1] * 4.0)
    az = (
        arm * np.pi * 0.5 + 2.05 * np.log(radius + 0.45) + (a[:, 2] - 0.5) * (0.28 + 0.62 * a[:, 0])
    )
    y = (b[:, 2] - 0.5) * (0.45 + 0.058 * radius)
    core = b[:, 3] > 0.935
    radius[core] = a[core, 0] ** 1.7 * 4.0
    az[core] = a[core, 1] * 2 * np.pi
    y[core] = (b[core, 1] - 0.5) * (2.5 - 0.4 * radius[core])
    return np.c_[radius * np.cos(az), y, radius * np.sin(az)], radius


def transform(at, scale, angle, bank, phase):
    c, s = np.cos(phase), np.sin(phase)
    spin = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    ca, sa = np.cos(angle), np.sin(angle)
    tilt = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    cb, sb = np.cos(bank), np.sin(bank)
    roll = np.array([[cb, -sb, 0], [sb, cb, 0], [0, 0, 1]])
    m = np.eye(4)
    m[:3, :3] = scale * (roll @ tilt @ spin)
    m[:3, 3] = at
    return m
