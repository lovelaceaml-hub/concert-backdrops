"""Song 04, I'm Sorry, Please Forgive Me: "The Bridge of Kind Words", the full film (campaign design, concert bible
section 0, approved 2026-12-02; design page project-docs/concert-bible/songs/s04.md).

Before dawn, in rain, a town lies on two banks of a river, joined by an old dark footbridge. From one bank a kind
word crosses toward the other as a glowing speech bubble (Apology) and the bridge's lanterns light from that side;
the answer comes back from the other bank (Inclusiveness) and the lanterns light from the other end until they
meet in the middle; carnations bloom along the railing and the rain turns to warm cream light. Petals drift on
the river, kind words pass between the banks in many languages, and bridge after bridge down the river lights as
the peace spreads to the whole world (Respect, Concession), until the world is held in the emblem's heart.

Music (the catalog recording s04, 219.435 s, never committed; numbers only in engine/songs/s04_rich_data/, read
through engine/music_react_s04.py): the beat breathes the lit lanterns and windows, each bar sends a puff of
petals from the lit bridges, the strings carry the drift of petals and leaves, loudness grows the light and the
dawn, the sections change the scale (the bridge, the river, the land), and the big moments are the four kind words
and the two "warm heart" climaxes.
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
T = dict(sorry=_c("sorry", 0, 28.66), embrace=_c("embrace", 0, 59.02), chorus1=75.38, loud1=84.6, interlude=101.54,
         verse2=127.68, respect=141.38, chorus2=153.7, warm2=_c("warm", 1, 162.96), final=179.98, concession=184.7,
         one=_c("one", 0, 202.14), one2=_c("one", 1, 206.82), last=213.86)
_R = None


def RX():
    """The music at the output frame rate (built once)."""
    global _R
    if _R is None or _R.fps != FPS:
        _R = React(FPS, int(round(TOTAL * FPS)) + 2, MUSIC_END)
    return _R


def _dbn(x):
    d = _RX.downbeats
    return float(d[np.argmin(np.abs(d - x))]) if len(d) else x
# each word: (label, when it is given, how long it is read)
WORDS = dict(Apology=(T["sorry"] - 0.4, 6.4), Inclusiveness=(T["embrace"] - 0.4, 6.0),
             Respect=(T["respect"] - 0.2, 6.0), Concession=(T["concession"] - 0.2, 5.8))


def _ss(a, b, x):
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def _bump(t, t0, rise, fall):
    if t < t0:
        return 0.0
    if t < t0 + rise:
        return _ss(t0, t0 + rise, t)
    return math.exp(-(t - t0 - rise) / fall)


def given(label, t, after=0.0, dur=6.0):
    """How far the peace that word brings has spread (0 before it is given .. 1)."""
    t0 = WORDS[label][0] + after
    return _ss(t0, t0 + dur, t)


def apology(t):
    return given("Apology", t, 1.5, 9.0)


def inclusive(t):
    return given("Inclusiveness", t, 1.0, 8.0)


def respect(t):
    return given("Respect", t, 1.0, 7.0)


def concession(t):
    return given("Concession", t, 1.0, 12.0)


def rain(t):
    return (1.0 - 0.55 * apology(t)) * (1.0 - _ss(T["loud1"] - 6.0, T["loud1"], t))


def dawn(t):
    return 0.25 * apology(t) + 0.35 * _ss(T["loud1"] - 2, T["chorus2"], t) + 0.4 * _ss(T["chorus2"], T["final"], t)


def flare(t):
    """The big moments: each peaks exactly on its measured time."""
    return max(_bump(t, T["loud1"] - 0.5, 0.5, 3.2), _bump(t, T["warm2"] - 0.5, 0.5, 3.8),
               _bump(t, T["one"] - 0.4, 0.4, 3.0), 0.8 * _bump(t, T["one2"] - 0.4, 0.4, 3.0))


def music(t):
    """(beat, bar, loudness, strings) now, quiet in the calm hold."""
    if t >= MUSIC_END:
        return 0.0, 0.0, 0.45, 0.3
    R = RX()
    return R.beat(t), R.downbeat(t), R.env("loud_slow", t), 0.5 * R.env("strings_mid", t) + 0.5 * R.env("strings_high", t)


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

# ------------------------------------------------------------------------------------ the neighbourhood
from p3d.words import Word

CREAM, CREAM2 = lin("#fff1dc"), lin("#ffe2c0")
CORAL, ROSE, GOLD, LEAF, LAVENDER = lin("#ff8f7a"), lin("#f48fb1"), lin("#ffcf6a"), lin("#7cc06a"), lin("#a9b8f0")
COLD_WIN, RAIN_C = lin("#6f86c8"), lin("#aebbd4")
CJK = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"

RIVER_HALF = 4.2                          # the river runs away from us down the middle (x = 0)
BRIDGE_Z = -9.0                           # the old footbridge between the two halves of the town
A_HOME = np.array([-6.2, 0.0, -10.5])     # the home on the near left bank the apology comes from
B_HOME = np.array([6.4, 0.0, -11.0])      # the home across the river, where it is received
BRIDGES_Z = [-30.0, -52.0, -76.0, -104.0, -138.0, -178.0, -225.0]  # further bridges, lit as the peace spreads


def _box_edges(c, w, h, d, roof):
    """Line segments of a small house: walls and a gable roof."""
    x0, x1, z0, z1 = c[0] - w / 2, c[0] + w / 2, c[2] - d / 2, c[2] + d / 2
    y0, y1, yr = 0.0, h, h + roof
    P = [((x0, y0, z1), (x1, y0, z1)), ((x0, y1, z1), (x1, y1, z1)), ((x0, y0, z1), (x0, y1, z1)),
         ((x1, y0, z1), (x1, y1, z1)), ((x0, y1, z1), (c[0], yr, z1)), ((x1, y1, z1), (c[0], yr, z1)),
         ((x0, y1, z0), (c[0], yr, z0)), ((x1, y1, z0), (c[0], yr, z0)), ((c[0], yr, z0), (c[0], yr, z1)),
         ((x0, y0, z0), (x0, y1, z0)), ((x1, y0, z0), (x1, y1, z0)), ((x0, y1, z0), (x0, y1, z1)),
         ((x1, y1, z0), (x1, y1, z1))]
    a = np.array([p[0] for p in P]); b = np.array([p[1] for p in P])
    return a, b


def carnation(c, bloom, rng_seed=0, scale=1.0):
    """Points of a carnation in a window box: ruffled petals (coral and rose), a stem and two leaves."""
    rng = np.random.default_rng(rng_seed)
    n = 260
    r = np.sqrt(rng.random(n)) * 0.16 * scale * bloom
    a = rng.random(n) * math.tau
    ruff = 0.03 * scale * np.sin(a * 9.0 + r * 40.0)
    head = c + np.array([0.0, 0.30 * scale, 0.0])
    p = np.stack([head[0] + r * np.cos(a), head[1] + 0.05 * scale + ruff * bloom - 0.6 * r ** 2 / max(scale, 1e-3),
                  head[2] + r * np.sin(a) * 0.7], 1)
    col = np.where((r / max(0.16 * scale * bloom, 1e-6) < 0.45)[:, None], CORAL[None] * 0.9, ROSE[None])
    s = np.linspace(0, 1, 18)[:, None]
    stem = c + np.array([0.0, 0.30 * scale, 0.0]) * s
    lv = np.linspace(0, 1, 10)[:, None]
    l1 = c + np.array([0.0, 0.08 * scale, 0.0]) + np.array([0.12, 0.08, 0.0]) * scale * lv
    l2 = c + np.array([0.0, 0.14 * scale, 0.0]) + np.array([-0.11, 0.07, 0.0]) * scale * lv
    green = np.concatenate([stem, l1, l2])
    return p, col, green


def bubble_outline(c, w, h, tail_to=None, n=140):
    """A rounded speech bubble outline (in a plane facing +z) centred on c, w by h metres, with a little tail."""
    t = np.linspace(0, 1, n, endpoint=False)
    ang = t * math.tau
    x = np.sign(np.cos(ang)) * np.abs(np.cos(ang)) ** 0.35 * w / 2
    y = np.sign(np.sin(ang)) * np.abs(np.sin(ang)) ** 0.35 * h / 2
    pts = np.stack([c[0] + x, c[1] + y, np.full(n, c[2])], 1)
    if tail_to is not None:
        k = np.linspace(0, 1, 14)[:, None]
        base = np.array([c[0] + 0.15 * w * np.sign(tail_to[0] - c[0]), c[1] - h / 2, c[2]])
        pts = np.concatenate([pts, base * (1 - k) + np.asarray(tail_to) * k])
    return pts


class Town:
    """The neighbourhood, the rain, the warm windows spreading, the carnations, the petals and leaves, the small
    bubbles of kind words in many languages, and the light spreading out over the land toward the dawn."""

    def __init__(self):
        rng = np.random.default_rng(7)
        homes = [A_HOME, B_HOME]
        # the rest of the town on a gentle slope behind, and other towns further out
        for k in range(260):
            z = -6.0 - 220.0 * rng.random() ** 1.1
            side = -1.0 if k % 2 == 0 else 1.0
            x = side * (RIVER_HALF + 1.6 + 14.0 * rng.random() ** 1.4)
            homes.append(np.array([x, 0.0, z]))
        self.homes = np.array(homes)
        n = len(self.homes)
        self.w = np.concatenate([[2.2, 2.4], 1.4 + 1.2 * rng.random(n - 2)])
        self.h = np.concatenate([[1.8, 2.0], 1.1 + 1.0 * rng.random(n - 2)])
        d0 = np.hypot(self.homes[:, 0] * 0.6, self.homes[:, 2] - BRIDGE_Z)
        self.order = d0 / d0.max()            # how far each home is from the first two: the warmth's arrival
        self.seed = rng.random(n)
        segs_a, segs_b, owner = [], [], []
        for k in range(n):
            a, b = _box_edges(self.homes[k], self.w[k], self.h[k], self.w[k] * 0.8, self.h[k] * 0.55)
            segs_a.append(a); segs_b.append(b); owner.append(np.full(len(a), k))
        self.ea, self.eb, self.eo = np.concatenate(segs_a), np.concatenate(segs_b), np.concatenate(owner)
        ng = 9000
        gx = rng.uniform(RIVER_HALF + 0.3, 34, ng) * np.where(rng.random(ng) < 0.5, -1.0, 1.0)
        self.gp = np.stack([gx, np.full(ng, 0.02), -3.0 - 105.0 * rng.random(ng)], 1)
        dx = self.gp[:, None, 0] - self.homes[None, :, 0]
        dz = self.gp[:, None, 2] - self.homes[None, :, 2]
        self.g_near = np.argmin(dx * dx + dz * dz, axis=1)
        # far towns along the roads out to the horizon: little clusters of window lights
        nf = 1600
        az = rng.uniform(-1.2, 1.2, nf)
        dist = 90.0 + 380.0 * rng.random(nf) ** 0.7
        self.far = np.stack([dist * np.sin(az), 0.3 + rng.random(nf) * 1.5, -dist * np.cos(az)], 1)
        self.far_order = (dist - 90.0) / 380.0
        # rain
        nr = 3200
        self.r = np.stack([rng.uniform(-16, 16, nr), rng.uniform(0, 14, nr), rng.uniform(-40, 6, nr)], 1)
        self.rv = 8.0 + 2.0 * rng.random(nr)
        self.rw = rng.random(nr)
        # drifting petals and leaves
        npt = 1400
        self.p0 = np.stack([rng.uniform(-14, 14, npt), rng.uniform(0.3, 7.0, npt), rng.uniform(-60, 4, npt)], 1)
        self.pv = np.stack([rng.uniform(-0.4, 0.4, npt), rng.uniform(-0.25, -0.05, npt), rng.uniform(-0.6, 0.2, npt)], 1)
        self.pk = rng.random(npt)
        # small bubbles of kind words in many languages, between homes of the town
        self.small = [
            ("미안해요", ROSE), ("ごめんなさい", ROSE), ("Lo siento", ROSE), ("Pardon", ROSE),
            ("괜찮아요", LEAF), ("大丈夫だよ", LEAF), ("Está bien", LEAF), ("C'est pas grave", LEAF),
            ("고마워요", GOLD), ("Gracias", GOLD), ("Merci", GOLD), ("Danke", GOLD),
            ("먼저 하세요", LAVENDER), ("Después de ti", LAVENDER), ("Cheer up", CORAL), ("Grazie", GOLD),
        ]

    def _bridge(self, z, left, right, scale=1.0, bloom=0.0):
        """Points of one arched footbridge across the river at depth z; left/right: 0..1 how far each half's lanterns
        are lit from its own bank toward the middle."""
        out = []
        n = 80
        u = np.linspace(-1, 1, n)
        span = RIVER_HALF + 0.6
        deck = np.stack([u * span, 0.6 + 1.2 * (1 - u ** 2), np.full(n, z)], 1) * np.array([1, scale, 1])
        rail = deck + np.array([0.0, 0.9 * scale, 0.0])
        lit = np.where(u < 0, np.clip((left * 1.05 - (1 + u)) / 0.08, 0, 1), np.clip((right * 1.05 - (1 - u)) / 0.08, 0, 1))
        col = lin("#3a4466")[None] * (1 - lit[:, None]) + CREAM2[None] * 1.1 * lit[:, None]
        for line in (deck, rail):
            out.append(dict(pos=line[:-1].astype(np.float32), pos2=line[1:].astype(np.float32), size=0.06 * scale,
                            color=col[:-1].astype(np.float32), alpha=0.85, kind="ribbon"))
        posts = deck[::8]
        for q in posts:
            out.append(dict(pos=np.stack([q, q + np.array([0, 0.9 * scale, 0])]).astype(np.float32)[:1],
                            pos2=np.stack([q + np.array([0, 0.9 * scale, 0])]).astype(np.float32), size=0.04 * scale,
                            color=CREAM2 * 0.6, alpha=0.6, kind="ribbon"))
        lamps = rail[4::8]
        ll = lit[4::8]
        beat, bar, loud, _st = music(self._t)
        ll = ll * (0.85 + 0.25 * beat + 0.5 * flare(self._t))
        out.append(dict(pos=(lamps + np.array([0, 0.25 * scale, 0])).astype(np.float32), size=0.22 * scale,
                        color=(GOLD[None] * 1.6 * ll[:, None] + COLD_WIN[None] * 0.3 * (1 - ll[:, None])).astype(np.float32),
                        alpha=(0.4 + 0.6 * ll).astype(np.float32), emit=1.6, kind="spark"))
        out.append(dict(pos=lamps.astype(np.float32), size=1.6 * scale, color=CREAM * 0.4,
                        alpha=(0.22 * ll).astype(np.float32), kind="soft"))
        if bloom > 0.02:
            P, C, G = [], [], []
            for j, q in enumerate(rail[2::6]):
                p_, c_, g_ = carnation(q, bloom, rng_seed=abs(int(z * 7)) + j, scale=1.6 * scale)
                P.append(p_); C.append(c_); G.append(g_)
            out.append(dict(pos=np.concatenate(P).astype(np.float32), size=0.07 * scale,
                            color=(np.concatenate(C) * 1.5).astype(np.float32), alpha=0.95, kind="petal",
                            rot=np.zeros((sum(len(p_) for p_ in P), 2), np.float32)))
            out.append(dict(pos=np.concatenate(G).astype(np.float32), size=0.03 * scale, color=LEAF, alpha=0.9,
                            kind="soft"))
        return out

    def _bridges(self, t):
        self._t = t
        a0, i0 = WORDS["Apology"][0], WORDS["Inclusiveness"][0]
        left = _ss(a0 + 0.5, a0 + 7.0, t)
        right = _ss(i0 + 0.5, i0 + 6.0, t)
        bloom = _ss(i0 + 3.0, i0 + 9.0, t)
        out = self._bridge(BRIDGE_Z, left, right, 1.0, bloom)
        # each bar: a puff of petals from the lit bridges
        out.extend(self._puffs(t))
        for k, z in enumerate(BRIDGES_Z):
            f = self._lit_far(t, k)
            out.extend(self._bridge(z, f, f, 1.0 + 0.15 * k, f))
        return out

    def _puffs(self, t):
        db = _RX.downbeats
        k = np.searchsorted(db, t, side="right") - 1
        if k < 0 or t >= MUSIC_END:
            return []
        out = []
        for j in range(max(0, k - 2), k + 1):
            age = t - db[j]
            if age > 3.0:
                continue
            zs = [BRIDGE_Z] if j % 2 == 0 else [BRIDGE_Z] + [z for i_, z in enumerate(BRIDGES_Z)
                                                                if self._lit_far(t, i_) > 0.5][-2:]
            for z in zs:
                lit = 1.0 if z != BRIDGE_Z else _ss(WORDS["Inclusiveness"][0], WORDS["Inclusiveness"][0] + 6.0, t)
                if lit <= 0.05:
                    continue
                rng = np.random.default_rng(j * 31 + int(abs(z)))
                n = 60
                v = np.stack([rng.normal(0, 0.9, n), 0.6 + 0.8 * rng.random(n), rng.normal(0, 0.5, n)], 1)
                p = np.array([float(rng.normal(0, 1.5)), 2.2, z]) + v * age - np.array([0, 0.25, 0]) * age ** 2
                c = np.where((rng.random(n) < 0.35)[:, None], LEAF[None], np.where((rng.random(n) < 0.5)[:, None], ROSE[None], CORAL[None]))
                out.append(dict(pos=p.astype(np.float32), size=0.09, color=(c * 1.5).astype(np.float32),
                                alpha=np.full(n, lit * (1 - age / 3.0), np.float32), kind="petal",
                                rot=np.stack([np.full(n, age * 3.0), np.arange(n) * 0.7], 1).astype(np.float32)))
        return out

    def _lit_far(self, t, k):
        spread = 0.25 * _ss(T["chorus1"], T["interlude"], t) + 0.75 * _ss(T["verse2"], T["final"], t)
        return float(np.clip((spread * 1.15 - k / len(BRIDGES_Z)) / 0.25, 0, 1))

    def ground_w(self, W):
        return W[self.g_near]

    def warm(self, t):
        """0..1 per home: when the warmth reaches it."""
        reach = 0.04 * inclusive(t) + 0.30 * _ss(T["chorus1"], T["interlude"], t) + 0.66 * _ss(T["verse2"], T["final"], t)
        w = np.clip((reach * 1.2 - self.order) / 0.12, 0.0, 1.0)
        w[0] = max(w[0], _ss(WORDS["Apology"][0], WORDS["Apology"][0] + 2.0, t))
        w[1] = max(w[1], _ss(WORDS["Apology"][0] + 2.5, WORDS["Apology"][0] + 5.0, t) * 0.5
                   + 0.5 * _ss(WORDS["Inclusiveness"][0], WORDS["Inclusiveness"][0] + 2.0, t))
        return w

    def sample(self, t):
        out = self._sample(t)
        g = gather(t)
        if g > 0.0:
            for b in out:
                b["alpha"] = np.asarray(b.get("alpha", 1.0), np.float32) * (1.0 - 0.9 * g)
                if "alpha2" in b:
                    b["alpha2"] = np.asarray(b["alpha2"], np.float32) * (1.0 - 0.9 * g)
        return out

    def _sample(self, t):
        out = []
        W = self.warm(t)
        # houses: soft lines, cream where warm, slate where cold
        wo = W[self.eo][:, None]
        col = lin("#3a4466") * (1 - wo) + CREAM2 * 0.8 * wo
        out.append(dict(pos=self.ea.astype(np.float32), pos2=self.eb.astype(np.float32), size=0.035,
                        color=col.astype(np.float32), alpha=(0.5 + 0.3 * W[self.eo]).astype(np.float32), kind="ribbon"))
        # windows: two per home, cold blue or warm cream
        win = np.concatenate([self.homes + np.stack([-self.w * 0.22, self.h * 0.5, self.w * 0.4 + 0.01], 1),
                              self.homes + np.stack([self.w * 0.22, self.h * 0.5, self.w * 0.4 + 0.01], 1)])
        Ww = np.concatenate([W, W])[:, None]
        beat, bar, loud, strings = music(t)
        wc = COLD_WIN * 0.6 * (1 - Ww) + CREAM * (0.85 + 0.25 * loud + 0.15 * beat + 0.4 * flare(t)) * Ww
        out.append(dict(pos=win.astype(np.float32), size=np.concatenate([self.w, self.w]).astype(np.float32) * 0.22,
                        color=wc.astype(np.float32), alpha=0.9, kind="soft"))
        out.append(dict(pos=win.astype(np.float32), size=np.concatenate([self.w, self.w]).astype(np.float32) * 1.0,
                        color=(wc * 0.3).astype(np.float32), alpha=(0.10 + 0.12 * Ww[:, 0]).astype(np.float32), kind="soft"))
        # the ground: a soft field under the town, slate when cold, warm cream where the love has reached
        gw = self.ground_w(W)[:, None]
        gcol = lin("#202a48") * (1 - gw) + lin("#d8b8a0") * 0.55 * gw
        out.append(dict(pos=self.gp.astype(np.float32), size=0.9, color=gcol.astype(np.float32),
                        alpha=0.22 * (1.0 - 0.5 * dawn(t)), kind="soft"))
        # carnations blooming in the window boxes of warm homes
        bl = np.clip((W - 0.3) / 0.5, 0, 1)
        P, C, G = [], [], []
        for k in np.nonzero(bl > 0.02)[0][:60]:
            sc = 1.6 if k < 2 else 1.0
            c = self.homes[k] + np.array([0.0, self.h[k] * 0.32, self.w[k] * 0.42])
            for j, dx in enumerate((-0.28, 0.0, 0.28)):
                p, col, g = carnation(c + np.array([dx * self.w[k], 0, 0]), bl[k], rng_seed=k * 3 + j, scale=sc)
                P.append(p); C.append(col); G.append(g)
        if P:
            out.append(dict(pos=np.concatenate(P).astype(np.float32), size=0.07, color=(np.concatenate(C) * 1.5).astype(np.float32),
                            alpha=0.95, kind="petal", rot=np.zeros((sum(len(p) for p in P), 2), np.float32), twinkle=0.2))
            out.append(dict(pos=np.concatenate(G).astype(np.float32), size=0.03, color=LEAF * 1.0, alpha=0.9, kind="soft"))
        # the bridges: the near one lights from both ends toward the middle (the apology from the left, the answer
        # from the right), its railing planters bloom with carnations; the far ones light as the peace spreads
        out.extend(self._bridges(t))
        # rain: cold, turning to warm cream where the love has reached; it stops in the chorus
        rn = (1.0 - _ss(T["loud1"] - 8.0, T["loud1"], t))
        if rn > 0.01:
            p = self.r.copy()
            p[:, 1] = (p[:, 1] - t * self.rv) % 14.0
            near = np.exp(-((p[:, 0] - 0.0) ** 2 + (p[:, 2] + 7.5) ** 2) / (2 * (3.0 + 25.0 * apology(t)) ** 2))
            wr = np.clip(near * 1.5 * (apology(t) + 0.3 * inclusive(t)), 0, 1)[:, None]
            rc = RAIN_C[None] * (1 - wr) + CREAM[None] * 1.4 * wr
            out.append(dict(pos=p.astype(np.float32), pos2=(p + np.array([0.02, 0.32, 0])).astype(np.float32),
                            size=0.013, color=rc.astype(np.float32), alpha=0.42 * rn, alpha2=0.0, kind="ribbon",
                            reflect=False))
        # petals and leaves drifting down the street once the words have been given
        pa = (inclusive(t) * 0.5 + 0.5 * _ss(T["chorus1"], T["interlude"], t)) * (0.7 + 0.3 * strings + 0.3 * flare(t))
        if pa > 0.01:
            # continuous drift; each petal wraps on its own at the edges of the field, faded out as it wraps
            p = self.p0 + (self.pv + np.array([0.0, 0.0, 0.5])) * t
            ux = (p[:, 0] + 14.0) / 28.0 % 1.0
            uy = p[:, 1] / 7.0 % 1.0
            uz = (p[:, 2] + 60.0) / 64.0 % 1.0
            p = np.stack([ux * 28.0 - 14.0, uy * 7.0 + 0.2, uz * 64.0 - 60.0], 1)
            edge = np.minimum.reduce([np.minimum(u, 1.0 - u) for u in (ux, uy, uz)])
            fade = np.clip(edge / 0.06, 0.0, 1.0)
            keep = self.pk < pa
            pc = np.where((self.pk[keep] < 0.3)[:, None], LEAF[None], np.where((self.pk[keep] < 0.65)[:, None], ROSE[None], CORAL[None]))
            out.append(dict(pos=p[keep].astype(np.float32), size=0.09, color=(pc * 1.4).astype(np.float32),
                            alpha=(0.85 * fade[keep]).astype(np.float32),
                            kind="petal", rot=np.stack([t * 1.3 + self.pk[keep] * 20, t * 0.7 + self.pk[keep] * 9], 1).astype(np.float32)))
        # the far towns warming toward the horizon (verse 2 to the final)
        fr = 0.75 * _ss(T["verse2"], T["final"], t) + 0.25 * concession(t)
        fw = np.clip((fr * 1.2 - self.far_order) / 0.15, 0, 1)[:, None]
        fcol = COLD_WIN * 0.4 * (1 - fw) + CREAM * 1.4 * fw
        out.append(dict(pos=self.far.astype(np.float32), size=0.9, color=fcol.astype(np.float32),
                        alpha=(0.35 + 0.4 * fw[:, 0]).astype(np.float32), kind="soft"))
        # the first light behind the hills, warm cream and rose
        g = 0.2 * apology(t) + dawn(t)
        out.append(dict(pos=np.array([[0.0, 8.0, -500.0]], np.float32), size=500.0, color=lin("#ffd9b8") * 0.6,
                        alpha=np.array([0.35 * g + 0.25 * flare(t)], np.float32), kind="soft"))
        return out


_S = [0.0, 11.0, T["sorry"] - 1.2, _dbn(37.0), _dbn(57.5), _dbn(66.2), T["chorus1"], _dbn(86.5), T["interlude"],
      T["verse2"], T["chorus2"], T["final"], _dbn(204.0), TOTAL + 1.0]
SHOTS = [
    # the title card over the sleeping river town; a slow descent toward the water
    (_S[0], _S[1], (0.0, 4.2, 14.0), (0.4, 2.6, 8.5), (0.0, 3.4, -10.0)),
    (_S[1], _S[2], (0.4, 2.6, 8.5), (-0.3, 2.3, 6.2), (0.0, 3.4, -10.0)),
    # the apology rises over the bridge: a gentle lift
    (_S[2], _S[3], (-0.3, 2.4, 6.2), (0.5, 2.8, 5.0), (0.0, 3.9, -10.0)),
    # the lanterns reach the middle and wait: low over the water, nearer the bridge
    (_S[3], _S[4], (0.5, 2.1, 4.8), (-0.4, 1.8, 2.6), (0.0, 2.8, -10.0)),
    # the answer: back a little to see both banks
    (_S[4], _S[5], (-0.4, 2.6, 6.0), (0.4, 2.8, 5.0), (0.0, 3.8, -10.0)),
    # the windows warm on both banks: rise
    (_S[5], _S[6], (0.4, 2.8, 5.0), (0.0, 4.0, 4.0), (0.0, 3.4, -12.0)),
    # chorus 1: push in over the water to the climax
    (_S[6], _S[7], (0.0, 4.0, 4.0), (0.0, 3.0, -1.5), (0.0, 3.5, -14.0)),
    # then up and over the bridge, the river opening ahead
    (_S[7], _S[8], (0.0, 3.0, -1.5), (0.0, 7.0, -6.0), (0.0, 2.0, -40.0)),
    # interlude: glide down the river
    (_S[8], _S[9], (0.0, 7.0, -6.0), (0.0, 8.0, -20.0), (0.0, 3.0, -70.0)),
    # verse 2: higher, the bridges ahead; Respect over the river
    (_S[9], _S[10], (0.0, 8.0, -20.0), (0.0, 9.5, -24.0), (0.0, 8.0, -70.0)),
    # chorus 2: rising as bridge after bridge lights
    (_S[10], _S[11], (0.0, 9.5, -24.0), (0.0, 13.0, -24.0), (0.0, 9.0, -95.0)),
    # final: Concession high over the river, toward the dawn
    (_S[11], _S[12], (0.0, 13.0, -24.0), (0.0, 16.0, -22.0), (0.0, 10.0, -100.0)),
    (_S[12], _S[13], (0.0, 16.0, -22.0), (0.0, 17.0, -20.0), (0.0, 11.0, -110.0)),
]
CAMERA = Rig([dolly(p0, p1, a_, b_, look=lk, fov=46.0, focus="target", aperture=0.0, ease="smooth")
              for (a_, b_, p0, p1, lk) in SHOTS], blend=2.6, handheld=0.012)


# the shared bookends (engine/concert_bookends.py): the title card over the rainy town, the corner logo in calm
# passages, the ending: the Earth forms on the second "one in your love", the expression symbols circle it, it
# becomes the emblem on the last chord, and the pastel dawn end card settles before the 15 s hold
BOOK = dict(title=(0.8, 3.2, 13.0, 14.8), corner=[(16.5, 25.5), (104.0, 113.0), (118.5, 126.5), (166.0, 175.0)],
            world=T["one2"] + 0.1, burst=T["last"] - 0.4, logo=(T["last"] - 0.8, T["last"] + 1.2),
            card=(T["last"] + 1.2, T["last"] + 3.6))
BK = Bookends(CAMERA, title="I’m Sorry, Please Forgive Me")
BK.title_card(*BOOK["title"], beats=_RX.beats)
BK.corner(windows=BOOK["corner"])
BK.ending(t_world=BOOK["world"], t_burst=BOOK["burst"], t_logo=BOOK["logo"], t_card=BOOK["card"], card="pastel",
          height=0.82)    # high enough that the emblem's reflection stays clear of the end card's words


def gather(t):
    """The town's light leaving for the Earth in the ending (0 .. 1)."""
    return _ss(BOOK["world"] + 1.0, BOOK["logo"][1], t)


