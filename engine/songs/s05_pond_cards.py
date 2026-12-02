"""Song 5 "The Sunrise Pond of Blessing": the opening title card, the corner logo, the world-to-emblem ending and the
end card, drawn in 2D for this film's painter (engine/songs/s05_pond.py), after Anthony's references of 2026-12-02
(project-docs/references/2026-12-02-cards):

  "Tell all the chats to have the title cards and ending cards to be like this, and also to have the little logo
  printout showing at the bottom left, as I attached. Also, I want all the endings to have the transition where
  the expressions circle something, the world, and then the world turns into that logo, just as it does for the
  promo video."

The emblem is the campaign's official logo drawn by engine/p3d/brand.py (vector geometry, parts drawn one by one);
the Earth's land is assets/p3d/brand/land_2048.png (Natural Earth, public domain). No date, time or place appears.
The shared 3D module (engine/concert_bookends.py on claude/s01-rich-v2) draws with the p3d layer, which a 2D film
cannot host; this file follows the same references and the same official emblem code until a 2D path exists.
Everything is a pure function of time.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import paper as PP
from p3d import brand

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LAND = os.path.join(ROOT, "assets", "p3d", "brand", "land_2048.png")
W, H = PP.W, PP.H
SERIF = PP.font("cormorant-garamond-latin-600-normal.ttf")
BOLD = PP.font("cormorant-garamond-latin-700-normal.ttf")
ITALIC = PP.font("cormorant-garamond-latin-600-italic.ttf")
LABEL = PP.font("jost-latin-500-normal.ttf")
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
SONG_TITLE = "God Bless You!"
EVENT = "The Words of Mother’s Love That Bring Peace"
CARD_LINE = "The Words of Mother’s Love Healing Concert"
# the shared layout (engine/concert_bookends.py, Song 1, commit 8ea8571): places as shares of the picture from the
# left and the bottom, sizes as shares of its width or height, so all nine films match
GLOW9 = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#97A5FA", "#9E6AF6", "#EE62A6", "#8C9FEA"]


def X(share):
    return share * W


def Y(share):
    return (1.0 - share) * H


def fit(text, font_file, width):
    """The font size (design pixels) at which text is `width` design pixels wide."""
    f = ImageFont.truetype(font_file, 200)
    return 200.0 * width / max(f.getlength(text), 1.0)
TAGLINE = "Where a mother’s love reaches, peace settles."


def ss(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def rnd(i, k=0.0):
    v = math.sin(i * 12.9898 + k * 78.233 + 0.5) * 43758.5453
    return v - math.floor(v)


# ================================================================= drawing helpers on a Paper canvas

def glow(P, x, y, r, col, k):
    """A soft light in design pixels (the pond painter's glow)."""
    from songs import s05_pond as POND
    if k < 0:       # a soft shade
        POND.glow(P.img, x * P.k, y * P.k, r * P.k, -np.asarray(PP.rgb(col) if isinstance(col, str) else col), -k)
        return
    POND.glow(P.img, x * P.k, y * P.k, r * P.k, col, k)


def splat(P, xs, ys, cols, sizes, alphas):
    """Glittering points added onto the paper (design pixels; cols (N,3) 0..1). Each point is a soft 2x2 to 4x4
    dab: cheap enough for tens of thousands of particles a frame."""
    k = P.k
    xs, ys = np.asarray(xs) * k, np.asarray(ys) * k
    ok = (xs > 1) & (xs < P.w - 2) & (ys > 1) & (ys < P.h - 2) & (np.asarray(alphas) > 0.01)
    if not np.any(ok):
        return
    xs, ys = xs[ok], ys[ok]
    cols = np.asarray(cols, np.float32)[ok] if np.ndim(cols) == 2 else np.broadcast_to(np.asarray(cols, np.float32), (ok.sum(), 3))
    a = np.asarray(alphas, np.float32)[ok] if np.ndim(alphas) else np.full(ok.sum(), float(alphas), np.float32)
    s = np.asarray(sizes, np.float32)[ok] if np.ndim(sizes) else np.full(ok.sum(), float(sizes), np.float32)
    xi, yi = xs.astype(np.int32), ys.astype(np.int32)
    fx, fy = xs - xi, ys - yi
    img = P.img
    for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        ww = (w * a)[:, None] * cols
        np.add.at(img, (yi + dy, xi + dx), ww)
    big = s > 1.5
    if np.any(big):     # the larger sparkles get a soft cross
        for dx, dy in ((-1, 0), (2, 0), (0, -1), (0, 2), (-2, 0), (3, 0), (0, -2), (0, 3)):
            r = abs(dx) + abs(dy)
            ww = ((a * 0.55 / r) * big)[:, None] * cols
            np.add.at(img, (np.clip(yi + dy, 0, P.h - 1), np.clip(xi + dx, 0, P.w - 1)), ww)


def composite(P, rgba, x, y, alpha=1.0, height=None):
    """Lays an RGBA picture (numpy uint8) with its top left at design (x, y); height in design pixels."""
    if alpha <= 0.003:
        return
    k = P.k
    im = Image.fromarray(rgba, "RGBA")
    if height is not None:
        w = max(1, int(round(im.width * height / im.height * k)))
        im = im.resize((w, max(1, int(round(height * k)))), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255.0
    x0, y0 = int(round(x * k)), int(round(y * k))
    h_, w_ = a.shape[:2]
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w_, P.w), min(y0 + h_, P.h)
    if X1 <= X0 or Y1 <= Y0:
        return
    sub = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    m = sub[..., 3:4] * alpha
    reg = P.img[Y0:Y1, X0:X1]
    reg[:] = reg * (1 - m) + sub[..., :3] * m


def text_mask(s, font_file, size, anchor_xy, anchor="ms"):
    """Where the letters of s are (a design-size coverage picture, 0..1)."""
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).text(anchor_xy, s, font=ImageFont.truetype(font_file, size), fill=255, anchor=anchor)
    return np.asarray(m, np.float32) / 255.0


