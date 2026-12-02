#!/usr/bin/env python3
"""Song 7, May No One Ever Feel Lonely: the rich film in the approved "Windows of welcome" look.

Anthony, 2026-12-02: "The concert backdrops that were made early this morning were made too simple. They need to
really reflect the words of mother's love, and they need to really match the song beats and sound with their
movements and effects." Keep this song's look (ink wash and lantern light), far richer; imagery plus key words;
music sync for everything. Built on last night's painting (tools/s07_full/s07_full.py: the village on the hill
above still mirroring water, painted once in blue-grey ink on paper). New in this version:

  * depth: sky and clouds, far ranges, the hill and village, and a near bank with reeds and a plum branch, each
    moving at its own speed as the camera travels (parallax), so the picture has real depth
  * people of light (faceless, modest long coats and robes) who act the story: a lonely traveler, a helper who
    notices, villagers, lost ones on the water, lantern-bearers, a procession home
  * the music drives everything (music_react_s07.py): beats, downbeats, piano, low and high strings, brass,
    low and high percussion, voice, loudness, builds and section changes each have their own elements
  * the four expressions are acted out (notice, act, response, the world changes) with their exact campaign
    wording and colours (engine/p3d/words.py), read at least 2.5 s, never over a figure

Section by section (recording seconds; numbers measured by the Music sync cloud jobs; lyric words stay in Drive):
  0      dusk, dark windows; a traveler sits alone by the lamp at the water's edge; busy people pass by
  13.68  the arrangement fills: fireflies answer the piano, mist breathes with the low strings
  25.1   verse 1: footprints of light come down the path from Mother's lamp, one a beat, to the lonely one;
         a passer-by stops, turns back (the noticing) and walks back, one step a beat
  53.33  lift 1: GREETING. A bow; coral light between them; the traveler brightens; the first peace ring
         smooths the lake; the path's windows light one a beat
  65.72  CONSIDERATION: the helper takes the bundle and offers a hand; the traveler rises; villagers step out
         of their doors and join them (72.5)
  83.9   verse 2: silver mist; lost lights drift far out on the water; Mother's lamp calls twice across the
         water and each lost light turns
  112.23 lift 2: villagers take lanterns and walk out over the water, the traveler among the first (the one
         helped becomes a helper); a river of lanterns; INCLUSIVENESS as the lost are brought home (123.6)
  136.6  the hush: mist gone, a perfect mirror, every star doubled, everyone still on the shore, nothing written
  147.18 verse 3: a rose dawn; the clouds part on a city of light above the hills; GRATITUDE: the found ones
         bow to the ones who came for them (160.4)
  174.7  the long lift: hands join along the shore and the light runs through them
  191.92 the nine lights rise from the joined hands, one a beat, into the arch, each with its name
  204.12 the path's reflection lifts into a bridge of light; the procession climbs it, one step a beat
  209.23 the peak: the gate opens, gold floods the hills and the lake, every window, the biggest ring
  223.9  the title returns as the last ones reach the gate and look back
  243.5  the music ends; the calm 15 s hold: deep night, the lit village, the arch of nine lights, the mirror

    python tools/s07_rich/s07_rich.py --stills 10,58,120 --outdir out/stills
    python tools/s07_rich/s07_rich.py --range 0 600 --out out/part0.mp4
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
sys.path.insert(0, os.path.join(ROOT, "tools", "s07_full"))
sys.path.insert(0, HERE)
import s07_full as base  # noqa: E402  (last night's painting, reused as the approved look)
from music_react_s07 import React  # noqa: E402

FONTS = os.path.join(ROOT, "fonts")
rgb, smooth, fbm1, fbm2 = base.rgb, base.smooth, base.fbm1, base.fbm2
SHORE = base.SHORE

MUSIC_END = 243.5
HOLD = 15.0
TOTAL = MUSIC_END + HOLD                     # 258.5 s

# ---------------------------------------------------------------------------------------------- measured times
FILL, V1, LIFT1, V2, LIFT2, HUSH, V3, LIFT3, PEAK, SETTLE = \
    13.68, 25.10, 53.33, 83.90, 112.23, 136.60, 147.18, 174.70, 209.23, 224.0
# sung moments the picture answers (start times from the sync job's word timing; the words stay in Drive)
W_LONELY, W_PATH, W_HEAVEN, W_WISH1, W_EARNEST1 = 29.0, 31.70, 34.32, 37.66, 40.72
W_ANSWER1, W_LOVE1, W_PROMISE1, W_CARE, W_UNITE, W_SIBLINGS = 51.96, 55.66, 61.28, 65.72, 72.48, 73.58
W_LOST, W_RETURN1, W_RETURN2, W_WISH2 = 87.88, 90.60, 92.50, 95.92
W_WORRY, W_MISSES, W_JOY, W_SEEK = 112.08, 118.80, 123.62, 130.30
W_WISH3, W_KINGDOM, W_WISH3B, W_REFRAIN = 160.36, 167.00, 173.06, 185.06
W_PRACTICE, W_RECEIVED, W_GOBACK, W_WITH1, W_WITH2, W_HOME = 191.92, 196.60, 204.12, 212.46, 217.02, 221.90
W_TITLE, W_LONELY2, W_HEAVEN2 = 223.90, 228.16, 234.16

# campaign colours (engine/p3d/words.py EXPRESSIONS; the two dark ones glow lighter)
GREETING, GRATITUDE, APOLOGY, INCLUSIVENESS = "#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A"
CONCESSION, RESPECT, ENCOURAGEMENT, CONSIDERATION, COMPLIMENT = "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"
NINE = [GREETING, GRATITUDE, APOLOGY, INCLUSIVENESS, CONCESSION, RESPECT, ENCOURAGEMENT, CONSIDERATION, COMPLIMENT]
NINE_GLOW = NINE[:5] + ["#97A5FA"] + NINE[6:8] + ["#8C9FEA"]
NINE_LABELS = ["Greeting", "Gratitude", "Apology", "Inclusiveness", "Concession", "Respect", "Encouragement",
               "Consideration", "Compliment"]
GOLD, ORANGE, WARM_WHITE, PEARL = "#F1C665", "#EF9038", "#FFF4DC", "#FFF4E0"
COOL = "#AEB9CF"

W = H = 0
PS = 1.5                                     # the painting is drawn at 1.5x the picture's line count (crisp close-ups)
R = None                                     # the music (React)


def configure(lines):
    global W, H
    H = int(lines)
    W = H * 16 // 9
    base.configure(int(round(lines * PS)))   # sets base.W/H/WW/WH/K for the painting


def C3(h):
    return rgb(h)


def ease(t, a, b):
    return float(smooth((t - a) / max(b - a, 1e-6)))


def window(t, a, b, c, d):
    """0 before a, eases to 1 by b, 1 until c, eases to 0 by d."""
    return ease(t, a, b) * (1.0 - ease(t, c, d))


def strike(t, th, decay=0.35, extra=0.9):
    """0 before the hit; on the first frame at or after it, 1 + extra, settling to 1."""
    if t < th:
        return 0.0
    return 1.0 + extra * math.exp(-(t - th) / decay)


def hsh(*v):
    x = math.sin(sum((i + 1) * 12.9898 * float(a) for i, a in enumerate(v)) + 78.233) * 43758.5453
    return x - math.floor(x)


def key(t, keys):
    return base.key(t, keys)


# ------------------------------------------------------------------------------------------------- the camera
# centre (x, y) in painting shares and the share of the painting the picture sees (z)
BENCH = (0.345, SHORE - 0.001)
CAM = [
    (0.0, (0.47, 0.52, 0.98)), (FILL, (0.48, 0.53, 0.90)), (V1, (0.50, 0.55, 0.80)), (W_WISH1, (0.47, 0.56, 0.70)),
    (W_ANSWER1, (0.38, 0.585, 0.52)), (LIFT1 + 4.0, (0.37, 0.59, 0.46)), (W_CARE, (0.375, 0.59, 0.48)),
    (W_UNITE, (0.39, 0.585, 0.56)), (78.0, (0.45, 0.57, 0.74)), (V2 + 3.0, (0.47, 0.60, 0.92)),
    (W_WISH2, (0.45, 0.62, 0.86)), (LIFT2 - 1.0, (0.47, 0.62, 0.84)), (W_JOY, (0.48, 0.61, 0.80)),
    (HUSH - 2.0, (0.49, 0.57, 0.90)), (HUSH + 3.0, (0.50, 0.54, 0.96)), (V3, (0.50, 0.54, 0.96)),
    (W_WISH3, (0.49, 0.52, 0.86)), (W_KINGDOM, (0.48, 0.44, 0.90)), (LIFT3, (0.49, 0.47, 0.94)),
    (W_PRACTICE, (0.48, 0.45, 0.96)), (W_GOBACK, (0.48, 0.44, 0.97)), (PEAK, (0.49, 0.45, 0.99)),
    (W_TITLE, (0.48, 0.48, 0.97)), (MUSIC_END, (0.49, 0.50, 0.97)), (TOTAL, (0.49, 0.50, 0.965)),
]
LAYER_DEPTH = dict(sky=0.12, far=0.40, hill=1.0, near=1.45)


def cam(t):
    cx, cy, z = (float(v) for v in key(t, CAM))
    # the downbeat breathes the camera a hair (a 0.25 percent push, eased) and the low percussion nudges it
    z *= 1.0 - 0.0025 * R.down(t, 0.6, what="camera breath") * (0.4 + 0.6 * R.loud(t))
    shake = R.hit("perc_low", t, 0.12, min_strength=0.45, what="camera nudge") * 0.0009
    cx += shake * math.sin(t * 91.0)
    cy += shake * math.cos(t * 77.0)
    cx = min(max(cx, z / 2), 1 - z / 2)
    cy = min(max(cy, z / 2), 1 - z / 2)
    return cx, cy, z


def layer_cam(c, d):
    cx, cy, z = c
    return 0.5 + (cx - 0.5) * d, 0.5 + (cy - 0.5) * d, 1.0 - (1.0 - z) * d


def to_screen(c, x, y):
    cx, cy, z = c
    return (x - (cx - z / 2)) / z * W, (y - (cy - z / 2)) / z * H


# ------------------------------------------------------------------------------------------------ light sprites
_GLOW = {}


def glow_sprite(r):
    r = max(1, int(round(r)))
    g = _GLOW.get(r)
    if g is None:
        R_ = 3 * r
        yy, xx = np.mgrid[-R_:R_ + 1, -R_:R_ + 1].astype(np.float32)
        g = np.exp(-(xx * xx + yy * yy) / (2.0 * r * r)).astype(np.float32)
        _GLOW[r] = g
    return g


def add_light(F, x, y, r, color, k):
    """Additive soft light (screen-like) of radius r px at (x, y)."""
    if k <= 0.002 or r < 0.3:
        return
    if r < 1.0:
        k *= r * r
        r = 1.0
    g = glow_sprite(r)
    R_ = g.shape[0] // 2
    xi, yi = int(round(x)), int(round(y))
    x0, y0 = xi - R_, yi - R_
    h, w = F.shape[:2]
    a0, b0, a1, b1 = max(y0, 0), max(x0, 0), min(y0 + g.shape[0], h), min(x0 + g.shape[1], w)
    if a0 >= a1 or b0 >= b1:
        return
    p = g[a0 - y0:a1 - y0, b0 - x0:b1 - x0][..., None] * (np.asarray(color, np.float32) * k)
    reg = F[a0:a1, b0:b1]
    reg += (1.0 - np.clip(reg, 0, 1)) * np.clip(p, 0, 1) + np.clip(p - 1.0, 0, None) * 0.12


def ring(F, x, y, rad, flat, width, color, k, y_min=0):
    """A thin elliptical ring (on the water: flat = height/width)."""
    if k <= 0.003 or rad < 1:
        return
    h, w = F.shape[:2]
    ry = rad * flat
    x0, x1 = int(max(0, x - rad - 3 * width)), int(min(w, x + rad + 3 * width + 1))
    y0, y1 = int(max(y_min, y - ry - 3 * width)), int(min(h, y + ry + 3 * width + 1))
    if x0 >= x1 or y0 >= y1:
        return
    xs = np.arange(x0, x1, dtype=np.float32)[None, :] - x
    ys = (np.arange(y0, y1, dtype=np.float32)[:, None] - y) / max(flat, 1e-3)
    d = np.sqrt(xs * xs + ys * ys) - rad
    g = np.exp(-(d / width) ** 2) * k
    reg = F[y0:y1, x0:x1]
    reg += (1.0 - np.clip(reg, 0, 1)) * g[..., None] * np.asarray(color, np.float32)


# --------------------------------------------------------------------------------------------- people of light
class Pose:
    __slots__ = ("lean", "hip", "walk", "sit", "kneel", "bundle", "lantern", "reach", "arm_up", "facing", "bright",
                 "color", "bob", "head_tilt", "hold_hand")

    def __init__(self, **kw):
        self.lean, self.hip, self.walk, self.sit, self.kneel = 0.0, 1.0, -1.0, 0.0, 0.0
        self.bundle, self.lantern, self.reach, self.arm_up, self.facing = 0.0, 0.0, 0.0, 0.0, 1
        self.bright, self.color, self.bob, self.head_tilt, self.hold_hand = 1.0, C3(GOLD), 0.0, 0.0, 0.0
        for k, v in kw.items():
            setattr(self, k, v)


def figure_masks(p, hpx):
    """Masks of a faceless figure of light in a modest long coat, feet at the bottom centre.
    hpx = standing height in pixels. Returns (body, folds, accent, lantern_xy, hand_xy, feet origin)."""
    S = 3.0
    hs = hpx * S
    pad = int(hs * 0.45)
    Wd, Hd = int(hs * 0.9) + 2 * pad, int(hs * 1.05) + pad
    ox, oy = Wd / 2, Hd - pad * 0.3
    f = p.facing
    sit, kneel = p.sit > 0.5, p.kneel > 0.5
    hip = (0.0, (0.30 if (sit or kneel) else 0.50) + p.bob)
    lean = p.lean

    def up(x, y):                                   # upper body point (relative to the standing pose) leaned
        dx, dy = x, y - 0.50
        ca, sa = math.cos(lean), math.sin(lean)
        return hip[0] + dx * ca + dy * sa, hip[1] + (-dx * sa + dy * ca)

    def P(q):
        return ox + f * q[0] * hs, oy - q[1] * hs

    body = Image.new("L", (Wd, Hd), 0)
    fold = Image.new("L", (Wd, Hd), 0)
    acc = Image.new("L", (Wd, Hd), 0)
    d, df, da = ImageDraw.Draw(body), ImageDraw.Draw(fold), ImageDraw.Draw(acc)
    sw = 0.0 if p.walk < 0 else math.sin(p.walk * 2 * math.pi)
    upper = [up(-0.095, 0.50), up(-0.112, 0.64), up(-0.118, 0.735), up(-0.095, 0.785), up(-0.03, 0.80),
             up(0.03, 0.80), up(0.095, 0.785), up(0.120, 0.735), up(0.112, 0.63), up(0.096, 0.50)]
    if sit:
        lower = [(0.20, 0.31), (0.215, 0.20), (0.205, 0.03), (0.10, 0.025), (0.08, 0.20), (-0.10, 0.27)]
    elif kneel:
        lower = [(0.22, 0.30), (0.25, 0.16), (0.24, 0.02), (0.13, 0.02), (0.09, 0.12), (-0.11, 0.02),
                 (-0.20, 0.03), (-0.12, 0.25)]
    else:
        lower = [(0.150 + 0.03 * sw, 0.030), (0.05 + 0.02 * sw, 0.018), (-0.05 + 0.02 * sw, 0.018),
                 (-0.150 + 0.03 * sw, 0.030)]
    poly = upper[5:] + lower + upper[:5] if not (sit or kneel) else upper[5:] + lower + upper[:5]
    d.polygon([P(q) for q in poly], fill=255)
    # head and neck (no face)
    nk = up(0.005, 0.80)
    hc = up(0.012, 0.875)
    d.line([P(nk), P(up(0.008, 0.85))], fill=255, width=max(1, int(0.055 * hs)))
    hx, hy = P(hc)
    r = 0.060 * hs
    d.ellipse([hx - r * 0.9, hy - r, hx + r * 0.9, hy + r], fill=255)
    # feet below the hem while walking
    if p.walk >= 0 and not (sit or kneel):
        for ph in (0.0, 0.5):
            u = math.sin((p.walk + ph) * 2 * math.pi)
            xa, xb = P((0.05 * u - 0.03, 0))[0], P((0.05 * u + 0.05, 0))[0]
            d.ellipse([min(xa, xb), P((0, 0.022))[1], max(xa, xb), P((0, 0))[1]], fill=255)
    # coat folds: soft darker lines that give the cloth its fall
    fw = max(1, int(0.010 * hs))
    if not (sit or kneel):
        for xo in (-0.05, 0.035):
            df.line([P(up(xo * 0.6, 0.48)), P((xo * 1.5 + 0.02 * sw, 0.06))], fill=255, width=fw)
        df.line([P(up(-0.10, 0.52)), P(up(0.10, 0.52))], fill=150, width=fw)          # the sash
    else:
        df.line([P(up(-0.09, 0.50)), P((0.18, 0.30))], fill=200, width=fw)
    # arms: the near arm (sleeve widening to the wrist) and the far arm when it reaches too
    reach, upv = p.reach, p.arm_up
    sh = up(0.085, 0.75)
    ang = -1.45 + 1.35 * reach + 1.2 * upv
    el = (sh[0] + 0.15 * math.cos(ang - 0.15 * (1 - reach)), sh[1] + 0.15 * math.sin(ang - 0.15 * (1 - reach)))
    hand = (el[0] + 0.14 * math.cos(ang + 0.05), el[1] + 0.14 * math.sin(ang + 0.05))
    aw = max(1, int(0.048 * hs))
    df.line([P(sh), P(el), P(hand)], fill=255, width=max(1, int(aw * 1.35)), joint="curve")
    d.line([P(sh), P(el), P(hand)], fill=255, width=aw, joint="curve")
    hp = P(hand)
    d.ellipse([hp[0] - aw * 0.55, hp[1] - aw * 0.55, hp[0] + aw * 0.55, hp[1] + aw * 0.55], fill=255)
    lantern = None
    if p.lantern > 0.01:
        lp = (hand[0] + 0.01, hand[1] - 0.075)
        lantern = P(lp)
        q = 0.032 * hs
        da.line([hp, (lantern[0], lantern[1] - q)], fill=255, width=max(1, int(0.010 * hs)))
        da.rounded_rectangle([lantern[0] - q * 0.75, lantern[1] - q, lantern[0] + q * 0.75, lantern[1] + q],
                             radius=q * 0.3, fill=int(255 * p.lantern))
    if p.bundle > 0.01:
        c = P(up(-0.15, 0.70)) if p.bundle < 1.5 else P(up(-0.10, 0.80))
        rx, ry = 0.085 * hs, 0.075 * hs
        da.rounded_rectangle([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], radius=rx * 0.6,
                             fill=int(255 * min(p.bundle, 1.0)))
        da.ellipse([c[0] - rx * 0.25, c[1] - ry * 1.25, c[0] + rx * 0.25, c[1] - ry * 0.75],
                   fill=int(255 * min(p.bundle, 1.0)))
    k = 1.0 / S
    size = (max(1, int(Wd * k)), max(1, int(Hd * k)))
    bm = np.asarray(body.resize(size, Image.LANCZOS), np.float32) / 255.0
    fm = np.asarray(fold.resize(size, Image.LANCZOS), np.float32) / 255.0
    am = np.asarray(acc.resize(size, Image.LANCZOS), np.float32) / 255.0
    sc = lambda q: None if q is None else (q[0] * k, q[1] * k)  # noqa: E731
    return bm, fm, am, sc(lantern), sc(hp), (ox * k, oy * k)


def draw_figure(F, x, y, hpx, p, refl=None):
    """Draw a figure of light with its feet at screen (x, y). refl: the water line in screen y for a reflection."""
    if hpx < 3.0:
        add_light(F, x, y - hpx * 0.5, max(hpx * 0.4, 0.8), p.color, 0.8 * p.bright)
        return None
    bm, fm, am, lan, hand, (ox, oy) = figure_masks(p, hpx)
    x0, y0 = int(round(x - ox)), int(round(y - oy))
    col = np.asarray(p.color, np.float32)
    rows = np.linspace(1.0, 0.0, bm.shape[0], dtype=np.float32)[:, None]
    halo = ndimage.gaussian_filter(bm, max(hpx * 0.07, 0.7))
    inner = ndimage.gaussian_filter(bm, max(hpx * 0.025, 0.6))
    rim = np.clip(bm - inner, 0, 1) * 2.0
    glass = bm * (0.30 + 0.30 * rows) * (1.0 - 0.45 * fm)
    core = np.clip(glass + rim * 0.75, 0, 1.2)
    light = (core[..., None] * (col * 0.8 + 0.2) + halo[..., None] * col * 0.45) * p.bright
    _blit_light(F, light, x0, y0)
    if am.max() > 0.01:
        accent = am[..., None] * np.asarray(C3("#8a7458"), np.float32) * 0.85
        _blit_over(F, accent, am * 0.8, x0, y0)
    if refl is not None and y <= refl + 2:
        fl = light[::-1] * 0.30
        _blit_light(F, fl, x0, int(round(2 * refl - y0 - light.shape[0])))
    if lan is not None and p.lantern > 0.01:
        lx, ly = x0 + lan[0], y0 + lan[1]
        flick = 0.88 + 0.12 * math.sin(x * 0.7 + y * 1.3 + p.bob * 40)
        add_light(F, lx, ly, hpx * 0.035, C3("#fff1cf"), 1.5 * p.lantern * flick)
        add_light(F, lx, ly, hpx * 0.20, C3(ORANGE), 0.5 * p.lantern * flick)
        if refl is not None:
            add_light(F, lx, 2 * refl - ly, hpx * 0.14, C3(ORANGE), 0.22 * p.lantern)
    return (x0 + hand[0], y0 + hand[1]), (x0, y0, x0 + light.shape[1], y0 + light.shape[0])


def _blit_light(F, P, x0, y0):
    h, w = F.shape[:2]
    a0, b0, a1, b1 = max(y0, 0), max(x0, 0), min(y0 + P.shape[0], h), min(x0 + P.shape[1], w)
    if a0 >= a1 or b0 >= b1:
        return
    p = P[a0 - y0:a1 - y0, b0 - x0:b1 - x0]
    reg = F[a0:a1, b0:b1]
    reg += (1.0 - np.clip(reg, 0, 1)) * np.clip(p, 0, 1)


def _blit_over(F, col, a, x0, y0):
    h, w = F.shape[:2]
    a0, b0, a1, b1 = max(y0, 0), max(x0, 0), min(y0 + col.shape[0], h), min(x0 + col.shape[1], w)
    if a0 >= a1 or b0 >= b1:
        return
    al = a[a0 - y0:a1 - y0, b0 - x0:b1 - x0][..., None]
    reg = F[a0:a1, b0:b1]
    reg *= 1.0 - al
    reg += col[a0 - y0:a1 - y0, b0 - x0:b1 - x0]


# ------------------------------------------------------------------------------------------------- the layers
class Layers:
    """The painting split by depth, as premultiplied RGBA (uint8 for fast camera transforms)."""

    def __init__(self):
        P = base.Painting()
        self.P = P
        WW, WH = base.WW, base.WH
        self.WW, self.WH = WW, WH
        # the far ranges (catch the dawn) and the hill with the village
        self.far = self._pack(*P.far)
        self.hill = self._pack(*P.near)
        self.houses = [dict(x=h["x"] / WW, y=h["y"] / WH, s=h["s"], sc=h["sc"],
                            wins=[(wx / WW, wy / WH, ww / WW, wh / WH) for (wx, wy, ww, wh) in h["wins"]])
                       for h in P.houses]
        self.path = np.c_[P.path_pts[:, 0], P.path_pts[:, 1]]
        self.lamp = (float(P.lamp[0]), float(P.lamp[1]))
        self.stars = P.stars
        self.mist = P.mist
        self.mist_band = P.mist_band
        self.skytex = P.skytex
        self.paper_tex = None
        # the near bank: reeds, a low bank with grasses on the left, a plum branch from the top right
        self.near = self._near()
        self.clouds = self._clouds()
        self.city = self._city()

    def _pack(self, land, cov):
        a = np.clip(cov, 0, 1)
        rgba = np.dstack([np.clip(land, 0, 1), a])
        return Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA")

    def _near(self):
        WW, WH, K = self.WW, self.WH, base.K
        img = Image.new("L", (WW * 2, WH * 2), 0)
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(301)
        # bank on the lower left
        xs = np.linspace(0, 0.24, 60)
        top = 0.93 - 0.05 * np.exp(-((xs - 0.03) / 0.08) ** 2) + 0.012 * np.sin(xs * 70)
        poly = [(0, WH * 2)] + [(x * WW * 2, y * WH * 2) for x, y in zip(xs, top)] + [(0.30 * WW * 2, WH * 2)]
        d.polygon(poly, fill=235)
        # reeds and grasses
        for _ in range(70):
            x0 = 0.2 * rng.random() ** 1.4
            y0 = 1.0
            hgt = (0.10 + 0.24 * rng.random())
            bend = (rng.random() - 0.3) * 0.22 * hgt
            pts = [((x0 + bend * u * u) * WW * 2, (y0 - hgt * u) * WH * 2) for u in np.linspace(0, 1, 16)]
            wd = (2 + 5 * rng.random()) * K * 2
            for i in range(len(pts) - 1):
                d.line([pts[i], pts[i + 1]], fill=255, width=max(1, int(wd * (1 - i / 16))))
        self.branch_tips = []
        # the plum branch: a dark ink stroke from the top right corner, twigs, blossoms (light added by the film)
        bx = [(1.02, 0.06), (0.94, 0.13), (0.87, 0.155), (0.81, 0.15), (0.76, 0.17)]
        pts = []
        for i in range(len(bx) - 1):
            for u in np.linspace(0, 1, 10, endpoint=False):
                pts.append((bx[i][0] * (1 - u) + bx[i + 1][0] * u, bx[i][1] * (1 - u) + bx[i + 1][1] * u))
        for i in range(len(pts) - 1):
            wd = (16 - 12 * i / len(pts)) * K * 2
            d.line([(pts[i][0] * WW * 2, pts[i][1] * WH * 2), (pts[i + 1][0] * WW * 2, pts[i + 1][1] * WH * 2)],
                   fill=255, width=max(1, int(wd)))
        blossoms = []
        for j in range(16):
            i = int(rng.integers(5, len(pts) - 2))
            ang = rng.uniform(0.3, 2.6) if rng.random() < 0.7 else rng.uniform(-2.6, -0.3)
            L = rng.uniform(0.02, 0.06)
            x1, y1 = pts[i][0] + L * math.cos(ang) * 0.6, pts[i][1] + L * math.sin(ang)
            d.line([(pts[i][0] * WW * 2, pts[i][1] * WH * 2), (x1 * WW * 2, y1 * WH * 2)], fill=255,
                   width=max(1, int(3 * K * 2)))
            blossoms.append((x1, y1))
            blossoms.append(((pts[i][0] + x1) / 2, (pts[i][1] + y1) / 2))
        self.blossoms = blossoms
        a = np.asarray(img.resize((WW, WH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8 * K)), np.float32) / 255
        col = np.empty((WH, WW, 3), np.float32)
        col[:] = C3("#10141b")
        return Image.fromarray((np.dstack([col * a[..., None], a]) * 255 + 0.5).astype(np.uint8), "RGBA")

    def _clouds(self):
        WW, WH = self.WW, self.WH
        h = int(WH * 0.5)
        n = fbm2(h, WW * 2, 501, scales=(3, 6, 12, 24, 48), amps=(1, .6, .35, .2, .1))
        band = np.exp(-((np.linspace(0, 1, h)[:, None] - 0.42) / 0.22) ** 2)
        a = np.clip((n - 0.45) * 2.4, 0, 1) * band
        return a.astype(np.float32)

    def _city(self):
        """The city of light above the hills (verse 3): terraces and towers washed in gold, windows of light,
        an open gate at the top. Returns (wash, lines) float maps in painting shares."""
        WW, WH, K = self.WW, self.WH, base.K
        wash = Image.new("L", (WW, WH), 0)
        lines = Image.new("L", (WW, WH), 0)
        dw, dl = ImageDraw.Draw(wash), ImageDraw.Draw(lines)
        cx, by = 0.50, 0.275
        rng = np.random.default_rng(404)
        tiers = [(0.30, 0.022), (0.24, 0.021), (0.18, 0.020), (0.12, 0.019), (0.07, 0.018)]
        y1 = by
        for k, (wd, ht) in enumerate(tiers):
            y0 = y1 - ht
            x0, x1 = cx - wd / 2, cx + wd / 2
            dw.rectangle([x0 * WW, y0 * WH, x1 * WW, y1 * WH], fill=70 + 25 * k)
            dl.line([(x0 * WW, y0 * WH), (x1 * WW, y0 * WH)], fill=200, width=max(1, int(1.3 * K)))
            n = int(wd * 70)
            for j in range(n):
                xx = x0 + (j + 0.5) * wd / n
                if rng.random() < 0.8:
                    dl.rounded_rectangle([(xx - 0.0012) * WW, (y0 + ht * 0.35) * WH, (xx + 0.0012) * WW,
                                          (y1 - ht * 0.2) * WH], radius=2 * K, fill=255)
            y1 = y0
        for side in (-1, 1):
            for j, (dx, th) in enumerate([(0.10, 0.06), (0.135, 0.045), (0.165, 0.035)]):
                x = cx + side * dx
                yb = by - 0.004 * j
                dw.rectangle([(x - 0.007) * WW, (yb - th) * WH, (x + 0.007) * WW, yb * WH], fill=110)
                dw.polygon([((x - 0.009) * WW, (yb - th) * WH), ((x + 0.009) * WW, (yb - th) * WH),
                            (x * WW, (yb - th - 0.018) * WH)], fill=130)
                dl.rounded_rectangle([(x - 0.0015) * WW, (yb - th * 0.75) * WH, (x + 0.0015) * WW,
                                      (yb - th * 0.55) * WH], radius=2 * K, fill=255)
        self.gate = (cx, y1 - 0.012)
        gx, gy = self.gate
        dw.rectangle([(gx - 0.02) * WW, (gy - 0.01) * WH, (gx + 0.02) * WW, (gy + 0.03) * WH], fill=150)
        dw.ellipse([(gx - 0.02) * WW, (gy - 0.03) * WH, (gx + 0.02) * WW, (gy + 0.01) * WH], fill=150)
        dl.ellipse([(gx - 0.011) * WW, (gy - 0.012) * WH, (gx + 0.011) * WW, (gy + 0.02) * WH], fill=255)
        dl.rectangle([(gx - 0.011) * WW, (gy + 0.004) * WH, (gx + 0.011) * WW, (gy + 0.03) * WH], fill=255)
        wa = np.asarray(wash.filter(ImageFilter.GaussianBlur(3.0 * K)), np.float32) / 255.0
        grain = fbm2(WH, WW, 405, scales=(30, 80), amps=(1, .5))
        wa = wa * (0.7 + 0.6 * grain)
        la = np.asarray(lines.filter(ImageFilter.GaussianBlur(0.8 * K)), np.float32) / 255.0
        return np.clip(wa * 0.7 + la * 0.9 + ndimage.gaussian_filter(la, 5 * K) * 1.2, 0, 1.6).astype(np.float32)


def transform(img, c, out_w, out_h):
    cx, cy, z = c
    WW, WH = img.size
    vw, vh = WW * z, WH * z
    t = img.transform((out_w, out_h), Image.EXTENT,
                      (cx * WW - vw / 2, cy * WH - vh / 2, cx * WW + vw / 2, cy * WH + vh / 2), resample=Image.BILINEAR)
    a = np.asarray(t, np.float32) / 255.0
    return a[..., :3], a[..., 3]


def transform_f(arr, c, out_w, out_h, shift_x=0.0):
    """Camera transform of a float array laid out in painting shares (x shifted by shift_x shares)."""
    cx, cy, z = c
    h, w = arr.shape
    img = Image.fromarray(arr.astype(np.float32), "F")
    WW, WH = base.WW, base.WH
    vw, vh = WW * z, WH * z
    x0 = cx * WW - vw / 2 + shift_x * WW
    y0 = cy * WH - vh / 2
    t = img.transform((out_w, out_h), Image.EXTENT, (x0, y0, x0 + vw, y0 + vh), resample=Image.BILINEAR)
    return np.asarray(t, np.float32)


# -------------------------------------------------------------------------------------------------- text
def font(name, px):
    return ImageFont.truetype(os.path.join(FONTS, name), max(int(px), 6))


def text_block(lines, label=None, label_color=None, glow_color=WARM_WHITE, size=92, align="center", title=False,
               italic=True):
    k = H / 1080.0
    size = size * k
    fname = "cormorant-garamond-latin-700-normal.ttf" if (title or not italic) else "cormorant-garamond-latin-700-italic.ttf"
    f = font(fname, size)
    fl = font("jost-latin-500-normal.ttf", size * 0.34) if label else None
    lh = int(size * 1.12)
    widths = [f.getlength(s) for s in lines]
    sp = 0.22 * size * 0.34
    lw = sum(fl.getlength(c) for c in label.upper()) + sp * (len(label) - 1) if label else 0
    bw = int(max(widths + [lw]) + size * 1.2)
    top = int(size * 0.62) if label else int(size * 0.3)
    bh = int(top + lh * len(lines) + size * 0.45) if lines else int(size * 0.9)
    ink = Image.new("L", (bw, bh), 0)
    lab = Image.new("L", (bw, bh), 0)
    d = ImageDraw.Draw(ink)
    for i, s in enumerate(lines):
        x = (bw - widths[i]) / 2 if align == "center" else size * 0.6
        d.text((x, top + i * lh), s, font=f, fill=255)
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
    col = a[..., None] * C3(WARM_WHITE) + al[..., None] * C3(label_color or WARM_WHITE)
    light = glow[..., None] * C3(glow_color) * 0.42 + glow_l[..., None] * C3(label_color or glow_color) * 0.45
    alpha = np.clip(a + al, 0, 1)
    return dict(col=col.astype(np.float32), alpha=alpha.astype(np.float32), light=light.astype(np.float32), w=bw, h=bh,
                ink=a)


def put_text(F, blk, cx, cy, amount, reveal=1.0, seed=0, glow_boost=1.0, shade=0.0):
    if amount <= 0.001:
        return None
    x0, y0 = int(cx * W - blk["w"] / 2), int(cy * H - blk["h"] / 2)
    h, w = blk["h"], blk["w"]
    fx0, fy0, fx1, fy1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if fx0 >= fx1 or fy0 >= fy1:
        return None
    sl = (slice(fy0 - y0, fy1 - y0), slice(fx0 - x0, fx1 - x0))
    if reveal < 1.0:
        xs = np.arange(w, dtype=np.float32)[None, :] / w
        ys = np.arange(h, dtype=np.float32)[:, None] / h
        wob = 0.03 * np.sin(ys * 19 + seed) + 0.02 * np.sin(ys * 47 + 2 * seed)
        m = np.clip((reveal * 1.25 - xs + wob) / 0.18, 0, 1).astype(np.float32)[sl]
    else:
        m = np.ones((fy1 - fy0, fx1 - fx0), np.float32)
    a = blk["alpha"][sl] * m * amount
    region = F[fy0:fy1, fx0:fx1]
    if shade > 0:                              # a soft ink wash behind the words, for contrast on bright skies
        if "wash" not in blk:
            blk["wash"] = np.clip(ndimage.gaussian_filter(blk["alpha"], blk["h"] * 0.18) * 4.0, 0, 1)
        region *= (1.0 - shade * amount * blk["wash"][sl])[..., None]
    region += blk["light"][sl] * glow_boost * (m * amount)[..., None] * (1.0 - np.clip(region, 0, 1))
    region *= (1.0 - a[..., None])
    region += a[..., None] * blk["col"][sl]
    return (fx0, fy0, fx1, fy1)


# -------------------------------------------------------------------------------------------- looks by time
SKY = [  # (time, top, middle, horizon)
    (0.0, "#151b28", "#353f55", "#8f807c"), (FILL, "#1a2130", "#414c63", "#a3918b"),
    (V1, "#1a2232", "#3e4a62", "#9c8c8a"), (LIFT1, "#1c2333", "#4a5168", "#c09a88"),
    (78.0, "#1a2232", "#424c62", "#a08f8a"), (V2, "#1b2433", "#4a5568", "#8e98a6"),
    (LIFT2, "#1d2536", "#4b5568", "#b29a8e"), (HUSH - 1.0, "#1b2232", "#3e475c", "#857d80"),
    (HUSH + 2.0, "#0b1120", "#1c2640", "#3d4862"), (V3, "#0f162a", "#283350", "#5a6078"),
    (V3 + 7.0, "#1a2038", "#4a4566", "#c99a96"),
    (W_WISH3, "#1f2a44", "#5b5a7c", "#e0b0a0"), (LIFT3, "#222b42", "#5c5670", "#e9b98a"),
    (PEAK, "#2a2f44", "#6e5e6e", "#f6d095"), (W_TITLE, "#1f2638", "#4a4c62", "#c79f8a"),
    (236.0, "#141a2a", "#2a3348", "#6a6670"), (MUSIC_END + 2.0, "#0b1530", "#1b2742", "#3a4562"),
]
TINT = [(0.0, (0.90, 0.92, 0.97)), (FILL, (1.0, 1.0, 1.0)), (V2, (0.96, 0.99, 1.04)), (HUSH + 2.0, (0.74, 0.79, 0.92)),
        (V3, (0.82, 0.85, 0.95)), (W_WISH3, (1.05, 1.0, 1.0)), (PEAK, (1.16, 1.06, 0.96)), (W_TITLE, (1.0, 0.98, 0.98)),
        (MUSIC_END + 2.0, (0.74, 0.79, 0.92))]
FAR_TINT = [(0.0, (1.0, 1.0, 1.0)), (V3, (0.9, 0.92, 1.0)), (W_WISH3, (1.25, 1.08, 1.05)), (PEAK, (1.35, 1.18, 1.0)),
            (W_TITLE + 6, (1.0, 1.0, 1.0)), (MUSIC_END + 2, (0.8, 0.85, 0.95))]
MIST = [(0.0, 0.42), (V2 - 2, 0.42), (V2 + 4, 0.80), (LIFT2, 0.62), (W_JOY + 4, 0.30), (HUSH, 0.0), (V3 + 6, 0.25),
        (LIFT3, 0.22), (PEAK, 0.12), (W_TITLE, 0.30), (MUSIC_END + 2.0, 0.28)]
STARS = [(0.0, 0.10), (FILL, 0.18), (V2, 0.12), (HUSH - 1.0, 0.2), (HUSH + 2.5, 1.0), (V3 + 1.0, 0.9), (V3 + 8.0, 0.35), (W_WISH3, 0.15),
         (W_TITLE + 4, 0.2), (MUSIC_END, 0.85)]
CLOUD = [(0.0, 0.55), (V2, 0.75), (HUSH - 1, 0.6), (HUSH + 2, 0.0), (V3 + 4, 0.35), (W_WISH3, 0.75), (TOTAL, 0.45)]
CITY = [(0.0, 0.0), (W_WISH3 - 1, 0.0), (W_KINGDOM, 0.55), (LIFT3, 0.7), (PEAK - 0.1, 0.85), (PEAK + 0.5, 1.3),
        (W_TITLE, 1.0), (236.0, 0.55), (MUSIC_END + 4.0, 0.0)]
CLOUD_OPEN = [(0.0, 0.0), (W_WISH3 - 2, 0.0), (W_KINGDOM, 0.55), (LIFT3, 0.7), (PEAK, 1.1), (W_TITLE, 1.0),
              (MUSIC_END + 4.0, 0.0)]
LAMP = [(0.0, 0.05), (W_PATH - 1.0, 0.08), (W_PATH, 0.35), (W_WISH1, 0.5), (V2, 0.45), (W_RETURN1, 0.7),
        (HUSH, 0.55), (W_WISH3, 0.7), (LIFT3, 0.8), (PEAK - 0.05, 0.85), (PEAK + 0.4, 1.6), (PEAK + 4.0, 1.15),
        (MUSIC_END, 1.0), (TOTAL, 0.95)]
WARMTH = [(0.0, 0.08), (LIFT1, 0.25), (78.0, 0.15), (V2, 0.05), (LIFT2, 0.2), (HUSH, 0.0), (W_WISH3, 0.32),
          (PEAK, 0.55), (236.0, 0.12), (MUSIC_END + 2.0, 0.04)]
RIPPLE = [(0.0, 1.0), (HUSH - 0.5, 1.0), (HUSH + 1.5, 0.1), (V3, 0.1), (V3 + 4, 0.8), (MUSIC_END, 0.8),
          (MUSIC_END + 4, 0.45)]


# --------------------------------------------------------------------------------------------------- the story
FIG_H = 0.052                       # an adult's height in painting shares


class Actor:
    """A person of light on a timeline of (time, x, y) keys; walks between keys with one step per beat."""

    def __init__(self, keys, color=GOLD, h=FIG_H, t_in=-1e9, t_out=1e9, fade=1.0):
        self.keys = keys
        self.color = color
        self.h = h
        self.t_in, self.t_out, self.fade = t_in, t_out, fade

    def at(self, t):
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1], ks[0][2], 0.0
        if t >= ks[-1][0]:
            return ks[-1][1], ks[-1][2], 0.0
        for i in range(len(ks) - 1):
            if ks[i][0] <= t <= ks[i + 1][0]:
                a, b = ks[i], ks[i + 1]
                u = (t - a[0]) / max(b[0] - a[0], 1e-6)
                mode = a[3] if len(a) > 3 else "walk"
                if mode == "ease":
                    u = float(smooth(u))
                return a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u, \
                    (b[1] - a[1]) / max(b[0] - a[0], 1e-6)
        return ks[-1][1], ks[-1][2], 0.0

    def alpha(self, t):
        return ease(t, self.t_in, self.t_in + self.fade) * (1.0 - ease(t, self.t_out - self.fade, self.t_out))


class Story:
    def __init__(self, L):
        self.L = L
        hs = L.houses
        path_ids = [i for i, h in enumerate(hs) if h["s"] is not None]
        extra = [i for i, h in enumerate(hs) if h["s"] is None]
        self.t_light = np.full(len(hs), 1e9)
        self.heart = [GOLD] * len(hs)
        # Greeting: windows along the path light one a beat from the greeting
        for i, t in zip(path_ids[:8], [LIFT1] + R.beats_from(LIFT1 + 0.3, 7)):
            self.t_light[i], self.heart[i] = t, GREETING
        # Consideration: the next three on every second beat of the caring line
        for i, t in zip(path_ids[8:11], R.beats_from(W_CARE + 0.5, 3, every=2)):
            self.t_light[i], self.heart[i] = t, CONSIDERATION
        # the lost come home: one house by the water per downbeat from the joy line
        self.home_t = R.downs_from(W_JOY - 3.0, 7)
        for i, t in zip(extra[:7], self.home_t):
            self.t_light[i], self.heart[i] = t, INCLUSIVENESS
        rest = path_ids[11:] + extra[7:]
        for i, t, col in zip(rest, R.beats_from(LIFT3 + 1.0, 6, every=4), [GRATITUDE, GOLD, GREETING, CONSIDERATION,
                                                                          GOLD, INCLUSIVENESS]):
            self.t_light[i], self.heart[i] = t, col
        self.extra = extra

        sy = SHORE - 0.001
        bx = BENCH[0]
        # the traveler: sits alone, is greeted, rises, takes a lantern on the second lift, walks home
        self.tr = Actor([(0.0, bx, sy), (W_CARE + 3.5, bx, sy), (W_UNITE, bx + 0.01, sy), (78.0, bx + 0.02, sy, "ease"),
                         (LIFT2 + 0.5, bx + 0.02, sy), (LIFT2 + 2.0, 0.50, SHORE + 0.02),
                         (W_JOY - 2.0, 0.30, SHORE + 0.115), (W_JOY + 0.5, 0.30, SHORE + 0.115),
                         (W_JOY + 8.0, 0.43, SHORE + 0.003), (HUSH, 0.46, sy), (W_GOBACK, 0.46, sy)],
                        color=COOL)
        # the helper: walks past (busy), stops and turns back (noticing), comes back to the bench
        b = R.beats_from(W_EARNEST1, 30)
        notice = b[0]
        self.notice_t = notice
        self.arrive_t = W_ANSWER1 + 0.4
        self.he = Actor([(17.0, 0.30, sy), (notice, bx + 0.115, sy), (notice + 2.2, bx + 0.115, sy),
                         (self.arrive_t, bx + 0.028, sy), (W_CARE + 3.5, bx + 0.028, sy), (W_UNITE, bx + 0.045, sy),
                         (78.0, bx + 0.05, sy, "ease"), (LIFT2 + 1.0, bx + 0.05, sy), (LIFT2 + 3.0, 0.56, SHORE + 0.02),
                         (W_JOY - 2.0, 0.66, SHORE + 0.10), (W_JOY + 0.5, 0.66, SHORE + 0.10),
                         (W_JOY + 8.0, 0.55, SHORE + 0.003), (HUSH, 0.52, sy)], color=GOLD, t_in=16.0)
        # busy passers-by in the opening (not unkind, just not noticing), walking the other way
        self.passers = [Actor([(2.0 + 5.5 * j, 0.66 + 0.02 * j, sy), (11.0 + 5.5 * j, 0.33, sy)], color="#d9c08a",
                              t_in=2.0 + 5.5 * j, t_out=11.0 + 5.5 * j, fade=1.2) for j in range(3)]
        # villagers who step out of their doors on the uniting line and stay as the family on the shore
        door = [(0.442, SHORE - 0.002), (0.400, SHORE - 0.002), (0.48, SHORE - 0.030), (0.55, SHORE - 0.055)]
        self.vill = []
        ub = R.beats_from(W_UNITE, 12)
        for j, (x, y) in enumerate(door):
            tx = bx - 0.03 - 0.022 * j if j < 2 else bx + 0.075 + 0.022 * (j - 2)
            self.vill.append(Actor([(ub[j * 2], x, y), (ub[j * 2] + 4.5, tx, sy), (LIFT2 + 1.0 + 0.6 * j, tx, sy),
                                    (LIFT2 + 4.0 + 0.6 * j, 0.36 + 0.09 * j, SHORE + 0.03),
                                    (W_JOY - 1.5, 0.18 + 0.15 * j, SHORE + 0.09 + 0.025 * (j % 2)),
                                    (W_JOY + 1.0, 0.18 + 0.15 * j, SHORE + 0.09 + 0.025 * (j % 2)),
                                    (W_JOY + 9.0, 0.38 + 0.05 * j, SHORE + 0.003), (HUSH, 0.38 + 0.05 * j, sy)],
                                   color=GOLD, t_in=ub[j * 2], fade=0.8))
        # the lost: faint lights far out on the water, found on the second lift, brought home
        self.lost = []
        for j in range(6):
            fx = [0.18, 0.30, 0.66, 0.33, 0.48, 0.63][j]
            fy = SHORE + [0.09, 0.115, 0.10, 0.14, 0.12, 0.135][j]
            gx = [0.36, 0.31, 0.61, 0.41, 0.49, 0.56][j]
            self.lost.append(dict(x=fx, y=fy, home=(gx + 0.01 * (j % 2), sy), t_found=W_JOY - 1.0 + 0.7 * j))
        # lantern-bearers: the traveler, the helper and the villagers (their keys above walk them out)
        # the procession home: 40 small lights over the bridge
        self.bridge = [(0.53, SHORE + 0.004), (0.60, 0.48), (0.30, 0.34), (L.gate[0], L.gate[1] + 0.04)]
        self.nine_t = R.beats_from(W_PRACTICE, 9)
        ax, ay = 0.50, 0.072
        self.nine_to = [(ax - 0.24 + 0.06 * k, ay + 0.035 * (1 - math.sin(math.pi * k / 8.0))) for k in range(9)]
        gx, gy = L.gate
        self.accents = [(LIFT1, bx + 0.012, SHORE - 0.022, GREETING, 0.05), (W_CARE, bx + 0.014, SHORE - 0.025,
                        CONSIDERATION, 0.04), (LIFT2, 0.40, SHORE - 0.02, ORANGE, 0.08),
                        (W_JOY, 0.45, SHORE + 0.06, INCLUSIVENESS, 0.07), (W_WISH3, 0.45, SHORE - 0.02, GRATITUDE, 0.07),
                        (LIFT3, 0.47, SHORE - 0.02, GOLD, 0.08), (W_GOBACK, 0.53, SHORE, GOLD, 0.06),
                        (PEAK, gx, gy + 0.02, "#fff1cf", 0.16), (W_TITLE, 0.50, 0.25, GOLD, 0.06)]
        # peace rings (time, x, strength): on every expression and the measured lifts
        self.rings = [(LIFT1, bx + 0.01, 1.0), (W_CARE, bx + 0.02, 0.9), (W_RETURN1, L.lamp[0], 0.7),
                      (W_RETURN2, L.lamp[0], 0.6), (LIFT2, 0.47, 0.9), (W_JOY, 0.45, 1.0), (HUSH + 0.4, 0.5, 0.5),
                      (W_WISH3, 0.48, 0.8), (LIFT3, 0.50, 0.8), (PEAK, 0.48, 1.4), (W_TITLE, 0.50, 0.7),
                      (MUSIC_END + 1.0, 0.50, 0.5)]

    # ............................................................................................ the bridge
    def bridge_pt(self, u):
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = self.bridge
        v = 1 - u
        return (v ** 3 * x0 + 3 * v * v * u * x1 + 3 * v * u * u * x2 + u ** 3 * x3,
                v ** 3 * y0 + 3 * v * v * u * y1 + 3 * v * u * u * y2 + u ** 3 * y3)


# ------------------------------------------------------------------------------------------------- the film
class Film:
    def __init__(self):
        self.L = Layers()
        self.S = Story(self.L)
        L = self.L
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
        g = fbm2(H, W, 1, scales=(40, 90, 200), amps=(1, .6, .4))
        fib = np.random.default_rng(2).random((H, W)).astype(np.float32)
        fib = ndimage.gaussian_filter(fib, (0.6, 2.2))
        fib = (fib - fib.mean()) / (fib.std() + 1e-6)
        xx = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
        vig = 1.0 - 0.22 * np.clip((xx ** 2 * 0.6 + ((yy - 0.5) * 2) ** 2 * 0.5) - 0.25, 0, 1)
        self.paper = ((1.0 + 0.05 * (g - 0.5) + 0.02 * fib) * vig).astype(np.float32)
        self.yy = yy
        self.title_big = text_block(["May No One Ever Feel Lonely"], size=100, title=True)
        self.tag_big = text_block(["The Words of Mother’s Love That Bring Peace"], size=50)
        self.title = text_block(["May No One Ever Feel Lonely"], size=46, title=True, align="left")
        self.tag = text_block(["The Words of Mother’s Love That Bring Peace"], size=28, align="left")
        ph = lambda lines, lab, col, size: text_block(lines, label=lab, label_color=col, glow_color=col, size=size)  # noqa
        # (block, screen x, screen y, t_in, t_read0, t_read1, t_out, colour)
        self.words = [
            (ph(["“How are you?”"], "Greeting", GREETING, 104), 0.30, 0.25, LIFT1, LIFT1 + 1.2, 61.6, 63.0,
             GREETING),
            (ph(["“Can I give you a hand", "with anything?”"], "Consideration", CONSIDERATION, 86),
             0.30, 0.32, W_CARE, W_CARE + 1.3, 74.6, 76.0, CONSIDERATION),
            (ph(["“It’s okay. I understand.”"], "Inclusiveness", INCLUSIVENESS, 92),
             0.31, 0.28, W_JOY, W_JOY + 1.4, 132.4, 134.0, INCLUSIVENESS),
            (ph(["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"], "Gratitude",
                GRATITUDE, 74), 0.27, 0.45, W_WISH3, W_WISH3 + 1.5, 169.0, 170.6, GRATITUDE),
        ]
        self.wml = text_block(["The Words of Mother’s Love"], size=60, glow_color=GOLD)
        self.nine_labels = [text_block([], label=lab, label_color=c, glow_color=c, size=70)
                            for lab, c in zip(NINE_LABELS, NINE_GLOW)]
        self.text_boxes = []
        self.fig_boxes = []
        # petals: each high-strings hit lets one blossom go from the branch
        self.petal_sprites = []
        for k in range(6):
            n = 24
            img = Image.new("L", (n * 3, n * 3), 0)
            d = ImageDraw.Draw(img)
            a = k * math.pi / 6
            pts = [(n * 1.5 + math.cos(a + s) * n * (0.9 if j % 2 == 0 else 0.45),
                    n * 1.5 + math.sin(a + s) * n * (0.5 if j % 2 == 0 else 0.3))
                   for j, s in enumerate(np.linspace(0, 2 * math.pi, 9)[:-1])]
            d.polygon(pts, fill=255)
            self.petal_sprites.append(np.asarray(img.resize((n, n), Image.LANCZOS), np.float32) / 255.0)

    # ............................................................................................. sky
    def sky(self, t, c_sky):
        cx, cy, z = c_sky
        wy = (cy - z / 2) + self.yy * z                      # painting y of each screen row
        top, mid, low = (key(t, [(k[0], k[i]) for k in SKY]) for i in (1, 2, 3))
        u = np.clip(wy / 0.60, 0, 1)[..., None]
        sky = np.where(u < 0.55, top + (mid - top) * smooth(u / 0.55), mid + (low - mid) * smooth((u - 0.55) / 0.45))
        F = np.empty((H, W, 3), np.float32)
        F[:] = sky
        # warmth from the horizon grows with the loudness (the whole world warms when we answer)
        warm = float(key(t, WARMTH)) * (0.6 + 0.6 * R.env_smooth("loudness", t, 1.0, what="horizon warmth"))
        if warm > 0.002:
            xs = np.linspace(cx - z / 2, cx + z / 2, W, dtype=np.float32)[None, :]
            wg = np.exp(-(((xs - 0.45) / 0.40) ** 2 + ((wy - 0.60) / 0.13) ** 2)) * warm
            F += wg[..., None] * (C3("#e8a77c") - F)
        # ink clouds drifting (two speeds); they part over the city in verse 3 as the build grows
        cl = float(key(t, CLOUD))
        if cl > 0.01:
            for sp, k_, off in ((0.0016, 1.0, 0.0), (0.0024, 0.6, 0.30)):
                a = transform_f(self.L.clouds, c_sky, W, H, shift_x=t * sp + off)
                op = float(key(t, CLOUD_OPEN)) + 0.25 * R.build(t, what="clouds part")
                if op > 0.01:
                    gx, gy = self.L.gate
                    xs = np.linspace(cx - z / 2, cx + z / 2, W, dtype=np.float32)[None, :]
                    hole = np.exp(-(((xs - gx) / (0.25 * op + 0.01)) ** 2 + ((wy - gy) / (0.16 * op + 0.01)) ** 2))
                    a = a * (1.0 - np.clip(hole * 1.4, 0, 1))
                lit = float(key(t, WARMTH))
                col = C3("#2a3245") * (1 - lit) + C3("#c89a8a") * lit
                F *= 1.0 - (a * cl * k_ * 0.75)[..., None]
                F += (a * cl * k_ * 0.75)[..., None] * col
        # stars: twinkle on the beat; a few sparkle on each high-strings hit
        st = float(key(t, STARS))
        if st > 0.01:
            s = transform_f(self.L.stars, c_sky, W, H)
            tw = 0.8 + 0.2 * R.beat(t, 0.3, what="stars twinkle")
            F += (s * st * tw * 1.2)[..., None] * C3("#f4efe2") * (1.0 - F)
        for (th, sv, k) in R.hits_between("strings_high", t - 0.6, t, 0.3, what="star sparkles"):
            a = t - th
            sx, sy_ = hsh(k, 1) * W, hsh(k, 2) * H * 0.38
            kk = sv * math.exp(-a / 0.18) * (0.3 + st)
            add_light(F, sx, sy_, 1.4, C3("#fff6e4"), 1.4 * kk)
            add_light(F, sx, sy_, 6.0, C3("#fff6e4"), 0.25 * kk)
        # the city of light: revealed in verse 3, breathes with the brass
        ck = float(key(t, CITY))
        if ck > 0.01:
            a = transform_f(self.L.city, c_sky, W, H)
            br = 0.75 + 0.35 * R.env("brass_mid", t, what="city glow") + 0.3 * R.hit("brass_mid", t, 0.4, 0.4)
            F += (np.clip(a * ck * br, 0, 1.6))[..., None] * C3("#f6d59a") * (1.0 - np.clip(F, 0, 1)) * 0.85
        return F

    # ............................................................................................. a frame
    def frame(self, t, record=False):
        L, S = self.L, self.S
        c = cam(t)
        c_sky = layer_cam(c, LAYER_DEPTH["sky"])
        c_far = layer_cam(c, LAYER_DEPTH["far"])
        c_near = (0.5 + (c[0] - 0.5) * 0.5, 0.5 + (c[1] - 0.5) * 0.5, 1.0 - (1.0 - c[2]) * 0.22)
        F = self.sky(t, c_sky)
        # far ranges: breathe with the low strings (the mountains swell with the loudness)
        col, a = transform(L.far, c_far, W, H)
        tint = np.asarray(key(t, FAR_TINT), np.float32) * (0.95 + 0.12 * R.env_smooth("strings_low", t, 0.6,
                                                                                         what="far hills breathe"))
        F *= (1.0 - a)[..., None]
        F += col * tint
        # the mountain glow behind the hill on builds
        bd = R.build(t)
        # the hill and the village
        col, a = transform(L.hill, c, W, H)
        F *= (1.0 - a)[..., None]
        F += col * np.asarray(key(t, TINT), np.float32)
        zpx = W / c[2]                                     # screen px per painting width share
        hpx_unit = H / c[2]
        shore_y = to_screen(c, 0.5, SHORE)[1]
        # the lamp at the top (Mother's lamp): breathes with the voice, flares with the brass
        lk = float(key(t, LAMP))
        lx, ly = to_screen(c, L.lamp[0], L.lamp[1] + 0.002)
        voice = R.env_smooth("vocals", t, 0.4, what="lamp breathes with the voice")
        flare = R.hit("brass_mid", t, 0.45, 0.3, what="lamp flares")
        lamp_k = lk * (0.8 + 0.35 * voice + 0.5 * flare)
        add_light(F, lx, ly, 0.006 * zpx, C3("#fff3dc"), 1.6 * lamp_k)
        add_light(F, lx, ly, 0.022 * zpx, C3(ORANGE), 0.8 * lamp_k)
        add_light(F, lx, ly + 0.01 * hpx_unit, 0.09 * zpx, C3(GOLD), 0.35 * lamp_k * (0.5 + bd))
        # rays from the lamp on the lifts and builds
        rays = lk * (0.3 * R.env("brass_mid", t) + 0.7 * bd) * window(t, FILL, FILL + 2, MUSIC_END, MUSIC_END + 3)
        if rays > 0.03:
            self.rays(F, lx, ly, rays, t)
        # windows: light one by one (story), breathe on every beat, swell with the loudness
        bt = R.beat(t, 0.28, what="windows breathe")
        lo = R.loud(t, what="windows swell")
        for i, h in enumerate(L.houses):
            age = t - S.t_light[i]
            if age < 0:
                continue
            kon = smooth(age / 0.35) * (1.0 + 0.6 * math.exp(-age * 2.0)) * (0.78 + 0.14 * bt + 0.16 * lo)
            if t > PEAK:
                kon *= 1.0 + 0.5 * math.exp(-(t - PEAK) / 3.0)
            for (wx, wy, ww, wh) in h["wins"]:
                x, y = to_screen(c, wx, wy)
                add_light(F, x, y, max(ww * zpx * 0.45, 0.8), C3("#fff1cf"), 1.4 * kon)
                add_light(F, x, y, ww * zpx * 1.6, C3(GOLD), 0.45 * kon)
                add_light(F, x, y + wh * hpx_unit, ww * zpx * 5.0, C3(ORANGE), 0.10 * kon)
            # a small heart of the expression's colour rises from the window as it lights
            if 0.2 < age < 3.2:
                a_ = age - 0.2
                x, y = to_screen(c, h["wins"][0][0], h["wins"][0][1])
                self.heart(F, x + 5 * math.sin(a_ * 2 + i) * zpx / 2000, y - (0.012 + 0.016 * a_) * hpx_unit,
                           0.0035 * zpx, S.heart[i], smooth(a_ / 0.4) * (1 - smooth((a_ - 2.0) / 1.0)))
        # fireflies: every piano note lets a spark rise from a lit window (or the lamp before any window is lit)
        lit = [i for i in range(len(L.houses)) if S.t_light[i] < t]
        for (th, sv, k) in R.hits_between("piano", t - 3.2, t, 0.15, what="fireflies from the windows"):
            a_ = t - th
            if lit:
                h = L.houses[lit[k % len(lit)]]
                ox, oy = h["wins"][0][0], h["wins"][0][1]
            else:
                ox, oy = L.lamp[0] + (hsh(k, 7) - 0.5) * 0.3, SHORE - 0.02 - hsh(k, 8) * 0.15
            x = ox + 0.012 * math.sin(a_ * 1.7 + k) + (hsh(k, 3) - 0.5) * 0.02 * a_
            y = oy - 0.022 * a_ - 0.004 * a_ * a_
            sx, sy_ = to_screen(c, x, y)
            kk = sv * smooth(a_ / 0.08) * (1 - smooth((a_ - 1.8) / 1.4)) * (0.6 + 0.4 * math.sin(a_ * 9 + k))
            add_light(F, sx, sy_, 0.0012 * zpx + 0.6, C3("#fff3c8"), 1.3 * kk)
            add_light(F, sx, sy_, 0.006 * zpx, C3(GOLD), 0.35 * kk)
        # footprints of light down the path from the lamp to the lonely one, one a beat (verse 1)
        fp = R.beats_from(W_PATH, 12)
        if fp[0] - 0.1 < t < LIFT1 + 6:
            P = L.path
            for j, tb in enumerate(fp):
                a_ = t - tb
                if a_ < 0:
                    break
                u = 1.0 - (j + 1) / 13.0
                q = P[int(u * (len(P) - 1))]
                side = 0.004 if j % 2 else -0.004
                sx, sy_ = to_screen(c, q[0] + side, q[1] + 0.001)
                kk = (1.0 + 1.2 * math.exp(-a_ / 0.25)) * (1 - ease(t, LIFT1 + 2, LIFT1 + 6)) * 0.7
                self._mark("beat", "footprints of light")
                add_light(F, sx, sy_, 0.0025 * zpx, C3("#fff3dc"), kk)
                add_light(F, sx, sy_, 0.008 * zpx, C3(GOLD), 0.3 * kk)
        # people of light (above the water line); their reflections are made with the water
        self.props(F, t, c, hpx_unit, zpx)
        figs = self.people(t, c, F, shore_y, hpx_unit, 0)
        # the key moments strike on their measured frame: a burst of the moment's colour where it happens
        for (tk, wx, wy, colr, size) in self.S.accents:
            a_ = t - tk
            if 0.0 <= a_ < 2.0:
                sx, sy_ = to_screen(c, wx, wy)
                k_ = math.exp(-a_ / 0.3)
                add_light(F, sx, sy_, size * zpx * (0.6 + 0.6 * a_), C3(colr), 0.9 * k_)
                add_light(F, sx, sy_, size * zpx * 0.15, C3("#fff6e4"), 1.2 * k_)
                R._mark("impact", "key moment bursts")
        # mist: drifts, thickens with the low strings
        mk = float(key(t, MIST)) * (0.85 + 0.3 * R.env_smooth("strings_low", t, 1.0, what="mist swells"))
        if mk > 0.01:
            m = transform_f(L.mist, c_far, W, H, shift_x=t * 0.0035)
            wy = (c[1] - c[2] / 2) + self.yy[:, 0] * c[2]
            band = np.interp(wy, np.linspace(0, 1, base.WH), L.mist_band[:, 0]).astype(np.float32)[:, None]
            ma = np.clip((m - 0.35) * 1.6, 0, 1) * band * mk
            F *= (1 - ma[..., None] * 0.8)
            F += ma[..., None] * 0.8 * C3("#9aa3b1")
        # the water: a mirror of everything above, ripples with the bass, calm behind the peace rings
        self.water(F, t, c, shore_y, zpx)
        # lantern-bearers and lost lights on the water (drawn after the water with their own reflections)
        self.on_water(F, t, c, shore_y, hpx_unit, zpx, figs)
        figs += self.people(t, c, F, shore_y, hpx_unit, 1)
        # the bridge of light and the procession (verse 3 to the end)
        self.bridge(F, t, c, zpx, hpx_unit, shore_y)
        # the arch of nine lights
        self.arch(F, t, c, zpx)
        # near bank, reeds and the plum branch (they sway with the bass); petals on the high strings
        cn = c_near
        sway = 0.0015 * math.sin(t * 0.9) + 0.0012 * R.env_smooth("bass", t, 0.5, what="reeds and branch sway") \
            * math.sin(t * 2.1)
        col, a = transform(L.near, (cn[0] + sway, cn[1], cn[2]), W, H)
        F *= (1.0 - a * 0.94)[..., None]
        F += col * 0.94
        self.blossoms(F, t, cn, sway)
        # the peak: gold pours over the hills and the lake
        fl = window(t, PEAK - 0.05, PEAK + 0.05, PEAK + 0.6, PEAK + 7.0)
        if fl > 0.01:
            g = np.exp(-((self.yy - 0.35) / 0.5) ** 2)[..., None]
            F += (1.0 - np.clip(F, 0, 1)) * fl * 0.30 * g * C3("#ffd68a")
        # impacts: the biggest whole-band hits bloom the whole picture gently
        imp = R.hit("impact", t, 0.35, 0.5, what="whole picture bloom")
        if imp > 0.01:
            F += (1.0 - np.clip(F, 0, 1)) * imp * 0.07 * C3("#ffe6b8")
        # text
        self.text_boxes = []
        self.texts(F, t, c)
        F *= self.paper[..., None]
        fade = float(smooth(t / 1.0))
        if fade < 1.0:
            F *= 0.06 + 0.94 * fade
        self.fig_boxes = figs
        return (np.clip(F, 0, 1) * 255.0 + 0.5).astype(np.uint8)

    def _mark(self, name, what):
        R._mark(name, what)

    # ............................................................................................. pieces
    def heart(self, F, x, y, size, color, k):
        if k <= 0.01 or size < 2:
            return
        n = max(int(size * 2), 6)
        img = Image.new("L", (n * 4, n * 4), 0)
        tt = np.linspace(0, 2 * np.pi, 120)
        hx = 16 * np.sin(tt) ** 3
        hy = 13 * np.cos(tt) - 5 * np.cos(2 * tt) - 2 * np.cos(3 * tt) - np.cos(4 * tt)
        ImageDraw.Draw(img).polygon([(n * 2 + a * n * 4 / 38, n * 2 - b * n * 4 / 38) for a, b in zip(hx, hy)], fill=255)
        m = np.asarray(img.resize((n, n), Image.LANCZOS), np.float32) / 255.0
        col = m[..., None] * C3(color) * k
        _blit_over(F, col, m * k, int(x - n / 2), int(y - n / 2))
        add_light(F, x, y, size * 0.8, C3(color), 0.25 * k)

    def rays(self, F, x, y, k, t):
        """Soft fan of light from the lamp, slowly turning; strength follows the brass and the build."""
        h, w = F.shape[:2]
        ys, xs = np.mgrid[0:h:4, 0:w:4].astype(np.float32)
        dx, dy = xs - x, ys - y
        r = np.sqrt(dx * dx + dy * dy) + 1.0
        ang = np.arctan2(dy, dx)
        fan = (0.5 + 0.5 * np.cos(ang * 9 + t * 0.15)) ** 6 + 0.6 * (0.5 + 0.5 * np.cos(ang * 5 - t * 0.1)) ** 8
        fall = np.exp(-r / (0.45 * w)) * (dy < h * 0.25)
        g = (fan * fall * k * 0.10).astype(np.float32)
        g = np.repeat(np.repeat(g, 4, 0), 4, 1)[:h, :w]
        g = ndimage.uniform_filter(g, 5)
        F += (1.0 - np.clip(F, 0, 1)) * g[..., None] * C3("#ffd9a0")

    def people(self, t, c, F, shore_y, hu, phase):
        S = self.S
        boxes = []
        bi = R.beat_index(t)

        def put(actor, pose, x=None, y=None, k=1.0):
            ax, ay, vx = actor.at(t)
            x = ax if x is None else x
            y = ay if y is None else y
            al = actor.alpha(t) * k
            if t > W_GOBACK + 1.5:                 # the shore empties into the procession, nearest first
                dl = W_GOBACK + 1.5 + abs(x - 0.53) * 40.0
                al *= 1.0 - ease(t, dl, dl + 1.5)
            on_water = y > SHORE + 0.002
            if al <= 0.01 or on_water != bool(phase):
                return None
            if abs(vx) > 1e-4 and pose.sit < 0.5 and pose.kneel < 0.5:
                pose.walk = bi % 1.0 * 0.5 + (math.floor(bi) % 2) * 0.5   # one step per beat
                pose.bob = 0.008 * abs(math.sin(bi * math.pi))
                pose.facing = 1 if vx > 0 else -1
                R._mark("beat", "footsteps")
            pose.bright *= al
            sx, sy_ = to_screen(c, x, y)
            res = draw_figure(F, sx, sy_, actor.h * hu * (0.9 if pose.kneel else 1.0), pose,
                              refl=sy_ if on_water else shore_y)
            if res:
                boxes.append(res[1])
            return res

        vo = R.env("vocals", t, what="figures glow with the voice")

        def gr_bow(t_, delay):
            return window(t_, W_WISH3 + 0.4 + delay, W_WISH3 + 1.3 + delay, W_WISH3 + 3.8 + delay, W_WISH3 + 5.0 + delay)
        # passers-by
        for a in S.passers:
            put(a, Pose(color=C3("#d9c08a"), bright=0.55, facing=-1))
        # the traveler
        tr_w = ease(t, LIFT1, LIFT1 + 3.0)                         # warms when greeted
        tcol = C3(COOL) * (1 - tr_w) + C3(GOLD) * tr_w
        greet_glow = 1.0 + 0.5 * R.hit("vocals", t, 0.5, 0.4) * tr_w
        sitting = t < W_CARE + 2.5
        rise = ease(t, W_CARE + 1.5, W_CARE + 3.0)
        lantern = strike(t, LIFT2) * (1 - ease(t, HUSH - 2, HUSH))
        trp = Pose(color=tcol, bright=(0.55 + 0.45 * tr_w) * greet_glow + 0.1 * vo, facing=1,
                   sit=1.0 if sitting and rise < 0.5 else 0.0, lean=0.22 * (1 - tr_w) + (0.05 if sitting else 0),
                   bundle=(1.0 - ease(t, W_CARE, W_CARE + 1.5)) if t < W_CARE + 2 else 0.0,
                   head_tilt=-0.25 * (1 - ease(t, W_PATH, W_HEAVEN)) * (1 - tr_w) + 0.15 * ease(t, W_PATH, W_HEAVEN),
                   reach=0.8 * window(t, W_CARE + 1.0, W_CARE + 2.0, W_CARE + 5.5, W_CARE + 6.5),
                   lantern=lantern, arm_up=0.35 * lantern)
        res_tr = put(S.tr, trp)
        # the helper: walks past, stops, turns (noticing), comes back, bows and kneels, takes the bundle
        hx, hy, hv = S.he.at(t)
        turning = S.notice_t < t < S.notice_t + 2.2
        bow = window(t, S.arrive_t, S.arrive_t + 0.8, LIFT1 + 1.6, LIFT1 + 2.6)
        kneel = window(t, LIFT1 + 2.0, LIFT1 + 2.8, W_CARE - 0.5, W_CARE + 0.5)
        hcol = C3(GOLD) * (1 - 0.5 * window(t, LIFT1 - 0.5, LIFT1 + 0.5, 62.0, 64.0)) + \
            C3("#ff9a8a") * 0.5 * window(t, LIFT1 - 0.5, LIFT1 + 0.5, 62.0, 64.0)
        hep = Pose(color=hcol, bright=1.0 + 0.1 * vo, facing=(1 if t < S.notice_t + 1.1 else -1),
                   lean=0.32 * bow + 0.10 * kneel, kneel=1.0 if kneel > 0.5 else 0.0,
                   bundle=(2.0 if W_CARE + 1.0 < t < LIFT2 - 1.5 else 0.0),
                   reach=0.9 * window(t, W_CARE + 0.8, W_CARE + 1.8, W_CARE + 5.5, W_CARE + 6.5),
                   lantern=strike(t, LIFT2) * (1 - ease(t, HUSH - 2, HUSH)),
                   head_tilt=0.2 * turning)
        if turning:
            hep.walk = -1
        res_he = put(S.he, hep)
        # warm coral light gathers between them as the greeting is spoken; rose light along the offered arm
        gk = strike(t, LIFT1) * (1.0 - ease(t, 61.0, 63.0))
        if gk > 0.01:
            mx, my = to_screen(c, BENCH[0] + 0.014, SHORE - 0.022)
            add_light(F, mx, my, 0.012 * W / c[2], C3(GREETING), 0.9 * gk * (0.7 + 0.5 * R.beat(t, 0.3)))
            add_light(F, mx, my, 0.04 * W / c[2], C3(GREETING), 0.30 * gk)
        ck = window(t, W_CARE + 0.8, W_CARE + 1.8, 74.0, 76.0)
        if ck > 0.01 and res_tr and res_he:
            (x1, y1), (x2, y2) = res_tr[0], res_he[0]
            for u in np.linspace(0, 1, 7):
                add_light(F, x1 + (x2 - x1) * u, y1 + (y2 - y1) * u, 0.004 * W / c[2], C3(CONSIDERATION),
                          0.6 * ck * (0.6 + 0.4 * math.sin(u * 6 - t * 5)))
        # villagers
        for j, a in enumerate(S.vill):
            lan = strike(t, LIFT2) * (1 - ease(t, HUSH - 2, HUSH))
            put(a, Pose(color=C3(GOLD), bright=0.9 + 0.1 * vo, facing=1 if j % 2 else -1, lantern=lan,
                        arm_up=0.35 * lan, lean=0.25 * gr_bow(t, 0.6)))
        # the found ones walking home with their helpers, then all on the shore
        for j, lo in enumerate(S.lost):
            p = self.lost_pos(t, j)
            if p is None or p[2] < 0.5:
                continue
            x, y, form = p
            bw = gr_bow(t, 0.0)
            res = put(Actor([(0, x, y)], t_in=lo["t_found"], fade=1.0),
                      Pose(color=C3("#e7dcc4") * (1 - 0.4 * bw) + C3(GRATITUDE) * 0.4 * bw, bright=0.85 + 0.2 * bw,
                           facing=-1 if j % 2 else 1, lean=0.38 * bw), x=x, y=y)
            # gratitude: warm light rises from each found one toward the one who came for them
            gk = window(t, W_WISH3 + 0.6, W_WISH3 + 1.6, W_WISH3 + 7.0, W_WISH3 + 9.0)
            if gk > 0.01 and res:
                hx_, hy_ = res[0]
                for m in range(4):
                    a_ = ((t - W_WISH3) * 0.5 + m * 0.25) % 1.0
                    add_light(F, hx_ + (-1 if j % 2 else 1) * a_ * 0.02 * W / c[2], hy_ - a_ * 0.03 * H / c[2],
                              0.004 * W / c[2], C3(GRATITUDE), 0.5 * gk * math.sin(math.pi * a_))
        # the long lift: hands join along the shore and the light runs through them, a new current on every beat
        hk = window(t, LIFT3, LIFT3 + 2.0, W_PRACTICE + 1.0, W_PRACTICE + 4.0)
        if hk > 0.01 and phase == 0:
            x_a, x_b = 0.27, 0.68
            yh = SHORE - FIG_H * 0.42
            for i in range(60):
                u = i / 59
                sx, sy_ = to_screen(c, x_a + (x_b - x_a) * u, yh)
                add_light(F, sx, sy_, 0.0018 * W / c[2], C3(GOLD), 0.30 * hk)
            for (tb, _, kk) in [(b, 1.0, n) for n, b in enumerate(R.beats_from(LIFT3, 40)) if b <= t]:
                a_ = (t - tb) / 1.6
                if 0 <= a_ <= 1:
                    u = a_ if kk % 2 == 0 else 1 - a_
                    sx, sy_ = to_screen(c, x_a + (x_b - x_a) * u, yh)
                    add_light(F, sx, sy_, 0.004 * W / c[2], C3("#fff1cf"), 1.1 * hk)
                    add_light(F, sx, sy_, 0.02 * W / c[2], C3(GOLD), 0.35 * hk)
                    R._mark("beat", "the current through the joined hands")
        return boxes

    def props(self, F, t, c, hu, zpx):
        """The bench and the small lamp post by the water where the lonely one sits; the lamp lights at the greeting."""
        bx, by = BENCH
        x0, y0 = to_screen(c, bx - 0.035, by - 0.03)
        x1, y1 = to_screen(c, bx + 0.035, by + 0.004)
        w, h = int(x1 - x0) + 2, int(y1 - y0) + 2
        if w < 4 or h < 4 or x1 < 0 or x0 > W:
            return
        S_ = 3
        img = Image.new("L", (w * S_, h * S_), 0)
        d = ImageDraw.Draw(img)
        u = lambda x, y: ((x - (bx - 0.035)) / 0.07 * (w - 2) * S_, (y - (by - 0.03)) / 0.034 * (h - 2) * S_)  # noqa
        lw = max(1, int(0.0016 * zpx * S_))
        seat = by - FIG_H * 0.30
        d.line([u(bx - 0.016, seat), u(bx + 0.020, seat)], fill=255, width=lw * 2)
        d.line([u(bx - 0.016, seat - FIG_H * 0.22), u(bx + 0.020, seat - FIG_H * 0.22)], fill=255, width=lw)
        for xx in (bx - 0.013, bx + 0.017):
            d.line([u(xx, seat), u(xx, by)], fill=255, width=lw)
            d.line([u(xx, seat), u(xx - 0.002, seat - FIG_H * 0.22)], fill=255, width=lw)
        px = bx - 0.026
        d.line([u(px, by), u(px, by - 0.026)], fill=255, width=lw)
        d.line([u(px - 0.003, by - 0.026), u(px + 0.003, by - 0.026)], fill=255, width=lw)
        d.polygon([u(px - 0.0028, by - 0.0262), u(px + 0.0028, by - 0.0262), u(px + 0.002, by - 0.0298),
                   u(px - 0.002, by - 0.0298)], fill=255)
        m = np.asarray(img.resize((w, h), Image.LANCZOS), np.float32) / 255.0 * 0.9
        col = m[..., None] * C3("#141922")
        X0, Y0 = int(x0), int(y0)
        _blit_over(F, col, m, X0, Y0)
        sy = to_screen(c, 0, SHORE)[1]
        _blit_over(F, col[::-1] * 0.7 + 0.0, m[::-1] * 0.6, X0, int(2 * sy - Y0 - h))
        # the little lamp: dark until the greeting, then warm; it breathes with the beat
        k = strike(t, LIFT1) * (0.85 + 0.25 * R.beat(t, 0.3, what="bench lamp"))
        lx, ly = to_screen(c, px, by - 0.028)
        add_light(F, lx, ly, 0.0018 * zpx, C3("#fff1cf"), 0.15 + 1.4 * k)
        add_light(F, lx, ly, 0.02 * zpx, C3(ORANGE), 0.04 + 0.45 * k)
        add_light(F, lx, 2 * sy - ly, 0.012 * zpx, C3(ORANGE), 0.2 * k)

    def lost_pos(self, t, j):
        """Where lost one j is (x, y, figure share 0..1); None before they appear."""
        lo = self.S.lost[j]
        if t < W_LOST - 4.0 + 0.8 * j:
            return None
        if t < lo["t_found"]:
            ph = 1.3 * j
            x = lo["x"] + 0.03 * math.sin(t * 0.11 + ph) - 0.0015 * max(0, t - W_LOST) * (1 if j % 2 else -1) * \
                (1 - ease(t, W_RETURN1 + 0.4 * j, W_RETURN1 + 2.0))
            y = lo["y"] + 0.01 * math.sin(t * 0.17 + ph * 1.3)
            return x, y, 0.0
        u = ease(t, lo["t_found"] + 1.0, lo["t_found"] + 8.0)
        x0 = lo["x"] + 0.03 * math.sin(lo["t_found"] * 0.11 + 1.3 * j)
        y0 = lo["y"] + 0.01 * math.sin(lo["t_found"] * 0.17 + 1.3 * j * 1.3)
        gx, gy = lo["home"]
        return x0 + (gx - x0) * u, y0 + (gy - y0) * u, 1.0

    def water(self, F, t, c, sy, zpx):
        y0 = int(math.ceil(sy))
        if y0 >= H:
            return
        n = H - y0
        d = np.arange(n, dtype=np.float32)
        src = np.clip(y0 - 1 - d, 0, H - 1).astype(np.int32)
        rp = float(key(t, RIPPLE))
        bass = R.env_smooth("bass", t, 0.4, what="water swell")
        amp = (1.0 + 6.0 * (d / max(H * 0.4, 1)) ** 1.4) * (0.6 + 0.9 * bass) * rp * (H / 1080.0)
        # behind each peace ring the water turns to glass
        calm = np.zeros(n, np.float32)
        ring_list = []
        for (tr, xr, sr) in self.S.rings:
            a = t - tr
            if a > 0:
                rad = (0.02 + 0.10 * a) * W
                ring_list.append((a, xr, sr, rad))
                if a < 12:
                    ry = rad * 0.22
                    calm = np.maximum(calm, np.clip(1.0 - (d / max(ry, 1.0)), 0, 1) * sr * (1 - smooth((a - 6) / 6)))
        amp = amp * (1.0 - 0.85 * np.clip(calm, 0, 1))
        ph = np.sin(d * 0.21 / (H / 1080.0) - t * 1.3) * 0.6 + np.sin(d * 0.057 / (H / 1080.0) + t * 0.7) * 0.4
        sh = (amp * ph).astype(np.float32)
        xi = np.clip(np.arange(W, dtype=np.float32)[None, :] + sh[:, None], 0, W - 1).astype(np.int32)
        refl = F[src[:, None], xi]
        bright = np.clip(refl - 0.40, 0, None)
        bright = ndimage.uniform_filter1d(bright, max(3, int(21 * H / 1080)), axis=0)
        base_col = (C3("#2b3442") * (1 - d / n)[:, None] + C3("#151b25") * (d / n)[:, None])[:, None, :]
        kref = (0.6 * np.exp(-d / (H * 0.9)))[:, None, None]
        Wt = base_col * (1 - kref) + refl * kref + bright * 0.85
        F[y0:] = Wt
        F[max(y0 - 1, 0):y0 + 1] = F[max(y0 - 1, 0):y0 + 1] * 0.85 + C3("#c8ccd2") * 0.15
        cx, cy, z = c
        # peace rings
        for (a, xr, sr, rad) in ring_list:
            if a < 7.0:
                x = (xr - (cx - z / 2)) / z * W
                k = sr * 0.45 * (1 - smooth((a - 2.0) / 5.0)) * smooth(a / 0.3)
                ring(F, x, sy + 0.012 * H / z, rad / z * z, 0.22, 2.5 * H / 1080, C3(GOLD), k, y_min=y0)
        # drops: every bass and piano note sends a small ring across the water
        for name, ms, colr in (("piano", 0.2, "#e9e2cf"), ("bass", 0.35, "#c7cfdb")):
            for (th, sv, k) in R.hits_between(name, t - 1.6, t, ms, what="rings on the water"):
                a = t - th
                x = (0.28 + 0.70 * hsh(k, 11, len(name))) * W
                yy_ = sy + (0.03 + 0.25 * hsh(k, 12, len(name))) * (H - sy)
                rad = (4 + 60 * a) * H / 1080 * (0.5 + (yy_ - sy) / max(H - sy, 1))
                ring(F, x, yy_, rad, 0.25, 1.4 * H / 1080, C3(colr), 0.45 * sv * (1 - a / 1.6) ** 2, y_min=y0)
                add_light(F, x, yy_, 2.2 * H / 1080, C3("#fff4dc"), 1.3 * sv * math.exp(-a / 0.10))
        # the low percussion: a wide ring from the shore
        for (th, sv, k) in R.hits_between("perc_low", t - 3.0, t, 0.45, what="shore shock ring"):
            a = t - th
            ring(F, W * 0.5, sy + 4, (0.03 + 0.25 * a) * W, 0.18, 3.0 * H / 1080, C3("#f4e3bd"),
                 0.35 * sv * (1 - a / 3.0) ** 2, y_min=y0)
        # high percussion and cymbals: glints on the water
        for (th, sv, k) in R.hits_between("perc_high", t - 0.5, t, 0.2, what="glints on the water"):
            a = t - th
            for m in range(6):
                x = (0.28 + 0.70 * hsh(k, m, 21)) * W
                yy_ = sy + (0.02 + 0.5 * hsh(k, m, 22) ** 1.5) * (H - sy)
                add_light(F, x, yy_, 1.2 * H / 1080, C3("#fff8e8"), 1.2 * sv * math.exp(-a / 0.12))

    def on_water(self, F, t, c, sy, hu, zpx, boxes):
        S = self.S
        # lost lights: faint and cool, drifting; Mother's call turns them (they stop drifting away)
        for j, lo in enumerate(S.lost):
            p = self.lost_pos(t, j)
            if p is None or p[2] >= 0.5:
                continue
            x, y, _ = p
            k = ease(t, W_LOST - 4.0 + 0.8 * j, W_LOST + 0.8 * j) * (0.75 + 0.25 * math.sin(t * 2.3 + j))
            k *= 1.0 + 0.6 * R.hit("strings_high", t, 0.6, 0.2, what="lost lights flicker")
            call = R.hit("vocals", t, 0.8, 0.5) * window(t, W_RETURN1 - 0.2, W_RETURN1, W_WISH2 + 6, W_WISH2 + 8)
            sx, sy_ = to_screen(c, x, y)
            add_light(F, sx, sy_, 0.0025 * zpx, C3("#e3e8ff"), 1.0 * k)
            add_light(F, sx, sy_, 0.012 * zpx, C3("#aeb9e8"), 0.35 * k * (1 + call))
            add_light(F, sx, sy_ + 0.006 * hu, 0.006 * zpx, C3("#aeb9e8"), 0.12 * k)

    def bridge(self, F, t, c, zpx, hu, sy):
        S = self.S
        if not (W_GOBACK - 0.5 < t):
            return
        grow = ease(t, W_GOBACK, W_GOBACK + 4.0)
        fade = 1.0 - ease(t, W_TITLE + 6.0, MUSIC_END)
        if grow * fade < 0.01:
            return
        n = 140
        pulse = R.beat(t, 0.3, what="bridge pulses")
        for i in range(n):
            u = i / (n - 1)
            if u > grow:
                break
            x, y = S.bridge_pt(u)
            sx, sy_ = to_screen(c, x, y)
            k = fade * (0.35 + 0.25 * pulse + 0.4 * math.exp(-((u - (t * 0.25) % 1.0) / 0.05) ** 2))
            add_light(F, sx, sy_, 0.004 * zpx, C3("#ffe4a8"), 0.45 * k)
        # the procession: small lights climbing, one step a beat
        bi = R.beat_index(t)
        b0 = R.beat_index(W_GOBACK + 2.0)
        for j in range(44):
            u = (bi - b0) * 0.034 - j * 0.024
            if u <= 0 or u > grow:
                continue
            k = fade * (1.0 - ease(u, 0.92, 1.0))
            if u >= 1.0:
                continue
            x, y = S.bridge_pt(min(u, 1.0))
            sx, sy_ = to_screen(c, x, y)
            hp = FIG_H * hu * (1.0 - 0.75 * u)
            col = C3(NINE_GLOW[j % 9]) * 0.35 + C3(GOLD) * 0.65
            draw_figure(F, sx, sy_, hp, Pose(color=col, bright=0.9 * k, walk=(bi + j * 0.37) % 1.0, facing=-1))
        # the gate opens at the peak: gold floods out
        gx, gy = to_screen(c, *self.L.gate)
        g = window(t, PEAK - 1.0, PEAK, W_TITLE + 2, MUSIC_END) * (1 + 0.6 * R.hit("impact", t, 0.5, 0.4))
        add_light(F, gx, gy + 0.03 * hu, 0.03 * zpx, C3("#fff1cf"), 1.2 * g)
        add_light(F, gx, gy + 0.03 * hu, 0.15 * zpx, C3(GOLD), 0.45 * g)

    def arch(self, F, t, c, zpx):
        S = self.S
        for k in range(9):
            a = t - S.nine_t[k]
            if a < 0:
                continue
            u = float(smooth(a / 2.0))
            x0, y0 = 0.30 + 0.05 * k, SHORE - 0.04
            x1, y1 = S.nine_to[k]
            x = x0 + (x1 - x0) * u
            y = y0 + (y1 - y0) * u - 0.05 * math.sin(math.pi * u)
            kk = float(smooth(a / 0.3)) * (0.88 + 0.12 * R.beat(t, 0.4, what="arch lights pulse"))
            if t > MUSIC_END:
                kk *= 0.85
            sx, sy_ = to_screen(c, x, y)
            add_light(F, sx, sy_, 0.003 * zpx, C3("#fff3dc"), 1.4 * kk)
            add_light(F, sx, sy_, 0.012 * zpx, C3(NINE_GLOW[k]), 0.85 * kk)
            add_light(F, sx, sy_, 0.03 * zpx, C3(NINE_GLOW[k]), 0.25 * kk)
            if a < 2.0:   # its trail
                for m in range(1, 8):
                    uu = float(smooth(max(a - m * 0.06, 0) / 2.0))
                    xx = x0 + (x1 - x0) * uu
                    yv = y0 + (y1 - y0) * uu - 0.05 * math.sin(math.pi * uu)
                    tx, ty = to_screen(c, xx, yv)
                    add_light(F, tx, ty, 0.004 * zpx, C3(NINE_GLOW[k]), 0.35 * kk * (1 - m / 8))

    def blossoms(self, F, t, cn, sway):
        L = self.L
        cx, cy, z = cn
        # blossoms glow softly on the branch, and brighten with the high strings
        hs_ = R.env("strings_high", t, what="blossoms glow")
        for j, (x, y) in enumerate(L.blossoms):
            sx = (x + sway - (cx - z / 2)) / z * W
            sy_ = (y - (cy - z / 2)) / z * H
            add_light(F, sx, sy_, 2.2 * H / 1080, C3("#ffe9ef"), 0.55 + 0.4 * hs_)
            add_light(F, sx, sy_, 9.0 * H / 1080, C3("#f2b9c6"), 0.12 + 0.12 * hs_)
        # petals let go on high-strings hits and drift down and left across the picture
        for (th, sv, k) in R.hits_between("strings_high", t - 7.0, t, 0.25, what="petals fall"):
            a = t - th
            bx, by = L.blossoms[k % len(L.blossoms)]
            x = bx - 0.035 * a - 0.01 * math.sin(a * 1.3 + k)
            y = by + 0.045 * a + 0.006 * math.sin(a * 2.1 + k)
            sx = (x + sway - (cx - z / 2)) / z * W
            sy_ = (y - (cy - z / 2)) / z * H
            spr = self.petal_sprites[int(a * 4 + k) % 6]
            kk = sv * smooth(a / 0.3) * (1 - smooth((a - 5.5) / 1.5)) * 0.9
            s = spr.shape[0]
            col = spr[..., None] * C3("#f6dbe2") * kk
            _blit_over(F, col, spr * kk, int(sx - s / 2), int(sy_ - s / 2))

    def texts(self, F, t, c):
        S = self.S
        big = window(t, 0.8, 2.6, 8.8, 10.4) + window(t, W_TITLE, W_TITLE + 2.0, 235.5, 238.0)
        if big > 0.001:
            rv = float(smooth((t - 0.8) / 2.2)) if t < 50 else float(smooth((t - W_TITLE) / 2.4))
            self._box(put_text(F, self.title_big, 0.36, 0.20, big, reveal=rv, seed=3))
            self._box(put_text(F, self.tag_big, 0.36, 0.275, big * 0.95, reveal=rv, seed=4))
        corner = ease(t, 10.5, 12.5) * (1 - ease(t, W_REFRAIN, W_REFRAIN + 2.0))
        corner *= 0.8
        if corner > 0.001:
            self._box(put_text(F, self.title, 0.03 + self.title["w"] / (2 * W), 0.07, corner))
            self._box(put_text(F, self.tag, 0.035 + self.tag["w"] / (2 * W), 0.115, corner * 0.9))
        for j, (blk, x, y, a0, r0, r1, a1, colr) in enumerate(self.words):
            amt, rv = base.phrase_alpha(t, a0, r0, r1, a1)
            if amt > 0:
                # the words breathe with the voice that sings them
                gb = 1.0 + 0.5 * R.env("vocals", t, what="the expression words breathe with the voice") + \
                    1.5 * math.exp(-max(t - a0, 0.0) / 0.3)
                self._box(put_text(F, blk, x, y, amt, reveal=rv, seed=j + 1, glow_boost=gb, shade=0.25))
        # the nine names: one appears with each light (one a beat), and they all stay to be read together
        nt = S.nine_t
        for k in range(9):
            amt = ease(t, nt[k] + 0.15, nt[k] + 0.5) * (1.0 - ease(t, 203.0, 204.0))
            if amt > 0.001:
                col_k, row = k % 3, k // 3
                x = 0.12 + col_k * 0.16
                y = 0.37 + row * 0.065
                self._box(put_text(F, self.nine_labels[k], x, y, amt, shade=0.45, glow_boost=1.6))
        wl = window(t, nt[8] + 2.2, nt[8] + 3.4, 207.0, 208.6)
        if wl > 0.001:
            self._box(put_text(F, self.wml, 0.28, 0.53, wl, shade=0.3, reveal=float(smooth((t - (nt[8] + 2.2)) / 1.6)), seed=9))

    def _box(self, b):
        if b:
            self.text_boxes.append(b)


# -------------------------------------------------------------------------------------------------- cues
CUE_LIST = [
    ("Intro: the lonely one by the water", 0.0), ("The music fills: fireflies", FILL), ("Verse 1", V1),
    ("Footprints of light", W_PATH), ("Someone notices", W_EARNEST1), ("Lift 1: Greeting", LIFT1),
    ("Consideration", W_CARE), ("The village joins", W_UNITE), ("Verse 2: the lost on the water", V2),
    ("Mother's call", W_RETURN1), ("Lift 2: the lanterns go out", LIFT2), ("Inclusiveness: home", W_JOY),
    ("The hush", HUSH), ("Verse 3: dawn", V3), ("Gratitude and the city of light", W_WISH3), ("Long lift", LIFT3),
    ("The nine lights", W_PRACTICE), ("The bridge home", W_GOBACK), ("Peak: the gate opens", PEAK),
    ("The title returns", W_TITLE), ("Music ends: the hold", MUSIC_END), ("End of hold", TOTAL),
]


def write_cues(outdir):
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "cues.csv"), "w") as f:
        f.write("name,start_seconds,start_timecode_60fps\n")
        for name, t in CUE_LIST:
            fr = int(round(t * 60))
            f.write(f"{name},{t:.4f},{fr // 216000:02d}:{fr // 3600 % 60:02d}:{fr // 60 % 60:02d}:{fr % 60:02d}\n")
    with open(os.path.join(outdir, "cues.py"), "w") as f:
        f.write('"""Song 7 rich film (Windows of welcome): cue markers, recording seconds (unverified by ear)."""\n')
        f.write(f"TOTAL = {TOTAL}\nCUES = [\n")
        for name, t in CUE_LIST:
            f.write(f"    ({name!r}, {t}, None),\n")
        f.write("]\n")


def main():
    global R
    ap = argparse.ArgumentParser()
    ap.add_argument("--cues", default="")
    ap.add_argument("--res", type=int, default=1080)
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--out", default="out/part.mp4")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--crf", type=int, default=16)
    a = ap.parse_args()
    if a.cues:
        write_cues(a.cues)
        return
    R = React()
    configure(a.res)
    film = Film()
    if a.stills:
        os.makedirs(a.outdir, exist_ok=True)
        for s in a.stills.split(","):
            t = float(s)
            Image.fromarray(film.frame(t)).save(os.path.join(a.outdir, f"s07rich_{a.res}p_t{t:06.2f}.png"))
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
