"""Song 06, Heavenly Mother Tells Us to Be Grains: "The Wilderness That Learned to Bloom" (approved fresh design,
project-docs/concert-bible/songs/s06.md, 2026-12-02). The full song at 1080p60 for review; no 4K yet.

A dry morning valley of cracked clay. A grain of light falls into the central crack and breaks open; its roots of
light run outward through the cracks ring by ring and become living water; the valley greens; its rivers carry the
nine colours; the light rises as a coloured mist into a column that reaches the sky, and (shared bookends) the
Earth and the emblem. Concession: two streams meet at a narrow gap between two stones and one waits and lets the
other pass first. Inclusiveness: a split stone in the stream is filled with water, moss and gold until it is whole.
No people. The music as a whole drives it (one idea: the water finding its way): the beat pulses light along the
roots, the bars push the front of light outward, loudness and voice raise the sun, mist and camera, sections change
the scene, and the big effects are kept for the real moments (the grain on the first sung line, the sun clearing the
ridge on refrain 1's loudest bar, Concession, the hush of forgiveness, the surge of every river at the 127 s peak).

Times are seconds of the recording (Drive "Heavenly Mother Tells us to be Grains.m4a", 134.85 s) from the cloud Music
sync (numbers in engine/songs/s06_music.json); a 15 s calm hold follows. No lyric text is stored here.
"""
import numpy as np

import songs.s03_original as _base

