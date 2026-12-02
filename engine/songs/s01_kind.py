"""Song 01, All You Stars of Zion: "The First Kind Word" (approved design, 2026-12-02; concert bible section 0,
reflect the campaign; project-docs/concert-bible/songs/s01.md).

The concert opens in the dark: on the night side of the Earth one small home glows, a kind word rises from it and
a neighbour answers, and kind words pass from place to place in many languages until a mother's love has reached
the whole world and peace settles over it ("Where a mother's love reaches, peace settles"). Greeting (the first
word), Compliment (the climax) and Encouragement (the dark place reached last) carry the story. No people. The
shared bookends (title card, corner logo, Earth-to-emblem ending, night end card) come from
engine/concert_bookends.py; the Earth on screen becomes the emblem's globe.

Music: the concert recording (brass ensemble, 3:08; Drive only), unstretched from 0.0 s, then the 15 s calm hold.
Times come from the measured sync (tools/full_s01/sync/react_s01.json, numbers only). The beat carries the words
from place to place (a new light and a new arc on the beat), the swells widen and warm the light, the quiet
passages slow the spreading, and the biggest bloom lands on the climax; no effect for every little sound.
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
from p3d.camera import Move, Rig  # noqa: E402
from p3d.words import Word  # noqa: E402

TOTAL = 203.0
NFRAMES = int(round(TOTAL * FPS))  # noqa: F405
SONG_END, MUSIC_END = 187.97, 186.9
BOTTOM_CALM = 0.0
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE
TAU = 2.0 * np.pi

M = Music("tools/full_s01/sync/react_s01")
BEATS = np.asarray(M.beats, np.float64)


def bar(t):
    return M.nearest(t)


def sec(k):
    return M.section_start(k - 1)


def on_beat(t):
    return float(BEATS[np.argmin(np.abs(BEATS - t))])


def ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def win(t, a, b, fin=1.0, fout=1.0):
    return float(ss(a, a + fin, t) * (1.0 - ss(b - fout, b, t)))


def after(t, t0, decay):
    """1 at t0, falling away over `decay` seconds after it (0 before)."""
    return float(np.exp(-(t - t0) / decay)) if t >= t0 else 0.0


# ---------------------------------------------------------------------------------------------- times
T_CARD = (0.8, 3.2, bar(13.5), bar(15.2))
T_HOME = on_beat(16.2)                # the first home begins to glow
T_VERSE = sec(3)                      # 25.72
G_READ = (27.6, 33.8)                 # Greeting
T_ANSWER = on_beat(29.4)              # the neighbour answers
T_UNITY = sec(4)                      # 50.04
T_CHORUS = sec(5)                     # 62.00
T_CLIMAX = bar(101.9)                 # 101.94 the bloom
C_READ = (T_CLIMAX + 1.4, 108.5)      # Compliment
T_QUIET = sec(8)                      # 113.12 one place is still dark
E_IN = 120.58
E_READ = (E_IN + 1.4, 127.1)          # Encouragement
T_REACHED = 126.64                    # the trumpet's entry: the dark place lights
T_BUILD = sec(9)                      # 131.94 the wave of peace around the globe
T_THEME = sec(10)                     # 151.98
T_FINAL = sec(11)                     # 167.58
T_WORLD = bar(173.3)                  # 173.32 the shared ending takes the globe
T_BURST = bar(179.8)
T_LOGO = (179.43, 181.43)             # whole on the last swell's peak (181.43)
T_ENDCARD = (181.43, bar(183.8))

# ---------------------------------------------------------------------------------------------- the Earth
# The whole scene is built level (below) and then tilted up by TILT about the x axis, so the camera always
# looks up into the open star dome and never down onto the world's lake (the engine's floor at y = 0).
TILT = np.radians(58.0)
Q = np.array(((1.0, 0.0, 0.0), (0.0, np.cos(TILT), np.sin(TILT)), (0.0, -np.sin(TILT), np.cos(TILT))))


def tw(v):
    """A level-built point or direction in the tilted world."""
    return np.asarray(v, np.float64) @ Q.T


C_L = np.array((0.0, -360.0, -600.0))       # the Earth's centre (level): a sphere seen from above its night side
C = tw(C_L)
R = 500.0
R_BODY = 0.975 * R                          # the dark body sits just under the lights (the mask hides by depth)
UP = tw((0.0, 1.0, 0.0))                      # the scene's up (the camera's up)


def _face():
    """The direction from the Earth's centre to the point 8 degrees below level from the origin."""
    d = np.array((0.0, -np.sin(np.radians(8.0)), -np.cos(np.radians(8.0))))
    b = np.dot(d, -C_L)
    c = np.dot(C_L, C_L) - R * R
    t = -b - np.sqrt(b * b - c)
    v = t * d - C_L
    return v / np.linalg.norm(v)


_F = _face()
_Rl = np.cross((0.0, 1.0, 0.0), _F)
_Rl /= np.linalg.norm(_Rl)
FACE, _RIGHT, _UP2 = tw(_F), tw(_Rl), tw(np.cross(_F, _Rl))


