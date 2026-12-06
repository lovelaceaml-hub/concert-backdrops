"""Shot kit: real-time style 3D on the CPU. Headless ModernGL over EGL (Mesa llvmpipe),
piped to FFmpeg. A scene builds meshes with the helpers here, draws them into the stage,
and the stage does the lens (focus blur), the glow, the grade and the encode.

One frame is `subframes` renders spread over the open shutter, so moving things blur.
Colour is linear and unclamped until the grade; alpha carries the distance from the lens.
"""
import argparse, json, math, subprocess, time
from pathlib import Path
import numpy as np
import moderngl as gl
from PIL import Image

HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------------ command line

def options(name):
    p = argparse.ArgumentParser(description=f"Render the '{name}' shot.")
    p.add_argument("output", type=Path)
    p.add_argument("--preset", type=Path, default=HERE / "presets" / f"{name}.json")
    p.add_argument("--size", default=None, help="WIDTHxHEIGHT, default from the preset")
    p.add_argument("--fps", type=int, default=None)
    p.add_argument("--still", type=float, default=None, help="save one frame at this second")
    p.add_argument("--sheet", default=None, help="comma list of seconds: save a sheet of frames")
    p.add_argument("--start", type=float, default=0.0)
    p.add_argument("--seconds", type=float, default=None)
    p.add_argument("--subframes", type=int, default=None)
    p.add_argument("--frames", default=None, help="FIRST:END, frame numbers of the whole film, for a part of it")
    a = p.parse_args()
    cfg = json.loads(a.preset.read_text())
    out = cfg["output"]
    if a.size:
        out["size"] = [int(v) for v in a.size.split("x")]
    if a.fps:
        out["fps"] = a.fps
    if a.subframes:
        out["subframes"] = a.subframes
    return a, cfg

# ------------------------------------------------------------------ small maths

def unit(v):
    v = np.asarray(v, dtype="f8")
    return v / np.linalg.norm(v)

def smooth(a, b, x):
    x = np.clip((x - a) / (b - a), 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)

def _pchip(ts, ys, t):
    """Smooth curve through the keys that never overshoots them."""
    ts = np.asarray(ts, "f8"); ys = np.asarray(ys, "f8")
    if ys.ndim == 1:
        ys = ys[:, None]
    n = len(ts)
    if n == 1:
        return ys[0]
    h = np.diff(ts)[:, None]
    d = np.diff(ys, axis=0) / h
    m = np.zeros_like(ys)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        both = d[i - 1] * d[i] > 0
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        with np.errstate(divide="ignore", invalid="ignore"):
            hm = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
        m[i] = np.where(both, hm, 0.0)
    t = float(np.clip(t, ts[0], ts[-1]))
    i = int(np.clip(np.searchsorted(ts, t) - 1, 0, n - 2))
    hh = ts[i + 1] - ts[i]
    s = (t - ts[i]) / hh
    a = 2 * s**3 - 3 * s**2 + 1; b = s**3 - 2 * s**2 + s
    c = -2 * s**3 + 3 * s**2;    e = s**3 - s**2
    return a * ys[i] + b * hh * m[i] + c * ys[i + 1] + e * hh * m[i + 1]

class Track:
    """Keys from a preset: a list of {"t": seconds, name: value or list}."""
    def __init__(self, keys):
        self.keys = sorted(keys, key=lambda k: k["t"])
        self.ts = [k["t"] for k in self.keys]
    def __call__(self, name, t):
        v = _pchip(self.ts, [np.atleast_1d(np.asarray(k[name], "f8")) for k in self.keys], t)
        return v if len(v) > 1 else float(v[0])

