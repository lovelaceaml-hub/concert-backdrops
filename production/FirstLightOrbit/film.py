"""First Light orbital edit. The camera follows one continuous curve between live performance inserts."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

import numpy as np, moderngl as gl
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.interpolate import PchipInterpolator

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "FirstLightStarlight"))
from journey import Journey, model, matrix, setu, prev, root, ENV, PULSE, quadvs
from card import smooth
import importlib.util

spec = importlib.util.spec_from_file_location("firstlight_original_scene", prev / "render.py")
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
work = Path("/private/tmp/s10-orbit")
# The original concert master supplies these five choir shots and the finished award passages.
locked = [
    (1712, 2026, "c1"),
    (2761, 3187, "korea"),
    (3187, 3476, "c2"),
    (5328, 5661, "c3"),
    (6207, 6466, "us"),
    (7494, 7750, "c4"),
    (9238, 9507, "c5"),
    (9986, 10376, "uk"),
]
orchestra = [(4283, 4550, "ensemble1", 26.64), (8380, 8656, "ensemble2", 248.72)]
insert = sorted(locked + [x[:3] for x in orchestra])
timeline = []
last = 0
for a, b, k in insert:
    if last < a:
        timeline.append((last, a, "orbit" + str(last)))
    timeline.append((a, b, k))
    last = b
timeline.append((last, 13620, "orbit" + str(last)))
# Longitude, camera distance, height, horizontal composition, vertical composition, roll, galaxy strength.
keys = np.array(
    [
        [0, -43, 28, 7, 0.1, 0.4, 0, 0.50],
        [12, -35, 27, 7, 0.1, 0.5, 0, 0.55],
        [20, -14, 15, 3.4, -2.2, 0.2, -3, 0.85],
        [29, 17, 8.4, 1.8, -1.0, 1.3, -5, 0.44],
        [34, 26, 9, 2.0, -1.3, 1.1, -3, 0.48],
        [46, 64, 18, 5, 2.1, 1.0, 4, 0.82],
        [58, 75, 22, 8, 2.2, 0.1, 3, 0.90],
        [67, 97, 13, 4, 1.9, -0.6, 2, 0.76],
        [76, 132, 8.2, 1.5, -1.3, 1.8, -4, 0.47],
        [89, 173, 17, 6, -2.8, 0.9, -2, 0.81],
        [94, 184, 22, 8, -3.1, 1.0, 0, 1.1],
        [104, 210, 28, 13, 1.0, -2.0, 4, 1.3],
        [108, 214, 30, 14, 1.3, -2.0, 3, 1.32],
        [116, 230, 21, 6, 3.1, -1.3, 4, 0.96],
        [125, 256, 9, 2.1, 1.8, 0.6, -3, 0.57],
        [130, 264, 7.7, 2.2, 2.1, 0.8, -3, 0.5],
        [140, 284, 11.4, 4.8, 0.9, 0.3, 2, 0.65],
        [145, 300, 16.5, 7, -0.8, -0.2, 4, 1.1],
        [154, 323, 28, 12, -3.4, -1.3, 3, 1.3],
        [159, 331, 26, 9, -2.4, -0.6, 2, 1.2],
        [167, 357, 17, 4, -0.6, 1.2, -3, 0.76],
        [173, 376, 8.6, 1.2, -1.4, 1.2, -4, 0.66],
        [182, 404, 11.5, 2.8, -0.7, 1.5, 1, 0.90],
        [190, 429, 17, 6, 1.5, 0.6, 4, 1.12],
        [198, 451, 12, 4, 0.7, 0.2, 2, 0.78],
        [203, 466, 10.9, 2.3, 0, 0, 0, 0.45],
        [209, 475, 15, 2, 0, 0, 0, 0.24],
        [227, 481, 18, 2, 0, 0, 0, 0.18],
    ]
)
curve = PchipInterpolator(keys[:, 0], keys[:, 1:], axis=0)


class Empty:
    def render(self, *args):
        pass


class Orbit(Journey):
    def __init__(self, w, h):
        super().__init__(w, h)
        c = self.c
        self.cards.hearts = Empty()
        q = c.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes())
        self.neb = c.program(vertex_shader=quadvs, fragment_shader=(prev / "sky.frag").read_text())
        self.nq = c.vertex_array(self.neb, [(q, "2f", "p")])
        self.copy = c.program(vertex_shader=quadvs, fragment_shader=original.BLIT)
        self.cq = c.vertex_array(self.copy, [(q, "2f", "p")])
        self.cloud = c.texture((w // 3, h // 3), 3, dtype="f2")
        self.cloud.filter = (gl.LINEAR, gl.LINEAR)
        self.cf = c.framebuffer([self.cloud])
        self.planet = c.program(
            vertex_shader=original.SURFACE, fragment_shader=(prev / "planet.frag").read_text()
        )
        a, ix = original.sphere()
        self.sphere = c.vertex_array(
            self.planet, [(c.buffer(a.tobytes()), "3f 3f", "pos", "nrm")], c.buffer(ix.tobytes())
        )
        self.maps = []
        for name in ["day_8192.jpg", "night_4096.jpg"]:
            img = Image.open(root / "assets/earth" / name).convert("RGB")
            img.thumbnail((4096, 2048))
            tx = c.texture(img.size, 3, img.tobytes())
            tx.build_mipmaps()
            self.maps.append(tx)
        rng = np.random.default_rng(321)
        v = np.zeros((72, 72, 72))
        for sigma, wt in [(5, 0.43), (2.2, 0.31), (1.1, 0.18), (0.45, 0.08)]:
            z = gaussian_filter(rng.normal(size=v.shape), sigma, mode="wrap")
            v += wt * z / z.std()
        self.noise = c.texture3d(
            (72, 72, 72), 1, (np.clip(0.5 + 0.31 * v, 0, 1) * 255).astype("u1").tobytes()
        )
        self.sw = c.program(
            vertex_shader=(prev / "swarm.vert").read_text(),
            fragment_shader=(prev / "swarm.frag").read_text(),
        )
        self.clouds = {}
        for k, n in [(0, 17000), (5, 23000), (6, 22000), (7, 56000)]:
            a = rng.random((n, 8), dtype="f4")
            self.clouds[k] = c.vertex_array(self.sw, [(c.buffer(a.tobytes()), "4f 4f", "a", "b")])

    def frame(self, n):
        t = n / 60
        angle, r, y, shift, lift, roll, gas = curve(t)
        theta = np.deg2rad(angle)
        right = np.array([np.cos(theta), 0, -np.sin(theta)])
        eye = np.array([r * np.sin(theta), y, r * np.cos(theta)])
        aim = right * shift + [0, lift, 0]
        fw, rt, up, ln, vp = matrix(eye, aim, 48 + 2 * np.sin(t * 0.069), roll)
        ix = min(n, len(ENV) - 1)
        en = float(ENV[ix])
        bt = float(PULSE[ix])
        br = 0.20 + 0.76 * smooth(11, 201, t)
        day = smooth(205.7, 210.4, t)
        c = self.c
        c.disable(gl.BLEND | gl.DEPTH_TEST)
        self.cf.use()
        self.noise.use(0)
        setu(
            self.neb,
            vol=0,
            eye=eye,
            fw=fw,
            rt=rt,
            up=up,
            fov=ln,
            t=t,
            dawn=br,
            energy=en,
            space=1.0,
            day=day,
            lightDir=[-0.46, 0.18, -0.87],
        )
        self.nq.render(gl.TRIANGLE_STRIP)
        self.scene.use()
        self.scene.depth_mask = True
        self.scene.clear(0, 0, 0, 1, depth=1)
        self.cloud.use(0)
        setu(self.copy, src=0)
        self.cq.render(gl.TRIANGLE_STRIP)
        c.enable(gl.PROGRAM_POINT_SIZE | gl.BLEND)
        c.blend_func = (gl.ONE, gl.ONE)
        self.scene.depth_mask = False

        def stars(k, M, strength):
            setu(
                self.sw,
                vp=M,
                t=t,
                kind=float(k),
                birth=0.25 + 0.75 * br,
                pulse=bt,
                energy=en,
                dawn=br,
                scalePx=self.h / 1080.0,
                space=1.0,
                mir=0.0,
                viewGain=strength,
                focus=10.0,
            )
            self.clouds[k].render(gl.POINTS)

        fade = 1.0 - smooth(203, 209, t)
        stars(0, vp, 0.65 * fade)
        stars(6, vp, 0.80 * fade)
        # Spiral arms drift beyond the blue atmosphere and pass behind the planet.
        gal = model(-5.3, -3.2, -10.8, 1.65, -28)
        stars(7, vp @ gal, gas * fade * (0.30 + 0.68 * br))
        self.scene.depth_mask = True
        c.disable(gl.BLEND)
        c.enable(gl.DEPTH_TEST)
        globe = 4.25 * (0.44 + 0.56 * smooth(0, 19, t)) * (1.0 - smooth(202.35, 207.83, t))
        if globe > 0.012:
            self.noise.use(0)
            self.maps[0].use(1)
            self.maps[1].use(2)
            setu(
                self.planet,
                vp=vp,
                center=(0, 0, 0),
                size=globe,
                t=t,
                eye=eye,
                dawn=br,
                pulse=bt,
                earthDay=1,
                earthNight=2,
                vol=0,
            )
            self.sphere.render()
        c.enable(gl.BLEND)
        c.blend_func = (gl.ONE, gl.ONE)
        self.scene.depth_mask = False
        stars(5, vp @ model(0, 0, 0, globe / 4.25, 0), (0.35 + 0.92 * br) * fade * smooth(8, 26, t))
        # Flying outside the orbital lanes exposes the award silhouettes in the foreground.
        for idx, mid in enumerate([38.8, 65.2, 113.8, 161.6, 187.0]):
            u = (t - mid) / 8.25
            alpha = 1.0 - smooth(0.62, 1.0, abs(u))
            if alpha <= 0:
                continue
            i = [0, 1, 2, 3, 3][idx]
            de = 9.3 - 3.6 * u
            scale = [0.96, 0.93, 0.87, 0.91, 0.87][idx]
            loc = (
                eye
                + fw * de
                + rt * ((-1 if idx % 2 else 1) * (3.0 + 2.1 * u))
                + up * (-2.1 + 0.42 * np.sin(u * 2.0))
            )
            m = model(*loc, scale, angle + 17 * u)
            setu(
                self.lights,
                vp=vp,
                model=m,
                phase=(u + 1.0) * 1.12,
                seconds=t,
                pixels=float(self.h),
                beat=bt,
                intensity=alpha * 0.86,
            )
            self.art[i][1].render(gl.POINTS)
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
            dawn=0.46 + 0.45 * br,
            energy=en,
            day=day,
            card=0.0,
        )
        self.gq.render(gl.TRIANGLE_STRIP)
        self.cards.paint(t)


def run():
    proof = "proof" in sys.argv
    f = Orbit(768, 432) if proof else Orbit(1920, 1080)
    if proof:
        contact = Image.new("RGB", (4 * 280, 4 * 158))
        for j, t in enumerate(
            [3, 10, 16, 25, 39, 64, 80, 100, 114, 133, 150, 162, 177, 188, 205, 215]
        ):
            f.frame(t * 60)
            contact.paste(f.read().resize((280, 158)), (j % 4 * 280, j // 4 * 158))
        contact.save(work / "frames.jpg")
        return
    enc = native_library()

    for a, b, k in timeline:
        if not k.startswith("orbit"):
            continue
        p = work / (k + ".mp4")
        draft = work / (k + "-partial.mp4")
        if p.exists():
            continue
        draft.unlink(missing_ok=True)
        require_success(enc.startFilm(bytes(draft), f.w, f.h), "startFilm")
        for n in range(a, b):
            f.frame(n)
            require_success(enc.submitFilmFrame(f.out.glo), "submitFilmFrame")
        require_success(enc.endFilm(), "endFilm")
        draft.rename(p)
        print(k, b - a, flush=True)


if __name__ == "__main__":
    run()
