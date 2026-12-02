"""Song 08, Out of Heaven, Favor From God: the full song in the approved style test's look, "Mother's Embroidery".

Anthony (2026-12-02): "Have them all create the full song video. Make sure that it is synced to the music and make
them at the highest quality." Native 3840x2160 at 60 fps; the whole recording (3:29.08, orchestra only) and a
15 second calm hold, 225.0 s in all, never black.

A long piece of plum damask silk, sewn by a needle of light as the music goes. The top of the cloth is the
medallion (the nine practice symbols round an arch, the emblem, the concert title); below it a band holds the
song title, the two expressions this song carries (Compliment, shining again; Gratitude, lit for the first time,
so the arch of nine is complete) and a garland of nine small hearts. The camera stays close to the needle and
glides along the cloth; at the climax it rests on the whole medallion as a gold border is sewn round it.

Every time comes from the measured music (tools/style_tests/s08/timing.json, made by tools/music_sync on the
recording: beats, downbeats, sections, loudness): each piece starts on a downbeat, the expressions are whole on
the section changes, the gold glints on the downbeats in proportion to the music's loudness.

    python tools/style_tests/s08/full_song.py --proxy --stills 20,60,95,140,190     # 960x540 check
    python tools/style_tests/s08/full_song.py --range 0 340 --out part00.mp4           # 4K60 part
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage
from scipy.interpolate import PchipInterpolator

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from p3d import brand as B  # noqa: E402
from p3d import brand_symbols as BS  # noqa: E402
from p3d import words as PW  # noqa: E402

FPS = 60
MUSIC = 209.084                 # the recording's decoded length (catalog s08)
TOTAL = 225.0                   # the recording and a 15 s calm hold (catalog stage target)
NFRAMES = int(round(TOTAL * FPS))
NEVER = 1.0e6                   # the time of a pixel nothing is sewn on
DW, DH = 2560.0, 2900.0         # the cloth (design units); a full view is 2560 x 1440
VH = 1440.0
FONTS = os.path.join(ROOT, "fonts")
F_SERIF_I = os.path.join(FONTS, "cormorant-garamond-latin-700-italic.ttf")
F_SIGN = os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf")
F_LABEL = os.path.join(FONTS, "jost-latin-500-normal.ttf")

SONG = "Out of Heaven, Favor From God"
TITLE_LINES = ["The Words of Mother’s Love", "That Bring Peace"]
FABRIC = "#3e0f2c"
GOLD, GOLD_DEEP, IVORY = "#F1C665", "#A8741F", "#FFF4DC"
EMBLEM_C, EMBLEM_H = (1280.0, 600.0), 430.0
ARCH_C, ARCH_RX, ARCH_RY = (1280.0, 650.0), 900.0, 470.0
SYM_SIZE, SYM_W = 150.0, 10.0
TITLE_Y, TITLE_PX = (1000.0, 1125.0), (118.0, 88.0)
SONG_Y, SONG_PX = 1590.0, 76.0
BLOCKS = {"Compliment": 1830.0, "Gratitude": 2330.0}      # top of each expression block (its label pill)
GARLAND_Y = 2720.0
BORDER = (70.0, 55.0, 2490.0, 1270.0)                     # the gold border round the medallion

# --------------------------------------------------------------------------------------------- the music
TIMING = json.load(open(os.path.join(HERE, "timing.json")))
DOWNBEATS = np.array(TIMING["downbeats"], np.float64)
BEATS = np.array(TIMING["beats"], np.float64)
LOUD_T = np.arange(len(TIMING["loudness"])) / float(TIMING["loudness_rate"])
LOUD = np.array(TIMING["loudness"], np.float64)
SECTIONS = [float(s["start"]) for s in TIMING["sections"]]        # 0, 22.5, 34.82, 85.75, 98.5, 121.8


def db(t):
    """The downbeat nearest to t (seconds); else the nearest beat; t itself in the free intro."""
    x = float(DOWNBEATS[np.argmin(np.abs(DOWNBEATS - t))])
    if abs(x - t) <= 1.0:
        return x
    y = float(BEATS[np.argmin(np.abs(BEATS - t))])           # no downbeat near: the nearest beat
    return y if abs(y - t) <= 0.6 else float(t)


def beat(t):
    return float(BEATS[np.argmin(np.abs(BEATS - t))])


def loud(t):
    return float(np.interp(t, LOUD_T, LOUD, right=0.0))


def plan():
    """Every event of the film, on the measured downbeats. (start, end) pairs in seconds."""
    P = {}
    P["song_title"] = (db(4.0), db(12.5))
    # the nine symbols: about one every 3 s through the main theme, each starting on its nearest downbeat
    starts = [db(14.2 + 3.0 * i) for i in range(9)]
    ends = starts[1:] + [41.6]
    P["symbols"] = [(st, st + min(2.4, 0.85 * (en - st))) for st, en in zip(starts, ends)]
    P["compliment"] = (db(50.5), db(61.0))
    g = [db(67.5 + 1.6 * i) for i in range(9)]
    P["garland"] = [(x, x + 1.1) for x in g]
    P["gratitude"] = (db(SECTIONS[3]), db(SECTIONS[3] + 9.0))      # whole as section 4 settles
    P["link"] = (db(103.0), db(117.0))
    P["hearts"] = (db(SECTIONS[5]), db(SECTIONS[5] + 6.0))           # the emblem opens section 6
    h1 = P["hearts"][1]
    P["fills"] = dict(heart_r=(h1, h1 + 1.6), heart_l=(h1 + 0.1, h1 + 1.7), ring=(h1 + 1.5, h1 + 2.6),
                      globe=(h1 + 1.8, h1 + 3.2), grid=(h1 + 3.0, h1 + 4.8), branch_l=(h1 + 4.0, h1 + 5.8),
                      branch_r=(h1 + 4.0, h1 + 5.8))
    t1 = db(137.5)
    t2 = db(146.5)
    P["title"] = [(t1, t2 - 0.3), (t2, db(152.0))]
    P["border"] = (db(163.0), db(176.0))
    P["corners"] = (P["border"][1], P["border"][1] + 2.4)
    P["finale"] = 163.0
    return P


PLAN = plan()


# ------------------------------------------------------------------------------------------------ helpers
def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def ss(a, b, x):
    u = np.clip((np.asarray(x, np.float32) - a) / max(b - a, 1e-6), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def arclen(p):
    return np.r_[0.0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]


def smooth_path(pts, n=400):
    """A smooth curve through control points (design units)."""
    p = np.asarray(pts, np.float64)
    u = arclen(p)
    u = u / u[-1]
    s = np.linspace(0, 1, n)
    return np.stack([PchipInterpolator(u, p[:, 0])(s), PchipInterpolator(u, p[:, 1])(s)], axis=1)


def sym_center(i):
    th = math.radians(200.0 - 220.0 * i / 8.0)
    return ARCH_C[0] + ARCH_RX * math.cos(th), ARCH_C[1] - ARCH_RY * math.sin(th)


def sym_strokes(i):
    cx, cy = sym_center(i)
    return [np.stack([cx + SYM_SIZE * s[:, 0], cy - SYM_SIZE * s[:, 1]], axis=1) for s in BS.strokes(B.LABELS[i])]


def logo_xy(p):
    p = np.asarray(p, np.float64)
    k = EMBLEM_H / B.A_H
    return np.stack([EMBLEM_C[0] + k * p[:, 0], EMBLEM_C[1] - k * (p[:, 1] - B.A_YC)], axis=1)


def heart_poly(cx, cy, h, n=80):
    hs = B.heart_shape(n)
    return np.stack([cx + h * hs[:, 0], cy - h * hs[:, 1]], axis=1)


class Track:
    """A needle's path: polylines (design units) sewn between t0 and t1 at an even pace."""

    def __init__(self, lines, t0, t1, thread):
        self.lines = [np.asarray(l, np.float64) for l in lines]
        self.t0, self.t1, self.thread = t0, t1, thread
        lens = [arclen(l)[-1] for l in self.lines]
        self.total = float(sum(lens))
        self.starts = np.r_[0.0, np.cumsum(lens)[:-1]]

    def time_of(self, k, s):
        return self.t0 + (self.t1 - self.t0) * (self.starts[k] + s) / max(self.total, 1e-6)

    def head(self, t):
        if not self.t0 <= t <= self.t1:
            return None
        d = (t - self.t0) / (self.t1 - self.t0) * self.total
        k = int(np.clip(np.searchsorted(self.starts, d, side="right") - 1, 0, len(self.lines) - 1))
        l = self.lines[k]
        a = arclen(l)
        s = d - self.starts[k]
        x, y = np.interp(s, a, l[:, 0]), np.interp(s, a, l[:, 1])
        s2 = min(s + 4.0, a[-1])
        s1 = max(s2 - 8.0, 0.0)
        dx = np.interp(s2, a, l[:, 0]) - np.interp(s1, a, l[:, 0])
        dy = np.interp(s2, a, l[:, 1]) - np.interp(s1, a, l[:, 1])
        return float(x), float(y), math.atan2(dy, dx)


