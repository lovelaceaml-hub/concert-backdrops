"""Song 05, God Bless You! (songbook 247): 15 second style test, "The Tree of Blessing at nightfall".

Owner request (Anthony, 2026-12-01): songs 1 to 9 lean fully into the Words of Mother's Love and Peace campaign,
calmer than Song 11 and closer to the original promo backdrops, each song its own style, coloured like the
campaign. This is Song 5's 15 second test of that direction.

The look: open, dark blue-hour space over the mirror water and one concentrated light, the Tree of Blessing
made of light. Its blossoms open one by one as hearts in the nine practice colours (exact campaign paint values,
engine/p3d/words.py), hang a moment on the crown, then drift outward over the water as blessings and scatter
into sparks. Everything is mirrored in the lake. The words "God bless you!" form when they are sung.

Built on the original promo "The Tree of Blessing" (engine/songs/s05_god_bless_you.py) and the engine's own
layers: TREE and BLOSSOM (engine/nature.py), heart SYMBOLS (engine/symbols.py, engine/water.py), FRAGMENTS.
Audio: a 15 second window of the sung guide recording (RECORDING, in the Drive folder; the ver.3 file is
instrumental, so it has no sung-word timing), cut in the cloud
(.github/workflows/style-test-s05.yml). Times below are seconds into the clip; WINDOW is where the clip sits in
the recording. Word times come from the music sync of that recording (Drive, Status/Sync); suggestions until
someone listens and confirms.
"""
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SONG_ID = os.path.splitext(os.path.basename(__file__))[0]
FEATURES = os.environ.get("FEATURES", os.path.join(ROOT, "work", SONG_ID, "features.npz"))

# where the 15 seconds sit in RECORDING, in seconds
WINDOW = (72.6, 87.6)   # the sister verse, from its first line to the end of its blessing (no lyrics here)
RECORDING = "05 God Bless You! (sung guide, for lyric timing).mp3"

FPS = 30               # the cloud job sets OUT_FPS=60 (engine/output.py)
W, H = 1920, 1080
ASPECT = W / H
TOTAL = 15.0
MUSIC_END = 14.9
SONG_END = 15.0
NFRAMES = int(round(TOTAL * FPS))
HORIZON = 0.28
RIDGE_X0, RIDGE_W = 0.035, 0.93
SKYLINE_LANTERN = 0.0  # calm: no light travelling along the skyline
BOTTOM_CALM = 0.5
NATURE_MIRROR = 1.0   # the tree of light mirrored in the lake (engine/nature.py)
TEXT_SHADOW = 0.0      # dark sky: nothing dark behind the words

# sung "God bless you" (clip seconds): see WINDOW
GB1 = 3.88   # the first sung blessing (76.48 in the recording)
GB2 = 7.48   # the second (80.08)


def lin(hexs):
    h = hexs.lstrip("#")
    c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255.0
    return c ** 2.2


def _db(x):
    return 20.0 * np.log10(np.maximum(x, 1e-7))


