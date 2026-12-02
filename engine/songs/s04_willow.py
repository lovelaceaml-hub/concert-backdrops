"""Song 04, I'm Sorry, Please Forgive Me: "The Bowing Willow", the full film (approved design 2026-12-02,
project-docs/concert-bible/songs/s04.md).

Before dawn, in the last of the rain, two willows stand on opposite banks of a stream. One bows first: a long
branch sweeps low over the water to the other bank (Apology). The other lifts a branch to meet it and the two
weave into one living arch (Inclusiveness), a bridge where there was a gap; the cold ache hidden in the second
tree turns rose. Downstream, pair after pair bows and joins, until the valley is a river of arches in the first
rose light. No people.

Music (the catalog recording s04, 219.435 s, never committed; numbers only in engine/songs/s04_rich_data/,
read through engine/music_react_s04.py). Cohesive, not one effect per sound: the beat sways the willow strands,
each bar drops water from their tips, the piano is the falling rain and leaves, the strings are the wind and
the sweep of the branch, loudness grows the light, the sections change the scene, and the big effects land on
the real moments (the bow landing, the arch forming, the two "warm heart" climaxes, the wave of light, "one").
"""
import math
import os

import numpy as np

from track import Track
from p3d import brand as BR
from p3d.camera import Rig, dolly
from music_react_s04 import React
from concert_bookends import Bookends

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SONG_ID = os.environ.get("SONG", os.path.splitext(os.path.basename(__file__))[0])
FEATURES = os.environ.get("FEATURES", os.path.join(ROOT, "work", SONG_ID, "features.npz"))

FPS = 30
W, H = 1920, 1080
ASPECT = W / H
MUSIC_END = 219.435
TOTAL = 234.5
SONG_END = MUSIC_END
NFRAMES = int(round(TOTAL * FPS))
HORIZON = 0.45
lin = BR.lin

NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]

LEAF = "#9fc7a8"
LEAF_WARM = "#ffd9a0"
RAIN_C = "#aebbd4"
KNOT = "#7fb2ff"

_RX = React(60, int(234.5 * 60) + 2, 219.435)
_c = _RX.cue
T = dict(sorry=_c("sorry", 0, 28.66), pain=_c("pain", 0, 37.48), hands=_c("hands", 0, 42.12),
         humbled=_c("humbled", 0, 44.22), eyes=48.44, embrace=_c("embrace", 0, 59.02),
         wounded=_c("heart", 0, 63.6), hands2=_c("hands", 1, 66.74), gift=74.5, chorus1=75.38,
         loud1=84.6, warm1=_c("warm", 0, 86.08), kingdom=_c("kingdom", 0, 92.54), change=_c("change", 0, 100.34),
         interlude=101.54, verse2=127.68, compassion=_c("compassion", 0, 146.36), chorus2=153.7,
         warm2=_c("warm", 1, 162.96), proclaim=_c("proclaim", 0, 175.58), final=179.98,
         unity=_c("unity", 0, 189.12), one=_c("one", 0, 202.14), one2=_c("one", 1, 206.82), last=213.86)
# downstream pairs join one after another on the sung phrases and downbeats of verse 2
_ph = [p for p in _RX.phrases if 128.0 < p < 153.0]
_db = [d for d in _RX.downbeats if 128.0 < d < 156.0]
NPAIRS = 12
JOIN = sorted(set([round(x, 2) for x in ([133.24] + _ph + _db[::3])]))[:7]
while len(JOIN) < 7:
    JOIN.append(JOIN[-1] + 3.0)
