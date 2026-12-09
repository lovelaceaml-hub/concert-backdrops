"""Trace the arriving companies to the aisle, then orbit the crowned procession."""

from pathlib import Path
import sys
import numpy as np
import moderngl as gl
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from arrivals import FirstCompanies, m, prior, vec, setu, buffer, art, proc
from continuity import CrownedWalker, Lyrics
from confluence import companies
from pilgrims import singers_on_the_road

sys.path.append(str(Path(__file__).resolve().parents[2]))
from concert_runtime import require_success

work = Path("/private/tmp/s11-royal-arrival")
work.mkdir(exist_ok=True)
edition = "The Royal Arrival"
previous = m.folder / "Almighty God - The Gathering of Nations 1080p60.mp4"
lo, hi = 6720, 9840
start = 6830
entrance = 9020
end = round(162.86 * 60)
# Camera angles move in a single direction; the long profile lets the audience
# see several complete steps before the crane clears the rear wheel.
times = [150.3333, 151.48, 152.78, 153.75, 155.23, 157.26, 159.75, 162.86]
orbit = PchipInterpolator(times, [2.76, 3.06, 3.99, 4.57, 4.78, 5.46, 6.10, 6.34])
radius = PchipInterpolator(times, [7.6, 8.3, 12.1, 13.8, 14.4, 21.4, 39.5, 69.0])
height = PchipInterpolator(times, [0.86, 1.15, 2.22, 2.37, 2.61, 5.7, 14.2, 28.0])
swell = gaussian_filter1d(prior.score["swell"], 24)
weights = np.maximum(0.05, swell) ** 2 + 0.12
integral = np.cumsum(weights)


def position_in_swell(t):
    a, b = np.interp([155.18, 162.86], prior.score_times, integral)
    return prior.ease(np.clip((np.interp(t, prior.score_times, integral) - a) / (b - a), 0, 1))


class Routes:
    def __init__(self, layer):
        rng = np.random.default_rng(2791)
        pearl = 0.55 * proc.lin("#fff0dc") + 0.45 * proc.lin("#dce8ff")
        # Beat of arrival, approach angle, side, joining point, people, standard.
        first = [
            (118.9, 67, -1, 34, 3, "jp"),
            (122.4, 72, 1, 25, 5, "gh"),
            (125.0, 48, -1, 47, 6, "ph"),
            (127.2, 57, 1, 40, 7, "br"),
            (130.0, 79, -1, 23, 6, "kr"),
            (132.2, 64, 1, 52, 8, "mx"),
            (135.0, 43, -1, 35, 9, "ke"),
            (137.5, 76, 1, 30, 9, "in"),
            (139.2, 72, -1, 54, 8, "ca"),
            (141.4, 56, 1, 46, 10, "nz"),
            (143.5, 68, -1, 18, 11, "fr"),
            (145.1, 49, 1, 22, 11, "za"),
        ]
        later = []
        used = {x[-1] for x in first}
        more = [x for x in art.codes if x not in used]
        for j in range(42):
            later.append(
                (
                    146.0 + j * 0.55 + rng.uniform(-0.22, 0.22),
                    rng.uniform(40, 83),
                    (-1, 1)[j % 2],
                    rng.uniform(-14, 74),
                    rng.integers(7, 14),
                    more[(19 * j) % len(more)],
                )
            )
        values = []
        colors = []
        self.bearers = []
        self.flags = []
        for group, (time, angle, side, z, count, code) in enumerate(first + later):
            lane = side * rng.uniform(2.65, 3.60)
            tint = (
                pearl
                if group % 4 == 0
                else 0.66 * layer.tint[(group * 71) % layer.n] + 0.34 * pearl
            )
            self.bearers.append(len(values))
            self.flags.append(art.codes.index(code))
            for j in range(count):
                across = (j % 2 - 0.5) * 1.04 + rng.uniform(-0.20, 0.20)
                values.append(
                    [
                        prior.clock(time * 60),
                        np.deg2rad(angle),
                        side,
                        z,
                        lane,
                        j // 2 * 1.39 + rng.uniform(-0.26, 0.26),
                        across,
                        rng.uniform(0.92, 1.09),
                        rng.random(),
                        group,
                    ]
                )
                colors.append(tint)
        self.fields = np.array(values).T
        self.tints = vec(colors)

    def positions(self, cycle):
        join, angle, side, z, lane, delay, across, h, seed, group = self.fields
        s = 1.64 * (cycle - join) - delay
        r = 4.3
        bend = np.clip(-s / r, 0, angle)
        before = np.maximum(0.0, -s - r * angle)
        # A straight approach, a tangent arc and a straight walk down the gold.
        # s is arclength, so the turning groups keep the same speed and footfall.
        x = (
            lane
            + side * (r * (1.0 - np.cos(bend)) + before * np.sin(angle))
            + across * np.cos(bend)
        )
        depth = (
            z
            + r * np.sin(bend)
            + before * np.cos(angle)
            - np.maximum(s, 0)
            - side * across * np.sin(bend)
        )
        alpha = prior.ease((s + 31) / 10)
        alpha[group == 0] = 1.0
        return vec(
            np.c_[
                x,
                np.zeros_like(x),
                depth,
                h,
                cycle + seed,
                np.zeros_like(x),
                side * bend,
                seed,
                self.tints,
                alpha,
            ]
        )


