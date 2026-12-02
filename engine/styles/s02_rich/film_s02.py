"""Song 02, The Rose: the rich full-song film in the approved watercolour look (December 2026, version 2).

The style test's paper, washes, glazes and hand-inked words (s02_watercolor_rose.py), grown into a painted
world with depth and a story, moved frame by frame by the measured music (music_react_s02.py, plan_s02.py):

  far      a sky wash that turns through winter, the longest night (stars), and a pearl and blush dawn with
           rays; Mother's two open hands of golden light in the dawn; the high strings run as long ribbons of
           colour across it; every accompaniment note touches the sky with a small bloom
  middle   far and near hills (each moving at its own rate: parallax), the cold pictures of verse 1
  near     the snow bank and, under it, the earth with the seed: its heartbeat on the beat, rings on the low
           strings and downbeats, roots of light; the people of light on the snow; the rose growing from the seed
  front    three depths of snow pushed by gusts on percussion hits, petals, motes of gold on each sung word,
           drops of paint on each downbeat, frost from the edges of the page
  words    the title, the four expressions in their campaign wording and colours, the concert's name

One GLSL fragment shader over paper and noise textures made once; every frame is a pure function of time.
From the repository root:

    python engine/styles/s02_rich/film_s02.py --stills 10,60,120 --outdir out/stills --res 1080p
    python engine/styles/s02_rich/film_s02.py --range 0 600 --out out/part.mp4 --res 1080p
"""
import argparse
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import s02_watercolor_rose as WR  # noqa: E402  (paper, noise, fonts and the style test's wash functions)
import plan_s02 as PLAN  # noqa: E402

FPS = 60
TOTAL = PLAN.TOTAL
NFRAMES = int(round(TOTAL * FPS))
RES = {"1080p": (1920, 1080), "4k": (3840, 2160), "540p": (960, 540)}

# the style test's shared functions (noise, wash, glaze, heart, segment, leaf, ink)
PRELUDE = WR.FS.split("void main(){")[0].replace(
    "uniform sampler2D uNoise, uPaper, uTitle, uPhrase;",
    "uniform sampler2D uNoise, uPaper, uTitle, uPhrase, uCard;").replace(
    "uniform float uT, uAspect;", "").replace(
    "void ink(inout vec3 c, sampler2D tex, vec2 uv, vec3 pig, float t0, float t1, float amount, vec2 p){",
    "void ink_t(inout vec3 c, sampler2D tex, vec2 uv, vec3 pig, float t0, float t1, float amount, vec2 p){")

