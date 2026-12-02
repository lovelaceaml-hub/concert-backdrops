"""Song 6 rich film: the audio-reactive layer (self-contained; only Song 6 uses it).

Turns the measured music (engine/songs/s06_music.json, made by tools/s06_rich/extract.py from the recording and the
cloud Music sync) into smooth control signals that are pure functions of song time t, so every frame renders on
its own and any part of the film renders the same.

    M = Music()
    M.beat(t)            0..1 pulse on every beat (sharp attack on the beat frame, about 0.22 s decay)
    M.down(t)            0..1 accent on every downbeat (bar), longer decay
    M.hit(name, t)       0..1 decaying envelope of one family of hits: "low_drum", "snare", "cymbal", "tonal"
                         (bands of the mix) or "vocals", "drums", "bass", "other" (Demucs stems of the sync run)
    M.env(name, t)       0..1 smooth envelope: "loud", "low", "mid", "high", "perc", "swell", "build",
                         "stem_vocals", "stem_drums", "stem_bass", "stem_other"
    M.hits(name, t0, t1) the hit times (and strengths) inside a window, for effects that spawn one thing per hit
    M.section(t)         index of the film's section at t (from the song file's section list)

Every hit envelope peaks on the first video frame at or after the measured hit (attack of one frame at 60 fps),
so visual peaks land within one frame of the music. `M.log` collects the distinct audio-driven event times each
effect uses, for the sync report (events per minute).
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "s06_music.json")
FRAME = 1.0 / 60.0


class Music:
    def __init__(self, path=DATA, sections=None):
        d = json.load(open(path))
        self.rate = float(d["rate"])
        self.duration = float(d["duration"])
        self._env = {k: np.asarray(v, np.float64) for k, v in d["env"].items()}
        self._et = np.arange(len(next(iter(self._env.values())))) / self.rate
        self.beats = np.asarray(d["beats"], np.float64)
        self.downbeats = np.asarray(d["downbeats"], np.float64)
        self._hits = {}
        for k, v in d["hits"].items():
            self._hits[k] = (np.array([h["t"] for h in v]), np.array([h["s"] for h in v]),
                             np.array([h.get("b", 0.5) for h in v]))
        for k, v in d["stem_hits"].items():
            a = np.asarray(v, np.float64).reshape(-1, 2)
            self._hits[k] = (a[:, 0], np.clip(a[:, 1], 0, 1.5), np.full(len(a), 0.5))
        self._hits["beat"] = (self.beats, np.ones(len(self.beats)), np.full(len(self.beats), 0.5))
        self._hits["down"] = (self.downbeats, np.ones(len(self.downbeats)), np.full(len(self.downbeats), 0.5))
        self.sections = list(sections or [])
        self.log = {}

    # ---------------------------------------------------------------- envelopes
    def env(self, name, t):
        return np.interp(t, self._et, self._env[name], left=0.0, right=0.0)

    def _decay(self, name, t, decay, lookback=6.0, power=1.0, gate=None):
        ts, ss, _ = self._hits[name]
        t = np.asarray(t, np.float64)
        scalar = t.ndim == 0
        tt = np.atleast_1d(t)
        out = np.zeros(tt.shape)
        i1 = np.searchsorted(ts, tt + 1e-6, side="right")
        i0 = np.searchsorted(ts, tt - lookback, side="left")
        for k in range(len(tt)):
            if i1[k] <= i0[k]:
                continue
            dt = tt[k] - ts[i0[k]:i1[k]]
            s = ss[i0[k]:i1[k]]
            if gate is not None:
                s = s * (s >= gate)
            v = np.max(s * np.exp(-dt / decay))
            out[k] = v
        out = np.clip(out, 0.0, 1.0) ** power
        return float(out[0]) if scalar else out

    def hit(self, name, t, decay=0.25, gate=None):
        return self._decay(name, t, decay, lookback=max(6.0 * decay, 0.5), gate=gate)

    def beat(self, t, decay=0.22):
        return self._decay("beat", t, decay, lookback=1.5)

    def down(self, t, decay=0.55):
        return self._decay("down", t, decay, lookback=3.0)

    def hits(self, name, t0, t1, gate=0.0):
        ts, ss, bs = self._hits[name]
        m = (ts >= t0) & (ts < t1) & (ss >= gate)
        return ts[m], ss[m], bs[m]

    def nearest(self, name, t):
        ts = self._hits[name][0]
        return float(ts[int(np.argmin(np.abs(ts - t)))])

    def bar(self, t):
        """The downbeat nearest t."""
        return self.nearest("down", t)

    def bars(self, t, n):
        k = int(np.searchsorted(self.downbeats, t - 0.05))
        return [float(v) for v in self.downbeats[k:k + n]]

    def section(self, t):
        k = 0
        for i, (s0, _name) in enumerate(self.sections):
            if t >= s0:
                k = i
        return k

    # ---------------------------------------------------------------- the sync report
    def use(self, effect, times):
        """Records the audio-driven event times an effect reacts to (for the events-per-minute report)."""
        s = self.log.setdefault(effect, set())
        s.update(round(float(x), 3) for x in np.atleast_1d(times))

    def report(self, t0=0.0, t1=None):
        t1 = self.duration if t1 is None else t1
        allt = sorted({x for v in self.log.values() for x in v if t0 <= x < t1})
        mins = (t1 - t0) / 60.0
        per = {k: len([x for x in v if t0 <= x < t1]) for k, v in sorted(self.log.items())}
        return dict(distinct_events=len(allt), per_minute=round(len(allt) / mins, 1), by_effect=per)
