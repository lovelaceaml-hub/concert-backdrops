from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

import subprocess as sp
import numpy as np
import moderngl as gl
from scipy.interpolate import PchipInterpolator
from PIL import Image, ImageDraw

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "FirstLightAwardFlight"))
import render as previous
from render import model, matrix, setu, ease, root, brand, Cards, prev, text_layer, ENV, PULSE
from sculpt import korea, crystal, american, peruvian, assets

cuts = [(2761, 3187, "korea"), (6207, 6466, "us"), (9986, 10376, "uk")]
# The clock runs through the three inserts continuously. A new musical pulse starts at each edit.
offset = [0, 426, 685]
names = ["korea", "uk", "us", "peru"]
labels = [
    ("REPUBLIC OF KOREA   /   2015", "Presidential Group Citation"),
    ("UNITED KINGDOM   /   2016", "The Queen’s Award for Voluntary Service"),
    ("UNITED STATES", "President’s Volunteer Service Award"),
    ("REPUBLIC OF PERU   /   2024", "Congressional Medal of Honor"),
]
# Position, orientation, gather start and the score accent where each contour closes.
stages = [
    (1.04, -0.04, 0, 1.0, -14, -0.02, 2.45),
    (-1.69, 0.38, -13, 1.0, 18, 3.70, 6.02),
    (1.92, 0.16, -25.8, 1.0, -18, 7.56, 9.70),
    (-1.52, 0.46, -41.3, 1.19, 13, 11.42, 14.65),
]
# A single spline passes all four award planes and looks through to the golden horizon.
marks = np.array(
    [
        [0, -1.67, 1.07, 12, 5],
        [1.8, -0.83, 1.68, 8.1, 1],
        [2.95, -0.27, 2.13, 6.12, -2],
        [3.55, -0.50, 2.59, 4.65, -4.5],
        [4.40, -1.98, 3.12, 0, -9],
        [4.86, -1.73, 3.30, -2.95, -5],
        [6.02, 0.00, 2.52, -5.77, 1],
        [6.90, 0.64, 1.93, -7.17, 3],
        [7.55, 0.98, 1.78, -8.9, 6],
        [8.37, 1.68, 1.58, -13, 9],
        [8.81, 1.03, 1.74, -15.45, 5],
        [9.70, 0.05, 2.29, -18.2, 1],
        [10.35, -0.40, 2.76, -19.87, -2],
        [10.88, -1.07, 3.05, -22.68, -6],
        [11.46, -1.63, 3.24, -26.11, -9],
        [12.22, -1.04, 3.11, -29.25, -3],
        [13.48, -0.30, 2.82, -31.55, 2],
        [14.65, 0.23, 2.32, -33.7, 4],
        [15.55, 0.57, 2.03, -35.32, 5],
        [16.26, 1.15, 2.14, -37.37, 7],
        [17.15, 1.72, 2.65, -41.72, 9],
        [17.93, 1.19, 3.34, -47.05, 2],
    ]
)
ride = PchipInterpolator(marks[:, 0], marks[:, 1:], axis=0)
quadvs = "#version 330\nin vec2 p;out vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0,1);}"


