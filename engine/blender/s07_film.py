"""Song 7, May No One Ever Feel Lonely: "Lanterns on the Dusk Lake", the film in real 3D (Blender Cycles).

Built on the Song 7 Codex scene (engine/blender/s07_stills.py: the paper lantern with its ribs and scalloped rim, the
rose and violet dusk lake, the wooded far shore) and on the Song 4 film pattern (engine/blender/s04_film.py): one
script that is a pure function of song time, rendered in parts on GitHub Actions with depth, chosen-light glow,
motion blur and nine-colour glitter, then joined with the concert's bookends in one depth-correct picture.

The story, with no people or hands (bible 0h): at dusk, 134 paper lanterns float far apart on a wide lake, each one
alone, each lit in one of the nine expression colours. They find each other, gather, and in the long last lift two
streams (the emblem's gold and rose) flow in and take their places in one great heart, all arriving together on the
song's peak, while the light grows brightest. A lonely sky-blue lantern is let through by another that eases aside
(Concession: "Please, after you.") and is taken into the heart. A globe rises inside it. At the ending the heart's
lanterns lift off the water into the emblem's two hearts where they stand, the globe rises into the emblem's globe,
and the dusk turns to the promo's pastel day; the concert emblem forms over them and rises into the bright card
(engine/songs/s07_lantern_bk.py).

    blender -b -P engine/blender/s07_film.py -- --start 0 --end 60 --outdir raw
    blender -b -P engine/blender/s07_film.py -- --times 8,192,209,233 --outdir stills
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
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import kit  # noqa: E402
import passes  # noqa: E402
from motion_pass import Shutter  # noqa: E402
import s07_stills as stills  # noqa: E402
from p3d.words import NINE  # noqa: E402

FPS = 60
SONG = 246.53
TOTAL = 261.55
TCL = 231.56                   # the shared ending begins (engine/songs/s07_lantern_bk.py)
FADE_END = TCL + 2.6           # without --depth the film fades to black here
PASTEL = (TCL + 0.6, TCL + 5.6)
HEARTS_GIVE = (TCL + 1.7, TCL + 3.8)     # the emblem's hearts sweep in over TCL+1.3 to TCL+3.7 and take their place
EARTH_GIVE = (TCL + 3.7, TCL + 4.9)      # the emblem's globe spreads over the film's globe
LIFT = (TCL - 2.2, TCL + 1.9)            # the heart's lanterns rise into the emblem's two hearts
ASSETS = HERE / "assets" / "s04-v3"
TIMING = json.loads((HERE.parent / "songs" / "s07_film_data" / "timing.json").read_text())
DOWNBEATS = np.asarray(TIMING["downbeats"], float)
LOUD = np.asarray(TIMING["loudness"], float)
PEAK = 209.23                  # the song's peak: the heart is complete
MOTE_LO, MOTE_SPAN = (-9.0, -8.0, 0.1), (18.0, 24.0, 3.2)   # the box the motes drift through, wrapping softly

# The emblem as it forms (measured from the p3d bookends at 1920x1080, engine/songs/s07_lantern_bk.py): two hearts,
# each 0.192 of the picture wide and 0.313 high, tips at x 0.463 (gold, left) and 0.543 (rose, right), 0.333 up.
EMBLEM_TIPS = ((0.463, 0.333), (0.543, 0.333))
EMBLEM_SIZE = (0.192, 0.313)
EMBLEM_GLOBE = ((0.50, 0.54), 0.088)     # centre and radius, as shares of the picture's height
GOLD, ROSE = "#F2A64A", "#EE5E96"         # the emblem's two hearts as lantern light
SKY_BLUE = "#3DB4FF"                      # Concession's colour on the campaign site

# --------------------------------------------------------------------------------------------- the lake's layout
HEART = (0.0, 6.0)
HX, HY = 0.34, 0.46            # heart curve scale (x 16 sin^3, y 13 cos - 5 cos 2 - 2 cos 3 - cos 4)
GLOBE = Vector((0.0, 4.6, 1.15))
GLOBE_R = 0.78
N_SIDE = 36                    # lanterns in each half of the heart
N_LANTERNS = 134               # one for each country the campaign has reached
FLY = 0.85                     # metres a second: a lantern's glide from its stream to its place in the heart
QUEUE_GAP = 0.62               # metres between lanterns waiting in a stream
STREAMS_START = 176.0          # the long lift: the first lanterns leave their streams
STREAM_DONE = PEAK - 0.25      # the last lantern takes its place at the cleft just before the peak
QUEUE_FRONT = ((-6.8, 15.0), (6.8, 15.0))      # the streams come in from behind the heart, one on each side
QUEUE_BACK = ((-17.0, 34.0), (17.0, 34.0))


def ss(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def loud(t):
    return float(np.interp(t, LOUD[:, 0], LOUD[:, 1]))


def beat(t):
    return float(np.max(np.exp(-np.abs(t - DOWNBEATS) * 9.0)))


def brightness(t):
    """The light of the song's shape (bible 0g): quiet verses, each lift brighter, the last lift brightest."""
    b = 0.0
    b += 0.30 * ss(51.0, 56.0, t) * (1 - ss(80.0, 86.0, t))           # first lift
    b += 0.40 * ss(110.0, 116.0, t) * (1 - ss(134.0, 139.0, t))       # second lift
    b += 0.15 * ss(150.0, 172.0, t)                                     # verse 3 builds
    b += 0.55 * ss(172.0, 186.0, t)                                     # the long lift
    b += 0.30 * ss(198.0, PEAK, t)                                      # the whole world, the peak
    b -= 0.25 * ss(224.0, 231.0, t)                                     # the song settles
    return b


def heart_xy(t):
    return (HEART[0] + HX * 16 * math.sin(t) ** 3,
            HEART[1] + HY * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)))


def emblem_outline(side, n):
    """n points round one emblem heart in screen shares: from its tip up its outer side to the cleft, then down its
    inner side back to the tip (the order the lanterns stand in on the water, tip to cleft, then onward)."""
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


def heart_slots(side, n, gap=0.5):
    """n places along one half of the lake heart, from beside its tip (k = 0) to beside its cleft, with the outward
    direction at each (the way a lantern comes in)."""
    sgn = -1 if side == 0 else 1
    ts = np.linspace(math.pi, 0.0, 1200) if side == 1 else np.linspace(math.pi, math.tau, 1200)
    pts = np.array([heart_xy(a) for a in ts])
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    u = gap + np.arange(n) / (n - 1) * (seg[-1] - 2 * gap)
    out = []
    for s in u:
        x, y = np.interp(s, seg, pts[:, 0]), np.interp(s, seg, pts[:, 1])
        x2, y2 = np.interp(s + 0.05, seg, pts[:, 0]), np.interp(s + 0.05, seg, pts[:, 1])
        nx, ny = (y2 - y), -(x2 - x)
        norm = math.hypot(nx, ny)
        nx, ny = nx / norm, ny / norm
        if nx * (x - HEART[0]) + ny * (y - 5.0) < 0:
            nx, ny = -nx, -ny
        out.append(((x, y), (nx, ny)))
    return out


