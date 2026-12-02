"""Song 02, The Rose: the full song in the watercolour style (December 2026).

The 15 second style test (s02_watercolor_rose.py) grown into the whole song, timed on the Music sync of the
organisers' recording (beats, downbeats, sections, sung-word times; the plan is in s02_full_plan.py). The page
starts in winter: cool silver and pale violet washes, white gouache snow, a bare stem and a closed silver bud
(the seed under the snow of the song's design). Through the verses the leaves come, the practice words are
painted in by hand in their campaign colours, and in each chorus warm colour floods in, drops of the nine
colours land on the downbeats and the rose opens a ring further. In the last chorus the rose is in full bloom,
the nine hearts circle it and a soft wreath of all nine colours fills the page. The song ends on the rose and
the concert title, and a 15 second calm hold follows (never black).

One GLSL fragment shader over a paper and noise texture made once; every frame is a pure function of time.
Native 3840x2160 at 60 fps by default (--res 1080p for a proxy). From the repository root:

    python engine/styles/s02_watercolor_full.py --stills 10,60,120 --outdir out/stills [--res 1080p]
    python engine/styles/s02_watercolor_full.py --range 0 600 --out out/part.mp4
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
import s02_watercolor_rose as WR  # noqa: E402  (textures, fonts, colours of the style test)
import s02_full_plan as PLAN  # noqa: E402

FPS = 60
TOTAL = PLAN.TOTAL
NFRAMES = int(round(TOTAL * FPS))
RES = {"1080p": (1920, 1080), "4k": (3840, 2160), "540p": (960, 540)}

FS = WR.FS.split("void main(){")[0].replace(
    "uniform sampler2D uNoise, uPaper, uTitle, uPhrase;",
    "uniform sampler2D uNoise, uPaper, uTitle, uPhraseA, uPhraseB, uCard;").replace(
    "uniform float uT, uAspect;",
    """uniform float uT, uAspect, uWinter, uWarm, uWreath, uSnow, uStem, uLeaf1, uLeaf2, uSpiral, uZoom, uBeat,
              uRingP[5], uRingO[5], uHeartG[9];
uniform vec4 uTitleS, uPhA, uPhB, uCardS, uDrops[8];
uniform vec2 uPan;""").replace(
    # ink with an explicit reveal (0..1) instead of times
    "void ink(inout vec3 c, sampler2D tex, vec2 uv, vec3 pig, float t0, float t1, float amount, vec2 p){",
    "void ink_t(inout vec3 c, sampler2D tex, vec2 uv, vec3 pig, float t0, float t1, float amount, vec2 p){") + r"""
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

// white gouache snow, falling slowly in three depths
float snow(vec2 p0){
    float a = 0.0;
    for (int l = 0; l < 3; l++) {
        float fl = float(l);
        float sc = 9.0 + 7.0 * fl;
        vec2 q = p0 * sc + vec2(0.35 * sin(uT * 0.3 + fl), uT * (0.55 - 0.12 * fl));
        vec2 cell = floor(q), f = fract(q);
        vec4 h = N(cell * 0.0137 + fl * 0.31);
        vec2 c0 = vec2(0.2 + 0.6 * h.r, 0.2 + 0.6 * h.g);
        float rad = (0.06 + 0.07 * h.b) * (1.0 - 0.2 * fl);
        float d = length(f - c0);
        a += (1.0 - ss(rad * 0.55, rad, d)) * step(0.45, h.a) * (0.85 - 0.2 * fl);
    }
    return clamp(a, 0.0, 1.0);
}

