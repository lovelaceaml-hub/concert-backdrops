"""Layered paper-cut renderer (Song 5 style test, 2026-12-02).

A second medium next to the engine's light renderer: flat cut-paper shapes stacked in layers, each with a soft
drop shadow on the layers behind it, a faint lit edge along its top and the grain of paper. Pure numpy and Pillow
(CPU only, no graphics card). Every frame is a pure function of time, so the cloud can render parts in parallel.

A song file for this renderer defines TOTAL, FPS (OUT_FPS overrides) and draw(P, t), which paints one frame
onto a Paper canvas P back to front:

    P.fill_gradient(top_rgb, bottom_rgb)
    P.layer([polygon, ...], "#5ABA5A", shadow=(dx, dy, blur, strength))
    P.text("God Bless You!", font_file, size_px, (cx, baseline_y), "#364E96", backing="#fffaf0")

Polygons are (N, 2) arrays in 1920x1080 design pixels (y down). Shapes: circle(), blob(), heart(), hills().

    python engine/paper.py <song> --stills 1,4.5 --outdir previews/
    python engine/paper.py <song> --range 0 60 --out part.mp4      # frames [0, 60)
    OUT_RES=4k OUT_FPS=60 python engine/paper.py <song> ...      # native 3840x2160 at 60 fps (540p: a proxy)
"""
import argparse
import importlib
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONTS = os.path.join(ROOT, "fonts")
W, H = 1920, 1080
SS = 2   # supersampling of every cut edge


def rgb(hexs):
    h = hexs.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32) / 255.0


def mix(a, b, k):
    """Colour a mixed toward b by k (hex or rgb arrays); returns rgb."""
    a = rgb(a) if isinstance(a, str) else a
    b = rgb(b) if isinstance(b, str) else b
    return a * (1.0 - k) + b * k


def font(name):
    return os.path.join(FONTS, name)


# ----------------------------------------------------------------- shapes (design pixels, y down)

def circle(cx, cy, r, n=56, ry=None):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.stack([cx + r * np.cos(a), cy + (ry or r) * np.sin(a)], 1)


def heart(cx, cy, size, sx=1.0, rot=0.0, n=90):
    """A heart of height about `size`, centred; sx squeezes it sideways (a paper heart turning), rot in radians."""
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    x = 16 * np.sin(t) ** 3
    y = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    x, y = x / 32.0 * size * 1.05 * sx, (y + 2.5) / 30.0 * size
    c, s = math.cos(rot), math.sin(rot)
    return np.stack([cx + c * x - s * y, cy + s * x + c * y], 1)


