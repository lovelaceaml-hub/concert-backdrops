#!/usr/bin/env python3
"""Song 7, May No One Ever Feel Lonely: the full song in the "Windows of welcome" style (ink wash and lantern light).

Anthony, 2026-12-01: "Have them all create the full song video. Make sure that it is synced to the music and make them
at the highest quality." Built on the approved 15 second style test (tools/style_tests/s07_inkwash.py): a quiet
village on a hill above still, mirroring water, painted in blue-grey ink on paper. One small lantern walks the path;
each window lights warm amber as its person is greeted, and a small heart rises in a campaign colour.

The whole film is a pure function of the recording's time (seconds of the catalog recording, unstretched, 246.5 s,
silent from 243.5) plus a calm 15 second hold, never black. Timing comes from the Music sync cloud job (timing.json:
real beats, downbeats, sections) and the measured hits of the song (brass 53.33 and 112.23, timpani 174.70); the
practice words land on the sung lines they answer (line times from the sync job's word timing, kept in Drive only).

  0      intro: the title, dusk falls on the dark village, no window lit (lonely)
  13.68  the arrangement fills in; a small lantern appears at the foot of the path
  25.1   verse 1: the lantern climbs slowly; the lamp at the top glimmers on "Mother's earnest wish" (37.7)
  53.33  first lift (brass): GREETING; windows light one by one on the beat, hearts rise, a peace ring on the water
  65.4   CONSIDERATION, as the line about caring for brothers and sisters is sung; more windows
  83.9   verse 2: silver mist; small lost lights wander far out on the water ("please return")
  112.23 second lift (brass): the lost lights come home across the water, each lighting a house by the shore;
         INCLUSIVENESS as the line about bringing joy home is sung (123.6)
  136.6  the hush: a perfect mirror, the stars, nothing written
  147.18 verse 3: a rose and pearl dawn washes the horizon ("the eternal kingdom"); GRATITUDE (160.4)
  174.7  the long lift (timpani): the lantern climbs again
  191.92 "practice the boundless love": nine lights in the nine campaign colours rise one per beat into an arch
  209.23 the peak: the lantern reaches the lamp, which blazes; every window, hearts in all nine colours
  224    the first wish returns: the title, calm
  243.5  the music ends; the 15 second hold: deep navy night, the village lit, the nine lights, the mirror

Colours: the campaign's exact paint values (engine/p3d/brand.py, engine/p3d/words.py). Typefaces: the project's
Cormorant Garamond and Jost. Everything is drawn by code (numpy, scipy, PIL); nothing traced or copied.

    python tools/s07_full/s07_full.py --res 1080 --stills 10,60,130,200 --outdir out/stills
    python tools/s07_full/s07_full.py --res 2160 --range 0 600 --out out/part0.mp4 --fps 60
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FONTS = os.path.join(ROOT, "fonts")
TIMING = json.load(open(os.path.join(HERE, "timing.json")))
BEATS = np.array(TIMING["beats"])
DOWN = np.array(TIMING["downbeats"])

MUSIC_END = 243.5
HOLD = 15.0
TOTAL = MUSIC_END + HOLD                     # 258.5 s

# measured hits (recording seconds)
FILL, LIFT1, LIFT2, HUSH, VERSE3, LIFT3, PEAK, SETTLE = 13.68, 53.33, 112.23, 136.6, 147.18, 174.7, 209.23, 224.0
# sung line starts that the picture answers (from the sync job's word timing; the words themselves stay in Drive)
L_VERSE1, L_WISH1, L_CARE, L_LOST, L_WISH2, L_JOY, L_KINGDOM, L_PRACTICE, L_HOME, L_LAST = \
    25.10, 37.66, 64.50, 83.90, 95.92, 123.62, 160.36, 191.92, 217.02, 224.5

GREETING, GRATITUDE, APOLOGY, INCLUSIVENESS = "#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A"
CONCESSION, RESPECT, ENCOURAGEMENT, CONSIDERATION, COMPLIMENT = "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"
NINE = [GREETING, GRATITUDE, APOLOGY, INCLUSIVENESS, CONCESSION, RESPECT, ENCOURAGEMENT, CONSIDERATION, COMPLIMENT]
NINE_GLOW = NINE[:5] + ["#97A5FA"] + NINE[6:8] + ["#8C9FEA"]          # the two dark ones glow lighter (words.py)
NINE_LABELS = ["Greeting", "Gratitude", "Apology", "Inclusiveness", "Concession", "Respect", "Encouragement",
               "Consideration", "Compliment"]
GOLD, ORANGE, WARM_WHITE = "#F1C665", "#EF9038", "#FFF4DC"

# resolution: set by configure(); everything below is measured on a 1080 line picture and scaled by K
W = H = WW = WH = 0
K = 1.0
OVER = 1.2                                   # the painting is larger than the picture: room for the camera
SHORE = 0.665


def configure(lines):
    global W, H, WW, WH, K
    H = int(lines)
    W = H * 16 // 9
    K = H / 1080.0
    WW, WH = int(round(W * OVER)), int(round(H * OVER))


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def smooth(u):
    u = np.clip(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def key(t, keys):
    """Eased value between (time, value) keys; values are numbers, arrays or hex colours."""
    ts = [k[0] for k in keys]
    vs = [rgb(k[1]) if isinstance(k[1], str) else np.asarray(k[1], np.float32) for k in keys]
    if t <= ts[0]:
        return vs[0]
    if t >= ts[-1]:
        return vs[-1]
    i = int(np.searchsorted(ts, t, side="right")) - 1
    u = smooth((t - ts[i]) / max(ts[i + 1] - ts[i], 1e-6))
    return vs[i] * (1 - u) + vs[i + 1] * u


def beats_from(t0, n, every=1):
    """n beat times starting at the first beat at or after t0 (every k-th beat)."""
    i = int(np.searchsorted(BEATS, t0 - 0.05))
    return [float(b) for b in BEATS[i:i + n * every:every]]


def downs_from(t0, n):
    i = int(np.searchsorted(DOWN, t0 - 0.05))
    out = []
    for b in DOWN[i:]:
        if not out or b - out[-1] > 1.0:       # the tracker gives a few doubled downbeats
            out.append(float(b))
        if len(out) == n:
            break
    return out


def fbm1(x, seed, octaves=6, base=3.0):
    rng = np.random.default_rng(seed)
    out = np.zeros_like(x, dtype=np.float64)
    amp, tot, f = 1.0, 0.0, base
    for _ in range(octaves):
        n = int(f) + 3
        v = rng.random(n)
        u = x * f
        i = np.floor(u).astype(int)
        fr = u - i
        fr = fr * fr * (3 - 2 * fr)
        out += amp * (v[i] * (1 - fr) + v[i + 1] * fr)
        tot += amp
        amp *= 0.5
        f *= 2.1
    return out / tot


def fbm2(h, w, seed, scales=(6, 12, 24, 48, 96), amps=(1, .5, .25, .14, .08)):
    """2D fractal noise in 0..1. Scales are in cells per picture height, so the look is the same at any size."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    for s, a in zip(scales, amps):
        gw = int(s * w / h) + 2
        g = rng.random((s + 2, gw)).astype(np.float32)
        z = ndimage.zoom(g, ((h + 1) / s, (w + 1) / (gw - 2)), order=3)[:h, :w]
        z = np.pad(z, ((0, max(0, h - z.shape[0])), (0, max(0, w - z.shape[1]))), mode="edge")
        out += a * z
    out -= out.min()
    return out / max(out.max(), 1e-6)


