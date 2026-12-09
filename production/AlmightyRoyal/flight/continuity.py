"""Photograph the original Song 11 performers and render its animated lyric cues."""

from pathlib import Path
from types import SimpleNamespace
import sys
import numpy as np
import moderngl as gl
import honor
from honor import prior, m, setu, vec, buffer
from pilgrims import singers_on_the_road, Walker
from shot import proc
from p3d import layer as engine

work = Path("/private/tmp/s11-continuity")
work.mkdir(exist_ok=True)
edition = "Crowns of Light"
previous = m.folder / "Almighty God - The March of Nations 1080p60.mp4"
handles = [*honor.handles, (11040, 11400)]
shots = [*honor.shots, (11156, 11350, "reprise", None)]
honor.work, honor.base, honor.handles, honor.shots = work, previous, handles, shots


class Lyrics:
    """Render the song author's Word, its companion lights and its writing comet."""

    def __init__(self, film, cues=None):
        self.light = film.c.framebuffer([film.c.texture(m.dims, 4, dtype="f2")])
        words = m.song.WORDS

        def setup(scene):
            for i, word in enumerate(words):
                selected = (
                    (148 < word.t_in < 186 and word.t_in not in (162.86, 180.7))
                    if cues is None
                    else word.t_in in cues
                )
                if not selected:
                    continue
                word.font = str(Path(__file__).with_name("cormorant-garamond-latin-700-italic.ttf"))
                scene.add(word.name, word, reflect=False)
                if word.masked:
                    scene.add(word.name + " light", word.lights, reflect=False)
                if m.song.PHRASE_LIST[i][3] == "light":
                    scene.add(word.name + " comet", m.song.S_WORDS._writer(word), reflect=False)

        original = engine.S
        engine.S = SimpleNamespace(
            P3D=dict(camera=m.song.CAMERA, world=m.song.P3D["world"], setup=setup, motion_blur=0.0),
            FPS=60,
            ASPECT=16 / 9,
        )
        try:
            self.layer = engine.Layer(SimpleNamespace(ctx=film.c, w=1920, h=1080, f_L=self.light))
        finally:
            engine.S = original
        self.entries = [e for e in self.layer.scene.entries() if e.name.startswith("phrase")]

    def draw(self, n):
        self.light.use()
        self.light.clear()
        t = n / 60 - 0.10
        cam = m.song.CAMERA.state(t)
        world = self.layer.world.state(t)
        uniforms = self.layer._uniforms(t, cam, cam, world)
        uniforms["uShutterDt"] = 0.0
        items = [(e, self.layer._batches(e, t, cam)) for e in self.entries]
        self.layer._draw_sets(items, uniforms, cam, world, 1.0)
        self.light.color_attachments[0].build_mipmaps()


