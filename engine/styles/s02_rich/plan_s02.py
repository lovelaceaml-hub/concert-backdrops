"""Song 02, The Rose, rich version: the story and how the music drives it, frame by frame.

Only times are kept here, never the words of the song (they stay in Drive). Times are seconds of the
organisers' recording (sha256 45ba01ba...); the music ends at 212.244 s and a calm 15 s hold follows.

The story ("The Seed Under the Snow", project-docs/designs/02 The Rose.md, in the approved watercolour look):
  1  0.00 to 32.28   Winter page. The title is painted in. Three cold pictures of love bleed in and fade, one
                     per sung line: a cold river, a briar of thorns, a hungry bare tree. A warm star rests on
                     the far hills: the only warm thing.
  2  32.28 to 54.78  "I say love is a flower": warm washes come in; the star brightens and begins to fall.
  3  54.78 to 108.22 The star lands in the earth and becomes the seed (59.28), roots of light reach down.
                     A woman holds her small light tight, afraid. Another woman notices her, comes and stands
                     beside her (INCLUSIVENESS, on "breaking" 70.64). She opens; her light dances on the beat;
                     on "chance" (93.54) she lets it go and it flies down to the seed.
  4  108.22 to 126.94 The longest night: indigo sky, stars, frost grows over the page; only the seed's heartbeat.
  5  126.94 to 164.46 A traveller with a lantern crosses the snow, slower and slower, and sinks down. A woman
                     comes and offers her hand (CONSIDERATION, 150.36). The traveller takes it.
  6  164.46 to 190.68 Two more women come; the three surround her and speak ENCOURAGEMENT (166.34). Its violet
                     light sinks through the snow to the seed; on "seed" (175.68) the seed bursts with light and
                     the snow stops. Dawn: Mother's open hands of golden light warm the land, the frost melts,
                     the stem climbs from the seed, leaves open on "spring".
  7  190.68 to 212.24 The rose opens ring by ring; full bloom on "rose" (196.36): petals, nine hearts, the
                     wreath. The traveller answers with GRATITUDE (197.28). The star rises back to the hills.
  8  212.24 to 227.25 The calm hold: the concert's name; the rose breathes. Never black.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from music_react_s02 import React  # noqa: E402

MUSIC_END = 212.244
TOTAL = 227.25
FPS = 60

CARD = ["The Words of Mother’s Love", "HEALING CONCERT"]
TITLE = "The Rose"
SUBTITLE = "The Words of Mother’s Love That Bring Peace"

# the exact campaign wording and colours (engine/p3d/words.py)
PHRASES = {
    "Inclusiveness": ["“It’s okay. I understand.”"],
    "Consideration": ["“Can I give you a hand", "with anything?”"],
    "Encouragement": ["“I’ll pray (or root) for you.", "Everything will go well.”"],
    "Gratitude": ["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"],
}
INK = {"Inclusiveness": "#5ABA5A", "Consideration": "#EE62A6", "Encouragement": "#9E6AF6", "Gratitude": "#F2B25E"}
# Gratitude's gold is pale on cream paper: its letters keep the exact colour, over a soft warm shadow wash
SHADE = {"Gratitude": 0.55}   # a soft warm shadow wash behind the letters (the letters keep the exact colour)

# (label, reveal start, lands = the sung moment, fade start, fade end, centre x, centre y); one at a time
WORDS = [
    ("Inclusiveness", 68.20, 70.64, 86.66, 88.52, 0.40, 0.215),
    ("Consideration", 147.54, 150.36, 160.72, 162.60, 0.40, 0.215),
    ("Encouragement", 164.46, 166.34, 186.08, 188.84, 0.40, 0.215),
    ("Gratitude", 196.36, 198.22, 203.00, 204.50, 0.40, 0.215),
]

SEED = (-0.42, -0.385)       # where the star is planted, in the earth below the snow
ROSE = (-0.42, 0.075)        # the rose's head
GROUND = -0.265              # the snow line at the seed
SEED_DROP = 59.28
FIG_S = 0.29             # a standing person is about 0.29 picture heights tall
FULL_BLOOM = 196.36
SEED_BURST = 175.68


def ss(a, b, x):
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def keys(k, t):
    if t <= k[0][0]:
        return k[0][1]
    for (t0, v0), (t1, v1) in zip(k, k[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * ss(t0, t1, t)
    return k[-1][1]


def ground_y(x):
    return GROUND + 0.018 * math.sin(2.1 * x + 0.6) + 0.010 * math.sin(5.3 * x + 1.7)


# ------------------------------------------------------------------------------------- seasons and light
WINTER = [(0, 1.0), (32.3, 1.0), (54.8, 0.8), (108.2, 0.9), (126.9, 1.0), (175.7, 1.0), (190.7, 0.0)]
NIGHT = [(0, 0.0), (100.0, 0.0), (112.0, 0.85), (126.9, 1.0), (140.0, 0.8), (164.5, 0.75), (175.7, 0.6),
         (186.0, 0.0)]
WARM = [(0, 0.0), (32.3, 0.0), (44.0, 0.35), (59.3, 0.45), (93.5, 0.55), (104.0, 0.2), (126.9, 0.05),
        (164.5, 0.15), (175.7, 0.4), (190.7, 1.0)]
DAWN = [(0, 0.0), (175.7, 0.0), (186.0, 1.0)]
FROST = [(0, 0.0), (100.0, 0.0), (126.9, 1.0), (164.5, 1.0), (176.0, 0.9), (189.0, 0.0)]
SNOW = [(0, 0.0), (7.9, 0.0), (10.7, 0.55), (32.3, 0.6), (48.0, 0.35), (61.3, 0.25), (100.0, 0.35),
        (108.2, 0.15), (126.9, 0.45), (150.0, 0.75), (164.5, 0.7), (171.7, 1.0), (SEED_BURST, 1.0),
        (178.5, 0.0)]
# ---- the opening card (Anthony's reference 1, in watercolour): a navy to purple night page; the title, its
# italic line and a thin gold rule assemble out of glittering star particles under a gold and pink particle
# heart, shooting stars in the campaign colours; on the downbeat at 7.90 the particles fall away as the first
# snow and the night wash lifts off into the winter page
OPEN_NIGHT = [(0, 1.0), (7.9, 1.0), (11.64, 0.0)]
OPEN_BUILD = [(0, 0.0), (0.42, 0.0), (4.44, 1.0)]
OPEN_FALL = [(0, 0.0), (7.9, 0.0), (10.7, 1.0)]
OPEN_HEART = [(0, 0.0), (0.42, 0.0), (2.74, 1.0), (7.9, 1.0), (10.7, 0.0)]
SHOOTING = [(1.80, 0), (3.22, 6), (5.52, 7), (6.94, 3)]       # (downbeat, campaign colour index)
# ---- the corner emblem (Anthony's references 3 and 4; Song 11's signature): the emblem stays bottom left from
# the end of the opening card to the ending; the song title and the concert line appear beside it in windows
# clear of the big moments
CORNER_LOGO = [(0, 0.0), (11.0, 0.0), (13.5, 1.0), (201.0, 1.0), (203.5, 0.0)]
CORNER_TEXT = [(14.4, 26.5), (40.7, 52.0), (110.1, 123.2), (131.0, 141.9)]
# ---- the ending (the approved promo's transition, reference 5): the star lifts out of the rose and becomes the
# Earth; the nine hearts rise as the nine expression lights and circle it; the Earth turns into the globe of the
# emblem (grid and ring form in place, the hearts and branches assemble); settled on the last downbeat (211.52),
# before the music ends, then the pastel end card (reference 6) holds through the calm 15 s
EMB_C = (0.0, 0.10)          # centre of the emblem picture
EMB_H = 0.40                 # the emblem's height in picture heights
GLOBE_C = (EMB_C[0] - 0.0065, EMB_C[1] + 0.066)
GLOBE_R = 0.122
EARTH = [(0, 0.0), (203.5, 0.0), (205.7, 1.0)]
ORBIT = [(0, 0.0), (204.4, 0.0), (205.7, 1.0), (209.48, 1.0), (211.0, 0.0)]
MORPH = [(0, 0.0), (208.54, 0.0), (210.56, 1.0)]       # earth to emblem globe, grid and ring drawn
HEARTS_IN = [(0, 0.0), (209.48, 0.0), (211.52, 1.0)]   # the two hearts and the branches assemble
END_TEXT = [(0, 0.0), (210.56, 0.0), (212.8, 1.0)]
SCENE = [(0, 1.0), (203.5, 1.0), (210.5, 0.12)]
PEOPLE_OUT = [(0, 1.0), (203.5, 1.0), (208.5, 0.0)]
# ---- the camera never stands still (Anthony, 2026-12-02): a path of eased moves that start and land on the music
# (section changes, downbeats, the key sung words), each pushing toward what matters (the falling star, the seed,
# the women, the traveller, the rose), with bigger pushes on the climaxes, plus a slow continuous drift so the view
# is always alive between moves. (time, zoom, focus x, focus y): the focus stays where it is on screen while the
# camera pushes toward it. The words and the corner emblem are drawn on the screen, so they stay steady.
CAMERA = [(0.0, 1.00, 0.0, 0.0), (7.90, 1.015, 0.0, 0.05), (11.64, 1.03, 0.0, -0.08), (22.94, 1.045, 0.35, -0.05),
          (32.28, 1.04, 0.12, 0.02), (47.98, 1.06, 0.22, 0.03), (54.78, 1.05, -0.10, -0.15),
          (59.28, 1.13, -0.42, -0.385), (64.14, 1.06, 0.10, -0.12), (70.64, 1.10, 0.52, 0.18),
          (86.66, 1.08, 0.40, 0.12), (93.54, 1.10, 0.20, -0.10), (96.96, 1.08, -0.30, -0.30),
          (108.22, 1.02, -0.05, 0.12), (118.98, 1.05, -0.40, -0.30), (126.94, 1.04, 0.60, -0.10),
          (140.06, 1.07, 0.55, -0.10), (150.36, 1.10, 0.40, 0.18), (160.72, 1.08, 0.45, 0.15),
          (166.34, 1.10, 0.48, 0.18), (171.74, 1.08, 0.0, -0.10), (175.68, 1.17, -0.42, -0.385),
          (183.12, 1.06, -0.40, 0.18), (190.68, 1.08, -0.42, 0.06), (196.36, 1.14, -0.42, 0.075),
          (203.50, 1.05, -0.10, 0.10), (211.52, 1.01, 0.0, 0.0), (TOTAL, 1.015, 0.03, 0.01)]


def camera(t, vox=0.0):
    z = keys([(k[0], k[1]) for k in CAMERA], t)
    fx = keys([(k[0], k[2]) for k in CAMERA], t)
    fy = keys([(k[0], k[3]) for k in CAMERA], t)
    # the slow drift that keeps the view alive between moves: smooth sines on three axes whose quiet moments
    # never coincide, so the picture is always moving a little
    z *= (1.0 + 0.004 * vox) * (1.0 + 0.012 * math.sin(t * 0.137 + 0.5) + 0.006 * math.sin(t * 0.311 + 2.1))
    dx = 0.030 * math.sin(t * 0.083) + 0.014 * math.sin(t * 0.197 + 1.3) + 0.006 * math.sin(t * 0.41 + 0.4)
    dy = 0.012 * math.sin(t * 0.121 + 2.0) + 0.006 * math.sin(t * 0.29 + 0.7)
    return z, (fx * (1.0 - 1.0 / z) + dx, fy * (1.0 - 1.0 / z) + dy)


ZOOM = [(0, 1.0), (54.8, 1.03), (108.2, 1.05), (164.5, 1.08), (196.4, 1.10), (MUSIC_END, 1.10), (TOTAL, 1.09)]
# the three cold pictures of verse 1 (river, thorns, bare tree): in on a sung line, out on the next
COLD = [((8.6, 10.7), (12.68, 15.2)), ((12.68, 14.9), (20.4, 23.0)), ((20.4, 22.6), (28.3, 34.0))]
HANDS = [(0, 0.0), (176.0, 0.0), (184.2, 1.0), (190.7, 1.0), (196.4, 0.0)]
RAYS = [(0, 0.0), (175.7, 0.0), (180.4, 0.6), (196.4, 1.0), (MUSIC_END, 0.6), (TOTAL, 0.5)]
ROOTS = [(0, 0.0), (SEED_DROP, 0.0), (66.0, 0.6), (108.2, 0.75), (SEED_BURST, 0.8), (180.0, 1.0)]

# the rose, growing out of the seed
STEM = [(0, 0.0), (176.6, 0.0), (183.1, 1.0)]
LEAF1 = [(0, 0.0), (183.1, 0.0), (186.1, 1.0)]
LEAF2 = [(0, 0.0), (184.2, 0.0), (188.8, 1.0)]
SPIRAL = [(0, 0.0), (186.1, 0.0), (190.7, 1.0)]
RINGS = [
    ([(0, 0.0), (182.0, 0.0), (186.1, 1.0)], [(0, 0.0), (186.1, 0.0), (190.7, 0.5), (196.4, 1.0)]),
    ([(0, 0.0), (186.1, 0.0), (189.7, 1.0)], [(0, 0.0), (189.7, 0.1), (196.4, 1.0)]),
    ([(0, 0.0), (189.0, 0.0), (192.6, 1.0)], [(0, 0.0), (192.6, 0.2), (197.3, 1.0)]),
    ([(0, 0.0), (191.6, 0.0), (194.4, 1.0)], [(0, 0.0), (194.4, 0.3), (198.2, 1.0)]),
    ([(0, 0.0), (193.5, 0.0), (FULL_BLOOM, 1.0)], [(0, 0.0), (FULL_BLOOM, 0.4), (200.1, 1.0)]),
]
WREATH = [(0, 0.0), (FULL_BLOOM, 0.0), (203.0, 1.0)]

# ------------------------------------------------------------------------------------------- the people
# each: list of (time, x, crouch, lean, armL, armR, alpha); arm angles in radians from straight down,
# positive = raised forward (toward screen centre side for the right arm)
F_FEAR = [  # the woman who holds her light tight (verse 2)
    (54.8, 0.44, 0.35, 0.10, 2.2, 2.2, 0.0), (60.0, 0.44, 0.35, 0.10, 2.2, 2.2, 1.0),
    (70.6, 0.44, 0.30, 0.08, 2.2, 2.2, 1.0), (76.5, 0.44, 0.0, 0.0, 1.5, 1.5, 1.0),
    (78.4, 0.44, 0.0, -0.04, 2.6, 2.6, 1.0), (92.2, 0.44, 0.0, -0.04, 2.4, 2.4, 1.0),
    (93.5, 0.44, 0.0, -0.06, 2.9, 2.9, 1.0), (96.0, 0.44, 0.0, 0.0, 0.5, 0.5, 1.0),
    (104.0, 0.48, 0.0, 0.0, 0.3, 0.3, 1.0), (110.0, 0.52, 0.0, 0.0, 0.2, 0.2, 0.0)]
F_FRIEND = [  # the woman who notices her and comes to stand beside her
    (62.0, 0.98, 0.0, 0.0, 0.2, 0.2, 0.0), (64.5, 0.92, 0.0, 0.05, 0.2, 0.2, 1.0),
    (69.7, 0.62, 0.0, 0.08, 0.3, 0.4, 1.0), (71.6, 0.585, 0.0, 0.10, 0.3, 1.9, 1.0),
    (86.7, 0.585, 0.0, 0.04, 0.3, 1.8, 1.0), (89.0, 0.60, 0.0, 0.0, 0.3, 0.6, 1.0),
    (104.0, 0.64, 0.0, 0.0, 0.2, 0.2, 1.0), (110.0, 0.68, 0.0, 0.0, 0.2, 0.2, 0.0)]
F_TRAVELLER = [  # walks in from the right, slower and slower, and sinks down; helped up; gives thanks
    (126.9, 1.02, 0.0, 0.06, 1.2, 0.3, 0.0), (129.0, 0.96, 0.0, 0.06, 1.2, 0.3, 1.0),
    (140.0, 0.62, 0.0, 0.10, 1.1, 0.3, 1.0), (147.5, 0.46, 0.05, 0.16, 0.9, 0.3, 1.0),
    (150.4, 0.44, 0.55, 0.22, 0.6, 0.4, 1.0), (152.3, 0.44, 0.60, 0.15, 0.6, 1.4, 1.0),
    (160.7, 0.44, 0.45, 0.10, 0.6, 1.5, 1.0), (166.3, 0.44, 0.30, 0.05, 1.0, 0.6, 1.0),
    (175.7, 0.44, 0.0, -0.02, 1.0, 0.4, 1.0), (196.4, 0.44, 0.0, -0.04, 0.6, 0.6, 1.0),
    (198.2, 0.44, 0.15, 0.22, 2.0, 2.0, 1.0), (202.0, 0.44, 0.15, 0.22, 2.0, 2.0, 1.0),
    (205.7, 0.44, 0.0, 0.0, 0.4, 0.4, 1.0)]
F_HELPER = [  # comes from the left and offers her hand (Consideration); then leads the Encouragement
    (140.0, 0.02, 0.0, 0.0, 0.2, 0.2, 0.0), (142.5, 0.08, 0.0, 0.04, 0.2, 0.2, 1.0),
    (148.5, 0.30, 0.0, 0.08, 0.2, 0.4, 1.0), (150.4, 0.33, 0.10, 0.18, 0.3, 1.5, 1.0),
    (160.7, 0.33, 0.10, 0.18, 0.3, 1.5, 1.0), (166.3, 0.33, 0.25, 0.10, 0.3, 2.0, 1.0),
    (175.7, 0.32, 0.0, 0.0, 0.3, 1.1, 1.0), (196.4, 0.30, 0.0, 0.0, 0.5, 0.5, 1.0),
    (198.2, 0.30, 0.10, 0.18, 1.6, 1.6, 1.0), (205.7, 0.30, 0.0, 0.0, 0.4, 0.4, 1.0)]
F_SECOND = [  # arrives for the Encouragement from the right
    (160.0, 0.98, 0.0, 0.0, 0.2, 0.2, 0.0), (162.0, 0.92, 0.0, 0.05, 0.2, 0.2, 1.0),
    (166.3, 0.585, 0.20, 0.12, 0.2, 1.9, 1.0), (175.7, 0.585, 0.0, 0.0, 0.2, 1.0, 1.0),
    (196.4, 0.60, 0.0, 0.0, 0.5, 0.5, 1.0), (198.2, 0.60, 0.10, 0.18, 1.6, 1.6, 1.0),
    (205.7, 0.60, 0.0, 0.0, 0.4, 0.4, 1.0)]
F_THIRD = [  # stands behind, hands raised in prayer
    (161.0, 0.98, 0.0, 0.0, 0.2, 0.2, 0.0), (163.0, 0.94, 0.0, 0.0, 0.2, 0.2, 1.0),
    (166.3, 0.715, 0.0, 0.0, 2.3, 2.3, 1.0), (175.7, 0.715, 0.0, -0.04, 2.4, 2.4, 1.0),
    (196.4, 0.72, 0.0, 0.0, 0.5, 0.5, 1.0), (198.2, 0.72, 0.10, 0.18, 1.6, 1.6, 1.0),
    (205.7, 0.72, 0.0, 0.0, 0.4, 0.4, 1.0)]
PEOPLE = [  # (track, depth scale, robe colour, warm colour, facing: +1 faces left, -1 faces right)
    (F_FEAR, 1.00, "#9AA8C8", "#E9B872", 1),
    (F_FRIEND, 1.00, "#E0B45E", "#E8B04E", 1),
    (F_TRAVELLER, 1.00, "#8E9CC0", "#E6A85C", 1),
    (F_HELPER, 1.00, "#E3B866", "#E8B04E", -1),
    (F_SECOND, 0.97, "#DDB062", "#E8B04E", 1),
    (F_THIRD, 0.93, "#D9AE60", "#E8B04E", 1),
]


def pose(track, t):
    if t <= track[0][0]:
        return track[0][1:-1] + (0.0,)
    if t >= track[-1][0]:
        return track[-1][1:]
    for a, b in zip(track, track[1:]):
        if t <= b[0]:
            u = ss(a[0], b[0], t)
            return tuple(x + (y - x) * u for x, y in zip(a[1:], b[1:]))
    return track[-1][1:]


def walking(track, t):
    """How fast the figure is moving (screen widths per second), for the stride and bob."""
    a = pose(track, t - 0.05)[0]
    b = pose(track, t + 0.05)[0]
    return abs(b - a) / 0.1


# ================================================================================ frame state from the music
R = React()
CAMPAIGN = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
COOL = ["#B9C3E6", "#C9B8F5", "#A9BFD8", "#D6DDF0", "#B7B0DE"]


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _mix(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def _hash(i, k=0):
    x = math.sin(i * 127.1 + k * 311.7) * 43758.5453
    return x - math.floor(x)


# snow wind: each real percussion hit (and each strong high-string hit) pushes a gust; the offset is the
# running integral of the gusts, so the snow keeps its place from frame to frame
_GT = np.arange(0, TOTAL + 1, 1 / FPS)
_g = np.zeros_like(_GT)
for _h, _s in R.hits("drums", min_strength=0.2) + [(h, 0.5 * s) for h, s in R.hits("strings_high", min_strength=0.4)]:
    i0 = int(math.ceil(_h * FPS))
    if i0 < len(_g):
        _g[i0:] += _s * np.exp(-(_GT[i0:] - _GT[i0]) / 0.6)
WIND_X = np.cumsum(0.10 + 0.9 * _g) / FPS


def wind(t):
    i = min(max(int(t * FPS), 0), len(WIND_X) - 1)
    return float(WIND_X[i]), float(_g[i])


def _voice_source(t):
    """Where the singing light comes from: the person speaking at that moment, else the star / seed / rose."""
    if 64.0 <= t < 108.0:
        x, cr, ln, *_ = pose(F_FRIEND if 70.0 <= t < 89.0 else F_FEAR, t)
        return (x, ground_y(x) + 0.19 * (1 - 0.35 * cr))
    if 140.0 <= t < 176.0:
        x, cr, *_ = pose(F_HELPER, t)
        return (x, ground_y(x) + 0.19 * (1 - 0.35 * cr))
    if t >= 186.0:
        return (ROSE[0], ROSE[1] + 0.02)
    if t >= SEED_DROP:
        return SEED
    return star_pos(t)[:2]


def star_pos(t):
    """The warm star: on the far hills, then it falls like a seed and is planted (48.0 to 59.28); it rises
    again from the rose after full bloom."""
    home = (0.22, 0.035)
    if t < 47.98:
        return home + (1.0,)
    if t < SEED_DROP:
        u = ss(47.98, SEED_DROP, t)
        x = home[0] + (SEED[0] - home[0]) * u
        y = home[1] + (SEED[1] - home[1]) * u * u + 0.10 * math.sin(math.pi * u)
        return (x, y, 1.0)
    if t < 200.1:
        return (SEED[0], SEED[1], 0.0)
    u = ss(200.1, 203.5, t)
    x = ROSE[0] + (GLOBE_C[0] - ROSE[0]) * u
    y = ROSE[1] + (GLOBE_C[1] - ROSE[1]) * u + 0.10 * math.sin(math.pi * u)
    return (x, y, ss(200.1, 201.0, t) * (1.0 - ss(203.5, 205.7, t)))


def state(t):
    u = {}
    tm = min(t, MUSIC_END - 0.01)
    music = 1.0 if t < MUSIC_END else math.exp(-(t - MUSIC_END) / 1.5)
    beat = R.beat(tm) * music
    down = R.downbeat(tm) * music
    vox = R.env("vocals", tm) * music
    keys_ = R.hit("other", tm, 0.35) * music
    hi = R.env("strings_high", tm) * music
    lo = R.env("strings_low", tm) * music
    lo_hit = R.hit("strings_low", tm, 0.5) * music
    word = R.word_hit(tm, 0.35) * music
    sec, prog = R.section(tm)
    u.update(uWinter=keys(WINTER, t), uNight=keys(NIGHT, t), uWarm=keys(WARM, t), uDawn=keys(DAWN, t),
             uFrost=keys(FROST, t), uSnow=keys(SNOW, t), uBeat=beat, uDown=down, uVox=vox, uHi=hi,
             uLo=min(1.0, lo + 0.6 * lo_hit), uLoud=R.loud(tm) * music, uKeys=keys_)
    wx, gust = wind(t)
    u["uWind"] = (wx, gust)
    # the camera: a slow push in per section, a little drift left and right (parallax), breathing on swells
    zoom, pan = camera(t, vox)
    u["uZoom"] = zoom
    u["uPan"] = pan
    # the cold pictures of verse 1
    u["uCold"] = tuple(ss(a0, a1, t) * (1.0 - ss(b0, b1, t)) for (a0, a1), (b0, b1) in COLD)
    sx, sy, sa = star_pos(t)
    u["uStar"] = (sx, sy, 0.55 + 0.45 * beat + 0.3 * vox * (t < 60), sa * (1.0 - ss(SEED_DROP - 0.3, SEED_DROP, t))
                  if t < 100 else sa)
    # the seed: its heartbeat follows the beat; it drinks each light sent to it; it bursts on "seed"
    planted = ss(SEED_DROP - 0.2, SEED_DROP + 0.3, t)
    burst = math.exp(-max(t - SEED_BURST, 0.0) / 1.6) if t >= SEED_BURST else 0.0
    fed = 0.0
    for t0 in (94.9, 174.2):
        if t >= t0:
            fed += math.exp(-(t - t0) / 3.0)
    grown = ss(SEED_BURST, 183.0, t)
    u["uSeed"] = (planted * (1.0 - grown), (0.45 + 0.55 * beat) * planted, burst + 0.6 * fed, keys(ROOTS, t))
    u["uRipple"] = _ripples(t)
    # flashes that strike on the exact frame of the two key moments: the planting and the full bloom
    u["uFlash"] = (_strike(SEED_DROP, t, 0.9), _strike(FULL_BLOOM, t, 1.4))
    # the rose
    u.update(uStem=keys(STEM, t), uLeaf1=keys(LEAF1, t), uLeaf2=keys(LEAF2, t), uSpiral=keys(SPIRAL, t),
             uWreath=keys(WREATH, t))
    u["uRingP"] = [keys(p, t) for p, _ in RINGS]
    u["uRingO"] = [min(1.0, keys(o, t) + 0.04 * beat * keys(o, t)) for _, o in RINGS]
    hb = [b for b in R.downbeats if b >= FULL_BLOOM - 0.1][:9]
    u["uHeartG"] = [ss(h, h + 0.7, t) * (1.0 - ss(204.4, 205.2, t)) for h in hb] + [0.0] * (9 - len(hb))
    u["uScene"] = keys(SCENE, t)
    # the ending
    u["uEnd"] = (keys(EARTH, t), keys(MORPH, t), keys(HEARTS_IN, t), keys(END_TEXT, t))
    u["uLights"] = _lights(t, beat)
    u["uHands"] = (keys(HANDS, t), 0.6 + 0.4 * down)
    u["uRays"] = (keys(RAYS, t), down * keys(RAYS, t))
    # people
    figA, figB, figC, figCol, figWarm = [], [], [], [], []
    for track, depth, robe, warm, facing in PEOPLE:
        x, cr, ln, aL, aR, al = pose(track, t)
        sp = walking(track, t)
        phase = t * 2 * math.pi * 1.1 if sp > 0.004 else 0.0
        bob = 0.004 * abs(math.sin(phase)) * min(sp / 0.02, 1.0)
        glow = 0.25 + 0.35 * vox + 0.25 * beat
        warmth = 0.0
        if track is F_FEAR:
            warmth = ss(70.6, 78.4, t)
        elif track is F_TRAVELLER:
            glow *= 1.0 - 0.6 * ss(140.0, 150.4, t) * (1.0 - ss(150.4, 175.7, t))
            warmth = 0.5 * ss(150.4, 160.7, t) + 0.5 * ss(166.3, 186.0, t)
        else:
            warmth = 1.0
        figA.append((x, ground_y(x) + bob, FIG_S * depth, al * keys(PEOPLE_OUT, t)))
        figB.append((cr, ln, aL, aR))
        figC.append((facing, glow, phase if sp > 0.004 else 0.0, warmth))
        figCol.append(_rgb(robe))
        figWarm.append(_rgb(warm))
    u.update(uFigA=figA, uFigB=figB, uFigC=figC, uFigCol=figCol, uFigWarm=figWarm)
    # the traveller's lantern: in her forward hand; it gutters as she tires, flares on each sung word when
    # the women speak to her
    x, cr, ln, aL, aR, al = pose(F_TRAVELLER, t)
    hx, hy = _hand(x, ground_y(x), FIG_S, cr, ln, aR, 1)
    lamp = (0.75 - 0.55 * ss(138.0, 150.4, t) + 0.5 * ss(164.3, 170.0, t)) * (1.0 + 0.25 * word)
    u["uLantern"] = (hx, hy - 0.035, lamp * (0.9 + 0.1 * math.sin(t * 9.0)), al * (1.0 - ss(196.4, 200.0, t)))
    # the small light the afraid woman holds: close to her chest, then dancing, then let go to the seed
    x, cr, ln, aL, aR, al = pose(F_FEAR, t)
    gy = ground_y(x)
    if t < 78.4:
        hx, hy = x - 0.008, gy + FIG_S * (0.58 - 0.3 * cr)
        size = 0.6 + 0.4 * ss(70.6, 78.4, t)
    elif t < 93.54:
        a = (t - 78.4) * 1.9
        hx = x - 0.02 + 0.07 * math.sin(a) + 0.01 * beat
        hy = gy + 0.34 + 0.05 * math.sin(2 * a) + 0.035 * beat
        size = 1.0 + 0.6 * beat
    else:
        v = ss(93.54, 94.9, t)
        hx = x - 0.02 + (SEED[0] - x + 0.02) * v
        hy = gy + 0.34 + (SEED[1] - gy - 0.34) * v + 0.12 * math.sin(math.pi * v)
        size = 1.2 * (1.0 - ss(94.6, 95.2, t))
    u["uHeld"] = (hx, hy, size, al * (t < 95.3))
    # the violet light of Encouragement sinking to the seed (166.34 to the burst on "seed")
    v = ss(170.9, SEED_BURST, t)
    u["uBeam"] = (0.44, ground_y(0.44) + 0.17, v, ss(170.0, 171.7, t) * (1.0 - ss(SEED_BURST, SEED_BURST + 1.5, t)))
    # downbeat drops of colour, accompaniment notes, sung-word motes, petals
    u["uDrops"], u["uDropCol"] = _drops(t)
    u["uPlinks"], u["uPlinkCol"] = _plinks(t)
    u["uMotes"] = _motes(t)
    u["uPetals"] = _petals(t)
    u["uSpark"] = (R.hit("strings_high", tm, 0.5) * music, float(len(R.recent("strings_high", tm, 1)) and
                                                              R.recent("strings_high", tm, 1)[-1][2]))
    # the opening card and the corner emblem
    u["uOpen"] = (keys(OPEN_NIGHT, t), keys(OPEN_BUILD, t), keys(OPEN_FALL, t), keys(OPEN_HEART, t))
    shoot = []
    for t0, ci in SHOOTING:
        shoot.append((t0, ci, (t - t0) / 1.6))
    u["uShoot"] = [(float(a), float(ci), float(g), 0.0) for a, ci, g in shoot]
    txt = max([ss(a, a + 1.5, t) * (1.0 - ss(b - 1.5, b, t)) for a, b in CORNER_TEXT] + [0.0])
    u["uCorner"] = (keys(CORNER_LOGO, t), txt * keys(CORNER_LOGO, t))
    ph = None
    for label, r0, r1, f0, f1, cx, cy in WORDS:
        if r0 <= t <= f1:
            ph = (label, ss(r0, r1, t), 1.0 - ss(f0, f1, t), cx, cy)
    u["phrase"] = ph
    return u


def _hand(x, gy, s, cr, ln, a, facing):
    """The forward hand of a figure, in picture coordinates (the same geometry as the shader's figure())."""
    fwd = -facing
    sh = 0.74 * (1.0 - 0.38 * cr)
    hx = 0.06 + 0.34 * math.sin(a)
    hy = sh - 0.02 - 0.34 * math.cos(a)
    return (x + fwd * s * (hx + ln * hy), gy + s * hy)


def _lights(t, beat):
    """The nine expression lights: they rise from the nine hearts round the rose, circle the Earth (one turn
    every four beats, swelling on each beat) and gather into the emblem's two hearts as it assembles."""
    out = []
    rise = ss(204.4, 205.7, t)
    gather = ss(209.48, 211.0, t)
    amt = keys(ORBIT, t)
    hb = [b for b in R.downbeats if b >= FULL_BLOOM - 0.1][:9]
    for i in range(9):
        a0 = math.radians(200.0 - 27.0 * i)
        hx, hy = ROSE[0] + math.cos(a0) * 0.37, ROSE[1] + math.sin(a0) * 0.31 + 0.01
        ang = 2 * math.pi * i / 9 + (t - 205.7) * 2 * math.pi / 3.75
        ox = GLOBE_C[0] + math.cos(ang) * 0.215
        oy = GLOBE_C[1] + math.sin(ang) * 0.070 - 0.02 * math.cos(ang)
        front = 1.0 if math.sin(ang) < 0.25 else 0.0
        side = -1 if i < 5 else 1                            # warm colours to the gold heart, cool to the pink
        gx, gy = EMB_C[0] + side * 0.11, EMB_C[1] - 0.02
        x = hx + (ox - hx) * rise
        y = hy + (oy - hy) * rise
        x += (gx - x) * gather
        y += (gy - y) * gather
        size = 0.010 * (1.0 + 0.5 * beat) * (1.0 + 0.4 * (1 - rise))
        out.append((x, y, size, amt * (front if rise > 0.99 and gather < 0.5 else 1.0) +
                    0.35 * amt * (1 - front) * (rise > 0.99)))
    if not hb or t < 204.4:
        return [(0.0, 0.0, 0.0, 0.0)] * 9
    return out


def _strike(t0, t, decay):
    f0 = math.ceil(t0 * FPS - 1e-6) / FPS
    return math.exp(-(t - f0) / decay) if t >= f0 - 1e-6 else 0.0


def _ripples(t):
    """Rings in the earth round the seed: low strings and downbeats once it is planted."""
    out = []
    if t >= SEED_DROP:
        ev = [(h, s) for h, s in R.hits("strings_low", SEED_DROP, min(t, MUSIC_END), 0.3)]
        ev += [(b, 0.6) for b in R.downbeats if SEED_DROP <= b <= min(t, MUSIC_END)]
        ev.sort()
        for h, s in ev[-4:]:
            out.append((SEED[0], SEED[1], t - h, s))
    out += [(0.0, 0.0, -1.0, 0.0)] * (4 - len(out))
    return out


def _season_col(t, i):
    w = keys(WARM, t)
    cool = _rgb(COOL[i % len(COOL)])
    hot = _rgb(CAMPAIGN[i % 9])
    return _mix(cool, hot, min(1.0, w * 1.3))


_DROP_PLACE = {}


def _drop_place(i):
    """Where the drop of downbeat i lands: fixed for that downbeat, in the sky, clear of words and people."""
    if i not in _DROP_PLACE:
        for attempt in range(200):
            k = i * 1000 + attempt
            x = -0.86 + 1.72 * _hash(k, 1)
            y = -0.02 + 0.48 * _hash(k, 2)
            okw = not (-0.08 < x < 0.88 and -0.32 < y < 0.36)
            okr = math.hypot(x - ROSE[0], (y - ROSE[1]) * 1.2) > 0.36
            if okw and okr:
                break
        _DROP_PLACE[i] = (x, y, 0.022 + 0.022 * _hash(i, 9))
    return _DROP_PLACE[i]


def _drops(t):
    """A drop of paint lands on every downbeat: cool tints in winter, the campaign colours as it warms."""
    tm = min(t, MUSIC_END)
    idx = [i for i, b in enumerate(R.downbeats) if b <= tm][-10:]
    pos, col = [], []
    for i in idx:
        b = R.downbeats[i]
        x, y, size = _drop_place(i)                # depends only on which downbeat made it
        pos.append((x, y, t - b, size))
        col.append(_season_col(b, i))
    pos += [(0.0, 0.0, -1.0, 0.0)] * (10 - len(pos))
    col += [(1.0, 1.0, 1.0)] * (10 - len(col))
    return pos, col


def _plinks(t):
    """Every note of the accompaniment (piano and strings track) touches the page with a small bloom, along
    a slowly wandering line across the sky, like notes on a stave."""
    tm = min(t, MUSIC_END)
    rec = R.recent("other", tm, 14) + [(h, s * 0.8, 5000 + j) for h, s, j in R.recent("piano", tm, 0)]
    out, col = [], []
    for h, s, j in rec:
        if s < 0.12:
            continue
        x = -0.80 + 1.60 * ((h * 0.071) % 1.0)
        y = 0.30 + 0.07 * math.sin(h * 0.9) + 0.06 * (_hash(j, 3) - 0.5)
        out.append((x, y, t - h, s))
        col.append(_season_col(h, j + 3))
    out = out[-14:]
    col = col[-14:]
    out += [(0.0, 0.0, -1.0, 0.0)] * (14 - len(out))
    col += [(1.0, 1.0, 1.0)] * (14 - len(col))
    return out, col


def _motes(t):
    """Every sung word lets a mote of gold light rise from whoever is 'singing' in the picture."""
    tm = min(t, MUSIC_END)
    ev = [w for w in R.word_starts if w <= tm][-16:]
    out = []
    for k, w in enumerate(ev):
        age = t - w
        if age > 4.0:
            continue
        sx, sy = _voice_source(w)
        j = int(w * 100)
        dx = (_hash(j, 4) - 0.5) * 0.10
        out.append((sx + dx * min(age, 2.0) + 0.01 * math.sin(age * 2 + j), sy + 0.045 * age, age, _hash(j, 5)))
    out += [(0.0, 0.0, -1.0, 0.0)] * (16 - len(out))
    return out


def _petals(t):
    """Spring petals: one leaves the rose on each beat after full bloom, a burst of twelve on "rose"."""
    out = []
    if t < FULL_BLOOM - 0.05:
        return [(0.0, 0.0, -1.0, 0.0)] * 24
    births = [FULL_BLOOM + 0.02 * k for k in range(12)]
    births += [b for b in R.beats if FULL_BLOOM < b <= min(t, MUSIC_END)]
    births += [MUSIC_END + 1.3 * k for k in range(1, 12) if MUSIC_END + 1.3 * k <= t]
    wx, _ = wind(t)
    for k, b in enumerate(births):
        age = t - b
        if age < 0 or age > 9.0:
            continue
        j = int(b * 100) + k
        ang = 2 * math.pi * _hash(j, 6)
        sp = 0.10 + 0.25 * _hash(j, 7) if b < FULL_BLOOM + 0.5 else 0.05
        r0 = 0.17                                        # petals leave from the rim, not the heart
        x = ROSE[0] + math.cos(ang) * (r0 + sp * (1 - math.exp(-age))) + 0.035 * age + 0.02 * math.sin(age * 1.3 + j)
        y = ROSE[1] + math.sin(ang) * (r0 * 0.82 + sp * (1 - math.exp(-age))) - 0.018 * age * age * 0.5
        a = min(1.0, age * 3) * (1 - ss(6.0, 9.0, age))
        out.append((x, y, age * 1.7 + j, a * 0.999 + 2.0 * (j % 2)))   # whole part: which pink
    out = out[-24:]
    out += [(0.0, 0.0, -1.0, 0.0)] * (24 - len(out))
    return out


def cues():
    """Section and moment markers for show software (cues.csv) and engine/live.py (cues.py)."""
    rows = [("Section %d" % (k + 1), s) for k, s in enumerate(R.sections)]
    rows += [(label + " lands", r1) for label, _, r1, *_ in WORDS]
    rows += [("Opening card settled", 4.44), ("Earth appears", 203.5), ("Expressions circle the Earth", 205.7),
             ("Earth becomes the emblem", 208.54), ("End card settled", 211.52)]
    rows += [("Star planted as the seed", SEED_DROP), ("Seed bursts and the snow stops", SEED_BURST),
             ("Full bloom", FULL_BLOOM), ("Music ends and calm hold begins", MUSIC_END), ("End", TOTAL)]
    return sorted(rows, key=lambda r: r[1])


if __name__ == "__main__":
    import json as _json
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)

    def tc(s):
        f = int(round(s * 60))
        return "%02d:%02d:%02d:%02d" % (f // 216000, f // 3600 % 60, f // 60 % 60, f % 60)

    rows = cues()
    with open(os.path.join(out, "cues.csv"), "w") as fo:
        fo.write("name,start_seconds,start_timecode_60fps\n")
        for n, s in rows:
            fo.write(f"{n},{s:.4f},{tc(s)}\n")
    with open(os.path.join(out, "cues.py"), "w") as fo:
        # engine/live.py reads (name, start, loop end or None) and needs every start inside the film, so the
        # closing "End" marker stays in the CSV only, and the calm hold loops on itself for an operator
        live = []
        for n, s in rows:
            if s >= TOTAL - 1e-6:
                continue
            loop = TOTAL if n.startswith("Music ends") else None
            live.append([n, round(s, 4), loop])
        fo.write("# Song 02, The Rose (rich watercolour film): cue markers in seconds of the film, for engine/live.py\n")
        fo.write("TOTAL = %r\n" % TOTAL)
        fo.write("CUES = " + _json.dumps(live, indent=1).replace("null", "None") + "\n")
    print(len(rows), "cues written to", out)
