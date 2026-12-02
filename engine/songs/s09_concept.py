"""Song 9, Let's Save the World: concept stills for the campaign redesign (project-docs/concert-bible/songs/s09.md,
2026-12-02, bible section 0: "Where a mother's love reaches, peace settles").

One small home on a hill in warm bright day, a carnation in its window. Kind words float out of it as speech
bubbles (in many languages) to the next home, the next village, the next land; where they land, blossom, leaves
and warm light settle, until the heart holds the whole world.

Not the film: three moments, at fixed times of this file (not song time):
  t = 10   the opening of the world: the first home and its carnation; Greeting is given and the first bubbles float
           out toward the neighbouring homes
  t = 20   the biggest moment (the last chorus peak): high over countryside, villages and towns all in blossom,
           bubbles in many languages crossing between them; Concession, "Please, after you."
  t = 30   just before the ending: the whole Earth in bright day held in a heart of light, petals and bubbles round it

    SONG=s09_concept python render.py --stills 10,20,30 --outdir ...
"""
import math
import os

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
_P["Greeting"].update(form=6.0, hold=16.0, star=1e9, color="#EA5A5E", glow="#ffffff", size=170, arrive=18.5)
_P["Concession"].update(form=16.0, hold=21.0, star=1e9, color="#62B2FA", glow="#ffffff", size=170, arrive=23.5)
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
FOUR = ["#EA5A5E", "#F2B25E", "#5ABA5A", "#62B2FA"]           # Greeting, Gratitude, Inclusiveness, Concession
WARM = ["#F2875A", "#EE8FA8", "#F6CE46", "#7CC46E", "#9FB4F2"]  # coral, rose, golden, leaf, lavender blue
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _hold(p, look, t0, t1, fov=48.0):
    return dolly(p, p, t0, t1, look=(look, look), fov=fov, aperture=0.0, blend=0.0)


CAMERA = Rig([
    _hold((3.0, 2.6, 15.0), (-2.0, 2.4, -20.0), 0.0, 15.0, fov=50.0),
    _hold((0.0, 70.0, 80.0), (0.0, 0.0, -40.0), 15.0, 25.0, fov=58.0),
    _hold((0.0, -120.0, 300.0), (0.0, -170.0, -260.0), 25.0, 40.0, fov=56.0),
], blend=0.0, handheld=0.0)


def _win(a, b, t):
    return 1.0 if a <= t < b else 0.0


# ---------------------------------------------------------------------------------------------- the pieces
def house(at, scale=1.0, yaw=0.0, n=12000, seed=0, glow=1.0):
    """A small home of points: cream walls, a rose terracotta roof, warm windows."""
    r = np.random.default_rng(seed)
    w, d, h = 2.0, 1.6, 1.3
    P, C = [], []
    for _ in range(n):
        f = r.integers(5)
        if f < 4:
            u, v = r.random(), r.random()
            if f == 0:
                p = (w * (u - .5), h * v, d / 2)
            elif f == 1:
                p = (w * (u - .5), h * v, -d / 2)
            elif f == 2:
                p = (w / 2, h * v, d * (u - .5))
            else:
                p = (-w / 2, h * v, d * (u - .5))
            win = f == 0 and (abs(abs(p[0]) - 0.5) < 0.22) and 0.45 < p[1] < 0.95
            C.append(show("#FFD58A") * 2.2 * glow if win else show("#F6E7CF") * (0.9 + 0.1 * r.random()))
        else:
            u, v = r.random(), r.random()
            s = 1 if v < 0.5 else -1
            vv = (v % 0.5) * 2
            p = (1.1 * w * (u - .5), h + 0.75 * (1 - vv), s * (d / 2 + 0.1) * vv)
            C.append(show("#D98C7A") * (0.85 + 0.15 * r.random()))
        P.append(p)
    P = np.array(P) * scale
    c, s_ = math.cos(yaw), math.sin(yaw)
    P = P @ np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]]).T + np.asarray(at, float)
    return P, np.array(C)


