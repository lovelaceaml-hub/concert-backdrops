"""Song 02, The Rose: concept stills for the fresh concert-bible design ("The Moon Rose", 2026-12-02).

A new look, drawn from the song alone: a hushed moonlit snowfield seen at the scale of a seed, glittering crystals
close to the lens, silver pines and the moon with its halo far off, the concert's arch of nine lights as a quiet
constellation (Encouragement and Compliment lit). The signature motion is the golden-angle spiral: drifting
crystals gather round the seed in the spiral every rose is built on, and on the sung word "rose" that spiral opens
as the petals of a rose of moonlight. At the ending the rose's light rises into the moon, and the moon becomes the
Earth.

Concept only (three stills for Anthony's approval of the design), not the film. From the repository root:

    python engine/styles/s02_moon/concept_s02.py --out project-docs/concert-bible/songs/s02
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

W, H = 1920, 1080

VS = """
#version 330
in vec2 aPos; out vec2 vUV;
void main(){ vUV = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); }
"""

FS = r"""
#version 330
in vec2 vUV; out vec4 fragColor;
uniform float uAspect, uT;
uniform float uSeed, uSpiral, uBloom, uRise, uEarth, uEnc, uSnow, uNight;
uniform vec2 uCam;
uniform vec3 uCol[9];
const float PI = 3.14159265;
const float GA = 2.39996323;            // the golden angle

