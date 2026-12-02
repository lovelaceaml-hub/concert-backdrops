"""Song 06 redesign 2 (concert bible section 0, "reflect the campaign", 2026-12-02): concept stills only.

"Where a Mother's Love Reaches": a hillside village waking on a warm cream morning. Love begins in one home (one warm
window, one carnation on the sill); the carnation gives its seeds away like a grain; carried on the morning air they
land at the neighbours' doors, carnations bloom, windows warm, and kind words pass from window to window in many
languages, street by street, until the whole valley and then the world is in bloom. Concession, Consideration and
Respect appear where the story calls for them (a narrow lane where two streams of petals meet; a branch bowed under
its load lifted by its neighbours; the orchard meadow where words from every lane are heard).
Stills by time:  t=10 the first home,  t=20 the lane where "Please, after you." is said,  t=30 the valley in bloom
rising to the heart that holds the globe.
Render: cd engine && SONG=s06_concept3 FEATURES=<any features.npz> python render.py --stills 10,20,30 --scale 1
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
from p3d.words import COLORS  # noqa: E402

BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.0
CREAM, MEADOW, MEADOW2 = "#efe2c8", "#a9c98a", "#8cb874"
CORAL, ROSE, GOLD, LEAF, LAV = "#f2846e", "#ee7fa4", "#f6c75a", "#7fb069", "#a9b6e8"
WALLS = ["#f7ecd9", "#f3e1cf", "#efe6da", "#f6e7d0"]
ROOFS = ["#d9826a", "#c97a6a", "#b98a7a", "#d79a7a"]


def _scene(t):
    return 0 if t < 15 else (1 if t < 25 else 2)


def _h(i, s):
    return float(np.random.default_rng(1000 * s + i).random())


# ------------------------------------------------------------------------------------------- the land
class Land:
    """A gentle hillside of morning meadow, painted in true colour, rising away from the camera."""

    def __init__(self):
        xs, zs, ss = [], [], []
        z = 10.0
        while z > -900.0:
            step = 0.25 + 0.035 * max(-z, 0.0)
            half = 30.0 + 1.5 * max(-z, 0.0)
            x = -half
            while x < half:
                xs.append(x + 0.4 * step * np.sin(13.0 * x + 7.0 * z))
                zs.append(z)
                ss.append(step * 2.4)
                x += step
            z -= step
        x, z = np.array(xs), np.array(zs)
        self.pos = np.stack([x, self.height(x, z), z], 1)
        self.size = np.array(ss)
        r = np.random.default_rng(2).random(len(x))[:, None]
        self.col = show(MEADOW) * (1 - r * 0.5) + show(MEADOW2) * (r * 0.5)

    @staticmethod
    def height(x, z):
        return 0.04 * np.maximum(-z, 0) + 0.8 * np.sin(0.05 * x) * np.clip(-z / 30.0, 0, 1)

    def sample(self, t):
        return dict(pos=self.pos, size=self.size, color=self.col, alpha=1.0, kind="disc", paint=1.0,
                    paint_light=0.0, reflect=False, dof=0)


def _house(c, w, d, h, seed):
    """Points on a small house: walls, a pitched roof and two windows (indices of window points returned)."""
    rng = np.random.default_rng(seed)
    pts, kind = [], []
    n = 5000
    # walls
    u = rng.random((n, 2))
    face = rng.integers(0, 4, n)
    x = np.where(face < 2, (u[:, 0] - 0.5) * w, np.where(face == 2, -w / 2, w / 2))
    zz = np.where(face == 0, d / 2, np.where(face == 1, -d / 2, (u[:, 0] - 0.5) * d))
    y = u[:, 1] * h
    pts.append(np.stack([x, y, zz], 1))
    kind.append(np.zeros(n))
    # roof
    m = 4000
    u = rng.random((m, 2))
    side = np.where(rng.random(m) < 0.5, -1, 1)
    rx = (u[:, 0] - 0.5) * (w + 0.3)
    rz = side * u[:, 1] * (d / 2 + 0.15)
    ry = h + (1 - u[:, 1]) * 0.55 * h
    pts.append(np.stack([rx, ry, rz], 1))
    kind.append(np.ones(m))
    # windows on the front
    k = 600
    for wx in (-0.25 * w, 0.25 * w):
        u = rng.random((k, 2))
        pts.append(np.stack([wx + (u[:, 0] - 0.5) * 0.22 * w, 0.45 * h + u[:, 1] * 0.28 * h, np.full(k, d / 2 + 0.01)], 1))
        kind.append(np.full(k, 2))
    P = np.concatenate(pts) + np.asarray(c)
    return P, np.concatenate(kind)


class Village:
    """Small cream houses with warm roofs on the hillside. Lit windows: the first home only at the start; the
    neighbours as the love reaches them; every home at the end."""

    def __init__(self):
        rng = np.random.default_rng(4)
        self.houses = []
        spots = [(0.0, -6.0)] + [(rng.uniform(-22, 22), -rng.uniform(9, 70)) for _ in range(34)]
        for i, (x, z) in enumerate(spots):
            y = float(Land.height(np.array([x]), np.array([z]))[0])
            s = 1.0 if i else 1.15
            P, K = _house((x, y, z), 2.2 * s, 2.0 * s, 1.5 * s, 10 + i)
            d = np.hypot(x, z + 6.0)
            self.houses.append((P, K, WALLS[i % 4], ROOFS[i % 4], d))

    def sample(self, t):
        sc = _scene(t)
        reach = {0: 0.5, 1: 18.0, 2: 1e9}[sc]
        out = []
        for P, K, wall, roof, d in self.houses:
            out.append(dict(pos=P[K == 0], size=0.07, color=show(wall), alpha=1.0, kind="disc", paint=1.0,
                            paint_light=0.0, reflect=False, dof=0.4))
            out.append(dict(pos=P[K == 1], size=0.08, color=show(roof), alpha=1.0, kind="disc", paint=1.0,
                            paint_light=0.0, reflect=False, dof=0.4))
            lit = d < reach
            win = P[K == 2]
            out.append(dict(pos=win, size=0.06, color=show("#ffd89a") if lit else show("#8a8e9a"), alpha=1.0,
                            kind="disc", paint=1.0, paint_light=0.6 if lit else 0.0, reflect=False, dof=0.4))
            if lit:
                out.append(dict(pos=win[::40], size=0.6, color=lin("#ffcf8a") * 0.8, alpha=0.5, kind="soft",
                                reflect=False))
        return out


# --------------------------------------------------------------------------------------------- carnations
def _carnation(center, r, seed, n=420):
    """A ruffled carnation head: frilled petals in rings, as points."""
    rng = np.random.default_rng(seed)
    a = rng.random(n) * 2 * np.pi
    rr = r * np.sqrt(rng.random(n))
    frill = 1.0 + 0.18 * np.sin(14 * a + 3 * rr / r)
    p = np.stack([rr * frill * np.cos(a), 0.35 * r * (1 - (rr / r) ** 2) + 0.08 * r * np.sin(9 * a), rr * frill * np.sin(a)], 1)
    return center + p, rr / r


class Carnations:
    """Carnations in coral, rose and cream: one on the first sill at the start, blooming at every door the love
    reaches, and across the whole hillside at the end."""

    def __init__(self):
        rng = np.random.default_rng(6)
        self.f = []
        sill = (0.0, 1.25 * 0.45 + Land.height(np.array([0.0]), np.array([-6.0]))[0] + 0.05, -6.0 + 1.16)
        spots = [sill]
        for _ in range(700):
            x, z = rng.uniform(-24, 24), -rng.uniform(-2, 70)
            spots.append((x, float(Land.height(np.array([x]), np.array([z]))[0]) + 0.35, z))
        cols = [CORAL, ROSE, "#f7d6c8", GOLD]
        for i, c in enumerate(spots):
            r = 0.3 if i == 0 else 0.13 + 0.05 * rng.random()
            P, rr = _carnation(np.array(c), r, 30 + i)
            col = cols[0] if i == 0 else cols[int(rng.integers(0, 4))]
            self.f.append((P, rr, col, np.hypot(c[0], c[2] + 6.0)))

    def sample(self, t):
        sc = _scene(t)
        reach = {0: 0.0, 1: 18.0, 2: 1e9}[sc]
        out = []
        for i, (P, rr, col, d) in enumerate(self.f):
            if i > 0 and d > reach:
                continue
            c = show(col) * (0.8 + 0.35 * rr[:, None])
            out.append(dict(pos=P, size=0.035, color=c, alpha=1.0, kind="disc", paint=1.0, paint_light=0.25,
                            reflect=False, dof=0.5))
            stem = np.linspace(P.mean(0) - [0, 0.4, 0], P.mean(0), 10)
            out.append(dict(pos=stem[:-1], pos2=stem[1:], size=0.02, color=show(LEAF), alpha=1.0, kind="line",
                            paint=1.0, paint_light=0.2, reflect=False))
        return out


class Petals:
    """Petals and leaves drifting on the morning air; seeds of light carried from the first carnation."""

    def __init__(self, n=900):
        rng = np.random.default_rng(9)
        self.p = np.stack([rng.uniform(-14, 14, n), rng.uniform(0.5, 7, n), rng.uniform(-30, 2, n)], 1)
        self.c = np.array([show([CORAL, ROSE, "#f7d6c8", LEAF, GOLD][i]) for i in rng.integers(0, 5, n)])
        self.rot = rng.random((n, 2)) * 6.28

    def sample(self, t):
        sc = _scene(t)
        k = {0: 0.25, 1: 0.6, 2: 1.0}[sc]
        m = int(len(self.p) * k)
        out = [dict(pos=self.p[:m], size=0.09, color=self.c[:m], alpha=1.0, kind="petal", rot=self.rot[:m],
                    paint=1.0, paint_light=0.3, reflect=False)]
        if sc == 0:     # the seeds leaving the first carnation, drifting toward the neighbours
            s = np.linspace(0, 1, 40)
            path = np.stack([3.0 * s + 0.3 * np.sin(9 * s), 0.9 + 1.5 * np.sin(np.pi * s), -4.9 - 9.0 * s], 1)
            out.append(dict(pos=path, size=0.07, color=lin(GOLD) * 2.4, alpha=np.linspace(1, 0.3, 40), kind="spark",
                            emit=2.4, reflect=False))
        return out


# ------------------------------------------------------------------------------------ kind words in bubbles
class Bubble:
    """A speech bubble (soft cream rounded shape with a tail) standing in the world, facing the camera."""
    wants_camera = True

    def __init__(self, pos, w, h, scenes, tint="#fffaf0"):
        self.pos, self.w, self.h, self.scenes, self.tint = np.asarray(pos, float), w, h, scenes, tint
        rng = np.random.default_rng(int(abs(pos[0]) * 100 + abs(pos[2]) * 10))
        u = rng.random((2600, 2)) * 2 - 1
        rx, ry = 1.0, 1.0
        k = (np.abs(u[:, 0]) ** 4 + np.abs(u[:, 1]) ** 4) < 1.0
        self.uv = u[k] * [w / 2, h / 2]
        tail = rng.random((200, 2))
        self.tail = np.stack([-0.15 * w + 0.12 * w * tail[:, 0] * (1 - tail[:, 1]), -h / 2 - 0.25 * h * tail[:, 1]], 1)

    def sample(self, t, cam):
        if _scene(t) not in self.scenes:
            return None
        R, U, F = cam.basis()
        uv = np.concatenate([self.uv, self.tail])
        p = self.pos[None] + uv[:, :1] * R[None] + uv[:, 1:] * U[None] + F[None] * 0.5
        return dict(pos=p, size=0.06 * max(self.w, 1.0), color=show(self.tint), alpha=0.92, kind="disc", paint=1.0,
                    paint_light=0.0, reflect=False, dof=0)


CJK = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"   # Korean and Japanese letters (concept stills only)
KIND_WORDS = [  # (text, position, width, height, scenes)
    ("Good morning", (-1.4, 3.3, -5.0), 2.4, 0.85, (0,)),
    ("고마워요", (5.0, 3.2, -14.0), 2.0, 0.85, (0,)),
    ("고마워요", (6.5, 3.6, -16.0), 2.0, 0.85, (2,)),
    ("Gracias", (-6.0, 3.6, -18.0), 2.0, 0.85, (2,)),
    ("Después de usted", (-5.2, 4.2, -10.0), 4.2, 0.95, (1,)),
    ("먼저 가세요", (5.6, 4.0, -12.0), 2.6, 0.9, (1,)),
    ("Cheer Up", (8.0, 4.6, -24.0), 2.0, 0.85, (2,)),
    ("ありがとう", (-9.0, 4.2, -26.0), 2.4, 0.85, (2,)),
]


class LightStreams:
    """The lane: two streams of petals and light meet at a narrow bridge; one waits and the other goes first."""

    def sample(self, t):
        if _scene(t) != 1:
            return None
        out = []
        gap = np.array([0.0, 0.6, -9.0])
        s = np.linspace(0, 1, 90)
        for side, go, col in ((-1, True, COLORS["Concession"]), (1, False, CORAL)):
            start = gap + [side * 7.0, 0.4, 3.0]
            path = start[None] * (1 - s)[:, None] + gap[None] * s[:, None]
            path[:, 1] += 0.4 * np.sin(np.pi * s)
            if not go:
                path = path[s < 0.78]
            out.append(dict(pos=path, size=0.14, color=lin(col) * 2.0, alpha=0.9, kind="spark", emit=2.0,
                            reflect=False))
            if go:
                on = gap[None] + np.stack([0.4 * np.sin(5 * s), 0.3 * s, -6.0 * s], 1)
                out.append(dict(pos=on, size=0.14, color=lin(col) * 2.0, alpha=0.9 * (1 - s), kind="spark", emit=2.0,
                                reflect=False))
        return out


class Rise:
    """The end: the valley's light and petals rise to a heart holding the globe."""

    def __init__(self, n=1800):
        rng = np.random.default_rng(12)
        self.u = rng.random(n)
        self.a = rng.random(n) * 6.28
        self.c = np.array([lin([CORAL, ROSE, GOLD, LEAF, LAV][i]) for i in rng.integers(0, 5, n)])

    def sample(self, t):
        if _scene(t) != 2:
            return None
        y = 2.0 + 14.0 * self.u
        r = 9.0 * (1 - self.u) + 0.6
        ang = self.a + 4.0 * self.u
        p = np.stack([r * np.cos(ang), y, -24.0 + r * np.sin(ang)], 1)
        return dict(pos=p, size=0.08, color=self.c * 1.6, alpha=0.8, kind="spark", emit=1.6, reflect=False)