# --------------------------------------------------------------------------------------------- the cloth
class Cloth:
    """The embroidery as two layers over the silk, at SC internal pixels per design unit: `base` (satin) and
    `top` (gold cord and couching over the satin). Per pixel: albedo, alpha, T (the time it is sewn), ridge
    (thread relief 0..1) and metal (how much it glints)."""

    def __init__(self, sc):
        self.sc = sc
        self.W, self.H = int(DW * sc), int(DH * sc)
        self.L = {}
        for ln in ("base", "top"):
            self.L[ln] = dict(alb=np.zeros((self.H, self.W, 3), np.float32), a=np.zeros((self.H, self.W), np.float32),
                              T=np.full((self.H, self.W), NEVER, np.float32), r=np.ones((self.H, self.W), np.float32),
                              m=np.zeros((self.H, self.W), np.float32))
        self.tracks = []

    # drawing value maps with PIL (float images), a box at a time
    def u(self, v):
        return v * self.sc

    def paint(self, ln, mask, color, T, ridge, metal, box):
        """Writes an element into a layer inside box (y0, y1, x0, x1); mask, T, ridge are arrays of the box's
        shape, color an rgb or an (h, w, 3) array, metal a number or an array."""
        y0, y1, x0, x1 = box
        L = self.L[ln]
        sel = mask > 0.02
        if not sel.any():
            return
        sub = (slice(y0, y1), slice(x0, x1))
        a = L["a"][sub]
        a[sel] = np.maximum(a[sel], mask[sel])
        col = np.broadcast_to(np.asarray(color, np.float32), mask.shape + (3,))
        L["alb"][sub][sel] = col[sel]
        L["T"][sub][sel] = np.asarray(T, np.float32)[sel] if np.ndim(T) else T
        L["r"][sub][sel] = ridge[sel]
        L["m"][sub][sel] = (np.broadcast_to(np.asarray(metal, np.float32), mask.shape))[sel]

    def box_of(self, pts, pad):
        p = np.asarray(pts, np.float64)
        x0 = int(max(math.floor(self.u(p[:, 0].min() - pad)), 0))
        x1 = int(min(math.ceil(self.u(p[:, 0].max() + pad)), self.W))
        y0 = int(max(math.floor(self.u(p[:, 1].min() - pad)), 0))
        y1 = int(min(math.ceil(self.u(p[:, 1].max() + pad)), self.H))
        return y0, y1, x0, x1

    def line_maps(self, lines, width, t_of, box):
        """A thick line along each polyline, its pieces filled with the time they are sewn and their arc length
        (design units). Returns mask, T, S for the box."""
        y0, y1, x0, x1 = box
        w, h = x1 - x0, y1 - y0
        ims = [Image.new("F", (w, h), v) for v in (0.0, NEVER, 0.0)]
        dr = [ImageDraw.Draw(im) for im in ims]
        r = self.u(width) / 2.0
        for k, l in enumerate(lines):
            p = np.asarray(l, np.float64) * self.sc - np.array([x0, y0])
            a = arclen(np.asarray(l, np.float64))
            for j in range(len(p) - 1):
                d = p[j + 1] - p[j]
                n = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9) * r
                quad = [tuple(p[j] + n), tuple(p[j + 1] + n), tuple(p[j + 1] - n), tuple(p[j] - n)]
                vals = (1.0, float(t_of(k, a[j])), float(a[j]))
                for dd, v in zip(dr, vals):
                    dd.polygon(quad, fill=v)
                if j % 2 == 0:
                    bb = (p[j][0] - r, p[j][1] - r, p[j][0] + r, p[j][1] + r)
                    for dd, v in zip(dr, vals):
                        dd.ellipse(bb, fill=v)
        return [np.asarray(im, np.float32) for im in ims]

    def coords(self, box):
        y0, y1, x0, x1 = box
        xs = (np.arange(x0, x1, dtype=np.float32) / self.sc)[None, :]
        ys = (np.arange(y0, y1, dtype=np.float32) / self.sc)[:, None]
        return xs, ys

    # ---- elements
    def satin_line(self, track, width, color, couch=True):
        """A line of silk satin sewn along a track, couched with gold bars across it."""
        pts = np.vstack(track.lines)
        box = self.box_of(pts, width * 2 + 4)
        m, T, S = self.line_maps(track.lines, width, track.time_of, box)
        xs, ys = self.coords(box)
        ridge = 0.45 + 0.55 * np.sqrt(np.abs(np.sin((S + 0.45 * (xs - ys)) * (np.pi / 3.3))))
        self.paint("base", m, hexrgb(color), T, ridge.astype(np.float32), 0.0, box)
        self.tracks.append(track)
        if couch:
            y0, y1, x0, x1 = box
            ims = [Image.new("F", (x1 - x0, y1 - y0), v) for v in (0.0, NEVER)]
            dr = [ImageDraw.Draw(im) for im in ims]
            for k, l in enumerate(track.lines):
                p = np.asarray(l, np.float64)
                a = arclen(p)
                for s in np.arange(14.0, a[-1] - 6.0, 38.0):
                    cx, cy = np.interp(s, a, p[:, 0]), np.interp(s, a, p[:, 1])
                    j = min(int(np.searchsorted(a, s)), len(p) - 1)
                    d = p[j] - p[max(j - 1, 0)]
                    ang = math.atan2(d[1], d[0]) + math.radians(55)
                    hl = width * 0.62
                    q0 = (self.u(cx - hl * math.cos(ang)) - x0, self.u(cy - hl * math.sin(ang)) - y0)
                    q1 = (self.u(cx + hl * math.cos(ang)) - x0, self.u(cy + hl * math.sin(ang)) - y0)
                    tv = track.time_of(k, s) + 0.08
                    for dd, v in zip(dr, (1.0, tv)):
                        dd.line([q0, q1], fill=v, width=max(int(self.u(2.4)), 1))
            cm, cT = (np.asarray(im, np.float32) for im in ims)
            prof = np.clip(ndimage.distance_transform_edt(cm > 0.5) / self.u(1.2), 0, 1)
            self.paint("top", cm, hexrgb(GOLD), cT, (0.5 + 0.5 * np.sqrt(prof * (2 - prof))).astype(np.float32), 1.0, box)

    def cord(self, track, width=9.0, color=GOLD):
        """Gold cord laid along a track (top layer), with its twist."""
        pts = np.vstack(track.lines)
        box = self.box_of(pts, width * 2 + 4)
        m, T, S = self.line_maps(track.lines, width, track.time_of, box)
        twist = 0.45 + 0.55 * np.abs(np.sin(S * (np.pi / 6.0)))
        prof = np.clip(ndimage.distance_transform_edt(m > 0.5) / self.u(width * 0.28), 0, 1)
        ridge = twist * (0.45 + 0.55 * np.sqrt(prof * (2 - prof)))
        self.paint("top", m, hexrgb(color), T, ridge.astype(np.float32), 1.0, box)
        self.tracks.append(track)

    def fill_poly(self, poly, color, t0, t1, ln="base", metal=0.0, sweep="up"):
        """A shape filled with satin, sewn in rows from one side to the other between t0 and t1."""
        box = self.box_of(poly, 6)
        y0, y1, x0, x1 = box
        im = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(im).polygon([(self.u(p[0]) - x0, self.u(p[1]) - y0) for p in poly], fill=255)
        m = np.asarray(im, np.float32) / 255.0
        xs, ys = self.coords(box)
        p = np.asarray(poly)
        if sweep == "up":
            v = (p[:, 1].max() - ys) / max(np.ptp(p[:, 1]), 1e-6)
        else:
            v = (xs - p[:, 0].min()) / max(np.ptp(p[:, 0]), 1e-6)
        T = np.broadcast_to(t0 + (t1 - t0) * np.clip(v, 0, 1), m.shape)
        ridge = 0.6 + 0.4 * np.sqrt(np.abs(np.sin((xs * 0.8 + ys * 0.6) * (np.pi / 4.3))))
        prof = np.clip(ndimage.distance_transform_edt(m > 0.5) / self.u(5.0), 0, 1)
        ridge = np.broadcast_to(ridge, m.shape) * (0.4 + 0.6 * np.sqrt(prof * (2 - prof)))
        self.paint(ln, m, hexrgb(color), T, ridge.astype(np.float32), metal, box)

    def text(self, line, font, px, cx, baseline, t0, t1, color, metal=0.0, outline=GOLD, needle=True,
             tracking=0.0):
        """One line of text sewn in satin from left to right between t0 and t1, with a split-stitch outline."""
        f = ImageFont.truetype(font, max(int(self.u(px)), 4))
        probe = ImageDraw.Draw(Image.new("L", (4, 4)))
        if tracking:
            widths = [probe.textlength(c, font=f) for c in line]
            w = sum(widths) + self.u(tracking) * (len(line) - 1)
        else:
            w = probe.textlength(line, font=f)
        x_left = self.u(cx) - w / 2.0
        box = (max(int(self.u(baseline - 1.15 * px)), 0), min(int(self.u(baseline + 0.45 * px)), self.H),
               max(int(x_left - self.u(10)), 0), min(int(x_left + w + self.u(10)), self.W))
        y0, y1, x0, x1 = box
        im = Image.new("L", (x1 - x0, y1 - y0), 0)
        d = ImageDraw.Draw(im)
        if tracking:
            x = x_left - x0
            for c, cw in zip(line, widths):
                d.text((x, self.u(baseline) - y0), c, font=f, fill=255, anchor="ls")
                x += cw + self.u(tracking)
        else:
            d.text((x_left - x0, self.u(baseline) - y0), line, font=f, fill=255, anchor="ls")
        m = np.asarray(im, np.float32) / 255.0
        xs, ys = self.coords(box)
        v = (xs * self.sc - x_left) / max(w, 1.0)
        T = np.broadcast_to(t0 + (t1 - t0) * np.clip(v, 0, 1), m.shape)
        ridge = 0.5 + 0.5 * np.sqrt(np.abs(np.sin((xs * 0.55 - ys * 0.83) * (np.pi / 3.7))))
        ridge = np.broadcast_to(ridge, m.shape).copy()
        col = np.broadcast_to(hexrgb(color), m.shape + (3,)).copy()
        met = np.full(m.shape, float(metal), np.float32)
        if metal:
            shade = np.clip((ys - (baseline - 0.75 * px)) / (0.95 * px), 0, 1)
            col = (hexrgb(GOLD) * (1 - shade[..., None]) + hexrgb(GOLD_DEEP) * shade[..., None]) * np.ones_like(col)
        if outline:
            k = max(int(round(self.u(px * 0.035))), 2)
            edge = np.clip(m - ndimage.grey_erosion(m, size=(k, k)), 0, 1)
            if metal:
                col = col * (1.0 - 0.30 * edge[..., None])
            else:
                col = col * (1 - edge[..., None]) + hexrgb(outline) * edge[..., None]
                met = np.maximum(met, edge)
        prof = np.clip(ndimage.distance_transform_edt(m > 0.5) / self.u(px * 0.04), 0, 1)
        ridge = ridge * (0.45 + 0.55 * np.sqrt(prof * (2 - prof)))
        self.paint("base", m, col, T, ridge.astype(np.float32), met, box)
        if needle:
            yb = baseline - 0.30 * px
            self.tracks.append(Track([np.array([[x_left / self.sc, yb], [(x_left + w) / self.sc, yb]])], t0, t1,
                                     GOLD if metal else color))

    def pill(self, label, cx, top, t0, t1):
        """The expression's label in a pill of its exact colour (as on the campaign website), sewn left to
        right: the pill in satin of the colour, the capitals in ivory over it."""
        color = B.EXPRESSION_COLORS[label]
        px = 30.0
        f = ImageFont.truetype(F_LABEL, max(int(self.u(px)), 4))
        probe = ImageDraw.Draw(Image.new("L", (4, 4)))
        text = label.upper()
        track = self.u(px * 0.22)
        widths = [probe.textlength(c, font=f) for c in text]
        tw = (sum(widths) + track * (len(text) - 1)) / self.sc
        w, h = tw + 2.2 * px, 1.9 * px
        x0d, y0d = cx - w / 2, top
        poly = []
        r = h / 2
        for a in np.linspace(90, 270, 24):
            poly.append((x0d + r + r * math.cos(math.radians(a)), y0d + r - r * math.sin(math.radians(a))))
        for a in np.linspace(-90, 90, 24):
            poly.append((x0d + w - r + r * math.cos(math.radians(a)), y0d + r - r * math.sin(math.radians(a))))
        self.fill_poly(np.array(poly), color, t0, t1, sweep="right")
        c = hexrgb(color)
        ink = FABRIC if 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] > 0.55 else IVORY   # readable on the pill
        self.text(text, F_LABEL, px, cx, top + h / 2 + 0.36 * px, t0 + 0.15, t1 + 0.15, ink, outline=None,
                  needle=False, tracking=px * 0.22)
        self.cord(Track([np.vstack([np.array(poly), np.array(poly[:1])])], t0, t1, GOLD), width=4.0)
        return y0d + h


