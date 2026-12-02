"""Song 3, "Where Her Love Reaches" (campaign design, approved 2026-12-02): the town's pieces.

A street of small houses at late night, seen from the street. Each house is a dark solid (a grid of points used as
a p3d Mask "dark") with two windows; a window lights at its own time (warm cream light, a glow on the street, a
window box of carnations that open). Kind words travel from a lit window to the next house as soft speech bubbles
(many languages); where one arrives, that window lights. Distant towns light up on the far hills later.

Everything is a pure function of t. Units are metres, y up; the camera stands in the street at about z = +6 looking
toward -z along the rows of houses.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from p3d import brand as BR

TAU = 2 * np.pi
CREAM = "#FFE2B0"
CORAL, ROSE, PINK, LEAF = "#F7686F", "#F4A7B9", "#FFD7DE", "#7CC47F"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def _ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


# --------------------------------------------------------------------------------------------- the houses
class House:
    def __init__(self, x, z, w, h, seed):
        self.x, self.z, self.w, self.h = x, z, w, h
        self.roof = 0.45 * w
        wy = 0.42 * h
        self.windows = [np.array([x - 0.22 * w, wy, z + 0.02]), np.array([x + 0.22 * w, wy, z + 0.02])]
        self.ww, self.wh = 0.2 * w, 0.3 * h
        self.seed = seed

    def outline_points(self, step=0.16):
        xs = np.arange(self.x - self.w / 2, self.x + self.w / 2 + 1e-6, step)
        ys = np.arange(0.0, self.h + self.roof + 1e-6, step)
        X, Y = np.meshgrid(xs, ys)
        X, Y = X.ravel(), Y.ravel()
        inside = (Y <= self.h) | (Y - self.h <= self.roof * (1 - np.abs(X - self.x) / (self.w / 2 + 0.3)))
        return np.column_stack([X[inside], Y[inside], np.full(inside.sum(), self.z)])


def make_street(seed=3):
    """Three rows of houses (near to far), left to right; the first home is near and a little left of centre."""
    rng = np.random.default_rng(seed)
    houses = []
    for z, scale, span in ((-10.0, 1.0, 34.0), (-22.0, 1.15, 52.0), (-38.0, 1.3, 80.0)):
        x = -span / 2 + rng.random() * 2
        while x < span / 2:
            w = (4.2 + 1.8 * rng.random()) * scale
            h = (3.2 + 1.4 * rng.random()) * scale
            houses.append(House(x + w / 2, z, w, h, seed=len(houses)))
            x += w + (1.0 + 1.6 * rng.random()) * scale
    return houses


class Fronts:
    """The houses' dark shapes (for the Mask "dark"): their points carry no light of their own."""

    def __init__(self, houses, wall="#2a2240", rim="#8a78b8"):
        self.p = np.vstack([h.outline_points() for h in houses]).astype(np.float32)
        # the roof lines and wall edges, faintly lit by the sky (so the houses read as houses)
        rims = []
        for h in houses:
            xs = np.linspace(-h.w / 2 - 0.3, h.w / 2 + 0.3, 40)
            ys = h.h + h.roof * (1 - np.abs(xs) / (h.w / 2 + 0.3))
            rims.append(np.column_stack([h.x + xs, ys, np.full(40, h.z + 0.05)]))
            yy = np.linspace(0, h.h, 16)
            rims.append(np.column_stack([np.full(16, h.x - h.w / 2), yy, np.full(16, h.z + 0.05)]))
            rims.append(np.column_stack([np.full(16, h.x + h.w / 2), yy, np.full(16, h.z + 0.05)]))
        self.rim = np.vstack(rims).astype(np.float32)
        self.wall, self.rimc = BR.lin(wall), BR.lin(rim)

    def sample(self, t):
        return [dict(pos=self.p, size=np.float32(0.22), color=self.wall * 0.035, alpha=np.float32(1.0),
                     kind="soft", fog=0.4, dof=0.5),
                dict(pos=self.rim, size=np.float32(0.05), color=self.rimc * 0.25, alpha=np.float32(1.0), kind="soft",
                     fog=0.5)]


