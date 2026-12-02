"""Song 09, Let's Save the World (songbook 335): the concert film, "Boats of light on the midday sea".

The approved fresh design (project-docs/concert-bible/songs/s09.md; Anthony approved all nine designs on
2026-12-02: "approve the designs. i need to see what it looks like."). Built new for this design; it shares only
plumbing with earlier Song 9 work (the music data and its reaction module, the render workflow).

THE IDEA: out of people as countless as the sand, ordinary fishermen are called and sent with Mother's words to
every shore; as their small boats set out with joy, their wakes of light knit the whole bright world together.

  0:00  title card (shared bookends), dissolving into midday haze over a beach of countless glittering grains
  0:28  verse 1: the camera glides over the sand to the waterline; on the verse's strong chord one grain rises
        and becomes a boat with a coral sail
  0:59  the coral boat sets out; on each downbeat another grain lifts from the shore and becomes a sail
  1:20  chorus 1: the fleet fans out over the open sea, wakes crossing; where wakes meet a knot of light glows;
        GREETING as the first boats reach far shores and lights wake there
  2:09  interlude: the camera rises; the fleet spreads to the horizons; the net breathes
  2:21  verse 2: a squall: grey sky, rain, chop, the boats pitch, the wakes flicker
  2:49  a violet-sailed boat turns back to the others; light breaks through; ENCOURAGEMENT; the sea calms in a
        widening ring and the sun returns
  3:06  climax: brilliant midday; hundreds of sails; the net of wakes covers the sea to the horizon
  3:48  the pause: everything holds, the camera keeps drifting
  3:50  last chorus: on the 4:02 peak the whole net flares and lifts off the water as light
  4:17  the camera climbs through the clouds; the sea curves into the Earth with the net round it; the shared
        Earth-to-emblem ending and end card; the 15 s calm hold

THE MUSIC (a solo piano; engine/music_react_s09.py): the beat and phrasing carry the swell and the boats'
sway; downbeats in the verses launch boats one at a time; the left hand's bass and the loudness set the size of
the swells, how far the fleet and net spread and how high the camera rises; the melody draws out the wakes; the
chords fill the sails; the sections change the scene; the big effects only on real moments (the first boat, the
squall clearing at the Encouragement, the net flaring on the peak, the climb to the Earth as the music resolves).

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
FIRST = 44.42                       # the verse's strong chord: the first boat is born
SQUALL = (S["verse2"] + 2.0, S["enc_form"] + 8.0)
CLEAR_T = S["enc_form"] + 7.0       # the clouds part as the Encouragement is said
CLIMB = S["ending"]
END_WORLD = CLIMB + 4.8           # the Earth forms ahead of the camera, high above the clouds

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
NAVY = "#1d2b5e"
GREET_FORM = S["chorus1"] + 2.0
_GREET, _ENC = _base.PHRASES[0], _base.PHRASES[6]
_GREET.update(form=GREET_FORM, hold=GREET_FORM + 3.0 + 6.0, star=1e9, color=NAVY, glow="#ffffff", size=150,
              arrive=GREET_FORM + 3.0 + 6.0 + 2.5)
_ENC.update(form=S["enc_form"], hold=S["enc_form"] + 3.0 + 9.0, star=1e9, color=NAVY, glow="#ffffff",
            arrive=S["enc_form"] + 3.0 + 9.0 + 2.5)
_base.CREDIT.update(t_in=1e9, t_full=1e9 + 1.0, t_move=1e9 + 2.0, t_rest=1e9 + 3.0)
from songs.s03_original import *  # noqa: E402,F401,F403

import music_react_s09 as MR  # noqa: E402
from p3d import master_fx as FX  # noqa: E402
from p3d.api import Frame, lin, show  # noqa: E402
from p3d import brand as _BR  # noqa: E402,F401  (loads brand before brand_world)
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
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
VIOLET = "#9E6AF6"


def _sc(a, b, t):
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def _win(a, b, t, fin=1.0, fout=1.0):
    return _sc(a - fin, a, t) * (1.0 - _sc(b, b + fout, t))


def live(t):
    return (1.0 - 0.85 * _win(S["pause"], S["last_chorus"] - 0.3, t, 0.4, 0.3)) * (1.0 - 0.8 * _sc(
        S["last_note"] - 2.0, MUSIC_LEN, t))


def storm(t):
    return _win(SQUALL[0] + 3.0, CLEAR_T - 1.0, t, 4.0, 3.5)


def swell(t):
    """How big the sea's swell is: the left hand's bass and the loudness; the squall adds chop."""
    return 0.25 + 0.55 * live(t) * R.env("piano_low", t) + 0.35 * R.loud(t) + 1.2 * storm(t)


# ------------------------------------------------------------------------------------------- the fleet
class Boat:
    """One small fishing boat of light (a white hull, a mast, a sail in its colour), as a fixed set of points in
    its own frame (x along the keel, y up)."""

    def __init__(self, color, seed, scale=1.0):
        r = np.random.default_rng(seed)
        nh, ns = 260, 420
        hull = np.stack([r.uniform(-1.4, 1.4, nh), r.uniform(0.05, 0.45, nh), r.uniform(-0.45, 0.45, nh)], 1)
        hull[:, 2] *= np.sqrt(np.clip(1 - (hull[:, 0] / 1.45) ** 2, 0, 1))
        a, b = r.random(ns), r.random(ns)
        m = a + b > 1
        a[m], b[m] = 1 - a[m], 1 - b[m]
        sail = np.stack([-0.1 + 1.25 * a, 0.6 + 2.7 * b, np.zeros(ns)], 1)
        mast = np.stack([np.full(50, -0.1), np.linspace(0.4, 3.4, 50), np.zeros(50)], 1)
        self.hull, self.sail, self.mast = hull * scale, sail * scale, mast * scale
        self.ch = np.repeat(show("#F4F1EA")[None], nh, 0) * 0.85
        self.cs = np.repeat(show(color)[None], ns, 0) * r.uniform(0.92, 1.06, (ns, 1))
        self.cm = np.repeat(show("#F3E9D8")[None], 50, 0)
        self.color = color


class Fleet:
    """The boats: each launched at its time from its place, sailing out on its heading, bobbing with the swell,
    its sail filling with the chords; behind it a V-shaped wake of light (white at the hull, its sail's colour as
    it spreads), drawn out by the melody. With the net on, each boat is joined to its nearest neighbours by
    threads of light along the water; on the peak the whole net flares and lifts."""

    def __init__(self, specs):
        self.specs = specs            # list of dict(t, x, z, head, speed, color, fade_in, seed, scale)
        self.models = [Boat(s["color"], s["seed"], s.get("scale", 1.0)) for s in specs]
        self.t = np.array([s["t"] for s in specs])

    def place(self, k, t):
        s = self.specs[k]
        age = max(t - s["t"], 0.0)
        d = s["speed"] * age * (1.0 - 0.15 * math.exp(-age / 3.0))
        h = s["head"] + 0.06 * math.sin(0.05 * age + s["seed"])
        return np.array([s["x"] + d * math.sin(h), 0.0, s["z"] - d * math.cos(h)]), h

    def _pose(self, k, t):
        p, h = self.place(k, t)
        sw = swell(t)
        ph = self.specs[k]["seed"] * 1.7
        bob = 0.12 * sw * math.sin(1.3 * t + ph)
        roll = 0.05 * sw * math.sin(0.9 * t + ph * 2.0) + 0.08 * storm(t) * math.sin(2.3 * t + ph)
        lean = 0.10 + 0.22 * live(t) * R.env("piano_mid", t)
        return p + np.array([0, bob, 0]), h, roll, lean

    def _xf(self, P, h, roll, at):
        cr, sr = math.cos(roll), math.sin(roll)
        Rr = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
        fwd = np.array([math.sin(h), 0.0, -math.cos(h)])
        side = np.array([math.cos(h), 0.0, math.sin(h)])
        M = np.stack([fwd, np.array([0.0, 1.0, 0.0]), side], 1)
        return (P @ Rr.T) @ M.T + at

    def active(self, t):
        return [k for k, s in enumerate(self.specs) if t >= s["t"] - 0.05]

    def sample(self, t):
        ks = self.active(t)
        if not ks:
            return []
        P, C, A, W, WC, WA = [], [], [], [], [], []
        wake_k = 0.6 + 0.8 * live(t) * R.env("piano_high", t)
        for k in ks:
            s, m = self.specs[k], self.models[k]
            a = min(1.0, (t - s["t"]) / s.get("fade_in", 0.8))
            at, h, roll, lean = self._pose(k, t)
            cl, sl = math.cos(lean), math.sin(lean)
            sail = m.sail @ np.array([[1, 0, 0], [0, cl, -sl], [0, sl, cl]]).T
            pts = np.concatenate([m.hull, sail, m.mast])
            P.append(self._xf(pts, h, roll, at))
            C.append(np.concatenate([m.ch, m.cs, m.cm]))
            A.append(np.full(len(pts), a))
            # the wake: points along the boat's own path behind it, opening into a V as they age
            ages = np.linspace(0.0, 14.0, 220)
            ages = ages[ages <= max(t - s["t"], 0.0)]
            if len(ages) > 1:
                back = np.array([self.place(k, t - g)[0] for g in ages])
                fwd = np.array([math.sin(h), 0.0, -math.cos(h)])
                side = np.array([math.cos(h), 0.0, math.sin(h)])
                spread = 0.35 * s["speed"] * ages * (1.0 + 0.08 * np.sin(3.0 * ages + t))
                for sg in (-1.0, 1.0):
                    q = back + sg * side[None] * spread[:, None] - fwd[None] * 0.6
                    q[:, 1] = 0.03
                    W.append(q)
                    mix = np.clip(ages / 3.0, 0, 1)[:, None] ** 0.7
                    WC.append(show("#FFFFFF")[None] * (1 - mix) + show(s["color"])[None] * mix)
                    WA.append(a * wake_k * np.clip(ages / 0.8, 0, 1) * (1 - ages / 14.0) ** 1.8 * (1.0 - 0.45 * storm(t)
                                                                       * (0.5 + 0.5 * math.sin(9 * t + k))))
        out = [dict(pos=np.concatenate(P), color=np.concatenate(C), alpha=np.concatenate(A), size=0.08,
                    kind="soft", paint=1.0, paint_light=0.3, reflect=True, fog=0.35)]
        if W:
            out.append(dict(pos=np.concatenate(W), color=np.concatenate(WC) * 0.95, alpha=0.45 * np.concatenate(WA),
                            size=0.34, kind="soft", emit=1.0, paint=0.7, reflect=False, fog=0.45))
        return out


class Net:
    """The fishers' net of light: each boat joined to its two nearest neighbours by a thread on the water, in
    the boat's colour, with a knot of light where they meet; amount(t), and on the peak it flares and lifts."""

    def __init__(self, fleet, amount):
        self.f, self.amount = fleet, amount

    def sample(self, t):
        a = self.amount(t)
        ks = [k for k in self.f.active(t) if t - self.f.specs[k]["t"] > 4.0]
        if a < 0.01 or len(ks) < 3:
            return []
        pts = np.array([self.f.place(k, t)[0] for k in ks])
        L, LC, LA, KN, KC = [], [], [], [], []
        lift = 18.0 * _sc(PEAK, PEAK + 5.0, t) * (1.0 - _sc(PEAK + 9.0, PEAK + 14.0, t))
        flare = 1.0 + 2.0 * math.exp(-((t - PEAK - 0.1) / 0.6) ** 2)
        u = np.linspace(0, 1, 140)[:, None]
        for i, p in enumerate(pts):
            d = np.linalg.norm(pts - p, axis=1)
            for j in np.argsort(d)[1:3]:
                if d[j] > 110.0:
                    continue
                q = p * (1 - u) + pts[j] * u
                q[:, 1] = 0.06 + lift * (0.6 + 0.4 * np.sin(np.pi * u[:, 0]))
                L.append(q)
                LC.append(np.repeat(show(self.f.specs[ks[i]]["color"])[None], len(u), 0))
                LA.append(np.full(len(u), a))
            KN.append(p + np.array([0, 0.08 + lift, 0]))
            KC.append(show(self.f.specs[ks[i]]["color"]))
        pulse = 1.0 + 0.6 * live(t) * R.downbeat(t)
        out = []
        if L:
            out.append(dict(pos=np.concatenate(L), color=np.concatenate(LC) * 1.3 * flare, alpha=np.concatenate(LA),
                            size=0.30, kind="soft", emit=1.4 * flare, paint=0.85, reflect=False, fog=0.5))
        out.append(dict(pos=np.array(KN), color=np.array(KC) * 2.0 * pulse * flare, alpha=a, size=0.55,
                        kind="soft", emit=2.0 * flare, paint=0.5, reflect=True, fog=0.4))
        return out


