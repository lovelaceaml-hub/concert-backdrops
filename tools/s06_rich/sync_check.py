"""Song 6 rich film: measures the music sync of the film's reactive elements (no graphics needed).

For every frame at 60 fps it samples the point sets that react to single hits (lake rings, water glints, ray
glitter, piano motes) and the field glint level, finds each element's brightness peaks, and compares them with
the measured hit times: a peak "matches" when it falls on the first frame at or after the hit (within one frame).
Prints events per minute (distinct audio-driven moments the picture reacts to) and the match rates.

Run from engine/: SONG=s06_rich_seeds python ../tools/s06_rich/sync_check.py
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.getcwd())
import songs.s06_rich_seeds as R  # noqa: E402

FPS = 60.0


def energy(batches):
    if batches is None:
        return 0.0
    if isinstance(batches, dict):
        batches = [batches]
    tot = 0.0
    for b in batches:
        a = np.asarray(b.get("alpha", 1.0), float)
        n = len(b["pos"])
        tot += float(np.sum(a) if a.ndim else a * n)
    return tot


def peaks_match(elem, name, t0, t1, gate):
    ts, _, _ = R.M.hits(name, t0, t1, gate)
    ok = 0
    worst = 0.0
    for th in ts:
        f0 = int(np.ceil(th * FPS - 1e-9))
        frames = np.arange(f0 - 3, f0 + 6)
        e = np.array([energy(elem.sample(f / FPS)) for f in frames])
        d = np.diff(e)
        # the frame where the element jumps up the most is its onset; the hit frame is f0
        k = int(frames[1:][np.argmax(d)])
        err = abs(k - f0) / FPS
        worst = max(worst, err)
        ok += err <= 1.0 / FPS + 1e-9
    return dict(hits=len(ts), matched=ok, worst_ms=round(1000 * worst, 1))


def main():
    end = R.END
    out = {"report": R.sync_report()}
    out["lake rings (low drum)"] = peaks_match(R.HitRings(0.0, end), "low_drum", 0.0, end, 0.35)
    out["water glints (snare)"] = peaks_match(R.WaterGlints(0.0, end), "snare", 0.0, end, 0.3)
    out["ray glitter (cymbal)"] = peaks_match(R.RayGlitter(0.0, end), "cymbal", 0.0, end, 0.2)
    out["motes (piano and strings)"] = peaks_match(R.NoteMotes(R.NEAR, 0.0, end), "tonal", 0.0, end, 0.0)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
