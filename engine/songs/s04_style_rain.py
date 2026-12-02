"""Song 04, I'm Sorry, Please Forgive Me: 15 second style test "Rain into light" (2026-12-01).

Built on the original promo (engine/songs/s04_im_sorry.py): the same dark open space, concentrated light, the
arch of nine lights and the campaign's readable words, kept calm and simple (no people, no camera flights).

Music: recording 0:25.0 to 0:40.0 (clip audio/style/s04-style-15s.mp3), the song's title line. Sung word times
in clip seconds (measured on the recording): "I'm sorry" 2.3 to 4.3, "please forgive me" 5.0 to 7.4, the line
ends 14.6.

   0.0 to  2.3   gentle rain falls on dark night water; where each drop lands it becomes a small warm light
                 that lingers on the lake, with a faint ring
   1.4 to  3.8   "I'm sorry. It must have been hard on you." forms in the Apology colour as "I'm sorry" is sung
   2.4 to  5.6   the lights on the water rise, one by one in the pen's order, and gather into the Apology
                 symbol standing just above the lake (complete as "please forgive me" is sung)
   6.0 to 12.5   forgiveness settles: the rain eases and stops, drops now land in the nine campaign colours,
                 the sky warms from rain dark navy to a soft pink dawn, hearts of light drift up in pink and gold
  12.0 to 13.4   the words fly into the Apology light of the arch, which flares and gains a fresh ring
  13.4 to 15.0   the symbol breathes in the warm light; a gentle fade
"""
import math
import os

import numpy as np

from track import Track
from p3d import brand as BR
from p3d.camera import Rig, dolly

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))   # repository root (this file is engine/songs/)
SONG_ID = os.environ.get("SONG", os.path.splitext(os.path.basename(__file__))[0])
FEATURES = os.environ.get("FEATURES", os.path.join(ROOT, "work", SONG_ID, "features.npz"))
AUDIO_FILE = "audio/style/s04-style-15s.mp3"
SOURCE_WINDOW = (25.0, 40.0)   # seconds of the full recording this clip covers

FPS = 30               # the Render workflow's fps=60 raises this (engine/output.py)
W, H = 1920, 1080
ASPECT = W / H
TOTAL = 15.0
MUSIC_END = 14.9
SONG_END = 15.0
NFRAMES = int(round(TOTAL * FPS))
HORIZON = 0.44         # where the 3D lake meets the sky with this camera (screen fraction from the bottom)
RIDGE_X0, RIDGE_W = 0.035, 0.93

SUNG_SORRY, SUNG_FORGIVE, LINE_END = 2.3, 5.0, 14.6
WARM_START = 6.0       # forgiveness begins to settle

APOLOGY = "#F6CE46"    # campaign colour of the Apology (engine/p3d/words.py)
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
PINK = "#EE62A6"       # the campaign's pink (Consideration), the warmth of forgiveness
lin = BR.lin


def _db(x):
    return 20.0 * np.log10(np.maximum(x, 1e-7))


def _ar(x, attack, release):
    """One-pole follower with separate attack and release times (seconds)."""
    a = np.exp(-1.0 / (FPS * max(attack, 1e-4)))
    r = np.exp(-1.0 / (FPS * max(release, 1e-4)))
    y = np.zeros_like(x)
    v = 0.0
    for i, s in enumerate(x):
        k = a if s > v else r
        v = k * v + (1.0 - k) * s
        y[i] = v
    return y


def _gauss(x, sigma_frames):
    n = int(sigma_frames * 4) + 1
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma_frames) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(x, n, mode="edge"), k, mode="valid")


def _ss(a, b, x):
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


