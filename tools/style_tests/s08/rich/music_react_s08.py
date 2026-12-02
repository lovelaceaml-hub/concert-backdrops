"""Song 08 music reaction: smooth per-frame control signals from the measured music (react.json).

Self-contained (numpy only) so it can be reused by any song that has a react.json made by react_analyze.py.

    M = MusicReact("tools/style_tests/s08/rich/react.json")
    M.beat(t)              # 0..1 pulse on every beat (sharp attack, quick decay)
    M.downbeat(t)          # 0..1 accent on every downbeat (longer decay)
    M.env("mid", t)        # band or stem envelope 0..1 (smoothed loudness of that part of the orchestra)
    M.hit("low", t)        # 0..1 attack/decay pulse from that element's measured onsets, scaled by strength
    M.recent("perc", t, 1.2)   # the onsets of an element in the last 1.2 s: [(time, strength), ...]
    M.loud(t), M.build(t)  # whole-mix loudness and the slow swell (build) curve
    M.section(t)           # index of the measured section; M.section_u(t) how far through it (0..1)

Every pulse peaks exactly on the measured time (the frame at or just after the onset), so a picture driven by
it lands within one frame at 60 fps.
"""
import json
import math

import numpy as np


class MusicReact:
    def __init__(self, path, attack=0.012):
        d = json.load(open(path))
        self.d = d
        self.rate = float(d["rate"])
        sc = float(d.get("env_scale", 255))
        self.envs = {k: np.asarray(v, np.float32) / sc for k, v in d["env"].items()}
        self.hits = {k: np.asarray(v, np.float64).reshape(-1, 2) if len(v) else np.zeros((0, 2))
                     for k, v in d["hits"].items()}
        self.beats = np.asarray(d.get("beats") or [], np.float64)
        self.downbeats = np.asarray(d.get("downbeats") or [], np.float64)
        self.sections = d.get("sections") or []
        self.sec_starts = np.array([float(s["start"]) for s in self.sections] or [0.0])
        self.peaks = [tuple(p) for p in d.get("peaks", [])]
        self.lines = d.get("lines")
        self.duration = float(d["duration"])
        self.attack = attack

    # ---- continuous
    def env(self, name, t):
        e = self.envs.get(name)
        if e is None:
            return 0.0
        x = t * self.rate
        i = int(math.floor(x))
        if i < 0 or i + 1 >= len(e):
            return 0.0
        f = x - i
        return float(e[i] * (1 - f) + e[i + 1] * f)

    def loud(self, t):
        return self.env("loud", t)

    def build(self, t):
        return self.env("build", t)

    # ---- pulses
    def _pulse(self, times, t, decay, strengths=None, window=6.0):
        if len(times) == 0:
            return 0.0
        j = int(np.searchsorted(times, t, side="right"))
        v = 0.0
        k = j - 1
        while k >= 0 and t - times[k] < window * decay:
            dt = t - times[k]
            s = 1.0 if strengths is None else float(strengths[k])
            v = max(v, s * math.exp(-dt / decay))
            k -= 1
        # tiny anticipation so the rise starts a hair before the hit and peaks on it
        if j < len(times) and times[j] - t < self.attack:
            s = 1.0 if strengths is None else float(strengths[j])
            v = max(v, s * (1.0 - (times[j] - t) / self.attack) ** 2)
        return v

    def beat(self, t, decay=0.16):
        return self._pulse(self.beats, t, decay)

    def downbeat(self, t, decay=0.38):
        return self._pulse(self.downbeats, t, decay)

    def hit(self, name, t, decay=0.22, floor=0.0):
        h = self.hits.get(name)
        if h is None or not len(h):
            return 0.0
        s = np.where(h[:, 1] >= floor, h[:, 1], 0.0)
        return self._pulse(h[:, 0], t, decay, s)

    def recent(self, name, t, span):
        h = self.hits.get(name)
        if h is None or not len(h):
            return []
        a = int(np.searchsorted(h[:, 0], t - span))
        b = int(np.searchsorted(h[:, 0], t, side="right"))
        return [(float(x), float(s)) for x, s in h[a:b]]

    def recent_beats(self, t, span, down=False):
        b = self.downbeats if down else self.beats
        a, c = int(np.searchsorted(b, t - span)), int(np.searchsorted(b, t, side="right"))
        return [float(x) for x in b[a:c]]

    def last_beat(self, t):
        j = int(np.searchsorted(self.beats, t, side="right")) - 1
        return float(self.beats[j]) if j >= 0 else -1e9

    # ---- structure
    def section(self, t):
        return int(max(np.searchsorted(self.sec_starts, t, side="right") - 1, 0))

    def section_u(self, t):
        i = self.section(t)
        a = self.sec_starts[i]
        b = float(self.sections[i]["end"]) if self.sections else self.duration
        return float(np.clip((t - a) / max(b - a, 1e-6), 0, 1))

    def nearest(self, t, kind="downbeat", within=1.0):
        """The measured downbeat (or beat) nearest t, or t itself when none is within `within` seconds."""
        b = self.downbeats if kind == "downbeat" else self.beats
        if not len(b):
            return float(t)
        x = float(b[np.argmin(np.abs(b - t))])
        return x if abs(x - t) <= within else float(t)

    def events_per_minute(self, names, t0, t1, min_strength=0.15):
        """Distinct audio events (beats plus element onsets) in [t0, t1), per minute."""
        n = int(((self.beats >= t0) & (self.beats < t1)).sum())
        for k in names:
            h = self.hits.get(k)
            if h is not None and len(h):
                n += int(((h[:, 0] >= t0) & (h[:, 0] < t1) & (h[:, 1] >= min_strength)).sum())
        return 60.0 * n / max(t1 - t0, 1e-6)