def carnation(at, scale=1.0, n=6000, seed=1):
    """The campaign flower: a ruffled carnation head in coral and rose, with a stem and two leaves."""
    r = np.random.default_rng(seed)
    a = r.uniform(0, 2 * math.pi, n)
    u = np.sqrt(r.random(n))
    rad = u * (1.0 + 0.12 * np.sin(14 * a + 6 * u))
    y = 0.55 * (1 - u ** 2) + 0.08 * np.sin(19 * a) * u
    head = np.stack([rad * np.cos(a), rad * np.sin(a) * 0.9 + 0.2, 0.6 * y], 1)   # the bloom faces the viewer
    edge = u[:, None]
    col = show("#E2485A")[None] * (1 - edge) + show("#F79AB2")[None] * edge
    col = col * (0.85 + 0.25 * r.random((n, 1)))
    t = np.linspace(0, 1, 300)
    stem = np.stack([0.05 * np.sin(t * 3), -0.8 - 2.6 * t, np.zeros_like(t)], 1)
    leaves = []
    for sg in (-1, 1):
        q = r.random((500, 2))
        lx = sg * q[:, 0] * 1.2
        ly = -1.3 - 0.4 * q[:, 0] + 0.25 * (q[:, 1] - .5) * np.sin(np.pi * q[:, 0])
        leaves.append(np.stack([lx, ly, np.zeros(500)], 1))
    green = np.concatenate([stem] + leaves)
    P = np.concatenate([head, green]) * scale + np.asarray(at, float)
    C = np.concatenate([col, np.repeat(show("#5E9E55")[None], len(green), 0)])
    return P, C


