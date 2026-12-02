#!/usr/bin/env python3
"""Song 5 rich film: sync review and show cues (numbers only, no sound or words).

    python3 tools/s05_react/review.py [--pixels 12] [--out tools/s05_react/review]

Writes into --out:
  sync_report.json  how many distinct audio-driven picture events there are (per minute and by kind), and whether
                    every hit-driven response peaks within one frame (60 fps) of its measured hit
  cues.csv, cues.py the film's story sections (and the calm hold) as show cues: 60 fps timecode for a cue app,
                    a CUES list for engine/live.py
--pixels N also renders small proxy frames around N cymbal and N snare hits and checks, in the actual pictures,
that the glint on the lake and the jumping flower are brightest / highest on the frame of the hit or the next.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "engine"))
FPS = 60


def timecode(sec, fps=FPS):
    n = int(round(sec * fps))
    return f"{n // (fps * 3600):02d}:{(n // (fps * 60)) % 60:02d}:{(n // fps) % 60:02d}:{n % fps:02d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pixels", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(ROOT, "tools", "s05_react", "review"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import paper
    m = paper.load("s05_rich")
    R = m.R
    rep = {}
    # ---- events per minute
    ev = m.sync_report()
    kinds = {}
    for k, _ in ev:
        kinds[k] = kinds.get(k, 0) + 1
    distinct = sorted(set(round(t, 2) for _, t in ev))
    mins = m.MUSIC / 60.0
    rep["music_seconds"] = round(m.MUSIC, 3)
    rep["audio_driven_events"] = len(ev)
    rep["distinct_event_moments"] = len(distinct)
    rep["events_per_minute"] = round(len(ev) / mins, 1)
    rep["distinct_moments_per_minute"] = round(len(distinct) / mins, 1)
    rep["by_kind"] = kinds
    rep["continuous_signals"] = ["loudness swell: sky brightness, sun size and rays, pollen amount and fall",
                                 "double basses: hills breathe, lake shimmer height",
                                 "cellos and horns: clouds puff, rain density, crown sway, reeds",
                                 "violas and violins: sky ribbons wave",
                                 "high violins and flutes: leaves flutter, butterflies' and doves' wings, sun rays turn",
                                 "harp: pollen sparkle", "choir: the people's glow, prayer sparks, Mother's hands"]
    # ---- one frame: every hit response peaks on the first frame at or after its hit
    checks = {}
    for g in ("beat", "down", "kick", "snare", "cymbal", "harp", "piano", "high", "choir"):
        if g not in R.hits:
            continue
        ts, st = R.hits[g]
        n_ok = n = 0
        worst = 0
        for h in ts:
            if h > m.MUSIC - 0.1:
                continue
            f0 = int(math.ceil(h * FPS - 1e-6))
            fr = np.arange(f0 - 3, f0 + 4)
            resp = np.array([R.hit(g, f / FPS) for f in fr])
            rise = np.diff(resp)
            pk = int(fr[1 + int(np.argmax(rise))])     # the frame where the response jumps up most
            off = pk / FPS - h
            n += 1
            worst = max(worst, abs(off))
            if -1e-6 <= off <= 1.0 / FPS + 1e-6:
                n_ok += 1
        checks[g] = dict(hits=n, jumps_within_one_frame=n_ok, worst_offset_ms=round(worst * 1000, 2))
    rep["response_alignment"] = checks
    # authored story moments snapped to the music
    T = m.T
    snapped = {}
    for key, grp in (("seed", "down"), ("c1_burst", "down"), ("c2_burst", "down"), ("climax", "kick")):
        ts, _ = R.hits_in(grp, T[key] - 0.05, T[key] + 0.05)
        snapped[key] = dict(time=round(T[key], 3), on_measured=grp if len(ts) else None)
    rep["story_moments_on_the_music"] = snapped
    rep["card_reading_seconds"] = {f"{c['name']} {i + 1}": round(c["t_out"] - c["whole"], 2)
                                   for i, c in enumerate(m.CARDS)}
    # ---- pixel check in the real pictures (small proxy frames)
    if a.pixels:
        os.environ["OUT_RES"] = "540p"
        import importlib
        importlib.reload(paper)
        pix = {}
        for g in ("cymbal", "snare"):
            ts, st = R.hits_in(g, 2.0, m.MUSIC - 2.0, 0.0)
            pick = ts[np.linspace(0, len(ts) - 1, min(a.pixels, len(ts))).astype(int)] if len(ts) else []
            res = []
            for h in pick:
                idx = int(np.searchsorted(R.hits[g][0], h))
                f0 = int(math.ceil(h * FPS - 1e-6))
                frames = list(range(f0 - 3, f0 + 6))
                imgs = [paper.frame(m, f / FPS).astype(np.float32) for f in frames]
                V = m.View(h)
                if g == "cymbal":   # the glint's own spot on the lake: brightest on the hit frame
                    gx, gy = m.glint_xy(idx, "cymbal")
                    x, y = V.pt(gx, gy, 0.7) * 0.5
                    vals = [im[max(int(y) - 5, 0):int(y) + 5, max(int(x) - 5, 0):int(x) + 5].mean() for im in imgs]
                else:               # the flower that jumps: the biggest change around it is on the hit frame
                    fi = m.snare_flower(idx, float(h))
                    if fi is None:
                        continue
                    fx, fy = m.FLOWERS[fi]
                    x, y = V.pt(fx, fy - 60, 1.0) * 0.5
                    box = lambda im: im[max(int(y) - 45, 0):int(y) + 25, max(int(x) - 40, 0):int(x) + 40]
                    vals = [0.0] + [np.abs(box(imgs[i]) - box(imgs[i - 1])).mean() for i in range(1, len(imgs))]
                pk = frames[int(np.argmax(vals))]
                res.append(dict(hit=round(float(h), 3), hit_frame=f0, peak_frame=pk, ok=f0 <= pk <= f0 + 1))
            pix[g] = dict(checked=len(res), ok=sum(r["ok"] for r in res), samples=res)
        rep["pixel_check_540p"] = pix
    json.dump(rep, open(os.path.join(a.out, "sync_report.json"), "w"), indent=1)
    # ---- show cues
    cues = [(n, s) for n, s in zip(m.NAMES, m.SECTIONS)] + [("Calm hold", m.MUSIC)]
    with open(os.path.join(a.out, "cues.csv"), "w") as f:
        f.write("name,start_seconds,start_timecode_60fps\n")
        for n, s in cues:
            f.write(f"{n},{s:.4f},{timecode(s)}\n")
    with open(os.path.join(a.out, "cues.py"), "w") as f:
        f.write('"""Song 5 rich film: story section cues (engine/songs/s05_rich.py), for engine/live.py."""\n')
        f.write(f"TOTAL = {m.TOTAL}\nCUES = [\n")
        for i, (n, s) in enumerate(cues):
            end = cues[i + 1][1] if i + 1 < len(cues) else None
            f.write(f"    ({n!r}, {round(s, 4)!r}, {None if end is None or n != 'Calm hold' else round(m.TOTAL, 4)!r}),\n")
        f.write("]\n")
    print(json.dumps({k: v for k, v in rep.items() if k not in ("pixel_check_540p",)}, indent=1))
    if "pixel_check_540p" in rep:
        print({g: (v["ok"], v["checked"]) for g, v in rep["pixel_check_540p"].items()})


if __name__ == "__main__":
    main()
