"""Song 06, Heavenly Mother Tells Us to Be Grains: 15 second style test "One Grain, A Field of Light" (2026-12-02).

Built on the promo "The Field That Grew From One Grain" (engine/songs/s06_grains.py): its harvest palette, its
title card and its timeline machinery, drawn with the engine's 3D point layer (engine/p3d) instead of the flat sky.

Music: audio/style/s06-grains-15s.mp3, 17.5 to 32.5 s of the concert reference (Drive "Heavenly Mother Tells us to
be Grains.m4a", 134.85 s): the first verse's title line and the line about loving one another. Times below are clip
seconds; the sung landmarks come from a chroma alignment with the sung guide and are estimates until someone listens.

   0.0 to  3.9   an evening shore by still water; the song title card, then it rests in the corner. One golden
                 grain of light drifts down out of the dark sky
   3.9           it settles into the dark earth on the word "grains" (clip 3.96): a soft ring of light runs
                 along the ground and a small golden heart rises from the place
   4.4 to 10.5   the first stalk rises there, then the field multiplies outward from it, stalk after stalk,
                 heads of golden grain swaying, mirrored in the water
   9.2 to 12.3   on the line about loving one another a wave of colour passes through the field from the first
                 stalk: every head takes one of the nine practice colours, and small hearts in the nine colours
                 rise out of the field; "The Words of Mother's Love" forms in the sky
  12.3 to 15.0   the field breathes in the wind; the camera has drawn back to see it whole; a gentle fade

Calm on purpose: no figures, one slow camera move, open dark sky over concentrated light, exact campaign colours
(engine/p3d/words.py COLORS).
"""
import numpy as np

import songs.s06_grains as _base

