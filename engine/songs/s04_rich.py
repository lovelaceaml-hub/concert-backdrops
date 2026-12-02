"""Song 04, I'm Sorry, Please Forgive Me: the rich full film in the approved "Rain on the window" look
(2026-12-02, second version of the day).

Anthony (2026-12-02): "The concert backdrops that were made early this morning were made too simple. They need to
really reflect the words of mother's love, and they need to really match the song beats and sound with their
movements and effects." Kept: the approved look (a rainy night seen through a window, beads and running drops on
the glass, soft lights behind). Added: depth (glass, a wet courtyard with two street lamps, two sisters of light,
other people later, the far city lights, the sky), a story told by people acting the Apology and the
Inclusiveness, and every part of the picture driven by the measured music (engine/music_react_s04.py).

Music: the catalog's chosen recording (s04, SHA-256 a1fa529d...7220, 219.435 s), never committed. Times are
seconds of that recording, from the cloud measurements (beats, downbeats, sections, six separated instruments,
sung-word times; only numbers are kept in Git, engine/songs/s04_rich_data/).

THE STORY (sections from the Music sync; cue words named by our own labels only)
  0     to  27.3   Intro. The title over the rainy window. Behind the glass, in a wet courtyard between two
                   street lamps, two sisters of light stand apart, turned away from each other. Every piano note
                   drops a bead on the glass; the strings swell the rain; the drum fill (24 to 28) flashes far
                   lightning; the focus is on the glass.
  27.3  to  50.8   Verse 1. Focus pulls through the glass to the sisters. "I'm sorry" (28.7): the warm sister bows
                   with open hands; the APOLOGY words ("I'm sorry. It must have been hard on you.") in its colour.
                   Her light grows with her singing. "held her hands, truly humbled" (42.1 to 44.2): she kneels
                   beside her sister with a hand on her back (Apology, comfort). "opened her heart" (48.4): the
                   doorway behind them opens in warm light.
  50.8  to  75.4   Verse 1b. "came to me first ... embrace" (57.1 to 59.0): the embrace (Inclusiveness), the
                   INCLUSIVENESS words ("It's okay. I understand."); each bass note sends a warm ring across the
                   puddles at their feet. "she held my hands ... humbled" (66.7 to 68.8): side by side, an arm
                   round the shoulders. The rain thins; the glass clears from the middle outward.
  75.4  to 101.5   Chorus 1. Rain stops. "Father ... Mother" (76.9, 81.4): a pillar and a soft radiance of light
                   rise on the horizon (Mother's love shown only as light). The loudest moment and "a warm heart"
                   (84.6 to 86.5): the first big climax, a heart of light blooms from the sisters, the far city
                   lights turn into the nine campaign colours; "Kingdom of Heaven" (92.5 to 94.9): a path of light
                   runs from them to the radiance; every sung phrase releases lanterns.
  101.5 to 127.7   Interlude (strings and piano). Focus returns to the glass: a warm golden shower; every piano
                   note sets a golden bead; the high strings make the glass shimmer. The sisters sit together
                   talking behind (listening, nodding).
  127.7 to 153.7   Verse 2 ("we practice ... with compassion"). The thaw spreads: other people come out under
                   the lamps and make peace in pairs (an apology with a hand on the back, an embrace, a clasp of
                   thanks), each on a sung phrase; on the glass, pairs of drops join on the downbeats and leave
                   small hearts in the nine colours. "compassion" (146.4) and the timpani: a warm wave.
  153.7 to 180.0   Chorus 2. Dawn behind the city. "a warm heart" (163.0 to 163.4): the second climax, bigger;
                   hundreds of lanterns; "proclaim boundless love" (175.6 to 176.7): rings of light run out
                   across the courtyard on every low hit.
  180.0 to 214.2   Final chorus. All the people gather in a ring that opens its arms as a child walks in
                   (Inclusiveness, circle). "beautiful unity" (189.1): the drops on the glass slide into one large
                   heart round the courtyard; "one in your love" (202.1, again 206.8): it lights in the nine
                   colours and the whole picture flares.
  214.2 to 219.4   The last chord: the light settles.
  219.4 to 234.5   Calm hold, never black: the two sisters side by side under the warm lamps, the heart on the
                   clear glass, slow lanterns.
"""
import json
import math
import os

import numpy as np

from track import Track
from p3d import brand as BR
from p3d import acting
from p3d.body import Body
from p3d.brand_hearts import heart_points
from p3d.camera import Rig, hold, dolly
from music_react_s04 import React
from p3d import actor as _actor

# Song 4 only: a "raw" lookup of another person's position (what a hand or a hug aims at) is taken without the
# living-hands layer too. Without this, two people who reach for each other ask each other for their pose a
# moment earlier, again and again, so a long-held embrace grows slower each frame and finally overflows.
_frame0 = _actor.Actor.frame
if not getattr(_frame0, "_s04", False):
    def _frame(self, t, lock=True, gest=True, life=True):
        return _frame0(self, t, lock=lock, gest=gest, life=life and gest)
    _frame._s04 = True
    _actor.Actor.frame = _frame

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SONG_ID = os.environ.get("SONG", os.path.splitext(os.path.basename(__file__))[0])
FEATURES = os.environ.get("FEATURES", os.path.join(ROOT, "work", SONG_ID, "features.npz"))

FPS = 30               # OUT_FPS=60 raises this (engine/output.py)
W, H = 1920, 1080
ASPECT = W / H
MUSIC_END = 219.435
HOLD = 15.0
TOTAL = 234.5
SONG_END = MUSIC_END
NFRAMES = int(round(TOTAL * FPS))
HORIZON = 0.42

APOLOGY = "#F6CE46"    # campaign colours (engine/p3d/words.py)
INCLUSIVE = "#5ABA5A"
PINK = "#EE62A6"
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
WARM_SISTER = "#ffad69"     # the one who apologizes (apricot)
COOL_SISTER = "#afc8e8"     # the one who was hurt (silver), warming to rose as she forgives
ROSE_SISTER = "#f582af"
lin = BR.lin

_R = None


def RX():
    """The music (built once, at the output frame rate)."""
    global _R
    if _R is None or _R.fps != FPS:
        _R = React(FPS, int(round(TOTAL * FPS)) + 2, MUSIC_END)
    return _R


_r0 = React(60, int(TOTAL * 60) + 2, MUSIC_END)
_c = _r0.cue
T = dict(
    card_move=9.0, card_rest=12.0,
    fill=24.0,
    sorry=_c("sorry", 0, 28.66), forgive=_c("forgive", 0, 31.42), pain=_c("pain", 0, 37.48),
    hands=_c("hands", 0, 42.12), humbled=_c("humbled", 0, 44.22), heart_open=48.4,
    verse1b=50.76, thank=_c("thank", 0, 53.24), first=_c("first", 0, 57.1), embrace=_c("embrace", 0, 59.02),
    hands2=_c("hands", 1, 66.74), humbled2=_c("humbled", 1, 68.82),
    chorus1=75.38, father=_c("father", 1, 76.88), mother=_c("mother", 2, 81.42), loud1=84.6,
    warm1=_c("warm", 0, 86.08), kingdom=_c("kingdom", 0, 92.54), change=_c("change", 0, 100.34),
    interlude=101.54,
    verse2=127.68, thank2=_c("thank", 1, 128.52), practice=_c("practice", 0, 133.24),
    compassion=_c("compassion", 0, 146.36),
    chorus2=153.7, warm2=_c("warm", 1, 162.96), proclaim=_c("proclaim", 0, 175.58),
    final=179.98, unity=_c("unity", 0, 189.12), one=_c("one", 0, 202.14), one2=_c("one", 1, 206.82),
    last_chord=213.86,
)
PHRASE_STARTS = _r0.phrases.copy()


def _ss(a, b, x):
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def _ssa(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _bump(t, t0, rise, fall):
    """0 before t0, rising to 1 over `rise`, then dying away over `fall`."""
    if t < t0:
        return 0.0
    if t < t0 + rise:
        return _ss(t0, t0 + rise, t)
    return math.exp(-(t - t0 - rise) / fall)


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


class Song:
    """The music's loudness and onsets (engine/analyze.py) for the engine's own world reactions."""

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
        self.ridge = np.full(2048, 0.006, dtype="f4")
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
FADE = Track([(0, 0.0), (0.6, 1.0), (TOTAL, 1.0)])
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

# The words: shown at the sung moment, at least 4 s readable, upper middle, above the people. No arch.
OFF = dict(form=1e9, hold=1e9, star=1e9)
PHRASES = [
    dict(label="Greeting", lines=["“How are you?”"], size=176, **OFF),
    dict(label="Gratitude", lines=["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"], size=118, **OFF),
    dict(label="Apology", lines=["“I’m sorry.", "It must have been hard on you.”"], size=112,
         form=T["sorry"] - 0.6, hold=T["sorry"] + 7.2, star=-100.0, arrive=T["sorry"] + 9.0, color=APOLOGY,
         glow="#fff0c2"),
    dict(label="Inclusiveness", lines=["“It’s okay. I understand.”"], size=128,
         form=T["embrace"] - 0.6, hold=T["embrace"] + 6.4, star=-100.0, arrive=T["embrace"] + 8.2,
         color=INCLUSIVE, glow="#dcf5d2"),
    dict(label="Concession", lines=["“Please, after you.”"], size=164, **OFF),
    dict(label="Respect", lines=["“I’d love to hear more", "about your thoughts.”"], size=128, **OFF),
    dict(label="Encouragement", lines=["“I’ll pray (or root) for you.", "Everything will go well.”"], size=118, **OFF),
    dict(label="Consideration", lines=["“Can I give you a hand", "with anything?”"], size=128, **OFF),
    dict(label="Compliment", lines=["“You’re amazing.", "You’re doing great!”"], size=140, **OFF),
]
FORM_DUR = 2.0
NINTH = 1e9
TITLE_HIT = 1e9
TITLE = dict(label="Healing Concert", lines=["The Words of Mother’s Love"], size=150, **OFF)
FRAGMENTS = []
TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)

