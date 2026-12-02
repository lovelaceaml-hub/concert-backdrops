"""Song 02, The Rose: 15 second style test (December 2026 campaign style round).

Style: "a single rose of light". One rose made of points of light floats on the still, dark mirror water at
night, in the trio's silver and pale violet (the palette of the original promo, engine/songs/s02_the_rose.py).
It slowly opens; its outer petals loosen and drift up, and as they rise each petal turns into a small heart in
one of the nine campaign colours. Then the petals themselves fly together into the words of Encouragement (the
expression this song speaks in the promo), in their campaign violet, held long enough to read, and the words
rise away like a prayer. Calm and simple: one subject, open dark space, a slow push in, no cuts.

   0.0 to  1.2   fade in: stars over a silver violet horizon, the bud already glowing on the water
   0.5 to  7.5   the rose opens, outer petals first; its reflection opens with it
   4.5 to 13.5   loosened petals rise from the rim and become hearts in the nine colours
   7.0 to  9.4   petals stream up out of the rose and land as the Encouragement
   9.4 to 12.8   Encouragement is read (3.4 seconds)
  12.8 to 14.6   it rises away as flakes and sparks; the rose glows on
  14.2 to 15.0   fade out

The clock is the style test's own (0 to 15 s); the music is a 15 second excerpt of the organisers' recording
cut by the style test job (see STYLE_TEST below). The music measurements (FEATURES) drive the breathing of the
light through the base song, as in every promo.
"""
import numpy as np

import songs.s03_original as _base