class Song:
    """The music's loudness and onsets (from engine/analyze.py), as in the original promo."""

    def __init__(self):
        d = np.load(FEATURES)
        t = d["times"]
        ft = np.arange(NFRAMES) / FPS
        self.ft = ft
        n = np.clip((_db(d["rms"]) + 36.0) / 23.0, 0.0, 1.0)
        n_f = np.interp(ft, t, n, right=0.0)
        self.env = _ar(n_f, 0.07, 0.45)
        self.env_slow = _gauss(n_f, 1.4 * FPS)
        hi = _db(d["high"])
        lo_, hi_ = np.percentile(hi[t < MUSIC_END], [10, 98])
        self.hi = _ar(np.interp(ft, t, np.clip((hi - lo_) / max(hi_ - lo_, 1e-6), 0, 1), right=0.0), 0.04, 0.35)
        on = np.clip(d["onset"] / np.percentile(d["onset"], 99), 0.0, 1.4)
        idx = np.minimum((t * FPS).astype(int), NFRAMES - 1)
        pooled = np.zeros(NFRAMES)
        np.maximum.at(pooled, idx, on)
        self.pulse = _ar(pooled, 0.001, 0.28)
        # the flat skyline is hidden by the 3D world; keep a low quiet ridge for the engine's texture
        self.ridge = np.full(2048, 0.006, dtype="f4")
        self.rings = []
        self.ring_t = np.array([])

    def lantern(self, t):
        return 0.5, HORIZON

    def rings_at(self, t, n=16, life=4.5):
        return []


# ----------------------------------------------------------------- the flat (2D) timeline, mostly quiet
SKY_TOP = Track([(0, lin("#04061a")), (TOTAL, lin("#04061a"))])
SKY_MID = Track([(0, lin("#0d1438")), (TOTAL, lin("#0d1438"))])
SKY_HOR = Track([(0, lin("#26305e")), (TOTAL, lin("#26305e"))])
GLOW = Track([(0, lin("#ffe2c6")), (TOTAL, lin("#ffe2c6"))])
SUN_INT = Track([(0, 0.0), (TOTAL, 0.0)])
SUN_Y = Track([(0, 0.44), (TOTAL, 0.44)])
SUN_SIZE = Track([(0, 0.12), (TOTAL, 0.12)])
STARS = Track([(0, 0.0), (TOTAL, 0.0)])
MILKY = Track([(0, 0.0), (TOTAL, 0.0)])
CLOUDS = Track([(0, 0.0), (TOTAL, 0.0)])
AURORA = Track([(0, 0.0), (TOTAL, 0.0)])
RAIN = Track([(0, 0.0), (TOTAL, 0.0)])          # the rain is 3D (RainIntoLight below)
MOTES = Track([(0, 0.0), (TOTAL, 0.0)])
LANTERNS = Track([(0, 0.0), (TOTAL, 0.0)])
PETALS = Track([(0, 0.0), (TOTAL, 0.0)])
TRAIL = Track([(0, 0.45), (TOTAL, 0.6)])
ZOOM = Track([(0, 1.0), (TOTAL, 1.0)])
EXPOSURE = Track([(0, 1.0), (TOTAL, 1.0)])
FADE = Track([(0, 0.0), (0.7, 1.0), (TOTAL - 0.8, 1.0), (TOTAL - 0.05, 0.0)])
RAYS = Track([(0, 0.0), (TOTAL, 0.0)])
PART = Track([(0, 0.0), (TOTAL, 0.0)])
TEXT_SHADOW = 1.0
BOTTOM_CALM = 0.0


def MOTE_COLORS(t):
    return ("#ffe4bf", "#ffb98c")


PETAL_COLORS = ("#ff9fb2", "#ffe0d2")

# Nine lights on an arch over the stage, one for each expression (as in every promo)
STAR_POS = []
for i in range(9):
    x = 0.12 + 0.095 * i
    y = 0.895 - 0.085 * ((x - 0.5) / 0.38) ** 2
    STAR_POS.append((x, y))

