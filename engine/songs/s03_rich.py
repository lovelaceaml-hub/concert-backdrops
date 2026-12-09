"""Song 03, I Reminisce About Your Love: the rich full song in the Keepsakes look (December 2, 2026).

Anthony (2026-12-02): "The concert backdrops that were made early this morning were made too simple. They need
to really reflect the words of mother's love, and they need to really match the song beats and sound with their
movements and effects." Keep the approved Keepsakes style (keepsake photographs of light in a warm sepia and rose
haze), far richer: depth, layers, motion, story; the Words of Mother's Love at the sung moments; and everything
moved by the measured music (s03_rich_kit/react.py, data from the cloud job tools/s03_react/build.py).

The story (Mother and the child are faceless figures of light in long modest robes; parent and child only):
  0:00  Title card  the song's title assembles out of star dust under a particle heart, shooting stars in the nine
                    colours on the measured hits, a navy starry sky to a purple horizon; it crumbles back to dust.
  0:12  Intro       memories asleep in the night; on the orchestra's swell the sky warms and they wake.
  0:24  Verse 1     Her hidden pain: warm rain; Mother walks through it shielding a small flame (our life); the
                    child walks away, stops, NOTICES, turns back, bows and reaches out first (the ACT):
                    APOLOGY "I'm sorry. It must have been hard on you." Mother takes the hand (RESPONSE); the rain
                    stops and warm light blooms (THE WORLD ANSWERS).
  0:48  Gathering   the two soften into sparks; memories gather from every depth, each lighting on a piano note.
  1:11  Welcome     Mother opens Her arms, the child runs home, the embrace: INCLUSIVENESS "It's okay. I
                    understand." Living water washes every memory from sepia to gold.
  1:36  Chorus 1    the memories fly together into one heart ("engraved deep in my heart") that beats with the
                    music; on "Mother is my everything" it bursts into hearts of all nine colours; lanterns rise.
  2:53  Verse 2     the storm: wind, cold, memories blown away; the child kneels alone. Mother comes and kneels
                    beside; Her warm hands of light hold them: CONSIDERATION "Can I give you a hand with anything?"
  3:42  Her prayer  Mother stands and prays; light answers from above: ENCOURAGEMENT "I'll pray (or root) for you.
                    Everything will go well." The child rises, strengthened.
  4:00  Chorus 2    every memory bursts back on the cymbal swell; the heart again in nine colours; the child
                    bows in thanks: GRATITUDE "Thank you. It's all thanks to you. You've worked hard."; the nine
                    practices draw themselves round the two of them, one per downbeat pair.
  5:14  Climax      every memory's light gathers into one great heart of the nine colours, whole on the loudest
                    hit; it bursts on the last "I love You Mother".
  5:32  Pause       the grand pause: everything nearly stops and holds its breath.
  5:34  Ending      as the promo: the Earth forms in the night, the nine expression lights circle it, it turns
                    into the globe of the emblem, the emblem glides up into the end card (song title and concert
                    line, no date or place), settled by 5:49; then the 15 s calm hold.
  All film long: the bottom left corner logo now and then (emblem, song title, concert line); a camera that never
  stops moving (drift, sway, push in on the swells, lift on the builds).

Music: the selected reference recording (Drive, catalogs/songs.json s03, 355.09 s), whole and unchanged, then
the hold. Times are seconds of the recording from the Music sync (sections, downbeats, phrase starts, key
words: numbers only, the lyric text stays on Drive).
"""
import numpy as np

import songs.s03_original as _base

