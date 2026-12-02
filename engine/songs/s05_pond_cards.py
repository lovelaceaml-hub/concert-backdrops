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
ITALIC = PP.font("cormorant-garamond-latin-600-italic.ttf")
LABEL = PP.font("jost-latin-500-normal.ttf")
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
SONG_TITLE = "God Bless You!"
EVENT = "The Words of Mother’s Love That Bring Peace"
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

TITLE_Y, SUB_Y, RULE_Y = 420.0, 488.0, 522.0
HORIZON_Y = 590.0
_T = {}


def _title_points():
    if "pts" in _T:
        return _T
    tm = text_mask(SONG_TITLE, SERIF, 142, (960, TITLE_Y))
    sm = text_mask(EVENT, ITALIC, 52, (960, SUB_Y))
    p1, p2 = lattice(tm, 3, 1), lattice(sm, 3, 2)
    # the particle heart above: the left half gold, the right half rose
    hpts = []
    rng = np.random.default_rng(3)
    while len(hpts) < 3600:
        u, v = rng.uniform(-1.2, 1.2), rng.uniform(-1.1, 1.2)
        # implicit heart (x^2 + y^2 - 1)^3 - x^2 y^3 <= 0 (y up)
        if (u * u + v * v - 1) ** 3 - u * u * v ** 3 <= 0:
            hpts.append((960 + u * 82, 232 - v * 74))
    hp = np.array(hpts)
    pts = np.concatenate([p1, p2, hp])
    kind = np.concatenate([np.zeros(len(p1)), np.ones(len(p2)), np.full(len(hp), 2)])
    n = len(pts)
    rng = np.random.default_rng(9)
    gold, rose, white = PP.rgb("#FFD860"), PP.rgb("#FF6F9A"), np.array([1.0, 0.97, 0.9], np.float32)
    col = np.where((kind == 2)[:, None], np.where((pts[:, 0] < 960)[:, None], gold, rose), white)
    col = col * rng.uniform(0.75, 1.15, (n, 1))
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
    hits = sorted(set([round(float(x), 2) for g in ("cymbal", "snare") for x in R.hits_in(g, 0.3, end_at - 2.0)[0]] +
                      [round(float(x), 2) for x in R.hits_in("kick", 0.3, end_at - 2.0, 0.6)[0]]))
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
        c = PP.rgb(NINE[j % 9])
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
    if t > t_go + 2.6:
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
    lv = np.clip((t - (t_go + 0.8 * order / 1.4 + 0.4 * delay)) / 2.2, 0, 1)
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
        glow(P, 960, TITLE_Y - 40, 360, (0.55, 0.5, 0.9), 0.25 * ka)
        P.text(SONG_TITLE, SERIF, 142, (960, TITLE_Y), "#FFF8EC", shadow=None, alpha=ka)
        P.text(EVENT, ITALIC, 52, (960, SUB_Y), "#F3EAFB", shadow=None, alpha=ka * 0.95)
        rw = 150 * ss(t_form + 2.0, t_form + 3.0, t)
        P.layer(np.array([[960 - rw, RULE_Y - 1.2], [960 + rw, RULE_Y - 1.2], [960 + rw, RULE_Y + 1.2],
                          [960 - rw, RULE_Y + 1.2]]), "#E9C46A", shadow=None, rim=0.0, alpha=ka)


# ================================================================= 2. the corner logo (bottom left)

_LOGO = {}


def _logo(height):
    key = round(height, 2)
    if key not in _LOGO:
        _LOGO[key] = brand.logo_rgba(height * 4, glow=0.35, glow_color="#FFF3DA")   # drawn large, laid in smaller
    return _LOGO[key]


