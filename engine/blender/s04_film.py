"""Song 4, I'm Sorry, Please Forgive Me: "Rain on the Still Lake", the full film in real 3D (Blender Cycles). Version 4.

Anthony, 2026-12-04, after the version 3 films: "Visually it looks great but the video is really boring. It barely has
any effects. It needs emotion. It needs to be dramatic. There needs to be climax and low moments. None of the
typography or text effects were applied."

Version 3's world is kept (the lake, the mountains, the rain, the candle, the rings, the water hearts and the Earth).
Version 4 follows the new concert bible (project-docs/concert-bible/CONCERT-BIBLE.md) and the song's arc, written first
(project-docs/concert-bible/songs/s04-arc.md):

- an emotional arc, energy(t): two lows (the hush before the golden drop, the interlude) that are dim, cool and nearly
  still, and three climaxes (chorus 1, chorus 2 and the last chorus, the biggest) with bursts of light, big camera
  moves and the strongest effects together;
- the learned effects (engine/blender/fx.py): sparkle in three sizes following the arc, star glints on three chosen
  lights, a comet carrying each kind word from giver to receiver, call and answer between floating lights, warm water
  spreading from where the rings meet and staying, parallax round the water hearts, one reveal behind a reed blade,
  glitter gathering into a heart round the Earth at the last climax;
- all lettering is fx.Line (write, rise, drop, leave), each expression with its own entrance;
- a time-smooth camera: nearly still in the lows, big eased moves at the climaxes, one cut (hidden by the reed blade on
  the downbeat at 2:07.68).

No thank-you words in other languages. No people, hands, homes or streets.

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
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import fx  # noqa: E402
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
MEET = (-0.013, 0.047)         # where the green ring reaches the golden one (tools/film_check/cues/s04.json)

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


def hash01(*values):
    """A repeatable number in [0, 1) from integers (the same on every render machine)."""
    x = math.sin(sum(v * k for v, k in zip(values, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453
    return x - math.floor(x)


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


def surge_amount(t):
    """The light of the climaxes: chorus 1, chorus 2 and the last chorus most of all (bible 0g section 5)."""
    chorus = ss(75.0, 84.0, t) * (1 - ss(94.0, 108.0, t))
    second = ss(150.0, 157.0, t) * (1 - ss(167.0, 173.0, t))
    final = ss(169.0, 180.5, t) * (1 - ss(202.0, 210.1, t))
    return chorus, second, final


def ribbons_amount(t):
    """Ribbons of first light in the nine colours: a hint in the interlude, full in chorus 2, gone into the day."""
    return (0.35 * ss(106.0, 124.0, t) + 0.65 * ss(150.0, 158.0, t)) * (1 - 0.45 * ss(166.0, 174.0, t)) \
        * (1 - ss(TCL - 1.0, TCL + 3.0, t)) + 0.30 * ss(176.0, 184.0, t) * (1 - ss(TCL - 1.0, TCL + 3.0, t))


def rays_amount(t):
    """Rays of the dawn behind the far ridge: they open with first light and pour on the last chorus."""
    return (0.25 * ss(112.0, 128.0, t) + 0.45 * ss(152.0, 160.0, t) + 0.45 * ss(174.0, 183.0, t)) \
        * (1 - ss(TCL + 2.0, TCL + 6.0, t))


# The emotional arc (project-docs/concert-bible/songs/s04-arc.md; concert bible section 3): two lows, three climaxes,
# the last the biggest. (time, energy 0 to 1); between keys it eases.
ENERGY_KEYS = [(0.0, 0.25), (20.0, 0.22), (26.0, 0.16), (29.0, 0.12), (37.0, 0.15), (44.0, 0.3), (51.0, 0.36),
               (57.0, 0.46), (64.6, 0.6), (72.0, 0.62), (78.0, 0.76), (84.6, 0.97), (92.0, 0.88), (99.0, 0.72),
               (104.0, 0.34), (110.0, 0.22), (124.0, 0.26), (127.7, 0.45), (140.0, 0.56), (150.0, 0.72),
               (155.0, 0.86), (163.0, 0.97), (170.0, 0.86), (178.0, 0.78), (181.0, 0.9), (186.0, 1.0),
               (195.0, 0.9), (202.14, 1.0), (206.82, 1.0), (210.0, 0.62), (216.0, 0.42), (TOTAL, 0.3)]
CLIMAXES = (T_LOUD, 163.0, 186.14, T_ONE[0], T_ONE[1])     # the big hits: a burst of light on each


def energy(t):
    ks = ENERGY_KEYS
    for (t0, e0), (t1, e1) in zip(ks, ks[1:]):
        if t0 <= t <= t1:
            return e0 + (e1 - e0) * ss(t0, t1, t)
    return ks[-1][1] if t > ks[-1][0] else ks[0][1]


def pulse(t, t0, rise=0.35, hold=1.2, fall=3.5):
    """A burst on a big hit: up fast, then down slowly (never a strobe)."""
    return ss(t0 - rise, t0 + 0.15, t) * (1 - ss(t0 + hold, t0 + hold + fall, t))


def hits(t):
    return max(pulse(t, c) for c in CLIMAXES)


# --------------------------------------------------------------------------------------------- the words
# Exact campaign wording from engine/p3d/words.py (the names and phrases); the meanings are this film's few words.
# Every piece is fx.Line (concert bible section 5): each expression has its own entrance, and each line of a piece
# comes in turn (fx.stagger). Times: entrance starts (t_in), complete (t_full), leaving starts (t_out), gone (t_gone).
# Small in the lows, largest at the last chorus. Places are metres on the lake.
INK = dict(Apology=("#FFF1C8", "#FFCD01"), Inclusiveness=("#E9FFE2", "#28BB4A"),
           Respect=("#E8EBFF", "#637AFF"), Concession=("#E4F4FF", "#3DB4FF"))
SPARK = dict(Apology="#FFD27A", Inclusiveness="#A8F0A0", Respect="#B8C2FF", Concession="#A8DCFF")
NAME_FONT, PHRASE_FONT, MEANING_FONT = ("jost-latin-400-normal.ttf", "cormorant-garamond-latin-600-italic.ttf",
                                        "cormorant-garamond-latin-500-normal.ttf")


def _phrase(key):
    return "\n".join(lake.WORDS[key]["lines"])


PARTS = [
    # Apology, in the hush: the name rises slowly out of the golden ring, small; the phrase writes itself in gold,
    # line by line; the meaning rises a line at a time.
    dict(key="Apology", text="APOLOGY", font=NAME_FONT, size=0.07, spacing=1.55, at=(-0.86, 0.42, 0.34),
         t=(30.1, 32.1, 37.6, 39.0), enter="rise", seconds=1.8, gap=0.0, strength=2.1),
    dict(key="Apology", text=_phrase("Apology"), font=PHRASE_FONT, size=0.082, at=(-0.48, 1.22, 0.47),
         t=(36.4, 39.6, 45.0, 46.4), enter="write", seconds=1.6, gap=1.5, strength=2.3),
    dict(key="Apology", text="Understand their feelings first.\nReach out first.", font=MEANING_FONT, size=0.072,
         at=(-0.2, 0.72, 0.26), t=(44.6, 46.4, 51.4, 52.8), enter="rise", seconds=0.9, gap=0.7, strength=2.2),
    # Inclusiveness, the answer: the name drops in with one overshoot, like the drop landing; the phrase writes in
    # green over the place where the rings meet; the meaning rises.
    dict(key="Inclusiveness", text="INCLUSIVENESS", font=NAME_FONT, size=0.082, spacing=1.45, at=(0.72, 1.05, 0.42),
         t=(59.4, 61.0, 66.0, 67.2), enter="drop", seconds=0.9, gap=0.0, strength=2.5),
    dict(key="Inclusiveness", text=_phrase("Inclusiveness"), font=PHRASE_FONT, size=0.08, at=(-0.02, 0.82, 0.42),
         t=(64.8, 66.8, 72.2, 73.4), enter="write", seconds=1.3, gap=0.7, strength=2.6),
    dict(key="Inclusiveness", text="Embrace each other’s mistakes.", font=MEANING_FONT, size=0.07,
         at=(-0.34, 1.02, 0.27), t=(70.6, 72.4, 77.4, 78.6), enter="rise", seconds=1.0, gap=0.0, strength=2.5),
    # Respect, far out at first light, a listening: the name writes slowly; the phrase rises line by line; the
    # meaning writes slowly.
    dict(key="Respect", text="RESPECT", font=NAME_FONT, size=0.072, spacing=1.6, at=(0.96, 4.72, 0.4),
         t=(141.6, 143.4, 148.6, 149.8), enter="write", seconds=1.8, gap=0.0, strength=2.7),
    dict(key="Respect", text=_phrase("Respect"), font=PHRASE_FONT, size=0.084, at=(1.38, 5.08, 0.5),
         t=(145.2, 148.2, 153.6, 154.8), enter="rise", seconds=1.0, gap=0.8, strength=2.8),
    dict(key="Respect", text="Pause and listen\nwhen opinions differ.", font=MEANING_FONT, size=0.074,
         at=(0.66, 4.58, 0.3), t=(150.6, 152.6, 157.6, 158.8), enter="write", seconds=1.2, gap=0.8, strength=2.8),
    # Concession, on the last chorus, the largest lettering of the film: the name drops in from high; the phrase
    # writes in blue beside the Earth; the meaning rises a line at a time.
    dict(key="Concession", text="CONCESSION", font=NAME_FONT, size=0.24, spacing=1.5, at=(0.0, 2.3, 1.18),
         t=(184.6, 186.4, 191.4, 192.6), enter="drop", seconds=1.0, gap=0.0, strength=3.4),
    dict(key="Concession", text=_phrase("Concession"), font=PHRASE_FONT, size=0.17, at=(1.3, 1.95, 0.78),
         t=(189.0, 190.8, 196.4, 197.6), enter="write", seconds=1.5, gap=0.0, strength=3.4),
    dict(key="Concession", text="Take a breath\nand give way.", font=MEANING_FONT, size=0.15, at=(-1.3, 1.85, 0.7),
         t=(194.2, 196.0, 201.2, 202.4), enter="rise", seconds=1.0, gap=0.6, strength=3.3),
]

# --------------------------------------------------------------------------------------------- camera
# (time, position, target, lens mm, f-stop, roll in degrees). Version 4: the camera follows the arc (concert bible
# sections 2 and 3): nearly still in the lows, travelling and rising in the builds, big eased moves at the climaxes.
# The path is smooth in time (a Catmull-Rom curve with time-scaled tangents), so the speed never jumps at a key.
# One cut, at CUTS, hidden behind a reed blade crossing the lens on the downbeat (fx.in_front, fx.leaf).
CUTS = (127.68,)
CAM_KEYS = [
    # the titles: a slow crane down through the night rain toward the lake
    (0.0, (-1.9, -6.4, 2.9), (0.3, 3.0, 0.9), 28, 4.0, -1.5),
    (6.5, (-1.25, -5.25, 1.8), (0.0, 2.4, 0.55), 30, 3.6, -0.8),
    (13.0, (-1.05, -3.95, 0.9), (-1.25, 0.6, 0.2), 32, 3.2, 0.0),
    # apart: an arc round the lone candle, slowing; it turns with the comet toward where the golden drop will fall
    (19.5, (-0.62, -2.72, 0.56), (-1.42, 0.18, 0.16), 38, 2.8, 0.6),
    (24.5, (-0.96, -2.14, 0.5), (-1.0, 0.12, 0.22), 40, 2.8, 0.2),
    # Low 1, the hush: nearly still, a 10 cm push while APOLOGY rises out of the golden ring
    (28.0, (-0.95, -1.98, 0.5), (-0.89, 0.2, 0.27), 40, 2.8, 0.0),
    (32.5, (-0.935, -1.92, 0.497), (-0.875, 0.23, 0.28), 40, 2.8, 0.0),
    (37.0, (-0.9, -1.86, 0.5), (-0.84, 0.3, 0.3), 40, 2.8, 0.0),
    # the phrase and the meaning: a slow drift right with the focus pulls
    (42.0, (-0.64, -1.62, 0.52), (-0.5, 1.0, 0.4), 40, 3.0, 0.3),
    (47.5, (-0.36, -1.45, 0.52), (-0.26, 0.8, 0.3), 40, 3.0, -0.2),
    # small, then wide after Apology; the build begins: travel and rise
    (52.6, (-0.05, -2.2, 0.88), (-0.1, 0.35, 0.12), 34, 3.2, -0.8),
    (57.4, (0.46, -2.05, 0.64), (0.62, 0.42, 0.16), 36, 3.0, 0.6),
    (62.0, (0.3, -2.0, 0.6), (0.38, 0.6, 0.25), 34, 3.0, 0.4),
    (66.8, (0.1, -1.36, 0.5), (0.08, 0.86, 0.38), 40, 2.8, 0.0),
    (72.2, (-0.16, -1.16, 0.5), (-0.24, 0.98, 0.3), 40, 2.8, -0.5),
    # small, then wide: the camera pulls back and finds the warm water (1:16)
    (76.6, (-0.1, -1.75, 0.82), (-0.1, 0.9, 0.24), 36, 3.0, -0.8),
    # Climax 1: a big crane and a sweeping orbit to the left over the golden bloom
    (81.0, (0.75, -2.85, 1.65), (0.0, 1.2, 0.1), 30, 3.4, 1.5),
    (85.0, (0.3, -3.35, 2.45), (0.0, 2.2, 0.05), 26, 3.6, 1.0),
    (90.0, (-1.55, -3.0, 2.6), (0.0, 2.5, 0.1), 26, 4.0, -1.2),
    (96.0, (-2.6, -1.2, 2.3), (0.2, 3.4, 0.3), 27, 4.0, -1.8),
    (101.5, (-2.25, 0.05, 1.9), (0.5, 5.5, 0.7), 28, 4.0, -1.0),
    # Low 2, the interlude: the glide slows until it is almost still
    (108.0, (-1.78, 0.48, 1.62), (0.6, 6.5, 0.9), 30, 4.0, -0.5),
    (116.0, (-1.5, 0.72, 1.46), (0.7, 6.8, 0.95), 30, 4.0, 0.0),
    (124.0, (-1.28, 0.9, 1.32), (0.8, 6.8, 0.95), 31, 4.0, 0.3),
    (127.68, (-1.18, 0.98, 1.27), (0.85, 6.7, 0.92), 31, 4.0, 0.3),
    # the reveal on the downbeat: far out on the water at first light; Respect
    (127.68, (1.38, 1.08, 0.84), (0.9, 4.2, 0.3), 36, 3.2, 0.2),
    (133.0, (1.12, 1.42, 0.78), (0.92, 4.1, 0.22), 37, 3.1, 0.0),
    (137.0, (0.8, 1.72, 0.72), (0.95, 4.0, 0.12), 38, 3.0, -0.3),
    (142.6, (0.8, 2.1, 0.6), (0.95, 4.55, 0.34), 40, 3.0, 0.0),
    (148.0, (0.98, 2.42, 0.6), (1.26, 4.92, 0.44), 40, 3.0, 0.6),
    (153.0, (0.78, 2.5, 0.62), (0.74, 4.6, 0.3), 40, 3.0, -0.2),
    # Climax 2: small, then wide after Respect; a crane rise and a wide orbit as the rose and violet blooms open
    (157.4, (0.92, 1.66, 1.12), (0.6, 4.5, 0.34), 34, 3.2, -0.6),
    (162.0, (1.75, 0.0, 2.05), (0.0, 4.0, 0.8), 28, 3.6, 2.0),
    (167.5, (1.05, -1.95, 2.55), (-0.2, 2.8, 0.6), 26, 4.0, 1.0),
    (173.5, (-0.6, -3.2, 2.1), (0.0, 1.5, 0.3), 27, 4.0, -0.8),
    (178.5, (-1.45, -3.0, 1.4), (0.0, 0.85, 0.25), 28, 3.8, -0.8),
    # the last chorus: parallax round the water hearts, the nine-colour drops sweeping past; Concession rides the move
    (181.5, (-1.75, -2.2, 1.2), (0.0, 1.0, 0.45), 28, 3.6, -1.5),
    (185.0, (-0.95, -2.78, 1.48), (0.0, 1.32, 0.62), 28, 3.6, -0.8),
    (188.5, (0.4, -2.88, 1.62), (0.05, 1.42, 0.64), 28, 3.6, 0.6),
    (192.0, (1.5, -2.3, 1.36), (0.25, 1.3, 0.56), 29, 3.6, 1.4),
    # the Earth seen through the water hearts, low (C6), the phrase and meaning on either side
    (196.0, (0.4, -1.95, 0.56), (0.1, 1.1, 0.62), 30, 3.4, 0.4),
    (200.0, (-0.2, -2.15, 0.72), (-0.2, 1.2, 0.6), 30, 3.6, -0.3),
    # Climax 3, the two sung "one": a crane up to the whole lake; the heart of light forms round the Earth
    (203.5, (0.0, -3.25, 2.25), (0.0, 1.0, 0.4), 28, 4.0, 0.0),
    (207.5, (0.0, -3.5, 2.75), (0.0, 1.1, 0.42), 30, 4.0, 0.0),
    # the ending: the pastel day and the card (as version 3)
    (211.0, (0.0, -3.6, 2.9), (0.0, 1.2, 0.45), 30, 4.0, 0.0),
    (218.0, (0.03, -3.75, 2.55), (0.0, 8.0, 2.05), 30, 5.6, 0.0),
    (TOTAL, (0.12, -3.3, 2.65), (0.05, 9.0, 2.3), 30, 5.6, 0.0),
]
# Focus pulls: (time, point the lens is focused on; None follows the look target). Between keys the focus distance
# eases from one to the next, so a key a second after another is a focus pull.
FOCUS_KEYS = [
    (0.0, None), (35.6, None), (37.4, (-0.48, 1.22, 0.47)), (44.0, (-0.48, 1.22, 0.47)), (45.6, (-0.2, 0.72, 0.26)),
    (51.0, (-0.2, 0.72, 0.26)), (52.6, None), (64.2, None), (65.8, (-0.02, 0.82, 0.42)), (70.0, (-0.02, 0.82, 0.42)),
    (71.6, (-0.34, 1.02, 0.27)), (77.0, (-0.34, 1.02, 0.27)), (79.0, None),
    (144.6, None), (146.4, (1.38, 5.08, 0.5)), (150.0, (1.38, 5.08, 0.5)), (151.6, (0.66, 4.58, 0.3)),
    (157.0, (0.66, 4.58, 0.3)), (159.0, None),
    (184.0, None), (185.4, (0.0, 2.3, 1.18)), (188.6, (0.0, 2.3, 1.18)), (190.0, (1.3, 1.95, 0.78)),
    (193.8, (1.3, 1.95, 0.78)), (195.4, (-1.3, 1.85, 0.7)), (201.4, (-1.3, 1.85, 0.7)), (203.0, None),
    (TOTAL, None),
]


def _hermite(ts, vals, t):
    """A curve through (ts, vals) whose tangents are scaled by time, so the speed is smooth across every key."""
    ts = np.asarray(ts, float)
    vals = np.asarray(vals, float)
    n = len(ts)
    t = min(max(t, ts[0]), ts[-1])
    i = max(0, min(n - 2, int(np.searchsorted(ts, t, side="right")) - 1))

    def tangent(k):
        lo, hi = max(0, k - 1), min(n - 1, k + 1)
        return (vals[hi] - vals[lo]) / max(1e-6, ts[hi] - ts[lo])

    h = ts[i + 1] - ts[i]
    u = (t - ts[i]) / h
    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    return h00 * vals[i] + h10 * h * tangent(i) + h01 * vals[i + 1] + h11 * h * tangent(i + 1)


def _shot_keys(t):
    """Split CAM_KEYS at each cut: a cut time appears twice (the end of one shot, the start of the next)."""
    shots, cur = [], []
    for k in CAM_KEYS:
        if cur and k[0] == cur[-1][0]:
            shots.append(cur)
            cur = []
        cur.append(k)
    shots.append(cur)
    for sh in shots:
        if t < sh[-1][0] or sh is shots[-1]:
            return sh
    return shots[-1]


def cam_at(t):
    ks = _shot_keys(t)
    ts = [k[0] for k in ks]
    pos = _hermite(ts, [k[1] for k in ks], t)
    tgt = _hermite(ts, [k[2] for k in ks], t)
    lens = float(_hermite(ts, [k[3] for k in ks], t))
    fstop = float(_hermite(ts, [k[4] for k in ks], t))
    roll = float(_hermite(ts, [k[5] for k in ks], t))
    # a hand-held breath, very slow, never a shake; quieter still in the lows
    calm = 0.35 + 0.65 * energy(t)
    pos = pos + calm * np.array([0.008 * math.sin(t * 0.21), 0.006 * math.sin(t * 0.17 + 1.0), 0.004 * math.sin(t * 0.29)])
    return Vector(pos), Vector(tgt), lens, fstop, roll


def focus_at(t, pos, tgt):
    """How far away the lens is focused: on the look target, or pulled to a word (FOCUS_KEYS)."""
    view = (tgt - pos).normalized()

    def dist(point):
        return (tgt - pos).length if point is None else max(0.3, (Vector(point) - pos).dot(view))

    ks = FOCUS_KEYS
    if t <= ks[0][0]:
        return dist(ks[0][1])
    for (t0, p0), (t1, p1) in zip(ks, ks[1:]):
        if t0 <= t <= t1:
            return dist(p0) + (dist(p1) - dist(p0)) * ss(t0, t1, t)
    return dist(ks[-1][1])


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


def uv_mesh(name, verts, faces, uvs, mat):
    """A mesh with one UV per corner (uvs: one (u, v) per vertex)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new(name="UVMap")
    corners = [uvs[i] for poly in me.polygons for i in poly.vertices]
    layer.data.foreach_set("uv", [c for uv in corners for c in uv])
    me.update()
    ob = kit.link(bpy.data.objects.new(name, me))
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    return ob


