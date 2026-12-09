"""Render the Almighty God cast and their playing cycles alone, against moving starlight."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

import subprocess as sp
import numpy as np, moderngl as gl
from PIL import Image

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "AlmightyProcession"))
from source import song, root as root
from p3d.api import Scene, CameraState

stage = song.S_STAGE

w = Path("/private/tmp/s10-inside")
scene = Scene()
stage.add(scene)
cast = {
    "choir",
    "choir hearts",
    "song books",
    "orchestra",
    "instruments",
    "conductor",
    "baton",
    "hero singers 0",
    "hero singers 1",
    "hero singers 2",
}
entries = [e for e in scene.entries() if e.name in cast]
print("stage", [(e.name, type(e.pointset).__name__) for e in entries], flush=True)
# Persist poses under a shot-independent role. The upstream cache includes the addresses
# of Python gesture callbacks, which vary between launches for the instrument section.
pose_dir = w / "performers"
pose_dir.mkdir(exist_ok=True)
prototypes = {}
for entry in entries:
    subject = getattr(entry.pointset, "ps", entry.pointset)
    if not hasattr(subject, "protos"):
        continue
    live = np.zeros(len(subject.start), bool)
    for tm, dm in [(26.30, 4.82), (249.22, 2.72), (247.85, 4.27)]:
        live |= (
            (subject.start < tm + dm + 0.05)
            if subject.until is None
            else (subject.start < tm + dm + 0.05) & (subject.until + subject.fade >= tm)
        )
    for k, prototype in enumerate(subject.protos):
        if np.any(live & (subject.kind == k)):
            prototypes[entry.name.replace(" ", "_") + "-" + str(k)] = prototype
if "--bake" in sys.argv:
    name = sys.argv[-1]
    pr = prototypes[name]
    pr.bake()
    tmp = pose_dir / (name + ".partial.npz")
    np.savez(tmp, **pr._arrays())
    tmp.replace(pose_dir / (name + ".npz"))
    print("Baked", name, flush=True)
    sys.exit()
if "--prepare" in sys.argv:
    from concurrent.futures import ThreadPoolExecutor

    def make(name):
        if not (pose_dir / (name + ".npz")).exists():
            sp.run([sys.executable, __file__, "--bake", name], check=True)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(make, prototypes))
    sys.exit()
for name, pr in prototypes.items():
    f = pose_dir / (name + ".npz")
    if f.exists():
        pr._load(str(f))
if "--lighting" in sys.argv or "--smoke" in sys.argv:
    entries = [e for e in entries if e.name in ("choir", "instruments", "song books")]
    choir = scene.get("choir").ps
    for idx, pr in enumerate(choir.protos):
        if pr.seg is None:
            pr._load(str(pose_dir / f"choir-{idx % 2}.npz"))
ctx = gl.create_standalone_context(require=330)
W, H = 1920, 1080
vs = """#version 330
in vec3 p,light,nextP,nextLight;in float size,nextSize;uniform mat4 vp;uniform float fraction;out vec3 glow;void main(){vec4 q=vp*vec4(mix(p,nextP,fraction),1);gl_Position=q;gl_PointSize=clamp(1.24+mix(size,nextSize,fraction)*1420./max(1.,q.w),1.35,33.);glow=mix(light,nextLight,fraction);}"""
fs = """#version 330
in vec3 glow;out vec4 c;void main(){vec2 q=gl_PointCoord*2.-1.;float r=dot(q,q);c=vec4(glow*(exp(-r*4.9)+.04*exp(-r*1.5))*(1.-smoothstep(.7,1.,r)),1.);}"""
pr = ctx.program(vertex_shader=vs, fragment_shader=fs)
buf = ctx.buffer(reserve=32_000_000, dynamic=True)
buf2 = ctx.buffer(reserve=32_000_000, dynamic=True)
vao = ctx.vertex_array(
    pr,
    [(buf, "3f 3f f", "p", "light", "size"), (buf2, "3f 3f f", "nextP", "nextLight", "nextSize")],
)
hdr = ctx.texture((W, H), 3, dtype="f2")
hdr.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
hdr.repeat_x = hdr.repeat_y = False
dest = ctx.framebuffer([hdr])
out = ctx.framebuffer([ctx.texture((W, H), 3)])
quad = ctx.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes())
grade = ctx.program(
    vertex_shader="#version 330\nin vec2 p;out vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0,1);}",
    fragment_shader="""#version 330
