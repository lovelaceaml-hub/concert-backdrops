"""Lighting cues and physical camera coverage for the First Light color edition."""

import numpy as np
from scipy.interpolate import PchipInterpolator

# Linear light, with a saturated body color and a contrasting bright edge.
COLORS = {
    "sapphire": ((0.018, 0.094, 0.91), (0.035, 0.81, 1.25)),
    "jade": ((0.014, 0.39, 0.17), (0.16, 1.04, 0.58)),
    "rose": ((0.64, 0.033, 0.14), (1.24, 0.26, 0.19)),
    "amethyst": ((0.25, 0.026, 0.64), (0.99, 0.18, 0.67)),
    "lagoon": ((0.007, 0.36, 0.43), (0.10, 0.98, 1.22)),
    "amber": ((0.66, 0.12, 0.017), (1.20, 0.67, 0.14)),
    "iris": ((0.08, 0.09, 0.68), (0.57, 0.37, 1.17)),
}
CUES = [
    (0, "sapphire"),
    (38, "iris"),
    (52, "lagoon"),
    (68, "jade"),
    (82, "amethyst"),
    (98, "sapphire"),
    (109, "rose"),
    (123, "lagoon"),
    (136, "jade"),
    (148, "amber"),
    (159, "rose"),
    (174, "amethyst"),
    (187, "iris"),
    (198, "lagoon"),
    (205, "amber"),
]


def palette(t):
    index = max(i for i, (start, _) in enumerate(CUES) if start <= t)
    start, name = CUES[index]
    prev = COLORS[CUES[max(index - 1, 0)][1]]
    weight = np.clip((t - start) / 2.7, 0.0, 1.0)
    weight = weight * weight * (3.0 - 2.0 * weight)
    return tuple(
        tuple((1.0 - weight) * np.array(a) + weight * np.array(b))
        for a, b in zip(prev, COLORS[name])
    )


# Eye and subject positions share the stage. One curve per type of shot, with a
# reading pause after the actual material arrives. The camera never follows loudness.
# columns: eye x,y,z, look x,y,z, lens, bank
COVERAGE = {
    "reveal": [
        [-7, 3.4, 9, -0.4, 2.1, 0, 49, -6],
        [-3.0, 2.8, 8.0, -0.35, 2.1, 0, 44, -3],
        [-0.9, 2.45, 6.6, -0.35, 2.10, 0, 42, 0],
        [0.2, 2.5, 6.1, -0.25, 2.10, 0, 41, 0],
        [3.9, 3.4, 3.8, 1.3, 2.45, -2, 51, 4],
    ],
    "jib": [
        [2.8, 8.6, 6.4, 0.0, 1.85, 0, 58, 2],
        [2.0, 5.8, 7.3, -0.25, 1.9, 0, 49, 1],
        [1.1, 2.8, 6.8, -0.34, 2.15, 0, 43, 0],
        [0.8, 2.45, 6.3, -0.30, 2.12, 0, 42, 0],
        [-1.3, 1.0, 3.4, -0.7, 2.0, -1, 48, -4],
    ],
    "rise": [
        [-4.0, -0.95, 5.2, -0.2, 2.45, 0, 65, -5],
        [-2.7, 0.25, 6.5, -0.28, 2.2, 0, 53, -3],
        [-0.5, 1.7, 6.6, -0.28, 2.12, 0, 43, 0],
        [0.85, 2.45, 6.5, -0.30, 2.14, 0, 43, 0],
        [3.6, 4.9, 4.4, 0.5, 2.75, -1, 51, 5],
    ],
    "reverse": [
        [2.65, 2.65, 2.95, 0.85, 2.40, 0.2, 48, 3],
        [1.85, 2.6, 5.5, 0.25, 2.18, 0, 48, 1],
        [0.8, 2.7, 7.15, -0.34, 2.13, 0, 43, 0],
        [-0.55, 2.8, 6.82, -0.42, 2.14, 0, 42, 0],
        [-3.5, 2.6, 6.35, -1.0, 2.0, -0.9, 48, -4],
    ],
    "cross": [
        [7.0, 2.6, 6.0, 0.55, 2.2, 0, 55, 4],
        [3.6, 2.3, 7.1, 0.25, 2.2, 0, 48, 2],
        [1.0, 2.45, 6.8, -0.24, 2.14, 0, 42, 0],
        [-1.1, 2.6, 6.3, -0.34, 2.13, 0, 42, 0],
        [-5.8, 2.9, 4.5, -2.1, 2.1, -1.6, 53, -5],
    ],
    "detail": [
        [-3.1, 4.3, 6.3, -0.15, 2.3, 0, 55, -4],
        [-1.45, 3.1, 7.05, -0.24, 2.18, 0, 48, -1],
        [0.35, 2.55, 6.8, -0.32, 2.12, 0, 43, 0],
        [1.15, 2.5, 5.65, -0.1, 2.12, 0, 40, 0],
        [2.35, 2.15, 3.9, 0.65, 2.10, 0, 38, 0],
    ],
}
CAMERAS = {
    1: "reveal",
    3: "reverse",
    5: "jib",
    7: "cross",
    9: "rise",
    11: "reverse",
    13: "jib",
    15: "cross",
    17: "detail",
    19: "rise",
    21: "reveal",
    23: "cross",
    25: "detail",
    27: "reverse",
}


def camera_curves(beats):
    return {
        i: PchipInterpolator([a, strike, solid, release, b - 1], COVERAGE[CAMERAS[i]])
        for i, (a, b, strike, solid, release) in beats.items()
        if i in CAMERAS
    }


# Return to the physical device after the complete exhibit has been held on screen.
INSERTS = {9: 4747, 25: 10659, 27: 11268}
DETAIL_LENS = {
    9: (-1.75, 1.4, 2.65, 6.25),
    25: (1.35, -1.1, 2.45, 6.15),
    27: (-1.25, 1.5, 2.35, 6.45),
}
