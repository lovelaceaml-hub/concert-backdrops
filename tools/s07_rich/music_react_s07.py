"""Song 7 music reaction: the measured music as smooth per-frame control signals (self-contained).

Reads two files of numbers kept next to this module:
  timing.json  beats, downbeats, sections (the shared Music sync cloud job, tools/music_sync)
  react.json   per-instrument hits and envelopes, loudness, build, brightness (react_analyze.py, cloud job)
No lyric text is read or stored here.

Every signal is a pure function of the recording time t (seconds), so any frame can be rendered alone and the
cloud parts join cleanly. Hit pulses have no pre-roll: each pulse is at its peak on the first frame at or after
the measured hit (at 60 fps that is within one frame, 16.7 ms), then decays.

    R = React()
    R.beat(t)              beat pulse 0..1 (peak on each beat)          R.down(t)   downbeat accent 0..1
    R.phase(t)             position inside the current beat 0..1        R.bar(t)    position inside the bar 0..1
    R.env("piano", t)      an instrument's level 0..1                   R.hit("piano", t, decay)  its hit pulse
    R.loud(t), R.build(t), R.bright(t)                                   R.section(t) -> (index, progress)
    R.hits_between("piano", t0, t1)  the hits in a span (to spawn things), each (time, strength, serial)

Usage is counted (R.used) so the film can report which elements each instrument drives.
"""
from __future__ import annotations

import bisect
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


class React:
    def __init__(self, timing=os.path.join(HERE, "timing.json"), react=os.path.join(HERE, "react.json")):
        T = json.load(open(timing))
        self.beats = np.array(T["beats"], np.float64)
        d = []
        for b in T["downbeats"]:                       # the tracker gives a few doubled downbeats: keep the first
            if not d or b - d[-1] > 1.0:
                d.append(b)
        self.downs = np.array(d, np.float64)
        self.sections = [(s["start"], s["end"]) for s in T["sections"]]
        self.duration = float(T.get("duration_seconds", 246.5))
        R = json.load(open(react))
        self.rate = float(R["envelope_rate"])
        self.envs = {k: np.asarray(v, np.float32) / 1000.0 for k, v in R["envelopes"].items()}
        self.hits = {k: (np.array([h[0] for h in v], np.float64), np.array([h[1] for h in v], np.float32))
                     for k, v in R["hits"].items()}
        self.used = {}

    # ............................................................................................ raw access
    def _mark(self, name, what):
        self.used.setdefault(name, set()).add(what)

    def env(self, name, t, what=None):
        if what:
            self._mark(name, what)
        e = self.envs[name]
        x = t * self.rate
        i = int(math.floor(x))
        if i < 0:
            return float(e[0])
        if i >= e.size - 1:
            return float(e[-1]) if t <= self.duration + 0.5 else 0.0
        f = x - i
        return float(e[i] * (1 - f) + e[i + 1] * f)

    def env_smooth(self, name, t, span=0.5, what=None):
        """The level averaged over the last span seconds (for slow swells)."""
        n = 5
        return sum(self.env(name, t - span * k / (n - 1), what) for k in range(n)) / n

    def hit(self, name, t, decay=0.25, min_strength=0.0, what=None, cap=1.0):
        """Sum of decaying pulses of the hits before t (peak = strength at the hit, then exp(-dt/decay))."""
        if what:
            self._mark(name, what)
        ts, ss = self.hits[name]
        j = bisect.bisect_right(ts, t + 1e-6)
        out = 0.0
        k = j - 1
        lim = t - decay * 6.0
        while k >= 0 and ts[k] >= lim:
            if ss[k] >= min_strength:
                out += float(ss[k]) * math.exp(-(t - ts[k]) / decay)
            k -= 1
        return min(out, cap)

    def hits_between(self, name, t0, t1, min_strength=0.0, what=None):
        if what:
            self._mark(name, what)
        ts, ss = self.hits[name]
        a, b = bisect.bisect_left(ts, t0), bisect.bisect_right(ts, t1)
        return [(float(ts[k]), float(ss[k]), k) for k in range(a, b) if ss[k] >= min_strength]

    # ............................................................................................ rhythm
    def _pulse_train(self, arr, t, decay):
        j = bisect.bisect_right(arr, t + 1e-6) - 1
        if j < 0:
            return 0.0
        return math.exp(-(t - arr[j]) / decay)

    def beat(self, t, decay=0.22, what=None):
        if what:
            self._mark("beat", what)
        if t > self.beats[-1] + 1.0:
            return 0.0
        return self._pulse_train(self.beats, t, decay)

    def down(self, t, decay=0.5, what=None):
        if what:
            self._mark("downbeat", what)
        if t > self.downs[-1] + 2.0:
            return 0.0
        return self._pulse_train(self.downs, t, decay)

    def phase(self, t):
        j = bisect.bisect_right(self.beats, t) - 1
        if j < 0 or j >= len(self.beats) - 1:
            per = 0.77
            ref = self.beats[0] if j < 0 else self.beats[-1]
            return ((t - ref) / per) % 1.0
        return (t - self.beats[j]) / (self.beats[j + 1] - self.beats[j])

    def beat_index(self, t):
        """Beats since the start as a continuous number (beat k at its measured time)."""
        j = bisect.bisect_right(self.beats, t) - 1
        if j < 0:
            return (t - self.beats[0]) / 0.77
        if j >= len(self.beats) - 1:
            return j + (t - self.beats[-1]) / 0.77
        return j + (t - self.beats[j]) / (self.beats[j + 1] - self.beats[j])

    def bar(self, t):
        j = bisect.bisect_right(self.downs, t) - 1
        if j < 0 or j >= len(self.downs) - 1:
            return 0.0
        return (t - self.downs[j]) / (self.downs[j + 1] - self.downs[j])

    def beats_from(self, t0, n, every=1):
        i = int(np.searchsorted(self.beats, t0 - 0.05))
        return [float(b) for b in self.beats[i:i + n * every:every]]

    def downs_from(self, t0, n):
        i = int(np.searchsorted(self.downs, t0 - 0.05))
        return [float(b) for b in self.downs[i:i + n]]

    def nearest_beat(self, t):
        j = int(np.argmin(np.abs(self.beats - t)))
        return float(self.beats[j])

    # ............................................................................................ shape
    def loud(self, t, what=None):
        return self.env("loudness", t, what)

    def build(self, t, what=None):
        return self.env("build", t, what)

    def bright(self, t, what=None):
        return self.env("brightness", t, what)

    def section(self, t):
        for i, (a, b) in enumerate(self.sections):
            if t < b:
                return i, max(0.0, (t - a) / max(b - a, 1e-6))
        return len(self.sections) - 1, 1.0


def events_per_minute(R, channels, t0=0.0, t1=None, min_strength=0.0):
    """Distinct audio-driven visual events: every hit of a driving channel plus every beat and downbeat."""
    t1 = R.duration if t1 is None else t1
    n = 0
    for name, ms in channels.items():
        n += len(R.hits_between(name, t0, t1, ms))
    n += int(((R.beats >= t0) & (R.beats <= t1)).sum()) + int(((R.downs >= t0) & (R.downs <= t1)).sum())
    return n / ((t1 - t0) / 60.0), n