def lattice(cov, step, seed):
    ys, xs = np.nonzero(cov[::step, ::step] > 0.5)
    rng = np.random.default_rng(seed)
    return np.stack([xs * step + rng.uniform(-0.6, 0.6, len(xs)) * step,
                     ys * step + rng.uniform(-0.6, 0.6, len(ys)) * step], 1)


# ================================================================= 1. the opening title card (night, then dawn)

TITLE_Y, SUB_Y, RULE_Y = Y(0.56), Y(0.455), Y(0.385)
HORIZON_Y = 590.0
_SIZES = {}


def sizes():
    """The title card's font sizes (worked out on first use, so loading the film needs no font files)."""
    if not _SIZES:
        _SIZES["title"] = fit(SONG_TITLE, BOLD, 0.55 * W)
        _SIZES["sub"] = fit(CARD_LINE, ITALIC, 0.44 * W)
    return _SIZES["title"], _SIZES["sub"]
_T = {}


def _title_points():
    if "pts" in _T:
        return _T
    TITLE_SIZE, SUB_SIZE = sizes()
    tm = text_mask(SONG_TITLE, BOLD, int(TITLE_SIZE), (960, TITLE_Y), anchor="mm")
    sm = text_mask(CARD_LINE, ITALIC, int(SUB_SIZE), (960, SUB_Y), anchor="mm")
    p1, p2 = lattice(tm, 3, 1), lattice(sm, 3, 2)
    # the particle heart above: the left half gold, the right half rose
    hpts, side = [], []
    rng = np.random.default_rng(3)
    hh = 0.13 * H                          # each heart's height
    for k_, cx in enumerate((X(0.478), X(0.522))):     # two overlapping hearts, gold and pink, as in the emblem
        got = 0
        while got < 2200:
            u, v = rng.uniform(-1.2, 1.2), rng.uniform(-1.1, 1.25)
            # implicit heart (x^2 + y^2 - 1)^3 - x^2 y^3 <= 0 (y up), about 2.25 units tall
            if (u * u + v * v - 1) ** 3 - u * u * v ** 3 <= 0:
                hpts.append((cx + u * hh / 2.25, Y(0.75) - (v - 0.05) * hh / 2.25))
                side.append(k_)
                got += 1
    hp = np.array(hpts)
    side = np.array(side)
    pts = np.concatenate([p1, p2, hp])
    kind = np.concatenate([np.zeros(len(p1)), np.ones(len(p2)), np.full(len(hp), 2)])
    n = len(pts)
    rng = np.random.default_rng(9)
    golds = np.stack([PP.rgb(c) for c in ("#F2B25E", "#ffd98a", "#ffe9c4")])
    pinks = np.stack([PP.rgb(c) for c in ("#EE62A6", "#f6a0c8", "#EA5A5E")])
    pick = rng.integers(0, 3, n)
    sides = np.concatenate([np.zeros(len(p1) + len(p2), int), side])
    hearts = np.where((sides == 0)[:, None], golds[pick], pinks[pick])
    white = np.where((kind == 0)[:, None], PP.rgb("#fff4e4"), PP.rgb("#ffe9c4"))
    col = np.where((kind == 2)[:, None], hearts, white)
    col = col * rng.uniform(0.8, 1.15, (n, 1))
    _T.update(pts=pts, kind=kind, col=col.astype(np.float32), start=np.stack([
        rng.uniform(-200, W + 200, n), rng.uniform(-300, 900, n)], 1), delay=rng.uniform(0, 1, n),
        tw=rng.uniform(0, 2 * np.pi, n), size=rng.uniform(0.6, 2.4, n), drift=rng.normal(0, 1, (n, 2)))
    return _T


