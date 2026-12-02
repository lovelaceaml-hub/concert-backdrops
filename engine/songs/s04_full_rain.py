"""Song 04, I'm Sorry, Please Forgive Me: the full song in the "Rain on the window" style (2026-12-02).

Anthony (2026-12-02): "Have them all create the full song video. Make sure that it is synced to the music and
make them at the highest quality." The look is the approved 15 second style test (engine/songs/s04_style_rain.py)
developed across the whole song: we stand at a window on a rainy night, and the song's story of an apology and
its forgiving answer plays out in water and light on the glass.

Music: the catalog's chosen recording (s04, SHA-256 a1fa529d...7220, 219.435 s), never committed. The cloud job
reads it from Drive. Every time below is in seconds of that recording; the timeline is built on the Music sync
result (beats, downbeats and sections, engine/songs/s04_full_rain_sync.json) and on sung-word times measured on
the recording (only cue words are named here; the words themselves stay in Drive).

     0.0 to  12    the title card over the rainy window at night, cold blurred lights behind; to the corner by 12
    12   to  27.3  the rain thickens; drops run down the glass
    27.3           "I'm sorry": the Apology words form in the Apology colour; beads slide together along the glass
                   into the Apology symbol and turn to gold light (whole by about 31.5)
    39.5 to  44.4  "held her hands": two drops slide toward each other and join; the one drop runs down into the
                   symbol on "humbled" and the symbol brightens
    48.5 to  52    "opened her heart": a warm lamp lights far behind the glass
    52   to  57    the Apology symbol moves aside
    57   to  69    "embrace": the Inclusiveness words in green; beads gather into the Inclusiveness symbol beside the
                   Apology symbol (the two sisters, side by side)
    65   to  80    "she held my hands ... humbled herself": two drops join again; the rain stops; the glass clears
                   from between the symbols outward; the cold lights warm into heart shaped lights in the nine
                   campaign colours
    76.8 to 101.6  chorus 1: warm pink and gold light, hearts rising from the symbols, the lights breathe on the
                   downbeats; fullest at 85
   101.6 to 128.9  interlude: the music breathes; a soft warm shower, golden drops on the clear glass
   128.9 to 153.7  verse 3 ("we all practice ... with compassion"): pairs of drops join all over the glass, on the
                   downbeats, and each leaves a small heart of light in one of the nine colours
   153.7 to 180.3  chorus 2: dawn light behind the glass, brightest; hearts rising in the nine colours
   180.3 to 214.2  final chorus ("beautiful unity"): the drops and the small hearts slide together into one large
                   heart round both symbols; on "one in your love" (198.5) it lights in the nine colours, again 207
   214.2 to 219.4  the last chord: the light settles
   219.4 to 234.5  calm hold, never black: the heart and the two symbols on clear glass in warm light, slow hearts
"""
import json
import math
import os

import numpy as np

from track import Track
from p3d import brand as BR
from p3d.brand_hearts import heart_points
from p3d.camera import Rig, hold

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))   # repository root (this file is engine/songs/)
SONG_ID = os.environ.get("SONG", os.path.splitext(os.path.basename(__file__))[0])
FEATURES = os.environ.get("FEATURES", os.path.join(ROOT, "work", SONG_ID, "features.npz"))
SYNC_FILE = os.path.join(HERE, "s04_full_rain_sync.json")

FPS = 30               # OUT_FPS=60 raises this (engine/output.py)
W, H = 1920, 1080      # the design canvas; OUT_RES=4k draws 3840x2160 frames of it
ASPECT = W / H
MUSIC_END = 219.435    # decoded length of the recording
HOLD = 15.0
TOTAL = 234.5          # the song, then a calm hold of 15.07 s (14,070 frames at 60 fps)
SONG_END = MUSIC_END
NFRAMES = int(round(TOTAL * FPS))
HORIZON = 0.40
RIDGE_X0, RIDGE_W = 0.035, 0.93

APOLOGY = "#F6CE46"    # campaign colours (engine/p3d/brand.py)
INCLUSIVE = "#5ABA5A"
PINK = "#EE62A6"
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
lin = BR.lin

# --------------------------------------------------------------------------------------- the music's times
# Sections and downbeats come from the Music sync job (cloud, beat_this); cue times from sung-word timing.
try:
    with open(SYNC_FILE, encoding="utf-8") as fh:
        SYNC = json.load(fh)
except OSError:
    SYNC = dict(beats=[], downbeats=[], sections=[])
DOWNBEATS = np.array(SYNC.get("downbeats") or [], np.float64)
BEATS = np.array(SYNC.get("beats") or [], np.float64)

T = dict(
    card_move=9.0, card_rest=12.0,
    sorry=27.3,            # "I'm sorry"
    forgive=30.0,          # "please forgive me"
    hands=42.1,            # "held her hands"
    humbled=44.2,          # "truly humbled"
    heart_open=48.4,       # "opened her heart"
    thanks=53.2,           # "I thank you"
    embrace=59.0,          # "embrace"
    hands2=66.7,           # "she held my hands"
    humbled2=68.8,         # "humbled herself"
    chorus1=75.38, loud1=84.6,
    interlude=101.54,
    verse3=127.68, compassion=146.36,
    chorus2=153.7,
    final=179.98, unity=189.1, one=199.98, one2=206.14,
    last_chord=213.86,
)


def _snap(t, grid, within=0.35):
    """The nearest downbeat to t when one is close, else t."""
    if len(grid) == 0:
        return t
    k = int(np.argmin(np.abs(grid - t)))
    return float(grid[k]) if abs(grid[k] - t) <= within else t


# Section starts land on the nearest downbeat of the sync (where one is close).
for _k in ("chorus1", "interlude", "verse3", "chorus2", "final", "last_chord"):
    T[_k] = _snap(T[_k], DOWNBEATS, 0.6)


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