SONG_LEN = 134.847
HOLD = 15.0
_base.TOTAL = round((SONG_LEN + HOLD) * 60.0) / 60.0
_base.NFRAMES = int(round(_base.TOTAL * _base.FPS))
_base.MUSIC_END = SONG_LEN - 0.3
_base.SONG_END = SONG_LEN
_base.FADE = _base.Track([(0.0, 0.0), (0.6, 1.0), (_base.TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (_base.TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.CREDIT["t_in"], _base.CREDIT["t_full"] = 1e9, 1e9 + 1.0
_base.WAVES = []
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import lin, show  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from p3d.words import COLORS, LABELS  # noqa: E402
from songs.s06_react import Music  # noqa: E402

TOTAL, NFRAMES = _base.TOTAL, _base.NFRAMES
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.0
NINE = [COLORS[k] for k in LABELS]
CLAY, CLAY_HI, CLAY_LO, CLAY_WET = "#c49a78", "#e2c3a2", "#9b7458", "#7d6150"
GREEN, GREEN2, WATER, GOLD = "#9ccb7a", "#6fa65a", "#9fe0f0", "#ffe2a0"
C0 = np.array([0.0, 0.0, -7.0])          # where the grain falls: the centre of the crack network


def _ss(a, b, x):
    u = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------------------------------------ the music
SEC = dict(intro=9.0, sing=18.0, grain=21.46, love=26.68, dark=35.86, bright=44.7, r1=53.16, r1peak=64.8,
           inter=69.3, con=80.6, inc=88.7, living=97.72, scent=104.88, r2=115.32, peak=127.02, end=SONG_LEN)
SECTIONS = [(0.0, "title"), (SEC["intro"], "dry valley"), (SEC["sing"], "the grain"), (SEC["love"], "two roots"),
            (SEC["dark"], "shadow"), (SEC["bright"], "morning"), (SEC["r1"], "refrain 1"), (SEC["inter"], "interlude"),
            (SEC["con"], "concession"), (SEC["inc"], "inclusiveness"), (SEC["living"], "living water"),
            (SEC["scent"], "fragrance"), (SEC["r2"], "refrain 2"), (SEC["peak"], "ending"), (SEC["end"], "hold")]
M = Music(sections=SECTIONS)
SEC["r1peak"] = M.bar(64.0)
T_BREAK = M.nearest("beat", SEC["grain"])


def _reading(t):
    """0..1 while one of the two expressions is on screen (set once the word times are known)."""
    v = 0.0
    for t0, t1 in READ:
        v = max(v, float(_ss(t0 - 0.8, t0, t) * (1 - _ss(t1, t1 + 0.8, t))))
    return v


READ = []


def _hush(t):
    """0..1: the forgiveness hush and the hold, where the valley goes still."""
    a = _ss(SEC["inc"] + 0.2, SEC["inc"] + 1.5, t) * (1 - _ss(SEC["living"] - 1.0, SEC["living"] + 0.5, t))
    return float(max(a, _ss(SEC["end"] - 1.0, SEC["end"] + 3.0, t)))


# the front of light: how far (metres along the cracks from the centre) the roots have filled. It steps forward on
# the bars from the grain's breaking, slowly in the verses and fast in the refrains, and covers the far valley with
# the living water.
_BARS = [b for b in M.downbeats if b >= T_BREAK]


def _front_keys():
    keys = [(T_BREAK - 0.01, 0.0)]
    r = 0.0
    for b in _BARS:
        if b < SEC["r1"]:
            r += 0.9
        elif b < SEC["inter"]:
            r += 1.6
        elif b < SEC["living"]:
            r += 0.15
        elif b < SEC["r2"]:
            r += 3.2
        else:
            r += 2.0
        keys.append((b + 0.9, r))
    return np.array(keys)


FRONT = _front_keys()


def front(t):
    """Front of the roots' light; each bar's step eases in over 0.9 s after the bar."""
    ts, rs = FRONT[:, 0], FRONT[:, 1]
    k = np.searchsorted(ts, t) - 1
    if k < 0:
        return 0.0
    if k >= len(ts) - 1:
        return float(rs[-1])
    u = float(np.clip((t - (ts[k + 1] - 0.9)) / 0.9, 0, 1))
    u = u * u * (3 - 2 * u)
    return float(rs[k] + (rs[k + 1] - rs[k]) * u)


M.use("front of light steps on each bar", _BARS)
M.use("light pulses along the roots on each beat", M.beats[M.beats >= T_BREAK])


# ------------------------------------------------------------------------------------------------ the ground
class Ground:
    """The valley floor: warm clay painted in its true colour, darker and softer where the water has reached."""

    def __init__(self):
        xs, zs, ss = [], [], []
        z = 8.0
        while z > -1500.0:
            step = 0.22 + 0.035 * max(-z, 0.0)
            half = 34.0 + 1.6 * max(-z, 0.0)
            x = -half
            while x < half:
                xs.append(x + 0.4 * step * np.sin(13.0 * x + 7.0 * z))
                zs.append(z)
                ss.append(step * 2.5)
                x += step
            z -= step
        self.pos = np.stack([np.array(xs), np.zeros(len(xs)), np.array(zs)], 1)
        self.size = np.array(ss)
        r = np.random.default_rng(2).random(len(xs))[:, None]
        self.dry = show(CLAY) * (0.96 + 0.08 * r)
        self.wet = show(CLAY_WET) * (0.96 + 0.08 * r)
        self.d = np.hypot(self.pos[:, 0] - C0[0], self.pos[:, 2] - C0[2])

    def sample(self, t):
        w = _ss(SEC["living"] - 2.0, SEC["scent"] + 4.0, t)
        reach = front(t) * 0.9 * w
        k = (_ss(-2.0, 2.0, reach - self.d) * w)[:, None]
        return dict(pos=self.pos, size=self.size, color=self.dry * (1 - k) + self.wet * k, alpha=1.0, kind="disc",
                    paint=1.0, paint_light=0.0, reflect=False, dof=0)


class ClayGrain:
    """Flecks of lighter and darker clay near the camera."""

    def __init__(self, n=45000):
        rng = np.random.default_rng(3)
        z = -np.abs(rng.exponential(16.0, n)) + 7.0
        x = rng.uniform(-1.0, 1.0, n) * (20.0 + 0.9 * np.abs(z))
        self.p = np.stack([x, np.full(n, 0.05), z], 1)
        self.c = np.where(rng.random(n)[:, None] < 0.5, show(CLAY_HI), show(CLAY_LO))
        self.s = (0.025 + 0.02 * rng.random(n) + 0.003 * np.abs(z))

    def sample(self, t):
        return dict(pos=self.p, size=self.s, color=self.c, alpha=0.5, kind="disc", paint=1.0, paint_light=0.1,
                    reflect=False)


# ------------------------------------------------------------------------------------------------ the cracks
def _cracks(center, seed, n_roots, length, depth, d0=0.0):
    rng = np.random.default_rng(seed)
    a, b, d, root = [], [], [], []

    def grow(p, ang, ln, dist, level, rid):
        if level > depth or ln < 0.15:
            return
        steps = int(4 + 3 * rng.random())
        for _ in range(steps):
            ang += rng.normal(0, 0.35)
            q = p + ln / steps * np.array([np.cos(ang), 0.0, np.sin(ang)])
            a.append(p.copy())
            b.append(q.copy())
            d.append(dist)
            root.append(rid)
            dist += ln / steps
            p = q
        for s in (-1, 1):
            if rng.random() < 0.75:
                grow(p, ang + s * (0.5 + 0.5 * rng.random()), ln * (0.62 + 0.2 * rng.random()), dist, level + 1, rid)

    c = np.array([center[0], 0.07, center[2]])
    for k in range(n_roots):
        grow(c, 2 * np.pi * k / n_roots + rng.normal(0, 0.2), length * (1 + 0.5 * rng.random()), d0, 0,
             (seed * 7 + k) % 9)
    return np.array(a), np.array(b), np.array(d), np.array(root)


def _network():
    parts = [_cracks(C0, 11, 7, 7.0, 7)]
    rng = np.random.default_rng(40)
    for i in range(14):                         # the wider valley: networks further out, reached later
        ang = 2 * np.pi * i / 14 + rng.normal(0, 0.15)
        r = 18.0 + 14.0 * rng.random()
        cen = C0 + np.array([r * np.cos(ang), 0.0, 1.4 * r * np.sin(ang)])
        parts.append(_cracks(cen, 100 + i, 5, 6.0, 6, d0=r * 0.95))
    return [np.concatenate(x) for x in zip(*parts)]


CA, CB, CD, CR = _network()
CCOL = np.array([lin(NINE[r]) for r in CR])


class Cracks:
    """Dark cracks in the clay; behind the front, roots of light that pulse outward on the beat, gold at first,
    then each root in one of the nine colours (refrain 1 on), then living water (blue-white with its colour)."""

    def sample(self, t):
        out = [dict(pos=CA, pos2=CB, size=0.07, color=show("#4a3020"), alpha=1.0, kind="line", paint=1.0,
                    paint_light=0.0, reflect=False)]
        f = front(t)
        lit = CD < f
        if not lit.any():
            return out
        a, b, d = CA[lit], CB[lit], CD[lit]
        edge = np.clip((f - d) / 1.2, 0.0, 1.0)
        beat = M.beat(t) * (1 - _hush(t))
        # a pulse of light travelling outward along every root from each beat
        bt = M.beats[M.beats <= t]
        ph = (t - bt[-1]) if len(bt) else 9.0
        pulse = np.exp(-((d - 7.0 * ph) / 1.4) ** 2) * (ph < 2.5)
        gain = 1.0 + 0.8 * pulse + 0.3 * beat
        colour = _ss(SEC["r1"] - 1.0, SEC["r1"] + 2.0, t)
        water = _ss(SEC["living"] - 1.0, SEC["living"] + 2.0, t)
        col = (lin(GOLD)[None] * (1 - colour) + CCOL[lit] * colour)
        surge = 0.0
        if t >= SEC["peak"] - 0.02:                    # the peak: every river surges from the centre outward
            surge = np.exp(-((d - 30.0 * (t - SEC["peak"])) / 3.0) ** 2) * np.exp(-(t - SEC["peak"]) / 2.5)
        w = 0.06 + 0.1 * water
        quiet = (1.0 - 0.65 * _reading(t)) * (1.0 - 0.5 * _ss(T_LOGO[0], T_CARD[1], t))   # step back for words, card
        out.append(dict(pos=a, pos2=b, size=w, color=col * (1.4 * gain + 2.5 * surge)[:, None], alpha=edge * 0.85 * quiet,
                        kind="line", emit=1.8, reflect=False))
        if water > 0:
            out.append(dict(pos=a, pos2=b, size=0.03, color=lin(WATER)[None] * (1.6 + 1.5 * np.atleast_1d(surge) * np.ones(len(d)))[:, None],
                            alpha=edge * water * quiet,
                            kind="line", emit=2.0, reflect=False))
        tip = (d > f - 0.8) & (d <= f)                 # the glowing tips where the light is finding its way
        if tip.any():
            out.append(dict(pos=b[tip], size=0.12, color=lin("#fff6d8") * 2.5, alpha=1.0, kind="spark", emit=2.6,
                            reflect=False))
        return out


# ------------------------------------------------------------------------------------------ the dew (intro)
class Dew:
    """Dew on the clay at morning: tiny sparks along the cracks and on the ground that glint with the piano,
    born out of the title card's falling stars."""

    def __init__(self, n=3500):
        rng = np.random.default_rng(8)
        k = rng.integers(0, len(CA), n)
        p = CA[k] + (CB[k] - CA[k]) * rng.random(n)[:, None]
        p[:, 0] += rng.normal(0, 0.4, n)
        p[:, 2] += rng.normal(0, 0.4, n)
        p[:, 1] = 0.08
        self.p, self.seed = p, rng.random(n)
        self.fall = 4.0 + 5.0 * rng.random(n)          # each one lands at its own time during the title card

    def sample(self, t):
        if t > SEC["living"] + 2.0:
            return None
        g = 1.0 - _ss(SEC["bright"] + 4.0, SEC["r1"] + 4.0, t) * 0.7
        land = _ss(self.fall - 1.5, self.fall, t)
        pos = self.p.copy()
        pos[:, 1] += (1 - land) * 6.0
        k = 0.8 + 0.8 * M.env("high", t) + 1.2 * M.hit("tonal", t, 0.5)
        return dict(pos=pos, size=0.035, color=lin("#fffaf0") * k, alpha=g * (0.3 + 0.7 * land), kind="spark",
                    emit=1.6, twinkle=0.8, seed=self.seed, backlight=1.0, reflect=False)


# ------------------------------------------------------------------------------------------ the grain
class Grain:
    """The grain of light drifts down to the central crack and breaks open on the first sung line."""

    def sample(self, t):
        t0 = SEC["sing"] - 1.0
        if t < t0 or t > T_BREAK + 4.0:
            return None
        out = []
        if t < T_BREAK:
            u = float(_ss(t0, T_BREAK, t))
            p = C0 + np.array([0.6 * (1 - u) * np.sin(1.3 * t), 0.08 + 6.0 * (1 - u) ** 1.3, 0.0])
            trail = np.array([p + [0.0, 0.07 * k, 0.0] for k in range(1, 20)])
            out += [dict(pos=p[None], size=0.12, color=lin(GOLD) * 3.0, alpha=1.0, kind="spark", emit=4.0),
                    dict(pos=p[None], size=1.0, color=lin(GOLD) * 0.8, alpha=0.4, kind="soft"),
                    dict(pos=trail, size=0.04, color=lin(GOLD) * 1.5, alpha=np.linspace(0.7, 0.0, 19), kind="soft")]
        else:
            age = t - T_BREAK
            k = np.exp(-age * 1.2)
            out.append(dict(pos=(C0 + [0, 0.1, 0])[None], size=0.3 + 2.5 * (1 - k), color=lin(GOLD) * 4.0 * k,
                            alpha=k, kind="soft", emit=2.0))
            rng = np.random.default_rng(1)
            v = rng.normal(0, 1, (300, 3))
            v[:, 1] = np.abs(v[:, 1]) * 1.6
            p = C0 + v * (1.6 * (1 - np.exp(-age * 2.0)))
            p[:, 1] -= 0.6 * age * age
            out.append(dict(pos=p, size=0.05, color=lin(GOLD) * 2.0, alpha=k * (p[:, 1] > 0), kind="spark", emit=2.0))
        return out


# ------------------------------------------------------------------------------------------ the green
class Shoots:
    """New green: a pair of leaves where two roots meet (the love scene), then small shoots and tiny buds along
    the lit roots, unfurling behind the front of light; no flower field (that is Song 5's)."""

    def __init__(self, n=60000):
        rng = np.random.default_rng(5)
        k = rng.integers(0, len(CA), n)
        p = CA[k] + (CB[k] - CA[k]) * rng.random(n)[:, None]
        s = 0.25 + 0.06 * np.minimum(CD[k], 20.0)
        p[:, 0] += rng.normal(0, 1, n) * s
        p[:, 2] += rng.normal(0, 1, n) * s
        p[:, 1] = 0.065
        self.p, self.d = p, CD[k] + 0.6 + 1.5 * rng.random(n)
        self.c = np.where(rng.random(n)[:, None] < 0.5, show(GREEN), show(GREEN2))
        self.h = 0.05 + 0.18 * rng.random(n)
        self.bud = rng.random(n) < 0.06
        self.bc = np.array([show(NINE[i]) for i in rng.integers(0, 9, n)])

    def sample(self, t):
        start = SEC["bright"]
        if t < start:
            return None
        f = front(t) * _ss(start, start + 6.0, t)
        g = _ss(0.0, 2.0, f - self.d)
        on = g > 0.01
        if not on.any():
            return None
        p = self.p[on]
        gg = g[on]
        top = p + np.stack([np.zeros(len(p)), self.h[on] * gg, np.zeros(len(p))], 1)
        sway = 0.02 * np.sin(1.3 * t + 3.0 * p[:, 0]) * (1 + 2.0 * M.env("swell", t))
        top[:, 0] += sway
        out = [dict(pos=p, size=0.22 * gg, color=self.c[on], alpha=0.9, kind="disc", paint=1.0, paint_light=0.15,
                    reflect=False, dof=0.3),
               dict(pos=p, pos2=top, size=0.012, color=self.c[on], alpha=0.9, kind="line", paint=1.0,
                    paint_light=0.15, reflect=False)]
        b = self.bud[on] & (gg > 0.9) & (t > SEC["r1"])
        if b.any():
            out.append(dict(pos=top[b], size=0.06, color=self.bc[on][b], alpha=1.0, kind="disc", paint=1.0,
                            paint_light=0.4, reflect=False))
        return out


class FirstLeaves:
    """Two roots reach toward each other from opposite sides and meet; where they touch, a shoot opens two leaves."""

    def __init__(self):
        self.at = C0 + np.array([2.2, 0.07, 1.6])
        self.t_meet = M.bar(SEC["love"] + 3.0)
        M.use("the two roots meet on a bar", [self.t_meet])

    def sample(self, t):
        t0 = SEC["love"] - 0.5
        if t < t0:
            return None
        out = []
        u = float(_ss(t0, self.t_meet, t))
        for s in (-1, 1):
            start = self.at + np.array([2.6 * s, 0.0, -0.4 * s])
            n = 60
            q = np.linspace(0, 1, n) * u
            pts = start[None] + (self.at - start)[None] * q[:, None]
            pts[:, 2] += 0.25 * np.sin(np.pi * q) * s
            out.append(dict(pos=pts[:-1], pos2=pts[1:], size=0.07, color=lin(GOLD) * 2.0, alpha=0.95, kind="line",
                            emit=2.0, reflect=False))
        if t >= self.t_meet:
            age = t - self.t_meet
            k = np.exp(-age * 1.5)
            out.append(dict(pos=(self.at + [0, 0.15, 0])[None], size=0.6 + 1.5 * (1 - k), color=lin(GOLD) * 3 * k,
                            alpha=k, kind="soft"))
            g = float(_ss(0.0, 2.5, age))
            stem = np.linspace(0, 0.45 * g, 30)
            sp = self.at[None] + np.stack([0.02 * np.sin(6 * stem), stem, np.zeros(30)], 1)
            out.append(dict(pos=sp[:-1], pos2=sp[1:], size=0.025, color=show(GREEN2), alpha=1.0, kind="line",
                            paint=1.0, paint_light=0.3, reflect=False))
            th = np.linspace(0, 1, 120)
            for s in (-1, 1):
                ang = np.radians(35 + 10 * np.sin(1.1 * t))
                L = 0.32 * g
                x = th * L
                w = 0.09 * g * np.sin(np.pi * th)
                for side in (-1, 1):
                    lx = s * (x * np.cos(ang)) + side * w * np.sin(ang) * 0.3
                    ly = x * np.sin(ang) + side * w
                    leaf = sp[-1][None] + np.stack([lx, ly, 0.3 * side * w], 1)
                    out.append(dict(pos=leaf, size=0.035, color=show(GREEN), alpha=1.0, kind="disc", paint=1.0,
                                    paint_light=0.3, reflect=False))
            out.append(dict(pos=sp[-1][None], size=0.5, color=lin(GOLD) * 0.9, alpha=0.5 * g, kind="soft"))
        return out


# ------------------------------------------------------------------------------------- Concession: the gap
GAP = C0 + np.array([-3.6, 0.0, 2.6])            # the narrow gap between two stones, near the camera's path
T_CON = M.bar(SEC["con"] + 0.2)
T_CON_GO = M.bar(T_CON + 3.0)                     # the waiting stream follows, on a later bar
M.use("Concession: the second stream goes on a bar", [T_CON, T_CON_GO])


def _stone(center, rx, ry, rz, n, seed, split=None):
    rng = np.random.default_rng(seed)
    v = rng.normal(0, 1, (n, 3))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    v *= (0.85 + 0.15 * rng.random(n))[:, None]
    p = v * np.array([rx, ry, rz])
    p[:, 1] = np.abs(p[:, 1])
    side = np.sign(p[:, 0]) if split is not None else np.zeros(n)
    tone = rng.random(n)[:, None]
    return center + p, side, show("#8d8a86") * (0.75 + 0.35 * tone)


class Stones:
    """The two stones of the narrow gap (Concession) and the split boulder (Inclusiveness)."""

    def __init__(self):
        self.a = _stone(GAP + [-0.75, 0, 0], 0.55, 0.5, 0.6, 9000, 1)
        self.b = _stone(GAP + [0.75, 0, 0], 0.6, 0.45, 0.55, 9000, 2)
        self.boulder = _stone(BOULDER, 0.9, 0.8, 0.8, 16000, 3, split=True)

    def sample(self, t):
        out = []
        if SEC["inter"] - 2 < t < SEC["inc"] + 1.5:
            for p, _s, c in (self.a, self.b):
                out.append(dict(pos=p, size=0.1, color=c, alpha=1.0, kind="disc", paint=1.0, paint_light=0.0,
                                reflect=False, dof=0, fog=0))
        if SEC["con"] < t < SEC["living"] + 6.0:
            p, side, c = self.boulder
            close = float(_ss(T_INC + 0.8, T_INC + 5.5, t))
            q = p.copy()
            q[:, 0] += side * 0.12 * (1 - close)
            out.append(dict(pos=q, size=0.1, color=c, alpha=1.0, kind="disc", paint=1.0, paint_light=0.0,
                            reflect=False, dof=0, fog=0))
        return out


class Streams:
    """Two streams of light flow toward the gap from left and right. The right one arrives first, slows, pools and
    waits; the left one passes through first; then the waiting one follows. The two then run on together."""

    def __init__(self, n=900):
        rng = np.random.default_rng(13)
        self.u0 = rng.random(n)
        self.j = rng.normal(0, 1, (n, 2))

    def _path(self, side, u):
        start = GAP + np.array([side * 7.0, 0.0, -5.0])
        mid = GAP + np.array([side * 2.0, 0.0, -1.5])
        p = (1 - u)[:, None] ** 2 * start + 2 * ((1 - u) * u)[:, None] * mid + (u ** 2)[:, None] * GAP
        return p

    def sample(self, t):
        if t < SEC["inter"] - 1.0 or t > SEC["inc"] + 1.0:
            return None
        out = []
        speed = 0.22
        for side, t_go, col in ((-1, T_CON - 2.0, lin(WATER)), (1, T_CON_GO, lin("#bfe8f5"))):
            u = (self.u0 + speed * (t - (SEC["inter"] - 1.0))) % 1.4
            if side == 1:
                # the waiting stream: piles up just before the gap until it is its turn
                hold = 0.86
                u = np.where(t < t_go, np.minimum(u, hold - 0.25 * self.u0 * (u > hold)), u)
            vis = u < 1.0
            p = self._path(side, np.clip(u[vis], 0, 1))
            p[:, 0] += 0.08 * self.j[vis, 0]
            p[:, 2] += 0.08 * self.j[vis, 1]
            p[:, 1] = 0.09
            a = _ss(SEC["inter"] - 1.0, SEC["inter"] + 1.0, t) * (1 - _ss(SEC["inc"] - 0.5, SEC["inc"] + 1.0, t))
            out.append(dict(pos=p, size=0.05, color=col * 1.1, alpha=a * 0.8, kind="spark", emit=1.3, reflect=False))
            # beyond the gap: the passed water runs on
            ok = (u > 1.0) & (u < 1.4) & ((side == -1) | (t >= t_go))
            if ok.any():
                v = (u[ok] - 1.0) / 0.4
                q = GAP[None] + np.stack([0.15 * side + 0.3 * np.sin(3 * v), np.full(ok.sum(), 0.09), 4.5 * v], 1)
                out.append(dict(pos=q, size=0.05, color=col * 1.1, alpha=a * (1 - v) * 0.8, kind="spark", emit=1.3,
                                reflect=False))
        if T_CON - 1.0 < t < T_CON_GO + 1.0:      # the pool of the waiting stream, glowing softly
            g = float(_ss(T_CON - 1.0, T_CON + 0.5, t) * (1 - _ss(T_CON_GO, T_CON_GO + 1.0, t)))
            pool = GAP + np.array([1.1, 0.06, -0.9])
            out.append(dict(pos=pool[None], size=1.2, color=lin(COLORS["Concession"]) * 0.9, alpha=0.55 * g,
                            kind="soft", reflect=False))
        return out


# ----------------------------------------------------------------------------- Inclusiveness: the mended stone
BOULDER = C0 + np.array([3.2, 0.0, 3.4])
T_INC = M.nearest("beat", SEC["inc"] + 0.6)
READ += [(T_CON - 0.6, T_CON + 7.0), (T_INC + 0.6, SEC["living"] - 0.2)]


class Mending:
    """Water fills the boulder's split, moss and gold creep along the seam until the stone is whole and shining."""

    def __init__(self, n=1600):
        rng = np.random.default_rng(17)
        y = rng.random(n) * 0.78
        z = rng.uniform(-0.75, 0.75, n) * np.sqrt(np.clip(1 - (y / 0.8) ** 2, 0, 1))
        self.seam = BOULDER + np.stack([np.zeros(n), y, z], 1)
        self.order = y
        m = 2400
        a = rng.random(m) * 2 * np.pi
        r = rng.random(m)
        self.moss = BOULDER + np.stack([0.15 * np.cos(a) * r, 0.03 + 0.3 * rng.random(m), 0.8 * np.sin(a) * r], 1)
        self.moss_y = self.moss[:, 1]

    def sample(self, t):
        if t < T_INC or t > SEC["living"] + 6.0:
            return None
        u = float(_ss(T_INC + 0.6, T_INC + 5.5, t))
        lit = self.order < 0.8 * u
        out = []
        if lit.any():
            out.append(dict(pos=self.seam[lit] + [0.0, 0.0, 0.0], size=0.035, color=lin(GOLD) * 2.6, alpha=1.0,
                            kind="spark", emit=2.4, reflect=False))
            out.append(dict(pos=self.seam[lit][::6], size=0.25, color=lin(COLORS["Inclusiveness"]) * 0.6, alpha=0.4,
                            kind="soft", reflect=False))
        mo = self.moss_y < 0.35 * u
        if mo.any():
            out.append(dict(pos=self.moss[mo] + [0.42, 0, 0], size=0.05, color=show(GREEN2), alpha=1.0, kind="disc",
                            paint=1.0, paint_light=0.3, reflect=False))
            out.append(dict(pos=self.moss[mo] - [0.42, 0, 0], size=0.05, color=show(GREEN2), alpha=1.0, kind="disc",
                            paint=1.0, paint_light=0.3, reflect=False))
        whole = float(_ss(T_INC + 5.0, T_INC + 6.5, t) * (1 - _ss(SEC["living"] + 2, SEC["living"] + 6, t)))
        if whole > 0:
            out.append(dict(pos=(BOULDER + [0, 0.6, 0])[None], size=2.2, color=lin(GOLD) * 0.35, alpha=0.4 * whole,
                            kind="soft", reflect=False))
        return out


# ------------------------------------------------------------------------------------- the fragrance, column
class Fragrance:
    """The water's light rises as a fine coloured mist carried up the valley in waves on the bars (fragrance),
    gathers into a turning column in refrain 2 and rises to the sky at the peak, then up into the Earth."""

    def __init__(self, n=5200):
        rng = np.random.default_rng(9)
        k = rng.integers(0, len(CA), n)
        self.base = CA[k] + (CB[k] - CA[k]) * rng.random(n)[:, None]
        self.base[:, 1] = 0.1
        self.d = CD[k]
        self.c = CCOL[k]
        self.t0 = rng.random(n) * 6.0
        self.a = rng.random(n) * 2 * np.pi
        self.u = rng.random(n)
        self.bars = [b for b in M.downbeats if SEC["scent"] - 0.1 <= b < SEC["r2"]]
        M.use("fragrance waves on the bars", self.bars)

    def sample(self, t):
        if t < SEC["scent"] - 0.5:
            return None
        out = []
        col = (1 - _ss(SEC["r2"], SEC["r2"] + 4.0, t))
        if col > 0.01:
            age = (t - SEC["scent"] + self.t0) % 6.0
            p = self.base.copy()
            p[:, 0] += 0.8 * age + 0.3 * np.sin(1.3 * age + self.a)
            p[:, 1] += 0.6 * age
            wave = 0.0
            for b in self.bars:
                if b <= t < b + 2.5:
                    wave = max(wave, np.exp(-(t - b) / 0.8))
            a = _ss(0, 0.6, age) * (1 - _ss(4.5, 6.0, age)) * (self.d < front(t)) * col
            out.append(dict(pos=p, size=0.06, color=self.c * (1.1 + 1.2 * wave), alpha=a * 0.9, kind="spark",
                            emit=1.6, twinkle=0.5, reflect=False))
        g = _ss(SEC["r2"], SEC["r2"] + 4.0, t)
        if g > 0.01:
            up = _ss(SEC["peak"] - 2.0, SEC["peak"] + 1.0, t)
            gather = _ss(SEC["peak"] + 2.0, SEC["end"] - 1.0, t)
            h = 4.0 + 18.0 * up
            y = 0.3 + h * self.u ** 1.2
            r = (0.5 + 3.0 * self.u) * (1 - 0.7 * gather) + 7.0 * (1 - self.u) * (1 - up) * 0.5
            ang = self.a + 2.5 * self.u + 0.6 * t
            cen = C0 + np.array([0.0, 0.0, 0.0])
            p = np.stack([cen[0] + r * np.cos(ang), y, cen[2] + r * np.sin(ang)], 1)
            k = 1.0 + 0.8 * M.env("swell", t) + 1.5 * M.hit("down", t, 0.8) * (1 - _hush(t))
            fade = 1.0 - _ss(T_WORLD + 1.0, T_LOGO[0], t)        # gathered into the Earth
            out.append(dict(pos=p, size=0.07, color=self.c * k, alpha=0.85 * g * fade, kind="spark",
                            emit=1.8, twinkle=0.4, reflect=False))
        return out


# ------------------------------------------------------------------------------------------------ the words
def _words(scene, camera):
    from p3d.words import Word
    con = dict(t_in=T_CON - 0.6, t_read0=T_CON + 1.4, t_read1=T_CON + 5.6, t_out=T_CON + 7.0)
    inc = dict(t_in=T_INC + 0.6, t_read0=T_INC + 2.4, t_read1=T_INC + 7.4, t_out=SEC["living"] - 0.2)
    scene.add("word concession", Word(expr="Concession", pos=tuple(GAP + [0.0, 1.05, -0.9]), width=2.8, bright=1.5, halo=1.4, tint=0.6, reflect=False,
                                      face="camera", camera=camera, arrive="reveal", leave="wind", pill=True, **con))
    scene.add("word inclusiveness", Word(expr="Inclusiveness", pos=tuple(BOULDER + [0.0, 1.15, -0.9]), width=3.0, bright=1.5, halo=1.4, tint=0.6, reflect=False,
                                         face="camera", camera=camera, arrive="gather", leave="rise", pill=True,
                                         water=0.0, **inc))
    return con, inc


# ------------------------------------------------------------------------------------------------- camera
def _cam_keys():
    """Every section is one eased move (never still), starting and landing on the music's bars."""
    b = M.bar
    K = [
        # title card to the dry valley: high and wide, sinking toward the ground
        ((0.0, 5.0, 14.0), (0.5, 2.6, 8.0), 0.0, b(SEC["sing"]), (0.0, 3.5, -14.0), (0.0, 1.4, -10.0), 0.0),
        # the grain: a push-in low to the centre crack
        ((0.5, 2.6, 8.0), (0.6, 1.3, -1.0), b(SEC["sing"]), SEC["love"], (0.0, 1.4, -10.0), (0.0, 0.2, -7.0), 0.01),
        # two roots meet: a slow side move
        ((1.0, 1.1, -1.6), (3.4, 1.2, -1.2), SEC["love"], SEC["dark"], (2.2, 0.25, -5.4), (2.2, 0.3, -5.4), 0.012),
        # shadow: crane up and back to reveal the valley
        ((3.4, 1.2, -1.2), (0.0, 9.0, 14.0), SEC["dark"], SEC["bright"], (2.2, 0.3, -5.4), (0.0, 0.0, -14.0), 0.0),
        # morning: a slow glide sideways, high
        ((0.0, 9.0, 14.0), (-7.0, 7.0, 10.0), SEC["bright"], SEC["r1"], (0.0, 0.0, -14.0), (0.0, 0.0, -10.0), 0.0),
        # refrain 1: a sweeping arc over the rings of light
        ((-7.0, 7.0, 10.0), (9.0, 6.0, 6.0), SEC["r1"], SEC["inter"], (0.0, 0.0, -10.0), (0.0, 0.0, -9.0), 0.0),
        # interlude: low drift with the mist toward the gap
        ((7.0, 2.5, 6.0), (-1.0, 1.5, 3.4), SEC["inter"], SEC["con"], (-2.0, 0.6, -6.0), (-3.6, 0.6, -4.4), 0.01),
        # Concession: close slow side move at the gap
        ((-2.4, 1.4, 0.8), (-4.8, 1.45, 0.9), SEC["con"], SEC["inc"], (-3.6, 1.0, -4.4), (-3.6, 1.0, -4.4), 0.012),
        # Inclusiveness: a slow push to the stone
        ((4.6, 1.4, 1.8), (3.9, 1.3, 1.0), SEC["inc"], SEC["living"], (3.2, 1.0, -3.6), (3.2, 1.0, -3.6), 0.012),
        # living water: a long glide down a channel and up
        ((4.6, 1.3, 1.2), (-3.0, 6.0, 16.0), SEC["living"], SEC["scent"], (3.2, 0.5, -3.6), (0.0, 0.0, -18.0), 0.0),
        # fragrance: a rise with the coloured mist
        ((-3.0, 6.0, 16.0), (6.0, 8.0, 14.0), SEC["scent"], SEC["r2"], (0.0, 0.0, -18.0), (0.0, 3.0, -10.0), 0.0),
        # refrain 2: high circling move around the column
        ((6.0, 8.0, 14.0), (-3.0, 10.0, 17.0), SEC["r2"], SEC["peak"] - 1.0, (0.0, 3.0, -10.0), (0.0, 9.0, -30.0), 0.0),
        # ending: a slow, level drift while the light gathers into the Earth and the emblem forms
        ((-3.0, 10.0, 17.0), (-1.2, 10.4, 15.6), SEC["peak"] - 1.0, SEC["end"], (0.0, 9.0, -30.0), (0.0, 9.6, -30.0),
         0.0),
        ((-1.2, 10.4, 15.6), (-0.6, 10.5, 15.0), SEC["end"], TOTAL, (0.0, 9.6, -30.0), (0.0, 9.8, -30.0), 0.0),
    ]
    return K


CAMERA = Rig([dolly(p0, p1, t0, t1, look=(l0, l1), fov=48.0, aperture=ap, blend=0.0 if i == 0 else 2.4)
              for i, (p0, p1, t0, t1, l0, l1, ap) in enumerate(_cam_keys())], blend=1.0, handheld=0.03)


# ------------------------------------------------------------------------------------------------- the world
def _track(keys):
    ts = np.array([k[0] for k in keys])
    vs = np.array([k[1] for k in keys])
    return lambda t: float(np.interp(t, ts, vs))


_SUN = _track([(0, 0.3), (SEC["intro"], 0.55), (SEC["dark"], 0.45), (SEC["bright"], 0.6), (SEC["r1peak"] - 0.1, 0.62),
               (SEC["r1peak"] + 1.0, 0.85), (SEC["inc"], 0.7), (SEC["inc"] + 1.5, 0.55), (SEC["living"], 0.8),
               (SEC["r2"], 0.85), (TOTAL, 0.75)])
_EL = _track([(0, 6.0), (SEC["dark"], 7.0), (SEC["bright"], 9.0), (SEC["r1peak"], 12.0), (SEC["living"], 16.0),
              (TOTAL, 22.0)])
_EXPO = _track([(0, 0.62), (SEC["intro"], 0.72), (SEC["dark"] + 1, 0.62), (SEC["bright"] + 3, 0.72),
                (SEC["r1peak"], 0.74), (SEC["inc"] + 1.5, 0.66), (SEC["living"] + 1, 0.74), (TOTAL, 0.74)])
_MIST = _track([(0, 0.6), (SEC["sing"], 0.45), (SEC["bright"], 0.35), (SEC["r1"], 0.2), (SEC["inter"] + 1, 0.55),
                (SEC["con"], 0.3), (SEC["living"], 0.2), (SEC["scent"], 0.3), (TOTAL, 0.2)])


def _bloom(t):
    v = 0.0
    for b, k, d in ((T_BREAK, 0.12, 0.8), (SEC["r1peak"], 0.16, 1.4), (SEC["peak"], 0.2, 1.6)):
        if t >= b - 0.02:
            v = max(v, k * np.exp(-(t - b) / d))
    return v


M.use("big moments: grain, sun over the ridge, peak", [T_BREAK, SEC["r1peak"], SEC["peak"]])


def sun_int(t):
    return _SUN(t) * (0.85 + 0.3 * M.env("swell", t)) + 1.5 * _bloom(t)


def sun_glow(t):
    return 0.4 + 0.25 * M.env("stem_vocals", t) * (1 - _hush(t))


def exposure(t):
    return _EXPO(t) * (1.0 + 0.02 * M.beat(t) * (1 - _hush(t)) + _bloom(t))


def mist(t):
    return _MIST(t) * (1.0 - 0.3 * M.env("swell", t))


_MORNING = dict(base="day", sky_top="#7fb6e6", sky_mid="#c6dff2", sky_hor="#f6e2c4", sun_color="#fff0d6",
                sun_az=200.0, stars=0.0, milky=0.0, clouds=0.25, haze=0.25, haze_color="#e3e9f1", mist_height=1.6,
                mist_color="#eef2f6", hill_color="#8a9cc0", rays=0.35, dust=0.25, dust_color="#fff8ec",
                dust_color2="#ffe2a0")
_SHADOW = dict(_MORNING, sky_top="#6a9ccc", sky_mid="#a9c3dc", sky_hor="#e6d2bc", hill_color="#6c7aa0", rays=0.5)
_CREAM = dict(_MORNING, sky_top="#8fc0ea", sky_mid="#d4e6f4", sky_hor="#fbecd8", rays=0.4)
_DAWNISH = dict(_MORNING, sky_top="#3c5c9c", sky_mid="#8aa6cc", sky_hor="#f0c8a8")


# ------------------------------------------------------------------- the shared bookends (Song 1's module)
from concert_bookends import Bookends  # noqa: E402
from p3d.brand_world import PASTEL  # noqa: E402

T_WORLD = SEC["peak"] + 0.2                       # the column's light gathers into the Earth from the peak
T_LOGO = (131.2, 133.0)
T_CARD = (133.0, 134.7)                           # settled as the last note ends, before the 15 s hold
BK = Bookends(CAMERA, title="Heavenly Mother Tells Us to Be Grains")
BK.title_card(t_in=0.8, t_read=3.0, t_leave=7.6, t_gone=9.2, beats=M.beats[M.beats < 9.2])
BK.corner(windows=[(10.0, 17.0), (45.5, 52.5), (70.5, 79.0)])
BK.ending(t_world=T_WORLD, t_burst=131.6, t_logo=T_LOGO, t_card=T_CARD, card="pastel", dist=60.0, height=0.66)
M.use("title card shooting stars on the beats", M.beats[M.beats < 9.2])
_TB = T_LOGO[1] + 0.3                              # the bloom into the pastel end card


def _to_pastel(name, f):
    """My music-driven world value, handing over to the pastel end card's own value after the bloom."""
    def g(t):
        u = float(_ss(_TB, _TB + 1.5, t))
        v = f(t)
        return v if u <= 0 or name not in PASTEL else (1 - u) * v + u * float(PASTEL[name])
    return g


def _setup(scene):
    scene.add("ground", Ground(), reflect=False, depth_of_field=False)
    scene.add("clay", ClayGrain())
    scene.add("cracks", Cracks())
    scene.add("dew", Dew())
    scene.add("grain", Grain())
    scene.add("first leaves", FirstLeaves())
    scene.add("shoots", Shoots())
    scene.add("stones", Stones())
    scene.add("streams", Streams())
    scene.add("mending", Mending())
    scene.add("fragrance", Fragrance())
    _words(scene, CAMERA)
    for nm in ("word concession", "word inclusiveness"):
        w = scene.get(nm)
        scene.remove(nm)
        scene.add(nm, w, reflect=False)
    BK.add_to(scene)
    for name, e in list(scene._entries.items()):   # the valley floor has no lake: no mirror image of the emblem
        if name.startswith("bookend"):
            scene._entries[name] = e._replace(reflect=False) if hasattr(e, "_replace") else e
            if not hasattr(e, "_replace"):
                e.reflect = False


P3D = dict(
    camera=CAMERA,
    world=BK.world(dict(looks=dict(dawnish=_DAWNISH, morning=_MORNING, shadow=_SHADOW, cream=_CREAM), arch=None,
               keep_hue=0.6, shore=1500.0, sun_int=_to_pastel("sun_int", sun_int), sun_el=_to_pastel("sun_el", _EL),
               sun_glow=_to_pastel("sun_glow", sun_glow), exposure=_to_pastel("exposure", exposure),
               mist=_to_pastel("mist", mist), look=[(0.0, "dawnish"), (SEC["intro"] - 1.0, "morning", 6.0), (SEC["dark"], "shadow", 3.0),
                                (SEC["bright"], "morning", 6.0), (SEC["scent"], "cream", 8.0)])),
    setup=_setup,
)
