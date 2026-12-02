"""Song 02, The Rose: 15 second style test, "a watercolour rose" (December 2026 style round).

A single rose is painted on warm, textured watercolour paper while the music plays. Washes of the campaign
colours bleed in softly at the edges; the concert's title is painted in ink; the stem and leaves go down, then
the rose blooms ring by ring in glazes of the campaign's pinks, each wash darker at its drying edge; nine small
hearts, one in each of the nine campaign colours, bloom around it like drops of paint; and the words of
Encouragement (the expression this song speaks) are painted in by hand in their own violet and held to read.

   0.0 to  0.8   bare paper; pale washes begin to bleed in from the edges
   0.4 to  3.4   "The Rose" and "The Words of Mother's Love That Bring Peace" painted in ink, centred
   0.9 to  3.6   stem and two leaves
   2.2 to  5.0   the bud
   4.8 to  6.2   the title moves to rest, smaller, at the top right
   4.6 to 10.0   the rose opens, ring by ring, and keeps opening very slowly to the end
   5.6 to 11.0   nine hearts bloom round the rose in the nine campaign colours
   8.2 to 10.2   Encouragement is painted in at the right; read from 10.2 to the end (4.8 s)

A self-contained renderer: one GLSL fragment shader (moderngl, software OpenGL in the cloud) over a paper and
noise texture made once with numpy, and the words drawn with the project's fonts (Cormorant Garamond, Jost).
Every frame is a pure function of time. Usage, from the repository root:

    python engine/styles/s02_watercolor_rose.py --stills 1,4,8,12 --outdir out/stills
    python engine/styles/s02_watercolor_rose.py --range 0 900 --out out/part.mp4

The clip is 15 s at 60 fps, 1920x1080 (OUT_FPS, OUT_RES are not used: this test is fixed at the review size).
"""
import argparse
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "fonts")
W, H, FPS, TOTAL = 1920, 1080, 60, 15.0
NFRAMES = int(round(TOTAL * FPS))

# The campaign colours (engine/p3d/words.py, the campaign website): exact paint values
CAMPAIGN = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
GREETING, GRATITUDE, APOLOGY, INCLUSIVENESS, CONCESSION, RESPECT, ENCOURAGEMENT, CONSIDERATION, COMPLIMENT = CAMPAIGN

TITLE = "The Rose"
SUBTITLE = "The Words of Mother’s Love That Bring Peace"
LABEL = "ENCOURAGEMENT"
PHRASE = ["“I’ll pray (or root) for you.", "Everything will go well.”"]   # the exact campaign wording


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


