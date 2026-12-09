from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import ENGINE, require_success

from math import sin, cos, pi
import subprocess as sp
import numpy as np
import moderngl as gl
from PIL import Image
from models import korea, us, uk, work

here = Path(__file__).resolve().parent
prev = here.parent / "FirstLight"
sys.path.insert(0, str(prev))
from card import Cards, text_layer
from camera import ENV, PULSE, START

root = ENGINE
sys.path.insert(0, str(root / "engine"))
from p3d import brand

base = here.parents[1] / "outputs/First-Light-1080p60.mp4"
# Use the original musical cut frames. Numbers specify frames on the 60 fps picture track.
cues = [
    (1712, 2026, "c1"),
    (round(START[11] * 60), 3187, "korea"),
    (3187, 3476, "c2"),
    (5328, 5661, "c3"),
    (round(START[23] * 60), round(START[24] * 60), "us"),
    (7494, 7750, "c4"),
    (9238, 9507, "c5"),
    (round(START[38] * 60), round(START[39] * 60), "uk"),
]
names = ["korea", "us", "uk"]
ink = {
    "korea": (
        "REPUBLIC OF KOREA   /   2015",
        "Presidential Group Citation",
        "World Mission Society Church of God",
    ),
    "us": (
        "UNITED STATES",
        "President’s Volunteer Service Award",
        "World Mission Society Church of God",
    ),
    "uk": (
        "UNITED KINGDOM   /   2016",
        "The Queen’s Award for Voluntary Service",
        "UK Zion   ·   World Mission Society Church of God",
    ),
}


def unit(v):
    return v / max(np.linalg.norm(v), 1e-8)


def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def mix(a, b, x):
    return np.array(a) * (1 - x) + np.array(b) * x


def setu(pr, **args):
    for k, v in args.items():
        if k not in pr:
            continue
        if isinstance(v, np.ndarray) and v.ndim == 2:
            pr[k].write(np.ascontiguousarray(v.T, "f4"))
        else:
            pr[k].value = tuple(v) if isinstance(v, (list, np.ndarray, tuple)) else v


def matrix(eye, aim, fov, roll):
    fw = unit(aim - eye)
    rt = unit(np.cross(fw, [0, 1, 0]))
    up = np.cross(rt, fw)
    r = np.deg2rad(roll)
    rt, up = rt * cos(r) + up * sin(r), up * cos(r) - rt * sin(r)
    view = np.eye(4)
    view[:3, :3] = [rt, up, -fw]
    view[:3, 3] = -view[:3, :3] @ eye
    ln = np.tan(fov * pi / 360)
    proj = np.array(
        [[1 / (ln * 16 / 9), 0, 0, 0], [0, 1 / ln, 0, 0], [0, 0, -1.0002, -0.10], [0, 0, -1, 0]]
    )
    return fw, rt, up, ln, proj @ view


def model(x, y, z, s, angle=0):
    r = np.deg2rad(angle)
    m = np.eye(4)
    m[:3, :3] = s * np.array([[cos(r), 0, sin(r)], [0, 1, 0], [-sin(r), 0, cos(r)]])
    m[:3, 3] = [x, y, z]
    return m


