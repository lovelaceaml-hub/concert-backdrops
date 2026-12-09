from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import ENGINE

import argparse, subprocess, math, time, os
import numpy as np, moderngl as gl
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from PIL import Image, ImageDraw
from geometry import violin, harp, staves, earth, unit, hall
from director import locate
from type_geo import letters

here = Path(__file__).resolve().parent
root = ENGINE
sys.path.insert(0, str(root / "tools/mgl"))
sys.path.insert(0, str(root / "engine"))
import s10
from p3d import brand

work = Path(os.environ.get("SYMPHONY_RENDER_DIR", "/private/tmp/s10-starlight/render"))
work.mkdir(parents=True, exist_ok=True)
audio = Path(os.environ.get("CONCERT_SONG10_SCORE", "/private/tmp/song10-concert-review/score.m4a"))


def smooth(a, b, t):
    v = np.clip((t - a) / (b - a), 0, 1)
    return float(v * v * (3 - 2 * v))


def window(t, a, b, c, d):
    return smooth(a, b, t) * (1 - smooth(c, d, t))


def setu(p, **kw):
    for k, v in kw.items():
        if k not in p:
            continue
        if isinstance(v, np.ndarray) and v.ndim == 2:
            p[k].write(np.ascontiguousarray(v.T, "f4"))
        else:
            p[k].value = tuple(v) if isinstance(v, (tuple, list, np.ndarray)) else v


def score_energy():
    sound = np.frombuffer(
        subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(audio),
                "-ac",
                "1",
                "-ar",
                "12000",
                "-f",
                "f32le",
                "-",
            ]
        ),
        "f4",
    )
    sound = np.pad(sound, (0, (-len(sound)) % 200))
    rms = np.sqrt(np.mean(sound.reshape(-1, 200) ** 2, axis=1))
    db = 20 * np.log10(rms + 1e-5)
    lo, hi = np.percentile(db, [9, 95])
    return gaussian_filter1d(np.clip((db - lo) / (hi - lo), 0, 1), 8)


QUAD = "#version 330\nin vec2 p;out vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0.,1.);}"
BLIT = "#version 330\nin vec2 uv;out vec4 c;uniform sampler2D source;void main(){c=texture(source,uv);}"
GLYPHV = "#version 330\nin vec2 p;uniform vec2 shift;uniform float magn;void main(){gl_Position=vec4(p*magn+shift,0.,1.);}"
GLYPHF = "#version 330\nout vec4 cc;uniform vec3 ink;uniform float opacity;void main(){cc=vec4(ink,opacity);}"


