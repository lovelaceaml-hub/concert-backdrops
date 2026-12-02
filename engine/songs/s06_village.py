"""Song 06, Heavenly Mother Tells Us to Be Grains: "Where a Mother's Love Reaches" (approved campaign design,
project-docs/concert-bible/songs/s06.md, 2026-12-02). The full song at 1080p60 for review; no 4K yet.

A hillside village wakes on a warm cream morning. A mother's love begins in one small home (a warm window, a carnation
on the sill). Like a grain that gives itself away, the carnation lets its seeds of light go; the morning air carries
them door to door, lane to lane, to the whole village, the valley and the world. Wherever they reach, windows warm,
carnations open and kind words pass between homes in speech bubbles in many languages. Three Words of Mother's Love
appear where the story calls for them, large and in their exact campaign colours:
  Concession     at the narrow bridge where two streams of morning light meet and one lets the other go first
  Consideration  at the old blossom tree, whose neighbouring branches lift the one bowed under its load
  Respect        in the orchard meadow, where the words from every lane stop talking over each other and listen
The ending is the shared one (concert_bookends): the valley's light rises into the Earth, which becomes the globe in
the emblem's heart, and the pastel end card. No people. The camera always moves. The music as a whole drives it: the
phrases carry the seeds, the bars open the next ring of homes, the swell warms the light, the two loudest bars wash
the valley in light.

Times are seconds of the recording (Drive "Heavenly Mother Tells us to be Grains.m4a", 134.85 s) from the cloud Music
sync (numbers only in engine/songs/s06_music.json); a 15 s calm hold follows. No lyric text is stored here.
"""
import numpy as np

import songs.s03_original as _base

