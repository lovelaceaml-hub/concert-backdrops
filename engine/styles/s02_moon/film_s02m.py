"""Song 02, The Rose: "The Moon Rose" film renderer (approved design, 2026-12-02).

A hushed moonlit snowfield seen at the seed's own scale. Layers, each moving with the camera at its own rate:
the sky (stars, the moon and its halo, passing clouds), the far pines, the snowfield (drifts, glints, the moonpath,
the cold pictures of verse 1, the buried branch of frost buds, the long trail), the seed of light under the snow,
the golden-angle spiral of crystals that opens into the rose of moonlight, and in front, snowfall and large
out-of-focus crystals. The two expression words are drawn on the screen in their exact wording and colours.
The bookends (title card, corner logo, Earth-to-emblem ending, end card) come from the shared module.

    python engine/styles/s02_moon/film_s02m.py --stills 20,75,170,196.4 --outdir out/stills
    python engine/styles/s02_moon/film_s02m.py --range 0 600 --out out/part.mp4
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
import plan_s02m as PLAN  # noqa: E402

FPS = 60
TOTAL = PLAN.TOTAL
RES = {"1080p": (1920, 1080), "4k": (3840, 2160), "540p": (960, 540)}   # 1080p until Anthony approves
FONTS = os.path.join(ROOT, "fonts")
CAMPAIGN = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]

VS = """
#version 330
in vec2 aPos; out vec2 vUV;
void main(){ vUV = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); }
"""

FS = r"""
#version 330
in vec2 vUV; out vec4 fragColor;
uniform float uAspect, uT, uZoom, uWorld, uSnow, uTrail, uMoonWarm;
uniform vec2 uPan, uWind, uStrings, uEnd;
uniform vec3 uCold, uBeam, uSeed, uNight;
uniform vec4 uMusic, uBranch, uRose, uPh;
uniform vec3 uCol[9], uInk;
uniform sampler2D uPhrase;
const float PI = 3.14159265;
const float GA = 2.39996323;
uniform vec2 MOON;
uniform float uMoonA, uRoseA;
const float MOONR = 0.075;
const vec2 SEED = vec2(-0.20, -0.30);
const vec2 ROSE = vec2(-0.20, -0.10);

float h1(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
vec2 h2(vec2 p){ return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p){ float a = 0.0, w = 0.5; for (int i = 0; i < 5; i++) { a += w * vn(p); p *= 2.03; w *= 0.5; } return a; }
float ss(float a, float b, float x){ float u = clamp((x - a) / (b - a), 0.0, 1.0); return u * u * (3.0 - 2.0 * u); }
float seg(vec2 p, vec2 a, vec2 b){ vec2 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-10), 0.0, 1.0); return length(pa - ba * h); }

float crystal(vec2 p, float r){
    float a = atan(p.y, p.x), l = length(p);
    a = mod(a + PI / 6.0, PI / 3.0) - PI / 6.0;
    vec2 q = vec2(cos(a), sin(a)) * l;
    float arm = max(abs(q.y) - 0.06 * r, q.x - r);
    for (int k = 1; k < 4; k++) {
        float fk = float(k);
        vec2 d = q - vec2(r * 0.25 * fk, 0.0);
        vec2 dir = vec2(0.6, 0.8);
        float t = clamp(dot(vec2(d.x, abs(d.y)), dir), 0.0, r * (0.42 - 0.1 * fk));
        arm = min(arm, length(vec2(d.x, abs(d.y)) - dir * t) - 0.035 * r);
    }
    return min(arm, l - 0.12 * r);
}

float groundY(float x){ return -0.06 + 0.03 * sin(x * 3.0 + 0.4) + 0.015 * fbm(vec2(x * 4.0, 1.0)); }

