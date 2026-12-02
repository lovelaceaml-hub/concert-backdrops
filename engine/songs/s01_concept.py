"""Song 01, All You Stars of Zion: concept stills for the fresh design (2026-12-02, concert bible).

Not a film: three concept moments for project-docs/concert-bible/songs/s01.md, drawn by new code.

The idea: Mount Zion at the deepest hour of night. One morning star kindles the small embers on the dark
mountain; they rise one by one as new stars, each lighting the next, until a great spiral of rising stars climbs
the sky (the signature motion: ignition passed from star to star as they rise). At the end every star streams into one sphere of light that becomes the Earth for the shared ending.

    t = 20     still 1: the world opens (the dark mountain, the first embers, the morning star)
    t = 101.9  still 2: the biggest moment (the spiral of risen stars, the ridge ablaze, Mother's light behind)
    t = 171    still 3: just before the ending (all the stars stream into one sphere above the summit)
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

from p3d.api import Mask, lin, ribbon  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from p3d.words import GLOWS, LABELS  # noqa: E402

TOTAL = 203.0
NFRAMES = int(round(TOTAL * FPS))  # noqa: F405
BOTTOM_CALM = 0.0
FADE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])

TAU = 2.0 * np.pi
EYE = np.array((0.0, 4.0, 0.0))
LOOK = np.array((0.0, 150.0, -700.0))
CAMERA = Rig([dolly(tuple(EYE), tuple(EYE + (0.0, 0.0, -2.0)), 0.0, TOTAL, look=(tuple(LOOK), tuple(LOOK)), fov=44.0,
                    aperture=0.0, blend=0.0)], blend=1.0, handheld=0.0, min_height=0.5)

ZM = -700.0                    # the mountain's face
SUMMIT = np.array((40.0, 200.0, ZM))


def ridge(x):
    """The mountain's skyline (metres): Mount Zion, a broad peak with two shoulders."""
    x = np.asarray(x, np.float64)
    main = 200.0 * np.exp(-((x - 40.0) / 230.0) ** 2)
    left = 118.0 * np.exp(-((x + 360.0) / 170.0) ** 2)
    right = 95.0 * np.exp(-((x - 470.0) / 160.0) ** 2)
    rough = 5.0 * np.sin(x / 31.0) + 2.0 * np.sin(x / 13.0 + 1.0)
    return np.maximum(np.maximum(main, left), right) + rough - 20.0


def _ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


class Mountain:
    """The solid dark mountain (its silhouette fills with night blue through the mask) and a fine rim of light
    on its ridge where the stars behind it catch the edge."""

    def __init__(self):
        xs = np.arange(-1100.0, 1100.0, 9.0)
        pts = []
        for x in xs:
            top = ridge(x)
            for y in np.arange(-60.0, top - 12.0, 9.0):
                pts.append((x, y, ZM))
        # a fine edge so the skyline is smooth
        fx = np.arange(-1100.0, 1100.0, 2.0)
        for k in range(5):
            pts += [(x, ridge(x) - 2.5 * k - 1.0, ZM) for x in fx]
        self.fill = np.array(pts)
        rx = np.linspace(-1100.0, 1100.0, 900)
        self.rim = np.stack([rx, ridge(rx) + 1.0, np.full_like(rx, ZM)], 1)

    def sample(self, t):
        return [dict(pos=self.fill, size=11.0, color=(0.0, 0.0, 0.0), alpha=0.0, kind="soft", dof=0.0, fog=0.0,
                     reflect=False),
                dict(pos=self.rim, size=2.4 + 2.0 * _ss(99.0, 101.9, t), color=lin("#7b66c8") * (1 - _ss(99.0, 101.9, t)) + lin("#ffcf86") * _ss(99.0, 101.9, t), alpha=0.22 + 0.6 * _ss(99.0, 101.9, t) * (1 - _ss(106.0, 112.0, t)), kind="soft",
                     dof=0.0, fog=0.0, reflect=False)]


class MountainShape:
    """Only the shape, for the mask."""

    def __init__(self, m):
        self.m = m

    def sample(self, t):
        return dict(pos=self.m.fill, size=np.where(self.m.fill[:, 1] > ridge(self.m.fill[:, 0]) - 14.0, 3.0, 11.0), color=(0.0, 0.0, 0.0), alpha=1.0, kind="soft", dof=0.0, fog=0.0,
                    reflect=False)


