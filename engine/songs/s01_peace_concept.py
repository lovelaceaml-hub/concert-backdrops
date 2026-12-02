"""Song 01, All You Stars of Zion: concept stills for the redesign "Words That Warm the Night" (2026-12-02,
concert bible section 0: the words come first). Not a film: three concept moments for
project-docs/concert-bible/songs/s01.md, drawn by new code.

The night over Zion begins cold and lonely: dim blue stars scattered far apart, drifting from one another under a
grey veil. Three of Mother's words are given at the song's key moments; each fills the sky in its own colour, and
its light pours out of the letters as a wave: every star it reaches turns warm, turns toward its neighbours and is
joined to them by a thread of light, and the veil lifts. Peace is the warm, joined, steady sky.

    t = 28.0   still 1: Greeting given at the verse entry; its red wave warming the cold, scattered stars
    t = 104.0  still 2: Compliment given on the climax; the joined sky blazing warm
    t = 172.0  still 3: before the ending: the three words' colours circle the gathered light that becomes the Earth
"""
import numpy as np

import songs.s03_original as _base

TOTAL = 203.0
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.CREDIT.update(t_in=1e9, t_full=1e9 + 1, t_move=1e9 + 2, t_rest=1e9 + 3)
_base.WAVES = []
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d.api import Mask, lin  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from p3d.words import COLORS, GLOWS, Word  # noqa: E402

TOTAL = 203.0
NFRAMES = int(round(TOTAL * FPS))  # noqa: F405
BOTTOM_CALM = 0.0
FADE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
TAU = 2.0 * np.pi

EYE = np.array((0.0, 4.0, 0.0))
LOOK = np.array((0.0, 230.0, -800.0))
CAMERA = Rig([dolly(tuple(EYE), tuple(EYE + (0.0, 0.0, -10.0)), 0.0, TOTAL, look=(tuple(LOOK), tuple(LOOK)),
                    fov=46.0, aperture=0.0, blend=0.0)], blend=1.0, handheld=0.0, min_height=0.5)

ZS = -900.0                       # the sky's stars
ZM = -800.0                       # the low mountain of Zion on the horizon (only a setting)

# the three words: when each is given, where its wave starts (on the sky), its light colour
WORDS = [("Greeting", 25.72, 32.2), ("Compliment", 101.94, 106.8), ("Encouragement", 120.58, 126.6)]
WAVE_AT = np.array((0.0, 300.0))
SPEED = 120.0                     # metres per second across the sky


def ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def ridge(x):
    x = np.asarray(x, np.float64)
    return 95.0 * np.exp(-((x - 60.0) / 260.0) ** 2) + 60.0 * np.exp(-((x + 420.0) / 200.0) ** 2) - 30.0 \
        + 4.0 * np.sin(x / 37.0)