def night(t, end_at):
    """How much of the night remains (1 at the start, 0 once the morning has come)."""
    return 1.0 - ss(end_at - 3.2, end_at, t)


def draw_night_sky(P, t, R, end_at):
    """Stars that twinkle with the harp and high strings, shooting stars in the nine colours on the drum and
    cymbal hits, coloured lights on the dark water."""
    nk = night(t, end_at)
    if nk <= 0.01:
        return
    rng_n = 520
    i = np.arange(rng_n)
    sx = (np.sin(i * 12.9898) * 43758.5453) % 1.0 * W
    sy = (np.sin(i * 78.233) * 12543.123) % 1.0 * 700
    hp = R.env("harp", t) + R.env("high", t)
    tw = 0.55 + 0.45 * np.sin(2.3 * t + i * 1.7) + 0.4 * hp * (i % 5 == 0)
    sz = 0.8 + 1.8 * ((np.sin(i * 3.1) * 999) % 1.0 > 0.9)
    splat(P, sx, sy, np.array([1.0, 0.96, 0.9], np.float32), sz, np.clip(tw, 0, 1.4) * 0.9 * nk)
    # shooting stars: one on each cymbal, snare and strong drum hit of the opening
    hits = [float(b) for b in R.beats if 0.6 < b < 7.7]       # one shooting star on each beat of the card
    for j, h in enumerate(hits):
        u = t - math.ceil(h * 60 - 1e-6) / 60
        if not 0 <= u < 0.9:
            continue
        x0, y0 = 200 + 1500 * rnd(j, 1), 60 + 300 * rnd(j, 2)
        ang = math.radians(160 + 30 * rnd(j, 3)) if rnd(j, 4) > 0.5 else math.radians(20 - 30 * rnd(j, 3))
        L = 300 * min(u / 0.25, 1.0)
        hx, hy = x0 + math.cos(ang) * 700 * u, y0 + math.sin(ang) * 260 * u + 80 * u
        n = 40
        f = np.linspace(0, 1, n)
        xs, ys = hx - math.cos(ang) * L * f, hy - math.sin(ang) * L * f * 0.37
        c = PP.rgb(GLOW9[j % 9])
        splat(P, xs, ys, np.clip(c * 1.3, 0, 1), np.where(f < 0.05, 2.5, 1.0), (1 - f) ** 2 * (1 - u / 0.9) * 1.6 * nk)
    # coloured lights on the dark water (reflections of the nine colours), bobbing with the bass
    b = R.env("bass", t)
    for k in range(18):
        x = 120 + k * 100 + 30 * math.sin(0.6 * t + k)
        y = 800 + 120 * rnd(k, 7) + 4 * math.sin(1.4 * t + k) * (1 + b)
        c = PP.rgb(NINE[k % 9])
        xs = x + np.linspace(-14, 14, 15)
        splat(P, xs, np.full(15, y), np.clip(c * 1.2, 0, 1), 1.0, 0.7 * nk * (0.6 + 0.4 * math.sin(2 * t + k)))


