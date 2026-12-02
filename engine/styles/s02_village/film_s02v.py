"""Song 02, The Rose: "Where Love Reaches, Spring Comes" film renderer (approved design, 2026-12-02).

A small snowy village under the moon, seen low along its streets, with more villages on the hills beyond. Layers
move at their own rates with the camera (sky, far hills, the village, drifting snow and petals in front). Each
house warms when the love reaches it (window glow, snow sliding off, carnations on the sill); the shut house is
frosted until Inclusiveness reaches it; spring spreads from the burst on "seed". The kind words (cream speech
bubbles: the three expressions large, other languages small) and the shared bookends are laid over the frame.

    python engine/styles/s02_village/film_s02v.py --stills 20,36,72,170,190,205 --outdir out/stills
    python engine/styles/s02_village/film_s02v.py --range 0 600 --out out/part.mp4
"""
import argparse
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "s02_moon"))
import plan_s02v as PLAN  # noqa: E402

FPS = 60
TOTAL = PLAN.TOTAL
RES = {"1080p": (1920, 1080), "4k": (3840, 2160), "540p": (960, 540)}   # 1080p until Anthony approves
FONTS = os.path.join(ROOT, "fonts")
NH = len(PLAN.HOUSES)

VS = """
#version 330
in vec2 aPos; out vec2 vUV;
void main(){ vUV = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); }
"""