def _fleet_specs():
    rng = np.random.default_rng(9)
    specs = [dict(t=FIRST, x=-2.0, z=-1.0, head=-0.25, speed=1.6, color="#EA5A5E", seed=1, fade_in=1.6, scale=1.3)]
    db = [t for t in R.downbeats if FIRST + 3.0 < t < S["pause"] - 2.0]
    for k, t in enumerate(db):
        x = rng.uniform(-26, 26)
        specs.append(dict(t=float(t), x=x, z=-1.0 + rng.uniform(-0.5, 0.5), head=rng.uniform(-0.9, 0.9) + 0.012 * x,
                          speed=rng.uniform(1.3, 2.2), color=NINE[(k + 1) % 9], seed=10 + k, fade_in=1.2,
                          scale=1.5))
    # the violet boat that turns back in the squall: one of the fleet, launched in verse 1
    vi = [i for i, s in enumerate(specs) if s["color"] == VIOLET][0]
    specs[vi]["violet"] = True
    # the climax: the fleet from every shore, already far out, sailing in from beyond the horizon
    for k in range(150):
        ang = rng.uniform(-math.pi, math.pi)
        rad = rng.uniform(40, 260)
        specs.append(dict(t=S["climax"] + rng.uniform(0.0, 14.0), x=rad * math.sin(ang), z=-180 + rad * math.cos(ang),
                          head=ang + math.pi + rng.normal(0, 0.3), speed=rng.uniform(1.5, 2.5),
                          color=NINE[k % 9], seed=300 + k, fade_in=3.0, scale=2.2))
    return specs


