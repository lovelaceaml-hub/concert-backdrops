"""Song 05, God Bless You!: "The Sunrise Pond of Blessing" (concert bible design, approved 2026-12-02).

Design: project-docs/concert-bible/songs/s05.md. A prayer for someone else is like the sunrise: it reaches a bowed,
closed bud on a dark pond, lifts it, and opens it into a bright face of light, and once one flower is open its light
passes on until the whole pond blooms. Sunrise from the last stars to clear morning. No people, no arch of lights.

Rendering: soft luminous painting drawn fresh for this film (gradients, glow, mist, mirror water, lotus sprites),
pure numpy and Pillow. The file follows engine/paper.py's song interface (TOTAL, FPS, RECORDING, draw(P, t) painting
into P.img, floats 0..1 at P.k times 1920x1080), so the existing cloud render job renders it unchanged; none of the
paper look is used.

Music (engine/music_react_s05.py, numbers measured from the concert recording): cohesive, not an effect for every
sound. The beat and phrasing carry the gentle bob of flowers and light; downbeats open petal rings and land the
camera moves; the strings move the mist and ripples; the piano lets golden pollen drift from the open flowers; the
choir's sung blessings travel as light across the water; the few big drum hits step the sunrise; loudness raises
the sun and widens the light. The climax lands on the loudest measured hit (2:20.5).

Expression words (exact campaign wording and colours): Encouragement at each prayer, Consideration at each "how can
I help", Respect as the sister's tender voice is heard. Times come from the music sync (engine/songs/s05_full_times.py,
numbers only; no lyrics are stored).
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import music_react_s05 as MR
import paper as PP
from songs import s05_full_times as TM
from songs import s05_pond_cards as CARDS2D

FPS = 30               # the cloud job sets OUT_FPS=60
HOLD = 15.0
MUSIC = TM.DURATION
TOTAL = round(MUSIC + HOLD, 3)
RECORDING = "05 God Bless You! (concert recording).m4a"
W, H = 1920, 1080
R = MR.React(fallback_times=TM)
V1, V2 = TM.VERSES
FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "fonts")

NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
COLOR = {"Encouragement": "#9E6AF6", "Consideration": "#EE62A6", "Respect": "#667AF6"}
GLOWC = {"Encouragement": "#9E6AF6", "Consideration": "#EE62A6", "Respect": "#97A5FA"}
PHRASE = {
    "Encouragement": ["“I’ll pray (or root) for you.", "Everything will go well.”"],
    "Respect": ["“I’d love to hear more", "about your thoughts.”"],
    "Consideration": ["“Can I give you a hand", "with anything?”"],
}


# ================================================================= small tools

def rgb(h):
    if not isinstance(h, str):
        return np.asarray(h, np.float32)
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def mixc(a, b, k):
    return rgb(a) * (1 - k) + rgb(b) * k


def ss(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


def window(t, a, b, fi=0.6, fo=0.6):
    return ss(a - fi, a, t) * (1.0 - ss(b, b + fo, t))


def rnd(i, k=0.0):
    v = math.sin(i * 12.9898 + k * 78.233 + 0.5) * 43758.5453
    return v - math.floor(v)


def next_beat(t, down=False):
    src = R.downs if down else R.beats
    i = int(np.searchsorted(src, t, side="left"))
    return float(src[min(i, len(src) - 1)])


def beats_from(a, n, down=False):
    src = R.downs if down else R.beats
    out = [float(x) for x in src[src >= a][:n]]
    while len(out) < n:
        out.append((out[-1] if out else a) + 0.62)
    return out


def stepped(t, keys, down=True, tau=0.12):
    """A value that changes in steps right after the (down)beats, following piecewise linear keys [(t, v)]: the
    picture moves on the music rather than drifting."""
    def f(x):
        if x <= keys[0][0]:
            return keys[0][1]
        for (a, va), (b, vb) in zip(keys, keys[1:]):
            if x <= b:
                return lerp(va, vb, (x - a) / (b - a))
        return keys[-1][1]
    src = R.downs if down else R.beats
    i = int(np.searchsorted(src, t, side="right")) - 1
    if i < 0 or t > MUSIC:
        return f(t)
    b0 = float(src[i])
    b1 = float(src[i + 1]) if i + 1 < len(src) else b0 + 2.5
    return lerp(f(b0), f(b1), 1 - math.exp(-max(t - b0, 0) / tau))


# ================================================================= the timeline (seconds of the recording)

T = dict(
    dawn_line=13.92,                          # the first line of gold, on the downbeat that opens the story
    v1=V1["start"], bless=[V1["bless1"], V1["bless2"], V2["bless1"], V2["bless2"]],
    e1=V1["hands"], e1_lift=V1["pray"], face=V1["face_line"], love=V1["love"],
    c1=V1["help"], c1_meet=V1["blessed"], fill=V1["fill"], fruit=V1["fruit"],
    inter=V1["end"], v2=V2["start"], e2=V2["hands"], e2_col=V2["pray"],
    r=V2["face_line"], r_end=V2["love"] - 0.2, c2=V2["help"], c2_meet=V2["blessed"],
    bloom=V2["fill"], end=MUSIC,
)
_c = R.curves.get("swell")
_peak = 140.5 if _c is None else (int(np.argmax(_c[13300:14800])) + 13300) / 100.0
T["climax"] = R.nearest("kick", _peak, 0.3, 0.3)
T["gather"] = next_beat(V2["end"] - 0.6, down=True)       # the world starts gathering into the light (ending)
# the shared bookends (Anthony's references): the Earth appears as the music resolves, the nine lights circle it,
# on the last downbeat it becomes the emblem's globe, and the end card is whole before the music ends
T["earth"] = T["gather"]
T["morph"] = float(R.downs[-1])
T["done"] = T["morph"] + 1.6
T["title"] = (0.8, 6.9)
CORNER = [(106.0, 113.5), (124.5, 131.5)]                  # the camera is on the right then; the bottom left is clear

CARDS = [
    dict(name="Encouragement", t_in=T["e1"] + 0.3, t_out=T["face"] - 0.5, src="L0"),
    dict(name="Consideration", t_in=T["c1"] + 0.2, t_out=58.6, src="L1"),
    dict(name="Encouragement", t_in=T["e2"] + 0.3, t_out=T["r"] - 0.4, src="sky"),
    dict(name="Respect", t_in=T["r"] + 0.4, t_out=T["r_end"], src="L2"),
    dict(name="Consideration", t_in=T["c2"] + 0.2, t_out=128.4, src="L2"),
]
for c in CARDS:
    n = sum(len(l.split(" ")) for l in PHRASE[c["name"]])
    bt = beats_from(c["t_in"], (n + 1) // 2)
    c["times"] = [bt[i // 2] + 0.16 * (i % 2) for i in range(n)]      # two words on each beat
    c["whole"] = max(c["times"]) + 0.5
    assert c["t_out"] - c["whole"] >= 2.5, c

# scenes (for the show cues and the light's colour); the camera and the palette change with them
SECTIONS = [(0.0, "Title card"), (10.0, "Pre-dawn pond"), (T["v1"] - 0.3, "A bowed bud"),
            (T["e1"] - 0.3, "Encouragement"), (T["face"] - 0.3, "A face of light"), (T["c1"] - 0.3, "Consideration"),
            (T["fill"] - 2.0, "Golden pollen"), (T["inter"], "The mist lifts"), (T["v2"] - 0.3, "Passing it on"),
            (T["e2"] - 0.3, "Encouragement again"), (T["r"] - 0.3, "Respect"), (T["c2"] - 0.3, "Consideration again"),
            (T["bloom"] - 0.3, "The pond blooms"), (T["gather"] - 0.3, "Gathering into the world"),
            (MUSIC, "Calm hold")]
NAMES = [n for _, n in SECTIONS]


# ================================================================= the light (sunrise)

def sunrise(t):
    """0 the last stars, 0.25 the first gold line, 0.45 the sun's edge, 0.6 the sun clear, 1 full morning."""
    keys = [(0.0, 0.0), (10.0, 0.04), (T["dawn_line"], 0.22), (T["e1"], 0.30), (T["e1_lift"], 0.40),
            (T["face"], 0.50), (T["love"], 0.60), (T["inter"], 0.68), (T["v2"], 0.76), (T["r"], 0.84),
            (T["bloom"], 0.90), (T["climax"], 1.0), (TOTAL, 1.0)]
    return stepped(t, keys, down=True, tau=0.4)


