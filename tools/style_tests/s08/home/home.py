"""Song 08, Out of Heaven, Favor From God: "Favor That Reaches Every Home" (concert bible section 0, campaign design,
project-docs/concert-bible/songs/s08.md; Anthony approved all designs on 2026-12-02).

At sunset one home's window glows warm with a mother's love, carnations on its sill. Kind words leave it in speech
bubbles (also in other languages), reach the next home, and that window lights; the words pass on down the street,
blossoms open, the street praises one another, thanks rise from every window, and in the evening village after
village across the valley lights up until the whole world is reached. Where a mother's love reaches, peace settles.
The three Words of Mother's Love of this song (Encouragement, Compliment, Gratitude) appear large in their exact
wording and colour where the story calls for them. The shared title card, corner logo, Earth-to-emblem ending and
end card come from engine/concert_bookends.py as a layer (engine/songs/s08_bookends.py), blended on top.

    python tools/style_tests/s08/home/home.py --stills 10,20,72,105,170 --outdir out/stills
    python tools/style_tests/s08/home/home.py --range 0 450 --out part00.mp4 [--bookends bk.mp4]
"""
import argparse
import math
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "hill"))
import hill as Hm  # noqa: E402  (the measured song times, music reaction, bookends plan)
from p3d import words as PW  # noqa: E402

M, T, BKP = Hm.M, Hm.T, Hm.BKP
ss, win, ease5, hx, c01, snap = Hm.ss, Hm.win, Hm.ease5, Hm.hx, Hm.c01, Hm.snap
FPS, MUSIC, TOTAL = 60, Hm.MUSIC, Hm.TOTAL
W, H = 1920, 1080
S = 1.3
WW, WH = int(W * S), int(H * S)
DB = M.downbeats
FONTS = os.path.join(ROOT, "fonts")
SERIF_I = os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf")
JOST = os.path.join(FONTS, "jost-latin-500-normal.ttf")
CJK = next((p for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                        "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf") if os.path.exists(p)), None)
HANGUL = os.path.exists("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")

ENC = (snap(T["entry"] - 0.2, 0.5), snap(T["entry"] + 6.0, 0.8))      # Encouragement on the first loud entry
CMP = (Hm.CMP[0], Hm.CMP[1])                                          # Compliment (1:10)
GRA = (Hm.GRA[0], Hm.GRA[1])                                          # Gratitude (1:41)
WORDS = (("Encouragement", ENC), ("Compliment", CMP), ("Gratitude", GRA))

SAY = dict(
    enc=["Cheer up!", "¡Ánimo!", "Courage!", "頑張って！", "Coraggio!", "힘내요!", "Força!"],
    cmp=["You're amazing!", "¡Eres increíble!", "すごいね！", "Bravo!", "멋져요!", "Super!", "Wonderful!"],
    gra=["Thank you", "고마워요", "Gracias", "Merci", "ありがとう", "Obrigado", "Danke", "Grazie", "Thank you!"],
    greet=["How are you?", "¿Cómo estás?", "Bonjour!", "안녕하세요", "こんにちは", "Olá!", "Hello!"])
COLS = dict(enc=PW.COLORS["Encouragement"], cmp=PW.GLOWS["Compliment"], gra=PW.COLORS["Gratitude"],
            greet=PW.COLORS["Greeting"])


def hour(t):
    return ss(T["favor"], T["soul"] + 20.0, t)        # 0 sunset .. 1 glowing evening


SKY0 = [(0, "#4a3a7a"), (0.4, "#c0607a"), (0.62, "#f59a6a"), (0.78, "#ffd08a"), (1, "#ffe6b8")]
SKY1 = [(0, "#0e1440"), (0.5, "#2a2e6a"), (0.75, "#6a4a86"), (0.9, "#c07a86"), (1, "#f0b090")]


def c8(c, a=255):
    c = hx(c) if isinstance(c, str) else c
    return tuple(int(255 * min(max(float(v), 0), 1)) for v in c) + (int(max(0, min(255, a))),)


