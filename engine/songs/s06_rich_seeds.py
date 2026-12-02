"""Song 06, Heavenly Mother Tells Us to Be Grains: "Seeds on the Wind", rich version (2026-12-02).

Owner request (Anthony, 2026-12-02): the full-song backdrops made that morning were too simple. "They need to really
reflect the words of mother's love, and they need to really match the song beats and sound with their movements and
effects." Keep the approved look (golden-hour field by still water, practice words rising like seeds), make it far
richer, act out the song's message, and let the whole music drive the picture. 1080p60 review first; no 4K yet.

Built on last night's film (engine/songs/s06_full_seeds.py, whose field, grain, sowing, pollen and seed words are
reused) plus the song's own audio-reactive layer (engine/songs/s06_react.py, data engine/songs/s06_music.json).

The story, section by section (times in seconds of the recording; the words themselves stay in Drive):
  0    Warmth before sending: the field breathes in the low sun; every piano note lets a mote of light rise.
  18   The sowing: one grain falls on the first sung line, a heart of light rises, the field grows outward.
  26.7 Mother and child: a mother lifts her child into her arms on the shore; their light warms the wheat.
  35.9 The dark world: the camera rises over the field to the far shore, grey and unlit; a beam of light falls.
  44.7 The world brightens: home by home, on the beats, the far shore's windows light, spreading outward.
  53.2 Refrain 1: people of light along the shore, the nine practice words rising like seeds, lanterns lifted on
       the light line, the field rising in waves on every bar; the loudest bar blooms the sun.
  69.3 Interlude: ember dusk, small lights on the water, a long breath of wind through the wheat.
  80.6 Concession: on the shore path a man steps aside and opens his hand, a woman passes first:
       "Please, after you." in Concession blue.
  88.7 Inclusiveness: the world hushes; a woman kneels in shame, another reaches down and lifts her up and stays
       with a hand on her shoulder: "It's okay. I understand." in Inclusiveness green.
  97.7 Living water: grains of the field ride streams of light over the water to the far shore, and the bare
       far shore grows a second field, ring by ring on the bars.
  104.9 The fragrance: rose-gold wind waves cross the field on every bar, pollen and petals of nine colours rise.
  115.3 Refrain 2: the people return and raise their lanterns, all nine words rise again, the sun blooms on the
       loudest bar and "The Words of Mother's Love" forms in the sky.
  134.8 The hold (15 s): calm warm evening; one grain falls again into the lake and its ring keeps spreading.

Music drives (every one measured, see s06_react.py): beats swell the wheat's glints and the water; bars send waves
through the field and pulse the people's lanterns; low drum hits drop rings on the lake; snare hits flash glints on
the water; cymbal hits glitter in the sun rays; piano and string attacks release motes from the wheat (their colour
from the note's brightness); the vocal line breathes the sun's glow; the loudness swell raises the sun, rays and
exposure; the build curve thickens the dust; section changes change look, camera and story.
"""
import sys

import numpy as np

import songs.s06_full_seeds as F
from songs.s06_full_seeds import *  # noqa: F401,F403  (the engine reads the base names: TOTAL, FPS, Song ...)
from songs.s06_react import Music

from p3d import brand as BR
from p3d.api import Mask, lin, show
from p3d.camera import Rig, dolly
from p3d.words import COLORS as PRACTICE, LABELS

T = F.T
sys.setrecursionlimit(max(sys.getrecursionlimit(), 6000))
TOTAL, NFRAMES, SONG_LEN = F.TOTAL, F.NFRAMES, F.SONG_LEN
LAND, SHORE_Z, WHEAT, GOLD, NINE = F.LAND, F.SHORE_Z, F.WHEAT, F.GOLD, F.NINE
_ss = F._ss

# ------------------------------------------------------------------------------------------ the film's sections
SECTIONS = [
    (0.0, "warmth"), (T["sing"], "sowing"), (T["v1_love"], "mother and child"), (T["v1_holy"], "dark world"),
    (T["v1_light"], "the world brightens"), (T["r1"], "refrain 1"), (T["inter"], "interlude"),
    (T["v2"], "concession"), (T["v2_pardon"], "inclusiveness"), (T["v2_living"], "living water"),
    (104.88, "fragrance"), (T["r2"], "refrain 2"), (T["peak"], "the title"), (SONG_LEN, "hold"),
]
S = {name: t for t, name in SECTIONS}
M = Music(sections=SECTIONS)
END = SONG_LEN - 0.2
HUSH = (S["inclusiveness"] + 0.4, S["living water"] - 0.3)     # the forgiveness: the world holds its breath


def _calm(t):
    """1 normally, low inside the hush and the hold: how much of the busy reaction is allowed."""
    h = _ss(HUSH[0] - 0.8, HUSH[0] + 0.6, t) * (1.0 - _ss(HUSH[1] - 0.6, HUSH[1] + 0.8, t))
    hold = _ss(SONG_LEN - 1.0, SONG_LEN + 3.0, t)
    return float(1.0 - 0.8 * h - 0.75 * hold)


def _h(k, salt):
    """Stable pseudo random 0..1 from an integer."""
    return float(np.random.default_rng(1000 * salt + int(k)).random())


# --------------------------------------------------------------------------- music into the field (reuses F)
def _level(t):
    """Brightness of the wheat's glints: loudness plus a beat swell (replaces last night's slow level)."""
    return float(np.clip(0.30 + 0.45 * M.env("swell", t) + 0.55 * M.beat(t) * _calm(t), 0.0, 1.25))


