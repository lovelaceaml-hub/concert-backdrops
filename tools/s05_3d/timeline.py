"""Song 5 "Blessings above the clouds": the film's timeline, shared by the Blender film (tools/s05_3d/film.py) and the
2D bookend pass (tools/s05_3d/overlay.py). Numpy only (it runs inside Blender's Python too).

Times come from the concert recording's music sync (engine/songs/s05_full_times.py, numbers only; no lyrics) and
the measured music reactions (engine/music_react_s05.py with engine/songs/s05_react_data.npz).
"""
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "engine"))
import music_react_s05 as MR                     # noqa: E402
from songs import s05_full_times as TM           # noqa: E402

FPS = 60
HOLD = 15.0
MUSIC = TM.DURATION
TOTAL = round(MUSIC + HOLD, 3)
NFRAMES = int(round(TOTAL * FPS))
RECORDING = "05 God Bless You! (concert recording).m4a"
R = MR.React(fallback_times=TM)
V1, V2 = TM.VERSES


def ss(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


def window(t, a, b, fi=0.6, fo=0.6):
    return ss(a - fi, a, t) * (1.0 - ss(b, b + fo, t))


def next_beat(t, down=False):
    src = R.downs if down else R.beats
    i = int(np.searchsorted(src, t, side="left"))
    return float(src[min(i, len(src) - 1)])


def beats_from(a, n, down=False):
    src = R.downs if down else R.beats
    out = [float(x) for x in src[src >= a][:n]]
    while len(out) < n:
        out.append((out[-1] if out else a) + 0.62)
    return out


def stepped(t, keys, down=True, tau=0.12):
    """A value that changes in steps right after the (down)beats, following piecewise linear keys [(t, v)]."""
    def f(x):
        if x <= keys[0][0]:
            return keys[0][1]
        for (a, va), (b, vb) in zip(keys, keys[1:]):
            if x <= b:
                return lerp(va, vb, (x - a) / (b - a))
        return keys[-1][1]
    src = R.downs if down else R.beats
    i = int(np.searchsorted(src, t, side="right")) - 1
    if i < 0 or t > MUSIC:
        return f(t)
    b0 = float(src[i])
    b1 = float(src[i + 1]) if i + 1 < len(src) else b0 + 2.5
    return lerp(f(b0), f(b1), 1 - math.exp(-max(t - b0, 0) / tau))


T = dict(
    v1=V1["start"], b1=V1["bless1"], b2=V1["bless2"], e1=V1["hands"], pray1=V1["pray"], face1=V1["face_line"],
    love1=V1["love"], c1=V1["help"], meet1=V1["blessed"], fill1=V1["fill"], fruit1=V1["fruit"], inter=V1["end"],
    v2=V2["start"], b3=V2["bless1"], b4=V2["bless2"], e2=V2["hands"], comp=V2["face_line"], love2=V2["love"],
    c2=V2["help"], meet2=V2["blessed"], bloom=V2["fill"], end=MUSIC,
)
_c = R.curves.get("swell")
_peak = 140.5 if _c is None else (int(np.argmax(_c[13300:14800])) + 13300) / 100.0
T["climax"] = R.nearest("kick", _peak, 0.3, 0.3)
T["gather"] = next_beat(V2["end"] - 0.6, down=True)
T["earth"] = T["gather"]
T["morph"] = float(R.downs[-1])
T["done"] = T["morph"] + 1.6
T["title"] = (0.8, 6.9)
T["sun_up"] = T["face1"]
CORNER = [(76.0, 83.5), (124.0, 131.0)]

# the expressions as lit words in the sky over the clouds (exact campaign wording and colours)
EXPR = {"Greeting": ("“How are you?”", "#EA5A5E", "#EA5A5E"),
        "Encouragement": ("“I’ll pray (or root) for you.\nEverything will go well.”", "#9E6AF6", "#9E6AF6"),
        "Consideration": ("“Can I give you a hand\nwith anything?”", "#EE62A6", "#EE62A6"),
        "Compliment": ("“You’re amazing.\nYou’re doing great!”", "#364E96", "#8C9FEA")}
CARDS = [
    dict(name="Greeting", t_in=T["v1"] + 0.3, t_out=T["b2"] + 0.6),
    dict(name="Encouragement", t_in=T["e1"] + 0.3, t_out=T["face1"] - 0.4),
    dict(name="Consideration", t_in=T["c1"] + 0.2, t_out=T["meet1"] + 0.8),
    dict(name="Encouragement", t_in=T["e2"] + 0.3, t_out=T["comp"] - 0.6),
    dict(name="Compliment", t_in=T["comp"] + 0.3, t_out=T["love2"] - 0.2),
    dict(name="Consideration", t_in=T["c2"] + 0.2, t_out=T["meet2"] + 3.0),
]
for c in CARDS:
    c["t_in"] = next_beat(c["t_in"])          # each word arrives on a beat
    assert c["t_out"] - (c["t_in"] + 1.0) >= 4.0, c

# kind words in other languages that light up in the sky (campaign phrases; no song words)
SMALL = [  # (time, text, colour, side offset (m, + right), height offset (m), needs CJK)
    (T["inter"] + 0.6, "\u00bfC\u00f3mo est\u00e1s?", "#EA5A5E", -170, 40, False),
    (T["inter"] + 1.8, "\uc798 \uc9c0\ub0c8\uc5b4\uc694?", "#EA5A5E", 180, 70, True),
    (T["inter"] + 3.0, "Cheer up!", "#9E6AF6", -120, -10, False),
    (T["inter"] + 4.2, "\u304a\u5143\u6c17\u3067\u3059\u304b?", "#F2B25E", 150, 10, True),
    (T["inter"] + 5.4, "\u00c7a va ?", "#EA5A5E", -40, 90, False),
    (T["v2"] + 0.4, "Bless you", "#EE62A6", -160, 50, False),
    (T["b3"] + 0.4, "Dios te bendiga", "#EE62A6", 170, 60, False),
    (T["b4"] + 0.4, "\ucd95\ubcf5\ud574\uc694", "#EE62A6", -150, 30, True),
    (T["meet2"] + 0.6, "Gracias", "#F2B25E", 160, 40, False),
    (T["meet2"] + 2.4, "\uace0\ub9c8\uc6cc\uc694", "#F2B25E", -170, 60, True),
    (T["bloom"] + 1.0, "Merci", "#F2B25E", 160, 50, False),
    (T["bloom"] + 3.0, "Obrigado", "#F2B25E", -150, 40, False),
]
SMALL_DUR = 6.0


def petal_rain(t):
    """Blessings falling as glowing petals: how strong the fall is (more as the blessings are given)."""
    v = 0.25 * ss(T["v1"], T["v1"] + 3, t) + 0.25 * ss(T["face1"], T["face1"] + 4, t) \
        + 0.3 * ss(T["fill1"] - 2, T["fill1"] + 6, t) + 0.2 * ss(T["bloom"], T["climax"], t)
    return v * (1 - ss(T["gather"], T["gather"] + 4, t))


# glowing carnations drifting among the clouds open in turn (on downbeats)
BLOOMS = [next_beat(x, True) for x in (T["face1"] + 1.0, T["c1"] + 2.0, T["fill1"], T["fruit1"], T["v2"],
                                       T["comp"] + 1.0, T["bloom"])]

SECTIONS = [(0.0, "Title card"), (10.0, "Clouds before sunrise"), (T["v1"] - 0.3, "Greeting over the clouds"),
            (T["e1"] - 0.3, "Encouragement"), (T["face1"] - 0.3, "Sunrise: rays through the clouds"),
            (T["c1"] - 0.3, "Consideration"), (T["fill1"] - 2.0, "Petals of blessing fall"),
            (T["inter"], "Kind words in many languages"), (T["v2"] - 0.3, "Passing it on"),
            (T["e2"] - 0.3, "Encouragement again"), (T["comp"] - 0.3, "Compliment"),
            (T["c2"] - 0.3, "Consideration again"), (T["bloom"] - 0.3, "Carnations bloom in the sky"),
            (T["gather"] - 0.3, "Gathering into the world"), (MUSIC, "Calm hold")]


def sunrise(t):
    """0 before dawn, 0.5 the sun's edge at the rooftops, 0.62 the sun clear (0:35.6), 1 full morning."""
    keys = [(0.0, 0.0), (10.0, 0.05), (T["v1"], 0.18), (T["e1"], 0.30), (T["pray1"], 0.42), (T["face1"], 0.62),
            (T["love1"], 0.68), (T["fill1"], 0.74), (T["inter"], 0.80), (T["v2"], 0.84), (T["comp"], 0.90),
            (T["bloom"], 0.95), (T["climax"], 1.0), (TOTAL, 1.0)]
    return stepped(t, keys, down=True, tau=0.4)


# camera: (time, position, look-at, lens mm, f-stop); a slow glide over the sea of clouds toward the sunrise,
# eased between keys, never still, landing on the music; up into the sky for the ending
CAM = [
    (0.0, (0.0, -1300.0, 150.0), (0.0, 600.0, 170.0), 30, 8.0),
    (10.0, (-20.0, -1150.0, 125.0), (30.0, 600.0, 140.0), 30, 6.0),
    (T["v1"], (-30.0, -1080.0, 112.0), (40.0, 600.0, 132.0), 32, 5.6),
    (T["e1"], (-10.0, -980.0, 104.0), (20.0, 600.0, 126.0), 34, 5.6),
    (T["face1"], (30.0, -860.0, 118.0), (-20.0, 600.0, 150.0), 30, 5.6),
    (T["c1"], (90.0, -760.0, 126.0), (-40.0, 600.0, 150.0), 30, 5.6),
    (T["fill1"], (60.0, -600.0, 96.0), (0.0, 600.0, 120.0), 28, 5.6),
    (T["inter"], (-60.0, -470.0, 150.0), (40.0, 600.0, 120.0), 26, 6.3),
    (T["inter"] + 6.0, (-120.0, -380.0, 190.0), (60.0, 600.0, 150.0), 26, 6.3),
    (T["v2"], (-80.0, -260.0, 128.0), (40.0, 700.0, 150.0), 30, 5.6),
    (T["e2"], (-20.0, -140.0, 110.0), (10.0, 700.0, 132.0), 34, 5.6),
    (T["comp"], (20.0, -40.0, 120.0), (0.0, 700.0, 150.0), 32, 5.6),
    (T["c2"], (90.0, 60.0, 124.0), (-30.0, 700.0, 150.0), 30, 5.6),
    (T["bloom"], (40.0, 200.0, 140.0), (0.0, 800.0, 170.0), 28, 6.3),
    (T["climax"], (0.0, 300.0, 210.0), (0.0, 900.0, 260.0), 28, 8.0),
    (T["gather"], (0.0, 380.0, 330.0), (0.0, 1000.0, 470.0), 30, 8.0),
    (MUSIC, (0.0, 420.0, 420.0), (0.0, 900.0, 700.0), 30, 8.0),
    (TOTAL, (0.0, 440.0, 460.0), (0.0, 900.0, 800.0), 30, 8.0),
]


def forward_point(t, ahead, side=0.0, up=0.0):
    """A point in the sky ahead of the camera at time t (where a word is placed so it is seen)."""
    p, l, _, _ = camera(t)
    d = [b - a for a, b in zip(p, l)]
    n = math.sqrt(sum(x * x for x in d)) or 1.0
    d = [x / n for x in d]
    rn = math.hypot(d[0], d[1]) or 1.0
    right = [d[1] / rn, -d[0] / rn, 0.0]
    return [p[i] + d[i] * ahead + right[i] * side + (up if i == 2 else 0.0) for i in range(3)]


def camera(t):
    for (ta, pa, la, fa, sa), (tb, pb, lb, fb, sb) in zip(CAM, CAM[1:]):
        if t <= tb:
            u = ss(ta, tb, t)
            p = [lerp(x, y, u) for x, y in zip(pa, pb)]
            l = [lerp(x, y, u) for x, y in zip(la, lb)]
            lens, fs = lerp(fa, fb, u), lerp(sa, sb, u)
            break
    else:
        p, l, lens, fs = list(CAM[-1][1]), list(CAM[-1][2]), CAM[-1][3], CAM[-1][4]
    # never still: a slow breathing drift
    p[0] += 6.0 * math.sin(2 * math.pi * t / 23.0)
    p[2] += 3.0 * math.sin(2 * math.pi * t / 17.0 + 0.4)
    l[0] += 8.0 * math.sin(2 * math.pi * t / 29.0 + 1.0)
    return p, l, lens, fs