def _ar(x, attack, release):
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
        self.hi = _ar(np.interp(ft, t, np.clip((hi - lo_) / (hi_ - lo_ + 1e-6), 0, 1), right=0.0), 0.04, 0.35)
        on = np.clip(d["onset"] / np.percentile(d["onset"], 99), 0.0, 1.4)
        idx = np.minimum((t * FPS).astype(int), NFRAMES - 1)
        pooled = np.zeros(NFRAMES)
        np.maximum.at(pooled, idx, on)
        self.pulse = _ar(pooled, 0.001, 0.28)
        # a low, gentle far shore (not the loudness skyline of the promo: the tree is the only tall shape)
        xs = np.linspace(0.0, 1.0, 2048)

        def lattice(freq, seed):
            r = np.random.default_rng(seed).random(int(freq) + 3)
            u = xs * freq
            i = np.floor(u).astype(int)
            f = u - i
            f = f * f * (3 - 2 * f)
            return r[i] * (1 - f) + r[i + 1] * f

        roll = 0.6 * lattice(5, 31) + 0.3 * lattice(13, 32) + 0.1 * lattice(40, 33)
        side = np.clip(np.abs(xs - 0.5) / 0.5, 0.0, 1.0) ** 1.5    # lower in the middle, under the tree
        self.ridge = (0.010 + 0.040 * roll * (0.35 + 0.65 * side)).astype("f4")
        # water rings on the clearer notes, kept soft and few
        ons = d["onsets"]
        strength = np.interp(ons, t, on)
        keep, last = [], -9.0
        for k, (ot, s) in enumerate(zip(ons, strength)):
            if s > 0.45 and ot - last > 0.9 and ot < MUSIC_END:
                r = np.random.default_rng(1000 + k).random(2)
                keep.append((float(ot), 0.10 + 0.80 * r[0], HORIZON * (0.15 + 0.6 * r[1] ** 1.3), float(min(s, 1.0)) * 0.6))
                last = ot
        self.rings = keep
        self.ring_t = np.array([k[0] for k in keep]) if keep else np.zeros(0)

    def lantern(self, t):
        x = RIDGE_X0 + RIDGE_W * min(max(t / MUSIC_END, 0.0), 1.0)
        y = HORIZON + float(np.interp(x, np.linspace(0, 1, 2048), self.ridge))
        return x, y

    def rings_at(self, t, n=10, life=4.5):
        i1 = int(np.searchsorted(self.ring_t, t, side="right"))
        out = []
        for k in range(i1 - 1, -1, -1):
            age = t - self.rings[k][0]
            if age > life or len(out) >= n:
                break
            out.append((self.rings[k][1], self.rings[k][2], age, self.rings[k][3]))
        return out


class Track:
    def __init__(self, keys):
        self.t = np.array([k[0] for k in keys], dtype=np.float64)
        self.v = np.array([np.atleast_1d(np.asarray(k[1], dtype=np.float64)) for k in keys])

    def __call__(self, t):
        if t <= self.t[0]:
            v = self.v[0]
        elif t >= self.t[-1]:
            v = self.v[-1]
        else:
            i = int(np.searchsorted(self.t, t, side="right")) - 1
            u = (t - self.t[i]) / (self.t[i + 1] - self.t[i])
            u = u * u * (3 - 2 * u)
            v = self.v[i] * (1 - u) + self.v[i + 1] * u
        return float(v[0]) if v.shape[0] == 1 else v


# ----------------------------------------------------------------- the campaign's colours (exact paint values)
# engine/p3d/words.py: the nine practices in order
PRACTICE = [
    ("Greeting", "#EA5A5E"), ("Gratitude", "#F2B25E"), ("Apology", "#F6CE46"),
    ("Inclusiveness", "#5ABA5A"), ("Concession", "#62B2FA"), ("Respect", "#667AF6"),
    ("Encouragement", "#9E6AF6"), ("Consideration", "#EE62A6"), ("Compliment", "#364E96"),
]
EMBLEM_CORAL, EMBLEM_ORANGE = "#F0566A", "#F39A3A"   # the emblem's two hearts (engine/symbols.py)

NINTH = 1e9            # no arch in this test
TITLE_HIT = 1e9        # no end card in a 15 second test

# Blue hour: an open, dark sky; the light is concentrated in the tree, the hearts and their mirror images.
# The horizon carries a faint rose of the emblem's coral; the glow is warm gold.
PAL = {
    "dusk":  ("#070a24", "#151a4a", "#544679", "#ffd2a8"),
    "bless": ("#080b28", "#181d52", "#6a5084", "#ffdcb4"),   # warmer while the blessing is sung
}
_pal_keys = [(0.0, "dusk"), (GB1 - 0.5, "dusk"), (GB1 + 2.0, "bless"), (TOTAL, "bless")]
SKY_TOP = Track([(t, lin(PAL[p][0])) for t, p in _pal_keys])
SKY_MID = Track([(t, lin(PAL[p][1])) for t, p in _pal_keys])
SKY_HOR = Track([(t, lin(PAL[p][2])) for t, p in _pal_keys])
GLOW = Track([(t, lin(PAL[p][3])) for t, p in _pal_keys])

