"""Photograph the royal procession with the original film's emissive star sprites."""

from pathlib import Path
import sys
import numpy as np
import moderngl as gl
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parents[2]))
from concert_runtime import require_success

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here.parent / "stride"), str(here.parent / "tides"), str(here.parent)]
from starlight import Car, Gait, kings_material, sample_surface, shaders, World, normalize
from shot import QUAD, reader, folder, buffer, setu, song
from geometry import vec
from royal import Mesh
from p3d.api import CameraState
from p3d.world import Stars
from p3d.layer import Layer
from standards import Standards
import waves

from release_tools import tides_release

# By path: stride/release.py has the same module name and stride/ is first on sys.path.
release = tides_release()

work = Path("/private/tmp/s11-light-march")
work.mkdir(exist_ok=True)
edition = "March of Starlight"
source = folder / "Almighty God - Rivers of Starlight 1080p60.mp4"
windows = [(7025, 7286), (7824, 8078), (8496, 8922), (11156, 11350)]
handles = [(116, 122), (130, 136), (140, 150), (184, 190)]
waves.work, waves.handles, waves.source = work, handles, source
release.work, release.sections, release.hd = work, handles, source
release.phone = folder / "Song 11 - Rivers of Starlight - Phone.mp4"
rng = np.random.default_rng(67392)
dims = (1920, 1080)
# The shader's projection, point spread, exposure, twinkle, and diffraction are
# exactly the production shader. Only the source of the animated world point changes.
vs = shaders.SPRITE_VS.replace(
    "void main(){",
    """
uniform sampler2D poses, style, actors;
uniform int npt,skip,frames;
uniform float realScale,rate;
void main(){
 int actor=gl_InstanceID/npt, i=(gl_InstanceID%npt)*skip;
 vec4 root=texelFetch(actors,ivec2(actor,0),0);
 vec4 action=texelFetch(actors,ivec2(actor,1),0);
 vec4 color=texelFetch(actors,ivec2(actor,2),0);
 vec4 shape=texelFetch(style,ivec2(i,0),0);
 vec4 dye=texelFetch(style,ivec2(i,1),0);
 float ph=fract(action.x)*float(frames);
 vec3 p=mix(texelFetch(poses,ivec2(i,int(ph)),0).rgb,texelFetch(poses,ivec2(i,(int(ph)+1)%frames),0).rgb,fract(ph));
 if(shape.w>.5 && shape.w<1.5){
   float a=-action.y/.952;
   p.yz=mat2(cos(a),sin(a),-sin(a),cos(a))*(p.yz-vec2(.98,.68))+vec2(.98,.68);
 }
 p.xz=mat2(cos(action.z),-sin(action.z),sin(action.z),cos(action.z))*p.xz;
 vec3 aPos=p*root.w+root.xyz;
 float aSize=shape.x*realScale*root.w;
 vec3 aColor=dye.rgb*color.rgb;
 float aAlpha=shape.y*color.a,aEmit=dye.a,aSeed=fract(shape.z+action.w),aBirth=0.;
 vec2 aRot=vec2(aSeed*6.28,0.);
""",
)


class Model:
    def __init__(self, c, poses, batch, tint, parts=None, weight=None):
        self.n = poses.shape[1]
        self.f = len(poses)
        self.pose = c.texture((self.n, self.f), 3, vec(poses).tobytes(), dtype="f4")
        self.styles = []
        for b in batch:
            idx = rng.integers(b["n"], size=self.n)
            shape = np.c_[
                b["size"][idx],
                b["alpha"][idx],
                b["seed"][idx],
                np.zeros(self.n) if parts is None else parts,
            ]
            if weight is not None:
                shape[:, 1] *= weight
            rgba = np.c_[b["color"][idx] * tint, b["emit"][idx]]
            self.styles.append(c.texture((self.n, 2), 4, vec([shape, rgba]).tobytes(), dtype="f4"))

    def draw(self, film, rows, skip, mirror):
        if not len(rows):
            return
        data = vec(rows).reshape(-1, 3, 4).transpose(1, 0, 2).copy()
        film.actors.write(data, viewport=(0, 0, len(rows), 3))
        self.pose.use(0)
        film.actors.use(2)
        for k, b in enumerate(film.batch):
            stride = skip * (1 if k == 0 else 155)
            count = (self.n - 1) // stride + 1
            self.styles[k].use(1)
            setu(
                film.sh,
                poses=0,
                style=1,
                actors=2,
                npt=count,
                skip=stride,
                frames=self.f,
                uKind=k,
                uTwinkle=b["twinkle"],
                realScale=min(2.8, skip**0.30) * (1.45 if k else 1.0),
                uGain=film.gain * (0.17 if mirror else 1.0),
                uMirror=float(mirror),
                uFogAmt=float(b["fog"]),
                uDofAmt=b["dof"],
                uBack=b["backlight"],
            )
            film.va.render(gl.TRIANGLE_STRIP, vertices=4, instances=len(rows) * count)


