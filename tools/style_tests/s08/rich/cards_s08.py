"""Song 08 rich film: the title card, the corner logo and the promo ending, after Anthony's references of
2026-12-02 (project-docs/references/2026-12-02-cards on branch claude/stoic-brahmagupta-y90ho2). His words: "have
the title cards and ending cards to be like this, and also to have the little logo printout showing at the bottom
left ... I want all the endings to have the transition where the expressions circle something, the world, and then
the world turns into that logo, just as it does for the promo video."

Drawn in this song's embroidery world with the official emblem from engine/p3d/brand.py (logo_rgba, its parts and
its partial grid drawing), so nothing is redrawn by hand:

  opening   the song title ("Out of Heaven," large, "Favor From God" in italic, a thin gold rule) assembles out of
            glittering star particles under a particle heart in gold and pink, with shooting stars in the nine
            colours, over a deep navy night that turns plum; the letters dissolve into the falling gold of the
            first line ("favor falls")
  corner    bottom left, now and then: the emblem, the song title in white serif and the italic line "The Words of
            Mother's Love That Bring Peace"; never over the expression words or the main action
  ending    on the climax the nine lights of the arch fly down and circle a glowing Earth; the Earth becomes the
            globe inside the emblem (ring and grid form in place, then the two hearts and the olive branches
            assemble), and it settles into the night end card (emblem, HEALING CONCERT, the concert title, a
            gold rule; no date, time or place) before the music ends and the 15 s calm hold begins
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

from p3d import brand as B

SUB = None      # set by film.py: the shared helpers (film module)


def ease(a, b, x):
    u = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


class Cards:
    def __init__(self, F, W, H, fonts):
        """F: the film module (times, the music); fonts: dict of font files."""
        self.F, self.W, self.H, self.fonts = F, W, H, fonts
        self.rng = np.random.default_rng(21)
        T = F.T
        # ---- opening times
        self.o_in, self.o_solid, self.o_out = 0.5, 3.3, F.T["favor"] - 1.1
        # ---- ending times (on the measured climax and the end of the music)
        self.open = T["open"]
        self.e_earth = (self.open, self.open + 2.2)
        self.e_orbit = (self.open + 0.6, self.open + 6.4)
        self.e_logo = (self.open + 5.6, self.open + 7.8)        # ring, globe and grid form on the Earth
        self.e_hearts = (self.open + 6.8, self.open + 9.0)      # the hearts and branches assemble
        self.e_text = (self.open + 8.4, self.open + 10.2)       # the end card's words; settled before the music ends
        assert self.e_text[1] < F.MUSIC - 3.0
        self._title_particles()
        self._card_layers()
        self._corner()
        self.logo_cache = {}
        self.stars = self.rng.random((260, 4))

    # ------------------------------------------------------------------------------------------ opening
    def _text_layer(self, items):
        """items: (text, font file, px, cx, baseline, rgb). Returns an RGBA float image (H, W, 4)."""
        im = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for text, font, px, cx, base, col, track in items:
            f = ImageFont.truetype(font, px)
            if track:
                ws = [d.textlength(c, font=f) for c in text]
                x = cx - (sum(ws) + track * (len(text) - 1)) / 2
                for c, w in zip(text, ws):
                    d.text((x, base), c, font=f, fill=tuple(int(255 * v) for v in col) + (255,), anchor="ls")
                    x += w + track
            else:
                d.text((cx, base), text, font=f, fill=tuple(int(255 * v) for v in col) + (255,), anchor="ms")
        return np.asarray(im, np.float32) / 255.0

    def _title_particles(self):
        W, H, fo = self.W, self.H, self.fonts
        ivory = hexrgb("#FFF6E8")
        self.title = self._text_layer([
            ("Out of Heaven,", fo["serif"], 128, W / 2, 500, ivory, 0),
            ("Favor From God", fo["serif_i"], 92, W / 2, 610, ivory, 0)])
        a = self.title[..., 3]
        ys, xs = np.nonzero(a > 0.5)
        n = 9000
        k = self.rng.choice(len(xs), n, replace=False)
        self.tp = np.stack([xs[k], ys[k]], 1).astype(np.float32)
        ang = self.rng.random(n) * 2 * math.pi
        rad = 250 + 650 * self.rng.random(n)
        self.tp0 = self.tp + np.stack([np.cos(ang) * rad, np.sin(ang) * rad * 0.6 - 120], 1)
        self.td = (self.tp[:, 0] / W) * 1.2 + self.rng.random(n) * 0.9          # left to right, with scatter
        self.tf = self.rng.random(n) * 6.28
        # the particle heart (gold left, pink right) above the title
        hs = B.heart_shape(400)
        pts = []
        for cx, col in ((-48, "#F1C665"), (48, "#EE7FA6")):
            m = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m).polygon([(W / 2 + cx + 150 * p[0], 270 - 150 * p[1]) for p in hs], fill=255)
            yy, xx = np.nonzero(np.asarray(m) > 0)
            kk = self.rng.choice(len(xx), 2600, replace=False)
            pts.append((np.stack([xx[kk], yy[kk]], 1).astype(np.float32), hexrgb(col)))
        self.hp = pts
        # the thin gold rule
        self.rule = (W / 2 - 150, W / 2 + 150, 660)

    def _splat(self, buf, p, w):
        x = np.round(p[:, 0]).astype(int)
        y = np.round(p[:, 1]).astype(int)
        ok = (x >= 0) & (x < self.W) & (y >= 0) & (y < self.H)
        np.add.at(buf, (y[ok], x[ok]), w[ok])

    def opening(self, img, glow, t, beat):
        if t > self.o_out + 2.2:
            return
        W, H = self.W, self.H
        buf = np.zeros((H, W), np.float32)
        # letters: fly in from the stars, settle, then dissolve downward as the favor begins to fall
        u = np.clip((t - self.o_in - self.td) / 1.6, 0, 1)
        u = u * u * (3 - 2 * u)
        p = self.tp0 + (self.tp - self.tp0) * u[:, None]
        dis = np.clip((t - self.o_out - (self.tp[:, 0] / W) * 0.8) / 1.2, 0, 1)
        fall = dis[:, None] * np.stack([np.sin(self.tf) * 40, 160 + 260 * (self.tf / 6.28)], 1) * dis[:, None]
        p = p + fall
        tw = 0.55 + 0.45 * np.sin(t * 7.0 + self.tf * 3)
        solid = ease(self.o_solid - 0.6, self.o_solid + 0.6, t) * (1 - ease(self.o_out - 0.2, self.o_out + 0.8, t))
        w = (0.55 + 0.6 * tw) * (u > 0.01) * (1 - 0.55 * solid) * (1 - dis ** 2)
        self._splat(buf, p, w)
        # the particle heart, gently pulsing with the beats
        hk = ease(0.2, 2.0, t) * (1 - ease(self.o_out, self.o_out + 1.6, t))
        hb = np.zeros((H, W, 3), np.float32)
        for pts, col in self.hp:
            jit = np.sin(t * 3 + pts[:, 0] * 0.3)[:, None] * 2.0
            c = np.zeros((H, W), np.float32)
            self._splat(c, pts + jit, np.full(len(pts), 0.65 * hk * (1 + 0.6 * beat), np.float32))
            hb += c[..., None] * col
        s = ndimage.gaussian_filter(buf, 0.8) * 2.4
        img += hexrgb("#FFF2D8") * np.clip(s, 0, 1.5)[..., None]
        hb = ndimage.gaussian_filter(hb, (0.9, 0.9, 0)) * 2.5
        img += np.clip(hb, 0, 1.5)
        glow += hexrgb("#d8a860") * np.clip(ndimage.gaussian_filter(buf, 2.0) * 1.2, 0, 1)[..., None] * 0.6
        glow += np.clip(ndimage.gaussian_filter(hb, (3, 3, 0)), 0, 1) * 0.6
        # the solid letters and the gold rule
        if solid > 0.01:
            a = self.title[..., 3:4] * solid
            img[:] = img * (1 - a) + self.title[..., :3] * a
            g = ndimage.gaussian_filter(self.title[::2, ::2, 3], 4)
            g = np.asarray(Image.fromarray(g).resize((W, H), Image.BILINEAR))
            glow += hexrgb("#c89a58") * (g * solid * 0.55)[..., None]
            x0, x1, y = self.rule
            ru = ease(self.o_solid - 0.3, self.o_solid + 0.9, t)
            xm = (x0 + x1) / 2
            a0, a1 = int(xm - (xm - x0) * ru), int(xm + (x1 - xm) * ru)
            img[y:y + 2, a0:a1] = img[y:y + 2, a0:a1] * (1 - solid) + hexrgb("#E6C27A") * solid

    def shooting(self, d, gd, t, beats):
        """Shooting stars in the nine colours: one on each early beat, and a few before the music starts."""
        if t > self.o_out + 1.5:
            return
        times = [0.9, 2.1, 3.2] + [b for b in beats if b < self.o_out + 1.0]
        for i, s in enumerate(times):
            age = t - s
            if not 0 <= age < 0.9:
                continue
            col = tuple(int(255 * v) for v in hexrgb(B.EXPRESSION_COLORS[B.LABELS[i % 9]]))
            h1, h2 = math.sin(s * 91.7) * 0.5 + 0.5, math.sin(s * 37.1) * 0.5 + 0.5
            x0 = -100 + h1 * self.W * 0.6
            y0 = 60 + h2 * 380
            dx, dy = 1.0, 0.18 + 0.12 * h2
            hx, hy = x0 + age * 1500 * dx, y0 + age * 1500 * dy
            k = 1 - age / 0.9
            d.line([(hx - 260 * dx, hy - 260 * dy), (hx, hy)], fill=col + (int(170 * k),), width=2)
            gd.line([(hx - 160 * dx, hy - 160 * dy), (hx, hy)], fill=tuple(int(c * k) for c in col) + (255,), width=6)
            d.ellipse((hx - 3, hy - 3, hx + 3, hy + 3), fill=(255, 255, 255, int(255 * k)))

    def starfield(self, d, t, k):
        """Fine twinkling stars on the night sky (strong at the opening and the ending)."""
        if k <= 0.01:
            return
        for i, s in enumerate(self.stars):
            x, y = s[0] * self.W, s[1] * 600
            tw = 0.5 + 0.5 * math.sin(t * (1.5 + 3 * s[2]) + 9 * s[3])
            a = int(255 * k * (0.25 + 0.75 * tw) * (0.4 + 0.6 * s[3]))
            r = 0.8 + 1.6 * s[2] * tw
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 246, 228, a))
            if s[2] > 0.93 and tw > 0.7:
                d.line([(x - 7, y), (x + 7, y)], fill=(255, 246, 228, a // 2), width=1)
                d.line([(x, y - 7), (x, y + 7)], fill=(255, 246, 228, a // 2), width=1)

    # ------------------------------------------------------------------------------------------ corner
    def _corner(self):
        """Bottom left: the emblem, the song title (white serif) and the italic concert line."""
        fo = self.fonts
        lg = Image.fromarray(B.logo_rgba(height=84, pad=0.06, ss=4))
        im = Image.new("RGBA", (900, 140), (0, 0, 0, 0))
        im.alpha_composite(lg, (0, (140 - lg.height) // 2))
        d = ImageDraw.Draw(im)
        x = lg.width + 14
        d.text((x, 66), self.F.SONG, font=ImageFont.truetype(fo["serif"], 38), fill=(255, 255, 255, 250), anchor="ls")
        d.text((x, 104), "The Words of Mother’s Love That Bring Peace", font=ImageFont.truetype(fo["serif_i"], 30),
               fill=(255, 244, 228, 235), anchor="ls")
        a = im.getchannel("A")
        sh = Image.new("RGBA", im.size, (14, 4, 16, 0))
        from PIL import ImageFilter
        sh.putalpha(a.filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.75)))
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.alpha_composite(sh, (2, 3))
        out.alpha_composite(im)
        self.corner_im = out
        F = self.F
        # windows (start, end): clear of the opening and ending cards, the two expressions and the lower-left action
        self.corner_win = [(F.T["favor"] + 2.5, F.T["favor"] + 11.0), (F.T["wind"] + 1.5, F.T["spread"] + 3.5),
                           (F.T["lamp"] + 1.0, F.T["linen"] + 5.0), (F.T["deeds"] + 1.0, F.T["yarns"] - 1.0)]

    def corner(self, pic, t):
        k = 0.0
        for a, b in self.corner_win:
            k = max(k, ease(a, a + 1.0, t) * (1 - ease(b - 1.0, b, t)))
        if k <= 0.01:
            return
        im = self.corner_im
        if k < 0.999:
            im = im.copy()
            im.putalpha(im.getchannel("A").point(lambda v: int(v * k)))
        pic.paste(im, (54, self.H - 40 - im.height), im)

    # ------------------------------------------------------------------------------------------ ending
    def _card_layers(self):
        fo, W = self.fonts, self.W
        self.EH = 380.0                         # the emblem's height on the end card
        self.EC = (W / 2, 330.0)                # the emblem picture's centre
        k = self.EH / 380.0
        self.GXY = (self.EC[0] - 6.5 * k, self.EC[1] - 62.5 * k)    # the globe's centre (measured on logo_rgba)
        self.GR = 116.0 * k
        gold, ivory = hexrgb("#E6C27A"), hexrgb("#FFF6E8")
        self.card = self._text_layer([
            ("HEALING CONCERT", fo["label"], 30, W / 2, 616, gold, 9),
            ("The Words of Mother’s Love", fo["serif"], 88, W / 2, 712, ivory, 0),
            ("That Bring Peace", fo["serif_i"], 66, W / 2, 790, ivory, 0)])
        a = self.card[..., 3]
        self.card_glow = ndimage.gaussian_filter(a, 10)

    def logo(self, parts, draw=None):
        key = (tuple(sorted(parts.items())) if isinstance(parts, dict) else tuple(parts),
               tuple(sorted((draw or {}).items())))
        if key not in self.logo_cache:
            if len(self.logo_cache) > 80:
                self.logo_cache.clear()
            self.logo_cache[key] = B.logo_rgba(height=self.EH, pad=0.06, parts=parts, draw=draw, ss=2).astype(np.float32) / 255.0
        return self.logo_cache[key]

    def _paste(self, img, rgba, cx, cy, k=1.0):
        h, w = rgba.shape[:2]
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        sub = img[y0:y0 + h, x0:x0 + w]
        a = rgba[..., 3:4] * k
        sub[:] = sub * (1 - a) + rgba[..., :3] * a

    def earth(self, t, r):
        """A small glowing Earth (rotating), as an RGBA float patch of radius r."""
        n = int(2 * r + 4)
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        x, y = (xx - n / 2) / r, (yy - n / 2) / r
        rr = x * x + y * y
        inside = np.clip((1.0 - rr) * r * 0.8, 0, 1)
        z = np.sqrt(np.clip(1 - rr, 0, 1))
        lon = np.arctan2(x, z) + t * 0.35
        lat = np.arcsin(np.clip(-y, -1, 1))
        land = (np.sin(lon * 3 + 1.3) * np.cos(lat * 4) + 0.6 * np.sin(lon * 5 - lat * 3 + 2) + 0.3 * np.sin(lon * 11 + lat * 9)) > 0.55
        ocean, green = hexrgb("#2f6fd0"), hexrgb("#5fb06a")
        col = np.where(land[..., None], green, ocean)
        light = 0.45 + 0.65 * np.clip(z * 0.7 + (-x * 0.3 - y * 0.4), 0, 1)
        rim = np.clip(1 - z, 0, 1) ** 3
        col = col * light[..., None] + hexrgb("#9fd0ff") * (0.6 * rim)[..., None]
        return np.concatenate([col, inside[..., None]], -1)

    def light_pos(self, i, t, start):
        """Expression light i: from its start (the arch) down into an orbit round the Earth, then into the emblem."""
        gx, gy = self.GXY
        a0, a1 = self.e_orbit
        th = 2 * math.pi * i / 9 + (t - a0) * 1.9
        shrink = 1 - ease(a1 - 1.4, a1, t)
        rx, ry = (self.GR * 1.9) * shrink, (self.GR * 0.62) * shrink
        ox, oy = gx + rx * math.cos(th), gy + ry * math.sin(th) - 10 * math.sin(th + 1)
        u = ease(a0 + 0.12 * i, a0 + 1.8 + 0.12 * i, t)
        sx, sy = start
        x = sx + (ox - sx) * u
        y = sy + (oy - sy) * u - 120 * math.sin(math.pi * u)
        return x, y, math.sin(th)

    def ending(self, img, glow, t, arch_xy, beat):
        """The nine lights circle the Earth, the Earth becomes the emblem, then the end card."""
        if t < self.open - 0.2:
            return 0.0
        gx, gy = self.GXY
        k_earth = ease(*self.e_earth, t) * (1 - ease(self.e_logo[0] + 0.6, self.e_logo[1], t))
        lights = []
        a0, a1 = self.e_orbit
        if a0 - 0.1 <= t <= a1 + 0.6:
            for i in range(9):
                x, y, z = self.light_pos(i, t, arch_xy[i])
                lights.append((x, y, z, hexrgb(B.EXPRESSION_COLORS[B.LABELS[i]]),
                               1 - ease(a1 - 1.1, a1 - 0.1, t)))
        yy, xx = None, None

        def dot(x, y, col, k, r):
            x0, x1 = int(max(x - 3 * r, 0)), int(min(x + 3 * r, self.W))
            y0, y1 = int(max(y - 3 * r, 0)), int(min(y + 3 * r, self.H))
            if x1 <= x0 or y1 <= y0:
                return
            Y, X = np.mgrid[y0:y1, x0:x1]
            g = np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (r * r))[..., None]
            img[y0:y1, x0:x1] += col * g * k
            glow[y0:y1, x0:x1] += col * g * k * 0.8

        for x, y, z, col, k in lights:          # behind the Earth
            if z < 0:
                dot(x, y, col, k * (0.8 + 0.4 * beat), 14)
        if k_earth > 0.01:
            r = self.GR * (0.25 + 0.75 * ease(self.e_earth[0], self.e_earth[1], t))
            e = self.earth(t, r)
            h, w = e.shape[:2]
            x0, y0 = int(round(gx - w / 2)), int(round(gy - h / 2))
            sub = img[y0:y0 + h, x0:x0 + w]
            a = e[..., 3:4] * k_earth
            sub[:] = sub * (1 - a) + e[..., :3] * a
            gsub = glow[y0:y0 + h, x0:x0 + w]
            gsub += hexrgb("#4f8fe0") * (ndimage.gaussian_filter(e[..., 3], 6) * 0.5 * k_earth)[..., None]
        # the emblem's ring, globe and grid form on the Earth; then the hearts and branches assemble
        lu = ease(*self.e_logo, t)
        hu = ease(*self.e_hearts, t)
        if lu > 0:
            q = round(lu * 24) / 24
            core = self.logo({"ring": min(1, q * 1.6), "globe": q}, {"grid": q})
            self._paste(img, core, self.EC[0], self.EC[1], 1.0)
            grid = self.logo(["grid"], {"grid": q})
            self._paste(img, grid, self.EC[0], self.EC[1], 1.0)
        if hu > 0:
            q = round(hu * 24) / 24
            for part, dx in (("heart_l", -1), ("heart_r", 1)):
                hp = self.logo([part])
                off = (1 - q) ** 2 * 260 * dx
                self._paste(img, hp, self.EC[0] + off, self.EC[1] + 40 * (1 - q), q)
            core = self.logo(["ring", "globe", "grid"])
            self._paste(img, core, self.EC[0], self.EC[1], 1.0)
            br = self.logo(["branch_l", "branch_r"], {"branch_l": q, "branch_r": q})
            self._paste(img, br, self.EC[0], self.EC[1], 1.0)
            # the arrival flash where the nine colours meet
            fl = math.exp(-max(t - self.e_hearts[1], 0) / 0.8) * (t >= self.e_hearts[0])
            glow += 0  # (glow carried by the soft lights in film.py)
        for x, y, z, col, k in lights:          # in front of the Earth
            if z >= 0:
                dot(x, y, col, k * (0.9 + 0.5 * beat), 17)
        # the end card's words, sharpening in from the left
        tu = ease(*self.e_text, t)
        if tu > 0:
            xs = np.arange(self.W)[None, :] / self.W
            m = np.clip((tu * 1.25 - xs * 0.9 - 0.05) / 0.12, 0, 1)[..., None]
            a = self.card[..., 3:4] * m
            img *= (1 - 0.45 * np.clip(self.card_glow * 1.6, 0, 1)[..., None] * m)
            img[:] = img * (1 - a) + self.card[..., :3] * a
            glow += hexrgb("#c89a58") * (self.card_glow * 0.5)[..., None] * m
            y = 830
            ru = ease(self.e_text[0] + 0.8, self.e_text[1] + 0.4, t)
            img[y:y + 2, int(self.W / 2 - 140 * ru):int(self.W / 2 + 140 * ru)] = hexrgb("#E6C27A")
        return lu