MUSIC = 355.09
HOLD = 15.0
TOTAL = 370.1
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = 351.0
_base.SONG_END = MUSIC
_base.FADE = _base.Track([(0.0, 0.0), (1.4, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.CREDIT.update(t_in=0.6, t_full=2.0, t_move=9.0, t_rest=11.0, t_out=(1e9, 1e9 + 1.0))
_base.WAVES = []
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d import words as PW  # noqa: E402
from p3d import world as _world  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from songs.s03_keepsake_kit import CREAM, GOLD, ORANGE, ROSE, Keepsake, _ss  # noqa: E402,F401
from songs.s03_rich_kit import fx  # noqa: E402
from songs.s03_rich_kit.figures import Figure  # noqa: E402
from songs.s03_rich_kit.react import MusicReact  # noqa: E402

TOTAL = 370.1
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = 351.0
SONG_END = MUSIC
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.45
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE

R = MusicReact(total=TOTAL)

# ------------------------------------------------------------------------------------- the music's times
T = dict(
    swell=15.6, verse1=24.2, line2=30.3, apology=37.1, gather=48.7, reminisce=60.4, rise1=71.6, embrace=78.9,
    clean=84.9, chorus1=96.8, engraved=107.4, heart1=111.6, everything=120.5, love1=140.6, orch=147.8,
    settle1=159.8, drop=173.5, comfort=187.6, hands=197.8, imagine=210.7, prayer=220.4, together=224.9,
    feeble=228.0, chorus2=240.5, swell2=246.7, heart2=252.6, mother2=270.5, repeat=273.1, nine=282.8,
    build3=306.8, climax=314.6, emblem=320.9, love_end=328.4, pause=331.9, closing=333.9, fade=350.0,
)
T["burst1"] = R.nearest_hit(T["everything"], window=0.5)          # the heart bursts on the measured hit
T["burst2"] = R.nearest_hit(T["swell2"], ("cymbal", "timpani"), window=0.4)
T["emblem_hit"] = R.nearest_hit(T["emblem"], window=0.5)
T["final_hit"] = R.nearest_hit(T["love_end"] + 0.5, ("cymbal", "timpani", "strings"), window=0.8)
CLOCK = fx.warp_clock(T["pause"] + 0.2, T["closing"] - 0.2, rate=0.08, ease=0.6)


def K(*keys):
    """A value that eases between keyframes: K((t0, v0), (t1, v1), ...); values may be numbers or tuples."""
    ts = np.array([k[0] for k in keys], float)
    vs = [np.asarray(k[1], float) for k in keys]

    def f(t):
        if t <= ts[0]:
            v = vs[0]
        elif t >= ts[-1]:
            v = vs[-1]
        else:
            i = int(np.searchsorted(ts, t)) - 1
            u = float(_ss(ts[i], ts[i + 1], t))
            v = vs[i] + (vs[i + 1] - vs[i]) * u
        return float(v) if v.ndim == 0 else tuple(v)
    return f


def soft(sig, floor=0.35):
    """A music signal scaled by how loud the song is just then: gentle in the quiet verses, full in a chorus."""
    return lambda t: sig(t) * (floor + (1 - floor) * R.slow(t))


BEAT, DOWN = R.beat, R.down


def ENV(f):
    return lambda t: R.env(f, t)


def HIT(f):
    return lambda t: R.hit(f, t)


# ------------------------------------------------------------------------------------------- the camera
# looking gently up into the warm air; each part of the song has its own slow move, wider sideways travel than
# before so the near petals, the keepsakes and the far river slide past each other (parallax)
_MOVES = [
    ((0.0, 1.8, 23.0), (0.0, 2.0, 20.0), ((0.0, 7.5, 0.0), (0.0, 7.6, 0.0)), 0.0, T["gather"], 0.0),
    ((-1.6, 2.1, 20.0), (1.4, 2.5, 18.6), ((-0.5, 7.7, 0.0), (0.4, 7.8, 0.0)), T["gather"], T["rise1"], 4.0),
    ((1.0, 2.2, 19.6), (-0.4, 2.2, 18.2), ((0.3, 7.6, 0.0), (0.0, 7.6, 0.0)), T["rise1"], T["chorus1"], 3.0),
    ((-1.8, 2.4, 19.4), (1.8, 2.9, 17.2), ((-0.4, 7.8, 0.0), (0.4, 8.0, 0.0)), T["chorus1"], T["drop"], 4.0),
    ((1.4, 1.7, 21.0), (0.0, 2.0, 19.0), ((0.4, 7.4, 0.0), (0.0, 7.6, 0.0)), T["drop"], T["chorus2"], 2.5),
    ((-2.0, 2.4, 19.4), (2.0, 3.0, 17.0), ((-0.4, 7.8, 0.0), (0.4, 8.2, 0.0)), T["chorus2"], T["nine"], 4.0),
    ((1.6, 2.8, 17.6), (0.0, 2.7, 16.4), ((0.2, 8.0, 0.0), (0.0, 8.0, 0.0)), T["nine"], T["closing"], 4.0),
    ((0.2, 2.6, 18.0), (0.0, 2.7, 17.4), ((0.0, 7.9, 0.0), (0.0, 7.9, 0.0)), T["closing"], TOTAL, 5.0),
]


class MusicRig(Rig):
    """The rig of the section moves, plus a motion that never stops (Anthony, 2026-12-02: "the camera shouldn't
    be stationary. But it should also move."): a slow drift and sway through the depth layers (parallax), a push
    in that follows the music's loudness (closer as it swells, back as it calms) and a lift on the builds. Every
    part is smooth (slow sines and the slow loudness, which has a 1 to 2 s attack and release), so nothing jitters;
    the section moves themselves start and land on the measured section changes."""

    def raw(self, t, ref=None, swing=True):
        x = super().raw(t, ref, swing).copy()
        w = 2 * np.pi * t
        drift = np.array([1.1 * np.sin(w / 47.0) + 0.4 * np.sin(w / 19.0 + 0.7),
                          0.35 * np.sin(w / 31.0 + 1.0) + 0.12 * np.sin(w / 13.0 + 2.0),
                          0.8 * np.sin(w / 59.0 + 2.0)])
        pos, tgt = x[0:3], x[3:6]
        f = tgt - pos
        f = f / max(np.linalg.norm(f), 1e-6)
        push = 0.9 * R.slow(t) + 0.5 * max(R.build(t), 0.0) * R.slow(t)
        x[0:3] = pos + drift + f * push + np.array([0.0, 0.35 * R.slow(t), 0.0])
        x[3:6] = tgt + 0.35 * drift
        return x


def _rig(focus=None, aperture=0.0, handheld=0.0, cls=Rig):
    moves = []
    for p0, p1, look, t0, t1, bl in _MOVES:
        kw = dict(look=look, fov=42.0, aperture=aperture, blend=bl, ease="smooth")
        if focus is not None:
            kw["focus"] = focus
        moves.append(dolly(p0, p1, t0, t1, **kw))
    return cls(moves, blend=3.0, handheld=handheld)


_LAYOUT = _rig()


def place(t, x, y, depth):
    return np.asarray(PW.place(_LAYOUT, t, x, y, depth), np.float64)


def fixed(t, x, y, depth):
    """A point fixed in the world (seen at (x, y) at time t): the camera's own move makes it slide (parallax)."""
    p = place(t, x, y, depth)
    return lambda _t: p


# --------------------------------------------------------------------------- reactive keepsakes
NINE = list(PW.LABELS)
_rng = np.random.default_rng(2026)


class Memory(Keepsake):
    """A keepsake that lives with the music: it breathes on the beat, lights its drawing on its own piano notes,
    and turns from sepia to gold when the living water has washed it (wash(t) 0..1)."""

    def __init__(self, *a, notes=(), wash=None, beat_k=0.05, **kw):
        super().__init__(*a, **kw)
        self.notes = np.asarray(notes, float).reshape(-1, 2)
        self.notes[:, 0] = np.rint(self.notes[:, 0] * 60.0) / 60.0       # peaks on the hit's own frame
        self.wash, self.beat_k = wash, beat_k
        self.base_w = self.W
        self.base_fill = self.fill_col.copy()
        self.gold = np.tile(BR.lin(GOLD), (len(self.fill_col), 1)) * 0.7 + self.base_fill * 0.3

    def _note(self, t):
        n = self.notes[self.notes[:, 0] <= t + 1e-6]
        if not len(n):
            return 0.0
        dt = t - n[:, 0]
        return float(np.max(n[:, 1] * np.exp(-dt / 0.45)))

    def sample(self, t, cam=None):
        if t > self.t_out or t < self.t_in:
            return None
        self.W = self.base_w * (1.0 + self.beat_k * BEAT(t) + 0.03 * DOWN(t))
        w = float(self.wash(t)) if self.wash is not None else 0.0
        self.fill_col = self.base_fill * (1 - w) + self.gold * w
        nb = self._note(t)
        old = self.boost
        self.boost = lambda _t: (old(_t) if old is not None else 0.0) + 2.2 * nb + 0.35 * BEAT(t) + 0.5 * w
        out = super().sample(t, cam)
        self.boost = old
        if out and nb > 0.02:
            out[1]["alpha"] = out[1]["alpha"] * (1.0 + 1.5 * nb)
        return out


# the living water: a wave of light sweeps across the picture from left to right; a keepsake is washed (sepia to
# gold) the moment it passes. Before it every keepsake is sepia, after it (to the end) gold.
WASH0, WASH1 = T["clean"], T["clean"] + 8.0


def wash_at(x_screen):
    tx = WASH0 + (WASH1 - WASH0) * float(np.clip(x_screen, 0, 1))
    return lambda t: float(_ss(tx - 0.4, tx + 0.8, t))


_ZONES = [((0.04, 0.20), (0.55, 0.92)), ((0.80, 0.96), (0.20, 0.55)), ((0.28, 0.72), (0.84, 0.96)),
          ((0.04, 0.20), (0.16, 0.52)), ((0.80, 0.96), (0.58, 0.92)), ((0.20, 0.32), (0.66, 0.90)),
          ((0.68, 0.80), (0.66, 0.90))]


def _slot(rng, i):
    (x0, x1), (y0, y1) = _ZONES[(i * 3) % len(_ZONES)]
    return (x0 + (x1 - x0) * rng.random(), y0 + (y1 - y0) * rng.random())


def _density(t):
    """Seconds between new drifting keepsakes: few in the quiet and the storm, many in the choruses."""
    if t < T["verse1"]:
        return 3.0
    if t < T["gather"]:
        return 7.0                       # the rain scene: the figures carry the picture
    if t < T["rise1"]:
        return 1.6                       # memories gather
    if t < T["chorus1"]:
        return 3.6
    if t < T["drop"]:
        return 3.0
    if t < T["imagine"]:
        return 9.0
    if t < T["chorus2"]:
        return 3.4
    if t < T["nine"]:
        return 2.0
    if t < T["pause"]:
        return 3.2
    return 60.0


def _drift(a, b, depth, t0, t1):
    pa, pb = place(t0, a[0], a[1], depth), place(t1, b[0], b[1], depth)
    return lambda t: pa + (pb - pa) * float(np.clip((CLOCK(t) - t0) / (t1 - t0), 0, 1))


_SPEC = []
_t, _i = 0.8, 0
while _t < TOTAL - 6.0:
    life = 22.0 + 10.0 * _rng.random()
    a = _slot(_rng, _i)
    b = (a[0] + 0.07 * (_rng.random() - 0.5), a[1] + 0.03 + 0.05 * _rng.random())
    depth = 11.0 + 26.0 * _rng.random() ** 0.8
    _SPEC.append(dict(i=_i, t=_t, life=life, a=a, b=b, depth=depth, roll=float(_rng.normal(0, 7))))
    _t += _density(_t) * (0.8 + 0.4 * _rng.random())
    _i += 1


TCL_ = T["closing"]


def _t_out(s):
    t_out = min(s["t"] + s["life"], TOTAL + 4.0)
    # the drop and the storm blow the chorus's memories away; the closing keeps its last ones
    if s["t"] < T["drop"] < t_out:
        t_out = T["drop"] + 3.0
    if s["t"] < T["chorus1"] - 1.0 < t_out and s["t"] < T["rise1"]:
        t_out = min(t_out, T["chorus1"] + 1.5)          # make room for the heart
    if t_out > T["pause"]:
        t_out = min(t_out, TCL_ + 4.0)                  # the memories make way for the world at the end
    return t_out


# piano notes are shared out among the keepsakes alive when each note sounds (round robin): every note lights one
_alive = [(s, s["t"] + 1.0, _t_out(s) - 1.5) for s in _SPEC]
_notes = {s["i"]: [] for s in _SPEC}
_rr = 0
for ht, st in R.hits("piano", smin=0.25):
    cands = [s for s, a, b in _alive if a <= ht <= b and s["depth"] < 30]
    if cands:
        s = cands[_rr % len(cands)]
        _notes[s["i"]].append((ht, st))
        _rr += 1

FX_CARDS = []
for s in _SPEC:
    wsh = wash_at(s["a"][0])
    sleepy = s["t"] < T["swell"]
    FX_CARDS.append(Memory(NINE[s["i"] % 9], _drift(s["a"], s["b"], s["depth"], s["t"], s["t"] + s["life"]),
                        0.105 * s["depth"] + 0.6, t_in=s["t"], t_out=_t_out(s), fade=2.5, roll=s["roll"],
                        spin=0.2 * (1 if s["i"] % 2 else -1), bright=0.72 if s["depth"] > 20 else 0.9,
                        n=(1100, 420, 1100), seed=100 + s["i"], layout=_LAYOUT, notes=_notes[s["i"]], wash=wsh,
                        glow=(lambda t: -0.6 * (1 - _ss(T["swell"] - 2.0, T["swell"] + 3.0, t))) if sleepy else None))

# ------------------------------------------------------------------------------- the heart of memories
HEART_C = (0.5, 0.53)
HEART_D = 17.0
H_SIZE = (0.30, 0.42)            # screen fractions (width, height) of the heart
_hp = BR.heart_points(22)
_hp = _hp - _hp.mean(axis=0)
_hp = _hp / np.ptp(_hp, axis=0)
H_ARRIVE0 = T["chorus1"] + 1.0
_beats_after = R.beats[R.beats > H_ARRIVE0]
_nb = max(int(((_beats_after > H_ARRIVE0) & (_beats_after <= T["heart1"])).sum()), 1)
_rank = np.argsort(np.argsort(-_hp[:, 1]))          # top first, both lobes together, the tip last
H_TIMES = [float(_beats_after[min(int(_rank[k]) * _nb // len(_hp), len(_beats_after) - 1)]) for k in range(len(_hp))]
H_TIMES = [min(x, T["heart1"]) for x in H_TIMES]
B1 = T["burst1"]


def _heart_path(k):
    start = place(H_ARRIVE0 - 4.0, float(_rng.choice([0.05, 0.95])), 0.2 + 0.7 * _rng.random(), 26.0 + 8 * _rng.random())
    hx, hy = _hp[k]
    tgt = place(T["heart1"], HEART_C[0] + hx * H_SIZE[0], HEART_C[1] + hy * H_SIZE[1], HEART_D)
    ctr = place(T["heart1"], HEART_C[0], HEART_C[1], HEART_D)
    out = ctr + (tgt - ctr) * 3.2 + np.array([0.0, 2.0, 6.0])
    ta = H_TIMES[k]

    def path(t):
        u = float(_ss(ta - 3.5, ta, t))
        p = start + (tgt - start) * u
        # the heart beats: every beat the whole heart swells a little from its middle
        p = ctr + (p - ctr) * (1.0 + 0.05 * BEAT(t) * u + 0.02 * DOWN(t) * u)
        b = float(_ss(B1, B1 + 3.0, t))
        return p + (out - p) * b
    return path


FX_HEART_CARDS = [Memory(NINE[k % 9], _heart_path(k), 1.55, t_in=H_TIMES[k] - 4.0, t_out=B1 + 3.2, fade=1.5,
                      roll=float(_rng.normal(0, 8)), spin=0.0, bright=0.95, n=(900, 380, 900), seed=500 + k,
                      layout=_LAYOUT, wash=lambda t: 1.0, beat_k=0.06,
                      notes=[(h, s) for h, s in R.hits("piano", H_TIMES[k] - 4, B1, 0.25)][k % 3::3])
               for k in range(len(_hp))]

# after the burst: a great slow carousel of memories round the middle of the picture, turning faster while the
# strings play ("every piece of my memory"), leaving as the chorus settles
CAR_C = place(140.0, 0.5, 0.56, 19.0)
CAR0, CAR1 = B1 + 0.5, T["settle1"] + 7.0


def _car_path(k, n=12):
    ph = TAU_ * k / n

    def path(t):
        a = ph + 0.035 * CLOCK(t) + 0.10 * R.cum("strings", t)
        grow = float(_ss(CAR0, CAR0 + 4.0, t) * (1 - 0.6 * _ss(CAR1 - 5.0, CAR1, t)))
        r = 7.5 * (0.3 + 0.7 * grow)
        return CAR_C + np.array([r * np.cos(a), 0.9 * np.sin(2 * a + k) + 1.6 * np.sin(a) * 0.5, r * np.sin(a) * 0.8])
    return path


TAU_ = 2 * np.pi
FX_CAROUSEL = [Memory(NINE[(k * 4) % 9], _car_path(k), 1.7, t_in=CAR0 + 0.2 * k, t_out=CAR1 + 0.15 * k, fade=2.5,
                      roll=float(_rng.normal(0, 6)), spin=0.0, bright=0.95, n=(900, 380, 900), seed=600 + k,
                      layout=_LAYOUT, wash=lambda t: 1.0, beat_k=0.06,
                      notes=[(h, s) for h, s in R.hits("piano", CAR0, CAR1, 0.25)][k % 4::4])
               for k in range(12)]

# ------------------------------------------------------------------------------- the people of light
FIG_D = 14.0                       # depth of the figures from the camera
FY = 0.33                          # the screen height of their feet (just above the calm lower third)


def _walk(x0, x1, t0, t1, y=FY, depth=FIG_D, tref=None, bob=0.02, steps=1.6):
    """A path across the picture (screen x from x0 to x1 between t0 and t1) at a fixed world place, with a
    gentle walking bob."""
    tr = tref if tref is not None else t0
    a, b = place(tr, x0, y, depth), place(tr, x1, y, depth)

    def path(t):
        u = float(_ss(t0, t1, t))
        moving = float(_ss(t0 - 0.3, t0 + 0.3, t) * (1 - _ss(t1 - 0.3, t1 + 0.3, t)))
        return a + (b - a) * u + np.array([0.0, bob * moving * abs(np.sin(np.pi * steps * t)), 0.0])
    return path


def _path_keys(tref, *keys, y=FY, depth=FIG_D):
    """A path through screen places at given times: _path_keys(tref, (t, x), ...)."""
    xs = K(*[(t, x) for t, x in keys])
    a = place(tref, 0.0, y, depth)
    b = place(tref, 1.0, y, depth)
    return lambda t: a + (b - a) * xs(t)


MH, CH = 3.4, 2.15                  # Mother's and the child's height (metres)
WARM = "#FFD9A0"
MGLOW = lambda t: 0.6 * R.env("choir", t) + 0.25 * BEAT(t)          # noqa: E731

# verse 1: Her hidden pain, the child's apology ----------------------------------------------------------------
TA = T["apology"]
M1 = Figure(_path_keys(T["verse1"], (T["verse1"] - 1, 0.86), (TA - 1.0, 0.60), (TA + 3.0, 0.57)), MH, veil=True,
            pose=dict(face=-1.0, arm_f=K((0, (55.0, 70.0)), (TA + 2.5, (55.0, 70.0)), (TA + 4.2, (78.0, 8.0)),
                                         (TA + 9.0, (78.0, 8.0)), (TA + 10.5, (62.0, 65.0))),
                      arm_b=(48.0, 78.0), bow=K((0, 0.18), (TA, 0.18), (TA + 3.0, 0.3), (TA + 9.0, 0.12))),
            t_in=T["verse1"] - 1.5, t_out=T["gather"] + 1.2, fade=2.0, color=WARM, glow=MGLOW, seed=1,
            layout=_LAYOUT)
C1 = Figure(_path_keys(T["verse1"], (T["verse1"], 0.40), (T["line2"], 0.27), (T["line2"] + 2.5, 0.27),
                       (TA - 1.5, 0.38), (TA + 4.0, 0.42), (TA + 9.5, 0.46)), CH, child=True,
            pose=dict(face=K((T["line2"] + 0.4, -1.0), (T["line2"] + 2.2, 1.0)),
                      bow=K((TA - 2.5, 0.0), (TA - 0.6, 0.85), (TA + 4.5, 0.75), (TA + 7.0, 0.1)),
                      arm_f=K((TA - 2.0, (6.0, 8.0)), (TA - 0.3, (82.0, 4.0)), (TA + 8.5, (82.0, 4.0)),
                              (TA + 10.5, (110.0, 30.0))),
                      arm_b=K((TA + 8.0, (-6.0, 8.0)), (TA + 10.5, (100.0, 40.0)))),
            t_in=T["verse1"] - 1.0, t_out=T["gather"] + 1.2, fade=2.0, color=GOLD, glow=lambda t: 0.3 * BEAT(t),
            seed=2, layout=_LAYOUT)
FX_FLAME = fx.Glow(lambda t: M1.hands(t)[0] + np.array([0.0, 0.1, 0.0]), size=0.45,
                level=lambda t: (0.55 + 0.6 * R.hit("timpani", t) * (0.4 + 0.6 * R.slow(t)))
                * float(_ss(T["verse1"] - 1, T["verse1"] + 1, t) * (1 - _ss(TA + 2.0, TA + 4.0, t))))
# the rain stops above them as she takes the hand
FX_RAIN = fx.Rain(place(30.0, 0.5, 0.55, 15.0), (26.0, 16.0, 14.0), n=1600, amount=K((T["verse1"] - 3, 0.0),
               (T["verse1"] + 1, 0.85), (TA + 2.0, 0.85), (TA + 8.0, 0.0)), wind=lambda t: 0.4,
               gust=soft(HIT("snare")), clock=CLOCK, color="#E8C7B0", bright=0.42)
FX_SPLASH = fx.Bursts(R.hits("piano", T["verse1"], TA + 6.0, 0.3),
                   lambda i, ht: place(ht, 0.15 + 0.7 * ((i * 0.618) % 1.0), 0.30 + 0.25 * ((i * 0.38) % 1.0), 15.0),
                   n=14, speed=0.9, life=0.9, colors=("#FFE7C2", "#F1C665"), gravity=1.2, size=0.04)
FX_BLOOM1 = fx.Rings([(R.nearest_hit(TA + 4.5, window=1.0), 1.0)], lambda t: place(TA + 4.5, 0.5, 0.45, FIG_D),
                  radius=(0.5, 9.0), life=3.0, n=260, color="#FFD9A0", size=0.12)

# verse 1, second half: the welcome, the embrace, the living water --------------------------------------------
TE = T["embrace"]
M2 = Figure(_path_keys(T["rise1"], (0, 0.58)), MH, veil=True,
            pose=dict(face=-1.0, arm_f=K((T["rise1"], (6.0, 8.0)), (T["rise1"] + 3.5, (100.0, 10.0)),
                                         (TE - 0.3, (100.0, 10.0)), (TE + 0.6, (72.0, 72.0))),
                      arm_b=K((T["rise1"], (-4.0, 8.0)), (T["rise1"] + 4.0, (92.0, 16.0)),
                              (TE - 0.3, (92.0, 16.0)), (TE + 0.6, (64.0, 80.0))),
                      bow=K((TE - 0.5, 0.0), (TE + 0.8, 0.35))),
            t_in=T["rise1"] - 1.0, t_out=T["chorus1"] + 0.5, fade=2.5, color=WARM, glow=MGLOW, seed=3,
            layout=_LAYOUT)
C2 = Figure(_walk(0.10, 0.52, TE - 3.4, TE - 0.1, tref=T["rise1"], bob=0.05, steps=3.2), CH, child=True,
            pose=dict(face=1.0, lean=K((TE - 3.4, 0.0), (TE - 2.6, 0.5), (TE - 0.3, 0.5), (TE + 0.4, 0.0)),
                      arm_f=K((TE - 1.0, (20.0, 30.0)), (TE, (125.0, 20.0))),
                      arm_b=K((TE - 1.0, (-20.0, 30.0)), (TE, (115.0, 25.0)))),
            t_in=TE - 3.6, t_out=T["chorus1"] + 0.5, fade=1.0, color=GOLD, glow=lambda t: 0.3 * BEAT(t), seed=4,
            layout=_LAYOUT)
FX_BLOOM2 = fx.Rings([(R.nearest_hit(TE, window=0.6), 1.0)], lambda t: place(TE, 0.55, 0.45, FIG_D),
                  radius=(0.5, 11.0), life=3.4, n=300, color="#FFE1B0", size=0.13)
# the living water: a band of light sweeping across, left to right, with spray
_wa, _wb = place(WASH0, -0.1, 0.45, 18.0), place(WASH0, 1.1, 0.45, 18.0)


class _Wave:
    """The living water's wave: a tall soft band of bright motes moving across the picture."""

    def __init__(self, n=1600, seed=23):
        rng = np.random.default_rng(seed)
        self.p = rng.random((n, 3))
        self.col = np.array([BR.lin(c) for c in ("#FFF6E2", "#BFE7F2", "#F7DCA0")])[rng.integers(0, 3, n)]

    def sample(self, t):
        if t < WASH0 - 0.5 or t > WASH1 + 1.5:
            return None
        u = float(np.clip((t - WASH0) / (WASH1 - WASH0), -0.05, 1.1))
        x = _wa + (_wb - _wa) * u
        pos = x + np.stack([(self.p[:, 0] - 0.5) * 2.2 + 0.6 * np.sin(self.p[:, 1] * 9 + t * 2),
                            (self.p[:, 1] - 0.5) * 11.0, (self.p[:, 2] - 0.5) * 3.0], axis=1)
        a = float(_ss(WASH0 - 0.5, WASH0 + 0.4, t) * (1 - _ss(WASH1, WASH1 + 1.5, t)))
        a *= 0.5 + 0.5 * R.env("strings", t)
        return dict(pos=pos.astype(np.float32), size=np.float32(0.09), color=self.col * 1.4,
                    alpha=np.full(len(pos), 0.7 * a, np.float32), kind="soft", twinkle=0.5)


FX_WAVE = _Wave()

# verse 2: the storm, Her warm hands, Her prayer -----------------------------------------------------------------
TD, TC, THN, TPR, TT = T["drop"], T["comfort"], T["hands"], T["prayer"], T["together"]
C3 = Figure(_path_keys(TD, (0, 0.42)), CH, child=True,
            pose=dict(face=1.0, kneel=K((TD + 2.0, 0.0), (TD + 6.0, 1.0), (T["feeble"] + 1.0, 1.0),
                                        (T["feeble"] + 5.0, 0.0)),
                      bow=K((TD + 2.0, 0.0), (TD + 6.0, 0.7), (TC + 2.0, 0.7), (TC + 6.0, 0.35),
                            (T["feeble"] + 1.0, 0.35), (T["feeble"] + 5.0, 0.0)),
                      arm_f=K((TD + 3.0, (8.0, 8.0)), (TD + 6.0, (30.0, 110.0)), (T["feeble"] + 4.0, (30.0, 110.0)),
                              (T["feeble"] + 7.0, (70.0, 40.0)), (T["chorus2"] - 2.0, (130.0, 20.0))),
                      arm_b=K((TD + 6.0, (24.0, 116.0)), (T["feeble"] + 4.0, (24.0, 116.0)),
                              (T["feeble"] + 7.0, (60.0, 50.0)), (T["chorus2"] - 2.0, (120.0, 25.0)))),
            t_in=TD + 1.0, t_out=T["chorus2"] + 4.0, fade=2.0, color=GOLD,
            glow=lambda t: 0.3 * BEAT(t) + 0.8 * float(_ss(T["feeble"] + 2, T["feeble"] + 8, t)), seed=5,
            layout=_LAYOUT)
M3 = Figure(_path_keys(TD, (TC - 2.0, 0.80), (TC + 3.0, 0.53)), MH, veil=True,
            pose=dict(face=-1.0, kneel=K((TC + 3.0, 0.0), (TC + 5.5, 0.7), (TPR - 3.5, 0.7), (TPR - 0.5, 0.0)),
                      arm_f=K((TC + 3.5, (8.0, 8.0)), (TC + 6.0, (68.0, 60.0)), (TPR - 3.0, (68.0, 60.0)),
                              (TPR - 0.5, (10.0, 10.0))),
                      pray=K((TPR - 0.5, 0.0), (TT - 0.2, 1.0), (T["chorus2"] - 1.0, 1.0), (T["chorus2"] + 1.5, 0.0)),
                      bow=K((TPR, 0.0), (TT, 0.25), (T["feeble"] + 6, 0.25), (T["chorus2"], 0.0))),
            t_in=TC - 2.5, t_out=T["chorus2"] + 4.0, fade=2.5, color=WARM, glow=MGLOW, seed=6, layout=_LAYOUT)
FX_WIND = fx.Rain(place(180.0, 0.5, 0.55, 16.0), (34.0, 16.0, 18.0), n=1300, speed=9.0, length=0.9, horizontal=True,
               amount=K((TD - 1.0, 0.0), (TD + 0.4, 1.0), (TC + 1.0, 1.0), (THN + 4.0, 0.0)),
               gust=soft(lambda t: max(R.hit("snare", t), R.hit("strings", t))), color="#C9B9C6", bright=0.45,
               clock=CLOCK, seed=29)
FX_HANDS = fx.Drawing("Consideration", lambda t: place(THN + 4.0, 0.49, 0.45, FIG_D + 4.0), 6.2, THN - 0.3,
                   T["imagine"] + 5.0, draw=3.0, fade=3.5, level=lambda t: R.env("choir", t) + 0.5 * BEAT(t),
                   pulse=BEAT)
FX_SHAFT = fx.Shaft(place(TT, 0.56, FY, FIG_D) + np.array([0.0, 0.0, -0.5]), height=16.0, radius=1.6,
                 amount=lambda t: float(_ss(TPR - 1.0, TT, t) * (1 - _ss(T["chorus2"] + 1.0, T["chorus2"] + 5.0, t)))
                 * (0.7 + 0.4 * R.env("choir", t) + 0.3 * max(R.build(t), 0.0)), clock=CLOCK)
FX_WARMTH = fx.Glow(lambda t: place(TC + 6.0, 0.505, 0.47, FIG_D + 1.0), size=0.8, color="#FFC98E",
                 level=lambda t: float(_ss(TC, TC + 5.0, t) * (1 - _ss(TPR, TPR + 4.0, t)))
                 * (0.6 + 0.6 * R.hit("timpani", t) + 0.3 * BEAT(t)))

# chorus 2: thanks; the nine round Mother and child; the end -------------------------------------------------
TG = T["repeat"]
M4 = Figure(_path_keys(TG, (0, 0.56)), MH, veil=True,
            pose=dict(face=-1.0, arm_f=K((TG + 2.0, (8.0, 8.0)), (TG + 3.5, (118.0, 40.0)), (TG + 8.0, (118.0, 40.0)),
                                         (TG + 9.5, (70.0, 70.0))),
                      arm_b=K((TG + 8.0, (-4.0, 8.0)), (TG + 9.5, (62.0, 80.0))), bow=K((TG + 2, 0.0), (TG + 3.5, 0.2))),
            t_in=T["mother2"] - 2.0, t_out=T["climax"] + 2.0, fade=2.5, color=WARM, glow=MGLOW, seed=7,
            layout=_LAYOUT)
C4 = Figure(_path_keys(TG, (0, 0.44)), CH, child=True,
            pose=dict(face=1.0, bow=K((TG - 0.8, 0.0), (TG + 0.6, 1.0), (TG + 7.5, 1.0), (TG + 9.0, 0.1)),
                      arm_f=K((TG - 0.8, (10.0, 10.0)), (TG + 0.6, (30.0, 120.0)), (TG + 8.0, (30.0, 120.0)),
                              (TG + 9.5, (120.0, 25.0))),
                      arm_b=K((TG - 0.8, (-6.0, 8.0)), (TG + 0.6, (22.0, 126.0)), (TG + 8.0, (22.0, 126.0)),
                              (TG + 9.5, (110.0, 30.0)))),
            t_in=T["mother2"] - 2.0, t_out=T["climax"] + 2.0, fade=2.5, color=GOLD, glow=lambda t: 0.4 * BEAT(t),
            seed=8, layout=_LAYOUT)
TCL = T["closing"]
FX_FIGS = [M1, C1, M2, C2, C3, M3, M4, C4]

# ------------------------------------------------------------------------------------- the words
WORD_DEPTH = 13.0
WY = 0.73


def _word(expr, t_in, r0, r1, t_out, **kw):
    tm = 0.5 * (r0 + r1)
    return dict(expr=expr, pos=tuple(place(tm, 0.5, WY, WORD_DEPTH)), em=PW.em_for(_LAYOUT, tm, WORD_DEPTH, 88.0),
                t_in=t_in, t_read0=r0, t_read1=r1, t_out=t_out, pill=True, **kw)


WORDS = PW.Words([
    _word("Apology", TA - 1.0, TA + 0.6, TA + 9.4, TA + 11.0, arrive="reveal", leave="rise"),
    _word("Inclusiveness", TE - 0.4, TE + 0.9, WASH0 + 1.8, WASH0 + 3.4, arrive="reveal", leave="wind"),
    _word("Consideration", THN + 2.2, THN + 4.0, T["imagine"] - 0.4, T["imagine"] + 1.4, arrive="palm",
          leave="petals"),
    _word("Encouragement", TT - 1.4, TT + 0.4, T["feeble"] + 6.5, T["feeble"] + 8.5, arrive="shaft", leave="rise"),
    _word("Gratitude", TG - 0.6, TG + 0.9, T["nine"] - 0.2, T["nine"] + 1.6, arrive="petals", leave="arch"),
], face="camera", camera=_LAYOUT)


def _focus_default(t):
    for f in (M1, M2, M3, M4):
        if f.t_in + 1.0 <= t <= f.t_out - 1.0:
            return f.path(t) + np.array([0.0, 1.2, 0.0])
    if H_ARRIVE0 <= t <= B1 + 1.0:
        return place(t, 0.5, 0.53, HEART_D)
    return place(t, 0.5, 0.5, 15.0)


CAMERA = _rig(focus=lambda t: WORDS.focus_point(t, _focus_default), aperture=0.10, handheld=0.04, cls=MusicRig)

# ------------------------------------------------------------------------- living detail moved by the music
CENTER = place(150.0, 0.5, 0.5, 16.0)
# far: the memory river across the sky (strings), runners on violin and harp notes
_run = np.vstack([R.hits("violins", smin=0.3), R.hits("harp", smin=0.3)])
FX_RIVER = fx.River(place(60.0, -0.2, 0.80, 40.0), place(60.0, 1.2, 0.86, 40.0), n=2200, width=1.6, amp=2.2,
                 level=lambda t: 0.25 + 0.75 * R.env("strings", t) * (0.5 + 0.5 * R.slow(t)) + 0.4 * DOWN(t),
                 swell=lambda t: R.env("low_strings", t), runners=_run, clock=CLOCK, flow=lambda t: 0.6 * R.cum("strings", t),
                 show=lambda t: float(_ss(T["swell"] - 4.0, T["swell"] + 4.0, t)
                                      * (1 - 0.7 * _ss(TD - 0.5, TD + 2.0, t) * (1 - _ss(T["imagine"], T["imagine"] + 6, t)))
                                      * (1 - 0.8 * _ss(TCL_, TCL_ + 5.0, t))))
# middle: fireflies of light (violins sparkle, piano lights), the breath of the beat
FX_FIREFLIES = fx.Field(CENTER, (30.0, 16.0, 22.0), 700, (GOLD, "#FFE8B8", "#F3A49A"), size=(0.04, 0.10),
                     drift=(0.25, 0.18, 0.0), sway=0.8, level=lambda t: 0.25 + 0.75 * R.slow(t),
                     glint=lambda t: max(R.hit("violins", t), 0.7 * R.hit("piano", t)), glint_share=0.35,
                     size_k=lambda t: 1.0 + 0.35 * BEAT(t), clock=CLOCK, seed=31, twinkle=0.5)
# near: petals and bokeh passing close to the camera (cymbals make them glint; loudness brings more)
FX_PETALS = fx.Field(np.array([0.0, 5.5, 13.0]), (16.0, 9.0, 6.0), 260, (ROSE, "#F2B25E", "#EE62A6", "#FBE3D6"),
                  size=(0.06, 0.14), drift=(0.35, -0.22, 0.05), sway=0.9, kind="petal",
                  level=lambda t: R.slow(t) * float(_ss(T["chorus1"] - 2, T["chorus1"] + 2, t)
                                                    * (1 - _ss(TD - 1, TD + 1, t))
                                                    + _ss(T["chorus2"] - 2, T["chorus2"] + 2, t)
                                                    * (1 - 0.6 * _ss(T["fade"] - 4, T["fade"] + 6, t))),
                  glint=lambda t: R.hit("cymbal", t), glint_share=0.5, clock=CLOCK, seed=37, alpha=0.9, twinkle=0.2)
FX_BOKEH = fx.Field(np.array([0.0, 4.5, 15.5]), (14.0, 8.0, 3.0), 40, (ROSE, GOLD, "#FFE1C4"), size=(0.25, 0.5),
                 drift=(0.12, 0.05, 0.0), sway=0.6, level=lambda t: 0.35 + 0.5 * R.slow(t) + 0.6 * DOWN(t),
                 glint=lambda t: R.hit("cymbal", t), glint_share=0.6, clock=CLOCK, seed=41, alpha=0.5, dof=True)
# lanterns of light that rise in the orchestral swell of chorus 1 and in chorus 2 (the strings lift them)
FX_LANTERNS = fx.Field(CENTER + np.array([0.0, 2.0, -6.0]), (34.0, 18.0, 14.0), 160, (GOLD, ORANGE, ROSE),
                    size=(0.12, 0.26), drift=(0.05, 0.55, 0.0), sway=0.5,
                    level=lambda t: R.env("strings", t) * float(_ss(T["orch"] - 4, T["orch"], t) * (1 - _ss(T["settle1"] + 6, TD, t))
                                                                + _ss(T["nine"] - 4, T["nine"], t) * (1 - _ss(T["pause"], T["closing"], t))),
                    glint=lambda t: R.hit("violins", t), clock=CLOCK, seed=43, alpha=0.9, twinkle=0.6)
# the heartbeat: rings of light from the heart of each scene on timpani and deep drum hits
_ring_hits = R.hits("timpani", smin=0.3)
_ring_hits = np.column_stack([_ring_hits[:, 0], _ring_hits[:, 1] * np.array([0.35 + 0.65 * R.slow(x) for x in _ring_hits[:, 0]])])


def _ring_center(t):
    for f in (M1, M2, M3, M4):
        if f.t_in + 1.0 <= t <= f.t_out - 0.5:
            return f.path(t) + np.array([-0.4, 1.1, 0.0])
    return place(t, 0.5, 0.53, HEART_D)


FX_RINGS = fx.Rings(_ring_hits, _ring_center, radius=(0.3, 5.5), life=1.4, n=150, color="#F7C873", size=0.075,
                 gain=lambda t: 0.6 + 0.4 * R.slow(t))
# snare and accent sparks at a keepsake, harp droplets from above
FX_SPARKS = fx.Bursts(R.hits("snare", smin=0.3), lambda i, ht: place(ht, 0.12 + 0.76 * ((i * 0.618) % 1.0),
                                                                    0.45 + 0.45 * ((i * 0.7548) % 1.0), 18.0),
                   n=36, speed=2.6, life=1.1, size=0.05)
FX_DROPS = fx.Bursts(R.hits("harp", smin=0.35), lambda i, ht: place(ht, 0.1 + 0.8 * ((i * 0.4142) % 1.0), 0.92, 20.0),
                  n=10, speed=0.5, life=1.6, colors=("#FFF4DA", "#BFE7F2"), gravity=3.0, size=0.045, seed=47)
# the big moments: bursts of light and nine-colour hearts exactly on the measured hits
FX_BIG = fx.Bursts([(B1, 1.0), (T["burst2"], 1.0), (T["emblem_hit"], 1.0), (T["final_hit"], 1.0)],
                lambda i, ht: place(ht, 0.5, 0.53, 16.0), n=320, speed=8.0, life=3.0,
                colors=PW.NINE + [GOLD], gravity=0.4, size=0.06, seed=53)
TB2 = T["burst2"]
_intro = np.vstack([R.hits(f, 0.6, T["verse1"] - 1.0, 0.4) for f in ("harp", "violins", "piano", "cymbal", "timpani")])
_intro = _intro[np.argsort(-_intro[:, 1])]
_pick = []
for ht, st in _intro:
    if all(abs(ht - q) > 1.6 for q, _ in _pick):
        _pick.append((ht, st))
_pick = sorted(_pick)[:12]
FX_SHOOT = fx.ShootingStars(_pick, lambda i: place(5.0, 0.15 if i % 2 == 0 else 0.85, 0.86 - 0.04 * (i % 3), 30.0),
                            span=(16.0, -4.0, 0.0), life=1.4)
FX_TITLE_HEART = BR.HeartForm(tuple(place(5.0, 0.5, 0.83, 18.0)), size=1.9, face="camera", camera=CAMERA, n=900,
                              scatter=6.0, t0=0.4, t1=3.2, hold=8.2, release=2.2, then="up", fill=True,
                              color=[GOLD, "#E25F70", "#F2B25E", "#EE62A6"], point=0.06)

PIECES = [
    ("rain", FX_RAIN), ("wind", FX_WIND), ("splash", FX_SPLASH), ("bloom1", FX_BLOOM1), ("bloom2", FX_BLOOM2), ("wave", FX_WAVE),
    ("flame", FX_FLAME), ("warmth", FX_WARMTH), ("hands", FX_HANDS), ("shaft", FX_SHAFT),
    ("river", FX_RIVER), ("fireflies", FX_FIREFLIES), ("petals", FX_PETALS), ("bokeh", FX_BOKEH), ("lanterns", FX_LANTERNS),
    ("rings", FX_RINGS), ("shooting", FX_SHOOT), ("title heart", FX_TITLE_HEART), ("sparks", FX_SPARKS), ("drops", FX_DROPS), ("big", FX_BIG),
    ("apology hearts", BR.HeartDrift(WORDS["Apology"], TA + 1.5, TA + 8.8, color="Apology", rate=4.0, life=3.0,
                                     rise=0.5, spread=0.9, size=(0.09, 0.18), style="sparkle")),
    ("prayer hearts", BR.HeartDrift(WORDS["Encouragement"], TT + 1.0, T["feeble"] + 6.0, color="Encouragement",
                                    rate=5.0, life=3.0, rise=0.5, spread=0.9, size=(0.09, 0.18), style="sparkle")),
    ("thanks hearts", BR.HeartDrift(WORDS["Gratitude"], TG + 1.5, T["nine"] - 0.6, color="Gratitude", rate=4.0,
                                    life=3.0, rise=0.5, spread=0.9, size=(0.09, 0.18), style="sparkle")),
    ("engraved heart", BR.HeartForm(tuple(place(T["heart1"], 0.5, 0.53, HEART_D - 0.5)), size=2.2, face="camera",
                                    camera=CAMERA, n=220, scatter=6.0, t0=T["heart1"] - 2.0, t1=T["heart1"],
                                    hold=B1 - T["heart1"], release=1.2, then="burst", color=[ROSE, GOLD, ORANGE, ROSE],
                                    point=0.08)),
    ("chorus hearts", BR.Hearts("sparkle", n=50, center=tuple(place(140.0, 0.5, 0.58, 15.0)), box=(20.0, 9.0, 8.0),
                                colors="nine", t0=B1 - 0.3, t1=TD - 0.5, fade=3.0)),
    ("chorus2 heart", BR.HeartForm(tuple(place(T["heart2"] + 4.0, 0.5, 0.55, 14.0)), size=3.6, face="camera",
                                   camera=CAMERA, n=360, scatter=10.0, t0=T["heart2"] - 3.0, t1=T["heart2"],
                                   hold=9.0, release=2.0, then="up", color="nine",
                                   point=0.085)),
    ("petal hearts", BR.Hearts("petal", n=44, center=tuple(place(290.0, 0.5, 0.5, 14.0)), box=(22.0, 10.0, 8.0),
                               drift=(0.5, -0.12, 0.1), colors=[ROSE, GOLD, "#EE62A6", "#F2B25E"],
                               t0=T["chorus2"], t1=T["pause"], fade=3.0)),
]
# chorus 2: on the cymbal swell every memory flies back in from behind the viewer
_rush = np.random.default_rng(77)
FX_RUSH = []
for k in range(16):
    tgt = _slot(_rush, k)                                    # round the edges: the middle stays for the people
    d = 14.0 + 18.0 * _rush.random()
    p0 = place(TB2, 0.5 + 0.35 * (tgt[0] - 0.5), 0.55 + 0.35 * (tgt[1] - 0.5), 40.0)
    p1 = place(TB2, tgt[0], tgt[1], d)

    def _p(t, p0=p0, p1=p1, k=k):
        u = 1.0 - (1.0 - float(np.clip((t - TB2) / (2.2 + 0.08 * k), 0, 1))) ** 3     # thrown out on the hit
        return p0 + (p1 - p0) * u + np.array([0.0, 0.25 * np.sin(0.3 * CLOCK(t) + k), 0.0]) * u
    FX_RUSH.append(Memory(NINE[k % 9], _p, 0.105 * d + 0.6, t_in=TB2 - 0.05, t_out=T["nine"] + 6.0 + 0.4 * k, fade=2.5,
                       roll=float(_rush.normal(0, 8)), spin=0.25 * (1 if k % 2 else -1), seed=700 + k,
                       n=(1000, 400, 1000), layout=_LAYOUT, wash=lambda t: 1.0,
                       notes=[(h, s) for h, s in R.hits("piano", TB2, T["nine"] + 6, 0.25)][k % 6::6]))
# the nine practices draw themselves in light round Mother and child, one on each downbeat pair
_ring = [(0.5 + 0.37 * np.cos(a), 0.53 + 0.32 * np.sin(a)) for a in np.radians(np.linspace(90, 90 - 320, 9))]
_downs = R.downbeats[R.downbeats >= T["nine"] - 0.05]
PRACTICE_FX = []
for _k, _name in enumerate(NINE):
    # nine entrances on downbeats spread over the window before the climax, so the ring is whole before it fades
    _win = _downs[_downs <= T["climax"] - 8.0]
    _t0 = float(_win[int(round(_k * (len(_win) - 1) / 8.0))]) if len(_win) >= 9 else T["nine"] + 2.5 * _k
    _x, _y = _ring[_k]
    PRACTICE_FX.append(BR.Traced(_name, style="sparks", pos=tuple(place(_t0 + 1.5, _x, _y, 18.0)), size=2.9,
                                 camera=CAMERA, t0=_t0, dur=1.4, hold=max(T["climax"] - _t0 - 1.0, 3.0), out=2.0,
                                 intensity=0.85))
# the climax: every memory's light gathers into one great heart of the nine colours, whole on the loudest hit,
# held, and on the last "I love You Mother" it bursts into light (the emblem itself comes from the world at the end)
CLIMAX_HEART = BR.HeartForm(tuple(place(T["emblem"] + 2.0, 0.5, 0.56, 15.0)), size=4.8, face="camera", camera=CAMERA,
                            n=700, scatter=14.0, t0=T["emblem_hit"] - 5.5, t1=T["emblem_hit"],
                            hold=T["final_hit"] - T["emblem_hit"], release=2.2, then="burst", color="nine", point=0.1)

# ------------------------------------------------------------------------------- the ending (as the promo)
# The music resolves after the grand pause: the Earth forms out of the night, the nine expression lights circle it,
# it turns into the globe of the emblem (ring, grid, hearts and olive branches forming in place), and the emblem
# glides up into the end card, settled well before the 15 second calm hold (p3d.brand.Finale and
# master_brand.SymbolSwirl, the promo's own pieces).
from p3d.master_brand import SymbolSwirl  # noqa: E402

EARTH_AT = place(TCL + 6.0, 0.5, 0.55, 34.0)
EARTH_R = 4.6
FINALE = BR.Finale(pos=tuple(EARTH_AT), radius=EARTH_R, camera=CAMERA, look="night", t_world=TCL + 0.4, spin=6.0,
                   front=-110.0, hearts=False, t_settle=(TCL + 8.2, TCL + 9.8), t_logo=(TCL + 9.4, TCL + 11.8),
                   shrink=0.72, bloom=False, end=dict(t=(TCL + 12.0, TCL + 13.8), ride=(0.5, 0.66, 20.0), frac=0.28),
                   logo=dict(reflect=False), n=40000)
SWIRL = SymbolSwirl(EARTH_AT, EARTH_R, BR.LABELS, [BR.EXPRESSION_COLORS[n] for n in BR.LABELS], TCL + 0.8,
                    TCL + 9.4, CAMERA, scale=FINALE.scale, size=0.5, orbit=(2.4, 1.7), rise=(-0.3, 0.4), turns=0.9,
                    n=700, life=1.4, bright=0.9, glow_world=0.7)
END_CARD_IN = TCL + 13.4


class _Pulse:
    """Wraps a point set: its light follows a music signal (the nine practices shine on every beat)."""

    def __init__(self, inner, sig):
        self.inner, self.sig = inner, sig
        self.wants_camera = getattr(inner, "wants_camera", False)

    def sample(self, t, cam=None):
        res = self.inner.sample(t, cam) if self.wants_camera else self.inner.sample(t)
        if res is None:
            return None
        g = float(self.sig(t))
        out = []
        for b in (res if isinstance(res, (list, tuple)) else [res]):
            if b is None:
                continue
            b = dict(b)
            b["color"] = np.asarray(b.get("color", (1.0, 1.0, 1.0)), np.float32) * g
            out.append(b)
        return out


def _setup(scene):
    import os
    skip = set(filter(None, os.environ.get("S03_SKIP", "").split(",")))    # review aid: leave pieces out
    _add = scene.add
    scene.add = lambda name, *a, **kw: None if name.split(" ")[0] in skip else _add(name, *a, **kw)
    WORDS.add_to(scene)
    for name, s in PIECES:
        scene.add(name, s, reflect=False)
    for i, f in enumerate(FX_FIGS):
        scene.add("figure %d" % i, f, reflect=False)
    for i, c in enumerate(FX_CARDS + FX_HEART_CARDS + FX_CAROUSEL + FX_RUSH):
        scene.add("keepsake %d" % i, PW.KeepClear(c, WORDS), reflect=False)
    for i, s in enumerate(PRACTICE_FX):
        scene.add("practice %d" % i, _Pulse(s, lambda t: 1.0 + 0.6 * BEAT(t) + 0.4 * DOWN(t)), reflect=False)
    scene.add("climax heart", _Pulse(CLIMAX_HEART, lambda t: 1.0 + 0.35 * BEAT(t) + 0.3 * R.hit("timpani", t)),
              reflect=False)
    FINALE.add_to(scene)
    scene.add("swirl", SWIRL, reflect=False)
    import titles                                   # the song's own cards (title, corner logo, end card)
    from songs.s03_rich_kit.cards import Cards
    titles.Titles = Cards
    WORDS.check(CAMERA, need_all=False, calm=0.335)


# ------------------------------------------------------------------------------------------- the world
_KEEP = dict(base="dusk", sky_top="#170c10", sky_mid="#4a2b2e", sky_hor="#b97c66", sun_color="#ffcf9c", sun_int=0.40,
             sun_el=9.0, sun_az=200.0, sun_size=4.0, sun_disc=0.0, sun_glow=1.2, stars=0.0, milky=0.0, clouds=0.30,
             cloud_speed=0.4, hills=0.0, haze=0.85, haze_color="#9c6656", mist=0.9, mist_height=6.0,
             mist_color="#a06a5c", water="#3a2220", mirror=0.15, mirror_min=0.1, ripple=0.3, rays=0.22, dust=0.7,
             dust_color=GOLD, dust_color2="#f3a49a", bokeh=0.9, floats=0.0, lanterns=0.0)
LOOKS = dict(
    keepsake=_KEEP,
    asleep=dict(_KEEP, sky_top="#03061a", sky_mid="#121638", sky_hor="#4a2c5e", sun_int=0.10, sun_glow=0.5,
                sun_color="#c9a6e8", haze=0.5, haze_color="#2e2448", mist=0.6, mist_color="#3a2c56", rays=0.03,
                dust=0.35, stars=0.85, milky=0.25, clouds=0.15),
    endnight=dict(_KEEP, sky_top="#040820", sky_mid="#1c1a44", sky_hor="#6a4268", sun_int=0.14, sun_glow=0.6,
                  sun_color="#ffcfae", haze=0.55, haze_color="#3a2c50", mist=0.6, mist_color="#46345a", rays=0.06,
                  dust=0.4, stars=0.8, milky=0.2, clouds=0.12),
    rain=dict(_KEEP, sky_top="#0e080e", sky_mid="#2e1e26", sky_hor="#6e4a4c", sun_int=0.2, sun_glow=0.8,
              haze_color="#5e4048", mist_color="#644650", rays=0.06, dust=0.35, clouds=0.55),
    memory=dict(_KEEP, haze=0.95, sky_hor="#c48a6e", rays=0.26, dust=0.85),
    golden=dict(_KEEP, sky_top="#20120e", sky_mid="#6a4026", sky_hor="#f0b070", sun_int=0.6, sun_glow=1.5,
                haze_color="#b8845a", mist_color="#c09060", rays=0.38, dust=0.9),
    glow=dict(_KEEP, sky_top="#22121a", sky_mid="#6a3a3c", sky_hor="#d4957a", sun_int=0.45, sun_glow=1.15,
              haze_color="#b07462", mist_color="#b47866", rays=0.30, dust=0.85),
    storm=dict(_KEEP, sky_top="#05060c", sky_mid="#1a1a2a", sky_hor="#4c4256", sun_int=0.08, sun_glow=0.4,
               haze_color="#3e3a4c", mist_color="#46405a", rays=0.02, dust=0.2, clouds=0.8, cloud_speed=2.2),
    violet=dict(_KEEP, sky_top="#140c1e", sky_mid="#3e2846", sky_hor="#b4768c", sun_int=0.35, sun_glow=1.1,
                haze_color="#7e5a7a", mist_color="#86607e", rays=0.3, dust=0.6),
    dawn=dict(_KEEP, sky_top="#26121c", sky_mid="#6a3848", sky_hor="#d8957a", sun_int=0.42, sun_glow=1.1,
              sun_el=9.0, haze=0.75, haze_color="#9e6a5c", mist_color="#a87062", rays=0.32, dust=0.9),
    radiant=dict(_KEEP, sky_top="#2a141a", sky_mid="#743c46", sky_hor="#e0a07e", sun_int=0.48, sun_glow=1.15,
                 sun_el=9.0, haze=0.75, haze_color="#a06858", mist_color="#a87060", rays=0.38, dust=0.95),
)
LOOK = [(0.0, "asleep"), (T["swell"], "keepsake", 5.0), (T["verse1"], "rain", 3.0), (TA + 5.0, "keepsake", 5.0),
        (T["gather"], "memory", 4.0), (T["rise1"], "keepsake", 3.0), (WASH0 + 4.0, "golden", 8.0),
        (T["chorus1"], "glow", 3.0), (T["settle1"], "keepsake", 8.0), (TD, "storm", 1.0), (TC + 3.0, "rain", 6.0),
        (THN + 2.0, "keepsake", 6.0), (TPR, "violet", 5.0), (T["chorus2"], "dawn", 2.5), (T["nine"], "glow", 4.0),
        (T["climax"], "radiant", 5.0), (T["pause"], "glow", 1.4), (TCL + 1.5, "endnight", 5.0)]


def _react_world(s, t):
    """The sky, the haze, the light and the air move with the music (not one global pulse: each instrument has
    its own part of the world)."""
    bt, dn, sl, ld = BEAT(t), DOWN(t), R.slow(t), R.loud(t)
    s = dict(s)
    s["dust"] *= 0.8 + 0.25 * sl + 0.35 * bt + 0.3 * R.env("violins", t)
    s["bokeh"] *= 0.85 + 0.5 * dn + 0.6 * R.hit("cymbal", t)
    s["rays"] *= 0.7 + 0.5 * R.env("low_strings", t) + 0.3 * max(R.build(t), 0.0)
    s["sun_int"] *= 0.85 + 0.2 * sl + 0.12 * R.hit("timpani", t) * sl
    s["sun_glow"] *= 0.9 + 0.2 * R.env("choir", t) + 0.08 * ld
    s["mist"] *= 0.9 + 0.25 * R.env("bass", t)
    s["haze"] *= 0.92 + 0.1 * R.env("bass", t)
    # (cloud_speed is not moved by the music: the sky shader multiplies it by the whole elapsed time, so changing it
    # would slide the clouds back and forth instead of speeding them; each look keeps its own steady speed)
    s["exposure"] *= 0.97 + 0.04 * bt + 0.04 * R.hit("timpani", t) * sl + 0.03 * R.hit("cymbal", t)
    if T["pause"] + 0.2 < t < T["closing"]:
        s["exposure"] *= 1.0 - 0.12 * float(_ss(T["pause"], T["pause"] + 0.6, t))
    s["_beat"] = 0.0
    return s


_orig_state = _world.World.state


def _state(self, t):
    s = _orig_state(self, t)
    if getattr(self, "_s03_rich", False):
        s = _react_world(s, t)
    return s


_world.World.state = _state


_WORLD_CFG = WORDS.world(dict(look=LOOK, looks=LOOKS, arch=None))
_orig_init = _world.World.__init__


def _init(self, cfg=None):
    _orig_init(self, cfg)
    self._s03_rich = cfg is _WORLD_CFG or (isinstance(cfg, dict) and cfg.get("look") is LOOK)


_world.World.__init__ = _init

# the song's cards (s03_rich_kit/cards.py): the title card, the bottom left corner logo now and then (never over
# the people or the words), and the end card under the emblem the finale builds
_SIG = [(14.5, 23.0), (52.0, 62.0), (127.0, 139.0), (160.0, 171.0), (211.0, 219.0), (256.0, 267.0), (300.0, 311.0)]
TITLES = dict(
    opening=dict(t_end=12.0, y=0.40, palette="night", dissolve=2.2, build=0.0, build_from=0.3, build_to=3.2),
    signature=dict(windows=[w for a, b in _SIG for w in ((a, b, "bl", "night:logo"),
                                                          (a + 1.0, b - 1.0, "bl", "night:text", 1.5, 1.5))],
                   protect=dict(keep=0.6, blur=30.0, gain=10.0)),
    end_card=dict(t_in=END_CARD_IN, y=0.57, fade=1.8, reveal="sweep"),
)

P3D = dict(
    camera=CAMERA,
    world=_WORLD_CFG,
    setup=_setup,
    # one-frame attacks, so each flash peaks on its measured hit's own frame
    bursts=[dict(t=TB2, strength=0.22, rise=0.017, fall=1.2, color="#ffe8cc"),
            dict(t=T["emblem_hit"], strength=0.22, rise=0.017, fall=1.5, color="#fff0d8"),
            dict(t=B1, strength=0.12, rise=0.017, fall=0.9, color="#ffe0c8"),
            dict(t=T["final_hit"], strength=0.15, rise=0.017, fall=1.2, color="#fff0d8")],
)

# live show cues (engine/live.py and the show software: tools/s03_react/cues.py writes cues.csv and cues.py):
# each part of the story, from the measured section and phrase times. Loop ends None: each plays on.
CUES = [("Intro: memories wake", 0.0, None), ("Verse 1: the rain and the Apology", T["verse1"], None),
        ("Gathering memories", T["gather"], None), ("The welcome and the living water", T["rise1"], None),
        ("Chorus 1: the heart of memories", T["chorus1"], None), ("Chorus 1: lanterns", T["orch"], None),
        ("Verse 2: the storm", T["drop"], None), ("Her warm hands", T["hands"], None),
        ("Her prayer", T["prayer"], None), ("Chorus 2: every memory returns", T["chorus2"], None),
        ("Gratitude", T["repeat"], None), ("The nine practices", T["nine"], None),
        ("Climax: the heart of nine colours", T["climax"], None), ("Grand pause", T["pause"], None),
        ("Ending: the world becomes the emblem", T["closing"], None),
        ("Calm hold", MUSIC, None)]