FLEET = Fleet(_fleet_specs())
VIOLET_K = [k for k, s in enumerate(FLEET.specs) if s.get("violet")][0]
SEA_NET = Net(FLEET, lambda t: (0.45 * _win(S["chorus1"] - 2.0, S["verse2"] + 2.0, t, 4.0, 4.0)
                            + 0.75 * _win(S["climax"], CLIMB + 6.0, t, 6.0, 6.0)) * (1.0 - 0.6 * storm(t)))


# ------------------------------------------------------------------------------------------- the shore and sea
class Shore:
    """The beach of countless grains: pale sand, and on it glinting grains of light (the people of the world, as
    many as the sand); before each launch a grain lifts off the sand and flies to the waterline."""

    def __init__(self, n=320000, seed=3):
        r = np.random.default_rng(seed)
        x = r.uniform(-40, 40, n)
        z = r.uniform(0.0, 40.0, n)
        edge = 0.5 + 1.2 * np.sin(x * 0.17) + 0.5 * np.sin(x * 0.61)
        keep = z > edge
        self.p = np.stack([x[keep], np.full(keep.sum(), 0.03), z[keep]], 1)
        m = len(self.p)
        self.sand = np.repeat(show("#F2E2C4")[None], m, 0) * r.uniform(0.92, 1.04, (m, 1))
        g = r.random(m) < 0.10
        self.g, self.gs = self.p[g], r.random(g.sum())
        self.gc = np.array([show(c) for c in ["#FFF4D6", "#FFE3A0", "#FFD0E2", "#D8ECFF"]])[r.integers(4, size=g.sum())]

    def sample(self, t):
        a = 1.0 - _sc(S["interlude"], S["interlude"] + 6.0, t)
        if a < 0.01:
            return []
        tw = 0.7 + 0.6 * live(t) * R.beat(t) + 0.5 * live(t) * R.env("harmonic", t)
        return [dict(pos=self.p, color=self.sand, size=0.035, kind="disc", paint=1.0, paint_light=0.0, reflect=False,
                     fog=0.3, alpha=a, dof=0.0),
                dict(pos=self.g + np.array([0, 0.03, 0]), color=self.gc * 1.4 * tw, size=0.03, kind="spark",
                     emit=2.0, twinkle=1.0, paint=0.25, reflect=False, fog=0.3, alpha=a, seed=self.gs)]