def over(C, color, a):
    a = a[..., None]
    C *= (1.0 - a)
    C += a * color


def screen_add(C, patch, y0, x0):
    """Light a region of C by patch (screen-like, soft for strong light); clipped to C."""
    h, w = patch.shape[:2]
    cy0, cx0 = max(y0, 0), max(x0, 0)
    cy1, cx1 = min(y0 + h, C.shape[0]), min(x0 + w, C.shape[1])
    if cy0 >= cy1 or cx0 >= cx1:
        return
    p = patch[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
    p = p / (1.0 + p * 0.25)
    r = C[cy0:cy1, cx0:cx1]
    r += (1.0 - r) * np.clip(p, 0, 1) + np.clip(p - 1.0, 0, None) * 0.15


def glow_patch(R, sig, color, core=0.0, core_sig=1.0):
    R = max(int(R), 2)
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
    r2 = xx * xx + yy * yy
    g = np.exp(-r2 / (2 * sig * sig))[..., None] * rgb(color)
    if core:
        g = g + core * np.exp(-r2 / (2 * core_sig * core_sig))[..., None] * rgb("#fff3dc")
    return g.astype(np.float32)


# ------------------------------------------------------------------------------------------------ the painting
class Painting:
    def __init__(self):
        yy = (np.arange(WH, dtype=np.float32) / WH)[:, None]
        self.yy = yy
        grain = fbm2(WH, WW, 1, scales=(40, 90, 200), amps=(1, .6, .4))
        fiber = np.random.default_rng(2).random((WH, WW)).astype(np.float32)
        fiber = ndimage.gaussian_filter(fiber, (0.6 * K, 2.2 * K))
        fiber = (fiber - fiber.mean()) / (fiber.std() + 1e-6)
        self.paper = (1.0 + 0.05 * (grain - 0.5) + 0.022 * fiber).astype(np.float32)
        gran = fbm2(WH, WW, 3, scales=(30, 70, 160, 320), amps=(1, .7, .5, .4))
        self.skytex = (0.035 * (fbm2(WH, WW, 4, scales=(4, 8, 16)) - 0.5)).astype(np.float32)

        # the land is painted once as premultiplied colour (self.land) and coverage (self.cov) over a moving sky
        land = np.zeros((WH, WW, 3), np.float32)
        cov = np.zeros((WH, WW), np.float32)
        self.x = np.linspace(0, 1, WW)
        for seed, base_y, amp, col, alpha, fade in [
            (11, 0.50, 0.10, "#7d8798", 0.50, 0.06),
            (12, 0.56, 0.085, "#5e6a7d", 0.66, 0.05),
        ]:
            ridge = base_y - amp * fbm1(self.x, seed, base=4.0) - 0.03 * fbm1(self.x, seed + 50, base=19.0)
            self._wash(land, cov, ridge, col, alpha, fade, gran)
        self.far = (land.copy(), cov.copy())                    # the far ranges catch the dawn (tinted apart)
        land[:] = 0
        cov[:] = 0
        hx = self.x
        hill = SHORE - 0.33 * np.exp(-((hx - 0.70) / 0.19) ** 2) - 0.11 * np.exp(-((hx - 0.86) / 0.13) ** 2) \
            - 0.06 * np.exp(-((hx - 0.55) / 0.10) ** 2) - 0.035 * fbm1(hx, 21, base=7) - 0.012 * fbm1(hx, 23, base=31)
        self.hill = hill
        self._wash(land, cov, hill, "#283141", 0.92, 0.20, gran, edge=1.2, streak=True)
        bank = SHORE - 0.035 * np.exp(-((hx - 0.10) / 0.16) ** 2) - 0.012 * fbm1(hx, 22, base=14)
        self._wash(land, cov, bank, "#2c3442", 0.85, 0.05, gran, edge=0.8)

        self.path = np.array([[0.475, 0.662], [0.545, 0.640], [0.600, 0.612], [0.565, 0.586], [0.545, 0.560],
                              [0.600, 0.535], [0.660, 0.515], [0.630, 0.487], [0.610, 0.460], [0.660, 0.435],
                              [0.705, 0.418], [0.690, 0.392], [0.700, 0.360], [0.712, 0.340]])
        self.path_pts, self.path_s = self._polyline(self.path, 900)
        self._path_stroke(land, cov)
        self.houses = self._houses(land, cov)
        self.lamp = np.array([0.712, 0.318])
        self._lamp_post(land, cov)
        self._pines(land, cov)
        self.near = (land, cov)
        # stars, for the hush and the night
        rng = np.random.default_rng(71)
        n = 900
        sx, sy = rng.random(n), rng.random(n) ** 1.6 * 0.46
        sb = rng.random(n) ** 3
        star = np.zeros((WH, WW), np.float32)
        ix, iy = (sx * (WW - 1)).astype(int), (sy * (WH - 1)).astype(int)
        np.add.at(star, (iy, ix), 0.35 + 1.4 * sb)
        self.stars = ndimage.gaussian_filter(star, 0.7 * K) * (2.0 * K * K)
        # mist
        self.mist = fbm2(WH, WW * 2, 7, scales=(5, 10, 20, 40), amps=(1, .6, .35, .2))
        self.mist_band = (np.exp(-((yy - 0.60) / 0.05) ** 2) * 0.55 + np.exp(-((yy - 0.47) / 0.04) ** 2) * 0.35
                          + np.exp(-((yy - 0.72) / 0.05) ** 2) * 0.35).astype(np.float32)
        # water
        self.sy = int(SHORE * WH)
        d = np.arange(WH - self.sy, dtype=np.float32)
        self.src_row = np.clip(self.sy - 1 - d, 0, WH - 1).astype(np.int32)
        self.amp = ((1.0 + 7.0 * (d / d.max()) ** 1.5) * K).astype(np.float32)
        self.dd = d / K                                         # rows below the shore in 1080 line units
        wl = (d / d.max())[:, None, None]
        self.water = (rgb("#2b3442") * (1 - wl) + rgb("#151b25") * wl).astype(np.float32)
        self.water = np.broadcast_to(self.water, (WH - self.sy, WW, 3)).copy()
        self.water_streak = (fbm2(WH - self.sy, WW, 9, scales=(60, 140), amps=(1, .5)) - 0.5)
        self.reeds = self._reeds()

    # .......................................................................................... painting helpers
    def _wash(self, land, cov, ridge, col, alpha, fade, gran, edge=0.6, streak=False):
        yy = self.yy
        r = ridge[None, :].astype(np.float32)
        below = yy - r
        a = np.where(below > 0, np.exp(-below / max(fade, 1e-3)) * 0.65 + 0.35 * np.exp(-below / (fade * 3.5)), 0.0)
        a = a * (yy < SHORE + 0.002)
        soft = np.clip(below * WH / (1.6 * K) + 0.5, 0, 1)
        wet = np.exp(-np.maximum(below, 0) * WH / (5.0 * K)) * edge * 0.35
        tex = 0.72 + 0.56 * gran
        if streak:
            st = np.random.default_rng(int(ridge[0] * 1e6) % 9999).random((WH // 4, WW // 4)).astype(np.float32)
            st = ndimage.gaussian_filter(st, (1.2 * K, 9.0 * K))
            st = ndimage.rotate(st, -18, reshape=False, mode="reflect")
            st = ndimage.zoom(st, (WH / st.shape[0], WW / st.shape[1]), order=1)[:WH, :WW]
            st = (st - st.mean()) / (st.std() + 1e-6)
            tex = tex * (1.0 + 0.10 * st)
        a = np.clip(np.clip((a + wet) * soft, 0, 1) * alpha * tex, 0, 1).astype(np.float32)
        self._lay(land, cov, rgb(col), a)

    @staticmethod
    def _lay(land, cov, color, a):
        """Premultiplied 'over' of ink colour with alpha a onto the land layer."""
        land *= (1.0 - a)[..., None]
        land += a[..., None] * color
        cov *= (1.0 - a)
        cov += a

    def _polyline(self, pts, n):
        seg = np.diff(pts, axis=0)
        L = np.hypot(seg[:, 0] * WW, seg[:, 1] * WH)
        s = np.concatenate([[0], np.cumsum(L)])
        q = np.linspace(0, s[-1], n)
        xy = np.c_[np.interp(q, s, pts[:, 0]), np.interp(q, s, pts[:, 1])]
        xy = ndimage.gaussian_filter1d(xy, 8, axis=0, mode="nearest")
        return xy, q / s[-1]

    def _mask(self, draw_fn, blur=0.0):
        """An antialiased mask drawn at twice the size by draw_fn(ImageDraw, scale)."""
        img = Image.new("L", (WW * 2, WH * 2), 0)
        draw_fn(ImageDraw.Draw(img), 2.0)
        img = img.resize((WW, WH), Image.LANCZOS)
        if blur:
            img = img.filter(ImageFilter.GaussianBlur(blur * K))
        return np.asarray(img, np.float32) / 255.0

    def _path_stroke(self, land, cov):
        p = self.path_pts

        def fn(d, S):
            for i in range(len(p) - 1):
                wpx = (2.0 + 9.0 * (p[i, 1] - 0.34) / (SHORE - 0.34)) * K
                d.line([(p[i, 0] * WW * S, p[i, 1] * WH * S), (p[i + 1, 0] * WW * S, p[i + 1, 1] * WH * S)],
                       fill=255, width=max(1, int(wpx * S)))
        a = self._mask(fn, blur=0.8)
        dry = np.random.default_rng(31).random((WH, WW)).astype(np.float32)
        dry = ndimage.gaussian_filter(dry, (0.8 * K, 3.0 * K))
        dry = (dry - dry.mean()) / (dry.std() + 1e-6) * 0.08 + 0.5
        a = a * np.clip((dry - 0.35) * 4.0, 0.25, 1.0)
        self._lay(land, cov, rgb("#9ea6b3"), (a * 0.55).astype(np.float32))

    def _houses(self, land, cov):
        # along the path: (share of the path, side, size)
        spec = [(0.035, +1, 1.00), (0.10, -1, 0.95), (0.17, +1, 0.92), (0.245, -1, 0.86), (0.31, +1, 0.82),
                (0.375, -1, 0.78), (0.44, +1, 0.74), (0.505, -1, 0.70), (0.565, +1, 0.66), (0.625, -1, 0.62),
                (0.685, +1, 0.58), (0.745, -1, 0.54), (0.81, +1, 0.50), (0.87, -1, 0.47)]
        # by the water and on the slopes: (x, foot y, size); these light when the lost lights come home
        extra = [(0.400, 0.661, 0.96), (0.442, 0.6625, 0.82), (0.662, 0.657, 0.92), (0.738, 0.628, 0.76),
                 (0.800, 0.652, 0.90), (0.868, 0.616, 0.68), (0.912, 0.656, 0.80), (0.79, 0.545, 0.60),
                 (0.845, 0.575, 0.62), (0.75, 0.465, 0.52)]
        rng = np.random.default_rng(41)
        places = []
        for (s, side, sc) in spec:
            i = int(s * (len(self.path_pts) - 1))
            px, py = self.path_pts[i]
            tx, ty = self.path_pts[min(i + 5, len(self.path_pts) - 1)] - self.path_pts[max(i - 5, 0)]
            nx, ny = -ty * WH, tx * WW
            n = math.hypot(nx, ny) or 1.0
            off = 26.0 * sc * K
            places.append((px * WW + side * nx / n * off * 1.6, py * WH + 4.0 * sc * K, sc, s))
        for (x, y, sc) in extra:
            places.append((x * WW, y * WH, sc, None))
        houses = []
        shapes = []
        for (cx, by, sc, s) in places:
            w = (58 + 16 * rng.random()) * sc * K
            h = (30 + 8 * rng.random()) * sc * K
            rh = (20 + 6 * rng.random()) * sc * K
            shapes.append((cx, by, sc, w, h, rh))
            nwin = 2 if w > 60 * sc * K else 1
            wins = [(cx + (j - (nwin - 1) / 2) * w * 0.42, by - h + h * 0.42, 9.5 * sc * K, 11.0 * sc * K)
                    for j in range(nwin)]
            houses.append(dict(x=cx, y=by, s=s, sc=sc, wins=wins))

        def walls(d, S):
            for (cx, by, sc, w, h, rh) in shapes:
                d.rectangle([(cx - w / 2) * S, (by - h) * S, (cx + w / 2) * S, by * S], fill=255)

        def roofs(d, S):
            for (cx, by, sc, w, h, rh) in shapes:
                x0, x1, y0, ov = cx - w / 2, cx + w / 2, by - h, 9 * sc * K
                uu = np.linspace(0, 1, 24)
                eave = [(x0 - ov + (x1 - x0 + 2 * ov) * u, y0 - 0.6 * sc * K * math.sin(math.pi * u)
                         - 5 * sc * K * (abs(u - 0.5) * 2) ** 3) for u in uu]
                ridge = [(x1 - 6 * sc * K - (x1 - x0 - 12 * sc * K) * u, y0 - rh) for u in uu]
                d.polygon([(a * S, b * S) for a, b in eave + ridge], fill=255)

        def lines(d, S):
            for (cx, by, sc, w, h, rh) in shapes:
                x0, x1, y0, ov = cx - w / 2, cx + w / 2, by - h, 9 * sc * K
                uu = np.linspace(0, 1, 24)
                eave = [(x0 - ov + (x1 - x0 + 2 * ov) * u, y0 - 0.6 * sc * K * math.sin(math.pi * u)
                         - 5 * sc * K * (abs(u - 0.5) * 2) ** 3) for u in uu]
                d.line([(a * S, b * S) for a, b in eave], fill=255, width=max(1, int(3 * sc * K * S)))
                d.line([(x0 * S, y0 * S), (x0 * S, by * S)], fill=160, width=max(1, int(1.6 * sc * K * S)))

        def panes(d, S):
            for hs in houses:
                for (wx, wy, ww_, wh_) in hs["wins"]:
                    d.rectangle([(wx - ww_ / 2) * S, (wy - wh_ / 2) * S, (wx + ww_ / 2) * S, (wy + wh_ / 2) * S],
                                fill=255)
        g = fbm2(WH, WW, 43, scales=(80, 200), amps=(1, .6))
        self._lay(land, cov, rgb("#8a93a1"), (self._mask(walls) * 0.62 * (0.8 + 0.4 * g)).astype(np.float32))
        self._lay(land, cov, rgb("#1c222c"), self._mask(roofs) * 0.92)
        self._lay(land, cov, rgb("#141820"), self._mask(lines) * 0.85)
        self._lay(land, cov, rgb("#2a303b"), self._mask(panes) * 0.9)
        for k, hs in enumerate(houses):
            hs["sprites"] = [self._window_sprite(*wn, seed=100 + 7 * k + j) for j, wn in enumerate(hs["wins"])]
        return houses

    def _window_sprite(self, wx, wy, ww_, wh_, seed):
        R = int(max(ww_, wh_) * 5.5) + 8
        yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
        xx -= wx - round(wx)
        yy -= wy - round(wy)
        pane = (np.clip(ww_ / 2 - np.abs(xx) + 0.5, 0, 1) * np.clip(wh_ / 2 - np.abs(yy) + 0.5, 0, 1))
        r = np.hypot(xx / (ww_ * 0.8), yy / (wh_ * 0.8))
        glow = np.exp(-(r / 1.4) ** 2) * 0.55 + np.exp(-(r / 3.6) ** 2) * 0.20
        ang = np.arctan2(yy, xx)
        ph = np.random.default_rng(seed).random(5) * 6.283
        edge = 4.4 * (1 + 0.16 * sum(np.sin(k * ang + ph[k - 1]) / k for k in range(1, 6)))
        bloom = np.clip((edge - r) / 1.2, 0, 1) ** 1.5 * 0.16
        L = pane[..., None] * rgb("#fff1cf") * 1.1 + glow[..., None] * rgb(GOLD) * 0.9 + bloom[..., None] * rgb(ORANGE)
        return dict(L=L.astype(np.float32), x=int(round(wx)), y=int(round(wy)), R=R)

    def _lamp_post(self, land, cov):
        x, y = self.lamp[0] * WW, self.lamp[1] * WH

        def fn(d, S):
            k = K * S
            d.line([(x * S, y * S + 6 * k), (x * S, y * S + 46 * k)], fill=255, width=max(1, int(2.5 * k)))
            d.line([(x * S - 9 * k, y * S - 2 * k), (x * S + 9 * k, y * S - 2 * k)], fill=255, width=max(1, int(2 * k)))
            d.polygon([(x * S - 7 * k, y * S - 2 * k), (x * S + 7 * k, y * S - 2 * k), (x * S + 5 * k, y * S + 8 * k),
                       (x * S - 5 * k, y * S + 8 * k)], outline=255, fill=90)
        self._lay(land, cov, rgb("#161b24"), self._mask(fn) * 0.9)

    def _pines(self, land, cov):
        rng = np.random.default_rng(51)
        trees = []
        for _ in range(26):
            x = 0.55 + 0.42 * rng.random()
            ry = float(np.interp(x, self.x, self.hill))
            hgt = (16 + 22 * rng.random()) * (1.2 - ry) * K
            if ry <= 0.52:
                trees.append((x * WW, ry * WH + 3 * K, hgt))

        def fn(d, S):
            for (X, Y, hgt) in trees:
                d.line([(X * S, Y * S), (X * S, (Y - hgt) * S)], fill=255, width=max(1, int(1.5 * K * S)))
                for k in range(6):
                    yk = Y - hgt * (0.25 + 0.13 * k)
                    wk = hgt * (0.36 - 0.05 * k)
                    d.line([((X - wk) * S, (yk + 2 * K) * S), (X * S, (yk - 3 * K) * S),
                            ((X + wk) * S, (yk + 2 * K) * S)], fill=255, width=max(1, int(2 * K * S)))
        self._lay(land, cov, rgb("#252c38"), self._mask(fn, blur=0.6) * 0.8)

    def _reeds(self):
        rng = np.random.default_rng(61)
        strokes = []
        for _ in range(34):
            x0 = (0.16 * rng.random() ** 1.3) * WW
            y0 = WH * 1.01
            hgt = (0.14 + 0.22 * rng.random()) * WH
            bend = (rng.random() - 0.3) * 0.25 * hgt
            pts = [((x0 + bend * u * u), (y0 - hgt * u)) for u in np.linspace(0, 1, 18)]
            strokes.append((pts, 2 + 5 * rng.random()))

        def fn(d, S):
            for pts, wdt in strokes:
                for i in range(len(pts) - 1):
                    d.line([(pts[i][0] * S, pts[i][1] * S), (pts[i + 1][0] * S, pts[i + 1][1] * S)],
                           fill=255, width=max(1, int(wdt * K * (1 - i / len(pts)) * S)))
        return (self._mask(fn, blur=0.7) * 0.88).astype(np.float32)


# -------------------------------------------------------------------------------------------------- the story
class Story:
    """When everything happens, all on the measured music."""

    def __init__(self, P):
        self.P = P
        nh = len(P.houses)
        self.t_light = np.full(nh, 1e9)
        self.heart = [GOLD] * nh
        path_ids = [i for i, h in enumerate(P.houses) if h["s"] is not None]          # 14, bottom to top
        extra = [i for i, h in enumerate(P.houses) if h["s"] is None]                 # 10
        # first lift: Greeting. The first window on the brass hit, then one a beat
        g = [LIFT1] + beats_from(LIFT1 + 0.8, 7)
        for i, t in zip(path_ids[:8], g):
            self.t_light[i], self.heart[i] = t, GREETING
        # Consideration: the line about caring for brothers and sisters, every second beat
        c = beats_from(L_CARE + 0.9, 3, every=2)
        for i, t in zip(path_ids[8:11], c):
            self.t_light[i], self.heart[i] = t, CONSIDERATION
        # the second lift: the lost lights come home, one house by the water per downbeat
        self.lost_home = downs_from(LIFT2 + 2.5, 7)
        self.lost_targets = extra[:7]
        for i, t in zip(self.lost_targets, self.lost_home):
            self.t_light[i], self.heart[i] = t, INCLUSIVENESS
        # the long lift: the lantern climbs again past the last houses
        d3 = downs_from(LIFT3 + 1.5, 6)
        rest = path_ids[11:] + extra[7:]
        for i, t, col in zip(rest, d3, [GOLD, ORANGE, GOLD, GREETING, CONSIDERATION, GOLD]):
            self.t_light[i], self.heart[i] = t, col
        # the walker: where it is on the path (share), by time
        ws = [(FILL - 0.5, 0.0)]
        ws += [(LIFT1 - 2.5, 0.025)]
        for i in path_ids[:11]:
            ws.append((self.t_light[i], P.houses[i]["s"]))
        ws.append((self.t_light[path_ids[10]] + 4.0, P.houses[path_ids[10]]["s"] + 0.02))
        ws.append((LIFT3, P.houses[path_ids[10]]["s"] + 0.02))
        for i in path_ids[11:]:
            ws.append((self.t_light[i], P.houses[i]["s"]))
        ws.append((PEAK, 0.985))
        self.walk_t = np.array([w[0] for w in ws])
        self.walk_s = np.array([w[1] for w in ws])
        # the nine lights of the practice: one a beat from the sung line
        self.nine_t = beats_from(L_PRACTICE, 9)
        lx = P.lamp[0]
        self.nine_to = [(lx - 0.20 + 0.05 * k, 0.15 - 0.045 * math.sin(math.pi * k / 8.0)) for k in range(9)]
        self.nine_from = [(P.houses[path_ids[min(k + 3, 13)]]["x"] / WW, P.houses[path_ids[min(k + 3, 13)]]["y"] / WH - 0.03)
                          for k in range(9)]
        # peace rings on the water (time, x, strength)
        self.rings = [(62.16, 0.52, 0.8), (74.52, 0.50, 0.8), (HUSH + 0.4, 0.55, 0.5), (PEAK, 0.66, 1.2),
                      (SETTLE + 0.6, 0.55, 0.6)]
        # the peak: hearts from every window in the nine colours
        self.peak_hearts = []
        rng = np.random.default_rng(81)
        for j in range(60):
            self.peak_hearts.append((PEAK + 0.3 + j * 0.22 + 0.1 * rng.random(), int(rng.integers(nh)), NINE[j % 9]))

    def walker(self, t):
        s = float(np.interp(t, self.walk_t, self.walk_s))
        i = int(round(s * (len(self.P.path_pts) - 1)))
        return self.P.path_pts[i]

    def walker_k(self, t):
        return float(smooth((t - (FILL - 0.5)) / 2.0) * (1.0 - smooth((t - PEAK) / 1.2)))


# --------------------------------------------------------------------------------------------- the look by time
SKY = [  # (time, top, middle, horizon)
    (0.0, "#151b28", "#353f55", "#8f807c"), (FILL, "#1a2130", "#414c63", "#a3918b"),
    (L_VERSE1, "#1a2232", "#3e4a62", "#9c8c8a"), (LIFT1, "#1c2333", "#454f66", "#b3968a"),
    (78.0, "#1a2232", "#424c62", "#a08f8a"), (L_LOST, "#1b2433", "#4a5568", "#8e98a6"),
    (LIFT2, "#1d2536", "#4b5568", "#a8958e"), (HUSH - 1.0, "#1b2232", "#3e475c", "#857d80"),
    (HUSH + 2.0, "#0f1522", "#253048", "#4f5a72"), (VERSE3 - 1.0, "#10172a", "#29334d", "#5a6078"),
    (L_KINGDOM, "#1f2a44", "#5b5a7c", "#e0b0a0"), (LIFT3, "#222b42", "#5c5670", "#e9b98a"),
    (PEAK, "#262d42", "#655a6e", "#f1c98f"), (SETTLE, "#1f2638", "#4a4c62", "#c79f8a"),
    (236.0, "#141a2a", "#2a3348", "#6a6670"), (MUSIC_END + 2.0, "#0e1424", "#1e2840", "#3c4660"),
]
TINT = [(0.0, (0.92, 0.93, 0.97)), (FILL, (1.0, 1.0, 1.0)), (L_LOST, (0.97, 0.99, 1.03)), (HUSH + 2.0, (0.80, 0.84, 0.93)),
        (VERSE3, (0.85, 0.87, 0.95)), (L_KINGDOM, (1.05, 1.0, 1.0)), (PEAK, (1.12, 1.04, 0.96)), (SETTLE, (1.0, 0.98, 0.98)),
        (MUSIC_END + 2.0, (0.80, 0.83, 0.92))]
FAR_TINT = [(0.0, (1.0, 1.0, 1.0)), (VERSE3, (1.0, 1.0, 1.0)), (L_KINGDOM, (1.25, 1.08, 1.05)), (PEAK, (1.30, 1.15, 1.0)),
            (SETTLE + 6, (1.0, 1.0, 1.0))]
WARM = [(0.0, 0.10), (FILL, 0.16), (L_LOST, 0.06), (HUSH, 0.0), (L_KINGDOM, 0.30), (PEAK, 0.40), (236.0, 0.10),
        (MUSIC_END + 2.0, 0.03)]
MIST = [(0.0, 0.42), (L_LOST - 2, 0.42), (L_LOST + 4, 0.70), (LIFT2, 0.55), (HUSH, 0.12), (VERSE3 + 6, 0.35),
        (LIFT3, 0.30), (PEAK, 0.22), (SETTLE, 0.35), (MUSIC_END + 2.0, 0.30)]
STARS = [(0.0, 0.0), (HUSH - 1.0, 0.0), (HUSH + 2.5, 1.0), (VERSE3 + 1.0, 0.9), (L_KINGDOM, 0.15), (SETTLE + 4, 0.15),
         (MUSIC_END, 0.8)]
LAMP = [(0.0, 0.0), (L_WISH1, 0.0), (L_WISH1 + 1.5, 0.18), (L_WISH2, 0.18), (L_WISH2 + 1.5, 0.32), (HUSH, 0.30),
        (L_KINGDOM, 0.50), (LIFT3, 0.65), (PEAK - 0.05, 0.70), (PEAK + 0.4, 1.55), (PEAK + 4.0, 1.10),
        (MUSIC_END, 1.0), (TOTAL, 0.95)]
RIPPLE = [(0.0, 1.0), (HUSH - 0.5, 1.0), (HUSH + 1.5, 0.15), (VERSE3, 0.15), (VERSE3 + 4, 1.0), (MUSIC_END, 1.0),
          (MUSIC_END + 4, 0.6)]
# the camera: centre (x, y) and the share of the painting's width it sees
CAM = [(0.0, (0.47, 0.52, 0.98)), (FILL, (0.49, 0.52, 0.96)), (L_VERSE1, (0.53, 0.52, 0.92)),
       (LIFT1 - 1.0, (0.57, 0.51, 0.84)), (78.0, (0.57, 0.52, 0.86)), (L_LOST + 4, (0.44, 0.56, 0.92)),
       (LIFT2 + 2.0, (0.46, 0.55, 0.92)), (HUSH, (0.50, 0.53, 0.96)), (VERSE3, (0.50, 0.53, 0.96)),
       (L_KINGDOM, (0.52, 0.48, 0.94)), (LIFT3, (0.58, 0.47, 0.88)), (L_PRACTICE, (0.60, 0.44, 0.90)),
       (PEAK, (0.62, 0.45, 0.86)), (SETTLE, (0.46, 0.50, 0.92)), (MUSIC_END - 4.0, (0.47, 0.51, 0.94)),
       (TOTAL, (0.48, 0.51, 0.95))]


def heart_sprite(size, color):
    S = 4
    n = max(int(size), 6) * S
    img = Image.new("L", (n, n), 0)
    tt = np.linspace(0, 2 * np.pi, 200)
    hx = 16 * np.sin(tt) ** 3
    hy = 13 * np.cos(tt) - 5 * np.cos(2 * tt) - 2 * np.cos(3 * tt) - np.cos(4 * tt)
    ImageDraw.Draw(img).polygon([(n / 2 + x * n / 38, n / 2 - y * n / 38 - n * 0.04) for x, y in zip(hx, hy)], fill=255)
    a = np.asarray(img.resize((n // S, n // S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.4 * K)), np.float32) / 255
    return a, rgb(color)


# ------------------------------------------------------------------------------------------------------ text
def font(name, px):
    return ImageFont.truetype(os.path.join(FONTS, name), max(int(px), 6))


def text_block(lines, label=None, label_color=None, glow_color=WARM_WHITE, size=92, align="center", title=False,
               label_only=False):
    size = size * K
    f = font("cormorant-garamond-latin-700-normal.ttf" if title else "cormorant-garamond-latin-700-italic.ttf", size)
    fl = font("jost-latin-500-normal.ttf", size * 0.34) if label else None
    lh = int(size * 1.12)
    widths = [f.getlength(l) for l in lines]
    sp = 0.22 * size * 0.34
    lw = sum(fl.getlength(c) for c in label.upper()) + sp * (len(label) - 1) if label else 0
    bw = int(max(widths + [lw]) + size * 1.2)
    top = int(size * 0.62) if label else int(size * 0.3)
    bh = int(top + lh * len(lines) + size * 0.45) if lines else int(size * 0.9)
    ink = Image.new("L", (bw, bh), 0)
    lab = Image.new("L", (bw, bh), 0)
    d = ImageDraw.Draw(ink)
    for i, l in enumerate(lines):
        x = (bw - widths[i]) / 2 if align == "center" else size * 0.6
        d.text((x, top + i * lh), l, font=f, fill=255)
    if label:
        dl = ImageDraw.Draw(lab)
        x = (bw - lw) / 2 if align == "center" else size * 0.6
        for c in label.upper():
            dl.text((x, size * 0.08), c, font=fl, fill=255)
            x += fl.getlength(c) + sp
    a = np.asarray(ink, np.float32) / 255.0
    al = np.asarray(lab, np.float32) / 255.0
    glow = ndimage.gaussian_filter(a, size * 0.10) * 1.4 + ndimage.gaussian_filter(a, size * 0.30) * 0.9
    glow_l = ndimage.gaussian_filter(al, size * 0.08) * 1.2
    col = a[..., None] * rgb(WARM_WHITE) + al[..., None] * rgb(label_color or WARM_WHITE)
    light = glow[..., None] * rgb(glow_color) * 0.42 + glow_l[..., None] * rgb(label_color or glow_color) * 0.45
    alpha = np.clip(a + al, 0, 1)
    return dict(col=col.astype(np.float32), alpha=alpha.astype(np.float32), light=light.astype(np.float32), w=bw, h=bh)


def put_text(F, blk, cx, cy, amount, reveal=1.0, seed=0):
    if amount <= 0.001:
        return
    x0, y0 = int(cx * W - blk["w"] / 2), int(cy * H - blk["h"] / 2)
    h, w = blk["h"], blk["w"]
    fx0, fy0, fx1, fy1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if fx0 >= fx1 or fy0 >= fy1:
        return
    sl = (slice(fy0 - y0, fy1 - y0), slice(fx0 - x0, fx1 - x0))
    if reveal < 1.0:
        xs = np.arange(w, dtype=np.float32)[None, :] / w
        ys = np.arange(h, dtype=np.float32)[:, None] / h
        wob = 0.03 * np.sin(ys * 19 + seed) + 0.02 * np.sin(ys * 47 + 2 * seed)
        m = np.clip((reveal * 1.25 - xs + wob) / 0.18, 0, 1).astype(np.float32)[sl]
    else:
        m = 1.0
    a = blk["alpha"][sl] * m * amount
    region = F[fy0:fy1, fx0:fx1]
    lm = (m * amount) if np.ndim(m) else np.full(a.shape, amount, np.float32)
    region += blk["light"][sl] * lm[..., None] * (1.0 - region)
    region *= (1.0 - a[..., None])
    region += a[..., None] * blk["col"][sl]


# words: (block, centre x, centre y, t_in, t_read0, t_read1, t_out)
def phrase_alpha(t, t_in, t_read0, t_read1, t_out):
    if t < t_in or t > t_out:
        return 0.0, 0.0
    return float(1.0 - smooth((t - t_read1) / (t_out - t_read1))), float(smooth((t - t_in) / (t_read0 - t_in)))


# ----------------------------------------------------------------------------------------------------- frames
class Film:
    def __init__(self):
        self.P = Painting()
        self.S = Story(self.P)
        self.lamp_glow = glow_patch(170 * K, 46 * K, ORANGE, core=1.6, core_sig=3.5 * K)
        self.lamp_wide = glow_patch(520 * K, 190 * K, GOLD)
        self.walker_glow = glow_patch(70 * K, 13.0 * K, GOLD, core=2.2, core_sig=2.6 * K)
        self.lost_glow = glow_patch(64 * K, 11.0 * K, "#dfe4ff", core=1.6, core_sig=2.4 * K)
        self.nine_glow = [glow_patch(90 * K, 20 * K, c, core=1.8, core_sig=3.2 * K) for c in NINE_GLOW]
        self.hearts = {c: heart_sprite(32 * K, c) for c in set(NINE + [GOLD, ORANGE])}
        self.title_big = text_block(["May No One Ever Feel Lonely"], size=100, title=True)
        self.tag_big = text_block(["The Words of Mother’s Love That Bring Peace"], size=50)
        self.title = text_block(["May No One Ever Feel Lonely"], size=50, title=True, align="left")
        self.tag = text_block(["The Words of Mother’s Love That Bring Peace"], size=30, align="left")
        ph = lambda lines, lab, col, size: text_block(lines, label=lab, label_color=col, glow_color=col, size=size)  # noqa
        self.words = [
            (ph(["“How are you?”"], "Greeting", GREETING, 104), 0.30, 0.30, LIFT1, LIFT1 + 1.3, 61.4, 62.9),
            (ph(["“Can I give you a hand", "with anything?”"], "Consideration", CONSIDERATION, 86),
             0.30, 0.31, 65.3, 66.8, 73.4, 74.9),
            (ph(["“It’s okay. I understand.”"], "Inclusiveness", INCLUSIVENESS, 92),
             0.32, 0.28, L_JOY, L_JOY + 1.4, 132.6, 134.2),
            (ph(["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"], "Gratitude",
                GRATITUDE, 78), 0.33, 0.29, L_KINGDOM, L_KINGDOM + 1.5, 169.4, 171.2),
        ]
        self.wml = text_block(["The Words of Mother\u2019s Love"], size=64, glow_color=GOLD)
        self.nine_labels = [text_block([], label=lab, label_color=c, glow_color=c, size=72)
                            for lab, c in zip(NINE_LABELS, NINE_GLOW)]

    # ................................................................................................ helpers
    def cam(self, t):
        cx, cy, z = key(t, CAM)
        cx = float(np.clip(cx, z / 2, 1 - z / 2))
        cy = float(np.clip(cy, z / 2, 1 - z / 2))
        return cx, cy, float(z)

    def to_screen(self, t, x, y):
        cx, cy, z = self.cam(t)
        return (x - (cx - z / 2)) / z, (y - (cy - z / 2)) / z

    def heart(self, C, color, x, y, k):
        ha, hc = self.hearts[color]
        s = ha.shape[0]
        y0, x0 = int(y) - s // 2, int(x) - s // 2
        if 0 <= y0 and y0 + s < WH and 0 <= x0 and x0 + s < WW:
            reg = C[y0:y0 + s, x0:x0 + s]
            al = (ha * k)[..., None]
            reg *= 1 - al
            reg += al * hc
            reg += (1 - reg) * al * hc * 0.25

    # ................................................................................................ painting
    def painting_at(self, t):
        P, S = self.P, self.S
        top, mid, low = key(t, [(k[0], k[1]) for k in SKY]), key(t, [(k[0], k[2]) for k in SKY]), \
            key(t, [(k[0], k[3]) for k in SKY])
        u = np.clip(P.yy / 0.60, 0, 1)[..., None]
        sky = np.where(u < 0.55, top + (mid - top) * smooth(u / 0.55), mid + (low - mid) * smooth((u - 0.55) / 0.45))
        C = np.empty((WH, WW, 3), np.float32)
        C[:] = sky
        C += P.skytex[..., None] * (1.0 - u)
        warm = float(key(t, WARM))
        if warm > 0.001:
            r0, r1 = int(0.40 * WH), int(0.70 * WH)
            xx = np.linspace(0, 1, WW, dtype=np.float32)[None, :]
            yy = P.yy[r0:r1]
            wg = np.exp(-(((xx - 0.30) / 0.35) ** 2 + ((yy - 0.58) / 0.12) ** 2)) * warm
            C[r0:r1] += wg[..., None] * (rgb("#e2a57e") - C[r0:r1])
        st = float(key(t, STARS))
        if st > 0.01:
            r1 = int(0.5 * WH)
            tw = 0.85 + 0.15 * math.sin(t * 1.3)
            C[:r1] += (P.stars[:r1] * st * tw)[..., None] * rgb("#f4efe2") * (1.0 - C[:r1])
        # land over the sky
        fl, fc = P.far
        C *= (1.0 - fc)[..., None]
        C += fl * key(t, FAR_TINT)
        nl, nc = P.near
        C *= (1.0 - nc)[..., None]
        C += nl * key(t, TINT)
        # mist
        mk = float(key(t, MIST))
        off = t * 9.0 * K
        i0 = int(off) % WW
        fr = off - int(off)
        m = P.mist[:, i0:i0 + WW] * (1 - fr) + P.mist[:, i0 + 1:i0 + 1 + WW] * fr
        ma = np.clip((m - 0.35) * 1.6, 0, 1) * P.mist_band * mk
        over(C, rgb("#9aa3b1"), ma.astype(np.float32))
        # windows
        for i, hs in enumerate(P.houses):
            a = t - S.t_light[i]
            if a < 0:
                continue
            kon = float(smooth(a / 0.45) * (1.0 + 0.35 * math.exp(-a * 2.2)) * (0.94 + 0.06 * math.sin(t * 1.7 + i)))
            for sp in hs["sprites"]:
                screen_add(C, sp["L"] * kon, sp["y"] - sp["R"], sp["x"] - sp["R"])
        # the walker
        wk = S.walker_k(t)
        if wk > 0.001:
            wx, wy = S.walker(t)
            R = self.walker_glow.shape[0] // 2
            screen_add(C, self.walker_glow * (1.25 * wk), int(wy * WH - 6 * K) - R, int(wx * WW) - R)
        # the lamp at the top
        lk = float(key(t, LAMP))
        lx, ly = int(P.lamp[0] * WW), int(P.lamp[1] * WH + 3 * K)
        if lk > 0.001:
            R = self.lamp_glow.shape[0] // 2
            screen_add(C, self.lamp_glow * (lk * (1.0 + 0.04 * math.sin(t * 2.1))), ly - R, lx - R)
            if lk > 0.4:
                R2 = self.lamp_wide.shape[0] // 2
                screen_add(C, self.lamp_wide * (0.42 * smooth((lk - 0.4) / 0.6)), ly + int(40 * K) - R2, lx - R2)
        # the nine lights of the practice
        for k in range(9):
            a = t - S.nine_t[k]
            if a < 0:
                continue
            u = float(smooth(a / 2.2))
            (x0, y0), (x1, y1) = S.nine_from[k], S.nine_to[k]
            x = x0 + (x1 - x0) * u + 0.004 * math.sin(t * 0.7 + k)
            y = y0 + (y1 - y0) * u - 0.04 * math.sin(math.pi * u) + 0.003 * math.sin(t * 0.9 + 1.3 * k)
            kk = float(smooth(a / 0.5)) * (0.9 + 0.1 * math.sin(t * 1.1 + k))
            if t > MUSIC_END:
                kk *= 0.85
            R = self.nine_glow[k].shape[0] // 2
            screen_add(C, self.nine_glow[k] * kk, int(y * WH) - R, int(x * WW) - R)
        # hearts: one rises from each window as it lights; many at the peak
        for i, hs in enumerate(P.houses):
            a = t - S.t_light[i] - 0.25
            if 0 < a < 3.2:
                self.heart(C, S.heart[i], hs["wins"][0][0] + 6 * K * math.sin(a * 2.0 + i), hs["wins"][0][1] - (22 + 34 * a) * K,
                           float(smooth(a / 0.4) * (1 - smooth((a - 2.0) / 1.2)) * 0.95))
        for (th, hi, col) in S.peak_hearts:
            a = t - th
            if 0 < a < 3.6:
                hs = P.houses[hi]
                self.heart(C, col, hs["wins"][0][0] + 8 * K * math.sin(a * 1.8 + hi), hs["wins"][0][1] - (22 + 40 * a) * K,
                           float(smooth(a / 0.4) * (1 - smooth((a - 2.4) / 1.2)) * 0.9))
        # the water: a still mirror, lights stretched into streaks, rings of peace
        sy = P.sy
        rp = float(key(t, RIPPLE))
        ph = np.sin(P.dd * 0.21 - t * 1.3) * 0.6 + np.sin(P.dd * 0.057 + t * 0.7) * 0.4
        sh = (P.amp * ph * rp).astype(np.float32)
        xi = np.clip(np.arange(WW, dtype=np.float32)[None, :] + sh[:, None], 0, WW - 1).astype(np.int32)
        refl = C[P.src_row[:, None], xi]
        bright = np.clip(refl - 0.42, 0, None)
        bright = ndimage.uniform_filter1d(bright, max(3, int(21 * K)), axis=0)
        kref = 0.55 * np.exp(-P.dd / 900.0)[:, None, None]
        water = P.water * (1 - kref) + refl * kref + bright * 0.9 * (1.0 + 0.6 * P.water_streak[..., None])
        for (tr, xr, sr) in S.rings:
            a = t - tr
            if 0 < a < 6.0:
                rad = (0.02 + 0.09 * a) * WW
                yc = (SHORE + 0.03) * WH - sy
                ys = np.arange(WH - sy, dtype=np.float32)[:, None]
                xs = np.arange(WW, dtype=np.float32)[None, :]
                r0, r1 = int(max(0, yc - rad * 0.22 - 4 * K)), int(min(WH - sy, yc + rad * 0.22 + 4 * K))
                c0, c1 = int(max(0, xr * WW - rad - 4 * K)), int(min(WW, xr * WW + rad + 4 * K))
                if r1 > r0 and c1 > c0:
                    d = np.hypot((xs[:, c0:c1] - xr * WW) / rad, (ys[r0:r1] - yc) / (rad * 0.22))
                    ring = np.exp(-((d - 1.0) * rad / (2.5 * K)) ** 2) * sr * 0.35 * (1 - smooth((a - 2.0) / 4.0))
                    water[r0:r1, c0:c1] += ring[..., None] * rgb(GOLD) * (1 - water[r0:r1, c0:c1])
        C[sy:] = water
        e0, e1 = max(sy - int(K), 0), sy + max(int(K), 1)
        C[e0:e1] = C[e0:e1] * 0.85 + rgb("#c8ccd2") * 0.15
        # the lost lights: wandering on the water in verse 2, coming home on the second lift
        if L_LOST - 1 < t < LIFT2 + 30:
            for j, hi in enumerate(S.lost_targets):
                ph = 1.7 * j
                wx = 0.08 + 0.05 * j + 0.03 * math.sin(t * 0.13 + ph)
                wy = 0.76 + 0.025 * (j % 3) + 0.012 * math.sin(t * 0.21 + ph * 1.3)
                tgt = (P.houses[hi]["x"] / WW, SHORE + 0.008)
                ta = S.lost_home[j]
                u = float(smooth((t - (ta - 7.0)) / 7.0)) if t > LIFT2 else 0.0
                x, y = wx + (tgt[0] - wx) * u, wy + (tgt[1] - wy) * u
                kk = float(smooth((t - L_LOST - 0.6 * j) / 3.0)) * (1.0 - float(smooth((t - ta) / 0.8)))
                if kk > 0.001:
                    R = self.lost_glow.shape[0] // 2
                    g = self.lost_glow * (1.3 * kk * (0.85 + 0.15 * math.sin(t * 2.3 + ph)))
                    screen_add(C, g, int(y * WH) - R, int(x * WW) - R)
                    screen_add(C, g[::2] * 0.35, int(y * WH) + int(4 * K), int(x * WW) - R)
        over(C, rgb("#11151c"), P.reeds)
        C *= P.paper[..., None]
        return np.clip(C, 0, 1)

    def frame(self, t):
        C = self.painting_at(t)
        cx, cy, z = self.cam(t)
        vw, vh = WW * z, WH * z
        img = Image.fromarray((C * 255.0 + 0.5).astype(np.uint8))
        img = img.transform((W, H), Image.EXTENT, (cx * WW - vw / 2, cy * WH - vh / 2, cx * WW + vw / 2, cy * WH + vh / 2),
                            resample=Image.BICUBIC)
        F = np.asarray(img, np.float32) / 255.0
        F = F.copy()
        # the title: large at the start and when the first wish returns, small in the corner in between
        big = float(smooth((t - 0.8) / 1.8) * (1 - smooth((t - 9.6) / 1.6))) + \
            float(smooth((t - L_LAST) / 2.0) * (1 - smooth((t - 237.0) / 2.5)))
        if big > 0.001:
            rv = float(smooth((t - 0.8) / 2.2)) if t < 50 else float(smooth((t - L_LAST) / 2.4))
            put_text(F, self.title_big, 0.385, 0.245, big, reveal=rv, seed=3)
            put_text(F, self.tag_big, 0.385, 0.32, big * 0.95, reveal=rv, seed=4)
        corner = float(smooth((t - 10.5) / 2.0)) * (1 - float(smooth((t - (L_LAST - 1.5)) / 1.5))) + \
            float(smooth((t - 237.5) / 2.5))
        corner *= 0.82
        if corner > 0.001:
            put_text(F, self.title, 0.035 + self.title["w"] / (2 * W), 0.075, corner)
            put_text(F, self.tag, 0.040 + self.tag["w"] / (2 * W), 0.125, corner * 0.9)
        for j, (blk, x, y, a0, r0, r1, a1) in enumerate(self.words):
            amt, rv = phrase_alpha(t, a0, r0, r1, a1)
            if amt > 0:
                put_text(F, blk, x, y, amt, reveal=rv, seed=j + 1)
        # the nine names under their lights while they rise, then they rest as lights alone
        nt = self.S.nine_t
        for k in range(9):
            a0 = nt[k] + 0.2
            a1 = nt[k + 1] + 0.2 if k < 8 else nt[8] + 1.6
            if a0 < t < a1:
                amt = float(smooth((t - a0) / 0.15) * (1 - smooth((t - (a1 - 0.15)) / 0.15)))
                x1, y1 = self.S.nine_to[4]
                sx, sy = self.to_screen(t, x1, y1 + 0.075)
                put_text(F, self.nine_labels[k], sx, sy, amt)
        wl = float(smooth((t - (nt[8] + 1.8)) / 1.2) * (1 - smooth((t - 207.0) / 1.8)))
        if wl > 0.001:
            x1, y1 = self.S.nine_to[4]
            sx, sy = self.to_screen(t, x1, y1 + 0.085)
            put_text(F, self.wml, sx, sy, wl, reveal=float(smooth((t - (nt[8] + 1.8)) / 1.6)), seed=9)
        fade = float(smooth(t / 1.0))                   # in from black once; the end holds, never black
        if fade < 1.0:
            F *= fade
        return (np.clip(F, 0, 1) * 255.0 + 0.5).astype(np.uint8)


CUE_LIST = [
    ("Intro: title and the dark village", 0.0), ("The lantern appears", FILL), ("Verse 1", L_VERSE1),
    ("The lamp glimmers", L_WISH1), ("Lift 1: Greeting", LIFT1), ("Consideration", 65.3), ("Verse 2: lost lights", L_LOST),
    ("Lift 2: the lost come home", LIFT2), ("Inclusiveness", L_JOY), ("The hush", HUSH), ("Verse 3: dawn", VERSE3),
    ("Gratitude", L_KINGDOM), ("Long lift", LIFT3), ("The nine lights", L_PRACTICE), ("Peak: the lamp", PEAK),
    ("Settle: the title returns", SETTLE), ("Music ends: the hold", MUSIC_END), ("End of hold", TOTAL),
]


def write_cues(outdir):
    """The film's cue markers for show software (cues.csv) and engine/live.py (cues.py)."""
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "cues.csv"), "w") as f:
        f.write("name,start_seconds,start_timecode_60fps\n")
        for name, t in CUE_LIST:
            fr = int(round(t * 60))
            f.write(f"{name},{t:.4f},{fr // 216000:02d}:{fr // 3600 % 60:02d}:{fr // 60 % 60:02d}:{fr % 60:02d}\n")
    with open(os.path.join(outdir, "cues.py"), "w") as f:
        f.write('"""Song 7 full film (Windows of welcome): cue markers, recording seconds (unverified by ear)."""\n')
        f.write(f"TOTAL = {TOTAL}\nCUES = [\n")
        for name, t in CUE_LIST:
            f.write(f"    ({name!r}, {t}, None),\n")
        f.write("]\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cues", default="")
    ap.add_argument("--res", type=int, default=1080, help="picture height: 540, 1080 or 2160")
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--out", default="out/part.mp4")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--crf", type=int, default=14)
    a = ap.parse_args()
    if a.cues:
        write_cues(a.cues)
        return
    configure(a.res)
    film = Film()
    if a.stills:
        os.makedirs(a.outdir, exist_ok=True)
        for s in a.stills.split(","):
            t = float(s)
            Image.fromarray(film.frame(t)).save(os.path.join(a.outdir, f"s07full_{a.res}p_t{t:06.2f}.png"))
            print("still", t, flush=True)
        return
    A, B = a.range
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(a.fps),
           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-pix_fmt", "yuv420p",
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