# Stars lit before song 04 in the concert: 3 Apology (song 03), 7 Encouragement and 9 Compliment (song 01).
# Here Apology is spoken again: its words fly into its light, which flares with a fresh ring.
OFF = dict(form=1e9, hold=1e9, star=1e9)
LIT = dict(form=1e9, hold=1e9, star=-100.0)
WORDS_FORM, WORDS_HOLD, WORDS_ARRIVE = 1.4, 12.0, 13.4
PHRASES = [
    dict(label="Greeting", lines=["“How are you?”"], size=176, **OFF),
    dict(label="Gratitude", lines=["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"], size=118, **OFF),
    dict(label="Apology", lines=["“I’m sorry.", "It must have been hard on you.”"], size=124,
         form=WORDS_FORM, hold=WORDS_HOLD, star=-100.0, arrive=WORDS_ARRIVE, color=APOLOGY, glow="#fff0c2"),
    dict(label="Inclusiveness", lines=["“It’s okay. I understand.”"], size=150, **OFF),
    dict(label="Concession", lines=["“Please, after you.”"], size=164, **OFF),
    dict(label="Respect", lines=["“I’d love to hear more", "about your thoughts.”"], size=128, **OFF),
    dict(label="Encouragement", lines=["“I’ll pray (or root) for you.", "Everything will go well.”"], size=118, **LIT),
    dict(label="Consideration", lines=["“Can I give you a hand", "with anything?”"], size=128, **OFF),
    dict(label="Compliment", lines=["“You’re amazing.", "You’re doing great!”"], size=140, **LIT),
]
FORM_DUR = 2.4
NINTH = 1e9
TITLE_HIT = 1e9
TITLE = dict(label="Healing Concert", lines=["The Words of Mother’s Love"], size=150, **OFF)
FRAGMENTS = []
TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)

# The song's title rests small in the top left corner from the first second (no centre card in 15 seconds)
CREDIT = dict(song="I’m Sorry, Please Forgive Me", concert="The Words of Mother’s Love Healing Concert",
              t_in=0.4, t_full=1.4, t_move=-2.0, t_rest=-1.0, scale=0.34, alpha_rest=0.58,
              margin_x=0.030, margin_top=0.048)


def credit_state(t, bbox):
    """Centre, scale and strength of the title block; bbox is its size at full card size."""
    c = CREDIT
    x0, x1, y0, y1 = bbox
    a_in = _ss(c["t_in"], c["t_full"], t)
    m = _ss(c["t_move"], c["t_rest"], t)
    scale = c["scale"] ** m
    cx0, cy0 = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    tx = c["margin_x"] + c["scale"] * (x1 - x0) / 2.0
    ty = 1.0 - c["margin_top"] - c["scale"] * (y1 - y0) / 2.0
    cx, cy = cx0 * (1 - m) + tx * m, cy0 * (1 - m) + ty * m
    alpha = a_in * (1.0 + (c["alpha_rest"] - 1.0) * m)
    return (cx, cy, scale, alpha), (cx0, cy0)


# Waves of light that cross the sky when a light is lit (time, x, y, strength): Apology's light flares again
WAVES = [(WORDS_ARRIVE, STAR_POS[2][0], STAR_POS[2][1], 0.6)]


# ----------------------------------------------------------------------------------------- the 3D world
SYMBOL_AT = np.array([0.0, 1.15, 0.0])      # centre of the Apology symbol, standing just above the lake
SYMBOL_H = 1.75                              # its height in metres (about a sixth of the picture)

CAMERA = Rig([
    # one slow, calm push toward the water; the symbol's plane (z = 0) stays in focus
    dolly((0.0, 1.70, 14.6), (0.0, 1.58, 13.2), 0.0, TOTAL, look=((0.0, 2.30, 0.0), (0.0, 2.22, 0.0)), fov=40.0,
          aperture=0.025, focus="target", ease="smooth"),
], blend=1.5, handheld=0.06)


def rain_rate(t):
    """Drops a second over the whole lake: a steady gentle rain that eases after forgiveness and stops."""
    return 140.0 * (1.0 - _ss(WARM_START + 0.5, 11.8, t)) + 0.0