class Rising:
    """Before each boat appears, a grain of light rises from the sand and glides to its place at the waterline."""

    def __init__(self, fleet):
        self.f = fleet
        r = np.random.default_rng(4)
        self.src = [np.array([s["x"] + r.uniform(-4, 4), 0.05, r.uniform(3, 12)]) for s in fleet.specs]

    def sample(self, t):
        P, C, A = [], [], []
        for k, s in enumerate(self.f.specs):
            if s["t"] > S["climax"] - 1.0:
                continue
            u = (t - (s["t"] - 2.2)) / 2.2
            if not (0.0 <= u <= 1.05):
                continue
            e = u * u * (3 - 2 * u)
            dst = np.array([s["x"], 0.8, s["z"]])
            p = self.src[k] * (1 - e) + dst * e + np.array([0, 2.2 * math.sin(math.pi * min(u, 1.0)), 0])
            P.append(p)
            C.append(show(s["color"]) * 2.5)
            A.append(min(1.0, u * 4) * (1.0 - _sc(0.9, 1.05, u)))
        if not P:
            return []
        return dict(pos=np.array(P), color=np.array(C), alpha=np.array(A), size=0.45, kind="soft", emit=3.0,
                    paint=0.4, fog=0.2, reflect=True)


class Glitter:
    """Sun glitter on the sea round the camera, breathing with the phrasing (the piano's ringing sustain)."""
    wants_camera = True

    def __init__(self, n=16000, seed=6):
        r = np.random.default_rng(seed)
        self.u = r.random((n, 2))
        self.s = r.random(n)

    def sample(self, t, cam):
        g = (0.15 + 0.45 * live(t) * R.env("harmonic", t)) * (1.0 - 0.8 * storm(t))
        if g < 0.02:
            return []
        c = np.asarray(cam.pos, float)
        x = c[0] + (self.u[:, 0] - 0.5) * 260.0
        z = c[2] - self.u[:, 1] ** 1.5 * 360.0 + 10.0
        pos = np.stack([x, np.full(len(x), 0.02), z], 1)
        return dict(pos=pos, color=lin("#fff6dc") * 1.6, size=0.06, kind="spark", emit=1.8, twinkle=1.0,
                    alpha=g, paint=0.2, reflect=False, fog=0.6, seed=self.s)


