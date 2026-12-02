"""Song 9, Let's Save the World: concept stills for the fresh design (project-docs/concert-bible/songs/s09.md).

Not the film: three moments drawn to show the idea, at fixed times of this file (not song time):
  t = 10   the opening of the world: a bright midday shore of countless grains of light; one grain has risen
           and become a small boat with a coral sail, setting out over the turquoise sea; nine small sails on
           the horizon (the arch of nine lights, all lit)
  t = 20   the biggest moment (the last chorus peak): a fleet of boats with sails in the nine colours fans out
           across the whole sea, their wakes crossing and knitting into a glowing net
  t = 30   just before the ending: high above the clouds, the whole curved Earth below, the net of light across
           its oceans, the nine colours rising round it (the hand-over to the shared Earth-to-emblem ending)

    SONG=s09_concept python render.py --stills 10,20,30 --outdir ...
"""
import math

import numpy as np

import songs.s03_original as _base

TOTAL = 40.0
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = TOTAL
_base.SONG_END = TOTAL
_base.FADE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.WAVES = []
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.CREDIT.update(t_in=1e9, t_full=1e9 + 1, t_move=1e9 + 2, t_rest=1e9 + 3)
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d.api import lin, show  # noqa: E402
from p3d.brand_world import _day  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402

TOTAL = 40.0
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = SONG_END = TOTAL
BOTTOM_CALM = TEXT_SHADOW = SKYLINE_LANTERN = 0.0
FADE, EXPOSURE = _base.FADE, _base.EXPOSURE
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]


def _hold(p, look, t0, t1, fov=48.0):
    return dolly(p, p, t0, t1, look=(look, look), fov=fov, aperture=0.0, blend=0.0)


CAMERA = Rig([
    _hold((0.0, 1.5, 14.0), (0.0, 2.2, -60.0), 0.0, 15.0),
    _hold((0.0, 26.0, 40.0), (0.0, 0.0, -80.0), 15.0, 25.0, fov=58.0),
    _hold((0.0, 60.0, 30.0), (0.0, -40.0, -140.0), 25.0, 40.0, fov=56.0),
], blend=0.0, handheld=0.0)


def _win(a, b, t):
    return 1.0 if a <= t < b else 0.0


# ---------------------------------------------------------------------------------------------- the pieces
class Shore:
    """A bright beach in front of the camera: pale sand painted in its colour, and on it countless glinting
    grains of light (the people of the world, as many as the sand); a few lift off and drift up."""

    def __init__(self, t0, t1, n=90000, seed=3):
        r = np.random.default_rng(seed)
        x = r.uniform(-16, 16, n)
        z = r.uniform(4.0, 16.0, n)
        edge = 4.0 + 1.2 * np.sin(x * 0.35) + 0.6 * np.sin(x * 1.1)
        keep = z > edge
        self.p = np.stack([x[keep], np.full(keep.sum(), 0.02), z[keep]], 1)
        m = len(self.p)
        self.sand = np.repeat(show("#F2E2C4")[None], m, 0) * r.uniform(0.92, 1.04, (m, 1))
        self.g = self.p[r.random(m) < 0.12]
        self.gc = np.array([show(c) for c in ["#FFF4D6", "#FFE3A0", "#FFD0E2", "#D8ECFF"]])[r.integers(4, size=len(self.g))]
        self.t0, self.t1 = t0, t1

    def sample(self, t):
        if not (self.t0 <= t < self.t1):
            return []
        return [dict(pos=self.p, color=self.sand, size=0.09, kind="disc", paint=1.0, paint_light=0.0, reflect=False,
                     fog=0.2, dof=0.0),
                dict(pos=self.g + np.array([0, 0.03, 0]), color=self.gc * 2.0, size=0.05, kind="spark", emit=2.5,
                     twinkle=1.0, paint=0.3, reflect=False, fog=0.2, dof=0.0)]


