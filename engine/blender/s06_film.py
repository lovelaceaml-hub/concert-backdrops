"""Song 6, Heavenly Mother Tells Us to Be Grains: "The Grain That Bows", the film in real 3D (Blender Cycles).

The plan is project-docs/concert-bible/songs/S06-FILM-PLAN.md and every number is in s06-plan.json (read here, not
retyped). Built on the plan's look-development scene (engine/blender/s06_lookdev.py: the instanced wheat valley with
wind, the furrow, the hero ear, the blue hour to golden morning, the sun, the haze and the far ridges) and on the film
pattern of Songs 4 and 7 (engine/blender/s04_film.py on its branch, engine/blender/s07_film.py): one script that is a
pure function of song time, rendered in parts with depth, chosen-light glow, motion blur and nine-colour glitter, then
joined with the concert bookends in one depth-correct picture (engine/songs/s06_grain_bk.py).

The story, with no people or hands (bible 0h): before dawn one ripe ear of wheat bows over a bare furrow and gives up a
single grain to the dark soil (Concession); a sprout rises where it fell and the furrow fills with shoots; the sun
breaks the ridge on the chorus and a wave of light and wind rolls down the valley; a row of ripe heads bows as if
listening (Respect); tall stalks lean in to shelter a late seedling and give it their light (Consideration); the field
pours its light out as two currents of grain-light while cornfield flowers open in the nine colours; the currents
become the emblem's two hearts and a globe of grain in the promo's pastel morning.

    blender -b -P engine/blender/s06_film.py -- --start 0 --end 60 --outdir raw
    blender -b -P engine/blender/s06_film.py -- --times 10,31.5,64.8 --outdir stills --depth --glow --instances
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import kit  # noqa: E402
import passes  # noqa: E402
from motion_pass import Shutter  # noqa: E402
from p3d.words import EXPRESSIONS  # noqa: E402

FPS = 60
SONG = 134.8467
TOTAL = 149.85
TCL = 124.80                   # the shared ending begins (engine/songs/s06_grain_bk.py)
FADE_END = TCL + 2.6           # without --depth the film fades to black here
PASTEL = (TCL + 0.6, TCL + 5.6)
HEARTS_GIVE = (TCL + 1.7, TCL + 3.8)     # the emblem's hearts take the place of the film's grain hearts
EARTH_GIVE = (TCL + 3.7, TCL + 4.9)      # the emblem's globe spreads over the grain globe
GLOBE_FORM = (120.4, TCL - 0.6)
TO_HEARTS = (118.16, 126.5)              # the two currents draw into the two heart outlines
PASTEL_SKY = [(3.6, 2.75, 2.0, 1), (2.9, 2.15, 1.95, 1), (1.85, 2.15, 2.75, 1), (1.05, 1.62, 2.55, 1)]
ASSETS = HERE / "assets" / "s04-v3"
PLAN = json.loads((HERE.parents[1] / "project-docs/concert-bible/songs/s06-plan.json").read_text())
TIMING = json.loads((HERE.parent / "songs" / "s06_film_data" / "timing.json").read_text())
DOWNBEATS = np.asarray(TIMING["downbeats"], float)
LOUD = np.asarray(TIMING["loudness"], float)
DRIFT_TIMES = np.unique(np.r_[0.0, LOUD[:, 0], TOTAL])
DRIFT_SPEED = 0.05 + 0.16 * np.interp(DRIFT_TIMES, LOUD[:, 0], LOUD[:, 1])
DRIFT = np.r_[0.0, np.cumsum(np.diff(DRIFT_TIMES) * (DRIFT_SPEED[:-1] + DRIFT_SPEED[1:]) / 2)]

# --------------------------------------------------------------------------------------------- the valley's layout
FURROW = (-0.55, 0.55, -14.0, 12.0)              # the bare furrow (x0, x1, y0, y1)
TRENCH_X, TRENCH_Z = -0.22, -0.04                # the shallow trench the grain falls into
WORD_BAY = (0.20, 1.80, 1.2)                     # a round bay in the furrow around the Concession words
TRACK = (3.8, 4.3, 3.0, 13.2)                    # the tramline track to the seedling's clearing
CLEARING = (4.05, 14.3, 1.5)
SEEDLING = (4.0, 14.0)
G = Vector((-0.22, 0.50, -0.0385))               # where the grain lies on the trench floor
HERO_FOOT = (-0.62, 0.30)
HERO_HEADING = math.atan2(0.27, 0.12)            # the hero ear bows toward (0.27, 0.12): over the furrow
RESPECT_ROW = (-6.0, -1.2, 24.6)                 # 40 ripe heads along y = 24.6
RESPECT_LANE = (-6.3, -0.9, 22.6, 24.9)          # the field is cleared in front of the row so nothing hides a word
SUN_DIR = Vector((0.42, 1.0, 0.0)).normalized()
SUN_RADIUS = math.atan(9.0 / 900.0)

# the nine expressions' colours on the campaign site, and as light (glow)
SITE = {"Greeting": "#FF4B5A", "Gratitude": "#FFAF4C", "Apology": "#FFCD01", "Inclusiveness": "#28BB4A",
        "Concession": "#3DB4FF", "Respect": "#637AFF", "Encouragement": "#A768FF", "Consideration": "#FF56AA",
        "Compliment": "#304D9B"}
GLOW9 = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#97A5FA", "#9E6AF6", "#EE62A6", "#8C9FEA"]

# the emblem as it forms (measured from the p3d bookends at 1920x1080 with screen (0.50, 0.54), radius 0.122, as
# Song 7): two hearts, each 0.192 of the picture wide and 0.313 high, tips at x 0.463 (gold) and 0.543 (rose)
EMBLEM_TIPS = ((0.463, 0.333), (0.543, 0.333))
EMBLEM_SIZE = (0.192, 0.313)
EMBLEM_GLOBE = ((0.50, 0.54), 0.088)
HEART_DEPTH = (5.35, 5.5)
GLOBE_DEPTH = 5.25

GUSTS = [  # (start downbeat, heading in compass degrees the wind travels toward, speed m/s, strength)
    (0.36, 210, 4.5, 0.8), (9.26, 205, 4.5, 0.9), (18.08, 215, 4.0, 0.6),
    (58.14, 200, 6.5, 1.3), (62.58, 195, 6.0, 1.2), (67.00, 205, 5.5, 1.0),
    (104.88, 150, 5.0, 1.0), (109.28, 250, 5.0, 1.0), (113.70, 160, 5.5, 1.1),
    (118.16, 200, 6.0, 1.3), (122.60, 210, 6.0, 1.2)]
GUST_LIFE = 12.0
GUST_RADIUS = 80.0             # each front is a circle round a far centre upwind, so it curves
GUST_START = 40.0              # metres upwind of the valley centre where each front begins


# --------------------------------------------------------------------------------------------- time curves
def ss(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def ssv(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3 - 2 * u)


def loud(t):
    return float(np.interp(t, LOUD[:, 0], LOUD[:, 1]))


def beat(t):
    return float(np.max(np.exp(-np.abs(t - DOWNBEATS) * 9.0)))


def drift(t):
    i = int(np.clip(np.searchsorted(DRIFT_TIMES, t) - 1, 0, len(DRIFT_TIMES) - 2))
    span = DRIFT_TIMES[i + 1] - DRIFT_TIMES[i]
    dt = float(np.clip(t - DRIFT_TIMES[i], 0.0, span))
    acc = (DRIFT_SPEED[i + 1] - DRIFT_SPEED[i]) / span
    return float(DRIFT[i] + dt * (DRIFT_SPEED[i] + 0.5 * acc * dt))


def dawn(t):
    """0 blue hour, 1 full golden morning (plan 4.4)."""
    return 0.10 * ss(14, 40, t) + 0.22 * ss(44, 58.2, t) + 0.48 * ss(58.14, 66, t) + 0.20 * ss(100, 120, t)


def sun_elevation_plan(t):
    return math.radians(-3.0 + 5.2 * ss(55.0, 61.5, t) + 6.0 * ss(61.5, 100.0, t) + 5.0 * ss(100.0, 124.8, t))


def sun_elevation(t):
    """The plan's curve, raised by the amount that puts the disc's upper edge on the ridge line on 58.14."""
    return sun_elevation_plan(t) + SUN_OFFSET


def ripeness(t):
    return ss(58.14, 68.0, t)


def final_light(t):
    return ss(115.3, 118.4, t) * (1 - ss(PASTEL[0], PASTEL[1], t))


def gust_state(t):
    """The two newest live gusts: (front distance, strength, direction x, y) each; strength fades in over 1 s and
    out over the last 3 s of a gust's life."""
    live = []
    for t0, heading, speed, strength in GUSTS:
        age = t - t0
        if 0 <= age < GUST_LIFE:
            h = math.radians(heading)
            amount = strength * ss(0, 1.0, age) * (1 - ss(GUST_LIFE - 3.0, GUST_LIFE, age))
            live.append((GUST_RADIUS - GUST_START + speed * age, amount, math.sin(h), math.cos(h)))
    live = live[-2:]
    while len(live) < 2:
        live.insert(0, (0.0, 0.0, 0.0, -1.0))
    return live


def gust_lean(t, x, y):
    """The lean a gust gives a stalk at (x, y): the same bands the field's Geometry Nodes compute."""
    lx = ly = 0.0
    for front, amount, dx, dy in gust_state(t):
        if amount <= 0:
            continue
        cx, cy = -dx * GUST_RADIUS, 6.0 - dy * GUST_RADIUS
        r = math.hypot(x - cx, y - cy)
        band = math.exp(-((r - front) / 2.2) ** 2) * amount * 0.30
        lx, ly = lx + band * dx, ly + band * dy
    return lx, ly


def wind_amount(t):
    return 0.6 + 0.8 * ss(0.45, 0.85, loud(t))


def breathe(t, x, y, k=1.0):
    """A slow breathing sway for one stalk (the Python twin of the field's 4D noise)."""
    p = 0.37 * x + 0.23 * y
    return (k * 0.05 * wind_amount(t) * (math.sin(0.71 * t + p) + 0.5 * math.sin(1.37 * t + 2.1 * p + 1.0)),
            k * 0.04 * wind_amount(t) * (math.sin(0.53 * t + 1.7 * p + 2.0) + 0.4 * math.sin(1.9 * t + p)))


# --------------------------------------------------------------------------------------------- ground and ridges
FLAT = (-8.0, 8.0, -16.0, 27.0)


def ground(x, y):
    """Flat at z = 0 over the work area (every height in the plan is above this datum), gently rolling round it over
    a 3 m blend, falling to a basin beyond y = 30 (the look-development ground)."""
    x0, x1, y0, y1 = FLAT
    out = max(x0 - x, x - x1, y0 - y, y - y1, 0.0)
    z = 0.18 * math.sin(x * 0.21 + 0.4) + 0.14 * math.sin(y * 0.17 + x * 0.05)
    z *= ss(0.0, 3.0, out)
    z -= 3.2 * ss(30, 90, y) * (1 - 0.3 * math.sin(x * 0.04))
    return z


def furrow_z(x, y):
    """The furrow's soil: the trench 4 cm deep with a flat floor, low soft ridges either side, level at its edges."""
    d = abs(x - TRENCH_X)
    z = TRENCH_Z * (1 - ss(0.022, 0.05, d))
    edge = 1 - ss(0.42, 0.5, abs(x))
    z += 0.008 * math.sin(math.pi * min(1.0, abs(x - TRENCH_X) / 0.3)) * edge * (d > 0.05)
    return z


def ridge_tops():
    """The three far ridges' crest lines (look-development ridges), paler and bluer with distance."""
    out = []
    for k, (dist, height, color) in enumerate(((620, 46, "#8C8AB4"), (380, 30, "#6C6E9A"), (210, 16, "#4E5A78"))):
        top = []
        for i in range(220):
            u = i / 219
            x = (u - 0.5) * dist * 3.2
            z = height * (0.55 + 0.25 * math.sin(u * 9 + k) + 0.12 * math.sin(u * 23 + k * 2)
                          + 0.05 * math.sin(u * 61)) - 4
            top.append((x, dist + 0.05 * dist * math.sin(u * 5 + k), z))
        out.append((dist, height, color, np.array(top)))
    return out


def _sun_offset():
    """How far to raise the plan's sun curve so the disc's upper edge meets the ridge line on the 58.14 downbeat."""
    cam = np.array(next(k["pos"] for k in PLAN["camera_keys"] if abs(k["t"] - 58.14) < 1e-3))
    az = math.atan2(SUN_DIR.x, SUN_DIR.y)
    best = -1.0
    for _d, _h, _c, top in ridge_tops():
        rel = top - cam
        a = np.arctan2(rel[:, 0], rel[:, 1])
        el = np.arctan2(rel[:, 2], np.hypot(rel[:, 0], rel[:, 1]))
        best = max(best, float(np.interp(az, a, el)))
    return best - (sun_elevation_plan(58.14) + SUN_RADIUS)


SUN_OFFSET = _sun_offset()

# --------------------------------------------------------------------------------------------- camera
CAM_KEYS = [(k["t"], k["pos"], k["target"], k["lens"], k["fstop"]) for k in PLAN["camera_keys"]]


def _catmull(p0, p1, p2, p3, u):
    p0, p1, p2, p3 = map(np.asarray, (p0, p1, p2, p3))
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def cam_at(t, resolve=None):
    """Catmull-Rom through CAM_KEYS with the eased parameter (still moving at every key), a small sine breathing and
    a drift that runs faster with the music. Named targets ("hero_head", "grain_land") come from resolve(name)."""
    ks = CAM_KEYS
    tc = min(max(t, ks[0][0]), ks[-1][0])
    i = max(0, min(len(ks) - 2, int(np.searchsorted([k[0] for k in ks], tc, side="right")) - 1))
    a, b = ks[i], ks[i + 1]
    u = (tc - a[0]) / (b[0] - a[0])
    u = u * u * (3 - 2 * u) * 0.5 + u * 0.5
    k0, k3 = ks[max(0, i - 1)], ks[min(len(ks) - 1, i + 2)]

    def target(k):
        if isinstance(k[2], str):
            return np.asarray(resolve(k[2]) if resolve else ((-0.35, 0.42, 0.88) if k[2] == "hero_head" else G))
        return np.asarray(k[2])

    pos = _catmull(k0[1], a[1], b[1], k3[1], u)
    tgt = _catmull(target(k0), target(a), target(b), target(k3), u)
    lens = a[3] + (b[3] - a[3]) * u
    fstop = a[4] + (b[4] - a[4]) * u
    d = drift(t)
    pos = pos + np.array([0.009 * math.sin(t * 0.21) + 0.006 * math.sin(1.3 * d),
                          0.006 * math.sin(t * 0.17 + 1.0) + 0.004 * math.sin(0.9 * d + 1.0),
                          0.005 * math.sin(t * 0.29) + 0.003 * math.sin(1.7 * d + 2.0)])
    return Vector(pos), Vector(tgt), lens, fstop


# --------------------------------------------------------------------------------------------- the words
def _words():
    lines = {e["label"]: e["lines"] for e in EXPRESSIONS}
    out = []
    for w in PLAN["words"]:
        out.append(dict(w, lines=lines[w["key"]]))
    return out


WORDS = _words()
# in daylight the letters' cores take more of their own colour so they read against the bright morning sky
DAY_CORE = {"Concession": 0.0, "Respect": 0.3, "Consideration": 0.6}


# --------------------------------------------------------------------------------------------- small helpers
def sock(sockets, name):
    for x in sockets:
        if x.name == name and x.enabled:
            return x
    return sockets[name]


def rgb(hexstr):
    return tuple(kit.hex_rgb(hexstr)[:3])


def mix3(a, b, k):
    return tuple(a[j] + (b[j] - a[j]) * k for j in range(3))


def power_node(mat):
    """The emission strength of a material as a Value node's socket (the glow pass reads the same node)."""
    nt = mat.node_tree
    shader = next(n for n in nt.nodes if n.type in {"EMISSION", "BSDF_PRINCIPLED"})
    strength = shader.inputs["Strength" if shader.type == "EMISSION" else "Emission Strength"]
    if strength.is_linked:
        return strength.links[0].from_socket
    v = nt.nodes.new("ShaderNodeValue")
    v.name = v.label = "Power"
    v.outputs[0].default_value = strength.default_value
    nt.links.new(v.outputs[0], strength)
    return v.outputs[0]


def glow_mat(name, base, emit, strength, rough=0.35, sss=0.3):
    mat = kit.principled(name, base, rough=rough, emit=emit, emit_strength=strength, sss=sss)
    return mat, power_node(mat)


def hide_proto(objs, name):
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    for p in objs:
        for c in tuple(p.users_collection):
            c.objects.unlink(p)
        coll.objects.link(p)
    bpy.context.view_layer.layer_collection.children[coll.name].exclude = True
    return coll