def normal(lat, lon):
    """The outward direction at lat/lon (degrees, measured from the face toward us)."""
    la, lo = np.radians(np.asarray(lat, np.float64)), np.radians(np.asarray(lon, np.float64))
    return (np.cos(la)[..., None] * (np.cos(lo)[..., None] * FACE + np.sin(lo)[..., None] * _RIGHT)
            + np.sin(la)[..., None] * _UP2)


def on_earth(lat, lon, h=0.0):
    return C + (R + h) * normal(lat, lon)


def angle(a, b):
    return np.degrees(np.arccos(np.clip(np.sum(a * b, -1), -1.0, 1.0)))


N_HOME = normal(6.0, -8.0)
HOME = C + (R + 4.5) * N_HOME
N_NEIGHBOUR = normal(9.0, 12.0)
N_DARK = normal(-16.0, 40.0)                # the place reached last (Encouragement)
DARK = C + (R + 4.5) * N_DARK


# ---------------------------------------------------------------------------------------------- the camera
def _rot(a_deg):
    """A turn of a_deg about the scene's up (an orbit round the Earth's axis through its centre)."""
    a = np.radians(a_deg)
    c, s = np.cos(a), np.sin(a)
    return Q @ np.array(((c, 0.0, s), (0.0, 1.0, 0.0), (-s, 0.0, c))) @ Q.T


EYE0 = np.zeros(3)
D_EYE = (EYE0 - C) / np.linalg.norm(EYE0 - C)


def above(n, alt, lean=0.55):
    """An eye `alt` metres over the Earth, above the place with outward direction n, leaning back toward the
    opening view (so the place is seen at a slant, the sky above it)."""
    d = n + lean * D_EYE
    return C + d / np.linalg.norm(d) * (R + alt)


def framed(eye, p, y, fov):
    """The point to look at so that p sits `y` of the way up the picture (centred across)."""
    f = p - eye
    dist = np.linalg.norm(f)
    f /= dist
    u = UP - f * np.dot(UP, f)
    u /= np.linalg.norm(u)
    return p + u * (0.5 - y) * 2.0 * dist * np.tan(np.radians(fov) / 2.0)

CAM_KEYS = [  # time, eye, look, fov.  Eyes near the globe are given directly; far eyes as distance from C.
    (0.0, tw((0.0, 52.0, 90.0)), tw((0.0, 90.0, -240.0)), 46.0),
    (T_CARD[2], tw((0.0, 38.0, 64.0)), tw((0.0, 42.0, -240.0)), 45.0),
    (T_VERSE, tw((-12.0, -33.0, -42.0)), HOME + tw((0.0, 33.0, 0.0)), 42.0),
    (G_READ[1], tw((6.0, -38.0, -52.0)), HOME + 0.5 * (C + (R + 4.5) * N_NEIGHBOUR - HOME) + tw((0.0, 30.0, 0.0)), 41.0),
    (T_UNITY, _rot(5.0) @ (EYE0 - C) * 1.05 + C, C + (R + 40.0) * normal(10.0, 2.0), 44.0),
    (T_CHORUS, _rot(-3.0) @ (EYE0 - C) * 1.12 + C, C + (R + 40.0) * normal(14.0, -4.0), 46.0),
    (sec(7), _rot(-9.0) @ (EYE0 - C) * 1.22 + C, C + (R + 40.0) * normal(18.0, -6.0), 47.0),
    (T_CLIMAX, _rot(-12.0) @ (EYE0 - C) * 1.14 + C, C + (R + 40.0) * normal(16.0, -6.0), 43.0),
    (bar(106.8), _rot(-11.0) @ (EYE0 - C) * 1.18 + C, C + (R + 40.0) * normal(16.0, -2.0), 45.0),
    (T_QUIET, _rot(4.0) @ (EYE0 - C) * 1.16 + C, C + (R + 40.0) * normal(-4.0, 24.0), 44.0),
    (E_IN, above(N_DARK, 700.0), framed(above(N_DARK, 700.0), DARK, 0.38, 42.0), 42.0),   # the dark place low
    (bar(127.1), above(N_DARK, 560.0, lean=0.45), framed(above(N_DARK, 560.0, lean=0.45), DARK, 0.38, 41.0), 41.0),
    (T_BUILD, _rot(10.0) @ (EYE0 - C) * 1.5 + C, C + (R + 20.0) * normal(-4.0, 20.0), 44.0),
    (bar(146.4), _rot(4.0) @ (EYE0 - C) * 3.6 + C, C + 0.5 * (R + 20.0) * normal(0.0, 10.0), 44.0),
    (T_THEME, _rot(0.0) @ (EYE0 - C) * 5.4 + C, C + tw((0.0, 180.0, 0.0)), 42.0),
    (T_FINAL, _rot(-3.0) @ (EYE0 - C) * 7.2 + C, C + tw((0.0, 260.0, 0.0)), 41.0),
]
_D_WORLD = 8000.0                       # the Earth at the ending: a small globe in the upper picture
_dir = (EYE0 - C) / np.linalg.norm(EYE0 - C)
_dir_w = _rot(-5.0) @ tw((0.0, 0.16, 1.0))
_dir_w /= np.linalg.norm(_dir_w)
_eye_w = C + _dir_w * _D_WORLD
_half = _D_WORLD * np.tan(np.radians(40.0) / 2.0)
_look_w = C - UP * 0.24 * _half
CAM_KEYS += [(T_WORLD, _eye_w, _look_w, 40.0),
             (TOTAL, C + _dir_w * (_D_WORLD * 0.965), C - UP * 0.24 * _half * 0.965, 40.0)]