def _ssa(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def downbeat_pulse(t, decay=0.55):
    """1 on a downbeat, dying away over about a second: the lights breathe with the bars."""
    if len(DOWNBEATS) == 0:
        return 0.0
    k = np.searchsorted(DOWNBEATS, t, side="right") - 1
    if k < 0:
        return 0.0
    return float(math.exp(-(t - DOWNBEATS[k]) / decay))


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
        self.ridge = np.full(2048, 0.006, dtype="f4")   # no skyline in this song
        self.rings = []
        self.ring_t = np.array([])

    def lantern(self, t):
        return 0.5, HORIZON

    def rings_at(self, t, n=16, life=4.5):
        return []


# ----------------------------------------------------------------- the flat (2D) timeline, all quiet
_Z = Track([(0, 0.0), (TOTAL, 0.0)])
SKY_TOP = Track([(0, lin("#04061a")), (TOTAL, lin("#04061a"))])
SKY_MID = Track([(0, lin("#0d1438")), (TOTAL, lin("#0d1438"))])
SKY_HOR = Track([(0, lin("#26305e")), (TOTAL, lin("#26305e"))])
GLOW = Track([(0, lin("#ffe2c6")), (TOTAL, lin("#ffe2c6"))])
SUN_INT = SUN_Y = SUN_SIZE = STARS = MILKY = CLOUDS = AURORA = RAIN = MOTES = LANTERNS = PETALS = _Z
RAYS = PART = TRAIL = _Z
ZOOM = Track([(0, 1.0), (TOTAL, 1.0)])
EXPOSURE = Track([(0, 1.0), (TOTAL, 1.0)])
FADE = Track([(0, 0.0), (0.6, 1.0), (TOTAL, 1.0)])      # never fades to black at the end
TEXT_SHADOW = 1.0
BOTTOM_CALM = 0.0


def MOTE_COLORS(t):
    return ("#ffe4bf", "#ffb98c")


PETAL_COLORS = ("#ff9fb2", "#ffe0d2")

STAR_POS = []
for i in range(9):
    x = 0.12 + 0.095 * i
    y = 0.895 - 0.085 * ((x - 0.5) / 0.38) ** 2
    STAR_POS.append((x, y))

# This song speaks the Apology and the Inclusiveness. No arch: the words rise away upward when they leave.
OFF = dict(form=1e9, hold=1e9, star=1e9)
PHRASES = [
    dict(label="Greeting", lines=["“How are you?”"], size=176, **OFF),
    dict(label="Gratitude", lines=["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"], size=118, **OFF),
    dict(label="Apology", lines=["“I’m sorry.", "It must have been hard on you.”"], size=124,
         form=T["sorry"] - 0.9, hold=39.2, star=-100.0, arrive=41.0, color=APOLOGY, glow="#fff0c2"),
    dict(label="Inclusiveness", lines=["“It’s okay. I understand.”"], size=150,
         form=T["embrace"] - 2.0, hold=T["humbled2"] - 0.4, star=-100.0, arrive=T["humbled2"] + 1.6,
         color=INCLUSIVE, glow="#dcf5d2"),
    dict(label="Concession", lines=["“Please, after you.”"], size=164, **OFF),
    dict(label="Respect", lines=["“I’d love to hear more", "about your thoughts.”"], size=128, **OFF),
    dict(label="Encouragement", lines=["“I’ll pray (or root) for you.", "Everything will go well.”"], size=118, **OFF),
    dict(label="Consideration", lines=["“Can I give you a hand", "with anything?”"], size=128, **OFF),
    dict(label="Compliment", lines=["“You’re amazing.", "You’re doing great!”"], size=140, **OFF),
]
FORM_DUR = 2.4
NINTH = 1e9
TITLE_HIT = 1e9
TITLE = dict(label="Healing Concert", lines=["The Words of Mother’s Love"], size=150, **OFF)
FRAGMENTS = []
TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)

