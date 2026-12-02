"""Song 02, The Rose: concept stills for "Where Love Reaches, Spring Comes" (concert bible section 0, reflecting
the Mother's Love and Peace Day campaign, 2026-12-02).

A small snowy village under the moon. One window glows warm cream: where a mother's love begins. Kind words drift
from it like the campaign's speech bubbles; each house they reach lights warm, its snow melts and carnations bloom
on its sill; spring spreads street by street, then beyond the hills to the whole world.

    python engine/styles/s02_moon/concept3_s02.py --out project-docs/concert-bible/songs/s02
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
FONTS = os.path.join(ROOT, "fonts")
W, H = 1920, 1080

VS = """
#version 330
in vec2 aPos; out vec2 vUV;
void main(){ vUV = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); }
"""

FS = r"""
#version 330
in vec2 vUV; out vec4 fragColor;
uniform float uAspect, uT, uSpread, uSpring, uDawn, uRise;
uniform vec2 uHome;
const float PI = 3.14159265;
float h1(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
vec2 h2(vec2 p){ return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p){ float a = 0.0, w = 0.5; for (int i = 0; i < 5; i++) { a += w * vn(p); p *= 2.03; w *= 0.5; } return a; }
float ss(float a, float b, float x){ float u = clamp((x - a) / (b - a), 0.0, 1.0); return u * u * (3.0 - 2.0 * u); }

// how warm a place is: the love spreads out from the home (uHome) over the village, then beyond
float reach(vec2 p){ return ss(uSpread + 0.05, uSpread - 0.05, length((p - uHome) * vec2(1.0, 1.8))); }

vec3 house(vec2 p, vec2 base, float w, float h, float seed, inout float occ){
    // a little house: walls, a pitched roof with snow, a window that is dark or warm
    vec2 q = p - base;
    float walls = step(abs(q.x), w) * step(0.0, q.y) * step(q.y, h);
    float roof = step(q.y, h + w * 0.75 - abs(q.x) * 0.75) * step(h, q.y) * step(abs(q.x), w * 1.15);
    float m = max(walls, roof);
    occ = max(occ, m);
    if (m <= 0.0) return vec3(0.0);
    float warm = reach(base);
    vec3 wall = mix(vec3(0.16, 0.19, 0.33), vec3(0.42, 0.30, 0.30), warm * 0.6);
    vec3 col = wall;
    float snowRoof = roof * step(h + w * 0.75 - abs(q.x) * 0.75 - 0.012 * (1.0 + 2.0 * (1.0 - uSpring)), q.y);
    col = mix(col, mix(vec3(0.78, 0.84, 0.96), vec3(0.62, 0.42, 0.40), uSpring * warm), snowRoof * (1.0 - 0.8 * uSpring * warm));
    col = mix(col, vec3(0.55, 0.34, 0.33), roof * (1.0 - snowRoof) * 0.7);
    vec2 wq = q - vec2(0.0, h * 0.45);
    float win = step(abs(wq.x), w * 0.38) * step(abs(wq.y), h * 0.22);
    vec3 dark = vec3(0.05, 0.06, 0.14);
    vec3 lit = vec3(1.0, 0.90, 0.68);
    col = mix(col, mix(dark, lit, warm), win);
    // carnations on the sill of a warm house
    if (warm > 0.3) {
        for (int k = 0; k < 3; k++) {
            vec2 c = vec2((float(k) - 1.0) * w * 0.28, h * 0.20);
            float d = length(q - c);
            col = mix(col, mix(vec3(0.93, 0.36, 0.45), vec3(1.0, 0.62, 0.68), h1(vec2(seed, float(k)))), (1.0 - ss(0.006, 0.011, d)) * warm);
        }
    }
    return col;
}

void main(){
    vec2 s = (vUV - 0.5) * vec2(uAspect, 1.0);
    vec2 p = s * (1.0 - 0.35 * uRise) + vec2(0.0, 0.25 * uRise);
    // moonlit sky, warming toward a cream dawn as the spring spreads
    vec3 night = mix(vec3(0.22, 0.26, 0.45), vec3(0.05, 0.07, 0.18), ss(-0.1, 0.5, p.y));
    vec3 dawn = mix(vec3(1.0, 0.93, 0.82), vec3(0.78, 0.80, 0.98), ss(-0.1, 0.5, p.y));
    vec3 c = mix(night, dawn, uDawn);
    vec2 moon = vec2(0.52, 0.30);
    float dm = length(p - moon);
    c += vec3(0.75, 0.80, 0.95) * 0.30 * exp(-dm * 5.0) * (1.0 - 0.6 * uDawn);
    c = mix(c, vec3(0.93, 0.94, 0.98), (1.0 - ss(0.055, 0.06, dm)) * (1.0 - uDawn * 0.5));
    vec2 g = p * 70.0;
    vec2 hh = h2(floor(g));
    c += vec3(0.9) * step(0.97, hh.x) * (1.0 - ss(0.05, 0.2, length(fract(g) - 0.5))) * ss(0.0, 0.2, p.y) * (1.0 - uDawn);
    // far hills with more villages: tiny windows that light as the love reaches beyond
    float hill = -0.02 + 0.04 * sin(p.x * 3.0) + 0.02 * fbm(vec2(p.x * 3.0, 2.0));
    if (p.y < hill) {
        c = mix(vec3(0.20, 0.24, 0.40), vec3(0.85, 0.80, 0.76), uDawn * 0.6);
        c = mix(c, vec3(0.80, 0.86, 0.97), 0.35 * (1.0 - uSpring) * ss(hill - 0.02, hill, p.y));
        vec2 gw = p * vec2(90.0, 140.0);
        vec2 hw = h2(floor(gw));
        float dot_ = step(0.93, hw.x) * (1.0 - ss(0.1, 0.35, length(fract(gw) - 0.5))) * step(p.y, hill - 0.01);
        float far = ss(uSpread - 0.4, uSpread - 0.8, abs(p.x - uHome.x) + 0.5);
        c += vec3(1.0, 0.82, 0.55) * dot_ * (0.15 + 0.85 * max(far, ss(0.6, 1.0, uSpread)));
    }
    // the near snowfield and the village
    float ground = -0.12 + 0.02 * sin(p.x * 2.0 + 1.0);
    if (p.y < ground) {
        float warm = reach(vec2(p.x, max(p.y, -0.4)));
        vec3 snow = mix(vec3(0.62, 0.70, 0.88), vec3(0.85, 0.88, 0.98), fbm(p * 6.0));
        vec3 grass = mix(vec3(0.45, 0.66, 0.38), vec3(0.62, 0.78, 0.45), fbm(p * 8.0));
        c = mix(snow * (0.75 + 0.25 * uDawn), grass, uSpring * warm);
        c += vec3(1.0, 0.85, 0.60) * 0.18 * warm * (1.0 - uSpring);
    }
    float occ = 0.0;
    for (int r = 0; r < 3; r++) {
        float fr = float(r);
        for (int i = 0; i < 9; i++) {
            float fi = float(i);
            float x = -0.85 + fi * 0.21 + 0.08 * h1(vec2(fi, fr)) + 0.05 * fr;
            float y = -0.13 - 0.10 * fr + 0.01 * h1(vec2(fr, fi));
            float w = 0.028 + 0.012 * fr;
            vec3 hc = house(p, vec2(x, y), w, w * (1.1 + 0.3 * h1(vec2(fi + 3.0, fr))), fi + 10.0 * fr, occ);
            if (hc != vec3(0.0)) c = hc;
        }
    }
    // the home where the love begins: its window glows from the first frame
    float dh = length((p - uHome - vec2(0.0, 0.035)) * vec2(1.0, 1.3));
    c += vec3(1.0, 0.82, 0.55) * (0.55 * exp(-dh * 22.0) + 0.20 * exp(-dh * 6.0)) * (1.0 - uDawn);
    // the warm glow round every house the love has reached
    c += vec3(1.0, 0.80, 0.55) * 0.12 * reach(p) * ss(0.0, -0.3, p.y) * (1.0 - uDawn * 0.5);
    // blossoms and carnation petals drifting in the spring air
    if (uSpring > 0.0) {
        for (int l = 0; l < 2; l++) {
            float fl = float(l);
            vec2 q = s * (9.0 + 6.0 * fl) + vec2(uT * 0.08 * (1.0 + fl), -uT * 0.05);
            vec2 hq = h2(floor(q));
            float r = 0.10 + 0.06 * hq.y;
            float f = (1.0 - ss(r * 0.5, r, length((fract(q) - 0.5) * vec2(1.0, 1.6)))) * step(0.72, hq.x);
            vec3 pc = mix(vec3(1.0, 0.72, 0.78), vec3(0.95, 0.42, 0.52), hq.y);
            c = mix(c, pc, f * uSpring * 0.85);
        }
    }
    // snow still falling where the love has not yet reached
    for (int l = 0; l < 2; l++) {
        float fl = float(l);
        vec2 q = s * (14.0 + 8.0 * fl) + vec2(0.2 * sin(uT * 0.3 + fl), uT * 0.5);
        vec2 hq = h2(floor(q));
        float f = (1.0 - ss(0.03, 0.08, length(fract(q) - 0.5))) * step(0.6, hq.x);
        c += vec3(0.9, 0.93, 1.0) * f * 0.6 * (1.0 - uSpring);
    }
    float v = length((vUV - 0.5) * vec2(1.0, 0.8));
    c *= mix(1.0, 0.78, ss(0.45, 0.9, v));
    fragColor = vec4(pow(clamp(c, 0.0, 1.0), vec3(0.95)), 1.0);
}
"""


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def render(**u):
    import moderngl
    try:
        ctx = moderngl.create_standalone_context(backend="egl")
    except Exception:
        ctx = moderngl.create_standalone_context()
    prog = ctx.program(vertex_shader=VS, fragment_shader=FS)
    quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
    vao = ctx.vertex_array(prog, [(quad, "2f", "aPos")])
    fbo = ctx.simple_framebuffer((W, H), components=3)
    prog["uAspect"].value = W / H
    for k, v in u.items():
        if k in prog:
            prog[k].value = v
    fbo.use()
    vao.render(moderngl.TRIANGLE_STRIP)
    return np.frombuffer(fbo.read(components=3), np.uint8).reshape(H, W, 3)[::-1].astype(np.float32)


def bubble(img, text, cx, cy, size, col="#FFF3DA", ink="#5A4070", alpha=1.0):
    """A kind word drifting between places, like the campaign site's speech bubbles."""
    cjk = any(ord(ch) > 0x2E80 for ch in text)
    f = ImageFont.truetype("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", int(size * 0.8)) if cjk else \
        ImageFont.truetype(os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf"), size)
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    tw = tmp.textlength(text, font=f)
    pad = size * 0.45
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    box = [cx - tw / 2 - pad, cy - size * 0.55 - pad * 0.5, cx + tw / 2 + pad, cy + size * 0.55 + pad * 0.5]
    d.rounded_rectangle(box, radius=size * 0.6, fill=255)
    d.polygon([(cx - size * 0.25, box[3] - 2), (cx + size * 0.15, box[3] - 2), (cx - size * 0.45, box[3] + size * 0.45)], fill=255)
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(1.2)), np.float32)[..., None] / 255.0 * alpha
    g = np.asarray(m.filter(ImageFilter.GaussianBlur(16)), np.float32)[..., None] / 255.0 * alpha
    img = img + (rgb(col) - img) * np.clip(g * 0.35, 0, 1)
    img = img * (1 - a * 0.92) + rgb(col) * a * 0.92
    t = Image.new("L", (W, H), 0)
    ImageDraw.Draw(t).text((cx - tw / 2, cy - size * 0.62), text, font=f, fill=255)
    ta = np.asarray(t, np.float32)[..., None] / 255.0 * alpha
    return img * (1 - ta) + rgb(ink) * ta


