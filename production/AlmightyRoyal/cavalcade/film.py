"""A continuous royal column in the original Song 11 camera edit."""

from pathlib import Path
import sys
import numpy as np
import moderngl as gl
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parents[2]))
from concert_runtime import require_success

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here.parent / "tides"), str(here.parent / "stride"), str(here.parent)]
import waves
from confluence import companies
from models import work, build
from material import VERT, FRAG, GROUND, FINISH
from distance import Distant
from horse_walk import Gait
from registered import vec, buffer, setu, original_time, song, stride
from shot import QUAD, reader
from standards import Standards
from p3d.api import CameraState
from release_tools import tides_release

# tides/release.py by path: stride/ also has a release.py and is earlier on sys.path.
release = tides_release()

edition = "The Kings' March"
handles = [*waves.handles, (184, 190)]
windows = [(5867, 5970), (7025, 7562), (7824, 8356), (8496, 8922), (9366, 9642), (11156, 11350)]
size = (1920, 1080)


class Model:
    def __init__(self, c, program, name):
        data = np.load(work / (name + ".npz"))
        p = data["p"]
        self.frames, vertices, _ = p.shape
        self.poses = c.texture((vertices, self.frames), 3, p.tobytes(), dtype="f4")
        self.normals = c.texture((vertices, self.frames), 3, data["n"].tobytes(), dtype="f4")
        self.rows = c.buffer(reserve=11 * 4 * 45000, dynamic=True)
        geom = buffer(c, np.c_[np.arange(vertices), data["attr"]])
        self.va = c.vertex_array(
            program,
            [(geom, "1f 4f", "vertex", "surface"), (self.rows, "4f 4f 3f /i", "at", "cues", "dye")],
            c.buffer(data["tri"].tobytes()),
        )

    def paint(self, p, rows, role, mirror):
        if not len(rows):
            return
        self.rows.write(vec(rows))
        self.poses.use(2)
        self.normals.use(3)
        setu(p, poses=2, normals=3, frames=self.frames, role=role, mirror=mirror)
        self.va.render(instances=len(rows))


def ground_cast():
    people, _ = companies()
    # Keep space for a full stride. A second diagonal thinning pass breaks
    # neighbouring-cell collisions without arranging the marchers in ranks.
    rng = np.random.default_rng(50866)
    p = people[rng.permutation(len(people))]
    for rotation, spacing in [(0.19, 1.65), (0.73, 1.13)]:
        x, z = p[:, 0], p[:, 1]
        cell = np.floor(
            np.c_[
                x * np.cos(rotation) - z * np.sin(rotation),
                x * np.sin(rotation) + z * np.cos(rotation),
            ]
            / spacing
        )
        _, idx = np.unique(cell, axis=0, return_index=True)
        p = p[np.sort(idx)]
    # Reserve the central approach for the horse teams and their escorts.
    p = p[abs(p[:, 0]) > 10.2]
    p[:, 4] = np.clip(p[:, 4], 0.97, 1.23)
    col = np.array(
        [
            [0.69, 0.80, 1.0],
            [0.81, 0.86, 1.0],
            [0.87, 0.75, 0.94],
            [0.59, 0.82, 0.86],
            [0.88, 0.85, 0.92],
            [0.84, 0.79, 0.69],
        ]
    )
    p[:, 5:8] = col[rng.integers(0, len(col), len(p))] * rng.uniform(0.76, 1.08, (len(p), 1))
    return p