CREDIT = dict(song="I’m Sorry, Please Forgive Me", concert="The Words of Mother’s Love Healing Concert",
              t_in=0.3, t_full=1.8, t_move=T["card_move"], t_rest=T["card_rest"], scale=0.34, alpha_rest=0.62,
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


WAVES = []

# ------------------------------------------------------------------------------------ the place (3D)
# We stand inside at a window. The glass is 1.2 m in front of the lens. Beyond it, a wet courtyard (the
# engine's mirror water reads as rain-soaked paving), two street lamps, the sisters about 7.5 m away, people
# further back, the far city lights at 25 to 70 m, the sky.
EYE = np.array([0.0, 1.45, 4.0])
PITCH = math.radians(3.0)
FWD = np.array([0.0, math.sin(PITCH), -math.cos(PITCH)])
RIGHT = np.array([1.0, 0.0, 0.0])
UP = np.array([0.0, math.cos(PITCH), math.sin(PITCH)])
PANE_D = 1.2
FOV = 40.0
VIEW_H = 2.0 * PANE_D * math.tan(math.radians(FOV / 2.0))
VIEW_W = VIEW_H * ASPECT

SIS = np.array([0.0, 0.0, -3.5])      # the sisters' place on the ground
SIS_D = float(np.linalg.norm(SIS + np.array([0, 1.0, 0]) - EYE))
LAMPS = [dict(x=-3.1, z=-2.6, h=3.2), dict(x=3.6, z=-6.5, h=3.2)]
DOOR = np.array([0.0, 1.2, -9.5])     # the doorway that opens behind them on "opened her heart"
GLOW_C = np.array([0.0, 2.0, -70.0])  # the radiance on the horizon (Mother's love, only light)


def pane(x, y, lift=0.0, t=None):
    """Points on the glass from picture coordinates x, y (0..1 from the left and the bottom). The glass moves
    with the lens (it is the window we look through)."""
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    e, f, r, u = _cam_basis(t)
    c = e + f * PANE_D
    p = c[None, :] + r[None, :] * ((x - 0.5) * VIEW_W)[:, None] + u[None, :] * ((y - 0.5) * VIEW_H)[:, None]
    return p - f[None, :] * lift


_BASIS = {}


def _cam_basis(t):
    if t is None:
        return EYE, FWD, RIGHT, UP
    k = round(float(t), 4)
    b = _BASIS.get(k)
    if b is None:
        x = CAMERA.raw(float(t))
        pos, tgt = x[0:3].copy(), x[3:6].copy()
        f = tgt - pos
        f /= np.linalg.norm(f)
        r = np.cross(f, np.array([0.0, 1.0, 0.0]))
        r /= np.linalg.norm(r)
        u = np.cross(r, f)
        b = (pos, f, r, u)
        if len(_BASIS) > 64:
            _BASIS.clear()
        _BASIS[k] = b
    return b


def behind(x, y, d, t=None):
    """A point d metres from the lens that the picture shows at x, y (0..1)."""
    e, f, r, u = _cam_basis(t)
    x, y, d = np.asarray(x, np.float64), np.asarray(y, np.float64), np.asarray(d, np.float64)
    k = d / PANE_D
    return e[None, :] + (f[None, :] * PANE_D + r[None, :] * ((x - 0.5) * VIEW_W)[:, None]
                         + u[None, :] * ((y - 0.5) * VIEW_H)[:, None]) * k[:, None]


# ---- the camera: per section its own slow move; focus on the glass or on the people
GLASS_F, PEOPLE_F = PANE_D, SIS_D
_TGT = np.array([0.0, 1.2, -3.5])
SHOTS = [
    # (t0, t1, start pos, end pos, look at, focus, aperture)
    (0.0, 27.6, (0.35, 1.48, 4.2), (0.15, 1.46, 4.0), (0.0, 1.62, -3.5), GLASS_F, 0.10),
    (27.6, 50.8, (0.15, 1.46, 4.0), (-0.10, 1.40, 3.6), (0.0, 1.25, -3.5), PEOPLE_F, 0.05),
    (50.8, 75.4, (-0.10, 1.40, 3.6), (0.12, 1.38, 3.2), (0.0, 1.20, -3.5), PEOPLE_F, 0.05),
    (75.4, 101.5, (0.12, 1.38, 3.2), (0.0, 1.30, 2.6), (0.0, 1.55, -3.5), PEOPLE_F, 0.06),
    (101.5, 127.7, (0.0, 1.30, 2.6), (-0.45, 1.40, 3.0), (0.0, 1.30, -3.5), GLASS_F, 0.08),
    (127.7, 153.7, (-0.45, 1.40, 3.0), (0.40, 1.50, 3.6), (0.0, 1.35, -5.0), 9.0, 0.035),
    (153.7, 180.0, (0.40, 1.50, 3.6), (0.0, 1.62, 3.9), (0.0, 1.75, -6.0), 9.0, 0.035),
    (180.0, 202.0, (0.0, 1.62, 3.9), (0.0, 1.55, 4.1), (0.0, 1.55, -4.5), GLASS_F, 0.07),
    (202.0, TOTAL + 1.0, (0.0, 1.55, 4.1), (0.0, 1.50, 4.0), (0.0, 1.50, -4.0), GLASS_F, 0.07),
]


CAMERA = Rig([
    dolly(p0, p1, a, b, look=lk, fov=FOV, focus=f, aperture=ap, ease="smooth")
    for (a, b, p0, p1, lk, f, ap) in SHOTS
], blend=2.2, handheld=0.0)


# ---- the story's timing helpers
def rain_level(t):
    """How hard it rains: cold rain building through the intro (with the strings), heaviest at "I'm sorry",
    easing as she is forgiven, stopping at the chorus; a warm shower in the interlude; dry after."""
    R = RX()
    swell = 0.25 * R.env("strings_mid", t) + 0.15 * R.env("strings_high", t)
    cold = 0.45 + 0.30 * _ss(4.0, 24.0, t) + 0.15 * _ss(T["sorry"] - 3.0, T["sorry"], t) + swell
    cold *= 1.0 - 0.35 * _ss(T["thank"], T["embrace"], t)
    cold *= 1.0 - _ss(T["hands2"], T["chorus1"] + 1.0, t)
    return max(cold, 0.0)


CLEAR0, CLEAR1 = T["humbled2"], T["chorus1"] + 3.0
CLEAR_C = (0.5, 0.35)


def clear_amount(x, y, t):
    u = (t - CLEAR0) / (CLEAR1 - CLEAR0)
    r = np.hypot((x - CLEAR_C[0]) * ASPECT, y - CLEAR_C[1])
    return _ssa((u * 2.6 - r) / 0.4)


def warmth(t):
    """0 the cold night; 0.35 after the apology; 1 forgiven and warm."""
    return 0.25 * _ss(T["sorry"], T["humbled"] + 2.0, t) + 0.15 * _ss(T["heart_open"], T["verse1b"], t) \
        + 0.6 * _ss(CLEAR0, CLEAR1, t)


def dawn(t):
    return _ss(T["chorus2"] - 3.0, T["chorus2"] + 10.0, t)


def climax(t):
    """The big moments, 0..1: the first warm heart (chorus 1), the second (chorus 2), "one in your love"."""
    return max(_bump(t, T["loud1"] - 0.3, 0.5, 3.5), _bump(t, T["warm2"] - 0.2, 0.4, 4.0),
               _bump(t, T["one"], 0.35, 3.5), 0.8 * _bump(t, T["one2"], 0.35, 3.0))


def level(t):
    """How much light the warm world has, following the measured loudness (slow) and the climaxes."""
    R = RX()
    w = warmth(t)
    if t > MUSIC_END:
        return 0.75 * w
    return w * (0.45 + 0.75 * R.env("loud_slow", t)) + 0.35 * climax(t)


def _drop(pos, r, col, alpha, glint, seed):
    out = [dict(pos=pos, size=(r * 2.0).astype(np.float32), color=col, alpha=(alpha * 0.45).astype(np.float32),
                kind="disc", seed=seed, twinkle=0.0, reflect=False)]
    g = pos + RIGHT[None, :] * (-0.35 * r)[:, None] + UP[None, :] * (0.35 * r)[:, None]
    gc = col * 0.6 + 0.5
    out.append(dict(pos=g.astype(np.float32), size=(r * 0.45).astype(np.float32), color=gc,
                    alpha=(alpha * glint).astype(np.float32), kind="soft", seed=seed, twinkle=0.3, reflect=False))
    return out


def _ring_pts(c, r, n=48, y=0.02):
    a = np.linspace(0, math.tau, n, endpoint=False)
    return np.stack([c[0] + r * np.cos(a), np.full(n, y), c[2] + r * np.sin(a)], axis=1)


# ===================================================================================== the glass (near)
class Window:
    """The glass. Every piano note drops a bead; strings make runners; snare hits glint beads; the glass clears
    from the middle as the sisters are reconciled; the interlude's golden shower; the verse 2 joining drops and
    their small hearts; the final heart."""

    def __init__(self, seed=404):
        rng = np.random.default_rng(seed)
        R = RX()
        # beads: a bed already on the glass plus one for every piano and guitar note while it rains
        pre = 900
        notes = np.concatenate([R.hits("piano", 0, CLEAR1)[:, 0], R.hits("guitar", 0, CLEAR1)[:, 0],
                                R.hits("strings_high", 0, CLEAR1)[:, 0]])
        notes = np.sort(notes)
        # strong rain moments get extra beads in clusters around each note
        extra = []
        for tn in notes:
            k = int(1 + 2.5 * rain_level(tn))
            extra.extend([tn + 0.03 * j for j in range(k)])
        self.note_t = np.array(extra)
        nb = pre + len(self.note_t)
        self.bx, self.by = rng.random(nb), rng.random(nb)
        self.bt = np.concatenate([np.full(pre, -1.0), self.note_t])
        self.bs = 0.0012 + 0.0060 * rng.random(nb) ** 2.6
        self.bs[pre:] = 0.0028 + 0.0050 * rng.random(nb - pre) ** 1.5      # the note beads read clearly
        self.bseed = rng.random(nb).astype(np.float32)
        self.bdry = T["verse2"] + 18.0 * rng.random(nb)
        nf = 6000
        self.fx, self.fy = rng.random(nf), rng.random(nf)
        self.fseed = rng.random(nf).astype(np.float32)
        # runners: released on the strings' swells and on the downbeats while it rains
        rt = np.concatenate([R.hits("strings_mid", 0, CLEAR1)[:, 0], R.hits("strings_low", 0, CLEAR1)[:, 0],
                             R.downbeats[R.downbeats < CLEAR1]])
        rt = np.sort(np.concatenate([rt, rng.uniform(-14.0, 0.0, 26)]))
        self.r = self._runners(rng, len(rt), rt)
        # the snare and cymbal glints (which bead flashes)
        self.glint_t = np.concatenate([R.hits("snare")[:, 0], R.hits("cymbal")[:, 0], R.hits("kick")[:, 0]])
        self.glint_s = np.concatenate([R.hits("snare")[:, 1], R.hits("cymbal")[:, 1], R.hits("kick")[:, 1]])
        self.glint_i = rng.integers(0, nb, len(self.glint_t))
        # the interlude's golden shower: a bead on every piano note, a runner on every string swell; these drops
        # stay on the glass and become the final heart
        nh = 600
        hp = heart_points(nh)
        self.HC, self.HF = (0.5, 0.47), 0.62
        self.h_tx = self.HC[0] + hp[:, 0] * self.HF * H / W
        self.h_ty = self.HC[1] + hp[:, 1] * self.HF
        self.h_order = np.arange(nh) / nh
        ph = R.hits("piano", T["interlude"], T["verse2"])[:, 0]
        ph = np.concatenate([ph, R.hits("strings_high", T["interlude"], T["verse2"])[:, 0]])
        ph = np.sort(ph)
        take = np.resize(ph, nh) if len(ph) else np.linspace(T["interlude"], T["verse2"], nh)
        take = np.sort(take + 0.02 * (np.arange(nh) // max(len(ph), 1)))
        rng.shuffle(take)
        self.h_bt = take
        self.h_sx, self.h_sy = 0.04 + 0.92 * rng.random(nh), 0.06 + 0.88 * rng.random(nh)
        # the final gathering: each drop slides to the heart on its own downbeat, all by "one"
        dbs = R.downbeats[(R.downbeats > T["unity"] - 4.0) & (R.downbeats < T["one"] - 0.6)]
        dbs = dbs if len(dbs) else np.linspace(T["unity"], T["one"] - 1.0, 6)
        self.h_go = dbs[np.minimum((self.h_order * len(dbs)).astype(int), len(dbs) - 1)] + 0.25 * rng.random(nh)
        self.h_dur = 1.4 + 0.6 * rng.random(nh)
        self.h_r = 0.0016 + 0.0016 * rng.random(nh)
        self.h_seed = rng.random(nh).astype(np.float32)
        self.h_col = np.stack([lin(NINE[int(o * 9) % 9]) for o in self.h_order])
        wt = np.concatenate([R.hits("strings_mid", T["interlude"], T["verse2"] - 2)[:, 0],
                             R.hits("strings_low", T["interlude"], T["verse2"] - 2)[:, 0]])
        self.w = self._runners(rng, len(wt), np.sort(wt))
        # verse 2: pairs of drops join on the downbeats and on the sung phrases, each leaving a small heart
        db = R.downbeats[(R.downbeats > T["verse2"] + 0.5) & (R.downbeats < T["chorus2"] - 0.5)]
        ph2 = PHRASE_STARTS[(PHRASE_STARTS > T["verse2"]) & (PHRASE_STARTS < T["chorus2"])]
        times = np.sort(np.concatenate([db, ph2, db + 0.5 * float(np.median(np.diff(db))) if len(db) > 1 else db]))
        times = times[(times > T["verse2"] + 0.5) & (times < T["chorus2"] - 0.5)]
        nk = len(times)
        self.k_t = times
        ang = rng.random(nk) * math.tau
        cx = np.clip(0.10 + 0.80 * rng.random(nk), 0.08, 0.92)
        cy = np.clip(0.50 + 0.42 * rng.random(nk), 0.48, 0.90)
        keep = ~((cx < 0.34) & (cy > 0.76))
        cx = np.where(keep, cx, cx + 0.4)
        self.k_c = np.stack([cx, cy], axis=1)
        d = 0.05 + 0.05 * rng.random(nk)
        self.k_a = self.k_c + np.stack([np.cos(ang) * d * H / W, np.abs(np.sin(ang)) * d + 0.03], axis=1)
        self.k_b = self.k_c + np.stack([-np.cos(ang) * d * H / W, np.abs(np.cos(ang)) * d + 0.03], axis=1)
        self.k_col = np.stack([lin(NINE[i % 9]) for i in range(nk)])
        self.k_dest = np.stack([np.interp((np.arange(nk) + 0.5) / max(nk, 1), self.h_order, self.h_tx),
                                np.interp((np.arange(nk) + 0.5) / max(nk, 1), self.h_order, self.h_ty)], axis=1)
        self.k_go = self.h_go[np.minimum((np.arange(nk) / max(nk, 1) * nh).astype(int), nh - 1)]
        # the joining drops ("held her hands", "she held my hands")
        self.joins = [
            dict(a=(0.22, 0.86), b=(0.78, 0.86), meet=(0.5, 0.70), t0=T["hands"] - 2.0, t1=T["hands"],
                 down=(0.5, 0.52), t2=T["humbled"] + 0.3, col=APOLOGY),
            dict(a=(0.22, 0.80), b=(0.78, 0.80), meet=(0.5, 0.66), t0=T["hands2"] - 2.0, t1=T["hands2"],
                 down=(0.5, 0.50), t2=T["humbled2"] + 0.3, col=PINK),
        ]

    @staticmethod
    def _runners(rng, n, rt):
        return dict(x=0.03 + 0.94 * rng.random(n), y=0.55 + 0.5 * rng.random(n), t=rt, v=0.04 + 0.06 * rng.random(n),
                    ph=rng.random(n) * 6.28, sz=0.0045 + 0.0035 * rng.random(n), wob=rng.random(n) * 6.28,
                    seed=rng.random(n).astype(np.float32))

    def _rain(self, t, cool):
        R = RX()
        out = []
        cf = clear_amount(self.fx, self.fy, t)
        breath = 0.6 + 0.4 * R.env("strings_mid", t)
        fa = 0.032 * (1.0 - cf) * breath * (0.6 + 0.4 * min(rain_level(t) + 0.2, 1.0))
        k = fa > 0.002
        if k.any():
            out.append(dict(pos=pane(self.fx[k], self.fy[k], 0.001, t).astype(np.float32), size=0.0014,
                            color=cool * 0.8, alpha=fa[k].astype(np.float32), kind="soft", seed=self.fseed[k],
                            reflect=False))
        age = t - self.bt
        on = age >= 0.0
        cb = clear_amount(self.bx, self.by, t)
        big = self.bs > 0.0042
        stay = np.where(big, 0.55, 0.0) * (1.0 - np.clip((t - self.bdry) / 6.0, 0.0, 1.0))
        a = np.where(on, 1.0 - cb * (1.0 - stay), 0.0) * (0.30 + 0.12 * np.clip(age / 0.15, 0, 1)) \
            * (0.5 + 0.5 * np.clip(self.bs / 0.004, 0, 1))
        # snare, cymbal and kick hits make beads flash (each hit its own bead)
        gl = np.zeros(len(self.bx))
        rec = (t - self.glint_t >= 0) & (t - self.glint_t < 0.5)
        if rec.any():
            np.maximum.at(gl, self.glint_i[rec], self.glint_s[rec] * np.exp(-(t - self.glint_t[rec]) / 0.16))
        k = a > 0.01
        if k.any():
            pos = pane(self.bx[k], self.by[k], 0.002, t).astype(np.float32)
            out.extend(_drop(pos, self.bs[k], cool, a[k], 1.4 + 3.0 * gl[k], self.bseed[k]))
            fresh = k & (age < 0.3) & (self.bt > 0)
            flash = k & (gl > 0.05)
            sel = fresh | flash
            if sel.any():
                fa_ = np.maximum(np.where(fresh, 1 - np.clip(age / 0.3, 0, 1), 0.0), gl)[sel]
                out.append(dict(pos=pane(self.bx[sel], self.by[sel], 0.002, t).astype(np.float32), size=0.007,
                                color=cool * 0.6 + 0.5, alpha=fa_.astype(np.float32), emit=1.3,
                                kind="spark", twinkle=0.4, seed=self.bseed[sel], reflect=False))
        out.extend(self._run(self.r, t, cool * 1.2, lambda x, y: 1.0 - clear_amount(x, y, t)))
        return out

    def _run(self, Rn, t, col, alpha_fn):
        out = []
        u = t - Rn["t"]
        run = (u > 0.0) & (u < 30.0)
        if not run.any():
            return out
        uu = u[run]
        dy = Rn["v"][run] * (uu - 0.55 * np.sin(uu * 2.2 + Rn["ph"][run]) / 2.2 + 0.55 * np.sin(Rn["ph"][run]) / 2.2)
        y = Rn["y"][run] - dy
        x = Rn["x"][run] + 0.006 * np.sin(y * 31.0 + Rn["wob"][run])
        al = np.asarray(alpha_fn(x, y) * (y > -0.05) * np.clip(uu / 0.3, 0.0, 1.0), np.float64)
        if (al > 0.01).any():
            pos = pane(x, y, 0.003, t).astype(np.float32)
            out.extend(_drop(pos, Rn["sz"][run], col, al, 1.2, Rn["seed"][run]))
            top = np.minimum(Rn["y"][run], y + 0.16)
            p2 = pane(Rn["x"][run] + 0.006 * np.sin(top * 31.0 + Rn["wob"][run]), top, 0.003, t)
            out.append(dict(pos=pos, pos2=p2.astype(np.float32), size=(Rn["sz"][run] * 0.9).astype(np.float32),
                            color=col * 0.5, alpha=(al * 0.22).astype(np.float32),
                            alpha2=np.zeros(len(x), np.float32), kind="ribbon", reflect=False))
        return out

    def _joins(self, t):
        out = []
        for j in self.joins:
            if not (j["t0"] <= t <= j["t2"] + 1.0):
                continue
            col = lin(j["col"]) * 0.7 + 0.3
            u = _ss(j["t0"], j["t1"], t)
            if t < j["t1"]:
                xs = np.array([s[0] + (j["meet"][0] - s[0]) * u for s in (j["a"], j["b"])])
                ys = np.array([s[1] + (j["meet"][1] - s[1]) * u + 0.01 * math.sin(math.pi * u) for s in (j["a"], j["b"])])
                pos = pane(xs, ys, 0.003, t).astype(np.float32)
                out.extend(_drop(pos, np.full(2, 0.0105), col, np.full(2, 0.9), 1.4, np.array([0.3, 0.7], np.float32)))
                tail = pane(np.array([j["a"][0], j["b"][0]]) * 0.6 + xs * 0.4,
                            np.array([j["a"][1], j["b"][1]]) * 0.6 + ys * 0.4, 0.003, t)
                out.append(dict(pos=pos, pos2=tail.astype(np.float32), size=np.full(2, 0.009, np.float32),
                                color=col * 0.5, alpha=np.full(2, 0.25, np.float32), alpha2=np.zeros(2, np.float32),
                                kind="ribbon", reflect=False))
            else:
                v = _ss(j["t1"] + 0.3, j["t2"], t)
                x = j["meet"][0] + (j["down"][0] - j["meet"][0]) * v
                y = j["meet"][1] + (j["down"][1] - j["meet"][1]) * v
                fade = 1.0 - _ss(j["t2"], j["t2"] + 0.8, t)
                pos = pane(np.array([x]), np.array([y]), 0.003, t).astype(np.float32)
                out.extend(_drop(pos, np.array([0.014]), col, np.array([0.95 * fade]), 1.5, np.array([0.5], np.float32)))
                flash = math.exp(-(t - j["t1"]) / 0.6)
                out.append(dict(pos=pos, size=0.06, color=col, alpha=np.array([0.4 * flash + 0.08 * fade], np.float32),
                                kind="soft", reflect=False))
        return out

    def _heart(self, t):
        R = RX()
        out = []
        age = t - self.h_bt
        on = age >= 0.0
        if not on.any():
            return out
        u = np.clip((t - self.h_go) / self.h_dur, 0.0, 1.0)
        e = u * u * (3.0 - 2.0 * u)
        x = self.h_sx * (1 - e) + self.h_tx * e + np.sin(math.pi * e) * 0.01 * np.sin(self.h_seed * 13.0)
        y = self.h_sy * (1 - e) + self.h_ty * e
        warm = lin("#ffd6a8")
        lit = _ssa((u - 0.6) / 0.4)
        nine = max(_ss(T["one"] - 0.3, T["one"] + 1.6, t), 0.0)
        wave = _ssa((nine * 1.3 - self.h_order) / 0.3)
        col = warm[None, :] * (1 - wave[:, None]) + self.h_col * 1.1 * wave[:, None]
        shimmer = R.env("strings_high", t)
        boost = 0.35 * R.downbeat(t) * min(level(t), 1.2) + 0.25 * R.beat(t) * lit.mean() + 0.8 * climax(t) \
            * (t > T["one"] - 0.5)
        calm = 1.0 - 0.25 * _ss(T["last_chord"], MUSIC_END + 1.0, t)
        dry = 1.0 - 0.7 * _ss(T["verse2"] + 6.0, T["verse2"] + 16.0, t) * (1.0 - lit)   # the shower drops dry
        al = (0.30 + 0.45 * lit * (1 + boost)) * calm * np.clip(age / 0.2, 0.0, 1.0) * dry \
            * (1.0 + 0.6 * shimmer * (self.h_seed > 0.6))
        r = self.h_r * (1.0 + 0.5 * lit)
        pos = pane(x[on], y[on], 0.0025, t).astype(np.float32)
        out.extend(_drop(pos, r[on], col[on], al[on], 1.1 + 0.6 * lit[on] + 1.5 * shimmer, self.h_seed[on]))
        fresh = on & (age < 0.35)
        if fresh.any():
            out.append(dict(pos=pane(x[fresh], y[fresh], 0.0025, t).astype(np.float32), size=0.008,
                            color=lin("#ffe0a8"), alpha=(1 - age[fresh] / 0.35).astype(np.float32), emit=1.4,
                            kind="spark", twinkle=0.5, seed=self.h_seed[fresh], reflect=False))
        k = on & (lit > 0.2)
        if k.any():
            out.append(dict(pos=pane(x[k], y[k], 0.0025, t).astype(np.float32), size=(r[k] * 3.4).astype(np.float32),
                            color=(col[k] * 1.1).astype(np.float32),
                            alpha=(al[k] * 0.6 * lit[k]).astype(np.float32), kind="soft", seed=self.h_seed[k],
                            twinkle=0.2, reflect=False))
        mv = on & (u > 0.0) & (u < 1.0)
        if mv.any():
            u0 = np.clip(u - 0.2, 0.0, 1.0)
            e0 = u0 * u0 * (3.0 - 2.0 * u0)
            x0 = self.h_sx * (1 - e0) + self.h_tx * e0
            y0 = self.h_sy * (1 - e0) + self.h_ty * e0
            out.append(dict(pos=pane(x[mv], y[mv], 0.0025, t).astype(np.float32),
                            pos2=pane(x0[mv], y0[mv], 0.0025, t).astype(np.float32), size=0.0024,
                            color=(col[mv] * 0.6).astype(np.float32), alpha=np.full(int(mv.sum()), 0.18, np.float32),
                            alpha2=np.zeros(int(mv.sum()), np.float32), kind="ribbon", reflect=False))
        gl = (lit > 0.95) & ((self.h_seed < 0.06) | (self.h_seed > 1.0 - 0.25 * R.hit("strings_high", t)))
        if gl.any():
            out.append(dict(pos=pane(x[gl], y[gl], 0.0025, t).astype(np.float32), size=0.006,
                            color=(col[gl] * 0.4 + 0.6).astype(np.float32),
                            alpha=np.full(int(gl.sum()), 0.7 * calm, np.float32) * (1 + boost), emit=1.4,
                            kind="spark", twinkle=1.0, seed=self.h_seed[gl], reflect=False))
        return out

    def _small_hearts(self, t):
        if len(self.k_t) == 0 or t < self.k_t[0] - 1.6:
            return []
        out = []
        t1 = self.k_t
        u = np.clip((t - (t1 - 1.2)) / 1.2, 0.0, 1.0)
        e = u * u * (3.0 - 2.0 * u)
        coming = (u > 0.0) & (u < 1.0)
        if coming.any():
            a = self.k_a[coming] * (1 - e[coming, None]) + self.k_c[coming] * e[coming, None]
            b = self.k_b[coming] * (1 - e[coming, None]) + self.k_c[coming] * e[coming, None]
            xy = np.concatenate([a, b])
            pos = pane(xy[:, 0], xy[:, 1], 0.003, t).astype(np.float32)
            col = np.concatenate([self.k_col[coming], self.k_col[coming]]) * 0.5 + 0.35
            out.extend(_drop(pos, np.full(len(xy), 0.0055), col, np.full(len(xy), 0.7), 1.3,
                             np.linspace(0.1, 0.9, len(xy)).astype(np.float32)))
        born = t >= t1
        if born.any():
            v = np.clip((t - self.k_go) / 2.0, 0.0, 1.0)
            ev = v * v * (3.0 - 2.0 * v)
            c = (self.k_c * (1 - ev[:, None]) + self.k_dest * ev[:, None])[born]
            age = (t - t1)[born]
            flash = np.exp(-age / 0.5)
            beat = RX().beat(t)
            sizes = (0.017 + 0.012 * flash + 0.004 * beat) * (1.0 - 0.45 * ev[born])
            gone = 1.0 - _ss(T["one"], T["one"] + 3.0, t)
            al = (0.55 + 0.4 * flash) * np.clip(age / 0.15, 0, 1) * gone
            if gone > 0.0:
                pos = pane(c[:, 0], c[:, 1], 0.0035, t).astype(np.float32)
                rot = np.stack([0.15 * np.sin(t * 0.8 + np.arange(len(c))), np.zeros(len(c))], axis=1).astype(np.float32)
                out.append(dict(pos=pos, size=sizes.astype(np.float32), color=(self.k_col[born] * 1.2).astype(np.float32),
                                alpha=al.astype(np.float32), kind="heart", rot=rot, reflect=False,
                                seed=np.linspace(0, 1, len(c)).astype(np.float32)))
                out.append(dict(pos=pos, size=(sizes * 3.0).astype(np.float32),
                                color=(self.k_col[born] * 0.8).astype(np.float32),
                                alpha=(al * (0.12 + 0.4 * flash)).astype(np.float32), kind="soft", reflect=False))
        return out

    def sample(self, t):
        w = min(warmth(t), 1.0)
        cool = lin("#9fb6e6") * (1 - w) + lin("#ffd2c0") * w
        out = []
        if t < T["verse2"] + 26.0:
            out.extend(self._rain(t, cool))
        if T["interlude"] - 1.0 < t < T["verse2"] + 30.0:
            out.extend(self._run(self.w, t, lin("#ffcf9a") * 1.1, lambda x, y: 0.9))
        out.extend(self._joins(t))
        out.extend(self._heart(t))
        out.extend(self._small_hearts(t))
        return out


# ===================================================================================== the courtyard (middle)
class Courtyard:
    """The street lamps (their halos breathe with the middle strings, flicker on the cymbals), the open doorway,
    the rings on the wet paving (every bass note and low boom at the sisters' feet; rain rings on the piano
    notes while it rains), the fireflies of the guitar notes, the heart that blooms at the climaxes, the path of
    light to the horizon, the lanterns released on every sung phrase in the choruses, and the rings that run
    out on "proclaim"."""

    def __init__(self, seed=91):
        rng = np.random.default_rng(seed)
        R = RX()
        self.rng = rng
        # rain rings on the paving: one per piano/guitar note while it rains, somewhere in the courtyard
        rt = np.concatenate([R.hits("piano", 0, CLEAR1)[:, 0], R.hits("guitar", 0, CLEAR1)[:, 0]])
        self.rr_t = np.sort(rt)
        n = len(self.rr_t)
        self.rr_p = np.stack([rng.uniform(-5.5, 5.5, n), np.zeros(n), rng.uniform(-11.0, -0.5, n)], axis=1)
        # warm rings at the sisters' feet: the bass notes and the low booms
        b = np.concatenate([R.hits("bass")[:, :2], R.hits("boom")[:, :2], R.hits("kick")[:, :2]])
        b = b[np.argsort(b[:, 0])]
        self.br = b
        # the fireflies: the guitar notes once it is warm
        g = R.hits("guitar", T["verse1b"], MUSIC_END)
        self.ff_t = g[:, 0]
        nf = len(self.ff_t)
        self.ff_p = np.stack([rng.uniform(-2.4, 2.4, nf), rng.uniform(0.1, 0.9, nf), rng.uniform(-5.5, -1.5, nf)], 1)
        self.ff_v = np.stack([rng.uniform(-0.12, 0.12, nf), rng.uniform(0.18, 0.4, nf), rng.uniform(-0.1, 0.1, nf)], 1)
        self.ff_c = np.stack([lin(NINE[i % 9]) * 0.6 + 0.4 for i in range(nf)]) if nf else np.zeros((0, 3))
        # lanterns: every sung phrase and downbeat of the choruses and the final, more in chorus 2
        lt = []
        for a, b2, per in ((T["chorus1"] + 1.0, T["interlude"], 4), (T["chorus2"], T["final"], 7),
                           (T["final"], T["last_chord"], 6)):
            dbs = R.downbeats[(R.downbeats >= a) & (R.downbeats < b2)]
            for tt in dbs:
                lt.extend([tt + 0.04 * j for j in range(per)])
            ph = PHRASE_STARTS[(PHRASE_STARTS >= a) & (PHRASE_STARTS < b2)]
            for tt in ph:
                lt.extend([tt + 0.03 * j for j in range(per * 2)])
        lt.extend(list(np.arange(MUSIC_END, TOTAL, 0.7)))      # slow ones in the hold
        self.l_t = np.array(sorted(lt))
        nl = len(self.l_t)
        a = rng.random(nl) * math.tau
        rr = 0.3 + 3.5 * rng.random(nl) ** 0.7
        self.l_p0 = np.stack([SIS[0] + rr * np.cos(a), 0.2 + 0.6 * rng.random(nl), SIS[2] + rr * np.sin(a) * 0.8 - 1.0], 1)
        self.l_v = np.stack([rng.normal(0, 0.05, nl), 0.35 + 0.35 * rng.random(nl), -0.25 - 0.4 * rng.random(nl)], 1)
        self.l_c = np.stack([lin(NINE[i % 9]) * 0.35 + lin("#ffd9a0") * 0.65 for i in range(nl)])
        self.l_seed = rng.random(nl).astype(np.float32)
        # the proclaim rings: low hits from "proclaim" to the final
        pr = np.concatenate([R.hits("boom", T["proclaim"] - 0.3, T["final"] + 6)[:, 0],
                             R.hits("kick", T["proclaim"] - 0.3, T["final"] + 6)[:, 0],
                             R.downbeats[(R.downbeats >= T["proclaim"] - 0.3) & (R.downbeats < T["final"] + 6)]])
        self.pr_t = np.unique(np.round(np.sort(pr), 2))

    def _lamps(self, t):
        R = RX()
        out = []
        w = min(warmth(t), 1.0)
        flick = R.hit("cymbal", t) * (1 - w)
        for k, L in enumerate(LAMPS):
            p = np.array([[L["x"], L["h"], L["z"]]])
            base = lin("#9fb4ff") * (1 - w) + lin("#ffcf96") * w if k == 1 else lin("#ffcf96")
            on = 1.0 if k == 0 else 0.55 + 0.45 * w
            br = on * (0.55 + 0.35 * R.env("strings_mid", t) + 0.25 * R.beat(t) * w + 0.6 * flick
                       + 0.4 * climax(t))
            out.append(dict(pos=p.astype(np.float32), size=0.11, color=base * 2.2, alpha=np.array([min(br, 1.4)], np.float32),
                            emit=2.0, kind="spark", twinkle=0.0, reflect=True))
            out.append(dict(pos=p.astype(np.float32), size=1.3 + 0.5 * R.env("strings_low", t), color=base * 0.5,
                            alpha=np.array([0.22 * br], np.float32), kind="soft", reflect=True))
            # the pole: a thin line of points
            ys = np.linspace(0.0, L["h"] - 0.1, 26)
            pole = np.stack([np.full(26, L["x"]), ys, np.full(26, L["z"])], 1)
            out.append(dict(pos=pole.astype(np.float32), size=0.035, color=base * 0.25,
                            alpha=np.full(26, 0.35, np.float32), kind="soft", reflect=True))
            # the cone of rain falling through its light (while it rains)
            rl = rain_level(t)
            if rl > 0.02:
                m = 140
                s = (np.arange(m) * 0.6180339 + k * 0.3) % 1.0
                yy = L["h"] - ((t * 5.5 + s * 9.0) % L["h"])
                ang = s * 97.0
                rad = 0.15 + (L["h"] - yy) * 0.35 * ((s * 13.0) % 1.0)
                pts = np.stack([L["x"] + rad * np.cos(ang), yy, L["z"] + rad * np.sin(ang)], 1)
                pts2 = pts + np.array([0.0, 0.22, 0.0])
                out.append(dict(pos=pts.astype(np.float32), pos2=pts2.astype(np.float32), size=0.012,
                                color=base * 0.9, alpha=np.full(m, 0.45 * min(rl, 1.0) * br, np.float32),
                                alpha2=np.zeros(m, np.float32), kind="ribbon", reflect=False))
        return out

    def _door(self, t):
        R = RX()
        o = _ss(T["heart_open"] - 0.4, T["heart_open"] + 3.0, t)
        if o <= 0.0:
            return []
        w = 1.2 * o
        hgt = 2.3 * o ** 0.6
        nx, ny = 26, 40
        gx, gy = np.meshgrid(np.linspace(-0.5, 0.5, nx), np.linspace(0, 1, ny))
        pts = np.stack([DOOR[0] + gx.ravel() * w, gy.ravel() * hgt, np.full(nx * ny, DOOR[2])], 1)
        br = (0.18 + 0.10 * R.env("piano", t) + 0.08 * R.vocal(t) + 0.25 * climax(t)) * (1.0 - 0.5 * dawn(t))
        col = lin("#ffcf9e")
        out = [dict(pos=pts.astype(np.float32), size=0.09, color=col * 1.3, alpha=np.full(len(pts), br, np.float32),
                    kind="soft", reflect=True)]
        out.append(dict(pos=(DOOR + np.array([0, 0.2, 0.5]))[None, :].astype(np.float32), size=4.0 * o, color=col * 0.5,
                        alpha=np.array([0.20 * o + 0.1 * climax(t)], np.float32), kind="soft", reflect=True))
        return out

    def _rings(self, t):
        R = RX()
        out = []
        rl_rain = rain_level(t)
        # rain rings
        age = t - self.rr_t
        k = (age >= 0) & (age < 1.1)
        if k.any() and rl_rain > 0.02:
            pts, al = [], []
            for p, a in zip(self.rr_p[k], age[k]):
                pts.append(_ring_pts(p, 0.05 + 0.55 * a, 24))
                al.append(np.full(24, 0.35 * (1 - a / 1.1) * min(rl_rain + 0.3, 1.0)))
            out.append(dict(pos=np.concatenate(pts).astype(np.float32), size=0.03, color=lin("#b8c8f0") * 0.8,
                            alpha=np.concatenate(al).astype(np.float32), kind="soft", reflect=False))
        # warm rings at the sisters' feet (bass, booms, kicks), from the first warmth on
        w = warmth(t)
        if w > 0.05:
            age = t - self.br[:, 0]
            k = (age >= 0) & (age < 2.4)
            if k.any():
                pts, al = [], []
                for (tt, s), a in zip(self.br[k], age[k]):
                    pts.append(_ring_pts(SIS, 0.25 + 2.6 * a ** 0.8, 64))
                    al.append(np.full(64, (0.35 + 0.5 * s) * (1 - a / 2.4) ** 1.5 * min(w * 1.5, 1.0)))
                col = lin("#ffc890") * (1 - dawn(t)) + lin(PINK) * dawn(t)
                out.append(dict(pos=np.concatenate(pts).astype(np.float32), size=0.05, color=col * 1.1,
                                alpha=np.concatenate(al).astype(np.float32), kind="soft", reflect=False))
        # proclaim: rings that run out across the courtyard in the nine colours
        age = t - self.pr_t
        k = (age >= 0) & (age < 3.0)
        if k.any():
            pts, al, cs = [], [], []
            for i, a in zip(np.nonzero(k)[0], age[k]):
                pts.append(_ring_pts(SIS, 0.4 + 5.0 * a, 120))
                al.append(np.full(120, 0.55 * (1 - a / 3.0) ** 1.4))
                cs.append(np.repeat(lin(NINE[i % 9])[None, :], 120, 0))
            out.append(dict(pos=np.concatenate(pts).astype(np.float32), size=0.07,
                            color=(np.concatenate(cs) * 1.2).astype(np.float32),
                            alpha=np.concatenate(al).astype(np.float32), kind="soft", reflect=True))
        return out

    def _fireflies(self, t):
        age = t - self.ff_t
        k = (age >= 0) & (age < 3.5)
        if not k.any():
            return []
        a = age[k][:, None]
        p = self.ff_p[k] + self.ff_v[k] * a + np.stack([0.05 * np.sin(a[:, 0] * 3 + np.arange(k.sum())),
                                                         np.zeros(k.sum()), np.zeros(k.sum())], 1)
        al = np.exp(-age[k] / 1.4) * np.clip(age[k] / 0.05, 0, 1)
        return [dict(pos=p.astype(np.float32), size=0.05, color=(self.ff_c[k] * 1.6).astype(np.float32),
                     alpha=al.astype(np.float32), emit=1.5, kind="spark", twinkle=0.6, reflect=True,
                     seed=np.linspace(0, 1, int(k.sum())).astype(np.float32))]

    def _lanterns(self, t):
        R = RX()
        age = t - self.l_t
        k = (age >= 0) & (age < 14.0)
        if not k.any():
            return []
        a = age[k][:, None]
        p = self.l_p0[k] + self.l_v[k] * a + np.stack([0.15 * np.sin(a[:, 0] * 0.7 + self.l_seed[k] * 9), np.zeros(k.sum()),
                                                        np.zeros(k.sum())], 1)
        al = np.clip(age[k] / 0.6, 0, 1) * np.clip((14.0 - age[k]) / 3.0, 0, 1) * (0.7 + 0.3 * R.beat(t))
        out = [dict(pos=p.astype(np.float32), size=0.085, color=(self.l_c[k] * 1.6).astype(np.float32),
                    alpha=al.astype(np.float32), emit=1.6, kind="spark", twinkle=0.25, reflect=True,
                    seed=self.l_seed[k]),
               dict(pos=p.astype(np.float32), size=0.45, color=(self.l_c[k] * 0.5).astype(np.float32),
                    alpha=(al * 0.25).astype(np.float32), kind="soft", reflect=True)]
        return out

    def _bloom(self, t):
        """The heart of light that blooms from the sisters at the climaxes."""
        c = climax(t)
        if c < 0.01:
            return []
        R = RX()
        n = 700
        hp = heart_points(n)
        s = 1.2 + 1.8 * c
        pts = np.stack([SIS[0] + hp[:, 0] * s, 1.0 + 0.35 * s + hp[:, 1] * s, np.full(n, SIS[2] - 0.6)], 1)
        idx = np.arange(n)
        col = np.stack([lin(NINE[i * 9 // n]) for i in idx]) * 0.5 + lin("#fff0d8") * 0.6
        al = np.full(n, 0.55 * c * (0.8 + 0.4 * R.beat(t)))
        return [dict(pos=pts.astype(np.float32), size=0.055, color=(col * 1.4).astype(np.float32),
                     alpha=al.astype(np.float32), emit=1.4, kind="spark", twinkle=0.7, reflect=True,
                     seed=(idx / n).astype(np.float32)),
                dict(pos=np.array([[SIS[0], 1.6, SIS[2] - 0.6]], np.float32), size=6.0 * c, color=lin("#ffd8c0") * 0.6,
                     alpha=np.array([0.35 * c], np.float32), kind="soft", reflect=True)]

    def _path(self, t):
        """The path of light from the sisters to the radiance ("Kingdom of Heaven"), set to gold on "change"."""
        o = _ss(T["kingdom"] - 0.5, T["kingdom"] + 3.0, t)
        if o <= 0.0:
            return []
        R = RX()
        n = 500
        u = (np.arange(n) / n) ** 1.6
        reach = o
        z = SIS[2] - 0.5 - u * 55.0 * reach
        x = 0.25 * np.sin(u * 7.0) * (1 - u)
        pts = np.stack([x, np.full(n, 0.03), z], 1)
        gold = _ss(T["change"] - 0.3, T["change"] + 1.5, t)
        col = lin("#ffd0a0") * (1 - gold) + lin("#ffcf5a") * gold
        flow = 0.5 + 0.5 * np.sin(u * 60.0 - t * 4.0)
        al = (0.35 + 0.25 * flow + 0.3 * R.beat(t)) * (1 - 0.6 * u) * o * (1.0 - 0.6 * _ss(T["interlude"] + 4,
                                                                                         T["interlude"] + 12, t)
                                                                        + 0.6 * dawn(t))
        return [dict(pos=pts.astype(np.float32), size=0.06 + 0.12 * u, color=col * 1.4, alpha=al.astype(np.float32),
                     kind="soft", reflect=True)]

    def sample(self, t):
        out = []
        out.extend(self._lamps(t))
        out.extend(self._door(t))
        out.extend(self._rings(t))
        out.extend(self._fireflies(t))
        out.extend(self._lanterns(t))
        out.extend(self._bloom(t))
        out.extend(self._path(t))
        return out


# ===================================================================================== far (the city and sky)
class Far:
    """The far city lights (cold, twinkling with the high strings; each strings_high note flares one), lightning
    behind the clouds on the drum fills and cymbals, the radiance and pillar of light on the horizon from
    "Father ... Mother", then the lights turning into the nine colours at the first warm heart, breathing on
    the beats, and dawn."""

    def __init__(self, seed=77):
        rng = np.random.default_rng(seed)
        R = RX()
        n = 260
        az = rng.uniform(-0.9, 0.9, n)
        d = 25.0 + 45.0 * rng.random(n)
        self.p = np.stack([d * np.sin(az), 0.3 + rng.random(n) ** 2 * (2.0 + d * 0.12), -d * np.cos(az)], 1)
        self.s = 0.35 + 0.8 * rng.random(n)
        self.cold = np.stack([lin(c) for c in ("#8fa6dc", "#b4c2f2", "#d8bb8e", "#7a90cc")])[rng.integers(0, 4, n)]
        self.nine = np.stack([lin(NINE[i % 9]) for i in range(n)])
        self.seed = rng.random(n).astype(np.float32)
        self.ph = rng.random(n) * 6.28
        self.order = rng.random(n)             # when each turns to colour in the cascade
        sh = R.hits("strings_high")
        self.fl_t = sh[:, 0]
        self.fl_i = rng.integers(0, n, len(self.fl_t))
        self.lt = np.concatenate([R.hits("cymbal")[:, 0], R.hits("boom", 0, T["chorus1"])[:, 0]])
        self.lt_x = rng.uniform(-30, 30, len(self.lt))

    def sample(self, t):
        R = RX()
        out = []
        w = min(warmth(t), 1.0)
        turn = _ssa((_ss(T["loud1"] - 0.2, T["loud1"] + 4.0, t) * 1.25 - self.order) / 0.25)
        col = self.cold * (1 - turn[:, None]) + self.nine * 1.2 * turn[:, None]
        fl = np.zeros(len(self.s))
        rec = (t - self.fl_t >= 0) & (t - self.fl_t < 1.2)
        if rec.any():
            np.maximum.at(fl, self.fl_i[rec], np.exp(-(t - self.fl_t[rec]) / 0.35))
        tw = 0.75 + 0.25 * np.sin(t * (0.6 + self.seed) + self.ph) * (0.4 + R.env("strings_high", t))
        a = (0.38 * tw + 0.5 * fl + 0.22 * R.beat(t) * turn + 0.25 * R.downbeat(t) * turn
             + 0.3 * climax(t) * turn) * (1.0 - 0.35 * dawn(t))
        out.append(dict(pos=self.p.astype(np.float32), size=(self.s * (1 + 0.6 * fl)).astype(np.float32),
                        color=(col * 1.5).astype(np.float32), alpha=np.clip(a, 0, 1.4).astype(np.float32),
                        kind="soft", seed=self.seed, reflect=True))
        # lightning behind the clouds (cymbals, and the low booms before the chorus): cold, only while cold
        age = t - self.lt
        k = (age >= 0) & (age < 0.8)
        if k.any() and w < 0.7:
            pts = np.stack([self.lt_x[k], np.full(k.sum(), 22.0), np.full(k.sum(), -90.0)], 1)
            out.append(dict(pos=pts.astype(np.float32), size=60.0, color=lin("#aab8ff") * 0.6,
                            alpha=(0.35 * np.exp(-age[k] / 0.12) * (1 - w)).astype(np.float32), kind="soft",
                            reflect=True))
        # Mother's love: the radiance and the pillar of light on the horizon
        g = _ss(T["father"] - 0.5, T["mother"] + 1.5, t)
        if g > 0.0:
            br = g * (0.45 + 0.35 * R.env("loud_slow", t) + 0.25 * R.vocal(t) + 0.5 * climax(t)) \
                * (1.0 - 0.35 * _ss(T["interlude"], T["interlude"] + 8, t) + 0.35 * _ss(T["verse2"], T["chorus2"], t))
            out.append(dict(pos=GLOW_C[None, :].astype(np.float32), size=55.0, color=lin("#ffe0b8") * 0.8,
                            alpha=np.array([0.45 * br], np.float32), kind="soft", reflect=True))
            out.append(dict(pos=GLOW_C[None, :].astype(np.float32), size=9.0, color=lin("#fff4e0") * 2.0,
                            alpha=np.array([0.7 * br], np.float32), kind="soft", reflect=True))
            pil = _ss(T["father"] - 0.3, T["father"] + 2.0, t)
            ys = np.linspace(0, 60.0, 80)
            pp = np.stack([np.full(80, GLOW_C[0] - 7.0), ys, np.full(80, GLOW_C[2])], 1)
            out.append(dict(pos=pp.astype(np.float32), size=3.0, color=lin("#ffd890"),
                            alpha=(0.22 * pil * br * (1 - ys / 70.0)).astype(np.float32), kind="soft", reflect=True))
        # the warm sky glow over the city as it warms
        if w > 0.0:
            out.append(dict(pos=np.array([[0.0, 6.0, -80.0]], np.float32), size=120.0, color=lin("#ffb8a8") * 0.4,
                            alpha=np.array([w * (0.18 + 0.18 * R.env("loud_slow", t) + 0.05 * R.downbeat(t))],
                                           np.float32), kind="soft", reflect=True))
        d = dawn(t)
        if d > 0.0:
            out.append(dict(pos=np.array([[0.0, 3.0, -100.0]], np.float32), size=160.0, color=lin("#ffd9a8") * 0.6,
                            alpha=np.array([0.32 * d], np.float32), kind="soft", reflect=True))
        return out


WINDOW = Window()
COURT = Courtyard()
FAR = Far()


# ===================================================================================== the people
def _sister(color, color2, at, facing, show, seed, garment="dress", hair="tied", motion="stand", gesture=(),
            bright=1.0):
    return Body(shape="woman", at=at, facing=facing, garment=garment, hair=hair, look="glitter", color=color,
                color2=color2, bright=bright, points=60000, show=show, fade=0.7, motion=motion, gesture=gesture,
                seed=seed)


def _arm_pair(scene, name, t0, t1, at, sa, sb, pre=0.8, post=1.2, seed=4.0):
    """Side by side, an arm round her sister's shoulders, heads leaning together (as acting's Inclusiveness
    "arm", but the second sister leans toward a fixed place by her sister's head, so a long hold never makes the
    two poses wait on each other forever)."""
    from p3d import pairs
    from p3d.acting import HOLD_OUT, _Stage, _Cast
    st = _Stage(at, 0.0)
    base = dict(look="glitter", show=(t0 - pre, t1 + post), fade=0.5)
    who = _Cast(base, seed)
    refs = pairs.Refs()
    head_a = st.point(-0.23, 1.50, 0.0)
    ka = who(dict(sa), shape="woman", at=st.place(-0.23, 0.0), facing=st.face(0) + 10.0,
             gesture=[(t0, t1 + HOLD_OUT, "arm_round",
                       dict(side="L", to=lambda t: refs["b"].where(t, "shoulder.L", raw=True))),
                      (t0 + 0.4, t1 + HOLD_OUT, "lean_in",
                       dict(to=lambda t: refs["b"].where(t, "head", raw=True), amount=0.6))])
    kb = who(dict(sb), shape="woman", at=st.place(0.23, 0.02), facing=st.face(0) - 10.0,
             gesture=[(t0 + 0.6, t1 + HOLD_OUT, "lean_in", dict(to=head_a, amount=0.8)),
                      (t0 + 0.7, t1 + HOLD_OUT, "hand_on_heart", dict(side="R", bow=4.0))])
    for i, b in enumerate(refs.build(("a", "b"), a=ka, b=kb)):
        b.add(scene, "%s_%d" % (name, i))


A_AT = (SIS[0] - 0.75, SIS[2])
B_AT = (SIS[0] + 0.75, SIS[2])


def _people(scene):
    """Every person of light, with their acts (engine/p3d/acting.py)."""
    warm = dict(color=WARM_SISTER, color2="#ffe2c0", garment="dress")
    cool = dict(color=COOL_SISTER, color2="#e6eefa", garment="robe")
    rose = dict(color=ROSE_SISTER, color2="#ffd8e6", garment="robe")
    # intro: apart, turned away from each other
    a0 = _sister(WARM_SISTER, "#ffe2c0", A_AT, -60.0, (0.0, T["sorry"] + 0.6), 3.0, bright=0.8)
    b0 = _sister(COOL_SISTER, "#e6eefa", B_AT, 60.0, (0.0, T["hands"] - 1.0), 5.0, garment="robe", bright=0.8)
    a0.add(scene, "sister_a0")
    b0.add(scene, "sister_b0")
    # "I'm sorry": she bows with open hands (Apology, bowed)
    acting.add(scene, "Apology", T["sorry"] - 0.2, T["hands"] - 2.2, name="apology_bow", at=A_AT, view=0.0,
               variant="bowed", style=dict(look="glitter", **warm), style_a=dict(shape="woman", hair="tied"),
               pre=0.6, post=1.2, seed=3.0)
    # "held her hands, truly humbled": she kneels beside her sister, a hand on her back (Apology, comfort)
    acting.add(scene, "Apology", T["hands"] - 0.8, T["verse1b"] + 4.0, name="apology_comfort", at=(SIS[0], SIS[2]),
               view=0.0, variant="comfort", style=dict(look="glitter"),
               style_a=dict(shape="woman", hair="tied", **warm), style_b=dict(hair="bob", **cool), pre=1.0, post=1.2,
               seed=4.0)
    # "embrace": the embrace (Inclusiveness)
    acting.add(scene, "Inclusiveness", T["embrace"] - 1.0, T["hands2"] - 1.4, name="embrace", at=(SIS[0], SIS[2]),
               view=0.0, variant="embrace", style=dict(look="glitter"),
               style_a=dict(hair="tied", **warm), style_b=dict(hair="bob", **cool), pre=1.4, post=1.0, seed=4.0)
    # "she held my hands ... humbled": side by side, an arm round her shoulders, heads leaning together
    _arm_pair(scene, "arm", T["hands2"] - 0.6, T["interlude"] + 2.0, (SIS[0], SIS[2]), dict(hair="tied", **warm), dict(hair="bob", **rose))
    # interlude: they sit together talking, one listening and nodding
    acting.add(scene, "Respect", T["interlude"] + 3.5, T["verse2"] + 5.0, name="talk", at=(SIS[0], SIS[2]),
               view=0.0, variant="listen", style=dict(look="glitter"),
               style_a=dict(hair="tied", **warm), style_b=dict(shape="woman", hair="bob", **rose), pre=1.6, post=1.2,
               seed=4.0)
    # verse 2 and chorus 2: the thaw spreads, other people make peace under the lamps, each on a sung phrase
    ph = [p for p in PHRASE_STARTS if T["verse2"] < p < T["chorus2"]]
    while len(ph) < 4:
        ph.append(T["verse2"] + 6.0 * len(ph) + 3.0)
    others = [
        ("Apology", "comfort", (-3.4, -6.2), 25.0, dict(color="#ffc27a"), dict(color="#c8d6f0")),
        ("Inclusiveness", "embrace", (3.0, -8.0), -20.0, dict(color="#ffb38a"), dict(color="#f5a0c4")),
        ("Gratitude", "clasp", (-1.9, -10.5), 10.0, dict(color="#ffd08a"), dict(color="#ffe0a0")),
        ("Inclusiveness", "arm", (4.6, -12.0), -25.0, dict(color="#ffc890"), dict(color="#f8b0cc")),
    ]
    for k, (expr, var, at, view, sa, sb) in enumerate(others):
        t0 = ph[k] + 0.3
        acting.add(scene, expr, t0, T["final"] + 1.0, name=f"others_{k}", at=at, view=view, variant=var,
                   style=dict(look="glitter", points=38000), style_a=dict(sa, shape="woman" if k % 2 == 0 else "man"),
                   style_b=dict(sb, shape="woman" if k % 2 == 0 else "man"), pre=1.2, post=1.4, seed=7.0 + k)
    # the sisters again, standing side by side in the light (chorus 2 to the final)
    _arm_pair(scene, "arm2", T["verse2"] + 6.0, T["final"] - 0.5, (SIS[0], SIS[2]), dict(hair="tied", **warm), dict(hair="bob", **rose))
    # final chorus: everyone in a ring that opens its arms as a child walks in (Inclusiveness, circle)
    acting.add(scene, "Inclusiveness", T["final"] + 2.0, MUSIC_END - 0.5, name="circle", at=(SIS[0], SIS[2] - 3.0),
               view=0.0, variant="circle", style=dict(look="glitter", color="#ffc890", color2="#fff0d8"),
               style_a=dict(color="#ffe0b0"), crowd=dict(color="#ffc890"), pre=1.5, post=1.5, seed=11.0)
    # and the sisters in front of the ring to the end of the hold
    _arm_pair(scene, "arm3", T["final"] + 0.5, TOTAL + 5.0, (SIS[0], SIS[2] + 0.6), dict(hair="tied", **warm), dict(hair="bob", **rose))


def _setup(scene):
    scene.add("far", FAR, reflect=False)
    scene.add("courtyard", COURT, reflect=False)
    _people(scene)
    scene.add("window", WINDOW, reflect=False)


_LOOK = dict(base="night", stars=0.0, milky=0.0, mist=0.0, hills=0.0, dust=0.0, bokeh=0.0, mirror=0.55,
             mirror_min=0.35, ripple=0.55, water="#05070f")
P3D = dict(
    camera=CAMERA,
    world=dict(
        looks=dict(
            rainnight=dict(_LOOK, sky_top="#03051a", sky_mid="#0a0f30", sky_hor="#1b2352", clouds=0.6, sun_int=0.0,
                           haze=0.6, haze_color="#161d48", ripple=0.85),
            dusk=dict(_LOOK, sky_top="#141638", sky_mid="#3d3368", sky_hor="#a7799e", clouds=0.4,
                      sun_color="#ffc8b0", sun_int=0.25, sun_el=2.0, sun_az=180.0, haze=0.6, haze_color="#8c6a92",
                      rays=0.0, ripple=0.5),
            warm=dict(_LOOK, sky_top="#2a2250", sky_mid="#7b4f86", sky_hor="#f0a6b4", clouds=0.25,
                      sun_color="#ffd2b8", sun_int=0.5, sun_el=2.0, sun_az=180.0, haze=0.6, haze_color="#e0a0b0",
                      rays=0.0, ripple=0.25, mirror=0.7),
            dawn=dict(_LOOK, sky_top="#3b3274", sky_mid="#a0698f", sky_hor="#ffc9a4", clouds=0.2,
                      sun_color="#ffe2b6", sun_int=0.75, sun_el=2.0, sun_az=180.0, haze=0.5, haze_color="#f0b8a8",
                      rays=0.0, ripple=0.15, mirror=0.8),
        ),
        look=[(0.0, "rainnight"), (CLEAR0, "dusk", 7.0), (T["chorus1"] - 1.0, "warm", 6.0),
              (T["interlude"] + 2.0, "dusk", 8.0), (T["verse2"] - 2.0, "warm", 8.0), (T["chorus2"] - 1.0, "dawn", 8.0),
              (T["last_chord"], "warm", 7.0)],
        arch=None,
        react=dict(beat=0.05, level=0.10),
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


def star_state(t):
    return [(0.0, -1.0)] * 9


def link_state(t):
    return [0.0] * 8


CUES = [
    ("Opening title, rain on the window, the sisters apart", 0.0),
    ("Verse 1: I'm sorry (Apology)", T["sorry"]),
    ("Held her hands: she kneels beside her", T["hands"]),
    ("Opened her heart: the doorway lights", T["heart_open"]),
    ("Verse 1b: embrace (Inclusiveness)", T["embrace"] - 1.0),
    ("She held my hands: the glass clears", T["hands2"]),
    ("Chorus 1: Father and Mother, the radiance", T["chorus1"]),
    ("Chorus 1 climax: a warm heart", T["loud1"]),
    ("Kingdom of Heaven: the path of light", T["kingdom"]),
    ("Interlude: golden shower, they talk", T["interlude"]),
    ("Verse 2: the thaw spreads, others make peace", T["verse2"]),
    ("Chorus 2: dawn", T["chorus2"]),
    ("Chorus 2 climax: a warm heart", T["warm2"]),
    ("Proclaim: rings of light", T["proclaim"]),
    ("Final chorus: the ring of people", T["final"]),
    ("Unity: the drops gather into the heart", T["unity"]),
    ("One in your love", T["one"]),
    ("Last chord", T["last_chord"]),
    ("Calm hold", MUSIC_END),
]


if __name__ == "__main__":
    print({k: round(v, 2) for k, v in T.items()})
