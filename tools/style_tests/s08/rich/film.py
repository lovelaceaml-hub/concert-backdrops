"""Song 08, Out of Heaven, Favor From God: the rich full film in the approved "Mother's Embroidery" look.

Anthony (2026-12-02): "They need to really reflect the words of mother's love, and they need to really match the
song beats and sound with their movements and effects." Keep this song's look, far richer.

A living tapestry on plum damask silk, sewn by needles of light while the orchestra plays. Four depth layers move
at their own speed (the silk, the far embroidery of sky and mountains, the near embroidery of the lake and the
people, loose gold threads and sequins floating in front), and every part of the picture answers its own part of
the music (tools/style_tests/s08/rich/react.json, read by music_react_s08.py):

  every beat         the needles punch through the cloth and the arch of nine symbols twinkles
  every downbeat     a ring of light spreads on the embroidered lake; the gold edging brightens
  percussion hits    bursts of gold sequins
  timpani and basses the lake's couched threads swell; a warm glow rises from below
  strings (mid)      flowing ribbons of thread cross the sky, brighter and wider as the strings swell
  violins and brass  rays of gold thread from the star lengthen and flare
  cymbals and bells  the floating sequins and dust in front sparkle
  melody stem        the warm star on the horizon breathes with the melody
  loudness and build exposure, the number of sequins, the sky's richness and the camera's pull back
  sections           the sky is re-embroidered in a new colour; the story moves to its next scene

The story follows the song's sixteen lines (their times on this recording come from aligning the older sung
guide to it, react.json "lines"; no lyric text is used): favor falls as gold; blessings overflow; the wind
spreads Mother's love and lights bloom on the mountains; a brother lights lamps for others and an olive tree
grows; a sister lifts a fallen light; he notices her work and honours her (COMPLIMENT); the bridegroom and the
bride meet; the people give thanks and release their lights (GRATITUDE), and Mother's love flows back down over
them and the last star of the arch is lit; a lost soul walks home into the light of open arms; the lampstand is
lit; fine linen unfurls; good deeds rise as gold; threads of blue, red and gold embroider the curtain; on the
climax the curtain opens on the radiance of the heavenly home, the emblem and the concert title.

    python tools/style_tests/s08/rich/film.py --stills 20,72,105,195 --outdir out/stills
    python tools/style_tests/s08/rich/film.py --range 0 450 --out part00.mp4
    python tools/style_tests/s08/rich/film.py --cues out
"""
import argparse
import csv
import math
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, "engine"))
sys.path.insert(0, HERE)
from p3d import brand as B  # noqa: E402
from p3d import brand_symbols as BS  # noqa: E402
from p3d import words as PW  # noqa: E402
from music_react_s08 import MusicReact  # noqa: E402
import cards_s08  # noqa: E402

FPS = 60
MUSIC = 209.084
TOTAL = 225.0
NFRAMES = int(round(TOTAL * FPS))
W, H = 1920, 1080
HZ = 700.0                      # the horizon (screen y at rest)
CX = 960.0
FONTS = os.path.join(ROOT, "fonts")
F_SERIF_I = os.path.join(FONTS, "cormorant-garamond-latin-700-italic.ttf")
F_SIGN = os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf")
F_LABEL = os.path.join(FONTS, "jost-latin-500-normal.ttf")
SONG = "Out of Heaven, Favor From God"
TITLE_LINES = ["The Words of Mother’s Love", "That Bring Peace"]
FABRIC = "#3e0f2c"
GOLD, GOLD_DEEP, IVORY, PEARL = "#F1C665", "#A8741F", "#FFF4DC", "#F4EEF6"

M = MusicReact(os.path.join(HERE, "react.json"))


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def rgb8(h, a=255):
    c = hexrgb(h) if isinstance(h, str) else np.asarray(h, np.float32)
    return tuple(int(round(255 * float(np.clip(v, 0, 1)))) for v in c) + (int(min(max(float(np.real(a)), 0.0), 255.0)),)


def mixc(a, b, u):
    a = hexrgb(a) if isinstance(a, str) else np.asarray(a, np.float32)
    b = hexrgb(b) if isinstance(b, str) else np.asarray(b, np.float32)
    return a * (1 - u) + b * u


def ss(a, b, x):
    u = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def win(t, a, b, fi=0.8, fo=0.8):
    """1 inside [a, b], easing in and out."""
    return ss(a - fi, a, t) * (1.0 - ss(b, b + fo, t))


def hsh(*v):
    x = math.sin(sum((i + 1) * 12.9898 * float(a) for i, a in enumerate(v)) + 78.233) * 43758.5453
    return x - math.floor(x)


def c01(x, lo=0.35, hi=1.0):
    """Stretch an envelope (whose quiet passages sit near 0.4) to 0..1."""
    return min(max((x - lo) / (hi - lo), 0.0), 1.0)


# ------------------------------------------------------------------------------------------ the song's times
DB = M.downbeats


def snap(t, within=0.8):
    return M.nearest(t, "downbeat", within)


LN = [snap(x) for x in M.lines]        # 16 line starts and the end of the music (the guide aligned to this recording)
T = dict(
    title=(0.6, snap(6.4)),
    favor=LN[0], blessings=LN[1], wind=LN[2], spread=LN[3], brother=LN[4], olive=LN[5], sister=LN[6],
    compliment=LN[7], bride=LN[8], gratitude=LN[9], soul=LN[10], lamp=LN[11], linen=LN[12], deeds=LN[13],
    yarns=LN[14], glory=LN[15], end=LN[16],
)
PEAK = sorted(p[0] for p in M.peaks)
CLIMAX = max(M.peaks, key=lambda p: p[1])[0]             # 194.7: the loudest moment
T["meet"] = min(PEAK, key=lambda p: abs(p - 86.9))       # bridegroom and bride meet on the loud entry of section 4
T["answer"] = min(PEAK, key=lambda p: abs(p - 111.0))    # Mother's answer to the thanks
T["home"] = min(PEAK, key=lambda p: abs(p - 132.4))      # the soul reaches home
T["open"] = CLIMAX
# the two expressions: label and words sewn, held still (camera at rest), then folded into their star
CMP = dict(start=snap(T["compliment"] + 0.6), hold_end=snap(76.9, 0.6))
CMP["fold"] = CMP["hold_end"] + 1.3
GRA = dict(start=snap(T["gratitude"] + 1.4), hold_end=snap(T["answer"] - 0.6, 0.7))
GRA["fold"] = GRA["hold_end"] + 1.5
STAR9_FLARE = CMP["fold"]
STAR2_LIT = GRA["fold"]

# section colour of the sky (laid gold work re-embroidered at each scene change)
SKY = [(0.0, "#1c2458"), (T["favor"], "#8a5a1e"), (T["blessings"], "#b88a2a"), (T["wind"], "#a24a6e"),
       (T["brother"], "#4f6a34"), (T["sister"], "#6b5a8e"), (T["bride"], "#cfc6d6"), (T["gratitude"], "#c08a2e"),
       (T["soul"], "#3a2466"), (T["lamp"], "#a8662a"), (T["linen"], "#d9d2dc"), (T["deeds"], "#8a6a2a"),
       (T["yarns"], "#2b3f8f"), (T["glory"], "#b02a3a"), (T["open"], "#3a2a6a")]
WATER = [(0.0, "#161c44"), (T["favor"], "#2a1640"), (T["brother"], "#22304a"), (T["bride"], "#4a4060"), (T["soul"], "#1e1438"),
         (T["lamp"], "#3a2430"), (T["yarns"], "#1a2450"), (T["open"], "#1c1c48")]


def palette(table, t, x=None, sweep=3.0):
    """The colour of a sky/water thread at screen x: each new colour is sewn in from left to right over `sweep`
    seconds after its start."""
    c = hexrgb(table[0][1])
    for t0, col in table[1:]:
        if t < t0:
            break
        f = (t - t0) / sweep * 1.3 - (0.0 if x is None else x / W * 0.3)
        c = c * (1 - ss(0.0, 1.0, f)) + hexrgb(col) * ss(0.0, 1.0, f)
    return c


# ------------------------------------------------------------------------------------------------- camera
# Anthony (2026-12-02): "the camera shouldn't be stationary. But it should also move." The view never sits
# still: a framing for every scene, each move starting on its line's downbeat and landing on a later downbeat
# with eased starts and stops; a slow push or drift inside every scene; a gentle breath on each downbeat; pulled
# back by the build and pushed in on the climaxes. The words and the corner logo are drawn in screen space, so
# they stay steady while the scene moves behind them.
CAM_KEYS = [  # (time, x, y, zoom): framing reached after the move that starts at `time`
    (0.0, 0.0, 22.0, 1.20), (T["favor"], -20.0, -6.0, 1.10), (T["blessings"], 45.0, -22.0, 1.03),
    (T["wind"], -70.0, 4.0, 1.07), (T["spread"], 60.0, -12.0, 1.03), (T["brother"], -115.0, 16.0, 1.13),
    (T["olive"], 55.0, 8.0, 1.10), (T["sister"], 110.0, 12.0, 1.13), (T["compliment"], 10.0, 4.0, 1.07),
    (T["bride"], -30.0, 0.0, 1.07), (T["meet"], 0.0, -14.0, 1.02), (T["gratitude"], 20.0, 16.0, 1.06),
    (T["answer"], 0.0, -16.0, 1.00), (T["soul"], -85.0, 22.0, 1.11), (T["home"], 25.0, -22.0, 1.15),
    (T["lamp"], 0.0, 4.0, 1.06), (T["linen"], -30.0, -26.0, 1.03), (T["deeds"], 45.0, 0.0, 1.00),
    (T["yarns"], -40.0, 10.0, 1.05), (T["glory"], 0.0, 0.0, 1.00), (T["open"], 0.0, -12.0, 1.07),
    (T["open"] + 6.0, 0.0, 6.0, 1.02), (MUSIC, 0.0, 12.0, 1.035)]


def _land(t0):
    """How long the move starting at t0 lasts: to the downbeat about 3 s later (2 to 4.5 s)."""
    d = [b for b in DB if t0 + 2.0 <= b <= t0 + 4.5]
    return (min(d, key=lambda b: abs(b - t0 - 3.0)) - t0) if d else 3.0


CAM_DUR = [_land(k[0]) for k in CAM_KEYS]


def _ease_io(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (6 * u - 15) + 10)          # smoother step: eased starts and stops