# ------------------------------------------------------------------------------------------------ textures
def tileable_noise(n=1024, seed=7):
    """Four channels of tileable fractal noise (0..1), each at its own scale: made by filtering white noise
    in the frequency domain, so it wraps seamlessly."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    f = np.sqrt(fx * fx + fy * fy) + 1e-6
    out = []
    for slope, lo in ((1.9, 2.0), (1.6, 6.0), (1.3, 20.0), (0.6, 60.0)):
        spec = np.fft.fft2(rng.standard_normal((n, n))) * (f ** -slope) * (1.0 - np.exp(-(f * n / lo) ** 2))
        x = np.real(np.fft.ifft2(spec))
        x = (x - x.mean()) / (x.std() + 1e-9)
        out.append(np.clip(0.5 + 0.18 * x, 0.0, 1.0))
    return (np.stack(out, -1) * 255).astype(np.uint8)


def paper(w=W, h=H, seed=11):
    """Cold-pressed paper: a warm cream with a soft tooth (height in alpha) and a few long fibres."""
    rng = np.random.default_rng(seed)
    n = tileable_noise(1024, seed)
    ys, xs = np.mgrid[0:h, 0:w]
    tooth = (n[(ys * 3) % 1024, (xs * 3) % 1024, 3] / 255.0 - 0.5) * 0.9 + (n[ys % 1024, xs % 1024, 2] / 255.0 - 0.5) * 0.6
    tooth = np.clip(0.5 + tooth, 0, 1)
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    for _ in range(900):
        x0, y0 = rng.random() * w, rng.random() * h
        a = rng.random() * np.pi
        L = 20 + 70 * rng.random()
        d.line([(x0, y0), (x0 + L * np.cos(a), y0 + L * np.sin(a))], fill=int(18 + 30 * rng.random()), width=1)
    fib = np.asarray(img.filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255.0
    base = np.array(rgb("#fbf5ea"))
    col = base[None, None, :] * (0.965 + 0.06 * tooth[..., None]) - 0.10 * fib[..., None] * np.array([0.6, 0.7, 0.9])
    a = np.clip(tooth, 0, 1)
    return (np.concatenate([np.clip(col, 0, 1), a[..., None]], -1) * 255).astype(np.uint8)


def text_layer(lines, w, h, pad=40):
    """A text block drawn into an image: R the letters, G a blurred copy (for the pooled ink at their edges).
    lines: [(text, font file, size px, tracking px, gap px before)]. Returns the image and its size."""
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    fonts = [ImageFont.truetype(os.path.join(FONTS, f), s) for _, f, s, _, _ in lines]
    widths, heights = [], []
    for (txt, _, s, tr, _), ft in zip(lines, fonts):
        bb = d.textbbox((0, 0), txt, font=ft)
        widths.append(bb[2] - bb[0] + tr * (len(txt) - 1))
        heights.append(s)
    total = sum(heights[i] * 1.05 + lines[i][4] for i in range(len(lines)))
    y = (h - total) / 2
    for (txt, _, s, tr, gap), ft, wd in zip(lines, fonts, widths):
        y += gap
        x = (w - wd) / 2
        if tr:
            for ch in txt:
                d.text((x, y), ch, font=ft, fill=255)
                x += d.textlength(ch, font=ft) + tr
        else:
            d.text((x, y), txt, font=ft, fill=255)
        y += s * 1.05
    a = np.asarray(img, np.float32) / 255.0
    b = np.asarray(img.filter(ImageFilter.GaussianBlur(3.0)), np.float32) / 255.0
    return (np.stack([a, b, np.zeros_like(a), np.ones_like(a)], -1) * 255).astype(np.uint8)


# -------------------------------------------------------------------------------------------------- shader
VS = """
#version 330
in vec2 aPos; out vec2 vUV;
void main(){ vUV = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); }
"""

FS = """
#version 330
in vec2 vUV; out vec4 fragColor;
uniform sampler2D uNoise, uPaper, uTitle, uPhrase;
uniform float uT, uAspect;
uniform vec3 uHeart[9];
uniform vec3 uConc, uGreen, uPinkA, uPinkB, uPinkC, uViolet, uGold, uLav, uNavy, uInkV;

const float PI = 3.14159265;
float ss(float a, float b, float x){ float u = clamp((x - a) / (b - a), 0.0, 1.0); return u * u * (3.0 - 2.0 * u); }
vec4 N(vec2 p){ return texture(uNoise, p); }
float fbm(vec2 p){ return 0.55 * N(p * 0.35).r + 0.30 * N(p * 1.1 + 0.37).g + 0.15 * N(p * 3.3 + 0.71).b; }

float TOOTH;   // the paper's height here (granulation)

// a wash: sd is the shape's signed distance in picture heights (negative inside); returns pigment density
float wash(float sd, vec2 p, float seed, float soft){
    float warp = (fbm(p * 1.6 + seed) - 0.5) * 0.05 + (N(p * 9.0 + seed).a - 0.5) * 0.010;
    float d = sd + warp;
    float cover = 1.0 - ss(-soft, soft * 0.6, d);
    float edge = exp(-max(-d, 0.0) / 0.009);                     // the pigment pools where the wash dried
    float body = 0.50 + 0.50 * fbm(p * 2.4 + seed * 1.7);         // uneven, wet-in-wet
    float gran = 0.80 + 0.40 * TOOTH;                              // pigment settles in the paper's tooth
    return cover * (0.55 * body + 0.65 * edge) * gran;
}
void glaze(inout vec3 c, vec3 pig, float dens){ c *= mix(vec3(1.0), pig, clamp(dens, 0.0, 1.0)); }