def build(sc):
    """The whole embroidery, every element on the plan."""
    t_start = time.time()
    C = Cloth(sc)
    P = PLAN
    # the song title, small, in gold (the opening)
    C.text(SONG, F_SERIF_I, SONG_PX, 1280.0, SONG_Y, P["song_title"][0], P["song_title"][1], GOLD, metal=1.0)
    # the nine symbols round the arch, in their exact colours, couched with gold
    for i, (t0, t1) in enumerate(P["symbols"]):
        C.satin_line(Track(sym_strokes(i), t0, t1, B.EXPRESSION_COLORS[B.LABELS[i]]), SYM_W,
                     B.EXPRESSION_COLORS[B.LABELS[i]])
    # the two expressions of this song: label pill, then the exact words in ivory silk outlined in gold
    for label, key in (("Compliment", "compliment"), ("Gratitude", "gratitude")):
        t0, t1 = P[key]
        top = BLOCKS[label]
        lines = PW.EXPRESSIONS[PW.LABELS.index(label)]["lines"]
        below = C.pill(label, 1280.0, top, t0, t0 + 1.2)
        n = sum(len(l) for l in lines)
        tt = t0 + 1.3
        for j, line in enumerate(lines):
            dur = (t1 - t0 - 1.3) * len(line) / n
            C.text(line, F_SERIF_I, 92.0, 1280.0, below + 105.0 + 112.0 * j, tt, tt + dur, IVORY, outline=GOLD)
            tt += dur
    # a garland of nine small hearts in the nine colours
    for i, (t0, t1) in enumerate(P["garland"]):
        x = 1280.0 + (i - 4) * 150.0
        poly = heart_poly(x, GARLAND_Y, 70.0)
        tr = Track([np.vstack([poly, poly[:1]])], t0, t0 + 0.7 * (t1 - t0), GOLD)
        C.cord(tr, width=5.0)
        C.fill_poly(poly, B.EXPRESSION_COLORS[B.LABELS[i]], t0 + 0.6 * (t1 - t0), t1 + 0.4)
    # the thanks rise: a gold cord from the Gratitude's words up the cloth to the Gratitude's symbol
    gx, gy = sym_center(1)
    link = smooth_path([(1080.0, BLOCKS["Gratitude"] + 20.0), (560.0, 2260.0), (180.0, 2000.0), (150.0, 1450.0),
                        (175.0, 900.0), (gx - 120.0, gy + 30.0), (gx - 62.0, gy + 8.0)])
    C.cord(Track([link], P["link"][0], P["link"][1], GOLD), width=7.0)
    # the emblem: gold cord round the two hearts, then satin in its exact colours, part by part
    hl = logo_xy(B.heart_outline((-0.5, 0.0), n=160)[::-1])
    hr = logo_xy(B.heart_outline((0.5, 0.0), n=160))
    for h in (hl, hr):
        C.cord(Track([h], P["hearts"][0], P["hearts"][1] - 0.05, GOLD), width=9.0)
    emblem(C, P["fills"])
    # the concert title in gold thread
    for (t0, t1), line, yy, px in zip(P["title"], TITLE_LINES, TITLE_Y, TITLE_PX):
        C.text(line, F_SERIF_I, px, 1280.0, yy, t0, t1, GOLD, metal=1.0)
    # the gold border round the medallion, sewn both ways from the foot to the head, and four gold hearts
    x0, y0, x1, y1 = BORDER
    r = 60.0
    left = smooth_path([(1280.0, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r), (x0 + r, y0), (1280.0, y0)], 600)
    right = left.copy()
    right[:, 0] = 2560.0 - right[:, 0]
    for p in (left, right):
        C.cord(Track([p], P["border"][0], P["border"][1], GOLD), width=8.0)
    for (cx, cy) in ((x0 + 46, y0 + 50), (x1 - 46, y0 + 50), (x0 + 46, y1 - 40), (x1 - 46, y1 - 40)):
        C.fill_poly(heart_poly(cx, cy, 42.0), GOLD, P["corners"][0], P["corners"][1], ln="top", metal=1.0)
    print(f"built the cloth in {time.time() - t_start:.1f}s", flush=True)
    return C