def font(text, size):
    if any(0xAC00 <= ord(c) <= 0xD7AF for c in text) and not HANGUL:
        return None
    if any(ord(c) > 0x2FFF for c in text):
        return ImageFont.truetype(CJK, size) if CJK else None
    return ImageFont.truetype(JOST, size)


# --------------------------------------------------------------------------------------------- camera
CAM = [(0.0, -380.0, 170.0, 1.24), (T["favor"], -300.0, 140.0, 1.16), (T["entry"], -150.0, 90.0, 1.06),
       (T["wind"], -60.0, 60.0, 1.06), (T["brother"], 60.0, 40.0, 1.02), (T["praise"], 0.0, 40.0, 1.00),
       (T["bride"], 0.0, 30.0, 0.98), (T["thanks"], 0.0, 0.0, 0.98), (T["soul"], 0.0, -80.0, 0.95),
       (T["home"], 0.0, -160.0, 0.93), (T["lamp"], 0.0, -230.0, 0.92), (T["yarns"], 0.0, -280.0, 0.91),
       (T["climax"], 0.0, -300.0, 0.92)]
CAMD = [Hm._land(k[0]) for k in CAM]


def camera(t):
    x, y, z = CAM[0][1:]
    for (t0, kx, ky, kz), d in zip(CAM[1:], CAMD[1:]):
        if t < t0:
            break
        u = ease5((t - t0) / max(d, 4.0))
        x, y, z = x + (kx - x) * u, y + (ky - y) * u, z + (kz - z) * u
    x += 22.0 * math.sin(t * 0.067 + 0.3) + 9.0 * math.sin(t * 0.029)
    y += 8.0 * math.sin(t * 0.051 + 1.0)
    z += 0.015 * math.sin(t * 0.083 + 0.6)
    return x, y, z


# ---------------------------------------------------------------------------------------------- the village
class Village:
    def __init__(self):
        r = np.random.default_rng(8)
        self.street = []                      # near homes: (x, y, scale) world units, along a rising path
        for i in range(14):
            u = i / 13
            x = WW * (0.10 + 0.82 * u) + 30 * math.sin(i * 1.7) * S
            y = WH * (0.92 - 0.30 * u) - 25 * math.sin(i * 2.3) * S
            self.street.append((x, y, (1.55 - 0.75 * u) * S))
        # who lights when: home 0 from the start; each later home when a kind word reaches it
        self.on = [0.0] + [1e9] * 13
        self.msgs = []                        # (t0, t1, from, to, kind) bubbles travelling home to home
        plan = [(T["entry"] + 0.5, 0, 1, "enc"), (T["entry"] + 2.2, 0, 2, "enc")]
        # then on every second downbeat from the wind on, a word goes from the newest lit home to the next
        nxt = 3
        dbs = [b for b in DB if T["wind"] - 4 <= b <= T["praise"] - 1][::2]
        for b in dbs:
            if nxt >= 10:
                break
            plan.append((b, nxt - 1, nxt, "greet" if nxt % 2 else "enc"))
            nxt += 1
        dbs = [b for b in DB if T["praise"] + 1 <= b <= T["bride"] - 1][::2]
        for b in dbs:
            if nxt >= 14:
                break
            plan.append((b, nxt - 1, nxt, "cmp"))
            nxt += 1
        for (t0, a, b, kind) in plan:
            d = 1.6
            self.msgs.append((t0, t0 + d, a, b, kind))
            self.on[b] = min(self.on[b], t0 + d)
        # praise passing back and forth along the lit street while Compliment holds
        for j, b in enumerate([b for b in DB if CMP[0] <= b <= T["meet"] + 6][::1]):
            a = int(r.integers(0, 12))
            self.msgs.append((b, b + 1.4, a, a + (1 if j % 2 else -1) if 0 < a < 13 else a + 1, "cmp"))
        # far villages across the valley (evening): lit in a wave, left to right, carried by tiny words
        self.far = []
        for k in range(170):
            ridge = k % 2
            x = r.random() * WW
            y = WH * (0.47 + 0.07 * ridge) + 30 * S * math.sin(x * 0.004 / S + ridge * 2) + r.random() * 30 * S
            t_on = T["soul"] + 4 + (x / WW) * 55 + ridge * 8 + r.random() * 6
            self.far.append((x, y, (0.35 + 0.25 * ridge + 0.2 * r.random()) * S, t_on))
        self.petals = r.random((240, 6))
        self.blossom = r.random((14, 6, 3))
        self.stars = r.random((260, 3))

    def street_line(self):
        return [(x, y + 6 * s) for x, y, s in self.street]