def sampled(poses, tri, n, weight=1):
    face, wt = sample_surface(poses[0, tri], n, rng, weight)
    return np.stack([np.einsum("ijk,ij->ik", p[tri[face]], wt) for p in poses]), face


def models(c, batch):
    m = {}
    h = Gait()
    tri = h.walk["tri"]
    ctr = h.xyz[0, tri].mean(1)
    y = ctr[:, 1]
    norm = np.cross(
        h.xyz[0, tri[:, 1]] - h.xyz[0, tri[:, 0]], h.xyz[0, tri[:, 2]] - h.xyz[0, tri[:, 0]]
    )
    edge = 1 - np.abs(norm[:, 0]) / np.maximum(1.0e-8, np.linalg.norm(norm, axis=1))
    poses, fac = sampled(
        h.xyz, tri, 9600, (1 + 1.9 * (y < 0.85) + 0.75 * (y > 1.9)) * (1 + 1.8 * edge**4)
    )
    # Cooler pearl light on horses, warm accents on the actual harness.
    m["horse"] = Model(c, poses, batch, [0.64, 1.10, 2.0])
    mesh = Car()
    mesh.build()
    f = np.array(mesh.v, "f4").reshape(-1, 3, 11)
    wheel = np.isin(f[:, 0, 9], [1, 2])
    rib = f[:, 0, 6] > 0.78
    pick, wt = sample_surface(f[:, :, :3], 11500, rng, 1 + wheel * 4.6 + 3.5 * rib)
    xyz = np.einsum("ijk,ij->ik", f[pick, :, :3], wt)
    # The canopy's cloth floats in a faint tracery behind its bright ribs.
    # Follow the circular gilded rims and individual spokes with constellations.
    thread = []
    for side in (-1, 1):
        for radius, n in [(0.952, 435), (0.81, 285), (0.26, 103)]:
            a = np.linspace(0, 2 * np.pi, n, endpoint=False)
            thread.extend(
                np.c_[np.full(n, side * 1.34), 0.98 + radius * np.cos(a), 0.68 + radius * np.sin(a)]
            )
        for a in np.arange(16) * np.pi / 8:
            r = np.linspace(0.17, 0.84, 35)
            angle = a + 0.07 * np.sin(np.pi * (r - 0.17) / 0.67)
            thread.extend(
                np.c_[
                    np.full(len(r), side * 1.34), 0.98 + r * np.cos(angle), 0.68 + r * np.sin(angle)
                ]
            )
    nw = len(thread)
    for side in (-1, 1):
        for top in (True, False):
            u = np.linspace(0, 1, 380)
            v = 1 if top else 0
            y = (
                1.94 + 0.91 * u * u + 0.17 * np.cos(2 * np.pi * u)
                if top
                else 1.05 + 0.30 * (2 * u - 1) ** 2
            )
            thread.extend(
                np.c_[side * (0.92 + 0.34 * v + 0.11 * np.sin(np.pi * u)), y, -1.46 + 3.08 * u]
            )
    p = np.r_[xyz, thread]
    m["coach"] = Model(
        c,
        p[None],
        batch,
        [1.04, 1.05, 1.12],
        np.r_[wheel[pick], np.ones(nw), np.zeros(len(thread) - nw)],
        np.r_[
            np.where(xyz[:, 1] > 2.52, 2.85, np.where(rib[pick] | wheel[pick], 1.52, 0.64)),
            np.full(nw, 2.65),
            np.full(len(thread) - nw, 2.35),
        ],
    )
    body = np.load("/private/tmp/s11-cavalcade/escortnear.npz")
    body, _ = sampled(body["p"], body["tri"], 2950)
    r = Mesh()
    r.regalia()
    f = np.array(r.v, "f4").reshape(-1, 3, 11)
    pick, wt = sample_surface(f[:, :, :3], 1500, rng, np.where(f[:, 0, 9] == 6, 4.0, 1.0))
    reg = np.einsum("ijk,ij->ik", f[pick, :, :3], wt)
    cape = f[pick, 0, 9] == 5
    reg[cape, 1] = 1.42 + (reg[cape, 1] - 1.42) * 0.59
    reg[cape, 2] = 0.13 + (reg[cape, 2] - 0.13) * 0.62
    hat = (~cape) & (np.abs(reg[:, 0]) < 0.25)
    reg[hat, 1] -= 0.06
    poses = []
    ref = np.percentile(body[0, :, 1], 99.5)
    for i, b in enumerate(body):
        outfit = reg.copy()
        outfit[:, 1] += np.percentile(b[:, 1], 99.5) - ref
        outfit[cape, 0] += 0.039 * np.sin(i / len(body) * 2 * np.pi + 5 * reg[cape, 2])
        poses.append(np.r_[b, outfit])
    m["king"] = Model(
        c,
        np.array(poses),
        batch,
        [1.0, 0.98, 0.94],
        weight=np.r_[np.full(body.shape[1], 1.09), np.where(cape, 0.82, 1.24)],
    )
    m["pilgrim"] = Model(c, body[:, ::3], batch, [0.61, 1.0, 2.2])
    # Each horse's independent bit-to-hand rein and breast-to-drawbar trace.
    for side in [-1, 1]:
        for j, z in enumerate([-3.30, -6.25]):
            mount = np.array([side * 0.61, 0, z])
            lines = []
            for pose in h.xyz:
                bands = []
                for sign in (-1, 1):
                    mouth = mount + pose[h.bit[int(sign > 0)]]
                    breast = mount + [sign * 0.28, 1.25, -0.56]
                    for a, b, sag in [
                        (mouth, np.array([side * 0.29, 2.34, 0.05]), 0.13 + 0.06 * j),
                        (breast, np.array([side * 0.71 + sign * 0.07, 1.17, -1.21]), 0.055),
                    ]:
                        u = np.linspace(0, 1, int(np.linalg.norm(b - a) * 50))[:, None]
                        line = a * (1 - u) + b * u
                        line[:, 1] -= 4 * sag * (u * (1 - u))[:, 0]
                        bands.append(line)
                # Arclengths change slightly with head motion. Resample a fixed count per line.
                lines.append(
                    np.concatenate([q[np.linspace(0, len(q) - 1, 140).astype(int)] for q in bands])
                )
            m[f"rein{side}{j}"] = Model(c, np.array(lines), batch, [0.99, 1.04, 1.27], weight=2.7)
    return m, h.length