TOTAL = 15.0
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = 14.6
_base.SONG_END = 15.0
_base.FADE = _base.Track([(0.0, 0.0), (0.5, 1.0), (14.35, 1.0), (15.0, 0.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
    _p.pop("arrive", None)
_base.TITLE_HIT = 12.3
_base.NINTH = 1e9
_base.TITLE = dict(label="Healing Concert", lines=["The Words of Mother’s Love"], size=112,
                   form=_base.TITLE_HIT - _base.FORM_DUR, hold=1e9, star=1e9, y=0.25)
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.FRAGMENTS = []
_base.CREDIT.update(t_in=0.15, t_full=0.9, t_move=2.3, t_rest=3.6)
_base.WAVES = []
from songs.s06_grains import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d.api import Mask, lin  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from p3d.words import COLORS as PRACTICE  # noqa: E402

AUDIO_FILE = "audio/style/s06-grains-15s.mp3"
TOTAL = 15.0
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = 14.6
SONG_END = 15.0
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.0

# sung landmarks in clip seconds (estimates)
T_GRAINS = 3.96         # "...to be grains"
T_LOVE = 9.2            # "...love one another" begins
T_BORN = 13.1           # "He who loves is born of God"

LAND = (0.0, 0.06, -5.6)     # where the grain comes to rest, a little in from the water's edge
SHORE_Z = -4.6               # the water's edge (the lake is in front, toward the camera)
T_LAND = T_GRAINS - 0.06
GOLD = "#F2B25E"             # Gratitude's campaign gold: the colour of the grain and the wheat
WHEAT = "#ffd27a"
NINE = [PRACTICE[k] for k in ("Greeting", "Gratitude", "Apology", "Inclusiveness", "Concession", "Respect",
                              "Encouragement", "Consideration", "Compliment")]
# the two dark campaign colours glow lighter on a night sky (engine/p3d/words.py GLOWS)
NINE_GLOW = [("#97A5FA" if c == "#667AF6" else "#8C9FEA" if c == "#364E96" else c) for c in NINE]


def _ss(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _hash(n, salt):
    x = np.sin(np.arange(n) * 12.9898 + salt * 78.233) * 43758.5453
    return x - np.floor(x)


# --------------------------------------------------------------------------------------------- the grain
class Grain:
    """One golden grain of light drifting down, then resting as an ember in the earth until the first stalk."""

    def _pos(self, t):
        u = _ss(1.2, T_LAND, t) if t < T_LAND else 1.0
        u = 1.0 - (1.0 - u) ** 1.6 if t < T_LAND else 1.0
        y = 6.4 + (LAND[1] - 6.4) * u
        sway = 0.22 * np.sin(2.1 * t + 0.4) * (1.0 - u)
        return np.array([LAND[0] + sway, y, LAND[2] + 0.35 * (1.0 - u)])

    def sample(self, t):
        if t < 1.0 or t > 7.5:
            return None
        a = float(_ss(1.0, 1.9, t))
        p = self._pos(t)
        out = []
        if t < T_LAND:
            tr = np.array([self._pos(t - 0.05 * k) for k in range(1, 14)])
            ta = a * np.linspace(0.5, 0.0, len(tr))
            out.append(dict(pos=tr, size=0.03, color=lin(WHEAT) * 1.4, alpha=ta, kind="soft", reflect=True))
            out.append(dict(pos=p[None], size=0.07, color=lin(WHEAT) * 2.2, alpha=a, kind="spark", emit=4.0))
            out.append(dict(pos=p[None], size=0.55, color=lin(GOLD) * 0.8, alpha=0.32 * a, kind="soft"))
        else:
            # an ember in the earth: a flare as it lands, then a warm pulse that the first stalk grows out of
            age = t - T_LAND
            k = 1.0 + 2.4 * np.exp(-age * 2.2)
            fade = float(1.0 - _ss(5.0, 7.5, t))
            q = np.array([LAND])
            out.append(dict(pos=q, size=0.07, color=lin(WHEAT) * 2.0 * k, alpha=fade, kind="spark", emit=3.0))
            out.append(dict(pos=q + [0, 0.05, 0], size=0.9 + 0.5 * np.exp(-age * 1.5), color=lin(GOLD) * 0.9 * k,
                            alpha=0.35 * fade, kind="soft"))
        return out


class GroundRing:
    """A soft ring of light running out along the ground from where the grain settled."""

    N = 220

    def sample(self, t):
        age = t - T_LAND
        if age < 0.0 or age > 2.6:
            return None
        a = np.linspace(0.0, 2.0 * np.pi, self.N, endpoint=False)
        r = 0.15 + 3.2 * (1.0 - np.exp(-age * 1.3))
        pos = np.stack([LAND[0] + r * np.cos(a), np.full(self.N, 0.04), LAND[2] + r * np.sin(a)], 1)
        keep = pos[:, 2] < SHORE_Z + 0.2            # the ring stays on the land
        g = float(np.exp(-age * 1.4))
        return dict(pos=pos[keep], size=0.05, color=lin(WHEAT) * 1.3, alpha=0.8 * g, kind="spark", emit=1.6,
                    reflect=True)


# --------------------------------------------------------------------------------------------- the field
class Field:
    """Stalks of golden wheat rising one after another outward from the first grain. Each has a fine stem of light
    and a head of grain sparks; the heads take the nine practice colours as the wave of love passes through."""

    def __init__(self, n=1900, seed=6):
        rng = np.random.default_rng(seed)
        # places on the land: dense near the first grain, thinner and wider further back
        xs, zs = [], []
        while len(xs) < n:
            x = rng.uniform(-30.0, 30.0)
            z = SHORE_Z - 0.25 - rng.exponential(7.0)
            if z < -42.0:
                continue
            d = np.hypot(x - LAND[0], z - LAND[2])
            if rng.random() < np.exp(-d / 26.0) + 0.25:
                xs.append(x)
                zs.append(z)
        xs, zs = np.array(xs), np.array(zs)
        xs[0], zs[0] = LAND[0], LAND[2]          # the first stalk stands where the grain fell
        self.x, self.z = xs, zs
        self.n = n
        d = np.hypot(xs - LAND[0], zs - LAND[2])
        self.d = d
        jit = rng.random(n)
        self.birth = 4.4 + 5.6 * (d / d.max()) ** 0.75 + 0.5 * jit * (d > 0.1)
        self.birth[0] = 4.35
        self.height = 0.85 + 0.35 * rng.random(n)
        self.height[0] = 1.15
        self.lean = rng.normal(0.0, 0.05, (n, 2))
        self.cidx = rng.integers(0, 9, n)
        self.phase = rng.random(n) * 6.283
        self.nh = 9                              # grains per head
        self.hu = np.linspace(0.0, 1.0, self.nh)
        self.side = np.where(np.arange(self.nh) % 2 == 0, 1.0, -1.0)
        self.col9 = np.array([lin(c) for c in NINE_GLOW])
        self.gold = lin(GOLD)
        self.wheat = lin(WHEAT)

    def _grow(self, t):
        u = np.clip((t - self.birth) / 1.7, 0.0, 1.0)
        return 1.0 - (1.0 - u) ** 3

    def _tip(self, t, h, g):
        """Top of each stalk: grown height, lean and the wind."""
        wind = (0.06 * np.sin(1.05 * t + 0.21 * self.x + 0.13 * self.z + self.phase * 0.3)
                + 0.025 * np.sin(2.3 * t + self.phase))
        dx = (self.lean[:, 0] + wind) * h * g
        dz = self.lean[:, 1] * h * g
        return np.stack([self.x + dx, h * g, self.z + dz], 1)

    def color_mix(self, t):
        """0..1 per stalk: how far its head has taken its practice colour (the wave starts at the first stalk)."""
        front = (t - T_LOVE + 0.2) * 6.5
        return 0.92 * _ss(-1.2, 0.8, front - self.d)

    def sample(self, t):
        g = self._grow(t)
        live = g > 0.002
        if not live.any():
            return None
        i = np.nonzero(live)[0]
        g = g[i]
        h = self.height[i]
        base = np.stack([self.x[i], np.zeros(len(i)), self.z[i]], 1)
        tip = self._tip(t, self.height, self._grow(t))[i]
        new = np.clip((t - self.birth[i]) / 1.7, 0.0, 1.0)
        out = []
        # stems
        stem_c = self.gold * 0.55
        out.append(dict(pos=base, pos2=tip, size=0.010, color=stem_c, alpha=0.30 + 0.25 * g, alpha2=0.65 * g,
                        kind="line"))
        # heads: grains along the top 17 percent of the stalk, alternating sides, open as the stalk ripens
        ripe = _ss(0.45, 1.0, new)
        dirv = tip - base
        L = np.linalg.norm(dirv, axis=1, keepdims=True) + 1e-6
        dirv = dirv / L
        hl = (0.17 * h * g)[:, None]
        hu = self.hu[None, :]
        cen = tip[:, None, :] - dirv[:, None, :] * hl[:, :, None] * hu[:, :, None]
        spread = (0.018 + 0.012 * ripe)[:, None] * self.side[None, :] * (1.0 - 0.6 * hu)
        cen = cen + np.stack([spread, np.zeros_like(spread), 0.4 * spread], 2)
        pts = cen.reshape(-1, 3)
        m = self.color_mix(t)[i]
        breath = 0.9 + 0.1 * np.sin(1.3 * t + self.phase[i])
        col = (self.wheat[None, :] * (1.0 - m[:, None]) + self.col9[self.cidx[i]] * m[:, None])
        col = col * (1.0 + 0.15 * m[:, None]) * breath[:, None]
        ca = np.repeat(col, self.nh, axis=0)
        aa = np.repeat(ripe, self.nh)
        out.append(dict(pos=pts, size=0.034, color=ca * 0.72, alpha=aa, kind="spark", emit=1.3, twinkle=0.35))
        # a soft glow round each head and a little warmth where each stalk meets the earth
        out.append(dict(pos=tip - dirv * (0.08 * h)[:, None], size=0.30, color=col * 0.5, alpha=0.18 * ripe,
                        kind="soft"))
        out.append(dict(pos=base + [0.0, 0.03, 0.0], size=0.45, color=self.gold * 0.5,
                        alpha=0.18 * np.clip(new * 3.0, 0, 1), kind="soft", reflect=False))
        return out


# ------------------------------------------------------------------------------------- the dark earth
class Earth:
    """The land beyond the water's edge: a dark shape (mask) so the sky's mirror stops at the shore, with a few
    faint warm glints of soil."""

    static = True

    def __init__(self):
        xs, zs, ss = [], [], []
        z = SHORE_Z
        while z > -700.0:
            step = 0.30 + 0.035 * (SHORE_Z - z)
            x = -80.0
            while x < 80.0:
                xs.append(x + 0.3 * step * np.sin(17.0 * x + 3.0 * z))
                zs.append(z)
                ss.append(step * 1.9)
                x += step
            z -= step
        self.pos = np.stack([np.array(xs), np.full(len(xs), 0.03), np.array(zs)], 1)
        self.size = np.array(ss)

    def sample(self, t):
        return dict(pos=self.pos, size=self.size, color=lin("#6a3c1c") * 0.035, alpha=1.0, kind="soft",
                    reflect=False, dof=0)


class Soil:
    static = True

    def __init__(self, n=900):
        rng = np.random.default_rng(3)
        x = rng.uniform(-24.0, 24.0, n)
        z = SHORE_Z - 0.2 - rng.exponential(6.0, n)
        self.pos = np.stack([x, np.full(n, 0.02), z], 1)

    def sample(self, t):
        return dict(pos=self.pos, size=0.02, color=lin("#c98a4a") * 0.35, alpha=0.5, kind="spark", twinkle=0.6,
                    reflect=False)


# ------------------------------------------------------------------------------------------- the camera
CAMERA = Rig([
    dolly((0.0, 2.0, 6.4), (0.0, 3.7, 13.6), 0.0, TOTAL, look=((0.0, 1.45, LAND[2]), (0.0, 0.95, -10.0)),
          fov=40.0, aperture=0.018, blend=0.0),
], blend=1.0, handheld=0.04)

# --------------------------------------------------------------------------------------------- hearts
FIELD = Field()
HEART_RISE = BR.HeartForm((LAND[0], 1.55, LAND[2]), size=0.75, face="camera", camera=CAMERA, n=110, scatter=0.8,
                          start=np.tile(np.array(LAND) + [0.0, 0.05, 0.0], (110, 1)),
                          t0=T_LAND + 0.15, t1=T_LAND + 1.35, hold=1.3, release=1.2, then="up", color=WHEAT,
                          point=0.035, bright=1.2)
# crisp hearts of light in the nine colours (the "bokeh" recipe drawn sharp: no white glint over the colour)
HEARTS = BR.Hearts("bokeh", n=36, center=(0.0, 2.5, -9.5), box=(24.0, 3.4, 9.0), size=(0.24, 0.40),
                   colors=NINE_GLOW, drift=(0.05, 0.32, 0.0), sway=0.25, bright=1.7, dof=0.0, t0=T_LOVE + 0.6,
                   t1=TOTAL + 2.0, fade=1.6)


def _setup(scene):
    scene.add("earth", Earth(), reflect=False, depth_of_field=False, mask=Mask("dark", grow=0.05, soft=6.0, strength=0.9))
    scene.add("soil", Soil(), reflect=False)
    scene.add("grain", Grain())
    scene.add("ground ring", GroundRing())
    scene.add("field", FIELD)
    scene.add("heart rise", HEART_RISE)
    scene.add("hearts", HEARTS)


# an evening by the water: deep indigo overhead, a warm amber band where the sun has just gone down behind
# the far hills; it warms a little as the field ripens
_LOOKS = dict(
    harvest=dict(base="dusk", sky_top="#05061a", sky_mid="#24183e", sky_hor="#a8582f", sun_color="#ffb066",
                 sun_int=0.42, sun_el=-2.0, sun_az=180.0, stars=0.55, milky=0.0, clouds=0.18,
                 haze=0.55, haze_color="#5c3436", mist=0.22, mist_height=1.2, mist_color="#3c2638",
                 hill_color="#050309", water="#020207", ripple=0.25, rays=0.15, dust=0.35,
                 dust_color="#ffd27a", dust_color2="#F2B25E", bokeh=0.3),
    ripe=dict(base="dusk", sky_top="#070720", sky_mid="#2e1c44", sky_hor="#c9703a", sun_color="#ffbf73",
              sun_int=0.62, sun_el=-1.4, sun_az=180.0, stars=0.4, milky=0.0, clouds=0.2,
              haze=0.55, haze_color="#6a3c38", mist=0.25, mist_height=1.2, mist_color="#46293c",
              hill_color="#050309", water="#020207", ripple=0.25, rays=0.25, dust=0.5,
              dust_color="#ffd27a", dust_color2="#F2B25E", bokeh=0.4),
)
P3D = dict(
    camera=CAMERA,
    world=dict(looks=_LOOKS, look=[(0.0, "harvest"), (9.5, "ripe", 5.0)], arch=None, keep_hue=0.7),
    setup=_setup,
)