def house(d, gd, x, y, s, lit, pop=0.0, wall="#4a3048", roof="#2e1c34"):
    w, h = 90 * s, 64 * s
    d.polygon([(x - w / 2, y), (x + w / 2, y), (x + w / 2, y - h), (x, y - h - 40 * s), (x - w / 2, y - h)], fill=c8(wall))
    d.polygon([(x - w / 2 - 8 * s, y - h + 2), (x, y - h - 44 * s), (x + w / 2 + 8 * s, y - h + 2)], fill=c8(roof))
    ww, wh = 26 * s, 24 * s
    for dx in (-18 * s, 18 * s):
        box = (x + dx - ww / 2, y - h * 0.62 - wh / 2, x + dx + ww / 2, y - h * 0.62 + wh / 2)
        if lit > 0.01:
            d.rectangle(box, fill=c8(hx("#1a1424") * (1 - lit) + hx("#ffe6b8") * lit))
            g = (50 + 60 * pop) * s
            gd.ellipse((box[0] - g, box[1] - 0.8 * g, box[2] + g, box[3] + 0.8 * g),
                       fill=c8(hx("#b07a40") * lit * (0.9 + 0.6 * pop)))
        else:
            d.rectangle(box, fill=c8("#1a1424"))
    d.rectangle((x - 9 * s, y - 30 * s, x + 9 * s, y), fill=c8("#2a1a2a"))


def carnation(d, x, y, s, col):
    d.line([(x, y), (x + 3 * s, y + 46 * s)], fill=c8("#5a8a4a"), width=max(int(3 * s), 1))
    for k in range(12):
        a = k * 2 * math.pi / 12
        r = (7 + 4 * (k % 2)) * s
        d.ellipse((x + r * math.cos(a) - 6 * s, y + r * math.sin(a) * 0.8 - 6 * s, x + r * math.cos(a) + 6 * s,
                   y + r * math.sin(a) * 0.8 + 6 * s), fill=c8(col if k % 3 else "#f6a0c8"))
    d.ellipse((x - 5 * s, y - 5 * s, x + 5 * s, y + 5 * s), fill=c8("#d84a8a"))


_bub = {}


