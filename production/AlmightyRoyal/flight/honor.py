"""Return to the filmed sparkle entrance and take one continuous flight around the march."""

from pathlib import Path
import sys
import numpy as np
import moderngl as gl
from PIL import Image
import procession as prior
from procession import m, setu, buffer, vec, writer, phrase, ease, lens, clock
from confluence import BodyStars, companies
from standards import Standards
from geometry import cast
from scene import BODY, SPRITE
import waves

sys.path.append(str(Path(__file__).resolve().parents[2]))
from concert_runtime import require_success

work = Path("/private/tmp/s11-honor")
work.mkdir(exist_ok=True)
edition = "The March of Nations"
base = m.folder / "Almighty God - The Golden Way 1080p60.mp4"
handoff = m.folder / "Almighty God - Original Handoff.mp4"
handles = [(6960, 7680), (7800, 8400), (8400, 9720)]
# Source frames are on the original 60 Hz concert clock. The entrance starts
# at its first frame and stops before the handoff's later kneeling animation.
shots = [
    (7025, 7562, "flight", None),
    (7823, 8080, "original", 7823),
    (8495, 8594, "descent", None),
    (8594, 9020, "original", 8496),
    (9020, 9118, "entrance", 8922),
    (9118, 9642, "court", None),
]


def court_company(rows):
    # The lead carriage needs a broad ceremonial clearing, while the companies
    # farther along the route can march right up to the edge of the gold aisle.
    gap = 7.0 + 25.0 * (1.0 - ease((np.abs(rows[:, 1] + 3.7) - 18.0) / 35.0))
    return np.abs(rows[:, 0]) > gap


