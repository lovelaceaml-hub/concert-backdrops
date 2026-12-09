"""Perform the original World of Awards sculpt, comets, Earth stage and camera on the new musical clock."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

import importlib.util
import numpy as np
from scipy.interpolate import PchipInterpolator
import moderngl as gl

here = Path(__file__).resolve().parent
prod = here.parent
sys.path.insert(0, str(prod / "FirstLightHonors"))
import film as honors

# The original native recorder shares the same desktop GL context.
spec = importlib.util.spec_from_file_location(
    "honors_recorder", prod / "FirstLightConstellations/native.py"
)
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)
import exhibits
import spectrum
import procession

w = Path("/private/tmp/s10-home/fidelity")
outline_spec = importlib.util.spec_from_file_location(
    "award_contours", prod / "FirstLightConstellations/contour.py"
)
contours = importlib.util.module_from_spec(outline_spec)
outline_spec.loader.exec_module(contours)
# Musical clock for the reveal. The third mark is the strike on the engraved shape,
# the fourth completes the material and the fifth sends the lens past the shoulder.
beats = {
    1: (1712, 2026, 1748, 1819, 2000),
    3: (2026, 2301, 2072, 2128, 2276),
    4: (2301, 2551, 2327, 2401, 2514),
    5: (2551, 2947, 2653, 2724, 2911),
    7: (3476, 3932, 3589, 3660, 3891),
    9: (4503, 4843, 4554, 4621, 4806),
    11: (5006, 5241, 5035, 5081, 5214),
    13: (5918, 6318, 6016, 6087, 6282),
    14: (6318, 6504, 6352, 6400, 6476),
    15: (6504, 6936, 6576, 6647, 6894),
    17: (7127, 7398, 7177, 7238, 7374),
    19: (8118, 8538, 8208, 8279, 8493),
    21: (8818, 9090, 8857, 8919, 9060),
    23: (9494, 9882, 9570, 9641, 9840),
    25: (10394, 10802, 10457, 10528, 10764),
    27: (10995, 11420, 11060, 11131, 11373),
}


class ScoredHonors(honors.Honors):
    def __init__(self):
        self.ultra = "--ultra" in sys.argv
        super().__init__(3840 if self.ultra else 1920, 2160 if self.ultra else 1080)
        self.travel = {}
        self.form = {}
        self.outline = self.c.program(
            vertex_shader=(prod / "FirstLightConstellations/star.vert").read_text(),
            fragment_shader=(prod / "FirstLightConstellations/star.frag").read_text(),
        )

        def cloud(p):
            return self.c.vertex_array(
                self.outline,
                [(self.c.buffer(np.ascontiguousarray(p, "f4").tobytes()), "3f 4f", "pos", "seed")],
            )

        shapes = {}
        self.traces = {}
        self.distance_fields = {}
        for key in self.archive:
            if key.startswith("D"):
                continue
            shape = contours.trace(
                contours.thumbnail(honors.work / (key + ".ref")), int(key[1:]), 5200
            )
            if self.cards.radiant and key in ("H2177", "H2184", "H2268"):
                import green_exhibits

                _, plate = green_exhibits.build(key)
                shape = contours.trace(np.asarray(plate), int(key[1:]), 5200)
            shapes[key] = shape
            self.traces[key] = cloud(shape)
        gallery = [k for k in shapes if k.startswith("A")]
        for ix in beats:
            rng = np.random.default_rng(9130 + ix)
            field = []
            for j in range(192):
                side = -1 if j % 2 else 1
                depth = 5.0 + (j // 4) * 1.47 + rng.uniform(-0.52, 0.52)
                x = side * (4.1 + 0.065 * depth + rng.uniform(0.3, 4.3))
                y = 0.75 + (j % 4 // 2) * 3.25 + 1.2 * np.sin(depth * 0.10) + rng.uniform(-0.8, 0.8)
                # Each station contains a trace of one actual recognition, open through the center.
                ar = shapes[gallery[(ix * 13 + j) % len(gallery)]]
                subset = ar[rng.choice(len(ar), 650, False)].copy()
                m = honors.model(
                    x, y, -depth, 0.58 + 0.15 * rng.random(), -side * (16.0 + rng.random() * 14.0)
                )
                subset[:, :3] = subset[:, :3] @ m[:3, :3].T + m[:3, 3]
                field.append(subset)
            self.distance_fields[ix] = cloud(np.concatenate(field))
        exhibits.build_resources(self, honors, contours, set(honors.labels))
        self.spectrum = "--spectrum" in sys.argv
        self.detail = "--details" in sys.argv
        self.angles = spectrum.camera_curves(beats)
        self.processional = "--procession" in sys.argv
        self.routes = procession.build_route_curves() if self.processional else {}
        if self.processional:
            procession.signature_assets(self.cards, self.c, honors.root, honors.text_layer)
        if self.ultra:
            self.resolved = self.c.framebuffer([self.c.texture((1920, 1080), 3)])
            self.high_pixels = self.out.color_attachments[0]
            self.resolve = self.c.program(
                vertex_shader=honors.quadvs, fragment_shader=(here / "resolve.frag").read_text()
            )
            quad = self.c.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes())
            self.rquad = self.c.vertex_array(self.resolve, [(quad, "2f", "p")])
        self.identity = np.eye(4)
        self.draw_counts = {"hero": 0, "near outlines": 0, "far fields": 0}
        for ix, (a, b, hit, full, departure) in beats.items():
            # The flag and carved inscription are in focus for the broad middle of the phrase.
            t = [a, hit, full, departure, b - 1]
            self.travel[ix] = PchipInterpolator(t, [0.0, 0.245, 0.49, 0.75, 0.998])
            self.form[ix] = PchipInterpolator(t, [0.0, 0.65, 1.23, 1.65, 1.93])

    def frame(self, n, ix):
        self.current = ix
        self.drew_field = False
        self.route = procession.route_at(n) if self.processional else None
        self.route_scene = self.route[2][0][0] if self.route else None
        if self.spectrum:
            body, edge = spectrum.palette(n / 60)
            honors.setu(
                self.gas,
                bandColor=body,
                rimColor=edge,
                coloring=0.95,
                earthFade=(0.45 if self.route else (1.0 if ix in (3, 11, 13, 17, 25) else 0.08)),
            )
            honors.setu(self.outline, bandColor=body, rimColor=edge, coloring=0.89)
        super().frame(n, ix)
        if self.ultra:
            self.c.disable(gl.BLEND | gl.DEPTH_TEST)
            self.resolved.use()
            self.high_pixels.use(0)
            honors.setu(self.resolve, rendered=0)
            self.rquad.render(gl.TRIANGLE_STRIP)

    def camera_pose(self, n, ix, eye, aim, fov, roll):
        if not self.spectrum:
            return eye, aim, fov, roll
        if self.route:
            pose = self.routes[self.route[0]](n)
            return pose[:3], pose[3:6], float(pose[6]), float(pose[7])
        if self.detail:
            a, b, _, _, departure = beats[ix]
            q = float(honors.ease((n - spectrum.INSERTS[ix]) / (b - 1 - spectrum.INSERTS[ix])))
            # Look across the relief of the medal or the engraved face of the crystal.
            x0, x1, y, z = spectrum.DETAIL_LENS[ix]
            return (
                np.array([x0 + (x1 - x0) * q, y + 0.33 * q, z - 0.48 * q]),
                np.array([0.32, 2.18 + 0.15 * q, 0.03]),
                44.0,
                2.0 - 3.5 * q,
            )
        pose = self.angles[ix](n)
        if self.ultra and ix in (9, 11, 17, 23):
            # Keep archive-backed paper close to its optical resolving limit. Geometry
            # carries the near metal detail after the camera leaves the paper.
            eye = pose[:3].copy()
            aim = pose[3:6]
            delta = eye - aim
            minimum = 8.9 if ix in (9, 11, 17) else 8.45
            eye = aim + delta * max(1.0, minimum / np.linalg.norm(delta))
            return eye, aim, float(pose[6]), float(pose[7])
        return pose[:3], pose[3:6], float(pose[6]), float(pose[7])

    def caption_alpha(self, n, ix, default):
        if self.route:
            a, b = next((a, b) for idx, a, _, b, _, _ in self.route[2] if idx == ix)
            return float(honors.ease((n - a) / 34) * honors.ease((b - n) / 27))
        return default

    def draw_procession(self, n):
        # One travelling camera sees all stations, including the upcoming luminous
        # silhouette and the departing materialized award. Other walls are point clouds.
        self.draw_outline(self.distance_fields[self.route_scene], self.identity, 0.44)
        for j in range(16):
            side = (-1.0) ** j
            key = honors.floors[(self.route_scene * 9 + j) % honors.offset]
            self.draw_outline(
                self.traces[key],
                honors.model(
                    side * (4.7 + 0.33 * np.sin(j)),
                    1.2 + 1.7 * (j % 3),
                    3.0 - j * 1.90,
                    0.72,
                    side * 15.0,
                ),
                0.61,
            )
        for idx, a, solid, b, x, z in self.route[2]:
            key = honors.cuts[idx][2]
            ph = (
                0.42
                + 0.87 * honors.ease((n - a + 9) / max(1, solid - a))
                + 0.48 * honors.ease((n - solid) / (b - solid))
            )
            angle = -np.sign(x) * 12.0
            if n >= b and self.ultra:
                ph = 1.71 - 1.34 * honors.ease((n - b) / 44.0)
            if n < a or (self.ultra and n > b + 44):
                # A distant station has only its document outline. Surface dust begins
                # when the approaching camera reaches that award's own musical phrase.
                self.draw_outline(self.traces[key], honors.model(x, 2.38, z, 1.04, angle), 0.65)
                continue
            if key == "H745":
                m = honors.model(x, 0.0, z, 1.0, angle)
                honors.Honors.carvemodel(self, 0, m, ph)
                exhibits.draw(self, honors, key, m, ph, 0.94)
            else:
                m = honors.model(x, 2.45, z, 1.04, angle)
                exhibits.draw(self, honors, key, m, ph, 0.96)

    def draw_outline(self, vao, m, gain):
        self.c.enable(gl.BLEND)
        self.c.blend_func = (gl.ONE, gl.ONE)
        self.scene.depth_mask = False
        honors.setu(
            self.outline,
            world=m,
            vp=self.vp,
            seconds=self.t,
            pixelHeight=float(self.h),
            pulse=self.beat,
            gather=1.0,
            glow=gain,
            solid=0.0,
            farPlane=105.0,
        )
        vao.render(gl.POINTS)

    def record(self, key, m, phase=2, gain=1, stars=True):
        name = honors.cuts[self.current][2]
        featured = "D" + name[1:] if name in ("H19", "H63", "H1612", "H2655") else name
        if stars and key == featured:
            self.draw_counts["hero"] += 1
            return exhibits.draw(self, honors, name, m, phase, 0.91)
        # Every supporting station, including the companion display behind a medal, has no surface pass.
        if not self.drew_field:
            self.draw_outline(self.distance_fields[self.current], self.identity, 0.27)
            self.draw_counts["far fields"] += 1
            self.drew_field = True
        self.draw_outline(self.traces[key], m, 0.56 * gain)
        self.draw_counts["near outlines"] += 1

    def carvemodel(self, idx, m, phase):
        assert idx == {"H745": 0, "UK": 1, "H758": 2, "H2573": 3}[honors.cuts[self.current][2]]
        self.draw_counts["hero"] += 1
        name = honors.cuts[self.current][2]
        if self.detail:
            return honors.Honors.carvemodel(self, idx, m, phase)
        if name == "H745":
            super().carvemodel(idx, m, phase)
            return exhibits.draw(self, honors, name, m, phase, 0.92)
        centered = m.copy()
        centered[1, 3] += 2.12
        return exhibits.draw(self, honors, name, centered, phase, 0.91)

    def motion_cue(self, n, ix):
        a, b, *_ = beats[ix]
        if self.route:
            n = max(a, min(b - 1, n))
        return (n - a) / (b - a), float(self.travel[ix](n)), float(self.form[ix](n))


def record():
    global w
    if "--spectrum" in sys.argv:
        w = w.parent / "spectrum"
    if "--procession" in sys.argv:
        w = procession.WORK
    if "--avenues" in sys.argv:
        w = w / "approach"
        w.mkdir(exist_ok=True)
    if "--ultra" in sys.argv:
        w = procession.WORK / "ultra"
        w.mkdir(exist_ok=True)
    from inscription import install

    install(honors)
    f = ScoredHonors()
    r = native.Recorder()

    def wrap(obj):
        for src, proxy in [
            (gl.Framebuffer, native.Target),
            (gl.Texture, native.Tex),
            (gl.VertexArray, native.Draw),
            (gl.Program, native.Program),
        ]:
            if isinstance(obj, src):
                return proxy(obj, r)
        if isinstance(obj, list):
            return list(map(wrap, obj))
        if isinstance(obj, tuple):
            return tuple(map(wrap, obj))
        if isinstance(obj, dict):
            return {k: wrap(v) for k, v in obj.items()}
        return obj

    # The recorder replaces f.c. Retain the active OpenGL context until playback ends.
    _context = f.c
    for key, value in list(vars(f).items()):
        if key not in ("cards", "c"):
            setattr(f, key, wrap(value))
    f.c = r
    f.cards.C = r
    for key in ("g", "p", "q"):
        setattr(f.cards, key, wrap(getattr(f.cards, key)))
    lib = native_library()

    target = f.resolved.glo if f.ultra else f.out.glo
    if f.processional and not f.detail and "--apple" not in sys.argv:
        for a, b, stations in procession.ROUTES:
            dest = w / f"avenue-{a}.mp4"
            if dest.exists():
                continue
            r.buf.clear()
            for n in range(a, b):
                ix = next(s[0] for s in stations if s[1] <= n < s[3])
                f.frame(n, ix)
                r.emit(9)
            track = w / f"avenue-{a}.bin"
            track.write_bytes(r.buf)
            draft = dest.with_suffix(".partial.mp4")
            require_success(
                lib.playShot(bytes(track), bytes(draft), 1920, 1080, target), "playShot"
            )
            draft.replace(dest)
            print(dest.name, b - a, flush=True)
    if "--avenues" in sys.argv:
        return
    passes = [(f.detail, ix) for ix in [5, 1, 3, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27]]
    if f.ultra and not f.detail:
        passes.extend((True, ix) for ix in spectrum.INSERTS)
    for f.detail, ix in passes:
        if "--apple" in sys.argv and ix != 11:
            continue
        if f.processional and any(
            ix == st[0] for _, _, stations in procession.ROUTES for st in stations
        ):
            continue
        if f.detail and ix not in spectrum.INSERTS:
            continue
        if "--citation" in sys.argv and ix != 5:
            continue
        dest = w / (
            "engraved-05.mp4" if ix == 5 and "--citation" in sys.argv else f"honors-{ix:02}.mp4"
        )
        if f.detail:
            dest = w / f"detail-{ix:02}.mp4"
        if dest.is_file():
            continue
        a, b, hit, full, exit = beats[ix]
        r.buf.clear()
        f.draw_counts = dict.fromkeys(f.draw_counts, 0)
        if f.detail:
            a = spectrum.INSERTS[ix]
        for n in range(a, b):
            f.frame(n, ix)
            r.emit(9)
        assert (
            f.draw_counts["hero"] == b - a
            and f.draw_counts["near outlines"] >= 8 * (b - a)
            and f.draw_counts["far fields"] == b - a
        )
        track = w / f"camera-{ix:02}.bin"
        track.write_bytes(r.buf)
        draft = dest.with_suffix(".partial.mp4")
        draft.unlink(missing_ok=True)
        require_success(lib.playShot(bytes(track), bytes(draft), 1920, 1080, target), "playShot")
        draft.replace(dest)
        print(ix, b - a, hit / 60, full / 60, exit / 60, flush=True)


if __name__ == "__main__":
    record()