def bezier(p0, p1, p2, p3, u):
    a = 1 - u
    return a ** 3 * p0 + 3 * a * a * u * p1 + 3 * a * u * u * p2 + u ** 3 * p3


# --------------------------------------------------------------------------------------------- the words
# Exact campaign wording (engine/p3d/words.py). The letters are written stroke by stroke, held to be read for
# several seconds (bible 0h: at least 4), in Concession's own sky blue, with a ring of the same light on the water.
WORDS = [
    dict(key="Concession", phrase="Please, after you.", at=(-0.5, -3.8), t0=190.2, t1=200.4,
         glow=SKY_BLUE, core="#A9DDFF"),
]

# --------------------------------------------------------------------------------------------- camera
# The lanterns' places on the lake were chosen (scatter_homes) clear of this first camera path; it is kept, frozen, so
# the lake stays the one Anthony reviewed while the shots below move in close among the lanterns.
LAYOUT_KEYS = [
    (0.0, (-1.7, -16.4, 1.05), (0.1, 6.0, 4.3), 30, 4.0),           # over the dusk lake from the first frame,
    (12.0, (-1.0, -13.4, 0.95), (0.3, 6.0, 3.7), 30, 3.6),          # the titles held over the open sky
    (24.0, (-0.1, -10.4, 0.8), (0.8, 4.0, 0.9), 32, 3.2),           # lanterns apart, each alone
    (40.0, (0.9, -7.6, 0.70), (1.0, 2.0, 0.30), 34, 3.0),
    (56.0, (1.6, -6.0, 0.9), (0.6, 2.0, 0.3), 34, 3.2),             # the first lift: lanterns meet
    (80.0, (-1.5, -7.0, 1.6), (0.0, 4.0, 0.3), 30, 3.6),
    (110.0, (-3.0, -8.5, 2.6), (0.0, 5.0, 0.3), 28, 4.0),           # the second lift: they gather
    (140.0, (-2.4, -9.0, 1.6), (0.5, 4.0, 0.3), 30, 3.6),           # the hush
    (165.0, (2.8, -9.4, 2.2), (0.5, 2.0, 0.3), 30, 4.0),
    (178.0, (4.2, -8.4, 2.0), (0.8, -0.5, 0.3), 30, 4.0),           # the long lift: the streams flow in
    (186.0, (3.7, -7.7, 1.5), (1.1, -2.5, 0.4), 32, 3.6),
    (191.0, (3.25, -7.35, 1.32), (0.55, -2.7, 0.45), 32, 3.6),      # the lonely lantern is let through; Concession
    (197.0, (2.75, -7.55, 1.45), (0.4, -2.3, 0.45), 32, 3.6),
    (202.5, (1.7, -9.0, 3.6), (0.5, 2.2, 0.4), 28, 4.5),            # rise as the heart fills
    (209.0, (0.4, -11.6, 7.6), (0.0, 4.6, 0.3), 26, 5.0),           # the peak: the heart complete
    (216.0, (-0.1, -12.4, 9.0), (0.0, 5.0, 0.35), 26, 5.0),
    (224.0, (-0.3, -13.0, 9.5), (0.0, 5.0, 0.5), 26, 5.0),
    (232.0, (-0.15, -13.6, 9.0), (0.0, 5.0, 0.9), 26, 5.0),         # the ending: the heart lifts into the emblem
    (240.0, (0.05, -14.2, 8.6), (0.05, 24.0, 19.0), 26, 5.0),       # the pastel day: the eyes lift to the bright
    (250.0, (0.2, -14.6, 8.5), (0.1, 25.0, 19.4), 26, 5.0),         # sky, so the card rests on clean pastel
    (TOTAL, (0.4, -15.0, 8.4), (0.15, 26.0, 19.8), 26, 5.0),
]

# the lonely sky-blue lantern: its home on the far water, and where it waits for Concession (Film checks the home)
LONELY_HOME = (6.703, 2.638)
LONELY_GLIDE = (148.0, 172.0)            # in the third verse it drifts, alone, from its home to where it waits


def lonely_wait(t):
    return 2.1 + 0.2 * math.sin(0.07 * t), -4.3


def lonely_xy(t):
    u = ss(*LONELY_GLIDE, t)
    (hx, hy), (wx, wy) = LONELY_HOME, lonely_wait(t)
    return hx + (wx - hx) * u, hy + (wy - hy) * u


def _tracking(t, lens=55, fstop=2.2):
    """A low leading shot: the camera glides backwards just ahead of the lonely lantern as it drifts toward us."""
    x, y = lonely_xy(t)
    k = ss(153.0, 171.0, t)          # from its left to its right side, so the camera ends where the next shot begins
    return (t, (x - 0.91 + 1.85 * k, y - 1.92 - 0.1 * k, 0.36), (x, y, 0.17), lens, fstop)


