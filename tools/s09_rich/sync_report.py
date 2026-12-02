"""Song 9 rich film: how much of the picture the music drives, and whether the visual peaks land on the hits.

    SONG=s09_rich python tools/s09_rich/sync_report.py [--frames clip.npz]

Counts every audio-driven visual event the film triggers (from engine/songs/s09_rich.py and its reaction data):
rings on the lake, glints, sparks, rising hearts, columns of light, globe hearts on the downbeats, beat pulses of
the globe's ring, the bokeh and the exposure. Reports events per minute of music, per section, and checks the
timing: each event's light rises within its first frame (attack 12 ms against 16.7 ms frames), so its peak frame
is the frame that contains the hit. With --frames (a measured clip: per-frame brightness of the picture, see
measure_clip) it also finds the measured brightness peaks and matches them to the hits.
"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "engine"))
os.environ.setdefault("SONG", "s09_rich")


def main():
    import song as S
    R = S.R
    fps = 60.0
    music = float(S.S["last_note"])
    live = np.vectorize(S.live)
    ev = {}

    def add(name, times, min_s=None, strengths=None, gate=None):
        t = np.asarray(times, float)
        keep = np.ones(len(t), bool)
        if min_s is not None and strengths is not None:
            keep &= np.asarray(strengths) >= min_s
        if gate is not None and len(t):
            keep &= np.array([gate(x) > 0.01 for x in t])
        keep &= t < music
        ev[name] = np.sort(t[keep])

    add("lake rings (piano attacks)", S.DRUM_RINGS.t, gate=S.DRUM_RINGS.gate)
    add("far rings (left-hand bass)", S.LOW_RINGS.t, gate=S.LOW_RINGS.gate)
    add("glints on the water (every note)", S.PIANO_GLINTS.t, gate=S.PIANO_GLINTS.gate)
    add("sparks in the sky (strong chords)", S.BELLS.t, gate=S.BELLS.gate)
    add("hearts from the melody", S.MELODY_HEARTS.t, gate=S.MELODY_HEARTS.gate)
    add("heart lanterns lit on the lake (melody)", S.LANTERNS.t, gate=lambda t: S.LANTERNS.amount(t))
    add("rings from the calling light (downbeats)", S.CALL_RINGS.t, gate=S.CALL_RINGS.gate)
    add("columns of light (bass notes)", S.COLUMNS.t, gate=S.COLUMNS.gate)
    add("hearts rising to the world", np.concatenate([S.GREET_HEARTS.t, S.CONS_HEARTS.t, S.ENC_HEARTS.t]))
    add("hearts opening on the globe (downbeats)", S.HEART_TIMES)
    add("beat pulses (globe ring, marks, bokeh, light)", R.beats, gate=S.live)
    add("downbeat accents (ring, globe)", R.downbeats, gate=S.live)
    allt = np.sort(np.concatenate(list(ev.values())))
    distinct = allt[np.concatenate([[True], np.diff(allt) > 0.5 / fps])] if len(allt) else allt
    mins = music / 60.0
    rep = dict(music_seconds=music, events_total=int(len(allt)), distinct_moments=int(len(distinct)),
               events_per_minute=round(len(allt) / mins, 1), distinct_moments_per_minute=round(len(distinct) / mins, 1),
               by_kind={k: dict(n=int(len(v)), per_minute=round(len(v) / mins, 1)) for k, v in ev.items()})
    secs = R.sections
    rep["by_section"] = [dict(start=float(a), end=float(b), events_per_minute=round(
        ((allt >= a) & (allt < b)).sum() / max((b - a) / 60.0, 1e-6), 1)) for a, b, _ in secs]
    # timing: each triggered effect drawn on its own (one hit at a time) at the frames round its hit; its
    # light must peak on the frame that contains the hit (or the next, at most one frame away)
    import copy
    errs = {}
    for name, fx in [("lake rings", S.DRUM_RINGS), ("far rings", S.LOW_RINGS), ("glints", S.PIANO_GLINTS),
                     ("sky sparks", S.BELLS), ("columns", S.COLUMNS)]:
        e = []
        for k in np.linspace(0, len(fx.t) - 1, min(len(fx.t), 60)).astype(int):
            one = copy.copy(fx)
            one.t, one.s = fx.t[k:k + 1], fx.s[k:k + 1]
            f = int(np.floor(fx.t[k] * fps + 1e-3))
            light = []
            for g in range(f - 2, f + 4):
                out = one.sample(g / fps)
                bs = out if isinstance(out, list) else [out]
                light.append(sum(float(np.sum(np.broadcast_to(b["alpha"], (len(b["pos"]),)))) for b in bs if b))
            if max(light) > 0:
                e.append(int(np.argmax(light)) - 2)
        errs[name] = e
    allerr = np.abs(np.concatenate([np.array(v) for v in errs.values()]))
    rep["peak_frame_check"] = dict(
        method="each triggered effect drawn alone at the frames round its hit (60 per effect kind)",
        hits_checked=int(len(allerr)), on_the_hit_frame=int((allerr == 0).sum()),
        within_one_frame=int((allerr <= 1).sum()),
        by_kind={k: dict(n=len(v), on_frame=int(sum(1 for x in v if x == 0))) for k, v in errs.items()})
    # beat and downbeat pulses (globe ring, marks, bokeh, exposure): the pulse rises on the beat's own frame
    be = []
    for t in list(R.beats) + list(R.downbeats):
        f = int(np.floor(t * fps + 1e-3))
        v = [R.beat(g / fps) + R.downbeat(g / fps) for g in range(f - 2, f + 3)]
        be.append(int(np.argmax(np.diff(v))) + 1 - 2)
    be = np.abs(np.array(be))
    rep["beat_pulse_check"] = dict(beats=int(len(be)), rise_on_the_beat_frame=int((be == 0).sum()),
                                   within_one_frame=int((be <= 1).sum()))
    if "--frames" in sys.argv:
        d = np.load(sys.argv[sys.argv.index("--frames") + 1])
        rep["measured"] = match_measured(d["t"], d["v"], R)
    print(json.dumps(rep, indent=1))


def match_measured(t, v, R, ch="percussive", s=0.45):
    """Brightness peaks of a measured clip matched to the hits of a channel (frames between them)."""
    dv = np.diff(v, prepend=v[0])
    hits = R.hit_t[ch][(R.hit_t[ch] > t[0] + 0.1) & (R.hit_t[ch] < t[-1] - 0.3) & (R.hit_s[ch] >= s)]
    errs = []
    for h in hits:
        m = (t >= h - 0.1) & (t <= h + 0.15)
        if m.sum() < 3:
            continue
        f = t[m][int(np.argmax(dv[m]))]
        errs.append((f - h) * 60.0)
    e = np.abs(np.array(errs))
    return dict(hits=int(len(e)), within_one_frame=int((e <= 1.0).sum()), median_frames=float(np.median(e)) if len(e)
                else None)


if __name__ == "__main__":
    main()