TOWN = Town()


def _ahead(t, dist, up, w, h):
    """(centre, tail point, width, height) of a bubble `dist` metres ahead of the camera at t, a little above the
    middle of the picture, its tail pointing down toward the river."""
    x = CAMERA.raw(t)
    pos, tgt = x[0:3], x[3:6]
    f = (tgt - pos) / np.linalg.norm(tgt - pos)
    r = np.cross(f, np.array([0.0, 1.0, 0.0]))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    c = pos + f * dist + u * dist * up
    return c, c - u * (h * 1.2) + f * 3.0, w, h


def _bubbles():
    """The four kind words, each a large glowing speech bubble that passes from one home to another, and the
    small bubbles of kind words in other languages that pass between the homes of the town."""
    out = []
    plans = [
        ("Apology", np.array([-1.6, 5.6, BRIDGE_Z + 1.0]), A_HOME + np.array([0.9, 2.2, 1.0]), 8.6, 2.5),
        ("Inclusiveness", np.array([1.6, 5.4, BRIDGE_Z + 1.0]), B_HOME + np.array([-0.9, 2.2, 1.0]), 8.2, 1.8),
        ("Respect",) + _ahead(WORDS["Respect"][0] + 3.0, 16.0, 0.16, 7.6, 2.2),
        ("Concession",) + _ahead(WORDS["Concession"][0] + 3.0, 16.0, 0.16, 9.4, 1.9),
    ]
    for label, c, tail, w, h in plans:
        t0, dur = WORDS[label]
        from p3d.words import COLORS
        # on the bright dawn sky (Respect, Concession) the letters are also painted in their true colour
        paint = dict(paint=COLORS[label], mask_grow=0.6) if label in ("Respect", "Concession") else {}
        word = Word(expr=label, pos=tuple(c), width=w * 0.86, face="camera", camera=CAMERA, t_in=t0, t_read0=t0 + 1.0,
                    t_read1=t0 + dur, t_out=t0 + dur + 1.8, arrive="stars", leave="stars", sparkle=0.6, halo=0.8,
                    reflect=False, **paint)
        out.append((label, word, c, tail, w, h, t0, dur))
    return out


