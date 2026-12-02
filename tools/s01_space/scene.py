"""Song 1, All You Stars of Zion, in real 3D (Blender, Cycles): "The Carnation of Stars".

Deep space and a vast night sky: nebulae in the nine campaign colours drift far behind; free stars stream
together on the music into a great carnation constellation (the campaign's flower), and the kind words are
written in starlight: Greeting (the first stars to gather), Compliment (the climax, the carnation in full
bloom), Encouragement (the quiet violet passage). On the build every star in the sky pours into the flower; the
theme words are written beneath it; for the shared ending the carnation's stars gather into a globe of light,
the nine expression symbols circle it, it becomes the official emblem and the night end card settles.

Blender coordinates: Z up, metres. Everything that moves is computed here for each frame from the time t
(no keyframes), so any frame can be rendered alone, in any order, on any machine.

    blender -b --factory-startup --python tools/s01_space/scene.py -- --data work/s01_space \
        --stills 30,104,150 --out out/stills [--res 1080p] [--samples 24]
    blender -b --factory-startup --python tools/s01_space/scene.py -- --data work/s01_space \
        --range 0 600 --out out/frames            (frame numbers at 60 fps, end exclusive)
"""
import argparse
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from music_react_s01 import Music  # noqa: E402

FPS = 60
TOTAL = 203.0
SONG_END = 187.97
TAU = 2.0 * math.pi
M = Music(os.path.join(ROOT, "tools/full_s01/sync/react_s01"))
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
    return float(np.exp(-(t - t0) / decay)) if t >= t0 else 0.0


def lin(h):
    h = h.lstrip("#")
    c = np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# ---------------------------------------------------------------------------------------------- times
T_CARD = (0.8, 3.2, bar(13.5), bar(15.2))
T_FIRST = on_beat(16.2)              # the first star kindles
T_VERSE = sec(3)                     # 25.72
G_READ = (28.2, 33.8)                # Greeting (written from 0:24.9)
T_STEM = sec(3) + 8.0                # the stem and leaves gather through verse 1
T_CHORUS = sec(5)                    # 62.00 the flower head begins
T_CLIMAX = bar(101.9)                # 101.94 full bloom
C_READ = (T_CLIMAX + 1.4, 108.5)     # Compliment
T_QUIET = sec(8)                     # 113.12
E_IN = 120.58
E_READ = (E_IN + 1.4, 127.1)         # Encouragement
T_RISE = 126.64                      # the trumpet's entry
T_BUILD = sec(9)                     # 131.94 every star pours into the flower
T_THEME = sec(10)                    # 151.98
TH_READ = (T_THEME + 2.4, sec(11) - 2.2)
T_FINAL = sec(11)                    # 167.58 the stars gather into a globe
T_WORLD = bar(173.3)                 # the globe of light, the nine symbols circle it
T_BURST = bar(179.8)
T_LOGO = (179.43, 181.43)            # the emblem whole on the last swell's peak
T_ENDCARD = (181.43, bar(183.8))
CORNER = [(16.5, 24.5), (140.0, 150.0), (155.5, 165.5)]

# ---------------------------------------------------------------------------------------------- palette
NINE = {"Greeting": "#EA5A5E", "Gratitude": "#F2B25E", "Apology": "#F6CE46", "Inclusiveness": "#5ABA5A",
        "Concession": "#62B2FA", "Respect": "#667AF6", "Encouragement": "#9E6AF6", "Consideration": "#EE62A6",
        "Compliment": "#364E96"}
GLOW = dict(NINE, Respect="#97A5FA", Compliment="#8C9FEA")
CREAM, GOLD, CORAL, ROSE, LEAF, LAV = (lin(h) for h in ("#fff1d8", "#ffd27a", "#ff8a6a", "#f6a0c0", "#8fd49a",
                                                        "#b8c4ff"))
PETAL_COLS = [lin("#ff5f72"), lin("#f47fae"), lin("#ff8f7a"), lin("#ff6f8a"), lin("#ffb0c0")]

CENTER = np.array((0.0, 0.0, 6.0))   # the carnation's head
HEAD_Z = 8.0


# ---------------------------------------------------------------------------------------------- camera path
def sph(az, el, r, c=CENTER):
    a, e = math.radians(az), math.radians(el)
    return c + r * np.array((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))


# time, eye, target, lens (mm), focus distance (None: the target)
CAM = [
    (0.0, np.array((0.0, -150.0, 9.0)), np.array((0.0, -100.0, 12.0)), 40.0),
    (T_CARD[2], np.array((0.0, -132.0, 8.0)), np.array((0.0, -90.0, 11.0)), 40.0),
    (T_VERSE, sph(-8.0, 3.0, 96.0), CENTER + (0.0, 0.0, 4.0), 38.0),
    (G_READ[1], sph(-14.0, 4.0, 88.0), CENTER + (0.0, 0.0, 2.0), 38.0),
    (sec(4), sph(-28.0, 2.0, 78.0), CENTER + (0.0, 0.0, -4.0), 36.0),
    (T_CHORUS, sph(-40.0, 6.0, 74.0), CENTER, 36.0),
    (sec(6), sph(-62.0, 12.0, 66.0), CENTER + (0.0, 0.0, 2.0), 37.0),
    (sec(7), sph(-78.0, 8.0, 60.0), CENTER + (0.0, 0.0, 2.0), 38.0),
    (T_CLIMAX, sph(-88.0, 4.0, 54.0), CENTER + (0.0, 0.0, 11.0), 36.0),
    (bar(106.8), sph(-92.0, 6.0, 58.0), CENTER + (0.0, 0.0, 10.0), 37.0),
    (T_QUIET, sph(-112.0, 4.0, 62.0), CENTER + (-30.0, 30.0, 4.0), 40.0),
    (E_IN, sph(-128.0, 2.0, 70.0), CENTER + (-50.0, 40.0, 6.0), 42.0),
    (bar(127.1), sph(-136.0, 4.0, 66.0), CENTER + (-40.0, 30.0, 6.0), 42.0),
    (T_BUILD, sph(-150.0, 10.0, 92.0), CENTER, 34.0),
    (bar(146.4), sph(-170.0, 16.0, 118.0), CENTER, 34.0),
    (T_THEME, sph(-185.0, 10.0, 104.0), CENTER + (0.0, 0.0, -2.0), 36.0),
    (T_FINAL, sph(-200.0, 8.0, 92.0), CENTER, 37.0),
    (T_WORLD, sph(-210.0, 6.0, 74.0), CENTER - (0.0, 0.0, 4.4), 40.0),
    (TOTAL, sph(-216.0, 6.0, 66.0), CENTER - (0.0, 0.0, 3.9), 40.0),
]
_KT = np.array([k[0] for k in CAM])


