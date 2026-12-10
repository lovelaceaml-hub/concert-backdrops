"""Sharp lettering laid over a film: titles, the expressions' words, the corner mark.

Lettering is set in blocks. A block is a few lines (words, a thin rule, or a picture such as
the emblem) placed in a 1920 x 1080 design space, whatever size the film is rendered at. Each
block has its own way of arriving and leaving, so no two expressions come in alike:

  write    written from left to right with a light running along the writing edge
  rise     the words come up into place one after another
  drop     the words come down into place one after another
  gather   thousands of fine grains of light fly in and settle into the letters; with "from"
           they start as the letters of another block, so one title turns into the next
  wipe     (leaving) unwritten from left to right
  up       (leaving) the words rise away one after another
  leave    (leaving) the letters break into grains that drift up and go out
  to       (leaving) handed over to the block that gathers from this one

Everything is a plain function of the time, so any part of a film can be rendered on its own.
"""
from pathlib import Path
import numpy as np
import moderngl as gl
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TYPE = Path(__file__).resolve().parent / "type"
FONTS = {"serif": "cormorant-garamond-latin-500-normal", "serif-italic": "cormorant-garamond-latin-500-italic",
         "serif-bold": "cormorant-garamond-latin-600-normal", "serif-bold-italic": "cormorant-garamond-latin-600-italic",
         "sans": "jost-latin-400-normal", "sans-medium": "jost-latin-500-normal"}

PIECE_VERT = """#version 330
uniform vec4 rect; uniform vec2 pivot; uniform float zoom, aspect; out vec2 uv;
void main(){
 const vec2 c[6]=vec2[6](vec2(0,0),vec2(1,0),vec2(1,1),vec2(0,0),vec2(1,1),vec2(0,1));
 uv=c[gl_VertexID]; vec2 p=rect.xy+uv*rect.zw; p=pivot+(p-pivot)*zoom;
 gl_Position=vec4(p.x/(1080.*aspect)*2.-1.,1.-p.y/1080.*2.,0.,1.);
}
"""
PIECE_FRAG = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D tex; uniform int picture;
uniform vec3 colour, glintCol; uniform float alpha, edge, edge0, soft, glint, shadow;
void main(){
 vec4 tx=texture(tex,uv);
 float rv=smoothstep(edge,edge-soft,uv.x)*smoothstep(edge0-soft,edge0,uv.x);
 if(picture==1){o=vec4(tx.rgb*colour*tx.a,tx.a)*alpha*rv; return;}
 if(picture==2){o=vec4(colour*tx.r*alpha,0.); return;}                 // a point of light, added
 float a=tx.r*alpha*rv, sh=tx.g*shadow*alpha*rv;
 float g=exp(-pow((uv.x-edge)/max(soft*1.6,1e-3),2.))*glint;
 o=vec4((colour+glintCol*g*5.)*a,a+sh*(1.-a));
}
"""
GRAIN_VERT = """#version 330
in vec2 a_from; in vec2 a_to; in vec3 a_col; in vec3 a_seed;
uniform float p, span, swirl, px, aspect, leaving, tsec, zoom; uniform vec2 pivot;
out vec3 col; out float a;
void main(){
 float q=clamp((p-a_seed.x*span)/(1.-span),0.,1.);
 float e=mix(q*q*(3.-2.*q),q*q,leaving);
 vec2 d=a_to-a_from; vec2 along=d/max(length(d),1e-3); vec2 across=vec2(-along.y,along.x);
 float ang=a_seed.y*6.2832, bend=sin(3.14159*e);
 vec2 pos=mix(a_from,a_to,e)+(across*sin(ang)+along*cos(ang)*.35)*swirl*(.35+a_seed.z)*bend
   +vec2(sin(tsec*1.3+a_seed.z*40.),cos(tsec*1.1+a_seed.y*40.))*4.*bend;
 pos=pivot+(pos-pivot)*zoom;
 gl_Position=vec4(pos.x/(1080.*aspect)*2.-1.,1.-pos.y/1080.*2.,0.,1.);
 gl_PointSize=max((1.2+2.4*a_seed.z*a_seed.z)*px*(1.+.9*bend),1.);
 float tw=.55+.45*sin(tsec*(3.+5.*a_seed.y)+a_seed.z*50.);
 a=mix(smoothstep(0.,.10,q)*(1.-smoothstep(.84,1.,p)),smoothstep(0.,.06,p)*(1.-smoothstep(.35,1.,q)),leaving)*tw;
 col=a_col;
}
"""
GRAIN_FRAG = """#version 330
in vec3 col; in float a; out vec4 o; uniform float gain;
void main(){vec2 q=gl_PointCoord*2.-1.; float d=exp(-dot(q,q)*2.6)*(1.-smoothstep(.7,1.,dot(q,q)));
 o=vec4(col*d*a*gain,d*a*.25);}
