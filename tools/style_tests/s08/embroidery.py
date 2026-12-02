"""Song 08, Out of Heaven, Favor From God: 15 second style test "Mother's Embroidery" (2026-12-02).

Anthony's direction for songs 1 to 9 (2026-12-01, refined 2026-12-02): every song its own visual style, medium,
palette and motion, each clearly conveying the concert and the Words of Mother's Love; calm, not theatrical.
This song's medium is textile: a close-up of rich plum damask silk, and a needle sewing, as if by Mother's
hands, the nine practice symbols in their exact campaign colours (silk satin couched with gold), the emblem
(gold cord outlines, then satin in the emblem's exact colours) and the concert's title in gold thread.

Music: the chosen concert recording (catalog s08, ensemble) from 0:14.0 to 0:29.0, the first full statement of
the main theme. Clip time t = recording time minus 14.0. Measured beats (librosa): 0.40 1.07 1.75 2.40 3.05 3.64
4.24 4.81 5.54 6.33 7.11 7.81 8.53 9.28 10.06 10.91 11.67 12.44 13.21 14.00 14.76.

   0.40 to 6.3   one symbol sewn on each beat, left to right round an arch (Greeting ... Compliment); the
                 camera, close, follows the needle
   6.33 to 7.8   two needles lay gold cord round the emblem's two hearts; the camera draws back
   7.81 to 10.1  the hearts, the globe, its grid and the olive branches fill in satin, in the emblem's colours
   9.28 to 11.67 the title is sewn in gold thread: "The Words of Mother's Love That Bring Peace"
  11.67 to 15.0  the whole piece is read; the light moves slowly over the silk; a glint on the accent at 14.00
The song title rests small in the top left corner throughout.

Pure numpy and PIL on the CPU (cloud): no graphics context.

    python tools/style_tests/s08/embroidery.py --stills 0.5,3,6.6,9,12,14.6 --outdir out/stills
    python tools/style_tests/s08/embroidery.py --range 0 150 --out part00.mp4
"""
import argparse
import math
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from p3d import brand as B  # noqa: E402
from p3d import brand_symbols as BS  # noqa: E402

FPS = 60
TOTAL = 15.0
NFRAMES = int(round(TOTAL * FPS))
OW, OH = 1920, 1080                 # output picture
DW, DH = 2560.0, 1440.0             # design canvas (units)
SC = 1.5                            # internal pixels per design unit (3840 x 2160)
IW, IH = int(DW * SC), int(DH * SC)
FONTS = os.path.join(ROOT, "fonts")
F_TITLE = os.path.join(FONTS, "cormorant-garamond-latin-700-italic.ttf")
F_SIGN = os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf")

BEATS = [0.40, 1.07, 1.75, 2.40, 3.05, 3.64, 4.24, 4.81, 5.54, 6.33, 7.11, 7.81, 8.53, 9.28, 10.06, 10.91, 11.67,
         12.44, 13.21, 14.00, 14.76]
HEARTS = (6.33, 7.81)
FILLS = (7.81, 10.06)
TITLE_T = (9.28, 11.67)
ACCENTS = [0.40, 4.81, 5.54, 7.81, 8.53, 10.91, 11.67, 14.00]

SONG = "Out of Heaven, Favor From God"
TITLE_LINES = ["The Words of Mother’s Love", "That Bring Peace"]