F.LEVEL = _level
REFRAIN_BARS = [b for b in M.downbeats if S["refrain 1"] - 0.1 <= b < S["interlude"] or
                S["refrain 2"] - 0.1 <= b < END]
FRAGRANCE_BARS = [b for b in M.downbeats if S["fragrance"] - 0.1 <= b < S["refrain 2"]]


class LivingField(F.Field):
    """Last night's wheat, now moved by the music: every beat nudges the wind, every refrain bar sends a wave of
    rising wheat outward from the middle, and every fragrance bar a rose-gold gust."""

    def __init__(self, *a, waves=(), **kw):
        super().__init__(*a, **kw)
        self.waves = np.asarray(waves, np.float64)

    def _tip(self, t, h, g):
        p = super()._tip(t, h, g)
        p[:, 0] += 0.05 * h * g * M.beat(t) * _calm(t)
        if len(self.waves):
            k = self.waves[(self.waves <= t) & (self.waves > t - 3.0)]
            lift = np.zeros(len(self.x))
            r = np.hypot(self.x, self.z + 10.0)
            for tb in k:
                front = 14.0 * (t - tb)
                lift += 0.22 * np.exp(-((r - front) / 2.6) ** 2) * np.exp(-(t - tb) * 0.8)
            p[:, 1] += lift * h * g
        return p


NEAR = LivingField(3400, 42.0, SHORE_Z, -30.0, (LAND[0], LAND[2]), F.T_LAND + 0.5, 17.0, seed=6,
                   gusts=[F._snap(T["inter"] + 4.0)] + FRAGRANCE_BARS, waves=REFRAIN_BARS)
SOW = F.Sowing(NEAR, M.bar(S["living water"] + 0.3), n=1600)     # the living water carries the grains over
FAR = F.Field(5200, 110.0, F.FAR_Z0, F.FAR_Z1, (0.0, F.FAR_Z0 - 4.0), 0.0, 0.0, seed=9, lift=SOW.landing, scale=2.0)
M.use("field: beat sway and glints", M.beats[M.beats < END])
M.use("field: refrain waves", REFRAIN_BARS)
M.use("field: fragrance gusts", FRAGRANCE_BARS)


# ------------------------------------------------------------------------------------------------ the water
class HitRings:
    """A ring of light on the lake for each low drum or timpani hit, at a place of its own between the camera
    and the shore; big hits make wider rings."""

    N = 220

    def __init__(self, t0, t1, gate=0.35):
        ts, ss, _ = M.hits("low_drum", t0, t1, gate)
        self.items = []
        for k, (t, s) in enumerate(zip(ts, ss)):
            x = -9.0 + 18.0 * _h(k, 1)
            z = SHORE_Z + 1.0 + 7.0 * _h(k, 2) ** 1.4
            self.items.append((float(t), x, z, 0.8 + 2.2 * float(min(s, 1.2)), float(min(s, 1.2))))
        M.use("lake: rings on low drum hits", ts)
        self.ang = np.linspace(0.0, 2.0 * np.pi, self.N, endpoint=False)

    def sample(self, t):
        out = []
        c = _calm(t)
        for t0, x, z, reach, s in self.items:
            age = t - t0
            if age < 0.0 or age > 2.4:
                continue
            r = 0.1 + reach * (1.0 - np.exp(-age * 1.6))
            pos = np.stack([x + r * np.cos(self.ang), np.full(self.N, 0.02), z + 0.55 * r * np.sin(self.ang)], 1)
            keep = pos[:, 2] > SHORE_Z + 0.25
            g = float(np.exp(-age * 1.5)) * (0.4 + 0.6 * s) * (0.35 + 0.65 * c)
            out.append(dict(pos=pos[keep], size=0.035, color=lin(WHEAT) * 1.8, alpha=g, kind="spark", emit=1.8,
                            reflect=False))
        return out or None


class WaterGlints:
    """Snare and clap hits: a scatter of bright glints flashes on the water, as if the sun caught the ripples."""

    def __init__(self, t0, t1, n=70):
        self.ts, self.ss, _ = M.hits("snare", t0, t1, 0.3)
        M.use("lake: glints on snare hits", self.ts)
        self.n = n

    def sample(self, t):
        i1 = np.searchsorted(self.ts, t + 1e-6)
        i0 = np.searchsorted(self.ts, t - 0.6)
        out = []
        c = _calm(t)
        for k in range(i0, i1):
            age = t - self.ts[k]
            rng = np.random.default_rng(7000 + k)
            cx, cz = rng.uniform(-8, 8), rng.uniform(SHORE_Z + 0.6, 7.0)
            p = np.stack([cx + rng.normal(0, 1.6, self.n), np.full(self.n, 0.02), cz + rng.normal(0, 0.8, self.n)], 1)
            a = float(np.exp(-age / 0.16)) * float(min(self.ss[k], 1.0)) * c
            out.append(dict(pos=p, size=0.03, color=lin("#fff1cf") * 2.2, alpha=a * (0.5 + 0.5 * rng.random(self.n)),
                            kind="spark", emit=2.6, twinkle=0.6, reflect=False))
        return out or None


