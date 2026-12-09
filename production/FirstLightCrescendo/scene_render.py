"""First Light, from one light in Busan to the light of New Jerusalem."""

from pathlib import Path
import sys
import numpy as np, moderngl as gl
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import require_success

here = Path(__file__).resolve().parent
parent = here.parent / "FirstLightJerusalem"
sys.path.append(str(parent))
from architecture import meshes, unit
from terrace import foundation, canopy, disk
from skyline import metropolis
from primary import primary
from city_of_stars import river

here = Path(__file__).resolve().parent
sys.path[:0] = [
    str(here.parent / "FirstLightSpiral"),
    str(here.parent / "FirstLightOverture"),
    str(here.parent / "FirstLight"),
]
import ensemble as cast
import performance as music
import score_light, performers
from card import Cards, text_layer
from p3d import brand
from p3d.api import CameraState

c = cast.ctx
w = Path("/private/tmp/s10-crescendo")
w.mkdir(exist_ok=True)
W, H = 1920, 1080
if "--proof" in sys.argv:
    W, H = 960, 540


def setu(p, **kw):
    for k, v in kw.items():
        if k not in p:
            continue
        if isinstance(v, np.ndarray) and v.ndim == 2:
            p[k].write(np.ascontiguousarray(v.T, "f4"))
        else:
            p[k].value = tuple(v) if isinstance(v, np.ndarray) else v


def v(x):
    return np.asarray(x, dtype=float)


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def mix(a, b, k):
    return v(a) * (1 - k) + v(b) * k


def read(n):
    return ((here / n) if (here / n).exists() else (parent / n)).read_text()


quad = c.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes())
qvs = "#version 330\nin vec2 p;out vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0,1);}"


def full(fs):
    p = c.program(vertex_shader=qvs, fragment_shader=read(fs))
    return p, c.vertex_array(p, [(quad, "2f", "p")])


