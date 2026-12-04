"""Song 4, I'm Sorry, Please Forgive Me: "Rain on the Still Lake", the full film in real 3D (Blender Cycles).

Anthony, 2026-12-03: "Move to GitHub. Remove the thanks in different languages. Learn from song 3. Complete song 4."
Built on the Song 4 Codex scene (engine/blender/s04_stills.py, s04_sample_v2.py, s04_sample_v3.py: the lake, the
mountains, the rain, the candle, the water hearts and the Earth) and on what Song 3 taught:

- the words are written into the world (here, in light standing on the water), one stroke after another, and the
  camera comes in close so each one can be read fully for several seconds;
- everything that drifts moves smoothly and naturally (Anthony, 2026-12-03: his earlier "one direction" note was
  about smoothness, not direction): the rain falls straight down, each mote and glint of spray keeps its own gentle
  heading with a slow sway, and only the pace follows the music;
- the camera always moves, never passes through anything, and nothing comes near the lens or crosses the words;
- the story: a lone candle in the night rain (apart), a golden drop (Apology) whose ring spreads and waits, a green
  drop that answers (Inclusiveness) until the rings meet and the water lights, the rain stopping and the sky
  paling, Respect far out on the water, first light in the nine colours, the two rings swelling into rose and
  amber water hearts, Concession beside them, and the Earth rising inside the hearts before the shared ending.

No thank-you words in other languages. No people, homes or streets.

    blender -b -P engine/blender/s04_film.py -- --start 0 --end 60 --outdir raw          (frames 000000.png ...)
    blender -b -P engine/blender/s04_film.py -- --times 30,62,143 --outdir stills       (review stills)
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import kit  # noqa: E402
import passes  # noqa: E402
from motion_pass import Shutter  # noqa: E402
import s04_stills as lake  # noqa: E402
import s04_sample_v2 as v2  # noqa: E402
import s04_sample_v3 as v3  # noqa: E402
from p3d.words import NINE  # noqa: E402

FPS = 60
SONG = 219.435
TOTAL = 234.5
TCL = 207.5                    # the shared ending begins (the bookends' Earth and emblem, engine/songs/s04_rain_bk.py)
FADE_END = TCL + 2.6           # without --depth the film fades to black here (the old screen-blend overlay ending)
# The ending, in the film's own world (Anthony, 2026-12-03: "It needs to match the song and then transform into the
# ending card like how the promo does"): the dawn lake brightens into the promo's pastel day while the water hearts and
# the Earth hand over to the emblem that forms on them (engine/songs/s04_rain_bk.py), and the camera keeps drifting.
PASTEL = (TCL + 0.6, TCL + 5.6)
PASTEL_SKY = [(3.6, 2.75, 2.0, 1), (2.9, 2.15, 1.95, 1), (1.85, 2.15, 2.75, 1), (1.05, 1.62, 2.55, 1)]
RINGS_REST = (TCL + 1.5, TCL + 3.5)      # the rings of every colour settle into the water before the day comes
HEARTS_GIVE = (TCL + 1.7, TCL + 3.8)     # the emblem's hearts sweep in over TCL+1.3 to TCL+3.7 and take their place
EARTH_GIVE = (TCL + 3.7, TCL + 4.9)      # the emblem's globe spreads over the Earth from TCL+3.45 to TCL+4.65
PLAN = json.loads((kit.ROOT / "project-docs/concert-bible/songs/s04-plan.json").read_text())
DOWNBEATS = np.asarray(PLAN["downbeats"], float)
LOUD = np.asarray(PLAN["loudness"], float)
# Trapezoid integral of the authored loudness curve, with a sample at time zero.
DRIFT_TIMES = np.unique(np.r_[0.0, LOUD[:, 0], TOTAL])
DRIFT_SPEED = 0.05 + 0.16 * np.interp(DRIFT_TIMES, LOUD[:, 0], LOUD[:, 1])
DRIFT = np.r_[0.0, np.cumsum(np.diff(DRIFT_TIMES) * (DRIFT_SPEED[:-1] + DRIFT_SPEED[1:]) / 2)]

# where things happen on the lake (x right, y away from the near shore, metres)
CANDLE = (-1.64, 0.13)
A = (-0.85, -0.15)             # the golden drop (Apology)
B = (0.85, 0.25)               # the green drop (Inclusiveness)
R = (0.95, 3.95)               # the blue drop far out (Respect)
MID = (0.0, 2.6)               # the golden bloom mid-lake (chorus 1, loudest moment)
HEART = (0.0, 0.65)            # the water hearts' centre

T_AP, T_IN, T_MEET, T_LOUD = 28.66, 59.02, 64.6, 84.6
T_RE, T_CLIMAX2, T_HEARTS, T_CO, T_EARTH = 141.38, 162.96, 179.98, 184.7, 191.5
T_ONE = (202.14, 206.82)
GOLD_WAIT = 0.86               # the golden ring stops here and waits
GREEN_SPEED = (math.dist(A, B) - GOLD_WAIT - 0.18) / (T_MEET - T_IN)


def ss(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def loud(t):
    return float(np.interp(t, LOUD[:, 0], LOUD[:, 1]))


def beat(t):
    return float(np.max(np.exp(-np.abs(t - DOWNBEATS) * 9.0)))


def rain_amount(t):
    """How hard it rains: steady at night, hushed for each kind word, gone before the loudest moment."""
    r = 1.0
    r -= 0.7 * ss(27.6, 28.6, t) * (1 - ss(34.5, 37.0, t))        # the hush before the golden drop
    r -= 0.45 * ss(36.0, 40.0, t)                                     # it returns softly
    r -= 0.3 * ss(57.5, 59.0, t)                                      # the second hush
    r = r * (1 - ss(76.0, 83.0, t))                                   # stops before the loudest moment
    r += 0.15 * ss(128.0, 134.0, t) * (1 - ss(150.0, 153.7, t))       # a few drops in verse 2
    r += 0.55 * ss(153.7, 156.5, t) * (1 - ss(176.0, 180.0, t))       # chorus 2: the bright rain of first light
    r += 0.22 * ss(180.0, 181.0, t) * (1 - ss(188.0, 196.0, t))       # the last drops catch the light
    return max(0.0, r)


def dawn_amount(t):
    """0 in the night rain, 1 at full dawn."""
    return 0.12 * ss(60, 100, t) + 0.38 * ss(100.0, 124.0, t) + 0.28 * ss(128, 162, t) + 0.22 * ss(162, 182, t)


# --------------------------------------------------------------------------------------------- the words
# Exact campaign wording from engine/p3d/words.py; the meaning lines are this film's few words (concert bible 0c).
WORDS = [
    dict(key="Apology", at=(-0.42, 0.62), cam=(-0.36, -1.02, 0.44), t0=30.2, t1=46.8,
         meaning="Understand their feelings first. Reach out first.", hues=("#D87C27", "#FFF1B0")),
    dict(key="Inclusiveness", at=(1.22, 1.3), cam=(1.05, -0.38, 0.44), t0=60.6, t1=73.6,
         meaning="Embrace each other's mistakes.", hues=("#3E9A55", "#E4FFD9")),
    dict(key="Respect", at=(1.3, 5.05), cam=(1.08, 3.38, 0.44), t0=142.6, t1=153.2,
         meaning="Pause and listen when opinions differ.", hues=("#5C6FE8", "#E6E9FF")),
    dict(key="Concession", at=(1.15, 2.45), cam=(0.74, 0.76, 0.48), t0=184.9, t1=194.4,
         meaning="Take a breath and give way.", hues=("#3D8FD8", "#E2F2FF")),
]

# --------------------------------------------------------------------------------------------- camera
# (time, position, target, lens mm, f-stop). Positions were checked against the candle, the words, the hearts and
# the shore stones (never closer than 0.6 m to anything solid).
CAM_KEYS = [
    (0.0, (0.35, -5.3, 0.55), (0.0, 2.0, 0.42), 32, 3.2),
    (12.0, (0.05, -4.6, 0.5), (-0.5, 1.2, 0.3), 32, 3.0),
    (24.0, (-0.55, -3.1, 0.42), (-1.2, 0.3, 0.16), 36, 2.8),       # the lone candle in the rain
    (29.0, (-0.62, -2.05, 0.42), (-0.8, 0.0, 0.12), 38, 2.8),      # the golden drop falls
    (33.0, (-0.42, -1.18, 0.44), (-0.42, 0.62, 0.36), 40, 3.2),    # Apology, written on the water
    (45.0, (-0.34, -1.0, 0.44), (-0.42, 0.62, 0.36), 40, 3.2),
    (51.0, (0.05, -2.1, 0.72), (0.1, 0.35, 0.18), 35, 3.0),        # the golden ring waits
    (57.0, (0.62, -1.45, 0.5), (0.85, 0.3, 0.14), 38, 2.8),        # the green drop answers
    (62.0, (1.04, -0.5, 0.44), (1.22, 1.3, 0.36), 40, 3.2),        # Inclusiveness
    (72.0, (1.06, -0.36, 0.44), (1.22, 1.3, 0.36), 40, 3.2),
    (78.0, (0.45, -1.9, 1.1), (0.0, 0.6, 0.1), 34, 3.2),           # chorus 1: rise over the meeting rings
    (86.0, (0.0, -2.8, 1.85), (0.0, 1.5, 0.0), 30, 3.6),           # the golden bloom mid-lake
    (98.0, (-1.1, -3.3, 2.35), (0.0, 2.2, 0.1), 30, 3.6),
    (110.0, (-1.7, -2.4, 2.4), (0.2, 4.5, 0.9), 30, 4.0),          # interlude: the long climb as the sky pales
    (120.0, (-0.9, 0.0, 2.7), (0.7, 7.0, 1.0), 30, 4.0),
    (129.0, (0.2, 1.25, 2.0), (1.0, 4.6, 0.3), 32, 3.6),
    (137.0, (0.7, 2.25, 0.9), (0.95, 4.0, 0.16), 36, 3.0),         # the blue drop far out
    (144.0, (1.06, 3.33, 0.44), (1.3, 5.05, 0.36), 40, 3.2),       # Respect
    (152.0, (1.1, 3.42, 0.44), (1.3, 5.05, 0.36), 40, 3.2),
    (158.0, (1.5, 1.6, 1.5), (0.0, 6.2, 1.25), 30, 3.6),            # chorus 2: first light over the far water
    (166.0, (1.3, -1.2, 1.8), (0.0, 2.6, 0.3), 30, 3.6),           # the rose and violet blooms
    (174.0, (0.55, -2.6, 1.5), (0.0, 0.8, 0.1), 30, 3.6),
    (180.5, (0.0, -3.5, 2.2), (0.0, 0.75, 0.1), 27, 3.8),          # the water hearts
    (186.0, (0.74, 0.68, 0.48), (1.15, 2.45, 0.38), 40, 3.2),       # Concession beside them
    (193.0, (0.72, 0.78, 0.48), (1.15, 2.45, 0.38), 40, 3.2),
    (198.0, (0.2, -2.3, 1.25), (0.0, 0.8, 0.55), 32, 3.6),         # the Earth rises inside the hearts
    (204.0, (0.0, -3.3, 2.4), (0.0, 1.0, 0.35), 30, 4.0),          # "one": rings of every colour cross the lake
    (211.0, (0.0, -3.6, 2.9), (0.0, 1.2, 0.45), 30, 4.0),
    (218.0, (0.03, -3.75, 2.55), (0.0, 8.0, 2.05), 30, 5.6),         # the pastel day: the eyes lift to the bright sky
    (234.5, (0.12, -3.3, 2.65), (0.05, 9.0, 2.3), 30, 5.6),          # the card rests on it; a slow glide to the end
]


def _catmull(p0, p1, p2, p3, u):
    p0, p1, p2, p3 = map(np.asarray, (p0, p1, p2, p3))
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def cam_at(t):
    ks = CAM_KEYS
    tc = min(max(t, ks[0][0]), ks[-1][0])
    i = max(0, min(len(ks) - 2, int(np.searchsorted([k[0] for k in ks], tc, side="right")) - 1))
    a, b = ks[i], ks[i + 1]
    u = (tc - a[0]) / (b[0] - a[0])
    u = u * u * (3 - 2 * u) * 0.5 + u * 0.5          # gentle ease, still moving at every key
    k0, k3 = ks[max(0, i - 1)], ks[min(len(ks) - 1, i + 2)]
    pos = _catmull(k0[1], a[1], b[1], k3[1], u)
    tgt = _catmull(k0[2], a[2], b[2], k3[2], u)
    lens = a[3] + (b[3] - a[3]) * u
    fstop = a[4] + (b[4] - a[4]) * u
    pos = pos + np.array([0.01 * math.sin(t * 0.21), 0.007 * math.sin(t * 0.17 + 1.0), 0.005 * math.sin(t * 0.29)])
    return Vector(pos), Vector(tgt), lens, fstop


# --------------------------------------------------------------------------------------------- pieces
def ring_curve(name, color, width=0.006, strength=3.0):
    pts = [(math.cos(a), math.sin(a), 0.0) for a in np.linspace(0, math.tau, 129)[:-1]]
    ob = v2.curve(name, pts, color, width, cyclic=True)
    return ob, ob.data.materials[0].node_tree.nodes["Emission"].inputs["Strength"]


def falling_bead(name, color):
    ob = kit.uv_sphere(name, 0.024, (0, 0, 3), kit.emission(name, color, 14), seg=12, rings=8)
    light = kit.point((0, 0, 3), color, 0, 0.05, name + " light")
    return ob, light


def water_heart(i):
    """Codex's broad closed water crest (v3), centred on the hearts and grown from a circle at A or B."""
    count, sides = 240, 12
    a = np.arange(count) * math.tau / count
    heart = np.array(list(v2.heart_points(1.48 + 0.28 * i, 0.08, -0.09 * i)))[:count, :2]
    cx, cy = (A, B)[i]
    r0 = math.dist(A, B) / 2
    circle = np.column_stack((cx + r0 * np.sin(a), cy + r0 * np.cos(a)))
    section = np.arange(sides) * math.tau / sides
    faces = [(j * sides + k, ((j + 1) % count) * sides + k, ((j + 1) % count) * sides + (k + 1) % sides,
              j * sides + (k + 1) % sides) for j in range(count) for k in range(sides)]
    colors = (("#D33C69", "#FF8DAC"), ("#CD5616", "#FFB846"))[i]
    mat = v3.tinted_water(("Rose", "Amber")[i] + " luminous water", *colors)
    obj = kit.mesh_obj(("Rose", "Amber")[i] + " heart swell", [(0, 0, 0)] * (count * sides), faces, mat, smooth=True)
    return obj, heart, circle, a, section


