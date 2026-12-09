"""Camera-registered processional companies, from outer tributaries to the royal avenue."""

from pathlib import Path
import sys
import numpy as np
import moderngl as gl
from PIL import Image
from cast_atlas import work as atlas_dir
from registered import original_time, song, stride, vec, buffer, setu, writer
from standards import Standards
from p3d.api import CameraState

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stride"))
from shot import reader, QUAD
from deliver import folder

sys.path.append(str(Path(__file__).resolve().parents[2]))
from concert_runtime import require_success

work = atlas_dir
source = folder / "Almighty God - Starlight Procession 1080p60.mp4"
# Unmodified handles on both sides begin on an intra picture.
handles = ((96, 100), (116, 128), (130, 156), (156, 162))
windows = ((5867, 5970), (7025, 7562), (7824, 8356), (8496, 9256), (9366, 9642))
palette = np.array(
    [
        [0.86, 0.79, 1.0],
        [0.74, 0.91, 1.0],
        [0.97, 0.80, 0.78],
        [0.78, 0.96, 0.91],
        [1.0, 0.92, 0.73],
        [0.81, 0.80, 0.99],
    ]
)


def companies():
    rng = np.random.default_rng(82906)
    groups = []
    for side in (-1, 1):
        for arm, (offset, width, count) in enumerate(
            [(7, 16, 14), (27, 23, 23), (57, 27, 30), (94, 34, 36), (142, 35, 37), (198, 40, 42)]
        ):
            rows = np.arange(360)
            r, k = np.meshgrid(rows, np.arange(count), indexing="ij")
            z = -236 + 1.39 * r + 0.28 * (k % 2) + rng.uniform(-0.26, 0.26, r.shape)
            # Curved tributaries fan out behind the camera and narrow toward the church.
            fan = 0.38 + 0.71 / (1 + np.exp(-(z + 83) / 55.0))
            df = 0.71 / (55 * (2 + 2 * np.cosh((z + 83) / 55.0)))
            curve = 3.8 + 2.1 * arm
            bends = curve * np.sin(z * 0.022 + 0.46 * arm + side) + 0.9 * np.sin(z * 0.068 + arm)
            spacing = 0.82 + 0.14 * np.cos(z * 0.041 + arm) + 0.15 * (k / count)
            z += 6.0 * np.sin(k / count * 3.6 + arm * 0.42) + 1.9 * np.sin(z * 0.04 + k * 0.22)
            column = offset + width * spacing * (k + 0.5) / count
            x = side * (4.8 + fan * column + bends) + rng.uniform(-0.17, 0.17, r.shape)
            slope = side * (
                df * column
                + curve * 0.022 * np.cos(z * 0.022 + 0.46 * arm + side)
                + 0.061 * np.cos(z * 0.068 + arm)
            )
            # Stagger the ends of each company: openings remain visible in an aerial.
            section = (
                r
                + arm * 11
                + int(side > 0) * 13
                + np.round(7 * np.sin(k / count * np.pi + 0.7 * arm))
            ) % 46
            keep = (section < (43 - arm % 3)) & (rng.uniform(size=r.shape) > 0.055)
            regional = palette[(arm + int(side > 0) * 2) % len(palette)]
            individual = palette[rng.integers(0, len(palette), size=r.shape)]
            color = (
                0.42 * regional + 0.34 * individual + 0.24 * np.array([1.0, 0.86, 0.78])
            ) * rng.uniform(0.60, 1.02, r.shape)[:, :, None]
            h = rng.uniform(0.97, 1.25, r.shape)
            phase = rng.uniform(-0.16, 0.16, r.shape) + r * 0.113 + arm * 0.19 + side * 0.21
            groups.append(
                np.c_[
                    x[keep],
                    z[keep],
                    slope[keep],
                    phase[keep],
                    h[keep],
                    color[keep],
                    (r[keep] % 46) / 46,
                ]
            )
    walkers = vec(np.vstack(groups))
    royals = []
    for side in (-1, 1):
        for row in range(150):
            if row % 19 in (12, 13, 17, 18):
                continue
            for rank in range(2 if row % 19 < 5 else 1):
                z = -197 + row * 2.46 + 0.86 * rank + 0.43 * (side > 0)
                x = side * (2.45 + rank * 1.61 + 0.49 * np.sin(row * 0.07) + 0.12 * (row % 3))
                royals.append(
                    [
                        x,
                        z,
                        0.0,
                        row * 0.14 + rank * 0.32 + 0.31 * (side > 0),
                        1.18 + rng.uniform(-0.045, 0.065),
                        1.16,
                        0.99,
                        0.83,
                        row % 16 / 16,
                    ]
                )
    return walkers, vec(royals)