SPEECH = _bubbles()


class BubbleLines:
    """The outlines of the speech bubbles, in each word's colour, and the small bubbles of other languages."""
    wants_camera = True

    def __init__(self):
        rng = np.random.default_rng(3)
        self.small = []
        for k, (txt, col) in enumerate(TOWN.small):
            t0 = WORDS["Inclusiveness"][0] + 7.0 + 7.5 * k
            if WORDS["Respect"][0] - 2.0 < t0 < WORDS["Respect"][0] + 8.0:
                t0 += 10.0                # never while Respect is being read
            cz = float(CAMERA.raw(t0 + 3.0)[2])
            want = cz - 18.0 - 10.0 * rng.random()
            side = -1.0 if k % 2 == 0 else 1.0
            cand = [j for j in range(2, len(TOWN.homes)) if np.sign(TOWN.homes[j, 0]) == side]
            hk = min(cand, key=lambda j: abs(TOWN.homes[j, 2] - want) + 0.3 * abs(TOWN.homes[j, 0]))
            c = TOWN.homes[hk] + np.array([-side * 1.0, TOWN.h[hk] + 1.8 + rng.random(), 0.5])
            self.small.append((txt, col, c, t0))

    def sample(self, t, cam=None):
        out = []
        for label, word, c, tail, w, h, t0, dur in SPEECH:
            v = _ss(t0, t0 + 0.8, t) * (1.0 - _ss(t0 + dur + 0.6, t0 + dur + 1.8, t))
            if v <= 0:
                continue
            pts = bubble_outline(c, w, h, tail)
            from p3d.words import COLORS, GLOWS
            col = lin(GLOWS[label]) * 1.6
            out.append(dict(pos=pts.astype(np.float32), size=0.07, color=col, alpha=0.9 * v, kind="soft", reflect=False))
            out.append(dict(pos=c[None].astype(np.float32), size=max(w, h) * 1.4, color=col * 0.25,
                            alpha=np.array([0.25 * v], np.float32), kind="soft", reflect=False))
        for txt, col, c, t0 in self.small:
            v = _ss(t0, t0 + 0.8, t) * (1.0 - _ss(t0 + 7.0, t0 + 8.5, t))
            if v > 0:
                pts = bubble_outline(c, 3.2, 1.0, c + np.array([0.3, -1.3, 0.0]), n=90)
                out.append(dict(pos=pts.astype(np.float32), size=0.05, color=col * 1.5, alpha=0.8 * v, kind="soft",
                                reflect=False))
        return out