class Film:
    def __init__(self, samples):
        rng = random.Random(4402)
        self.depth_composite = False
        self.sc = sc = bpy.context.scene
        lake.sky(sc, 3)
        self.ramp = next(n for n in sc.world.node_tree.nodes if n.type == "VALTORGB").color_ramp
        self.night = [tuple(e.color) for e in self.ramp.elements]
        self.night = [(0.16, 0.12, 0.26, 1), (0.075, 0.06, 0.15, 1), (0.035, 0.033, 0.095, 1), (0.012, 0.014, 0.042, 1)]
        self.dawn = [(2.65, 1.13, 0.42, 1), (0.67, 0.21, 0.30, 1), (0.20, 0.105, 0.305, 1), (0.051, 0.042, 0.141, 1)]
        self.sky_bg = sc.world.node_tree.nodes["Background"].inputs["Strength"]
        self.cloud_shade = next((n.inputs[0] for n in sc.world.node_tree.nodes
                                 if getattr(n, "blend_type", "") == "MULTIPLY"), None)
        lake.terrain(1)
        lake.shoreline(rng)
        self.cam = kit.camera((0, -4.4, 1.1), (0, 0.7, 0.3), lens=32, fstop=3.2, focus=4.8)
        self.dawn_light = kit.area((1.5, 6.4, 3.2), (0, 0.3, 0), "#FFD1AA", 40, 5.4, "Dawn reflected across the lake")
        self.dawn_light.data.shape = "DISK"
        self.sky_light = kit.area((-4, -0.5, 4), (0, 1, 0), "#A9B9FF", 150, 5.2, "Rain sky")
        self.rose_light = kit.area((3.2, 2.8, 2.8), (0, 0.5, 0), "#FF859A", 0, 3.5, "Rose reflected light")
        self.lav_light = kit.area((-3.7, 2.3, 2.5), (0, 0.5, 0), "#AA98FF", 0, 3.7, "Lavender reflected light")
        self.mist = kit.mist_volume("Dawn mist", (22, 13, 0.70), (0, 12.5, 0.35), density=0.054,
                                    color=kit.hex_rgb("#D6BDD1"))
        self.mist_density = self.mist.data.materials[0].node_tree.nodes.get("Principled Volume").inputs["Density"]

        # the moon, low over the far ridge; it sets in the interlude
        self.moon = kit.uv_sphere("Low moon", 1.25, (-13.5, 58, 8.5), kit.emission("Moon", "#FFF1DA", 6.0),
                                  seg=32, rings=16)
        self.moon_power = self.moon.data.materials[0].node_tree.nodes["Emission"].inputs["Strength"]

        # the lake: displaced in world space at every frame, fixed topology
        xs = np.linspace(-6, 6, 341, dtype=np.float32)
        ys = np.linspace(-6, 11, 425, dtype=np.float32)
        self.x, self.y = np.meshgrid(xs, ys)
        self.coords = np.stack((self.x, self.y, np.zeros_like(self.x)), axis=-1)
        grid = np.arange(self.x.size).reshape(self.x.shape)
        faces = np.stack((grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]), axis=-1)
        water_mat = kit.principled("Dawn lake", "#222338", rough=0.094, bump=0.065, bump_scale=17)
        water_mat.node_tree.nodes.get("Principled BSDF").inputs["IOR"].default_value = 1.333
        self.surface = kit.mesh_obj("Evolving water", self.coords.reshape(-1, 3).tolist(),
                                    faces.reshape(-1, 4).tolist(), water_mat, smooth=True)
        kit.mesh_obj("Water to the far shore", [(-75, 11, 0), (75, 11, 0), (75, 60, 0), (-75, 60, 0)],
                     [(0, 1, 2, 3)], water_mat)
        self.edge = np.clip((6 - abs(self.x)) * 2, 0, 1) * np.clip((11 - self.y) * 2, 0, 1)
        self.rain_pools = [(np.hypot(self.x - rng.uniform(-3.8, 3.8), self.y - rng.uniform(-3, 8)), rng.random(),
                            rng.uniform(0.12, 0.27)) for _ in range(30)]
        self.heart_dist = np.full_like(self.x, np.inf)
        for hx, hy, _ in v2.heart_points(1.52, 0.052):
            self.heart_dist = np.minimum(self.heart_dist, (self.x - hx) ** 2 + (self.y - hy) ** 2)
        self.heart_dist = np.sqrt(self.heart_dist)

        # the big rings of the story: (centre, time it strikes, colour, how its radius grows)
        self.rings = []
        for name, c, t0, color, grow in (
                ("Apology ring", A, T_AP, "#FFD27A", lambda age: 0.18 + min(age * 0.16, GOLD_WAIT - 0.18)
                 + 0.05 * max(0, age - (T_MEET - T_AP)) + 0.06 * max(0, age - (T_LOUD - 8 - T_AP))),
                ("Inclusiveness ring", B, T_IN, "#8BE08A", lambda age: 0.18 + age * GREEN_SPEED
                 + 0.04 * max(0, age - (T_MEET - T_IN))),
                ("Golden bloom", MID, T_LOUD, "#FFE2A0", lambda age: 0.2 + 1.4 * (1 - math.exp(-age * 0.5)) + 0.08 * age),
                ("Respect ring", R, T_RE, "#A9B4FF", lambda age: 0.18 + 0.2 * age),
                ("Rose bloom", (-1.6, 2.4), T_CLIMAX2, "#FF9FB4", lambda age: 0.2 + 0.32 * age),
                ("Violet bloom", (1.8, 2.9), T_CLIMAX2 + 0.25, "#C9A4FF", lambda age: 0.2 + 0.32 * age),
                ("Rose drop", A, T_HEARTS - 3.1, "#FF8DAC", lambda age: 0.18 + (math.dist(A, B) / 2 - 0.18) * min(1, age / 3.1)),
                ("Amber drop", B, T_HEARTS - 3.1, "#FFB846", lambda age: 0.18 + (math.dist(A, B) / 2 - 0.18) * min(1, age / 3.1)),
        ):
            ob, power = ring_curve(name, color)
            self.rings.append(dict(c=c, t0=t0, grow=grow, ob=ob, power=power))
        palette = [w.get("glow", w["color"]) for w in lake.EXPRESSIONS] + ["#FFD388"]
        for k, t0 in enumerate(T_ONE):
            for j in range(9):
                ang = j * math.tau / 9 + k * 0.35
                c = (1.9 * math.cos(ang), 1.6 + 1.6 * math.sin(ang))
                ob, power = ring_curve(f"Ring of every colour {k} {j}", palette[j], 0.007)
                self.rings.append(dict(c=c, t0=t0 + 0.06 * j, grow=lambda age: 0.15 + 0.55 * age, ob=ob, power=power,
                                       fade=6.0))

        # the falling beads of light and their splash crowns
        self.beads = []
        for c, t0, color in ((A, T_AP, "#FFD27A"), (B, T_IN, "#9BE89A"), (R, T_RE, "#B3BDFF"),
                             (A, T_HEARTS - 3.1, "#FF9DB6"), (B, T_HEARTS - 3.1, "#FFC070")):
            ob, light = falling_bead("Falling bead of light", color)
            self.beads.append((ob, light, c, t0))
        splash_mat = kit.principled("Rain and splash", "#D4E6FF", rough=0.077, transmission=0.85)
        self.crowns = []
        for c, t0 in ((A, T_AP), (B, T_IN), (R, T_RE)):
            before = set(sc.objects)
            lake.splash(c, 0.145, 0.145, splash_mat, rng)
            self.crowns.append(([(ob, ob.location.copy(), ob.scale.copy()) for ob in sc.objects if ob not in before], t0))

        # the lone candle
        self.flame, self.candle_light = v2.candle()

        # rain: falls straight down
        colors = [w.get("glow", w["color"]) for w in lake.EXPRESSIONS] + ["#FFD388"]
        glitter = [kit.emission("Glitter " + str(i), c, 4.2) for i, c in enumerate(colors)]
        self.rain = []
        for i in range(300):
            p = (rng.uniform(-5.2, 5.2), rng.uniform(-4.5, 9), rng.uniform(0, 3.6))
            coloured = i % 4 == 0
            ob = kit.uv_sphere("Falling rain", rng.uniform(0.004, 0.016), p,
                               glitter[i % len(glitter)] if coloured else splash_mat, seg=8, rings=5)
            self.rain.append((ob, p, rng.random(), rng.uniform(1.4, 2.2), coloured))

        # motes of light in the air: each drifts slowly on its own heading, faster when the music swells
        self.motes = []
        warm = [kit.emission("Mote " + c, c, 5) for c in NINE]
        self.mote_power = [mat.node_tree.nodes["Emission"].inputs["Strength"] for mat in warm]
        for i in range(90):
            p = (rng.uniform(-6, 6), rng.uniform(-3.5, 8), rng.uniform(0.15, 2.8))
            ob = kit.uv_sphere("Drifting mote of light", rng.uniform(0.006, 0.014), p, warm[i % len(warm)], seg=8, rings=5)
            heading = rng.uniform(0, math.tau)
            self.motes.append((ob, p, rng.random(), (math.cos(heading), math.sin(heading))))

        # glints of coloured light riding the rings
        self.glints = []
        self.glint_materials = gl = [kit.emission("Water glint " + str(i), hue, 9) for i, hue in enumerate(palette)]
        for i in range(160):
            ob = kit.uv_sphere("Facet of reflected light", rng.uniform(0.006, 0.014), (0, 0, 0), gl[i % 10], seg=6, rings=4)
            self.glints.append((ob, rng.random(), rng.random(), i % 8))

        # bursts of coloured spray when the rings meet, at the loudest moments and on "one"
        diamond = [(0, 0, 0.018), (0.015, 0, 0), (0, 0.011, 0), (-0.015, 0, 0), (0, -0.011, 0), (0, 0, -0.018)]
        dfaces = [(top, k, 1 + k % 4) for top in (0, 5) for k in range(1, 5)]
        self.spray = []
        for i in range(120):
            ob = kit.mesh_obj("Spray facet", diamond, dfaces, gl[i % 10])
            self.spray.append((ob, rng.uniform(0, math.tau), rng.uniform(0.4, 2.2), rng.random(), rng.random()))
        self.bursts = [((A[0] + B[0]) / 2 + 0.05, (A[1] + B[1]) / 2, T_MEET), (MID[0], MID[1], T_LOUD),
                       (0.0, 2.6, T_CLIMAX2), (HEART[0], HEART[1], T_HEARTS), (0.0, 1.6, T_ONE[0]),
                       (0.0, 1.6, T_ONE[1])]

        # the water hearts and the Earth inside them (Codex's v3 pieces)
        self.hearts = [water_heart(i) for i in range(2)]
        self.planet = v3.earth()

        # the words, written in light standing on the water
        self.words = []
        for w in WORDS:
            word = lake.WORDS[w["key"]]
            cam = Vector(w["cam"])
            base = Vector((w["at"][0], w["at"][1], 0.0))
            yaw = math.atan2(cam.x - base.x, -(cam.y - base.y))
            parts = []
            for body, font, size, z, delay, dur in (
                    (w["key"].upper(), "jost-latin-500-normal.ttf", 0.05, 0.6, 0.0, 1.4),
                    ("\n".join(word["lines"]), "cormorant-garamond-latin-600-italic.ttf", 0.083, 0.44, 1.5, 3.2),
                    (w["meaning"], "cormorant-garamond-latin-500-normal.ttf", 0.043, 0.25, 5.4, 2.2)):
                ob, power, trace = v3.inscription(body, font, size, w["hues"])
                ob.data.space_character = 1.25 if font.startswith("jost") else 1.0
                ob.location = (base.x, base.y, z)
                ob.rotation_euler = (math.radians(84), 0, yaw)
                parts.append(dict(ob=ob, power=power, trace=trace, z=z, delay=delay, dur=dur))
            self.words.append(dict(w=w, parts=parts))

    # ----------------------------------------------------------------------------------------------- per frame
    def motion_blur(self):
        movers = [self.flame]
        for group in (self.rain, self.spray, self.beads, self.glints, self.motes):
            movers.extend(entry[0] for entry in group)
        return Shutter(self.sc, FPS, movers)

    def instance_particles(self):
        sys.path.insert(0, str(HERE.parent))
        from particles import Field

        return Field("Lake spray in first light", count=2700,
                     bounds=((-3.5, 0.05, 0.08), (3.5, 5.5, 1.7)),
                     sizes=(0.0016, 0.008), speed=(0.08, 0.35),
                     kinds=("glitter", "heart"), seed=44, emission=1.6)

    def update_particles(self, t, field):
        reading = max((ss(word["w"]["t0"] - 0.5, word["w"]["t0"], t)
                       * (1 - ss(word["w"]["t1"] - 0.5, word["w"]["t1"] + 0.4, t))
                       for word in self.words), default=0.0)
        field.set_amount((0.30 + 0.53 * dawn_amount(t)) * (1 - 0.95 * reading))

    def select_emitters(self):
        passes.emitter(self.flame.data.materials[0], hero=True)
        for material in self.glint_materials:
            passes.emitter(material)

    def frame(self, t):
        L = loud(t)
        bt = beat(t)
        rain = rain_amount(t)
        dawn = dawn_amount(t)
        fade = 1.0 if self.depth_composite else 1 - ss(TCL + 0.4, FADE_END, t)

        # camera
        pos, tgt, lens, fstop = cam_at(t)
        cam = self.cam
        cam.location = pos
        cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.data.dof.aperture_fstop = fstop
        cam.data.dof.focus_distance = (tgt - pos).length
        opening = 1 if self.depth_composite else ss(12.0, 14.0, t)
        self.sc.view_settings.exposure = math.log2(max(1e-4, fade * opening))

        # sky, moon and light: night rain to dawn
        for e, n, d in zip(self.ramp.elements, self.night, self.dawn):
            e.color = tuple(n[k] + (d[k] - n[k]) * dawn for k in range(4))
        chorus = ss(75.0, 85.0, t) * (1 - ss(92.0, 108.0, t))
        second = ss(150.0, 158.0, t) * (1 - ss(166.0, 172.0, t))
        final = ss(169.0, 180.5, t) * (1 - ss(202.0, 210.1, t))
        surge = 0.20 * chorus + 0.28 * second + 0.44 * final
        self.sky_bg.default_value = 0.85 + 0.25 * dawn + 0.05 * L + 0.40 * surge
        # the ending: the whole sky turns to the promo's pastel day (cream, peach and sky blue), clouds thin
        pastel = ss(*PASTEL, t) if self.depth_composite else 0.0
        if pastel > 0:
            for e, q in zip(self.ramp.elements, PASTEL_SKY):
                c = tuple(e.color)
                e.color = tuple(c[k] + (q[k] - c[k]) * pastel for k in range(4))
            self.sky_bg.default_value += 1.4 * pastel
        if self.cloud_shade is not None:
            self.cloud_shade.default_value = 0.55 * (1 - 0.7 * pastel)
        moon_set = ss(100, 135, t)
        self.moon.location = (-13.5, 58, 8.5 - 9.5 * moon_set)
        self.moon_power.default_value = 6.0 * (1 - moon_set) * (1 - 0.4 * dawn)
        self.dawn_light.data.energy = 30 + 230 * dawn + 25 * bt + 40 * L + 150 * surge + 520 * pastel
        self.sky_light.data.energy = 150 * (1 - 0.5 * dawn) + 480 * pastel
        self.rose_light.data.energy = 95 * ss(150, 182, t)
        self.lav_light.data.energy = 117 * ss(150, 182, t)
        self.mist_density.default_value = 0.058 - 0.032 * ss(80, 130, t)
        self.candle_light.data.energy = 9.5 + math.sin(t * 9) * 0.8 + bt * 0.5
        self.flame.scale.x = 1 + 0.05 * math.sin(t * 8)
        for power in self.mote_power:
            power.default_value = 4 + 2.4 * L + 4 * surge

        # the water
        x, y = self.x, self.y
        z = 0.0015 * (np.sin(20 * y + 2 * np.sin(3 * x) - t * 2) + 0.5 * np.sin(23 * x + 14 * y + t)
                      + 0.62 * np.sin(16 * y - 7 * x + 2 * np.cos(2.7 * x + t * 0.8))) * (0.55 + 0.45 * rain)
        if rain > 0.01:
            for r, phase, radius in self.rain_pools:
                age = (t * 0.65 + phase) % 1
                d = r - age * (radius + 0.17)
                z = z + 0.0057 * rain * (1 - age) * np.cos(d * 75) * np.exp(-(d / 0.097) ** 2)
        for ring in self.rings:
            age = t - ring["t0"]
            ob = ring["ob"]
            life = ring.get("fade", 60.0)
            on = ss(0, 0.45, age) * (1 - ss(life * 0.6, life, age)) * (1 - ss(T_HEARTS - 0.5, T_HEARTS + 1.5, t)
                                                                       if ring["t0"] < T_HEARTS - 4 else 1.0)
            ob.hide_render = on < 0.003
            if ob.hide_render:
                continue
            rad = ring["grow"](age)
            ob.location = (ring["c"][0], ring["c"][1], 0.012)
            ob.scale = (rad, rad, 1)
            if self.depth_composite:
                on *= 1 - ss(*RINGS_REST, t)
                ob.hide_render = on < 0.003
                if ob.hide_render:
                    continue
            ring["power"].default_value = on * (2.2 + 1.5 * bt + 1.2 * L)
            dist = np.hypot(x - ring["c"][0], y - ring["c"][1]) - rad
            z = z + 0.018 * on * np.cos(dist * 43) * np.exp(-(dist / 0.21) ** 2)
        hearts_on = ss(T_HEARTS, T_HEARTS + 1.4, t)
        if hearts_on > 0:
            z = z + 0.021 * hearts_on * np.cos(self.heart_dist * 31 - t * 2) * np.exp(-(self.heart_dist / 0.25) ** 2)
        self.coords[:, :, 2] = z * self.edge
        self.surface.data.vertices.foreach_set("co", self.coords.ravel())
        self.surface.data.update()

        # the beads of light falling and the splash crowns
        for ob, light, c, t0 in self.beads:
            k = (t - (t0 - 1.1)) / 1.1
            ob.hide_render = not (0 <= k < 1.0)
            light.data.energy = 0 if ob.hide_render else 6.0
            if ob.hide_render:
                continue
            zz = 2.6 * (1 - k) ** 1.6 + 0.02
            ob.location = light.location = (c[0], c[1], zz)
            ob.scale = (1, 1, 1 + 2.5 * (1 - k))
        for group, t0 in self.crowns:
            age = t - t0
            h = ss(-0.04, 0.115, age) * (1 - ss(0.25, 0.88, age)) if age > -0.1 else 0
            for ob, p, s in group:
                ob.hide_render = h < 0.002
                ob.location.z = p.z * h
                ob.scale.z = s.z * max(0.001, h)

        # rain: straight down; how many fall follows rain_amount; the coloured drops only in first light
        first_light = ss(153.7, 156.5, t) * (1 - ss(188, 196, t))
        for ob, (px, py, pz), phase, speed, coloured in self.rain:
            show = (phase < rain * (0.35 + 0.65 * first_light)) if coloured else (phase < rain * (1 - 0.6 * first_light))
            ob.hide_render = not show
            if not show:
                continue
            h = (pz - t * speed) % 3.6
            ob.location = (px, py, h)
            ob.scale = (1, 1, 3.2 if not coloured else 1.6)

        # motes drift smoothly, each on its own heading, faster with the music
        i = int(np.clip(np.searchsorted(DRIFT_TIMES, t) - 1, 0, len(DRIFT_TIMES) - 2))
        span = DRIFT_TIMES[i + 1] - DRIFT_TIMES[i]
        dt = np.clip(t - DRIFT_TIMES[i], 0.0, span)
        acceleration = (DRIFT_SPEED[i + 1] - DRIFT_SPEED[i]) / span
        drift = DRIFT[i] + dt * (DRIFT_SPEED[i] + 0.5 * acceleration * dt)
        motes_on = 0.35 + 0.65 * ss(60, 90, t)
        mote_size = 1.0 + 0.8 * ss(98, 106, t) * (1 - ss(126, 134, t))
        for ob, (px, py, pz), ph, (hx, hy) in self.motes:
            go = drift * (0.8 + 0.4 * ph)
            xx = (px + 6 + go * hx + 0.06 * math.sin(t * 0.31 + ph * 7)) % 12 - 6
            yy = (py + 3.5 + go * hy + 0.06 * math.sin(t * 0.27 + ph * 11)) % 11.5 - 3.5
            ob.location = (xx, yy, pz + 0.05 * math.sin(t * 0.45 + ph * 9))
            ob.scale = (mote_size,) * 3
            ob.hide_render = ph > motes_on

        # glints ride the active rings, all turning the same way
        active = [r for r in self.rings if not r["ob"].hide_render]
        for n, (ob, ph, tw, slot) in enumerate(self.glints):
            if not active or n >= 18 * len(active):
                ob.hide_render = True
                continue
            ring = active[n % len(active)]
            rad = ring["ob"].scale.x
            a = ph * math.tau + 0.12 * t
            sp = (0.18 + 0.82 * (0.5 + 0.5 * math.sin(t * (4 + 3 * tw) + ph * 40)) ** 4)
            ob.location = (ring["c"][0] + rad * math.cos(a), ring["c"][1] + rad * math.sin(a), 0.026)
            ob.scale = (sp * 1.1, sp * 0.6, sp * 0.8)
            ob.hide_render = sp < 0.05

        # spray bursts open outward from where the light fell, rise and settle
        live = [b for b in self.bursts if -0.1 < t - b[2] < 7.5]
        for ob, ang, speed, ph, tilt in self.spray:
            if not live:
                ob.hide_render = True
                continue
            bx, by, bt0 = live[-1]
            age = t - bt0 - ph * 0.27
            amt = ss(0, 0.23, age) * (1 - ss(3.9, 7.1, age))
            ob.hide_render = amt < 0.002
            if ob.hide_render:
                continue
            travel = speed * (1 - math.exp(-age * 0.65))
            alt = 0.07 + (0.9 + ph * 0.8) * math.sin(min(age / 6.9, 1) * math.pi) ** 0.85
            ob.location = (bx + travel * 0.45 * math.cos(ang), by + travel * 0.6 * math.sin(ang), alt)
            ob.rotation_euler = (age * (2 + tilt), ang + age * tilt, age * 1.3)
            ob.scale = (amt * (0.85 + ph),) * 3

        # the water hearts and the Earth
        born = ss(T_HEARTS - 1 / FPS, T_HEARTS + 0.76, t)
        meld = ss(T_HEARTS + 0.04, T_HEARTS + 2.5, t)
        give = ss(*HEARTS_GIVE, t) if self.depth_composite else 0.0
        for i, heart in enumerate(self.hearts):
            v3.shape_heart(heart, meld, born * fade * (1 - give), t, i)
        orb = ss(T_EARTH, T_EARTH + 2.2, t)
        for part in self.planet:
            part.hide_render = orb < 0.002
            part.location = (0, 0.8, 0.34 + 0.38 * orb + 0.024 * math.sin(t * 1.2))
            part.scale = (max(0.001, orb),) * 3
        self.planet[0].rotation_euler = (0.15, -0.26, 2.42 + (t - T_EARTH) * 0.11)
        self.assemble_emblem(t)

        # the words: written stroke by stroke, held to be read, then they sink back into the water
        for word in self.words:
            w = word["w"]
            for p in word["parts"]:
                start = w["t0"] + p["delay"]
                write = ss(start, start + p["dur"], t)
                leave = ss(w["t1"] - 1.1, w["t1"], t)
                amount = ss(start - 0.1, start + 0.4, t) * (1 - leave)
                p["ob"].hide_render = amount < 0.002
                p["trace"].default_value = 1.14 * write
                p["power"].default_value = amount * (2.3 + 0.25 * bt)
                p["ob"].location.z = p["z"] - 0.12 * leave

        self.clear_view(t)

    def assemble_emblem(self, t):
        """Raise the two water crests behind the Earth in the campaign emblem's arrangement."""
        k = ss(TCL - 2.2, TCL + 1.9, t)
        depth = 5.25
        camera_rotation = self.cam.rotation_euler.to_quaternion()
        for i, (obj, *_data) in enumerate(self.hearts):
            side = 1 if i == 0 else -1
            rotation = camera_rotation.copy()
            rotation.rotate(Vector((0, 0, 1)).rotation_difference(Vector((side * 0.17, 0, 1))))
            target = kit.camera_plane(self.sc, self.cam, (0.50 + side * 0.065, 0.59 - 0.015 * i), depth + 0.3)
            obj.rotation_euler = Euler().to_quaternion().slerp(rotation, k).to_euler()
            scale = 1 - k * (0.73 + i * 0.03)
            obj.scale = (scale,) * 3
            pivot = Vector((0, 0.65 - 0.09 * i, 0))
            obj.location = pivot.lerp(target, k) - obj.rotation_euler.to_matrix() @ (pivot * scale)
        if k > 0:
            target = kit.camera_plane(self.sc, self.cam, (0.50, 0.54), depth)
            for part in self.planet:
                part.location = part.location.lerp(target, k)
                part.scale *= 1 - 0.44 * ss(TCL + 0.3, FADE_END, t)
        if self.depth_composite:
            # under the emblem's globe, the Earth gives way to it
            gone = ss(*EARTH_GIVE, t)
            for part in self.planet:
                part.scale *= max(0.001, 1 - gone)
                part.hide_render = part.hide_render or gone > 0.995

    def clear_view(self, t):
        """Nothing near the lens; nothing between the camera and the words being read."""
        cam = self.cam.location
        reading = [Vector((w["w"]["at"][0], w["w"]["at"][1], 0.42)) for w in self.words
                   if any(not p["ob"].hide_render for p in w["parts"])]
        movers = [m[0] for m in self.rain] + [m[0] for m in self.motes] + [s[0] for s in self.spray]
        for ob in movers:
            if ob.hide_render:
                continue
            d = ob.location - cam
            if d.length < 0.55:
                ob.hide_render = True
                continue
            for target in reading:
                tv = target - cam
                if d.normalized().dot(tv.normalized()) > 0.9:
                    ob.hide_render = True
                    break


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--end", type=int, default=1)
    p.add_argument("--outdir", default="frames")
    p.add_argument("--scale", type=float, default=0.75)     # rendered at 1440x810, scaled to 1920x1080 on encode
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
    # with --depth the film runs to the last frame (its own pastel ending); without it, black after FADE_END
    a = args()
    passes.render_range(a, FPS, TOTAL + 1.0 if a.depth else FADE_END, build)


if __name__ == "__main__":
    main()