class Nations:
    """The animated costumes, country colours and body-bound glints from Rivers of Starlight."""

    def __init__(self, c):
        self.c = c
        people, _ = companies()
        self.people = people
        # At flight height, draw the source cast directly, point for point. The
        # distant directional gait uses those very same 17 poses.
        source = np.load(cast / "pilgrim.npz")
        xyz = source["xyz"]
        self.pose = c.texture((xyz.shape[1], len(xyz)), 3, vec(xyz).tobytes(), dtype="f4")
        grain = np.c_[source["size"], source["seed"], source["edge"]]
        self.grains = len(grain)
        vs = BODY.replace("in vec4 base;", "in vec4 base;in vec2 scaleYaw;")
        vs = vs.replace(
            "vec3 world=base.xyz+p",
            "p.xz=mat2(cos(scaleYaw.y),-sin(scaleYaw.y),sin(scaleYaw.y),cos(scaleYaw.y))*p.xz;vec3 world=base.xyz+p*scaleYaw.x",
        )
        point_vs = vs.replace("gl_Position=v;", "gl_Position=v;gl_Position.z-=.075/max(1.,v.w);")
        self.detail = c.program(vertex_shader=point_vs, fragment_shader=SPRITE)
        self.surface = c.framebuffer(
            [c.texture(m.dims, 4, dtype="f2")], c.depth_renderbuffer(m.dims)
        )
        shell_vs = (
            vs.replace("in vec3 grain;", "in float pointId;out vec3 worldP,material;")
            .replace("gl_VertexID*stepSize", "int(pointId)")
            .replace("float k=grain.y,edge=grain.z;", "float k=0.,edge=0.;")
            .replace("grain.x*2.1", ".025")
            .replace("vec4 v=place(world);", "worldP=world;material=dye;vec4 v=place(world);")
        )
        shell_fs = """#version 330
in vec3 worldP,material;out vec4 pixel;
void main(){vec3 normal=normalize(cross(dFdx(worldP),dFdy(worldP)));float side=abs(dot(normal,normalize(vec3(-.45,.65,.60))));
pixel=vec4(material*(.038+.09*side),.83);}"""
        self.shell = c.program(vertex_shader=shell_vs, fragment_shader=shell_fs)
        self.near = c.buffer(reserve=people.shape[0] * 36, dynamic=True)
        tri = np.load(cast / "pilgrim-shell.npy").astype("u4")
        self.shell_va = c.vertex_array(
            self.shell,
            [
                (buffer(c, np.arange(self.grains)), "1f", "pointId"),
                (self.near, "4f 3f 2f /i", "base", "dye", "scaleYaw"),
            ],
            c.buffer(tri.tobytes()),
        )
        self.points = c.vertex_array(
            self.detail,
            [
                (buffer(c, grain), "3f", "grain"),
                (self.near, "4f 3f 2f /i", "base", "dye", "scaleYaw"),
            ],
        )

        quad = buffer(c, [[-1, -1], [1, -1], [-1, 1], [1, 1]])
        self.shader = c.program(vertex_shader=waves.VS, fragment_shader=waves.FS)
        gait = np.load(waves.atlas_dir / "pilgrim-gait.npy")
        layers, h, w, _ = gait.shape
        self.tex = c.texture_array((w, h, layers), 4, gait.tobytes())
        self.tex.build_mipmaps()
        self.tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        self.buf = c.buffer(reserve=people.nbytes, dynamic=True)
        self.va = c.vertex_array(
            self.shader,
            [
                (quad, "2f", "corner"),
                (self.buf, "4f 1f 3f 1f /i", "path", "scale", "color", "cohort"),
            ],
        )
        self.glints = BodyStars(c, [(self.tex, people, self.buf, self.va)])
        self.texlit = c.texture(m.dims, 4, dtype="f2")
        self.cover = c.texture(m.dims, 4, dtype="f2")
        self.body = c.framebuffer([self.texlit, self.cover])
        self.light = c.framebuffer([self.texlit])
        self.comp = c.program(
            vertex_shader=m.QUAD,
            fragment_shader="""#version 330
in vec2 st;uniform sampler2D lights;uniform float level;out vec4 pix;
void main(){vec4 c=texture(lights,st);pix=vec4(c.rgb*level,clamp(c.a,0.,1.));}""",
        )
        self.q = c.vertex_array(self.comp, [(quad, "2f", "p")])

    def draw(self, film, cam, ph, tr, cy):
        c = self.c
        p = self.people
        pos = np.c_[p[:, 0] + tr * p[:, 2], p[:, 4], p[:, 1] + tr]
        xy, z = cam.project(pos)
        keep = (z > 1.6) & (z < 480) & np.all((xy > -0.14) & (xy < 1.14), axis=1)
        distance = np.linalg.norm(pos - cam.pos, axis=1)
        if film.n >= 9118:
            # A ceremonial space on either side of the gold path keeps the
            # horses silhouetted. The crane sees the full procession beyond it.
            keep &= court_company(p) & (distance > 14.0)
        near = np.flatnonzero(keep & (distance < 36.0) & (distance > 2.5))
        keep &= distance >= 36.0
        ids = np.flatnonzero(keep)
        ids = ids[np.argsort(-z[ids])]
        self.body.use()
        self.body.clear()
        if len(ids):
            self.buf.write(vec(p[ids]))
            vp = cam.proj() @ cam.view()
            c.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
            self.tex.use(0)
            for mirror in (1.0, 0.0):
                setu(
                    self.shader,
                    vp=vp,
                    eye=cam.pos,
                    phase=cy,
                    travel=tr,
                    lowCourt=0.0,
                    arrival=0.0,
                    pilgrims=0,
                    regalia=0,
                    starlit=1.0,
                    royal=0.0,
                    reflected=mirror,
                )
                self.va.render(gl.TRIANGLE_STRIP, instances=len(ids))
            self.light.use()
            self.cover.use(5)
            self.glints.draw(cam, vp, film.n / 60, cy, tr, [len(ids)], 0.0, False)
        film.em.use()
        c.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        self.texlit.use(0)
        setu(self.comp, lights=0, level=0.30 if film.n >= 9118 else 0.64)
        self.q.render(gl.TRIANGLE_STRIP)
        c.blend_func = gl.ONE, gl.ONE
        if len(near):
            r = p[near]
            # Retain the national robe colours of the original handoff.
            dye = r[:, 5:8] * [0.90, 1.03, 1.16]
            self.near.write(
                vec(
                    np.c_[
                        pos[near, 0],
                        np.zeros(len(r)),
                        pos[near, 2],
                        r[:, 3],
                        dye,
                        r[:, 4],
                        np.arctan(r[:, 2]),
                    ]
                )
            )
            self.pose.use(0)
            uniforms = dict(
                vp=cam.proj() @ cam.view(),
                now=film.n / 60,
                phase=cy,
                height=1080.0,
                travel=0.0,
                cycle=0,
                frames=17,
                stepSize=1,
                speed=1.0,
            )
            setu(self.detail, **uniforms, mirror=-1.0)
            self.points.render(gl.POINTS, vertices=self.grains, instances=len(r))
            self.surface.use()
            self.surface.clear(depth=1.0)
            c.disable(gl.BLEND)
            c.enable(gl.DEPTH_TEST)
            self.surface.depth_mask = True
            setu(self.shell, **uniforms, mirror=1.0)
            self.shell_va.render(instances=len(r))
            self.surface.depth_mask = False
            c.depth_func = "<="
            c.enable(gl.BLEND)
            c.blend_func = gl.ONE, gl.ONE
            setu(self.detail, **uniforms, mirror=1.0)
            self.points.render(gl.POINTS, vertices=self.grains, instances=len(r))
            self.surface.depth_mask = True
            c.disable(gl.DEPTH_TEST)
            film.em.use()
            c.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
            self.surface.color_attachments[0].use(0)
            setu(self.comp, lights=0, level=1.0)
            self.q.render(gl.TRIANGLE_STRIP)
            c.blend_func = gl.ONE, gl.ONE


