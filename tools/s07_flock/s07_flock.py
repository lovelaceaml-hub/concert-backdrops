#!/usr/bin/env python3
"""Song 7, May No One Ever Feel Lonely: "No bird flies alone" (fresh design, 2026-12-02).

Design page: project-docs/concert-bible/songs/s07.md. One small bird of light flies alone over a sea of golden
clouds. Another turns back for it, greets it, lets it ride in its wind when it tires; the lost far out among the
cloud canyons are called and found; the flock grows into a murmuration that flies home into the light at dusk.
No people. Everything is drawn by this file (numpy, PIL); the music timing comes from tools/s07_rich (numbers only).

    python tools/s07_flock/s07_flock.py --stills 30,60,215 --outdir out/stills
    python tools/s07_flock/s07_flock.py --range 0 600 --out out/part0.mp4
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "s07_rich"))
from music_react_s07 import React  # noqa: E402  (measured music: beats, sections, instruments, loudness)

FONTS = os.path.join(ROOT, "fonts")
MUSIC_END, HOLD = 243.5, 15.0
TOTAL = MUSIC_END + HOLD

# measured moments (recording seconds); sung-line starts from the sync job's word timing (the words stay in Drive)
FILL, V1, WISH1, ANSWER1, LIFT1, CARE, UNITE = 13.68, 25.10, 37.66, 51.96, 53.33, 65.72, 72.48
V2, CALL1, CALL2, WISH2, LIFT2, JOY, SEEK = 83.90, 90.60, 92.50, 95.92, 112.23, 123.62, 130.30
HUSH, V3, WISH3, KINGDOM, LIFT3, REFRAIN = 136.60, 147.18, 160.36, 167.00, 174.70, 185.06
PRACTICE, GOBACK, PEAK, WITH2, HOME, LASTLINE = 191.92, 204.12, 209.23, 217.02, 221.90, 223.90
EARTH = 233.5                       # the camera rises; the shared ending (engine/songs/s07_bookends.py) takes over

GREETING, GRATITUDE, INCLUSIVENESS, CONSIDERATION = "#EA5A5E", "#F2B25E", "#5ABA5A", "#EE62A6"
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#97A5FA", "#9E6AF6", "#EE62A6", "#8C9FEA"]
WARM_WHITE = "#FFF4DC"

W = H = 0
R = None


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def smooth(u):
    u = np.clip(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def ease(t, a, b):
    return float(smooth((t - a) / max(b - a, 1e-6)))


def window(t, a, b, c, d):
    return ease(t, a, b) * (1.0 - ease(t, c, d))


def strike(t, th, decay=0.35, extra=0.9):
    return 0.0 if t < th else 1.0 + extra * math.exp(-(t - th) / decay)


def key(t, keys):
    ts = [k[0] for k in keys]
    vs = [rgb(k[1]) if isinstance(k[1], str) else np.asarray(k[1], np.float32) for k in keys]
    if t <= ts[0]:
        return vs[0]
    if t >= ts[-1]:
        return vs[-1]
    i = int(np.searchsorted(ts, t, side="right")) - 1
    u = smooth((t - ts[i]) / max(ts[i + 1] - ts[i], 1e-6))
    return vs[i] * (1 - u) + vs[i + 1] * u


def hsh(*v):
    x = math.sin(sum((i + 1) * 12.9898 * float(a) for i, a in enumerate(v)) + 78.233) * 43758.5453
    return x - math.floor(x)


# ------------------------------------------------------------------------------------------- light of the day
# golden afternoon to dusk: (time, sky top, sky at horizon, sun colour, cloud light, cloud shadow)
DAY = [
    (0.0, "#6f90bb", "#f2cf98", "#fff1cf", "#fbe6c8", "#9c8a96"),
    (V1, "#7591b8", "#efc48a", "#ffeac0", "#f8dfbd", "#98848f"),
    (V2, "#7a88ac", "#ebb67e", "#ffdcaa", "#f3d2ae", "#8c7787"),
    (HUSH, "#7d86ad", "#eeb27e", "#ffcf96", "#f6d4b2", "#9c8592"),
    (WISH3, "#6f6f9c", "#eda27a", "#ffc187", "#f2c3a4", "#8d7590"),
    (PEAK, "#6a6596", "#f4b07a", "#ffd79a", "#f8cfa6", "#8f7391"),
    (LASTLINE, "#565585", "#e39678", "#ffbc86", "#e9b39c", "#7a6386"),
    (EARTH + 4, "#2f3460", "#b77c7c", "#ffb27c", "#c99a94", "#5a4c70"),
    (TOTAL, "#2f3460", "#b77c7c", "#ffb27c", "#c99a94", "#5a4c70"),
]
SUN = [(0.0, (0.80, 0.30)), (V2, (0.74, 0.34)), (HUSH, (0.66, 0.40)), (WISH3, (0.58, 0.425)),
       (PEAK, (0.52, 0.435)), (EARTH, (0.50, 0.45)), (TOTAL, (0.50, 0.45))]          # screen x, y of the sun
SPEED = [(0.0, 3.0), (FILL, 5.0), (LIFT1 - 1, 5.0), (LIFT1 + 1, 7.5), (V2, 6.0), (LIFT2, 9.0), (HUSH, 3.0),
         (V3, 4.5), (LIFT3, 8.0), (GOBACK, 12.0), (PEAK, 16.0), (HOME + 2, 8.0), (EARTH, 5.0), (TOTAL, 4.0)]
# camera: height above the clouds, pitch down (rad), side drift
CAMK = [(0.0, (2.2, 0.06, 0.0)), (FILL, (2.0, 0.07, 0.4)), (ANSWER1, (1.4, 0.05, 0.0)), (UNITE, (1.6, 0.06, -0.3)),
        (V2, (2.6, 0.10, 0.0)), (LIFT2, (3.4, 0.14, 0.5)), (JOY, (2.4, 0.09, 0.0)), (HUSH, (1.2, 0.03, 0.0)),
        (V3, (1.5, 0.03, 0.0)), (KINGDOM, (1.8, 0.01, 0.0)), (LIFT3, (2.6, 0.06, -0.4)), (GOBACK, (2.0, 0.04, 0.0)),
        (PEAK, (2.4, 0.03, 0.0)), (LASTLINE, (3.5, 0.08, 0.0)), (EARTH, (9.0, 0.30, 0.0)), (TOTAL, (9.0, 0.30, 0.0))]


class World:
    """The sea of clouds (a perspective plane over a tiling cloud field), towering clouds and far peaks."""

    def __init__(self):
        rng = np.random.default_rng(7)
        N = 1024
        self.N = N

        def field(seed, slope):
            r = np.random.default_rng(seed)
            f = np.fft.fftfreq(N)
            k = np.sqrt(f[:, None] ** 2 + f[None, :] ** 2)
            k[0, 0] = 1
            spec = (r.normal(size=(N, N)) + 1j * r.normal(size=(N, N))) / k ** slope
            spec[0, 0] = 0
            x = np.real(np.fft.ifft2(spec))
            x = (x - x.min()) / (x.max() - x.min())
            return x.astype(np.float32)
        self.big = field(11, 1.55)                       # billows
        self.fine = field(12, 1.05)                      # detail
        self.mild = ndimage.gaussian_filter(self.big, 3, mode="wrap")
        # billows: a tiling field of rounded cloud tops; the light is baked for a sun ahead (back light: glowing rims)
        P = 512
        hgt = np.zeros((P, P), np.float32)
        yy, xx = np.mgrid[0:P, 0:P].astype(np.float32)
        for _ in range(900):
            cx, cy, rad = rng.uniform(0, P), rng.uniform(0, P), rng.uniform(6, 34)
            x0, x1, y0, y1 = int(cx - rad - 1), int(cx + rad + 2), int(cy - rad - 1), int(cy + rad + 2)
            for ox in (0, -P, P):
                for oy in (0, -P, P):
                    a0, a1 = max(y0 + oy, 0), min(y1 + oy, P)
                    b0, b1 = max(x0 + ox, 0), min(x1 + ox, P)
                    if a0 >= a1 or b0 >= b1:
                        continue
                    dd = 1 - ((xx[a0:a1, b0:b1] - cx - ox) ** 2 + (yy[a0:a1, b0:b1] - cy - oy) ** 2) / rad ** 2
                    dome = np.sqrt(np.clip(dd, 0, 1)) * rad * 0.6
                    hgt[a0:a1, b0:b1] = np.maximum(hgt[a0:a1, b0:b1], dome)
        hgt = ndimage.gaussian_filter(hgt, 1.2, mode="wrap")
        gy, gx = np.gradient(hgt)
        # sun ahead (toward +Z, which is up the texture's rows) and a little up
        nrm = 1.0 / np.sqrt(gx ** 2 + gy ** 2 + 1.0)
        back = np.clip(gy * nrm * 1.4, 0, 1)            # slopes facing away from the sun: dark
        rim = np.clip(-gy * nrm * 2.0, 0, 1) ** 0.8      # slopes facing the sun: glowing edges
        top = nrm
        self.puff_h = (hgt / hgt.max()).astype(np.float32)
        self.puff_l = np.clip(0.45 * top + 0.75 * rim - 0.35 * back, 0, 1.3).astype(np.float32)
        self.P = P
        # time grid for the forward travel (integral of speed)
        tg = np.arange(0, TOTAL + 1, 0.05)
        sp = np.array([float(key(t, SPEED)) for t in tg])
        self.tg, self.travel = tg, np.concatenate([[0], np.cumsum(sp[:-1] * 0.05)])
        # towering clouds (billboards): (world x, world z along the travel, size, seed)
        self.towers = [(float(rng.uniform(-60, 60)), float(z), float(rng.uniform(14, 30)), i)
                       for i, z in enumerate(np.arange(80, 3000, 55))]
        self.tower_sprites = [self._tower(s) for s in range(8)]
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
        self.yy = yy
        xs = (np.arange(W, dtype=np.float32) - W / 2) / (0.9 * W)
        self.xs = xs[None, :]
        g = np.random.default_rng(3).random((H // 2, W // 2)).astype(np.float32)
        self.grain = np.asarray(Image.fromarray((ndimage.gaussian_filter(g, 0.7) * 255).astype(np.uint8))
                                .resize((W, H), Image.BILINEAR), np.float32) / 255.0 - 0.5

    def _tower(self, seed):
        n = 256
        r = np.random.default_rng(100 + seed)
        img = np.zeros((n, n), np.float32)
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
        for _ in range(26):
            cx, cy = r.uniform(0.25, 0.75), r.uniform(0.35, 0.95)
            rad = r.uniform(0.08, 0.2) * (1.2 - cy * 0.4)
            img = np.maximum(img, np.clip(1 - ((xx - cx) ** 2 + ((yy - cy) * 1.15) ** 2) / rad ** 2, 0, 1))
        img *= np.clip((yy - 0.15) * 5, 0, 1)
        img = ndimage.gaussian_filter(img, 2.5)
        light = ndimage.gaussian_filter(np.clip(img - np.roll(img, (6, -4), (0, 1)), 0, 1), 2) * 3
        return np.dstack([img, np.clip(light, 0, 1)])

    def travel_at(self, t):
        return float(np.interp(t, self.tg, self.travel))

    def sample(self, A, X, Z, scale):
        N = A.shape[0]
        u = X * scale
        v = Z * scale
        i = np.floor(u).astype(np.int32)
        j = np.floor(v).astype(np.int32)
        fu, fv = u - i, v - j
        i0, j0 = i % N, j % N
        i1, j1 = (i0 + 1) % N, (j0 + 1) % N
        return (A[j0, i0] * (1 - fu) * (1 - fv) + A[j0, i1] * fu * (1 - fv) + A[j1, i0] * (1 - fu) * fv
                + A[j1, i1] * fu * fv)


def camera(t):
    h, pitch, side = (float(v) for v in key(t, CAMK))
    # always moving: a slow sway and rise, plus a small bank toward each downbeat's turn
    side += 0.35 * math.sin(t * 0.21) + 0.15 * math.sin(t * 0.53 + 1)
    h += 0.10 * math.sin(t * 0.37) + 0.06 * R.env_smooth("loudness", t, 1.0, what="camera lift with loudness")
    roll = 0.018 * math.sin(t * 0.29) + 0.012 * math.sin(R.beat_index(t) * math.pi / 4)
    return h, pitch, side, roll


def render_world(Wd, t):
    """Sky, sun, far peaks, the cloud sea and towering clouds; returns (F, horizon_y, cam)."""
    top, hor, sunc, cl, cs = (key(t, [(k[0], k[i]) for k in DAY]) for i in range(1, 6))
    h, pitch, side, roll = camera(t)
    f = 0.9 * W
    hy = H * 0.5 - math.tan(pitch) * f                   # horizon screen row
    F = np.empty((H, W, 3), np.float32)
    yy = np.arange(H, dtype=np.float32)[:, None]
    u = np.clip((hy - yy) / max(hy, 1.0), 0, 1)          # 1 at top, 0 at horizon
    sky = hor + (top - hor) * (u ** 0.7)[..., None]
    F[:] = np.broadcast_to(sky, (H, 1, 3))
    sx, sy = (float(v) for v in key(t, SUN))
    sy = sy * H + (hy - H * 0.47)
    sx = sx * W
    loud = R.env_smooth("loudness", t, 0.8, what="sun swells with the loudness")
    xs = np.arange(W, dtype=np.float32)[None, :]
    d2 = ((xs - sx) ** 2 + ((yy - sy) * 1.6) ** 2) / (W * W)
    glow = np.exp(-d2 / 0.012) * (0.55 + 0.35 * loud) + np.exp(-d2 / 0.0006) * 0.9
    F += (glow[..., None] * sunc) * (1 - F) * 0.9
    # home opens in verse 3: rays break out around the sun, growing with the build, strongest at the peak
    rk = window(t, WISH3 - 2, KINGDOM, LASTLINE + 4, EARTH) * (0.6 + 0.4 * R.build(t, what="rays grow on the build")) \
        + 0.8 * window(t, PEAK - 0.05, PEAK + 0.1, PEAK + 1, PEAK + 6)
    if rk > 0.01:
        ys_, xs_ = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
        ang = np.arctan2(ys_ - sy, xs_ - sx)
        rr = np.sqrt((xs_ - sx) ** 2 + (ys_ - sy) ** 2) / W
        fan = (0.5 + 0.5 * np.cos(ang * 14 + t * 0.05)) ** 8 + 0.5 * (0.5 + 0.5 * np.cos(ang * 6 - t * 0.04)) ** 10
        g = fan * np.exp(-rr / 0.45) * (ys_ < hy) * rk * 0.22
        g = ndimage.uniform_filter(np.repeat(np.repeat(g, 4, 0), 4, 1)[:H, :W], 7)
        F += g[..., None] * sunc * (1 - F)
    # the light of home on the horizon: answers the brass, flares on the lifts
    brass = R.env("brass_mid", t, what="home light glows with the brass")
    hk = (0.25 + 0.5 * brass) * ease(t, WISH1 - 1, WISH1 + 2) + 0.6 * R.hit("impact", t, 0.4, 0.5, what="home light flares")
    if hk > 0.01:
        F += (np.exp(-((xs - sx) ** 2 / (W * 0.25) ** 2 + (yy - hy) ** 2 / (H * 0.03) ** 2))[..., None]
              * rgb("#ffe2a8") * hk * 0.5) * (1 - F)
    # far peaks breaking through the clouds (parallax: they drift slowly with the side motion)
    ridge = hy - H * (0.035 + 0.045 * np.abs(np.sin(np.arange(W) / W * 7.0 + 1.3 + side * 0.02))
                      * (0.5 + 0.5 * np.sin(np.arange(W) / W * 2.3 + 0.4)))
    mask = (yy > ridge[None, :]) & (yy < hy + 2)
    pk = rgb("#9c8aa6") * 0.55 + hor * 0.45
    F = np.where(mask[..., None], F * 0.35 + pk * 0.65, F)
    # the cloud sea
    y0 = int(max(hy + 1, 0))
    if y0 < H:
        v = (np.arange(y0, H, dtype=np.float32)[:, None] - H * 0.5) / f
        x = (xs - W / 2) / f
        cp, sp = math.cos(pitch), math.sin(pitch)
        dy = -v * cp - sp
        dz = -v * sp + cp
        dy = np.minimum(dy, -1e-4)
        tt = h / -dy
        X = side + x * tt
        Z = Wd.travel_at(t) + dz * tt
        dist = tt * np.sqrt(1 + x * x)
        fade = np.exp(-dist / 90.0)
        sc1 = 7.0                                         # texels per world unit for the billows
        ph_ = Wd.sample(Wd.puff_h, X, -Z, sc1)
        pl = Wd.sample(Wd.puff_l, X, -Z, sc1)
        ph2 = Wd.sample(Wd.puff_h, X * 0.31 + 50, -Z * 0.31, sc1)
        pl2 = Wd.sample(Wd.puff_l, X * 0.31 + 50, -Z * 0.31, sc1)
        b = Wd.sample(Wd.big, X, Z, 0.25)
        near = np.exp(-dist / 35.0)
        dens = (ph_ * 0.5 + 0.5) * near + (ph2 * 0.6 + 0.4) * (1 - near) * 0.9 + (b - 0.5) * 0.3
        lit = (pl * near + pl2 * (1 - near) * 0.9 + 0.1) * (0.85 + 0.3 * b)
        strings = R.env_smooth("strings_high", t, 0.5, what="cloud tops shimmer with the strings")
        col = cs + (cl - cs) * lit[..., None]
        col = col * (0.62 + 0.5 * dens[..., None])
        valley = np.clip(0.45 - dens, 0, 1)[..., None] * fade[..., None]
        col = col * (1 - valley * 0.9) + rgb("#6b5a78") * valley * 0.9
        # golden path of light on the clouds toward the sun (the way home)
        pth = np.exp(-((xs - sx) / (W * (0.05 + 0.10 * (1 - np.exp(-dist / 30))))) ** 2) * np.clip(lit, 0, 1)
        col += pth[..., None] * sunc * (0.25 + 0.25 * strings + 0.3 * loud) * (1 - 0.75 * near)[..., None]
        fog = np.exp(-dist / 140.0)[..., None]
        col = col * fog + hor * (1 - fog)
        F[y0:] = col
        # a band of distant cloud mountains on the horizon, sunlit on the sun side (parallax with the drift)
        xs1 = np.arange(W, dtype=np.float32)
        ph = side * 6.0 + t * 1.5
        ridge2 = H * (0.055 + 0.04 * np.sin((xs1 + ph) / W * 9.0) ** 2 + 0.03 * np.sin((xs1 + ph * 1.3) / W * 23.0 + 1)
                      + 0.015 * np.sin((xs1 + ph) / W * 61.0)) * (0.6 + 0.4 * np.sin((xs1 + ph * 0.7) / W * 3.1) ** 2)
        top_y = hy - ridge2
        rows = np.arange(H, dtype=np.float32)[:, None]
        inside = np.clip((rows - top_y[None, :]) / 6.0, 0, 1) * (rows < hy + 3)
        sunside = np.clip(1.0 - np.abs(xs1 - sx) / (W * 0.45), 0, 1)[None, :]
        depth = np.clip((rows - top_y[None, :]) / np.maximum(ridge2[None, :], 1), 0, 1)
        cm = (rgb("#8f8bb0") * 0.6 + hor * 0.4) * (1 - depth[..., None] * 0.25) \
            + sunc * 0.25 * sunside[..., None] * (1 - depth[..., None])
        F[:] = F * (1 - inside[..., None]) + cm * inside[..., None]
    return F, hy, (h, pitch, side, roll, f)


def _over(F, col, a, x0, y0):
    h, w = F.shape[:2]
    a0, b0, a1, b1 = max(y0, 0), max(x0, 0), min(y0 + col.shape[0], h), min(x0 + col.shape[1], w)
    if a0 >= a1 or b0 >= b1:
        return
    al = a[a0 - y0:a1 - y0, b0 - x0:b1 - x0][..., None]
    reg = F[a0:a1, b0:b1]
    reg *= 1 - al
    reg += al * col[a0 - y0:a1 - y0, b0 - x0:b1 - x0]


# --------------------------------------------------------------------------------------------------- the birds
NB = 260


def fib_sphere(n):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    th = math.pi * (1 + 5 ** 0.5) * i
    return np.c_[np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)]


SPH = fib_sphere(NB)
RNG = np.random.default_rng(77)
PH = RNG.random((NB, 4)) * 6.283
JOIN = np.full(NB, 1e9)
LOST = np.zeros(NB, bool)


def setup_birds():
    """When each bird joins the flock (recording seconds), all on the music."""
    JOIN[0], JOIN[1] = -1.0, -1.0
    ub = R.beats_from(UNITE, 16)
    for k in range(2, 10):
        JOIN[k] = ub[(k - 2) * 2]                         # villagers of the sky: one every second beat
    jb = R.beats_from(JOY - 2.0, 40)
    for k in range(10, 46):                               # the lost, found and welcomed
        LOST[k] = True
        JOIN[k] = jb[min((k - 10), len(jb) - 1)]
    lb = R.beats_from(LIFT3, 22)
    for k in range(46, NB):                               # the long lift: everyone who answers the call
        JOIN[k] = lb[min((k - 46) * 22 // (NB - 46), 21)] + 0.19 * ((k - 46) % 3)


def flock_centre(t):
    """Camera-relative centre of the flock (x right, y up, z ahead) and its radius."""
    cx = 0.6 * math.sin(t * 0.13) + 0.3 * math.sin(t * 0.31)
    cy = 0.05 + 0.12 * math.sin(t * 0.17)
    z = 7.0
    r = 0.9 + 2.6 * ease(t, LIFT3, LIFT3 + 10) + 0.7 * ease(t, JOY, JOY + 6)
    r *= 1.0 + 0.25 * R.env_smooth("loudness", t, 0.6)
    return np.array([cx, cy, z]), r


def birds_at(t):
    """Positions (N,3) camera-relative, brightness, colour mix (0 grey/cool .. 1 warm) and visibility."""
    c, r = flock_centre(t)
    bi = R.beat_index(t)
    pos = np.zeros((NB, 3))
    vis = np.zeros(NB)
    warm = np.ones(NB)
    # the murmuration: a breathing cloud whose turns land on downbeats
    turn = 0.0
    for d in R.downs[R.downs <= t]:
        turn += 0.0
    k_down = int(np.searchsorted(R.downs, t, side="right"))   # counts a downbeat on its own frame, like R.bar
    turn = 0.55 * k_down + 0.55 * float(smooth(R.bar(t) * 3.0))
    ca, sa = math.cos(turn), math.sin(turn)
    base = SPH.copy()
    base[:, 0], base[:, 2] = SPH[:, 0] * ca - SPH[:, 2] * sa, SPH[:, 0] * sa + SPH[:, 2] * ca
    wob = 0.25 * np.c_[np.sin(t * 0.7 + PH[:, 0]), np.sin(t * 0.9 + PH[:, 1]), np.sin(t * 0.6 + PH[:, 2])]
    murm = c + (base + wob) * np.array([r * 1.6, r * 0.55, r])
    # the heart (gratitude) and the long line home
    hk = window(t, PRACTICE, PRACTICE + 2.5, GOBACK - 1.0, GOBACK + 1.5)
    if hk > 0:
        s = np.linspace(0, 2 * math.pi, NB, endpoint=False)
        hx = 16 * np.sin(s) ** 3 / 16.0
        hy_ = (13 * np.cos(s) - 5 * np.cos(2 * s) - 2 * np.cos(3 * s) - np.cos(4 * s)) / 16.0
        heart = np.c_[c[0] * 0.3 + hx * 1.5, -0.25 + hy_ * 1.25 + 0.04 * np.sin(s * 9 + t * 3),
                      np.full(NB, 10.0) + 0.3 * np.sin(s * 3 + t)]
        murm = murm * (1 - hk) + heart * hk
    lk = ease(t, GOBACK, GOBACK + 4.0)
    if lk > 0:
        i = np.arange(NB)
        side_ = np.where(i % 2 == 0, -1.0, 1.0)
        rank = i // 2
        go = max(t - (PEAK + 2.0), 0.0) * 1.4 * ease(t, PEAK + 2, HOME)
        line = np.c_[side_ * rank * 0.075 + 0.1 * np.sin(t * 0.5 + rank * 0.2),
                     0.30 + rank * 0.012 + 0.05 * np.sin(rank * 0.5 + t * 1.3),
                     3.5 + rank * 0.05 + go + 0.06 * np.sin(rank * 0.7 + t)]
        murm = murm * (1 - lk) + line * lk
    pos[:] = murm
    for k in range(NB):
        j = JOIN[k]
        if k < 2:
            vis[k] = 1.0
            continue
        if LOST[k]:
            appear = ease(t, V2 + 0.3 * (k - 10), V2 + 3 + 0.3 * (k - 10))
            if t < j:
                # far out among the cloud canyons, drifting away; they turn when called
                a = PH[k, 0]
                lp = np.array([math.cos(a) * 9 + 0.8 * math.sin(t * 0.2 + a), -0.6 + 0.3 * math.sin(a * 3),
                               22 + 10 * math.sin(a * 2) - 0.05 * max(0, t - V2)])
                pos[k] = lp
                vis[k] = appear * 0.8
                warm[k] = 0.0
            else:
                u = ease(t, j, j + 4.0)
                a = PH[k, 0]
                lp = np.array([math.cos(a) * 9 + 0.8 * math.sin(j * 0.2 + a), -0.6 + 0.3 * math.sin(a * 3), 22 + 10 * math.sin(a * 2) - 0.05 * (j - V2)])
                pos[k] = lp * (1 - u) + murm[k] * u
                vis[k] = max(appear * 0.8, u)
                warm[k] = u
        else:
            u = ease(t, j - 1.5, j + 1.0)
            if u <= 0:
                continue
            frm = murm[k] + np.array([(1 if hsh(k) > 0.5 else -1) * (10 + 6 * hsh(k, 3)), -0.5 + hsh(k, 2), 6])
            pos[k] = frm * (1 - u) + murm[k] * u
            vis[k] = u
    # the first two: the lonely one (0) and the one who turns back (1)
    p0, p1 = hero_pos(t, c)
    pos[0], pos[1] = p0, p1
    warm[0] = ease(t, LIFT1, LIFT1 + 3.0)
    vis[1] = ease(t, 16.0, 20.0)
    fade = 1.0 - ease(t, EARTH - 3, EARTH + 2)
    return pos, vis * fade, warm, bi


def hero_pos(t, c):
    # the lone bird: low, a little to the left, struggling against the wind
    x0 = -0.9 + 0.15 * math.sin(t * 0.8)
    y0 = 0.15 + 0.12 * math.sin(t * 1.3) - 0.25 * window(t, CARE - 1, CARE + 1, CARE + 3, CARE + 6)
    z0 = 4.6
    # the helper: far ahead at first, flying away (busy); notices at the refrain, turns back, arrives on the lift
    nt = R.beats_from(WISH1 + 3.0, 1)[0]
    if t < nt:
        x1, y1, z1 = 2.0 - 0.02 * (t - 16), 0.6, 20 + 0.25 * (t - 16)
    else:
        u = ease(t, nt + 1.5, ANSWER1 + 1.0)
        a = np.array([2.0 - 0.02 * (nt - 16), 0.6, 20 + 0.25 * (nt - 16)])
        b = np.array([x0 + 0.7, y0 + 0.15, z0])
        x1, y1, z1 = a * (1 - u) + b * u
    # greeting: the two circle each other once, starting on the lift
    g = ease(t, LIFT1, LIFT1 + 6.0)
    if 0 < g < 1 or (t > LIFT1 and t < CARE):
        m = np.array([(x0 + x1) / 2, (y0 + y1) / 2, z0])
        ang = g * 2 * math.pi
        rr = 0.45
        p0 = m + np.array([-math.cos(ang) * rr, 0.12 * math.sin(ang), -math.sin(ang) * rr * 0.6])
        p1 = m + np.array([math.cos(ang) * rr, -0.12 * math.sin(ang), math.sin(ang) * rr * 0.6])
        return p0, p1
    if t >= CARE:
        # consideration: the helper flies just ahead and above, the tired one rides its wind and rises
        lift = ease(t, CARE + 1.0, CARE + 6.0)
        p0 = np.array([x0, y0 + 0.25 * lift, z0])
        p1 = p0 + np.array([0.35, 0.18, 0.6])
        if t > UNITE + 5:
            u = ease(t, UNITE + 5, V2)
            p0 = p0 * (1 - u) + (c + np.array([-0.3, 0.0, -0.5])) * u
            p1 = p1 * (1 - u) + (c + np.array([0.3, 0.1, -0.4])) * u
        return p0, p1
    return np.array([x0, y0, z0]), np.array([x1, y1, z1])


def project(p, cam):
    h, pitch, side, roll, f = cam
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    z = np.maximum(z, 0.3)
    sx = W / 2 + f * x / z
    sy = H * 0.5 - f * y / z - math.tan(pitch) * f * 0.25
    return sx, sy, f / z


def draw_birds(F, t, cam):
    pos, vis, warm, bi = birds_at(t)
    sx, sy, sc = project(pos, cam)
    order = np.argsort(-pos[:, 2])
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    glide = window(t, HUSH, HUSH + 1.5, V3 + 4, V3 + 7)
    flap_amp = 0.85 * (1 - 0.9 * glide)
    beat = R.beat(t, 0.25, what="wings beat on the beat")
    pts_light = []
    for k in order:
        if vis[k] < 0.02:
            continue
        s = sc[k] * 0.17 * (1.6 if k < 2 else 1.0)
        if s < 0.8:
            pts_light.append((sx[k], sy[k], vis[k], warm[k]))
            continue
        # one downstroke per beat (phase 0 on the beat), a small offset per bird so the flock ripples
        ph = (bi + 0.12 * hsh(k, 5)) % 1.0
        a = flap_amp * math.cos(ph * 2 * math.pi)
        col = np.array([0.74, 0.80, 0.93]) * (1 - warm[k]) + np.array([1.0, 0.95, 0.84]) * warm[k]
        al = int(255 * min(vis[k], 1.0))
        c255 = tuple(int(v * 255) for v in col) + (al,)
        x, y = sx[k], sy[k]
        head = 1.0 if (k == 1 and t < R.beats_from(WISH1 + 3.0, 1)[0]) else -1.0
        for side_ in (-1, 1):
            # a tapered wing: a filled sliver from the shoulder to the tip, bent at the wrist
            sh = (x + side_ * s * 0.08, y)
            mid = (x + side_ * s * 0.55, y - s * 0.32 * a - s * 0.06)
            tip = (x + side_ * s * 1.08, y - s * 0.58 * a + s * 0.10)
            th = s * 0.11
            poly = [sh, (mid[0], mid[1] - th), tip, (mid[0], mid[1] + th * 0.6), (sh[0], y + th)]
            d.polygon(poly, fill=c255)
        d.ellipse([x - s * 0.10, y - s * 0.06, x + s * 0.10, y + s * 0.08], fill=c255)
        d.polygon([(x - s * 0.06, y + s * 0.05), (x + s * 0.06, y + s * 0.05), (x, y + s * 0.30)], fill=c255)
        _ = head
    L = np.asarray(ov, np.float32) / 255.0
    a = L[..., 3:4]
    core = L[..., :3] * a
    glow = ndimage.gaussian_filter(core, (4, 4, 0)) * 1.8 + ndimage.gaussian_filter(core, (14, 14, 0)) * 0.9
    F += (1 - np.clip(F, 0, 1)) * np.clip(glow * (0.8 + 0.4 * beat), 0, 1.5) * rgb("#ffd890") * 0.75
    F *= 1 - a * 0.85
    F += core * 1.1
    for (x, y, v, w_) in pts_light:
        add_light(F, x, y, 2.2, np.array([1.0, 0.92, 0.78]) * w_ + np.array([0.75, 0.8, 0.9]) * (1 - w_), 0.9 * v)
    return sx, sy, sc, vis


_GL = {}


def add_light(F, x, y, r, color, k):
    if k <= 0.003:
        return
    r = max(1, int(round(r)))
    g = _GL.get(r)
    if g is None:
        R_ = 3 * r
        yy, xx = np.mgrid[-R_:R_ + 1, -R_:R_ + 1].astype(np.float32)
        g = np.exp(-(xx * xx + yy * yy) / (2.0 * r * r)).astype(np.float32)
        _GL[r] = g
    R_ = g.shape[0] // 2
    xi, yi = int(round(x)), int(round(y))
    x0, y0 = xi - R_, yi - R_
    h, w = F.shape[:2]
    a0, b0, a1, b1 = max(y0, 0), max(x0, 0), min(y0 + g.shape[0], h), min(x0 + g.shape[1], w)
    if a0 >= a1 or b0 >= b1:
        return
    p = g[a0 - y0:a1 - y0, b0 - x0:b1 - x0][..., None] * (np.asarray(color, np.float32) * k)
    reg = F[a0:a1, b0:b1]
    reg += (1.0 - np.clip(reg, 0, 1)) * np.clip(p, 0, 1)


def trails(F, t, cam):
    """Light the two first birds leave: a coral ring as they greet, a rose ribbon as one carries the other."""
    c, _ = flock_centre(t)
    for (t0, t1, colr, who) in ((LIFT1, 63.0, GREETING, (0, 1)), (CARE, 76.0, CONSIDERATION, (1, 0))):
        k = strike(t, t0, 0.4, 1.2) * (1 - ease(t, t1 - 2, t1)) if t >= t0 else 0.0
        if k <= 0.01:
            continue
        for b in who:
            for m in range(40):
                tp = t - m * 0.05
                if tp < t0:
                    break
                p = hero_pos(tp, flock_centre(tp)[0])[b]
                x, y, s = project(p, cam)
                add_light(F, float(x), float(y), max(1.5, float(s) * 0.02), rgb(colr), 0.5 * k * (1 - m / 40))


# ----------------------------------------------------------------------------------------------------- text
def font(name, px):
    return ImageFont.truetype(os.path.join(FONTS, name), max(int(px), 6))


def text_block(lines, label=None, label_color=None, glow_color=WARM_WHITE, size=92):
    k = H / 1080.0
    size *= k
    f = font("cormorant-garamond-latin-700-italic.ttf", size)
    fl = font("jost-latin-500-normal.ttf", size * 0.34)
    lh = int(size * 1.12)
    widths = [f.getlength(s) for s in lines]
    sp = 0.22 * size * 0.34
    lw = sum(fl.getlength(c) for c in label.upper()) + sp * (len(label) - 1) if label else 0
    bw = int(max(widths + [lw]) + size * 1.2)
    top = int(size * 0.62) if label else int(size * 0.3)
    bh = int(top + lh * len(lines) + size * 0.45)
    ink, lab = Image.new("L", (bw, bh), 0), Image.new("L", (bw, bh), 0)
    d = ImageDraw.Draw(ink)
    for i, s in enumerate(lines):
        d.text(((bw - widths[i]) / 2, top + i * lh), s, font=f, fill=255)
    if label:
        dl = ImageDraw.Draw(lab)
        x = (bw - lw) / 2
        for ch in label.upper():
            dl.text((x, size * 0.08), ch, font=fl, fill=255)
            x += fl.getlength(ch) + sp
    a = np.asarray(ink, np.float32) / 255.0
    al = np.asarray(lab, np.float32) / 255.0
    glow = ndimage.gaussian_filter(a, size * 0.10) * 1.4 + ndimage.gaussian_filter(a, size * 0.30) * 0.9
    col = a[..., None] * rgb(WARM_WHITE) + al[..., None] * rgb(label_color or WARM_WHITE)
    light = glow[..., None] * rgb(glow_color) * 0.42 + ndimage.gaussian_filter(al, size * 0.08)[..., None] * \
        rgb(label_color or glow_color) * 0.5
    wash = np.clip(ndimage.gaussian_filter(np.clip(a + al, 0, 1), size * 0.18) * 3.0, 0, 1)
    return dict(col=col, alpha=np.clip(a + al, 0, 1), light=light, wash=wash, w=bw, h=bh)


def put_text(F, blk, cx, cy, amount, reveal=1.0, boost=1.0):
    if amount <= 0.001:
        return None
    x0, y0 = int(cx * W - blk["w"] / 2), int(cy * H - blk["h"] / 2)
    fx0, fy0, fx1, fy1 = max(x0, 0), max(y0, 0), min(x0 + blk["w"], W), min(y0 + blk["h"], H)
    sl = (slice(fy0 - y0, fy1 - y0), slice(fx0 - x0, fx1 - x0))
    xs = np.arange(blk["w"], dtype=np.float32)[None, :] / blk["w"]
    m = np.clip((reveal * 1.25 - xs) / 0.18, 0, 1)
    m = np.broadcast_to(m, (blk["h"], blk["w"]))[sl] * amount
    reg = F[fy0:fy1, fx0:fx1]
    reg *= (1 - 0.22 * blk["wash"][sl] * m)[..., None]
    reg += blk["light"][sl] * boost * m[..., None] * (1 - np.clip(reg, 0, 1))
    a = blk["alpha"][sl] * m
    reg *= 1 - a[..., None]
    reg += a[..., None] * blk["col"][sl]
    return (fx0, fy0, fx1, fy1)


# the shared bookends (engine/concert_bookends.py via engine/songs/s07_bookends.py), drawn by the engine over black
BK_CARD = (0.8, 3.2, 11.0, 13.2)
BK_CORNER = [(16.0, 24.0), (98.0, 106.0), (150.0, 158.0), (226.0, 232.5)]
BK_WORLD = 234.5


class Bookends:
    def __init__(self):
        os.environ.setdefault("SONG", "s07_bookends")
        os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")
        sys.path.insert(0, os.path.join(ROOT, "engine"))
        import render as ER
        self.R = ER.Renderer(W, H)

    @staticmethod
    def needed(t):
        return t < BK_CARD[3] + 0.2 or t > BK_WORLD - 3.6 or any(a - 0.2 < t < b + 0.2 for a, b in BK_CORNER)

    def frame(self, t):
        buf = self.R.out.frame(t, int(round(t * 60)))
        return np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32) / 255.0


def compose(world, E, t):
    """The title card over a deep dusk version of the world, dissolving into it; the corner logo as light; then the
    world crossfades into the engine's night Earth, emblem and end card."""
    dark = 1.0 - ease(t, BK_CARD[2], BK_CARD[3] + 0.4)
    w = world * (1.0 - 0.82 * dark) + rgb("#0b1530") * 0.82 * dark
    out = 1.0 - (1.0 - w) * (1.0 - E)
    a = ease(t, BK_WORLD - 3.0, BK_WORLD + 0.5)
    return out * (1 - a) + E * a


