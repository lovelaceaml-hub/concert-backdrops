"""Introduce the pilgrims at walking height before the concert's great crowd reveal."""

from pathlib import Path
import sys
import numpy as np
import moderngl as gl
from PIL import Image
import continuity
from continuity import m, prior, vec, setu, buffer, proc, Walker, singers_on_the_road
from pilgrims import CrowdDepth
from stage import prepare
from standards import Standards
import art

sys.path.append(str(Path(__file__).resolve().parents[2]))
from concert_runtime import require_success

work = Path("/private/tmp/s11-arrivals")
work.mkdir(exist_ok=True)
edition = "The First Footsteps"
previous = m.folder / "Almighty God - Crowns of Light 1080p60.mp4"
handle = (6600, 7080)
first, second, wide = [round(t * 60) for t in (110.395, 113.831, 117.222)]


class FirstCompanies(m.Film):
    copy = prior.Flight.copy

    def __init__(self):
        quad = self.initialize_stage()
        c = self.c
        self.finish = c.program(vertex_shader=m.QUAD, fragment_shader=continuity.aisle_shader())
        self.q = c.vertex_array(self.finish, [(quad, "2f", "p")])
        self.plain = c.program(
            vertex_shader=m.QUAD,
            fragment_shader="#version 330\nin vec2 st;out vec4 pixel;uniform sampler2D src;void main(){pixel=texture(src,vec2(st.x,1.-st.y));}",
        )
        self.quad_copy = c.vertex_array(self.plain, [(quad, "2f", "p")])
        self.ink = c.texture(m.dims, 2, np.load("/private/tmp/s11-cavalcade/titles.npy").tobytes())
        self.letters = c.texture((1, 1), 3, bytes(3))
        self.build = c.program(vertex_shader=prior.BUILD_VS, fragment_shader=prior.BUILD_FS)
        self.city = c.vertex_array(
            self.build, [(buffer(c, np.load(prepare())), "3f 3f 1f", "pos", "color", "size")]
        )
        cast = singers_on_the_road()
        self.models = {i: Walker(c, p, cast) for i, p in enumerate(cast.protos)}
        self.depth = CrowdDepth(c)
        # The first three travel together throughout both takes. Each later party
        # enters on a different bearing, with space between its members.
        self.positions = []
        self.variant = []
        self.tints = []
        rng = np.random.default_rng(83)
        pearl = 0.55 * proc.lin("#fff0dc") + 0.45 * proc.lin("#dce8ff")
        for party, (x, z, slope, members) in enumerate(
            [
                (-23, 41, -0.14, [(0, 0), (-1.22, 1.44), (1.05, 2.60)]),
                (-30, 39, -0.47, [(0, 0), (1.27, 1.56), (-1.30, 1.92), (0.28, 3.42)]),
                (-18, 37, 0.31, [(0, 0), (1.15, 1.47), (-1.13, 2.52), (0.9, 3.95)]),
                (-34, 34, -0.65, [(0, 0), (-1.36, 1.77), (0.67, 2.58), (-0.55, 4.16)]),
                (-16, 29, 0.37, [(0, 0), (-1.24, 1.36), (1.03, 2.54), (-0.50, 3.96), (0.96, 5.62)]),
            ]
        ):
            for dx, dz in members:
                i = len(self.positions)
                self.positions.append(
                    [x + dx, z + dz, slope, rng.random(), rng.uniform(0.93, 1.09)]
                )
                self.variant.append(i % len(self.models))
                self.tints.append(
                    pearl if party == 0 else 0.73 * cast.tint[(party * 71) % cast.n] + 0.27 * pearl
                )
        self.positions = vec(self.positions)
        self.variant = np.array(self.variant)
        self.tints = vec(self.tints)
        self.banners = Standards(c, self.positions)
        self.banners.instances = vec(
            np.c_[self.positions[[7, 15]], [art.codes.index(code) for code in ("jp", "gh")]]
        )
        self.flags = self.banners

    def track(self, n, shot):
        phase = prior.clock(n) - prior.clock(first)
        travel = -1.29 * phase
        if shot == 0:
            u = prior.phrase(n, first, second)
            center = np.array([-23 - 0.14 * travel, 0.0, 41 + travel])
            cam = prior.lens(
                center + [-4.26 - 0.86 * u, 1.03 + 0.51 * u, -2.52 + 4.19 * u],
                center + [0, 1.04, 0.70],
                38.0 + 3.0 * u,
            )
        else:
            u = prior.ease(prior.phrase(n, second, wide))
            center = np.array([-23 - 0.14 * travel, 0.0, 41 + travel])
            cam = prior.lens(
                center + [-7.0 - 2.2 * u, 2.12 + 3.48 * u, 10.7 + 8.3 * u],
                center + [0, 1.12 + 0.10 * u, -2.16 - 1.84 * u],
                46.0 + 4.0 * u,
            )
        return cam, phase, travel, prior.clock(n)

    def gather(self, cam, ph, tr, cycle):
        self.c.enable(gl.PROGRAM_POINT_SIZE)
        setu(self.build, vp=cam.proj() @ cam.view(), eye=cam.pos, t=self.n / 60)
        self.city.render(gl.POINTS)
        p = self.positions[:3] if self.n < second else self.positions
        self.flags.instances = self.flag_rows[:0] if self.n < second else self.flag_rows
        rows = vec(
            np.c_[
                p[:, 0] + p[:, 2] * tr,
                np.zeros(len(p)),
                p[:, 1] + tr,
                p[:, 4],
                cycle + p[:, 3],
                np.zeros(len(p)),
                np.arctan(p[:, 2]),
                p[:, 3],
                self.tints[: len(p)],
                np.ones(len(p)),
            ]
        )
        self.depth.draw(self, cam, rows)
        return [
            (i, rows[self.variant[: len(p)] == i], 1)
            for i in self.models
            if np.any(self.variant[: len(p)] == i)
        ]

    def frame(self, n):
        self.n = n
        if not first <= n < wide:
            self.copy()
            return
        shot = int(n >= second)
        self.scene(n, shot)
        cam, _, _, cy = self.track(n, shot)
        self.out.use()
        for i, tex in enumerate(
            (
                self.sky.color_attachments[0],
                self.em.color_attachments[0],
                self.ink,
                self.base,
                self.letters,
            )
        ):
            tex.use(i)
        setu(
            self.finish,
            inverseVP=np.linalg.inv(cam.proj() @ cam.view()),
            eye=cam.pos,
            beatPhase=cy * 2,
            sky=0,
            em=1,
            ink=2,
            source=3,
            letters=4,
            time=n / 60,
            corner=0.0,
            royal=0.0,
            reprise=0.0,
        )
        self.q.render(gl.TRIANGLE_STRIP)

    def shoot(self, proof):
        self.flag_rows = self.flags.instances.copy()
        lo, hi = handle
        if proof:
            samples = [first, first + 17, second - 1, second, second + 60, wide - 1]
        else:
            samples = range(lo, hi)
            pipe = m.reader(previous, lo, hi - lo, "rgb24")
            enc = prior.writer()
            output = work / "flight-0.tmp.mp4"
            output.unlink(missing_ok=True)
            require_success(enc.startFilm(bytes(output), *m.dims), "startFilm")
        for n in samples:
            if proof:
                pipe = m.reader(previous, n, 1, "rgb24")
            raw = pipe.stdout.read(1920 * 1080 * 3)
            assert len(raw) == 1920 * 1080 * 3
            self.base.write(raw)
            self.frame(n)
            if proof:
                require_success(pipe.wait(), "Frame reader")
                im = Image.frombytes("RGB", m.dims, self.out.read(components=3)).transpose(
                    Image.Transpose.FLIP_TOP_BOTTOM
                )
                im.thumbnail((960, 540))
                im.save(work / f"take-{n}.jpg", quality=94)
            else:
                require_success(enc.submitFilmFrame(self.out.glo), "submitFilmFrame")
        if not proof:
            require_success(pipe.wait(), "Frame reader")
            require_success(enc.endFilm(), "endFilm")
            output.replace(work / "flight-0.mp4")


if __name__ == "__main__":
    if sys.argv[1] == "finish":
        from flight_delivery import finish_edit

        finish_edit(
            int(sys.argv[2]),
            edition=edition,
            master=previous,
            phone=m.folder / "Song 11 - Crowns of Light - Phone.mp4",
            windows=[handle],
            takes=work,
            preview_start=110,
            preview_length=52,
            preview_title="Procession Preview",
        )
    else:
        FirstCompanies().shoot(sys.argv[1] == "proof")
