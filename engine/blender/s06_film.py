"""Song 6, Heavenly Mother Tells Us to Be Grains: "The Grain That Bows", the film in real 3D (Blender Cycles).

Built on the Song 6 look-development scene (engine/blender/s06_lookdev.py: the instanced wheat valley with real wind,
the furrow, the hero ear, the blue-hour to golden-morning sky, the sun, haze and far ridges) and on the Song 7 and
Song 4 film pattern (engine/blender/s07_film.py, s04_film.py on claude/s04-film-v2): one script that is a pure
function of song time, rendered in slices with depth, chosen-light glow, motion blur and nine-colour glitter, then
joined with the concert's bookends (engine/songs/s06_grain_bk.py) in one depth-correct picture.

The story, with no people or hands (bible 0h), from project-docs/concert-bible/songs/S06-FILM-PLAN.md: before dawn
one ripe ear of wheat bows over a bare furrow and gives up a single grain to the dark soil (Concession: it gives way
first so others may rise); a sprout rises, the sun breaks the ridge on the chorus downbeat and a wind wave rolls
down the valley; a row of ripe heads bows as if listening (Respect); the tall stalks lean in to shelter a late
seedling and pour grains of light into its soil (Consideration); the field pours its light out as two currents of
grain, gold and rose, which become the emblem's two hearts while a swirl of grain becomes its globe, and the valley
brightens into the promo's pastel day.

Every number comes from project-docs/concert-bible/songs/s06-plan.json (camera keys, words, ending) and
engine/songs/s06_film_data/timing.json (downbeats, loudness).

    blender -b -P engine/blender/s06_film.py -- --start 0 --end 60 --outdir raw
    blender -b -P engine/blender/s06_film.py -- --times 10,31.5,64.8 --outdir stills --depth --glow --instances
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import kit  # noqa: E402
import fx  # noqa: E402
import passes  # noqa: E402
from motion_pass import Shutter  # noqa: E402
from p3d.words import EXPRESSIONS, NINE  # noqa: E402

FPS = 60
SONG = 134.8467
TOTAL = 149.85
TCL = 124.80                   # the shared ending begins (engine/songs/s06_grain_bk.py)
FADE_END = TCL + 2.6           # without --depth the film fades to black here
PASTEL = (TCL + 0.6, TCL + 5.6)
HEARTS_GIVE = (TCL + 1.7, TCL + 3.8)     # the emblem's hearts sweep in and take the place of the film's
EARTH_GIVE = (TCL + 3.7, TCL + 4.9)      # the emblem's globe spreads over the film's grain globe
GLOBE_FORM = (120.4, TCL - 0.6)
GATHER = (118.16, 126.5)                 # the currents draw into the two heart outlines
ASSETS = HERE / "assets" / "s04-v3"
PLAN = json.loads((HERE.parents[1] / "project-docs/concert-bible/songs/s06-plan.json").read_text())
TIMING = json.loads((HERE.parent / "songs" / "s06_film_data" / "timing.json").read_text())
DOWNBEATS = np.asarray(TIMING["downbeats"], float)
LOUD = np.asarray(TIMING["loudness"], float)
LOUD_MAX = float(LOUD[:, 1].max())

# --------------------------------------------------------------------------------------------- the world's layout
# metres; +y runs up the valley toward the sunrise; every height is above the flat datum z = 0 of the work area
FLAT = (-8.0, 8.0, -16.0, 27.0)
FURROW = (-0.55, 0.55, -14.0, 12.0)             # the bare furrow the first grain falls into
TRENCH_X = -0.22                                 # the shallow trench along the furrow, 4 cm deep
WORD_BAY = (0.2, 1.8, 1.2)                       # the furrow widens round the Concession words
TRACK = (3.75, 4.45, 3.0, 13.2)                  # the tramline track to the seedling's clearing (plan: x 3.8 to 4.3;
                                                 # widened so the camera's sink into it at 88 s stays inside)
CLEARING = (4.05, 14.3, 1.5)                     # where the late seedling stands
RESPECT_BAY = (-6.4, -0.8, 23.35, 24.4)          # a low strip in front of the listening row (nothing over the words)
RESPECT_TRIM = (-6.8, -0.4, 21.2, 23.35)         # in front of that strip the wheat stands shorter (TRIM_SCALE), so the
TRIM_SCALE = 0.62                                # meaning line's sight lines pass over the heads, not through them
SEEDLING = (4.0, 14.0)
G = Vector((-0.22, 0.50, -0.0385))               # the grain lying on the trench floor
HERO_FOOT = (-0.62, 0.30)
REGROW = (108.0, 111.0)                          # the cuts fill with wheat once the camera has risen over the field
HALO_HUES = ("#2A1631", "#3B2142")                # the dark halo behind the Respect and Consideration words
HALO_OFFSET = (0.024, 0.028, 0.034)              # its thickness, as shares of each line's size
LOOK_GATE = 60.0                                 # the look fixes of 2026-12-04 change nothing before this
HERO_BEND = 1.5                                  # radians of bow at full ripeness, round the hinge near the top
HERO_SCALE = 1.3                                 # the hero ear stands a little proud of the field (seen on the sky)
RESPECT_ROW = (-6.0, -1.2, 24.6, 40)             # x from, x to, y, ears
SUN_DIR = Vector((0.42, 1.0, 0.0)).normalized()  # the sunrise, right of the valley's axis
SUN_DIST = 900.0
SUN_R = 9.0

BLUE = [(0.30, 0.20, 0.34, 1), (0.10, 0.09, 0.22, 1), (0.035, 0.04, 0.12, 1), (0.012, 0.016, 0.05, 1)]
GOLD = [(1.55, 0.80, 0.34, 1), (0.80, 0.56, 0.42, 1), (0.30, 0.37, 0.60, 1), (0.09, 0.16, 0.40, 1)]
PASTEL_SKY = [(3.6, 2.75, 2.0, 1), (2.9, 2.15, 1.95, 1), (1.85, 2.15, 2.75, 1), (1.05, 1.62, 2.55, 1)]
GLOW9 = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#97A5FA", "#9E6AF6", "#EE62A6", "#8C9FEA"]

# The emblem as it forms (measured from the p3d bookends at 1920x1080 for screen (0.50, 0.54), radius 0.122; the
# same call as Song 7, engine/blender/s07_film.py): two hearts, tips at x 0.463 and 0.543, 0.333 up.
EMBLEM_TIPS = ((0.463, 0.333), (0.543, 0.333))
EMBLEM_SIZE = (0.192, 0.313)
EMBLEM_GLOBE = ((0.50, 0.54), 0.088)     # centre and radius, as shares of the picture's height
HEART_DEPTH = (5.3, 5.55)                # metres ahead of the lens (FILM_DEPTH_SCALE 0.018 x dist 280 = 5.04)
GLOBE_DEPTH = 5.25
CURRENT_GOLD = ("#F2A640", "#FFAF4C")
CURRENT_ROSE = ("#FF56AA", "#EE62A6")
N_CURRENT = 420                          # grains in each current (plan: 900; see the build report)
N_SWIRL = 220                            # grains in the swirl that becomes the globe

# gusts that roll across the field: (start downbeat, heading in compass degrees, speed m/s, strength)
GUSTS = [(0.36, 210, 4.5, 0.8), (9.26, 205, 4.5, 0.9), (18.08, 215, 4.0, 0.6),
         (58.14, 200, 6.5, 1.3), (62.58, 195, 7.0, 1.9), (67.00, 205, 6.0, 1.4),
         (104.88, 150, 5.0, 1.0), (109.28, 250, 5.0, 1.0), (113.70, 160, 5.5, 1.1),
         (118.16, 200, 6.0, 1.3), (122.60, 210, 6.0, 1.2)]
GUST_R = 90.0                            # each front is a circle round a far centre, so it curves
GUST_SLOTS = 3


def ss(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def loud(t):
    return float(np.interp(t, LOUD[:, 0], LOUD[:, 1]))


def beat(t):
    return float(np.max(np.exp(-np.abs(t - DOWNBEATS) * 9.0)))


def dawn(t):
    """0 blue hour, 1 full golden morning (plan 4.4)."""
    return 0.10 * ss(14, 40, t) + 0.22 * ss(44, 58.2, t) + 0.48 * ss(58.14, 66, t) + 0.20 * ss(100, 120, t)


def sun_elevation(t):
    """Degrees above the level horizon (plan 4.4) plus the build's ridge offset (see Film.__init__)."""
    return -3.0 + 5.2 * ss(55.0, 61.5, t) + 6.0 * ss(61.5, 100.0, t) + 5.0 * ss(100.0, TCL, t)


def ripeness(t):
    return ss(58.14, 68.0, t)


def sun_vector(t, offset=0.0):
    el = math.radians(sun_elevation(t) + offset)
    return Vector((SUN_DIR.x * math.cos(el), SUN_DIR.y * math.cos(el), math.sin(el)))


def section_amount(t):
    """Glitter level (effect S2): 0.3 in verses, 0.6 in choruses, 1.0 in the final chorus."""
    chorus = ss(57.6, 58.4, t) * (1 - ss(68.8, 69.6, t)) + ss(104.4, 105.2, t) * (1 - ss(117.7, 118.4, t))
    final = ss(117.7, 118.4, t)
    return 0.3 + 0.3 * min(1.0, chorus) + 0.7 * final


# --------------------------------------------------------------------------------------------- the emotional arc
# Concert bible, sections 3 and 5 (Anthony, 2026-12-04): "It needs emotion. It needs to be dramatic. There needs to
# be climax and low moments." Every music section with its energy from 0 to 1 (the table is in S06-FILM-PLAN.md,
# section 0). The stage light, the sparkle, the camera's breath and the bursts all follow it. Two lows (the quiet
# verse at 40.5 and the clearing at 100.5) and two climaxes (the sunrise, 58.14 to 66, and the final chorus, 118.16
# to 126), the last the biggest.
ARC = [(0.0, 0.22), (13.68, 0.38), (18.0, 0.28), (22.62, 0.30), (28.86, 0.36), (32.9, 0.42), (33.68, 0.55),
       (36.5, 0.22), (40.5, 0.14), (44.84, 0.30), (52.0, 0.50), (56.0, 0.68), (58.14, 0.92), (62.5, 0.88),
       (64.8, 0.90), (67.5, 0.62), (69.26, 0.42), (76.0, 0.30), (80.64, 0.38), (82.38, 0.66), (84.84, 0.45),
       (90.0, 0.50), (94.5, 0.36), (97.0, 0.16), (100.5, 0.10), (103.8, 0.18), (104.88, 0.50), (110.0, 0.66),
       (115.92, 0.82), (118.16, 1.00), (122.0, 0.95), (124.8, 0.97), (126.0, 1.00), (130.6, 0.55), (149.85, 0.30)]
# the big hits (time, strength): a warm burst that rises in 0.12 s and dies away over about a second. Never two
# within two seconds (the bible allows at most three flashes a second) and never white: the warmth goes into a
# lamp, the sun's halo and the sparkle, not into the exposure
HITS = [(33.68, 0.35), (58.14, 1.0), (64.8, 0.7), (82.38, 0.55), (104.88, 0.6), (118.16, 1.15), (126.0, 0.9)]


def energy(t):
    """The arc's energy at t, eased between the sections' marks."""
    for (a, ea), (b, eb) in zip(ARC, ARC[1:]):
        if t <= b:
            return ea + (eb - ea) * ss(a, b, t)
    return ARC[-1][1]


def burst(t):
    out = 0.0
    for h, k in HITS:
        u = t - h
        if -0.12 < u < 4.0:
            out += k * ss(-0.12, 0.0, u) * math.exp(-max(0.0, u) / 0.9)
    return out


def stage_light(t):
    """The dimmer on every lamp, the sun, the sky and every glow but the words': low in the lows, full at the
    climaxes (about 0.45 at the quietest, 1.0 at the last climax)."""
    return 0.38 + 0.64 * energy(t)


def veil(t):
    """A thin cloud over the sun in the second low (96 to 104): the clearing in soft shadow, the words lit."""
    return ss(95.0, 97.5, t) * (1 - ss(103.4, 105.0, t))


class Dimmer:
    """The stage light (concert bible, section 3). Every lamp's power and every glowing material's strength but the
    lettering's (materials marked no_dim) is put back to its resting value before a frame is set and multiplied by
    one level after it. The resting values are read once, before the first frame, so they never depend on where a
    render part starts."""

    def __init__(self, sc, extra=()):
        self.items, seen = [], set()

        def add(holder, attr):
            key = (holder.as_pointer(), attr)
            if key not in seen:
                seen.add(key)
                self.items.append((holder, attr, float(getattr(holder, attr))))
        for ob in sc.objects:
            if ob.type == "LIGHT":
                add(ob.data, "energy")
        for m in bpy.data.materials:
            if not m.node_tree or m.get("no_dim"):
                continue
            for n in m.node_tree.nodes:
                if n.type == "EMISSION":
                    s = n.inputs["Strength"]
                elif n.type == "BSDF_PRINCIPLED":
                    s = n.inputs["Emission Strength"]
                else:
                    continue
                if s.is_linked:
                    src = s.links[0].from_node
                    if src.type != "VALUE":
                        continue
                    s = src.outputs[0]
                add(s, "default_value")
        for s in extra:
            add(s, "default_value")

    def restore(self):
        for holder, attr, base in self.items:
            setattr(holder, attr, base)

    def apply(self, level):
        for holder, attr, _ in self.items:
            setattr(holder, attr, getattr(holder, attr) * level)


# --------------------------------------------------------------------------------------------- the words
EXPR = {e["label"]: e for e in EXPRESSIONS}
WORDS = []
for _w in PLAN["words"]:
    WORDS.append(dict(_w, lines=EXPR[_w["key"]]["lines"], t0=_w["name_in"], t1=_w["leave"][1]))

# --------------------------------------------------------------------------------------------- camera
CAM_KEYS = [(k["t"], k["pos"], k["target"], k["lens"], k["fstop"]) for k in PLAN["camera_keys"]]
# One change from the plan (build check, hand-off section 3 item 2): at 87.06 the plan's key (3.95, 9.4, 1.1) made the
# path dip under 1.6 m over open wheat between 85.6 and 87 s. The camera now arrives over the track's mouth still at
# 1.62 m and sinks straight down the track to the 89.28 key, inside the corridor.
# Likewise at 13.68 the plan's key (0.9, -9.2, 1.62) began the descent 0.3 m outside the furrow: x is now 0.45.
# And at 67.0 the plan's key (-1.6, 11.0, 2.3) left 9.4 m for the last 2.26 s to the listening row: the film check read
# that rush as six cuts. The key now sits where an even glide from 64.8 to 69.26 puts it, so the move stays one shot.
# For the same reason the 84.84 key sits 1.8 m further down the camera's own path toward the track's mouth, so the
# glide behind the leaf reveal is never fast enough to read as a cut.
MOVED_KEYS = {87.06: (3.95, 10.9, 1.62), 13.68: (0.45, -9.2, 1.62), 67.0: (-1.78, 13.1, 2.17),
              84.84: (0.55, 16.45, 1.84)}
CAM_KEYS = [(t, MOVED_KEYS.get(t, pos), tgt, lens, fs) for t, pos, tgt, lens, fs in CAM_KEYS]
# The final climax (concert bible, section 3: big eased moves at the climaxes, the last the biggest): the camera dives
# low and wide to the left on the 118.16 hit, swings back over the field, then cranes up and right over the gathering
# currents to the ending's own key at 124.8 (unchanged, so the emblem and the card are as before).
CLIMAX_KEYS = {115.92: ((2.6, 3.2, 8.2), (0.0, 40.0, 6.5)), 118.16: ((-2.6, 4.8, 5.8), (0.0, 40.0, 8.5)),
               122.6: ((1.8, 8.6, 12.4), (0.0, 60.0, 11.0))}
CAM_KEYS = [(t, *CLIMAX_KEYS[t], lens, fs) if t in CLIMAX_KEYS else (t, pos, tgt, lens, fs)
            for t, pos, tgt, lens, fs in CAM_KEYS]
CAM_KEYS = sorted(CAM_KEYS + [(120.4, (-1.2, 6.2, 9.6), (0.0, 48.0, 10.0), 30, 5.6)], key=lambda k: k[0])
STATIC_TARGETS = {"hero_head": (-0.35, 0.42, 0.88), "grain_land": tuple(G)}