def set_mesh(ob, verts, mats=None, smooth=True):
    """Fill a mesh object's data from (verts, faces) and per-face material indices."""
    v, f = verts
    me = ob.data
    me.clear_geometry()
    me.from_pydata(v, [], f)
    if mats is not None:
        me.polygons.foreach_set("material_index", mats)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()


_ICO = None


def ico():
    global _ICO
    if _ICO is None:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        _ICO = ([tuple(v.co) for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces])
        bm.free()
    return _ICO


def kernel_template():
    """One grain of wheat: a plump ellipsoid 2 units long with its crease (look-development kernel)."""
    verts, faces = [], []
    rings, segs = 5, 8
    for r in range(rings + 1):
        phi = math.pi * r / rings
        for s in range(segs):
            th = s * math.tau / segs
            crease = 1 - 0.28 * math.exp(-((th - math.pi) / 0.4) ** 2) * math.sin(phi)
            verts.append((math.sin(phi) * math.cos(th) * 0.55 * crease, math.sin(phi) * math.sin(th) * 0.5 * crease,
                          math.cos(phi)))
    for r in range(rings):
        for s in range(segs):
            faces.append((r * segs + s, r * segs + (s + 1) % segs, (r + 1) * segs + (s + 1) % segs,
                          (r + 1) * segs + s))
    return np.array(verts, float), faces


def euler_mats(ax, ay, az):
    ca, sa, cb, sb, cc, sc = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay), np.cos(az), np.sin(az)
    n = len(ax)
    m = np.empty((n, 3, 3))
    m[:, 0, 0] = cb * cc
    m[:, 0, 1] = sa * sb * cc - ca * sc
    m[:, 0, 2] = ca * sb * cc + sa * sc
    m[:, 1, 0] = cb * sc
    m[:, 1, 1] = sa * sb * sc + ca * cc
    m[:, 1, 2] = ca * sb * sc - sa * cc
    m[:, 2, 0] = -sb
    m[:, 2, 1] = sa * cb
    m[:, 2, 2] = ca * cb
    return m


def mw(ob):
    """An object's world matrix from its current transform (matrix_world is only refreshed by a depsgraph update)."""
    return Matrix.LocRotScale(ob.location, ob.rotation_euler, ob.scale)


def bezier(p0, p1, p2, p3, u):
    a = 1 - u
    return a ** 3 * p0 + 3 * a * a * u * p1 + 3 * a * u * u * p2 + u ** 3 * p3


# --------------------------------------------------------------------------------------------- the wheat
def wheat_ear(rng, detail=1.0, awns=True, upright=False, dew=0, h=None):
    """One ear of wheat on its stalk (plan 4.2): a tapered culm with nodes, two alternating rows of plump spikelets
    on the rachis, each a lemma with its glume, long three-sided awns splaying out and drooping at the tip, and one
    or two leaf blades that twist as they leave the stalk. The origin is the stalk's foot. upright: the stalk is
    straight (a bend is applied per frame, see Bend); otherwise it carries a small fixed bow. dew: glass drops on the
    awns. Returns (verts, faces, material per face: 0 straw, 1 awn, 2 dew, 3 leaf) and the stalk's top height."""
    V, F, M = [], [], []

    def tube(points, radii, sides, mat, close_tip=False):
        base = len(V)
        n = len(points)
        for i, (p, r) in enumerate(zip(points, radii)):
            d = Vector(points[min(i + 1, n - 1)]) - Vector(points[max(i - 1, 0)])
            d.normalize()
            a = d.orthogonal().normalized()
            b = d.cross(a)
            for k in range(sides):
                ang = k * math.tau / sides
                V.append(tuple(Vector(p) + float(r) * (math.cos(ang) * a + math.sin(ang) * b)))
        for i in range(n - 1):
            for k in range(sides):
                F.append((base + i * sides + k, base + i * sides + (k + 1) % sides,
                          base + (i + 1) * sides + (k + 1) % sides, base + (i + 1) * sides + k))
                M.append(mat)
        if close_tip:
            tip = len(V)
            V.append(tuple(points[-1]))
            for k in range(sides):
                F.append((base + (n - 1) * sides + k, base + (n - 1) * sides + (k + 1) % sides, tip))
                M.append(mat)

    def blob(center, axis, rx, ry, rz, rings, segs, mat, spin=0.0):
        base = len(V)
        q = axis.to_track_quat("Z", "Y") @ Matrix.Rotation(spin, 3, "Z").to_quaternion()
        for r in range(rings + 1):
            phi = math.pi * r / rings
            for s in range(segs):
                th = s * math.tau / segs
                local = Vector((math.sin(phi) * math.cos(th) * rx, math.sin(phi) * math.sin(th) * ry,
                                math.cos(phi) * rz))
                V.append(tuple(center + q @ local))
        for r in range(rings):
            for s in range(segs):
                F.append((base + r * segs + s, base + r * segs + (s + 1) % segs,
                          base + (r + 1) * segs + (s + 1) % segs, base + (r + 1) * segs + s))
                M.append(mat)

    h = h or rng.uniform(0.86, 1.02)
    bow = 0.0 if upright else rng.uniform(0.10, 0.24)
    seg = max(5, int(9 * detail))
    us = [float(u) for u in np.linspace(0, 1, seg + 1)]
    nodes = (0.28, 0.52, 0.76)
    if detail >= 1:
        for n in nodes:
            us += [n - 0.012, n, n + 0.012]
        us = sorted(set(round(u, 4) for u in us))
    stalk = [(0.0, bow * 0.55 * u ** 2.2, h * u) for u in us]
    radii = []
    for u in us:
        r = 0.0042 * (1 - 0.35 * u)
        if detail >= 1:
            r *= 1 + 0.32 * max(math.exp(-((u - n) / 0.012) ** 2) for n in nodes)
        radii.append(r)
    tube(stalk, radii, 6 if detail >= 1 else 5, 0)
    top = Vector(stalk[-1])
    nod = 0.62 if upright else 0.67
    axis = Vector((0.0, math.sin(nod), math.cos(nod))).normalized()
    length = rng.uniform(0.075, 0.095)
    spikes = int(max(10, min(22, 16 * max(0.6, detail))))
    rings, segs = (4, 7) if detail >= 1 else (3, 5)
    awn_tips = []
    for j in range(spikes):
        u = (j + 0.5) / spikes
        c = top + axis * (u * length) + Vector((0, 0.004 * math.sin(math.pi * u), 0))
        side = 1 if j % 2 else -1
        size = 0.0068 * (1.0 - 0.45 * abs(u - 0.4) ** 1.4)
        twist = 0.35 * u
        out = Vector((side * math.cos(twist), math.sin(twist) * side, 0.0))
        center = c + out * size * 1.1
        lemma = (axis + out * 0.75).normalized()      # each lemma splays out from the rachis: the chevron of an ear
        blob(center, lemma, size * 0.75, size * 0.55, size * 0.95, rings, segs, 0, spin=twist)
        if detail >= 1:                              # the glume: a slimmer husk at the lemma's base
            blob(center - lemma * size * 0.45 + out * size * 0.3, lemma, size * 0.42, size * 0.3, size * 0.95,
                 3, 5, 0, spin=twist)
        if awns and (j % 2 == 0 or detail >= 1):
            tip = center + lemma * size * 1.2
            spread = (axis * 0.9 + Vector((side * 0.32, rng.uniform(-0.15, 0.15), 0.25))).normalized()
            al = rng.uniform(0.055, 0.085)
            npts = 5 if detail >= 1 else 4
            pts = [tuple(tip + spread * (al * k / (npts - 1)) + Vector((0, 0, -0.014 * (k / (npts - 1)) ** 2)))
                   for k in range(npts)]
            tube(pts, list(np.linspace(0.00058, 0.0001, npts)), 3, 1)
            awn_tips.append(pts)
    # leaf blades, twisting off the stalk
    for leaf in range(2 if detail >= 1 else 1):
        base = len(V)
        lh = h * rng.uniform(0.32, 0.55) - 0.12 * leaf
        ang = rng.uniform(0, math.tau)
        dx, dy = math.cos(ang), math.sin(ang)
        steps = 9 if detail >= 1 else 6
        for i in range(steps + 1):
            u = i / steps
            w = 0.0075 * math.sin(math.pi * min(1.0, u * 1.1 + 0.06))
            tw = 1.4 * u                                # the blade twists as it leaves the stalk
            x, y = dx * 0.17 * u, dy * 0.17 * u
            z = lh + 0.12 * u - 0.12 * u * u
            nx, ny = -dy * math.cos(tw), dx * math.cos(tw)
            nz = math.sin(tw)
            V.append((x + nx * w, y + ny * w, z + nz * w))
            V.append((x - nx * w, y - ny * w, z - nz * w))
        for i in range(steps):
            F.append((base + 2 * i, base + 2 * i + 1, base + 2 * i + 3, base + 2 * i + 2))
            M.append(3)
    # dew: tiny glass drops on the awns and the leaf
    if dew:
        iv, ifc = ico()
        for k in range(dew):
            pts = awn_tips[rng.randrange(len(awn_tips))] if awn_tips else [tuple(top)]
            a = rng.random()
            i0 = min(len(pts) - 2, int(a * (len(pts) - 1))) if len(pts) > 1 else 0
            p0 = Vector(pts[i0])
            p1 = Vector(pts[min(len(pts) - 1, i0 + 1)])
            c = p0.lerp(p1, rng.random()) + Vector((0, 0, -0.0008))
            r = rng.uniform(0.0012, 0.0024) * (0.75 if detail < 1.4 else 1.0)
            base = len(V)
            V.extend((c.x + r * x, c.y + r * y, c.z + r * z * 0.9) for x, y, z in iv)
            for f in ifc:
                F.append(tuple(base + i for i in f))
                M.append(2)
    return (V, F), M, h


def straw_material(name, ripe_values, awn=False):
    """Translucent straw that glows when the light comes through it (plan 4.3). Ripeness 0 is young green, 1 ripe
    gold; each instance varies a little (Object Info Random)."""
    mat = kit.principled(name, "#D9B46A", rough=0.48, sss=0.25)
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Subsurface Radius"].default_value = (0.9, 0.55, 0.2)
    b.inputs["Transmission Weight"].default_value = 0.35 if awn else 0.18
    b.inputs["Sheen Weight"].default_value = 0.35
    b.inputs["Sheen Tint"].default_value = kit.hex_rgb("#FFE6A8")
    info = nt.nodes.new("ShaderNodeObjectInfo")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    r = ramp.color_ramp
    if awn:
        r.elements[0].color = kit.hex_rgb("#DDBF7A")
        r.elements[1].color = kit.hex_rgb("#F0DBA2")
        r.elements.new(0.55).color = kit.hex_rgb("#E8CF8F")
    else:
        r.elements[0].color = kit.hex_rgb("#C79A4E")
        r.elements[1].color = kit.hex_rgb("#E9CB82")
        r.elements.new(0.55).color = kit.hex_rgb("#DDB565")
    nt.links.new(info.outputs["Random"], ramp.inputs["Fac"])
    green = nt.nodes.new("ShaderNodeMix")
    green.data_type = "RGBA"
    sock(green.inputs, "B").default_value = kit.hex_rgb("#7FA650")
    ripe = nt.nodes.new("ShaderNodeValue")
    ripe.name = ripe.label = "Ripeness"
    ripe.outputs[0].default_value = 1.0
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(ripe.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], sock(green.inputs, "Factor"))
    nt.links.new(ramp.outputs[0], sock(green.inputs, "A"))
    nt.links.new(sock(green.outputs, "Result"), b.inputs["Base Color"])
    ripe_values.append(ripe.outputs[0])
    return mat


def dew_material():
    mat = bpy.data.materials.new("Dew")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    g = nt.nodes.new("ShaderNodeBsdfGlass")
    g.inputs["IOR"].default_value = 1.33
    g.inputs["Roughness"].default_value = 0.02
    nt.links.new(g.outputs[0], out.inputs["Surface"])
    return mat


class Bend:
    """A wheat stalk that bows: each vertex's height along the straight stalk is its arc length; the centreline bends
    by theta(s) = B (s / h)^2 toward a heading, and each vertex keeps its offset from the centreline turned with it.
    Everything above the stalk's top (the head) rides on the top's frame."""

    def __init__(self, ob, h):
        self.ob, self.h = ob, h
        n = len(ob.data.vertices)
        co = np.empty(n * 3)
        ob.data.vertices.foreach_get("co", co)
        self.rest = co.reshape(n, 3)
        self.co = self.rest.copy()
        self.S = np.linspace(0, h, 64)

    def pose(self, bow, heading, lean=(0.0, 0.0)):
        """bow: radians at the top in the heading's direction (radians from +y toward +x); lean: (x, y) extra radians
        from wind."""
        bx = bow * math.sin(heading) + lean[0]
        by = bow * math.cos(heading) + lean[1]
        B = math.hypot(bx, by)
        phi = math.atan2(bx, by)
        c, s = math.cos(phi), math.sin(phi)
        r = self.rest
        # turn the rest shape so the bend direction is +y, bend in the y-z plane, then turn back
        x = r[:, 0] * c - r[:, 1] * s
        y = r[:, 0] * s + r[:, 1] * c
        z = r[:, 2]
        th = B * (self.S / self.h) ** 2
        cy = np.r_[0, np.cumsum(np.diff(self.S) * (np.sin(th[:-1]) + np.sin(th[1:])) / 2)]
        cz = np.r_[0, np.cumsum(np.diff(self.S) * (np.cos(th[:-1]) + np.cos(th[1:])) / 2)]
        sv = np.clip(z, 0, self.h)
        tv = np.interp(sv, self.S, th)
        oy, oz = y, z - sv
        ny = np.interp(sv, self.S, cy) + oy * np.cos(tv) + oz * np.sin(tv)
        nz = np.interp(sv, self.S, cz) - oy * np.sin(tv) + oz * np.cos(tv)
        out = np.empty_like(r)
        out[:, 0] = x * c + ny * s
        out[:, 1] = -x * s + ny * c
        out[:, 2] = nz
        self.co = out
        self.ob.data.vertices.foreach_set("co", out.ravel())
        self.ob.data.update()

    def world(self, idx=None):
        m = np.array(mw(self.ob))
        p = self.co if idx is None else self.co[idx]
        return p @ m[:3, :3].T + m[:3, 3]


