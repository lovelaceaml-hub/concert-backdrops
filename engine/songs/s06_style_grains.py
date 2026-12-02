"""Song 06, Heavenly Mother Tells Us to Be Grains: 15 second style test "Seeds on the Wind" (2026-12-02).

Golden-hour daylight over a wide field by still water, warm and natural. One grain becomes many, and the nine
practice words of the campaign rise out of the ripe wheat like seeds carried on the wind, each in its exact
campaign colour. Drawn with the engine's 3D point layer (engine/p3d); the timeline machinery and title card come
from the promo file engine/songs/s06_grains.py. Owner direction (Anthony, 2026-12-02): diverse across the nine
songs, conveying the concert and the Words of Mother's Love; the first Song 3 promo sets the tone and quality only.

Music: 17.5 to 32.5 s of the concert reference (Drive "Heavenly Mother Tells us to
be Grains.m4a", 134.85 s): the first verse's title line and the line about loving one another. Times below are clip
seconds; the sung landmarks come from a chroma alignment with the sung guide and are estimates until someone listens.

   0.0 to  3.9   a warm sun low over far hills; bare earth beside a mirror lake; the song title card, which then
                 rests in the corner. One golden grain drifts down through the sunlight
   3.9           it settles into the earth on the word "grains" (clip 3.96): a ring of light runs out along the
                 ground and a small golden heart rises from the place
   4.4 to 10.5   the first stalk rises there, then the field multiplies outward from it, stalk after stalk,
                 heads of wheat swaying in the wind and mirrored in the water
   5.4 to 15.0   the nine practice words rise from the wheat one after another, each a tight seed of its colour
                 that opens into the word, drifts on the wind and scatters again as seeds
   9.2 to 15.0   on the line about loving one another heart petals in the nine colours blow across the field
  11.3 to 15.0   "The Words of Mother's Love" forms in the sky; the camera has drawn back to see the field whole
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
_base.TITLE_HIT = 14.3
_base.NINTH = 1e9
_base.TITLE = dict(label="Healing Concert", lines=["The Words of Mother’s Love"], size=104,
                   form=_base.TITLE_HIT - _base.FORM_DUR, hold=1e9, star=1e9, y=0.21, color="#1f2a6b",
                   glow="#fff6e6")
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.FRAGMENTS = []
_base.CREDIT.update(concert="The Words of Mother’s Love That Bring Peace", t_in=0.15, t_full=0.9, t_move=2.3,
                    t_rest=3.6, color="#1f2a6b", glow="#fff6e6", alpha_rest=0.85)   # navy on the bright sky
_base.WAVES = []
from songs.s06_grains import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d.api import Mask, lin, show  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from p3d.words import COLORS as PRACTICE, LABELS, glyphs  # noqa: E402

AUDIO_FILE = None   # the 15 s window (17.5 to 32.5 s) is cut from the Drive recording; no song audio in the repo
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
GOLD = "#F2B25E"             # Gratitude's campaign gold: the grain and the light on the wheat
WHEAT = "#ffd27a"
NINE = [PRACTICE[k] for k in LABELS]


def _ss(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


# --------------------------------------------------------------------------------------------- the grain
class Grain:
    """One golden grain drifting down through the sunlight, then resting as an ember until the first stalk."""

    def _pos(self, t):
        u = _ss(1.2, T_LAND, t) if t < T_LAND else 1.0
        u = 1.0 - (1.0 - u) ** 1.6 if t < T_LAND else 1.0
        y = 6.4 + (LAND[1] - 6.4) * u
        sway = 0.25 * np.sin(2.1 * t + 0.4) * (1.0 - u)
        return np.array([LAND[0] + sway, y, LAND[2] + 0.35 * (1.0 - u)])

    def sample(self, t):
        if t < 1.0 or t > 7.5:
            return None
        a = float(_ss(1.0, 1.9, t))
        p = self._pos(t)
        out = []
        if t < T_LAND:
            tr = np.array([self._pos(t - 0.05 * k) for k in range(1, 14)])
            ta = a * np.linspace(0.6, 0.0, len(tr))
            out.append(dict(pos=tr, size=0.035, color=lin(WHEAT) * 1.6, alpha=ta, kind="soft"))
            out.append(dict(pos=p[None], size=0.09, color=lin(WHEAT) * 2.6, alpha=a, kind="spark", emit=4.0))
            out.append(dict(pos=p[None], size=0.05, color=show("#d9962a"), alpha=a, kind="disc", paint=1.0,
                            paint_light=0.5))
            out.append(dict(pos=p[None], size=0.6, color=lin(GOLD) * 0.9, alpha=0.35 * a, kind="soft"))
        else:
            age = t - T_LAND
            k = 1.0 + 2.4 * np.exp(-age * 2.2)
            fade = float(1.0 - _ss(5.0, 7.5, t))
            q = np.array([LAND])
            out.append(dict(pos=q, size=0.08, color=lin(WHEAT) * 2.2 * k, alpha=fade, kind="spark", emit=3.0))
            out.append(dict(pos=q + [0, 0.05, 0], size=0.9 + 0.5 * np.exp(-age * 1.5), color=lin(GOLD) * k,
                            alpha=0.35 * fade, kind="soft"))
        return out


class GroundRing:
    """A ring of light running out along the ground from where the grain settled."""

    N = 240

    def sample(self, t):
        age = t - T_LAND
        if age < 0.0 or age > 2.6:
            return None
        a = np.linspace(0.0, 2.0 * np.pi, self.N, endpoint=False)
        r = 0.15 + 3.4 * (1.0 - np.exp(-age * 1.3))
        pos = np.stack([LAND[0] + r * np.cos(a), np.full(self.N, 0.04), LAND[2] + r * np.sin(a)], 1)
        keep = pos[:, 2] < SHORE_Z + 0.2
        g = float(np.exp(-age * 1.4))
        return dict(pos=pos[keep], size=0.06, color=lin(WHEAT) * 1.6, alpha=0.8 * g, kind="spark", emit=1.8)


# --------------------------------------------------------------------------------------------- the field
class Field:
    """Stalks of wheat rising one after another outward from the first grain: a painted stem and head in true wheat
    colours, with the low sun glinting through the heads (backlight)."""

    def __init__(self, n=2600, seed=6):
        rng = np.random.default_rng(seed)
        xs, zs = [], []
        while len(xs) < n:
            x = rng.uniform(-40.0, 40.0)
            z = SHORE_Z - 0.25 - rng.exponential(10.0)
            if z < -28.5:
                continue
            d = np.hypot(x - LAND[0], z - LAND[2])
            if rng.random() < np.exp(-d / 30.0) + 0.3:
                xs.append(x)
                zs.append(z)
        xs, zs = np.array(xs), np.array(zs)
        xs[0], zs[0] = LAND[0], LAND[2]
        self.x, self.z, self.n = xs, zs, n
        d = np.hypot(xs - LAND[0], zs - LAND[2])
        self.d = d
        self.birth = 4.4 + 5.4 * (d / d.max()) ** 0.7 + 0.5 * rng.random(n) * (d > 0.1)
        self.birth[0] = 4.35
        self.height = 0.85 + 0.35 * rng.random(n)
        self.height[0] = 1.15
        self.lean = rng.normal(0.0, 0.05, (n, 2))
        self.phase = rng.random(n) * 6.283
        self.tone = rng.random(n)
        self.nh = 9
        self.hu = np.linspace(0.0, 1.0, self.nh)
        self.side = np.where(np.arange(self.nh) % 2 == 0, 1.0, -1.0)
        self.head_a, self.head_b = show("#e0a84a"), show("#c98a2e")
        self.stem = show("#a88438")

    def heads(self, t):
        """Top of each stalk (for the words that rise out of the wheat)."""
        return self._tip(t, self.height, self._grow(t))

    def _grow(self, t):
        u = np.clip((t - self.birth) / 1.7, 0.0, 1.0)
        return 1.0 - (1.0 - u) ** 3

    def _tip(self, t, h, g):
        # one wind for the whole field: gusts roll through it from the left
        wind = (0.07 * np.sin(1.0 * t - 0.16 * self.x + 0.10 * self.z + self.phase * 0.3)
                + 0.025 * np.sin(2.3 * t + self.phase)) + 0.04
        dx = (self.lean[:, 0] + wind) * h * g
        dz = self.lean[:, 1] * h * g
        return np.stack([self.x + dx, h * g, self.z + dz], 1)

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
        out = [dict(pos=base, pos2=tip, size=0.014, color=self.stem, alpha=0.85 * np.clip(g * 2, 0, 1), kind="line",
                    paint=1.0, paint_light=0.25)]
        ripe = _ss(0.45, 1.0, new)
        dirv = tip - base
        dirv = dirv / (np.linalg.norm(dirv, axis=1, keepdims=True) + 1e-6)
        hl = (0.17 * h * g)[:, None]
        hu = self.hu[None, :]
        cen = tip[:, None, :] - dirv[:, None, :] * hl[:, :, None] * hu[:, :, None]
        spread = (0.02 + 0.014 * ripe)[:, None] * self.side[None, :] * (1.0 - 0.6 * hu)
        cen = cen + np.stack([spread, np.zeros_like(spread), 0.4 * spread], 2)
        pts = cen.reshape(-1, 3)
        tone = self.tone[i][:, None]
        col = self.head_a[None, :] * (1 - tone) + self.head_b[None, :] * tone
        aa = np.repeat(ripe, self.nh)
        out.append(dict(pos=pts, size=0.045, color=np.repeat(col, self.nh, axis=0), alpha=aa, kind="disc",
                        paint=1.0, paint_light=0.3))
        # the low sun glinting through the ripe heads
        out.append(dict(pos=pts[::2], size=0.03, color=lin(WHEAT) * 0.9, alpha=aa[::2] * 0.7, kind="spark",
                        emit=1.2, twinkle=0.5, backlight=1.0))
        return out


# ------------------------------------------------------------------------------------- the warm earth
class Earth:
    """The field's land beyond the near water's edge, filled with a warm earth colour: the mirror of the sky stops at
    the shore and returns behind the field, where the far water catches the low sun."""

    static = True

    def __init__(self):
        xs, zs, ss = [], [], []
        z = SHORE_Z
        while z > -30.0:
            step = 0.30 + 0.035 * (SHORE_Z - z)
            x = -90.0
            while x < 90.0:
                xs.append(x + 0.3 * step * np.sin(17.0 * x + 3.0 * z))
                zs.append(z)
                ss.append(step * 1.9)
                x += step
            z -= step
        self.pos = np.stack([np.array(xs), np.full(len(xs), 0.03), np.array(zs)], 1)
        self.size = np.array(ss)

    def sample(self, t):
        return dict(pos=self.pos, size=self.size, color=lin("#000000"), alpha=1.0, kind="soft", reflect=False, dof=0)


# --------------------------------------------------------------------------------------- the seed words
class SeedWords:
    """The nine practice words rising from the wheat like seeds on the wind. Each starts as a tight seed of light in
    its campaign colour on a wheat head, opens into the readable word as it rises, drifts downwind, and scatters
    again as seeds, letters on the windward side first. Painted, so each shows its exact colour on the bright sky."""

    wants_camera = True

    def __init__(self, field, t0=5.4, gap=0.8, width=3.6):
        self.field = field
        self.words = []
        rng = np.random.default_rng(21)
        # where each word rises: spread across the picture and at three depths
        xs = [-8.0, 5.0, -1.5, 9.5, -10.0, 1.5, 8.0, -5.0, -11.5]
        zs = [-10.0, -12.0, -8.5, -14.0, -13.0, -9.5, -11.0, -12.5, -10.5]
        for k, label in enumerate(LABELS):
            g = glyphs("", [label], n=5200, n_label=0)
            gx = g["x"] - 0.5 * (g["x0"] + g["x1"])
            gy = g["y"] - 0.5 * (g["y0"] + g["y1"])
            m = width / g["width"]
            xn = (gx - gx.min()) / max(gx.max() - gx.min(), 1e-6)
            self.words.append(dict(
                label=label, t0=t0 + gap * k, x=xs[k], z=zs[k], gx=gx * m, gy=gy * m, xn=xn,
                delay=rng.random(len(gx)) * 0.15, jit=rng.normal(size=(len(gx), 3)),
                col=show(PRACTICE[label]), light=lin(PRACTICE[label])))

    def _seed(self, w):
        """The wheat head the word grows from (the stalk nearest its place)."""
        if "seed_i" not in w:
            f = self.field
            w["seed_i"] = int(np.argmin(np.hypot(f.x - w["x"], f.z - w["z"])))
        return w["seed_i"]

    def sample(self, t, cam):
        R, U, F = cam.basis()
        out = []
        for w in self.words:
            u = t - w["t0"]
            if u < 0.0 or u > 5.4:
                continue
            head = self.field.heads(w["t0"])[self._seed(w)]
            rise = 2.7 * (1.0 - np.exp(-u / 1.4))
            c = head + np.array([0.55 * u, rise, 0.0])
            e = _ss(0.30 + w["delay"], 0.95 + w["delay"], u)               # the seed opens into the word
            v = _ss(3.3 + 0.9 * w["xn"], 4.2 + 0.9 * w["xn"], u)              # and scatters as seeds again
            p = (c[None, :] + (e * w["gx"])[:, None] * R[None, :] + (e * w["gy"])[:, None] * U[None, :]
                 + (1.0 - e)[:, None] * w["jit"] * 0.05)
            p = p + (v ** 1.4)[:, None] * (np.array([2.4, 0.9, 0.0])[None, :] + 0.9 * w["jit"])
            a = _ss(0.0, 0.3, u) * (1.0 - v)
            out.append(dict(pos=p, size=0.032, color=w["col"], alpha=a, kind="disc", paint=1.0, paint_light=0.2,
                            dof=0.0, fog=0.0))
            # the seed itself: a bright point of the word's colour while it is still closed
            sa = float(_ss(0.0, 0.2, u) * (1.0 - _ss(0.6, 1.3, u)))
            if sa > 0.0:
                out.append(dict(pos=c[None], size=0.12, color=w["light"] * 2.4, alpha=sa, kind="spark", emit=3.0))
        return out or None


# ------------------------------------------------------------------------------------------- the camera
CAMERA = Rig([
    dolly((-1.2, 2.3, 6.6), (1.2, 3.6, 13.8), 0.0, TOTAL, look=((0.0, 1.55, LAND[2]), (0.4, 1.7, -11.0)),
          fov=42.0, aperture=0.012, blend=0.0),
], blend=1.0, handheld=0.04)

FIELD = Field()
HEART_RISE = BR.HeartForm((LAND[0], 1.6, LAND[2]), size=0.8, face="camera", camera=CAMERA, n=110, scatter=0.8,
                          start=np.tile(np.array(LAND) + [0.0, 0.05, 0.0], (110, 1)),
                          t0=T_LAND + 0.15, t1=T_LAND + 1.35, hold=1.3, release=1.2, then="up", color=WHEAT,
                          point=0.04, bright=1.4)
# heart petals in the nine colours blowing across the field on the line about loving one another
HEARTS = BR.Hearts("petal", n=44, center=(0.0, 2.2, -10.0), box=(28.0, 3.6, 10.0), size=(0.16, 0.28),
                   colors=NINE, drift=(0.7, 0.18, 0.0), sway=0.3, paint=1.0, t0=T_LOVE, t1=TOTAL + 2.0, fade=1.4)


def _setup(scene):
    scene.add("earth", Earth(), reflect=False, depth_of_field=False,
              mask=Mask("sky", sky="flat", color="#8c6a3a", grow=0.05, soft=6.0))
    scene.add("grain", Grain())
    scene.add("ground ring", GroundRing())
    scene.add("field", FIELD)
    scene.add("heart rise", HEART_RISE)
    scene.add("hearts", HEARTS)
    # built here, not at import: the Render workflow imports the song with NumPy alone to count its frames,
    # and the glyphs need Pillow and the fonts
    scene.add("seed words", SeedWords(FIELD))


# golden hour: a clear sky deepening to blue overhead, warm gold along the far hills, the sun low ahead
_LOOKS = dict(
    goldenhour=dict(base="golden", sky_top="#2a5a9c", sky_mid="#7e9cc6", sky_hor="#f0b066", sun_color="#ffd89a",
                    sun_int=0.75, sun_el=6.0, sun_az=193.0, sun_glow=0.45, stars=0.0, milky=0.0, clouds=0.30,
                    haze=0.22, haze_color="#e0a873", mist=0.0, mist_color="#e8c49a", hill_color="#5e5878",
                    water="#1e3454", ripple=0.3, rays=0.35, dust=0.25, dust_color="#fff0c8", dust_color2="#F2B25E",
                    bokeh=0.1, exposure=0.82),
)
P3D = dict(
    camera=CAMERA,
    world=dict(looks=_LOOKS, look="goldenhour", arch=None, keep_hue=0.6),
    setup=_setup,
)
