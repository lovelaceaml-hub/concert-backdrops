"""Song 05, God Bless You!: "Good Morning, Square" (concert bible design, campaign redesign, approved 2026-12-02).

Design: project-docs/concert-bible/songs/s05.md. At sunrise in a small town square, one warm "How are you?" from the
corner bakery starts the morning: wherever a kind word lands, the sun arrives with it (the street lamp there hands
its light to the sun, the morning light sweeps down that front, the awning unrolls, the next ring of the carnation
garden opens), and the blessings pass between the everyday places people meet until the whole square, then places
everywhere in many languages, then the whole world wakes in peace. Mother's Love and Peace Day campaign look: warm
cream light, carnations, blossoms and leaves, kind-word bubbles, the heart that holds the globe. No people.

Rendering: soft luminous painting, pure numpy and Pillow, following engine/paper.py's song interface (TOTAL, FPS,
RECORDING, draw(P, t) painting into P.img, floats 0..1 at P.k times 1920x1080), so the cloud render job renders it
unchanged. The building fronts are painted once into a wide panorama (a night look, a morning look, the warm window
light, and each pixel's building and height), so each frame only mixes them by where the morning has reached.

Music (engine/music_react_s05.py, numbers measured from the concert recording): cohesive, not an effect for every
sound. Beat and phrasing sway the trees and flowers and bob the bubbles; downbeats carry the sunlight onto the next
front, unroll awnings, open garden rings and land the camera moves; the choir carries the big expression bubbles;
the piano opens blossoms; strings move the breeze and the petals; the few big drum hits step the sunrise; loudness
raises the sun and the warmth. The climax lands on the loudest measured hit (about 2:20.5).

Expressions (exact campaign wording and colours): Greeting, Encouragement, Consideration and Compliment, each large
in a cream speech bubble for at least 4 s. Times from the music sync (engine/songs/s05_full_times.py, numbers only).
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import music_react_s05 as MR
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
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "fonts")
CJK = [p for p in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
                   "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc") if os.path.exists(p)]

NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
EXPR = {   # the campaign's exact wording and colours (engine/p3d/words.py)
    "Greeting": (["“How are you?”"], "#EA5A5E"),
    "Encouragement": (["“I’ll pray (or root) for you.", "Everything will go well.”"], "#9E6AF6"),
    "Consideration": (["“Can I give you a hand", "with anything?”"], "#EE62A6"),
    "Compliment": (["“You’re amazing.", "You’re doing great!”"], "#364E96"),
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
    """A value that changes in steps right after the (down)beats, following piecewise linear keys [(t, v)]."""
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
    v1=V1["start"], b1=V1["bless1"], b2=V1["bless2"], e1=V1["hands"], pray1=V1["pray"], face1=V1["face_line"],
    love1=V1["love"], c1=V1["help"], meet1=V1["blessed"], fill1=V1["fill"], fruit1=V1["fruit"], inter=V1["end"],
    v2=V2["start"], b3=V2["bless1"], b4=V2["bless2"], e2=V2["hands"], comp=V2["face_line"], love2=V2["love"],
    c2=V2["help"], meet2=V2["blessed"], bloom=V2["fill"], end=MUSIC,
)
_c = R.curves.get("swell")
_peak = 140.5 if _c is None else (int(np.argmax(_c[13300:14800])) + 13300) / 100.0
T["climax"] = R.nearest("kick", _peak, 0.3, 0.3)
T["gather"] = next_beat(V2["end"] - 0.6, down=True)
T["earth"] = T["gather"]
T["morph"] = float(R.downs[-1])
T["done"] = T["morph"] + 1.6
T["title"] = (0.8, 6.9)
T["sun_up"] = T["face1"]                       # the sun clears the rooftops on the first big swell (0:35.6)
CORNER = [(76.0, 83.5), (124.0, 131.0)]        # calm stretches with the bottom left clear

# ---- the square: building fronts (world x0, x1, height, awning colour, gable roof, front colour)
GY = 652.0                                      # where the fronts meet the square
BUILD = [
    ("Flower shop", -520, -220, 330, "#EE62A6", True, "#F3D6C8"),
    ("Bakery", -220, 180, 380, "#EA5A5E", False, "#F6E1C6"),
    ("Cafe", 180, 500, 300, "#5ABA5A", True, "#EEDFCF"),
    ("Library", 500, 900, 430, None, False, "#F2D9C2"),
    ("School", 900, 1290, 360, None, True, "#EADBD2"),
    ("Bookshop", 1290, 1570, 330, "#F2B25E", False, "#F5E3CB"),
    ("Corner shop", 1570, 1880, 400, "#62B2FA", True, "#F4D9C6"),
    ("Bus stop row", 1880, 2200, 340, "#9E6AF6", False, "#EFE2CE"),
    ("Post office", 2200, 2460, 380, "#F6CE46", True, "#F3DCCB"),
]
NB = len(BUILD)
IDX = {b[0]: i for i, b in enumerate(BUILD)}
PX0, PX1 = -560.0, 2500.0                       # the panorama's world range
LAMPS = [(-60, "Bakery"), (360, "Cafe"), (700, "Library"), (1100, "School"), (1460, "Bookshop"), (1730, "Corner shop"),
         (2040, "Bus stop row"), (2330, "Post office"), (-380, "Flower shop")]
TREES = [(-300, 704), (520, 700), (1290, 702), (1880, 704)]
GARDEN = (960.0, 900.0, 470.0, 118.0)           # centre, radii (world)
BUS = (2040.0, 735.0)                           # the bus stop shelter on the square


def _bt(a, down=True):
    return next_beat(a, down)


# when each kind word reaches each front (the morning sweeps down it from the roof, on the downbeats)
SWEEP = {
    "Bakery": _bt(T["v1"]), "Cafe": _bt(T["b2"] + 0.6), "Library": _bt(T["face1"] + 0.5),
    "School": _bt(T["face1"] + 3.0), "Flower shop": _bt(T["face1"] + 5.5), "Bus stop row": _bt(T["meet1"]),
    "Bookshop": _bt(T["fill1"]), "Corner shop": _bt(T["fruit1"]), "Post office": _bt(T["inter"] + 3.0),
}
# the window light comes on just before the morning reaches a front (someone is already up)
LIT = {n: max(v - 2.6, 10.6) for n, v in SWEEP.items()}
LIT["Bakery"] = 10.8
RINGS = [_bt(T["v1"] + 1.5), _bt(T["face1"] + 2.0), _bt(T["fill1"] - 0.5), _bt(T["comp"] + 0.8), _bt(T["bloom"])]

# ---- the big expression bubbles: name, in, out, the place they rise from, the place they are given to
CARDS = [
    dict(name="Greeting", t_in=T["v1"] + 0.3, t_out=T["b2"] + 0.4, src="Bakery", dst="Cafe"),
    dict(name="Encouragement", t_in=T["e1"] + 0.3, t_out=T["face1"] - 0.4, src="Cafe", dst="Library"),
    dict(name="Consideration", t_in=T["c1"] + 0.2, t_out=T["meet1"] + 0.8, src="Library", dst="Bus stop row"),
    dict(name="Encouragement", t_in=T["e2"] + 0.3, t_out=T["comp"] - 0.6, src="Flower shop", dst="School"),
    dict(name="Compliment", t_in=T["comp"] + 0.3, t_out=T["love2"] - 0.2, src="School", dst="Bookshop"),
    dict(name="Consideration", t_in=T["c2"] + 0.2, t_out=T["meet2"] + 3.0, src="Corner shop", dst="Bakery"),
]
for c in CARDS:
    lines = EXPR[c["name"]][0]
    n = len(lines)
    bt = beats_from(c["t_in"] + 0.5, n + 1)
    c["lines_at"] = bt[:n]
    c["whole"] = bt[n - 1] + 0.4
    assert c["t_out"] - c["whole"] >= 4.0, (c["name"], c["t_out"] - c["whole"])

# ---- small kind words between the places, in other languages (no English song words; campaign phrases)
SMALL = [  # (time, text, colour, from, to, needs CJK)
    (T["inter"] + 0.8, "¿Cómo estás?", "#EA5A5E", "Bakery", "Library", False),
    (T["inter"] + 2.2, "잘 지냈어요?", "#EA5A5E", "School", "Cafe", True),
    (T["inter"] + 3.6, "Cheer up!", "#9E6AF6", "Bookshop", "Corner shop", False),
    (T["inter"] + 5.0, "お元気ですか?", "#EA5A5E", "Post office", "Bus stop row", True),
    (T["inter"] + 6.4, "Ça va ?", "#EA5A5E", "Flower shop", "Bakery", False),
    (T["v2"] + 0.2, "Bless you", "#EE62A6", "Cafe", "Flower shop", False),
    (T["b3"] + 0.2, "Dios te bendiga", "#EE62A6", "Bakery", "School", False),
    (T["b4"] + 0.2, "축복해요", "#EE62A6", "Library", "Corner shop", True),
    (T["meet2"] + 0.4, "Gracias", "#F2B25E", "Bus stop row", "Library", False),
    (T["meet2"] + 2.4, "고마워요", "#F2B25E", "Cafe", "Bookshop", True),
    (T["fruit1"] + 0.5, "Merci", "#F2B25E", "Corner shop", "Cafe", False),
    (T["bloom"] + 2.0, "Obrigado", "#F2B25E", "School", "Post office", False),
    (T["bloom"] + 4.5, "Grazie", "#F2B25E", "Flower shop", "School", False),
]

SECTIONS = [(0.0, "Title card"), (10.0, "The square before dawn"), (T["v1"] - 0.3, "Greeting from the bakery"),
            (T["e1"] - 0.3, "Encouragement"), (T["face1"] - 0.3, "The sun clears the rooftops"),
            (T["c1"] - 0.3, "Consideration"), (T["fill1"] - 2.0, "Blossoms open"),
            (T["inter"], "Kind words in many languages"), (T["v2"] - 0.3, "Passing it on"),
            (T["e2"] - 0.3, "Encouragement again"), (T["comp"] - 0.3, "Compliment"),
            (T["c2"] - 0.3, "Consideration again"), (T["bloom"] - 0.3, "The garden blooms"),
            (T["gather"] - 0.3, "Gathering into the world"), (MUSIC, "Calm hold")]
NAMES = [n for _, n in SECTIONS]


# ================================================================= the light (sunrise)

def sunrise(t):
    """0 the last stars, 0.3 rose dawn, 0.55 the sun's edge, 0.65 the sun clear of the roofs, 1 full morning."""
    keys = [(0.0, 0.02), (10.0, 0.08), (T["v1"], 0.22), (T["e1"], 0.32), (T["pray1"], 0.44), (T["face1"], 0.62),
            (T["love1"], 0.68), (T["fill1"], 0.74), (T["inter"], 0.80), (T["v2"], 0.84), (T["comp"], 0.90),
            (T["bloom"], 0.95), (T["climax"], 1.0), (TOTAL, 1.0)]
    return stepped(t, keys, down=True, tau=0.4)