VS = """#version 330
in vec2 corner;in vec4 path;in float scale;in vec3 color;in float cohort;
uniform float starlit;uniform mat4 vp;uniform vec3 eye;uniform float phase,travel,royal,reflected,lowCourt,arrival;
out float invDepth;out vec2 uv;flat out vec4 cells;flat out vec3 dye;flat out float strength;flat out float exposure;
void main(){
 float x=path.x+path.z*travel;vec3 p=vec3(x,0.,path.y+travel);
 float meters=distance(p,eye);vec3 toward=normalize(eye-(p+vec3(0.,.96*scale,0.)));
 vec3 right=normalize(cross(vec3(0,1,0),toward));vec3 up=normalize(cross(toward,right));
 float heading=atan(path.z),az=atan(toward.x,toward.z)-heading;
 float elev=degrees(asin(clamp(toward.y,-1.,1.)));
 float angle=mod(floor(az*12./6.283185+.5),12.);
 float e=clamp(floor((elev+12.)/25.),0.,2.);
 float anim=fract(phase+path.w)*17.;float p0=floor(anim);
 cells=vec4((e*12.+angle)*17.+p0,(e*12.+angle)*17.+mod(p0+1.,17.),fract(anim),royal);
 vec3 q=p+(vec3(0,.96,0)+1.5*(right*corner.x+up*corner.y))*scale;
 if(reflected>.5)q.y=-q.y;
 gl_Position=vp*vec4(q,1.);invDepth=1./(1.+max(gl_Position.w,0.)*.025);uv=corner*.5+.5;
 float low=1.-smoothstep(6.,18.,eye.y);
 float nearClip=mix(mix(4.,10.+royal*5.,low),18.,lowCourt);
 exposure=mix(1.,.18+.04*(1.-low),smoothstep(15.,205.,meters))*(1.-.62*lowCourt);
 exposure*=mix(1.,.65,low);
 // Keep the terraces readable across the depth of the landscape.
 exposure*=mix(.43,1.,smoothstep(-233.,-128.,p.z));
 if(royal>.5)exposure*=mix(.92,1.18,smoothstep(7.,39.,eye.y));
 strength=smoothstep(nearClip,nearClip+4.,meters)*mix(1.,.67,smoothstep(80.,290.,meters));
 if(lowCourt>.5)strength*=smoothstep(10.,20.,abs(x))*(1.-royal)+royal*smoothstep(31.,45.,meters);
 if(arrival>.5)strength*=smoothstep(13.,23.,meters)*(1.-smoothstep(44.,73.,meters));
 // A restrained relay of gleams travels through one company at a time on the beat.
 float glint=.5+.5*cos(6.283*(phase*1.0+cohort*.60-path.y*.006));
 dye=color*(.91+.15*pow(glint,5.));
 if(starlit>.5){
   float farFade=smoothstep(38.,210.,meters);
   exposure=mix(1.04,.31,farFade);
   strength*=mix(.92,.69,farFade);
 }
 if(reflected>.5)strength*=.15*exp(-meters*.008);
 if(gl_Position.w<2.||strength<.004)gl_Position=vec4(4,4,4,1);
}"""
FS = """#version 330
in float invDepth;in vec2 uv;flat in vec4 cells;flat in vec3 dye;flat in float strength;flat in float exposure;
uniform sampler2DArray pilgrims,regalia;uniform float reflected;
layout(location=0) out vec4 pixel;layout(location=1) out vec4 covered;
void main(){
 vec4 a,b;
 if(cells.w>.5){a=texture(regalia,vec3(uv,cells.x));b=texture(regalia,vec3(uv,cells.y));}
 else{a=texture(pilgrims,vec3(uv,cells.x));b=texture(pilgrims,vec3(uv,cells.y));}
 vec4 s=mix(a,b,cells.z);
 if(s.a<.006)discard;
 float g=strength*(reflected>.5?.86:1.);
 pixel=vec4(s.rgb*dye*g*exposure*(cells.w>.5?.79:.75),s.a*g*.97);
 covered=reflected>.5 ? vec4(0.) : vec4(invDepth*pixel.a,0.,0.,pixel.a);
}"""
COMP = """#version 330
in vec2 st;uniform sampler2D plate,castTex;uniform float fade,lyrics,behindHorses,arrival;out vec4 pixel;
void main(){
 vec3 src=texture(plate,vec2(st.x,1.-st.y)).rgb;
 vec4 actors=texture(castTex,st);vec3 soft=textureLod(castTex,st,2.8).rgb;
 vec3 halo=textureLod(castTex,st,4.6).rgb;
 float logo=1.-smoothstep(.072,.100,length((st-vec2(.084,.105))*vec2(1.77,1.)));
 float y=dot(src,vec3(.24,.63,.13));
 float type=lyrics*smoothstep(.40,.76,y)*smoothstep(.32,.47,st.y)*(1.-smoothstep(.78,.88,st.y));
 float gain=fade*(1.-logo)*(1.-type);
 if(arrival>.5){
   float sat=max(src.r,max(src.g,src.b))-min(src.r,min(src.g,src.b));
   gain*=.75*(1.-smoothstep(.465,.515,st.y))*(1.-.72*smoothstep(.17,.4,sat));
 }
 vec3 lit=src*(1.-actors.a*.68)+actors.rgb*(1.-src*.71)+(1.-src)*(.115*soft+.055*halo);
 // In the low royal shot the horses already occupy the foreground plate.
 // Preserve their luminous legs and reflections as the outer ranks pass behind.
 vec3 back=src+(1.-src)*actors.rgb*.36*(1.-smoothstep(.18,.61,y));
 lit=mix(lit,back,behindHorses);
 pixel=vec4(mix(src,lit,gain),1.);
}"""