class Rain:
    """The squall's rain round the camera (heavier on the strong notes)."""
    wants_camera = True

    def __init__(self, n=3000, seed=8):
        r = np.random.default_rng(seed)
        self.p0, self.ph = r.random((n, 3)), r.random(n)

    def sample(self, t, cam):
        a = storm(t) * (0.6 + 0.6 * R.hit("percussive", t, 0.4))
        if a < 0.01:
            return []
        c = np.asarray(cam.pos, float)
        k = int(len(self.ph) * min(1.0, a))
        f = (self.ph[:k] + t * 0.9) % 1.0
        pos = np.stack([c[0] + (self.p0[:k, 0] - 0.5) * 40 + 3 * (1 - f), c[1] + 9 - 16 * f,
                        c[2] - 2 - self.p0[:k, 2] * 34], 1)
        return dict(pos=pos, pos2=pos + np.array([0.1, 0.6, 0.0]), size=0.012, color=show("#8592a8"), alpha=0.5 * a,
                    kind="line", paint=0.5, reflect=False, fog=0.6)


class Shaft:
    """Light breaking through the squall onto the violet boat (the answer: the Encouragement)."""

    def __init__(self, n=2000, seed=13):
        r = np.random.default_rng(seed)
        self.a, self.rr, self.ph = r.uniform(0, 2 * np.pi, n), np.sqrt(r.random(n)), r.random(n)

    def sample(self, t):
        am = _win(S["enc_form"] - 2.0, CLEAR_T + 4.0, t, 2.5, 4.0)
        if am < 0.01:
            return []
        p, _ = FLEET.place(VIOLET_K, t)
        h = (self.ph - t * 0.05) % 1.0
        rad = (1.0 + 5.0 * h) * self.rr
        pos = np.stack([p[0] + rad * np.cos(self.a), h * 60.0, p[2] + rad * np.sin(self.a)], 1)
        return dict(pos=pos, size=0.2 + 0.6 * h, color=show("#FFF1D6") * 1.6, alpha=am * 0.5 * (1 - h), kind="soft",
                    paint=0.4, reflect=True, fog=0.3)