def blob(cx, cy, r, bumps=9, depth=0.12, phase=0.0, n=120, ry=None):
    """A rounded scalloped shape (a cloud or a crown of leaves)."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    k = 1.0 + depth * np.abs(np.sin(bumps * a / 2 + phase))
    return np.stack([cx + r * k * np.cos(a), cy + (ry or r) * k * np.sin(a)], 1)


def hills(y0, amp, waves, phase=0.0, x0=-40, x1=W + 40, bottom=H + 40, n=160):
    """A rolling paper horizon from x0 to x1, closed down to `bottom`."""
    x = np.linspace(x0, x1, n)
    y = y0 - sum(a * np.sin(2 * math.pi * x / wl + ph + phase) for a, wl, ph in waves) * amp
    return np.concatenate([np.stack([x, y], 1), [[x1, bottom], [x0, bottom]]])


def rotate(poly, ox, oy, ang):
    c, s = math.cos(ang), math.sin(ang)
    p = poly - (ox, oy)
    return np.stack([ox + c * p[:, 0] - s * p[:, 1], oy + s * p[:, 0] + c * p[:, 1]], 1)


def _shift(a, dx, dy):
    """Moves an image by (dx, dy) pixels without wrapping round (the uncovered edge is empty)."""
    out = np.zeros_like(a)
    h, w = a.shape
    if abs(dx) >= w or abs(dy) >= h:
        return out   # moved wholly out of a region clipped at the frame edge
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = a[ys, xs]
    return out


# ----------------------------------------------------------------- the canvas

def scale():
    """How many output pixels per design pixel: 1 for 1080p, 2 for native 4K (OUT_RES=4k), 0.5 for a proxy."""
    res = (os.environ.get("OUT_RES") or "1080p").strip().lower()
    return {"1080p": 1.0, "4k": 2.0, "540p": 0.5}[res]


_GRAIN = {}


def _grain(w, h, seed=5):
    """Paper grain: fine fibre noise, fixed for every frame (the paper does not crawl); made once per size."""
    if (w, h) not in _GRAIN:
        rng = np.random.default_rng(seed)
        g = rng.normal(0.0, 1.0, (h // 2, w // 2)).astype(np.float32)
        gi = Image.fromarray(((g * 18 + 128).clip(0, 255)).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        gi = gi.filter(ImageFilter.GaussianBlur(0.7 * w / W))
        fib = rng.normal(0.0, 1.0, (h // 8, w // 2)).astype(np.float32)   # long horizontal fibres
        fi = Image.fromarray(((fib * 18 + 128).clip(0, 255)).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        _GRAIN[(w, h)] = ((np.asarray(gi, np.float32) - 128) / 128 * 0.6 + (np.asarray(fi, np.float32) - 128) / 128 * 0.4)
    return _GRAIN[(w, h)]


class Paper:
    """A frame. Every position, size, offset and blur is given in 1920x1080 design pixels; the canvas itself is
    drawn natively at k times that (k = scale(): 2 for 3840x2160), so 4K is sharp, not upscaled."""

    def __init__(self, k=None):
        self.k = k = float(k or scale())
        self.w, self.h = int(round(W * k)), int(round(H * k))
        self.img = np.zeros((self.h, self.w, 3), np.float32)
        self.grain = _grain(self.w, self.h)

    def fill_gradient(self, top, bottom, mid=None, mid_at=0.6):
        y = np.linspace(0, 1, self.h, dtype=np.float32)[:, None]
        top, bottom = (rgb(c) if isinstance(c, str) else c for c in (top, bottom))
        if mid is None:
            col = top * (1 - y) + bottom * y
        else:
            mid = rgb(mid) if isinstance(mid, str) else mid
            u = np.clip(y / mid_at, 0, 1)
            v = np.clip((y - mid_at) / (1 - mid_at), 0, 1)
            col = np.where(y < mid_at, top * (1 - u) + mid * u, mid * (1 - v) + bottom * v)
        self.img[:] = col[:, None, :] if col.ndim == 2 else col
        self.img *= (1.0 + 0.035 * self.grain)[..., None]

    def _mask(self, polys, pad):
        k = self.k
        polys = [np.asarray(p, np.float64) * k for p in polys]
        pad = pad * k
        pts = np.concatenate(polys)
        x0 = int(max(math.floor(pts[:, 0].min() - pad), 0))
        y0 = int(max(math.floor(pts[:, 1].min() - pad), 0))
        x1 = int(min(math.ceil(pts[:, 0].max() + pad), self.w))
        y1 = int(min(math.ceil(pts[:, 1].max() + pad), self.h))
        if x1 - x0 < 2 or y1 - y0 < 2:
            return None
        m = Image.new("L", ((x1 - x0) * SS, (y1 - y0) * SS), 0)
        d = ImageDraw.Draw(m)
        for p in polys:
            q = (p - (x0, y0)) * SS
            d.polygon([tuple(v) for v in q], fill=255)
        return m, (x0, y0, x1, y1)

    def _apply(self, mi, box, color, shadow, rim, alpha, grain):
        k = self.k
        x0, y0, x1, y1 = box
        m = np.asarray(mi.resize((x1 - x0, y1 - y0), Image.BOX), np.float32) / 255.0 * alpha
        reg = self.img[y0:y1, x0:x1]
        if shadow:
            dx, dy, blur, ks = shadow
            sm = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur * k))
            s = np.asarray(sm, np.float32) / 255.0
            s = _shift(s, int(round(dx * k)), int(round(dy * k)))
            reg *= (1.0 - ks * s)[..., None]
        c = rgb(color) if isinstance(color, str) else np.asarray(color, np.float32)
        tex = (1.0 + grain * self.grain[y0:y1, x0:x1])[..., None]
        col = c[None, None, :] * tex
        if rim:
            # the cut edge catches the daylight from above: a thin lighter line along the top of the shape
            r = max(1, int(round(3 * k)))
            below = np.roll(m, r, 0)
            below[:r] = 0
            edge = np.clip(m - below, 0, 1) * rim
            col = col + (1.0 - col) * edge[..., None]
        reg[:] = reg * (1.0 - m[..., None]) + col * m[..., None]

    def layer(self, polys, color, shadow=(4, 7, 7, 0.26), rim=0.35, alpha=1.0, grain=0.08):
        """One piece of cut paper (the union of polys) laid on top of everything so far."""
        if isinstance(polys, np.ndarray):
            polys = [polys]
        if alpha <= 0.002:
            return
        pad = (abs(shadow[0]) + abs(shadow[1]) + 3 * shadow[2] + 4) if shadow else 4
        r = self._mask(polys, pad)
        if r is None:
            return
        self._apply(r[0], r[1], color, shadow, rim, alpha, grain)

    def text(self, s, font_file, size, pos, color, backing=None, back_px=7, shadow=(3, 5, 5, 0.30), alpha=1.0,
             anchor="ms"):
        """Text cut from paper; `backing` adds a paper mount cut round the letters (a sticker edge)."""
        if alpha <= 0.002:
            return
        k = self.k
        f = ImageFont.truetype(font_file, max(1, int(size * k * SS)))
        x, y = pos[0] * k, pos[1] * k
        bb = f.getbbox(s, anchor=anchor)
        pad = (back_px * k + 20 * k) * SS
        x0 = int(max(x + (bb[0] - pad) / SS, 0))
        y0 = int(max(y + (bb[1] - pad) / SS, 0))
        x1 = int(min(x + (bb[2] + pad) / SS, self.w))
        y1 = int(min(y + (bb[3] + pad) / SS, self.h))
        if x1 - x0 < 2 or y1 - y0 < 2:
            return   # wholly off the frame
        org = ((x - x0) * SS, (y - y0) * SS)
        box = (x0, y0, x1, y1)
        if backing:
            mb = Image.new("L", ((x1 - x0) * SS, (y1 - y0) * SS), 0)
            sw = max(1, int(round(back_px * k * SS)))
            ImageDraw.Draw(mb).text(org, s, font=f, fill=255, anchor=anchor, stroke_width=sw, stroke_fill=255)
            self._apply(mb, box, backing, shadow, 0.0, alpha, 0.04)
        mt = Image.new("L", ((x1 - x0) * SS, (y1 - y0) * SS), 0)
        ImageDraw.Draw(mt).text(org, s, font=f, fill=255, anchor=anchor)
        self._apply(mt, box, color, None if backing else shadow, 0.0, alpha, 0.03)

    def text_width(self, s, font_file, size):
        """Width in design pixels."""
        f = ImageFont.truetype(font_file, int(size * SS * 2))
        return f.getlength(s) / (SS * 2)

    def fade(self, k, to=(0.0, 0.0, 0.0)):
        if k < 1.0:
            self.img[:] = self.img * k + np.asarray(to, np.float32) * (1.0 - k)

    def rgb8(self):
        return (np.clip(self.img, 0, 1) * 255.0 + 0.5).astype(np.uint8)


# ----------------------------------------------------------------- command line

def load(name):
    sys.path.insert(0, HERE)
    m = importlib.import_module("songs." + name)
    fps = (os.environ.get("OUT_FPS") or "").strip()
    if fps:
        m.FPS = int(fps)
    m.NFRAMES = int(round(m.TOTAL * m.FPS))
    return m


def frame(m, t):
    P = Paper()
    m.draw(P, t)
    return P.rgb8()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("song")
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default=os.path.join(ROOT, "previews"))
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--out", default="")
    ap.add_argument("--crf", default="14")
    a = ap.parse_args()
    m = load(a.song)
    if a.stills:
        os.makedirs(a.outdir, exist_ok=True)
        for s in a.stills.split(","):
            t = float(s)
            Image.fromarray(frame(m, t)).save(os.path.join(a.outdir, f"t{t:07.2f}.png"))
            print("still", t, flush=True)
    if a.range:
        k = scale()
        ow, oh = int(round(W * k)), int(round(H * k))
        f0, f1 = a.range
        f1 = min(f1, m.NFRAMES)
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ow}x{oh}",
               "-r", str(m.FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", a.crf,
               "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
               "-movflags", "+faststart", a.out]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i in range(f0, f1):
            p.stdin.write(frame(m, i / m.FPS).tobytes())
            if (i - f0) % 30 == 0:
                print("frame", i, flush=True)
        p.stdin.close()
        if p.wait() != 0:
            raise SystemExit("ffmpeg failed")


if __name__ == "__main__":
    main()
