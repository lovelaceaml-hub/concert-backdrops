"""Song 09, Let's Save the World (songbook 335): the concert film, "From one home to the whole world".

The campaign design (project-docs/concert-bible/songs/s09.md, bible section 0: "Where a mother's love reaches,
peace settles"; Anthony approved all designs on 2026-12-02 and asked for the films without waiting). It shares
only plumbing with earlier Song 9 work (the music data and its reaction module, the shared bookends).

THE IDEA: a mother's love begins at one small home with a carnation in its window; its kind words travel out as
speech bubbles in many languages, to the next house, the village, the countryside, a struggling town, until
every land is in flower and the shared ending gathers the world into the emblem (the heart holding the globe).

  0:00  title card (shared bookends); it dissolves into warm bright day over a green hill and one small home
  0:28  verse 1: close by the home, the carnation in its window opens with the piano; the other houses are pale
  1:00  the first kind word drifts to the neighbour's door; that garden blossoms; GREETING
  1:10  the words go house to house through the village, one after another on the downbeats
  1:55  chorus 1: the thanks come back to the first home; the whole village in flower; GRATITUDE
  2:09  interlude: high over the hills; bubbles set out toward the other villages
  2:21  verse 2: a far town under a grey shade; the bubbles reach it slowly, against the wind
  2:52  the words reach it; the shade lifts in a rain of light; INCLUSIVENESS
  3:06  chorus 2: high over the countryside, villages everywhere bursting into flower
  3:48  the pause: two streams of bubbles from two towns meet on one road
  3:50  last chorus: one stream waits and lets the other pass; CONCESSION on the 4:02 peak; every land blossoms
  4:17  the camera climbs; the shared Earth-to-emblem ending and the pastel end card; the 15 s calm hold

THE MUSIC (a solo piano; engine/music_react_s09.py), as one piece, not an effect per note: the beat and phrasing
are the breeze (bubbles bob, petals drift, windows breathe); downbeats send the words house to house in the
village; the left hand and the loudness set how far the love has spread and how high the camera goes; the
ringing sustain makes the blossoms sparkle; the big moments only on real musical moments (the carnation opening,
each of the four words, the shade lifting, every land flowering on the 4:02 peak).

Music: the soloist recording (catalog s09, 275.736 s), padded to 276.0 s, then the 15 s calm hold; cut from Drive
in the render job (drive_audio=1u4LgRODeqrMaKpdMDjkAVinLjF9QW2-l@0+291), never committed.
"""
import json
import math
import os

import numpy as np

import songs.s03_original as _base

HERE = os.path.dirname(os.path.abspath(__file__))
S = {k: float(v) for k, v in json.load(open(os.path.join(HERE, "s09_sync.json")))["marks"].items()}
MUSIC_LEN, HOLD = 276.0, 15.0
TOTAL = MUSIC_LEN + HOLD
PEAK = S["peak"]
OPEN_T = S["globe"]                 # the verse begins: the carnation opens
GREET_T = S["call"] + 1.0           # the first word reaches the neighbour
GRAT_T = S["chorus1"] + 0.5         # the thanks come back
INCL_T = S["enc_form"]              # the words reach the grey town
CONC_T = PEAK - 2.5                 # "Please, after you." readable on the peak
CLIMB = S["ending"]
END_WORLD = CLIMB + 4.8