float dot2(vec2 v){ return dot(v, v); }
float sdHeart(vec2 p){
    p.x = abs(p.x);
    if (p.y + p.x > 1.0) return sqrt(dot2(p - vec2(0.25, 0.75))) - sqrt(2.0) / 4.0;
    return sqrt(min(dot2(p - vec2(0.0, 1.0)), dot2(p - 0.5 * max(p.x + p.y, 0.0)))) * sign(p.x - p.y);
}
float sdSeg(vec2 p, vec2 a, vec2 b){ vec2 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-10), 0.0, 1.0); return length(pa - ba * h); }   // safe when a == b
// a leaf from a (stem end) to b (tip), half width w
float sdLeaf(vec2 p, vec2 a, vec2 b, float w){
    vec2 ab = b - a; float L = max(length(ab), 1e-5); vec2 u = ab / L, v = vec2(-u.y, u.x);
    vec2 q = vec2(dot(p - a, u) / L, dot(p - a, v));
    float half_ = w * pow(max(sin(PI * clamp(q.x, 0.0, 1.0)), 1e-5), 0.8);
    float d = abs(q.y) - half_;
    float dx = max(-q.x, q.x - 1.0) * L;
    return max(d * 0.8, dx);
}

// ink painted in with a wet front from left to right; tex holds the letters (R) and their blur (G)
void ink(inout vec3 c, sampler2D tex, vec2 uv, vec3 pig, float t0, float t1, float amount, vec2 p){
    if (amount <= 0.0 || uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) return;
    vec2 wob = (vec2(N(p * 3.0 + 0.2).g, N(p * 3.0 + 0.6).b) - 0.5) * 0.0016;
    vec4 s = texture(tex, uv + wob);
    float front = mix(-0.08, 1.08, ss(t0, t1, uT));
    float rev = ss(0.0, 0.06, front - uv.x + (N(p * 2.0).r - 0.5) * 0.06);
    float a = s.r * rev;
    float pool = clamp(s.r - s.g * 0.85, 0.0, 1.0);
    float dens = a * (0.80 + 0.20 * fbm(p * 5.0)) + 0.35 * pool * rev;
    glaze(c, pig, dens * amount * (0.92 + 0.16 * TOOTH));
    // a little bleed of the same colour round fresh letters
    float bleed = s.g * rev * (1.0 - ss(0.0, 1.2, uT - t1 + 0.6));
    glaze(c, mix(vec3(1.0), pig, 0.5), 0.18 * bleed * amount);
}

