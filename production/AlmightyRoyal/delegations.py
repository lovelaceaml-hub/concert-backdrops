"""Animated ranks extending the existing march into the foreground, outer wings and horizon."""

import numpy as np
import moderngl as gl
from scipy.spatial import cKDTree
from geometry import CASTVS, buffer, vec, setu


class Delegations:
    def __init__(self, c, proc, frag, points):
        rng = np.random.default_rng(11663)
        colors = np.array(
            [
                [0.67, 0.78, 0.99],
                [0.84, 0.68, 0.67],
                [0.53, 0.73, 0.82],
                [0.94, 0.78, 0.53],
                [0.71, 0.61, 0.88],
                [0.65, 0.82, 0.74],
                [0.91, 0.79, 0.80],
            ]
        )
        rows = []
        for side in [-1, 1]:
            for j in range(147):
                z = -78 + j * 1.35
                for k in range(77):
                    # A few narrower lanes divide the delegations into readable companies.
                    if j % 29 in (23, 24) or k % 22 == 19:
                        continue
                    if rng.random() < 0.068:
                        continue
                    x = side * (
                        6.3
                        + 1.26 * k
                        + 0.56 * np.sin(j * 0.084)
                        + 0.55 * (j % 2)
                        + 0.47 * (k // 14)
                    )
                    color = colors[(k // 8 + j // 18 + (side > 0) * 3) % len(colors)] * rng.uniform(
                        0.75, 1.13
                    )
                    rows.append(
                        [
                            x + rng.uniform(-0.20, 0.20),
                            0,
                            z + rng.uniform(-0.26, 0.26),
                            rng.random(),
                            *color,
                        ]
                    )
        rows = np.array(rows)
        existing = cKDTree(proc.PROC_P[:, [0, 2]])
        self.rows = vec(rows[existing.query(rows[:, [0, 2]])[0] > 0.80])
        shader = (
            CASTVS.replace("if(v.w<.25)", "tint*=smoothstep(3.5,8.,v.w); if(v.w<3.5)")
            .replace("(.026+.011*k)", "(.027+.018*k)")
            .replace("sparkle=step(.982,k)*.40", "sparkle=step(.958,k)*.74")
        )
        self.program = c.program(vertex_shader=shader, fragment_shader=frag)
        self.bands = []
        self.last = -1
        self.bins = []
        for skip in [3, 12, 48]:
            inst = c.buffer(reserve=self.rows.nbytes, dynamic=True)
            va = c.vertex_array(
                self.program,
                [
                    (buffer(c, np.arange(0, points, skip)), "f", "pointId"),
                    (inst, "4f 3f /i", "base", "dye"),
                ],
            )
            self.bands.append((inst, va))

    def draw(self, cam, n, vp, phase, tr, tex, frames, royal):
        if n // 6 != self.last:
            p = self.rows[:, :3] + [0, 0.9, tr]
            xy, depth = cam.project(p)
            visible = (
                (depth > 3)
                & (depth < 275)
                & (xy[:, 0] > -0.16)
                & (xy[:, 0] < 1.16)
                & (xy[:, 1] > -0.16)
                & (xy[:, 1] < 1.16)
            )
            if royal:
                visible &= (
                    (abs(self.rows[:, 0]) > 9)
                    & (depth > 18)
                    & (depth < 93)
                    & (np.arange(len(depth)) % 3 == 0)
                )
            self.bins = []
            for (lo, hi), (bo, va) in zip([(0, 25), (25, 61), (61, 275)], self.bands):
                ids = visible & (depth >= lo) & (depth < hi)
                selected = self.rows[ids]
                if len(selected):
                    bo.write(selected.tobytes())
                self.bins.append(len(selected))
            self.last = n // 6
        tex.use(0)
        setu(
            self.program,
            vp=vp,
            phase=phase,
            travel=tr,
            height=1080.0,
            mirror=1.0,
            stride=0,
            frames=frames,
        )
        for (buf, va), count in zip(self.bands, self.bins):
            if count:
                va.render(gl.POINTS, instances=count)