def arrival_camera(t):
    # The delivered crown shot uses its own camera. These three solves register
    # the twelve crown centres in that take to the original paired royal ranks.
    knots = np.array([156.35, 158.0, 160.25])
    samples = np.array(
        [
            [8.043, 5.091, -39.347, -0.28372, -0.10104],
            [7.997, 5.317, -37.411, -0.26543, -0.10005],
            [7.271, 5.434, -35.774, -0.23136, -0.09844],
        ]
    )
    pos = np.array([np.interp(t, knots, v) for v in samples.T])
    yaw, pitch = pos[3:]
    eye = pos[:3]
    forward = np.array([np.sin(yaw) * np.cos(pitch), np.sin(pitch), -np.cos(yaw) * np.cos(pitch)])
    return CameraState(eye, eye + forward, fov=50.0)


class Waves:
    def __init__(self, population=companies, starlight=None):
        self.c = c = gl.create_standalone_context(require=330)
        self.base = c.texture((1920, 1080), 3)
        self.light = c.texture((1920, 1080), 4)
        self.lights_only = c.framebuffer([self.light])
        self.cover = c.texture((1920, 1080), 4) if starlight else None
        self.actors = c.framebuffer([self.light, self.cover]) if starlight else self.lights_only
        self.out = c.framebuffer([c.texture((1920, 1080), 4)])
        self.p = c.program(vertex_shader=VS, fragment_shader=FS)
        self.combine = c.program(vertex_shader=QUAD, fragment_shader=COMP)
        quad = buffer(c, [(-1, -1), (1, -1), (-1, 1), (1, 1)])
        self.screen = c.vertex_array(self.combine, [(quad, "2f", "p")])
        self.passes = []
        for tag, rows in zip(("pilgrim", "king"), population()):
            atlas = np.load(atlas_dir / (tag + "-gait.npy"))
            layers, h, w, _ = atlas.shape
            tex = c.texture_array((w, h, layers), 4, atlas.tobytes())
            tex.build_mipmaps()
            tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
            buf = c.buffer(reserve=rows.nbytes, dynamic=True)
            va = c.vertex_array(
                self.p,
                [
                    (quad, "2f", "corner"),
                    (buf, "4f 1f 3f 1f /i", "path", "scale", "color", "cohort"),
                ],
            )
            self.passes.append((tex, rows, buf, va))
        print("World population", *[len(r) for _, r, _, _ in self.passes], flush=True)
        self.standards = Standards(c, self.passes[0][1])
        self.glints = starlight(c, self.passes) if starlight else None
        self.cache = {}

    def frame(self, n):
        active = next(((a, b) for a, b in windows if a <= n < b), None)
        c = self.c
        self.actors.use()
        self.actors.clear()
        if active:
            t = original_time(n)
            cam = arrival_camera(n / 60) if n >= 9366 else song.CAMERA.state(t)
            phase = stride(t)
            travel_stage = 42.0 if n < 6000 else 19.0 if n < 7600 else 0.0
            tr = travel_stage - 1.3 * (min(t, 156.0) - 134.54) - 0.42 * max(0.0, t - 156.0)
            vp = cam.proj() @ cam.view()
            royalshot = float(8922 <= n < 9256)
            c.enable(gl.BLEND)
            c.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
            for i, (tex, _, _, _) in enumerate(self.passes):
                tex.use(i)
            setu(
                self.p,
                starlit=float(self.glints is not None),
                vp=vp,
                eye=cam.pos,
                phase=phase,
                travel=tr,
                lowCourt=royalshot,
                arrival=float(n >= 9366),
                pilgrims=0,
                regalia=1,
            )
            counts = []
            for i, (_, rows, buf, va) in enumerate(self.passes):
                key = (active[0], n // 4, i)
                if key not in self.cache:
                    world = np.column_stack(
                        (rows[:, 0] + rows[:, 2] * tr, rows[:, 4], rows[:, 1] + tr)
                    )
                    xy, z = cam.project(world)
                    visible = (
                        (z > 2)
                        & (z < 465)
                        & (xy[:, 0] > -0.16)
                        & (xy[:, 0] < 1.16)
                        & (xy[:, 1] > -0.19)
                        & (xy[:, 1] < 1.15)
                    )
                    if n < 6000:
                        visible &= (
                            (rows[:, 1] > -68)
                            if i
                            else (np.cos(rows[:, 0] * 0.047 + rows[:, 1] * 0.024) > -0.27)
                        )
                    elif n < 7600 and i:
                        visible &= rows[:, 1] > -124
                    elif n >= 9366:
                        if i:
                            visible[:] = False
                        else:
                            visible &= (z > 12) & (z < 74) & (np.abs(world[:, 0]) > 10)
                    if royalshot:
                        visible &= z > (28 if i else 19)
                    ids = np.flatnonzero(visible)
                    ids = ids[np.argsort(-z[ids])]
                    if len(ids):
                        buf.write(np.ascontiguousarray(rows[ids]))
                    self.cache[key] = len(ids)
                counts.append(self.cache[key])
            for refl in (1.0, 0.0):
                for i, (_, _, _, va) in enumerate(self.passes):
                    setu(self.p, royal=float(i), reflected=refl)
                    if counts[i]:
                        va.render(gl.TRIANGLE_STRIP, vertices=4, instances=counts[i])
            if self.glints:
                self.lights_only.use()
                self.cover.use(5)
                self.glints.draw(cam, vp, t, phase, tr, counts, royalshot, n >= 9366)
            if not royalshot and n < 9366:
                self.standards.draw(cam, vp, t, phase, tr, travel_stage)
            c.disable(gl.BLEND)
            a, b = active
            fade = min(1.0, (n - a + 1) / 10, (b - n) / 11)
        else:
            fade = 0.0
        self.light.build_mipmaps()
        self.out.use()
        self.base.use(0)
        self.light.use(1)
        lyrics = float(8080 <= n < 8356 or 8922 <= n < 9256 or n >= 9366)
        setu(
            self.combine,
            plate=0,
            castTex=1,
            fade=fade,
            lyrics=lyrics,
            behindHorses=float(8922 <= n < 9256),
            arrival=float(n >= 9366),
        )
        self.screen.render(gl.TRIANGLE_STRIP)
        if active:
            return counts

    def proof(self):
        for n in (5905, 7110, 7358, 7911, 8161, 8554, 8797, 8908, 9110, 9480):
            s = reader(source, n, 1, "rgb24")
            self.base.write(s.stdout.read(1920 * 1080 * 3))
            require_success(s.wait(), "Frame reader")
            print(n, self.frame(n), flush=True)
            im = Image.frombytes("RGB", (1920, 1080), self.out.read(components=3)).transpose(
                Image.Transpose.FLIP_TOP_BOTTOM
            )
            im.resize((960, 540), Image.Resampling.LANCZOS).save(
                work / f"frame-{n}.jpg", quality=91
            )

    def render(self):
        enc = writer()
        for a, b in handles:
            if len(sys.argv) > 1 and str(a) not in sys.argv[1:]:
                continue
            name = work / f"scene-{a}.mp4"
            tmp = name.with_suffix(".tmp.mp4")
            tmp.unlink(missing_ok=True)
            require_success(enc.startFilm(bytes(tmp), 1920, 1080), "startFilm")
            # Decode the native master once per range, including the handles that
            # let the rest of the H.264 master be carried through losslessly.
            import subprocess

            s = subprocess.Popen(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-loglevel",
                    "error",
                    "-ss",
                    str(a),
                    "-hwaccel",
                    "videotoolbox",
                    "-i",
                    str(source),
                    "-map",
                    "0:v",
                    "-frames:v",
                    str((b - a) * 60),
                    "-pix_fmt",
                    "rgb24",
                    "-f",
                    "rawvideo",
                    "-",
                ],
                stdout=subprocess.PIPE,
            )
            for n in range(a * 60, b * 60):
                raw = s.stdout.read(1920 * 1080 * 3)
                assert len(raw) == 1920 * 1080 * 3
                self.base.write(raw)
                self.frame(n)
                require_success(enc.submitFilmFrame(self.out.glo), "submitFilmFrame")
            require_success(s.wait(), "Frame reader")
            require_success(enc.endFilm(), "endFilm")
            tmp.replace(name)
            print("Encoded", a, b, flush=True)


if __name__ == "__main__":
    s = Waves()
    if "--proof" in sys.argv:
        s.proof()
    else:
        s.render()
