"""Song 5 audio-reactive layer: turns the measured music into smooth per-frame control signals.

The numbers come from the cloud job "Song 5 music reactions" (tools/s05_react/extract.py, Demucs 6-stem
separation of the concert recording) and live in engine/songs/s05_react_data.npz: 100 Hz envelopes of eleven
instrument groups, the time and strength of every hit in each group, loudness curves, beats and downbeats.
No sound and no words are stored.

Everything is a pure function of song time t (seconds), so parallel cloud machines agree frame for frame.
A hit's response peaks on the first video frame at or after the measured hit (never before it: the eye
forgives light that answers a sound, not light that anticipates it), so every visual peak lands within one
frame of its sound at 60 fps.

    import music_react_s05 as MR
    R = MR.React()
    R.beat(t)               beat pulse 0..1 (1 on the beat, decays); downbeats are stronger
    R.down(t)               downbeat accent 0..1
    R.hit("kick", t)        the latest kick hit's response 0..1 (attack on the hit, exponential decay)
    R.hits_in("piano", a, b) the piano hits between a and b (times, strengths): one element per note
    R.env("high", t)        smoothed envelope 0..1 of the high strings (attack fast, release slower)
    R.curve("swell", t)     loudness swells; "loud" fast, "build" slow growth, "bright" timbre
    R.section(t)            index of the music section

Groups: kick (bass drum, timpani), snare (snare, hand percussion), cymbal, bass, piano, harp (plucked strings),
low (cellos, horns, trombones), mid (violas, violins, horns, woodwinds), high (high violins, flutes, bells),
choir, mix.
"""
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "songs", "s05_react_data.npz")

# how quickly each group's response fades after a hit (seconds to fall to about a third)
DECAY = dict(kick=0.30, snare=0.18, cymbal=0.40, bass=0.35, piano=0.45, harp=0.35, low=0.6, mid=0.5, high=0.4,
             choir=0.6, mix=0.25, beat=0.28, down=0.5)


class React:
    def __init__(self, path=DATA, fallback_times=None):
        self.ok = os.path.isfile(path)
        if self.ok:
            d = np.load(path, allow_pickle=False)
            self.sr = int(d["sr_env"])
            self.groups = [str(g) for g in d["groups"]]
            self._env = d["env"].astype(np.float32) / 255.0
            self.curves = {k[6:]: d[k].astype(np.float32) / 255.0 for k in d.files if k.startswith("curve_")}
            self.hits = {g: (np.asarray(d["hits_" + g], np.float64), np.asarray(d["str_" + g], np.float32))
                         for g in self.groups}
            beats = np.asarray(d["beats"], np.float64)
            downs = np.asarray(d["downbeats"], np.float64)
            self.duration = float(d["duration"])
        else:   # before the measurement exists: beats only (so the scene can still be drafted)
            ft = fallback_times
            beats, downs = np.asarray(ft.BEATS, float), np.asarray(ft.DOWNBEATS, float)
            self.sr, self.groups, self.duration = 100, [], ft.DURATION
            n = int(self.duration * 100) + 1
            self._env = np.zeros((0, n), np.float32)
            self.curves = {k: np.full(n, 0.5, np.float32) for k in ("loud", "swell", "build", "bright")}
            self.hits = {}
        if fallback_times is not None:   # the song file's beat grid is the reference for the story
            beats, downs = np.asarray(fallback_times.BEATS, float), np.asarray(fallback_times.DOWNBEATS, float)
        self.beats, self.downs = beats, downs
        self.hits["beat"] = (beats, np.where(np.isin(np.round(beats, 2), np.round(downs, 2)), 1.0, 0.8))
        self.hits["down"] = (downs, np.ones(len(downs), np.float32))
        # smoothed envelopes: fast attack, slower release, so shapes swell with the instruments, never flicker
        self._smooth = {}
        for i, g in enumerate(self.groups):
            self._smooth[g] = self._ar(self._env[i], 0.03, 0.25)

    # ------------------------------------------------------------- building blocks
    @staticmethod
    def _ar(x, att, rel, sr=100):
        a, r = 1 - math.exp(-1 / (att * sr)), 1 - math.exp(-1 / (rel * sr))
        y = np.empty_like(x)
        v = 0.0
        for i, s in enumerate(x):
            v += (s - v) * (a if s > v else r)
            y[i] = v
        return y

    def _sample(self, arr, t):
        x = t * self.sr
        i = int(math.floor(x))
        if i < 0:
            return float(arr[0]) if len(arr) else 0.0
        if i >= len(arr) - 1:
            return float(arr[-1]) if len(arr) else 0.0
        f = x - i
        return float(arr[i] * (1 - f) + arr[i + 1] * f)

    def hit(self, group, t, decay=None, min_strength=0.0, fps=60.0):
        """Response to the latest hit of a group: 1 x strength on the hit's frame, fading exponentially.
        The hit is quantised up to the frame grid so the peak is on the first frame at or after the sound."""
        if group not in self.hits:
            return 0.0
        ts, st = self.hits[group]
        if len(ts) == 0:
            return 0.0
        k = DECAY.get(group, 0.3) if decay is None else decay
        i = int(np.searchsorted(ts, t + 1e-6, side="right")) - 1
        keep = 1.0
        # the last few hits add up softly (each new hit always lifts the response, even in a stronger one's tail)
        for j in range(i, max(i - 6, -1), -1):
            if st[j] < min_strength:
                continue
            th = math.ceil(ts[j] * fps - 1e-6) / fps
            dt = t - th
            if dt < -1e-6:
                continue
            if dt > 5 * k:
                break
            keep *= 1.0 - float(st[j]) * math.exp(-max(dt, 0.0) / k)
        return 1.0 - keep

    def beat(self, t):
        return self.hit("beat", t)

    def down(self, t):
        return self.hit("down", t)

    def env(self, group, t):
        if group not in self._smooth:
            return 0.0
        return self._sample(self._smooth[group], t)

    def raw(self, group, t):
        if group not in self.groups:
            return 0.0
        return self._sample(self._env[self.groups.index(group)], t)

    def curve(self, name, t):
        return self._sample(self.curves[name], t) if name in self.curves else 0.5

    def hits_in(self, group, a, b, min_strength=0.0):
        if group not in self.hits:
            return np.zeros(0), np.zeros(0)
        ts, st = self.hits[group]
        m = (ts >= a) & (ts < b) & (st >= min_strength)
        return ts[m], st[m]

    def nearest(self, group, t, window=0.25, min_strength=0.0):
        """The measured hit of a group closest to t (within window), else t: snaps an authored moment to the music."""
        ts, st = self.hits_in(group, t - window, t + window, min_strength)
        if len(ts) == 0:
            return t
        return float(ts[np.argmin(np.abs(ts - t))])

    def count(self, group, a, b, min_strength=0.0):
        return int(len(self.hits_in(group, a, b, min_strength)[0]))