FABRIC = "#3e0f2c"                  # deep plum wine silk
GOLD, GOLD_DEEP = "#F1C665", "#A8741F"
EMBLEM_C, EMBLEM_H = (1280.0, 600.0), 430.0
ARCH_C, ARCH_RX, ARCH_RY = (1280.0, 650.0), 900.0, 470.0
SYM_SIZE, SYM_W = 150.0, 10.0
TITLE_Y, TITLE_PX = (1000.0, 1125.0), (118.0, 88.0)


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def ss(a, b, x):
    u = np.clip((np.asarray(x, np.float32) - a) / max(b - a, 1e-6), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


# ------------------------------------------------------------------------------------------ the layout
def sym_center(i):
    th = math.radians(200.0 - 220.0 * i / 8.0)          # round the arch, left to right over the top
    return ARCH_C[0] + ARCH_RX * math.cos(th), ARCH_C[1] - ARCH_RY * math.sin(th)


def sym_strokes(i):
    """Symbol i's strokes in design units (y down), in sewing order."""
    cx, cy = sym_center(i)
    return [np.stack([cx + SYM_SIZE * s[:, 0], cy - SYM_SIZE * s[:, 1]], axis=1) for s in BS.strokes(B.LABELS[i])]


def logo_xy(p):
    """Logo working units (tip at y 0, y up) to design units."""
    p = np.asarray(p, np.float64)
    k = EMBLEM_H / B.A_H
    return np.stack([EMBLEM_C[0] + k * p[:, 0], EMBLEM_C[1] - k * (p[:, 1] - B.A_YC)], axis=1)


def heart_paths():
    left = logo_xy(B.heart_outline((-0.5, 0.0), n=160)[::-1])
    right = logo_xy(B.heart_outline((0.5, 0.0), n=160))
    return left, right


def arclen(p):
    return np.r_[0.0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]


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


SYM_TRACKS = [Track(sym_strokes(i), BEATS[i], BEATS[i + 1] - 0.06, B.EXPRESSION_COLORS[B.LABELS[i]])
              for i in range(9)]
_hl, _hr = heart_paths()
HEART_TRACKS = [Track([_hl], HEARTS[0], HEARTS[1] - 0.05, GOLD), Track([_hr], HEARTS[0], HEARTS[1] - 0.05, GOLD)]


# ------------------------------------------------------------------------------------------ building the cloth
class Canvas:
    """Float images at internal resolution: value maps drawn with polygons (no antialiasing; the picture is
    drawn at twice the output size and filtered down)."""

    def __init__(self):
        self.alpha = Image.new("F", (IW, IH), 0.0)
        self.T = Image.new("F", (IW, IH), 99.0)
        self.S = Image.new("F", (IW, IH), 0.0)
        self.da, self.dT, self.dS = (ImageDraw.Draw(im) for im in (self.alpha, self.T, self.S))

    def line(self, pts, width, t_of_s, s_scale=1.0):
        """A thick line along pts (design units), each piece filled with the time it is sewn and its arc
        length (internal pixels)."""
        p = np.asarray(pts, np.float64) * SC
        a = arclen(p)
        w = width * SC / 2.0
        for j in range(len(p) - 1):
            d = p[j + 1] - p[j]
            n = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9) * w
            quad = [tuple(p[j] + n), tuple(p[j + 1] + n), tuple(p[j + 1] - n), tuple(p[j] - n)]
            tv, sv = float(t_of_s(a[j] / SC)), float(a[j] * s_scale)
            self.da.polygon(quad, fill=1.0)
            self.dT.polygon(quad, fill=tv)
            self.dS.polygon(quad, fill=sv)
            if j % 2 == 0:
                bb = (p[j][0] - w, p[j][1] - w, p[j][0] + w, p[j][1] + w)
                self.da.ellipse(bb, fill=1.0)
                self.dT.ellipse(bb, fill=tv)
                self.dS.ellipse(bb, fill=sv)

    def arrays(self):
        return (np.asarray(self.alpha, np.float32), np.asarray(self.T, np.float32), np.asarray(self.S, np.float32))