def emblem(C, win):
    """The emblem's parts in satin, in the exact colours of brand.logo_rgba, each sewn in its own window."""
    hpx = C.u(EMBLEM_H)
    logo = B.logo_rgba(height=hpx, pad=0.06, ss=2).astype(np.float32) / 255.0
    lh, lw = logo.shape[:2]
    ox = int(round(C.u(EMBLEM_C[0]) - lw / 2.0))
    oy = int(round(C.u(EMBLEM_C[1]) - lh / 2.0))
    box = (oy, oy + lh, ox, ox + lw)
    xs, ys = C.coords(box)
    pk = EMBLEM_H / B.A_H
    ux = (xs - EMBLEM_C[0]) / pk
    uy = (EMBLEM_C[1] - ys) / pk + B.A_YC
    T = np.full((lh, lw), NEVER, np.float32)
    how = dict(heart_r="up", heart_l="up", ring="round", globe="down", grid="across", branch_l="up", branch_r="up")
    for part in ("heart_r", "heart_l", "ring", "globe", "grid", "branch_l", "branch_r"):
        pa = B.logo_rgba(height=hpx, pad=0.06, parts=[part], ss=2)[..., 3].astype(np.float32) / 255.0
        t0, t1 = win[part]
        h = how[part]
        if h == "up":
            v = np.clip(uy / B.A_H, 0, 1)
        elif h == "down":
            v = np.clip((B.GC[1] + B.RG - uy) / (2 * B.RG), 0, 1)
        elif h == "round":
            v = (np.arctan2(uy - B.GC[1], ux - B.GC[0]) / (2 * np.pi)) % 1.0
        else:
            v = np.clip((ux - (B.GC[0] - B.RG)) / (2 * B.RG), 0, 1)
        v = np.broadcast_to(v, (lh, lw))
        sel = pa > 0.5
        T[sel] = (t0 + (t1 - t0) * v)[sel]
    m = logo[..., 3]
    ridge = 0.6 + 0.4 * np.sqrt(np.abs(np.sin((xs * 0.8 + ys * 0.6) * (np.pi / 4.3))))
    prof = np.clip(ndimage.distance_transform_edt(m > 0.5) / C.u(5.0), 0, 1)
    ridge = np.broadcast_to(ridge, m.shape) * (0.4 + 0.6 * np.sqrt(prof * (2 - prof)))
    C.paint("base", m, logo[..., :3], T, ridge.astype(np.float32), 0.0, box)