"""

def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)

class Lettering:
    def __init__(self, stage):
        self.stage = stage; C = self.ctx = stage.ctx
        self.k = stage.H / 1080.0; self.aspect = stage.W / stage.H
        self.p_piece = C.program(vertex_shader=PIECE_VERT, fragment_shader=PIECE_FRAG)
        self.p_grain = C.program(vertex_shader=GRAIN_VERT, fragment_shader=GRAIN_FRAG)
        self.quad = C.vertex_array(self.p_piece, [])
        self.fonts = {}
        n = 128; y, x = np.mgrid[0:n, 0:n]; r2 = ((x - n / 2 + .5) ** 2 + (y - n / 2 + .5) ** 2) / (n / 2) ** 2
        dot = np.exp(-r2 * 22) + 0.22 * np.exp(-r2 * 5) * (1 - np.clip(r2, 0, 1))
        self.dot = self._texture((dot * (r2 < 1))[..., None].astype("f4"))
        self.exposure = 1.0

    def _texture(self, a):
        t = self.ctx.texture((a.shape[1], a.shape[0]), a.shape[2], a.astype("f2").tobytes(), dtype="f2")
        t.filter = (gl.LINEAR, gl.LINEAR); t.repeat_x = t.repeat_y = False
        return t

    def font(self, name, size):
        key = (name, round(size * self.k))
        if key not in self.fonts:
            self.fonts[key] = ImageFont.truetype(str(TYPE / (FONTS[name] + ".ttf")), key[1])
        return self.fonts[key]

    # ---- pieces: a word, a rule or a picture, each with its own texture
    def word(self, text, font, size, track=0.0, shadow=True):
        """One word. Returns the piece and how far the pen moves (design pixels)."""
        f = self.font(font, size); k = self.k
        gap = track * size * k
        widths = [f.getlength(ch) for ch in text]
        advance = sum(widths) + gap * len(text)
        pad = int(size * k * 0.75) + 2
        asc, desc = f.getmetrics()
        im = Image.new("L", (int(advance + 2 * pad + size * k * 0.4), asc + desc + 2 * pad), 0)
        d = ImageDraw.Draw(im)
        if track:
            x = pad
            for ch, w in zip(text, widths):
                d.text((x, pad), ch, font=f, fill=255); x += w + gap
        else:
            d.text((pad, pad), text, font=f, fill=255)
        a = np.asarray(im, "f4") / 255
        sh = np.asarray(im.filter(ImageFilter.GaussianBlur(size * k * 0.20)), "f4") / 255 if shadow else a * 0
        sh = np.clip(sh * 2.2, 0, 1)
        return dict(tex=self._texture(np.stack([a, sh], -1)), cover=a, w=im.width / k, h=im.height / k, pad=pad / k,
                    asc=asc / k, kind=0), advance / k

    def rule(self, width, thick=1.6):
        w = int(width * self.k); h = max(int(round(thick * self.k)), 1) + 4
        x = np.linspace(-1, 1, w); a = np.clip((1 - np.abs(x)) * 6, 0, 1)[None, :] * np.ones((h, 1))
        a[:2] = 0; a[-2:] = 0
        return dict(tex=self._texture(np.stack([a, a * 0], -1)), cover=a, w=w / self.k, h=h / self.k, pad=0, asc=0, kind=0)

    def picture(self, rgba, height):
        """A picture with alpha (the emblem), set `height` design pixels tall."""
        a = np.asarray(rgba, "f4") / 255
        lin = np.concatenate([a[..., :3] ** 2.2, a[..., 3:]], -1)
        return dict(tex=self._texture(lin), cover=a[..., 3], rgb=lin[..., :3], w=height * a.shape[1] / a.shape[0], h=height,
                    pad=0, asc=0, kind=1)

    def put(self, piece, x, y, colour=(1, 1, 1), alpha=1.0, edge=9.0, edge0=-9.0, soft=0.05, glint=0.0,
            glint_colour=(1, 1, 1), shadow=0.0, zoom=1.0, pivot=(0, 0), w=None, h=None, kind=None):
        if alpha <= 0.002:
            return
        P = self.p_piece; e = self.exposure
        piece["tex"].use(0)
        P["tex"].value = 0; P["picture"].value = piece["kind"] if kind is None else kind
        P["rect"].value = (x, y, w or piece["w"], h or piece["h"]); P["pivot"].value = tuple(pivot); P["zoom"].value = zoom
        P["aspect"].value = self.aspect; P["colour"].value = tuple(c / e for c in colour); P["alpha"].value = alpha
        P["edge"].value = edge; P["edge0"].value = edge0; P["soft"].value = soft; P["glint"].value = glint
        P["glintCol"].value = tuple(c / e for c in glint_colour); P["shadow"].value = shadow
        self.quad.render(gl.TRIANGLES, vertices=6)

    def light(self, x, y, size, colour, gain=1.0):
        """A small point of light, added to the picture (the pen's light as a line is written)."""
        self.put(dict(tex=self.dot, kind=2, w=size, h=size), x - size / 2, y - size / 2,
                 colour=tuple(c * gain for c in colour), alpha=1.0)

    def grains(self, start, end, colours, seed=1):
        n = len(end); rng = np.random.default_rng(seed)
        x = end[:, 0]; order = (x - x.min()) / max(np.ptp(x), 1e-3)
        seeds = np.stack([0.65 * order + 0.35 * rng.random(n), rng.random(n), rng.random(n)], 1)
        data = np.concatenate([start, end, colours, seeds], 1).astype("f4")
        return self.ctx.vertex_array(self.p_grain, [(self.ctx.buffer(data.tobytes()), "2f 2f 3f 3f", "a_from", "a_to", "a_col", "a_seed")]), n

    def put_grains(self, g, p, t, leaving=0.0, swirl=110.0, span=0.4, gain=1.6, zoom=1.0, pivot=(0, 0)):
        if p <= 0 or p >= 1:
            return
        P = self.p_grain; vao, n = g
        for k, v in dict(p=p, span=span, swirl=swirl, px=self.k, aspect=self.aspect, leaving=leaving, tsec=t, zoom=zoom,
                         pivot=tuple(pivot), gain=gain / self.exposure).items():
            P[k].value = v
        self.ctx.enable(gl.PROGRAM_POINT_SIZE)
        vao.render(gl.POINTS, vertices=n)


class Block:
    """A few lines of lettering with one way of arriving and one of leaving."""
    def __init__(self, L, spec, colours, pictures=None):
        self.L = L; self.spec = spec; self.id = spec.get("id", "")
        self.enter = spec["enter"]; self.exit = spec["exit"]
        self.shadow = spec.get("shadow", 0.55)
        self.items = []          # piece, x, y, colour, line number, order, line left, line width
        ax, ay = spec["at"]; align = spec.get("align", "center")
        y = ay; order = 0
        for li, line in enumerate(spec["lines"]):
            y += line.get("space", 0)
            col = colours[line.get("colour", "cream")]
            if "picture" in line:
                pc = L.picture(pictures[line["picture"]], line["height"])
                x0 = ax - (pc["w"] / 2 if align == "center" else (pc["w"] if align == "right" else 0)) + line.get("dx", 0)
                self.items.append([pc, x0, y, (1, 1, 1), li, order, x0, pc["w"]]); order += 1
                if not line.get("beside"):
                    y += pc["h"]
                continue
            if "rule" in line:
                pc = L.rule(line["rule"], line.get("thick", 1.6))
                x0 = ax - (pc["w"] / 2 if align == "center" else (pc["w"] if align == "right" else 0))
                self.items.append([pc, x0, y, col, li, order, x0, pc["w"]]); order += 1
                y += pc["h"] + 2
                continue
            size = line["size"]; font = line.get("font", "serif"); track = line.get("track", 0.0)
            f = L.font(font, size); space = f.getlength(" ") / L.k + track * size
            words = [L.word(w, font, size, track) for w in line["text"].split(" ")]
            width = sum(adv for _, adv in words) + space * (len(words) - 1) - track * size
            x = ax - (width / 2 if align == "center" else (width if align == "right" else 0)) + line.get("dx", 0)
            x0 = x
            for pc, adv in words:
                self.items.append([pc, x - pc["pad"], y - pc["pad"], col, li, order, x0, width]); order += 1
                x += adv + space
            y += size * line.get("leading", 1.16)
        self.count = order; self.lines = len(spec["lines"])
        xs = [it[1] for it in self.items] + [it[1] + it[0]["w"] for it in self.items]
        ys = [it[2] for it in self.items] + [it[2] + it[0]["h"] for it in self.items]
        self.box = (min(xs), min(ys), max(xs), max(ys))
        self.pivot = ((self.box[0] + self.box[2]) / 2, (self.box[1] + self.box[3]) / 2)
        self._g = {}

    def points(self, n, seed=3):
        """Places on the letters (design pixels) and their colours, for the grains."""
        rng = np.random.default_rng(seed)
        weights = np.array([it[0]["cover"].sum() * (it[0]["w"] / it[0]["cover"].shape[1]) ** 2 for it in self.items])
        share = rng.multinomial(n, weights / weights.sum())
        P, Cc = [], []
        for it, m in zip(self.items, share):
            if m == 0:
                continue
            pc = it[0]; cov = pc["cover"]; flat = cov.ravel() / cov.sum()
            idx = rng.choice(cov.size, m, p=flat); py, px = np.divmod(idx, cov.shape[1])
            sx = pc["w"] / cov.shape[1]
            P.append(np.stack([it[1] + (px + rng.random(m)) * sx, it[2] + (py + rng.random(m)) * sx], 1))
            Cc.append(pc["rgb"][py, px] * 1.15 if "rgb" in pc else np.tile(np.asarray(it[3], "f8"), (m, 1)))
        return np.concatenate(P), np.concatenate(Cc)

    def _grains(self, kind, blocks):
        if kind in self._g:
            return self._g[kind]
        L = self.L; n = self.spec.get("grains", 9000); rng = np.random.default_rng(len(self.id) + 17)
        here, cols = self.points(n)
        if kind == "gather":
            src = self.enter.get("from")
            if src:
                start, cols0 = blocks[src].points(n, seed=5)
                o1 = np.argsort(start[:, 0] + rng.normal(0, 60, n)); o2 = np.argsort(here[:, 0] + rng.normal(0, 60, n))
                s = np.empty_like(start); s[o2] = start[o1]; c = np.empty_like(cols0); c[o2] = cols0[o1]
                g = L.grains(s, here, 0.5 * c + 0.5 * cols)
            else:
                ang = rng.uniform(0, 6.283, n); far = rng.uniform(140, 520, n) * self.enter.get("spread", 1.0)
                origin = np.asarray(self.enter.get("origin", here.mean(0)))
                start = 0.5 * here + 0.5 * origin + np.stack([np.cos(ang), np.sin(ang) * 0.6], 1) * far[:, None]
                g = L.grains(start, here, cols)
        else:
            drift = np.stack([rng.normal(40, 150, n), -rng.uniform(160, 520, n)], 1)
            g = L.grains(here, here + drift, cols)
        self._g[kind] = g
        return g

    def draw(self, t, blocks):
        L = self.L; en, ex = self.enter, self.exit
        t0, d0 = en["t"], en.get("takes", 1.5); t1, d1 = ex["t"], ex.get("takes", 1.2)
        if t < t0 or t > t1 + d1:
            return
        life = (t - t0) / max(t1 + d1 - t0, 1e-3)
        zoom = 1.0 + self.spec.get("grow", 0.03) * life
        pin, pout = (t - t0) / d0, (t - t1) / d1
        glint_colour = self.spec.get("_glint", (1, 0.85, 0.6))
        sty_in, sty_out = en["style"], ex["style"]
        step_in = en.get("step", 0.55); lines = max(self.lines, 1)
        for pc, x, y, col, li, order, lx, lw in self.items:
            alpha, edge, edge0, glint, dy, soft = 1.0, 9.0, -9.0, 0.0, 0.0, 0.05
            if pin < 1:
                if sty_in == "write":
                    # the lines are written one after another, overlapping a little
                    each = 1.0 / (1 + (lines - 1) * step_in); q = (pin - li * step_in * each) / each
                    pen = lx - 30 + (lw + 60) * ease(q) if q > 0 else lx - 60
                    soft = 26.0 / pc["w"]; edge = (pen - x) / pc["w"]; glint = 1.0 if 0 < q < 1 else 0.0
                    if q <= 0:
                        alpha = 0
                elif sty_in in ("rise", "drop"):
                    lag = en.get("lag", 0.5) / max(self.count - 1, 1)
                    q = ease((pin - order * lag) / (1 - en.get("lag", 0.5)))
                    alpha = q; dy = (1 - q) * en.get("far", 46) * (1 if sty_in == "rise" else -1)
                elif sty_in == "gather":
                    alpha = ease((pin - 0.70) / 0.30)
            if pout > 0:
                if sty_out == "wipe":
                    q = ease(pout); pen = self.box[0] - 30 + (self.box[2] - self.box[0] + 60) * q
                    soft = 26.0 / pc["w"]; edge0 = (pen - x) / pc["w"]
                elif sty_out == "up":
                    lag = ex.get("lag", 0.5) / max(self.count - 1, 1)
                    q = ease((pout - order * lag) / (1 - ex.get("lag", 0.5)))
                    alpha *= 1 - q; dy = -q * ex.get("far", 60)
                elif sty_out == "leave":
                    alpha *= 1 - ease(pout / 0.22)
                elif sty_out == "to":
                    alpha *= 1 - ease(pout / 0.6)
            L.put(pc, x, y + dy, colour=col, alpha=alpha, edge=edge, edge0=edge0, soft=soft, glint=glint,
                  glint_colour=glint_colour, shadow=self.shadow if pc["kind"] == 0 else 0.0, zoom=zoom, pivot=self.pivot)
        if pin < 1 and sty_in == "write":
            each = 1.0 / (1 + (lines - 1) * step_in)
            for li in range(lines):
                q = (pin - li * step_in * each) / each
                row = [it for it in self.items if it[4] == li]
                if 0 < q < 1 and row and row[0][0]["kind"] == 0:
                    pc, x, y, col, _, _, lx, lw = row[0]
                    pen = lx - 30 + (lw + 60) * ease(q)
                    px = self.pivot[0] + (pen - self.pivot[0]) * zoom
                    py = self.pivot[1] + (y + pc["pad"] + pc["asc"] * 0.62 - self.pivot[1]) * zoom
                    s = en.get("pen", 1.0) * (0.6 + 0.4 * np.sin(q * np.pi))
                    L.light(px, py, 150 * s + pc["asc"] * 1.2, glint_colour, 1.5 * np.sin(q * np.pi) ** 0.5)
        if pin < 1 and sty_in == "gather":
            L.put_grains(self._grains("gather", blocks), pin, t, 0.0, swirl=en.get("swirl", 120.0), zoom=zoom, pivot=self.pivot)
        if 0 < pout < 1 and sty_out == "leave":
            L.put_grains(self._grains("leave", blocks), pout, t, 1.0, swirl=ex.get("swirl", 60.0), zoom=zoom, pivot=self.pivot)
