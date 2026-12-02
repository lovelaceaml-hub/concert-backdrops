"""Song 06 fresh design (concert bible, 2026-12-02): concept stills only, not the film.

"The Seed That Waters the Wilderness": a dry morning valley of cracked clay. One grain of light falls into a crack and
breaks open; its roots of light run through every crack and become living water; the wilderness blooms in the nine
colours and its fragrance rises to the Earth. Concession: two streams meet at a narrow gap and one waits and lets
the other go first.

Three stills, chosen by time:  t=10 the opening of the world,  t=20 the biggest moment,  t=30 just before the ending.
Render:  cd engine && SONG=s06_concept FEATURES=<any features.npz> python render.py --stills 10,20,30 --scale 1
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

from p3d import Mask, lin, show  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from p3d.words import COLORS, LABELS  # noqa: E402

BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.0
NINE = [COLORS[k] for k in LABELS]
CLAY, CLAY_HI, CLAY_LO = "#c49a78", "#e2c3a2", "#9b7458"
GREEN, WATER, GOLD = "#9ccb7a", "#9fe0f0", "#ffe2a0"


def _scene(t):
    return 0 if t < 15 else (1 if t < 25 else 2)


def _ss(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3 - 2 * u)


# --------------------------------------------------------------------------------------------- the ground
class Ground:
    """The valley floor: warm clay seen from low, the dots finer near the camera."""

    static = True

    def __init__(self):
        xs, zs, ss = [], [], []
        z = 6.0
        while z > -1500.0:
            step = 0.22 + 0.035 * max(-z, 0.0)
            half = 30.0 + 1.6 * max(-z, 0.0)
            x = -half
            while x < half:
                xs.append(x + 0.4 * step * np.sin(13.0 * x + 7.0 * z))
                zs.append(z)
                ss.append(step * 2.0)
                x += step
            z -= step
        self.pos = np.stack([np.array(xs), np.full(len(xs), 0.0), np.array(zs)], 1)
        self.size = np.array(ss) * 1.25
        r = np.random.default_rng(2).random(len(xs))[:, None]
        self.col = show(CLAY) * (0.9 + 0.2 * r)

    def sample(self, t):
        return dict(pos=self.pos, size=self.size, color=self.col, alpha=1.0, kind="disc", paint=1.0,
                    paint_light=0.0, reflect=False, dof=0)


class ClayGrain:
    """Texture over the clay: lighter and darker flecks painted in true colour near the camera."""

    def __init__(self, n=60000):
        rng = np.random.default_rng(3)
        z = -np.abs(rng.exponential(14.0, n)) + 5.0
        x = rng.uniform(-1.0, 1.0, n) * (18.0 + 0.9 * np.abs(z))
        self.p = np.stack([x, np.full(n, 0.05), z], 1)
        tone = rng.random(n)
        self.c = np.where(tone[:, None] < 0.5, show(CLAY_HI), show(CLAY_LO))
        self.s = 0.04 + 0.03 * rng.random(n) + 0.004 * np.abs(z)

    def sample(self, t):
        return dict(pos=self.p, size=self.s * 1.6, color=self.c, alpha=0.8, kind="disc", paint=1.0, paint_light=0.1,
                    reflect=False)


def _cracks(seed=11, n_roots=7, depth=7):
    """A branching crack network from the place the grain falls (polyline segments, with their distance along
    the crack from the centre, so light can run outward through them)."""
    rng = np.random.default_rng(seed)
    a, b, d = [], [], []

    def grow(p, ang, length, dist, level):
        if level > depth or length < 0.15:
            return
        steps = int(4 + 3 * rng.random())
        for _ in range(steps):
            ang += rng.normal(0, 0.35)
            q = p + length / steps * np.array([np.cos(ang), 0.0, np.sin(ang)])
            a.append(p.copy())
            b.append(q.copy())
            d.append(dist)
            dist += length / steps
            p = q
        for s in (-1, 1):
            if rng.random() < 0.75:
                grow(p, ang + s * (0.5 + 0.5 * rng.random()), length * (0.62 + 0.2 * rng.random()), dist, level + 1)

    c = np.array([0.0, 0.07, -7.0])
    for k in range(n_roots):
        grow(c, 2 * np.pi * k / n_roots + rng.normal(0, 0.2), 7.0 + 4.0 * rng.random(), 0.0, 0)
    return np.array(a), np.array(b), np.array(d)


CA, CB, CD = _cracks()


class Cracks:
    """The cracks of the dry clay: dark lines at first; then roots of light run through them and they fill with
    living water (scene 2 and 3)."""

    def sample(self, t):
        sc = _scene(t)
        out = [dict(pos=CA, pos2=CB, size=0.07, color=show("#4a3020"), alpha=1.0, kind="line", paint=1.0,
                    paint_light=0.0, reflect=False)]
        if sc == 0:
            lit = CD < 4.0
            out.append(dict(pos=CA[lit], pos2=CB[lit], size=0.06, color=lin(GOLD) * 2.4,
                            alpha=1.0 - CD[lit] / 4.0, kind="line", emit=2.0, reflect=False))
        else:
            out.append(dict(pos=CA, pos2=CB, size=0.06, color=lin(WATER) * 1.4, alpha=0.9, kind="line", emit=1.6,
                            reflect=False))
            out.append(dict(pos=CA, pos2=CB, size=0.02, color=lin("#fff6d8") * 2.2, alpha=0.8, kind="line",
                            emit=2.0, reflect=False))
            # the water carries the nine colours: each root's light in one campaign colour
            col = np.array([lin(NINE[int(d * 1.7) % 9]) for d in CD])
            out.append(dict(pos=CA, pos2=CB, size=0.16, color=col * 1.6, alpha=0.75, kind="line", emit=1.8,
                            reflect=False))
        return out


# ------------------------------------------------------------------------------------- the grain and its sprout
class Grain:
    def sample(self, t):
        if _scene(t) != 0:
            return None
        p = np.array([[0.0, 1.1, -7.0]])
        trail = np.array([[0.0, 1.1 + 0.08 * k, -7.0 + 0.02 * k] for k in range(1, 18)])
        return [dict(pos=p, size=0.12, color=lin(GOLD) * 3.0, alpha=1.0, kind="spark", emit=4.0),
                dict(pos=p, size=1.1, color=lin(GOLD) * 0.8, alpha=0.4, kind="soft"),
                dict(pos=trail, size=0.04, color=lin(GOLD) * 1.6, alpha=np.linspace(0.7, 0.0, 17), kind="soft")]


# ------------------------------------------------------------------------------------------------ the flowers
class Meadow:
    """The wilderness in bloom: small flowers in the nine colours, green shoots, opening outward from the cracks."""

    def __init__(self, n=2500):
        rng = np.random.default_rng(5)
        k = rng.integers(0, len(CA), n)
        u = rng.random(n)[:, None]
        base = CA[k] + (CB[k] - CA[k]) * u
        spread = 0.25 + 0.06 * CD[k]
        base[:, 0] += rng.normal(0, 1, n) * spread
        base[:, 2] += rng.normal(0, 1, n) * spread
        far = np.stack([rng.uniform(-60, 60, 3000), np.zeros(3000), -rng.exponential(40.0, 3000) - 12.0], 1)
        self.base = np.concatenate([base, far])
        self.base[:, 1] = 0.06
        g = rng.integers(0, len(CA), 40000)
        gu = rng.random(40000)[:, None]
        gp = CA[g] + (CB[g] - CA[g]) * gu
        gs = 0.35 + 0.08 * CD[g]
        gp[:, 0] += rng.normal(0, 1, 40000) * gs
        gp[:, 2] += rng.normal(0, 1, 40000) * gs
        gp[:, 1] = 0.065
        self.grass = gp
        self.grass_c = np.where(rng.random(40000)[:, None] < 0.5, show('#8fc06a'), show('#6fa65a'))
        m = len(self.base)
        self.h = 0.12 + 0.25 * rng.random(m)
        self.col = np.array([show(NINE[i]) for i in rng.integers(0, 9, m)])
        self.white = rng.random(m) < 0.25
        self.col[self.white] = show("#fff7ea")

    def sample(self, t):
        if _scene(t) == 0:
            return None
        stem_top = self.base + np.stack([np.zeros(len(self.h)), self.h, np.zeros(len(self.h))], 1)
        return [dict(pos=self.grass, size=0.16, color=self.grass_c, alpha=0.9, kind='disc', paint=1.0,
                     paint_light=0.15, reflect=False),
                dict(pos=self.base, pos2=stem_top, size=0.012, color=show(GREEN), alpha=0.9, kind="line", paint=1.0,
                     paint_light=0.2, reflect=False),
                dict(pos=stem_top, size=0.08 + 0.0 * self.h, color=self.col, alpha=1.0, kind="disc", paint=1.0,
                     paint_light=0.35, reflect=False),
                dict(pos=stem_top[::3], size=0.05, color=lin("#fff2d0") * 1.2, alpha=0.6, kind="spark", emit=1.4,
                     twinkle=0.6, backlight=1.0, reflect=False)]


class Pollen:
    """The fragrance: pollen of light in the nine colours rising in a turning column (scene 2), spiralling up to
    the Earth (scene 3)."""

    def __init__(self, n=1300):
        rng = np.random.default_rng(9)
        self.u = rng.random(n)
        self.a = rng.random(n) * 2 * np.pi
        self.r = rng.random(n)
        self.c = np.array([lin(NINE[i]) for i in rng.integers(0, 9, n)])

    def sample(self, t):
        sc = _scene(t)
        if sc == 0:
            return None
        if sc == 1:
            y = 0.3 + 14.0 * self.u ** 1.3
            r = (0.4 + 2.5 * self.u) * (0.4 + 0.6 * self.r) + 6.0 * self.r * (1 - self.u)
            ang = self.a + 3.0 * self.u
            p = np.stack([r * np.cos(ang), y, -7.0 + r * np.sin(ang)], 1)
        else:
            y = 0.5 + 16.0 * self.u
            r = (7.0 * (1 - self.u) + 0.5) * (0.6 + 0.4 * self.r)
            ang = self.a + 6.0 * self.u
            p = np.stack([r * np.cos(ang), y, -22.0 + r * np.sin(ang)], 1)
        k = 1.1 if sc == 1 else 2.2
        return dict(pos=p, size=0.07, color=self.c * k, alpha=0.85, kind="spark", emit=1.8, twinkle=0.5,
                    reflect=False)


# --------------------------------------------------------------------------------------- the ending: the Earth
class Circle:
    """The nine expression lights circling the Earth before it becomes the emblem (scene 3)."""

    def sample(self, t):
        if _scene(t) != 2:
            return None
        out = []
        c = np.array([0.0, 16.0, -22.0])
        for i, lab in enumerate(LABELS):
            a = 2 * np.pi * i / 9 + 0.4
            s = np.linspace(0, 0.9, 40)
            p = c + np.stack([4.6 * np.cos(a - s), 1.1 * np.sin(a - s), 4.6 * np.sin(a - s)], 1)
            out.append(dict(pos=p, size=0.22, color=lin(COLORS[lab]) * 3.0, alpha=np.linspace(1.0, 0.0, 40),
                            kind="spark", emit=3.0, reflect=False))
            out.append(dict(pos=p[:1], size=1.2, color=lin(COLORS[lab]) * 1.2, alpha=0.6, kind="soft", reflect=False))
        return out


# --------------------------------------------------------------------------------------------- the camera
CAMERA = Rig([
    dolly((0.8, 2.4, 1.0), (0.8, 2.4, 1.0), 0.0, 15.0, look=((0.0, 2.2, -14.0), (0.0, 2.2, -14.0)), fov=50.0,
          aperture=0.01, blend=0.0),
    dolly((3.0, 3.6, 5.0), (3.0, 3.6, 5.0), 15.0, 25.0, look=((0.0, 2.6, -12.0), (0.0, 2.6, -12.0)), fov=50.0,
          aperture=0.0, blend=0.0),
    dolly((0.0, 6.0, 12.0), (0.0, 6.0, 12.0), 25.0, 40.0, look=((0.0, 11.0, -22.0), (0.0, 11.0, -22.0)), fov=48.0,
          aperture=0.0, blend=0.0),
], blend=0.0, handheld=0.0)

_MORNING = dict(base="day", sky_top="#7fb6e6", sky_mid="#c6dff2", sky_hor="#f6e2c4", sun_color="#fff0d6",
                sun_int=0.6, sun_el=13.0, sun_az=200.0, sun_glow=0.5, stars=0.0, milky=0.0, clouds=0.25,
                haze=0.25, haze_color="#e3e9f1", mist=0.3, mist_height=1.6, mist_color="#eef2f6",
                hill_color="#8a9cc0", rays=0.35, dust=0.3, dust_color="#fff8ec", dust_color2="#ffe2a0", exposure=0.72)
_BLOOM = dict(_MORNING, sun_el=17.0, sun_int=0.75, rays=0.55, mist=0.15, sky_hor="#fbe9cf", dust=0.5)
_END = dict(_MORNING, sun_el=20.0, mist=0.2, sky_top="#8fc0ea", sky_hor="#fbecd8")


def _setup(scene):
    from p3d.brand import Globe
    scene.add("ground", Ground(), reflect=False, depth_of_field=False)
    scene.add("clay", ClayGrain())
    scene.add("cracks", Cracks())
    scene.add("grain", Grain())
    scene.add("meadow", Meadow())
    scene.add("pollen", Pollen())
    scene.add("circle", Circle())
    scene.add("earth", Globe(pos=(0.0, 16.0, -22.0), radius=3.2, camera=CAMERA, look="day", t_in=25.0, fade=0.01,
                             hearts=False, spin=0.0))


P3D = dict(
    camera=CAMERA,
    world=dict(looks=dict(morning=_MORNING, bloom=_BLOOM, end=_END), arch=None, keep_hue=0.6, shore=1500.0,
               look=[(0.0, "morning"), (15.0, "bloom", 0.0), (25.0, "end", 0.0)]),
    setup=_setup,
)
