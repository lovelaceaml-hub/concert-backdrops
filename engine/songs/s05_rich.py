"""Song 05, God Bless You! (songbook 247): the rich full-length film, "The Paper Tree of Blessing".

Anthony, 2026-12-02: the morning's films "were made too simple. They need to really reflect the words of mother's
love, and they need to really match the song beats and sound with their movements and effects." His answers: keep
the approved paper-cut look of the 15 second style test but make it far richer (detail, depth, layers, motion,
story); imagery plus key words (the campaign's exact wording and colours, read at least 2.5 s, never over a
figure); music sync for everything (every beat, every drum hit, each instrument its own element, swells grow the
picture, sections change the scene, the big moments on the climaxes and key sung words); 1080p60 preview first.

The story (design: project-docs/designs/05 God Bless You!.md; rules: CREATIVE-RULES.md). Someone notices, chooses a
loving action, the other responds, and the light changes the world. Times come from the music sync of the concert
recording (engine/songs/s05_full_times.py; numbers only, the words stay in Drive) and the instrument measurements
(engine/songs/s05_react_data.npz, read by engine/music_react_s05.py).

  1 Pop-up morning     the paper world folds up on the beats, the title drops in, a seed of hope falls on the
                       last bar and a ring of peace crosses the lake as it lands.
  2 Noticing           hazy afternoon. A brother stands bowed on the left shore under a bundle and a grey rain
                       cloud. On the island a man in a long robe turns and sees him. Each sung blessing rains gold
                       hearts on the brother.
  3 Encouragement      the helper kneels and prays; the lake goes still. The words rise from his hands one by one
                       on the choir's notes; on the prayer a violet shawl crosses the water and settles on the
                       brother's shoulders; he lifts his head. A wave of peace; the words fly up to their heart.
  4 Bright face        the sun breaks through, the brother straightens and glows, doves and ribbons, the tree
                       surges on the downbeats, the cloud rolls away.
  5 Consideration      the helper walks to him on stepping stones that appear one per beat, each holding an
                       everyday kindness; a word of the question rises from each stone. He offers his hand, the
                       brother takes it, they lift the bundle together and it bursts into hearts on the downbeat.
                       Consideration's heart lights for the first time.
  6 Good fruit         the two walk back side by side; the brother fills with light from his feet up, rests his
                       hand on the trunk, and the tree blossoms note by note with the piano.
  7 Interlude          pull back; a wind of petals; the brother turns and notices a sister sitting alone on the
                       right shore, knees drawn up, under her own small cloud.
  8 Passing it on      the brother sends her the same gold blessing; a woman from the island joins them.
  9 Encouragement      all three kneel; this time the light comes down from above through their hands and lays
                       a shawl around the sister. She lifts her head.
 10 Respect            she begins to speak: halos of her voice travel to the three, who sit and turn to listen;
                       the lake falls perfectly still; the words are carried on her voice. Respect's heart lights.
 11 Consideration     two go to help, on two paths of stones twice as fast: the woman takes the sister's hands
                       and raises her, the brother takes her basket; it bursts into hearts. They walk back.
 12 Climax             Heavenly Mother's sheltering hands (sleeves only) above the tree; the fruits ripen in the
                       nine colours one per beat; on the loudest hit of the song the sun bursts behind the tree,
                       the hands open into light, a road of light rises, the far shores fill with people helping
                       each other, confetti on every cymbal.
 13 Rest               warm late afternoon; the four under the tree; the three words return to carry home; seeds
                       of light rest on the water; a calm 15 second hold that never goes dark.

Casting (CREATIVE-RULES.md): faceless paper figures, modest clothing (long robe, jacket and trousers, long dresses
and scarves); every touch is between the same gender: the man helps the brother, the woman helps the sister.
"""
import math

import numpy as np

import copy

import music_react_s05 as MR
import paper as PP
from paper import blob, circle, heart, hills, mix, rotate
from songs import s05_full_times as TM
from songs import s05_rich_cards as CARDS_ART

FPS = 30               # the cloud job sets OUT_FPS=60
HOLD = 15.0
MUSIC = TM.DURATION
TOTAL = round(MUSIC + HOLD, 3)
RECORDING = "05 God Bless You! (concert recording).m4a"
W, H = PP.W, PP.H
R = MR.React(fallback_times=TM)
V1, V2 = TM.VERSES

# the campaign's nine practices, exact colours and wording (engine/p3d/words.py)
PRACTICE = [
    ("Greeting", "#EA5A5E"), ("Gratitude", "#F2B25E"), ("Apology", "#F6CE46"),
    ("Inclusiveness", "#5ABA5A"), ("Concession", "#62B2FA"), ("Respect", "#667AF6"),
    ("Encouragement", "#9E6AF6"), ("Consideration", "#EE62A6"), ("Compliment", "#364E96"),
]
COLOR = dict(PRACTICE)
IDX = {n: i for i, (n, _) in enumerate(PRACTICE)}
PHRASE = {
    "Encouragement": ["“I’ll pray (or root) for you.", "Everything will go well.”"],
    "Respect": ["“I’d love to hear more", "about your thoughts.”"],
    "Consideration": ["“Can I give you a hand", "with anything?”"],
}
GREEN, SKY, GOLD, AMBER, NAVY, ROSE, BLUE = "#5ABA5A", "#62B2FA", "#F6CE46", "#F2B25E", "#364E96", "#EE62A6", "#667AF6"
VIOLET = "#9E6AF6"
CREAM, KRAFT, MOUNT, SKIN, WHITE = "#FFFBF2", "#C8935E", "#FFFDF6", "#F4DDC2", "#FFFFFF"
SERIF = PP.font("cormorant-garamond-latin-600-normal.ttf")
SERIF_B = PP.font("cormorant-garamond-latin-700-normal.ttf")
ITALIC = PP.font("cormorant-garamond-latin-600-italic.ttf")
LABEL = PP.font("jost-latin-500-normal.ttf")


# ================================================================= small tools

def ss(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


def back_out(u):
    u = min(max(u, 0.0), 1.0) - 1.0
    return 1.0 + 2.7 * u ** 3 + 1.7 * u ** 2


def pop(u):
    if u <= 0:
        return 0.0
    return max(0.0, 1.0 - math.exp(-6.0 * u) * math.cos(9.0 * u))


def rnd(i, k=0.0):
    v = math.sin(i * 12.9898 + k * 78.233 + 0.5) * 43758.5453
    return v - math.floor(v)


def window(t, a, b, fi=0.6, fo=0.6):
    return ss(a - fi, a, t) * (1.0 - ss(b, b + fo, t))


def snap(t, group="down", w=0.4):
    return R.nearest(group, t, w)


def next_beat(t, down=False):
    src = R.downs if down else R.beats
    i = int(np.searchsorted(src, t, side="left"))
    return float(src[min(i, len(src) - 1)])


def beats_from(a, n, every=1, down=False):
    src = R.downs if down else R.beats
    out = [float(x) for x in src[src >= a][::every][:n]]
    while len(out) < n:
        out.append((out[-1] if out else a) + 0.62 * every)
    return out


# ================================================================= the timeline (song time, seconds)

T = {}
T["seed"] = 13.92                                   # the seed lands on the downbeat that opens the song's story
T["b_in"] = V1["start"] - 0.8
T["notice"] = V1["bless1"]
T["e1_in"] = V1["hands"]
T["e1_cloak"] = V1["pray"]
T["e1_out"] = V1["face_line"] - 0.5
T["face"] = V1["face_line"]
T["love"] = V1["love"]
T["c1_in"] = V1["help"]
T["c1_take"] = V1["blessed"]
T["c1_burst"] = next_beat(V1["blessed"] + 1.6, down=True)
T["c1_out"] = 58.6
T["walk1"] = (55.3, V1["fill"])
T["fruit1"] = V1["fruit"]
T["inter"] = (V1["end"], V2["start"])
T["s_in"] = 77.0
T["v2"] = V2["start"]
T["e2_in"] = V2["hands"]
T["e2_shawl"] = V2["pray"]
T["e2_out"] = V2["face_line"] - 0.4
T["r_in"] = V2["face_line"]
T["r_out"] = V2["love"] - 0.2
T["c2_in"] = V2["help"]
T["c2_take"] = V2["blessed"]
T["c2_burst"] = next_beat(V2["blessed"] + 1.6, down=True)
T["c2_out"] = 128.4
T["walk2"] = (125.0, V2["fill"] - 0.3)
T["hands"] = V2["fill"]
# the climax: the loudest moment of the last verse, snapped to the measured drum hit nearest it
_c = R.curves.get("swell")
_peak = 140.5 if _c is None else (int(np.argmax(_c[13300:14800])) + 13300) / 100.0
T["climax"] = R.nearest("kick", _peak, 0.3, 0.3)
T["fruit2"] = V2["fruit"]
T["end"] = MUSIC
# Anthony's cards (2026-12-02): the title card at night, then the ending where the nine lights circle the Earth
# and the Earth becomes the emblem, settled before the calm hold
T["title"] = (0.8, 6.9)                    # the title assembles from star particles / dissolves back into them
T["dawn"] = 10.6                           # the night has become morning
T["earth"] = next_beat(V2["end"] - 0.6, down=True)          # the Earth appears as the music resolves
T["fold"] = next_beat(T["earth"] + 2.0, down=True)          # the island world folds flat on a downbeat
T["morph"] = float(R.downs[-1])                             # on the last downbeat the Earth becomes the emblem
T["done"] = T["morph"] + 1.6                                # the end card is whole (before the music ends)
CORNER = [(62.5, 71.0), (86.0, 94.0), (106.0, 113.5), (126.0, 131.5)]   # bottom left is free of action there

# story sections: start times (each looks different from the one before)
SECTIONS = [0.0, V1["start"] - 0.5, T["e1_in"] - 0.3, T["face"] - 0.3, T["c1_in"] - 0.3, T["walk1"][1] - 2.0,
            T["inter"][0], T["v2"] - 0.3, T["e2_in"] - 0.3, T["r_in"] - 0.3, T["c2_in"] - 0.3, T["hands"] - 0.3,
            T["earth"] - 0.3, T["done"] - 1.0]
NAMES = ["Title card and pop-up morning", "Noticing", "Encouragement", "Bright face", "Consideration", "Good fruit",
         "Interlude", "Passing it on", "Encouragement again", "Respect", "Consideration again", "Climax",
         "The nine lights circle the world", "End card"]


def section(t):
    return max(0, int(np.searchsorted(SECTIONS, t, side="right")) - 1)


# sky palettes per section: (top, middle, horizon, haze)
def _m(c, k, w="#ffffff"):
    return mix(c, w, k)


PALS = [
    (_m(AMBER, 0.80), _m(GOLD, 0.82), _m(GOLD, 0.66)),                    # pop-up morning, cream and gold
    (mix(_m(SKY, 0.55), "#9aa3b0", 0.35), _m("#c9d3dc", 0.30), _m(GOLD, 0.78)),   # hazy afternoon
    (mix(_m(SKY, 0.55), _m(VIOLET, 0.6), 0.45), _m(VIOLET, 0.84), _m(GOLD, 0.80)),   # violet stillness
    (_m(SKY, 0.30), _m(SKY, 0.64), _m(GOLD, 0.70)),                       # bright clear sun
    (_m(SKY, 0.42), _m(ROSE, 0.84), _m(AMBER, 0.72)),                     # rose warmth
    (_m(SKY, 0.40), _m(GREEN, 0.80), _m(GOLD, 0.62)),                     # green gold
    (_m(SKY, 0.48), _m(AMBER, 0.80), _m("#F7A88A", 0.55)),                # peach petal wind
    (_m(SKY, 0.26), _m(SKY, 0.62), _m(ROSE, 0.80)),                       # clear blossom blue
    (_m(VIOLET, 0.55), _m(VIOLET, 0.82), _m(GOLD, 0.78)),                 # lavender, light from above
    (_m(BLUE, 0.52), _m(BLUE, 0.80), _m("#F3E6D2", 0.10)),                # periwinkle stillness
    (_m(SKY, 0.36), _m("#F58C8C", 0.78), _m(AMBER, 0.66)),                # coral
    (_m(AMBER, 0.55), _m(GOLD, 0.62), _m(GOLD, 0.40)),                    # golden glory
    (_m(SKY, 0.40), _m(AMBER, 0.70), _m("#efd3a0", 0.15)),               # warm late afternoon (hand-off to 06)
    (_m(SKY, 0.55), _m(ROSE, 0.86), _m("#F7D9B0", 0.25)),                # the promo's pastel end card
]


def palette(t):
    i = section(t)
    a = PALS[i]
    if i + 1 < len(SECTIONS):
        b = PALS[i + 1]
        u = ss(SECTIONS[i + 1] - 2.2, SECTIONS[i + 1], t)
        return [x * (1 - u) + y * u for x, y in zip(a, b)]
    return list(a)


# ================================================================= camera and depth

# (time, x offset, y offset, zoom): the frame drifts, pushes and rises; near layers move more (parallax)
CAM = [
    (0.0, 0, -40, 1.00), (12.0, 0, 0, 1.00), (V1["start"], 120, -10, 1.08), (T["e1_in"], 230, -30, 1.16),
    (T["face"], 200, -20, 1.14), (T["c1_in"], 210, -25, 1.13), (T["c1_take"], 290, -40, 1.20), (T["walk1"][1], 60, -20, 1.10),
    (T["fruit1"], 0, -10, 1.12), (T["inter"][0] + 3, 0, 0, 1.00), (T["v2"], -130, -15, 1.08), (T["e2_in"], -170, -30, 1.13),
    (T["r_in"], -230, -40, 1.18), (T["c2_in"], -200, -30, 1.13), (T["c2_take"], -290, -40, 1.19), (T["walk2"][1], -20, -10, 1.06),
    (T["climax"] - 2.0, 0, 60, 1.04), (T["climax"] + 4.0, 0, 100, 1.06), (T["end"], 0, 20, 1.02), (TOTAL, 0, 0, 1.00),
]


def camera(t):
    for (ta, xa, ya, za), (tb, xb, yb, zb) in zip(CAM, CAM[1:]):
        if t <= tb:
            u = ss(ta, tb, t)
            x, y, z = xa + (xb - xa) * u, ya + (yb - ya) * u, za + (zb - za) * u
            break
    else:
        x, y, z = CAM[-1][1:]
    # a gentle living drift on top
    x += 10 * math.sin(2 * math.pi * t / 37.0)
    y += 4 * math.sin(2 * math.pi * t / 23.0 + 1.0)
    return x, y, z


class View:
    def __init__(self, t):
        self.ox, self.oy, self.z = camera(t)
        self.fold = None

    def folded(self, base, sy):
        """The same view with the paper folded flat toward the line y = base (sy 1 standing, 0 flat)."""
        v = copy.copy(self)
        v.fold = (base, sy) if sy < 0.999 else None
        return v

    def p(self, poly, d):
        """Moves design points as seen from the camera at depth d (0 sky ... 1 near shore, more for foreground)."""
        q = np.asarray(poly, np.float64)
        if self.fold is not None:
            q = q.copy()
            q[..., 1] = self.fold[0] + (q[..., 1] - self.fold[0]) * self.fold[1]
        z = 1.0 + (self.z - 1.0) * d
        out = (q - (960.0, 560.0)) * z + (960.0, 560.0)
        out[..., 0] += self.ox * d
        out[..., 1] += self.oy * d
        return out

    def pt(self, x, y, d):
        return self.p(np.array([[x, y]]), d)[0]

    def s(self, d):
        return 1.0 + (self.z - 1.0) * d


def lay(P, V, polys, color, d, **kw):
    if isinstance(polys, np.ndarray):
        polys = [polys]
    polys = [V.p(q, d) for q in polys if q is not None and len(q) > 2]
    if polys:
        P.layer(polys, color, **kw)


def glow(P, x, y, r, color, k):
    """Soft light added onto the paper (the luminous breath of a figure, a word, the sun)."""
    if k <= 0.003 or r <= 1:
        return
    s = P.k
    cx, cy, rr = x * s, y * s, r * s
    x0, x1 = int(max(cx - 2.5 * rr, 0)), int(min(cx + 2.5 * rr, P.w))
    y0, y1 = int(max(cy - 2.5 * rr, 0)), int(min(cy + 2.5 * rr, P.h))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    g = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * (0.6 * rr) ** 2)) * k
    c = PP.rgb(color) if isinstance(color, str) else np.asarray(color, np.float32)
    reg = P.img[y0:y1, x0:x1]
    reg[:] = reg + (c[None, None, :] * 1.05 - reg * 0.55) * g[..., None]