PAL = [  # sunrise, (top, upper, low sky, horizon), water (near, far)
    (0.00, ("#16133C", "#2E2464", "#5B3A7E", "#8A527E"), ("#14123A", "#3B2F66")),
    (0.22, ("#1E1B4E", "#4A2F78", "#B5658E", "#F3A27A"), ("#18173E", "#4C3A72")),
    (0.45, ("#3E3F8F", "#9C6FA8", "#F2A08A", "#FFD49A"), ("#3A3C80", "#B07898")),
    (0.70, ("#4F86D6", "#B79AC6", "#FFB894", "#FFD9A6"), ("#6874B4", "#E9AE94")),
    (1.00, ("#4B8EE0", "#9CC4EE", "#FFD6A8", "#FFE4B4"), ("#5F7FC8", "#E8C8A6")),
]
# the light of each section's expression washes the sky gently (prayer violet, help rose, listening periwinkle)
TINTS = [(T["e1"], T["face"], "#9E6AF6", 0.16), (T["c1"], T["fill"], "#EE62A6", 0.12),
         (T["e2"], T["r"], "#9E6AF6", 0.14), (T["r"], T["r_end"], "#97A5FA", 0.18), (T["c2"], T["bloom"], "#EE62A6", 0.10)]


def palette(t):
    s = sunrise(t)
    for (a, sa, wa), (b, sb, wb) in zip(PAL, PAL[1:]):
        if s <= b:
            u = (s - a) / (b - a)
            sky = [mixc(x, y, u) for x, y in zip(sa, sb)]
            wat = [mixc(x, y, u) for x, y in zip(wa, wb)]
            break
    else:
        sky, wat = [rgb(x) for x in PAL[-1][1]], [rgb(x) for x in PAL[-1][2]]
    for a, b, c, k in TINTS:
        w = window(t, a, b, 1.5, 1.5) * k
        if w > 0:
            sky[1] = sky[1] * (1 - w) + rgb(c) * w
            sky[2] = sky[2] * (1 - w * 0.6) + rgb(c) * w * 0.6
    return sky, wat


# ================================================================= camera

CAM = [  # (time, x offset, y offset, zoom): always moving, the big moves on the builds and the climax
    (0.0, 0, 30, 1.00), (T["dawn_line"], 0, 0, 1.03), (T["v1"], 160, -10, 1.08), (T["e1"], 230, -30, 1.15),
    (T["face"], 210, -50, 1.12), (T["c1"], 150, -20, 1.10), (T["c1_meet"], 120, -10, 1.12), (T["fill"], 60, -40, 1.06),
    (T["inter"], 0, -70, 1.00), (T["inter"] + 6, 0, -40, 1.02), (T["v2"], -140, -10, 1.07), (T["e2"], -200, -20, 1.12),
    (T["r"], -230, -30, 1.16), (T["c2"], -170, -10, 1.10), (T["c2_meet"], -200, -20, 1.12), (T["bloom"], 0, 0, 1.03),
    (T["climax"] - 0.6, 0, 20, 1.06), (T["climax"] + 3.0, 0, 90, 1.02), (T["gather"], 0, 70, 1.00), (MUSIC, 0, 40, 1.00),
    (TOTAL, 0, 20, 1.00),
]


def camera(t):
    for (ta, xa, ya, za), (tb, xb, yb, zb) in zip(CAM, CAM[1:]):
        if t <= tb:
            u = ss(ta, tb, t)
            x, y, z = lerp(xa, xb, u), lerp(ya, yb, u), lerp(za, zb, u)
            break
    else:
        x, y, z = CAM[-1][1:]
    # never still: a slow breathing drift on top
    x += 14 * math.sin(2 * math.pi * t / 31.0) + 6 * math.sin(2 * math.pi * t / 13.0 + 1.0)
    y += 5 * math.sin(2 * math.pi * t / 19.0 + 0.4)
    z += 0.006 * math.sin(2 * math.pi * t / 23.0)
    return x, y, z


HORIZON = 590.0


class View:
    def __init__(self, t, k):
        self.ox, self.oy, self.z = camera(t)
        self.k = k

    def depth(self, y):
        """How near a point on the water is (0 the horizon, 1 the bottom of the frame)."""
        return min(max((y - HORIZON) / (H - HORIZON), 0.0), 1.2)

    def pt(self, x, y, d=None):
        d = self.depth(y) * 0.8 + 0.2 if d is None else d
        z = 1.0 + (self.z - 1.0) * d
        return ((x - 960.0) * z + 960.0 + self.ox * d) * self.k, ((y - 560.0) * z + 560.0 + self.oy * d) * self.k

    def scale(self, y, d=None):
        d = self.depth(y) * 0.8 + 0.2 if d is None else d
        return (1.0 + (self.z - 1.0) * d) * self.k

    def horizon(self):
        return self.pt(960, HORIZON, 0.12)[1]