CAMERA = Rig([
    dolly((3.2, 2.0, 1.6), (3.2, 2.0, 1.6), 0.0, 15.0, look=((0.0, 1.5, -6.0), (0.0, 1.5, -6.0)), fov=46.0,
          aperture=0.0, blend=0.0),
    dolly((0.0, 3.6, 4.0), (0.0, 3.6, 4.0), 15.0, 25.0, look=((0.0, 2.4, -10.0), (0.0, 2.4, -10.0)), fov=50.0,
          aperture=0.0, blend=0.0),
    dolly((0.0, 7.0, 2.0), (0.0, 7.0, 2.0), 25.0, 40.0, look=((0.0, 10.0, -24.0), (0.0, 10.0, -24.0)), fov=52.0,
          aperture=0.0, blend=0.0),
], blend=0.0, handheld=0.0)

_CREAM = dict(base="cream", sky_top="#a9d2f0", sky_mid="#f3e6d4", sky_hor="#fbefe0", sun_color="#fff3dc",
              sun_int=0.7, sun_el=14.0, sun_az=160.0, sun_glow=0.6, stars=0.0, milky=0.0, clouds=0.25, haze=0.3,
              haze_color="#f3e8d8", mist=0.25, mist_height=1.4, mist_color="#f6efe4", hill_color="#b9c7a8",
              rays=0.3, dust=0.35, dust_color="#fff8ec", dust_color2="#f6c75a", exposure=0.74)