def camera_at(t):
    """(eye, target, lens) at t: smooth between keys on bar lines (log distance for the long moves), with a
    slow wander so the camera is never still."""
    i = int(np.clip(np.searchsorted(_KT, t) - 1, 0, len(CAM) - 2))
    u = float(np.clip((t - _KT[i]) / (_KT[i + 1] - _KT[i]), 0.0, 1.0))
    u = u * u * (3.0 - 2.0 * u)
    (_, e0, l0, f0), (_, e1, l1, f1) = CAM[i], CAM[i + 1]
    tgt = l0 * (1 - u) + l1 * u
    a, b = e0 - CENTER, e1 - CENTER
    ra, rb = np.linalg.norm(a), np.linalg.norm(b)
    aa, ab = math.atan2(a[0], -a[1]), math.atan2(b[0], -b[1])
    if ab - aa > math.pi:
        ab -= TAU
    if aa - ab > math.pi:
        ab += TAU
    az = aa * (1 - u) + ab * u
    za, zb = a[2] / ra, b[2] / rb
    r = math.exp(math.log(ra) * (1 - u) + math.log(rb) * u)
    z = (za * (1 - u) + zb * u) * r
    h = math.sqrt(max(r * r - z * z, 1e-6))
    eye = CENTER + np.array((h * math.sin(az), -h * math.cos(az), z))
    k = 1.0 - 0.8 * float(ss(T_FINAL, T_WORLD, t))
    eye = eye + k * np.array((0.9 * math.sin(0.13 * t), 0.7 * math.sin(0.09 * t + 1.0), 0.5 * math.sin(0.07 * t + 2)))
    return eye, tgt, f0 * (1 - u) + f1 * u


def basis(eye, tgt):
    f = tgt - eye
    f = f / np.linalg.norm(f)
    r = np.cross(f, (0.0, 0.0, 1.0))
    r /= np.linalg.norm(r)
    up = np.cross(r, f)
    return r, up, f


def fov_h(lens):
    return 2.0 * math.atan(18.0 / lens)


# ---------------------------------------------------------------------------------------------- the carnation
def carnation(rng):
    """The carnation constellation: a frilled double flower head (many ruffled petals in cupped rings), a
    calyx, a gently curving stem and two long leaves. Returns (points, part, colour, size, order) where order
    is the share of the build (0 first) within its part."""
    pts, part, col, size, order = [], [], [], [], []
    # stem: a gentle S from the calyx down
    s = np.linspace(0.0, 1.0, 900)
    stem = np.stack([1.8 * np.sin(s * 2.4) - 0.6 * s, 0.8 * np.sin(s * 3.1), HEAD_Z - 4.0 - 30.0 * s], 1)
    for k in range(3):
        j = rng.normal(0.0, 0.18, stem.shape)
        pts.append(stem + j)
        part += [0] * len(stem)
        col += [lin("#9ad6a4") * (0.8 + 0.2 * k)] * len(stem)
        size += list(0.10 + 0.06 * rng.random(len(stem)))
        order += list(1.0 - s)                         # from the calyx down
    # leaves: two long narrow blades leaving the stem
    for side, z0, ang in ((1.0, -8.0, 0.5), (-1.0, -15.0, 2.4)):
        n = 1500
        u = rng.random(n)
        v = rng.uniform(-1.0, 1.0, n)
        L = 16.0
        w = 1.7 * np.sin(np.pi * u) * (1.0 - 0.3 * u)
        x = side * (u * L * 0.92)
        z = z0 + u * L * 0.42 - (u ** 2) * L * 0.35
        y = v * w
        ca, sa = math.cos(ang), math.sin(ang)
        p = np.stack([x * ca - y * sa * 0.3, x * sa * 0.3 + y * ca, z], 1)
        pts.append(p)
        part += [1] * n
        col += [lin("#8fd49a") * (0.7 + 0.3 * np.abs(v[i])) for i in range(n)]
        size += list(0.10 + 0.05 * rng.random(n))
        order += list(u)
    # calyx: a narrow cup under the head
    n = 1400
    a = rng.uniform(0.0, TAU, n)
    h = rng.random(n)
    rad = 1.0 + 2.6 * h ** 1.3
    p = np.stack([rad * np.cos(a), rad * np.sin(a), HEAD_Z - 5.0 + 4.2 * h], 1)
    pts.append(p)
    part += [2] * n
    col += [lin("#7cc48a")] * n
    size += list(0.11 + 0.05 * rng.random(n))
    order += list(h)
    # the head: rings of ruffled petals from the outside in; each petal a curved fan with a frilled edge
    rings = [(16, 9.5, 0.10, 0.0), (14, 8.2, 0.35, 0.3), (12, 6.8, 0.62, 0.15), (10, 5.2, 0.92, 0.5),
             (8, 3.6, 1.25, 0.2), (6, 2.0, 1.55, 0.7)]
    for ri, (npet, R, lift, ph) in enumerate(rings):
        for k in range(npet):
            m = 650 if ri < 3 else 450
            c = (k + ph + 0.2 * rng.random()) / npet * TAU
            u = rng.random(m) ** 0.7                       # out along the petal
            v = rng.uniform(-1.0, 1.0, m)                  # across it
            width = 0.55 * (TAU / npet) * (0.4 + 0.6 * u)
            ang = c + v * width
            frill = 0.55 * np.sin(v * 9.0 + k * 1.7) * u ** 2 + 0.35 * np.sin(v * 23.0 + k) * u ** 3
            r = R * u + frill * 0.6
            outer = 1.0 - ri / 5.0
            z = (HEAD_Z + 1.2 + (1.0 - outer) * 7.5 * u ** 0.9 + outer * (2.2 * u - 2.6 * u ** 2)
                 + frill * 0.9)
            p = np.stack([r * np.cos(ang), r * np.sin(ang), z], 1)
            pts.append(p)
            part += [3 + ri] * m
            pc = PETAL_COLS[(k + ri) % len(PETAL_COLS)]
            edge = np.clip(u ** 3, 0, 1)[:, None]
            cc = pc[None] * (1 - 0.5 * edge) + CREAM[None] * 0.5 * edge
            col += list(cc)
            size += list(0.09 + 0.06 * rng.random(m))
            order += list(np.clip(0.15 * (1.0 - u) + 0.85 * rng.random(m) * 0.2 + u * 0.65, 0, 1))
    return (np.concatenate(pts), np.array(part), np.array(col), np.array(size), np.array(order))