SUN_INT = Track([(0, 0.16), (GB1, 0.20), (TOTAL, 0.22)])   # the last afterglow behind the far shore
SUN_Y = Track([(0, 0.27), (TOTAL, 0.265)])
SUN_SIZE = Track([(0, 0.16), (TOTAL, 0.16)])
STARS = Track([(0, 0.55), (TOTAL, 0.65)])
MILKY = Track([(0, 0.10), (TOTAL, 0.12)])
CLOUDS = Track([(0, 0.12), (TOTAL, 0.10)])
AURORA = Track([(0, 0.0), (TOTAL, 0.0)])
RAIN = Track([(0, 0.0), (TOTAL, 0.0)])
MOTES = Track([(0, 0.10), (GB1, 0.18), (TOTAL, 0.22)])
LANTERNS = Track([(0, 0.0), (TOTAL, 0.0)])
PETALS = Track([(0, 0.0), (TOTAL, 0.0)])     # the tree's own blossom petals fall instead
TRAIL = Track([(0, 0.0), (TOTAL, 0.0)])
ZOOM = Track([(0, 1.0), (TOTAL, 0.985)])     # a very slow push toward the tree
EXPOSURE = Track([(0, 1.0), (TOTAL, 1.0)])
FADE = Track([(0, 0.0), (0.8, 1.0), (TOTAL - 0.6, 1.0), (TOTAL, 0.0)])
RAYS = Track([(0, 0.05), (TOTAL, 0.08)])
PART = Track([(0, 0.0), (TOTAL, 0.0)])
PETAL_COLORS = ("#F0566A", "#fff0e2")
MOTE_COLORS = ("#ffe2a8", "#fff4d6")
MOTE_Y = (0.30, 1.0)

# ----------------------------------------------------------------- the Tree of Blessing
TREE = Track([(0, 0.0), (0.6, 0.85), (GB1, 0.95), (TOTAL, 1.0)])
TREE_GROW = Track([(0, 0.72), (3.2, 1.0), (TOTAL, 1.0)])   # the last twigs finish growing as the clip opens
TREE_X, TREE_Y, TREE_HEIGHT = 0.50, HORIZON + 0.012, 0.50
TREE_COLOR = "#ffe2b4"
TREE_BRIGHT = 0.95
TREE_SEED = 34          # the broadest, most tree-like crown of the seeds tried (21, 5, 8, 13, 34, 55)
# small blossoms on the twigs in the nine practice colours; their petals fall and drift on the wind
BLOSSOM = Track([(0, 0.0), (1.0, 0.0), (8.0, 0.55), (TOTAL, 0.70)])
BLOSSOM_COLOR = [c for _, c in PRACTICE]
BLOSSOM_COUNT = 120
BLOSSOM_PETALS = 160
WIND = Track([(0, 0.20), (GB1, 0.28), (TOTAL, 0.30)])
CREATURES_DEPTH = 0.80

# ----------------------------------------------------------------- the nine heart blossoms
# Where each heart opens on the crown (centre of the crown about 0.50, 0.60), and the way it drifts outward.
CROWN = (0.50, 0.55)
# one by one, every second beat of the music sync (beats at 90.9 bpm)
_open = [1.28, 2.58, 3.88, 5.18, 6.48, 7.80, 9.12, 10.42, 11.70]
_spots = [(0.42, 0.60), (0.57, 0.63), (0.38, 0.51), (0.61, 0.52), (0.49, 0.66),
          (0.44, 0.47), (0.64, 0.59), (0.53, 0.50), (0.39, 0.63)]