def fabric(sc):
    """The silk: twill, slubs, a damask of small hearts (in the sheen) and a very gentle drape."""
    W, H = int(DW * sc), int(DH * sc)
    rng = np.random.default_rng(8)
    xs = np.arange(W, dtype=np.float32)[None, :] / sc
    ys = np.arange(H, dtype=np.float32)[:, None] / sc
    twill = 0.5 + 0.5 * np.sin((xs + ys) * (2 * np.pi / 4.67))
    slub_x = ndimage.gaussian_filter1d(rng.standard_normal(W).astype(np.float32), 1.3 * sc)
    slub_y = ndimage.gaussian_filter1d(rng.standard_normal(H).astype(np.float32), 1.3 * sc)
    slub = 0.5 * slub_x[None, :] / (slub_x.std() + 1e-6) + 0.5 * slub_y[:, None] / (slub_y.std() + 1e-6)
    fine = ndimage.gaussian_filter(rng.standard_normal((H, W)).astype(np.float32), 0.8 * sc)
    fine /= fine.std() + 1e-6
    drape = ndimage.gaussian_filter(rng.standard_normal((int(DH / 10.7), int(DW / 10.7))).astype(np.float32), 9.0)
    drape = np.asarray(Image.fromarray(drape / (np.abs(drape).max() + 1e-6)).resize((W, H), Image.BICUBIC))
    dam = Image.new("L", (W, H), 0)
    dd = ImageDraw.Draw(dam)
    hs = B.heart_shape(60)
    step = 96.0 * sc
    size = 30.0 * sc
    for r in range(int(H / step * 2) + 3):
        for c in range(int(W / step) + 2):
            cx = (c + 0.5 * (r % 2)) * step
            cy = r * step * 0.5
            dd.polygon([(cx + size * p[0], cy - size * p[1]) for p in hs], fill=255)
    damask = np.asarray(dam.filter(ImageFilter.GaussianBlur(1.0 * sc)), np.float32) / 255.0
    del dam
    tone = 1.0 + 0.05 * (twill - 0.5) + 0.035 * slub + 0.03 * fine + 0.10 * drape
    del fine, slub
    rgb = hexrgb(FABRIC)[None, None, :] * tone[..., None]
    sheen = np.clip(0.35 + 0.45 * twill * (1.0 - 0.6 * damask) + 0.55 * damask + 0.2 * drape, 0.0, 1.6)
    return rgb.astype(np.float32), sheen.astype(np.float32)