class Lens:
    def __init__(self, pos, look, fov, focus, blur, aspect, roll=0.0, near=0.05, far=400.0, jitter=(0, 0)):
        self.pos = np.asarray(pos, "f8"); self.focus = focus; self.blur = blur; self.fov = fov
        f = unit(np.asarray(look, "f8") - self.pos)
        r = unit(np.cross(f, [0, 1, 0])); u = np.cross(r, f)
        if roll:
            c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
            r, u = c * r + s * u, c * u - s * r
        self.f, self.r, self.u = f, r, u
        self.tan = math.tan(math.radians(fov) / 2)
        self.aspect = aspect; self.near = near; self.far = far
        view = np.array([[*r, -r @ self.pos], [*u, -u @ self.pos], [*-f, f @ self.pos], [0, 0, 0, 1]])
        n, z = near, far
        proj = np.array([[1 / (self.tan * aspect), 0, jitter[0], 0], [0, 1 / self.tan, jitter[1], 0],
                         [0, 0, -(z + n) / (z - n), -2 * z * n / (z - n)], [0, 0, -1, 0]])
        self.vp = (proj @ view).T.astype("f4").tobytes()

def lens_at(track, t, aspect, jitter=(0, 0)):
    return Lens(track("pos", t), track("look", t), track("fov", t), track("focus", t), track("blur", t),
                aspect, roll=track("roll", t) if "roll" in track.keys[0] else 0.0, jitter=jitter)

# ------------------------------------------------------------------ meshes
# A mesh is (vertices, triangles). A vertex is 9 floats: position, normal, uv, material.

def _grid(P, UV, mat, wrap=False):
    """Vertices from a grid of points; normals from the grid itself."""
    P = np.asarray(P, "f8"); a, b = P.shape[:2]
    du = np.gradient(P, axis=0) if a > 2 else np.broadcast_to(P[-1] - P[0], P.shape)
    if wrap:
        dv = np.empty_like(P)
        dv[:, 1:-1] = P[:, 2:] - P[:, :-2]
        dv[:, 0] = dv[:, -1] = P[:, 1] - P[:, -2]
    else:
        dv = np.gradient(P, axis=1)
    N = np.cross(du, dv)
    L = np.linalg.norm(N, axis=-1, keepdims=True)
    N = N / np.maximum(L, 1e-12)
    V = np.concatenate([P, N, UV, np.full((a, b, 1), float(mat))], axis=-1).reshape(-1, 9)
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij")
    q = (i * b + j).reshape(-1)
    T = np.stack([q, q + 1, q + b, q + 1, q + b + 1, q + b], axis=-1).reshape(-1, 3)
    return V.astype("f4"), T.astype("i4")

def lathe(pieces, around=48, mat=0, bump=None, outward=True):
    """Turn profiles round the Y axis. `pieces` is a list of (k, 2) arrays of (radius, height);
    each piece is smooth and pieces meet at a sharp edge. `bump(angle, height, radius)` can
    reshape the radius (ribs, flutes). Draw each profile from the bottom up for normals that
    face outward (the surface is on the right of the direction of travel)."""
    out = []
    ang = np.linspace(0, 2 * np.pi, around + 1)
    for prof in pieces:
        prof = np.asarray(prof, "f8")
        r = prof[:, 0][:, None] * np.ones_like(ang)[None]
        y = prof[:, 1][:, None] * np.ones_like(ang)[None]
        if bump is not None:
            r = bump(ang[None] * np.ones_like(r), y, r)
        P = np.stack([r * np.cos(ang), y, r * np.sin(ang)], axis=-1)
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
        UV = np.stack([ang[None] / (2 * np.pi) * np.ones_like(r), run[:, None] * np.ones_like(r)], axis=-1)
        V, T = _grid(P, UV, mat, wrap=True)
        if not outward:
            V[:, 3:6] *= -1
        out.append((V, T))
    return join(out)