_kt = np.array([k[0] for k in CAM_KEYS])
_KE = np.array([np.asarray(k[1], np.float64) for k in CAM_KEYS])
_KL = np.array([np.asarray(k[2], np.float64) for k in CAM_KEYS])
_KF = np.array([k[3] for k in CAM_KEYS])


def _seg(t):
    i = int(np.clip(np.searchsorted(_kt, t) - 1, 0, len(_kt) - 2))
    u = float(np.clip((t - _kt[i]) / (_kt[i + 1] - _kt[i]), 0.0, 1.0))
    return i, u * u * (3.0 - 2.0 * u)


def _lerp_eye(i, u):
    """Between two eyes: the distance from the Earth's centre changes evenly in its logarithm (so a long pull
    back starts gently and does not rush), the direction turns smoothly."""
    a, b = _KE[i] - C, _KE[i + 1] - C
    ra, rb = np.linalg.norm(a), np.linalg.norm(b)
    d = a / ra * (1.0 - u) + b / rb * u
    d /= np.linalg.norm(d)
    return C + d * float(np.exp(np.log(ra) * (1.0 - u) + np.log(rb) * u))


class _Path(Move):
    """The keyed path (keys on bar lines and section starts) plus a slow wander so the view is never still."""

    def __init__(self):
        super().__init__(0.0, TOTAL, fov=self.fov_at, aperture=0.0, blend=0.0)

    def fov_at(self, t):
        i, u = _seg(t)
        return float(_KF[i] * (1.0 - u) + _KF[i + 1] * u)

    def pose(self, t):
        i, u = _seg(t)
        p = _lerp_eye(i, u)
        q = _KL[i] * (1.0 - u) + _KL[i + 1] * u
        alt = max(np.linalg.norm(p - C) - R, 30.0)
        k = (alt / 200.0) * (1.0 - 0.8 * float(ss(T_FINAL, T_WORLD, t)))
        w = tw((1.4 * np.sin(0.13 * t), 0.8 * np.sin(0.09 * t + 1.0), 1.0 * np.sin(0.07 * t + 2.0)))
        return p + k * w, q


CAMERA = Rig([_Path()], blend=1.0, handheld=0.0, min_height=None, up=tuple(UP))


def cam_at(t):
    return CAMERA.state(t)


def px_scale(t, at):
    """Metres per share of the picture's height at point `at` seen from the camera at t."""
    c = cam_at(t)
    d = float(np.linalg.norm(np.asarray(at, np.float64) - np.asarray(c.pos, np.float64)))
    return 2.0 * d * np.tan(np.radians(c.fov) / 2.0)


# ---------------------------------------------------------------------------------------------- bookends
BK = Bookends(CAMERA, title="All You Stars of Zion")
BK.title_card(t_in=T_CARD[0], t_read=T_CARD[1], t_leave=T_CARD[2], t_gone=T_CARD[3],
              beats=[b for b in M.beats if b < T_CARD[3]])
BK.corner(windows=[(16.5, 24.5), (140.0, 150.0), (155.5, 165.5)])
FIN = BK.ending(t_world=T_WORLD, t_burst=T_BURST, t_logo=T_LOGO, t_card=T_ENDCARD, card="night",
                earth=tuple(C), radius=R, hold_until=TOTAL + 5.0)

# ---------------------------------------------------------------------------------------------- colours
CREAM, GOLD, CORAL, ROSE, LEAF, LAV = (lin(h) for h in ("#fff1d8", "#ffd27a", "#ff8a6a", "#f6a0c0", "#8fd49a",
                                                        "#b8c4ff"))
WARM = [CORAL, ROSE, GOLD, LEAF, LAV]


# ---------------------------------------------------------------------------------------------- the lights
def _schedule(dh):
    """When each place lights, by its angle from the first home: slowly at first, faster on the choruses, the
    rest of the world on the build."""
    xp = [0.0, 3.0, 6.0, 14.0, 30.0, 44.0, 70.0, 110.0, 180.0]
    fp = [T_HOME, T_ANSWER, 38.0, T_CHORUS, T_CLIMAX - 1.0, T_QUIET - 1.0, 140.0, 148.0, 151.0]
    return np.interp(dh, xp, fp)