# ================================================================= painting primitives

_GAUSS = {}


def _gauss(r):
    """A soft round light sprite of radius r pixels (cached by size)."""
    q = max(2, int(round(r)))
    if q not in _GAUSS:
        n = int(q * 3) * 2 + 1
        y, x = np.mgrid[0:n, 0:n].astype(np.float32) - n // 2
        _GAUSS[q] = np.exp(-(x * x + y * y) / (2.0 * q * q))
        if len(_GAUSS) > 200:
            _GAUSS.pop(next(iter(_GAUSS)))
    return _GAUSS[q]


def glow(img, x, y, r, col, k):
    if k <= 0.003 or r < 1:
        return
    g = _gauss(r)
    n = g.shape[0]
    x0, y0 = int(round(x)) - n // 2, int(round(y)) - n // 2
    hh, ww = img.shape[:2]
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + n, ww), min(y0 + n, hh)
    if X1 <= X0 or Y1 <= Y0:
        return
    img[Y0:Y1, X0:X1] += g[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None] * (rgb(col) * k)


def splat(img, xs, ys, col, a):
    """Small additive sparkles (pixel coordinates)."""
    xs, ys = np.asarray(xs, np.float32), np.asarray(ys, np.float32)
    hh, ww = img.shape[:2]
    ok = (xs > 1) & (xs < ww - 2) & (ys > 1) & (ys < hh - 2)
    if not np.any(ok):
        return
    xs, ys = xs[ok], ys[ok]
    a = (np.asarray(a, np.float32) * np.ones(len(ok), np.float32))[ok]
    c = np.asarray(col, np.float32)
    c = c[ok] if c.ndim == 2 else np.broadcast_to(c, (len(xs), 3))
    xi, yi = xs.astype(np.int32), ys.astype(np.int32)
    fx, fy = xs - xi, ys - yi
    for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        np.add.at(img, (yi + dy, xi + dx), (w * a)[:, None] * c)


def fill_poly(img, polys, col, alpha=1.0, blur=0.0):
    """Antialiased polygons (pixel coordinates), only over their own box."""
    pts = np.concatenate([np.asarray(p, np.float64) for p in polys])
    pad = int(blur * 3) + 2
    hh, ww = img.shape[:2]
    x0, y0 = max(int(pts[:, 0].min()) - pad, 0), max(int(pts[:, 1].min()) - pad, 0)
    x1, y1 = min(int(pts[:, 0].max()) + pad + 1, ww), min(int(pts[:, 1].max()) + pad + 1, hh)
    if x1 - x0 < 2 or y1 - y0 < 2 or alpha <= 0.003:
        return
    m = Image.new("L", ((x1 - x0) * 2, (y1 - y0) * 2), 0)
    d = ImageDraw.Draw(m)
    for p in polys:
        d.polygon([((float(a) - x0) * 2, (float(b) - y0) * 2) for a, b in p], fill=255)
    m = m.resize((x1 - x0, y1 - y0), Image.BOX)
    if blur > 0:
        m = m.filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(m, np.float32)[..., None] / 255.0 * alpha
    reg = img[y0:y1, x0:x1]
    reg[:] = reg * (1 - a) + rgb(col) * a


def ellipse(cx, cy, rx, ry, n=64, notch=None):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    pts = np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)
    if notch is not None:
        keep = np.abs(((a - notch) + math.pi) % (2 * math.pi) - math.pi) > 0.22
        pts = np.concatenate([[[cx, cy]], pts[keep]])
    return pts


def ring_poly(cx, cy, rx, ry, w, n=96):
    a = np.linspace(0, 2 * math.pi, n)
    o = np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)
    i = np.stack([cx + (rx - w) * np.cos(a[::-1]), cy + max(ry - w * ry / max(rx, 1), 0.5) * np.sin(a[::-1])], 1)
    return np.concatenate([o, i])


def composite(img, rgba, x, y):
    """Lays an RGBA float sprite with its top left at pixel (x, y)."""
    h_, w_ = rgba.shape[:2]
    x0, y0 = int(round(x)), int(round(y))
    hh, ww = img.shape[:2]
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w_, ww), min(y0 + h_, hh)
    if X1 <= X0 or Y1 <= Y0:
        return
    s = rgba[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    a = s[..., 3:4]
    reg = img[Y0:Y1, X0:X1]
    reg[:] = reg * (1 - a) + s[..., :3] * a


# ================================================================= the lotus

_LOTUS = {}


def _petal(cx, cy, length, width, ang, n=20):
    """A pointed lotus petal from its base along angle ang (0 = up): widest a third of the way up, a sharp tip."""
    u = np.linspace(0, 1, n)
    prof = np.sin(np.pi * np.clip(u, 0, 1) ** 0.85) ** 0.8                 # narrow base, full body, soft point
    x = np.concatenate([width * prof, -width * prof[::-1]])
    y = np.concatenate([-length * u, -length * u[::-1]])
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + a * c - b * s, cy + a * s + b * c) for a, b in zip(x, y)]


