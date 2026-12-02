"""Song 01, All You Stars of Zion: concept stills for "The First Kind Word" (2026-12-02, concert bible section 0:
reflect the campaign). Not a film: three concept moments for project-docs/concert-bible/songs/s01.md, new code.

The concert opens in the dark: the night side of the Earth seen from above, the stars over it, and one small warm
cream light on it, one home. A kind word rises from that home like a glowing speech bubble and becomes a star; a
neighbouring place answers and lights. Kind words pass between places in many languages, carnation petals drift,
and the warm light spreads from one place to the land and to the whole globe: "Where a mother's love reaches, peace
settles." Greeting, Compliment and Encouragement are among the words that carry it.

    t = 30   still 1: Greeting: the first kind word rising from the first home, a neighbour answering
    t = 104  still 2: the climax: Compliment, the light blooming across the land, words passing between places
    t = 172  still 3: before the ending: the whole night side of the Earth glowing warm, ringed with kind words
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
from p3d.words import GLOWS, Word  # noqa: E402

TOTAL = 203.0
NFRAMES = int(round(TOTAL * FPS))  # noqa: F405
BOTTOM_CALM = 0.0
FADE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
TAU = 2.0 * np.pi

EYE = np.array((0.0, 0.0, 0.0))
C = np.array((0.0, -3600.0, -6000.0))        # the Earth's centre (a sphere seen from high above its night side)
R = 5000.0
LOOK = np.array((0.0, 80.0, -2400.0))
CAMERA = Rig([dolly(tuple(EYE), tuple(EYE + (0.0, -20.0, -60.0)), 0.0, TOTAL, look=(tuple(LOOK), tuple(LOOK)),
                    fov=46.0, aperture=0.0, blend=0.0)], blend=1.0, handheld=0.0, min_height=-1e9)

CREAM, GOLD, CORAL, ROSE, LEAF, LAV = (lin(h) for h in ("#fff1d8", "#ffd27a", "#ff8a6a", "#f6a0c0", "#8fd49a",
                                                        "#b8c4ff"))


def ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _face():
    """The direction from the Earth's centre to the point we look at most (the ray 8 degrees below level)."""
    d = np.array((0.0, -np.sin(np.radians(8.0)), -np.cos(np.radians(8.0))))
    b = np.dot(d, -C)
    c = np.dot(C, C) - R * R
    t = -b - np.sqrt(b * b - c)
    hit = t * d
    v = hit - C
    return v / np.linalg.norm(v)


FACE = _face()


def on_earth(lat, lon, h=0.0):
    """A point on the Earth's face toward us: lat/lon in degrees from the point nearest the camera's view."""
    la, lo = np.radians(lat), np.radians(lon)
    # the face we see: around the direction from C toward the look point, tipped toward the camera
    up = np.array((0.0, 1.0, 0.0))
    fwd = FACE
    right = np.cross(up, fwd)
    right /= np.linalg.norm(right)
    up2 = np.cross(fwd, right)
    n = np.cos(la)[..., None] * (np.cos(lo)[..., None] * fwd + np.sin(lo)[..., None] * right) + np.sin(la)[..., None] * up2
    return C + (R + h) * n


HOME = on_earth(6.0, -8.0, 45.0)


class Earth:
    """The night side of the Earth: its dark round shape (mask), the thin glow of its air on the rim (warming
    from cold blue to cream as love spreads) and the warm lights of places, lit one by one from the first home."""

    def __init__(self, n=1600, seed=3):
        r = np.random.default_rng(seed)
        la = r.uniform(-60.0, 70.0, n)
        lo = r.uniform(-75.0, 75.0, n)
        self.p = on_earth(la, lo, 40.0)
        d = np.degrees(np.arccos(np.clip(np.cos(np.radians(la - 6.0)) * np.cos(np.radians(lo + 8.0)), -1, 1)))
        self.lit = 26.0 + 4.0 * d + r.uniform(0.0, 6.0, n)                # spreading out from the first home
        self.lit[np.argmin(np.linalg.norm(self.p - HOME, axis=1))] = 0.0
        self.s = r.random(n)
        # the whole face we see: points of a fine sphere that face the camera (and a little beyond the limb)
        m = 260000
        i = np.arange(m) + 0.5
        phi = np.arccos(1.0 - 2.0 * i / m)
        th = np.pi * (1.0 + 5.0 ** 0.5) * i
        nrm = np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)
        to_eye = (EYE - C) / np.linalg.norm(EYE - C)
        keep = nrm @ to_eye > R / np.linalg.norm(EYE - C) - 0.03
        self.fill = C + R * nrm[keep]
        a = np.linspace(0.0, TAU, 900)
        self.rim_dir = a

    def sample(self, t):
        on = ss(self.lit, self.lit + 2.0, t)
        a = 0.08 + 0.85 * on
        col = np.where(self.s[:, None] < 0.7, CREAM[None], GOLD[None]) * on[:, None] + LAV[None] * 0.25 * (1 - on[:, None])
        out = [dict(pos=self.p, size=8.0 + 18.0 * on, color=col, alpha=a, emit=1.3 + 0.6 * on, kind="soft", dof=0.0,
                    fog=0.0, reflect=False)]
        # the warm glow over the lit land
        lit = self.p[on > 0.5]
        if len(lit):
            out.append(dict(pos=lit[::3], size=220.0, color=lin("#ffe2b8"), alpha=0.05, kind="soft", dof=0.0, fog=0.0,
                            reflect=False))
        # the air on the rim, cold blue at first, cream as love spreads
        warm = float(ss(30.0, 160.0, t))
        e = np.asarray(EYE, np.float64)
        v = C - e
        dist = np.linalg.norm(v)
        f = v / dist
        r_ = np.cross(f, (0.0, 1.0, 0.0))
        r_ /= np.linalg.norm(r_)
        u_ = np.cross(r_, f)
        rr = R * np.sqrt(1.0 - (R / dist) ** 2) * 1.006       # just outside the limb, so the Earth never hides it
        rim = C - f * (R * R / dist) + rr * (np.cos(self.rim_dir)[:, None] * r_ + np.sin(self.rim_dir)[:, None] * u_)
        rc = lin("#5b7cff") * (1 - warm) + lin("#ffe6c0") * warm
        out.append(dict(pos=rim, size=60.0, color=rc, alpha=0.10 + 0.12 * warm, kind="soft", dof=0.0, fog=0.0,
                        reflect=False))
        return out