# ---------------------------------------------------------------------------------------------- data
class Data:
    def __init__(self, path):
        self.z = np.load(os.path.join(path, "data.npz"))
        self.meta = json.load(open(os.path.join(path, "meta.json")))
        self.emblem = os.path.join(path, "emblem.png")


# ---------------------------------------------------------------------------------------------- the sky
class Sky:
    """The far stars (still, twinkling) and the stars that stream into shapes."""

    def __init__(self, data):
        rng = np.random.default_rng(1)
        # far stars on a shell, denser along a band
        n = 26000
        d = rng.normal(size=(n, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        bn = np.array((0.4, 0.3, 0.86))
        bn /= np.linalg.norm(bn)
        nb = int(n * 0.45)
        e1 = np.cross(bn, (0.0, 0.0, 1.0))
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(bn, e1)
        a = rng.uniform(0.0, TAU, nb)
        b = np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2 + rng.normal(0, 0.09, nb)[:, None] * bn
        d[:nb] = b / np.linalg.norm(b, axis=1, keepdims=True)
        dist = rng.uniform(700.0, 1100.0, n)
        self.far = d * dist[:, None]
        mag = rng.random(n) ** 5
        self.far_size = dist * (0.0006 + 0.0022 * mag)
        tint = rng.random(n)
        self.far_col = np.where(tint[:, None] < 0.25, LAV[None], np.where(tint[:, None] > 0.85, GOLD[None],
                                                                          CREAM[None]))
        self.far_em = 0.5 + 3.5 * mag
        self.phase = rng.uniform(0, TAU, n)
        # near drifting stars round the scene (parallax as the camera moves)
        m = 2400
        self.near = rng.uniform(-160.0, 160.0, (m, 3)) * np.array((1.0, 1.0, 0.6))
        self.near_size = 0.03 + 0.07 * rng.random(m) ** 3
        # the carnation and the free stars that will make it
        P, part, col, size, order = carnation(rng)
        self.P, self.part, self.col, self.size = P, part, col, size
        N = len(P)
        # when each star of the flower arrives (on beats): stem and leaves through verse 1, calyx and outer
        # petals through the chorus, inner petals into the climax; a quiet share waits for the build
        t0 = np.empty(N)
        stem = part <= 1
        t0[stem] = T_STEM + order[stem] * (T_CHORUS - T_STEM - 2.0)
        cal = part == 2
        t0[cal] = T_CHORUS - 3.0 + order[cal] * 8.0
        head = part >= 3
        ring = part - 3
        t0[head] = T_CHORUS + 4.0 + (ring[head] / 6.0) * 26.0 + order[head] * (T_CLIMAX - T_CHORUS - 30.0)
        late = rng.random(N) < 0.30
        t0[late] = T_BUILD + 1.0 + rng.random(late.sum()) * 17.0
        self.arrive = BEATS[np.clip(np.searchsorted(BEATS, t0), 0, len(BEATS) - 1)]
        self.travel = 2.4 + 1.6 * rng.random(N)
        # where each star comes from: far out, from a side of the sky (in streams)
        src = rng.normal(size=(N, 3))
        src /= np.linalg.norm(src, axis=1, keepdims=True)
        stream = rng.integers(0, 7, N)
        dirs = rng.normal(size=(7, 3))
        dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        src = 0.35 * src + dirs[stream]
        src /= np.linalg.norm(src, axis=1, keepdims=True)
        # never past the lens: each star comes from behind and beside the flower as seen at its arrival
        eyes = np.array([camera_at(float(ta))[0] for ta in np.linspace(0.0, TOTAL, 204)])
        eye = eyes[np.clip(np.round(self.arrive * 204 / TOTAL).astype(int), 0, 203)]
        away = P - eye
        away /= np.linalg.norm(away, axis=1, keepdims=True)
        src = src - away * np.minimum(np.sum(src * away, 1), 0.0)[:, None] * 1.6 + 0.6 * away
        src /= np.linalg.norm(src, axis=1, keepdims=True)
        self.src = P + src * rng.uniform(60.0, 140.0, N)[:, None]
        self.swirl = rng.normal(size=(N, 3)) * 12.0
        self.seed = rng.random(N)
        self.bright = 0.35 + 1.3 * rng.random(N) ** 3          # a few bright stars among many faint ones
        self.size = self.size * (0.35 + 0.35 * self.bright)

    def flower(self, t):
        """The carnation's stars at t: positions, colours, sizes, emission (with short trails while flying)."""
        u = (t - (self.arrive - self.travel)) / self.travel
        out_p, out_c, out_s, out_e = [], [], [], []
        here = u >= 1.0
        fly = (u > 0.0) & ~here
        # the stars that have arrived: breathing with the music, blooming at the climax and the build
        bloom = 1.0 + 1.2 * after(t, T_CLIMAX, 4.0) + 0.5 * win(t, T_BUILD, T_FINAL, 4.0, 3.0)
        breath = 0.85 + 0.15 * M.swell(t) + 0.12 * M.downbeat(t)
        quiet = 1.0 - 0.45 * win(t, T_QUIET, T_BUILD - 2.0, 2.0, 3.0)
        flash = np.exp(-np.clip(t - self.arrive, 0.0, 50.0) / 0.5)
        p = self.P.copy()
        # the petals open a little at the climax and sway
        open_ = 1.0 + 0.06 * float(ss(T_CLIMAX - 1.0, T_CLIMAX + 2.0, t))
        hm = self.part >= 3
        p[hm, :2] *= open_
        p[:, 0] += 0.25 * np.sin(0.4 * t + p[:, 2] * 0.15)
        if np.any(here):
            out_p.append(p[here])
            out_c.append(self.col[here])
            out_s.append(self.size[here] * (1.0 + 0.8 * flash[here]))
            out_e.append((1.6 * breath * quiet * bloom * self.bright[here] + 6.0 * flash[here]))
        if np.any(fly):
            uu = u[fly]
            lead = self.seed[fly] < 0.25                      # a quarter of the flying stars draw a trail
            for lag, k in ((0.0, 1.0), (0.05, 0.6), (0.11, 0.35), (0.18, 0.18)):
                sel = np.ones(len(uu), bool) if lag == 0.0 else lead
                w = np.clip(uu[sel] - lag, 0.0, 1.0)
                e = w * w * (3 - 2 * w)
                bend = np.sin(np.pi * e)[:, None] * self.swirl[fly][sel]
                q = self.src[fly][sel] * (1 - e)[:, None] + p[fly][sel] * e[:, None] + bend
                out_p.append(q)
                out_c.append(self.col[fly][sel] * 0.6 + CREAM[None] * 0.4)
                out_s.append(self.size[fly][sel] * (0.9 * k + 0.15))
                out_e.append(2.6 * k * np.ones(sel.sum()))
        if not out_p:
            return None
        return (np.concatenate(out_p), np.concatenate(out_c), np.concatenate(out_s), np.concatenate(out_e))


# ---------------------------------------------------------------------------------------------- starlight words
class StarWord:
    """Words written in starlight: their stars stream in from the sky, hold readable, then leave as stars.
    The words stand in the scene, facing the camera's view at their reading time."""

    def __init__(self, data, key, t_in, t_read0, t_read1, t_out, at=(0.5, 0.77), dist=34.0, width=0.56,
                 color=None, label_color=None, seed=0, xy=None, cols=None, ride=False):
        if xy is None:
            z = data.z
            self.xy = z[key + "_xy"].astype(np.float64)
            self.lab = z[key + "_lab"]
            m = data.meta[key]
        else:
            self.xy = np.asarray(xy, np.float64)
            self.lab = np.zeros(len(self.xy), bool)
            m = dict(x0=float(self.xy[:, 0].min()), x1=float(self.xy[:, 0].max()), y0=float(self.xy[:, 1].min()),
                     y1=float(self.xy[:, 1].max()), color=color or "#FFF1D8")
        self.t_in, self.t0, self.t1, self.t_out = t_in, t_read0, t_read1, t_out
        tm = 0.5 * (t_read0 + t_read1)
        eye, tgt, lens = camera_at(tm)
        r, up, f = basis(eye, tgt)
        half_w = dist * math.tan(fov_h(lens) / 2.0)
        half_h = half_w * 9.0 / 16.0
        scale = width * 2.0 * half_w / max(m["x1"] - m["x0"], 1e-6)
        cx = (at[0] - 0.5) * 2.0 * half_w
        cy = (at[1] - 0.5) * 2.0 * half_h
        mid_y = 0.5 * (m["y0"] + m["y1"])
        X = (self.xy[:, 0] - 0.5 * (m["x0"] + m["x1"])) * scale + cx
        Y = (self.xy[:, 1] - mid_y) * scale + cy
        self.P = eye + f * dist + X[:, None] * r + Y[:, None] * up
        self.ride, self.XY, self.dist = ride, np.stack([X, Y], 1), dist
        self.cell = scale * 0.032
        c = lin(color or m["color"])
        lc = lin(label_color or color or m["color"])
        self.col = np.where(self.lab[:, None], lc[None], c[None] * 0.85 + CREAM[None] * 0.15)
        if cols is not None:
            self.col = np.asarray(cols, np.float64)
            self.cell = scale * 0.012
        rng = np.random.default_rng(100 + seed)
        n = len(self.P)
        # written like a pen: the stars stream in from a few far points of the sky in thin streams and land
        # from left to right, so the words write themselves in starlight
        self.fly = 1.4
        k = dist / 34.0
        heads = []
        for j in range(5):
            a = TAU * (j + 0.3 * rng.random()) / 5.0
            heads.append(np.cos(a) * r * 26.0 * k + np.sin(a) * up * 15.0 * k + f * rng.uniform(25.0, 45.0) * k)
        which = rng.integers(0, 5, n)
        hv = np.array(heads)[which]
        # a long thin stream from each far point (not a clump); only a quarter of the stars fly in, the rest
        # light up in place as the pen passes
        self.start = (self.P.mean(0) + hv * rng.uniform(0.35, 1.0, n)[:, None] + rng.normal(size=(n, 3)) * 0.6 * k)
        self.flyer = rng.random(n) < 0.25
        self.start[~self.flyer] = self.P[~self.flyer]
        self.bend = (rng.normal(size=(n, 3)) * 2.0 + up * 1.5) * k * self.flyer[:, None]
        self.leave = self.P + (rng.normal(size=(n, 3)) * 6.0 + up * 5.0 + f * 12.0) * k
        xs = (X - X.min()) / max(X.max() - X.min(), 1e-6)
        spread = max(t_read0 - t_in - self.fly, 0.3)
        self.d_in = (0.78 * xs + 0.22 * rng.random(n)) * spread
        self.d_out = rng.random(n) * 0.9

    def sample(self, t):
        if t < self.t_in or t > self.t_out + 1.0:
            return None
        if self.ride:          # pinned to the picture (the corner signature): it travels with the camera
            eye, tgt, lens = camera_at(t)
            r, up, f = basis(eye, tgt)
            k = getattr(self, "ride_dist", self.dist) / self.dist      # at the focus distance: always sharp
            P = eye + f * self.dist * k + self.XY[:, :1] * k * r + self.XY[:, 1:] * k * up
            shift = P - self.P
            self.P, self.start, self.leave = P, self.start + shift, self.leave + shift
            self.size_k = k
        n = len(self.P)
        a = np.clip((t - self.t_in - self.d_in) / self.fly, 0.0, 1.0)
        a = 1.0 - (1.0 - a) ** 3              # fast away, gentle landing
        b = np.clip((t - self.t1 - self.d_out) / (self.t_out - self.t1), 0.0, 1.0)
        b = b * b * (3 - 2 * b)
        p = self.start * (1 - a)[:, None] + self.P * a[:, None] + np.sin(np.pi * a)[:, None] * self.bend
        p = p * (1 - b)[:, None] + self.leave * b[:, None]
        on = (a > 0.0) & (b < 1.0)
        tw = 0.85 + 0.15 * np.sin(t * 3.0 + np.arange(n) * 0.37)
        em = (3.2 * tw * (0.15 + 0.85 * a) * (1.0 - b))[on]
        size = (self.cell * getattr(self, "size_k", 1.0) * (0.9 + 0.35 * (1 - a)) * (1 - 0.6 * b))[on]
        return p[on], self.col[on], size, em


def card_hearts(n=2600, seed=4):
    """The title card's two overlapping hearts (gold and pink, as in the emblem) as filled star points."""
    rng = np.random.default_rng(seed)
    a = np.linspace(0.0, TAU, 400)
    hx = 16 * np.sin(a) ** 3
    hy = 13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)
    poly = np.stack([hx, hy], 1) / 34.0
    pts, cols = [], []
    for dx, cs in ((-0.36, ("#F2B25E", "#ffd98a", "#ffe9c4")), (0.36, ("#EE62A6", "#f6a0c8", "#EA5A5E"))):
        q = rng.uniform(-0.55, 0.55, (n * 3, 2))
        x, y = q[:, 0], q[:, 1]
        inside = np.zeros(len(q), bool)
        j = len(poly) - 1
        for i in range(len(poly)):
            xi, yi = poly[i]
            xj, yj = poly[j]
            cross = ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi)
            inside ^= cross
            j = i
        q = q[inside][:n]
        pts.append(q + (dx, 0.0))
        k = rng.integers(0, 3, len(q))
        cols.append(np.array([lin(cs[i]) for i in k]))
    # the thin gold rule under the subtitle (drawn far below the hearts, in the same frame of points)
    rx = np.linspace(-0.55, 0.55, 260)
    rule = np.stack([rx, np.full_like(rx, -2.96)], 1)
    return np.concatenate(pts + [rule]), np.concatenate(cols + [np.repeat(lin("#e8c070")[None], len(rule), 0)])