class Windows:
    """Every window: dark until its time, then warm cream (a soft rise over 1.2 s), a glow spilling onto the
    street, and a window box of carnations that open after it. on(i, t) -> 0..1 for window i (the song file
    decides the times); breath(t) a gentle shared breathing of the light with the music."""

    def __init__(self, houses, on, breath=None, seed=7):
        rng = np.random.default_rng(seed)
        self.wins = [(w, h) for h in houses for w in h.windows]
        self.on, self.breath = on, breath
        pts, idx, flowers, fidx, fcol = [], [], [], [], []
        cols = np.array([BR.lin(c) for c in (CORAL, ROSE, CORAL, PINK, ROSE, "#FFFFFF")])
        for i, (c, h) in enumerate(self.wins):
            gx, gy = np.meshgrid(np.linspace(-h.ww / 2, h.ww / 2, 15), np.linspace(-h.wh / 2, h.wh / 2, 19))
            q = np.column_stack([c[0] + gx.ravel(), c[1] + gy.ravel(), np.full(gx.size, c[2] + 0.01)])
            pts.append(q)
            idx.append(np.full(len(q), i))
            k = 7
            fx = c[0] + np.linspace(-h.ww / 2, h.ww / 2, k) + rng.normal(0, 0.03, k)
            fy = np.full(k, c[1] - h.wh / 2 - 0.12) + rng.normal(0, 0.03, k)
            flowers.append(np.column_stack([fx, fy, np.full(k, c[2] + 0.08)]))
            fidx.append(np.full(k, i))
            fcol.append(cols[rng.integers(0, len(cols), k)])
        self.p = np.vstack(pts).astype(np.float32)
        self.idx = np.concatenate(idx)
        self.fp = np.vstack(flowers).astype(np.float32)
        self.fidx = np.concatenate(fidx)
        self.fcol = np.vstack(fcol).astype(np.float32)
        self.center = np.array([c for c, _ in self.wins], np.float32)
        self.size = np.array([h.ww for _, h in self.wins], np.float32)
        self.col = BR.lin(CREAM)
        self.glowc = BR.lin("#ffcf8a")
        self.leaf = BR.lin(LEAF)

    def levels(self, t):
        return np.array([self.on(i, t) for i in range(len(self.wins))], np.float32)

    def sample(self, t):
        lv = self.levels(t)
        if not np.any(lv > 0.002):
            return None
        br = 1.0 + (float(self.breath(t)) if self.breath is not None else 0.0)
        a = lv[self.idx]
        bloom = np.clip((lv[self.fidx] - 0.4) / 0.6, 0, 1)
        out = [dict(pos=self.p, size=np.float32(0.16), color=self.col * 0.16 * br, alpha=a, kind="soft", fog=0.3,
                    reflect=False),
               dict(pos=self.center, size=(self.size * 2.2).astype(np.float32), color=self.glowc * 0.06 * br,
                    alpha=lv, kind="soft", fog=0.3, reflect=False),
               dict(pos=self.fp, size=(0.06 + 0.06 * bloom).astype(np.float32), color=self.fcol * 1.4,
                    alpha=bloom.astype(np.float32), kind="soft", fog=0.3, reflect=False),
               dict(pos=self.fp + np.array([0.0, -0.08, 0.0], np.float32), size=np.float32(0.05),
                    color=self.leaf * 0.6, alpha=(0.8 * bloom).astype(np.float32), kind="soft", fog=0.3,
                    reflect=False)]
        # the light spilling onto the street below each lit window
        spill = self.center.copy()
        spill[:, 1] = 0.05
        spill[:, 2] += 1.2
        out.append(dict(pos=spill, size=(self.size * 2.2).astype(np.float32), color=self.glowc * 0.025 * br,
                        alpha=lv, kind="soft", fog=0.3, reflect=False))
        return out


# --------------------------------------------------------------------------------------------- the bubbles
_FONT_CACHE = {}
LATIN = os.path.join(ROOT, "fonts", "jost-latin-500-normal.ttf")
CJK = {"ja": ["/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf", "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"],
       "ko": ["/usr/share/fonts/truetype/nanum/NanumGothic.ttf", "/usr/share/fonts/opentype/unifont/unifont.otf"]}


def _font(lang, size):
    key = (lang, size)
    if key not in _FONT_CACHE:
        paths = CJK.get(lang, []) + [LATIN]
        f = None
        for p in paths:
            if os.path.exists(p):
                f = ImageFont.truetype(p, size)
                break
        _FONT_CACHE[key] = f or ImageFont.load_default()
    return _FONT_CACHE[key]


