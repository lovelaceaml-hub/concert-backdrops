"""A camera path at constant focal length through one logarithmic arm, in world units."""

import json
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator

W = Path("/private/tmp/s10-inside")
config = json.loads((W / "entrance.json").read_text())
SCALE = 29.0
R = config["radius"] * SCALE
ANGLE = config["angle"]
pitch = 2.05


def axes(z):
    radius = max(14.0, R + z / np.hypot(1, pitch))
    phi = ANGLE + pitch * np.log((radius + 0.45 * SCALE) / (R + 0.45 * SCALE))
    c, s = np.cos(phi), np.sin(phi)
    rate = pitch * radius / (radius + 0.45 * SCALE)
    back = np.array([c - rate * s, 0.0, s + rate * c]) / np.hypot(1.0, rate)
    right = np.array([back[2], 0.0, -back[0]])
    return np.array([radius * c, 0.0, radius * s]), np.stack((right, [0.0, 1.0, 0.0], back), axis=1)


def point(p):
    at, axes_ = axes(p[2])
    return at + axes_[:, 0] * p[0] + axes_[:, 1] * p[1]


def frame(m):
    at, basis = axes(m[2, 3])
    result = m.copy()
    result[:3, :3] = basis @ m[:3, :3]
    result[:3, 3] = point(m[:3, 3])
    return result


def ease(u):
    v = float(np.clip(u, 0, 1))
    return v**3 * (10.0 + v * (-15.0 + v * 6.0))


class Dolly:
    def __init__(self, shots, features, cues, labels):
        clock = 0
        keys = []
        self.offset = []

        def put(t, eye, aim):
            keys.append((t, *eye, *aim))

        for i, sh in enumerate(shots):
            a, b = sh["first_frame"], sh["end_frame"]
            dt = b - a
            self.offset.append(clock - a)
            _, x, y, z, side = features[i]
            if sh["focus"] in labels:
                begin, finish, release = cues[i]
                sgn = -1 if i % 4 == 1 else 1
                put(
                    clock + max(4, begin - a),
                    [x - 0.97 * sgn, y + 0.24, z + 6.63],
                    [x - 0.26, y - 0.14, z],
                )
                put(
                    clock + release - a,
                    [x - 0.25 * sgn, y + 0.30, z + 6.42],
                    [x - 0.26, y - 0.14, z],
                )
            else:
                if i == 0:
                    put(clock, [x - 3, y + 1, z + 17], [x - 0.6, y, z - 6])
                put(clock + dt * 0.36, [x - 2.9, y + 0.95, z + 9.3], [x - 0.75, y + 0.15, z - 4.3])
                put(clock + dt * 0.82, [x - 3.1, y + 0.88, z + 0.5], [x - 1.3, y + 0.35, z - 13.8])
            clock += dt
        _, x, y, z, _ = features[len(shots) - 1]
        put(clock, [x - 1.9, y + 3.8, z - 8.0], [x - 1.1, y + 1.0, z - 26.0])
        grid = np.array(keys)
        self.motion = PchipInterpolator(grid[:, 0], grid[:, 1:], axis=0)

    def at(self, n, i):
        local = self.motion(n + self.offset[i])
        return local[:3], local[3:]
