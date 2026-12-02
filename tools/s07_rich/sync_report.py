#!/usr/bin/env python3
"""Song 7 rich film: how closely the picture follows the music (numbers only).

1. Events: every measured hit that drives a picture element (at the strength the film uses), plus every beat and
   downbeat, merged when two land in the same 60 fps frame. Reported per minute, overall and per section.
2. Peaks: renders real frames in a window (default the first lift, 50 to 58 s) and follows the brightness of
   elements that answer specific instruments (the lamp: brass; the water: piano, bass and cymbal rings and glints;
   the windows: the beat). For each hit in the window it finds the frame where that element brightens most
   (largest frame-to-frame rise within 0.25 s) and reports the offset from the hit in frames.

    python tools/s07_rich/sync_report.py --probe 50 58 --res 540 --out tools/s07_rich/sync_report.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from music_react_s07 import React  # noqa: E402

# the channels and minimum strengths the film reacts to (s07_rich.py)
DRIVERS = {"piano": 0.15, "strings_high": 0.25, "strings_low": 0.0, "brass_mid": 0.3, "perc_low": 0.45,
           "perc_high": 0.2, "bass": 0.35, "vocals": 0.4, "impact": 0.5}
FPS = 60
MUSIC_END = 243.5


def events(R, t0, t1):
    frames = set()
    per = {}
    for name, ms in DRIVERS.items():
        hs = R.hits_between(name, t0, t1, ms)
        if name == "strings_low":          # the low strings drive swells (envelopes), not single hits
            hs = []
        per[name] = len(hs)
        frames.update(int(np.ceil(h[0] * FPS - 1e-6)) for h in hs)
    b = R.beats[(R.beats >= t0) & (R.beats <= t1)]
    d = R.downs[(R.downs >= t0) & (R.downs <= t1)]
    per["beat"], per["downbeat"] = len(b), len(d)
    frames.update(int(np.ceil(x * FPS - 1e-6)) for x in np.concatenate([b, d]))
    return len(frames), per


def probe(R, a, b, res):
    """Render frames a..b and follow the brightness at each element's own spot around each hit."""
    import math
    import s07_rich as M
    M.R = R
    M.configure(res)
    film = M.Film()
    H, W = M.H, M.W
    n0, n1 = int(round(a * FPS)), int(round(b * FPS))
    # every probe: (channel, hit frame, function(frame t, c) -> (x, y) or None, patch radius)
    probes = []

    def shore_y(c):
        return M.to_screen(c, 0.5, M.SHORE)[1]

    for (th, sv, k) in R.hits_between("brass_mid", a + 0.1, b - 0.3, DRIVERS["brass_mid"]):
        probes.append(("lamp <- brass", th, lambda t, c: M.to_screen(c, film.L.lamp[0], film.L.lamp[1]), 0.02))
    for name in ("piano", "bass"):
        for (th, sv, k) in R.hits_between(name, a + 0.1, b - 0.3, DRIVERS[name]):
            def f(t, c, k=k, name=name):
                sy = shore_y(c)
                return (0.28 + 0.70 * M.hsh(k, 11, len(name))) * W, sy + (0.03 + 0.25 * M.hsh(k, 12, len(name))) * (H - sy)
            probes.append((f"water ring <- {name}", th, f, 0.012))
    for (th, sv, k) in R.hits_between("perc_high", a + 0.1, b - 0.3, DRIVERS["perc_high"]):
        def f(t, c, k=k):
            sy = shore_y(c)
            return (0.28 + 0.70 * M.hsh(k, 0, 21)) * W, sy + (0.02 + 0.5 * M.hsh(k, 0, 22) ** 1.5) * (H - sy)
        probes.append(("water glint <- cymbal", th, f, 0.006))
    for (th, sv, k) in R.hits_between("strings_high", a + 0.1, b - 0.3, 0.3):
        probes.append(("star sparkle <- high strings", th, lambda t, c, k=k: (M.hsh(k, 1) * W, M.hsh(k, 2) * H * 0.38),
                       0.006))
    for (th, sv, k) in R.hits_between("piano", a + 0.1, b - 0.3, DRIVERS["piano"]):
        pass
    for tb in R.beats[(R.beats > a + 0.1) & (R.beats < b - 0.3)]:
        lit = [i for i in range(len(film.L.houses)) if film.S.t_light[i] < tb - 0.5]
        if lit:
            h = film.L.houses[lit[0]]
            probes.append(("windows <- beat", float(tb),
                           lambda t, c, h=h: M.to_screen(c, h["wins"][0][0], h["wins"][0][1]), 0.006))
    vals = {i: {} for i in range(len(probes))}
    for i in range(n0, n1):
        t = i / FPS
        img = film.frame(t).astype(np.float32) / 255.0
        Y = img @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        c = M.cam(t)
        for j, (lab, th, fn, rr) in enumerate(probes):
            fh = int(math.ceil(th * FPS - 1e-6))
            if not (fh - 6 <= i <= fh + 15):
                continue
            if fn is None:
                vals[j][i] = float(Y.mean())
                continue
            x, y = fn(th, M.cam(th))
            r = max(2, int(rr * H))
            x, y = int(np.clip(x, r, W - r - 1)), int(np.clip(y, r, H - r - 1))
            vals[j][i] = float(Y[y - r:y + r + 1, x - r:x + r + 1].mean())
    out = {}
    for j, (lab, th, fn, rr) in enumerate(probes):
        fh = int(math.ceil(th * FPS - 1e-6))
        fr = sorted(vals[j])
        if len(fr) < 3:
            continue
        v = np.array([vals[j][f] for f in fr])
        rise = np.diff(v, prepend=v[0])
        off = fr[int(np.argmax(rise))] - fh
        e = out.setdefault(lab, dict(hits=0, within_1_frame=0, offsets=[]))
        e["hits"] += 1
        e["within_1_frame"] += int(abs(off) <= 1)
        e["offsets"].append(int(off))
    for e in out.values():
        e["median_offset_frames"] = float(np.median(e["offsets"]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", nargs=2, type=float)
    ap.add_argument("--res", type=int, default=540)
    ap.add_argument("--out", default=os.path.join(HERE, "sync_report.json"))
    a = ap.parse_args()
    R = React()
    n, per = events(R, 0.0, MUSIC_END)
    rep = dict(note="Numbers from the measured music (react.json, timing.json); automated, not verified by ear.",
               distinct_events=n, events_per_minute=round(n / (MUSIC_END / 60.0), 1), by_channel=per,
               sections=[])
    for i, (s0, s1) in enumerate(R.sections):
        s1 = min(s1, MUSIC_END)
        k, _ = events(R, s0, s1)
        rep["sections"].append(dict(index=i + 1, start=s0, end=s1, events_per_minute=round(k / ((s1 - s0) / 60), 1)))
    rep["elements_driven"] = {}
    if a.probe:
        rep["probe_window"] = a.probe
        rep["probe_res"] = a.res
        rep["peaks"] = probe(R, a.probe[0], a.probe[1], a.res)
        rep["elements_driven"] = {k: sorted(v) for k, v in R.used.items()}
    print(json.dumps(rep, indent=1))
    if a.out:
        old = json.load(open(a.out)) if os.path.exists(a.out) else {}
        if not a.probe and "peaks" in old:
            for k in ("peaks", "probe_window", "probe_res", "elements_driven"):
                rep[k] = old[k]
        json.dump(rep, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