class Sky:
    """The stars of the night: cold, scattered and drifting apart; each word's wave warms them, turns them to
    their neighbours and joins them with threads of light; in the quiet verse the cold returns until
    Encouragement lifts it; at the end they gather into one sphere."""

    def __init__(self, n=2200, seed=5):
        r = np.random.default_rng(seed)
        self.p0 = np.stack([r.uniform(-1100, 1100, n), r.uniform(40, 900, n)], 1)
        self.s = r.random((n, 4))
        # each star's place in a calm joined sky: drawn in toward its neighbours (small clusters)
        cl = r.normal(0.0, 1.0, (60, 2)) * np.array([450.0, 220.0]) + np.array([0.0, 420.0])
        k = np.argmin(((self.p0[:, None, :] - cl[None]) ** 2).sum(-1), axis=1)
        self.p1 = self.p0 + (cl[k] - self.p0) * 0.22
        d = np.linalg.norm(self.p1[:, None, :] - self.p1[None], axis=2)
        np.fill_diagonal(d, 1e9)
        nn = np.argsort(d, axis=1)[:, :1]
        self.pairs = np.array(sorted({(min(i, int(j)), max(i, int(j))) for i in range(n) for j in nn[i]
                                      if d[i, j] < 55.0}))
        self.dist = np.linalg.norm(self.p0 - WAVE_AT[None], axis=1)
        sph = r.normal(size=(n, 3))
        self.sph = sph / np.linalg.norm(sph, axis=1, keepdims=True)

    def warmth(self, t):
        """0 cold .. 1 warm for each star, and the colour of the wave that warmed it last."""
        w = np.zeros(len(self.s))
        col = np.tile(lin("#fff1d6"), (len(self.s), 1))
        for name, t0, _t1 in WORDS:
            arr = t0 + 1.5 + np.maximum(self.dist - 220.0, 0.0) / SPEED
            k = ss(0.0, 1.2, t - arr)
            front = np.exp(-((t - arr) / 0.8) ** 2)[:, None]
            wc = lin(GLOWS[name])
            col = col * (1.0 - front) + wc * front
            w = np.maximum(w, k)
        # the quiet verse: the cold comes back before Encouragement
        cold = ss(113.12, 117.0, t) * (1.0 - ss(0.0, 1.0, t - (WORDS[2][1] + 1.5 + self.dist / SPEED)))
        w = w * (1.0 - 0.85 * cold)
        return w, col

    def sample(self, t):
        w, col = self.warmth(t)
        drift = (1.0 - w)[:, None] * (self.p0 - np.array([0.0, 420.0])) * 0.0006 * t
        xy = self.p0 * (1.0 - w[:, None]) + self.p1 * w[:, None] + drift
        pos = np.stack([xy[:, 0], xy[:, 1], np.full(len(xy), ZS)], 1)
        # the end: everything gathers into one sphere of light over the mountain
        g = ss(166.0, 171.5, t - 1.2 * self.s[:, 1])
        c = np.array((40.0, 330.0, ZM + 40.0))
        tgt = c + self.sph * 70.0
        pos = pos * (1.0 - g[:, None]) + tgt * g[:, None]
        cold_c = lin("#9db4ff") * 0.6
        c3 = cold_c[None] * (1.0 - w[:, None]) + (col * 0.5 + lin("#ffe2b0") * 0.7) * w[:, None]
        flick = 0.6 + 0.4 * np.sin(t * (3.0 + 4.0 * self.s[:, 2]) + self.s[:, 3] * 30.0)
        a = (0.35 * (1.0 - w) * flick + 0.8 * w) * (1.0 - 0.5 * ss(172.5, 174.0, t))
        # behind the words while they are read, the sky settles (the words stay clear)
        rd = max(float(ss(t0, t0 + 1.0, t) * (1.0 - ss(t1, t1 + 1.5, t))) for _n, t0, t1 in WORDS)
        box = (np.abs(self.p0[:, 0]) < 560.0) & (np.abs(self.p0[:, 1] - 520.0) < 190.0)
        a = a * (1.0 - 0.75 * rd * box)
        size = 1.2 + 2.6 * w * (0.6 + 0.6 * self.s[:, 0])
        out = [dict(pos=pos, size=size, color=c3, alpha=a, emit=1.2 + 1.2 * w, kind="spark", twinkle=0.3, dof=0.0,
                    fog=0.0)]
        # threads between warm neighbours: the stars joined
        pa, pb = self.pairs[:, 0], self.pairs[:, 1]
        la = np.minimum(w[pa], w[pb]) * 0.2 * (1.0 - g[pa])
        m = la > 0.02
        if m.any():
            out.append(dict(pos=pos[pa][m], pos2=pos[pb][m], size=0.9, color=lin("#ffe0a8"), alpha=la[m],
                            kind="line", dof=0.0, fog=0.0))
        # the cold veil: grey-blue haze over the scattered night; it lifts where the words have warmed the sky
        veil = float(1.0 - np.mean(w))
        if veil > 0.02:
            out.append(dict(pos=pos[::9], size=110.0, color=lin("#4a5a80"), alpha=0.03 * veil, kind="soft", dof=0.0,
                            fog=0.0))
        return out


class WordLight:
    """The light pouring out of the words as they are given: a soft glow in the word's colour behind the letters
    and the expanding wave front across the sky."""

    def sample(self, t):
        out = []
        for name, t0, t1 in WORDS:
            g = float(ss(t0, t0 + 1.0, t) * (1.0 - ss(t1, t1 + 2.0, t)))
            c = lin(GLOWS[name])
            if g > 0.0:
                out.append(dict(pos=np.array([[WAVE_AT[0], WAVE_AT[1], ZS + 30]]), size=900.0, color=c,
                                alpha=0.10 * g, kind="soft", dof=0.0, fog=0.0))
            age = t - (t0 + 1.5)
            if 0.0 < age < 14.0:
                r = 220.0 + SPEED * age          # it leaves from behind the words
                a = np.linspace(0.0, TAU, 360, endpoint=False)
                ring = np.stack([WAVE_AT[0] + r * np.cos(a), WAVE_AT[1] + r * np.sin(a) * 0.8, np.full(360, ZS)], 1)
                out.append(dict(pos=ring, size=60.0, color=c, alpha=0.06 * (1.0 - age / 14.0), kind="soft",
                                dof=0.0, fog=0.0))
        return out


