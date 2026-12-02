"""Song 9, Let's Save the World: concept stills for the redesign (project-docs/concert-bible/songs/s09.md, 2026-12-02).

The film is about the Words of Mother's Love bringing peace to the whole world. A bright midday world of islands,
each one cut off under its own small grey cloud; each word of love, given large in its own colour, lifts the cloud
from the islands it reaches and grows a bridge of its colour to the next, until the whole world is joined in peace.

Not the film: three moments, at fixed times of this file (not song time):
  t = 10   the opening of the world: islands in a bright sea, each grey and alone under its cloud; Greeting is
           given, its coral light has lifted the cloud from the nearest island, which glows warm and green again
  t = 20   the biggest moment (the last chorus peak): Concession, "Please, after you.", over the whole archipelago,
           every cloud gone, bridges of light in the four colours joining every island
  t = 30   just before the ending: high above, the whole Earth in daylight, its lands joined by the bridges, the
           four expression lights circling it (the hand-over to the shared Earth-to-emblem ending)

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
_P = {p["label"]: p for p in _base.PHRASES}
_P["Greeting"].update(form=6.0, hold=16.0, star=1e9, color="#EA5A5E", glow="#ffffff", size=190, arrive=18.5)
_P["Concession"].update(form=16.0, hold=21.0, star=1e9, color="#62B2FA", glow="#ffffff", size=190, arrive=23.5)
_base.CREDIT.update(t_in=1e9, t_full=1e9 + 1, t_move=1e9 + 2, t_rest=1e9 + 3)
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d.api import show  # noqa: E402
from p3d.brand_world import _day  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402

TOTAL = 40.0
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = SONG_END = TOTAL
BOTTOM_CALM = TEXT_SHADOW = SKYLINE_LANTERN = 0.0
FADE, EXPOSURE = _base.FADE, _base.EXPOSURE
FOUR = dict(Greeting="#EA5A5E", Gratitude="#F2B25E", Inclusiveness="#5ABA5A", Concession="#62B2FA")


def _hold(p, look, t0, t1, fov=48.0):
    return dolly(p, p, t0, t1, look=(look, look), fov=fov, aperture=0.0, blend=0.0)


CAMERA = Rig([
    _hold((0.0, 9.0, 30.0), (0.0, 0.0, -40.0), 0.0, 15.0, fov=52.0),
    _hold((0.0, 34.0, 52.0), (0.0, 0.0, -70.0), 15.0, 25.0, fov=60.0),
    _hold((0.0, 60.0, 30.0), (0.0, -40.0, -140.0), 25.0, 40.0, fov=56.0),
], blend=0.0, handheld=0.0)


def _win(a, b, t):
    return 1.0 if a <= t < b else 0.0


def _islands(seed=5, n=26):
    r = np.random.default_rng(seed)
    out = [((0.0, 0.0, 6.0), 5.5)]
    while len(out) < n:
        x, z, rad = r.uniform(-70, 70), r.uniform(-130, 4), r.uniform(3.5, 9.0)
        if all(math.hypot(x - a[0][0], z - a[0][2]) > (rad + a[1]) * 1.6 for a in out):
            out.append(((x, 0.0, z), rad))
    return out


ISLANDS = _islands()


class Isles:
    """The islands of the world: each a low mound of points, grey and dim while cut off, green and warm with
    blossom in the four colours once a word has reached it. `peace` is the set of islands reached at this
    moment; with clouds=True the unreached ones sit under a small grey cloud."""

    def __init__(self, t0, t1, peace, clouds=True, seed=9, n=5000):
        self.t0, self.t1, self.peace, self.clouds = t0, t1, set(peace), clouds
        r = np.random.default_rng(seed)
        self.shapes = []
        for k, (c, rad) in enumerate(ISLANDS):
            a = r.uniform(0, 2 * math.pi, n)
            u = np.sqrt(r.random(n))
            wob = 1.0 + 0.18 * np.sin(3 * a + k) + 0.1 * np.sin(7 * a + 2 * k)
            x, z = np.cos(a) * u * rad * wob, np.sin(a) * u * rad * wob * 0.8
            y = 0.9 * rad * 0.25 * (1 - u ** 2) + 0.05
            P = np.stack([x, y, z], 1) + np.asarray(c, float)
            sand = u > 0.85
            self.shapes.append((P, sand, r.random(n)))

    def sample(self, t):
        if not (self.t0 <= t < self.t1):
            return []
        out = []
        cols = list(FOUR.values())
        for k, (P, sand, rr) in enumerate(self.shapes):
            if k in self.peace:
                col = np.where(sand[:, None], show("#F2E2C4")[None], show("#6CC46A")[None] * (0.8 + 0.3 * rr[:, None]))
                bl = rr > 0.93
                col[bl] = np.array([show(cols[i % 4]) for i in range(bl.sum())]) * 1.6
                out.append(dict(pos=P, color=col, size=0.2, kind="disc", paint=1.0, paint_light=0.2, fog=0.35))
            else:
                col = np.where(sand[:, None], show("#9A9890")[None], show("#5E6466")[None]) * (0.8 + 0.2 * rr[:, None])
                out.append(dict(pos=P, color=col, size=0.2, kind="disc", paint=1.0, paint_light=0.0, fog=0.35))
                if self.clouds:
                    c, rad = ISLANDS[k]
                    g = np.random.default_rng(k)
                    m = 900
                    q = np.asarray(c, float) + np.stack([g.normal(0, rad * 0.7, m), 5.0 + g.normal(0, 0.9, m),
                                                         g.normal(0, rad * 0.5, m)], 1)
                    out.append(dict(pos=q, color=np.repeat(show("#7C8186")[None], m, 0), size=1.6, kind="soft",
                                    paint=0.9, alpha=0.35, fog=0.3, reflect=False))
        return out


class Bridges:
    """Bridges of light between islands, each an arc in one of the four colours, with a bright pulse along it."""

    def __init__(self, t0, t1, links):
        self.t0, self.t1, self.links = t0, t1, links

    def sample(self, t):
        if not (self.t0 <= t < self.t1):
            return []
        P, C = [], []
        for i, j, col in self.links:
            a, b = np.asarray(ISLANDS[i][0], float), np.asarray(ISLANDS[j][0], float)
            u = np.linspace(0, 1, 260)[:, None]
            q = a * (1 - u) + b * u
            q[:, 1] = 1.2 + 0.18 * np.linalg.norm(b - a) * np.sin(np.pi * u[:, 0])
            P.append(q)
            C.append(np.repeat(show(col)[None], 260, 0) * (1.4 + 1.2 * np.exp(-((u[:, 0] - 0.5) / 0.08) ** 2))[:, None])
        return [dict(pos=np.concatenate(P), color=np.concatenate(C), size=0.45, kind="soft", emit=1.8, paint=0.7,
                     fog=0.3, reflect=True)]


class Ring:
    """The first word's light: a widening ring of its colour on the water round the island it has reached."""

    def __init__(self, t0, t1, at, radius, color):
        self.t0, self.t1, self.at, self.R, self.col = t0, t1, np.asarray(at, float), radius, color

    def sample(self, t):
        if not (self.t0 <= t < self.t1):
            return []
        a = np.linspace(0, 2 * math.pi, 900)
        out = []
        for k, f in enumerate((1.0, 1.5, 2.1)):
            p = self.at + np.stack([np.cos(a) * self.R * f, np.full_like(a, 0.06), np.sin(a) * self.R * f * 0.8], 1)
            out.append(dict(pos=p, color=np.repeat(show(self.col)[None], len(a), 0) * 1.8, size=0.3, kind="soft",
                            emit=1.4, paint=0.8, alpha=0.9 - 0.25 * k, fog=0.3, reflect=False))
        return out