def bubble_points(text, lang="en", px=64):
    """A speech bubble with its text, as two point clouds in bubble-height units (y up): the outline and the
    letters. The bubble's soft fill is drawn as a few large glow points."""
    f = _font(lang, px)
    d0 = ImageDraw.Draw(Image.new("L", (8, 8)))
    tw = d0.textlength(text, font=f)
    W, H = int(tw + px * 1.2), int(px * 1.8)
    img = Image.new("L", (W, H + px // 2), 0)
    d = ImageDraw.Draw(img)
    d.text((W / 2, H / 2), text, font=f, fill=255, anchor="mm")
    ys, xs = np.nonzero(np.asarray(img) > 128)
    letters = np.column_stack([xs - W / 2, H / 2 - ys]) / H
    o = Image.new("L", (W, H + px // 2), 0)
    od = ImageDraw.Draw(o)
    od.rounded_rectangle((2, 2, W - 3, H - 3), radius=H / 2 - 2, outline=255, width=3)
    tx = W * 0.32
    od.line([(tx - 10, H - 3), (tx - 18, H + px // 2 - 4), (tx + 10, H - 3)], fill=255, width=3)
    ys, xs = np.nonzero(np.asarray(o) > 128)
    outline = np.column_stack([xs - W / 2, H / 2 - ys]) / H
    rng = np.random.default_rng(len(text))
    if len(letters) > 2500:
        letters = letters[rng.choice(len(letters), 2500, replace=False)]
    if len(outline) > 900:
        outline = outline[rng.choice(len(outline), 900, replace=False)]
    fill = np.column_stack([np.linspace(-(W / H) / 2 + 0.5, (W / H) / 2 - 0.5, max(int(W / H * 2), 2)),
                            np.zeros(max(int(W / H * 2), 2))])
    return letters, outline, fill


class Bubbles:
    """Kind words travelling from window to window. trips: list of dict(t0, t1, a (3,), b (3,), text, lang,
    height): the bubble rises out of window a at t0, floats on an arc and arrives at window b at t1, then fades into
    it. Each faces the camera."""

    wants_camera = True

    def __init__(self, trips):
        self.trips = []
        for tr in trips:
            tr = dict(tr)
            tr["pts"] = bubble_points(tr["text"], tr.get("lang", "en"))
            self.trips.append(tr)
        self.cream = BR.lin("#FFF4E4")
        self.ink = BR.lin("#FFE9C4")

    def sample(self, t, cam=None):
        if cam is None:
            return None
        live = [tr for tr in self.trips if tr["t0"] - 0.1 <= t <= tr["t1"] + 0.8]
        if not live:
            return None
        r, u, _f = cam.basis()
        P, A, S, C = [], [], [], []
        for tr in live:
            span = tr["t1"] - tr["t0"]
            k = float(np.clip((t - tr["t0"]) / span, 0, 1))
            e = k * k * (3 - 2 * k)
            a, b = np.asarray(tr["a"], float), np.asarray(tr["b"], float)
            lift = tr.get("lift", 2.5)
            c = a + (b - a) * e + np.array([0.0, lift * np.sin(np.pi * e) + 0.9, 0.0])
            alpha = float(_ss(tr["t0"] - 0.1, tr["t0"] + 0.6, t) * (1 - _ss(tr["t1"] + 0.1, tr["t1"] + 0.8, t)))
            scale = tr.get("height", 0.75) * (0.6 + 0.4 * float(_ss(tr["t0"], tr["t0"] + 0.8, t)))
            letters, outline, fill = tr["pts"]
            for q, sz, col, al in ((letters, 0.014, self.ink * 3.0, 1.0), (outline, 0.016, self.cream * 1.8, 0.9),
                                   (fill, 0.9, self.cream * 0.08, 0.7)):
                w = c[None, :] + scale * (q[:, :1] * r[None, :] + q[:, 1:2] * u[None, :])
                P.append(w)
                A.append(np.full(len(q), al * alpha))
                S.append(np.full(len(q), sz * scale / 0.75 if sz < 0.5 else sz * scale))
                C.append(np.tile(col, (len(q), 1)))
        return dict(pos=np.vstack(P).astype(np.float32), size=np.concatenate(S).astype(np.float32),
                    color=np.vstack(C).astype(np.float32), alpha=np.concatenate(A).astype(np.float32), kind="soft",
                    fog=0.15, reflect=False, dof=0.3)


class Distant:
    """Other towns and cities lighting up on the far hills: tiny warm lights that appear in order of distance
    from the street (the love spreading outward). reach(t) 0..1 how far it has spread."""

    def __init__(self, n=5000, reach=None, seed=13):
        rng = np.random.default_rng(seed)
        clusters = rng.normal(0, 1, (60, 2)) * np.array([260.0, 120.0]) + np.array([0.0, -330.0])
        k = rng.integers(0, 60, n)
        xz = clusters[k] + rng.normal(0, 1, (n, 2)) * np.array([14.0, 8.0])
        y = 2.0 + 18.0 * np.exp(-((xz[:, 1] + 330) / 220.0) ** 2) * rng.random(n) * 0.4 + 0.02 * np.abs(xz[:, 1])
        self.p = np.column_stack([xz[:, 0], y, xz[:, 1]]).astype(np.float32)
        d = np.hypot(xz[:, 0], xz[:, 1] + 40.0)
        self.rank = ((d - d.min()) / np.ptp(d)).astype(np.float32)
        self.reach = reach
        self.col = BR.lin("#ffd9a0")
        self.tw = rng.random(n).astype(np.float32)

    def sample(self, t):
        rch = float(self.reach(t)) if self.reach is not None else 0.0
        if rch <= 0.002:
            return None
        a = np.clip((rch - self.rank) / 0.05, 0, 1) * (0.6 + 0.4 * self.tw)
        return dict(pos=self.p, size=np.float32(0.9), color=self.col * 1.2, alpha=a.astype(np.float32), kind="soft",
                    fog=0.6, reflect=False, twinkle=0.3)