# --------------------------------------------------------------------------------------------- Geometry Nodes
class GN:
    """A small Geometry Nodes tree builder."""

    def __init__(self, obj, name):
        tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
        tree.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        obj.modifiers.new(name, "NODES").node_group = tree
        self.tree, self.N, self.L = tree, tree.nodes, tree.links
        self.gin = self.N.new("NodeGroupInput").outputs[0]
        self.gout = self.N.new("NodeGroupOutput").inputs[0]
        self.time = self.N.new("GeometryNodeInputSceneTime").outputs["Seconds"]
        pos = self.N.new("GeometryNodeInputPosition").outputs[0]
        sep = self.N.new("ShaderNodeSeparateXYZ")
        self.L.new(pos, sep.inputs[0])
        self.pos, self.X, self.Y, self.Z = pos, sep.outputs[0], sep.outputs[1], sep.outputs[2]

    def plug(self, s, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.L.new(v, s)
        else:
            s.default_value = v

    def m(self, op, *vals):
        n = self.N.new("ShaderNodeMath")
        n.operation = op
        for s, v in zip(n.inputs, vals):
            self.plug(s, v)
        return n.outputs[0]

    def value(self, name, v=0.0):
        n = self.N.new("ShaderNodeValue")
        n.name = n.label = name
        n.outputs[0].default_value = v
        return n.outputs[0]

    def attr(self, name, dtype="FLOAT"):
        n = self.N.new("GeometryNodeInputNamedAttribute")
        n.data_type = dtype
        n.inputs["Name"].default_value = name
        return n.outputs["Attribute"]

    def vec(self, x, y, z):
        n = self.N.new("ShaderNodeCombineXYZ")
        for s, v in zip(n.inputs, (x, y, z)):
            self.plug(s, v)
        return n.outputs[0]

    def ss(self, x, a, b, lo=0.0, hi=1.0):
        n = self.N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        n.clamp = True
        for name, v in (("Value", x), ("From Min", a), ("From Max", b), ("To Min", lo), ("To Max", hi)):
            self.plug(sock(n.inputs, name), v)
        return sock(n.outputs, "Result")

    def rand(self, dtype, lo, hi, seed):
        n = self.N.new("FunctionNodeRandomValue")
        n.data_type = dtype
        sock(n.inputs, "Min").default_value = lo
        sock(n.inputs, "Max").default_value = hi
        sock(n.inputs, "Seed").default_value = seed
        return sock(n.outputs, "Value")

    def inside(self, x0, x1, y0, y1):
        X, Y, m = self.X, self.Y, self.m
        return m("MULTIPLY", m("MULTIPLY", m("GREATER_THAN", X, x0), m("LESS_THAN", X, x1)),
                 m("MULTIPLY", m("GREATER_THAN", Y, y0), m("LESS_THAN", Y, y1)))

    def circle(self, cx, cy, r):
        m = self.m
        return m("LESS_THAN", m("SQRT", m("ADD", m("POWER", m("SUBTRACT", self.X, cx), 2.0),
                                          m("POWER", m("SUBTRACT", self.Y, cy), 2.0))), r)

    def near_camera(self, cam, radius, top=1.05):
        """1 where a stalk standing here (foot at the point, `top` metres tall) would come within radius of the lens."""
        info = self.N.new("GeometryNodeObjectInfo")
        info.inputs["Object"].default_value = cam
        cs = self.N.new("ShaderNodeSeparateXYZ")
        self.L.new(info.outputs["Location"], cs.inputs[0])
        m = self.m
        dz = m("MAXIMUM", m("SUBTRACT", m("SUBTRACT", cs.outputs[2], self.Z), top), 0.0)
        d = m("SQRT", m("ADD", m("ADD", m("POWER", m("SUBTRACT", self.X, cs.outputs[0]), 2.0),
                                     m("POWER", m("SUBTRACT", self.Y, cs.outputs[1]), 2.0)), m("POWER", dz, 2.0)))
        return m("LESS_THAN", d, radius)

    def delete(self, geo, sel):
        n = self.N.new("GeometryNodeDeleteGeometry")
        self.L.new(geo, n.inputs["Geometry"])
        self.L.new(sel, n.inputs["Selection"])
        return n.outputs[0]

    def instance(self, points, coll, index, rotation, scale):
        cinfo = self.N.new("GeometryNodeCollectionInfo")
        cinfo.inputs["Collection"].default_value = coll
        cinfo.inputs["Separate Children"].default_value = True
        cinfo.inputs["Reset Children"].default_value = True
        inst = self.N.new("GeometryNodeInstanceOnPoints")
        self.L.new(points, inst.inputs["Points"])
        self.L.new(cinfo.outputs[0], inst.inputs["Instance"])
        inst.inputs["Pick Instance"].default_value = True
        self.plug(inst.inputs["Instance Index"], index)
        self.plug(inst.inputs["Rotation"], rotation)
        self.plug(inst.inputs["Scale"], scale)
        return inst.outputs[0]

    def lean_rotation(self, yaw, lx, ly):
        """The instance's own yaw, then a lean toward (lx, ly) in world space (so every stalk in a gust leans the
        same way, whatever its yaw)."""
        e1 = self.N.new("FunctionNodeEulerToRotation")
        self.L.new(self.vec(0.0, 0.0, yaw), e1.inputs[0])
        e2 = self.N.new("FunctionNodeEulerToRotation")
        self.L.new(self.vec(self.m("MULTIPLY", ly, -1.0), lx, 0.0), e2.inputs[0])
        rr = self.N.new("FunctionNodeRotateRotation")
        rr.rotation_space = "GLOBAL"
        self.L.new(e1.outputs[0], rr.inputs["Rotation"])
        self.L.new(e2.outputs[0], rr.inputs["Rotate By"])
        return rr.outputs[0]


def grid(region, step, height):
    x0, x1, y0, y1 = region
    nx, ny = int(round((x1 - x0) / step)) + 1, int(round((y1 - y0) / step)) + 1
    xs, ys = np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)
    verts = [(x, y, height(x, y)) for y in ys for x in xs]
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1)
             for i in range(nx - 1)]
    return verts, faces, xs, ys, nx


def field(name, protos, region, step, density, seed, cam, scale, keep, wind=True):
    """Ears instanced over the ground with Geometry Nodes (Poisson spacing): a slow breathing sway from 4D noise in
    Scene Time plus two travelling gust fronts, each a curved band on its own heading; keep(g) gives the per-point
    keep factor (0 cut, 1 full: a random draw thins the density by it); stalks near the lens are removed."""
    verts, faces, *_ = grid(region, step, ground)
    obj = kit.mesh_obj(name, verts, faces, None)
    g = GN(obj, name)
    dist = g.N.new("GeometryNodeDistributePointsOnFaces")
    dist.distribute_method = "POISSON"
    dist.inputs["Distance Min"].default_value = 0.55 / math.sqrt(density)
    dist.inputs["Density Max"].default_value = density
    dist.inputs["Seed"].default_value = seed
    g.L.new(g.gin, dist.inputs["Mesh"])
    drop = g.m("GREATER_THAN", g.rand("FLOAT", 0.0, 1.0, seed + 7), keep(g))
    if cam is not None:
        drop = g.m("MAXIMUM", drop, g.near_camera(cam, 0.62))
    pts = g.delete(dist.outputs["Points"], drop)
    coll = hide_proto(protos, name + " ears")
    ctl = {}
    lx = ly = 0.0
    if wind:
        ctl["wind"] = g.value("Wind", 1.0)
        noise = g.N.new("ShaderNodeTexNoise")
        noise.noise_dimensions = "4D"
        noise.inputs["Scale"].default_value = 0.09
        noise.inputs["Detail"].default_value = 2.0
        g.L.new(g.pos, noise.inputs["Vector"])
        g.L.new(g.m("MULTIPLY", g.time, 0.11), noise.inputs["W"])
        nsep = g.N.new("FunctionNodeSeparateColor")
        g.L.new(noise.outputs["Color"], nsep.inputs[0])
        amp = g.m("MULTIPLY", ctl["wind"], 0.34)
        lx = g.m("MULTIPLY", g.m("SUBTRACT", nsep.outputs[0], 0.5), amp)
        ly = g.m("MULTIPLY", g.m("SUBTRACT", nsep.outputs[1], 0.5), amp)
        for k in range(2):
            front, strength = g.value(f"Front {k}"), g.value(f"Gust {k}")
            dx, dy = g.value(f"Gust {k} x"), g.value(f"Gust {k} y", -1.0)
            cx = g.m("MULTIPLY", dx, -GUST_RADIUS)
            cy = g.m("MULTIPLY_ADD", dy, -GUST_RADIUS, 6.0)
            r = g.m("SQRT", g.m("ADD", g.m("POWER", g.m("SUBTRACT", g.X, cx), 2.0),
                                g.m("POWER", g.m("SUBTRACT", g.Y, cy), 2.0)))
            band = g.m("EXPONENT", g.m("MULTIPLY", g.m("POWER", g.m("DIVIDE", g.m("SUBTRACT", r, front), 2.2), 2.0),
                                       -1.0))
            push = g.m("MULTIPLY", band, g.m("MULTIPLY", strength, 0.30))
            lx = g.m("MULTIPLY_ADD", push, dx, lx)
            ly = g.m("MULTIPLY_ADD", push, dy, ly)
            ctl[f"front{k}"], ctl[f"gust{k}"], ctl[f"dx{k}"], ctl[f"dy{k}"] = front, strength, dx, dy
    yaw = g.rand("FLOAT", -1.2, 1.2, seed + 2)
    rot = g.lean_rotation(yaw, lx, ly) if wind else g.vec(0.0, 0.0, yaw)
    sc = g.rand("FLOAT", scale[0], scale[1], seed + 3)
    inst = g.instance(pts, coll, g.rand("INT", 0, len(protos) - 1, seed + 1), rot, sc)
    g.L.new(inst, g.gout)
    return obj, ctl


# --------------------------------------------------------------------------------------------- the small things
def shoot_blades(rng):
    """A young wheat shoot: three leaf blades arching out of a short sheath, 0.35 m tall."""
    V, F = [], []
    for k in range(3):
        base = len(V)
        ang = k * 2.2 + rng.uniform(-0.3, 0.3)
        dx, dy = math.cos(ang), math.sin(ang)
        hgt = 0.35 * (1.0 - 0.18 * k)
        for i in range(9):
            u = i / 8
            w = 0.006 * math.sin(math.pi * min(1.0, 0.1 + u * 0.95))
            reach = (0.03 + 0.09 * u * u) * (0.6 + 0.4 * k)
            x, y, z = dx * reach, dy * reach, hgt * (u - 0.25 * u * u * k / 2)
            V.append((x - dy * w, y + dx * w, z))
            V.append((x + dy * w, y - dx * w, z))
        for i in range(8):
            F.append((base + 2 * i, base + 2 * i + 1, base + 2 * i + 3, base + 2 * i + 2))
    return V, F


def sprout_parts():
    """The first sprout (plan 4.2 item 4): a pale coleoptile, and the leaf it releases, which unrolls."""
    V, F = [], []
    n = 7
    for i in range(n + 1):
        u = i / n
        r = 0.0028 * (1 - 0.6 * u ** 2)
        for k in range(8):
            a = k * math.tau / 8
            V.append((r * math.cos(a) + 0.002 * u * u, r * math.sin(a), 0.05 * u))
    for i in range(n):
        for k in range(8):
            F.append((i * 8 + k, i * 8 + (k + 1) % 8, (i + 1) * 8 + (k + 1) % 8, (i + 1) * 8 + k))
    F.append(tuple(n * 8 + k for k in range(8)))
    coleoptile = (V, F)
    V, F = [], []
    for i in range(11):
        u = i / 10
        w = 0.0055 * math.sin(math.pi * min(1.0, 0.08 + u))
        x, z = 0.035 * u * u, 0.14 * u
        V.append((x, -w, z))
        V.append((x, w, z))
    for i in range(10):
        F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    return coleoptile, (V, F)


def seedling_mesh():
    """A two-leaf young wheat plant, 0.32 m tall (scaled down to 0.12 m at first)."""
    V, F = [], []
    for k, (ang, hgt, reach) in enumerate(((0.4, 0.32, 0.11), (2.9, 0.26, 0.13))):
        base = len(V)
        dx, dy = math.cos(ang), math.sin(ang)
        for i in range(13):
            u = i / 12
            w = 0.0075 * math.sin(math.pi * min(1.0, 0.06 + u))
            r = reach * u ** 1.6
            x, y, z = dx * r, dy * r, hgt * (u - 0.22 * u ** 3)
            V.append((x - dy * w, y + dx * w, z))
            V.append((x + dy * w, y - dx * w, z))
        for i in range(12):
            F.append((base + 2 * i, base + 2 * i + 1, base + 2 * i + 3, base + 2 * i + 2))
    base = len(V)
    for i in range(5):
        for k in range(6):
            a = k * math.tau / 6
            V.append((0.004 * math.cos(a), 0.004 * math.sin(a), 0.06 * i / 4))
    for i in range(4):
        for k in range(6):
            F.append((base + i * 6 + k, base + i * 6 + (k + 1) % 6, base + (i + 1) * 6 + (k + 1) % 6,
                      base + (i + 1) * 6 + k))
    return V, F


def clods(rng, n=400):
    """Soil clods along the furrow: displaced little stones of earth, 1 to 6 cm."""
    iv, ifc = ico()
    V, F = [], []
    for _ in range(n):
        x = rng.uniform(-0.5, 0.5)
        if abs(x - TRENCH_X) < 0.06:
            x += 0.12 * (1 if x > TRENCH_X else -1)
        y = rng.uniform(-14, 12)
        if math.hypot(x - G.x, y - G.y) < 0.12:
            continue
        r = rng.uniform(0.005, 0.03)
        sq = (rng.uniform(0.8, 1.3), rng.uniform(0.8, 1.3), rng.uniform(0.45, 0.8))
        base = len(V)
        z0 = furrow_z(x, y) - 0.35 * r
        for vx, vy, vz in iv:
            j = 1 + 0.22 * math.sin(vx * 5.1 + vy * 3.7 + vz * 4.3 + x * 40)
            V.append((x + vx * r * sq[0] * j, y + vy * r * sq[1] * j, z0 + vz * r * sq[2] * j))
        F.extend(tuple(base + i for i in f) for f in ifc)
    return V, F


FLOWERS = [  # (expression, flower, petals, petal length, petal width, cup radians, layers, centre, cluster)
    ("Greeting", "poppy", 4, 0.036, 0.034, 0.95, 1, "#241C26", 1),
    ("Gratitude", "marigold", 14, 0.022, 0.009, 0.35, 2, "#C8701A", 1),
    ("Apology", "mustard", 4, 0.010, 0.008, 0.5, 1, "#D9A800", 6),
    ("Inclusiveness", "flax leaf sprig", 6, 0.03, 0.008, 1.1, 1, "#1E8A38", 1),
    ("Concession", "cornflower", 9, 0.021, 0.007, 0.55, 1, "#2A3E8A", 1),
    ("Respect", "chicory", 15, 0.024, 0.006, 0.18, 1, "#3B48B8", 1),
    ("Encouragement", "phacelia", 5, 0.008, 0.006, 0.7, 1, "#5E3CA8", 7),
    ("Consideration", "corncockle", 5, 0.026, 0.019, 0.6, 1, "#F6E8F0", 1),
    ("Compliment", "larkspur", 5, 0.012, 0.009, 0.5, 1, "#20306A", 6),
]


def flower_mesh(spec, rng):
    """One cornfield flower (plan 4.2 item 8), head at the origin, stem hanging 0.55 m below. Materials: 0 petals,
    1 centre, 2 stem."""
    _key, kind, n, plen, pw, cup, layers, _c, cluster = spec
    V, F, M = [], [], []
    heads = [(0.0, 0.0, 0.0)]
    if cluster > 1:
        if kind in ("larkspur", "phacelia"):
            heads = [(0.006 * math.sin(k * 2.1), 0.006 * math.cos(k * 2.1), -0.022 * k) for k in range(cluster)]
        else:
            heads = [(0.018 * math.cos(k * 2.4) * (k > 0), 0.018 * math.sin(k * 2.4) * (k > 0), -0.004 * k)
                     for k in range(cluster)]
    for hx, hy, hz in heads:
        for layer in range(layers):
            for k in range(n):
                ang = k * math.tau / n + layer * math.pi / n
                ca, sa = math.cos(ang), math.sin(ang)
                lift = cup * (0.6 + 0.4 * layer)
                base = len(V)
                for i in range(5):
                    u = i / 4
                    w = pw * math.sin(math.pi * min(1.0, 0.15 + u * 0.9)) * (1 - 0.25 * layer)
                    r = plen * u * (1 - 0.2 * layer)
                    z = r * math.sin(lift) * u + 0.004 * layer
                    rr = r * math.cos(lift * u)
                    V.append((hx + ca * rr - sa * w, hy + sa * rr + ca * w, hz + z))
                    V.append((hx + ca * rr + sa * w, hy + sa * rr - ca * w, hz + z))
                for i in range(4):
                    F.append((base + 2 * i, base + 2 * i + 1, base + 2 * i + 3, base + 2 * i + 2))
                    M.append(0 if kind != "flax leaf sprig" else 2)
        if kind != "flax leaf sprig":
            iv, ifc = ico()
            base = len(V)
            cr = 0.004 + 0.12 * plen * (kind in ("poppy", "marigold", "corncockle"))
            V.extend((hx + x * cr, hy + y * cr, hz + 0.003 + z * cr * 0.6) for x, y, z in iv)
            F.extend(tuple(base + i for i in f) for f in ifc)
            M.extend([1] * len(ifc))
    base = len(V)
    for i in range(4):
        for k in range(5):
            a = k * math.tau / 5
            V.append((0.0018 * math.cos(a), 0.0018 * math.sin(a), -0.55 * i / 3))
    for i in range(3):
        for k in range(5):
            F.append((base + i * 5 + k, base + i * 5 + (k + 1) % 5, base + (i + 1) * 5 + (k + 1) % 5,
                      base + (i + 1) * 5 + k))
            M.append(2)
    return (V, F), M


def heart_outline(side, n):
    """n points round one emblem heart in screen shares, from its tip up its outer side to the cleft and down."""
    tip_x, tip_y = EMBLEM_TIPS[side]
    w, h = EMBLEM_SIZE
    sgn = -1 if side == 0 else 1

    def y_of(a):
        return 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)

    outer = [(sgn * 16 * math.sin(a) ** 3, y_of(a)) for a in np.linspace(math.pi, 0, 300)]
    inner = [(-sgn * 16 * math.sin(a) ** 3, y_of(a)) for a in np.linspace(0, math.pi, 300)]
    pts = np.array(outer + inner[1:])
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    u = (np.arange(n) + 0.5) / n * seg[-1]
    xy = np.column_stack((np.interp(u, seg, pts[:, 0]), np.interp(u, seg, pts[:, 1])))
    return np.column_stack((tip_x + xy[:, 0] / 32 * w, tip_y + (xy[:, 1] + 17) / 29 * h))