def sweep(path, side, up, pieces, mat=0):
    """Carry a cross-section along a path. `side` and `up` are the section's two axes at each
    path point. `pieces` are (k, 2) arrays in (side, up) coordinates; each is smooth."""
    path, side, up = (np.asarray(v, "f8") for v in (path, side, up))
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    centre = np.mean(np.concatenate([np.asarray(p, "f8") for p in pieces]), axis=0)
    out = []
    for prof in pieces:
        prof = np.asarray(prof, "f8")
        P = path[:, None, :] + prof[None, :, 0:1] * side[:, None, :] + prof[None, :, 1:2] * up[:, None, :]
        along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
        UV = np.stack(np.broadcast_arrays(run[:, None], along[None, :]), axis=-1)
        V, T = _grid(P, UV, mat)
        mid = (path[:, None, :] + centre[0] * side[:, None, :] + centre[1] * up[:, None, :])
        mid = np.broadcast_to(mid, P.shape).reshape(-1, 3)
        away = np.einsum("ij,ij->i", V[:, 0:3] - mid, V[:, 3:6])
        V[:, 3:6] *= np.where(away >= 0, 1.0, -1.0)[:, None]
        out.append((V, T))
    return join(out)

def tube(path, radius, sides=8, mat=0):
    """A round tube along a path."""
    path = np.asarray(path, "f8")
    tan = np.gradient(path, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    ref = np.array([0.0, 1.0, 0.0]) if abs(tan[0][1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    side = np.empty_like(path); up = np.empty_like(path)
    s = unit(np.cross(tan[0], ref))
    for i, tg in enumerate(tan):
        s = unit(s - tg * (s @ tg)); side[i] = s; up[i] = np.cross(tg, s)
    a = np.linspace(0, 2 * np.pi, sides + 1)
    rr = np.broadcast_to(np.atleast_1d(radius), (len(path),)) if np.ndim(radius) else None
    ring = np.stack([np.cos(a), np.sin(a)], axis=1)
    if rr is None:
        return sweep(path, side, up, [ring * radius], mat)
    P = path[:, None, :] + rr[:, None, None] * (ring[None, :, 0:1] * side[:, None, :] + ring[None, :, 1:2] * up[:, None, :])
    UV = np.stack(np.broadcast_arrays(np.arange(len(path))[:, None] * 1.0, a[None, :]), axis=-1)
    V, T = _grid(P, UV, mat, wrap=True)
    mid = np.broadcast_to(path[:, None, :], P.shape).reshape(-1, 3)
    away = np.einsum("ij,ij->i", V[:, 0:3] - mid, V[:, 3:6])
    V[:, 3:6] *= np.where(away >= 0, 1.0, -1.0)[:, None]
    return V, T

def sheet(P, mat=0, uv=None, facing=None):
    """A surface from a grid of points. `facing` is a point the normals should look toward."""
    P = np.asarray(P, "f8"); a, b = P.shape[:2]
    if uv is None:
        uv = np.stack(np.meshgrid(np.linspace(0, 1, a), np.linspace(0, 1, b), indexing="ij"), axis=-1)
    V, T = _grid(P, uv, mat)
    if facing is not None:
        to = np.asarray(facing, "f8")[None] - V[:, 0:3]
        V[:, 3:6] *= np.where(np.einsum("ij,ij->i", to, V[:, 3:6]) >= 0, 1.0, -1.0)[:, None]
    return V, T

def quad(p0, p1, p2, p3, mat=0, facing=None):
    P = np.array([[p0, p1], [p3, p2]], "f8")
    return sheet(P, mat, facing=facing)

def box(centre, size, mat=0):
    c = np.asarray(centre, "f8"); h = np.asarray(size, "f8") / 2
    out = []
    for ax in range(3):
        for sg in (-1, 1):
            a, b = [(1, 2), (0, 2), (0, 1)][ax]
            pts = []
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = c.copy(); p[ax] += sg * h[ax]; p[a] += u * h[a]; p[b] += v * h[b]; pts.append(p)
            far = c.copy(); far[ax] += sg * (h[ax] + 1.0)
            out.append(quad(*pts, mat=mat, facing=far))
    return join(out)

def join(meshes):
    vs, ts, n = [], [], 0
    for V, T in meshes:
        vs.append(V); ts.append(T + n); n += len(V)
    return np.concatenate(vs).astype("f4"), np.concatenate(ts).astype("i4")

def move(mesh, offset=(0, 0, 0), turn=0.0, scale=1.0, flip_x=False):
    """A moved copy: scale, turn about Y (degrees), mirror in X, then shift."""
    V, T = mesh[0].copy(), mesh[1]
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for k in (0, 3):
        x, z = V[:, k].copy(), V[:, k + 2].copy()
        V[:, k], V[:, k + 2] = c * x + s * z, -s * x + c * z
        if flip_x:
            V[:, k] *= -1
    V[:, 0:3] = V[:, 0:3] * scale + np.asarray(offset, "f4")
    return V, T

def curve(points, count):
    """A smooth line through a few (x, y) points, resampled to `count` points."""
    pts = np.asarray(points, "f8")
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    s = np.linspace(0, t[-1], count)
    return np.stack([_pchip_many(t, pts[:, k], s) for k in range(pts.shape[1])], axis=1)

def _pchip_many(ts, ys, s):
    return np.array([_pchip(ts, ys, v)[0] for v in s])

# ------------------------------------------------------------------ shader text shared by scenes

NOISE = """
float hash1(float n){return fract(sin(n)*43758.5453123);}
float hash2(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
float hash3(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float noise2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y);}
float noise3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(hash3(i),hash3(i+vec3(1,0,0)),f.x),mix(hash3(i+vec3(0,1,0)),hash3(i+vec3(1,1,0)),f.x),f.y),
            mix(mix(hash3(i+vec3(0,0,1)),hash3(i+vec3(1,0,1)),f.x),mix(hash3(i+vec3(0,1,1)),hash3(i+1.),f.x),f.y),f.z);}
float fbm2(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*noise2(p);p=p*2.03+17.1;a*=.5;}return s;}
float fbm3(vec3 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*noise3(p);p=p*2.03+7.3;a*=.5;}return s;}
"""

SCREEN_VERT = """#version 330
out vec2 uv;
void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0,1);}
"""

_HALF = """#version 330
// Half-size copy that keeps the distance, for the blur.
in vec2 uv; out vec4 o; uniform sampler2D src; uniform vec2 px;
void main(){
 // a pixel whose sums went wrong (not a number, or endless) is left out, so it cannot spread through the blur
 vec4 acc=vec4(0.); float far=1e4;
 for(int i=0;i<4;i++){
  vec4 s=texture(src,uv+px*(vec2(float(i&1),float(i>>1))-.5));
  if(any(isnan(s))||any(isinf(s))) continue;
  acc+=vec4(min(s.rgb,vec3(64.)),1.); far=min(far,s.a);
 }
 o=vec4(acc.rgb/max(acc.a,1.),far);
}"""

_BLUR = """#version 330
// Lens blur at half size: each point spreads into a disc as wide as it is out of focus.
in vec2 uv; out vec4 o; uniform sampler2D src; uniform vec2 px; uniform float focus,blur,maxr,spin;
float coc(float d){return min(abs(d-focus)/max(d,.05)*blur,maxr);}
void main(){
 vec4 c0=texture(src,uv); float r0=coc(c0.a);
 vec3 acc=c0.rgb; float w=1.,near=0.;
 for(int i=0;i<44;i++){
  float fi=float(i)+.5; float rad=sqrt(fi/44.)*maxr; float an=fi*2.39996323+spin;
  vec2 off=vec2(cos(an),sin(an))*rad;
  vec4 s=texture(src,uv+off*px);
  float rs=coc(s.a);
  if(s.a>c0.a) rs=min(rs,r0*1.5+.6);          // what is behind does not smear over what is sharp
  float k=smoothstep(rad-1.2,rad+.4,rs);
  k*=1.+.35*smoothstep(.75,1.,rad/max(rs,1e-3));  // a slightly brighter rim, like a real lens
  acc+=s.rgb*k; w+=k; near+=rs*k*step(s.a+.02,c0.a);
 }
 r0=max(r0,near/w*2.);                        // a soft thing in front spreads over what is behind it
 o=vec4(acc/w,r0);
}"""

_MIX = """#version 330
// Sharp where in focus, the half-size blur where not; added into the frame's shutter sum.
in vec2 uv; out vec4 o; uniform sampler2D sharp,soft; uniform float focus,blur,maxr,share;
void main(){
 vec4 a=texture(sharp,uv); vec4 b=texture(soft,uv);
 if(any(isnan(a))||any(isinf(a))) a=vec4(b.rgb,1e4);   // a broken pixel takes its neighbours' colour
 a.rgb=min(a.rgb,vec3(64.));
 float r=min(abs(a.a-focus)/max(a.a,.05)*blur,maxr);
 r=max(r,b.a*.9);
 o=vec4(mix(a.rgb,b.rgb,smoothstep(.6,2.2,r))*share,share);
}"""

_COPY = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D src;
void main(){o=vec4(texture(src,uv).rgb,0.);}"""

_DOWN = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D src; uniform vec2 px; uniform float knee;
void main(){
 vec3 c=texture(src,uv).rgb*.25+(texture(src,uv+px*vec2(-1,-1)).rgb+texture(src,uv+px*vec2(1,-1)).rgb+texture(src,uv+px*vec2(-1,1)).rgb+texture(src,uv+px*vec2(1,1)).rgb)*.1875;
 if(knee>0.){float l=max(c.r,max(c.g,c.b));c*=smoothstep(knee*.5,knee*2.,l);c=min(c,vec3(24.));}
 o=vec4(c,1);
}"""

_UP = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D src,wide; uniform vec2 px; uniform float spread;
void main(){
 vec3 w=(texture(wide,uv+px*vec2(-.5,-.5)).rgb+texture(wide,uv+px*vec2(.5,-.5)).rgb+texture(wide,uv+px*vec2(-.5,.5)).rgb+texture(wide,uv+px*vec2(.5,.5)).rgb)*.25;
 o=vec4(texture(src,uv).rgb+w*spread,1);
}"""

_GRADE = """#version 330
// The grade: exposure, a filmic curve, peaks held to warm cream (never white), vignette, fine grain.
in vec2 uv; out vec4 o; uniform sampler2D src,glow; uniform float exposure,glowAmount,vignette,grain,seed,contrast,saturation;
uniform vec3 tint,peak;
""" + NOISE + """
vec3 film(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){
 vec3 c=texture(src,uv).rgb+texture(glow,uv).rgb*glowAmount;
 vec2 q=uv-.5; c*=1.-vignette*smoothstep(.25,.95,length(q*vec2(1.25,1.)));
 c=film(c*exposure*tint);
 float l=dot(c,vec3(.2126,.7152,.0722));
 c=clamp(mix(vec3(l),c,saturation),0.,1.);   // richer colour can push a dark channel below zero
 c=mix(c,c*c*(3.-2.*c),contrast);
 c*=mix(vec3(1.),peak,smoothstep(.6,1.,l));
 c=pow(c,vec3(1./2.2));
 float g=hash2(gl_FragCoord.xy+seed*61.7)+hash2(gl_FragCoord.xy*1.31+seed*17.3)-1.;
 o=vec4(c+g*grain,1);
}"""

# ------------------------------------------------------------------ the stage

class Stage:
    def __init__(self, cfg):
        o = cfg["output"]
        self.W, self.H = o["size"]
        self.fps = o.get("fps", 60)
        self.subframes = o.get("subframes", 3)
        self.shutter = o.get("shutter", 0.5)
        self.cfg = cfg
        self.ctx = C = gl.create_standalone_context(backend="egl", require=330)
        self.renderer = C.info["GL_RENDERER"]
        W, H = self.W, self.H
        self.k = H / 1080.0
        samples = o.get("samples", 4)
        self.ms_col = C.texture((W, H), 4, samples=samples, dtype="f2")
        self.ms = C.framebuffer([self.ms_col], C.depth_renderbuffer((W, H), samples=samples))
        self.hdr, self.hdr_fbo = self._target(W, H)
        self.mirror_tex = C.texture((W // 2, H // 2), 4, dtype="f2")
        self.mirror_tex.repeat_x = self.mirror_tex.repeat_y = False
        self.mirror = C.framebuffer([self.mirror_tex], C.depth_renderbuffer((W // 2, H // 2)))
        self.half, self.half_fbo = self._target(W // 2, H // 2)
        self.soft, self.soft_fbo = self._target(W // 2, H // 2)
        self.sum, self.sum_fbo = self._target(W, H)
        self.scratch, self.scratch_fbo = self._target(W // 2, H // 2)
        self.levels = []
        w, h = W // 2, H // 2
        for _ in range(6):
            self.levels.append((self._target(w, h), self._target(w, h), (w, h)))
            w, h = max(w // 2, 4), max(h // 2, 4)
        self.final = C.simple_framebuffer((W, H), components=3)
        self.p_half = self.screen(_HALF); self.p_blur = self.screen(_BLUR); self.p_mix = self.screen(_MIX)
        self.p_copy = self.screen(_COPY)
        self.p_down = self.screen(_DOWN); self.p_up = self.screen(_UP); self.p_grade = self.screen(_GRADE)

    def _target(self, w, h):
        tx = self.ctx.texture((w, h), 4, dtype="f2")
        tx.repeat_x = tx.repeat_y = False
        tx.filter = (gl.LINEAR, gl.LINEAR)
        return tx, self.ctx.framebuffer([tx])

    def screen(self, frag):
        prog = self.ctx.program(vertex_shader=SCREEN_VERT, fragment_shader=frag)
        return prog, self.ctx.vertex_array(prog, [])

    def run(self, pass_, target, **values):
        prog, vao = pass_
        target.use()
        put(prog, **values)
        vao.render(vertices=3)

    def add_scratch(self):
        """Add what a scene drew into `scratch` onto the picture (light in the air)."""
        C = self.ctx
        C.enable(gl.BLEND); C.blend_func = (gl.ONE, gl.ONE, gl.ZERO, gl.ONE)
        self.scratch.use(0)
        self.run(self.p_copy, self.hdr_fbo, src=0)
        C.disable(gl.BLEND)

    def mesh(self, prog, mesh, instances=None):
        """A drawable from a mesh; `instances` is (array, format, names...) for per-copy values."""
        V, T = mesh
        content = [(self.ctx.buffer(np.ascontiguousarray(V, "f4").tobytes()), "3f 3f 2f 1f", "pos", "nrm", "st", "mat")]
        if instances is not None:
            data, fmt, *names = instances
            content.append((self.ctx.buffer(np.ascontiguousarray(data, "f4").tobytes()), fmt + "/i", *names))
        return self.ctx.vertex_array(prog, content, index_buffer=self.ctx.buffer(np.ascontiguousarray(T, "i4").tobytes()), skip_errors=True)

    # one frame: scene.draw(stage, lens, t, mirror) fills the picture; scene.air(...) may add to it
    def frame(self, scene, track, t, frame_index=0):
        C = self.ctx; W, H = self.W, self.H; n = self.subframes; k = self.k
        self.sum_fbo.use(); self.sum_fbo.clear(0, 0, 0, 0)
        for s in range(n):
            ts = t + (s + 0.5) / n * self.shutter / self.fps - 0.5 * self.shutter / self.fps
            jit = ((hal(frame_index * n + s, 2) - .5) * 2 / W, (hal(frame_index * n + s, 3) - .5) * 2 / H)
            lens = scene.lens(ts, W / H, jit) if hasattr(scene, "lens") else lens_at(track, ts, W / H, jitter=jit)
            C.enable(gl.DEPTH_TEST); C.disable(gl.BLEND | gl.CULL_FACE)
            if getattr(scene, "mirrored", False):
                self.mirror.use(); self.mirror.clear(0, 0, 0, 1e4, depth=1.0)
                scene.draw(self, lens, ts, -1.0)
                self.mirror_tex.build_mipmaps(); self.mirror_tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
            self.ms.use(); self.ms.clear(0, 0, 0, 1e4, depth=1.0)
            scene.draw(self, lens, ts, 1.0)
            C.disable(gl.DEPTH_TEST | gl.BLEND)
            C.copy_framebuffer(self.hdr_fbo, self.ms)
            if hasattr(scene, "air"):
                scene.air(self, lens, ts)
            self.hdr.use(0)
            self.run(self.p_half, self.half_fbo, src=0, px=(1 / W, 1 / H))
            self.half.use(0)
            blur = lens.blur * 0.01 * H * 0.25      # preset blur: disc width at infinity, % of frame height
            maxr = 20.0 * k                         # largest disc radius, in half-size pixels
            # the blur's pattern of samples turns from sample to sample, which hides it in most pictures; a scene with fine
            # bright detail out of focus (a field of wheat) can set `blur_spin` to hold it still, or the detail boils
            spin = getattr(scene, "blur_spin", None)
            spin = hal(frame_index * n + s, 5) * 6.283 if spin is None else float(spin)
            self.run(self.p_blur, self.soft_fbo, src=0, px=(2 / W, 2 / H), focus=lens.focus, blur=blur, maxr=maxr, spin=spin)
            self.hdr.use(0); self.soft.use(1)
            C.enable(gl.BLEND); C.blend_func = (gl.ONE, gl.ONE)
            self.run(self.p_mix, self.sum_fbo, sharp=0, soft=1, focus=lens.focus, blur=blur, maxr=maxr, share=1.0 / n)
            C.disable(gl.BLEND)
        if hasattr(scene, "over"):                  # sharp things laid over the picture: lettering, a mark
            self.sum_fbo.use(); C.disable(gl.DEPTH_TEST); C.enable(gl.BLEND)
            C.blend_func = (gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
            scene.over(self, t)
            C.disable(gl.BLEND)
        g = self.cfg.get("grade", {})
        # the glow: a few halvings and back up, added softly
        src = self.sum
        for i, ((tx, fb), _, (w, h)) in enumerate(self.levels):
            src.use(0)
            self.run(self.p_down, fb, src=0, px=(1 / w, 1 / h), knee=g.get("glow_from", 1.2) if i == 0 else 0.0)
            src = tx
        wide = self.levels[-1][0][0]
        for (tx, fb), (tx2, fb2), (w, h) in reversed(self.levels[:-1]):
            tx.use(0); wide.use(1)
            self.run(self.p_up, fb2, src=0, wide=1, px=(1 / w, 1 / h), spread=g.get("glow_spread", 0.85))
            wide = tx2
        self.sum.use(0); wide.use(1)
        grade = scene.grade(t) if hasattr(scene, "grade") else {}
        v = {"exposure": 1.0, "glowAmount": g.get("glow", 0.06), "vignette": g.get("vignette", 0.25),
             "grain": g.get("grain", 0.006), "contrast": g.get("contrast", 0.15), "saturation": g.get("saturation", 1.0),
             "tint": tuple(g.get("tint", (1, 1, 1))), "peak": tuple(g.get("peak", (1.0, 0.95, 0.86)))}
        v.update(grade)
        self.run(self.p_grade, self.final, src=0, glow=1, seed=float(frame_index % 997), **v)
        return self.final.read(components=3, alignment=1)

def fractal_noise(shape, slope, seed):
    """Seamless cloud-like noise in 0..1: random values shaped so big features dominate."""
    rng = np.random.default_rng(seed)
    f = np.fft.fftn(rng.standard_normal(shape))
    k = np.sqrt(sum(np.meshgrid(*[np.fft.fftfreq(n) * n for n in shape], indexing="ij")[i] ** 2 for i in range(len(shape))))
    k[(0,) * len(shape)] = 1.0
    v = np.real(np.fft.ifftn(f / k ** slope))
    order = np.argsort(np.argsort(v.ravel()))            # spread the values evenly over 0..1
    return (order / (v.size - 1)).reshape(shape).astype("f4")

def hal(i, base):
    """Halton sequence: well-spread sample offsets."""
    f, r, i = 1.0, 0.0, i + 1
    while i > 0:
        f /= base; r += f * (i % base); i //= base
    return r

def put(prog, **values):
    for name, v in values.items():
        if name not in prog:
            continue
        if isinstance(v, (bytes, bytearray)):
            prog[name].write(v)
        elif isinstance(v, np.ndarray):
            prog[name].write(v.astype("f4").tobytes())
        else:
            prog[name].value = v

def lens_values(lens, mirror=1.0):
    """The values every scene shader needs from the lens."""
    eye = lens.pos.copy(); eye[1] *= mirror
    return {"vp": lens.vp, "eye": tuple(eye), "mirror": mirror, "fw": tuple(lens.f), "rt": tuple(lens.r),
            "up": tuple(lens.u), "tanfov": lens.tan, "aspect": lens.aspect, "realEye": tuple(lens.pos)}

# ------------------------------------------------------------------ render to a file

def render(name, make_scene, stage_type=Stage):
    a, cfg = options(name)
    stage = stage_type(cfg)
    print(stage.renderer, f"{stage.W}x{stage.H} at {stage.fps} fps, {stage.subframes} shutter samples", flush=True)
    t0 = time.monotonic()
    scene = make_scene(stage, cfg)
    track = Track(cfg["camera"])
    print(f"scene built in {time.monotonic() - t0:.1f}s", flush=True)
    W, H = stage.W, stage.H
    def picture(t, i=0):
        return Image.frombytes("RGB", (W, H), stage.frame(scene, track, t, i)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    if a.still is not None or a.sheet:
        # a film name (shot.sh always gives one) becomes a picture name beside it
        if Path(a.output).suffix.lower() not in (".png", ".jpg", ".jpeg"):
            a.output = Path(a.output).with_suffix(".png" if a.still is not None else ".jpg")
    if a.still is not None:
        picture(a.still).save(a.output); print("still:", a.output); return
    if a.sheet:
        times = [float(v) for v in a.sheet.split(",")]
        cols = min(4, len(times)); rows = -(-len(times) // cols)
        big = Image.new("RGB", (W * cols, H * rows))
        for i, t in enumerate(times):
            big.paste(picture(t, i), ((i % cols) * W, (i // cols) * H))
        big.save(a.output, quality=92); print(f"sheet in {time.monotonic() - t0:.1f}s: {a.output}"); return
    seconds = a.seconds if a.seconds is not None else cfg["output"]["seconds"] - a.start
    first = round(a.start * stage.fps); count = round(seconds * stage.fps)
    if a.frames:                                    # a part of the film, by the whole film's frame numbers
        first, end = (int(v) for v in a.frames.split(":")); count = end - first
    ff = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
          "-video_size", f"{W}x{H}", "-framerate", str(stage.fps), "-i", "-", "-an",
          "-vf", "vflip,scale=out_color_matrix=bt709:flags=accurate_rnd",
          "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-preset", "slow", "-crf", "15",
          "-g", str(stage.fps * 2), "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
          "-movflags", "+faststart", str(a.output)]
    enc = subprocess.Popen(ff, stdin=subprocess.PIPE)
    t1 = time.monotonic()
    for i in range(count):
        enc.stdin.write(stage.frame(scene, track, (first + i) / stage.fps, first + i))
        if i % 30 == 0 or i == count - 1:
            print(f"{i + 1}/{count} {time.monotonic() - t1:.1f}s", flush=True)
    enc.stdin.close()
    if enc.wait() != 0:
        raise SystemExit("encode failed")
    spent = time.monotonic() - t1
    print(f"rendered {count} frames in {spent:.1f}s ({spent / count:.2f}s a frame)", flush=True)
