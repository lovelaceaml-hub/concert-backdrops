"""Render the eight-second edit handle in the original moving processional scene."""

from pathlib import Path
import subprocess as sp, sys
import numpy as np, moderngl as gl
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parents[2]))
from concert_runtime import require_success

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from registered import song, proc, original_time, writer, buffer, setu, vec
from state_carriage import StateChariot, gold
from horse_walk import Team, TRANS, LIT, assets
from deliver import folder, base

previous = folder / "Almighty God - The Royal Procession 1080p60.mp4"
begin, end = 8922, 9256


class Car(StateChariot):
    def royal_horse(self, *args):
        pass

    def ribbon(self, pts, radius, color, part=0):
        if len(pts) == 5 and pts[-1][2] < -6:
            return
        super().ribbon(pts, radius, color, part)

    def build(self):
        self.carriage()
        self.ribbon([(0, 1.16, -0.91), (0, 1.14, -2.25), (0, 1.05, -4.16)], 0.046, gold)


CV = (
    "#version 330\n"
    + TRANS
    + """
uniform float meters,pitch;in vec3 pos,normal,hue;in vec2 attr;
void main(){local=pos;vec3 q=pos,n=normal;col=hue;metallic=.22+.68*attr.y;
 if(attr.x>.5&&attr.x<2.5){
  float a=-meters/.952;mat2 r=mat2(cos(a),sin(a),-sin(a),cos(a));q.yz=r*(q.yz-vec2(.98,.68))+vec2(.98,.68);n.yz=r*n.yz;
 }else{q.y+=pitch*(q.z-.68);}
 place(q,n);}
"""
)
QUAD = """#version 330
in vec2 p;out vec2 st;void main(){gl_Position=vec4(p,0,1);st=p*.5+.5;}"""
COMP = """#version 330
uniform sampler2D plate,actors,reflection,ground,previous;
uniform float gain,oldLight;in vec2 st;out vec4 pixel;
void main(){
 vec2 flip=vec2(st.x,1.-st.y);vec3 src=texture(plate,flip).rgb;
 vec3 left=texture(previous,flip).rgb;
 // Native crowd-only pass retains the additional kings and all surrounding delegations.
 src+=(1.-src)*left*oldLight;
 float shade=texture(ground,st).r;src*=1.-.40*shade*gain;
 vec4 refl=texture(reflection,st);src=mix(src,refl.rgb,clamp(refl.a*.065*gain,0.,1.));
 vec4 obj=texture(actors,st);float y=dot(src,vec3(.23,.66,.11));
 vec2 d=vec2(.0015,.0025);vec3 halo=vec3(0);
 for(int i=0;i<6;i++){float a=float(i)*1.0472;halo+=texture(actors,st+vec2(cos(a),sin(a))*d).rgb/6.;}
 src+=(1.-src)*max(halo-.14,0.)*.22*gain;
 vec3 lit=obj.rgb+vec3(.108,.072,.110)*smoothstep(.28,.80,y);
 pixel=vec4(mix(src,lit,obj.a*gain*.94),1.);
}"""
SHADOW = """#version 330
uniform mat4 vp;uniform vec3 center;uniform float yaw;uniform vec2 rad;in vec2 p;out vec2 uv;
void main(){uv=p;vec2 off=p*rad;vec2 xz=mat2(cos(yaw),-sin(yaw),sin(yaw),cos(yaw))*off;
 gl_Position=vp*vec4(center+vec3(xz.x,.015,xz.y),1);}"""