SMALL_WORDS = []
for _k, (_txt, _col, _c, _t0) in enumerate(BubbleLines().small):
    SMALL_WORDS.append(Word(label="", lines=[_txt], pos=tuple(_c), width=2.6, face="camera", camera=CAMERA,
                            t_in=_t0, t_read0=_t0 + 0.8, t_read1=_t0 + 7.0, t_out=_t0 + 8.5, arrive="stars",
                            leave="stars", color="#fff4e4", glow="#ffd9a0", font=CJK, n=6000, reflect=False))


def _gated(mask, t0, t1):
    """A word's silhouette layer, switched on only while the word can be seen. The engine has two such layers;
    a mask left at full strength for the whole film (as the end card's painted words are) would hold one."""
    if mask is not None:
        mask.strength = lambda t, a=t0, b=t1: 1.0 if a <= t <= b else 0.0
    return mask


def _gate_bookend_masks():
    """The shared end card's painted words need their layers only from the end card on."""
    for name, ps in BK.parts:
        if isinstance(ps, Word) and getattr(ps, "masked", False):
            m0 = ps.mask

            def m(ps=ps, m0=m0):
                return _gated(m0(), ps.t_in - 0.5, 1e9)
            ps.mask = m


_gate_bookend_masks()


# S04_LAYER (for the Blender 3D film, scenes/blender/s04_bridge3d.py): "overlay" renders only the shared title
# card and corner logos on black (added over the 3D picture); "ending" renders the shared ending without the
# line-drawn town (the 3D picture dissolves into it on the last "one in your love").
LAYER = os.environ.get("S04_LAYER", "")