class Film:
    render = waves.Waves.render

    def __init__(self):
        self.c = c = gl.create_standalone_context(require=330)
        self.base = c.texture(size, 3)
        self.base.filter = (gl.LINEAR, gl.LINEAR)
        self.draw = c.framebuffer(
            [c.renderbuffer(size, components=4, samples=2)], c.depth_renderbuffer(size, samples=2)
        )
        self.color = c.texture(size, 4)
        self.read = c.framebuffer([self.color])
        self.out = c.framebuffer([c.texture(size, 4)])
        self.p = c.program(vertex_shader=VERT, fragment_shader=FRAG)
        quad = buffer(c, [(-1, -1), (1, -1), (-1, 1), (1, 1)])
        self.floor = c.program(vertex_shader=QUAD, fragment_shader=GROUND)
        self.fquad = c.vertex_array(self.floor, [(quad, "2f", "p")])
        self.finish = c.program(vertex_shader=QUAD, fragment_shader=FINISH)
        self.q = c.vertex_array(self.finish, [(quad, "2f", "p")])
        self.m = {s.stem: Model(c, self.p, s.stem) for s in work.glob("*.npz")}
        self.people = ground_cast()
        self.flags = Standards(c, self.people)
        self.titles = c.texture(size, 2, np.load(work / "titles.npy").tobytes())
        self.stride = Gait().length
        self.distant = Distant(c)
        self.seen = None
        print("Marchers before frustum culling", len(self.people), flush=True)

    def assembly(self, cam, t, tr, phase):
        r = self.people
        x = r[:, 0] + r[:, 2] * tr
        # The joining groups ease into the same heading as the retinue at the avenue.
        edge = np.abs(x) < 9.6
        x = np.where(edge, np.sign(r[:, 0]) * (9.6 + 0.50 * r[:, 8]), x)
        head = np.arctan(np.where(edge, 0, r[:, 2]))
        phasePer = phase + (r[:, 3] - 0.5) * 0.89
        rows = np.c_[
            x,
            np.zeros(len(r)),
            r[:, 1] + tr,
            head,
            r[:, 4],
            phasePer,
            np.zeros(len(r)),
            r[:, 8],
            r[:, 5:8],
        ]
        groups = {}

        def distribute(name, data, role, split=True):
            a = vec(data)
            xy, z = cam.project(a[:, :3] + [0, 0.95, 0])
            keep = (
                (z > 1.7)
                & (z < 235)
                & (a[:, 2] > -214)
                & (xy[:, 0] > -0.14)
                & (xy[:, 0] < 1.14)
                & (xy[:, 1] > -0.24)
                & (xy[:, 1] < 1.24)
            )
            for tier, lo, hi in (
                [("near", 0, 16), ("mid", 16, 42), ("far", 42, 240)]
                if split
                else [("near", 0, 34), ("mid", 34, 240)]
            ):
                sel = keep & (z >= lo) & (z < hi)
                if np.any(sel):
                    groups[name + tier] = (role, a[sel], z[sel])

        tunics = r[:, 8] > 0.54
        distribute("pilgrim", rows[~tunics], 0)
        distribute("escort", rows[tunics], 0)
        escorts = []
        kings = []
        coaches = []
        horses = []
        for i in range(-13, 14):
            seed = (i * 0.61803) % 1.0
            z = i * 23.4 + 1.8 * np.sin(i * 1.7) + tr
            # Offset each state carriage so four horses remain distinct in the long lens.
            x = 1.55 * np.sin(i * 1.9 + 0.3)
            angle = 0.036 * np.cos(i * 1.67)
            scale = 1.10 + 0.13 * (i % 3 == 0)
            cues = [scale, phase + seed, -tr / scale, seed]
            coaches.append([x, 0, z, angle, *cues, 1.0, 1.0, 1.0])
            for j, (dx, dz, offset) in enumerate(
                [
                    (-0.72, -3.18, 0.12),
                    (0.72, -3.20, 0.61),
                    (-0.76, -5.99, 0.39),
                    (0.76, -6.0, 0.86),
                ]
            ):
                horses.append(
                    [
                        x + scale * (dx * np.cos(angle) + dz * np.sin(angle)),
                        0,
                        z + scale * (dz * np.cos(angle) - dx * np.sin(angle)),
                        angle,
                        scale,
                        (-tr / scale) / self.stride + offset + seed,
                        0,
                        seed + 0.1 * j,
                        1.0,
                        1.0,
                        1.0,
                    ]
                )
            for side in (-1, 1):
                for j, dz in enumerate((-9.2, -5.5, -1.8, 2.1, 6.2, 9.3)):
                    anchor = side * (4.55 + 0.36 * np.sin(i + j * 0.74))
                    row = [
                        anchor,
                        0,
                        z + dz + 0.31 * (side > 0),
                        0.035 * np.sin(i + j),
                        1.23 + 0.07 * ((i + j) % 3),
                        phase + 0.17 * j + 0.21 * side + seed,
                        0,
                        seed,
                    ]
                    kings.append(row + [0.94, 0.74, 0.45])
                    outer = [
                        side * (7.05 + 0.43 * np.cos(i - j)),
                        0,
                        z + dz + 1.15,
                        0.0,
                        1.13,
                        phase + 0.22 * j + seed,
                        0,
                        (seed + 0.33) % 1,
                    ]
                    escorts.append(outer + [0.59, 0.59, 0.83])
        distribute("king", kings, 1)
        distribute("regalia", [v[:8] + [1.0, 1.0, 1.0] for v in kings], 4, False)
        # Keep the royal attendants in the same physical pass as the outer walkers.
        add = vec(escorts)
        old = {k: groups.pop(k) for k in list(groups) if k.startswith("escort")}
        distribute("escort", add, 0)
        for k, (role, a, d) in old.items():
            if k in groups:
                _, b, e = groups[k]
                groups[k] = (role, np.concatenate((a, b)), np.r_[d, e])
            else:
                groups[k] = (role, a, d)
        distribute("coach", coaches, 3, False)
        distribute("horse", horses, 2, False)
        return groups

    def frame(self, n):
        c = self.c
        t = n / 60
        active = next(((a, b) for a, b in windows if a <= n < b), None)
        fade = 0.0
        if active:
            s = original_time(n)
            cam = song.CAMERA.state(s)
            if n >= 11156:
                u = (n - 11156) / 194
                cam = CameraState(
                    np.array([-1.9 + 1.6 * u, 1.48 + 0.14 * u, -69.5 - 2.0 * u]),
                    np.array([0.20, 2.17, -45.0 - 2.0 * u]),
                    fov=48.0,
                )
            elif n >= 9366:
                cam = waves.arrival_camera(t)
            phase = stride(s)
            stage = 35.0 if n < 6000 else 14.0 if n < 7600 else 0.0
            tr = stage - 1.51 * (s - 134.54)
            vp = cam.proj() @ cam.view()
            self.draw.use()
            self.draw.clear(depth=1.0)
            c.disable(gl.DEPTH_TEST | gl.BLEND)
            self.base.build_mipmaps()
            self.base.use(0)
            setu(self.floor, plate=0, inv=np.linalg.inv(vp), eye=cam.pos)
            self.fquad.render(gl.TRIANGLE_STRIP)
            stamp = (active[0], n // 6)
            if self.seen != stamp:
                self.groups = self.assembly(cam, s, tr, phase)
                self.travel0 = tr
                self.phase0 = phase
                self.seen = stamp
            groups = self.groups
            dz = tr - self.travel0
            dp = phase - self.phase0
            c.enable(gl.DEPTH_TEST | gl.BLEND)
            c.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
            setu(self.p, vp=vp, eye=cam.pos, clock=s, dz=dz, dp=dp, hoofStride=self.stride)
            for key, (role, rows, depth) in groups.items():
                if not key.endswith("far"):
                    self.m[key].paint(self.p, rows[depth < 42], role, -1.0)
            c.disable(gl.BLEND)
            for key, (role, rows, _) in groups.items():
                if key in self.distant.tex:
                    self.distant.draw(key, vp, cam, s, rows, dz, dp)
                else:
                    self.m[key].paint(self.p, rows, role, 1.0)
            c.enable(gl.BLEND)
            c.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
            self.flags.draw(cam, vp, s, phase, tr, 0.0)
            c.disable(gl.BLEND | gl.DEPTH_TEST)
            c.copy_framebuffer(self.read, self.draw)
            a, b = active
            fade = min(1.0, (n - a + 1) / 8, (b - n) / 8)
        self.out.use()
        self.base.use(0)
        self.color.use(1)
        self.titles.use(6)
        setu(
            self.finish,
            plate=0,
            scene=1,
            titles=6,
            fade=fade,
            t=t,
            caption=float(8080 <= n < 8356 or 9366 <= n < 9642 or n >= 11156),
        )
        self.q.render(gl.TRIANGLE_STRIP)


def main():
    work.mkdir(exist_ok=True)
    if "--bake" in sys.argv or not (work / "horsemid.npz").exists():
        build()
    if "--bake" in sys.argv or not (work / "titles.npy").exists():
        from lettering import bake_lettering

        bake_lettering()
    if "--bake" in sys.argv:
        return
    if "--release" in sys.argv:
        release.work = work
        release.sections = handles
        release.hd = waves.folder / "Almighty God - Rivers of Starlight 1080p60.mp4"
        release.phone = waves.folder / "Song 11 - Rivers of Starlight - Phone.mp4"
        release.conform(
            "--phone" in sys.argv,
            edition,
            "Song 11 - The Kings' March - Royal Procession Preview.mp4",
            True,
            116,
            46,
        )
        return
    waves.handles = handles
    waves.work = work
    film = Film()
    if "--proof" in sys.argv:
        for n in [7080, 7380, 7980, 8748, 9470, 11232]:
            s = reader(waves.source, n, 1, "rgb24")
            film.base.write(s.stdout.read(1920 * 1080 * 3))
            require_success(s.wait(), "Frame reader")
            film.frame(n)
            im = Image.frombytes("RGB", size, film.out.read(components=3)).transpose(
                Image.Transpose.FLIP_TOP_BOTTOM
            )
            im.resize((960, 540), Image.Resampling.LANCZOS).save(
                work / f"check-{n}.jpg", quality=94
            )
    else:
        film.render()


if __name__ == "__main__":
    main()
