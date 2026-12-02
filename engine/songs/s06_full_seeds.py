"""Song 06, Heavenly Mother Tells Us to Be Grains: the full song "Seeds on the Wind" (2026-12-02).

The approved style test (engine/songs/s06_style_grains.py) grown to the whole recording plus a 15 second calm hold.
Golden-hour daylight over a field by still water. One grain falls on the first sung "grains" and becomes a field;
the nine practice words of the campaign rise out of the wheat like seeds on the wind in their exact campaign
colours; in the second verse the field gives its grains to the wind and they sow the far shore; the living word
waters the lake in rings of light; the fragrance rises as golden pollen; the last refrain sends the nine words up
again and "The Words of Mother's Love" forms in the sky, held calmly after the music (never black).

Music: the whole concert reference (Drive "Heavenly Mother Tells us to be Grains.m4a", catalog id
1YqFkD3lQprvotC32xRfC8Dqno0I24hqs, 134.85 s), padded with silence for the hold. Every time below is in seconds of
that recording, taken from the cloud Music sync run (tools/music_sync: beats, downbeats, sections and sung-word
timing; the words themselves stay in Drive). Times are automated suggestions until someone listens.
Owner request (Anthony, 2026-12-02): "Have them all create the full song video. Make sure that it is synced to the
music and make them at the highest quality." Rendered at native 3840x2160, 60 fps.
"""
import os

import numpy as np

import songs.s06_grains as _base

SONG_LEN = 134.847          # decoded length of the recording
HOLD = 15.0                 # the calm hold after the music
TOTAL = round((SONG_LEN + HOLD) * 60.0) / 60.0
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = SONG_LEN - 0.3
_base.SONG_END = SONG_LEN

# ------------------------------------------------------------------------------------- the music's landmarks
# From the Music sync run on the full recording (sung-word starts and downbeats; see the module text).
T = dict(
    sing=18.0,          # the first sung note (verse 1 title line; chroma alignment with the sung guide)
    v1_grains=21.46,    # verse 1: "...to be grains" (alignment)
    v1_love=26.68,      # "...love one another" (alignment)
    v1_holy=35.86,      # "Holy word of our mother..." (sync)
    v1_light=44.7,      # "...Mother's light of love..." (sync)
    r1=53.16,           # refrain 1: "Oh, we are God's children" (sync)
    r1_light=61.9,      # "Mother's light, light of love..." (sync)
    inter=69.3,         # the last word of refrain 1; the interlude follows (sync)
    v2=80.6,            # verse 2 begins (sync)
    v2_grains=83.64,    # verse 2: "...to be grains" (sync)
    v2_pardon=88.7,     # "Mother says pardon one another" (sync)
    v2_living=97.72,    # "Living word of our mother" (sync)
    v2_waters=102.9,    # "...waters this wilderness" (sync)
    v2_fragrance=106.2,  # "Mother's love, the fragrance of Her love" (sync section 6 at 104.88; alignment)
    r2=115.32,          # last refrain: "Oh, we are God's children" (sync)
    r2_deliver=123.5,   # "...we will deliver to the world" (sync)
    peak=127.02,        # the loudest bar of the song (downbeat)
)
# the downbeats found by the Music sync run (beat tracking, 107 BPM, a bar about 2.22 s)
DOWNBEATS = np.array([
    0.36, 2.6, 4.82, 7.04, 9.26, 11.48, 13.68, 15.88, 18.08, 20.38, 22.62, 24.84, 27.06, 29.28, 31.48, 33.68,
    35.92, 38.18, 40.42, 42.66, 44.84, 47.08, 49.28, 51.48, 53.72, 55.92, 58.14, 60.38, 62.58, 64.8, 67.0, 69.26,
    71.48, 73.68, 75.92, 78.16, 80.38, 82.62, 84.84, 87.06, 89.28, 91.5, 93.68, 95.92, 98.18, 100.4, 102.64,
    104.88, 107.08, 109.28, 111.5, 113.7, 115.92, 118.16, 120.36, 122.6, 124.8, 127.02, 129.24, 131.48, 133.72])


def _snap(t):
    """The downbeat nearest t."""
    return float(DOWNBEATS[int(np.argmin(np.abs(DOWNBEATS - t)))])


