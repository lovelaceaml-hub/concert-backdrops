"""Match the entrance to the original animated galaxy camera and descend to a foreground arm."""

from pathlib import Path
import sys, json, numpy as np

p = Path(__file__).resolve().parent
sys.path.insert(0, str(p.parent / "FirstLight"))
from camera import camera
from render import view_matrix
from scipy.spatial.transform import Rotation

w = Path("/private/tmp/s10-inside")
# The reference frame matches original 1:26.35. It appears 38 frames into the entrance.
start = 85.7166666667
lock = start + 0.85
scale = 29.0
orient = (
    Rotation.from_rotvec([0, 0, -0.19]).as_matrix()
    @ Rotation.from_rotvec([-0.31, 0, 0]).as_matrix()
)


def at(t):
    _, e, a, f, bank = camera(t, None)
    fw, rt, up, ln, vp = view_matrix(e, a, f, bank)
    eye, target = orient.T @ e * scale, orient.T @ a * scale
    direction = (target - eye) / np.linalg.norm(target - eye)
    right = np.cross(direction, [0, 1, 0])
    right /= np.linalg.norm(right)
    sky = np.cross(right, direction)
    actual = orient.T @ rt
    roll = np.rad2deg(np.arctan2(actual @ sky, actual @ right))
    return [eye.tolist(), target.tolist(), f, roll], vp


def main():
    rec, vp = at(lock)
    options = []
    for r in np.arange(9.2, 16, 0.18):
        for arm in range(4):
            theta = 2.05 * np.log(r + 0.45) + arm * np.pi / 2 + lock * 0.031
            pt = np.array([r * np.cos(theta), 0, r * np.sin(theta)])
            clip = vp @ np.r_[orient @ pt, 1.0]
            if clip[3] < 4:
                continue
            xy = clip[:2] / clip[3]
            score = np.linalg.norm(xy - [0.28, 0.02]) + 0.025 * abs(r - 12.2)
            options.append((score, r, theta, xy.tolist()))
    _, r, theta, xy = min(options)
    cams = [at(start + min(j / 60, 1.60))[0] for j in range(256)]
    (w / "entrance.json").write_text(
        json.dumps(dict(source=start, time=lock, radius=r, angle=theta, ndc=xy, camera=cams))
    )
    print("Arm radius and its screen position", r, xy)


if __name__ == "__main__":
    main()