# ---------------------------------------------------------------------------------------------- the ending
class Ending:
    """The shared ending in 3D: the flower's light gathers into a globe; the globe carries the land as warm
    light over a blue sea, the nine symbols circle it in their colours; then it becomes the emblem (an image
    plane in the scene with the exact artwork) and the end card's words are written in starlight beneath."""

    def __init__(self, data):
        self.data = data
        rng = np.random.default_rng(5)
        n = 16000
        d = rng.normal(size=(n, 3))
        self.dirs = d / np.linalg.norm(d, axis=1, keepdims=True)
        f = np.zeros(n)
        for k in range(8):
            d = rng.normal(size=3)
            d /= np.linalg.norm(d)
            f += np.sin(self.dirs @ d * (2.0 + 1.2 * k) + rng.uniform(0, TAU)) / (1 + 0.4 * k)
        self.land = f > 0.25
        self.R = 5.0
        self.C = CENTER.copy()
        self.syms = []
        for k, name in enumerate(data.meta["symbols"]):
            s = data.z["sym_" + name]
            self.syms.append((s[:, :2], lin(data.meta["symbol_colors"][k])))

    def sample(self, t):
        if t < T_FINAL:
            return None
        g = float(ss(T_FINAL + 1.0, T_WORLD, t)) * (1.0 - float(ss(T_LOGO[0] + 0.6, T_LOGO[1] - 0.1, t)))
        out = []
        if g > 0:
            spin = 0.25 * (t - T_FINAL)
            c, s = math.cos(spin), math.sin(spin)
            d = self.dirs @ np.array(((c, -s, 0), (s, c, 0), (0, 0, 1))).T
            scale = 1.0 - 0.22 * float(ss(T_LOGO[0] - 0.9, T_BURST, t))
            p = self.C + d * self.R * scale
            col = np.where(self.land[:, None], CREAM[None] * 0.85 + GOLD[None] * 0.15, lin("#7f9cff")[None])
            em = np.where(self.land, 3.2, 0.9) * g * (0.8 + 0.2 * np.sin(7.0 * t + np.arange(len(p))))
            sz = np.where(self.land, 0.055, 0.035)
            out.append((p, col, sz, em))
        # the nine symbols circling the globe
        sw = win(t, T_WORLD + 0.2, T_BURST + 1.0, 1.2, 1.0)
        if sw > 0:
            eye, tgt, lens = camera_at(t)
            r, up, f = basis(eye, tgt)
            for k, (st, col) in enumerate(self.syms):
                a = TAU * k / 9 + 0.55 * (t - T_WORLD) + 1.2 * float(ss(T_BURST - 0.4, T_BURST + 1.0, t))
                rad = self.R * (1.75 + 0.6 * float(ss(T_BURST - 0.3, T_BURST + 1.0, t)))
                cpos = self.C + rad * (math.cos(a) * r + 0.62 * math.sin(a) * up) - f * 2.0 * math.sin(a)
                q = cpos + st[:, :1] * 2.0 * r + st[:, 1:] * 2.0 * up
                out.append((q, np.repeat(col[None], len(q), 0), np.full(len(q), 0.07), np.full(len(q), 7.0 * sw)))
        if not out:
            return None
        return tuple(np.concatenate([o[i] for o in out]) for i in range(4))


