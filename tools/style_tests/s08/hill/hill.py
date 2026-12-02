"""Song 08, Out of Heaven, Favor From God: "The Overflowing Hill" (approved concert-bible design, 2026-12-02).

Favor from Heaven pours out so generously it cannot be held: it fills the highest pool of a hillside of curved
water terraces, spills over its lip into the next, and the next, until the whole hill brims with light; the thanks
rise back up to the sky. Sunset into a glowing evening. Design: project-docs/concert-bible/songs/s08.md.

Three depth layers (sky, ridges, the terraced hill) move at their own speed under a camera that never sits still.
The music is followed as a whole (Anthony: "cohesive and have effects based on the music"): the beat and phrasing
make the water breathe and carry the overflow forward, the strings and loudness shape how full and bright the hill
is, each section changes the hour and the scene, and the big effects are kept for the big moments.

    python tools/style_tests/s08/hill/hill.py --stills 20,72,105,190 --outdir out/stills
    python tools/style_tests/s08/hill/hill.py --range 0 450 --out part00.mp4
"""
import argparse
import math
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, "engine"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "rich"))
from p3d import brand as B  # noqa: E402
from p3d import words as PW  # noqa: E402
from music_react_s08 import MusicReact  # noqa: E402

FPS, MUSIC, TOTAL = 60, 209.084, 225.0
NFRAMES = int(round(TOTAL * FPS))
W, H = 1920, 1080
S = 1.25                                  # world layers are drawn this much larger than the frame (camera room)
WW, WH = int(W * S), int(H * S)
HZ = 470.0 * S                            # the horizon in world pixels
FONTS = os.path.join(ROOT, "fonts")
SONG = "Out of Heaven, Favor From God"
NINE = [B.EXPRESSION_COLORS[k] for k in B.LABELS]
M = MusicReact(os.path.join(os.path.dirname(HERE), "rich", "react.json"))
DB = M.downbeats