class Film:
    def __init__(self):
        self.bk = Bookends() if os.environ.get("S07_BOOKENDS") == "1" else None
        self.Wd = World()
        setup_birds()
        ph = lambda lines, lab, col, size: text_block(lines, label=lab, label_color=col, glow_color=col, size=size)  # noqa
        # (block, x, y, in, read from, read to, out): the words when the song sings their meaning
        self.words = [
            (ph(["“How are you?”"], "Greeting", GREETING, 100), 0.5, 0.15, LIFT1, LIFT1 + 1.2, 61.6, 63.0),
            (ph(["“Can I give you a hand", "with anything?”"], "Consideration", CONSIDERATION, 84),
             0.5, 0.17, CARE, CARE + 1.3, 74.6, 76.0),
            (ph(["“It’s okay. I understand.”"], "Inclusiveness", INCLUSIVENESS, 90),
             0.5, 0.15, JOY, JOY + 1.4, 132.4, 134.0),
            (ph(["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"], "Gratitude",
                GRATITUDE, 76), 0.5, 0.15, PRACTICE, PRACTICE + 1.5, 201.5, 203.2),
        ]
        self.text_boxes = []

    def frame(self, t):
        F, hy, cam = render_world(self.Wd, t)
        trails(F, t, cam)
        # the call across the cloud canyons (Mother's wish that the lost return): two rings of light from home
        for tc in (CALL1, CALL2):
            a = t - tc
            if 0 <= a < 3.5:
                sx, sy = (float(v) for v in key(t, SUN))
                rad = (0.02 + 0.22 * a) * W
                k = 0.5 * math.exp(-a / 1.2)
                ys = np.arange(int(hy), H, 2)
                for yv in ys[::1]:
                    pass
                yy, xx = np.ogrid[0:H, 0:W]
                d = np.sqrt(((xx - sx * W) / rad) ** 2 + ((yy - hy) / (rad * 0.12)) ** 2)
                ringm = np.exp(-((d - 1) * 18) ** 2) * k * (yy > hy)
                F += ringm[..., None] * rgb("#ffe6b8") * (1 - np.clip(F, 0, 1))
        sx, sy, sc, vis = draw_birds(F, t, cam)
        self.bird_pts = [(sx[k], sy[k], sc[k] * 0.16) for k in range(NB) if vis[k] > 0.3]
        # key moments strike on their measured frame: a burst of the moment's colour at the first birds
        for (tk, colr) in ((LIFT1, GREETING), (CARE, CONSIDERATION), (LIFT2, "#ffe2a8"), (JOY, INCLUSIVENESS),
                           (PRACTICE, GRATITUDE), (PEAK, "#fff1cf")):
            a = t - tk
            if 0 <= a < 2:
                k = math.exp(-a / 0.3)
                x, y = (float(sx[0]), float(sy[0])) if tk < V2 else (W * 0.5, H * 0.45)
                add_light(F, x, y, (0.04 + 0.06 * a) * W, rgb(colr), 0.8 * k)
                add_light(F, x, y, 0.01 * W, rgb("#fff6e4"), 1.0 * k)
        # the peak: home opens and gold pours across the whole sea of clouds
        fl = window(t, PEAK - 0.05, PEAK + 0.05, PEAK + 0.8, PEAK + 7.0)
        if fl > 0:
            g = np.exp(-((self.Wd.yy - hy / H) / 0.35) ** 2)[..., None]
            F += (1 - np.clip(F, 0, 1)) * fl * 0.45 * g * rgb("#ffd68a")
        self.text_boxes = []
        for (blk, x, y, a0, r0, r1, a1) in self.words:
            if a0 <= t <= a1:
                amt = (1 - ease(t, r1, a1))
                rv = ease(t, a0, r0)
                gb = 1 + 0.4 * R.env("vocals", t, what="the words breathe with the voice") + 1.5 * math.exp(-(t - a0) / 0.3)
                b = put_text(F, blk, x, y, amt, rv, gb)
                if b:
                    self.text_boxes.append(b)
        F *= 1 + 0.035 * self.Wd.grain[..., None]
        # gentle vignette
        h, pitch, side, roll, f = cam
        img = Image.fromarray((np.clip(F, 0, 1) * 255 + 0.5).astype(np.uint8))
        if abs(roll) > 1e-4:
            img = img.rotate(math.degrees(roll), resample=Image.BILINEAR, expand=False,
                             fillcolor=None).crop((0, 0, W, H)) if False else _roll(img, roll)
        if self.bk is not None and self.bk.needed(t):
            out = compose(np.asarray(img, np.float32) / 255.0, self.bk.frame(t), t)
            img = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8))
        elif t < 1.0:
            img = Image.eval(img, lambda v: int(v * (0.06 + 0.94 * t)))
        return np.asarray(img)