# ---------------------------------------------------------------------------------------------- Blender
def new_points_object(name, material):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    ng = bpy.data.node_groups.new(name + " points", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nd = ng.nodes
    gi, go = nd.new("NodeGroupInput"), nd.new("NodeGroupOutput")
    m2p = nd.new("GeometryNodeMeshToPoints")
    rad = nd.new("GeometryNodeInputNamedAttribute")
    rad.data_type = "FLOAT"
    rad.inputs["Name"].default_value = "rad"
    sm = nd.new("GeometryNodeSetMaterial")
    sm.inputs["Material"].default_value = material
    ng.links.new(gi.outputs[0], m2p.inputs["Mesh"])
    ng.links.new(rad.outputs["Attribute"], m2p.inputs["Radius"])
    ng.links.new(m2p.outputs[0], sm.inputs["Geometry"])
    ng.links.new(sm.outputs[0], go.inputs[0])
    mod = obj.modifiers.new("points", "NODES")
    mod.node_group = ng
    return obj


def star_material(name="star"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    ac = nt.nodes.new("ShaderNodeAttribute")
    ac.attribute_name = "col"
    ae = nt.nodes.new("ShaderNodeAttribute")
    ae.attribute_name = "em"
    nt.links.new(ac.outputs["Color"], em.inputs["Color"])
    nt.links.new(ae.outputs["Fac"], em.inputs["Strength"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    try:
        mat.cycles.emission_sampling = "NONE"     # nothing is lit by the stars: no light tree to build
    except Exception:
        pass
    return mat


def set_points(obj, p, col, rad, em):
    mesh = obj.data
    mesh.clear_geometry()
    n = len(p)
    if n == 0:
        return
    mesh.vertices.add(n)
    mesh.vertices.foreach_set("co", np.asarray(p, np.float32).ravel())
    for nm in ("col", "em", "rad"):
        if nm in mesh.attributes:
            mesh.attributes.remove(mesh.attributes[nm])
    a = mesh.attributes.new("col", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", np.asarray(col, np.float32).ravel())
    a = mesh.attributes.new("em", "FLOAT", "POINT")
    a.data.foreach_set("value", np.asarray(em, np.float32).ravel())
    a = mesh.attributes.new("rad", "FLOAT", "POINT")
    a.data.foreach_set("value", np.asarray(rad, np.float32).ravel())
    mesh.update()


def nebula(name, loc, size, colors, density, seed):
    """A nebula: a box of emitting gas, its glow shaped by layered noise (no scattering: cheap and soft)."""
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value = 1.4
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    noise.inputs["W"].default_value = seed
    noise2 = nt.nodes.new("ShaderNodeTexNoise")
    noise2.inputs["Scale"].default_value = 0.6
    noise2.inputs["Detail"].default_value = 2.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0, 0, 0, 1)
    cr.elements[1].position = 1.0
    cr.elements[1].color = tuple(colors[-1]) + (1,)
    for i, c in enumerate(colors[:-1]):
        e = cr.elements.new(0.45 + 0.4 * i / max(len(colors) - 1, 1))
        e.color = tuple(c) + (1,)
    # fall off toward the box's edges (a soft cloud, never a box)
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "SPHERICAL"
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.6
    mix = nt.nodes.new("ShaderNodeMath")
    mix.operation = "MULTIPLY"
    mix.inputs[1].default_value = 1.15
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise2.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], grad.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], mix.inputs[0])
    nt.links.new(mix.outputs[0], mul.inputs[0])
    nt.links.new(grad.outputs["Fac"], pw.inputs[0])
    nt.links.new(pw.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], vol.inputs["Color"])
    st = nt.nodes.new("ShaderNodeMath")
    st.operation = "MULTIPLY"
    st.inputs[1].default_value = density
    nt.links.new(mul.outputs[0], st.inputs[0])
    nt.links.new(st.outputs[0], vol.inputs["Strength"])
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    obj.data.materials.append(mat)
    obj["noise"] = noise.name
    obj["strength"] = st.name
    obj["base"] = density
    return obj