class RainIntoLight:
    """Gentle rain in depth. Each drop falls as a fine cool streak; where it lands on the lake it becomes a
    small soft light that lingers (with a faint ring spreading on the water), warm gold before forgiveness and
    the nine campaign colours after. 520 of the early lights rise and gather, in the pen's order, into the
    Apology symbol. A pure function of t, so every cloud part renders the same frames."""

    FALL_H = 9.0

    def __init__(self, seed=404):
        rng = np.random.default_rng(seed)
        # birth times by integrating the rate (from before the clip, so the rain is already falling at 0)
        births, t = [], -2.0
        while t < TOTAL:
            r = rain_rate(max(t, 0.0))
            if r < 0.5:
                break
            t += float(rng.exponential(1.0 / r))
            births.append(t)
        k = len(births)
        self.tb = np.array(births)
        self.v = 6.2 + 1.6 * rng.random(k)                     # gentle: slower than real rain
        self.tl = self.tb + self.FALL_H / self.v                # when it lands
        # spread over the visible lake, denser far away (the lake recedes)
        zz = rng.random(k)
        self.z = 9.0 - 34.0 * zz ** 0.7
        half = 3.2 + (9.0 - self.z) * 0.36                      # wider further away (the view's width)
        self.x = (rng.random(k) * 2.0 - 1.0) * half
        self.life = 2.4 + 2.6 * rng.random(k)
        self.sz = 0.07 + 0.07 * rng.random(k)
        self.seed = rng.random(k).astype(np.float32)
        warm = np.stack([lin("#ffe2a8"), lin("#fff1cf"), lin("#ffd38a")])
        nine = np.stack([_pastel(c) for c in NINE])
        cw = warm[rng.integers(0, 3, k)]
        cn = nine[rng.integers(0, 9, k)]
        late = _smooth_arr((self.tl - WARM_START) / 2.5)
        self.col = cw * (1 - late[:, None]) + cn * late[:, None]
        # the symbol: points along the Apology's lines, each lit by a drop that landed near the middle early on
        sp = BR.symbol_points("Apology", 520)
        self.sym_xy = sp["xy"]
        self.sym_order = sp["order"]
        m = len(self.sym_xy)
        self.sym_src = np.stack([(rng.random(m) * 2 - 1) * 5.5, np.full(m, 0.03), 4.5 - 12.0 * rng.random(m)], axis=1)
        self.sym_land = 0.1 + 2.1 * rng.random(m)
        self.sym_rise = 2.4 + 1.7 * self.sym_order + 0.25 * rng.random(m)
        self.sym_fly = 1.3 + 0.4 * rng.random(m)
        self.sym_seed = rng.random(m).astype(np.float32)
        self.sym_tgt = SYMBOL_AT[None, :] + np.stack([self.sym_xy[:, 0] * SYMBOL_H, self.sym_xy[:, 1] * SYMBOL_H,
                                                      np.zeros(m)], axis=1)

    def sample(self, t):
        out = []
        # falling streaks
        f = np.nonzero((self.tb <= t) & (t < self.tl))[0]
        if len(f):
            y = self.FALL_H - self.v[f] * (t - self.tb[f])
            p1 = np.stack([self.x[f], y, self.z[f]], axis=1)
            p2 = p1 + np.array([0.012, 0.42, 0.0])
            near = np.clip((9.0 - self.z[f]) / 30.0, 0.25, 1.0)
            out.append(dict(pos=p1.astype(np.float32), pos2=p2.astype(np.float32), size=0.012,
                            color=lin("#c9d8ff") * 0.55, alpha=(0.40 * near).astype(np.float32), kind="line",
                            reflect=False))
        # landed lights on the water
        age = t - self.tl
        l = np.nonzero((age >= 0.0) & (age < self.life))[0]
        if len(l):
            a = age[l]
            env = (0.45 + 0.9 * np.exp(-a / 0.18)) * np.clip((self.life[l] - a) / 1.2, 0.0, 1.0)
            pos = np.stack([self.x[l], np.full(len(l), 0.03), self.z[l]], axis=1).astype(np.float32)
            out.append(dict(pos=pos, size=self.sz[l].astype(np.float32), color=self.col[l] * 1.5,
                            alpha=env.astype(np.float32), kind="soft", seed=self.seed[l], twinkle=0.25))
            fresh = a < 0.3
            if fresh.any():
                out.append(dict(pos=pos[fresh], size=(self.sz[l][fresh] * 1.6).astype(np.float32),
                                color=self.col[l][fresh] * 0.8 + 0.4, alpha=(1.0 - a[fresh] / 0.3).astype(np.float32),
                                emit=1.4, kind="spark", seed=self.seed[l][fresh], twinkle=0.5))
            # faint rings spreading on the water (flat circles: ellipses in perspective, as real ripples)
            rg = np.nonzero(a < 1.3)[0]
            if len(rg):
                K = 18
                ang = np.linspace(0.0, 2.0 * math.pi, K, endpoint=False)
                rr = 0.10 + 0.55 * a[rg]
                cx, cz = self.x[l][rg], self.z[l][rg]
                rp = np.stack([(cx[:, None] + rr[:, None] * np.cos(ang)[None, :]).ravel(),
                               np.full(len(rg) * K, 0.02),
                               (cz[:, None] + rr[:, None] * np.sin(ang)[None, :]).ravel()], axis=1)
                ra = np.repeat(0.22 * (1.0 - a[rg] / 1.3) ** 1.5, K)
                rc = np.repeat(self.col[l][rg], K, axis=0) * 0.9
                out.append(dict(pos=rp.astype(np.float32), size=0.03, color=rc, alpha=ra.astype(np.float32),
                                kind="soft", reflect=False))
        # the symbol's lights: on the water, rising, then the Apology symbol
        out.extend(self._symbol(t))
        return out

    def _symbol(self, t):
        land = t - self.sym_land
        on = land >= 0.0
        if not on.any():
            return []
        u = np.clip((t - self.sym_rise) / self.sym_fly, 0.0, 1.0)
        e = u * u * (3.0 - 2.0 * u)
        src, tgt = self.sym_src, self.sym_tgt
        pos = src * (1 - e[:, None]) + tgt * e[:, None]
        arc = np.sin(math.pi * e) * (0.9 + 0.6 * self.sym_seed)
        pos[:, 1] += arc
        pos[:, 0] += np.sin(math.pi * e) * 0.6 * np.sin(self.sym_seed * 12.0)
        warm = _ss(WARM_START + 1.0, 11.0, t)
        col = lin(APOLOGY) * 1.5
        flare = np.exp(-np.maximum(land, 0.0) / 0.18)
        settled = u >= 1.0
        breath = 0.88 + 0.12 * math.sin(t * 1.7)
        a = np.where(u <= 0.0, 0.5 + 0.8 * flare, np.where(settled, breath, 1.0)) * on
        size = np.where(settled, 0.045, np.where(u > 0.0, 0.07, 0.11))
        out = [dict(pos=pos.astype(np.float32), size=size.astype(np.float32), color=col, alpha=a.astype(np.float32),
                    kind="soft", seed=self.sym_seed, twinkle=0.2)]
        fl = (u > 0.0) & (u < 1.0)
        if fl.any():
            # a short trail behind each rising light
            u0 = np.clip(u - 0.10, 0.0, 1.0)
            e0 = u0 * u0 * (3.0 - 2.0 * u0)
            p0 = src * (1 - e0[:, None]) + tgt * e0[:, None]
            p0[:, 1] += np.sin(math.pi * e0) * (0.9 + 0.6 * self.sym_seed)
            p0[:, 0] += np.sin(math.pi * e0) * 0.6 * np.sin(self.sym_seed * 12.0)
            out.append(dict(pos=pos[fl].astype(np.float32), pos2=p0[fl].astype(np.float32), size=0.03,
                            color=col * 0.8, alpha=np.full(int(fl.sum()), 0.55, np.float32),
                            alpha2=np.zeros(int(fl.sum()), np.float32), kind="ribbon"))
        gl = settled & (self.sym_seed < 0.06)
        if gl.any():
            out.append(dict(pos=pos[gl].astype(np.float32), size=0.07, color=col * 0.5 + 0.6,
                            alpha=np.full(int(gl.sum()), 0.8 * breath, np.float32), emit=1.5, kind="spark",
                            twinkle=1.0, seed=self.sym_seed[gl]))
        # once whole, a soft aura round it that warms toward pink as forgiveness settles
        whole = _ss(4.8, 6.2, t)
        if whole > 0.0:
            aura_c = lin(APOLOGY) * (1 - warm) + lin(PINK) * warm
            out.append(dict(pos=SYMBOL_AT[None, :].astype(np.float32), size=SYMBOL_H * 2.2, color=aura_c * 0.5,
                            alpha=np.array([0.10 + 0.06 * warm], np.float32) * whole * breath, kind="soft",
                            reflect=False))
        return out