FS = r"""
#version 330
in vec2 vUV; out vec4 fragColor;
uniform float uAspect, uT, uZoom, uRise, uWorld, uSnow, uSpring, uFar, uDawn, uCloud, uPetals;
uniform vec2 uPan, uWind, uBurst;
uniform vec3 uMoon;
uniform vec4 uMusic;
uniform vec4 uHouses[NH];
uniform float uShutFrost;
const int SHUT = SHUTIDX;
const float PI = 3.14159265;
float h1(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
vec2 h2(vec2 p){ return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p){ float a = 0.0, w = 0.5; for (int i = 0; i < 5; i++) { a += w * vn(p); p *= 2.03; w *= 0.5; } return a; }
float ss(float a, float b, float x){ float u = clamp((x - a) / (b - a), 0.0, 1.0); return u * u * (3.0 - 2.0 * u); }

void main(){
    vec2 s = (vUV - 0.5) * vec2(uAspect, 1.0);
    float beat = uMusic.x, down = uMusic.y, vox = uMusic.z, hi = uMusic.w;
    vec2 rs = vec2(0.0, uRise);                                   // the view rising over the land at the end
    vec2 pS = s / (1.0 + 0.2 * (uZoom - 1.0)) + uPan * 0.2 + rs * 0.3;
    vec2 pH = s / (1.0 + 0.5 * (uZoom - 1.0)) + uPan * 0.5 + rs * 0.7;
    vec2 p = s / uZoom + uPan + rs;
    vec2 pN = s / (1.0 + 1.5 * (uZoom - 1.0)) + uPan * 1.5 + rs * 1.3;

    // ---- the sky: moonlit night, clouds in the lonely hour, a cream dawn at the end
    vec3 night = mix(vec3(0.22, 0.27, 0.46), vec3(0.05, 0.07, 0.18), ss(-0.1, 0.5, pS.y));
    vec3 dawn = mix(vec3(1.0, 0.93, 0.82), vec3(0.80, 0.82, 0.98), ss(-0.1, 0.55, pS.y));
    vec3 c = mix(night, dawn, uDawn);
    c *= 1.0 - 0.25 * uCloud * (1.0 - uDawn);
    vec2 moon = uMoon.xy;
    float dm = length(s - moon);                                   // the moon is pinned to the picture
    c += vec3(0.75, 0.80, 0.95) * (0.28 + 0.10 * vox) * exp(-dm * 5.0) * (1.0 - 0.6 * uDawn) * (1.0 - 0.6 * uCloud) * uMoon.z;
    c = mix(c, mix(vec3(0.93, 0.94, 0.98), vec3(1.0, 0.92, 0.90), uDawn), (1.0 - ss(0.058, 0.064, dm)) * uMoon.z * (1.0 - 0.7 * uCloud));
    vec2 g = pS * 70.0;
    vec2 hh = h2(floor(g));
    c += vec3(0.9) * step(0.968, hh.x) * (1.0 - ss(0.05, 0.2, length(fract(g) - 0.5))) * ss(0.0, 0.2, pS.y)
         * (1.0 - uDawn) * (1.0 - 0.8 * uCloud) * (0.6 + 0.4 * sin(uT * 2.0 + hh.y * 40.0));
    if (uCloud > 0.0) {
        float cl = ss(0.45, 0.72, fbm(vec2(pS.x * 1.8 - uT * 0.02, pS.y * 3.5) + 4.0)) * ss(0.0, 0.2, pS.y);
        c = mix(c, vec3(0.10, 0.12, 0.22), cl * uCloud * 0.9);
    }
    // ---- far hills with more villages, lighting when the love reaches beyond
    float hill = -0.02 + 0.045 * sin(pH.x * 2.6 + 0.3) + 0.02 * fbm(vec2(pH.x * 3.0, 2.0));
    if (pH.y < hill) {
        vec3 hc = mix(vec3(0.17, 0.21, 0.37), mix(vec3(0.62, 0.72, 0.52), vec3(0.88, 0.82, 0.76), 0.4), uFar * 0.85);
        c = hc * (1.0 - 0.3 * uCloud);
        c = mix(c, vec3(0.78, 0.84, 0.96), 0.30 * (1.0 - uFar) * ss(hill - 0.02, hill, pH.y));
        vec2 gw = pH * vec2(90.0, 150.0);
        vec2 hw = h2(floor(gw));
        float dot_ = step(0.92, hw.x) * (1.0 - ss(0.12, 0.38, length(fract(gw) - 0.5))) * step(pH.y, hill - 0.012);
        float when = hw.y;                                         // each far window lights in its turn
        c += vec3(1.0, 0.82, 0.55) * dot_ * ss(when, when + 0.08, uFar) * (0.8 + 0.2 * beat);
        c += vec3(0.4, 0.45, 0.6) * dot_ * 0.10 * (1.0 - uFar);
    }
    // ---- the village's snowfield, turning to spring
    float ground = -0.085 + 0.012 * sin(p.x * 2.0 + 1.0);
    if (p.y < ground) {
        vec3 snow = mix(vec3(0.58, 0.66, 0.86), vec3(0.84, 0.88, 0.98), fbm(p * 6.0));
        vec3 grass = mix(vec3(0.43, 0.64, 0.36), vec3(0.64, 0.80, 0.46), fbm(p * 8.0));
        float sp = uSpring * ss(-0.3, 0.6, uSpring * 1.4 - length(p - vec2(-0.02, -0.2)) * 0.6);
        c = mix(snow * mix(0.72, 1.0, uDawn), grass, sp);
        // a path of warm light along the lit street
        c += vec3(1.0, 0.82, 0.55) * 0.05 * (1.0 - uDawn);
    }
    // ---- the houses
    for (int i = 0; i < NH; i++) {
        vec4 H = uHouses[i];
        float warm = H.w;
        float frost = (i == SHUT) ? uShutFrost : 0.0;
        vec2 q = p - H.xy;
        float w = H.z, h = H.z * 1.15;
        if (abs(q.x) > w * 1.3 || q.y < -0.01 || q.y > h + w * 0.95) continue;
        float walls = step(abs(q.x), w) * step(0.0, q.y) * step(q.y, h);
        float roofLine = h + w * 0.75 - abs(q.x) * 0.75;
        float roof = step(q.y, roofLine) * step(h, q.y) * step(abs(q.x), w * 1.15);
        if (walls + roof <= 0.0) continue;
        vec3 wall = mix(vec3(0.15, 0.18, 0.32), vec3(0.55, 0.38, 0.34), warm * (0.55 + 0.45 * uDawn));
        vec3 col = wall;
        float snowDepth = 0.010 * (1.0 + 2.0 * (1.0 - uSpring)) * (1.0 - 0.7 * warm * uSpring);
        float snowRoof = roof * step(roofLine - snowDepth - 0.004 * (1.0 - warm), q.y);
        vec3 roofc = mix(vec3(0.30, 0.20, 0.24), vec3(0.66, 0.36, 0.33), warm);
        col = mix(col, roofc, roof);
        col = mix(col, vec3(0.82, 0.87, 0.97) * mix(0.8, 1.0, uDawn), snowRoof * (1.0 - uSpring * warm));
        // the window: dark, frosted (fear) or warm cream
        vec2 wq = q - vec2(0.0, h * 0.48);
        float win = step(abs(wq.x), w * 0.40) * step(abs(wq.y), h * 0.24);
        vec3 lit = vec3(1.0, 0.90, 0.66) * (0.92 + 0.12 * vox);
        vec3 wc = mix(vec3(0.05, 0.06, 0.14), lit, warm);
        wc = mix(wc, vec3(0.70, 0.78, 0.92) * (0.6 + 0.4 * fbm(q * 300.0)), frost);
        col = mix(col, wc, win);
        col = mix(col, col * 0.6, win * (step(abs(wq.x), w * 0.03) + step(abs(wq.y), h * 0.02)));   // the cross bars
        // carnations on the sill of every warm house
        if (warm > 0.2) {
            for (int k = 0; k < 3; k++) {
                vec2 cc = vec2((float(k) - 1.0) * w * 0.27, h * 0.20);
                float d = length((q - cc) * vec2(1.0, 1.15));
                float bloom = ss(0.2, 0.9, warm);
                vec3 fc = mix(vec3(0.93, 0.33, 0.43), vec3(1.0, 0.64, 0.70), h1(vec2(float(i), float(k))));
                col = mix(col, fc, (1.0 - ss(w * 0.10 * bloom, w * 0.16 * bloom, d)) * bloom);
            }
            col = mix(col, vec3(0.38, 0.62, 0.34), warm * step(abs(q.y - h * 0.16), h * 0.025) * step(abs(q.x), w * 0.42));
        }
        c = col;
    }
    // the warm glow spilling from every lit window onto the snow and the air
    for (int i = 0; i < NH; i++) {
        vec4 H = uHouses[i];
        float warm = H.w;
        if (warm <= 0.0) continue;
        vec2 wp = H.xy + vec2(0.0, H.z * 0.55);
        float d = length((p - wp) * vec2(0.8, 1.3));
        c += vec3(1.0, 0.80, 0.52) * warm * (0.30 * exp(-d * 30.0) + 0.06 * exp(-d * 7.0)) * (1.0 - 0.6 * uDawn) * (0.9 + 0.2 * vox);
    }
    // the burst of warmth on "seed": a ring of light running out over the village and the hills
    if (uBurst.x > 0.0) {
        float r = length((p - vec2(-0.02, -0.2)) * vec2(1.0, 2.0)) - 1.4 * (1.0 - uBurst.x);
        c += vec3(1.0, 0.86, 0.62) * uBurst.x * 0.45 * exp(-abs(r) * 12.0);
    }
    // ---- in front: snow where the love has not reached yet; blossoms and carnation petals in the spring air
    for (int l = 0; l < 3; l++) {
        float fl = float(l);
        vec2 base = (l == 0) ? pS : ((l == 1) ? p : pN);
        vec2 q = base * (16.0 - 4.0 * fl) + vec2(uWind.x * (0.8 + 0.4 * fl) + 0.3 * sin(uT * 0.3 + fl), uT * (0.40 + 0.18 * fl));
        vec2 hq = h2(floor(q));
        float r = (0.05 + 0.04 * hq.y) * (1.0 - 0.1 * fl);
        float f = (1.0 - ss(r * 0.4, r, length(fract(q) - 0.3 - 0.4 * hq))) * step(0.55, hq.x);
        c += vec3(0.88, 0.92, 1.0) * f * uSnow * (0.5 - 0.1 * fl) * (1.0 + 0.4 * uWind.y);
    }
    if (uPetals > 0.0) {
        for (int l = 0; l < 2; l++) {
            float fl = float(l);
            vec2 q = (l == 0 ? p : pN) * (10.0 - 3.0 * fl) + vec2(uT * (0.10 + 0.05 * fl) + uWind.x * 0.5, -uT * (0.06 + 0.03 * fl));
            vec2 hq = h2(floor(q) + fl * 17.0);
            vec2 fq = fract(q) - 0.5;
            float a = uT * (0.8 + hq.y) + hq.x * 6.0;
            fq = mat2(cos(a), -sin(a), sin(a), cos(a)) * fq;
            float r = 0.10 + 0.06 * hq.y;
            float f = (1.0 - ss(r * 0.6, r, length(fq * vec2(1.0, 1.8)))) * step(0.70 - 0.12 * uBurst.y, hq.x);
            vec3 pc = mix(vec3(1.0, 0.74, 0.80), vec3(0.94, 0.40, 0.50), hq.y);
            pc = mix(pc, vec3(1.0, 0.95, 0.88), step(0.85, hq.y));       // a few cream blossoms
            c = mix(c, pc, f * uPetals * 0.9);
        }
    }
    c *= mix(0.55, 1.0, uWorld);
    float v = length((vUV - 0.5) * vec2(1.0, 0.8));
    c *= mix(1.0, 0.78, ss(0.45, 0.9, v));
    fragColor = vec4(pow(clamp(c, 0.0, 1.0), vec3(0.95)), 1.0);
}
""".replace("NH]", f"{NH}]").replace("i < NH;", f"i < {NH};").replace("SHUTIDX", str(PLAN.SHUT))


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def _script(text):
    o = [ord(ch) for ch in text]
    if any(0xAC00 <= x <= 0xD7AF for x in o):
        return "hangul"
    if any(0x3040 <= x <= 0x30FF or 0x4E00 <= x <= 0x9FFF for x in o):
        return "cjk"
    if any(0x0900 <= x <= 0x097F for x in o):
        return "devanagari"
    if any(0x0400 <= x <= 0x04FF for x in o):
        return "cyrillic"
    return "latin"