def sky_nebulae(world, specs):
    """Nebulae painted into the sky itself (the world shader): soft clouds of glowing gas in given directions,
    shaped by layered noise that slowly drifts. Far away, so cheap and without parallax, as real nebulae."""
    nt = world.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    base = nt.nodes.new("ShaderNodeRGB")
    base.outputs[0].default_value = tuple(lin("#03040e")) + (1,)
    acc = base.outputs[0]
    out = []
    for name, d, size, cols, strength in specs:
        d = np.asarray(d, np.float64)
        d /= np.linalg.norm(d)
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = tuple(d)
        nt.links.new(tc.outputs["Generated"], dot.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = math.cos(math.radians(size * 1.6))
        mr.inputs["From Max"].default_value = 1.0
        mr.interpolation_type = "SMOOTHSTEP"
        nt.links.new(dot.outputs["Value"], mr.inputs["Value"])
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.noise_dimensions = "4D"
        noise.inputs["Scale"].default_value = 2.6
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.6
        nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(noise.outputs["Fac"], mul.inputs[0])
        nt.links.new(mr.outputs["Result"], mul.inputs[1])
        pw = nt.nodes.new("ShaderNodeMath")
        pw.operation = "POWER"
        pw.inputs[1].default_value = 2.6
        nt.links.new(mul.outputs[0], pw.inputs[0])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.elements[0].position, cr.elements[0].color = 0.0, (0, 0, 0, 1)
        cr.elements[1].position, cr.elements[1].color = 0.75, tuple(cols[-1]) + (1,)
        for i, c in enumerate(cols[:-1]):
            e = cr.elements.new(0.18 + 0.3 * i / max(len(cols) - 1, 1))
            e.color = tuple(c) + (1,)
        sc_ = nt.nodes.new("ShaderNodeMath")
        sc_.operation = "MULTIPLY"
        sc_.inputs[1].default_value = 1.6
        nt.links.new(pw.outputs[0], sc_.inputs[0])
        nt.links.new(sc_.outputs[0], ramp.inputs["Fac"])
        gain = nt.nodes.new("ShaderNodeVectorMath")
        gain.operation = "SCALE"
        gain.inputs[3].default_value = strength * 0.3
        nt.links.new(ramp.outputs["Color"], gain.inputs[0])
        gnode = nt.nodes.new("ShaderNodeMath")       # strength holder (the scale input is set per frame)
        add = nt.nodes.new("ShaderNodeVectorMath")
        add.operation = "ADD"
        nt.links.new(acc, add.inputs[0])
        nt.links.new(gain.outputs["Vector"], add.inputs[1])
        acc = add.outputs["Vector"]
        out.append((name, noise, _ScaleHolder(gain), strength * 0.3))
    nt.links.new(acc, bg.inputs["Color"])
    return out


class _ScaleHolder:
    """Lets the per-frame code set a vector-scale node's factor as inputs[1].default_value."""

    def __init__(self, node):
        self.node = node

    @property
    def inputs(self):
        node = self.node

        class _I:
            def __getitem__(self, k):
                return node.inputs[3]
        return _I()


def emblem_plane(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    obj = bpy.context.active_object
    obj.name = "emblem"
    obj.scale = (w / h, 1.0, 1.0)
    mat = bpy.data.materials.new("emblem")
    mat.use_nodes = True
    mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else None
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    em = nt.nodes.new("ShaderNodeEmission")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    fac.inputs[1].default_value = 0.0
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.4
    nt.links.new(tex.outputs["Alpha"], fac.inputs[0])
    nt.links.new(fac.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    obj.data.materials.append(mat)
    obj["fade"] = fac.name
    obj.visible_shadow = False
    return obj


def place_facing(obj, pos, r, up, f, height):
    m = Matrix(((r[0], up[0], -f[0]), (r[1], up[1], -f[1]), (r[2], up[2], -f[2])))
    obj.matrix_world = Matrix.Translation(Vector(pos)) @ m.to_4x4() @ Matrix.Diagonal(
        (obj.scale[0] * height / max(obj.scale[1], 1e-9) if False else height * obj["aspect"], height, 1.0, 1.0))


class Film:
    def __init__(self, data_dir, res="1080p", samples=24):
        self.data = Data(data_dir)
        sc = bpy.context.scene
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 1
        sc.cycles.volume_step_rate = 6.0
        sc.cycles.volume_max_steps = 96
        sc.render.use_persistent_data = True
        w, h = {"1080p": (1920, 1080), "720p": (1280, 720), "540p": (960, 540), "4k": (3840, 2160)}[res]
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.resolution_percentage = 100
        sc.render.fps = FPS
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast" if "AgX - Medium High Contrast" in [
            i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items] else "None"
        sc.view_settings.exposure = -0.4
        world = bpy.data.worlds.new("space")
        sc.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = tuple(lin("#03040e")) + (1,)
        bg.inputs["Strength"].default_value = 1.0
        try:
            world.cycles.sampling_method = "NONE"     # the sky lights nothing: no importance map each frame
        except Exception:
            pass
        cam = bpy.data.cameras.new("cam")
        cam.sensor_width = 36.0
        cam.dof.use_dof = True
        cam.dof.aperture_fstop = 2.2
        cam.clip_end = 5000.0
        self.cam = bpy.data.objects.new("cam", cam)
        sc.collection.objects.link(self.cam)
        sc.camera = self.cam
        mat = star_material()
        self.o_far = new_points_object("far stars", mat)
        self.o_sky = new_points_object("sky", mat)
        self.sky = Sky(self.data)
        self.words = [
            StarWord(self.data, "Greeting", 24.9, G_READ[0], G_READ[1], G_READ[1] + 1.6, seed=1),
            StarWord(self.data, "Compliment", T_CLIMAX - 1.6, C_READ[0], C_READ[1], C_READ[1] + 1.6, at=(0.5, 0.73),
                     width=0.52, color=GLOW["Compliment"], label_color=GLOW["Compliment"], seed=2),
            StarWord(self.data, "Encouragement", E_IN - 1.0, E_READ[0], E_READ[1], E_READ[1] + 1.6, seed=3),
            StarWord(self.data, "Theme", T_THEME, TH_READ[0], TH_READ[1], T_FINAL - 0.6, at=(0.5, 0.20),
                     width=0.58, seed=4),
            StarWord(self.data, "Title", T_CARD[0], T_CARD[1], T_CARD[2], T_CARD[3], at=(0.5, 0.56), width=0.56,
                     seed=5),
            StarWord(self.data, "Subtitle", T_CARD[0] + 0.5, T_CARD[1] + 0.4, T_CARD[2] - 0.2, T_CARD[3] - 0.2,
                     at=(0.5, 0.44), width=0.44, seed=6),
            StarWord(self.data, "Hearts", T_CARD[0] + 0.3, T_CARD[1], T_CARD[2] + 0.2, T_CARD[3], at=(0.5, 0.60),
                     width=0.115, seed=9, xy=card_hearts()[0], cols=card_hearts()[1]),
            StarWord(self.data, "Title", T_ENDCARD[0], T_ENDCARD[1], TOTAL + 5, TOTAL + 8, at=(0.5, 0.25),
                     width=0.40, seed=7),
            StarWord(self.data, "Tagline", T_ENDCARD[0] + 0.5, T_ENDCARD[1] + 0.3, TOTAL + 5, TOTAL + 8,
                     at=(0.5, 0.16), width=0.46, seed=8),
        ]
        for k, (w0, w1) in enumerate(CORNER):
            self.words.append(StarWord(self.data, "Title", w0 + 0.3, w0 + 1.4, w1 - 1.0, w1, at=(0.155, 0.10),
                                       dist=6.0, width=0.12, seed=20 + k, ride=True))
            self.words.append(StarWord(self.data, "Tagline", w0 + 0.5, w0 + 1.6, w1 - 1.0, w1, at=(0.17, 0.068),
                                       dist=6.0, width=0.15, seed=30 + k, ride=True))
        self.ending = Ending(self.data)
        # nebulae in the nine colours, far behind the flower in every direction the camera looks
        P = [lin(h) for h in NINE.values()]
        # direction (from the flower), angular size (deg), colours (dim to bright), strength
        self.nebulae = sky_nebulae(sc.world, [
            ("rose", (0.25, 1.0, 0.18), 34.0, [P[7] * 0.5, P[0], CREAM * 0.8], 0.55),
            ("violet", (-1.0, 0.45, 0.05), 32.0, [P[5] * 0.45, P[6], LAV], 0.55),
            ("gold", (-0.8, -0.75, 0.3), 30.0, [P[1] * 0.45, P[2], CREAM], 0.45),
            ("blue", (0.9, -0.5, -0.12), 34.0, [P[8], P[4], LAV], 0.55),
            ("green", (0.85, 0.5, 0.4), 24.0, [P[3] * 0.45, P[4] * 0.6, CREAM * 0.7], 0.3),
            ("coral", (-0.2, -0.3, -0.9), 30.0, [P[0] * 0.4, lin("#ff8a6a"), GOLD], 0.35),
        ])
        self.emblem = emblem_plane(self.data.emblem)
        self.emblem["aspect"] = self.emblem.scale[0]
        self.corner = emblem_plane(self.data.emblem)
        self.corner.name = "corner"
        self.corner["aspect"] = self.corner.scale[0]
        self.o_far_static = False
        # compositing: a soft glow round the lights
        sc.use_nodes = True if hasattr(sc, "use_nodes") else None
        self._compositor(sc)

    def _compositor(self, sc):
        try:
            tree = sc.compositing_node_group if hasattr(sc, "compositing_node_group") else None
            if tree is None and hasattr(bpy.data, "node_groups") and hasattr(sc, "compositing_node_group"):
                tree = bpy.data.node_groups.new("comp", "CompositorNodeTree")
                sc.compositing_node_group = tree
            if tree is None:
                sc.use_nodes = True
                tree = sc.node_tree
            nd = tree.nodes
            rl = nd.new("CompositorNodeRLayers")
            gl = nd.new("CompositorNodeGlare")
            for nm, v in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", 0.7), ("Smoothness", 0.4),
                          ("Size", 0.85), ("Strength", 0.55), ("Saturation", 1.0)):
                if nm in gl.inputs:
                    try:
                        gl.inputs[nm].default_value = v
                    except Exception as e:
                        print("glare", nm, e, flush=True)
            if hasattr(gl, "threshold"):
                gl.threshold, gl.size, gl.mix = 0.6, 8, 0.0
            if hasattr(sc, "compositing_node_group") and sc.compositing_node_group is tree:
                out = nd.new("NodeGroupOutput")
                tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
                tree.links.new(rl.outputs["Image"], gl.inputs["Image"])
                tree.links.new(gl.outputs["Image"], out.inputs[0])
            else:
                comp = nd.new("CompositorNodeComposite")
                tree.links.new(rl.outputs["Image"], gl.inputs["Image"])
                tree.links.new(gl.outputs["Image"], comp.inputs["Image"])
        except Exception as e:  # a missing glow must never stop a render
            print("compositor glow not set:", e, flush=True)

    def set_time(self, t):
        sc = bpy.context.scene
        eye, tgt, lens = camera_at(t)
        r, up, f = basis(eye, tgt)
        m = Matrix(((r[0], up[0], -f[0], eye[0]), (r[1], up[1], -f[1], eye[1]), (r[2], up[2], -f[2], eye[2]),
                    (0, 0, 0, 1)))
        self.cam.matrix_world = m
        self.cam.data.lens = lens
        focus = float(np.linalg.norm(tgt - eye))
        for w in self.words:
            if w.t_in <= t <= w.t_out and not w.ride:
                focus = float(np.dot(w.P.mean(0) - eye, f))
                break
        self.cam.data.dof.focus_distance = focus
        for w in self.words:
            if w.ride:
                w.ride_dist = min(max(focus, 20.0), 120.0)
        # far stars (twinkle)
        S = self.sky
        tw = 0.75 + 0.25 * np.sin(t * 1.7 + S.phase)
        sky_dim = 1.0 - 0.35 * float(ss(T_FINAL, T_WORLD, t))
        P, Cc, Ss, E = [S.far], [S.far_col], [S.far_size], [S.far_em * tw * sky_dim]
        P.append(S.near + np.array((0.0, 0.0, 0.0)))
        Cc.append(np.repeat(CREAM[None], len(S.near), 0))
        Ss.append(S.near_size)
        E.append(np.full(len(S.near), 1.2 * sky_dim))
        # the first star (the morning star): the flower's heart, from the first brass to the head forming
        g = float(ss(T_FIRST, T_FIRST + 1.5, t)) * (1.0 - float(ss(T_FINAL, T_FINAL + 3.0, t)))
        if g > 0:
            P.append(CENTER[None] + (0.0, 0.0, HEAD_Z - 6.0 + 2.5))
            Cc.append(CREAM[None])
            Ss.append(np.array([0.55 * (1.0 + 0.2 * M.downbeat(t))]))
            E.append(np.array([40.0 * g]))
        fl = S.flower(t)
        if fl is not None:
            k = 1.0 - float(ss(T_FINAL + 0.5, T_WORLD - 0.5, t))
            if k > 0:
                p, c, s_, e = fl
                if t > T_FINAL:      # the flower's stars draw into the globe
                    u = float(ss(T_FINAL, T_WORLD - 0.8, t))
                    d = p - self.ending.C
                    d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
                    p = p * (1 - u) + (self.ending.C + d * self.ending.R) * u
                P.append(p), Cc.append(c), Ss.append(s_), E.append(e * k)
        for w in self.words:
            o = w.sample(t)
            if o is not None:
                P.append(o[0]), Cc.append(o[1]), Ss.append(o[2]), E.append(o[3])
        o = self.ending.sample(t)
        if o is not None:
            P.append(o[0]), Cc.append(o[1]), Ss.append(o[2]), E.append(o[3])
        set_points(self.o_sky, np.concatenate(P), np.concatenate(Cc), np.concatenate(Ss), np.concatenate(E))
        # nebulae: drift, swell with the music, rise at the climax and the build
        swell = 0.75 + 0.35 * M.swell(t) + 0.4 * after(t, T_CLIMAX, 5.0) + 0.3 * win(t, T_BUILD, T_FINAL, 6, 4)
        fade = (1.0 - 0.6 * float(ss(T_FINAL, T_WORLD, t))) * float(ss(0.0, 6.0, t) * 0.7 + 0.3)
        for k, (name, noise, gain, base) in enumerate(self.nebulae):
            noise.inputs["W"].default_value = k * 3.0 + 0.01 * t
            v = base * swell * fade
            if name == "violet":
                v *= 1.0 + 1.3 * win(t, T_QUIET, T_BUILD, 3.0, 3.0)
            gain.inputs[1].default_value = v
        # the emblem: it forms over the globe
        e = float(ss(T_LOGO[0] + 0.3, T_LOGO[1], t))
        self.emblem.hide_render = e <= 0.001
        if e > 0.001:
            ce, te, le = camera_at(T_WORLD)
            r2, u2, f2 = basis(ce, te)
            gx, gy, gr = self.data.meta["emblem_globe"]
            h = 0.78 * self.ending.R / gr            # the emblem's globe exactly over the shrunken Earth
            pos = self.ending.C - r2 * gx * h - u2 * gy * h - f2 * 0.3
            self._place(self.emblem, pos, r2, u2, f2, h)
            self.emblem.active_material.node_tree.nodes[self.emblem["fade"]].inputs[1].default_value = e
        # the corner signature: a small emblem riding with the camera at the lower left
        cg = max(win(t, a, b, 1.2, 1.0) for a, b in CORNER)
        self.corner.hide_render = cg <= 0.001
        if cg > 0.001:
            d = min(max(focus, 20.0), 120.0)
            half_w = d * math.tan(fov_h(lens) / 2.0)
            half_h = half_w * 9 / 16
            hgt = 0.17 * half_h
            wid = hgt * self.corner["aspect"]
            pos = eye + f * d + r * (-half_w * 0.955 + wid / 2) + up * (-half_h * 0.93 + hgt / 2)
            self._place(self.corner, pos, r, up, f, hgt)
            self.corner.active_material.node_tree.nodes[self.corner["fade"]].inputs[1].default_value = 0.85 * cg
        sc.frame_current = int(round(t * FPS))

    @staticmethod
    def _place(obj, pos, r, up, f, height):
        rot = Matrix(((r[0], up[0], -f[0]), (r[1], up[1], -f[1]), (r[2], up[2], -f[2]))).to_4x4()
        # the plane faces +z; turn it to face the camera (-f)
        obj.matrix_world = (Matrix.Translation(Vector(pos)) @ rot @
                            Matrix.Diagonal((height * obj["aspect"], height, 1.0, 1.0)))

    def render(self, t, path):
        self.set_time(t)
        bpy.context.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, "work", "s01_space"))
    ap.add_argument("--stills", default="")
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "s01_space"))
    ap.add_argument("--res", default="1080p")
    ap.add_argument("--samples", type=int, default=24)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    film = Film(a.data, a.res, a.samples)
    bpy.context.scene.render.image_settings.file_format = "PNG"
    if a.stills:
        for s in a.stills.split(","):
            t = float(s)
            t0 = time.time()
            film.render(t, os.path.join(a.out, "t%07.2f.png" % t))
            print("still %.2f s in %.1f s" % (t, time.time() - t0), flush=True)
    if a.range:
        for fr in range(a.range[0], a.range[1]):
            t0 = time.time()
            film.render(fr / FPS, os.path.join(a.out, "f%06d.png" % fr))
            print("frame %d in %.1f s" % (fr, time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