def lotus_sprite(size, open_k, bow, face, tint, glow_k):
    """A lotus seen from the side as an RGBA float sprite (cached by quantised state): a back row, a middle row
    and a front cup of pointed petals rising from a short base, a golden seed head inside. Returns the sprite and
    the offset of the point where it sits on the water."""
    q = (int(size), round(open_k * 20), round(bow * 10), round(face * 8), tint, round(glow_k * 6))
    if q in _LOTUS:
        return _LOTUS[q]
    size, open_k, bow, face, glow_k = q[0], q[1] / 20, q[2] / 10, q[3] / 8, q[5] / 6
    S = 3
    n = int(size * 2.6)
    cx, cy = n / 2, n * 0.70
    im = Image.new("RGBA", (n * S, n * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tc = rgb(tint)
    base_ang = bow * 0.95 + face * 0.22

    def col(v, a=255):
        return tuple(int(x * 255) for x in np.clip(v, 0, 1)) + (a,)

    # (spread at full bloom, count, length, width, how dark, base half-width)
    rows = [(0.30 + 1.05 * open_k, 8, 0.78, 0.17, 0.30, 0.10), (0.18 + 0.75 * open_k, 7, 0.92, 0.19, 0.12, 0.08),
            (0.08 + 0.45 * open_k, 4, 0.80, 0.20, -0.05, 0.12)]
    for ri, (spread, cnt, L, wd, shade, bw) in enumerate(rows):
        if ri == 2 and open_k > 0.35:     # the seed head sits inside the cup, behind the front petals
            r = size * 0.13 * S
            hx = cx * S + math.sin(base_ang) * size * 0.28 * S
            hy = cy * S - math.cos(base_ang) * size * 0.28 * S
            d.ellipse([hx - r, hy - r * 0.55, hx + r, hy + r * 0.55], fill=col(np.array([0.98, 0.80, 0.30]), int(255 * min(1, (open_k - 0.35) * 3))))
        for i in range(cnt):
            u = (i + 0.5) / cnt - 0.5
            closed = (-0.13, -0.10, -0.16)[ri]                             # a bud: the petals' tips meet
            ang = base_ang + u * 2.0 * lerp(closed, spread, open_k ** 0.8)
            bx = cx * S + u * 2 * bw * size * S * math.cos(base_ang)
            by = cy * S + u * 2 * bw * size * S * math.sin(base_ang)
            outer = tc * 0.70 + 0.30 - shade * 0.30
            Lc = L * (0.80 + 0.20 * open_k) if ri != 1 else L * (0.86 + 0.14 * open_k)   # a bud's petals close evenly
            p = _petal(bx, by, size * Lc * S, size * wd * (0.95 + 0.05 * open_k) * S, ang)
            d.polygon(p, fill=col(outer))
            # a lighter inner face and a coloured tip
            p2 = _petal(bx, by, size * L * 0.78 * S, size * wd * 0.45 * S, ang)
            d.polygon(p2, fill=col(np.clip(tc * 0.2 + 0.85, 0, 1), 200))
    im = im.resize((n, n), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255.0
    rgbp = a[..., :3]
    al = a[..., 3:4]
    if glow_k > 0:     # the flower's own light: a soft halo and a warm heart
        halo = Image.fromarray((al[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(size * 0.18))
        h = np.asarray(halo, np.float32)[..., None] / 255.0 * 0.5 * glow_k
        warm = np.clip(tc * 0.4 + np.array([0.7, 0.62, 0.45], np.float32), 0, 1)
        rgbp = rgbp * al + warm * h * (1 - al)
        al2 = al + h * (1 - al)
        rgbp = rgbp / np.maximum(al2, 1e-6)
        al = al2
        rgbp = rgbp + (1 - rgbp) * 0.22 * glow_k * al
    out = (np.dstack([rgbp, al]).astype(np.float32), cx, cy)
    if len(_LOTUS) > 400:
        _LOTUS.pop(next(iter(_LOTUS)))
    _LOTUS[q] = out
    return out


# ================================================================= the pond and its flowers

# lotuses: name, x, y (on the water), size, base tint. L0 the bowed bud (verse 1), L1 the little bud that needs
# help, L2 the shy bud (verse 2); the rest bloom in the nine colours at the climax.
LOTUS = [
    ("L0", 330, 862, 150, "#FFE7B0"), ("L1", 600, 930, 92, "#F6A6C8"), ("L2", 1610, 872, 140, "#B8C2FF"),
    ("a", 760, 748, 70, NINE[0]), ("b", 1020, 700, 48, NINE[1]), ("c", 1215, 780, 88, NINE[2]),
    ("d", 900, 818, 76, NINE[3]), ("e", 1410, 742, 64, NINE[4]), ("f", 240, 708, 48, NINE[5]),
    ("g", 1760, 726, 56, NINE[6]), ("h", 1120, 958, 120, NINE[7]), ("i", 760, 1000, 124, NINE[8]),
    ("j", 470, 790, 60, NINE[1]), ("k", 1320, 860, 84, NINE[3]),
]
PADS = [(330, 884, 170), (600, 948, 105), (1610, 896, 160), (760, 762, 84), (1020, 710, 58), (1215, 800, 106),
        (900, 836, 92), (1410, 756, 78), (240, 718, 58), (1760, 738, 68), (1120, 984, 140), (760, 1026, 146),
        (470, 804, 72), (1320, 880, 100), (1680, 930, 80), (540, 866, 60)]
CLIMAX_RINGS = sorted(LOTUS[3:], key=lambda l: abs(l[1] - 960) + abs(l[2] - 830))


def lotus_state(name, t):
    """open, bow, face (toward the light or the one who speaks), glow."""
    if name == "L0":
        bow = 0.85 * (1 - ss(T["e1_lift"], T["e1_lift"] + 3.0, t))
        op = stepped(t, [(0, 0.0), (T["face"], 0.0), (T["face"] + 9.0, 1.0)], down=True, tau=0.3)
        face = 0.7 * (1 - window(t, T["r"] + 1.0, T["r_end"], 1.0, 1.5)) + 0.9 * window(t, T["r"] + 1.0, T["r_end"], 1.0, 1.5)
        gl = 0.25 * ss(T["e1_lift"], T["face"], t) + 0.75 * op
        return op, bow, face * op, gl
    if name == "L1":
        op = stepped(t, [(0, 0.0), (T["c1_meet"] - 1.0, 0.0), (T["c1_meet"] + 5.0, 1.0)], down=True, tau=0.3)
        sway = 0.25 * math.sin(4 * t) * window(t, T["c1"], T["c1_meet"], 0.5, 1.0)
        return op, max(sway, 0.0), (-0.6 + 0.8 * op), 0.7 * op
    if name == "L2":
        if t < T["inter"]:
            return 0.0, 0.55, 0.0, 0.0
        bow = 0.55 * (1 - ss(T["e2_col"], T["e2_col"] + 3.0, t))
        op = stepped(t, [(0, 0.0), (T["r"] - 0.2, 0.0), (T["r"] + 6.0, 1.0)], down=True, tau=0.3)
        return op, bow, -0.5 * op, 0.25 * ss(T["e2_col"], T["r"], t) + 0.75 * op
    # the others: closed until the pond blooms, ring after ring on the downbeats; facing the light, or the sister
    k = [l[0] for l in CLIMAX_RINGS].index(name)
    tb = beats_from(T["bloom"] + 0.2, 12, down=False)[min(k, 11)]
    early = {"d": T["fill"] + 2.0, "j": T["fill"] + 4.5, "c": T["v2"] + 1.0, "k": T["c2_meet"] + 1.0}
    if name in early:
        tb = next_beat(early[name], down=True)
    op = ss(tb, tb + 1.6, t)
    x = [l for l in LOTUS if l[0] == name][0][1]
    face_sun = (960 - x) / 1400
    listen = window(t, T["r"] + 1.0, T["r_end"], 1.0, 1.5)
    face = lerp(face_sun, (1610 - x) / 900, listen)
    return op, 0.0, face * max(op, 0.3), 0.6 * op


# ================================================================= background textures (made once)

_TEX = {}


def textures(k):
    if k in _TEX:
        return _TEX[k]
    rng = np.random.default_rng(4)
    w, hw = int(W * k), int((H - HORIZON + 160) * k)
    # glints on the water (twice the frame wide, scrolled)
    im = Image.new("L", (w * 2, hw), 0)
    d = ImageDraw.Draw(im)
    for _ in range(2600):
        y = hw * rng.random() ** 1.5
        dep = y / hw
        L = (5 + 46 * dep) * k * rng.uniform(0.4, 1.2)
        x = rng.uniform(0, w * 2)
        d.line([(x - L, y), (x + L, y)], fill=int(110 + 145 * rng.random()), width=max(1, int((1 + 3 * dep) * k)))
    glints = np.asarray(im.filter(ImageFilter.GaussianBlur(0.8 * k)), np.float32) / 255.0
    # mist bands
    mist = Image.new("L", (w * 2, int(260 * k)), 0)
    d = ImageDraw.Draw(mist)
    for _ in range(40):
        cx, cy = rng.uniform(0, w * 2), rng.uniform(0.3, 0.7) * mist.height
        rx, ry = rng.uniform(200, 520) * k, rng.uniform(25, 70) * k
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=int(rng.uniform(60, 140)))
    mist = np.asarray(mist.filter(ImageFilter.GaussianBlur(40 * k)), np.float32) / 255.0
    mist *= np.clip(np.sin(np.linspace(0, np.pi, mist.shape[0], dtype=np.float32)), 0, 1)[:, None] ** 1.5   # soft top and bottom
    # stars
    n = 420
    stars = np.stack([rng.uniform(0, W, n), (rng.uniform(0, 1, n) ** 1.3) * (HORIZON - 60), rng.uniform(0.3, 1.0, n),
                      rng.uniform(0, 2 * np.pi, n)], 1)
    # a fan of sun rays (as a field of angles, rotated by the time)
    _TEX[k] = dict(glints=glints, mist=mist, stars=stars)
    return _TEX[k]


# ================================================================= the words

_FONT = {}


def font(name, size):
    key = (name, int(size))
    if key not in _FONT:
        _FONT[key] = ImageFont.truetype(os.path.join(FONTS, name), int(size))
    return _FONT[key]


def draw_text(img, s, fname, size, x, y, col, alpha, halo_col, halo_k, anchor="ms"):
    """Text with a soft halo for reading over any sky (pixel coordinates)."""
    if alpha <= 0.01:
        return
    f = font(fname, size)
    bb = f.getbbox(s, anchor=anchor)
    pad = int(size * 0.5)
    x0, y0 = int(x + bb[0]) - pad, int(y + bb[1]) - pad
    w_, h_ = int(bb[2] - bb[0]) + 2 * pad, int(bb[3] - bb[1]) + 2 * pad
    m = Image.new("L", (w_, h_), 0)
    ImageDraw.Draw(m).text((x - x0, y - y0), s, font=f, fill=255, anchor=anchor)
    a = np.asarray(m, np.float32) / 255.0
    hh, ww = img.shape[:2]
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w_, ww), min(y0 + h_, hh)
    if X1 <= X0 or Y1 <= Y0:
        return
    sub = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
    reg = img[Y0:Y1, X0:X1]
    if halo_k > 0:
        hb = np.asarray(m.filter(ImageFilter.GaussianBlur(size * 0.22)), np.float32) / 255.0
        hm = np.clip(hb * 1.6, 0, 1)[sub][..., None] * halo_k * alpha
        reg[:] = reg * (1 - hm) + rgb(halo_col) * hm
    am = a[sub][..., None] * alpha
    reg[:] = reg * (1 - am) + rgb(col) * am


# ================================================================= the frame

def draw(P, t):
    k = P.k
    img = P.img
    hh, ww = img.shape[:2]
    V = View(t, k)
    sky, wat = palette(t)
    s = sunrise(t)
    hy = V.horizon()
    loud = R.curve("swell", t) if t < MUSIC else 0.2
    beat = R.beat(t) if t < MUSIC else 0.0
    # ---- the sky (a gradient that follows the sunrise and the section's light)
    yy = np.arange(hh, dtype=np.float32)
    stops_y = [0, hy * 0.42, hy * 0.80, hy]
    for c in range(3):
        img[:, :, c] = np.interp(yy, stops_y, [sky[0][c], sky[1][c], sky[2][c], sky[3][c]])[:, None]
    bright = 1.0 + 0.05 * loud
    img[: int(hy)] *= bright
    tex = textures(k)
    # the last stars (they fade with the dawn; they twinkle with the harp and high strings)
    st = tex["stars"]
    sa = (1 - ss(0.05, 0.42, s)) * st[:, 2] * (0.7 + 0.3 * np.sin(2.1 * t + st[:, 3]) + 0.25 * R.env("harp", t))
    sx = (st[:, 0] - 960) * V.z + 960 + V.ox * 0.08
    sy = st[:, 1] + V.oy * 0.08
    splat(img, sx * k, sy * k, np.array([1.0, 0.97, 0.92], np.float32), sa * 0.85)
    # ---- the sun: below the horizon at first, then rising with the music's sunrise steps
    sun_x = lerp(960.0, 1500.0, ss(T["gather"], T["done"], t))      # it moves aside for the emblem
    sun_y = lerp(HORIZON + 70, 250, ss(0.36, 1.0, s))
    kick = R.hit("kick", t, 0.35, 0.45) if t < MUSIC else 0.0
    gx, gy = V.pt(sun_x, sun_y, 0.1)
    hz = ss(0.12, 0.30, s)
    # the horizon glow (the first line of gold)
    band = np.exp(-((yy - hy) / (26 * k + 60 * k * s)) ** 2)[:, None] * np.exp(-((np.arange(ww) - gx) / (700 * k + 700 * k * s)) ** 2)[None, :]
    img += band[..., None] * (mixc("#FFB070", "#FFD9A0", s) * (0.45 * hz * (1 - 0.4 * s) + 0.2 * loud * hz))[None, None, :]
    if s > 0.3:
        glow(img, gx, gy, (120 + 50 * loud) * k, mixc("#FF9E6A", "#FFD69A", s), 0.22 + 0.2 * kick)
        glow(img, gx, gy, (55 + 10 * loud) * k, "#FFF1D0", 0.9)
        r = (52 + 3 * kick) * k
        if gy - r < hy:
            disc = ellipse(gx, gy, r, r, n=72)
            fill_poly(img, [disc], np.array([1.7, 1.55, 1.25], np.float32), 1.0)
    # rays: on the sunrise steps, the bright face (verse 1) and the climax
    rk = 0.35 * window(t, T["face"], T["c1"], 1.0, 3.0) + 0.75 * window(t, T["climax"] - 0.05, T["gather"], 0.15, 3.0) \
        + 0.25 * window(t, T["e2_col"] - 0.5, T["r"], 0.6, 1.5)
    if rk > 0.01:
        lay = Image.new("L", (ww, hh), 0)
        d = ImageDraw.Draw(lay)
        rot = 0.03 * t
        L = 2400 * k
        for i in range(28):
            a = rot + i * 2 * math.pi / 28
            w_ = 0.03 + 0.02 * (i % 3)
            d.polygon([(gx, gy), (gx + L * math.cos(a - w_), gy + L * math.sin(a - w_)),
                       (gx + L * math.cos(a + w_), gy + L * math.sin(a + w_))], fill=70 + 50 * (i % 2))
        m = np.asarray(lay.resize((ww // 4, hh // 4)).filter(ImageFilter.GaussianBlur(4)).resize((ww, hh), Image.BILINEAR),
                       np.float32)[..., None] / 255.0
        img[:] = 1 - (1 - img) * (1 - m * rk * (0.7 + 0.5 * loud) * np.array([1.0, 0.85, 0.55], np.float32))
    # ---- the far shores
    for (cx, cy, rx, ry, dd) in ((420, HORIZON + 6, 760, 30, 0.12), (1520, HORIZON + 8, 640, 24, 0.12)):
        x, y = V.pt(cx, cy, dd)
        col = mixc(sky[3] * 0.5 + sky[2] * 0.3, "#2A2550", 0.55 * (1 - s))
        fill_poly(img, [ellipse(x, y, rx * k * V.z, ry * k, n=90)], col * 0.85 + 0.05, 0.9)
    # ---- the water: its own gradient, then the sky mirrored and softened into it
    iy = int(hy)
    if iy < hh:
        wy = np.linspace(0, 1, hh - iy, dtype=np.float32)
        for c in range(3):
            img[iy:, :, c] = (wat[1][c] * (1 - wy) + wat[0][c] * wy)[:, None]
        h2 = min(iy, hh - iy)
        above = img[iy - h2:iy][::-1]
        small = Image.fromarray((np.clip(above, 0, 1) * 255).astype(np.uint8)).resize((ww // 8, max(h2 // 8, 1)), Image.BILINEAR)
        small = small.filter(ImageFilter.GaussianBlur(1.2)).resize((ww, h2), Image.BILINEAR)
        refl = np.asarray(small, np.float32) / 255.0
        st_k = 0.55 + 0.25 * window(t, T["e1"] + 0.8, T["face"], 1.0, 1.5) + 0.25 * window(t, T["r"], T["r_end"], 1, 1)
        fade = np.linspace(1.0, 0.25, h2, dtype=np.float32)[:, None, None] * st_k
        img[iy:iy + h2] = img[iy:iy + h2] * (1 - fade) + refl * fade
        # the sun's path of light on the water
        rows = np.arange(hh - iy, dtype=np.float32)
        width = (40 + 0.9 * rows) * k * (0.6 + s)
        colx = np.arange(ww, dtype=np.float32)
        path = np.exp(-((colx[None, :] - gx) / width[:, None]) ** 2) * (0.25 + 0.75 * s)
        g = tex["glints"]
        off = int((18 * t * k + V.ox * 0.5) % (g.shape[1] - ww))
        gl = g[:hh - iy, off:off + ww]
        if gl.shape[0] < hh - iy:
            gl = np.pad(gl, ((0, hh - iy - gl.shape[0]), (0, 0)))
        still = max(window(t, T["e1"] + 0.8, T["face"], 1.0, 1.5), window(t, T["r"] + 0.5, T["r_end"], 1.0, 1.0))
        amt = (0.12 + 0.6 * path) * (1 - 0.7 * still) * (0.8 + 0.4 * R.env("bass", t) + 0.3 * beat)
        lightc = mixc("#F7B98E", "#FFF2D0", s)
        img[iy:] = 1 - (1 - img[iy:]) * (1 - (gl * amt)[..., None] * lightc)
    # ---- mist (thick before dawn, lifting in the interlude; it rolls with the strings)
    mk = 0.55 * (1 - ss(0.2, 0.7, s)) + 0.22 * window(t, T["inter"] - 1, T["inter"] + 5, 1.0, 4.0) + 0.04
    mk *= 1 - ss(T["climax"], T["climax"] + 2.0, t) * 0.7
    strings = R.env("low", t) + R.env("mid", t)
    mt = tex["mist"]
    moff = int((10 * t + 12 * strings * 3 + V.ox * 0.4) * k % (mt.shape[1] - ww))
    my0 = int(hy - mt.shape[0] * 0.55)
    if mk > 0.01:
        Y0, Y1 = max(my0, 0), min(my0 + mt.shape[0], hh)
        mm = mt[Y0 - my0:Y1 - my0, moff:moff + ww][..., None] * mk
        img[Y0:Y1] = img[Y0:Y1] * (1 - mm) + mixc("#C9A6C8", "#FFF4EC", s) * mm
    # ---- ripples: from the bowed bud's weight, the sister's voice, and each blessing that reaches a flower
    rings = []
    for tb in T["bless"]:
        u = t - (tb + 1.6)
        if 0 <= u < 2.2:
            tgt = (330, 862) if tb < 80 else (1610, 872)
            rings.append((tgt, u / 2.2, "#FFE6B0"))
    if T["r"] <= t < T["r_end"] + 2:
        for j, tv in enumerate(R.hits_in("choir", T["r"] + 0.3, T["r_end"])[0][:10]):
            u = (t - tv) / 2.6
            if 0 <= u < 1:
                rings.append(((1610, 872), u, "#B8C2FF"))
        for j, tv in enumerate(beats_from(T["r"] + 0.5, 14, down=True)):
            u = (t - tv) / 2.6
            if 0 <= u < 1 and tv < T["r_end"]:
                rings.append(((1610, 872), u, "#B8C2FF"))
    if t < MUSIC:      # a soft ring on each downbeat from the centre of the pond (the pulse of the music)
        i = int(np.searchsorted(R.downs, t, side="right"))
        for db in R.downs[max(0, i - 2):i]:
            u = (t - db) / 2.4
            if 0 <= u < 1:
                rings.append(((960, 820), u, "#FFF2DC"))
    for (cx, cy), u, col in rings:
        x, y = V.pt(cx, cy)
        sc = V.scale(cy)
        rx = (40 + 520 * u) * sc
        fill_poly(img, [ring_poly(x, y, rx, rx * 0.16, 3.5 * sc)], col, 0.55 * (1 - u) * (1 - 0.0))
    # ---- pads and flowers, far to near
    items = [("pad", p[1], p) for p in PADS] + [("lotus", l[2], l) for l in LOTUS]
    # Consideration: little pads drift together into a path of light, one per beat
    paths = []
    for (t0, a, b, n) in ((T["c1"] + 0.2, (330, 880), (600, 944), 4), (T["c2"] + 0.2, (1300, 900), (1610, 892), 4),
                          (T["c2"] + 0.5, (1900, 940), (1610, 892), 3)):
        bts = beats_from(t0, n)
        for i in range(n):
            u = (i + 1) / (n + 1)
            px, py = lerp(a[0], b[0], u), lerp(a[1], b[1], u) + 8 * math.sin(math.pi * u)
            arr = ss(bts[i] - 1.2, bts[i], t)
            if arr <= 0:
                continue
            fromx = px + (240 if b[0] > a[0] else -240) * (1 - arr) * (1 if i % 2 else -1)
            gone = ss(T["fill"] + 6, T["fill"] + 10, t) if t0 < 80 else ss(T["bloom"] + 4, T["bloom"] + 8, t)
            items.append(("step", py, (fromx, py, 44 + 6 * (i % 2), arr * (1 - gone), bts[i])))
    items.sort(key=lambda q: q[1])
    for kind, _, it in items:
        if kind == "pad":
            cx, cy, r = it
            x, y = V.pt(cx, cy + 2 * math.sin(1.3 * t + cx))
            sc = V.scale(cy)
            pc = mixc("#24456A", "#3F7D6B", ss(0.3, 0.7, s))
            fill_poly(img, [ellipse(x, y, r * sc, r * sc * 0.26, notch=0.6 + 0.3 * rnd(cx))], pc, 1.0)
            fill_poly(img, [ellipse(x - r * sc * 0.08, y - r * sc * 0.04, r * sc * 0.8, r * sc * 0.17, notch=0.6)],
                      mixc(pc, mixc("#6E8FB4", "#BFE0B0", s), 0.4), 0.55)
        elif kind == "step":
            cx, cy, r, a, tb = it
            if a <= 0.01:
                continue
            x, y = V.pt(cx, cy)
            sc = V.scale(cy)
            fill_poly(img, [ellipse(x, y, r * sc, r * sc * 0.27, notch=1.0)], mixc("#6FB08A", "#F6A6C8", 0.45), a)
            fill_poly(img, [ellipse(x, y - r * sc * 0.03, r * sc * 0.7, r * sc * 0.15)], "#FFE0EC", 0.5 * a)
            glow(img, x, y, 34 * sc, "#FFC8DC", (0.25 + 0.5 * math.exp(-max(t - tb, 0) / 0.6)) * a)
        else:
            name, cx, cy, size, tint = it
            op, bow, face, gk = lotus_state(name, t)
            bob = (2.5 + 3.0 * beat) * math.sin(1.7 * t + cx * 0.01)
            sc = V.scale(cy)
            sz = size * sc * (1 + 0.02 * beat * op)
            spr, ax, ay = lotus_sprite(max(sz, 4), op, bow, face, tint if name in ("L0", "L1", "L2") else
                                       ("#F3C6D6" if op < 0.3 else tint), gk)
            x, y = V.pt(cx, cy + bob)
            if gk > 0.05:
                glow(img, x, y - sz * 0.4, sz * 0.9, mixc(tint, "#FFF1C9", 0.5), 0.22 * gk)
            composite(img, spr, x - ax, y - ay)
            if name == "L0":      # the heavy dark drop that weighs it down, which becomes a jewel when lifted
                lift = ss(T["e1_lift"], T["e1_lift"] + 2.5, t)
                dx = x + sz * 0.55 * (1 - lift) - 4
                dy = y - sz * 0.15 - lift * sz * 1.4
                col = mixc("#3E3D66", "#FFFFFF", lift)
                fill_poly(img, [ellipse(dx, dy, sz * 0.22, sz * 0.26)], col, 0.95 * (1 - ss(T["face"], T["face"] + 2, t)))
                if lift > 0:
                    glow(img, dx, dy, sz * 0.5, "#D8C8FF", 0.8 * lift * (1 - ss(T["face"], T["face"] + 2, t)))
    # ---- light that travels: blessings from the horizon (verse 1) or from the open flowers (verse 2)
    for j, tb in enumerate(T["bless"]):
        u = (t - tb) / 1.6
        if 0 <= u <= 1:
            if tb < 80:
                a, b = (960, HORIZON), (330, 820)
            else:
                a, b = (330, 830), (1610, 840)
            for m in range(10):
                v = max(u - m * 0.03, 0)
                px, py = lerp(a[0], b[0], v), lerp(a[1], b[1], v) - 160 * math.sin(math.pi * v)
                x, y = V.pt(px, py, 0.5)
                glow(img, x, y, (14 - m) * k, "#FFE3A0", 0.9 * (1 - m / 10))
    # Encouragement again: a column of light from the sun down into the shy bud
    ck = window(t, T["e2_col"] - 1.0, T["r"], 1.2, 1.5)
    if ck > 0.01:
        x1, y1 = V.pt(1610, 860)
        for m in range(26):
            v = m / 25
            glow(img, lerp(gx, x1, v), lerp(gy, y1, v), (30 + 10 * math.sin(6 * t + m)) * k, "#D8C4FF", 0.18 * ck)
    # golden pollen drifting up from the open flowers on the piano phrases
    pts_x, pts_y, pa = [], [], []
    for name, cx, cy, size, tint in LOTUS:
        op = lotus_state(name, t)[0]
        if op < 0.6:
            continue
        x, y = V.pt(cx, cy)
        for j in range(10):
            ph = (t * 0.22 + rnd(j, cx)) % 1.0
            pts_x.append(x + (rnd(j, cy) - 0.5) * size * 1.2 * k + 20 * k * math.sin(2 * t + j))
            pts_y.append(y - size * 0.4 * k - ph * 380 * k)
            pa.append((1 - ph) * op * (0.35 + 0.65 * R.env("piano", t)))
    if pts_x:
        splat(img, pts_x, pts_y, np.array([1.0, 0.86, 0.5], np.float32), np.array(pa) * 0.9)
    # the climax: petals of light lift into the air in the nine colours
    ck = ss(T["climax"] - 0.1, T["climax"] + 0.4, t) * (1 - ss(T["gather"] + 2, T["gather"] + 6, t))
    if ck > 0.01:
        n = 380
        i = np.arange(n)
        ph = ((t - T["climax"]) * 0.12 + (np.sin(i * 7.31) * 999) % 1.0) % 1.0
        px = ((np.sin(i * 3.7) * 4567) % 1.0) * W + 40 * np.sin(t + i)
        py = 1000 - ph * 900
        gat = ss(T["gather"], T["gather"] + 4.0, t)
        px = px + (960 - px) * gat
        py = py + (CARDS2D.EMB_C[1] - py) * gat
        cols = np.stack([rgb(NINE[j % 9]) for j in range(n)]) * 0.7 + 0.35
        x, y = V.pt(0, 0, 0.3)
        X = (px - 960) * V.z * k + 960 * k + V.ox * 0.3 * k
        Y = py * k + V.oy * 0.3 * k
        splat(img, X, Y, cols, ck * (1 - ph) * 1.4)
        for j in range(0, n, 5):      # every fifth one is a larger soft petal of light
            glow(img, X[j], Y[j], (5 + 4 * ((j // 5) % 3)) * k, NINE[j % 9], 0.9 * ck * (1 - ph[j]))
        glow(img, gx, gy, 300 * k, "#FFF3D8", 0.35 * math.exp(-max(t - T["climax"], 0) / 0.8))
    # ---- the words (screen space, upper middle, never over a flower)
    bright_sky = s > 0.6
    for c in CARDS:
        if t < c["t_in"] - 0.4 or t > c["t_out"] + 1.2:
            continue
        name, col = c["name"], COLOR[c["name"]]
        out = ss(c["t_out"], c["t_out"] + 1.0, t)
        a = 1 - out
        lab = "  ".join(name.upper())
        textc = mixc(col, "#1E1B4E", 0.25) if bright_sky else mixc(col, "#FFFFFF", 0.55)
        haloc = "#FFF8EE" if bright_sky else "#120F30"
        draw_text(img, lab, "jost-latin-500-normal.ttf", 26 * k, 960 * k, (150 - 20 * out) * k, textc,
                  a * ss(c["t_in"] - 0.4, c["t_in"] + 0.3, t), haloc, 0.55)
        words = [w for l in PHRASE[name] for w in l.split(" ")]
        lines = [l.split(" ") for l in PHRASE[name]]
        f = font("cormorant-garamond-latin-600-italic.ttf", int(54 * k))
        sp = f.getlength(" ")
        slots = []
        for li, ws in enumerate(lines):
            wid = [f.getlength(w) for w in ws]
            x = 960 * k - (sum(wid) + sp * (len(ws) - 1)) / 2
            for w, ww_ in zip(ws, wid):
                slots.append((x + ww_ / 2, (218 + 62 * li) * k))
                x += ww_ + sp
        srcs = {"L0": V.pt(330, 800), "L1": V.pt(600, 900), "L2": V.pt(1610, 820), "sky": (gx, gy)}
        sxp, syp = srcs[c["src"]]
        for i, (w, (tx, ty)) in enumerate(zip(words, slots)):
            u = ss(c["times"][i] - 0.6, c["times"][i], t)
            if u <= 0:
                continue
            e = 1 - (1 - u) ** 3
            x, y = lerp(sxp, tx, e), lerp(syp, ty, e) - 40 * k * math.sin(math.pi * e)
            y -= 20 * k * out
            pc = mixc("#FFFFFF", col, 0.25) if not bright_sky else mixc(col, "#2A1E5A", 0.15)
            draw_text(img, w, "cormorant-garamond-latin-600-italic.ttf", int(54 * k * (0.5 + 0.5 * e)), x, y, pc,
                      a * min(1, u * 1.5), haloc, 0.6)
            if u < 1:
                glow(img, x, y - 16 * k, 18 * k, GLOWC[name], 0.5 * (1 - u))
    # ---- the gathering (handed to the shared ending): the light of the pond rises toward one point
    gk = ss(T["gather"], T["gather"] + 4.0, t) * (1 - ss(T["morph"], T["done"], t))
    if gk > 0:
        glow(img, 960 * k, CARDS2D.EMB_C[1] * k, 140 * k, "#FFF0C8", 0.4 * gk)
    # ---- the shared bookends: the title card in the last of the night, the corner logo, the Earth and the emblem
    CARDS2D.draw_night_sky(P, t, R, 10.6)
    CARDS2D.draw_title_card(P, t, R, *T["title"])
    nine = [l for l in LOTUS if l[0] not in ("L0", "L1", "L2")][:9]

    def start(i):
        x, y = V.pt(nine[i][1], nine[i][2] - nine[i][3] * 0.3)
        return x / k, y / k - 14
    CARDS2D.orbit_lights(P, t, R, T, start)
    CARDS2D.draw_world_to_emblem(P, t, R, T)
    CARDS2D.draw_end_card(P, t, T)
    CARDS2D.draw_corner(P, t, CORNER)
    # the first frames come out of the title card's night
    if t < 0.6:
        img *= ss(0.0, 0.6, t)
    # highlights roll off softly (never a flat clipped white); nothing undefined ever reaches the picture
    np.nan_to_num(img, copy=False, nan=0.5, posinf=1.0, neginf=0.0)
    np.minimum(img, 4.0, out=img)
    hi = img > 0.82
    img[hi] = 0.82 + 0.18 * (1 - np.exp(-(img[hi] - 0.82) / 0.18))
