"""Moving awards exhibition, community service and Pangyo architecture for Song 10."""

from pathlib import Path
from math import sin, cos, pi
import numpy as np
from PIL import Image
import moderngl as gl
from card import text_layer, smooth
from camera import ENV, PULSE, START, D, distance_at

ROOT = Path(__file__).resolve().parent
# Matches the existing performance accents to a separately staged, moving scene.
SHOTS = {
    22.58: "arrival",
    28.53: "ensemble",
    46.02: "relief",
    53.12: "reliefwide",
    66.52: "uk",
    71.38: "ukout",
    88.80: "kr",
    94.35: "krout",
    103.45: "us",
    107.77: "usout",
    120.65: "facade",
    124.9: "ensemble2",
    138.05: "atlas",
    143.43: "reform",
    153.97: "doors",
    158.45: "temple",
    185.9: "ascend",
    189.43: "glory",
}
AWARDS = {
    "uk": (
        "UNITED KINGDOM   /   2016",
        "The Queen’s Award",
        "for Voluntary Service",
        "UK Zion volunteers",
    ),
    "kr": (
        "REPUBLIC OF KOREA   /   2015",
        "Presidential",
        "Group Citation",
        "Marine protection and disaster relief",
    ),
    "us": (
        "UNITED STATES",
        "President’s Volunteer",
        "Service Award",
        "Blood drives and community service",
    ),
}
BRASS = (0.67, 0.33, 0.105)
GOLD = (1.02, 0.62, 0.21)
STONE = (0.18, 0.19, 0.24)
BLUE = (0.032, 0.065, 0.135)
WINE = (0.21, 0.033, 0.060)


def norm(x):
    x = np.asarray(x)
    return x / max(1.0e-9, np.linalg.norm(x))


def geo():
    faces = []
    cube = []
    for axis in range(3):
        for sign in (-1, 1):
            n = np.eye(3)[axis] * sign
            v = np.eye(3)[(axis + 1) % 3]
            u = np.cross(n, v)
            corners = [
                n * 0.5 + (a * u + b * v) * 0.5 for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]
            cube.extend([np.r_[corners[i], n] for i in [0, 1, 2, 0, 2, 3]])
    for j in range(12):
        for i in range(24):
            for dx, dy in [(0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1)]:
                a = (i + dx) * pi / 12
                b = (j + dy) * pi / 12 - pi / 2
                v = np.array([cos(b) * cos(a), sin(b), cos(b) * sin(a)])
                faces.append(np.r_[v * 0.5, v])
    return [np.array(cube, "f4"), np.array(faces, "f4")]


class Build:
    def __init__(self):
        self.items = [[], []]

    def add(self, k, xyz, size, col, mat=0, rotation=None):
        m = np.eye(3) if rotation is None else rotation
        self.items[k].append(np.r_[np.c_[m @ np.diag(size), xyz].ravel(), col, mat])

    def box(self, xyz, size, col, mat=0):
        self.add(0, xyz, size, col, mat)

    def oval(self, xyz, size, col, mat=0, angle=0):
        c, s = cos(angle), sin(angle)
        self.add(1, xyz, size, col, mat, np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]))

    def strut(self, a, b, w, col, mat=0, thick=None):
        a, b = np.array(a), np.array(b)
        v = norm(b - a)
        l = norm(np.cross(v, [0, 0, 1] if abs(v[2]) < 0.92 else [1, 0, 0]))
        n = np.cross(l, v)
        self.add(
            0, (a + b) / 2, (w, np.linalg.norm(b - a), thick or w), col, mat, np.array([l, v, n]).T
        )

    def frame(self, x, y, z, w, h, metal, mat=1, weight=0.081):
        for s in [-1, 1]:
            self.box((x + s * w / 2, y, z), (weight, h + weight, 0.11), metal, mat)
            self.box((x, y + s * h / 2, z), (w + weight, weight, 0.11), metal, mat)