PAL = [  # sunrise -> sky (top, upper, low, at the roofs)
    (0.00, ("#1E1B4E", "#2F2C62", "#5B4680", "#8A5E8A")),
    (0.25, ("#2F2C62", "#6A5590", "#C98EA2", "#F0B4A0")),
    (0.50, ("#4F5FA8", "#A784B4", "#F2AE98", "#FFD8AE")),
    (0.70, ("#7FA6E2", "#CFB6CE", "#FFD2B4", "#FFE6C2")),
    (1.00, ("#8FB4E8", "#C8DAF2", "#FFE8D2", "#FFF4DE")),
]
TINTS = [(T["e1"], T["face1"], "#9E6AF6", 0.16), (T["c1"], T["meet1"], "#EE62A6", 0.10),
         (T["e2"], T["comp"], "#9E6AF6", 0.12), (T["comp"], T["love2"], "#8C9FEA", 0.10),
         (T["c2"], T["meet2"], "#EE62A6", 0.08)]


def palette(t):
    s = sunrise(t)
    for (a, sa), (b, sb) in zip(PAL, PAL[1:]):
        if s <= b:
            u = (s - a) / (b - a)
            sky = [mixc(x, y, u) for x, y in zip(sa, sb)]
            break
    else:
        sky = [rgb(x) for x in PAL[-1][1]]
    for a, b, c, k in TINTS:
        w = window(t, a, b, 1.5, 1.5) * k
        if w > 0:
            sky[1] = sky[1] * (1 - w) + rgb(c) * w
            sky[2] = sky[2] * (1 - w * 0.6) + rgb(c) * w * 0.6
    return sky, s


# ================================================================= camera

def _bx(name):
    b = BUILD[IDX[name]]
    return (b[1] + b[2]) / 2


CAM = [  # (time, look-at world x, y offset, zoom): always moving, landing on the music
    (0.0, 960, 40, 1.00), (10.0, 900, 20, 1.02), (T["v1"], 420, 0, 1.06), (T["b2"], 470, -10, 1.08),
    (T["e1"], 420, -20, 1.12), (T["face1"], 560, -10, 1.06), (T["love1"], 900, 0, 1.04), (T["c1"], 1200, -10, 1.08),
    (T["meet1"], 1550, -10, 1.10), (T["fill1"], 1300, 0, 1.06), (T["fruit1"], 1250, -20, 1.04),
    (T["inter"], 1000, -40, 1.00), (T["inter"] + 7, 960, 60, 0.98), (T["v2"], 500, 10, 1.04), (T["e2"], 700, -10, 1.08),
    (T["comp"], 960, -20, 1.06), (T["love2"], 1100, 0, 1.04), (T["c2"], 1500, -10, 1.08), (T["meet2"], 900, 0, 1.06),
    (T["bloom"], 960, 30, 1.02), (T["climax"] - 0.6, 960, 50, 1.04), (T["climax"] + 3.0, 960, 150, 1.00),
    (T["gather"], 960, 160, 0.98), (MUSIC, 960, 120, 0.98), (TOTAL, 960, 100, 0.98),
]


def camera(t):
    for (ta, xa, ya, za), (tb, xb, yb, zb) in zip(CAM, CAM[1:]):
        if t <= tb:
            u = ss(ta, tb, t)
            x, y, z = lerp(xa, xb, u), lerp(ya, yb, u), lerp(za, zb, u)
            break
    else:
        x, y, z = CAM[-1][1:]
    x += 16 * math.sin(2 * math.pi * t / 29.0) + 6 * math.sin(2 * math.pi * t / 11.0 + 1.0)
    y += 5 * math.sin(2 * math.pi * t / 17.0 + 0.4)
    z += 0.006 * math.sin(2 * math.pi * t / 23.0)
    return x, y, z


class View:
    """A gentle 2.5D camera: things further back (the sky, the fronts) move less than the square in front."""
    def __init__(self, t, k):
        self.cx, self.oy, self.z = camera(t)
        self.k = k

    def d(self, y):
        """Parallax depth of a point on the square (0.5 at the fronts, 1 at the bottom of the frame)."""
        return 0.5 + 0.5 * min(max((y - GY) / (H - GY), 0.0), 1.2)

    def pt(self, x, y, d=None):
        d = self.d(y) if d is None else d
        z = 1.0 + (self.z - 1.0) * d
        px = (x - 960.0) * z + 960.0 - (self.cx - 960.0) * d
        py = (y - 560.0) * z + 560.0 + self.oy * d
        return px * self.k, py * self.k

    def scale(self, y, d=None):
        d = self.d(y) if d is None else d
        return (1.0 + (self.z - 1.0) * d) * self.k


# ================================================================= painting primitives

_GAUSS = {}


