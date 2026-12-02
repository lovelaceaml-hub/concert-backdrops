#!/usr/bin/env python3
"""Song 7, May No One Ever Feel Lonely: 15 second style test, "Windows of welcome" (December 2026 style round).

Anthony, 2026-12-01: songs 1 to 9 should lean fully into the Words of Mother's Love campaign, calmer than Song 11,
each a visibly different style and medium. Song 7's medium is soft ink wash with lantern light: a quiet village
on a hillside above still water at dusk, painted in blue-grey ink on paper. A small lantern walks up the path;
as it reaches each house, that window lights warm amber (someone has been greeted) and a small heart rises in a
campaign colour. On the song's first big lift the Greeting appears ("How are you?"); as the lantern nears the
top, the Consideration ("Can I give you a hand with anything?"); then the lamp at the top of the hill lights and
its warmth spreads through the wash. The still water mirrors every light.

Colours are the campaign's exact paint values (engine/p3d/brand.py, engine/p3d/words.py): Greeting #EA5A5E,
Consideration #EE62A6, the emblem's gold #F1C665 and orange #EF9038 for every lit window and the lamp; the text is
the campaign's warm white #FFF4DC in the project's typefaces (Cormorant Garamond, Jost). Everything is drawn by
code (numpy and PIL); nothing is traced or copied. Pure function of time: any frame range renders the same.

    python tools/style_tests/s07_inkwash.py --stills 1,3,6,9.5,12,14.5 --outdir out/stills
    python tools/style_tests/s07_inkwash.py --range 0 150 --out out/part0.mp4 [--fps 60]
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

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "fonts")

W, H = 1920, 1080
OVER = 1.1                                  # the painting is 10 percent larger than the picture: room for the push in
WW, WH = int(W * OVER), int(H * OVER)       # 2112 x 1188
TOTAL = 15.0

LIFT = 1.30                                 # the song's first big lift in this window (0:53.3 of the recording)
BEAT = 0.758                                # about 79 beats a minute
LAMP_T = LIFT + 14 * BEAT                   # the lamp at the top lights on a beat (11.91 s)

# campaign colours (display hex)
GREETING = "#EA5A5E"
CONSIDERATION = "#EE62A6"
GOLD = "#F1C665"
ORANGE = "#EF9038"
WARM_WHITE = "#FFF4DC"

SHORE = 0.665                               # the water line, share of the painting's height from the top


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def smooth(u):
    u = np.clip(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def fbm1(x, seed, octaves=6, base=3.0):
    """1D fractal noise in 0..1 for positions x (0..1)."""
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
    """2D fractal noise (h, w) in about 0..1, from upsampled random grids."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    for s, a in zip(scales, amps):
        g = rng.random((s + 2, int(s * w / h) + 2)).astype(np.float32)
        z = ndimage.zoom(g, (h / s, w / (s * w / h)), order=3)[:h, :w]
        z = np.pad(z, ((0, max(0, h - z.shape[0])), (0, max(0, w - z.shape[1]))), mode="edge")
        out += a * z
    out -= out.min()
    return out / max(out.max(), 1e-6)


def over(C, color, a):
    """Lay ink of `color` with alpha a (h, w) over canvas C."""
    a = a[..., None]
    C *= (1.0 - a)
    C += a * color