class Lights:
    """Every place on the Earth's land: dark at first (a faint blue trace of the land), each lighting warm cream
    on a beat as the kind word reaches it, with a brief flash; a warm haze over the lit land."""

    def __init__(self, n=60000, seed=3):
        r = np.random.default_rng(seed)
        i = np.arange(n) + 0.5
        phi = np.arccos(1.0 - 2.0 * i / n)
        th = np.pi * (1.0 + 5.0 ** 0.5) * i
        nrm = np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)
        nrm += r.normal(0.0, 0.004, nrm.shape)
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        # land: a smooth random field on the sphere (continents), lit places clustered in it (towns)
        f = np.zeros(n)
        for k in range(9):
            d = r.normal(size=3)
            d /= np.linalg.norm(d)
            f += np.sin(nrm @ d * (2.0 + 1.3 * k) + r.uniform(0.0, TAU)) / (1.0 + 0.35 * k)
        town = np.zeros(n)
        for k in range(4):
            d = r.normal(size=3)
            d /= np.linalg.norm(d)
            town += np.sin(nrm @ d * (11.0 + 5.0 * k) + r.uniform(0.0, TAU))
        land = (f > 0.15) | (np.sum(nrm * N_HOME, 1) > np.cos(np.radians(5.0))) | (np.sum(nrm * N_DARK, 1) > np.cos(np.radians(12.0)))
        keep = land & (r.random(n) < 0.10 + 0.22 * (town > 0.8))
        nrm = nrm[keep]
        self.n = nrm
        self.p = C + (R + 4.0) * nrm
        m = len(nrm)
        self.s = r.random(m)
        dh = angle(nrm, N_HOME[None])
        lit = _schedule(dh) + r.uniform(-1.5, 1.5, m)
        dd = angle(nrm, N_DARK[None])
        dark = dd < 13.0
        lit[dark] = T_REACHED + dd[dark] * 0.12
        self.dark = dark
        # each place lights on a beat (the light the word brings arrives with the music)
        lit = np.where(lit > T_HOME + 1.0, BEATS[np.clip(np.searchsorted(BEATS, lit), 0, len(BEATS) - 1)], lit)
        h = int(np.argmin(dh))
        lit[h] = T_HOME
        self.home = h
        nb = int(np.argmin(angle(nrm, N_NEIGHBOUR[None])))
        lit[nb] = T_ANSWER
        self.neighbour = nb
        self.lit = lit
        self.col = np.where(self.s[:, None] < 0.72, CREAM[None], GOLD[None])
        self.col[self.s > 0.93] = ROSE
        # the arcs: each place is reached from the nearest place that was already lit
        self.parent = np.full(m, -1)
        order = np.argsort(lit)
        for j in order[1:]:
            if lit[j] > 152.0:
                continue
            ok = np.flatnonzero(lit < lit[j] - 0.5)
            if not len(ok):
                continue
            pick = ok[np.argmin(angle(nrm[ok], nrm[j][None]))]
            self.parent[j] = pick

    def scale(self, t):
        c = cam_at(t)
        alt = max(np.linalg.norm(np.asarray(c.pos) - C) - R, 30.0)
        return max(1.0, alt / 180.0) ** 0.7

    def dim(self, t):
        """Far away the lights crowd together: each gets fainter so the globe glows, never glares."""
        return self.scale(t) ** -0.75

    def sample(self, t):
        k = self.scale(t)
        dt = t - self.lit
        on = ss(0.0, 0.35, dt)
        flash = np.where(dt >= 0.0, np.exp(-np.clip(dt, 0.0, 50.0) / 0.7), 0.0)
        bloom = 0.9 * after(t, T_CLIMAX, 3.5) + 0.6 * after(t, T_REACHED, 2.5) * self.dark
        lift = 0.85 + 0.12 * M.swell(t) + 0.10 * M.downbeat(t)
        gone = 1.0 - float(ss(T_WORLD + 0.4, T_LOGO[0], t))
        a = (0.05 + 0.85 * on * lift + 0.6 * flash + 0.5 * on * bloom) * gone * self.dim(t)
        col = self.col * on[:, None] + LAV[None] * 0.35 * (1.0 - on[:, None])
        size = (0.9 + 1.4 * on + 2.6 * flash + 1.2 * on * bloom) * k
        out = [dict(pos=self.p, size=size, color=col, alpha=a, emit=1.2 + 0.8 * on + flash, kind="soft", dof=0.0,
                    fog=0.0, reflect=False)]
        lit = np.flatnonzero((on > 0.5) & (self.s < 0.12))
        if len(lit):
            out.append(dict(pos=self.p[lit], size=18.0 * k, color=lin("#ffe2b8"),
                            alpha=(0.03 + 0.03 * bloom[lit]) * gone * self.dim(t) ** 1.5,
                            kind="soft", dof=0.0, fog=0.0, reflect=False))
        return out