def exhibit(key):
    g = Build()
    accent = {"uk": WINE, "kr": (0.035, 0.092, 0.17), "us": (0.034, 0.089, 0.112)}[key]
    # Curving wings have fluted stone, slim brass reveals and inlaid enamel panels.
    for side in (-1, 1):
        for j in range(8):
            z = -6.8 + j * 2.8
            x = side * (8.1 + 0.44 * cos(j * 0.8))
            g.box((x, 5.3, z), (0.28, 11.7, 2.78), accent, 3)
            for d in [-0.98, -0.84, 0.86, 1.0]:
                g.box((x - side * 0.17, 5.4, z + d), (0.055, 11.4, 0.028), BRASS, 1)
            g.box((x - side * 0.45, 0.46, z), (0.94, 0.84, 2.72), STONE)
            g.box((x - side * 0.6, 0.91, z), (0.78, 0.08, 2.75), GOLD, 2)
    for i in range(3):
        g.box((0, -0.32 + 0.12 * i, -2.8), (13.4 - i * 0.8, 0.18, 7.2 - 0.6 * i), STONE)
        g.box((0, -0.22 + 0.12 * i, 0.78 - 0.30 * i), (13.4 - 0.8 * i, 0.045, 0.045), BRASS, 1)
    g.box((0, 4.5, -4.24), (13.8, 9.2, 0.4), accent, 3)
    g.frame(0, 4.41, -3.98, 12.9, 8.41, BRASS, weight=0.11)
    g.frame(0, 4.41, -3.90, 12.56, 8.11, GOLD, weight=0.028)
    # An original sculpted relief at the head of each exhibit. The symbols are ornamental.
    for s in [-1, 1]:
        pts = []
        for j in range(22):
            a = (j / 21) * 1.60 + 0.13
            pos = (s * 1.38 * sin(a), 6.01 + 1.17 * (1 - cos(a)), -3.60)
            pts.append(pos)
            if j % 2 == 0:
                g.oval(
                    (pos[0] + s * 0.09, pos[1] + 0.10, -3.54),
                    (0.13, 0.38, 0.085),
                    GOLD,
                    1,
                    -s * (0.55 + a * 0.50),
                )
        for a, b in zip(pts, pts[1:]):
            g.strut(a, b, 0.035, BRASS, 1)
    if key == "us":
        pp = [
            (
                sin(i * pi / 5) * (0.82 if i % 2 == 0 else 0.36),
                7.03 + cos(i * pi / 5) * (0.82 if i % 2 == 0 else 0.36),
                -3.60,
            )
            for i in range(10)
        ]
        for a, b in zip(pp, pp[1:] + pp[:1]):
            g.strut(a, b, 0.085, GOLD, 1)
    elif key == "uk":
        for i in range(5):
            a = i * 2 * pi / 5
            g.oval((0.39 * sin(a), 7.00 + 0.39 * cos(a), -3.6), (0.48, 0.77, 0.25), GOLD, 1, -a)
        g.oval((0, 7.0, -3.41), (0.34, 0.34, 0.18), BRASS, 1)
    else:
        for j in range(3):
            xs = np.linspace(-0.87, 0.87, 24)
            pts = [(x, 6.68 + j * 0.24 + 0.13 * sin(x * 4 + j * 0.37), -3.6) for x in xs]
            for a, b in zip(pts, pts[1:]):
                g.strut(a, b, 0.066, GOLD, 1)
    return g


def exterior():
    g = Build()
    # The solid glazing sits just inside the original fifteen-storey glass facade.
    for x in np.linspace(-4.39, 4.39, 41):
        z = -0.11 - 0.80 * (x / 4.48) ** 2
        g.box((x, 4.30, z - 0.09), (0.222, 8.60, 0.12), (0.028, 0.070, 0.097), 4)
    for s in [-1, 1]:
        g.box((s * 4.43, 4.26, -2.53), (0.095, 8.52, 3.38), (0.083, 0.158, 0.194), 4)
    g.box((0, 4.22, -4.18), (8.83, 8.44, 0.13), STONE)
    for i in range(6):
        g.box(
            (0, -0.34 + i * 0.056, -1.25),
            (17.4 - i * 0.7, 0.12, 11.8 - i * 0.7),
            (0.14 + i * 0.012, 0.15 + i * 0.012, 0.20 + i * 0.012),
        )
        g.box((0, -0.274 + i * 0.056, 4.64 - i * 0.35), (17.4 - i * 0.7, 0.025, 0.025), BRASS, 1)
    for s in [-1, 1]:
        for j in range(9):
            z = 2.6 + j * 2.7
            g.box((s * 7.2, 0.02, z), (0.28, 0.87, 0.28), STONE)
            g.box((s * 7.2, 0.5, z), (0.31, 0.092, 0.31), GOLD, 2)
    return g


