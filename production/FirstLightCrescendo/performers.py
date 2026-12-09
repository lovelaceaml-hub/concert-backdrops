"""Seat additional sections on curved wings and retain a single conductor."""

import numpy as np
from scipy.spatial import cKDTree
from architecture import yaw
import ensemble as cast

stage = cast.stage
origin = stage._P(0, 0, 0)
ranks = {}
for group, places in [("choir", stage.CHOIR_ALL), ("orchestra", stage.ORCH_P - origin)]:
    places = np.asarray(places)
    layout = places[:, [0, 2]]
    # Some versions of the stage express chorus rows in world coordinates.
    if np.median(abs(layout[:, 1])) > 55:
        layout = (places - origin)[:, [0, 2]]
    order = np.argsort(abs(layout[:, 0]) + 0.33 * abs(layout[:, 1] - np.median(layout[:, 1])))
    ranks[group] = (cKDTree(layout), np.argsort(order) / len(order))
sections = {
    1712: (0.24, 0),
    3187: (0.46, 0),
    5328: (0.65, 0),
    5498: (0.83, 0),
    7494: (1.0, 0),
    9238: (1.0, 2),
    10802: (1.0, 4),
}
owners = {}


def pose(t, a):
    data = cast.snapshot(t)
    result = {}
    fraction, _ = sections[a]
    for (name, j), arr in data.items():
        lead = name in ("baton", "conductor")
        if fraction < 1 and not lead and len(arr):
            group = "orchestra" if name in ("instruments", "orchestra") else "choir"
            key = (a, name, j, len(arr))
            if key not in owners:
                tree, rank = ranks[group]
                _, idx = tree.query((arr[:, :3] - origin)[:, [0, 2]])
                owners[key] = rank[idx] < fraction
            arr = arr[owners[key]]
        result[("zlead" if lead else "section", name, j)] = arr
    return result


def stage_matrices(a):
    matrices = [np.eye(4)]
    for x, y, z, angle, scale in [
        (-22.0, 2.1, -5.0, 0.43, 0.77),
        (22.0, 2.1, -5.0, -0.43, 0.77),
        (-41.0, 4.1, -13.0, 0.70, 0.68),
        (41.0, 4.1, -13.0, -0.70, 0.68),
    ][: sections[a][1]]:
        m = np.eye(4)
        m[:3, :3] = yaw(angle) * scale
        m[:3, 3] = [x, y, z]
        matrices.append(m)
    return matrices


def lead_points(left, right):
    total = 0
    for key in left.keys() | right.keys():
        if key[0] != "zlead":
            continue
        a = len(left.get(key, ()))
        b = len(right.get(key, ()))
        total += a if a == b else a + b
    return total
