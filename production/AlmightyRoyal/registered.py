"""Registered starlight elements. Use the Marching Cut itself as the moving scene."""

import json
import numpy as np
import moderngl as gl
from geometry import CASTVS, FLAG, work, cast, buffer, setu, vec, writer
from art import codes
from source import song, proc
from tools.s11_renewed import cinematography
from royal import Mesh
from state_carriage import StateChariot
from delegations import Delegations
from relief import Surface
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import require_success

cinematography.install(song)
# Frame-exclusive ranges. Each chapter has its own delegation and purpose.
from royal_passes import passes


def original_time(n):
    if 5867 <= n < 5970:
        return (8813 + n - 5867) / 60 - 0.10
    if 7025 <= n < 7562:
        return round(8498 + (9017 - 8498) * (n - 7025) / (7562 - 7025 - 1)) / 60 - 0.10
    return n / 60 - 0.10


def stride(t):
    return float(np.interp(t, song.BEATS, np.arange(len(song.BEATS)))) * 0.5


def distance(t):
    return -proc.walked(t)


GLITTER = """#version 330
in vec3 tint;in float sparkle;out vec4 pixel;
void main(){vec2 p=gl_PointCoord*2.-1.;float q=dot(p,p);if(q>1.)discard;
pixel=vec4(tint*(exp(-q*4.8)+sparkle*.19*exp(-q*1.3)),1.);}"""
CLOTH = FLAG.replace("2.14*u", "1.58*u").replace("3.88-1.605*v", "3.05-1.185*v")
CLOTHFS = """#version 330
uniform sampler2DArray flags;uniform int identify;in vec2 st;in float lit;flat in float layer;out vec4 pixel;
void main(){if(identify==1){pixel=vec4((layer+1.)/255.,0,0,1);return;}
vec3 c=texture(flags,vec3(st,layer)).rgb;float l=dot(c,vec3(.24,.64,.12));c=mix(vec3(l*.91,l*.93,l),c,.81);
vec2 p=st*vec2(65,49);float coverage=1.-smoothstep(.10,.46,length(fract(p)-.5));
float detail=1.-smoothstep(.25,.91,max(fwidth(p.x),fwidth(p.y)));float stitch=mix(.74,.47+.47*coverage,detail);
float edge=1.-smoothstep(.002,.013,min(min(st.x,1.-st.x),min(st.y,1.-st.y)));
pixel=vec4(c*(.65*lit)*stitch+vec3(.55,.41,.22)*edge*.36,1);}"""
DUST = """#version 330
in vec3 p,col;in vec4 attr;in vec4 inst;uniform mat4 vp;uniform float phase,travel,height,reflectY;
out vec3 tint;out float sparkle;
void main(){vec3 v=p;int k=int(attr.x+.1);float gait=phase*6.283+inst.w*6.28;
if(k==1||k==2){float z0=.68;float q=travel/.95;v.yz=mat2(cos(q),-sin(q),sin(q),cos(q))*(v.yz-vec2(.98,z0))+vec2(.98,z0);}
if(k==3||k==4){float w=clamp((1.48-v.y)/1.35,0.,1.);v.z+=w*.34*sin(gait+(k==4?3.14:0.));v.y+=.14*w*max(0.,cos(gait+(k==4?3.14:0.)));}
if(k==5){v.x+=.08*sin(4.*v.z+gait)*v.z;}
vec3 P=v+inst.xyz+vec3(0,0,travel);P.y*=reflectY;gl_Position=vp*vec4(P,1);gl_Position.z-=.00012*gl_Position.w;
float k0=attr.z;float fire=pow(.5+.5*cos(phase*2.+k0*398.),11.);sparkle=fire*step(.93,k0);
tint=col*attr.y*(.66+.34*fire)*(reflectY<0.?.11:1.);gl_PointSize=clamp(height*attr.w/max(1.,gl_Position.w),1.,6.5);if(gl_Position.w<1.)gl_Position=vec4(4);}
"""