class EarthShape:
    def __init__(self, e):
        self.e = e

    def sample(self, t):
        return dict(pos=self.e.fill, size=60.0, color=(0, 0, 0), alpha=1.0, kind="soft", dof=0.0, fog=0.0,
                    reflect=False)


class Arcs:
    """Kind words passing between places: arcs of warm light from place to place, a small bright light running
    along each as it is sent."""

    def __init__(self, earth, n=60, seed=7):
        r = np.random.default_rng(seed)
        self.e = earth
        order = np.argsort(earth.lit)
        self.pairs = []
        for k in range(n):
            i = order[1 + k * 6]
            near = np.argsort(np.linalg.norm(earth.p - earth.p[i], axis=1))[1:20]
            j = int(r.choice(near))
            self.pairs.append((int(i), j, max(earth.lit[i], earth.lit[j]) + 1.0 + r.uniform(0, 4)))
        self.cols = [CORAL, ROSE, GOLD, LEAF, LAV]

    def sample(self, t):
        out = []
        q = np.linspace(0.0, 1.0, 24)
        for k, (i, j, t0) in enumerate(self.pairs):
            g = float(ss(t0, t0 + 1.5, t))
            if g <= 0.0:
                continue
            a, b = self.e.p[i], self.e.p[j]
            n = ((a + b) / 2.0 - C)
            n /= np.linalg.norm(n)
            h = 0.35 * np.linalg.norm(b - a)
            pts = a[None] + (b - a)[None] * q[:, None] + n[None] * (h * 4.0 * q * (1 - q))[:, None]
            m = max(2, int(24 * g))
            out.append(ribbon(pts[:m], width=6.0, color=self.cols[k % 5] * 0.8 + 0.2, alpha=0.35, emit=1.2,
                              pulse=(800.0, 120.0, 2.0, 3000.0), dof=0.0, fog=0.0, reflect=False))
        return out


class Bubble:
    """A kind word rising like a glowing speech bubble (rounded, with a little tail) from a place."""

    def __init__(self, at, t0, w, h, color=CREAM, rise=260.0):
        self.at, self.t0, self.w, self.h, self.c, self.rise = np.asarray(at), t0, w, h, color, rise

    def centre(self, t):
        u = float(ss(self.t0, self.t0 + 4.0, t))
        return self.at + np.array((0.0, 1.0, 0.0)) * (200.0 + self.rise * u)

    def sample(self, t):
        g = float(ss(self.t0, self.t0 + 0.8, t))
        if g <= 0.0:
            return None
        c = self.centre(t)
        a = np.linspace(0.0, TAU, 140, endpoint=False)
        x = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.35 * self.w / 2
        y = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.35 * self.h / 2
        tail = np.array([[-self.w * 0.18, -self.h / 2], [-self.w * 0.26, -self.h * 0.95], [-self.w * 0.05, -self.h / 2]])
        xy = np.concatenate([np.stack([x, y], 1), tail])
        pos = c[None] + xy[:, :1] * np.array((1.0, 0.0, 0.0)) + xy[:, 1:] * np.array((0.0, 1.0, 0.0))
        return [dict(pos=pos, size=self.h * 0.06, color=self.c, alpha=0.9 * g, emit=1.5, kind="soft", dof=0.0,
                     fog=0.0, reflect=False),
                dict(pos=c[None], size=self.w * 1.6, color=self.c, alpha=0.06 * g, kind="soft", dof=0.0, fog=0.0,
                     reflect=False)]