class Rim:
    """The air on the Earth's rim: cold blue at first, warming to cream as the love spreads; it swells with the
    brass."""

    def sample(self, t):
        c = cam_at(t)
        e = np.asarray(c.pos, np.float64)
        v = C - e
        dist = np.linalg.norm(v)
        f = v / dist
        r_ = np.cross(f, UP)
        r_ /= np.linalg.norm(r_)
        u_ = np.cross(r_, f)
        rr = R * np.sqrt(1.0 - (R / dist) ** 2) * 1.004
        a = np.linspace(0.0, TAU, 1200, endpoint=False)
        rim = C - f * (R * R / dist) + rr * (np.cos(a)[:, None] * r_ + np.sin(a)[:, None] * u_)
        warm = float(ss(30.0, 150.0, t))
        col = lin("#5b7cff") * (1.0 - warm) + lin("#ffe6c0") * warm
        gone = 1.0 - float(ss(T_WORLD, T_WORLD + 2.0, t))
        k = max(1.0, (dist - R) / 180.0) ** 0.85
        al = (0.016 + 0.026 * warm) * (0.85 + 0.3 * M.swell(t)) * gone * k ** -0.5
        if al <= 0.0:
            return None
        return dict(pos=rim, size=7.0 * k, color=col, alpha=al, kind="soft", dof=0.0, fog=0.0, reflect=False)


class EarthShape:
    """The Earth's dark body (the mask): a fine sphere; it draws in with the ending's globe, then goes."""

    def __init__(self, m=320000):
        i = np.arange(m) + 0.5
        phi = np.arccos(1.0 - 2.0 * i / m)
        th = np.pi * (1.0 + 5.0 ** 0.5) * i
        self.n = np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)

    def sample(self, t):
        if t > T_LOGO[1]:
            return None
        c = cam_at(t)
        to_eye = np.asarray(c.pos, np.float64) - C
        d = np.linalg.norm(to_eye)
        keep = self.n @ (to_eye / d) > R_BODY / d - 0.08
        sc = FIN.scale(t) if t > T_WORLD else 1.0
        size = max(3.0, 0.0022 * (d - R))           # covers the gaps between points, a couple of pixels
        body = R - max(R - R_BODY, 0.6 * size)       # always well under the lights, so none is hidden
        return dict(pos=C + body * sc * self.n[keep], size=size, color=(0, 0, 0), alpha=1.0, kind="soft", dof=0.0,
                    fog=0.0, reflect=False)


class Arcs:
    """Kind words passing between places: an arc of warm light from a lit place to the next, a bright head
    running along it on the way (about a second), the arc fading after it lands."""

    def __init__(self, lights, extra=()):
        L = lights
        self.L = L
        seg = []
        for j in np.flatnonzero(L.parent >= 0):
            t1 = L.lit[j]
            # fewer arcs as the light races (each one still visible)
            if t1 > T_CHORUS and L.s[j] > (0.55 if t1 < T_BUILD else 0.22):
                continue
            seg.append((int(L.parent[j]), int(j), t1 - 1.0, t1))
        self.seg = seg + list(extra)
        self.t0 = np.array([s[2] for s in self.seg])
        self.t1 = np.array([s[3] for s in self.seg])

    def sample(self, t):
        act = np.flatnonzero((self.t0 <= t) & (t <= self.t1 + 2.2))
        if not len(act):
            return None
        k = self.L.scale(t)
        gone = 1.0 - float(ss(T_FINAL + 3.0, T_WORLD, t))
        dim = self.L.dim(t) ** 0.5
        out, heads = [], []
        q = np.linspace(0.0, 1.0, 28)
        for idx in act:
            i, j, t0, t1 = self.seg[idx]
            a = self.L.p[i] if isinstance(i, (int, np.integer)) else np.asarray(i)
            b = self.L.p[j]
            u = float(np.clip((t - t0) / (t1 - t0), 0.0, 1.0))
            nrm = (a + b) / 2.0 - C
            nrm /= np.linalg.norm(nrm)
            h = 0.3 * np.linalg.norm(b - a) + 6.0
            pts = a[None] + (b - a)[None] * q[:, None] + nrm[None] * (h * 4.0 * q * (1.0 - q))[:, None]
            m = max(2, int(round(28 * u)))
            fade = 1.0 - float(ss(t1 + 0.4, t1 + 2.2, t))
            col = WARM[idx % 5] * 0.75 + 0.25
            out.append(ribbon(pts[:m], width=0.5 * k, color=col, alpha=0.4 * fade * gone * dim, emit=1.3, dof=0.0, fog=0.0,
                              reflect=False))
            if u < 1.0:
                heads.append(pts[m - 1])
        if heads:
            out.append(dict(pos=np.array(heads), size=2.2 * k, color=CREAM, alpha=0.95 * gone, emit=2.2,
                            kind="spark", dof=0.0, fog=0.0, reflect=False))
        return out