TOTAL = 15.0
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = 15.0
_base.SONG_END = 15.0
_base.FADE = _base.Track([(0.0, 0.0), (1.2, 1.0), (14.2, 1.0), (TOTAL, 0.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.CREDIT["t_in"], _base.CREDIT["t_full"] = 1e9, 1e9 + 1.0
_base.CREDIT["t_move"], _base.CREDIT["t_rest"] = 1e9 + 2.0, 1e9 + 3.0
_base.WAVES = []
_base.FRAGMENTS = []
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import words as PW  # noqa: E402
from p3d.api import lin  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402

TOTAL = 15.0
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = 15.0
SONG_END = 15.0
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.0
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE
FRAGMENTS = []

# The excerpt of the recording this test plays: chosen by the style test job from the measured loudness and
# sung presence of the organisers' recording (seconds of the original file). Written here for the record.
STYLE_TEST = dict(song="02 The Rose", recording="s02.m4a", start=None, length=TOTAL)

# ------------------------------------------------------------------------------------------- the palette
# the trio's silver and pale violet (s02_the_rose.py: AURORA "#c9d8ff", "#e4d8ff", violet glow "#b293e7")
SILVER = "#f4f2ff"
SILVER_BLUE = "#c9d8ff"
PALE_VIOLET = "#e4d8ff"
VIOLET = "#b293e7"
ENCOURAGEMENT = "#9E6AF6"             # the campaign colour of Encouragement (engine/p3d/words.py)

ROSE_AT = np.array([0.0, 0.55, 0.0])  # the rose's heart, floating just above the water


def _ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _mix(a, b, u):
    u = np.asarray(u, np.float64)[..., None]
    return a * (1.0 - u) + b * u


# ------------------------------------------------------------------------------------------------ the rose
class Rose:
    """A rose of light: 26 cupped petals in a golden-angle spiral, each a lattice of small points, brighter on
    its rim. open(t) lifts the petals outward, outer ones first. Pure numpy (sampled every frame)."""

    N_PETALS = 26
    PER = 1500

    def __init__(self, at=ROSE_AT, size=1.0, t_open=(0.5, 7.5)):
        self.at = np.asarray(at, np.float64)
        self.size = float(size)
        self.t_open = t_open
        rng = np.random.default_rng(2002)
        k = np.arange(self.N_PETALS)
        self.rank = k / (self.N_PETALS - 1)                  # 0 innermost, 1 outermost
        self.phi = np.radians(137.508 * k + 11.0)
        self.length = self.size * (0.20 + 0.62 * self.rank ** 0.8)
        self.width = self.length * (0.70 + 0.25 * self.rank)
        # each petal's points: s along the petal (0 base, 1 tip), w across (-1..1)
        s = rng.random((self.N_PETALS, self.PER)) ** 0.75
        w = rng.uniform(-1.0, 1.0, (self.N_PETALS, self.PER))
        self.s, self.w = s, w
        prof = np.sin(np.pi * np.clip(s, 0, 1) ** 0.85) ** 0.6     # width along the petal
        edge = np.abs(w)
        self.prof = prof
        self.rim = np.clip((edge - 0.78) / 0.22, 0, 1) + np.clip((s - 0.88) / 0.12, 0, 1)
        self.seed = rng.random((self.N_PETALS, self.PER))
        # colour: silver white at the heart, pale violet on the petals, violet on the rims
        u = np.clip(0.55 * self.rank[:, None] + 0.45 * s, 0, 1)
        c = _mix(lin(SILVER), lin(PALE_VIOLET), u)
        self.color = _mix(c, lin(VIOLET), np.clip(self.rim, 0, 1) * (0.35 + 0.5 * self.rank[:, None]))

    def openness(self, t):
        """0 (bud) to 1 (open) for each petal: the outer petals open first."""
        a, b = self.t_open
        lag = (1.0 - self.rank) * 0.45 * (b - a)
        return _ss(a + lag, b - 0.25 * (b - a) * self.rank + lag * 0.3, t)

    def petal_frame(self, t):
        o = self.openness(t)
        # elevation of the petal from the vertical: closed bud 8 to 22 degrees, open 28 to 84 degrees
        el_closed = np.radians(8.0 + 14.0 * self.rank)
        el_open = np.radians(28.0 + 56.0 * self.rank ** 0.9)
        el = el_closed + (el_open - el_closed) * o
        breathe = 0.02 * np.sin(1.3 * t + 3.0 * self.rank)
        return o, el + breathe

    def points(self, t):
        o, el = self.petal_frame(t)
        P = self.N_PETALS
        cph, sph = np.cos(self.phi)[:, None], np.sin(self.phi)[:, None]
        rad = np.stack([cph, np.zeros_like(cph), sph], -1)          # outward along the water
        tan = np.stack([-sph, np.zeros_like(cph), cph], -1)         # across the petal
        up = np.array([0.0, 1.0, 0.0])
        s, w = self.s, self.w
        L = self.length[:, None]
        # the petal's spine: leaves the base at elevation el and curls outward toward the tip as it opens
        curl = (0.25 + 0.9 * o[:, None]) * s ** 2
        ang = el[:, None] + curl
        base_r = 0.05 * self.size * (0.3 + self.rank[:, None])
        along = L * s
        spine_out = base_r + along * np.sin(ang)
        spine_up = along * np.cos(ang) - 0.08 * self.size * self.rank[:, None] * o[:, None]
        half = 0.5 * self.width[:, None] * self.prof
        # cupping: the sides of a petal lift toward the middle (less as it opens)
        across = w * half
        cup = (w ** 2) * half * (0.55 - 0.35 * o[:, None])
        pos = (self.at[None, None, :] + rad * spine_out[..., None] + up[None, None, :] * spine_up[..., None]
               + tan * across[..., None] + up[None, None, :] * cup[..., None] * np.cos(ang)[..., None]
               - rad * (cup * np.sin(ang))[..., None])
        pos = pos.reshape(-1, 3)
        pos[:, 1] = np.maximum(pos[:, 1], 0.03 + 0.02 * self.seed.reshape(-1))   # open petals rest on the water
        return pos, o

    def sample(self, t):
        pos, o = self.points(t)
        env = self.glow(t)
        bright = (0.50 + 0.9 * self.rim.reshape(-1)) * env
        tw = 0.85 + 0.15 * np.sin(6.0 * t + 40.0 * self.seed.reshape(-1))
        col = self.color.reshape(-1, 3) * (bright * tw)[:, None] * 0.42
        core_a = 0.25 + 0.75 * _ss(0.0, 1.5, t)
        heart = dict(pos=np.array([self.at + [0.0, 0.10 * self.size, 0.0]]), size=0.55 * self.size,
                     color=lin(PALE_VIOLET) * 0.9 * env, alpha=0.55 * core_a, kind="soft", fog=0.0)
        spark = dict(pos=np.array([self.at + [0.0, 0.12 * self.size, 0.0]]), size=0.07 * self.size,
                     color=lin(SILVER) * 2.5 * env, alpha=core_a, kind="spark", emit=2.0, fog=0.0)
        return [dict(pos=pos, size=0.013 * self.size, color=col, alpha=0.95, kind="soft", fog=0.0,
                     seed=self.seed.reshape(-1)), heart, spark]

    def glow(self, t):
        return 0.85 + 0.25 * _ss(0.5, 7.5, t) + 0.10 * np.sin(1.7 * t)

    def rim_points(self, t, n=4000):
        """Points on the outer petals (where the shedding petals and the words come from)."""
        pos, _ = self.points(t)
        pos = pos.reshape(self.N_PETALS, self.PER, 3)[-10:]
        pos = pos.reshape(-1, 3)
        j = (np.arange(n) * len(pos)) // n
        return pos[j]


ROSE = Rose(size=1.7)


class _RimSource:
    """The outer petals as a point set (the source of the Encouragement's petals)."""

    def sample(self, t):
        return dict(pos=ROSE.rim_points(t), size=0.01, color=(0.0, 0.0, 0.0), alpha=0.0)


# ----------------------------------------------------------------------------- petals that become hearts
NINE = [e["color"] for e in PW.EXPRESSIONS]


class PetalsToHearts:
    """Loosened petals leave the rim one by one, rise and sway on a light air, and as they rise each one turns
    into a small heart in a campaign colour (the nine colours in turn)."""

    def __init__(self, t0=4.5, t1=12.0, rate=5.5, life=5.0, turn=(1.3, 2.3)):
        rng = np.random.default_rng(22)
        n = int((t1 - t0) * rate)
        self.birth = t0 + (t1 - t0) * (np.arange(n) + rng.random(n) * 0.8) / n
        self.phi = rng.random(n) * 2 * np.pi
        self.rise = 0.30 + 0.25 * rng.random(n)
        self.out = 0.22 + 0.25 * rng.random(n)
        self.sway = rng.random(n) * 2 * np.pi
        self.turn_at = turn[0] + (turn[1] - turn[0]) * rng.random(n)
        self.spin = rng.uniform(-1.5, 1.5, n)
        self.tumble = rng.uniform(1.5, 3.5, n)
        self.col = np.array([lin(NINE[k % 9]) for k in rng.permutation(n)])
        self.life = life
        self.n = n

    def sample(self, t):
        age = t - self.birth
        live = (age > 0) & (age < self.life)
        if not live.any():
            return None
        a = age[live]
        phi = self.phi[live] + 0.10 * a
        r0 = 0.70 * ROSE.size * (0.6 + 0.4 * ROSE.openness(t)[-1])
        r = r0 + self.out[live] * a
        x = np.cos(phi) * r + 0.12 * np.sin(1.4 * a + self.sway[live]) + 0.10 * a
        z = np.sin(phi) * r * 0.6
        y = ROSE.at[1] + 0.15 + self.rise[live] * a ** 1.15 + 0.05 * np.sin(2.0 * a + self.sway[live])
        pos = np.stack([x, y, z], -1)
        k = _ss(self.turn_at[live] - 0.35, self.turn_at[live] + 0.35, a)       # 0 a petal, 1 a heart
        fade = _ss(0.0, 0.4, a) * (1.0 - _ss(self.life - 1.3, self.life, a))
        rot = np.stack([self.spin[live] * a, self.tumble[live] * a], -1)
        petal_c = lin(PALE_VIOLET) * 0.9
        out = []
        pa = fade * (1.0 - k)
        if (pa > 0.01).any():
            out.append(dict(pos=pos, size=0.11, color=np.broadcast_to(petal_c, pos.shape), alpha=pa, kind="petal",
                            rot=rot, emit=0.6, fog=0.2))
        ha = fade * k
        if (ha > 0.01).any():
            hrot = np.stack([0.25 * np.sin(0.8 * a + self.sway[live]), 0.6 * np.sin(1.1 * a)], -1)
            out.append(dict(pos=pos, size=0.16 + 0.03 * k, color=self.col[live] * 1.6, alpha=ha, kind="heart",
                            rot=hrot, emit=1.2, fog=0.2))
            # the moment of turning: a small flash in the heart's colour
            fl = np.exp(-((a - self.turn_at[live]) / 0.18) ** 2) * fade
            if (fl > 0.02).any():
                out.append(dict(pos=pos, size=0.30, color=self.col[live] * 1.2, alpha=0.5 * fl, kind="soft"))
        return out or None


HEARTS = PetalsToHearts()

# ------------------------------------------------------------------------------------------------- camera
LOOK = (0.0, 1.05, 0.0)
CAMERA = Rig([
    dolly((0.0, 1.75, 8.0), (0.0, 1.45, 6.1), 0.0, TOTAL, look=((0.0, 1.20, 0.0), LOOK), fov=38.0, aperture=0.03,
          focus=lambda t: ROSE_AT, ease="smooth"),
], handheld=0.05)

# ------------------------------------------------------------------------------------------------- words
_T_IN, _T_READ0, _T_READ1, _T_OUT = 7.0, 9.4, 12.8, 14.6
_MID = 0.5 * (_T_READ0 + _T_READ1)
_LAYOUT = Rig([dolly((0.0, 1.75, 8.0), (0.0, 1.45, 6.1), 0.0, TOTAL, look=((0.0, 1.20, 0.0), LOOK), fov=38.0,
                     ease="smooth")])
_DEPTH = 12.0
WORDS = PW.Words([
    dict(expr="Encouragement", pos=PW.place(_LAYOUT, _MID, 0.5, 0.72, _DEPTH),
         em=PW.em_for(_LAYOUT, _MID, _DEPTH, 82), t_in=_T_IN, t_read0=_T_READ0, t_read1=_T_READ1, t_out=_T_OUT,
         arrive="morph", source=_RimSource(), carry="petal", carry_colors=[PALE_VIOLET, VIOLET, SILVER],
         leave="rise", pill=True),
], face="camera", camera=CAMERA)


# ------------------------------------------------------------------------------------------------- world
WORLD = WORDS.world(dict(
    looks=dict(rose_night=dict(
        base="night", sky_top="#04030c", sky_mid="#121230", sky_hor="#3b3a6c", sun_color=PALE_VIOLET,
        sun_int=0.16, sun_el=6.0, sun_az=180.0, sun_size=0.9, sun_glow=0.8, stars=0.9, milky=0.15, clouds=0.12,
        hills=0.7, hill_height=0.6, hill_color="#05051a", haze=0.45, haze_color="#2c2a58", mist=0.30,
        mist_height=1.2, mist_color="#38345f", water="#020207", mirror=1.0, ripple=0.22, dust=0.35,
        dust_color=PALE_VIOLET, dust_color2=SILVER_BLUE, bokeh=0.45)),
    look="rose_night", arch=None, react=dict(beat=0.15, level=0.25),
))


def _setup(scene):
    scene.add("rose", ROSE)
    scene.add("petals to hearts", PW.KeepClear(HEARTS, WORDS))
    WORDS.add_to(scene)
    WORDS.check(CAMERA, need_all=False)


P3D = dict(camera=CAMERA, world=WORLD, setup=_setup)