# The title card opens the song over the rain, then rests small in the top left corner to the last frame
CREDIT = dict(song="I’m Sorry, Please Forgive Me", concert="The Words of Mother’s Love Healing Concert",
              t_in=0.3, t_full=1.8, t_move=T["card_move"], t_rest=T["card_rest"], scale=0.34, alpha_rest=0.62,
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


WAVES = []


# ------------------------------------------------------------------------------------ the window (3D)
PITCH = math.radians(25.0)
CAM = np.array([0.0, 1.6, 3.0])
FWD = np.array([0.0, math.sin(PITCH), -math.cos(PITCH)])
RIGHT = np.array([1.0, 0.0, 0.0])
UP = np.array([0.0, math.cos(PITCH), math.sin(PITCH)])
PANE_D = 1.2
FOV = 40.0
VIEW_H = 2.0 * PANE_D * math.tan(math.radians(FOV / 2.0))
VIEW_W = VIEW_H * ASPECT
PANE_C = CAM + FWD * PANE_D


def pane(x, y, lift=0.0):
    """Points on the glass from picture coordinates x, y (0..1 from the left and the bottom)."""
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    p = PANE_C[None, :] + RIGHT[None, :] * ((x - 0.5) * VIEW_W)[:, None] + UP[None, :] * ((y - 0.5) * VIEW_H)[:, None]
    return p - FWD[None, :] * lift


def behind(x, y, d):
    """A point d metres from the lens that the picture shows at x, y (0..1)."""
    x, y, d = np.asarray(x, np.float64), np.asarray(y, np.float64), np.asarray(d, np.float64)
    k = d / PANE_D
    return CAM[None, :] + (FWD[None, :] * PANE_D + RIGHT[None, :] * ((x - 0.5) * VIEW_W)[:, None]
                           + UP[None, :] * ((y - 0.5) * VIEW_H)[:, None]) * k[:, None]


SYM_FRAC = 0.23
HEART_C, HEART_FRAC = (0.5, 0.415), 0.64          # the final heart: centre and height in the picture

CAMERA = Rig([
    hold(tuple(CAM), tuple(PANE_C), 0.0, TOTAL, drift=(0.0, 0.0, -0.0004), fov=FOV, aperture=0.11, focus=PANE_D),
], blend=1.5, handheld=0.03)


def sym_place(name, t):
    """(x, y, scale) of a symbol on the glass at t: the Apology alone in the middle, then aside when the
    Inclusiveness joins it, then both drawn a little closer inside the final heart."""
    side = _ss(T["thanks"], T["thanks"] + 4.5, t)
    inner = _ss(T["final"] + 3.0, T["final"] + 10.0, t)
    if name == "Apology":
        x = 0.5 + (0.375 - 0.5) * side + (0.425 - 0.375) * inner
    else:
        x = 0.625 + (0.575 - 0.625) * inner
    y = 0.30 + (0.345 - 0.30) * inner
    return x, y, 1.0 - 0.22 * inner


def rain_level(t):
    """How hard it rains on the glass: building to the apology, easing as it is forgiven, a warm shower in the
    interlude."""
    cold = 0.45 + 0.35 * _ss(4.0, 24.0, t) + 0.2 * _ss(T["sorry"] - 3.0, T["sorry"], t)
    cold *= 1.0 - 0.45 * _ss(T["thanks"], T["embrace"], t)
    cold *= 1.0 - _ss(T["hands2"], T["humbled2"] + 4.0, t)
    return cold


CLEAR0, CLEAR1 = T["hands2"] + 0.5, T["chorus1"] + 2.0
CLEAR_C = (0.5, 0.36)


def clear_amount(x, y, t):
    """0 fogged and beaded, 1 clear: the glass clears outward from between the symbols."""
    u = (t - CLEAR0) / (CLEAR1 - CLEAR0)
    r = np.hypot((x - CLEAR_C[0]) * ASPECT, y - CLEAR_C[1])
    return _ssa((u * 2.6 - r) / 0.4)


def warmth(t):
    """0 the cold night, 1 forgiven and warm."""
    return _ss(CLEAR0, CLEAR1, t)


_LEVEL = None


def level(t):
    global _LEVEL
    if _LEVEL is None:
        _LEVEL = Track([(0, 0.0), (CLEAR0, 0.0), (T["chorus1"], 0.75), (T["loud1"], 1.0), (T["interlude"], 0.8),
                        (T["interlude"] + 8, 0.55), (T["verse3"] - 4, 0.6), (T["verse3"], 0.7),
                        (T["chorus2"], 0.95), (T["chorus2"] + 9, 1.1), (T["final"], 0.95), (T["one"], 1.15),
                        (T["last_chord"], 1.1), (MUSIC_END + 2.0, 0.8), (TOTAL, 0.8)])
    return float(_LEVEL(t))


def _drop(pos, r, col, alpha, glint, seed):
    """A water bead: a faint lens of the light behind and a small bright glint at its upper left."""
    out = [dict(pos=pos, size=(r * 2.0).astype(np.float32), color=col, alpha=(alpha * 0.45).astype(np.float32),
                kind="disc", seed=seed, twinkle=0.0, reflect=False)]
    g = pos + RIGHT[None, :] * (-0.35 * r)[:, None] + UP[None, :] * (0.35 * r)[:, None]
    gc = col * 0.6 + 0.5 if np.ndim(col) == 1 else col * 0.6 + 0.5
    out.append(dict(pos=g.astype(np.float32), size=(r * 0.45).astype(np.float32), color=gc,
                    alpha=(alpha * glint).astype(np.float32), kind="soft", seed=seed, twinkle=0.3, reflect=False))
    return out


def _strike_times(rng, n, t0, t1, fn, pre=0.0):
    """n strike times between t0 and t1 drawn by the rain's strength fn (a fraction pre already on the glass)."""
    grid = np.linspace(t0, t1, 600)
    w = np.array([max(fn(x), 0.0) for x in grid]) + 1e-4
    c = np.cumsum(w)
    c /= c[-1]
    u = rng.random(n)
    out = np.interp(u, c, grid)
    return np.where(rng.random(n) < pre, t0 - 1.0, out)


class Window:
    """The glass: the cold rain of the first half (beads, fog, running drops), the two symbols of beads turning
    to light, the joining drops, the warm shower, the small hearts of verse 3 and the final heart."""

    def __init__(self, seed=404):
        rng = np.random.default_rng(seed)
        # ---- cold rain: beads that cling to the glass
        nb = 1700
        self.bx, self.by = rng.random(nb), rng.random(nb)
        self.bt = _strike_times(rng, nb, 0.0, T["humbled2"] + 3.0, rain_level, pre=0.45)
        self.bs = 0.0012 + 0.0060 * rng.random(nb) ** 2.6
        self.bseed = rng.random(nb).astype(np.float32)
        self.bdry = T["verse3"] + 18.0 * rng.random(nb)        # the beads left on the clear glass dry away slowly
        nf = 6000
        self.fx, self.fy = rng.random(nf), rng.random(nf)
        self.fseed = rng.random(nf).astype(np.float32)
        # ---- cold runners
        nr = 120
        self.r = self._runners(rng, nr, _strike_times(rng, nr, -12.0, T["humbled2"], lambda x: rain_level(max(x, 0.0))))
        # ---- the symbols
        self.sym = {name: self._symbol_beads(rng, name, go) for name, go in
                    (("Apology", T["sorry"] + 0.2), ("Inclusiveness", T["embrace"] - 1.0))}
        # ---- the two joinings of drops ("held her hands", "she held my hands")
        self.joins = [
            dict(a=(0.30, 0.86), b=(0.70, 0.86), meet=(0.5, 0.66), t0=T["hands"] - 2.0, t1=T["hands"],
                 down=(0.5, 0.42), t2=T["humbled"], col=APOLOGY),
            dict(a=(0.30, 0.62), b=(0.70, 0.62), meet=(0.5, 0.47), t0=T["hands2"] - 2.0, t1=T["hands2"],
                 down=CLEAR_C, t2=T["humbled2"], col=PINK),
        ]
        # ---- the warm shower of the interlude: these drops stay on the glass and become the final heart
        nh = 540
        hp = heart_points(nh)
        self.h_tx = HEART_C[0] + hp[:, 0] * HEART_FRAC * H / W
        self.h_ty = HEART_C[1] + hp[:, 1] * HEART_FRAC
        self.h_order = np.arange(nh) / nh
        shower = lambda x: 0.4 + 0.6 * math.sin(math.pi * min(max((x - T["interlude"]) / 24.0, 0.0), 1.0))
        self.h_bt = _strike_times(rng, nh, T["interlude"] + 0.5, T["verse3"] - 2.0, shower)
        self.h_sx, self.h_sy = 0.04 + 0.92 * rng.random(nh), 0.06 + 0.88 * rng.random(nh)
        self.h_go = T["final"] + 3.5 + 9.5 * self.h_order + 0.4 * rng.random(nh)
        self.h_dur = 1.6 + 0.8 * rng.random(nh)
        self.h_r = 0.0016 + 0.0016 * rng.random(nh)
        self.h_seed = rng.random(nh).astype(np.float32)
        self.h_col = np.stack([lin(NINE[int(o * 9) % 9]) for o in self.h_order])
        # ---- warm runners in the shower
        nw = 46
        self.w = self._runners(rng, nw, _strike_times(rng, nw, T["interlude"] + 1.0, T["verse3"] - 4.0, shower))
        # ---- verse 3: pairs of drops join on the downbeats and leave a small heart of light
        db = DOWNBEATS[(DOWNBEATS > T["verse3"] + 0.5) & (DOWNBEATS < T["chorus2"] - 0.5)] if len(DOWNBEATS) else \
            np.linspace(T["verse3"] + 1.0, T["chorus2"] - 1.0, 12)
        times = np.sort(np.concatenate([db, db + 0.5 * np.median(np.diff(db)) if len(db) > 1 else db]))
        times = times[(times > T["verse3"] + 0.5) & (times < T["chorus2"] - 0.5)]
        nk = len(times)
        self.k_t = times
        ang = rng.random(nk) * math.tau
        cx = np.clip(0.10 + 0.80 * rng.random(nk), 0.08, 0.92)
        cy = np.clip(0.12 + 0.72 * rng.random(nk), 0.10, 0.80)
        keep = ~((cx < 0.34) & (cy > 0.70))                    # the corner title stays clear
        cy = np.where(keep, cy, cy - 0.3)
        self.k_c = np.stack([cx, cy], axis=1)
        d = 0.05 + 0.05 * rng.random(nk)
        self.k_a = self.k_c + np.stack([np.cos(ang) * d * H / W, np.abs(np.sin(ang)) * d + 0.03], axis=1)
        self.k_b = self.k_c + np.stack([-np.cos(ang) * d * H / W, np.abs(np.cos(ang)) * d + 0.03], axis=1)
        self.k_col = np.stack([lin(NINE[i % 9]) for i in range(nk)])
        # where each small heart goes in the final heart (a place on its outline)
        self.k_dest = np.stack([np.interp((np.arange(nk) + 0.5) / max(nk, 1), self.h_order, self.h_tx),
                                np.interp((np.arange(nk) + 0.5) / max(nk, 1), self.h_order, self.h_ty)], axis=1)
        self.k_go = T["final"] + 2.5 + 9.0 * (np.arange(nk) / max(nk, 1))

    @staticmethod
    def _runners(rng, n, rt):
        return dict(x=0.03 + 0.94 * rng.random(n), y=0.55 + 0.55 * rng.random(n), t=rt, v=0.035 + 0.05 * rng.random(n),
                    ph=rng.random(n) * 6.28, sz=0.0045 + 0.0035 * rng.random(n), wob=rng.random(n) * 6.28,
                    seed=rng.random(n).astype(np.float32))

    @staticmethod
    def _symbol_beads(rng, name, go):
        sp = BR.symbol_points(name, 420)
        m = len(sp["xy"])
        ang = rng.random(m) * 6.28
        dist = 0.10 + 0.22 * rng.random(m)
        return dict(xy=sp["xy"], order=sp["order"], ang=ang, dist=dist,
                    go=go + 3.2 * sp["order"] + 0.3 * rng.random(m), dur=1.0 + 0.5 * rng.random(m),
                    seed=rng.random(m).astype(np.float32), r=0.0013 + 0.0010 * rng.random(m),
                    col=lin(APOLOGY if name == "Apology" else INCLUSIVE) * 1.15)

    # ------------------------------------------------------------------ pieces
    def _rain(self, t, cool):
        out = []
        cf = clear_amount(self.fx, self.fy, t)
        fa = 0.03 * (1.0 - cf) * (0.6 + 0.4 * min(rain_level(t) + 0.2, 1.0))
        k = fa > 0.002
        if k.any():
            out.append(dict(pos=pane(self.fx[k], self.fy[k], 0.001).astype(np.float32), size=0.0014,
                            color=cool * 0.8, alpha=fa[k].astype(np.float32), kind="soft", seed=self.fseed[k],
                            reflect=False))
        age = t - self.bt
        on = age >= 0.0
        cb = clear_amount(self.bx, self.by, t)
        big = self.bs > 0.0042
        stay = np.where(big, 0.55, 0.0) * (1.0 - np.clip((t - self.bdry) / 6.0, 0.0, 1.0))
        a = np.where(on, 1.0 - cb * (1.0 - stay), 0.0) * (0.30 + 0.12 * np.clip(age / 0.15, 0, 1)) \
            * (0.5 + 0.5 * np.clip(self.bs / 0.004, 0, 1))
        k = a > 0.01
        if k.any():
            pos = pane(self.bx[k], self.by[k], 0.002).astype(np.float32)
            out.extend(_drop(pos, self.bs[k], cool, a[k], 1.4, self.bseed[k]))
            fresh = k & (age < 0.25) & (self.bt > 0)
            if fresh.any():
                out.append(dict(pos=pane(self.bx[fresh], self.by[fresh], 0.002).astype(np.float32), size=0.006,
                                color=cool * 0.7 + 0.4, alpha=(1 - age[fresh] / 0.25).astype(np.float32), emit=1.2,
                                kind="spark", twinkle=0.4, seed=self.bseed[fresh], reflect=False))
        out.extend(self._run(self.r, t, cool * 1.2, lambda x, y: 1.0 - clear_amount(x, y, t)))
        return out

    def _run(self, R, t, col, alpha_fn):
        out = []
        u = t - R["t"]
        run = (u > 0.0) & (u < 30.0)
        if not run.any():
            return out
        uu = u[run]
        dy = R["v"][run] * (uu - 0.55 * np.sin(uu * 2.2 + R["ph"][run]) / 2.2 + 0.55 * np.sin(R["ph"][run]) / 2.2)
        y = R["y"][run] - dy
        x = R["x"][run] + 0.006 * np.sin(y * 31.0 + R["wob"][run])
        al = alpha_fn(x, y) * (y > -0.05) * np.clip(uu / 0.3, 0.0, 1.0)
        al = np.asarray(al, np.float64)
        if (al > 0.01).any():
            pos = pane(x, y, 0.003).astype(np.float32)
            out.extend(_drop(pos, R["sz"][run], col, al, 1.2, R["seed"][run]))
            top = np.minimum(R["y"][run], y + 0.16)
            p2 = pane(R["x"][run] + 0.006 * np.sin(top * 31.0 + R["wob"][run]), top, 0.003)
            out.append(dict(pos=pos, pos2=p2.astype(np.float32), size=(R["sz"][run] * 0.9).astype(np.float32),
                            color=col * 0.5, alpha=(al * 0.22).astype(np.float32),
                            alpha2=np.zeros(len(x), np.float32), kind="ribbon", reflect=False))
        return out

    def _symbol(self, name, t, cool):
        S = self.sym[name]
        cx, cy, sc = sym_place(name, t)
        tx = cx + S["xy"][:, 0] * SYM_FRAC * sc * H / W
        ty = cy + S["xy"][:, 1] * SYM_FRAC * sc
        sx = np.clip(tx + np.cos(S["ang"]) * S["dist"] * H / W * 1.6, 0.02, 0.98)
        sy = np.clip(ty + np.abs(np.sin(S["ang"])) * S["dist"] + 0.04, 0.02, 0.98)
        u = np.clip((t - S["go"]) / S["dur"], 0.0, 1.0)
        if not (u > 0.0).any():
            return []
        e = u * u * (3.0 - 2.0 * u)
        wob = np.sin(math.pi * e) * 0.012 * np.sin(S["seed"] * 17.0)
        x = sx * (1 - e) + tx * e + wob
        y = sy * (1 - e) + ty * e
        vis = u > 0.0
        pos = pane(x, y, 0.0025).astype(np.float32)
        lit = _ssa((u - 0.55) / 0.45)
        gold = S["col"]
        col = cool[None, :] * (1 - lit[:, None]) + gold[None, :] * lit[:, None]
        breath = 0.9 + 0.1 * math.sin(t * 1.6)
        # moments that brighten a symbol: the joined drop reaching the Apology on "humbled", the last chord
        boost = 0.0
        if name == "Apology":
            boost += 0.5 * math.exp(-max(t - T["humbled"], 0.0) / 1.2) * (t >= T["humbled"])
        boost += 0.25 * downbeat_pulse(t) * min(level(t), 1.0)
        boost += 0.35 * math.exp(-max(t - T["one"], 0.0) / 2.0) * (t >= T["one"])
        boost += 0.35 * math.exp(-max(t - T["one2"], 0.0) / 2.0) * (t >= T["one2"])
        r = S["r"] * (1.0 + 0.3 * lit) * sc
        a = (0.40 + (0.30 + 0.25 * boost) * lit * breath) * (u > 0.0)
        out = [dict(pos=pos[vis], size=(r[vis] * 2.2).astype(np.float32), color=col[vis].astype(np.float32),
                    alpha=a[vis].astype(np.float32), kind="soft", seed=S["seed"][vis], twinkle=0.15, reflect=False)]
        mv = (u > 0.0) & (u < 1.0)
        if mv.any():
            u0 = np.clip(u - 0.22, 0.0, 1.0)
            e0 = u0 * u0 * (3.0 - 2.0 * u0)
            x0 = sx * (1 - e0) + tx * e0 + np.sin(math.pi * e0) * 0.012 * np.sin(S["seed"] * 17.0)
            y0 = sy * (1 - e0) + ty * e0
            p0 = pane(x0[mv], y0[mv], 0.0025)
            out.append(dict(pos=pos[mv], pos2=p0.astype(np.float32), size=0.0025, color=col[mv] * 0.6,
                            alpha=np.full(int(mv.sum()), 0.16, np.float32), alpha2=np.zeros(int(mv.sum()), np.float32),
                            kind="ribbon", reflect=False))
        gl = (lit > 0.95) & (S["seed"] < 0.07)
        if gl.any():
            out.append(dict(pos=pos[gl], size=0.006, color=gold * 0.4 + 0.6,
                            alpha=np.full(int(gl.sum()), 0.8 * breath * (1 + 0.5 * boost), np.float32), emit=1.5,
                            kind="spark", twinkle=1.0, seed=S["seed"][gl], reflect=False))
        whole = _ss(float(S["go"].max()) - 1.0, float(S["go"].max()) + 1.0, t)
        if whole > 0.0:
            w = warmth(t)
            aura = gold / 1.15 * (1 - w) + lin(PINK) * w
            c = pane(np.array([cx]), np.array([cy]))[0]
            out.append(dict(pos=c[None, :].astype(np.float32), size=SYM_FRAC * sc * VIEW_H * 2.4, color=aura * 0.35,
                            alpha=np.array([(0.10 + 0.05 * w) * (1 + 0.6 * boost)], np.float32) * whole * breath,
                            kind="soft", reflect=False))
        return out

    def _joins(self, t):
        out = []
        for j in self.joins:
            if not (j["t0"] <= t <= j["t2"] + 1.0):
                continue
            col = lin(j["col"]) * 0.7 + 0.3
            u = _ss(j["t0"], j["t1"], t)
            if t < j["t1"]:
                pts = []
                for s in (j["a"], j["b"]):
                    x = s[0] + (j["meet"][0] - s[0]) * u
                    y = s[1] + (j["meet"][1] - s[1]) * u + 0.01 * math.sin(math.pi * u)
                    pts.append((x, y))
                xs, ys = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
                pos = pane(xs, ys, 0.003).astype(np.float32)
                out.extend(_drop(pos, np.full(2, 0.0105), col, np.full(2, 0.9), 1.4, np.array([0.3, 0.7], np.float32)))
                tail = pane(np.array([j["a"][0], j["b"][0]]) * 0.6 + xs * 0.4, np.array([j["a"][1], j["b"][1]]) * 0.6 + ys * 0.4, 0.003)
                out.append(dict(pos=pos, pos2=tail.astype(np.float32), size=np.full(2, 0.009, np.float32),
                                color=col * 0.5, alpha=np.full(2, 0.25, np.float32), alpha2=np.zeros(2, np.float32),
                                kind="ribbon", reflect=False))
            else:
                v = _ss(j["t1"] + 0.3, j["t2"], t)
                x = j["meet"][0] + (j["down"][0] - j["meet"][0]) * v
                y = j["meet"][1] + (j["down"][1] - j["meet"][1]) * v
                fade = 1.0 - _ss(j["t2"], j["t2"] + 0.8, t)
                pos = pane(np.array([x]), np.array([y]), 0.003).astype(np.float32)
                out.extend(_drop(pos, np.array([0.014]), col, np.array([0.95 * fade]), 1.5, np.array([0.5], np.float32)))
                flash = math.exp(-(t - j["t1"]) / 0.6)
                out.append(dict(pos=pos, size=0.05, color=col, alpha=np.array([0.35 * flash + 0.08 * fade], np.float32),
                                kind="soft", reflect=False))
                if v > 0.02:
                    p2 = pane(np.array([j["meet"][0]]), np.array([j["meet"][1]]), 0.003)
                    out.append(dict(pos=pos, pos2=p2.astype(np.float32), size=np.array([0.007], np.float32),
                                    color=col * 0.5, alpha=np.array([0.22 * fade], np.float32),
                                    alpha2=np.zeros(1, np.float32), kind="ribbon", reflect=False))
        return out

    def _heart(self, t):
        """The warm shower's drops: on the glass from the interlude, sliding into the heart in the final chorus."""
        out = []
        age = t - self.h_bt
        on = age >= 0.0
        if not on.any():
            return out
        u = np.clip((t - self.h_go) / self.h_dur, 0.0, 1.0)
        e = u * u * (3.0 - 2.0 * u)
        x = self.h_sx * (1 - e) + self.h_tx * e + np.sin(math.pi * e) * 0.01 * np.sin(self.h_seed * 13.0)
        y = self.h_sy * (1 - e) + self.h_ty * e
        pos = pane(x[on], y[on], 0.0025).astype(np.float32)
        warm = lin("#ffd6a8")
        lit = _ssa((u - 0.6) / 0.4)
        nine = _ss(T["one"] - 0.6, T["one"] + 2.4, t)          # the colour wave runs round the heart
        wave = _ssa((nine * 1.3 - self.h_order) / 0.3)
        col = warm[None, :] * (1 - wave[:, None]) + self.h_col * 1.1 * wave[:, None]
        boost = 0.3 * downbeat_pulse(t) * min(level(t), 1.2) \
            + 0.5 * math.exp(-max(t - T["one"], 0.0) / 2.5) * (t >= T["one"]) \
            + 0.5 * math.exp(-max(t - T["one2"], 0.0) / 2.5) * (t >= T["one2"])
        calm = 1.0 - 0.25 * _ss(T["last_chord"], MUSIC_END + 1.0, t)
        al = (0.32 + 0.45 * lit * (1 + boost)) * calm * np.clip(age / 0.2, 0.0, 1.0)
        r = self.h_r * (1.0 + 0.5 * lit)
        out.extend(_drop(pos, r[on], col[on], al[on], 1.1 + 0.6 * lit[on], self.h_seed[on]))
        k = on & (lit > 0.2)
        if k.any():
            pk = pane(x[k], y[k], 0.0025).astype(np.float32)
            out.append(dict(pos=pk, size=(r[k] * 3.4).astype(np.float32), color=(col[k] * 1.1).astype(np.float32),
                            alpha=(al[k] * 0.6 * lit[k]).astype(np.float32), kind="soft", seed=self.h_seed[k],
                            twinkle=0.2, reflect=False))
        mv = on & (u > 0.0) & (u < 1.0)
        if mv.any():
            u0 = np.clip(u - 0.2, 0.0, 1.0)
            e0 = u0 * u0 * (3.0 - 2.0 * u0)
            x0 = self.h_sx * (1 - e0) + self.h_tx * e0
            y0 = self.h_sy * (1 - e0) + self.h_ty * e0
            out.append(dict(pos=pane(x[mv], y[mv], 0.0025).astype(np.float32),
                            pos2=pane(x0[mv], y0[mv], 0.0025).astype(np.float32), size=0.0024,
                            color=(col[mv] * 0.6).astype(np.float32), alpha=np.full(int(mv.sum()), 0.15, np.float32),
                            alpha2=np.zeros(int(mv.sum()), np.float32), kind="ribbon", reflect=False))
        gl = (lit > 0.95) & (self.h_seed < 0.06)
        if gl.any():
            out.append(dict(pos=pane(x[gl], y[gl], 0.0025).astype(np.float32), size=0.006,
                            color=(col[gl] * 0.4 + 0.6).astype(np.float32),
                            alpha=np.full(int(gl.sum()), 0.7 * calm, np.float32) * (1 + boost), emit=1.4,
                            kind="spark", twinkle=1.0, seed=self.h_seed[gl], reflect=False))
        return out

    def _small_hearts(self, t):
        """Verse 3: pairs of drops join on the downbeats; each leaves a small heart of light that later goes to
        its place in the final heart."""
        if len(self.k_t) == 0 or t < self.k_t[0] - 1.6:
            return []
        out = []
        t1 = self.k_t
        u = np.clip((t - (t1 - 1.4)) / 1.4, 0.0, 1.0)
        e = u * u * (3.0 - 2.0 * u)
        coming = (u > 0.0) & (u < 1.0)
        if coming.any():
            a = self.k_a[coming] * (1 - e[coming, None]) + self.k_c[coming] * e[coming, None]
            b = self.k_b[coming] * (1 - e[coming, None]) + self.k_c[coming] * e[coming, None]
            xy = np.concatenate([a, b])
            pos = pane(xy[:, 0], xy[:, 1], 0.003).astype(np.float32)
            col = np.concatenate([self.k_col[coming], self.k_col[coming]]) * 0.5 + 0.35
            out.extend(_drop(pos, np.full(len(xy), 0.0055), col, np.full(len(xy), 0.7), 1.3,
                             np.linspace(0.1, 0.9, len(xy)).astype(np.float32)))
        born = t >= t1
        if born.any():
            v = np.clip((t - self.k_go) / 2.2, 0.0, 1.0)
            ev = v * v * (3.0 - 2.0 * v)
            c = self.k_c * (1 - ev[:, None]) + self.k_dest * ev[:, None]
            c = c[born]
            age = (t - t1)[born]
            flash = np.exp(-age / 0.5)
            sizes = (0.017 + 0.012 * flash) * (1.0 - 0.45 * ev[born])
            gone = 1.0 - _ss(T["one"], T["one"] + 3.0, t)            # they melt into the heart's light
            al = (0.55 + 0.4 * flash) * np.clip(age / 0.15, 0, 1) * gone
            if gone > 0.0:
                pos = pane(c[:, 0], c[:, 1], 0.0035).astype(np.float32)
                rot = np.stack([0.15 * np.sin(t * 0.8 + np.arange(len(c))), np.zeros(len(c))], axis=1).astype(np.float32)
                out.append(dict(pos=pos, size=sizes.astype(np.float32), color=(self.k_col[born] * 1.2).astype(np.float32),
                                alpha=al.astype(np.float32), kind="heart", rot=rot, reflect=False,
                                seed=np.linspace(0, 1, len(c)).astype(np.float32)))
                out.append(dict(pos=pos, size=(sizes * 3.0).astype(np.float32),
                                color=(self.k_col[born] * 0.8).astype(np.float32),
                                alpha=(al * (0.12 + 0.4 * flash)).astype(np.float32), kind="soft", reflect=False))
        return out

    def sample(self, t):
        w = warmth(t)
        cool = lin("#9fb6e6") * (1 - w) + lin("#ffd2c0") * w
        out = []
        if t < T["verse3"] + 26.0:
            out.extend(self._rain(t, cool))
        if T["interlude"] - 1.0 < t < T["verse3"] + 30.0:
            out.extend(self._run(self.w, t, lin("#ffcf9a") * 1.1, lambda x, y: 0.9))
        out.extend(self._joins(t))
        for name in ("Apology", "Inclusiveness"):
            out.extend(self._symbol(name, t, cool))
        out.extend(self._heart(t))
        out.extend(self._small_hearts(t))
        return out


class Behind:
    """The night behind the glass, far out of focus: cold round lights in the rain; a warm lamp on "opened her
    heart"; then, as the glass clears, heart shaped lights in the nine campaign colours and a soft glow that
    follows the song's sections and breathes on the downbeats."""

    def __init__(self, seed=77):
        rng = np.random.default_rng(seed)
        n = 120
        self.cx, self.cy = rng.random(n) * 1.2 - 0.1, rng.random(n) * 1.1 - 0.05
        self.cd = 14.0 + 30.0 * rng.random(n)
        self.cs = 0.6 + 1.0 * rng.random(n)
        self.cc = np.stack([lin(c) for c in ("#8fa6dc", "#b4c2f2", "#d8bb8e", "#7a90cc")])[rng.integers(0, 4, n)]
        corner = (self.cx < 0.34) & (self.cy > 0.76)
        self.cy = np.where(corner, self.cy - 0.35, self.cy)
        mid = (np.abs(self.cx - 0.5) < 0.30) & (np.abs(self.cy - 0.58) < 0.12)   # keep the words' band calmer
        self.cs = np.where(mid, self.cs * 0.6, self.cs)
        self.cseed = rng.random(n).astype(np.float32)
        m = 96
        self.hx, self.hy = rng.random(m) * 1.1 - 0.05, rng.random(m) * 1.3 - 0.3
        self.hd = 10.0 + 26.0 * rng.random(m)
        self.hs = 1.0 + 1.4 * rng.random(m)
        self.hc = np.stack([lin(c) * 0.75 + 0.25 * lin(c) ** 0.5 for c in NINE])[np.arange(m) % 9]
        self.hseed = rng.random(m).astype(np.float32)
        self.hph = rng.random(m) * 6.28
        self.hv = 0.006 + 0.010 * rng.random(m)
        self.hon = rng.random(m)                       # which hearts already show at a lower level

    def sample(self, t):
        out = []
        w = warmth(t)
        a = (1.0 - w) * (0.42 + 0.12 * np.sin(t * 0.7 + self.cseed * 6.0)) * (0.85 + 0.15 * rain_level(t))
        if (a > 0.01).any():
            out.append(dict(pos=behind(self.cx, self.cy, self.cd).astype(np.float32),
                            size=(self.cs * self.cd / 20.0).astype(np.float32), color=self.cc * 1.5,
                            alpha=a.astype(np.float32), kind="soft", seed=self.cseed, reflect=False))
        lamp = _ss(T["heart_open"] - 0.4, T["heart_open"] + 2.4, t)
        if lamp > 0.0:
            p = behind(np.array([0.80]), np.array([0.40]), np.array([30.0]))
            out.append(dict(pos=p.astype(np.float32), size=1.6, color=lin("#ffcf9e") * 0.8,
                            alpha=np.array([0.34 * lamp * (1 - w)], np.float32), kind="soft", reflect=False))
        if w > 0.0:
            lv = level(t)
            beat = downbeat_pulse(t) * min(lv, 1.2)
            show = np.clip((lv * 1.1 - self.hon * 0.55) / 0.3, 0.0, 1.0)
            y = (self.hy + self.hv * (t - CLEAR0) + 0.01 * np.sin(t * 0.5 + self.hph)) % 1.3 - 0.15
            # dimmer where they would sit on the symbols or the final heart's middle
            near = np.exp(-(((self.hx - 0.5) / 0.22) ** 2 + ((y - 0.36) / 0.20) ** 2))
            ha = w * show * (0.30 + 0.10 * np.sin(t * 0.9 + self.hph) + 0.16 * beat) * (1.0 - 0.6 * near)
            rot = np.stack([0.25 * np.sin(t * 0.4 + self.hph), np.zeros(len(y))], axis=1).astype(np.float32)
            out.append(dict(pos=behind(self.hx, y, self.hd).astype(np.float32),
                            size=(self.hs * self.hd / 20.0).astype(np.float32), color=self.hc * 1.1,
                            alpha=ha.astype(np.float32), kind="heart", rot=rot, seed=self.hseed, reflect=False))
            glow = behind(np.array([0.5]), np.array([0.28]), np.array([60.0]))
            out.append(dict(pos=glow.astype(np.float32), size=40.0, color=lin("#ffc6b8") * 0.6,
                            alpha=np.array([w * (0.22 + 0.16 * min(lv, 1.2) + 0.05 * beat)], np.float32),
                            kind="soft", reflect=False))
            dawn = _ss(T["chorus2"] - 2.0, T["chorus2"] + 8.0, t) * (1.0 - 0.35 * _ss(T["last_chord"], MUSIC_END + 2, t))
            if dawn > 0.0:
                g2 = behind(np.array([0.5]), np.array([0.10]), np.array([80.0]))
                out.append(dict(pos=g2.astype(np.float32), size=70.0, color=lin("#ffd9a8") * 0.6,
                                alpha=np.array([0.30 * dawn], np.float32), kind="soft", reflect=False))
        return out


WINDOW = Window()
BEHIND = Behind()


def _mid(t):
    """Between the two symbols, just in front of the glass (where the hearts rise from)."""
    ax, ay, _ = sym_place("Apology", t)
    ix, iy, _ = sym_place("Inclusiveness", t)
    return tuple(pane(np.array([(ax + ix) / 2.0]), np.array([(ay + iy) / 2.0]))[0] - FWD * 0.01)


HEARTS = [
    BR.HeartDrift(_mid, T["chorus1"] + 1.0, T["interlude"], color=PINK, rate=6.0, life=3.4, rise=0.06,
                  spread=0.07, size=(0.010, 0.018), style="sparkle", seed=11),
    BR.HeartDrift(_mid, T["chorus2"] + 0.5, T["final"], color="nine", rate=7.0, life=3.6, rise=0.065,
                  spread=0.09, size=(0.010, 0.019), style="sparkle", seed=12),
    BR.HeartDrift(_mid, T["one"], MUSIC_END, color="nine", rate=8.0, life=3.8, rise=0.07,
                  spread=0.12, size=(0.010, 0.020), style="sparkle", seed=13),
    BR.HeartDrift(_mid, MUSIC_END, TOTAL, color=PINK, rate=2.5, life=4.0, rise=0.05,
                  spread=0.10, size=(0.010, 0.016), style="sparkle", seed=14),
]


def _setup(scene):
    scene.add("behind the glass", BEHIND, reflect=False)
    scene.add("window", WINDOW, reflect=False)
    for k, h in enumerate(HEARTS):
        scene.add(f"hearts {k}", h, reflect=False)


_LOOK = dict(base="night", stars=0.0, milky=0.0, mist=0.0, hills=0.0, dust=0.0, bokeh=0.0, mirror=0.0,
             mirror_min=0.0, ripple=0.0)
P3D = dict(
    camera=CAMERA,
    world=dict(
        looks=dict(
            rainnight=dict(_LOOK, sky_top="#03051a", sky_mid="#0a0f30", sky_hor="#161d48", clouds=0.6, sun_int=0.0,
                           haze=0.6, haze_color="#161d48"),
            dusk=dict(_LOOK, sky_top="#141638", sky_mid="#3d3368", sky_hor="#a7799e", clouds=0.4,
                      sun_color="#ffc8b0", sun_int=0.25, sun_el=2.0, sun_az=180.0, haze=0.6, haze_color="#8c6a92",
                      rays=0.0),
            warm=dict(_LOOK, sky_top="#2a2250", sky_mid="#7b4f86", sky_hor="#f0a6b4", clouds=0.25,
                      sun_color="#ffd2b8", sun_int=0.5, sun_el=2.0, sun_az=180.0, haze=0.6, haze_color="#e0a0b0",
                      rays=0.0),
            dawn=dict(_LOOK, sky_top="#3b3274", sky_mid="#a0698f", sky_hor="#ffc9a4", clouds=0.2,
                      sun_color="#ffe2b6", sun_int=0.75, sun_el=2.0, sun_az=180.0, haze=0.5, haze_color="#f0b8a8",
                      rays=0.0),
        ),
        look=[(0.0, "rainnight"), (CLEAR0, "dusk", 7.0), (T["chorus1"] - 1.0, "warm", 6.0),
              (T["interlude"] + 2.0, "dusk", 8.0), (T["verse3"] - 6.0, "warm", 8.0), (T["chorus2"] - 1.0, "dawn", 8.0),
              (T["last_chord"], "warm", 7.0)],
        arch=None,
        react=dict(beat=0.0, level=0.08),
    ),
    setup=_setup,
    keep=(),
)


def params(song, t):
    f = min(int(round(t * FPS)), NFRAMES - 1)
    env, envs, hi, pulse = song.env[f], song.env_slow[f], song.hi[f], song.pulse[f]
    if t > MUSIC_END - 0.5:
        k = min((t - (MUSIC_END - 0.5)) / 1.0, 1.0)
        breath = 0.42 + 0.08 * np.sin(t * 0.55)
        env = env * (1 - k) + breath * k
        envs = envs * (1 - k) + breath * k
    return dict(
        t=t, env=float(env), env_slow=float(envs), hi=float(hi), pulse=float(pulse),
        sky_top=SKY_TOP(t), sky_mid=SKY_MID(t), sky_hor=SKY_HOR(t), glow=GLOW(t),
        sun_int=SUN_INT(t), sun_y=SUN_Y(t), sun_size=SUN_SIZE(t),
        stars=STARS(t), milky=MILKY(t), clouds=CLOUDS(t), aurora=AURORA(t), rain=RAIN(t),
        motes=MOTES(t), lanterns=LANTERNS(t), petals=PETALS(t),
        trail=TRAIL(t), exposure=EXPOSURE(t), fade=FADE(t), rays=RAYS(t), part=PART(t), zoom=ZOOM(t),
        lantern=(0.5, HORIZON), prog=min(t / TOTAL, 1.0), rings=[], waves=[],
        star=star_state(t), link=link_state(t),
    )


def star_state(t):      # replaced by engine/arch.py when song.py loads this file
    return [(0.0, -1.0)] * 9


def link_state(t):      # replaced by engine/arch.py when song.py loads this file
    return [0.0] * 8


# Section cues for the show (exported to cues.py and cues.csv by tools/style_tests/s04_full_cues.py)
CUES = [
    ("Opening title, rain on the window", 0.0),
    ("Verse 1: I'm sorry (Apology)", T["sorry"]),
    ("Held her hands", T["hands"]),
    ("Embrace (Inclusiveness)", T["embrace"] - 2.0),
    ("The glass clears", CLEAR0),
    ("Chorus 1", T["chorus1"]),
    ("Interlude: warm shower", T["interlude"]),
    ("Verse 3: drops join", T["verse3"]),
    ("Chorus 2: dawn", T["chorus2"]),
    ("Final chorus: the heart", T["final"]),
    ("One in your love", T["one"]),
    ("Last chord", T["last_chord"]),
    ("Calm hold", MUSIC_END),
]


if __name__ == "__main__":
    print({k: round(v, 2) for k, v in T.items()})
    for tt in (0.0, 20.0, 29.0, 42.0, 60.0, 70.0, 85.0, 115.0, 140.0, 165.0, 192.0, 200.0, 225.0):
        print(tt, sum(len(b["pos"]) for b in WINDOW.sample(tt)), sum(len(b["pos"]) for b in BEHIND.sample(tt)))