SONG_LEN = 134.847
HOLD = 15.0
_base.TOTAL = round((SONG_LEN + HOLD) * 60.0) / 60.0
_base.NFRAMES = int(round(_base.TOTAL * _base.FPS))
_base.MUSIC_END = SONG_LEN - 0.3
_base.SONG_END = SONG_LEN
_base.FADE = _base.Track([(0.0, 0.0), (0.6, 1.0), (_base.TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (_base.TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.CREDIT["t_in"], _base.CREDIT["t_full"] = 1e9, 1e9 + 1.0
_base.WAVES = []
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import lin, show  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from p3d.words import COLORS, GLOWS  # noqa: E402
from songs.s06_react import Music  # noqa: E402

TOTAL, NFRAMES = _base.TOTAL, _base.NFRAMES
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.0
MEADOW, MEADOW2 = "#a9c98a", "#8cb874"
CORAL, ROSE, GOLD, LEAF, LAV, BLUSH = "#f2846e", "#ee7fa4", "#f6c75a", "#7fb069", "#a9b6e8", "#f7d6c8"
WALLS = ["#f7ecd9", "#f3e1cf", "#efe6da", "#f6e7d0"]
ROOFS = ["#d9826a", "#c97a6a", "#b98a7a", "#d79a7a"]
CJK = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"      # Korean and Japanese letters (fonts-wqy-zenhei)
HOME = np.array([0.0, 0.0, -6.0])                         # the first home


def _ss(a, b, x):
    u = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return u * u * (3 - 2 * u)


# -------------------------------------------------------------------------------------------- the music
SEC = dict(home=9.0, seeds=18.0, grain=21.46, words=26.68, lanes=35.86, bridge=44.7, r1=53.16, inter=69.3,
           tree=80.6, orchard=88.7, valley=97.72, scent=104.88, r2=115.32, peak=127.02, end=SONG_LEN)
SECTIONS = [(0.0, "title"), (SEC["home"], "the first home"), (SEC["seeds"], "the seeds"),
            (SEC["words"], "kind words"), (SEC["lanes"], "the lanes"), (SEC["bridge"], "concession"),
            (SEC["r1"], "refrain 1"), (SEC["inter"], "interlude"), (SEC["tree"], "consideration"),
            (SEC["orchard"], "respect"), (SEC["valley"], "the valley"), (SEC["scent"], "fragrance"),
            (SEC["r2"], "refrain 2"), (SEC["peak"], "ending"), (SEC["end"], "hold")]
M = Music(sections=SECTIONS)
LOUD1 = M.bar(64.0)
T_GRAIN = M.nearest("beat", SEC["grain"])
T_CON = M.bar(SEC["bridge"] + 1.0)
T_CNS = M.bar(SEC["tree"] + 1.0)
T_RES = M.nearest("beat", SEC["orchard"] + 2.4)     # after Consideration has fully gone


def _height(x, z):
    """The hillside: rising gently away from the camera."""
    return 0.04 * np.maximum(-z, 0) + 0.8 * np.sin(0.05 * x) * np.clip(-z / 30.0, 0, 1)


def _at(x, z, lift=0.0):
    return np.array([x, float(_height(np.array([x]), np.array([z]))[0]) + lift, z])


# How far the love has reached (metres from the first home): it steps outward on the bars from the seeds' release,
# slowly in the verse, a ring per bar in the refrains, and out to the whole valley in the second verse.
def _reach_keys():
    keys = [(T_GRAIN, 0.6)]
    r = 0.6
    for b in M.downbeats[M.downbeats > T_GRAIN]:
        if b < SEC["bridge"]:
            r += 1.2
        elif b < SEC["r1"]:
            r += 0.8
        elif b < SEC["inter"]:
            r += 6.0
        elif b < SEC["valley"]:
            r += 0.5
        elif b < SEC["peak"]:
            r += 40.0
        else:
            r += 60.0
        keys.append((b + 0.8, r))
    return np.array(keys)


REACH = _reach_keys()
M.use("love reaches the next ring of homes on each bar", M.downbeats[M.downbeats > T_GRAIN])


def reach(t):
    if t < T_GRAIN:
        return 0.6 if t > SEC["home"] else 0.0
    return float(np.interp(t, REACH[:, 0], REACH[:, 1]))


# ----------------------------------------------------------------------------------------------- the land
class Land:
    """The hillside meadow, painted in its true colour."""

    def __init__(self):
        xs, zs, ss = [], [], []
        z = 12.0
        while z > -1200.0:
            step = 0.25 + 0.035 * max(-z, 0.0)
            half = 34.0 + 1.6 * max(-z, 0.0)
            x = -half
            while x < half:
                xs.append(x + 0.4 * step * np.sin(13.0 * x + 7.0 * z))
                zs.append(z)
                ss.append(step * 2.4)
                x += step
            z -= step
        x, z = np.array(xs), np.array(zs)
        self.pos = np.stack([x, _height(x, z), z], 1)
        self.size = np.array(ss)
        r = np.random.default_rng(2).random(len(x))[:, None]
        self.col = show(MEADOW) * (1 - r * 0.5) + show(MEADOW2) * (r * 0.5)

    def sample(self, t):
        return dict(pos=self.pos, size=self.size, color=self.col, alpha=1.0, kind="disc", paint=1.0,
                    paint_light=0.0, reflect=False, dof=0)


def _house(c, w, d, h, seed, n=5000):
    rng = np.random.default_rng(seed)
    pts, kind = [], []
    u = rng.random((n, 2))
    face = rng.integers(0, 4, n)
    x = np.where(face < 2, (u[:, 0] - 0.5) * w, np.where(face == 2, -w / 2, w / 2))
    zz = np.where(face == 0, d / 2, np.where(face == 1, -d / 2, (u[:, 0] - 0.5) * d))
    pts.append(np.stack([x, u[:, 1] * h, zz], 1))
    kind.append(np.zeros(n))
    m = int(n * 0.8)
    u = rng.random((m, 2))
    side = np.where(rng.random(m) < 0.5, -1, 1)
    pts.append(np.stack([(u[:, 0] - 0.5) * (w + 0.3), h + (1 - u[:, 1]) * 0.55 * h, side * u[:, 1] * (d / 2 + 0.15)], 1))
    kind.append(np.ones(m))
    k = max(int(n * 0.12), 60)
    for wx in (-0.25 * w, 0.25 * w):
        u = rng.random((k, 2))
        pts.append(np.stack([wx + (u[:, 0] - 0.5) * 0.22 * w, 0.45 * h + u[:, 1] * 0.28 * h,
                             np.full(k, d / 2 + 0.01)], 1))
        kind.append(np.full(k, 2))
    return np.concatenate(pts) + np.asarray(c), np.concatenate(kind)


class Village:
    """Small cream houses with warm roofs: the first home, the village around it, and far villages across the valley.
    Each window warms when the love reaches it (a soft flare as it lights) and breathes gently with the beat."""

    def __init__(self):
        rng = np.random.default_rng(4)
        self.houses = []
        spots = [(0.0, -6.0, 1.15, 5000)]
        spots += [(rng.uniform(-24, 24), -rng.uniform(9, 75), 1.0, 4000) for _ in range(40)]
        for k in range(10):                     # far villages: small clusters across the valley
            cx, cz = rng.uniform(-260, 260), -rng.uniform(160, 600)
            for _ in range(6):
                spots.append((cx + rng.normal(0, 14), cz + rng.normal(0, 14), 2.2, 700))
        for i, (x, z, s, n) in enumerate(spots):
            P, K = _house(_at(x, z), 2.2 * s, 2.0 * s, 1.5 * s, 10 + i, n)
            d = float(np.hypot(x - HOME[0], z - HOME[2]))
            self.houses.append((P, K, WALLS[i % 4], ROOFS[i % 4], d, s))

    def sample(self, t):
        r = reach(t)
        beat = M.beat(t)
        out = []
        for P, K, wall, roof, d, s in self.houses:
            sz = 0.07 * s
            out.append(dict(pos=P[K == 0], size=sz, color=show(wall), alpha=1.0, kind="disc", paint=1.0,
                            paint_light=0.0, reflect=False, dof=0.4))
            out.append(dict(pos=P[K == 1], size=sz * 1.1, color=show(roof), alpha=1.0, kind="disc", paint=1.0,
                            paint_light=0.0, reflect=False, dof=0.4))
            win = P[K == 2]
            lit = float(_ss(d - 1.5, d, r))
            col = show("#8a8e9a") * (1 - lit) + show("#ffd89a") * lit
            out.append(dict(pos=win, size=sz * 0.9, color=col, alpha=1.0, kind="disc", paint=1.0,
                            paint_light=0.6 * lit, reflect=False, dof=0.4))
            if lit > 0.01:
                # the moment the love arrives: a soft flare, then a warm glow that breathes with the beat
                age = (r - d) / 6.0
                flare = 1.0 + 2.0 * float(np.exp(-max(age, 0) * 3.0))
                out.append(dict(pos=win[::max(len(win) // 3, 1)], size=0.7 * s, color=lin("#ffcf8a") * 0.7 * lit
                                * flare * (0.9 + 0.2 * beat), alpha=0.5, kind="soft", reflect=False))
        return out


# --------------------------------------------------------------------------------------------- carnations
def _carnation(center, r, seed, n=380):
    rng = np.random.default_rng(seed)
    a = rng.random(n) * 2 * np.pi
    rr = r * np.sqrt(rng.random(n))
    frill = 1.0 + 0.18 * np.sin(14 * a + 3 * rr / r)
    p = np.stack([rr * frill * np.cos(a), 0.35 * r * (1 - (rr / r) ** 2) + 0.08 * r * np.sin(9 * a),
                  rr * frill * np.sin(a)], 1)
    return center + p, rr / r


class Carnations:
    """The campaign's flower: one on the first home's sill; then at every door the love reaches, opening as it
    arrives, swaying gently with the music."""

    def __init__(self):
        rng = np.random.default_rng(6)
        self.f = []
        sill = HOME + [0.0, 1.15 * 0.45 + 0.05, 1.16]
        spots = [sill]
        for _ in range(900):
            x, z = rng.uniform(-28, 28), -rng.uniform(-3, 80)
            spots.append(_at(x, z, 0.35))
        cols = [CORAL, ROSE, BLUSH, GOLD]
        for i, c in enumerate(spots):
            r = 0.3 if i == 0 else 0.13 + 0.05 * rng.random()
            P, rr = _carnation(np.asarray(c, float), r, 30 + i)
            col = CORAL if i == 0 else cols[int(rng.integers(0, 4))]
            self.f.append((P, rr, col, float(np.hypot(c[0] - HOME[0], c[2] - HOME[2])) + rng.random() * 2.0,
                           rng.random() * 6.28))

    def sample(self, t):
        r = reach(t)
        sway = 0.04 * (0.5 + M.env("swell", t))
        out = []
        for i, (P, rr, col, d, ph) in enumerate(self.f):
            if i == 0:
                g = float(_ss(SEC["home"] - 1.0, SEC["home"] + 1.5, t))
            else:
                g = float(_ss(d, d + 2.5, r))
            if g <= 0.01:
                continue
            c0 = P.mean(0)
            Q = c0 + (P - c0) * g
            Q[:, 0] += sway * np.sin(1.2 * t + ph)
            c = show(col) * (0.8 + 0.35 * rr[:, None])
            out.append(dict(pos=Q, size=0.035, color=c, alpha=1.0, kind="disc", paint=1.0, paint_light=0.25,
                            reflect=False, dof=0.5))
            stem = np.linspace(c0 - [0, 0.4, 0], c0, 8)
            stem[:, 0] += np.linspace(0, 1, 8) * sway * np.sin(1.2 * t + ph)
            out.append(dict(pos=stem[:-1], pos2=stem[1:], size=0.02, color=show(LEAF), alpha=1.0, kind="line",
                            paint=1.0, paint_light=0.2, reflect=False))
        return out


class Seeds:
    """The carnation's seeds of light: released on the beats from the first sung line, drifting on the morning air
    from the first home toward the next doors; later from every lit home outward."""

    def __init__(self):
        beats = M.beats[(M.beats >= T_GRAIN) & (M.beats < SEC["end"] - 2.0)]
        self.t0 = beats
        rng = np.random.default_rng(14)
        self.ang = rng.uniform(-1.2, 1.2, len(beats)) - np.pi / 2
        self.dist = 4.0 + 6.0 * rng.random(len(beats))
        M.use("a seed of light leaves on each beat", beats)

    def sample(self, t):
        out = []
        life = 3.5
        live = (t >= self.t0) & (t < self.t0 + life)
        if not live.any():
            return None
        for k in np.nonzero(live)[0]:
            u = (t - self.t0[k]) / life
            src = HOME + [0.0, 1.0, 1.16] if self.t0[k] < SEC["r1"] else HOME + [0.0, 1.5, 0.0]
            start_r = 0.0 if self.t0[k] < SEC["r1"] else max(reach(self.t0[k]) - 4.0, 0.0)
            d = start_r + self.dist[k] * u
            p = HOME + [d * np.cos(self.ang[k]), 0.0, d * np.sin(self.ang[k])]
            p = _at(p[0], p[2], 1.2 + 1.4 * np.sin(np.pi * u))
            if start_r == 0.0:
                p = src * (1 - _ss(0, 0.15, u)) + p * _ss(0, 0.15, u)
            trail = np.array([p - [0.0, -0.02 * j, 0.04 * j] for j in range(12)])
            out.append(dict(pos=trail, size=0.06, color=lin(GOLD) * 2.4, alpha=np.linspace(1, 0, 12) * (1 - u),
                            kind="spark", emit=2.4, reflect=False))
        return out


class Petals:
    """Petals and leaves on the morning air: few at first, more as the love spreads and as the music swells, a
    gentle breeze in the interlude."""

    def __init__(self, n=1400):
        rng = np.random.default_rng(9)
        self.p0 = np.stack([rng.uniform(-18, 18, n), rng.uniform(0.5, 8, n), rng.uniform(-40, 4, n)], 1)
        self.c = np.array([show([CORAL, ROSE, BLUSH, LEAF, GOLD][i]) for i in rng.integers(0, 5, n)])
        self.rot = rng.random((n, 2)) * 6.28
        self.ph = rng.random(n) * 6.28
        self.th = rng.random(n)

    def sample(self, t):
        amt = 0.12 + 0.5 * _ss(SEC["seeds"], SEC["r1"], t) + 0.3 * M.env("swell", t)
        keep = self.th < min(amt, 1.0)
        if not keep.any():
            return None
        wind = 0.25 + 0.5 * _ss(SEC["inter"], SEC["inter"] + 3, t) * (1 - _ss(SEC["tree"] - 2, SEC["tree"], t))
        p = self.p0[keep].copy()
        ph = self.ph[keep]
        p[:, 0] = (p[:, 0] + wind * t + 0.4 * np.sin(0.7 * t + ph) + 18) % 36 - 18
        p[:, 1] = p[:, 1] + 0.3 * np.sin(0.5 * t + 2 * ph) - 0.05 * ((t * 0.3 + ph) % 6.28)
        rot = self.rot[keep] + np.stack([0.8 * t + ph, np.full(len(ph), 0.5 * t)], 1)
        return dict(pos=p, size=0.09, color=self.c[keep], alpha=1.0, kind="petal", rot=rot, paint=1.0,
                    paint_light=0.3, reflect=False)


# ---------------------------------------------------------------------------------- kind words in bubbles
class Bubble:
    """A cream speech bubble with a tail, flat to the picture, that pops in and out softly."""
    wants_camera = True

    def __init__(self, pos, w, h, t0, t1):
        self.pos, self.w, self.h, self.t0, self.t1 = np.asarray(pos, float), w, h, t0, t1
        rng = np.random.default_rng(int(abs(pos[0]) * 100 + abs(pos[2]) * 10 + t0))
        u = rng.random((2600, 2)) * 2 - 1
        k = (np.abs(u[:, 0]) ** 4 + np.abs(u[:, 1]) ** 4) < 1.0
        self.uv = u[k] * [w / 2, h / 2]
        tl = rng.random((200, 2))
        self.tail = np.stack([-0.15 * w + 0.12 * w * tl[:, 0] * (1 - tl[:, 1]), -h / 2 - 0.25 * h * tl[:, 1]], 1)

    def sample(self, t, cam):
        if t < self.t0 - 0.4 or t > self.t1 + 0.4:
            return None
        g = float(_ss(self.t0 - 0.4, self.t0, t) * (1 - _ss(self.t1, self.t1 + 0.4, t)))
        R, U, F = cam.basis()
        uv = np.concatenate([self.uv, self.tail]) * (0.6 + 0.4 * g)
        p = self.pos[None] + uv[:, :1] * R[None] + uv[:, 1:] * U[None] + F[None] * 0.5
        return dict(pos=p, size=0.06 * max(self.w, 1.0), color=show("#fffaf0"), alpha=0.92 * g, kind="disc",
                    paint=1.0, paint_light=0.0, reflect=False, dof=0)


def _cjk(txt):
    return CJK if any(ord(ch) > 0x2E80 for ch in txt) else None


# (text, where, bubble width, start, end): kind everyday words passing between homes, in many languages
KIND = [
    ("Good morning", _at(-1.4, -5.0, 3.3), 2.4, 11.5, 16.8),
    ("Thank you", _at(4.5, -12.0, 3.4), 2.0, 27.4, 31.8),
    ("고마워요", _at(-5.0, -15.0, 3.6), 2.0, 29.2, 33.6),
    ("Gracias", _at(6.0, -19.0, 3.8), 2.0, 31.0, 35.4),
    ("ありがとう", _at(-7.0, -22.0, 4.0), 2.4, 32.8, 37.0),
    ("Después de usted", _at(2.0, -10.0, 3.2), 4.2, 0.0, 0.0),        # timed at the bridge (below)
    ("먼저 가세요", _at(13.0, -16.0, 3.4), 2.6, 0.0, 0.0),
    ("Cheer up!", _at(-9.0, -30.0, 4.4), 2.2, 116.0, 121.0),
    ("Merci", _at(9.0, -34.0, 4.6), 2.0, 117.5, 122.5),
    ("Danke", _at(-3.0, -40.0, 5.0), 2.0, 119.0, 124.0),
    ("감사합니다", _at(14.0, -44.0, 5.0), 2.6, 120.5, 125.5),
    ("Obrigado", _at(-14.0, -48.0, 5.2), 2.4, 122.0, 126.6),
]
BRIDGE = _at(8.0, -12.0)                              # the narrow bridge in the lower lane
KIND[5] = (KIND[5][0], BRIDGE + [-4.0, 1.7, 1.0], 4.2, T_CON + 1.5, T_CON + 6.5)     # under the big words
KIND[6] = (KIND[6][0], BRIDGE + [4.0, 1.6, 0.5], 2.6, T_CON + 2.2, T_CON + 6.8)


# ------------------------------------------------------------------------------- Concession: the bridge
class Streams:
    """Two streams of morning light and petals reach the narrow bridge at once, coral from one side, blue from the
    other. The coral one slows and waits; the blue one passes first; then the coral one follows and both flow on."""

    def __init__(self, n=700):
        rng = np.random.default_rng(13)
        self.u0 = rng.random(n)
        self.j = rng.normal(0, 1, (n, 2))
        self.t_go = M.bar(T_CON + 3.0)
        M.use("Concession: the waiting stream follows on a bar", [T_CON, self.t_go])

    def _path(self, side, u):
        start = BRIDGE + np.array([side * 9.0, 0.0, 4.0])
        mid = BRIDGE + np.array([side * 3.0, 0.0, 1.0])
        p = (1 - u)[:, None] ** 2 * start + 2 * ((1 - u) * u)[:, None] * mid + (u ** 2)[:, None] * BRIDGE
        p[:, 1] = _height(p[:, 0], p[:, 2]) + 0.5
        return p

    def sample(self, t):
        t0, t1 = SEC["bridge"] - 1.0, SEC["r1"] + 2.0
        if t < t0 or t > t1:
            return None
        a = float(_ss(t0, t0 + 2.0, t) * (1 - _ss(t1 - 2.0, t1, t)))
        out = []
        for side, go, col in ((-1, T_CON - 1.0, lin(COLORS["Concession"])), (1, self.t_go, lin(CORAL))):
            u = (self.u0 + 0.22 * (t - t0)) % 1.5
            if side == 1:
                u = np.where(t < go, np.minimum(u, 0.86 - 0.25 * self.u0 * (u > 0.86)), u)
            vis = u < 1.0
            p = self._path(side, u[vis])
            p[:, 0] += 0.1 * self.j[vis, 0]
            p[:, 2] += 0.1 * self.j[vis, 1]
            out.append(dict(pos=p, size=0.08, color=col * 1.6, alpha=a, kind="spark", emit=1.6, reflect=False))
            on = (u >= 1.0) & ((side == -1) | (t >= go))
            if on.any():
                v = (u[on] - 1.0) / 0.5
                q = BRIDGE[None] + np.stack([0.2 * side + 0.4 * np.sin(4 * v), np.full(on.sum(), 0.5), -9.0 * v], 1)
                q[:, 1] += _height(q[:, 0], q[:, 2])
                out.append(dict(pos=q, size=0.08, color=col * 1.6, alpha=a * (1 - v), kind="spark", emit=1.6,
                                reflect=False))
        # the bridge itself: a small arched stone bridge
        s = np.linspace(-1.2, 1.2, 60)
        arch = BRIDGE[None] + np.stack([np.zeros(60), 0.35 + 0.25 * np.cos(s * 1.3), s], 1)
        for dx in (-0.35, 0.35):
            out.append(dict(pos=arch[:-1] + [dx, 0, 0], pos2=arch[1:] + [dx, 0, 0], size=0.12,
                            color=show("#cbbfae"), alpha=1.0, kind="line", paint=1.0, paint_light=0.0, reflect=False))
        return out


# ------------------------------------------------------------------- Consideration: the blossom tree
OLD_TREE = _at(-9.0, -24.0)


class BlossomTree:
    """The old blossom tree above the village. One branch is bowed low under its load of blossoms and dew; when
    Consideration is given, the branches beside it lean in and lift it; it rises and its blossoms open."""

    def __init__(self):
        rng = np.random.default_rng(21)
        self.branches = []
        for k in range(9):
            ang = -0.9 + 1.8 * k / 8 + rng.normal(0, 0.08)
            ln = 2.2 + 0.8 * rng.random()
            self.branches.append((ang, ln, rng.random(300)))
        self.bowed = 6
        self.blooms = [rng.normal(0, 1, (220, 3)) for _ in range(9)]
        self.cols = [np.array([show([ROSE, BLUSH, "#ffffff"][i]) for i in rng.integers(0, 3, 220)]) for _ in range(9)]

    def _branch(self, k, t):
        ang, ln, _ = self.branches[k]
        lift = float(_ss(T_CNS + 0.5, T_CNS + 3.5, t))
        lean = 0.0
        if k == self.bowed:
            ang = ang + (1.0 - lift) * 1.3                    # bowed low to the side
        elif abs(k - self.bowed) == 1:
            lean = float(_ss(T_CNS - 0.3, T_CNS + 1.0, t) * (1 - _ss(T_CNS + 4.0, T_CNS + 6.0, t))) * 0.25
            ang = ang + np.sign(self.bowed - k) * lean
        base = OLD_TREE + [0.0, 2.6, 0.0]
        s = np.linspace(0, 1, 30)
        d = np.array([np.sin(ang), np.cos(ang), 0.0])
        sway = 0.04 * np.sin(1.1 * t + k)
        pts = base[None] + (s * ln)[:, None] * d[None] + np.stack([sway * s, -0.25 * s * s, 0.2 * s * np.sin(k)], 1)
        return pts, lift

    def sample(self, t):
        if t < SEC["lanes"] or t > SEC["scent"] + 4.0:
            return None
        out = []
        trunk = OLD_TREE[None] + np.stack([0.05 * np.sin(np.linspace(0, 3, 20)), np.linspace(0, 2.6, 20), np.zeros(20)], 1)
        out.append(dict(pos=trunk[:-1], pos2=trunk[1:], size=0.28, color=show("#7a5a48"), alpha=1.0, kind="line",
                        paint=1.0, paint_light=0.0, reflect=False))
        for k in range(len(self.branches)):
            pts, lift = self._branch(k, t)
            out.append(dict(pos=pts[:-1], pos2=pts[1:], size=0.08, color=show("#7a5a48"), alpha=1.0, kind="line",
                            paint=1.0, paint_light=0.0, reflect=False))
            open_ = 1.0 if k != self.bowed else 0.45 + 0.55 * lift
            bl = pts[-1][None] + self.blooms[k] * [0.45, 0.32, 0.45] * open_
            out.append(dict(pos=bl, size=0.07, color=self.cols[k], alpha=1.0, kind="disc", paint=1.0,
                            paint_light=0.3, reflect=False, dof=0.4))
            if k == self.bowed and lift > 0:
                out.append(dict(pos=pts[-1][None], size=1.4, color=lin(COLORS["Consideration"]) * 0.9 * lift,
                                alpha=0.5 * (1 - _ss(T_CNS + 5.0, T_CNS + 8.0, t)), kind="soft", reflect=False))
        return out


# ------------------------------------------------------------------- Respect: the orchard meadow
class Orchard:
    """Kind-word bubbles drift up from every lane to the meadow under the tree, at first all flickering at once
    (talking over each other); when Respect is given they settle into a ring, and one at a time each glows while the
    others turn toward it, fine indigo arcs running from every listener to the one speaking."""

    def __init__(self, n=14):
        self.n = n
        rng = np.random.default_rng(23)
        self.start = np.stack([rng.uniform(-14, 6, n), rng.uniform(0.6, 2.0, n), rng.uniform(-10, -2, n)], 1)
        self.ph = rng.random(n) * 6.28
        self.col = np.array([lin([CORAL, ROSE, GOLD, LEAF, LAV][i]) for i in rng.integers(0, 5, n)])
        self.speak = [b for b in M.downbeats if T_RES + 1.0 <= b < SEC["valley"] + 4.0]
        M.use("Respect: a new voice is heard on each bar", self.speak)

    def sample(self, t):
        if t < SEC["orchard"] - 2.0 or t > SEC["scent"]:
            return None
        n = self.n
        ang = 2 * np.pi * np.arange(n) / n
        ring = OLD_TREE[None] + np.stack([5.0 * np.cos(ang), np.full(n, 1.2), 3.0 * np.sin(ang) + 4.0], 1)
        ring[:, 1] += _height(ring[:, 0], ring[:, 2]) - OLD_TREE[1]
        u = float(_ss(SEC["orchard"] - 2.0, T_RES + 2.0, t))
        p = (OLD_TREE[None] + self.start) * (1 - u) + ring * u
        settled = float(_ss(T_RES, T_RES + 2.0, t))
        chatter = (1 - settled) * (0.5 + 0.5 * np.sin(9.0 * t + self.ph * 3.0))
        k = int(np.searchsorted(self.speak, t)) - 1
        speaking = k % n if k >= 0 else -1
        glow = np.full(n, 0.5 + 0.8 * chatter.mean())
        glow = np.where(np.arange(n) == speaking, 2.6, 0.5 + chatter)
        a = float(_ss(SEC["orchard"] - 2.0, SEC["orchard"], t) * (1 - _ss(SEC["scent"] - 2.0, SEC["scent"], t)))
        out = [dict(pos=p, size=0.22, color=self.col * glow[:, None], alpha=a, kind="spark", emit=2.0, reflect=False),
               dict(pos=p, size=0.8, color=self.col * 0.5, alpha=0.4 * a, kind="soft", reflect=False)]
        if speaking >= 0 and settled > 0.5:
            c = p[speaking]
            s = np.linspace(0.15, 0.85, 10)
            arcs = (p[:, None, :] * (1 - s)[None, :, None] + c[None, None, :] * s[None, :, None])
            arcs[:, :, 1] += 0.4 * np.sin(np.pi * s)[None, :]
            out.append(dict(pos=arcs.reshape(-1, 3), size=0.06, color=lin(GLOWS["Respect"]) * 1.6,
                            alpha=a * settled * 0.7, kind="spark", emit=1.4, reflect=False))
        return out


# ---------------------------------------------------------------------------------- the rise to the Earth
class Rise:
    """Refrain 2 and the ending: light and petals rise from every home into a slow spiral toward the sky, where the
    shared ending gathers them into the Earth."""

    def __init__(self, n=2600):
        rng = np.random.default_rng(12)
        self.u = rng.random(n)
        self.a = rng.random(n) * 6.28
        self.c = np.array([lin([CORAL, ROSE, GOLD, LEAF, LAV][i]) for i in rng.integers(0, 5, n)])

    def sample(self, t):
        g = float(_ss(SEC["r2"], SEC["r2"] + 4.0, t) * (1 - _ss(SEC["peak"] + 2.5, SEC["end"] - 2.0, t)))
        if g <= 0.01:
            return None
        up = float(_ss(SEC["r2"], SEC["peak"], t))
        y = 1.0 + (6.0 + 18.0 * up) * self.u
        r = 14.0 * (1 - self.u) * (1 - 0.5 * up) + 0.8
        ang = self.a + 3.0 * self.u + 0.3 * t
        p = np.stack([r * np.cos(ang), y, -20.0 + r * np.sin(ang)], 1)
        k = 1.2 + 0.6 * M.env("swell", t) + 1.2 * M.hit("down", t, 0.8)
        return dict(pos=p, size=0.08, color=self.c * k, alpha=0.85 * g, kind="spark", emit=1.6, reflect=False)


# ---------------------------------------------------------------------------------------- the three words
def _word_colour(t):
    """The paint colour of the expression on screen at t (the three never overlap)."""
    if t < T_CON + 7.5:
        return COLORS["Concession"]
    if t < T_CNS + 7.5:
        return COLORS["Consideration"]
    return COLORS["Respect"]


def _words(scene, camera):
    from p3d.words import Word
    items = [("Concession", T_CON - 0.4, T_CON + 1.2, T_CON + 6.2, T_CON + 7.4),
             ("Consideration", T_CNS - 0.4, T_CNS + 1.2, T_CNS + 6.2, T_CNS + 7.4),
             ("Respect", T_RES - 0.4, T_RES + 1.2, T_RES + 6.6, SEC["valley"] - 0.2)]
    for name, a, b, c, d in items:
        # pinned 5 m ahead of the lens so no house or tree can pass in front of the words
        w = Word(expr=name, ride=(0.5, 0.75, 5.0), face="screen", camera=camera, width=3.5 if name != "Respect"
                 else 4.0, t_in=a, t_read0=b, t_read1=c, t_out=d, arrive="reveal", leave="rise", pill=True,
                 paint=COLORS[name])
        m = w.mask()
        m.slot = 0                       # the two paint layers: 0 for the three words, 1 for the bubbles' ink
        m.color = _word_colour           # one layer, so its colour follows whichever word is being said
        scene.add("word " + name, w, reflect=False, mask=m)
        scene.add("word light " + name, w.lights, reflect=False)
    for i, (txt, pos, wd, t0, t1) in enumerate(KIND):
        scene.add("bubble %d" % i, Bubble(pos, wd, 0.85 if wd < 3 else 0.95, t0, t1))
        ww = Word(label="", lines=[txt], pos=tuple(np.asarray(pos) + [0, 0.02, 0.05]), face="screen", camera=camera,
                  width=0.62 * wd, t_in=t0, t_read0=t0 + 0.3, t_read1=t1 - 0.3, t_out=t1, arrive="reveal",
                  leave="fade", paint="#5a4a6a", reflect=False, font=_cjk(txt))
        m = ww.mask()
        m.slot = 1
        scene.add("bubble word %d" % i, ww, reflect=False, mask=m)


# -------------------------------------------------------------------------------------------- the camera
def _cam_keys():
    b = M.bar
    return [
        # from the title card's sky down to the first home
        ((0.0, 7.0, 14.0), (3.6, 2.8, 4.5), 0.0, SEC["home"] + 3.0, (0.0, 5.0, -10.0), (0.0, 1.5, -6.0), 0.0),
        ((3.6, 2.8, 4.5), (2.6, 2.4, 2.4), SEC["home"] + 3.0, SEC["seeds"], (0.0, 1.5, -6.0), (0.0, 1.4, -6.0), 0.0),
        # follow the seeds out from the sill toward the neighbours
        ((2.6, 2.4, 2.4), (4.5, 4.2, 3.5), SEC["seeds"], SEC["words"], (0.0, 1.4, -6.0), (1.0, 2.0, -14.0), 0.0),
        # kind words between windows: a slow glide up over the roofs
        ((4.5, 4.2, 3.5), (-2.0, 6.0, 0.0), SEC["words"], SEC["lanes"], (1.0, 2.0, -14.0), (-1.0, 3.0, -22.0), 0.0),
        # down toward the lower lane and the bridge
        ((-2.0, 6.0, 0.0), (5.0, 3.4, 1.5), SEC["lanes"], SEC["bridge"], (-1.0, 3.0, -22.0), (8.0, 1.0, -12.0), 0.0),
        # Concession: a sideways drift at the bridge
        ((5.0, 3.4, 1.5), (11.0, 3.4, 1.5), SEC["bridge"], SEC["r1"], (8.0, 1.0, -12.0), (8.0, 1.2, -12.0), 0.0),
        # refrain 1: a wide rising arc over the village
        ((11.0, 3.4, 1.5), (-10.0, 10.0, 10.0), SEC["r1"], SEC["inter"], (8.0, 1.2, -12.0), (0.0, 2.0, -25.0), 0.0),
        # interlude: a slow drift with the breeze toward the tree
        ((-10.0, 10.0, 10.0), (-3.0, 6.5, -5.0), SEC["inter"], SEC["tree"], (0.0, 2.0, -25.0), (-9.0, 2.6, -24.0), 0.0),
        # Consideration: a slow push to the bowed branch (the crown low in the picture, under the words)
        ((-3.0, 6.5, -5.0), (-4.5, 6.2, -9.0), SEC["tree"], SEC["orchard"], (-9.0, 2.6, -24.0), (-8.5, 2.6, -24.0),
         0.0),
        # Respect: a slow orbit of the orchard meadow
        ((-4.5, 6.2, -9.0), (-15.0, 7.0, -7.0), SEC["orchard"], SEC["valley"], (-9.0, 1.5, -20.0),
         (-9.0, 1.5, -20.0), 0.0),
        # the love flows to the far villages: a long rise out over the valley
        ((-15.0, 7.0, -7.0), (0.0, 14.0, 6.0), SEC["valley"], SEC["r2"], (-9.0, 2.2, -20.0), (0.0, 2.0, -120.0), 0.0),
        # refrain 2: high and turning with the rising spiral
        ((0.0, 14.0, 6.0), (-6.0, 12.0, 14.0), SEC["r2"], SEC["peak"] - 1.0, (0.0, 2.0, -120.0), (0.0, 12.0, -40.0),
         0.0),
        # ending: slow and level while the Earth and the emblem form
        ((-6.0, 12.0, 14.0), (-3.0, 12.4, 12.5), SEC["peak"] - 1.0, SEC["end"], (0.0, 12.0, -40.0), (0.0, 12.5, -40.0),
         0.0),
        ((-3.0, 12.4, 12.5), (-2.4, 12.5, 12.0), SEC["end"], TOTAL, (0.0, 12.5, -40.0), (0.0, 12.6, -40.0), 0.0),
    ]


CAMERA = Rig([dolly(p0, p1, t0, t1, look=(l0, l1), fov=48.0, aperture=ap, blend=0.0 if i == 0 else 2.4)
              for i, (p0, p1, t0, t1, l0, l1, ap) in enumerate(_cam_keys())], blend=1.0, handheld=0.03)


# --------------------------------------------------------------------------------------------- the world
def _track(keys):
    ts = np.array([k[0] for k in keys])
    vs = np.array([k[1] for k in keys])
    return lambda t: float(np.interp(t, ts, vs))


_SUN = _track([(0, 0.45), (SEC["home"], 0.6), (SEC["r1"], 0.75), (LOUD1, 0.78), (LOUD1 + 1.0, 0.95),
               (SEC["valley"], 0.85), (TOTAL, 0.85)])
_EL = _track([(0, 8.0), (SEC["r1"], 12.0), (SEC["valley"], 16.0), (TOTAL, 20.0)])
_EXPO = _track([(0, 0.6), (SEC["home"], 0.64), (SEC["r1"], 0.67), (TOTAL, 0.68)])
_MIST = _track([(0, 0.45), (SEC["seeds"], 0.3), (SEC["lanes"], 0.38), (SEC["r1"], 0.15), (TOTAL, 0.1)])


def _bloom(t):
    v = 0.0
    for b, k, d in ((T_GRAIN, 0.06, 0.8), (LOUD1, 0.14, 1.4), (SEC["peak"], 0.18, 1.6)):
        if t >= b - 0.02:
            v = max(v, k * np.exp(-(t - b) / d))
    return v


M.use("big washes of light on the two loudest bars", [LOUD1, SEC["peak"]])


def sun_int(t):
    return _SUN(t) * (0.85 + 0.3 * M.env("swell", t)) + 1.2 * _bloom(t)


def sun_glow(t):
    return 0.5 + 0.2 * M.env("stem_vocals", t)


def exposure(t):
    return _EXPO(t) * (1.0 + 0.015 * M.beat(t) + _bloom(t))


def mist(t):
    return _MIST(t)


_CREAM = dict(base="cream", sky_top="#a9d2f0", sky_mid="#f3e6d4", sky_hor="#fbefe0", sun_color="#fff3dc",
              sun_az=160.0, stars=0.0, milky=0.0, clouds=0.25, haze=0.3, haze_color="#f3e8d8", mist_height=1.4,
              mist_color="#f6efe4", hill_color="#b9c7a8", rays=0.3, dust=0.35, dust_color="#fff8ec",
              dust_color2="#f6c75a")
_DAWN = dict(_CREAM, sky_top="#8fb6e2", sky_mid="#ecd8cc", sky_hor="#f8dcc4", hill_color="#a9b4b0")

# ------------------------------------------------------------------- the shared bookends (Song 1's module)
from concert_bookends import Bookends  # noqa: E402
from p3d.brand_world import PASTEL  # noqa: E402

T_WORLD = SEC["peak"] + 0.2
T_LOGO = (131.2, 133.0)
T_CARD = (133.0, 134.7)
BK = Bookends(CAMERA, title="Heavenly Mother Tells Us to Be Grains")
BK.title_card(t_in=0.8, t_read=3.0, t_leave=7.6, t_gone=9.2, beats=M.beats[M.beats < 9.2])
BK.corner(windows=[(17.0, 24.0), (70.0, 79.0)])
BK.ending(t_world=T_WORLD, t_burst=131.6, t_logo=T_LOGO, t_card=T_CARD, card="pastel", dist=60.0, height=0.66)
_TB = T_LOGO[1] + 0.3


def _to_pastel(name, f):
    def g(t):
        u = float(_ss(_TB, _TB + 1.5, t))
        v = f(t)
        return v if u <= 0 or name not in PASTEL else (1 - u) * v + u * float(PASTEL[name])
    return g


def _setup(scene):
    scene.add("land", Land(), reflect=False, depth_of_field=False)
    scene.add("village", Village())
    scene.add("carnations", Carnations())
    scene.add("seeds", Seeds())
    scene.add("petals", Petals())
    scene.add("streams", Streams())
    scene.add("tree", BlossomTree())
    scene.add("orchard", Orchard())
    scene.add("rise", Rise())
    _words(scene, CAMERA)
    BK.add_to(scene)
    for name, e in list(scene._entries.items()):     # no lake on the hillside: no mirror images of the bookends
        if name.startswith("bookend"):
            e.reflect = False


P3D = dict(
    camera=CAMERA,
    world=BK.world(dict(looks=dict(dawn=_DAWN, cream=_CREAM), arch=None, keep_hue=0.6, shore=1300.0,
                        sun_int=_to_pastel("sun_int", sun_int), sun_el=_to_pastel("sun_el", _EL),
                        sun_glow=_to_pastel("sun_glow", sun_glow), exposure=_to_pastel("exposure", exposure),
                        mist=_to_pastel("mist", mist),
                        look=[(0.0, "dawn"), (SEC["home"] - 1.0, "cream", 8.0)])),
    setup=_setup,
)