def draw_title_card(P, t, R, t_form, t_go):
    """The song title (Cormorant Garamond) with the event line in italic and a thin gold rule, its letters
    assembling out of glittering star particles on the beats and dissolving back into them; a particle heart in
    gold and rose above."""
    if t > t_go + 1.8:
        return
    D = _title_points()
    pts, start, delay = D["pts"], D["start"], D["delay"]
    # arrival: the heart first, then the title sweeping left to right, then the event line
    order = np.where(D["kind"] == 2, 0.0, np.where(D["kind"] == 0, 0.35 + 0.5 * (pts[:, 0] - 450) / 1020,
                                                   1.0 + 0.4 * (pts[:, 0] - 450) / 1020))
    ta = t_form + 1.1 * order + 0.5 * delay
    u = np.clip((t - ta + 1.3) / 1.3, 0, 1)
    e = 1 - (1 - u) ** 3
    x = start[:, 0] + (pts[:, 0] - start[:, 0]) * e
    y = start[:, 1] + (pts[:, 1] - start[:, 1]) * e
    # leaving: they lift and drift away as glitter (left to right), the heart last
    lv = np.clip((t - (t_go + 0.5 * order / 1.4 + 0.2 * delay)) / 1.0, 0, 1)
    e2 = lv * lv * (3 - 2 * lv)
    x = x + ((x - 960) * 1.8 + D["drift"][:, 0] * 120) * e2          # they spread along the horizon...
    y = y + (HORIZON_Y - y) * e2                                     # ...and settle on it as the first gold
    bt = R.beat(t)
    tw = 0.65 + 0.35 * np.sin(5 * t + D["tw"]) + 0.3 * bt
    a = np.clip(u * 1.6, 0, 1) * (1 - lv) * tw
    splat(P, x, y, D["col"], D["size"], a * 0.9)
    # the crisp letters settle in as the glitter lands, and fade as it leaves
    ka = ss(t_form + 1.6, t_form + 2.6, t) * (1 - ss(t_go, t_go + 1.0, t))
    if ka > 0.01:
        TITLE_SIZE, SUB_SIZE = sizes()
        glow(P, 960, TITLE_Y, 300, "#ffd9a0", 0.22 * ka)
        P.text(SONG_TITLE, BOLD, TITLE_SIZE, (960, TITLE_Y), "#fff4e4", shadow=None, alpha=ka, anchor="mm")
        P.text(CARD_LINE, ITALIC, SUB_SIZE, (960, SUB_Y), "#ffe9c4", shadow=None, alpha=ka * 0.95, anchor="mm")
    rk = (1 - ss(t_go, t_go + 1.0, t))
    rw = 0.045 * W * ss(t_form + 1.2, t_form + 3.2, t)       # the gold rule draws out from its middle
    if rw > 1 and rk > 0.01:
        P.layer(np.array([[960 - rw, RULE_Y - 1.3], [960 + rw, RULE_Y - 1.3], [960 + rw, RULE_Y + 1.3],
                          [960 - rw, RULE_Y + 1.3]]), "#e8c070", shadow=None, rim=0.0, alpha=rk)


# ================================================================= 2. the corner logo (bottom left)

_LOGO = {}


def _logo(height):
    key = round(height, 2)
    if key not in _LOGO:
        _LOGO[key] = brand.logo_rgba(height * 4, glow=0.35, glow_color="#FFF3DA")   # drawn large, laid in smaller
    return _LOGO[key]