def hx(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def ss(a, b, x):
    u = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def ease5(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (6 * u - 15) + 10)


def win(t, a, b, fi=1.0, fo=1.0):
    return ss(a - fi, a, t) * (1.0 - ss(b, b + fo, t))


def snap(t, within=0.8):
    return M.nearest(t, "downbeat", within)


def c01(x, lo=0.4, hi=1.0):
    return min(max((x - lo) / (hi - lo), 0.0), 1.0)


# ---------------------------------------------------------------------------------------------- the song's times
LN = [snap(x) for x in M.lines]          # 16 sung lines (the guide aligned to this recording) and the end
T = dict(favor=LN[0], bless=LN[1], wind=LN[2], spread=LN[3], brother=LN[4], olive=LN[5], sister=LN[6],
         praise=LN[7], bride=LN[8], thanks=LN[9], soul=LN[10], lamp=LN[11], linen=LN[12], deeds=LN[13],
         yarns=LN[14], glory=LN[15], end=LN[16])
PK = [p for p, _ in M.peaks]
T["entry"] = min(PK, key=lambda p: abs(p - 16.5))      # the first loud entry: the first overflow
T["meet"] = min(PK, key=lambda p: abs(p - 86.9))       # the two streams meet
T["answer"] = min(PK, key=lambda p: abs(p - 111.0))    # the answering wave of gold
T["home"] = min(PK, key=lambda p: abs(p - 132.4))      # the trickle reaches the top
T["climax"] = max(M.peaks, key=lambda p: p[1])[0]      # 194.7
import json  # noqa: E402
BKP = json.load(open(os.path.join(HERE, "bookends_plan.json")))     # the shared bookends' times
CMP = (snap(T["praise"] + 1.2), snap(T["praise"] + 8.0))        # Compliment on screen (start, hold end)
GRA = (snap(T["thanks"] + 1.0), snap(T["answer"] - 0.4, 0.6))   # Gratitude on screen
NT = 8                                                        # terraces


def level(t):
    """How many terraces are full of light (the overflow front), advancing with the story."""
    keys = [(0.0, -0.4), (T["favor"], -0.2), (T["entry"] - 0.3, 0.75), (T["entry"] + 3.0, 1.6), (T["wind"], 2.0),
            (T["spread"] + 2.0, 3.3), (T["olive"], 3.6), (T["praise"], 4.4), (T["meet"], 5.2), (T["meet"] + 4.0, 6.2),
            (T["thanks"] + 1.0, 8.2), (MUSIC, 8.2)]
    for (a, va), (b, vb) in zip(keys[:-1], keys[1:]):
        if a <= t < b:
            return va + (vb - va) * ease5((t - a) / max(b - a, 1e-6))
    return keys[-1][1]


def hour(t):
    """0 = sunset, 1 = glowing evening."""
    return ss(T["favor"], T["soul"] + 6.0, t)


SKY0 = [(0.0, "#3b2a6e"), (0.35, "#b0507a"), (0.62, "#f2875a"), (0.80, "#ffc070"), (1.0, "#ffe0a0")]
SKY1 = [(0.0, "#0c1236"), (0.45, "#1e2a62"), (0.75, "#4a3a7e"), (0.92, "#a05a86"), (1.0, "#e08a7a")]


def grad(stops, n):
    ys = np.linspace(0, 1, n)
    out = np.zeros((n, 3), np.float32)
    for (a, ca), (b, cb) in zip(stops[:-1], stops[1:]):
        m = (ys >= a) & (ys <= b)
        u = ((ys[m] - a) / max(b - a, 1e-6))[:, None]
        out[m] = hx(ca) * (1 - u) + hx(cb) * u
    return out


# -------------------------------------------------------------------------------------------------- camera
CAM = [(0.0, 0.0, -60.0, 1.10), (T["favor"], 0.0, -20.0, 1.06), (T["entry"], 40.0, 10.0, 1.00),
       (T["wind"], -60.0, 20.0, 1.03), (T["spread"], 50.0, 30.0, 1.02), (T["brother"], -150.0, 40.0, 1.10),
       (T["sister"], 140.0, 50.0, 1.10), (T["praise"], 0.0, -15.0, 1.04), (T["bride"], 0.0, 30.0, 1.06),
       (T["meet"], 0.0, 10.0, 1.00), (T["thanks"], 0.0, -15.0, 1.02), (T["answer"], 0.0, 0.0, 0.98),
       (T["soul"], 120.0, 40.0, 1.08), (T["home"], 30.0, -30.0, 1.12), (T["lamp"], -40.0, 20.0, 1.04),
       (T["linen"], 40.0, 0.0, 1.02), (T["yarns"], 0.0, 20.0, 1.00), (T["glory"], 0.0, -20.0, 0.98),
       (T["climax"], 0.0, -30.0, 1.04)]


def _land(t0):
    d = [b for b in DB if t0 + 2.0 <= b <= t0 + 4.5]
    return (min(d, key=lambda b: abs(b - t0 - 3.2)) - t0) if d else 3.2


CAMD = [_land(k[0]) for k in CAM]


def camera(t):
    """(x, y, zoom). Moves start on a line's downbeat and land on a downbeat; a drift never stops."""
    x, y, z = CAM[0][1:]
    for (t0, kx, ky, kz), d in zip(CAM[1:], CAMD[1:]):
        if t < t0:
            break
        u = ease5((t - t0) / d)
        x, y, z = x + (kx - x) * u, y + (ky - y) * u, z + (kz - z) * u
    x += 24.0 * math.sin(t * 0.067 + 0.3) + 10.0 * math.sin(t * 0.029)
    y += 10.0 * math.sin(t * 0.051 + 1.0)
    z += 0.018 * math.sin(t * 0.083 + 0.6) + 0.012 * math.sin(t * 0.031)
    tm = min(t, MUSIC)
    z -= 0.025 * c01(M.build(tm), 0.6, 1.0) * (1 - ss(MUSIC - 3, MUSIC, t))
    return x, y, z


# -------------------------------------------------------------------------------------------- the world
class World:
    def __init__(self):
        rng = np.random.default_rng(8)
        self.yy, self.xx = np.mgrid[0:WH, 0:WW].astype(np.float32)
        x = np.arange(WW, dtype=np.float32)
        cx = 0.62 * WW
        lips = []
        for k in range(NT):
            u = (k + 1) / (NT + 1)
            top = HZ + 40 * S + (WH - HZ) * u ** 1.45
            lip = top + (50 + 190 * u) * S * ((x - cx) / (0.7 * WW)) ** 2 - 50 * u * S * np.exp(-((x - cx) / (0.27 * WW)) ** 2) \
                + 7 * S * np.sin(x * (0.005 + 0.0016 * k) / S + 1.7 * k)
            lips.append(lip)
        lips.append(np.full(WW, WH + 500.0))
        self.lips = lips
        K = np.full((WH, WW), -1, np.int16)
        V = np.zeros((WH, WW), np.float32)        # 0..1 down the pool
        WV = np.zeros((WH, WW), np.float32)       # 0..1 down the wall
        POOL = np.zeros((WH, WW), bool)
        yy = self.yy
        for k in range(NT):
            top, nxt = lips[k][None, :], lips[k + 1][None, :]
            ph = 0.64 * (nxt - top)
            bot = top + ph
            p = (yy >= top) & (yy < bot)
            w = (yy >= bot) & (yy < nxt)
            K[p | w] = k
            POOL |= p
            V = np.where(p, (yy - top) / np.maximum(ph, 1), V)
            WV = np.where(w, (yy - bot) / np.maximum(nxt - bot, 1), WV)
        self.K, self.V, self.WV, self.POOL = K, V, WV, POOL
        self.WALL = (K >= 0) & ~POOL
        self.ground = (K >= 0)
        self.lipline = np.zeros((WH, WW), np.float32)
        for k in range(NT):
            self.lipline += np.exp(-((yy - lips[k][None, :]) / (1.7 * S)) ** 2)
        self.rip_phase = np.sin(self.xx * 0.011 / S)
        self.streak = (0.5 + 0.5 * np.sin(self.xx * 0.75 / S + 3 * np.sin(self.xx * 0.045 / S))) ** 3
        # spillways: where each full pool spills (x centres per terrace)
        self.spill = [(0.08 + 0.84 * rng.random(4)) * WW for _ in range(NT)]
        sp = np.zeros((WH, WW), np.float32)
        for k in range(NT):
            m = self.WALL & (K == k)
            e = np.zeros(WW, np.float32)
            for c in self.spill[k]:
                e = np.maximum(e, np.exp(-((x - c) / ((70 + 120 * rng.random()) * S)) ** 4))
            sp[m] = np.broadcast_to(e[None, :], (WH, WW))[m]
        self.spillenv = sp
        # ridges (middle layer)
        self.ridges = []
        for k, (base, amp, col, f) in enumerate(((HZ + 4, 80 * S, "#5a3a6a", 0.0035), (HZ + 28, 50 * S, "#3a2650", 0.006))):
            ridge = base - amp * (0.5 + 0.5 * np.sin(x * f / S + k * 2)) - 25 * S * np.sin(x * f * 3.1 / S + 1)
            self.ridges.append((ridge, hx(col)))
        # the olive tree (a silhouette on the shoulder of the hill, left)
        self.olive_xy = (0.20 * WW, float(lips[1][int(0.20 * WW)]) - 2)
        im = Image.new("L", (WW, WH), 0)
        d = ImageDraw.Draw(im)
        r2 = np.random.default_rng(5)

        def br(x0, y0, a, ln, w, dep):
            x1, y1 = x0 + math.cos(a) * ln, y0 - math.sin(a) * ln
            d.line([(x0, y0), (x1, y1)], fill=255, width=max(int(w), 1))
            if dep < 5:
                for da in (-0.5, 0.45):
                    br(x1, y1, a + da + (r2.random() - 0.5) * 0.3, ln * 0.72, w * 0.68, dep + 1)
            else:
                for _ in range(6):
                    ox, oy = (r2.random() - 0.5) * 26 * S, (r2.random() - 0.5) * 16 * S
                    d.ellipse((x1 + ox - 11 * S, y1 + oy - 5 * S, x1 + ox + 11 * S, y1 + oy + 5 * S), fill=255)
        br(self.olive_xy[0], self.olive_xy[1], math.pi / 2, 60 * S, 11 * S, 0)
        self.olive = np.asarray(im, np.float32) / 255.0
        self.olive_edge = np.clip(self.olive - ndimage.gaussian_filter(self.olive, 2.5), 0, 1)
        # floating lights in the nine colours on the pools (scattered)
        fl = []
        for j in range(54):
            k = int(r2.integers(0, NT))
            xw = (0.05 + 0.9 * r2.random()) * WW
            yw = float(self.lips[k][int(xw)]) + (4 + 10 * r2.random()) * S * (k + 1) * 0.6
            fl.append((xw, yw, k, j % 9, r2.random()))
        self.floats = fl
        self.stars = r2.random((300, 3))

    # ---- sky (far layer)
    def sky(self, t, cam):
        h = hour(t)
        n = int(HZ + 60 * S)
        g = grad(SKY0, n) * (1 - h) + grad(SKY1, n) * h
        img = np.empty((WH, WW, 3), np.float32)
        img[:n] = g[:, None, :]
        img[n:] = g[-1]
        yy, xx = self.yy, self.xx
        # the sun sets
        sy = HZ - 70 * S + (150 * S) * ss(T["favor"], T["soul"] - 4.0, t)
        sx = 0.43 * WW
        d = np.hypot(xx - sx, yy - sy)
        k = 1 - 0.8 * h
        img += hx("#ffb860") * (np.exp(-(d / (330 * S)) ** 2) * 0.55 * k)[..., None] * (yy < HZ + 30)[..., None]
        img += hx("#fff0c8") * (np.clip((48 * S - d) / 2.0, 0, 1) * (yy < HZ))[..., None] * (1 - ss(T["soul"] - 6, T["soul"] - 2, t))
        # long clouds, lit warm, then cool
        cl = np.zeros((WH, WW), np.float32)
        for j in range(8):
            y0 = (80 + 250 * math.sin(j * 7.3) ** 2) * S
            x0 = ((j * 0.37 + t * 0.004) % 1.2 - 0.1) * WW
            m = np.exp(-((yy - y0 - 0.04 * (xx - x0)) / ((6 + 10 * (j % 3)) * S)) ** 2) * np.exp(-((xx - x0) / (650 * S)) ** 2)
            cl += m
        cl = np.clip(cl, 0, 1)
        lit = hx("#ffb08a") * (1 - h) + hx("#7a5a9a") * h
        img = img * (1 - 0.55 * cl[..., None]) + lit * (0.55 * cl[..., None])
        # stars come out in the evening
        sk = ss(T["soul"] - 4, T["soul"] + 10, t)
        if sk > 0:
            for x, y, s in self.stars:
                xi, yi = int(x * (WW - 2)), int(y * HZ * 0.9)
                tw = 0.5 + 0.5 * math.sin(t * (1 + 3 * s) + 9 * x)
                img[yi, xi] += 0.8 * sk * (0.3 + 0.7 * tw) * (0.4 + 0.6 * s)
        return img

    # ---- ridges (middle layer): rgb, alpha
    def ridges_layer(self, t):
        h = hour(t)
        img = np.zeros((WH, WW, 3), np.float32)
        a = np.zeros((WH, WW), np.float32)
        for ridge, col in self.ridges:
            m = (self.yy > ridge[None, :]).astype(np.float32)
            c = col * (1 - 0.5 * h) + hx("#ffb070") * 0.08 * (1 - h)
            img = img * (1 - m[..., None]) + c * m[..., None]
            a = np.maximum(a, m)
        return img, a


# ---------------------------------------------------------------------------------------------- renderer
class Renderer:
    def __init__(self, bookends=None):
        self.bk = None
        if bookends:
            self.bk = subprocess.Popen(["ffmpeg", "-v", "error", "-i", bookends, "-f", "rawvideo", "-pix_fmt", "rgb24",
                                        "-"], stdout=subprocess.PIPE)
        self.Wd = World()
        self.text_cache = {}
        self.yy, self.xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.vign = 1.0 - 0.30 * ((self.xx / W - 0.5) ** 2 * 1.4 + (self.yy / H - 0.5) ** 2 * 2.0)
        r = np.random.default_rng(13)
        self.rise = r.random((700, 5))           # thanks rising from the water
        self.drops = r.random((160, 4))

    # world -> screen transform for a layer at depth (0 far .. 1 near)
    def tf(self, cam, depth):
        cx, cy, z = cam
        zz = 1.12 * (1.0 + (z - 1.0) * (0.3 + 0.7 * depth))
        k = (1.0 / S) * zz
        ox = W / 2 - (WW / 2 + cx * (0.25 + 0.75 * depth)) * k
        oy = H / 2 - (WH / 2 + cy * (0.25 + 0.75 * depth)) * k
        ox = min(max(ox, W - WW * k), 0.0)          # never show past the world's edge
        oy = min(max(oy, H - WH * k), 0.0)
        return k, ox, oy

    def to_screen(self, arr, cam, depth):
        k, ox, oy = self.tf(cam, depth)
        # inverse affine: world = (screen - o) / k
        coef = (1 / k, 0, -ox / k, 0, 1 / k, -oy / k)
        if arr.ndim == 2:
            return np.asarray(Image.fromarray(arr).transform((W, H), Image.AFFINE, coef, Image.BILINEAR))
        return np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(arr[..., c])).transform(
            (W, H), Image.AFFINE, coef, Image.BILINEAR)) for c in range(arr.shape[2])], -1)

    def wpt(self, x, y, cam, depth=1.0):
        k, ox, oy = self.tf(cam, depth)
        return x * k + ox, y * k + oy

    # ---- the hill: pools, walls, lips, the overflow
    def hill(self, t, glow):
        Wd = self.Wd
        tm = min(t, MUSIC)
        h = hour(t)
        L = level(t)
        loud = M.loud(tm)
        strings = c01(M.env("mid", tm))
        beat = M.beat(t, 0.3)
        dbeat = M.downbeat(t, 0.6)
        K = Wd.K
        kk = np.clip(K, 0, NT - 1)
        fills = np.array([np.clip(L - k, 0, 1) for k in range(NT)], np.float32)
        # evening: the pools rest a little dimmer, then the build brims them again
        dim = 1.0 - 0.35 * win(t, T["soul"] + 2, T["lamp"], 4, 6)
        bloom_k = 1.0 + 0.5 * ss(T["yarns"], T["glory"], t) + 0.6 * win(t, T["climax"] - 0.5, MUSIC, 0.4, 3)
        fill = fills[kk] * (K >= 0) * dim
        img = np.zeros((WH, WW, 3), np.float32)
        # the water: the sky's colour mirrored (from a soft band near the horizon), darker toward the near edge
        g0, g1 = grad(SKY0, 20), grad(SKY1, 20)
        sky_far, sky_near = g0[11] * (1 - h) + g1[11] * h, g0[5] * (1 - h) + g1[5] * h
        V = Wd.V
        refl = (sky_far * (1 - V[..., None]) + sky_near * V[..., None]) * (0.62 - 0.22 * V[..., None])
        sun = (1 - ss(T["soul"] - 6, T["soul"], t)) * np.exp(-((Wd.xx - 0.43 * WW) / (90 * S * (1 + V))) ** 2)
        refl = refl + hx("#ffc070") * (0.45 * sun * (0.5 + 0.5 * np.sin(Wd.yy * 0.9 / S + t * 2.0)))[..., None]
        # ripples breathe with the beat; the strings send wind across the pools
        ph = self.yy_w_phase(t, strings, beat)
        rip = 0.5 + 0.5 * np.sin(Wd.yy * (1.25 / S) + 2.4 * Wd.rip_phase + ph)
        spec = rip ** 12 * (0.3 + 0.7 * fill) * (1 - V)
        held = fill * np.exp(-V * (5.0 - 2.0 * c01(loud, 0.5, 1.0))) * (0.6 + 0.3 * loud) * bloom_k
        # the build tints the pools blue, crimson and gold in turn
        tint = hx("#ffc86a")
        yk = ss(T["yarns"], T["yarns"] + 6, t) * (1 - ss(T["climax"], T["climax"] + 3, t))
        tints = np.stack([hx("#ffc86a"), hx("#5a7ae0"), hx("#e04a5a"), hx("#ffc86a")])
        tcol = tints[kk % 4] * yk + tint * (1 - yk)
        water = refl + tcol * (0.55 * held)[..., None] + hx("#fff2d0") * (0.3 * spec)[..., None]
        pool = Wd.POOL
        img[pool] = water[pool]
        glow_w = tcol * (0.30 * held)[..., None] * pool[..., None]
        # walls: earth in shadow, with sheets of light spilling where the pool above is full
        WV = Wd.WV
        wall = Wd.WALL
        wc = (hx("#3a2438") * (1 - WV[..., None]) + hx("#160c18") * WV[..., None]) * (1 - 0.35 * h)
        flow = 0.6 + 0.4 * np.sin(Wd.yy * (0.11 / S) - t * 9.0 + Wd.xx * 0.003)
        over = np.clip((fill - 0.55) / 0.45, 0, 1) * Wd.spillenv * (1 - 0.5 * WV) * (0.85 + 0.3 * dbeat) * bloom_k
        sheet = Wd.streak * flow * over
        wcol = wc + tcol * (0.9 * sheet)[..., None] + hx("#fff0c8") * (0.25 * sheet)[..., None]
        img[wall] = wcol[wall]
        glow_w += hx("#ffae40") * (0.35 * over * wall)[..., None]
        # the lips, brighter where full
        lipc = (0.35 + 0.65 * fills[kk] * dim) * Wd.lipline * (K >= 0)
        img += hx("#ffe6b8") * lipc[..., None] * (0.8 + 0.2 * beat)
        # the olive tree (backlit), and the light it gives to the pool below it
        o = Wd.olive[..., None]
        img = img * (1 - o) + hx("#24142a") * o
        img += hx("#ffb070") * (Wd.olive_edge * (1.1 - 0.6 * h))[..., None]
        a = (Wd.ground | (Wd.olive > 0.5)).astype(np.float32)
        return img, a, glow_w

    def yy_w_phase(self, t, strings, beat):
        return t * (1.0 + 1.6 * strings) + 0.6 * beat

    # ---- sprites drawn on the hill (world units, near layer)
    def sprites(self, t, d, gd):
        Wd = self.Wd
        tm = min(t, MUSIC)
        lips = Wd.lips
        h = hour(t)

        def disc(dd, x, y, r, col):
            dd.ellipse((x - r, y - r, x + r, y + r), fill=col)

        def c8(c, a=255):
            c = hx(c) if isinstance(c, str) else c
            return tuple(int(255 * min(max(float(v), 0), 1)) for v in c) + (int(max(0, min(255, a))),)

        # the column of favor pouring from the sky into the highest pool (line 1 until the overflow is under way)
        col_k = win(t, T["favor"] - 0.5, T["wind"] + 6, 1.5, 4) * (0.6 + 0.6 * c01(M.env("stem_other", tm), 0.3, 1.0))
        px = 0.66 * WW
        py = float(lips[0][int(px)])
        if col_k > 0.01:
            for wdt, a in ((70, 60), (34, 120), (12, 230)):
                d.rectangle((px - wdt * S / 2, 0, px + wdt * S / 2, py), fill=c8("#fff0c0", a * col_k))
            gd.rectangle((px - 90 * S, 0, px + 90 * S, py), fill=c8(hx("#c08a38") * col_k))
            for j, (x, y, s, q) in enumerate(self.drops):          # falling drops of gold in the column
                yy = (y * py + t * (300 + 400 * s) * S) % py
                xx = px + (x - 0.5) * 80 * S
                disc(d, xx, yy, (1.5 + 2 * q) * S, c8("#ffe6a0", 230 * col_k))
        # floating lights in the nine colours on the filled pools; they twinkle softly
        L = level(t)
        for (x, y, k, ci, s) in Wd.floats:
            on = np.clip(L - k - 0.3, 0, 1) * (1 - 0.3 * win(t, T["soul"] + 2, T["lamp"], 4, 6))
            if on <= 0.02:
                continue
            tw = 0.7 + 0.3 * math.sin(t * (0.8 + s) + 9 * s)
            r = (3 + 1.2 * k) * S
            disc(d, x + 6 * S * math.sin(t * 0.3 + 7 * s), y, r, c8(NINE[ci], 255 * on * tw))
            disc(gd, x, y, r * 4, c8(hx(NINE[ci]) * 0.5 * on * tw))
        # generosity: the olive tree pours its own light into the dry pool below it
        ok = win(t, T["olive"], T["praise"] + 4, 1.0, 3.0)
        if ok > 0:
            ox, oy = Wd.olive_xy
            yt = oy + (float(lips[2][int(ox + 40 * S)]) - oy) * ss(T["olive"], T["olive"] + 2.5, t)
            for j in range(18):
                u = ((t * 0.9 + j / 18) % 1.0)
                x = ox + 40 * S + 8 * S * math.sin(j * 2.1 + t * 3)
                y = oy - 40 * S + (yt - oy + 40 * S) * u
                disc(d, x, y, 3 * S, c8("#d8e870", 230 * ok))
            disc(gd, ox + 40 * S, yt, 80 * S * ok, c8(hx("#8aa040") * ok))
        # love in action: a white swan glides across a darkened pool and the water behind it lights up
        sk = win(t, T["sister"] - 0.5, T["bride"], 1.5, 2.5)
        if sk > 0:
            k = 4
            u = ss(T["sister"], T["praise"] + 6, t)
            x = WW * (0.88 - 0.42 * u)
            y = float(lips[k][int(x)]) + 22 * S
            wake = [(x + i * 16 * S, y + 6 * S + 2 * S * math.sin(i + t * 2)) for i in range(int(24 * u) + 2)]
            d.line(wake, fill=c8("#fff0c8", 200 * sk), width=int(4 * S))
            gd.line(wake, fill=c8(hx("#d0a050") * sk), width=int(20 * S))
            s = 1.15 * S
            d.ellipse((x - 42 * s, y - 12 * s, x + 42 * s, y + 10 * s), fill=c8("#f8f4fa", 255 * sk))
            neck = [(x - 30 * s - 12 * s * math.sin(v * 3.0), y - 6 * s - 52 * s * v) for v in np.linspace(0, 1, 12)]
            d.line(neck, fill=c8("#f8f4fa", 255 * sk), width=int(7 * s))
            hx_, hy_ = neck[-1]
            disc(d, hx_ - 3 * s, hy_, 6 * s, c8("#f8f4fa", 255 * sk))
            d.polygon([(hx_ - 7 * s, hy_ - 1 * s), (hx_ - 18 * s, hy_ + 3 * s), (hx_ - 7 * s, hy_ + 4 * s)], fill=c8("#e0a040", 255 * sk))
            disc(gd, x, y, 70 * S * sk, c8(hx("#8a80a0") * sk))
        # bridegroom and bride: two streams run down from the left and the right of the hill and meet
        bk = win(t, T["bride"], T["thanks"] + 2, 1.5, 3)
        if bk > 0:
            u = ss(T["bride"] + 0.5, T["meet"], t)
            mx = 0.55 * WW
            for side in (-1, 1):
                x0 = mx + side * 0.45 * WW
                pts = []
                for k in range(NT - 2):
                    f = (k + 1) / (NT - 2)
                    if f > u * 1.02:
                        break
                    x = x0 + (mx - x0) * f
                    pts.append((x, float(lips[k][int(np.clip(x, 0, WW - 1))]) + 4 * S))
                if len(pts) > 1:
                    col = "#ffd890" if side < 0 else "#f4eef8"
                    d.line(pts, fill=c8(col, 240 * bk), width=int(6 * S), joint="curve")
                    gd.line(pts, fill=c8(hx(col) * 0.55 * bk), width=int(28 * S), joint="curve")
            rk = t - T["meet"]
            if 0 <= rk < 4.5:
                y = float(lips[NT - 3][int(mx)])
                r = (60 + 1300 * (rk / 4.5) ** 0.6) * S
                a = (1 - rk / 4.5) ** 1.3
                d.ellipse((mx - r, y - r * 0.18, mx + r, y + r * 0.18), outline=c8("#fff4dc", 255 * a), width=int(4 * S))
                gd.ellipse((mx - r, y - r * 0.18, mx + r, y + r * 0.18), outline=c8(hx("#e0b070") * a), width=int(14 * S))
        # thanks rise: lights lift from every pool back toward the sky
        rk = win(t, T["thanks"], T["soul"], 1.0, 3.0)
        if rk > 0:
            n = int(700 * rk * (0.5 + 0.5 * c01(M.loud(tm), 0.5, 1.0)))
            for x, y0, s, c, q in self.rise[:n]:
                k = int(q * NT)
                xw = x * WW
                yl = float(lips[k][int(xw)])
                yy = yl - ((t * (40 + 60 * s) + y0 * 900) % (yl + 50)) * S * 0.9
                col = "#F2B25E" if c < 0.7 else NINE[int(c * 90) % 9]
                a = 200 * rk * (0.4 + 0.6 * s)
                disc(d, xw, yy, (1.5 + 2.5 * s) * S, c8(col, a))
                if s > 0.7:
                    disc(gd, xw, yy, 10 * S, c8(hx(col) * 0.4 * rk))
            ak = t - T["answer"]
            if 0 <= ak < 5:          # the answer: warm gold pours down over the whole hill
                yb = HZ + ak / 5 * (WH - HZ) * 1.1
                gd.line([(0, yb), (WW, yb)], fill=c8(hx("#c08a38") * (1 - ak / 5)), width=int(90 * S))
                d.line([(0, yb), (WW, yb)], fill=c8("#ffe0a0", 200 * (1 - ak / 5)), width=int(4 * S))
        # a pure soul comes home: one small trickle climbs the hill (a step on each beat) to the top pool
        sk = win(t, T["soul"], T["lamp"], 1.5, 3)
        if sk > 0:
            steps = [b for b in M.beats if T["soul"] + 1 <= b <= T["home"]]
            ns = len([b for b in steps if b <= t])
            u = ns / max(len(steps), 1)
            x0, x1 = 0.92 * WW, 0.66 * WW
            pts = []
            for i in range(int(u * 60) + 1):
                f = i / 60
                k = int((NT - 1) * (1 - f))
                x = x0 + (x1 - x0) * f + 30 * S * math.sin(f * 9)
                pts.append((x, float(lips[k][int(x)]) + 3 * S))
            if len(pts) > 1:
                d.line(pts, fill=c8("#fff4dc", 230 * sk), width=int(3 * S))
                gd.line(pts, fill=c8(hx("#d0a060") * 0.5 * sk), width=int(16 * S))
                hxp, hyp = pts[-1]
                disc(d, hxp, hyp, 6 * S, c8("#ffffff", 255 * sk))
                disc(gd, hxp, hyp, 40 * S, c8(hx("#f0c080") * sk))
            hk = t - T["home"]
            if 0 <= hk < 6:          # it reaches the top and the pool opens around it in light
                x = x1
                y = float(lips[0][int(x)])
                r = (40 + 900 * (hk / 6) ** 0.5) * S
                a = (1 - hk / 6) ** 1.3
                d.ellipse((x - r, y - r * 0.2, x + r, y + r * 0.2), outline=c8("#fff4dc", 230 * a), width=int(4 * S))
                gd.ellipse((x - r, y - r * 0.2, x + r, y + r * 0.2), outline=c8(hx("#e0a050") * a), width=int(30 * S))
        # the lamps of oil-light kindle along the lips, one on each downbeat, on different terraces
        lk = win(t, T["lamp"], T["climax"] + 2, 1.0, 2.0)
        if lk > 0:
            lit = [b for b in DB if T["lamp"] <= b <= t][:40]
            for j, b in enumerate(lit):
                k = (j * 3) % (NT - 1)
                x = WW * (0.08 + 0.84 * ((j * 0.618) % 1.0))
                y = float(lips[k][int(x)]) - 2 * S
                pop = math.exp(-(t - b) / 0.4)
                fl = 1 + 0.15 * math.sin(t * 11 + j)
                fh = (9 + 3 * k) * S * fl
                d.polygon([(x, y - fh), (x + fh * 0.28, y - fh * 0.3), (x, y), (x - fh * 0.28, y - fh * 0.3)], fill=c8("#ffe6a8", 255 * lk))
                disc(gd, x, y - fh * 0.4, (20 + 40 * pop) * S * (0.6 + 0.1 * k), c8(hx("#d89038") * lk))
        # good deeds rise as sparks, one for each strong note of the phrase (kept sparse)
        dk = win(t, T["deeds"], T["yarns"] + 3, 1, 2)
        if dk > 0:
            for x_, s_ in M.recent("high", t, 2.4):
                if s_ < 0.55:
                    continue
                age = t - x_
                xw = WW * (0.1 + 0.8 * ((x_ * 7.31) % 1.0))
                yw = float(lips[int((x_ * 13) % NT)][int(xw)]) - age * 220 * S
                disc(d, xw, yw, 3 * S, c8("#ffe0a0", 255 * dk * (1 - age / 2.4)))
                disc(gd, xw, yw, 18 * S, c8(hx("#c09040") * dk * (1 - age / 2.4)))

    # ---- words
    def text_img(self, label):
        if label in self.text_cache:
            return self.text_cache[label]
        e = PW.EXPRESSIONS[PW.LABELS.index(label)]
        f = ImageFont.truetype(os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf"), 70)
        lf = ImageFont.truetype(os.path.join(FONTS, "jost-latin-500-normal.ttf"), 28)
        im = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        lab = label.upper()
        x = W / 2 - (sum(dd.textlength(c, font=lf) for c in lab) + 8 * (len(lab) - 1)) / 2
        col = tuple(int(255 * v) for v in hx(e.get("glow", e["color"]) if label == "Compliment" else e["color"]))
        for ch in lab:
            dd.text((x, 52), ch, font=lf, fill=col + (255,), anchor="lm")
            x += dd.textlength(ch, font=lf) + 8
        for j, line in enumerate(e["lines"]):
            dd.text((W / 2, 135 + 82 * j), line, font=f, fill=(255, 246, 232, 255), anchor="mm")
        a = np.asarray(im, np.float32) / 255.0
        shade = ndimage.gaussian_filter(a[..., 3], 14)
        glow = ndimage.gaussian_filter(a[..., 3], 8)
        out = (a, np.clip(shade * 2.2, 0, 1), np.clip(glow, 0, 1), hx(e.get("glow", e["color"])))
        self.text_cache[label] = out
        return out

    def words(self, img, glow, t):
        for label, (a, b) in (("Compliment", CMP), ("Gratitude", GRA)):
            if not a - 0.2 <= t <= b + 1.4:
                continue
            arr, shade, g, gc = self.text_img(label)
            rev = np.clip((t - a) / 1.6, 0, 1)
            out = 1 - ss(b, b + 1.2, t)
            xs = np.arange(W)[None, :] / W
            m = np.clip((rev * 1.3 - xs * 1.0 - 0.0) / 0.12, 0, 1) * out
            y0 = 130
            sub = img[y0:y0 + 330]
            sub *= (1 - 0.45 * shade * m)[..., None]
            al = arr[..., 3:4] * m[..., None]
            sub[:] = sub * (1 - al) + arr[..., :3] * al
            glow[y0:y0 + 330] += gc * (g * m * 0.7)[..., None]

    # ---- frame
    def frame(self, t):
        cam = camera(t)
        Wd = self.Wd
        sky = self.sky_screen(t, cam)
        rid, ra = Wd.ridges_layer(t)
        rid_s = self.to_screen(rid, cam, 0.45)
        ra_s = self.to_screen(ra, cam, 0.45)[..., None]
        img = sky * (1 - ra_s) + rid_s * ra_s
        hill, ha, gw = self.hill(t, None)
        sp = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
        gl = Image.new("RGB", (WW, WH), (0, 0, 0))
        self.sprites(t, ImageDraw.Draw(sp), ImageDraw.Draw(gl))
        spa = np.asarray(sp, np.float32) / 255.0
        # composite sprites onto the hill in world space, then move it to the screen together
        hill = hill * (1 - spa[..., 3:4]) + spa[..., :3] * spa[..., 3:4]
        ha = np.maximum(ha, spa[..., 3])
        gw = gw + np.asarray(gl, np.float32) / 255.0
        hs = self.to_screen(hill, cam, 1.0)
        has = self.to_screen(ha, cam, 1.0)[..., None]
        img = img * (1 - has) + hs * has
        glow = self.to_screen(gw[::2, ::2].copy() if False else gw, cam, 1.0)
        self.words(img, glow, t)
        q = glow[::4, ::4]
        bl = ndimage.gaussian_filter(q, (4, 4, 0)) * 0.9 + ndimage.gaussian_filter(q, (16, 16, 0)) * 0.8
        bl = np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(bl[..., c])).resize((W, H), Image.BILINEAR))
                       for c in range(3)], -1)
        loud = M.loud(min(t, MUSIC))
        img = img + bl * (0.6 + 0.3 * loud)
        # the hill's light gathers upward into the Earth of the shared ending (the Earth forms about 0.38 of
        # the picture from the top), then the evening hill rests darker beneath the end card
        ek = ss(T["climax"] - 0.3, T["climax"] + 3.5, t) * (1 - ss(T["climax"] + 6.0, T["climax"] + 8.0, t))
        if ek > 0.01:
            ex, ey = W / 2, 0.38 * H
            xs, ys = self.xx, self.yy
            w = (26 + 0.10 * np.maximum(ys - ey, 0)) * (1 + 0.3 * math.sin(t * 2))
            rib = np.exp(-((xs - ex - 30 * np.sin(ys * 0.012 + t * 1.5)) / w) ** 2) * (ys > ey) * ek
            img = img + hx("#ffd890") * (0.75 * rib)[..., None]
        settle = 1.0 - 0.5 * ss(T["climax"] + 2.0, T["climax"] + 7.0, t)
        card = 1.0 - 0.55 * (1 - ss(BKP["title"][2] - 1.0, BKP["title"][3] + 0.6, t))   # under the title card
        expo = (0.35 + 0.65 * ss(0.0, 3.0, t)) * (0.94 + 0.1 * loud) * settle * card
        img = np.clip(img * (self.vign * expo)[..., None], 0, 1)
        if self.bk is not None:            # the shared bookends layer (engine/songs/s08_bookends.py), screen blend
            raw = self.bk.stdout.read(W * H * 3)
            if len(raw) == W * H * 3:
                b = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.float32) / 255.0
                b = np.clip((b - 0.012) / 0.988, 0, 1)
                img = 1.0 - (1.0 - img) * (1.0 - b)
        return Image.fromarray((img * 255 + 0.5).astype(np.uint8), "RGB")

    def sky_screen(self, t, cam):
        return self.to_screen(self.Wd.sky(t, cam), cam, 0.15)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--out", default="")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--bookends", default="", help="the bookends layer video for the same frame range")
    a = ap.parse_args()
    if a.plan:
        for k, v in sorted(T.items(), key=lambda kv: kv[1]):
            print(f"{v:8.2f}  {k}")
        print("Compliment", CMP, "Gratitude", GRA)
        return
    R = Renderer(a.bookends or None)
    if a.stills:
        os.makedirs(a.outdir, exist_ok=True)
        for s in a.stills.split(","):
            t0 = time.time()
            R.frame(float(s)).save(os.path.join(a.outdir, f"t{float(s):06.2f}.png"))
            print(f"still {s} in {time.time() - t0:.2f}s", flush=True)
        return
    f0, f1 = a.range
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium",
           "-crf", "10", "-pix_fmt", "yuv420p", "-g", "120", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", "-color_range", "tv", a.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(f0, f1):
        ff.stdin.write(R.frame(i / FPS).tobytes())
        if (i - f0) % 60 == 0:
            print(f"frame {i} ({i - f0}/{f1 - f0}) {time.time() - t0:.0f}s", flush=True)
    ff.stdin.close()
    if ff.wait() != 0:
        sys.exit("ffmpeg failed")
    print("done", a.out, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