void main(){
    vec2 s = (vUV - 0.5) * vec2(uAspect, 1.0);
    float beat = uMusic.x, down = uMusic.y, vox = uMusic.z, acc = uMusic.w;
    float night = uNight.x, cloud = uNight.y;
    // the layers: sky (far), pines, the field (near), the front
    vec2 pS = s / (1.0 + 0.2 * (uZoom - 1.0)) + uPan * 0.2;
    vec2 pP = s / (1.0 + 0.5 * (uZoom - 1.0)) + uPan * 0.5;
    vec2 p = s / uZoom + uPan;
    vec2 pN = s / (1.0 + 1.5 * (uZoom - 1.0)) + uPan * 1.5;
    float light = mix(1.0, 0.45, night) * (0.92 + 0.10 * vox);
    vec2 moonN = ((MOON - uPan * 0.2) * (1.0 + 0.2 * (uZoom - 1.0))) / uZoom + uPan;   // the moon, in the near layer            // the moon's light on the world

    // ---- sky
    vec3 top = vec3(0.045, 0.065, 0.17), mid = vec3(0.10, 0.14, 0.27), hor = vec3(0.22, 0.29, 0.47);
    vec3 c = mix(hor, mid, ss(-0.05, 0.18, pS.y));
    c = mix(c, top, ss(0.18, 0.55, pS.y));
    c *= mix(1.0, 0.65, night);
    c += vec3(0.18, 0.08, 0.14) * uMoonWarm * ss(0.3, -0.1, pS.y);           // a blush comes into the night
    vec2 g = pS * 70.0;
    vec2 hh = h2(floor(g));
    float st = step(0.965, hh.x) * (1.0 - ss(0.05, 0.22, length(fract(g) - 0.5))) * ss(0.0, 0.15, pS.y);
    c += vec3(0.85, 0.9, 1.0) * st * (0.55 + 0.45 * sin(uT * 2.0 + hh.y * 40.0));
    // the moon: brighter with the voices; its halo rings with the high strings; it warms as the rose opens
    vec3 moonCol = mix(vec3(0.91, 0.93, 0.97), vec3(1.0, 0.86, 0.88), uMoonWarm);
    float dm = length(pS - MOON);
    float mlight = (0.75 + 0.35 * vox) * (1.0 - 0.75 * cloud);
    c += moonCol * 0.40 * mlight * exp(-dm * 4.5) * uMoonA;
    c += vec3(0.60, 0.66, 0.85) * (0.05 + 0.10 * uStrings.x) * (1.0 - cloud) * exp(-pow((dm - 0.24 - 0.01 * uStrings.x) / 0.018, 2.0));
    if (dm < MOONR * 1.02) {
        vec2 mq = (pS - MOON) / MOONR;
        float sph = sqrt(max(1.0 - dot(mq, mq), 0.0));
        vec3 mc = moonCol * (0.80 + 0.20 * fbm(mq * 3.0 + 4.0)) - 0.09 * ss(0.55, 0.75, fbm(mq * 5.0));
        vec2 lon = vec2(mq.x / (sph + 0.3) + uT * 0.02, mq.y / (sph + 0.3));
        float land = ss(0.50, 0.56, fbm(lon * 2.2 + 3.0));
        vec3 ec = mix(vec3(0.20, 0.42, 0.78), vec3(0.35, 0.62, 0.38), land);
        ec = mix(ec, vec3(0.97), 0.7 * ss(0.62, 0.72, fbm(lon * 3.5 + 9.0)));
        mc = mix(mc, ec * (0.6 + 0.5 * sph), uEnd.y);
        c = mix(c, mc * (1.0 - 0.6 * cloud * (1.0 - uEnd.y)), (1.0 - ss(0.98, 1.02, dm / MOONR)) * uMoonA);
    }
    // clouds drifting over the moon in the darkest hour; they part when the words are spoken
    if (cloud > 0.0) {
        float cl = fbm(vec2(pS.x * 2.2 - uT * 0.025, pS.y * 4.0) + 3.0);
        float band = ss(0.05, 0.25, pS.y) * ss(0.55, 0.30, pS.y);
        float m = ss(0.45, 0.70, cl) * band * cloud;
        c = mix(c, vec3(0.08, 0.10, 0.19), m * 0.85);
        c += vec3(0.5, 0.55, 0.7) * m * 0.25 * exp(-dm * 5.0);              // silver edges near the moon
    }
    c += vec3(0.75, 0.78, 0.95) * uNight.z * 0.25 * exp(-dm * 3.0);         // the clouds part

    // ---- far pines, their tips caught by the moon
    {
        float x = pP.x * 22.0;
        float cell = floor(x), fx = fract(x) - 0.5;
        float hgt = 0.05 + 0.06 * h1(vec2(cell, 3.0));
        float base = -0.03 + 0.02 * sin(pP.x * 2.0) + 0.01 * h1(vec2(cell, 7.0));
        float y = (pP.y - base) / hgt;
        float pine = step(abs(fx), 0.42 * (1.0 - y) * (0.8 + 0.2 * sin(y * 40.0))) * step(0.0, y) * step(y, 1.0);
        pine = max(pine, step(pP.y, base + 0.005));
        c = mix(c, vec3(0.06, 0.09, 0.18) * (0.8 + 0.2 * light), pine * 0.94);
        c += vec3(0.6, 0.68, 0.85) * 0.22 * light * pine * step(0.5, fract(y * 5.0)) * ss(0.3, 0.9, y) * step(0.0, fx) * (1.0 - cloud * 0.6);
    }

    // ---- the snowfield
    float gy = groundY(p.x);
    if (p.y < gy) {
        float depth = clamp((gy - p.y) / 0.45, 0.0, 1.0);
        vec2 sp = vec2(p.x / (0.15 + depth), depth * 6.0);
        float drift = fbm(sp * 1.5 + 2.0);
        vec3 lit = vec3(0.70, 0.78, 0.92) * light, shad = vec3(0.22, 0.30, 0.52) * (0.6 + 0.4 * light);
        c = mix(shad, lit, ss(0.35, 0.75, drift) * (0.6 + 0.4 * (1.0 - depth)));
        c *= 0.62 + 0.38 * depth;
        c += vec3(0.20, 0.06, 0.12) * uMoonWarm * 0.6 * (1.0 - depth);
        // glints: more of them while the accompaniment plays fuller
        vec2 gg = p * mix(260.0, 60.0, depth);
        vec2 hg = h2(floor(gg));
        float glint = step(0.955 - 0.035 * acc, hg.x) * (1.0 - ss(0.05, 0.3, length(fract(gg) - 0.5)));
        c += vec3(0.95, 0.97, 1.0) * glint * (0.5 + 0.5 * sin(uT * 3.0 + hg.y * 50.0)) * (0.5 + 0.5 * light);
        // the moonpath, and a soft ripple of moonlight across the snow on each downbeat
        float mp = exp(-abs(p.x - MOON.x * 0.9 - (p.y - gy) * 0.4) * 6.0) * (1.0 - depth);
        c += vec3(0.5, 0.56, 0.72) * 0.22 * mp * (1.0 - cloud);
        float rip = exp(-pow((depth - fract(uT * 0.0) - 0.15 - 0.6 * (1.0 - down)) / 0.05, 2.0)) * down;
        c += vec3(0.6, 0.66, 0.85) * 0.10 * rip * light;
        // the three cold pictures of verse 1, formed in the ice and melting away
        if (uCold.x > 0.0) {   // a frozen torrent
            float ry = -0.20 + 0.03 * sin(p.x * 4.0 + 1.0);
            float d = abs(p.y - ry) - 0.010 * (0.8 + 0.4 * sin(p.x * 30.0 - uT * 4.0));
            c = mix(c, vec3(0.55, 0.65, 0.80), uCold.x * 0.75 * (1.0 - ss(0.0, 0.006, d)) * ss(-0.85, -0.6, p.x) * ss(0.85, 0.6, p.x));
        }
        if (uCold.y > 0.0) {   // a long crack like a blade
            float d = abs(p.y + 0.30 - 0.35 * (p.x - 0.2) + 0.008 * sin(p.x * 60.0)) - 0.0018;
            c = mix(c, vec3(0.10, 0.14, 0.26), uCold.y * 0.9 * (1.0 - ss(0.0, 0.002, d)) * ss(-0.3, 0.0, p.x) * ss(0.85, 0.5, p.x));
        }
        if (uCold.z > 0.0) {   // an empty hollow
            float d = length((p - vec2(0.38, -0.36)) * vec2(1.0, 3.0)) - 0.10;
            c = mix(c, vec3(0.12, 0.16, 0.30), uCold.z * 0.7 * (1.0 - ss(-0.02, 0.02, d)));
        }
        // the long trail of hollows running away to the pines
        if (uTrail > 0.0) {
            for (int i = 0; i < 16; i++) {
                float fi = float(i);
                float k = fi / 15.0;
                vec2 tp = vec2(0.70 - 0.62 * k + 0.05 * sin(k * 9.0) + 0.012 * (mod(fi, 2.0) - 0.5), mix(-0.46, -0.075, pow(k, 0.6)));
                float sz = mix(0.030, 0.006, pow(k, 0.6));
                float d = length((p - tp) * vec2(1.0, 2.6)) - sz;
                c = mix(c, c * 0.55, uTrail * (1.0 - ss(-sz * 0.5, sz * 0.3, d)));
            }
        }
    }
    // the moonbeam from the moon to the seed; violet when Encouragement is spoken
    if (uBeam.x > 0.0) {
        vec2 b = SEED;
        float d = seg(p, moonN, b);
        vec3 bc = mix(vec3(0.70, 0.76, 0.95), vec3(0.62, 0.42, 0.96), uBeam.y);
        c += bc * uBeam.x * (0.10 * exp(-d * 18.0) + 0.06 * exp(-d * 90.0)) * (1.0 - 0.7 * cloud);
        if (uBeam.z > 0.0 && uBeam.z < 1.0) {
            vec2 head = mix(moonN, SEED, uBeam.z);
            c += vec3(0.75, 0.55, 1.0) * 1.2 * exp(-length(p - head) * 70.0);
        }
    }
    // the buried branch of frost buds (verse 2): closed, trembling on the beat; one crystal dances; one bud cracks
    if (uBranch.x > 0.0) {
        float bx0 = 0.12, bx1 = 0.78;
        float by = -0.20 + 0.10 * ss(bx0, bx1, p.x) - 0.05 * pow(abs(p.x - 0.45) * 2.0, 2.0);
        float d = abs(p.y - by) - 0.005 * (1.2 - ss(bx0, bx1, p.x));
        float on = step(bx0, p.x) * step(p.x, bx1);
        c = mix(c, vec3(0.10, 0.13, 0.24), uBranch.x * on * (1.0 - ss(0.0, 0.003, d)));
        for (int i = 0; i < 7; i++) {
            float fi = float(i);
            float x = bx0 + 0.07 + fi * 0.09;
            float yb = -0.20 + 0.10 * ss(bx0, bx1, x) - 0.05 * pow(abs(x - 0.45) * 2.0, 2.0);
            vec2 bp = vec2(x + 0.003 * sin(uT * 7.0 + fi) * beat, yb + 0.022);
            vec2 q = (p - bp) / vec2(0.012, 0.022);
            float bud = length(vec2(q.x, q.y + 0.4 * q.y * q.y * sign(q.y))) - 1.0;
            vec3 budc = vec3(0.72, 0.80, 0.95) * (0.6 + 0.4 * light);
            budc = mix(budc, vec3(0.55, 0.85, 0.55), 0.45 * uBranch.w);     // Inclusiveness: green moonlight touches them
            c = mix(c, budc, uBranch.x * (1.0 - ss(-0.15, 0.1, bud)));
            c += vec3(0.8, 0.9, 1.0) * uBranch.x * 0.25 * exp(-abs(bud) * 8.0);
            if (i == 3) {   // the bud that cracks open a sliver of light on "chance", then closes again
                c += vec3(1.0, 0.92, 0.75) * uBranch.y * 1.4 * exp(-length(p - bp) * 90.0);
                c += vec3(1.0, 0.85, 0.70) * uBranch.y * 0.6 * (1.0 - ss(0.0, 0.002, abs(p.x - bp.x))) * step(abs(p.y - bp.y), 0.018);
            }
        }
        if (uBranch.z > 0.0) {   // one crystal lifts and turns in the moonlight
            float a = uT * 1.4;
            vec2 cp = vec2(0.47 + 0.05 * sin(a), -0.05 + 0.06 * uBranch.z + 0.02 * sin(2.0 * a) + 0.012 * beat);
            vec2 q = p - cp;
            float r = uT * 0.8;
            q = mat2(cos(r), -sin(r), sin(r), cos(r)) * q;
            float k = crystal(q, 0.022);
            c += vec3(0.88, 0.94, 1.0) * uBranch.z * (1.0 - ss(0.0, 0.0025, k));
            c += vec3(0.6, 0.65, 0.95) * uBranch.z * 0.25 * exp(-length(q) * 40.0);
        }
    }
    // the seed under the snow: a violet-gold heart of light; its heartbeat is the beat; the low strings deepen it
    if (uSeed.x > 0.0 || uSeed.y > 0.0) {
        float d = length((p - SEED) * vec2(1.0, 1.4));
        float hb = 0.75 + 0.35 * beat + 0.25 * uStrings.y;
        c += vec3(0.62, 0.42, 0.96) * uSeed.x * 0.50 * hb * exp(-d * 9.0);
        c += vec3(1.0, 0.86, 0.95) * uSeed.x * 0.85 * hb * exp(-d * 60.0);
        c += vec3(1.0, 0.90, 0.95) * uSeed.y * (0.9 * exp(-d * 12.0) + 0.6 * exp(-abs(d - 0.5 * (1.0 - uSeed.y)) * 35.0));
    }
    // the golden-angle spiral: crystals gather round the seed; on "rose" they open as petals
    float spiral = uRose.x, stem = uRose.y, bloom = uRose.z;
    vec3 cBefore = c;
    if (spiral > 0.0) {
        vec2 rc = mix(SEED, ROSE, stem);
        if (stem > 0.0) {
            float top = mix(SEED.y, ROSE.y, stem);
            float sx = abs(p.x - SEED.x - 0.01 * sin((p.y - SEED.y) * 12.0));
            float on = step(SEED.y, p.y) * step(p.y, top);
            c += vec3(0.55, 0.85, 0.65) * on * (exp(-sx * 400.0) * 0.6 + exp(-sx * 60.0) * 0.12);
        }
        float breathe = 1.0 + 0.03 * down;
        for (int j = 0; j < 70; j++) {
            float fi = float(69 - j);
            float a = fi * GA + uT * (0.15 + 0.35 * spiral * (1.0 - bloom));
            float rr = mix(0.021, 0.023, bloom) * sqrt(fi + 0.6) * (0.3 + 0.7 * spiral) * breathe;
            vec2 cp = rc + vec2(cos(a), sin(a) * 0.80) * rr;
            vec2 d = p - cp;
            if (bloom > 0.0) {
                vec2 dir = normalize(cp - rc + 1e-5);
                vec2 q = vec2(dot(d, dir), dot(d, vec2(-dir.y, dir.x)));
                float inner = fi / 69.0;
                float len = (0.016 + 0.042 * pow(inner, 0.8)) * (0.4 + 0.6 * bloom);
                float wid = len * mix(0.55, 0.9, inner);
                q.x += len * 0.35;
                float e = length(q / vec2(len, wid)) - 1.0;
                vec3 pc = mix(vec3(0.55, 0.10, 0.22), vec3(0.98, 0.82, 0.88), pow(inner, 0.8));
                float cup = 0.55 + 0.45 * ss(-1.0, 0.6, q.x / len);
                float m = (1.0 - ss(-0.12, 0.04, e)) * bloom;
                c = mix(c, pc * cup * (0.85 + 0.25 * vox), m * 0.92);
                c += vec3(1.0, 0.92, 0.96) * m * 0.30 * exp(-abs(e) * 14.0) * inner;
            }
            float k = crystal(d, 0.005 + 0.0009 * sqrt(fi));
            float ca = (1.0 - bloom) * spiral;
            c += vec3(0.85, 0.92, 1.0) * ca * (1.0 - ss(0.0, 0.0025, k)) * 0.9;
            c += vec3(0.6, 0.55, 0.95) * ca * 0.10 * exp(-length(d) * 120.0);
        }
        // the rose's heart: filled with warm light (no gap)
        c += vec3(1.0, 0.80, 0.86) * bloom * 0.28 * exp(-length((p - rc) * vec2(1.0, 1.25)) * 45.0);
        c += vec3(1.0, 0.85, 0.92) * bloom * 0.10 * exp(-length((p - rc) * vec2(1.0, 1.2)) * 6.0);
        c += vec3(1.0, 0.92, 0.96) * uRose.w * 0.6 * exp(-abs(length(p - rc) - 0.05 - 0.6 * (1.0 - uRose.w)) * 25.0);
    }
    c = mix(cBefore, c, uRoseA);                       // the rose gives its light to the Earth and fades
    // the rose's light rising to the moon
    if (uEnd.x > 0.0 && uEnd.x < 1.0) {
        vec2 pos = mix(ROSE, moonN, uEnd.x);
        c += vec3(1.0, 0.88, 0.95) * 0.9 * exp(-length(p - pos) * 70.0);
    }
    // in front: large crystals out of focus, and falling snow in three depths pushed by the gusts
    for (int i = 0; i < 6; i++) {
        float fi = float(i);
        vec2 cp = vec2(-0.85 + 1.7 * h1(vec2(fi, 2.0)), -0.45 + 0.9 * h1(vec2(fi, 5.0)));
        cp.x += 0.02 * sin(uT * 0.1 + fi);
        float k = crystal(pN - cp, 0.06 + 0.04 * h1(vec2(fi, 9.0)));
        c += vec3(0.75, 0.82, 1.0) * 0.07 * light * (1.0 - ss(-0.02, 0.03, k));
    }
    if (uSnow > 0.0) {
        for (int l = 0; l < 3; l++) {
            float fl = float(l);
            vec2 base = (l == 0) ? pS : ((l == 1) ? p : pN);
            vec2 q = base * (16.0 - 5.0 * fl) + vec2(uWind.x * (0.8 + 0.5 * fl) + 0.3 * sin(uT * 0.3 + fl), uT * (0.45 + 0.2 * fl));
            vec2 hq = h2(floor(q));
            float r = (0.05 + 0.04 * hq.y) * (1.0 - 0.15 * fl);
            float f = (1.0 - ss(r * 0.4, r, length(fract(q) - 0.3 - 0.4 * hq))) * step(0.55, hq.x);
            c += vec3(0.85, 0.9, 1.0) * f * uSnow * (0.50 - 0.12 * fl) * (0.6 + 0.4 * light) * (1.0 + 0.5 * uWind.y);
        }
    }
    // under the title card the world is a dim moonlit night (as in the design); it comes up to full as the
    // card's sparkles fall as the first snow
    c *= mix(0.55, 1.0, uWorld);
    // ---- the expression words, luminous in their exact colour
    vec2 auv = (s - uPh.zw) / vec2(1.36, 0.68) + 0.5;
    if (uPh.y > 0.0 && auv.x > 0.0 && auv.x < 1.0 && auv.y > 0.0 && auv.y < 1.0) {
        vec4 tx = texture(uPhrase, auv);
        float front = mix(-0.08, 1.08, uPh.x);
        float rev = ss(0.0, 0.08, front - auv.x);
        c = mix(c, c * 0.55, 0.5 * tx.g * rev * uPh.y);                 // a soft shadow so the words read
        c += uInk * 0.35 * tx.g * rev * uPh.y;                            // their glow
        c = mix(c, uInk * 1.15 + 0.10, tx.r * rev * uPh.y);
    }
    float v = length((vUV - 0.5) * vec2(1.0, 0.8));
    c *= mix(1.0, 0.72, ss(0.40, 0.85, v));
    c = c / (1.0 + 0.15 * c);
    fragColor = vec4(pow(clamp(c, 0.0, 1.0), vec3(0.95)), 1.0);
}
"""


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def text_layer(lines, w, h):
    """Centred lines: R the letters, G a soft blur round them. lines: [(text, font, size, tracking, gap)]."""
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    fonts = [ImageFont.truetype(os.path.join(FONTS, f), s) for _, f, s, _, _ in lines]
    total = sum(s * 1.05 + g for (_, _, s, _, g) in lines)
    y = (h - total) / 2
    for (txt, _, s, tr, gap), ft in zip(lines, fonts):
        y += gap
        width = d.textlength(txt, font=ft) + tr * (len(txt) - 1)
        x = (w - width) / 2
        if tr:
            for ch in txt:
                d.text((x, y), ch, font=ft, fill=255)
                x += d.textlength(ch, font=ft) + tr
        else:
            d.text((x, y), txt, font=ft, fill=255)
        y += s * 1.05
    a = np.asarray(img, np.float32) / 255.0
    b = np.asarray(img.filter(ImageFilter.GaussianBlur(9.0)), np.float32) / 255.0
    return (np.stack([a, np.clip(b * 2.2, 0, 1), np.zeros_like(a), np.ones_like(a)], -1) * 255).astype(np.uint8)


class Bookends:
    """The shared bookends (engine/concert_bookends.py via engine/songs/s02_moon_bookends.py), drawn by the
    engine over black and added as light over the Moon Rose frame (screen blend). Only rendered while a bookend
    is on screen: the title card, the corner windows and the ending."""
    WINDOWS = ([(0.0, 11.2)] + [(a - 0.2, b + PLAN.CORNER_FADE) for a, b in PLAN.CORNER] + [(203.3, 1e9)])

    def __init__(self, w, h):
        os.environ["SONG"] = "s02_moon_bookends"
        sys.path.insert(0, os.path.join(ROOT, "engine"))
        import render as ER
        self.R = ER.Renderer(w, h)
        self.w, self.h = w, h

    def active(self, t):
        return any(a <= t <= b for a, b in self.WINDOWS)

    def layer(self, t):
        self.R.ctx.__enter__()                                       # its own graphics context
        buf = self.R.out.frame(t, int(round(t * FPS)))
        a = np.frombuffer(buf, np.uint8).reshape(self.h, self.w, 3).astype(np.float32)
        a = np.clip((a - 6.0) * (255.0 / 249.0), 0.0, 255.0)       # the engine's faint black level to true black
        return a[::-1]                                               # to the bottom-up order of our frame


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
        if "uCol" in self.prog:
            self.prog["uCol"].write(np.array([rgb(c) for c in CAMPAIGN], "f4").tobytes())
        self.t_phrase = {}
        for label, lines, *_ in PLAN.WORDS:
            spec = [(label.upper(), "jost-latin-500-normal.ttf", 64, 14, 0)]
            spec += [(ln, "cormorant-garamond-latin-600-italic.ttf", 140, 0, (40 if i == 0 else 0))
                     for i, ln in enumerate(lines)]
            arr = text_layer(spec, 3200, 1600)
            t = ctx.texture((arr.shape[1], arr.shape[0]), 4, np.ascontiguousarray(arr[::-1]).tobytes())
            t.build_mipmaps()
            t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
            self.t_phrase[label] = t
        self.prog["uPhrase"].value = 0
        self.fbo = ctx.simple_framebuffer((w, h), components=3)
        self.bk = Bookends(w, h) if bookends else None

    def _set(self, name, v):
        if name not in self.prog:
            return
        if isinstance(v, tuple):
            self.prog[name].value = tuple(float(x) for x in v)
        else:
            self.prog[name].value = float(v)

    def frame(self, t):
        self.ctx.__enter__()                                         # our graphics context, before any setting
        u = PLAN.state(t)
        ph = u.pop("phrase")
        for k, v in u.items():
            self._set(k, v)
        self._set("uT", t)
        if ph is None:
            self._set("uPh", (0.0, 0.0, 0.0, 0.0))
        else:
            label, rev, amt, cx, cy, col = ph
            self.t_phrase[label].use(0)
            self._set("uPh", (rev, amt, cx, cy))
            self._set("uInk", rgb(col))
        self.ctx.__enter__()                                         # back to our own graphics context
        self.fbo.use()
        self.vao.render(self.mg.TRIANGLE_STRIP)
        out = self.fbo.read(components=3)
        if self.bk is not None and self.bk.active(t):
            base = np.frombuffer(out, np.uint8).reshape(self.h, self.w, 3).astype(np.float32)
            ov = self.bk.layer(t)
            out = (255.0 - (255.0 - base) * (255.0 - ov) / 255.0).clip(0, 255).astype(np.uint8).tobytes()
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int, default=None)
    ap.add_argument("--out", default="")
    ap.add_argument("--res", default="1080p", choices=sorted(RES))
    ap.add_argument("--crf", default="16")
    a = ap.parse_args()
    w, h = RES[a.res]
    P = Painter(w, h)
    if a.stills:
        os.makedirs(a.outdir, exist_ok=True)
        for s in a.stills.split(","):
            t0 = time.time()
            Image.frombytes("RGB", (w, h), P.frame(float(s))).transpose(Image.FLIP_TOP_BOTTOM).save(
                os.path.join(a.outdir, f"t{float(s):06.2f}.png"))
            print(f"still {float(s):6.2f}s  {time.time() - t0:.2f}s", flush=True)
        return
    f0, f1 = a.range
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS),
           "-i", "-", "-vf", "vflip,scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium",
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