class Circling:
    """The four expression lights circling the Earth before the ending."""

    def __init__(self, t0, t1, center, radius):
        self.t0, self.t1, self.c, self.R = t0, t1, np.asarray(center, float), radius

    def sample(self, t):
        if not (self.t0 <= t < self.t1):
            return []
        out = []
        for k, col in enumerate(FOUR.values()):
            a = 2 * math.pi * k / 4 + np.linspace(0, 1.3, 220)
            rr = self.R * 1.12
            y = (0.25 + 0.12 * np.sin(a * 2 + k)) * self.R
            pos = self.c + np.stack([rr * np.cos(a), y, rr * np.sin(a)], 1)
            out.append(dict(pos=pos, color=np.repeat(show(col)[None], 220, 0) * 2.4, size=1.3, kind="soft", emit=2.0,
                            paint=0.6, alpha=np.linspace(0.1, 1.0, 220), fog=0.0, reflect=False))
        return out


def _links():
    cols = list(FOUR.values())
    out = []
    pts = np.array([c for c, _ in ISLANDS])
    for i in range(len(ISLANDS)):
        d = np.linalg.norm(pts - pts[i], axis=1)
        for n, j in enumerate(np.argsort(d)[1:3]):
            if j > i:
                out.append((i, int(j), cols[(i + n) % 4]))
    return out


EARTH = BR.Globe(pos=(0.0, -160.0, -260.0), radius=170.0, camera=CAMERA, look="day", spin=0.0, front=-30.0, tilt=10.0,
                 amount=lambda t: _win(25.0, 40.0, t), hearts=dict(t0=0.0, t1=0.5, n=70, size=0.03),
                 arcs=dict(height=0.08, width=0.004, dur=0.5), n=120000)


def _setup(scene):
    scene.add("isles a", Isles(0.0, 15.0, peace=[0]))
    scene.add("ring", Ring(0.0, 15.0, ISLANDS[0][0], ISLANDS[0][1] * 1.3, FOUR["Greeting"]))
    scene.add("isles b", Isles(15.0, 25.0, peace=range(len(ISLANDS)), clouds=False))
    scene.add("bridges", Bridges(15.0, 25.0, _links()))
    scene.add("earth", EARTH)
    scene.add("circling", Circling(25.0, 40.0, (0.0, -160.0, -260.0), 170.0), reflect=False)


MIDDAY = dict(base="day", sky_top=_day("#2f7fd6", 0.95), sky_mid=_day("#7fbff0", 0.9), sky_hor=_day("#e6f4fb", 0.8),
              sun_el=68.0, sun_az=10.0, sun_int=1.0, sun_disc=0.0, clouds=0.3, cloud_speed=0.2, hills=0.0,
              haze=0.35, haze_color=_day("#dff1fb", 0.6), water=_day("#3aa6d0", 0.55), mirror=0.5, mirror_min=0.25,
              ripple=0.3, mist=0.0, dust=0.1, bokeh=0.0, shore=4000.0)
HIGH = dict(MIDDAY, sky_top=_day("#1d5fbf", 0.95), sky_mid=_day("#6fb2ec", 0.9), clouds=0.0, water=_day("#2b8fd0", 0.5),
            mirror=0.0)
P3D = dict(camera=CAMERA, setup=_setup,
           world=dict(look=[(0.0, "midday"), (25.0, "high", 0.0)], looks=dict(midday=MIDDAY, high=HIGH)))