def draw_corner(P, t, windows):
    """Anthony's corner logo (shared layout): the official emblem bottom left, the song title (white serif)
    beside it and "The Words of Mother's Love That Bring Peace" in italic beneath, forming over 1.2 s."""
    k = 0.0
    for a, b in windows:
        k = max(k, ss(a, a + 1.2, t) * (1 - ss(b - 1.0, b, t)))
    if k <= 0.01:
        return
    lh = 0.085 * H
    lg = _logo(lh)
    ih = lh * (1 + 2 * 0.06)                       # the picture is the logo plus its padding
    iw = ih * lg.shape[1] / lg.shape[0]
    cx, cy = X(0.075), Y(0.085)
    glow(P, 380, 985, 240, (0.05, 0.08, 0.2), -0.16 * k)    # a soft shade so the white words read on a light scene
    composite(P, lg, cx - iw / 2, cy - ih / 2, alpha=k, height=ih)
    ts = fit(SONG_TITLE, BOLD, 0.165 * W)
    es = fit(EVENT, ITALIC, 0.19 * W)
    P.text(SONG_TITLE, BOLD, ts, (X(0.205), Y(0.105)), "#FFFFFF", shadow=(2, 3, 5, 0.5), alpha=k, anchor="mm")
    P.text(EVENT, ITALIC, es, (X(0.215), Y(0.07)), "#ffe9c4", shadow=(2, 3, 5, 0.5), alpha=k * ss(0.4, 1.0, k),
           anchor="mm")


# ================================================================= 3. the world becomes the emblem; 4. the end card

EARTH_R = 0.075 * H     # the Earth's radius (shared layout)
EMB_C = (960.0, Y(0.62))  # where the Earth forms and the emblem's globe sits (shared layout)
EMB_H = 250.0           # set below so the emblem's globe is exactly the Earth
_E = {}


def _emblem_geom():
    """The globe's centre and radius inside the emblem picture (measured from the drawn ring), so the Earth can
    become exactly that globe."""
    if "g" in _E:
        return _E["g"]
    im = brand.logo_rgba(EMB_H, parts=["ring"])
    a = im[..., 3] > 100
    ys, xs = np.nonzero(a)
    cx, cy = (xs.min() + xs.max()) / 2.0, (ys.min() + ys.max()) / 2.0
    r = (xs.max() - xs.min()) / 2.0
    _E["g"] = (cx, cy, r, im.shape[1], im.shape[0])
    return _E["g"]


def earth_radius():
    return EARTH_R


def _fit_emblem():
    global EMB_H
    g = _emblem_geom()
    EMB_H = EMB_H * EARTH_R / g[2]
    _E.pop("g", None)


_fit_emblem()


def _land():
    if "land" not in _E:
        _E["land"] = np.asarray(Image.open(LAND).convert("L"), np.uint8) > 127
    return _E["land"]


def draw_earth(P, t, cx, cy, r, alpha, spin):
    """A paper Earth: blue sea, green land (Natural Earth), a lit rim, turning slowly."""
    if alpha <= 0.01 or r < 2:
        return
    k = P.k
    R_ = r * k
    x0, y0 = int(cx * k - R_) - 2, int(cy * k - R_) - 2
    n = int(2 * R_) + 5
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    X = (xx + x0 - cx * k) / R_
    Y = (yy + y0 - cy * k) / R_
    rr = X * X + Y * Y
    inside = rr < 1.0
    Z = np.sqrt(np.clip(1 - rr, 0, 1))
    tilt = math.radians(18)
    Yt = Y * math.cos(tilt) - Z * math.sin(tilt)
    Zt = Y * math.sin(tilt) + Z * math.cos(tilt)
    lat = np.arcsin(np.clip(-Yt, -1, 1))
    lon = np.arctan2(X, Zt) + spin
    land = _land()
    li = ((0.5 - lat / np.pi) * (land.shape[0] - 1)).astype(np.int32)
    lj = (((lon / (2 * np.pi) + 0.5) % 1.0) * (land.shape[1] - 1)).astype(np.int32)
    is_land = land[np.clip(li, 0, land.shape[0] - 1), np.clip(lj, 0, land.shape[1] - 1)]
    sea, grn = PP.rgb("#4E9EEA"), PP.rgb("#5ABA5A")
    col = np.where(is_land[..., None], grn, sea)
    light = 0.72 + 0.28 * np.clip(-X * 0.45 - Y * 0.6 + Z * 0.75, 0, 1)
    col = col * light[..., None]
    rim = np.clip((rr - 0.86) / 0.14, 0, 1)
    col = col + (1 - col) * (rim * 0.45)[..., None]
    edge = np.clip((1.0 - np.sqrt(rr)) * R_ / 1.2, 0, 1) * inside
    m = (edge * alpha)[..., None]
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + n, P.w), min(y0 + n, P.h)
    if X1 <= X0 or Y1 <= Y0:
        return
    sl = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
    reg = P.img[Y0:Y1, X0:X1]
    g = (1.0 + 0.04 * P.grain[Y0:Y1, X0:X1])[..., None]
    reg[:] = reg * (1 - m[sl]) + col[sl] * g * m[sl]