def _glyphs(text, px=64, font=None):
    """Points on the dark pixels of `text` drawn in a speech bubble (x right, y up, about 1 unit per 100 px)."""
    from PIL import Image, ImageDraw, ImageFont   # here, so the cloud job's preparation step needs only NumPy

    f = ImageFont.truetype(font, px)
    x0, y0, x1, y1 = f.getbbox(text)
    W, H = x1 - x0 + 2 * px // 2, y1 - y0 + px
    im = Image.new("L", (W, H + px // 2), 0)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, W - 3, H - 3), radius=px // 2, outline=255, width=max(2, px // 14))
    d.polygon([(W * 0.25, H - 4), (W * 0.18, H + px // 2 - 2), (W * 0.36, H - 4)], fill=255)
    d.text((px // 2 - x0, px // 2 - y0), text, font=f, fill=255)
    a = np.asarray(im) > 128
    ys, xs = np.nonzero(a)
    return np.stack([(xs - W / 2) / 100.0, -(ys - H / 2) / 100.0, np.zeros(len(xs))], 1)


LATIN = os.path.join(_ROOT, "fonts", "jost-latin-500-normal.ttf")
JP = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
_HAS_JP = os.path.exists(JP)   # the cloud render job does not install it: those bubbles fall back to Latin words
WORDS = [("Gracias", LATIN), ("ありがとう", JP), ("Merci", LATIN), ("Cheer Up", LATIN), ("ごめんなさい", JP),
         ("Danke", LATIN), ("Obrigado", LATIN), ("How are you?", LATIN), ("Thank you", LATIN)]
if not _HAS_JP:
    WORDS = [(w, f) if f != JP else (alt, LATIN) for (w, f), alt in zip(WORDS, ["", "Grazie", "", "", "Hola"] + [""] * 4)]


class Bubbles:
    """Kind words floating between places as speech bubbles, each in one of the warm colours."""

    def __init__(self, t0, t1, spots):
        self.t0, self.t1, self.spots = t0, t1, spots
        self.cache = {}

    def sample(self, t):
        if not (self.t0 <= t < self.t1):
            return []
        P, C = [], []
        for k, (at, s, wi) in enumerate(self.spots):
            word, font = WORDS[wi % len(WORDS)]
            if word not in self.cache:
                g = _glyphs(word, font=font)
                self.cache[word] = g[np.random.default_rng(k).random(len(g)) < 0.45]
            g = self.cache[word] * s + np.asarray(at, float)
            P.append(g)
            C.append(np.repeat(show(WARM[k % len(WARM)] if k % 3 else FOUR[k % 4])[None], len(g), 0) * 1.9)
        return [dict(pos=np.concatenate(P), color=np.concatenate(C), size=0.05 * max(s for _, s, _ in self.spots),
                     kind="soft", emit=1.6, paint=0.8, fog=0.2, reflect=False)]


class Meadow:
    """Rolling green ground with blossoms in the warm colours (where love has reached) and a small home or village."""

    def __init__(self, t0, t1, homes, size=(40.0, 40.0), centre=(0.0, 0.0, -10.0), n=120000, bloom=0.08, seed=4,
                 pt=0.12, hs=1.0):
        self.t0, self.t1, self.pt, self.hs = t0, t1, pt, hs
        r = np.random.default_rng(seed)
        x = r.uniform(-size[0], size[0], n) + centre[0]
        z = r.uniform(-size[1], size[1], n) + centre[2]
        y = 0.6 * np.sin(x * 0.12) * np.cos(z * 0.09) + 0.3 * np.sin(x * 0.31 + z * 0.2)
        self.ground = np.stack([x, y, z], 1)
        g = show("#8CCB7A")[None] * (0.8 + 0.3 * r.random((n, 1)))
        b = r.random(n) < bloom
        g[b] = np.array([show(c) for c in WARM + ["#FFFFFF"]])[r.integers(6, size=b.sum())] * 1.5
        self.gcol = g
        hp, hc = [], []
        for k, (at, sc, yaw) in enumerate(homes):
            at = (at[0], 0.6 * math.sin(at[0] * 0.12) * math.cos(at[2] * 0.09) + 0.3 * math.sin(at[0] * 0.31 + at[2] * 0.2),
                  at[2])
            p, c = house(at, sc, yaw, seed=k)
            hp.append(p)
            hc.append(c)
        self.hp, self.hc = (np.concatenate(hp), np.concatenate(hc)) if hp else (None, None)

    def sample(self, t):
        if not (self.t0 <= t < self.t1):
            return []
        out = [dict(pos=self.ground, color=self.gcol, size=self.pt, kind="disc", paint=1.0, paint_light=0.2, fog=0.35,
                    reflect=False)]
        if self.hp is not None:
            out.append(dict(pos=self.hp, color=self.hc, size=0.07 * self.hs, kind="disc", paint=1.0, paint_light=0.0,
                            fog=0.2, reflect=False))
        return out


class Flower:
    def __init__(self, t0, t1, at, scale):
        self.t0, self.t1 = t0, t1
        self.p, self.c = carnation(at, scale)

    def sample(self, t):
        if not (self.t0 <= t < self.t1):
            return []
        return [dict(pos=self.p, color=self.c, size=0.03, kind="soft", paint=1.0, paint_light=0.3, fog=0.1,
                     reflect=False, dof=0.0)]


class HeartHold:
    """The emblem's idea: a heart of light holding the Earth, with the four word colours running round it."""

    def __init__(self, t0, t1, center, radius):
        self.t0, self.t1, self.c, self.R = t0, t1, np.asarray(center, float), radius

    def sample(self, t):
        if not (self.t0 <= t < self.t1):
            return []
        s = np.linspace(0, 2 * math.pi, 2400)
        x = 16 * np.sin(s) ** 3
        y = 13 * np.cos(s) - 5 * np.cos(2 * s) - 2 * np.cos(3 * s) - np.cos(4 * s)
        k = self.R * 1.3 / 16.0
        pos = self.c + np.stack([x * k, y * k + self.R * 0.25, np.full_like(x, self.R * 0.2)], 1)
        seg = (np.arange(len(s)) * 4 // len(s))
        col = np.array([show(FOUR[i]) for i in seg]) * 0.5 + show("#EE8FA8")[None] * 0.5
        return [dict(pos=pos, color=col * 2.4, size=3.2, kind="soft", emit=2.0, paint=0.6, fog=0.0, reflect=False)]


EARTH = BR.Globe(pos=(0.0, -160.0, -260.0), radius=170.0, camera=CAMERA, look="day", spin=0.0, front=-30.0, tilt=10.0,
                 amount=lambda t: _win(25.0, 40.0, t), hearts=dict(t0=0.0, t1=0.5, n=70, size=0.03),
                 arcs=dict(height=0.08, width=0.004, dur=0.5), n=120000)


def _villages(seed=21):
    r = np.random.default_rng(seed)
    out = []
    for v in range(14):
        cx, cz = r.uniform(-70, 70), r.uniform(-120, 30)
        for _ in range(r.integers(3, 8)):
            out.append(((cx + r.normal(0, 6), 0, cz + r.normal(0, 6)), 2.6, r.uniform(0, math.pi)))
    return out


def _sky_bubbles(seed=31):
    r = np.random.default_rng(seed)
    return [((r.choice([-1, 1]) * r.uniform(25, 75), r.uniform(6, 20), r.uniform(-90, 10)), r.uniform(7.0, 10.0), k) for k in range(12)]


def _setup(scene):
    homes = [((-1.0, 0, 0.0), 1.6, 0.25), ((-12.0, 0, -14.0), 1.3, -0.3), ((9.0, 0, -18.0), 1.3, 0.5),
             ((-22.0, 0, -32.0), 1.2, 0.1), ((18.0, 0, -36.0), 1.2, -0.4)]
    scene.add("meadow a", Meadow(0.0, 15.0, homes, bloom=0.02, n=400000, pt=0.05))
    scene.add("carnation", Flower(0.0, 15.0, (3.4, 1.5, 11.0), 0.8))
    scene.add("bubbles a", Bubbles(0.0, 15.0, [((-6.5, 2.2, -3.0), 1.1, 7), ((-13.0, 3.6, -14.0), 1.6, 0),
                                                ((9.0, 3.4, -16.0), 1.6, 1)]))
    scene.add("meadow b", Meadow(15.0, 25.0, _villages(), size=(240.0, 200.0), centre=(0.0, 0.0, -80.0), n=900000,
                                 bloom=0.18, pt=0.25, hs=3.0))
    scene.add("bubbles b", Bubbles(15.0, 25.0, _sky_bubbles()))
    scene.add("earth", EARTH)
    scene.add("heart", HeartHold(25.0, 40.0, (0.0, -160.0, -260.0), 170.0))
    scene.add("petals", BR.Hearts("petal", n=90, center=(0.0, 4.0, 0.0), box=(24.0, 8.0, 20.0), size=(0.12, 0.2),
                                  colors="nine", paint=1.0, t0=0.0, t1=15.0, fade=0.1), reflect=False)
    scene.add("petals b", BR.Hearts("petal", n=160, center=(0.0, 20.0, -20.0), box=(120.0, 30.0, 100.0),
                                    size=(0.6, 1.0), colors="nine", paint=1.0, t0=15.0, t1=25.0, fade=0.1),
              reflect=False)


DAY = dict(base="day", sky_top=_day("#8fc4ee", 0.95), sky_mid=_day("#f7e9d4", 0.9), sky_hor=_day("#fff4e2", 0.85),
           sun_el=60.0, sun_az=20.0, sun_int=1.0, sun_disc=0.0, clouds=0.35, cloud_speed=0.2, hills=0.0,
           haze=0.45, haze_color=_day("#fbeedd", 0.7), water=_day("#a6d18e", 0.5), mirror=0.0, mirror_min=0.0,
           ripple=0.0, mist=0.0, dust=0.15, bokeh=0.0, shore=4000.0)
HIGH = dict(DAY, sky_top=_day("#9cc9ee", 0.95), sky_mid=_day("#f7e9d4", 0.9), sky_hor=_day("#fff4e2", 0.85),
            clouds=0.0, water=_day("#fbeedd", 0.85), haze=0.9, haze_color=_day("#fbeedd", 0.85))
P3D = dict(camera=CAMERA, setup=_setup,
           world=dict(look=[(0.0, "warmday"), (25.0, "high", 0.0)], looks=dict(warmday=DAY, high=HIGH)))
