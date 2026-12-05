"""Featureless light figures built from smooth volumes on the existing skeletons."""

import numpy as np


def silhouette(points, joints, up, forward):
    """Return a plain head and trunk, soft limbs, and weights for the pose rig."""
    pieces = []
    width = np.linalg.norm(points["shoulder0"] - points["shoulder1"])

    def oval(start, end, across, depth, weights, profile=None):
        center = (start + end) * .5
        axis = end - start
        half = np.linalg.norm(axis) * .5
        axis /= 2 * half
        side = np.cross(axis, forward)
        if np.linalg.norm(side) < .1:
            side = np.cross(axis, up)
        side /= np.linalg.norm(side)
        back = np.cross(side, axis)
        rings, sides = 20, 28
        latitude = np.linspace(-np.pi / 2, np.pi / 2, rings)
        longitude = np.arange(sides) * (2 * np.pi / sides)
        levels = np.sin(latitude)
        radius = np.cos(latitude)
        gradient = levels
        if profile is not None:
            height, taper = zip(*profile)
            levels = np.linspace(-1., 1., rings)
            radius = np.interp(levels, height, taper)
            gradient = -np.gradient(radius, levels) * across / half
        u, v = np.cos(longitude), np.sin(longitude)
        h = np.broadcast_to(levels[:, None], (rings, sides))
        radial = u[:, None]*across*side + v[:, None]*depth*back
        vertex = center + h[..., None]*half*axis + radius[:, None, None]*radial
        direction = u[:, None]/across*side + v[:, None]/depth*back
        if profile is None:
            normal = h[..., None]/half*axis + radius[:, None, None]*direction
        else:
            normal = gradient[:, None, None]*axis + (across*direction)[None, :, :]
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
        stretch = np.clip((h + .55) / 1.10, 0, 1)
        stretch = stretch * stretch * (3 - 2 * stretch)
        indices = np.broadcast_to(weights, (rings, sides, 2))
        weight = np.stack((1 - stretch, stretch), axis=-1)
        grid = np.arange(rings * sides, dtype="i4").reshape(rings, sides)
        a, c = grid[:-1], grid[1:]
        b, d = np.roll(a, -1, axis=1), np.roll(c, -1, axis=1)
        faces = np.stack((a, b, c, c, b, d), axis=-1)
        pieces.append((vertex.reshape(-1, 3), normal.reshape(-1, 3), indices.reshape(-1, 2),
                       weight.reshape(-1, 2), faces.reshape(-1, 3)))

    def limb(a, b, span, spread, to=None):
        start, end = points[a], points[b]
        delta = end - start
        oval(start - delta * spread, end + delta * spread, width * span,
             width * span * .92, (joints[a], joints[to or a]))

    hips = (points["hip0"] + points["hip1"]) * .5
    shoulders = (points["shoulder0"] + points["shoulder1"]) * .5
    tunic = [(-1.,.02),(-.93,.64),(-.86,1.),(-.68,1.),(.42,.88),
             (.67,.88),(.80,.79),(.91,.55),(1.,.02)]
    oval(hips - up * width * .76, shoulders + up * width * .30, width * .51,
         width * .27, (joints["trunk"], joints["chest"]), tunic)
    head = points["head"]
    oval(shoulders - up * width * .05, head + up * width * .21, width * .16, width * .15,
         (joints["chest"], joints["head"]))
    oval(head - up * width * .015, head + up * width * .69, width * .235, width * .215,
         (joints["head"], joints["head"]))

    for side in ("0", "1"):
        shoulder, elbow, wrist, finger, hip, knee, ankle, toe = (
            name + side for name in ("shoulder", "elbow", "wrist", "finger", "hip", "knee", "ankle", "toe"))
        limb(shoulder, elbow, .143, .24, elbow)
        limb(elbow, wrist, .104, .24, wrist)
        limb(wrist, finger, .087, .34)
        limb(hip, knee, .183, .24, knee)
        limb(knee, ankle, .124, .24, ankle)
        limb(ankle, toe, .093, .40)

    vertices, normals, bones, weights, faces = zip(*pieces)
    offsets = np.cumsum([0] + [len(v) for v in vertices[:-1]])
    return (np.concatenate(vertices).astype("f4"), np.concatenate(normals).astype("f4"),
            np.concatenate(bones), np.concatenate(weights).astype("f4"),
            np.concatenate([face + index for face, index in zip(faces, offsets)]))