def emblem_layer(P, t, parts, draw, alpha, scale=1.0):
    """The emblem with chosen parts and drawing progress, its globe centred on EMB_C."""
    if alpha <= 0.01:
        return
    gcx, gcy, gr, iw, ih = _emblem_geom()
    im = brand.logo_rgba(EMB_H * 2, parts=parts, draw=draw)     # twice the size, laid in at EMB_H (crisp)
    h = ih * scale
    x = EMB_C[0] - gcx * scale
    y = EMB_C[1] - gcy * scale
    composite(P, im, x, y, alpha=alpha, height=h)


def draw_world_to_emblem(P, t, R, tl):
    """tl: dict with 'earth' (the Earth appears), 'morph' (it becomes the globe), 'done' (the emblem is whole)."""
    te, tm, td = tl["earth"], tl["morph"], tl["done"]
    if t < te - 0.2:
        return
    from songs.s05_rich import glow
    r = earth_radius()
    cx, cy = EMB_C
    grow = ss(te - 0.2, te + 1.0, t)
    a_e = grow * (1 - ss(tm + 0.2, tm + 1.1, t))
    glow(P, cx, cy, r * 2.2, (1.0, 0.92, 0.7), 0.45 * grow * (1 - ss(td, td + 3, t) * 0.6))
    flash = math.exp(-max(t - math.ceil(tm * 60) / 60, 0) / 0.4) if t >= tm else 0.0
    if t >= tm:
        # the ring and the globe's grid form in place over the Earth, the hearts and branches assemble round it
        u = lambda a, b: ss(tm + a, tm + b, t)
        parts = {"heart_r": u(0.5, 1.3), "heart_l": u(0.6, 1.4), "ring": u(0.0, 0.5), "globe": u(0.3, 1.0),
                 "grid": u(0.1, 0.9), "branch_l": u(0.9, 1.7), "branch_r": u(1.0, 1.8)}
        draw = {"grid": u(0.1, 1.0), "branch_l": u(0.9, 1.9), "branch_r": u(1.0, 2.0)}
        q = lambda v: round(v * 12) / 12      # drawing steps (keeps the logo pictures few, so it is fast)
        parts = {k_: q(v) for k_, v in parts.items()}
        draw = {k_: q(v) for k_, v in draw.items()}
        sc = 1.0 + 0.012 * math.sin(1.1 * t) * ss(td, td + 2, t)
        emblem_layer(P, t, parts, draw, 1.0, sc)
    draw_earth(P, t, cx, cy, r * (0.2 + 0.8 * grow), a_e, 0.35 * t)
    if flash > 0:
        glow(P, cx, cy, r * 2.6, (1.0, 0.95, 0.8), 0.9 * flash)


_SYM = {}


def _symbol(i):
    """The i-th expression's symbol as points of its line art (p3d.brand_symbols, symbol units about 1 across)."""
    if i not in _SYM:
        from p3d.words import LABELS
        _SYM[i] = np.asarray(brand.symbol_points(LABELS[i], n=420)["xy"], np.float64)
    return _SYM[i]


