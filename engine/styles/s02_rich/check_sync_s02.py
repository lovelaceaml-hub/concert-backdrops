"""Measure how closely the Song 2 film follows the music.

1. Events: counts every distinct audio-driven event the picture reacts to (beats, downbeats, accompaniment
   notes, high and low string hits, sung words, percussion gusts) and reports events per minute.
2. Rendered peaks: renders the frames round a sample of measured hits of each kind and finds the frame where
   the picture changes most (in the region that hit drives). It passes when that frame is the hit's own first
   frame (within one frame at 60 fps).

    python engine/styles/s02_rich/check_sync_s02.py [--per-kind 6] [--out sync_check.json]
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plan_s02 as PLAN  # noqa: E402

R = PLAN.R
FPS = 60


def events():
    end = PLAN.MUSIC_END
    fam = {
        "beats (seed heartbeat, rose and hearts breathe, people glow)": [b for b in R.beats if b < end],
        "downbeats (paint drops, rings in the earth, rays, hands, wreath)": [b for b in R.downbeats if b < end],
        "accompaniment notes (blooms along the sky)": [h for h, s in R.hits("other") if s >= 0.12],
        "high strings (stars flare, frost glints, gusts, ribbons)": [h for h, s in R.hits("strings_high") if s >= 0.4],
        "low strings (rings through the earth)": [h for h, s in R.hits("strings_low", PLAN.SEED_DROP) if s >= 0.3],
        "sung words (motes of light, lantern flares)": list(R.word_starts),
        "percussion (snow gusts)": [h for h, s in R.hits("drums") if s >= 0.2],
    }
    allt = sorted(set(round(t, 2) for v in fam.values() for t in v))
    return fam, allt


def rendered(per_kind):
    from film_s02 import Painter
    w, h = 960, 540
    P = Painter(w, h)

    def region(x, y, r, t):
        st = PLAN.state(t)
        z, (px, py) = st["uZoom"], st["uPan"]
        sx_, sy_ = (x - px) * z, (y - py) * z            # the near layer: p = s0 / zoom + pan
        cx, cy = sx_ * h + w / 2, h / 2 - sy_ * h
        rr = r * h
        return (max(0, int(cy - rr)), min(h, int(cy + rr)), max(0, int(cx - rr)), min(w, int(cx + rr)))

    def where(kind, t):
        """The part of the picture this kind of hit drives (picture coordinates of the effect)."""
        if kind == "accompaniment note":
            return (-0.80 + 1.60 * ((t * 0.071) % 1.0), 0.30 + 0.07 * math.sin(t * 0.9), 0.06)
        if kind == "sung word":
            x, y = PLAN._voice_source(t)
            return (x, y, 0.05)
        if kind in ("low strings",) or abs(t - PLAN.SEED_DROP) < 0.01 or abs(t - PLAN.SEED_BURST) < 0.01:
            return (PLAN.SEED[0], PLAN.SEED[1], 0.12)
        if abs(t - PLAN.FULL_BLOOM) < 0.01:
            return (PLAN.ROSE[0], PLAN.ROSE[1], 0.25)
        return None
    picks = {
        "downbeat": [b for b in R.downbeats if 20 < b < 170][::12][:per_kind],
        "accompaniment note": [h for h, s in R.hits("other") if s > 0.5 and 5 < h < 60][::3][:per_kind],
        "sung word": [t for t in R.word_starts if 65 < t < 190][::9][:per_kind],
        "low strings": [h for h, s in R.hits("strings_low", PLAN.SEED_DROP + 1) if s > 0.3][:per_kind],
        "key moment": [PLAN.SEED_DROP, PLAN.SEED_BURST, PLAN.FULL_BLOOM],
    }
    res = []
    for kind, ts in picks.items():
        for t in ts:
            f0 = math.ceil(t * FPS - 1e-6)
            wh = where(kind, t)
            y0, y1, x0, x1 = region(*wh, t) if wh else (0, h, 0, w)
            frames = []
            for f in range(f0 - 3, f0 + 3):
                img = np.frombuffer(P.frame(f / FPS), np.uint8).reshape(h, w, 3).astype(np.float32)
                frames.append(img[::-1][y0:y1, x0:x1])
            # change from each frame to the next; the jump into frame f0 is index 2
            d = [float(np.abs(frames[i + 1] - frames[i]).mean()) for i in range(len(frames) - 1)]
            k = int(np.argmax(d))
            peak_frame = f0 - 3 + k + 1
            res.append(dict(kind=kind, time=round(t, 3), hit_frame=f0, peak_frame=peak_frame,
                            off_frames=peak_frame - f0, changes=[round(x, 3) for x in d]))
            print(f"{kind:20s} {t:8.3f}s  hit frame {f0}  biggest change at {peak_frame}  ({peak_frame - f0:+d})", flush=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-kind", type=int, default=6)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    fam, allt = events()
    minutes = PLAN.MUSIC_END / 60
    print("audio-driven events while the music plays (%.2f min):" % minutes)
    for k, v in fam.items():
        print(f"  {len(v):4d}  {len(v) / minutes:6.1f}/min  {k}")
    print(f"  distinct moments: {len(allt)}  ({len(allt) / minutes:.1f} per minute)")
    rr = rendered(a.per_kind)
    ok = sum(1 for r in rr if abs(r["off_frames"]) <= 1)
    print(f"rendered peaks within one frame of the hit: {ok} of {len(rr)}")
    if a.out:
        json.dump(dict(events={k: len(v) for k, v in fam.items()}, per_minute=round(len(allt) / minutes, 1),
                       distinct=len(allt), rendered=rr, within_one_frame=ok, checked=len(rr)),
                  open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