float h1(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
vec2 h2(vec2 p){ return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p){ float a = 0.0, w = 0.5; for (int i = 0; i < 5; i++) { a += w * vn(p); p *= 2.03; w *= 0.5; } return a; }
float ss(float a, float b, float x){ float u = clamp((x - a) / (b - a), 0.0, 1.0); return u * u * (3.0 - 2.0 * u); }

// a six-fold snow crystal (signed distance, r = size)
float crystal(vec2 p, float r){
    float a = atan(p.y, p.x), l = length(p);
    a = mod(a + PI / 6.0, PI / 3.0) - PI / 6.0;
    vec2 q = vec2(cos(a), sin(a)) * l;
    float arm = max(abs(q.y) - 0.06 * r, q.x - r);
    for (int k = 1; k < 4; k++) {
        float fk = float(k);
        vec2 b = vec2(r * (0.25 * fk), 0.0);
        vec2 d = q - b;
        vec2 dir = normalize(vec2(0.6, 0.8));
        float t = clamp(dot(vec2(d.x, abs(d.y)), dir), 0.0, r * (0.42 - 0.1 * fk));
        arm = min(arm, length(vec2(d.x, abs(d.y)) - dir * t) - 0.035 * r);
    }
    return min(arm, l - 0.12 * r);
}

vec3 sky(vec2 p, vec2 moon){
    vec3 top = vec3(0.055, 0.082, 0.19), mid = vec3(0.106, 0.145, 0.28), hor = vec3(0.23, 0.30, 0.48);
    vec3 c = mix(hor, mid, ss(-0.05, 0.18, p.y));
    c = mix(c, top, ss(0.18, 0.55, p.y));
    float dm = length(p - moon);
    c += vec3(0.55, 0.62, 0.80) * 0.35 * exp(-dm * 4.5);                 // the moon's glow
    c += vec3(0.60, 0.66, 0.85) * 0.06 * exp(-pow((dm - 0.24) / 0.018, 2.0));   // the moon halo
    vec2 g = p * 70.0;
    vec2 hh = h2(floor(g));
    float st = step(0.965, hh.x) * (1.0 - ss(0.05, 0.22, length(fract(g) - 0.5))) * ss(0.0, 0.15, p.y);
    c += vec3(0.85, 0.9, 1.0) * st * (0.5 + 0.5 * sin(uT * 2.0 + hh.y * 40.0)) * (1.0 - exp(-dm * 6.0));
    return c;
}

void main(){
    vec2 s = (vUV - 0.5) * vec2(uAspect, 1.0);
    vec2 p = s + uCam;
    vec2 moon = vec2(0.46, 0.27);
    float moonR = 0.075;
    vec3 c = sky(p * 0.9, moon);
    // the arch of nine lights: a quiet constellation over the sky (Encouragement and Compliment lit)
    for (int i = 0; i < 9; i++) {
        float fi = float(i);
        float a = radians(158.0 - fi * 17.0);
        vec2 q = vec2(-0.02, -0.02) + vec2(cos(a) * 0.62, sin(a) * 0.40);
        float lit = (i == 6) ? (0.75 + 0.9 * uEnc) : ((i == 8) ? 0.7 : 0.10);
        vec3 col = (i == 8) ? vec3(0.55, 0.62, 0.92) : uCol[i];
        float d = length(p * 0.9 - q);
        c += col * lit * (exp(-d / 0.005) * 1.8 + exp(-d / 0.03) * 0.45);
    }
    // the moon (it becomes the Earth at the ending)
    float dm = length(p * 0.9 - moon);
    if (dm < moonR * 1.02) {
        vec2 mq = (p * 0.9 - moon) / moonR;
        float sph = sqrt(max(1.0 - dot(mq, mq), 0.0));
        vec3 mc = vec3(0.91, 0.93, 0.97) * (0.80 + 0.20 * fbm(mq * 3.0 + 4.0)) - 0.10 * ss(0.55, 0.75, fbm(mq * 5.0));
        vec2 lon = vec2(mq.x / (sph + 0.3) + uT * 0.02, mq.y / (sph + 0.3));
        float land = ss(0.50, 0.56, fbm(lon * 2.2 + 3.0));
        vec3 ec = mix(vec3(0.20, 0.42, 0.78), vec3(0.35, 0.62, 0.38), land);
        ec = mix(ec, vec3(0.97), 0.7 * ss(0.62, 0.72, fbm(lon * 3.5 + 9.0)));
        mc = mix(mc, ec * (0.6 + 0.5 * sph), uEarth);
        c = mix(c, mc, 1.0 - ss(0.98, 1.02, dm / moonR));
    }
    // far pines, their tips caught by the moon
    float pine = 0.0;
    {
        float x = p.x * 0.85 * 22.0;
        float cell = floor(x), fx = fract(x) - 0.5;
        float hgt = 0.05 + 0.06 * h1(vec2(cell, 3.0));
        float base = -0.03 + 0.02 * sin(p.x * 2.0) + 0.01 * h1(vec2(cell, 7.0));
        float y = (p.y * 0.85 - base) / hgt;
        pine = step(abs(fx), 0.42 * (1.0 - y) * (0.8 + 0.2 * sin(y * 40.0))) * step(0.0, y) * step(y, 1.0);
        pine = max(pine, step(p.y * 0.85, base + 0.005));
        c = mix(c, vec3(0.07, 0.10, 0.20), pine * 0.92);
        c += vec3(0.6, 0.68, 0.85) * 0.25 * pine * step(0.5, fract(y * 5.0)) * ss(0.3, 0.9, y) * step(fx, 0.0);
    }
    // the snowfield, seen low: drifts with blue shadows, the moon's light on their crests, glints everywhere
    float ground = -0.06 + 0.03 * sin(p.x * 3.0 + 0.4) + 0.015 * fbm(vec2(p.x * 4.0, 1.0));
    if (p.y < ground) {
        float depth = clamp((ground - p.y) / 0.45, 0.0, 1.0);
        vec2 sp = vec2(p.x / (0.15 + depth), depth * 6.0);
        float drift = fbm(sp * 1.5 + 2.0);
        vec3 lit = vec3(0.70, 0.78, 0.92), shad = vec3(0.24, 0.32, 0.55);
        c = mix(shad, lit, ss(0.35, 0.75, drift) * (0.6 + 0.4 * (1.0 - depth)));
        c *= 0.65 + 0.35 * depth;
        vec2 g = vec2(p.x, p.y) * mix(260.0, 60.0, depth);
        vec2 hh = h2(floor(g));
        float glint = step(0.93, hh.x) * (1.0 - ss(0.05, 0.3, length(fract(g) - 0.5)));
        c += vec3(0.95, 0.97, 1.0) * glint * (0.4 + 0.6 * sin(uT * 3.0 + hh.y * 50.0) * 0.5 + 0.5) * 0.9;
        // the moonpath on the snow
        c += vec3(0.5, 0.56, 0.72) * 0.25 * exp(-abs(p.x - moon.x / 0.9 * 0.8) * 6.0) * (1.0 - depth);
    }
    // the seed beneath the snow: a warm-violet heart of light, beating
    vec2 seed = vec2(-0.20, -0.30);
    if (uSeed > 0.0) {
        float d = length((p - seed) * vec2(1.0, 1.4));
        c += vec3(0.62, 0.42, 0.96) * uSeed * 0.55 * exp(-d * 9.0);
        c += vec3(1.0, 0.86, 0.95) * uSeed * 0.9 * exp(-d * 60.0);
    }
    // the golden-angle spiral: crystals gather round the seed and become the petals of a rose of moonlight
    vec2 rc = mix(seed, vec2(-0.20, -0.10), uBloom);
    if (uSpiral > 0.0) {
        // a stem of light from the seed up to the rose
        if (uBloom > 0.0) {
            float sx = abs(p.x - rc.x - 0.01 * sin((p.y - seed.y) * 12.0));
            float on = step(seed.y, p.y) * step(p.y, rc.y);
            c += vec3(0.55, 0.85, 0.65) * uBloom * on * (exp(-sx * 400.0) * 0.6 + exp(-sx * 60.0) * 0.12);
        }
        for (int j = 0; j < 70; j++) {
            float fi = float(69 - j);                     // outer petals first, inner ones over them
            float a = fi * GA + uT * 0.15;
            float rr = 0.023 * sqrt(fi + 0.6) * mix(1.8, 1.0, uBloom) * (0.3 + 0.7 * uSpiral);
            vec2 cp = rc + vec2(cos(a), sin(a) * 0.80) * rr;
            vec2 d = p - cp;
            if (uBloom > 0.0) {
                vec2 dir = normalize(cp - rc + 1e-5);
                vec2 q = vec2(dot(d, dir), dot(d, vec2(-dir.y, dir.x)));
                float inner = fi / 69.0;
                float len = 0.016 + 0.042 * pow(inner, 0.8);
                float wid = len * mix(0.55, 0.9, inner);
                q.x += len * 0.35;                         // petals overlap toward the heart
                float e = length(q / vec2(len, wid)) - 1.0;
                vec3 pc = mix(vec3(0.55, 0.10, 0.22), vec3(0.98, 0.82, 0.88), pow(inner, 0.8));
                float cup = 0.55 + 0.45 * ss(-1.0, 0.6, q.x / len);   // lit toward the outer rim, shaded at the base
                float m = (1.0 - ss(-0.12, 0.04, e)) * uBloom;
                c = mix(c, pc * cup, m * 0.92);
                c += vec3(1.0, 0.92, 0.96) * m * 0.30 * exp(-abs(e) * 14.0) * inner;
            }
            float k = crystal(d, 0.010 + 0.002 * sqrt(fi));
            float ca = (1.0 - uBloom) * uSpiral;
            c += vec3(0.85, 0.92, 1.0) * ca * (1.0 - ss(0.0, 0.0025, k)) * 0.9;
            c += vec3(0.6, 0.55, 0.95) * ca * 0.10 * exp(-length(d) * 120.0);
        }
        c += vec3(1.0, 0.85, 0.92) * uBloom * 0.18 * exp(-length((p - rc) * vec2(1.0, 1.2)) * 6.0);
    }
    // the rose's light rising to the moon (ending)
    if (uRise > 0.0) {
        vec2 a = rc, b = moon / 0.9;
        vec2 pos = mix(a, b, uRise);
        c += vec3(1.0, 0.88, 0.95) * 0.9 * exp(-length(p - pos) * 70.0);
        float trail = 0.0;
        for (int i = 1; i < 12; i++) { vec2 q = mix(a, b, max(uRise - 0.04 * float(i), 0.0)); trail += exp(-length(p - q) * 160.0) * (1.0 - float(i) / 12.0); }
        c += vec3(0.9, 0.8, 1.0) * trail * 0.4;
        // the nine expression lights begin to circle it
        for (int i = 0; i < 9; i++) {
            float an = float(i) * 2.0 * PI / 9.0 + uT * 0.6;
            vec2 q = moon / 0.9 + vec2(cos(an) * 0.14, sin(an) * 0.045);
            float d = length(p - q);
            c += uCol[i] * uEarth * (exp(-d / 0.004) * 1.2 + exp(-d / 0.018) * 0.4);
        }
    }
    // large crystals near the lens, out of focus, and falling snow in three depths
    for (int i = 0; i < 7; i++) {
        float fi = float(i);
        vec2 cp = vec2(-0.85 + 1.7 * h1(vec2(fi, 2.0)), -0.48 + 0.25 * h1(vec2(fi, 5.0)));
        cp.y += (i > 4) ? 0.75 : 0.0;
        float k = crystal(s - cp, 0.06 + 0.04 * h1(vec2(fi, 9.0)));
        c += vec3(0.75, 0.82, 1.0) * 0.10 * (1.0 - ss(-0.02, 0.03, k));
    }
    for (int l = 0; l < 3; l++) {
        float fl = float(l);
        vec2 q = s * (8.0 + 9.0 * fl) + vec2(0.3 * sin(uT * 0.3 + fl), uT * (0.6 - 0.15 * fl));
        vec2 hh = h2(floor(q));
        float r = (0.07 + 0.05 * hh.y) * (1.0 - 0.25 * fl);
        float f = (1.0 - ss(r * 0.4, r, length(fract(q) - 0.3 - 0.4 * hh))) * step(0.55, hh.x);
        c += vec3(0.85, 0.9, 1.0) * f * uSnow * (0.55 - 0.12 * fl);
    }
    float v = length((vUV - 0.5) * vec2(1.0, 0.8));
    c *= mix(1.0, 0.70, ss(0.40, 0.85, v));
    c = c / (1.0 + 0.15 * c);                       // gentle highlight roll-off
    fragColor = vec4(pow(clamp(c, 0.0, 1.0), vec3(0.95)), 1.0);
}
"""

CAMPAIGN = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]

STILLS = {   # name: uniforms (a moment of the design)
    "still-1": dict(uT=12.0, uSeed=0.0, uSpiral=0.0, uBloom=0.0, uRise=0.0, uEarth=0.0, uEnc=0.0, uSnow=0.8,
                    uCam=(0.0, 0.0)),
    "still-2": dict(uT=196.4, uSeed=0.6, uSpiral=1.0, uBloom=1.0, uRise=0.0, uEarth=0.0, uEnc=1.0, uSnow=0.0,
                    uCam=(-0.05, -0.02)),
    "still-3": dict(uT=205.0, uSeed=0.0, uSpiral=1.0, uBloom=0.9, uRise=0.85, uEarth=0.8, uEnc=1.0, uSnow=0.0,
                    uCam=(0.02, 0.02)),
}


def main():
    import moderngl
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="project-docs/concert-bible/songs/s02")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    try:
        ctx = moderngl.create_standalone_context(backend="egl") if sys.platform.startswith("linux") \
            else moderngl.create_standalone_context()
    except Exception:
        ctx = moderngl.create_standalone_context()
    prog = ctx.program(vertex_shader=VS, fragment_shader=FS)
    quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
    vao = ctx.vertex_array(prog, [(quad, "2f", "aPos")])
    fbo = ctx.simple_framebuffer((W, H), components=3)
    prog["uAspect"].value = W / H
    prog["uCol"].write(np.array([[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)] for h in CAMPAIGN], "f4").tobytes())
    for name, u in STILLS.items():
        for k, v in u.items():
            if k in prog:
                prog[k].value = v
        fbo.use()
        vao.render(moderngl.TRIANGLE_STRIP)
        img = Image.frombytes("RGB", (W, H), fbo.read(components=3)).transpose(Image.FLIP_TOP_BOTTOM)
        path = os.path.join(a.out, name + ".jpg")
        q = 90
        while True:
            img.save(path, quality=q, optimize=True)
            if os.path.getsize(path) < 400_000 or q < 50:
                break
            q -= 5
        print(path, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    main()