class Shot:
    def __init__(self):
        self.c = c = gl.create_standalone_context(require=330)

        def fb():
            return c.framebuffer([c.texture((1920, 1080), 4)], c.depth_renderbuffer((1920, 1080)))

        self.f, self.ref, self.sh, self.out = [fb() for _ in range(4)]
        self.plate = c.texture((1920, 1080), 3)
        self.old = c.texture((1920, 1080), 3)
        self.team = Team(c)
        m = Car()
        m.build()
        self.carprog = c.program(vertex_shader=CV, fragment_shader=LIT)
        self.car = c.vertex_array(
            self.carprog, [(buffer(c, m.v), "3f 3f 3f 2f", "pos", "normal", "hue", "attr")]
        )
        self.lineprog = c.program(
            vertex_shader="#version 330\nuniform mat4 vp;uniform float mirror;in vec3 p;void main(){gl_Position=vp*vec4(p.x,mirror*p.y,p.z,1.);}",
            fragment_shader="#version 330\nuniform float mirror;out vec4 col;void main(){col=vec4(vec3(.43,.32,.21)*(mirror<0.?.43:1.),1.);}",
        )
        self.linebuf = c.buffer(reserve=70000, dynamic=True)
        self.line = c.vertex_array(self.lineprog, [(self.linebuf, "3f", "p")])
        self.shadow = c.program(
            vertex_shader=SHADOW,
            fragment_shader="#version 330\nin vec2 uv;out vec4 col;void main(){col=vec4(.59*exp(-dot(uv,uv)*3.),0,0,1);}",
        )
        corners = buffer(c, [[-1, -1], [1, -1], [-1, 1], [1, 1]])
        self.sq = c.vertex_array(self.shadow, [(corners, "2f", "p")])
        self.comp = c.program(vertex_shader=QUAD, fragment_shader=COMP)
        self.q = c.vertex_array(self.comp, [(corners, "2f", "p")])
        self.front = proc.king_base(0, 148.60)[2]

    def formation(self, n):
        u = (n - begin) / 60.0
        data = []
        lines = []
        shadows = []
        for gi, (x, offset, yaw, v0) in enumerate(
            [(-4.05, 13.0, 0.29, 1.76), (6.0, 24.0, -0.12, 1.61), (-4.8, 41.0, 0.08, 1.68)]
        ):
            meters = v0 * u + 0.035 * u * u
            center = np.array(
                [x - meters * np.sin(yaw), 0.0, self.front + offset - meters * np.cos(yaw)]
            )

            def world(p):
                a, b, d = p
                return center + np.array(
                    [a * np.cos(yaw) + d * np.sin(yaw), b, -a * np.sin(yaw) + d * np.cos(yaw)]
                )

            horses = []
            for j, (side, z, phase) in enumerate(
                [(-1, -3.35, 0.12), (1, -3.37, 0.61), (-1, -6.08, 0.39), (1, -6.06, 0.86)]
            ):
                loc = np.array([side * 0.62, 0, z])
                hc = world(loc)
                cy = self.team.legs(meters, phase + 0.27 * gi)
                pose = self.team.pose(cy)
                horses.append((hc, cy))
                shadows.append((hc, yaw, (0.56, 1.51)))
                # Reins follow the moving bits. Each trace terminates at the breast collar.
                for h in [-1, 1]:
                    mouth = loc + pose[self.team.bit[int(h > 0)]]
                    chest = loc + np.array([h * 0.29, 1.25, -0.57])
                    drawbar = np.array([side * 0.72 + h * 0.10, 1.19, -1.21])
                    for a, b, sag in [
                        (mouth, np.array([side * 0.33, 2.36, 0.04]), 0.25 if j < 2 else 0.33),
                        (chest, drawbar, 0.09),
                    ]:
                        last = world(a)
                        for k in range(1, 10):
                            f = k / 9
                            cur = world(a * (1 - f) + b * f - [0, sag * 4 * f * (1 - f), 0])
                            lines.extend([last, cur])
                            last = cur
                # Grounded hoof shadows follow the actual skinned pose.
                for sx in [-1, 1]:
                    for front in [-1, 1]:
                        ids = (pose[:, 0] * sx > 0) & (pose[:, 2] * front > 0) & (pose[:, 1] < 0.49)
                        if np.any(ids):
                            pt = pose[ids][np.argmin(pose[ids, 1])]
                            shadows.append((world(loc + [pt[0], 0, pt[2]]), yaw, (0.125, 0.20)))
            data.append((center, yaw, meters, horses))
            shadows.append((world([0, 0, 0.53]), yaw, (1.5, 1.43)))
        return data, lines, shadows

    def frame(self, n):
        cam = song.CAMERA.state(original_time(n))
        vp = cam.proj() @ cam.view()
        data, lines, shadows = self.formation(n)
        self.linebuf.write(vec(lines).tobytes())
        c = self.c
        for mirror, dest in [(-1.0, self.ref), (1.0, self.f)]:
            dest.use()
            dest.depth_mask = True
            dest.clear(0, 0, 0, 0, depth=1)
            c.disable(gl.BLEND)
            c.enable(gl.DEPTH_TEST)
            for center, yaw, meters, horses in data:
                setu(
                    self.carprog,
                    vp=vp,
                    eye=cam.pos,
                    center=center,
                    yaw=yaw,
                    meters=meters,
                    pitch=0.005 * np.sin(meters * 6.2),
                    mirror=mirror,
                )
                self.car.render()
                for hc, cy in horses:
                    self.team.draw(vp, cam.pos, hc, yaw, cy, mirror)
            setu(self.lineprog, vp=vp, mirror=mirror)
            self.line.render(gl.LINES, vertices=len(lines))
        self.sh.use()
        self.sh.clear(0, 0, 0, 0)
        c.disable(gl.DEPTH_TEST)
        c.enable(gl.BLEND)
        c.blend_func = gl.ONE, gl.ONE
        for p, yaw, rad in shadows:
            setu(self.shadow, vp=vp, center=p, yaw=yaw, rad=rad)
            self.sq.render(gl.TRIANGLE_STRIP)
        c.disable(gl.BLEND)
        self.flatten(min(1.0, (n - begin + 1) / 8, (end - n) / 9))

    def flatten(self, g):
        self.out.use()
        for i, tex in enumerate(
            [
                self.plate,
                self.f.color_attachments[0],
                self.ref.color_attachments[0],
                self.sh.color_attachments[0],
                self.old,
            ]
        ):
            tex.use(i)
        setu(
            self.comp,
            plate=0,
            actors=1,
            reflection=2,
            ground=3,
            previous=4,
            gain=g,
            oldLight=g * 1.05,
        )
        self.q.render(gl.TRIANGLE_STRIP)