def _pastel(hexs, k=0.35):
    """A campaign colour lifted a little toward white so it glows as light on the night water."""
    return lin(hexs) * (1.0 - k) + k


def _smooth_arr(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


RAIN_LIGHT = RainIntoLight()

HEARTS = [
    # a few soft hearts out of focus near the lens, pink and gold, as forgiveness settles
    ("bokeh", BR.Hearts("bokeh", n=12, center=(0.0, 2.6, 8.0), box=(9.0, 4.0, 3.0), size=(0.22, 0.40),
                        colors=[PINK, APOLOGY, "#F2B25E"], drift=(0.05, 0.22, 0.0), t0=8.0, t1=TOTAL + 2.0,
                        fade=2.0, bright=0.8)),
    # small sparkling hearts rising off the symbol
    ("drift", BR.HeartDrift(tuple(SYMBOL_AT), 8.6, TOTAL, color=PINK, rate=7.0, life=3.2, rise=0.8, spread=0.9,
                            size=(0.07, 0.13), style="sparkle")),
]


def _setup(scene):
    scene.add("rain into light", RAIN_LIGHT)
    for name, s in HEARTS:
        scene.add("hearts " + name, s, reflect=(name != "bokeh"))


P3D = dict(
    camera=CAMERA,
    world=dict(
        looks=dict(
            rain=dict(base="night", sky_top="#04061a", sky_mid="#0d1438", sky_hor="#26305e", stars=0.0, milky=0.0,
                      clouds=0.85, sun_int=0.05, haze=0.7, haze_color="#1e2852", mist=0.5, mist_color="#232c58",
                      water="#02040c", mirror=0.9, ripple=1.0, dust=0.20, bokeh=0.3, hill_color="#03040b"),
            forgiven=dict(base="night", sky_top="#141c4a", sky_mid="#6b4a86", sky_hor="#f2a7b8", sun_color="#ffd6c4",
                          sun_int=0.55, sun_el=-2.0, stars=0.12, milky=0.0, clouds=0.35, haze=0.65,
                          haze_color="#d98aa0", mist=0.5, mist_color="#b07890", hill_color="#0e0a1a",
                          water="#070612", mirror=1.0, ripple=0.45, rays=0.12, dust=0.35, bokeh=0.4,
                          dust_color="#ffd6e0", dust_color2="#ffe2a8"),
        ),
        look=[(0.0, "rain"), (9.5, "forgiven", 6.0)],
        arch=None,
        react=dict(beat=0.15, level=0.12),
    ),
    setup=_setup,
    keep=("arch", "waves"),
)


def params(song, t):
    f = min(int(round(t * FPS)), NFRAMES - 1)
    env, envs, hi, pulse = song.env[f], song.env_slow[f], song.hi[f], song.pulse[f]
    if t > MUSIC_END - 0.5:
        k = min((t - (MUSIC_END - 0.5)) / 1.0, 1.0)
        breath = 0.42 + 0.08 * np.sin(t * 0.55)
        env = env * (1 - k) + breath * k
        envs = envs * (1 - k) + breath * k
    waves = [(t - w[0], w[1], w[2], w[3]) for w in WAVES if 0.0 <= t - w[0] < 6.0]
    return dict(
        t=t, env=float(env), env_slow=float(envs), hi=float(hi), pulse=float(pulse),
        sky_top=SKY_TOP(t), sky_mid=SKY_MID(t), sky_hor=SKY_HOR(t), glow=GLOW(t),
        sun_int=SUN_INT(t), sun_y=SUN_Y(t), sun_size=SUN_SIZE(t),
        stars=STARS(t), milky=MILKY(t), clouds=CLOUDS(t), aurora=AURORA(t), rain=RAIN(t),
        motes=MOTES(t), lanterns=LANTERNS(t), petals=PETALS(t),
        trail=TRAIL(t), exposure=EXPOSURE(t), fade=FADE(t), rays=RAYS(t), part=PART(t), zoom=ZOOM(t),
        lantern=(0.5, HORIZON), prog=min(t / TOTAL, 1.0), rings=[], waves=waves,
        star=star_state(t), link=link_state(t),
    )


def star_state(t):      # replaced by engine/arch.py when song.py loads this file
    return [(0.0, -1.0)] * 9


def link_state(t):      # replaced by engine/arch.py when song.py loads this file
    return [0.0] * 8


if __name__ == "__main__":
    print("frames", NFRAMES, "drops", len(RAIN_LIGHT.tb))
    for tt in (0.0, 2.0, 4.0, 6.0, 9.0, 12.0, 14.5):
        b = RAIN_LIGHT.sample(tt)
        print(tt, [len(x["pos"]) for x in b])