class CrownedWalker:
    def __init__(self, c):
        layer = m.kings_material()
        proto = layer.protos[layer.kind[0]]
        self.body = Walker(c, proto, layer)
        gait = proto.seg["loop"][0].copy()
        gait[:, :, [0, 2]] *= -1
        crown = proc.Crowns(layer, layer)
        local = np.concatenate([crown.C, crown.T, crown.J])
        centres = []
        for pose in gait:
            top = pose[:, 1].max()
            head = pose[pose[:, 1] > top - 0.09].mean(axis=0)
            head[1] = top - 0.07
            centres.append(head)
        self.crown = m.Model(
            c,
            vec(np.array(centres)[:, None, :] + local[None, :, :]),
            [m.normalize(b) for b in layer.sample(150.50)],
            [1.35, 1.28, 1.1],
            weight=4.0,
        )
        self.tint = layer.tint[0]

    def draw(self, film, rows, skip, mirror):
        robes = rows.copy()
        robes[:, 8:11] = self.tint
        robes[:, 11] *= 0.32
        self.body.draw(film, robes, max(1, skip // 2), mirror)
        self.crown.draw(film, rows, max(1, skip // 5), mirror)


def aisle_shader():
    final = prior.FINAL.replace(
        "vec3 road=goldRoad(st);", "vec3 road=goldRoad(st);road=1.-exp(-road*vec3(1.4,1.31,1.28));"
    )
    # Match the filmed rose-edged aisle. Continuous light runs beneath
    # each wheel, with soft eddies and a few distinct flecks catching it.
    road_start = final.index("float width=fwidth")
    road_end = final.index("\n}", road_start)
    final = (
        final[:road_start]
        + """
 float x=abs(p.x);float aa=clamp(fwidth(p.x),.01,1.);
 float edge=4.6+.25*sin(p.z*.23)+.21*cos(p.z*.61+p.x*.28);
 float core=1.-smoothstep(edge-2.1-aa,edge+.8+aa,x);
 float veil=exp(-pow(x/(edge+2.7),2.8));
 float eddy=.56+.14*cos(p.z*.18+p.x*.48+beatPhase*.20)
            +.12*sin(p.z*.73+1.7*sin(p.x*.8+p.z*.2))
            +.10*sin(p.x*1.81+p.z*.39+sin(p.z*.69));
 vec2 uv=p.xz*7.;vec2 cell=floor(uv);
 float seed=fract(sin(dot(cell,vec2(17.17,113.71)))*43758.5);
 vec2 delta=fract(uv)-vec2(.12+.75*seed,.1+.8*fract(seed*27.41));
 float glint=exp(-40.*dot(delta,delta))*pow(seed,4.)*(1.-smoothstep(.4,1.8,length(fwidth(uv))));
 float extent=smoothstep(-146.,-126.,p.z)*(1.-smoothstep(167.,205.,p.z));
 return extent*(veil*vec3(.23,.095,.18)*(.8+eddy)+core*vec3(1.52,1.11,.42)*eddy+core*vec3(1.,.86,.7)*glint);
"""
        + final[road_end:]
    )
    return final


class Film(honor.Honor):
    def __init__(self):
        # The original walking bodies have empty space between their stars.
        # Reuse them at every viewing distance, with one stable cast assignment.
        prior.Flight.__init__(self)
        c = self.c
        layer = singers_on_the_road()
        self.walkers = [Walker(c, p, layer) for p in layer.protos]
        for i, walker in enumerate(self.walkers):
            self.models["nation" + str(i)] = walker
        self.models["king"] = CrownedWalker(c)
        all_people = self.people
        banner = set(map(tuple, self.flags.instances[:, :2]))
        # Keep each bearer and give nearby bodies enough shoulder room to read at speed.
        cells = np.floor(all_people[:, :2] / 1.20).astype("i4")
        first = np.unique(cells, axis=0, return_index=True)[1]
        keep = np.zeros(len(cells), bool)
        keep[first] = True
        keep |= np.array([tuple(p) in banner for p in all_people[:, :2]])
        self.people = all_people[keep]
        keys = np.flatnonzero(keep)
        self.variants = layer.kind[keys % len(layer.kind)]
        # A party carries one robe colour from the source palette. The main
        # aisle retains the source procession's pearl-and-warm-white garments.
        party = (
            np.floor(self.people[:, 0] / 11.0) + 17 * np.floor(self.people[:, 1] / 23.0)
        ).astype(int)
        lights = layer.tint[(party * 71) % layer.n]
        pearl = proc.lin("#fff0dc") * 0.55 + proc.lin("#dce8ff") * 0.45
        self.tints = 0.73 * lights + 0.27 * pearl
        self.tints[party % 3 == 0] = pearl
        self.heart_color = np.array([proc.lin(col) for col in proc.COL9])[party % 9]
        from p3d.brand_hearts import heart_points

        heart = heart_points(26)
        points = vec(
            np.c_[0.22 * heart[:, 0], 1.22 + 0.22 * heart[:, 1], np.full(len(heart), -0.15)]
        )
        self.heart = m.Model(c, points[None], self.batch, [1.2, 1.35, 1.7])
        self.models["nation-heart"] = self.heart
        self.all_bearers = self.flags.instances
        self.court_bearers = self.all_bearers[honor.court_company(self.all_bearers)]
        self.lyrics = Lyrics(self)
        self.clean = c.framebuffer([c.texture(m.dims, 4)])
        quad = buffer(c, [[-1, -1], [1, -1], [-1, 1], [1, 1]])
        self.finish = c.program(vertex_shader=m.QUAD, fragment_shader=aisle_shader())
        self.q = c.vertex_array(self.finish, [(quad, "2f", "p")])
        self.title = c.program(
            vertex_shader=m.QUAD,
            fragment_shader="""#version 330
in vec2 st;uniform sampler2D plate,light;out vec4 pix;
void main(){
 vec3 bg=texture(plate,st).rgb;
 vec3 l=texture(light,st).rgb;
 vec3 g=textureLod(light,st,2.).rgb*.25+textureLod(light,st,4.).rgb*.21+textureLod(light,st,6.).rgb*.10;
 vec3 ink=1.-exp(-1.85*(l+g));
 pix=vec4(bg+(1.-bg)*ink,1.);
}""",
        )
        self.title_quad = c.vertex_array(self.title, [(quad, "2f", "p")])

    def track(self, n, i):
        kind = shots[i][2]
        if kind == "reprise":
            cam, ph, tr, cy = m.Film.track(self, n, 3)
        else:
            cam, ph, tr, cy = super().track(n, i)
        if kind in ("court", "reprise"):
            cam.target[1] += 0.14 * np.linalg.norm(cam.target - cam.pos)
        return cam, ph, tr, cy

    def gather(self, cam, ph, tr, cy):
        c = self.c
        c.enable(gl.PROGRAM_POINT_SIZE)
        setu(self.build, vp=cam.proj() @ cam.view(), eye=cam.pos, t=self.n / 60)
        self.city.render(gl.POINTS)
        p = self.people
        pos = vec(np.c_[p[:, 0] + tr * p[:, 2], np.zeros(len(p)), p[:, 1] + tr])
        xy, z = cam.project(pos + [0, 1.0, 0])
        d = np.linalg.norm(pos - cam.pos, axis=1)
        keep = (z > 2.2) & (d < 490) & np.all((xy > -0.13) & (xy < 1.13), axis=1)
        royal = self.n >= 9118
        if royal:
            keep &= honor.court_company(p) & (d > 11.0)
        ix = np.flatnonzero(keep)
        rows = vec(
            np.c_[
                pos[ix],
                p[ix, 4],
                cy + p[ix, 3],
                np.zeros(len(ix)),
                np.arctan(p[ix, 2]),
                p[ix, 3],
                self.tints[ix],
                np.ones(len(ix)),
            ]
        )
        self.depth.draw(self, cam, rows)
        groups = []
        for lo, hi, skip in [
            (0, 28, 1),
            (28, 56, 3),
            (56, 108, 9),
            (108, 200, 22),
            (200, 330, 49),
            (330, 495, 80),
        ]:
            band = (d[ix] >= lo) & (d[ix] < hi)
            for j in range(len(self.walkers)):
                group = rows[band & (self.variants[ix] == j)]
                if len(group):
                    groups.append(("nation" + str(j), group, skip))
        if self.n >= 8495:
            lit = (d[ix] < 145) & (p[ix, 8] > 0.61)
            hearts = rows[lit].copy()
            hearts[:, 8:11] = 0.30 + 1.3 * self.heart_color[ix[lit]]
            hearts[:, 11] *= 1.2 + 0.40 * np.sin(cy * 5.0 + hearts[:, 4])
            if len(hearts):
                groups.append(("nation-heart", hearts, 1))
        if royal:
            for key, royals, skip in self.royal_rows(cam, ph, tr, cy):
                if key == "pilgrim":
                    continue
                royals = royals[np.abs(royals[:, 0]) < 4.0]
                if len(royals):
                    groups.append((key, royals, skip))
        return groups

    def draw_frame(self, n, i):
        self.n = n
        kind = shots[i][2]
        if kind == "original":
            self.copy()
            return
        self.flags.instances = (
            self.court_bearers if kind in ("court", "reprise") else self.all_bearers
        )
        if kind == "entrance":
            self.copy()
        else:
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
                royal=0.0,
            )
            self.q.render(gl.TRIANGLE_STRIP)
        if kind in ("court", "entrance", "reprise"):
            self.c.copy_framebuffer(self.clean, self.out)
            self.lyrics.draw(n)
            self.out.use()
            self.c.disable(gl.BLEND)
            self.clean.color_attachments[0].use(0)
            self.lyrics.light.color_attachments[0].use(1)
            setu(self.title, plate=0, light=1)
            self.title_quad.render(gl.TRIANGLE_STRIP)


if __name__ == "__main__":
    if sys.argv[1] == "finish":
        from flight_delivery import finish_edit

        finish_edit(
            int(sys.argv[2]),
            edition=edition,
            master=previous,
            phone=m.folder / "Song 11 - The March of Nations - Phone.mp4",
            windows=handles,
            takes=work,
            preview_start=116,
            preview_length=46,
            preview_title="Procession Preview",
        )
    else:
        film = Film()
        for j in [int(v) for v in sys.argv[1:] if v.isdigit()]:
            film.shoot(j, "--proof" in sys.argv)