def ring(cx, cy, rx, ry, w, n=96):
    """A thin elliptical band (a ripple) as one polygon."""
    a = np.linspace(0, 2 * math.pi, n)
    o = np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)
    i = np.stack([cx + (rx - w) * np.cos(a[::-1]), cy + (ry - w * ry / max(rx, 1)) * np.sin(a[::-1])], 1)
    return np.concatenate([o, i])


def star4(cx, cy, r, rot=0.0):
    pts = []
    for k in range(8):
        a = rot + k * math.pi / 4
        rr = r if k % 2 == 0 else r * 0.28
        pts.append([cx + rr * math.cos(a), cy + rr * math.sin(a)])
    return np.array(pts)


def rrect(cx, cy, hw, hh, r=None):
    r = min(r if r is not None else min(hw, hh) * 0.35, hw, hh)
    a = np.linspace(0, math.pi / 2, 6)
    pts = []
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, 1.5 * math.pi)):
        ox, oy = cx + sx * (hw - r), cy + sy * (hh - r)
        for b in a:
            pts.append([ox + r * math.cos(a0 + b), oy + r * math.sin(a0 + b)])
    return np.array(pts)


def thick(p0, p1, w):
    """A paper strip from p0 to p1 of width w with rounded ends."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    return [np.array([[x0 + nx, y0 + ny], [x1 + nx, y1 + ny], [x1 - nx, y1 - ny], [x0 - nx, y0 - ny]]),
            circle(x0, y0, w / 2, n=16), circle(x1, y1, w / 2, n=16)]


def cloud(cx, cy, r):
    return [circle(cx - 1.1 * r, cy + 0.2 * r, 0.62 * r), circle(cx - 0.35 * r, cy - 0.25 * r, 0.82 * r),
            circle(cx + 0.55 * r, cy - 0.05 * r, 0.7 * r), circle(cx + 1.15 * r, cy + 0.25 * r, 0.5 * r),
            np.array([[cx - 1.5 * r, cy + 0.3 * r], [cx + 1.5 * r, cy + 0.3 * r], [cx + 1.5 * r, cy + 0.75 * r],
                      [cx - 1.5 * r, cy + 0.75 * r]])]


# ================================================================= the land

SHORE = 776.0                 # the far waterline
ISLAND = (960.0, 806.0, 240.0, 58.0)
TREE = (960.0, 790.0)
LSHORE_X, RSHORE_X = 420.0, 1500.0     # where the near shores end on the water
B_HOME = (250.0, 860.0)
S_HOME = (1700.0, 868.0)


def lshore():
    x = np.linspace(-320, LSHORE_X, 50)
    y = 842 - 22 * np.sin((x + 320) / (LSHORE_X + 320) * math.pi * 0.9) + 26 * ((x - 100) / 400) ** 2
    y = np.where(x > LSHORE_X - 60, y + (x - (LSHORE_X - 60)) * 0.9, y)
    return np.concatenate([np.stack([x, y], 1), [[LSHORE_X + 40, 900], [LSHORE_X + 40, 1400], [-320, 1400]]])


def rshore():
    x = np.linspace(RSHORE_X, W + 320, 50)
    y = 850 - 20 * np.sin((x - RSHORE_X) / (W + 320 - RSHORE_X) * math.pi * 0.9) + 20 * ((x - 1800) / 400) ** 2
    y = np.where(x < RSHORE_X + 60, y + (RSHORE_X + 60 - x) * 0.9, y)
    return np.concatenate([[[RSHORE_X - 40, 1400], [RSHORE_X - 40, 910]], np.stack([x, y], 1), [[W + 320, 1400]]])


# ================================================================= events derived from the music

PIANO = R.hits["piano"] if "piano" in R.hits else (np.zeros(0), np.zeros(0))
SNARE = R.hits.get("snare", (np.zeros(0), np.zeros(0)))
CYMB = R.hits.get("cymbal", (np.zeros(0), np.zeros(0)))
KICK = R.hits.get("kick", (np.zeros(0), np.zeros(0)))
HARP = R.hits.get("harp", (np.zeros(0), np.zeros(0)))
HIGH = R.hits.get("high", (np.zeros(0), np.zeros(0)))
CHOIR = R.hits.get("choir", (np.zeros(0), np.zeros(0)))

# the blessing words of the title hop when the blessing is sung
HOPS = [(V[b + "_words"][j], j) for V in (V1, V2) for b in ("bless1", "bless2") for j in range(3)]


def choir_times(a, n, gap=0.45, until=None):
    """n moments from a: the choir's own note starts where it sings, else the beats (for words that build)."""
    ts, _ = R.hits_in("choir", a, until or a + 8)
    cand = sorted(set([float(x) for x in ts] + [float(b) for b in R.beats[(R.beats >= a) & (R.beats < (until or a + 8))]]))
    out = []
    for x in cand:
        if not out or x - out[-1] >= gap:
            out.append(x)
        if len(out) == n:
            break
    while len(out) < n:
        out.append((out[-1] if out else a) + gap)
    return out


# stepping stones: (path, i, appears, x, y). One stone per beat; the helper steps onto each as it appears.
STONE_ICONS = ["bag", "papers", "bowl", "door", "table", "tissue", "bag", "papers"]


def _path(p0, p1, n, a, every=1):
    bt = beats_from(a, n, every)
    out = []
    for i in range(n):
        u = (i + 0.5) / n
        x = lerp(p0[0], p1[0], u)
        y = lerp(p0[1], p1[1], u) + 10 * math.sin(math.pi * u)
        out.append((bt[i], x, y))
    return out


PATH1 = _path((715, 824), (LSHORE_X + 20, 856), 5, T["c1_in"] + 0.2)
PATH2W = _path((1205, 826), (RSHORE_X - 10, 862), 5, T["c2_in"] + 0.1)
PATH2B = _path((1160, 862), (RSHORE_X - 50, 902), 5, T["c2_in"] + 0.4)
STONES = [("1", i, a, x, y) for i, (a, x, y) in enumerate(PATH1)] + \
         [("2w", i, a, x, y) for i, (a, x, y) in enumerate(PATH2W)] + \
         [("2b", i, a, x, y) for i, (a, x, y) in enumerate(PATH2B)]


def stones_alpha(path, t):
    if path == "1":
        return 1.0 - ss(T["walk1"][1] + 1.0, T["walk1"][1] + 3.0, t)
    return 1.0 - ss(T["walk2"][1] + 1.0, T["walk2"][1] + 3.0, t)


def on_path(path, t, start=None):
    """Where a walker stepping stone to stone is: lands on each stone on its beat (a small hop between).
    start = (time, x, y): where the walker sets off from, so the first step has no jump."""
    if start is not None:
        path = [start] + list(path)
    if t <= path[0][0]:
        return path[0][1], path[0][2], 0.0, 0.0
    for (a, x0, y0), (b, x1, y1) in zip(path, path[1:]):
        if t < b:
            u = ss(a + 0.05, b - 0.05, t)
            return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, math.sin(math.pi * u), u
    a, x, y = path[-1]
    return x, y, 0.0, 1.0


# ================================================================= the words (cards) and the garland of nine

# when each card's words arrive (one per choir note or beat), stays, and leaves to its heart in the garland
CARDS = [
    dict(name="Encouragement", t_in=T["e1_in"] + 0.3, t_out=T["e1_out"], mode="rise"),
    dict(name="Consideration", t_in=T["c1_in"] + 0.2, t_out=T["c1_out"], mode="stones1"),
    dict(name="Encouragement", t_in=T["e2_in"] + 0.3, t_out=T["e2_out"], mode="descend"),
    dict(name="Respect", t_in=T["r_in"] + 0.4, t_out=T["r_out"], mode="voice"),
    dict(name="Consideration", t_in=T["c2_in"] + 0.2, t_out=T["c2_out"], mode="ends"),
]
CARD_Y = (150.0, 222.0, 282.0)      # label, line 1, line 2 baselines
PH_SIZE = 50


def _words(name):
    return [w for line in PHRASE[name] for w in line.split(" ")]


