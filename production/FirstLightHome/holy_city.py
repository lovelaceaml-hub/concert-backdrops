"""Score-driven arrival, river passage and coda in the cubic city."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

import os

os.environ["FIRST_LIGHT_RADIANCE"] = "1"
from PIL import Image
import moderngl as gl
import numpy as np
from world import (
    Cards,
    ENV,
    FLUX,
    PEAKS,
    PULSE,
    brand,
    here,
    matrix,
    native,
    phase,
    prod,
    quadvs,
    root,
    setu,
)
import radiant_titles as titles
from city_geometry import geometry
from scipy.interpolate import PchipInterpolator

point_v = """#version 330
in vec3 xyz,tint;in float seed,amount,kind;
uniform mat4 vp;uniform float seconds,beat,glory,cityOn;out vec3 glow;out float crosslight;
void main(){
 vec3 p=xyz;
 float gleam=.71+.29*sin(3.1*seconds+seed*78.);
 float size=1.25+1.35*seed+2.4*pow(seed,13.);
 if(kind>.5 && kind<1.5){
    float front=.5+.5*sin(3.5*p.z-seconds*3.2+2.*p.x);gleam*=.48+1.30*pow(front,4.);
    p.y+=.015*sin(p.z*3.7-seconds*2.2+seed);
 }
 vec4 q=vp*vec4(p,1.);
 gl_Position=q;float star=step(1.5,kind);
 gl_PointSize=clamp(size*clamp((star>.5?36.:18.)/max(1.5,q.w),.57,2.7),1.,12.);
 glow=tint*amount*gleam*mix(cityOn,1.,star)*(.5+.73*seed)*(.72+glory*(.16+pow(seed,6.)*.8));
 if(kind<1.5)glow*=.83+.38*beat*pow(seed,4.);
 crosslight=pow(seed,15.);
}"""
point_f = """#version 330
in vec3 glow;in float crosslight;out vec4 col;
void main(){vec2 v=2.*gl_PointCoord-1.;float r2=dot(v,v);float w=exp(-r2*5.8);
w+=.23*crosslight*(exp(-abs(v.x)*22.-abs(v.y)*3.)+exp(-abs(v.y)*22.-abs(v.x)*3.));
col=vec4(w*glow,1.);}
"""
nova_v = """#version 330
in vec3 dir,origin,tint;in float startTime,reach,tail,light;
uniform mat4 vp;uniform float seconds;out vec3 glow;out float crosslight;
void main(){float age=seconds-startTime;float life=2.5+.15*reach;float run=max(0.,age-.58*tail);
vec3 p=origin+dir*reach*(1.-exp(-run*.90));p.y-=.065*run*run;
gl_Position=vp*vec4(p,1.);float power=smoothstep(0.,.13,run)*(1.-smoothstep(life*.40,life,age))*(1.-.93*tail);
if(age<0.||age>life){gl_Position=vec4(3.,3.,3.,1.);power=0.;}
gl_PointSize=clamp((2.3+4.2*light+3.*(1.-tail))*23./max(3.,gl_Position.w),1.,14.);
glow=mix(tint,vec3(1.55,1.24,.90),.35*(1.-tail)*light)*power*(.67+.8*light);
crosslight=light*(1.-tail);}
"""
solid_v = """#version 330
in vec3 xyz,tint;uniform mat4 vp;out vec3 color,pos;
void main(){gl_Position=vp*vec4(xyz,1.);color=tint;pos=xyz;}"""
solid_f = """#version 330
in vec3 color,pos;out vec4 col;
void main(){
 vec3 N=normalize(cross(dFdx(pos),dFdy(pos)));float column=abs(N.x)>.65?pos.z:pos.x;
 vec2 g=vec2(column*6.5,pos.y*3.65);vec2 ar=abs(fract(g)-.5);
 vec2 tile=fract(g)-.5;
 float border=max(ar.x-.28, max(-tile.y-.37,tile.y+.95*ar.x-.35));
 float pane=1.-smoothstep(-.025,.025,border);
 float filigree=exp(-abs(border)*52.)+.42*exp(-ar.x*62.)*pane;
 float jewel=.5+.5*sin(column*3.7+pos.y*.65);
 float trim=1.-smoothstep(.015,.064,abs(fract(pos.y*1.82)-.5));
 float facet=.57+.43*sin(column*12.7+pos.y*.51+N.x*2.);
 vec3 pearl=mix(vec3(.22,.38,.59),vec3(.98,.71,.34),.5+.5*sin(pos.y*.57+column*.83));
 vec3 light=color*(1.25+facet*1.75)+pane*mix(vec3(.012,.048,.095),vec3(.19,.09,.035),jewel)*(.55+.95*facet)
 +filigree*pearl*(.19+.30*facet)+trim*vec3(.22,.16,.08);
 if(abs(N.y)>.85){vec2 cell=abs(fract(pos.xz*1.87)-.5);
 float seam=1.-smoothstep(.015,.045,min(cell.x,cell.y));
 light=vec3(.080,.065,.062)+seam*vec3(.22,.17,.10)+vec3(.09,.19,.27)*exp(-abs(pos.x)*1.8);}
 col=vec4(light,1.);}"""


def novas():
    rng = np.random.default_rng(921)
    parts = []
    colors = np.array(
        [
            [1.25, 0.43, 0.18],
            [0.17, 1.1, 1.29],
            [1.3, 0.57, 0.92],
            [0.56, 0.33, 1.4],
            [1.35, 0.95, 0.42],
            [0.37, 1.2, 0.72],
        ]
    )
    for j, (sec, origin, reach) in enumerate(
        [
            (191.4, (-4, 4, -1), 4),
            (192.9, (3, 5, -5), 5),
            (195.2, (-6, 7, -4), 8),
            (197.6, (5, 8, -2), 8),
            (198.3, (0, 12, -4.8), 8),
            (200.8, (-7, 8, 4), 8),
            (202.5, (7, 10, -3), 10),
            (205.5, (-6, 13, -5), 11),
            (206.9, (7, 13, -5), 13),
            (207.8, (0, 15.5, -4.8), 18),
            (208.4, (0, 15.5, -4.8), 24),
        ]
    ):
        beat = PEAKS[np.abs(PEAKS - sec * 60) < 42]
        hit = (
            beat[np.argmax(FLUX[beat] / (1.0 + 0.024 * np.abs(beat - sec * 60)))] / 60
            if len(beat)
            else sec
        )
        n = 95 + int(reach * 5)
        dust = 34
        rays = rng.normal(size=(n, 3))
        rays[:, 1] = np.abs(rays[:, 1]) * 0.95 + 0.04
        rays /= np.linalg.norm(rays, axis=1)[:, None]
        speed = rng.uniform(0.58, 1.15, n) * reach
        light = rng.uniform(0.33, 1.0, n)
        rows = np.repeat(rays, dust, axis=0)
        tails = np.tile(np.linspace(0, 1, dust), n)
        rows += rng.normal(0, 0.003, rows.shape) * tails[:, None]
        rgb = colors[(j + rng.choice(3, n, p=[0.70, 0.20, 0.10])) % len(colors)]
        parts.append(
            np.c_[
                rows,
                np.tile(origin, (len(rows), 1)),
                np.repeat(rgb, dust, 0),
                np.full(len(rows), hit),
                np.repeat(speed, dust),
                tails,
                np.repeat(light, dust),
            ]
        )
    return np.ascontiguousarray(np.concatenate(parts), "f4")


def curve(nodes):
    return PchipInterpolator([r[0] for r in nodes], [r[1:] for r in nodes])


arrival = curve(
    [
        (0, 21, 16, 34, 0, 6.4, 0, 45, -3),
        (0.27, 11, 10, 25, 0, 4.1, 2, 48, -1),
        (0.61, 1.3, 3.6, 14, 0, 2.4, 3, 54, 1),
        (0.83, 0.18, 2.05, 8.6, 0, 2.05, 2.0, 57, 0),
        (1, -0.1, 1.82, 5.1, 0, 2.6, -3, 59, 0),
    ]
)
river = curve(
    [
        (0, -0.1, 1.9, 4.7, 0.25, 2.4, -3.7, 58, 0),
        (0.52, 0.35, 2.1, 0.7, -0.15, 3.2, -4.9, 58, 1),
        (1, -0.65, 3.35, -2.2, 0, 7.2, -5.7, 60, -2),
    ]
)
finale = curve(
    [
        (190.333, -1.1, 2.65, 5.3, 0, 4.1, -4.7, 62, 0),
        (193.8, 1.15, 3.9, 0.2, 0, 8.8, -4.8, 66, -2),
        (197.3, 7.8, 11, 4, 0, 8.6, -3.1, 63, 2),
        (202.0, 14, 16.7, 15.7, 0, 8.6, -1.5, 59, 3),
        (207.6, 22, 20.7, 27.6, 0, 8.6, -1.9, 54, -1),
        (211.0, 25, 23, 33.5, 0, 9, -0.8, 54, 0),
        (219.0, 26, 22, 30, -10.0, 8, 5.0, 52, 0),
        (227.0, 28, 23, 31, -12.0, 8, 6, 52, 0),
    ]
)


def run(proof=False):
    W, H = 1920, 1080
    c = gl.create_standalone_context(require=330)
    r = native.Recorder()

    def prog(v, f):
        return c.program(vertex_shader=v, fragment_shader=f)

    def mesh(p, data, fmt, *attrs):
        return c.vertex_array(
            p, [(c.buffer(np.ascontiguousarray(data, "f4").tobytes()), fmt, *attrs)]
        )

    quad = np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]])
    points, tri = geometry()
    pp = prog(point_v, point_f)
    vpnt = mesh(pp, points, "3f 3f f f f", "xyz", "tint", "seed", "amount", "kind")
    ps = prog(solid_v, solid_f)
    building = mesh(ps, tri, "3f 3f", "xyz", "tint")
    pn = prog(nova_v, point_f)
    fire = mesh(
        pn,
        novas(),
        "3f 3f 3f f f f f",
        "dir",
        "origin",
        "tint",
        "startTime",
        "reach",
        "tail",
        "light",
    )
    bg = prog(quadvs, (prod / "FirstLightOverture/aurora.frag").read_text())
    bgq = mesh(bg, quad, "2f", "p")
    grade = (
        (here / "lens.frag")
        .read_text()
        .replace(
            "v*=1.-.13",
            """float arc=angle+.39*br;
 vec3 prism=.55+.45*cos(vec3(0.,2.1,4.2)+arc*2.4);
 float drape=pow(.5+.5*cos(arc*25.+.82*sin(arc*8.)-br*5.),7.);
 v+=glory*(vec3(.004,.006,.024)+prism*(.12+.36*drape)*br*exp(-br*1.55));
 v*=1.-.13""",
        )
        .replace("vec3(.25,.14,.042)", "vec3(.125,.073,.023)")
        .replace("vec3(.60,.29,.085)", "vec3(.47,.25,.070)")
    )
    post = prog(quadvs, grade)
    pq = mesh(post, quad, "2f", "p")
    tex = c.texture((W, H), 3, dtype="f2")
    tex.repeat_x = tex.repeat_y = False
    tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
    scene = c.framebuffer([tex], c.depth_renderbuffer((W, H)))
    out = c.framebuffer([c.texture((W, H), 3)])
    cards = Cards(c, W, H, brand, root)
    titles.book_assets(cards, root)
    titles.block(
        cards,
        "closing",
        [
            ("HEALING CONCERT", "sans", 51),
            ("The Words of", "serif", 92),
            ("Mother’s Love", "serif", 104),
            ("That Bring Peace", "italic", 92),
            ("LAS VEGAS", "sans", 50),
        ],
        root,
        maxw=975,
    )
    titles.sign_assets(cards, root)
    if not proof:
        pp, ps, pn, bg, post = [native.Program(x, r) for x in (pp, ps, pn, bg, post)]
        vpnt, building, fire, bgq, pq = [native.Draw(x, r) for x in (vpnt, building, fire, bgq, pq)]
        tex = native.Tex(tex, r)
        scene, out = native.Target(scene, r), native.Target(out, r)
        cards.C = r
        cards.g = {k: (native.Tex(v, r), asp) for k, (v, asp) in cards.g.items()}
        cards.p = native.Program(cards.p, r)
        cards.q = native.Draw(cards.q, r)
    ctx = c if proof else r
    lib = native_library()

    for shot, a, b in [
        ("arrival", 9090, 9494),
        ("river", 10150, 10394),
        ("finale", 11420, 13620),
        ("bookend", 0, 717),
    ]:
        dest = titles.WORK / f"holy-{shot}.mp4"
        if dest.exists() and not proof:
            continue
        r.buf.clear()
        selects = {
            "arrival": [a, a + 200, b - 1],
            "river": [a, b - 1],
            "finale": [11500, 11820, 12475, 12900, 13590],
            "bookend": [203, 542],
        }
        for n in selects[shot] if proof else range(a, b):
            q = (n - a) / (b - a - 1)
            t = n / 60
            if shot == "arrival":
                pose = arrival(q)
            elif shot == "river":
                pose = river(q)
            elif shot == "finale":
                pose = finale(np.clip(t, 190.333, 227))
            else:
                pose = [46 - 3 * q, 59 - 5 * q, 94 - 3 * q, 0, 0, 0, 57.0, -15.0 + q]
            eye = np.array(pose[:3])
            aim = np.array(pose[3:6])
            fw, rt, up, ln, vp = matrix(eye, aim, *pose[6:])
            book = shot == "bookend"
            end = shot == "finale"
            growth = (0.46 + 1.6 * phase(t, 190.5, 207.9)) if end else 0.28
            scene.use()
            scene.depth_mask = True
            scene.clear()
            ctx.disable(gl.BLEND | gl.DEPTH_TEST)
            setu(
                bg,
                fw=fw,
                rt=rt,
                up=up,
                lens=ln,
                seconds=t,
                wind=0.6,
                breath=0.40 + 0.30 * ENV[n],
                rise=0.57,
                pulse=0.0,
                power=0.68,
                finale=0.0,
                earth=0,
            )
            bgq.render(gl.TRIANGLE_STRIP)
            ctx.enable(gl.DEPTH_TEST)
            if not book:
                setu(ps, vp=vp)
                building.render()
            scene.depth_mask = False
            ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
            ctx.blend_func = (gl.ONE, gl.ONE)
            setu(pp, vp=vp, seconds=t, beat=float(PULSE[n]), glory=growth, cityOn=float(not book))
            vpnt.render(gl.POINTS)
            if end and 190.8 < t < 217:
                setu(pn, vp=vp, seconds=t)
                fire.render(gl.POINTS)
            scene.depth_mask = True
            ctx.disable(gl.BLEND | gl.DEPTH_TEST)
            tex.build_mipmaps()
            out.use()
            tex.use(0)
            focus = np.array([0, 0, 0] if book else [0, 15.55, -4.8])
            clip = vp @ np.r_[focus, 1]
            uv = clip[:2] / max(0.015, clip[3]) * 0.5 + 0.5
            glory = (0.10 + 1.07 * phase(t, 198.0, 207.9)) if end else 0.0
            if end:
                glory *= 1.0 - 0.61 * phase(t, 211.0, 217.0)
            setu(
                post,
                hdr=0,
                t=t,
                light=1.0 + growth * 0.3,
                glory=float(glory),
                beacon=uv,
                distanceToBeacon=float(np.linalg.norm(eye - focus)),
                atCity=0.50 if not book else 0.97,
                beaconPower=float((0.48 + glory) * (0.21 if book else 1.0) * (clip[3] > 0)),
                spark=uv,
                macro=0.0,
                visibility=0.0,
                exposureControl=1.0,
            )
            pq.render(gl.TRIANGLE_STRIP)
            ctx.enable(gl.BLEND)
            ctx.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
            if book:
                k = "event" if t < 7.0 else "song-title"
                begin, finish = (0.0, 7.0) if t < 7 else (7.0, 11.95)
                op = phase(t, begin, begin + 0.74) * (1.0 - phase(t, finish - 0.60, finish))
                cards.show("logo", (0, 0.57), 0.253, op)
                titles.place(cards, k, 960, 820 if k == "event" else 745, op, True)
            elif end and t > 211.2:
                # The musical climax has passed. Let the light linger behind the concert identity.
                op = phase(t, 211.2, 213.5)
                cards.show("logo", (-0.57, 0.62), 0.250, op)
                titles.place(cards, "closing", 84, 725, op)
            else:
                cards.show("logo", (-0.9, -0.85), 0.11, 0.97)
                titles.signature(cards, t)
            if proof:
                Image.frombytes("RGB", (W, H), out.read(components=3)).transpose(
                    Image.Transpose.FLIP_TOP_BOTTOM
                ).resize((960, 540)).save(titles.WORK / f"proof-{n}.jpg", quality=93)
            else:
                r.emit(9)
        if proof:
            continue
        script = titles.WORK / f"holy-{shot}.bin"
        script.write_bytes(r.buf)
        draft = dest.with_suffix(".partial.mp4")
        require_success(lib.playShot(bytes(script), bytes(draft), W, H, out.glo), "playShot")
        draft.replace(dest)
        print(shot, b - a, flush=True)


if __name__ == "__main__":
    run("--proof" in sys.argv)