class Film:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.C = C = gl.create_standalone_context(require=330)
        self.rng = r = np.random.default_rng(96421)
        self.energy = score_energy()
        self.p = {}
        self.qa = {}
        qb = C.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes())

        def shader(k, vs, fs, quad=False):
            p = self.p[k] = C.program(vertex_shader=vs, fragment_shader=fs)
            if quad:
                self.qa[k] = C.vertex_array(p, [(qb, "2f", "p")])
            return p

        read = lambda f: (here / f).read_text()
        shader("sky", QUAD, read("sky.frag"), True)
        shader("blit", QUAD, BLIT, True)
        shader("final", QUAD, read("finish.frag"), True)
        lights = read("lights.frag")
        for name, vert in [
            ("stars", "particles.vert"),
            ("people", "people.vert"),
            ("hero", "hero.vert"),
        ]:
            shader(name, read(vert), lights)
        shader("mesh", read("mesh.vert"), read("mesh.frag"))
        shader("letters", GLYPHV, GLYPHF)
        self.skytex = C.texture((max(320, W // 4), max(180, H // 4)), 3, dtype="f2")
        self.skybuf = C.framebuffer([self.skytex])
        self.hdr = C.texture((W, H), 4, dtype="f2")
        self.hdr.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        self.zbuf = C.depth_renderbuffer((W, H))
        self.main = C.framebuffer([self.hdr], self.zbuf)
        self.out = C.framebuffer([C.texture((W, H), 3)])
        # Synthesised 3D turbulence density, with continuous periodic boundaries and independent octaves.
        n = 96
        a = np.zeros((n, n, n), np.float32)
        for sc, wt in [(6.2, 0.46), (2.8, 0.29), (1.22, 0.17), (0.50, 0.08)]:
            l = gaussian_filter(r.normal(size=(n, n, n)).astype("f4"), sc, mode="wrap")
            a += wt * l / l.std()
        a = np.clip(0.5 + a * 0.29, 0, 1)
        self.noise = C.texture3d((n, n, n), 1, (a * 255).astype("u1").tobytes())
        self.noise.filter = (gl.LINEAR, gl.LINEAR)
        self.meshes = {}
        for k, make in [
            ("violin", violin),
            ("harp", harp),
            ("score", staves),
            ("earth", earth),
            ("ensemble", hall),
            ("voices", lambda: hall(True)),
        ]:
            v = make().data()
            self.meshes[k] = C.vertex_array(
                self.p["mesh"],
                [(C.buffer(v.tobytes()), "3f 3f f", "position", "normal", "material")],
            )
        # Vector coastlines are sampled as a signed-distance field for smooth coverage on the globe.
        import json
        from scipy.ndimage import distance_transform_edt

        atlas = Image.new("L", (2160, 1080))
        draw = ImageDraw.Draw(atlas)
        for feat in json.loads((here / "land.geojson").read_text())["features"]:
            geom = feat["geometry"]
            polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
            for poly in polys:
                for i, ring in enumerate(poly):
                    draw.polygon(
                        [((x + 180) * 6, (90 - y) * 6) for x, y in ring], fill=1 if i == 0 else 0
                    )
        land = np.asarray(atlas) > 0
        sdf = np.clip(
            0.5 + (distance_transform_edt(land) - distance_transform_edt(~land)) / 12.0, 0, 1
        )
        self.coast = C.texture(atlas.size, 1, (sdf * 255).astype("u1").tobytes())
        self.coast.filter = (gl.LINEAR, gl.LINEAR)
        self.coast.repeat_y = False
        self.stars = []
        for i, n in enumerate([84000, 79000, 18500, 6500, 45000]):
            a = r.random((n, 8), dtype="f4")
            if i == 0:
                a[:, 4] = np.arange(n) / n
            if i == 3:
                for j in range(0, n, 130):
                    a[j : j + 130, 4:8] = r.random(4)
            self.stars.append(
                C.vertex_array(self.p["stars"], [(C.buffer(a.tobytes()), "4f 4f", "a", "b")])
            )
        self.people = self.ensemble()
        self.hero = self.hero_lights()
        self.words = self.typography()
        print("Renderer:", C.info["GL_RENDERER"], flush=True)

    def ensemble(self):
        C = self.C
        r = self.rng
        out = {}
        for mode in ["ensemble", "voices"]:
            packets = []

            def put(model, xyz, yaw, size, kind):
                obj = model[0] if isinstance(model, tuple) else model
                n = len(obj)
                phase = r.uniform(0, 6)
                packets.append(np.c_[obj, np.tile([*xyz, phase, size, yaw, kind], (n, 1))])

            if mode == "ensemble":
                put(s10.conductor(r, 2.6), (0, 0, 0), 0.14, 1.03, 1)
                for j in range(3):
                    for k in range(9):
                        x = (k - 4) * 1.15
                        z = -2.0 - 1.37 * j - 0.09 * x * x
                        y = 0.17 * j
                        f = [s10.violinist, s10.cellist, s10.trumpeter, s10.harpist][
                            (k // 3 + j) % 4
                        ]
                        put(f(r, 0.52), (x, y, z), -0.065 * x, 1.0, 0)
            for j in range(3 if mode == "ensemble" else 4):
                for k in range(13 if mode == "ensemble" else 11):
                    x = (k - (6 if mode == "ensemble" else 5)) * 0.89
                    z = (-6.7 if mode == "ensemble" else -0.2) - 1.28 * j - 0.034 * x * x
                    put(
                        s10.singer(r, 0.52 if mode == "ensemble" else 0.94, k % 3 == 0),
                        (x, 0.42 * j, z),
                        -0.045 * x,
                        0.96 + r.random() * 0.1,
                        2,
                    )
            a = np.vstack(packets).astype("f4")
            out[mode] = C.vertex_array(
                self.p["people"],
                [(C.buffer(a.tobytes()), "4f 4f 4f 3f", "shape", "details", "root", "act")],
            )
        return out

    def hero_lights(self):
        r = self.rng
        out = {}
        for name, num in [
            ("violin", 34),
            ("harp", 46),
            ("ensemble", 72),
            ("voices", 83),
            ("earth", 115),
            ("score", 77),
            ("field", 135),
            ("nova", 190),
            ("coda", 0),
        ]:
            if not num:
                continue
            i = np.arange(num)
            u = r.random(num)
            q = r.random(num)
            seed = np.linspace(0, 0.91, num)
            az = q * 2 * np.pi
            if name == "violin":
                p = np.c_[(r.random(num) - 0.5) * 0.14, -1.0 + u * 2.56, 0.38 + q * 0.06]
                p[0] = [0.032, -0.735, 0.551]
            elif name == "harp":
                p = np.c_[
                    -1.7 + u * 2.93, (-1.68 + 3.25 * u) + (2.24 - 2.25 * u) * q, np.full(num, 0.04)
                ]
            elif name in ("ensemble", "voices"):
                p = np.c_[r.uniform(-5, 5, num), 1.4 + u * 3.8, r.uniform(-8, -1, num)]
                p[0] = [0.31, 1.80, 0.7]
            elif name == "earth":
                lat = 0.48 * np.sin(az * 2.0 + q * 0.7)
                rad = 4.7 + 1.2 * u
                p = np.c_[rad * np.cos(az), rad * np.sin(lat), rad * np.sin(az) * np.cos(lat)]
            elif name == "score":
                p = np.c_[r.uniform(-2.8, 2.8, num), u * 2.1, r.uniform(-18, 18, num)]
            else:
                p = np.c_[
                    np.cos(az) * (1 + u * 11), r.normal(0, 1.3, num), np.sin(az) * (1 + u * 11)
                ]
            colors = np.array(
                [[1.0, 0.64, 0.26], [0.65, 0.78, 1.0], [1.0, 0.75, 0.65], [0.69, 0.62, 1.0]]
            )[i % 4]
            sz = 8 + 22 * r.random(num) ** 2
            sz[0] = 120 if name == "violin" else 75
            if name in ("nova", "field"):
                sz[r.choice(num, 10, False)] = r.uniform(27, 56, 10)
            a = np.c_[p, colors * 1.72, sz, seed].astype("f4")
            out[name] = self.C.vertex_array(
                self.p["hero"],
                [
                    (
                        self.C.buffer(a.tobytes()),
                        "3f 3f f f",
                        "position",
                        "inColor",
                        "radius",
                        "seed",
                    )
                ],
            )
        return out

    def typography(self):
        f = root / "tools/mgl/type"
        p = self.p["letters"]
        C = self.C
        files = {
            "roman": f / "cormorant-garamond-latin-600-normal.ttf",
            "italic": f / "cormorant-garamond-latin-600-italic.ttf",
            "sans": f / "jost-latin-500-normal.ttf",
        }
        out = {}
        for k, txt, ft, sz, y in [
            ("concert", "H E A L I N G   C O N C E R T", "sans", 0.051, 0.52),
            ("main", "The Words of Mother’s Love", "roman", 0.135, 0.34),
            ("sub", "That Bring Peace", "italic", 0.108, 0.20),
            ("title", "Our Mother", "roman", 0.185, 0.15),
            ("title2", "Saves the World", "italic", 0.167, -0.03),
            ("end1", "The Words of Mother’s Love", "roman", 0.136, -0.29),
            ("end2", "That Bring Peace", "italic", 0.111, -0.43),
            ("end3", "H E A L I N G   C O N C E R T", "sans", 0.052, -0.145),
        ]:
            v = letters(txt, files[ft], sz, [0, y])
            v[:, 0] /= 1.77778
            out[k] = C.vertex_array(p, [(C.buffer(v.tobytes()), "2f", "p")])
        # Exact campaign logo sampled from its vector geometry, displayed as resolved luminous grains.
        lp = brand.logo_points(72000, seed=101)
        mask = (lp["weight"] > 0.5) & (np.max(lp["covered"], axis=1) < 0.5)
        a = np.c_[
            lp["x"][mask], lp["y"][mask], lp["z"][mask], lp["rgb"][mask], lp["order"][mask]
        ].astype("f4")
        v = """#version 330
in vec3 pos,colour;in float edge;uniform vec2 where;uniform float amount,size,pixel,clockT,gather;out vec3 col;
void main(){vec2 d=pos.xy;float f=1.-smoothstep(0.,1.,gather*1.60-edge*.60);d+=f*vec2(cos(edge*16.+clockT*.2),sin(edge*16.+clockT*.2))*(.25+edge)*.70;gl_Position=vec4(where+size*d/vec2(1.77778,1.),0.,1.);gl_PointSize=max(1.,size*pixel*.0045);col=colour;if(f>.996||amount<.001)gl_Position=vec4(4.,4.,2.,1.);}"""
        fs = """#version 330
in vec3 col;out vec4 cc;uniform float amount;void main(){float d=length(gl_PointCoord-.5);cc=vec4(col,amount*(1.-smoothstep(.35,.51,d)));}"""
        p = self.p["brand"] = C.program(vertex_shader=v, fragment_shader=fs)
        self.logo = C.vertex_array(p, [(C.buffer(a.tobytes()), "3f 3f f", "pos", "colour", "edge")])
        return out

    def camera(self, t):
        i, s, u = locate(t)
        _, name, a, b, c, d, f, g, rr = s
        h = u * 0.59 + (u * u * (3 - 2 * u)) * 0.41
        amplitude = min(1.7, np.linalg.norm(a - b) * 0.138)
        eye = a * (1 - h) + b * h + np.array([0.32, 0.26, 1.0]) * amplitude * np.sin(np.pi * u)
        target = c * (1 - h) + d * h
        fov = (1 - h) * f + h * g
        roll = math.radians(rr[0] * (1 - h) + rr[1] * h)
        fw = unit(target - eye)
        rt = unit(np.cross(fw, [0, 1, 0]))
        up = unit(np.cross(rt, fw))
        rt, up = rt * np.cos(roll) + up * np.sin(roll), up * np.cos(roll) - rt * np.sin(roll)
        lens = np.tan(np.deg2rad(fov) * 0.5)
        view = np.eye(4)
        view[:3, :3] = [rt, up, -fw]
        view[:3, 3] = -view[:3, :3] @ eye
        proj = np.array(
            [
                [1 / (1.777778 * lens), 0, 0, 0],
                [0, 1 / lens, 0, 0],
                [0, 0, -1.00065, -0.18006],
                [0, 0, -1.0, 0.0],
            ]
        )
        return i, name, eye, fw, rt, up, lens, proj @ view, np.linalg.norm(eye - target)

    def frame(self, t):
        H = self.H
        C = self.C
        p = self.p
        i, name, eye, fw, rt, up, lens, vp, focus = self.camera(t)
        energy = float(self.energy[min(round(t * 60), len(self.energy) - 1)])
        prog = float(
            np.interp(
                t,
                [0, 6.9, 18.5, 38, 61, 83, 108, 130, 148, 165, 179, 186, 193.2, 200, 211, 227],
                [
                    0.0002,
                    0.0005,
                    0.005,
                    0.022,
                    0.055,
                    0.095,
                    0.17,
                    0.28,
                    0.38,
                    0.51,
                    0.64,
                    0.76,
                    0.98,
                    1.0,
                    1.0,
                    1.0,
                ],
            )
        )
        ink = 1.0 - smooth(203.5, 210.55, t)
        sunrise = smooth(201.6, 211.3, t)
        clock = t
        C.disable(gl.BLEND | gl.DEPTH_TEST)
        C.enable(gl.PROGRAM_POINT_SIZE)
        self.skybuf.use()
        self.noise.use(0)
        setu(
            p["sky"],
            eye=eye,
            right=rt,
            up=up,
            forward=fw,
            lens=lens,
            clockT=clock,
            power=energy,
            birth=prog,
            sunrise=sunrise,
            theme=float(name in ("ensemble", "voices", "field", "nova")),
            noiseVol=0,
        )
        self.qa["sky"].render(gl.TRIANGLE_STRIP)
        self.main.use()
        self.main.clear(0, 0, 0, 1, depth=1)
        self.skytex.use(0)
        setu(p["blit"], source=0)
        self.qa["blit"].render(gl.TRIANGLE_STRIP)
        C.enable(gl.BLEND)
        C.blend_func = (gl.ONE, gl.ONE)
        C.depth_mask = False

        def stars(k, gain):
            if gain <= 0.001:
                return
            setu(
                p["stars"],
                vp=vp,
                eye=eye,
                T=clock,
                kind=float(k),
                energy=energy,
                progress=prog,
                scalePx=H / 1080.0,
                reveal=gain,
                age=t,
                focus=focus,
                galaxyYaw=0.29,
            )
            v = self.stars[k]
            v.render(
                gl.POINTS, vertices=min(84000, round((prog + 0.008) * 84000)) if k == 0 else -1
            )

        stars(0, 0.90)
        if name in ("field", "nova"):
            stars(1, 1.15 + 0.56 * energy)
            stars(3, 0.7 + prog * 0.50)
        elif name in ("score", "earth") or name in ("ensemble", "voices") and t > 126:
            stars(3, 0.30 + prog * 0.60)
        if name == "nova":
            stars(4, 1.13 + 0.62 * energy)
        if name == "score":
            stars(2, 0.56 + 0.32 * energy)
        if name == "earth" and t > 201:
            stars(1, 0.29 * (1.0 - sunrise))
        C.disable(gl.BLEND)
        C.depth_mask = True
        C.enable(gl.DEPTH_TEST)
        if name in self.meshes and (name != "earth" or ink > 0.001):
            pv = vp
            if name == "earth" and t > 201:
                # The planet recedes into the geographic centre of the enclosing hearts.
                w = smooth(201.0, 208.65, t)
                m = np.eye(4)
                m[:3, :3] *= 1.0 - w * 0.797
                m[1, 3] = w * 1.46
                pv = vp @ m
            self.noise.use(0)
            self.coast.use(1)
            setu(
                p["mesh"],
                coast=1,
                vp=pv,
                eye=eye,
                T=clock,
                energy=energy,
                mode=float({"violin": 1, "harp": 2, "score": 3, "earth": 4}.get(name, 0)),
                noiseVol=0,
            )
            self.meshes[name].render()
        C.enable(gl.BLEND)
        C.blend_func = (gl.ONE, gl.ONE)
        C.depth_mask = False
        if name in self.people:
            setu(p["people"], vp=vp, eye=eye, T=clock, energy=energy, scalePx=H / 1080.0)
            self.people[name].render(gl.POINTS)
        if name in self.hero:
            if name == "violin" and t < 12.07:
                C.disable(gl.DEPTH_TEST)
            setu(
                p["hero"],
                vp=vp,
                T=clock,
                scalePx=H / 1080.0,
                energy=energy,
                birth=(0.018 + 0.64 * smooth(0.15, 11.8, t))
                if name == "violin" and t < 12.07
                else min(1.0, 0.032 + prog * 1.8),
                effect=(
                    3.0 if name == "violin" and t < 12.07 else (2.0 if name == "voices" else 0.0)
                ),
            )
            self.hero[name].render(gl.POINTS)
        C.disable(gl.DEPTH_TEST)
        C.depth_mask = True
        self.hdr.build_mipmaps()
        self.out.use()
        C.disable(gl.BLEND)
        self.hdr.use(0)
        setu(p["final"], frameTex=0, T=clock, screenH=float(H))
        self.qa["final"].render(gl.TRIANGLE_STRIP)
        C.enable(gl.BLEND)
        C.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)

        def word(key, alpha, light=True, shift=(0.0, 0.0)):
            if alpha <= 0.001:
                return
            va = self.words[key]
            pr = p["letters"]
            for change, col, op in [
                ((0.0014, -0.0018), (0.05, 0.045, 0.12), 0.85),
                ((0, 0), (0.99, 0.955, 0.86) if light else (0.117, 0.111, 0.20), 1.0),
            ]:
                setu(
                    pr, opacity=alpha * op, shift=tuple(np.array(shift) + change), magn=1.0, ink=col
                )
                va.render()

        def logo(at, size, opacity, g):
            if opacity <= 0.001:
                return
            setu(
                p["brand"],
                where=at,
                size=size,
                amount=opacity,
                pixel=float(H),
                clockT=clock,
                gather=g,
            )
            self.logo.render(gl.POINTS)

        opening = window(t, 0.20, 1.36, 5.75, 6.87)
        title = window(t, 7.01, 7.91, 10.91, 12.05)
        for k in ("concert", "main", "sub"):
            word(k, opening, True, shift=(0.21, 0.0))
        for k in ("title", "title2"):
            word(k, title, True, shift=(0.35, 0.0))
        logo((0.21, 0.73), 0.15, opening, min(1.0, t / 0.9))
        logo((-0.901, -0.84), 0.122, window(t, 12.10, 13.10, 201.5, 203.0) * 0.92, 1.0)
        big = smooth(205.90, 209.0, t)
        logo((0.0, 0.20), 0.62, big, smooth(205.70, 209.9, t))
        for k in ("end1", "end2", "end3"):
            word(k, smooth(208.95, 211.55, t), False)
        return self.out.read(components=3, alignment=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=23)
    args = ap.parse_args()
    if args.preview:
        film = Film(800, 450)
        ts = [
            0.1,
            3.0,
            9,
            14.7,
            20.8,
            27.5,
            35.3,
            41.2,
            49.1,
            57,
            66,
            71,
            77,
            86,
            95,
            104,
            112,
            121,
            126,
            134,
            143,
            151,
            160,
            169,
            176,
            182,
            189.4,
            196.5,
            204,
            207.7,
            210.8,
            220,
        ]
        sheet = Image.new("RGB", (4 * 360, ((len(ts) + 3) // 4) * 221))
        for j, t in enumerate(ts):
            im = Image.frombytes("RGB", (film.W, film.H), film.frame(t)).transpose(
                Image.Transpose.FLIP_TOP_BOTTOM
            )
            im.save(work / f"view-{t}.jpg", quality=90)
            x = j % 4 * 360
            y = j // 4 * 221
            sheet.paste(im.resize((360, 203)), (x, y))
            ImageDraw.Draw(sheet).text((x + 4, y + 204), f"{t}s   {locate(t)[1][1]}")
        sheet.save(work / "sequence.jpg", quality=91)
    else:
        film = Film(1920, 1080)
        start = time.monotonic()
        for idx in range(args.start, args.end):
            f0 = idx * 600
            f1 = min(f0 + 600, 13620)
            dest = work / f"p{idx:02}.mp4"
            if dest.exists():
                continue
            tmp = work / f"part-{idx}.writing.mp4"
            cmd = [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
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
                "27M",
                "-g",
                "120",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-colorspace",
                "bt709",
                str(tmp),
            ]
            with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
                held = None
                for j in range(f0, f1):
                    held = film.frame(j / 60)
                    enc.stdin.write(held)
                    if j % 150 == 149:
                        print(f"{j + 1}/13620  {time.monotonic() - start:.1f}s", flush=True)
                enc.stdin.close()
                if enc.wait() != 0:
                    raise RuntimeError("Encoder failed")
            n = int(
                subprocess.check_output(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        "-select_streams",
                        "v:0",
                        "-show_entries",
                        "stream=nb_frames",
                        "-of",
                        "csv=p=0",
                        str(tmp),
                    ]
                )
            )
            assert n == f1 - f0
            tmp.replace(dest)