def bubble_img(text, kind, size):
    key = (text, kind, size)
    if key in _bub:
        return _bub[key]
    f = font(text, size)
    if f is None:
        _bub[key] = None
        return None
    probe = ImageDraw.Draw(Image.new("L", (4, 4)))
    tw = probe.textlength(text, font=f)
    pad = size * 0.65
    w, h = int(tw + 2 * pad), int(size * 1.7)
    im = Image.new("RGBA", (w + 8, h + int(size * 0.7) + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, w + 4, h + 4), radius=h / 2, fill=(255, 248, 238, 238), outline=c8(COLS[kind]),
                        width=max(2, size // 12))
    d.polygon([(w / 2 - size * 0.3, h + 2), (w / 2 + size * 0.3, h + 2), (w / 2 + size * 0.1, h + size * 0.7)],
              fill=(255, 248, 238, 238))
    d.text((w / 2 + 4, h / 2 + 4), text, font=f, fill=c8("#3a2a4a"), anchor="mm")
    _bub[key] = im
    return im


# ---------------------------------------------------------------------------------------------- renderer
class Renderer:
    def __init__(self, bookends=None):
        self.V = Village()
        self.bk = None
        if bookends:
            self.bk = subprocess.Popen(["ffmpeg", "-v", "error", "-i", bookends, "-f", "rawvideo", "-pix_fmt",
                                        "rgb24", "-"], stdout=subprocess.PIPE)
        self.yy, self.xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.vign = 1.0 - 0.26 * ((self.xx / W - 0.5) ** 2 * 1.4 + (self.yy / H - 0.5) ** 2 * 2.0)
        self.word_cache = {}

    def tf(self, cam, depth):
        cx, cy, z = cam
        zz = 1.10 * (1.0 + (z - 1.0) * (0.3 + 0.7 * depth))
        k = zz / S
        ox = W / 2 - (WW / 2 + cx * (0.25 + 0.75 * depth)) * k
        oy = H / 2 - (WH / 2 + cy * (0.25 + 0.75 * depth)) * k
        return k, min(max(ox, W - WW * k), 0.0), min(max(oy, H - WH * k), 0.0)

    def screen(self, im, cam, depth):
        k, ox, oy = self.tf(cam, depth)
        coef = (1 / k, 0, -ox / k, 0, 1 / k, -oy / k)
        return np.asarray(im.transform((W, H), Image.AFFINE, coef, Image.BILINEAR), np.float32) / 255.0

    def sky(self, t):
        h = hour(t)
        g = Hm.grad(SKY0, H) * (1 - h) + Hm.grad(SKY1, H) * h
        img = np.repeat(g[:, None, :], W, axis=1)
        sun = (1 - ss(T["soul"] - 8, T["soul"], t))
        sy = 0.30 * H + 0.22 * H * ss(T["favor"], T["soul"], t)
        d = np.hypot(self.xx - 0.66 * W, self.yy - sy)
        img += hx("#fff0c8") * (np.exp(-(d / 320) ** 2) * 0.55 * sun)[..., None]
        sk = ss(T["soul"] - 6, T["soul"] + 12, t)
        if sk > 0:
            for x, y, s in self.V.stars:
                xi, yi = int(x * (W - 1)), int(y * H * 0.55)
                img[yi, xi] += 0.7 * sk * (0.4 + 0.6 * s) * (0.6 + 0.4 * math.sin(t * (1 + 2 * s) + 9 * x))
        # late in the evening the curve of the world shows above the far hills
        wk = ss(T["yarns"], T["climax"], t)
        if wk > 0:
            r = np.hypot(self.xx - W / 2, self.yy - 3300)
            img += hx("#9ad0ff") * (np.exp(-((r - 2900) / 22) ** 2) * 0.7 * wk)[..., None]
        return img

    def far_layer(self, t):
        """Far hills and the villages across the valley (they light in the evening)."""
        V = self.V
        im = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
        gl = Image.new("RGB", (WW, WH), (0, 0, 0))
        d, gd = ImageDraw.Draw(im), ImageDraw.Draw(gl)
        h = hour(t)
        for base, amp, col, f, ph in ((0.50, 70, "#6a4a7a", 0.004, 1.0), (0.58, 50, "#4a3058", 0.006, 2.0)):
            c = hx(col) * (1 - 0.45 * h)
            pts = [(x, WH * base - amp * S * (0.5 + 0.5 * math.sin(x * f / S + ph)) - 0.3 * amp * S *
                    math.sin(x * f * 2.7 / S + 1)) for x in range(0, WW + 21, 20)]
            d.polygon(pts + [(WW, WH), (0, WH)], fill=c8(c))
        for x, y, s, t_on in V.far:
            if y > WH * 0.75:
                continue
            lit = ss(t_on, t_on + 0.8, t)
            house(d, gd, x, y, s, lit, pop=math.exp(-max(t - t_on, 0) / 0.6) * (t >= t_on), wall="#2a1e3a", roof="#1c1228")
        # tiny words hopping between the far villages as the wave travels
        for x, y, s, t_on in V.far[::6]:
            age = t - t_on
            if 0 <= age < 1.6:
                txt = SAY["greet"][int(x) % 7]
                b = bubble_img(txt, "greet", 22)
                if b is not None:
                    a = min(age / 0.3, 1) * (1 - ss(1.1, 1.6, age))
                    bb = b.copy()
                    bb.putalpha(bb.getchannel("A").point(lambda v: int(v * a)))
                    im.alpha_composite(bb, (int(x - b.width / 2), int(y - 90 * s / S - b.height - age * 30)))
        return im, gl

    def near_layer(self, t, beat):
        V = self.V
        tm = min(t, MUSIC)
        im = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
        gl = Image.new("RGB", (WW, WH), (0, 0, 0))
        d, gd = ImageDraw.Draw(im), ImageDraw.Draw(gl)
        h = hour(t)
        # the near hill with the street
        pts = [(x, WH * 0.66 + 70 * S * math.sin(x * 0.0021 / S + 0.6) - 0.16 * x) for x in range(0, WW + 21, 20)]
        d.polygon(pts + [(WW, WH), (0, WH)], fill=c8(hx("#3a2448") * (1 - 0.35 * h)))
        line = V.street_line()
        d.line(line, fill=c8(hx("#7a5a6a") * (1 - 0.4 * h)), width=int(10 * S), joint="curve")
        loud = M.loud(tm)
        warm = 0.85 + 0.25 * c01(M.env("mid", tm), 0.4, 1.0)
        # the two paths of light from both ends of the street meet in the middle (1:27)
        pk = win(t, T["bride"], T["thanks"] + 4, 1.0, 3.0)
        if pk > 0:
            u = ss(T["bride"] + 0.5, T["meet"], t)
            n = len(line)
            mid = n // 2
            for a, b, col in ((0, mid, COLS["enc"]), (n - 1, mid, COLS["cmp"])):
                seg = line[a:b + 1] if a < b else line[b:a + 1][::-1]
                k = max(int(len(seg) * u), 1)
                part = seg[:k + 1]
                if len(part) > 1:
                    d.line(part, fill=c8(col, 230 * pk), width=int(6 * S), joint="curve")
                    gd.line(part, fill=c8(hx(col) * 0.6 * pk), width=int(30 * S), joint="curve")
            r = t - T["meet"]
            if 0 <= r < 4:
                x, y = line[mid]
                rad = (40 + 900 * (r / 4) ** 0.6) * S
                a = (1 - r / 4) ** 1.3
                gd.ellipse((x - rad, y - rad * 0.3, x + rad, y + rad * 0.3), outline=c8(hx("#e0b070") * a), width=int(20 * S))
        # the homes, back to front
        order = sorted(range(len(V.street)), key=lambda i: V.street[i][1])
        for i in order:
            x, y, s = V.street[i]
            t_on = V.on[i]
            lit = ss(t_on - 0.1, t_on + 0.5, t) * warm
            pop = math.exp(-max(t - t_on, 0) / 0.7) * (t >= t_on)
            house(d, gd, x, y, s, lit, pop)
            # blossoms open beside every home that has been reached
            bl = ss(t_on + 0.6, t_on + 2.5, t)
            if bl > 0:
                for (bx, by, c) in V.blossom[i]:
                    px, py = x + (60 + 50 * bx) * s, y - (70 + 70 * by) * s
                    rr = (10 + 8 * c) * s * bl * (1 + 0.08 * beat)
                    d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=c8(["#f6a0c8", "#ffd0e0", "#EE62A6"][int(c * 3) % 3], 235))
                d.line([(x + 70 * s, y), (x + 85 * s, y - 70 * s)], fill=c8("#4a3a2a"), width=max(int(5 * s), 1))
        # the first home: carnations on its sill
        x, y, s = V.street[0]
        for j, col in enumerate(("#EE62A6", "#F2B25E", "#f6a0c8")):
            carnation(d, x - 24 * s + 22 * s * j, y - 64 * s * 0.62 + 10 * s, 0.55 * s, col)
        # words travelling from home to home
        for (t0, t1, a, b, kind) in V.msgs:
            if not t0 - 0.05 <= t <= t1 + 0.6 or a == b or not 0 <= b < len(V.street):
                continue
            u = ease5((t - t0) / (t1 - t0))
            (xa, ya, sa), (xb, yb, sb) = V.street[a], V.street[b]
            x = xa + (xb - xa) * u
            y = ya + (yb - ya) * u - (90 + 120 * math.sin(math.pi * u)) * S
            txt = SAY[kind][(int(t0 * 7) + b) % len(SAY[kind])]
            bimg = bubble_img(txt, kind, int(30 * S * (0.7 + 0.3 * (sa + sb) / (2 * 1.55 * S))))
            if bimg is None:
                continue
            fade = min((t - t0) / 0.25, 1) * (1 - ss(t1, t1 + 0.6, t))
            if fade <= 0:
                continue
            bb = bimg.copy()
            bb.putalpha(bb.getchannel("A").point(lambda v, f=fade: int(v * f)))
            im.alpha_composite(bb, (int(x - bimg.width / 2), int(y - bimg.height)))
            gd.ellipse((x - 60 * S, y - 50 * S, x + 60 * S, y + 10 * S), fill=c8(hx(COLS[kind]) * 0.35 * fade))
        # thanks rise from every window (Gratitude) and the warm answer falls back (1:51)
        rk = win(t, GRA[0] - 0.5, T["soul"], 1.0, 3.0)
        if rk > 0:
            for j, (x, y, s) in enumerate(V.street):
                for q in range(3):
                    ph = (t * 0.25 + q / 3 + j * 0.13) % 1.0
                    txt = SAY["gra"][(j + q) % len(SAY["gra"])]
                    bimg = bubble_img(txt, "gra", int(22 * S))
                    if bimg is None:
                        continue
                    a = rk * math.sin(math.pi * ph) * (1 - 0.85 * win(t, GRA[0], GRA[1], 0.6, 1.0) * ss(0.35, 0.6, ph))
                    bb = bimg.copy()
                    bb.putalpha(bb.getchannel("A").point(lambda v, f=a: int(v * f)))
                    im.alpha_composite(bb, (int(x - bimg.width / 2 + 30 * math.sin(ph * 6 + j)), int(y - 150 * s - ph * 520 * S)))
            ak = t - T["answer"]
            if 0 <= ak < 5:
                yb = ak / 5 * WH
                gd.line([(0, yb), (WW, yb)], fill=c8(hx("#c08a38") * (1 - ak / 5)), width=int(110 * S))
        return im, gl

    def petals(self, img, t, beat):
        """Petals and leaves drifting in front (the campaign's blossoms), more as the music swells."""
        tm = min(t, MUSIC)
        n = int(60 + 140 * c01(M.loud(tm), 0.4, 1.0))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        cols = ["#f6a0c8", "#ffd0a0", "#ffffff", "#8ac070", "#EE62A6", "#ffe0f0"]
        for i, p in enumerate(self.V.petals[:n]):
            x = (p[0] * W * 1.3 + t * (25 + 30 * p[2])) % (W + 100) - 50
            y = (p[1] * H * 1.3 + t * (18 + 24 * p[3]) + 20 * math.sin(t * 0.8 + 6 * p[4])) % (H + 100) - 50
            r = 4 + 7 * p[5]
            a = t * (0.6 + p[4]) + 7 * p[0]
            pts = [(x + r * math.cos(a + q) * (1 if k % 2 == 0 else 0.45), y + r * math.sin(a + q) * (1 if k % 2 == 0 else 0.45))
                   for k, q in enumerate(np.linspace(0, 2 * math.pi, 9)[:-1])]
            d.polygon(pts, fill=c8(cols[i % 6], 200 * ss(0.5, 4, t)))
        a = np.asarray(lay, np.float32) / 255.0
        return img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]

    def big_word(self, label):
        if label in self.word_cache:
            return self.word_cache[label]
        e = PW.EXPRESSIONS[PW.LABELS.index(label)]
        col = e.get("glow", e["color"])
        f = ImageFont.truetype(SERIF_I, 84)
        lf = ImageFont.truetype(JOST, 32)
        probe = ImageDraw.Draw(Image.new("L", (4, 4)))
        tw = max(probe.textlength(l, font=f) for l in e["lines"])
        bw, bh = int(tw + 120), int(100 * len(e["lines"]) + 70)
        im = Image.new("RGBA", (W, 520), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        x0, y0 = (W - bw) // 2, 80
        d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=60, fill=(255, 248, 238, 244), outline=c8(col), width=5)
        d.polygon([(W / 2 + 60, y0 + bh - 2), (W / 2 + 120, y0 + bh - 2), (W / 2 + 150, y0 + bh + 60)], fill=(255, 248, 238, 244))
        lab = "  ".join(label.upper())
        d.text((W / 2, y0 - 34), lab, font=lf, fill=c8(e["color"]), anchor="mm", stroke_width=7, stroke_fill=(255, 248, 238, 255))
        for j, line in enumerate(e["lines"]):
            d.text((W / 2, y0 + 70 + 100 * j), line, font=f, fill=c8("#3a2a4a"), anchor="mm")
        a = np.asarray(im, np.float32) / 255.0
        g = ndimage.gaussian_filter(a[..., 3], 26)
        out = (a, np.clip(g * 1.6, 0, 1), hx(col))
        self.word_cache[label] = out
        return out

    def words(self, img, glow, t):
        for label, (a, b) in WORDS:
            if not a - 0.3 <= t <= b + 1.2:
                continue
            arr, g, gc = self.big_word(label)
            k = ss(a - 0.2, a + 0.7, t) * (1 - ss(b, b + 1.0, t))
            y0 = 60
            sub = img[y0:y0 + 520]
            sub += gc * (g * k * 0.25)[..., None] * (1 - arr[..., 3:4])
            al = arr[..., 3:4] * k
            sub[:] = sub * (1 - al) + arr[..., :3] * al

    def frame(self, t):
        cam = camera(t)
        beat = M.beat(t, 0.3)
        img = self.sky(t)
        far, fgl = self.far_layer(t)
        fa = self.screen(far, cam, 0.45)
        img = img * (1 - fa[..., 3:4]) + fa[..., :3] * fa[..., 3:4]
        near, ngl = self.near_layer(t, beat)
        na = self.screen(near, cam, 1.0)
        img = img * (1 - na[..., 3:4]) + na[..., :3] * na[..., 3:4]
        glow = self.screen(fgl, cam, 0.45)[..., :3] + self.screen(ngl, cam, 1.0)[..., :3]
        img = self.petals(img, t, beat)
        q = glow[::4, ::4]
        bl = ndimage.gaussian_filter(q, (5, 5, 0)) * 0.9 + ndimage.gaussian_filter(q, (16, 16, 0)) * 0.7
        bl = np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(bl[..., c])).resize((W, H), Image.BILINEAR))
                       for c in range(3)], -1)
        loud = M.loud(min(t, MUSIC))
        img = img + bl * (0.6 + 0.3 * loud)
        self.words(img, glow, t)                 # the words after the bloom, so the light never washes them out
        settle = 1.0 - 0.5 * ss(T["climax"] + 2.0, T["climax"] + 7.0, t)
        card = 1.0 - 0.5 * (1 - ss(BKP["title"][2] - 1.0, BKP["title"][3] + 0.6, t))
        expo = (0.35 + 0.65 * ss(0.0, 3.0, t)) * settle * card
        img = np.clip(img * (self.vign * expo)[..., None], 0, 1)
        if self.bk is not None:
            raw = self.bk.stdout.read(W * H * 3)
            if len(raw) == W * H * 3:
                b = np.clip((np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.float32) / 255.0 - 0.012) / 0.988, 0, 1)
                img = 1.0 - (1.0 - img) * (1.0 - b)
        return Image.fromarray((img * 255 + 0.5).astype(np.uint8), "RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--out", default="")
    ap.add_argument("--bookends", default="")
    a = ap.parse_args()
    R = Renderer(a.bookends or None)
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