# ------------------------------------------------------------------------------------------------ the painting
class Painting:
    def __init__(self):
        yy = (np.arange(WH, dtype=np.float32) / WH)[:, None]
        xx = (np.arange(WW, dtype=np.float32) / WW)[None, :]
        grain = fbm2(WH, WW, 1, scales=(40, 90, 200), amps=(1, .6, .4))
        fiber = np.random.default_rng(2).random((WH, WW)).astype(np.float32)
        fiber = ndimage.gaussian_filter(fiber, (0.6, 2.2))
        fiber = (fiber - fiber.mean()) / (fiber.std() + 1e-6)
        self.paper = (1.0 + 0.05 * (grain - 0.5) + 0.022 * fiber)[..., None].astype(np.float32)
        gran = fbm2(WH, WW, 3, scales=(30, 70, 160, 320), amps=(1, .7, .5, .4))   # pigment settling in the paper

        # the sky: blue-grey ink above, the last warmth of the day low over the far hills
        top, mid, low = rgb("#1a2130"), rgb("#414c63"), rgb("#a3918b")
        u = np.clip(yy / 0.60, 0, 1)[..., None]
        sky = np.where(u < 0.55, top + (mid - top) * smooth(u / 0.55), mid + (low - mid) * smooth((u - 0.55) / 0.45))
        sky = sky + 0.035 * (fbm2(WH, WW, 4, scales=(4, 8, 16)) - 0.5)[..., None] * (1.0 - u)
        C = np.broadcast_to(sky, (WH, WW, 3)).astype(np.float32).copy()
        # a soft wash of warm light where the sun went down (left of the hill)
        warm = np.exp(-(((xx - 0.30) / 0.35) ** 2 + ((yy - 0.58) / 0.12) ** 2))
        C += (warm * 0.16)[..., None] * (rgb("#e2a57e") - C)

        self.x = np.linspace(0, 1, WW)
        # far ranges: pale ink dissolving into mist
        for seed, base_y, amp, col, alpha, fade in [
            (11, 0.50, 0.10, "#7d8798", 0.55, 0.06),
            (12, 0.56, 0.085, "#5e6a7d", 0.70, 0.05),
        ]:
            ridge = base_y - amp * fbm1(self.x, seed, base=4.0) - 0.03 * fbm1(self.x, seed + 50, base=19.0)
            self._wash(C, ridge, col, alpha, fade, gran)

        # the village hill on the right: a big soft shape of darker ink
        hx = self.x
        hill = SHORE - 0.33 * np.exp(-((hx - 0.70) / 0.19) ** 2) - 0.11 * np.exp(-((hx - 0.86) / 0.13) ** 2) \
            - 0.06 * np.exp(-((hx - 0.55) / 0.10) ** 2) - 0.035 * fbm1(hx, 21, base=7) - 0.012 * fbm1(hx, 23, base=31)
        self.hill = hill
        self._wash(C, hill, "#283141", 0.92, 0.20, gran, edge=1.2, streak=True)
        # a near low bank on the left
        bank = SHORE - 0.035 * np.exp(-((hx - 0.10) / 0.16) ** 2) - 0.012 * fbm1(hx, 22, base=14)
        self._wash(C, bank, "#2c3442", 0.85, 0.05, gran, edge=0.8)

        # the path up the hill: a pale, dry-brush line
        self.path = np.array([[0.475, 0.662], [0.545, 0.640], [0.600, 0.612], [0.565, 0.586], [0.545, 0.560],
                              [0.600, 0.535], [0.660, 0.515], [0.630, 0.487], [0.610, 0.460], [0.660, 0.435],
                              [0.705, 0.418], [0.690, 0.392], [0.700, 0.360], [0.712, 0.340]])
        self.path_pts, self.path_s = self._polyline(self.path, 900)
        self._path_stroke(C)

        # houses along the path, and their windows
        self.houses = self._houses(C)
        self.lamp = np.array([0.712, 0.318])      # the lamp on its post at the top
        self._lamp_post(C)
        # pines on the ridge line
        self._pines(C)

        self.above = C                            # without the water, lights or mist
        # mist bands that drift
        m = fbm2(WH, WW * 2, 7, scales=(5, 10, 20, 40), amps=(1, .6, .35, .2))
        self.mist = m
        self.mist_band = (np.exp(-((yy - 0.60) / 0.05) ** 2) * 0.55 + np.exp(-((yy - 0.47) / 0.04) ** 2) * 0.35)
        # the water
        self.sy = int(SHORE * WH)
        d = np.arange(WH - self.sy, dtype=np.float32)
        self.src_row = np.clip(self.sy - 1 - d * 1.0, 0, WH - 1).astype(np.int32)
        self.amp = (1.0 + 7.0 * (d / d.max()) ** 1.5).astype(np.float32)
        self.dd = d
        wl = (np.arange(WH - self.sy, dtype=np.float32) / (WH - self.sy))[:, None]
        self.water = (rgb("#2b3442") * (1 - wl[..., None]) + rgb("#151b25") * wl[..., None]).astype(np.float32)
        self.water = np.broadcast_to(self.water, (WH - self.sy, WW, 3)).copy()
        self.water_streak = (fbm2(WH - self.sy, WW, 9, scales=(60, 140), amps=(1, .5)) - 0.5)
        # the reeds in the near left corner (ink over everything)
        self.reeds = self._reeds()

    # .......................................................................................... painting helpers
    def _wash(self, C, ridge, col, alpha, fade, gran, edge=0.6, streak=False):
        """A range of ink below `ridge` (share of height per column): a dark wet edge, dissolving downward."""
        yy = (np.arange(WH, dtype=np.float32) / WH)[:, None]
        r = ridge[None, :].astype(np.float32)
        below = yy - r
        a = np.where(below > 0, np.exp(-below / max(fade, 1e-3)) * 0.65 + 0.35 * np.exp(-below / (fade * 3.5)), 0.0)
        a = a * (yy < SHORE + 0.002)
        soft = np.clip(below * WH / 1.6 + 0.5, 0, 1)                 # an antialiased top edge
        wet = np.exp(-np.maximum(below, 0) * WH / 5.0) * edge * 0.35  # pigment gathers at the edge of a wash
        tex = 0.72 + 0.56 * gran
        if streak:                                  # broad, slanting strokes of a loaded brush
            st = np.random.default_rng(int(ridge[0] * 1e6) % 9999).random((WH // 4, WW // 4)).astype(np.float32)
            st = ndimage.gaussian_filter(st, (1.2, 9.0))
            st = ndimage.rotate(st, -18, reshape=False, mode="reflect")
            st = ndimage.zoom(st, (WH / st.shape[0], WW / st.shape[1]), order=1)[:WH, :WW]
            st = (st - st.mean()) / (st.std() + 1e-6)
            tex = tex * (1.0 + 0.10 * st)
        a = np.clip((a + wet) * soft, 0, 1) * alpha * tex
        over(C, rgb(col), np.clip(a, 0, 1).astype(np.float32))

    def _polyline(self, pts, n):
        seg = np.diff(pts, axis=0)
        L = np.hypot(seg[:, 0] * WW, seg[:, 1] * WH)
        s = np.concatenate([[0], np.cumsum(L)])
        q = np.linspace(0, s[-1], n)
        x = np.interp(q, s, pts[:, 0])
        y = np.interp(q, s, pts[:, 1])
        xy = np.c_[x, y]
        xy = ndimage.gaussian_filter1d(xy, 8, axis=0, mode="nearest")
        return xy, q / s[-1]

    def _path_stroke(self, C):
        img = Image.new("L", (WW, WH), 0)
        d = ImageDraw.Draw(img)
        p = self.path_pts
        for i in range(len(p) - 1):
            y = p[i, 1]
            wpx = 2.0 + 9.0 * (y - 0.34) / (SHORE - 0.34)            # wider near the water
            d.line([(p[i, 0] * WW, p[i, 1] * WH), (p[i + 1, 0] * WW, p[i + 1, 1] * WH)], fill=255, width=int(wpx))
        a = np.asarray(img.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255.0
        dry = np.random.default_rng(31).random((WH, WW)).astype(np.float32)
        dry = ndimage.gaussian_filter(dry, (0.8, 3.0))
        a = a * np.clip((dry - 0.35) * 4.0, 0.25, 1.0)
        over(C, rgb("#9ea6b3"), (a * 0.55).astype(np.float32))

    def _houses(self, C):
        # (share of the path where the house stands, side, size)
        spec = [(0.035, +1, 1.00), (0.10, -1, 0.95), (0.17, +1, 0.92), (0.245, -1, 0.86), (0.31, +1, 0.82),
                (0.375, -1, 0.78), (0.44, +1, 0.74), (0.505, -1, 0.70), (0.565, +1, 0.66), (0.625, -1, 0.62),
                (0.685, +1, 0.58), (0.745, -1, 0.54), (0.81, +1, 0.50), (0.87, -1, 0.47)]
        rng = np.random.default_rng(41)
        img_wall = Image.new("L", (WW * 2, WH * 2), 0)
        img_roof = Image.new("L", (WW * 2, WH * 2), 0)
        img_line = Image.new("L", (WW * 2, WH * 2), 0)
        dw, dr, dl = ImageDraw.Draw(img_wall), ImageDraw.Draw(img_roof), ImageDraw.Draw(img_line)
        houses = []
        for k, (s, side, sc) in enumerate(spec):
            i = int(s * (len(self.path_pts) - 1))
            px, py = self.path_pts[i]
            tx, ty = self.path_pts[min(i + 5, len(self.path_pts) - 1)] - self.path_pts[max(i - 5, 0)]
            nx, ny = -ty * WH, tx * WW
            n = math.hypot(nx, ny) or 1.0
            off = 26.0 * sc
            cx = px * WW + side * nx / n * off * 1.6
            by = py * WH + 4.0 * sc                                  # the foot of the wall
            w = (58 + 16 * rng.random()) * sc
            h = (30 + 8 * rng.random()) * sc
            rh = (20 + 6 * rng.random()) * sc
            ov = 9 * sc
            S = 2.0
            x0, x1, y0 = cx - w / 2, cx + w / 2, by - h
            dw.rectangle([x0 * S, y0 * S, x1 * S, by * S], fill=255)
            # a roof with gently lifted eaves (drawn as a curved polygon)
            uu = np.linspace(0, 1, 24)
            eave = [(x0 - ov + (x1 - x0 + 2 * ov) * u, y0 - 3 * sc * math.sin(math.pi * u) * 0.2
                     - 5 * sc * (abs(u - 0.5) * 2) ** 3) for u in uu]
            ridge = [(x1 - 6 * sc - (x1 - x0 - 12 * sc) * u, y0 - rh) for u in uu]
            dr.polygon([(a * S, b * S) for a, b in eave + ridge], fill=255)
            dl.line([(a * S, b * S) for a, b in eave], fill=255, width=int(3 * sc * S))
            dl.line([(x0 * S, y0 * S), (x0 * S, by * S)], fill=160, width=max(1, int(1.6 * sc * S)))
            # one or two windows
            nwin = 2 if w > 60 * sc else 1
            wins = []
            for j in range(nwin):
                wx = cx + (j - (nwin - 1) / 2) * w * 0.42
                wy = y0 + h * 0.42
                ww_, wh_ = 9.5 * sc, 11.0 * sc
                wins.append((wx, wy, ww_, wh_))
            houses.append(dict(x=cx, y=by, s=s, sc=sc, wins=wins))
        wall = np.asarray(img_wall.resize((WW, WH), Image.LANCZOS), np.float32) / 255.0
        roof = np.asarray(img_roof.resize((WW, WH), Image.LANCZOS), np.float32) / 255.0
        line = np.asarray(img_line.resize((WW, WH), Image.LANCZOS), np.float32) / 255.0
        g = fbm2(WH, WW, 43, scales=(80, 200), amps=(1, .6))
        over(C, rgb("#8a93a1"), wall * 0.62 * (0.8 + 0.4 * g))
        over(C, rgb("#1c222c"), roof * 0.92)
        over(C, rgb("#141820"), line * 0.85)
        # dark window panes (they light later)
        img_w = Image.new("L", (WW * 2, WH * 2), 0)
        dwin = ImageDraw.Draw(img_w)
        for hs in houses:
            for (wx, wy, ww_, wh_) in hs["wins"]:
                dwin.rectangle([(wx - ww_ / 2) * 2, (wy - wh_ / 2) * 2, (wx + ww_ / 2) * 2, (wy + wh_ / 2) * 2], fill=255)
        pane = np.asarray(img_w.resize((WW, WH), Image.LANCZOS), np.float32) / 255.0
        over(C, rgb("#2a303b"), pane * 0.9)
        # when each window lights: the walker reaches the house on a beat
        for k, hs in enumerate(houses):
            hs["t"] = LIFT + k * BEAT
            hs["sprites"] = [self._window_sprite(*wn, seed=100 + 7 * k + j) for j, wn in enumerate(hs["wins"])]
            hs["heart"] = [GREETING, CONSIDERATION, GOLD][k % 3]
        return houses

    def _window_sprite(self, wx, wy, ww_, wh_, seed):
        """The light of one window as a small patch: a warm pane, a glow, and a soft bloom of amber pigment."""
        R = int(max(ww_, wh_) * 5.5) + 8
        yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
        fx, fy = wx - round(wx), wy - round(wy)
        xx -= fx
        yy -= fy
        pane = (np.clip(ww_ / 2 - np.abs(xx) + 0.5, 0, 1) * np.clip(wh_ / 2 - np.abs(yy) + 0.5, 0, 1))
        r = np.hypot(xx / (ww_ * 0.8), yy / (wh_ * 0.8))
        glow = np.exp(-(r / 1.4) ** 2) * 0.55 + np.exp(-(r / 3.6) ** 2) * 0.20
        ang = np.arctan2(yy, xx)
        rng = np.random.default_rng(seed)
        ph = rng.random(5) * 6.283
        edge = 4.4 * (1 + 0.16 * sum(np.sin(k * ang + ph[k - 1]) / k for k in range(1, 6)))
        bloom = np.clip((edge - r) / 1.2, 0, 1) ** 1.5 * 0.16
        core = rgb("#fff1cf") * 1.1
        L = pane[..., None] * core + glow[..., None] * rgb(GOLD) * 0.9 + bloom[..., None] * rgb(ORANGE)
        return dict(L=L.astype(np.float32), x=int(round(wx)), y=int(round(wy)), R=R)

    def _lamp_post(self, C):
        x, y = self.lamp[0] * WW, self.lamp[1] * WH
        img = Image.new("L", (WW * 2, WH * 2), 0)
        d = ImageDraw.Draw(img)
        d.line([(x * 2, (y + 6) * 2), (x * 2, (y + 46) * 2)], fill=255, width=5)
        d.line([((x - 9) * 2, (y - 2) * 2), ((x + 9) * 2, (y - 2) * 2)], fill=255, width=4)
        d.polygon([((x - 7) * 2, (y - 2) * 2), ((x + 7) * 2, (y - 2) * 2), ((x + 5) * 2, (y + 8) * 2),
                   ((x - 5) * 2, (y + 8) * 2)], outline=255, fill=90)
        a = np.asarray(img.resize((WW, WH), Image.LANCZOS), np.float32) / 255.0
        over(C, rgb("#161b24"), a * 0.9)

    def _pines(self, C):
        rng = np.random.default_rng(51)
        img = Image.new("L", (WW * 2, WH * 2), 0)
        d = ImageDraw.Draw(img)
        for _ in range(26):
            x = 0.55 + 0.42 * rng.random()
            ridge_y = float(np.interp(x, self.x, self.hill))
            if ridge_y > 0.52:
                continue
            hgt = (16 + 22 * rng.random()) * (1.2 - ridge_y)
            X, Y = x * WW, ridge_y * WH + 3
            d.line([(X * 2, Y * 2), (X * 2, (Y - hgt) * 2)], fill=255, width=3)
            for k in range(6):
                yk = Y - hgt * (0.25 + 0.13 * k)
                wk = hgt * (0.36 - 0.05 * k)
                d.line([((X - wk) * 2, (yk + 2) * 2), (X * 2, (yk - 3) * 2), ((X + wk) * 2, (yk + 2) * 2)],
                       fill=255, width=4)
        a = np.asarray(img.resize((WW, WH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255.0
        over(C, rgb("#252c38"), a * 0.8)

    def _reeds(self):
        rng = np.random.default_rng(61)
        img = Image.new("L", (WW * 2, WH * 2), 0)
        d = ImageDraw.Draw(img)
        for _ in range(34):
            x0 = (0.00 + 0.16 * rng.random() ** 1.3) * WW
            y0 = WH * 1.01
            hgt = (0.14 + 0.22 * rng.random()) * WH
            bend = (rng.random() - 0.3) * 0.25 * hgt
            pts = []
            for u in np.linspace(0, 1, 18):
                pts.append(((x0 + bend * u * u) * 2, (y0 - hgt * u) * 2))
            wdt = int(2 + 5 * rng.random())
            for i in range(len(pts) - 1):
                d.line([pts[i], pts[i + 1]], fill=255, width=max(1, int(wdt * (1 - i / len(pts)) * 2)))
        a = np.asarray(img.resize((WW, WH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255.0
        return (a * 0.88).astype(np.float32)

    # ................................................................................................ moving parts
    def walker(self, t):
        """Where the little lantern is on the path at time t (share of the painting)."""
        ts = [0.0] + [hs["t"] for hs in self.houses] + [LAMP_T - 0.25, TOTAL]
        ss = [0.0] + [hs["s"] for hs in self.houses] + [0.985, 0.985]
        s = float(np.interp(t, ts, ss))
        i = int(round(s * (len(self.path_pts) - 1)))
        return self.path_pts[i]


def add_patch(L, patch, x, y, k):
    """Add patch (2R+1 square, RGB) times k into L centred on pixel (x, y), clipped to the frame."""
    R = patch.shape[0] // 2
    x0, y0, x1, y1 = x - R, y - R, x + R + 1, y + R + 1
    cx0, cy0 = max(x0, 0), max(y0, 0)
    cx1, cy1 = min(x1, L.shape[1]), min(y1, L.shape[0])
    if cx0 >= cx1 or cy0 >= cy1:
        return
    L[cy0:cy1, cx0:cx1] += k * patch[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]


def glow_patch(R, sig, color, core=0.0, core_sig=1.0):
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
    r2 = xx * xx + yy * yy
    g = np.exp(-r2 / (2 * sig * sig))[..., None] * rgb(color)
    if core:
        g = g + core * np.exp(-r2 / (2 * core_sig * core_sig))[..., None] * rgb("#fff3dc")
    return g.astype(np.float32)


def heart_sprite(size, color):
    """A small heart (RGBA float), the classic shape, softly edged."""
    S = 4
    n = size * S
    img = Image.new("L", (n, n), 0)
    tt = np.linspace(0, 2 * np.pi, 200)
    hx = 16 * np.sin(tt) ** 3
    hy = 13 * np.cos(tt) - 5 * np.cos(2 * tt) - 2 * np.cos(3 * tt) - np.cos(4 * tt)
    pts = [(n / 2 + x * n / 38, n / 2 - y * n / 38 - n * 0.04) for x, y in zip(hx, hy)]
    ImageDraw.Draw(img).polygon(pts, fill=255)
    a = np.asarray(img.resize((size, size), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.4)), np.float32) / 255
    return a, rgb(color)


# ------------------------------------------------------------------------------------------------------ text
def font(name, px):
    return ImageFont.truetype(os.path.join(FONTS, name), px)


def text_block(lines, label=None, label_color=None, glow_color=WARM_WHITE, size=92, align="center", title=False):
    """Render a block of campaign text as an RGBA float image: warm white letters with a soft glow."""
    f = font("cormorant-garamond-latin-700-normal.ttf" if title else "cormorant-garamond-latin-700-italic.ttf", size)
    fl = font("jost-latin-500-normal.ttf", int(size * 0.34)) if label else None
    lh = int(size * 1.12)
    widths = [f.getlength(l) for l in lines]
    lw = 0
    if label:
        lw = sum(fl.getlength(c) for c in label.upper()) + 0.22 * size * 0.34 * (len(label) - 1)
    bw = int(max(widths + [lw]) + size * 1.2)
    top = int(size * 0.62) if label else int(size * 0.3)
    bh = int(top + lh * len(lines) + size * 0.45)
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
            x += fl.getlength(c) + 0.22 * size * 0.34
    a = np.asarray(ink, np.float32) / 255.0
    al = np.asarray(lab, np.float32) / 255.0
    glow = ndimage.gaussian_filter(a, size * 0.10) * 1.4 + ndimage.gaussian_filter(a, size * 0.30) * 0.9
    glow_l = ndimage.gaussian_filter(al, size * 0.08) * 1.2
    col = np.zeros((bh, bw, 3), np.float32)
    col += a[..., None] * rgb(WARM_WHITE)
    col += al[..., None] * rgb(label_color or WARM_WHITE)
    light = glow[..., None] * rgb(glow_color) * 0.42 + glow_l[..., None] * rgb(label_color or glow_color) * 0.45
    alpha = np.clip(a + al, 0, 1)
    # columns where the ink is, for a left to right reveal
    return dict(col=col, alpha=alpha, light=light.astype(np.float32), w=bw, h=bh)


def put_text(F, blk, cx, cy, amount, reveal=1.0, seed=0):
    """Composite a text block centred at (cx, cy) (shares of the picture) into frame F (H, W, 3, 0..1)."""
    if amount <= 0.001:
        return
    x0 = int(cx * W - blk["w"] / 2)
    y0 = int(cy * H - blk["h"] / 2)
    h, w = blk["h"], blk["w"]
    fx0, fy0, fx1, fy1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if fx0 >= fx1 or fy0 >= fy1:
        return
    sl = (slice(fy0 - y0, fy1 - y0), slice(fx0 - x0, fx1 - x0))
    m = np.ones((h, w), np.float32)
    if reveal < 1.0:
        xs = np.arange(w, dtype=np.float32)[None, :] / w
        ys = np.arange(h, dtype=np.float32)[:, None] / h
        wob = 0.03 * np.sin(ys * 19 + seed) + 0.02 * np.sin(ys * 47 + 2 * seed)
        m = np.clip((reveal * 1.25 - xs + wob) / 0.18, 0, 1).astype(np.float32)   # an ink-wet leading edge
    a = blk["alpha"][sl] * m[sl] * amount
    region = F[fy0:fy1, fx0:fx1]
    region += blk["light"][sl] * (m[sl] * amount)[..., None] * (1.0 - region)       # light: screen
    region *= (1.0 - a[..., None])
    region += a[..., None] * blk["col"][sl]


# ----------------------------------------------------------------------------------------------------- frames
class Film:
    def __init__(self):
        self.P = Painting()
        self.lamp_glow = glow_patch(170, 46, ORANGE, core=1.6, core_sig=3.5)
        self.lamp_wide = glow_patch(520, 190, GOLD)
        self.walker_glow = glow_patch(70, 13.0, GOLD, core=2.2, core_sig=2.6)
        self.hearts = {c: heart_sprite(32, c) for c in (GREETING, CONSIDERATION, GOLD)}
        self.title = text_block(["May No One Ever Feel Lonely"], size=50, title=True, align="left")
        self.tag = text_block(["The Words of Mother’s Love That Bring Peace"], size=30, align="left")
        self.greet = text_block(["“How are you?”"], label="Greeting", label_color=GREETING,
                                glow_color=GREETING, size=104)
        self.consid = text_block(["“Can I give you a hand", "with anything?”"], label="Consideration",
                                 label_color=CONSIDERATION, glow_color=CONSIDERATION, size=86)

    def painting_at(self, t):
        P = self.P
        C = P.above.copy()
        # mist drifting slowly right
        off = t * 9.0
        i0 = int(off) % WW
        fr = off - int(off)
        m0 = P.mist[:, i0:i0 + WW]
        m1 = P.mist[:, i0 + 1:i0 + 1 + WW]
        m = (m0 * (1 - fr) + m1 * fr) if m1.shape[1] == WW else m0
        ma = np.clip((m - 0.35) * 1.6, 0, 1) * P.mist_band
        over(C, rgb("#9aa3b1"), (ma * 0.42).astype(np.float32))
        # lights
        L = np.zeros_like(C)
        for k, hs in enumerate(P.houses):
            a = t - hs["t"]
            if a < 0:
                continue
            k_on = smooth(a / 0.45) * (1.0 + 0.35 * math.exp(-a * 2.2)) * (0.94 + 0.06 * math.sin(t * 1.7 + k))
            for sp in hs["sprites"]:
                add_patch(L, sp["L"], sp["x"], sp["y"], k_on)
        wx, wy = P.walker(t)
        wk = 1.25 * smooth(t / 0.6) * (1.0 - smooth((t - LAMP_T) / 0.8) * 0.85)
        add_patch(L, self.walker_glow, int(wx * WW), int(wy * WH) - 6, wk)
        lx, ly = int(P.lamp[0] * WW), int(P.lamp[1] * WH) + 3
        la = t - LAMP_T
        lk = 0.10 + (smooth(la / 0.9) * (1.0 + 0.4 * math.exp(-max(la, 0) * 1.5)) if la > 0 else 0.0)
        add_patch(L, self.lamp_glow, lx, ly, lk)
        if la > 0:
            add_patch(L, self.lamp_wide, lx, ly + 40, 0.42 * smooth(la / 2.5))   # warmth spreading in the wash
        # hearts rising from each lit window
        for hs in P.houses:
            a = t - hs["t"] - 0.25
            if 0 < a < 3.2:
                ha, hc = self.hearts[hs["heart"]]
                x = int(hs["wins"][0][0] + 6 * math.sin(a * 2.0 + hs["s"] * 9))
                y = int(hs["wins"][0][1] - 22 - 34 * a)
                k = smooth(a / 0.4) * (1 - smooth((a - 2.0) / 1.2)) * 0.95
                s = ha.shape[0]
                y0, x0 = y - s // 2, x - s // 2
                if 0 <= y0 and y0 + s < WH and 0 <= x0 and x0 + s < WW:
                    reg = C[y0:y0 + s, x0:x0 + s]
                    al = (ha * k)[..., None]
                    reg *= 1 - al
                    reg += al * hc
                    L[y0:y0 + s, x0:x0 + s] += al * hc * 0.35
        C = 1.0 - (1.0 - C) * (1.0 - np.clip(L, 0, 4) / (1.0 + np.clip(L, 0, 4) * 0.25))   # light over ink
        C += np.clip(L - 1.0, 0, None) * 0.15                                                   # hot cores bloom
        # the water: a still mirror with a slow ripple, lights stretched into streaks
        sy = P.sy
        rows = P.src_row
        ph = np.sin(P.dd * 0.21 - t * 1.3) * 0.6 + np.sin(P.dd * 0.057 + t * 0.7) * 0.4
        sh = (P.amp * ph).astype(np.float32)
        xi = np.arange(WW, dtype=np.float32)[None, :] + sh[:, None]
        xi = np.clip(xi, 0, WW - 1).astype(np.int32)
        refl = C[rows[:, None], xi]
        Lr = np.clip(L[rows[:, None], xi], 0, 3)
        Lr = ndimage.uniform_filter1d(Lr, 21, axis=0)
        k = 0.55 * np.exp(-P.dd / 900.0)[:, None, None]
        water = P.water * (1 - k) + refl * k + Lr * 0.42 * (1.0 + 0.6 * P.water_streak[..., None])
        C[sy:] = water
        C[sy - 1:sy + 1] = C[sy - 1:sy + 1] * 0.85 + rgb("#c8ccd2") * 0.15          # a fine line where they meet
        # the reeds, the paper
        over(C, rgb("#11151c"), P.reeds)
        C *= P.paper
        return np.clip(C, 0, 1)

    def frame(self, t):
        C = self.painting_at(t)
        # the camera: a slow push in toward the hill, eased
        u = smooth(t / TOTAL)
        vw = W * (OVER - 0.075 * u)
        vh = vw * H / W
        cx = WW * (0.5 + 0.035 * u)
        cy = WH * (0.5 - 0.012 * u)
        img = Image.fromarray((C * 255.0 + 0.5).astype(np.uint8))
        img = img.transform((W, H), Image.EXTENT, (cx - vw / 2, cy - vh / 2, cx + vw / 2, cy + vh / 2),
                            resample=Image.BICUBIC)
        F = np.asarray(img, np.float32) / 255.0
        F = F.copy()
        # the song's name rests small in the top left corner
        ta = smooth((t - 0.2) / 1.0) * 0.88
        put_text(F, self.title, 0.035 + self.title["w"] / (2 * W), 0.075, ta)
        put_text(F, self.tag, 0.040 + self.tag["w"] / (2 * W), 0.125, ta * 0.9)
        # the Greeting on the first lift, the Consideration as the lantern nears the top
        g = smooth((t - 7.6) / 0.9)
        put_text(F, self.greet, 0.30, 0.30, 1.0 - g, reveal=float(smooth((t - LIFT) / 1.3)), seed=1) if t > LIFT else None
        if t > 9.6:
            put_text(F, self.consid, 0.30, 0.31, 1.0, reveal=float(smooth((t - 9.6) / 1.4)), seed=2)
        # fade in from and out to black (a 15 second excerpt)
        fade = smooth(t / 0.5) * (1.0 - smooth((t - 14.35) / 0.63))
        F *= fade
        return (np.clip(F, 0, 1) * 255.0 + 0.5).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--out", default="out/part.mp4")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--crf", type=int, default=16)
    a = ap.parse_args()
    film = Film()
    if a.stills:
        os.makedirs(a.outdir, exist_ok=True)
        for s in a.stills.split(","):
            t = float(s)
            Image.fromarray(film.frame(t)).save(os.path.join(a.outdir, f"s07_t{t:05.2f}.png"))
            print("still", t, flush=True)
        return
    A, B = a.range
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(a.fps),
           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-pix_fmt", "yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", a.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(A, B):
        ff.stdin.write(film.frame(i / a.fps).tobytes())
        if (i - A) % 60 == 0:
            print("frame", i, flush=True)
    ff.stdin.close()
    sys.exit(ff.wait())


if __name__ == "__main__":
    main()