FS = PRELUDE.replace("#version 330", "#version 330\nuniform float uT, uAspect;") + r"""
uniform float uWinter, uNight, uWarm, uDawn, uFrost, uSnow, uBeat, uDown, uVox, uHi, uLo, uLoud, uKeys, uZoom;
uniform float uStem, uLeaf1, uLeaf2, uSpiral, uWreath, uRingP[5], uRingO[5], uHeartG[9];
uniform vec2 uPan, uWind, uHands, uRays, uSpark, uFlash;
uniform vec3 uCold, uInkP;
uniform vec4 uStar, uSeed, uLantern, uHeld, uBeam, uPh, uOpen, uEnd;
uniform vec2 uCorner;
uniform float uScene;
uniform vec4 uShoot[4], uLights[9];
uniform sampler2D uLogoS, uCornerTxt, uEmH, uEmRing, uEmGlobe, uEmGrid, uEmBr;
uniform vec4 uLogoBox, uTxtBox, uEmBox;
uniform float uShade;
uniform vec4 uRipple[4], uDrops[10], uPlinks[14], uMotes[16], uPetals[24];
uniform vec3 uDropCol[10], uPlinkCol[14];
uniform vec4 uFigA[6], uFigB[6], uFigC[6];
uniform vec3 uFigCol[6], uFigWarm[6];

const vec2 SEED = vec2(-0.42, -0.385);
const vec2 ROSE = vec2(-0.42, 0.075);

void ink(inout vec3 c, sampler2D tex, vec2 uv, vec3 pig, float reveal, float amount, vec2 p){
    if (amount <= 0.0 || reveal <= 0.0 || uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) return;
    vec2 wob = (vec2(N(p * 3.0 + 0.2).g, N(p * 3.0 + 0.6).b) - 0.5) * 0.0016;
    vec4 s = texture(tex, uv + wob);
    float front = mix(-0.08, 1.08, reveal);
    float rev = ss(0.0, 0.06, front - uv.x + (N(p * 2.0).r - 0.5) * 0.06);
    float a = s.r * rev;
    float pool = clamp(s.r - s.g * 0.85, 0.0, 1.0);
    float dens = a * (0.80 + 0.20 * fbm(p * 5.0)) + 0.35 * pool * rev;
    glaze(c, pig, dens * amount * (0.92 + 0.16 * TOOTH));
    float bleed = s.g * rev * (1.0 - ss(0.6, 1.0, reveal));
    glaze(c, mix(vec3(1.0), pig, 0.5), 0.14 * bleed * amount);
}
// lift: take colour off the page back toward bare paper (a wet brush, or masking fluid)
void lift(inout vec3 c, vec3 paperc, float k){ c = mix(c, paperc, clamp(k, 0.0, 1.0)); }
float h11(float n){ return fract(sin(n * 127.1) * 43758.5453); }
vec2 h22(vec2 p){ return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
float groundY(float x){ return -0.265 + 0.018 * sin(2.1 * x + 0.6) + 0.010 * sin(5.3 * x + 1.7); }
float sdCaps(vec2 p, vec2 a, vec2 b, float r){ return sdSeg(p, a, b) - r; }
float sdEll(vec2 p, vec2 c, vec2 r){ vec2 q = (p - c) / r; return (length(q) - 1.0) * min(r.x, r.y); }

// a person of light in a long robe and head covering, faceless; q in figure units (feet at 0, up = +y,
// forward = +x). crouch 0..1 (standing to kneeling), lean forward, armA = back arm, armB = forward arm
float figure(vec2 q, float crouch, float lean, float armA, float armB, float phase, out float headD){
    float h = 1.0 - 0.38 * crouch;
    float sh = 0.74 * h;
    q.x -= lean * max(q.y, 0.0);
    float hemW = 0.155 + 0.10 * crouch + 0.012 * sin(phase);
    float y01 = clamp(q.y / sh, 0.0, 1.0);
    float hw = mix(hemW, 0.072, pow(y01, 0.85)) + 0.006 * sin(q.y * 30.0 + phase);
    float robe = max(abs(q.x - 0.01 * sin(phase) * (1.0 - y01)) - hw, max(-q.y, q.y - sh));
    robe = min(robe, length(q - vec2(0.0, sh - 0.035)) - 0.078);
    vec2 hc = vec2(0.012, sh + 0.115);
    float head = length(q - hc) - 0.062;
    float veil = sdEll(q, vec2(-0.012, sh + 0.085), vec2(0.082, 0.118));
    headD = min(head, veil);
    vec2 s0 = vec2(-0.02, sh - 0.03), s1 = vec2(0.06, sh - 0.02);
    vec2 e0 = s0 + 0.34 * vec2(sin(armA), -cos(armA));
    vec2 e1 = s1 + 0.34 * vec2(sin(armB), -cos(armB));
    float arms = min(sdCaps(q, s0, e0, 0.026), sdCaps(q, s1, e1, 0.026));
    arms = min(arms, min(length(q - e0) - 0.034, length(q - e1) - 0.034));
    return min(min(robe, headD), arms);
}

// Mother's open hand of light, palm toward the earth, fingers up and spread; c = centre of the palm
float sdHand(vec2 p, vec2 c, float s, float mirror, float open_){
    vec2 q = (p - c) / s;
    q.x *= mirror;
    float d = sdEll(q, vec2(0.0, -0.05), vec2(0.30, 0.34));                 // the palm
    d = min(d, sdCaps(q, vec2(-0.05, -0.30), vec2(0.0, -0.75), 0.17));       // the wrist, fading below
    float spread = mix(0.6, 1.0, open_);
    for (int i = 0; i < 4; i++) {
        float fi = float(i);
        float ang = radians((-21.0 + 13.0 * fi) * spread);
        vec2 base = vec2(-0.21 + 0.135 * fi, 0.22);
        float L = (i == 1) ? 0.60 : ((i == 2) ? 0.56 : ((i == 0) ? 0.46 : 0.50));
        vec2 tip = base + L * vec2(sin(ang), cos(ang));
        d = min(d, sdCaps(q, base, tip, 0.052 - 0.004 * fi));
    }
    vec2 tb = vec2(0.24, -0.10);
    float ta = radians(mix(60.0, 28.0, open_));
    d = min(d, sdCaps(q, tb, tb + 0.40 * vec2(cos(ta), sin(ta)), 0.060));
    return d * s;
}

float snowLayer(vec2 p, float sc, float fall, float sway, float seed, float rad0){
    vec2 q = p * sc + vec2(uWind.x * (0.6 + 0.2 * seed) + sway * sin(uT * 0.3 + seed), uT * fall);
    vec2 cell = floor(q), f = fract(q);
    vec4 h = N(cell * 0.0137 + seed * 0.31);
    vec2 c0 = vec2(0.2 + 0.6 * h.r, 0.2 + 0.6 * h.g);
    float rad = rad0 * (0.6 + 0.8 * h.b);
    return (1.0 - ss(rad * 0.45, rad, length(f - c0))) * step(0.40, h.a);
}

void main(){
    vec2 uv = vUV;
    vec4 pap = texture(uPaper, uv);
    TOOTH = pap.a;
    vec3 paperc = pap.rgb;
    vec3 c = paperc;
    vec2 s0 = (uv - 0.5) * vec2(uAspect, 1.0);
    // depth layers: each moves with the camera at its own rate (parallax) and the push in grows nearer
    vec2 pF = s0 / (1.0 + 0.3 * (uZoom - 1.0)) + uPan * 0.25;     // far: sky, far hills
    vec2 pM = s0 / (1.0 + 0.6 * (uZoom - 1.0)) + uPan * 0.55;     // middle hills
    vec2 p  = s0 / uZoom + uPan;                                   // the near world: snow bank, people, rose
    vec2 pN = s0 / (1.0 + 1.6 * (uZoom - 1.0)) + uPan * 1.6;      // front snow and petals
    float live = 0.004 * uT;
    // how far the rose reaches (far things are left unpainted behind it, as a painter would)
    float roseR = 0.0;
    for (int k = 0; k < 5; k++) roseR = max(roseR, 0.27 * (0.20 + 0.20 * float(k)) * (0.45 + 0.55 * uRingO[k]) * 1.15 * uRingP[k]);
    float roseFree = ss(roseR * 0.9, roseR * 1.15 + 0.01, length((p - ROSE) * vec2(1.0, 1.22)));

    // ================================================================ the opening night page
    if (uOpen.x > 0.0) {
        vec3 nav = mix(vec3(0.05, 0.07, 0.24), vec3(0.34, 0.20, 0.50), ss(0.25, -0.50, s0.y));
        float wn = 0.75 + 0.25 * fbm(s0 * 1.2 + 7.0) + 0.10 * (N(s0 * 6.0).a - 0.5);
        glaze(c, nav, uOpen.x * 0.92);
        glaze(c, nav, uOpen.x * wn * 0.55);
        vec2 g = s0 * 30.0;
        vec2 hh = h22(floor(g));
        float st = step(0.82, hh.x);
        float r = 0.05 + 0.12 * hh.y;
        float tw = 0.6 + 0.4 * sin(uT * (1.5 + 3.0 * hh.y) + hh.x * 40.0);
        lift(c, vec3(1.0, 0.99, 0.95), uOpen.x * st * tw * (1.0 - ss(r * 0.3, r, length(fract(g) - 0.5))));
    }

    // ================================================================ sky
    float skyY = ss(-0.05, 0.50, pF.y);
    vec3 winterSky = vec3(0.80, 0.85, 0.96);
    vec3 nightSky = vec3(0.14, 0.17, 0.40);
    vec3 dawnSky = mix(vec3(1.0, 0.80, 0.74), vec3(0.86, 0.84, 1.0), ss(0.05, 0.45, pF.y));
    vec3 sky = mix(winterSky, nightSky, uNight);
    sky = mix(sky, dawnSky, uDawn);
    float wSky = wash(-0.12 - 0.35 * skyY + 0.10 * (fbm(pF * 0.7 + 11.0) - 0.5), pF + live, 13.0, 0.06);
    glaze(c, sky, (0.42 + 0.50 * uNight) * wSky * (0.35 + 0.65 * skyY) * max(uWinter, max(uNight, uDawn) * 0.9));
    glaze(c, nightSky, 0.55 * uNight * ss(-0.10, 0.35, pF.y) * (0.85 + 0.15 * fbm(pF * 1.3 + 2.0)));
    // warm washes of the turning season, breathing a little with the voices
    float wA = wash(length((pF - vec2(0.62, 0.40)) * vec2(0.75, 1.0)) - 0.10 - 0.40 * uWarm * (0.92 + 0.10 * uVox)
                    + 0.10 * fbm(pF * 0.9 + 3.0), pF + live, 3.1, 0.05);
    glaze(c, mix(vec3(1.0), uLav, 0.6), 0.36 * uWarm * wA * (1.0 - 0.6 * uNight));
    float wB = wash(length((pF - vec2(0.70, -0.30)) * vec2(0.7, 1.0)) - 0.10 - 0.40 * uWarm
                    + 0.10 * fbm(pF * 0.8 + 9.0), pF - live, 5.3, 0.05);
    glaze(c, mix(vec3(1.0), uGold, 0.5), 0.36 * uWarm * wB * (1.0 - 0.6 * uNight));
    float wD = wash(length((pF - vec2(-0.80, 0.40)) * vec2(0.8, 1.0)) - 0.08 - 0.32 * uWarm
                    + 0.10 * fbm(pF * 0.8 + 5.0), pF, 9.1, 0.05);
    glaze(c, mix(vec3(1.0), uPinkB, 0.45), 0.30 * uWarm * wD * (1.0 - 0.6 * uNight));
    // ribbons of the high strings: long streaks of pale colour drawn across the sky while they play
    for (int i = 0; i < 3; i++) {
        float fi = float(i);
        float yy = 0.16 + 0.10 * fi + 0.035 * sin(pF.x * (2.2 + fi) + uT * 0.12 + fi * 2.0);
        float d = abs(pF.y - yy) - (0.010 + 0.016 * uHi) * (0.6 + 0.4 * fbm(vec2(pF.x * 3.0 - uT * 0.05, fi)));
        float along = ss(-0.9, 0.9, sin(pF.x * 1.3 - uT * (0.10 + 0.03 * fi) + fi * 1.7));
        vec3 rc = mix(vec3(0.78, 0.80, 0.96), mix(uLav, uPinkB, fi * 0.5), uWarm);
        glaze(c, mix(vec3(1.0), rc, 0.7), 0.45 * uHi * along * wash(d, pF + fi, 50.0 + fi, 0.012));
    }
    // the longest night: stars lifted out of the indigo; a different few flare on each high-string hit
    if (uNight > 0.02) {
        vec2 g = pF * 26.0;
        vec2 cell = floor(g), f = fract(g);
        vec2 hh = h22(cell);
        float st = step(0.86, hh.x) * step(0.02, pF.y);
        float tw = 0.55 + 0.45 * sin(uT * (1.0 + 2.0 * hh.y) + hh.x * 30.0);
        float flare = uSpark.x * step(0.55, fract(hh.y * 7.0 + uSpark.y * 0.618));
        float r = 0.08 + 0.12 * hh.y + 0.14 * flare;
        float dot_ = 1.0 - ss(r * 0.3, r, length(f - 0.5));
        lift(c, vec3(1.0, 0.99, 0.95), uNight * st * dot_ * (tw + 1.2 * flare));
    }
    // dawn rays from behind the far hills, pulsing on the downbeats
    if (uRays.x > 0.0) {
        vec2 o = vec2(0.22, 0.03);
        vec2 d = pF - o;
        float ang = atan(d.y, d.x);
        float ray = pow(abs(sin(ang * 9.0 + 0.4 * sin(uT * 0.2))), 6.0) * step(0.0, d.y);
        float fall = exp(-length(d) * 1.6);
        glaze(c, mix(vec3(1.0), vec3(1.0, 0.86, 0.62), 0.7), (0.30 + 0.25 * uRays.y) * uRays.x * ray * fall);
        lift(c, vec3(1.0, 0.98, 0.93), 0.30 * uRays.x * exp(-length(d * vec2(1.0, 1.6)) * 5.0));
    }
    // Mother's hands of golden light in the dawn clouds, opening and warming the land
    if (uHands.x > 0.0) {
        float op = uHands.x;
        float hL = sdHand(pF, vec2(-0.64, 0.24 + 0.02 * op), 0.20, -1.0, op);
        float hR = sdHand(pF, vec2(-0.20, 0.24 + 0.02 * op), 0.20, 1.0, op);
        float hd = min(hL, hR);
        vec3 gold = vec3(1.0, 0.80, 0.42);
        glaze(c, mix(vec3(1.0), gold, 0.85), 0.85 * op * uHands.y * wash(hd, pF, 70.0, 0.004) * ss(0.02, 0.12, pF.y));
        lift(c, vec3(1.0, 0.98, 0.90), 0.35 * op * exp(-max(hd, 0.0) * 20.0) * (1.0 - ss(-0.02, 0.0, hd) * 0.3));
        glaze(c, mix(vec3(1.0), gold, 0.4), 0.22 * op * exp(-max(hd, 0.0) * 9.0));
        // the warmth pouring down from the hands onto the seed
        float beam = abs(pF.x - SEED.x + 0.03 * sin(pF.y * 6.0 + uT * 0.5)) - 0.10 - 0.25 * ss(0.2, -0.3, pF.y);
        lift(c, vec3(1.0, 0.98, 0.90), 0.22 * op * (1.0 - ss(-0.05, 0.05, beam)) * ss(0.30, 0.10, pF.y) * (0.8 + 0.2 * uHands.y));
    }
    // the warm star on the far hills, then falling to be planted, then rising again from the rose
    if (uStar.w > 0.0) {
        float d = length(pF - uStar.xy);
        glaze(c, mix(vec3(1.0), vec3(1.0, 0.78, 0.40), 0.7), uStar.w * (0.55 * uStar.z) * exp(-d * 9.0));
        glaze(c, vec3(0.98, 0.70, 0.30), uStar.w * wash(d - 0.015 * (0.8 + 0.4 * uStar.z), pF, 61.0, 0.004));
        lift(c, vec3(1.0, 0.97, 0.85), uStar.w * 0.6 * (1.0 - ss(0.0, 0.006, d)));
    }
    // accompaniment notes: a small bloom of colour for each note, along a line across the sky
    for (int i = 0; i < 14; i++) {
        vec4 n = uPlinks[i];
        if (n.z < 0.0) continue;
        float grow = (0.004 + 0.016 * n.w) * (0.4 + 0.6 * ss(0.0, 0.5, n.z));
        float fade = 1.0 - ss(1.5, 6.0, n.z);
        glaze(c, mix(vec3(1.0), uPlinkCol[i], 0.7), 0.65 * fade * wash(length(pF - n.xy) - grow, pF, 80.0 + n.x * 5.0 + n.y * 3.0, 0.003));
        float dn = length(pF - n.xy);
        lift(c, vec3(1.0, 0.99, 0.96), 0.85 * exp(-n.z / 0.10) * exp(-dn / 0.010));                     // the strike
        glaze(c, mix(vec3(1.0), uPlinkCol[i], 0.8), 0.5 * exp(-n.z / 0.25) * exp(-pow((dn - 0.012 - 0.06 * n.z) / 0.004, 2.0)));
    }

    // ================================================================ far and middle hills
    float far = pF.y - (0.035 + 0.030 * sin(pF.x * 2.3 + 0.5) + 0.020 * fbm(vec2(pF.x * 1.5, 3.0)));
    vec3 farCol = mix(mix(vec3(0.70, 0.76, 0.90), vec3(0.34, 0.36, 0.62), uNight), vec3(0.86, 0.74, 0.86), uDawn);
    glaze(c, farCol, 0.55 * wash(far, pF, 21.0, 0.01));
    float mid = pM.y - (-0.07 + 0.045 * sin(pM.x * 3.1 + 2.0) + 0.025 * fbm(vec2(pM.x * 2.0, 7.0)));
    vec3 midCol = mix(mix(vec3(0.62, 0.68, 0.86), vec3(0.26, 0.28, 0.52), uNight), mix(vec3(0.60, 0.78, 0.55), vec3(0.80, 0.66, 0.78), 0.3), uDawn);
    glaze(c, midCol, 0.60 * wash(mid, pM, 23.0, 0.01));
    lift(c, paperc, 0.55 * uWinter * (1.0 - uDawn) * (1.0 - uOpen.x) * (1.0 - ss(0.0, 0.004, mid)) * ss(-0.018, -0.008, mid));   // snow on the crest

    // a far row of birches and firs on the middle hills (their own depth), snow on their branches in winter
    {
        float cell = floor(pM.x * 9.0);
        float fx = fract(pM.x * 9.0);
        float hh = h11(cell + 3.0);
        if (hh > 0.35) {
            float bx = (cell + 0.3 + 0.4 * h11(cell + 7.0)) / 9.0;
            float base = -0.07 + 0.045 * sin(bx * 3.1 + 2.0) + 0.025 * fbm(vec2(bx * 2.0, 7.0)) - 0.01;
            float ht = 0.07 + 0.08 * h11(cell + 11.0);
            float yy = (pM.y - base) / ht;
            float sway = 0.004 * sin(uT * 0.8 + cell) * yy * (1.0 + uHi);
            float d;
            if (h11(cell + 5.0) > 0.5) {         // a fir: a narrow triangle
                d = max(abs(pM.x - bx - sway) - 0.022 * (1.0 - yy) * (0.8 + 0.2 * sin(yy * 30.0)), max(-yy, yy - 1.0) * ht);
            } else {                             // a birch: a thin trunk with a few twigs
                d = max(abs(pM.x - bx - sway) - 0.0025, max(-yy, yy - 1.0) * ht);
                d = min(d, max(abs(pM.x - bx - sway - (yy - 0.6) * 0.06 * sign(sin(yy * 20.0))) - 0.0015, max(0.5 - yy, yy - 0.95) * ht));
            }
            vec3 tc = mix(mix(vec3(0.50, 0.56, 0.74), vec3(0.20, 0.22, 0.44), uNight), vec3(0.42, 0.62, 0.45), uDawn);
            glaze(c, tc, 0.70 * roseFree * wash(d, pM, 25.0 + cell, 0.003));
            lift(c, paperc, 0.5 * uWinter * (1.0 - ss(-0.003, 0.0, d)) * step(0.5, fract(yy * 6.0)) * step(0.2, yy));
        }
    }

    // the three cold pictures of verse 1 (steel greys, no warmth)
    if (uCold.x > 0.0) {                       // a cold river that sweeps everything away
        float ry = -0.115 + 0.03 * sin(pM.x * 3.4 + 1.0) + 0.012 * sin(pM.x * 9.0);
        float d = abs(pM.y - ry) - 0.022 * (0.7 + 0.5 * ss(-0.9, 0.9, pM.x));
        float flow = 0.6 + 0.4 * sin(pM.x * 40.0 - uT * 3.0 + 6.0 * fbm(pM * 2.0));
        glaze(c, vec3(0.56, 0.64, 0.78), 0.75 * uCold.x * flow * wash(d, pM, 31.0, 0.006));
    }
    if (uCold.y > 0.0) {                       // a briar of thorns, sharp as a blade
        float d = 1.0;
        for (int i = 0; i < 4; i++) {
            float fi = float(i);
            float x0 = 0.32 + 0.13 * fi;
            float hgt = 0.24 + 0.06 * sin(fi * 2.1);
            float yy = clamp((p.y - groundY(x0)) / hgt, 0.0, 1.0);
            float cx = x0 + 0.05 * sin(yy * 3.0 + fi) * yy;
            float stem = abs(p.x - cx) - 0.004;
            stem = max(stem, max(groundY(x0) - p.y, p.y - groundY(x0) - hgt * uCold.y));
            float th = fract(yy * 7.0 + fi * 0.3);
            float thorn = max(abs(p.x - cx) - 0.016 * (1.0 - th) * step(0.1, yy), max(groundY(x0) - p.y, p.y - groundY(x0) - hgt * uCold.y));
            d = min(d, min(stem, thorn));
        }
        glaze(c, vec3(0.45, 0.48, 0.58), 0.85 * uCold.y * wash(d, p, 33.0, 0.003));
    }
    if (uCold.z > 0.0) {                       // a hungry bare tree, reaching for what it cannot hold
        vec2 b = vec2(0.70, groundY(0.70));
        float g = uCold.z;
        float d = sdCaps(p, b, b + vec2(-0.01, 0.30 * g), 0.010);
        d = min(d, sdCaps(p, b + vec2(-0.01, 0.17 * g), b + vec2(-0.12, 0.30) * g, 0.006));
        d = min(d, sdCaps(p, b + vec2(-0.01, 0.22 * g), b + vec2(0.11, 0.36) * g, 0.006));
        d = min(d, sdCaps(p, b + vec2(-0.08, 0.26) * g, b + vec2(-0.17, 0.34) * g, 0.003));
        d = min(d, sdCaps(p, b + vec2(0.07, 0.31) * g, b + vec2(0.16, 0.30) * g, 0.003));
        d = min(d, sdCaps(p, b + vec2(-0.01, 0.28) * g, b + vec2(0.03, 0.42) * g, 0.004));
        glaze(c, vec3(0.42, 0.44, 0.52), 0.85 * g * wash(d, p, 35.0, 0.003));
    }

    // ================================================================ the near world: snow bank and the earth
    float gy = groundY(p.x);
    float below = gy - p.y;                                  // > 0 under the surface
    float earthD = -below;
    vec3 earth = mix(mix(vec3(0.62, 0.52, 0.62), vec3(0.40, 0.33, 0.48), uNight), vec3(0.72, 0.55, 0.42), uWarm * 0.6);
    float strata = 0.5 + 0.5 * sin(below * 70.0 + 6.0 * fbm(vec2(p.x * 1.5, below * 3.0)));
    glaze(c, earth, (0.38 + 0.30 * ss(0.0, 0.22, below) + 0.12 * strata) * wash(earthD, p, 41.0, 0.006) * (0.85 + 0.25 * uLo));
    vec2 sc = p * vec2(26.0, 34.0);
    vec2 sh2 = h22(floor(sc));
    float stone = length(fract(sc) - 0.5 - 0.25 * (sh2 - 0.5)) - 0.18 * sh2.y;
    glaze(c, earth * 0.75, 0.45 * step(0.72, sh2.x) * step(0.03, below) * wash(stone / 30.0, p, 42.0, 0.002));
    // the low strings and downbeats send rings out through the earth from the seed
    for (int i = 0; i < 4; i++) {
        vec4 r = uRipple[i];
        if (r.z < 0.0) continue;
        float rad = 0.02 + 0.22 * ss(0.0, 2.4, r.z);
        float ring = exp(-pow((length((p - r.xy) * vec2(0.8, 1.6)) - rad) / 0.010, 2.0));
        glaze(c, mix(vec3(1.0), vec3(0.95, 0.72, 0.40), 0.7), 0.55 * r.w * ring * (1.0 - ss(0.4, 2.4, r.z)) * step(0.004, below) * max(uSeed.x, 0.8 * step(0.5, uSeed.w)));
    }
    // roots of light from the seed
    if (uSeed.w > 0.0 && below > 0.0) {
        vec2 q = p - SEED;
        float ang = atan(q.y, q.x);
        float rr = length(q);
        float root = abs(sin(ang * 3.5 + 2.0 * fbm(p * 3.0) + rr * 6.0)) ;
        float m = (1.0 - ss(0.0, 0.03, root * rr * 3.0)) * step(q.y, 0.01) * (1.0 - ss(0.04, 0.04 + 0.16 * uSeed.w, rr));
        glaze(c, vec3(0.95, 0.70, 0.35), 0.55 * m * (0.6 + 0.4 * uSeed.y));
    }
    // the seed: a gold almond with a heartbeat glow; it drinks the lights sent to it, and bursts on "seed"
    float seedGlow = uSeed.x * (0.35 + 0.65 * uSeed.y) + uSeed.z;
    if (seedGlow > 0.0) {
        float dd = length((p - SEED) * vec2(1.0, 1.4));
        lift(c, vec3(1.0, 0.95, 0.80), 0.55 * seedGlow * exp(-dd * 9.0) * step(0.0, below));
        glaze(c, mix(vec3(1.0), vec3(1.0, 0.72, 0.30), 0.7), 0.6 * seedGlow * exp(-dd * 16.0));
        float sd = sdEll(p, SEED, vec2(0.020, 0.013) * (1.0 + 0.12 * uSeed.y));
        glaze(c, vec3(0.92, 0.58, 0.22), uSeed.x * wash(sd, p, 43.0, 0.003));
        if (uSeed.z > 0.0) {   // the burst: a ring of gold through earth and snow
            float br = length((p - SEED) * vec2(0.9, 1.1)) - 0.50 * (1.0 - uSeed.z);
            lift(c, vec3(1.0, 0.96, 0.84), 0.6 * uSeed.z * exp(-abs(br) * 30.0));
        }
    }
    // the planting: a flash of gold where the star enters the earth
    if (uFlash.x > 0.0) {
        float dd = length((p - SEED) * vec2(0.8, 1.2));
        lift(c, vec3(1.0, 0.96, 0.82), 0.8 * uFlash.x * exp(-dd * 7.0));
        lift(c, vec3(1.0, 0.98, 0.90), 0.6 * uFlash.x * exp(-abs(dd - 0.35 * (1.0 - uFlash.x)) * 40.0));
    }
    // the snow cap on the bank (lifted paper with a cool shadow) in winter; a meadow in spring
    float cap = abs(p.y - gy - 0.008) - 0.012 - 0.008 * fbm(vec2(p.x * 4.0, 1.0));
    lift(c, vec3(1.0), 0.85 * uWinter * (1.0 - ss(-0.004, 0.004, cap)));
    glaze(c, vec3(0.74, 0.80, 0.94), 0.5 * uWinter * exp(-pow((p.y - gy + 0.010) / 0.008, 2.0)));
    float meadow = abs(p.y - gy) - 0.010 - 0.016 * fbm(vec2(p.x * 6.0, 2.0)) * (1.0 + 0.4 * sin(p.x * 60.0 + uT));
    glaze(c, uGreen, 0.75 * (1.0 - uWinter) * wash(meadow, p, 45.0, 0.004));

    // ================================================================ the violet light of the words, sinking
    if (uBeam.w > 0.0) {
        vec2 a = uBeam.xy, b = mix(uBeam.xy, SEED, max(uBeam.z, 0.002));   // never a zero-length segment
        float d = sdSeg(p + vec2(0.0, 0.012 * sin(p.x * 18.0 - uT * 3.0)), a, b);
        glaze(c, mix(vec3(1.0), uViolet, 0.7), 0.70 * uBeam.w * exp(-d * 28.0) * (0.7 + 0.3 * fbm(p * 8.0 - uT * 0.3)));
        lift(c, vec3(0.97, 0.94, 1.0), 0.25 * uBeam.w * exp(-d * 120.0));
        lift(c, vec3(0.98, 0.95, 1.0), 0.35 * uBeam.w * exp(-length(p - b) * 40.0));
    }

    // ================================================================ the rose, out of the seed
    vec2 q = (p - ROSE) * vec2(1.0, 1.22);
    float r = length(q), th = atan(q.y, q.x + 1e-7);
    float R = 0.27;
    float rOut = 0.0;
    for (int k = 0; k < 5; k++) {
        float fk = float(k);
        if (uRingP[k] > 0.0) rOut = max(rOut, R * (0.20 + 0.20 * fk) * (0.45 + 0.55 * uRingO[k]) * 0.92 * uRingP[k]);
    }
    float behind = ss(rOut * 0.85, rOut * 1.05, r);
    vec2 sA = ROSE + vec2(0.0, -0.04), sB = SEED + vec2(0.0, 0.01);
    float stemTop = mix(sB.y, sA.y, uStem);
    float curve = 0.012 * sin((p.y - SEED.y) * 9.0);
    float dStem = max(abs(p.x - ROSE.x - curve) - 0.0085, max(sB.y - p.y, p.y - stemTop));
    glaze(c, uGreen, uScene * 0.95 * behind * step(0.0, uStem - 0.001) * wash(dStem, p, 1.3, 0.004));
    vec2 l1a = ROSE + vec2(-0.005, -0.22), l1b = ROSE + mix(vec2(-0.06, -0.24), vec2(-0.24, -0.16), uLeaf1);
    vec2 l2a = ROSE + vec2(0.005, -0.26), l2b = ROSE + mix(vec2(0.05, -0.28), vec2(0.21, -0.21), uLeaf2);
    float dL1 = sdLeaf(p, l1a, l1b, 0.050 * uLeaf1 + 0.001);
    float dL2 = sdLeaf(p, l2a, l2b, 0.046 * uLeaf2 + 0.001);
    glaze(c, uGreen, uScene * 0.70 * ss(0.0, 0.2, uLeaf1) * behind * wash(dL1, p, 2.1, 0.004));
    glaze(c, uGreen, uScene * 0.70 * ss(0.0, 0.2, uLeaf2) * behind * wash(dL2, p, 2.9, 0.004));
    for (int k = 4; k >= 0; k--) {
        float fk = float(k);
        float paint = uRingP[k];
        if (paint <= 0.0) continue;
        float open_ = uRingO[k];
        float m = (k == 0) ? 3.0 : 5.0;
        float off = 0.9 * fk + 0.3;
        float lobe = pow(max(abs(cos(m * (th - off) * 0.5)), 1e-5), 0.55);
        float Rk = R * (0.20 + 0.20 * fk) * (0.45 + 0.55 * open_) * (1.0 + 0.025 * uBeat);
        float edge = Rk * (0.78 + 0.22 * lobe + 0.05 * (fbm(vec2(th * 2.0, fk)) - 0.5));
        float front = r - (0.02 + 1.2 * Rk) * paint;
        float sd = max(r - edge, front);
        vec3 pig = mix(mix(uPinkA, uPinkB, fk / 4.0), uViolet, 0.18 * (1.0 - fk / 4.0));
        pig = mix(pig, vec3(0.72, 0.19, 0.29), 0.35 * (1.0 - fk / 4.0));        // a deeper crimson heart
        glaze(c, pig, uScene * (0.62 - 0.05 * fk) * wash(sd, p, 11.0 + fk * 3.3, 0.004));
        float fold = pow(max(abs(sin(m * (th - off) * 0.5)), 1e-5), 30.0) * step(r, edge) * ss(0.2 * Rk, 0.9 * Rk, r);
        glaze(c, uPinkC, uScene * 0.35 * fold * ss(0.3, 1.0, paint));
    }
    if (uSpiral > 0.0) {
        float a = 0.010;
        float turns = (r / a - (th + PI)) / (2.0 * PI);
        float kk = clamp(floor(turns + 0.5), 0.0, 2.0);
        float dsp = abs(r - a * (th + PI + 2.0 * PI * kk));
        float along = (th + PI + 2.0 * PI * kk) / (6.0 * PI);
        glaze(c, uPinkC, uScene * 0.55 * (1.0 - ss(0.0015, 0.0040, dsp)) * step(along, uSpiral) * (1.0 - ss(0.04, 0.065, r)));
    }
    // full bloom: the rose flares and a ring of light runs out across the page
    if (uFlash.y > 0.0) {
        float dr = length((p - ROSE) * vec2(1.0, 1.15));
        lift(c, vec3(1.0, 0.97, 0.92), 0.55 * uFlash.y * exp(-dr * 5.0));
        float ring = exp(-abs(dr - 0.08 - 1.1 * (1.0 - uFlash.y)) * 30.0);
        glaze(c, mix(vec3(1.0), uPinkB, 0.6), 0.6 * uFlash.y * ring);
    }
    // the nine hearts, each blooming on a downbeat after "rose"
    for (int i = 0; i < 9; i++) {
        float fi = float(i);
        float g = uHeartG[i];
        if (g <= 0.0) continue;
        float ang = radians(200.0 - 27.0 * fi);
        vec2 cpos = ROSE + vec2(cos(ang) * 0.37, sin(ang) * 0.31 + 0.01);
        float s = 0.034 * (0.35 + 0.65 * min(g, 1.0)) * (1.0 + 0.03 * sin(uT * 1.6 + fi) + 0.08 * uBeat);
        float tilt = 0.25 * sin(fi * 1.7);
        vec2 hp = mat2(cos(tilt), -sin(tilt), sin(tilt), cos(tilt)) * (p - cpos);
        float sd = sdHeart(hp / s + vec2(0.0, 0.55)) * s;
        glaze(c, uHeart[i], uScene * 0.85 * wash(sd, p, 20.0 + fi, 0.003));
    }
    if (uWreath > 0.0) {
        for (int i = 0; i < 9; i++) {
            float fi = float(i);
            float ang = radians(90.0 + 40.0 * fi);
            vec2 cc = vec2(cos(ang) * 0.98, sin(ang) * 0.60);
            float wr = wash(length((pF - cc) * vec2(0.8, 1.0)) - 0.05 - 0.20 * uWreath * (1.0 + 0.06 * uDown) + 0.08 * fbm(pF + fi), pF + live, 30.0 + fi, 0.05);
            glaze(c, mix(vec3(1.0), uHeart[i], 0.45), 0.28 * uWreath * wr);
        }
    }

    // ================================================================ the people of light
    for (int i = 0; i < 6; i++) {
        vec4 A = uFigA[i];
        if (A.w <= 0.0) continue;
        vec4 B = uFigB[i], C = uFigC[i];
        vec2 fq = (p - A.xy) / A.z;
        fq.x *= -C.x;                                   // forward = +x
        if (abs(fq.x) > 0.9 || fq.y < -0.1 || fq.y > 1.3) continue;
        float headD;
        float d = figure(fq, B.x, B.y, B.z, B.w, C.z, headD) * A.z;
        vec3 robe = mix(uFigCol[i], uFigWarm[i], 0.35 * C.w);
        float den = wash(d, p, 90.0 + float(i) * 3.1, 0.003);
        glaze(c, robe, 0.95 * A.w * den);
        glaze(c, robe * 0.85, 0.25 * A.w * wash(headD * A.z, p, 95.0 + float(i), 0.003));
        // the light within: at the heart, breathing with the voices and the beat
        vec2 heart = A.xy + vec2(0.0, A.z * 0.55 * (1.0 - 0.38 * B.x));
        float hd = length((p - heart) * vec2(1.3, 1.0));
        lift(c, vec3(1.0, 0.97, 0.88), A.w * C.y * 0.75 * exp(-hd / (0.022 + 0.010 * C.y)) * ss(0.01, -0.01, d));
        glaze(c, mix(vec3(1.0), uFigWarm[i], 0.5), A.w * C.y * 0.35 * exp(-max(d, 0.0) * 60.0) * (1.0 - ss(-0.002, 0.0, d)) * C.w);
        // a soft shadow on the snow
        float sh = length((p - vec2(A.x + 0.02, groundY(A.x) - 0.004)) * vec2(1.0, 5.0)) - A.z * 0.22;
        glaze(c, vec3(0.70, 0.74, 0.90), 0.30 * A.w * (1.0 - ss(-0.02, 0.02, sh)) * step(groundY(p.x) - 0.02, p.y));
    }
    // the small light the afraid woman holds, dances with, and lets go
    if (uHeld.w > 0.0) {
        float d = length(p - uHeld.xy);
        lift(c, vec3(1.0, 0.97, 0.84), uHeld.w * 0.8 * exp(-d / (0.008 * uHeld.z + 0.001)));
        glaze(c, mix(vec3(1.0), vec3(1.0, 0.72, 0.30), 0.7), uHeld.w * 0.6 * exp(-d / (0.020 * uHeld.z + 0.001)));
    }
    // the traveller's lantern
    if (uLantern.w > 0.0) {
        float d = length(p - uLantern.xy);
        float box = max(abs(p.x - uLantern.x) - 0.008, abs(p.y - uLantern.y) - 0.012);
        glaze(c, vec3(0.55, 0.45, 0.40), uLantern.w * 0.8 * wash(box, p, 97.0, 0.002));
        lift(c, vec3(1.0, 0.95, 0.80), uLantern.w * 0.9 * uLantern.z * exp(-d / 0.008));
        glaze(c, mix(vec3(1.0), vec3(1.0, 0.70, 0.32), 0.6), uLantern.w * 0.5 * uLantern.z * exp(-d / 0.045));
    }

    // ================================================================ in front
    // grasses at the bottom corners, swaying with the strings; green in spring, frosted silver in winter
    {
        float side = (s0.x < 0.0) ? -1.0 : 1.0;
        float xx = abs(pN.x);
        if (xx > 0.55 && pN.y < -0.30) {
            float gx = pN.x * 70.0;
            float cell = floor(gx);
            float hgt = (0.05 + 0.10 * h11(cell) * ss(0.55, 0.85, xx)) * step(0.45, h11(cell + 0.5));
            float yy = clamp((pN.y + 0.5) / hgt, 0.0, 1.0);
            float bend = (0.25 + 0.35 * uHi + 0.4 * uWind.y) * yy * yy * sin(uT * 0.9 + cell * 0.7) * 0.4;
            float d = abs(fract(gx) - 0.5 - bend * 8.0) / 70.0 - 0.0016 * (1.0 - yy);
            d = max(d, (pN.y + 0.5) - hgt);
            vec3 gc = mix(vec3(0.66, 0.70, 0.84), vec3(0.45, 0.68, 0.40), 1.0 - uWinter);
            glaze(c, gc, 0.55 * wash(d, pN, 27.0, 0.0015));
        }
    }
    // drops of paint, one on every downbeat
    for (int i = 0; i < 10; i++) {
        vec4 d = uDrops[i];
        if (d.z < 0.0) continue;
        float grow = d.w * (0.45 + 0.55 * ss(0.0, 0.9, d.z));
        float fade = 1.0 - 0.6 * ss(1.0, 9.0, d.z);
        float dd = wash(length(pN - d.xy) - grow, pN, 40.0 + d.x * 7.0 + d.y * 3.0, 0.004);
        glaze(c, mix(vec3(1.0), uDropCol[i], 0.75), 0.70 * fade * dd);
        float ring = exp(-pow((length(pN - d.xy) - grow * (1.0 + 2.5 * ss(0.0, 1.2, d.z))) / 0.004, 2.0));
        glaze(c, mix(vec3(1.0), uDropCol[i], 0.5), 0.4 * ring * (1.0 - ss(0.2, 1.2, d.z)));
    }
    // frost from the edges of the page (the freeze), feathered crystals, glinting on high-string hits
    if (uFrost > 0.0) {
        vec2 e = abs(uv - 0.5) * 2.0;
        float edge = 1.0 - pow(pow(e.x, 4.0) + pow(e.y, 4.0), 0.25);     // rounded corners
        float m = ss(-0.04, 0.08, uFrost * 0.24 - edge + 0.30 * (fbm(s0 * 1.8 + 4.0) - 0.5) + 0.10 * (N(s0 * 5.0).g - 0.5));
        float ridge = pow(1.0 - abs(2.0 * N(s0 * 3.0 + 1.3).g - 1.0), 8.0) + pow(1.0 - abs(2.0 * N(s0 * 7.0).b - 1.0), 10.0);
        glaze(c, vec3(0.80, 0.86, 0.98), 0.35 * m);
        lift(c, vec3(0.97, 0.99, 1.0), m * clamp(ridge, 0.0, 1.0) * (0.35 + 0.55 * uSpark.x));
    }
    // white gouache snow in three depths, pushed by gusts on the percussion hits
    if (uSnow > 0.0) {
        float sn = snowLayer(pF, 16.0, 0.42, 0.20, 0.0, 0.10) * 0.7
                 + snowLayer(p, 10.0, 0.60, 0.30, 1.0, 0.11) * 0.85
                 + snowLayer(pN, 5.5, 0.85, 0.40, 2.0, 0.10) * 0.95;
        sn = clamp(sn, 0.0, 1.0);
        float shd = snowLayer(p + vec2(0.0025, -0.0035), 10.0, 0.60, 0.30, 1.0, 0.11);
        glaze(c, vec3(0.72, 0.76, 0.90), 0.30 * uSnow * clamp(shd - sn, 0.0, 1.0));
        c = mix(c, vec3(0.995, 0.997, 1.0), 0.95 * uSnow * sn * (1.0 + 0.3 * uWind.y));
    }
    // petals of the rose on the spring air
    for (int i = 0; i < 24; i++) {
        vec4 pt = uPetals[i];
        if (pt.w <= 0.0) continue;
        float which = floor(pt.w * 0.5);
        float pa = pt.w - 2.0 * which;
        vec2 d = pN - pt.xy;
        float a = pt.z;
        d = mat2(cos(a), -sin(a), sin(a), cos(a)) * d;
        float sd = sdEll(d, vec2(0.0), vec2(0.011, 0.006 + 0.003 * sin(a * 2.0)));
        glaze(c, mix(uPinkB, uPinkA, which), 0.7 * pa * wash(sd, pN, 99.0 + which, 0.002));
    }
    // motes of gold, one rising from the singer on every sung word
    for (int i = 0; i < 16; i++) {
        vec4 m = uMotes[i];
        if (m.z < 0.0) continue;
        float a = (1.0 - ss(1.8, 4.0, m.z)) * (1.0 + 1.2 * exp(-m.z / 0.12));
        float d = length(p - m.xy);
        lift(c, vec3(1.0, 0.97, 0.86), 0.7 * a * exp(-d / 0.0045));
        glaze(c, mix(vec3(1.0), vec3(1.0, 0.76, 0.36), 0.6), 0.45 * a * exp(-d / 0.012));
    }

    // ================================================================ the words, in ink
    // ---- the opening card: title, italic line, gold rule and heart made of glittering star particles
    if (uOpen.y > 0.0 && uOpen.z < 1.0) {
        vec2 cellG = floor(s0 * 300.0);
        vec2 ph = h22(cellG + 3.1);
        vec2 ph2 = h22(cellG + 9.7);
        float born = ss(ph.x * 0.75, ph.x * 0.75 + 0.25, uOpen.y);           // each particle arrives in its turn
        float fall = uOpen.z;
        // where this particle came from (a swirl) and where it falls to (down, like snow)
        vec2 from_ = (ph2 - 0.5) * vec2(0.9, 0.5) * pow(1.0 - born, 2.0);
        vec2 drop = vec2(0.03 * sin(ph.y * 20.0 + uT), 0.55 * ph.y + 0.15) * fall * fall;
        vec2 src = s0 + from_ + drop;
        vec2 tuv = (src - vec2(0.0, 0.02)) / vec2(1.60, 0.40) + 0.5;
        float m = 0.0;
        if (tuv.x > 0.0 && tuv.x < 1.0 && tuv.y > 0.0 && tuv.y < 1.0) m = texture(uTitle, tuv).r;
        float rule = (1.0 - ss(0.0010, 0.0022, abs(src.y + 0.125))) * (1.0 - ss(0.085, 0.09, abs(src.x)));
        vec2 hp = (src - vec2(0.0, 0.255)) / 0.10;
        float heart = (1.0 - ss(-0.02, 0.02, sdHeart(vec2(hp.x, hp.y + 0.55)))) * uOpen.w;
        float sparkle = step(0.55, ph.y) * (0.6 + 0.4 * sin(uT * 7.0 + ph.x * 60.0));
        float dot_ = 1.0 - ss(0.15, 0.45, length(fract(s0 * 300.0) - 0.5));
        float live = (1.0 - ss(0.6, 1.0, fall));
        float pa = min(1.0, born * live * dot_ * (0.9 + 1.2 * sparkle));
        lift(c, vec3(1.0, 0.99, 0.96), pa * m);
        lift(c, vec3(1.0, 0.86, 0.50), pa * rule * 1.2);
        vec3 hcol = (hp.x < 0.0) ? vec3(1.0, 0.82, 0.42) : vec3(1.0, 0.62, 0.72);
        lift(c, hcol, pa * heart);
        // once assembled the letters settle crisp, with a soft glow; they melt back into particles to fall
        float solid = ss(0.80, 1.0, uOpen.y) * (1.0 - ss(0.0, 0.35, fall));
        vec2 tuv0 = (s0 - vec2(0.0, 0.02)) / vec2(1.60, 0.40) + 0.5;
        if (solid > 0.0 && tuv0.x > 0.0 && tuv0.x < 1.0 && tuv0.y > 0.0 && tuv0.y < 1.0) {
            vec4 tx = texture(uTitle, tuv0);
            lift(c, vec3(0.80, 0.80, 0.98), solid * 0.35 * tx.g);
            lift(c, vec3(1.0, 0.99, 0.97), solid * tx.r);
        }
        float ruleS = (1.0 - ss(0.0008, 0.0016, abs(s0.y + 0.125))) * (1.0 - ss(0.085, 0.09, abs(s0.x)));
        lift(c, vec3(0.96, 0.80, 0.45), solid * ruleS);
    }
    // shooting stars in the campaign colours, each on a downbeat of the opening
    for (int i = 0; i < 4; i++) {
        vec4 sh = uShoot[i];
        if (sh.z < 0.0 || sh.z > 1.0) continue;
        float fi = float(i);
        vec2 a = vec2(-0.95 + 0.5 * h11(fi + 1.0), 0.30 + 0.15 * h11(fi + 2.0));
        vec2 dir = normalize(vec2(1.0, -0.35 - 0.2 * h11(fi + 3.0)));
        vec2 head = a + dir * 1.6 * sh.z;
        vec2 rel = s0 - head;
        float along = -dot(rel, dir);
        float across = abs(dot(rel, vec2(-dir.y, dir.x)));
        float tail = step(0.0, along) * exp(-along / 0.12) * exp(-across / 0.0025);
        float k = uOpen.x * sin(3.14159 * sh.z);
        lift(c, mix(vec3(1.0), uHeart[int(sh.y)], 0.6), k * (tail + 1.5 * exp(-length(rel) / 0.004)));
    }

    // ---- the ending: the Earth, the nine expression lights round it, and the emblem forming from it
    if (uEnd.x > 0.0) {
        vec2 eu = (s0 - uEmBox.xy) / uEmBox.zw + 0.5;
        bool inE = eu.x > 0.0 && eu.x < 1.0 && eu.y > 0.0 && eu.y < 1.0;
        vec2 gc = uEmBox.xy + vec2(-0.0065, 0.066) * (uEmBox.w / 0.449);
        float gr = 0.122 * (uEmBox.w / 0.449);
        float rE = gr * ss(0.0, 1.0, uEnd.x);
        float dE = length(s0 - gc);
        // lights behind the Earth
        for (int i = 0; i < 9; i++) {
            vec4 L = uLights[i];
            if (L.w <= 0.0 || L.w > 0.5) continue;
            float d = length(s0 - L.xy);
            glaze(c, mix(vec3(1.0), uHeart[i], 0.7), L.w * exp(-d / (L.z * 1.6)));
        }
        // the watercolour Earth: oceans, slowly turning land, cloud lifted out, the night side soft
        float earthA = (1.0 - uEnd.y);
        if (rE > 0.0 && earthA > 0.0) {
            vec2 eq = (s0 - gc) / max(rE, 1e-4);
            float sph = sqrt(max(1.0 - dot(eq, eq), 0.0));
            vec2 lon = vec2(eq.x / (sph + 0.35) + uT * 0.03, eq.y / (sph + 0.35));
            float land = ss(0.52, 0.58, fbm(lon * 1.4 + 3.0));
            float cov = wash(dE - rE, s0, 66.0, 0.003);
            vec3 sea = vec3(0.40, 0.62, 0.86), gr2 = vec3(0.52, 0.72, 0.42);
            glaze(c, mix(sea, gr2, land), earthA * 0.85 * cov);
            lift(c, vec3(1.0), earthA * 0.45 * ss(0.58, 0.66, fbm(lon * 2.2 + 9.0 + uT * 0.01)) * step(dE, rE));
            glaze(c, vec3(0.75, 0.70, 0.88), earthA * 0.35 * ss(-0.2, 0.9, eq.x + 0.3 * eq.y) * step(dE, rE));
            lift(c, vec3(1.0, 0.97, 0.90), earthA * 0.35 * exp(-abs(dE - rE) / 0.006));
        }
        // the emblem forms in place: globe colour and grid, ring, then the two hearts and the branches
        if (inE) {
            vec4 tg = texture(uEmGlobe, eu), tgr = texture(uEmGrid, eu), tr = texture(uEmRing, eu);
            vec4 th = texture(uEmH, eu), tb = texture(uEmBr, eu);
            vec2 rel = s0 - gc;
            float ang = atan(rel.y, rel.x);
            float sweep = ss(0.0, 0.08, uEnd.y * 6.6 - (ang + 3.14159));
            float hs = uEnd.z;
            vec2 hu = (s0 - uEmBox.xy) / (uEmBox.zw * mix(0.80, 1.0, hs)) + 0.5;
            vec4 th2 = texture(uEmH, hu);
            c = mix(c, th2.rgb, th2.a * hs * (0.92 + 0.08 * TOOTH));
            c = mix(c, tr.rgb, tr.a * sweep * ss(0.3, 1.0, uEnd.y));
            c = mix(c, tg.rgb, tg.a * uEnd.y);
            c = mix(c, tgr.rgb, tgr.a * sweep);
            float bgrow = ss(0.0, 0.15, hs * 1.15 - length(s0 - gc) * 1.6 + 0.1);
            c = mix(c, tb.rgb, tb.a * bgrow);
        }
        // lights in front of the Earth
        for (int i = 0; i < 9; i++) {
            vec4 L = uLights[i];
            if (L.w <= 0.5) continue;
            float d = length(s0 - L.xy);
            lift(c, vec3(1.0, 0.98, 0.94), min(L.w, 1.0) * exp(-d / (L.z * 0.7)));
            glaze(c, mix(vec3(1.0), uHeart[i], 0.9), min(L.w, 1.0) * exp(-d / (L.z * 2.0)));
        }
        // the end card's words, beneath the emblem
        vec2 cuv = (s0 - vec2(uEmBox.x, uEmBox.y - uEmBox.w * 0.5 - 0.085)) / vec2(1.50, 0.375) + 0.5;
        ink(c, uCard, cuv, uNavy, uEnd.w, 1.0, s0);
    }
    // ---- the corner emblem, bottom left, with the song title and the concert line beside it now and then
    if (uCorner.x > 0.0) {
        vec2 lu = (s0 - uLogoBox.xy) / uLogoBox.zw + 0.5;
        if (lu.x > 0.0 && lu.x < 1.0 && lu.y > 0.0 && lu.y < 1.0) {
            vec4 lg = texture(uLogoS, lu);
            c = mix(c, lg.rgb, lg.a * uCorner.x * (0.94 + 0.06 * TOOTH));
        }
        vec2 xu = (s0 - uTxtBox.xy) / uTxtBox.zw + 0.5;
        if (uCorner.y > 0.0 && xu.x > 0.0 && xu.x < 1.0 && xu.y > 0.0 && xu.y < 1.0) {
            vec4 tx = texture(uCornerTxt, xu);
            float night = max(uNight, uOpen.x);
            vec3 ink_ = mix(uNavy, vec3(1.0, 0.99, 0.96), night);
            float rev = ss(0.0, 0.05, uCorner.y * 1.1 - xu.x * 0.1);
            if (night > 0.5) lift(c, ink_, tx.r * uCorner.y);
            else glaze(c, ink_, tx.r * uCorner.y * 0.95);
        }
    }
    vec2 auv = (s0 - uPh.zw) / vec2(1.36, 0.68) + 0.5;
    if (uShade > 0.0 && uPh.y > 0.0 && auv.x > 0.0 && auv.x < 1.0 && auv.y > 0.0 && auv.y < 1.0) {
        float sh = texture(uPhrase, auv).g;
        glaze(c, vec3(0.62, 0.46, 0.36), uShade * uPh.y * ss(0.0, 0.5, uPh.x) * ss(0.02, 0.5, sh));
    }
    ink(c, uPhrase, auv, uInkP, uPh.x, uPh.y, s0);

    float v = length((uv - 0.5) * vec2(1.0, 0.85));
    c *= mix(1.0, 0.86 - 0.10 * uNight, ss(0.45, 0.85, v));
    fragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
}
"""


