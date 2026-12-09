"""Live geometry, movement and camera passes for the national procession."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

import numpy as np
from source import proc, root, song, work
from shots import cuts, LAYOUT
from math import sin, pi
import moderngl as gl
from PIL import Image, ImageFilter

here = Path(__file__).resolve().parent
from p3d.api import CameraState


def matrix(eye, aim, fov, roll):
    cam = CameraState(eye, aim, fov=fov, roll=roll)
    rt, up, fw = cam.basis()
    return fw, rt, up, np.tan(np.deg2rad(fov / 2)), cam.proj() @ cam.view()


def setu(program, **values):
    for key, value in values.items():
        if key not in program:
            continue
        if isinstance(value, np.ndarray) and value.ndim == 2:
            program[key].write(np.ascontiguousarray(value.T, "f4"))
        else:
            program[key].value = (
                tuple(value) if isinstance(value, (np.ndarray, tuple, list)) else value
            )


prev = here.parent / "FirstLight"
sys.path.insert(0, str(prev))
from card import text_layer, Cards
from p3d import brand

RNG = np.random.default_rng(3107)
QUAD = "#version 330\nin vec2 polar;out vec2 uv;void main(){uv=polar*.5+.5;gl_Position=vec4(polar,0.,1.);}"
SPRITE = """#version 330
in vec3 tint;in float sparkle;out vec4 pixel;
void main(){vec2 p=gl_PointCoord*2.-1.;float r=dot(p,p);if(r>1.)discard;
 float core=exp(-r*4.7),rays=exp(-abs(p.x)*34.-abs(p.y)*4.1)+exp(-abs(p.y)*38.-abs(p.x)*3.9);
 pixel=vec4(tint*(core+.20*exp(-r*1.9)+sparkle*rays),1.);
}"""
COMMON = """uniform mat4 vp;uniform float now,phase,mirror,height,travel;out vec3 tint;out float sparkle;
vec4 place(vec3 p){p.y*=mirror;return vp*vec4(p,1.);}
float sizeAt(float s,float d){return clamp(height*s/max(.3,d),1.,height*.027);}
"""
BODY = (
    """#version 330
in vec3 grain;in vec4 base;in vec3 dye;
uniform sampler2D cycle;uniform int frames,stepSize;uniform float speed;
"""
    + COMMON
    + """
void main(){int id=gl_VertexID*stepSize;float q=fract(phase*speed+base.w)*float(frames);int j=int(q);
vec3 p=mix(texelFetch(cycle,ivec2(id,j),0).xyz,texelFetch(cycle,ivec2(id,(j+1)%frames),0).xyz,fract(q));
float k=grain.y,edge=grain.z;float cloth=p.y;
p=vec3(-p.x,p.y,-p.z);
vec3 world=base.xyz+p+vec3(0,0,travel);vec4 v=place(world);gl_Position=v;
float flick=pow(.5+.5*sin(now*2.4+k*78.),7.);sparkle=step(.978,k)*flick*.48;
gl_PointSize=sizeAt(max(.016,grain.x*2.1)*(1.+sparkle*1.5),v.w);
vec3 col=mix(dye,vec3(1.,.89,.73),step(1.42,cloth)*.50);
tint=col*(.21+.22*edge+.13*k+.13*flick)*(mirror<0.?.15:1.);
if(v.w<.30)gl_Position=vec4(4,4,4,1);}
"""
)
FLAG = """#version 330
in vec2 cloth;in vec4 inst;uniform sampler2DArray flags; uniform float count;
uniform mat4 vp;uniform float now,phase,mirror,travel;
out vec2 texcoord;flat out float layer;out float fold;
void main(){float u=cloth.x,v=cloth.y;float k=inst.w;float a=6.1*u-3.4*now+.71*k;
float bob=.037*cos(phase*6.283+inst.w*.21);
float cx=.32+1.58*u+.03*sin(a*.6)*u;
vec3 pos=inst.xyz+vec3(cx,3.45-v-.12*u*u+.10*u*sin(a+.5*v)+bob,.12+travel+u*.27*sin(a+.6*v)+.41*u);
pos.y*=mirror;gl_Position=vp*vec4(pos,1);texcoord=cloth;layer=mod(k,count);
fold=.68+.23*cos(a+.62*v)+.09*sin(15.*u+now); }
"""
FLAGFS = """#version 330
in vec2 texcoord;flat in float layer;in float fold;uniform sampler2DArray flags;uniform float mirror;out vec4 pixel;
void main(){vec3 c=texture(flags,vec3(texcoord,layer)).rgb;
float stitch=(1.-smoothstep(.006,.016,min(min(texcoord.x,1.-texcoord.x),min(texcoord.y,1.-texcoord.y))));
pixel=vec4((c*fold*.77+stitch*vec3(.13,.11,.07))*(mirror<0.?.065:1.),1.);}"""
PROP = (
    """#version 330
