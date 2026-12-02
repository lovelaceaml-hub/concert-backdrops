"""Song 9 music reaction: the measured music turned into smooth control signals, one value per moment.

Self-contained for Song 9 ("Let's Save the World", engine/songs/s09_rich.py); other songs keep their own.
The data is numbers only (engine/songs/s09_rich_react.npz, from the cloud job tools/s09_rich/extract.py: a
six-stem split of the soloist recording, the orchestra split into three bands, and the Music sync's beats,
downbeats and sections). No audio and no words are stored.

The six-stem split showed the soloist recording is a solo piano (the drum, voice, guitar and orchestra stems are
silent), so the instruments of this film are the piano's registers, each driving its own part of the picture.

Channels (each has an envelope 0..1 at 60 per second and a list of hits with strengths 0..1):
  mix          the whole recording (loudness)
  piano        every piano note (the piano stem)
  piano_low    the left hand's bass notes and octaves (30 to 220 Hz): the piano's "timpani"
  piano_mid    the chords and the accompaniment (220 Hz to 1 kHz)
  piano_high   the right hand's melody, the sung line (1 to 4 kHz)
  piano_top    the bright top notes (4 to 10 kHz): silent in this recording (an mp3 with little up there)
  percussive   the struck attack of the notes (the mix's percussive part): the piano's "drums"
  harmonic     the held, ringing part
  bass         a little real bass where Demucs finds it

Signals (all pure functions of t, cheap enough to call per frame many times):
  R.env(ch, t)               the channel's level, smoothed with a quick attack and a softer release; 0 is about
                             25 dB under the channel's loudest, so quiet playing truly rests
  R.hit(ch, t, decay=0.35)   a pulse on each hit of the channel: jumps up within a frame, decays
  R.beat(t), R.downbeat(t)   pulses on every beat and every downbeat
  R.loud(t)                  overall loudness (0..1, about half a second of smoothing)
  R.build(t)                 the slow swell (about four seconds): grows the picture through builds
  R.section(t)               the index of the section (0..10) from the Music sync
  R.hits(ch, t0, t1, s=0.3)  the hits of a channel between two times (times, strengths), for spawning events
"""
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "songs", "s09_rich_react.npz")
RATE = 60.0
FLOOR = 0.40            # envelopes are stored over 42 dB; the bottom 17 dB are treated as rest
CHANNELS = ("mix", "piano", "piano_low", "piano_mid", "piano_high", "piano_top", "percussive", "harmonic", "bass",
            "melody", "drums", "guitar", "other")


def follow(x, rate, attack, release):
    """One-pole follower with separate attack and release (seconds)."""
    a = np.exp(-1.0 / (rate * max(attack, 1e-4)))
    r = np.exp(-1.0 / (rate * max(release, 1e-4)))
    y = np.empty(len(x))
    v = float(x[0]) if len(x) else 0.0
    for i, s in enumerate(x):
        k = a if s > v else r
        v = k * v + (1.0 - k) * s
        y[i] = v
    return y


def _pulses(times, strengths, n, decay, attack=0.012):
    """A pulse train on the 60 Hz grid: each hit rises over `attack` and decays exponentially (max, not sum)."""
    out = np.zeros(n)
    span = int(decay * 6 * RATE) + 2
    for t, s in zip(times, strengths):
        i0 = int(np.floor(t * RATE))
        if i0 >= n or i0 < -span:
            continue
        idx = np.arange(max(i0, 0), min(i0 + span, n))
        dt = idx / RATE - t + 1e-4          # a hit on a frame lights that frame (not the next)
        v = s * np.where(dt < 0, 0.0, np.minimum(1.0, (dt + 1.0 / RATE) / attack) * np.exp(-np.maximum(dt, 0) / decay))
        out[idx] = np.maximum(out[idx], v)
    return out


class React:
    def __init__(self, path=DATA, length=300.0):
        d = np.load(path)
        self.n = int(length * RATE)
        self.raw, self.hit_t, self.hit_s = {}, {}, {}
        for ch in CHANNELS:
            if f"env_{ch}" not in d:
                continue
            e = np.clip((d[f"env_{ch}"].astype(np.float64) / 255.0 - FLOOR) / (1.0 - FLOOR), 0.0, 1.0)
            self.raw[ch] = np.pad(e, (0, max(0, self.n - len(e))))[:self.n]
            self.hit_t[ch] = np.asarray(d[f"hit_t_{ch}"], np.float64)
            self.hit_s[ch] = np.asarray(d[f"hit_s_{ch}"], np.float64)
        self.beats = np.asarray(d["beats"], np.float64)
        self.downbeats = np.asarray(d["downbeats"], np.float64)
        self.sections = np.asarray(d["sections"], np.float64)
        self._env = {ch: follow(e, RATE, 0.03, 0.25) for ch, e in self.raw.items()}
        mix = self.raw["mix"]
        self._loud = follow(mix, RATE, 0.15, 0.6)
        k = np.exp(-0.5 * (np.arange(-480, 481) / 160.0) ** 2)
        self._build = np.convolve(np.pad(mix, 480, mode="edge"), k / k.sum(), mode="valid")
        lo, hi = np.percentile(self._build[: int(271 * RATE)], [5, 99])
        self._build = np.clip((self._build - lo) / max(hi - lo, 1e-6), 0, 1)
        self._beat = _pulses(self.beats, np.ones(len(self.beats)), self.n, 0.32)
        self._down = _pulses(self.downbeats, np.ones(len(self.downbeats)), self.n, 0.55)
        self._hits = {}
        self.mute = []           # (t0, t1) ranges where every reaction rests (the pause)

    # ------------------------------------------------------------------ lookups
    def _at(self, arr, t):
        x = t * RATE
        i = int(np.floor(x))
        if i < 0:
            return float(arr[0]) * 0.0
        if i >= len(arr) - 1:
            return 0.0
        f = x - i
        v = float(arr[i] * (1 - f) + arr[i + 1] * f)
        for a, b in self.mute:
            if a <= t < b:
                return v * min(1.0, max(0.0, (t - b + 0.6) / 0.6, (a + 0.3 - t) / 0.3))
        return v

    def env(self, ch, t):
        return self._at(self._env[ch], t) if ch in self._env else 0.0

    def hit(self, ch, t, decay=0.35):
        key = (ch, round(decay, 3))
        if key not in self._hits:
            self._hits[key] = _pulses(self.hit_t.get(ch, []), self.hit_s.get(ch, []), self.n, decay)
        return self._at(self._hits[key], t)

    def beat(self, t):
        return self._at(self._beat, t)

    def downbeat(self, t):
        return self._at(self._down, t)

    def loud(self, t):
        return self._at(self._loud, t)

    def build(self, t):
        return self._at(self._build, t)

    def section(self, t):
        return int(np.searchsorted(self.sections[:, 0], t, side="right") - 1)

    def hits(self, ch, t0, t1, s=0.3):
        tt, ss = self.hit_t.get(ch, np.zeros(0)), self.hit_s.get(ch, np.zeros(0))
        m = (tt >= t0) & (tt < t1) & (ss >= s)
        return tt[m], ss[m]


_R = None


def get():
    global _R
    if _R is None:
        _R = React()
    return _R