void main(){
    vec2 uv = vUV;
    vec4 pap = texture(uPaper, uv);
    TOOTH = pap.a;
    vec3 c = pap.rgb;
    // picture heights, centred; a very slow push toward the rose
    vec2 rose = vec2(-0.37, -0.03);
    float zoom = 1.0 + 0.045 * ss(0.0, 15.0, uT);
    vec2 p0 = (uv - 0.5) * vec2(uAspect, 1.0);
    vec2 p = rose + (p0 - rose) / zoom;
    float live = 0.004 * uT;                                   // the washes keep moving a little while wet

    // ---- soft background washes: round blooms of campaign colour bleeding in from the corners
    float g0 = ss(0.0, 4.0, uT);
    float wA = wash(length((p0 - vec2(0.62, 0.42)) * vec2(0.75, 1.0)) - 0.12 - 0.40 * g0 + 0.10 * fbm(p0 * 0.9 + 3.0), p0 + live, 3.1, 0.05);
    glaze(c, mix(vec3(1.0), uLav, 0.60), 0.46 * wA);
    float wB = wash(length((p0 - vec2(0.70, -0.48)) * vec2(0.7, 1.0)) - 0.10 - 0.42 * ss(0.4, 4.6, uT) + 0.10 * fbm(p0 * 0.8 + 9.0), p0 - live, 5.3, 0.05);
    glaze(c, mix(vec3(1.0), uGold, 0.50), 0.44 * wB);
    float wC = wash(length((p - rose) * vec2(0.9, 1.0)) - 0.12 - 0.36 * ss(1.5, 8.0, uT) + 0.12 * fbm(p * 0.9 + 1.0), p + live, 7.7, 0.06);
    glaze(c, mix(vec3(1.0), uPinkB, 0.45), 0.30 * wC);
    float wD = wash(length((p0 - vec2(-0.85, 0.48)) * vec2(0.8, 1.0)) - 0.10 - 0.30 * ss(0.6, 5.0, uT) + 0.10 * fbm(p0 * 0.8 + 5.0), p0, 9.1, 0.05);
    glaze(c, mix(vec3(1.0), uConc, 0.45), 0.36 * wD);

    // how far the rose has opened (the stem and leaves stay behind it)
    vec2 q = (p - rose) * vec2(1.0, 1.22);
    float r = length(q), th = atan(q.y, q.x + 1e-7);
    float R = 0.30;
    float rOut = 0.0;
    for (int k = 0; k < 5; k++) {
        float fk = float(k); float t0 = 2.2 + 1.35 * fk;
        float o = ss(t0, t0 + 2.6, uT) * (0.86 + 0.14 * ss(t0 + 2.6, 15.0, uT));
        if (o > 0.0) rOut = max(rOut, R * (0.20 + 0.20 * fk) * (0.45 + 0.55 * o) * 0.92 * ss(t0, t0 + 1.2, uT));
    }
    float behind = ss(rOut * 0.85, rOut * 1.05, r);

    // ---- stem and leaves
    float stemT = ss(0.9, 2.6, uT);
    vec2 sA = rose + vec2(0.01, -0.04), sB = rose + vec2(-0.05, -0.47);
    float stemFront = mix(sA.y + 0.02, sB.y - 0.02, stemT);
    float dStem = max(sdSeg(p, sA, sB) - 0.010, stemFront - p.y);
    glaze(c, uGreen, 0.95 * behind * wash(dStem, p, 1.3, 0.004));
    float lf1 = ss(1.6, 3.4, uT), lf2 = ss(2.0, 3.8, uT);
    float dL1 = sdLeaf(p, rose + vec2(-0.03, -0.31), rose + mix(vec2(-0.08, -0.29), vec2(-0.27, -0.20), lf1), 0.055 * lf1 + 0.001);
    float dL2 = sdLeaf(p, rose + vec2(-0.04, -0.36), rose + mix(vec2(0.0, -0.37), vec2(0.20, -0.30), lf2), 0.050 * lf2 + 0.001);
    glaze(c, uGreen, 0.70 * ss(0.0, 0.2, lf1) * behind * wash(dL1, p, 2.1, 0.004));
    glaze(c, uGreen, 0.70 * ss(0.0, 0.2, lf2) * behind * wash(dL2, p, 2.9, 0.004));
    // a vein down each leaf, a darker green
    glaze(c, uGreen * 0.75, 0.5 * lf1 * (1.0 - ss(0.0015, 0.004, sdSeg(p, rose + vec2(-0.03, -0.31), rose + vec2(-0.27, -0.20) * lf1 + vec2(-0.03, -0.27) * (1.0 - lf1)))) * step(dL1, 0.0));
    glaze(c, uGreen * 0.75, 0.5 * lf2 * (1.0 - ss(0.0015, 0.004, sdSeg(p, rose + vec2(-0.04, -0.36), rose + vec2(0.20, -0.30) * lf2 + vec2(-0.04, -0.36) * (1.0 - lf2)))) * step(dL2, 0.0));

    // ---- the rose: rings of petals, each a glaze; the inner ones darker where the glazes overlap
    for (int k = 4; k >= 0; k--) {
        float fk = float(k);
        float t0 = 2.2 + 1.35 * fk;                    // inner rings first
        float open_ = ss(t0, t0 + 2.6, uT) * (0.86 + 0.14 * ss(t0 + 2.6, 15.0, uT));
        if (open_ <= 0.0) continue;
        float m = (k == 0) ? 3.0 : 5.0;
        float off = 0.9 * fk + 0.3;
        float lobe = pow(max(abs(cos(m * (th - off) * 0.5)), 1e-5), 0.55);
        float Rk = R * (0.20 + 0.20 * fk) * (0.45 + 0.55 * open_);
        float edge = Rk * (0.78 + 0.22 * lobe + 0.05 * (fbm(vec2(th * 2.0, fk)) - 0.5));
        float front = r - (0.02 + 1.2 * Rk) * ss(t0, t0 + 1.2, uT);   // painted from the middle outward
        float sd = max(r - edge, front);
        vec3 pig = mix(uPinkA, uPinkB, fk / 4.0);
        pig = mix(pig, uViolet, 0.18 * (1.0 - fk / 4.0));
        glaze(c, pig, (0.62 - 0.05 * fk) * wash(sd, p, 11.0 + fk * 3.3, 0.004));
        // the fold between two petals: a fine darker line from the middle out
        float fold = pow(max(abs(sin(m * (th - off) * 0.5)), 1e-5), 30.0) * step(r, edge) * ss(0.2 * Rk, 0.9 * Rk, r);
        glaze(c, uPinkC, 0.35 * fold * ss(t0 + 0.6, t0 + 1.8, uT));
    }
    // the heart of the rose: a spiral stroke
    float spT = ss(2.6, 4.6, uT);
    float a = 0.011 * (0.75 + 0.25 * ss(2.6, 9.0, uT));
    float turns = (r / a - (th + PI)) / (2.0 * PI);
    float kk = clamp(floor(turns + 0.5), 0.0, 2.0);
    float dsp = abs(r - a * (th + PI + 2.0 * PI * kk));
    float along = (th + PI + 2.0 * PI * kk) / (6.0 * PI);
    glaze(c, uPinkC, 0.55 * (1.0 - ss(0.0015, 0.0040, dsp)) * step(along, spT) * (1.0 - ss(0.04, 0.065, r)) * (0.6 + 0.4 * fbm(p * 6.0)));

    // ---- nine hearts, one for each campaign colour, bloom round the rose like drops of paint
    for (int i = 0; i < 9; i++) {
        float fi = float(i);
        float ti = 5.6 + 0.62 * fi;
        float g = ss(ti, ti + 0.9, uT);
        if (g <= 0.0) continue;
        float ang = radians(196.0 - 26.5 * fi);
        vec2 cpos = rose + vec2(cos(ang) * 0.41, sin(ang) * 0.36 + 0.01);
        float s = 0.040 * (0.35 + 0.65 * g) * (1.0 + 0.03 * sin(uT * 1.6 + fi));
        float tilt = 0.25 * sin(fi * 1.7);
        vec2 hp = p - cpos;
        hp = mat2(cos(tilt), -sin(tilt), sin(tilt), cos(tilt)) * hp;
        float sd = sdHeart(hp / s + vec2(0.0, 0.55)) * s;
        glaze(c, uHeart[i], 0.85 * wash(sd, p, 20.0 + fi, 0.003));
    }

    // ---- the words, in ink
    // the title: centred and large, then resting small at the top left
    float mv = ss(4.8, 6.2, uT);
    vec2 tc = mix(vec2(0.0, 0.29), vec2(0.50, 0.40), mv);       // centre of the title block
    float tw = mix(1.75, 0.95, mv);                                // its width, picture heights
    vec2 tuv = (p0 - tc) / vec2(tw, tw * 0.25) + 0.5;
    ink(c, uTitle, tuv, uNavy, 0.4, 3.4, 1.0, p0);
    // Encouragement at the right of the rose
    vec2 puv = (p0 - vec2(0.43, -0.03)) / vec2(1.36, 1.36 * 0.5) + 0.5;
    ink(c, uPhrase, puv, uInkV, 8.2, 10.2, 1.0, p0);

    // a soft warm vignette, as of a page under stage light
    float v = length((uv - 0.5) * vec2(1.0, 0.85));
    c *= mix(1.0, 0.86, ss(0.45, 0.85, v));
    c = mix(vec3(1.0), c, 1.0);
    fragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
}
"""


class Painter:
    def __init__(self, w=W, h=H):
        import moderngl
        try:
            self.ctx = moderngl.create_standalone_context(backend="egl") if sys.platform.startswith("linux") \
                else moderngl.create_standalone_context()
        except Exception:
            self.ctx = moderngl.create_standalone_context()
        ctx = self.ctx
        self.w, self.h = w, h
        self.prog = ctx.program(vertex_shader=VS, fragment_shader=FS)
        quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.vao = ctx.vertex_array(self.prog, [(quad, "2f", "aPos")])

        def tex(arr, repeat=False, mip=False):
            t = ctx.texture((arr.shape[1], arr.shape[0]), 4, np.ascontiguousarray(arr[::-1]).tobytes())
            t.repeat_x = t.repeat_y = repeat
            if mip:
                t.build_mipmaps()
            import moderngl as mg
            t.filter = (mg.LINEAR_MIPMAP_LINEAR, mg.LINEAR) if mip else (mg.LINEAR, mg.LINEAR)
            return t

        self.t_noise = tex(tileable_noise(), repeat=True)
        self.t_paper = tex(paper(w, h))
        title = text_layer([(TITLE, "cormorant-garamond-latin-700-normal.ttf", 300, 0, 0),
                            (SUBTITLE, "cormorant-garamond-latin-600-italic.ttf", 118, 0, 10)], 4400, 1100)
        phrase = text_layer([(LABEL, "jost-latin-500-normal.ttf", 64, 14, 0),
                             (PHRASE[0], "cormorant-garamond-latin-700-italic.ttf", 150, 0, 40),
                             (PHRASE[1], "cormorant-garamond-latin-700-italic.ttf", 150, 0, 0)], 3200, 1600)
        self.t_title = tex(title, mip=True)
        self.t_phrase = tex(phrase, mip=True)
        for i, (name, t) in enumerate((("uNoise", self.t_noise), ("uPaper", self.t_paper), ("uTitle", self.t_title),
                                        ("uPhrase", self.t_phrase))):
            t.use(location=i)
            self.prog[name].value = i
        self.prog["uAspect"].value = w / h
        self.prog["uHeart"].write(np.array([rgb(c) for c in CAMPAIGN], "f4").tobytes())
        for k, v in dict(uConc=CONCESSION, uGreen=INCLUSIVENESS, uPinkA="#C2407F", uPinkB=CONSIDERATION, uPinkC="#9C2F5E",
                         uViolet=ENCOURAGEMENT, uGold=GRATITUDE, uLav="#C9B8F5", uNavy=COMPLIMENT,
                         uInkV=ENCOURAGEMENT).items():
            self.prog[k].value = rgb(v)
        self.fbo = ctx.simple_framebuffer((w, h), components=3)

    def frame(self, t):
        self.fbo.use()
        self.prog["uT"].value = float(t)
        self.vao.render(5)   # TRIANGLE_STRIP
        return self.fbo.read(components=3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int, default=None)
    ap.add_argument("--out", default="")
    ap.add_argument("--crf", default="16")
    a = ap.parse_args()
    P = Painter()
    if a.stills:
        os.makedirs(a.outdir, exist_ok=True)
        for s in a.stills.split(","):
            t0 = time.time()
            buf = P.frame(float(s))
            Image.frombytes("RGB", (W, H), buf).transpose(Image.FLIP_TOP_BOTTOM).save(
                os.path.join(a.outdir, f"t{float(s):05.2f}.png"))
            print(f"still {float(s):5.2f}s  {time.time() - t0:.2f}s", flush=True)
        return
    f0, f1 = a.range
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-vf", "vflip,scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium",
           "-crf", a.crf, "-pix_fmt", "yuv420p", "-g", "60", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", "-color_range", "tv", "-movflags", "+faststart", a.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(f0, f1):
        ff.stdin.write(P.frame(i / FPS))
        if (i - f0) % 60 == 0:
            print(f"frame {i}  {time.time() - t0:.0f}s", flush=True)
    ff.stdin.close()
    if ff.wait() != 0:
        sys.exit("ffmpeg failed")
    print("done", a.out, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