def fabric():
    """The silk: colour with a fine twill, slubs in the weave, a damask of small hearts in the sheen, and a
    very gentle drape."""
    rng = np.random.default_rng(8)
    y, x = np.mgrid[0:IH, 0:IW].astype(np.float32)
    base = hexrgb(FABRIC)
    twill = 0.5 + 0.5 * np.sin((x + y) * (2 * np.pi / 7.0))
    slub_x = ndimage.gaussian_filter1d(rng.standard_normal(IW).astype(np.float32), 2.0)
    slub_y = ndimage.gaussian_filter1d(rng.standard_normal(IH).astype(np.float32), 2.0)
    slub = 0.5 * slub_x[None, :] / (slub_x.std() + 1e-6) + 0.5 * slub_y[:, None] / (slub_y.std() + 1e-6)
    fine = ndimage.gaussian_filter(rng.standard_normal((IH, IW)).astype(np.float32), 1.2)
    fine /= fine.std() + 1e-6
    drape = ndimage.gaussian_filter(rng.standard_normal((IH // 16, IW // 16)).astype(np.float32), 9.0)
    drape = np.asarray(Image.fromarray(drape / (np.abs(drape).max() + 1e-6)).resize((IW, IH), Image.BICUBIC))
    # damask: small hearts on a diamond lattice, woven in satin (they show only in the sheen)
    dam = Image.new("L", (IW, IH), 0)
    dd = ImageDraw.Draw(dam)
    hs = B.heart_shape(60)
    step = 96.0 * SC
    for r in range(int(IH / step * 2) + 3):
        for c in range(int(IW / step) + 2):
            cx = (c + 0.5 * (r % 2)) * step
            cy = r * step * 0.5
            size = 30.0 * SC
            dd.polygon([(cx + size * p[0], cy - size * p[1]) for p in hs], fill=255)
    damask = np.asarray(dam.filter(ImageFilter.GaussianBlur(1.5 * SC)), np.float32) / 255.0
    tone = 1.0 + 0.05 * (twill - 0.5) + 0.035 * slub + 0.03 * fine + 0.10 * drape
    rgb = base[None, None, :] * tone[..., None]
    sheen = np.clip(0.35 + 0.45 * twill * (1.0 - 0.6 * damask) + 0.55 * damask + 0.2 * drape, 0.0, 1.6)
    return rgb.astype(np.float32), sheen.astype(np.float32)


def build():
    """Two layers of embroidery over the silk: `base` (satin: symbols, emblem, title) and `top` (gold cord
    and couching that lie over the satin). Each: albedo (H, W, 3), alpha, T (when sewn), ridge (thread
    relief 0..1), metal (how much it glints)."""
    t_start = time.time()
    y, x = np.mgrid[0:IH, 0:IW].astype(np.float32)
    layers = {}
    # ---- base: the nine symbols in silk satin
    cv = Canvas()
    col = np.zeros((IH, IW, 3), np.float32)
    sym_id = Image.new("F", (IW, IH), -1.0)
    di = ImageDraw.Draw(sym_id)
    for i, tr in enumerate(SYM_TRACKS):
        for k, l in enumerate(tr.lines):
            cv.line(l, SYM_W, lambda s, k=k, tr=tr: tr.time_of(k, s))
            p = np.asarray(l) * SC
            di.line([tuple(q) for q in p], fill=float(i), width=int(SYM_W * SC + 2), joint="curve")
    a_sym, T_sym, S_sym = cv.arrays()
    sid = np.asarray(sym_id, np.float32)
    for i in range(9):
        col[sid == i] = hexrgb(B.EXPRESSION_COLORS[B.LABELS[i]])
    ridge_sym = 0.45 + 0.55 * np.sqrt(np.abs(np.sin((S_sym + 0.45 * (x - y)) * (np.pi / 5.0))))
    # ---- base: the emblem, part by part in satin, in its exact colours
    hpx = EMBLEM_H * SC
    logo = B.logo_rgba(height=hpx, pad=0.06, ss=2).astype(np.float32) / 255.0
    lh, lw = logo.shape[:2]
    ox = int(round(EMBLEM_C[0] * SC - lw / 2.0))
    oy = int(round(EMBLEM_C[1] * SC - lh / 2.0))
    a_logo = np.zeros((IH, IW), np.float32)
    c_logo = np.zeros((IH, IW, 3), np.float32)
    a_logo[oy:oy + lh, ox:ox + lw] = logo[..., 3]
    c_logo[oy:oy + lh, ox:ox + lw] = logo[..., :3]
    T_logo = np.full((IH, IW), 99.0, np.float32)
    pk = EMBLEM_H / B.A_H * SC
    ux = (x - EMBLEM_C[0] * SC) / pk                      # logo working units
    uy = (EMBLEM_C[1] * SC - y) / pk + B.A_YC
    win = dict(heart_r=(7.81, 8.45, "up"), heart_l=(7.85, 8.50, "up"), ring=(8.45, 8.95, "round"),
               globe=(8.53, 9.10, "down"), grid=(9.00, 9.70, "across"), branch_l=(9.40, 10.06, "up"),
               branch_r=(9.40, 10.06, "up"))
    for part in ("heart_r", "heart_l", "ring", "globe", "grid", "branch_l", "branch_r"):
        pa = B.logo_rgba(height=hpx, pad=0.06, parts=[part], ss=2)[..., 3].astype(np.float32) / 255.0
        m = np.zeros((IH, IW), np.float32)
        m[oy:oy + lh, ox:ox + lw] = pa
        t0, t1, how = win[part]
        sel = m > 0.5
        if how == "up":
            v = np.clip(uy / B.A_H, 0, 1)
        elif how == "down":
            v = np.clip((B.GC[1] + B.RG - uy) / (2 * B.RG), 0, 1)
        elif how == "round":
            v = (np.arctan2(uy - B.GC[1], ux - B.GC[0]) / (2 * np.pi)) % 1.0
        else:
            v = np.clip((ux - (B.GC[0] - B.RG)) / (2 * B.RG), 0, 1)
        T_logo[sel] = (t0 + (t1 - t0) * v)[sel]
    ridge_logo = 0.6 + 0.4 * np.sqrt(np.abs(np.sin((x * 0.80 + y * 0.60) * (np.pi / 6.5))))
    # ---- base: the title in gold thread
    tm = Image.new("L", (IW, IH), 0)
    dt = ImageDraw.Draw(tm)
    T_title = np.full((IH, IW), 99.0, np.float32)
    spans = []
    for j, (line, yy, px) in enumerate(zip(TITLE_LINES, TITLE_Y, TITLE_PX)):
        f = ImageFont.truetype(F_TITLE, int(px * SC))
        w = dt.textlength(line, font=f)
        x0 = IW / 2.0 - w / 2.0
        dt.text((x0, yy * SC), line, font=f, fill=255, anchor="ls")
        spans.append((x0, x0 + w, (yy - px) * SC, (yy + 0.35 * px) * SC))
    a_title = np.asarray(tm, np.float32) / 255.0
    share = [0.66, 0.34]
    tt = TITLE_T[0]
    for (x0, x1, y0, y1), sh in zip(spans, share):
        dur = (TITLE_T[1] - TITLE_T[0]) * sh
        box = (y >= y0) & (y <= y1)
        T_title[box] = (tt + dur * np.clip((x - x0) / (x1 - x0), 0, 1))[box]
        tt += dur
    TITLE_TRACKS[:] = [Track([np.array([[x0 / SC, (y0 + 0.62 * (y1 - y0)) / SC], [x1 / SC, (y0 + 0.62 * (y1 - y0)) / SC]])],
                             t0, t0 + (TITLE_T[1] - TITLE_T[0]) * sh, GOLD)
                       for (x0, x1, y0, y1), sh, t0 in zip(spans, share, (TITLE_T[0], TITLE_T[0] + (TITLE_T[1] - TITLE_T[0]) * share[0]))]
    ridge_title = 0.50 + 0.50 * np.sqrt(np.abs(np.sin((x * 0.55 - y * 0.83) * (np.pi / 5.5))))
    vgrad = np.clip((y - (np.array([s[2] for s in spans]).min())) / 1.0, 0, 1)   # unused placeholder
    del vgrad
    gold = hexrgb(GOLD)
    gold_d = hexrgb(GOLD_DEEP)
    # letters shade from bright gold at the top to deeper gold at the foot of each line
    shade = np.zeros((IH, IW), np.float32)
    for (x0, x1, y0, y1) in spans:
        box = (y >= y0) & (y <= y1)
        shade[box] = np.clip((y - y0) / (y1 - y0), 0, 1)[box]
    c_title = gold[None, None, :] * (1 - shade[..., None]) + gold_d[None, None, :] * shade[..., None]
    # a split-stitch outline round every letter, in deeper gold
    edge = np.clip(a_title - ndimage.grey_erosion(a_title, size=(4, 4)), 0, 1)
    c_title = c_title * (1.0 - 0.30 * edge[..., None])
    # combine the base layer (later things lie over earlier ones where they overlap)
    alpha = np.maximum.reduce([a_sym, a_logo, a_title])
    albedo = col * a_sym[..., None]
    T = np.where(a_sym > 0.5, T_sym, 99.0)
    ridge = np.where(a_sym > 0.5, ridge_sym, 1.0)
    metal = np.zeros((IH, IW), np.float32)
    m = a_logo > 0.02
    albedo[m] = c_logo[m]
    T[m] = T_logo[m]
    ridge[m] = ridge_logo[m]
    m = a_title > 0.02
    albedo[m] = c_title[m]
    T[m] = T_title[m]
    ridge[m] = ridge_title[m]
    metal[m] = 1.0
    # padded relief: every stitched shape is rounded at its edges like thread over padding
    prof = np.clip(ndimage.distance_transform_edt(alpha > 0.5) / (5.0 * SC), 0.0, 1.0)
    ridge = ridge * (0.40 + 0.60 * np.sqrt(prof * (2.0 - prof)))
    layers["base"] = dict(albedo=albedo, alpha=alpha, T=T, ridge=ridge, metal=metal)
    # ---- top: gold couching bars across each symbol line, and gold cord round the hearts
    top_a = Image.new("F", (IW, IH), 0.0)
    top_T = Image.new("F", (IW, IH), 99.0)
    top_S = Image.new("F", (IW, IH), 0.0)
    da, dT, dS = (ImageDraw.Draw(im) for im in (top_a, top_T, top_S))
    for tr in SYM_TRACKS:
        for k, l in enumerate(tr.lines):
            p = np.asarray(l, np.float64)
            a = arclen(p)
            for s in np.arange(14.0, a[-1] - 6.0, 38.0):
                cx, cy = np.interp(s, a, p[:, 0]), np.interp(s, a, p[:, 1])
                j = min(np.searchsorted(a, s), len(p) - 1)
                d = p[j] - p[max(j - 1, 0)]
                ang = math.atan2(d[1], d[0]) + math.radians(90 - 35)
                hl = SYM_W * 0.62
                q0 = ((cx - hl * math.cos(ang)) * SC, (cy - hl * math.sin(ang)) * SC)
                q1 = ((cx + hl * math.cos(ang)) * SC, (cy + hl * math.sin(ang)) * SC)
                tv = tr.time_of(k, s) + 0.08
                for dr, val in ((da, 1.0), (dT, tv), (dS, 0.0)):
                    dr.line([q0, q1], fill=val, width=int(2.4 * SC))
    ta = np.asarray(top_a, np.float32).copy()
    tT = np.asarray(top_T, np.float32).copy()
    tS = np.asarray(top_S, np.float32).copy()
    for tr in HEART_TRACKS:
        cvh = Canvas()
        cvh.line(tr.lines[0], 9.0, lambda s, tr=tr: tr.time_of(0, s))
        ha, hT, hS = cvh.arrays()
        sel = ha > 0.5
        ta = np.maximum(ta, ha)
        tT[sel] = hT[sel]
        tS[sel] = hS[sel] + 1.0
    cord = 0.45 + 0.55 * np.abs(np.sin((tS + 0.0) * (np.pi / 9.0)))       # the twist of the cord
    ridge_top = np.where(tS > 0, cord, 0.85).astype(np.float32)
    prof = np.clip(ndimage.distance_transform_edt(ta > 0.5) / (2.5 * SC), 0.0, 1.0)
    ridge_top = ridge_top * (0.45 + 0.55 * np.sqrt(prof * (2.0 - prof)))
    layers["top"] = dict(albedo=np.broadcast_to(gold, (IH, IW, 3)).copy(), alpha=ta, T=tT, ridge=ridge_top,
                         metal=np.ones((IH, IW), np.float32))
    frgb, sheen = fabric()
    print(f"built the cloth in {time.time() - t_start:.1f}s", flush=True)
    return frgb, sheen, layers


TITLE_TRACKS = []


# ------------------------------------------------------------------------------------------ the camera
def _focus_path():
    """Where the close camera looks during the symbols: between the symbol's centre and the needle, smoothed
    so the view glides rather than jitters."""
    ts = np.linspace(0.0, HEARTS[0], 600)
    kx, ky, kt = [], [], []
    for i, tr in enumerate(SYM_TRACKS):
        c = sym_center(i)
        for t in np.linspace(tr.t0, tr.t1, 8):
            h = tr.head(t)
            kt.append(t)
            kx.append(0.6 * c[0] + 0.4 * h[0])
            ky.append(0.6 * c[1] + 0.4 * h[1])
    cx = np.interp(ts, kt, kx)
    cy = np.interp(ts, kt, ky)
    k = 0.40 / (ts[1] - ts[0])
    return ts, ndimage.gaussian_filter1d(cx, k, mode="nearest"), ndimage.gaussian_filter1d(cy, k, mode="nearest")


_FP = _focus_path()


def camera(t):
    """(centre x, centre y, zoom) in design units: close on the needle, then back to the whole piece."""
    z_close = 1.75
    if t <= HEARTS[0]:
        cx, cy = np.interp(t, _FP[0], _FP[1]), np.interp(t, _FP[0], _FP[2])
        z = z_close
    else:
        cx0, cy0 = np.interp(HEARTS[0], _FP[0], _FP[1]), np.interp(HEARTS[0], _FP[0], _FP[2])
        u = float(ss(HEARTS[0], 9.6, t))
        cx = cx0 + (1280.0 - cx0) * u
        cy = cy0 + (725.0 - cy0) * u
        z = z_close + (1.0 - z_close) * u
        z += 0.06 * float(ss(9.6, TOTAL + 2.0, t))
        cy -= 10.0 * float(ss(9.6, TOTAL + 2.0, t))
    vw, vh = DW / z, DH / z
    cx = float(np.clip(cx, vw / 2, DW - vw / 2))
    cy = float(np.clip(cy, vh / 2, DH - vh / 2))
    return cx, cy, z


# ------------------------------------------------------------------------------------------ one frame
class Renderer:
    def __init__(self):
        frgb, sheen, layers = build()
        self.chan = {}

        def put(name, arr):
            self.chan[name] = Image.fromarray(np.ascontiguousarray(arr, np.float32), "F")

        for c in range(3):
            put(f"fab{c}", frgb[..., c])
        put("sheen", sheen)
        for ln, L in layers.items():
            for c in range(3):
                put(f"{ln}_alb{c}", L["albedo"][..., c] * np.maximum(L["alpha"], 0.0))
            put(f"{ln}_a", L["alpha"])
            put(f"{ln}_T", np.where(L["alpha"] > 0.02, L["T"], 99.0))
            put(f"{ln}_r", L["ridge"] * L["alpha"])
            put(f"{ln}_m", L["metal"] * L["alpha"])
        self.layer_names = list(layers)
        self.yy, self.xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
        self.f_sign = ImageFont.truetype(F_SIGN, 36)
        self.f_sign2 = ImageFont.truetype(F_SIGN, 25)
        rng = np.random.default_rng(3)
        self.motes = rng.random((14, 5)).astype(np.float32)

    def view(self, t):
        cx, cy, z = camera(t)
        vw, vh = DW / z, DH / z
        box = ((cx - vw / 2) * SC, (cy - vh / 2) * SC, (cx + vw / 2) * SC, (cy + vh / 2) * SC)
        return box, (cx, cy, z)

    def get(self, name, box, nearest=False):
        im = self.chan[name].resize((OW, OH), Image.NEAREST if nearest else Image.BILINEAR, box=box,
                                    reducing_gap=None if nearest else 2.0)
        return np.asarray(im, np.float32)

    def to_screen(self, p, cam):
        cx, cy, z = cam
        return ((p[0] - cx) * z + DW / 2) * OW / DW, ((p[1] - cy) * z + DH / 2) * OH / DH

    def frame(self, t):
        box, cam = self.view(t)
        X, Y = self.xx, self.yy
        # the light: a warm pool that drifts slowly over the silk, plus soft ambient
        lx = OW * (0.30 + 0.40 * t / TOTAL) + 0.0
        ly = OH * (0.22 + 0.06 * math.sin(t * 0.35))
        pool = np.exp(-(((X - lx) / (OW * 0.55)) ** 2 + ((Y - ly) / (OH * 0.75)) ** 2))
        beat = sum(0.30 * math.exp(-(t - b) / 0.35) for b in ACCENTS if t >= b)
        warm = hexrgb("#ffe2b0")
        fab = np.stack([self.get(f"fab{c}", box) for c in range(3)], -1)
        sheen = self.get("sheen", box)
        img = fab * (0.55 + 0.75 * pool)[..., None] + warm * (0.10 * sheen * pool ** 2)[..., None]
        shadow_src = np.zeros((OH, OW), np.float32)
        glow = np.zeros((OH, OW, 3), np.float32)
        for ln in self.layer_names:
            a = self.get(f"{ln}_a", box)
            if a.max() <= 0.0:
                continue
            T = self.get(f"{ln}_T", box, nearest=True)
            shown = ss(0.0, 0.05, t - T) * (T < 50)
            fresh = np.exp(-np.maximum(t - T, 0.0) / 0.22) * (t >= T)
            aa = a * shown
            if aa.max() <= 0.0:
                continue
            inv = 1.0 / np.maximum(a, 1e-4)
            alb = np.stack([self.get(f"{ln}_alb{c}", box) for c in range(3)], -1) * inv[..., None]
            r = self.get(f"{ln}_r", box) * inv
            m = self.get(f"{ln}_m", box) * inv
            shadow_src = np.maximum(shadow_src, aa)
            lit = alb * (0.66 + 0.55 * pool)[..., None] * (0.35 + 0.75 * r)[..., None]
            spec = (0.10 + 0.55 * m) * (r ** 6) * (0.35 + 0.9 * pool) * (1.0 + beat + 2.5 * fresh)
            col = lit + warm * spec[..., None]
            # the satin's own soft sheen (silk), less than the gold's
            col += alb * (0.18 * (1 - m) * r ** 3 * pool)[..., None]
            # cast shadow first (under this layer), then the layer
            img = img * (1.0 - aa[..., None]) + col * aa[..., None]
            glow += warm * (spec * aa * m)[..., None] * 0.6 + alb * (0.25 * fresh * aa)[..., None]
        # thread shadows on the silk: soft, toward the bottom right, away from the light
        sh = ndimage.gaussian_filter(np.roll(np.roll(shadow_src, 3, 0), 2, 1), 2.5)
        img = img * (1.0 - 0.45 * np.clip(sh - shadow_src, 0, 1))[..., None]
        # bloom of the gold's glints
        g = ndimage.gaussian_filter(glow, (6, 6, 0)) + 0.5 * ndimage.gaussian_filter(glow, (22, 22, 0))
        img = img + g * 0.55
        # a few warm motes of light floating in front of the cloth, far out of focus (light, added)
        for i, mo in enumerate(self.motes[:9]):
            mx = (mo[0] * OW + (10 + 16 * mo[2]) * t) % (OW + 240) - 120
            my = (mo[1] * OH - (6 + 9 * mo[3]) * t) % (OH + 240) - 120
            r = 14.0 + 22.0 * mo[4]
            k = (0.05 + 0.04 * math.sin(t * 0.9 + 2 * i)) * np.exp(-((X - mx) ** 2 + (Y - my) ** 2) / (r * r))
            img = img + hexrgb("#ffcf96") * k[..., None]
        # vignette
        v = 1.0 - 0.30 * ((X / OW - 0.5) ** 2 * 1.6 + (Y / OH - 0.5) ** 2 * 2.2)
        img = img * v[..., None]
        img = np.clip(img, 0.0, 1.0)
        pic = Image.fromarray((img ** (1 / 1.0) * 255 + 0.5).astype(np.uint8), "RGB")
        self.overlay(pic, t, cam)
        return pic

    def needle(self, d, sd, x, y, ang, thread, cam, t, k):
        """A needle of polished silver rising from the cloth at (x, y) with its thread running back from the eye."""
        z = cam[2]
        L = 120.0 * z * OW / DW
        lift = math.radians(-38.0)
        a = ang + lift
        ex, ey = x - L * math.cos(a), y - L * math.sin(a) - 0.35 * L      # the eye, raised off the cloth
        # shadow on the cloth
        sd.line([(x + 6, y + 8), (ex + 22, ey + 40)], fill=(0, 0, 0, 90), width=max(int(4 * z), 3))
        # thread from the eye up and away toward the light
        tx, ty = ex - 0.2 * L, -60.0
        pts = [(ex + (tx - ex) * u + 40 * math.sin(u * math.pi) * z, ey + (ty - ey) * u ** 1.3) for u in np.linspace(0, 1, 30)]
        tc = tuple(int(255 * v) for v in hexrgb(thread))
        d.line(pts, fill=tc + (235,), width=max(int(2.2 * z), 2), joint="curve")
        # the needle: dark edge, body, highlight
        w = max(int(3.2 * z), 3)
        d.line([(x, y), (ex, ey)], fill=(70, 70, 78, 255), width=w + 2)
        d.line([(x, y), (ex, ey)], fill=(205, 208, 215, 255), width=w)
        d.line([(x + 0.4 * (ex - x) * 0.05, y), (x + 0.75 * (ex - x), y + 0.75 * (ey - y) - 1)], fill=(255, 255, 250, 255),
               width=max(w // 2, 1))
        # the glint at the point where it meets the cloth
        r = 3.5 * z * (0.8 + 0.2 * math.sin(t * 40.0 + k))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 248, 225, 215))

    def overlay(self, pic, t, cam):
        ov = Image.new("RGBA", pic.size, (0, 0, 0, 0))
        sdw = Image.new("RGBA", pic.size, (0, 0, 0, 0))
        d, sd = ImageDraw.Draw(ov), ImageDraw.Draw(sdw)
        k = 0
        for tr in SYM_TRACKS + HEART_TRACKS + TITLE_TRACKS:
            h = tr.head(t)
            if h is None:
                continue
            x, y = self.to_screen(h[:2], cam)
            self.needle(d, sd, x, y, h[2], tr.thread, cam, t, k)
            k += 1
        sdw = sdw.filter(ImageFilter.GaussianBlur(4))
        pic.paste(sdw, (0, 0), sdw)
        # the signature: song title, small, top left
        sig = Image.new("RGBA", pic.size, (0, 0, 0, 0))
        ds = ImageDraw.Draw(sig)
        ds.text((56, OH - 52), SONG, font=self.f_sign, fill=(255, 236, 205, 225), anchor="ls")
        shadow = sig.filter(ImageFilter.GaussianBlur(3))
        sh = Image.new("RGBA", pic.size, (20, 4, 14, 0))
        sh.putalpha(shadow.getchannel("A").point(lambda v: int(v * 0.8)))
        pic.paste(sh, (2, 3), sh)
        mot = ov.filter(ImageFilter.GaussianBlur(0.6))
        pic.paste(mot, (0, 0), mot)
        pic.paste(sig, (0, 0), sig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--out", default="")
    ap.add_argument("--crf", default="14")
    a = ap.parse_args()
    R = Renderer()
    if a.stills:
        os.makedirs(a.outdir, exist_ok=True)
        for s in a.stills.split(","):
            t0 = time.time()
            R.frame(float(s)).save(os.path.join(a.outdir, f"t{float(s):05.2f}.png"))
            print(f"still {s} in {time.time() - t0:.2f}s", flush=True)
        return
    f0, f1 = a.range
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS),
           "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "slow",
           "-crf", a.crf, "-pix_fmt", "yuv420p", "-g", "60", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", "-color_range", "tv", "-movflags", "+faststart", a.out]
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