def camera(n, kind, tr):
    if kind == "court":
        # Hold the side of the team through a full step. Accelerate into the turn,
        # cross the front on the second phrase, then clear the rear into the church view.
        turn = ease(phrase(n, 9166, 9588))
        lift = ease(phrase(n, 9450, 9642))
        a = -1.55 - 4.73 * turn
        r = 13.9 + 5.8 * turn + 20 * lift
        subject = np.array([0.0, 0.0, tr - 3.7])
        eye = subject + [r * np.sin(a), 2.6 + 2.1 * turn + 10.3 * lift, r * np.cos(a)]
        return lens(eye, subject + [0.0, 1.35 + 12.8 * lift, -1.0 - 22.0 * lift], 46.0 + 9.0 * lift)
    if kind == "descent":
        u = phrase(n, 8495, 8594)
        eye = np.array([14 - 7 * u, 8.8 - 4.8 * u, 39.0 - 21.0 * u + tr])
        return lens(eye, eye + [-8.5 + 3 * u, -3.8 + 1.8 * u, -29.0], 54.0)
    u = phrase(n, 7025, 7562)
    # Fly forward through the flag-bearing companies. The arc moves from the
    # outside flank into the aisle. Its single change of heading follows the merge.
    eye = np.array(
        [-36.0 + 32.0 * ease(u), 3.25 + 6.6 * (1.0 - u) ** 3 + 2.8 * u**4, 53.0 - 97.0 * u + tr]
    )
    return lens(
        eye, eye + [11.5 * np.sin(np.pi * u) + 3.8, -1.1 - 2.8 * (1.0 - u) ** 2, -29.0], 57.0
    )