in vec3 pos,col;in vec2 params;in vec4 base;uniform int kind;uniform float knee,head;
"""
    + COMMON
    + """
void main(){float k=base.w;vec3 p=pos;float gait=sin(phase*6.283+k*6.283);
if(kind==0){p.y+=.027*abs(gait);}
if(kind==1){p+=vec3(.012*gait,head-.077+.026*abs(gait),-.016);if(knee>.5)p=pos+vec3(.0,.045,-.69);}
if(kind==2){float s=clamp(p.z/3.45,0.,1.);p.x+=s*.078*sin(8.*s+now*3.0+k*3.);p.y+=.045*s*(.5+.5*cos(11.*s+now*3.));
p.y*=mix(1.,.67,knee);}
vec4 v=place(p+base.xyz+vec3(0,0,kind<3?travel:0.));gl_Position=v;sparkle=params.y*.35;
gl_PointSize=sizeAt(params.x,v.w);tint=col*(.89+.22*sin(k*7.+now+p.x))*(mirror<0.?.13:1.);
if(v.w<.30)gl_Position=vec4(4,4,4,1);}
"""
)
SKY = """#version 330
in vec2 uv;out vec4 outCol;uniform vec3 eye,fw,up,rt;uniform float ln,t,br;
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){vec2 i=floor(p),v=fract(p);v=v*v*(3.-2.*v);
return mix(mix(hash(i),hash(i+vec2(1,0)),v.x),mix(hash(i+vec2(0,1)),hash(i+1.),v.x),v.y);}
float cloud(vec2 p){return .51*noise(p)+.265*noise(2.05*p)+.15*noise(4.25*p)+.075*noise(8.15*p);}
void main(){vec2 q=uv*2.-1.;vec3 r=normalize(fw+q.x*1.77778*ln*rt+q.y*ln*up);
float az=atan(r.x,-r.z),yy=abs(r.y);vec2 dome=r.xz/(.39+yy);
float haze=exp(-5.1*yy);float neb=cloud(dome*3.75+vec2(t*.002,1.3));
vec3 sky=mix(vec3(.003,.006,.023),vec3(.017,.017,.065),neb);
sky+=haze*mix(vec3(.102,.041,.092),vec3(.29,.104,.119),br)*(.30+.8*neb);
float ridg=.028+.009*sin(az*12.)+.013*noise(vec2(az*31.,.8));
if(yy<ridg)sky*=.24+.18*yy/ridg;
vec3 sun=normalize(vec3(-.3,.090,-1.));float dist=length(vec3(r.x,yy,r.z)-sun);
sky+=vec3(.79,.39,.14)*br*(.105*exp(-dist*8.)+.72*exp(-dist*133.));
if(r.y<0.){float z=eye.y/max(-r.y,.0001);vec2 hit=eye.xz+z*r.xz;
float water=.65*noise(vec2(hit.x*.41,hit.y*2.4+t*.28))+.35*noise(hit*.52);sky*=.56+.30*water;sky+=vec3(.007,.009,.017)*water;}
outCol=vec4(sky,1);}
"""


def vec(a):
    return np.ascontiguousarray(a, "f4")


def buffer(c, data):
    return c.buffer(vec(data).tobytes())


def orient(a, b, u):
    return np.asarray(a) * (1 - u) + np.asarray(b) * u


class Scene:
    def __init__(self, w, h):
        self.w, self.h = w, h
        c = self.c = gl.create_standalone_context(require=330)
        quad = buffer(c, [[-1, -1], [1, -1], [-1, 1], [1, 1]])

        def full(fs):
            p = c.program(vertex_shader=QUAD, fragment_shader=fs)
            return p, c.vertex_array(p, [(quad, "2f", "polar")])

        self.bg, self.bgq = full(SKY)
        grade = (prev / "grade.frag").read_text()
        self.grade, self.gq = full(grade)
        self.hdr = c.texture((w, h), 4, dtype="f2")
        self.hdr.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        self.hdr.repeat_x = self.hdr.repeat_y = False
        self.scene = c.framebuffer([self.hdr], c.depth_renderbuffer((w, h)))
        self.out = c.framebuffer([c.texture((w, h), 3)])
        self.body = c.program(vertex_shader=BODY, fragment_shader=SPRITE)
        meshVS = (
            BODY.replace("in vec3 grain;", "in float pointId;out vec3 worldP,material;")
            .replace("int id=gl_VertexID*stepSize", "int id=int(pointId)")
            .replace("float k=grain.y,edge=grain.z;", "float k=0.,edge=0.;")
            .replace("grain.x*2.1", ".025")
            .replace("vec4 v=place(world);", "worldP=world;material=dye;vec4 v=place(world);")
        )
        meshFS = """#version 330
  in vec3 worldP,material;uniform float mirror;out vec4 pixel;
  void main(){vec3 N=normalize(cross(dFdx(worldP),dFdy(worldP)));float side=abs(dot(N,normalize(vec3(-.45,.65,.60))));
  vec3 silk=material*(.066+.14*side)+vec3(.011,.017,.029);
  pixel=vec4(silk*(mirror<0.?.18:1.),1.);}"""
        self.mesh = c.program(vertex_shader=meshVS, fragment_shader=meshFS)
        self.shells = {}
        self.prop = c.program(vertex_shader=PROP, fragment_shader=SPRITE)
        self.flag = c.program(vertex_shader=FLAG, fragment_shader=FLAGFS)
        # The full cast is staged on both sides of the royal aisle in successive national groups.
        crowd = []
        poles = []
        kings = []
        shades = np.array(
            [
                [0.54, 0.73, 1.0],
                [0.88, 0.68, 0.51],
                [0.64, 0.55, 0.94],
                [0.58, 0.81, 0.89],
                [0.87, 0.63, 0.68],
            ]
        )
        for j in range(40):
            for side in [-1, 1]:
                for col in range(5):
                    x = (
                        side * (4.1 + col * 1.05)
                        + 0.0034 * j * j
                        + 1.15 * sin(j * 0.14)
                        + RNG.uniform(-0.12, 0.12)
                    )
                    y = j * 1.30 + RNG.uniform(-0.08, 0.08)
                    crowd.append(
                        [
                            x,
                            0,
                            y,
                            RNG.random(),
                            *(
                                shades[(j // 5 + col + int(side > 0)) % len(shades)]
                                * RNG.uniform(0.72, 1.06)
                            ),
                        ]
                    )
                    if col == 0 and j % 3 == 0:
                        poles.append([x, 0, y, len(poles)])
        for j in range(6):
            for i, x in enumerate([-1.55, 1.55]):
                kings.append([x, 0, j * 2.70, (0.13 + 0.31 * j + 0.5 * i) % 1, 1.14, 0.67, 0.22])
        self.actors = {}
        for tag, instances, step in [
            ("near", crowd[:120], 1),
            ("far", crowd[120:], 4),
            ("king", kings, 1),
            ("kneel", kings, 1),
        ]:
            file = {"near": "pilgrim", "far": "pilgrim"}.get(tag, tag)
            o = np.load(work / (file + ".npz"))
            xyz = o["xyz"]
            F, P, _ = xyz.shape
            tex = c.texture((P, F), 3, vec(xyz).tobytes(), dtype="f4")
            tex.filter = (gl.NEAREST, gl.NEAREST)
            grain = np.c_[o["size"], o["seed"], o["edge"]][::step]
            inst = buffer(c, instances)
            va = c.vertex_array(
                self.body, [(buffer(c, grain), "3f", "grain"), (inst, "4f 3f /i", "base", "dye")]
            )
            tri = np.load(work / (file + ("-low" if tag == "far" else "") + "-shell.npy"))
            self.shells[tag] = c.vertex_array(
                self.mesh,
                [(buffer(c, np.arange(P)), "f", "pointId"), (inst, "4f 3f /i", "base", "dye")],
                c.buffer(tri.tobytes()),
            )
            self.actors[tag] = (
                tex,
                va,
                F,
                step,
                len(instances),
                len(grain),
                float(np.median(xyz[:, :, 1].max(1))),
            )
        # Flag artwork from the film's 19 national designs is drawn onto a live tessellated cloth.
        layers = np.load(work / "standards.npy")
        self.flagtex = c.texture_array((256, 192, len(layers)), 3, layers.tobytes())
        # The shader cycles poles over the texture's layers, so count the layers themselves.
        self.flag_layers = len(layers)
        self.flagtex.build_mipmaps()
        self.flagtex.repeat_x = self.flagtex.repeat_y = False
        ux, vy = np.meshgrid(np.linspace(0, 1, 39), np.linspace(0, 1, 13))
        uvid = np.c_[ux.ravel(), vy.ravel()]
        idx = np.arange(13 * 39).reshape(13, 39)
        a = idx[:-1, :-1].ravel()
        tri = np.stack([a, a + 1, a + 39, a + 1, a + 40, a + 39], 1).astype("i4")
        self.poles = poles
        self.kings = kings
        self.flags = c.vertex_array(
            self.flag,
            [(buffer(c, uvid), "2f", "cloth"), (buffer(c, poles), "4f /i", "inst")],
            c.buffer(tri.tobytes()),
        )

        def props(a, inst):
            return c.vertex_array(
                self.prop,
                [
                    (buffer(c, a), "3f 3f 2f", "pos", "col", "params"),
                    (buffer(c, inst), "4f /i", "base"),
                ],
            )

        poleline = np.c_[np.full(210, 0.32), np.linspace(0.67, 3.50, 210), np.full(210, 0.12)]
        self.staff = props(
            np.c_[
                poleline, np.tile([0.97, 0.65, 0.22], (210, 1)), np.full(210, 0.031), np.zeros(210)
            ],
            poles,
        )
        crown = proc.Crowns(None, None)
        P = np.vstack([crown.C, crown.T, crown.J])
        colour = np.vstack(
            [
                np.tile([1.28, 0.75, 0.19], (len(crown.C), 1)),
                np.tile([1.42, 1.17, 0.69], (len(crown.T), 1)),
                crown.JC,
            ]
        )
        self.crown = props(
            np.c_[P, colour, np.full(len(P), 0.021), RNG.random(len(P)) ** 8],
            [k[:4] for k in kings],
        )
        trains = proc.KingTrains()
        self.capes = []
        # The original 3.6 metre trains and their actual embroidered edges.
        for i, k in enumerate(kings):
            P = trains._shape(i, 152.7) - proc.king_base(i, 152.7)
            colour = np.tile(trains.col[i], (len(P), 1))
            colour[trains.edge | trains.emb] = [1.1, 0.68, 0.20]
            self.capes.append(
                props(
                    np.c_[P, colour, np.where(trains.edge, 0.043, 0.062), RNG.random(len(P)) ** 8],
                    [k[:4]],
                )
            )
        n = 7100
        az = RNG.uniform(-pi, pi, n)
        el = RNG.uniform(0.018, 1.36, n)
        rr = RNG.uniform(105, 255, n)
        stars = np.c_[rr * np.cos(el) * np.sin(az), rr * np.sin(el), rr * np.cos(el) * np.cos(az)]
        self.stars = props(
            np.c_[
                stars,
                RNG.uniform(0.32, 0.92, (n, 1)) * [0.86, 0.87, 1.0],
                RNG.uniform(0.07, 0.40, n),
                RNG.random(n) ** 5,
            ],
            [[0, 0, 0, 0]],
        )
        self.zion = props(np.load(work / "zion.npy"), [[0, 0, 0, 0]])
        # Small moving lights at water level give the stride a stationary scale reference.
        n = 4200
        az = RNG.uniform(0, 2 * np.pi, n)
        r = RNG.uniform(5, 82, n)
        sea = np.c_[r * np.cos(az), RNG.uniform(-0.015, 0.012, n), r * np.sin(az)]
        self.sea = props(
            np.c_[
                sea,
                RNG.uniform(0.13, 0.39, (n, 1)) * [0.8, 0.65, 0.57],
                RNG.uniform(0.018, 0.065, n),
                RNG.random(n) ** 8,
            ],
            [[0, 0, 0, 0]],
        )
        self.cards = Cards(c, w, h, brand, root)
        font = root / "tools/mgl/type/cormorant-garamond-latin-600-italic.ttf"
        for word, width in [
            ("Joy of salvation!", 0.91),
            ("Devotion", 0.69),
            ("Sacrifice", 0.68),
            ("Wondrous love", 0.83),
            ("Oh, the Church of God", 0.76),
        ]:
            im = text_layer(word, font, 118, (255, 243, 219), 0)
            pad = 26
            glowing = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2))
            alpha = Image.new("L", glowing.size)
            alpha.paste(im.getchannel("A"), (pad, pad))
            halo = Image.new("RGBA", glowing.size, (245, 155, 98))
            halo.putalpha(alpha.filter(ImageFilter.GaussianBlur(7)))
            glowing.alpha_composite(halo)
            glowing.alpha_composite(im, (pad, pad))
            tex = c.texture(glowing.size, 4, glowing.tobytes())
            tex.build_mipmaps()
            tex.repeat_x = tex.repeat_y = False
            self.cards.g[word] = tex, glowing.width / glowing.height

    def frame(self, frame, i):
        t = frame / 60
        lo, hi = cuts[i]
        u = (frame - lo) / (hi - lo)
        t0, t1, name, p0, p1, q0, q1, fov, royal = LAYOUT[i]
        u = 0.38 * u + 0.62 * u * u * (3.0 - 2.0 * u)
        eye = orient(p0, p1, u)
        aim = orient(q0, q1, u)
        # Track at walking speed. The field moves underneath the ranks while individual steps carry through.
        travel = -(t - t0) * (0.07 if royal and t > 159 else 1.15)
        eye[2] += travel
        aim[2] += travel
        eye[0] += 0.24 * sin(u * pi)
        look = matrix(eye, aim, fov, (1.4 if i % 2 else -1.4) * sin(pi * u))
        fw, rt, up, ln, vp = look
        phase = float(np.interp(t, song.BEATS, np.arange(len(song.BEATS)))) * 0.5
        knee = float(royal and t > 159)
        br = 0.28 + 0.59 * t / 254
        c = self.c
        main = self.scene
        main.use()
        main.depth_mask = True
        main.clear(0, 0, 0, 1, depth=1)
        c.disable(gl.BLEND | gl.DEPTH_TEST)
        setu(self.bg, eye=eye, fw=fw, rt=rt, up=up, ln=ln, t=t, br=br)
        self.bgq.render(gl.TRIANGLE_STRIP)
        c.enable(gl.PROGRAM_POINT_SIZE | gl.BLEND)
        c.blend_func = (gl.ONE, gl.ONE)
        main.depth_mask = False

        def prop(va, n, kind, mirror):
            setu(
                self.prop,
                vp=vp,
                now=t,
                phase=phase,
                mirror=mirror,
                height=float(self.h),
                kind=kind,
                knee=knee,
                head=self.actors["king"][6],
                travel=travel,
            )
            va.render(gl.POINTS, instances=n)

        prop(self.stars, 1, 3, 1.0)
        prop(self.zion, 1, 3, 1.0)
        prop(self.sea, 1, 3, 1.0)
        # Render the reflection below the waterline first, then opaque double-sided cloth and the cast.
        tags = ["far", "near"] + (["kneel" if knee else "king"] if royal else [])
        for m in (-1.0, 1.0):
            main.depth_mask = True
            c.enable(gl.DEPTH_TEST)
            c.disable(gl.BLEND)
            for tag in tags:
                tex, va, F, step, num, count, head = self.actors[tag]
                tex.use(0)
                setu(
                    self.mesh,
                    vp=vp,
                    now=t,
                    phase=phase,
                    mirror=m,
                    height=float(self.h),
                    cycle=0,
                    frames=F,
                    speed=0.20 if tag == "kneel" else 1.0,
                    travel=travel,
                )
                self.shells[tag].render(instances=num)
            self.flagtex.use(0)
            setu(
                self.flag,
                vp=vp,
                now=t,
                phase=phase,
                mirror=m,
                flags=0,
                count=float(self.flag_layers),
                travel=travel,
            )
            self.flags.render(instances=len(self.poles))
            main.depth_mask = False
            c.enable(gl.BLEND)
            c.blend_func = (gl.ONE, gl.ONE)
            for tag in tags:
                tex, va, F, step, num, count, head = self.actors[tag]
                tex.use(0)
                setu(
                    self.body,
                    vp=vp,
                    now=t,
                    phase=phase,
                    mirror=m,
                    height=float(self.h),
                    cycle=0,
                    frames=F,
                    stepSize=step,
                    speed=1.0 if not knee or tag != "kneel" else 0.20,
                    travel=travel,
                )
                va.render(gl.POINTS, vertices=count, instances=num)
            prop(self.staff, len(self.poles), 0, m)
            if royal:
                prop(self.crown, len(self.kings), 1, m)
                for va in self.capes:
                    prop(va, 1, 2, m)
        main.depth_mask = True
        self.hdr.build_mipmaps()
        self.out.use()
        c.disable(gl.DEPTH_TEST | gl.BLEND)
        self.hdr.use(0)
        setu(
            self.grade,
            frameTex=0,
            T=t,
            screenH=float(self.h),
            dawn=0.49 + 0.24 * br,
            energy=0.65,
            day=0.0,
            card=0.0,
        )
        self.gq.render(gl.TRIANGLE_STRIP)
        c.enable(gl.BLEND)
        c.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)

        def smooth(a, b, x):
            q = np.clip((x - a) / (b - a), 0, 1)
            return q * q * (3 - 2 * q)

        for txt, spec, *_ in song.PHRASE_LIST:
            key = " ".join(txt)
            if key not in self.cards.g:
                continue
            a, b, d, e = spec
            x = t - 0.1
            if a <= x <= e:
                op = smooth(a, min(b, a + 0.48), x) * (1 - smooth(d, e, x))
                wid = {
                    "Joy of salvation!": 1.04,
                    "Sacrifice": 0.77,
                    "Devotion": 0.78,
                    "Wondrous love": 0.89,
                    "Oh, the Church of God": 0.84,
                }[key]
                self.cards.show(key, (0, 0.54), wid, op, smooth(a, b, x), True)

    def still(self):
        return Image.frombytes(
            "RGB", (self.w, self.h), self.out.read(components=3, alignment=1)
        ).transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def main():
    proof = "--proof" in sys.argv
    f = Scene(960, 540) if proof else Scene(1920, 1080)
    if proof:
        sheet = Image.new("RGB", (1080, 4 * 202))
        for i, (a, b) in enumerate(cuts):
            f.frame((a + b) // 2, i)
            im = f.still()
            im.save(work / f"view-{i}.jpg", quality=92)
            sheet.paste(im.resize((360, 202)), (i % 3 * 360, i // 3 * 202))
        sheet.save(work / "views.jpg", quality=93)
        return
    enc = native_library()

    # Render and map are staged and renamed together, so a failed run leaves neither a
    # truncated inserts.mp4 nor a map that describes a different render.
    dest = work / "inserts.mp4"
    dest_map = work / "insert-map.i32"
    staged = work / "inserts.wip.mp4"
    staged_map = work / "insert-map.wip.i32"
    staged.unlink(missing_ok=True)
    staged_map.unlink(missing_ok=True)
    try:
        require_success(enc.startFilm(bytes(staged), 1920, 1080), "startFilm")
        lookup = np.full(16500, -1, "i4")
        idx = 0
        for i, (a, b) in enumerate(cuts):
            for n in range(a, b):
                f.frame(n, i)
                require_success(enc.submitFilmFrame(f.out.glo), "submitFilmFrame")
                lookup[n] = idx
                idx += 1
            print("Rendered", LAYOUT[i][2], b - a, flush=True)
        require_success(enc.endFilm(), "endFilm")
        lookup.tofile(staged_map)
        dest_map.unlink(missing_ok=True)
        staged.replace(dest)
        staged_map.replace(dest_map)
    finally:
        staged.unlink(missing_ok=True)
        staged_map.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