class Painter:
    def __init__(self, w, h):
        import moderngl
        self.mg = moderngl
        try:
            ctx = moderngl.create_standalone_context(backend="egl") if sys.platform.startswith("linux") \
                else moderngl.create_standalone_context()
        except Exception:
            ctx = moderngl.create_standalone_context()
        self.ctx, self.w, self.h = ctx, w, h
        self.prog = ctx.program(vertex_shader=WR.VS, fragment_shader=FS)
        quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.vao = ctx.vertex_array(self.prog, [(quad, "2f", "aPos")])

        def tex(arr, repeat=False, mip=False):
            t = ctx.texture((arr.shape[1], arr.shape[0]), 4, np.ascontiguousarray(arr[::-1]).tobytes())
            t.repeat_x = t.repeat_y = repeat
            if mip:
                t.build_mipmaps()
            t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR) if mip else (moderngl.LINEAR, moderngl.LINEAR)
            return t

        k = 2 if h > 1500 else 1
        self.t_noise = tex(WR.tileable_noise(), repeat=True)
        self.t_paper = tex(WR.paper(w, h))
        self.t_phrase = {}
        for label, lines in PLAN.PHRASES.items():
            spec = [(label.upper(), "jost-latin-500-normal.ttf", 64 * k, 14 * k, 0)]
            spec += [(ln, "cormorant-garamond-latin-700-italic.ttf", 140 * k, 0, (40 * k if i == 0 else 0))
                     for i, ln in enumerate(lines)]
            self.t_phrase[label] = tex(WR.text_layer(spec, 3200 * k, 1600 * k), mip=True)
        # the opening card's title: white letters on the night page (centred, wide enough for the italic line)
        self.t_title = tex(WR.text_layer([(PLAN.TITLE, "cormorant-garamond-latin-600-normal.ttf", 330 * k, 0, 0),
                                          (PLAN.SUBTITLE, "cormorant-garamond-latin-500-italic.ttf", 120 * k, 0, 24 * k)],
                                         4400 * k, 1100 * k), mip=True)
        self.t_card = tex(WR.text_layer([(PLAN.CARD[0], "cormorant-garamond-latin-600-italic.ttf", 140 * k, 0, 0),
                                         (PLAN.CARD[1], "jost-latin-500-normal.ttf", 70 * k, 22 * k, 26 * k)],
                                        4400 * k, 1100 * k), mip=True)
        # the official emblem (engine/p3d/brand.py), whole for the corner and in parts for the ending
        sys.path.insert(0, os.path.join(WR.ROOT, "engine"))
        from p3d import brand as BR
        sc = h / 1080.0 * 1.1
        lh = 96 * sc
        logo = BR.logo_rgba(lh)
        self.t_logo = tex(logo, mip=True)
        lw_, lh_ = logo.shape[1] / h, logo.shape[0] / h
        mx, my = 104 * h / 1080.0 / h, 92 * h / 1080.0 / h
        x0 = -0.5 * w / h + mx
        self.logo_box = (x0 + lw_ / 2, -0.5 + my + lh_ / 2 - 0.06 * lh / h, lw_, lh_)
        txt = self._left_text([(PLAN.TITLE, "cormorant-garamond-latin-600-normal.ttf", 42 * sc, 0),
                               (PLAN.SUBTITLE, "cormorant-garamond-latin-500-italic.ttf", 34 * sc, 50 * sc)],
                              int(1000 * sc), int(110 * sc))
        self.t_ctxt = tex(txt, mip=True)
        tx0 = x0 + lw_ - 0.06 * lh / h * 2 + 24 * sc / h
        self.txt_box = (tx0 + txt.shape[1] / h / 2, self.logo_box[1] + 0.004, txt.shape[1] / h, txt.shape[0] / h)
        eh = PLAN.EMB_H * h
        parts = dict(h=["heart_l", "heart_r"], ring=["ring"], globe=["globe"], grid=["grid"], br=["branch_l", "branch_r"])
        self.t_em = {}
        for key, pp in parts.items():
            a = BR.logo_rgba(eh, parts=pp)
            self.t_em[key] = tex(a, mip=True)
        full = BR.logo_rgba(eh)
        self.em_box = (PLAN.EMB_C[0], PLAN.EMB_C[1], full.shape[1] / h, full.shape[0] / h)
        for name, u in dict(uNoise=0, uPaper=1, uTitle=2, uPhrase=3, uCard=5, uLogoS=6, uCornerTxt=7, uEmH=8,
                            uEmRing=9, uEmGlobe=10, uEmGrid=11, uEmBr=12).items():
            if name in self.prog:
                self.prog[name].value = u
        self.t_logo.use(6)
        self.t_ctxt.use(7)
        for key, unit in (("h", 8), ("ring", 9), ("globe", 10), ("grid", 11), ("br", 12)):
            self.t_em[key].use(unit)
        for name, v in (("uLogoBox", self.logo_box), ("uTxtBox", self.txt_box), ("uEmBox", self.em_box)):
            if name in self.prog:
                self.prog[name].value = tuple(float(x) for x in v)
        self.t_noise.use(0)
        self.t_paper.use(1)
        self.t_title.use(2)
        self.t_card.use(5)
        self.prog["uAspect"].value = w / h
        self.prog["uHeart"].write(np.array([WR.rgb(c) for c in WR.CAMPAIGN], "f4").tobytes())
        for name, v in dict(uGreen=WR.INCLUSIVENESS, uPinkA="#C2407F", uPinkB=WR.CONSIDERATION, uPinkC="#9C2F5E",
                            uViolet=WR.ENCOURAGEMENT, uGold=WR.GRATITUDE, uLav="#C9B8F5", uNavy=WR.COMPLIMENT).items():
            if name in self.prog:
                self.prog[name].value = WR.rgb(v)
        self.fbo = ctx.simple_framebuffer((w, h), components=3)

    @staticmethod
    def _left_text(lines, w, h):
        """Left-aligned lines (R the letters, G a blur), as text_layer but starting at the left edge."""
        from PIL import ImageDraw, ImageFilter, ImageFont
        img = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(img)
        for txt, font, size, y in lines:
            d.text((2, int(y)), txt, font=ImageFont.truetype(os.path.join(WR.FONTS, font), int(round(size))), fill=255)
        a = np.asarray(img, np.float32) / 255.0
        b = np.asarray(img.filter(ImageFilter.GaussianBlur(2.0)), np.float32) / 255.0
        return (np.stack([a, b, np.zeros_like(a), np.ones_like(a)], -1) * 255).astype(np.uint8)

    def _set(self, name, value):
        if name not in self.prog:
            return
        if isinstance(value, (list,)) and value and isinstance(value[0], (tuple, list)):
            self.prog[name].write(np.array(value, "f4").tobytes())
        elif isinstance(value, list):
            self.prog[name].write(np.array(value, "f4").tobytes())
        elif isinstance(value, tuple):
            self.prog[name].value = tuple(float(x) for x in value)
        else:
            self.prog[name].value = float(value)

    def frame(self, t):
        u = PLAN.state(t)
        ph = u.pop("phrase")
        for key, val in u.items():
            self._set(key, val)
        self._set("uT", float(t))
        if ph is None:
            self._set("uPh", (0.0, 0.0, 0.0, 0.0))
            self._set("uShade", 0.0)
        else:
            label, reveal, amount, cx, cy = ph
            self.t_phrase[label].use(3)
            self._set("uPh", (reveal, amount, cx, cy))
            self._set("uInkP", WR.rgb(PLAN.INK[label]))
            self._set("uShade", PLAN.SHADE.get(label, 0.0))
        self.fbo.use()
        self.vao.render(self.mg.TRIANGLE_STRIP)
        return self.fbo.read(components=3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int, default=None)
    ap.add_argument("--out", default="")
    ap.add_argument("--res", default="1080p", choices=sorted(RES))
    ap.add_argument("--fps", type=int, default=FPS)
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
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(a.fps),
           "-i", "-", "-vf", "vflip,scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium",
           "-crf", a.crf, "-pix_fmt", "yuv420p", "-g", str(a.fps), "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", "-color_range", "tv", "-movflags", "+faststart", a.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(f0, f1):
        ff.stdin.write(P.frame(i / a.fps))
        if (i - f0) % 120 == 0:
            print(f"frame {i}  {time.time() - t0:.0f}s", flush=True)
    ff.stdin.close()
    if ff.wait() != 0:
        sys.exit("ffmpeg failed")
    print("done", a.out, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