class Film:
    def __init__(self, w, h, include_choir=True):
        C = self.c = gl.create_standalone_context(require=330)
        self.w = w
        self.h = h
        self.surf = C.program(
            vertex_shader=(here / "surface.vert").read_text(),
            fragment_shader=(here / "surface.frag").read_text(),
        )
        self.star = C.program(
            vertex_shader=(here / "points.vert").read_text(),
            fragment_shader=(prev / "swarm.frag").read_text(),
        )
        quad = C.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes())
        qvs = (
            "#version 330\nin vec2 p;out vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0.,1.);}"
        )

        def quadprog(src):
            p = C.program(vertex_shader=qvs, fragment_shader=src)
            return p, C.vertex_array(p, [(quad, "2f", "p")])

        self.bg, self.bq = quadprog((here / "sky.frag").read_text())
        self.grade, self.gq = quadprog(
            (prev / "grade.frag")
            .read_text()
            .replace(
                "uniform sampler2D frameTex;",
                "uniform float lowerShade;uniform sampler2D frameTex;",
            )
            .replace(
                "result=vec4(clamp(c,0.,1.),1.);",
                "float foot=(1.-smoothstep(.02,.37,uv.y))*(1.-smoothstep(.26,.65,uv.x));c*=1.-.57*lowerShade*foot;result=vec4(clamp(c,0.,1.),1.);",
            )
        )
        self.hdr = C.texture((w, h), 4, dtype="f2")
        self.hdr.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        self.hdr.repeat_x = self.hdr.repeat_y = False
        self.scene = C.framebuffer([self.hdr], C.depth_renderbuffer((w, h)))
        self.out = C.framebuffer([C.texture((w, h), 3)])

        def stars(ar):
            return C.vertex_array(
                self.star,
                [
                    (
                        C.buffer(np.ascontiguousarray(ar, "f4").tobytes()),
                        "3f 3f f f 2f",
                        "pos",
                        "tint",
                        "sz",
                        "kind",
                        "seed",
                    )
                ],
            )

        self.comet = C.program(
            vertex_shader=(here / "approach.vert").read_text(),
            fragment_shader=(prev / "swarm.frag").read_text(),
        )
        self.paths = {}
        self.obj = {}
        for k, build in zip(names, [korea, us, uk]):
            f, p = build().results()
            self.obj[k] = (
                C.vertex_array(
                    self.surf,
                    [(C.buffer(f.tobytes()), "3f 3f 3f f", "pos", "norm", "tint", "material")],
                ),
                stars(p),
            )
            rr = np.random.default_rng(5326 + len(k))
            edges = p[p[:, 7] > 0.5]
            ii = rr.choice(len(edges), 1800, replace=False)
            sel = edges[ii]
            buf = np.repeat(np.c_[sel[:, :3], rr.random((len(sel), 2))].astype("f4"), 11, axis=0)
            self.paths[k] = C.vertex_array(
                self.comet, [(C.buffer(buf.tobytes()), "3f 2f", "goal", "grain")]
            )
        rng = np.random.default_rng(73484)
        n = 13800
        pos = np.c_[rng.uniform(-47, 47, n), rng.uniform(-0.03, 27, n), rng.uniform(-57, 27, n)]
        s = rng.random((n, 2))
        col = mix([0, 0, 0], [1, 1, 1], 1.0) * np.array([0.67, 0.75, 1.0]) + s[
            :, 0, None
        ] * np.array([0.40, -0.09, -0.43])
        self.field = stars(
            np.c_[pos, col, 0.018 + 0.068 * s[:, 1] ** 4 + 0.12 * s[:, 0] ** 63, np.ones(n), s]
        )
        n = 6200
        s = rng.random((n, 2))
        z = rng.uniform(-24, 19, n)
        x = 2.95 * np.sin(z * 0.25) + 0.57 * np.sin(z * 0.96) + rng.normal(0, 0.25, n)
        y = (
            0.77
            + 1.6 * (0.5 + 0.5 * np.sin(z * 0.31))
            + 0.2 * np.sin(z * 1.63)
            + rng.normal(0, 0.16, n)
        )
        self.trails = stars(
            np.c_[
                x,
                y,
                z,
                np.tile([0.94, 0.60, 0.28], (n, 1)),
                0.015 + 0.026 * s[:, 0] ** 5,
                np.ones(n),
                s,
            ]
        )
        if include_choir:
            motion = (work / "choir-motion-offset.npy").exists()
            a = np.load(work / ("choir-motion-base.npy" if motion else "choir.npy"))
            isbook = a[:, 8] > 0.5
            col = np.clip(a[:, 3:6], 0.001, 4.0) ** 0.65
            col[isbook] = [1.34, 0.65, 0.12]
            col[~isbook] *= np.array([0.66, 0.85, 1.18])
            sz = np.clip(0.013 + 1.55 * a[:, 6], 0.014, 0.10)
            delta = np.load(work / "choir-motion-offset.npy") if motion else np.zeros_like(a[:, :3])
            vs = (
                (here / "points.vert")
                .read_text()
                .replace("in vec3 pos,tint;", "in vec3 pos,tint,displacement;")
                .replace(
                    "vec3 p=pos;", "vec3 p=pos+displacement*(.5+.5*sin(t*1.68+.09*pos.z+beat*.18));"
                )
            )
            self.chprog = C.program(
                vertex_shader=vs, fragment_shader=(prev / "swarm.frag").read_text()
            )
            arr = np.c_[
                a[:, :3], col, sz, np.full(len(a), 4), rng.random((len(a), 2)), delta
            ].astype("f4")
            self.choir = C.vertex_array(
                self.chprog,
                [
                    (
                        C.buffer(arr.tobytes()),
                        "3f 3f f f 2f 3f",
                        "pos",
                        "tint",
                        "sz",
                        "kind",
                        "seed",
                        "displacement",
                    )
                ],
            )
            from models import Object

            risers = Object()
            for j in range(4):
                y = 0.16 + 0.55 * j
                z = 0.57 - j * 1.30
                w = 22.45 - j * 0.65
                risers.box(
                    0, y / 2 - 0.03, z - 0.70, w, max(0.07, y - 0.06), 1.4, (0.026, 0.05, 0.10)
                )
                risers.line(
                    (-w / 2, y - 0.055, z), (w / 2, y - 0.055, z), (0.33, 0.52, 0.86), 0.019
                )
            rf, rp = risers.results()
            self.obj["steps"] = (
                C.vertex_array(
                    self.surf,
                    [(C.buffer(rf.tobytes()), "3f 3f 3f f", "pos", "norm", "tint", "material")],
                ),
                stars(rp),
            )
        self.cards = Cards(C, w, h, brand, root)
        fonts = root / "tools/mgl/type"
        for key, rows in ink.items():
            for j, s in enumerate(rows):
                font = (
                    "cormorant-garamond-latin-600-normal.ttf"
                    if j == 1
                    else "jost-latin-500-normal.ttf"
                )
                im = text_layer(
                    s,
                    fonts / font,
                    134,
                    (255, 246, 221) if j == 1 else (253, 225, 179),
                    10 if j == 0 else 1,
                )
                tex = C.texture(im.size, 4, im.tobytes())
                tex.build_mipmaps()
                tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
                tex.repeat_x = tex.repeat_y = False
                self.cards.g[key + str(j)] = (tex, im.width / im.height)

    def frame(self, frame, cue, read=True):
        start, end, key = cue
        t = frame / 60.0
        u = (frame - start) / (end - start)
        e = 0.39 * u + 0.61 * ease(u)
        choir = key[0] == "c"
        en = float(ENV[min(frame, len(ENV) - 1)])
        beat = float(PULSE[min(frame, len(ENV) - 1)])
        br = 0.36 + 0.56 * t / 210
        C = self.c
        main = self.scene
        main.use()
        main.depth_mask = True
        main.clear(0, 0, 0, 1, depth=1)
        C.disable(gl.BLEND | gl.DEPTH_TEST)
        if choir:
            idx = int(key[1]) - 1
            angles = [(-22, 14), (22, -14), (-18, 19), (17, -21), (-21, 11)][idx]
            a = np.deg2rad(mix(*angles, e))
            dd = mix([16.4, 18.2, 15.8, 17.8, 16.5][idx], [14.4, 15.0, 17.9, 14.5, 17.6][idx], e)
            eye = np.array(
                [
                    sin(a) * dd,
                    mix([2.5, 4.1, 2.4, 3.4, 2.4][idx], [3.8, 2.7, 4.6, 2.6, 4.0][idx], e),
                    cos(a) * dd,
                ]
            )
            aim = np.array([0.32 * sin(u * pi), 1.76, -1.5])
            fov = 47 + 2 * sin(u * pi)
            roll = 0.9 * sin(u * pi) * (1 if idx % 2 else -1)
            hero = None
            form = 1.0
            items = [
                (
                    names[(idx + j) % 3],
                    model(sign * (11.7 + 0.6 * j), 0.08, -5.6 - 7 * j, 1.12, -sign * 24),
                    1.0,
                    0.55,
                    False,
                )
                for j in range(2)
                for sign in [-1, 1]
            ]
        else:
            hero = key
            idx = names.index(key)
            sign = (-1, 1, -1)[idx]
            mx = 0.10 if key != "uk" else -0.17
            # Camera crosses a near object plane, tracks the formation, then arcs past its bevels.
            eye = mix([sign * 2.5, 1.15, 10.4], [sign * -0.98, 2.75, 5.85], e)
            eye[0] += 0.75 * sign * sin(u * pi)
            aim = mix([-0.55, 2.13, -0.12], [-0.72 + mx, 2.03, -0.10], e)
            fov = mix(44.5, 49.5, e)
            roll = sign * (3.2 * (1 - e) - 0.7 * e)
            form = ease((u + 0.01) / (0.46 if key == "us" else 0.42))
            items = [(hero, model(0.05, 0.04, 0, 1.0, sign * (-8 + 13 * e)), form, 1.0, True)]
            for j in range(4):
                for side in [-1, 1]:
                    other = names[(idx + 1 + j + (1 if side > 0 else 0)) % 3]
                    z = 6.25 - 4.45 * j
                    s = (0.68, 0.80, 0.78, 0.70)[j]
                    x = side * (4.32 + 0.55 * (j % 2))
                    items.append(
                        (
                            other,
                            model(x, 0.07, z, s, -side * (29 + 6 * j)),
                            1.0,
                            0.38 + 0.08 * j,
                            False,
                        )
                    )
        if choir:
            items.append(("steps", np.eye(4), 1.0, 0.66, False))
        fw, rt, up, ln, M = matrix(eye, aim, fov, roll)
        setu(self.bg, eye=eye, fw=fw, rt=rt, up=up, ln=ln, t=t, br=br, beat=beat)
        self.bq.render(gl.TRIANGLE_STRIP)
        C.enable(gl.PROGRAM_POINT_SIZE | gl.DEPTH_TEST)

        def star(va, m, form, gain, reflection=1.0, isch=0.0, count=-1):
            setu(
                self.chprog if isch else self.star,
                vp=M,
                model=m,
                t=t,
                form=float(form),
                mirror=reflection,
                pixels=self.h / ln * 0.76,
                gain=gain,
                beat=beat,
                isChoir=isch,
            )
            va.render(gl.POINTS, vertices=count)

        def surfaces(mir):
            main.depth_mask = True
            C.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
            for name, mo, fr, ga, _ in items:
                if fr < 0.37:
                    continue
                setu(
                    self.surf,
                    vp=M,
                    model=mo,
                    t=t,
                    form=float(fr),
                    mirror=mir,
                    gain=ga,
                    beat=beat,
                    eye=eye,
                )
                self.obj[name][0].render()

        def embers(mir):
            main.depth_mask = False
            C.blend_func = (gl.ONE, gl.ONE)
            for name, mo, fr, ga, primary in items:
                if mir < 0 and not primary:
                    continue
                star(self.obj[name][1], mo, fr, ga * (0.77 if not primary else 1.10), mir)

        C.enable(gl.BLEND)
        main.depth_mask = False
        C.blend_func = (gl.ONE, gl.ONE)
        star(self.field, np.eye(4), 1.0, 0.60 + br * 0.47, count=int(5300 + br * 6600))
        star(self.trails, model(0, 0, 0, 1.0, t * 0.30), 1.0, 0.34 + 0.16 * br)
        surfaces(-1.0)
        embers(-1.0)
        surfaces(1.0)
        embers(1.0)
        if hero:
            setu(self.comet, vp=M, model=items[0][1], u=u, t=t, height=float(self.h), beat=beat)
            self.paths[hero].render(gl.POINTS)
        if choir:
            star(self.choir, model(0, 0.16, 0, 1.0), 1.0, 0.85, 1.0, 1.0)
            star(self.choir, model(0, 0.16, 0, 1.0), 1.0, 0.48, -1.0, 1.0)
        main.depth_mask = True
        self.hdr.build_mipmaps()
        self.out.use()
        C.disable(gl.DEPTH_TEST | gl.BLEND)
        self.hdr.use(0)
        setu(
            self.grade,
            frameTex=0,
            T=t,
            screenH=float(self.h),
            lowerShade=float(not choir),
            dawn=br * 0.72,
            energy=en,
            day=0.0,
            card=0.0,
        )
        self.gq.render(gl.TRIANGLE_STRIP)
        self.cards.paint(t)
        if hero:
            alpha = ease(u / 0.15) * (1.0 - ease((u - 0.90) / 0.10))
            wid = {"korea": 0.66, "us": 0.79, "uk": 0.86}[hero]
            for j, y, w in [
                (0, -0.56, 0.31),
                (1, -0.658, wid),
                (2, -0.75, 0.46 if hero != "uk" else 0.56),
            ]:
                self.cards.show(hero + str(j), (-0.84 + w / 2, y), w, alpha, 1.0, True)
        if read:
            return self.out.read(components=3, alignment=1)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--proof", action="store_true")
    ap.add_argument("--only", default="all")
    args = ap.parse_args()
    chosen = [
        cue for cue in cues if args.only == "all" or ((cue[2][0] == "c") == (args.only == "choir"))
    ]
    f = (
        Film(900, 506, any(k[2].startswith("c") for k in chosen))
        if args.proof
        else Film(1920, 1080, any(k[2].startswith("c") for k in chosen))
    )
    for cue in chosen:
        a, b, k = cue
        if args.proof:
            for u in [0.09, 0.31, 0.66, 0.94]:
                im = Image.frombytes(
                    "RGB", (f.w, f.h), f.frame(int(a + (b - a) * u), cue)
                ).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                im.save(work / f"{k}-{int(u * 100)}.jpg", quality=91)
        else:
            dest = work / (k + ".mp4")
            if dest.exists():
                continue
            temp = work / (k + "-writing.mp4")
            cmd = [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                "1920x1080",
                "-r",
                "60",
                "-i",
                "-",
                "-an",
                "-filter_threads",
                "2",
                "-vf",
                "vflip,scale=out_color_matrix=bt709,format=nv12",
                "-c:v",
                "h264_videotoolbox",
                "-profile:v",
                "high",
                "-b:v",
                "25M",
                "-bf",
                "0",
                "-g",
                "120",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-colorspace",
                "bt709",
                str(temp),
            ]
            with sp.Popen(cmd, stdin=sp.PIPE) as enc:
                for n in range(a, b):
                    enc.stdin.write(f.frame(n, cue))
                enc.stdin.close()
                require_success(enc.wait(), "ffmpeg encoder")
            temp.rename(dest)
            print(k, a, b, flush=True)