class Embers:
    """Small warm embers on the mountain's face; at its time each one wakes (it flares), lifts off and rises into
    the spiral above the summit as a new star, kindling the next. pending: embers still on the mountain."""

    def __init__(self, n=900, seed=3):
        r = np.random.default_rng(seed)
        x = r.uniform(-700.0, 750.0, n)
        top = ridge(x)
        y = top - np.abs(r.normal(0.0, 1.0, n)) * 55.0 - 4.0
        self.base = np.stack([x, y, np.full(n, ZM + 6.0)], 1)
        # when each wakes and rises: nearest the summit first, then outward (the ignition passed along)
        d = np.abs(x - SUMMIT[0]) / 700.0
        self.wake = 25.7 + 72.0 * d ** 0.7 + r.uniform(0.0, 4.0, n)
        self.s = r.random((n, 4))
        self.col = np.where(r.random(n)[:, None] < 0.8, lin("#ffcf86")[None], lin("#fff1d6")[None])

    def pos_at(self, t):
        age = t - self.wake
        u = np.clip(age / 70.0, 0.0, 1.0)
        e = u * u * (3.0 - 2.0 * u)
        # first they fly to the summit, then climb the spiral: a column that widens as it rises
        go = np.clip(age / 3.0, 0.0, 1.0)[:, None]
        h = SUMMIT[1] + 20.0 + 420.0 * u
        th = self.s[:, 1] * TAU + 0.5 * np.maximum(age, 0.0)
        rad = 20.0 + 210.0 * u ** 1.2
        spiral = np.stack([SUMMIT[0] + rad * np.cos(th), h, ZM + 30.0 + rad * np.sin(th)], 1)
        foot = SUMMIT + np.array((0.0, 18.0, 30.0))
        path = foot * (1.0 - go) + spiral * go
        w = np.clip(age / 2.5, 0.0, 1.0)[:, None]
        spiral = path
        return self.base * (1.0 - w) + spiral * w, u

    def sample(self, t):
        p, u = self.pos_at(t)
        awake = t > self.wake
        flare = np.exp(-np.maximum(t - self.wake, 0.0) / 0.6) * awake
        a = np.where(awake, 0.9, 0.35 + 0.25 * np.sin(t * 2.0 + self.s[:, 0] * 30.0))
        size = np.where(awake, 2.6 + 2.0 * self.s[:, 2], 1.2) + 4.0 * flare
        th = self.s[:, 1] * TAU + 0.5 * np.maximum(t - self.wake, 0.0)
        vel = np.stack([-np.sin(th), 0.2 + 0 * th, np.cos(th)], 1) * 60.0 * awake[:, None]
        a = a * (1.0 - _ss(0.85, 1.0, u)) * (1.0 - _ss(165.0, 168.0, t))
        out = [dict(pos=p, size=size, color=self.col, alpha=a, emit=1.4 + 2.0 * flare + u, kind="spark", twinkle=0.4,
                    vel=vel, dof=0.0, fog=0.0)]
        # the kindling: a fine thread from each rising star to the next one it lights
        rising = np.nonzero(awake & (u < 0.95))[0]
        if len(rising) > 1:
            o = rising[np.argsort(self.wake[rising])]
            a0, b0 = p[o[:-1]], p[o[1:]]
            dd = np.linalg.norm(b0 - a0, axis=1)
            m = dd < 45.0
            out.append(dict(pos=a0[m], pos2=b0[m], size=0.5, color=lin("#ffe3a8"), alpha=0.35, kind="line", dof=0.0,
                            fog=0.0))
        return out