class Coronation:
    def __init__(self, body):
        self.body = body

    def draw(self, film, rows, skip, mirror):
        setu(film.sh, formation=film.formed)
        self.body.draw(film, rows, skip, mirror)
        setu(film.sh, formation=1.0)


class Arrival(FirstCompanies):
    def __init__(self):
        super().__init__()
        c = self.c
        quad = buffer(c, [(-1, -1), (1, -1), (-1, 1), (1, 1)])
        # Pull each royal's own surface stars into place. The crown resolves first,
        # with a second glint following the horse harness and gilded wheel rims.
        reveal = (
            m.vs.replace("uniform float realScale,rate;", "uniform float realScale,rate,formation;")
            .replace(
                "vec3 aPos=p*root.w+root.xyz;",
                """float wait=.10+.42*(1.-clamp(p.y/2.1,0.,1.))+.26*shape.z;
 float gather=smoothstep(wait-.10,wait+.22,formation);
 float loose=1.-gather;float theta=shape.z*39.+loose*2.4+action.w*4.;
 p+=loose*vec3(cos(theta)*(.14+.48*loose),.15+.65*shape.z,sin(theta)*(.17+.42*loose));
 vec3 aPos=p*root.w+root.xyz;""",
            )
            .replace(
                "float aAlpha=shape.y*color.a,",
                "float aAlpha=shape.y*color.a*smoothstep(wait-.22,wait+.03,formation)*(1.+1.85*gather*(1.-gather)),",
            )
        )
        self.sh = c.program(vertex_shader=reveal, fragment_shader=m.shaders.SPRITE_FS)
        self.va = c.vertex_array(self.sh, [(quad, "2f", "aCorner")])
        setu(self.sh, formation=1.0)
        layer = singers_on_the_road()
        self.routes = Routes(layer)
        king = m.kings_material()
        self.batch = [m.normalize(b) for b in king.sample(150.50)]
        self.gain = king.gain(150.50)
        royal, self.step = m.models(c, self.batch)
        royal["king"] = CrownedWalker(c)
        self.models.update({k: Coronation(v) for k, v in royal.items() if k != "pilgrim"})
        self.letters = c.texture(m.dims, 3, prior.type_atlas())
        self.lyrics = Lyrics(self, {133.77, 150.23, 154.9})
        self.clean = c.framebuffer([c.texture(m.dims, 4)])
        self.title = c.program(
            vertex_shader=m.QUAD,
            fragment_shader="""#version 330
in vec2 st;uniform sampler2D plate,light;out vec4 pix;
void main(){vec3 bg=texture(plate,st).rgb;vec3 l=texture(light,st).rgb+.25*textureLod(light,st,2.).rgb+
 .21*textureLod(light,st,4.).rgb+.10*textureLod(light,st,6.).rgb;pix=vec4(bg+(1.-bg)*(1.-exp(-1.85*l)),1.);}""",
        )
        self.title_va = c.vertex_array(self.title, [(quad, "2f", "p")])
        far, _ = companies()
        keep = (abs(far[:, 0]) > 9) & (abs(far[:, 0]) < 205) & (abs(far[:, 1]) < 218)
        far = far[keep][::3]
        # The streams closest to the avenue remain visible in the final overhead
        # angle. Their changing widths leave gaps through which feet can be seen.
        rng = np.random.default_rng(961)
        banks = []
        for side in (-1, 1):
            for j in range(62):
                z0 = -190 + 6.15 * j + rng.uniform(-3.0, 3.0)
                width = rng.uniform(2.2, 6.8)
                count = rng.integers(54, 101)
                dz = rng.normal(0, 3.9, count)
                dx = rng.normal(0, width * 0.58, count)
                x0 = 8.7 + 2.9 * (1 + np.sin(0.081 * z0)) + 1.6 * np.sin(0.19 * z0)
                x = side * (np.maximum(4.9, x0 + dx + dz * 0.33))
                banks.append(
                    np.c_[
                        x,
                        z0 + dz,
                        side * rng.uniform(0.05, 0.32, count),
                        rng.random(count),
                        rng.uniform(0.93, 1.19, count),
                        np.ones((count, 3)),
                        rng.random(count),
                    ]
                )
        far = np.concatenate([far, *banks])
        x, z = far[:, 0], far[:, 1]
        cell = np.floor(x / 15) + 31 * np.floor(z / 23)
        tint = 0.65 * layer.tint[(cell.astype(int) * 71) % layer.n] + 0.35 * np.array(
            [0.88, 0.89, 0.94]
        )
        self.far = vec(
            np.c_[
                x,
                np.zeros(len(x)),
                z,
                far[:, 4],
                far[:, 3],
                np.zeros(len(x)),
                np.arctan(far[:, 2] * 0.32),
                far[:, 3],
                tint,
                np.ones(len(x)),
            ]
        )
        # One bearer per spatial cell across the distant companies.
        bins = np.floor(far[:, [0, 1]] / 14).astype(int)
        _, self.far_flags = np.unique(bins, axis=0, return_index=True)
        self.flags.buf.orphan((len(self.far_flags) + len(self.routes.flags)) * 24)

    def track(self, n, stage):
        cy = prior.clock(n)
        t = n / 60.0
        if n >= entrance:
            tr = -self.step * (cy - prior.clock(entrance))
            s = position_in_swell(t)
            # A low first look up at the leading crown, then the lens follows the
            # whole four-in-hand, climbs and opens up on the scored swell.
            angle = float(orbit(t))
            r = float(radius(t)) + 10 * s
            y = float(height(t)) + 4 * s
            widen = prior.ease((t - 150.65) / 2.1)
            subject = np.array([0.15 * (1.0 - widen), 0.0, 24.0 + tr - 10.85 + 7.0 * widen])
            eye = subject + [r * np.sin(angle), y, r * np.cos(angle)]
            aim = subject + [0, 2.67 + 0.30 * widen + 7.7 * s, -0.8 - 33 * s]
            return prior.lens(eye, aim, 41.0 + 5 * widen + 11 * s), cy, tr, cy
        if t < 122.4:
            u = prior.phrase(n, start, 122.4 * 60)
            hero = self.routes.positions(cy)[0, :3]
            eye = hero + [-4.0 - 1.6 * u, 1.75 + 2.95 * u, 7.5 + 4.4 * u]
            aim = hero + [1.1, 1.05, -0.25 - 2.4 * u]
        elif t < 133.38:
            u = prior.ease(prior.phrase(n, 122.4 * 60, 133.38 * 60))
            eye = [-8.2 + 14 * u, 5.4 + 3.9 * u, 57 - 6 * u]
            aim = [1.3 - 1.9 * u, 1.35, 32 - 4 * u]
        elif t < 141.95:
            u = prior.ease(prior.phrase(n, 133.38 * 60, 141.95 * 60))
            eye = [26.0 - 7 * u, 3.35 + 1.55 * u, 51 - 6 * u]
            aim = [2.0 - 2 * u, 4.9, 33.0 - 3 * u]
        else:
            u = prior.ease(prior.phrase(n, 141.95 * 60, entrance))
            eye = [-8.5 + 9 * u, 5.55 - 3.5 * u, 4.0 - 5 * u]
            aim = [1.6 - 0.9 * u, 1.55 + 1.75 * u, 35 + 2 * u]
        return prior.lens(eye, aim, 49.0), cy, 0.0, cy

    def royals(self, cam, tr, cy):
        rows = {k: [] for k in self.models if isinstance(k, str)}
        self.formed = 0.055 + 0.945 * prior.ease((self.n - entrance) / 90.0)

        def put(k, x, z, h, step, wheel, seed, gain):
            rows[k].append([x, 0, z, h, step, wheel, 0.0, seed, 1.0, 1.0, 1.0, gain])

        for j in range(-2, 9):
            z = 24 + j * 20.8 + tr
            seed = (j * 0.618) % 1
            put("coach", 0, z, 1.0, 0, -tr, seed, 1.72)
            for side in (-1, 1):
                for rank, dz in enumerate((-3.30, -6.25)):
                    gait = cy + 0.44 + (0 if side < 0 else 0.48) + rank * 0.48 + seed
                    put(
                        "horse",
                        side * 0.61,
                        z + dz,
                        1.0,
                        gait,
                        0.0,
                        seed,
                        1.04 if side < 0 else 0.86,
                    )
                    put(f"rein{side}{rank}", 0, z, 1.0, gait, 0.0, seed, 1.0)
            for k, (x, dz) in enumerate(
                [(-2.08, -9.50), (0.15, -10.85), (2.1, -9.45), (-2.30, 2.88), (2.24, 3.69)]
            ):
                put(
                    "king",
                    x,
                    z + dz,
                    1.24,
                    cy + 0.47 + seed + (k % 2) * 0.5,
                    -tr,
                    seed + k * 0.11,
                    1.74,
                )
        groups = []
        for key, group in rows.items():
            g = vec(group)
            xy, z = cam.project(g[:, :3] + [0, 1.1, 0])
            visible = (z > 1.7) & np.all((xy > -0.55) & (xy < 1.55), axis=1)
            for a, b, skip in [(0, 27, 1), (27, 66, 3), (66, 126, 8), (126, 260, 18)]:
                part = g[visible & (z >= a) & (z < b)]
                if len(part):
                    groups.append((key, part, skip))
        return groups

    def gather(self, cam, ph, tr, cy):
        self.c.enable(gl.PROGRAM_POINT_SIZE)
        setu(self.build, vp=cam.proj() @ cam.view(), eye=cam.pos, t=self.n / 60)
        self.city.render(gl.POINTS)
        rows = self.routes.positions(cy)

        def standards(r, ids):
            return vec(np.c_[r[:, 0], r[:, 2] - tr, np.zeros(len(r)), r[:, 7], r[:, 3], ids])

        if self.n >= entrance:
            # Keep the lens-side foreground clear without taking people off
            # the avenue ahead of and behind the camera's moving subject.
            centre = 24.0 + tr - 4.0
            near = np.abs(rows[:, 2] - centre)
            rows[:, 11] *= 0.13 + 0.87 * prior.ease((near - 10.0) / 11.0)
        fc = rows[self.routes.bearers]
        flag_mask = fc[:, 11] > 0.78
        if self.n >= entrance:
            flag_mask &= np.linalg.norm(fc[:, :3] - cam.pos, axis=1) > 14
        flags = standards(fc, self.routes.flags)[flag_mask]
        distant = prior.ease((self.n / 60.0 - 148.0) / 8.0)
        if distant > 0:
            far = self.far.copy()
            walk = 1.45 * (cy - prior.clock(entrance))
            far[:, 2] -= walk
            far[:, 0] -= walk * np.tan(far[:, 6])
            far[:, 4] += cy
            open_view = 1.0 - position_in_swell(self.n / 60.0)
            gap = 4.65 + 24.0 * open_view * (
                1.0 - prior.ease((np.abs(far[:, 2] - (24.0 + tr)) - 12.0) / 21.0)
            )
            far[:, 11] *= distant * prior.ease((abs(far[:, 0]) - gap) / 5.0)
            bearers = far[self.far_flags]
            ids = (np.arange(len(bearers)) * 37) % len(art.codes)
            mask = bearers[:, 11] > 0.62
            flags = np.concatenate((flags, standards(bearers, ids)[mask]))
            rows = np.concatenate((rows, far))
        self.flags.instances = flags
        xy, z = cam.project(rows[:, :3] + [0, 1.0, 0])
        d = np.linalg.norm(rows[:, :3] - cam.pos, axis=1)
        keep = (
            (rows[:, 11] > 0.016)
            & (z > 1.6)
            & (d < 300)
            & np.all((xy > -0.12) & (xy < 1.12), axis=1)
        )
        ix = np.flatnonzero(keep)
        r = rows[ix]
        self.depth.draw(self, cam, r)
        groups = []
        for a, b, skip in [
            (0, 23, 1),
            (23, 46, 3),
            (46, 84, 7),
            (84, 140, 17),
            (140, 220, 36),
            (220, 310, 62),
        ]:
            band = (d[ix] >= a) & (d[ix] < b)
            for i in range(4):
                party = r[band & (ix % 4 == i)]
                if len(party):
                    groups.append((i, party, skip))
        if self.n >= entrance:
            groups += self.royals(cam, tr, cy)
        return groups

    def frame(self, n):
        self.n = n
        if n < start or n >= end:
            self.copy()
            return
        self.scene(n, 0)
        cam, _, _, cy = self.track(n, 0)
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
            corner=float(120.78 < n / 60 < 130.97),
            royal=0.0,
            reprise=0.0,
        )
        self.q.render(gl.TRIANGLE_STRIP)
        if 133.77 < n / 60 < 139.46 or 150.23 < n / 60 < 160.62:
            self.c.copy_framebuffer(self.clean, self.out)
            self.lyrics.draw(n)
            self.out.use()
            self.c.disable(gl.BLEND)
            self.clean.color_attachments[0].use(0)
            self.lyrics.light.color_attachments[0].use(1)
            setu(self.title, plate=0, light=1)
            self.title_va.render(gl.TRIANGLE_STRIP)

    def shoot(self, proof):
        samples = [
            start,
            7100,
            7285,
            7410,
            7670,
            7890,
            8150,
            8430,
            8670,
            9000,
            9023,
            9062,
            9100,
            9160,
            9250,
            9380,
            9490,
            9585,
            9690,
            9765,
        ]
        if not proof:
            samples = range(lo, hi)
            pipe = m.reader(previous, lo, hi - lo, "rgb24")
            enc = prior.writer()
            path = work / "flight-0.tmp.mp4"
            path.unlink(missing_ok=True)
            require_success(enc.startFilm(bytes(path), *m.dims), "startFilm")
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
                im.thumbnail((800, 450))
                im.save(work / f"{n}.jpg", quality=93)
            else:
                require_success(enc.submitFilmFrame(self.out.glo), "submitFilmFrame")
                if n % 300 == 0:
                    print("frame", n, flush=True)
        if not proof:
            require_success(pipe.wait(), "Frame reader")
            require_success(enc.endFilm(), "endFilm")
            path.replace(work / "flight-0.mp4")


if __name__ == "__main__":
    if sys.argv[1] == "finish":
        from flight_delivery import finish_edit

        finish_edit(
            int(sys.argv[2]),
            edition=edition,
            master=previous,
            phone=m.folder / "Song 11 - The Gathering of Nations - Phone.mp4",
            windows=[(lo, hi)],
            takes=work,
            preview_start=110,
            preview_length=66,
            preview_title="Procession Preview",
        )
    else:
        Arrival().shoot(sys.argv[1] == "proof")