def veil_material(name, colors, mask):
    """Light that adds to what is behind it (a transparent surface that glows): its colour runs along U through
    `colors`, its strength is `mask` (a function building the mask from the UV node) times a value set per frame.
    Fully transparent, so it never hides the depth of what is behind it."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    uv = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    last = max(1, len(colors) - 1)
    cr.elements[0].position, cr.elements[0].color = 0.0, kit.hex_rgb(colors[0])
    cr.elements[1].position, cr.elements[1].color = 1.0, kit.hex_rgb(colors[-1])
    for k, c in enumerate(colors[1:-1], start=1):
        cr.elements.new(k / last).color = kit.hex_rgb(c)
    nt.links.new(sep.outputs["X"], ramp.inputs[0])
    strength = nt.nodes.new("ShaderNodeValue")
    strength.outputs[0].default_value = 0.0
    m = mask(nt, sep)
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(m, mul.inputs[0])
    nt.links.new(strength.outputs[0], mul.inputs[1])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs[0], em.inputs["Color"])
    nt.links.new(mul.outputs[0], em.inputs["Strength"])
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    return mat, strength.outputs[0]


def _math(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for k, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[k].default_value = v
        else:
            nt.links.new(v, n.inputs[k])
    return n.outputs[0]


def ribbon_mask(nt, sep):
    """A curtain of light: brightest a little above its lower edge, fading upward, soft at both ends, in streaks."""
    v, u = sep.outputs["Y"], sep.outputs["X"]
    low = _math(nt, "MINIMUM", _math(nt, "MULTIPLY", v, 6.0), 1.0)
    fall = _math(nt, "POWER", _math(nt, "SUBTRACT", 1.0, v), 1.6)
    ends = _math(nt, "MINIMUM", _math(nt, "MULTIPLY", _math(nt, "MINIMUM", u, _math(nt, "SUBTRACT", 1.0, u)), 5.0), 1.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 2.0
    coord = nt.nodes.new("ShaderNodeTexCoord")
    stretch = nt.nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (22.0, 0.6, 1.0)
    nt.links.new(coord.outputs["UV"], stretch.inputs[0])
    nt.links.new(stretch.outputs[0], noise.inputs["Vector"])
    streak = _math(nt, "ADD", _math(nt, "MULTIPLY", noise.outputs["Fac"], 1.4), -0.15)
    return _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", low, fall), _math(nt, "MULTIPLY", ends, streak))


def ray_mask(nt, sep):
    """A ray of the dawn: strongest at its root behind the ridge, fading along its length and to both edges."""
    u, v = sep.outputs["X"], sep.outputs["Y"]
    along = _math(nt, "POWER", _math(nt, "SUBTRACT", 1.0, v), 2.2)
    across = _math(nt, "POWER", _math(nt, "SUBTRACT", 1.0, _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT",
                                                                                   _math(nt, "MULTIPLY", u, 2.0), 1.0))), 3.0)
    return _math(nt, "MULTIPLY", along, across)


class Film:
    def __init__(self, samples):
        rng = random.Random(4402)
        self.depth_composite = False
        self.sc = sc = bpy.context.scene
        lake.sky(sc, 3)
        self.ramp = next(n for n in sc.world.node_tree.nodes if n.type == "VALTORGB").color_ramp
        self.night = [(0.16, 0.12, 0.26, 1), (0.075, 0.06, 0.15, 1), (0.035, 0.033, 0.095, 1), (0.012, 0.014, 0.042, 1)]
        self.dawn = [(2.65, 1.13, 0.42, 1), (0.67, 0.21, 0.30, 1), (0.20, 0.105, 0.305, 1), (0.051, 0.042, 0.141, 1)]
        self.sky_bg = sc.world.node_tree.nodes["Background"].inputs["Strength"]
        self.cloud_shade = next((n.inputs[0] for n in sc.world.node_tree.nodes
                                 if getattr(n, "blend_type", "") == "MULTIPLY"), None)
        lake.terrain(1)
        lake.shoreline(rng)
        self.cam = kit.camera((0, -4.4, 1.1), (0, 0.7, 0.3), lens=32, fstop=3.2, focus=4.8)
        self.cam.data.dof.aperture_blades = 7               # soft heptagonal bokeh on the far lights
        self.cam.data.dof.aperture_ratio = 1.0
        self.dawn_light = kit.area((1.5, 6.4, 3.2), (0, 0.3, 0), "#FFD1AA", 40, 5.4, "Dawn reflected across the lake")
        self.dawn_light.data.shape = "DISK"
        self.sky_light = kit.area((-4, -0.5, 4), (0, 1, 0), "#A9B9FF", 150, 5.2, "Rain sky")
        self.rose_light = kit.area((3.2, 2.8, 2.8), (0, 0.5, 0), "#FF859A", 0, 3.5, "Rose reflected light")
        self.lav_light = kit.area((-3.7, 2.3, 2.5), (0, 0.5, 0), "#AA98FF", 0, 3.7, "Lavender reflected light")
        # a golden bloom of light over the water on the loudest moment of chorus 1 and on the climaxes
        self.bloom_light = kit.point((MID[0], MID[1], 0.7), "#FFCF86", 0, 0.6, "Golden bloom light")
        self.meet_light = kit.point((0.0, 0.05, 0.25), "#E9F7B0", 0, 0.12, "Light where the rings meet")
        for light in (self.bloom_light, self.meet_light):
            light.visible_glossy = False
        # deeper mist over the far water, so the dawn and the coloured light hang in the air
        self.mist = kit.mist_volume("Dawn mist", (22, 15, 1.3), (0, 11.5, 0.5), density=0.054,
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
        self.water_mat = water_mat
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
        # echo rings: each story ring sends two fainter rings after it, so the water keeps answering
        for name, c, t0, color in (("Apology echo", A, T_AP + 1.4, "#FFE3A8"), ("Apology echo", A, T_AP + 3.1, "#FFC860"),
                                   ("Inclusiveness echo", B, T_IN + 1.3, "#BDF2B5"),
                                   ("Inclusiveness echo", B, T_IN + 2.9, "#7FD88A"),
                                   ("Respect echo", R, T_RE + 1.3, "#C9D0FF"), ("Respect echo", R, T_RE + 3.0, "#97A5FA")):
            ob, power = ring_curve(name, color, 0.0045)
            self.rings.append(dict(c=c, t0=t0, grow=lambda age: 0.12 + 0.24 * age, ob=ob, power=power, fade=9.0,
                                   gain=0.55))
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
        for c, t0, color in ((A, T_HEARTS - 3.1, "#FF9DB6"), (B, T_HEARTS - 3.1, "#FFC070")):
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

        # rain: falls straight down; each drop catches a little light (cool by night, warm in first light)
        lit_rain = kit.principled("Rain catching the light", "#D4E6FF", rough=0.06, transmission=0.8,
                                  emit="#CFE0FF", emit_strength=0.16)
        self.rain_glow = lit_rain.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        self.rain_tint = lit_rain.node_tree.nodes["Principled BSDF"].inputs["Emission Color"]
        colors = [w.get("glow", w["color"]) for w in lake.EXPRESSIONS] + ["#FFD388"]
        glitter = [kit.emission("Glitter " + str(i), c, 4.2) for i, c in enumerate(colors)]
        self.rain = []
        for i in range(440):
            p = (rng.uniform(-5.2, 5.2), rng.uniform(-4.5, 9), rng.uniform(0, 3.6))
            coloured = i % 4 == 0
            ob = kit.uv_sphere("Falling rain", rng.uniform(0.004, 0.015), p,
                               glitter[i % len(glitter)] if coloured else lit_rain, seg=8, rings=5)
            self.rain.append((ob, p, rng.random(), rng.uniform(2.4, 3.6), coloured))

        # rain sparkle: a brief glint where a drop strikes the water, scattered across the lake in view
        sparkle = kit.emission("Rain striking the water", "#E3EDFF", 7.0)
        self.sparkle_power = sparkle.node_tree.nodes["Emission"].inputs["Strength"]
        self.sparkles = []
        for i in range(90):
            ob = kit.uv_sphere("Glint of a raindrop on the water", 0.0055, (0, 0, -5), sparkle, seg=6, rings=4)
            self.sparkles.append((ob, rng.uniform(0.55, 1.1), rng.random()))

        # motes of light in the air: each drifts slowly on its own heading, faster when the music swells
        self.motes = []
        warm = [kit.emission("Mote " + c, c, 5) for c in NINE]
        self.mote_power = [mat.node_tree.nodes["Emission"].inputs["Strength"] for mat in warm]
        for i in range(120):
            p = (rng.uniform(-6, 6), rng.uniform(-3.5, 8), rng.uniform(0.15, 2.8))
            ob = kit.uv_sphere("Drifting mote of light", rng.uniform(0.006, 0.014), p, warm[i % len(warm)], seg=8, rings=5)
            heading = rng.uniform(0, math.tau)
            self.motes.append((ob, p, rng.random(), (math.cos(heading), math.sin(heading))))

        # glints of coloured light riding the rings, each at its own pace and in its own direction
        self.glints = []
        self.glint_materials = gl = [kit.emission("Water glint " + str(i), hue, 9) for i, hue in enumerate(palette)]
        for i in range(200):
            ob = kit.uv_sphere("Facet of reflected light", rng.uniform(0.006, 0.014), (0, 0, 0), gl[i % 10], seg=6, rings=4)
            self.glints.append((ob, rng.random(), rng.random(), rng.choice((-1, 1)) * rng.uniform(0.05, 0.17)))

        # bursts of coloured spray when the rings meet, at the loudest moments and on "one"
        diamond = [(0, 0, 0.018), (0.015, 0, 0), (0, 0.011, 0), (-0.015, 0, 0), (0, -0.011, 0), (0, 0, -0.018)]
        dfaces = [(top, k, 1 + k % 4) for top in (0, 5) for k in range(1, 5)]
        self.spray = []
        for i in range(160):
            ob = kit.mesh_obj("Spray facet", diamond, dfaces, gl[i % 10])
            self.spray.append((ob, rng.uniform(0, math.tau), rng.uniform(0.4, 2.2), rng.random(), rng.random()))
        self.bursts = [((A[0] + B[0]) / 2 + 0.05, (A[1] + B[1]) / 2, T_MEET), (MID[0], MID[1], T_LOUD),
                       (0.0, 2.6, T_CLIMAX2), (HEART[0], HEART[1], T_HEARTS), (0.0, 1.6, T_ONE[0]),
                       (0.0, 1.6, T_ONE[1])]

        # shooting stars in the nine colours across the night sky (the titles, the night verses, chorus 1)
        self.stars = []
        star_times = (2.6, 6.2, 9.8, 15.6, 21.8, 47.4, 53.6, 79.6, 88.2, 95.0)
        for k, t0 in enumerate(star_times):
            mat = kit.emission("Shooting star " + str(k), NINE[(k * 4) % 9], 0.0)
            ob = kit.uv_sphere("Shooting star", 1.0, (0, 0, -50), mat, seg=10, rings=6)
            u0 = 0.15 + 0.7 * hash01(k, 1)
            v0 = 0.9 + 0.06 * hash01(k, 2)
            side = 1 if hash01(k, 3) > 0.5 else -1
            self.stars.append(dict(ob=ob, t0=t0, life=1.25 + 0.4 * hash01(k, 4), start=(u0, v0),
                                   step=(side * (0.16 + 0.1 * hash01(k, 5)), -0.03 - 0.03 * hash01(k, 6)),
                                   power=mat.node_tree.nodes["Emission"].inputs["Strength"]))

        # ribbons of first light in the nine colours across the dawn sky, mirrored in the lake
        self.ribbons = []
        nine_order = [NINE[i] for i in (0, 1, 2, 3, 4, 5, 6, 7)] + [NINE[0]]
        for k, (depth, base, height, phase) in enumerate(((36.0, 4.6, 4.0, 0.0), (43.0, 6.2, 4.6, 2.1),
                                                          (51.0, 8.0, 5.2, 4.0))):
            mat, power = veil_material(f"Ribbon of first light {k}", nine_order[k:] + nine_order[:k], ribbon_mask)
            n = 140
            xs = np.linspace(-42, 42, n)
            verts = [(x, depth, base) for x in xs] + [(x, depth, base + height) for x in xs]
            uvs = [(i / (n - 1), 0.0) for i in range(n)] + [(i / (n - 1), 1.0) for i in range(n)]
            faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
            ob = uv_mesh(f"Ribbon of first light {k}", verts, faces, uvs, mat)
            self.ribbons.append(dict(ob=ob, power=power, xs=xs, depth=depth, base=base, height=height, phase=phase,
                                     n=n, co=np.zeros(2 * n * 3, dtype=np.float32)))

        # rays of the dawn fanning up from behind the far ridge
        ray_mat, self.ray_power = veil_material("Rays of the dawn", ["#FFE2B8", "#FFC9A0", "#FFD9EC"], ray_mask)
        self.ray_origin = Vector((-14.0, 57.0, 0.8))
        self.ray_fan = [(-1.05 + 2.1 * k / 10 + 0.08 * math.sin(k * 2.7), 0.6 + 0.9 * hash01(k, 9),
                         0.65 + 0.7 * hash01(k, 11)) for k in range(11)]
        verts, uvs, faces = [], [], []
        for k in range(len(self.ray_fan)):
            verts += [(0, 0, 0)] * 4
            uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]
            faces.append((4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3))
        self.rays = uv_mesh("Rays of the dawn", verts, faces, uvs, ray_mat)
        self.ray_co = np.zeros(len(verts) * 3, dtype=np.float32)

        # the water hearts and the Earth inside them (Codex's v3 pieces)
        self.hearts = [water_heart(i) for i in range(2)]
        self.planet = v3.earth()

        # the words: every piece is fx.Line, one object per line so each line can come in turn
        self.parts = []
        self.spark_materials = {}
        for n, p in enumerate(PARTS):
            core, accent = INK[p["key"]]
            t_in, t_full, t_out, t_gone = p["t"]
            cam_mid, _, _, _, _ = cam_at(0.5 * (t_full + t_out))
            base = Vector(p["at"])
            yaw = math.atan2(cam_mid.x - base.x, -(cam_mid.y - base.y))
            tilt = math.degrees(math.atan2(cam_mid.z - base.z, math.hypot(cam_mid.x - base.x, cam_mid.y - base.y)))
            rot = Euler((math.radians(90 - 0.6 * tilt), 0, yaw))
            bodies = p["text"].split("\n")
            lines = []
            for k, body in enumerate(bodies):
                off = ((len(bodies) - 1) / 2 - k) * 1.22 * p["size"]
                loc = base + rot.to_matrix() @ Vector((0, off, 0))
                line = fx.Line(f"{p['key']} words {n}.{k}", body, kit.FONTS / p["font"], p["size"], tuple(loc),
                               core=core, accent=accent, strength=p["strength"], rot=tuple(rot),
                               spacing=p.get("spacing", 1.0))
                line.ob.data.extrude = 0.006
                lines.append(line)
            if p["key"] not in self.spark_materials:
                self.spark_materials[p["key"]] = kit.emission("Light forming " + p["key"], SPARK[p["key"]], 14)
            self.parts.append(dict(p=p, lines=lines, ob=lines[0].ob, base=base, phase=1.7 * n))
        bpy.context.view_layer.update()
        for part in self.parts:
            part["bounds"] = []
            for line in part["lines"]:
                box = [Vector(c) for c in line.ob.bound_box]
                lo = Vector((min(c.x for c in box), min(c.y for c in box), 0))
                hi = Vector((max(c.x for c in box), max(c.y for c in box), 0))
                if (hi - lo).length < 1e-4:                     # bounds not ready: estimate from the text itself
                    w = 0.48 * part["p"]["size"] * len(line.ob.data.body) * part["p"].get("spacing", 1.0)
                    h = 1.2 * part["p"]["size"]
                    lo, hi = Vector((-w / 2, -h / 2, 0)), Vector((w / 2, h / 2, 0))
                part["bounds"].append((lo, hi))
        # small lights where the letters form
        self.sparks = []
        for i in range(48):
            ob = kit.uv_sphere("Light where a word forms", 0.0042, (0, 0, -5), next(iter(self.spark_materials.values())),
                               seg=6, rings=4)
            self.sparks.append((ob, rng.random(), rng.random()))

        self.learned_effects(rng)

    # ----------------------------------------------------------------------------------------------- learned effects
    def learned_effects(self, rng):
        """The effects of the study (concert bible section 4) and Song 4's own (section 8), from engine/blender/fx.py."""
        bpy.context.view_layer.update()
        flame = self.flame.matrix_world.translation.copy()
        nine_glow = ["#FF4B5A", "#FFAF4C", "#FFCD01", "#28BB4A", "#3DB4FF", "#637AFF", "#A768FF", "#FF56AA", "#5C78D6"]

        # S1, S2: sparkle in three sizes over the lake, its level following the arc
        self.sparkle, self.sparkle_update = fx.sparkle_tiers(
            "Sparkle over the lake", (-4.5, -1.6, 0.06), (4.5, 8.5, 2.9), nine_glow + ["#FFE2B0", "#FFF4E4"],
            far=70, fine=560, seed=404, strength=5.0)
        self.sparkle_home = self.sparkle.p.copy()
        g = np.random.default_rng(405)
        self.sparkle_bob = (g.uniform(0.01, 0.05, (self.sparkle.n, 3)), g.uniform(0, math.tau, (self.sparkle.n, 3)),
                            g.uniform(0.08, 0.3, (self.sparkle.n, 3)))

        # S2: sharp eight-armed glints on three chosen lights only: the candle, where the rings meet, the Earth's rim
        self.glint_points = np.array([tuple(flame + Vector((0, 0, 0.035))), (MEET[0], MEET[1], 0.035), (0, 0, -5)])
        self.chosen = fx.Stars("Star glints on chosen lights", self.glint_points, [0.05, 0.045, 0.075],
                               [fx.rgb("#FFD9A0"), fx.rgb("#FFF1C0"), fx.rgb("#CFEBFF")], self.cam, eight=True,
                               strength=10.0)

        # L1: a comet carrying each kind word from giver to receiver; each head carries a little real light
        def bezier(p0, p1, p2, t0, t1, power=1.0):
            p0, p1, p2 = Vector(p0), Vector(p1), Vector(p2)

            def path(t):
                u = min(1.0, max(0.0, (t - t0) / (t1 - t0)))
                u = 0.45 * u * u * (3 - 2 * u) + 0.55 * u ** power
                q = p0.lerp(p1, u).lerp(p1.lerp(p2, u), u)
                return (q.x, q.y, q.z)
            return path
        self.comets = []
        for key, colour, p0, p1, p2, t0, t1, power in (
                ("Apology", "#FFD27A", tuple(flame), (-1.2, 0.0, 1.35), (A[0], A[1], 0.01), T_AP - 2.06, T_AP, 1.6),
                ("Inclusiveness", "#9BE89A", (2.7, 5.6, 2.7), (1.6, 2.0, 2.1), (B[0], B[1], 0.01), T_IN - 1.82, T_IN, 1.5),
                ("Respect", "#B3BDFF", (-1.6, 9.5, 2.5), (0.1, 6.6, 1.7), (R[0], R[1], 0.01), T_RE - 2.38, T_RE, 1.5),
                ("Concession", "#9FD8FF", (HEART[0], HEART[1], 0.05), (0.45, 1.25, 1.45), (0.0, 2.3, 1.18),
                 184.6 - 2.0, 184.6, 1.0)):
            comet = fx.Comet(f"Comet carrying {key}", bezier(p0, p1, p2, t0, t1, power), colour, head=0.022,
                             tail=56, seconds=1.0, strength=14.0, seed=len(self.comets) + 3)
            lamp = kit.point(p0, colour, 0, 0.04, f"Light of the comet carrying {key}")
            self.comets.append((comet, lamp, t0, t1))

        # the climaxes' burst: nine comets in the nine colours fan out and up from the light on each big hit, then fall
        # (not at 3:06.1, where CONCESSION is landing and is the hit itself)
        centres = {T_LOUD: (MID[0], MID[1], 0.35), 163.0: (0.0, 3.0, 0.4),
                   T_ONE[0]: (0.0, 1.0, 0.95), T_ONE[1]: (0.0, 1.0, 0.95)}
        order = sorted(centres)

        def burst(k):
            def path(t):
                c = max((x for x in order if x - 1.5 <= t), default=order[0])
                o = Vector(centres[c])
                if t < c:
                    return tuple(o)
                u = min(1.0, (t - c) / 1.9)
                a = math.tau * k / 9 + 0.7 * order.index(c)
                out = (1 - (1 - u) ** 2.2) * (1.5 + 0.35 * ((k * 7) % 3))
                lift = (1.1 + 0.25 * (k % 3)) * math.sin(math.pi * 0.85 * u)
                q = o + Vector((math.cos(a) * out, math.sin(a) * out * 0.75, lift))
                return (q.x, q.y, q.z)
            return path
        self.burst_times = order
        self.bursts_fx = [fx.Comet(f"Climax burst {k}", burst(k), nine_glow[k], head=0.024, tail=48, seconds=0.9,
                                   strength=16.0, seed=40 + k) for k in range(9)]

        # L2: call and answer. Floating lights on the lake; the three nearest to where the rings meet answer first,
        # then the three nearest each of those, a beat later, until the warmth has spread across the water.
        g = np.random.default_rng(6460)
        pts = []
        while len(pts) < 42:
            q = np.array([g.uniform(-3.1, 3.1), g.uniform(-0.9, 6.2), 0.022])
            if math.dist(q[:2], CANDLE) < 0.4 or math.dist(q[:2], MEET) < 0.25:
                continue
            if all(np.linalg.norm(q[:2] - o[:2]) > 0.42 for o in pts):
                pts.append(q)
        pts = np.array(pts)
        beat_s = 60.0 / PLAN["song"]["bpm"]
        when, parent = {}, {}
        first = fx.nearest(pts, (MEET[0], MEET[1], 0.022), 3)
        for j, t0 in zip(first, fx.stagger(3, T_MEET + 0.12, 0.26)):
            when[j], parent[j] = t0, None
        queue = list(first)
        while queue:
            i = queue.pop(0)
            for k, j in enumerate(fx.nearest(pts, pts[i], 4)[1:]):
                if j not in when:
                    when[j], parent[j] = when[i] + beat_s + 0.16 * k, i
                    queue.append(j)
        for j in range(len(pts)):                               # any light left over answers its nearest lit one
            if j not in when:
                i = min(when, key=lambda q: np.linalg.norm(pts[q] - pts[j]))
                when[j], parent[j] = when[i] + beat_s, i
        self.answer_first = first[0]
        self.answer_times = np.array([when[j] for j in range(len(pts))])
        self.answer = fx.Lights("Floating lights answering", pts, 0.012, strength=8.0, round=True)
        self.answer_cols = np.array([fx.rgb(nine_glow[j % 9]) * 0.5 + fx.rgb("#FFD9A0") * 0.5 for j in range(len(pts))])
        self.answer.colour(self.answer_cols, np.zeros(len(pts)))
        self.answer_arcs = []
        for j in range(len(pts)):
            a = (MEET[0], MEET[1], 0.022) if parent[j] is None else tuple(pts[parent[j]])
            b = tuple(pts[j])
            ob, grow = fx.arc(f"Answer {j}", a, b, 0.025 + 0.03 * math.dist(a, b), "#FFDDA8", width=0.0018, strength=5.0)
            power = ob.data.materials[0].node_tree.nodes["Emission"].inputs["Strength"]
            self.answer_arcs.append((ob, grow, power, when[j]))
            grow(0.0)

        # L3, G3: warm water spreading from where the rings meet, and staying (Song 4, bible section 8)
        sweep = fx.add_sweep(self.water_mat, (MEET[0], MEET[1], 0.0), "#43303F", soft=0.7)
        nt = self.water_mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        glow = nt.nodes.new("ShaderNodeMath")
        glow.operation = "MULTIPLY"
        nt.links.new(sweep["amount"].node.outputs[0], glow.inputs[0])
        glow.inputs[1].default_value = 0.0
        bsdf.inputs["Emission Color"].default_value = (*fx.rgb("#FFB26B"), 1)
        nt.links.new(glow.outputs[0], bsdf.inputs["Emission Strength"])
        self.warm_front, self.warm_amount, self.warm_glow = sweep["front"], sweep["amount"], glow.inputs[1]

        # C3: drops of light in the nine colours set round the water hearts; the camera's arc sweeps the near ones past
        self.drops, self.drop_spins = [], []
        for k, colour in enumerate(nine_glow):
            mat = kit.principled(f"Drop of light {k}", colour, rough=0.06, transmission=0.55, emit=colour,
                                 emit_strength=2.4)
            src = kit.uv_sphere(f"Drop of light {k}", 0.034, (0, 0, 0), mat, seg=14, rings=9)
            copies, spin = fx.ring_of(src, 4, 1.95, seed=11 + k, height=0.28, size=(0.7, 1.5))
            src.hide_render = True
            turn = math.radians(10 * k)
            for ob in copies:
                x, y, z = ob.location
                home = Vector((HEART[0] + x * math.cos(turn) - y * math.sin(turn),
                               HEART[1] + x * math.sin(turn) + y * math.cos(turn), 0.55 + z))
                self.drops.append((ob, home, ob.scale.x, (k * 4 + len(self.drops)) * 0.61))
            self.drop_spins.append(spin)

        # C4: one reveal behind a passing object: two reed blades cross the lens on the downbeat of 2:07.68
        self.reeds = [fx.leaf(f"Reed blade {i}", length=0.95, width=0.165, colour="#1A241E") for i in range(2)]
        for reed in self.reeds:
            reed.hide_render = True

        # S3, S5: glitter gathers into a heart round the Earth at the last climax, after the hearts and the Earth are seen
        shape = fx.paper_heart("Heart of gathered light", size=0.86, fold=0.14)
        shape.location = (0.0, 1.22, 1.12)       # its point just above the water, the Earth held inside
        bpy.context.view_layer.update()
        self.light_heart = fx.LightFigure("Heart of gathered light", shape, "glitter", self.cam, count=3600, size=0.0085,
                                          strength=12.0)
        self.light_heart.edge, self.light_heart.inner = fx.rgb("#FFC98A"), fx.rgb("#FF9DB6")   # the emblem's gold and rose
        self.light_heart_power = self.light_heart.lights.ob.data.materials[0].node_tree.nodes["Emission"].inputs["Strength"]

        # a burst of light on the last chorus's big hits (the bible's climax: bloom and a wave of glow)
        self.last_bloom = kit.point((HEART[0], HEART[1] + 0.4, 1.25), "#FFD9A0", 0, 0.8, "Last chorus bloom")
        self.last_bloom.visible_glossy = False

    # ----------------------------------------------------------------------------------------------- per frame
    def motion_blur(self):
        movers = [self.flame]
        for group in (self.rain, self.spray, self.beads, self.glints, self.motes, self.sparks):
            movers.extend(entry[0] for entry in group)
        movers.extend(s["ob"] for s in self.stars)
        movers.extend(d[0] for d in self.drops)
        movers.extend(self.reeds)
        return Shutter(self.sc, FPS, movers)

    def instance_particles(self):
        sys.path.insert(0, str(HERE.parent))
        from particles import Field

        return Field("Lake spray in first light", count=3400,
                     bounds=((-3.5, 0.05, 0.08), (3.5, 5.5, 1.7)),
                     sizes=(0.0016, 0.008), speed=(0.08, 0.35),
                     kinds=("glitter", "heart"), seed=44, emission=1.8)

    def update_particles(self, t, field):
        reading = max((ss(p["p"]["t"][0] - 0.5, p["p"]["t"][0], t) * (1 - ss(p["p"]["t"][3] - 0.5, p["p"]["t"][3] + 0.4, t))
                       for p in self.parts), default=0.0)
        chorus, second, final = surge_amount(t)
        amount = (0.30 + 0.53 * dawn_amount(t) + 0.25 * max(chorus, second, final)) * (1 - 0.9 * reading)
        field.set_amount(min(1.0, amount))

    def select_emitters(self):
        passes.emitter(self.flame.data.materials[0], hero=True)
        for material in self.glint_materials:
            passes.emitter(material)
        for material in self.spark_materials.values():
            passes.emitter(material)
        for ob in [c[0].lights.ob for c in self.comets] + [b.lights.ob for b in self.bursts_fx] + [self.chosen.ob, self.answer.ob]:
            passes.emitter(ob.data.materials[0])
        # the heart's strength is animated in effects(): keep the socket that now drives it
        self.light_heart_power = passes.emitter(self.light_heart.lights.ob.data.materials[0])

    def frame(self, t):
        L = loud(t)
        bt = beat(t)
        rain = rain_amount(t)
        dawn = dawn_amount(t)
        fade = 1.0 if self.depth_composite else 1 - ss(TCL + 0.4, FADE_END, t)

        # camera
        pos, tgt, lens, fstop, roll = cam_at(t)
        cam = self.cam
        cam.location = pos
        q = (tgt - pos).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(roll))
        cam.rotation_euler = q.to_euler()
        cam.data.lens = lens
        cam.data.dof.aperture_fstop = fstop
        cam.data.dof.focus_distance = focus_at(t, pos, tgt)
        bpy.context.view_layer.update()                     # the effects below read the camera's place
        opening = 1 if self.depth_composite else ss(12.0, 14.0, t)
        self.sc.view_settings.exposure = math.log2(max(1e-4, fade * opening))

        # sky, moon and light: night rain to dawn, brighter on each climax
        for e, n, d in zip(self.ramp.elements, self.night, self.dawn):
            e.color = tuple(n[k] + (d[k] - n[k]) * dawn for k in range(4))
        chorus, second, final = surge_amount(t)
        surge = 0.4 * chorus + 0.36 * second + 0.5 * final
        E = energy(t)
        hit = hits(t)
        self.sky_bg.default_value = 0.5 + 0.34 * E + 0.25 * dawn + 0.42 * surge + 0.22 * hit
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
        self.dawn_light.data.energy = 14 + 230 * dawn + 25 * bt * E + 70 * E + 170 * surge + 120 * hit + 520 * pastel
        self.sky_light.data.energy = (55 + 125 * E) * (1 - 0.5 * dawn) + 480 * pastel
        self.last_bloom.data.energy = (90 * final + 220 * pulse(t, T_LOUD) + 300 * max(pulse(t, 186.14), pulse(t, T_ONE[0]), pulse(t, T_ONE[1]))) \
            * (1 - pastel)
        self.rose_light.data.energy = 95 * ss(150, 182, t) + 40 * second
        self.lav_light.data.energy = 117 * ss(150, 182, t) + 40 * second
        bloom = ss(T_LOUD - 0.4, T_LOUD + 0.9, t) * (1 - ss(T_LOUD + 5, T_LOUD + 15, t))
        self.bloom_light.location = (MID[0], MID[1], 0.5 + 0.5 * bloom)
        self.bloom_light.data.energy = 560 * bloom + 60 * bt * bloom + (110 * second + 600 * pulse(t, 163.0)) * (1 - pastel)
        meet = ss(T_MEET - 0.3, T_MEET + 0.5, t) * (1 - ss(T_MEET + 2.0, T_MEET + 9.0, t))
        fast_answer = ss(T_MEET, T_MEET + 0.16, t) * (1 - ss(T_MEET + 0.7, T_MEET + 3.3, t))
        self.meet_light.data.energy = 26 * meet + 21 * fast_answer
        self.mist_density.default_value = (0.05 - 0.026 * ss(80, 130, t)) * (1 - 0.6 * pastel)
        self.candle_light.data.energy = 9.5 + math.sin(t * 9) * 0.8 + bt * 0.5
        self.flame.scale.x = 1 + 0.05 * math.sin(t * 8)
        for power in self.mote_power:
            power.default_value = 2 + 4 * E + 4.5 * surge
        self.rain_glow.default_value = 0.16 + 0.5 * ss(150, 158, t)
        warm = ss(150, 160, t)
        self.rain_tint.default_value = (0.81 + 0.19 * warm, 0.88 - 0.04 * warm, 1.0 - 0.3 * warm, 1)

        # shooting stars, placed in the upper sky of the picture as it is now; behind the mountains they are hidden
        for s in self.stars:
            age = (t - s["t0"]) / s["life"]
            ob = s["ob"]
            if not 0 <= age < 1:
                ob.hide_render = True
                s["power"].default_value = 0.0
                continue
            u = s["start"][0] + s["step"][0] * age
            v = s["start"][1] + s["step"][1] * age
            head = kit.camera_plane(self.sc, cam, (u, v), 58.0)
            ahead = kit.camera_plane(self.sc, cam, (u + s["step"][0] * 0.05, v + s["step"][1] * 0.05), 58.0)
            ob.hide_render = head.z < 3.0
            d = (ahead - head).normalized()
            ob.location = head
            ob.rotation_euler = d.to_track_quat("X", "Z").to_euler()
            glow = math.sin(math.pi * age) ** 0.7
            ob.scale = (0.9 + 2.6 * glow, 0.055, 0.055)
            s["power"].default_value = 26.0 * glow * (1 - 0.8 * dawn)

        # ribbons of first light: each curtain sways on its own slow wave
        rib = ribbons_amount(t)
        for r in self.ribbons:
            r["ob"].hide_render = rib < 0.003
            r["power"].default_value = 2.1 * rib * (1 + 0.25 * L + 0.2 * bt)
            if r["ob"].hide_render:
                continue
            xs, n, ph = r["xs"], r["n"], r["phase"]
            yy = r["depth"] + 2.6 * np.sin(0.075 * xs + ph + 0.06 * t) + 1.2 * np.sin(0.19 * xs - 0.045 * t + 2 * ph)
            lift = 0.9 * np.sin(0.05 * xs - 0.05 * t + ph)
            co = r["co"].reshape(2, n, 3)
            co[:, :, 0] = xs
            co[:, :, 1] = yy
            co[0, :, 2] = r["base"] + lift
            co[1, :, 2] = r["base"] + lift + r["height"] * (1 + 0.12 * np.sin(0.11 * xs + 0.07 * t + ph))
            r["ob"].data.vertices.foreach_set("co", r["co"])
            r["ob"].data.update()

        # rays of the dawn: a fan behind the ridge, turned toward the camera
        ray = rays_amount(t)
        self.rays.hide_render = ray < 0.003
        self.ray_power.default_value = 1.25 * ray * (1 + 0.2 * L)
        if not self.rays.hide_render:
            o = self.ray_origin
            view = (pos - o).normalized()
            up = (Vector((0, 0, 1)) - view * view.z).normalized()
            side = view.cross(up)
            co = self.ray_co.reshape(-1, 4, 3)
            for k, (ang, width, length) in enumerate(self.ray_fan):
                a = ang + 0.04 * math.sin(t * 0.13 + k * 1.9)
                d = up * math.cos(a) + side * math.sin(a)
                w = view.cross(d).normalized()
                L_k = 34.0 * length
                w0, w1 = 1.0 * width, 10.0 * width
                co[k, 0] = o - w * w0
                co[k, 1] = o + w * w0
                co[k, 2] = o + d * L_k + w * w1
                co[k, 3] = o + d * L_k - w * w1
            self.rays.data.vertices.foreach_set("co", self.ray_co)
            self.rays.data.update()

        # Isolated review shot: quiet water before contact, then a physically lit,
        # cream-gold answer. Fade back to the existing authored film outside the shot.
        cue_gate = ss(61.7, 63.9, t) * (1 - ss(69.2, 72.0, t))
        cue_answer = ss(T_MEET, T_MEET + 0.32, t) * (1 - ss(67.8, 70.5, t))
        self.water_mat.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = 0.094 + 0.025 * cue_answer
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
            ob.location = (ring["c"][0], ring["c"][1], 0.012 + 0.006 * cue_gate)
            ob.scale = (rad, rad, 1)
            if self.depth_composite:
                on *= 1 - ss(*RINGS_REST, t)
                ob.hide_render = on < 0.003
                if ob.hide_render:
                    continue
            gain = ring.get("gain", 1.0)
            if ring["c"] == A and ring["t0"] == T_AP:            # L2, the call: the golden ring brightens and waits
                gain *= 1 + 1.4 * pulse(t, T_IN + 2.2, rise=0.8, hold=1.0, fall=2.0)
            ring["power"].default_value = gain * on * (1.6 + 1.5 * bt * E + 1.6 * E + 1.2 * surge)
            dist = np.hypot(x - ring["c"][0], y - ring["c"][1]) - rad
            # Keep the crests in the water rather than tearing through the luminous
            # ring geometry; a lower, broader wave gives the reflection room to read.
            height = 0.018 * (1 - 0.70 * cue_gate)
            cycles_per_metre = 43 - 11 * cue_gate
            z = z + height * gain * on * np.cos(dist * cycles_per_metre) * np.exp(-(dist / 0.21) ** 2)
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
            ob.scale = (0.45, 0.45, 5.0) if not coloured else (0.8, 0.8, 1.8)

        # rain sparkle on the water, in front of the camera: each glint flashes once and moves on
        fwd = Vector((tgt.x - pos.x, tgt.y - pos.y, 0))
        fwd = fwd.normalized() if fwd.length > 1e-4 else Vector((0, 1, 0))
        right = Vector((fwd.y, -fwd.x, 0))
        self.sparkle_power.default_value = 7.0 + 5.0 * dawn
        for i, (ob, period, ph) in enumerate(self.sparkles):
            cycle = math.floor(t / period + ph)
            age = (t / period + ph) - cycle
            on = rain > hash01(i, cycle, 3) * 1.05
            k = math.sin(math.pi * min(1.0, age / 0.16)) if age < 0.16 else 0.0
            ob.hide_render = not on or k < 0.05
            if ob.hide_render:
                continue
            ahead = 1.0 + 5.5 * hash01(i, cycle, 1) ** 0.8
            across = (hash01(i, cycle, 2) - 0.5) * (0.5 + 0.8 * ahead)
            p = Vector((pos.x, pos.y, 0)) + fwd * ahead + right * across
            ob.location = (p.x, p.y, 0.006)
            ob.scale = (1.4 * k, 1.4 * k, 0.5 * k)

        # motes drift smoothly, each on its own heading, faster with the music
        i = int(np.clip(np.searchsorted(DRIFT_TIMES, t) - 1, 0, len(DRIFT_TIMES) - 2))
        span = DRIFT_TIMES[i + 1] - DRIFT_TIMES[i]
        dt = np.clip(t - DRIFT_TIMES[i], 0.0, span)
        acceleration = (DRIFT_SPEED[i + 1] - DRIFT_SPEED[i]) / span
        drift = DRIFT[i] + dt * (DRIFT_SPEED[i] + 0.5 * acceleration * dt)
        motes_on = 0.35 + 0.65 * ss(60, 90, t)
        mote_size = 1.0 + 0.8 * ss(98, 106, t) * (1 - ss(126, 134, t)) + 0.35 * max(second, final)
        for ob, (px, py, pz), ph, (hx, hy) in self.motes:
            go = drift * (0.8 + 0.4 * ph)
            xx = (px + 6 + go * hx + 0.06 * math.sin(t * 0.31 + ph * 7)) % 12 - 6
            yy = (py + 3.5 + go * hy + 0.06 * math.sin(t * 0.27 + ph * 11)) % 11.5 - 3.5
            ob.location = (xx, yy, pz + 0.05 * math.sin(t * 0.45 + ph * 9))
            ob.scale = (mote_size,) * 3
            ob.hide_render = ph > motes_on

        # glints ride the active rings, each at its own pace and in its own direction
        active = [r for r in self.rings if not r["ob"].hide_render]
        for n, (ob, ph, tw, spin) in enumerate(self.glints):
            if not active or n >= 18 * len(active):
                ob.hide_render = True
                continue
            ring = active[n % len(active)]
            rad = ring["ob"].scale.x
            a = ph * math.tau + spin * t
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

        self.effects(t, E, pos)
        self.words(t, bt)
        self.clear_view(t)

    def effects(self, t, E, pos):
        cue_gate = ss(61.7, 63.9, t) * (1 - ss(69.2, 72.0, t))
        cue_answer = ss(T_MEET, T_MEET + 0.32, t) * (1 - ss(67.8, 70.5, t))
        """The learned effects, posed from the song clock (every render part agrees)."""
        cam = self.cam
        hit = hits(t)
        ending = 1 - ss(TCL - 1.0, TCL + 3.0, t)

        # S1: sparkle in three sizes, near nothing in the lows and full at the climaxes; each grain bobs on its own
        level = (0.05 + 1.05 * E ** 2.4 + 0.55 * hit) * (0.4 + 0.6 * ending)
        self.sparkle_update(t, level)
        amp, phase, rate = self.sparkle_bob
        at = self.sparkle_home + amp * np.sin(rate * t + phase)
        near = np.linalg.norm(at - np.array(pos), axis=1) < 0.5   # nothing near the lens
        at[near, 2] = -10.0
        self.sparkle.place(at)

        # L1: the comets, each carrying its word from giver to receiver
        for comet, lamp, t0, t1 in self.comets:
            gain = ss(t0 - 0.05, t0 + 0.3, t) * (1 - ss(t1, t1 + 0.5, t))
            head = comet.frame(t, gain=gain, widen=1.0 + 1.5 * ss(t1 - 0.6, t1, t))
            lamp.location = head
            lamp.data.energy = 5.0 * gain

        # the climaxes' burst
        c = max((x for x in self.burst_times if x - 1.5 <= t), default=None)
        g = 0.0 if c is None else ss(c - 0.05, c + 0.12, t) * (1 - ss(c + 1.3, c + 2.1, t)) * (1 - ss(*PASTEL, t))
        for comet in self.bursts_fx:
            comet.frame(t, gain=g, widen=1.6)

        # L2: call and answer between the floating lights, spreading on the beat; the first one stays brightest
        lit = np.clip((t - self.answer_times + 0.05) / 0.3, 0, 1)
        lit = lit * lit * (3 - 2 * lit)
        flash = np.where(t >= self.answer_times, np.exp(-np.maximum(0.0, t - self.answer_times) * 1.4), 0.0)
        reading = max((ss(pt["p"]["t"][0] - 0.5, pt["p"]["t"][0], t) * (1 - ss(pt["p"]["t"][3], pt["p"]["t"][3] + 0.5, t))
                       for pt in self.parts), default=0.0)
        spot = np.array(fx.spotlight(len(lit), self.answer_first, 0.55 * reading, dim=0.4))
        gain = lit * (0.35 + 0.55 * E + 0.9 * hit + 1.3 * flash) * spot * ending
        self.answer.colour(self.answer_cols, gain)
        self.answer.ob.hide_render = float(gain.max()) < 1e-3
        for ob, grow, power, tj in self.answer_arcs:
            grow(ss(tj - 0.7, tj, t))
            fade = math.exp(-max(0.0, t - tj) / 0.8) if t < tj + 4.0 else 0.0
            power.default_value = 5.0 * fade
            ob.hide_render = ob.hide_render or fade < 0.01

        # L3, G3: warm water spreading from where the rings met, and staying; it widens with each chorus
        age = t - T_MEET
        front = 0.0 if age < 0 else 0.05 + 2.3 * (1 - math.exp(-age / 6.0)) + 5.5 * ss(78.0, 96.0, t) + 9.0 * ss(150.0, 172.0, t)
        self.warm_front.default_value = front * (1 + 0.35 * cue_gate)
        self.warm_amount.default_value = 0.6 * (1 - 0.6 * ss(*PASTEL, t)) if self.depth_composite else 0.6
        self.warm_glow.default_value = (0.014 + 0.014 * E + 0.03 * hit) * (1 - 0.6 * ss(150.0, 170.0, t)) \
            * ss(T_MEET, T_MEET + 1.0, t) * ending * (1 + 0.55 * cue_answer)

        # S2: glints on three chosen lights only
        earth = self.planet[0]
        right = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
        up = cam.matrix_world.to_3x3() @ Vector((0, 1, 0))
        r = 0.41 * earth.scale.x
        self.glint_points[2] = tuple(earth.location + right * r * 0.72 + up * r * 0.69)
        self.chosen.face(cam, self.glint_points)
        orb = ss(T_EARTH, T_EARTH + 2.2, t)
        self.chosen.gain(np.array([
            (0.45 + 0.35 * (1 - E)) * (1 - ss(100.0, 106.0, t)),
            ss(T_MEET - 0.2, T_MEET + 0.4, t) * (0.45 + 0.4 * E + 0.7 * hit) * (1 - ss(98.0, 104.0, t)
                                                                             + ss(150.0, 156.0, t)) * ending,
            orb * (0.5 + 0.5 * E + 0.6 * hit) * ending]))

        # C3: drops of light round the water hearts, rising out of the water; the ring turns slowly
        vis = ss(179.0, 181.5, t) * (1 - ss(196.5, 199.5, t))
        for spin in self.drop_spins:
            spin(t)
        turn = 0.035 * (t - 180.0)
        c, s_ = math.cos(turn), math.sin(turn)
        for ob, home, size, ph in self.drops:
            ob.hide_render = vis < 0.01
            if ob.hide_render:
                continue
            x, y = home.x - HEART[0], home.y - HEART[1]
            ob.location = (HEART[0] + x * c - y * s_, HEART[1] + x * s_ + y * c,
                           home.z - 0.75 * (1 - vis) + 0.04 * math.sin(0.9 * t + ph))
            ob.scale = (size * max(0.05, vis),) * 3

        # C4: the reed blades cross the lens; the cut to the far water happens behind them
        u = (t - (CUTS[0] - 0.8)) / 1.6
        for i, reed in enumerate(self.reeds):
            reed.hide_render = not 0.0 <= u <= 1.0
            if reed.hide_render:
                continue
            x = 1.9 - 3.8 * u + (0.36 if i else -0.06)
            frame = cam.data.view_frame(scene=self.sc)
            depth = -frame[0].z
            d = 0.3 + 0.07 * i
            local = Vector((x * abs(frame[0].x) * d / depth, (0.15 - 0.3 * i) * abs(frame[0].y) * d / depth, -d))
            reed.location = cam.matrix_world @ local
            reed.rotation_euler = (cam.matrix_world.to_quaternion() @ Euler((0.2, 0.0, 0.12 - 0.22 * i)).to_quaternion()).to_euler()

        # S3, S5: the heart of gathered light round the Earth; it flares on the second "one" and gives way to the emblem
        form = min(ss(199.0, 202.6, t), 1 - ss(207.0, 210.0, t))
        heart = self.light_heart
        heart.lights.ob.hide_render = form < 0.002
        if heart.anchors is not None:
            heart.anchors.ob.hide_render = form < 0.002
        if form >= 0.002:
            heart.frame(t, cam, form)
            self.light_heart_power.default_value = 12.0 * (1 + 0.8 * pulse(t, T_ONE[1]) + 0.4 * pulse(t, T_ONE[0]))

    def words(self, t, bt):
        """Every piece is fx.Line: each expression its own entrance, each line in turn, the first line leaving first."""
        forming = []
        for part in self.parts:
            p = part["p"]
            t_in, t_full, t_out, t_gone = p["t"]
            for k, line in enumerate(part["lines"]):
                line.ob.location = line.home.copy()
                line.sock["power"].default_value = line.strength
                t0 = t_in + k * p["gap"]
                if p["enter"] == "write":
                    line.write(t, t0, p["seconds"])
                elif p["enter"] == "rise":
                    line.rise(t, t0, p["seconds"], lift=0.7)
                else:
                    line.drop(t, t0, p["seconds"], lift=1.6)
                line.leave(t, t_out + 0.3 * k, t_gone - t_out)
                if line.ob.hide_render:
                    continue
                line.ob.location.z += 0.005 * math.sin(t * 0.7 + part["phase"])     # the words breathe with the water
                f = ss(t0, t0 + p["seconds"], t)
                if 0.02 < f < 0.98:
                    forming.append((part, k, line, f))
        # small lights where the letters are forming
        n = 0
        for part, k, line, f in forming:
            p, ob = part["p"], line.ob
            mat = self.spark_materials[p["key"]]
            lo, hi = part["bounds"][k]
            m = Matrix.Translation(ob.location) @ ob.rotation_euler.to_matrix().to_4x4()
            for j in range(12):
                if n >= len(self.sparks):
                    break
                sob, ph, tw = self.sparks[n]
                n += 1
                if p["enter"] == "write":                     # on the writing edge
                    u = f - 0.035 * ((j * 0.37 + ph) % 1.0) + 0.012 * math.sin(t * 5 + j)
                    v = (tw + 0.37 * j + 0.11 * math.sin(t * 2.3 + j)) % 1.0
                elif p["enter"] == "rise":                    # along the foot of the rising line
                    u = (ph + 0.618 * j + 0.05 * t) % 1.0
                    v = 0.05 + 0.25 * f * ((tw + 0.3 * j) % 1.0)
                else:                                         # thrown out from the middle where it lands
                    u = 0.5 + (0.5 if j % 2 else -0.5) * f * ((ph + 0.21 * j) % 1.0)
                    v = 0.1 + 0.3 * ((tw + 0.37 * j) % 1.0)
                local = Vector((lo.x + (hi.x - lo.x) * u, lo.y + (hi.y - lo.y) * v, 0.012))
                sob.location = m @ local
                twinkle = 0.55 + 0.45 * math.sin(t * (7 + 5 * tw) + ph * 30)
                sob.scale = (twinkle * (0.8 + 0.6 * tw),) * 3
                sob.hide_render = False
                if sob.data.materials[0] is not mat:
                    sob.data.materials[0] = mat
        for sob, _, _ in self.sparks[n:]:
            sob.hide_render = True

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
        reading = [line.ob.location.copy() for part in self.parts for line in part["lines"] if not line.ob.hide_render]
        movers = [m[0] for m in self.rain] + [m[0] for m in self.motes] + [s[0] for s in self.spray] \
            + [d[0] for d in self.drops]
        for ob in movers:
            if ob.hide_render:
                continue
            d = ob.location - cam
            if d.length < 0.6:
                ob.hide_render = True
                continue
            for target in reading:
                tv = target - cam
                if d.length < tv.length and d.normalized().dot(tv.normalized()) > 0.93:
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
    cy.transparent_max_bounces = 12                       # rays, ribbons and lettering are see-through surfaces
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
