"""Song 03 music reaction layer (December 2, 2026): the recording's measured music as smooth control signals.

Reads react_s03.npz (beside this file; built in the cloud by tools/s03_react/build.py from the recording and its
Music sync, numbers only) and gives the film, for any song time t in seconds:

    R.beat(t)              a pulse on every beat (fast rise, 0.32 s fall), downbeats fuller
    R.down(t)              the downbeat accent alone (0.7 s fall)
    R.env(name, t)         an instrument family's loudness, 0..1, with its own attack and release
    R.hit(name, t)         that family's hits as pulses (peak on the frame nearest the hit, then a fall)
    R.loud(t), R.slow(t)   the whole mix's loudness (quick and slow), 0..1
    R.build(t)             -1..1: the music growing (positive) or falling away
    R.section(t)           index of the part of the song (see SECTIONS in the song file)
    R.key(tag)             times of a few key sung words (plain tags; the lyric text stays on Drive)

Families: timpani, snare, cymbal, bass, low_strings, strings, violins, piano, harp, choir. Each signal is
tabulated once on the 60 fps frame grid, so a frame reads its own exact sample: a hit's peak lands on the
frame nearest its measured time (within half a frame at 60 fps). Self-contained: it imports nothing from the
engine, so other songs' work cannot collide with it.
"""
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FAMILIES = ("timpani", "snare", "cymbal", "bass", "low_strings", "strings", "violins", "piano", "harp", "choir")

# per family: envelope attack, release (s); hit fall (s); smallest hit strength used
SHAPE = dict(timpani=(0.02, 0.45, 0.55, 0.18), snare=(0.02, 0.25, 0.30, 0.20), cymbal=(0.02, 0.6, 0.70, 0.20),
             bass=(0.05, 0.5, 0.45, 0.20), low_strings=(0.12, 0.9, 0.60, 0.22), strings=(0.10, 0.8, 0.50, 0.22),
             violins=(0.06, 0.6, 0.40, 0.22), piano=(0.02, 0.5, 0.40, 0.18), harp=(0.02, 0.5, 0.40, 0.18),
             choir=(0.10, 0.7, 0.50, 0.22))


def _follow(x, fps, attack, release):
    a, r = np.exp(-1.0 / (fps * max(attack, 1e-3))), np.exp(-1.0 / (fps * max(release, 1e-3)))
    y, v = np.empty(len(x)), 0.0
    for i, s in enumerate(x):
        k = a if s > v else r
        v = k * v + (1.0 - k) * s
        y[i] = v
    return y


def _pulses(times, strengths, n, fps, fall):
    """Impulses on the nearest frames, each falling away exponentially; the peak is on the hit's own frame."""
    imp = np.zeros(n)
    idx = np.clip(np.rint(np.asarray(times) * fps).astype(int), 0, n - 1)
    np.maximum.at(imp, idx, np.asarray(strengths, np.float64))
    k = np.exp(-1.0 / (fps * fall))
    y, v = np.empty(n), 0.0
    for i in range(n):
        v = max(v * k, imp[i])
        y[i] = v
    return y


