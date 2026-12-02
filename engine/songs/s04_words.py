"""Song 04, I'm Sorry, Please Forgive Me: concept scene for the redesign "Words That Clear the Rain"
(2026-12-02; concert bible section 0: the words come first). Draws the three concept stills only.

Before dawn, in cold rain, a valley is split by a dark stream: two banks of scattered cold lights that do not
reach each other. Four Words of Mother's Love are given at the song's key moments, each filling the screen in
its own colour, and each visibly brings peace: Apology turns the cold rain to warm gold light and opens the
clouds; Inclusiveness closes the divide with green stitches of light; Respect stills the water so both sides
can hear each other; Concession lets the lights of both banks give way to one another and flow as one river
toward the dawn.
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

T = dict(sorry=28.66, embrace=59.02, loud1=84.6, interlude=101.54, verse2=127.68, respect=141.38,
         chorus2=153.7, warm2=162.96, final=179.98, concession=184.7, one=202.14, last=213.86)
# each word: (label, when it forms, how long it is read)
WORDS = dict(Apology=(T["sorry"] - 0.4, 6.4), Inclusiveness=(T["embrace"] - 0.4, 6.0),
             Respect=(T["respect"] - 0.2, 6.2), Concession=(T["concession"] - 0.2, 5.8))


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
# the four words of this song: large, centred a little above the middle, each in its own campaign colour
_BIG = dict(Apology=150, Inclusiveness=170, Respect=150, Concession=210)
for _p, _e in zip(PHRASES, _EX):
    if _e["label"] in WORDS:
        _f, _d = WORDS[_e["label"]]
        _p.update(size=_BIG[_e["label"]], y=0.40, form=_f, hold=_f + _d, star=-100.0, arrive=_f + _d + 1.6,
                  color=_e["color"], glow=_e.get("glow", _e["color"]))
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

# ------------------------------------------------------------------------------------ the valley
# The stream runs straight away from us down the middle of the valley (x = 0), the two banks either side.
RIVER_W = 5.0
APOLOGY_C, INCL_C, CONC_C = lin("#F6CE46"), lin("#5ABA5A"), lin("#62B2FA")
RESPECT_C = lin("#97A5FA")       # Respect's lighter glow (its paint colour #667AF6)
COLD, COLD_LIGHT = lin("#aebbd4"), lin("#8fa6dc")


def river_x(z):
    z = np.asarray(z, np.float64)
    d = np.clip(-z - 10.0, 0.0, None)
    return 4.0 * np.sin(d * 0.04) * np.clip(d / 25.0, 0.0, 1.0)


class Valley:
    def __init__(self):
        rng = np.random.default_rng(4)
        # the two banks: low dark ground, scattered cold lights (homes, lamps) that never reach across
        nb = 9000
        side = np.where(np.arange(nb) % 2 == 0, -1.0, 1.0)
        z = -2.0 - 130.0 * rng.random(nb) ** 0.8
        off = RIVER_W / 2 + 0.3 + 18.0 * rng.random(nb) ** 1.5
        self.g = np.stack([river_x(z) + side * off, 0.04 + 0.5 * rng.random(nb) ** 3, z], 1)
        nl = 160
        lside = np.where(np.arange(nl) % 2 == 0, -1.0, 1.0)
        lz = -4.0 - 110.0 * rng.random(nl) ** 0.9
        loff = RIVER_W / 2 + 0.8 + 12.0 * rng.random(nl) ** 1.3
        self.l = np.stack([river_x(lz) + lside * loff, 0.25 + 0.6 * rng.random(nl), lz], 1)
        self.lside = lside
        self.lseed = rng.random(nl)
        self.lorder = np.argsort(lz)[::-1]      # nearest first
        # the divide: a jagged cold seam of light down the stream
        n = 900
        zz = -1.0 - 130.0 * (np.arange(n) / n) ** 1.3
        self.seam = np.stack([river_x(zz) + 0.25 * np.sign(np.sin(zz * 2.3)) * np.abs(np.sin(zz * 5.1)), np.full(n, 0.03), zz], 1)
        # the rain
        nr = 3000
        self.r = np.stack([rng.uniform(-16, 16, nr), rng.uniform(0, 14, nr), rng.uniform(-60, 8, nr)], 1)
        self.rv = 8.0 + 2.0 * rng.random(nr)
        self.rgold = rng.random(nr)
        # the golden drops that fall out of the Apology words
        nd = 900
        self.d0 = np.stack([rng.uniform(-6.0, 6.0, nd), rng.uniform(6.5, 9.5, nd), rng.uniform(-14.0, -8.0, nd)], 1)
        self.dt = rng.uniform(0.0, 5.0, nd)
        # the stitches of Inclusiveness across the stream
        self.st_z = -3.0 - 8.5 * np.arange(14)
        # the listening rings of Respect
        self.rr_z = -6.0 - 9.0 * np.arange(10)

    def sample(self, t):
        out = []
        a, i, r, c = apology(t), inclusive(t), respect(t), concession(t)
        warm = min(0.4 * a + 0.4 * i + 0.2 * r, 1.0)
        # ground of the banks
        gcol = lin("#1c2440") * (1 - warm) + lin("#4a3a52") * warm
        out.append(dict(pos=self.g.astype(np.float32), size=0.45, color=gcol * 2.2, alpha=0.45, kind="soft"))
        # bank lights: cold and apart; warmer with each word; with Concession they leave the banks and flow,
        # one side then the other giving way, into one river of light toward the dawn
        lc = COLD_LIGHT * (1 - warm) + lin("#ffd6a0") * warm
        cols = np.repeat(lc[None], len(self.l), 0)
        cols = cols * (1 - r) + (cols * 0.6 + RESPECT_C * 0.6) * r * (self.lseed[:, None] > 0.5)
        pos = self.l.copy()
        if c > 0.0:
            k = np.empty(len(self.l))
            k[self.lorder] = np.arange(len(self.l)) / len(self.l)
            u = np.clip((c * 1.4 - k * 0.9) / 0.5, 0.0, 1.0)
            e = u * u * (3 - 2 * u)
            # the merge: lights from the left step onto the river first, the right ones wait half a step
            lag = np.where(self.lside < 0, 0.0, 0.12)
            e = np.clip(e - lag, 0.0, 1.0) / (1.0 - lag)
            # once on the river, every light flows away toward the dawn in one line
            flow = np.clip(c * 12.0 - k * 6.0 - 1.0, 0.0, None) * 2.2
            tz = pos[:, 2] - 4.0 - flow
            tgt = np.stack([river_x(tz) + 0.45 * self.lside * (1 - e) + 0.25 * self.lside * (1 - np.clip(flow / 4, 0, 1)),
                            np.full(len(pos), 0.2), tz], 1)
            pos = pos * (1 - e[:, None]) + tgt * e[:, None]
            cols = cols * (1 - e[:, None]) + (CONC_C * 0.5 + lin("#fff0d0") * 0.7) * e[:, None]
        out.append(dict(pos=pos.astype(np.float32), size=0.16 + 0.14 * c, color=(cols * 1.8).astype(np.float32),
                        alpha=0.85, emit=1.5, kind="spark", twinkle=0.3))
        out.append(dict(pos=pos.astype(np.float32), size=1.3, color=(cols * 0.5).astype(np.float32),
                        alpha=0.20, kind="soft"))
        # the divide: a cold jagged seam, healed into a smooth green-gold river by Inclusiveness
        sm = self.seam.copy()
        sm[:, 0] = sm[:, 0] * (1 - i) + river_x(sm[:, 2]) * i
        scol = lin("#5f7fd0") * (1 - i) + (INCL_C * 0.7 + APOLOGY_C * 0.4) * i
        out.append(dict(pos=sm.astype(np.float32), size=0.10 + 0.25 * i, color=scol * 1.4,
                        alpha=0.55 + 0.25 * i * (1 - 0.7 * c), kind="soft", reflect=False))
        # Inclusiveness: stitches of green light reach from bank to bank, one after another down the valley
        if i > 0.0:
            for k, z in enumerate(self.st_z):
                u = np.clip((i * 1.6 - k / len(self.st_z)) / 0.35, 0.0, 1.0)
                if u <= 0:
                    continue
                cx = float(river_x(z))
                s = np.linspace(-1, 1, 40) * u
                arc = np.stack([cx + s * (RIVER_W / 2 + 0.8), 0.1 + 2.2 * (1 - s ** 2) * u, np.full(40, z)], 1)
                out.append(dict(pos=arc[:-1].astype(np.float32), pos2=arc[1:].astype(np.float32), size=0.07,
                                color=INCL_C * 1.6, alpha=0.8, kind="ribbon"))
                out.append(dict(pos=arc.astype(np.float32), size=0.6, color=INCL_C * 0.6, alpha=0.18, kind="soft"))
        # Respect: rings of light travel from each bank toward the other and meet midstream (listening both ways)
        if 0.0 < r and t < WORDS["Concession"][0] + 4.0:
            ph = (t * 0.45) % 1.0
            for z in self.rr_z:
                cx = float(river_x(z))
                for sgn in (-1.0, 1.0):
                    for q in (ph, (ph + 0.5) % 1.0):
                        x0 = cx + sgn * (RIVER_W / 2 + 6.0) * (1 - q)
                        ang = np.linspace(-1.2, 1.2, 30)
                        rad = 0.8 + 2.4 * q
                        arc = np.stack([x0 - sgn * rad * np.cos(ang) * 0.3, 0.05 + 0.0 * ang, z + rad * np.sin(ang)], 1)
                        out.append(dict(pos=arc.astype(np.float32), size=0.12, color=RESPECT_C * 2.0,
                                        alpha=np.full(30, 0.8 * r * math.sin(math.pi * q), np.float32), kind="soft",
                                        reflect=False))
        # the rain: cold silver, turned to warm gold by the Apology, stopped by the chorus
        rn = rain(t)
        if rn > 0.01:
            p = self.r.copy()
            p[:, 1] = (p[:, 1] - t * self.rv) % 14.0
            gold = (self.rgold < a).astype(np.float64)[:, None]
            col = COLD[None] * 1.2 * (1 - gold) + APOLOGY_C[None] * 1.6 * gold
            out.append(dict(pos=p.astype(np.float32), pos2=(p + np.array([0.02, 0.35, 0])).astype(np.float32),
                            size=0.014, color=col.astype(np.float32), alpha=0.45 * rn, alpha2=0.0, kind="ribbon",
                            reflect=False))
        # the Apology's own golden drops: they fall out of the words onto the stream
        f0 = WORDS["Apology"][0] + 1.5
        if f0 < t < f0 + 14.0:
            age = t - f0 - self.dt
            k = (age > 0) & (age < 3.0)
            if k.any():
                aa = age[k]
                p = self.d0[k] + np.stack([np.zeros(k.sum()), -9.0 * (aa / 3.0) ** 1.4, np.zeros(k.sum())], 1)
                p[:, 1] = np.maximum(p[:, 1], 0.05)
                out.append(dict(pos=p.astype(np.float32), size=0.12, color=APOLOGY_C * 1.8,
                                alpha=(1.0 - aa / 3.0 * 0.6).astype(np.float32), emit=1.6, kind="spark", twinkle=0.4))
        # the light opening in the clouds over the horizon (Apology, then dawn)
        g = 0.5 * a + dawn(t)
        if g > 0:
            out.append(dict(pos=np.array([[river_x(-140.0), 6.0, -140.0]], np.float32), size=90.0,
                            color=lin("#ffd9a8") * 0.6, alpha=np.array([0.35 * g + 0.3 * flare(t)], np.float32),
                            kind="soft"))
        return out


VALLEY = Valley()


def _setup(scene):
    scene.add("valley", VALLEY)


SHOTS = [
    (0.0, 50.0, (0.4, 3.2, 14.0), (-0.4, 3.6, 12.0), (0.0, 3.0, -40.0)),
    (50.0, 120.0, (-0.4, 3.6, 12.0), (0.5, 5.0, 10.0), (0.0, 2.0, -45.0)),
    (120.0, 170.0, (0.5, 5.0, 10.0), (-0.5, 6.5, 8.0), (0.0, 1.5, -50.0)),
    (170.0, TOTAL, (-0.5, 6.5, 8.0), (0.0, 9.0, 6.0), (0.0, 1.0, -60.0)),
]
CAMERA = Rig([dolly(p0, p1, a_, b_, look=lk, fov=46.0, focus="target", aperture=0.0, ease="smooth")
              for (a_, b_, p0, p1, lk) in SHOTS], blend=4.0, handheld=0.0)

_LOOK = dict(base="night", stars=0.0, milky=0.0, mist=0.3, hills=0.7, hill_height=0.7, dust=0.0, bokeh=0.0,
             mirror=0.8, mirror_min=0.5, ripple=0.6, water="#05070f")
P3D = dict(
    camera=CAMERA,
    world=dict(
        looks=dict(
            rain=dict(_LOOK, sky_top="#05081c", sky_mid="#121a3a", sky_hor="#2b3a5c", clouds=0.9, sun_int=0.0,
                      haze=0.6, haze_color="#2b3a5c", hill_color="#0b1024", ripple=0.75),
            opening=dict(_LOOK, sky_top="#0b1030", sky_mid="#2a3060", sky_hor="#8a7a90", clouds=0.6, sun_int=0.1,
                         sun_color="#ffd9a8", sun_el=-5.0, sun_az=180.0, haze=0.5, haze_color="#5a5a88",
                         hill_color="#141a33", ripple=0.45),
            still=dict(_LOOK, sky_top="#1c2050", sky_mid="#5a5a92", sky_hor="#c9a0b4", clouds=0.35, sun_int=0.2,
                       sun_color="#ffc8b0", sun_el=-3.0, sun_az=180.0, haze=0.45, haze_color="#9a88b0",
                       hill_color="#20213f", ripple=0.05, mirror=0.95),
            dawn=dict(_LOOK, sky_top="#2b2a5c", sky_mid="#7a6a9a", sky_hor="#f0b0a0", clouds=0.25, sun_int=0.4,
                      sun_color="#ffc08a", sun_el=-1.5, sun_az=180.0, haze=0.4, haze_color="#d0a0a8",
                      hill_color="#2b2a4a", ripple=0.08, mirror=0.95),
        ),
        look=[(0.0, "rain"), (WORDS["Apology"][0] + 2.0, "opening", 9.0), (WORDS["Respect"][0] + 1.0, "still", 6.0),
              (T["final"], "dawn", 10.0)],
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