def reader(p, start, count, fmt):
    return sp.Popen(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-ss",
            f"{start / 60:.12f}",
            "-threads",
            "2",
            "-i",
            str(p),
            "-map",
            "0:v",
            "-frames:v",
            str(count),
            "-pix_fmt",
            fmt,
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=sp.PIPE,
    )


def render(proof, shot_type=Shot, w=assets, source=previous):
    s = shot_type()
    enc = writer()
    output = w / "insert.tmp.mp4"
    if not proof:
        output.unlink(missing_ok=True)
        require_success(enc.startFilm(bytes(output), 1920, 1080), "startFilm")
    ranges = (
        [(begin + 15, begin + 16), (begin + 166, begin + 167), (end - 13, end - 12)]
        if proof
        else [(8880, begin), (begin, end), (end, 9360)]
    )
    for lo, hi in ranges:
        active = begin <= lo < end
        streams = [(s.plate, reader(base if active else source, lo, hi - lo, "rgb24"), 3)]
        if active:
            streams.append((s.old, reader(assets / "people.mp4", lo - begin, hi - lo, "rgb24"), 3))
        for n in range(lo, hi):
            for tex, stream, ch in streams:
                raw = stream.stdout.read(1920 * 1080 * ch)
                assert len(raw) == 1920 * 1080 * ch
                tex.write(raw, alignment=1)
            if active:
                s.frame(n)
            else:
                s.flatten(0.0)
            if proof:
                Image.frombytes("RGB", (1920, 1080), s.out.read(components=3)).transpose(
                    Image.Transpose.FLIP_TOP_BOTTOM
                ).resize((960, 540)).save(w / f"look-{n}.jpg")
            else:
                require_success(enc.submitFilmFrame(s.out.glo), "submitFilmFrame")
        for _, stream, _ in streams:
            require_success(stream.wait(), "Frame reader")
    if not proof:
        require_success(enc.endFilm(), "endFilm")
        output.rename(w / "insert.mp4")


if __name__ == "__main__":
    render("--proof" in sys.argv)
