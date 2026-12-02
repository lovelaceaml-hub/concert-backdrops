"""Song 04, I'm Sorry, Please Forgive Me: concept scene for the design "The Bowing Willow" (2026-12-02).

A fresh design for the concert bible (project-docs/concert-bible/songs/s04.md). Only used to draw the three
concept stills; the film itself is built after Anthony approves the design.

Before dawn, in the last of the rain, two willows stand on opposite banks of a narrow stream. One bows first: a
long branch sweeps low over the water to the other bank. The other lifts a branch to meet it, the two weave into
a living arch over the water, a bridge where there was a gap. Downstream, more pairs of willows bow and join, until the valley is a river
of arches in the first rose light.

    SONG=s04_design FEATURES=... python render.py --stills 20,163,205
"""
import math
import os

import numpy as np

from track import Track
from p3d import brand as BR
from p3d.camera import Rig, dolly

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

T = dict(sorry=28.66, pain=37.48, hands=42.12, eyes=48.4, embrace=59.02, wounded=63.6, hands2=66.74,
         gift=74.5, chorus1=75.38, warm1=86.08, kingdom=92.54, change=100.34, interlude=101.54, verse2=127.68,
         compassion=146.36, chorus2=153.7, warm2=162.96, proclaim=175.58, final=179.98, unity=189.12,
         one=202.14, one2=206.82, last=213.86)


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
    return _ss(T["sorry"] - 1.0, T["hands"] + 2.5, t)


def meet(t):
    """The second willow's branch rising to meet it (0..1), woven into one arch by 1."""
    return _ss(T["embrace"] - 4.0, T["embrace"] + 0.5, t)


def warmth(t):
    return 0.2 * _ss(T["sorry"], T["eyes"], t) + 0.8 * _ss(T["wounded"], T["chorus1"] + 6.0, t)


def rain(t):
    return 1.0 - _ss(T["hands2"], T["chorus1"] + 2.0, t)


def dawn(t):
    return _ss(T["chorus1"], T["chorus2"] + 8.0, t)


def flare(t):
    return max(_bump(t, T["warm1"] - 1.4, 0.6, 3.0), _bump(t, T["warm2"] - 0.4, 0.5, 3.5),
               _bump(t, T["one"], 0.4, 3.0))


def spread(t):
    """How many pairs downstream have joined (0..1)."""
    return _ss(T["verse2"], T["chorus2"], t)


class Song:
    def __init__(self):
        n = NFRAMES
        self.env = np.full(n, 0.5)
        self.env_slow = np.full(n, 0.5)
        self.hi = np.full(n, 0.3)
        self.pulse = np.zeros(n)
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
        for k in range(7):
            z = -16.0 - 11.0 * k
            w = 4.0 + 0.3 * k
            cx = river_x(z)
            self.pairs.append((Willow((cx - w, 0, z), 0.7, 5.3, 10 + k, 90),
                               Willow((cx + w, 0, z - 1.5), -0.7, 5.0, 30 + k, 90), z, w, k, cx))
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

    def _rain(self, t):
        r = rain(t)
        if r <= 0.01:
            return []
        y = (self.ry - t * self.rv) % 12.0
        p = np.stack([self.rx, y, self.rz], 1)
        return [dict(pos=p.astype(np.float32), pos2=(p + np.array([0.02, 0.35, 0])).astype(np.float32), size=0.012,
                     color=lin(RAIN_C) * 1.2, alpha=0.45 * r, alpha2=0.0, kind="ribbon", reflect=False)]

    def _ripples(self, t):
        out = []
        age = (t + self.ript) % 1.6
        r = max(rain(t), 0.25)
        pts, al = [], []
        a = np.linspace(0, math.tau, 28, endpoint=False)
        for x, z, g in zip(self.ripx, self.ripz, age):
            rr = 0.05 + 0.6 * g
            pts.append(np.stack([x + rr * np.cos(a), np.full(28, 0.02), z + rr * np.sin(a) * 0.9], 1))
            al.append(np.full(28, 0.32 * (1 - g / 1.6) * r))
        col = lin(RAIN_C) * (1 - warmth(t)) + lin(LEAF_WARM) * warmth(t)
        out.append(dict(pos=np.concatenate(pts).astype(np.float32), size=0.03, color=col * 0.9,
                        alpha=np.concatenate(al).astype(np.float32), kind="soft", reflect=False))
        return out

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
        glow = (0.3 + 0.7 * w) * (0.6 + 0.8 * flare(t))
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
        sp = spread(t)
        w = warmth(t)
        col = lin(LEAF) * (1 - w) + lin(LEAF_WARM) * w
        for a, b, z, wd, k, cx in self.pairs:
            joined = _ss(k / 7.0, (k + 1) / 7.0, sp)
            out.extend(a.sample(t, col, 0.4 + 0.9 * joined, bright=1.1, fog=0.3))
            out.extend(b.sample(t, col, 0.4 + 0.9 * joined, bright=1.1, fog=0.3))
            if joined > 0.02:
                p0 = np.array([cx - wd + 1.2, 4.6, z])
                p1 = np.array([cx + wd - 1.2, 4.4, z - 1.5])
                apex = np.array([cx, 5.4 + 0.4 * joined, z - 0.7])
                C = _bez(p0, p0 + np.array([1.2, 1.2, 0]), apex + np.array([-1.6, 0.0, 0]), apex, 30)
                D = _bez(p1, p1 + np.array([-1.2, 1.2, 0]), apex + np.array([1.6, 0.0, 0]), apex, 30)
                AC = np.concatenate([C, D[::-1]])
                AC = AC[: max(2, int(len(AC) * joined))]
                out.append(dict(pos=AC[:-1].astype(np.float32), pos2=AC[1:].astype(np.float32), size=0.07,
                                color=lin(LEAF_WARM) * 1.2, alpha=0.8 * joined, kind="ribbon"))
                cols = np.stack([lin(NINE[(i + k) % 9]) for i in range(len(AC))])
                out.append(dict(pos=AC.astype(np.float32), size=0.35, color=(cols * 0.9).astype(np.float32),
                                alpha=np.full(len(AC), 0.25 * joined, np.float32), kind="soft"))
        # the path of light on the water to the horizon
        k = _ss(T["kingdom"] - 1.0, T["kingdom"] + 3.0, t)
        if k > 0:
            n = 400
            z = -2.0 - (np.arange(n) / n) ** 1.4 * 90.0
            x = river_x(z)
            out.append(dict(pos=np.stack([x, np.full(n, 0.03), z], 1).astype(np.float32), size=0.12 + 0.004 * -z,
                            color=lin("#ffd6a0") * 1.3, alpha=(0.5 * k * (1 - np.arange(n) / n * 0.6)).astype(np.float32),
                            kind="soft", reflect=False))
        return out

    def sample(self, t):
        w = warmth(t)
        col_a = lin(LEAF) * (1 - w) + lin(LEAF_WARM) * w
        col_b = lin("#a9b9d0") * (1 - w) + lin("#f5c0c8") * w
        out = []
        out.extend(self.A.sample(t, col_a, 0.3 + 0.7 * w + flare(t)))
        out.extend(self.B.sample(t, col_b, 0.2 + 0.8 * w + flare(t)))
        out.extend(self._arch(t))
        out.extend(self._knot(t))
        out.extend(self._blossom(t))
        out.extend(self._downstream(t))
        out.extend(self._rain(t))
        out.extend(self._ripples(t))
        out.extend(self._mist(t))
        return out