# the rest join on the downbeats of chorus 2, the last just before the wave of light
_db2 = [d for d in _RX.downbeats if 156.0 < d < 174.0]
JOIN = sorted(JOIN) + [float(x) for x in (_db2[::max(1, len(_db2) // 5)] if _db2 else [158, 161, 164, 167, 170])][:5]
while len(JOIN) < NPAIRS:
    JOIN.append(JOIN[-1] + 3.0)


# the shared bookends (engine/concert_bookends.py): the title card over the night rain, the corner logo in calm
# passages, and the ending: the Earth forms on the second "one in your love", the nine expression symbols
# circle it, it becomes the emblem on the last chord, and the pastel end card (dawn) settles before the hold
BOOK = dict(title=(0.8, 3.2, 13.0, 14.8), corner=[(16.5, 25.5), (104.0, 113.0), (129.0, 137.5), (181.0, 188.5)],
            world=T["one2"] + 0.1, burst=T["last"] - 0.4, logo=(T["last"] - 0.8, T["last"] + 1.2),
            card=(T["last"] + 1.2, T["last"] + 3.6))


def gather(t):
    """The valley's light leaving for the Earth in the ending (0 .. 1)."""
    return _ss(BOOK["world"], BOOK["logo"][0], t)


def _ss(a, b, x):
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def _bump(t, t0, rise, fall):
    if t < t0:
        return 0.0
    if t < t0 + rise:
        return _ss(t0, t0 + rise, t)
    return math.exp(-(t - t0 - rise) / fall)


def bow(t):
    """How far the first willow has bowed (0 upright, 1 its branch rests on the far bank)."""
    return _ss(T["sorry"] - 0.5, T["humbled"], t)


def meet(t):
    """The second willow's branch rising to meet it (0..1), woven into one arch by 1."""
    return _ss(T["embrace"] - 4.5, T["embrace"], t)


def warmth(t):
    return 0.2 * _ss(T["sorry"], T["eyes"], t) + 0.8 * _ss(T["wounded"], T["chorus1"] + 6.0, t)


def rain(t):
    base = 0.55 + 0.25 * _ss(4.0, 24.0, t) + 0.2 * _ss(T["sorry"] - 3.0, T["sorry"], t)
    if t < MUSIC_END:
        base += 0.25 * RX().env("strings_mid", t)
    return base * (1.0 - _ss(T["hands2"], T["chorus1"] + 2.0, t))


def dawn(t):
    return _ss(T["chorus1"], T["chorus2"] + 8.0, t)


def flare(t):
    # each rises over half a second and peaks exactly on its measured moment (the loudest hit of chorus 1, the
    # sung "warm" of chorus 2, the two sung "one"s)
    return max(_bump(t, T["loud1"] - 0.5, 0.5, 3.2), _bump(t, T["warm2"] - 0.5, 0.5, 3.8),
               _bump(t, T["one"] - 0.4, 0.4, 3.0), 0.8 * _bump(t, T["one2"] - 0.4, 0.4, 3.0))


def joined(k, t):
    """Pair k downstream: 0 apart, 1 its branches woven into an arch (it bows on its own join time)."""
    return _ss(JOIN[k] - 1.6, JOIN[k] + 1.4, t)


def wave(t, u):
    """The wave of light that runs out along the arches on "proclaim" (u: 0 here .. 1 the furthest)."""
    if t < T["proclaim"] - 0.2:
        return 0.0
    d = (t - T["proclaim"] + 0.2) - u * 3.2
    return math.exp(-(d / 0.5) ** 2) if d > -1.5 else 0.0


def unity(t):
    return _ss(T["unity"] - 0.5, T["unity"] + 3.0, t)


def RX():
    global _R
    if _R is None or _R.fps != FPS:
        _R = React(FPS, int(round(TOTAL * FPS)) + 2, MUSIC_END)
    return _R


_R = None


def _db(x):
    return 20.0 * np.log10(np.maximum(x, 1e-7))


def _ar(x, attack, release):
    a = np.exp(-1.0 / (FPS * max(attack, 1e-4)))
    r = np.exp(-1.0 / (FPS * max(release, 1e-4)))
    y = np.zeros_like(x)
    v = 0.0
    for i, s_ in enumerate(x):
        k = a if s_ > v else r
        v = k * v + (1.0 - k) * s_
        y[i] = v
    return y


class Song:
    """The loudness the engine's own world reacts to (engine/analyze.py features)."""

    def __init__(self):
        d = np.load(FEATURES)
        t = d["times"]
        ft = np.arange(NFRAMES) / FPS
        n = np.clip((_db(d["rms"]) + 36.0) / 23.0, 0.0, 1.0)
        n_f = np.interp(ft, t, n, right=0.0)
        self.env = _ar(n_f, 0.07, 0.45)
        self.env_slow = _ar(n_f, 1.0, 1.5)
        self.hi = np.zeros(NFRAMES)
        self.pulse = np.zeros(NFRAMES)
        self.ridge = np.full(2048, 0.006, dtype="f4")
        self.rings = []
        self.ring_t = np.array([])

    def lantern(self, t):
        return 0.5, HORIZON

    def rings_at(self, t, n=16, life=4.5):
        return []


_Z = Track([(0, 0.0), (TOTAL, 0.0)])
SKY_TOP = Track([(0, lin("#04061a")), (TOTAL, lin("#04061a"))])
SKY_MID = Track([(0, lin("#0d1438")), (TOTAL, lin("#0d1438"))])
SKY_HOR = Track([(0, lin("#26305e")), (TOTAL, lin("#26305e"))])
GLOW = Track([(0, lin("#ffe2c6")), (TOTAL, lin("#ffe2c6"))])
SUN_INT = SUN_Y = SUN_SIZE = STARS = MILKY = CLOUDS = AURORA = RAIN = MOTES = LANTERNS = PETALS = _Z
RAYS = PART = TRAIL = _Z
ZOOM = Track([(0, 1.0), (TOTAL, 1.0)])
EXPOSURE = Track([(0, 1.0), (TOTAL, 1.0)])
FADE = Track([(0, 1.0), (TOTAL, 1.0)])
TEXT_SHADOW = 1.0
BOTTOM_CALM = 0.0


def MOTE_COLORS(t):
    return ("#ffe4bf", "#ffb98c")


PETAL_COLORS = ("#ff9fb2", "#ffe0d2")
STAR_POS = [(0.12 + 0.095 * i, 0.9) for i in range(9)]
OFF = dict(form=1e9, hold=1e9, star=1e9)
_LABELS = ["Greeting", "Gratitude", "Apology", "Inclusiveness", "Concession", "Respect", "Encouragement",
           "Consideration", "Compliment"]
from p3d.words import EXPRESSIONS as _EX
PHRASES = [dict(label=e["label"], lines=list(e["lines"]), size=120, **OFF) for e in _EX]
PHRASES[2].update(size=112, form=T["sorry"] - 0.5, hold=T["sorry"] + 6.4, star=-100.0, arrive=T["sorry"] + 8.0,
                  color=_EX[2]["color"], glow="#fff0c2")
PHRASES[3].update(size=128, form=T["embrace"] - 0.5, hold=T["embrace"] + 6.0, star=-100.0,
                  arrive=T["embrace"] + 7.6, color=_EX[3]["color"], glow="#dcf5d2")
FORM_DUR = 2.0
NINTH = 1e9
TITLE_HIT = 1e9
TITLE = dict(label="Healing Concert", lines=["The Words of Mother’s Love"], size=150, **OFF)
FRAGMENTS = []
TAGLINE = dict(text="x", t0=1e9, t1=1e9 + 4.0)
CREDIT = dict(song="I’m Sorry, Please Forgive Me", concert="The Words of Mother’s Love That Bring Peace", t_in=1e9, t_full=1e9 + 1, t_move=1e9 + 2, t_rest=1e9 + 3, scale=0.34,
              alpha_rest=0.0, margin_x=0.03, margin_top=0.048)


def credit_state(t, bbox):
    return (0.5, 0.5, 1.0, 0.0), (0.5, 0.5)


WAVES = []

# ------------------------------------------------------------------------------------ the place
A_ROOT = np.array([-4.2, 0.0, -3.0])      # the willow that bows first (left bank)
B_ROOT = np.array([4.4, 0.0, -4.2])       # the willow that was hurt (right bank)
MID = np.array([0.1, 0.0, -3.6])          # over the middle of the stream


def _bez(p0, p1, p2, p3, n):
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * p1 + 3 * (1 - u) * u ** 2 * p2 + u ** 3 * p3


def river_x(z):
    """The stream winds away from us: its middle at depth z (0 here, swinging left and right further off)."""
    z = np.asarray(z, np.float64)
    d = np.clip(-z - 8.0, 0.0, None)
    return 7.0 * np.sin(d * 0.045) * np.clip(d / 20.0, 0.0, 1.0)


class Willow:
    """One willow: a leaning trunk, a crown of limbs, and hanging strands of small leaves that sway."""

    def __init__(self, root, lean, height, seed, n_strands=150, scale=1.0):
        rng = np.random.default_rng(seed)
        self.root = np.asarray(root, np.float64)
        self.h = height * scale
        self.lean = lean
        self.top = self.root + np.array([lean * 0.9 * scale, self.h, 0.0])
        self.trunk = _bez(self.root, self.root + np.array([lean * 0.1, self.h * 0.4, 0]),
                          self.top + np.array([-lean * 0.4, -self.h * 0.3, 0.2]), self.top, 60)
        # strand anchors over a dome of crown
        a = rng.uniform(0, math.tau, n_strands)
        r = (rng.random(n_strands) ** 0.6) * 2.6 * scale
        self.anc = self.top + np.stack([r * np.cos(a) * 1.15, 0.35 * scale - 0.18 * r ** 2 / scale
                                        + rng.normal(0, 0.15, n_strands), r * np.sin(a) * 0.8], 1)
        self.len = (2.6 + 2.2 * rng.random(n_strands)) * scale
        self.len = np.minimum(self.len, self.anc[:, 1] - 0.25)
        self.ph = rng.uniform(0, math.tau, n_strands)
        self.seed = rng.random(n_strands)
        self.k = 26
        self.limbs = [_bez(self.top - np.array([0, 0.6 * scale, 0]), self.top + np.array([lean * 0.2, 0.3, 0]),
                           p + np.array([0, 0.5, 0]), p, 18) for p in self.anc[::10]]

    def strands(self, t, sway, gust):
        k = self.k
        s = np.linspace(0, 1, k)[None, :]
        x = self.anc[:, 0:1] + s * 0.25 * np.sign(self.lean) + (sway * 0.25 + gust * 0.4) * s ** 1.6 \
            * np.sin(t * 0.7 + self.ph[:, None])
        y = self.anc[:, 1:2] - s * self.len[:, None]
        z = self.anc[:, 2:3] + 0.12 * s ** 1.5 * np.cos(t * 0.6 + self.ph[:, None])
        return np.stack([x, y, z], -1)        # (n, k, 3)

    def sample(self, t, col, glow, sway=0.5, gust=0.0, bright=1.0, fog=1.0):
        out = self._sample(t, col, glow, sway, gust, bright)
        if fog != 1.0:
            for b in out:
                b["fog"] = fog
        return out

    def _sample(self, t, col, glow, sway, gust, bright):
        out = []
        P = self.strands(t, sway, gust)
        n, k, _ = P.shape
        leaves = P.reshape(-1, 3)
        idx = np.arange(n * k)
        tip = np.tile(np.linspace(0, 1, k), n)
        out.append(dict(pos=leaves.astype(np.float32), size=0.055, color=col * (0.6 + 0.6 * tip[:, None]),
                        alpha=(0.55 * bright * (0.5 + 0.5 * tip)).astype(np.float32), kind="petal",
                        rot=np.stack([np.sin(idx * 1.7), np.cos(idx * 0.9)], 1).astype(np.float32),
                        seed=((idx * 0.61803) % 1).astype(np.float32), twinkle=0.25 + 0.4 * glow))
        out.append(dict(pos=P[:, :-1].reshape(-1, 3).astype(np.float32), pos2=P[:, 1:].reshape(-1, 3).astype(np.float32),
                        size=0.012, color=col * 0.35, alpha=0.35 * bright, kind="line", reflect=True))
        out.append(dict(pos=self.trunk[:-1].astype(np.float32), pos2=self.trunk[1:].astype(np.float32),
                        size=0.10 + 0.18 * (1 - np.linspace(0, 1, 59)).astype(np.float32), color=col * 0.18,
                        alpha=0.6 * bright, kind="ribbon"))
        for L in self.limbs:
            out.append(dict(pos=L[:-1].astype(np.float32), pos2=L[1:].astype(np.float32), size=0.035,
                            color=col * 0.2, alpha=0.5 * bright, kind="ribbon"))
        # the inner glow of the crown
        out.append(dict(pos=(self.top + np.array([0, -0.6, 0]))[None].astype(np.float32), size=5.5 * self.h / 6.0,
                        color=col * 0.45, alpha=np.array([0.18 * glow * bright], np.float32), kind="soft"))
        return out


def arch_curve(t, n=80):
    """The two bowed branches: the first sweeps from A's crown down over the water toward the far bank; the
    second rises from B's crown; they meet at the apex over the middle of the stream and weave into one arch."""
    b, m = bow(t), meet(t)
    a0 = A_ROOT + np.array([1.4, 4.8, 0.2])
    b0 = B_ROOT + np.array([-1.2, 4.4, 0.2])
    apex = MID + np.array([0.0, 5.9, 0.2])
    low = MID + np.array([2.2, 0.6, 0.4])           # the bow: its tips touch the water near the far bank
    end_a = a0 + np.array([0.8, -0.3, 0])
    end_a = end_a * (1 - b) + low * b
    end_a = end_a * (1 - m) + apex * m
    ta = np.array([-1.8, 0.9 * (1 - m), 0.0])        # the tangent back from the tip: hangs down while bowing
    A = _bez(a0, a0 + np.array([1.4, 1.0 + 0.6 * m, 0]), end_a + ta, end_a, n)
    end_b = b0 + np.array([-0.6, -0.2, 0])
    end_b = end_b * (1 - m) + apex * m
    B = _bez(b0, b0 + np.array([-1.3, 1.0 + 0.6 * m, 0]), end_b + np.array([1.8, 0.0, 0]), end_b, n)
    return A, B


class Stream:
    """The rain, the ripples, the mist, the two willows, the woven arch and the light where it meets, the far
    willow pairs downstream, and the arch's blossom of light at the climaxes."""

    def __init__(self):
        rng = np.random.default_rng(4)
        self.A = Willow(A_ROOT, 0.8, 5.6, 1, 170)
        self.B = Willow(B_ROOT, -0.7, 5.2, 2, 160)
        self.pairs = []
        for k in range(NPAIRS):
            z = -16.0 - 9.5 * k
            w = 4.0 + 0.2 * k
            cx = river_x(z)
            self.pairs.append((Willow((cx - w, 0, z), 0.7, 5.3, 10 + k, 90),
                               Willow((cx + w, 0, z - 1.5), -0.7, 5.0, 30 + k, 90), z, w, k, cx))
        self.bank = []
        for j in range(44):
            z = -8.0 - 105.0 * rng.random()
            side = 1 if j % 2 else -1
            x = float(river_x(z)) + side * (8.0 + 12.0 * rng.random())
            self.bank.append(Willow((x, 0, z), -0.5 * side, 4.0 + 2.0 * rng.random(), 100 + j, 36))
        nr = 2600
        self.rx = rng.uniform(-14, 14, nr)
        self.rz = rng.uniform(-40, 6, nr)
        self.ry = rng.uniform(0, 12, nr)
        self.rv = 7.0 + 2.0 * rng.random(nr)
        nm = 900
        self.mx = rng.uniform(-16, 16, nm)
        self.mz = rng.uniform(-70, 4, nm)
        self.my = rng.uniform(0.05, 1.2, nm)
        self.ms = 1.0 + 2.5 * rng.random(nm)
        nrip = 120
        self.ripx = rng.uniform(-3.0, 3.0, nrip)
        self.ripz = rng.uniform(-30, 2, nrip)
        self.ript = rng.uniform(0, 1.6, nrip)
        Rm = RX()
        # piano notes: a drop (rain bead, later a falling leaf) landing on the water with its ring
        pn = Rm.hits("piano")
        self.pn_t = pn[:, 0]
        self.pn_s = pn[:, 1]
        n = len(self.pn_t)
        self.pn_x = rng.uniform(-6.0, 6.0, n)
        self.pn_z = rng.uniform(-9.0, 3.0, n)
        # bars: water drops from the strand tips of both willows
        self.db_t = Rm.downbeats.copy()
        self.db_side = rng.integers(0, 2, len(self.db_t))
        self.db_j = rng.integers(0, 150, len(self.db_t))
        # leaves of light in the interlude: one on each piano note, falling from a crown and drifting downstream
        lf = Rm.hits("piano", T["interlude"] - 1.0, T["verse2"] + 4.0)
        self.lf_t = lf[:, 0]
        m = len(self.lf_t)
        self.lf_src = rng.integers(0, 2, m)
        self.lf_off = np.stack([rng.uniform(-2.2, 2.2, m), rng.uniform(-1.5, 0.5, m), rng.uniform(-1.2, 1.2, m)], 1)
        self.lf_c = np.stack([lin(NINE[i % 9]) * 0.4 + lin(LEAF_WARM) * 0.6 for i in range(m)]) if m else np.zeros((0, 3))
        # far thunder glow while the rain lasts: cymbals and the low booms
        th = np.concatenate([Rm.hits("cymbal", 0, T["chorus1"])[:, 0], Rm.hits("boom", 0, T["chorus1"])[:, 0]])
        self.th_t = np.sort(th)
        self.th_x = rng.uniform(-60, 60, len(self.th_t))

    def _rain(self, t):
        r = rain(t)
        if r <= 0.01:
            return []
        y = (self.ry - t * self.rv) % 12.0
        p = np.stack([self.rx, y, self.rz], 1)
        return [dict(pos=p.astype(np.float32), pos2=(p + np.array([0.02, 0.35, 0])).astype(np.float32), size=0.012,
                     color=lin(RAIN_C) * 1.2, alpha=0.45 * r, alpha2=0.0, kind="ribbon", reflect=False)]

    def _rings(self, t, xs, zs, ages, life, r0, r1, alpha, col, n=28):
        if len(xs) == 0:
            return []
        a = np.linspace(0, math.tau, n, endpoint=False)
        rr = r0 + (r1 - r0) * (ages / life) ** 0.7
        pts = np.stack([xs[:, None] + rr[:, None] * np.cos(a)[None], np.full((len(xs), n), 0.02),
                        zs[:, None] + rr[:, None] * np.sin(a)[None] * 0.9], -1).reshape(-1, 3)
        al = np.repeat(alpha * (1 - ages / life) ** 1.3, n)
        return [dict(pos=pts.astype(np.float32), size=0.035, color=col, alpha=al.astype(np.float32), kind="soft",
                     reflect=False)]

    def _ripples(self, t):
        out = []
        w = warmth(t)
        col = (lin(RAIN_C) * (1 - w) + lin(LEAF_WARM) * w) * 0.9
        r = rain(t)
        if r > 0.02:          # the steady rain on the stream
            age = (t + self.ript) % 1.6
            out += self._rings(t, self.ripx, self.ripz, age, 1.6, 0.05, 0.65, np.full(len(age), 0.28 * r), col)
        # each piano note: a drop lands somewhere on the near water
        age = t - self.pn_t
        k = (age >= 0) & (age < 1.8)
        if k.any():
            out += self._rings(t, self.pn_x[k], self.pn_z[k], age[k], 1.8, 0.04, 0.9, 0.25 + 0.45 * self.pn_s[k],
                               col * 1.2)
        # each bar: a drop falls from the strand tips of one willow
        age = t - self.db_t
        k = (age >= -0.6) & (age < 2.2)
        if k.any():
            xs, zs, ag = [], [], []
            for side, j, a in zip(self.db_side[k], self.db_j[k], age[k]):
                tree = self.A if side == 0 else self.B
                tip = tree.anc[j % len(tree.anc)] - np.array([0.0, tree.len[j % len(tree.len)], 0.0])
                if a < 0:          # the drop falling from the tip, landing on the bar
                    y = tip[1] * (1 - (a + 0.6) / 0.6) ** 0 * ((-a / 0.6) ** 2)
                    out.append(dict(pos=np.array([[tip[0], max(y, 0.02), tip[2]]], np.float32), size=0.06,
                                    color=col * 1.6, alpha=np.array([0.8], np.float32), emit=1.5, kind="spark"))
                else:
                    xs.append(tip[0]); zs.append(tip[2]); ag.append(a)
            if xs:
                out += self._rings(t, np.array(xs), np.array(zs), np.array(ag), 2.2, 0.05, 1.4,
                                   np.full(len(xs), 0.55), col * 1.3, 40)
        # big moments: wide rings from the arch across the whole water
        for t0, s0 in ((T["humbled"], 0.8), (T["embrace"], 0.9), (T["loud1"], 1.0), (T["warm2"], 1.0),
                       (T["one"], 1.0), (T["one2"], 0.8)):
            a = t - t0
            if 0 <= a < 4.0:
                out += self._rings(t, np.array([MID[0]]), np.array([MID[2]]), np.array([a]), 4.0, 0.3, 14.0,
                                   np.array([0.7 * s0]), lin(LEAF_WARM) * 1.5, 160)
        return out

    def _leaves(self, t):
        age = t - self.lf_t
        k = (age >= 0) & (age < 16.0)
        if not k.any():
            return []
        a = age[k]
        src = np.where(self.lf_src[k][:, None] == 0, (A_ROOT + np.array([0.9, 4.5, 0]))[None],
                       (B_ROOT + np.array([-0.8, 4.2, 0]))[None]) + self.lf_off[k]
        fall = np.clip(a / 2.2, 0, 1)
        y = src[:, 1] * (1 - fall ** 1.6) + 0.04 * fall
        drift = np.clip(a - 2.2, 0, None) * 0.9
        z = src[:, 2] - drift
        x = src[:, 0] * (1 - fall) + (river_x(z) + 0.6 * np.sin(a * 0.7 + np.arange(k.sum()))) * fall \
            + 0.25 * np.sin(a * 3.0) * (1 - fall)
        pos = np.stack([x, y, z], 1)
        al = np.clip(a / 0.3, 0, 1) * np.clip((16.0 - a) / 3.0, 0, 1)
        return [dict(pos=pos.astype(np.float32), size=0.11, color=(self.lf_c[k] * 1.8).astype(np.float32),
                     alpha=al.astype(np.float32), emit=1.4, kind="petal", twinkle=0.5,
                     rot=np.stack([a * 2.0, a * 1.3], 1).astype(np.float32))]

    def _rise(self, t):
        """The ending: lights in the nine colours lift from every arch and stream up toward the Earth."""
        g = _ss(BOOK["world"] - 1.0, BOOK["logo"][1], t)
        if g <= 0.0 or t > BOOK["card"][1] + 2.0:
            return []
        if not hasattr(self, "_rs"):
            rng = np.random.default_rng(9)
            n = 2400
            k = rng.integers(0, NPAIRS + 1, n)
            z = np.where(k == 0, MID[2], -16.0 - 9.5 * (k - 1) - 0.7)
            x = np.array([float(river_x(zz)) for zz in z]) + rng.normal(0, 1.2, n)
            self._rs = dict(p0=np.stack([x, 5.4 + rng.normal(0, 0.4, n), z], 1), d=rng.random(n) * 3.0,
                            c=np.stack([lin(NINE[i % 9]) for i in range(n)]), ph=rng.random(n) * 6.28)
            c = CAMERA.state(BOOK["world"])
            r_, u_, f_ = c.basis()
            half = 300.0 * math.tan(math.radians(c.fov) / 2.0)
            self._earth = np.asarray(c.pos, np.float64) + f_ * 300.0 + u_ * (2.0 * 0.62 - 1.0) * half
        S = self._rs
        u = np.clip((t - BOOK["world"] - S["d"]) / 4.0, 0.0, 1.0)
        e = u * u * (3 - 2 * u)
        # fly from the arch up and toward the Earth, fading as they near it
        tgt = self._earth[None] * 0.25 + S["p0"] * 0.75 + np.array([0.0, 60.0, 0.0])
        p = S["p0"] * (1 - e[:, None]) + tgt * e[:, None]
        p[:, 0] += 1.5 * np.sin(e * 6.0 + S["ph"]) * e
        al = np.clip(u / 0.1, 0, 1) * (1.0 - e) * 0.9 * (u > 0)
        return [dict(pos=p.astype(np.float32), size=0.25, color=(S["c"] * 1.8).astype(np.float32),
                     alpha=al.astype(np.float32), emit=1.5, kind="spark", twinkle=0.6, reflect=True)]

    def _thunder(self, t):
        if warmth(t) > 0.6:
            return []
        age = t - self.th_t
        k = (age >= 0) & (age < 1.0)
        if not k.any():
            return []
        pts = np.stack([self.th_x[k], np.full(k.sum(), 30.0), np.full(k.sum(), -160.0)], 1)
        return [dict(pos=pts.astype(np.float32), size=90.0, color=lin("#aab8ff") * 0.5,
                     alpha=(0.35 * np.exp(-age[k] / 0.15) * (1 - warmth(t))).astype(np.float32), kind="soft",
                     reflect=True)]

    def _mist(self, t):
        x = self.mx + 0.3 * t
        col = lin("#8a86b0") * (1 - dawn(t)) + lin("#f0b8b0") * dawn(t)
        return [dict(pos=np.stack([x, self.my, self.mz], 1).astype(np.float32), size=self.ms.astype(np.float32),
                     color=col * 0.35, alpha=0.06 + 0.04 * dawn(t), kind="soft", reflect=False)]

    def _arch(self, t):
        out = []
        b, m = bow(t), meet(t)
        if b <= 0.01:
            return out
        A, B = arch_curve(t)
        w = warmth(t)
        col = lin(LEAF) * (1 - w) + lin(LEAF_WARM) * w
        out.append(dict(pos=A[:-1].astype(np.float32), pos2=A[1:].astype(np.float32), size=0.07, color=col * 0.6,
                        alpha=0.8, kind="ribbon"))
        if m > 0.01:
            out.append(dict(pos=B[:-1].astype(np.float32), pos2=B[1:].astype(np.float32), size=0.06, color=col * 0.6,
                            alpha=0.8, kind="ribbon"))
        # leaves along the bowing branches
        for C, s0 in ((A, 0.0), (B, 0.5) if m > 0.01 else (A, 0.0)):
            u = np.linspace(0, 1, 9)[None, :]
            hang = C[::3][:, None, :] + np.stack([np.zeros_like(u), -0.9 * u, 0.05 * u], -1)
            hang[..., 0] += 0.08 * np.sin(t * 0.8 + np.arange(len(C[::3]))[:, None])
            pts = hang.reshape(-1, 3)
            out.append(dict(pos=pts.astype(np.float32), size=0.06, color=col * 1.1, alpha=0.7, kind="petal",
                            rot=np.stack([np.sin(np.arange(len(pts))), np.cos(np.arange(len(pts)))], 1).astype(np.float32),
                            twinkle=0.4))
        # warmth flowing along it
        sing = getattr(self, "_sing", 0.0)
        glow = (0.3 + 0.7 * w) * (0.6 + 0.8 * flare(t) + 0.5 * sing + 0.2 * (RX().beat(t) if t < MUSIC_END else 0.0)) \
            + 1.2 * wave(t, 0.0) + 0.5 * unity(t)
        pts = np.concatenate([A, B]) if m > 0.01 else A
        out.append(dict(pos=pts.astype(np.float32), size=0.22, color=lin(LEAF_WARM) * 1.2,
                        alpha=(0.25 * glow) * np.ones(len(pts), np.float32), kind="soft"))
        # where the two branches meet and weave: one warm light, the embrace
        if m > 0.3:
            c = (A[-1] + B[-1])[None] * 0.5
            k = _ss(T["embrace"] - 0.5, T["embrace"] + 1.0, t) * (0.8 + 0.6 * flare(t))
            out.append(dict(pos=c.astype(np.float32), size=0.32, color=lin("#fff0d0") * 2.0,
                            alpha=np.array([k], np.float32), emit=2.0, kind="spark", twinkle=0.3))
            out.append(dict(pos=c.astype(np.float32), size=2.6, color=lin(LEAF_WARM) * 0.7,
                            alpha=np.array([0.35 * k], np.float32), kind="soft"))
        return out

    def _knot(self, t):
        """The hidden ache inside the second willow: cold blue, seen when the first light passes through it,
        warmed to rose when the arch is woven."""
        seen = _ss(T["pain"] - 2.0, T["pain"] + 1.0, t)
        heal = _ss(T["wounded"] - 1.0, T["gift"], t)
        if seen <= 0.0:
            return []
        p = (B_ROOT + np.array([-0.2, 2.2, 0.1]))[None]
        col = lin(KNOT) * (1 - heal) + lin("#f582af") * heal
        return [dict(pos=p.astype(np.float32), size=0.35 + 0.3 * heal, color=col * 2.0,
                     alpha=np.array([0.8 * seen], np.float32), emit=1.6, kind="spark"),
                dict(pos=p.astype(np.float32), size=2.0 + 2.0 * heal, color=col * 0.6,
                     alpha=np.array([0.3 * seen], np.float32), kind="soft")]

    def _blossom(self, t):
        """The climaxes: the woven arch bursts into leaves of light in the nine colours that float upward."""
        f = flare(t)
        if f < 0.02 or meet(t) < 0.9:
            return []
        A, B = arch_curve(t)
        path = np.concatenate([A, B[::-1]])
        rng = np.random.default_rng(5)
        n = 1400
        i = rng.integers(0, len(path), n)
        rise = rng.random(n)
        up = (1.0 - f) * 4.0 + 0.6
        pts = path[i] + np.stack([rng.normal(0, 0.5, n) * (0.4 + rise), rise * up * 2.2 + rng.normal(0, 0.2, n),
                                  rng.normal(0, 0.4, n)], 1)
        cols = np.stack([lin(NINE[k % 9]) for k in range(n)])
        return [dict(pos=pts.astype(np.float32), size=0.10, color=(cols * 1.7).astype(np.float32),
                     alpha=(0.85 * f * (1 - 0.5 * rise)).astype(np.float32), emit=1.5, kind="petal", twinkle=0.8,
                     rot=np.stack([np.sin(np.arange(n)), np.cos(np.arange(n))], 1).astype(np.float32))]

    def _downstream(self, t):
        out = []
        w = warmth(t)
        un = unity(t)
        col = lin(LEAF) * (1 - w) + lin(LEAF_WARM) * w
        for a, b, z, wd, k, cx in self.pairs:
            jn = joined(k, t)
            wv = wave(t, (k + 1) / (NPAIRS + 1.0))
            sw = 0.35 + 0.4 * RX().env("strings_high", t)
            gb = 1.0 - 0.8 * gather(t)
            out.extend(a.sample(t, col, 0.4 + 0.9 * jn + 1.5 * wv, sway=sw, bright=(1.1 + wv) * gb, fog=0.3))
            out.extend(b.sample(t, col, 0.4 + 0.9 * jn + 1.5 * wv, sway=sw, bright=(1.1 + wv) * gb, fog=0.3))
            joined_ = jn
            if joined_ > 0.02:
                p0 = np.array([cx - wd + 1.2, 4.6, z])
                p1 = np.array([cx + wd - 1.2, 4.4, z - 1.5])
                apex = np.array([cx, 5.4 + 0.4 * joined_, z - 0.7])
                C = _bez(p0, p0 + np.array([1.2, 1.2, 0]), apex + np.array([-1.6, 0.0, 0]), apex, 30)
                D = _bez(p1, p1 + np.array([-1.2, 1.2, 0]), apex + np.array([1.6, 0.0, 0]), apex, 30)
                AC = np.concatenate([C, D[::-1]])
                AC = AC[: max(2, int(len(AC) * joined_))]
                out.append(dict(pos=AC[:-1].astype(np.float32), pos2=AC[1:].astype(np.float32), size=0.07,
                                color=lin(LEAF_WARM) * (1.2 + 2.0 * wv), alpha=0.8 * joined_, kind="ribbon"))
                cols = np.stack([lin(NINE[(i + k) % 9]) for i in range(len(AC))])
                cols = cols * (1 - un) + lin("#ffd890")[None] * un      # unity: all their lights run to one gold
                out.append(dict(pos=AC.astype(np.float32), size=0.35, color=(cols * (0.9 + 0.8 * flare(t))).astype(np.float32),
                                alpha=np.full(len(AC), (0.25 + 0.6 * wv) * joined_, np.float32), kind="soft"))
                fresh = math.exp(-max(t - JOIN[k], 0.0) / 0.8) * (t >= JOIN[k])
                if fresh > 0.02:
                    out.append(dict(pos=apex[None].astype(np.float32), size=1.8, color=lin("#fff0d0") * 1.5,
                                    alpha=np.array([0.6 * fresh], np.float32), kind="soft"))
        # the path of light on the water to the horizon
        k = _ss(T["kingdom"] - 1.0, T["kingdom"] + 3.0, t)
        if k > 0:
            n = 400
            z = -2.0 - (np.arange(n) / n) ** 1.4 * 90.0
            x = river_x(z)
            out.append(dict(pos=np.stack([x, np.full(n, 0.03), z], 1).astype(np.float32), size=0.12 + 0.004 * -z,
                            color=lin("#ffd6a0") * (1.3 + 1.2 * un),
                            alpha=((0.5 + 0.4 * un + 0.25 * RX().beat(t)) * k * (1 - np.arange(n) / n * 0.6)
                                   + 0.8 * np.array([wave(t, u) for u in np.arange(n) / n])).astype(np.float32),
                            kind="soft", reflect=False))
        return out

    def sample(self, t):
        out = self._sample_all(t)
        fade = 1.0 - 0.9 * _ss(BOOK["world"] + 1.0, BOOK["logo"][1], t)
        if fade < 0.999:
            for b in out:
                b["alpha"] = np.asarray(b.get("alpha", 1.0), np.float32) * fade
                if "alpha2" in b:
                    b["alpha2"] = np.asarray(b["alpha2"], np.float32) * fade
        out.extend(self._rise(t))
        return out

    def _sample_all(self, t):
        w = warmth(t)
        col_a = lin(LEAF) * (1 - w) + lin(LEAF_WARM) * w
        col_b = lin("#a9b9d0") * (1 - w) + lin("#f5c0c8") * w
        out = []
        Rm = RX()
        mus = t < MUSIC_END
        sway = 0.3 + (0.45 * Rm.env("strings_high", t) + 0.2 * Rm.beat(t) if mus else 0.1)
        gust = (0.6 * Rm.hit("cymbal", t) + 0.3 * Rm.hit("drums", t)) * rain(t) if mus else 0.0
        lv = Rm.env("loud_slow", t) if mus else 0.5
        sing = Rm.vocal(t) if mus else 0.0
        bright = (0.85 + 0.35 * lv * w + 0.25 * wave(t, 0.0)) * (1.0 - 0.75 * gather(t))
        self._sing = sing
        out.extend(self.A.sample(t, col_a, 0.3 + 0.7 * w + flare(t) + 0.3 * sing * w, sway, gust, bright))
        out.extend(self.B.sample(t, col_b, 0.2 + 0.8 * w + flare(t) + 0.3 * sing * w, sway, gust, bright))
        out.extend(self._arch(t))
        out.extend(self._knot(t))
        out.extend(self._blossom(t))
        out.extend(self._downstream(t))
        out.extend(self._rain(t))
        out.extend(self._ripples(t))
        out.extend(self._mist(t))
        out.extend(self._leaves(t))
        bcol = col_a * 0.8
        for bw in self.bank:
            out.extend(bw.sample(t, bcol, 0.25 + 0.5 * w + 0.6 * unity(t), sway * 0.8, 0.0,
                                 0.6 * (1.0 - 0.8 * gather(t)), fog=0.5))
        out.extend(self._thunder(t))
        return out


WILLOWS = Stream()


def _setup(scene):
    BK.add_to(scene)
    scene.add("stream", WILLOWS)


# The camera never stops. Each move starts and lands on a downbeat or a section change; during the two words it
# frames the willows low, under the words, then moves in.
def _dbn(x):
    """The downbeat nearest to x."""
    d = _RX.downbeats
    return float(d[np.argmin(np.abs(d - x))]) if len(d) else x


_S = [0.0, 11.0, T["sorry"] - 1.2, _dbn(36.5), _dbn(50.8), _dbn(56.9), _dbn(66.2), T["chorus1"], _dbn(86.5),
      T["interlude"], T["verse2"], T["chorus2"], T["final"], _dbn(204.0), TOTAL + 1.0]
SHOTS = [
    # intro: a slow push upstream low over the water, toward the two willows apart
    (_S[0], _S[1], (0.0, 0.9, 19.0), (0.3, 0.9, 15.5), (0.0, 3.0, -4.0)),
    (_S[1], _S[2], (0.3, 0.9, 15.5), (0.6, 1.1, 12.5), (0.0, 3.2, -4.0)),
    # "I'm sorry": wide and a little higher, the willows under the words; the left willow begins to bow
    (_S[2], _S[3], (0.4, 2.4, 21.0), (-0.6, 2.2, 19.5), (0.0, 6.8, -4.0)),
    # the bow: drift left and in with the branch as it sweeps down to the far bank
    (_S[3], _S[4], (-0.6, 2.2, 19.5), (-2.2, 1.2, 10.5), (0.3, 2.6, -3.6)),
    (_S[4], _S[5], (-2.2, 1.2, 10.5), (-1.0, 1.4, 12.0), (0.5, 3.0, -3.6)),
    # the meeting and "It's okay": wide again, the arch rising under the words
    (_S[5], _S[6], (-1.0, 2.4, 21.0), (0.8, 2.6, 20.0), (0.0, 7.0, -3.6)),
    # the ache healing: rise toward the arch
    (_S[6], _S[7], (0.8, 2.6, 20.0), (0.4, 2.4, 13.0), (0.0, 4.2, -3.6)),
    # chorus 1: push in toward the arch for the first climax ...
    (_S[7], _S[8], (0.4, 2.4, 13.0), (0.0, 2.6, 10.0), (0.0, 4.8, -3.6)),
    # ... then a slow glide, the path of light running away under the arch
    (_S[8], _S[9], (0.0, 2.6, 10.0), (0.4, 3.2, 8.0), (0.0, 2.6, -40.0)),
    # interlude: up over the arch and downstream with the current and the falling leaves
    (_S[9], _S[10], (0.4, 3.2, 8.0), (float(river_x(-8.0)), 8.5, -6.0), (float(river_x(-40.0)), 2.0, -40.0)),
    # verse 2: high along the stream past pair after pair as they join
    (_S[10], _S[11], (float(river_x(-8.0)), 8.5, -6.0), (float(river_x(-34.0)), 8.0, -34.0),
     (float(river_x(-80.0)), 2.0, -80.0)),
    # chorus 2: crane up and back over the valley as the light grows; the wave runs out ahead
    (_S[11], _S[12], (float(river_x(-34.0)), 8.0, -34.0), (-3.0, 13.0, 4.0), (2.0, 1.0, -50.0)),
    # final: the long rise over the river of arches
    (_S[12], _S[13], (-3.0, 13.0, 4.0), (-2.0, 19.0, 16.0), (3.0, 0.0, -50.0)),
    (_S[13], _S[14], (-2.0, 19.0, 16.0), (-1.0, 25.0, 24.0), (3.0, 0.0, -55.0)),
]
CAMERA = Rig([dolly(p0, p1, a, b, look=lk, fov=42.0, focus="target", aperture=0.0, ease="smooth")
              for (a, b, p0, p1, lk) in SHOTS], blend=2.6, handheld=0.015)

BK = Bookends(CAMERA, title="I’m Sorry, Please Forgive Me")
BK.title_card(*BOOK["title"], beats=_RX.beats)
BK.corner(windows=BOOK["corner"])
BK.ending(t_world=BOOK["world"], t_burst=BOOK["burst"], t_logo=BOOK["logo"], t_card=BOOK["card"], card="pastel")

_LOOK = dict(base="night", stars=0.0, milky=0.0, mist=0.25, hills=0.6, hill_height=0.6, dust=0.0, bokeh=0.0,
             mirror=0.8, mirror_min=0.5, ripple=0.35, water="#05070f")
P3D = dict(
    camera=CAMERA,
    world=BK.world(dict(
        looks=dict(
            rain=dict(_LOOK, sky_top="#05081c", sky_mid="#121a3a", sky_hor="#2b3a5c", clouds=0.85, sun_int=0.0,
                      haze=0.6, haze_color="#2b3a5c", hill_color="#0b1024", ripple=0.7),
            rainbreak=dict(_LOOK, sky_top="#070b22", sky_mid="#1a2248", sky_hor="#4a5480", clouds=0.7, sun_int=0.05,
                           sun_color="#c8b8d8", sun_el=-6.0, sun_az=180.0, haze=0.55, haze_color="#3a4670",
                           hill_color="#0e1430", ripple=0.55),
            predawn=dict(_LOOK, sky_top="#141a33", sky_mid="#3a4170", sky_hor="#8a86b0", clouds=0.5, sun_int=0.15,
                         sun_color="#e9a3a0", sun_el=-4.0, sun_az=180.0, haze=0.5, haze_color="#6a6a98",
                         hill_color="#141a33", ripple=0.25),
            rose=dict(_LOOK, sky_top="#2b2a5c", sky_mid="#7a6a9a", sky_hor="#e9a3a0", clouds=0.3, sun_int=0.35,
                      sun_color="#ffc08a", sun_el=-2.0, sun_az=180.0, haze=0.45, haze_color="#c99aa8",
                      hill_color="#2b2a4a", ripple=0.12, stars=0.0),
        ),
        look=[(0.0, "rain"), (T["eyes"] - 0.5, "rainbreak", 4.0), (T["chorus1"] - 2.0, "predawn", 8.0), (T["chorus2"] - 4.0, "rose", 10.0)],
        arch=None,
        react=dict(beat=0.03, level=0.12),
    )),
    setup=_setup,
    keep=(),
)


def params(song, t):
    f = min(int(round(t * FPS)), NFRAMES - 1)
    env, envs = float(song.env[f]), float(song.env_slow[f])
    if t > MUSIC_END - 0.5:
        k = min((t - (MUSIC_END - 0.5)) / 1.0, 1.0)
        breath = 0.42 + 0.08 * np.sin(t * 0.55)
        env = env * (1 - k) + breath * k
        envs = envs * (1 - k) + breath * k
    return dict(
        t=t, env=env, env_slow=envs, hi=0.0, pulse=0.0,
        sky_top=SKY_TOP(t), sky_mid=SKY_MID(t), sky_hor=SKY_HOR(t), glow=GLOW(t),
        sun_int=SUN_INT(t), sun_y=SUN_Y(t), sun_size=SUN_SIZE(t),
        stars=STARS(t), milky=MILKY(t), clouds=CLOUDS(t), aurora=AURORA(t), rain=RAIN(t),
        motes=MOTES(t), lanterns=LANTERNS(t), petals=PETALS(t),
        trail=TRAIL(t), exposure=EXPOSURE(t), fade=FADE(t), rays=RAYS(t), part=PART(t), zoom=ZOOM(t),
        lantern=(0.5, HORIZON), prog=min(t / TOTAL, 1.0), rings=[], waves=[],
        star=star_state(t), link=link_state(t),
    )


def star_state(t):
    return [(0.0, -1.0)] * 9


def link_state(t):
    return [0.0] * 8


# Section cues for the show: (name, start, loop end or None), the format engine/live.py reads; also exported to
# cues.py and cues.csv by tools/style_tests/s04_willow_cues.py
CUES = [
    ("Title card, night rain, two willows apart", 0.0, None),
    ("Verse 1: I'm sorry (Apology), the willow bows", T["sorry"], None),
    ("The bow lands on the far bank", T["humbled"], None),
    ("Eyes opened: the clouds part", T["eyes"], None),
    ("Verse 1b: the arch forms (Inclusiveness)", T["embrace"], None),
    ("The ache heals", T["wounded"], None),
    ("Chorus 1: rain stops", T["chorus1"], None),
    ("Chorus 1 climax: a warm heart", T["loud1"], None),
    ("Heaven: the path of light", T["kingdom"], None),
    ("Interlude: leaves downstream", T["interlude"], None),
    ("Verse 2: the pairs downstream join", T["verse2"], None),
    ("Chorus 2: rose first light", T["chorus2"], None),
    ("Chorus 2 climax: a warm heart", T["warm2"], None),
    ("Proclaim: the wave of light", T["proclaim"], None),
    ("Final: rise over the valley", T["final"], None),
    ("Unity", T["unity"], None),
    ("One in your love", T["one"], None),
    ("Last chord", T["last"], None),
    ("Calm hold", MUSIC_END, None),
]