class Blaze:
    """The climax: when Compliment is given the joined sky blazes warm, then settles to a steady glow."""

    def sample(self, t):
        g = float(ss(101.6, 102.4, t)) * (0.55 + 0.45 * float(np.exp(-max(t - 102.0, 0.0) / 3.0))) * (1.0 - float(ss(110.0, 116.0, t)))
        if g <= 0.0:
            return None
        return [dict(pos=np.array([[0.0, 380.0, ZS + 20]]), size=1800.0, color=lin("#ffcf96"), alpha=0.06 * g,
                     kind="soft", dof=0.0, fog=0.0)]


class Mountain:
    def __init__(self):
        pts = []
        for x in np.arange(-1600.0, 1600.0, 9.0):
            for y in np.arange(-90.0, ridge(x) - 8.0, 9.0):
                pts.append((x, y, ZM))
        fx = np.arange(-1600.0, 1600.0, 2.0)
        for k in range(4):
            pts += list(zip(fx, ridge(fx) - 2.5 * k - 1.0, np.full(len(fx), ZM)))
        self.fill = np.array(pts)

    def sample(self, t):
        return dict(pos=self.fill, size=np.where(self.fill[:, 1] > ridge(self.fill[:, 0]) - 10.0, 3.0, 11.0),
                    color=(0.0, 0.0, 0.0), alpha=1.0, kind="soft", dof=0.0, fog=0.0, reflect=False)


class Rim:
    def sample(self, t):
        rx = np.linspace(-1600.0, 1600.0, 1200)
        return dict(pos=np.stack([rx, ridge(rx) + 1.0, np.full_like(rx, ZM)], 1), size=2.2, color=lin("#7b66c8"),
                    alpha=0.25, kind="soft", dof=0.0, fog=0.0, reflect=False)


class Three:
    """Before the ending: the three words' colours circle the gathered light (it becomes the Earth next)."""

    def sample(self, t):
        g = float(ss(168.0, 170.0, t))
        if g <= 0.0:
            return None
        c = np.array((40.0, 330.0, ZM + 40.0))
        out = [dict(pos=c[None], size=260.0, color=lin("#ffd9a0"), alpha=0.07 * g, kind="soft", dof=0.0, fog=0.0)]
        for k, (name, _a, _b) in enumerate(WORDS):
            ang = np.linspace(0.0, TAU, 90) + 0.9 * t + k * TAU / 3.0
            tilt = 0.35 + 0.25 * k
            ring = c + np.stack([np.cos(ang) * 120.0, np.sin(ang) * 120.0 * np.sin(tilt), np.sin(ang) * 120.0], 1)
            head = (np.arange(90) / 90.0) ** 2
            out.append(dict(pos=ring, size=3.5 + 5.0 * head, color=lin(GLOWS[name]), alpha=g * head, emit=1.8,
                            kind="spark", dof=0.0, fog=0.0))
        return out


def _setup(scene):
    m = Mountain()
    scene.add("word light", WordLight(), reflect=False)
    scene.add("blaze", Blaze(), reflect=False)
    scene.add("sky", Sky(), reflect=True)
    scene.add("mountain", Rim(), reflect=False, mask=Mask("sky", sky="flat", color="#05061a", source=m, grow=4.0,
                                                             soft=2.0))
    scene.add("three", Three(), reflect=True)
    common = dict(face="screen", camera=CAMERA, arrive="stars", leave="stars", reflect=False, bright=1.0, halo=0.9,
                  sparkle=0.6)
    for name, t0, t1 in WORDS:
        scene.add("word " + name, Word(expr=name, ride=(0.5, 0.6, 40.0), width=30.0, t_in=t0, t_read0=t0 + 1.4,
                                       t_read1=t1, t_out=t1 + 1.6, n=40000, **common), reflect=False)


LOOKS = dict(night=dict(base="night", sky_top="#020312", sky_mid="#080c2e", sky_hor="#1e1a4a", stars=0.35, milky=0.3,
                        clouds=0.0, hills=0.0, mist=0.45, mist_color="#22204a", mist_height=1.0, haze=0.3,
                        sun_int=0.0, water="#020210", mirror=0.3, ripple=0.4, dust=0.1, bokeh=0.05))
P3D = dict(camera=CAMERA, world=dict(looks=LOOKS, look="night", arch=None, star_turn=lambda t: 0.2 * t), setup=_setup)