def gates():
    g = Build()
    for sign, mat in [(-1, 9), (1, 10)]:
        x = sign * 4.8
        g.box((x, 5.7, 7.0), (9.58, 13.0, 0.32), WINE, mat)
        g.frame(x, 5.6, 7.21, 9.1, 11.8, GOLD, mat, 0.13)
        g.frame(x, 5.6, 7.24, 8.8, 11.5, BRASS, mat, 0.045)
        for j in range(22):
            g.box((x - 4.25 + j * 0.4, 5.62, 7.18), (0.035, 11.1, 0.07), BRASS, mat)
    return g


def relief():
    g = Build()
    # Three packing tables form a continuous line. Paired volunteers reach toward each parcel.
    for j in range(5):
        x = (j - 2) * 3.0
        g.box((x, 0.84, 0), (2.94, 0.14, 1.38), (0.26, 0.18, 0.13))
        for s in [-1, 1]:
            for k in [-1, 1]:
                g.box((x + s * 1.22, 0.26, k * 0.48), (0.10, 1.0, 0.10), STONE)
        g.box((x, 1.14, 0), (0.72, 0.45, 0.56), (0.52, 0.30, 0.14), 12)
        g.box((x, 1.372, 0), (0.13, 0.015, 0.57), (0.92, 0.72, 0.44), 12)
    for s in (-1, 1):
        for j in range(3):
            x = s * (8.9 + j * 0.85)
            for k in range(1 + j % 2):
                g.box((x, -0.03 + k * 0.63, -1.3), (0.83, 0.62, 0.71), (0.41, 0.265, 0.16))
    # A relief depot with steel bays, strip lights, loaded shelves and packing supplies.
    for r in range(8):
        x = (r - 3.5) * 3.35
        g.box((x, 2.1, -5.15), (3.29, 5.1, 0.14), (0.045, 0.074, 0.112))
        for h in (0.0, 1.32, 2.64):
            g.box((x, h, -4.4), (3.25, 0.09, 1.05), STONE)
            for c in range(4):
                k = 0.39 + 0.14 * ((r + c + int(h)) % 3)
                px = x + (c - 1.5) * 0.73
                g.box(
                    (px, h + k / 2 + 0.06, -4.35),
                    (0.69, k, 0.66),
                    (0.26 + 0.04 * (c % 3), 0.17, 0.12),
                )
                g.box((px, h + k / 2 + 0.06, -4.01), (0.11, k, 0.018), (0.67, 0.52, 0.34))
        g.box((x - 1.5, 2.1, -3.82), (0.085, 5.1, 0.16), (0.22, 0.31, 0.38))
        g.strut((x, 4.48, -5.2), (x, 4.48, 5.2), 0.12, STONE)
        g.box((x, 4.39, -1.35), (0.10, 0.05, 2.70), (0.84, 0.76, 0.61), 2)
    return g