def _bars(t, n):
    """n downbeats in a row from the first one at or after t."""
    k = int(np.searchsorted(DOWNBEATS, t - 0.05))
    return [float(v) for v in DOWNBEATS[k:k + n]]


_base.FADE = _base.Track([(0.0, 0.0), (0.8, 1.0), (TOTAL, 1.0)])          # never black: the hold stays lit
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
    _p.pop("arrive", None)
_base.TITLE_HIT = T["peak"]
_base.NINTH = 1e9
_base.TITLE = dict(label="Healing Concert", lines=["The Words of Mother’s Love"], size=104,
                   form=_base.TITLE_HIT - _base.FORM_DUR, hold=1e9, star=1e9, y=0.21, color="#1f2a6b",
                   glow="#fff6e6")
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.FRAGMENTS = []
_base.CREDIT.update(concert="The Words of Mother’s Love That Bring Peace", t_in=0.6, t_full=2.0,
                    t_move=T["sing"] - 6.0, t_rest=T["sing"] - 3.0, color="#1f2a6b", glow="#fff6e6",
                    alpha_rest=0.85)
_base.WAVES = []
from songs.s06_grains import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d.api import Mask, lin, show  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from p3d.words import COLORS as PRACTICE, LABELS, glyphs  # noqa: E402

TOTAL = _base.TOTAL
NFRAMES = _base.NFRAMES
MUSIC_END = _base.MUSIC_END
SONG_END = _base.SONG_END
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.0

LAND = (0.0, 0.06, -5.6)     # where the first grain comes to rest
SHORE_Z = -4.6               # the near water's edge
FAR_Z0, FAR_Z1 = -72.0, -105.0    # the far shore across the water
T_LAND = T["v1_grains"] - 0.06
GOLD = "#F2B25E"
WHEAT = "#ffd27a"
NINE = [PRACTICE[k] for k in LABELS]


