"""Song 06 redesign (concert bible section 0, 2026-12-02): concept stills only, not the film.

"Please, After You": a cold, crowded morning in a dry valley where small lights (no people) push against each other at
one narrow crossing. Three words of Mother's love are given at the key moments of the music, each one fills the
picture in its exact wording and colour, and each visibly turns the valley toward peace:
  Concession     "Please, after you."                          the knot at the crossing untangles; lights pass in turn
  Consideration  "Can I give you a hand with anything?"        a stranded light is lifted out of a crack
  Respect        "I'd love to hear more about your thoughts."  the lights turn toward one another and listen
Stills by time:  t=10 the opening (the cold crowded crossing),  t=20 Concession given,  t=30 the peaceful valley at
the end, just before the Earth.
Render: cd engine && SONG=s06_concept2 FEATURES=<any features.npz> python render.py --stills 10,20,30 --scale 1
"""
import numpy as np

import songs.s03_original as _base

_base.TOTAL = 40.0
_base.NFRAMES = int(round(_base.TOTAL * _base.FPS))
_base.MUSIC_END = 39.0
_base.FADE = _base.Track([(0.0, 1.0), (40.0, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (40.0, 1.0)])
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
from p3d.words import COLORS, GLOWS  # noqa: E402

BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.0
CLAY, CLAY_HI, CLAY_LO, CLAY_COLD = "#c49a78", "#e2c3a2", "#9b7458", "#9c8a80"
GREEN, GREEN2, GOLD = "#9ccb7a", "#6fa65a", "#ffe2a0"
CON, CNS, RES = COLORS["Concession"], COLORS["Consideration"], GLOWS["Respect"]
GAP = np.array([0.0, 0.0, -6.0])          # the one narrow crossing between two stones


def _scene(t):
    return 0 if t < 15 else (1 if t < 25 else 2)


# --------------------------------------------------------------------------------------------- the valley
class Ground:
    """Clay painted in true colour; cold and grey at first, warm once peace has come."""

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
        self.r = np.random.default_rng(2).random(len(xs))[:, None]

    def sample(self, t):
        base = show(CLAY_COLD) if _scene(t) == 0 else show(CLAY)
        return dict(pos=self.pos, size=self.size, color=base * (0.96 + 0.08 * self.r), alpha=1.0, kind="disc",
                    paint=1.0, paint_light=0.0, reflect=False, dof=0)


def _cracks(seed=11):
    rng = np.random.default_rng(seed)
    a, b = [], []

    def grow(p, ang, ln, level):
        if level > 6 or ln < 0.15:
            return
        steps = 5
        for _ in range(steps):
            ang += rng.normal(0, 0.35)
            q = p + ln / steps * np.array([np.cos(ang), 0.0, np.sin(ang)])
            a.append(p.copy())
            b.append(q.copy())
            p = q
        for s in (-1, 1):
            if rng.random() < 0.75:
                grow(p, ang + s * (0.5 + 0.5 * rng.random()), ln * 0.7, level + 1)

    for c in ([0.0, 0.07, -6.0], [-9.0, 0.07, -12.0], [8.0, 0.07, -13.0], [-3.0, 0.07, -22.0], [10.0, 0.07, -26.0]):
        for k in range(6):
            grow(np.array(c), 2 * np.pi * k / 6 + rng.normal(0, 0.3), 6.0 + 3.0 * rng.random(), 0)
    return np.array(a), np.array(b)


CA, CB = _cracks()


class Cracks:
    """Dark cracks dividing the valley; in the peaceful valley they are healed with light and green."""

    def sample(self, t):
        sc = _scene(t)
        out = [dict(pos=CA, pos2=CB, size=0.07, color=show("#4a3020"), alpha=1.0 if sc < 2 else 0.4, kind="line",
                    paint=1.0, paint_light=0.0, reflect=False)]
        if sc == 1:
            near = np.hypot(CA[:, 0] - GAP[0], CA[:, 2] - GAP[2]) < 3.5
            out.append(dict(pos=CA[near], pos2=CB[near], size=0.09, color=lin(CON) * 1.6, alpha=0.9, kind="line",
                            emit=1.8, reflect=False))
        if sc == 2:
            cols = np.array([lin(c) for c in (CON, CNS, RES, GOLD)])
            col = cols[np.arange(len(CA)) % 4]
            out.append(dict(pos=CA, pos2=CB, size=0.12, color=col * 1.3, alpha=0.85, kind="line", emit=1.6,
                            reflect=False))
        return out


class Green:
    """Peace grows: green along the healed cracks (end of the film)."""

    def __init__(self, n=50000):
        rng = np.random.default_rng(5)
        k = rng.integers(0, len(CA), n)
        p = CA[k] + (CB[k] - CA[k]) * rng.random(n)[:, None]
        p[:, 0] += rng.normal(0, 0.7, n)
        p[:, 2] += rng.normal(0, 0.7, n)
        p[:, 1] = 0.065
        self.p = p
        self.c = np.where(rng.random(n)[:, None] < 0.5, show(GREEN), show(GREEN2))

    def sample(self, t):
        if _scene(t) != 2:
            return None
        return dict(pos=self.p, size=0.2, color=self.c, alpha=0.9, kind="disc", paint=1.0, paint_light=0.1,
                    reflect=False, dof=0.3)


class Stones:
    """The two stones of the narrow crossing."""

    def __init__(self):
        rng = np.random.default_rng(1)
        self.parts = []
        for dx in (-1.3, 1.3):
            v = rng.normal(0, 1, (12000, 3))
            v /= np.linalg.norm(v, axis=1, keepdims=True)
            p = v * np.array([0.9, 0.85, 0.9])
            p[:, 1] = np.abs(p[:, 1])
            self.parts.append((GAP + [dx, 0, 0] + p, show("#8d8a86") * (0.75 + 0.35 * rng.random((12000, 1)))))

    def sample(self, t):
        if _scene(t) == 2:
            return None
        return [dict(pos=p, size=0.1, color=c, alpha=1.0, kind="disc", paint=1.0, paint_light=0.0, reflect=False,
                     dof=0, fog=0) for p, c in self.parts]


# ----------------------------------------------------------------------------------------------- the lights
class Lights:
    """Small lights of the valley (no people). Scene 1: crowded and pushing at the narrow crossing, dim and warm-red.
    Scene 2: after "Please, after you.": one by one through the gap in Concession blue. Scene 3: a wide ring, every
    light turned toward the others, listening (Respect), warm and bright."""

    def __init__(self, n=46):
        rng = np.random.default_rng(7)
        self.n = n
        self.j = rng.normal(0, 1, (n, 3))
        self.ph = rng.random(n) * 6.28

    def sample(self, t):
        sc = _scene(t)
        n = self.n
        if sc == 0:
            # two crowds pressing into the gap from both sides
            side = np.where(np.arange(n) % 2 == 0, -1.0, 1.0)
            d = 0.6 + np.abs(self.j[:, 0]) * 1.8
            p = GAP + np.stack([0.5 * self.j[:, 1], 0.5 + 0.35 * np.abs(self.j[:, 2]), side * d], 1)
            col = lin("#e8824a") * 0.9
            a = 0.55
        elif sc == 1:
            u = (np.arange(n) / n)
            z = GAP[2] - 4.0 + 9.0 * u
            p = np.stack([0.15 * np.sin(6.0 * u + 1.0), 0.6 + 0.05 * self.j[:, 0], z], 1)
            col = lin(CON) * 1.5
            a = 0.95
        else:
            ang = 2 * np.pi * np.arange(n) / n
            r = 6.0
            p = np.stack([r * np.cos(ang), 0.7 + 0.05 * self.j[:, 0], -14.0 + r * np.sin(ang) * 0.9], 1)
            col = lin("#fff1d6") * 1.8
            a = 1.0
        return [dict(pos=p, size=0.14, color=col * 2.4, alpha=a, kind="spark", emit=3.0, reflect=False),
                dict(pos=p, size=0.45, color=col * 0.5, alpha=0.35 * a, kind="soft", reflect=False)]


class Listening:
    """Respect: fine arcs of light from each light toward the one speaking at the centre of the ring (scene 3)."""

    def sample(self, t):
        if _scene(t) != 2:
            return None
        n = 46
        ang = 2 * np.pi * np.arange(n) / n
        p0 = np.stack([6.0 * np.cos(ang), np.full(n, 0.7), -14.0 + 5.4 * np.sin(ang)], 1)
        c = np.array([0.0, 1.1, -14.0])
        s = np.linspace(0.15, 0.85, 12)
        pts = (p0[:, None, :] * (1 - s)[None, :, None] + c[None, None, :] * s[None, :, None]).reshape(-1, 3)
        return dict(pos=pts, size=0.12, color=lin(RES) * 2.2, alpha=0.8, kind="spark", emit=1.4, reflect=False)


class Circle:
    """Before the ending: the three words' lights circle the Earth forming above the peaceful valley."""

    def sample(self, t):
        if _scene(t) != 2:
            return None
        out = []
        c = np.array([0.0, 15.0, -24.0])
        for i, col in enumerate((CON, CNS, RES, GOLD, CON, CNS, RES, GOLD, CON)):
            a = 2 * np.pi * i / 9 + 0.4
            s = np.linspace(0, 0.9, 40)
            p = c + np.stack([4.2 * np.cos(a - s), 1.0 * np.sin(a - s), 4.2 * np.sin(a - s)], 1)
            out.append(dict(pos=p, size=0.2, color=lin(col) * 3.0, alpha=np.linspace(1.0, 0.0, 40), kind="spark",
                            emit=3.0, reflect=False))
        return out


# --------------------------------------------------------------------------------------------- the camera
CAMERA = Rig([
    dolly((1.8, 1.9, 1.0), (1.8, 1.9, 1.0), 0.0, 15.0, look=((0.0, 0.8, -6.0), (0.0, 0.8, -6.0)), fov=48.0,
          aperture=0.0, blend=0.0),
    dolly((3.0, 2.2, 3.5), (3.0, 2.2, 3.5), 15.0, 25.0, look=((0.0, 1.6, -7.0), (0.0, 1.6, -7.0)), fov=50.0,
          aperture=0.0, blend=0.0),
    dolly((0.0, 5.0, 4.0), (0.0, 5.0, 4.0), 25.0, 40.0, look=((0.0, 4.5, -18.0), (0.0, 4.5, -18.0)), fov=50.0,
          aperture=0.0, blend=0.0),
], blend=0.0, handheld=0.0)

_COLD = dict(base="day", sky_top="#6f8fb8", sky_mid="#a9bccf", sky_hor="#d9d2cc", sun_color="#f4e6d6",
             sun_int=0.35, sun_el=7.0, sun_az=200.0, sun_glow=0.3, stars=0.0, milky=0.0, clouds=0.55, haze=0.4,
             haze_color="#c9d0d8", mist=0.6, mist_height=1.6, mist_color="#dfe4ea", hill_color="#7d88a0", rays=0.1,
             dust=0.1, exposure=0.66)
_GIVEN = dict(_COLD, sky_top="#7fb0e0", sky_mid="#c0d8ee", sky_hor="#f0e0c8", sun_int=0.6, clouds=0.35, mist=0.35,
              rays=0.35, exposure=0.7)
_PEACE = dict(_COLD, sky_top="#8fc0ea", sky_mid="#d4e6f4", sky_hor="#fbecd8", sun_color="#fff0d6", sun_int=0.8,
              sun_el=18.0, clouds=0.2, mist=0.12, haze=0.25, rays=0.45, dust=0.35, dust_color="#fff8ec",
              dust_color2="#ffe2a0", exposure=0.74)


def _setup(scene):
    from p3d.brand import Globe
    from p3d.words import Word
    scene.add("ground", Ground(), reflect=False, depth_of_field=False)
    scene.add("cracks", Cracks())
    scene.add("green", Green())
    scene.add("stones", Stones())
    scene.add("lights", Lights())
    scene.add("listening", Listening())
    scene.add("circle", Circle())
    scene.add("earth", Globe(pos=(0.0, 15.0, -24.0), radius=2.8, camera=CAMERA, look="day", t_in=25.0, fade=0.01,
                             hearts=False, spin=0.0))
    # the word given at the key moment: large, exact wording and colour, steady on the picture
    w = Word(expr="Concession", ride=(0.5, 0.72, 30.0), face="screen", camera=CAMERA, width=22.0, t_in=15.0,
             t_read0=16.5, t_read1=24.0, t_out=24.9, arrive="reveal", leave="rise", pill=True, paint=CON)
    scene.add("word", w, reflect=False, mask=w.mask())
    scene.add("word light", w.lights, reflect=False)


P3D = dict(
    camera=CAMERA,
    world=dict(looks=dict(cold=_COLD, given=_GIVEN, peace=_PEACE), arch=None, keep_hue=0.6, shore=1500.0,
               look=[(0.0, "cold"), (15.0, "given", 0.0), (25.0, "peace", 0.0)]),
    setup=_setup,
)