def camera(t):
    """(x, y, zoom) of the view at time t."""
    x, y, z = CAM_KEYS[0][1:]
    for (t0, kx, ky, kz), dur in zip(CAM_KEYS[1:], CAM_DUR[1:]):
        if t < t0:
            break
        u = _ease_io((t - t0) / dur)
        x, y, z = x + (kx - x) * u, y + (ky - y) * u, z + (kz - z) * u
    # always moving: a slow drift and a slow push inside every scene
    x += 22.0 * math.sin(t * 0.071 + 0.4) + 12.0 * math.sin(t * 0.031)
    y += 9.0 * math.sin(t * 0.053 + 1.1)
    z += 0.012 * math.sin(t * 0.09 + 0.7)
    j = max([i for i, k in enumerate(CAM_KEYS) if k[0] <= t] or [0])
    t0 = CAM_KEYS[j][0]
    t1 = CAM_KEYS[j + 1][0] if j + 1 < len(CAM_KEYS) else TOTAL
    z += 0.025 * (t - t0) / max(t1 - t0, 1e-3)
    # a gentle breath on each downbeat (starts on the downbeat, peaks 0.18 s later), stronger when loud
    tm = min(t, MUSIC)
    if t < MUSIC:
        i = int(np.searchsorted(DB, t, side="right"))
        br = 0.0
        for b in DB[max(i - 3, 0):i]:
            q = (t - b) / 0.18
            br += q * math.exp(1.0 - q) * (0.3 + 0.7 * M.loud(b))
        y += 2.2 * br
        z += 0.0035 * br
    # pulled back by the build, pushed in on the climaxes
    z -= 0.03 * c01(M.build(tm), 0.6, 1.0) * (1.0 - ss(MUSIC - 3, MUSIC, t))
    for p, h in M.peaks:
        if h > 0.85:
            z += 0.03 * math.exp(-((t - p - 1.0) / 1.6) ** 2)
    return x, y, z


def P(x, y, depth, cam):
    """World (design px at rest) to screen, for a layer at `depth` (0 = silk far behind, 1 = the lake plane)."""
    cx, cy, z = cam
    zz = 1.0 + (z - 1.0) * (0.35 + 0.65 * depth)
    return (x - CX) * zz + CX - cx * (0.3 + 0.9 * depth), (y - 540.0) * zz + 540.0 - cy * (0.3 + 0.9 * depth)


def PP(pts, depth, cam):
    return [P(x, y, depth, cam) for x, y in pts]


# --------------------------------------------------------------------------------------------- the layers
class Layer:
    """An embroidered layer drawn per frame with PIL, then finished as thread (stitch texture, relief, shadow)."""

    def __init__(self):
        self.im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)


def stitch_texture():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = 0.5 + 0.5 * np.sin((xx * 0.8 + yy * 0.6) * (2 * np.pi / 5.2))
    b = 0.5 + 0.5 * np.sin((xx * 0.55 - yy * 0.83) * (2 * np.pi / 7.1))
    rng = np.random.default_rng(5)
    n = ndimage.gaussian_filter(rng.standard_normal((H, W)).astype(np.float32), 0.9)
    n /= n.std()
    return np.clip(0.62 * a + 0.38 * b + 0.10 * n, 0, 1).astype(np.float32)