def _catmull(p0, p1, p2, p3, u):
    p0, p1, p2, p3 = map(np.asarray, (p0, p1, p2, p3))
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def cam_at(t, resolve=None):
    """Catmull-Rom through CAM_KEYS with the eased parameter and a small sine drift (never still). Named targets
    ("hero_head", "grain_land") are resolved by `resolve(name)` (the film's live positions) or their rest points."""
    ks = CAM_KEYS
    look = lambda v: Vector(resolve(v) if (resolve and isinstance(v, str)) else
                            (STATIC_TARGETS[v] if isinstance(v, str) else v))
    tc = min(max(t, ks[0][0]), ks[-1][0])
    i = max(0, min(len(ks) - 2, int(np.searchsorted([k[0] for k in ks], tc, side="right")) - 1))
    a, b = ks[i], ks[i + 1]
    u = (tc - a[0]) / (b[0] - a[0])
    u = u * u * (3 - 2 * u) * 0.5 + u * 0.5          # gentle ease, still moving at every key
    k0, k3 = ks[max(0, i - 1)], ks[min(len(ks) - 1, i + 2)]
    pos = _catmull(k0[1], a[1], b[1], k3[1], u)
    tgt = _catmull(look(k0[2]), look(a[2]), look(b[2]), look(k3[2]), u)
    lens = a[3] + (b[3] - a[3]) * u
    fstop = a[4] + (b[4] - a[4]) * u
    pos = pos + np.array([0.012 * math.sin(t * 0.21), 0.008 * math.sin(t * 0.17 + 1.0), 0.006 * math.sin(t * 0.29)])
    return Vector(pos), Vector(tgt), lens, fstop


def in_corridor(x, y, pad=0.0):
    """Is (x, y) inside a cleared corridor (furrow, word bay, track, clearing)?"""
    x0, x1, y0, y1 = FURROW
    if x0 - pad <= x <= x1 + pad and y0 <= y <= y1:
        return True
    bx, by, br = WORD_BAY
    if math.hypot(x - bx, y - by) <= br + pad:
        return True
    x0, x1, y0, y1 = TRACK
    if x0 - pad <= x <= x1 + pad and y0 <= y <= y1:
        return True
    cx, cy, cr = CLEARING
    return math.hypot(x - cx, y - cy) <= cr + pad


# --------------------------------------------------------------------------------------------- ground
def ground(x, y):
    """Flat at z = 0 over the work area, blending over 3 m into the gentle roll, falling to a basin beyond y = 30."""
    x0, x1, y0, y1 = FLAT
    out = max(x0 - x, x - x1, y0 - y, y - y1, 0.0)
    z = 0.18 * math.sin(x * 0.21 + 0.4) + 0.14 * math.sin(y * 0.17 + x * 0.05)
    z *= ss(0.0, 3.0, out)
    z -= 3.2 * ss(30, 90, y) * (1 - 0.3 * math.sin(x * 0.04))
    return z


def grid_mesh(name, region, step, mat, skip=None, height=ground):
    x0, x1, y0, y1 = region
    nx, ny = int(round((x1 - x0) / step)) + 1, int(round((y1 - y0) / step)) + 1
    xs, ys = np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)
    verts = [(x, y, height(x, y)) for y in ys for x in xs]
    faces = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            if skip and skip(xs[i], xs[i + 1], ys[j], ys[j + 1]):
                continue
            faces.append((j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i))
    return kit.mesh_obj(name, verts, faces, mat, smooth=True)


# --------------------------------------------------------------------------------------------- mesh building
class MeshBuf:
    """Vertices and faces gathered from many small parts, with a material slot per face."""

    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def tube(self, points, radii, sides, mi=0, cap=False):
        base = len(self.v)
        n = len(points)
        for i, (p, r) in enumerate(zip(points, radii)):
            d = Vector(points[min(i + 1, n - 1)]) - Vector(points[max(i - 1, 0)])
            d.normalize()
            a = d.orthogonal().normalized()
            b = d.cross(a)
            for k in range(sides):
                ang = k * math.tau / sides
                self.v.append(tuple(Vector(p) + r * (math.cos(ang) * a + math.sin(ang) * b)))
        for i in range(n - 1):
            for k in range(sides):
                self.f.append((base + i * sides + k, base + i * sides + (k + 1) % sides,
                               base + (i + 1) * sides + (k + 1) % sides, base + (i + 1) * sides + k))
                self.m.append(mi)
        if cap:
            tip = len(self.v)
            self.v.append(tuple(points[-1]))
            for k in range(sides):
                self.f.append((base + (n - 1) * sides + k, base + (n - 1) * sides + (k + 1) % sides, tip))
                self.m.append(mi)

    def ellipsoid(self, center, axis, size, mi=0, rings=4, segs=6, spin=0.0):
        """sx, sy across, sz along the axis."""
        sx, sy, sz = size
        q = Vector(axis).normalized().to_track_quat("Z", "Y")
        rot = Matrix.Rotation(spin, 3, "Z")
        base = len(self.v)
        for r in range(rings + 1):
            phi = math.pi * r / rings
            for s in range(segs):
                th = s * math.tau / segs
                local = rot @ Vector((math.sin(phi) * math.cos(th) * sx, math.sin(phi) * math.sin(th) * sy,
                                      math.cos(phi) * sz))
                self.v.append(tuple(Vector(center) + q @ local))
        for r in range(rings):
            for s in range(segs):
                self.f.append((base + r * segs + s, base + r * segs + (s + 1) % segs,
                               base + (r + 1) * segs + (s + 1) % segs, base + (r + 1) * segs + s))
                self.m.append(mi)

    def blade(self, foot, direction, length, width, rise, droop, twist, mi=0, n=8):
        """A leaf blade leaving a stalk: tapering, arching and twisting along its length."""
        base = len(self.v)
        d = Vector((direction[0], direction[1], 0)).normalized()
        side = Vector((-d.y, d.x, 0))
        for i in range(n):
            u = i / (n - 1)
            w = width * math.sin(math.pi * min(1.0, u * 1.1 + 0.05))
            c = Vector(foot) + d * (length * u) + Vector((0, 0, rise * u - droop * u * u))
            a = twist * u
            across = side * math.cos(a) + Vector((0, 0, 1)) * math.sin(a)
            self.v.append(tuple(c + across * w))
            self.v.append(tuple(c - across * w))
        for i in range(n - 1):
            self.f.append((base + 2 * i, base + 2 * i + 1, base + 2 * i + 3, base + 2 * i + 2))
            self.m.append(mi)

    def object(self, name, mats, smooth=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in mats:
            me.materials.append(m)
        if len(mats) > 1:
            me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
        return kit.link(bpy.data.objects.new(name, me))


def wheat_ear(name, rng, detail=1.0, awns=True, dew=0, mats=None, height=None, lean=(0.0, 0.62, 0.78), bow=None):
    """One ear of wheat on its stalk (plan 4.2): a tapered culm with node swellings and a gentle bow, two alternating
    rows of plump spikelets each with a glume, three-sided awns that splay and droop at the tip, one or two leaf
    blades twisting off the stalk, and (optionally) dew drops on the awns. The origin is the stalk's foot; the head
    leans toward +y. Material slots: 0 straw, 1 awns, 2 dew. Returns (object, head vertex indices, dew points)."""
    buf = MeshBuf()
    h = height or rng.uniform(0.86, 1.02)
    bow = rng.uniform(0.10, 0.24) if bow is None else bow
    seg = max(5, int(8 * detail))
    stalk = [(0.0, bow * 0.55 * (i / seg) ** 2.2, h * i / seg) for i in range(seg + 1)]
    nodes = (0.22, 0.48, 0.72)
    radii = []
    for i in range(seg + 1):
        u = i / seg
        r = 0.0042 * (1 - 0.35 * u)
        if detail >= 1.0:
            r *= 1 + 0.28 * max(math.exp(-((u - n) / 0.025) ** 2) for n in nodes)
        radii.append(r)
    if detail >= 1.0:          # finer stalk so the node swellings read
        fine = [(0.0, bow * 0.55 * (i / (seg * 4)) ** 2.2, h * i / (seg * 4)) for i in range(seg * 4 + 1)]
        radii = []
        for i in range(seg * 4 + 1):
            u = i / (seg * 4)
            radii.append(0.0042 * (1 - 0.35 * u) * (1 + 0.28 * max(math.exp(-((u - n) / 0.02) ** 2) for n in nodes)))
        stalk = fine
    buf.tube(stalk, radii, 5 if detail < 1 else 6)
    top = Vector(stalk[-1])
    axis = Vector(lean).normalized()
    head0 = len(buf.v)
    length = rng.uniform(0.075, 0.095) * (1.1 if detail >= 1.5 else 1.0)
    spikes = int(round((20 if detail >= 1.5 else 16) * max(0.6, min(1.0, detail))))
    rings, segs = (5, 8) if detail >= 1.5 else ((4, 6) if detail >= 1 else (3, 5))
    awn_tips = []
    for j in range(spikes):
        u = (j + 0.5) / spikes
        c = top + axis * (u * length)
        side = 1 if j % 2 else -1
        size = 0.0068 * (1.0 - 0.45 * abs(u - 0.4) ** 1.4) * (1.25 if detail >= 1.5 else 1.0)
        twist = 0.18 * side
        center = c + Vector((side * size * 0.75, 0, 0))
        buf.ellipsoid(center, axis, (size * 0.85, size * 0.55, size * 1.35), 0, rings, segs, spin=twist)
        if detail >= 1.0:      # the glume: a thinner, flatter husk on the outer side of the lemma
            buf.ellipsoid(center + Vector((side * size * 0.32, -size * 0.1, -size * 0.2)), axis,
                          (size * 0.42, size * 0.32, size * 1.1), 0, 3, 5, spin=twist)
        if awns and (j % 2 == 0 or detail >= 1):
            tip = center + axis * size * 1.2
            out = (axis * 0.9 + Vector((side * 0.32, rng.uniform(-0.15, 0.15), 0.25))).normalized()
            al = rng.uniform(0.055, 0.085)
            pts = [tuple(tip + out * (al * k / 4) + Vector((0, 0, -0.014 * (k / 4) ** 2))) for k in range(5)]
            buf.tube(pts, [0.00055, 0.00045, 0.00035, 0.00022, 0.0001], 3, 1)
            awn_tips.append(pts)
    head = list(range(head0, len(buf.v)))
    for b in range(2 if detail >= 1.0 else 1):        # leaf blades twisting off the stalk
        ang = rng.uniform(0, math.tau)
        lh = h * rng.uniform(0.32, 0.55)
        buf.blade((0, bow * 0.55 * (lh / h) ** 2.2, lh), (math.cos(ang), math.sin(ang)), rng.uniform(0.14, 0.2),
                  0.0065, 0.12, 0.10, rng.uniform(0.6, 1.4) * (1 if b else -1), 0, 8 if detail >= 1 else 6)
    dew_pts = []
    if dew and awn_tips:
        for k in range(dew):
            pts = awn_tips[rng.randrange(len(awn_tips))]
            u = rng.uniform(0.15, 0.95)
            i = min(3, int(u * 4))
            p = Vector(pts[i]).lerp(Vector(pts[i + 1]), u * 4 - i)
            r = rng.uniform(0.0008, 0.0015)
            p = p + Vector((0, 0, -r * 0.6))
            buf.ellipsoid(p, (0, 0, 1), (r, r, r * 0.92), 2, 3, 6)
            dew_pts.append(tuple(p))
    ob = buf.object(name, mats or [])
    return ob, head, dew_pts


def bend_coords(co, h, amount, hinge=0.74, span=0.2, hy=None):
    """The bow of a ripe ear: the stalk stays nearly straight and bends over its top quarter (round a hinge at
    hinge * h, blending in over span * h), so the head turns down toward +y as a whole."""
    z0 = hinge * h
    w = np.clip((co[:, 2] - z0) / (span * h), 0.0, 1.0)
    w = w * w * (3 - 2 * w)
    a = amount * w
    if hy is None:
        near = np.abs(co[:, 2] - z0) < 0.01 * h
        hy = float(np.median(co[near, 1])) if near.any() else 0.0  # the stalk's own y at the hinge
    y, z = co[:, 1] - hy, co[:, 2] - z0
    out = co.copy()
    out[:, 1] = hy + y * np.cos(a) + z * np.sin(a)
    out[:, 2] = z0 - y * np.sin(a) + z * np.cos(a)
    return np.where((co[:, 2] > z0)[:, None], out, co)


def kernel_mesh(name, mat):
    """One grain of wheat: a plump ellipsoid with its crease, 1 unit long on z (scale 0.0025 for a 5 mm grain)."""
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]
    verts, faces = [], []
    rings, segs = 6, 10
    for r in range(rings + 1):
        phi = math.pi * r / rings
        for s in range(segs):
            th = s * math.tau / segs
            crease = 1 - 0.28 * math.exp(-((th - math.pi) / 0.35) ** 2) * math.sin(phi)
            verts.append((math.sin(phi) * math.cos(th) * 0.55 * crease, math.sin(phi) * math.sin(th) * 0.5 * crease,
                          math.cos(phi)))
    for r in range(rings):
        for s in range(segs):
            faces.append((r * segs + s, r * segs + (s + 1) % segs, (r + 1) * segs + (s + 1) % segs,
                          (r + 1) * segs + s))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if mat:
        me.materials.append(mat)
    return me


# --------------------------------------------------------------------------------------------- materials
def sock(sockets, name):
    for x in sockets:
        if x.name == name and x.enabled:
            return x
    return sockets[name]


def straw_material(name, ramp=("#C79A4E", "#DDB565", "#E9CB82"), transmission=0.18):
    """Plan 4.3: translucent straw that glows when the light comes through it; a Ripeness value mixes it toward
    young green. Returns (material, ripeness socket)."""
    mat = kit.principled(name, "#D9B46A", rough=0.48, sss=0.25)
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Subsurface Radius"].default_value = (0.9, 0.55, 0.2)
    b.inputs["Transmission Weight"].default_value = transmission
    b.inputs["Sheen Weight"].default_value = 0.35
    b.inputs["Sheen Tint"].default_value = kit.hex_rgb("#FFE6A8")
    info = nt.nodes.new("ShaderNodeObjectInfo")
    rr = nt.nodes.new("ShaderNodeValToRGB")
    r = rr.color_ramp
    r.elements[0].color = kit.hex_rgb(ramp[0])
    r.elements[1].color = kit.hex_rgb(ramp[2])
    r.elements.new(0.55).color = kit.hex_rgb(ramp[1])
    nt.links.new(info.outputs["Random"], rr.inputs["Fac"])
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
    nt.links.new(rr.outputs[0], sock(green.inputs, "A"))
    nt.links.new(sock(green.outputs, "Result"), b.inputs["Base Color"])
    return mat, ripe.outputs[0]