# (time, position, target, lens mm, f-stop). Cinematic coverage (Anthony, 2026-12-04: close-ups, not all far away):
# low shots just above the water among the lanterns and their reflections, long lenses and shallow focus on one
# lantern, rack focus as two lanterns meet, slow push-ins on "Please, after you." and on the heart as the Earth
# rises, and wide shots kept for the heart, the peak and the ending (bible 0j). The camera always moves, slowly, and
# never passes through anything (checked: tools/s07_camera_check.py). AIMS keep a close-up locked on its lantern.
CAM_KEYS = [
    (0.0, (-1.7, -16.4, 1.05), (0.1, 6.0, 4.3), 30, 4.0),           # over the dusk lake from the first frame,
    (12.0, (-1.0, -13.4, 0.95), (0.3, 6.0, 3.7), 30, 3.6),          # the titles held over the open sky
    (20.0, (0.2, -11.2, 0.62), (2.8, -5.0, 0.4), 36, 3.0),          # down to the water as the music fills
    (28.0, (1.4, -9.0, 0.36), (3.5, -5.6, 0.18), 45, 2.4),          # verse 1: one lantern alone, close
    (38.0, (2.2, -7.6, 0.30), (3.5, -5.6, 0.18), 60, 2.0),
    (47.0, (4.3, -7.55, 0.30), (3.5, -5.5, 0.18), 65, 2.0),
    (55.0, (4.4, -8.1, 0.30), (3.55, -4.7, 0.2), 50, 1.8),          # Greeting: the first pair meets, rack focus
    (62.0, (4.75, -7.6, 0.34), (3.55, -4.8, 0.2), 52, 2.0),
    (70.0, (2.4, -9.0, 0.42), (0.2, 0.0, 0.3), 28, 3.2),            # Consideration: a low glide among them
    (77.0, (1.35, -6.7, 0.38), (0.0, 1.0, 0.3), 26, 3.2),
    (85.0, (0.75, -4.5, 0.35), (-0.86, -2.79, 0.18), 45, 2.4),
    (93.0, (0.35, -4.55, 0.33), (-0.86, -2.8, 0.18), 60, 2.0),      # verse 2: a slow arc round one lantern
    (102.0, (-0.65, -4.9, 0.30), (-0.9, -2.8, 0.18), 65, 1.9),
    (110.0, (-2.3, -4.45, 0.40), (-1.0, -2.7, 0.18), 62, 2.0),
    (118.0, (-1.6, -5.7, 0.85), (1.0, 3.0, 0.4), 32, 3.0),          # Respect: they gather and sail away together
    (127.0, (0.6, -5.1, 1.5), (4.0, 6.0, 0.4), 28, 3.4),
    (136.0, (3.4, -1.6, 0.6), (6.7, 2.64, 0.18), 42, 2.6),          # the hush: the sky-blue lantern, alone
    (142.0, (4.55, -0.05, 0.36), (6.7, 2.64, 0.18), 58, 2.0),
    (147.5, (5.3, 0.9, 0.32), (6.7, 2.64, 0.18), 75, 1.8),
    _tracking(153.0), _tracking(159.0), _tracking(165.0), _tracking(171.0),   # verse 3: alongside it, low
    (178.0, (4.1, -6.4, 0.45), (0.3, 3.0, 0.6), 35, 2.2),           # the long lift: the heart forms beyond it
    (186.0, (3.6, -6.3, 0.5), (0.4, 2.0, 0.6), 35, 2.4),
    (190.5, (2.7, -7.5, 0.85), (0.5, -3.3, 0.62), 34, 3.2),         # Concession: a slow push-in on the words
    (195.5, (2.35, -7.0, 0.82), (0.2, -3.1, 0.62), 37, 3.2),
    (199.5, (2.0, -6.6, 0.8), (-0.15, -2.75, 0.62), 38, 3.0),
    (203.0, (1.35, -6.5, 1.0), (0.1, 3.6, 1.1), 33, 3.2),           # push in on the heart as the Earth rises
    (205.5, (0.85, -5.75, 1.3), (0.0, 4.4, 1.15), 35, 3.6),
    (209.5, (0.35, -8.3, 4.0), (0.0, 4.6, 0.6), 28, 4.5),           # the peak: rise to see the whole heart
    (216.0, (-0.1, -12.4, 9.0), (0.0, 5.0, 0.35), 26, 5.0),
    (224.0, (-0.3, -13.0, 9.5), (0.0, 5.0, 0.5), 26, 5.0),
    (232.0, (-0.15, -13.6, 9.0), (0.0, 5.0, 0.9), 26, 5.0),         # the ending: the heart lifts into the emblem
    (240.0, (0.05, -14.2, 8.6), (0.05, 24.0, 19.0), 26, 5.0),       # the pastel day: the eyes lift to the bright
    (250.0, (0.2, -14.6, 8.5), (0.1, 25.0, 19.4), 26, 5.0),         # sky, so the card rests on clean pastel
    (TOTAL, (0.4, -15.0, 8.4), (0.15, 26.0, 19.8), 26, 5.0),
]

# a close-up's look follows its lantern's slow drift: (subject, fade in, fade out, metres to the right of the picture's
# centre: verse 1 keeps its lantern clear of the corner logo); "pair" is the first pair's middle
AIMS = [("L10", (24.0, 27.0), (52.0, 55.0), 0.28), ("pair", (52.0, 55.0), (64.0, 68.0), 0.0),
        ("L21", (81.0, 85.0), (110.0, 113.0), 0.0), ("lonely", (134.0, 138.0), (168.0, 182.0), 0.0)]
# focus pulls: within a window the focus moves between subjects ("look" is the shot's own target)
RACKS = [((53.0, 65.0), [(53.0, "L10"), (55.6, "L10"), (58.6, "L20"), (62.0, "pair")]),
         ((172.0, 189.0), [(172.0, "lonely"), (177.0, "lonely"), (180.5, "look")])]
FIRST_PAIR = (10, 20, (53.7, 62.0))      # Greeting: two lanterns drift together and meet on the first lift
FIRST_LIGHT = (10, 30.64)                # the first close-up's lantern lights on this downbeat


def _catmull(p0, p1, p2, p3, u):
    p0, p1, p2, p3 = map(np.asarray, (p0, p1, p2, p3))
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def cam_at(t, ks=None):
    ks = ks or CAM_KEYS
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
    pos = pos + np.array([0.012 * math.sin(t * 0.21), 0.008 * math.sin(t * 0.17 + 1.0), 0.006 * math.sin(t * 0.29)])
    return Vector(pos), Vector(tgt), lens, fstop


def cam_xy_path():
    return np.array([cam_at(t, LAYOUT_KEYS)[0][:2] for t in np.arange(0.0, TOTAL, 0.5)])


# --------------------------------------------------------------------------------------------- pieces
def lantern_paper():
    """Mulberry paper lit from inside; its colour is the lantern's own (object colour), cream near the flame.
    The object colour's alpha is the lantern's warmth (0..1, times 4 for the strength)."""
    mat = bpy.data.materials.new("Lantern paper in the nine colours")
    nt = mat.node_tree if mat.use_nodes else None
    if nt is None:
        mat.use_nodes = True
        nt = mat.node_tree
    nodes, link = nt.nodes, nt.links.new
    for n in list(nodes):
        nodes.remove(n)
    out = nodes.new("ShaderNodeOutputMaterial")
    b = nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = 0.75
    b.inputs["Subsurface Weight"].default_value = 0.2
    b.inputs["Transmission Weight"].default_value = 0.1
    info = nodes.new("ShaderNodeObjectInfo")
    uv = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    link(uv.outputs["UV"], sep.inputs[0])
    rise = nodes.new("ShaderNodeMapRange")              # cream at the flame's height, the colour toward the rim
    rise.inputs["From Min"].default_value = 0.05
    rise.inputs["From Max"].default_value = 0.95
    rise.inputs["To Min"].default_value = 0.62
    rise.inputs["To Max"].default_value = 1.0
    link(sep.outputs["Y"], rise.inputs["Value"])
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = kit.hex_rgb("#FFF2DC")
    link(info.outputs["Color"], mix.inputs["B"])
    link(rise.outputs["Result"], mix.inputs["Factor"])
    link(mix.outputs["Result"], b.inputs["Base Color"])
    link(mix.outputs["Result"], b.inputs["Emission Color"])
    fib = nodes.new("ShaderNodeTexNoise")
    fib.inputs["Scale"].default_value = 7
    link(uv.outputs["UV"], fib.inputs["Vector"])
    grain = nodes.new("ShaderNodeMapRange")
    grain.inputs["To Min"].default_value = 0.55
    grain.inputs["To Max"].default_value = 1.35
    link(fib.outputs["Fac"], grain.inputs["Value"])
    warm = nodes.new("ShaderNodeMath")
    warm.operation = "MULTIPLY"
    link(info.outputs["Alpha"], warm.inputs[0])
    link(grain.outputs["Result"], warm.inputs[1])
    gain = nodes.new("ShaderNodeMath")
    gain.operation = "MULTIPLY"
    gain.inputs[1].default_value = 5.0
    link(warm.outputs[0], gain.inputs[0])
    link(gain.outputs[0], b.inputs["Emission Strength"])
    link(b.outputs["BSDF"], out.inputs["Surface"])
    return mat