for c in CARDS:
    n = len(_words(c["name"]))
    if c["mode"] == "stones1":
        st = [a for a, _, _ in PATH1]
        c["times"] = [st[min(i * len(st) // n, len(st) - 1)] + 0.12 * (i % max(1, n // len(st))) for i in range(n)]
    elif c["mode"] == "ends":
        st = sorted([a for a, _, _ in PATH2W] + [a for a, _, _ in PATH2B])
        order = []
        lo, hi = 0, n - 1
        while lo <= hi:
            order.append(lo)
            if hi != lo:
                order.append(hi)
            lo, hi = lo + 1, hi - 1
        tt = [0.0] * n
        for k, wi in enumerate(order):
            tt[wi] = st[min(k * len(st) // n, len(st) - 1)] + 0.1 * (k % 2)
        c["times"] = tt
    elif c["mode"] in ("rise", "descend"):     # two words on each beat (the choir sings them together)
        bt = beats_from(c["t_in"], (n + 1) // 2)
        c["times"] = [bt[i // 2] + 0.16 * (i % 2) for i in range(n)]
    else:
        c["times"] = choir_times(c["t_in"], n, gap=0.42, until=c["t_in"] + 6.0)
    c["whole"] = max(c["times"]) + 0.5
    c["fly"] = c["t_out"]
    c["arrive"] = c["t_out"] + 1.1
    assert c["t_out"] - c["whole"] >= 2.5, (c["name"], c["t_out"] - c["whole"])   # readable at least 2.5 s

LIT0 = {"Apology", "Inclusiveness", "Encouragement", "Compliment"}
LIGHT_AT = {"Consideration": CARDS[1]["arrive"], "Respect": CARDS[3]["arrive"]}
FLARES = [(c["arrive"], c["name"]) for c in CARDS]


def garland_pos(i):
    x = 640 + 80 * i
    return x, 58 + 30 * ((x - 960) / 320) ** 2


def draw_garland(P, t):
    a = ss(T["dawn"] - 1.5, T["dawn"], t) * (1 - ss(T["earth"] + 0.8, T["earth"] + 2.0, t))
    if a <= 0:
        return
    x = np.linspace(560, 1360, 60)
    y = 58 + 30 * ((x - 960) / 320) ** 2 - 14
    P.layer(np.concatenate([np.stack([x, y], 1), np.stack([x[::-1], y[::-1] + 2.5], 1)]), KRAFT, shadow=(2, 4, 3, 0.18),
            rim=0.0, alpha=a)
    for i, (n, col) in enumerate(PRACTICE):
        gx, gy = garland_pos(i)
        if t >= T["earth"] - 0.3 + 0.12 * i:     # this heart has left to circle the world
            continue
        lit = n in LIT0 or (n in LIGHT_AT and t >= LIGHT_AT[n])
        fl = 0.0
        for ft, fn in FLARES:
            if fn == n and t >= ft:
                fl = max(fl, math.exp(-(t - ft) / 0.6))
        b = R.beat(t) * (0.5 + 0.5 * (i % 2 == int(t * 1.6) % 2))
        size = 40 * (1 + 0.08 * b + 0.45 * fl) * (1 + 0.1 * ss(T["climax"], T["climax"] + 1, t) *
                                                     (1 - ss(T["end"], T["end"] + 3, t)))
        sw = 0.10 * math.sin(1.3 * t + i)
        P.layer(np.array([[gx - 1, gy - 14], [gx + 1, gy - 14], [gx + 1, gy - 8], [gx - 1, gy - 8]]), KRAFT, shadow=None,
                rim=0.0, alpha=a)
        if lit:
            if fl > 0.02:
                glow(P, gx, gy + 12, 60 * (1 + fl), col, 0.6 * fl)
                P.layer(ring(gx, gy + 12, 30 + 60 * (1 - fl), 30 + 60 * (1 - fl), 4), col, shadow=None, rim=0.0,
                        alpha=a * fl)
            P.layer(heart(gx, gy + 14, size, 1.0, sw), col, shadow=(3, 5, 4, 0.22), rim=0.45, alpha=a)
            P.layer(heart(gx - 4, gy + 10, size * 0.5, 1.0, sw), mix(col, WHITE, 0.45), shadow=None, rim=0.2, alpha=a)
        else:
            P.layer(heart(gx, gy + 14, size * 0.86, 1.0, sw), mix(col, CREAM, 0.80), shadow=(2, 3, 3, 0.12), rim=0.2,
                    alpha=a * 0.95)


def draw_card(P, c, t, src):
    """A practice: its paper ribbon label and the campaign's words, built word by word, then folded into a heart
    that flies up to its place in the garland."""
    name, col = c["name"], COLOR[c["name"]]
    if t < c["t_in"] - 0.4 or t > c["arrive"] + 0.1:
        return None
    fly = ss(c["fly"], c["arrive"], t)
    alpha = 1.0 - ss(c["fly"], c["fly"] + 0.5, t)
    # the ribbon label
    k = back_out((t - c["t_in"] + 0.4) / 0.6)
    lw = P.text_width(name.upper(), LABEL, 30) + 30 * 2 * 0.0
    spaced = "  ".join(name.upper())
    lw = P.text_width(spaced, LABEL, 24)
    hw, hh = lw / 2 + 40, 24
    cy = CARD_Y[0] - 9
    if alpha > 0 and k > 0:
        rib = np.array([[960 - hw * k, cy - hh], [960 + hw * k, cy - hh], [960 + hw * k - 16, cy], [960 + hw * k, cy + hh],
                        [960 - hw * k, cy + hh], [960 - hw * k + 16, cy]])
        P.layer(rib, col, shadow=(4, 6, 6, 0.24 * alpha), rim=0.35, alpha=alpha)
        if k > 0.9:
            P.text(spaced, LABEL, 24, (960, CARD_Y[0]), CREAM, shadow=None, alpha=alpha * ss(0.9, 1.0, k))
    # the words, each arriving from its source on its note
    words = _words(name)
    lines = [ln.split(" ") for ln in PHRASE[name]]
    gap = P.text_width(" ", ITALIC, PH_SIZE)
    slots = []
    for li, ws in enumerate(lines):
        wid = [P.text_width(w, ITALIC, PH_SIZE) for w in ws]
        x = 960 - (sum(wid) + gap * (len(ws) - 1)) / 2
        for w, ww in zip(ws, wid):
            slots.append((x + ww / 2, CARD_Y[1 + li]))
            x += ww + gap
    for i, (w, (sx, sy)) in enumerate(zip(words, slots)):
        ta = c["times"][i]
        u = ss(ta - 0.55, ta, t)
        if u <= 0 or alpha <= 0:
            continue
        fx, fy = src(i, t)
        e = 1 - (1 - u) ** 3
        x = lerp(fx, sx, e)
        y = lerp(fy, sy, e) - 30 * math.sin(math.pi * e) * (0 if c["mode"] == "descend" else 1)
        size = PH_SIZE * (0.45 + 0.55 * e) * (1 + 0.12 * math.exp(-max(t - ta, 0) / 0.18) * (t >= ta))
        if fly > 0:
            x, y = lerp(x, 960, fly), lerp(y, 230, fly)
        P.text(w, ITALIC, size, (x, y), col, backing=MOUNT, back_px=6, alpha=alpha * min(1, u * 2))
    # the folded heart flying to the garland
    if fly > 0:
        gx, gy = garland_pos(IDX[name])
        u = ss(c["fly"] + 0.3, c["arrive"], t)
        x, y = lerp(960, gx, u), lerp(230, gy + 14, u) - 80 * math.sin(math.pi * u)
        P.layer(heart(x, y, lerp(30, 42, u) * (0.4 + 0.6 * ss(c["fly"], c["fly"] + 0.4, t)), 1.0, 0.0), col,
                shadow=(4, 7, 6, 0.24), rim=0.45)
        glow(P, x, y, 60, col, 0.35 * (1 - u))
    return True


# ================================================================= paper people

def figure(P, V, d, x, y, h, f, pose, kind, alpha=1.0, glow_k=0.0, load=0.0, shawl=0.0, light=0.0, t=0.0):
    """A faceless paper person. kind: 'robe' (the helper, a long robe), 'man' (jacket and trousers),
    'dress' (long dress and scarf), 'dress2' (another long dress and scarf). f = +1 faces right, -1 left.
    pose: kneel, sit, bow (0..1), lean (radians), arms ((shoulder, elbow) for back and front arm), walk (stride 0..1)."""
    if alpha <= 0.01:
        return
    sc = V.s(d)
    X, Y = V.pt(x, y, d)
    h = h * sc
    kn, sit, bow = pose.get("kneel", 0.0), pose.get("sit", 0.0), pose.get("bow", 0.0)
    lean = pose.get("lean", 0.0)
    walk = pose.get("walk", 0.0)
    pal = dict(robe=(mix(AMBER, WHITE, 0.30), mix(AMBER, WHITE, 0.62), mix(KRAFT, "#000000", 0.35), None),
               man=(mix(SKY, "#203050", 0.30), mix(SKY, WHITE, 0.25), mix(KRAFT, "#000000", 0.45), mix(NAVY, WHITE, 0.15)),
               dress=(mix(ROSE, WHITE, 0.50), mix(ROSE, WHITE, 0.72), None, mix(CREAM, AMBER, 0.20)),
               dress2=(mix(GREEN, WHITE, 0.35), mix(GREEN, WHITE, 0.60), None, mix(GOLD, WHITE, 0.30)))[kind]
    body_c, sleeve_c, hair_c, extra_c = pal
    if light > 0:      # filled with light from the feet up: the paper itself warms toward gold
        body_c = mix(body_c, "#FFE39A", 0.62 * light)
        sleeve_c = mix(sleeve_c, "#FFEDB8", 0.62 * light)
        if extra_c is not None:
            extra_c = mix(extra_c, "#F2C46A", 0.5 * light)
    if glow_k > 0:
        glow(P, X, Y - 0.55 * h * (1 - 0.35 * kn - 0.45 * sit), 0.55 * h, mix(GOLD, WHITE, 0.4), glow_k)
    hip = np.array([X - f * 0.05 * h * kn + f * 0.04 * h * sit, Y - 0.47 * h * (1 - 0.45 * kn - 0.66 * sit)])
    a = lean + 0.55 * bow
    dv = np.array([f * math.sin(a), -math.cos(a)])
    sh = hip + dv * 0.30 * h
    nk = hip + dv * 0.335 * h
    hb = 0.5 * bow
    hd = hip + dv * 0.40 * h + np.array([f * 0.045 * h * hb, 0.03 * h * hb])
    perp = np.array([-dv[1], dv[0]])

    def arm(spec, back):
        s0, e0 = spec
        s1 = sh + perp * (0.0 if back else 0.0) + np.array([-f * 0.012 * h if back else f * 0.012 * h, 0])
        ua = s0 + a
        el = s1 + np.array([f * math.sin(ua), math.cos(ua)]) * 0.17 * h
        fa = ua + e0
        hand = el + np.array([f * math.sin(fa), math.cos(fa)]) * 0.155 * h
        return s1, el, hand

    swing = 0.35 * math.sin(walk * 2 * math.pi) if walk else 0.0
    armb = arm(pose.get("armb", (0.12 - swing, 0.15)), True)
    armf = arm(pose.get("armf", (0.12 + swing, 0.15)), False)
    sw = 0.058 * h

    def draw_arm(A, col, al):
        s1, el, hand = A
        P.layer(thick(s1, el, sw) + thick(el, hand, sw * 0.9), col, shadow=(2, 3, 3, 0.18), rim=0.25, alpha=al)
        P.layer(circle(hand[0], hand[1], 0.032 * h, n=18), SKIN, shadow=(1, 2, 2, 0.14), rim=0.2, alpha=al)

    draw_arm(armb, mix(sleeve_c, "#000000", 0.18), alpha)
    # legs (the man's trousers; the dresses and robe reach the ground)
    if kind == "man" and kn < 0.5 and sit < 0.5:
        for side in (-1, 1):
            st = 0.07 * h * math.sin(walk * 2 * math.pi) * side if walk else 0.0
            foot = np.array([X + side * 0.035 * h + f * st, Y])
            P.layer(thick(hip + np.array([side * 0.03 * h, 0]), foot, 0.07 * h), extra_c, shadow=(2, 3, 3, 0.18), rim=0.2,
                    alpha=alpha)
            P.layer(circle(foot[0] + f * 0.02 * h, Y - 0.01 * h, 0.03 * h, ry=0.018 * h), "#5a4636", shadow=None,
                    rim=0.0, alpha=alpha)
    # the garment
    sL, sR = sh - perp * 0.085 * h * f, sh + perp * 0.085 * h * f
    wsit = 0.0
    if kind == "man":
        hem_y = hip[1] + 0.20 * h * (1 - sit) * (1 - kn)
        hw = 0.115 * h
        hemL = np.array([hip[0] - hw, hem_y])
        hemR = np.array([hip[0] + hw, hem_y])
        body = [np.array([sL, sR, hemR, hemL])]
        if kn >= 0.5 or sit >= 0.5:     # kneeling or sitting: trousers folded under
            body.append(np.array([[hip[0] - 0.12 * h, hip[1] - 0.02 * h], [hip[0] + f * 0.22 * h, hip[1] - 0.02 * h - sit * 0.1 * h],
                                  [X + f * 0.24 * h, Y], [X - f * 0.16 * h, Y]]))
            P.layer(body[1], extra_c, shadow=(3, 4, 4, 0.18), rim=0.2, alpha=alpha)
            body = body[:1]
    else:
        flare = 0.20 if kind != "robe" else 0.16
        sway = 0.02 * h * math.sin(walk * 2 * math.pi) if walk else 0.0
        if kn > 0.45 or sit > 0.45:
            g = min(1.0, (max(kn, sit) - 0.45) / 0.55 * 0.6 + 0.4)
            back_pt = np.array([lerp(X - flare * h, X - f * 0.22 * h, g), Y])
            front_pt = np.array([lerp(X + flare * h, X + f * 0.26 * h, g), Y])
            knee = np.array([X + f * 0.20 * h, Y - (0.05 + 0.14 * sit) * h])
            pts = [sL, sR, front_pt, back_pt] if f > 0 else [sL, sR, back_pt, front_pt]
            body = [np.array([sL, sR, hip + np.array([f * 0.08 * h, 0]), hip - np.array([f * 0.08 * h, 0])]),
                    np.array([hip - np.array([0.10 * h, 0.02 * h]), hip + np.array([0.10 * h, -0.02 * h]),
                              knee, front_pt, back_pt])]
        else:
            body = [np.array([sL, sR, [X + flare * h + sway, Y], [X - flare * h + sway, Y]])]
    P.layer(body, body_c, shadow=(4, 6, 6, 0.22), rim=0.35, alpha=alpha)
    # a few folds of the fabric
    if kn < 0.3 and sit < 0.3 and kind != "man":
        for k in (-1, 1):
            P.layer(np.array([[hip[0] + k * 0.03 * h, hip[1]], [hip[0] + k * 0.035 * h + 2, hip[1]],
                              [X + k * 0.10 * h + 2, Y - 2], [X + k * 0.095 * h, Y - 2]]), mix(body_c, "#000000", 0.12),
                    shadow=None, rim=0.0, alpha=alpha * 0.8)
    if kind == "robe":
        P.layer(np.array([sL + (sR - sL) * 0.42, sL + (sR - sL) * 0.58, hip + np.array([0.01 * h, 0.06 * h]),
                          hip + np.array([-0.01 * h, 0.06 * h])]), mix(GOLD, WHITE, 0.2), shadow=None, rim=0.0,
                alpha=alpha)   # the stole
    if shawl > 0:      # Encouragement laid on the shoulders like a shawl
        sv = np.array([sL + (sL - sR) * 0.15 + np.array([0, -0.01 * h]), sR + (sR - sL) * 0.15 + np.array([0, -0.01 * h]),
                       sR + (sR - sL) * 0.1 + np.array([0, 0.13 * h]), hip + np.array([0, -0.06 * h]),
                       sL + (sL - sR) * 0.1 + np.array([0, 0.13 * h])])
        P.layer(sv, mix(VIOLET, WHITE, 0.35), shadow=(3, 5, 5, 0.22), rim=0.45, alpha=alpha * shawl)
    # the load: a grey bundle tied on the back
    if load > 0.01:
        bc = hip + dv * 0.24 * h - np.array([f * 0.11 * h, 0])
        r = 0.12 * h * load
        P.layer(rrect(bc[0], bc[1], r, r * 0.85, r * 0.3), mix("#8a8f98", WHITE, 0.15), shadow=(4, 6, 6, 0.25), rim=0.25,
                alpha=alpha)
        P.layer(thick((bc[0] - r, bc[1] - r * 0.2), (bc[0] + r, bc[1] - r * 0.2), 3) +
                thick((bc[0] - r, bc[1] + r * 0.3), (bc[0] + r, bc[1] + r * 0.3), 3), "#6b6f78", shadow=None,
                rim=0.0, alpha=alpha)
    # neck and head (no face)
    P.layer(thick(nk, hd, 0.05 * h)[:1], SKIN, shadow=None, rim=0.0, alpha=alpha)
    hr = 0.072 * h
    if kind in ("dress", "dress2"):
        P.layer([circle(hd[0] - f * 0.012 * h, hd[1] - 0.004 * h, hr * 1.28),
                 np.array([hd + np.array([-1.3 * hr, 0]), hd + np.array([1.3 * hr, 0]), sR + perp * f * 0.02 * h,
                           sL - perp * f * 0.02 * h])], extra_c, shadow=(3, 4, 4, 0.2), rim=0.35, alpha=alpha)
        P.layer(circle(hd[0] + f * 0.22 * hr, hd[1] + 0.06 * hr, hr * 0.86, ry=hr * 0.95), SKIN, shadow=None, rim=0.25,
                alpha=alpha)
    else:
        P.layer(circle(hd[0], hd[1], hr), SKIN, shadow=(2, 3, 3, 0.18), rim=0.3, alpha=alpha)
        P.layer([circle(hd[0] - f * 0.20 * hr, hd[1] - 0.30 * hr, hr * 0.90, ry=hr * 0.78)], hair_c, shadow=None,
                rim=0.2, alpha=alpha)
        P.layer(circle(hd[0] + f * 0.20 * hr, hd[1] + 0.12 * hr, hr * 0.82), SKIN, shadow=None, rim=0.0, alpha=alpha)
    draw_arm(armf, sleeve_c, alpha)
    return dict(head=hd, hands=(armb[2], armf[2]), chest=(sh + hip) / 2, feet=np.array([X, Y]), h=h)


# arm presets (shoulder angle from straight down toward the facing side, elbow bend)
DOWN = ((0.10, 0.15), (0.12, 0.15))
PRAY = ((0.70, 1.75), (0.75, 1.70))
REACH = ((0.30, 0.2), (1.35, 0.05))
LIFT = ((2.4, 0.2), (2.5, 0.15))
OPEN = ((2.2, 0.15), (1.9, 0.2))
CARRY = ((-0.6, 1.9), (-0.5, 1.9))
HUG_KNEES = ((0.05, 0.55), (0.10, 0.5))
HEART = ((0.10, 0.15), (0.6, 2.2))
TRUNK = ((0.15, 0.2), (1.1, 0.15))


def blend_arms(a, b, u):
    return tuple((lerp(a[i][0], b[i][0], u), lerp(a[i][1], b[i][1], u)) for i in range(2))


def keys(t, ks):
    """Interpolates numeric dicts between (time, dict) keys with smooth easing; a value not given at a key
    carries forward from the key before."""
    full, cur = [], {}
    for tk, d in ks:
        cur = dict(cur)
        cur.update(d)
        full.append((tk, cur))
    ks = full
    if t <= ks[0][0]:
        return dict(ks[0][1])
    for (ta, A), (tb, B) in zip(ks, ks[1:]):
        if t <= tb:
            u = ss(ta, tb, t)
            out = {}
            for k in set(A) | set(B):
                va, vb = A.get(k, B.get(k)), B.get(k, A.get(k))
                if isinstance(va, tuple):
                    out[k] = tuple(lerp(x, y, u) for x, y in zip(va, vb))
                else:
                    out[k] = lerp(va, vb, u)
            return out
    return dict(ks[-1][1])


# ----------------------------------------------------------------- the four people through the song

def along(pts, u):
    """The point a fraction u of the way along a polyline, by distance (an even walking pace)."""
    p = np.asarray(pts, float)
    seg = np.hypot(*np.diff(p, axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    d = u * cum[-1]
    i = min(int(np.searchsorted(cum, d, side="right")) - 1, len(seg) - 1)
    f = (d - cum[i]) / max(seg[i], 1e-9)
    return p[i, 0] + (p[i + 1, 0] - p[i, 0]) * f, p[i, 1] + (p[i + 1, 1] - p[i, 1]) * f


def _walk_between(t, a, b, p0, p1, stride=0.55):
    u = ss(a, b, t)
    x, y = lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u)
    moving = 0.0 < u < 1.0
    return x, y, ((t - a) / stride if moving else 0.0)


def brother(t):
    c1, b1 = T["c1_take"], T["c1_burst"]
    kf = [
        (T["b_in"], dict(x=B_HOME[0], y=B_HOME[1], f=1, bow=0.9, lean=0.05, load=1.0, glow=0.0, shawl=0.0, light=0.0,
                         armb=CARRY[0], armf=CARRY[1], kneel=0, sit=0, cloud=1.0)),
        (T["e1_cloak"] + 1.0, dict(bow=0.9, shawl=0.0, load=1.0, glow=0.0, cloud=1.0)),
        (T["e1_cloak"] + 3.0, dict(bow=0.35, shawl=1.0, load=0.85, glow=0.15, cloud=0.7)),
        (T["face"] + 1.5, dict(bow=0.0, lean=-0.06, load=0.75, glow=0.55, cloud=0.25, armb=DOWN[0], armf=HEART[1])),
        (T["love"] + 1.0, dict(bow=0.0, lean=0.0, load=0.7, glow=0.35, cloud=0.0, armb=DOWN[0], armf=DOWN[1])),
        (c1 - 1.2, dict(armb=DOWN[0], armf=DOWN[1])),
        (c1 - 0.1, dict(armb=DOWN[0], armf=REACH[1])),
        (c1 + 0.9, dict(armb=DOWN[0], armf=REACH[1], load=0.7)),
        (b1 - 0.2, dict(armb=LIFT[0], armf=LIFT[1], load=0.7)),
        (b1, dict(load=0.0, armb=OPEN[0], armf=OPEN[1], glow=0.8)),
        (T["walk1"][0], dict(armb=DOWN[0], armf=DOWN[1], glow=0.4, shawl=1.0)),
        (T["walk1"][1], dict(light=1.0, shawl=0.4, glow=0.5)),
        (T["fruit1"] - 1.0, dict(armb=DOWN[0], armf=TRUNK[1], glow=0.35)),
        (T["inter"][0] + 1, dict(armb=DOWN[0], armf=DOWN[1], f=1, shawl=0.0)),
        (T["v2"] + 2.0, dict(armb=DOWN[0], armf=DOWN[1])),
        (V2["bless1"] - 0.2, dict(armf=REACH[1])),
        (V2["bless2"] + 1.5, dict(armf=REACH[1])),
        (T["e2_in"] - 0.5, dict(armb=DOWN[0], armf=DOWN[1], kneel=0)),
        (T["e2_in"] + 0.8, dict(armb=PRAY[0], armf=PRAY[1], kneel=1.0, bow=0.25)),
        (T["e2_out"], dict(armb=PRAY[0], armf=PRAY[1], kneel=1.0, bow=0.25)),
        (T["r_in"] + 1.0, dict(armb=DOWN[0], armf=DOWN[1], kneel=0, sit=1.0, bow=0.1, lean=0.12)),
        (T["r_out"], dict(sit=1.0, lean=0.12, glow=0.6)),
        (T["c2_in"] + 0.6, dict(sit=0.0, kneel=0.0, lean=0.0, bow=0.0, glow=0.3)),
        (T["c2_take"] + 0.3, dict(armb=CARRY[0], armf=REACH[1])),
        (T["c2_burst"] - 0.2, dict(armb=LIFT[0], armf=LIFT[1])),
        (T["c2_burst"] + 0.3, dict(armb=OPEN[0], armf=OPEN[1], glow=0.8)),
        (T["walk2"][0], dict(armb=DOWN[0], armf=DOWN[1], glow=0.4)),
        (T["climax"] - 0.6, dict(armb=DOWN[0], armf=DOWN[1], bow=0.3, glow=0.4)),
        (T["climax"] + 0.4, dict(armb=OPEN[0], armf=OPEN[1], bow=0.0, lean=-0.08, glow=1.0)),
        (T["end"] - 1.0, dict(armb=DOWN[0], armf=DOWN[1], lean=0.0, glow=0.5)),
    ]
    p = keys(t, kf)
    walk = 0.0
    # where he is: home, then the walk back over the stones with the helper, then across the island
    x, y = B_HOME
    if t >= T["walk1"][0]:
        u = ss(T["walk1"][0], T["walk1"][1] - 1.0, t)
        pts = [(B_HOME[0], B_HOME[1])] + [(sx, sy + 6) for _, sx, sy in PATH1[::-1]] + [(850, 800)]
        x, y = along(pts, u)
        if 0 < u < 1:
            walk = (t - T["walk1"][0]) / 0.6
        p["f"] = 1
    if t >= T["inter"][0] + 2:
        x, y, walk2 = _walk_between(t, T["inter"][0] + 2, T["inter"][0] + 6, (850, 800), (1035, 798))
        walk = walk2 or walk
    if t >= T["c2_in"]:
        x, y, _, _ = on_path(PATH2B, t, (T["c2_in"], 1035.0, 798.0))
        walk = (t - T["c2_in"]) / 0.6 if t < PATH2B[-1][0] else 0.0
        y += 6
    if t >= T["walk2"][0]:
        u = ss(T["walk2"][0], T["walk2"][1], t)
        pts = [(PATH2B[-1][1], PATH2B[-1][2] + 6)] + [(sx, sy + 6) for _, sx, sy in PATH2B[::-1]] + [(1070, 800)]
        x, y = along(pts, u)
        if 0 < u < 1:
            walk = (t - T["walk2"][0]) / 0.6
            p["f"] = -1
        else:
            p["f"] = -1
    if T["inter"][0] + 6 <= t < T["walk2"][0]:
        p["f"] = 1
    p["x"], p["y"], p["walk"] = x, y, walk
    p["alpha"] = ss(T["b_in"], T["b_in"] + 0.8, t)
    return p


H_ISLAND = (1080.0, 796.0)


def helper(t):
    kf = [
        (T["seed"] + 0.5, dict(f=1, bow=0.1, kneel=0, sit=0, armb=DOWN[0], armf=DOWN[1], glow=0.25, lean=0)),
        (T["notice"] - 0.6, dict(f=1, bow=0.1)),
        (T["notice"] + 0.4, dict(f=-1, bow=0.0, lean=0.06)),
        (T["e1_in"] - 0.2, dict(f=-1, kneel=0, armb=DOWN[0], armf=DOWN[1], bow=0.0)),
        (T["e1_in"] + 1.2, dict(kneel=1.0, armb=PRAY[0], armf=PRAY[1], bow=0.3, glow=0.5)),
        (T["e1_cloak"], dict(kneel=1.0, armb=PRAY[0], armf=PRAY[1], bow=0.35, glow=0.8)),
        (T["e1_out"], dict(kneel=1.0, armb=PRAY[0], armf=PRAY[1], bow=0.3, glow=0.6)),
        (T["face"] + 1.5, dict(kneel=0.0, armb=DOWN[0], armf=DOWN[1], bow=0.0, glow=0.3)),
        (T["c1_in"] - 0.3, dict(kneel=0.0, armb=DOWN[0], armf=DOWN[1])),
        (T["c1_take"] - 0.6, dict(armb=DOWN[0], armf=REACH[1])),
        (T["c1_take"] + 0.9, dict(armb=DOWN[0], armf=REACH[1])),
        (T["c1_burst"] - 0.2, dict(armb=LIFT[0], armf=LIFT[1])),
        (T["c1_burst"] + 0.4, dict(armb=OPEN[0], armf=OPEN[1], glow=0.7)),
        (T["walk1"][0], dict(armb=DOWN[0], armf=DOWN[1], glow=0.3)),
        (T["e2_in"] - 0.4, dict(kneel=0, armb=DOWN[0], armf=DOWN[1], bow=0, f=1)),
        (T["e2_in"] + 1.0, dict(kneel=1.0, armb=PRAY[0], armf=PRAY[1], bow=0.3, glow=0.6)),
        (T["e2_out"], dict(kneel=1.0, armb=PRAY[0], armf=PRAY[1], bow=0.3, glow=0.6)),
        (T["r_in"] + 1.2, dict(kneel=0.0, sit=1.0, armb=DOWN[0], armf=DOWN[1], bow=0.1, lean=0.1)),
        (T["r_out"], dict(sit=1.0, lean=0.1, glow=0.6)),
        (T["c2_in"] + 0.8, dict(sit=0.0, lean=0.0, bow=0.0, armb=DOWN[0], armf=HEART[1], glow=0.4)),
        (T["walk2"][0], dict(armb=DOWN[0], armf=DOWN[1])),
        (T["climax"] - 0.6, dict(armb=DOWN[0], armf=DOWN[1], bow=0.3, glow=0.4)),
        (T["climax"] + 0.4, dict(armb=OPEN[0], armf=OPEN[1], bow=0.0, lean=-0.08, glow=1.0)),
        (T["end"] - 1.0, dict(armb=DOWN[0], armf=DOWN[1], lean=0.0, glow=0.5)),
    ]
    p = keys(t, kf)
    x, y = H_ISLAND
    walk = 0.0
    if t >= T["notice"] + 0.5:     # he walks to the island's edge, nearest the brother
        x, y, walk = _walk_between(t, T["notice"] + 0.6, T["e1_in"] - 0.4, H_ISLAND, (745, 812))
    if t >= T["c1_in"]:
        x, y, hop, _ = on_path(PATH1, t, (T["c1_in"], 745.0, 812.0))
        walk = (t - T["c1_in"]) / 0.6 if t < PATH1[-1][0] else 0.0
        if t >= PATH1[-1][0]:     # off the last stone onto the shore beside the brother
            x, y, w2 = _walk_between(t, PATH1[-1][0], PATH1[-1][0] + 0.9, (PATH1[-1][1], PATH1[-1][2]),
                                     (B_HOME[0] + 120, B_HOME[1] - 4))
            walk = w2
    if t >= T["walk1"][0]:
        u = ss(T["walk1"][0] + 0.3, T["walk1"][1] - 0.6, t)
        pts = [(B_HOME[0] + 120, B_HOME[1] - 4)] + [(sx, sy) for _, sx, sy in PATH1[::-1]] + [(1080, 800)]
        x, y = along(pts, u)
        walk = (t - T["walk1"][0]) / 0.6 if 0 < u < 1 else 0.0
        p["f"] = 1 if 0 < u < 1 else -1
    if t >= T["walk1"][1] + 2.0:
        x, y, w3 = _walk_between(t, T["inter"][0] + 2.5, T["inter"][0] + 6.5, (1080, 800), (1105, 800))
        walk = w3
        if t < T["e2_in"] - 0.4:
            p["f"] = 1 if 0 < walk else -1 if t < T["inter"][0] + 2.5 else 1
    if t >= T["walk2"][0]:
        x, y, w4 = _walk_between(t, T["walk2"][0], T["walk2"][0] + 3.0, (1105, 800), (1160, 802))
        p["f"] = -1
    p["x"], p["y"], p["walk"] = x, y, walk
    p["alpha"] = ss(T["seed"] + 0.2, T["seed"] + 1.2, t)
    return p


def sister(t):
    kf = [
        (T["s_in"], dict(f=-1, sit=1.0, kneel=0, bow=0.8, lean=0.1, armb=HUG_KNEES[0], armf=HUG_KNEES[1], glow=0.0,
                         shawl=0.0, load=0.0, cloud=1.0)),
        (T["e2_shawl"] + 0.6, dict(bow=0.8, shawl=0.0, cloud=1.0)),
        (T["e2_shawl"] + 2.6, dict(bow=0.2, shawl=1.0, glow=0.3, cloud=0.3)),
        (T["r_in"] + 0.8, dict(bow=0.0, lean=0.0, armb=DOWN[0], armf=HEART[1], glow=0.6, cloud=0.0)),
        (T["r_out"], dict(armb=DOWN[0], armf=DOWN[1], glow=0.5)),
        (T["c2_take"] - 0.6, dict(sit=1.0, armf=REACH[1], armb=DOWN[0])),
        (T["c2_take"] + 1.6, dict(sit=0.0, bow=0.0, armf=REACH[1], armb=DOWN[0])),
        (T["c2_burst"] + 0.4, dict(armb=OPEN[0], armf=OPEN[1], glow=0.9)),
        (T["walk2"][0], dict(armb=DOWN[0], armf=REACH[1], glow=0.5, shawl=0.6)),
        (T["climax"] - 0.6, dict(armb=DOWN[0], armf=DOWN[1], bow=0.3, glow=0.4)),
        (T["climax"] + 0.4, dict(armb=OPEN[0], armf=OPEN[1], bow=0.0, lean=-0.08, glow=1.0)),
        (T["end"] - 1.0, dict(armb=DOWN[0], armf=DOWN[1], lean=0.0, glow=0.5, shawl=0.3)),
    ]
    p = keys(t, kf)
    x, y = S_HOME
    walk = 0.0
    if t >= T["walk2"][0]:
        u = ss(T["walk2"][0], T["walk2"][1], t)
        pts = [S_HOME] + [(sx, sy) for _, sx, sy in PATH2W[::-1]] + [(1000 + 0, 802), (840, 806)]
        x, y = along(pts, u)
        if 0 < u < 1:
            walk = (t - T["walk2"][0]) / 0.6
        p["f"] = -1 if u < 1 else 1
    p["x"], p["y"], p["walk"] = x, y, walk
    p["alpha"] = ss(T["s_in"], T["s_in"] + 1.2, t)
    p["basket"] = 1.0 - ss(T["c2_take"] + 0.2, T["c2_take"] + 0.6, t)
    return p


W_ISLAND = (1165.0, 806.0)


def woman(t):
    tin = V2["bless2"] - 1.0
    kf = [
        (tin, dict(f=1, kneel=0, sit=0, bow=0.0, armb=DOWN[0], armf=DOWN[1], glow=0.2, lean=0.0)),
        (T["e2_in"] - 0.3, dict(kneel=0, armb=DOWN[0], armf=DOWN[1], bow=0.0)),
        (T["e2_in"] + 1.4, dict(kneel=1.0, armb=PRAY[0], armf=PRAY[1], bow=0.3, glow=0.6)),
        (T["e2_out"], dict(kneel=1.0, armb=PRAY[0], armf=PRAY[1], bow=0.3, glow=0.6)),
        (T["r_in"] + 1.4, dict(kneel=0.0, sit=1.0, armb=DOWN[0], armf=DOWN[1], bow=0.1, lean=0.1)),
        (T["r_out"], dict(sit=1.0, lean=0.1, glow=0.6)),
        (T["c2_in"] + 0.5, dict(sit=0.0, lean=0.0, bow=0.0, glow=0.3)),
        (T["c2_take"] - 0.6, dict(armb=DOWN[0], armf=REACH[1])),
        (T["c2_take"] + 1.6, dict(armb=DOWN[0], armf=REACH[1], lean=-0.1)),
        (T["c2_burst"] + 0.4, dict(armb=OPEN[0], armf=OPEN[1], glow=0.8, lean=0)),
        (T["walk2"][0], dict(armb=DOWN[0], armf=REACH[1], glow=0.4)),
        (T["climax"] - 0.6, dict(armb=DOWN[0], armf=DOWN[1], bow=0.3, glow=0.4)),
        (T["climax"] + 0.4, dict(armb=OPEN[0], armf=OPEN[1], bow=0.0, lean=-0.08, glow=1.0)),
        (T["end"] - 1.0, dict(armb=DOWN[0], armf=DOWN[1], lean=0.0, glow=0.5)),
    ]
    p = keys(t, kf)
    x, y, walk = _walk_between(t, tin, tin + 2.5, (1260, 812), W_ISLAND)
    if t >= T["c2_in"] - 0.6:
        x, y, _, _ = on_path(PATH2W, t, (T["c2_in"] - 0.6, W_ISLAND[0], W_ISLAND[1]))
        walk = (t - T["c2_in"] + 0.6) / 0.6 if t < PATH2W[-1][0] else 0.0
        if t >= PATH2W[-1][0]:
            x, y, w2 = _walk_between(t, PATH2W[-1][0], PATH2W[-1][0] + 0.9, (PATH2W[-1][1], PATH2W[-1][2]),
                                     (S_HOME[0] - 110, S_HOME[1] - 2))
            walk = w2
    if t >= T["walk2"][0]:
        u = ss(T["walk2"][0], T["walk2"][1], t)
        pts = [(S_HOME[0] - 110, S_HOME[1] - 2)] + [(sx, sy) for _, sx, sy in PATH2W[::-1]] + [(900, 800), (765, 808)]
        x, y = along(pts, u)
        if 0 < u < 1:
            walk = (t - T["walk2"][0]) / 0.6
        p["f"] = -1 if u < 1 else 1
    p["x"], p["y"], p["walk"] = x, y, walk
    p["alpha"] = ss(tin, tin + 1.0, t)
    return p


# ================================================================= the tree

def growth(t):
    """How grown the tree is (0 none, 1 full). It grows in surges right after the beats, more on the downbeats,
    following the story: a sprout at the seed, more with every practised word, full at the climax."""
    pts = [(T["seed"], 0.0), (T["seed"] + 1.2, 0.10), (T["e1_cloak"], 0.16), (T["face"] + 0.5, 0.30),
           (T["love"] + 1.0, 0.50), (T["c1_burst"] + 0.5, 0.62), (T["fruit1"], 0.78), (T["inter"][1], 0.88),
           (T["r_out"], 0.92), (T["c2_burst"], 0.96), (T["climax"], 1.0)]

    def g0(x):
        if x <= pts[0][0]:
            return 0.0
        for (a, ga), (b, gb) in zip(pts, pts[1:]):
            if x <= b:
                return lerp(ga, gb, (x - a) / (b - a))
        return 1.0
    i = int(np.searchsorted(R.beats, t, side="right")) - 1
    if i < 0:
        return g0(t)
    b0 = float(R.beats[i])
    b1 = float(R.beats[i + 1]) if i + 1 < len(R.beats) else b0 + 0.62
    u = 1 - math.exp(-max(t - b0, 0) / 0.09)
    return lerp(g0(b0), g0(b1), u)


def crown_geom(V, t, g, bt):
    bx, by = TREE
    cx = bx
    cy = by - 330 * g
    s = g * (1.0 + 0.02 * bt + 0.02 * R.hit("kick", t, 0.25, 0.35))
    sway = 0.012 * math.sin(0.9 * t) * (0.5 + R.env("low", t)) + 0.006 * math.sin(2.1 * t)
    return cx, cy, s, sway


def draw_tree(P, V, t, refl=False):
    g = growth(t)
    if g <= 0.005:
        return None
    bt = R.beat(t)
    bx, by = TREE
    cx, cy, s, sway = crown_geom(V, t, g, bt)
    d = 0.7
    col = lambda c: mix(mix(c, SKY, 0.45), "#000000", 0.08) if refl else c

    def F(poly):
        q = rotate(np.asarray(poly, float), bx, by, sway)
        if refl:
            q = q.copy()
            q[:, 1] = SHORE + 30 + (by - q[:, 1]) * 0.55
            q[:, 0] += 4 * math.sin(2 * t) * (1 - 0.9 * still(t))
        return q
    kw = dict(shadow=None, rim=0.0, alpha=0.40, grain=0.0) if refl else {}
    sy_, sx_ = max(g, 0.05), 0.4 + 0.6 * g
    trunk = np.array([[-36, 6], [-24, -110], [-18, -230], [-14, -310], [14, -310], [18, -230], [26, -110], [40, 6]], float)
    trunk[:, 0] = bx + trunk[:, 0] * sx_
    trunk[:, 1] = by + trunk[:, 1] * sy_
    polys = [F(trunk)]
    if g > 0.3:
        k = ss(0.3, 0.6, g)
        for (x0, y0, dx, dy, w) in ((-10, -230, -130, -110, 12), (10, -200, 140, -110, 12), (-4, -290, -40, -120, 9),
                                    (4, -270, 70, -140, 9)):
            a = (bx + x0 * sx_, by + y0 * sy_)
            b = (a[0] + dx * k * sx_, a[1] + dy * k * sy_)
            polys += [F(q) for q in thick(a, b, w * sx_)[:1]]
    lay(P, V, polys, col(KRAFT), d, **(kw or dict(shadow=(5, 8, 8, 0.24), rim=0.3)))
    if g < 0.08:
        # a sprout: two leaves
        k = ss(0.0, 0.08, g)
        lay(P, V, [F(circle(bx - 12 * k, by - 18 * k, 12 * k, ry=6 * k)), F(circle(bx + 12 * k, by - 22 * k, 12 * k, ry=6 * k))],
            col(GREEN), d, **(kw or dict(shadow=(2, 3, 3, 0.2))))
        return None
    back = F(blob(cx, cy, 310 * s, bumps=11, depth=0.10, ry=200 * s))
    mid = F(blob(cx, cy + 14 * s, 262 * s, bumps=9, depth=0.12, phase=0.7, ry=168 * s))
    lay(P, V, back, col(mix(GREEN, "#000000", 0.22)), d, **(kw or dict(shadow=(6, 10, 10, 0.26), rim=0.25)))
    lay(P, V, mid, col(GREEN), d, **(kw or dict(shadow=(5, 8, 8, 0.24), rim=0.35)))
    if refl:
        return None
    # front scallops: each pops out in its turn as the tree grows; leaves flutter with the high strings
    hi = R.env("high", t)
    fr = []
    spots = ((-180, -40, 62, 0.4), (-70, -120, 66, 1.1), (90, -110, 58, 2.0), (200, -20, 60, 0.8),
             (-120, 80, 56, 1.7), (120, 90, 54, 2.6), (0, 10, 50, 0.2), (-240, 50, 44, 1.3), (250, 60, 42, 0.5))
    for i, (ddx, ddy, r, ph) in enumerate(spots):
        k = pop((g - 0.35 - 0.05 * i) / 0.10) if g < 1.0 else 1.0
        if k > 0.01:
            fr.append(F(blob(cx + ddx * s, cy + ddy * s, r * s * k * (1 + 0.03 * math.sin(3 * t + i) * hi),
                             bumps=6, depth=0.16, phase=ph + 0.3 * hi * math.sin(5 * t + i))))
    if fr:
        lay(P, V, fr, mix(GREEN, WHITE, 0.30), d, shadow=(5, 8, 8, 0.22), rim=0.4)
    # leaves along the rim fluttering
    lv = []
    for i in range(18):
        a = i / 18 * 2 * math.pi + 0.2
        r0 = 300 * s * (1.02 + 0.05 * rnd(i))
        lx, ly = cx + r0 * math.cos(a), cy + 0.66 * r0 * math.sin(a)
        fl = 0.5 * math.sin(4 * t + 1.7 * i) * (0.3 + hi)
        lv.append(F(rotate(circle(lx, ly, 15 * s, ry=7 * s, n=14), lx, ly, a + fl)))
    lay(P, V, lv, mix(GREEN, "#2f6e2f", 0.4), d, shadow=(2, 3, 3, 0.18), rim=0.3)
    return dict(cx=cx, cy=cy, s=s, g=g, F=F)


# blossoms on the crown: one per piano note from the moment the brother is filled with light, each a little flower
# that opens on its note and, a while later, drops as a petal
BLOSSOM_SPOTS = [(-220, -30), (-150, -110), (-60, -150), (40, -140), (130, -100), (210, -40), (-190, 60), (-90, 30),
                 (0, -60), (100, 30), (190, 70), (-30, 100), (60, 110), (-120, -50), (150, -10), (-250, 20), (250, 10)]
BLOSSOMS = []
_pt, _ps = R.hits_in("piano", T["walk1"][1] - 1.0, T["inter"][1] + 4.0, 0.2)
for i, (bt_, st_) in enumerate(zip(_pt, _ps)):
    BLOSSOMS.append((float(bt_), i % len(BLOSSOM_SPOTS), float(st_), mix(PRACTICE[(i * 4) % 9][1], WHITE, 0.55)))
_pt2, _ps2 = R.hits_in("piano", T["v2"], T["hands"], 0.3)
for i, (bt_, st_) in enumerate(zip(_pt2, _ps2)):
    BLOSSOMS.append((float(bt_), (i * 7 + 3) % len(BLOSSOM_SPOTS), float(st_), mix(PRACTICE[(i * 2 + 1) % 9][1], WHITE, 0.6)))

# fruits: verse 1 bears hearts on the beats of the fruit line; at the climax all nine ripen one per beat
FRUIT_SPOTS = [(-190, -30), (-110, -120), (-20, -150), (80, -130), (170, -60), (-150, 60), (-40, 40), (70, 70),
               (190, 40)]
FRUIT1 = beats_from(T["fruit1"] - 0.2, 5, 1)
FRUIT2 = beats_from(T["hands"] + 1.0, 9, 1)


def draw_blossoms_fruit(P, V, t, tg):
    if tg is None:
        return
    F, cx, cy, s = tg["F"], tg["cx"], tg["cy"], tg["s"]
    for (bt_, si, st_, colr) in BLOSSOMS:
        u = t - bt_
        if u < 0 or u > 9.0:
            continue
        ox, oy = BLOSSOM_SPOTS[si]
        x, y = cx + ox * s, cy + oy * s
        k = pop(u / 0.4) * (0.7 + 0.5 * st_)
        if u < 5.0:
            petals = [circle(x + 9 * k * math.cos(a), y + 9 * k * math.sin(a), 7 * k, n=12)
                      for a in np.linspace(0, 2 * math.pi, 5, endpoint=False) + si]
            lay(P, V, [F(q) for q in petals], colr, 0.7, shadow=(2, 3, 3, 0.16), rim=0.3)
            lay(P, V, F(circle(x, y, 4.5 * k, n=10)), GOLD, 0.7, shadow=None, rim=0.0)
        else:          # it falls as a petal, turning, drifting with the breeze
            v = u - 5.0
            px = x + 40 * v + 18 * math.sin(2.2 * v + si)
            py = y + 50 * v + 8 * v * v
            if py > SHORE + 60:
                continue
            lay(P, V, F(rotate(circle(px, py, 9, ry=5, n=12), px, py, 2.5 * v + si)), colr, 0.7, shadow=(3, 6, 4, 0.15),
                rim=0.2, alpha=1 - ss(3.0, 4.0, v))
    # fruits
    out = []
    for k, bt_ in enumerate(FRUIT1):
        u = t - bt_
        if 0 <= u and t < T["inter"][0] + 3.0:
            ox, oy = FRUIT_SPOTS[(k * 2) % 9]
            out.append((cx + ox * s, cy + oy * s, pop(u / 0.5) * 40 * (1 - ss(T["inter"][0], T["inter"][0] + 3, t)),
                        mix(GOLD, WHITE, 0.2)))
    for k, bt_ in enumerate(FRUIT2):
        u = t - bt_
        if u >= 0:
            ox, oy = FRUIT_SPOTS[k]
            b = R.beat(t) * (k % 2 == int(t / 0.62) % 2)
            out.append((cx + ox * s, cy + oy * s, pop(u / 0.5) * 48 * (1 + 0.1 * b), PRACTICE[k][1]))
    for (x, y, size, colr) in out:
        if size > 1:
            P_ = F(heart(x, y, size, 1.0, 0.1 * math.sin(t + x)))
            lay(P, V, P_, colr, 0.7, shadow=(3, 5, 5, 0.25), rim=0.45)
            lay(P, V, F(heart(x - 0.1 * size, y - 0.08 * size, size * 0.5, 1.0, 0.0)), mix(colr, WHITE, 0.45), 0.7,
                shadow=None, rim=0.2)


# ================================================================= the water

def still(t):
    """How still the lake is: perfectly still during each prayer and during the listening (Respect)."""
    return max(window(t, T["e1_in"] + 0.8, T["e1_out"], 1.0, 1.5), window(t, T["e2_in"] + 0.8, T["e2_out"], 1.0, 1.0),
               window(t, T["r_in"] + 0.5, T["r_out"], 1.0, 1.0))


# waves of peace: (start, origin x, y, colour) each crossing the lake in about four seconds
PEACE = [(T["seed"], 960, 800, GOLD), (T["e1_out"] + 0.3, 960, 800, VIOLET), (T["c1_burst"], 360, 850, ROSE),
         (T["e2_out"] + 0.2, 1500, 850, VIOLET), (T["r_out"] + 0.2, 1500, 850, BLUE), (T["c2_burst"], 1600, 860, ROSE),
         (T["climax"], 960, 800, GOLD), (T["climax"] + 2.5, 960, 800, AMBER)]


def gold_mirror(t):
    """The water warms toward a golden mirror with each practised word (peace settles where love reaches)."""
    return sum(0.10 * ss(a, a + 4.0, t) for a, *_ in PEACE[1:]) + 0.0


def draw_water(P, V, t, pal):
    d = 0.7
    stl = still(t)
    gm = min(gold_mirror(t), 0.55)
    base = mix(mix(SKY, WHITE, 0.30), mix(GOLD, WHITE, 0.45), gm)
    lay(P, V, np.array([[-400, SHORE], [W + 400, SHORE], [W + 400, H + 400], [-400, H + 400]], float), base, d,
        shadow=(0, -3, 6, 0.12), rim=0.6)
    # the sky's light on the water (a mirror band under the horizon)
    lay(P, V, np.array([[-400, SHORE], [W + 400, SHORE], [W + 400, SHORE + 26], [-400, SHORE + 26]], float),
        mix(pal[2], WHITE, 0.2), d, shadow=None, rim=0.0, alpha=0.55)
    # shimmer strips: their sway follows the bass; they flatten when the lake is still
    amp = (3 + 9 * R.env("bass", t)) * (1 - 0.92 * stl)
    for k, (yy, sp, ph) in enumerate(((824, 16, 0.0), (868, -11, 1.3), (918, 9, 2.1), (972, -7, 0.7), (1030, 6, 1.9))):
        x = np.linspace(-500, W + 500, 150)
        off = (sp * t) % 200 - 100
        top = yy + amp * np.sin((x + off) / 85 + ph + 0.7 * t)
        lay(P, V, np.concatenate([np.stack([x + off, top], 1), np.stack([x[::-1] + off, top[::-1] + 4 + 2 * k], 1)]),
            mix(SKY, WHITE, 0.70 + 0.2 * gm), d, shadow=None, rim=0.0, alpha=0.75)
    # ripples from the island on each downbeat (and each strong kick), hushed in the stillness
    rings = []
    i = int(np.searchsorted(R.downs, t, side="right"))
    for db in R.downs[max(0, i - 3):i]:
        u = t - db
        if 0 <= u < 2.6:
            rr = 60 + 170 * u
            rings.append((960, 806, rr, 0.30 * (1 - u / 2.6) * (1 - stl)))
    for (a, ox, oy, colr) in PEACE:
        u = t - a
        if 0 <= u < 4.5:
            rr = 30 + 520 * (1 - math.exp(-u / 1.4)) + 120 * u
            lay(P, V, ring(ox, oy, rr, rr * 0.16, 7 + 6 * (1 - u / 4.5)), mix(colr, WHITE, 0.25), d, shadow=None,
                rim=0.0, alpha=0.9 * (1 - u / 4.5))
            lay(P, V, circle(ox, oy, rr * 0.98, ry=rr * 0.155, n=80), mix(colr, WHITE, 0.6), d, shadow=None, rim=0.0,
                alpha=0.22 * (1 - u / 4.5))
    for (cx, cy, rr, al) in rings:
        lay(P, V, ring(cx, cy, rr, rr * 0.17, 4), WHITE, d, shadow=None, rim=0.0, alpha=al)


def glint_xy(m, grp):
    """Where a glint sits: always on open water (never under the island, the shores or the tree's reflection)."""
    k = 3 if grp == "cymbal" else 5
    u, v = rnd(m, k), rnd(m, 4)
    th = (CYMB if grp == "cymbal" else HARP)[0][m]
    # on the water away from the people's paths: the right water in verse 1, the left water in verse 2
    if th < T["inter"][0]:
        u = 0.5 + 0.5 * u
    elif th < T["hands"]:
        u = 0.5 * u
    if u < 0.5:     # left water, between the left shore and the island
        gx = lerp(470, 700, u / 0.5)
    else:           # right water, between the island and the right shore
        gx = lerp(1220, 1450, (u - 0.5) / 0.5)
    return gx, SHORE + 40 + v * 150


def draw_glints(P, V, t):
    """One paper star flashing on the lake per cymbal hit (and per bright harp note)."""
    d = 0.7
    for grp, (ts, st) in (("cymbal", CYMB), ("harp", HARP)):
        if len(ts) == 0:
            continue
        j = int(np.searchsorted(ts, t, side="right"))
        for m in range(max(0, j - 6), j):
            u = t - math.ceil(ts[m] * 60 - 1e-6) / 60
            if u < 0 or u > 0.9 or (grp == "harp" and st[m] < 0.5):
                continue
            gx, gy = glint_xy(m, grp)
            r = (26 if grp == "cymbal" else 14) * math.exp(-u / 0.3) * (0.6 + 0.6 * st[m])
            lay(P, V, star4(gx, gy, r, 0.3 * u), WHITE, d, shadow=None, rim=0.0, alpha=1 - u / 0.9)
            glow(P, *V.pt(gx, gy, d), r * 2.2, mix(GOLD, WHITE, 0.6), 0.45 * math.exp(-u / 0.25))


# ================================================================= the sky

def draw_sun(P, V, t, pal):
    d = 0.08
    loud = R.curve("swell", t)
    kick = R.hit("kick", t, 0.28, 0.3)
    sx, sy = 1560.0, 250.0 - 420.0 * (1 - ss(T["dawn"] - 3.5, T["dawn"] + 1.5, t))
    gx, gy = V.pt(sx, sy, d)
    glow(P, gx, gy, 260 + 80 * loud, mix(GOLD, WHITE, 0.6), 0.25 + 0.25 * loud)
    n = 16
    rot = 0.05 * t + 0.12 * R.env("high", t)
    rays = []
    for k in range(n):
        a = k * 2 * math.pi / n + rot
        L = 165 + 40 * loud + 32 * kick + (14 if k % 2 else 0) + 10 * R.beat(t)
        a1, a2 = a - 0.08, a + 0.08
        rays.append(np.array([[sx + 92 * math.cos(a1), sy + 92 * math.sin(a1)], [sx + L * math.cos(a), sy + L * math.sin(a)],
                              [sx + 92 * math.cos(a2), sy + 92 * math.sin(a2)]]))
    lay(P, V, rays, mix(GOLD, WHITE, 0.45), d, shadow=(3, 5, 5, 0.12), rim=0.2)
    lay(P, V, circle(sx, sy, 98 + 6 * kick + 4 * loud), mix(AMBER, WHITE, 0.18), d, shadow=(4, 6, 7, 0.18))
    lay(P, V, circle(sx, sy, 72 + 5 * kick), mix(GOLD, WHITE, 0.30), d, shadow=(2, 3, 4, 0.12))


def draw_clouds(P, V, t):
    lo = R.env("low", t)
    for j, (cx, cy, r, v, dd) in enumerate(((260, 300, 62, 7.0, 0.12), (1260, 345, 44, 5.0, 0.15), (430, 470, 38, -4.0, 0.2),
                                            (1800, 470, 50, -6.0, 0.2), (720, 250, 34, 3.0, 0.1))):
        x = (cx + v * t + 400) % (W + 800) - 400
        k = ss(T["dawn"] - 2.5 + 0.3 * j, T["dawn"] - 1.3 + 0.3 * j, t)
        puff = 1.0 + 0.06 * lo + 0.03 * math.sin(0.7 * t + j)
        lay(P, V, cloud(x + (1 - k) * (-600 if v > 0 else 600), cy, r * puff), CREAM, dd, shadow=(4, 7, 8, 0.15), rim=0.0,
            alpha=k)


def draw_rain_cloud(P, V, t, cx, cy, k, seed):
    """A small grey paper cloud with paper rain (the hard day), thinning and drifting away as k falls."""
    if k <= 0.01:
        return
    drift = (1 - k) * -260 if seed == 0 else (1 - k) * 260
    x = cx + drift + 8 * math.sin(0.8 * t + seed)
    lay(P, V, cloud(x, cy, 46), mix("#8a93a3", WHITE, 0.2 + 0.4 * (1 - k)), 0.75, shadow=(4, 7, 8, 0.2), rim=0.1,
        alpha=k)
    dens = int(10 + 10 * R.env("low", t))
    drops = []
    for i in range(dens):
        ph = (t * 1.4 + rnd(i, seed)) % 1.0
        dx = x - 60 + 120 * rnd(i, seed + 7)
        dy = cy + 30 + ph * 150
        drops += thick((dx, dy), (dx - 3, dy + 14), 3)[:1]
    lay(P, V, drops, mix("#7d8ba0", WHITE, 0.3), 0.75, shadow=None, rim=0.0, alpha=0.8 * k)


def draw_ribbons(P, V, t):
    """Two paper streamers in the sky that wave with the middle strings (violas, violins, horns)."""
    a = max(window(t, T["face"] + 0.5, T["c1_in"], 1.5, 1.5), window(t, T["inter"][0], T["inter"][1], 1.5, 1.5),
            window(t, T["climax"] - 1.0, T["earth"] + 1.0, 1.0, 2.0))
    if a <= 0.01:
        return
    m = R.env("mid", t)
    for k, (y0, col, ph) in enumerate(((330, mix(ROSE, WHITE, 0.45), 0.0), (400, mix(VIOLET, WHITE, 0.5), 1.7))):
        x = np.linspace(-200, W + 200, 120)
        amp = 14 + 46 * m
        y = y0 + amp * np.sin(x / 210 - 1.3 * t + ph) + 10 * np.sin(x / 90 + 2.1 * t)
        w = 9 + 5 * np.sin(x / 140 + t)
        lay(P, V, np.concatenate([np.stack([x, y], 1), np.stack([x[::-1], (y + w)[::-1]], 1)]), col, 0.15,
            shadow=(4, 8, 8, 0.14), rim=0.3, alpha=a)


def draw_doves(P, V, t):
    hi = R.env("high", t)
    flights = [(T["face"] + 0.6, 1), (T["face"] + 1.6, 1), (T["c1_burst"], -1), (T["inter"][0] + 1, 1),
               (T["r_out"] + 0.3, -1), (T["climax"] - 0.2, 1), (T["climax"] + 0.6, -1), (T["climax"] + 1.4, 1)]
    for k, (t0, dirn) in enumerate(flights):
        u = (t - t0) / 8.0
        if not 0 <= u <= 1:
            continue
        x = -150 + (W + 300) * u if dirn > 0 else W + 150 - (W + 300) * u
        y = 380 + (k % 3) * 40 - 90 * math.sin(math.pi * u)
        f = math.sin(2 * math.pi * (2.0 + 2.5 * hi) * t + k)
        dd = 0.3
        body = circle(x, y, 28, ry=12)
        head = circle(x + dirn * 28, y - 8, 10)
        tail = np.array([[x - dirn * 24, y - 2], [x - dirn * 52, y - 14], [x - dirn * 48, y + 9]])
        lay(P, V, [body, head, tail], WHITE, dd, shadow=(6, 12, 9, 0.16), rim=0.2)
        lay(P, V, np.array([[x - dirn * 8, y - 4], [x + dirn * 12, y - 4], [x - dirn * 2, y - 4 - 44 * f],
                            [x - dirn * 28, y - 4 - 38 * f]]), mix(SKY, WHITE, 0.72), dd, shadow=(3, 5, 4, 0.12), rim=0.3)


def draw_butterflies(P, V, t):
    """Butterflies over the banks: their wings beat with the high strings."""
    hi = R.env("high", t)
    a = ss(T["face"], T["face"] + 2, t)
    if a <= 0:
        return
    for k in range(4):
        cols = [ROSE, GOLD, VIOLET, SKY][k]
        x = 200 + 1520 * ((0.03 * t * (1 + 0.3 * k) + rnd(k, 2)) % 1.0)
        y = 900 - 60 * k % 120 + 30 * math.sin(1.3 * t + k) - 40 * math.sin(0.4 * t + k)
        fl = abs(math.sin(2 * math.pi * (3.0 + 6 * hi) * t + k))
        w = 18 * (0.25 + 0.75 * fl)
        lay(P, V, [circle(x - w * 0.6, y - 6, w * 0.6 + 2, ry=11), circle(x + w * 0.6, y - 6, w * 0.6 + 2, ry=11),
                   circle(x - w * 0.45, y + 7, w * 0.45 + 1, ry=7), circle(x + w * 0.45, y + 7, w * 0.45 + 1, ry=7)],
            mix(cols, WHITE, 0.25), 1.05, shadow=(3, 6, 5, 0.15), rim=0.3, alpha=a)
        lay(P, V, circle(x, y, 3, ry=11), NAVY, 1.05, shadow=None, rim=0.0, alpha=a)


def draw_pollen(P, V, t, pal):
    """Pollen of light: always drifting; brighter and denser with the harp and the swell; it falls like
    blessing in the loud passages and rises in the soft ones."""
    loud = R.curve("swell", t)
    hp = R.env("harp", t)
    n = int(40 + 50 * loud)
    dots, dots2 = [], []
    vy = lerp(-14, 22, loud)
    for i in range(n):
        x = (rnd(i, 1) * (W + 200) + 9 * t * (0.5 + rnd(i, 2)) + 20 * math.sin(0.5 * t + i)) % (W + 200) - 100
        y = (rnd(i, 3) * 820 + vy * t * (0.5 + rnd(i, 4))) % 820 + 60
        r = 2.2 + 2.8 * rnd(i, 5) + 2.2 * hp * (i % 3 == 0)
        (dots if i % 2 else dots2).append(circle(x, y, r, n=10))
    P.layer(dots, mix(GOLD, WHITE, 0.55), shadow=(1, 2, 2, 0.12), rim=0.0, alpha=0.9)
    P.layer(dots2, WHITE, shadow=(1, 2, 2, 0.10), rim=0.0, alpha=0.85)


def draw_far_people(P, V, t):
    """At the climax, the far shores fill with small paper people: pairs and families helping each other."""
    a = ss(T["climax"] - 0.2, T["climax"] + 0.2, t) * (1 - ss(T["fold"] - 0.5, T["fold"] + 0.8, t))
    if a <= 0:
        return
    groups = []
    for k in range(26):
        x = 80 + k * 68 + 20 * rnd(k, 9)
        if 720 < x < 1200:
            continue
        tk = R.downs[(R.downs >= T["climax"])]
        t0 = (float(tk[min(k // 4, len(tk) - 1)]) if len(tk) else T["climax"]) if k % 3 else T["climax"]
        k2 = pop((t - t0) / 0.5)
        if k2 <= 0:
            continue
        y = 724 + 14 * math.sin(x / 300) + (5 if k % 2 else 0)
        hh = 40 * k2
        cols = PRACTICE[k % 9][1]
        bob = 2 * R.beat(t)
        for j in range(2 + (k % 3 == 0)):
            px = x + j * 15
            hgt = hh * (0.62 if j == 2 else 1.0)
            groups.append((px, y - bob * (j % 2), hgt, cols))
    for (px, y, hgt, cols) in groups:
        lay(P, V, [np.array([[px - 0.17 * hgt, y], [px + 0.17 * hgt, y], [px + 0.08 * hgt, y - 0.62 * hgt],
                             [px - 0.08 * hgt, y - 0.62 * hgt]]), circle(px, y - 0.74 * hgt, 0.11 * hgt, n=12)],
            mix(cols, WHITE, 0.35), 0.35, shadow=(2, 3, 3, 0.15), rim=0.3, alpha=a)
    for (px, y, hgt, cols) in groups[::5]:
        glow(P, *V.pt(px, y - hgt * 0.5, 0.35), 30, mix(GOLD, WHITE, 0.5), 0.25 * a)


def _bez(p0, p1, p2, n=30):
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 2 * np.array(p0) + 2 * (1 - u) * u * np.array(p1) + u ** 2 * np.array(p2)


def _tube(c, w0, w1):
    d = np.gradient(c, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    w = np.linspace(w0, w1, len(c))[:, None] / 2
    return np.concatenate([c + nrm * w, (c - nrm * w)[::-1]])


def draw_mother_hands(P, V, t, tg):
    """Heavenly Mother's sheltering hands (robed sleeves only, no figure): they come down over the tree on the
    prayer for beautiful fruit, shelter it without touching, and at the climax open upward and become the light."""
    a = ss(T["hands"], T["hands"] + 2.5, t) * (1 - ss(T["climax"] + 0.3, T["climax"] + 2.6, t))
    if a <= 0.01:
        return
    op = ss(T["climax"] - 0.3, T["climax"] + 1.4, t)
    come = ss(T["hands"], T["hands"] + 3.0, t)
    ch = R.env("choir", t)
    breathe = 5 * math.sin(1.1 * t) + 6 * ch
    cy = (tg["cy"] if tg else 470) - 230
    for side in (-1, 1):
        hx = 960 + side * (215 + 70 * op)
        hy = cy + 40 * (1 - come) - 70 * op + breathe
        start = (960 + side * 1080, cy - 60)
        ctrl = (960 + side * 620, cy - 150)
        c = _bez(start, ctrl, (hx + side * 52, hy - 8))
        sleeve = _tube(c, 170, 74)
        lay(P, V, sleeve, mix(CREAM, GOLD, 0.10), 0.3, shadow=(6, 10, 14, 0.16), rim=0.5, alpha=a)
        # soft folds of the sleeve
        for k in (0.3, 0.55):
            fc = _bez((start[0] + side * 30 * k, start[1]), (ctrl[0] - side * 20, ctrl[1] + 30 * k),
                      (hx + side * (60 + 30 * k), hy + 4))
            lay(P, V, _tube(fc, 7, 3), mix(GOLD, CREAM, 0.55), 0.3, shadow=None, rim=0.0, alpha=a * 0.8)
        cuff = _tube(_bez((hx + side * 62, hy - 48), (hx + side * 46, hy - 12), (hx + side * 54, hy + 36), 12), 20, 20)
        lay(P, V, cuff, mix(GOLD, WHITE, 0.25), 0.3, shadow=(2, 3, 3, 0.15), rim=0.4, alpha=a)
        # the hand: a gently cupped palm, fingers turned toward the tree (palm up when it opens)
        ang = side * (0.35 - 1.9 * op)
        palm = rotate(circle(hx, hy, 40, ry=26, n=30), hx, hy, ang)
        fingers = [rotate(circle(hx - side * (36 + 8 * j), hy + 10 + 7 * j - 8, 24 - 2 * j, ry=8, n=18), hx, hy, ang)
                   for j in range(4)]
        thumb = rotate(circle(hx - side * 18, hy - 22, 20, ry=8, n=16), hx, hy, ang - side * 0.7)
        gx, gy = V.pt(hx - side * 30, hy, 0.3)
        glow(P, gx, gy, 90, mix(GOLD, WHITE, 0.6), (0.12 + 0.18 * ch + 0.5 * op) * a)
        lay(P, V, [palm, thumb] + fingers, mix(GOLD, WHITE, 0.35), 0.3, shadow=(4, 6, 6, 0.2), rim=0.45, alpha=a)
        lay(P, V, [rotate(circle(hx, hy, 34, ry=20, n=30), hx, hy, ang)], SKIN, 0.3, shadow=None, rim=0.3, alpha=a)


def draw_burst(P, V, t, tg):
    """The climax: the sun breaks through behind the tree in a paper fan of rays, the road of light rises."""
    k = ss(T["climax"] - 0.05, T["climax"] + 0.25, t) * (1 - ss(T["earth"] - 0.5, T["fold"] + 0.5, t))
    if k <= 0:
        return
    loud = R.curve("loud", t)
    kick = R.hit("kick", t, 0.3, 0.3)
    cx, cy = V.pt(960, 440 if tg is None else tg["cy"] - 40, 0.5)
    n = 22
    rays_a, rays_b = [], []
    for i in range(n):
        a = i * 2 * math.pi / n + 0.04 * t
        L = (900 + 300 * loud + 140 * kick) * k
        w = 0.07
        q = np.array([[cx + 40 * math.cos(a - w), cy + 40 * math.sin(a - w)], [cx + L * math.cos(a - w * 1.6), cy + L * math.sin(a - w * 1.6)],
                      [cx + L * math.cos(a + w * 1.6), cy + L * math.sin(a + w * 1.6)], [cx + 40 * math.cos(a + w), cy + 40 * math.sin(a + w)]])
        (rays_a if i % 2 else rays_b).append(q)
    P.layer(rays_a, mix(GOLD, WHITE, 0.55), shadow=(3, 5, 6, 0.08), rim=0.2, alpha=0.75 * k)
    P.layer(rays_b, mix(AMBER, WHITE, 0.55), shadow=(3, 5, 6, 0.08), rim=0.2, alpha=0.6 * k)
    flash = math.exp(-max(t - math.ceil(T["climax"] * 60 - 1e-6) / 60, 0.0) / 0.35)
    glow(P, cx, cy, 360 * k + 260 * flash, mix(GOLD, WHITE, 0.7), 0.7 * k + 0.6 * flash)
    P.layer(circle(cx, cy, 120 * k + 10 * kick), mix(GOLD, WHITE, 0.4), shadow=(3, 5, 6, 0.12), rim=0.4, alpha=k)


def draw_road(P, V, t):
    """A road of light unrolling from the island up into the sky toward the garland of nine."""
    u = ss(T["climax"] + 0.2, T["climax"] + 5.0, t)
    if u <= 0:
        return
    pts = []
    for s in np.linspace(0, u, 40):
        y = lerp(790, 110, s)
        x = 960 + 60 * math.sin(s * 3.0) * (1 - s)
        w = lerp(70, 10, s)
        pts.append((x, y, w))
    left = [(x - w, y) for x, y, w in pts]
    right = [(x + w, y) for x, y, w in pts[::-1]]
    lay(P, V, np.array(left + right), mix(GOLD, WHITE, 0.5), 0.55, shadow=(4, 6, 8, 0.15), rim=0.5,
        alpha=0.85 * (1 - 0.3 * ss(T["end"], TOTAL, t)))
    for j in range(int(u * 30)):
        s = j / 30
        x, y, w = pts[min(int(s / max(u, 1e-3) * 39), 39)]
        if (j + int(t * 4)) % 3 == 0:
            lay(P, V, star4(x, y, 7, 0), WHITE, 0.55, shadow=None, rim=0.0)


# ================================================================= the near world

FLOWERS = [(60, 990), (150, 960), (250, 1000), (360, 975), (430, 1015), (1520, 1010), (1610, 975), (1700, 995),
           (1800, 970), (1880, 1000), (100, 1040), (300, 1045), (1560, 1050), (1760, 1045), (205, 930), (1660, 935)]


def flower(P, V, x, y, col, t, i, open_k, burst):
    if open_k <= 0.01:
        return
    b = R.beat(t) * (1.0 if i % 2 == 0 else 0.6)
    hy = y - (46 - 7 * b) * min(open_k, 1.0) - 7 * b - 14 * burst
    sw = 0.06 * math.sin(1.4 * t + i) + 0.05 * R.hit("kick", t, 0.25, 0.4) * (1 if i % 2 else -1)
    stem = np.array([[x - 2.5, y], [x + 2.5, y], [x + 2.5 + 46 * sw, hy], [x - 2.5 + 46 * sw, hy]])
    lay(P, V, stem, mix(GREEN, "#000000", 0.22), 1.0, shadow=(2, 3, 3, 0.15), rim=0.0)
    hx = x + 46 * sw
    r = 13 * open_k * (1 + 0.35 * burst)
    angs = np.linspace(0, 2 * math.pi, 5, endpoint=False) + i + 0.6 * burst
    lay(P, V, [circle(hx + r * math.cos(a), hy + r * math.sin(a), 10.5 * open_k * (1 + 0.3 * burst)) for a in angs], col,
        1.0, shadow=(3, 4, 4, 0.2), rim=0.35)
    lay(P, V, circle(hx, hy, 7.5 * open_k), GOLD if col != GOLD else AMBER, 1.0, shadow=(1, 2, 2, 0.15), rim=0.2)


def flower_opens(k):
    return T["dawn"] - 1.2 + 0.25 * k if k < 8 else SECTIONS[min(2 + k - 8, len(SECTIONS) - 1)]


def snare_flower(m, th):
    """The flower that jumps on snare hit m: one that is open and in the picture at that moment."""
    V = View(th)
    if th < T["dawn"] + 0.6:    # the banks are still folding up in the opening
        return None
    cand = [k for k, (x, y) in enumerate(FLOWERS) if flower_opens(k) + 0.6 <= th
            and 40 < V.pt(x, y - 50, 1.0)[0] < W - 40 and V.pt(x, y - 50, 1.0)[1] < H - 30]
    if not cand:
        return None
    return cand[int(rnd(m, 11) * len(cand))]


def draw_near(P, V, t, intro):
    bk = intro
    lay(P, V, hills(985 + bk, 1.0, [(42, 900, 0.2), (10, 260, 1.0)], x0=-400, x1=560), mix(GREEN, "#000000", 0.05), 1.15,
        shadow=(3, -6, 10, 0.22))
    lay(P, V, hills(995 + bk, 1.0, [(40, 820, 2.4), (10, 240, 0.1)], x0=1380, x1=W + 400), mix(GREEN, "#000000", 0.05),
        1.15, shadow=(-3, -6, 10, 0.22))
    if bk > 40:
        return
    # flowers: the first eight open in the intro; more open in later sections; each snare hit makes one flower
    # jump and throw paper confetti
    ts, st = SNARE
    jn = int(np.searchsorted(ts, t, side="right"))
    burst_of = {}
    conf = []
    for m in range(max(0, jn - 8), jn):
        u = t - math.ceil(ts[m] * 60 - 1e-6) / 60
        if u < 0 or u > 1.2:
            continue
        fi = snare_flower(m, ts[m])
        if fi is None:
            continue
        burst_of[fi] = max(burst_of.get(fi, 0), math.exp(-u / 0.18) * (0.5 + 0.5 * st[m]))
        conf.append((fi, m, u))
    for k, (x, y) in enumerate(FLOWERS):
        t0 = flower_opens(k)
        flower(P, V, x, y + bk, PRACTICE[(k * 4) % 9][1], t, k, pop((t - t0) / 0.5), burst_of.get(k, 0.0))
    for (fi, m, u) in conf:
        x, y = FLOWERS[fi]
        bits = []
        for j in range(6):
            a = -math.pi / 2 + (j - 2.5) * 0.45 + 0.3 * rnd(m, j)
            dd = 90 * (1 - math.exp(-3 * u))
            bx, by = x + dd * math.cos(a), y - 50 + dd * math.sin(a) + 80 * u * u
            bits.append(heart(bx, by, 13, 1.0, a + 3 * u) if j % 2 else rotate(rrect(bx, by, 6, 3, 1), bx, by, 4 * u + j))
        lay(P, V, bits, PRACTICE[(m * 3) % 9][1], 1.05, shadow=(2, 3, 2, 0.15), rim=0.0, alpha=1 - ss(0.7, 1.2, u))
    # grass tufts that thump with the bass drum and timpani
    kick = R.hit("kick", t, 0.22, 0.35)
    tufts = []
    for k in range(14):
        x = 40 + k * 38 if k < 7 else 1500 + (k - 7) * 55
        y = 1062 + 8 * math.sin(k)
        hgt = 26 + 8 * rnd(k, 1) + 10 * kick
        sw = 6 * math.sin(1.7 * t + k) + 8 * kick * (1 if k % 2 else -1)
        tufts.append(np.array([[x - 10, y], [x - 4 + sw, y - hgt], [x, y - 6], [x + 4 + sw, y - hgt * 1.1], [x + 10, y]]))
    lay(P, V, tufts, mix(GREEN, "#1e5a1e", 0.35), 1.25, shadow=(2, 3, 3, 0.18), rim=0.3)


def draw_stones(P, V, t):
    for path, i, a, x, y in STONES:
        if t < a - 0.05:
            continue
        al = stones_alpha(path[0], t)
        if al <= 0.01:
            continue
        k = pop((t - a) / 0.35)
        col = mix(ROSE, WHITE, 0.55) if path == "1" else (mix(ROSE, WHITE, 0.45) if path == "2w" else mix(AMBER, WHITE, 0.5))
        lay(P, V, circle(x, y + 4, 31 * k, ry=11 * k), mix(col, "#000000", 0.12), 0.75, shadow=(3, 6, 6, 0.2), rim=0.0,
            alpha=al)
        lay(P, V, circle(x, y, 28 * k, ry=9 * k), col, 0.75, shadow=None, rim=0.6, alpha=al)
        glow(P, *V.pt(x, y, 0.75), 60, mix(ROSE, WHITE, 0.6), 0.35 * math.exp(-max(t - a, 0) / 0.5) * al)
        # the everyday kindness inside the stone (a lantern picture standing on it)
        ic = STONE_ICONS[(i + (0 if path == "1" else 3 if path == "2w" else 5)) % len(STONE_ICONS)]
        k2 = pop((t - a - 0.1) / 0.4) * al
        if k2 <= 0.02:
            continue
        ix, iy = x, y - 34 * k2
        lay(P, V, circle(ix, iy, 21 * k2), mix(GOLD, WHITE, 0.7), 0.75, shadow=(2, 4, 4, 0.18), rim=0.3, alpha=al)
        cc = mix(ROSE, "#000000", 0.15)
        s = 0.9 * k2
        if ic == "bag":
            shp = [rrect(ix, iy + 3 * s, 11 * s, 9 * s, 3 * s), ring(ix, iy - 6 * s, 6 * s, 6 * s, 2.2 * s, 24)[:13]]
        elif ic == "papers":
            shp = [rotate(rrect(ix + (j - 1) * 2 * s, iy + 6 * s - j * 5 * s, 12 * s, 2.5 * s, 1), ix, iy, 0.08 * j)
                   for j in range(3)]
        elif ic == "bowl":
            a_ = np.linspace(0, math.pi, 12)
            shp = [np.concatenate([np.stack([ix + 13 * s * np.cos(a_), iy + 11 * s * np.sin(a_)], 1),
                                   [[ix - 13 * s, iy]]]), circle(ix, iy - 7 * s, 3 * s, n=8)]
        elif ic == "door":
            shp = [rrect(ix, iy, 8 * s, 13 * s, 2 * s)]
        elif ic == "table":
            shp = [rrect(ix, iy - 2 * s, 14 * s, 2.5 * s, 1), rrect(ix - 9 * s, iy + 6 * s, 1.8 * s, 7 * s, 1),
                   rrect(ix + 9 * s, iy + 6 * s, 1.8 * s, 7 * s, 1)]
        else:
            shp = [heart(ix, iy, 22 * s, 1.0, 0.0)]
        lay(P, V, shp, cc, 0.75, shadow=None, rim=0.0, alpha=al)


# ================================================================= the frame

def intro_rise(t, k, dist=260.0):
    """The pop-up landscape: the far hills and the lake are there in the night of the title card; the island, the
    shores and the near banks fold up on their own beats as the morning comes."""
    if k <= 2:
        return (1.0 - back_out((t - 0.3 - 0.2 * k) / 0.7)) * dist
    bt = beats_from(T["dawn"] - 2.6, 6)
    return (1.0 - back_out((t - bt[min(k - 3, 5)]) / 0.7)) * dist


def outro_fold(t):
    """At the end the island world folds flat again (the reverse of the opening), clearing the sky for the end
    card: 1 standing, 0 flat."""
    u = min(max((t - T["fold"]) / 0.9, 0.0), 1.0)
    return 1.0 - u * u * (2.7 * u - 1.7) if u < 1 else 0.0


NIGHT = (PP.rgb("#26307e"), PP.rgb("#3c3696"), PP.rgb("#8a5cbc"))    # before the night grade below
NAVY_NIGHT = PP.rgb("#070b26")
DAWN = (PP.rgb("#9C8BD8"), PP.rgb("#F6B3C4"), PP.rgb("#FFD9A6"))


def draw(P, t):
    V = View(t)
    V0 = V
    pal = palette(t)
    nk = CARDS_ART.night(t, T["dawn"])
    if nk > 0:      # night, through a rose and peach dawn, to the morning
        if nk > 0.5:
            u = (nk - 0.5) * 2
            pal = [a * (1 - u) + b * u for a, b in zip(DAWN, NIGHT)]
        else:
            u = nk * 2
            pal = [a * (1 - u) + b * u for a, b in zip(pal, DAWN)]
    loud = R.curve("swell", t)
    bright = 0.06 * loud + 0.05 * R.down(t) * 0.5
    top, midc, hor = [np.clip(c * (1 + bright), 0, 1) for c in pal]
    P.fill_gradient(top, hor, mid=midc, mid_at=0.56)
    sec = section(t)
    draw_sun(P, V, t, pal)
    draw_burst_bg = T["climax"] - 0.1 <= t
    draw_garland(P, t)
    draw_clouds(P, V, t)
    draw_ribbons(P, V, t)
    # far and middle hills, breathing with the double basses; little paper trees on the far hills
    bass = R.env("bass", t)
    fr = intro_rise(t, 0)
    lay(P, V, hills(640 + fr, 1.0 + 0.05 * bass, [(26, 900, 0.5), (12, 410, 1.2)], x0=-500, x1=W + 500),
        mix(GREEN, WHITE, 0.64), 0.25, shadow=(0, -3, 8, 0.10))
    trees = []
    for k in range(11):
        x = -80 + k * 190 + 40 * rnd(k, 8)
        y = 640 + fr - (26 * math.sin(2 * math.pi * x / 900 + 0.5) + 12 * math.sin(2 * math.pi * x / 410 + 1.2)) + 6
        trees += [blob(x, y - 26, 18, bumps=5, depth=0.15, phase=k), np.array([[x - 3, y], [x + 3, y], [x + 2, y - 14], [x - 2, y - 14]])]
    lay(P, V, trees, mix(GREEN, WHITE, 0.48), 0.25, shadow=(2, 3, 4, 0.10), rim=0.2)
    if draw_burst_bg:
        tg0 = dict(cy=TREE[1] - 330 * growth(t))
        draw_burst(P, V, t, tg0)
    draw_far_people(P, V, t)
    mr = intro_rise(t, 1)
    lay(P, V, hills(704 + mr, 1.0 + 0.08 * bass, [(30, 720, 2.0), (11, 300, 0.3)], x0=-500, x1=W + 500),
        mix(GREEN, WHITE, 0.44), 0.45, shadow=(0, -4, 9, 0.12))
    lr = intro_rise(t, 2, 320)
    fold = outro_fold(t)
    if lr < 300:
        # the lake and everything on it
        PP_off = lr
        Vw = V
        if PP_off > 0.5:
            Vw = View(t)
            Vw.oy += PP_off
        draw_water(P, Vw, t, pal)
        if fold > 0.01:
            draw_tree(P, Vw.folded(SHORE + 30, fold), t, refl=True)
        draw_glints(P, Vw, t)
    # from here the island world (island, tree, people, shores) stands up in the morning and folds flat at the end
    V = V.folded(ISLAND[1] + 50, fold)
    # the island
    ir = intro_rise(t, 3)
    lay(P, V, circle(ISLAND[0], ISLAND[1] + ir, ISLAND[2], ry=ISLAND[3], n=90), mix(GREEN, WHITE, 0.18), 0.7,
        shadow=(0, -4, 9, 0.16))
    lay(P, V, circle(ISLAND[0], ISLAND[1] - 6 + ir, ISLAND[2] * 0.92, ry=ISLAND[3] * 0.7, n=90), mix(GREEN, WHITE, 0.30), 0.7,
        shadow=None, rim=0.3)
    # the seed of hope: a small gold heart falling from the garland to the island on the last bars
    if 10.0 <= t < T["seed"] + 1.2:
        u = ss(10.4, T["seed"], t)
        sx_, sy_ = 960, lerp(90, 790, u * u)
        a = 1 - ss(T["seed"] + 0.4, T["seed"] + 1.2, t)
        lay(P, V, heart(sx_, sy_, 26, 1.0, 0.2 * math.sin(6 * t)), GOLD, 0.7 if u > 0.9 else 0.3, shadow=(3, 6, 5, 0.2),
            rim=0.5, alpha=a)
        glow(P, *V.pt(sx_, sy_, 0.6), 50, mix(GOLD, WHITE, 0.6), 0.6 * a)
    draw_road(P, V, t)
    tg = draw_tree(P, V, t)
    draw_blossoms_fruit(P, V, t, tg)
    draw_mother_hands(P, V, t, tg)
    # the shores where the brother and the sister are
    sr = intro_rise(t, 4)
    lay(P, V, lshore() + (0, sr), mix(GREEN, WHITE, 0.10), 0.85, shadow=(3, -4, 9, 0.2))
    lay(P, V, rshore() + (0, sr), mix(GREEN, WHITE, 0.10), 0.85, shadow=(-3, -4, 9, 0.2))
    reeds = []
    for k in range(10):
        x = (LSHORE_X - 20 - k * 9) if k < 5 else (RSHORE_X + 20 + (k - 5) * 9)
        y = 880 + sr
        hh = 50 + 14 * rnd(k, 3)
        sw = 7 * math.sin(1.2 * t + k) * (1 - 0.8 * still(t)) + 5 * R.env("low", t) * math.sin(3 * t + k)
        reeds.append(np.array([[x - 2, y], [x + 2, y], [x + 2 + sw, y - hh], [x - 1 + sw, y - hh]]))
        reeds.append(circle(x + sw + 0.5, y - hh - 6, 4, ry=9, n=12))
    lay(P, V, reeds, mix(GREEN, "#3e6e2a", 0.5), 0.85, shadow=(2, 3, 3, 0.16), rim=0.2)
    draw_stones(P, V, t)
    # ---- the people
    b, hlp, sis, wom = brother(t), helper(t), sister(t), woman(t)
    choir = R.env("choir", t)
    # the brother's and sister's own clouds (the hard day)
    draw_rain_cloud(P, V, t, B_HOME[0] - 10, 560, b.get("cloud", 0.0) * b["alpha"], 0)
    if t >= T["s_in"] - 1:
        draw_rain_cloud(P, V, t, S_HOME[0] + 10, 580, sis.get("cloud", 0.0) * sis["alpha"], 1)
    # gold blessing hearts raining on the brother at each sung blessing (and on the sister in verse 2)
    bless = []
    for tt, tx, ty in ((V1["bless1"], B_HOME[0], B_HOME[1]), (V1["bless2"], B_HOME[0], B_HOME[1]),
                       (V2["bless1"], S_HOME[0], S_HOME[1]), (V2["bless2"], S_HOME[0], S_HOME[1])):
        u = t - tt
        if 0 <= u < 3.2:
            for j in range(12):
                fx = tx - 120 + 240 * rnd(j, tt)
                fy = lerp(380 if tt < 80 else 400, ty - 150, min(u / (1.4 + 0.6 * rnd(j, 2 * tt)), 1.0))
                fy -= 10 * j % 40
                sz = 18 + 8 * rnd(j, 3)
                bless.append((fx + 10 * math.sin(3 * u + j), fy, sz, 1 - ss(2.2, 3.2, u)))
    for (fx, fy, sz, al) in bless:
        lay(P, V, heart(fx, fy, sz, 1.0, 0.2 * math.sin(fx)), GOLD, 0.8, shadow=(2, 4, 4, 0.18), rim=0.4, alpha=al)
    # in verse 2 the brother sends the blessing himself: a stream of gold from his hand to the sister
    for tt in (V2["bless1"], V2["bless2"]):
        u = t - tt
        if 0 <= u < 2.6:
            hx, hy = b["x"] + 40, b["y"] - 120
            for j in range(10):
                v = min(max(u * 1.1 - j * 0.06, 0), 1)
                if v <= 0:
                    continue
                px, py = lerp(hx, S_HOME[0], v), lerp(hy, S_HOME[1] - 120, v) - 160 * math.sin(math.pi * v)
                lay(P, V, star4(px, py, 9, 2 * u), mix(GOLD, WHITE, 0.3), 0.8, shadow=None, rim=0.0, alpha=1 - ss(2.0, 2.6, u))
    # Encouragement 1: the violet light travels from the helper's hands across the water to the brother
    for (ta, frm, to, k) in ((T["e1_cloak"], "h", "b", 1), (T["e2_shawl"], "sky", "s", 2)):
        u = (t - (ta - 1.0)) / 2.4
        if 0 <= u <= 1.0:
            if frm == "h":
                x0, y0 = hlp["x"] - 50, hlp["y"] - 110
            else:
                x0, y0 = 1500, -40
            x1, y1 = (B_HOME[0], B_HOME[1] - 130) if to == "b" else (S_HOME[0], S_HOME[1] - 90)
            trail = []
            for j in range(16):
                v = max(u - j * 0.025, 0)
                px = lerp(x0, x1, v)
                py = lerp(y0, y1, v) - (180 if frm == "h" else -60) * math.sin(math.pi * v)
                trail.append(circle(px, py, 13 - 0.6 * j, n=14))
            lay(P, V, trail, mix(VIOLET, WHITE, 0.3), 0.8, shadow=(3, 5, 5, 0.18), rim=0.3)
            px, py = V.pt(lerp(x0, x1, u), lerp(y0, y1, u) - (180 if frm == "h" else -60) * math.sin(math.pi * u), 0.8)
            glow(P, px, py, 90, mix(VIOLET, WHITE, 0.4), 0.7)
    # incense of prayer: sparks rise from the praying hands on the choir's notes
    prayers = []
    if window(t, T["e1_in"] + 1.0, T["e1_out"], 0.3, 0.6) > 0:
        prayers.append(hlp)
    if window(t, T["e2_in"] + 1.0, T["e2_out"], 0.3, 0.6) > 0:
        prayers += [b, hlp, wom]
    sparks = []
    for pi_, who in enumerate(prayers):
        fx, fy = who["x"] + who.get("f", 1) * 22, who["y"] - 82
        for j in range(14):
            ph = (t * (0.5 + 0.3 * choir) + rnd(j, pi_)) % 1.0
            px = fx + 18 * math.sin(4 * ph + j) * ph
            py = fy - ph * 260
            sparks.append(circle(px, py, 4.5 * (1 - ph) + 1.5, n=10))
    if sparks:
        lay(P, V, sparks, mix(VIOLET, WHITE, 0.45), 0.8, shadow=None, rim=0.0, alpha=0.9)
    # Respect: halos of her voice travel to the three who listen, one on each of her notes
    if window(t, T["r_in"], T["r_out"], 0.2, 0.6) > 0:
        ts = choir_times(T["r_in"] + 0.2, 14, gap=0.6, until=T["r_out"] - 1.0)
        for j, ta in enumerate(ts):
            u = (t - ta) / 1.8
            if 0 <= u <= 1:
                x = lerp(S_HOME[0] - 30, 1200, u)
                y = S_HOME[1] - 110 - 70 * math.sin(math.pi * u)
                r = 22 + 30 * u
                lay(P, V, ring(x, y, r, r, 5), mix(BLUE, WHITE, 0.35), 0.8, shadow=None, rim=0.0, alpha=1 - u * 0.7)
                glow(P, *V.pt(x, y, 0.8), r * 1.5, mix(BLUE, WHITE, 0.5), 0.3 * (1 - u))
    # the figures, back to front (the further up the screen, the further away)
    people = []
    if b["alpha"] > 0:
        people.append((b, "man", 236))
    if hlp["alpha"] > 0:
        people.append((hlp, "robe", 244))
    if wom["alpha"] > 0:
        people.append((wom, "dress2", 224))
    if sis["alpha"] > 0:
        people.append((sis, "dress", 218))
    people.sort(key=lambda q: q[0]["y"])
    for q in people:
        q[0]["alpha"] *= min(1.0, fold * 1.4)
    heads = {}
    for p, kind, hh in people:
        g = p.get("glow", 0.0) * (0.7 + 0.5 * choir)
        info = figure(P, V, 0.8, p["x"], p["y"], hh, int(round(p.get("f", 1))) or 1, p, kind, alpha=p["alpha"],
                      glow_k=g, load=p.get("load", 0.0), shawl=p.get("shawl", 0.0), light=p.get("light", 0.0), t=t)
        heads[kind] = info
        if kind == "dress" and p.get("basket", 0) > 0.01:      # the sister's heavy basket beside her
            bx_, by_ = V.pt(p["x"] - 70, p["y"] - 20, 0.8)
            k = p["basket"]
            P.layer([rrect(bx_, by_, 30, 22, 6)], mix("#8a8f98", WHITE, 0.15), shadow=(3, 5, 5, 0.22), rim=0.3, alpha=k)
            P.layer(ring(bx_, by_ - 22, 22, 18, 4, 30)[:16], "#6b6f78", shadow=None, rim=0.0, alpha=k)
    # the brother's face shining (his smile shown as light around his head, Father's love)
    if "man" in heads and heads["man"]:
        k = window(t, T["face"] + 0.3, T["love"] + 1.5, 1.2, 2.0)
        if k > 0:
            hx, hy = heads["man"]["head"]
            glow(P, hx, hy, 46 + 14 * R.env("high", t), mix(GOLD, WHITE, 0.6), 0.45 * k)
            rays = []
            for j in range(12):
                a = j * math.pi / 6 + 0.2 * t
                L = (60 + 40 * R.curve("swell", t) + 20 * R.beat(t)) * k
                rays.append(np.array([[hx + 24 * math.cos(a - 0.1), hy + 24 * math.sin(a - 0.1)],
                                      [hx + L * math.cos(a), hy + L * math.sin(a)],
                                      [hx + 24 * math.cos(a + 0.1), hy + 24 * math.sin(a + 0.1)]]))
            P.layer(rays, mix(GOLD, WHITE, 0.5), shadow=None, rim=0.0, alpha=0.8 * k)
        # the gold filling him from the feet up as they walk back (sparkles climbing)
        k2 = window(t, T["walk1"][0] + 1.0, T["walk1"][1] + 1.0, 0.5, 1.0)
        if k2 > 0:
            fx, fy = heads["man"]["feet"]
            lvl = ss(T["walk1"][0] + 1.0, T["walk1"][1], t)
            sp = []
            for j in range(14):
                ph = (t * 0.9 + rnd(j, 41)) % 1.0
                sp.append(star4(fx - 30 + 60 * rnd(j, 42), fy - ph * lvl * 190, 6, 0))
            P.layer(sp, mix(GOLD, WHITE, 0.3), shadow=None, rim=0.0, alpha=k2)
    # the bundles that burst into hearts when shared (Consideration)
    for tb, who in ((T["c1_burst"], "man"), (T["c2_burst"], "dress")):
        u = t - tb
        if 0 <= u < 2.2 and who in heads and heads[who]:
            cx_, cy_ = heads[who]["head"]
            cy_ -= 60
            bits = []
            for j in range(16):
                a = j / 16 * 2 * math.pi + 0.3
                dd = 230 * (1 - math.exp(-u / 0.45))
                bits.append((PRACTICE[j % 9][1], heart(cx_ + dd * math.cos(a), cy_ + dd * math.sin(a) - 40 * u + 30 * u * u,
                                                       26 * (1 - 0.3 * u), 1.0, a)))
            for colr, q in bits:
                P.layer(q, colr, shadow=(2, 4, 4, 0.18), rim=0.4, alpha=1 - ss(1.4, 2.2, u))
            glow(P, cx_, cy_, 140, mix(GOLD, WHITE, 0.6), 0.8 * math.exp(-u / 0.4))
    # the night of the title card: everything so far is dimmed into a deep navy, then the morning comes
    if nk > 0:
        P.img *= (1 - 0.62 * nk)
        P.img += NAVY_NIGHT * (0.62 * nk * 0.5)
    V = V0
    # ---- foreground living detail
    draw_near(P, V, t, intro_rise(t, 5, 240))
    draw_butterflies(P, V, t)
    draw_doves(P, V, t)
    draw_pollen(P, V, t, pal)
    # petals blown across in the interlude and the climax (one per high-string note)
    if window(t, T["inter"][0], T["inter"][1], 1.0, 2.0) > 0 or t >= T["climax"] - 0.2:
        ts, st = HIGH
        j = int(np.searchsorted(ts, t, side="right"))
        pet = {}
        for m in range(max(0, j - 30), j):
            u = t - ts[m]
            if u > 5.0:
                continue
            x = -60 + (W + 120) * (u / 5.0) + 100 * rnd(m, 1)
            y = 200 + 600 * rnd(m, 2) + 40 * math.sin(2 * u + m) + 30 * u
            colr = m % 9
            pet.setdefault(colr, []).append(rotate(circle(x, y, 11, ry=6, n=12), x, y, 2 * u + m))
        for colr, qs in pet.items():
            P.layer(qs, mix(PRACTICE[colr][1], WHITE, 0.55), shadow=(3, 6, 5, 0.15), rim=0.2)
    # cymbal confetti in the climax
    if t >= T["climax"] - 0.1:
        ts, st = CYMB
        j = int(np.searchsorted(ts, t, side="right"))
        for m in range(max(0, j - 6), j):
            u = t - math.ceil(ts[m] * 60 - 1e-6) / 60
            if u > 3.0:
                continue
            cx_ = 300 + 1320 * rnd(m, 21)
            bits = []
            for k in range(16):
                a = -math.pi / 2 + (rnd(m * 31 + k, 1) - 0.5) * 2.6
                sp = 260 * (0.4 + 0.8 * rnd(m * 31 + k, 2))
                dd = sp * (1 - math.exp(-u / 0.4))
                bx, by = cx_ + dd * math.cos(a), 300 + dd * math.sin(a) + 120 * u * u
                bits.append(rotate(rrect(bx, by, 7, 3, 1), bx, by, 3 * u + k))
            P.layer(bits, PRACTICE[m % 9][1], shadow=(2, 3, 2, 0.15), rim=0.0, alpha=1 - ss(2.0, 3.0, u))
    # ---- the words (screen space, upper middle, never over a figure)
    src_fns = {
        "rise": lambda i, tt: (hlp["x"] + V.ox * 0.8 - 30, hlp["y"] - 120),
        "stones1": lambda i, tt: V.pt(PATH1[min(i * len(PATH1) // 8, len(PATH1) - 1)][1], PATH1[0][2] - 30, 0.75),
        "descend": lambda i, tt: (960 + (i - 4) * 60, -60),
        "voice": lambda i, tt: V.pt(S_HOME[0] - 40, S_HOME[1] - 130, 0.8),
        "ends": lambda i, tt: V.pt(PATH2W[min(i, 4)][1], PATH2W[0][2] - 30, 0.75),
    }
    for c in CARDS:
        draw_card(P, c, t, src_fns[c["mode"]])
    # ---- Anthony's cards: the night title card, the corner logo, the world becoming the emblem, the end card
    CARDS_ART.draw_night_sky(P, t, R, T["dawn"])
    CARDS_ART.draw_title_card(P, t, R, *T["title"])
    CARDS_ART.orbit_lights(P, t, R, T, garland_pos)
    CARDS_ART.draw_world_to_emblem(P, t, R, T)
    CARDS_ART.draw_end_card(P, t, T)
    CARDS_ART.draw_corner(P, t, CORNER)
    if t < 0.8:
        P.fade(ss(0.0, 0.8, t), to=NAVY_NIGHT)


# ================================================================= sync report (numbers for the review)

def sync_report():
    """Every distinct audio-driven visual event and where it lands (used by tools/s05_react/review.py)."""
    ev = []
    ev += [("beat: flowers, garland, crown and sun pulse", float(x)) for x in R.beats]
    ev += [("downbeat: ripple ring from the island", float(x)) for x in R.downs]
    for g, what, ms in (("kick", "bass drum or timpani: sun and crown thump, grass tufts jump", 0.35),
                        ("snare", "snare or hand percussion: a flower jumps and throws confetti", 0.0),
                        ("cymbal", "cymbal: a glint flashes on the lake", 0.0),
                        ("harp", "harp or plucked string: a glint on the lake", 0.5)):
        ts, _ = R.hits_in(g, 0, MUSIC, ms)
        ev += [(what, float(x)) for x in ts]
    ev += [("piano: a blossom opens on the tree", b[0]) for b in BLOSSOMS]
    ts, _ = R.hits_in("high", T["inter"][0], T["inter"][1])
    ev += [("high strings: a petal blows across", float(x)) for x in ts]
    ts, _ = R.hits_in("high", T["climax"] - 0.2, MUSIC)
    ev += [("high strings: a petal blows across", float(x)) for x in ts]
    for c in CARDS:
        ev += [(f"{c['name']}: a word arrives", float(x)) for x in c["times"]]
    for path, i, a, x, y in STONES:
        ev += [("stepping stone appears", float(a))]
    ev += [("fruit ripens", x) for x in FRUIT1 + FRUIT2]
    ev += [("the climax burst", T["climax"])]
    return sorted(ev, key=lambda e: e[1])