def big_word(img, label, lines, col, glow=None, cy=0.30):
    """An expression given large, in its exact wording and colour, in a soft cream speech bubble."""
    f_lab = ImageFont.truetype(os.path.join(FONTS, "jost-latin-500-normal.ttf"), 44)
    f_txt = ImageFont.truetype(os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf"), 104)
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    tw = max(tmp.textlength(ln, font=f_txt) for ln in lines)
    hgt = 70 + 112 * len(lines)
    top = H * cy - hgt / 2
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    box = [W / 2 - tw / 2 - 70, top - 40, W / 2 + tw / 2 + 70, top + hgt + 30]
    d.rounded_rectangle(box, radius=70, fill=255)
    d.polygon([(W / 2 - 60, box[3] - 4), (W / 2 + 10, box[3] - 4), (W / 2 - 110, box[3] + 70)], fill=255)
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(1.5)), np.float32)[..., None] / 255.0
    g = np.asarray(m.filter(ImageFilter.GaussianBlur(30)), np.float32)[..., None] / 255.0
    img = img + (rgb("#FFF3DA") - img) * np.clip(g * 0.5, 0, 1)
    img = img * (1 - a * 0.94) + rgb("#FFF8EC") * a * 0.94
    t = Image.new("L", (W, H), 0)
    dt = ImageDraw.Draw(t)
    lab = " ".join(label)
    dt.text(((W - dt.textlength(lab, font=f_lab)) / 2, top), lab, font=f_lab, fill=255)
    y = top + 64
    for ln in lines:
        dt.text(((W - dt.textlength(ln, font=f_txt)) / 2, y), ln, font=f_txt, fill=255)
        y += 112
    ta = np.asarray(t, np.float32)[..., None] / 255.0
    return img * (1 - ta) + rgb(col) * ta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="project-docs/concert-bible/songs/s02")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    home = (-0.43, -0.23)
    stills = {}
    # 1: the winter village under the moon; one warm window, where a mother's love begins; Respect, the first
    #    kind word, on its way to the house next door
    img = render(uT=20.0, uSpread=0.07, uSpring=0.0, uDawn=0.0, uRise=0.0, uHome=home)
    img = bubble(img, "“I’d love to hear more about your thoughts.”", W * 0.40, H * 0.47, 40, ink="#667AF6")
    stills["still-1"] = img
    # 2: the biggest moment: Encouragement given to the whole lonely winter; the warmth spreads through the
    #    village, snow melting, carnations on the sills
    img = render(uT=172.0, uSpread=0.75, uSpring=0.35, uDawn=0.15, uRise=0.0, uHome=home)
    img = big_word(img, "ENCOURAGEMENT", ["“I’ll pray (or root) for you.", "Everything will go well.”"], "#9E6AF6")
    stills["still-2"] = img
    # 3: before the ending: spring over the whole village and the hills beyond, blossoms in the air, kind words in
    #    many languages passing between places, the cream dawn
    img = render(uT=203.0, uSpread=2.0, uSpring=1.0, uDawn=0.85, uRise=0.3, uHome=home)
    for txt, x, y, sz in (("Obrigado", 0.20, 0.30, 40), ("Gracias", 0.74, 0.26, 40), ("Merci", 0.48, 0.18, 36),
                          ("Cheer up!", 0.86, 0.46, 34), ("ありがとう", 0.12, 0.52, 40), ("Danke", 0.60, 0.42, 32)):
        img = bubble(img, txt, W * x, H * y, sz, ink="#7A4A60")
    stills["still-3"] = img
    for name, im in stills.items():
        path = os.path.join(a.out, name + ".jpg")
        pic = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
        q = 90
        while True:
            pic.save(path, quality=q, optimize=True)
            if os.path.getsize(path) < 400_000 or q < 50:
                break
            q -= 5
        print(path, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    main()