# ------------------------------------------------------------------------------------------------- the air
class NoteMotes:
    """Piano and string attacks: each one lets a few motes of light rise from the wheat heads and drift on the
    wind. Low notes give deep amber motes, high notes pale gold."""

    def __init__(self, field, t0, t1, per=5, life=4.5):
        self.f, self.life = field, life
        ts, ss, bs = M.hits("tonal", t0, t1, 0.0)
        M.use("air: motes on piano and string attacks", ts)
        lo, mid, hi = lin("#E8692A"), lin(WHEAT), lin("#fff4dc")
        T0, P, C, A = [], [], [], []
        for k, (t, s, b) in enumerate(zip(ts, ss, bs)):
            rng = np.random.default_rng(300 + k)
            n = per + int(4 * min(s, 1.0))
            for j in range(n):
                T0.append(t)
                P.append((rng.uniform(-14, 14), rng.uniform(-16.0, -6.0), rng.random() * 6.28))
                col = lo * (1 - b) + mid * b if b < 0.5 else mid * (2 - 2 * b) + hi * (2 * b - 1)
                C.append(col)
                A.append(0.5 + 0.5 * min(s, 1.0))
        self.t0 = np.array(T0)
        self.p = np.array(P)
        self.c = np.array(C)
        self.a = np.array(A)

    def sample(self, t):
        age = t - self.t0
        live = (age >= 0.0) & (age < self.life)
        if not live.any():
            return None
        i = np.nonzero(live)[0]
        a = age[i]
        x, z, ph = self.p[i, 0], self.p[i, 1], self.p[i, 2]
        g = self.f._grow(t)
        base_h = 0.6 + 0.6 * np.interp(x, [-14, 14], [0.3, 0.7])
        pos = np.stack([x + 0.35 * a + 0.25 * np.sin(1.7 * a + ph), base_h + 0.75 * a + 0.1 * np.sin(2.3 * a + ph),
                        z + 0.1 * np.sin(1.1 * a + ph)], 1)
        al = self.a[i] * (a >= 0.0) * (1.0 - _ss(self.life - 1.6, self.life, a)) * float(np.mean(g) > 0.05 or t < F.T_LAND)
        fl = 1.0 + 2.5 * np.exp(-a / 0.25)
        return dict(pos=pos, size=0.05, color=self.c[i] * (1.4 * fl)[:, None], alpha=al, kind="spark", emit=2.0,
                    twinkle=0.5, backlight=1.0)


class RayGlitter:
    """Cymbal and shaker hits: a cloud of glitter flashes in the sun's rays above the field."""

    def __init__(self, t0, t1, n=160):
        self.ts, self.ss, _ = M.hits("cymbal", t0, t1, 0.2)
        M.use("air: glitter in the rays on cymbal hits", self.ts)
        self.n = n

    def sample(self, t):
        i1 = np.searchsorted(self.ts, t + 1e-6)
        i0 = np.searchsorted(self.ts, t - 1.2)
        out = []
        c = _calm(t)
        for k in range(i0, i1):
            age = t - self.ts[k]
            rng = np.random.default_rng(9000 + k)
            p = np.stack([rng.normal(-3.0, 7.0, self.n), rng.uniform(3.0, 9.0, self.n), rng.uniform(-30, -14, self.n)], 1)
            p[:, 1] -= 0.25 * age
            a = float(np.exp(-age / 0.45)) * float(min(self.ss[k], 1.0)) * c
            out.append(dict(pos=p, size=0.05, color=lin("#fff0c8") * 1.8, alpha=a * rng.random(self.n), kind="spark",
                            emit=2.0, twinkle=0.9, backlight=1.0, reflect=False))
        return out or None


class BuildDust:
    """Golden dust that thickens as the music builds and on the loudest bars, drifting through the light."""

    def __init__(self, n=1400):
        rng = np.random.default_rng(44)
        self.p = np.stack([rng.uniform(-22, 22, n), rng.uniform(0.4, 8.0, n), rng.uniform(-24, 4, n)], 1)
        self.ph = rng.random(n) * 6.28
        self.th = rng.random(n)

    def sample(self, t):
        amt = float(np.clip(0.15 + 0.7 * M.env("build", t) + 0.5 * M.env("high", t) * 0.6, 0.0, 1.0)) * _calm(t)
        keep = self.th < amt
        if not keep.any():
            return None
        p = self.p[keep].copy()
        ph = self.ph[keep]
        p[:, 0] += 0.25 * np.sin(0.21 * t + ph) + 0.15 * t % 1.0 * 0.0
        p[:, 1] += 0.18 * np.sin(0.33 * t + 2 * ph)
        return dict(pos=p, size=0.03, color=lin("#ffe6b0") * (0.9 + 0.8 * M.beat(t)), alpha=0.55, kind="soft",
                    backlight=1.0, twinkle=0.4)