in vec2 uv;uniform sampler2D tex,galaxy;out vec4 c;void main(){vec2 px=1./vec2(textureSize(tex,0));vec3 glow=vec3(0.);
for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){vec2 off=vec2(i,j);glow+=exp(-dot(off,off)*.40)*textureLod(tex,uv+off*px*4.,2.25).rgb;}
vec3 s=textureLod(tex,uv,0.).rgb+.061*glow;vec3 fig=pow(s/(s+.81),vec3(.57));
vec3 orig=texture(galaxy,vec2(uv.x,1.-uv.y)).rgb;
vec2 xy=(uv-vec2(.048,.081))*vec2(26.,25.);float logo=1.-smoothstep(.57,1.,length(xy));
vec3 bg=orig*mix(vec3(.27,.29,.40),vec3(1.),logo);
c=vec4(bg+fig*(1.-bg),1.);}""",
)
screen = ctx.vertex_array(grade, [(quad, "2f", "p")])
sky = ctx.texture((960, 540), 3)
sky.filter = (gl.LINEAR, gl.LINEAR)
grade["galaxy"] = 1
grade["tex"] = 0
encoder = native_library()


def snapshot(t):
    result = {}
    for e in entries:
        for j, b in enumerate(scene.collect(e, t)):
            p = b["pos"]
            gain = min(1.65, max(0.55, b["gain"]))
            size = b["size"]
            col = b["color"]
            alpha = b["alpha"] * b["emit"] * gain
            if b["kind"] == "line" and b.get("pos2") is not None:
                end = b["pos2"]
                ll = np.linalg.norm(end - p, axis=1)
                k = int(np.clip(np.percentile(ll, 95) * 105, 2, 24))
                p = (
                    p[:, None, :] + (end - p)[:, None, :] * np.linspace(0, 1, k)[None, :, None]
                ).reshape(-1, 3)
                size = np.repeat(size, k)
                col = np.repeat(col, k, axis=0)
                alpha = np.repeat(alpha, k)
            bright = np.clip(alpha, 0.0, 3.8) * (
                0.58 if e.name in ("orchestra", "choir", "conductor") else 0.79
            )
            data = np.c_[p, col * bright[:, None], size * 1.30].astype("f4")
            result[e.name, j] = data
    return result


def upload(left, right):
    aa = []
    bb = []
    for key in sorted(left.keys() | right.keys()):
        x = left.get(key)
        y = right.get(key)
        if x is not None and y is not None and len(x) == len(y):
            aa.append(x)
            bb.append(y)
        else:
            for track, item in [(0, x), (1, y)]:
                if item is None:
                    continue
                faded = item.copy()
                faded[:, 3:6] = 0
                aa.append(item if track == 0 else faded)
                bb.append(faded if track == 0 else item)
    a = np.concatenate(aa)
    b = np.concatenate(bb)
    buf.write(a)
    buf2.write(b)
    return len(a)


def frame(eye, target, npoints, fac):
    cam = CameraState(stage._P(*eye), stage._P(*target), fov=41)
    dest.use()
    dest.clear()
    ctx.enable(gl.PROGRAM_POINT_SIZE | gl.BLEND)
    ctx.blend_func = (gl.ONE, gl.ONE)
    pr["vp"].write(np.ascontiguousarray((cam.proj() @ cam.view()).T, "f4"))
    pr["fraction"] = fac
    vao.render(gl.POINTS, vertices=npoints)
    hdr.build_mipmaps()
    hdr.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
    out.use()
    ctx.disable(gl.BLEND)
    hdr.use(0)
    sky.use(1)
    screen.render(gl.TRIANGLE_STRIP)


positions = [
    (3187, 289, 26.30, [-12, 7.1, 47.0], [-7, 6.0, 44.0], [0, 2.0, 12.0]),
    (5498, 163, 249.22, [8.4, 5.8, 40.0], [6.0, 5.4, 38.0], [0.8, 2.0, 13.5]),
    (7494, 256, 247.85, [-1.8, 5.8, 41.0], [2.2, 6.1, 43.0], [0.0, 2.15, 12.0]),
]
if __name__ == "__main__":
    for a, count, tm, start, end, aim in positions:
        test = "--proof" in sys.argv or "--lighting" in sys.argv
        if "--smoke" in sys.argv:
            if a != 3187:
                continue
            count = 20
        file = w / (f"ensemble-{a}.mp4" if "--smoke" not in sys.argv else "cast-smoke.mp4")
        temp = file.with_name("partial-" + file.name)
        if file.exists() and not test:
            continue
        bg = here.parents[1] / "outputs/First-Light-1080p60.mp4"
        if not test:
            temp.unlink(missing_ok=True)
            require_success(encoder.startFilm(bytes(temp), W, H), "startFilm")
        decoder = sp.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-hwaccel",
                "videotoolbox",
                "-ss",
                str(83.91 + (count / 120 if test else 0)),
                "-i",
                str(bg),
                "-frames:v",
                str(1 if test else count),
                "-vf",
                "scale=960:540",
                "-filter_threads",
                "2",
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ],
            stdout=sp.PIPE,
        )
        right = None
        for n in [count // 2] if test else range(count):
            raw = decoder.stdout.read(960 * 540 * 3)
            assert len(raw) == 960 * 540 * 3
            sky.write(raw)
            if n % 4 == 0 or test:
                left = right if right is not None else snapshot(tm + n / 60)
                right = snapshot(tm + (n + 4) / 60)
                npoints = upload(left, right)
            u = n / count
            eye = np.array(start) * (1 - u) + np.array(end) * u
            frame(eye, aim, npoints, (n % 4) / 4)
            if test:
                Image.frombytes("RGB", (W, H), out.read(components=3, alignment=1)).transpose(
                    Image.Transpose.FLIP_TOP_BOTTOM
                ).resize((768, 432)).save(w / f"cast-{a}.jpg")
            else:
                require_success(encoder.submitFilmFrame(out.glo), "submitFilmFrame")
        decoder.stdout.close()
        require_success(decoder.wait(), "Frame reader")
        if not test:
            require_success(encoder.endFilm(), "endFilm")
            temp.replace(file)
        print(a, flush=True)