class Bubble:
    """A kind word rising from a place like the campaign's glowing speech bubbles: a rounded outline with a
    little tail, turned to the camera, sized as a share of the picture so it reads at any distance."""

    def __init__(self, at, t0, text, share=0.075, life=5.6, color=CREAM, lift=None):
        self.at = at if callable(at) else (lambda t, a=np.asarray(at, np.float64): a)
        self.t0, self.t1, self.text, self.c = t0, t0 + life, text, color
        self.h = share * px_scale(t0 + 1.5, self.at(t0 + 1.5))
        self.w = self.h * (1.1 + 0.36 * len(text))
        p = self.at(t0)
        self.up = (p - C) / np.linalg.norm(p - C) if lift is None else lift

    def centre(self, t):
        u = float(ss(self.t0, self.t0 + 3.5, t))
        return self.at(t) + self.up * self.h * (1.1 + 0.9 * u)

    def sample(self, t):
        g = float(ss(self.t0, self.t0 + 0.7, t) * (1.0 - ss(self.t1 - 0.9, self.t1, t)))
        if g <= 0.0:
            return None
        r_, u_, f_ = cam_at(t).basis()
        c = self.centre(t)
        a = np.linspace(0.0, TAU, 150, endpoint=False)
        x = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.35 * self.w / 2.0
        y = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.35 * self.h / 2.0
        tail = np.array([[-self.w * 0.20, -self.h * 0.5], [-self.w * 0.25, -self.h * 0.82],
                         [-self.w * 0.27, -self.h * 1.0], [-self.w * 0.14, -self.h * 0.72],
                         [-self.w * 0.06, -self.h * 0.5]])
        xy = np.concatenate([np.stack([x, y], 1), tail])
        pos = c[None] + xy[:, :1] * r_[None] + xy[:, 1:] * u_[None]
        return [dict(pos=pos, size=self.h * 0.05, color=self.c, alpha=0.85 * g, emit=1.5, kind="soft", dof=0.0,
                     fog=0.0, reflect=False),
                dict(pos=c[None], size=self.w * 1.5, color=self.c, alpha=0.05 * g, kind="soft", dof=0.0, fog=0.0,
                     reflect=False)]


class Petals:
    """Carnation petals and small leaves drifting close past the lens (they travel with the camera), more as
    the love spreads."""

    def __init__(self, n=70, seed=11):
        r = np.random.default_rng(seed)
        self.p = np.stack([r.uniform(-1.0, 1.0, n), r.uniform(-1.0, 1.0, n), r.uniform(4.0, 12.0, n)], 1)
        self.s = r.random((n, 3))
        self.col = np.where(self.s[:, :1] < 0.42, CORAL[None], np.where(self.s[:, :1] < 0.8, ROSE[None], LEAF[None]))
        self.start = T_VERSE + 0.6 + (np.arange(n) / n) ** 1.3 * 120.0

    def sample(self, t):
        on = ss(self.start, self.start + 3.0, t) * (1.0 - float(ss(T_FINAL + 2.0, T_WORLD, t)))
        on = on * (1.0 + 0.6 * after(t, T_CLIMAX, 4.0))
        if not np.any(on > 0.0):
            return None
        c = cam_at(t)
        r_, u_, f_ = c.basis()
        d = self.p[:, 2]
        half = d * np.tan(np.radians(c.fov) / 2.0)
        swirl = 1.0 + 2.5 * after(t, T_CLIMAX, 3.0)
        x = (self.p[:, 0] + 0.08 * np.sin(0.3 * t * swirl + self.s[:, 0] * 9.0)) * half * 1.9
        y = (((self.p[:, 1] + 1.0 - 0.035 * t * (0.4 + self.s[:, 1])) % 2.0) - 1.0) * half * 1.15
        pos = np.asarray(c.pos)[None] + x[:, None] * r_[None] + y[:, None] * u_[None] + d[:, None] * f_[None]
        rot = np.stack([t * (0.5 + self.s[:, 0]), t * (0.7 + self.s[:, 2])], 1)
        return dict(pos=pos, size=d * (0.010 + 0.008 * self.s[:, 2]), color=self.col, alpha=0.38 * np.minimum(on, 1.0),
                    kind="petal", rot=rot, dof=0.0, fog=0.0, reflect=False)