# -------------------------------------------------------------------------------------- the dark world (far shore)
class FarHomes:
    """The far shore's homes in the dark world: windows unlit until the beam arrives, then lit one cluster on each
    beat from the middle outward until the whole far shore glows; they pulse gently on the bars afterwards."""

    def __init__(self, n=700):
        rng = np.random.default_rng(66)
        x = rng.normal(0.0, 32.0, n)
        x = np.clip(x, -95, 95)
        z = rng.uniform(F.FAR_Z0 - 18.0, F.FAR_Z0 - 2.0, n)
        y = 0.6 + 1.6 * rng.random(n) ** 2
        self.p = np.stack([x, y, z], 1)
        beats = M.beats[(M.beats >= S["the world brightens"] - 0.1) & (M.beats < S["refrain 1"] + 1.0)]
        M.use("far shore: homes light on the beats", beats)
        order = np.argsort(np.abs(x) + 6.0 * rng.random(n))
        self.on = np.empty(n)
        groups = np.array_split(order, len(beats))
        for b, g in zip(beats, groups):
            self.on[g] = b
        self.col = np.where(rng.random(n)[:, None] < 0.75, lin("#ffc070"), lin("#ffe2a8"))

    def sample(self, t):
        if t < S["dark world"] - 1.0:
            return None
        age = t - self.on
        lit = age >= 0.0
        if not lit.any():
            return None
        i = np.nonzero(lit)[0]
        a = age[i]
        fl = 1.0 + 4.0 * np.exp(-a / 0.25)
        pulse = 1.0 + 0.35 * M.down(t) * _calm(t)
        far_fade = 1.0 - 0.5 * _ss(S["living water"] + 4.0, S["fragrance"] + 4.0, t)
        return dict(pos=self.p[i], size=0.9, color=self.col[i] * (fl * pulse * far_fade)[:, None], alpha=1.0,
                    kind="soft", emit=1.6)


class Beam:
    """The single beam of light that falls across the dark far shore when the second verse of light reaches it."""

    def __init__(self, t0, t1, n=2600):
        rng = np.random.default_rng(12)
        self.t0, self.t1 = t0, t1
        top, bot = np.array([-40.0, 55.0, -170.0]), np.array([0.0, 0.0, F.FAR_Z0 - 8.0])
        u = rng.random(n)
        side = np.cross(bot - top, [0, 0, 1.0])
        side /= np.linalg.norm(side)
        w = (1.5 + 7.0 * u)[:, None] * rng.normal(0, 0.5, (n, 1))
        self.p = top + (bot - top) * u[:, None] + w * side + rng.normal(0, 0.6, (n, 3))
        self.u = u

    def sample(self, t):
        if t < self.t0 or t > self.t1:
            return None
        g = _ss(self.t0, self.t0 + 1.6, t) * (1.0 - _ss(self.t1 - 3.0, self.t1, t))
        v = 0.55 + 0.45 * M.env("stem_vocals", t)
        return dict(pos=self.p, size=0.6, color=lin("#ffdca0") * 0.45 * v, alpha=g * (0.4 + 0.6 * self.u),
                    kind="soft", reflect=True)


# ----------------------------------------------------------------------------------- the living water
class Streams:
    """Living water: on each bar, streams of light run from the field's far edge over
    the water to the far shore, carrying the light that makes the second field grow."""

    def __init__(self, t0, t1, per=10, n=420):
        self.bars = [b for b in M.downbeats if t0 - 0.1 <= b < t1]
        M.use("living water: streams on the bars", self.bars)
        self.per, self.n = per, n

    def sample(self, t):
        out = []
        for k, b in enumerate(self.bars):
            age = t - b
            if age < 0.0 or age > 4.5:
                continue
            for j in range(self.per):
                rng = np.random.default_rng(500 + 10 * k + j)
                x0 = rng.uniform(-30, 30)
                x1 = x0 * 2.2 + rng.uniform(-10, 10)
                s = np.linspace(0.0, 1.0, self.n)
                head = min(age / 3.0, 1.0)
                tail = max((age - 1.4) / 3.0, 0.0)
                m = (s <= head) & (s >= tail)
                if not m.any():
                    continue
                ss = s[m]
                pos = np.stack([x0 + (x1 - x0) * ss + 1.5 * np.sin(6.0 * ss + j), np.full(len(ss), 0.04),
                                -31.0 + (F.FAR_Z0 + 31.0) * ss], 1)
                a = (1.0 - (head - ss) / max(head - tail, 1e-3) * 0.7) * (1.0 - _ss(3.6, 4.5, age))
                out.append(dict(pos=pos, size=0.3, color=lin(WHEAT) * 1.6, alpha=a, kind="soft", emit=1.6,
                                reflect=False))
        return out or None


# ------------------------------------------------------------------------------- the people with lanterns
def _crowd_places(n, seed, xs=(3.6, 15.0), z=(-3.7, -4.5)):
    rng = np.random.default_rng(seed)
    side = np.where(np.arange(n) % 2 == 0, -1.0, 1.0)
    x = side * rng.uniform(*xs, n)
    zz = rng.uniform(z[1], z[0], n)
    return [(float(a), float(b)) for a, b in zip(x, zz)]


# ------------------------------------------------------------------------------------------------ the hold
class LastGrain:
    """After the music: one ripe grain loosens and falls into the lake where the first fell; one slow ring."""

    def __init__(self, t_fall):
        self.t = t_fall
        self.p0 = np.array([0.9, 1.15, SHORE_Z - 0.6])
        self.p1 = np.array([0.6, 0.0, SHORE_Z + 1.4])

    def sample(self, t):
        t0 = self.t - 3.0
        if t < t0:
            return None
        out = []
        if t < self.t:
            u = _ss(t0, self.t, t)
            p = self.p0 + (self.p1 - self.p0) * u
            p[0] += 0.15 * np.sin(2.0 * t) * (1 - u)
            out.append(dict(pos=p[None], size=0.07, color=lin(WHEAT) * 2.4, alpha=_ss(t0, t0 + 0.8, t), kind="spark",
                            emit=3.0))
        age = t - self.t
        if age >= 0.0:
            ang = np.linspace(0, 2 * np.pi, 360, endpoint=False)
            for j, d in enumerate((0.0, 1.6, 3.2)):
                a2 = age - d
                if a2 < 0:
                    continue
                r = 0.1 + 0.55 * a2
                pos = np.stack([self.p1[0] + r * np.cos(ang), np.full(360, 0.02), self.p1[2] + 0.6 * r * np.sin(ang)], 1)
                keep = pos[:, 2] > SHORE_Z + 0.2
                out.append(dict(pos=pos[keep], size=0.04, color=lin(WHEAT) * 1.6, alpha=float(np.exp(-a2 / 6.0)),
                                kind="spark", emit=1.6, reflect=False))
        return out or None