class Honor(prior.Flight):
    def __init__(self):
        super().__init__()
        self.nations = Nations(self.c)
        self.flags = Standards(self.c, self.nations.people)
        self.all_bearers = self.flags.instances
        self.court_bearers = self.all_bearers[court_company(self.all_bearers)]
        c = self.c
        self.print_title = c.program(
            vertex_shader=m.QUAD,
            fragment_shader="""#version 330
in vec2 st;out vec4 pixel;uniform sampler2D image,title;uniform float strength;
void main(){vec2 uv=vec2(st.x,1.-st.y);vec3 src=texture(image,uv).rgb;
float a=texture(title,uv).r*strength;pixel=vec4(mix(src,vec3(1.,.949,.844),a),1.);}""",
        )
        self.print_quad = c.vertex_array(
            self.print_title, [(buffer(c, [[-1, -1], [1, -1], [-1, 1], [1, 1]]), "2f", "p")]
        )

    def track(self, n, i):
        a, _, kind, _ = shots[i]
        cy = clock(n)
        ph = cy - clock(a)
        tr = -self.step * ph
        return camera(n, kind, tr), ph, tr, cy

    def gather(self, cam, ph, tr, cy):
        vp = cam.proj() @ cam.view()
        c = self.c
        c.enable(gl.PROGRAM_POINT_SIZE)
        setu(self.build, vp=vp, eye=cam.pos, t=self.n / 60)
        self.city.render(gl.POINTS)
        self.nations.draw(self, cam, ph, tr, cy)
        if self.n < 9118:
            return []
        groups = []
        for key, rows, skip in self.royal_rows(cam, ph, tr, cy):
            if key == "pilgrim":
                continue
            group = rows[np.abs(rows[:, 0]) < 4.0]
            if len(group):
                groups.append((key, group, skip))
        return groups

    def draw_frame(self, n, i):
        self.n = n
        kind = shots[i][2]
        self.flags.instances = self.court_bearers if kind == "court" else self.all_bearers
        if kind == "original":
            self.copy()
            return
        if kind == "entrance":
            self.out.use()
            self.c.disable(gl.BLEND)
            self.base.use(0)
            self.letters.use(1)
            setu(self.print_title, image=0, title=1, strength=ease((n - 9020) / 24.0))
            self.print_quad.render(gl.TRIANGLE_STRIP)
            return
        self.scene(n, i)
        cam, _, _, cy = self.track(n, i)
        self.out.use()
        for k, tex in enumerate(
            (
                self.sky.color_attachments[0],
                self.em.color_attachments[0],
                self.ink,
                self.base,
                self.letters,
            )
        ):
            tex.use(k)
        setu(
            self.finish,
            inverseVP=np.linalg.inv(cam.proj() @ cam.view()),
            eye=cam.pos,
            beatPhase=cy * 2,
            reprise=0.0,
            sky=0,
            em=1,
            ink=2,
            source=3,
            letters=4,
            time=n / 60,
            corner=float(120.78 < n / 60 < 130.97),
            royal=float(kind == "court"),
        )
        self.q.render(gl.TRIANGLE_STRIP)

    def shoot(self, j, proof=False):
        lo, hi = handles[j]
        cuts = sorted({lo, hi} | {n for a, b, *_ in shots for n in (a, b) if lo < n < hi})
        if not proof:
            enc = writer()
            tmp = work / f"flight-{j}.tmp.mp4"
            tmp.unlink(missing_ok=True)
            require_success(enc.startFilm(bytes(tmp), *m.dims), "startFilm")
        for a, b in zip(cuts, cuts[1:]):
            i = next((i for i, (start, end, *_) in enumerate(shots) if start <= a < end), None)
            src = base
            offset = 0
            if i is not None and shots[i][3] is not None:
                src = handoff
                offset = shots[i][3] - shots[i][0]
            if proof and i is None:
                continue
            frames = sorted({a + 2, (a + b) // 2, b - 2}) if proof else range(a, b)
            if not proof:
                pipe = m.reader(src, a + offset, b - a, "rgb24")
            for n in frames:
                if proof:
                    pipe = m.reader(src, n + offset, 1, "rgb24")
                raw = pipe.stdout.read(1920 * 1080 * 3)
                assert len(raw) == 1920 * 1080 * 3
                self.base.write(raw)
                if i is None:
                    self.copy()
                else:
                    self.draw_frame(n, i)
                if proof:
                    img = Image.frombytes("RGB", m.dims, self.out.read(components=3)).transpose(
                        Image.Transpose.FLIP_TOP_BOTTOM
                    )
                    img.thumbnail((880, 495))
                    img.save(work / f"frame-{n}.jpg", quality=92)
                    require_success(pipe.wait(), "Frame reader")
                else:
                    require_success(enc.submitFilmFrame(self.out.glo), "submitFilmFrame")
                    if n % 240 == 0:
                        print("frame", n, flush=True)
            if not proof:
                require_success(pipe.wait(), "Frame reader")
        if not proof:
            require_success(enc.endFilm(), "endFilm")
            tmp.replace(work / f"flight-{j}.mp4")


if __name__ == "__main__":
    if sys.argv[1] == "finish":
        from flight_delivery import finish_edit

        finish_edit(
            int(sys.argv[2]),
            edition=edition,
            master=base,
            phone=m.folder / "Song 11 - The Golden Way - Phone.mp4",
            windows=handles,
            takes=work,
            preview_start=116,
            preview_length=46,
            preview_title="Procession Preview",
        )
    else:
        film = Honor()
        for j in map(int, [v for v in sys.argv[1:] if v.isdigit()]):
            film.shoot(j, "--proof" in sys.argv)