def fabric():
    """The plum damask silk, 10 % larger than the frame for parallax."""
    w, h = int(W * 1.12), int(H * 1.12)
    rng = np.random.default_rng(8)
    xs = np.arange(w, dtype=np.float32)[None, :]
    ys = np.arange(h, dtype=np.float32)[:, None]
    twill = 0.5 + 0.5 * np.sin((xs + ys) * (2 * np.pi / 3.1))
    drape = ndimage.gaussian_filter(rng.standard_normal((h // 12, w // 12)).astype(np.float32), 6.0)
    drape = np.asarray(Image.fromarray(drape / (np.abs(drape).max() + 1e-6)).resize((w, h), Image.BICUBIC))
    dam = Image.new("L", (w, h), 0)
    dd = ImageDraw.Draw(dam)
    hs = B.heart_shape(48)
    step, size = 72.0, 20.0
    for r in range(int(h / step * 2) + 3):
        for c in range(int(w / step) + 2):
            cx, cy = (c + 0.5 * (r % 2)) * step, r * step * 0.5
            dd.polygon([(cx + size * p[0], cy - size * p[1]) for p in hs], fill=255)
    damask = np.asarray(dam.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
    tone = 1.0 + 0.05 * (twill - 0.5) + 0.12 * drape
    rgb = hexrgb(FABRIC)[None, None, :] * tone[..., None]
    sheen = np.clip(0.35 + 0.35 * twill * (1 - 0.6 * damask) + 0.6 * damask + 0.25 * drape, 0, 1.6)
    return rgb.astype(np.float32), sheen.astype(np.float32)


# ------------------------------------------------------------------------------------------ drawing helpers
def arclen(p):
    p = np.asarray(p, np.float64)
    return np.r_[0.0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]


def prefix(pts, u):
    """The first fraction u of a polyline (by length), and its end point."""
    p = np.asarray(pts, np.float64)
    if u <= 0 or len(p) < 2:
        return None, None
    a = arclen(p)
    s = min(u, 1.0) * a[-1]
    k = int(np.searchsorted(a, s))
    if k >= len(p):
        return p, p[-1]
    q = p[k - 1] + (p[k] - p[k - 1]) * ((s - a[k - 1]) / max(a[k] - a[k - 1], 1e-9))
    return np.vstack([p[:k], q]), q


def line(d, pts, col, w):
    if pts is None or len(pts) < 2:
        return
    pts = [tuple(map(float, q)) for q in pts]
    d.line(pts, fill=col, width=max(int(round(w)), 1), joint="curve")


def disc(d, x, y, r, col):
    d.ellipse((x - r, y - r, x + r, y + r), fill=col)


def heart_pts(cx, cy, h, n=60):
    hs = B.heart_shape(n)
    return [(cx + h * p[0], cy - h * p[1]) for p in hs]


def figure(L, G, x, y, h, col, pose, cam, depth=1.0, glow=0.5, a=255):
    """A faceless figure of light in a long modest robe (embroidered: satin fill, gold cord outline).
    (x, y) = feet in world units; h = height. pose: face (+1 right / -1 left), bow (rad), kneel (0..1),
    r and l arms as (shoulder, elbow) angles in degrees from hanging down, forward positive."""
    f = pose.get("face", 1)
    bow = pose.get("bow", 0.0)
    kn = pose.get("kneel", 0.0)
    hh = h * (1.0 - 0.28 * kn)
    hip = (0.0, -0.46 * hh)

    def rot(px, py):           # bow: rotate the upper body round the hip
        if py > hip[1]:
            return px, py
        dx, dy = px - hip[0], py - hip[1]
        c, s = math.cos(bow * f), math.sin(bow * f)
        return hip[0] + dx * c - dy * s, hip[1] + dx * s + dy * c

    def wpt(px, py):
        rx, ry = rot(px, py)
        return P(x + rx, y + ry, depth, cam)

    sh_y = -0.79 * hh
    robe = [(-0.085 * hh, sh_y + 0.01 * hh), (-0.06 * hh, sh_y - 0.012 * hh), (0.06 * hh, sh_y - 0.012 * hh),
            (0.085 * hh, sh_y + 0.01 * hh), (0.11 * hh, -0.45 * hh), (0.165 * hh + 0.04 * kn * hh, -0.02 * hh),
            (0.15 * hh, 0.0), (-0.15 * hh, 0.0), (-0.165 * hh - 0.04 * kn * hh, -0.02 * hh), (-0.11 * hh, -0.45 * hh)]
    poly = [wpt(*q) for q in robe]
    hx, hy = wpt(0.012 * hh * f, -0.885 * hh)
    hr = 0.062 * hh * (P(1, 0, depth, cam)[0] - P(0, 0, depth, cam)[0])
    c = col if isinstance(col, tuple) else rgb8(col, a)
    a = min(a, c[3])                     # outlines, sash and hands follow the scene's fade
    gold = rgb8(GOLD, a)
    # glow behind (emission)
    if glow > 0:
        gc = tuple(int(v * glow) for v in c[:3])
        G.d.polygon(poly, fill=gc + (255,))
        disc(G.d, hx, hy, hr * 1.6, gc + (255,))
    L.d.polygon(poly, fill=c)
    line(L.d, poly + [poly[0]], gold, max(1.5, h * 0.012))
    # a sash/fold line down the robe
    line(L.d, [wpt(0.0, sh_y + 0.03 * hh), wpt(0.02 * hh * f, -0.45 * hh), wpt(0.05 * hh * f, -0.02 * hh)],
         rgb8(GOLD_DEEP, a), max(1.0, h * 0.008))
    disc(L.d, hx, hy, hr, c)
    L.d.ellipse((hx - hr, hy - hr, hx + hr, hy + hr), outline=gold, width=max(1, int(h * 0.01)))
    hands = []
    for side, sgn in (("r", 1), ("l", -1)):
        sa, ea = pose.get(side, (8.0, 10.0))
        sx, sy = 0.07 * hh * sgn * f, sh_y + 0.02 * hh
        a1 = math.radians(sa) * f
        ex, ey = sx + 0.26 * hh * math.sin(a1), sy + 0.26 * hh * math.cos(a1)
        a2 = math.radians(sa + ea) * f
        wx, wy = ex + 0.24 * hh * math.sin(a2), ey + 0.24 * hh * math.cos(a2)
        pts = [wpt(sx, sy), wpt(ex, ey), wpt(wx, wy)]
        line(L.d, pts, c, h * 0.055)
        line(L.d, pts[:2], rgb8(GOLD_DEEP, a), max(1.0, h * 0.006))
        disc(L.d, pts[2][0], pts[2][1], h * 0.022, rgb8(IVORY, a))
        hands.append(pts[2])
    return hands, (hx, hy)


# ------------------------------------------------------------------------------------------- the renderer
class Renderer:
    def __init__(self):
        self.fab, self.sheen = fabric()
        self.fab_im = [Image.fromarray(np.ascontiguousarray(self.fab[..., c])) for c in range(3)]
        self.sheen_im = Image.fromarray(self.sheen)
        self.tex = stitch_texture()
        self.yy, self.xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.vign = 1.0 - 0.32 * ((self.xx / W - 0.5) ** 2 * 1.5 + (self.yy / H - 0.5) ** 2 * 2.2)
        self.f_sign = ImageFont.truetype(F_SIGN, 30)
        self.text_cache = {}
        self.logo = B.logo_rgba(height=300, pad=0.06, ss=2)
        rng = np.random.default_rng(11)
        self.dust = rng.random((140, 6))
        self.sequins = rng.random((260, 6))
        self.threads = rng.random((7, 6))
        # mountain silhouette (world units)
        xs = np.linspace(-200, W + 200, 90)
        mh = (70 + 60 * np.sin(xs * 0.006 + 1.3) + 40 * np.sin(xs * 0.017 + 0.2) + 18 * np.sin(xs * 0.05)
              + 90 * np.exp(-((xs - 560) / 170) ** 2) + 120 * np.exp(-((xs - 1420) / 210) ** 2))
        self.mtn = np.stack([xs, HZ - mh], 1)
        self.mtn_lights = [(float(x), float(HZ - (np.interp(x, xs, mh)) * (0.25 + 0.7 * hsh(i, 2))), i)
                           for i, x in enumerate(np.linspace(80, W - 80, 54) + (rng.random(54) - 0.5) * 30)]
        # ring events on the lake: every downbeat and the strong timpani/bass hits
        ev = [(float(b), 0.55, hsh(b, 1)) for b in DB]
        ev += [(float(x), float(s), hsh(x, 3)) for x, s in M.hits.get("low", []) if s > 0.62]
        self.rings = sorted(ev)
        self.ring_t = np.array([e[0] for e in self.rings])
        # the olive tree (world): branches as polylines, leaves along them
        self.olive = self._olive(1500.0, HZ + 150.0)
        self.arch = [(BS.strokes(B.LABELS[i]), self._arch_pos(i)) for i in range(9)]
        self.cards = cards_s08.Cards(sys.modules[__name__], W, H,
                                     dict(serif=os.path.join(FONTS, "cormorant-garamond-latin-600-normal.ttf"),
                                          serif_i=os.path.join(FONTS, "cormorant-garamond-latin-500-italic.ttf"),
                                          label=F_LABEL))

    # ---- fixed geometry
    def _arch_pos(self, i):
        th = math.radians(162.0 - 144.0 * i / 8.0)
        return CX + 760.0 * math.cos(th), 300.0 - 200.0 * math.sin(th)

    def _olive(self, x0, y0):
        rng = np.random.default_rng(4)
        br = []

        def grow(x, y, ang, ln, depth, t0):
            pts = [(x, y)]
            for k in range(8):
                ang += (rng.random() - 0.5) * 0.25
                x += math.cos(ang) * ln / 8
                y -= math.sin(ang) * ln / 8
                pts.append((x, y))
            br.append((np.array(pts), depth, t0))
            if depth < 3:
                for s in (-1, 1):
                    if rng.random() < 0.9:
                        grow(x, y, ang + s * (0.35 + 0.35 * rng.random()), ln * 0.66, depth + 1, t0 + 0.9)
        grow(x0, y0, math.radians(92), 290, 0, 0.0)
        leaves = []
        for j, (p, dep, t0) in enumerate(br):
            if dep == 0:
                continue
            a = arclen(p)
            for s in np.linspace(0.2, 1.0, 5):
                i = min(int(np.searchsorted(a, s * a[-1])), len(p) - 1)
                leaves.append((p[i][0], p[i][1], rng.random() * 6.28, t0 + 0.9 * s, j))
        return br, leaves

    # ---- text
    def text_img(self, key, lines, px, color, glow, label=None, label_col=None):
        if key in self.text_cache:
            return self.text_cache[key]
        f = ImageFont.truetype(F_SERIF_I, px)
        lf = ImageFont.truetype(F_LABEL, 30)
        pad = 60
        probe = ImageDraw.Draw(Image.new("L", (4, 4)))
        ws = [probe.textlength(s, font=f) for s in lines]
        w = int(max(ws) + 2 * pad)
        lh = int(px * 1.18)
        top = 74 if label else 0
        h = int(top + lh * len(lines) + 2 * pad)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if label:
            text = label.upper()
            tw = sum(probe.textlength(ch, font=lf) for ch in text) + 6.6 * (len(text) - 1)
            bw, bh = tw + 64, 56
            x0, y0 = w / 2 - bw / 2, pad - 10
            d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=bh / 2, fill=rgb8(label_col),
                                outline=rgb8(GOLD), width=3)
            cc = hexrgb(label_col)
            ink = FABRIC if 0.2126 * cc[0] + 0.7152 * cc[1] + 0.0722 * cc[2] > 0.55 else IVORY
            x = w / 2 - tw / 2
            for ch in text:
                d.text((x, y0 + bh / 2 + 1), ch, font=lf, fill=rgb8(ink), anchor="lm")
                x += probe.textlength(ch, font=lf) + 6.6
        for j, s in enumerate(lines):
            d.text((w / 2, pad + top + lh * (j + 0.78)), s, font=f, fill=rgb8(color), anchor="ms",
                   stroke_width=2, stroke_fill=rgb8(GOLD))
        a = np.asarray(im.getchannel("A"), np.float32) / 255.0
        g = ndimage.gaussian_filter(a, 9) * 1.6 + ndimage.gaussian_filter(a, 22) * 1.2
        out = (im, np.clip(g, 0, 1), hexrgb(glow))
        self.text_cache[key] = out
        return out

    def put_text(self, img, glowbuf, key, lines, px, color, glow, cx, cy, reveal, alpha, label=None,
                 label_col=None, fold=0.0, fold_to=None):
        """Words sewn in from left to right (reveal 0..1), held, then folded into a point that flies to
        fold_to (screen) as fold goes 0..1."""
        im, g, gc = self.text_img(key, lines, px, color, glow, label, label_col)
        w, h = im.size
        if fold > 0:
            s = max(1.0 - fold, 0.02)
            im = im.resize((max(int(w * s), 2), max(int(h * s * (1 - 0.6 * fold)), 2)), Image.BILINEAR)
            g = np.asarray(Image.fromarray(g).resize(im.size, Image.BILINEAR))
            tx, ty = fold_to
            cx, cy = cx + (tx - cx) * fold ** 1.5, cy + (ty - cy) * fold ** 1.5
            w, h = im.size
        x0, y0 = int(cx - w / 2), int(cy - h / 2)
        arr = np.asarray(im, np.float32) / 255.0
        xs = np.arange(w)[None, :] / max(w, 1)
        m = np.clip((reveal * 1.08 - xs) / 0.04, 0, 1) * alpha
        a = arr[..., 3] * m
        gx = g * m * (1.0 + 2.0 * fold)
        ys0, ys1, xs0, xs1 = max(y0, 0), min(y0 + h, H), max(x0, 0), min(x0 + w, W)
        if ys1 <= ys0 or xs1 <= xs0:
            return None
        sub = (slice(ys0 - y0, ys1 - y0), slice(xs0 - x0, xs1 - x0))
        tgt = img[ys0:ys1, xs0:xs1]
        aa = a[sub][..., None]
        tgt *= (1.0 - 0.45 * np.clip(g[sub] * m[sub], 0, 1))[..., None]      # a soft shade behind the words
        glowbuf[ys0:ys1, xs0:xs1] += gc * (0.55 * gx[sub])[..., None]
        tgt[:] = tgt * (1 - aa) + arr[sub][..., :3] * aa
        # the needle's head while sewing
        if 0 < reveal < 1:
            return (x0 + reveal * w, y0 + h * 0.62)
        return None

    # ---- soft round light (gaussian), behind the near embroidery or over everything
    def soft(self, x, y, r, col, k=1.0, ry=None, behind=False):
        if k > 0.004 and r > 1:
            (self.soft_back if behind else self.soft_top).append((x, y, r, ry or r, hexrgb(col) * k if isinstance(col, str) else np.asarray(col) * k))

    def soft_img(self, lst):
        q = np.zeros((H // 4, W // 4, 3), np.float32)
        if not lst:
            return None
        ys, xs = self.yy[::4, ::4], self.xx[::4, ::4]
        for x, y, rx, ry, c in lst:
            x0, x1 = int(max((x - 3 * rx) / 4, 0)), int(min((x + 3 * rx) / 4 + 1, W // 4))
            y0, y1 = int(max((y - 3 * ry) / 4, 0)), int(min((y + 3 * ry) / 4 + 1, H // 4))
            if x1 <= x0 or y1 <= y0:
                continue
            g = np.exp(-(((xs[y0:y1, x0:x1] - x) / rx) ** 2 + ((ys[y0:y1, x0:x1] - y) / ry) ** 2))
            q[y0:y1, x0:x1] += g[..., None] * c
        return np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(q[..., c])).resize((W, H), Image.BILINEAR))
                         for c in range(3)], -1)

    # ---- frame
    def frame(self, t):
        self.soft_back, self.soft_top = [], []
        cam = camera(t)
        tm = min(t, MUSIC)
        L = M.loud(tm)
        bld = M.build(tm)
        beat = M.beat(t)
        dbeat = M.downbeat(t)
        hold = ss(MUSIC - 4.0, MUSIC + 2.0, t)          # the calm hold: reactions fade out
        react = 1.0 - hold
        back, near, front, glow = Layer(), Layer(), Layer(), Layer()
        heads = []          # needle heads (screen x, y, thread colour)
        self.draw_sky(back, glow, t, cam, react)
        night = 1.0 - ss(T["favor"], T["favor"] + 5.0, t) + 0.8 * ss(T["open"] + 1.0, T["open"] + 5.0, t)
        self.cards.starfield(back.d, t, night)
        self.cards.shooting(back.d, glow.d, t, M.beats)
        self.draw_arch(back, glow, t, cam, beat * react)
        self.draw_lake(near, glow, t, cam, react)
        self.draw_story(back, near, glow, t, cam, heads, react)
        self.draw_front(front, glow, t, cam, react)
        # ---- composite
        img = self.silk(t, cam, L)
        img = self.finish(img, back, 0.55, shadow=0.35)
        sb = self.soft_img(self.soft_back)
        if sb is not None:
            img = img + sb
        img = self.finish(img, near, 1.0, shadow=0.5)
        glowbuf = np.asarray(glow.im, np.float32)[..., :3] / 255.0
        fr = np.asarray(front.im, np.float32) / 255.0
        fa = ndimage.gaussian_filter(fr[::2, ::2, 3], 1.6)
        fa = np.asarray(Image.fromarray(fa).resize((W, H), Image.BILINEAR))[..., None]
        fc = np.stack([np.asarray(Image.fromarray(ndimage.gaussian_filter(fr[::2, ::2, c], 1.6)).resize((W, H),
                       Image.BILINEAR)) for c in range(3)], -1)
        img = img * (1 - 0.8 * fa) + fc * 0.8 + fc * 0.5 * fa
        # words, nearest of all (nothing passes over them)
        self.draw_words(img, glowbuf, t, heads, cam)
        self.cards.opening(img, glowbuf, t, beat)
        cam_arch = [P(x, y, 0.3, cam) for (_, (x, y)) in self.arch]
        lu = self.cards.ending(img, glowbuf, t, cam_arch, beat * react)
        if t >= self.cards.e_hearts[0]:
            fl = math.exp(-max(t - self.cards.e_hearts[1], 0) / 0.9)
            self.soft(self.cards.GXY[0], self.cards.GXY[1], 240, "#e0b070", 0.35 * fl)
        st = self.soft_img(self.soft_top)
        if st is not None:
            img = img + st
        # bloom of the light
        q = glowbuf[::4, ::4]
        bl = ndimage.gaussian_filter(q, (3, 3, 0)) * 0.9 + ndimage.gaussian_filter(q, (12, 12, 0)) * 0.8
        bl = np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(bl[..., c])).resize((W, H), Image.BILINEAR))
                       for c in range(3)], -1)
        img = img + bl * (0.55 + 0.35 * L * react)
        # warm low glow with the timpani and basses
        lowk = 0.10 * c01(M.env("low", tm)) * react + 0.14 * M.hit("low", t, 0.35, 0.55) * react
        img = img + hexrgb("#ff9a5a") * (lowk * np.clip((self.yy / H - 0.55) / 0.45, 0, 1) ** 2)[..., None]
        expo = (0.42 + 0.58 * ss(0.0, 4.5, t)) * (0.92 + 0.16 * L * react + 0.05 * hold)
        img = np.clip(img * (self.vign * expo)[..., None], 0, 1)
        pic = Image.fromarray((img * 255 + 0.5).astype(np.uint8), "RGB")
        self.overlay(pic, t, cam, heads, beat)
        return pic

    def silk(self, t, cam, L):
        cx, cy, z = cam
        zz = 1.0 + (z - 1.0) * 0.25
        w2, h2 = self.fab.shape[1], self.fab.shape[0]
        bw, bh = W / zz, H / zz
        x0 = (w2 - bw) / 2 + cx * 0.25
        y0 = (h2 - bh) / 2 + cy * 0.25
        box = (x0, y0, x0 + bw, y0 + bh)
        fab = np.stack([np.asarray(im.resize((W, H), Image.BILINEAR, box=box)) for im in self.fab_im], -1)
        sheen = np.asarray(self.sheen_im.resize((W, H), Image.BILINEAR, box=box))
        lx = W * (0.5 + 0.2 * math.sin(t * 0.05 + 1.2))
        pool = np.exp(-(((self.xx - lx) / (W * 0.6)) ** 2 + ((self.yy - H * 0.35) / (H * 0.8)) ** 2))
        warm = hexrgb("#ffe2b0")
        sky = palette(SKY, t) / max(float(palette(SKY, t).max()), 1e-3)
        wat = palette(WATER, t) / max(float(palette(WATER, t).max()), 1e-3)
        m = np.clip((HZ + 40 - self.yy) / 500.0, 0, 1)[..., None]
        tint = (sky * 1.25 * m + wat * 1.0 * (1 - m)) * 0.55 + 0.45
        fab = fab * tint
        return fab * (0.50 + 0.70 * pool)[..., None] + warm * (0.10 * sheen * pool ** 2 * (0.8 + 0.4 * L))[..., None]

    def finish(self, img, layer, depth, shadow):
        arr = np.asarray(layer.im, np.float32) / 255.0
        a = arr[..., 3]
        if a.max() <= 0:
            return img
        col = arr[..., :3]
        a2 = a[::2, ::2]
        g = ndimage.gaussian_filter(a2, 1.4)
        relief = np.zeros_like(g)
        relief[1:-1, 1:-1] = (g[:-2, 1:-1] - g[2:, 1:-1]) + 0.7 * (g[1:-1, :-2] - g[1:-1, 2:])
        sh = ndimage.gaussian_filter(np.roll(np.roll(a2, 3, 0), 2, 1), 2.5)
        relief = np.asarray(Image.fromarray(relief).resize((W, H), Image.BILINEAR))
        sh = np.asarray(Image.fromarray(sh).resize((W, H), Image.BILINEAR))
        lum = col.max(-1)
        tex = self.tex
        shade = (0.74 + 0.36 * tex) * (1.0 + 1.6 * relief)
        spec = (tex ** 6) * (0.15 + 0.6 * lum ** 2)
        c = col * shade[..., None] + hexrgb("#fff0d0") * spec[..., None] * 0.35
        img = img * (1.0 - shadow * np.clip(sh - a, 0, 1))[..., None]
        return img * (1 - a[..., None]) + c * a[..., None]

    # ---- the sky: laid gold work, re-embroidered at each scene; flowing thread ribbons; rays from the star
    def draw_sky(self, Lb, G, t, cam, react):
        d = Lb.d
        tm = min(t, MUSIC)
        mid = c01(M.env("mid", tm)) * react
        high = c01(M.env("high", tm)) * react
        bld = M.build(tm)
        vis = ss(1.0, 7.0, t)
        nlines = 26
        for i in range(nlines):
            y = 60 + (HZ - 90) * i / (nlines - 1)
            amp = 4.0 + 10.0 * mid * (0.4 + 0.6 * hsh(i, 7))
            xs = np.linspace(-120, W + 120, 34)
            ph = t * (0.35 + 0.2 * hsh(i, 8)) + i * 0.7
            ys = y + amp * np.sin(xs * 0.006 + ph) + 3.0 * np.sin(xs * 0.021 - ph * 1.3)
            alpha = (0.50 + 0.35 * bld) * vis * (0.6 + 0.4 * (i / nlines))
            pts = PP(np.stack([xs, ys], 1), 0.35, cam)
            for j in range(len(pts) - 1):
                c = palette(SKY, t, xs[j])
                line(d, pts[j:j + 2], rgb8(c * (0.85 + 0.35 * hsh(i, j)), 255 * min(alpha, 1)), 4.0)
        # flowing ribbons of thread (strings): brighter and wider as the strings swell; hits send a flare along
        rib_cols = [GOLD, "#e7a6c8", "#BE9CEB", IVORY]
        mh = M.recent("mid", t, 1.4)
        for r in range(4):
            if vis <= 0:
                break
            base = 180 + 110 * r
            xs = np.linspace(-150, W + 150, 60)
            ph = t * (0.45 + 0.12 * r) + r * 1.9
            ys = base + (30 + 70 * mid) * np.sin(xs * (0.0032 + 0.0007 * r) + ph) + 20 * np.sin(xs * 0.011 - ph)
            pts = PP(np.stack([xs, ys], 1), 0.45, cam)
            k = (0.20 + 0.65 * mid) * vis
            line(d, pts, rgb8(rib_cols[r], 255 * min(k, 1)), 2.5 + 3.0 * mid)
            line(G.d, pts, rgb8(mixc(rib_cols[r], "#000000", 1 - 0.35 * k)), 4)
            for (ht, hs) in mh:
                if hsh(ht, r) > 0.55:
                    continue
                u = (t - ht) / 1.4
                i = int(np.clip(u * len(pts), 0, len(pts) - 1))
                x, y = pts[i]
                disc(G.d, x, y, 10 + 18 * hs, rgb8("#ffe6b0", 255 * (1 - u)))
                disc(d, x, y, 3 + 4 * hs, rgb8(IVORY, 255 * (1 - u)))
        # the warm star on the horizon, breathing with the melody; rays of gold thread with violins and brass
        sx, sy = P(CX, HZ - 6, 0.4, cam)
        mel = max(M.env("stem_vocals", tm), 0.6 * M.env("stem_other", tm)) * react
        hh = M.hit("high", t, 0.3, 0.45) * react
        r0 = 7 + 5 * mel + 6 * M.loud(tm) * react
        nray = 24
        for i in range(nray):
            ang = math.pi * (0.06 + 0.88 * i / (nray - 1))
            ln = (60 + 220 * high * (0.5 + 0.5 * hsh(i, 9)) + 140 * hh * hsh(i, 10)) * vis
            if ln < 6:
                continue
            x1, y1 = sx + math.cos(ang) * ln, sy - math.sin(ang) * ln
            line(d, [(sx + math.cos(ang) * r0 * 2, sy - math.sin(ang) * r0 * 2), (x1, y1)],
                 rgb8(GOLD, 255 * (0.3 + 0.6 * high) * vis), 2)
            line(G.d, [(sx, sy), (x1, y1)], rgb8("#5a3a10"), 3)
        self.soft(sx, sy, (36 + 40 * mel + 30 * hh) * max(vis, 0.3), "#c9944a", 0.9)
        disc(d, sx, sy, r0, rgb8("#fff3d6"))

    def draw_arch(self, Lb, G, t, cam, beat):
        """The arch of the nine practice symbols, in their exact colours; Gratitude (2) dark until it is lit."""
        d = Lb.d
        vis = ss(2.0, 6.0, t) * (1.0 - ss(T["open"] + 0.2, T["open"] + 1.6, t))
        if vis <= 0:
            return
        for i, (strokes, (x, y)) in enumerate(self.arch):
            lab = B.LABELS[i]
            col = hexrgb(B.EXPRESSION_COLORS[lab])
            lit = 1.0
            flare = 0.0
            if lab == "Gratitude":
                lit = ss(STAR2_LIT - 0.3, STAR2_LIT + 0.6, t)
                flare = math.exp(-max(t - STAR2_LIT, 0) / 1.2) * (t >= STAR2_LIT - 0.1)
            if lab == "Compliment":
                flare = math.exp(-max(t - STAR9_FLARE, 0) / 1.2) * (t >= STAR9_FLARE - 0.1)
            complete = math.exp(-max(t - STAR2_LIT - 0.5, 0) / 2.0) * (t >= STAR2_LIT + 0.5)
            size = 52.0
            sx, sy = P(x, y, 0.3, cam)
            k = P(1, 0, 0.3, cam)[0] - P(0, 0, 0.3, cam)[0]
            c = col * (0.25 + 0.75 * lit)
            if lit < 0.5:
                c = hexrgb("#6a4a5a")
            for s in strokes:
                pts = [(sx + size * k * p[0], sy - size * k * p[1]) for p in s]
                line(d, pts, rgb8(c, 255 * vis), 5)
            g = (0.25 + 0.4 * beat + 1.5 * flare + 0.9 * complete) * lit
            disc(G.d, sx, sy, size * k * (0.9 + 0.6 * flare), rgb8(col * min(g, 1.0) * vis))
            if flare > 0.02:
                rr = size * k * (1.0 + 2.5 * (1 - flare))
                G.d.ellipse((sx - rr, sy - rr, sx + rr, sy + rr), outline=rgb8(col * flare), width=4)

    # ---- the lake: couched threads that swell with the timpani; rings of light on the downbeats
    def draw_lake(self, Ln, G, t, cam, react):
        d = Ln.d
        tm = min(t, MUSIC)
        low = c01(M.env("low", tm)) * react
        lh = M.hit("low", t, 0.4, 0.5) * react
        vis = ss(1.5, 6.5, t)
        # mountains (far, between the sky and the lake)
        mp = PP(self.mtn, 0.5, cam)
        mc = mixc(palette(WATER, t), "#120818", 0.45)
        Ln.d.polygon(mp + [P(W + 200, HZ + 4, 0.5, cam), P(-200, HZ + 4, 0.5, cam)], fill=rgb8(mc, 255 * vis))
        line(d, mp, rgb8(GOLD_DEEP, 220 * vis), 3)
        # lights blooming on the mountains as love spreads (from the "spread" line on; one per bass hit)
        if t > T["wind"]:
            bh = [x for x, s in M.hits.get("stem_bass", []) if T["wind"] <= x <= t]
            n_on = min(len(bh), len(self.mtn_lights))
            for j in range(n_on):
                x, y, i = self.mtn_lights[j]
                age = t - bh[j]
                col = hexrgb(B.EXPRESSION_COLORS[B.LABELS[i % 9]])
                px_, py_ = P(x, y, 0.5, cam)
                pop = math.exp(-age / 0.5)
                disc(d, px_, py_, 3.5 + 4 * pop, rgb8(col * (0.8 + 0.2 * pop)))
                disc(G.d, px_, py_, 9 + 26 * pop, rgb8(col * (0.35 + 0.65 * pop)))
        # lake threads
        wc = palette(WATER, t)
        for i in range(18):
            y = HZ + 12 + (H + 60 - HZ) * (i / 17) ** 1.4
            amp = (1.5 + 6.0 * low + 10.0 * lh) * (0.3 + i / 17)
            xs = np.linspace(-150, W + 150, 40)
            ys = y + amp * np.sin(xs * (0.01 - 0.0003 * i) + t * (1.2 + 0.1 * i) + i)
            pts = PP(np.stack([xs, ys], 1), 0.6 + 0.4 * i / 17, cam)
            c = mixc(wc, "#c8b8d8", 0.25 + 0.25 * hsh(i, 4))
            line(d, pts, rgb8(c, 255 * vis * 0.85), 3 + 2 * i / 17)
        # the star's reflection: a column of glints
        sx, _ = P(CX, HZ, 0.6, cam)
        for j in range(26):
            y = HZ + 14 + j * 15
            w2 = (20 + 6 * j) * (0.6 + 0.4 * math.sin(t * 2.1 + j * 1.7)) * (0.5 + 0.8 * M.loud(tm) * react + 0.2)
            x, yy = P(CX + 9 * math.sin(t * 1.4 + j), y, 0.6 + j / 40, cam)
            line(d, [(x - w2, yy), (x + w2, yy)], rgb8("#ffe3a8", 200 * vis * (1 - j / 30)), 2)
            line(G.d, [(x - w2, yy), (x + w2, yy)], rgb8("#6a4a20"), 3)
        # rings of light
        i1 = int(np.searchsorted(self.ring_t, t, side="right"))
        i0 = int(np.searchsorted(self.ring_t, t - 2.4))
        for (rt, rs, rh) in self.rings[i0:i1]:
            age = t - rt
            if age < 0:
                continue
            x = 300 + (W - 600) * rh
            y = HZ + 70 + 230 * hsh(rt, 5)
            rad = 20 + 260 * (age / 2.4) ** 0.7
            a = max(1 - age / 2.4, 0.0) ** 1.5 * rs * react * vis
            px_, py_ = P(x, y, 0.85, cam)
            box = (px_ - rad, py_ - rad * 0.22, px_ + rad, py_ + rad * 0.22)
            d.ellipse(box, outline=rgb8("#ffe9c0", 255 * a), width=3)
            G.d.ellipse(box, outline=rgb8(hexrgb("#e0a050") * a), width=6)

    # ---- the story, scene by scene
    def draw_story(self, Lb, Ln, G, t, cam, heads, react):
        tm = min(t, MUSIC)
        d, gd = Ln.d, G.d
        # favor falls as gold (line 1 on); blessings overflow (line 2): many more, and they settle on the lake
        fav = win(t, T["favor"] - 0.5, T["spread"] + 2, 1.5, 3) + 0.35 * win(t, T["deeds"], T["glory"], 2, 2)
        if fav > 0:
            dens = 0.35 + 0.65 * win(t, T["blessings"], T["wind"], 1, 2) + 0.3 * M.build(tm)
            ph = M.hit("perc", t, 0.25) * react
            for i, s in enumerate(self.sequins[: int(260 * min(dens, 1))]):
                sp = 40 + 70 * s[2]
                y = (s[1] * 900 + sp * t) % 900 - 60
                x = s[0] * W + 25 * math.sin(t * (0.6 + s[3]) + 6 * s[4])
                px_, py_ = P(x, y, 0.55 + 0.3 * s[5], cam)
                tw = 0.5 + 0.5 * math.sin(t * (3 + 4 * s[3]) + 9 * s[4])
                r = 2.0 + 2.5 * s[5]
                a = fav * (0.5 + 0.5 * tw)
                disc(d, px_, py_, r, rgb8(mixc(GOLD, IVORY, tw * 0.5), 255 * min(a, 1)))
                if tw > 0.8 or ph > 0.5:
                    disc(gd, px_, py_, r * (3 + 5 * ph), rgb8(hexrgb("#c08a30") * a))
        # wind and fragrance (line 3, section 2's full sound): ribbons of rose and lavender blow across with petals
        wnd = win(t, T["wind"] - 0.5, T["brother"], 1.0, 2.5)
        if wnd > 0:
            for r in range(6):
                u = ((t - T["wind"]) * (0.10 + 0.03 * r) + r * 0.17) % 1.3 - 0.15
                xs = np.linspace(-300, W + 300, 50)
                ys = 260 + 70 * r + 60 * np.sin(xs * 0.004 + r + t * 0.9) * (0.5 + c01(M.env("mid", tm)))
                head = -300 + u * (W + 600)
                m = xs < head
                if m.sum() < 2:
                    continue
                pts = PP(np.stack([xs[m], ys[m]], 1)[-22:], 0.6, cam)
                col = ["#e7a6c8", "#BE9CEB", "#f3c6d8"][r % 3]
                line(d, pts, rgb8(col, 240 * wnd), 6)
                line(gd, pts, rgb8(mixc(col, "#000000", 0.5)), 12)
                for j in range(0, len(pts), 3):
                    x, y = pts[j]
                    pp = heart_pts(x + 10 * math.sin(t * 2 + j), y + 14 * math.sin(t * 3 + j), 15 + 6 * hsh(r, j))
                    d.polygon(pp, fill=rgb8(col, 230 * wnd))
                    line(d, pp + [pp[0]], rgb8(GOLD, 200 * wnd), 1.5)
                hx_, hy_ = pts[-1]
                self.soft(hx_, hy_, 90, col, 0.35 * wnd)
        # the brother (line 5): kneels along the shore and lights lamps for others, one on each downbeat
        bro = win(t, T["brother"] - 0.5, T["bride"] - 1.6, 1.2, 1.2)
        lamps_x = [260 + 95 * i for i in range(7)]
        lamp_t = [snap(T["brother"] + 1.0 + 1.07 * i, 0.6) for i in range(7)]
        if bro > 0:
            walk = ss(T["brother"], T["olive"] - 1.0, t)
            k = int(np.clip(np.searchsorted(lamp_t, t), 0, 6))
            bx = lamps_x[0] - 120 + walk * (lamps_x[-1] - lamps_x[0] + 160)
            bx = min(bx, lamps_x[k] - 50) if t < lamp_t[-1] + 1 else bx
            kneel = 0.0
            for lt in lamp_t:
                kneel = max(kneel, win(t, lt - 0.25, lt + 0.35, 0.3, 0.45))
            praise = win(t, CMP["start"] - 1.2, CMP["fold"], 1.0, 1.5)
            pose = dict(face=1, kneel=0.6 * kneel * (1 - praise), bow=0.25 * kneel * (1 - praise),
                        r=(40 + 50 * kneel + 55 * praise, 30 - 25 * praise), l=(10 + 20 * praise, 15))
            if praise > 0:
                bx = bx * (1 - praise) + 640 * praise
            figure(Ln, G, bx, HZ + 190, 230, rgb8(mixc("#e9b04f", "#ffd98a", 0.3 * M.beat(t)), 255 * bro), pose,
                   cam, glow=0.45 * bro)
            for i, (lx, lt) in enumerate(zip(lamps_x, lamp_t)):
                on = ss(lt - 0.05, lt + 0.15, t)
                px_, py_ = P(lx, HZ + 200, 0.95, cam)
                d.polygon([(px_ - 9, py_), (px_ + 9, py_), (px_ + 6, py_ - 16), (px_ - 6, py_ - 16)],
                          fill=rgb8(GOLD_DEEP, 255 * bro))
                if on > 0:
                    fl = 1.0 + 0.25 * math.sin(t * 13 + i) + 0.4 * M.hit("air", t, 0.2) * react
                    pop = math.exp(-max(t - lt, 0) / 0.35)
                    d.polygon([(px_, py_ - 40 * fl * on), (px_ + 7, py_ - 18), (px_ - 7, py_ - 18)],
                              fill=rgb8("#ffe0a0", 255 * bro * on))
                    disc(gd, px_, py_ - 22, (26 + 50 * pop) * on, rgb8(hexrgb("#d08a30") * bro))
            # small figures who come to the warmth (children with a parent)
            for j, (fx, fh) in enumerate(((330, 150), (420, 120), (560, 135))):
                cw = ss(lamp_t[2 * j] + 0.5, lamp_t[2 * j] + 2.0, t) * bro * (1 - ss(T["sister"], T["sister"] + 2, t))
                if cw > 0:
                    figure(Ln, G, fx, HZ + 250, fh, rgb8("#f0c070", 255 * cw),
                           dict(face=-1, r=(30 + 40 * cw, 20), l=(10, 10), bow=0.1), cam, glow=0.3 * cw)
        # the olive tree (line 6): branches sewn one after another, leaves popping on the string hits
        olv = win(t, T["olive"] - 0.5, T["gratitude"], 0.5, 3.0)
        if olv > 0:
            br, leaves = self.olive
            gt = (t - T["olive"]) / 1.4
            for (p, dep, t0) in br:
                u = np.clip((gt - t0) / 1.0, 0, 1)
                if u <= 0:
                    continue
                pts, hd = prefix(PP(p, 0.9, cam), u)
                line(d, pts, rgb8("#7a5a34", 255 * olv), max(3, 24 - 6 * dep))
                if u < 1 and hd is not None:
                    heads.append((hd[0], hd[1], "#9aa65a"))
            mhits = [x for x, s in M.hits.get("mid", []) if T["olive"] <= x <= t]
            nl = min(len(leaves), 5 * len(mhits))
            for j in range(nl):
                x, y, a, lt, _ = leaves[j]
                age = t - mhits[j // 5]
                px_, py_ = P(x, y, 0.9, cam)
                s = 1.0 + 0.6 * math.exp(-age / 0.3)
                pts = [(px_ + 22 * s * math.cos(a) * math.cos(q) - 8 * s * math.sin(a) * math.sin(q),
                        py_ + 22 * s * math.sin(a) * math.cos(q) + 8 * s * math.cos(a) * math.sin(q))
                       for q in np.linspace(0, 2 * math.pi, 10)]
                d.polygon(pts, fill=rgb8(mixc("#6f8f3a", "#b8c870", math.exp(-age / 0.5)), 255 * olv))
                if age < 0.5:
                    disc(gd, px_, py_, 14, rgb8(hexrgb("#5a7a20") * (1 - age / 0.5)))
            for k in range(min(len(mhits), 12)):          # olives: gold on the strongest hits
                x, y, a, lt, _ = leaves[(k * 7) % len(leaves)]
                px_, py_ = P(x + 6, y + 6, 0.9, cam)
                disc(d, px_, py_, 5, rgb8(GOLD, 255 * olv))
        # the sister (line 7): she lifts a small fallen light from the water; the swan glides; then COMPLIMENT
        sis = win(t, T["sister"] - 0.5, T["bride"] - 1.6, 1.2, 1.2)
        if sis > 0:
            lift = ss(T["sister"] + 2.5, T["sister"] + 5.0, t)
            praise = win(t, CMP["start"] - 1.2, CMP["fold"], 1.0, 1.5)
            sx_ = 1300 - 60 * ss(T["sister"], T["sister"] + 3, t)
            pose = dict(face=-1, bow=0.45 * (1 - lift) * ss(T["sister"], T["sister"] + 1.5, t) * (1 - praise),
                        r=(70 - 40 * lift + 40 * praise, 40 - 20 * praise), l=(60 + 60 * lift - 40 * praise, 30 + 60 * praise))
            hands, _ = figure(Ln, G, sx_, HZ + 190, 220, rgb8(mixc(PEARL, "#e8d0f0", 0.3), 255 * sis), pose, cam,
                              glow=0.4 * sis)
            # the small light she lifts (it drifted low and dim; it brightens in her hands)
            lx, ly = hands[1]
            if lift < 0.05:
                lx, ly = P(sx_ - 90, HZ + 205, 0.95, cam)
            br_ = 0.3 + 0.7 * lift
            disc(gd, lx, ly, 20 + 30 * br_, rgb8(hexrgb("#c9a0e0") * sis * br_))
            disc(d, lx, ly, 6 + 3 * br_, rgb8(IVORY, 255 * sis))
            # the swan
            swx = 1700 - 520 * ss(T["sister"], T["bride"], t)
            self.swan(d, gd, swx, HZ + 120, 1.0, cam, sis)
            # COMPLIMENT: lavender light passes between the brother and the sister across the water
            if praise > 0:
                u = ((t - CMP["start"]) / 1.6) % 1.0
                a = P(640 + 60, HZ + 60, 0.95, cam)
                b = P(sx_ - 60, HZ + 60, 0.95, cam)
                arc = [(a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s - 120 * math.sin(math.pi * s))
                       for s in np.linspace(0, 1, 30)]
                lav = hexrgb(PW.GLOWS["Compliment"])
                line(d, arc, rgb8(lav, 200 * praise), 3)
                line(gd, arc, rgb8(lav * 0.6 * praise), 10)
                for k in range(3):
                    i = int(((u + k / 3) % 1.0) * 29)
                    disc(gd, arc[i][0], arc[i][1], 24, rgb8(lav * praise))
        # bridegroom and bride (line 9): gold and pearl streams from the two shores meet on the loud entry
        brd = win(t, T["bride"] + 0.6, T["gratitude"] + 2.0, 1.4, 2.0)
        if brd > 0:
            meet = ss(T["bride"], T["meet"], t)
            gx = 260 + (CX - 150 - 260) * meet
            bx = W - 260 - (W - 260 - CX - 150) * meet
            bow = 0.35 * win(t, T["meet"] + 0.3, T["meet"] + 3.0, 0.6, 1.0)
            figure(Ln, G, gx, HZ + 200, 240, rgb8("#f0c060", 255 * brd), dict(face=1, bow=bow, r=(20, 15), l=(10, 10)),
                   cam, glow=0.5 * brd)
            figure(Ln, G, bx, HZ + 200, 230, rgb8(PEARL, 255 * brd), dict(face=-1, bow=bow, r=(20, 15), l=(15, 20)),
                   cam, glow=0.5 * brd)
            for side, x0, col in ((1, 0, "#f0c060"), (-1, W, PEARL)):
                xe = gx if side == 1 else bx
                xs = np.linspace(x0, xe, 40)
                ys = HZ - 120 + 25 * np.sin(xs * 0.01 + t * 2 * side)
                pts = PP(np.stack([xs, ys], 1), 0.8, cam)
                line(d, pts, rgb8(col, 230 * brd * (1 - 0.6 * ss(T["meet"] + 1, T["meet"] + 5, t))), 4)
                line(gd, pts, rgb8(hexrgb(col) * 0.5 * brd), 10)
            ring = t - T["meet"]
            if 0 <= ring <= 4.0:
                rad = 40 + 1100 * (ring / 4.0) ** 0.6
                a = max(1 - ring / 4.0, 0.0) ** 1.2
                px_, py_ = P(CX, HZ - 120, 0.8, cam)
                d.ellipse((px_ - rad, py_ - rad, px_ + rad, py_ + rad), outline=rgb8(IVORY, 255 * a), width=4)
                gd.ellipse((px_ - rad, py_ - rad, px_ + rad, py_ + rad), outline=rgb8(hexrgb("#e0c090") * a), width=12)
                d.ellipse((px_ - rad, HZ + 140 - rad * 0.2, px_ + rad, HZ + 140 + rad * 0.2),
                          outline=rgb8(IVORY, 200 * a), width=3)
            # white lilies bloom along the shore after the meeting (one per downbeat)
            nb = [b for b in DB if T["meet"] < b <= t][:14]
            for j, b in enumerate(nb):
                x = 140 + (W - 280) * hsh(j, 31)
                age = t - b
                px_, py_ = P(x, HZ + 290 + 50 * hsh(j, 32), 1.0, cam)
                s = min(age / 0.4, 1.0)
                for q in range(5):
                    a = q * 2 * math.pi / 5 + 0.3
                    pp = [(px_ + 18 * s * math.cos(a + e) * (1 - abs(e) / 0.5), py_ - 18 * s * math.sin(a + e) * (1 - abs(e) / 0.5) * 0.6)
                          for e in np.linspace(-0.5, 0.5, 7)] + [(px_, py_)]
                    d.polygon(pp, fill=rgb8(PEARL, 255 * brd))
                disc(gd, px_, py_, 30 * math.exp(-age / 0.6), rgb8("#d0c0e0"))
        # GRATITUDE (line 10): the people bow in waves on the downbeats, release their lights; Mother's answer
        gra = win(t, T["gratitude"] - 1.0, T["soul"] - 0.6, 1.5, 1.5)
        if gra > 0:
            n = 15
            rel = [snap(T["gratitude"] + 0.2 + 0.11 * j, 0.0) for j in range(n)]
            answer = ss(T["answer"] - 0.2, T["answer"] + 1.6, t)
            for j in range(n):
                fx = 160 + (W - 320) * j / (n - 1)
                fh = 150 + 50 * hsh(j, 41) - 30 * abs(j - n / 2) / n
                lastdb = max([b for b in DB if T["gratitude"] - 0.5 <= b <= t] or [-99])
                bowk = math.exp(-max(t - lastdb - 0.08 * abs(j - n // 2), 0) / 0.5) * (t >= lastdb) * (1 - answer)
                rl = ss(rel[j], rel[j] + 0.7, t)
                pose = dict(face=1 if fx < CX else -1, bow=0.35 * bowk, r=(150 - 125 * rl, -40 + 55 * rl), l=(12, 10))
                col = mixc("#e8b050", "#ffe0a0", answer * 0.8)
                hands, _ = figure(Ln, G, fx, HZ + 250 + 30 * (j % 2), fh * (1 + 0.06 * answer), rgb8(col, 255 * gra), pose,
                                  cam, glow=(0.3 + 0.5 * answer) * gra)
                # the light each one held rises to the words
                hx, hy = hands[0]
                u = ss(rel[j], rel[j] + 2.2, t)
                tx, ty = CX, 330
                lx, ly = hx + (tx - hx) * u, hy + (ty - hy) * u - 80 * math.sin(math.pi * u)
                if u < 0.98:
                    disc(gd, lx, ly, 22, rgb8(hexrgb(PW.COLORS["Gratitude"]) * gra))
                    disc(d, lx, ly, 6, rgb8("#fff0c0", 255 * gra))
            # Mother's answer: a warm gold wave flows down from the star over everyone
            if answer > 0:
                k = 1 - ss(T["answer"] + 3, T["answer"] + 6, t)
                rad = 60 + 1500 * answer
                px_, py_ = P(CX, HZ, 0.5, cam)
                self.soft(px_, py_ + 120, rad * 0.8, "#b07a28", 0.55 * k, ry=rad * 0.35, behind=True)
                d.ellipse((px_ - rad, py_ - rad * 0.55, px_ + rad, py_ + rad * 0.55), outline=rgb8(GOLD, 220 * k), width=5)
        # the pure soul comes home (line 11): footsteps of gold stitches on every beat toward open arms of light
        sou = win(t, T["soul"] - 0.5, T["lamp"], 1.5, 2.0)
        if sou > 0:
            path = np.array([(260 + (CX - 260) * s + 120 * math.sin(s * 5), HZ + 330 - 290 * s ** 0.8)
                             for s in np.linspace(0, 1, 200)])
            steps = [b for b in M.beats if T["soul"] <= b <= T["home"]]
            ns = len([b for b in steps if b <= t])
            u = ns / max(len(steps), 1)
            pp = PP(path, 0.9, cam)
            done, hd = prefix(pp, u)
            if done is not None:
                for j in range(0, len(done) - 1, 3):          # running stitches, each a footstep
                    line(d, done[j:j + 2], rgb8(GOLD, 255 * sou), 4)
            # Mother: only light, arms of light opening at the horizon
            arms = ss(T["soul"] + 4, T["home"], t)
            hx, hy = P(CX, HZ - 70, 0.6, cam)
            for sgn in (-1, 1):
                arc = [(hx + sgn * (60 + 300 * arms * s), hy + 40 - 190 * arms * math.sin(math.pi * s * 0.9) + 60 * s)
                       for s in np.linspace(0, 1, 30)]
                line(d, arc, rgb8("#ffe8c0", 230 * sou * arms), 5)
                line(gd, arc, rgb8(hexrgb("#c08040") * sou * arms), 26)
            self.soft(hx, hy, (90 + 160 * arms + 120 * M.env("stem_other", tm) * react), "#b07a3a", 0.8 * sou, behind=True)
            # the soul: a small figure walking the path, embraced by the light on arrival
            arr = ss(T["home"] - 0.6, T["home"] + 0.8, t)
            fx, fy = (hd if hd is not None else pp[0])
            fh = 120 * (1 - 0.4 * u)
            sc = P(1, 0, 0.9, cam)[0] - P(0, 0, 0.9, cam)[0]
            wpos = ((fx - CX) / sc + CX, (fy - 540) / sc + 540)
            if arr < 1:
                stepk = M.beat(t)
                figure(Ln, G, wpos[0], wpos[1] + 4, fh, rgb8("#e8d0b0", 255 * sou * (1 - arr)),
                       dict(face=1, bow=0.12 - 0.12 * arr, r=(20 + 20 * stepk + 70 * arr, 10), l=(-10 - 20 * stepk + 70 * arr, 10)),
                       cam, glow=0.3 * sou)
            hb = t - T["home"]
            if 0 <= hb < 5:
                self.soft(hx, hy, 150 + 450 * (hb / 5) ** 0.5, "#e0a050", 0.7 * max(1 - hb / 5, 0.0) ** 1.5, behind=True)
        # the lampstand (line 12): seven flames lit one per downbeat; fine linen (line 13) unfurls over the sky
        lmp = win(t, T["lamp"] - 1.0, T["yarns"] + 2, 1.5, 2.5)
        if lmp > 0:
            self.lampstand(d, gd, t, cam, lmp, heads, react)
        lin = win(t, T["linen"] - 0.3, T["glory"], 1.0, 2.5)
        if lin > 0:
            unf = ss(T["linen"], T["linen"] + 5.0, t)
            hi = c01(M.env("high", tm)) * react
            xs = np.linspace(-100, W + 100, 60)
            top = 262 + 8 * np.sin(xs * 0.004 + t * 0.5)
            bot = top + (30 + 190 * unf) + 26 * np.sin(xs * 0.006 + t * 0.8) * (0.5 + hi) + 14 * np.sin(xs * 0.031 - t)
            poly = PP(np.stack([xs, top], 1), 0.45, cam) + PP(np.stack([xs[::-1], bot[::-1]], 1), 0.45, cam)
            Lb.d.polygon(poly, fill=rgb8("#fdfaff", 85 * lin))
            self.soft(CX, 360, 700, "#8a8090", 0.25 * lin * unf, ry=120)
            for j in range(1, 59, 2):          # folds of the linen
                k = 0.5 + 0.5 * math.sin(j * 1.3 + t * 0.4)
                pts = PP([(xs[j], top[j] + 4), (xs[j] + 6 * math.sin(t + j), bot[j] - 4)], 0.45, cam)
                line(Lb.d, pts, rgb8("#ffffff" if k > 0.5 else "#c8bcd0", 90 * lin * (0.4 + 0.6 * k)), 3)
            # a sheen of light passes over the linen with the violins and brass
            sxw = (((t - T["linen"]) * 0.22) % 1.4 - 0.2) * W
            for j in range(0, 60, 2):
                k = math.exp(-((xs[j] - sxw) / 170) ** 2) * (0.35 + 0.9 * hi) * lin
                if k > 0.03:
                    pts = PP([(xs[j], top[j] + 6), (xs[j], bot[j] - 6)], 0.45, cam)
                    line(gd, pts, rgb8(hexrgb("#b8b0c0") * min(k, 1)), 14)
            line(Lb.d, PP(np.stack([xs, bot], 1), 0.45, cam), rgb8(GOLD, 230 * lin), 5)
            for j in range(0, 60, 3):          # gold knots along the hem, sparkling with the cymbals
                x, y = P(xs[j], bot[j] + 3, 0.45, cam)
                tw = M.hit("air", t, 0.3) * react * (hsh(j, 95) < 0.5)
                disc(Lb.d, x, y, 4 + 2 * tw, rgb8(GOLD, 255 * lin))
                if tw > 0.1:
                    disc(gd, x, y, 14 * tw, rgb8("#e0b060"))
        # good deeds rise as gold (line 14): one rising stitch from below for every onset of any section
        dds = win(t, T["deeds"] - 0.5, T["yarns"] + 1.5, 1.0, 2.0)
        if dds > 0:
            hs = sorted([x for k in ("perc", "high", "mid") for x, s in M.hits.get(k, []) if T["deeds"] <= x <= t
                         and t - x < 2.6 and s > 0.3])
            for x in hs:
                age = t - x
                sx_ = 120 + (W - 240) * hsh(x, 51)
                y = HZ + 260 - 600 * (age / 2.6)
                px_, py_ = P(sx_, y, 0.8, cam)
                a = (1 - age / 2.6) * dds
                line(d, [(px_, py_), (px_, py_ + 22)], rgb8(GOLD, 255 * a), 3)
                disc(gd, px_, py_, 12 + 10 * math.exp(-age / 0.3), rgb8(hexrgb("#c09040") * a))
        # blue, red and gold yarns embroider the curtain (line 15); the emblem is sewn at its centre (line 16);
        # on the climax the curtain opens on the radiance of the heavenly home
        cur = ss(T["yarns"] - 0.5, T["yarns"] + 1.0, t)
        if cur > 0:
            self.curtain(Ln, d, gd, t, cam, heads, react)

    def swan(self, d, gd, x, y, s, cam, a):
        px_, py_ = P(x, y, 0.85, cam)
        k = (P(1, 0, 0.85, cam)[0] - P(0, 0, 0.85, cam)[0]) * s
        body = [(px_ + k * 70 * math.cos(q), py_ + k * 22 * math.sin(q) - (k * 18 * math.sin(q) if math.sin(q) < 0 and math.cos(q) > 0 else 0))
                for q in np.linspace(0, 2 * math.pi, 30)]
        d.polygon(body, fill=rgb8("#f6f2f8", 255 * a))
        line(d, body + [body[0]], rgb8(GOLD, 255 * a), 2)
        neck = [(px_ - k * 50 - k * 18 * math.sin(u * 3.0), py_ - k * 10 - k * 80 * u) for u in np.linspace(0, 1, 14)]
        line(d, neck, rgb8("#f6f2f8", 255 * a), k * 11)
        hx, hy = neck[-1]
        disc(d, hx - 4 * k, hy, 9 * k, rgb8("#f6f2f8", 255 * a))
        d.polygon([(hx - 10 * k, hy - 2 * k), (hx - 26 * k, hy + 4 * k), (hx - 10 * k, hy + 5 * k)], fill=rgb8("#e0a040", 255 * a))
        disc(gd, px_, py_, 60 * k, rgb8(hexrgb("#6a6080") * a))
        line(d, [(px_ - 120 * k, py_ + 26 * k), (px_ + 90 * k, py_ + 26 * k)], rgb8("#d8d0e8", 120 * a), 2)

    def lampstand(self, d, gd, t, cam, a, heads, react):
        base = (CX, HZ + 210)
        grow = ss(T["lamp"] - 0.5, T["lamp"] + 2.5, t)
        stem = [(CX, HZ + 210), (CX, HZ - 230)]
        pts, hd = prefix(PP(stem, 0.9, cam), grow)
        line(d, pts, rgb8(GOLD, 255 * a), 12)
        cups = [(CX, HZ - 230)]
        for i, r in enumerate((80, 155, 230)):
            for sgn in (-1, 1):
                arc = [(CX + sgn * r * math.sin(q), HZ - 230 + 0.8 * r * math.cos(q))
                       for q in np.linspace(0, math.pi / 2, 18)]
                ap, ah = prefix(PP(arc, 0.9, cam), np.clip(grow * 1.5 - 0.3 - 0.1 * i, 0, 1))
                line(d, ap, rgb8(GOLD, 255 * a), 9)
                if ah is not None and 0 < grow < 1:
                    heads.append((ah[0], ah[1], GOLD))
                cups.append((CX + sgn * r, HZ - 230))
        bp = PP([(CX - 90, HZ + 214), (CX + 90, HZ + 214)], 0.9, cam)
        line(d, bp, rgb8(GOLD_DEEP, 255 * a * grow), 14)
        lit_t = [snap(T["lamp"] + 2.2 + 1.08 * j, 0.6) for j in range(7)]
        seq_cups = cups
        air = M.env("air", min(t, MUSIC)) * react
        for j, (cx_, cy_) in enumerate([seq_cups[k] for k in (0, 1, 2, 3, 4, 5, 6)]):
            px_, py_ = P(cx_, cy_, 0.9, cam)
            d.polygon([(px_ - 14, py_), (px_ + 14, py_), (px_ + 8, py_ + 12), (px_ - 8, py_ + 12)], fill=rgb8(GOLD_DEEP, 255 * a * grow))
            on = ss(lit_t[j] - 0.03, lit_t[j] + 0.12, t)
            if on > 0:
                pop = math.exp(-max(t - lit_t[j], 0) / 0.4)
                fl = 1 + 0.18 * math.sin(t * 11 + j * 2) + 0.35 * air * math.sin(t * 23 + j)
                fh = 46 * fl * on
                d.polygon([(px_, py_ - fh), (px_ + 10, py_ - 14), (px_, py_ - 2), (px_ - 10, py_ - 14)], fill=rgb8("#ffe6a8", 255 * a))
                disc(d, px_, py_ - 14, 5, rgb8("#fffaf0", 255 * a))
                disc(gd, px_, py_ - 20, (40 + 90 * pop) * on, rgb8(hexrgb("#d89038") * a))

    def curtain(self, Ln, d, gd, t, cam, heads, react):
        """The curtain of the Most Holy Place: vertical bands of blue, red and gold, sewn on the beats; the
        emblem at its centre; it opens on the climax."""
        tm = min(t, MUSIC)
        fill = ss(T["yarns"], T["glory"] - 1.0, t)
        opn = ss(T["open"] - 0.15, T["open"] + 3.2, t)
        hold = ss(MUSIC, MUSIC + 6, t)
        a = ss(T["yarns"] - 0.5, T["yarns"] + 1.0, t)
        cols = ["#2b3f8f", "#a0202e", "#d8a840", "#2b3f8f", "#a0202e", "#d8a840"]
        nb = 24
        bw = (W + 200) / nb
        beats_done = len([b for b in M.beats if T["yarns"] <= b <= t])
        # the light behind (the heavenly home) when it opens
        if opn > 0:
            hx, hy = P(CX, 520, 0.4, cam)
            self.soft(hx, hy - 120, 560 * opn ** 0.5, "#c89048", 0.45 * opn, ry=420 * opn ** 0.5, behind=True)
            self.soft(hx, hy - 120, 200, "#fff0d0", 0.12 * opn, behind=True)
            hi = c01(M.env("high", tm)) * (1 - hold) + 0.3
            for k in range(28):            # rays of the heavenly light, breathing with the violins and brass
                ang = math.pi * (0.04 + 0.92 * k / 27)
                ln = (420 + 380 * hsh(k, 91) * hi) * opn
                x1, y1 = hx + math.cos(ang) * ln, hy - 120 - math.sin(ang) * ln * 0.8
                line(gd, [(hx, hy - 120), (x1, y1)], rgb8(hexrgb("#a07030") * opn * (0.5 + 0.5 * hsh(k, 92))), 5)
                line(d, [(hx + math.cos(ang) * 120, hy - 120 - math.sin(ang) * 96), (x1, y1)],
                     rgb8(GOLD, 120 * opn * (0.4 + 0.6 * hsh(k, 93))), 2)
        for i in range(nb):
            x = -100 + i * bw
            side = -1 if x + bw / 2 < CX else 1
            e = -10.0 if side < 0 else W + 10.0            # opened: gathered as drapes at the two edges
            shift = (e + (x - e) * (1.0 - 0.92 * opn)) - x
            # each band is sewn downward: how far is set by the beats so far, the band's own start offset
            u = np.clip(beats_done / 40.0 * 1.6 - (abs(i - nb / 2) / nb) * 0.8, 0, 1) * (fill > 0)
            if u <= 0:
                continue
            ytop, ybot = 262, 262 + (H - 242) * u
            sway = 10 * math.sin(t * 0.8 + i * 0.5) * (1 + 1.5 * c01(M.env("low", tm)) * react)
            poly = PP([(x + shift + sway, ytop), (x + bw + shift + sway, ytop), (x + bw + shift + sway * 1.6, ybot),
                       (x + shift + sway * 1.6, ybot)], 1.0, cam)
            c = hexrgb(cols[i % 6]) * (0.85 + 0.15 * hsh(i, 2))
            a = ss(T["yarns"] - 0.5, T["yarns"] + 1.0, t) * (1.0 - ss(T["open"] + 1.5, T["open"] + 3.5, t))
            if a <= 0.01:
                continue
            d.polygon(poly, fill=rgb8(c, 255 * a))
            line(d, [poly[0], poly[3]], rgb8(GOLD, 255 * a), 2)
            # patterned hearts in gold on each band, sewn in on downbeats
            for j in range(int((ybot - 262) // 120)):
                hx_, hy_ = P(x + bw / 2 + shift + sway * 1.3, 330 + 120 * j, 1.0, cam)
                d.polygon(heart_pts(hx_, hy_, 13), fill=rgb8(GOLD, 230 * a))
            if 0 < u < 1:
                heads.append((poly[3][0] + (poly[2][0] - poly[3][0]) / 2, poly[3][1], cols[i % 6]))
        # a garland of nine large hearts in the nine colours, one sewn on each downbeat (good deeds become glory)
        gdb = [b for b in DB if T["yarns"] + 4.0 <= b][:9]
        for i, b in enumerate(gdb):
            if t < b:
                break
            x = CX + (i - 4) * 175
            age = t - b
            k = (1 - opn)
            hx_, hy_ = P(x + 8 * math.sin(t * 0.8 + i), 760, 1.0, cam)
            pop = math.exp(-age / 0.35)
            col = B.EXPRESSION_COLORS[B.LABELS[i]]
            pp = heart_pts(hx_, hy_, 88 * (1 + 0.25 * pop) * min(age / 0.25, 1))
            d.polygon(pp, fill=rgb8(col, 255 * k))
            line(d, pp + [pp[0]], rgb8(GOLD, 255 * k), 4)
            self.soft(hx_, hy_, 120, col, (0.25 + 0.9 * pop + 0.3 * M.beat(t)) * k)
        # brass and violins flare across the curtain
        hh = M.hit("high", t, 0.25, 0.45) * react * (1 - opn)
        if hh > 0.05 and fill > 0.3:
            y = 200 + 600 * hsh(M.last_beat(t), 71)
            gd.rectangle((0, y - 20, W, y + 20), fill=rgb8(hexrgb("#e0b060") * hh * 0.6))

    # ---- the front layer: loose gold threads and sequins near the camera, sparkling with cymbals and bells
    def draw_front(self, Lf, G, t, cam, react):
        d = Lf.d
        tm = min(t, MUSIC)
        air = c01(M.env("air", tm)) * react
        ah = M.hit("air", t, 0.3, 0.3) * react
        ph = M.hit("perc", t, 0.3, 0.3) * react
        vis = ss(0.5, 4, t)
        n = int(30 + 60 * M.build(tm))
        for i, s in enumerate(self.dust[:n]):
            x = (s[0] * W * 1.2 + (12 + 30 * s[2]) * t - cam[0] * 2.2) % (W + 200) - 100
            y = (s[1] * H * 1.2 - (8 + 20 * s[3]) * t - cam[1] * 2.2) % (H + 200) - 100
            tw = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(t * (2 + 3 * s[4]) + 7 * s[5]))
            sp = (ah if hsh(i, 81) < 0.35 else 0.0) + (ph if hsh(i, 82) < 0.25 else 0.0)
            r = 2 + 4 * s[4]
            col = mixc("#ffd690", "#ffffff", min(sp, 1))
            disc(d, x, y, r * (1 + 0.6 * sp), rgb8(col, 255 * vis * min(1.0, 0.25 + 0.35 * tw + 0.5 * air + 0.8 * sp)))
            if sp > 0.2:
                disc(G.d, x, y, r * (4 + 4 * sp), rgb8(hexrgb("#d0a060") * sp))
        # a few long loose threads drifting across, close to the lens
        for i, s in enumerate(self.threads):
            ph_ = t * (0.05 + 0.04 * s[0]) + s[1] * 6
            x0 = (s[2] * W + 40 * t * (0.3 + s[3])) % (W + 600) - 300
            pts = [(x0 + 400 * u, s[4] * H + 120 * math.sin(u * 3 + ph_) + 60 * math.sin(u * 7 - ph_ * 2))
                   for u in np.linspace(0, 1, 24)]
            col = [GOLD, "#d86080", "#7080d0"][i % 3]
            line(d, pts, rgb8(col, 150 * vis), 3)

    # ---- words
    def draw_words(self, img, glowbuf, t, heads, cam=(0.0, 0.0, 1.0)):
        # COMPLIMENT
        if CMP["start"] - 0.2 <= t <= CMP["fold"] + 1.4:
            rev = (t - CMP["start"]) / 2.0 if t < CMP["start"] + 2.0 else 1.0
            fold = ss(CMP["hold_end"], CMP["fold"], t)
            alpha = 1.0 - ss(CMP["fold"] - 0.1, CMP["fold"] + 0.3, t)
            tx, ty = P(*self._arch_pos(8), 0.3, cam)
            h = self.put_text(img, glowbuf, "cmp", PW.EXPRESSIONS[8]["lines"], 64, IVORY, PW.GLOWS["Compliment"],
                              CX, 375, max(rev, 0), alpha, label="Compliment", label_col=PW.COLORS["Compliment"],
                              fold=fold, fold_to=(tx, ty))
            if h:
                heads.append((h[0], h[1], PW.GLOWS["Compliment"]))
        # GRATITUDE
        if GRA["start"] - 0.2 <= t <= GRA["fold"] + 1.4:
            rev = (t - GRA["start"]) / 2.4 if t < GRA["start"] + 2.4 else 1.0
            fold = ss(GRA["hold_end"], GRA["fold"], t)
            alpha = 1.0 - ss(GRA["fold"] - 0.1, GRA["fold"] + 0.3, t)
            tx, ty = P(*self._arch_pos(1), 0.3, cam)
            h = self.put_text(img, glowbuf, "gra", PW.EXPRESSIONS[1]["lines"], 64, IVORY, PW.COLORS["Gratitude"],
                              CX, 375, max(rev, 0), alpha, label="Gratitude", label_col=PW.COLORS["Gratitude"],
                              fold=fold, fold_to=(tx, ty))
            if h:
                heads.append((h[0], h[1], PW.COLORS["Gratitude"]))

    # ---- needles and the signature
    def overlay(self, pic, t, cam, heads, beat):
        ov = Image.new("RGBA", pic.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for n, (x, y, thread) in enumerate(heads[:8]):
            dip = 14.0 * beat           # the needle punches through the cloth on every beat
            L = 95.0
            ang = math.radians(-52.0)
            tx, ty = x + 4, y + dip * 0.4
            ex, ey = tx - L * math.cos(ang), ty + L * math.sin(ang) - dip
            tc = rgb8(thread, 230)
            d.line([(ex, ey)] + [(ex + (ex - 40 - ex) * u + 30 * math.sin(u * 3.1), ey + (-60 - ey) * u ** 1.3)
                                 for u in np.linspace(0.05, 1, 20)], fill=tc, width=2)
            d.line([(tx, ty), (ex, ey)], fill=(70, 70, 78, 255), width=6)
            d.line([(tx, ty), (ex, ey)], fill=(214, 216, 222, 255), width=4)
            r = 4 + 6 * beat
            d.ellipse((tx - r, ty - r, tx + r, ty + r), fill=(255, 248, 225, int(120 + 120 * beat)))
        pic.paste(ov, (0, 0), ov)
        self.cards.corner(pic, t)


# ------------------------------------------------------------------------------------------------- outputs
def tc(x):
    f = int(round(x * FPS))
    return f"{f // (3600 * FPS):02d}:{f // (60 * FPS) % 60:02d}:{f // FPS % 60:02d}:{f % FPS:02d}"


def story_events():
    names = ["Title card: the song title forms from star particles", "Favor falls as gold", "Blessings overflow", "Wind spreads Mother's love",
             "Lights bloom on the mountains", "The brother lights lamps for others", "The olive tree grows",
             "The sister lifts a fallen light", "Compliment", "Bridegroom and bride", "Gratitude",
             "A soul comes home", "The lampstand is lit", "Fine linen unfurls", "Good deeds rise as gold",
             "Blue, red and gold yarns embroider the curtain", "Glory: the garland of nine hearts shines", "Music ends, calm hold"]
    times = [T["title"][0], T["favor"], T["blessings"], T["wind"], T["spread"], T["brother"], T["olive"], T["sister"],
             CMP["start"], T["bride"], GRA["start"], T["soul"], T["lamp"], T["linen"], T["deeds"], T["yarns"],
             T["glory"], MUSIC]
    ev = list(zip(names, times))
    ev += [("Bridegroom and bride meet", T["meet"]), ("Mother's answer", T["answer"]),
           ("Compliment star flares", STAR9_FLARE), ("Gratitude star lit, arch complete", STAR2_LIT),
           ("Home in the light", T["home"]), ("Curtain opens (climax); the Earth appears", T["open"]),
           ("The nine lights circle the Earth", T["open"] + 0.6), ("The Earth becomes the emblem", T["open"] + 5.6),
           ("End card settled", T["open"] + 10.2), ("End of hold", TOTAL)]
    return sorted(ev, key=lambda e: e[1])


def write_cues(out):
    os.makedirs(out, exist_ok=True)
    ev = story_events()
    with open(os.path.join(out, "film-cues.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["name", "start_seconds", "start_timecode_60fps"])
        for n, s in ev:
            w.writerow([n, f"{s:.3f}", tc(s)])
    secs = [(s["name"], float(s["start"])) for s in M.sections]
    with open(os.path.join(out, "cues.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["name", "start_seconds", "start_timecode_60fps"])
        for n, x in secs:
            w.writerow([n, f"{x:.4f}", tc(x)])
    lines = ['"""Suggested live section cues for Song 8 (measured music sync; unverified until reviewed)."""',
             "# Source: 08 Out of Heaven, Favor From God (ensemble, backdrop timing).mp3",
             f"TOTAL = {MUSIC}", "CUES = ["] + [f"    ({n!r}, {x}, None)," for n, x in secs] + ["]",
             "STORY = ["] + [f"    ({n!r}, {round(x, 3)})," for n, x in ev] + ["]", ""]
    with open(os.path.join(out, "cues.py"), "w") as fh:
        fh.write("\n".join(lines))
    print("wrote cues to", out, len(ev), "story events,", len(secs), "sections")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--out", default="")
    ap.add_argument("--cues", default="")
    ap.add_argument("--plan", action="store_true")
    a = ap.parse_args()
    if a.plan:
        for n, s in story_events():
            print(f"{s:8.3f}  {n}")
        return
    if a.cues:
        write_cues(a.cues)
        return
    R = Renderer()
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
