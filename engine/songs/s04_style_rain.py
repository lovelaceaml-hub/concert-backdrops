"""Song 04, I'm Sorry, Please Forgive Me: 15 second style test "Rain on the window" (2026-12-02).

A close, intimate world unlike the lake of the other songs: we stand at a window on a rainy night. The glass
fills the picture; behind it, far and out of focus, the night's lights are soft blurred discs. Beads of rain
cling to the pane and drops run down it. As "I'm sorry" is sung the beads slide together along the glass and
gather into the Apology symbol, which turns to light in the Apology colour; the campaign words appear. Then,
as forgiveness settles, the glass clears from the symbol outward and the light behind it warms: the cold
discs give way to heart shaped bokeh in the nine campaign colours and a soft pink and gold glow.

Tone and quality follow the very first Song 3 promo (calm, concentrated light, readable campaign words, warm
campaign colours); the look is this song's own. No people, no camera moves (a slight drift only).

Music: recording 0:25.0 to 0:40.0 (clip audio/style/s04-style-15s.mp3), the song's title line. Sung word times
in clip seconds (measured on the recording): "I'm sorry" 2.3 to 4.3, "please forgive me" 5.0 to 7.4, the line
ends 14.6.

   0.0 to  2.3   rain on the window at night: beads on the glass, drops running down, cold blurred lights behind
   1.4 to  3.8   "I'm sorry. It must have been hard on you." forms in the Apology colour as "I'm sorry" is sung
   2.4 to  5.6   beads slide along the glass, in the pen's order, into the Apology symbol and turn to gold light
   6.0 to 11.5   forgiveness settles: the rain stops, the glass clears from the symbol outward, the light behind
                 warms to pink and gold and the blurred lights become hearts in the nine campaign colours
  11.5 to 15.0   clear glass, warm light, small hearts rising from the symbol; the words rise away at the end
"""
import math
import os

import numpy as np

from track import Track
from p3d import brand as BR
from p3d.camera import Rig, hold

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
HORIZON = 0.40
RIDGE_X0, RIDGE_W = 0.035, 0.93

SUNG_SORRY, SUNG_FORGIVE, LINE_END = 2.3, 5.0, 14.6
WARM_START = 6.0       # forgiveness begins to settle
CLEAR0, CLEAR1 = 6.5, 11.5   # the glass clears from the symbol outward

APOLOGY = "#F6CE46"    # campaign colour of the Apology (engine/p3d/words.py)
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
PINK = "#EE62A6"       # the campaign's pink (Consideration): the warmth of forgiveness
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


