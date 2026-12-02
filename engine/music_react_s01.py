"""Music reaction signals for a film (Song 1 first; self-contained so any song can copy or import it).

Turns the cloud measurements of a recording (tools/full_s01/react_analyze.py: beats, downbeats, sections,
per-instrument hits, loudness curves; numbers only) into smooth control signals that are pure functions of the
video time t, so every frame of a parallel render agrees:

    from music_react_s01 import Music
    M = Music("tools/full_s01/sync/react_s01")         # .json and .npz
    M.beat(t)            0..1  a pulse on every beat (fast rise, about 0.35 s decay), downbeats fuller
    M.downbeat(t)        0..1  a stronger, longer accent on every bar line
    M.hit(t, "timpani")  0..1  attack/decay envelope of that instrument's hits (strength scaled)
    M.hits("trumpets", t0, t1)   the hit times (and strengths) inside a window, for spawning events
    M.env(t, "horns")    0..1  that instrument group's sounding energy (smoothed)
    M.loud(t)            0..1  the ensemble's loudness; M.swell(t) the slow swell; M.build(t) rising builds
    M.section(t)         index of the section; M.section_u(t) 0..1 through it; M.section_start(k)
    M.since(t, times)    seconds since the last of `times` (inf before the first)

Instrument names are whatever the data has (Song 1: tuba, low_brass, horns, trumpets, timpani, snare, cymbals).
All envelopes are evaluated by summing kernels over nearby events, so there is no frame-to-frame state.
"""
import json
import os

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# attack and decay (seconds) of each instrument's hit envelope: percussion short, low brass longer
# (every attack is at most one frame at 60 fps, so a visual peak lands on its measured hit)
SHAPE = {"timpani": (0.012, 0.42), "snare": (0.008, 0.16), "cymbals": (0.01, 0.9), "tuba": (0.016, 0.5),
         "low_brass": (0.016, 0.45), "horns": (0.016, 0.5), "trumpets": (0.016, 0.32)}
DEFAULT_SHAPE = (0.016, 0.4)


def _env(t, times, strengths, attack, decay):
    """Sum of attack/decay kernels at t (a smooth rise of `attack` s, exponential decay), capped at 1."""
    if len(times) == 0:
        return 0.0
    i = int(np.searchsorted(times, t + attack))
    lo = int(np.searchsorted(times, t - decay * 6.0))
    if i <= lo:
        return 0.0
    d = t - times[lo:i]
    k = np.where(d < 0.0, np.clip(1.0 + d / attack, 0.0, 1.0) ** 2, np.exp(-np.maximum(d, 0.0) / decay))
    return float(min(1.0, np.sum(k * strengths[lo:i])))


class Music:
    def __init__(self, base, offset=0.0):
        """base: path without extension (relative to the repository root or absolute). offset: seconds added
        to every music time to get the video time (the music starts at video time `offset`)."""
        p = base if os.path.isabs(base) else os.path.join(ROOT, base)
        d = json.load(open(p + ".json"))
        z = np.load(p + ".npz")
        self.rate = float(z["rate"])
        self.curves = {k: z[k].astype(np.float32) / 255.0 for k in z.files if k != "rate"}
        self.off = float(offset)
        o = self.off
        self.duration = d["duration"] + o
        self.beats = np.asarray(d["beats"], float) + o
        self.downbeats = np.asarray(d["downbeats"], float) + o
        self.sections = [(a + o, b + o, e) for a, b, e in d["sections"]]
        self.starts = np.array([s[0] for s in self.sections])
        self.phrases = np.asarray(d.get("phrases", []), float) + o
        self.climaxes = [(c + o, s) for c, s in d.get("climaxes", [])]
        self.quiet = np.asarray(d.get("quiet", []), float) + o
        self.inst = {}
        for name, hs in d["hits"].items():
            a = np.asarray(hs, float).reshape(-1, 2)
            self.inst[name] = (a[:, 0] + o, a[:, 1])
        self.names = sorted(self.inst)
        # beat strength: downbeats 1.0, other beats scaled by the loudness there
        db = set(np.round(self.downbeats, 2))
        self._bs = np.array([1.0 if round(b, 2) in db else 0.55 + 0.35 * self.loud(b) for b in self.beats])

    # ------------------------------------------------------------------ curves
    def curve(self, name, t):
        c = self.curves.get(name)
        if c is None:
            return 0.0
        x = (t - self.off) * self.rate
        if x <= 0:
            return float(c[0])
        i = int(x)
        if i >= len(c) - 1:
            return float(c[-1]) if t < self.duration else 0.0
        f = x - i
        return float(c[i] * (1.0 - f) + c[i + 1] * f)

    def smooth(self, name, t, width=0.25):
        """The curve averaged over +-width seconds (a calm version for glows)."""
        return float(np.mean([self.curve(name, t + k * width / 3.0) for k in range(-3, 4)]))

    def loud(self, t):
        return self.curve("loud", t)

    def swell(self, t):
        return self.curve("swell", t)

    def build(self, t):
        return self.curve("build", t)

    def env(self, t, name, width=0.12):
        return self.smooth(name, t, width)

    # ------------------------------------------------------------------ pulses
    def beat(self, t, decay=0.32):
        return _env(t, self.beats, self._bs, 0.016, decay)

    def downbeat(self, t, decay=0.6):
        return _env(t, self.downbeats, np.ones(len(self.downbeats)), 0.016, decay)

    def hit(self, t, name, gain=1.0, decay=None):
        if name not in self.inst:
            return 0.0
        ts, ss = self.inst[name]
        a, d = SHAPE.get(name, DEFAULT_SHAPE)
        return min(1.0, gain * _env(t, ts, ss, a, decay or d))

    def hits(self, name, t0, t1, min_strength=0.0):
        ts, ss = self.inst.get(name, (np.zeros(0), np.zeros(0)))
        m = (ts >= t0) & (ts < t1) & (ss >= min_strength)
        return list(zip(ts[m].tolist(), ss[m].tolist()))

    def any_hit(self, t, names=None):
        return max(self.hit(t, n) for n in (names or self.names))

    # ------------------------------------------------------------------ structure
    def section(self, t):
        return int(np.clip(np.searchsorted(self.starts, t, side="right") - 1, 0, len(self.starts) - 1))

    def section_start(self, k):
        return self.sections[k][0]

    def section_u(self, t):
        a, b, _ = self.sections[self.section(t)]
        return float(np.clip((t - a) / max(b - a, 1e-6), 0.0, 1.0))

    @staticmethod
    def since(t, times):
        times = np.asarray(times)
        i = int(np.searchsorted(times, t, side="right")) - 1
        return float(t - times[i]) if i >= 0 else float("inf")

    def nearest(self, t, times=None):
        a = self.downbeats if times is None else np.asarray(times)
        return float(a[np.argmin(np.abs(a - t))])

    def events_per_minute(self, t0, t1, names=None, min_strength=0.0):
        """How many distinct hits (all instruments named, plus beats) fall in [t0, t1), per minute."""
        n = sum(len(self.hits(k, t0, t1, min_strength)) for k in (names or self.names))
        n += int(np.sum((self.beats >= t0) & (self.beats < t1)))
        return 60.0 * n / max(t1 - t0, 1e-6)