class Journey:
    def __init__(self, w, h):
        self.w, self.h = w, h
        c = self.c = gl.create_standalone_context(require=330)
        quad = c.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes())

        def fullscreen(fs):
            p = c.program(vertex_shader=quadvs, fragment_shader=fs)
            return p, c.vertex_array(p, [(quad, "2f", "p")])

        sky = (previous.here / "sky.frag").read_text()
        # Upper blue hour, a rose-gold dust lane and a distant point of sunrise beyond the last medal.
        sky = sky.replace(
            "c=vec4(s,1);",
            """float sun=max(dot(r,normalize(vec3(-.14,.060,-1))),0.);
     float d=1.-sun;vec3 fire=vec3(.90,.38,.13);
     s+=fire*(.032/(1.+d*58.)+.22*br*br*exp(-d*159.)+.47*br*br*exp(-d*1380.));
     s+=vec3(.031,.059,.115)*pow(g,2.)*(.3+max(r.y,0.));
     c=vec4(s,1);""",
        )
        self.bg, self.bq = fullscreen(sky)
        grade = (
            (prev / "grade.frag")
            .read_text()
            .replace(
                "result=vec4(clamp(c,0.,1.),1.);",
                "float foot=(1.-smoothstep(.045,.30,uv.y))*(1.-smoothstep(.31,.60,uv.x)); result=vec4(clamp(c*(1.-.34*foot),0.,1.),1.);",
            )
        )
        if __import__("os").environ.get("FIRST_LIGHT_RADIANCE"):
            grade = (prev / "grade.frag").read_text()
        self.grade, self.gq = fullscreen(grade)
        self.hdr = c.texture((w, h), 4, dtype="f2")
        self.hdr.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        self.hdr.repeat_x = self.hdr.repeat_y = False
        self.scene = c.framebuffer([self.hdr], c.depth_renderbuffer((w, h)))
        self.out = c.framebuffer([c.texture((w, h), 3)])
        self.surface = c.program(
            vertex_shader=(previous.here / "surface.vert").read_text(),
            fragment_shader=(previous.here / "surface.frag").read_text(),
        )
        self.lights = c.program(
            vertex_shader=(here / "gather.vert").read_text(),
            fragment_shader=(prev / "swarm.frag").read_text(),
        )
        self.dust = c.program(
            vertex_shader=(previous.here / "points.vert").read_text(),
            fragment_shader=(prev / "swarm.frag").read_text(),
        )

        def particles(ar):
            return c.vertex_array(
                self.dust,
                [
                    (
                        c.buffer(np.ascontiguousarray(ar, "f4").tobytes()),
                        "3f 3f f f 2f",
                        "pos",
                        "tint",
                        "sz",
                        "kind",
                        "seed",
                    )
                ],
            )

        self.art = []
        self.outlines = []
        rng = np.random.default_rng(66422)
        for i, fn in enumerate((lambda: korea().results(), crystal, american, peruvian)):
            f, p = fn()
            face = c.vertex_array(
                self.surface,
                [(c.buffer(f.tobytes()), "3f 3f 3f f", "pos", "norm", "tint", "material")],
            )
            # Blend perimeter, engraved inscription, and facets as ordered destinations for the star streams.
            selection = []
            for cat, n in [(0, 640), (1, 1070), (2, 790)]:
                subset = p[p[:, 7] == cat]
                if len(subset):
                    selection.extend(subset[rng.choice(len(subset), n, replace=len(subset) < n)])
            sel = np.asarray(selection)
            data = np.repeat(np.c_[sel[:, :6], rng.random((len(sel), 4))], 6, axis=0).astype("f4")
            comets = c.vertex_array(
                self.lights, [(c.buffer(data.tobytes()), "3f 3f 4f", "goal", "tint", "randoms")]
            )
            self.art.append((face, comets, particles(p)))
            line = p[p[:, 7] > 0.5]
            subset = line[rng.choice(len(line), min(4300, len(line)), False)].copy()
            subset[:, 3:6] = 0.40 * subset[:, 3:6] + 0.60 * np.array([0.75, 0.79, 1.14])
            subset[:, 6] = 0.035 + 0.07 * subset[:, 9] ** 9
            self.outlines.append(particles(subset))
        # Two rivers of starlight sweep alongside the camera through the physical award planes.
        n = 14400
        z = rng.uniform(-85, 22, n)
        seed = rng.random((n, 2))
        arm = np.floor(seed[:, 1] * 4)
        a = 0.145 * z + arm * 1.58 + 0.40 * np.sin(0.26 * z)
        spread = rng.normal(0, 0.65, n) * (0.38 + 0.45 * seed[:, 0])
        x = (4.2 + 0.65 * np.sin(0.21 * z) + spread) * np.cos(a)
        y = 2.8 + (2.25 + spread) * np.sin(a) + 0.45 * np.cos(z * 0.36)
        col = np.where((arm % 2 == 0)[:, None], [1.19, 0.63, 0.24], [0.40, 0.71, 1.10])
        self.stream = particles(
            np.c_[x, y, z, col, 0.020 + 0.074 * seed[:, 0] ** 7, np.ones(n), seed]
        )
        n = 13500
        s = rng.random((n, 2))
        pos = np.c_[rng.uniform(-44, 44, n), rng.uniform(-9, 24, n), rng.uniform(-111, 31, n)]
        color = np.where((s[:, 0] > 0.45)[:, None], [0.67, 0.83, 1.14], [1.20, 0.78, 0.46])
        self.field = particles(np.c_[pos, color, 0.029 + 0.12 * s[:, 1] ** 9, np.ones(n), s])
        self.cards = Cards(c, w, h, brand, root)
        fonts = root / "tools/mgl/type"

        def glyph(key, im):
            tex = c.texture(im.size, 4, im.tobytes())
            tex.build_mipmaps()
            tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
            tex.repeat_x = tex.repeat_y = False
            self.cards.g[key] = tex, im.width / im.height

        for i, (top, title) in enumerate(labels):
            for j, (s, font, col, gap) in enumerate(
                [
                    (top, "jost-latin-500-normal.ttf", (254, 216, 157), 19),
                    (title, "cormorant-garamond-latin-600-normal.ttf", (255, 249, 231), 0),
                    (
                        "World Mission Society Church of God",
                        "jost-latin-500-normal.ttf",
                        (251, 237, 217),
                        2,
                    ),
                ]
            ):
                from PIL import ImageFilter

                lettering = text_layer(s, fonts / font, 115, col, gap)
                opacity = lettering.getchannel("A").filter(
                    ImageFilter.MaxFilter(5 if j == 1 else 3)
                )
                lettering = Image.new("RGBA", lettering.size, col)
                lettering.putalpha(opacity)
                glyph((i, j), lettering)
        im = Image.new("RGBA", (210, 165))
        d = ImageDraw.Draw(im)
        for sign in (-1, 1):

            def stem(u):
                return np.array([105 + sign * 85 * np.sin(u * 1.61), 143 - 113 * u])

            d.line(
                [tuple(stem(q)) for q in np.linspace(0, 1, 65)], fill=(240, 215, 170, 235), width=2
            )
            for q in np.linspace(0.14, 0.93, 8):
                a = stem(q)
                for dx, dy in [(sign * 11, -8), (-sign * 6, -12)]:
                    tip = a + [dx, dy]
                    mid = (a + tip) / 2
                    d.polygon(
                        [tuple(a), tuple(mid + [2.1, 1.8]), tuple(tip), tuple(mid - [2.1, 1.8])],
                        fill=(238, 211, 160, 238),
                    )
        glyph("laurel", im)

    def frame(self, n, i):
        t = n / 60
        s = (offset[i] + n - cuts[i][0]) / 60
        x, y, z, roll = ride(s)
        eye = np.array([x, y, z])
        beat = float(PULSE[n])
        en = float(ENV[n])
        br = 0.28 + 0.60 * s / 17.93
        lookx = -0.21
        looky = 0.032
        for idx, (ax, ay, az, size, rot, start, settle) in enumerate(stages):
            dz = z - az
            if dz <= 0.25:
                continue
            # Gaze follows the device until its details fill the shot, then leads through the turn.
            k = float(ease((dz - 0.75) / 4.25) * (1.0 - ease((dz - 9.3) / 8)))
            center = ax + (0.44 if idx == 0 else 0.0)
            lookx += k * ((center - x) / max(dz, 3.0) - 0.016)
            looky += k * ((ay + 2.1 * size - y) / max(dz, 3.0) - 0.012)
        fw, rt, up, ln, vp = matrix(
            eye, eye + np.array([lookx, looky, -1]), 51 + 4.4 * abs(roll) / 9, roll
        )
        c = self.c
        self.scene.use()
        self.scene.depth_mask = True
        self.scene.clear(0, 0, 0, 1, depth=1)
        c.disable(gl.BLEND | gl.DEPTH_TEST)
        setu(self.bg, eye=eye, fw=fw, rt=rt, up=up, ln=ln, t=s + 42, br=br, beat=beat)
        self.bq.render(gl.TRIANGLE_STRIP)
        c.enable(gl.PROGRAM_POINT_SIZE | gl.DEPTH_TEST | gl.BLEND)
        self.scene.depth_mask = False
        c.blend_func = (gl.ONE, gl.ONE)

        def fixed(va, m, gain, reflect=1.0):
            setu(
                self.dust,
                vp=vp,
                model=m,
                t=s + 42,
                form=1.0,
                mirror=reflect,
                pixels=self.h / ln * 0.76,
                gain=gain,
                beat=beat,
                isChoir=0.0,
            )
            va.render(gl.POINTS)

        fixed(self.field, np.eye(4), 0.69 + br * 0.22)
        fixed(self.stream, np.eye(4), 0.32 + 0.12 * br)
        # Large peripheral constellations give the path physical sides and a vanishing point.
        for idx, X, Y, Z, S, R in [
            (1, -6.9, -1.6, 4.2, 1.83, 36),
            (3, 6.6, -0.2, -8.0, 1.62, -41),
            (0, -8.3, -1.1, -19.0, 1.44, 29),
            (1, 7.3, -1.7, -30.4, 1.85, -37),
            (2, -7.9, 0.2, -37.0, 1.36, 31),
            (1, 6.6, -0.7, -49.8, 1.62, -33),
            (0, -7.7, 0.3, -57.0, 1.7, 26),
            (3, 2.3, 0.0, -72.0, 1.8, -10),
        ]:
            if 0 < z - Z < 70:
                fixed(self.outlines[idx], model(X, Y, Z, S, R), 0.49)
        for idx in reversed(range(len(stages))):
            ax, ay, az, size, rot, start, settle = stages[idx]
            dz = z - az
            if dz < -0.9:
                continue
            phase = (s - start) / (settle - start)
            strength = float(ease((phase + 0.20) / 0.33))
            if strength < 1.0 and dz < 47:
                fixed(self.outlines[idx], model(ax, ay, az, size, rot), 0.26 * (1.0 - strength))
            if strength < 0.001:
                continue
            mesh, comets, details = self.art[idx]
            m = model(ax, ay, az, size, rot + 2.8 * np.sin(s * 0.58))
            # There is a full interval with a legible all-star silhouette before its physical relief catches the light.
            reveal = float(ease((s - settle - 0.13) / 0.76))
            if reveal > 0.001:
                c.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
                self.scene.depth_mask = True
                setu(
                    self.surface,
                    vp=vp,
                    model=m,
                    t=t,
                    form=0.38 + 0.62 * reveal,
                    mirror=1.0,
                    gain=0.92 + 0.16 * br,
                    beat=beat,
                    eye=eye,
                )
                mesh.render()
                self.scene.depth_mask = False
                c.blend_func = (gl.ONE, gl.ONE)
                fixed(details, m, reveal * ([0.61, 0.67, 0.30, 0.31][idx]))
            c.blend_func = (gl.ONE, gl.ONE)
            setu(
                self.lights,
                vp=vp,
                model=m,
                phase=phase,
                seconds=s,
                pixels=float(self.h),
                beat=beat,
                intensity=strength * (1.0 - 0.85 * reveal),
            )
            comets.render(gl.POINTS)
        self.scene.depth_mask = True
        self.hdr.build_mipmaps()
        self.out.use()
        c.disable(gl.DEPTH_TEST | gl.BLEND)
        self.hdr.use(0)
        setu(
            self.grade,
            frameTex=0,
            T=t,
            screenH=float(self.h),
            dawn=0.54 + 0.40 * br,
            energy=en,
            day=0.0,
            card=0.0,
        )
        self.gq.render(gl.TRIANGLE_STRIP)
        self.cards.paint(t)
        for idx, (start, end) in enumerate(
            [(0.34, 3.98), (4.83, 8.01), (8.53, 11.20), (12.19, 16.93)]
        ):
            alpha = float(ease((s - start) / 0.36) * (1 - ease((s - end + 0.32) / 0.32)))
            if alpha < 0.002:
                continue
            self.cards.show("laurel", (-0.811, -0.626), 0.095, alpha * 0.92, 1.0, True)
            for j, Y, H in [(0, -0.474, 0.050), (1, -0.594, 0.108), (2, -0.691, 0.052)]:
                key = (idx, j)
                w = min(0.90, H * self.cards.g[key][1] * 9 / 16)
                self.cards.show(key, (-0.721 + w / 2, Y), w, alpha, 1.0, True)

    def read(self):
        return Image.frombytes(
            "RGB", (self.w, self.h), self.out.read(components=3, alignment=1)
        ).transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def main():
    preview = "--proof" in sys.argv
    f = Journey(960, 540) if preview else Journey(1920, 1080)
    if preview:
        times = [
            0.4,
            1.35,
            2.29,
            3.19,
            4.02,
            4.81,
            5.65,
            6.5,
            7.46,
            8.22,
            9.09,
            9.87,
            10.70,
            11.14,
            12.22,
            13.4,
            14.58,
            15.81,
            16.66,
            17.29,
        ]
        sheet = Image.new("RGB", (4 * 320, 5 * 180))
        for j, s in enumerate(times):
            frame = round(s * 60)
            i = int(np.searchsorted(offset, frame, side="right") - 1)
            f.frame(cuts[i][0] + frame - offset[i], i)
            im = f.read()
            im.save(assets / f"proof-{j}.jpg", quality=91)
            sheet.paste(im.resize((320, 180)), ((j % 4) * 320, (j // 4) * 180))
        sheet.save(assets / "route.jpg", quality=92)
        return
    enc = native_library()

    for i, (a, b, key) in enumerate(cuts):
        dest = assets / (key + ".mp4")
        temp = assets / (key + "-writing.mp4")
        temp.unlink(missing_ok=True)
        require_success(enc.startFilm(bytes(temp), f.w, f.h), "startFilm")
        for n in range(a, b):
            f.frame(n, i)
            require_success(enc.submitFilmFrame(f.out.glo), "submitFilmFrame")
        require_success(enc.endFilm(), "endFilm")
        count = int(
            sp.check_output(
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
                    str(temp),
                ]
            )
        )
        assert count == b - a
        temp.replace(dest)
        print("Rendered", key, count, flush=True)


if __name__ == "__main__":
    main()
