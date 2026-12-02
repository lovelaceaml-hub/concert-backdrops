"""Song 4's audio-reactive layer: the measured music turned into smooth per-frame control signals.

Self-contained (only numpy), so other songs' modules never collide with it. Data (numbers only, no words, no
audio) lives in engine/songs/s04_rich_data/: s04_react.npz (envelopes at 100 per second from
tools/style_tests/s04_rich_analyze.py: six Demucs instruments, drum and string bands, loudness, build,
brightness) and s04_react.json (hit lists per instrument, word start and end times, phrase starts, cue times),
plus the beat and downbeat grid of the Music sync (engine/songs/s04_full_rain_sync.json).

    R = React(fps=60, nframes=N)
    R.env("piano", t)        smoothed instrument envelope 0..1 (attack/decay follower)
    R.hit("kick", t)         a pulse that jumps to the hit's strength and decays (per instrument)
    R.hits("piano", t0, t1)  the gated hits (time, strength) between t0 and t1, to spawn things on
    R.beat(t), R.downbeat(t) beat and bar pulses (1 on the beat, decaying)
    R.loud(t), R.build(t)    loudness 0..1 and the rising-loudness curve (0..1, how much it is growing now)
    R.section(t)             index of the song section (0..), R.section_u(t) 0..1 through it
    R.vocal(t), R.word_on(t) the singing (envelope; 1 while a word is being sung)

Hits are gated: an instrument's hit counts only where that instrument is clearly playing (its envelope is above
its own floor) and stronger than its threshold, with a minimum gap. GATE holds the settings per instrument.
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "songs", "s04_rich_data")
SYNC = os.path.join(HERE, "songs", "s04_full_rain_sync.json")

# per instrument: minimum hit strength, minimum envelope at the hit, minimum gap (s), attack and decay (s) of
# its envelope follower, decay (s) of its hit pulse
GATE = dict(
    piano=(0.35, 0.18, 0.16, 0.02, 0.35, 0.45),
    guitar=(0.40, 0.20, 0.22, 0.03, 0.40, 0.50),
    bass=(0.35, 0.20, 0.30, 0.03, 0.50, 0.60),
    kick=(0.45, 0.25, 0.25, 0.005, 0.25, 0.30),
    snare=(0.55, 0.35, 0.20, 0.005, 0.20, 0.25),
    cymbal=(0.45, 0.20, 0.30, 0.01, 0.80, 0.90),
    drums=(0.45, 0.20, 0.18, 0.005, 0.25, 0.30),
    boom=(0.50, 0.30, 0.60, 0.02, 0.90, 1.10),
    strings_low=(0.45, 0.25, 0.50, 0.08, 1.20, 0.90),
    strings_mid=(0.45, 0.25, 0.45, 0.08, 1.00, 0.80),
    strings_high=(0.45, 0.25, 0.40, 0.06, 0.90, 0.70),
    other=(0.45, 0.25, 0.40, 0.06, 0.90, 0.70),
    vocals=(0.40, 0.15, 0.25, 0.04, 0.45, 0.50),
    mix=(0.40, 0.00, 0.12, 0.01, 0.30, 0.35),
)


def _follow(x, rate, attack, release):
    a = math.exp(-1.0 / (rate * max(attack, 1e-4)))
    r = math.exp(-1.0 / (rate * max(release, 1e-4)))
    y = np.empty_like(x)
    v = 0.0
    for i, s in enumerate(x):
        k = a if s > v else r
        v = k * v + (1.0 - k) * s
        y[i] = v
    return y


def _smooth(x, sigma):
    if sigma <= 0:
        return x
    n = int(sigma * 4) + 1
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(x, n, mode="edge"), k, mode="valid")


class React:
    def __init__(self, fps=60, nframes=None, music_end=219.435):
        self.fps = fps
        d = np.load(os.path.join(DATA, "s04_react.npz"))
        info = json.load(open(os.path.join(DATA, "s04_react.json"), encoding="utf-8"))
        self.rate = int(d["rate"])
        self.music_end = music_end
        n = nframes or int(math.ceil(music_end * fps)) + 1
        self.n = n
        self.ft = np.arange(n) / fps
        src_t = np.arange(len(d["loud"])) / self.rate
        self._env = {}
        for k in info["envelopes"]:
            g = GATE.get(k, (0.4, 0.2, 0.3, 0.05, 0.6, 0.6))
            raw = np.interp(self.ft, src_t, d[k].astype(np.float64), right=0.0)
            self._env[k] = np.clip(_follow(raw, fps, g[3], g[4]), 0.0, 1.2) if k not in ("build", "bright",
                                                                                          "loud_slow") else raw
        self._raw = {k: np.interp(self.ft, src_t, d[k].astype(np.float64), right=0.0) for k in info["envelopes"]}
        # gated hits
        self._hits = {}
        self._pulse = {}
        for k, h in info["hits"].items():
            g = GATE.get(k, (0.4, 0.2, 0.3, 0.05, 0.6, 0.6))
            h = np.asarray(h, np.float64).reshape(-1, 2)
            envk = self._raw.get(k if k in self._raw else "loud")
            kept = []
            for t, s in h:
                if t >= music_end - 0.2 or s < g[0]:
                    continue
                e = float(np.interp(t, self.ft, envk))
                if e < g[1]:
                    continue
                if kept and t - kept[-1][0] < g[2]:
                    if s > kept[-1][1]:
                        kept[-1] = (t, s)
                    continue
                kept.append((t, s))
            arr = np.array(kept, np.float64).reshape(-1, 2)
            self._hits[k] = arr
            imp = np.zeros(n)
            idx = np.clip(np.round(arr[:, 0] * fps).astype(int), 0, n - 1)
            np.maximum.at(imp, idx, arr[:, 1])
            self._pulse[k] = _follow(imp, fps, 0.001, g[5])
        # beats and sections
        sync = json.load(open(SYNC, encoding="utf-8"))
        self.beats = np.array(sync.get("beats") or [], np.float64)
        self.downbeats = np.array(sync.get("downbeats") or [], np.float64)
        self.sections = [(s["start"], s["end"]) for s in sync.get("sections", [])]
        self.sec_starts = np.array([s[0] for s in self.sections], np.float64)
        self.beat_pulse = self._grid_pulse(self.beats, 0.30)
        self.bar_pulse = self._grid_pulse(self.downbeats, 0.70)
        # words (times only)
        self.word_times = np.array(info.get("word_times") or [], np.float64).reshape(-1, 3)
        self.phrases = np.array(info.get("phrase_starts") or [], np.float64)
        self.cues = {k: list(v) for k, v in (info.get("cue_times") or {}).items()}
        on = np.zeros(n)
        for s, e, _c in self.word_times:
            on[int(s * fps):int(e * fps) + 1] = 1.0
        self._word_on = _follow(on, fps, 0.03, 0.25)
        self._loud = self._env["loud"]
        b = self._raw["build"]
        self._build = np.clip(_smooth(b, fps * 0.4) * 1.6, 0.0, 1.0)

    def _grid_pulse(self, grid, decay):
        imp = np.zeros(self.n)
        idx = np.clip(np.round(grid * self.fps).astype(int), 0, self.n - 1)
        imp[idx] = 1.0
        return _follow(imp, self.fps, 0.001, decay)

    def _f(self, t):
        return min(max(int(round(t * self.fps)), 0), self.n - 1)

    def env(self, name, t):
        return float(self._env[name][self._f(t)])

    def hit(self, name, t):
        return float(self._pulse[name][self._f(t)])

    def hits(self, name, t0=-1e9, t1=1e9):
        h = self._hits[name]
        return h[(h[:, 0] >= t0) & (h[:, 0] < t1)]

    def beat(self, t):
        return float(self.beat_pulse[self._f(t)])

    def downbeat(self, t):
        return float(self.bar_pulse[self._f(t)])

    def loud(self, t):
        return float(self._loud[self._f(t)])

    def build(self, t):
        return float(self._build[self._f(t)])

    def vocal(self, t):
        return float(self._env["vocals"][self._f(t)])

    def word_on(self, t):
        return float(self._word_on[self._f(t)])

    def section(self, t):
        return int(max(np.searchsorted(self.sec_starts, t, side="right") - 1, 0))

    def section_u(self, t):
        k = self.section(t)
        a, b = self.sections[k]
        return min(max((t - a) / max(b - a, 1e-6), 0.0), 1.0)

    def cue(self, name, i=0, default=None):
        v = self.cues.get(name) or []
        return float(v[i]) if len(v) > i else default

    def events(self, names=None, t0=0.0, t1=None):
        """All gated hits of the named instruments (default all but the mix), sorted: [(t, name, strength)]."""
        t1 = self.music_end if t1 is None else t1
        out = []
        for k in names or [k for k in self._hits if k not in ("mix", "drums", "other")]:
            for t, s in self.hits(k, t0, t1):
                out.append((float(t), k, float(s)))
        return sorted(out)