def _gauss(r):
    q = max(2, int(round(r)))
    if q in _GAUSS:
        return _GAUSS[q]
    n = int(q * 3) * 2 + 1
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) - n // 2
    g = np.exp(-(x * x + y * y) / (2.0 * q * q))
    if q <= 96:                  # only small sprites are kept; the big sun glows (up to ~130 MiB at 4K) are not
        _GAUSS[q] = g
        if len(_GAUSS) > 200:
            _GAUSS.pop(next(iter(_GAUSS)))
    return g


def glow(img, x, y, r, col, k, sx=1.0, sy=1.0):
    if k <= 0.003 or r < 1:
        return
    if sx != 1.0 or sy != 1.0:
        rr = int(r * 3)
        x0, x1 = int(max(x - rr * sx, 0)), int(min(x + rr * sx, img.shape[1]))
        y0, y1 = int(max(y - rr * sy, 0)), int(min(y + rr * sy, img.shape[0]))
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.ogrid[y0:y1, x0:x1]
        g = np.exp(-(((xx - x) / sx) ** 2 + ((yy - y) / sy) ** 2) / (2 * r * r)).astype(np.float32)
        img[y0:y1, x0:x1] += g[..., None] * (rgb(col) * k)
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
    if not polys or alpha <= 0.003:
        return
    pts = np.concatenate([np.asarray(p, np.float64) for p in polys])
    pad = int(blur * 3) + 2
    hh, ww = img.shape[:2]
    x0, y0 = max(int(pts[:, 0].min()) - pad, 0), max(int(pts[:, 1].min()) - pad, 0)
    x1, y1 = min(int(pts[:, 0].max()) + pad + 1, ww), min(int(pts[:, 1].max()) + pad + 1, hh)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    m = Image.new("L", ((x1 - x0) * 2, (y1 - y0) * 2), 0)
    d = ImageDraw.Draw(m)
    for p in polys:
        if len(p) >= 3:
            d.polygon([((float(a) - x0) * 2, (float(b) - y0) * 2) for a, b in p], fill=255)
    m = m.resize((x1 - x0, y1 - y0), Image.BOX)
    if blur > 0:
        m = m.filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(m, np.float32)[..., None] / 255.0 * alpha
    reg = img[y0:y1, x0:x1]
    reg[:] = reg * (1 - a) + rgb(col) * a


def ellipse(cx, cy, rx, ry, n=48):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)


def petal(cx, cy, length, width, ang, n=10):
    t = np.linspace(0, math.pi, n)
    x = np.concatenate([width * np.sin(t), -width * np.sin(t[::-1])])
    y = np.concatenate([-length * (1 - np.cos(t)) / 2, -length * (1 - np.cos(t[::-1])) / 2])
    c, s = math.cos(ang), math.sin(ang)
    return np.stack([cx + x * c - y * s, cy + x * s + y * c], 1)


def carnation_polys(x, y, r, seed):
    """A ruffled carnation as three rings of frilled petals (outer first)."""
    out = []
    for ring, (rr, n) in enumerate(((1.0, 8), (0.7, 6), (0.42, 4))):
        ps = []
        for i in range(n):
            a = 2 * math.pi * i / n + ring * 0.4 + 0.3 * rnd(seed, i)
            tt = np.linspace(-0.6, 0.6, 9)
            fr = 1 + 0.18 * np.sin(tt * 30 + i + seed)
            px = x + r * rr * fr * np.sin(a + tt) * 1.1
            py = y - r * rr * fr * np.cos(a + tt) * 0.62
            ps.append(np.concatenate([[[x, y]], np.stack([px, py], 1)]))
        out.append(ps)
    return out


# ================================================================= the fronts (painted once per scale)

_PAN = {}