_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = S["last_note"]
_base.SONG_END = MUSIC_LEN
_base.FADE = _base.Track([(0.0, 0.0), (1.0, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.WAVES = []
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_PH = {p["label"]: p for p in _base.PHRASES}
for _lab, _t, _col, _size, _read in [("Greeting", GREET_T, "#EA5A5E", 176, 7.0),
                                     ("Gratitude", GRAT_T, "#E39A3B", 128, 8.0),
                                     ("Inclusiveness", INCL_T, "#4AA84A", 156, 7.0),
                                     ("Concession", CONC_T, "#4F9FEA", 170, 8.0)]:
    _PH[_lab].update(form=_t, hold=_t + 3.0 + _read, star=1e9, color=_col, glow="#ffffff", size=_size,
                     arrive=_t + 3.0 + _read + 2.5)
_base.CREDIT.update(t_in=1e9, t_full=1e9 + 1.0, t_move=1e9 + 2.0, t_rest=1e9 + 3.0)
from songs.s03_original import *  # noqa: E402,F401,F403

import music_react_s09 as MR  # noqa: E402
from p3d import brand as _BR  # noqa: E402,F401  (loads brand before brand_world)
from p3d.api import Frame, show  # noqa: E402
from p3d.brand_world import _day  # noqa: E402
from p3d.camera import Rig, fly  # noqa: E402

AUDIO_FILE = "audio/full/s09.mp3"
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = S["last_note"]
SONG_END = MUSIC_LEN
BOTTOM_CALM = TEXT_SHADOW = SKYLINE_LANTERN = 0.0
FADE, EXPOSURE = _base.FADE, _base.EXPOSURE

R = MR.get()
R.mute = [(S["pause"], S["last_chorus"])]
WARM = ["#F2875A", "#EE8FA8", "#F6CE46", "#7CC46E", "#9FB4F2", "#EA5A5E", "#F2B25E", "#5ABA5A", "#62B2FA"]
BUBBLE_COL = ["#E8606A", "#E98AA6", "#E3A23E", "#5FB062", "#6E9FE6", "#E37A50", "#B47FE0"]


def _sc(a, b, t):
    u = np.clip((np.asarray(t, float) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _s(a, b, t):
    return float(_sc(a, b, t))


def _win(a, b, t, fin=1.0, fout=1.0):
    return _s(a - fin, a, t) * (1.0 - _s(b, b + fout, t))


def live(t):
    return (1.0 - 0.85 * _win(S["pause"], S["last_chorus"] - 0.3, t, 0.4, 0.3)) * (1.0 - 0.8 * _s(
        S["last_note"] - 2.0, MUSIC_LEN, t))


def breeze(t):
    """The breeze that carries the words and the petals: the beat and the phrasing."""
    return 0.5 + 0.5 * live(t) * (0.6 * R.env("harmonic", t) + 0.4 * R.beat(t))


def ground(x, z):
    """Gently rolling green country; the first home sits on a low hill."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    return (1.2 + 1.0 * np.sin(x * 0.021) * np.cos(z * 0.017) + 0.6 * np.sin(x * 0.053 + z * 0.031)
            + 2.5 * np.exp(-(x ** 2 + z ** 2) / 600.0))


# ------------------------------------------------------------------------------------------- the places
HOME = np.array([0.0, 0.0, 0.0])
GREY = np.array([150.0, 0.0, -330.0])           # the struggling town under the grey shade
MEET_L, MEET_R = np.array([-150.0, 0.0, -430.0]), np.array([150.0, 0.0, -430.0])
MEET = np.array([0.0, 0.0, -430.0])


def _places():
    """Every house (position, yaw, scale, cluster) and its cluster centres. Cluster 0 is the first home alone,
    1 the village round it, 2 the grey town, 3 and 4 the two towns of the meeting road, 5.. the countryside."""
    r = np.random.default_rng(17)
    houses, centres = [], []

    def add_cluster(c, n, spread, scale, avoid=None):
        k = len(centres)
        centres.append(np.asarray(c, float))
        for _ in range(n):
            for _try in range(40):
                p = np.asarray(c, float) + np.array([r.normal(0, spread), 0.0, r.normal(0, spread)])
                if avoid is not None and np.linalg.norm(p - avoid) < 7.0:
                    continue
                if all(np.linalg.norm(p - h[0]) > 4.0 * scale for h in houses):
                    break
            houses.append((p, r.uniform(-0.6, 0.6), scale * r.uniform(0.9, 1.1), k))

    centres.append(HOME.copy())
    houses.append((HOME.copy(), 0.0, 1.0, 0))
    k = len(centres)                                   # the village
    centres.append(np.array([-2.0, 0.0, -30.0]))
    houses.append((np.array([-9.0, 0.0, -10.0]), 0.35, 1.0, k))      # the neighbour
    for _ in range(19):
        for _try in range(60):
            a, d = r.uniform(-math.pi, math.pi), r.uniform(14.0, 46.0)
            p = np.array([-2.0 + d * math.sin(a), 0.0, -24.0 - d * math.cos(a) * 0.8])
            if np.linalg.norm(p) > 9.0 and all(np.linalg.norm(p - h[0]) > 5.5 for h in houses):
                break
        houses.append((p, r.uniform(-0.8, 0.8), r.uniform(0.9, 1.1), k))
    add_cluster(GREY, 22, 12.0, 1.6)
    add_cluster(MEET_L, 14, 11.0, 1.6)
    add_cluster(MEET_R, 14, 11.0, 1.6)
    while len(centres) < 34:
        a, d = r.uniform(-math.pi * 0.95, math.pi * 0.95), r.uniform(110.0, 560.0)
        c = np.array([d * math.sin(a), 0.0, -230.0 - d * math.cos(a) * 0.7])
        if min(np.linalg.norm(c - q) for q in centres) < 60.0:
            continue
        add_cluster(c, int(r.integers(5, 10)), 9.0, 1.7)
    P = np.array([h[0] for h in houses])
    P[:, 1] = ground(P[:, 0], P[:, 2])
    return P, np.array([h[1] for h in houses]), np.array([h[2] for h in houses]), np.array([h[3] for h in houses]), \
        np.array(centres)


H_POS, H_YAW, H_SCALE, H_CL, CENTRES = _places()
NH = len(H_POS)


def _reach_times():
    """When the love reaches each house (the words arrive and its garden flowers)."""
    rt = np.full(NH, 1e9)
    rt[0] = -100.0
    vill = np.where(H_CL == 1)[0]
    d = np.linalg.norm(H_POS[vill] - H_POS[0], axis=1)
    order = vill[np.argsort(d)]
    rt[order[0]] = GREET_T                              # the neighbour
    db = [t for t in R.downbeats if GREET_T + 5.0 < t < S["chorus1"] - 2.0]
    for k, h in enumerate(order[1:]):
        rt[h] = db[min(int(k * len(db) / len(order[1:])), len(db) - 1)] if db else GREET_T + 5 + 2.5 * k
    # the other places: near ones in the interlude and verse 2, the grey town on the Inclusiveness, the rest in
    # chorus 2, the two towns of the meeting road last
    far = [c for c in range(2, len(CENTRES))]
    dist = {c: float(np.linalg.norm(CENTRES[c] - HOME)) for c in far}
    near = sorted([c for c in far if c >= 5 and dist[c] < 330.0], key=dist.get)
    rest = sorted([c for c in far if c >= 5 and dist[c] >= 330.0], key=dist.get)
    ct = {}
    for k, c in enumerate(near):
        ct[c] = S["interlude"] + 1.0 + (S["verse2"] + 14.0 - S["interlude"]) * k / max(len(near) - 1, 1)
    ct[2] = INCL_T
    for k, c in enumerate(rest):
        ct[c] = S["climax"] + 2.0 + (S["pause"] - 6.0 - S["climax"]) * k / max(len(rest) - 1, 1)
    ct[3] = ct[4] = S["climax"] + 10.0
    r = np.random.default_rng(5)
    for c, t in ct.items():
        hs = np.where(H_CL == c)[0]
        dd = np.linalg.norm(H_POS[hs] - CENTRES[c], axis=1)
        for h, x in zip(hs, dd):
            rt[h] = t + 0.25 * x + r.uniform(0, 0.8) if c != 2 else t + 0.12 * x
    return rt


RT = _reach_times()
CL_T = np.array([RT[H_CL == c].min() for c in range(len(CENTRES))])
CL_R = np.array([4.0, 50.0] + [26.0] * (len(CENTRES) - 2))


def reached(t):
    """How far the love has reached overall (0 at the start, 1 when every land is in flower)."""
    return float(np.mean(_sc(RT, RT + 3.0, t)))


# ------------------------------------------------------------------------------------------- the homes
def _house_model(seed, n=1500):
    """A small home: cream walls, a rose terracotta roof, two windows and a door on the front (+z)."""
    r = np.random.default_rng(seed)
    w, d, h = 2.2, 1.7, 1.35
    face = r.integers(0, 6, n)
    u, v = r.random(n), r.random(n)
    P = np.zeros((n, 3))
    kind = np.zeros(n, np.int8)                      # 0 wall, 1 roof, 2 window, 3 door
    m = face == 0
    P[m] = np.stack([w * (u[m] - .5), h * v[m], np.full(m.sum(), d / 2)], 1)
    win = m & (np.abs(np.abs(P[:, 0]) - 0.55) < 0.24) & (P[:, 1] > 0.55) & (P[:, 1] < 1.05)
    door = m & (np.abs(P[:, 0]) < 0.2) & (P[:, 1] < 0.85)
    m = face == 1
    P[m] = np.stack([w * (u[m] - .5), h * v[m], np.full(m.sum(), -d / 2)], 1)
    m = face == 2
    P[m] = np.stack([np.full(m.sum(), w / 2), h * v[m], d * (u[m] - .5)], 1)
    m = face == 3
    P[m] = np.stack([np.full(m.sum(), -w / 2), h * v[m], d * (u[m] - .5)], 1)
    m = face >= 4
    s = np.where(face[m] == 4, 1.0, -1.0)
    P[m] = np.stack([1.12 * w * (u[m] - .5), h + 0.8 * (1 - v[m]), s * (d / 2 + 0.12) * v[m]], 1)
    kind[m] = 1
    kind[win] = 2
    kind[door] = 3
    return P, kind


class Homes:
    """All the homes. Before the love reaches a home it stands pale and quiet (grey-cream, dark windows); when it
    arrives the walls warm to cream, the roof to rose, the windows glow gold and breathe with the beat."""

    def __init__(self):
        P, K, I = [], [], []
        for k in range(NH):
            p, kind = _house_model(k)
            c, s = math.cos(H_YAW[k]), math.sin(H_YAW[k])
            Rm = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
            P.append((p * H_SCALE[k]) @ Rm.T + H_POS[k])
            K.append(kind)
            I.append(np.full(len(p), k))
        self.P, self.K, self.I = np.concatenate(P), np.concatenate(K), np.concatenate(I)
        warm = np.array([show("#F6E7CF"), show("#D98C7A"), show("#FFD58A") * 2.4, show("#B9775E")])
        pale = np.array([show("#C9C7C2"), show("#A49A96"), show("#8C8D90"), show("#9A928E")])
        jit = np.random.default_rng(3).uniform(0.9, 1.06, (len(self.P), 1))
        self.warm, self.pale = warm[self.K] * jit, pale[self.K] * jit
        self.win = (self.K == 2)[:, None]
        self.ph = np.random.default_rng(4).random(NH)

    def sample(self, t):
        k = _sc(RT, RT + 2.5, t)[self.I][:, None]
        glow = 1.0 + 0.25 * live(t) * R.beat(t) + 0.15 * np.sin(0.7 * t + 6.0 * self.ph)[self.I][:, None]
        col = self.pale * (1 - k) + self.warm * k * np.where(self.win, glow, 1.0)
        return dict(pos=self.P, color=col, size=0.075, kind="disc", paint=1.0, paint_light=0.15, fog=0.35,
                    reflect=False)


class Gardens:
    """Each home's garden: once the love arrives, flowers in the warm colours open round it, with leaves."""

    def __init__(self, n=220):
        r = np.random.default_rng(8)
        P, C, I, D = [], [], [], []
        for k in range(NH):
            m = n * (3 if k == 0 else 1)
            a = r.uniform(0, 2 * math.pi, m)
            rr = H_SCALE[k] * (1.8 + r.random(m) ** 0.7 * 4.5)
            x, z = H_POS[k, 0] + rr * np.cos(a), H_POS[k, 2] + rr * np.sin(a)
            P.append(np.stack([x, ground(x, z) + r.uniform(0.05, 0.4, m) * H_SCALE[k], z], 1))
            leaf = r.random(m) < 0.35
            c = np.array([show(WARM[j % 5]) for j in r.integers(0, 5, m)]) * 1.3
            c[leaf] = show("#5E9E55")
            C.append(c)
            I.append(np.full(m, k))
            D.append(r.uniform(0.0, 2.5, m))
        self.P, self.C, self.I, self.D = np.concatenate(P), np.concatenate(C), np.concatenate(I), np.concatenate(D)
        self.s = np.random.default_rng(9).random(len(self.P))

    def sample(self, t):
        rt = RT[self.I] + self.D
        a = _sc(rt, rt + 1.8, t)
        if a.max() < 0.01:
            return []
        flare = 1.0 + 0.8 * math.exp(-((t - PEAK - 0.1) / 0.8) ** 2)
        sp = 1.0 + 0.4 * live(t) * R.env("harmonic", t)
        return dict(pos=self.P, color=self.C * sp * flare, alpha=a, size=0.16 * np.sqrt(H_SCALE[self.I]),
                    kind="soft", emit=0.6, paint=0.9, paint_light=0.2, fog=0.35, reflect=False, seed=self.s)


class Carnation:
    """The campaign flower in the first home's window box: it opens with the verse, its ruffled coral and rose
    petals swaying with the breeze and glowing with the piano's sustain."""

    def __init__(self, at=(1.05, None, 1.25), scale=0.42, n=9000, seed=1):
        r = np.random.default_rng(seed)
        a = r.uniform(0, 2 * math.pi, n)
        u = np.sqrt(r.random(n))
        self.a, self.u = a, u
        self.rad = u * (1.0 + 0.12 * np.sin(14 * a + 6 * u))
        self.y = 0.55 * (1 - u ** 2) + 0.08 * np.sin(19 * a) * u
        edge = u[:, None]
        self.col = (show("#E2485A")[None] * (1 - edge) + show("#F79AB2")[None] * edge) * (0.85 + 0.25 * r.random((n, 1)))
        tt = np.linspace(0, 1, 160)
        stem = np.stack([0.04 * np.sin(tt * 3), -0.8 - 1.6 * tt, np.zeros_like(tt)], 1)
        leaves = []
        for sg in (-1, 1):
            q = r.random((320, 2))
            leaves.append(np.stack([sg * q[:, 0] * 0.9, -1.4 - 0.3 * q[:, 0] + 0.2 * (q[:, 1] - .5) * np.sin(np.pi * q[:, 0]),
                                    np.zeros(320)], 1))
        self.green = np.concatenate([stem] + leaves)
        x, z = at[0], at[2]
        self.at = np.array([x, float(ground(0.0, 0.0)) + 1.15 + 1.6 * scale, z])
        self.k = scale
        # the window box under it
        b = r.random((1400, 3))
        self.box = self.at + np.array([-0.55, -1.6 * scale - 0.55, -0.15]) + b * np.array([1.4, 0.22, 0.32])
        self.bud = np.concatenate([[show("#5E9E55")]] * len(self.green))

    def sample(self, t):
        o = _s(OPEN_T - 1.0, OPEN_T + 7.0, t)
        sway = 0.06 * breeze(t) * math.sin(0.9 * t)
        rad = self.rad * (0.22 + 0.78 * o)
        y = self.y * (1.4 - 0.4 * o)
        head = np.stack([rad * np.cos(self.a) + sway, rad * np.sin(self.a) * 0.9 + 0.2, 0.6 * y], 1) * self.k + self.at
        glow = 1.0 + 0.35 * live(t) * R.env("harmonic", t) + 0.4 * math.exp(-((t - GRAT_T - 1.0) / 2.0) ** 2)
        g = self.green * self.k + self.at
        return [dict(pos=head, color=self.col * glow, size=0.012, kind="soft", paint=1.0, paint_light=0.3, fog=0.1,
                     reflect=False),
                dict(pos=g, color=self.bud, size=0.012, kind="soft", paint=1.0, fog=0.1, reflect=False),
                dict(pos=self.box, color=show("#B9775E"), size=0.02, kind="disc", paint=1.0, fog=0.1, reflect=False)]


# ------------------------------------------------------------------------------------------- the words
_B = np.load(os.path.join(HERE, "s09_bubbles.npz"))
_GL = [_B["pts"][_B["word"] == k] for k in range(int(_B["word"].max()) + 1)]
NWORDS = len(_GL)


def _flights():
    """Every bubble's flight: (launch, arrive, from, to, word, colour). Each home is reached by a word from the
    nearest home already reached; at the Gratitude the thanks fly back from the village to the first home."""
    F = []
    r = np.random.default_rng(23)
    order = np.argsort(RT)
    for h in order[1:]:
        done = np.where(RT < RT[h] - 2.0)[0]
        src = done[np.argmin(np.linalg.norm(H_POS[done] - H_POS[h], axis=1))] if len(done) else 0
        if H_CL[h] == 2:                                # the grey town: from the nearest village outside it
            out = done[H_CL[done] != 2]
            src = out[np.argmin(np.linalg.norm(H_POS[out] - H_POS[h], axis=1))]
        d = float(np.linalg.norm(H_POS[h] - H_POS[src]))
        dur = float(np.clip(d / 11.0, 3.0, 10.0)) * (1.8 if H_CL[h] == 2 else 1.0)
        w = 0 if RT[h] == GREET_T else int(r.integers(0, NWORDS))
        if H_CL[h] in (3, 4):
            continue                                    # the meeting road has its own streams
        if H_CL[h] != H_CL[src] or r.random() < 0.6 or H_CL[h] == 1:
            F.append((RT[h] - dur, RT[h], int(src), int(h), w, BUBBLE_COL[len(F) % len(BUBBLE_COL)]))
    vill = np.where(H_CL == 1)[0]
    for k, h in enumerate(vill[:10]):                   # the thanks come back
        t0 = GRAT_T - 6.0 + 0.6 * k
        F.append((t0, t0 + 6.5, int(h), 0, [6, 1, 3, 2, 4][k % 5], "#E3A23E"))
    return F


FLIGHTS = _flights()


def _streams():
    """The meeting road (Concession): a line of bubbles from each of two towns; they meet in the middle in the
    pause, the left stream waits and lets the right one pass on the peak, then both flow on."""
    out = []
    for k in range(7):
        out.append(("R", S["pause"] - 14.0 + 1.6 * k, k))
        out.append(("L", S["pause"] - 14.0 + 1.6 * k + 0.8, k))
    return out


STREAMS = _streams()


def _road(side, t, t0):
    """Where a meeting-road bubble is at time t (None if not flying). R flows right to left without stopping;
    L flows left to right but waits short of the middle from the pause until the R stream has passed."""
    a, b = (MEET_R, MEET_L) if side == "R" else (MEET_L, MEET_R)
    span = float(np.linalg.norm(b - a))
    v = 13.0
    if side == "L":
        wait0 = S["pause"] - 2.0
        s_wait = (wait0 - t0) * v
        if t < t0:
            return None
        if t < wait0:
            s = (t - t0) * v
        elif t < PEAK + 1.5:
            s = s_wait + 1.2 * math.sin(0.6 * (t - wait0)) ** 2
        else:
            s = s_wait + (t - PEAK - 1.5) * v
    else:
        if t < t0:
            return None
        s = (t - t0) * v
    if s > span:
        return None
    u = s / span
    p = a * (1 - u) + b * u
    p[1] = ground(p[0], p[2]) + 9.0 + 5.0 * math.sin(math.pi * u)
    return p


class Bubbles:
    """The kind words in flight: each a speech bubble in its colour, turned to face the camera, floating up from
    one home, drifting on the breeze in an arc and settling on the next; kept readable however far away."""
    wants_camera = True

    def _one(self, word, c, cam, scale, col, alpha, P, C, A, right, up):
        g = _GL[word]
        P.append(c + (g[:, :1] * right + g[:, 1:2] * up) * scale)
        C.append(np.repeat(show(col)[None], len(g), 0))
        A.append(np.full(len(g), alpha))

    def sample(self, t, cam):
        cp = np.asarray(cam.pos, float)
        r_, u_, f_ = cam.basis()
        right, up = np.asarray(r_, float)[None], np.asarray(u_, float)[None]
        P, C, A = [], [], []
        br = breeze(t)
        for k, (t0, t1, a, b, w, col) in enumerate(FLIGHTS):
            if not (t0 - 0.5 <= t <= t1 + 1.2):
                continue
            u = float(np.clip((t - t0) / (t1 - t0), 0.0, 1.0))
            e = u * u * (3 - 2 * u)
            pa, pb = H_POS[a] + np.array([0, 2.4 * H_SCALE[a], 0]), H_POS[b] + np.array([0, 2.4 * H_SCALE[b], 0])
            d = float(np.linalg.norm(pb - pa))
            p = pa * (1 - e) + pb * e
            p[1] += (2.0 + 0.22 * d) * math.sin(math.pi * e) + 0.25 * br * math.sin(1.7 * t + k)
            p[0] += 0.4 * br * math.sin(0.8 * t + 2 * k) * math.sin(math.pi * e)
            dist = float(np.linalg.norm(p - cp))
            alpha = min(1.0, (t - t0 + 0.5) / 0.8) * (1.0 - _s(t1 + 0.2, t1 + 1.2, t))
            self._one(w, p, cam, float(np.clip(dist / 16.0, 1.0, 14.0)), col, alpha, P, C, A, right, up)
        for side, t0, k in STREAMS:
            p = _road(side, t, t0)
            if p is None:
                continue
            dist = float(np.linalg.norm(p - cp))
            w = [6, 2, 1, 4, 13, 3, 9][k] if side == "R" else [0, 10, 8, 11, 7, 5, 12][k]
            col = "#4F9FEA" if side == "R" else BUBBLE_COL[k % len(BUBBLE_COL)]
            self._one(w, p, cam, float(np.clip(dist / 16.0, 1.0, 14.0)), col, min(1.0, (t - t0) / 0.8),
                      P, C, A, right, up)
        if not P:
            return []
        return self._pack(P, C, A, cp)

    @staticmethod
    def _pack(P, C, A, cp):
        pos = np.concatenate(P)
        d = np.linalg.norm(pos - cp, axis=1)
        return dict(pos=pos, color=np.concatenate(C) * 1.7, alpha=np.concatenate(A),
                    size=np.clip(d / 16.0, 1.0, 14.0) * 0.016, kind="soft", emit=1.4, paint=0.85, fog=0.12,
                    reflect=False, dof=0.0)


# ------------------------------------------------------------------------------------------- the country
class Meadow:
    """The green country round the camera: grass and, where the love has reached, flowers in the warm colours
    (the field follows each place from the time its first home is reached). The patch follows the camera and
    widens as it climbs."""
    wants_camera = True

    def __init__(self, n=70000, seed=11):
        r = np.random.default_rng(seed)
        self.u = r.random((n, 2))
        self.j = r.random(n)
        self.flower = np.array([show(c) for c in ["#E8606A", "#EE8FA8", "#F2B25E", "#F6CE46", "#B47FE0",
                                                   "#F79AB2"]])[r.integers(0, 6, n)] * 1.2
        self.grass = show("#7DBF6C")[None] * (0.78 + 0.32 * r.random((n, 1)))

    def sample(self, t, cam):
        c = np.asarray(cam.pos, float)
        _, _, f_ = cam.basis()
        f = np.asarray(f_, float)
        fh = np.array([f[0], 0.0, f[2]])
        fh = fh / (np.linalg.norm(fh) + 1e-6)
        side = np.array([-fh[2], 0.0, fh[0]])
        h = max(c[1] - float(ground(c[0], c[2])), 1.0)
        L = 30.0 + 7.0 * h
        a = (self.u[:, 1] ** 1.6) * L
        x = c[0] + fh[0] * a + side[0] * (self.u[:, 0] - 0.5) * (0.4 * L + 1.6 * a)
        z = c[2] + fh[2] * a + side[2] * (self.u[:, 0] - 0.5) * (0.4 * L + 1.6 * a)
        pos = np.stack([x, ground(x, z) + 0.02, z], 1)
        fl = np.zeros(len(x))
        for k, cc in enumerate(CENTRES):
            g = _s(CL_T[k] + 1.0, CL_T[k] + 8.0, t)
            if g <= 0.0:
                continue
            rad = CL_R[k] * (1.0 + 1.6 * g) + (60.0 * _s(S["climax"], PEAK, t))
            fl = np.maximum(fl, g * np.exp(-((x - cc[0]) ** 2 + (z - cc[2]) ** 2) / rad ** 2))
        fl = np.maximum(fl, _s(PEAK - 1.0, PEAK + 3.0, t))
        isf = self.j < 0.22 * fl
        col = np.where(isf[:, None], self.flower * (1.0 + 0.4 * live(t) * R.env("harmonic", t)), self.grass)
        return dict(pos=pos, color=col, size=0.045 * (1.0 + 0.09 * h) * (1.0 + 0.6 * isf), kind="disc", paint=1.0,
                    paint_light=0.2, fog=0.2, reflect=False, dof=0.0)


class Shade:
    """The grey shade over the struggling town: low grey cloud that thins and lifts as the words arrive, then a
    short rain of warm light where it was."""

    def __init__(self, n=14000, seed=12):
        r = np.random.default_rng(seed)
        self.p = GREY + np.stack([r.normal(0, 22, n), 34.0 + r.normal(0, 3.0, n), r.normal(0, 18, n)], 1)
        self.p[:, 1] += ground(GREY[0], GREY[2])
        self.rain = r.random((3000, 3))

    def sample(self, t):
        out = []
        a = _win(S["interlude"] - 4.0, INCL_T + 1.0, t, 6.0, 4.0)
        if a > 0.01:
            lift = 12.0 * _s(INCL_T, INCL_T + 6.0, t)
            out.append(dict(pos=self.p + np.array([0.0, lift, 0.0]), color=show("#868B92"), alpha=0.22 * a,
                            size=3.2, kind="soft", paint=1.0, paint_light=0.0, fog=0.3, reflect=False))
        g = _win(INCL_T + 0.5, INCL_T + 6.0, t, 1.0, 3.0)
        if g > 0.01:
            f = (self.rain[:, 1] + (t - INCL_T) * 0.35) % 1.0
            pos = GREY + np.stack([(self.rain[:, 0] - .5) * 60, 30.0 * (1 - f) + 2.0, (self.rain[:, 2] - .5) * 50], 1)
            out.append(dict(pos=pos, color=show("#FFE6B0") * 2.0, alpha=g * (1 - f), size=0.5, kind="spark", emit=1.8,
                            paint=0.4, fog=0.3, reflect=False))
        return out


class Petals:
    """Petals and leaves drifting on the breeze round the camera; more as the love spreads, a flurry on the peak."""
    wants_camera = True

    def __init__(self, n=900, seed=14):
        r = np.random.default_rng(seed)
        self.p0, self.ph = r.random((n, 3)), r.random(n)
        self.c = np.array([show(c) for c in ["#F79AB2", "#F2875A", "#FFD6DF", "#F6CE46", "#7CC46E", "#FFFFFF"]])[
            r.integers(0, 6, n)]

    def sample(self, t, cam):
        amt = (0.15 + 0.6 * reached(t) + 0.6 * _win(PEAK, PEAK + 6.0, t, 0.6, 4.0)) * (1.0 - _s(CLIMB + 2.0,
                                                                                            CLIMB + 6.0, t))
        if amt < 0.01:
            return []
        c = np.asarray(cam.pos, float)
        _, _, f_ = cam.basis()
        k = int(len(self.ph) * min(1.0, amt))
        span = 26.0 + 0.35 * max(c[1], 1.0)
        f = (self.ph[:k] + t * 0.05 * (0.6 + breeze(t))) % 1.0
        fwd = np.asarray(f_, float)
        base = c + fwd * span * 0.55
        pos = base + np.stack([(self.p0[:k, 0] - 0.5) * span * 1.6 + 6.0 * f,
                               (0.5 - f) * span * 0.7 + 0.6 * np.sin(6.0 * f + 9 * self.p0[:k, 1]),
                               (self.p0[:k, 2] - 0.5) * span], 1)
        return dict(pos=pos, color=self.c[:k] * 1.2, alpha=0.9, size=0.06 + 0.003 * span, kind="soft", paint=1.0,
                    paint_light=0.3, fog=0.2, reflect=False)


# ------------------------------------------------------------------------------------------- the camera
def _gy(x, z):
    return float(ground(x, z))


def _cam_keys():
    g0 = _gy(0, 0)
    gp = H_POS[GREY_H0]
    return [
        (0.0, (0.0, g0 + 9.0, 70.0), (0.0, g0 + 2.0, 0.0)),
        (S["title_move"], (2.0, g0 + 4.0, 26.0), (0.0, g0 + 1.6, 0.0)),
        (OPEN_T, (3.4, g0 + 2.6, 6.2), (1.0, g0 + 2.2, 1.2)),
        (OPEN_T + 22.0, (2.4, g0 + 2.4, 4.8), (0.6, g0 + 2.3, 1.2)),
        (S["call"] - 1.5, (1.0, g0 + 3.4, 9.0), (-6.0, g0 + 2.4, -6.0)),
        (S["verse1b"], (-2.0, g0 + 6.0, 9.0), (-9.0, g0 + 1.0, -16.0)),
        (S["w_mission"] + 12.0, (8.0, g0 + 14.0, 20.0), (-2.0, g0, -28.0)),
        (S["chorus1"], (4.0, g0 + 16.0, 26.0), (-2.0, g0, -16.0)),
        (S["interlude"], (14.0, g0 + 42.0, 30.0), (40.0, 0.0, -150.0)),
        (S["verse2"], (70.0, 45.0, -140.0), (gp[0], gp[1], gp[2])),
        (INCL_T - 6.0, (104.0, gp[1] + 14.0, -256.0), (gp[0], gp[1] + 14.0, gp[2])),
        (INCL_T + 10.0, (112.0, gp[1] + 18.0, -262.0), (gp[0], gp[1] + 6.0, gp[2])),
        (S["climax"], (70.0, 95.0, -170.0), (0.0, 0.0, -380.0)),
        (S["climax"] + 22.0, (-70.0, 105.0, -230.0), (0.0, 0.0, -430.0)),
        (S["pause"] - 4.0, (0.0, 48.0, -350.0), (0.0, 14.0, -432.0)),
        (PEAK, (0.0, 34.0, -378.0), (0.0, 14.0, -432.0)),
        (CLIMB, (0.0, 58.0, -392.0), (0.0, 44.0, -500.0)),
        (END_WORLD, (0.0, 170.0, -402.0), (0.0, 160.0, -537.0)),
        (TOTAL, (0.0, 173.0, -413.0), (0.0, 163.0, -548.0)),
    ]


GREY_H0 = int(np.where(H_CL == 2)[0][0])


def _drift(t):
    """Never still: a slow float over the flight, pushing in on the builds."""
    w = 2.0 * math.pi
    k = (1.0 - 0.5 * _s(MUSIC_LEN, MUSIC_LEN + 3.0, t)) * (0.35 + 0.65 * _s(OPEN_T + 25.0, S["call"], t))
    return (k * (0.5 * math.sin(w * t / 23.0) + 0.2 * math.sin(w * t / 9.7 + 1.3)),
            k * (0.18 * math.sin(w * t / 17.0 + 0.6)),
            -1.2 * R.build(t) * (1.0 - _s(CLIMB - 1.0, CLIMB + 2.0, t)) * _s(S["call"], S["call"] + 4, t))


CAMERA = Rig([fly(_cam_keys(), fov=52.0, aperture=0.0, blend=0.0, ease="linear")], blend=1.5, handheld=0.02,
             parent=Frame(origin=lambda t: _drift(t)))


# the shared bookends (engine/concert_bookends.py, Song 1's module, identical in all nine films)
from concert_bookends import Bookends  # noqa: E402

BK = Bookends(CAMERA, title="Let’s Save the World")
BK.title_card(t_in=0.8, t_read=3.2, t_leave=10.5, t_gone=12.2, beats=list(R.downbeats))
BK.corner(windows=[(36.0, 46.0), (88.0, 99.0), (131.0, 140.0), (196.0, 208.0), (214.0, 224.0)])
BK.ending(t_world=END_WORLD, t_burst=END_WORLD + 6.5, t_logo=(END_WORLD + 6.1, END_WORLD + 8.1),
          t_card=(END_WORLD + 8.1, END_WORLD + 10.5), card="pastel")


def _setup(scene):
    BK.add_to(scene)
    scene.add("meadow", Meadow(), reflect=False)
    scene.add("homes", Homes(), reflect=False)
    scene.add("gardens", Gardens(), reflect=False)
    scene.add("carnation", Carnation(), reflect=False)
    scene.add("shade", Shade(), reflect=False)
    scene.add("bubbles", Bubbles(), reflect=False)
    scene.add("petals", Petals(), reflect=False)


# ------------------------------------------------------------------------------------------- the world
WARMDAY = dict(base="day", sky_top=_day("#8fc4ee", 0.95), sky_mid=_day("#f7e9d4", 0.9), sky_hor=_day("#fff4e2", 0.85),
               sun_el=58.0, sun_az=200.0, sun_int=1.0, sun_disc=0.0, clouds=0.35, cloud_speed=0.2, hills=0.0,
               haze=0.3, haze_color=_day("#fdf3e6", 0.7), water=_day("#8fc77c", 0.55), mirror=0.0, mirror_min=0.0,
               ripple=0.0, mist=0.0, dust=0.05, bokeh=0.0, shore=6000.0)
SHADE = dict(WARMDAY, sky_top=_day("#9fb6cc", 0.9), sky_mid=_day("#e4e0da", 0.85), haze_color=_day("#e8e4dc", 0.65),
             sun_int=0.6, clouds=0.6)
HIGHDAY = dict(WARMDAY, haze=0.1, sky_top=_day("#86bdea", 0.95), haze_color=_day("#fdf3e6", 0.7))
_WORLD = dict(
    look=[(0.0, "night"), (9.5, "dawn", 3.0), (13.0, "warm9", 4.0), (S["verse2"] + 2.0, "shade9", 8.0),
          (INCL_T + 1.0, "warm9", 6.0), (S["climax"], "high9", 8.0), (CLIMB + 2.0, "warm9", 6.0)],
    looks=dict(warm9=WARMDAY, shade9=SHADE, high9=HIGHDAY),
    rays=lambda t: 0.08 + 0.35 * _win(INCL_T, INCL_T + 8.0, t, 1.0, 4.0),
    exposure=lambda t: 1.0 + 0.03 * live(t) * R.beat(t) + 0.08 * math.exp(-((t - PEAK - 0.1) / 0.5) ** 2),
    react=dict(beat=0.0, level=0.0))
_BURSTS = [dict(t=PEAK + 0.1, strength=0.12, rise=0.3, fall=1.2, color="#fff2d6", at=(0.0, 20.0, -430.0),
                radius=0.4)]
P3D = dict(camera=CAMERA, world=BK.world(_WORLD), setup=_setup, bursts=_BURSTS)

FRAGMENTS = []                      # no lyric lines on screen (bible section 0)

CUES = [
    ("Opening (title card)", 0.0, None), ("Verse 1: the first home, the carnation opens", OPEN_T, None),
    ("Greeting: the first word to the neighbour", GREET_T, None), ("The village, house to house", S["verse1b"], None),
    ("Chorus 1: Gratitude, the thanks come back", S["chorus1"], None), ("Interlude: over the hills", S["interlude"], None),
    ("Verse 2: the town under the shade", S["verse2"], None), ("Inclusiveness: the shade lifts", INCL_T, None),
    ("Chorus 2: the countryside in flower", S["climax"], None), ("Pause: the meeting road", S["pause"], None),
    ("Last chorus", S["last_chorus"], None), ("Peak: Concession", PEAK, None), ("The climb", CLIMB, None),
    ("The Earth and the emblem", END_WORLD, None), ("Hold (15 s, silent)", MUSIC_LEN, TOTAL),
]
CUES.sort(key=lambda c: c[1])