def _setup(scene):
    BK.add_to(scene)
    if LAYER:
        return
    scene.add("town", TOWN)
    scene.add("bubbles", BubbleLines(), reflect=False)
    for label, word, *_ in SPEECH:
        scene.add("word " + label, word, reflect=False, mask=_gated(word.mask(), word.t_in - 0.5, word.t_out + 0.5))
        scene.add("word " + label + " light", word.lights, reflect=False)
    for k, w in enumerate(SMALL_WORDS):
        scene.add("small word %d" % k, w, reflect=False)      # light only: the masks are kept for the four words
        scene.add("small word %d light" % k, w.lights, reflect=False)




_LOOK = dict(base="night", stars=0.0, milky=0.0, mist=0.3, hills=0.6, hill_height=0.5, dust=0.0, bokeh=0.0,
             mirror=0.6, mirror_min=0.4, ripple=0.55, water="#06080f")
P3D = dict(
    camera=CAMERA,
    world=BK.world(dict(
        looks=dict(
            rain=dict(_LOOK, sky_top="#05081c", sky_mid="#121a3a", sky_hor="#2b3a5c", clouds=0.9, sun_int=0.0,
                      haze=0.6, haze_color="#2b3a5c", hill_color="#0b1024"),
            cream=dict(_LOOK, sky_top="#3a3a70", sky_mid="#b896b0", sky_hor="#ffe2c8", clouds=0.45, sun_int=0.2,
                       sun_color="#ffe2c0", sun_el=-4.0, sun_az=180.0, haze=0.5, haze_color="#c8a8b8",
                       hill_color="#2a2846"),
            dawn=dict(_LOOK, sky_top="#6f6aaa", sky_mid="#d8b4bc", sky_hor="#ffe4cc", clouds=0.25, sun_int=0.35,
                      sun_color="#fff1dc", sun_el=-1.5, sun_az=180.0, haze=0.25, haze_color="#e0b8b8",
                      hill_color="#4a3f62", mirror=0.18, mirror_min=0.1),
            black=dict(_LOOK, sky_top="#000000", sky_mid="#000000", sky_hor="#000000", clouds=0.0, sun_int=0.0,
                       haze=0.0, haze_color="#000000", hills=0.0, hill_color="#000000", mist=0.0, mirror=0.0,
                       mirror_min=0.0, water="#000000"),
        ),
        look=([(0.0, "black")] if LAYER == "overlay" else
              [(0.0, "rain"), (T["loud1"] - 8.0, "cream", 10.0), (T["chorus2"], "dawn", 12.0)]),
        arch=None,
        react=dict(beat=0.03, level=0.10),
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


# Section cues: (name, start, loop end or None), the format engine/live.py reads; exported to cues.py and cues.csv
CUES = [
    ("Title card, the river town in the rain", 0.0, None),
    ("Apology crosses the bridge", T["sorry"], None),
    ("Inclusiveness answers; the lanterns meet", T["embrace"], None),
    ("Chorus 1: the rain stops", T["chorus1"], None),
    ("Chorus 1 climax: a warm heart", T["loud1"], None),
    ("Interlude: down the river", T["interlude"], None),
    ("Verse 2: the next bridges", T["verse2"], None),
    ("Respect over the river", T["respect"], None),
    ("Chorus 2: dawn, bridge after bridge", T["chorus2"], None),
    ("Chorus 2 climax: a warm heart", T["warm2"], None),
    ("Final: Concession", T["concession"], None),
    ("One in your love", T["one"], None),
    ("Last chord: the Earth becomes the emblem", T["last"], None),
    ("Calm hold", MUSIC_END, None),
]