# ------------------------------------------------------------------------------------------------ the camera
def camera_keys(tracks):
    """(t, cx, cy, zoom) keys: close on the needle while it sews, gliding between the pieces."""
    P = PLAN
    K = [(0.0, 1280.0, SONG_Y - 40.0, 1.95), (P["song_title"][1], 1280.0, SONG_Y - 30.0, 2.05)]
    for i, (t0, t1) in enumerate(P["symbols"]):
        cx, cy = sym_center(i)
        K.append((t0 + 0.35, cx, cy, 1.75))
        K.append((t1, cx, cy, 1.75))
    K += [(44.5, 1280.0, 680.0, 1.08), (47.0, 1280.0, 720.0, 1.05)]
    blk = BLOCKS["Compliment"] + 120.0
    K += [(P["compliment"][0], 1280.0, blk, 1.55), (P["compliment"][1] + 4.0, 1280.0, blk + 10.0, 1.62)]
    K += [(P["garland"][0][0], 1280.0, 2340.0, 1.35), (P["garland"][-1][1], 1280.0, 2360.0, 1.38)]
    gb = BLOCKS["Gratitude"] + 120.0
    K += [(P["gratitude"][0], 1280.0, gb, 1.55), (P["gratitude"][1] + 6.0, 1280.0, gb + 10.0, 1.65)]
    link = [tr for tr in tracks if abs(tr.t0 - P["link"][0]) < 1e-6][0]
    for t in np.linspace(P["link"][0] + 0.5, P["link"][1], 8):
        h = link.head(min(t, link.t1))
        K.append((float(t), 0.55 * h[0] + 0.45 * 700.0, h[1], 1.45))
    K += [(P["link"][1] + 2.5, 900.0, 620.0, 1.35), (P["hearts"][0], 1280.0, 640.0, 1.38),
          (P["fills"]["branch_r"][1], 1280.0, 650.0, 1.32)]
    K += [(P["title"][0][0], 1280.0, 900.0, 1.40), (P["title"][1][1] + 2.0, 1280.0, 880.0, 1.35)]
    K += [(P["border"][0] - 1.0, 1280.0, 720.0, 1.0), (P["corners"][1] + 1.0, 1280.0, 716.0, 1.0),
          (MUSIC - 6.0, 1280.0, 695.0, 1.05), (MUSIC + 1.0, 1280.0, 700.0, 1.04), (TOTAL, 1280.0, 706.0, 1.03)]
    K.sort(key=lambda k: k[0])
    out = []
    for k in K:
        if out and k[0] - out[-1][0] < 0.25:
            continue
        out.append(k)
    return np.array(out, np.float64)


class Camera:
    def __init__(self, tracks):
        k = camera_keys(tracks)
        self.k = k
        self.f = [PchipInterpolator(k[:, 0], k[:, j]) for j in (1, 2, 3)]

    def __call__(self, t):
        t = float(np.clip(t, self.k[0, 0], self.k[-1, 0]))
        cx, cy, z = (float(f(t)) for f in self.f)
        vw, vh = DW / z, VH / z
        return float(np.clip(cx, vw / 2, DW - vw / 2)), float(np.clip(cy, vh / 2, DH - vh / 2)), z