def orbit_lights(P, t, R, tl, garland_pos):
    """The nine expression lights (each its campaign symbol in its colour) rise from the pond's flowers one by one,
    circle the Earth, and fly into the emblem as it forms."""
    te, tm = tl["earth"], tl["morph"]
    if t < te - 0.5 or t > tm + 1.6:
        return
    from songs.s05_rich import glow
    r = earth_radius()
    cx, cy = EMB_C
    bt = R.beat(t)
    for i, c in enumerate(NINE):
        t0 = te - 0.3 + 0.12 * i
        u = ss(t0, t0 + 1.2, t)
        if u <= 0:
            continue
        th = 2 * math.pi * i / 9 + 1.4 * max(t - te, 0) + 0.3
        ox = cx + 1.75 * r * math.cos(th)
        oy = cy + 0.55 * r * math.sin(th) - 0.18 * r * math.cos(th)
        gx, gy = garland_pos(i)
        x, y = gx + (ox - gx) * u, gy + 14 + (oy - gy - 14) * u - 90 * math.sin(math.pi * u)
        into = ss(tm - 0.2, tm + 0.9, t)
        x, y = x + (cx - x) * into, y + (cy - y) * into
        a = 1 - ss(tm + 0.6, tm + 1.2, t)
        size = (18 + 6 * bt) * (1 - 0.6 * into)
        col = PP.rgb(c)
        glow(P, x, y, 50 + 20 * bt, np.clip(col * 1.2 + 0.1, 0, 1), 0.55 * a)
        # a short trail
        for j in range(1, 7):
            th2 = th - 0.07 * j
            tx = cx + 1.75 * r * math.cos(th2)
            ty = cy + 0.55 * r * math.sin(th2) - 0.18 * r * math.cos(th2)
            tx, ty = gx + (tx - gx) * u, gy + 14 + (ty - gy - 14) * u
            tx, ty = tx + (cx - tx) * into, ty + (cy - ty) * into
            P.layer(PP.circle(tx, ty, size * 0.42 * (1 - j / 8), n=14), c, shadow=None, rim=0.0, alpha=a * 0.5 * (1 - j / 7))
        # the expression's own symbol (the campaign's line art, as the other songs show it), drawn in light
        sym = _symbol(i)
        S_ = size * 3.2
        dots = [PP.circle(x + px * S_, y - py * S_, 1.7, n=6) for px, py in sym[::2]]
        P.layer(dots, NINE[i], shadow=None, rim=0.0, alpha=a)      # painted in its true colour on the bright sky
        glow(P, x, y, S_ * 0.5, "#FFFFFF", 0.35 * a)


def draw_end_card(P, t, tl):
    """The end card (shared layout, the pastel version for this morning pond): the song title 2.35 Earth radii
    below the emblem's centre, "The Words of Mother's Love That Bring Peace" 3.05 radii below, painted #3a2a5a and
    #5a4070 with a white glow, sparkling hearts about the emblem. No date, time or place."""
    from songs import s05_pond as POND
    td = tl["done"]
    k0 = ss(td - 1.6, td, t)
    if k0 <= 0.01:
        return
    k = P.k
    R_ = EARTH_R
    rows = [(SONG_TITLE, "cormorant-garamond-latin-700-normal.ttf", BOLD, 6.2, 2.35, "#3a2a5a", 0.0),
            (EVENT, "cormorant-garamond-latin-600-italic.ttf", ITALIC, 6.6, 3.05, "#5a4070", 0.5)]
    for txt, fname, ffile, wr, below, c, d in rows:
        kk = ss(td - 1.6 + d, td + d * 0.6, t)
        if kk <= 0.01:
            continue
        size = fit(txt, ffile, wr * R_)
        POND.draw_text(P.img, txt, fname, size * k, EMB_C[0] * k, (EMB_C[1] + below * R_) * k, POND.rgb(c), kk,
                       "#FFFFFF", 0.8, anchor="mm")
    # sparkling hearts in the nine colours drifting about the emblem
    for i in range(30):
        ph = (0.05 * t + rnd(i, 5)) % 1.0
        x = EMB_C[0] + (rnd(i, 6) - 0.5) * 9.0 * R_ + 20 * math.sin(0.7 * t + i)
        y = EMB_C[1] + 1.2 * R_ + (rnd(i, 8) - 0.5) * 2.5 * R_ - ph * 1.6 * R_
        a = k0 * min(1.0, ph * 4) * (1 - ss(0.8, 1.0, ph))
        sz = R_ * (0.12 + 0.12 * rnd(i, 7))
        P.layer(PP.heart(x, y, sz, 1.0, 0.2 * math.sin(t + i)), NINE[i % 9], shadow=None, rim=0.4, alpha=a * 0.9)
        glow(P, x, y, sz * 1.2, NINE[i % 9], 0.4 * a)