def lantern_meshes():
    """Codex's lantern (s07_stills.lantern_model), its parts merged into one mesh per material so that 134 copies
    stay light; the paper takes the nine-colour material."""
    parts = stills.lantern_model()
    scene = bpy.context.scene
    for p in parts:
        scene.collection.objects.link(p)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    groups = {}
    paper = lantern_paper()
    for p in parts:
        mat = p.material_slots[0].material
        if p.name.startswith("Hand-shaped mulberry paper"):
            mat = paper
        me = bpy.data.meshes.new_from_object(p.evaluated_get(dg))
        me.transform(p.matrix_world)
        groups.setdefault(mat.name, (mat, []))[1].append(me)
    out = []
    for name, (mat, meshes) in groups.items():
        bm = bmesh.new()
        for me in meshes:
            bm.from_mesh(me)
            bpy.data.meshes.remove(me)
        merged = bpy.data.meshes.new("Lantern " + name)
        bm.to_mesh(merged)
        bm.free()
        merged.materials.clear()
        merged.materials.append(mat)
        for poly in merged.polygons:
            poly.material_index = 0
            poly.use_smooth = True
        out.append((name, merged, mat))
    for p in parts:
        bpy.data.objects.remove(p, do_unlink=True)
    return out, paper


def ring_curve(name, color, width=0.008, strength=3.0):
    pts = [(math.cos(a), math.sin(a), 0.0) for a in np.linspace(0, math.tau, 129)[:-1]]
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
    return ob, mat.node_tree.nodes["Emission"].inputs["Strength"], mat