void main(){
    vec2 uv = vUV;
    vec4 pap = texture(uPaper, uv);
    TOOTH = pap.a;
    vec3 c = pap.rgb;
    vec2 rose = vec2(-0.37, -0.03);
    vec2 p0 = (uv - 0.5) * vec2(uAspect, 1.0);
    vec2 p = rose + (p0 + uPan - rose) / uZoom;
    float live = 0.004 * uT;

    // ---- the season of the page: cool washes in winter, warm ones as the song opens, all nine at the end
    // winter: a broad cold veil over the whole page, so the white snow reads
    float wV = wash(-0.6 + 0.25 * (fbm(p0 * 0.7 + 11.0) - 0.5), p0 + live, 13.0, 0.05);
    glaze(c, vec3(0.80, 0.84, 0.95), 0.55 * uWinter * wV);
    float wW = wash(length((p0 - vec2(-0.55, 0.45)) * vec2(0.6, 1.0)) - 0.15 - 0.45 * uWinter + 0.10 * fbm(p0 * 0.9 + 2.0), p0 + live, 2.3, 0.05);
    glaze(c, mix(vec3(1.0), uLav * vec3(0.92, 0.97, 1.05), 0.60), 0.40 * uWinter * wW);
    float wS = wash(length((p0 - vec2(0.60, -0.40)) * vec2(0.6, 1.0)) - 0.12 - 0.40 * uWinter + 0.10 * fbm(p0 * 0.8 + 4.0), p0 - live, 4.1, 0.05);
    glaze(c, mix(vec3(1.0), vec3(0.78, 0.85, 0.98), 0.60), 0.34 * uWinter * wS);
    float wA = wash(length((p0 - vec2(0.62, 0.42)) * vec2(0.75, 1.0)) - 0.12 - 0.42 * uWarm + 0.10 * fbm(p0 * 0.9 + 3.0), p0 + live, 3.1, 0.05);
    glaze(c, mix(vec3(1.0), uLav, 0.60), 0.44 * uWarm * wA);
    float wB = wash(length((p0 - vec2(0.70, -0.48)) * vec2(0.7, 1.0)) - 0.10 - 0.44 * uWarm + 0.10 * fbm(p0 * 0.8 + 9.0), p0 - live, 5.3, 0.05);
    glaze(c, mix(vec3(1.0), uGold, 0.50), 0.44 * uWarm * wB);
    float wC = wash(length((p - rose) * vec2(0.9, 1.0)) - 0.12 - 0.38 * uWarm + 0.12 * fbm(p * 0.9 + 1.0), p + live, 7.7, 0.06);
    glaze(c, mix(vec3(1.0), uPinkB, 0.45), 0.30 * uWarm * wC);
    float wD = wash(length((p0 - vec2(-0.85, 0.48)) * vec2(0.8, 1.0)) - 0.10 - 0.32 * uWarm + 0.10 * fbm(p0 * 0.8 + 5.0), p0, 9.1, 0.05);
    glaze(c, mix(vec3(1.0), uConc, 0.45), 0.36 * uWarm * wD);
    // the wreath: soft blooms of all nine colours round the edge of the page
    if (uWreath > 0.0) {
        for (int i = 0; i < 9; i++) {
            float fi = float(i);
            float ang = radians(90.0 + 40.0 * fi);
            vec2 cc = vec2(cos(ang) * 0.98, sin(ang) * 0.60);
            float wr = wash(length((p0 - cc) * vec2(0.8, 1.0)) - 0.05 - 0.22 * uWreath + 0.08 * fbm(p0 + fi), p0 + live, 30.0 + fi, 0.05);
            glaze(c, mix(vec3(1.0), uHeart[i], 0.45), 0.30 * uWreath * wr);
        }
    }

    // ---- drops of colour landing on the downbeats
    for (int i = 0; i < 8; i++) {
        vec4 d = uDrops[i];
        if (d.z < 0.0 || d.w < 0.0) continue;
        float grow = 0.012 + 0.030 * ss(0.0, 0.9, d.z);
        float fade = 1.0 - 0.55 * ss(1.0, 8.0, d.z);
        vec3 pig = uHeart[int(d.w)];
        float dd = wash(length(p0 - d.xy) - grow, p0, 40.0 + float(i) * 1.3 + d.x * 7.0, 0.004);
        glaze(c, mix(vec3(1.0), pig, 0.75), 0.75 * fade * dd);
    }

    // how far the rose has opened (the stem and leaves stay behind it)
    vec2 q = (p - rose) * vec2(1.0, 1.22);
    float r = length(q), th = atan(q.y, q.x + 1e-7);
    float R = 0.30;
    float rOut = 0.0;
    for (int k = 0; k < 5; k++) {
        float fk = float(k);
        if (uRingP[k] > 0.0) rOut = max(rOut, R * (0.20 + 0.20 * fk) * (0.45 + 0.55 * uRingO[k]) * 0.92 * uRingP[k]);
    }
    float behind = ss(rOut * 0.85, rOut * 1.05, r);

    // ---- stem and leaves
    vec2 sA = rose + vec2(0.01, -0.04), sB = rose + vec2(-0.05, -0.47);
    float stemFront = mix(sA.y + 0.02, sB.y - 0.02, uStem);
    float dStem = max(sdSeg(p, sA, sB) - 0.010, (uStem > 0.0 ? stemFront - p.y : 1.0));
    glaze(c, uGreen, 0.95 * behind * wash(dStem, p, 1.3, 0.004));
    float lf1 = uLeaf1, lf2 = uLeaf2;
    vec2 l1a = rose + vec2(-0.03, -0.31), l1b = rose + mix(vec2(-0.08, -0.33), vec2(-0.27, -0.24), lf1);
    vec2 l2a = rose + vec2(-0.04, -0.36), l2b = rose + mix(vec2(0.0, -0.37), vec2(0.20, -0.30), lf2);
    float dL1 = sdLeaf(p, l1a, l1b, 0.055 * lf1 + 0.001);
    float dL2 = sdLeaf(p, l2a, l2b, 0.050 * lf2 + 0.001);
    glaze(c, uGreen, 0.70 * ss(0.0, 0.2, lf1) * behind * wash(dL1, p, 2.1, 0.004));
    glaze(c, uGreen, 0.70 * ss(0.0, 0.2, lf2) * behind * wash(dL2, p, 2.9, 0.004));
    glaze(c, uGreen * 0.75, 0.5 * lf1 * (1.0 - ss(0.0015, 0.004, sdSeg(p, l1a, l1b))) * step(dL1, 0.0) * behind);
    glaze(c, uGreen * 0.75, 0.5 * lf2 * (1.0 - ss(0.0015, 0.004, sdSeg(p, l2a, l2b))) * step(dL2, 0.0) * behind);

    // ---- the rose: silver and pale violet in winter, the campaign pinks as it warms
    for (int k = 4; k >= 0; k--) {
        float fk = float(k);
        float paint = uRingP[k];
        if (paint <= 0.0) continue;
        float open_ = uRingO[k];
        float m = (k == 0) ? 3.0 : 5.0;
        float off = 0.9 * fk + 0.3;
        float lobe = pow(max(abs(cos(m * (th - off) * 0.5)), 1e-5), 0.55);
        float Rk = R * (0.20 + 0.20 * fk) * (0.45 + 0.55 * open_);
        float edge = Rk * (0.78 + 0.22 * lobe + 0.05 * (fbm(vec2(th * 2.0, fk)) - 0.5));
        float front = r - (0.02 + 1.2 * Rk) * paint;
        float sd = max(r - edge, front);
        vec3 warm = mix(mix(uPinkA, uPinkB, fk / 4.0), uViolet, 0.18 * (1.0 - fk / 4.0));
        vec3 cold = mix(vec3(0.72, 0.70, 0.90), vec3(0.86, 0.86, 0.97), fk / 4.0);
        vec3 pig = mix(cold, warm, uWarm);
        glaze(c, pig, (0.62 - 0.05 * fk) * (1.0 + 0.06 * uBeat) * wash(sd, p, 11.0 + fk * 3.3, 0.004));
        float fold = pow(max(abs(sin(m * (th - off) * 0.5)), 1e-5), 30.0) * step(r, edge) * ss(0.2 * Rk, 0.9 * Rk, r);
        glaze(c, mix(vec3(0.55, 0.52, 0.75), uPinkC, uWarm), 0.35 * fold * ss(0.3, 1.0, paint));
    }
    float a = 0.011 * (0.75 + 0.25 * uRingO[0]);
    float turns = (r / a - (th + PI)) / (2.0 * PI);
    float kk = clamp(floor(turns + 0.5), 0.0, 2.0);
    float dsp = abs(r - a * (th + PI + 2.0 * PI * kk));
    float along = (th + PI + 2.0 * PI * kk) / (6.0 * PI);
    glaze(c, mix(vec3(0.50, 0.46, 0.72), uPinkC, uWarm), 0.55 * (1.0 - ss(0.0015, 0.0040, dsp)) * step(along, uSpiral) * (1.0 - ss(0.04, 0.065, r)) * (0.6 + 0.4 * fbm(p * 6.0)));

    // ---- the nine hearts round the rose
    for (int i = 0; i < 9; i++) {
        float fi = float(i);
        float g = uHeartG[i];
        if (g <= 0.0) continue;
        float ang = radians(196.0 - 26.5 * fi);
        vec2 cpos = rose + vec2(cos(ang) * 0.41, sin(ang) * 0.36 + 0.01);
        float s = 0.040 * (0.35 + 0.65 * min(g, 1.0)) * (1.0 + 0.03 * sin(uT * 1.6 + fi) + 0.05 * uBeat);
        float tilt = 0.25 * sin(fi * 1.7);
        vec2 hp = mat2(cos(tilt), -sin(tilt), sin(tilt), cos(tilt)) * (p - cpos);
        float sd = sdHeart(hp / s + vec2(0.0, 0.55)) * s;
        glaze(c, uHeart[i], 0.85 * wash(sd, p, 20.0 + fi, 0.003));
    }

    // ---- snow over everything (white gouache)
    if (uSnow > 0.0) {
        float sn = snow(p0);
        float sh = snow(p0 + vec2(0.0025, -0.0035));      // a faint cool shadow under each flake
        glaze(c, vec3(0.72, 0.76, 0.90), 0.35 * uSnow * clamp(sh - sn, 0.0, 1.0));
        c = mix(c, vec3(0.995, 0.997, 1.0), 0.95 * uSnow * sn);
    }

    // ---- the words, in ink
    float mv = uTitleS.x;
    vec2 tc = mix(vec2(0.0, 0.29), vec2(0.50, 0.40), mv);
    float tw = mix(1.75, 0.95, mv);
    vec2 tuv = (p0 - tc) / vec2(tw, tw * 0.25) + 0.5;
    ink(c, uTitle, tuv, uNavy, uTitleS.y, uTitleS.z, p0);
    vec2 auv = (p0 - uPhA.zw) / vec2(1.36, 0.68) + 0.5;
    ink(c, uPhraseA, auv, uInkA, uPhA.x, uPhA.y, p0);
    vec2 buv = (p0 - uPhB.zw) / vec2(1.36, 0.68) + 0.5;
    ink(c, uPhraseB, buv, uInkB, uPhB.x, uPhB.y, p0);
    vec2 cuv = (p0 - vec2(uCardS.z, uCardS.w)) / vec2(1.50, 0.375) + 0.5;
    ink(c, uCard, cuv, uNavy, uCardS.x, uCardS.y, p0);

    float v = length((uv - 0.5) * vec2(1.0, 0.85));
    c *= mix(1.0, 0.86, ss(0.45, 0.85, v));
    fragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
}
"""
FS = FS.replace("uniform vec3 uConc,", "uniform vec3 uInkA, uInkB, uConc,")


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

        k = 2 if h > 1500 else 1   # text drawn twice as large for 4K
        self.t_noise = tex(WR.tileable_noise(), repeat=True)
        self.t_paper = tex(WR.paper(w, h))
        self.t_title = tex(WR.text_layer([(WR.TITLE, "cormorant-garamond-latin-700-normal.ttf", 300 * k, 0, 0),
                                          (WR.SUBTITLE, "cormorant-garamond-latin-600-italic.ttf", 118 * k, 0, 10 * k)],
                                         4400 * k, 1100 * k), mip=True)
        self.t_card = tex(WR.text_layer([(PLAN.CARD[0], "cormorant-garamond-latin-600-italic.ttf", 130 * k, 0, 0),
                                         (PLAN.CARD[1], "cormorant-garamond-latin-700-normal.ttf", 170 * k, 0, 6 * k)],
                                        4400 * k, 1100 * k), mip=True)
        self.t_phrase = {}
        for label, lines in PLAN.PHRASES.items():
            spec = [(label.upper(), "jost-latin-500-normal.ttf", 64 * k, 14 * k, 0)]
            spec += [(ln, "cormorant-garamond-latin-700-italic.ttf", 150 * k, 0, (40 * k if i == 0 else 0))
                     for i, ln in enumerate(lines)]
            self.t_phrase[label] = tex(WR.text_layer(spec, 3200 * k, 1600 * k), mip=True)
        units = dict(uNoise=0, uPaper=1, uTitle=2, uPhraseA=3, uPhraseB=4, uCard=5)
        for name, u in units.items():
            self.prog[name].value = u
        self.t_noise.use(0)
        self.t_paper.use(1)
        self.t_title.use(2)
        self.t_card.use(5)
        self.prog["uAspect"].value = w / h
        self.prog["uHeart"].write(np.array([WR.rgb(c) for c in WR.CAMPAIGN], "f4").tobytes())
        for name, v in dict(uConc=WR.CONCESSION, uGreen=WR.INCLUSIVENESS, uPinkA="#C2407F", uPinkB=WR.CONSIDERATION,
                            uPinkC="#9C2F5E", uViolet=WR.ENCOURAGEMENT, uGold=WR.GRATITUDE, uLav="#C9B8F5",
                            uNavy=WR.COMPLIMENT).items():
            self.prog[name].value = WR.rgb(v)
        self.fbo = ctx.simple_framebuffer((w, h), components=3)

    def frame(self, t):
        u = PLAN.state(t)
        pr = self.prog
        for key in ("uWinter", "uWarm", "uWreath", "uSnow", "uStem", "uLeaf1", "uLeaf2", "uSpiral", "uZoom", "uBeat"):
            pr[key].value = float(u[key])
        pr["uT"].value = float(t)
        pr["uPan"].value = tuple(u["uPan"])
        pr["uRingP"].write(np.array(u["uRingP"], "f4").tobytes())
        pr["uRingO"].write(np.array(u["uRingO"], "f4").tobytes())
        pr["uHeartG"].write(np.array(u["uHeartG"], "f4").tobytes())
        pr["uTitleS"].value = tuple(u["uTitleS"])
        pr["uCardS"].value = tuple(u["uCardS"])
        pr["uDrops"].write(np.array(u["uDrops"], "f4").tobytes())
        for slot, unit, ink in (("A", 3, "uInkA"), ("B", 4, "uInkB")):
            ph = u["phrase" + slot]
            if ph is None:
                pr["uPh" + slot].value = (0.0, 0.0, 0.0, 0.0)
                continue
            label, reveal, amount, cx, cy = ph
            self.t_phrase[label].use(unit)
            pr["uPh" + slot].value = (reveal, amount, cx, cy)
            pr[ink].value = WR.rgb(PLAN.INK[label])
        self.fbo.use()
        self.vao.render(self.mg.TRIANGLE_STRIP)
        return self.fbo.read(components=3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", default="out/stills")
    ap.add_argument("--range", nargs=2, type=int, default=None)
    ap.add_argument("--out", default="")
    ap.add_argument("--res", default="4k", choices=sorted(RES))
    ap.add_argument("--fps", type=int, default=FPS)
    ap.add_argument("--crf", default="14")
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