def _setup(scene):
    from p3d.brand import Globe
    from p3d.words import Word
    scene.add("land", Land(), reflect=False, depth_of_field=False)
    scene.add("village", Village())
    scene.add("carnations", Carnations())
    scene.add("petals", Petals())
    scene.add("streams", LightStreams())
    scene.add("rise", Rise())
    for i, (txt, pos, w, h, scs) in enumerate(KIND_WORDS):
        scene.add("bubble %d" % i, Bubble(pos, w, h, scs))
        t0 = {0: 0.0, 1: 15.0, 2: 25.0}[scs[0]]
        t1 = {0: 15.0, 1: 25.0, 2: 40.0}[scs[-1]]
        wd = Word(label="", lines=[txt], pos=tuple(np.asarray(pos) + [0, 0.02, 0.05]), face="screen", camera=CAMERA,
                  width=0.62 * w, t_in=t0, t_read0=t0 + 0.01, t_read1=t1 - 0.02, t_out=t1 - 0.01, arrive="reveal",
                  leave="fade", paint="#5a4a6a", reflect=False,
                  font=CJK if any(ord(ch) > 0x2E80 for ch in txt) else None)
        scene.add("bubble word %d" % i, wd, reflect=False, mask=wd.mask())
    w = Word(expr="Concession", ride=(0.5, 0.74, 30.0), face="screen", camera=CAMERA, width=20.0, t_in=15.0,
             t_read0=16.5, t_read1=24.0, t_out=24.9, arrive="reveal", leave="rise", pill=True, paint=COLORS["Concession"])
    scene.add("word", w, reflect=False, mask=w.mask())
    scene.add("word light", w.lights, reflect=False)
    scene.add("earth", Globe(pos=(0.0, 16.0, -24.0), radius=2.4, camera=CAMERA, look="day", t_in=25.0, fade=0.01,
                             hearts=False, spin=0.0))
    from p3d.brand_hearts import heart_points
    hp = heart_points(1400, fill=False, seed=3)

    class Heart:
        def sample(self, t):
            if _scene(t) != 2:
                return None
            p = np.stack([hp[:, 0] * 6.5, 16.0 - 0.4 + hp[:, 1] * 6.5, np.full(len(hp), -24.4)], 1)
            return dict(pos=p, size=0.22, color=lin(ROSE) * 2.6, alpha=1.0, kind="spark", emit=1.8, reflect=False)

    scene.add("heart", Heart())


P3D = dict(camera=CAMERA, world=dict(looks=dict(cream=_CREAM), arch=None, keep_hue=0.6, shore=1500.0, look="cream"),
           setup=_setup)