class Stage:
    def __init__(self, film, QUAD, repo, matrix_fn, uniform_fn):
        self.matrix_fn = matrix_fn
        self.uniform_fn = uniform_fn
        import song10_new as source

        self.f = film
        C = self.C = film.C
        self.rng = rng = np.random.default_rng(773)
        self.ix = {i: SHOTS[t] for i, (t, _, _) in enumerate(D) if t in SHOTS}
        self.mat = C.program(
            vertex_shader=(ROOT / "materials.vert").read_text(),
            fragment_shader=(ROOT / "materials.frag").read_text(),
        )
        mesh = [C.buffer(v.tobytes()) for v in geo()]

        def batch(build):
            va = []
            for k, items in enumerate(build.items):
                if not items:
                    continue
                p = C.vertex_array(
                    self.mat,
                    [
                        (mesh[k], "3f 3f", "p", "n"),
                        (
                            C.buffer(np.array(items, "f4").tobytes()),
                            "4f 4f 4f 4f /i",
                            "row0",
                            "row1",
                            "row2",
                            "paint",
                        ),
                    ],
                )
                va.append((p, len(items)))
            return va

        self.groups = {k: batch(exhibit(k)) for k in AWARDS}
        self.groups.update(temple=batch(exterior()), gates=batch(gates()), relief=batch(relief()))
        q = C.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes())
        self.hall = C.program(vertex_shader=QUAD, fragment_shader=(ROOT / "hall.frag").read_text())
        self.bg = C.vertex_array(self.hall, [(q, "2f", "p")])
        self.title = C.program(
            vertex_shader="""#version 330
  in vec2 p;uniform vec3 anchor;uniform vec2 size;uniform mat4 vp;out vec2 uv;
  void main(){uv=vec2(p.x*.5+.5,.5-p.y*.5);gl_Position=vp*vec4(anchor+vec3(p*size*.5,0),1);}
  """,
            fragment_shader="""#version 330
  in vec2 uv;uniform sampler2D glyph;out vec4 c;void main(){vec4 q=texture(glyph,uv);c=vec4(q.rgb*1.35,q.a);}
  """,
        )
        self.sheet = C.vertex_array(self.title, [(q, "2f", "p")])
        self.text = {}
        fonts = repo / "tools/mgl/type"
        serif = fonts / "cormorant-garamond-latin-600-normal.ttf"
        sans = fonts / "jost-latin-500-normal.ttf"

        def words(key, txt, font, sz, col, gap=0):
            im = text_layer(txt, font, sz, col, gap)
            tex = C.texture(im.size, 4, im.tobytes())
            tex.build_mipmaps()
            tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
            tex.repeat_x = tex.repeat_y = False
            film.cards.g[key] = (tex, im.width / im.height)
            return tex, im.width / im.height

        for k, lines in AWARDS.items():
            for j, txt in enumerate(lines):
                self.text[k, j] = words(
                    k + str(j),
                    txt,
                    sans if j in (0, 3) else serif,
                    84 if j in (0, 3) else 148,
                    (254, 204, 129) if j == 0 else (255, 245, 221),
                    7 if j == 0 else 0,
                )
        for key, txt, font, gap in [
            ("pTitle", "New Jerusalem Pangyo Temple", serif, 0),
            ("pSub", "WORLD MISSION SOCIETY CHURCH OF GOD", sans, 7),
            ("serve", "Disaster relief", serif, 0),
            ("svSub", "CHURCH OF GOD VOLUNTEERS", sans, 7),
            ("church", "World Mission Society Church of God", serif, 0),
            ("finalSub", "", sans, 0),
        ]:
            if txt:
                words(key, txt, font, 135, (255, 241, 218), gap)
        path = ROOT.parent / "FirstLight" / "swarm.frag"
        self.particles = C.program(
            vertex_shader=(ROOT / "particles.vert").read_text(), fragment_shader=path.read_text()
        )

        def particle(a, b):
            a = np.asarray(a)
            b = np.asarray(b)
            buf = np.column_stack([a, b, rng.random((len(a), 4))]).astype("f4")
            return C.vertex_array(
                self.particles, [(C.buffer(buf.tobytes()), "3f 3f 4f", "source", "dest", "life")]
            )

        coords = np.column_stack(
            [
                rng.uniform(-53, 53, 10500),
                rng.uniform(-0.28, 33, 10500),
                rng.uniform(-58, 28, 10500),
            ]
        )
        self.dust = particle(coords, coords)
        self.swirl = particle(coords[:5600], coords[:5600])
        a = source.original_temple()
        a[:, :3] -= source.TEMPLE
        a[:, 3:6] -= source.TEMPLE
        self.face = C.program(
            vertex_shader=source.FACADE_VERTEX, fragment_shader=source.FACADE_PIXEL
        )
        self.temple = C.vertex_array(
            self.face, [(C.buffer(a.tobytes()), "3f 3f 4f 2f /i", "a", "b", "rgba", "settings")]
        )
        self.nt = len(a)
        # Map points are sampled from the production globe's land mask. Each flies to a facade vertex.
        land = np.array(
            Image.open(repo / "assets/earth/land_4096.png").convert("L").resize((268, 134))
        )
        yy, xx = np.where((land > 90) & (np.arange(134)[:, None] < 120))
        ids = np.arange(len(xx))
        x = (xx[ids] / 268 - 0.5) * 20.0
        y = (0.53 - yy[ids] / 134) * 10.0 + 5.0
        loc = np.column_stack([x, y, 0.32 * np.cos(x * 0.28) - 0.6])
        target = a[rng.integers(0, len(a), len(x)), :3]
        self.map = particle(loc, target)
        # Same singer mesh and concert material as the score's other sequences.
        import s10

        packets = []
        for row in range(3):
            for j in range(11):
                x = (j - 5) * 0.78 + 0.18 * (row % 2)
                z = 3.9 - row * 0.63
                person = s10.singer(rng, 0.72, (j + row) % 3 == 0)
                root = np.tile(
                    [x, 0.02 + row * 0.10, z, rng.uniform(0, 6), 0.66, -0.06 + x * 0.023, 2.0],
                    (len(person), 1),
                )
                packets.append(np.c_[person, root])
        buf = C.buffer(np.vstack(packets).astype("f4").tobytes())
        self.choir = C.vertex_array(
            film.p["people"], [(buf, "4f 4f 4f 3f", "shape", "details", "root", "act")]
        )
        workers = []
        for j in range(5):
            for side in (-1, 1):
                body = s10.Body(rng, 1.05)
                body.head(1.64)
                torso = s10._tube(
                    rng, (0, 0.88, 0), (0, 1.46, 0), 0.159, 0.208, body.n(880), squash=0.70
                )
                stripe = (abs(abs(torso[:, 0]) - 0.103) < 0.028) & (torso[:, 2] > 0.045)
                body.add(torso[~stripe])
                body.add(torso[stripe], kind=1)
                for k in [-1, 1]:
                    body.add(
                        s10._tube(
                            rng,
                            (k * 0.115, 0.13, 0.01),
                            (k * 0.092, 0.94, 0),
                            0.073,
                            0.09,
                            body.n(450),
                            squash=0.86,
                        )
                    )
                    body.add(
                        s10._ell(rng, (k * 0.12, 0.105, 0.056), (0.081, 0.065, 0.146), body.n(130))
                    )
                    body.arm(
                        (k * 0.205, 1.42, 0.0), (k * 0.28, 1.16, 0.21), (k * 0.245, 1.19, 0.48)
                    )
                person = body.done()
                root = np.tile(
                    [
                        (j - 2) * 3.0 + side * 0.28,
                        -0.26,
                        side * 0.95,
                        rng.uniform(0, 6),
                        1.06,
                        pi if side == 1 else 0,
                        0.0,
                    ],
                    (len(person), 1),
                )
                workers.append(np.c_[person, root])
        self.workers = C.vertex_array(
            film.p["people"],
            [
                (
                    C.buffer(np.vstack(workers).astype("f4").tobytes()),
                    "4f 4f 4f 3f",
                    "shape",
                    "details",
                    "root",
                    "act",
                )
            ],
        )

    def frame(self, t):
        view_matrix, setu = self.matrix_fn, self.uniform_fn
        i = int(np.searchsorted(START, t, side="right") - 1)
        if i not in self.ix:
            return None
        mode = self.ix[i]
        f = self.f
        C = self.C
        start, end = START[i : i + 2]
        raw = (t - start) / (end - start)
        u = 0.48 * raw + 0.52 * (distance_at(t) - distance_at(start)) / max(
            0.001, distance_at(end) - distance_at(start)
        )
        blend = lambda a, b: np.array(a) * (1 - u) + np.array(b) * u
        ix = min(round(t * 60), len(ENV) - 1)
        en = float(ENV[ix])
        beat = float(PULSE[ix])
        br = 0.27 + 0.70 * t / 200
        key = mode[:2] if mode[:2] in AWARDS else None
        eye = blend((9, 3.4, 19), (-2, 4.3, 16))
        aim = np.array([0.0, 4.0, -1.5])
        fov = 47
        roll = 0
        form = 0.0
        if key:
            ks = {"uk": -1, "kr": 1, "us": -0.5}[key]
            if mode == key:
                eye = blend((ks * 4.4, 3.0, 11.8), (ks * 0.62, 4.2, 8.8))
                aim = blend((ks * 0.30, 4.6, -3.8), (0, 4.61, -3.8))
                fov = 46 - 4 * u
                roll = ks * 2.5 * (1 - u)
            else:
                eye = blend((ks * 0.62, 4.2, 8.8), (-ks * 3.6, 5.8, 12.3))
                aim = blend((0, 4.61, -3.8), (-ks * 0.16, 4.76, -3.9))
                fov = 42 + 4 * u
                roll = -ks * 2 * u
        elif mode == "arrival":
            eye = blend((-12, 1.5, 13.8), (-5.3, 3.8, 18.0))
            aim = blend((-0.4, 4.1, -1.8), (0, 5.3, -1.3))
            roll = -4.5 * (1 - u)
        elif mode == "ensemble":
            eye = blend((5.2, 2.0, 14.9), (-2.4, 3.4, 17.1))
            aim = blend((0, 2.65, 0.4), (0, 3.55, 0))
            fov = 49
        elif mode == "facade":
            eye = blend((5.2, 6.3, 4.1), (1.4, 8.9, 8.7))
            aim = blend((0.45, 6.85, -0.2), (-0.3, 7.50, -0.2))
            fov = 44
            roll = 4 * (1 - u)
        elif mode == "ensemble2":
            eye = blend((-9.8, 4.7, 14.4), (-3.0, 4.1, 16.5))
            aim = blend((-0.4, 2.2, 1.3), (0, 3.0, 0.2))
            fov = 46
        elif mode.startswith("relief"):
            if mode == "relief":
                eye = blend((8.8, 2.4, 3.35), (2.4, 2.15, 4.7))
                aim = blend((2.0, 1.03, 0), (-1.0, 1.0, 0))
                fov = 49
                roll = 2.0 * (1 - u)
            else:
                eye = blend((-5.6, 2.7, 6.7), (-3.3, 4.35, 10.8))
                aim = blend((-1.7, 0.98, 0), (0, 0.92, 0))
                fov = 53
        elif mode in ("atlas", "reform"):
            if mode == "atlas":
                eye = blend((7.9, 5.6, 16.0), (0.8, 5.7, 17.7))
                aim = blend((1.5, 5.2, 0), (0, 5.2, 0))
                fov = 43
                roll = 4 * (1 - u)
            else:
                eye = blend((0.8, 5.7, 17.7), (-5.4, 4.95, 17.0))
                aim = blend((0, 5.2, 0), (0, 4.6, -0.6))
                fov = 43 + 5 * u
                form = smooth(0.06, 0.90, u)
        elif mode == "doors":
            eye = blend((0.2, 3.5, 23.0), (-0.48, 4.1, 14.3))
            aim = blend((0, 5.0, 1.0), (0, 4.5, -0.5))
            fov = 48 + 3 * u
        elif mode == "temple":
            eye = blend((-8.0, 1.8, 12.0), (-3.3, 6.8, 15.5))
            aim = blend((0, 4.0, 0), (0, 4.8, -1))
            fov = 52
        elif mode == "ascend":
            eye = blend((7.2, 2.5, 9.8), (8.0, 8.6, 13.2))
            aim = blend((0, 4.8, -0.7), (0, 5.8, -0.6))
            fov = 55
            roll = 6 * sin(pi * u)
        elif mode == "glory":
            eye = blend((-7.6, 8.8, 14.0), (0.50, 7.05, 22.0))
            aim = blend((0, 5.5, -0.6), (0, 5.65, -1.35))
            fov = 49
            roll = -3 * (1 - u)
        fw, rt, up, ln, M = view_matrix(eye, aim, fov, roll)
        f.main.use()
        f.main.depth_mask = True
        f.main.clear(0.015, 0.018, 0.04, 1, depth=1)
        C.disable(gl.DEPTH_TEST | gl.BLEND)
        setu(
            self.hall,
            eye=eye,
            fw=fw,
            rt=rt,
            up=up,
            ln=ln,
            t=t,
            room=float(bool(key) or mode.startswith("relief")),
            bright=br,
        )
        self.bg.render(gl.TRIANGLE_STRIP)
        C.enable(gl.PROGRAM_POINT_SIZE | gl.DEPTH_TEST)
        setu(
            self.mat,
            eye=eye,
            vp=M,
            t=t,
            beat=beat,
            bright=br,
            openDoors=smooth(0.015, 0.84, u) if mode == "doors" else 0.0,
            workBeat=t * 0.48,
        )

        def group(k):
            for va, n in self.groups[k]:
                va.render(instances=n)

        def particles(va, kind, count=-1):
            setu(
                self.particles,
                vp=M,
                t=t,
                form=form,
                pix=f.H / 1080.0,
                bright=br,
                beat=beat,
                kind=kind,
            )
            va.render(gl.POINTS, vertices=count)

        architecture = not key and not mode.startswith("relief")
        showTemple = architecture and (mode not in ("atlas", "reform") or form > 0.80)
        if key:
            group(key)
        elif mode.startswith("relief"):
            group("relief")
        elif showTemple:
            group("temple")
            if mode == "doors":
                group("gates")
        C.enable(gl.BLEND)
        C.blend_func = (gl.ONE, gl.ONE)
        f.main.depth_mask = False
        particles(self.dust, 1.0, int(340 + 3100 * (t / 200) ** 1.65) if not key else 550)
        if showTemple:
            setu(
                self.face,
                vp=M,
                eye=eye,
                res=(f.W, f.H),
                mirror=1.0,
                time=t,
                level=0.24 + 0.45 * br,
                pulse=beat * 0.22,
            )
            self.temple.render(gl.TRIANGLES, vertices=6, instances=self.nt)
        if mode.startswith("relief"):
            setu(f.p["people"], vp=M, eye=eye, T=t, energy=en, scalePx=f.H / 1080.0)
            self.workers.render(gl.POINTS)
        if mode in ("atlas", "reform"):
            particles(self.map, 0.0)
        if mode in ("ensemble", "ensemble2", "glory", "ascend", "temple"):
            if mode in ("ensemble", "ensemble2"):
                setu(f.p["people"], vp=M, eye=eye, T=t, energy=en, scalePx=f.H / 1080.0)
                self.choir.render(gl.POINTS)
            particles(self.swirl, 2.0, int(200 + (t / 200) ** 2 * 3800))
        f.main.depth_mask = True
        if key:
            C.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
            for j, (y, w) in enumerate([(5.56, 3.36), (4.57, 6.24), (3.53, 5.54), (2.18, 4.54)]):
                if key == "us" and j == 2:
                    w = 4.18
                if key == "kr" and j == 1:
                    w = 4.59
                tex, aspect = self.text[key, j]
                tex.use(0)
                setu(self.title, vp=M, anchor=(0, y, -3.68), size=(w, w / aspect), glyph=0)
                self.sheet.render(gl.TRIANGLE_STRIP)
        f.hdr.build_mipmaps()
        f.out.use()
        C.disable(gl.BLEND | gl.DEPTH_TEST)
        f.hdr.use(0)
        setu(
            f.p["final"], frameTex=0, T=t, screenH=float(f.H), dawn=br, energy=en, day=0.0, card=0.0
        )
        f.q["final"].render(gl.TRIANGLE_STRIP)
        f.cards.paint(t)
        if mode in ("arrival", "relief", "glory"):
            k, k2, w, w2 = {
                "arrival": ("pTitle", "pSub", 0.80, 0.58),
                "relief": ("serve", "svSub", 0.43, 0.49),
                "glory": ("church", None, 1.03, 0),
            }[mode]
            a = smooth(0.03, 0.15, u) * (1.0 - smooth(0.88, 1.0, u))
            C.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
            f.cards.show(k, (0, -0.695), w, a, 1.0, True)
            if k2:
                f.cards.show(k2, (0, -0.828), w2, a, 1.0, True)
        return f.out.read(components=3, alignment=1)