def panorama(k):
    """The building fronts as one wide painting: night look, morning look, warm window light (additive), alpha,
    and for each pixel its building and its height up the front (0 at the square, 1 at the roof)."""
    if k in _PAN:
        return _PAN[k]
    sc = k * 1.12                         # a little extra resolution for the camera's push-ins
    pw, ph = int((PX1 - PX0) * sc), int((GY + 20) * sc)

    def P(x, y):
        return ((x - PX0) * sc, y * sc)
    layers = {n: Image.new("RGB", (pw, ph), (0, 0, 0)) for n in ("night", "day", "lit")}
    alpha = Image.new("L", (pw, ph), 0)
    bid = Image.new("L", (pw, ph), 255)
    yrel = np.zeros((ph, pw), np.float32)
    dn, dd, dl, da, db = (ImageDraw.Draw(layers["night"]), ImageDraw.Draw(layers["day"]),
                          ImageDraw.Draw(layers["lit"]), ImageDraw.Draw(alpha), ImageDraw.Draw(bid))

    def c8(c):
        return tuple(int(max(0, min(1, v)) * 255) for v in rgb(c))
    rng = np.random.default_rng(5)
    for i, (name, x0, x1, h, aw, gable, front) in enumerate(BUILD):
        top = GY - h
        night_wall = mixc(front, "#3C3668", 0.72)
        roof_n, roof_d = mixc("#5A3A58", "#2A2448", 0.4), mixc(front, "#B8705E", 0.55)
        body = [P(x0, GY + 20), P(x1, GY + 20), P(x1, top), P(x0, top)]
        rh = (x1 - x0) * 0.32 if gable else 16
        roof = ([P(x0 - 10, top + 2), P(x1 + 10, top + 2), P((x0 + x1) / 2, top - rh)] if gable else
                [P(x0 - 8, top + 2), P(x1 + 8, top + 2), P(x1 + 8, top - rh), P(x0 - 8, top - rh)])
        for poly, cn, cd in ((body, night_wall, front), (roof, roof_n, roof_d)):
            dn.polygon(poly, fill=c8(cn))
            dd.polygon(poly, fill=c8(cd))
            da.polygon(poly, fill=255)
            db.polygon(poly, fill=i)
        y_top = top - rh
        r0, r1 = int(max(y_top * sc, 0)), int((GY + 20) * sc)
        c0, c1 = int((x0 - PX0) * sc), int((x1 - PX0) * sc)
        yy = (GY - np.arange(r0, r1) / sc) / (GY - y_top)
        yrel[r0:r1, c0:c1] = np.clip(yy, 0, 1)[:, None]
        # cornice and window rows
        n = max(2, int((x1 - x0) // 78))
        floors = 2 + int(h > 340)
        fh = (h - 120) / floors
        for f in range(floors):
            for j in range(n):
                cx = x0 + (x1 - x0) * (j + 0.5) / n
                cy = GY - 120 - fh * (f + 0.5)
                ww, wh = 30, min(46, fh * 0.55)
                win = [P(cx - ww / 2, cy + wh / 2), P(cx + ww / 2, cy + wh / 2), P(cx + ww / 2, cy - wh / 2),
                       P(cx - ww / 2, cy - wh / 2)]
                dn.polygon(win, fill=c8(mixc(night_wall, "#1C1A3C", 0.5)))
                dd.polygon(win, fill=c8(mixc("#BFD6F0", front, 0.25)))
                warm = mixc("#FFC27A", "#FFE1A8", rng.random())
                dl.polygon(win, fill=c8(warm * (0.55 + 0.45 * rng.random())))
                sill = [P(cx - ww / 2 - 5, cy + wh / 2), P(cx + ww / 2 + 5, cy + wh / 2),
                        P(cx + ww / 2 + 5, cy + wh / 2 + 5), P(cx - ww / 2 - 5, cy + wh / 2 + 5)]
                dn.polygon(sill, fill=c8(mixc(night_wall, "#000000", 0.25)))
                dd.polygon(sill, fill=c8(mixc(front, "#8A6A60", 0.35)))
                if f == 0 and j % 2 == 0:       # a few carnations on the first floor sills
                    for q in range(3):
                        fx = cx - 9 + 9 * q
                        for cc, cl in ((dn, "#6A3A5A"), (dd, NINE[(i + q) % 9] if q != 1 else "#EA5A5E")):
                            cc.ellipse([P(fx - 4, cy + wh / 2 - 6), P(fx + 4, cy + wh / 2 + 1)], fill=c8(cl))
        # the shop front (ground floor)
        sx0, sx1 = x0 + 18, x1 - 18
        shop = [P(sx0, GY + 20), P(sx1, GY + 20), P(sx1, GY - 82), P(sx0, GY - 82)]
        dn.polygon(shop, fill=c8(mixc(night_wall, "#1C1A3C", 0.55)))
        dd.polygon(shop, fill=c8(mixc("#CFE0F2", front, 0.3)))
        dl.polygon(shop, fill=c8(mixc("#FFB870", "#FFD9A6", 0.5)))
        door_x = sx1 - 40 if i % 2 else sx0 + 40
        door = [P(door_x - 16, GY + 20), P(door_x + 16, GY + 20), P(door_x + 16, GY - 70), P(door_x - 16, GY - 70)]
        dn.polygon(door, fill=c8("#2A2448"))
        dd.polygon(door, fill=c8(mixc(front, "#7A5A58", 0.6)))
        dl.polygon(door, fill=(0, 0, 0))
        # the school: a low gate with railings in front
        if name == "School":
            for q in range(14):
                gx = x0 + 30 + q * (x1 - x0 - 60) / 13
                rail = [P(gx - 2, GY + 20), P(gx + 2, GY + 20), P(gx + 2, GY - 40), P(gx - 2, GY - 40)]
                for cc, cl in ((dn, "#2A2448"), (dd, "#6A5A70")):
                    cc.polygon(rail, fill=c8(cl))
    blur = ImageFilter.GaussianBlur(0.6 * sc)
    arr = {n: np.asarray(im.filter(blur), np.float32) / 255.0 for n, im in layers.items()}
    arr["lit"] = np.asarray(layers["lit"], np.float32) / 255.0
    a = np.asarray(alpha.filter(ImageFilter.GaussianBlur(0.5 * sc)), np.float32) / 255.0
    _PAN[k] = dict(sc=sc, night=arr["night"], day=arr["day"], lit=arr["lit"], alpha=a,
                   bid=np.asarray(bid, np.int16), yrel=yrel, pw=pw, ph=ph)
    return _PAN[k]


def _resize3(arr, size):
    """Float resize of an HxWxC array with Pillow's float mode (one channel at a time)."""
    out = [np.asarray(Image.fromarray(np.ascontiguousarray(arr[..., c])).resize(size, Image.BILINEAR))
           for c in range(arr.shape[2])]
    return np.stack(out, -1)


def sweep_state(t):
    """Per building: how far the morning has swept down its front (0..1), and how lit its windows are."""
    sw = np.zeros(NB + 1, np.float32)
    lit = np.zeros(NB + 1, np.float32)
    s = sunrise(t)
    for i, b in enumerate(BUILD):
        t0 = SWEEP[b[0]]
        sw[i] = ss(t0 - 0.2, t0 + 2.2, t)
        lit[i] = ss(LIT[b[0]] - 0.4, LIT[b[0]] + 0.6, t) * (1 - 0.75 * ss(0.65, 1.0, s) * sw[i])
    # at the climax every front is in full light at once
    full = ss(T["climax"] - 0.1, T["climax"] + 0.6, t)
    sw[:NB] = np.maximum(sw[:NB], full)
    return sw, lit


def draw_fronts(img, V, t, sky):
    Pn = panorama(V.k)
    sc = Pn["sc"]
    s = sunrise(t)
    sw, lit = sweep_state(t)
    d = 0.5
    z = 1.0 + (V.z - 1.0) * d
    # screen x = ((wx - 960) * z + 960 - (cx - 960) * d) * k  ->  world x at the screen's left and right
    wx_l = (0 / V.k - 960 + (V.cx - 960) * d) / z + 960
    wx_r = (W - 960 + (V.cx - 960) * d) / z + 960
    wy_t = (0 / V.k - 560 - V.oy * d) / z + 560
    wy_b = (H - 560 - V.oy * d) / z + 560
    # the panorama's pixel window for that world rectangle (clipped to its painted height)
    px0, px1 = (wx_l - PX0) * sc, (wx_r - PX0) * sc
    py0, py1 = wy_t * sc, min(wy_b, GY + 20) * sc
    if py1 <= max(py0, 0):
        return
    ix0, ix1 = int(math.floor(max(px0, 0))), int(math.ceil(min(px1, Pn["pw"])))
    iy0, iy1 = int(math.floor(max(py0, 0))), int(math.ceil(py1))
    if ix1 - ix0 < 2 or iy1 - iy0 < 2:
        return
    sl = (slice(iy0, iy1), slice(ix0, ix1))
    bid, yr = Pn["bid"][sl], Pn["yrel"][sl]
    swm = sw[np.clip(bid, 0, NB)]
    lim = lit[np.clip(bid, 0, NB)]
    # the morning reaches the roof first and sweeps down the front (a soft edge)
    wday = np.clip((swm * 1.35 - (1 - yr)) / 0.35, 0, 1)
    base = np.clip(0.18 + 0.82 * s, 0, 1)            # the whole square slowly brightens with the dawn
    wday = np.maximum(wday * (0.45 + 0.55 * s), ss(0.7, 1.0, s) * 0.85)
    night = Pn["night"][sl] * (0.75 + 0.5 * base)
    # the sky's light on the night look (rose at dawn), the warm sun on the morning look
    night = night * (0.8 + 0.2 * sky[3][None, None, :] * 1.2)
    day = Pn["day"][sl] * mixc("#F8D6B6", "#F2EAE2", ss(0.6, 1.0, s))[None, None, :]
    col = night * (1 - wday[..., None]) + day * wday[..., None]
    col += Pn["lit"][sl] * (lim * (1.1 - 0.6 * wday))[..., None]
    rgba = np.concatenate([col, Pn["alpha"][sl][..., None]], -1)
    # place it on the screen
    sx0 = ((ix0 / sc + PX0 - 960) * z + 960 - (V.cx - 960) * d) * V.k
    sx1 = ((ix1 / sc + PX0 - 960) * z + 960 - (V.cx - 960) * d) * V.k
    sy0 = ((iy0 / sc - 560) * z + 560 + V.oy * d) * V.k
    sy1 = ((iy1 / sc - 560) * z + 560 + V.oy * d) * V.k
    tw, th = max(int(round(sx1 - sx0)), 2), max(int(round(sy1 - sy0)), 2)
    lay = _resize3(rgba.astype(np.float32), (tw, th))
    X0, Y0 = int(round(sx0)), int(round(sy0))
    hh, ww = img.shape[:2]
    A0, B0, A1, B1 = max(X0, 0), max(Y0, 0), min(X0 + tw, ww), min(Y0 + th, hh)
    if A1 <= A0 or B1 <= B0:
        return
    s_ = lay[B0 - Y0:B1 - Y0, A0 - X0:A1 - X0]
    a = np.clip(s_[..., 3:4], 0, 1)
    reg = img[B0:B1, A0:A1]
    reg[:] = reg * (1 - a) + s_[..., :3] * a
    # warm spill of the lit windows onto the square in the dark
    for i, b in enumerate(BUILD):
        if lit[i] > 0.02 and s < 0.8:
            x, y = V.pt((b[1] + b[2]) / 2, GY + 30, 0.55)
            glow(img, x, y, 90 * V.k, "#FFB98A", 0.16 * lit[i] * (1 - s), sx=2.2, sy=0.45)


# ================================================================= awnings, lamps, trees, the bus stop

def draw_awnings(img, V, t):
    sw, _ = sweep_state(t)
    s = sunrise(t)
    for i, (name, x0, x1, h, aw, gable, front) in enumerate(BUILD):
        if not aw:
            continue
        u = 0.18 + 0.82 * sw[i]                         # rolled up at night, unrolled with the morning
        n = max(6, int((x1 - x0) // 28))
        top, depth = GY - 92, 34 * u
        polys = ([], [])
        for j in range(n):
            a0 = x0 + 12 + (x1 - x0 - 24) * j / n
            a1 = x0 + 12 + (x1 - x0 - 24) * (j + 1) / n
            p = [V.pt(a0, top, 0.5), V.pt(a1, top, 0.5), V.pt(a1 + 3, top + depth, 0.52), V.pt(a0 - 3, top + depth, 0.52)]
            polys[j % 2].append(p)
        dim = 0.45 + 0.55 * max(sw[i], ss(0.3, 0.8, s) * 0.6)
        fill_poly(img, polys[0], rgb(aw) * dim, 1.0)
        fill_poly(img, polys[1], rgb("#FFF4E4") * dim, 1.0)
        # scalloped edge
        sc = [ellipse(*V.pt(x0 + 12 + (x1 - x0 - 24) * (j + 0.5) / n, top + depth, 0.52), 8 * V.k, 5 * V.k, 12)
              for j in range(n)]
        fill_poly(img, sc, rgb(aw) * dim, 1.0)


def draw_lamps(img, V, t):
    sw, _ = sweep_state(t)
    s = sunrise(t)
    for x, owner in LAMPS:
        on = (1 - sw[IDX[owner]]) * (1 - ss(0.75, 0.95, s)) * ss(9.0, 10.8, t)
        if t > T["climax"]:
            on = 0.0
        x0, y0 = V.pt(x, GY + 70)
        x1, y1 = V.pt(x, GY + 70 - 200)
        sc = V.scale(GY + 70)
        fill_poly(img, [[(x0 - 3 * sc, y0), (x0 + 3 * sc, y0), (x1 + 2.5 * sc, y1), (x1 - 2.5 * sc, y1)]],
                  mixc("#3A3456", "#6A5A6E", s), 1.0)
        fill_poly(img, [ellipse(x1, y1 - 8 * sc, 11 * sc, 14 * sc, 24)], mixc("#4A4266", "#FFE6B0", on), 1.0)
        if on > 0.01:
            glow(img, x1, y1 - 8 * sc, 26 * sc, "#FFD08A", 0.9 * on)
            glow(img, x0, y0, 70 * sc, "#FFC27A", 0.14 * on, sx=2.0, sy=0.35)
        # the hand-over: as the morning reaches the front, the lamp's light lifts away as a spark
        t0 = SWEEP[owner]
        u = (t - t0) / 1.4
        if 0 <= u < 1:
            glow(img, x1, y1 - 8 * sc - 140 * sc * u, 10 * sc, "#FFE6B0", 0.8 * (1 - u))


def tree_level(t, j):
    """Blossom amount for tree j: buds until the blossoms open on the piano phrases, then full."""
    t0 = T["fill1"] - 1.0 + 1.6 * j
    if t < t0:
        return 0.0
    hits = R.hits_in("piano", t0, min(t, t0 + 14))[0] if t < t0 + 16 else []
    n = len(hits) if t < t0 + 16 else 24
    return min(1.0, 0.15 + 0.05 * n + 0.6 * ss(t0, t0 + 14, t))


def draw_trees(img, V, t):
    s = sunrise(t)
    wind = R.env("mid", t) + R.env("high", t) if t < MUSIC else 0.2
    beat = R.beat(t) if t < MUSIC else 0.0
    for j, (x, y) in enumerate(TREES):
        lv = tree_level(t, j)
        sc = V.scale(y)
        bx, by = V.pt(x, y)
        sway = (5 + 6 * wind) * math.sin(1.3 * t + j) + 3 * beat
        trunk = [(bx - 7 * sc, by), (bx + 7 * sc, by), (bx + 3 * sc + sway * 0.3 * sc, by - 110 * sc),
                 (bx - 3 * sc + sway * 0.3 * sc, by - 110 * sc)]
        fill_poly(img, [trunk], mixc("#3A2A40", "#7A5A5A", s), 1.0)
        fill_poly(img, [[(bx - 40 * sc, by), (bx + 40 * sc, by), (bx + 34 * sc, by + 24 * sc), (bx - 34 * sc, by + 24 * sc)]],
                  mixc("#3A3456", "#C9A89A", s), 1.0)
        leaves, blossom, deep = [], [], []
        for q in range(34):
            cx = bx + sway * sc + (rnd(q, j) - 0.5) * 150 * sc
            cy = by - 150 * sc + (rnd(q, j + 7) - 0.5) * 80 * sc
            r = (18 + 10 * rnd(q, j + 3)) * sc
            leaves.append(ellipse(cx, cy, r, r * 0.8, 16))
            if rnd(q, j + 11) < lv:
                (blossom if q % 3 else deep).append(ellipse(cx + 3 * sc, cy - 2 * sc, r * 0.85, r * 0.7, 16))
        fill_poly(img, leaves, mixc("#2C4A42", "#6FA66A", ss(0.2, 0.8, s)), 1.0)
        fill_poly(img, blossom, mixc("#8A5A7A", "#F7B6C8", ss(0.2, 0.8, s)), 0.95)
        fill_poly(img, deep, mixc("#7A4A6A", "#EE8FB0", ss(0.2, 0.8, s)), 0.95)


def draw_bus_stop(img, V, t, sw_bus):
    s = sunrise(t)
    x, y = BUS
    sc = V.scale(y)
    c = mixc("#2E2A4C", "#7A8AA8", max(s * 0.6, sw_bus))
    for dx in (-80, 80):
        a, b = V.pt(x + dx, y), V.pt(x + dx, y - 150)
        fill_poly(img, [[(a[0] - 3 * sc, a[1]), (a[0] + 3 * sc, a[1]), (b[0] + 3 * sc, b[1]), (b[0] - 3 * sc, b[1])]], c)
    p = [V.pt(x - 96, y - 150), V.pt(x + 96, y - 150), V.pt(x + 104, y - 166), V.pt(x - 104, y - 166)]
    fill_poly(img, [p], c)
    glass = [V.pt(x - 76, y - 20), V.pt(x + 76, y - 20), V.pt(x + 76, y - 140), V.pt(x - 76, y - 140)]
    fill_poly(img, [glass], mixc("#4A5A8A", "#DDEBFA", max(s * 0.5, sw_bus)), 0.45)
    bench = [V.pt(x - 60, y - 40), V.pt(x + 60, y - 40), V.pt(x + 60, y - 50), V.pt(x - 60, y - 50)]
    fill_poly(img, [bench], mixc("#3A2A40", "#B88A6A", max(s * 0.5, sw_bus)))


# ================================================================= the square and its carnation garden

def draw_square(img, V, t, sky):
    s = sunrise(t)
    hh, ww = img.shape[:2]
    _, gy = V.pt(960, GY)
    gy = int(max(gy, 0))
    if gy >= hh:
        return
    near = mixc("#2E2A50", "#DCC2AC", ss(0.1, 0.9, s))
    far = mixc("#4A4270", "#EEDAC4", ss(0.1, 0.9, s))
    yy = np.linspace(0, 1, hh - gy, dtype=np.float32)[:, None]
    img[gy:] = (far * (1 - yy) + near * yy)[:, None, :] * np.ones((1, ww, 1), np.float32)
    # the sky's rose and gold reflected faintly in the stones near the fronts
    img[gy:] += sky[3][None, None, :] * 0.10 * (1 - yy[..., None]) ** 3
    # paving lines in perspective (rows and a fan of joints toward the centre)
    lines = []
    for q in range(1, 10):
        wy = GY + (H + 120 - GY) * (q / 10) ** 1.5
        a, b = V.pt(-600, wy), V.pt(2500, wy)
        lines.append([(a[0], a[1]), (b[0], b[1]), (b[0], b[1] + 1.6 * V.k), (a[0], a[1] + 1.6 * V.k)])
    for q in range(-14, 15):
        a, b = V.pt(960 + q * 80, GY), V.pt(960 + q * 260, H + 160)
        lines.append([(a[0], a[1]), (a[0] + 1.2 * V.k, a[1]), (b[0] + 2.2 * V.k, b[1]), (b[0], b[1])])
    fill_poly(img, lines, mixc("#1E1A3A", "#C8B4A0", ss(0.1, 0.9, s)), 0.35)


def draw_garden(img, V, t):
    s = sunrise(t)
    cx, cy, rx, ry = GARDEN
    beat = R.beat(t) if t < MUSIC else 0.0
    x, y = V.pt(cx, cy)
    sc = V.scale(cy)
    # stone rim, soil and leaves
    fill_poly(img, [ellipse(x, y, (rx + 18) * sc, (ry + 8) * sc, 96)], mixc("#5A4E70", "#E8D8C6", ss(0.1, 0.9, s)))
    fill_poly(img, [ellipse(x, y, rx * sc, ry * sc, 96)], mixc("#24402F", "#5E9A62", ss(0.1, 0.9, s)))
    leaf = []
    for q in range(160):
        a = 2 * math.pi * rnd(q, 1)
        rr = math.sqrt(rnd(q, 2)) * 0.95
        lx, ly = x + rx * sc * rr * math.cos(a), y + ry * sc * rr * math.sin(a)
        leaf.append(petal(lx, ly + 6 * sc, 16 * sc, 3.5 * sc, (rnd(q, 3) - 0.5) * 1.2, 6))
    fill_poly(img, leaf, mixc("#2E5A48", "#7FC07A", ss(0.1, 0.9, s)), 0.9)
    # the rings of carnations open from the centre, each on its downbeat; in the full bloom the nine colours
    groups = {}
    bloom9 = ss(T["bloom"], T["bloom"] + 6, t)
    for ring in range(5):
        on = ss(RINGS[ring] - 0.1, RINGS[ring] + 1.4, t)
        if on <= 0.01:
            continue
        n = 6 + ring * 7
        for q in range(n):
            a = 2 * math.pi * q / n + ring * 0.35
            fr = (ring + 0.35) / 5.2
            fx = x + rx * sc * fr * math.cos(a)
            fy = y + ry * sc * fr * math.sin(a) - 8 * sc - (2 + 3 * beat) * sc * math.sin(1.7 * t + q)
            opened = on * ss(0, 1, 1.4 * on - 0.4 * rnd(q, ring))
            r = (11 + 2 * ring * 0.3) * sc * (0.35 + 0.65 * opened)
            base = ("#EA5A5E", "#F49AB4", "#FFF4EC", "#EE62A6")[(q + ring) % 4]
            col = NINE[(q + ring * 2) % 9] if bloom9 > rnd(q, ring + 5) else base
            for ri, ps in enumerate(carnation_polys(fx, fy, r, q * 7 + ring)):
                groups.setdefault((col, ri), []).extend(ps)
            if ring == 0 or rnd(q, 9) > 0.7:
                glow(img, fx, fy, 14 * sc, col, 0.12 * opened)
    for (col, ri), ps in groups.items():
        c = mixc(col, "#FFFFFF", 0.12 * ri)
        fill_poly(img, ps, c * (0.55 + 0.45 * ss(0.05, 0.6, sunrise(t))), 1.0)


# ================================================================= the words

_FONT = {}


def font(name, size):
    key = (name, int(size))
    if key not in _FONT:
        path = name if os.path.isabs(name) else os.path.join(FONTS, name)
        _FONT[key] = ImageFont.truetype(path, int(size))
    return _FONT[key]


def draw_text(img, s, fname, size, x, y, col, alpha, anchor="ms"):
    if alpha <= 0.01:
        return
    f = font(fname, size)
    bb = f.getbbox(s, anchor=anchor)
    pad = 4
    x0, y0 = int(x + bb[0]) - pad, int(y + bb[1]) - pad
    w_, h_ = int(bb[2] - bb[0]) + 2 * pad, int(bb[3] - bb[1]) + 2 * pad
    m = Image.new("L", (w_, h_), 0)
    ImageDraw.Draw(m).text((x - x0, y - y0), s, font=f, fill=255, anchor=anchor)
    a = np.asarray(m, np.float32) / 255.0
    hh, ww = img.shape[:2]
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w_, ww), min(y0 + h_, hh)
    if X1 <= X0 or Y1 <= Y0:
        return
    am = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0][..., None] * alpha
    reg = img[Y0:Y1, X0:X1]
    reg[:] = reg * (1 - am) + rgb(col) * am


def bubble_poly(cx, cy, w, h, tail, n=18):
    r = h * 0.5
    a = np.linspace(-math.pi / 2, math.pi / 2, n)
    right = np.stack([cx + w / 2 - r + r * np.cos(a), cy + r * np.sin(a)], 1)
    left = np.stack([cx - w / 2 + r - r * np.cos(a), cy - r * np.sin(a)], 1)
    body = np.concatenate([right, left])
    tx, ty = tail
    bx = min(max(cx + 0.3 * (tx - cx), cx - w / 2 + r), cx + w / 2 - r)
    by = cy + (h / 2 - 4) * (1 if ty > cy else -1)
    base = min(28.0, w * 0.12)
    return body, [(bx - base, by), (bx + base, by), (tx, ty)]


def draw_bubble(img, cx, cy, w, h, tail, a, k):
    if a <= 0.01:
        return
    body, tl = bubble_poly(cx, cy, w, h, tail)
    glow(img, cx, cy, h * 0.55, "#FFF0D8", 0.22 * a, sx=w / h, sy=1.0)
    fill_poly(img, [body, tl], "#D9A08C", 0.7 * a, blur=4 * k)
    fill_poly(img, [body, tl], "#FFF8EC", 0.93 * a, blur=0.8 * k)


def src_point(V, name, lift=0.0):
    b = BUILD[IDX[name]]
    return V.pt((b[1] + b[2]) / 2, GY - b[3] * 0.55 - lift, 0.5)


def draw_cards(img, V, t):
    k = V.k
    for c in CARDS:
        if t < c["t_in"] - 0.2 or t > c["t_out"] + 2.4:
            continue
        lines, col = EXPR[c["name"]]
        two = len(lines) == 2
        size = (104 if two else 128) * k
        f = font("cormorant-garamond-latin-600-italic.ttf", size)
        bw = max(f.getlength(l) for l in lines) + 160 * k
        bh = (size * (2.25 if two else 1.25)) + 120 * k
        home = (960 * k, (60 * k + bh / 2))
        sx, sy = src_point(V, c["src"])
        dx, dy = src_point(V, c["dst"])
        grow = ss(c["t_in"] - 0.2, c["t_in"] + 0.7, t)
        leave = ss(c["t_out"], c["t_out"] + 2.2, t)
        e = 1 - (1 - grow) ** 3
        # rises from its place, fills the sky, then floats on to the place it is given to
        cx = lerp(sx, home[0], e)
        cy = lerp(sy, home[1], e) - 10 * k * math.sin(2 * math.pi * t / 4.0) * e
        cx = lerp(cx, dx, leave)
        cy = lerp(cy, dy - 40 * k, leave)
        scl = 0.15 + 0.85 * e
        scl *= 1 - 0.85 * leave
        a = min(1.0, grow * 1.5) * (1 - ss(c["t_out"] + 1.6, c["t_out"] + 2.4, t))
        tail = (lerp(sx, dx, leave), lerp(sy, dy, leave))
        draw_bubble(img, cx, cy, bw * scl, bh * scl, tail, a, k)
        if scl < 0.35:
            continue
        ta = a * ss(0.6, 0.9, scl)
        top = cy - bh * scl / 2 + 60 * k * scl
        draw_text(img, "  ".join(c["name"].upper()), "jost-latin-500-normal.ttf", size * 0.30 * scl, cx,
                  top + size * 0.30 * scl, col, ta * ss(c["t_in"], c["t_in"] + 0.5, t))
        for i, ln in enumerate(lines):
            la = ss(c["lines_at"][i] - 0.35, c["lines_at"][i] + 0.1, t)
            yy = top + size * 0.30 * scl + size * scl * (1.02 + 1.08 * i) + 6 * k * (1 - la)
            draw_text(img, ln, "cormorant-garamond-latin-600-italic.ttf", size * scl, cx, yy, col, ta * la)
            if 0 < la < 1:
                glow(img, cx, yy - size * scl * 0.3, size * scl * 0.6, col, 0.25 * (1 - la), sx=3.0, sy=1.0)
        # the landing: a little burst of warm light where the word is given
        u = (t - (c["t_out"] + 2.0)) / 1.0
        if 0 <= u < 1:
            glow(img, dx, dy, (20 + 60 * u) * k, "#FFE3B0", 0.9 * (1 - u))


def draw_small(img, V, t):
    k = V.k
    for j, (t0, text, col, a_, b_, cjk) in enumerate(SMALL):
        u = (t - t0) / 5.5
        if not 0 <= u <= 1:
            continue
        if cjk and not CJK:
            continue
        sx, sy = src_point(V, a_, 60)
        dx, dy = src_point(V, b_, 60)
        e = ss(0, 1, u)
        x = lerp(sx, dx, e)
        arc = (110 + 90 * (j % 3)) * k          # different heights so the bubbles do not overlap
        y = lerp(sy, dy, e) - arc * math.sin(math.pi * e) - 20 * k
        a = ss(0, 0.12, u) * (1 - ss(0.85, 1.0, u))
        fname = CJK[0] if cjk else "cormorant-garamond-latin-600-italic.ttf"
        size = (32 if cjk else 40) * k
        w = font(fname, size).getlength(text) + 60 * k
        draw_bubble(img, x, y, w, size * 1.9, (x - 20 * k, y + size * 1.6), a, k)
        draw_text(img, text, fname, size, x, y + size * 0.32, col, a)
        if u > 0.9:
            glow(img, dx, dy, 30 * k, "#FFE3B0", 0.6 * (1 - ss(0.9, 1.0, u)))


# ================================================================= the end card's sky

_CARD = {}


def card_sky(k, hh, ww, t):
    """The pastel morning behind the emblem and the end card: soft blue above, rose, then warm cream, with a few
    blossoms drifting (the campaign's look)."""
    key = (hh, ww)
    if key not in _CARD:
        yy = np.linspace(0, 1, hh, dtype=np.float32)
        stops = [0.0, 0.45, 0.8, 1.0]
        cols = [rgb("#BFD6F2"), rgb("#F4E2EA"), rgb("#FFEEDC"), rgb("#F8E2CC")]
        g = np.stack([np.interp(yy, stops, [c[i] for c in cols]) for i in range(3)], -1)
        _CARD[key] = np.ascontiguousarray(np.broadcast_to(g[:, None, :], (hh, ww, 3))).astype(np.float32)
    img = _CARD[key].copy()
    glow(img, 960 * k, CARDS2D.EMB_C[1] * k, 420 * k, "#FFF6E4", 0.35)
    ps = []
    for j in range(26):
        ph = (0.03 * t + rnd(j, 2)) % 1.0
        x = (rnd(j, 3) * 2100 - 90 + 160 * ph) * k
        y = (-40 + ph * 1160) * k
        ps.append(petal(x, y, 12 * k, 4 * k, 3 * ph + j, 6))
    fill_poly(img, ps, "#F7B6C8", 0.7)
    return img


# ================================================================= the frame

def draw(P, t):
    k = P.k
    img = P.img
    hh, ww = img.shape[:2]
    V = View(t, k)
    sky, s = palette(t)
    loud = R.curve("swell", t) if t < MUSIC else 0.2
    # ---- the sky
    _, roof_y = V.pt(960, GY - 380, 0.15)
    yy = np.arange(hh, dtype=np.float32)
    stops = [0, roof_y * 0.45, roof_y * 0.85, roof_y + 120 * k]
    for c in range(3):
        img[:, :, c] = np.interp(yy, stops, [sky[0][c], sky[1][c], sky[2][c], sky[3][c]])[:, None]
    img *= 1.0 + 0.05 * loud
    # the last stars
    n = 300
    i = np.arange(n)
    sx = ((np.sin(i * 12.9898) * 43758.5453) % 1.0) * W
    sy = ((np.sin(i * 78.233) * 12543.123) % 1.0) * 380
    sa = (1 - ss(0.1, 0.45, s)) * (0.55 + 0.45 * np.sin(2.1 * t + i)) * (0.6 + 0.4 * ((np.sin(i * 3.1) * 99) % 1.0))
    splat(img, (sx - (V.cx - 960) * 0.1) * k, (sy + V.oy * 0.1) * k, np.array([1.0, 0.97, 0.92], np.float32), sa * 0.8)
    # ---- the sun: below the roofs at first, clearing them on the first big swell, then high
    kick = R.hit("kick", t, 0.35, 0.45) if t < MUSIC else 0.0
    sun_wx = lerp(1640, 1500, ss(T["sun_up"], T["climax"], t))
    sun_wy = lerp(GY - 300, GY - 640, ss(0.45, 1.0, s))
    sun_wx = lerp(sun_wx, 1580, ss(T["gather"], T["done"], t))
    gx, gy = V.pt(sun_wx, sun_wy, 0.15)
    hz = ss(0.15, 0.5, s)
    glow(img, gx, gy, (380 + 120 * loud) * k, mixc("#FF9E6A", "#FFD69A", s), (0.25 + 0.1 * loud) * hz + 0.15 * kick)
    if s > 0.42:
        glow(img, gx, gy, (90 + 20 * loud) * k, "#FFF1D0", 0.8 * ss(0.42, 0.6, s))
        fill_poly(img, [ellipse(gx, gy, (50 + 3 * kick) * k, (50 + 3 * kick) * k, 64)],
                  np.array([1.6, 1.5, 1.25], np.float32), ss(0.42, 0.55, s))
    # rays on the sunrise and the climax
    rk = 0.3 * window(t, T["sun_up"] - 0.1, T["c1"], 0.2, 3.0) + 0.7 * window(t, T["climax"] - 0.05, T["gather"], 0.15, 3.0)
    if rk > 0.01:
        lay = Image.new("L", (ww // 4, hh // 4), 0)
        d = ImageDraw.Draw(lay)
        rot = 0.03 * t
        L = 700 * k
        g4x, g4y = gx / 4, gy / 4
        for q in range(24):
            a = rot + q * 2 * math.pi / 24
            w_ = 0.035 + 0.02 * (q % 3)
            d.polygon([(g4x, g4y), (g4x + L * math.cos(a - w_), g4y + L * math.sin(a - w_)),
                       (g4x + L * math.cos(a + w_), g4y + L * math.sin(a + w_))], fill=70 + 50 * (q % 2))
        m = np.asarray(lay.filter(ImageFilter.GaussianBlur(4)).resize((ww, hh), Image.BILINEAR), np.float32)[..., None] / 255.0
        img[:] = 1 - (1 - img) * (1 - m * rk * (0.7 + 0.5 * loud) * np.array([1.0, 0.88, 0.62], np.float32))
    # far hills and rooftops of the rest of the town (a soft silhouette behind the square)
    far = []
    for q in range(26):
        wx = -700 + q * 130
        hgt = 60 + 80 * rnd(q, 4)
        a, b = V.pt(wx, GY - 200, 0.3), V.pt(wx + 130, GY - 200 - hgt, 0.3)
        far.append([(a[0], a[1] + 200 * k), (b[0], a[1] + 200 * k), (b[0], b[1]), ((a[0] + b[0]) / 2, b[1] - 30 * k),
                    (a[0], b[1])])
    fill_poly(img, far, mixc(sky[3] * 0.55 + sky[1] * 0.3, "#FFFFFF", 0.1 * s), 0.55, blur=2 * k)
    # ---- the fronts, awnings, the square, the garden, the trees, the lamps, the bus stop
    draw_square(img, V, t, sky)
    draw_fronts(img, V, t, sky)
    draw_awnings(img, V, t)
    draw_trees(img, V, t)
    sw, _ = sweep_state(t)
    draw_bus_stop(img, V, t, sw[IDX["Bus stop row"]])
    draw_garden(img, V, t)
    draw_lamps(img, V, t)
    # Encouragement: a soft violet glow gathers over the place being prayed for
    for c in CARDS:
        if c["name"] != "Encouragement":
            continue
        w = window(t, c["t_in"], c["t_out"], 1.2, 1.5)
        if w > 0.01:
            x, y = src_point(V, c["dst"], -40)
            glow(img, x, y, 220 * k, "#9E6AF6", 0.18 * w * (0.8 + 0.3 * R.env("choir", t)))
            for m in range(18):
                ph = (t * 0.3 + rnd(m, 3)) % 1.0
                glow(img, x + (rnd(m, 1) - 0.5) * 300 * k, y - ph * 300 * k, 5 * k, "#D8C4FF", 0.7 * w * (1 - ph))
    # Consideration: a path of petals from the giver's place to the one being helped
    for c in CARDS:
        if c["name"] != "Consideration":
            continue
        w = window(t, c["t_in"] + 0.8, c["t_out"] + 6, 1.0, 3.0)
        if w <= 0.01:
            continue
        a, b = BUILD[IDX[c["src"]]], BUILD[IDX[c["dst"]]]
        ax, bx = (a[1] + a[2]) / 2, (b[1] + b[2]) / 2
        bts = beats_from(c["t_in"] + 0.8, 12)
        pts = []
        for q in range(12):
            arr = ss(bts[q] - 0.4, bts[q], t)
            if arr <= 0:
                continue
            u = (q + 0.5) / 12
            px, py = lerp(ax, bx, u), GY + 60 + 70 * math.sin(math.pi * u)
            x, y = V.pt(px, py)
            sc = V.scale(py)
            pts.append(petal(x, y, 18 * sc, 6 * sc, 0.6 * (rnd(q, 2) - 0.5) + math.pi / 2, 8))
            glow(img, x, y, 22 * sc, "#FFC8DC", (0.2 + 0.5 * math.exp(-max(t - bts[q], 0) / 0.6)) * w)
        fill_poly(img, pts, "#F49AB4", 0.9 * w)
    # ---- petals and leaves drifting on the morning breeze (more as the square wakes, a wave at the climax)
    wind = (R.env("mid", t) + R.env("high", t)) if t < MUSIC else 0.2
    amount = 0.25 * ss(T["fill1"] - 4, T["fill1"] + 6, t) + 0.5 * ss(T["bloom"], T["climax"], t)
    nP = int(140 * amount)
    if nP > 0:
        q = np.arange(nP)
        ph = (t * (0.05 + 0.03 * ((q * 7) % 5)) + (np.sin(q * 3.3) * 999) % 1.0) % 1.0
        px = ((np.sin(q * 5.1) * 4567) % 1.0) * (W + 400) - 200 + ph * (500 + 300 * wind)
        py = 200 + ((np.sin(q * 9.7) * 777) % 1.0) * 700 + 80 * np.sin(2 * math.pi * ph + q)
        polys = {"#F7B6C8": [], "#EA5A5E": [], "#9CCB8A": []}
        cols = list(polys)
        for j in range(nP):
            x, y = V.pt(px[j], py[j], 0.8)
            polys[cols[j % 3]].append(petal(x, y, 10 * k, 3.5 * k, 2 * math.pi * ph[j] * 2 + j, 6))
        for c_, ps in polys.items():
            fill_poly(img, ps, c_, 0.85)
    # the climax: a wave of petals and small lights lifts from the square into the sky
    ck = ss(T["climax"] - 0.1, T["climax"] + 0.4, t) * (1 - ss(T["gather"] + 2, T["gather"] + 6, t))
    if ck > 0.01:
        n = 360
        q = np.arange(n)
        ph = ((t - T["climax"]) * 0.12 + (np.sin(q * 7.31) * 999) % 1.0) % 1.0
        px = ((np.sin(q * 3.7) * 4567) % 1.0) * W + 40 * np.sin(t + q)
        py = 980 - ph * 900
        gat = ss(T["gather"], T["gather"] + 4.0, t)
        px = px + (960 - px) * gat
        py = py + (CARDS2D.EMB_C[1] - py) * gat
        cols = np.stack([rgb(NINE[j % 9]) for j in range(n)]) * 0.7 + 0.35
        splat(img, px * k, py * k, cols, ck * (1 - ph) * 1.4)
        for j in range(0, n, 6):
            glow(img, px[j] * k, py[j] * k, (5 + 4 * ((j // 6) % 3)) * k, NINE[j % 9], 0.9 * ck * (1 - ph[j]))
        glow(img, gx, gy, 320 * k, "#FFF3D8", 0.35 * math.exp(-max(t - T["climax"], 0) / 0.8))
    # ---- the kind words
    draw_small(img, V, t)
    draw_cards(img, V, t)
    # ---- the gathering (handed to the shared ending): the square's light rises toward one point
    gk = ss(T["gather"], T["gather"] + 4.0, t) * (1 - ss(T["morph"], T["done"], t))
    if gk > 0:
        glow(img, 960 * k, CARDS2D.EMB_C[1] * k, 160 * k, "#FFF0C8", 0.4 * gk)
    # the morning settles into the end card's pastel sky: half way while the square gathers into the Earth, whole
    # once the emblem has formed (the card holds through the calm 15 s)
    wash = 0.55 * ss(T["gather"], T["gather"] + 4.0, t) + 0.45 * ss(T["morph"] - 0.4, T["done"], t)
    if wash > 0.003:
        card = card_sky(k, hh, ww, t)
        img[:] = img * (1 - wash) + card * wash
    # ---- the shared bookends: the title card, the corner logo, the Earth and the emblem, the end card
    CARDS2D.draw_night_sky(P, t, R, 10.6)
    CARDS2D.draw_title_card(P, t, R, *T["title"])

    def start(i):
        x, y = LAMPS[i % len(LAMPS)][0], GY - 120
        px, py = V.pt(x, y, 0.5)
        return px / k, py / k
    CARDS2D.orbit_lights(P, t, R, T, start)
    CARDS2D.draw_world_to_emblem(P, t, R, T)
    CARDS2D.draw_end_card(P, t, T)
    # the corner logo's white lettering needs a soft shade under it on the bright morning square
    ck = max(ss(a, a + 1.2, t) * (1 - ss(b - 1.0, b, t)) for a, b in CORNER)
    if ck > 0.01:
        y0, x1 = int(760 * k), int(900 * k)
        yy_, xx_ = np.ogrid[y0:hh, 0:x1]
        g = np.exp(-(((xx_ - 300 * k) / (420 * k)) ** 2 + ((yy_ - 1000 * k) / (150 * k)) ** 2)).astype(np.float32)
        img[y0:hh, :x1] *= 1 - (0.42 * ck * g)[..., None] * np.array([1.0, 1.0, 0.9], np.float32)
    CARDS2D.draw_corner(P, t, CORNER)
    if t < 0.6:
        img *= ss(0.0, 0.6, t)
    np.nan_to_num(img, copy=False, nan=0.5, posinf=1.0, neginf=0.0)
    np.minimum(img, 4.0, out=img)
    hi = img > 0.82
    img[hi] = 0.82 + 0.18 * (1 - np.exp(-(img[hi] - 0.82) / 0.18))