# ------------------------------------------------------------------------------------------------ one frame
class Renderer:
    def __init__(self, proxy=False):
        self.OW, self.OH = (960, 540) if proxy else (3840, 2160)
        self.sc = 0.6 if proxy else 2.25
        self.k = self.OH / 1080.0
        C = build(self.sc)
        self.tracks = C.tracks
        self.camera = Camera(self.tracks)
        self.chan = {}

        def put(name, arr):
            self.chan[name] = Image.fromarray(np.ascontiguousarray(arr, np.float32), "F")

        for ln, L in C.L.items():
            a = L["a"]
            for c in range(3):
                put(f"{ln}_alb{c}", L["alb"][..., c] * a)
            L["alb"] = None
            put(f"{ln}_T", np.where(a > 0.02, L["T"], NEVER))
            L["T"] = None
            put(f"{ln}_r", L["r"] * a)
            L["r"] = None
            put(f"{ln}_m", L["m"] * a)
            L["m"] = None
            put(f"{ln}_a", a)
            L["a"] = None
        del C
        frgb, sheen = fabric(self.sc)
        for c in range(3):
            put(f"fab{c}", frgb[..., c])
        del frgb
        put("sheen", sheen)
        del sheen
        self.yy, self.xx = np.mgrid[0:self.OH, 0:self.OW].astype(np.float32)
        self.f_sign = ImageFont.truetype(F_SIGN, int(36 * self.k))
        rng = np.random.default_rng(3)
        self.motes = rng.random((9, 5)).astype(np.float32)
        self.vign = (1.0 - 0.30 * ((self.xx / self.OW - 0.5) ** 2 * 1.6 + (self.yy / self.OH - 0.5) ** 2 * 2.2))
        self.last_beats = DOWNBEATS

    def view(self, t):
        cx, cy, z = self.camera(t)
        vw, vh = DW / z, VH / z
        s = self.sc
        return ((cx - vw / 2) * s, (cy - vh / 2) * s, (cx + vw / 2) * s, (cy + vh / 2) * s), (cx, cy, z)

    def get(self, name, box, nearest=False):
        im = self.chan[name].resize((self.OW, self.OH), Image.NEAREST if nearest else Image.BILINEAR, box=box,
                                    reducing_gap=None if nearest else 2.0)
        return np.asarray(im, np.float32)

    def to_screen(self, p, cam):
        cx, cy, z = cam
        return ((p[0] - cx) * z + DW / 2) * self.OW / DW, ((p[1] - cy) * z + VH / 2) * self.OH / VH

    def glint(self, t):
        """The gold's sparkle on the downbeats, as strong as the music is loud."""
        g = 0.0
        i = int(np.searchsorted(DOWNBEATS, t))
        for b in DOWNBEATS[max(i - 3, 0):i]:
            g += (0.12 + 0.45 * loud(b)) * math.exp(-(t - b) / 0.45)
        return g

    def shimmer(self, t):
        """The finale: a band of light sweeps across the gold, one sweep every four downbeats, as strong as
        the music (178 s to the end of the music, fading out into the hold)."""
        t0, t1 = PLAN["border"][1] + 2.0, MUSIC + 3.0
        if not t0 <= t <= t1:
            return 0.0
        i = int(np.searchsorted(DOWNBEATS, t)) - 1
        j = i - (i % 4)
        if j < 0 or j + 4 >= len(DOWNBEATS):
            return 0.0
        a, b = DOWNBEATS[j], DOWNBEATS[j + 4]
        u = (t - a) / max(b - a, 1e-3)
        pos = -0.25 * self.OW + u * 1.5 * self.OW + 0.35 * (self.yy - self.OH / 2)
        k = (0.4 + 1.2 * loud(t)) * float(ss(t0, t0 + 2.0, t)) * (1.0 - float(ss(MUSIC - 2.0, t1, t)))
        return k * np.exp(-((self.xx - pos) / (0.10 * self.OW)) ** 2)

    def frame(self, t):
        OW, OH, k = self.OW, self.OH, self.k
        box, cam = self.view(t)
        X, Y = self.xx, self.yy
        L = loud(t)
        # the light: a warm pool drifting slowly over the silk; it rises with the music and opens at the finale
        lx = OW * (0.5 + 0.22 * math.sin(t * 0.045 + 1.2))
        ly = OH * (0.25 + 0.08 * math.sin(t * 0.07))
        spread = 0.55 + 0.20 * float(ss(PLAN["finale"], PLAN["finale"] + 8.0, t))
        pool = np.exp(-(((X - lx) / (OW * spread)) ** 2 + ((Y - ly) / (OH * (spread + 0.2))) ** 2))
        level = 0.88 + 0.22 * L
        expo = (0.45 + 0.55 * float(ss(0.0, 5.0, t))) * level
        bt = self.glint(t)
        wave = self.shimmer(t)
        warm = hexrgb("#ffe2b0")
        fab = np.stack([self.get(f"fab{c}", box) for c in range(3)], -1)
        sheen = self.get("sheen", box)
        img = fab * (0.55 + 0.75 * pool)[..., None] + warm * (0.10 * sheen * pool ** 2)[..., None]
        shadow_src = np.zeros((OH, OW), np.float32)
        glow = np.zeros((OH, OW, 3), np.float32)
        for ln in ("base", "top"):
            a = self.get(f"{ln}_a", box)
            if a.max() <= 0.0:
                continue
            T = self.get(f"{ln}_T", box, nearest=True)
            shown = ss(0.0, 0.05, t - T) * (T < NEVER / 2)
            aa = a * shown
            if aa.max() <= 0.0:
                continue
            fresh = np.exp(-np.maximum(t - T, 0.0) / 0.22) * (t >= T)
            inv = 1.0 / np.maximum(a, 1e-4)
            alb = np.stack([self.get(f"{ln}_alb{c}", box) for c in range(3)], -1) * inv[..., None]
            r = self.get(f"{ln}_r", box) * inv
            m = self.get(f"{ln}_m", box) * inv
            shadow_src = np.maximum(shadow_src, aa)
            lit = alb * (0.66 + 0.55 * pool)[..., None] * (0.35 + 0.75 * r)[..., None]
            spec = (0.10 + 0.55 * m) * (r ** 6) * (0.35 + 0.9 * pool) * (1.0 + bt + 2.5 * fresh + wave)
            col = lit + warm * spec[..., None] + alb * (0.18 * (1 - m) * r ** 3 * pool)[..., None]
            img = img * (1.0 - aa[..., None]) + col * aa[..., None]
            glow += warm * (spec * aa * m)[..., None] * 0.6 + alb * (0.25 * fresh * aa)[..., None]
        # thread shadows on the silk (half size: soft anyway)
        s2 = shadow_src[::2, ::2]
        sh = ndimage.gaussian_filter(np.roll(np.roll(s2, int(round(1.5 * k)), 0), int(round(k)), 1), 1.25 * k)
        sh = np.asarray(Image.fromarray(sh).resize((OW, OH), Image.BILINEAR))
        img = img * (1.0 - 0.45 * np.clip(sh - shadow_src, 0, 1))[..., None]
        # bloom of the glints (quarter size)
        q = glow[::4, ::4]
        g = ndimage.gaussian_filter(q, (1.5 * k, 1.5 * k, 0)) + 0.5 * ndimage.gaussian_filter(q, (5.5 * k, 5.5 * k, 0))
        g = np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(g[..., c])).resize((OW, OH), Image.BILINEAR))
                      for c in range(3)], -1)
        img = img + g * 0.55
        # the thanks arrive: a soft warm light opens on the Gratitude's symbol when the cord reaches it
        ta = PLAN["link"][1]
        if ta - 0.2 <= t <= ta + 4.0:
            sx, sy = self.to_screen(sym_center(1), cam)
            kk = float(ss(ta - 0.2, ta + 0.4, t)) * (1.0 - float(ss(ta + 0.8, ta + 4.0, t)))
            rr = 170.0 * cam[2] * OW / DW
            img = img + hexrgb("#ffd79a") * (0.35 * kk * np.exp(-((X - sx) ** 2 + (Y - sy) ** 2) / (rr * rr)))[..., None]
        # a few warm motes of light floating in front of the cloth, far out of focus
        for i, mo in enumerate(self.motes):
            mx = (mo[0] * OW + (10 + 16 * mo[2]) * k * t) % (OW + 240 * k) - 120 * k
            my = (mo[1] * OH - (6 + 9 * mo[3]) * k * t) % (OH + 240 * k) - 120 * k
            rr = (14.0 + 22.0 * mo[4]) * k
            x0, x1 = int(max(mx - 3 * rr, 0)), int(min(mx + 3 * rr, OW))
            y0, y1 = int(max(my - 3 * rr, 0)), int(min(my + 3 * rr, OH))
            if x1 <= x0 or y1 <= y0:
                continue
            kk = (0.05 + 0.04 * math.sin(t * 0.9 + 2 * i)) * np.exp(
                -((X[y0:y1, x0:x1] - mx) ** 2 + (Y[y0:y1, x0:x1] - my) ** 2) / (rr * rr))
            img[y0:y1, x0:x1] += hexrgb("#ffcf96") * kk[..., None]
        img = np.clip(img * (self.vign * expo)[..., None], 0.0, 1.0)
        pic = Image.fromarray((img * 255 + 0.5).astype(np.uint8), "RGB")
        self.overlay(pic, t, cam)
        return pic

    def needle(self, d, sd, x, y, ang, thread, cam, t, n):
        """A polished needle rising from the cloth at (x, y), its thread running back up from the eye."""
        z, k = cam[2], self.k
        L = 120.0 * z * self.OW / DW
        a = ang + math.radians(-38.0)
        ex, ey = x - L * math.cos(a), y - L * math.sin(a) - 0.35 * L
        sd.line([(x + 6 * k, y + 8 * k), (ex + 22 * k, ey + 40 * k)], fill=(0, 0, 0, 90), width=max(int(4 * z * k), 3))
        tx, ty = ex - 0.2 * L, -60.0 * k
        pts = [(ex + (tx - ex) * u + 40 * math.sin(u * math.pi) * z * k, ey + (ty - ey) * u ** 1.3)
               for u in np.linspace(0, 1, 30)]
        tc = tuple(int(255 * v) for v in hexrgb(thread))
        d.line(pts, fill=tc + (235,), width=max(int(2.2 * z * k), 2), joint="curve")
        w = max(int(3.2 * z * k), 3)
        d.line([(x, y), (ex, ey)], fill=(70, 70, 78, 255), width=w + 2)
        d.line([(x, y), (ex, ey)], fill=(205, 208, 215, 255), width=w)
        d.line([(x + 0.02 * (ex - x), y), (x + 0.75 * (ex - x), y + 0.75 * (ey - y) - 1)], fill=(255, 255, 250, 255),
               width=max(w // 2, 1))
        r = 3.5 * z * k * (0.8 + 0.2 * math.sin(t * 40.0 + n))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 248, 225, 215))

    def overlay(self, pic, t, cam):
        ov = Image.new("RGBA", pic.size, (0, 0, 0, 0))
        sdw = Image.new("RGBA", pic.size, (0, 0, 0, 0))
        d, sd = ImageDraw.Draw(ov), ImageDraw.Draw(sdw)
        n = 0
        for tr in self.tracks:
            h = tr.head(t)
            if h is None:
                continue
            x, y = self.to_screen(h[:2], cam)
            if -200 < x < self.OW + 200 and -200 < y < self.OH + 400:
                self.needle(d, sd, x, y, h[2], tr.thread, cam, t, n)
            n += 1
        if n:
            sdw = sdw.filter(ImageFilter.GaussianBlur(4 * self.k))
            pic.paste(sdw, (0, 0), sdw)
            mot = ov.filter(ImageFilter.GaussianBlur(0.6 * self.k))
            pic.paste(mot, (0, 0), mot)
        # the signature: the song title, small, bottom right, on every frame
        sig = Image.new("RGBA", pic.size, (0, 0, 0, 0))
        ImageDraw.Draw(sig).text((self.OW - 56 * self.k, self.OH - 40 * self.k), SONG, font=self.f_sign,
                                 fill=(255, 236, 205, 225), anchor="rs")
        shadow = sig.filter(ImageFilter.GaussianBlur(3 * self.k))
        sh = Image.new("RGBA", pic.size, (20, 4, 14, 0))
        sh.putalpha(shadow.getchannel("A").point(lambda v: int(v * 0.8)))
        pic.paste(sh, (int(2 * self.k), int(3 * self.k)), sh)
        pic.paste(sig, (0, 0), sig)


