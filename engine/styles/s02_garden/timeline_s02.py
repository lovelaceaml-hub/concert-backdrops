"""Song 02, The Rose, "The Moonlit Rose Garden": the film's timeline, shared by the Blender film (film_s02.py) and
the 2D bookend pass (overlay_s02.py). Plain Python (it runs inside Blender's Python too).

Times come from the concert recording's music sync (engine/styles/s02_rich/react_s02.json, numbers only, no
lyrics): sections, beats, downbeats, loudness and the moments the song turns.
"""
import bisect
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SYNC = json.load(open(os.path.join(ROOT, "engine", "styles", "s02_rich", "react_s02.json")))

FPS = 60                     # the delivered film
RFPS = 30                    # the 3D frames (the film is interpolated to 60; see the workflow)
MUSIC = 212.244
HOLD = 15.0
TOTAL = 227.25
NFRAMES = int(round(TOTAL * FPS))
NRFRAMES = int(round(TOTAL * RFPS))
RECORDING = "The Rose.m4a"

BEATS = SYNC["beats"]
DOWNS = SYNC["downbeats"]
LOUD = SYNC["mix"]["loud"]           # per 60 fps frame, 0..1
SECTIONS = [s for s in SYNC["sections"]]

# the moments the song turns
T = dict(world=7.90, turn=32.28, chorus=54.78, breaking=70.64, inter=108.22, verse3=126.94, remember=164.46,
         seed=175.68, spring=190.68, rose=196.36, earth=203.5, end=MUSIC)
# where the shared bookends sit (the corner logo stays clear of the three expressions)
CORNER = [(14.4, 26.5), (40.7, 52.0), (110.1, 123.2), (131.0, 141.9)]
CORNER_FADE = 1.8

# the expressions: exact campaign wording and colours (engine/p3d/words.py); (key, fade in, fully formed, fade out)
WORDS = [("respect", 32.28, 33.8, 40.7), ("inclusiveness", 68.4, 70.64, 77.2), ("encouragement", 164.46, 166.0, 173.6)]
# kind words in many languages drifting as light after "seed"
SMALL = [("Gracias", 178.0), ("Merci", 179.4), ("ありがとう", 180.6), ("Thank you", 181.9), ("Danke", 183.1),
         ("고마워요", 184.3), ("Grazie", 185.6), ("Cheer up!", 186.8), ("Obrigado", 188.1), ("Salamat", 189.3)]
SMALL_DUR = 6.0