class Registered:
    def __init__(self, vehicles=True):
        self.c = c = gl.create_standalone_context(require=330)
        self.h = 1080
        self.out = c.framebuffer([c.texture((1920, 1080), 3)], c.depth_renderbuffer((1920, 1080)))
        rng = np.random.default_rng(16111)
        self.flag = c.program(vertex_shader=CLOTH, fragment_shader=CLOTHFS)
        self.body = c.program(vertex_shader=CASTVS, fragment_shader=GLITTER)
        self.dust = c.program(vertex_shader=DUST, fragment_shader=GLITTER)
        atlas = np.load(work / "atlas.npy")
        self.atlas = c.texture_array((384, 288, len(codes)), 3, atlas.tobytes())
        self.atlas.build_mipmaps()
        u, v = np.meshgrid(np.linspace(0, 1, 23), np.linspace(0, 1, 9))
        idx = np.arange(u.size).reshape(u.shape)[:-1, :-1].ravel()
        self.clothgeo = buffer(c, np.c_[u.ravel(), v.ravel()])
        self.indices = c.buffer(
            np.stack([idx, idx + 1, idx + 23, idx + 1, idx + 24, idx + 23], 1)
            .astype("i4")
            .tobytes()
        )
        self.order = rng.permutation(len(codes))
        self.group = []
        count = 0
        # Widen only the gathering shots. Leave a central aisle and irregular spaces between family groups.
        flanks = []
        for side in [-1, 1]:
            for j in range(65):
                for k in range(19):
                    z = -51 + 2.13 * j
                    x = side * (18 + 25 * (j / 65) ** 0.75 + k * 1.75 + 1.6 * np.sin(j * 0.13))
                    if rng.random() < 0.12:
                        continue
                    col = rng.choice(
                        [
                            [0.26, 0.32, 0.57],
                            [0.43, 0.36, 0.45],
                            [0.26, 0.39, 0.55],
                            [0.48, 0.37, 0.25],
                        ]
                    )
                    flanks.append(
                        [
                            x + rng.uniform(-0.42, 0.42),
                            0,
                            z + rng.uniform(-0.45, 0.45),
                            rng.random(),
                            *col,
                        ]
                    )
        self.flanks = vec(flanks)
        self.marchers = len(flanks)
        o = np.load(cast / "pilgrim.npz")
        xyz = o["xyz"]
        F, P, _ = xyz.shape
        self.F = F
        self.stride = c.texture((P, F), 3, vec(xyz).tobytes(), dtype="f4")
        self.stride.filter = (gl.NEAREST, gl.NEAREST)
        self.court = Delegations(c, proc, GLITTER, P)
        self.bodyID = buffer(c, np.arange(0, P, 12))
        self.crowd = c.vertex_array(
            self.body,
            [(self.bodyID, "f", "pointId"), (buffer(c, flanks), "4f 3f /i", "base", "dye")],
        )
        basis = np.vstack([proc.PROC_P, self.flanks[:, :3]])
        for a, b, N, label in passes:
            if not N:
                self.group.append(None)
                continue
            mid = original_time((a + b) // 2)
            cam = song.CAMERA.state(mid)
            travel = distance(mid)
            pos = basis + [0, 2.52, travel]
            xy, depth = cam.project(pos)
            pix = 1080 / np.tan(np.radians(cam.fov / 2)) / np.maximum(depth, 1) * 0.79
            ok = (
                (depth > 7)
                & (pix > 9)
                & (pix < (93 if label not in ["bearers", "beside"] else 145))
                & (xy[:, 0] > 0.045)
                & (xy[:, 0] < 0.945)
                & (xy[:, 1] > 0.12)
                & (xy[:, 1] < 0.83)
            )
            order = rng.permutation(np.flatnonzero(ok))
            selected = []
            # Favor distinct silhouettes, with enough room for the original text in the sky and the source logo.
            for gap in [0.095, 0.061, 0.032, 0.015]:
                for j in order:
                    if len(selected) >= N:
                        break
                    if (
                        not selected
                        or np.linalg.norm((xy[selected] - xy[j]) * [1.78, 1.0], axis=1).min() > gap
                    ):
                        selected.append(int(j))
            inst = np.c_[basis[selected], self.order[count + np.arange(len(selected))]]
            count += len(selected)
            buf = buffer(c, inst)
            va = c.vertex_array(
                self.flag, [(self.clothgeo, "2f", "uv"), (buf, "4f /i", "at")], self.indices
            )
            staff = np.c_[
                np.full(82, 0.26),
                np.linspace(0.5, 3.13, 82),
                np.full(82, 0.13),
                np.tile([0.59, 0.45, 0.29], (82, 1)),
                np.zeros(82),
                np.full(82, 0.68),
                rng.random(82),
                np.full(82, 0.024),
            ]
            staffva = c.vertex_array(
                self.dust,
                [(buffer(c, staff), "3f 3f 4f", "p", "col", "attr"), (buf, "4f /i", "inst")],
            )
            self.group.append((va, staffva, len(inst)))
        self.royal = []

        def cloudmesh(m, instances, number):
            tri = vec(m.v).reshape(-1, 3, 11)
            area = np.linalg.norm(
                np.cross(tri[:, 1, :3] - tri[:, 0, :3], tri[:, 2, :3] - tri[:, 0, :3]), axis=1
            )
            sel = tri[rng.choice(len(tri), number, p=area.astype("f8") / area.astype("f8").sum())]
            u = rng.random((number, 1)) ** 0.5
            v = rng.random((number, 1))
            pos = (1 - u) * sel[:, 0, :3] + u * (1 - v) * sel[:, 1, :3] + u * v * sel[:, 2, :3]
            col = sel[:, 0, 6:9]
            y = col @ [0.24, 0.61, 0.15]
            col = col * 0.58 + y[:, None] * [0.47, 0.39, 0.25]
            seed = rng.random(number)
            data = np.c_[
                pos, col, sel[:, 0, 9], (0.32 + 0.94 * seed**3), seed, 0.025 + 0.022 * seed**3
            ]
            va = c.vertex_array(
                self.dust,
                [
                    (buffer(c, data), "3f 3f 4f", "p", "col", "attr"),
                    (buffer(c, instances), "4f /i", "inst"),
                ],
            )
            self.royal.append((va, len(instances)))

        # Two carriages accompany the existing royal pairs. A third follows farther back.
        start = 148.6
        front = proc.king_base(0, start)[2] - distance(start)
        self.carriages = [
            [-4.4, 0, front + 5.45, 0.25],
            [5.9, 0, front + 20.7, 0.77],
            [-5.3, 0, front + 37, 0.1],
        ]
        self.surface = None
        if vehicles:
            m = StateChariot()
            m.carriage()
            cloudmesh(m, self.carriages, 103000)
            self.surface = Surface(c, m, self.carriages)
        # Twelve additional kings enter behind the original six pairs, keeping the lead pair unobstructed.
        kings = [
            [x, 0, front + 17 + j * 2.7, (0.35 * j + 0.5 * (x > 0)) % 1, 0.85, 0.61, 0.30]
            for j in range(6)
            for x in [-1.55, 1.55]
        ]
        # The three seated sovereigns are sculpted into the throne models.
        ko = np.load(cast / "king.npz")
        xyz = ko["xyz"]
        self.KF, K, _ = xyz.shape
        self.kt = c.texture((K, self.KF), 3, vec(xyz).tobytes(), dtype="f4")
        self.kt.filter = (gl.NEAREST, gl.NEAREST)
        self.kings = c.vertex_array(
            self.body,
            [
                (buffer(c, np.arange(0, K, 2)), "f", "pointId"),
                (buffer(c, kings), "4f 3f /i", "base", "dye"),
            ],
        )
        self.kn = len(kings)
        m = Mesh()
        m.regalia()
        cloudmesh(m, [r[:4] for r in kings], 8600)
        self.marchers += len(self.court.rows)
        print(
            self.marchers,
            "additional walkers,",
            count,
            "flags assigned across seven separate views.",
            flush=True,
        )

    def frame(self, i, n, ident=False):
        c = self.c
        f = self.out
        f.use()
        f.depth_mask = True
        f.clear(0, 0, 0, 1, depth=1)
        t = original_time(n)
        cam = song.CAMERA.state(t)
        vp = cam.proj() @ cam.view()
        tr = distance(t)
        phase = stride(t)
        c.enable(gl.PROGRAM_POINT_SIZE | gl.DEPTH_TEST)
        c.disable(gl.BLEND)
        G = self.group[i]
        iswide = i in [0, 3, 4, 6]
        if G:
            va, poles, N = G
            if not ident:
                f.depth_mask = False
                c.enable(gl.BLEND)
                c.blend_func = (gl.ONE, gl.ONE)
                setu(self.dust, vp=vp, t=t, phase=phase, travel=tr, height=1080.0, reflectY=1.0)
                poles.render(gl.POINTS, instances=N)
                if iswide:
                    self.stride.use(0)
                    setu(
                        self.body,
                        vp=vp,
                        phase=phase,
                        travel=tr,
                        height=1080.0,
                        mirror=1.0,
                        stride=0,
                        frames=self.F,
                    )
                    self.crowd.render(gl.POINTS, instances=len(self.flanks))
                self.court.draw(cam, n, vp, phase, tr, self.stride, self.F, False)
                f.depth_mask = True
                c.disable(gl.BLEND)
            self.atlas.use(0)
            setu(
                self.flag,
                vp=vp,
                t=t,
                phase=phase,
                travel=tr,
                mirror=1.0,
                flags=0,
                identify=int(ident),
            )
            va.render(instances=N)
        elif not ident:
            if self.surface is not None:
                self.surface.draw(vp, tr, phase)
            c.enable(gl.BLEND)
            c.blend_func = (gl.ONE, gl.ONE)
            f.depth_mask = False
            self.court.draw(cam, n, vp, phase, tr, self.stride, self.F, True)
            for mirror in [-1.0, 1.0]:
                setu(self.dust, vp=vp, t=t, phase=phase, travel=tr, height=1080.0, reflectY=mirror)
                for va, N in self.royal:
                    va.render(gl.POINTS, instances=N)
                self.kt.use(0)
                setu(
                    self.body,
                    vp=vp,
                    phase=phase,
                    travel=tr,
                    height=1080.0,
                    mirror=mirror,
                    stride=0,
                    frames=self.KF,
                )
                self.kings.render(gl.POINTS, instances=self.kn)
        f.depth_mask = True


def run():
    reg = Registered()
    enc = writer()
    seen = set()
    counts = []
    for i, (a, b, _, name) in enumerate(passes):
        out = work / "grand" / ("native-" + name + ".mp4")
        tmp = out.with_suffix(".wip.mp4")
        if not out.exists():
            tmp.unlink(missing_ok=True)
            require_success(enc.startFilm(bytes(tmp), 1920, 1080), "startFilm")
            for n in range(a, b):
                reg.frame(i, n)
                require_success(enc.submitFilmFrame(reg.out.glo), "submitFilmFrame")
            require_success(enc.endFilm(), "endFilm")
            tmp.rename(out)
        group = set()
        if reg.group[i]:
            for n in np.linspace(a + 5, b - 6, 7).astype(int):
                reg.frame(i, int(n), True)
                px = np.frombuffer(reg.out.read(components=3, alignment=1), "u1").reshape(-1, 3)[
                    :, 0
                ]
                k, cnt = np.unique(px, return_counts=True)
                group.update(int(j) - 1 for j, m in zip(k, cnt) if 0 < j <= len(codes) and m >= 30)
        seen.update(group)
        counts.append(len(group))
        print(name, "visible", len(group), "total", len(seen), flush=True)
    (work / "grand/native-visible.json").write_text(
        json.dumps(
            {
                "codes": [codes[i] for i in sorted(seen)],
                "per_shot": counts,
                "additional_marchers": reg.marchers,
                "carriages": 3,
            }
        )
    )
    assert len(seen) >= 100


if __name__ == "__main__":
    run()
