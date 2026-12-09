import json
import numpy as np
from film import Constellations, out, pool, shots


def main():
    f = Constellations(320, 180)
    seconds = {key: 0.0 for key in pool}
    for i, sh in enumerate(shots):
        k, _ = f.route[i]
        stations = [(name, matrix) for name, matrix in f.placements[k] if name in seconds]
        keys = [name for name, m in stations]
        mats = np.stack([m for name, m in stations])
        center = mats[:, :, 3]
        edge = center + 1.45 * mats[:, :, 1]
        side = center + 1.35 * mats[:, :, 0]
        for n in range(sh["first_frame"], sh["end_frame"], 12):
            vp = f.frame(n, i, True)
            h = center @ vp.T
            xy = h[:, :2] / np.maximum(0.001, h[:, 3:])
            on = (h[:, 3] > 1.4) & (abs(xy[:, 0]) < 0.91) & (abs(xy[:, 1]) < 0.89)
            # Require the entire center to be on screen and enough angular size to distinguish the silhouette.
            v = edge @ vp.T
            w = side @ vp.T
            height = abs(v[:, 1] / np.maximum(0.001, v[:, 3]) - xy[:, 1]) * 720
            width = abs(w[:, 0] / np.maximum(0.001, w[:, 3]) - xy[:, 0]) * 1280
            on &= (height > 25) & (width > 17)
            for name in {keys[j] for j in np.flatnonzero(on)}:
                seconds[name] += 0.2
    print(
        "In-frame record bounds at 720p:",
        sum(v >= 1.0 for v in seconds.values()),
        "above one second;",
        len(seconds),
        "documented records.",
        flush=True,
    )
    (out / "visibility.json").write_text(json.dumps(seconds))


if __name__ == "__main__":
    main()