def _ss(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


class _Level:
    """The music's loudness (0..1) at any time, from the features the engine measured (read once)."""

    def __init__(self):
        self.t = self.v = None

    def __call__(self, t):
        if self.t is None:
            try:
                d = np.load(os.environ.get("FEATURES", _base.FEATURES))
                n = np.clip((20.0 * np.log10(np.maximum(d["rms"], 1e-7)) + 36.0) / 23.0, 0.0, 1.0)
                k = np.ones(31) / 31.0
                self.t, self.v = d["times"], np.convolve(n, k, mode="same")
            except Exception:
                self.t, self.v = np.array([0.0, 1.0]), np.array([0.5, 0.5])
        return float(np.interp(t, self.t, self.v, right=0.45))


LEVEL = _Level()


# --------------------------------------------------------------------------------------------- the grain
class Grain:
    """One golden grain drifting down through the sunlight, resting as an ember until the first stalk."""

    def _pos(self, t):
        t0 = T_LAND - 3.0
        u = _ss(t0, T_LAND, t) if t < T_LAND else 1.0
        u = 1.0 - (1.0 - u) ** 1.6 if t < T_LAND else 1.0
        y = 6.4 + (LAND[1] - 6.4) * u
        sway = 0.25 * np.sin(2.1 * t + 0.4) * (1.0 - u)
        return np.array([LAND[0] + sway, y, LAND[2] + 0.35 * (1.0 - u)])

    def sample(self, t):
        t0 = T_LAND - 3.2
        if t < t0 or t > T_LAND + 3.6:
            return None
        a = float(_ss(t0, t0 + 0.9, t))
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
            fade = float(1.0 - _ss(T_LAND + 1.1, T_LAND + 3.6, t))
            q = np.array([LAND])
            out.append(dict(pos=q, size=0.08, color=lin(WHEAT) * 2.2 * k, alpha=fade, kind="spark", emit=3.0))
            out.append(dict(pos=q + [0, 0.05, 0], size=0.9 + 0.5 * np.exp(-age * 1.5), color=lin(GOLD) * k,
                            alpha=0.35 * fade, kind="soft"))
        return out


class Rings:
    """Rings of light running out from a centre over the ground or the water, one at each given time."""

    N = 300

    def __init__(self, items, keep=None):
        self.items = items          # (t, (x, z), reach metres, strength, life seconds)
        self.keep = keep

    def sample(self, t):
        out = []
        a = np.linspace(0.0, 2.0 * np.pi, self.N, endpoint=False)
        for t0, (cx, cz), reach, k, life in self.items:
            age = t - t0
            if age < 0.0 or age > life:
                continue
            r = 0.15 + reach * (1.0 - np.exp(-age * 3.0 / life))
            pos = np.stack([cx + r * np.cos(a), np.full(self.N, 0.03), cz + r * np.sin(a)], 1)
            if self.keep is not None:
                pos = pos[self.keep(pos)]
            g = float(np.exp(-age * 3.2 / life))
            out.append(dict(pos=pos, size=0.06 + 0.004 * r, color=lin(WHEAT) * 2.2, alpha=0.95 * g * k,
                            kind="spark", emit=2.4))
        return out or None


# --------------------------------------------------------------------------------------------- the fields
class Field:
    """Stalks of wheat rising one after another outward from a first place: painted stems and heads in true wheat
    colours, the low sun glinting through the heads, one wind for the whole field, gusts of light rolling through it,
    and a gentle brightening with the music."""

    def __init__(self, n, x_span, z0, z1, first, t_start, t_spread, seed, gusts=(), lift=None, scale=1.0):
        rng = np.random.default_rng(seed)
        xs, zs = [], []
        while len(xs) < n:
            x = rng.uniform(-x_span, x_span)
            z = z0 - 0.25 - rng.exponential(10.0)
            if z < z1:
                continue
            d = np.hypot(x - first[0], z - first[1])
            if rng.random() < np.exp(-d / 30.0) + 0.3:
                xs.append(x)
                zs.append(z)
        xs, zs = np.array(xs), np.array(zs)
        if first is not None and z0 >= first[1] >= z1:
            xs[0], zs[0] = first
        self.x, self.z, self.n = xs, zs, n
        d = np.hypot(xs - first[0], zs - first[1])
        self.d = d
        self.birth = t_start + t_spread * (d / d.max()) ** 0.7 + 0.8 * rng.random(n) * (d > 0.1)
        if lift is not None:            # each stalk rises where a grain has landed (far shore)
            self.birth = np.maximum(self.birth, lift(xs, zs) + 0.2 + 0.6 * rng.random(n))
        self.height = (0.85 + 0.35 * rng.random(n)) * scale
        self.lean = rng.normal(0.0, 0.05, (n, 2))
        self.phase = rng.random(n) * 6.283
        self.tone = rng.random(n)
        self.nh = 9
        self.hu = np.linspace(0.0, 1.0, self.nh)
        self.side = np.where(np.arange(self.nh) % 2 == 0, 1.0, -1.0)
        self.head_a, self.head_b = show("#e0a84a"), show("#c98a2e")
        self.stem = show("#a88438")
        self.gusts = list(gusts)
        self.scale = scale

    def _grow(self, t):
        u = np.clip((t - self.birth) / 2.2, 0.0, 1.0)
        return 1.0 - (1.0 - u) ** 3

    def _tip(self, t, h, g):
        wind = (0.07 * np.sin(1.0 * t - 0.16 * self.x + 0.10 * self.z + self.phase * 0.3)
                + 0.025 * np.sin(2.3 * t + self.phase)) + 0.04
        for tg in self.gusts:               # a gust bends the field as it passes from left to right
            front = -45.0 + 16.0 * (t - tg)
            wind = wind + 0.16 * np.exp(-((self.x - front) / 6.0) ** 2) * (0 < t - tg < 8.0)
        dx = (self.lean[:, 0] + wind) * h * g
        dz = self.lean[:, 1] * h * g
        return np.stack([self.x + dx, h * g, self.z + dz], 1)

    def heads(self, t):
        return self._tip(t, self.height, self._grow(t))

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
        new = np.clip((t - self.birth[i]) / 2.2, 0.0, 1.0)
        out = [dict(pos=base, pos2=tip, size=0.014 * self.scale, color=self.stem,
                    alpha=0.85 * np.clip(g * 2, 0, 1), kind="line", paint=1.0, paint_light=0.25)]
        ripe = _ss(0.45, 1.0, new)
        dirv = tip - base
        dirv = dirv / (np.linalg.norm(dirv, axis=1, keepdims=True) + 1e-6)
        hl = (0.17 * h * g)[:, None]
        hu = self.hu[None, :]
        cen = tip[:, None, :] - dirv[:, None, :] * hl[:, :, None] * hu[:, :, None]
        spread = (0.02 + 0.014 * ripe)[:, None] * self.side[None, :] * (1.0 - 0.6 * hu) * self.scale
        cen = cen + np.stack([spread, np.zeros_like(spread), 0.4 * spread], 2)
        pts = cen.reshape(-1, 3)
        tone = self.tone[i][:, None]
        col = self.head_a[None, :] * (1 - tone) + self.head_b[None, :] * tone
        aa = np.repeat(ripe, self.nh)
        out.append(dict(pos=pts, size=0.045 * self.scale, color=np.repeat(col, self.nh, axis=0), alpha=aa,
                        kind="disc", paint=1.0, paint_light=0.3))
        # the low sun glinting through the ripe heads; brighter with the music and inside a passing gust
        glint = 0.55 + 0.45 * LEVEL(t)
        boost = np.zeros(len(i))
        for tg in self.gusts:
            front = -45.0 + 16.0 * (t - tg)
            boost += np.exp(-((self.x[i] - front) / 5.0) ** 2) * (0 < t - tg < 8.0)
        ga = (aa[::2] * 0.75 * glint) * (1.0 + 1.5 * np.repeat(boost, self.nh)[::2])
        out.append(dict(pos=pts[::2], size=0.03 * self.scale, color=lin(WHEAT) * 0.9, alpha=np.clip(ga, 0, 1),
                        kind="spark", emit=1.2 + 0.8 * float(boost.max() if len(boost) else 0), twinkle=0.5,
                        backlight=1.0))
        return out


class Sowing:
    """Verse 2: the ripe field gives its grains to the wind. A grain leaves many heads at once, rises, and is
    carried across the water to the far shore, where each one lands and a stalk will rise."""

    def __init__(self, field, t0, n=1400, seed=5):
        rng = np.random.default_rng(seed)
        self.field, self.t0, self.n = field, t0, n
        self.src = rng.choice(field.n, n, replace=False)
        self.delay = rng.random(n) * 2.4
        self.dur = 5.5 + 2.0 * rng.random(n)
        self.dest = np.stack([rng.uniform(-75.0, 75.0, n), np.zeros(n), rng.uniform(FAR_Z1 + 6.0, FAR_Z0 - 1.0, n)], 1)
        self.jit = rng.normal(size=(n, 3))

    def landing(self, x, z):
        """When a grain lands near (x, z) on the far shore (for the far field's stalks)."""
        d = (self.dest[:, 0][None, :] - x[:, None]) ** 2 + (self.dest[:, 2][None, :] - z[:, None]) ** 2
        k = np.argmin(d, axis=1)
        return self.t0 + self.delay[k] + self.dur[k]

    def sample(self, t):
        u = (t - self.t0 - self.delay) / self.dur
        live = (u > 0.0) & (u < 1.0)
        if not live.any():
            return None
        i = np.nonzero(live)[0]
        u = u[i]
        start = self.field.heads(self.t0)[self.src[i]]
        end = self.dest[i]
        p = start + (end - start) * u[:, None]
        p[:, 1] += 7.0 * np.sin(np.pi * u) * (0.6 + 0.4 * np.abs(self.jit[i, 1]))
        p += 0.6 * np.sin(np.pi * u)[:, None] * self.jit[i] * [1.0, 0.3, 1.0]
        a = _ss(0.0, 0.08, u) * (1.0 - _ss(0.92, 1.0, u))
        return [dict(pos=p, size=0.07, color=lin(WHEAT) * 2.0, alpha=a, kind="spark", emit=2.2, twinkle=0.4),
                dict(pos=p, size=0.045, color=show("#d9962a"), alpha=a, kind="disc", paint=1.0, paint_light=0.5)]


class Pollen:
    """The fragrance: golden pollen of light rising from the field and drifting on the wind."""

    def __init__(self, t0, t1, n=900, seed=8):
        rng = np.random.default_rng(seed)
        self.t0, self.t1 = t0, t1
        self.p0 = np.stack([rng.uniform(-30, 30, n), rng.uniform(0.6, 1.2, n), rng.uniform(-28, -6, n)], 1)
        self.born = t0 + rng.random(n) * (t1 - t0 - 3.0)
        self.v = np.stack([0.5 + 0.4 * rng.random(n), 0.35 + 0.3 * rng.random(n), rng.normal(0, 0.1, n)], 1)
        self.ph = rng.random(n) * 6.28

    def sample(self, t):
        age = t - self.born
        live = (age > 0) & (age < 7.0)
        if not live.any():
            return None
        i = np.nonzero(live)[0]
        a = age[i]
        p = self.p0[i] + self.v[i] * a[:, None]
        p[:, 0] += 0.3 * np.sin(1.3 * t + self.ph[i])
        al = _ss(0.0, 0.8, a) * (1.0 - _ss(5.0, 7.0, a))
        return dict(pos=p, size=0.05, color=lin(WHEAT) * 1.5, alpha=al, kind="spark", emit=1.6, twinkle=0.8,
                    backlight=1.0)


# ------------------------------------------------------------------------------------- the warm earth
class Earth:
    """Strips of land, filled with a warm earth colour: the near field's shore and the far shore across the water."""

    static = True

    def __init__(self, strips):
        xs, zs, ss = [], [], []
        for z_near, z_far in strips:
            z = z_near
            while z > z_far:
                step = 0.30 + 0.035 * max(SHORE_Z - z, 0.0)
                x = -110.0
                while x < 110.0:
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
    """Practice words rising from the wheat like seeds on the wind. Each starts as a tight seed of light in its
    campaign colour on a wheat head, opens into the readable word as it rises, drifts downwind, and scatters again
    as seeds, letters on the windward side first. Painted, so each shows its exact colour on the bright sky."""

    wants_camera = True

    def __init__(self, field, items, width=3.6, life=5.6):
        """items: (label, t0, x, z) for each word."""
        self.field, self.life = field, life
        self.words = []
        rng = np.random.default_rng(21)
        for label, t0, x, z in items:
            g = glyphs("", [label], n=9000, n_label=0)
            gx = g["x"] - 0.5 * (g["x0"] + g["x1"])
            gy = g["y"] - 0.5 * (g["y0"] + g["y1"])
            m = width / g["width"]
            xn = (gx - gx.min()) / max(gx.max() - gx.min(), 1e-6)
            self.words.append(dict(
                label=label, t0=t0, x=x, z=z, gx=gx * m, gy=gy * m, xn=xn,
                delay=rng.random(len(gx)) * 0.15, jit=rng.normal(size=(len(gx), 3)),
                col=show(PRACTICE[label]), light=lin(PRACTICE[label])))

    def _seed(self, w):
        if "seed_i" not in w:
            f = self.field
            w["seed_i"] = int(np.argmin(np.hypot(f.x - w["x"], f.z - w["z"])))
        return w["seed_i"]

    def sample(self, t, cam):
        R, U, F = cam.basis()
        out = []
        L = self.life
        for w in self.words:
            u = t - w["t0"]
            if u < 0.0 or u > L:
                continue
            head = self.field.heads(w["t0"])[self._seed(w)]
            rise = 2.7 * (1.0 - np.exp(-u / 1.4))
            c = head + np.array([0.5 * u, rise, 0.0])
            e = _ss(0.30 + w["delay"], 0.95 + w["delay"], u)
            v = _ss(L - 2.3 + 0.9 * w["xn"], L - 1.4 + 0.9 * w["xn"], u)
            p = (c[None, :] + (e * w["gx"])[:, None] * R[None, :] + (e * w["gy"])[:, None] * U[None, :]
                 + (1.0 - e)[:, None] * w["jit"] * 0.05)
            p = p + (v ** 1.4)[:, None] * (np.array([2.4, 0.9, 0.0])[None, :] + 0.9 * w["jit"])
            a = _ss(0.0, 0.3, u) * (1.0 - v)
            out.append(dict(pos=p, size=0.03, color=w["col"], alpha=a, kind="disc", paint=1.0, paint_light=0.2,
                            dof=0.0, fog=0.0))
            sa = float(_ss(0.0, 0.2, u) * (1.0 - _ss(0.6, 1.3, u)))
            if sa > 0.0:
                out.append(dict(pos=c[None], size=0.12, color=w["light"] * 2.4, alpha=sa, kind="spark", emit=3.0))
        return out or None


# ----------------------------------------------------------------------------------------- the timeline
NEAR = Field(3400, 42.0, SHORE_Z, -30.0, (LAND[0], LAND[2]), T_LAND + 0.5, 17.0, seed=6,
             gusts=[_snap(T["inter"] + 4.0), _snap(T["v2_living"] - 4.0)])
SOW = Sowing(NEAR, T["v2_grains"])     # the grains leave on the sung word
FAR = Field(5200, 110.0, FAR_Z0, FAR_Z1, (0.0, FAR_Z0 - 4.0), 0.0, 0.0, seed=9, lift=SOW.landing, scale=2.0)

# refrain 1: the nine words on the downbeats, spread across the picture; the last refrain: all nine again
_XS = [-8.0, 5.0, -1.5, 9.5, -10.0, 1.5, 8.0, -5.0, -11.5]
_ZS = [-10.0, -12.0, -8.5, -14.0, -13.0, -9.5, -11.0, -12.5, -10.5]
# one word on each downbeat of the refrain
WAVE1 = [(LABELS[k], b, _XS[k], _ZS[k]) for k, b in enumerate(_bars(T["r1"], 9))]
_XS2 = [9.0, -7.0, 2.0, -12.0, 7.5, -3.0, 11.5, -9.0, 4.0]
_ZS2 = [-12.0, -10.0, -13.5, -11.0, -9.0, -12.5, -10.5, -13.0, -9.5]
WAVE2 = [(LABELS[k], b, _XS2[k], _ZS2[k]) for k, b in enumerate(_bars(T["r2"], 9))]

# the living word waters the lake: rings of light on the downbeats from "Living word" to "...wilderness"
LAKE_RINGS = [(b, (x, SHORE_Z + 0.5), 30.0, 1.0, 7.0)
              for b, x in zip(_bars(T["v2_living"], 3), (0.0, -10.0, 9.0))]

# ------------------------------------------------------------------------------------------- the camera
_B = 3.0
CAMERA = Rig([
    dolly((-1.6, 2.7, 9.5), (-0.8, 2.3, 7.4), 0.0, T["sing"], look=((0.0, 1.9, LAND[2]), (0.0, 1.7, LAND[2])),
          fov=42.0, aperture=0.0, blend=0.0),
    dolly((-0.8, 2.3, 7.4), (0.0, 2.0, 6.4), T["sing"], T["v1_love"], look=((0.0, 1.7, LAND[2]), (0.0, 1.4, LAND[2])),
          fov=42.0, aperture=0.012, blend=_B),
    dolly((0.0, 2.0, 6.4), (1.4, 3.6, 13.8), T["v1_love"], T["r1"], look=((0.0, 1.4, LAND[2]), (0.4, 1.8, -11.0)),
          fov=42.0, aperture=0.012, blend=_B),
    dolly((1.4, 3.6, 13.8), (-3.5, 3.3, 13.0), T["r1"], T["inter"], look=((0.4, 1.8, -11.0), (-1.0, 2.2, -11.0)),
          fov=42.0, aperture=0.010, blend=_B),
    dolly((-3.5, 3.3, 13.0), (0.0, 8.5, 21.0), T["inter"], T["v2_living"], look=((-1.0, 2.2, -11.0), (0.0, 0.5, -40.0)),
          fov=42.0, aperture=0.0, blend=_B),
    dolly((0.0, 8.5, 21.0), (2.0, 3.0, 12.5), T["v2_living"], T["r2"], look=((0.0, 0.5, -40.0), (0.3, 1.6, -12.0)),
          fov=42.0, aperture=0.008, blend=_B),
    dolly((2.0, 3.0, 12.5), (0.0, 3.4, 10.4), T["r2"], SONG_LEN, look=((0.3, 1.6, -12.0), (0.0, 2.6, -11.0)),
          fov=42.0, aperture=0.008, blend=_B),
    dolly((0.0, 3.4, 10.4), (0.5, 3.5, 9.8), SONG_LEN, TOTAL, look=((0.0, 2.6, -11.0), (0.2, 2.6, -11.0)),
          fov=42.0, aperture=0.008, blend=_B),
], blend=1.0, handheld=0.03)

HEART_RISE = BR.HeartForm((LAND[0], 1.6, LAND[2]), size=0.8, face="camera", camera=CAMERA, n=110, scatter=0.8,
                          start=np.tile(np.array(LAND) + [0.0, 0.05, 0.0], (110, 1)),
                          t0=T_LAND + 0.15, t1=T_LAND + 1.6, hold=1.8, release=1.4, then="up", color=WHEAT,
                          point=0.04, bright=1.4)
# heart petals in the nine colours on the wind: "pardon one another", and again with the last refrain to the end
PETALS_PARDON = BR.Hearts("petal", n=40, center=(0.0, 2.4, -11.0), box=(30.0, 3.8, 12.0), size=(0.16, 0.28),
                          colors=NINE, drift=(0.7, 0.18, 0.0), sway=0.3, paint=1.0, t0=T["v2_pardon"],
                          t1=T["v2_living"] + 1.0, fade=1.6, seed=12)
PETALS_END = BR.Hearts("petal", n=36, center=(0.0, 2.6, -11.0), box=(30.0, 4.0, 12.0), size=(0.16, 0.28),
                       colors=NINE, drift=(0.6, 0.16, 0.0), sway=0.3, paint=1.0, t0=T["r2"], t1=TOTAL + 5.0,
                       fade=2.0, seed=13)


def _setup(scene):
    scene.add("earth", Earth([(SHORE_Z, -31.0), (FAR_Z0, FAR_Z1 - 30.0)]), reflect=False, depth_of_field=False,
              mask=Mask("sky", sky="flat", color="#8c6a3a", grow=0.05, soft=6.0))
    scene.add("grain", Grain())
    scene.add("ground ring", Rings([(T_LAND, (LAND[0], LAND[2]), 3.4, 1.0, 2.6)],
                                   keep=lambda p: p[:, 2] < SHORE_Z + 0.2))
    scene.add("near field", NEAR)
    scene.add("far field", FAR)
    scene.add("sowing", SOW)
    scene.add("lake rings", Rings(LAKE_RINGS, keep=lambda p: p[:, 2] > SHORE_Z + 0.3))
    scene.add("pollen", Pollen(_snap(T["v2_fragrance"]), T["r2"] + 2.0))
    scene.add("heart rise", HEART_RISE)
    scene.add("petals pardon", PETALS_PARDON)
    scene.add("petals end", PETALS_END)
    # built here, not at import: the cloud job imports the song with NumPy alone to count its frames
    scene.add("words 1", SeedWords(NEAR, WAVE1))
    scene.add("words 2", SeedWords(NEAR, WAVE2))


# golden hour; the light swells on "Holy word ... lights up", softens for the interlude, warms deeper for the
# fragrance and glows fullest in the last refrain
_GH = dict(base="golden", sky_top="#2a5a9c", sky_mid="#7e9cc6", sky_hor="#f0b066", sun_color="#ffd89a",
           sun_int=0.75, sun_el=6.0, sun_az=193.0, sun_glow=0.45, stars=0.0, milky=0.0, clouds=0.30,
           haze=0.22, haze_color="#e0a873", mist=0.0, mist_color="#e8c49a", hill_color="#5e5878",
           water="#1e3454", ripple=0.3, rays=0.35, dust=0.25, dust_color="#fff0c8", dust_color2="#F2B25E",
           bokeh=0.1, exposure=0.82)
_LOOKS = dict(
    goldenhour=_GH,
    radiant=dict(_GH, sun_int=0.95, rays=0.6, sun_glow=0.55, dust=0.4, exposure=0.86),
    rest=dict(_GH, sun_int=0.7, rays=0.3, clouds=0.36),
    deepgold=dict(_GH, sky_top="#28508e", sky_mid="#8c94b8", sky_hor="#f2a256", sun_el=4.5, sun_color="#ffc985",
                  haze_color="#e49a62", rays=0.45, dust=0.45),
    glory=dict(_GH, sky_hor="#f4ac5c", sun_int=0.95, sun_el=4.5, sun_color="#ffd08a", rays=0.6, sun_glow=0.55,
               dust=0.45, exposure=0.86),
)
P3D = dict(
    camera=CAMERA,
    world=dict(looks=_LOOKS, arch=None, keep_hue=0.6, look=[
        (0.0, "goldenhour"), (T["v1_holy"] + 2.0, "radiant", 6.0), (T["inter"] + 3.0, "rest", 5.0),
        (T["v2"], "goldenhour", 4.0), (T["v2_fragrance"] + 1.0, "deepgold", 6.0), (T["r2"] + 2.0, "glory", 8.0)]),
    setup=_setup,
)