# ----------------------------------------------------------------------------------- times of the two words
CON_AT = (1.3, SHORE_Z + 0.55)        # the shore path where the man steps aside
INC_AT = (-1.2, SHORE_Z + 0.55)       # where one woman lifts the other
T_CON = M.bar(S["concession"] + 0.4)          # the act begins on a bar
T_INC = M.nearest("beat", S["inclusiveness"] + 0.6)
CON_WORD = dict(t_in=T_CON + 0.2, t_read0=T_CON + 2.2, t_read1=T_CON + 6.4, t_out=T_CON + 7.6)
INC_WORD = dict(t_in=T_INC + 0.8, t_read0=T_INC + 2.6, t_read1=T_INC + 7.4, t_out=S["living water"] - 0.2)
M.use("story: the acts begin on the music", [T_CON, T_INC])

# seed words: one practice word on each bar of the refrains (refrain 2 also), placed in the middle third, behind
# the people (who stand to the sides)
_XS = [-5.5, 4.0, -1.0, 6.0, -6.5, 1.5, 5.0, -3.5, 7.0]
_ZS = [-11.0, -12.5, -10.0, -13.5, -13.0, -10.5, -11.5, -12.0, -12.8]
WAVE1 = [(LABELS[k], b, _XS[k], _ZS[k]) for k, b in enumerate(M.bars(T["r1"], 9))]
_XS2 = [5.0, -4.5, 1.0, -7.0, 6.5, -2.0, 7.5, -5.5, 2.5]
WAVE2 = [(LABELS[k], b, _XS2[k], _ZS[(k + 4) % 9]) for k, b in enumerate(M.bars(T["r2"], 9))]
M.use("words: a practice word on each refrain bar", [w[1] for w in WAVE1 + WAVE2])

# ------------------------------------------------------------------------------------------------- the camera
_B = 2.6
_c = S
CAMERA = Rig([
    # warmth: a slow push over the water toward the field
    dolly((-2.4, 2.9, 11.5), (-0.8, 2.3, 7.6), 0.0, _c["sowing"], look=((0.0, 2.0, LAND[2]), (0.0, 1.7, LAND[2])),
          fov=42.0, aperture=0.0, blend=0.0),
    # the sowing: low and close on the grain
    dolly((-0.8, 2.3, 7.6), (0.0, 1.8, 5.2), _c["sowing"], _c["mother and child"],
          look=((0.0, 1.7, LAND[2]), (0.0, 1.2, LAND[2])), fov=42.0, aperture=0.012, blend=_B),
    # the mother and child, a gentle arc
    dolly((-0.4, 1.55, 2.6), (-1.6, 1.5, 2.2), _c["mother and child"], _c["dark world"],
          look=((-2.6, 1.15, SHORE_Z), (-2.6, 1.25, SHORE_Z)), fov=40.0, aperture=0.014, blend=_B),
    # the dark world: the crane rises over the field to the far shore
    dolly((-1.0, 3.0, 4.0), (0.0, 15.0, 14.0), _c["dark world"], _c["the world brightens"],
          look=((-1.5, 1.4, -8.0), (0.0, 0.0, -80.0)), fov=42.0, aperture=0.0, blend=_B),
    # the world brightens: a high glide along the shore
    dolly((0.0, 15.0, 14.0), (8.0, 9.0, 13.0), _c["the world brightens"], _c["refrain 1"],
          look=((0.0, 0.0, -80.0), (0.0, 1.0, -40.0)), fov=42.0, aperture=0.0, blend=_B),
    # refrain 1: down to the people and the words, then wider for "all the world"
    dolly((6.0, 5.0, 15.0), (1.2, 3.4, 13.4), _c["refrain 1"], T["r1_light"],
          look=((0.0, 2.2, -10.0), (0.2, 2.4, -11.0)), fov=42.0, aperture=0.008, blend=_B),
    dolly((1.2, 3.4, 13.4), (-2.0, 5.5, 19.0), T["r1_light"], _c["interlude"],
          look=((0.2, 2.4, -11.0), (0.0, 3.0, -22.0)), fov=42.0, aperture=0.0, blend=_B),
    # interlude: low over the water, slow lateral glide
    dolly((-7.0, 1.7, 10.0), (-1.0, 1.55, 6.5), _c["interlude"], _c["concession"],
          look=((-1.5, 1.4, -6.0), (0.5, 1.5, -5.0)), fov=42.0, aperture=0.012, blend=_B),
    # concession: medium shot of the path; room above for the words
    dolly((2.3, 1.65, 1.7), (1.8, 1.65, 1.2), _c["concession"], _c["inclusiveness"],
          look=((1.3, 1.8, SHORE_Z), (1.3, 1.8, SHORE_Z)), fov=42.0, aperture=0.012, blend=_B),
    # inclusiveness: the hush, a slow push in
    dolly((-1.0, 1.45, 1.5), (-1.1, 1.4, 0.9), _c["inclusiveness"], _c["living water"],
          look=((-1.2, 1.65, SHORE_Z), (-1.2, 1.6, SHORE_Z)), fov=42.0, aperture=0.012, blend=_B),
    # living water: the crane over the field to the lake behind it and the far shore
    dolly((0.0, 7.5, 12.0), (0.0, 13.0, 6.0), _c["living water"], _c["fragrance"],
          look=((0.0, 0.5, -30.0), (0.0, 0.0, -60.0)), fov=42.0, aperture=0.0, blend=_B),
    # fragrance: a low glide across the field top
    dolly((-8.0, 3.0, 9.0), (6.0, 2.6, 7.0), _c["fragrance"], _c["refrain 2"],
          look=((-2.0, 1.6, -14.0), (2.0, 1.6, -14.0)), fov=42.0, aperture=0.008, blend=_B),
    # refrain 2: wide, rising
    dolly((2.0, 3.0, 12.5), (0.0, 3.4, 11.0), _c["refrain 2"], _c["the title"],
          look=((0.3, 1.9, -12.0), (0.0, 2.6, -11.0)), fov=42.0, aperture=0.008, blend=_B),
    dolly((0.0, 3.4, 11.0), (0.0, 3.4, 10.4), _c["the title"], SONG_LEN,
          look=((0.0, 2.6, -11.0), (0.0, 2.6, -11.0)), fov=42.0, aperture=0.008, blend=_B),
    dolly((0.0, 3.4, 10.4), (0.5, 3.5, 9.8), SONG_LEN, TOTAL, look=((0.0, 2.6, -11.0), (0.2, 2.6, -11.0)),
          fov=42.0, aperture=0.008, blend=_B),
], blend=1.0, handheld=0.03)