def draw_corner(P, t, windows):
    """Anthony's corner logo: the official emblem with the song title (white serif) and the event line in italic
    beneath, bottom left, in windows chosen where nothing important happens in that corner."""
    k = 0.0
    for a, b in windows:
        k = max(k, ss(a, a + 0.8, t) * (1 - ss(b - 0.8, b, t)))
    if k <= 0.01:
        return
    lh = 96.0
    lg = _logo(lh)
    ih = lh * lg.shape[0] / (lg.shape[0] / (1 + 2 * 0.06))    # the picture is the logo plus its padding
    x0, y0 = 92.0, H - 92.0 - lh
    from songs.s05_rich import glow
    glow(P, x0 + 260, y0 + 50, 260, (0.05, 0.08, 0.2), -0.18 * k)    # a soft shade behind the white letters
    composite(P, lg, x0 - lh * 0.06 * 1.55, y0 - lh * 0.06, alpha=k, height=ih)
    tx = x0 + lh * 1.55 + 24
    P.text(SONG_TITLE, SERIF, 44, (tx, y0 + 46), "#FFFFFF", shadow=(2, 3, 5, 0.55), alpha=k, anchor="ls")
    P.text(EVENT, ITALIC, 31, (tx, y0 + 86), "#FFFFFF", shadow=(2, 3, 5, 0.55), alpha=k * 0.95, anchor="ls")


# ================================================================= 3. the world becomes the emblem; 4. the end card

EMB_H = 250.0          # the emblem's height on the end card (design pixels)
EMB_C = (960.0, 262.0)  # where its globe sits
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
    return _emblem_geom()[2] * 0.93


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


def orbit_lights(P, t, R, tl, garland_pos):
    """The nine expression lights (the garland's nine hearts) leave the garland one by one, circle the Earth on
    the beats, and fly into the emblem as it forms. Returns the lights that pass behind the Earth (drawn first)."""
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
        P.layer(PP.heart(x, y, size * 1.6, 1.0, 0.0), c, shadow=(2, 4, 4, 0.2), rim=0.5, alpha=a)


def draw_end_card(P, t, tl):
    """The end card: the emblem and the campaign's titles over the morning sky and the mirror water (after the
    promo's pastel end card). No date, time or place."""
    from songs import s05_pond as POND
    td = tl["done"]
    k0 = ss(td - 0.9, td + 0.4, t)
    if k0 <= 0.01:
        return
    k = P.k
    rows = [("HEALING CONCERT", "jost-latin-500-normal.ttf", 30, 452, "#C9862A", 0.0, True),
            ("The Words of Mother\u2019s Love", "cormorant-garamond-latin-600-normal.ttf", 80, 532, "#2E3F86", 0.15, False),
            ("That Bring Peace", "cormorant-garamond-latin-600-italic.ttf", 62, 602, "#D94C8E", 0.3, False),
            (TAGLINE, "cormorant-garamond-latin-600-italic.ttf", 36, 690, "#2E3F86", 0.6, False)]
    for s_, f, size, y, c, d, tracked in rows:
        kk = ss(td - 0.9 + d, td - 0.2 + d, t)
        if kk <= 0.01:
            continue
        txt = "  ".join(s_) if tracked else s_
        POND.draw_text(P.img, txt, f, size * k, 960 * k, (y + 14 * (1 - kk)) * k, POND.rgb(c), kk, "#FFF8EE", 0.75)
    rw = 150 * ss(td - 0.4, td + 0.4, t)
    if rw > 1:
        POND.fill_poly(P.img, [np.array([[960 - rw, 632], [960 + rw, 632], [960 + rw, 634.5], [960 - rw, 634.5]]) * k],
                       "#D9A440", k0)
    # floating hearts of light in the nine colours, rising slowly at the sides
    for i in range(14):
        ph = (0.03 * t + rnd(i, 5)) % 1.0
        x = 120 + 1680 * rnd(i, 6) + 30 * math.sin(0.7 * t + i)
        if 560 < x < 1360:
            x += 520 if x > 960 else -520
        y = 1000 - ph * 900
        a = k0 * min(1.0, ph * 4) * (1 - ss(0.85, 1.0, ph))
        P.layer(PP.heart(x, y, 22 + 10 * rnd(i, 7), 1.0, 0.2 * math.sin(t + i)), NINE[i % 9], shadow=None, rim=0.3,
                alpha=a * 0.9)
        glow(P, x, y, 26, NINE[i % 9], 0.35 * a)