def wind_waves(mat, fine=0.0):
    """Rolling waves of light across the wheat seen from high above (look fixes, 2026-12-04): a slow 4D noise in
    world space, stretched across the wind, darkens and brightens the base colour; `fine` adds row texture. Returns
    the two sockets driven each frame: the amount (0 leaves the material exactly as it was) and the noise time."""
    nt = mat.node_tree
    N, L = nt.nodes, nt.links.new
    b = N["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].is_linked else None
    geo = N.new("ShaderNodeNewGeometry")
    stretch = N.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (0.045, 0.11, 0.0)
    L(geo.outputs["Position"], stretch.inputs[0])
    noise = N.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value = 1.0
    noise.inputs["Detail"].default_value = 2.0
    L(stretch.outputs[0], noise.inputs["Vector"])
    clock = N.new("ShaderNodeValue")
    clock.outputs[0].default_value = 0.0
    L(clock.outputs[0], noise.inputs["W"])
    band = N.new("ShaderNodeMapRange")
    band.interpolation_type = "SMOOTHSTEP"
    band.inputs["From Min"].default_value = 0.36
    band.inputs["From Max"].default_value = 0.64
    band.inputs["To Min"].default_value = 0.62
    band.inputs["To Max"].default_value = 1.30
    L(noise.outputs["Fac"], band.inputs["Value"])
    light = band.outputs[0]
    if fine:
        rows = N.new("ShaderNodeTexWave")
        rows.inputs["Scale"].default_value = 0.9
        rows.inputs["Distortion"].default_value = 6.0
        rows.inputs["Detail"].default_value = 3.0
        L(geo.outputs["Position"], rows.inputs["Vector"])
        grain = N.new("ShaderNodeMapRange")
        grain.inputs["To Min"].default_value = 1.0 - fine
        grain.inputs["To Max"].default_value = 1.0 + fine
        L(rows.outputs["Fac"], grain.inputs["Value"])
        both = N.new("ShaderNodeMath")
        both.operation = "MULTIPLY"
        L(light, both.inputs[0])
        L(grain.outputs[0], both.inputs[1])
        light = both.outputs[0]
    shade = N.new("ShaderNodeMix")
    shade.data_type = "RGBA"
    shade.blend_type = "MULTIPLY"
    amount = N.new("ShaderNodeValue")
    amount.outputs[0].default_value = 0.0
    L(amount.outputs[0], sock(shade.inputs, "Factor"))
    if src is not None:
        L(src, sock(shade.inputs, "A"))
    else:
        sock(shade.inputs, "A").default_value = tuple(b.inputs["Base Color"].default_value)
    tint = N.new("ShaderNodeCombineColor")
    L(light, tint.inputs[0])
    L(light, tint.inputs[1])
    L(light, tint.inputs[2])
    L(tint.outputs[0], sock(shade.inputs, "B"))
    L(sock(shade.outputs, "Result"), b.inputs["Base Color"])
    return amount.outputs[0], clock.outputs[0]


def glass(name):
    mat = kit.principled(name, "#FFFFFF", rough=0.02, transmission=1.0)
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["IOR"].default_value = 1.33
    return mat


def tinted_light(name, body, edge):
    """Song 4's lettering material (s04_sample_v3.tinted_water): a glassy body in the word's colour whose emission
    shimmers between the colour and its bright core."""
    mat = kit.principled(name, body, rough=.20, metal=.27, transmission=.22, emit=edge, emit_strength=.35,
                         bump=.21, bump_scale=16)
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    shader = nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = .57
    shader.inputs["Coat Roughness"].default_value = .13
    shimmer = nodes.new("ShaderNodeTexNoise")
    shimmer.inputs["Scale"].default_value = 11
    shimmer.inputs["Detail"].default_value = 3
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .33
    ramp.color_ramp.elements[0].color = kit.hex_rgb(body)
    ramp.color_ramp.elements[1].position = .73
    ramp.color_ramp.elements[1].color = kit.hex_rgb(edge)
    link(shimmer.outputs["Fac"], ramp.inputs[0])
    link(ramp.outputs[0], shader.inputs["Base Color"])
    link(ramp.outputs[0], shader.inputs["Emission Color"])
    return mat


def inscription(body, font, size, hues, spacing=1.0):
    """Song 4's inscription (v3.inscription): letters revealed left to right by the trace input."""
    material = tinted_light(body, *hues)
    text = kit.lit_text(body, (0, 0, 0), size, material, font=font, extrude=.006, bevel=0)
    text.data.space_character = spacing
    nodes, link = material.node_tree.nodes, material.node_tree.links.new
    # opaque letters that keep their colour (Song 4's are glassy, metallic and mostly their pale core, made for night
    # skies): here they stand on dawn and morning skies, where the glassy letters read white on white and stalks
    # behind showed through their strokes
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Transmission Weight"].default_value = 0.0
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Coat Weight"].default_value = 0.2
    ramp = [n for n in nodes if n.type == "VALTORGB"][0].color_ramp
    ramp.elements[0].position, ramp.elements[1].position = 0.55, 0.98
    coord = nodes.new("ShaderNodeTexCoord")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    link(coord.outputs["Generated"], separate.inputs[0])
    threshold = nodes.new("ShaderNodeMath")
    threshold.operation = "SUBTRACT"
    link(separate.outputs["X"], threshold.inputs[1])
    feather = nodes.new("ShaderNodeMapRange")
    feather.inputs["From Max"].default_value = .30          # a soft, slow-edged write-on (Song 4: .12)
    link(threshold.outputs[0], feather.inputs["Value"])
    reveal = nodes.new("ShaderNodeMixShader")
    shader = nodes["Principled BSDF"]
    link(feather.outputs[0], reveal.inputs[0])
    link(nodes.new("ShaderNodeBsdfTransparent").outputs[0], reveal.inputs[1])
    link(shader.outputs[0], reveal.inputs[2])
    link(reveal.outputs[0], nodes["Material Output"].inputs["Surface"])
    return text, shader.inputs["Emission Strength"], threshold.inputs[0], material


def ring_curve(name, color, width=0.006, strength=3.0):
    pts = [(math.cos(a), math.sin(a), 0.0) for a in np.linspace(0, math.tau, 97)[:-1]]
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = width
    curve.bevel_resolution = 1
    spline = curve.splines.new("POLY")
    spline.points.add(len(pts) - 1)
    for point, p in zip(spline.points, pts):
        point.co = (*p, 1)
    spline.use_cyclic_u = True
    ob = kit.link(bpy.data.objects.new(name, curve))
    mat = kit.emission(name, color, strength)
    ob.data.materials.append(mat)
    ob.data.use_radius = False
    return ob, mat


# --------------------------------------------------------------------------------------------- the instancer
class Instancer:
    """Geometry Nodes instancing over a set of points or a ground mesh, with the field's wind: a breathing sway (4D
    noise over Scene Time) and up to GUST_SLOTS travelling curved gust fronts, each with its own heading, applied in
    world space round each stalk's foot. Exposes Wind, per-gust CX, CY, Front, Strength, DX, DY value sockets, and
    Grow (a scale on every instance)."""

    def __init__(self, name, protos, camera, *, ground_mesh=None, points=None, density=0.0, seed=0,
                 scale=(0.9, 1.1), cut=None, fade_y=None, wind_gain=1.0, near_clear=0.75, yaw=0.9):
        if points is not None:
            obj = kit.mesh_obj(name, [tuple(p) for p in points], [], None)
        else:
            obj = ground_mesh
        self.object = obj
        self.near_clear = near_clear
        tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
        tree.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        obj.modifiers.new(name, "NODES").node_group = tree
        N, L = tree.nodes, tree.links
        self.N, self.L = N, L

        def m(op, a, b=None, c=None):
            n = N.new("ShaderNodeMath")
            n.operation = op
            for s, v in zip(n.inputs, (a, b, c)):
                if v is None:
                    continue
                if isinstance(v, bpy.types.NodeSocket):
                    L.new(v, s)
                else:
                    s.default_value = v
            return n.outputs[0]

        def value(label, v=0.0):
            n = N.new("ShaderNodeValue")
            n.name = n.label = label
            n.outputs[0].default_value = v
            return n.outputs[0]

        gin, gout = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
        if points is None:
            dist = N.new("GeometryNodeDistributePointsOnFaces")
            dist.distribute_method = "POISSON"
            dist.inputs["Distance Min"].default_value = 0.55 / math.sqrt(density)
            dist.inputs["Density Max"].default_value = density
            dist.inputs["Seed"].default_value = seed
            L.new(gin.outputs[0], dist.inputs["Mesh"])
            pts = dist.outputs["Points"]
        else:
            pts = gin.outputs[0]
        pos = N.new("GeometryNodeInputPosition").outputs[0]
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(pos, sep.inputs[0])
        X, Y = sep.outputs[0], sep.outputs[1]

        def box(a, b, c, d):
            return m("MULTIPLY", m("MULTIPLY", m("GREATER_THAN", X, a), m("LESS_THAN", X, b)),
                     m("MULTIPLY", m("GREATER_THAN", Y, c), m("LESS_THAN", Y, d)))

        def disc(cx, cy, r):
            return m("LESS_THAN", m("SQRT", m("ADD", m("POWER", m("SUBTRACT", X, cx), 2.0),
                                              m("POWER", m("SUBTRACT", Y, cy), 2.0))), r)

        drop = None
        scale_k = None
        self.cuts_open = value("Cuts open", 1.0)
        if cut:
            # the furrow stays bare; the track, the clearing, the word bay, the Respect strip and the hero's patch
            # fill with wheat again over the bridge (Cuts open 1 to 0): seen from high they read as dark scars.
            # Each ear there rises at its own moment over a fifth of the change (no popping).
            zone = m("MAXIMUM", m("MAXIMUM", box(*TRACK), disc(*CLEARING)), disc(*WORD_BAY))
            zone = m("MAXIMUM", zone, box(*RESPECT_BAY))
            zone = m("MAXIMUM", zone, disc(HERO_FOOT[0] - 0.05, HERO_FOOT[1] - 0.1, 0.42))
            rr = N.new("FunctionNodeRandomValue")
            rr.data_type = "FLOAT"
            sock(rr.inputs, "Seed").default_value = seed + 11
            ok = m("MINIMUM", 1.0, m("MAXIMUM", 0.0, m("DIVIDE", m("SUBTRACT", self.cuts_open,
                                                                     m("MULTIPLY", sock(rr.outputs, "Value"), 0.8)), 0.2)))
            cutk = m("MULTIPLY", zone, ok)
            trim = m("MULTIPLY", m("MULTIPLY", box(*RESPECT_TRIM), self.cuts_open), 1.0 - TRIM_SCALE)
            scale_k = m("MULTIPLY", m("SUBTRACT", 1.0, cutk), m("SUBTRACT", 1.0, trim))
            drop = m("MAXIMUM", box(*FURROW), m("GREATER_THAN", cutk, 0.999))
        # the camera's surroundings: a sphere of 0.55 m, and while the lens is low (under 1.8 m) a cylinder round it,
        # so no stalk or head can stand near the lens (a safety net only; the path keeps to the corridors)
        caminfo = N.new("GeometryNodeObjectInfo")
        caminfo.inputs["Object"].default_value = camera
        csep = N.new("ShaderNodeSeparateXYZ")
        L.new(caminfo.outputs["Location"], csep.inputs[0])
        near = N.new("ShaderNodeVectorMath")
        near.operation = "DISTANCE"
        L.new(pos, near.inputs[0])
        L.new(caminfo.outputs["Location"], near.inputs[1])
        flat = m("SQRT", m("ADD", m("POWER", m("SUBTRACT", X, csep.outputs[0]), 2.0),
                           m("POWER", m("SUBTRACT", Y, csep.outputs[1]), 2.0)))
        close = m("MAXIMUM", m("LESS_THAN", near.outputs["Value"], 0.55),
                  m("MULTIPLY", m("LESS_THAN", flat, near_clear), m("LESS_THAN", csep.outputs[2], 1.8)))
        drop = close if drop is None else m("MAXIMUM", drop, close)
        if fade_y:
            # a gradual change of density across fade_y = (y0, y1, keep at y0, keep at y1): no seam
            y0, y1, k0, k1 = fade_y
            rnd = N.new("FunctionNodeRandomValue")
            rnd.data_type = "FLOAT"
            sock(rnd.inputs, "Seed").default_value = seed + 9
            u = m("MINIMUM", 1.0, m("MAXIMUM", 0.0, m("DIVIDE", m("SUBTRACT", Y, y0), y1 - y0)))
            keep = m("ADD", k0, m("MULTIPLY", u, k1 - k0))
            drop = m("MAXIMUM", drop, m("GREATER_THAN", sock(rnd.outputs, "Value"), keep))
        delete = N.new("GeometryNodeDeleteGeometry")
        L.new(pts, delete.inputs["Geometry"])
        L.new(drop, delete.inputs["Selection"])

        coll = bpy.data.collections.new(name + " prototypes")
        bpy.context.scene.collection.children.link(coll)
        for p in protos:
            for c in tuple(p.users_collection):
                c.objects.unlink(p)
            coll.objects.link(p)
        bpy.context.view_layer.layer_collection.children[coll.name].exclude = True
        cinfo = N.new("GeometryNodeCollectionInfo")
        cinfo.inputs["Collection"].default_value = coll
        cinfo.inputs["Separate Children"].default_value = True
        cinfo.inputs["Reset Children"].default_value = True
        rnd = N.new("FunctionNodeRandomValue")
        rnd.data_type = "INT"
        sock(rnd.inputs, "Max").default_value = len(protos) - 1
        sock(rnd.inputs, "Seed").default_value = seed + 1
        inst = N.new("GeometryNodeInstanceOnPoints")
        L.new(delete.outputs[0], inst.inputs["Points"])
        L.new(cinfo.outputs[0], inst.inputs["Instance"])
        inst.inputs["Pick Instance"].default_value = True
        L.new(sock(rnd.outputs, "Value"), inst.inputs["Instance Index"])
        yr = N.new("FunctionNodeRandomValue")
        yr.data_type = "FLOAT"
        sock(yr.inputs, "Min").default_value = -yaw
        sock(yr.inputs, "Max").default_value = yaw
        sock(yr.inputs, "Seed").default_value = seed + 2
        yrot = N.new("ShaderNodeCombineXYZ")
        L.new(sock(yr.outputs, "Value"), yrot.inputs[2])
        L.new(yrot.outputs[0], inst.inputs["Rotation"])
        sr = N.new("FunctionNodeRandomValue")
        sr.data_type = "FLOAT"
        sock(sr.inputs, "Min").default_value = scale[0]
        sock(sr.inputs, "Max").default_value = scale[1]
        sock(sr.inputs, "Seed").default_value = seed + 3
        self.grow = value("Grow", 1.0)
        size = m("MULTIPLY", sock(sr.outputs, "Value"), self.grow)
        L.new(size if scale_k is None else m("MULTIPLY", size, scale_k), inst.inputs["Scale"])

        # wind in world space round each foot
        time = N.new("GeometryNodeInputSceneTime").outputs["Seconds"]
        self.wind = value("Wind", 1.0)
        noise = N.new("ShaderNodeTexNoise")
        noise.noise_dimensions = "4D"
        noise.inputs["Scale"].default_value = 0.09
        noise.inputs["Detail"].default_value = 2.0
        L.new(pos, noise.inputs["Vector"])
        L.new(m("MULTIPLY", time, 0.11), noise.inputs["W"])
        nsep = N.new("FunctionNodeSeparateColor")
        L.new(noise.outputs["Color"], nsep.inputs[0])
        sway = 0.34 * wind_gain
        bx = m("MULTIPLY", m("SUBTRACT", nsep.outputs[0], 0.5), m("MULTIPLY", self.wind, sway))
        by = m("MULTIPLY", m("SUBTRACT", nsep.outputs[1], 0.5), m("MULTIPLY", self.wind, sway))
        self.gusts = []
        for k in range(GUST_SLOTS):
            g = dict(cx=value(f"Gust {k} CX", 0.0), cy=value(f"Gust {k} CY", -GUST_R),
                     front=value(f"Gust {k} Front", -100.0), strength=value(f"Gust {k} Strength", 0.0),
                     dx=value(f"Gust {k} DX", 0.0), dy=value(f"Gust {k} DY", 1.0))
            r = m("SQRT", m("ADD", m("POWER", m("SUBTRACT", X, g["cx"]), 2.0),
                            m("POWER", m("SUBTRACT", Y, g["cy"]), 2.0)))
            band = m("EXPONENT", m("MULTIPLY", m("POWER", m("SUBTRACT", r, g["front"]), 2.0), -0.06))
            push = m("MULTIPLY", band, m("MULTIPLY", g["strength"], 0.30 * wind_gain))
            # tilt toward (dx, dy): rotation about x by -dy, about y by +dx
            bx = m("ADD", bx, m("MULTIPLY", push, m("MULTIPLY", g["dy"], -1.0)))
            by = m("ADD", by, m("MULTIPLY", push, g["dx"]))
            self.gusts.append(g)
        rot = N.new("ShaderNodeCombineXYZ")
        L.new(bx, rot.inputs[0])
        L.new(by, rot.inputs[1])
        turn = N.new("GeometryNodeRotateInstances")
        L.new(inst.outputs[0], turn.inputs["Instances"])
        L.new(rot.outputs[0], turn.inputs["Rotation"])
        turn.inputs["Local Space"].default_value = False
        L.new(N.new("GeometryNodeInputPosition").outputs[0], turn.inputs["Pivot Point"])   # round each foot
        self.last = turn.outputs[0]
        L.new(self.last, gout.inputs[0])

    def set_wind(self, t, wind):
        self.wind.default_value = wind
        self.cuts_open.default_value = 1.0 - ss(*REGROW, t)
        for slot, gust in zip(self.gusts, gust_state(t)):
            for k, v in gust.items():
                slot[k].default_value = v


def gust_state(t):
    """The live gusts (up to GUST_SLOTS, newest last): centre, front radius, strength (fading in over 1 s and out
    after 9 s) and heading. Pure function of t."""
    live = []
    for t0, heading, speed, strength in GUSTS:
        age = t - t0
        if 0.0 <= age < 10.0:
            d = Vector((math.sin(math.radians(heading)), math.cos(math.radians(heading))))
            c = Vector((0.0, 12.0)) - d * GUST_R           # the far centre, behind the field as the gust comes
            env = ss(0.0, 1.0, age) * (1 - ss(8.0, 10.0, age))
            live.append(dict(cx=c.x, cy=c.y, front=GUST_R - 55.0 + speed * age, strength=strength * env,
                             dx=d.x, dy=d.y))
    live = live[-GUST_SLOTS:]
    while len(live) < GUST_SLOTS:
        live.insert(0, dict(cx=0.0, cy=-GUST_R, front=-100.0, strength=0.0, dx=0.0, dy=1.0))
    return live


def gust_push(t, x, y):
    """The gust tilt (radians, world x and y components) at a point: the same sum the Geometry Nodes make."""
    tx = ty = 0.0
    for g in gust_state(t):
        r = math.hypot(x - g["cx"], y - g["cy"])
        push = math.exp(-0.06 * (r - g["front"]) ** 2) * g["strength"] * 0.30
        tx += -g["dy"] * push
        ty += g["dx"] * push
    return tx, ty


def wind_level(t):
    return 0.6 + 0.8 * ss(0.35, 0.95, loud(t) / LOUD_MAX)


# --------------------------------------------------------------------------------------------- the emblem outline
def emblem_outline(side, n):
    """n points round one emblem heart in screen shares (Song 7's emblem_outline): from its tip up its outer side to
    the cleft, then down its inner side back to the tip."""
    tip_x, tip_y = EMBLEM_TIPS[side]
    w, h = EMBLEM_SIZE
    sgn = -1 if side == 0 else 1
    y_of = lambda a: 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
    outer = [(sgn * 16 * math.sin(a) ** 3, y_of(a)) for a in np.linspace(math.pi, 0, 300)]
    inner = [(-sgn * 16 * math.sin(a) ** 3, y_of(a)) for a in np.linspace(0, math.pi, 300)]
    pts = np.array(outer + inner[1:])
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    u = (np.arange(n) + 0.5) / n * seg[-1]
    xy = np.column_stack((np.interp(u, seg, pts[:, 0]), np.interp(u, seg, pts[:, 1])))
    return np.column_stack((tip_x + xy[:, 0] / 32 * w, tip_y + (xy[:, 1] + 17) / 29 * h))


def earth():
    """The globe inside the grain globe: oceans, Natural Earth land and clouds, a blue limb (Song 4 and 7's Earth)."""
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
    link(coasts.outputs[0], shader.inputs["Base Color"])
    link(coasts.outputs[0], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = .72
    globe = kit.uv_sphere("Earth inside the grain globe", 1.0, (0, 0, 0), material, seg=64, rings=40)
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
    return globe


# --------------------------------------------------------------------------------------------- the world
def ridges():
    """Three far ridges, paler and bluer with distance (aerial haze by emission tint)."""
    out = []
    for k, (dist, height, color) in enumerate(((620, 46, "#8C8AB4"), (380, 30, "#6C6E9A"), (210, 16, "#4E5A78"))):
        verts, faces = [], []
        nx = 220
        for j in range(2):
            for i in range(nx):
                u = i / (nx - 1)
                verts.append(((u - 0.5) * dist * 3.2, dist + 0.05 * dist * math.sin(u * 5 + k),
                              ridge_height(k, u, dist, height) if j else -24))
        for i in range(nx - 1):
            faces.append((i, i + 1, nx + i + 1, nx + i))
        mat = kit.principled("Far ridge %d" % k, color, rough=0.9)
        out.append((kit.mesh_obj("Far ridge %d" % k, verts, faces, mat, smooth=True), mat))
    return out


RIDGES = ((620, 46), (380, 30), (210, 16))


def ridge_height(k, u, dist, height):
    return height * (0.55 + 0.25 * math.sin(u * 9 + k) + 0.12 * math.sin(u * 23 + k * 2)
                     + 0.05 * math.sin(u * 61)) - 4


def ridge_angle(cam, direction):
    """The highest ridge line seen from cam along a horizontal direction, in degrees above level."""
    best = -90.0
    d = Vector((direction.x, direction.y, 0)).normalized()
    for k, (dist, height) in enumerate(RIDGES):
        # where the sight line meets the ridge's (nearly straight) line y = dist
        s = (dist - cam.y) / max(1e-6, d.y)
        x = cam.x + d.x * s
        u = x / (dist * 3.2) + 0.5
        z = ridge_height(k, u, dist, height)
        best = max(best, math.degrees(math.atan2(z - cam.z, s)))
    return best


def sky(sc):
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
    glow.inputs["From Min"].default_value = 0.86
    glow.inputs["From Max"].default_value = 1.0
    glow.interpolation_type = "SMOOTHERSTEP"
    L.new(dot.outputs["Value"], glow.inputs["Value"])
    # the sunrise halo (look fixes, 2026-12-04): a broad glow falling off as a cube, so the light gathers round the
    # sun with a long soft tail; blended in by `sky.halo_shape`, which is 0 before then (the halo exactly as it was)
    broad = N.new("ShaderNodeMapRange")
    broad.inputs["From Min"].default_value = 0.55
    broad.inputs["From Max"].default_value = 1.0
    L.new(dot.outputs["Value"], broad.inputs["Value"])
    cube = N.new("ShaderNodeMath")
    cube.operation = "POWER"
    cube.inputs[1].default_value = 3.0
    L.new(broad.outputs[0], cube.inputs[0])
    shape = N.new("ShaderNodeMix")
    shape.data_type = "FLOAT"
    sock(shape.inputs, "Factor").default_value = 0.0
    L.new(glow.outputs[0], sock(shape.inputs, "A"))
    L.new(cube.outputs[0], sock(shape.inputs, "B"))
    sky.halo_shape = sock(shape.inputs, "Factor")
    gain = N.new("ShaderNodeMath")
    gain.operation = "MULTIPLY"
    L.new(sock(shape.outputs, "Result"), gain.inputs[0])
    halo = N.new("ShaderNodeMix")
    halo.data_type = "RGBA"
    halo.blend_type = "ADD"
    L.new(gain.outputs[0], sock(halo.inputs, "Factor"))
    L.new(ramp.outputs[0], sock(halo.inputs, "A"))
    sock(halo.inputs, "B").default_value = kit.hex_rgb("#FFB878")
    bg = N["Background"]
    L.new(sock(halo.outputs, "Result"), bg.inputs["Color"])
    sky.halo_width = glow.inputs["From Min"]
    return ramp.color_ramp, dot.inputs[1], sock(halo.inputs, "B"), gain.inputs[1], bg.inputs["Strength"]


def flower_head(name, color, kind, rng):
    """One cornfield flower head, facing up: a ring of cupped petals round a dark or golden centre."""
    petal = kit.petal_mesh("Cornfield petal")
    n, size, cup = dict(poppy=(4, 0.034, 0.5), marigold=(14, 0.022, 0.25), mustard=(4, 0.012, 0.3),
                        flax=(5, 0.018, 0.35), cornflower=(10, 0.02, 0.2), chicory=(14, 0.02, 0.1),
                        phacelia=(5, 0.014, 0.6), corncockle=(5, 0.026, 0.3), larkspur=(5, 0.02, 0.45))[kind]
    mat = kit.principled(name + " petals", color, rough=0.5, sss=0.2, emit=color, emit_strength=0.25)
    mid = kit.principled(name + " centre", "#2A1E22" if kind in ("poppy", "corncockle") else "#E9B949",
                         rough=0.6)
    buf = MeshBuf()
    co = np.array([v.co[:] for v in petal.vertices])
    fs = [tuple(p.vertices) for p in petal.polygons]
    for k in range(n):
        a = k * math.tau / n + rng.uniform(-0.1, 0.1)
        rot = Matrix.Rotation(a, 3, "Z") @ Matrix.Rotation(-(0.35 + cup), 3, "X")
        base = len(buf.v)
        for c in co:
            buf.v.append(tuple(rot @ (Vector(c) * size * 1.6)))
        for f in fs:
            buf.f.append(tuple(base + i for i in f))
            buf.m.append(0)
    buf.ellipsoid((0, 0, 0.002), (0, 0, 1), (size * 0.32, size * 0.32, size * 0.22), 1, 3, 8)
    ob = buf.object(name, [mat, mid])
    return ob


FLOWERS = [("poppy", "#FF4B5A"), ("marigold", "#FFAF4C"), ("mustard", "#FFCD01"), ("flax", "#28BB4A"),
           ("cornflower", "#3DB4FF"), ("chicory", "#637AFF"), ("phacelia", "#A768FF"), ("corncockle", "#FF56AA"),
           ("larkspur", "#304D9B")]


def mix(a, b, k):
    return tuple(a[j] + (b[j] - a[j]) * k for j in range(len(a)))


def rgb(hexstr):
    return tuple(kit.hex_rgb(hexstr)[:3])


def bezier(p0, p1, p2, p3, u):
    a = 1 - u
    return a ** 3 * p0 + 3 * a * a * u * p1 + 3 * a * u * u * p2 + u ** 3 * p3


# --------------------------------------------------------------------------------------------- the film
class Film:
    def __init__(self, samples):
        rng = random.Random(606)
        self.depth_composite = False
        self.power = {}                  # per-frame emission strengths, keyed; select_emitters may move them
        self.sc = sc = bpy.context.scene
        self.ramp, self.sun_vec, self.halo, self.halo_gain, self.sky_power = sky(sc)
        self.halo_width = sky.halo_width
        self.halo_shape = sky.halo_shape
        self.cam = kit.camera((0, -5, 1.2), (0, 2, 0.8), lens=35, fstop=2.8)

        # the ground: field soil with the furrow left out, the furrow with its trench, the valley carpet beyond
        soil = kit.principled("Dark field soil", "#3B2A20", rough=0.82, bump=0.6, bump_scale=38, noise=0.35,
                              noise_scale=14)
        furrow_soil = kit.principled("Furrow soil wet with dew", "#33241B", rough=0.8, bump=0.7, bump_scale=44,
                                     noise=0.4, noise_scale=18)
        track_soil = kit.principled("Tramline soil", "#4A3626", rough=0.86, bump=0.5, bump_scale=30, noise=0.3,
                                    noise_scale=10)
        carpet = kit.principled("Wheat seen from afar", "#B98C46", rough=0.7, bump=0.25, bump_scale=3, noise=0.3,
                                noise_scale=1.2)
        self.carpet = carpet
        carpet.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.1   # no silver sheen
        carpet.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92            # toward the sun
        # the soil ends where the valley carpet begins (y 26, where the near wheat starts to thin): the two used to
        # overlap from y 30 to 40 at the same height and fought, leaving dark patches across the field from high up
        grid_mesh("Field ground", (-20, 20, -22, 26), 0.5, soil,
                  skip=lambda xa, xb, ya, yb: xa >= -0.5 and xb <= 0.5 and ya >= -14 and yb <= 12)

        def furrow_z(x, y):
            edge = 1 - ss(0.42, 0.5, abs(x))                   # meets the field ground exactly at x = -0.5 and 0.5
            return (-0.04 * math.exp(-((x - TRENCH_X) / 0.035) ** 4) + 0.006 * math.sin(y * 9.1 + x * 31)) * edge

        grid_mesh("Furrow", (-0.5, 0.5, -14, 12), 0.025, furrow_soil, height=furrow_z)
        self.furrow_soil = furrow_soil
        grid_mesh("Tramline", (3.8, 4.3, 3.0, 13.2), 0.25, track_soil, height=lambda x, y: 0.003)
        grid_mesh("Valley", (-260, 260, 26, 262), 4.0, carpet)
        self.ridges = ridges()
        self.clods(rng, soil)

        # the wheat
        self.straw, _ = straw_material("Ripe straw")
        self.awn, _ = straw_material("Ripe awns", ("#D9BD7E", "#E8CF8F", "#F1DDA8"), transmission=0.35)
        self.young, self.young_ripe = straw_material("Young wheat ripening")
        self.young_awn, self.young_awn_ripe = straw_material("Young awns ripening", ("#D9BD7E", "#E8CF8F",
                                                                                      "#F1DDA8"), 0.35)
        self.dew_mat = glass("Dew")
        mats = [self.straw, self.awn, self.dew_mat]
        near_protos = [wheat_ear("Field ear %d" % i, rng, 0.7, mats=mats)[0] for i in range(4)]
        self.far_straw, _ = straw_material("Ripe straw far")
        far_protos = [wheat_ear("Far ear %d" % i, rng, 0.45, awns=False, mats=[self.far_straw] + mats[1:])[0]
                      for i in range(3)]
        self.waves = [wind_waves(self.far_straw), wind_waves(self.carpet, fine=0.22)]
        field_mesh = grid_mesh("Near field ground points", (-16, 16, -18, 32), 1.0, None)
        far_mesh = grid_mesh("Far field ground points", (-60, 60, 26, 100), 2.0, None)
        for ob in (field_mesh, far_mesh):
            ob.hide_render = False
        self.near = Instancer("Near wheat", near_protos, self.cam, ground_mesh=field_mesh, density=120.0, seed=11,
                              cut=True, fade_y=(26.0, 32.0, 1.0, 0.0), near_clear=1.1)
        self.far = Instancer("Far wheat", far_protos, self.cam, ground_mesh=far_mesh, density=15.0, seed=12,
                             scale=(1.0, 1.35), fade_y=(26.0, 34.0, 0.0, 1.0))
        self.fields = [self.near, self.far]

        # the hero ear bowing over the furrow, at full detail, with dew on its awns; its bow is a true rotation round
        # the hinge written into the mesh each frame (a shape key's straight-line blend squashed the head mid-bow)
        self.hero, self.hero_head_idx, self.hero_dew = wheat_ear("The ear that gives the first grain",
                                                                 random.Random(7), 1.6, dew=300, mats=mats,
                                                                 height=0.93, bow=0.03, lean=(0, 0.35, 0.94))
        self.hero_h = 0.93
        self.hero.location = (HERO_FOOT[0], HERO_FOOT[1], 0.0)
        self.hero.rotation_euler = (0.0, 0.0, -1.2)
        n = len(self.hero.data.vertices)
        co = np.empty(n * 3, np.float32)
        self.hero.data.vertices.foreach_get("co", co)
        self.hero_basis = co.reshape(-1, 3).astype(float)
        near = np.abs(self.hero_basis[:, 2] - 0.74 * self.hero_h) < 0.01 * self.hero_h
        self.hero_hy = float(np.median(self.hero_basis[near, 1])) if near.any() else 0.0
        self.hero_bent = None
        head = self.hero_basis[self.hero_head_idx]
        # the grain that falls: the lowest spikelet on the furrow side of the head
        self.grain_idx = self.hero_head_idx[int(np.argmin(head[:, 2] - 0.3 * head[:, 0]))]
        self.rim = kit.area((0.4, 3.5, 1.4), (-0.4, 0.3, 0.9), "#B9B2F0", 600, 1.6, "Rim on the ear")
        self.rim.visible_camera = False
        self.rim.visible_volume_scatter = False
        lit = bpy.data.collections.new("Lit by the rim light")       # light linking: the rim lights the hero only
        lit.objects.link(self.hero)
        self.rim.light_linking.receiver_collection = lit
        self.key = kit.area((-0.25, -0.9, 1.15), (-0.2, 0.45, 0.9), "#E6D6F4", 0, 0.5, "Soft key on the ear")
        self.key.visible_camera = False
        self.key.visible_volume_scatter = False
        self.key.light_linking.receiver_collection = lit

        # the furrow's shoots: young green blades along the trench, then ears that rise and ripen in chorus 1
        blade_protos = []
        for i in range(3):
            buf = MeshBuf()
            r2 = random.Random(40 + i)
            for b in range(3):
                a = r2.uniform(0, math.tau)
                buf.blade((0, 0, 0), (math.cos(a), math.sin(a)), r2.uniform(0.75, 1.0), 0.03, 0.9, 0.35,
                          r2.uniform(-1, 1), 0, 8)
            ob = buf.object("Young blades %d" % i, [self.young])
            blade_protos.append(ob)
        shoot_ears = [wheat_ear("Shoot ear %d" % i, rng, 0.7, mats=[self.young, self.young_awn, self.dew_mat])[0]
                      for i in range(3)]
        prng = np.random.default_rng(66)
        ys = np.sort(prng.uniform(0.85, 12.0, 600))
        shoot_pts = np.column_stack((TRENCH_X + prng.normal(0, 0.012, 600), ys, np.full(600, -0.035)))
        self.blades = Instancer("Furrow shoots", blade_protos, self.cam, points=shoot_pts, seed=21,
                                scale=(0.8, 1.2), wind_gain=0.5, near_clear=0.3)
        self.shoot_ears = Instancer("Furrow ears", shoot_ears, self.cam, points=shoot_pts[::2], seed=22,
                                    scale=(0.85, 1.05), wind_gain=0.6, near_clear=0.6)
        self.fields += [self.blades, self.shoot_ears]

        # the sprout where the grain fell, and the late seedling in the clearing
        self.sprout = self.young_plant("The sprout from the fallen grain", rng, sprout=True)
        self.sprout.location = (G.x, G.y, -0.04)
        self.seedling = self.young_plant("The late seedling", rng, sprout=False)
        self.seedling.location = (SEEDLING[0], SEEDLING[1], 0.0)

        # the listening row (Respect): 40 hero-detail ears in four shapes, with dew
        row_meshes = []
        for i in range(4):
            ob, _hd, dew = wheat_ear("Listening ear %d" % i, random.Random(80 + i), 1.2, dew=75, mats=mats,
                                     height=1.0, lean=(0, 0.3, 0.95))
            row_meshes.append((ob.data, dew))
            bpy.data.objects.remove(ob, do_unlink=True)
        x0, x1, ry, nrow = RESPECT_ROW
        self.row = []
        for k in range(nrow):
            me, dew = row_meshes[k % 4]
            ob = kit.link(bpy.data.objects.new("Listening ear %d" % k, me))
            x = x0 + (x1 - x0) * k / (nrow - 1) + rng.uniform(-0.04, 0.04)
            y = ry + rng.uniform(-0.06, 0.06)
            self.row.append(dict(ob=ob, foot=Vector((x, y, 0.0)), yaw=math.pi + rng.uniform(-0.25, 0.25),
                                 u=(x - x0) / (x1 - x0), dew=dew, scale=rng.uniform(1.0, 1.1)))

        # the rim stalks round the clearing, which lean in over the seedling (Consideration)
        rim_meshes = []
        for i in range(3):
            ob, _hd, dew = wheat_ear("Sheltering stalk %d" % i, random.Random(90 + i), 1.2, dew=40, mats=mats,
                                     height=rng.uniform(1.05, 1.18))
            rim_meshes.append((ob.data, dew))
            bpy.data.objects.remove(ob, do_unlink=True)
        cx, cy, cr = CLEARING
        self.rim_stalks = []
        for k in range(28):
            a = -math.pi / 2 + (k + 0.5) / 28 * math.tau
            if abs(math.atan2(math.sin(a + math.pi / 2), math.cos(a + math.pi / 2))) < math.radians(65):
                continue                       # the camera's side stays open: nothing leans across the words
            me, dew = rim_meshes[k % 3]
            ob = kit.link(bpy.data.objects.new("Sheltering stalk %d" % k, me))
            foot = Vector((cx + cr * 1.02 * math.cos(a), cy + cr * 1.02 * math.sin(a), 0.0))
            self.rim_stalks.append(dict(ob=ob, foot=foot, yaw=math.atan2(-(cx - foot.x), (cy - foot.y)),
                                        lean=math.radians(rng.uniform(12, 18)), phase=rng.random(), dew=dew))

        # cornfield flowers in the nine colours: heads instanced, opening over 1.2 s each in the bridge
        self.flowers()

        # the sun, its light and the sky's fill
        disc = kit.emission("Morning sun", "#FFC77A", 18.0)
        self.sun_disc = kit.uv_sphere("Morning sun", SUN_R, (0, SUN_DIST, 0), disc, seg=32, rings=16)
        self.sun_disc.visible_shadow = False
        self.power["sun"] = disc.node_tree.nodes["Emission"].inputs["Strength"]
        self.sun_mat = disc
        self.sun = kit.sun((0, -1, -0.1), "#FFC98A", 0.0, 1.2, "Sun light")
        self.fill = kit.area((-6, -8, 9), (0, 4, 0), "#93A0E8", 2600, 18, "Blue hour fill")
        self.fill.visible_camera = False
        self.fill.visible_volume_scatter = False
        self.mist = kit.mist_volume("Morning haze", (60, 70, 3.2), (0, 18, 1.0), density=0.012,
                                    color=kit.hex_rgb("#E3D2E8"))
        vol = self.mist.data.materials[0].node_tree.nodes.get("Principled Volume")
        self.mist_density = vol.inputs["Density"]
        self.mist_color = vol.inputs["Color"]
        # the sun breaks the near ridge on the chorus downbeat: an elevation offset so the disc's upper edge meets
        # the ridge line seen from the camera at 58.14 (plan 4.4: "tune so the ridge line is crossed at 58.14")
        cam58 = cam_at(58.14)[0]
        disc_deg = math.degrees(math.atan2(SUN_R, SUN_DIST))
        self.sun_offset = ridge_angle(cam58, SUN_DIR) - (sun_elevation(58.14) + disc_deg)

        # the grains: the falling grain, the soil sparks, the pink-gold grains, the currents and the swirl
        self.grain_mat = kit.principled("The grain that falls", "#D7A45A", rough=0.35, sss=0.3, emit="#F2A640",
                                        emit_strength=0.0)
        self.power["grain"] = self.grain_mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        self.grain = kit.link(bpy.data.objects.new("The grain that falls", kernel_mesh("Hero grain", self.grain_mat)))
        self.ring, ring_mat = ring_curve("Soil glow ring", "#F2B25E", 0.004, 3.0)
        self.ring_mat = ring_mat
        self.power["ring"] = ring_mat.node_tree.nodes["Emission"].inputs["Strength"]
        self.ring_fill = kit.mesh_obj("Soil glow", [(math.cos(a), math.sin(a), 0) for a in
                                                    np.linspace(0, math.tau, 49)[:-1]] + [(0, 0, 0)],
                                      [(48, i, (i + 1) % 48) for i in range(48)],
                                      kit.emission("Soil glow", "#F2B25E", 0.6))
        self.ring_fill_mat = self.ring_fill.data.materials[0]
        self.power["ring_fill"] = self.ring_fill_mat.node_tree.nodes["Emission"].inputs["Strength"]

        gold_mats = [kit.principled("Gold grain of light %d" % i, "#E8C27A", rough=0.35, emit=c, emit_strength=2.4)
                     for i, c in enumerate(CURRENT_GOLD)]
        rose_mats = [kit.principled("Rose grain of light %d" % i, "#F0B0C8", rough=0.35, emit=c, emit_strength=2.4)
                     for i, c in enumerate(CURRENT_ROSE)]
        nine_mats = [kit.principled("Grain of light %d" % i, "#E8C27A", rough=0.35, emit=c, emit_strength=2.2)
                     for i, c in enumerate(GLOW9)]
        self.light_mats = gold_mats + rose_mats + nine_mats
        for k, mt in enumerate(self.light_mats):
            self.power["light%d" % k] = mt.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        meshes = {mt.name: kernel_mesh("Kernel " + mt.name, mt) for mt in self.light_mats}

        def kernel(name, mat):
            ob = kit.link(bpy.data.objects.new(name, meshes[mat.name]))
            ob.hide_render = True
            return ob

        # soil sparks: from the ring up into the strokes of "Please, after you."
        self.sparks = []
        for i in range(120):
            mt = gold_mats[i % 2]
            self.sparks.append(dict(ob=kernel("Soil spark", mt), a=rng.uniform(0, math.tau), r=rng.uniform(0.05, 0.3),
                                    u=rng.random(), h=rng.uniform(0.02, 0.06), s=rng.uniform(0.7, 1.3)))
        # pink-gold grains: from the rim stalks' heads, once round the seedling, into the Consideration letters
        self.pinks = []
        for i in range(260):
            mt = rose_mats[i % 2] if i % 3 else gold_mats[i % 2]
            self.pinks.append(dict(ob=kernel("Pink-gold grain", mt), src=i % max(1, len(self.rim_stalks)),
                                   r=rng.uniform(0.25, 0.6), w=rng.uniform(0.8, 1.3) * rng.choice((-1, 1)),
                                   t0=89.28 + rng.uniform(0.0, 5.2), u=rng.random(), s=rng.uniform(0.7, 1.3)))
        # the currents: gold on the left, rose on the right; every seventh grain takes one of the nine colours
        self.currents = []
        for side in (0, 1):
            outline = emblem_outline(side, N_CURRENT)
            order = rng.sample(range(N_CURRENT), N_CURRENT)
            for k in range(N_CURRENT):
                mt = nine_mats[k % 9] if k % 7 == 0 else (gold_mats if side == 0 else rose_mats)[k % 2]
                self.currents.append(dict(ob=kernel("Grain of light", mt), side=side, ph=rng.random(),
                                          h=rng.random(), sp=rng.uniform(0.7, 1.3), slot=outline[order[k]],
                                          lag=rng.random(), depth=rng.uniform(*HEART_DEPTH),
                                          rise=104.88 + 0.28 * (k % 9) + rng.uniform(0, 4.0)))
        # the swirl between them: grains that settle onto a sphere round the Earth
        self.swirl = []
        golden = math.pi * (3 - math.sqrt(5))
        for k in range(N_SWIRL):
            z = 1 - 2 * (k + 0.5) / N_SWIRL
            r = math.sqrt(1 - z * z)
            on_sphere = Vector((r * math.cos(golden * k), r * math.sin(golden * k), z))
            mt = gold_mats[k % 2] if k % 3 else nine_mats[k % 9]
            self.swirl.append(dict(ob=kernel("Grain of the globe", mt), at=on_sphere, ph=rng.random(),
                                   h=rng.random(), lag=rng.random()))
        self.planet = earth()
        self.planet.hide_render = True

        # dew glints: four-point stars in the nine colours on a few drops at a time
        self.glints = []
        star = [(0, 0, 0), (1, 0, 0), (0, 0.08, 0), (-1, 0, 0), (0, -0.08, 0), (0, 0, 0.08), (0, 1, 0), (0, 0, -0.08),
                (0, -1, 0)]
        sf = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (0, 5, 6), (0, 6, 7), (0, 7, 8), (0, 8, 5)]
        self.glint_mats = [kit.emission("Dew glint %d" % i, c, 6.0) for i, c in enumerate(GLOW9)]
        for i, mt in enumerate(self.glint_mats):
            self.power["glint%d" % i] = mt.node_tree.nodes["Emission"].inputs["Strength"]
        for i in range(6):
            self.glints.append(kit.mesh_obj("Dew glint", star, sf, self.glint_mats[i % 9]))

        # the words (concert bible, section 5): every piece is an fx.Line, and each expression comes in its own way
        self.words = [self.lettering(w) for w in WORDS]
        self.build_fx()
        self.dimmer = None                 # read before the first frame (Dimmer)

    # ----------------------------------------------------------------------------------------------- lettering
    # How each expression's three lines arrive (name, phrase, meaning). Concession gives way: the fallen grain's light
    # writes it, and its meaning rises word by word. Respect bows: the name drops in with one soft overshoot, the
    # phrase rises word by word like the bowed heads lifting, the meaning is written. Consideration notices: the name
    # rises letter by letter, the phrase is handed down (drop), the meaning is written.
    ENTRANCES = {"Concession": ("write", "write", "rise"), "Respect": ("drop", "rise", "write"),
                 "Consideration": ("rise", "drop", "write")}

    def lettering(self, w):
        base = Vector((w["at"][0], w["at"][1], 0.0))
        cam = Vector(w["cam"])
        yaw = math.atan2(cam.x - base.x, -(cam.y - base.y))
        rot = (math.radians(84), 0.0, yaw)
        turn = Euler(rot).to_matrix()
        across, up = turn @ Vector((1, 0, 0)), turn @ Vector((0, 1, 0))
        halo = w["key"] in ("Respect", "Consideration")
        bodies = ((w["key"].upper(), "jost-latin-500-normal.ttf", 1.25, w["name_in"], 1.4),
                  ("\n".join(w["lines"]), "cormorant-garamond-latin-600-italic.ttf", 1.0, w["phrase"][0],
                   w["phrase"][1] - w["phrase"][0]),
                  (w["meaning"], "cormorant-garamond-latin-500-normal.ttf", 1.0, w["meaning_in"][0],
                   w["meaning_in"][1] - w["meaning_in"][0]))
        parts = []
        for j, ((body, font, spacing, t_in, dur), how) in enumerate(zip(bodies, self.ENTRANCES[w["key"]])):
            size = w["sizes"][j]
            rows = body.split("\n")
            if how == "rise":                  # one Line per letter (the name) or per word, risen in turn
                units = [(u, r) for r, row in enumerate(rows) for u in (list(row) if j == 0 else row.split())]
            else:
                units = [(body, 0)]
            name = "%s line %d" % (w["key"], j)
            lines = [fx.Line(name if len(units) == 1 else "%s %02d" % (name, k), u, kit.FONTS / font, size, (0, 0, 0),
                             core=w["text_colour"], accent=w["hues"][1] if j else w["glow"], strength=(2.6, 2.4, 2.2)[j],
                             rot=rot, spacing=spacing) for k, (u, _) in enumerate(units)]
            for ln in lines:
                ln.mat["no_dim"] = True
            bpy.context.view_layer.update()
            homes = []
            centre = base + Vector((0, 0, w["z"][j]))
            if len(units) == 1:
                homes.append(centre)
            else:                              # set the pieces side by side, row under row, centred like the whole
                gap = (0.34 if j == 0 else 0.30) * size
                for r in range(len(rows)):
                    ks = [k for k, (_, rr) in enumerate(units) if rr == r]
                    widths = [lines[k].ob.dimensions.x for k in ks]
                    x = -0.5 * (sum(widths) + gap * (len(ks) - 1))
                    row_up = (0.5 * (len(rows) - 1) - r) * 1.18 * size
                    for k, wd in zip(ks, widths):
                        homes.append((k, centre + across * (x + 0.5 * wd) + up * row_up))
                        x += wd + gap
                homes = [h for _, h in sorted(homes, key=lambda kh: kh[0])]
            for ln, h in zip(lines, homes):
                ln.home = h.copy()
                ln.ob.location = h
            n = len(lines)
            gap_t = min(0.16, max(0.05, (dur - 0.6) / max(1, n - 1)))
            starts = [float(x) for x in fx.stagger(n, t_in, gap_t)] if n > 1 else [float(t_in)]
            halos = []
            if halo:                           # the dark halo behind the pale letters (look fixes, 2026-12-04)
                for ln in lines:
                    hl = fx.Line("Halo " + ln.ob.name, ln.ob.data.body, kit.FONTS / font, size, (0, 0, 0),
                                 core=HALO_HUES[0], accent=HALO_HUES[1], strength=0.15, rot=(0, 0, 0), spacing=spacing)
                    hl.mat["no_dim"] = True
                    hl.ob.data.offset = HALO_OFFSET[j] * size
                    hl.ob.parent = ln.ob
                    hl.ob.location = (0.0, 0.0, -0.007)
                    hl.ob.visible_shadow = False
                    hl.ob.hide_render = True
                    halos.append(hl)
            # ob and dims: the soil sparks and the pink-gold grains settle into the phrase's strokes (place_grains)
            parts.append(dict(lines=lines, homes=homes, halos=halos, how=how, starts=starts, t_in=t_in, dur=dur,
                              z=w["z"][j], strength=(2.6, 2.4, 2.2)[j], size=size, ob=lines[0].ob,
                              dims=lines[0].ob.dimensions.copy()))
        return dict(w=w, parts=parts, base=base, yaw=yaw)

    # ----------------------------------------------------------------------------------------------- effects
    def build_fx(self):
        """The learned effects of concert bible section 4 and Song 6's own in section 8, each with its time
        (S06-FILM-PLAN.md, section 0)."""
        cam = self.cam
        # S1/S2 sparkle in three sizes: over the furrow (14 to 60), round the clearing (84 to 106) and wide over the
        # valley (55 to the ending); all follow the arc, and the big hits lift them
        pal = ["#FFE9C4", "#FFD9A0", "#FFB8C6", "#C8B6FF", "#A9E5C0"]
        self.sparkle = []
        for name, lo, hi, far, fine, grow, seed, span in (
                ("Dew sparkle over the furrow", (-1.6, -3.2, 0.08), (1.6, 3.0, 1.5), 40, 260, 1.0, 61, (14.0, 60.0)),
                ("Dew sparkle round the clearing", (2.2, 10.6, 0.1), (6.0, 16.6, 2.0), 40, 260, 1.0, 62,
                 (84.0, 106.0)),
                ("Morning sparkle over the valley", (-14.0, 4.0, 1.0), (14.0, 46.0, 15.0), 90, 700, 4.0, 63,
                 (55.0, TCL + 3.0))):
            lights, update = fx.sparkle_tiers(name, lo, hi, pal, far=far, fine=fine, seed=seed, strength=5.0)
            if grow != 1.0:                    # far lights a little larger, the fine ones larger still
                lights.place(sizes=lights.s * np.r_[np.full(far, 1.6), np.full(fine, grow)])
            self.sparkle.append((lights, update, span))

        # L1, Song 6's own: a comet that follows the falling grain (32.9 to 33.68) and a glint where it lands
        self.grain_comet = fx.Comet("Comet with the falling grain", lambda s: tuple(self.grain_pos(s)[0]), "#FFD27A",
                                    head=0.0045, tail=40, seconds=0.5, spread=0.004, strength=12.0, seed=6)
        self.land_glint = fx.Stars("Glint where the grain lands", [tuple(G + Vector((0, 0, 0.012)))], 0.05,
                                   fx.rgb("#FFE2A8"), cam, eight=True, strength=10.0)

        # L1 at the sunrise (58.14): the first light runs down the valley toward the camera with the wave of wind
        def sunrise(s):
            u = ss(58.14, 60.9, s)
            p = Vector((7.0, 140.0, 7.0)).lerp(Vector((1.4, 9.0, 1.3)), u)
            p.z += 2.5 * math.sin(math.pi * u)
            return tuple(p)
        self.sun_comet = fx.Comet("Comet: the first light down the valley", sunrise, "#FFD9A0", head=0.07, tail=60,
                                  seconds=1.3, spread=0.4, strength=14.0, seed=8)

        # L1 in the bridge (104.88): a gold and a rose light spiral up out of the clearing and lift the currents
        def lift(side, t0):
            def path(s):
                u = ss(t0, t0 + 3.6, s)
                p = Vector((4.05, 14.3, 0.35)).lerp(Vector((4.0 * side, 30.0, 9.0)), u)
                a = 9.0 * u * side + (0.0 if side > 0 else math.pi)
                r = 0.25 + 0.8 * (1 - u)
                return tuple(p + Vector((r * math.cos(a), r * math.sin(a), 0.0)))
            return path
        self.lift_comets = [(fx.Comet("Comet: the %s current lifts" % nm, lift(side, t0), col, head=0.03, tail=50,
                                      seconds=1.0, spread=0.08, strength=13.0, seed=9 + k), t0)
                            for k, (nm, side, col, t0) in enumerate((("gold", -1, "#FFD27A", 104.88),
                                                                     ("rose", 1, "#FFB3CF", 105.62)))]

        # L2 call and answer on the listening row (Respect, 70 to 80): a glint calls from one head; arcs of light reach
        # its three nearest neighbours in turn (fx.nearest, fx.stagger) and each answers with its own glint, while the
        # caller is kept bright and the others wait dimmer (fx.spotlight). Only heads clear of the words are used.
        tops = {}
        for r in self.row:
            me = r["ob"].data
            if me.name not in tops:
                co = np.empty(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3)
                tops[me.name] = Vector(co[int(np.argmax(co[:, 2]))])
            r["top"] = tops[me.name]
        rest = [Matrix.Translation(r["foot"]) @ Matrix.Rotation(r["yaw"], 4, "Z") @ Matrix.Scale(r["scale"], 4)
                @ r["top"] for r in self.row]
        word_x = next(w["at"][0] for w in WORDS if w["key"] == "Respect")
        pool = [i for i in range(0, len(self.row), 3) if abs(rest[i].x - word_x) > 1.05]
        bars = [b for b in DOWNBEATS if 70.0 <= b <= 79.8][::2][:4]
        self.calls = []
        for k, tc in enumerate(bars):
            side = [i for i in pool if (rest[i].x < word_x) == (k % 2 == 0)]
            src = side[len(side) // 2]
            near = [side[i] for i in fx.nearest([rest[i] for i in side], rest[src], k=4) if side[i] != src][:3]
            arcs = [fx.arc("Call and answer %d.%d" % (k, i), rest[src], rest[i], 0.22, "#97A5FA", width=0.0024,
                           strength=5.0) for i in near]
            tc = float(tc)
            starts = [float(x) for x in fx.stagger(3, tc + 0.3, 0.24)]
            self.calls.append(dict(t=tc, heads=[src] + near, arcs=arcs, starts=starts,
                                   power=[a[0].data.materials[0].node_tree.nodes["Emission"].inputs["Strength"]
                                          for a in arcs]))
        n_glint = 4 * len(self.calls)
        self.call_glints = fx.Stars("Call and answer glints", np.zeros((max(1, n_glint), 3)), 0.04,
                                    fx.rgb("#C9D1FF"), cam, eight=True, strength=10.0)

        # L3 and G3, warmth that stays: the furrow soil warms outward from where the grain fell (33.68 to 47), and the
        # far valley turns gold as the sunrise's light rolls toward the camera (58.14 to 66)
        self.warm_furrow = fx.add_sweep(self.furrow_soil, tuple(G), "#6E4A2C", soft=0.8)
        self.warm_valley = fx.add_sweep(self.carpet, (0.0, 262.0, 0.0), "#E8B45E", soft=25.0)

        # C3, Song 6's own: a ring of golden grains round the hero ear at the sunrise climax (55 to 65); the camera
        # rises past it, so the near grains sweep by faster than the far ones
        bead_mat = kit.emission("Grain of the ring round the ear", "#FFCF7A", 3.2)
        self.ring_power = bead_mat.node_tree.nodes["Emission"].inputs["Strength"]
        bead = kit.uv_sphere("Grain of the ring", 0.006, (0, 0, 0), bead_mat, seg=10, rings=6)
        bead.scale = (0.65, 0.65, 1.0)
        self.ring_hub = fx.link(bpy.data.objects.new("Ring round the hero ear", None))
        self.ring_items, self.ring_spin = fx.ring_of(bead, 30, 0.42, seed=6, height=0.16, size=(0.7, 1.6))
        for ob in self.ring_items:
            ob.parent = self.ring_hub
        bead.hide_render = True

        # C4, one reveal: a wheat leaf crosses the lens (85.9 to 87.0) and uncovers the track to the clearing
        self.leaf = fx.leaf("Wheat leaf across the lens", length=0.5, width=0.075, colour="#A98F4E")
        self.leaf.hide_render = True

        # S3/S5 and C5: at the last climax a heart of light gathers from the field up (glitter, 118.16 to 121.8),
        # shines through the peak and gives its light to the emblem's two hearts as the currents gather (124.8 on)
        shape = fx.paper_heart("Heart of light (shape)", size=5.6, fold=0.08)
        shape.location = (0.0, 33.0, 9.0)
        bpy.context.view_layer.update()
        self.heart_fig = fx.LightFigure("Heart of light", shape, "glitter", cam, count=4200, seed=12, size=0.034,
                                        strength=11.0)
        self.heart_power = []
        for ob in (self.heart_fig.lights.ob, self.heart_fig.anchors.ob):
            s = ob.data.materials[0].node_tree.nodes["Emission"].inputs["Strength"]
            self.heart_power.append((s, float(s.default_value)))
            ob.hide_render = True

        # the bursts on the big hits: one warm lamp from the sun's side, aimed where the camera looks
        self.burst_lamp = kit.area((0, 0, 6), (0, 1, 0), "#FFD7A0", 0, 8, "Burst of morning light")
        self.burst_lamp.visible_camera = False
        self.burst_lamp.visible_volume_scatter = False

    # ----------------------------------------------------------------------------------------------- builders
    def clods(self, rng, mat):
        """Soil clods, 1 to 6 cm, scattered along the furrow (about 400), one mesh."""
        buf = MeshBuf()
        for i in range(400):
            x = rng.uniform(-0.5, 0.5)
            if abs(x - TRENCH_X) < 0.07:
                continue
            y = rng.uniform(-13.8, 11.8)
            if math.hypot(x - G.x, y - G.y) < 0.4:
                continue
            r = rng.uniform(0.005, 0.03)
            buf.ellipsoid((x, y, r * 0.15), (rng.uniform(-.3, .3), rng.uniform(-.3, .3), 1),
                          (r * rng.uniform(0.8, 1.3), r * rng.uniform(0.7, 1.1), r * rng.uniform(0.5, 0.8)), 0, 3, 5,
                          spin=rng.uniform(0, 3))
        buf.object("Soil clods", [mat])

    def young_plant(self, name, rng, sprout):
        """The sprout (a pale coleoptile that splits to release one unrolling leaf) or the late seedling (two-leaf
        young wheat). 1 unit tall at scale 1 (scaled per frame)."""
        buf = MeshBuf()
        if sprout:
            buf.tube([(0, 0, 0), (0.0, 0.0, 0.5), (0.02, 0.0, 0.8), (0.03, 0, 0.86)], [0.05, 0.045, 0.035, 0.0], 8, 1)
            buf.blade((0.01, 0, 0.6), (1.0, 0.3), 0.55, 0.06, 0.55, 0.25, 0.6, 0, 10)
        else:
            buf.tube([(0, 0, 0), (0.0, 0.0, 0.35), (0.01, 0, 0.42)], [0.03, 0.025, 0.0], 8, 0)
            buf.blade((0, 0, 0.18), (1.0, 0.2), 0.75, 0.05, 0.75, 0.42, 0.8, 0, 10)
            buf.blade((0, 0, 0.30), (-0.8, -0.4), 0.85, 0.05, 0.85, 0.40, -0.7, 0, 10)
        coleo = kit.principled(name + " coleoptile", "#E7E3C0", rough=0.5, sss=0.4)
        return buf.object(name, [self.young, coleo])

    def flowers(self):
        rng = random.Random(909)
        heads = [flower_head("Cornfield flower %s" % k, c, k, rng) for k, c in FLOWERS]
        pts, opens, kinds = [], [], []
        cx, cy, cr = CLEARING
        while len(pts) < 900:
            zone = len(pts) % 3
            if zone == 0:          # in the clearing, round the seedling
                a, r = rng.uniform(0, math.tau), rng.uniform(0.45, cr - 0.1)
                x, y, z = cx + r * math.cos(a), cy + r * math.sin(a), rng.uniform(0.06, 0.32)
            elif zone == 1:        # along the track's edges, among the near heads
                x = rng.choice((TRACK[0] - rng.uniform(0.0, 0.5), TRACK[1] + rng.uniform(0.0, 0.5)))
                y, z = rng.uniform(TRACK[2], TRACK[3]), rng.uniform(0.75, 1.0)
            else:                  # out in the field beyond the clearing, among the heads
                x, y, z = rng.uniform(-3, 9), rng.uniform(15.5, 30), rng.uniform(0.85, 1.05)
            if math.hypot(x - SEEDLING[0], y - SEEDLING[1]) < 0.3:
                continue
            pts.append((x, y, z))
            # each opens when a grain of light lands beside it: a wave out from the clearing, the nine kinds
            # arriving 0.28 s apart (Song 3's staggered arrivals)
            d = math.hypot(x - cx, y - cy)
            opens.append(104.88 + 0.9 + min(10.0, d * 0.55) + 0.28 * (len(pts) % 9) + rng.uniform(0, 0.6))
            kinds.append(len(pts) % 9)
        ob = kit.mesh_obj("Cornfield flowers", pts, [], None)
        a = ob.data.attributes.new("open_at", "FLOAT", "POINT")
        a.data.foreach_set("value", opens)
        k = ob.data.attributes.new("kind", "INT", "POINT")
        k.data.foreach_set("value", kinds)
        coll = bpy.data.collections.new("Cornfield flower heads")
        bpy.context.scene.collection.children.link(coll)
        for h in heads:
            for c in tuple(h.users_collection):
                c.objects.unlink(h)
            coll.objects.link(h)
        bpy.context.view_layer.layer_collection.children[coll.name].exclude = True
        tree = bpy.data.node_groups.new("Cornfield flowers", "GeometryNodeTree")
        tree.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        ob.modifiers.new("Cornfield flowers", "NODES").node_group = tree
        N, L = tree.nodes, tree.links
        gin, gout = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
        time = N.new("GeometryNodeInputSceneTime").outputs["Seconds"]
        at = N.new("GeometryNodeInputNamedAttribute")
        at.data_type = "FLOAT"
        at.inputs["Name"].default_value = "open_at"
        kind = N.new("GeometryNodeInputNamedAttribute")
        kind.data_type = "INT"
        kind.inputs["Name"].default_value = "kind"

        def m(op, a, b=None):
            n = N.new("ShaderNodeMath")
            n.operation = op
            for s, v in zip(n.inputs, (a, b)):
                if v is None:
                    continue
                if isinstance(v, bpy.types.NodeSocket):
                    L.new(v, s)
                else:
                    s.default_value = v
            return n.outputs[0]

        u = m("MINIMUM", 1.0, m("MAXIMUM", 0.0, m("DIVIDE", m("SUBTRACT", time, at.outputs["Attribute"]), 1.2)))
        u = m("MULTIPLY", m("MULTIPLY", u, u), m("SUBTRACT", 3.0, m("MULTIPLY", u, 2.0)))
        self.flower_on = N.new("ShaderNodeValue")
        self.flower_on.outputs[0].default_value = 1.0
        scale = m("MULTIPLY", m("ADD", 0.02, m("MULTIPLY", u, 0.98)), self.flower_on.outputs[0])
        cinfo = N.new("GeometryNodeCollectionInfo")
        cinfo.inputs["Collection"].default_value = coll
        cinfo.inputs["Separate Children"].default_value = True
        cinfo.inputs["Reset Children"].default_value = True
        inst = N.new("GeometryNodeInstanceOnPoints")
        L.new(gin.outputs[0], inst.inputs["Points"])
        L.new(cinfo.outputs[0], inst.inputs["Instance"])
        inst.inputs["Pick Instance"].default_value = True
        L.new(kind.outputs["Attribute"], inst.inputs["Instance Index"])
        L.new(scale, inst.inputs["Scale"])
        hidden = N.new("GeometryNodeDeleteGeometry")       # unopened buds are not drawn at all
        hidden.domain = "INSTANCE"
        L.new(inst.outputs[0], hidden.inputs["Geometry"])
        L.new(m("LESS_THAN", time, m("SUBTRACT", at.outputs["Attribute"], 0.05)), hidden.inputs["Selection"])
        L.new(hidden.outputs[0], gout.inputs[0])
        self.flower_obj = ob
        # their stems, under the heads in the field (the clearing's flowers are low and stemless)
        buf = MeshBuf()
        for (x, y, z) in pts:
            if z > 0.5:
                buf.tube([(x, y, 0.0), (x + 0.01, y, z * 0.5), (x, y, z - 0.01)], [0.0018, 0.0015, 0.0012], 4, 0)
        self.stems = buf.object("Cornfield flower stems", [self.young])
        self.flower_pts = pts

    # ----------------------------------------------------------------------------------------------- per frame
    def motion_blur(self):
        movers = [self.cam, self.grain, self.hero] + [p["ob"] for p in self.sparks + self.pinks + self.currents
                                                      + self.swirl]
        movers += [r["ob"] for r in self.row] + [r["ob"] for r in self.rim_stalks] + [self.planet]
        movers += [self.leaf, self.ring_hub]
        return Shutter(self.sc, FPS, movers)

    def instance_particles(self):
        from particles import Field

        return Field("Dawn motes and glitter over the wheat", count=2700, bounds=((-14, -16, 0.2), (14, 60, 14)),
                     sizes=(0.002, 0.014), speed=(0.03, 0.12), kinds=("glitter",), seed=66, emission=1.6)

    def reading(self, t):
        return max((ss(p["t_in"] - 0.2, p["t_in"] + 0.6, t) * (1 - ss(w["w"]["leave"][0], w["w"]["leave"][1] + 0.5, t))
                    for w in self.words for p in w["parts"]), default=0.0)

    def update_particles(self, t, field):
        amount = (0.15 + 0.85 * energy(t) + 0.5 * burst(t)) * (1 - 0.6 * ss(PASTEL[0], PASTEL[1] + 2, t))
        field.set_amount(amount * (1 - 0.85 * self.reading(t)))

    def select_emitters(self):
        """Mark the glowing materials for the glow pass (passes.emitter links a Value node into each emission
        strength and returns it: from now on the per-frame strengths are set there)."""
        moved = {}
        mats = [self.sun_mat, self.ring_mat, self.ring_fill_mat] + self.light_mats + self.glint_mats
        for m in mats:
            tree = m.node_tree
            shader = next(n for n in tree.nodes if n.type in {"EMISSION", "BSDF_PRINCIPLED"})
            s = shader.inputs["Strength"] if shader.type == "EMISSION" else shader.inputs["Emission Strength"]
            moved[s.as_pointer()] = passes.emitter(m)
        moved[self.power["grain"].as_pointer()] = passes.emitter(self.grain_mat, hero=True)
        for w in self.words:                 # the lettering's light is set on the glow pass's value from now on
            for p in w["parts"]:
                for ln in p["lines"]:
                    ln.sock["power"] = passes.emitter(ln.mat)
        self.power = {k: moved.get(v.as_pointer(), v) for k, v in self.power.items()}

    # the hero ear
    def hero_bow(self, t):
        bow = 0.25 + 0.55 * ss(22.62, 31.48, t)                       # it bows lower over the furrow
        bow += 0.05 * math.sin(2 * math.pi * 1.7 * t) * ss(32.9, 33.0, t) * (1 - ss(33.1, 33.25, t))   # shiver
        bow -= 0.35 * ss(33.2, 36.0, t)                               # lighter once it has given
        bow += 0.12 * ss(58.14, 64, t)                                # ripe in the morning wind
        return max(0.0, min(1.0, bow))

    def hero_points(self, t, idx):
        k = self.hero_bow(t)
        co = bend_coords(self.hero_basis[idx], self.hero_h, HERO_BEND * k, hy=self.hero_hy)
        mw = np.array(self.hero_matrix(t))
        return co @ mw[:3, :3].T + mw[:3, 3]

    def hero_matrix(self, t):
        """The hero ear's place: its foot fixed, swaying with the field's wind at reduced strength."""
        gx, gy = gust_push(t, *HERO_FOOT)
        sway = 0.025 * wind_level(t) * math.sin(0.9 * t + 0.4) * (1 - ss(31.0, 32.6, t) * (1 - ss(34.0, 36.0, t)))
        return (Matrix.Translation((HERO_FOOT[0], HERO_FOOT[1], 0.0)) @ Matrix.Rotation(gy * 0.4, 4, "Y")
                @ Matrix.Rotation(gx * 0.4 + sway, 4, "X") @ Matrix.Rotation(-1.2, 4, "Z") @ Matrix.Scale(HERO_SCALE, 4))

    def hero_head(self, t=None):
        t = self.t if t is None else t
        pts = self.hero_points(t, self.hero_head_idx)
        return tuple(pts[int(np.argmax(pts[:, 2]))])

    def grain_pos(self, t):
        """Where the grain is: on the ear until 32.9, loosening with a shiver, falling to land on 33.68, then on G."""
        start = Vector(self.hero_points(min(t, 32.9), [self.grain_idx])[0])
        if t < 32.9:
            return start, 0.0
        if t >= 33.68:
            return G.copy(), 1.0
        u = (t - 32.9) / 0.78
        loose = ss(0.0, 0.25, u)
        shiver = 0.002 * math.sin(90 * t) * (1 - loose)
        fall = max(0.0, (u - 0.2) / 0.8)
        fall = fall * fall
        p = start.lerp(G, fall) + Vector((shiver + 0.03 * math.sin(math.pi * fall), 0, 0))
        return p, fall

    def resolve(self, name):
        if name == "hero_head":
            return self.hero_head(self.t)
        # the look follows the falling grain a little behind it (the mean of its last 0.6 s), so the tilt is gentle
        pts = [self.grain_pos(self.t - 0.1 * k)[0] for k in range(7)]
        return tuple(sum(pts, Vector()) / len(pts))

    def frame(self, t):
        self.t = t
        if self.dimmer is None:
            self.dimmer = Dimmer(self.sc, extra=[self.sky_power])
        self.dimmer.restore()
        E = energy(t)
        B = burst(t)
        calm = 0.2 + 0.8 * E                   # nearly still in the lows (concert bible, section 3)
        L = loud(t)
        bt = beat(t)
        d = dawn(t)
        pastel = ss(*PASTEL, t) if self.depth_composite else 0.0
        fade = 1.0 if self.depth_composite else 1 - ss(TCL + 0.4, FADE_END, t)
        final = ss(115.32, 118.16, t) * (1 - ss(TCL + 1.0, TCL + 4.0, t))

        # camera; while a word is read the look rests on it (Song 7's AIMS), so the spline's swing between keys
        # far apart never carries the words off centre
        pos, tgt, lens, fstop = cam_at(t, self.resolve)
        for w in WORDS:
            k = ss(w["name_in"] - 1.2, w["name_in"] + 0.6, t) * (1 - ss(w["leave"][0] + 0.2, w["leave"][1] + 1.0, t))
            if k > 0:
                tgt = tgt.lerp(Vector((w["at"][0], w["at"][1], w["z"][1] - 0.04)), k)
        # a camera operator's breath: a few millimetres of slow drift and a fraction of a degree of roll, so no
        # move is mechanically smooth (pure sines of t, so every frame is still a function of t alone)
        pos = pos + calm * Vector((0.010 * math.sin(0.37 * t) + 0.005 * math.sin(0.91 * t + 1.0),
                                   0.007 * math.sin(0.29 * t + 2.0), 0.008 * math.sin(0.43 * t + 0.5)))
        roll = calm * math.radians(0.35) * math.sin(0.21 * t + 0.8) * (1 - ss(TCL - 1.0, TCL, t))
        # the climaxes bank: a gentle lean into the sunrise glide, a bigger one through the final dive and crane
        roll += math.radians(3.5) * math.sin(math.pi * ss(57.5, 68.5, t))
        roll -= math.radians(5.0) * math.sin(math.pi * ss(115.92, 124.8, t))
        cam = self.cam
        cam.location = pos
        quat = (tgt - pos).to_track_quat("-Z", "Y")
        cam.rotation_euler = (quat @ Quaternion((0.0, 0.0, 1.0), roll)).to_euler()
        cam.data.lens = lens
        cam.data.dof.aperture_fstop = fstop
        cam.data.dof.focus_distance = (tgt - pos).length
        self.sc.view_settings.exposure = math.log2(max(1e-4, fade))

        # sky, sun and light (plan 4.4)
        for e, b, g, p in zip(self.ramp.elements, BLUE, GOLD, PASTEL_SKY):
            c = mix(b, g, d)
            c = tuple(c[k] * (1 + 0.15 * final) for k in range(3)) + (1,)
            e.color = mix(c, p, pastel)
        sv = sun_vector(t, self.sun_offset)
        el = math.degrees(math.asin(sv.z))
        above = el - ridge_angle(pos, SUN_DIR)                         # how far the sun stands over the ridge
        self.sun_vec.default_value = tuple(sv)
        self.sun_disc.location = tuple(pos + sv * SUN_DIST)
        self.sun_disc.hide_render = pastel > 0.9 or (ss(125.4, 129.0, t) > 0.99 and self.depth_composite)
        self.power["sun"].default_value = (3.5 + 3.0 * d) * (1 - ss(125.4, 129.0, t) * (1 if self.depth_composite
                                                                                      else 0))
        self.halo.default_value = mix((0.5, 0.22, 0.25, 1), kit.hex_rgb("#FFB070", 1), ss(-1.0, 1.0, above))
        # the sunrise wide (64.8): a broad, strong halo, a larger sun and a wave of light that rides the gust
        rise = ss(LOOK_GATE, 64.0, t) * (1 - ss(76.0, 84.0, t))
        wave = math.exp(-((t - 65.6) / 1.4) ** 2) * ss(LOOK_GATE, 62.0, t)
        self.halo_gain.default_value = 0.6 + 0.8 * d + 2.4 * rise + 1.2 * wave
        self.halo_shape.default_value = rise
        if rise > 0:
            # the mix factor stops at 1, so the halo grows by its colour: warmer and up to three times as bright
            warm = mix(self.halo.default_value, kit.hex_rgb("#FF9A4A", 1), 0.6 * rise)
            self.halo.default_value = tuple(c * (1 + 2.0 * rise) for c in warm[:3]) + (1,)
        self.sun_disc.scale = (1.0 + 1.6 * rise,) * 3
        self.sky_power.default_value = ((0.9 + 0.35 * d) * (1 + 0.15 * final) * (1 - 0.22 * rise)
                                        * (1 - 0.25 * veil(t)) + 1.4 * pastel)
        self.halo_gain.default_value += 1.4 * B             # the big hits flare the sun's halo, warm, never white
        self.sun.rotation_euler = (-sv).to_track_quat("-Z", "Y").to_euler()
        self.sun.data.energy = ((4.2 * ss(-0.5, 2.0, above) + 1.0 * d) * (1 + 0.15 * final + 0.6 * wave)
                                * (1 - 0.5 * veil(t)) + 2.0 * pastel)
        self.fill.data.energy = 2600 * (1 - 0.7 * d) + 1200 * pastel * (1 - 0.75 * ss(LOOK_GATE, 61.0, t))
        # waves of light roll over the field once the camera rises above it (look fixes; 0 before, so unchanged)
        for amount, clock in self.waves:
            amount.default_value = ss(105.0, 109.0, t)
            clock.default_value = 0.11 * t
        self.mist_density.default_value = (0.012 - 0.001 * ss(34, 58, t) - 0.005 * ss(58, 70, t)) * (1 - 0.5 * pastel)
        self.mist_density.default_value *= 1.0 + 0.5 * (1 - E)   # G2/G5/D1 depth by tone: more haze in the lows
        self.mist_color.default_value = mix(kit.hex_rgb("#E3D2E8"), kit.hex_rgb("#FFE6D2"), d)
        for k, (ob, mat) in enumerate(self.ridges):
            b = mat.node_tree.nodes["Principled BSDF"]
            col = mix((0.20, 0.17, 0.34, 1), (0.95, 0.62, 0.52, 1), d)
            b.inputs["Emission Color"].default_value = mix(col, (1.6, 1.5, 1.7, 1), pastel)
            b.inputs["Emission Strength"].default_value = (0.55, 0.35, 0.18)[k] * (0.4 + 0.8 * d) * (1 + 2 * pastel)
        self.rim.data.energy = 380 * ss(22.0, 24.0, t) * (1 - ss(34.0, 36.0, t)) * (1 + 0.25 * ss(28.6, 29.6, t))
        self.key.data.energy = 14 * ss(20.0, 24.0, t) * (1 - ss(34.0, 37.0, t))
        self.young_ripe.default_value = ripeness(t)
        self.young_awn_ripe.default_value = ripeness(t)

        # wind: the breathing sway follows the loudness; the gust fronts roll from the downbeats
        wind = wind_level(t) * (1 - 0.4 * ss(16, 17, t) * (1 - ss(18.5, 19.5, t)))     # the dip: the wind calms
        for f in self.fields:
            f.set_wind(t, wind)
        # the furrow shoots grow (blades 47 to 58, ears rise and ripen 58 to 68)
        self.blades.grow.default_value = max(1e-3, 0.35 * ss(47.0, 58.0, t))
        self.blades.object.hide_render = t < 47.0
        self.shoot_ears.grow.default_value = max(1e-3, 0.9 * ss(57.0, 68.0, t))
        self.shoot_ears.object.hide_render = t < 57.0

        # the hero ear bows; its rim light; the grain loosens, falls and lands on the downbeat
        k = round(self.hero_bow(t), 5)
        if k != self.hero_bent:
            bent = bend_coords(self.hero_basis, self.hero_h, HERO_BEND * k, hy=self.hero_hy)
            self.hero.data.vertices.foreach_set("co", bent.astype(np.float32).ravel())
            self.hero.data.update()
            self.hero_bent = k
        self.hero.matrix_world = self.hero_matrix(t)
        gp, fall = self.grain_pos(t)
        self.grain.location = gp
        self.grain.scale = (0.0025,) * 3
        self.grain.rotation_euler = (math.pi / 2 * (1 if t >= 33.68 else fall), 0.3 + 4 * fall, 0.4)
        self.grain.hide_render = t < 22.0 or t > 50.0
        self.power["grain"].default_value = 2.4 * ss(31.0, 32.9, t) * (1 - 0.6 * ss(36.0, 44.0, t))
        # the soil takes it with a soft ring of gold
        age = t - 33.68
        on = ss(0.0, 0.3, age) * (1 - ss(2.0, 3.32, age))
        self.ring.hide_render = self.ring_fill.hide_render = on < 0.002
        rad = max(0.001, 0.35 * ss(0.0, 1.72, age))
        self.ring.location = (G.x, G.y, -0.035)
        self.ring.scale = (rad, rad, 1)
        self.power["ring"].default_value = on * (3.0 + 1.5 * bt)
        self.ring_fill.location = (G.x, G.y, -0.036)
        self.ring_fill.scale = (rad * 0.95,) * 2 + (1,)
        self.power["ring_fill"].default_value = on * 0.5

        # the sprout and the seedling
        sp = ss(44.84, 51.48, t)
        self.sprout.hide_render = sp < 0.003
        self.sprout.scale = (max(1e-3, 0.14 * sp / 0.86),) * 3
        self.sprout.rotation_euler = (0, 0, 0.6 + 0.05 * math.sin(0.4 * t))
        sd = 0.12 + 0.20 * ss(84.84, 102.0, t)
        self.seedling.scale = (sd / 0.42,) * 3
        self.seedling.rotation_euler = (0.03 * math.sin(0.5 * t), 0.03 * math.sin(0.37 * t), 0.4)

        # the listening row: one bow wave along it per bar (69.26 to 82.62), the lowest bow on the Amen, every head
        # rising together on the title line (82.38)
        bars = DOWNBEATS[(DOWNBEATS >= 69.0) & (DOWNBEATS <= 82.7)]
        for r in self.row:
            wave = 0.0
            if 69.26 <= t < 80.64:
                i = int(np.searchsorted(bars, t, side="right")) - 1
                a, b = bars[max(0, i)], bars[min(len(bars) - 1, i + 1)]
                u = (t - a) / max(0.5, b - a) * 1.6 - r["u"] * 0.6
                wave = math.sin(math.pi * min(1.0, max(0.0, u))) ** 2
            listen = 0.35 * ss(67.5, 70.5, t) + 0.65 * wave * ss(69.26, 70.0, t)
            listen = max(listen, ss(80.0, 80.9, t))
            listen *= 1 - ss(82.38, 83.0, t)
            gx, gy = gust_push(t, r["foot"].x, r["foot"].y)
            ang = math.radians(18) * listen
            tilt = Matrix.Rotation(ang, 4, "X") @ Matrix.Rotation(gy * 0.6, 4, "Y") @ Matrix.Rotation(gx * 0.6, 4,
                                                                                                         "X")
            r["ob"].matrix_world = (Matrix.Translation(r["foot"]) @ tilt @ Matrix.Rotation(r["yaw"], 4, "Z")
                                    @ Matrix.Scale(r["scale"], 4))
            r["listen"] = listen
        # the rim stalks lean in over the seedling (89.28 to 102.64), straightening as the words leave
        lean_k = ss(89.28, 91.5, t) * (1 - ss(102.64, 103.74, t))
        for r in self.rim_stalks:
            breath = 0.02 * math.sin(0.6 * t + r["phase"] * 6)
            gx, gy = gust_push(t, r["foot"].x, r["foot"].y)
            tilt = (Matrix.Rotation(gy * 0.6, 4, "Y") @ Matrix.Rotation(gx * 0.6, 4, "X"))
            r["ob"].matrix_world = (Matrix.Translation(r["foot"]) @ tilt @ Matrix.Rotation(r["yaw"], 4, "Z")
                                    @ Matrix.Rotation(-(r["lean"] * lean_k + breath), 4, "X"))

        # flowers: drawn from the bridge on (each opens on its own time in the Geometry Nodes)
        self.flower_obj.hide_render = t < 104.88
        self.stems.hide_render = t < 104.0

        self.place_words(t, pos, bt, pastel)
        self.place_grains(t, pos, bt, d, pastel)
        self.place_glints(t, pos, d)
        self.assemble_emblem(t)
        self.fx_frame(t, pos, tgt, sv, E, B)
        self.clear_view(t)
        self.dimmer.apply(stage_light(t))

    # ----------------------------------------------------------------------------------------------- grains
    def place_grains(self, t, pos, bt, d, pastel):
        # soil sparks: rise 2 to 6 cm from the ring, then settle along "Please, after you." as its trace passes
        word = self.words[0]
        phrase = word["parts"][1]
        p_ob = phrase["ob"]
        p_mw = world_matrix(p_ob)
        dims = phrase["dims"]
        for s in self.sparks:
            ob = s["ob"]
            t_land = phrase["t_in"] + s["u"] * phrase["dur"]
            if not 33.68 <= t <= 37.0 + 3.5 or t > t_land + 2.0:
                ob.hide_render = True
                continue
            ob.hide_render = False
            age = t - 33.68
            start = G + Vector((s["r"] * math.cos(s["a"]), s["r"] * math.sin(s["a"]), 0.004))
            hover = start + Vector((0, 0, s["h"] * ss(0.0, 1.2, age)))
            target = p_mw @ Vector((-dims.x / 2 + s["u"] * dims.x, (s["u"] * 7 % 1 - 0.5) * dims.y * 0.6,
                                                 0.0))
            fly = ss(t_land - 1.6, t_land, t)
            ob.location = hover.lerp(target, fly) + Vector((0, 0, 0.12 * math.sin(math.pi * fly)))
            ob.scale = (0.0018 * s["s"] * (1 - ss(t_land + 0.4, t_land + 2.0, t)),) * 3
            ob.rotation_euler = (t * 0.7 + s["a"], s["u"] * 5, 0.3 * t)
        # pink-gold grains: pour from the rim stalks' heads, once round the seedling, into the Consideration letters
        cword = self.words[2]
        c_mw = world_matrix(cword["parts"][1]["ob"])
        cd = cword["parts"][1]["dims"]
        S = Vector((SEEDLING[0], SEEDLING[1], 0.0))
        for g in self.pinks:
            ob = g["ob"]
            if not g["t0"] <= t <= 103.74 or not self.rim_stalks:
                ob.hide_render = True
                continue
            ob.hide_render = False
            rim = self.rim_stalks[g["src"] % len(self.rim_stalks)]["ob"]
            head = rim.matrix_world @ Vector((0, 0.06, 1.0))
            u = (t - g["t0"]) / 4.0                                  # 4 s: pour, circle once, then settle
            pour = ss(0.0, 0.3, u)
            a0 = math.atan2(head.y - S.y, head.x - S.x)
            circle = min(1.0, max(0.0, (u - 0.25) / 0.5))
            ang = a0 + g["w"] * math.tau * circle
            ring = S + Vector((g["r"] * math.cos(ang), g["r"] * math.sin(ang), 0.25 + 0.2 * math.sin(math.pi * circle)))
            p = head.lerp(ring, pour)
            tx = -cd.x / 2 + g["u"] * cd.x
            target = c_mw @ Vector((tx, ((g["u"] * 13) % 1 - 0.5) * cd.y * 0.7, 0.0))
            settle = ss(0.72, 1.0, u)
            p = p.lerp(target, settle)
            ob.location = p
            ob.scale = (0.0035 * g["s"] * (1 - ss(1.0, 1.6, u)) * (1 - ss(102.64, 103.74, t)),) * 3
            ob.hide_render = ob.scale[0] < 1e-4
            ob.rotation_euler = (t * 1.1 + g["u"] * 9, g["u"] * 4, t * 0.4)
        # the currents and the swirl
        rising = ss(104.88, 110.0, t)
        cross = ss(109.68, 113.78, t)
        cam = self.cam
        frame_h = None
        for c in self.currents:
            ob = c["ob"]
            on = ss(c["rise"], c["rise"] + 2.0, t)
            gather = ss(GATHER[0] + 3.6 * c["lag"], GATHER[0] + 3.6 * c["lag"] + 4.6, t)
            give = ss(*HEARTS_GIVE, t) if self.depth_composite else ss(TCL + 0.4, FADE_END, t)
            if on <= 0.0 or give >= 0.999:
                ob.hide_render = True
                continue
            ob.hide_render = False
            side = -1 if c["side"] == 0 else 1
            u = c["ph"]
            a = u * math.tau * 1.3 + t * 0.12 * side + c["h"] * 0.3
            r = 5.5 + 0.35 * (c["h"] - 0.5)
            cxx = side * 4.0 * (1 - 2 * cross)                     # the currents cross once, gold over rose
            centre = Vector((cxx * (1 - 0.6 * final_gather(t)), 30.0 - 4.0 * final_gather(t), 0.0))
            helix = centre + Vector((r * math.cos(a) * side, r * math.sin(a) * 0.8,
                                     2.0 + 9.0 * u * rising + 0.4 * (c["sp"] - 1)
                                     + (0.8 * math.sin(math.pi * cross) if c["side"] == 0 else 0.0)))
            start = Vector((helix.x, helix.y, 0.9))
            p = start.lerp(helix, on)
            if gather > 0:
                target = kit.camera_plane(self.sc, cam, tuple(c["slot"]), c["depth"])
                p = p.lerp(target, gather)
                if frame_h is None:
                    frame_h = 2 * c["depth"] * (cam.data.sensor_width / 2 / cam.data.lens) * 9 / 16
            size = 0.045 * (1 - 0.45 * gather) * (1 - give)
            ob.location = p
            ob.scale = (size * 0.6, size * 0.6, size)
            ob.rotation_euler = (a, c["ph"] * 9, a * 0.5 + 2.0 * gather)
        orb = ss(*GLOBE_FORM, t)
        gone = ss(*EARTH_GIVE, t) if self.depth_composite else ss(TCL + 0.4, FADE_END, t)
        centre_g = kit.camera_plane(self.sc, cam, EMBLEM_GLOBE[0], GLOBE_DEPTH)
        fh = 2 * GLOBE_DEPTH * (cam.data.sensor_width / 2 / cam.data.lens) * 9 / 16
        g_r = EMBLEM_GLOBE[1] * fh
        for s in self.swirl:
            ob = s["ob"]
            on = ss(108.0 + 6 * s["lag"], 110.0 + 6 * s["lag"], t)
            if on <= 0 or gone >= 0.999:
                ob.hide_render = True
                continue
            ob.hide_render = False
            a = s["ph"] * math.tau + 0.25 * t
            loose = Vector((2.6 * math.cos(a) * (0.6 + 0.4 * s["h"]), 30 + 2.2 * math.sin(a), 3.0 + 7.0 * s["h"]))
            settle = ss(GLOBE_FORM[0] + 1.6 * s["lag"], GLOBE_FORM[0] + 1.6 * s["lag"] + 2.2, t)
            onto = centre_g + cam.rotation_euler.to_matrix() @ (s["at"] * g_r * 1.05)
            p = loose.lerp(onto, settle)
            ob.location = p
            size = (0.04 * (1 - settle) + 0.012 * settle) * on * (1 - gone)
            ob.scale = (size * 0.6, size * 0.6, size)
            ob.rotation_euler = (a, s["h"] * 7, 0.3 * t)
        self.planet.hide_render = orb < 0.01 or gone > 0.995
        self.planet.location = centre_g
        self.planet.scale = (max(0.001, g_r * 0.97 * orb * (1 - gone)),) * 3
        self.planet.rotation_euler = (0.25, -0.2, 2.4 + 0.09 * t)
        # emission levels: brighter through each build, brightest in the final chorus, never white
        lift = 1.0 + 0.25 * ss(113.0, 118.16, t) + 0.1 * bt
        for k in range(len(self.light_mats)):
            self.power["light%d" % k].default_value = (2.4 if k < 4 else 2.2) * lift * (1 - 0.3 * pastel)

    # ----------------------------------------------------------------------------------------------- glints
    def glint_hosts(self, t):
        if t < 58.0:
            pts = self.hero_points(t, self.hero_dew_idx()) if self.hero_dew else np.zeros((0, 3))
            return pts
        if t < 86.0:
            out = []
            for r in self.row:
                mw = r["ob"].matrix_world
                out += [tuple(mw @ Vector(p)) for p in r["dew"][::6]]
            return np.array(out)
        out = []
        for r in self.rim_stalks:
            mw = r["ob"].matrix_world
            out += [tuple(mw @ Vector(p)) for p in r["dew"][::4]]
        return np.array(out) if out else np.zeros((0, 3))

    def hero_dew_idx(self):
        if not hasattr(self, "_dew_idx"):
            dew = np.array(self.hero_dew)
            # the dew vertices: the nearest basis vertex to each drop's centre (a drop is a small ellipsoid round it)
            tree = self.hero_basis
            self._dew_idx = [int(np.argmin(np.sum((tree - p) ** 2, axis=1))) for p in dew[::5]]
        return self._dew_idx

    def place_glints(self, t, pos, d):
        pts = self.glint_hosts(t) if t < TCL else np.zeros((0, 3))
        for i, ob in enumerate(self.glints):
            if len(pts) == 0:
                ob.hide_render = True
                continue
            cycle = 2.2 + 0.37 * i
            n = int((t + i * 0.83) // cycle)
            u = ((t + i * 0.83) % cycle) / cycle
            p = Vector(pts[(n * 7919 + i * 131) % len(pts)])
            twinkle = math.sin(math.pi * u) ** 3
            dist = (p - pos).length
            ob.hide_render = twinkle < 0.02 or dist > 12.0 or dist < 0.3
            ob.location = p
            size = 0.004 * dist * (0.6 + 0.4 * twinkle) * (1.6 if i == 0 else 1.0)
            ob.scale = (size,) * 3
            ob.rotation_euler = (pos - p).to_track_quat("Z", "Y").to_euler()
            ob.rotation_euler.rotate_axis("Z", 0.3 * t + i)
        for k in range(9):
            self.power["glint%d" % k].default_value = 5.0 + 3.0 * d
        for i, ob in enumerate(self.glints):     # each glint takes the colour of its turn
            cycle = 2.2 + 0.37 * i
            n = int((t + i * 0.83) // cycle)
            ob.data.materials[0] = self.glint_mats[(n + i * 4) % 9]

    # ----------------------------------------------------------------------------------------------- words
    def place_words(self, t, pos, bt, pastel):
        """Each line arrives its own way (ENTRANCES) and leaves in order, the name first (fx.Line.leave). On the
        bright morning a line is lit by writing it on, never by a fade up from dark."""
        for word in self.words:
            w = word["w"]
            dip = 0.0
            if w["key"] == "Respect":
                dip = sum(r.get("listen", 0.0) for r in self.row) / max(1, len(self.row))
            for j, p in enumerate(word["parts"]):
                strength = p["strength"] * (1 - 0.6 * ss(58.14, 66.0, t)) * (1 + 0.1 * bt)
                lift = Vector((0, 0, -0.02 * dip + 0.006 * math.sin(0.5 * math.pi * t + 1.7 * j)))
                leave_at = w["leave"][0] + 0.25 * j
                for k, (ln, home, t0) in enumerate(zip(p["lines"], p["homes"], p["starts"])):
                    ln.home = home + lift
                    ln.ob.location = ln.home
                    ln.strength = strength
                    full = ln.sock["full"] * 1.02
                    if p["how"] == "write":
                        ln.write(t, t0, seconds=p["dur"])
                        u = ss(t0, t0 + 0.05, t)
                    elif p["how"] == "rise":
                        ln.rise(t, t0, seconds=0.45 if j == 0 else 0.6, lift=0.8 if j == 0 else 0.6)
                        u = ss(t0, t0 + (0.45 if j == 0 else 0.6), t)
                        ln.sock["trace"].default_value = full * u
                    else:
                        ln.drop(t, t0, seconds=0.8, lift=1.2)
                        u = ss(t0, t0 + 0.3, t)
                        ln.sock["trace"].default_value = full * u
                    ln.sock["power"].default_value = strength if u > 0 else 0.0
                    ln.leave(t, leave_at)
                    gone = ss(leave_at, leave_at + 0.9, t)
                    if gone > 0:                       # it sinks and is unwritten, left to right, still lit
                        ln.sock["power"].default_value = strength
                        ln.sock["trace"].default_value = min(ln.sock["trace"].default_value, full * (1 - gone))
                    if p["halos"]:
                        hl = p["halos"][k]
                        hl.ob.hide_render = ln.ob.hide_render
                        hl.sock["trace"].default_value = ln.sock["trace"].default_value
                        hl.sock["power"].default_value = 0.15 * (not ln.ob.hide_render)

    # ----------------------------------------------------------------------------------------------- effects
    def fx_frame(self, t, pos, tgt, sv, E, B):
        cam = self.cam
        bpy.context.view_layer.update()
        # S1/S2 sparkle, following the arc and lifted by the hits
        level = 0.12 + 0.88 * E ** 1.5 + 0.8 * B
        for lights, update, (a, b) in self.sparkle:
            on = ss(a, a + 2.0, t) * (1 - ss(b - 2.0, b, t))
            lights.ob.hide_render = on < 0.003
            if on >= 0.003:
                update(t, level=level * on, drift=(0.0, 0.0, 0.015))

        # L1: the comet with the falling grain, and the glint where it lands
        g = ss(32.92, 33.05, t) * (1 - ss(33.68, 34.1, t))
        if g > 0.001:
            self.grain_comet.frame(t, gain=g, widen=1.0 + 2.0 * ss(33.4, 33.68, t))
        else:
            self.grain_comet.lights.ob.hide_render = True
        land = ss(33.6, 33.72, t) * (1 - ss(33.95, 35.2, t))
        self.land_glint.ob.hide_render = land < 0.002
        if land >= 0.002:
            self.land_glint.face(cam)
            self.land_glint.gain(np.array([land]))
        # L1: the first light down the valley at the sunrise, and the two lights that lift the currents
        g = ss(58.0, 58.3, t) * (1 - ss(60.6, 61.5, t))
        if g > 0.001:
            self.sun_comet.frame(t, gain=g, widen=1.0 + 1.5 * ss(59.8, 60.9, t))
        else:
            self.sun_comet.lights.ob.hide_render = True
        for comet, t0 in self.lift_comets:
            g = ss(t0 - 0.1, t0 + 0.25, t) * (1 - ss(t0 + 3.3, t0 + 4.2, t))
            if g > 0.001:
                comet.frame(t, gain=g, widen=1.0 + ss(t0 + 2.4, t0 + 3.6, t))
            else:
                comet.lights.ob.hide_render = True

        # L2: call and answer on the listening row (the arcs follow the heads as they bow)
        live = [r["ob"].matrix_world @ r["top"] for r in self.row]
        glint_p, glint_g = [], []
        for c in self.calls:
            src = live[c["heads"][0]]
            arrived = []
            for (ob, grow), i, st, power in zip(c["arcs"], c["heads"][1:], c["starts"], c["power"]):
                fade = 1 - ss(st + 1.7, st + 2.7, t)
                amount = float(ss(st, st + 0.7, t) * (fade > 0.002))
                if amount > 0.001:
                    end = live[i]
                    for k, q in enumerate(ob.data.splines[0].points):
                        u = k / (len(ob.data.splines[0].points) - 1)
                        p = src.lerp(end, u)
                        p.z += 0.22 * 4 * u * (1 - u)
                        q.co = (*p, 1)
                grow(amount)
                power.default_value = 5.0 * fade
                arrived.append(ss(st + 0.6, st + 0.75, t) * (1 - ss(st + 1.9, st + 2.9, t)))
            call = ss(c["t"] - 0.1, c["t"] + 0.1, t) * (1 - ss(c["t"] + 2.4, c["t"] + 3.4, t))
            waiting = call * (1 - max(arrived))
            spot = fx.spotlight(4, 0, waiting, dim=0.35)
            glint_g += [call * spot[0]] + [a * s for a, s in zip(arrived, spot[1:])]
            glint_p += [live[i] + Vector((0, 0, 0.03)) for i in c["heads"]]
        gains = np.array(glint_g)
        self.call_glints.ob.hide_render = bool(not gains.size or gains.max() < 0.002)
        if not self.call_glints.ob.hide_render:
            self.call_glints.face(cam, np.array([tuple(p) for p in glint_p]))
            self.call_glints.gain(gains)

        # L3/G3: warmth that stays
        self.warm_furrow["front"].default_value = 5.0 * ss(33.68, 47.0, t)
        self.warm_furrow["amount"].default_value = 0.6
        self.warm_valley["front"].default_value = 300.0 * ss(58.14, 66.0, t)
        self.warm_valley["amount"].default_value = 0.55

        # C3: the ring of grains round the hero ear at the sunrise climax
        on = ss(55.0, 57.0, t) * (1 - ss(63.0, 65.5, t))
        for ob in self.ring_items:
            ob.hide_render = on < 0.003
        if on >= 0.003:
            self.ring_hub.location = self.hero_head(t)
            self.ring_hub.rotation_euler = (0.0, 0.0, 0.3 * t)
            self.ring_hub.scale = (0.55 + 0.45 * on,) * 3
            self.ring_spin(t)
        self.ring_power.default_value = 3.2 * on * (1 + 0.8 * B)

        # C4: the leaf across the lens
        u = (t - 85.9) / 1.1
        self.leaf.hide_render = not 0.0 < u < 1.0
        if 0.0 < u < 1.0:
            p = fx.in_front(cam, 1.7 - 3.4 * ss(0.0, 1.0, u), -0.15 + 0.3 * math.sin(math.pi * u), 0.34)
            turn = cam.matrix_world.to_3x3() @ Matrix.Rotation(0.5 - 0.35 * u, 3, "Z")
            self.leaf.matrix_world = Matrix.Translation(p) @ turn.to_4x4()

        # S3/S5 and C5: the heart of light at the last climax, given to the emblem's hearts
        form = ss(118.16, 121.8, t)
        give = ss(124.8, 126.8, t)
        on = form > 0.001 and give < 0.999
        self.heart_fig.lights.ob.hide_render = self.heart_fig.anchors.ob.hide_render = not on
        if on:
            self.heart_fig.frame(t, cam, form)
        for s, full in self.heart_power:
            s.default_value = full * (1 - give) * (1 + 0.5 * B)

        # the burst lamp on the big hits, from the sun's side
        at = pos + Vector((sv.x, sv.y, max(0.35, sv.z))).normalized() * 7.0
        self.burst_lamp.location = at
        self.burst_lamp.rotation_euler = (tgt - at).to_track_quat("-Z", "Y").to_euler()
        self.burst_lamp.data.energy = 5000.0 * B

    # ----------------------------------------------------------------------------------------------- the emblem
    def assemble_emblem(self, t):
        """The grains of the currents already stand on the emblem's heart outlines (place_grains, from 118.16) and
        the grain globe on the emblem's globe; this keeps the globe's grains turned with the camera."""
        return

    def clear_view(self, t):
        """Nothing near the lens; nothing between the camera and a word being read."""
        cam = self.cam.location
        reading = [Vector((w["base"].x, w["base"].y, w["w"]["z"][1])) for w in self.words
                   if any(not ln.ob.hide_render for p in w["parts"] for ln in p["lines"])]
        movers = [p["ob"] for p in self.sparks + self.pinks + self.currents + self.swirl] + list(self.glints)
        movers += self.ring_items
        for ob in movers:
            if ob.hide_render:
                continue
            dv = ob.location - cam
            if dv.length < 0.55:
                ob.hide_render = True
                continue
            for target in reading:
                tv = target - cam
                if dv.length < tv.length - 0.15 and dv.normalized().dot(tv.normalized()) > 0.9:
                    ob.hide_render = True
                    break


def world_matrix(ob):
    """An object's world matrix from its own location, rotation and scale (never a stale evaluated matrix, so every
    frame is a pure function of t)."""
    return Matrix.LocRotScale(Vector(ob.location), ob.rotation_euler, Vector(ob.scale))


def final_gather(t):
    return ss(116.0, 124.0, t)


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
    motion = film.motion_blur() if a.motion_blur else None
    particles = film.instance_particles() if a.instances else None
    return sc, film, motion, particles


def main():
    a = args()
    passes.render_range(a, FPS, TOTAL + 1.0 if a.depth else FADE_END, build)


if __name__ == "__main__":
    main()
