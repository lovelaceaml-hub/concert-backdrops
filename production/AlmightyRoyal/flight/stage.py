"""Sample the concert's original architecture in the coordinates in which Song 11 shot it."""

from pathlib import Path
import sys
import numpy as np
from PIL import ImageFont

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "profile"))
import march as m
from source import root
from geometry import vec

work = Path("/private/tmp/s11-flight")
work.mkdir(exist_ok=True)


def prepare():
    out = work / "architecture.npy"
    if out.exists():
        return out
    city = m.song.S_CHURCH
    zion = m.song.S_ZION
    district = m.song.S_CHURCHES
    city._font = lambda size: ImageFont.truetype(
        str(root / "tools/mgl/type/jost-latin-500-normal.ttf"), size
    )
    data = []

    def add(b, gain):
        a = vec(b["pos"])
        if not len(a):
            return
        end = vec(b.get("pos2", a))
        col = np.broadcast_to(b["color"], a.shape)
        width = np.broadcast_to(b.get("size", 0.4), (len(a),))
        strength = np.broadcast_to(b.get("alpha", 1.0), (len(a),)) * np.broadcast_to(
            b.get("emit", 1.0), (len(a),)
        )
        k = np.clip(np.ceil(np.linalg.norm(end - a, axis=1) * 1.9).astype(int), 1, 220)
        idx = np.repeat(np.arange(len(a)), k)
        u = (np.arange(len(idx)) - np.repeat(np.cumsum(k) - k, k) + 0.5) / k[idx]
        pos = a[idx] + (end - a)[idx] * u[:, None]
        shade = np.clip(col[idx], 0.008, 1.8) * (gain * np.minimum(2.0, strength[idx]))[:, None]
        data.append(vec(np.c_[pos, shade, np.clip(width[idx], 0.16, 2.5)]))

    for batches, mul in zip(zion._mountain(), [0.29, 0.17, 0.41]):
        for b in batches:
            add(b, mul)
    for batches, mul in zip(zion._city_parts(), [0.40, 0.29, 0.4, 0.045]):
        for b in batches:
            add(b, mul)
    for k, batches in enumerate(city._church()[:3]):
        for b in batches:
            add(b, 0.35 if k == 0 else 1.05)
    district.CHURCHES[:] = district._layout()
    for i, c in enumerate(district.CHURCHES):
        if not c.get("city") and abs(c["base"][0]) > 600:
            continue
        for part in ("frame", "win"):
            for b in district.ChurchLight(i, part).b:
                if b.get("kind") != "soft":
                    add(b, 0.67 if part == "frame" else 0.83)
    pts = np.concatenate(data)
    tmp = out.with_suffix(".partial.npy")
    np.save(tmp, pts)
    tmp.replace(out)
    print(
        len(pts),
        "original architecture particles",
        len(district.CHURCHES),
        "church placements",
        flush=True,
    )
    return out


if __name__ == "__main__":
    prepare()
