"""Hold the global procession in reserve until the royal party has entered."""

from pathlib import Path
import sys
import numpy as np
import moderngl as gl
from PIL import Image
from arrivals import FirstCompanies, wide, m, prior, vec, setu, buffer, proc, art
from continuity import Lyrics
from pilgrims import singers_on_the_road

sys.path.append(str(Path(__file__).resolve().parents[2]))
from concert_runtime import require_success

work = Path("/private/tmp/s11-crescendo")
work.mkdir(exist_ok=True)
edition = "The Gathering of Nations"
previous = m.folder / "Almighty God - The First Footsteps 1080p60.mp4"
# The choir answers the royal pullback on its original musical phrase.
# Continue the same flag flight on the other side of that cut.
flight_in = 9642
choir_in = round(162.86 * 60)
flight_back = round(167.74 * 60)
flight_end = flight_back + 7562 - wide - (choir_in - flight_in)
handles = [(6960, 9120), (9600, 9840), (9960, 10560)]
turns = [wide, round(125.465 * 60), round(133.383 * 60), round(142.949 * 60), 9118]
entrance = 9020


class Gathering(FirstCompanies):
    def __init__(self):
        super().__init__()
        cast = singers_on_the_road()
        self.parties = []
        # Bodies travel with their own flag bearer. Offsets are in metres and keep
        # space between the successive parties as they walk into the avenue.
        rng = np.random.default_rng(1217)
        pearl = 0.55 * proc.lin("#fff0dc") + 0.45 * proc.lin("#dce8ff")
        bank = [
            (-23, 37, -0.09, 6, "jp"),
            (-18, 36, -0.11, 6, "gh"),
            (-29, 41, -0.24, 7, "ph"),
            (-14, 44, -0.06, 7, "br"),
            (-26, 48, -0.15, 8, "kr"),
            (-19, 52, -0.09, 7, "mx"),
            (11, 36, 0.12, 7, "ke"),
            (17, 40, 0.20, 8, "ca"),
            (22, 48, 0.24, 8, "in"),
            (10, 52, 0.08, 7, "nz"),
            (-13, 60, -0.07, 7, "fr"),
            (13, 62, 0.12, 9, "za"),
        ]
        for j, (x, z, slope, count, flag) in enumerate(bank):
            rows = []
            for k in range(count):
                rows.append(
                    [
                        x + (k % 3 - 1) * 1.37 + rng.uniform(-0.37, 0.37),
                        z + 2.05 * (k // 3) + rng.uniform(-0.48, 0.48),
                        slope,
                        rng.random(),
                        rng.uniform(0.91, 1.09),
                    ]
                )
            tint = pearl if j % 3 == 0 else 0.73 * cast.tint[(j * 71) % cast.n] + 0.27 * pearl
            self.parties.append((vec(rows), tint, art.codes.index(flag)))
        # More companies approach from behind the last camera. Their feet hold
        # the foreground as the royal light gathers in the middle distance.
        for j in range(12):
            base, tint, flag = self.parties[j]
            p = base.copy()
            p[:, 0] = (-1 if j % 2 == 0 else 1) * (
                8.1 + (j % 3) * 2.3 + np.arange(len(p)) % 3 * 1.22
            )
            p[:, 1] = (
                22
                + (j // 2) * 3.9
                + (np.arange(len(p)) // 3) * 1.77
                + rng.uniform(-0.45, 0.45, len(p))
            )
            p[:, 2] = 0.0
            p[:, 3] = rng.random(len(p))
            self.parties.append((p, tint, (flag + 27) % len(art.codes)))
        # The original buffer is sized for the opening trio's two flags.
        self.flags.buf.orphan(len(self.parties) * 6 * 4)
        self.letters = self.c.texture(m.dims, 3, prior.type_atlas())
        self.hope = Lyrics(self, {133.77})
        self.collage = self.c.framebuffer([self.c.texture(m.dims, 4)])
        quad = buffer(self.c, [(-1, -1), (1, -1), (-1, 1), (1, 1)])
        self.mix = self.c.program(
            vertex_shader=m.QUAD,
            fragment_shader="""#version 330
in vec2 st;out vec4 pix;uniform sampler2D plate,light;uniform int entranceShot;
void main(){
 vec3 rgb=texture(plate,entranceShot==1?vec2(st.x,1.-st.y):st).rgb;
 vec3 l=texture(light,st).rgb+.25*textureLod(light,st,2.).rgb+.18*textureLod(light,st,4.).rgb;
 float zone=entranceShot==1?smoothstep(.09,.29,abs(st.x-.5))*(1.-smoothstep(.41,.58,st.y))*smoothstep(.05,.18,st.y):1.;
 pix=vec4(rgb+(1.-rgb)*(1.-exp(-1.7*l))*zone,1.);
}""",
        )
        self.mix_quad = self.c.vertex_array(self.mix, [(quad, "2f", "p")])

    def track(self, n, shot):
        cycle = prior.clock(n)
        travel = -1.29 * (cycle - prior.clock(wide))
        u = prior.ease(prior.phrase(n, turns[shot], turns[shot + 1]))
        # Each travelling shot has one destination. The final reverse faces
        # the oncoming marchers at the place where the crowns catch the light.
        if shot == 0:
            eye = [-34 + 5 * u, 4.6 - 1.8 * u, 61 - 7 * u]
            aim = [-21 + 2 * u, 1.0, 38 - 4 * u]
        elif shot == 1:
            eye = [-37 + 10 * u, 3.4 + 0.65 * u, 66 - 2.5 * u]
            aim = [-20 + 2 * u, 1.9, 42 - 2 * u]
        elif shot == 2:
            eye = [-39 + 4 * u, 3.8 + 1.6 * u, 61 + 2 * u]
            aim = [-12 + 4 * u, 5.6, 42 - 1.5 * u]
        else:
            eye = [-3.6 + 3.3 * u, 3.1 + 0.2 * u, 19 - 3 * u]
            aim = [-1.5 + 1.5 * u, 1.65 + 0.35 * u, 49 + 6 * u]
        eye = np.array(eye)
        aim = np.array(aim)
        eye[2] += travel
        aim[2] += travel
        return prior.lens(eye, aim, [45.0, 50.0, 46.0, 49.0][shot]), cycle, travel, cycle

    def gather(self, cam, ph, tr, cy):
        self.c.enable(gl.PROGRAM_POINT_SIZE)
        if self.n < entrance:
            setu(self.build, vp=cam.proj() @ cam.view(), eye=cam.pos, t=self.n / 60)
            self.city.render(gl.POINTS)
        else:
            self.em.clear()  # the filmed entrance already includes the starfield
        cast = []
        flags = []
        for j, (base, tint, flag) in enumerate(self.parties[: [5, 8, 12, 24][self.shot]]):
            p = base.copy()
            # As the groups join, turn each party's walk parallel to the road
            # before it reaches the margin of the gold aisle.
            x = p[:, 0] + p[:, 2] * tr
            edge = np.sign(x) * np.maximum(abs(x), 6.6 + (p[:, 0] % 1) * 1.7)
            yaw = np.where(np.abs(x) > 8.4, np.arctan(p[:, 2]), 0.0)
            rows = vec(
                np.c_[
                    edge,
                    np.zeros(len(p)),
                    p[:, 1] + tr,
                    p[:, 4],
                    cy + p[:, 3],
                    np.zeros(len(p)),
                    yaw,
                    p[:, 3],
                    np.tile(tint, (len(p), 1)),
                    np.ones(len(p)),
                ]
            )
            cast.append(rows)
            if j < 12 or j % 3 == 0:
                flags.append([edge[0], p[0, 1] + tr, 0.0, p[0, 3], p[0, 4], flag])
        # Standards.draw applies the global travel once to the poles.
        self.flags.instances = vec(flags)
        self.flags.instances[:, 1] -= tr
        if self.n >= entrance:
            self.flags.instances = self.flags.instances[:0]
        rows = np.concatenate(cast)
        self.depth.draw(self, cam, rows)
        xy, z = cam.project(rows[:, :3] + [0.0, 1.0, 0.0])
        visible = (z > 1.5) & np.all((xy > -0.18) & (xy < 1.18), axis=1)
        groups = []
        for i in self.models:
            for lower, upper, skip in [(0, 27, 1), (27, 56, 3), (56, 500, 7)]:
                group = rows[visible & (np.arange(len(rows)) % 4 == i) & (z >= lower) & (z < upper)]
                if len(group):
                    groups.append((i, group, skip))
        return groups

    def frame(self, n):
        self.n = n
        if not wide <= n < turns[-1]:
            self.copy()
            return
        self.shot = int(np.searchsorted(turns, n, side="right") - 1)
        self.scene(n, self.shot)
        cam, _, _, cy = self.track(n, self.shot)
        self.out.use()
        if n >= entrance:
            self.base.use(0)
            self.em.color_attachments[0].use(1)
            setu(self.mix, plate=0, light=1, entranceShot=1)
            self.mix_quad.render(gl.TRIANGLE_STRIP)
            return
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
            corner=float(120.78 < n / 60 < 130.97),
            royal=0.0,
            reprise=0.0,
        )
        self.q.render(gl.TRIANGLE_STRIP)
        if 133.80 < n / 60 < 139.45:
            self.c.copy_framebuffer(self.collage, self.out)
            self.hope.draw(n)
            self.out.use()
            self.c.disable(gl.BLEND)
            self.collage.color_attachments[0].use(0)
            self.hope.light.color_attachments[0].use(1)
            setu(self.mix, plate=0, light=1, entranceShot=0)
            self.mix_quad.render(gl.TRIANGLE_STRIP)

    def shoot_patch(self, j, proof=False):
        lo, hi = handles[j]
        boundaries = sorted(
            {lo, hi, *[t for t in (flight_in, choir_in, flight_back, flight_end) if lo < t < hi]}
        )
        if not proof:
            enc = prior.writer()
            path = work / f"flight-{j}.tmp.mp4"
            path.unlink(missing_ok=True)
            require_success(enc.startFilm(bytes(path), *m.dims), "startFilm")
        for a, b in zip(boundaries, boundaries[1:]):
            start = a
            if a == flight_in:
                start = wide
            if a == flight_back:
                start = wide + choir_in - flight_in
            samples = (
                [
                    n
                    for n in [
                        wide,
                        7260,
                        7480,
                        7650,
                        7915,
                        8076,
                        8180,
                        8450,
                        8600,
                        8890,
                        9018,
                        9025,
                        9100,
                        9643,
                        9710,
                        10080,
                        10345,
                    ]
                    if a <= n < b
                ]
                if proof
                else range(a, b)
            )
            if not proof:
                pipe = m.reader(previous, start, b - a, "rgb24")
            for n in samples:
                if proof:
                    pipe = m.reader(previous, start + n - a, 1, "rgb24")
                raw = pipe.stdout.read(1920 * 1080 * 3)
                assert len(raw) == 1920 * 1080 * 3
                self.base.write(raw)
                self.frame(n)
                if proof:
                    require_success(pipe.wait(), "Frame reader")
                    im = Image.frombytes("RGB", m.dims, self.out.read(components=3)).transpose(
                        Image.Transpose.FLIP_TOP_BOTTOM
                    )
                    im.thumbnail((720, 405))
                    im.save(work / f"{n}.jpg", quality=93)
                else:
                    require_success(enc.submitFilmFrame(self.out.glo), "submitFilmFrame")
                    if n % 360 == 0:
                        print("frame", n, flush=True)
            if not proof:
                require_success(pipe.wait(), "Frame reader")
        if not proof:
            require_success(enc.endFilm(), "endFilm")
            path.replace(work / f"flight-{j}.mp4")


if __name__ == "__main__":
    if sys.argv[1] == "finish":
        from flight_delivery import finish_edit

        finish_edit(
            int(sys.argv[2]),
            edition=edition,
            master=previous,
            phone=m.folder / "Song 11 - The First Footsteps - Phone.mp4",
            windows=handles,
            takes=work,
            preview_start=110,
            preview_length=66,
            preview_title="Procession Preview",
        )
    else:
        film = Gathering()
        for j in range(len(handles)):
            film.shoot_patch(j, sys.argv[1] == "proof")