def _ssa(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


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
        self.ridge = np.full(2048, 0.006, dtype="f4")   # no flat skyline in this song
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
FADE = Track([(0, 0.0), (0.7, 1.0), (TOTAL - 0.8, 1.0), (TOTAL - 0.05, 0.0)])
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

# Only the Apology is spoken here. No arch in this song's world: at the end its words rise away upward.
OFF = dict(form=1e9, hold=1e9, star=1e9)
WORDS_FORM, WORDS_HOLD, WORDS_ARRIVE = 1.4, 13.9, 15.3
PHRASES = [
    dict(label="Greeting", lines=["“How are you?”"], size=176, **OFF),
    dict(label="Gratitude", lines=["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"], size=118, **OFF),
    dict(label="Apology", lines=["“I’m sorry.", "It must have been hard on you.”"], size=124,
         form=WORDS_FORM, hold=WORDS_HOLD, star=-100.0, arrive=WORDS_ARRIVE, color=APOLOGY, glow="#fff0c2"),
    dict(label="Inclusiveness", lines=["“It’s okay. I understand.”"], size=150, **OFF),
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

# The song's title rests small in the top left corner from the first second (no centre card in 15 seconds)
CREDIT = dict(song="I’m Sorry, Please Forgive Me", concert="The Words of Mother’s Love Healing Concert",
              t_in=0.4, t_full=1.4, t_move=-2.0, t_rest=-1.0, scale=0.34, alpha_rest=0.62,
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
# The camera looks a little upward through a window pane 1.2 m away, so no ground shows behind it.
PITCH = math.radians(25.0)
CAM = np.array([0.0, 1.6, 3.0])
FWD = np.array([0.0, math.sin(PITCH), -math.cos(PITCH)])
RIGHT = np.array([1.0, 0.0, 0.0])
UP = np.array([0.0, math.cos(PITCH), math.sin(PITCH)])
PANE_D = 1.2                                    # metres from the lens to the glass
FOV = 40.0
VIEW_H = 2.0 * PANE_D * math.tan(math.radians(FOV / 2.0))   # height of the glass in the picture, metres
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


SYM_X, SYM_Y, SYM_FRAC = 0.5, 0.30, 0.23        # the symbol's centre and height in the picture (under the words)
SYM_C = pane(np.array([SYM_X]), np.array([SYM_Y]))[0]

CAMERA = Rig([
    hold(tuple(CAM), tuple(PANE_C), 0.0, TOTAL, drift=(0.0, 0.0, -0.006), fov=FOV, aperture=0.11, focus=PANE_D),
], blend=1.5, handheld=0.03)


def clear_amount(x, y, t):
    """0 fogged and beaded, 1 clear: the glass clears from the symbol outward between CLEAR0 and CLEAR1."""
    u = (t - CLEAR0) / (CLEAR1 - CLEAR0)
    r = np.hypot((x - SYM_X) * ASPECT, y - SYM_Y)
    return _ssa((u * 2.3 - r) / 0.35)


class Window:
    """The glass: beads of rain, new drops striking it, drops running down with wet trails, a faint fog, and 560
    beads that slide together into the Apology symbol and turn to light. A pure function of t."""

    def __init__(self, seed=404):
        rng = np.random.default_rng(seed)
        # beads that cling to the glass (some are already there, more arrive with the rain)
        nb = 1500
        self.bx, self.by = rng.random(nb), rng.random(nb)
        self.bt = np.where(rng.random(nb) < 0.55, -1.0, rng.random(nb) * 9.0)      # when it struck the glass
        self.bs = 0.0012 + 0.0060 * rng.random(nb) ** 2.6                             # radius in metres
        self.bseed = rng.random(nb).astype(np.float32)
        # fine fog of condensation
        nf = 6000
        self.fx, self.fy = rng.random(nf), rng.random(nf)
        self.fseed = rng.random(nf).astype(np.float32)
        # drops that run down the glass, stopping and starting
        nr = 34
        self.rx = 0.03 + 0.94 * rng.random(nr)
        self.ry = 0.55 + 0.55 * rng.random(nr)
        self.rt = -3.0 + 12.0 * rng.random(nr)
        self.rv = 0.035 + 0.05 * rng.random(nr)
        self.rph = rng.random(nr) * 6.28
        self.rsz = 0.0045 + 0.0035 * rng.random(nr)
        self.rwob = rng.random(nr) * 6.28
        # the symbol
        sp = BR.symbol_points("Apology", 420)
        m = len(sp["xy"])
        self.sym_order = sp["order"]
        self.tx = SYM_X + sp["xy"][:, 0] * SYM_FRAC * H / W
        self.ty = SYM_Y + sp["xy"][:, 1] * SYM_FRAC
        ang = rng.random(m) * 6.28
        dist = 0.10 + 0.22 * rng.random(m)
        self.sx = np.clip(self.tx + np.cos(ang) * dist * H / W * 1.6, 0.02, 0.98)
        self.sy = np.clip(self.ty + np.abs(np.sin(ang)) * dist + 0.04, 0.02, 0.98)   # mostly from above
        self.s_go = 2.4 + 1.9 * self.sym_order + 0.3 * rng.random(m)
        self.s_dur = 1.0 + 0.5 * rng.random(m)
        self.s_seed = rng.random(m).astype(np.float32)
        self.s_r = 0.0013 + 0.0010 * rng.random(m)

    def _drop(self, pos, r, col, alpha, glint, seed):
        """A water bead: a faint lens of the light behind and a small bright glint at its upper left."""
        out = [dict(pos=pos, size=(r * 2.0).astype(np.float32), color=col, alpha=(alpha * 0.45).astype(np.float32),
                    kind="disc", seed=seed, twinkle=0.0, reflect=False)]
        g = pos + RIGHT[None, :] * (-0.35 * r)[:, None] + UP[None, :] * (0.35 * r)[:, None]
        out.append(dict(pos=g.astype(np.float32), size=(r * 0.45).astype(np.float32), color=col * 0.6 + 0.5,
                        alpha=(alpha * glint).astype(np.float32), kind="soft", seed=seed, twinkle=0.3, reflect=False))
        return out

    def sample(self, t):
        out = []
        warm = _ss(WARM_START, CLEAR1, t)
        cool = lin("#9fb6e6") * (1 - warm) + lin("#ffd2c0") * warm
        # fog
        cf = clear_amount(self.fx, self.fy, t)
        fa = 0.03 * (1.0 - cf)
        k = fa > 0.002
        if k.any():
            out.append(dict(pos=pane(self.fx[k], self.fy[k], 0.001).astype(np.float32), size=0.0014,
                            color=cool * 0.8, alpha=fa[k].astype(np.float32), kind="soft", seed=self.fseed[k],
                            reflect=False))
        # beads
        age = t - self.bt
        on = age >= 0.0
        cb = clear_amount(self.bx, self.by, t)
        big = self.bs > 0.0042
        stay = np.where(big, 0.55, 0.0)                     # the larger beads stay on the clear glass, warm
        a = np.where(on, 1.0 - cb * (1.0 - stay), 0.0) * (0.30 + 0.12 * np.clip(age / 0.15, 0, 1)) \
            * (0.5 + 0.5 * np.clip(self.bs / 0.004, 0, 1))
        k = a > 0.01
        if k.any():
            pos = pane(self.bx[k], self.by[k], 0.002).astype(np.float32)
            out.extend(self._drop(pos, self.bs[k], cool, a[k], 1.4, self.bseed[k]))
            fresh = k & (age < 0.25) & (self.bt > 0)
            if fresh.any():
                out.append(dict(pos=pane(self.bx[fresh], self.by[fresh], 0.002).astype(np.float32), size=0.006,
                                color=cool * 0.7 + 0.4, alpha=(1 - age[fresh] / 0.25).astype(np.float32), emit=1.2,
                                kind="spark", twinkle=0.4, seed=self.bseed[fresh], reflect=False))
        # running drops with wet trails
        u = t - self.rt
        run = u > 0.0
        if run.any():
            uu = u[run]
            dy = self.rv[run] * (uu - 0.55 * np.sin(uu * 2.2 + self.rph[run]) / 2.2 + 0.55 * np.sin(self.rph[run]) / 2.2)
            y = self.ry[run] - dy
            x = self.rx[run] + 0.006 * np.sin(y * 31.0 + self.rwob[run])
            ca = clear_amount(x, y, t)
            al = (1.0 - ca) * (y > -0.05) * (1.0 - _ss(10.0, 12.0, t))
            if (al > 0.01).any():
                pos = pane(x, y, 0.003).astype(np.float32)
                out.extend(self._drop(pos, self.rsz[run], cool * 1.2, al, 1.2, self.bseed[:len(x)]))
                top = np.minimum(self.ry[run], y + 0.16)
                p2 = pane(self.rx[run] + 0.006 * np.sin(top * 31.0 + self.rwob[run]), top, 0.003)
                out.append(dict(pos=pos, pos2=p2.astype(np.float32), size=(self.rsz[run] * 0.9).astype(np.float32),
                                color=cool * 0.5, alpha=(al * 0.22).astype(np.float32),
                                alpha2=np.zeros(len(x), np.float32), kind="ribbon", reflect=False))
        out.extend(self._symbol(t, cool))
        return out

    def _symbol(self, t, cool):
        u = np.clip((t - self.s_go) / self.s_dur, 0.0, 1.0)
        e = u * u * (3.0 - 2.0 * u)
        wob = np.sin(math.pi * e) * 0.012 * np.sin(self.s_seed * 17.0)
        x = self.sx * (1 - e) + self.tx * e + wob
        y = self.sy * (1 - e) + self.ty * e
        pos = pane(x, y, 0.0025).astype(np.float32)
        lit = _ssa((u - 0.55) / 0.45)                 # a bead turns to light as it reaches its place
        gold = lin(APOLOGY) * 1.15
        col = cool[None, :] * (1 - lit[:, None]) + gold[None, :] * lit[:, None]
        breath = 0.9 + 0.1 * math.sin(t * 1.6)
        r = self.s_r * (1.0 + 0.3 * lit)
        out = [dict(pos=pos, size=(r * 2.2).astype(np.float32), color=col.astype(np.float32),
                    alpha=(0.40 + 0.30 * lit * breath).astype(np.float32), kind="soft", seed=self.s_seed,
                    twinkle=0.15, reflect=False)]
        mv = (u > 0.0) & (u < 1.0)
        if mv.any():
            # the wet trace each sliding bead leaves on the glass
            u0 = np.clip(u - 0.22, 0.0, 1.0)
            e0 = u0 * u0 * (3.0 - 2.0 * u0)
            x0 = self.sx * (1 - e0) + self.tx * e0 + np.sin(math.pi * e0) * 0.012 * np.sin(self.s_seed * 17.0)
            y0 = self.sy * (1 - e0) + self.ty * e0
            p0 = pane(x0[mv], y0[mv], 0.0025)
            out.append(dict(pos=pos[mv], pos2=p0.astype(np.float32), size=0.0025, color=col[mv] * 0.6,
                            alpha=np.full(int(mv.sum()), 0.16, np.float32), alpha2=np.zeros(int(mv.sum()), np.float32),
                            kind="ribbon", reflect=False))
        gl = (lit > 0.95) & (self.s_seed < 0.07)
        if gl.any():
            out.append(dict(pos=pos[gl], size=0.006, color=gold * 0.4 + 0.6,
                            alpha=np.full(int(gl.sum()), 0.8 * breath, np.float32), emit=1.5, kind="spark",
                            twinkle=1.0, seed=self.s_seed[gl], reflect=False))
        whole = _ss(5.0, 6.5, t)
        if whole > 0.0:
            warm = _ss(WARM_START + 1.0, 11.0, t)
            aura = lin(APOLOGY) * (1 - warm) + lin(PINK) * warm
            out.append(dict(pos=SYM_C[None, :].astype(np.float32), size=SYM_FRAC * VIEW_H * 2.4, color=aura * 0.35,
                            alpha=np.array([0.10 + 0.05 * warm], np.float32) * whole * breath, kind="soft",
                            reflect=False))
        return out


class Behind:
    """The night behind the glass, far out of focus: cold round lights in the rain, then, as the glass clears,
    heart shaped lights in the nine campaign colours and a soft pink and gold glow rising."""

    def __init__(self, seed=77):
        rng = np.random.default_rng(seed)
        n = 110
        self.cx, self.cy = rng.random(n) * 1.2 - 0.1, rng.random(n) * 1.1 - 0.05
        self.cd = 14.0 + 30.0 * rng.random(n)
        self.cs = 0.6 + 1.0 * rng.random(n)
        self.cc = np.stack([lin(c) for c in ("#8fa6dc", "#b4c2f2", "#d8bb8e", "#7a90cc")])[rng.integers(0, 4, n)]
        corner = (self.cx < 0.34) & (self.cy > 0.76)        # keep the corner title clear
        self.cy = np.where(corner, self.cy - 0.35, self.cy)
        self.cseed = rng.random(n).astype(np.float32)
        m = 72
        self.hx, self.hy = rng.random(m) * 1.1 - 0.05, rng.random(m) * 1.1 - 0.1
        self.hd = 10.0 + 26.0 * rng.random(m)
        self.hs = 1.0 + 1.4 * rng.random(m)
        self.hc = np.stack([lin(c) * 0.75 + 0.25 * lin(c) ** 0.5 for c in NINE])[np.arange(m) % 9]
        self.hseed = rng.random(m).astype(np.float32)
        self.hph = rng.random(m) * 6.28
        corner = (self.hx < 0.36) & (self.hy > 0.66)
        self.hy = np.where(corner, self.hy - 0.4, self.hy)

    def sample(self, t):
        out = []
        warm = _ss(WARM_START + 0.5, CLEAR1, t)
        a = (1.0 - warm) * (0.42 + 0.12 * np.sin(t * 0.7 + self.cseed * 6.0))
        if (a > 0.01).any():
            out.append(dict(pos=behind(self.cx, self.cy, self.cd).astype(np.float32),
                            size=(self.cs * self.cd / 20.0).astype(np.float32), color=self.cc * 1.5,
                            alpha=a.astype(np.float32), kind="soft", seed=self.cseed, reflect=False))
        if warm > 0.0:
            y = self.hy + 0.012 * t + 0.01 * np.sin(t * 0.5 + self.hph)
            ha = warm * (0.32 + 0.12 * np.sin(t * 0.9 + self.hph))
            rot = np.stack([0.25 * np.sin(t * 0.4 + self.hph), np.zeros(len(y))], axis=1).astype(np.float32)
            out.append(dict(pos=behind(self.hx, y, self.hd).astype(np.float32),
                            size=(self.hs * self.hd / 20.0).astype(np.float32), color=self.hc * 1.1,
                            alpha=ha.astype(np.float32), kind="heart", rot=rot, seed=self.hseed, reflect=False))
            glow = behind(np.array([0.5]), np.array([0.28]), np.array([60.0]))
            out.append(dict(pos=glow.astype(np.float32), size=40.0, color=lin("#ffc6b8") * 0.6,
                            alpha=np.array([0.35 * warm], np.float32), kind="soft", reflect=False))
        return out


WINDOW = Window()
BEHIND = Behind()
HEARTS = BR.HeartDrift(tuple(SYM_C - FWD * 0.01), 8.6, TOTAL, color=PINK, rate=6.0, life=3.4, rise=0.06,
                       spread=0.05, size=(0.010, 0.018), style="sparkle")


def _setup(scene):
    scene.add("behind the glass", BEHIND, reflect=False)
    scene.add("window", WINDOW, reflect=False)
    scene.add("hearts", HEARTS, reflect=False)


P3D = dict(
    camera=CAMERA,
    world=dict(
        looks=dict(
            rainnight=dict(base="night", sky_top="#03051a", sky_mid="#0a0f30", sky_hor="#161d48", stars=0.0,
                           milky=0.0, clouds=0.6, sun_int=0.0, haze=0.6, haze_color="#161d48", mist=0.0,
                           hills=0.0, dust=0.0, bokeh=0.0, mirror=0.0, mirror_min=0.0, ripple=0.0),
            warm=dict(base="night", sky_top="#2a2250", sky_mid="#7b4f86", sky_hor="#f0a6b4", stars=0.0, milky=0.0,
                      clouds=0.25, sun_color="#ffd2b8", sun_int=0.5, sun_el=8.0, sun_az=180.0, haze=0.6,
                      haze_color="#e0a0b0", mist=0.0, hills=0.0, dust=0.0, bokeh=0.0, mirror=0.0, mirror_min=0.0,
                      ripple=0.0, rays=0.0),
        ),
        look=[(0.0, "rainnight"), (9.2, "warm", 5.0)],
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


if __name__ == "__main__":
    for tt in (0.0, 2.0, 4.0, 6.0, 9.0, 12.0, 14.5):
        print(tt, [len(b["pos"]) for b in WINDOW.sample(tt)], [len(b["pos"]) for b in BEHIND.sample(tt)])