def earth():
    """The globe inside the heart: oceans, Natural Earth land and clouds, with a blue limb (Song 4's Earth)."""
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
    globe = kit.uv_sphere("Earth with geographic land and clouds", 1.0, (0, 0, 0), material, seg=72, rings=44)
    for polygon in globe.data.polygons:
        polygon.use_smooth = True
    # UV sphere from kit has no UVs for the map: use generated coordinates on a sphere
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
    power = nodes.new("ShaderNodeMath")
    power.operation = "POWER"
    power.inputs[1].default_value = 4.5
    link(facing.outputs["Facing"], power.inputs[0])
    mix = nodes.new("ShaderNodeMixShader")
    link(power.outputs[0], mix.inputs[0])
    link(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    link(nodes["Emission"].outputs[0], mix.inputs[2])
    link(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    air = kit.uv_sphere("Soft blue air around Earth", 1.032, (0, 0, 0), rim, seg=72, rings=44)
    return globe, air


def inscription(body, font, size, core, glow):
    """Letters of light, revealed left to right (the trace input), their core pale and their edge in the colour."""
    mat = bpy.data.materials.new(body)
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
    tint.inputs["A"].default_value = kit.hex_rgb(core)
    tint.inputs["B"].default_value = kit.hex_rgb(glow)
    link(facing.outputs["Facing"], tint.inputs["Factor"])
    link(tint.outputs["Result"], em.inputs["Color"])
    gen = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    link(gen.outputs["Generated"], sep.inputs[0])
    threshold = nodes.new("ShaderNodeMath")
    threshold.operation = "SUBTRACT"
    link(sep.outputs["X"], threshold.inputs[1])
    feather = nodes.new("ShaderNodeMapRange")
    feather.inputs["From Max"].default_value = .12
    link(threshold.outputs[0], feather.inputs["Value"])
    reveal = nodes.new("ShaderNodeMixShader")
    link(feather.outputs[0], reveal.inputs[0])
    link(nodes.new("ShaderNodeBsdfTransparent").outputs[0], reveal.inputs[1])
    link(em.outputs[0], reveal.inputs[2])
    link(reveal.outputs[0], out.inputs["Surface"])
    text = kit.lit_text(body, (0, 0, 0), size, mat, font=font, extrude=.006, bevel=0.0015)
    return text, em.inputs["Strength"], threshold.inputs[0]


# --------------------------------------------------------------------------------------------- the lanterns' ways
def scatter_homes(rng, n, avoid):
    """Where each lantern floats alone at the start: far apart, never on the camera's way."""
    homes = []
    tries = 0
    while len(homes) < n and tries < 200000:
        tries += 1
        x, y = rng.uniform(-13, 13), rng.uniform(-12, 36)
        if abs(x) > 4 + 0.75 * (y + 12):        # keep to the camera's view of the lake
            continue
        if np.min(np.hypot(avoid[:, 0] - x, avoid[:, 1] - y)) < 1.6:
            continue
        spacing = 1.7 + 0.06 * max(0.0, y)
        if homes and min(math.hypot(x - hx, y - hy) for hx, hy in homes) < spacing:
            continue
        homes.append((x, y))
    return homes


class Lantern:
    def __init__(self, i, models, color, scale, home):
        self.i, self.color, self.scale, self.home = i, color, scale, home
        self.root = bpy.data.objects.new(f"Lantern {i}", None)
        kit.link(self.root)
        self.paper = None
        self.parts = []
        for name, mesh, mat in models:
            ob = kit.link(bpy.data.objects.new(f"Lantern {i} {name}", mesh))
            ob.parent = self.root
            self.parts.append(ob)
            if mat.name.startswith("Lantern paper"):
                self.paper = ob
        self.phase = (i * 0.618) % 1.0
        self.root.scale = (scale,) * 3

    def show(self, on):
        for ob in self.parts:
            ob.hide_render = not on

    def set(self, pos, yaw, scale, rgb, warmth):
        self.root.location = pos
        self.root.rotation_euler = (0.0, 0.0, yaw)
        self.root.scale = (max(1e-3, scale),) * 3
        self.paper.color = (rgb[0], rgb[1], rgb[2], max(0.0, min(1.0, warmth)))


def mix_rgb(a, b, k):
    return tuple(a[j] + (b[j] - a[j]) * k for j in range(3))


def rgb(hexstr):
    return tuple(kit.hex_rgb(hexstr)[:3])


class Film:
    def __init__(self, samples):
        rng = random.Random(7707)
        self.depth_composite = False
        self.sc = sc = bpy.context.scene
        stills.lake(sc, 3)
        world = sc.world.node_tree
        self.ramp = next(n for n in world.nodes if n.type == "VALTORGB" and len(n.color_ramp.elements) == 5).color_ramp
        self.dusk = [tuple(e.color) for e in self.ramp.elements]
        # the dusk of the sample (rose, peach and violet), then the promo's pastel day by element:
        # 0 the sun's band, 0.055 the horizon, 0.20 low sky, 0.42 high sky, 1 the zenith
        order = sorted(range(5), key=lambda k: self.ramp.elements[k].position)
        dusk = {0.0: (1.65, 0.62, 0.20, 1), 0.055: kit.hex_rgb("#FFC18B"), 0.20: kit.hex_rgb("#D491AC"),
                0.42: kit.hex_rgb("#8063A6"), 1.0: kit.hex_rgb("#3C5684")}
        # rich, never white (Anthony, bible 0g "never white out"): gold at the sun, peach, rose, lilac, sky blue
        pastel = {0.0: (1.55, 1.0, 0.62, 1), 0.055: (1.38, 0.9, 0.72, 1), 0.20: (1.12, 0.72, 0.9, 1),
                  0.42: (0.78, 0.72, 1.12, 1), 1.0: (0.46, 0.68, 1.1, 1)}     # bright, never slate blue
        self.sky_keys = []
        for k in order:
            e = self.ramp.elements[k]
            near = min(dusk, key=lambda p: abs(p - e.position))
            self.sky_keys.append((e, dusk[near], pastel[near]))
        self.sky_bg = world.nodes["Background"].inputs["Strength"]
        self.water = bpy.data.materials["Dark violet lake"].node_tree.nodes
        self.water_bsdf = next(n for n in self.water if n.type == "BSDF_PRINCIPLED")
        stills.shore(rng, 30)
        self.banks = [m for m in bpy.data.materials if m.name.startswith("Wooded bank")]
        self.bank_colors = [tuple(next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                                  .inputs["Base Color"].default_value) for m in self.banks]
        self.sun = kit.sun((0.34, -0.76, -0.28), "#FFC78F", 0.39, angle=12, name="Late sun")
        self.fill = kit.area((-3.5, -2, 5), (0, 0, 0), "#B9A2F6", 85, 8, "Violet sky fill")
        self.warm = kit.area((2.5, -9, 6), (0, 3, 0), "#FFC9A0", 0, 10, "Warm light of the lift")
        disk = kit.emission("Sun low through the haze", "#FFD2A1", 3.6)
        self.sun_disk = kit.uv_sphere("Last light above the ridgeline", 1.1, (-15.5, 70, 3.6), disk, seg=32, rings=16)
        self.sun_power = disk.node_tree.nodes["Emission"].inputs["Strength"]
        self.mist = kit.mist_volume("Mist over the far bank", (90, 30, 2.0), (0, 32, .95),
                                    density=.05, color=kit.hex_rgb("#FFCFAB"))
        self.mist_node = self.mist.data.materials[0].node_tree.nodes.get("Principled Volume")
        self.cam = kit.camera((0, -14, 1), (0, 6, 0.6), lens=30, fstop=4.0, focus=12)

        # the lanterns: 72 for the heart (two streams), one lonely sky-blue lantern and the one that lets it through,
        # and the rest of the 134 adrift on the far water
        models, self.paper_mat = lantern_meshes()
        self.flame_mat = next(mat for _n, _m, mat in models if mat.name.startswith("Candle flame"))
        avoid = cam_xy_path()
        homes = scatter_homes(np.random.default_rng(77), N_LANTERNS, avoid)
        homes.sort(key=lambda h: h[1])
        nine = [rgb(c) for c in NINE]
        self.lanterns = [Lantern(i, models, nine[i % 9], 0.62, h) for i, h in enumerate(homes)]
        rng.shuffle(self.lanterns)
        self.heart = {0: self.lanterns[:N_SIDE], 1: self.lanterns[N_SIDE:2 * N_SIDE]}
        self.hero_aside = self.lanterns[2 * N_SIDE]          # eases aside
        self.hero_lonely = self.lanterns[2 * N_SIDE + 1]     # the lonely one, let through
        self.hero_lonely.color = rgb(SKY_BLUE)
        self.by_i = {lan.i: lan for lan in self.lanterns}
        assert math.dist(self.hero_lonely.home, LONELY_HOME) < 0.01, self.hero_lonely.home   # the shots expect it
        self.crowd = self.lanterns[2 * N_SIDE + 2:]
        for n, lan in enumerate(self.crowd):              # each lights on a downbeat between the first lift and the long lift
            lan.light_at = float(DOWNBEATS[np.searchsorted(DOWNBEATS, 53.3 + (176.0 - 53.3) * ((n * 0.618) % 1.0))])
        for lan in self.crowd:                               # the crowd stays out on the far water
            x, y = lan.home
            if y < 14:
                lan.home = (x * 1.8 + math.copysign(4.0, x or 1), 14 + (y + 12) * 0.6)
        self.emblem_xy = {s: emblem_outline(s, N_SIDE) for s in (0, 1)}
        # each stream: lantern k leaves the front of its stream at depart[k] and glides round the outside of the
        # heart to its place (tip first, the cleft last, just before the peak), coming in from outside
        self.flights = {}
        for s in (0, 1):
            front, back = np.asarray(QUEUE_FRONT[s]), np.asarray(QUEUE_BACK[s])
            flights = []
            for (x, y), (nx, ny) in heart_slots(s, N_SIDE):
                slot = np.array((x, y))
                c = slot + 2.6 * np.array((nx, ny))
                c[1] = max(c[1], y - 0.5)                 # the lowest places are reached from the side
                p1 = front + 0.45 * (c - front)
                curve = [bezier(front, p1, c, slot, u) for u in np.linspace(0, 1, 60)]
                length = float(np.sum(np.linalg.norm(np.diff(curve, axis=0), axis=1)))
                flights.append(dict(p=(front, p1, c, slot), dur=length / FLY))
            last = flights[-1]["dur"]
            step = (STREAM_DONE - STREAMS_START - last) / (N_SIDE - 1)
            for k, f in enumerate(flights):
                f["depart"] = STREAMS_START + k * step + (0.5 * step if s == 1 else 0.0)
            self.queue = dict(step=step)
            self.flights[s] = dict(list=flights, front=front, back=(back - front) / np.linalg.norm(back - front))
        # the hero lights (only a few real candle lights; the rest glow by their paper)
        self.hero_lights = [kit.point((0, 0, 0), "#FFD499", 0, 0.05, "Candle light " + str(k)) for k in range(2)]

        # rings of light on the water: Concession's sky-blue ring, and on the peak rings of every colour
        self.rings = []
        ob, power, _m = ring_curve("Concession ring", SKY_BLUE, 0.008)
        self.rings.append(dict(c=(1.75, -2.95), t0=192.6, grow=lambda a: 0.25 + 0.2 * a, ob=ob,
                               power=power, life=6.5, k=2.4))
        self.glint_mats = []
        for j, color in enumerate(NINE):
            ob, power, mat = ring_curve(f"Ring of every colour {j}", color, 0.011)
            self.glint_mats.append(mat)
            self.rings.append(dict(c=(GLOBE.x, GLOBE.y), t0=PEAK + 0.12 * j, grow=lambda a: 0.8 + 0.85 * a, ob=ob,
                                   power=power, life=7.0, k=3.2))

        # motes and confetti of light in the nine colours, rising slowly, bursting on the peak
        glitter = [kit.emission("Glitter " + str(i), c, 4.5) for i, c in enumerate(NINE + ["#FFD388"])]
        self.glint_mats += glitter
        self.mote_power = [m.node_tree.nodes["Emission"].inputs["Strength"] for m in glitter]
        diamond = [(0, 0, 0.018), (0.015, 0, 0), (0, 0.011, 0), (-0.015, 0, 0), (0, -0.011, 0), (0, 0, -0.018)]
        dfaces = [(top, k, 1 + k % 4) for top in (0, 5) for k in range(1, 5)]
        self.motes = []
        for i in range(260):
            p = (rng.uniform(-9, 9), rng.uniform(-8, 16), rng.uniform(0.1, 3.2))
            if i % 3:
                ob = kit.uv_sphere("Mote of light", rng.uniform(0.008, 0.02), (0, 0, 0), glitter[i % 10], seg=8, rings=5)
            else:
                ob = kit.mesh_obj("Confetti of light", diamond, dfaces, glitter[i % 10])
                ob.scale = (1.6,) * 3
            # bible 0k: each mote keeps its own gentle heading (mostly level, a little climb) with a slow sway
            az, climb = rng.uniform(0, math.tau), rng.uniform(-0.2, 0.35)
            heading = Vector((math.cos(az), math.sin(az), climb)).normalized() * rng.uniform(0.05, 0.15)
            sway = (rng.uniform(0.25, 0.6), [rng.uniform(0, math.tau) for _ in range(3)])
            self.motes.append((ob, p, rng.random(), ob.scale.copy(), heading, sway))

        # the globe that rises inside the heart
        self.planet = earth()

        # the words, written in light standing on the water
        self.words = []
        for w in WORDS:
            base = Vector((w["at"][0], w["at"][1], 0.0))
            parts = []
            for body, font, size, z, delay, dur, spacing in (
                    (w["key"].upper(), "jost-latin-500-normal.ttf", 0.125, 1.08, 0.0, 1.4, 1.3),
                    (w["phrase"], "cormorant-garamond-latin-600-italic.ttf", 0.25, 0.76, 1.2, 2.6, 1.0)):
                ob, power, trace = inscription(body, font, size, w["core"], w["glow"])
                ob.data.space_character = spacing
                ob.location = (base.x, base.y, z)
                parts.append(dict(ob=ob, power=power, trace=trace, z=z, delay=delay, dur=dur))
            self.words.append(dict(w=w, parts=parts, base=base))

    # ----------------------------------------------------------------------------------------------- per frame
    def motion_blur(self):
        movers = [self.cam] + [lan.root for lan in self.lanterns] + [m[0] for m in self.motes] + list(self.planet)
        return Shutter(self.sc, FPS, movers)

    def instance_particles(self):
        from particles import Field

        return Field("Glitter and hearts over the lake", count=2600,
                     bounds=((-7.0, -3.0, 0.1), (7.0, 13.0, 2.6)),
                     sizes=(0.004, 0.016), speed=(0.12, 0.5),
                     kinds=("glitter", "heart"), seed=77, emission=1.8)

    def update_particles(self, t, field):
        reading = max((ss(w["w"]["t0"] - 0.5, w["w"]["t0"], t) * (1 - ss(w["w"]["t1"] - 0.5, w["w"]["t1"] + 0.4, t))
                       for w in self.words), default=0.0)
        amount = 0.25 + 0.75 * min(1.0, brightness(t) + 0.4 * ss(PEAK - 2, PEAK, t))
        amount *= 1 - ss(PASTEL[0], PASTEL[1] + 2, t) * 0.6
        field.set_amount(amount * (1 - 0.85 * reading))

    def select_emitters(self):
        """Mark the glowing materials for the glow pass. passes.emitter() links a Value node into each emission
        strength and returns its socket: the per-frame strengths of the rings and glitter are set there from now on."""
        passes.emitter(self.flame_mat)
        moved = {}
        for material in self.glint_mats:
            strength = material.node_tree.nodes["Emission"].inputs["Strength"]
            moved[strength.as_pointer()] = passes.emitter(material)
        for ring in self.rings:
            ring["power"] = moved.get(ring["power"].as_pointer(), ring["power"])
        self.mote_power = [moved.get(p.as_pointer(), p) for p in self.mote_power]

    def stream_pos(self, side, k, t):
        """Where lantern k of a stream is at time t, and how far it has arrived (0..1)."""
        st = self.flights[side]
        f = st["list"][k]
        if t < f["depart"]:                       # waiting in its stream, which moves up one place each step
            speed = QUEUE_GAP / self.queue["step"]
            x, y = st["front"] + st["back"] * (f["depart"] - t) * speed
            return x, y, 0.0
        u = min(1.0, (t - f["depart"]) / f["dur"])
        u = u * u * (3 - 2 * u) * 0.35 + u * 0.65   # it leaves gently and settles gently
        x, y = bezier(*f["p"], u)
        return float(x), float(y), ss(0.8, 1.0, u)

    def frame(self, t):
        L = loud(t)
        bt = beat(t)
        bright = brightness(t)
        peak = ss(PEAK - 1.0, PEAK + 0.6, t) * (1 - ss(PEAK + 6, PEAK + 14, t))
        pastel = ss(*PASTEL, t) if self.depth_composite else 0.0
        fade = 1.0 if self.depth_composite else 1 - ss(TCL + 0.4, FADE_END, t)

        # camera
        pos, tgt, lens, fstop = cam_at(t)
        cam = self.cam
        cam.location = pos
        cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.data.dof.aperture_fstop = fstop
        cam.data.dof.focus_distance = (tgt - pos).length
        self.sc.view_settings.exposure = math.log2(max(1e-4, fade))

        # the sky: dusk, brighter with each lift, the promo's pastel day at the ending
        for e, dusk, day in self.sky_keys:
            lit = tuple(dusk[k] * (0.72 + 0.6 * bright + 0.25 * peak) for k in range(3)) + (1,)
            e.color = tuple(lit[k] + (day[k] - lit[k]) * pastel for k in range(4))
        self.sky_bg.default_value = 0.75 + 0.35 * bright + 0.05 * L + 0.45 * peak + 0.3 * pastel
        self.sun.data.energy = 0.3 + 0.35 * bright + 0.25 * peak + 0.7 * pastel
        self.sun_power.default_value = 3.0 + 2.5 * bright + 2 * peak
        self.sun_disk.location.z = 3.6 + 1.5 * ss(200, 232, t) + 6 * pastel
        self.fill.data.energy = 85 + 60 * bright + 150 * pastel
        self.warm.data.energy = 120 * bright + 320 * peak + 140 * pastel
        self.water_bsdf.inputs["Base Color"].default_value = mix_rgb(rgb("#281E37"), rgb("#B7A3D6"), pastel) + (1,)
        self.water_bsdf.inputs["Roughness"].default_value = 0.19 + 0.05 * pastel
        for m, c in zip(self.banks, self.bank_colors):
            b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            day = mix_rgb(c[:3], rgb("#D8B4D6"), 0.7)
            b.inputs["Base Color"].default_value = mix_rgb(c[:3], day, pastel) + (1,)
            b.inputs["Emission Color"].default_value = b.inputs["Base Color"].default_value
        if self.mist_node is not None:
            self.mist_node.inputs["Density"].default_value = 0.05 - 0.025 * pastel
            self.mist_node.inputs["Color"].default_value = mix_rgb(rgb("#FFCFAB"), rgb("#FFE6F0"), pastel) + (1,)

        # the lanterns
        warmth = 0.4 + 0.18 * ss(50, 56, t) + 0.3 * bright + 0.3 * peak + 0.05 * bt
        lift = ss(*LIFT, t) if self.depth_composite else 0.0
        give = ss(*HEARTS_GIVE, t) if self.depth_composite else 0.0
        heart_depth = (Vector((HEART[0], HEART[1] - 1.0, 0.4)) - pos).dot(
            (tgt - pos).normalized()) if lift > 0 else 0.0
        frame_h = 2 * heart_depth * math.tan(cam.data.angle_y / 2) if lift > 0 else 0.0
        if lift > 0:
            # the frame's vertical extent from the sensor (fit horizontal, 16:9)
            frame_h = 2 * heart_depth * (cam.data.sensor_width / 2 / cam.data.lens) * 9 / 16
        bob = lambda lan: 0.012 * math.sin(1.7 * t + lan.phase * 9)
        for side in (0, 1):
            heart_color = rgb(GOLD if side == 0 else ROSE)
            for k, lan in enumerate(self.heart[side]):
                hx, hy = lan.home
                sx, sy, arrived = self.stream_pos(side, k, t)
                gather = ss(112.0, 170.0, t)          # alone, then gathered toward the streams (not in the preview)
                dx = 0.25 * math.sin(0.05 * t + lan.phase * 7)
                if lan.i in FIRST_PAIR[:2]:          # Greeting: the first pair drifts together and meets
                    first, second, (m0, m1) = FIRST_PAIR
                    shared = 0.25 * math.sin(0.05 * t + self.by_i[first].phase * 7)
                    dx += (shared - dx) * ss(m0 - 3.0, m0 + 4.0, t)
                    hy += (0.62 if lan.i == first else -0.88) * ss(m0, m1, t)
                if t < 170.0:
                    qx, qy, _ = self.stream_pos(side, k, 170.0)
                    x, y = hx + dx + (qx - hx - dx) * gather, hy + (qy - hy) * gather
                else:
                    x, y = sx, sy
                p = Vector((x, y, bob(lan)))
                col = mix_rgb(lan.color, heart_color, ss(176.0, 186.0, t) * 0.65 + 0.35 * arrived)
                scale = lan.scale
                if lift > 0:
                    sx_, sy_ = self.emblem_xy[side][k]
                    target = kit.camera_plane(self.sc, cam, (sx_, sy_), heart_depth)
                    p = p.lerp(target, lift) + Vector((0, 0, 0.35 * math.sin(math.pi * lift)))
                    tiny = 0.026 * frame_h / 0.58
                    scale = scale + (tiny - scale) * lift
                    col = mix_rgb(col, heart_color, lift)
                ember = 1.0
                if lan.i == FIRST_LIGHT[0]:          # the first close-up: its lantern lights on a downbeat
                    ember = 0.3 + 0.7 * ss(FIRST_LIGHT[1] - 0.15, FIRST_LIGHT[1] + 1.1, t)
                lan.set(p, lan.phase * 6.0, scale * max(0.001, 1 - give), col,
                        (warmth + 0.15 * arrived + 0.35 * lift) * (1 - 0.6 * give) * fade * ember)
                lan.show(give < 0.995)

        # Concession: one lantern eases aside, the lonely sky-blue one drifts through and into the heart
        a, b = self.hero_aside, self.hero_lonely
        wx, wy = WORDS[0]["at"]
        aside = ss(189.2, 191.8, t) * (1 - ss(196.5, 199.0, t))
        ax = 1.7 + 0.08 * math.sin(0.1 * t) - 0.65 * aside
        ay = -2.95 + 0.4 * aside
        through = ss(190.6, 197.5, t)
        bp = bezier(np.array((2.1, -4.3)), np.array((1.9, -3.5)), np.array((1.2, -2.1)), np.array((0.0, -1.0)),
                    through)
        bx = float(bp[0]) + 0.2 * math.sin(0.07 * t) * (1 - through)
        by = float(bp[1]) + 1.6 * ss(197.5, 206.0, t)
        follow = ss(197.0, 206.0, t)                  # then it follows the lonely one into the heart
        ax, ay = ax + (0.35 - ax) * follow, ay + (1.75 - ay) * follow
        lonely_warm = 0.25 + 0.55 * ss(191.0, 195.5, t)
        for lan, (x, y), w_ in ((a, (ax, ay), warmth), (b, (bx, by), lonely_warm + 0.25 * bright)):
            sc = lan.scale
            # from their homes they drift, alone, to where they meet (no jump: Anthony saw only the far water then)
            glide = ss(*LONELY_GLIDE, t) if lan is b else ss(150.0, 174.0, t)
            hx, hy = lan.home
            p = Vector((hx + (x - hx) * glide, hy + (y - hy) * glide, bob(lan)))
            if lift > 0:
                target = kit.camera_plane(self.sc, cam, (0.5 + (0.03 if lan is a else -0.03), 0.47), heart_depth)
                p = p.lerp(target, lift)
                sc = sc * (1 - 0.6 * lift)
            lan.set(p, lan.phase * 6.0, sc * max(0.001, 1 - give), lan.color, w_ * (1 - 0.6 * give) * fade)
            lan.show(give < 0.995)
        for light, lan in zip(self.hero_lights, (a, b)):
            light.location = lan.root.location + Vector((0, 0, 0.18))
            light.data.energy = (3.0 if lan is a else 4.5) * (1 - lift) * fade * (0 if t < 170 else 1)

        # the crowd adrift on the far water: dark at first (each lit lantern is alone), lit one by one through the
        # song (no one is left alone), brighter with the music
        for n, lan in enumerate(self.crowd):
            lit = ss(lan.light_at, lan.light_at + 2.5, t)
            hx, hy = lan.home
            x = hx + 0.35 * math.sin(0.04 * t + lan.phase * 9)
            y = hy + 0.25 * math.sin(0.03 * t + lan.phase * 5)
            lan.set(Vector((x, y, bob(lan))), lan.phase * 6.0, lan.scale, lan.color,
                    (0.03 + (warmth * 0.9 - 0.03) * lit + 0.2 * pastel) * fade)
            lan.show(True)

        # close-ups: the look follows its lantern's drift, and the focus pulls between subjects
        tgt = self.aim(t, pos, tgt)
        view = (tgt - pos).normalized()
        cam.rotation_euler = view.to_track_quat("-Z", "Y").to_euler()
        cam.data.dof.focus_distance = max(0.3, (self.focus(t, tgt) - pos).dot(view))

        # the globe rises inside the heart before the peak, then into the emblem's globe
        orb = ss(200.0, 206.5, t)
        g_pos = GLOBE + Vector((0, 0, -1.2 * (1 - orb) + 0.03 * math.sin(t * 1.1)))
        g_r = GLOBE_R * max(0.001, orb)
        if lift > 0:
            (ex, ey), er = EMBLEM_GLOBE
            g_pos = g_pos.lerp(kit.camera_plane(self.sc, cam, (ex, ey), heart_depth - 0.6), lift)
            g_r = g_r + (er * frame_h * (heart_depth - 0.6) / heart_depth - g_r) * lift
        gone = ss(*EARTH_GIVE, t) if self.depth_composite else 0.0
        for part in self.planet:
            part.hide_render = orb < 0.002 or gone > 0.995
            part.location = g_pos
            part.scale = (max(0.001, g_r * (1 - gone)),) * 3
        self.planet[0].rotation_euler = (0.25, -0.2, 2.4 + 0.09 * t)

        # rings of light on the water
        for ring in self.rings:
            age = t - ring["t0"]
            on = ss(0, 0.45, age) * (1 - ss(ring["life"] * 0.55, ring["life"], age)) * (1 - pastel)
            ring["ob"].hide_render = on < 0.003
            if ring["ob"].hide_render:
                continue
            rad = ring["grow"](age)
            ring["ob"].location = (ring["c"][0], ring["c"][1], 0.014)
            ring["ob"].scale = (rad, rad, 1)
            ring["power"].default_value = on * (ring["k"] + 1.2 * bt)

        # motes drift slowly in the nine colours, each on its own heading with a slow sway (bible 0k); on the peak they
        # spread out from the heart and stay spread (never pulled back)
        for power in self.mote_power:
            power.default_value = (3.0 + 3.0 * bright + 5.0 * peak) * (1 - 0.4 * pastel)
        burst = ss(PEAK - 0.1, PEAK + 2.5, t)
        flare = 1 + 0.6 * ss(PEAK - 0.1, PEAK + 0.5, t) * (1 - ss(PEAK + 5, PEAK + 11, t))
        shown = 0.18 + 0.82 * min(1.0, bright + peak)
        for n, (ob, p0, ph, base, heading, (rate, seeds)) in enumerate(self.motes):
            loc, edge = [], 1.0
            for k in range(3):
                u = ((p0[k] - MOTE_LO[k]) / MOTE_SPAN[k] + heading[k] * t / MOTE_SPAN[k]) % 1.0
                edge = min(edge, u, 1 - u)
                loc.append(MOTE_LO[k] + u * MOTE_SPAN[k] + 0.07 * math.sin(rate * t + seeds[k]))
            out = Vector((loc[0] - GLOBE.x, loc[1] - GLOBE.y, 0)) * (0.5 * burst)
            ob.location = (loc[0] + out.x, loc[1] + out.y, loc[2])
            ob.rotation_euler = (0.35 * t + ph * 7, ph * 5 + 0.2 * math.sin(rate * t), 0.25 * t)
            ob.scale = base * max(0.001, flare * min(1.0, 12 * edge))
            ob.hide_render = ph > shown

        # the words: written stroke by stroke, held to be read, then they sink back into the water
        for word in self.words:
            w = word["w"]
            base = word["base"]
            yaw = math.atan2(pos.x - base.x, -(pos.y - base.y))
            for p in word["parts"]:
                start = w["t0"] + p["delay"]
                write = ss(start, start + p["dur"], t)
                leave = ss(w["t1"] - 1.1, w["t1"], t)
                amount = ss(start - 0.1, start + 0.4, t) * (1 - leave)
                p["ob"].hide_render = amount < 0.002
                p["trace"].default_value = 1.14 * write
                p["power"].default_value = amount * (3.4 + 0.3 * bt)
                p["ob"].location.z = p["z"] - 0.12 * leave
                p["ob"].rotation_euler = (math.radians(84), 0, yaw)

        self.clear_view(t)

    def subject(self, name):
        if name == "pair":
            a, b = (self.by_i[i].root.location for i in FIRST_PAIR[:2])
            return (a + b) / 2 + Vector((0, 0, 0.16))
        lan = self.hero_lonely if name == "lonely" else self.by_i[int(name[1:])]
        return lan.root.location + Vector((0, 0, 0.16 * lan.root.scale[0] / 0.62))

    def aim(self, t, pos, tgt):
        for name, (a, b), (c, d), right in AIMS:
            w = ss(a, b, t) * (1 - ss(c, d, t))
            if w > 0:
                subj = self.subject(name)
                side = (subj - pos).cross(Vector((0, 0, 1))).normalized()
                tgt = tgt.lerp(subj - side * right, w)
        return tgt

    def focus(self, t, look):
        for (w0, w1), keys in RACKS:
            if not w0 <= t <= w1:
                continue
            pts = [(k, look if name == "look" else self.subject(name)) for k, name in keys]
            point = pts[0][1]
            for (k0, p0), (k1, p1) in zip(pts, pts[1:]):
                if t >= k0:
                    point = p0.lerp(p1, ss(k0, k1, t))
            edge = ss(w0, w0 + 1.0, t) * (1 - ss(w1 - 1.0, w1, t))
            return look.lerp(point, edge)
        return look

    def clear_view(self, t):
        """Nothing near the lens; nothing between the camera and the words being read."""
        cam = self.cam.location
        reading = [Vector((w["base"].x, w["base"].y, 0.6)) for w in self.words
                   if any(not p["ob"].hide_render for p in w["parts"])]
        for ob, *_ in self.motes:
            if ob.hide_render:
                continue
            d = ob.location - cam
            if d.length < 1.6:
                ob.hide_render = True
                continue
            for target in reading:
                tv = target - cam
                if d.length < tv.length + 0.3 and d.normalized().dot(tv.normalized()) > 0.93:
                    ob.hide_render = True
                    break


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