class Starfield:
    """The stars, far out round the whole scene (the film's own: the camera looks up into the sky at every
    angle), denser along a soft band like the Milky Way, twinkling; the Earth's dark body hides those behind it."""

    def __init__(self, n=9000, dist=30000.0, seed=13):
        r = np.random.default_rng(seed)
        d = r.normal(size=(n, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        band_n = tw((0.45, 0.30, 0.84))
        band_n /= np.linalg.norm(band_n)
        nb = int(n * 0.4)
        e1 = np.cross(band_n, (0.0, 1.0, 0.0))
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(band_n, e1)
        a = r.uniform(0.0, TAU, nb)
        b = np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2 + r.normal(0.0, 0.10, nb)[:, None] * band_n
        d[:nb] = b / np.linalg.norm(b, axis=1, keepdims=True)
        self.p = C + d * dist
        mag = r.random(n) ** 4
        mag[:nb] *= 0.5
        self.size = dist * (0.0010 + 0.0028 * mag)
        self.alpha = 0.25 + 0.75 * mag
        tint = r.random(n)
        self.col = np.where(tint[:, None] < 0.2, lin("#c8d4ff")[None], np.where(tint[:, None] > 0.88,
                                                                                lin("#ffe2c0")[None], 1.0))
        self.bright = mag > 0.55

    def sample(self, t):
        g = 1.0 - 0.3 * float(ss(T_THEME, T_FINAL, t))
        b = self.bright
        return [dict(pos=self.p, size=self.size, color=self.col, alpha=self.alpha * g, kind="soft", twinkle=0.55,
                     dof=0.0, fog=0.0, reflect=False),
                dict(pos=self.p[b], size=self.size[b] * 1.6, color=self.col[b] if np.ndim(self.col) == 2 else 1.0,
                     alpha=self.alpha[b] * 0.6 * g, kind="spark", twinkle=0.4, dof=0.0, fog=0.0, reflect=False)]


class FirstLight:
    """The first home: a soft warm halo that breathes on the bar lines (the brightest place until the climax)."""

    def __init__(self, lights):
        self.p = lights.p[lights.home]

    def sample(self, t):
        g = float(ss(T_HOME, T_HOME + 2.0, t)) * (1.0 - float(ss(T_BUILD, T_THEME, t)))
        if g <= 0.0:
            return None
        k = max(1.0, (np.linalg.norm(np.asarray(cam_at(t).pos) - C) - R) / 180.0) ** 0.85
        d = M.downbeat(t)
        return [dict(pos=self.p[None], size=32.0 * k * (1.0 + 0.12 * d), color=lin("#ffe2b8"), alpha=0.22 * g,
                     kind="soft", dof=0.0, fog=0.0, reflect=False),
                dict(pos=self.p[None], size=1.8 * k, color=CREAM, alpha=g, emit=2.2, kind="spark", dof=0.0, fog=0.0,
                     reflect=False)]


# ---------------------------------------------------------------------------------------------- kind words
def _place_near(lights, n_dir, t_ready, rng, spread=14.0):
    """A place lit by t_ready, near the direction n_dir (so a bubble rises from a lit place)."""
    ok = np.flatnonzero((lights.lit < t_ready) & ~lights.dark)
    d = angle(lights.n[ok], n_dir[None])
    near = ok[d < spread]
    pool = near if len(near) else ok[np.argsort(d)[:20]]
    return int(rng.choice(pool))


def _bubbles(lights):
    rng = np.random.default_rng(5)
    out = [(lights.p[lights.home], 26.5, "How are you?", 6.4),
           (lights.p[lights.neighbour], T_ANSWER + 0.3, "Gracias", 5.0)]
    seq = [(on_beat(36.2), "Hello", (10.0, -18.0)), (on_beat(41.6), "Bonjour", (2.0, 14.0)),
           (on_beat(46.8), "Merci", (16.0, 4.0)), (on_beat(52.4), "Thank you", (-4.0, -20.0)),
           (on_beat(57.4), "Hola", (20.0, -10.0)),
           (on_beat(65.0), "Cheer up", (14.0, 18.0)), (on_beat(70.6), "Danke", (24.0, -18.0)),
           (on_beat(76.4), "Obrigado", (6.0, -30.0)), (on_beat(82.0), "Grazie", (28.0, 6.0)),
           (on_beat(88.0), "Salamat", (0.0, 26.0)), (on_beat(94.0), "Asante", (22.0, -28.0)),
           (on_beat(102.3), "Thank you", (16.0, -14.0)), (on_beat(103.2), "Gracias", (24.0, 6.0)),
           (on_beat(104.1), "Merci", (10.0, -32.0)),
           (on_beat(134.0), "Hello", (-30.0, 10.0)), (on_beat(139.0), "Grazie", (40.0, 50.0)),
           (on_beat(144.0), "Cheer up", (-40.0, -20.0))]
    for t0, text, (la, lo) in seq:
        j = _place_near(lights, normal(la, lo), t0 - 0.5, rng)
        out.append((lights.p[j], t0, text, 5.2))
    return out


def _encouragement(lights):
    """Words flying to the dark place from every side (on the beats before the trumpet), each landing on it."""
    rng = np.random.default_rng(9)
    words = ["Cheer up", "Ánimo", "Courage", "Força", "Coraggio", "Mut"]
    beats = [b for b in BEATS if E_IN + 0.3 <= b <= T_REACHED - 1.0]
    pick = np.linspace(0, len(beats) - 1, len(words)).round().astype(int)
    bubbles, arcs = [], []
    target = int(np.argmin(angle(lights.n, N_DARK[None])))
    for k, w in enumerate(words):
        t0 = beats[pick[k]]
        ang = np.radians(np.linspace(150.0, 390.0, len(words))[k])      # the sides and the near side (low in view)
        side = normal(-16.0 + 15.0 * np.sin(ang), 40.0 + 24.0 * np.cos(ang))
        j = _place_near(lights, side, t0 - 0.5, rng, spread=5.0)
        bubbles.append((lights.p[j], t0, w, 4.6))
        arcs.append((j, target, t0 + 0.6, T_REACHED))
    return bubbles, arcs


class Ring:
    """The theme: kind words in many languages ringing the glowing Earth, turning slowly round it."""

    WORDS = ["Thank you", "Gracias", "Merci", "Cheer up", "Hello", "Danke", "Obrigado", "Grazie", "Hola",
             "Salamat"]

    def __init__(self):
        n = len(self.WORDS)
        # round the globe, leaving the top clear for the theme words
        self.a0 = np.radians(np.linspace(-150.0, 150.0, n)) - np.pi / 2.0

    def at(self, k):
        def f(t):
            c = cam_at(t)
            r_, u_, f_ = c.basis()
            a = self.a0[k] + 0.012 * (t - T_THEME)
            return C + 1.75 * R * (np.cos(a) * r_ + 0.9 * np.sin(a) * u_)
        return f


def _setup(scene):
    L = Lights()
    BK.add_to(scene)
    scene.add("earth", Rim(), reflect=False, mask=Mask("sky", sky="flat", color="#070a22", source=EarthShape(),
                                                        grow=5.0, soft=2.0))
    scene.add("stars", Starfield(), reflect=False)
    scene.add("lights", L, reflect=False)
    scene.add("first light", FirstLight(L), reflect=False)
    eb, ea = _encouragement(L)
    scene.add("arcs", Arcs(L, extra=ea), reflect=False)
    scene.add("petals", Petals(), reflect=False)
    common = dict(face="screen", camera=CAMERA, arrive="stars", leave="stars", reflect=False, bright=1.0, halo=0.9,
                  sparkle=0.6)
    WORD_AT = (0.5, 0.79, 40.0)
    for name, t0, r0, r1 in (("Greeting", 26.2, G_READ[0], G_READ[1]), ("Compliment", T_CLIMAX, C_READ[0], C_READ[1]),
                             ("Encouragement", E_IN, E_READ[0], E_READ[1])):
        scene.add("word " + name, Word(expr=name, ride=WORD_AT, width=26.0, t_in=t0, t_read0=r0, t_read1=r1,
                                       t_out=r1 + 1.6, n=40000, **common), reflect=False)
    scene.add("theme", Word(label="", lines=["The Words of Mother’s Love", "That Bring Peace"], ride=WORD_AT,
                            width=22.0, t_in=T_THEME, t_read0=T_THEME + 2.4, t_read1=T_FINAL - 2.2,
                            t_out=T_FINAL - 0.6, color="#ffe9c4", glow="#ffd9a0", n=34000, **common), reflect=False)
    bubbles = [Bubble(at, t0, text, life=life) for at, t0, text, life in _bubbles(L) + eb]
    ring = Ring()
    for k, text in enumerate(ring.WORDS):
        t0 = on_beat(T_THEME + 0.8 + 0.9 * k)
        bubbles.append(Bubble(ring.at(k), t0, text, share=0.05, life=T_FINAL + 2.4 - t0,
                              color=[CREAM, GOLD, ROSE][k % 3] * 0.6 + CREAM * 0.4, lift=np.zeros(3)))
    for k, b in enumerate(bubbles):
        scene.add("bubble %d" % k, b, reflect=False)
        scene.add("bubble text %d" % k, Word(label="", lines=[b.text], pos=b.centre, width=b.w * 0.74,
                                             t_in=b.t0 + 0.3, t_read0=b.t0 + 1.0, t_read1=b.t1 - 0.9, t_out=b.t1,
                                             color="#fff4e4", glow="#ffd9a0", n=9000, **common), reflect=False)


LOOKS = dict(night=dict(base="night", sky_top="#04051c", sky_mid="#070a28", sky_hor="#0a0d30", stars=0.0, milky=0.0,
                        clouds=0.0, hills=0.0, mist=0.0, haze=0.0, sun_int=0.0, mirror=0.0, water="#070a22", dust=0.12,
                        dust_color="#ffd9a0", dust_color2="#c8b8ff", bokeh=0.05))
CUES = [("Opening title card", 0.0, None), ("The first home glows", T_HOME, None), ("Greeting", 26.2, None),
        ("The neighbour answers", T_ANSWER, None), ("Kind words travel", 34.0, None),
        ("The light spreads", T_CHORUS, None), ("Compliment, the bloom", T_CLIMAX, None),
        ("One place still dark", T_QUIET, None), ("Encouragement", E_IN, None), ("The dark place lights", T_REACHED, None),
        ("The wave of peace", T_BUILD, None), ("Theme words", T_THEME, None), ("Ending begins", T_FINAL, None),
        ("The Earth", T_WORLD, None), ("Emblem whole", T_LOGO[1], None), ("End card settled", T_ENDCARD[1], None),
        ("Music ends, calm hold", SONG_END, TOTAL)]

P3D = dict(
    camera=CAMERA,
    world=BK.world(dict(looks=LOOKS, look="night", arch=None, star_turn=lambda t: 0.2 * t,
                        react=dict(beat=0.12, level=0.12))),
    setup=_setup,
)
