"""Typeset the animated bookends using the approved concert title and pastel campaign lockups."""

import os
import numpy as np
from PIL import Image, ImageFont, ImageDraw
import moderngl as gl
from pathlib import Path


def smooth(a, b, t):
    u = float(np.clip((t - a) / (b - a), 0, 1))
    return u * u * (3 - 2 * u)


def win(t, a, b, c, d):
    return smooth(a, b, t) * (1 - smooth(c, d, t))


def text_layer(text, fontfile, size, color, gap=0):
    f = ImageFont.truetype(str(fontfile), size)
    chars = list(text)
    advances = [f.getlength(c) for c in chars]
    w = int(sum(advances) + gap * (len(chars) - 1)) + 20
    box = f.getbbox(text)
    h = box[3] - box[1] + 18
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    x = 10
    for ch, advance in zip(chars, advances):
        d.text((x, 9 - box[1]), ch, font=f, fill=(*color, 255), stroke_width=0)
        x += advance + gap
    return im


class Cards:
    def __init__(self, C, W, H, brand, root):
        self.radiant = bool(os.environ.get("FIRST_LIGHT_RADIANCE"))
        self.C, self.W, self.H = C, W, H
        vs = """#version 330
  in vec2 pt;uniform vec2 at,extent;out vec2 uv;void main(){uv=pt*.5+.5;gl_Position=vec4(at+pt*extent,0.,1.);}"""
        fs = """#version 330
  in vec2 uv;out vec4 ink;uniform sampler2D glyph;uniform float opacity,form,t,shadow;
  void main(){vec4 col=texture(glyph,vec2(uv.x,1.-uv.y));float h=fract(sin(dot(floor(uv*vec2(700.,220.)),vec2(12.9898,78.233)))*43758.5453);
   float front=form*1.43-uv.x*.26-h*.14;
   float k=smoothstep(0.,.11,front);float spark=(1.-smoothstep(.03,.20,front))*k;
   ink=vec4(mix(col.rgb+vec3(1.,.81,.48)*spark,vec3(.035,.035,.09),shadow),col.a*opacity*k);}"""
        # The promo's nine translucent expression hearts drift at the edges of the bright end card.
        hv = """#version 330
  in vec4 life;uniform float t,height,opacity;out float fade;out vec3 tint;
  void main(){float side=life.x<.5?-1.:1.;float rate=.010+life.y*.014;
   float a=fract(life.z+t*rate);float x=side*(.62+.45*fract(life.x*2.)+.034*sin(t*.17+life.z*21.));
   gl_Position=vec4(x,-1.14+2.38*a,0.,1.);gl_PointSize=height*(.012+.027*life.w);
   tint=mix(vec3(.91,.52,.65),vec3(.56,.71,.95),life.y);if(life.z>.68)tint=vec3(.94,.77,.49);
   fade=opacity*(.23+.34*life.w)*smoothstep(0.,.14,a)*(1.-smoothstep(.86,1.,a));}"""
        hf = """#version 330
  in vec3 tint;in float fade;out vec4 col;
  void main(){vec2 p=(gl_PointCoord-.5)*2.65;p.y=-p.y+.16;float q=dot(p,p)-.80;
   float f=q*q*q-p.x*p.x*p.y*p.y*p.y;float mask=1.-smoothstep(-.022,.022,f);col=vec4(tint,fade*mask);}"""
        self.hp = C.program(vertex_shader=hv, fragment_shader=hf)
        self.hearts = C.vertex_array(
            self.hp,
            [
                (
                    C.buffer(np.random.default_rng(6101).random((34, 4), dtype="f4").tobytes()),
                    "4f",
                    "life",
                )
            ],
        )
        self.p = C.program(vertex_shader=vs, fragment_shader=fs)
        self.q = C.vertex_array(
            self.p,
            [
                (
                    C.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes()),
                    "2f",
                    "pt",
                )
            ],
        )
        f = root / "tools/mgl/type"
        roman = f / "cormorant-garamond-latin-600-normal.ttf"
        italic = f / "cormorant-garamond-latin-600-italic.ttf"
        sans = f / "jost-latin-500-normal.ttf"
        bold = Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")
        self.g = {}
        self.glyph_samples = {}
        rng = np.random.default_rng(9672)

        def add(k, im):
            tex = C.texture(im.size, 4, im.tobytes())
            tex.build_mipmaps()
            tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
            tex.repeat_x = tex.repeat_y = False
            self.g[k] = (tex, im.width / im.height)
            if k in ("main", "sub", "song", "song2", "logo"):
                ys, xs = np.where(np.asarray(im)[..., 3] > 128)
                n = min(6000, len(xs))
                ix = rng.choice(len(xs), n, False)
                self.glyph_samples[k] = np.c_[
                    xs[ix] / im.width - 0.5, 0.5 - ys[ix] / im.height, rng.random((n, 3))
                ].astype("f4")

        add("logo", brand.logo_image(height=450, pad=0.035, ss=3))
        for k, txt, font, sz, col, gap in [
            ("eyebrow", "HEALING CONCERT", sans, 56, (244, 206, 147), 9),
            ("main", "The Words of Mother’s Love", roman, 134, (255, 249, 233), 0),
            ("sub", "That Bring Peace", italic, 124, (255, 246, 228), 0),
            ("place", "LAS VEGAS", sans, 52, (248, 215, 169), 12),
            ("song", "Our Mother", roman, 173, (255, 248, 229), 0),
            ("song2", "Saves the World", italic, 154, (254, 240, 215), 0),
            ("ehead", "HEALING CONCERT", sans, 51, (116, 54, 68), 7),
            ("ethe", "The Words of", bold, 76, (33, 39, 65), 0),
            ("emother", "Mother’s Love", bold, 152, (184, 49, 77), -3),
            ("epeace", "That Bring Peace", bold, 101, (28, 46, 79), -1),
            ("eplace", "LAS VEGAS", sans, 49, (94, 54, 74), 8),
        ]:
            add(k, text_layer(txt, font, sz, col, gap))
        add("rule", Image.new("RGBA", (480, 6), (241, 202, 142, 255)))
        add("redrule", Image.new("RGBA", (480, 6), (178, 65, 84, 255)))
        gv = """#version 330
  in vec2 local;in vec3 seed;uniform vec2 at,extent;uniform float scatter,t,px,alpha;out vec3 col;out float glow;
  void main(){float a=seed.x*6.283185;float wave=scatter*scatter;
   vec2 drift=vec2(cos(a)*(.15+.91*seed.y),sin(a)*(.12+.59*seed.y));drift.y+=.12*sin(a*2.+scatter*4.);
   vec2 p=at+extent*local+wave*drift;gl_Position=vec4(p,0.,1.);
   gl_PointSize=max(1.,px*(1.8+6.*pow(seed.z,8.)+11.*pow(seed.z,63.)));
   col=mix(vec3(.45,.68,1.),vec3(1.,.77,.37),seed.x)*alpha*(.62+.38*sin(seed.z*69.+t*2.3));
   glow=step(.94,seed.z);}"""
        gf = """#version 330
  in vec3 col;in float glow;out vec4 c;void main(){vec2 p=gl_PointCoord-.5;float q=exp(-dot(p,p)*43.)+.48*glow*(exp(-abs(p.x)*69.-abs(p.y)*7.)+exp(-abs(p.y)*69.-abs(p.x)*7.));c=vec4(col*q,1.);}"""
        self.gp = C.program(vertex_shader=gv, fragment_shader=gf)
        self.gva = {
            k: C.vertex_array(self.gp, [(C.buffer(a.tobytes()), "2f 3f", "local", "seed")])
            for k, a in self.glyph_samples.items()
        }

    def glints(self, k, y, w, t, scatter, gain):
        if gain < 0.002:
            return
        p = self.gp
        p["at"] = (0.0, y)
        p["extent"] = (w, w * 16 / 9 / self.g[k][1])
        p["scatter"] = scatter
        p["t"] = t
        p["px"] = self.H / 1080.0
        p["alpha"] = gain
        self.C.blend_func = (gl.ONE, gl.ONE)
        self.gva[k].render(gl.POINTS)
        self.C.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)

    def show(self, k, where, width, op, form=1.0, shadow=False):
        if op < 0.002:
            return
        if self.radiant and k == "logo" and where[0] < -0.6:
            where = (-0.855, 1.0 - 963 / 540)
            width = 0.185
            op = min(1.0, op * 1.08)
        t, ratio = self.g[k]
        t.use(0)
        p = self.p
        p["glyph"] = 0
        p["extent"] = (width / 2, width / 2 * 16 / 9 / ratio)
        p["form"] = float(form)
        if shadow:
            p["at"] = (where[0] + 0.0014, where[1] - 0.0026)
            p["opacity"] = op * 0.72
            p["shadow"] = 1.0
            self.q.render(gl.TRIANGLE_STRIP)
        p["at"] = where
        p["opacity"] = op
        p["shadow"] = 0.0
        self.q.render(gl.TRIANGLE_STRIP)

    def paint(self, t):
        C = self.C
        C.enable(gl.BLEND)
        C.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
        opening = win(t, 0.08, 1.3, 5.9, 6.96)
        song = win(t, 6.98, 7.98, 10.93, 11.95)

        def lines(layout, op, form, light):
            for k, y, w in layout:
                self.show(k, (0, y), w, op, form, light)

        if opening:
            f = smooth(0.04, 1.36, t)
            self.show("logo", (0, 0.52), 0.195, opening, f)
            lines(
                [
                    ("eyebrow", 0.298, 0.427),
                    ("main", 0.123, 1.14),
                    ("sub", -0.058, 0.633),
                    ("rule", -0.192, 0.24),
                    ("place", -0.278, 0.219),
                ],
                opening,
                f,
                True,
            )
        if song:
            f = smooth(6.98, 7.95, t)
            self.show("logo", (0, 0.54), 0.17, song * 0.96, f)
            lines(
                [("song", 0.227, 0.76), ("song2", -0.065, 0.95), ("rule", -0.265, 0.255)],
                song,
                f,
                True,
            )
        if t < 11.95:
            is_intro = t < 6.98
            begin = 0.0 if is_intro else 6.98
            end = 6.93 if is_intro else 11.90
            gather = 1.0 - smooth(begin, begin + 1.58, t)
            leave = smooth(end - 0.94, end, t)
            s = max(gather, leave)
            strength = 0.74 * np.sin(np.pi * gather) + 0.80 * np.sin(np.pi * leave)
            layout = (
                [("logo", 0.52, 0.195), ("main", 0.123, 1.14), ("sub", -0.058, 0.633)]
                if is_intro
                else [("logo", 0.54, 0.17), ("song", 0.227, 0.76), ("song2", -0.065, 0.95)]
            )
            for k, y, w in layout:
                self.glints(k, y, w, t, s, strength)
        self.show("logo", (-0.903, -0.855), 0.109, win(t, 11.96, 12.58, 201.0, 202.2) * 0.92)
        end = smooth(207.95, 210.0, t)
        if end > 0.001:
            self.hp["t"] = t
            self.hp["height"] = self.H
            self.hp["opacity"] = end
            self.hearts.render(gl.POINTS)
        rise = smooth(206.75, 210.4, t)
        if t >= 205.1:
            # The globe is in the upper centre of the two hearts. Its screen track lands here.
            self.show(
                "logo",
                (0, 0.49 * rise + 0.012),
                0.42 - 0.125 * rise,
                smooth(205.1, 208.0, t),
                smooth(205.1, 207.55, t),
            )
        if end:
            lines(
                [
                    ("ehead", 0.264, 0.392),
                    ("ethe", 0.101, 0.36),
                    ("emother", -0.088, 0.96),
                    ("epeace", -0.306, 0.75),
                    ("redrule", -0.439, 0.302),
                    ("eplace", -0.526, 0.213),
                ],
                end,
                smooth(208.0, 209.95, t),
                False,
            )