class Petals:
    """Carnation petals and small leaves drifting close to the lens, more as love spreads."""

    def __init__(self, n=110, seed=11):
        r = np.random.default_rng(seed)
        self.p = np.stack([r.uniform(-260, 260, n), r.uniform(-160, 160, n), r.uniform(-650, -220, n)], 1)
        self.s = r.random((n, 3))
        self.col = np.where(self.s[:, :1] < 0.42, CORAL[None], np.where(self.s[:, :1] < 0.8, ROSE[None], LEAF[None]))

    def sample(self, t):
        k = np.arange(len(self.s)) / len(self.s)
        on = ss(k * 160.0 + 26.0, k * 160.0 + 30.0, t)
        x = self.p[:, 0] + 18.0 * np.sin(0.3 * t + self.s[:, 0] * 9.0)
        y = (self.p[:, 1] + 160.0 - 14.0 * t * (0.3 + self.s[:, 1])) % 320.0 - 160.0
        pos = np.stack([x, y, self.p[:, 2]], 1)
        rot = np.stack([t * (0.5 + self.s[:, 0]), t * (0.7 + self.s[:, 2])], 1)
        return dict(pos=pos, size=3.5 + 3.0 * self.s[:, 2], color=self.col, alpha=0.55 * on, kind="petal", rot=rot,
                    dof=0.0, fog=0.0, reflect=False)


class Neighbour:
    """The first answer: a neighbouring place lights up when the first kind word reaches it."""

    def sample(self, t):
        p = on_earth(9.0, 12.0, 45.0)
        g = float(ss(29.0, 30.0, t))
        return [dict(pos=HOME[None], size=380.0, color=lin("#ffe2b8"), alpha=0.25, kind="soft", dof=0.0, fog=0.0, reflect=False),
                dict(pos=HOME[None], size=16.0, color=CREAM, alpha=1.0, emit=2.0, kind="spark", dof=0.0, fog=0.0,
                     reflect=False),
                dict(pos=p[None], size=40.0 * g + 1e-3, color=GOLD, alpha=0.3 * g, kind="soft", dof=0.0, fog=0.0,
                     reflect=False)]


def _setup(scene):
    e = Earth()
    scene.add("earth", e, reflect=False, mask=Mask("sky", sky="flat", color="#070a22", source=EarthShape(e), grow=5.0,
                                                    soft=2.0))
    scene.add("arcs", Arcs(e), reflect=False)
    scene.add("neighbour", Neighbour(), reflect=False)
    scene.add("petals", Petals(), reflect=False)
    common = dict(face="screen", camera=CAMERA, arrive="stars", leave="stars", reflect=False, bright=1.0, halo=0.9,
                  sparkle=0.6)
    # the three expressions, large, when the story calls for them
    for name, t0, t1 in (("Greeting", 26.2, 33.8), ("Compliment", 101.94, 108.5), ("Encouragement", 120.58, 127.1)):
        scene.add("word " + name, Word(expr=name, ride=(0.5, 0.79, 40.0), width=26.0, t_in=t0, t_read0=t0 + 1.4,
                                       t_read1=t1, t_out=t1 + 1.6, n=40000, **common), reflect=False)
    # kind words rising from places, in several languages
    bubbles = [(HOME, 26.5, "How are you?", 330.0), (on_earth(9.0, 12.0, 45.0), 29.4, "Gracias", 230.0),
               (on_earth(3.0, -30.0, 45.0), 98.0, "Merci", 210.0), (on_earth(8.0, 28.0, 45.0), 99.5, "Thank you", 280.0),
               (on_earth(-1.0, 12.0, 45.0), 100.5, "Cheer up", 260.0), (on_earth(2.0, -10.0, 45.0), 97.0, "Gracias", 230.0),
               (on_earth(6.0, -44.0, 45.0), 160.0, "Merci", 210.0), (on_earth(4.0, 42.0, 45.0), 162.0, "Cheer up", 260.0),
               (on_earth(-2.0, -24.0, 45.0), 164.0, "How are you?", 330.0)]
    for k, (at, t0, text, w) in enumerate(bubbles):
        b = Bubble(at, t0, w * 2.2, 210.0, rise=160.0)
        scene.add("bubble %d" % k, b, reflect=False)
        scene.add("bubble text %d" % k, Word(label="", lines=[text], pos=b.centre, width=w * 2.2 * 0.72, t_in=t0 + 0.3,
                                             t_read0=t0 + 1.0, t_read1=1e9, t_out=1e9 + 2, color="#fff4e4",
                                             glow="#ffd9a0", n=9000, **common), reflect=False)


LOOKS = dict(night=dict(base="night", sky_top="#030418", sky_mid="#0a0e34", sky_hor="#1a1a48", stars=1.0, milky=0.6,
                        clouds=0.0, hills=0.0, mist=0.0, haze=0.0, sun_int=0.0, mirror=0.0, water="#070a22", dust=0.15, bokeh=0.05))
P3D = dict(camera=CAMERA, world=dict(looks=LOOKS, look="night", arch=None, star_turn=lambda t: 0.2 * t), setup=_setup)
