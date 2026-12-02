#!/usr/bin/env python3
"""Song 7, May No One Ever Feel Lonely: "Where love reaches, no one is alone" (approved design, 2026-12-02).

Design: project-docs/concert-bible/songs/s07.md (the concert bible's section 0: reflect the Mother's Love and Peace
Day campaign). A hillside neighbourhood at golden afternoon; warm words go out from one home to its neighbours
(Greeting), to a home gone dim (Consideration), across the valley to the far towns (Respect), and where all the
streams of kind words meet they give way to each other and flow on (Concession) until, at dusk, the whole world is
reached. Carnations, blossoms and leaves drift; kind words travel as ribbons and speech bubbles of light in many
languages. No people. Everything is drawn by this file (numpy, PIL); the music timing is measured (numbers only,
tools/s07_rich); the title card, corner logo and Earth-to-emblem ending are the concert's shared bookends
(engine/concert_bookends.py via engine/songs/s07_bookends.py, composited by tools/s07_flock).

    python tools/s07_love/s07_love.py --stills 30,57,70,116,180,215 --outdir out/stills
    S07_BOOKENDS=1 FEATURES=... python tools/s07_love/s07_love.py --range 0 600 --out out/part0.mp4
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
sys.path.insert(0, os.path.join(ROOT, "tools", "s07_flock"))
sys.path.insert(0, os.path.join(ROOT, "tools", "s07_rich"))
import s07_flock as F  # noqa: E402  (text, soft light, shared bookends compositing)
from music_react_s07 import React  # noqa: E402

FONTS = os.path.join(ROOT, "fonts")
rgb, smooth, ease, window, strike, key = F.rgb, F.smooth, F.ease, F.window, F.strike, F.key
MUSIC_END, HOLD = 243.5, 15.0
TOTAL = MUSIC_END + HOLD

# measured moments (recording seconds; sung-line starts from the sync job's word timing, the words stay in Drive)
FILL, V1, WISH1, ANSWER1, LIFT1, CARE, UNITE = 13.68, 25.10, 37.66, 51.96, 53.33, 65.72, 72.48
V2, CALL1, CALL2, LIFT2, JOY, HUSH, V3, WISH3 = 83.90, 90.60, 92.50, 112.23, 123.62, 136.60, 147.18, 160.36
LIFT3, PRACTICE, GOBACK, PEAK, LASTLINE = 174.70, 191.92, 204.12, 209.23, 223.90
BK_WORLD = F.BK_WORLD                                    # 234.5: the shared Earth ending takes over
WORLD_T = PRACTICE                                       # the valley gives way to the whole land

GREETING, CONSIDERATION, RESPECT, RESPECT_GLOW, CONCESSION = "#EA5A5E", "#EE62A6", "#667AF6", "#97A5FA", "#62B2FA"
FOUR = [GREETING, CONSIDERATION, RESPECT_GLOW, CONCESSION]
HELLOS = ["¿Cómo estás?", "Comment ça va ?", "Tudo bem?", "Habari yako?", "Kumusta ka?",
          "Wie geht’s?", "Come stai?", "How are you?", "Cheer up!", "Gracias", "Merci", "Asante", "Obrigado",
          "Salamat", "Danke", "Grazie", "Can I help?", "Thank you", "Hola", "Bonjour", "Jambo", "Olá"]

W = H = 0
R = None


def font(name, px):
    return ImageFont.truetype(os.path.join(FONTS, name), max(6, int(px)))


def hsh(*v):
    return F.hsh(*v)


# ------------------------------------------------------------------------------------------------ light of day
DAY = [  # (time, sky top, sky middle, horizon, sun colour, land tint, sun x, sun y)
    (0.0, "#9cb7d6", "#f5dcb6", "#f8e6c8", "#fff1cf", (1.0, 1.0, 1.0), 0.80, 0.24),
    (V2, "#97aed2", "#f3d3ac", "#f6dfbe", "#ffecc4", (1.0, 0.98, 0.96), 0.74, 0.28),
    (HUSH, "#8f9fcc", "#efc6a2", "#f4d4b0", "#ffe2b2", (0.98, 0.94, 0.92), 0.68, 0.33),
    (WISH3, "#7f87c0", "#e9b29a", "#f2c4a0", "#ffd9a4", (0.96, 0.88, 0.88), 0.62, 0.38),
    (PEAK, "#5c5f9c", "#d79aa0", "#f2c39a", "#ffd9a8", (0.92, 0.84, 0.88), 0.55, 0.43),
    (LASTLINE, "#3d4478", "#c58aa0", "#efb894", "#ffd0a0", (0.86, 0.80, 0.88), 0.50, 0.46),
    (TOTAL, "#2c3366", "#a87896", "#e0a48a", "#ffc890", (0.80, 0.76, 0.86), 0.50, 0.48),
]


def day(t):
    vals = [key(t, [(k[0], k[i]) for k in DAY]) for i in range(1, 8)]
    return vals


# ---------------------------------------------------------------------------------------------- the painting
class Layer:
    """A painted depth layer (RGBA, k times the picture's size) and the windows on it (layer pixel coords)."""

    def __init__(self, k, depth):
        self.k, self.depth = k, depth
        self.LW, self.LH = int(W * k), int(H * k)
        self.img = None
        self.wins = []          # (x, y, size, t_on, group)


def _ridge(LW, by, amp, seed, waves=(5.1, 11.0, 29.0)):
    r = np.random.default_rng(seed)
    ph = r.random(4) * 6.28
    xs = np.arange(LW) / LW
    return by - amp * (0.5 + 0.3 * np.sin(xs * waves[0] + ph[0]) + 0.15 * np.sin(xs * waves[1] + ph[1])
                       + 0.05 * np.sin(xs * waves[2] + ph[2]))


def _paint_hill(arr, ridge, col, LH, shade=0.18):
    yy = np.arange(LH, dtype=np.float32)[:, None]
    ry = (ridge * LH).astype(np.float32)[None, :]
    m = np.clip((yy - ry) / 2.0, 0, 1)
    sh = np.clip((yy - ry) / (LH * 0.3), 0, 1)
    c = rgb(col)[None, None, :] * (1 - shade * sh[..., None])
    arr[..., :3] = arr[..., :3] * (1 - m[..., None]) + c * m[..., None]
    arr[..., 3] = np.maximum(arr[..., 3], m)


def _houses(d, specs, roof=(196, 112, 92), wall=(250, 238, 220)):
    out = []
    for (x, y, s) in specs:
        w, h = 1.3 * s, 0.9 * s
        d.rectangle([x - w / 2, y - h, x + w / 2, y], fill=wall + (255,))
        d.polygon([(x - w / 2 - 0.12 * s, y - h), (x + w / 2 + 0.12 * s, y - h), (x, y - h - 0.6 * s)], fill=roof + (255,))
        d.rectangle([x - w / 2, y - 0.05 * s, x + w / 2, y], fill=(222, 206, 186, 255))
        wx, wy, ws = x - 0.25 * s, y - 0.55 * h, 0.24 * s
        d.rectangle([wx - ws / 2, wy - ws / 2, wx + ws / 2, wy + ws / 2], fill=(112, 116, 136, 255))
        d.rectangle([x + 0.18 * s, y - 0.5 * h, x + 0.38 * s, y], fill=(150, 98, 82, 255))
        out.append((wx, wy, ws))
    return out


def _carnation(d, x, y, r, col, seed):
    rng = np.random.default_rng(seed)
    d.line([(x, y + r * 0.3), (x + r * 0.1, y + r * 1.9)], fill=(96, 150, 92, 255), width=max(2, int(r * 0.12)))
    for _ in range(14):
        a = rng.random() * 6.28
        rr = r * (0.3 + 0.7 * rng.random())
        cx, cy = x + math.cos(a) * rr * 0.5, y + math.sin(a) * rr * 0.4
        d.polygon([(cx + math.cos(a + j * 0.9) * r * 0.42 * (1 + 0.25 * (j % 2)),
                    cy + math.sin(a + j * 0.9) * r * 0.34 * (1 + 0.25 * (j % 2))) for j in range(7)], fill=col)


class World:
    def __init__(self):
        rng = np.random.default_rng(7)
        # far ridges with tiny distant towns (they light on Respect)
        far = Layer(1.4, 0.35)
        a = np.zeros((far.LH, far.LW, 4), np.float32)
        _paint_hill(a, _ridge(far.LW, 0.50, 0.08, 1), "#cbb6c6", far.LH, 0.1)
        _paint_hill(a, _ridge(far.LW, 0.56, 0.07, 2), "#c0bfa6", far.LH, 0.12)
        far.img = a
        # the valley with its towns
        mid = Layer(1.8, 0.65)
        a = np.zeros((mid.LH, mid.LW, 4), np.float32)
        r1, r2 = _ridge(mid.LW, 0.55, 0.07, 3), _ridge(mid.LW, 0.64, 0.06, 4)
        _paint_hill(a, r1, "#b6c79e", mid.LH)
        _paint_hill(a, r2, "#a9c08c", mid.LH)
        mid.img = a
        # the neighbourhood hill (near)
        near = Layer(2.4, 1.0)
        a = np.zeros((near.LH, near.LW, 4), np.float32)
        rn = _ridge(near.LW, 0.66, 0.07, 5, waves=(3.0, 7.0, 19.0))
        _paint_hill(a, rn, "#9bb57e", near.LH, 0.22)
        near.img = a
        self.layers = [far, mid, near]
        self.ridges = dict(far=_ridge(far.LW, 0.56, 0.07, 2), mid=(r1, r2), near=rn)
        self._place(rng)
        for L in self.layers:
            L.pil = Image.fromarray((np.clip(L.img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
        self.world = self._world_view()
        self.petal_sprites = self._petals()
        self._schedule()

    def _place(self, rng):
        far, mid, near = self.layers
        # far towns: tight clusters of tiny homes on the far ridge
        im = Image.fromarray((np.clip(far.img, 0, 1) * 255).astype(np.uint8), "RGBA")
        d = ImageDraw.Draw(im)
        towns = []
        for c in range(9):
            cx = (0.08 + 0.84 * (c + rng.random() * 0.6) / 9) * far.LW
            for k in range(7):
                x = cx + rng.normal(0, 22)
                y = float(self.ridges["far"][int(x) % far.LW]) * far.LH + 6 + rng.random() * 30
                towns.append((x, y, 9 + 4 * rng.random(), c))
        wins = _houses(d, [(x, y, s) for x, y, s, c in towns], roof=(184, 132, 128), wall=(240, 228, 222))
        far.wins = [(wx, wy, ws, 1e9, ("far", c)) for (wx, wy, ws), (_, _, _, c) in zip(wins, towns)]
        far.img = np.asarray(im, np.float32) / 255.0
        # valley towns
        im = Image.fromarray((np.clip(mid.img, 0, 1) * 255).astype(np.uint8), "RGBA")
        d = ImageDraw.Draw(im)
        towns = []
        for c in range(8):
            cx = (0.06 + 0.88 * (c + rng.random() * 0.6) / 8) * mid.LW
            ridge = self.ridges["mid"][c % 2]
            for k in range(9):
                x = cx + rng.normal(0, 40)
                y = float(ridge[int(x) % mid.LW]) * mid.LH + 8 + rng.random() * 50
                towns.append((x, y, 16 + 6 * rng.random(), c))
        towns.sort(key=lambda q: q[1])
        wins = _houses(d, [(x, y, s) for x, y, s, c in towns])
        mid.wins = [(wx, wy, ws, 1e9, ("mid", c)) for (wx, wy, ws), (_, _, _, c) in zip(wins, towns)]
        mid.img = np.asarray(im, np.float32) / 255.0
        # the neighbourhood: the warm home, the street of neighbours, the home apart up the hill
        im = Image.fromarray((np.clip(near.img, 0, 1) * 255).astype(np.uint8), "RGBA")
        d = ImageDraw.Draw(im)
        LW, LH = near.LW, near.LH
        # a winding street (light cream path)
        path = [(0.22 + 0.62 * u + 0.05 * math.sin(u * 9), 0.93 - 0.30 * u + 0.03 * math.sin(u * 5)) for u in
                np.linspace(0, 1, 60)]
        d.line([(x * LW, y * LH) for x, y in path], fill=(238, 222, 190, 255), width=int(0.012 * LW))
        self.street = path
        specs, roles = [], []
        hero = (0.34 * LW, 0.90 * LH, 0.048 * LW)
        specs.append(hero), roles.append("hero")

        def size_at(y):
            return (0.010 + 0.024 * max(y - 0.6, 0) / 0.35) * LW

        def free(x, y, s_):
            return all(math.hypot(x - a_, (y - b_) * 1.6) > 1.25 * (s_ + s2) for a_, b_, s2 in specs)

        for i in range(60):          # neighbours along the street, both sides, with room between them
            u = (i + 0.5) / 60
            x, y = path[min(int(u * 59), 59)]
            side = 1 if i % 2 else -1
            s_ = size_at(y)
            px, py = x * LW + side * s_ * 1.4, y * LH - (0 if side > 0 else s_ * 0.3)
            if free(px, py, s_) and sum(1 for q in roles if q == "street") < 18:
                specs.append((px, py, s_))
                roles.append("street")
        for i in range(400):         # the rest of the hillside, spaced out
            x = 0.03 + 0.94 * rng.random()
            y = float(self.ridges["near"][int(x * LW) % LW]) + 0.03 + rng.random() * 0.30
            s_ = size_at(y)
            if free(x * LW, y * LH, s_) and abs(x - 0.70) > 0.07 and sum(1 for q in roles if q == "hill") < 20:
                specs.append((x * LW, y * LH, s_))
                roles.append("hill")
        # round garden trees between the homes
        for i in range(60):
            x = rng.random()
            y = float(self.ridges["near"][int(x * LW) % LW]) + 0.02 + rng.random() * 0.32
            rr = size_at(y) * (0.45 + 0.3 * rng.random())
            if free(x * LW, y * LH, rr * 0.6):
                d.ellipse([x * LW - rr, y * LH - 2.2 * rr, x * LW + rr, y * LH - 0.2 * rr],
                          fill=(120 + int(30 * rng.random()), 168, 106, 255))
                d.line([(x * LW, y * LH - 0.4 * rr), (x * LW, y * LH)], fill=(132, 104, 84, 255), width=max(2, int(rr * 0.18)))
        lonely = (0.70 * LW, float(self.ridges["near"][int(0.70 * LW)]) * LH + 0.03 * LH, 0.014 * LW)
        specs.append(lonely), roles.append("lonely")
        order = np.argsort([s[1] for s in specs])
        specs = [specs[i] for i in order]
        roles = [roles[i] for i in order]
        wins = _houses(d, specs)
        # carnations on the warm home's sill; a bare garden by the home apart (it blooms on Consideration)
        hi = roles.index("hero")
        hx, hy, hs = specs[hi]
        for k in range(4):
            _carnation(d, hx - 0.42 * hs + k * 0.12 * hs, hy - 0.62 * hs, 0.08 * hs, (240, 96, 110, 255), 10 + k)
        self.hero = (hx, hy, hs)
        self.lonely = specs[roles.index("lonely")]
        near.wins = [(wx, wy, ws, 1e9, (role, i)) for i, ((wx, wy, ws), role) in enumerate(zip(wins, roles))]
        near.img = np.asarray(im, np.float32) / 255.0

    def _world_view(self):
        """The whole land at dusk with its curve (from WORLD_T): towns everywhere, joined by kind words."""
        rng = np.random.default_rng(21)
        k = 1.4
        LW, LH = int(W * k), int(H * k)
        xs = np.arange(LW, dtype=np.float32)[None, :]
        yy = np.arange(LH, dtype=np.float32)[:, None]
        curve = LH * 0.46 + ((xs - LW / 2) / LW) ** 2 * LH * 0.32
        land = np.clip((yy - curve) / 3.0, 0, 1)
        depth = np.clip((yy - curve) / (LH * 0.5), 0, 1)
        col = rgb("#8a7a96") * (1 - depth[..., None]) + rgb("#5d5a78") * depth[..., None]
        tex = ndimage.gaussian_filter(np.random.default_rng(4).random((LH // 4, LW // 4)).astype(np.float32), 3)
        tex = np.asarray(Image.fromarray((tex * 255).astype(np.uint8)).resize((LW, LH), Image.BILINEAR), np.float32) / 255
        col = col * (0.9 + 0.2 * tex[..., None])
        img = np.dstack([col, land]).astype(np.float32)
        towns = []
        for i in range(70):
            x = rng.random() * LW
            y = float(curve[0, int(x)]) + (0.015 + 0.48 * rng.random() ** 1.3) * LH
            if y < LH - 10:
                towns.append((x, y, 0.8 + 3.0 * (y - LH * 0.46) / (LH * 0.54)))
        towns.sort(key=lambda q: math.hypot((q[0] - LW * 0.5) / LW, (q[1] - LH * 0.75) / LH))
        links = []
        for i, (x, y, s) in enumerate(towns):
            dd = sorted(((x - a) ** 2 + (y - b) ** 2, j) for j, (a, b, _) in enumerate(towns) if j != i)
            for _, j in dd[:2]:
                if j > i:
                    links.append((i, j))
        return dict(img=Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8), "RGBA"), towns=towns,
                    links=links, LW=LW, LH=LH, rng_seed=5)

    def _petals(self):
        out = []
        for kind in range(6):
            n = 48
            im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            c = n / 2
            if kind < 3:     # blossoms
                col = [(255, 214, 222, 235), (255, 236, 228, 235), (246, 186, 204, 235)][kind]
                for j in range(5):
                    a = j * 2 * math.pi / 5
                    x, y = c + math.cos(a) * n * 0.2, c + math.sin(a) * n * 0.2
                    d.ellipse([x - n * 0.17, y - n * 0.17, x + n * 0.17, y + n * 0.17], fill=col)
                d.ellipse([c - n * 0.08, c - n * 0.08, c + n * 0.08, c + n * 0.08], fill=(255, 226, 150, 255))
            elif kind < 5:   # leaves
                d.polygon([(c - n * 0.4, c), (c, c - n * 0.14), (c + n * 0.4, c), (c, c + n * 0.14)],
                          fill=(132, 186, 116, 225) if kind == 3 else (160, 200, 120, 225))
                d.line([(c - n * 0.35, c), (c + n * 0.35, c)], fill=(110, 160, 96, 255), width=1)
            else:            # a carnation
                _carnation(d, c, c - n * 0.1, n * 0.28, (240, 96, 110, 255), 3)
            out.append(np.asarray(im, np.float32) / 255.0)
        return out

    # ................................................................................................ the story
    def _schedule(self):
        far, mid, near = self.layers
        wins = near.wins
        hero = [i for i, w in enumerate(wins) if w[4][0] == "hero"][0]
        street = [i for i, w in enumerate(wins) if w[4][0] == "street"]
        hill = [i for i, w in enumerate(wins) if w[4][0] == "hill"]
        lonely = [i for i, w in enumerate(wins) if w[4][0] == "lonely"][0]
        hx, hy = wins[hero][0], wins[hero][1]
        street.sort(key=lambda i: math.hypot(wins[i][0] - hx, wins[i][1] - hy))
        t_on = {hero: -1.0}
        msgs = []          # (t0, layer, from index, to index, colour, text or None)
        gb = R.beats_from(LIFT1, 40)
        prev = hero
        for n, i in enumerate(street[:12]):           # Greeting: door to door down the street, one home per beat
            t_on[i] = gb[n] + 0.9
            msgs.append((gb[n], "near", prev if n % 3 else hero, i, GREETING, HELLOS[n % len(HELLOS)] if n % 2 == 0 else None))
            prev = i
        # Consideration: the kind words reach the home apart; it warms once they arrive
        cb = R.beats_from(CARE + 0.4, 8)
        for n in range(4):
            src = street[min(11, n * 3)]
            msgs.append((cb[n], "near", src, lonely, CONSIDERATION, ["Can I help?", None, "Con cariño", None][n]))
        t_on[lonely] = cb[3] + 1.4
        ub = R.beats_from(UNITE, 40)                  # the rest of the hillside joins, one home per beat
        rest = street[12:] + hill
        rest.sort(key=lambda i: math.hypot(wins[i][0] - hx, wins[i][1] - hy))
        for n, i in enumerate(rest):
            t_on[i] = ub[min(n, len(ub) - 1)] + 0.5
        near.wins = [(w[0], w[1], w[2], t_on.get(i, 1e9), w[4]) for i, w in enumerate(wins)]
        # Respect: across the valley and back, the far towns light town by town
        rb = R.beats_from(LIFT2, 60)
        towns_mid = sorted(set(w[4][1] for w in mid.wins))
        towns_far = sorted(set(w[4][1] for w in far.wins))
        tmid = {c: rb[2 * n] + 0.8 for n, c in enumerate(towns_mid)}
        tfar = {c: rb[16 + 2 * n] + 0.8 for n, c in enumerate(towns_far)}
        mid.wins = [(w[0], w[1], w[2], tmid[w[4][1]] + 0.15 * (k % 5), w[4]) for k, w in enumerate(mid.wins)]
        far.wins = [(w[0], w[1], w[2], tfar[w[4][1]] + 0.1 * (k % 5), w[4]) for k, w in enumerate(far.wins)]
        self.respect_msgs = [(rb[2 * n], c) for n, c in enumerate(towns_mid)] + \
                            [(rb[16 + 2 * n], c) for n, c in enumerate(towns_far)]
        self.msgs = msgs
        self.hero_i, self.lonely_i = hero, lonely
        # the whole land: towns light outward from the near side, one cluster per beat, all by the peak
        wb = R.beats_from(WORLD_T, 30)
        self.world_on = [wb[min(int(n / len(self.world["towns"]) * 22), 29)] for n in range(len(self.world["towns"]))]


# ------------------------------------------------------------------------------------------------- the camera
CAM = [  # (time, centre x, centre y, visible share of the near layer)
    (0.0, 0.42, 0.74, 0.50), (FILL, 0.40, 0.75, 0.47), (V1, 0.40, 0.76, 0.46), (WISH1, 0.43, 0.75, 0.48),
    (LIFT1, 0.46, 0.75, 0.50), (CARE, 0.58, 0.70, 0.52), (UNITE, 0.55, 0.70, 0.62), (V2, 0.50, 0.58, 0.85),
    (LIFT2, 0.50, 0.55, 0.98), (JOY, 0.50, 0.55, 1.00), (HUSH, 0.50, 0.56, 0.96), (V3, 0.50, 0.55, 0.98),
    (LIFT3, 0.50, 0.55, 1.00), (WORLD_T, 0.50, 0.55, 1.00), (TOTAL, 0.50, 0.55, 1.00),
]


def cam(t):
    cx, cy, z = (float(v) for v in key(t, [(k[0], (k[1], k[2], k[3])) for k in CAM]))
    # always moving: a slow drift, a breath with the loudness, a small push on each downbeat
    cx += 0.012 * math.sin(t * 0.11) + 0.006 * math.sin(t * 0.29 + 1.0)
    cy += 0.006 * math.sin(t * 0.17)
    z *= 1.0 - 0.025 * R.env_smooth("loudness", t, 1.5, what="camera breathes with the loudness") \
        - 0.004 * R.down(t, 0.8, what="camera nudge on the downbeat")
    z = min(z, 1.0)
    cx = min(max(cx, z / 2), 1 - z / 2)
    cy = min(max(cy, z / 2), 1 - z / 2)
    return cx, cy, z


def layer_view(L, c):
    cx, cy, z = c
    v = z ** L.depth
    lx = 0.5 + (cx - 0.5) * L.depth
    ly = 0.5 + (cy - 0.5) * L.depth
    lx = min(max(lx, v / 2), 1 - v / 2)
    ly = min(max(ly, v / 2), 1 - v / 2)
    return lx, ly, v


def to_screen(L, view, x, y):
    lx, ly, v = view
    return (x / L.LW - (lx - v / 2)) / v * W, (y / L.LH - (ly - v / 2)) / v * H, 1.0 / (v * L.k)


def draw_layer(Fr, L, view, tint):
    lx, ly, v = view
    x0, y0 = (lx - v / 2) * L.LW, (ly - v / 2) * L.LH
    t = L.pil.transform((W, H), Image.EXTENT, (x0, y0, x0 + v * L.LW, y0 + v * L.LH), resample=Image.BILINEAR)
    a = np.asarray(t, np.float32) / 255.0
    al = a[..., 3:]
    Fr *= 1 - al
    Fr += a[..., :3] * al * np.asarray(tint, np.float32)


# ------------------------------------------------------------------------------------------------- the film
WORDS = [  # (label, lines, colour (glow), in, read from, read to, out): large, where the story calls for them
    ("Greeting", ["“How are you?”"], GREETING, LIFT1, LIFT1 + 1.2, 61.6, 63.0),
    ("Consideration", ["“Can I give you a hand", "with anything?”"], CONSIDERATION, CARE, CARE + 1.3, 74.6, 76.0),
    ("Respect", ["“I’d love to hear more", "about your thoughts.”"], RESPECT_GLOW, LIFT2, LIFT2 + 1.3,
     121.0, 122.6),
    ("Concession", ["“Please, after you.”"], CONCESSION, LIFT3, LIFT3 + 1.2, 183.0, 184.6),
]


class Film:
    def __init__(self):
        self.Wd = World()
        self.bk = F.Bookends() if os.environ.get("S07_BOOKENDS") == "1" else None
        paint = {"Respect": RESPECT}
        self.blocks = [F.text_block(lines, label=lab, label_color=paint.get(lab, col), glow_color=col,
                                    size=150 if len(lines) == 1 else 116) for (lab, lines, col, *_r) in WORDS]
        self.text_boxes = []
        self.f_bub = font("jost-latin-500-normal.ttf", 26 * H / 1080)

    # ............................................................................................ pieces
    def sky(self, t, c):
        top, mid, hor, sunc, tint, sx, sy = day(t)
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
        u = np.clip(yy / 0.62, 0, 1)[..., None]
        col = np.where(u < 0.5, top + (mid - top) * smooth(u / 0.5), mid + (hor - mid) * smooth((u - 0.5) / 0.5))
        Fr = np.broadcast_to(col, (H, W, 3)).copy()
        xs = np.arange(W, dtype=np.float32)[None, :]
        sxp, syp = float(sx) * W - (c[0] - 0.5) * W * 0.3, float(sy) * H - (c[1] - 0.6) * H * 0.3
        d2 = ((xs - sxp) ** 2 + ((yy * H - syp) * 1.4) ** 2) / W ** 2
        loud = R.env_smooth("loudness", t, 1.0, what="the sun warms with the loudness")
        g = np.exp(-d2 / 0.02) * (0.45 + 0.35 * loud) + np.exp(-d2 / 0.0008) * 0.9
        Fr += g[..., None] * sunc * (1 - Fr)
        return Fr, tint, (sxp, syp)

    def windows(self, Fr, t, views):
        bt = R.beat(t, 0.3, what="windows breathe on the beat")
        for L, view in zip(self.Wd.layers, views):
            for (wx, wy, ws, ton, g) in L.wins:
                if t < ton:
                    continue
                a = t - ton
                k = smooth(a / 0.35) * (1.0 + 0.8 * math.exp(-a / 0.4)) * (0.85 + 0.15 * bt)
                x, y, s = to_screen(L, view, wx, wy)
                if -40 < x < W + 40 and -40 < y < H + 40:
                    r = max(0.8, ws * s * W * 0.55 / W * L.k * 0 + ws * s * L.k * W / L.LW * 0.55)
                    F.add_light(Fr, x, y, r, rgb("#ffe3a8"), 1.3 * k)
                    F.add_light(Fr, x, y, r * 4.5, rgb("#ffc070"), 0.32 * k)

    def ribbons(self, Fr, ov, d, t, views):
        """Kind words travelling from home to home as ribbons of light, with speech bubbles on some."""
        far, mid, near = self.Wd.layers
        vnear = views[2]
        bubbles = []

        def arc_pts(a, b, u_end, lift=0.25, n=40):
            pts = []
            for u in np.linspace(0, u_end, n):
                x = a[0] + (b[0] - a[0]) * u
                y = a[1] + (b[1] - a[1]) * u - math.sin(math.pi * u) * (abs(b[0] - a[0]) * lift + 20)
                pts.append((x, y))
            return pts

        def ribbon(a, b, t0, col, text, travel=1.2, life=7.0, width=3.0, lift=0.25):
            age = t - t0
            if age < 0 or age > travel + life:
                return
            u = min(age / travel, 1.0)
            fade = 1.0 - ease(age, travel + life * 0.4, travel + life)
            pts = arc_pts(a, b, u, lift)
            c = tuple(int(v * 255) for v in rgb(col)) + (int(220 * fade),)
            if len(pts) > 1:
                d.line(pts, fill=c, width=max(1, int(width * H / 1080)), joint="curve")
            hx, hy = pts[-1]
            if u < 1.0:
                F.add_light(Fr, hx, hy, 5 * H / 1080, rgb("#fff6e4"), 1.4)
                F.add_light(Fr, hx, hy, 16 * H / 1080, rgb(col), 0.6)
            elif age < travel + 0.6:      # it arrives: a small burst of the word's colour at the door
                k = math.exp(-(age - travel) / 0.2)
                F.add_light(Fr, b[0], b[1], 30 * H / 1080, rgb(col), 0.7 * k)
            if text and age < travel + 3.5:
                bubbles.append((hx, hy - 34 * H / 1080, text, col, 1.0 - ease(age, travel + 2.5, travel + 3.5)))

        wins = near.wins
        for (t0, lay, i, j, col, text) in self.Wd.msgs:
            a = to_screen(near, vnear, wins[i][0], wins[i][1])
            b = to_screen(near, vnear, wins[j][0], wins[j][1])
            ribbon(a[:2], b[:2], t0, col, text, life=5.0 if col == GREETING else 9.0, width=3.5)
        # Respect: words go across the valley to each town and come back from it (listened to)
        vmid, vfar = views[1], views[0]
        hx, hy, _ = to_screen(near, vnear, self.Wd.hero[0], self.Wd.hero[1] - self.Wd.hero[2] * 0.5)
        for n, (t0, c) in enumerate(self.Wd.respect_msgs):
            L, v = (mid, vmid) if n < 8 else (far, vfar)
            ws = [w for w in L.wins if w[4][1] == c]
            tx = sum(w[0] for w in ws) / len(ws)
            ty = sum(w[1] for w in ws) / len(ws)
            b = to_screen(L, v, tx, ty)
            src = (W * (0.25 + 0.5 * hsh(n, 3)), H * 0.92)
            ribbon(src, b[:2], t0, RESPECT_GLOW, HELLOS[(n * 3) % len(HELLOS)], travel=1.6, life=8.0, width=2.5, lift=0.18)
            ribbon(b[:2], (src[0] + 60, src[1]), t0 + 2.0, GREETING if n % 2 else CONSIDERATION,
                   HELLOS[(n * 3 + 7) % len(HELLOS)] if n % 3 == 0 else None, travel=1.6, life=6.0, width=2.0, lift=0.14)
        # dusk: kind words link town to town; Concession: at the crossings the streams give way and flow on
        if t > WISH3 - 1 and t < WORLD_T + 2.5:
            k = ease(t, WISH3 - 1, WISH3 + 3) * (1 - ease(t, WORLD_T, WORLD_T + 2.5))
            towns = []
            for L, v in ((mid, vmid), (far, vfar)):
                for c in sorted(set(w[4][1] for w in L.wins)):
                    ws = [w for w in L.wins if w[4][1] == c]
                    p = to_screen(L, v, sum(w[0] for w in ws) / len(ws), sum(w[1] for w in ws) / len(ws))
                    towns.append(p[:2])
            for n in range(len(towns) - 1):
                a, b = towns[n], towns[(n * 5 + 3) % len(towns)]
                col = FOUR[n % 4]
                ph = (t * 0.35 + n * 0.13) % 1.0
                pts = arc_pts(a, b, 1.0, 0.12, 30)
                c = tuple(int(v * 255) for v in rgb(col)) + (int(170 * k),)
                d.line(pts, fill=c, width=max(1, int(2 * H / 1080)), joint="curve")
                p = pts[int(ph * 29)]
                F.add_light(Fr, p[0], p[1], 4 * H / 1080, rgb("#fff6e4"), 0.9 * k)
            # Concession: the streams of kind words from the towns meet at a crossing; each gives way (waits its
            # turn, a few beats apart), then they flow on together toward home on the horizon
            ck = ease(t, LIFT3, LIFT3 + 1.0) * (1 - ease(t, WORLD_T, WORLD_T + 2.5))
            if ck > 0:
                cxp, cyp = W * 0.50, H * 0.66
                hx2, hy2 = W * 0.60, H * 0.43
                turns = R.beats_from(LIFT3 + 1.0, 30)
                merged = 0.0
                for s_, p in enumerate(towns[:8]):
                    turn = turns[min(s_ * 3, 29)]
                    go = ease(t, turn, turn + 2.0)
                    col = FOUR[s_ % 4]
                    pts = arc_pts(p, (cxp, cyp), 1.0, 0.05, 30)
                    c = tuple(int(v * 255) for v in rgb(col)) + (int(200 * ck),)
                    d.line(pts, fill=c, width=max(1, int(3 * H / 1080)), joint="curve")
                    # a bead of light waits at the crossing until its turn, then joins the stream
                    q = pts[int(min(0.9 + 0.1 * go, 1.0) * 29)] if go < 1 else (cxp, cyp)
                    F.add_light(Fr, q[0], q[1], 6 * H / 1080, rgb("#fff6e4"), 0.9 * ck)
                    merged += go
                if merged > 0:
                    u = min(1.0, merged / 3.0)
                    pts = arc_pts((cxp, cyp), (hx2, hy2), u, 0.03, 40)
                    for wdt, al in ((18, 70), (9, 140), (4, 230)):
                        d.line(pts, fill=(255, 236, 200, int(al * ck)), width=max(1, int(wdt * H / 1080)), joint="curve")
                    for m in range(12):
                        ph = (t * 0.5 + m / 12) % 1.0
                        if ph < u:
                            pp = pts[int(ph / max(u, 1e-3) * (len(pts) - 1))]
                            F.add_light(Fr, pp[0], pp[1], 5 * H / 1080, rgb(FOUR[m % 4]), 0.9 * ck)
        return bubbles

    def draw_bubbles(self, Fr, bubbles):
        if not bubbles:
            return
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        f = self.f_bub
        sz = 26 * H / 1080
        for (x, y, text, col, a) in bubbles:
            if a <= 0.02:
                continue
            tw = f.getlength(text)
            w, h = tw + sz * 1.2, sz * 1.8
            c = tuple(int(v * 255) for v in rgb(col))
            d.rounded_rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], radius=h / 2,
                                fill=(255, 250, 242, int(235 * a)), outline=c + (int(255 * a),), width=max(1, int(3 * H / 1080)))
            d.polygon([(x - 8, y + h / 2 - 2), (x + 8, y + h / 2 - 2), (x, y + h / 2 + 14)], fill=(255, 250, 242, int(235 * a)))
            d.text((x - tw / 2, y - sz * 0.62), text, font=f, fill=(150, 70, 70, int(255 * a)))
        A = np.asarray(ov, np.float32) / 255.0
        Fr *= 1 - A[..., 3:]
        Fr += A[..., :3] * A[..., 3:]

    def petals(self, Fr, t):
        """Blossoms, leaves and a few carnations drifting on the air; the high strings and loudness bring more."""
        dens = 0.35 + 0.4 * R.env_smooth("strings_high", t, 1.0, what="petals drift with the strings") + \
            0.25 * R.env_smooth("loudness", t, 2.0) + 0.6 * window(t, PEAK - 0.1, PEAK + 0.5, PEAK + 6, PEAK + 12)
        wind = 0.02 + 0.03 * R.env_smooth("loudness", t, 2.0, what="the breeze")
        n_all = 110
        for i in range(n_all):
            if hsh(i, 1) > dens:
                continue
            kind = 5 if i % 23 == 0 else int(hsh(i, 2) * 5)
            period = 14 + 10 * hsh(i, 3)
            ph = (t / period + hsh(i, 4)) % 1.0
            x = ((hsh(i, 5) + ph * (0.6 + wind * 8) + 0.03 * math.sin(t * 0.7 + i)) % 1.2 - 0.1) * W
            y = (-0.1 + ph * 1.2) * H + 0.02 * H * math.sin(t * 1.1 + i * 0.7)
            spr = self.Wd.petal_sprites[kind]
            s = (0.5 + 0.9 * hsh(i, 6)) * H / 1080 * (1.6 if kind == 5 else 1.0)
            n = max(6, int(spr.shape[0] * s))
            im = Image.fromarray((spr * 255).astype(np.uint8), "RGBA").resize((n, n), Image.BILINEAR)\
                .rotate((t * 40 * (hsh(i, 7) - 0.5) + i * 37) % 360)
            A = np.asarray(im, np.float32) / 255.0
            F._over(Fr, A[..., :3], A[..., 3] * 0.95, int(x - n / 2), int(y - n / 2))

    def world_view(self, t):
        """The whole land at dusk, from WORLD_T: towns light outward one cluster per beat; kind words link them."""
        top, mid, hor, sunc, tint, sx, sy = day(t)
        Wv = self.Wd.world
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
        u = np.clip(yy / 0.5, 0, 1)[..., None]
        Fr = np.broadcast_to(top + (hor - top) * smooth(u), (H, W, 3)).copy()
        xs = np.arange(W, dtype=np.float32)[None, :]
        d2 = ((xs - W * 0.5) ** 2 + ((yy * H - H * 0.44) * 1.4) ** 2) / W ** 2
        Fr += (np.exp(-d2 / 0.02) * 0.7 + np.exp(-d2 / 0.0008) * 0.9)[..., None] * sunc * (1 - Fr)
        z = 0.80 - 0.18 * ease(t, WORLD_T, BK_WORLD) - 0.01 * math.sin(t * 0.2)   # rising slowly: more world in view
        z = 1.0 - (1.0 - z)
        v = 0.80 + 0.2 * ease(t, WORLD_T, BK_WORLD)
        lx, ly = 0.5 + 0.02 * math.sin(t * 0.07), 0.6 - 0.06 * ease(t, WORLD_T, BK_WORLD)
        lx, ly = min(max(lx, v / 2), 1 - v / 2), min(max(ly, v / 2), 1 - v / 2)
        LW, LH = Wv["LW"], Wv["LH"]
        x0, y0 = (lx - v / 2) * LW, (ly - v / 2) * LH
        im = Wv["img"].transform((W, H), Image.EXTENT, (x0, y0, x0 + v * LW, y0 + v * LH), resample=Image.BILINEAR)
        A = np.asarray(im, np.float32) / 255.0
        Fr *= 1 - A[..., 3:]
        Fr += A[..., :3] * A[..., 3:]

        def scr(x, y):
            return (x / LW - (lx - v / 2)) / v * W, (y / LH - (ly - v / 2)) / v * H

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        towns = Wv["towns"]
        on = self.Wd.world_on
        for (i, j) in Wv["links"]:
            tl = max(on[i], on[j])
            if t < tl:
                continue
            k = ease(t, tl, tl + 1.0)
            a, b = scr(*towns[i][:2]), scr(*towns[j][:2])
            pts = [(a[0] + (b[0] - a[0]) * u_, a[1] + (b[1] - a[1]) * u_ - math.sin(math.pi * u_) * abs(b[0] - a[0]) * 0.12)
                   for u_ in np.linspace(0, k, 24)]
            col = FOUR[(i + j) % 4]
            c = tuple(int(v_ * 255) for v_ in rgb(col)) + (210,)
            d.line(pts, fill=c, width=max(1, int((1.5 + towns[i][2] * 0.6) * H / 1080)), joint="curve")
        A = np.asarray(ov, np.float32) / 255.0
        Fr += (1 - np.clip(Fr, 0, 1)) * np.asarray(ov.filter(ImageFilter.GaussianBlur(6)), np.float32)[..., :3] / 255.0 \
            * np.asarray(ov.filter(ImageFilter.GaussianBlur(6)), np.float32)[..., 3:] / 255.0 * 1.2
        Fr *= 1 - A[..., 3:]
        Fr += A[..., :3] * A[..., 3:]
        bt = R.beat(t, 0.3)
        flood = window(t, PEAK - 0.05, PEAK + 0.1, PEAK + 1.0, PEAK + 6.0)
        for n, (x, y, s) in enumerate(towns):
            if t < on[n]:
                continue
            k = smooth((t - on[n]) / 0.4) * (1 + 0.8 * math.exp(-(t - on[n]) / 0.4)) * (0.85 + 0.15 * bt)
            sx_, sy_ = scr(x, y)
            for m in range(int(3 + 3 * s)):
                F.add_light(Fr, sx_ + (hsh(n, m) - 0.5) * 30 * s, sy_ + (hsh(n, m, 2) - 0.5) * 10 * s, 1.5 + s * 0.6,
                            rgb("#ffd48a"), 1.0 * k)
            F.add_light(Fr, sx_, sy_, 14 * s, rgb("#ffc070"), (0.35 + 0.3 * flood) * k)
        if flood > 0:
            g = np.exp(-((yy - 0.45) / 0.35) ** 2)[..., None]
            Fr += (1 - np.clip(Fr, 0, 1)) * flood * 0.35 * g * rgb("#ffd68a")
        return Fr

    # ............................................................................................ a frame
    def frame(self, t):
        c = cam(t)
        if t < WORLD_T + 2.5:
            Fr, tint, sun = self.sky(t, c)
            views = [layer_view(L, c) for L in self.Wd.layers]
            # the far hills and towns, the valley, the neighbourhood (each moves at its own depth)
            for L, view in zip(self.Wd.layers, views):
                draw_layer(Fr, L, view, tint)
            self.windows(Fr, t, views)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            bubbles = self.ribbons(Fr, ov, d, t, views)
            glow = ov.filter(ImageFilter.GaussianBlur(7 * H / 1080))
            G = np.asarray(glow, np.float32) / 255.0
            Fr += (1 - np.clip(Fr, 0, 1)) * G[..., :3] * G[..., 3:] * 1.3
            A = np.asarray(ov, np.float32) / 255.0
            Fr *= 1 - A[..., 3:]
            Fr += A[..., :3] * A[..., 3:]
            self.draw_bubbles(Fr, bubbles)
            # the home apart: a bare garden that blooms when the kind words arrive (Consideration)
            lw = self.Wd.layers[2].wins[self.Wd.lonely_i]
            bl = ease(t, lw[3], lw[3] + 3.0)
            if bl > 0:
                x, y, s = to_screen(self.Wd.layers[2], views[2], self.Wd.lonely[0], self.Wd.lonely[1])
                for m in range(7):
                    F.add_light(Fr, x + (m - 3) * 14 * s * W / 1000, y + 4, 6 * H / 1080,
                                rgb(["#f0606e", "#fa96aa", "#ffd6de"][m % 3]), 0.9 * bl)
            if t > WORLD_T - 0.5:
                a = ease(t, WORLD_T - 0.5, WORLD_T + 2.5)
                Fr = Fr * (1 - a) + self.world_view(t) * a
        else:
            Fr = self.world_view(t)
        self.petals(Fr, t)
        # key moments strike on their measured frame: a soft burst of the word's colour
        for (tk, colr) in ((LIFT1, GREETING), (CARE, CONSIDERATION), (LIFT2, RESPECT_GLOW), (LIFT3, CONCESSION),
                           (PEAK, "#fff1cf")):
            a = t - tk
            if 0 <= a < 2.0:
                k = math.exp(-a / 0.35)
                F.add_light(Fr, W * 0.5, H * 0.30, (0.08 + 0.12 * a) * W, rgb(colr), 0.45 * k)
        # the words, large, when the story calls for them
        self.text_boxes = []
        for blk, (lab, lines, col, a0, r0, r1, a1) in zip(self.blocks, WORDS):
            if a0 <= t <= a1:
                amt = 1 - ease(t, r1, a1)
                rv = ease(t, a0, r0)
                gb = 1 + 0.4 * R.env("vocals", t, what="the words breathe with the voice") + 1.5 * math.exp(-(t - a0) / 0.3)
                b = F.put_text(Fr, blk, 0.5, 0.21, amt, rv, gb)
                if b:
                    self.text_boxes.append(b)
        img = Image.fromarray((np.clip(Fr, 0, 1) * 255 + 0.5).astype(np.uint8))
        if self.bk is not None and self.bk.needed(t):
            out = F.compose(np.asarray(img, np.float32) / 255.0, self.bk.frame(t), t)
            img = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8))
        elif t < 1.0:
            img = Image.eval(img, lambda v: int(v * (0.06 + 0.94 * t)))
        return np.asarray(img)


CUE_LIST = [
    ("Title card", 0.0), ("The neighbourhood", FILL), ("Verse 1", V1), ("Greeting", LIFT1), ("Consideration", CARE),
    ("The hillside joins", UNITE), ("Verse 2: the valley", V2), ("Respect", LIFT2), ("The far towns answer", JOY),
    ("The hush", HUSH), ("Verse 3: dusk", V3), ("Concession", LIFT3), ("The whole land", WORLD_T), ("Peak", PEAK),
    ("The world", LASTLINE), ("The Earth", BK_WORLD), ("Music ends: the hold", MUSIC_END),
]


def write_cues(outdir):
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "cues.csv"), "w") as f:
        f.write("name,start_seconds,start_timecode_60fps\n")
        for name, t in CUE_LIST + [("End of hold", TOTAL)]:
            fr = int(round(t * 60))
            f.write(f"{name},{t:.4f},{fr // 216000:02d}:{fr // 3600 % 60:02d}:{fr // 60 % 60:02d}:{fr % 60:02d}\n")
    with open(os.path.join(outdir, "cues.py"), "w") as f:
        f.write('"""Song 7 (Where love reaches, no one is alone): cue markers, recording seconds (automated, unverified by ear)."""\n')
        f.write(f"TOTAL = {TOTAL}\nCUES = [\n")
        for name, t in CUE_LIST:
            f.write(f"    ({name!r}, {t}, None),\n")
        f.write("]\n")


def main():
    global R, W, H
    if "--cues" in sys.argv:
        write_cues(sys.argv[sys.argv.index("--cues") + 1])
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", type=int, default=1080)
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--out", default="out/part.mp4")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--crf", type=int, default=16)
    a = ap.parse_args()
    R = React()
    F.R = R
    H = a.res
    W = H * 16 // 9
    F.H, F.W = H, W
    film = Film()
    if a.stills:
        os.makedirs(a.outdir, exist_ok=True)
        for s in a.stills.split(","):
            t = float(s)
            Image.fromarray(film.frame(t)).save(os.path.join(a.outdir, f"s07love_{a.res}p_t{t:06.2f}.png"))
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