def ss(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


def window(t, a, b, fi=0.8, fo=0.8):
    return ss(a - fi, a, t) * (1.0 - ss(b, b + fo, t))


def loud(t):
    if t >= MUSIC:
        return 0.0
    i = min(max(int(t * 60), 0), len(LOUD) - 1)
    return LOUD[i]


def pulse(t, src, decay=0.35):
    """A soft hit on each beat (src = BEATS or DOWNS) that dies away."""
    if t >= MUSIC:
        return 0.0
    i = bisect.bisect_right(src, t) - 1
    if i < 0:
        return 0.0
    return math.exp(-(t - src[i]) / decay)


def stepped(t, keys, tau=0.25):
    """A value that moves forward in steps right after each downbeat, following linear keys [(t, v)]."""
    def f(x):
        if x <= keys[0][0]:
            return keys[0][1]
        for (a, va), (b, vb) in zip(keys, keys[1:]):
            if x <= b:
                return lerp(va, vb, (x - a) / (b - a))
        return keys[-1][1]
    i = bisect.bisect_right(DOWNS, t) - 1
    if i < 0 or t > MUSIC:
        return f(t)
    b0 = DOWNS[i]
    b1 = DOWNS[i + 1] if i + 1 < len(DOWNS) else b0 + 2.5
    return lerp(f(b0), f(b1), 1 - math.exp(-max(t - b0, 0) / tau))


# ---------------------------------------------------------------------------------------------------- the thaw
# how far the warmth has reached from the first rose (metres): the nearest bed after the turn, the inner rings on
# the downbeats of the chorus, then everything at once on "seed"
LOVE = [(0.0, 0.6), (T["turn"], 0.6), (T["turn"] + 6.0, 3.6), (T["chorus"], 6.6), (T["chorus"] + 10.0, 9.0),
        (78.0, 11.0), (92.0, 15.5), (104.0, 21.2), (T["seed"], 21.2), (T["seed"] + 5.0, 45.0),
        (T["seed"] + 12.0, 90.0), (T["rose"], 230.0), (TOTAL, 260.0)]


def love(t):
    if T["seed"] <= t:
        return stepped(t, LOVE, tau=0.6)
    return stepped(t, LOVE)


def love_soft(t):
    return lerp(2.2, 10.0, ss(T["seed"], T["seed"] + 10.0, t))


# the rose that stays frozen (fear) until Inclusiveness reaches it
SHUT_ANGLE = math.radians(35.0)
SHUT_R = 5.2


def shut_hold(t):
    return 1.0 - ss(T["breaking"], T["breaking"] + 3.5, t)


def hero_open(t):
    """The signature motion: the first rose slowly opening, from the turn to the end of the chorus."""
    return ss(T["turn"], T["chorus"] + 12.0, t) * 0.75 + 0.25 * ss(T["seed"], T["spring"], t)


# ---------------------------------------------------------------------------------------------------- camera
def ray(r, ang_deg, z):
    a = math.radians(ang_deg)
    return (r * math.cos(a), r * math.sin(a), z)


MOON = (-70.0, 300.0, 70.0)
# (time, position, target, lens): keyed shots; between keys the camera glides on a smooth curve
CAM = [
    (0.0,   (6.0, -78.0, 46.0),  (0.0, 20.0, 18.0), 30),       # the night sky over the frozen garden (title)
    (7.9,   ray(46, 300, 16.0),  (0.0, 0.0, 1.5), 30),
    (20.0,  ray(16, 300, 2.6),   (0.0, 0.0, 1.8), 30),          # low along the path to the first rose
    (32.28, ray(4.6, 292, 3.2),  (0.0, 0.0, 2.1), 32),
    (54.78, ray(4.8, 15, 2.6),   (0.0, 0.0, 1.8), 30),          # a slow circle as the first roses open
    (66.0,  ray(9.0, 20, 3.0),   ray(5.0, 35, 1.0), 30),        # out along the beds to the frozen rose
    (77.2,  ray(8.6, 48, 2.6),   ray(5.2, 35, 1.2), 32),
    (92.0,  ray(13.0, 80, 3.6),  ray(8.0, 110, 1.0), 28),       # travelling with the warmth
    (108.2, ray(16.0, 120, 5.0), ray(12.0, 160, 1.0), 28),
    (126.9, ray(22.0, 150, 9.0), ray(40.0, 160, 3.0), 26),      # rising over the hedges to the frozen land
    (145.0, ray(23.0, 190, 4.5), ray(60.0, 215, 9.0), 26),      # along the frozen tree line, out to the land
    (164.46, ray(26.0, 240, 6.5), (0.0, 0.0, 2.0), 26),
    (175.68, ray(24.0, 255, 8.0), (0.0, 4.0, 2.0), 26),         # Encouragement over the garden; the burst
    (190.68, ray(36.0, 268, 16.0), (0.0, 10.0, 0.0), 24),       # the long push out as the warmth breaks over the land
    (196.36, ray(42.0, 272, 26.0), (0.0, 20.0, 2.0), 24),
    (203.5, ray(46.0, 275, 34.0), (-30.0, 200.0, 70.0), 26),    # rising into the moonlit sky (the shared ending)
    (TOTAL, ray(47.0, 276, 36.0), (-36.0, 240.0, 74.0), 26),
]


def _catmull(p0, p1, p2, p3, u):
    u2, u3 = u * u, u * u * u
    return tuple(0.5 * ((2 * b) + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u2 + (-a + 3 * b - 3 * c + d) * u3)
                 for a, b, c, d in zip(p0, p1, p2, p3))


def camera(t):
    """Position, target and lens at time t. Never still: a slow drift is added on top of the keyed path."""
    ts = [k[0] for k in CAM]
    i = max(0, min(bisect.bisect_right(ts, t) - 1, len(CAM) - 2))
    a, b = CAM[i], CAM[i + 1]
    u = (t - a[0]) / (b[0] - a[0])
    u = u * u * (3 - 2 * u) * 0.35 + u * 0.65                  # ease, but keep moving through the keys
    k0, k3 = CAM[max(i - 1, 0)], CAM[min(i + 2, len(CAM) - 1)]
    pos = _catmull(k0[1], a[1], b[1], k3[1], u)
    tgt = _catmull(k0[2], a[2], b[2], k3[2], u)
    lens = lerp(a[3], b[3], u)
    dx = 0.18 * math.sin(t * 0.21) + 0.08 * math.sin(t * 0.53 + 1.0)
    dz = 0.10 * math.sin(t * 0.17 + 2.0)
    return (pos[0] + dx, pos[1], pos[2] + dz), tgt, lens


def exposure(t):
    """Up from the dark under the title card; down into the night as the shared ending takes over."""
    return lerp(-1.4, 0.0, ss(4.0, 11.0, t)) - 1.6 * ss(T["earth"], T["earth"] + 5.0, t)


def moon_light(t):
    return 1.0 - ss(T["earth"] + 0.1, T["earth"] + 1.7, t)


def snow(t):
    """Falling snow: all through the winter, melting away after "seed"."""
    return ss(1.0, T["world"], t) * (1.0 - ss(T["seed"], T["seed"] + 8.0, t))


def petals(t):
    """Petals lifting in the moonlight: a few from the first rose after the turn, more as the garden opens, a
    flurry after "seed"."""
    return (0.25 * ss(T["turn"], T["turn"] + 8, t) + 0.25 * ss(T["chorus"], 100.0, t)
            + 0.5 * ss(T["seed"], T["seed"] + 6, t)) * (1.0 - 0.6 * ss(T["earth"], T["earth"] + 6, t))


def word_alpha(key, t):
    for k, a, b, c in WORDS:
        if k == key:
            return ss(a, b, t) * (1.0 - ss(c, c + 1.1, t))
    return 0.0


def cues():
    rows = [("Section %d" % (k + 1), s[0]) for k, s in enumerate(SECTIONS)]
    rows += [("Garden appears", T["world"]), ("Respect", WORDS[0][2]), ("Inclusiveness", WORDS[1][2]),
             ("The frozen rose opens", T["breaking"]), ("Encouragement", WORDS[2][2]),
             ("Spring breaks over the land", T["seed"]), ("Rising to the Earth", T["earth"]),
             ("Calm hold", MUSIC), ("End", TOTAL)]
    return sorted(rows, key=lambda r: r[1])
