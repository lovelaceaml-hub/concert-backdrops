"""Song 01, All You Stars of Zion: "The Mountain of Kindled Stars" (approved design, 2026-12-02;
project-docs/concert-bible/songs/s01.md).

In the deepest hour of night one morning star kindles the small embers on the dark mountain of Zion; each ember
that wakes lights the next and rises as a new star, until a pillar of risen stars stands over the mountain and
their light goes out to the whole world. Two of Mother's words: Compliment (the faithful work praised) and
Encouragement (the call to rise with new strength). No people. The shared bookends (title card, corner logo,
Earth-to-emblem ending, night end card) come from engine/concert_bookends.py.

Music: the concert recording (brass ensemble, 3:08; Drive only), unstretched from 0.0 s, then the 15 s calm hold.
Times come from the measured sync (tools/full_s01/sync/react_s01.json, numbers only). The music carries the picture
as one piece: the beat walks the kindling chain, the swell and the brass grow the pillar and the light, the
sections turn the story, and the big effects are kept for the real moments (Anthony, 2026-12-02: "There doesn't
need to be an effect for every single little sound, but it just needs to be cohesive and have effects based on
the music.").
"""
import numpy as np

import songs.s03_original as _base

TOTAL = 203.0
SONG_END, MUSIC_END = 187.97, 186.9
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END, _base.SONG_END = MUSIC_END, SONG_END
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.CREDIT.update(t_in=1e9, t_full=1e9 + 1, t_move=1e9 + 2, t_rest=1e9 + 3)
_base.WAVES = []
_base.FADE = _base.Track([(0.0, 0.0), (1.0, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
from songs.s03_original import *  # noqa: E402,F401,F403

from concert_bookends import Bookends  # noqa: E402
from music_react_s01 import Music  # noqa: E402
from p3d.api import Mask, lin, ribbon  # noqa: E402
from p3d.camera import Rig, fly  # noqa: E402
from p3d.words import GLOWS, Word  # noqa: E402

TOTAL = 203.0
NFRAMES = int(round(TOTAL * FPS))  # noqa: F405
SONG_END, MUSIC_END = 187.97, 186.9
BOTTOM_CALM = 0.0
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE
TAU = 2.0 * np.pi

M = Music("tools/full_s01/sync/react_s01")


def bar(t):
    return M.nearest(t)


def sec(k):
    return M.section_start(k - 1)


def ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def win(t, a, b, fin=1.0, fout=1.0):
    return float(ss(a, a + fin, t) * (1.0 - ss(b - fout, b, t)))


# ---------------------------------------------------------------------------------------------- times
T_FANFARE = sec(2)                    # 7.10  the first brass entry: the morning star
T_CARD = (0.8, 3.2, bar(13.5), bar(15.2))
T_VERSE = sec(3)                      # 25.72 the kindling chain begins
C_THREAD, C_FLARE = bar(38.7), bar(40.3)     # the Compliment thread, both embers flare
C_READ = (bar(40.3), bar(46.8) - 0.4)
T_UNITY = sec(4)                      # 50.04 the paths of light
T_MOTHER = bar(56.5)                  # 56.52 a first warm glow behind the peak
T_CHORUS = sec(5)                     # 62.00 the risen stars stream to the summit and climb
T_GLORY = bar(87.3)                   # 87.34 Mother's light rises
T_CLIMAX = bar(101.9)                 # 101.94 the ridge ignites
T_DEW = bar(103.6)
T_QUIET = sec(8)                      # 113.12
E_THREADS = [bar(116.5), bar(119.8), bar(120.6), bar(122.2)]
E_READ = (bar(120.6), bar(127.1) - 0.5)
T_RISE = 126.64                       # the trumpet's entry: the dim ember rises
T_BUILD = sec(9)                      # 131.94 every ember wakes, the stars go out to the world
T_THEME = sec(10)                     # 151.98
T_FINAL = sec(11)                     # 167.58 the stars stream into one sphere
T_WORLD = bar(173.3)                  # 173.32 the Earth
T_BURST = bar(179.8)
T_LOGO = (179.43, 181.43)             # whole on the last swell's peak (181.43)
T_ENDCARD = (181.43, bar(183.8))

# ---------------------------------------------------------------------------------------------- the camera
# Always moving; the keys sit on bar lines and section starts. The eye stays low and the gaze stays within about
# 16 degrees of level (the dark mountain fills the lower picture, the sky above it).
ZM = -700.0
E = lambda x, y, z: (x, y, z)
CAM_KEYS = [  # time, eye, look, fov, roll
    (0.0, E(0, 6, 70), E(0, 175, ZM), 46.0, -1.5),
    (T_CARD[2], E(0, 5, 35), E(20, 160, ZM), 44.0, -1.0),
    (T_VERSE, E(-20, 4, 5), E(-40, 125, ZM), 42.0, 0.0),
    (C_THREAD, E(-45, 3, -25), E(-170, 85, ZM), 36.0, 0.5),       # in on the Compliment pair
    (bar(46.8), E(-40, 3, -30), E(-150, 95, ZM), 37.0, 0.5),
    (T_UNITY, E(0, 5, -20), E(0, 135, ZM), 44.0, 0.0),            # out: the paths of light
    (T_CHORUS, E(10, 4, -30), E(30, 200, ZM), 44.0, -0.5),        # rising with the pillar
    (sec(6), E(15, 3, -40), E(40, 255, ZM), 46.0, -1.0),
    (T_GLORY, E(10, 3, -60), E(40, 235, ZM), 44.0, -0.5),
    (T_CLIMAX, E(5, 3, -115), E(40, 215, ZM), 39.0, 0.0),        # the biggest push lands on the climax
    (bar(106.8), E(0, 4, -70), E(30, 195, ZM), 46.0, 0.5),
    (T_QUIET, E(20, 3, -60), E(150, 120, ZM), 42.0, 1.0),
    (E_THREADS[1], E(45, 2, -95), E(280, 75, ZM), 34.0, 1.0),     # in on the dim ember
    (bar(127.1), E(30, 3, -85), E(230, 130, ZM), 38.0, 0.5),
    (T_BUILD, E(0, 8, -40), E(40, 180, ZM), 48.0, 0.0),           # back and up: the light goes out
    (bar(146.4), E(-10, 18, 0), E(40, 215, ZM), 50.0, -1.0),
    (T_THEME, E(0, 14, -10), E(40, 225, ZM), 46.0, -0.5),
    (T_FINAL, E(0, 8, -20), E(40, 205, ZM), 44.0, 0.0),
    (T_WORLD, E(0, 6, -30), E(40, 190, ZM), 42.0, 0.0),
    (TOTAL, E(0, 6, -48), E(40, 192, ZM), 40.5, 0.0),
]
_kt = np.array([k[0] for k in CAM_KEYS])


def _keyed(vals):
    v = np.array(vals, np.float64)

    def f(t):
        i = int(np.clip(np.searchsorted(_kt, t) - 1, 0, len(_kt) - 2))
        u = float(np.clip((t - _kt[i]) / (_kt[i + 1] - _kt[i]), 0.0, 1.0))
        u = u * u * (3.0 - 2.0 * u)
        return float(v[i] * (1.0 - u) + v[i + 1] * u)
    return f


class _Path(fly):
    """The keyed path plus a slow wander so the view is never still (smaller once the Earth forms)."""

    def pose(self, t):
        p, q = super().pose(t)
        k = 1.0 - 0.75 * float(ss(T_FINAL, T_WORLD, t))
        w = np.array((3.0 * np.sin(0.13 * t), 1.2 * np.sin(0.09 * t + 1.0), 2.5 * np.sin(0.07 * t + 2.0)))
        return p + k * w, q


CAMERA = Rig([_Path([(k[0], k[1], k[2]) for k in CAM_KEYS], fov=_keyed([k[3] for k in CAM_KEYS]),
                    roll=_keyed([k[4] for k in CAM_KEYS]), aperture=0.0, blend=0.0)],
             blend=1.5, handheld=0.03, min_height=0.5)

# ---------------------------------------------------------------------------------------------- bookends
BK = Bookends(CAMERA, title="All You Stars of Zion")
BK.title_card(t_in=T_CARD[0], t_read=T_CARD[1], t_leave=T_CARD[2], t_gone=T_CARD[3],
              beats=[b for b in M.beats if b < T_CARD[3]])
BK.corner(windows=[(16.0, 24.0), (140.0, 150.0), (155.5, 165.5)])
FIN = BK.ending(t_world=T_WORLD, t_burst=T_BURST, t_logo=T_LOGO, t_card=T_ENDCARD, card="night", dist=600.0,
                height=0.64, hold_until=TOTAL + 5.0)
SPHERE = np.asarray(FIN.pos, np.float64)


# ---------------------------------------------------------------------------------------------- Mount Zion
def ridge(x):
    """The mountain's skyline (metres): one broad peak with two shoulders."""
    x = np.asarray(x, np.float64)
    main = 200.0 * np.exp(-((x - 40.0) / 230.0) ** 2)
    left = 118.0 * np.exp(-((x + 360.0) / 170.0) ** 2)
    right = 95.0 * np.exp(-((x - 470.0) / 160.0) ** 2)
    rough = 5.0 * np.sin(x / 31.0) + 2.0 * np.sin(x / 13.0 + 1.0)
    return np.maximum(np.maximum(main, left), right) + rough - 20.0


SUMMIT = np.array((40.0, float(ridge(40.0)), ZM))


class Mountain:
    """The solid dark mountain (filled with night blue through the mask) and the fine rim of light on its ridge:
    it breathes with the low brass and the swell, and turns gold when the ridge ignites at the climax."""

    def __init__(self):
        pts = []
        for x in np.arange(-1500.0, 1500.0, 9.0):
            for y in np.arange(-80.0, ridge(x) - 12.0, 9.0):
                pts.append((x, y, ZM))
        for k in range(5):
            fx = np.arange(-1500.0, 1500.0, 2.0)
            pts += list(zip(fx, ridge(fx) - 2.5 * k - 1.0, np.full(len(fx), ZM)))
        self.fill = np.array(pts)
        self.size = np.where(self.fill[:, 1] > ridge(self.fill[:, 0]) - 14.0, 3.0, 11.0)
        rx = np.linspace(-1500.0, 1500.0, 1200)
        self.rim = np.stack([rx, ridge(rx) + 1.0, np.full_like(rx, ZM)], 1)

    def sample(self, t):
        gold = float(ss(T_CLIMAX - 1.5, T_CLIMAX, t) * (1.0 - ss(T_DEW + 2.0, T_QUIET, t)))
        breath = 0.18 + 0.12 * M.swell(t) + 0.15 * M.env(t, "low_brass", 0.4)
        col = lin("#7b66c8") * (1.0 - gold) + lin("#ffcf86") * gold
        a = (breath + 0.6 * gold) * float(ss(0.0, 6.0, t)) * (1.0 - float(ss(T_FINAL, T_WORLD, t)) * 0.6)
        return dict(pos=self.rim, size=2.4 + 2.5 * gold, color=col, alpha=a, kind="soft", dof=0.0, fog=0.0,
                    reflect=False)


class MountainShape:
    def __init__(self, m):
        self.m = m

    def sample(self, t):
        return dict(pos=self.m.fill, size=self.m.size, color=(0.0, 0.0, 0.0), alpha=1.0, kind="soft", dof=0.0,
                    fog=0.0, reflect=False)


# ---------------------------------------------------------------------------------------------- the embers
def _wake_schedule(n, order, lim0, lim1, quiet, gain):
    """Each beat in [lim0, lim1) wakes the next group of embers in `order` (indices into n embers); louder beats
    wake more. Returns the wake time of every ember (1e9: not in `order`)."""
    beats = [b for b in M.beats if lim0 <= b < lim1 and not (quiet[0] <= b < quiet[1])]
    w = np.array([1.0 + gain * M.swell(b) for b in beats])
    cum = np.cumsum(w / w.sum() * len(order))
    wake = np.full(n, 1e9)
    k0 = 0
    for b, c in zip(beats, cum):
        k1 = int(round(c))
        wake[order[k0:k1]] = b
        k0 = k1
    return wake


class Embers:
    """The embers of Mount Zion: they wake on the beat (the kindling chain spreading from the summit), rise to
    the summit and climb the pillar of stars; in the build they fly out to the far horizon; at the final they all
    stream into the sphere that becomes the Earth."""

    def __init__(self, n=1100, seed=3):
        r = np.random.default_rng(seed)
        x = r.uniform(-900.0, 900.0, n)
        y = ridge(x) - np.abs(r.normal(0.0, 1.0, n)) * 60.0 - 5.0
        self.base = np.stack([x, y, np.full(n, ZM + 6.0)], 1)
        self.n = n
        self.s = r.random((n, 6))
        # the chain: nearest the summit first, then outward along the slopes (with a little disorder)
        d = np.abs(x - SUMMIT[0]) + 0.6 * (SUMMIT[1] - y) + r.uniform(0.0, 60.0, n)
        order = np.argsort(d)
        # the Compliment pair (low on the left slope) and the dim ember of Encouragement (far down on the right)
        self.c1 = int(np.argmin(np.abs(x + 230.0) + np.abs(y - (ridge(-230.0) - 45.0))))
        self.c2 = int(np.argmin(np.abs(x + 195.0) + np.abs(y - (ridge(-195.0) - 30.0)) + (np.arange(n) == self.c1) * 1e6))
        self.ed = int(np.argmin(np.abs(x - 300.0) + np.abs(y - (ridge(300.0) - 70.0))))
        self.e_near = np.argsort(np.linalg.norm(self.base - self.base[self.ed], axis=1))[1:5]
        order = np.array([i for i in order if i != self.ed])
        self.wake = _wake_schedule(n, order, T_VERSE, T_BUILD + 16.0, (T_QUIET, T_BUILD), gain=6.0)
        self.wake[self.c1] = min(self.wake[self.c1], T_VERSE + 1.0)     # she has glowed the longest
        self.wake[self.c2] = min(self.wake[self.c2], C_THREAD)
        self.wake[self.ed] = T_VERSE + 20.0                               # it has gone dim, far from the others
        for i in self.e_near:
            self.wake[i] = min(self.wake[i], T_UNITY)
        # when each lifts off for the summit: verse-1 embers wait for the chorus; the quiet keeps them home
        lift = self.wake + 3.0 + 6.0 * self.s[:, 0]
        lift = np.where(lift < T_CHORUS, T_CHORUS + 20.0 * self.s[:, 1], lift)
        lift = np.where((lift > T_QUIET) & (lift < T_BUILD), T_BUILD + 6.0 * self.s[:, 1], lift)
        lift[[self.c1, self.c2]] = T_CHORUS + 4.0
        lift[self.ed] = T_RISE + 0.2
        lift[self.e_near] = T_RISE + 1.0 + 2.0 * self.s[self.e_near, 1]     # they stay by it until it rises
        self.lift = lift
        # in the build the newly lifted ones fly out to the world instead of climbing
        self.out = lift >= T_BUILD
        ang = np.where(self.s[:, 2] < 0.5, -1.0, 1.0)
        fx = ang * (150.0 + 1250.0 * self.s[:, 3])          # out across the whole visible sky, to every side
        self.far = np.stack([fx, ridge(fx * 0.4) * 1.6 + 60.0 + 380.0 * self.s[:, 4], np.full(n, -1800.0)], 1)
        self.col = np.where(self.s[:, 4:5] < 0.8, lin("#ffcf86")[None], lin("#fff1d6")[None])
        d = r.normal(size=(n, 3))
        self.sph = d / np.linalg.norm(d, axis=1, keepdims=True)

    def pos_at(self, t):
        t = min(t, T_FINAL)
        age = t - self.lift
        go = np.clip(age / 3.0, 0.0, 1.0)[:, None]
        g3 = go * go * (3.0 - 2.0 * go)
        foot = SUMMIT + np.array((0.0, 18.0, 30.0))
        u = np.clip((age - 3.0) / 45.0, 0.0, 1.0)
        th = self.s[:, 5] * TAU                      # a straight column (no turning: the spiral is Song 2's)
        rad = (12.0 + 30.0 * u) * np.sqrt(self.s[:, 2])     # an even column, opening a little at the top
        h = SUMMIT[1] + 20.0 + 460.0 * u ** 0.9
        pillar = np.stack([SUMMIT[0] + rad * np.cos(th), h, ZM + 30.0 + rad * np.sin(th)], 1)
        v = np.clip((age - 3.0) / 6.0, 0.0, 1.0)[:, None]
        v3 = v * v * (3.0 - 2.0 * v)
        arc = foot + (self.far - foot) * v3 + np.array((0.0, 1.0, 0.0)) * 160.0 * np.sin(np.pi * v)
        up = np.where(self.out[:, None], arc, pillar)
        climb = np.where(age[:, None] > 3.0, up, foot)
        p = self.base * (1.0 - g3) + climb * g3
        return p, u, age

    def sample(self, t):
        p, u, age = self.pos_at(t)
        awake = t >= self.wake
        flare = np.exp(-np.maximum(t - self.wake, 0.0) / 0.5) * awake
        b = M.beat(t)
        tr = M.env(t, "trumpets", 0.2)
        sw = M.swell(t)
        a = np.where(awake, 0.75 + 0.2 * sw, 0.22 + 0.12 * np.sin(t * 1.7 + self.s[:, 0] * 30.0))
        size = np.where(awake, 2.2 + 1.8 * self.s[:, 2] + 0.8 * b * (age < 0), 1.1) + 5.0 * flare
        emit = 1.3 + 2.2 * flare + np.where(age > 3.0, 0.6 + 0.8 * tr * (self.s[:, 3] < 0.4), 0.0)
        # Compliment: both embers flare together; the dim ember of Encouragement brightens and rises
        hc = win(t, C_FLARE, C_READ[1] + 1.0, 0.25, 2.0)
        a = a.copy()
        size = size.copy()
        for i in (self.c1, self.c2):
            size[i] += 9.0 * hc
            a[i] = max(a[i], 0.95)
        e_in = float(ss(E_THREADS[0], T_RISE, t))
        a[self.ed] = 0.12 + 0.85 * e_in
        size[self.ed] = 1.0 + 5.0 * e_in + 8.0 * win(t, T_RISE - 0.2, T_RISE + 4.0, 0.2, 2.0)
        # the final: everything streams into the sphere and becomes the Earth
        if t > T_FINAL:
            k = np.clip((t - T_FINAL - 1.5 * self.s[:, 5]) / (T_WORLD - T_FINAL - 1.6), 0.0, 1.0)
            k = k * k * (3.0 - 2.0 * k)
            tgt = SPHERE + self.sph * FIN.R * (1.0 + 0.3 * (1.0 - k)[:, None])
            p = p * (1.0 - k[:, None]) + tgt * k[:, None]
            a = np.maximum(a, 0.6) * (1.0 - float(ss(T_WORLD, T_WORLD + 1.4, t)))
        fade_top = 1.0 - 0.5 * ss(0.9, 1.0, u) * (~self.out)
        out = [dict(pos=p, size=size, color=self.col, alpha=a * fade_top, emit=emit, kind="spark", twinkle=0.35,
                    dof=0.0, fog=0.0)]
        out += self._threads(t, p, awake)
        return out

    def _threads(self, t, p, awake):
        """The kindling chain's threads: on each bar line a thread leaps from the last group to the newest."""
        out = []
        recent = np.nonzero(awake & (t - self.wake < 1.6) & (self.lift > t))[0]
        if len(recent) > 1:
            o = recent[np.argsort(self.wake[recent])]
            a0, b0 = p[o[:-1]], p[o[1:]]
            ok = np.linalg.norm(b0 - a0, axis=1) < 70.0
            k = np.clip(1.0 - (t - self.wake[o[1:]]) / 1.6, 0.0, 1.0)
            out.append(dict(pos=a0[ok], pos2=b0[ok], size=0.7, color=lin("#ffe3a8"), alpha=0.6 * k[ok], kind="line",
                            dof=0.0, fog=0.0))
        # unity: the paths of light, each awake ember joined to its awake neighbour nearer the summit
        g = win(t, T_UNITY, T_CHORUS + 6.0, 2.0, 4.0)
        if g > 0.0:
            idx = np.nonzero(awake & (self.lift > t))[0]
            if len(idx) > 2:
                P = p[idx]
                dsum = np.abs(P[:, 0] - SUMMIT[0])
                o = idx[np.argsort(dsum)]
                q = p[o]
                nxt = []
                for j in range(1, len(o)):
                    dd = np.linalg.norm(q[:j] - q[j], axis=1)
                    m = int(np.argmin(dd))
                    if dd[m] < 60.0:
                        nxt.append((j, m))
                if nxt:
                    jj = np.array(nxt)
                    pul = 0.5 + 0.5 * M.downbeat(t)
                    out.append(dict(pos=q[jj[:, 0]], pos2=q[jj[:, 1]], size=0.6, color=lin("#ffd98a"),
                                    alpha=0.35 * g * pul, kind="line", dof=0.0, fog=0.0))
        # Compliment: the thread from her neighbour; Encouragement: violet threads from the near embers
        c = win(t, C_THREAD, C_READ[1] + 1.0, 0.6, 2.0)
        if c > 0.0:
            out.append(ribbon(np.array([p[self.c2], 0.5 * (p[self.c1] + p[self.c2]) + (0, 8, 0), p[self.c1]]),
                              width=1.4, color=lin(GLOWS["Compliment"]), alpha=0.7 * c, emit=1.6,
                              pulse=(30.0, 6.0, 1.5, 40.0), dof=0.0, fog=0.0))
            out.append(dict(pos=p[[self.c1, self.c2]], size=40.0, color=lin(GLOWS["Compliment"]),
                            alpha=0.22 * win(t, C_FLARE, C_READ[1] + 1.0, 0.25, 2.0), kind="soft", dof=0.0, fog=0.0))
        for k, (i, t0) in enumerate(zip(self.e_near, E_THREADS)):
            e = win(t, t0, T_RISE + 1.5, 0.8, 1.5)
            if e > 0.0:
                mid = 0.5 * (p[i] + p[self.ed]) + (0, 10, 0)
                out.append(ribbon(np.array([p[i], mid, p[self.ed]]), width=1.2, color=lin(GLOWS["Encouragement"]),
                                  alpha=0.65 * e * (0.7 + 0.3 * M.env(t, "horns", 0.3)), emit=1.6,
                                  pulse=(30.0, 6.0, 1.5, 40.0), dof=0.0, fog=0.0))
        eg = win(t, E_READ[0], T_RISE + 3.0, 2.0, 2.0)
        if eg > 0.0:
            out.append(dict(pos=p[[self.ed]], size=55.0, color=lin(GLOWS["Encouragement"]), alpha=0.25 * eg,
                            kind="soft", dof=0.0, fog=0.0))
        return out


class Dew:
    """After the climax, sparks fall softly from the pillar back onto the slopes, like dew."""

    def __init__(self, n=500, seed=9):
        r = np.random.default_rng(seed)
        self.s = r.random((n, 4))

    def sample(self, t):
        g = win(t, T_DEW - 0.5, T_QUIET + 2.0, 1.0, 3.0)
        if g <= 0.0:
            return None
        u = ((t - T_DEW) / 7.0 + self.s[:, 0]) % 1.0
        x = SUMMIT[0] + (self.s[:, 1] - 0.5) * 900.0 * (0.3 + u)
        top = SUMMIT[1] + 420.0 * (1.0 - self.s[:, 2] * 0.3)
        y = top + (ridge(x) - 20.0 - top) * u
        p = np.stack([x, y, np.full_like(x, ZM + 20.0)], 1)
        a = g * np.sin(np.pi * u) * 0.7
        return dict(pos=p, size=1.2, color=lin("#ffe9c4"), alpha=a, emit=1.4, kind="spark", vel=np.array((0, -60, 0)),
                    dof=0.0, fog=0.0)


class MorningStar:
    """The morning star above the summit: it comes with the first brass, breathes on the bar lines."""

    def sample(self, t):
        g = float(ss(T_FANFARE, T_FANFARE + 1.5, t)) * (0.4 + 0.6 * float(ss(T_CARD[2], T_CARD[3], t)))
        g *= 1.0 - float(ss(T_FINAL, T_WORLD - 1.0, t))
        if g <= 0.0:
            return None
        d = M.downbeat(t)
        p = np.array([[SUMMIT[0] + 10.0, 470.0, ZM - 80.0]])
        return [dict(pos=p, size=150.0 * (1.0 + 0.15 * d), color=lin("#ffe6b8"), alpha=0.10 * g, kind="soft", dof=0.0,
                     fog=0.0),
                dict(pos=p, size=17.0 * (1.0 + 0.25 * d), color=lin("#fff2d8") * 1.3, alpha=g, emit=3.0, kind="spark",
                     dof=0.0, fog=0.0)]


class MotherLight:
    """Mother's light (light only): a warm glory behind the summit. A first faint glow in the hush at 0:56; it
    rises at the glory, pulses with the timpani, is strongest on the climax, and fades for the quiet verse."""

    def __init__(self):
        r = np.random.default_rng(17)
        self.a = np.sort(r.uniform(0.08, np.pi - 0.08, 19))
        self.k = 0.6 + 0.4 * r.random(19)

    def sample(self, t):
        g = 0.22 * win(t, T_MOTHER, T_CHORUS + 4.0, 3.0, 4.0) + win(t, T_GLORY, T_QUIET, 1.2, 5.0)
        g += 0.5 * win(t, T_CLIMAX - 0.15, T_CLIMAX + 3.0, 0.15, 2.5)
        g *= 1.0 + 0.5 * M.hit(t, "timpani") + 0.2 * M.swell(t)
        if g <= 0.01:
            return None
        p = np.array([[SUMMIT[0], SUMMIT[1] - 10.0, ZM - 120.0]])
        out = [dict(pos=p, size=900.0, color=lin("#ffb98a"), alpha=0.09 * g, kind="soft", dof=0.0, fog=0.0),
               dict(pos=p, size=380.0, color=lin("#ffe2b0"), alpha=0.18 * g, kind="soft", dof=0.0, fog=0.0)]
        q = np.linspace(0.0, 1.0, 14)[:, None]
        for i, ang in enumerate(self.a + 0.01 * np.sin(0.2 * t)):
            d = np.array([np.cos(ang), np.sin(ang), 0.0])
            out.append(ribbon(p + q * d[None] * 950.0, width=8.0 + 50.0 * q[:, 0], color=lin("#ffe0b0"),
                              alpha=0.045 * g * self.k[i] * (1.0 - q[:, 0]), dof=0.0, fog=0.0))
        return out


class Shooting:
    """A shooting star across the high sky on the strongest cymbal crashes of the choruses."""

    def __init__(self):
        self.ev = [(t0, s) for t0, s in M.hits("cymbals", T_CHORUS, T_FINAL, 0.75)
                   if not (T_QUIET <= t0 < T_BUILD)]

    def sample(self, t):
        out = []
        for k, (t0, s) in enumerate(self.ev):
            u = (t - t0) / 1.0
            if not 0.0 <= u <= 1.0:
                continue
            r = np.random.default_rng(1000 + k)
            x0, y0 = r.uniform(-900, 900), r.uniform(420, 700)
            dx = -1.0 if x0 > 0 else 1.0
            head = np.array([x0 + dx * 400.0 * u, y0 - 120.0 * u, -1600.0])
            tail = head - np.array([dx * 160.0, -50.0, 0.0]) * min(u * 3.0, 1.0)
            pts = tail + (head - tail) * np.linspace(0.0, 1.0, 10)[:, None]
            a = s * np.sin(np.pi * u)
            out.append(ribbon(pts, width=np.linspace(0.0, 2.6, 10), color=lin("#fff3dc"),
                              alpha=np.linspace(0.0, 1.0, 10) * a, emit=2.0, dof=0.0, fog=0.0, reflect=False))
        return out


# ---------------------------------------------------------------------------------------------- the words
WORD_AT = (0.5, 0.72, 40.0)        # pinned to the picture, high over the scene


def _setup(scene):
    m = Mountain()
    BK.add_to(scene)
    scene.add("mother", MotherLight(), reflect=False)
    scene.add("morning star", MorningStar(), reflect=True)
    scene.add("shooting", Shooting(), reflect=False)
    scene.add("mountain", m, reflect=False, mask=Mask("sky", sky="flat", color="#05061a", source=MountainShape(m),
                                                       grow=4.0, soft=2.0))
    scene.add("embers", Embers(), reflect=True)
    scene.add("dew", Dew(), reflect=False)
    common = dict(face="screen", camera=CAMERA, arrive="stars", leave="stars", reflect=False, bright=0.95,
                  halo=0.8, sparkle=0.6)
    scene.add("compliment", Word(expr="Compliment", ride=WORD_AT, width=19.0, t_in=C_THREAD + 0.6,
                                 t_read0=C_READ[0], t_read1=C_READ[1], t_out=C_READ[1] + 1.4, n=28000, **common),
              reflect=False)
    scene.add("encouragement", Word(expr="Encouragement", ride=WORD_AT, width=22.0, t_in=E_THREADS[1],
                                    t_read0=E_READ[0], t_read1=E_READ[1], t_out=E_READ[1] + 1.4, n=30000, **common),
              reflect=False)
    scene.add("theme", Word(label="", lines=["The Words of Mother’s Love", "That Bring Peace"], ride=WORD_AT,
                            width=22.0, t_in=T_THEME, t_read0=T_THEME + 2.4, t_read1=T_FINAL - 2.2,
                            t_out=T_FINAL - 0.6, color="#ffe9c4", glow="#ffd9a0", n=34000, **common), reflect=False)


_NIGHT = dict(base="night", clouds=0.0, hills=0.0, sun_int=0.0, water="#020210", ripple=0.4, bokeh=0.1,
              dust_color="#ffd9a0", dust_color2="#c8b8ff")
LOOKS = dict(
    zion=dict(_NIGHT, sky_top="#03041a", sky_mid="#0a0e38", sky_hor="#241a58", stars=1.0, milky=0.9, mist=0.55,
              mist_color="#2a2260", mist_height=1.0, haze=0.3, haze_color="#1a1650", mirror=0.35, dust=0.25),
    glory=dict(_NIGHT, sky_top="#08051e", sky_mid="#1c1040", sky_hor="#4a2458", stars=0.85, milky=0.8, mist=0.6,
               mist_color="#4a2a60", mist_height=1.0, haze=0.35, haze_color="#3a2050", mirror=0.4, dust=0.35),
    hush=dict(_NIGHT, sky_top="#010110", sky_mid="#04062a", sky_hor="#100e3a", stars=1.0, milky=0.75, mist=0.5,
              mist_color="#1a1848", mist_height=1.0, haze=0.25, haze_color="#100e38", mirror=0.3, dust=0.15),
)
CUES = [("Opening title card", 0.0, None), ("Morning star", T_FANFARE, None), ("The kindling begins", T_VERSE, None),
        ("Compliment", C_THREAD, None), ("Paths of light", T_UNITY, None), ("The pillar rises", T_CHORUS, None),
        ("Mother's light", T_GLORY, None), ("The ridge ignites", T_CLIMAX, None), ("Encouragement", T_QUIET, None),
        ("To the whole world", T_BUILD, None), ("Theme words", T_THEME, None), ("Into the sphere", T_FINAL, None),
        ("The Earth", T_WORLD, None), ("Emblem whole", T_LOGO[1], None), ("End card settled", T_ENDCARD[1], None),
        ("Music ends, calm hold", SONG_END, TOTAL)]

P3D = dict(
    camera=CAMERA,
    world=BK.world(dict(looks=LOOKS, look=[(0.0, "zion"), (T_GLORY, "glory", 2.0), (T_QUIET - 1.0, "hush", 4.0),
                                           (T_BUILD, "zion", 5.0)], arch=None, star_turn=lambda t: 0.25 * t,
                        react=dict(beat=0.15, level=0.15))),
    setup=_setup,
)