class Shores:
    """Far shores waking with light as the first boats reach them (Greeting): warm lights along distant coasts."""

    def __init__(self, n=900, seed=21):
        r = np.random.default_rng(seed)
        ang = r.uniform(-1.2, 1.2, n)
        rad = r.uniform(380, 520, n)
        self.p = np.stack([rad * np.sin(ang), np.full(n, 0.6), -rad * np.cos(ang)], 1)
        self.c = np.array([show(NINE[k % 9]) for k in range(n)])
        self.wake = S["chorus1"] + (ang + 1.2) / 2.4 * 10.0

    def sample(self, t):
        u = np.clip((t - self.wake) / 1.5, 0.0, 1.0)
        a = u * u * (3.0 - 2.0 * u) * (1.0 - 0.7 * storm(t)) * (1.0 - _sc(CLIMB + 4.0, CLIMB + 9.0, t))
        if a.max() < 0.01:
            return []
        return dict(pos=self.p, color=self.c * (1.6 + 0.8 * live(t) * R.beat(t)), alpha=a, size=1.6, kind="soft",
                    emit=1.6, paint=0.5, fog=0.3)


# the squall clearing: a violet ring calms the water round the boat that turned back
CALM_RING = FX.ColorRing((0.0, 0.05, 0.0), CLEAR_T - 1.0, [VIOLET, "#B293E7", "#C9B4F0"] * 3, speed=24.0,
                         reach=600.0, seed=99)
PEAK_RING = FX.ColorRing((0.0, 0.06, -200.0), PEAK, NINE, speed=70.0, reach=1200.0, seed=98)


class _At:
    """A set placed at a moving point (the calm ring follows the violet boat's place when it starts)."""

    def __init__(self, inner, at):
        self.inner, self.at = inner, at

    def sample(self, t):
        out = self.inner.sample(t)
        if not out:
            return []
        off = np.asarray(self.at, float)
        bs = out if isinstance(out, list) else [out]
        return [dict(b, pos=np.asarray(b["pos"]) + off) for b in bs if b]