COMP = """#version 330
uniform sampler2D plate,sky,emission,ink;uniform float shotMix,t;in vec2 st;out vec4 pixel;
void main(){
 vec2 uv=vec2(st.x,1.-st.y);vec3 src=texture(plate,uv).rgb;
 if(shotMix<.001){pixel=vec4(src,1);return;}
 vec3 e=texture(emission,st).rgb;
 vec3 glow=textureLod(emission,st,2.).rgb*.22+textureLod(emission,st,4.).rgb*.19+textureLod(emission,st,6.).rgb*.11;
 vec3 env=texture(sky,st).rgb;vec3 color=1.-exp(-1.50*(e+glow));
 vec3 bg=pow(max(env,0.),vec3(.78))*.98;
 vec3 pic=bg+(1.-bg)*color;
 vec2 inkv=texture(ink,uv).rg;
 float text=inkv.g*float(t>120.78&&t<130.97);
 if(t>185.9){float white=smoothstep(.42,.80,min(src.r,min(src.g,src.b)));text=max(text,white*smoothstep(.49,.56,st.y)*(1.-smoothstep(.88,.94,st.y)));}
 pixel=vec4(mix(src,pic,shotMix*(1.-max(inkv.r,text))),1.);
}"""


class Film:
    render = waves.Waves.render

    def initialize_stage(self):

        self.c = c = gl.create_standalone_context(require=330)
        self.base = c.texture(dims, 3)
        self.out = c.framebuffer([c.texture(dims, 4)])
        self.em = c.framebuffer([c.texture(dims, 3, dtype="f2")])
        self.sky = c.framebuffer([c.texture((960, 540), 3, dtype="f2")])
        self.world = World(song.P3D["world"])
        self.p_bg = c.program(vertex_shader=shaders.QUAD_VS, fragment_shader=shaders.BG_FS)
        corners = buffer(c, [[-1, -1], [1, -1], [-1, 1], [1, 1]])
        self.v_bg = c.vertex_array(self.p_bg, [(corners, "2f", "aPos")])
        self._arrays = Layer._arrays.__get__(self)
        self.stars = Stars(self.world)
        self.starshader = c.program(
            vertex_shader=shaders.SPRITE_VS, fragment_shader=shaders.SPRITE_FS
        )
        self.starva = []
        for b in map(normalize, self.stars.sample(0)):
            attr = vec(
                np.column_stack(
                    [b[k] for k in ("pos", "size", "color", "alpha", "emit", "seed", "rot")]
                )
            )
            self.starva.append(
                (
                    c.vertex_array(
                        self.starshader,
                        [
                            (corners, "2f", "aCorner"),
                            (
                                buffer(c, attr),
                                "3f 1f 3f 1f 1f 1f 2f /i",
                                "aPos",
                                "aSize",
                                "aColor",
                                "aAlpha",
                                "aEmit",
                                "aSeed",
                                "aRot",
                            ),
                        ],
                    ),
                    len(attr),
                )
            )
        self.sh = c.program(vertex_shader=vs, fragment_shader=shaders.SPRITE_FS)
        self.va = c.vertex_array(self.sh, [(corners, "2f", "aCorner")])
        self.actors = c.texture((5000, 3), 4, dtype="f4")
        return corners

    def __init__(self):
        corners = self.initialize_stage()
        c = self.c
        king = kings_material()
        self.batch = list(map(normalize, king.sample(150.50)))
        self.gain = king.gain(150.50)
        self.models, self.step = models(c, self.batch)
        self.finish = c.program(vertex_shader=QUAD, fragment_shader=COMP)
        self.q = c.vertex_array(self.finish, [(corners, "2f", "p")])
        self.ink = c.texture(dims, 2, np.load("/private/tmp/s11-cavalcade/titles.npy").tobytes())
        self.outer = []
        for side in [-1, 1]:
            for j in range(24):
                z = rng.uniform(-93, 93, 152)
                x = side * (
                    12.0
                    + j * 2.7
                    + 3 * np.sin(z * 0.058 + j * 0.18)
                    + rng.uniform(-0.9, 0.9, len(z))
                )
                sel = np.sin(z * 0.105 + j * 0.71) + np.cos(z * 0.14 - j * 0.2) > -0.89
                for X, Z in zip(x[sel], z[sel]):
                    self.outer.append(
                        [
                            X,
                            0,
                            Z,
                            rng.uniform(0.90, 1.13),
                            rng.random(),
                            0,
                            0.11 * np.cos(Z * 0.057 + j * 0.15),
                            rng.random(),
                            0.68,
                            1.05,
                            1.3,
                            0.78,
                        ]
                    )
        self.outer = vec(self.outer)
        bearers = self.outer[(self.outer[:, 0] > 24) & (self.outer[:, 0] < 68)][::3]
        self.flags = Standards(
            c,
            np.c_[
                bearers[:, 0], bearers[:, 2], np.zeros(len(bearers)), bearers[:, 4], bearers[:, 3]
            ],
        )

    def track(self, n, i):
        t = n / 60.0
        beat = np.interp(t - 0.10, song.BEATS, np.arange(len(song.BEATS)))
        start = windows[i][0] / 60.0
        b0 = np.interp(start - 0.10, song.BEATS, np.arange(len(song.BEATS)))
        phase = (beat - b0) * 0.5
        offset = -self.step * phase
        u = (n - windows[i][0]) / (windows[i][1] - windows[i][0])
        if i == 0:
            eye = [-8.0 - 2.2 * u, 1.28 + 0.29 * u, -10.1 + offset - 0.8 * u]
            aim = [0, 1.29, -4.8 + offset]
        elif i == 1:
            eye = [-9.0 - 6 * u, 4.7 + 5.6 * u, 9.7 + offset + 2 * u]
            aim = [0, 1.05, -7.1 + offset]
        elif i == 2:
            eye = [-14.55 + 0.66 * u, 3.12 + 0.18 * u, -4.72 + offset - 1.01 * u]
            aim = [0, 1.34, -3.61 + offset + 0.28 * u]
        else:
            eye = [-8.5 - 2.0 * u, 1.05 + 0.46 * u, 5.4 + offset]
            aim = [0, 1.45, -3.0 + offset]
        cam = CameraState(
            np.array(eye), np.array(aim), fov=[43, 48, 37, 45][i], focus=13.0, aperture=0.009
        )
        return cam, phase, offset, beat * 0.5

    def gather(self, cam, ph, tr, cycle):
        rows = {k: [] for k in self.models}

        def put(key, x, z, h, phase, dist, seed, dye):
            fade = 1.0 if row == 0 else (0.31 if row == 1 else 0.18)
            rows[key].append([x, 0, z, h, phase, dist, 0, seed, *dye[:3], dye[3] * fade])

        for row in range(-2, 4):
            for j in range(-3, 4):
                # Multiple delegations pass behind the hero carriage. The path nearest the
                # profile camera stays open from the lens to the horses' legs.
                if row < 0:
                    continue
                x = row * 22.0
                z = j * 21.8 + tr + row * 7.14
                seed = (row * 0.38 + j * 0.618) % 1
                put("coach", x, z, 1.0, 0, -tr, seed, [1.0, 1.0, 1.0, 1.72])
                for side in (-1, 1):
                    for rank, hz in enumerate((-3.30, -6.25)):
                        shift = (0 if side < 0 else 0.48) + rank * 0.48
                        gait = cycle + 0.44 + shift + seed
                        put(
                            "horse",
                            x + side * 0.61,
                            z + hz,
                            1.0,
                            gait,
                            0,
                            seed,
                            [1.0, 1.0, 1.0, 1.0 if side < 0 else 0.43],
                        )
                        put(f"rein{side}{rank}", x, z, 1.0, gait, 0, seed, [1.0, 1.0, 1.0, 1.0])
                for k, (dx, dz) in enumerate(
                    [(-2.15, -9.18), (-2.0, 3.06), (0.15, -10.85), (1.85, 3.6), (1.85, -9.45)]
                ):
                    put(
                        "king",
                        x + dx,
                        z + dz,
                        1.16,
                        cycle + 0.47 + seed + (k % 2) * 0.5,
                        -tr,
                        seed + k * 0.11,
                        [1.0, 1.0, 1.0, 1.48],
                    )
        for k in rows:
            rows[k] = vec(rows[k])
        out = self.outer.copy()
        out[:, 2] += tr
        out[:, 4] += cycle
        out[:, 11] *= 0.23
        rows["pilgrim"] = out
        groups = []
        for key, arr in rows.items():
            xy, d = cam.project(arr[:, :3] + [0, 1.1, 0])
            keep = (
                (d > 3)
                & (d < 135)
                & (xy[:, 0] > -0.51)
                & (xy[:, 0] < 1.51)
                & (xy[:, 1] > -0.35)
                & (xy[:, 1] < 1.4)
            )
            if key == "pilgrim":
                keep &= arr[:, 0] > 23.0
            for lo, hi, step in [(3, 25, 1), (25, 50, 4), (50, 90, 12), (90, 136, 30)]:
                subset = arr[keep & (d >= lo) & (d < hi)]
                if len(subset):
                    groups.append((key, subset, step if key != "pilgrim" else step * 2))
        return groups

    def scene(self, n, i):
        t = n / 60.0 - 0.10
        cam, phase, tr, cycle = self.track(n, i)
        w = self.world.state(t)
        r, u, f = cam.basis()
        lights = self.world.lights_at(t)
        calm = self.world.calm_at(t)
        U = dict(
            uT=t,
            uCamR=r,
            uCamU=u,
            uCamF=f,
            uCamPos=cam.pos,
            uAspect=cam.aspect,
            uFocal=1 / np.tan(np.radians(cam.fov * 0.5)),
            uNLights=lights[2],
            uNCalm=calm[2],
            _lights=lights,
            _calm=calm,
            _clear=(np.zeros((4, 4), "f4"),),
        )
        self.c.disable(gl.BLEND)
        Layer._sky(self, self.sky, (960, 540), w, U, t)
        c = self.c
        self.em.use()
        self.em.clear()
        c.enable(gl.BLEND)
        c.blend_func = gl.ONE, gl.ONE
        for p in [self.sh, self.starshader]:
            setu(
                p,
                uView=cam.view(),
                uProj=cam.proj(),
                uCamPos=cam.pos,
                uRes=dims,
                uFocal=U["uFocal"],
                uFocus=cam.focus,
                uAperture=cam.aperture,
                uNear=0.05,
                uCocMax=8.0,
                uSigMin=0.60,
                uPx=1.0,
                uIdxK=(0.0, 1.0),
                uBokeh=(w["bokeh_ring"], w["bokeh_hex"]),
                uLakeP=(w["mirror_min"], w["mirror"], w["ripple"], w["shore"]),
                uFogP=(w["haze"] * 0.0011, w["mist"] * 0.020, w["mist_height"], 0.12),
                uHillP=(w["hills"], w["hill_height"], max(w["shore"] / 1400.0, 1.0), 0.0),
                uSunDir=w["sun_dir"],
                uT=t,
            )
        for k, (va, nstar) in enumerate(self.starva):
            setu(
                self.starshader,
                uDome=1.0,
                uDomeDist=3000.0,
                uTurn=1.0,
                uDomeRot=self.world.dome_rot(w),
                uKind=k,
                uGain=w["stars"] * 0.85,
                uTwinkle=0.5,
                uBirth=(0.0, 0.0),
            )
            va.render(gl.TRIANGLE_STRIP, vertices=4, instances=nstar)
        groups = self.gather(cam, phase, tr, cycle)
        for mirror in (1, 0):
            for key, rows, skip in groups:
                if mirror and skip > 4:
                    continue
                self.models[key].draw(self, rows, skip, mirror)
        c.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        self.flags.draw(cam, cam.proj() @ cam.view(), t, cycle, tr, 0.0)
        c.disable(gl.BLEND)
        self.em.color_attachments[0].build_mipmaps()

    def frame(self, n):
        i = next((k for k, (a, b) in enumerate(windows) if a <= n < b), None)
        if i is not None:
            self.scene(n, i)
        self.out.use()
        for k, tex in enumerate(
            [self.base, self.sky.color_attachments[0], self.em.color_attachments[0], self.ink]
        ):
            tex.use(k)
        setu(
            self.finish, plate=0, sky=1, emission=2, ink=3, t=n / 60.0, shotMix=float(i is not None)
        )
        self.q.render(gl.TRIANGLE_STRIP)

    def proof(self):
        for n in (7088, 7908, 8500, 8700, 8919, 11233):
            s = reader(source, n, 1, "rgb24")
            self.base.write(s.stdout.read(1920 * 1080 * 3))
            require_success(s.wait(), "Frame reader")
            self.frame(n)
            im = Image.frombytes("RGB", dims, self.out.read(components=3)).transpose(
                Image.Transpose.FLIP_TOP_BOTTOM
            )
            im.resize((960, 540), Image.Resampling.LANCZOS).save(work / f"{n}.jpg", quality=93)


if __name__ == "__main__":
    if "--hd" in sys.argv or "--phone" in sys.argv:
        release.conform(
            "--phone" in sys.argv,
            edition,
            str(work / "comparison-with-next-cut.mp4"),
            True,
            140,
            12,
        )
    else:
        f = Film()
        if "--proof" in sys.argv:
            f.proof()
        else:
            f.render()