sky, skyq = full("sky.frag")
post, pq = full("post.frag")
earth, eq = full("earth.frag")
scene = c.texture((W, H), 4, dtype="f2")
scene.repeat_x = scene.repeat_y = False
scene.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
stagebuf = c.framebuffer([scene], c.depth_renderbuffer((W, H)))
out = c.framebuffer([c.texture((W, H), 3)])
back = c.texture((W // 2, H // 2), 3, dtype="f2")
skybuf = c.framebuffer([back])
blit = c.program(
    vertex_shader=qvs,
    fragment_shader="#version 330\nuniform sampler2D tex;in vec2 uv;out vec4 c;void main(){c=texture(tex,uv);}",
)
blq = c.vertex_array(blit, [(quad, "2f", "p")])
p = c.program(vertex_shader=read("surface.vert"), fragment_shader=read("surface.frag"))
depthPr = c.program(vertex_shader=read("depth.vert"), fragment_shader="#version 330\nvoid main(){}")
prim = meshes()
prim["disc"] = disk()
buffers = {k: c.buffer(a.tobytes()) for k, a in prim.items()}


def build(g):
    draws = []
    for k, objs in g.parts.items():
        inst = c.buffer(np.asarray(objs, "f4").tobytes())
        vao = c.vertex_array(
            p,
            [
                (buffers[k], "3f 3f", "p", "normal"),
                (inst, "4f 4f 4f 3f f/i", "r0", "r1", "r2", "tint", "material"),
            ],
        )
        shadowvao = c.vertex_array(
            depthPr, [(buffers[k], "3f 12x", "p"), (inst, "4f 4f 4f 16x/i", "r0", "r1", "r2")]
        )
        draws.append((vao, shadowvao, len(objs)))
    return draws


def stage_for(fraction):
    ranks = performers.ranks["orchestra"][1]
    shell = foundation()
    for j, pt in enumerate(cast.stage.ORCH_P):
        if ranks[j] >= fraction:
            continue
        x, h, z = pt - cast.stage._P(0, 0, 0)
        if h > 0.1:
            shell.put("tower", [x, h * 0.5, z], [2.35, h, 2.32], (0.08, 0.075, 0.17), 10)
    for j, pt in enumerate(cast.stage.ORCH_P):
        if ranks[j] >= fraction:
            continue
        x, y, z = pt - cast.stage._P(0, 0, 0)
        sg = int(cast.stage.ORCH_SEC[j])
        shell.put("round", [x, y + 0.012, z], [1.10, 0.018, 0.84], (0.073, 0.034, 0.021), 9)
        if sg <= 3:
            shell.box([x, y + 0.45, z - 0.06], [0.59, 0.12, 0.55], (0.071, 0.097, 0.13), 1)
            shell.box([x, y + 0.82, z - 0.29], [0.56, 0.42, 0.09], (0.094, 0.118, 0.14), 1)
            for dx in [-0.22, 0.22]:
                for dz in [-0.21, 0.21]:
                    shell.rod(
                        [x + dx, y + 0.025, z + dz],
                        [x + dx * 0.88, y + 0.47, z + dz * 0.92],
                        0.058,
                        (0.42, 0.30, 0.20),
                        2,
                    )
    shell.put("tower", [0, 0.125, 25.5], [2.25, 0.25, 1.71], (0.10, 0.09, 0.19), 10)
    return build(shell)


chambers = {f: stage_for(f) for f, _ in set(performers.sections.values())}


def shadows(objects, eye, target, extent):
    cam = CameraState(np.array(eye), np.array(target))
    ortho = np.diag([1 / extent, 1 / extent, -2 / 150.0, 1.0])
    ortho[2, 3] = -1.0
    m = ortho @ cam.view()
    d = c.depth_texture((2048, 2048))
    d.compare_func = "<="
    d.repeat_x = d.repeat_y = False
    d.filter = (gl.LINEAR, gl.LINEAR)
    fb = c.framebuffer(depth_attachment=d)
    fb.use()
    fb.clear(depth=1)
    c.enable(gl.DEPTH_TEST)
    setu(depthPr, lamp=m)
    for _, vao, k in objects:
        vao.render(instances=k)
    return d, m


hallShadow = shadows(chambers[1.0], [-30, 49, 30], [0, 1, 10], 30.0)

maps = []
for f in ("day_8192.jpg", "night_4096.jpg"):
    im = Image.open(cast.root / "assets/earth" / f).convert("RGB")
    im.thumbnail((4096, 2048))
    tx = c.texture(im.size, 3, im.tobytes())
    tx.build_mipmaps()
    maps.append(tx)
star = c.program(vertex_shader=read("stars.vert"), fragment_shader=read("stars.frag"))
lines = c.program(vertex_shader=read("map.vert"), fragment_shader=read("stars.frag"))


def particles(pr, xyz, seed):
    return c.vertex_array(
        pr, [(c.buffer(np.c_[xyz, seed].astype("f4").tobytes()), "3f 4f", "p", "seed")]
    )


rng = np.random.default_rng(21022)


def scatter(n, r):
    a = rng.normal(size=(n, 3))
    return a / np.linalg.norm(a, axis=1)[:, None] * r


dome = particles(star, scatter(8800, 720), rng.random((8800, 4)))
mainGalaxy = c.program(
    vertex_shader=read("primary.vert"),
    fragment_shader=(here.parent / "FirstLightConstellations/star.frag").read_text(),
)
primary_stars, galaxy_world = primary()
oneGalaxy = c.vertex_array(mainGalaxy, [(c.buffer(primary_stars.tobytes()), "3f 4f", "p", "seed")])
rays = particles(star, scatter(16500, 1), rng.random((16500, 4)))


def loc(lat, lon):
    a, b = np.radians([lat, lon])
    return np.array([np.cos(a) * np.sin(b), np.sin(a), np.cos(a) * np.cos(b)])


origin = loc(35.18, 129.08)
paths = []
pathseed = []
for i, (lat, lon) in enumerate(
    [
        (34.05, -118.24),
        (14.6, 120.98),
        (-12.05, -77.04),
        (-33.87, 151.21),
        (19.43, -99.13),
        (-25.75, 28.18),
        (53.48, -2.24),
        (-23.55, -46.63),
        (40.71, -74.0),
        (28.61, 77.21),
        (48.86, 2.35),
        (-1.29, 36.82),
    ]
):
    tip = loc(lat, lon)
    om = np.arccos(np.dot(origin, tip))
    u = np.linspace(0, 1, 340)
    xyz = (np.sin((1 - u) * om)[:, None] * origin + np.sin(u * om)[:, None] * tip) / np.sin(om)
    r = 7.02 + 0.26 * np.sin(u * np.pi)
    paths.append(xyz * r[:, None])
    pathseed.append(np.c_[u, np.full(len(u), 0.27 + i * 0.034), np.zeros(len(u)), u])
    paths.append(np.array([tip * 7.04]))
    pathseed.append([[1.0, 0.27 + i * 0.034, 1.0, 0]])
paths.append(np.array([origin * 7.045]))
pathseed.append([[0.0, -0.1, 1.0, 0]])
route = particles(lines, np.concatenate(paths), np.concatenate(pathseed))
cityStars = c.program(
    vertex_shader=read("city.vert"),
    fragment_shader=(here.parent / "FirstLightConstellations/star.frag").read_text(),
)
cityDraw = c.vertex_array(
    cityStars, [(c.buffer(metropolis().tobytes()), "3f f 3f", "p", "kind", "seeds")]
)
canopyDraw = c.vertex_array(
    cityStars, [(c.buffer(canopy().tobytes()), "3f f 3f", "p", "kind", "seeds")]
)
cards = Cards(c, W, H, brand, cast.root)
letter, lq = full("inscription.frag")
# Fixed left margin and deliberately short phrases leave the cast and objects visible.
captions = [
    (12.10, 17.40, "BUSAN, REPUBLIC OF KOREA   /   1964", "The Church of God begins in Korea."),
    (17.62, 23.70, "1997   /   WORLD MISSION", "Three churches open overseas."),
    (28.75, 33.60, "2000   /   MESSIAH ORCHESTRA", "The Church founds its orchestra."),
    (53.35, 57.70, "UNITED KINGDOM", "Volunteers help clean the streets of Manchester."),
    (89.0, 93.98, "UNITED STATES", "Members give blood and help families after disasters."),
    (125.02, 129.00, "WORLD MISSION", "Over four million members in 175 countries."),
    (154.18, 158.29, "PERU", "Congress honors relief work, blood drives and community service."),
]
for j, (_, __, small, large) in enumerate(captions):
    for z, (txt, font, sz, color, gap) in enumerate(
        [
            (small, "jost-latin-500-normal.ttf", 44, (246, 213, 155), 6),
            (large, "cormorant-garamond-latin-600-normal.ttf", 94, (255, 249, 232), 0),
        ]
    ):
        im = text_layer(txt, cast.root / "tools/mgl/type" / font, sz, color, gap)
        tx = c.texture(im.size, 4, im.tobytes())
        tx.build_mipmaps()
        cards.g["story", j, z] = (tx, im.width / im.height)


def titles(t):
    c.enable(gl.BLEND)
    c.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
    cards.show("logo", (-0.904, -0.843), 0.11, 0.94)
    for j, (a, b, _, __) in enumerate(captions):
        if not a <= t <= b:
            continue
        alpha = ease((t - a) / 0.35) * ease((b - t) / 0.40)
        for z, (bottom, height, limit, tint) in enumerate(
            [(0.215, 0.035, 0.77, (1.0, 0.86, 0.61)), (0.143, 0.062, 0.83, (1.0, 0.98, 0.94))]
        ):
            if t >= 200.0:
                tint = (0.30, 0.17, 0.10) if z == 0 else (0.15, 0.095, 0.20)
            tx, aspect = cards.g["story", j, z]
            wid = min(limit, height * aspect * 9 / 16)
            height = wid * 16 / 9 / aspect
            tx.use(0)
            setu(letter, glyph=0, rect=(0.074, bottom, wid, height), tint=tint, opacity=alpha)
            lq.render(gl.TRIANGLE_STRIP)


def camera(kind, u, i):
    if kind == "world":
        lat = 34.0 + 7.0 * u
        lon = 129.0 + 75.0 * ease((u - 0.26) / 0.76)
        direction = loc(lat, lon)
        eye = direction * (11.25 + 11.1 * ease(u))
        aim = mix(origin * 5.0, [0, 0, 0], ease(u))
        return eye, aim, 45.0
    if kind == "hall":
        locations = {
            1712: (-15.0, -6.0, 30.5, 3.4),
            3187: (21.0, 4.0, 34.5, 4.3),
            5328: (-17.0, -7.0, 40.0, 6.0),
            5498: (-7.0, 3.0, 40.0, 6.0),
            7494: (13.0, -10.0, 43.0, 7.3),
            9238: (-13.0, 7.0, 60.0, 9.6),
            10802: (12.0, -8.0, 78.0, 13.0),
        }
        a1, a2, r, h = locations[i]
        ang = np.radians(a1 + (a2 - a1) * u)
        return (
            v([r * np.sin(ang), h + 0.85 * np.sin(np.pi * u), 7.0 + r * np.cos(ang)]),
            v([0.0, 2.7 if i < 9238 else 4.5, 9.0]),
            40.0 + (8.0 if i >= 9238 else 0.0),
        )
    if kind == "distant":
        ang = 0.83 - 0.55 * ease(u)
        dist = 157.0 - 18.0 * u
        return (
            v([dist * np.sin(ang), 31.0 - 8.0 * u, dist * np.cos(ang)]),
            v([0.0, 12.0, -26.0]),
            46.0,
        )
    if kind == "gates":
        return (
            mix([15.8, 4.4, 106.0], [-2.6, 7.3, 62.0], ease(u)),
            mix([-0.6, 7.4, 67.0], [0.1, 6.0, 33.0], u),
            55.0,
        )
    if kind == "river":
        z = 22.0 - 29.0 * ease(u)
        return (
            v([1.9 * river(z / 1.63) + 1.15 * np.cos(u * 4.0), 5.0 + 0.6 * u, z]),
            v([1.9 * river((z - 27.0) / 1.63), 3.2 + 2.0 * u, z - 30.0]),
            55.0,
        )
    k = ease(u)
    theta = 0.80 - 2.02 * k
    radius = 82.0 + 77.0 * k
    return (
        v([np.sin(theta) * radius, 11.0 + 50.0 * k, np.cos(theta) * radius - 17]),
        v([0, 10.0 + 2.0 * k, -22]),
        52.0,
    )


scenes = {
    717: ("world", 1433),
    1712: ("hall", 2026),
    3187: ("hall", 3476),
    3932: ("distant", 4283),
    5328: ("hall", 5498),
    5498: ("hall", 5661),
    7494: ("hall", 7750),
    7750: ("gates", 7941),
    9238: ("hall", 9507),
    9507: ("river", 9762),
    10802: ("hall", 10995),
    11420: ("glory", 12525),
}
timings = {
    1712: 26.40,
    3187: 26.30,
    5328: 246.5,
    5498: 249.33,
    7494: 247.85,
    9238: 27.2,
    10802: 248.40,
}
ensemble_lights = None


def draw(n, a, kind, end, count=0, fac=0.0, lead=0):
    t = n / 60
    u = (n - a) / (end - a)
    power0 = {
        "world": 0.045,
        "hall": 0.18 + 0.24 * t / 205,
        "distant": 0.19,
        "gates": 0.39,
        "river": 0.52,
        "rise": 0.81,
        "glory": 0.82 + 1.23 * ease(u),
    }[kind]
    finale = float(ease((u - 0.12) / 0.86)) if kind == "glory" else 0.0
    power = float(power0 + 0.32 * ease(t / 206))
    accent = float(0.68 * music.down[n] + 0.32 * music.shimmer[n])
    eye, aim, fov = camera(kind, u, a)
    bank = (
        {"gates": -8.0, "river": 7.0, "glory": -10.0, "distant": 4.0}.get(kind, 0.0)
        * np.sin(2 * np.pi * u)
        * np.sin(np.pi * u)
    )
    cam = CameraState(eye, aim, fov=fov, roll=bank)
    vp = cam.proj() @ cam.view()
    rt, up, fw = cam.basis()
    lens = np.tan(np.deg2rad(fov * 0.5))
    room = float(kind == "hall")
    center = v([0, 17, -51])
    cue = score_light.cues(n)
    for pr in (sky, star, cityStars, p, earth, mainGalaxy):
        setu(pr, **cue)
    setu(sky, amp=float(music.lift[n] + 0.35 * music.voice[n]))
    skybuf.use()
    c.disable(gl.DEPTH_TEST | gl.BLEND)
    setu(
        sky,
        fw=fw,
        rt=rt,
        up=up,
        lens=lens,
        originDir=unit(center - eye),
        time=t,
        power=power if room or kind == "world" else power * 0.79,
        finale=finale,
        room=room,
    )
    skyq.render(gl.TRIANGLE_STRIP)
    stagebuf.use()
    stagebuf.depth_mask = True
    stagebuf.clear(0, 0, 0, 1, depth=1)
    back.use(0)
    blit["tex"] = 0
    blq.render(gl.TRIANGLE_STRIP)
    c.enable(gl.PROGRAM_POINT_SIZE | gl.BLEND)
    c.blend_func = (gl.ONE, gl.ONE)
    stagebuf.depth_mask = False
    setu(
        star,
        vp=vp,
        eye=eye,
        time=t,
        power=power,
        finale=finale,
        pixels=float(H),
        accent=accent,
        kind=0.0,
        vis=0.86,
    )
    dome.render(gl.POINTS)
    setu(
        mainGalaxy,
        vp=vp,
        world=galaxy_world,
        seconds=t,
        pixels=float(H),
        accent=accent,
        air=float(music.shimmer[n]),
        opacity=0.72 + 0.52 * cue["crescendo"] + 0.68 * finale,
        starScale=0.88,
        sizeUnit=29.0,
        wide=0.13,
    )
    oneGalaxy.render(gl.POINTS)
    c.disable(gl.BLEND)
    stagebuf.depth_mask = True
    if kind == "world":
        maps[0].use(0)
        maps[1].use(1)
        setu(earth, daymap=0, nightmap=1, eye=eye, fw=fw, rt=rt, up=up, lens=lens, growth=u, time=t)
        eq.render(gl.TRIANGLE_STRIP)
        c.enable(gl.BLEND)
        c.blend_func = (gl.ONE, gl.ONE)
        setu(lines, vp=vp, eye=eye, time=t, growth=u)
        route.render(gl.POINTS)
    elif room:
        c.enable(gl.DEPTH_TEST)
        setu(p, vp=vp, eye=eye, time=t, power=power, accent=accent, room=room)
        depth, lamp = hallShadow
        depth.use(3)
        setu(p, shadows=3, lamp=lamp)
        placements = performers.stage_matrices(a)
        for m in placements:
            setu(p, vp=vp @ m)
            for vao, _, num in chambers[performers.sections[a][0]]:
                vao.render(instances=num)
        stagebuf.depth_mask = False
        c.enable(gl.BLEND)
        c.blend_func = (gl.ONE, gl.ONE)
        translate = np.eye(4)
        translate[:3, 3] = -performers.origin
        for i, m in enumerate(placements):
            setu(
                players,
                vp=vp @ m @ translate,
                fraction=fac,
                scale=float(np.linalg.norm(m[:3, 0])),
                height=float(H),
            )
            players_draw.render(gl.POINTS, vertices=count if i == 0 else count - lead)
        if ensemble_lights:
            ensemble_lights(n, a, vp, placements)
        setu(
            cityStars,
            vp=vp,
            eye=eye,
            time=t,
            power=power,
            accent=accent,
            gather=1.0,
            finale=0.0,
            terrace=1.0,
            pixels=float(H),
        )
        canopyDraw.render(gl.POINTS)
        if a == 10802 and not cards.radiant:
            bg = np.diag([1.7, 1.7, 1.7, 1.0])
            bg[:3, 3] = [0.0, -3.0, -165.0]
            setu(cityStars, vp=vp @ bg, eye=(np.linalg.inv(bg) @ np.r_[eye, 1])[:3], terrace=0.0)
            cityDraw.render(gl.POINTS)
    else:
        c.disable(gl.DEPTH_TEST)
        stagebuf.depth_mask = False
        c.enable(gl.BLEND)
        c.blend_func = (gl.ONE, gl.ONE)
        assembly = (
            0.22 + 0.78 * ease(u / 0.76)
            if kind == "distant"
            else (0.60 + 0.4 * ease(u / 0.55) if kind == "gates" else 1.0)
        )
        setu(
            cityStars,
            vp=vp,
            eye=eye,
            time=t,
            power=power,
            accent=accent,
            gather=assembly,
            terrace=0.0,
            finale=finale,
            pixels=float(H),
        )
        cityDraw.render(gl.POINTS)
        if finale > 0.01:
            setu(star, kind=3.0, vis=0.92)
            rays.render(gl.POINTS)
    stagebuf.depth_mask = True
    c.disable(gl.DEPTH_TEST | gl.BLEND)
    scene.build_mipmaps()
    out.use()
    scene.use(0)
    setu(
        post,
        hdr=0,
        power=power,
        finale=finale,
        room=room,
        caption=0.0
        if cards.radiant
        else float(any(a - 0.1 < t < b + 0.1 for a, b, _, __ in captions)),
    )
    pq.render(gl.TRIANGLE_STRIP)
    titles(t)


def setup_performers():
    program = c.program(vertex_shader=read("performers.vert"), fragment_shader=cast.fs)
    vao = c.vertex_array(
        program,
        [
            (cast.buf, "3f 3f f", "p", "light", "size"),
            (cast.buf2, "3f 3f f", "nextP", "nextLight", "nextSize"),
        ],
    )
    return program, vao


players, players_draw = setup_performers()


def render():
    proof = "--proof" in sys.argv
    from PIL import ImageDraw

    board = Image.new("RGB", (1200, ((len(scenes) + 5) // 3 + 1) * 241))
    index = 0
    for a, (kind, b) in scenes.items():
        if "--finale" in sys.argv and kind != "glory":
            continue
        if "--city" in sys.argv and kind in ("world", "hall"):
            continue
        if "--ensemble" in sys.argv and kind not in ("world", "hall"):
            continue
        dst = w / (f"scene-{a}.mp4" if kind in ("world", "hall") else f"starlight-{a}.mp4")
        if kind == "glory":
            dst = w / "starlight-finish.mp4"
        if dst.exists() and not proof:
            continue
        if not proof:
            tmp = dst.with_suffix(".partial.mp4")
            tmp.unlink(missing_ok=True)
            require_success(cast.encoder.startFilm(bytes(tmp), W, H), "startFilm")
        right = None
        count = 0
        lead = 0
        ns = [(a + b) // 2] if proof else range(a, b)
        if proof and kind == "glory":
            ns = [a + 25, (a + b) // 2, b - 12]
        for n in ns:
            j = n - a
            if kind == "hall" and (right is None or j % 4 == 0):
                tm = timings[a] + j / 60
                left = right if right is not None else performers.pose(tm, a)
                right = performers.pose(tm + 4 / 60, a)
                count = cast.upload(left, right)
                lead = performers.lead_points(left, right)
            draw(n, a, kind, b, count, (j % 4) / 4, lead)
            if proof:
                im = Image.frombytes("RGB", (W, H), out.read(components=3, alignment=1)).transpose(
                    Image.Transpose.FLIP_TOP_BOTTOM
                )
                im.save(w / f"proof-{a}-{n}.jpg", quality=93)
                x = index % 3 * 400
                y = index // 3 * 241
                board.paste(im.resize((400, 225)), (x, y))
                ImageDraw.Draw(board).text((x + 6, y + 225), f"{n / 60:.2f}  {kind}")
                index += 1
            else:
                require_success(cast.encoder.submitFilmFrame(out.glo), "submitFilmFrame")
        if not proof:
            require_success(cast.encoder.endFilm(), "endFilm")
            tmp.replace(dst)
        print(kind, a, flush=True)
    if proof:
        board.crop((0, 0, 1200, ((index + 2) // 3) * 241)).save(w / "review.jpg", quality=92)


if __name__ == "__main__":
    render()