FALLBACK = {
    "hangul": ["/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"],
    "cjk": ["/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"],
    "devanagari": ["/usr/share/fonts/truetype/noto/NotoSerifDevanagari-Regular.ttf",
                   "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"],
    "cyrillic": ["/usr/share/fonts/truetype/noto/NotoSerif-Italic.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"],
}


def _font(text, size, italic=True):
    """Cormorant Garamond for Latin; for other scripts a font made for them, or None (the word is skipped)."""
    sc = _script(text)
    if sc != "latin":
        for path in FALLBACK[sc]:
            if os.path.isfile(path):
                try:
                    return ImageFont.truetype(path, int(size * 0.8))
                except OSError:
                    pass
        return None
    name = "cormorant-garamond-latin-600-italic.ttf" if italic else "cormorant-garamond-latin-600-normal.ttf"
    try:
        return ImageFont.truetype(os.path.join(FONTS, name), size)
    except OSError:
        return None


def bubble_rgba(lines, size, ink, label=None, label_size=None, tail=True):
    """A cream speech bubble with its words, as an RGBA patch (the campaign site's kind-word bubbles)."""
    fonts = [_font(ln, size) for ln in lines]
    if any(f is None for f in fonts):
        return None
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    tw = max(tmp.textlength(ln, font=f) for ln, f in zip(lines, fonts))
    lab_f = ImageFont.truetype(os.path.join(FONTS, "jost-latin-500-normal.ttf"), label_size) if label else None
    lab = " ".join(label) if label else ""
    if label:
        tw = max(tw, tmp.textlength(lab, font=lab_f))
    pad = size * 0.55
    lh = size * 1.08
    th = len(lines) * lh + (label_size * 1.6 if label else 0)
    Wp, Hp = int(tw + 2 * pad + 40), int(th + pad * 1.3 + size * 0.7 + 40)
    m = Image.new("L", (Wp, Hp), 0)
    d = ImageDraw.Draw(m)
    box = [20, 20, Wp - 20, 20 + th + pad * 1.3]
    d.rounded_rectangle(box, radius=min(size * 0.7, (box[3] - box[1]) / 2), fill=255)
    if tail:
        cx = Wp * 0.42
        d.polygon([(cx - size * 0.3, box[3] - 2), (cx + size * 0.2, box[3] - 2), (cx - size * 0.55, box[3] + size * 0.55)], fill=255)
    shape = np.asarray(m.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255.0
    glow = np.asarray(m.filter(ImageFilter.GaussianBlur(size * 0.35)), np.float32) / 255.0
    t = Image.new("L", (Wp, Hp), 0)
    dt = ImageDraw.Draw(t)
    y = 20 + pad * 0.6
    if label:
        dt.text(((Wp - dt.textlength(lab, font=lab_f)) / 2, y), lab, font=lab_f, fill=255)
        y += label_size * 1.6
    for ln, f in zip(lines, fonts):
        dt.text(((Wp - dt.textlength(ln, font=f)) / 2, y - size * 0.12), ln, font=f, fill=255)
        y += lh
    ta = np.asarray(t, np.float32) / 255.0
    cream = rgb("#FFF8EC")
    col = np.where(ta[..., None] > 0, rgb(ink)[None, None], cream[None, None])
    col = cream[None, None] * (1 - ta[..., None]) + rgb(ink)[None, None] * ta[..., None]
    alpha = np.clip(shape * 0.95 + glow * 0.35 * (1 - shape), 0, 1)
    return np.dstack([col, alpha])


class Overlay:
    """The kind words in flight and given large, composited over the frame."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        k = h / 1080.0
        self.big = [bubble_rgba(lines, int(100 * k), col, label=label, label_size=int(42 * k))
                    for label, lines, col, *_ in PLAN.WORDS]
        self.small_word = [bubble_rgba(lines, int(40 * k), col, label=None) for label, lines, col, *_ in PLAN.WORDS]
        self.small = {txt: bubble_rgba([txt], int(36 * k), "#7A4A60") for txt in PLAN.SMALL}
        self.small = {t: b for t, b in self.small.items() if b is not None}

    @staticmethod
    def paste(img, patch, cx, cy, alpha, scale=1.0):
        if patch is None or alpha <= 0.0:
            return
        if abs(scale - 1.0) > 0.02:
            pil = Image.fromarray(np.clip(patch * [1, 1, 1, 255], 0, 255).astype(np.uint8), "RGBA")
            pil = pil.resize((max(2, int(pil.width * scale)), max(2, int(pil.height * scale))), Image.LANCZOS)
            patch = np.asarray(pil, np.float32) / [1, 1, 1, 255]
        H, W = img.shape[:2]
        ph, pw = patch.shape[:2]
        x0, y0 = int(cx - pw / 2), int(cy - ph / 2)
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + pw), min(H, y0 + ph)
        if xa >= xb or ya >= yb:
            return
        p = patch[ya - y0:yb - y0, xa - x0:xb - x0]
        a = p[..., 3:4] * alpha
        img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - a) + p[..., :3] * a

    def apply(self, img, u):
        w, h = self.w, self.h
        z, (px, py), rise = u["uZoom"], u["uPan"], u["uRise"]

        def screen(x, y):           # village coordinates to pixels (top-down)
            sx, sy = (x - px) * z, (y - py - rise) * z
            return w / 2 + sx * h, h / 2 - sy * h

        for kind, what, x0, y0, x1, y1, prog, alpha, _ in u["bubbles"]:
            e = prog * prog * (3 - 2 * prog)
            x, y = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e + 0.05 * np.sin(np.pi * e)
            cx, cy = screen(x, y)
            if kind == "word":
                self.paste(img, self.small_word[what], cx, cy, alpha, 0.6 + 0.6 * e)
            else:
                self.paste(img, self.small.get(what), cx, cy, alpha * 0.95)
        if u["word"] is not None:
            k, a = u["word"]
            self.paste(img, self.big[k], w / 2, h * 0.25, a)
        return img


class Painter:
    def __init__(self, w, h, bookends=True):
        import moderngl
        self.mg = moderngl
        try:
            ctx = moderngl.create_standalone_context(backend="egl") if sys.platform.startswith("linux") \
                else moderngl.create_standalone_context()
        except Exception:
            ctx = moderngl.create_standalone_context()
        self.ctx, self.w, self.h = ctx, w, h
        self.prog = ctx.program(vertex_shader=VS, fragment_shader=FS)
        quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.vao = ctx.vertex_array(self.prog, [(quad, "2f", "aPos")])
        self.prog["uAspect"].value = w / h
        self.fbo = ctx.simple_framebuffer((w, h), components=3)
        self.ov = Overlay(w, h)
        self.bk = None
        if bookends:
            import film_s02m as F
            self.bk = F.Bookends(w, h)

    def _set(self, name, v):
        if name not in self.prog:
            return
        if isinstance(v, list):
            self.prog[name].write(np.array(v, "f4").tobytes())
        elif isinstance(v, tuple):
            self.prog[name].value = tuple(float(x) for x in v)
        else:
            self.prog[name].value = float(v)

    def frame(self, t):
        """The frame at time t, top-down RGB bytes."""
        self.ctx.__enter__()
        u = PLAN.state(t)
        for k, v in u.items():
            if k.startswith("u"):
                self._set(k, v)
        self._set("uT", t)
        self.fbo.use()
        self.vao.render(self.mg.TRIANGLE_STRIP)
        img = np.frombuffer(self.fbo.read(components=3), np.uint8).reshape(self.h, self.w, 3)[::-1].astype(np.float32)
        img = self.ov.apply(img, u)
        if self.bk is not None and self.bk.active(t):
            ov = self.bk.layer(t)[::-1]
            img = 255.0 - (255.0 - img) * (255.0 - ov) / 255.0
        return np.clip(img, 0, 255).astype(np.uint8).tobytes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int, default=None)
    ap.add_argument("--out", default="")
    ap.add_argument("--res", default="1080p", choices=sorted(RES))
    ap.add_argument("--crf", default="16")
    ap.add_argument("--no-bookends", action="store_true")
    a = ap.parse_args()
    w, h = RES[a.res]
    P = Painter(w, h, bookends=not a.no_bookends)
    if a.stills:
        os.makedirs(a.outdir, exist_ok=True)
        for s in a.stills.split(","):
            t0 = time.time()
            Image.frombytes("RGB", (w, h), P.frame(float(s))).save(os.path.join(a.outdir, f"t{float(s):06.2f}.png"))
            print(f"still {float(s):6.2f}s  {time.time() - t0:.2f}s", flush=True)
        return
    f0, f1 = a.range
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS),
           "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium",
           "-crf", a.crf, "-pix_fmt", "yuv420p", "-g", str(FPS), "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", "-color_range", "tv", "-movflags", "+faststart", a.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(f0, f1):
        ff.stdin.write(P.frame(i / FPS))
        if (i - f0) % 120 == 0:
            print(f"frame {i}  {time.time() - t0:.0f}s", flush=True)
    ff.stdin.close()
    if ff.wait() != 0:
        sys.exit("ffmpeg failed")
    print("done", a.out, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