WILLOWS = Stream()


def _setup(scene):
    scene.add("stream", WILLOWS)


SHOTS = [
    (0.0, 60.0, (0.0, 1.0, 9.5), (0.0, 1.1, 8.5), (0.0, 2.6, -4.0)),
    (60.0, 140.0, (0.0, 1.1, 8.5), (0.0, 1.3, 7.5), (0.0, 3.0, -4.0)),
    (140.0, 180.0, (0.6, 2.0, 11.0), (-0.6, 2.6, 12.0), (0.0, 3.6, -12.0)),
    (180.0, TOTAL, (-3.0, 16.0, 20.0), (-1.0, 21.0, 25.0), (3.0, 0.0, -48.0)),
]
CAMERA = Rig([dolly(p0, p1, a, b, look=lk, fov=42.0, focus="target", aperture=0.0, ease="smooth")
              for (a, b, p0, p1, lk) in SHOTS], blend=4.0, handheld=0.0)

_LOOK = dict(base="night", stars=0.0, milky=0.0, mist=0.25, hills=0.6, hill_height=0.6, dust=0.0, bokeh=0.0,
             mirror=0.8, mirror_min=0.5, ripple=0.35, water="#05070f")
P3D = dict(
    camera=CAMERA,
    world=dict(
        looks=dict(
            rain=dict(_LOOK, sky_top="#05081c", sky_mid="#121a3a", sky_hor="#2b3a5c", clouds=0.85, sun_int=0.0,
                      haze=0.6, haze_color="#2b3a5c", hill_color="#0b1024", ripple=0.7),
            predawn=dict(_LOOK, sky_top="#141a33", sky_mid="#3a4170", sky_hor="#8a86b0", clouds=0.5, sun_int=0.15,
                         sun_color="#e9a3a0", sun_el=-4.0, sun_az=180.0, haze=0.5, haze_color="#6a6a98",
                         hill_color="#141a33", ripple=0.25),
            rose=dict(_LOOK, sky_top="#2b2a5c", sky_mid="#7a6a9a", sky_hor="#e9a3a0", clouds=0.3, sun_int=0.35,
                      sun_color="#ffc08a", sun_el=-2.0, sun_az=180.0, haze=0.45, haze_color="#c99aa8",
                      hill_color="#2b2a4a", ripple=0.12, stars=0.0),
        ),
        look=[(0.0, "rain"), (T["chorus1"] - 2.0, "predawn", 8.0), (T["chorus2"] - 4.0, "rose", 10.0)],
        arch=None,
        react=dict(beat=0.0, level=0.0),
    ),
    setup=_setup,
    keep=(),
)


def params(song, t):
    return dict(
        t=t, env=0.5, env_slow=0.5, hi=0.3, pulse=0.0,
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