HEART_RISE = BR.HeartForm((LAND[0], 1.6, LAND[2]), size=0.8, face="camera", camera=CAMERA, n=110, scatter=0.8,
                          start=np.tile(np.array(LAND) + [0.0, 0.05, 0.0], (110, 1)),
                          t0=F.T_LAND + 0.15, t1=F.T_LAND + 1.6, hold=1.8, release=1.4, then="up", color=WHEAT,
                          point=0.04, bright=1.4)
PETALS_FRAGRANCE = BR.Hearts("petal", n=46, center=(0.0, 2.4, -11.0), box=(30.0, 3.8, 12.0), size=(0.16, 0.28),
                             colors=NINE, drift=(0.7, 0.18, 0.0), sway=0.3, paint=1.0, t0=S["fragrance"],
                             t1=S["refrain 2"] + 1.0, fade=1.6, seed=12)
PETALS_END = BR.Hearts("petal", n=36, center=(0.0, 2.6, -11.0), box=(30.0, 4.0, 12.0), size=(0.16, 0.28),
                       colors=NINE, drift=(0.6, 0.16, 0.0), sway=0.3, paint=1.0, t0=T["r2"], t1=TOTAL + 5.0,
                       fade=2.0, seed=13)

MASK_PEOPLE = None   # the look's dark silhouette: the people read against the bright wheat
GOLD_PEOPLE = dict(color="#f2b865", color2="#ffe9c4", look=["rim", dict(name="glitter", bright=1.3)], bright=1.35)


def _view(at, cam_pos):
    return float(np.degrees(np.arctan2(cam_pos[0] - at[0], cam_pos[1] - at[1])))


class _BigCache(dict):
    """The actor's frame cache, kept far larger than its usual 64 entries (it evicts beyond 64 + 6000)."""

    def __len__(self):
        return max(dict.__len__(self) - 6000, 0)


class _Warm:
    """Two bodies that hold each other (a child in arms, a hand on a shoulder) look at each other a moment earlier
    every frame (the living hands). From a cold start in the middle of a scene that chain runs all the way back to
    the start of the contact. This evaluates the pair in time order on the same 2/30 s grid first, so each step finds
    the one before it cached: the same frames, without the deep recursion."""

    def __init__(self, bodies, t0, t1, step=2.0 / 30.0):
        self.b, self.t0, self.t1, self.step = bodies, t0, t1, step
        for b in bodies:
            b.actor._cache = _BigCache()

    def sample(self, t):
        if t < self.t0 or t > self.t1:
            return None
        k = int((t - self.t0) / self.step)
        for j in range(k, 0, -1):
            tt = t - j * self.step
            for b in self.b:
                b.actor.frame(tt)
                b.actor.frame(tt, gest=False)
        return None