# ------------------------------------------------------------------------------------------- the camera
def _cam_keys():
    v0, _ = FLEET.place(VIOLET_K, S["verse2"])
    v1, _ = FLEET.place(VIOLET_K, S["climax"])
    return [
        (0.0, (0.0, 1.5, 30.0), (0.0, 3.0, -120.0)),
        (S["globe"], (0.0, 1.7, 17.0), (0.0, 2.2, -120.0)),
        (FIRST, (2.5, 1.5, 7.0), (-2.5, 1.4, -30.0)),
        (S["call"], (3.0, 2.0, 2.0), (-4.0, 1.0, -60.0)),
        (S["w_mission"], (6.0, 4.0, -18.0), (-4.0, 0.0, -110.0)),
        (S["chorus1"], (0.0, 12.0, -40.0), (0.0, 0.0, -170.0)),
        (S["interlude"], (-22.0, 24.0, -70.0), (0.0, 0.0, -190.0)),
        (S["verse2"], (v0[0] - 12.0, 7.0, v0[2] + 34.0), (v0[0], 1.0, v0[2] - 40.0)),
        (S["enc_symbol"], (v0[0] - 6.0, 2.6, v0[2] + 18.0), (v0[0], 3.0, v0[2] - 30.0)),
        (S["climax"], (v1[0] - 4.0, 4.0, v1[2] + 22.0), (v1[0], 8.0, v1[2] - 60.0)),
        (S["pause"], (0.0, 34.0, -150.0), (0.0, 0.0, -300.0)),
        (PEAK, (0.0, 24.0, -175.0), (0.0, 4.0, -300.0)),
        (CLIMB, (0.0, 40.0, -195.0), (0.0, 26.0, -330.0)),
        (END_WORLD, (0.0, 150.0, -205.0), (0.0, 140.0, -340.0)),
        (TOTAL, (0.0, 153.0, -216.0), (0.0, 143.0, -351.0)),
    ]


def _drift(t):
    """Never still: a slow, smooth float over the flight, pushing in on the builds (Anthony, 2026-12-02)."""
    w = 2.0 * math.pi
    k = 1.0 - 0.5 * _sc(MUSIC_LEN, MUSIC_LEN + 3.0, t)
    return (k * (0.6 * math.sin(w * t / 23.0) + 0.25 * math.sin(w * t / 9.7 + 1.3)),
            k * (0.2 * math.sin(w * t / 17.0 + 0.6)) + 0.12 * swell(t) * math.sin(1.1 * t),
            -1.5 * R.build(t) * (1.0 - _sc(CLIMB - 1.0, CLIMB + 2.0, t)))


CAMERA = Rig([fly(_cam_keys(), fov=52.0, aperture=0.0, blend=0.0, ease="linear")], blend=1.5, handheld=0.03,
             parent=Frame(origin=lambda t: _drift(t)))


# the shared bookends (engine/concert_bookends.py, Song 1's module, identical in all nine films)
from concert_bookends import Bookends  # noqa: E402

BK = Bookends(CAMERA, title="Let\u2019s Save the World")
BK.title_card(t_in=0.8, t_read=3.2, t_leave=10.5, t_gone=12.2, beats=list(R.downbeats))
BK.corner(windows=[(34.0, 43.5), (88.0, 99.0), (131.0, 140.0), (196.0, 210.0), (232.0, 240.5)])
BK.ending(t_world=END_WORLD, t_burst=END_WORLD + 6.5, t_logo=(END_WORLD + 6.1, END_WORLD + 8.1),
          t_card=(END_WORLD + 8.1, END_WORLD + 10.5), card="pastel")


def _setup(scene):
    BK.add_to(scene)
    scene.add("shore", Shore(), reflect=False)
    scene.add("rising grains", Rising(FLEET))
    scene.add("fleet", FLEET)
    scene.add("net", SEA_NET)
    scene.add("glitter", Glitter())
    scene.add("rain", Rain())
    scene.add("shaft", Shaft())
    scene.add("far shores", Shores())
    scene.add("calm ring", _VioletRing())
    scene.add("peak ring", PEAK_RING)


class _VioletRing:
    def sample(self, t):
        p, _ = FLEET.place(VIOLET_K, CLEAR_T - 1.0)
        return _At(CALM_RING, (p[0], 0.0, p[2])).sample(t)