def boat(at, heading, color, scale=1.0, n=900, seed=0):
    """A small fishing boat of light: a white hull, a mast, a sail in one of the nine colours (points)."""
    r = np.random.default_rng(seed)
    u = r.random(n)
    hull = np.stack([r.uniform(-1.4, 1.4, n // 3), r.uniform(0.05, 0.45, n // 3), r.uniform(-0.45, 0.45, n // 3)], 1)
    hull[:, 2] *= np.sqrt(np.clip(1 - (hull[:, 0] / 1.45) ** 2, 0, 1))
    a, b = r.random(n), r.random(n)
    m = a + b > 1
    a[m], b[m] = 1 - a[m], 1 - b[m]
    sail = np.stack([-0.1 + 1.2 * a, 0.6 + 2.6 * b, np.zeros(n)], 1)
    mast = np.stack([np.full(80, -0.1), np.linspace(0.4, 3.3, 80), np.zeros(80)], 1)
    c, s = math.cos(heading), math.sin(heading)
    R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    P = np.concatenate([hull, sail, mast]) * scale @ R.T + np.asarray(at, float)
    col = np.concatenate([np.repeat(show("#FFFFFF")[None], len(hull), 0),
                          np.repeat(show(color)[None], n, 0) * (0.9 + 0.2 * u[:, None]),
                          np.repeat(show("#F3E9D8")[None], 80, 0)])
    return P, col


class Fleet:
    """Boats with their wakes: each wake a V of light on the water behind its boat, white near the hull and
    taking its sail's colour as it spreads; with net=True the wakes of neighbours are joined into a net."""

    def __init__(self, t0, t1, boats, net=False, seed=7):
        self.t0, self.t1, self.boats, self.net = t0, t1, boats, net
        self.r = np.random.default_rng(seed)

    def sample(self, t):
        if not (self.t0 <= t < self.t1):
            return []
        P, C, W, WC, L0, L1, LC = [], [], [], [], [], [], []
        for k, (at, hd, col, sc, length) in enumerate(self.boats):
            p, c = boat(at, hd, col, sc, seed=k)
            P.append(p)
            C.append(c)
            back = -np.array([math.cos(hd), 0.0, -math.sin(hd)])
            side = np.array([math.sin(hd), 0.0, math.cos(hd)])
            s = np.linspace(0, length, 160)
            for sg in (-1, 1):
                q = np.asarray(at, float) + back[None] * s[:, None] + sg * side[None] * (0.25 * s)[:, None]
                q[:, 1] = 0.03
                W.append(q)
                mix = (s / length)[:, None]
                WC.append(show("#FFFFFF")[None] * (1 - mix) + show(col)[None] * mix)
        out = [dict(pos=np.concatenate(P), color=np.concatenate(C) * 1.0, size=0.08, kind="soft", paint=1.0,
                    paint_light=0.3, reflect=True, fog=0.4)]
        Wp, Wc = np.concatenate(W), np.concatenate(WC)
        fade = np.tile(np.concatenate([np.linspace(1, 0, 160) ** 1.6] * 2), len(self.boats))[:len(Wp)]
        out.append(dict(pos=Wp, color=Wc * 0.9, size=0.14, kind="soft", emit=1.0, paint=0.7, reflect=False, fog=0.5,
                        alpha=0.55 * fade))
        if self.net:
            ends = np.array([np.asarray(b[0], float) for b in self.boats])
            for i, a in enumerate(ends):
                d = np.linalg.norm(ends - a, axis=1)
                for j in np.argsort(d)[1:4]:
                    if j > i:
                        u = np.linspace(0, 1, 40)[:, None]
                        L0.append(a * (1 - u) + ends[j] * u)
                        LC.append(np.repeat(show(self.boats[i][2])[None], 40, 0))
            if L0:
                q = np.concatenate(L0)
                q[:, 1] = 0.05
                out.append(dict(pos=q, color=np.concatenate(LC) * 1.6, size=0.2, kind="soft", emit=1.4, paint=0.85,
                                reflect=False, fog=0.5))
        return out


def _first():
    boats = [((1.6, 0.0, 2.6), math.radians(115), "#EA5A5E", 0.9, 7.0)]
    for k, c in enumerate(NINE):                     # the arch of nine: nine sails in a row on the horizon
        boats.append(((-40.0 + 10.0 * k, 0.0, -150.0), math.radians(90), c, 2.2, 0.0001))
    return boats


def _fleet(seed=11):
    r = np.random.default_rng(seed)
    out = []
    for k in range(70):
        ang = r.uniform(-1.25, 1.25)
        dist = r.uniform(10, 140)
        at = (math.sin(ang) * dist, 0.0, 20.0 - math.cos(ang) * dist)
        out.append((at, math.pi / 2 + ang * 0.9 + r.normal(0, 0.12), NINE[k % 9], 1.4, 10.0 + dist * 0.12))
    return out


class Rising:
    """The nine colours rising round the Earth before the ending (streams of light)."""

    def __init__(self, t0, t1, center, radius):
        self.t0, self.t1, self.c, self.R = t0, t1, np.asarray(center, float), radius

    def sample(self, t):
        if not (self.t0 <= t < self.t1):
            return []
        out = []
        for k, col in enumerate(NINE):
            a = 2 * math.pi * k / 9 + np.linspace(0, 1.6, 220)
            rr = self.R * (1.12 + 0.04 * np.sin(5 * a))
            y = np.linspace(-0.2, 0.55, 220) * self.R
            pos = self.c + np.stack([rr * np.cos(a), y, rr * np.sin(a)], 1)
            out.append(dict(pos=pos, color=np.repeat(show(col)[None], 220, 0) * 2.4, size=1.1, kind="soft", emit=2.0,
                            paint=0.6, alpha=np.linspace(0.1, 1.0, 220), fog=0.0, reflect=False))
        return out


EARTH = BR.Globe(pos=(0.0, -160.0, -260.0), radius=170.0, camera=CAMERA, look="day", spin=0.0, front=-30.0, tilt=10.0,
                 amount=lambda t: _win(25.0, 40.0, t), hearts=dict(t0=0.0, t1=0.5, n=70, size=0.03),
                 arcs=dict(height=0.08, width=0.004, dur=0.5), n=120000)


def _setup(scene):
    scene.add("shore", Shore(0.0, 15.0), reflect=False)
    scene.add("first boat", Fleet(0.0, 15.0, _first()))
    scene.add("fleet", Fleet(15.0, 25.0, _fleet(), net=True))
    scene.add("earth", EARTH)
    scene.add("rising", Rising(25.0, 40.0, (0.0, -160.0, -260.0), 170.0), reflect=False)
    scene.add("petals", BR.Hearts("petal", n=60, center=(0.0, 10.0, -10.0), box=(40.0, 16.0, 30.0), size=(0.3, 0.5),
                                  colors="nine", paint=1.0, t0=15.0, t1=25.0, fade=0.1), reflect=False)


MIDDAY = dict(base="day", sky_top=_day("#2f7fd6", 0.95), sky_mid=_day("#7fbff0", 0.9), sky_hor=_day("#e6f4fb", 0.8),
              sun_el=68.0, sun_az=10.0, sun_int=1.0, sun_disc=0.0, clouds=0.55, cloud_speed=0.2, hills=0.0,
              haze=0.35, haze_color=_day("#dff1fb", 0.6), water=_day("#2bb7c4", 0.55), mirror=0.55, mirror_min=0.25,
              ripple=0.35, mist=0.0, dust=0.1, bokeh=0.0, shore=4000.0)
HIGH = dict(MIDDAY, sky_top=_day("#1d5fbf", 0.95), sky_mid=_day("#6fb2ec", 0.9), clouds=0.0, water=_day("#2b8fd0", 0.5),
            mirror=0.0)
P3D = dict(camera=CAMERA, setup=_setup,
           world=dict(look=[(0.0, "midday"), (25.0, "high", 0.0)], looks=dict(midday=MIDDAY, high=HIGH)))
