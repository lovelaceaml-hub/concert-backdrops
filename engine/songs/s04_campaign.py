"""Song 04, I'm Sorry, Please Forgive Me: concept scene for the campaign redesign "The Bridge of Kind Words"
(2026-12-02; concert bible section 0: reflect the Mother's Love and Peace Day campaign). Draws the concept
stills only.

Before dawn, in rain, a town lies on two banks of a river, joined by an old dark footbridge. From one bank a kind
word crosses toward the other as a glowing speech bubble (Apology) and the bridge's lanterns light from that side;
the answer comes back from the other bank (Inclusiveness) and the lanterns light from the other end until they
meet in the middle; carnations bloom along the railing and the rain turns to warm cream light. Petals drift on
the river, kind words pass between the banks in many languages, and bridge after bridge down the river lights as
the peace spreads to the whole world (Respect, Concession), until the world is held in the emblem's heart.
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

T = dict(sorry=28.66, embrace=59.02, chorus1=75.38, loud1=84.6, interlude=101.54, verse2=127.68, respect=141.38,
         chorus2=153.7, warm2=162.96, final=179.98, concession=184.7, one=202.14, last=213.86)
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
    return max(_bump(t, T["loud1"] - 0.5, 0.5, 3.2), _bump(t, T["warm2"] - 0.5, 0.5, 3.8), _bump(t, T["one"] - 0.4, 0.4, 3.0))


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
BRIDGES_Z = [-30.0, -52.0, -76.0, -104.0]  # further bridges down the river, lit as the peace spreads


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
        for k in range(150):
            z = -6.0 - 100.0 * rng.random() ** 0.9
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
        a0, i0 = WORDS["Apology"][0], WORDS["Inclusiveness"][0]
        left = _ss(a0 + 0.5, a0 + 7.0, t)
        right = _ss(i0 + 0.5, i0 + 6.0, t)
        bloom = _ss(i0 + 3.0, i0 + 9.0, t)
        out = self._bridge(BRIDGE_Z, left, right, 1.0, bloom)
        spread = 0.25 * _ss(T["chorus1"], T["interlude"], t) + 0.75 * _ss(T["verse2"], T["final"], t)
        for k, z in enumerate(BRIDGES_Z):
            f = np.clip((spread * 1.15 - k / len(BRIDGES_Z)) / 0.25, 0, 1)
            out.extend(self._bridge(z, f, f, 1.0, f))
        return out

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
        wc = COLD_WIN * 0.6 * (1 - Ww) + CREAM * 1.0 * Ww
        out.append(dict(pos=win.astype(np.float32), size=np.concatenate([self.w, self.w]).astype(np.float32) * 0.22,
                        color=wc.astype(np.float32), alpha=0.9, kind="soft"))
        out.append(dict(pos=win.astype(np.float32), size=np.concatenate([self.w, self.w]).astype(np.float32) * 1.0,
                        color=(wc * 0.3).astype(np.float32), alpha=(0.10 + 0.12 * Ww[:, 0]).astype(np.float32), kind="soft"))
        # the ground: a soft field under the town, slate when cold, warm cream where the love has reached
        gw = self.ground_w(W)[:, None]
        gcol = lin("#202a48") * (1 - gw) + lin("#d8b8a0") * 0.55 * gw
        out.append(dict(pos=self.gp.astype(np.float32), size=0.9, color=gcol.astype(np.float32), alpha=0.22, kind="soft"))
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
        pa = inclusive(t) * 0.5 + 0.5 * _ss(T["chorus1"], T["interlude"], t)
        if pa > 0.01:
            p = self.p0 + (self.pv + np.array([0.0, 0.0, 0.5])) * (t % 40.0)
            p[:, 1] = (p[:, 1] % 7.0) + 0.2
            p[:, 2] = (p[:, 2] + 60.0) % 64.0 - 60.0
            keep = self.pk < pa
            pc = np.where((self.pk[keep] < 0.3)[:, None], LEAF[None], np.where((self.pk[keep] < 0.65)[:, None], ROSE[None], CORAL[None]))
            out.append(dict(pos=p[keep].astype(np.float32), size=0.09, color=(pc * 1.4).astype(np.float32), alpha=0.85,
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


SHOTS = [
    (0.0, 50.0, (0.5, 2.2, 7.5), (-0.3, 2.4, 5.0), (0.0, 3.6, -10.0)),
    (50.0, 110.0, (-0.3, 2.4, 5.0), (0.3, 3.2, 4.0), (0.0, 3.6, -12.0)),
    (110.0, 170.0, (0.3, 6.0, 9.0), (-0.6, 9.0, 12.0), (0.0, 6.5, -20.0)),
    (170.0, TOTAL, (-0.6, 11.0, 13.0), (0.0, 17.0, 17.0), (0.0, 7.0, -40.0)),
]
CAMERA = Rig([dolly(p0, p1, a_, b_, look=lk, fov=46.0, focus="target", aperture=0.0, ease="smooth")
              for (a_, b_, p0, p1, lk) in SHOTS], blend=4.0, handheld=0.0)


TOWN = Town()


def _bubbles():
    """The four kind words, each a large glowing speech bubble that passes from one home to another, and the
    small bubbles of kind words in other languages that pass between the homes of the town."""
    out = []
    plans = [
        ("Apology", np.array([-1.6, 5.6, BRIDGE_Z + 1.0]), A_HOME + np.array([0.9, 2.2, 1.0]), 8.6, 2.5),
        ("Inclusiveness", np.array([1.6, 5.4, BRIDGE_Z + 1.0]), B_HOME + np.array([-0.9, 2.2, 1.0]), 8.2, 1.8),
        ("Respect", np.array([0.0, 9.5, -16.0]), np.array([0.0, 3.0, BRIDGES_Z[0]]), 15.0, 4.2),
        ("Concession", np.array([0.0, 14.0, -24.0]), np.array([0.0, 3.0, BRIDGES_Z[1]]), 17.0, 3.4),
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
            order = np.argsort(TOWN.order)
            hk = int(order[2 + (k * 3) % 40])
            c = TOWN.homes[hk] + np.array([rng.uniform(-0.5, 0.5), TOWN.h[hk] + 1.6 + rng.random(), 0.5])
            t0 = WORDS["Inclusiveness"][0] + 7.0 + 7.5 * k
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


def _setup(scene):
    scene.add("town", TOWN)
    scene.add("bubbles", BubbleLines(), reflect=False)
    for label, word, *_ in SPEECH:
        scene.add("word " + label, word, reflect=False, mask=word.mask())
        scene.add("word " + label + " light", word.lights, reflect=False)
    for k, w in enumerate(SMALL_WORDS):
        scene.add("small word %d" % k, w, reflect=False, mask=w.mask())
        scene.add("small word %d light" % k, w.lights, reflect=False)




_LOOK = dict(base="night", stars=0.0, milky=0.0, mist=0.3, hills=0.6, hill_height=0.5, dust=0.0, bokeh=0.0,
             mirror=0.6, mirror_min=0.4, ripple=0.55, water="#06080f")
P3D = dict(
    camera=CAMERA,
    world=dict(
        looks=dict(
            rain=dict(_LOOK, sky_top="#05081c", sky_mid="#121a3a", sky_hor="#2b3a5c", clouds=0.9, sun_int=0.0,
                      haze=0.6, haze_color="#2b3a5c", hill_color="#0b1024"),
            cream=dict(_LOOK, sky_top="#3a3a70", sky_mid="#b896b0", sky_hor="#ffe2c8", clouds=0.45, sun_int=0.2,
                       sun_color="#ffe2c0", sun_el=-4.0, sun_az=180.0, haze=0.5, haze_color="#c8a8b8",
                       hill_color="#2a2846"),
            dawn=dict(_LOOK, sky_top="#8a86c0", sky_mid="#f0d2c8", sky_hor="#fff1dc", clouds=0.25, sun_int=0.45,
                      sun_color="#fff1dc", sun_el=-1.5, sun_az=180.0, haze=0.4, haze_color="#f0c8c0",
                      hill_color="#4a3f62"),
        ),
        look=[(0.0, "rain"), (T["loud1"] - 8.0, "cream", 10.0), (T["chorus2"], "dawn", 12.0)],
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