def write_cues(path):
    """The film's own events as show cues: name, start in seconds, start as a 60 fps timecode."""
    P = PLAN
    ev = [("Song title sewn", P["song_title"][0])]
    ev += [(f"Symbol {i + 1} {B.LABELS[i]}", t0) for i, (t0, _) in enumerate(P["symbols"])]
    ev += [("Compliment", P["compliment"][0]), ("Garland of hearts", P["garland"][0][0]),
           ("Gratitude", P["gratitude"][0]), ("Thanks rise to the arch", P["link"][0]),
           ("Gratitude symbol lit", P["link"][1]), ("Emblem hearts", P["hearts"][0]),
           ("Concert title", P["title"][0][0]), ("Gold border, finale", P["border"][0]),
           ("Music ends, calm hold", MUSIC), ("End of hold", TOTAL)]

    def tc(s):
        f = int(round(s * FPS))
        return f"{f // (3600 * FPS):02d}:{f // (60 * FPS) % 60:02d}:{f // FPS % 60:02d}:{f % FPS:02d}"

    import csv
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["name", "start_seconds", "start_timecode_60fps"])
        for n, s in ev:
            w.writerow([n, f"{s:.3f}", tc(s)])
    print("wrote", path, len(ev), "cues")


def write_section_cues(out_dir):
    """Fallback for the music sync's own exports: cues.csv (show software) and cues.py (engine/live.py) from the
    measured sections kept in timing.json, in the same formats as tools/music_sync/cues.py."""
    import csv
    os.makedirs(out_dir, exist_ok=True)
    secs = [(s["name"], float(s["start"])) for s in TIMING["sections"]]

    def tc(x):
        f = int(round(x * FPS))
        return f"{f // (3600 * FPS):02d}:{f // (60 * FPS) % 60:02d}:{f // FPS % 60:02d}:{f % FPS:02d}"

    with open(os.path.join(out_dir, "cues.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["name", "start_seconds", "start_timecode_60fps"])
        for n, x in secs:
            w.writerow([n, f"{x:.4f}", tc(x)])
    lines = ['"""Suggested live section cues (fallback from timing.json; unverified until reviewed)."""',
             "# Source: 08 Out of Heaven, Favor From God (ensemble, backdrop timing).mp3",
             f"TOTAL = {MUSIC}", "CUES = ["] + [f"    ({n!r}, {x}, None)," for n, x in secs] + ["]", ""]
    with open(os.path.join(out_dir, "cues.py"), "w") as fh:
        fh.write("\n".join(lines))
    print("wrote section cues to", out_dir, len(secs))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proxy", action="store_true", help="960x540 for checking (default: native 3840x2160)")
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--out", default="")
    ap.add_argument("--crf", default="")
    ap.add_argument("--plan", action="store_true", help="print the event plan and exit")
    ap.add_argument("--cues", default="", help="write the film's own event cues (csv) and exit")
    ap.add_argument("--section-cues", default="", help="write cues.csv and cues.py from timing.json's sections")
    a = ap.parse_args()
    if a.plan:
        print(json.dumps(PLAN, indent=1))
        return
    if a.cues or a.section_cues:
        if a.cues:
            write_cues(a.cues)
        if a.section_cues:
            write_section_cues(a.section_cues)
        return
    R = Renderer(proxy=a.proxy)
    if a.stills:
        os.makedirs(a.outdir, exist_ok=True)
        for s in a.stills.split(","):
            t0 = time.time()
            R.frame(float(s)).save(os.path.join(a.outdir, f"t{float(s):06.2f}.png"))
            print(f"still {s} in {time.time() - t0:.2f}s", flush=True)
        return
    f0, f1 = a.range
    crf = a.crf or ("12" if a.proxy else "9")      # near lossless parts: the joined film gets one final encode
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{R.OW}x{R.OH}", "-r", str(FPS),
           "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset",
           "medium" if a.proxy else "slow", "-crf", crf, "-pix_fmt", "yuv420p", "-g", "120", "-color_primaries",
           "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", "-movflags", "+faststart", a.out]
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