def heart_fill(side, n, rng):
    """n points inside one emblem heart (screen shares)."""
    tip_x, tip_y = EMBLEM_TIPS[side]
    w, h = EMBLEM_SIZE
    out = []
    while len(out) < n:
        a = rng.uniform(0, math.tau)
        k = math.sqrt(rng.uniform(0.0, 0.85))
        x = 16 * math.sin(a) ** 3 * k
        y = (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) * k
        out.append((tip_x + x / 32 * w, tip_y + (y + 17) / 29 * h))
    return np.array(out)


def earth():
    """The globe inside the grain globe: oceans, Natural Earth land and clouds, with a blue limb (Song 4's Earth)."""
    material = kit.principled("Earth oceans and continents", "#2167B4", rough=.38, metal=.06)
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    shader = nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = .22
    mask = nodes.new("ShaderNodeTexImage")
    mask.image = bpy.data.images.load(str(ASSETS / "natural-earth-land.png"), check_existing=True)
    mask.image.colorspace_settings.name = "Non-Color"
    terrain = nodes.new("ShaderNodeTexNoise")
    terrain.inputs["Scale"].default_value = 16
    terrain.inputs["Detail"].default_value = 4
    colors = nodes.new("ShaderNodeValToRGB")
    colors.color_ramp.elements[0].color = kit.hex_rgb("#1C5849")
    colors.color_ramp.elements[1].color = kit.hex_rgb("#DDBE78")
    colors.color_ramp.elements.new(.54).color = kit.hex_rgb("#7B9F56")
    link(terrain.outputs["Fac"], colors.inputs[0])
    coasts = nodes.new("ShaderNodeMixRGB")
    coasts.inputs[1].default_value = kit.hex_rgb("#125DAD")
    link(mask.outputs["Color"], coasts.inputs[0])
    link(colors.outputs[0], coasts.inputs[2])
    clouds = nodes.new("ShaderNodeTexNoise")
    clouds.inputs["Scale"].default_value = 4.8
    clouds.inputs["Roughness"].default_value = .70
    clouds.inputs["Distortion"].default_value = 1.45
    density = nodes.new("ShaderNodeMapRange")
    density.inputs["From Min"].default_value = .56
    density.inputs["From Max"].default_value = .76
    density.inputs["To Max"].default_value = .80
    link(clouds.outputs["Fac"], density.inputs["Value"])
    cloud_mix = nodes.new("ShaderNodeMixRGB")
    cloud_mix.inputs[2].default_value = kit.hex_rgb("#D0F3FF")
    link(density.outputs[0], cloud_mix.inputs[0])
    link(coasts.outputs[0], cloud_mix.inputs[1])
    link(cloud_mix.outputs[0], shader.inputs["Base Color"])
    link(cloud_mix.outputs[0], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = .72
    globe = kit.uv_sphere("Earth inside the grain globe", 1.0, (0, 0, 0), material, seg=72, rings=44)
    coord = nodes.new("ShaderNodeTexCoord")
    sph = nodes.new("ShaderNodeVectorMath")
    sph.operation = "NORMALIZE"
    link(coord.outputs["Object"], sph.inputs[0])
    lonlat = nodes.new("ShaderNodeSeparateXYZ")
    link(sph.outputs[0], lonlat.inputs[0])
    lon = nodes.new("ShaderNodeMath")
    lon.operation = "ARCTAN2"
    link(lonlat.outputs["Y"], lon.inputs[0])
    link(lonlat.outputs["X"], lon.inputs[1])
    lon_u = nodes.new("ShaderNodeMath")
    lon_u.operation = "MULTIPLY_ADD"
    lon_u.inputs[1].default_value = 1 / math.tau
    lon_u.inputs[2].default_value = 0.5
    link(lon.outputs[0], lon_u.inputs[0])
    lat = nodes.new("ShaderNodeMath")
    lat.operation = "ARCSINE"
    link(lonlat.outputs["Z"], lat.inputs[0])
    lat_v = nodes.new("ShaderNodeMath")
    lat_v.operation = "MULTIPLY_ADD"
    lat_v.inputs[1].default_value = 1 / math.pi
    lat_v.inputs[2].default_value = 0.5
    link(lat.outputs[0], lat_v.inputs[0])
    uvv = nodes.new("ShaderNodeCombineXYZ")
    link(lon_u.outputs[0], uvv.inputs["X"])
    link(lat_v.outputs[0], uvv.inputs["Y"])
    link(uvv.outputs[0], mask.inputs["Vector"])
    rim = kit.emission("Blue atmospheric limb", "#7FD7FF", 2.0)
    nodes, link = rim.node_tree.nodes, rim.node_tree.links.new
    facing = nodes.new("ShaderNodeLayerWeight")
    pw = nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 4.5
    link(facing.outputs["Facing"], pw.inputs[0])
    mix = nodes.new("ShaderNodeMixShader")
    link(pw.outputs[0], mix.inputs[0])
    link(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    link(nodes["Emission"].outputs[0], mix.inputs[2])
    link(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    air = kit.uv_sphere("Soft blue air around Earth", 1.032, (0, 0, 0), rim, seg=72, rings=44)
    return globe, air


def inscription(body, font, size, hues, name, core=0.0):
    """Letters of light written left to right (the trace input): the bright core facing the lens, the colour at the
    edges, and a warm gold leading edge where the light is writing, as if each stroke were drawn by a grain of
    light. Returns the text object, its power (a Value socket) and its trace (the threshold input)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    for n in list(nodes):
        nodes.remove(n)
    out = nodes.new("ShaderNodeOutputMaterial")
    em = nodes.new("ShaderNodeEmission")
    facing = nodes.new("ShaderNodeLayerWeight")
    facing.inputs["Blend"].default_value = 0.35
    tint = nodes.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.inputs["A"].default_value = tuple(mix3(kit.hex_rgb(hues[1]), kit.hex_rgb(hues[0]), core)) + (1,)
    tint.inputs["B"].default_value = kit.hex_rgb(hues[0])
    link(facing.outputs["Facing"], tint.inputs["Factor"])
    gen = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    link(gen.outputs["Generated"], sep.inputs[0])
    threshold = nodes.new("ShaderNodeMath")
    threshold.operation = "SUBTRACT"
    link(sep.outputs["X"], threshold.inputs[1])
    feather = nodes.new("ShaderNodeMapRange")
    feather.inputs["From Max"].default_value = .10
    link(threshold.outputs[0], feather.inputs["Value"])
    near = nodes.new("ShaderNodeMath")
    near.operation = "SUBTRACT"
    near.inputs[1].default_value = 0.05
    link(threshold.outputs[0], near.inputs[0])
    dist = nodes.new("ShaderNodeMath")
    dist.operation = "ABSOLUTE"
    link(near.outputs[0], dist.inputs[0])
    band = nodes.new("ShaderNodeMapRange")
    band.inputs["From Min"].default_value = 0.0
    band.inputs["From Max"].default_value = 0.06
    band.inputs["To Min"].default_value = 1.0
    band.inputs["To Max"].default_value = 0.0
    link(dist.outputs[0], band.inputs["Value"])
    gold = nodes.new("ShaderNodeMix")
    gold.data_type = "RGBA"
    gold.inputs["B"].default_value = kit.hex_rgb("#FFD58A")
    link(tint.outputs["Result"], gold.inputs["A"])
    edge = nodes.new("ShaderNodeMath")
    edge.operation = "MULTIPLY"
    edge.inputs[1].default_value = 0.85
    link(band.outputs[0], edge.inputs[0])
    link(edge.outputs[0], gold.inputs["Factor"])
    link(gold.outputs["Result"], em.inputs["Color"])
    power = nodes.new("ShaderNodeValue")
    power.name = power.label = "Power"
    boost = nodes.new("ShaderNodeMath")
    boost.operation = "MULTIPLY_ADD"
    boost.inputs[1].default_value = 1.4
    boost.inputs[2].default_value = 1.0
    link(band.outputs[0], boost.inputs[0])
    lit = nodes.new("ShaderNodeMath")
    lit.operation = "MULTIPLY"
    link(power.outputs[0], lit.inputs[0])
    link(boost.outputs[0], lit.inputs[1])
    strength = nodes.new("ShaderNodeMath")              # masked by the reveal, so the glow pass follows the writing
    strength.operation = "MULTIPLY"
    link(lit.outputs[0], strength.inputs[0])
    link(feather.outputs[0], strength.inputs[1])
    link(strength.outputs[0], em.inputs["Strength"])
    reveal = nodes.new("ShaderNodeMixShader")
    link(feather.outputs[0], reveal.inputs[0])
    link(nodes.new("ShaderNodeBsdfTransparent").outputs[0], reveal.inputs[1])
    link(em.outputs[0], reveal.inputs[2])
    link(reveal.outputs[0], out.inputs["Surface"])
    text = kit.lit_text(body, (0, 0, 0), size, mat, font=font, extrude=.004, bevel=0.0008, name=name)
    return text, power.outputs[0], threshold.inputs[0], mat


def inverse_ss(y):
    """u with smoothstep(u) = y (0..1)."""
    u = np.linspace(0, 1, 401)
    return np.interp(np.clip(y, 0, 1), u * u * (3 - 2 * u), u)


# --------------------------------------------------------------------------------------------- the film
class Film:
    def __init__(self, samples):
        self.depth_composite = False
        self.sc = sc = bpy.context.scene
        rng = random.Random(606)
        self.cam = kit.camera((0, -14, 1.6), (0, 6, 0.9), lens=30, fstop=4.0)
        self.cam.data.clip_start = 0.02
        self.powers = {}
        self.build_sky(sc)
        self.build_ground(rng)
        self.build_wheat(rng)
        self.build_furrow(rng)
        self.build_clearing(rng)
        self.build_light()
        self.build_grains()
        self.build_flowers(rng)
        self.build_words()
        self.build_glints()
        self.build_motes()
        self.planet = earth()
        for part in self.planet:
            part.hide_render = True
        self.glitter = None

    # ----------------------------------------------------------------------------------------- build: world
    def build_sky(self, sc):
        w = bpy.data.worlds.new("Morning over the valley")
        sc.world = w
        w.use_nodes = True
        N, L = w.node_tree.nodes, w.node_tree.links
        coord = N.new("ShaderNodeTexCoord")
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(coord.outputs["Generated"], sep.inputs[0])
        ramp = N.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "EASE"
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[1].position = 0.62
        ramp.color_ramp.elements.new(0.05)
        ramp.color_ramp.elements.new(0.22)
        L.new(sep.outputs["Z"], ramp.inputs["Fac"])
        dot = N.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        L.new(coord.outputs["Generated"], dot.inputs[0])
        glow = N.new("ShaderNodeMapRange")
        glow.inputs["From Min"].default_value = 0.93
        glow.inputs["From Max"].default_value = 1.0
        glow.interpolation_type = "SMOOTHERSTEP"
        L.new(dot.outputs["Value"], glow.inputs["Value"])
        halo_amt = N.new("ShaderNodeMath")
        halo_amt.operation = "MULTIPLY"
        L.new(glow.outputs[0], halo_amt.inputs[0])
        halo = N.new("ShaderNodeMix")
        halo.data_type = "RGBA"
        halo.blend_type = "ADD"
        L.new(halo_amt.outputs[0], sock(halo.inputs, "Factor"))
        L.new(ramp.outputs[0], sock(halo.inputs, "A"))
        sock(halo.inputs, "B").default_value = kit.hex_rgb("#FFB878")
        bg = N["Background"]
        L.new(sock(halo.outputs, "Result"), bg.inputs["Color"])
        self.ramp = ramp.color_ramp
        self.sun_vec = dot.inputs[1]
        self.halo_color = sock(halo.inputs, "B")
        self.halo_amount = halo_amt.inputs[1]
        self.sky_power = bg.inputs["Strength"]

    def ground_material(self):
        """Dark soil where the work is, the far wheat's warm carpet with fine stripes along the wind beyond, and the
        track a little lighter."""
        mat = kit.principled("Valley ground", "#3B2A20", rough=0.82, bump=0.5, bump_scale=38, noise=0.35,
                             noise_scale=14)
        nt = mat.node_tree
        N, L = nt.nodes, nt.links
        b = N["Principled BSDF"]
        soil = b.inputs["Base Color"].links[0].from_socket
        geo = N.new("ShaderNodeNewGeometry")
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])

        def m(op, a, b_=None):
            n = N.new("ShaderNodeMath")
            n.operation = op
            for s, v in zip(n.inputs, (a, b_)):
                if v is None:
                    continue
                if isinstance(v, bpy.types.NodeSocket):
                    L.new(v, s)
                else:
                    s.default_value = v
            return n.outputs[0]

        def rng_(v, a, b_):
            n = N.new("ShaderNodeMapRange")
            n.interpolation_type = "SMOOTHSTEP"
            n.inputs["From Min"].default_value = a
            n.inputs["From Max"].default_value = b_
            L.new(v, n.inputs["Value"])
            return n.outputs[0]

        far = m("MAXIMUM", rng_(m("ABSOLUTE", sep.outputs[0]), 13.0, 17.0), rng_(sep.outputs[1], 27.0, 31.0))
        wave = N.new("ShaderNodeTexWave")
        wave.inputs["Scale"].default_value = 1.6
        wave.inputs["Distortion"].default_value = 4.0
        wave.inputs["Detail"].default_value = 3.0
        L.new(geo.outputs["Position"], wave.inputs["Vector"])
        carpet = N.new("ShaderNodeMix")
        carpet.data_type = "RGBA"
        carpet.inputs["A"].default_value = kit.hex_rgb("#A57A3A")
        carpet.inputs["B"].default_value = kit.hex_rgb("#CBA05A")
        L.new(wave.outputs["Fac"], carpet.inputs["Factor"])
        track = m("MULTIPLY", m("MULTIPLY", m("GREATER_THAN", sep.outputs[0], TRACK[0]),
                                m("LESS_THAN", sep.outputs[0], TRACK[1])),
                  m("MULTIPLY", m("GREATER_THAN", sep.outputs[1], TRACK[2]),
                    m("LESS_THAN", sep.outputs[1], CLEARING[1])))
        lighter = N.new("ShaderNodeMix")
        lighter.data_type = "RGBA"
        L.new(soil, lighter.inputs["A"])
        lighter.inputs["B"].default_value = kit.hex_rgb("#58402F")
        L.new(m("MULTIPLY", track, 0.7), lighter.inputs["Factor"])
        mix = N.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        L.new(lighter.outputs["Result"], mix.inputs["A"])
        L.new(carpet.outputs["Result"], mix.inputs["B"])
        L.new(far, mix.inputs["Factor"])
        L.new(mix.outputs["Result"], b.inputs["Base Color"])
        return mat

    def build_ground(self, rng):
        gmat = self.ground_material()
        # the field's ground (a hole where the finer furrow lies)
        verts, faces, xs, ys, nx = grid((-20, 20, -24, 40), 0.5, ground)
        keep = []
        for j in range(len(ys) - 1):
            for i in range(nx - 1):
                cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
                if -0.5 < cx < 0.5 and -14 < cy < 12:
                    continue
                keep.append(faces[j * (nx - 1) + i])
        kit.mesh_obj("Field ground", verts, keep, gmat, smooth=True)
        verts, faces, xs, ys, nx = grid((-260, 260, -60, 260), 4.0, ground)
        keep = []
        for j in range(len(ys) - 1):
            for i in range(nx - 1):
                cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
                if -20 < cx < 20 and -24 < cy < 40:
                    continue
                keep.append(faces[j * (nx - 1) + i])
        kit.mesh_obj("Valley", verts, keep, gmat, smooth=True)
        # the furrow, finer, with its trench
        soil = kit.principled("Furrow soil", "#3B2A20", rough=0.82, bump=0.6, bump_scale=38, noise=0.35,
                              noise_scale=14)
        nxs, nys = np.linspace(-0.5, 0.5, 101), np.linspace(-14, 12, 521)
        verts = [(x, y, furrow_z(x, y)) for y in nys for x in nxs]
        nx = len(nxs)
        faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(len(nys) - 1)
                 for i in range(nx - 1)]
        self.furrow = kit.mesh_obj("The bare furrow", verts, faces, soil, smooth=True)
        wet = kit.principled("Wet trench soil", "#2C1F18", rough=0.66, bump=0.4, bump_scale=60)
        self.furrow.data.materials.append(wet)
        mats = [1 if abs(np.mean([verts[k][0] for k in f]) - TRENCH_X) < 0.035 else 0 for f in faces]
        self.furrow.data.polygons.foreach_set("material_index", mats)
        cv, cf = clods(rng)
        kit.mesh_obj("Soil clods along the furrow", cv, cf, soil, smooth=True)
        # the far ridges
        self.ridges = []
        for k, (dist, height, color, top) in enumerate(ridge_tops()):
            n = len(top)
            verts = [tuple(p) for p in top] + [(p[0], p[1], -24) for p in top]
            faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
            mat = kit.principled("Far ridge %d" % k, color, rough=0.9, emit="#332B55", emit_strength=0.1)
            self.ridges.append(mat.node_tree.nodes["Principled BSDF"])
            kit.mesh_obj("Far ridge %d" % k, verts, faces, mat, smooth=True)

    def build_wheat(self, rng):
        self.ripe = []
        straw = straw_material("Straw", self.ripe)
        awn = straw_material("Awns", self.ripe, awn=True)
        dew = dew_material()
        leaf = kit.principled("Wheat leaf", "#B7A060", rough=0.55, sss=0.2)
        leaf.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.2
        self.straw_mats = [straw, awn, dew, leaf]

        def ear_obj(name, r, detail, awns=True, upright=False, dew_n=0, h=None, mats=None):
            vf, m, hh = wheat_ear(r, detail, awns, upright, dew_n, h)
            ob = kit.mesh_obj(name, vf[0], vf[1], None, smooth=True)
            for mat in (mats or self.straw_mats):
                ob.data.materials.append(mat)
            ob.data.polygons.foreach_set("material_index", m)
            return ob, hh

        near = [ear_obj("Ear %d" % i, rng, 0.7)[0] for i in range(4)]
        far = [ear_obj("Far ear %d" % i, rng, 0.45, awns=False)[0] for i in range(3)]

        def near_keep(g):
            cut = g.m("MAXIMUM", g.inside(*FURROW), g.inside(*TRACK))
            cut = g.m("MAXIMUM", cut, g.inside(*RESPECT_LANE))
            cut = g.m("MAXIMUM", cut, g.circle(*WORD_BAY))
            cut = g.m("MAXIMUM", cut, g.circle(*CLEARING))
            cut = g.m("MAXIMUM", cut, g.circle(HERO_FOOT[0], HERO_FOOT[1], 0.13))
            return g.m("MULTIPLY", g.m("SUBTRACT", 1.0, cut), g.ss(g.Y, 26.0, 32.0, 1.0, 0.0))

        def far_keep(g):
            return g.m("MAXIMUM", g.ss(g.Y, 24.0, 32.0), g.ss(g.m("ABSOLUTE", g.X), 15.0, 18.0))

        self.fields = []
        self.fields.append(field("Near wheat", near, (-16, 16, -18, 32), 1.0, 70.0, 11, self.cam, (0.9, 1.1),
                                 near_keep)[1])
        self.fields.append(field("Far wheat", far, (-40, 40, -30, 100), 2.0, 12.0, 12, None, (1.0, 1.35),
                                 far_keep)[1])

        # the hero ear bowing over the furrow, at full detail with its dew
        self.hero, h = ear_obj("The ear that gives the first grain", random.Random(7), 1.6, upright=True, dew_n=90,
                               h=0.97)
        self.hero.location = (HERO_FOOT[0], HERO_FOOT[1], 0.0)
        self.hero_bend = Bend(self.hero, h)
        self.hero_dew = np.where(np.array([p.material_index for p in self.hero.data.polygons]) == 2)[0]
        poly_v = [tuple(p.vertices) for p in self.hero.data.polygons]
        self.hero_dew_verts = np.array(sorted({poly_v[i][0] for i in self.hero_dew}))
        self.hero_head_verts = np.where(self.hero_bend.rest[:, 2] > h + 0.01)[0]
        # the spikelet the grain leaves from: the lowest lemma vertex on the bowed side
        self.grain_vert = int(self.hero_head_verts[np.argmin(self.hero_bend.rest[self.hero_head_verts, 2])])

        # the listening row: 40 ripe heads at full detail along y = 24.6, bowing toward the words
        self.row = []
        r2 = random.Random(24)
        for i in range(40):
            x = RESPECT_ROW[0] + (RESPECT_ROW[1] - RESPECT_ROW[0]) * (i + 0.5) / 40 + r2.uniform(-0.03, 0.03)
            y = RESPECT_ROW[2] + r2.uniform(-0.05, 0.05)
            ob, hh = ear_obj("Respect row ear %d" % i, r2, 1.15, upright=True, dew_n=8, h=r2.uniform(0.98, 1.1))
            ob.location = (x, y, 0.0)
            self.row.append((ob, Bend(ob, hh), x, r2.uniform(0.85, 1.15), r2.uniform(0, 6.28)))

    def build_furrow(self, rng):
        # the young shoots along the trench: they grow from where the grain fell outward, then ripen into ears
        young = straw_material("Young wheat", self.ripe)
        self.young = self.ripe[-1]
        blades = kit.mesh_obj("Shoot blades", *shoot_blades(rng), young, smooth=True)
        vf, m, _h = wheat_ear(rng, 0.7)
        ear = kit.mesh_obj("Shoot ear", vf[0], vf[1], None, smooth=True)
        for mat in (young, young, young, young):
            ear.data.materials.append(mat)
        ear.data.polygons.foreach_set("material_index", m)
        pts, t0s, yaws = [], [], []
        for k in range(600):
            y = -14 + 26 * (k + rng.random()) / 600
            x = TRENCH_X + rng.uniform(-0.018, 0.018)
            if math.hypot(x - G.x, y - G.y) < 0.03:
                continue
            pts.append((x, y, TRENCH_Z))
            t0s.append(47.0 + min(4.0, 0.25 * abs(y - G.y)) + rng.uniform(0, 0.6))
            yaws.append(rng.uniform(-3.14, 3.14))
        pts.append((G.x, G.y, TRENCH_Z))
        t0s.append(51.5)
        yaws.append(0.4)
        obj = kit.mesh_obj("Shoots along the trench", pts, [], None)
        for name, vals in (("t0", t0s), ("yaw", yaws)):
            a = obj.data.attributes.new(name, "FLOAT", "POINT")
            a.data.foreach_set("value", vals)
        g = GN(obj, "Shoots along the trench")
        pts_s = g.delete(g.gin, g.near_camera(self.cam, 0.6, top=0.4))
        t0 = g.attr("t0")
        yaw = g.attr("yaw")
        sway = g.m("MULTIPLY", g.m("SINE", g.m("MULTIPLY_ADD", g.time, 1.1, g.m("MULTIPLY", g.Y, 3.0))), 0.05)
        rot = g.vec(sway, g.m("MULTIPLY", sway, 0.6), yaw)
        blade_s = g.ss(g.time, t0, g.m("ADD", t0, 7.0))
        coll_b = hide_proto([blades], "Shoot blades proto")
        coll_e = hide_proto([ear], "Shoot ear proto")
        b_inst = g.instance(pts_s, coll_b, 0, rot, blade_s)
        ear_s = g.m("MULTIPLY", g.ss(g.time, g.m("ADD", t0, 6.5), g.m("ADD", 66.0, g.m("MULTIPLY", g.m(
            "SUBTRACT", t0, 47.0), 0.4))), 0.92)
        e_inst = g.instance(pts_s, coll_e, 0, rot, ear_s)
        join = g.N.new("GeometryNodeJoinGeometry")
        g.L.new(e_inst, join.inputs[0])
        g.L.new(b_inst, join.inputs[0])
        g.L.new(join.outputs[0], g.gout)

        # the first sprout where the grain fell
        green = kit.principled("Coleoptile", "#C9D69A", rough=0.5, sss=0.3)
        leafm = kit.principled("First leaf", "#7FA650", rough=0.5, sss=0.25)
        (cv, cf), (lv, lf) = sprout_parts()
        self.coleoptile = kit.mesh_obj("Coleoptile", cv, cf, green, smooth=True)
        self.first_leaf = kit.mesh_obj("First leaf", lv, lf, leafm, smooth=True)
        for ob in (self.coleoptile, self.first_leaf):
            ob.location = (G.x, G.y, TRENCH_Z)
            ob.hide_render = True

        # the soil's ring of light where the grain lands
        n = 128
        verts, fade = [], []
        for r, a in ((0.55, 0.0), (0.8, 1.0), (1.0, 0.0)):
            for k in range(n):
                verts.append((r * math.cos(k * math.tau / n), r * math.sin(k * math.tau / n), 0.0))
                fade.append(a)
        faces = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(2)
                 for k in range(n)]
        mat = bpy.data.materials.new("Soil glow ring")
        mat.use_nodes = True
        nt = mat.node_tree
        for x in list(nt.nodes):
            nt.nodes.remove(x)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = kit.hex_rgb("#F2B25E")
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "fade"
        mixs = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(at.outputs["Fac"], mixs.inputs[0])
        nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], mixs.inputs[1])
        nt.links.new(em.outputs[0], mixs.inputs[2])
        nt.links.new(mixs.outputs[0], out.inputs["Surface"])
        self.ring = kit.mesh_obj("Soil glow ring", verts, faces, mat)
        a = self.ring.data.attributes.new("fade", "FLOAT", "POINT")
        a.data.foreach_set("value", fade)
        self.ring_unit = np.array(verts)
        self.ring_mat = mat
        self.powers["ring"] = power_node(mat)
        self.ring.hide_render = True

        # the falling grain (its own material: the hero glint while it falls)
        kv, kf = kernel_template()
        self.grain_mat, self.powers["grain"] = glow_mat("The first grain", "#D7A45A", "#F2A640", 0.0)
        self.grain = kit.mesh_obj("The first grain", [tuple(v) for v in kv], kf, self.grain_mat, smooth=True)
        self.grain.scale = (0.0025,) * 3

    def build_clearing(self, rng):
        r = random.Random(1430)
        self.rim = []
        cx, cy, cr = CLEARING
        angles = [a for a in np.linspace(-0.6, math.pi + 0.6, 24)]
        for i, a in enumerate(angles):
            a += r.uniform(-0.04, 0.04)
            x, y = cx + cr * math.cos(a), cy + cr * math.sin(a)
            vf, m, hh = wheat_ear(r, 1.0, upright=True, h=r.uniform(1.05, 1.25))
            ob = kit.mesh_obj("Rim stalk %d" % i, vf[0], vf[1], None, smooth=True)
            for mat in self.straw_mats:
                ob.data.materials.append(mat)
            ob.data.polygons.foreach_set("material_index", m)
            ob.location = (x, y, 0.0)
            inward = math.atan2(cx - x, cy - y)
            Bend(ob, hh).pose(0.45, inward + math.pi)            # ripe heads nod outward at rest
            self.rim.append(dict(ob=ob, x=x, y=y, h=hh, inward=inward, lean=math.radians(r.uniform(12, 18)),
                                 phase=r.uniform(0, 6.28)))
        leaf = kit.principled("Seedling leaf", "#7FB04E", rough=0.5, sss=0.3)
        self.seedling = kit.mesh_obj("The late seedling", *seedling_mesh(), leaf, smooth=True)
        self.seedling.location = (SEEDLING[0], SEEDLING[1], 0.0)

    def build_light(self):
        self.sun_disc_mat = kit.emission("Morning sun", "#FFC77A", 10.0)
        self.powers["sun"] = power_node(self.sun_disc_mat)
        self.sun_disc = kit.uv_sphere("Morning sun", 9.0, (0, 900, 0), self.sun_disc_mat, seg=32, rings=16)
        self.sun = kit.sun((0, -1, -0.1), "#FFC98A", 0.0, 1.2, "Sun light")
        self.fill = kit.sun((0.35, 0.25, -1.0), "#93A0E8", 0.5, 40.0, "Blue hour sky fill")
        self.rim_light = kit.area((0.4, 3.5, 1.4), (-0.35, 0.42, 0.88), "#B9B2F0", 0.0, 1.6, "Rim on the ear")
        self.rim_light.visible_camera = False
        self.rim_light.visible_volume_scatter = False
        # a soft cool key from the camera's side so the ear's spikelets read in the close-up
        self.key_light = kit.area((-0.05, -0.35, 1.35), (-0.33, 0.45, 0.9), "#AEB8F2", 0.0, 0.9, "Key on the ear")
        self.key_light.visible_camera = False
        self.key_light.visible_volume_scatter = False
        # both light only the hero ear and its grain (light linking), so the field around it stays in the blue hour
        hero_only = bpy.data.collections.new("Lit by the ear's rim and key")
        for ob in (self.hero, self.grain):
            hero_only.objects.link(ob)
        for lamp in (self.rim_light, self.key_light):
            lamp.light_linking.receiver_collection = hero_only
        # the late seedling stands in the shade of the tall stalks: a small warm light finds it (only it)
        self.seed_light = kit.area((4.0, 12.9, 0.75), (SEEDLING[0], SEEDLING[1], 0.12), "#FFD9B0", 0.0, 0.6,
                                   "Light on the seedling")
        self.seed_light.visible_camera = False
        self.seed_light.visible_volume_scatter = False
        seed_only = bpy.data.collections.new("Lit by the seedling's light")
        seed_only.objects.link(self.seedling)
        self.seed_light.light_linking.receiver_collection = seed_only
        self.mist = kit.mist_volume("Morning haze", (60, 70, 3.2), (0, 18, 1.0), density=0.012,
                                    color=kit.hex_rgb("#E3D2E8"))
        vol = self.mist.data.materials[0].node_tree.nodes.get("Principled Volume")
        self.mist_density, self.mist_color = vol.inputs["Density"], vol.inputs["Color"]

    # ----------------------------------------------------------------------------------------- build: grains of light
    def build_grains(self):
        """Every small grain of light in one mesh (positions set per frame): the soil sparks that settle into
        CONCESSION, the pink-gold grains the rim stalks pour into CONSIDERATION, the two currents (gold and rose) and
        the swirl that becomes the grain globe."""
        rng = np.random.default_rng(6060)
        self.kv, kf = kernel_template()
        groups = [("sparks", 120), ("pink", 260), ("gold", 900), ("rose", 900), ("globe", 300)]
        mats = []

        def add(name, base, emit, strength):
            mat, power = glow_mat("Grain of light: " + name, base, emit, strength)
            mats.append(mat)
            self.powers["k " + name] = power
            return len(mats) - 1

        gold_a, gold_b = add("gold a", "#E8C27A", "#F2A640", 2.6), add("gold b", "#E8C27A", "#FFAF4C", 2.4)
        rose_a, rose_b = add("rose a", "#E8B0C0", "#FF56AA", 2.4), add("rose b", "#E8B0C0", "#EE62A6", 2.2)
        nine = [add("nine %d" % i, "#E8C27A", GLOW9[i], 2.2) for i in range(9)]
        spark = add("spark", "#E8C27A", "#F2B25E", 2.0)
        pink = add("pink gold", "#F0C0A0", "#FF8AB0", 2.0)
        self.grain_mats = mats
        self.k_slices, mat_of = {}, []
        start = 0
        for name, n in groups:
            self.k_slices[name] = slice(start, start + n)
            for i in range(n):
                if name == "sparks":
                    mat_of.append(spark)
                elif name == "pink":
                    mat_of.append(pink if i % 3 else gold_a)
                elif i % 7 == 6:
                    mat_of.append(nine[(i // 7) % 9])
                elif name == "gold":
                    mat_of.append(gold_a if i % 2 else gold_b)
                elif name == "rose":
                    mat_of.append(rose_a if i % 2 else rose_b)
                else:
                    mat_of.append(gold_a if i % 3 else gold_b)
            start += n
        self.K = start
        nv = len(self.kv)
        faces = [tuple(k * nv + i for i in f) for k in range(self.K) for f in kf]
        verts = np.zeros((self.K * nv, 3))
        verts[:, 2] = -50
        self.kernels = kit.mesh_obj("Grains of light", [tuple(v) for v in verts], faces, None, smooth=True)
        for mat in mats:
            self.kernels.data.materials.append(mat)
        self.kernels.data.polygons.foreach_set("material_index", [mat_of[i // len(kf)] for i in range(len(faces))])
        K = self.K
        self.k_rot0 = rng.uniform(0, math.tau, (K, 3))
        self.k_spin = rng.uniform(-1.2, 1.2, (K, 3))
        self.k_rand = rng.random((K, 6))

        # the currents' own geometry: each grain's place along its loop, across its ribbon, its seed in the field and
        # its turn to rise (groups 0.28 s apart, Song 3's staggered arrivals)
        for name, side in (("gold", -1), ("rose", 1)):
            s = self.k_slices[name]
            n = s.stop - s.start
            r = self.k_rand[s]
            self.__dict__["c_" + name] = dict(
                u0=(np.arange(n) / n + 0.004 * r[:, 0]) % 1.0, w=(r[:, 1] - 0.5) * 0.7,
                seed=np.column_stack((side * (0.5 + 8.0 * r[:, 2]) + (1.0 if side < 0 else 0.0),
                                      16.0 + 16.0 * r[:, 3], np.full(n, 1.05))),
                te=104.88 + 0.28 * np.floor(r[:, 4] * 22) + 0.1 * r[:, 5], side=side,
                slot=np.argsort(np.argsort(r[:, 0])))
        n_out = 585
        g_rng = random.Random(5)
        self.heart_xy = {}
        for side, name in ((0, "gold"), (1, "rose")):
            xy = np.vstack((heart_outline(side, n_out), heart_fill(side, 900 - n_out, g_rng)))
            order = self.__dict__["c_" + name]["slot"]
            self.heart_xy[name] = xy[order]
            # each grain leaves its current in turn: outline from the tip first, then the fill
            rank = np.where(order < n_out, order / n_out * 0.75, 0.75 + (order - n_out) / (900 - n_out) * 0.25)
            self.__dict__["c_" + name]["depart"] = 118.4 + 5.5 * rank
        s = self.k_slices["globe"]
        n = s.stop - s.start
        gi = np.arange(n) + 0.5
        phi = np.arccos(1 - 2 * gi / n)
        th = math.pi * (1 + 5 ** 0.5) * gi
        self.globe_dir = np.column_stack((np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)))
        r = self.k_rand[s]
        self.globe_te = 104.88 + 0.28 * np.floor(r[:, 4] * 22) + 0.1 * r[:, 5]
        self.globe_seed = np.column_stack((-3.0 + 6.0 * r[:, 2], 18.0 + 12.0 * r[:, 3], np.full(n, 1.05)))
        self.globe_depart = GLOBE_FORM[0] + (GLOBE_FORM[1] - GLOBE_FORM[0] - 1.6) * r[:, 0]

    def build_flowers(self, rng):
        """About 900 cornfield flowers, one kind for each expression's colour, instanced; each opens over 1.2 s when
        the grains of light pass (bridge), the nearest the clearing first."""
        protos = []
        green = kit.principled("Flower stem", "#5E8A3A", rough=0.6)
        for i, spec in enumerate(FLOWERS):
            key = spec[0]
            petal = kit.principled("Petals: " + spec[1], SITE[key], rough=0.5, sss=0.2, emit=SITE[key],
                                   emit_strength=0.25)
            centre = kit.principled("Flower centre: " + spec[1], spec[7], rough=0.6)
            (v, f), m = flower_mesh(spec, rng)
            ob = kit.mesh_obj("Flower " + spec[1], v, f, None, smooth=True)
            for mat in (petal, centre, green):
                ob.data.materials.append(mat)
            ob.data.polygons.foreach_set("material_index", m)
            protos.append(ob)
        pts, kind, t_open, yaw = [], [], [], []

        big = []

        def put(x, y, z, b=1.0):
            pts.append((x, y, z))
            big.append(b)
            kind.append(len(pts) % 9)
            yaw.append(rng.uniform(-3.1, 3.1))

        for _ in range(300):                          # the furrow's edges
            side = rng.choice((-1, 1))
            put(side * rng.uniform(0.44, 0.6), rng.uniform(-6.0, 11.8), rng.uniform(0.26, 0.55))
        for _ in range(120):                          # the track's edges
            side = rng.choice((TRACK[0] - 0.05, TRACK[1] + 0.05))
            put(side + rng.uniform(-0.06, 0.06), rng.uniform(3.2, 13.0), rng.uniform(0.3, 0.6))
        for _ in range(60):                           # round the clearing
            a = rng.uniform(-0.6, math.pi + 0.6)
            put(CLEARING[0] + 1.35 * math.cos(a), CLEARING[1] + 1.35 * math.sin(a), rng.uniform(0.35, 0.7))
        for _ in range(420):                          # peeking above the wheat ahead of the rising camera
            x, y = rng.uniform(-8.0, 10.0), rng.uniform(12.0, 34.0)
            if math.hypot(x - CLEARING[0], y - CLEARING[1]) < 1.7 or RESPECT_LANE[0] < x < RESPECT_LANE[1] and \
                    RESPECT_LANE[2] < y < RESPECT_LANE[3]:
                continue
            put(x, y, rng.uniform(1.06, 1.24), rng.uniform(2.2, 3.2))   # seen from the rising camera
        order = np.argsort([math.hypot(p[0] - CLEARING[0], p[1] - CLEARING[1]) for p in pts])
        rank = np.empty(len(pts))
        rank[order] = np.arange(len(pts)) / len(pts)
        t_open = list(105.1 + 0.28 * np.floor(rank * 40) + 0.2 * np.array([rng.random() for _ in pts]))
        obj = kit.mesh_obj("Cornfield flowers", pts, [], None)
        for name, vals, dt in (("kind", kind, "INT"), ("t_open", t_open, "FLOAT"), ("yaw", yaw, "FLOAT"),
                               ("big", big, "FLOAT")):
            a = obj.data.attributes.new(name, dt, "POINT")
            a.data.foreach_set("value", vals)
        g = GN(obj, "Cornfield flowers")
        pts_s = g.delete(g.gin, g.m("MAXIMUM", g.near_camera(self.cam, 0.6, top=0.0),
                                    g.m("LESS_THAN", g.time, g.m("SUBTRACT", g.attr("t_open"), 0.05))))
        o = g.m("MULTIPLY", g.ss(g.time, g.attr("t_open"), g.m("ADD", g.attr("t_open"), 1.2)), g.attr("big"))
        sway = g.m("MULTIPLY", g.m("SINE", g.m("MULTIPLY_ADD", g.time, 0.9, g.m("MULTIPLY", g.X, 2.3))), 0.06)
        rot = g.vec(sway, g.m("MULTIPLY", sway, -0.5), g.attr("yaw"))
        scale = g.vec(g.m("MAXIMUM", o, 0.001), g.m("MAXIMUM", o, 0.001), g.m("MAXIMUM", g.m(
            "MULTIPLY", g.attr("big"), g.m("MULTIPLY_ADD", o, 0.6, 0.4)), 0.001))
        inst = g.instance(pts_s, hide_proto(protos, "Flower kinds"), g.attr("kind", "INT"), rot, scale)
        g.L.new(inst, g.gout)

    # ----------------------------------------------------------------------------------------- build: the words
    def build_words(self):
        """Each word in its own colour, written in light in the world (plan 5): the name in Jost 500 spaced, a fine
        gold rule drawn out from the centre, the campaign's phrase in Cormorant Garamond italic (one line at a time),
        and the meaning line in Cormorant Garamond 500."""
        self.words = []
        for w in WORDS:
            base = Vector((w["at"][0], w["at"][1], 0.0))
            cam = Vector(w["cam"])
            yaw = math.atan2(cam.x - base.x, -(cam.y - base.y))
            (zn, zp, zm), (sn, sp, sm) = w["z"], w["sizes"]
            parts = []
            lines = w["lines"]
            p0, p1 = w["phrase"]
            n = len(lines)
            span = (p1 - p0) / n
            items = [(w["key"].upper(), "jost-latin-500-normal.ttf", sn, zn, w["name_in"], 1.5, "name")]
            for k, line in enumerate(lines):
                z = zp + (0.5 * (n - 1) - k) * sp * 1.12
                items.append((line, "cormorant-garamond-latin-600-italic.ttf", sp, z, p0 + k * span, span, "phrase"))
            items.append((w["meaning"], "cormorant-garamond-latin-500-normal.ttf", sm, zm, w["meaning_in"][0],
                          w["meaning_in"][1] - w["meaning_in"][0], "meaning"))
            for body, font, size, z, t0, dur, kind in items:
                ob, power, trace, mat = inscription(body, font, size, w["hues"], f"{w['key']} {kind} {len(parts)}",
                                                   core=DAY_CORE[w["key"]])
                ob.data.space_character = 1.25 if kind == "name" else 1.0
                ob.location = (base.x, base.y, z)
                ob.rotation_euler = (math.radians(84), 0, yaw)
                ob.hide_render = True
                parts.append(dict(ob=ob, power=power, trace=trace, mat=mat, z=z, t0=t0, dur=dur, kind=kind,
                                  size=size))
            # the fine gold rule between the name and the phrase
            rz = zn - sn * 0.62
            curve = bpy.data.curves.new(w["key"] + " rule", "CURVE")
            curve.dimensions = "3D"
            curve.bevel_depth = 0.0012 * sn / 0.08
            sp_ = curve.splines.new("POLY")
            sp_.points.add(1)
            sp_.points[0].co = (-0.5, 0, 0, 1)
            sp_.points[1].co = (0.5, 0, 0, 1)
            rule = kit.link(bpy.data.objects.new(w["key"] + " rule", curve))
            rmat = kit.emission(w["key"] + " rule light", "#FFD58A", 2.0)
            rule.data.materials.append(rmat)
            rule.location = (base.x, base.y, rz)
            rule.rotation_euler = (math.radians(84), 0, yaw)
            rule.hide_render = True
            self.powers["rule " + w["key"]] = power_node(rmat)
            self.words.append(dict(w=w, parts=parts, base=base, yaw=yaw, rule=rule, rule_z=rz, rule_w=sn * 3.2))
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        for word in self.words:
            for p in word["parts"]:
                ev = p["ob"].evaluated_get(dg)
                me = ev.to_mesh()
                co = np.array([v.co[:] for v in me.vertices])
                ev.to_mesh_clear()
                p["local"] = co
                lo, hi = co.min(axis=0), co.max(axis=0)
                p["box"] = (lo, hi)

    def letter_points(self, key, kinds, n, seed):
        """n points on the strokes of a word's lines, each with the time the trace passes it."""
        word = next(w for w in self.words if w["w"]["key"] == key)
        rng = np.random.default_rng(seed)
        cands = []
        for pi, p in enumerate(word["parts"]):
            if p["kind"] not in kinds:
                continue
            co = p["local"]
            front = co[co[:, 2] > co[:, 2].max() - 1e-4]
            lo, hi = p["box"]
            xn = (front[:, 0] - lo[0]) / max(1e-6, hi[0] - lo[0])
            when = p["t0"] + p["dur"] * inverse_ss((xn + 0.06) / 1.14)
            for c, tt in zip(front, when):
                cands.append((pi, c, tt))
        pick = rng.choice(len(cands), n, replace=len(cands) < n)
        return [cands[i] for i in pick], word

    def build_glints(self):
        """Four-point star glints on dew (and, in the wide shots, on the wheat ahead): 3 to 6 at a time in the
        nine colours, slot 0 the one hero glint."""
        verts = [(0, 0, 0)]
        faces = []
        pts = 16
        for k in range(pts):
            a = k * math.tau / pts
            r = 1.0 if k % 4 == 0 else (0.16 if k % 2 == 0 else 0.1)
            verts.append((r * math.cos(a), r * math.sin(a), 0))
        for k in range(pts):
            faces.append((0, 1 + k, 1 + (k + 1) % pts))
        self.glints = []
        for k in range(6):
            mat = kit.emission("Dew glint %d" % k, GLOW9[k], 8.0)
            ob = kit.mesh_obj("Dew glint %d" % k, verts, faces, mat)
            ob.hide_render = True
            self.glints.append(dict(ob=ob, mat=mat, color=mat.node_tree.nodes["Emission"].inputs["Color"]))
            self.powers["glint %d" % k] = power_node(mat)

    def build_motes(self):
        """Pollen motes in the haze, warm white, then gold, each on its own slow heading with a slow sway (0k),
        dense where the camera reads closely."""
        from particles import Field

        self.motes = []
        zones = [("Dawn pollen over the field", 700, ((-6, -14, 0.6), (10, 2, 3.4))),
                 ("Dawn pollen in the furrow", 500, ((-1.5, -2.6, 0.05), (1.5, 3.2, 1.4))),
                 ("Pollen by the listening row", 400, ((-6.2, 20.0, 0.9), (-0.8, 25.6, 2.6))),
                 ("Pollen in the clearing", 400, ((2.6, 10.8, 0.1), (5.6, 16.6, 1.7)))]
        for k, (name, n, box) in enumerate(zones):
            f = Field(name, count=n, bounds=box, sizes=(0.0012, 0.006), speed=(0.03, 0.12), kinds=("glitter",),
                      seed=600 + k, emission=0.9)
            mats = [m for m in bpy.data.materials if m.name.startswith(name + " glitter")]
            self.motes.append((f, mats))
            self.guard(f)

    def guard(self, f):
        """Keep a particle Field clear of the lens and of the sight line to a word being read (clear_view for the
        Geometry Nodes particles)."""
        tree = f.modifier.node_group
        setp = next(n for n in tree.nodes if n.bl_idname == "GeometryNodeSetPosition")
        inst = next(n for n in tree.nodes if n.bl_idname == "GeometryNodeInstanceOnPoints")
        N, L = tree.nodes, tree.links

        def m(op, *vals):
            n = N.new("ShaderNodeMath")
            n.operation = op
            for s, v in zip(n.inputs, vals):
                if isinstance(v, bpy.types.NodeSocket):
                    L.new(v, s)
                else:
                    s.default_value = v
            return n.outputs[0]

        def vm(op, a, b):
            n = N.new("ShaderNodeVectorMath")
            n.operation = op
            L.new(a, n.inputs[0])
            L.new(b, n.inputs[1])
            return n

        info = N.new("GeometryNodeObjectInfo")
        info.inputs["Object"].default_value = self.cam
        pos = N.new("GeometryNodeInputPosition").outputs[0]
        rel = vm("SUBTRACT", pos, info.outputs["Location"]).outputs[0]
        dist = vm("LENGTH", rel, rel).outputs["Value"]
        vals = []
        word = N.new("ShaderNodeCombineXYZ")
        for k, a in enumerate("XYZ"):
            v = N.new("ShaderNodeValue")
            v.name = "Word " + a
            v.outputs[0].default_value = 0.0
            L.new(v.outputs[0], word.inputs[k])
            vals.append(v.outputs[0])
        reading = N.new("ShaderNodeValue")
        reading.name = "Reading"
        reading.outputs[0].default_value = 0.0
        wrel = vm("SUBTRACT", word.outputs[0], info.outputs["Location"]).outputs[0]
        wlen = vm("LENGTH", wrel, wrel).outputs["Value"]
        cosang = vm("DOT_PRODUCT", vm("NORMALIZE", rel, rel).outputs[0], vm("NORMALIZE", wrel, wrel).outputs[0])
        cone = m("MULTIPLY", m("MULTIPLY", m("GREATER_THAN", cosang.outputs["Value"], 0.9),
                               m("LESS_THAN", dist, m("ADD", wlen, 0.3))), reading.outputs[0])
        drop = m("MAXIMUM", m("LESS_THAN", dist, 0.55), cone)
        dele = N.new("GeometryNodeDeleteGeometry")
        L.new(setp.outputs["Geometry"], dele.inputs["Geometry"])
        L.new(drop, dele.inputs["Selection"])
        L.new(dele.outputs[0], inst.inputs["Points"])
        f.guard = (vals, reading.outputs[0])

    # ----------------------------------------------------------------------------------------------- per frame
    def frame(self, t):
        self.t = t
        d = dawn(t)
        el = sun_elevation(t)
        pastel = ss(*PASTEL, t) if self.depth_composite else 0.0
        self.pastel = pastel
        fade = 1.0 if self.depth_composite else 1 - ss(TCL + 0.4, FADE_END, t)
        self.pose_hero(t)
        self.pose_grain(t)
        self.pose_camera(t)
        self.sc.view_settings.exposure = math.log2(max(1e-4, fade))
        self.light(t, d, el, pastel)
        self.wind(t)
        self.furrow_life(t)
        self.respect_row(t)
        self.clearing(t)
        self.grains_of_light(t)
        self.place_words(t)
        self.dew_glints(t)
        self.clear_view(t)

    def resolve(self, name):
        if name == "hero_head":
            return Vector(self.hero_head)
        return Vector(self.grain.location)

    def pose_camera(self, t):
        pos, tgt, lens, fstop = cam_at(t, self.resolve)
        cam = self.cam
        cam.location = pos
        cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.data.dof.aperture_fstop = fstop
        cam.data.dof.focus_distance = max(0.25, (tgt - pos).length)
        self.view = (pos, tgt)

    # ----------------------------------------------------------------------------------------- the hero ear
    def hero_bow(self, t):
        b = 0.62 + 0.28 * ss(24.0, 31.4, t)                        # it bows lower over the furrow
        b += 0.025 * math.sin(38.0 * t) * ss(32.88, 32.95, t) * (1 - ss(33.05, 33.12, t))   # the grain loosens
        b -= 0.12 * ss(33.1, 34.4, t)                              # lighter, it lifts a little
        b += 0.04 * ss(58.14, 64.0, t)                             # ripe in the sun
        return b

    def pose_hero(self, t):
        lean = breathe(t, *HERO_FOOT, k=0.35)
        gx, gy = gust_lean(t, *HERO_FOOT)
        self.hero_bend.pose(self.hero_bow(t), HERO_HEADING, (lean[0] + 0.3 * gx, lean[1] + 0.3 * gy))
        head = self.hero_bend.world(self.hero_head_verts)
        self.hero_head = tuple(head[np.argmax(head[:, 2])])

    def pose_grain(self, t):
        """The grain: held on the ear, a small shiver as it loosens (32.9 to 33.1), a fall with a slight tumble,
        landing on the 33.68 downbeat on the trench floor, a tiny settle."""
        start = Vector(self.hero_bend.world([self.grain_vert])[0])
        g = self.grain
        if t < 33.1:
            shiver = 0.0015 * math.sin(70 * t) * ss(32.88, 32.95, t)
            g.location = start + Vector((shiver, 0, 0))
            g.rotation_euler = (1.2, 0.0, HERO_HEADING)
        elif t < 33.68:
            u = (t - 33.1) / 0.58
            p = start.lerp(G, u)
            p.z = start.z + (G.z - start.z) * u * u
            g.location = p
            g.rotation_euler = (1.2 + 5.0 * u, 1.6 * u, HERO_HEADING + 2.0 * u)
        else:
            settle = 0.0012 * math.exp(-(t - 33.68) * 9) * math.sin((t - 33.68) * 40)
            g.location = G + Vector((0, 0, abs(settle)))
            g.rotation_euler = (6.2, 1.6, HERO_HEADING + 2.0)
        glow = ss(32.85, 33.3, t) * (1 - 0.6 * ss(34.0, 37.0, t))
        self.powers["grain"].default_value = 2.4 * glow
        g.hide_render = t > 60.0

    # ----------------------------------------------------------------------------------------- light
    def light(self, t, d, el, pastel):
        lift = final_light(t)
        sky_t = [tuple(b[k] + (g[k] - b[k]) * d for k in range(4)) for b, g in zip(BLUE, GOLD)]
        for e, c, p in zip(self.ramp.elements, sky_t, PASTEL_SKY):
            c = tuple(c[k] * (1 + 0.15 * lift) for k in range(3)) + (1,)
            e.color = tuple(c[k] + (p[k] - c[k]) * pastel for k in range(4))
        sd = Vector((SUN_DIR.x * math.cos(el), SUN_DIR.y * math.cos(el), math.sin(el)))
        self.sun_vec.default_value = tuple(sd)
        self.sun_disc.location = tuple(sd * 900)
        up = ss(-0.01, 0.015, el)
        self.halo_color.default_value = tuple(mix3((0.5, 0.22, 0.25), rgb("#FFB070"), up)) + (1,)
        self.halo_amount.default_value = (0.55 + 0.25 * d) * (1 - 0.85 * pastel) * (1 - 0.6 * self.considering(t))
        self.sky_power.default_value = 0.9 + 0.35 * d + 0.12 * lift + 1.4 * pastel
        gone = ss(TCL + 1.0, TCL + 4.2, t) if self.depth_composite else 0.0
        self.powers["sun"].default_value = (10 + 14 * d) * (1 - gone)
        self.sun_disc.hide_render = gone > 0.995
        self.sun.rotation_euler = (-sd).to_track_quat("-Z", "Y").to_euler()
        self.sun.data.energy = (4.2 * ss(-0.02, 0.06, el) + 1.0 * d) * (1 + 0.15 * lift) + 1.5 * pastel
        self.sun.data.color = mix3(rgb("#FFC98A"), rgb("#FFE6CC"), pastel)
        self.fill.data.energy = 0.55 * (1 - 0.7 * d) + 0.12 + 1.0 * pastel
        self.fill.data.color = mix3(rgb("#93A0E8"), rgb("#D8DCF8"), pastel)
        swell = 1 + 0.25 * ss(28.6, 29.6, t)
        self.rim_light.data.energy = 600 * ss(20, 24, t) * (1 - ss(34, 37, t)) * swell
        self.key_light.data.energy = 30 * ss(21, 25, t) * (1 - ss(34, 37, t))
        self.seed_light.data.energy = 14 * ss(84.0, 87.0, t) * (1 - ss(104.0, 106.0, t))
        density = 0.012 - 0.001 * ss(34, 40, t) - 0.005 * ss(58, 66, t) - 0.003 * pastel
        self.mist_density.default_value = max(0.002, density)
        self.mist_color.default_value = mix3(rgb("#E3D2E8"), rgb("#FFE4CC"), d) + (1,)
        for k, b in enumerate(self.ridges):
            haze = mix3((0.20, 0.17, 0.34), (0.95, 0.62, 0.52), d)
            haze = mix3(haze, (1.4, 1.2, 1.3), pastel)
            b.inputs["Emission Color"].default_value = haze + (1,)
            b.inputs["Emission Strength"].default_value = (0.55, 0.35, 0.18)[k] * (0.4 + 0.8 * d + 0.8 * pastel)
        for v in self.ripe:
            v.default_value = 1.0
        self.young.default_value = ripeness(t)

    # ----------------------------------------------------------------------------------------- wind
    def wind(self, t):
        gs = gust_state(t)
        calm = 1 - 0.35 * ss(15.5, 16.5, t) * (1 - ss(18.5, 19.5, t))
        for ctl in self.fields:
            ctl["wind"].default_value = wind_amount(t) * calm
            for k, (front, amount, dx, dy) in enumerate(gs):
                ctl[f"front{k}"].default_value = front
                ctl[f"gust{k}"].default_value = amount
                ctl[f"dx{k}"].default_value = dx
                ctl[f"dy{k}"].default_value = dy

    # ----------------------------------------------------------------------------------------- the furrow
    def furrow_life(self, t):
        # the sprout: the coleoptile breaks the soil at 44.84 and the first leaf unrolls out of it
        grow = ss(44.84, 51.48, t)
        self.coleoptile.hide_render = grow < 0.002 or t > 70
        self.coleoptile.scale = (1.0, 1.0, max(0.001, min(1.0, grow * 2.2)))
        leaf = ss(46.6, 51.48, t)
        self.first_leaf.hide_render = leaf < 0.002 or t > 70
        self.first_leaf.scale = (leaf, leaf, max(0.001, leaf))
        self.first_leaf.rotation_euler = (0.0, -0.9 * (1 - leaf), 0.4 + 0.25 * math.sin(0.8 * t))
        # the soil's ring of light: 0 to 0.35 m from 33.68 to 35.4, fading by 37
        age = t - 33.68
        on = ss(0.0, 0.18, age) * (1 - ss(1.7, 3.3, age))
        self.ring.hide_render = on < 0.003
        if not self.ring.hide_render:
            rad = 0.35 * ss(0.0, 1.72, age) + 0.01
            p = self.ring_unit * rad
            x, y = p[:, 0] + G.x, p[:, 1] + G.y
            z = np.array([furrow_z(a, b) if abs(a) < 0.5 else 0.0 for a, b in zip(x, y)]) + 0.0025
            self.ring.data.vertices.foreach_set("co", np.column_stack((x, y, z)).ravel())
            self.ring.data.update()
            self.powers["ring"].default_value = 3.0 * on * (1 + 0.4 * beat(t))

    # ----------------------------------------------------------------------------------------- Respect
    def row_wave(self, t, x):
        """The listening row: one slow wave of bowing along the row in every bar from 69.26, the deepest bow held
        through the Amen (80.64 to 82.34), and on the title line (82.38) every head rises together."""
        bars = [b for b in DOWNBEATS if 69.0 < b < 80.5]
        wave = 0.0
        for b0, b1 in zip(bars, bars[1:] + [82.62]):
            if b0 - 0.6 <= t < b1 + 0.6:
                p = (t - b0) / (b1 - b0)
                xw = -6.6 + 6.0 * p
                wave = max(wave, math.exp(-((x - xw) / 0.9) ** 2) * ss(b0 - 0.6, b0 + 0.4, t))
        amen = ss(80.4, 81.0, t)
        wave = wave * (1 - amen) + amen
        rise = ss(82.38, 83.1, t)
        return wave * (1 - rise), rise

    def respect_row(self, t):
        if not 60.0 < t < 92.0:
            for ob, *_ in self.row:
                ob.hide_render = not (55.0 < t < 100.0)
            if not 55.0 < t < 100.0:
                return
        for ob, bend, x, k, ph in self.row:
            ob.hide_render = False
            wave, rise = self.row_wave(t, x)
            bow = (0.78 + 0.34 * wave) * k * (1 - 0.6 * rise)
            lean = breathe(t, x, RESPECT_ROW[2], k=0.5)
            bend.pose(bow, math.pi, lean)

    # ----------------------------------------------------------------------------------------- Consideration
    def clearing(self, t):
        lean = ss(89.28, 91.6, t) * (1 - ss(102.64, 103.74, t))
        on = 80.0 < t < 112.0
        for r in self.rim:
            ob = r["ob"]
            ob.hide_render = not on
            if not on:
                continue
            bx, by = breathe(t, r["x"], r["y"], k=0.4)
            a = r["lean"] * lean
            ob.rotation_euler = (-(a * math.cos(r["inward"]) + by), a * math.sin(r["inward"]) + bx, 0.0)
        hgt = 0.12 + 0.20 * ss(84.84, 102.0, t)
        self.seedling.scale = (hgt / 0.32,) * 3
        self.seedling.rotation_euler = (0.03 * math.sin(0.9 * t), 0.02 * math.sin(1.3 * t), 0.2)
        self.seedling.hide_render = not 70.0 < t < 112.0

    # ----------------------------------------------------------------------------------------- grains of light
    def grains_of_light(self, t):
        K = self.K
        P = np.zeros((K, 3))
        P[:, 2] = -50.0
        S = np.zeros(K)
        self.k_settled = np.zeros(K, bool)
        if 33.6 < t < 50.0:
            self.sparks(t, P, S)
        if 89.0 < t < 104.5:
            self.pink_grains(t, P, S)
        if 104.8 < t < (TCL + 5.0 if self.depth_composite else FADE_END):
            self.currents(t, P, S)
        cam = np.array(self.cam.location)
        near = np.linalg.norm(P - cam, axis=1) < 0.55
        S[near] = 0.0
        R = euler_mats(*(self.k_rot0 + self.k_spin * t).T)
        V = np.einsum("kij,vj->kvi", R, self.kv) * S[:, None, None] + P[:, None, :]
        self.kernels.data.vertices.foreach_set("co", V.ravel())
        self.kernels.data.update()
        self.kernels.hide_render = not S.any()
        self.k_pos, self.k_scale = P, S

    def settle_into(self, t, sl, P, S, cands, word, size, start_of, start_pos, flight=0.9, extra=None):
        """Grains that fly to the strokes of the words as the trace passes and rest there while they are read."""
        for j, (pi, local, when) in enumerate(cands):
            i = sl.start + j
            part = word["parts"][pi]
            ob = part["ob"]
            target = np.array(mw(ob) @ Vector(local))
            arrive = max(when, start_of[j] + flight + 0.2)
            depart = arrive - flight
            if t < depart:
                p, s = start_pos(j, t), size
            elif t < arrive:
                u = ss(depart, arrive, t)
                p0 = start_pos(j, depart)
                mid = (p0 + target) / 2 + np.array([0, 0, 0.04 + 0.05 * self.k_rand[i, 2]])
                p = (1 - u) ** 2 * p0 + 2 * (1 - u) * u * mid + u * u * target
                s = size
                self.k_settled[i] = True
            else:
                twinkle = 0.85 + 0.15 * math.sin(7 * t + 9 * self.k_rand[i, 3])
                p, s = target, size * twinkle
                self.k_settled[i] = True
            amount = 1.0 - ss(word["w"]["leave"][0], word["w"]["leave"][1], t)
            if extra is not None:
                s *= extra(j, t)
            P[i], S[i] = p, s * amount

    def sparks(self, t, P, S):
        """Tiny gold kernels rise 2 to 6 cm from the soil's ring and settle along the strokes of the phrase."""
        sl = self.k_slices["sparks"]
        if not hasattr(self, "spark_cands"):
            self.spark_cands, self.spark_word = self.letter_points("Concession", ("phrase",), sl.stop - sl.start, 7)
        r = self.k_rand[sl]
        born = 33.72 + 1.5 * r[:, 0]

        def start_pos(j, tt):
            a = r[j, 1] * math.tau
            rho = 0.04 + 0.28 * r[j, 2]
            rise = 0.02 + 0.04 * r[j, 3]
            up = ss(born[j], born[j] + 0.9, tt)
            sway = 0.006 * math.sin(1.3 * tt + 7 * r[j, 4])
            x, y = G.x + rho * math.cos(a) + sway, G.y + rho * math.sin(a)
            base = furrow_z(x, y) if abs(x) < 0.5 else 0.0
            return np.array([x, y, base + 0.003 + rise * up])

        self.settle_into(t, sl, P, S, self.spark_cands, self.spark_word, 0.0018, born, start_pos,
                         extra=lambda j, tt: ss(born[j], born[j] + 0.3, tt))

    def pink_grains(self, t, P, S):
        """Pink-gold grains of light pour from the leaning rim stalks' heads, circle the seedling once (each on its
        own radius and speed) and settle into the Consideration letters."""
        sl = self.k_slices["pink"]
        if not hasattr(self, "pink_cands"):
            self.pink_cands, self.pink_word = self.letter_points("Consideration", ("phrase", "meaning"),
                                                                 sl.stop - sl.start, 9)
        r = self.k_rand[sl]
        heads = []
        for rr in self.rim:
            ob = rr["ob"]
            heads.append(np.array(mw(ob) @ Vector((0, 0, rr["h"]))))
        leave = 89.6 + 4.2 * r[:, 0]
        sx, sy = SEEDLING

        def start_pos(j, tt):
            head = heads[j % len(heads)]
            u = ss(leave[j], leave[j] + 1.1, tt)
            rad = 0.26 + 0.2 * r[j, 1]
            a0 = math.atan2(head[1] - sy, head[0] - sx)
            circ = ss(leave[j] + 0.8, leave[j] + 3.2, tt)
            a = a0 + math.tau * circ * (1 if r[j, 2] > 0.5 else -1)
            z = 0.18 + 0.25 * r[j, 3] + 0.05 * math.sin(2 * tt + 5 * r[j, 4])
            ring = np.array([sx + rad * math.cos(a), sy + rad * math.sin(a), z])
            return head * (1 - u) + ring * u if u < 1 else ring

        self.settle_into(t, sl, P, S, self.pink_cands, self.pink_word, 0.0026, leave + 3.2, start_pos, flight=1.0,
                         extra=lambda j, tt: ss(leave[j], leave[j] + 0.25, tt))

    def frame_box(self, depth):
        cam = self.cam
        bounds = [corner * (depth / -corner.z) for corner in cam.data.view_frame(scene=self.sc)]
        x0, x1 = min(p.x for p in bounds), max(p.x for p in bounds)
        y0, y1 = min(p.y for p in bounds), max(p.y for p in bounds)
        return x0, x1, y0, y1

    def screen_points(self, xy, depth):
        x0, x1, y0, y1 = self.frame_box(depth)
        local = np.column_stack((x0 + (x1 - x0) * xy[:, 0], y0 + (y1 - y0) * xy[:, 1], np.full(len(xy), -depth)))
        m = np.array(mw(self.cam))
        return local @ m[:3, :3].T + m[:3, 3]

    def loop_frame(self, side, t):
        """Each current's loop over the valley: centre, radius and its plane's two axes; the gold one sweeps over
        the rose one once (109.68 to 113.78), then both gather toward the middle of the sky (final chorus)."""
        cross = math.sin(math.pi * ss(109.68, 113.78, t))
        gather = ss(118.16, 123.5, t)
        if side < 0:
            x, z = -4.5 + 5.5 * cross, 6.5 + 2.0 * cross
        else:
            x, z = 4.5 - 3.0 * cross, 6.5 - 0.8 * cross
        y = 28.0 + 4.0 * ss(104.88, 118.16, t)
        c = np.array([x * (1 - 0.7 * gather), y + 4.0 * gather, z + 3.0 * gather])
        a1 = np.array([1.0, 0.0, 0.0])
        a2 = np.array([0.0, 0.6, 0.8]) if side < 0 else np.array([0.0, 0.55, 0.835])
        return c, 5.5 * (1 - 0.35 * gather), a1, a2 / np.linalg.norm(a2)

    def currents(self, t, P, S):
        heart_on = 1.0
        give = ss(*HEARTS_GIVE, t) if self.depth_composite else 0.0
        frame_h = None
        for name in ("gold", "rose"):
            c = self.__dict__["c_" + name]
            sl = self.k_slices[name]
            side = c["side"]
            centre, rad, a1, a2 = self.loop_frame(side, t)
            phi = c["u0"] * math.tau + side * (math.tau / 13.0) * (t - 104.88)
            ring = np.outer(np.cos(phi), a1) + np.outer(np.sin(phi), a2)
            normal = np.cross(a1, a2)
            twist = 3 * phi
            off = c["w"][:, None] * (np.cos(twist)[:, None] * normal + np.sin(twist)[:, None] * ring)
            loop = centre + rad * ring + off * (0.5 + 0.5 * ss(104.88, 110, t))
            e = ssv(c["te"], c["te"] + 2.6, t)[:, None]
            lift = c["seed"] + np.array([0, 0, 2.5]) * e
            pos = (1 - e) ** 2 * c["seed"] + 2 * (1 - e) * e * lift + e * e * loop
            size = 0.04 * (0.85 + 0.3 * self.k_rand[sl, 0]) * (e[:, 0] > 0.001)
            if t > TO_HEARTS[0]:
                depth = HEART_DEPTH[0] if side < 0 else HEART_DEPTH[1]
                target = self.screen_points(self.heart_xy[name], depth)
                w = ssv(c["depart"], c["depart"] + 2.6, t)[:, None]
                arc = np.sin(np.pi * w) * 0.6
                pos = pos * (1 - w) + target * w + np.array([0, 0, 1.0]) * arc
                size = size * (1 - w[:, 0]) + 0.007 * w[:, 0]
            P[sl] = pos
            S[sl] = size * (1 - give) * heart_on
        # the swirl between the currents, which becomes the grain globe
        sl = self.k_slices["globe"]
        cg, _r, _a, _b = self.loop_frame(-1, t)
        cr, _r, _a, _b = self.loop_frame(1, t)
        mid = (cg + cr) / 2
        r = self.k_rand[sl]
        ang = r[:, 0] * math.tau + 0.6 * t
        swirl = mid + np.column_stack((1.6 * np.cos(ang) * (0.4 + r[:, 1]), 0.8 * np.sin(ang) * (0.4 + r[:, 1]),
                                       1.4 * (r[:, 2] - 0.5) + 0.3 * np.sin(1.1 * t + 6 * r[:, 3])))
        e = ssv(self.globe_te, self.globe_te + 2.6, t)[:, None]
        lift = self.globe_seed + np.array([0, 0, 2.5]) * e
        pos = (1 - e) ** 2 * self.globe_seed + 2 * (1 - e) * e * lift + e * e * swirl
        size = 0.034 * (e[:, 0] > 0.001)
        gone = ss(*EARTH_GIVE, t) if self.depth_composite else 0.0
        if t > GLOBE_FORM[0]:
            centre = self.screen_points(np.array([EMBLEM_GLOBE[0]]), GLOBE_DEPTH)[0]
            x0, x1, y0, y1 = self.frame_box(GLOBE_DEPTH)
            frame_h = y1 - y0
            rad = EMBLEM_GLOBE[1] * frame_h * 1.04
            spin = 0.25 * t
            cs, sn = math.cos(spin), math.sin(spin)
            d = self.globe_dir @ np.array([[cs, -sn, 0], [sn, cs, 0], [0, 0, 1]]).T
            target = centre + rad * d
            w = ssv(self.globe_depart, self.globe_depart + 1.6, t)[:, None]
            pos = pos * (1 - w) + target * w
            size = size * (1 - w[:, 0]) + 0.0065 * w[:, 0]
            orb = ss(122.0, GLOBE_FORM[1], t)
            for part in self.planet:
                part.hide_render = orb < 0.002 or gone > 0.995
                part.location = Vector(centre)
                part.scale = (max(0.001, rad * 0.94 * orb * (1 - gone)),) * 3
            self.planet[0].rotation_euler = (0.25, -0.2, 2.4 + 0.09 * t)
        else:
            for part in self.planet:
                part.hide_render = True
        P[sl] = pos
        S[sl] = size * (1 - gone)
        # the currents' light: brighter in the final chorus
        lift_ = 1 + 0.25 * final_light(t)
        for key, base in (("gold a", 2.6), ("gold b", 2.4), ("rose a", 2.4), ("rose b", 2.2)):
            self.powers["k " + key].default_value = base * lift_ * (1 - 0.6 * give)
        for i in range(9):
            self.powers["k nine %d" % i].default_value = 2.2 * lift_ * (1 - 0.6 * give)

    # ----------------------------------------------------------------------------------------- the words
    def place_words(self, t):
        """Each line traces on with a gold leading edge, is held to be read, then leaves in its own way:
        Concession sinks toward the soil, Respect lifts with the rising heads, Consideration rises as the stalks
        straighten. The name's letters gather from a wider spacing as it is written."""
        bt = beat(t)
        self.reading = None
        for word in self.words:
            w = word["w"]
            l0, l1 = w["leave"]
            leave = ss(l0, l1, t)
            dz = 0.0
            if w["key"] == "Concession":
                dz = -0.16 * leave
            elif w["key"] == "Respect":
                wave, _rise = self.row_wave(t, word["base"].x)
                dz = -0.02 * wave + 0.3 * leave
            else:
                dz = 0.22 * leave
            shown = False
            for p in word["parts"]:
                write = ss(p["t0"], p["t0"] + p["dur"], t)
                amount = ss(p["t0"] - 0.1, p["t0"] + 0.4, t) * (1 - leave)
                ob = p["ob"]
                ob.hide_render = amount < 0.002
                shown = shown or not ob.hide_render
                p["trace"].default_value = 1.14 * write
                power = {"name": 2.8, "phrase": 2.5, "meaning": 2.6}[p["kind"]]
                p["power"].default_value = amount * (power + 0.25 * bt)
                ob.location.z = p["z"] + dz
                if p["kind"] == "name":
                    ob.data.space_character = 1.25 + 0.35 * (1 - write)
            rule = word["rule"]
            rw = ss(w["name_in"] + 0.6, w["name_in"] + 2.0, t) * (1 - leave)
            rule.hide_render = rw < 0.002
            rule.scale = (max(0.001, word["rule_w"] * rw), 1, 1)
            rule.location.z = word["rule_z"] + dz
            self.powers["rule " + w["key"]].default_value = 2.2 * rw
            if shown and leave < 0.99:
                self.reading = word

    # ----------------------------------------------------------------------------------------- dew glints
    def glint_spot(self, k, n, t0):
        """Where glint slot k shines in its epoch n (fixed in the world for its short life)."""
        rng = random.Random(k * 7919 + n * 104729)
        if 22.6 < t0 < 55.9:
            idx = self.hero_dew_verts[rng.randrange(len(self.hero_dew_verts))]
            return Vector(self.hero_bend.world([idx])[0]), (k + n) % 9
        if 68.0 < t0 < 84.0:
            ob, bend, *_ = self.row[rng.randrange(len(self.row))]
            dews = np.where(bend.rest[:, 2] > bend.h)[0]
            p = bend.world([dews[rng.randrange(len(dews))]])[0]
            return Vector(p), (4, 5, 8)[(k + n) % 3]
        if 85.0 < t0 < 104.0:
            r = self.rim[rng.randrange(len(self.rim))]
            p = mw(r["ob"]) @ Vector((0, 0.03, r["h"] + 0.03))
            return p, (k + n) % 9
        pos, tgt, lens, _f = cam_at(t0, self.resolve)
        view = (tgt - pos).normalized()
        side = view.cross(Vector((0, 0, 1))).normalized()
        dist = rng.uniform(2.5, 9.0) * max(1.0, pos.z / 1.8)
        p = pos + view * dist + side * rng.uniform(-0.45, 0.45) * dist
        x, y = p.x, p.y
        if FURROW[0] - 0.1 < x < FURROW[1] + 0.1 and FURROW[2] < y < FURROW[3]:
            x += 0.8 if x > 0 else -0.8
        return Vector((x, y, ground(x, y) + rng.uniform(0.97, 1.1))), (k + n) % 9

    def dew_glints(self, t):
        period = 2.6
        busy = 6 if (22.6 < t < 56 or 68 < t < 104) else 4
        cam = self.cam
        for k, gl in enumerate(self.glints):
            ob = gl["ob"]
            off = k * period / 6
            n = math.floor((t + off) / period)
            u = (t + off) / period - n
            t0 = n * period - off
            amt = math.sin(math.pi * u) ** 3 if k < busy and t < TCL else 0.0
            if k == 0 and 32.8 < t < 36.5:
                amt = 0.0                         # the falling grain is the one hero glint now
            ob.hide_render = amt < 0.02
            if ob.hide_render:
                continue
            p, ci = self.glint_spot(k, n, t0)
            ob.location = p
            dist = (p - cam.location).length
            px = 14.0 * dist * (36.0 / cam.data.lens) / 1440.0
            ob.scale = (px * (0.6 + 0.4 * amt),) * 3
            ob.rotation_euler = cam.rotation_euler.copy()
            ob.rotation_euler.rotate_axis("Z", 0.4 * t + k)
            gl["color"].default_value = kit.hex_rgb(GLOW9[ci])
            self.powers["glint %d" % k].default_value = 9.0 * amt

    # ----------------------------------------------------------------------------------------- particles
    def motion_blur(self):
        movers = [self.cam, self.grain, self.coleoptile, self.first_leaf, self.seedling, self.hero, self.kernels]
        movers += [r["ob"] for r in self.rim] + [gl["ob"] for gl in self.glints]
        movers += [ob for ob, *_ in self.row]
        for word in self.words:
            movers += [p["ob"] for p in word["parts"]] + [word["rule"]]
        deform = [self.hero, self.kernels] + [ob for ob, *_ in self.row]
        # the Geometry Nodes crowds (the wheat, the shoots, the flowers, the motes and the glitter) move slowly: they
        # take only the camera's blur, which halves the frame's cost (no motion steps for 200,000 instances)
        for ob in self.sc.objects:
            if any(m.type == "NODES" for m in ob.modifiers):
                ob.cycles.use_motion_blur = False
        return Shutter(self.sc, FPS, movers, deform=deform)

    def instance_particles(self):
        from particles import Field

        self.glitter = Field("Dawn motes and glitter over the wheat", count=2700,
                             bounds=((-14, -16, 0.2), (14, 60, 14)), sizes=(0.002, 0.014), speed=(0.03, 0.12),
                             kinds=("glitter",), seed=66, emission=1.6)
        self.guard(self.glitter)
        return self.glitter

    def glitter_level(self, t):
        level = 0.3
        level += 0.3 * ss(57.6, 58.6, t) * (1 - ss(68.8, 69.8, t))         # chorus 1
        level += 0.3 * ss(104.4, 106.0, t)                                  # the bridge builds
        level += 0.4 * ss(117.6, 118.6, t)                                  # the final chorus
        return min(1.0, level)

    def considering(self, t):
        w = WORDS[2]
        return ss(w["name_in"] - 1.5, w["name_in"], t) * (1 - ss(w["leave"][0], w["leave"][1] + 0.6, t))

    def reading_amount(self, t):
        r = 0.0
        for word in self.words:
            w = word["w"]
            r = max(r, ss(w["name_in"] - 0.5, w["name_in"], t) * (1 - ss(w["leave"][0], w["leave"][1] + 0.4, t)))
        return r

    def update_particles(self, t, field):
        pastel = self.pastel if hasattr(self, "pastel") else 0.0
        field.set_amount(self.glitter_level(t) * (1 - 0.85 * self.reading_amount(t)) * (1 - 0.6 * pastel))
        self.guard_values(field)

    def guard_values(self, f):
        vals, reading = f.guard
        word = getattr(self, "reading", None)
        if word is None:
            reading.default_value = 0.0
            return
        b = word["base"]
        c = Vector((b.x, b.y, word["w"]["z"][1]))
        for v, x in zip(vals, c):
            v.default_value = x
        reading.default_value = 1.0

    def select_emitters(self):
        """Mark the glowing materials for the glow pass: the sun, the grains of light, the dew glints, the soil's
        ring and the words (the falling grain is the hero glint)."""
        passes.emitter(self.grain_mat, hero=True)
        passes.emitter(self.sun_disc_mat)
        passes.emitter(self.ring_mat)
        for mat in self.grain_mats:
            passes.emitter(mat)
        for k, gl in enumerate(self.glints):
            passes.emitter(gl["mat"])
        for word in self.words:
            for p in word["parts"]:
                if p["kind"] == "name":          # the phrase and meaning stay crisp: no bloom on the reading lines
                    passes.emitter(p["mat"])
            passes.emitter(word["rule"].data.materials[0])

    # ----------------------------------------------------------------------------------------- clear view
    def clear_view(self, t):
        """Nothing near the lens; nothing that moves between the camera and a word being read (the grains settling
        into the letters are part of the words). The particle fields get the same rule in their own nodes."""
        cam = self.cam.location
        for f, mats in self.motes:
            self.guard_values(f)
            f.set_amount((0.7 + 0.3 * dawn(t)) * (1 - 0.7 * self.pastel) * (t < TCL + 6))
            warm = mix3(rgb("#FFF1DC"), rgb("#FFC870"), dawn(t))
            for m in mats:
                b = m.node_tree.nodes["Principled BSDF"]
                b.inputs["Base Color"].default_value = warm + (1,)
                b.inputs["Emission Color"].default_value = warm + (1,)
        if self.glitter is not None:
            self.guard_values(self.glitter)
        target = None
        if self.reading is not None:
            b = self.reading["base"]
            target = Vector((b.x, b.y, self.reading["w"]["z"][1]))
        for gl in self.glints:
            ob = gl["ob"]
            if ob.hide_render:
                continue
            dv = ob.location - cam
            if dv.length < 0.55:
                ob.hide_render = True
            elif target is not None:
                tv = target - cam
                if dv.length < tv.length + 0.3 and dv.normalized().dot(tv.normalized()) > 0.9:
                    ob.hide_render = True
        if (self.grain.location - cam).length < 0.3:
            self.grain.hide_render = True
        if target is not None and self.kernels is not None:
            tv = np.array(target - cam)
            dv = self.k_pos - np.array(cam)
            dl = np.linalg.norm(dv, axis=1) + 1e-9
            cone = (dl < np.linalg.norm(tv) + 0.3) & ((dv @ tv) / (dl * np.linalg.norm(tv)) > 0.9) & ~self.k_settled
            if cone.any():
                self.k_scale[cone] = 0.0
                R = euler_mats(*(self.k_rot0 + self.k_spin * t).T)
                V = np.einsum("kij,vj->kvi", R, self.kv) * self.k_scale[:, None, None] + self.k_pos[:, None, :]
                self.kernels.data.vertices.foreach_set("co", V.ravel())
                self.kernels.data.update()


BLUE = [(0.30, 0.20, 0.34, 1), (0.10, 0.09, 0.22, 1), (0.035, 0.04, 0.12, 1), (0.012, 0.016, 0.05, 1)]
GOLD = [(1.55, 0.80, 0.34, 1), (0.80, 0.56, 0.42, 1), (0.30, 0.37, 0.60, 1), (0.09, 0.16, 0.40, 1)]


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--end", type=int, default=1)
    p.add_argument("--outdir", default="frames")
    p.add_argument("--scale", type=float, default=0.75)     # rendered at 1440x810, scaled to 1920x1080 on finish
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--times", default="", help="comma-separated seconds instead of a frame range (review stills)")
    p.add_argument("--glow", action="store_true", help="export selected HDR emitters")
    p.add_argument("--depth", action="store_true", help="export Z and leave the world handoff to the compositor")
    p.add_argument("--motion-blur", action="store_true", help="enable a 180 degree Cycles shutter")
    p.add_argument("--instances", action="store_true", help="enable the expression colour particle instances")
    return p.parse_args(a)


def build(a):
    sc = kit.reset()
    kit.render_setup(sc, int(1920 * a.scale), int(1080 * a.scale), a.samples)
    cy = sc.cycles
    cy.seed = 7
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 4, 1, 2, 3
    cy.volume_bounces = 0
    cy.blur_glossy = 0.3
    cy.adaptive_threshold = 0.08
    cy.denoising_prefilter = "FAST"
    cy.denoising_quality = "FAST"
    cy.volume_step_rate = 8
    sc.render.fps = FPS
    sc.render.use_persistent_data = not a.motion_blur
    sc.render.image_settings.color_depth = "8"
    film = Film(a.samples)
    film.depth_composite = a.depth
    if a.glow or a.depth:
        passes.setup(sc, glow=a.glow, depth=a.depth)
    if a.glow:
        film.select_emitters()
    particles = film.instance_particles() if a.instances else None
    motion = film.motion_blur() if a.motion_blur else None
    return sc, film, motion, particles


def main():
    a = args()
    passes.render_range(a, FPS, TOTAL + 1.0 if a.depth else FADE_END, build)


if __name__ == "__main__":
    main()