def _roll(img, roll):
    """Bank the camera: rotate slightly and scale up so no edge shows."""
    s = abs(math.cos(roll)) + abs(math.sin(roll)) * 16 / 9 + 0.01
    w, h = img.size
    big = img.resize((int(w * s), int(h * s)), Image.BILINEAR).rotate(math.degrees(roll), resample=Image.BILINEAR)
    x0, y0 = (big.size[0] - w) // 2, (big.size[1] - h) // 2
    return big.crop((x0, y0, x0 + w, y0 + h))


CUE_LIST = [
    ("Title card", 0.0), ("The lonely bird", FILL), ("Verse 1", V1), ("Someone turns back", WISH1),
    ("Greeting", LIFT1), ("Consideration", CARE), ("Others join", UNITE), ("Verse 2: the lost", V2),
    ("The call", CALL1), ("Lift 2", LIFT2), ("Inclusiveness", JOY), ("The hush", HUSH), ("Verse 3: dusk", V3),
    ("Home opens", WISH3), ("Long lift: the murmuration", LIFT3), ("Gratitude: the heart", PRACTICE),
    ("The flight home", GOBACK), ("Peak", PEAK), ("The two fly on", LASTLINE), ("The Earth", BK_WORLD),
    ("Music ends: the hold", MUSIC_END),
]