def _drift(i, x0, y0, t0):
    """The heart rests after it opens, then drifts outward from the crown, rising gently, swaying."""
    dx, dy = x0 - CROWN[0], y0 - CROWN[1]
    n = math.hypot(dx * ASPECT, dy) or 1.0
    ux, uy = dx * ASPECT / n / ASPECT, dy / n
    start = t0 + 1.9
    ph = 1.7 * i

    def pos(t):
        a = max(t - start, 0.0)
        e = a * a / (a + 1.4)            # eases in, then a steady glide
        sway = 0.006 * math.sin(1.3 * t + ph) * min(a, 1.0)
        return (x0 + ux * 0.055 * e + sway, y0 + uy * 0.030 * e + 0.012 * e)

    return (lambda t: pos(t)[0]), (lambda t: pos(t)[1])


SYMBOLS = []
for _i, ((_name, _col), _t0, (_x, _y)) in enumerate(zip(PRACTICE, _open, _spots)):
    _fx, _fy = _drift(_i, _x, _y, _t0)
    SYMBOLS.append(dict(kind="heart", t0=_t0, t1=_t0 + 1.0, out=_t0 + 5.2, x=_fx, y=_fy, size=0.068,
                        color=_col, leave="sparks", leave_dur=2.8, glow=1.15, halo=1.2, mirror=0.9,
                        depth=0.80, label=_name))

# ----------------------------------------------------------------- words, arch, titles
STAR_POS = []
for i in range(9):
    x = 0.12 + 0.095 * i
    y = 0.895 - 0.085 * ((x - 0.5) / 0.38) ** 2
    STAR_POS.append((x, y))

NOT_YET = 1e9
PHRASES = [dict(label=n, lines=[n], size=120, form=NOT_YET, hold=NOT_YET, star=NOT_YET) for n, _ in PRACTICE]
FORM_DUR = 3.0
TITLE = dict(label="Healing Concert", lines=["The Words of Mother’s Love"], size=150, form=1e9, hold=1e9, star=1e9)
# the sung blessing, high above the crown; it stays from the first "God bless you" through the second
FRAGMENTS = [
    dict(text="God bless you!", t0=GB1 - 0.4, t1=GB1 + 1.0, out=12.3, dy=0.285, size=132,
         glow="#ffcf9a"),
]
TAGLINE = dict(text="", t0=1e9, t1=1e9)

# the small song title rests in the top left corner from the start
CREDIT = dict(song="God Bless You!", concert="The Words of Mother’s Love Healing Concert",
              t_in=0.2, t_full=1.4, t_move=0.0, t_rest=0.01, scale=0.34, alpha_rest=0.58,
              margin_x=0.030, margin_top=0.048)


def credit_state(t, bbox):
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


# no light waves: a calm test (the wave read as a box of light round the tree in the first stills)
WAVES = []


def params(song, t):
    f = min(int(round(t * FPS)), NFRAMES - 1)
    env, envs, hi, pulse = song.env[f], song.env_slow[f], song.hi[f], song.pulse[f]
    lx, ly = song.lantern(t)
    z = ZOOM(t)
    lsx, lsy = (lx - 0.5) / z + 0.5, (ly - HORIZON) / z + HORIZON
    waves = [(t - w[0], w[1], w[2], w[3]) for w in WAVES if 0.0 <= t - w[0] < 6.0]
    return dict(
        t=t, env=float(env), env_slow=float(envs), hi=float(hi), pulse=float(pulse),
        sky_top=SKY_TOP(t), sky_mid=SKY_MID(t), sky_hor=SKY_HOR(t), glow=GLOW(t),
        sun_int=SUN_INT(t) * (0.9 + 0.2 * envs), sun_y=SUN_Y(t), sun_size=SUN_SIZE(t),
        stars=STARS(t), milky=MILKY(t), clouds=CLOUDS(t), aurora=AURORA(t), rain=RAIN(t),
        motes=MOTES(t) * (0.8 + 0.4 * envs), lanterns=LANTERNS(t), petals=PETALS(t),
        trail=TRAIL(t), exposure=EXPOSURE(t), fade=FADE(t), rays=RAYS(t), part=PART(t), zoom=ZOOM(t),
        lantern=(lsx, lsy), prog=lx, rings=song.rings_at(t), waves=waves,
        star=star_state(t), link=link_state(t),
    )


if __name__ == "__main__":
    print("frames", NFRAMES, "hearts", len(SYMBOLS))