class MusicReact:
    def __init__(self, path=None, total=None):
        z = np.load(path or os.path.join(HERE, "react_s03.npz"))
        self.fps = fps = float(z["fps"])
        self.duration = float(z["duration"])
        n = int(np.ceil(max(self.duration, total or 0.0) * fps)) + 2
        self.n = n
        self.provisional = bool(z["provisional"]) if "provisional" in z.files else False

        def pad(a):
            a = np.asarray(a, np.float64)
            return np.pad(a, (0, max(0, n - len(a))))[:n]

        self._loud = pad(z["loud"])
        self._slow = _follow(self._loud, fps, 1.0, 2.2)
        if "build" in z.files:
            self._build = pad(z["build"])
        else:
            sm = np.convolve(self._slow, np.ones(int(fps)) / fps, mode="same")
            self._build = np.clip(np.gradient(sm) * fps * 4.0, -1, 1)
        self.beats = np.asarray(z["beats"], np.float64)
        self.downbeats = np.asarray(z["downbeats"], np.float64)
        self.sections = np.asarray(z["sections"], np.float64)
        # beat pulses: every beat at a strength that follows the music's loudness; downbeats fuller
        lv = np.interp(self.beats, np.arange(n) / fps, self._slow)
        isdown = np.isin(np.round(self.beats, 2), np.round(self.downbeats, 2))
        self._beat = _pulses(self.beats, np.where(isdown, 1.0, 0.6) * (0.45 + 0.55 * lv), n, fps, 0.32)
        self._down = _pulses(self.downbeats, np.ones(len(self.downbeats)), n, fps, 0.7)
        self._env, self._hit, self.hit_times = {}, {}, {}
        for f in FAMILIES:
            att, rel, fall, smin = SHAPE[f]
            e = pad(z["env_" + f]) if ("env_" + f) in z.files else np.zeros(n)
            self._env[f] = np.clip(_follow(np.clip(e, 0, 1.2), fps, att, rel), 0, 1)
            h = np.asarray(z["hits_" + f], np.float64).reshape(-1, 2) if ("hits_" + f) in z.files else np.zeros((0, 2))
            h = h[h[:, 1] >= smin]
            self.hit_times[f] = h
            self._hit[f] = _pulses(h[:, 0], np.clip(h[:, 1] * 1.4, 0, 1), n, fps, fall)
        self.keys = {k[4:]: np.asarray(z[k], np.float64) for k in z.files if k.startswith("key_")}
        self.word_start = np.asarray(z["word_start"], np.float64) if "word_start" in z.files else np.zeros(0)
        self.phrase_start = np.asarray(z["phrase_start"], np.float64) if "phrase_start" in z.files else np.zeros(0)
        self._phrase = _pulses(self.phrase_start, np.ones(len(self.phrase_start)), n, fps, 0.8)
        self._word = _pulses(self.word_start, np.full(len(self.word_start), 0.6), n, fps, 0.25)

    # -------------------------------------------------------------------- lookups (a frame's own sample)
    def _at(self, arr, t):
        i = int(np.rint(float(t) * self.fps))
        return float(arr[i]) if 0 <= i < self.n else 0.0

    def beat(self, t):
        return self._at(self._beat, t)

    def beat_soft(self, t):
        """The beat pulse with a short eased rise (about 0.1 s): for things that MOVE on the beat (a swelling heart, a
        flame stretching), so the motion never jumps in one frame; it still peaks on the beat."""
        if not hasattr(self, "_beat_soft"):
            self._beat_soft = _follow(self._beat, self.fps, 0.03, 0.30)
        return self._at(self._beat_soft, t)

    def down_soft(self, t):
        if not hasattr(self, "_down_soft"):
            self._down_soft = _follow(self._down, self.fps, 0.03, 0.6)
        return self._at(self._down_soft, t)

    def down(self, t):
        return self._at(self._down, t)

    def env(self, name, t):
        return self._at(self._env[name], t)

    def hit(self, name, t):
        return self._at(self._hit[name], t)

    def cum(self, name, t):
        """The running total of a family's loudness up to t, in seconds of full loudness: for things that move
        faster while that instrument plays (an orbit that speeds up with the strings) without ever jumping."""
        if not hasattr(self, "_cum"):
            self._cum = {}
        if name not in self._cum:
            src = self._slow if name == "loud" else self._env[name]
            self._cum[name] = np.cumsum(src) / self.fps
        i = int(np.clip(np.rint(float(t) * self.fps), 0, self.n - 1))
        return float(self._cum[name][i])

    def loud(self, t):
        return self._at(self._loud, t)

    def slow(self, t):
        return self._at(self._slow, t)

    def build(self, t):
        return self._at(self._build, t)

    def phrase(self, t):
        """A soft pulse as each sung phrase begins."""
        return self._at(self._phrase, t)

    def word(self, t):
        """A small pulse on each sung word."""
        return self._at(self._word, t)

    def section(self, t):
        s = self.sections
        k = int(np.searchsorted(s[:, 0], float(t), side="right")) - 1
        return max(k, 0)

    def key(self, tag):
        return self.keys.get(tag, np.zeros(0))

    def hits(self, name, t0=-1e9, t1=1e9, smin=0.0):
        h = self.hit_times[name]
        m = (h[:, 0] >= t0) & (h[:, 0] < t1) & (h[:, 1] >= smin)
        return h[m]

    def nearest_hit(self, t, names=FAMILIES, window=0.6, smin=0.3):
        """The strongest hit of the given families within `window` s of t (for landing a big moment exactly)."""
        best = None
        for f in names:
            h = self.hits(f, t - window, t + window, smin)
            for ht, s in h:
                score = s - 0.4 * abs(ht - t)
                if best is None or score > best[0]:
                    best = (score, float(ht))
        return t if best is None else best[1]

    def snap_beat(self, t, down=True):
        b = self.downbeats if down else self.beats
        return float(b[np.argmin(np.abs(b - t))]) if len(b) else t

    # ------------------------------------------------------------------------ measurement for the report
    def event_rate(self, t0, t1, smin=None):
        """Distinct audio-driven events between t0 and t1 per minute (beats + every family's hits used)."""
        n = int(((self.beats >= t0) & (self.beats < t1)).sum())
        for f in FAMILIES:
            n += len(self.hits(f, t0, t1, smin if smin is not None else SHAPE[f][3]))
        return 60.0 * n / max(t1 - t0, 1e-6), n