# ------------------------------------------------------------------------------------------- the world
MIDDAY = dict(base="day", sky_top=_day("#2f7fd6", 0.95), sky_mid=_day("#7fbff0", 0.9), sky_hor=_day("#e6f4fb", 0.8),
              sun_el=66.0, sun_az=170.0, sun_int=1.0, sun_disc=0.0, clouds=0.45, cloud_speed=0.25, hills=0.0,
              haze=0.35, haze_color=_day("#dff1fb", 0.6), water=_day("#2bb7c4", 0.55), mirror=0.5, mirror_min=0.25,
              ripple=0.35, mist=0.0, dust=0.08, bokeh=0.0, shore=6000.0)
HAZE = dict(MIDDAY, haze=0.9, mist=0.6, mist_height=6.0, mist_color=_day("#f6fbff", 0.7), clouds=0.6)
OPEN = dict(MIDDAY, water=_day("#2b8fd0", 0.5))
SQUALL_LOOK = dict(MIDDAY, sky_top=_day("#6b7a92", 0.85), sky_mid=_day("#97a3b5", 0.8), sky_hor=_day("#c6c9d0", 0.7),
                   haze_color=_day("#b9bfc8", 0.56), water=_day("#4d6f86", 0.5), sun_int=0.15, clouds=0.95,
                   cloud_speed=1.4, mist=0.4, mist_color=_day("#c2c6ce", 0.56), haze=0.7, mirror=0.25)
HIGH = dict(OPEN, clouds=0.9, haze=0.5, sky_top=_day("#1d5fbf", 0.95))
_WORLD = dict(
    # the title card on a deep navy night; as it dissolves the dawn breaks fast into the full midday
    look=[(0.0, "night"), (9.5, "dawn", 3.0), (13.0, "haze9", 4.0), (18.0, "midday9", 10.0), (S["chorus1"], "open9", 8.0), (SQUALL[0], "squall9", 8.0),
          (CLEAR_T, "midday9", 5.0), (CLIMB + 2.0, "high9", 8.0)],
    looks=dict(haze9=HAZE, midday9=MIDDAY, open9=OPEN, squall9=SQUALL_LOOK, high9=HIGH),
    ripple=lambda t: 0.2 + 0.25 * swell(t) + 0.3 * live(t) * R.hit("percussive", t, 0.6),
    rays=lambda t: 0.05 + 0.4 * _win(CLEAR_T - 1.0, CLEAR_T + 8.0, t, 1.0, 4.0),
    exposure=lambda t: 1.0 + 0.03 * live(t) * R.beat(t) + 0.08 * math.exp(-((t - PEAK - 0.1) / 0.5) ** 2),
    react=dict(beat=0.0, level=0.0))
_BURSTS = [dict(t=PEAK + 0.1, strength=0.12, rise=0.3, fall=1.2, color="#fff2d6", at=(0.0, 20.0, -200.0),
                radius=0.4)]
P3D = dict(camera=CAMERA, world=BK.world(_WORLD), setup=_setup, bursts=_BURSTS)

FRAGMENTS = [
    dict(text="hope for all humankind", t0=S["w_hope"] - 5.0, t1=S["w_hope"] - 3.5, out=S["w_hope"] + 1.5,
         dy=0.0, size=96, color=NAVY, glow="#ffffff", style="reflection"),
    dict(text="Let’s save the world", t0=S["w_save"], t1=S["w_save"] + 1.5, out=S["w_save"] + 9.0,
         dy=0.0, size=104, color=NAVY, glow="#ffffff", style="reflection"),
]

CUES = [
    ("Opening (title card)", 0.0, None), ("The Earth and the emblem", END_WORLD, None), ("Verse 1 the shore", S["globe"], None), ("The first boat", FIRST, None),
    ("The fleet sets out", S["call"], None), ("Chorus 1 (Greeting)", S["chorus1"], None),
    ("Interlude", S["interlude"], None), ("Verse 2 the squall", S["verse2"], None),
    ("Encouragement", S["enc_symbol"], None), ("Climax", S["climax"], None), ("Pause", S["pause"], None),
    ("Last chorus", S["last_chorus"], None), ("Peak", PEAK, None), ("The climb to the Earth", CLIMB, None),
    ("Hold (15 s, silent)", MUSIC_LEN, TOTAL),
]
CUES.sort(key=lambda c: c[1])