def write_cues(outdir):
    """cues.csv (with the end of the hold) for show software; cues.py for engine/live.py (every start < TOTAL)."""
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "cues.csv"), "w") as f:
        f.write("name,start_seconds,start_timecode_60fps\n")
        for name, t in CUE_LIST + [("End of hold", TOTAL)]:
            fr = int(round(t * 60))
            f.write(f"{name},{t:.4f},{fr // 216000:02d}:{fr // 3600 % 60:02d}:{fr // 60 % 60:02d}:{fr % 60:02d}\n")
    with open(os.path.join(outdir, "cues.py"), "w") as f:
        f.write('"""Song 7 (No bird flies alone): cue markers, recording seconds (automated timing, unverified by ear)."""\n')
        f.write(f"TOTAL = {TOTAL}\nCUES = [\n")
        for name, t in CUE_LIST:
            f.write(f"    ({name!r}, {t}, None),\n")
        f.write("]\n")


def main():
    global R, W, H
    if "--cues" in sys.argv:
        write_cues(sys.argv[sys.argv.index("--cues") + 1])
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", type=int, default=1080)
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--out", default="out/part.mp4")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--crf", type=int, default=16)
    a = ap.parse_args()
    R = React()
    H = a.res
    W = H * 16 // 9
    film = Film()
    if a.stills:
        os.makedirs(a.outdir, exist_ok=True)
        for s in a.stills.split(","):
            t = float(s)
            Image.fromarray(film.frame(t)).save(os.path.join(a.outdir, f"s07flock_{a.res}p_t{t:06.2f}.png"))
            print("still", t, flush=True)
        return
    A, B = a.range
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(a.fps),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf), "-pix_fmt", "yuv420p",
           "-x264-params", "keyint=120:min-keyint=1", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", a.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(A, B):
        ff.stdin.write(film.frame(i / a.fps).tobytes())
        if (i - A) % 120 == 0:
            print("frame", i, flush=True)
    ff.stdin.close()
    sys.exit(ff.wait())


if __name__ == "__main__":
    main()