def _setup(scene):
    from p3d import acting, pairs
    from p3d.crowd import Crowd
    from p3d.words import Word

    scene.add("earth", F.Earth([(SHORE_Z, -31.0), (F.FAR_Z0, F.FAR_Z1 - 30.0)]), reflect=False,
              depth_of_field=False, mask=Mask("sky", sky="flat", color="#8c6a3a", grow=0.05, soft=6.0))
    scene.add("grain", F.Grain())
    scene.add("ground ring", F.Rings([(F.T_LAND, (LAND[0], LAND[2]), 3.4, 1.0, 2.6)],
                                     keep=lambda p: p[:, 2] < SHORE_Z + 0.2))
    scene.add("near field", NEAR)
    scene.add("far field", FAR)
    scene.add("sowing", SOW)
    scene.add("far homes", FarHomes())
    scene.add("beam", Beam(S["dark world"] + 1.2, S["refrain 1"] - 1.0))
    scene.add("streams", Streams(S["living water"], S["fragrance"] + 2.0))
    living = [(b, (x, SHORE_Z + 0.5), 30.0, 1.0, 7.0) for b, x in zip(M.bars(T["v2_living"], 3), (0.0, -10.0, 9.0))]
    scene.add("lake rings", F.Rings(living, keep=lambda p: p[:, 2] > SHORE_Z + 0.3))
    scene.add("hit rings", HitRings(0.0, END))
    scene.add("glints", WaterGlints(0.0, END))
    scene.add("motes", NoteMotes(NEAR, 0.0, END))
    scene.add("glitter", RayGlitter(0.0, END))
    scene.add("dust", BuildDust())
    scene.add("pollen", F.Pollen(M.bar(S["fragrance"]), S["refrain 2"] + 2.0, n=1300))
    scene.add("heart rise", HEART_RISE)
    scene.add("petals fragrance", PETALS_FRAGRANCE)
    scene.add("petals end", PETALS_END)
    scene.add("words 1", F.SeedWords(NEAR, WAVE1))
    scene.add("words 2", F.SeedWords(NEAR, WAVE2))
    scene.add("last grain", LastGrain(SONG_LEN + 2.0))

    # a mother lifts her child into her arms on the shore
    mom_at = (-2.6, SHORE_Z + 0.6)
    t_lift = M.bar(T["v1_love"] + 1.5)
    M.use("story: the lift on a bar", [t_lift])
    show_mc = (S["mother and child"] - 0.6, S["dark world"] + 2.5)
    a, c = pairs.child_into_arms(t_lift, at=mom_at, facing=_view(mom_at, (-1.0, 2.4)),
                                 adult=dict(shape="woman", points=70000, show=show_mc, **GOLD_PEOPLE),
                                 child=dict(shape="child", points=40000, show=show_mc, **GOLD_PEOPLE),
                                 lift=1.2, until=show_mc[1])
    scene.add("warm mother", _Warm((a, c), t_lift - 1.0, show_mc[1]))
    a.add(scene, "mother", mask=MASK_PEOPLE)
    c.add(scene, "child", mask=MASK_PEOPLE)

    # the refrains: people of light with lanterns along the shore, lifting their lights on the music
    for name, t0, t1, seed in (("crowd 1", S["refrain 1"] - 0.3, S["interlude"] + 4.0, 3),
                               ("crowd 2", S["refrain 2"] - 0.3, TOTAL + 1.0, 4)):
        places = _crowd_places(22, seed)
        lift = M.bar(T["r1_light"] if seed == 3 else T["r2_deliver"])
        M.use("story: lanterns lifted on a bar", [lift])
        cr = Crowd(n=len(places), places=places, facing=lambda x, z: _view((x, z), (0.0, 13.0)),
                   kinds=("light",), start=dict(t=t0, center=(0.0, -6.0), speed=9.0), act=dict(t=lift, dur=1.2),
                   until=t1, fade=0.8, flash=0.4, light="#ffd58a", points=4200,
                   color=GOLD_PEOPLE["color"], color2=GOLD_PEOPLE["color2"], bright=2.4, size=1.3, lamp=(0.16, 1.6))
        scene.add(name, cr)

    # Concession: on the narrow shore path a man steps aside and opens his hand; a woman passes first
    con = acting.perform("Concession", T_CON, T_CON + 6.2, at=CON_AT, view=_view(CON_AT, (2.0, 1.4)),
                         variant="pass", style=dict(points=80000, **GOLD_PEOPLE), pre=1.4, post=1.0, seed=5.0)
    for i, ps in enumerate(con):
        ps.add(scene, "concession_%d" % i, mask=MASK_PEOPLE)
    # Inclusiveness: one woman kneels in shame, another reaches down, lifts her up and keeps a hand on her
    inc_show = (S["inclusiveness"] - 0.4, S["living water"] + 1.0)
    ha, hb = pairs.helped_up(T_INC + 2.2, at=INC_AT, facing=_view(INC_AT, (-1.0, 1.2)) + 90.0,
                             a=dict(shape="woman", points=80000, show=inc_show, **GOLD_PEOPLE),
                             b=dict(shape="woman", points=80000, show=inc_show, height=1.6, **GOLD_PEOPLE),
                             rise=2.0, reach=1.2)
    scene.add("warm forgiveness", _Warm((ha, hb), T_INC + 0.8, inc_show[1]))
    ha.add(scene, "forgiver", mask=MASK_PEOPLE)
    hb.add(scene, "forgiven", mask=MASK_PEOPLE)

    # the two words of this song, in their exact campaign colours, upper middle, never over the people
    scene.add("word concession", Word(expr="Concession", pos=(CON_AT[0] + 0.1, 2.95, CON_AT[1] - 0.6), width=3.0,
                                      face="camera", camera=CAMERA, arrive="flock", leave="wind", pill=True,
                                      **CON_WORD))
    scene.add("word inclusiveness", Word(expr="Inclusiveness", pos=(INC_AT[0], 2.9, INC_AT[1] - 0.6), width=3.4,
                                         face="camera", camera=CAMERA, arrive="gather", leave="rise", pill=True,
                                         water=0.0, **INC_WORD))