class Gather:
    """The ending's hand-over: every star streams in spirals into one sphere of light above the summit (the
    shared ending then turns it into the Earth)."""

    def __init__(self, n=2600, seed=7):
        r = np.random.default_rng(seed)
        self.n = n
        self.start = np.stack([r.uniform(-650, 650, n), r.uniform(60, 620, n), ZM + r.uniform(-120, 120, n)], 1)
        d = r.normal(size=(n, 3))
        self.dir = d / np.linalg.norm(d, axis=1, keepdims=True)
        self.s = r.random(n)
        self.c = np.array((40.0, 340.0, ZM + 20.0))

    def sample(self, t):
        u = np.clip((t - 166.0 - 2.0 * self.s) / 7.0, 0.0, 1.0)
        if u.max() <= 0.0:
            return None
        e = u * u * (3.0 - 2.0 * u)
        tgt = self.c + self.dir * 62.0
        ang = (1.0 - e) * 2.2
        rel = self.start - self.c
        rot = np.stack([rel[:, 0] * np.cos(ang) - rel[:, 2] * np.sin(ang), rel[:, 1],
                        rel[:, 0] * np.sin(ang) + rel[:, 2] * np.cos(ang)], 1)
        p = (self.c + rot) * (1.0 - e[:, None]) + tgt * e[:, None]
        vel = (tgt - (self.c + rot)) * 0.3
        k = float(e.mean())
        ang9 = np.linspace(0.0, TAU, 9, endpoint=False) + 0.6 * t
        orb = self.c + np.stack([np.cos(ang9) * 105.0, 18.0 * np.sin(ang9 * 2.0), np.sin(ang9) * 105.0], 1)
        cols = np.array([lin(GLOWS[n]) for n in LABELS])
        return [dict(pos=p, size=1.3, color=lin("#fff0d6"), alpha=0.55, emit=1.2, kind="spark", vel=vel, dof=0.0,
                     fog=0.0),
                dict(pos=self.c[None], size=150.0 * k, color=lin("#ffd9a0"), alpha=0.06, kind="soft", dof=0.0, fog=0.0),
                dict(pos=orb, size=9.0, color=cols, alpha=_ss(172.0, 174.0, t), emit=2.0, kind="spark", dof=0.0, fog=0.0),
                dict(pos=orb, size=40.0, color=cols, alpha=0.15 * _ss(172.0, 174.0, t), kind="soft", dof=0.0, fog=0.0)]


class MorningStar:
    def sample(self, t):
        p = np.array([[SUMMIT[0], 420.0, ZM - 60.0]])
        g = 1.0 - _ss(165.0, 170.0, t)
        return [dict(pos=p, size=140.0, color=lin("#ffe6b8"), alpha=0.12 * g, kind="soft", dof=0.0, fog=0.0),
                dict(pos=p, size=16.0, color=lin("#fff2d8") * 1.3, alpha=g, emit=3.0, kind="spark", dof=0.0, fog=0.0)]


class MotherLight:
    """Mother's light (light only): a warm glory rising from behind the summit."""

    def sample(self, t):
        g = _ss(84.0, 88.0, t) * (1.0 - _ss(108.0, 113.0, t))
        if g <= 0.0:
            return None
        p = np.array([[SUMMIT[0], SUMMIT[1] - 10.0, ZM - 120.0]])
        out = [dict(pos=p, size=900.0, color=lin("#ffb98a"), alpha=0.10 * g, kind="soft", dof=0.0, fog=0.0),
               dict(pos=p, size=380.0, color=lin("#ffe2b0"), alpha=0.22 * g, kind="soft", dof=0.0, fog=0.0)]
        th = np.linspace(0.1, np.pi - 0.1, 17)
        for k, a in enumerate(th):
            q = np.linspace(0.0, 1.0, 14)[:, None]
            d = np.array([np.cos(a), np.sin(a), 0.0])
            pts = p + q * d[None] * 900.0
            out.append(ribbon(pts, width=8.0 + 50.0 * q[:, 0], color=lin("#ffe0b0"),
                              alpha=0.05 * g * (1.0 - q[:, 0]) * (0.6 + 0.4 * (k % 2)), dof=0.0, fog=0.0))
        return out


def _setup(scene):
    m = Mountain()
    scene.add("mother", MotherLight(), reflect=False)
    scene.add("morning star", MorningStar(), reflect=True)
    scene.add("mountain", m, reflect=False, mask=Mask("sky", sky="flat", color="#05061a", source=MountainShape(m),
                                                       grow=4.0, soft=2.0))
    scene.add("embers", Embers(), reflect=True)
    scene.add("gather", Gather(), reflect=True)


LOOKS = dict(
    zion=dict(base="night", sky_top="#03041a", sky_mid="#0a0e38", sky_hor="#241a58", stars=1.0, milky=0.9, clouds=0.0,
              hills=0.0, mist=0.55, mist_color="#2a2260", mist_height=1.0, haze=0.3, haze_color="#1a1650", sun_int=0.0,
              water="#020210", mirror=0.35, ripple=0.4, dust=0.25, bokeh=0.1, dust_color="#ffd9a0",
              dust_color2="#c8b8ff"),
)
P3D = dict(camera=CAMERA, world=dict(looks=LOOKS, look="zion", arch=None, star_turn=lambda t: 0.25 * t), setup=_setup)
