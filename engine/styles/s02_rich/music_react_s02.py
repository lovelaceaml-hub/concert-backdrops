"""Song 02's audio-reactive layer: turns the measured music into smooth per-frame control signals.

Reads react_s02.json (numbers only: beats, downbeats, sections, six instrument tracks with their own hits and
60 fps loudness, the strings split into low and high, the mix loudness and build, sung-word times; made in the
cloud by tools/react_sync/analyze.py). Falls back to the Music sync's sync.json (four tracks, 0.1 s energy) if
the richer file is missing.

Every signal is a pure function of time, so any frame can be rendered alone. A hit envelope peaks on the first
film frame at or after the measured hit (so the visual peak is within one frame of the sound), then decays.

    R = React()               # loads the data next to this file
    R.beat(t)                 # 1 on each beat, decaying
    R.hit("piano", t)         # envelope of the piano's own hits (strength weighted)
    R.env("vocals", t)        # the track's loudness, 0..1
    R.loud(t), R.build(t)     # whole mix
    R.section(t)              # (index, progress 0..1)
    R.recent("piano", t, 8)   # the last 8 hits: (time, strength, index), for placing one-off marks
"""
import json
import math
import os
from bisect import bisect_right

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 60


def _first_frame(h):
    return math.ceil(h * FPS - 1e-6) / FPS


class React:
    def __init__(self, path=None, sync_path=None):
        path = path or os.path.join(HERE, "react_s02.json")
        if os.path.isfile(path):
            d = json.load(open(path))
            self.rich = True
            self.tracks = {k: (np.asarray(v["env"], np.float32), [tuple(h) for h in v["hits"]])
                           for k, v in d["tracks"].items()}
            self.mix_loud = np.asarray(d["mix"]["loud"], np.float32)
            self.mix_build = np.asarray(d["mix"]["build"], np.float32)
            self.mix_bright = np.asarray(d["mix"]["bright"], np.float32)
            self.mix_hits = [tuple(h) for h in d["mix"]["hits"]]
            self.env_fps = d["fps"]
            self.sung = d.get("sung", {})
        else:
            d = json.load(open(sync_path or os.path.join(HERE, "sync_s02.json")))
            self.rich = False
            hop = d["stem_energy"]["frame_hop_seconds"]
            self.env_fps = 1.0 / hop
            self.tracks = {k: (np.asarray(v["curve"], np.float32),
                               [(h["time"], h["strength"]) for h in d["stem_hits"][k]])
                           for k, v in d["stem_energy"]["stems"].items()}
            tot = sum(v[0] for v in self.tracks.values())
            self.mix_loud = np.clip(tot / max(float(np.percentile(tot, 99)), 1e-6), 0, 1)
            k = np.ones(40) / 40
            slow = np.convolve(self.mix_loud, k, mode="same")
            self.mix_build = np.clip(np.gradient(slow) * self.env_fps * 4, -1, 1)
            self.mix_bright = self.mix_loud * 0.5
            self.mix_hits = []
            self.sung = {}
            # stand-ins until the six-track analysis exists
            self.tracks.setdefault("piano", self.tracks["other"])
            self.tracks.setdefault("strings_high", self.tracks["other"])
            self.tracks.setdefault("strings_low", self.tracks["bass"])
        # a hit counts only as loud as its track really is at that moment (absolute level, not the track's
        # own scale): onsets found in a near-silent track (bleed from other instruments) fade to nothing
        levels = {k: v.get("level", 0.05) for k, v in d["tracks"].items()} if self.rich else {}
        gated = {}
        for k, (env, hits) in self.tracks.items():
            lv = levels.get(k, 0.05)
            g = []
            for h, st in hits:
                i = int(h * self.env_fps)
                e = float(env[min(i + 1, len(env) - 1)]) if len(env) else 0.0
                g.append((h, round(st * min(1.0, e * lv / 0.010), 4)))
            gated[k] = (env, g)
        self.tracks = gated
        self.beats = list(d["beats"])
        self.downbeats = list(d["downbeats"])
        secs = d["sections"]
        self.sections = [s[0] if isinstance(s, list) else s["start"] for s in secs]
        self.duration = d.get("duration", d.get("duration_seconds"))
        self._hit_t = {k: [h[0] for h in v[1]] for k, v in self.tracks.items()}
        words = self.sung.get("words", [])
        self.word_starts = [w[0] for w in words]
        self.word_ends = [w[1] for w in words]

    # ---------------------------------------------------------------------------------------- primitives
    def _curve(self, arr, t, smooth=0.0):
        x = t * self.env_fps
        i = int(math.floor(x))
        if i < 0 or i >= len(arr) - 1:
            return 0.0
        f = x - i
        return float(arr[i] * (1 - f) + arr[i + 1] * f)

    @staticmethod
    def _pulse(times, t, decay, strengths=None, attack=0.0):
        """Sum of the last few hits, each jumping on its first frame and decaying exponentially."""
        i = bisect_right(times, t + 1e-6) - 1
        v = 0.0
        for j in range(i, max(i - 6, -1), -1):
            h = times[j]
            age = t - _first_frame(h)
            if age < -1e-6:
                continue
            if age > decay * 6:
                break
            s = strengths[j] if strengths is not None else 1.0
            v += s * math.exp(-max(age, 0.0) / decay)
        return min(v, 1.5)

    # ------------------------------------------------------------------------------------------ signals
    def beat(self, t, decay=0.22):
        return self._pulse(self.beats, t, decay)

    def downbeat(self, t, decay=0.45):
        return self._pulse(self.downbeats, t, decay)

    def hit(self, track, t, decay=0.25, min_strength=0.0):
        hits = self.tracks[track][1]
        if min_strength:
            hits = [h for h in hits if h[1] >= min_strength]
            times = [h[0] for h in hits]
        else:
            times = self._hit_t[track]
        return self._pulse(times, t, decay, [h[1] for h in hits])

    def env(self, track, t):
        return min(self._curve(self.tracks[track][0], t), 1.2)

    def loud(self, t):
        return self._curve(self.mix_loud, t)

    def build(self, t):
        return self._curve(self.mix_build, t)

    def bright(self, t):
        return self._curve(self.mix_bright, t)

    def section(self, t):
        i = max(0, bisect_right(self.sections, t) - 1)
        end = self.sections[i + 1] if i + 1 < len(self.sections) else (self.duration or t + 1)
        return i, min(max((t - self.sections[i]) / max(end - self.sections[i], 1e-6), 0.0), 1.0)

    def singing(self, t, release=0.25):
        """1 while a word is sung (a soft edge either side), from the sung-word times."""
        i = bisect_right(self.word_starts, t) - 1
        if i < 0:
            return 0.0
        s, e = self.word_starts[i], self.word_ends[i]
        if t <= e:
            return 1.0
        return math.exp(-(t - e) / release)

    def word_hit(self, t, decay=0.3):
        return self._pulse(self.word_starts, t, decay) if self.word_starts else self.hit("vocals", t, decay)

    def recent(self, track, t, n):
        hits = self.tracks[track][1]
        i = bisect_right(self._hit_t[track], t + 1e-6)
        out = []
        for j in range(max(0, i - n), i):
            if _first_frame(hits[j][0]) <= t + 1e-6:
                out.append((hits[j][0], hits[j][1], j))
        return out

    def hits(self, track, t0=0.0, t1=1e9, min_strength=0.0):
        return [h for h in self.tracks[track][1] if t0 <= h[0] <= t1 and h[1] >= min_strength]
