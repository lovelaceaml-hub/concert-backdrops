"""One persistent galaxy, a guide star, and a score-timed return to the opening lens."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

import json
import numpy as np, moderngl as gl
from PIL import Image

here = Path(__file__).resolve().parent
prod = here.parent
sys.path[:0] = [
    str(prod / "FirstLightConstellations"),
    str(prod / "FirstLightJerusalem"),
    str(prod / "FirstLightCrescendo"),
]
import native
from film import matrix, setu, quadvs, work, pool, root, ENV, PULSE as PULSE, PEAKS, FLUX
import spectrum
from contour import thumbnail, trace
from primary import primary
from skyline import metropolis
from p3d import brand
from card import Cards, text_layer

tmp = Path("/private/tmp/s10-home")
pieces = {
    "opening": (717, 1740),
    "statement": (3187, 3387),
    "return": (5241, 5498),
    "climb": (7398, 7941),
    "river": (9090, 9507),
    "home": (11420, 12565),
}


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3.0 - 2.0 * x)


def phase(t, a, b):
    return ease((t - a) / (b - a))


def mix(a, b, u):
    return (1 - u) * a + u * b


def unit(x):
    return x / np.linalg.norm(x)


def vec(*v):
    return np.array(v, float)


config = json.loads(Path("/private/tmp/s10-inside/entrance.json").read_text())
r0 = config["radius"]
phi0 = config["angle"]


def arm(r, branch=0):
    a = phi0 + 2.05 * np.log((r + 0.45) / (r0 + 0.45)) + branch * np.pi / 2
    return np.array([r * np.cos(a), 0 * r, r * np.sin(a)]).T


def arm_basis(r):
    back = unit(arm(r + 0.01) - arm(r - 0.01))
    right = np.cross(vec(0, 1, 0), back)
    return right, back


eye0, target0, fov0, roll0 = config["camera"][38]
target0 = np.array(target0) / 29
eye0 = target0 + unit(np.array(eye0) / 29 - target0) * 35.0
guide = arm(r0) + vec(0, 0.27, 0)
forward = unit(target0 - eye0)
# The front gate meets the inner end of the same spiral arm seen in the opening.
nucleus = vec(0.0, 0.0, 0.0)
gate_direction = arm(3.15)
yaw = np.arctan2(gate_direction[0], gate_direction[2])
rot = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])


def city(p):
    return np.asarray(p) @ rot.T * 0.027


def passage(progress):
    dive = phase(progress, 0.0, 0.21)
    run = phase(progress, 0.15, 0.79)
    r = mix(r0, 3.15, run)
    right, back = arm_basis(r)
    ground = arm(r)
    rider = ground + right * (0.46 - 0.19 * run) + vec(0.0, 1.12 - 0.52 * run, 0.0)
    ahead = arm(max(1.22, r - 2.05)) + vec(0.0, 0.37, 0.0)
    horizon = mix(ahead, city(vec(0, 7, -28)), 0.16 + 0.53 * run)
    eye = mix(eye0, rider, dive)
    aim = mix(target0, horizon, dive)
    roll = mix(roll0, -4.2 * np.sin(run * np.pi), dive)
    fov = mix(fov0, 53.0, dive)
    enter = phase(progress, 0.75, 1.0)
    # Follow the real water through the middle pearl gate (local z=70), then into the city.
    if progress > 0.75:
        q = max(0.0, min(1.0, (progress - 0.75) / 0.25))
        camera = gate_camera(q)
        look = gate_target(q)
        eye = mix(eye, city(camera), phase(q, 0.0, 0.31))
        aim = mix(aim, city(look), phase(q, 0.0, 0.34))
        roll *= 1.0 - enter
        fov = mix(fov, 56.0, enter)
    architecture = phase(progress, 0.747, 0.887)
    beacon = mix(nucleus, city(vec(0, 11, -41)), phase(progress, 0.76, 0.92))
    return eye, aim, fov, roll, beacon, architecture


from scipy.interpolate import PchipInterpolator

gate_camera = PchipInterpolator(
    [0.0, 0.25, 0.54, 0.77, 1.0],
    [[1.8, 13.0, 121.0], [2.5, 7.0, 97.0], [1.5, 5.4, 69.0], [1.0, 5.3, 43.0], [-1.8, 10.0, 18.0]],
)
gate_target = PchipInterpolator(
    [0.0, 0.33, 0.68, 1.0],
    [[0.0, 6.0, 52.0], [3.0, 5.4, 25.0], [-1.0, 5.0, -10.0], [-0.6, 19.0, -46.0]],
)


def progress_for(kind, n):
    if kind == "fringe":
        return mix(0.326, 0.356, phase(n, 3932, 4502))
    if kind == "turn":
        return mix(0.615, 0.63, phase(n, 7941, 8117))
    if kind == "bank":
        return mix(0.448, 0.46, phase(n, 5661, 5917))
    if kind == "route":
        return float(np.interp(n, [0, 52, 780, 895], [0, 0, 1, 1]))
    windows = {
        "opening": (1402, 1739, 0.0, 0.235),
        "statement": (3187, 3387, 0.265, 0.326),
        "return": (5241, 5498, 0.356, 0.448),
        "climb": (7398, 7941, 0.46, 0.615),
        "river": (9090, 9507, 0.63, 0.735),
        "home": (11420, 12565, 0.745, 1.0),
    }
    a, b, start, finish = windows[kind]
    if kind == "home":
        return float(
            PchipInterpolator(
                [11420, 11602, 11845, 12052, 12246, 12440, 12564],
                [0.745, 0.777, 0.83, 0.883, 0.939, 0.995, 1.0],
            )(n)
        )
    return mix(start, finish, phase(n, a, b))


def path(kind, n):
    progress = progress_for(kind, n)
    eye, aim, fov, roll, beacon, citylevel = passage(progress)
    star = beacon.copy()
    vis = 0.0
    awards = 1.0
    wake = -5.0
    level = 1.0
    if kind == "opening" and n < 1402:
        lift = phase(n, 916, 1180)
        dist = 0.51 * (np.linalg.norm(eye0 - guide) / 0.51) ** lift
        eye = guide + unit(eye0 - guide) * dist
        aim = mix(guide, target0, lift)
        roll = roll0 * lift
        star = guide
        vis = 1.25 * (1.0 - 0.91 * lift)
        awards = 0.16
    elif kind == "opening":
        awards = 0.16 + 0.84 * phase(progress, 0.0, 0.2)
    if kind in ("home", "route"):
        finale = phase(progress, 0.874, 1.0)
        wake = -2.0 + 28.0 * finale
        level = 1.0 + 0.65 * finale
    return eye, aim, fov, roll, star, vis, citylevel, awards, wake, level


def varied_view(kind, n, progress, eye, aim, fov, roll):
    # These views occupy different physical stations along the same arm.
    run = phase(progress, 0.15, 0.79)
    radius = mix(r0, 3.15, run)
    right, tangent = arm_basis(radius)
    ground = arm(radius)
    if kind == "bank":
        # Cross the outer bank at eye level. The awards stay in profile and drift
        # past the lens. The nucleus comes back into view as the camera clears them.
        q = (n - 5661) / 256
        sweep = ease(q)
        eye = (
            ground
            + tangent * (2.3 - 3.9 * q)
            + right * (2.7 - 1.05 * sweep)
            + vec(0, 0.69 + 0.35 * q, 0)
        )
        aim = eye + mix(
            -tangent * 0.58 - right * 1.9, unit(nucleus - eye) * 2.1, 0.13 + 0.70 * sweep
        )
        return eye, aim, 60.0 - 5.0 * sweep, -3.0 + 4.0 * sweep
    if kind == "statement":
        q = phase(n, 3187, 3386)
        eye = ground + right * (2.05 - 1.05 * q) + tangent * 0.8 + vec(0, 0.22 + 0.50 * q, 0)
        aim = ground - tangent * (1.7 + q) + right * (-0.8 + 0.28 * q) + vec(0, 0.68, 0)
        return eye, aim, 50.0 + 3.0 * q, -4.0 + 2.0 * q
    if kind == "return":
        q = phase(n, 5241, 5497)
        eye = ground + right * (3.9 - 1.8 * q) + tangent * 1.2 + vec(0, 6.6 - 3.7 * q, 0)
        aim = mix(ground - tangent * 3.1, nucleus, 0.25 + 0.08 * q)
        return eye, aim, 57.0 - 4.0 * q, 9.0 - 3.0 * q
    if kind == "climb":
        q = phase(n, 7398, 7940)
        eye = ground + right * (-1.8 + 1.1 * q) + tangent * 1.7 + vec(0, -1.35 + 7.6 * q, 0)
        aim = mix(ground - tangent * 3.5 + vec(0, 0.42, 0), nucleus, 0.25 + 0.16 * q)
        return eye, aim, 55.0 + 4.0 * q, -8.0 + 19.0 * q
    if kind == "river":
        q = phase(n, 9090, 9506)
        eye = ground + right * (1.0 - 1.8 * q) + vec(0, 2.0 - 0.93 * q, 0)
        aim = mix(ground - tangent * 1.9, nucleus, 0.33 + 0.23 * q) + vec(0, 0.13, 0)
        return eye, aim, 51.0, -6.0 * (1.0 - q)
    if kind == "home":
        q = phase(n, 11420, 12455)
        eye = eye + rot[:, 0] * (0.86 * np.sin(np.pi * q) * (1.0 - q))
        aim = aim + city(vec(-2.0, 0, 0)) * np.sin(np.pi * q)
        return eye, aim, fov, roll - 2.0 * np.sin(np.pi * q)
    return eye, aim, fov, roll


def render():
    color_edition = "--spectrum" in sys.argv
    processional = "--procession" in sys.argv
    import procession

    proof = "--proof" in sys.argv
    W, H = (960, 540) if proof else (1920, 1080)
    c = gl.create_standalone_context(require=330)
    r = native.Recorder()
    quad = c.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes())

    def program(vs, fs):
        return c.program(vertex_shader=vs, fragment_shader=fs)

    def full(fs):
        p = program(quadvs, fs)
        return p, c.vertex_array(p, [(quad, "2f", "p")])

    sky_source = (prod / "FirstLightOverture/aurora.frag").read_text()
    if color_edition:
        sky_source = sky_source.replace(
            "uniform vec3 fw,rt,up;", "uniform vec3 fw,rt,up,bandColor,rimColor;"
        )
        sky_source = sky_source.replace(
            "color=vec4(neb,1.);",
            "color=vec4(neb*.38+bandColor*(.010+.23*band*pow(striae,2.25))+rimColor*(.11*filament*pleats+.27*dot(mist,vec3(.26,.54,.20))),1.);",
        )
    else:
        sky_source = sky_source.replace("color=vec4(neb,1.);", "color=vec4(neb*.53,1.);")
    sky, sq = full(sky_source)
    lens, lq = full((here / "lens.frag").read_text())
    points = program(
        (here / "light.vert").read_text(), (prod / "FirstLightConstellations/star.frag").read_text()
    )

    def cloud(data):
        return c.vertex_array(
            points, [(c.buffer(np.ascontiguousarray(data, "f4").tobytes()), "3f 4f", "pos", "seed")]
        )

    rng = np.random.default_rng(71010)
    gal, _ = primary()
    galaxy = cloud(gal)
    deep = rng.normal(size=(7400, 3))
    deep = deep / np.linalg.norm(deep, axis=1)[:, None] * rng.uniform(120, 200, (len(deep), 1))
    background = cloud(np.c_[deep, rng.random((len(deep), 4))])
    data = metropolis()
    data = procession.city_fan(data) if processional else data
    xyz = city(data[:, :3])
    city_points = np.c_[xyz, data[:, 3:]]
    citymesh = cloud(city_points)
    # Continue the water from the front pearl gate into an existing arm. Both ends
    # are in world coordinates, so the curve and its banks have parallax on the pullback.
    water_start = city(
        vec(1.9 * (1.65 * np.sin(54 * 0.094) + 0.00094 * 60**2 - 0.36), 0.42, 54 * 1.63)
    )
    station, branch = min(
        ((rad, arm_id) for rad in np.linspace(8.0, 11.0, 33) for arm_id in range(4)),
        key=lambda p: np.linalg.norm(arm(*p) - water_start),
    )
    water_end = arm(station, branch)
    tangent = unit(arm(station + 0.01, branch) - arm(station - 0.01, branch))
    local_rng = np.random.default_rng(5488)
    q = local_rng.random((7200, 1))
    start_tangent = unit(city(vec(0.0, 0.0, 1.0)))
    curve = (
        (1.0 - q) ** 3 * water_start
        + 3.0 * (1.0 - q) ** 2 * q * (water_start + start_tangent * 1.65)
        + 3.0 * (1.0 - q) * q * q * (water_end - tangent * 1.2)
        + q**3 * water_end
    )
    curve += local_rng.normal(0.0, 1.0, curve.shape) * np.array([0.12, 0.035, 0.12]) * (0.65 + q)
    river_join = cloud(np.c_[curve, np.full(len(q), 3.0), local_rng.random((len(q), 3))])
    # Preserve the placements of every previously rendered background award.
    base_count = len(data) - 132000 if processional else len(data)
    rng.choice(base_count, base_count // 4, False)
    shapes = [trace(thumbnail(work / (key + ".ref")), int(key[1:]), 1100) for key in pool]
    hero = trace(thumbnail(work / "H19.ref"), 119, 3800)
    galleries = []

    def award(s, center, right, scale, n=None):
        s = s if n is None else s[:n]
        p = s[:, :3]
        back = np.cross(right, [0, 1, 0])
        world = center + scale * (
            p[:, 0, None] * right + p[:, 1, None] * vec(0, 1, 0) + p[:, 2, None] * back
        )
        galleries.append(np.c_[world, s[:, 3:]])

    for j in range(1180):
        rad = rng.uniform(2.0, 19.0)
        branch = j % 4
        if j < 500:
            rad = rng.uniform(8, 16.2)
            branch = 0
        right, back = arm_basis(rad)
        angle = branch * np.pi / 2
        cs = np.cos(angle)
        sn = np.sin(angle)
        right = np.array([right[0] * cs - right[2] * sn, 0.0, right[2] * cs + right[0] * sn])
        offset = rng.choice([-1.0, 1.0]) * rng.uniform(0.56, 1.65)
        ctr = arm(rad, branch) + right * offset + vec(0, rng.uniform(-0.42, 1.18), 0)
        award(
            shapes[(j * 37) % len(shapes)],
            ctr,
            right,
            rng.uniform(0.045, 0.21),
            400 if j < 500 else 170,
        )
    right, back = arm_basis(13.8)
    award(hero, arm(13.2) + vec(0, 0.77, 0), arm_basis(13.2)[0], 0.30)
    # A short processional avenue connects the same award world to the front gate.
    for j in range(96):
        side = (-1.0) ** j
        z = 75.0 + (j // 2) * 1.65
        center = city(vec(side * (14.0 + 0.11 * (z - 75.0)), 1.8 + 1.5 * (j % 3), z))
        award(shapes[(j * 29) % len(shapes)], center, rot[:, 0], 0.14 + (0.04 * (j % 3)), 650)
    gallery = cloud(np.concatenate(galleries))
    foreground = cloud(np.concatenate([galleries[j] for j in range(0, 1180, 11)]))
    landmark = cloud(galleries[1180])
    # Make the featured award landmark visible in both statements without nearby stars obscuring it.
    tex = c.texture((W, H), 3, dtype="f2")
    tex.repeat_x = tex.repeat_y = False
    tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
    scene = c.framebuffer([tex])
    out = c.framebuffer([c.texture((W, H), 3)])
    cards = Cards(c, W, H, brand, root)
    captions = [
        (12.1, 17.35, "BUSAN, REPUBLIC OF KOREA  /  1964", "The Church of God begins in Korea."),
        (20.0, 25.8, "1997  /  WORLD MISSION", "Three churches open overseas."),
        (53.35, 57.7, "UNITED KINGDOM", "Volunteers help clean the streets of Manchester."),
        (89.0, 93.98, "UNITED STATES", "Members give blood and help families after disasters."),
    ]
    if processional:
        captions = procession.OPENING + captions[2:]
        procession.signature_assets(cards, c, root, text_layer)
    for j, (_, _, small, large) in enumerate(captions):
        for k, (s, font, size, col, spacing) in enumerate(
            [
                (small, "jost-latin-500-normal.ttf", 28, (249, 217, 159), 3),
                (large, "cormorant-garamond-latin-600-normal.ttf", 48, (255, 249, 232), 0),
            ]
        ):
            im = text_layer(s, root / "tools/mgl/type" / font, size, col, spacing)
            tx = c.texture(im.size, 4, im.tobytes())
            tx.build_mipmaps()
            cards.g[j, k] = (tx, im.width / im.height)
    if cards.radiant:
        import radiant_titles

        radiant_titles.story_assets(cards, root, captions, "world")
    # The recorder wraps these GPU handles. Keep their owners alive through playback.
    _gpu_owners = [
        points,
        sky,
        sq,
        lens,
        lq,
        scene,
        out,
        tex,
        galaxy,
        background,
        citymesh,
        gallery,
        landmark,
        foreground,
        river_join,
        cards.g,
        cards.p,
        cards.q,
    ]
    if not proof:
        points, sky, lens = [native.Program(x, r) for x in (points, sky, lens)]
        sq, lq, galaxy, background, citymesh, gallery, landmark, foreground, river_join = [
            native.Draw(x, r)
            for x in (
                sq,
                lq,
                galaxy,
                background,
                citymesh,
                gallery,
                landmark,
                foreground,
                river_join,
            )
        ]
        scene, out = native.Target(scene, r), native.Target(out, r)
        tex = native.Tex(tex, r)
        cards.C = r
        cards.g = {k: (native.Tex(v, r), aspect) for k, (v, aspect) in cards.g.items()}
        cards.p = native.Program(cards.p, r)
        cards.q = native.Draw(cards.q, r)
    backend = c if proof else r
    lib = native_library()

    extra = [("bank", (5661, 5918))] if color_edition else []
    if cards.radiant:
        extra.extend([("fringe", (3932, 4503)), ("turn", (7941, 8118))])
    for kind, (a, b) in [("route", (0, 896)), *pieces.items(), *extra]:
        if cards.radiant and kind not in (
            "opening",
            "fringe",
            "turn",
            "statement",
            "return",
            "climb",
            "bank",
        ):
            continue
        if processional and not cards.radiant and kind not in ("opening", "home"):
            continue
        if "--bank" in sys.argv and kind != "bank":
            continue
        if "--home" in sys.argv and kind != "home":
            continue
        if color_edition and kind == "route":
            continue
        dest = (tmp / "spectrum" if color_edition else tmp) / ("inward-" + kind + ".mp4")
        if processional:
            dest = procession.WORK / dest.name
        if dest.exists() and not proof:
            continue
        r.buf.clear()
        tests = {
            "route": [29, 230, 420, 660, 765, 875],
            "opening": [795, 915, 1020, 1200, 1475, 1630, 1710],
            "home": [11460, 11943, 12390, 12500],
        }
        for n in tests.get(kind, [a + 12, (a + b) // 2, b - 9]) if proof else range(a, b):
            eye, aim, fov, roll, star, vis, citylevel, awardlevel, wake, level = path(kind, n)
            progress = progress_for(kind, n)
            if color_edition:
                eye, aim, fov, roll = varied_view(kind, n, progress, eye, aim, fov, roll)
                body, edge = spectrum.palette(n / 60)
                if processional and kind == "home":
                    level *= 1.0 + 0.65 * phase(progress, 0.79, 0.986)
                    setu(lens, glory=float(phase(progress, 0.8, 0.996)))
                # Strong attacks send a bounded light front down the disk. Camera position is independent.
                recent = PEAKS[(PEAKS <= n) & (PEAKS > n - 105)]
                strong = (
                    recent[FLUX[recent] > 0.75 * np.percentile(FLUX[PEAKS], 80)]
                    if len(recent)
                    else recent
                )
                age = (n - strong[-1]) / 60 if len(strong) else 3.0
                setu(
                    points,
                    bandColor=body,
                    rimColor=edge,
                    coloring=1.0,
                    waveAge=float(age),
                    energy=float(ENV[n]),
                )
                setu(sky, bandColor=body, rimColor=edge)
            fw, rt, up, ln, vp = matrix(eye, aim, fov, roll)
            t = n / 60 if kind != "route" else 180.0 + n / 60
            scene.use()
            backend.disable(gl.BLEND | gl.DEPTH_TEST)
            setu(
                sky,
                fw=fw,
                rt=rt,
                up=up,
                lens=ln,
                seconds=t,
                power=0.43,
                breath=0.16,
                wind=0.25,
                rise=0.09,
                pulse=0.0,
                finale=0.0,
                earth=0,
            )
            sq.render(gl.TRIANGLE_STRIP)
            backend.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
            backend.blend_func = (gl.ONE, gl.ONE)
            setu(
                points,
                vp=vp,
                t=t,
                px=W / 1920,
                eye=eye,
                level=level,
                wake=wake,
                visible=1.0,
                cityLight=0.0,
            )
            galaxy_gain = mix(1.0, 0.16, phase(progress, 0.70, 0.95))
            if color_edition and 0.21 < progress < 0.75:
                galaxy_gain *= 0.53
            surrounding = (
                awardlevel
                * (0.75 + 0.38 * phase(progress, 0.20, 0.48))
                * (1.0 - 0.95 * phase(progress, 0.744, 0.895))
            )
            for obj, group, opacity in [
                (background, 1, 0.68),
                (galaxy, 0, galaxy_gain),
                (gallery, 2, surrounding),
                (citymesh, 3, citylevel * 0.94),
                (river_join, 3, citylevel * 0.66),
            ]:
                if opacity > 0.002:
                    setu(points, group=float(group), visible=float(opacity))
                    obj.render(gl.POINTS)
            backend.disable(gl.BLEND)
            tex.build_mipmaps()
            out.use()
            tex.use(0)
            clip = vp @ np.r_[star, 1.0]
            xy = clip[:2] / max(0.01, clip[3]) * 0.5 + 0.5
            origin = mix(nucleus, city(vec(0, 11, -41)), phase(progress, 0.76, 0.92))
            nucleus_clip = vp @ np.r_[origin, 1.0]
            source_xy = nucleus_clip[:2] / max(0.01, nucleus_clip[3]) * 0.5 + 0.5
            skylight = (phase(n, 916, 1130) if kind == "opening" else 1.0) * float(
                nucleus_clip[3] > 0.03
            )
            if color_edition:
                setu(lens, exposureControl=1.0)
            setu(
                lens,
                beacon=tuple(source_xy),
                distanceToBeacon=float(np.linalg.norm(eye - origin)),
                atCity=float(citylevel),
                beaconPower=float(skylight),
                hdr=0,
                spark=tuple(xy),
                macro=float(1.0 - phase(n, 916, 1120)) if kind == "opening" else 0.0,
                visibility=float(vis if clip[3] > 0 else 0),
                light=level,
                t=t,
            )
            lq.render(gl.TRIANGLE_STRIP)
            backend.enable(gl.BLEND)
            backend.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
            if kind == "route":
                if proof:
                    Image.frombytes("RGB", (W, H), out.read(components=3)).transpose(
                        Image.Transpose.FLIP_TOP_BOTTOM
                    ).save(tmp / f"route-{n}.jpg")
                else:
                    r.emit(9)
                continue
            cards.show(
                "logo",
                (-0.903, -0.855),
                0.109,
                0.90 * phase(t, 11.96, 12.58) * (1 - phase(t, 201.0, 202.2)),
            )
            if processional:
                procession.signature(cards, t)
            for j, (aa, bb, _, __) in enumerate(captions):
                op = phase(t, aa, aa + 0.45) * (1 - phase(t, bb - 0.45, bb))
                if op > 0:
                    if cards.radiant:
                        radiant_titles.place(cards, ("world", j), 70, 838, op)
                        continue
                    for k, (y, h) in enumerate([(-0.64, 0.038), (-0.73, 0.066)]):
                        if processional and j < 4:
                            h *= 1.48
                        wid = h * cards.g[j, k][1] * 9 / 16
                        cards.show((j, k), (-0.85 + wid / 2, y), wid, op, 1.0, True)
            if proof:
                Image.frombytes("RGB", (W, H), out.read(components=3)).transpose(
                    Image.Transpose.FLIP_TOP_BOTTOM
                ).save(tmp / f"{kind}-{n}.jpg", quality=93)
            else:
                r.emit(9)
        if proof:
            continue
        track = tmp / "world.bin"
        track.write_bytes(r.buf)
        partial = dest.with_suffix(".partial.mp4")
        partial.unlink(missing_ok=True)
        require_success(lib.playShot(bytes(track), bytes(partial), W, H, out.glo), "playShot")
        partial.replace(dest)
        print(kind, b - a, flush=True)


if __name__ == "__main__":
    render()