# ------------------------------------------------------------------------------------------------ the world
def _track(keys):
    ts = np.array([k[0] for k in keys])
    vs = np.array([k[1] for k in keys])
    return lambda t: float(np.interp(t, ts, vs))


_SUN = _track([(0, 0.72), (S["dark world"], 0.62), (S["the world brightens"] + 2, 0.92), (S["interlude"] + 2, 0.66),
               (S["concession"], 0.7), (S["inclusiveness"] + 1, 0.5), (S["living water"], 0.85), (S["refrain 2"], 0.9),
               (SONG_LEN, 0.85), (TOTAL, 0.72)])
_RAYS = _track([(0, 0.32), (S["the world brightens"], 0.55), (S["interlude"], 0.35), (S["inclusiveness"], 0.25),
                (S["living water"], 0.5), (S["refrain 2"], 0.6), (SONG_LEN, 0.5), (TOTAL, 0.35)])
_EXPO = _track([(0, 0.82), (S["dark world"], 0.78), (S["the world brightens"] + 3, 0.86), (S["interlude"] + 2, 0.8),
                (S["inclusiveness"] + 1.5, 0.74), (S["living water"] + 1, 0.84), (S["refrain 2"], 0.87),
                (SONG_LEN, 0.86), (TOTAL, 0.84)])
SECTION_BARS = [M.bar(t) for t, _ in SECTIONS[1:-1]]
M.use("world: a bloom of light on each section change", SECTION_BARS)
M.use("world: sun swells on the loudest bars", [T["peak"], M.bar(64.0)])


def _bloom(t):
    """A short soft bloom at each section change (the scenes join through light, never a hard cut) and big ones
    on the two climaxes."""
    v = 0.0
    for b in SECTION_BARS:
        v = max(v, 0.06 * np.exp(-max(t - b, 0) / 0.5) * (t >= b - 0.02))
    for b, k in ((M.bar(64.0), 0.14), (T["peak"], 0.2)):
        if t >= b - 0.02:
            v = max(v, k * np.exp(-(t - b) / 1.2))
    return v


def sun_int(t):
    return _SUN(t) * (0.88 + 0.22 * M.env("swell", t)) + 0.6 * _bloom(t)


def sun_glow(t):
    return 0.42 + 0.22 * M.env("stem_vocals", t) * _calm(t) + 0.08 * M.down(t)


def rays(t):
    return _RAYS(t) * (0.8 + 0.4 * M.env("swell", t)) + 0.15 * M.down(t) * _calm(t)


def exposure(t):
    return _EXPO(t) * (1.0 + 0.035 * M.beat(t) * _calm(t) + _bloom(t))


def ripple(t):
    return 0.22 + 0.22 * M.env("low", t) * _calm(t) + 0.15 * M.hit("low_drum", t, 0.3)


def dust(t):
    return 0.22 + 0.3 * M.env("build", t) + 0.15 * M.env("high", t)


def floats(t):
    return 0.8 * _ss(S["interlude"] - 1.0, S["interlude"] + 2.0, t) * (1.0 - _ss(S["concession"], S["concession"] + 3, t))


def lanterns(t):
    a = _ss(T["r1_light"], T["r1_light"] + 3.0, t) * (1.0 - _ss(S["concession"] - 3.0, S["concession"], t))
    b = _ss(T["r2_deliver"], T["r2_deliver"] + 3.0, t)
    return 0.7 * max(a, b) * (0.85 + 0.3 * M.down(t))


_GH = F._GH
_LOOKS = dict(F._LOOKS)
_LOOKS["darkworld"] = dict(_GH, sky_top="#22406e", sky_mid="#6a7898", sky_hor="#d8925a", hill_color="#3a2e2a",
                           haze_color="#9a6a52", sun_el=4.0, clouds=0.42)
_LOOKS["ember"] = dict(_GH, sky_top="#3a2a44", sky_mid="#8a5a5e", sky_hor="#e8692a", sun_el=2.5,
                       sun_color="#ffb070", haze_color="#c86a44", hill_color="#4a3448", water="#2a2238")
_LOOKS["hush"] = dict(_GH, sky_top="#2a3e6e", sky_mid="#8a88a8", sky_hor="#e9a066", sun_el=3.2, clouds=0.4,
                      haze_color="#c89070")
P3D = dict(
    camera=CAMERA,
    world=dict(looks=_LOOKS, arch=None, keep_hue=0.6, sun_int=sun_int, sun_glow=sun_glow, rays=rays,
               exposure=exposure, ripple=ripple, dust=dust, floats=floats, lanterns=lanterns, look=[
                   (0.0, "goldenhour"), (S["dark world"] + 0.5, "darkworld", 4.0),
                   (S["the world brightens"], "radiant", 7.0), (S["interlude"], "ember", 5.0),
                   (S["concession"], "goldenhour", 4.0), (S["inclusiveness"], "hush", 3.0),
                   (S["living water"], "radiant", 4.0), (S["fragrance"], "deepgold", 5.0),
                   (S["refrain 2"], "glory", 6.0), (SONG_LEN + 1.0, "deepgold", 8.0)]),
    setup=_setup,
)


def sync_report():
    """Builds the scene's music data (without graphics) and returns the events-per-minute report."""
    HitRings(0.0, END), WaterGlints(0.0, END), NoteMotes(NEAR, 0.0, END), RayGlitter(0.0, END), FarHomes()
    Streams(S["living water"], S["fragrance"] + 2.0)
    return M.report(0.0, SONG_LEN)
