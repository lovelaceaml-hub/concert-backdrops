"""Song 05, God Bless You! (songbook 247): the full-length video, "The Paper Tree of Blessing".

Owner requests (Anthony): 2026-12-01 and 02, songs 1 to 9 lean fully into the Words of Mother's Love campaign,
each in its own visibly different style (Song 5: layered paper-cut illustration in bright daylight, from the
approved style test engine/songs/s05_style_test.py); 2026-12-02, "Have them all create the full song video.
Make sure that it is synced to the music and make them at the highest quality." So: the whole recording plus a
calm 15 second hold that never goes black, rendered natively at 3840x2160, 60 fps (engine/paper.py, OUT_RES=4k).

The story follows the song (times from the music sync of the concert recording, engine/songs/s05_full_times.py,
made by tools/style_test/s05_times.py; no lyrics are kept in the repository):
  intro     a paper pop-up landscape folds up into place on the beat, the sun rises, the title drops in, and a
            small paper sapling stands on the island by the lake
  verse 1   (a brother) the sapling grows into the blessing tree, scallop by scallop on the beat; each sung
            blessing pops a heart and makes the title's words hop. The prayer brings the Encouragement card,
            the smiling face a pair of paper doves, the wish to help the Consideration card. On the prayer
            for good fruit, the tree bears all nine hearts, one per beat, in the nine practice colours, and
            they float away as blessings.
  verse 2   (a sister) the afternoon warms, flowers pop open along the banks, the blessings hop again. The
            prayer brings Encouragement, her tender voice the Respect card, the wish to help Consideration.
            On the prayer for beautiful fruit the nine hearts bloom again and rise into a garland of nine
            hearts over the tree, where they stay.
  ending    the garland, the tree and the title rest in the light through the end of the music and a calm
            15 second hold (no fade to black).
Practice colours and words are the campaign's exact values (engine/p3d/words.py).
"""
import math

import numpy as np

import paper as PP
from paper import blob, circle, heart, hills, mix, rotate
from songs import s05_full_times as TM

FPS = 30               # the cloud job sets OUT_FPS=60
HOLD = 15.0
MUSIC = TM.DURATION
TOTAL = round(MUSIC + HOLD, 3)
RECORDING = "05 God Bless You! (concert recording).m4a"
W, H = PP.W, PP.H

V1, V2 = TM.VERSES[0], TM.VERSES[1]
BEATS = np.array(TM.BEATS)
DOWNBEATS = np.array(TM.DOWNBEATS)

PRACTICE = [
    ("Greeting", "#EA5A5E"), ("Gratitude", "#F2B25E"), ("Apology", "#F6CE46"),
    ("Inclusiveness", "#5ABA5A"), ("Concession", "#62B2FA"), ("Respect", "#667AF6"),
    ("Encouragement", "#9E6AF6"), ("Consideration", "#EE62A6"), ("Compliment", "#364E96"),
]
COLOR = dict(PRACTICE)
WORDS = {   # the campaign's own wording (engine/p3d/words.py)
    "Encouragement": ["“I’ll pray (or root) for you.", "Everything will go well.”"],
    "Respect": ["“I’d love to hear more", "about your thoughts.”"],
    "Consideration": ["“Can I give you a hand", "with anything?”"],
}
GREEN, SKY, GOLD, AMBER, NAVY, ROSE, BLUE = "#5ABA5A", "#62B2FA", "#F6CE46", "#F2B25E", "#364E96", "#EE62A6", "#667AF6"
CREAM, KRAFT, MOUNT = "#FFFBF2", "#C8935E", "#FFFDF6"
SERIF = PP.font("cormorant-garamond-latin-600-normal.ttf")
ITALIC = PP.font("cormorant-garamond-latin-500-italic.ttf")

SHORE = 838.0
BASE = (960.0, 792.0)
CROWN = (960.0, 478.0)
SPOTS = [(806, 462), (1108, 430), (906, 360), (1022, 538), (1172, 532), (748, 556), (968, 476), (862, 572),
         (1064, 350)]
HEART = 96.0


def _ss(a, b, x):
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def back_out(u):
    u = min(max(u, 0.0), 1.0) - 1.0
    return 1.0 + 2.7 * u ** 3 + 1.7 * u ** 2


def pop(u):
    if u <= 0:
        return 0.0
    return max(0.0, 1.0 - math.exp(-6.0 * u) * math.cos(9.0 * u))


def beats_between(a, b, every=1, down=False):
    src = DOWNBEATS if down else BEATS
    return [float(x) for x in src[(src >= a) & (src < b)]][::every]


def pulse(t, k=7.0):
    i = int(np.searchsorted(BEATS, t, side="right")) - 1
    if i < 0 or t > MUSIC:
        return 0.0
    b = BEATS[i]
    strong = np.any(np.abs(DOWNBEATS - b) < 0.03)
    return math.exp(-(t - b) * k) * (1.25 if strong else 1.0)


# ----------------------------------------------------------------- the timeline

INTRO_END = V1["start"]
GROW_END = V1["hands"]
WARM = (V1["end"], V2["start"] + 2.0)       # the afternoon warms between the verses
GARLAND = V2["end"] + 0.6                   # the nine hearts rise into the garland

# paper pop-up: each layer of the landscape folds up on its own beat in the intro
_ib = beats_between(0.3, max(INTRO_END - 0.8, 1.0)) or [0.3]


def _intro_beat(k):
    return _ib[min(int(k * (len(_ib) - 1) / 6), len(_ib) - 1)]


RISE = dict(far=_intro_beat(0), mid=_intro_beat(1), lake=_intro_beat(2), island=_intro_beat(3),
            banks=_intro_beat(4), title=_intro_beat(5), sapling=_intro_beat(6))

# practice cards: (practice, appears, leaves)
CARDS = [
    ("Encouragement", V1["hands"] - 0.4, V1["face_line"] - 0.3),
    ("Consideration", V1["help"] - 0.4, V1["fill"] - 0.3),
    ("Encouragement", V2["hands"] - 0.4, V2["face_line"] - 0.3),
    ("Respect", V2["face_line"] - 0.4, V2["help"] - 0.4),
    ("Consideration", V2["help"] - 0.3, V2["fill"] - 0.3),
]
# one card at a time: a card waits until the one before it has gone (its exit takes 0.9 s)
for _i in range(1, len(CARDS)):
    _n, _a, _z = CARDS[_i]
    _a = max(_a, CARDS[_i - 1][2] + 1.0)
    CARDS[_i] = (_n, _a, max(_z, _a + 4.0))

# hearts: (opens, spot, colour, mode, lifts) where mode "float" lifts off and floats away, "garland" joins the
# garland of nine over the tree
HEARTS = []
_ci = [0]


def _next_color():
    c = PRACTICE[_ci[0] % 9][1]
    _ci[0] += 1
    return c


for V in (V1, V2):
    for k, b in enumerate((V["bless1"], V["bless2"])):
        HEARTS.append((b, (k * 4 + (2 if V is V2 else 0)) % 9, _next_color(), "float", b + 2.6))
    for name, a, z in [c for c in CARDS if V["start"] <= c[1] < V["end"]]:
        for j, b in enumerate(beats_between(a + 0.8, z - 2.0, down=True)[:2]):
            HEARTS.append((b, (j * 3 + 5) % 9, COLOR[name], "float", b + 2.4))
# the fruit: all nine, one per beat, from the prayer for fruit
for V, mode in ((V1, "float"), (V2, "garland")):
    bb = beats_between(V["fill"] + 0.2, V["end"] + 0.5)
    if len(bb) < 9:
        bb = list(np.linspace(V["fill"] + 0.2, V["end"] - 0.2, 9))
    step = max(1, len(bb) // 9)
    for i in range(9):
        t0 = bb[min(i * step, len(bb) - 1)]
        lift = V["end"] + 0.4 + 0.35 * i if mode == "float" else GARLAND + 0.25 * i
        HEARTS.append((t0, i, PRACTICE[i][1], mode, lift))
HEARTS.sort()

GARLAND_POS = []
for i in range(9):
    x = 600 + 90 * i
    GARLAND_POS.append((x, 270 + 46 * ((x - 960) / 360) ** 2))

# doves: (enters, from left?) on the smiling face (verse 1), her tender voice (verse 2) and the ending
DOVES = [(V1["face_line"], True), (V1["face_line"] + 1.2, True), (V2["love"], False), (V2["love"] + 1.0, False),
         (MUSIC - 6.0, True)]

# flowers: the eight of the style test, then ten more open along the banks in verse 2 (one per beat)
FLOWERS = [(70, 980), (170, 952), (285, 958), (395, 990), (1490, 1000), (1600, 975), (1720, 968), (1840, 990)]
MORE = [(30, 1015), (120, 1005), (225, 995), (335, 1010), (455, 1012), (1430, 1020), (1550, 1012), (1665, 1008),
        (1780, 1015), (1890, 1020)]
_fb = beats_between(V2["start"], V2["bless2"] + 3.0)
MORE_T = [_fb[min(i, len(_fb) - 1)] if _fb else V2["start"] + 0.4 * i for i in range(len(MORE))]
HOPS = [(V[b + "_words"][j], j) for V in (V1, V2) for b in ("bless1", "bless2") for j in range(3)]


def cam(t, depth):
    """A slow sideways drift of the paper layers, more for the near ones (a little depth)."""
    return depth * (16.0 * math.sin(2 * math.pi * t / 41.0) + 6.0 * math.sin(2 * math.pi * t / 17.0 + 1.0))


# ----------------------------------------------------------------- pieces

def cloud(cx, cy, r):
    return [circle(cx - 1.1 * r, cy + 0.2 * r, 0.62 * r), circle(cx - 0.35 * r, cy - 0.25 * r, 0.82 * r),
            circle(cx + 0.55 * r, cy - 0.05 * r, 0.7 * r), circle(cx + 1.15 * r, cy + 0.25 * r, 0.5 * r),
            np.array([[cx - 1.5 * r, cy + 0.3 * r], [cx + 1.5 * r, cy + 0.3 * r], [cx + 1.5 * r, cy + 0.75 * r],
                      [cx - 1.5 * r, cy + 0.75 * r]])]


def tree_grow(t):
    """0.22 (a sapling) at the start of the song to 1.0 (the full tree) at the prayer of verse 1."""
    a = _ss(RISE["sapling"] - 0.2, RISE["sapling"] + 0.6, t)
    if a <= 0:
        return 0.0
    g = 0.22 + 0.78 * _ss(INTRO_END, GROW_END, t)
    # the growth steps on the beat: ease within each beat
    return g * a


def trunk_polys(ang, g, dx):
    bx, by = BASE[0] + dx, BASE[1]
    sy, sx = max(g, 0.05), 0.45 + 0.55 * g
    def P(pts):
        a = np.array(pts, float)
        a[:, 0] = bx + (a[:, 0]) * sx
        a[:, 1] = by + (a[:, 1]) * sy
        return rotate(a, bx, by, ang)
    trunk = P([[-40, 8], [-26, -90], [-20, -200], [-16, -270], [16, -270], [20, -200], [28, -90], [44, 8]])
    out = [trunk]
    if g > 0.45:
        k = _ss(0.45, 0.75, g)
        out += [P([[-12, -200], [-12 - 108 * k, -200 - 100 * k], [4 - 108 * k, -214 - 100 * k], [4, -226]]),
                P([[10, -180], [10 + 120 * k, -180 - 100 * k], [18 + 124 * k, -162 - 100 * k], [18, -150]]),
                P([[-6, -260], [-6 - 24 * k, -260 - 100 * k], [8 - 20 * k, -264 - 100 * k], [8, -262]])]
    return out


def crown_polys(ang, g, beat, dx):
    """Back, middle and front layers of the crown; the front scallops appear one by one as it grows."""
    bx, by = BASE[0] + dx, BASE[1]
    cx = CROWN[0] + dx
    cy = by - (by - CROWN[1]) * g
    s = g * (1.0 + 0.012 * beat)
    back = blob(cx, cy, 300 * s, bumps=11, depth=0.10, ry=205 * s)
    mid = blob(cx, cy + 12 * s, 258 * s, bumps=9, depth=0.12, phase=0.7, ry=172 * s)
    front = []
    spots = ((-170, -40, 62, 0.4), (-60, -120, 66, 1.1), (90, -110, 58, 2.0), (190, -20, 60, 0.8),
             (-110, 80, 56, 1.7), (120, 90, 54, 2.6), (0, 10, 50, 0.2))
    for i, (ddx, ddy, r, ph) in enumerate(spots):
        k = pop((g - 0.55 - 0.06 * i) / 0.10) if g < 1.0 else 1.0
        if k > 0.01:
            front.append(blob(cx + ddx * s, cy + ddy * s, r * s * k, bumps=6, depth=0.16, phase=ph))
    rot = lambda p: rotate(p, bx, by, ang)
    return rot(back), rot(mid), [rot(p) for p in front]


def spot_xy(i, g, dx, ang):
    """A heart's place on the crown, following the crown as it grows and sways."""
    x0, y0 = SPOTS[i]
    cy = BASE[1] - (BASE[1] - CROWN[1]) * g
    x = CROWN[0] + dx + (x0 - CROWN[0]) * g
    y = cy + (y0 - CROWN[1]) * g
    return rotate(np.array([[x, y]], float), BASE[0] + dx, BASE[1], ang)[0]


def cards_on(t):
    return [(n, a, z) for n, a, z in CARDS if a - 0.2 <= t <= z + 1.0]


def heart_state(ev, t, g, dx, ang):
    t0, spot, col, mode, lift = ev
    s = pop((t - t0) / 0.55)
    if s <= 0.0:
        return None
    sway = 0.04 * math.sin(1.1 * t + spot)
    if t < lift:
        x, y = spot_xy(spot, g, dx, ang)
        size = HEART * s * (1.0 + 0.07 * pulse(t)) * (0.7 + 0.3 * g)
        return x, y, size, min(1.0, 0.25 + 0.75 * s), sway, 0.0, 1.0
    a = t - lift
    x0, y0 = spot_xy(spot, g, dx, ang)
    if mode == "garland":
        gx, gy = GARLAND_POS[spot]
        gx += cam(t, 0.7)
        u = _ss(0.0, 2.6, a)
        arc = math.sin(math.pi * u) * 60
        x = x0 + (gx - x0) * u
        y = y0 + (gy - y0) * u - arc
        bob = 5 * math.sin(1.3 * t + spot) + 4 * pulse(t)
        sx = 0.6 + 0.4 * abs(math.cos(math.pi * u)) if u < 1 else 1.0
        return x, y + bob * u, HEART * (1.0 - 0.18 * u), sx, sway * (1 - u) + 0.05 * math.sin(0.9 * t + spot) * u, \
            0.5 * u, 1.0
    side = 1.0 if (x0 >= CROWN[0] + dx or cards_on(t)) else -1.0     # never across a card on the left
    dirx = side * (1.0 + min(abs(x0 - CROWN[0] - dx) / 200.0, 0.8))
    x = x0 + dirx * (34 * a + 14 * a * a) + 14 * math.sin(1.6 * a + spot)
    y = y0 - (22 * a + 7 * a * a) - 10 * math.sin(1.2 * a)
    if y < 330:
        y = 330 - (330 - y) * 0.3
    sx = 0.45 + 0.55 * abs(math.cos(1.5 * a + 0.3 * spot))
    rot = sway + 0.22 * math.sin(1.3 * a + spot)
    alpha = 1.0 - _ss(5.0, 7.0, a)
    if alpha <= 0.0:
        return None
    return x, y, HEART * (1.0 + 0.05 * a), sx, rot, min(a / 2.5, 1.0), alpha


def draw_heart(P, col, x, y, size, sx, rot, h, alpha=1.0, mirror=False):
    if mirror:
        P.layer(heart(x, y, size, sx, rot), col, shadow=None, rim=0.0, alpha=0.38 * alpha, grain=0.0)
        return
    sh = (5 + 10 * h, 8 + 16 * h, 6 + 6 * h, 0.26 - 0.08 * h)
    P.layer(heart(x, y, size, sx, rot), col, shadow=sh, rim=0.45, alpha=alpha)
    c, s = math.cos(rot), math.sin(rot)
    ox, oy = -0.10 * size * sx, -0.08 * size
    P.layer(heart(x + c * ox - s * oy, y + s * ox + c * oy, size * 0.58, sx, rot), mix(col, "#ffffff", 0.42),
            shadow=(2, 3, 3, 0.16), rim=0.3, alpha=alpha)


def flower(P, x, y, col, t, i, open_k=1.0):
    if open_k <= 0.01:
        return
    b = pulse(t) * (1.0 if i % 2 == 0 else 0.6)
    hy = y - (46 - 7 * b) * min(open_k, 1.0) - 7 * b
    sw = 0.06 * math.sin(1.4 * t + i)
    stem = np.array([[x - 2.5, y], [x + 2.5, y], [x + 2.5 + 46 * sw, hy], [x - 2.5 + 46 * sw, hy]])
    P.layer(stem, mix(GREEN, "#000000", 0.22), shadow=(2, 3, 3, 0.15), rim=0.0)
    hx = x + 46 * sw
    r = 13 * open_k
    angs = np.linspace(0, 2 * math.pi, 5, endpoint=False) + i
    P.layer([circle(hx + r * math.cos(a), hy + r * math.sin(a), 10.5 * open_k) for a in angs], col,
            shadow=(3, 4, 4, 0.2), rim=0.35)
    P.layer(circle(hx, hy, 7.5 * open_k), GOLD if col != GOLD else AMBER, shadow=(1, 2, 2, 0.15), rim=0.2)


def dove(P, x, y, t, k, facing):
    """A small paper dove: body, head, tail and one flapping wing."""
    f = math.sin(2 * math.pi * 2.2 * t + k)
    d = facing
    body = circle(x, y, 30, ry=13)
    head = circle(x + d * 30, y - 9, 11)
    tail = np.array([[x - d * 26, y - 2], [x - d * 56, y - 16], [x - d * 52, y + 10]])
    P.layer([body, head, tail], "#FFFFFF", shadow=(6, 12, 9, 0.18), rim=0.2)
    P.layer(np.array([[x + d * 34, y - 9], [x + d * 50, y - 5], [x + d * 34, y - 3]]), AMBER, shadow=None, rim=0.0)
    wing = np.array([[x - d * 10, y - 4], [x + d * 14, y - 4], [x - d * 2, y - 4 - 46 * f], [x - d * 30, y - 4 - 40 * f]])
    P.layer(wing, mix(SKY, "#ffffff", 0.72), shadow=(3, 5, 4, 0.14), rim=0.3)


def card(P, name, a, z, t):
    """A paper card in the practice's colour: its name and the campaign's words for it."""
    ki = back_out((t - a) / 0.7)
    ko = _ss(z, z + 0.9, t)
    if ki <= 0.0 or ko >= 1.0:
        return
    col = COLOR[name]
    cx, cy = 330 + cam(t, 0.3), 450 + 40 * ko
    hh = 108 * min(ki, 1.15)
    hw = 270
    alpha = 1.0 - ko
    rr = 26
    body = [np.array([[cx - hw + rr, cy - hh], [cx + hw - rr, cy - hh], [cx + hw, cy - hh + rr], [cx + hw, cy + hh - rr],
                      [cx + hw - rr, cy + hh], [cx - hw + rr, cy + hh], [cx - hw, cy + hh - rr], [cx - hw, cy - hh + rr]])]
    P.layer(body, mix(col, "#ffffff", 0.18), shadow=(6, 11, 11, 0.24 * alpha), rim=0.3, alpha=alpha)
    inner = [np.array([[cx - hw + 14 + rr, cy - hh + 14], [cx + hw - 14 - rr, cy - hh + 14], [cx + hw - 14, cy - hh + 14 + rr],
                       [cx + hw - 14, cy + hh - 14 - rr], [cx + hw - 14 - rr, cy + hh - 14], [cx - hw + 14 + rr, cy + hh - 14],
                       [cx - hw + 14, cy + hh - 14 - rr], [cx - hw + 14, cy - hh + 14 + rr]])]
    P.layer(inner, CREAM, shadow=(2, 4, 5, 0.14 * alpha), rim=0.0, alpha=alpha)
    if ki < 0.75:
        return
    ta = alpha * _ss(0.75, 1.0, ki)
    P.layer(heart(cx - hw + 54, cy - hh + 56, 40, 1.0, -0.15 + 0.05 * pulse(t)), col, shadow=(2, 3, 3, 0.2), rim=0.4, alpha=ta)
    P.text(name, SERIF, 40, (cx + 22, cy - hh + 70), col, shadow=None, alpha=ta)
    lines = WORDS[name]
    for j, ln in enumerate(lines):
        P.text(ln, ITALIC, 38, (cx, cy + 6 + 46 * j), NAVY, shadow=None, alpha=ta)


# ----------------------------------------------------------------- the frame

PAL = [   # (time, sky top, sky middle, horizon): morning, day, warm afternoon, golden rest
    (0.0, mix(SKY, "#ffffff", 0.62), mix(SKY, "#ffffff", 0.80), mix(GOLD, "#fff8ec", 0.70)),
    (INTRO_END, mix(SKY, "#ffffff", 0.50), mix(SKY, "#ffffff", 0.74), mix(GOLD, "#fffaf0", 0.82)),
    (WARM[0], mix(SKY, "#ffffff", 0.50), mix(SKY, "#ffffff", 0.74), mix(GOLD, "#fffaf0", 0.82)),
    (WARM[1], mix(SKY, "#ffffff", 0.46), mix(AMBER, "#ffffff", 0.78), mix(AMBER, "#fff4e4", 0.60)),
    (V2["fill"], mix(SKY, "#ffffff", 0.44), mix(AMBER, "#ffffff", 0.76), mix(AMBER, "#fff0dc", 0.55)),
    (TOTAL, mix(SKY, "#ffffff", 0.48), mix(AMBER, "#ffffff", 0.78), mix(AMBER, "#fff2e0", 0.58)),
]


def palette(t):
    for (ta, *ca), (tb, *cb) in zip(PAL, PAL[1:]):
        if t <= tb:
            u = _ss(ta, tb, t)
            return [a * (1 - u) + b * u for a, b in zip(ca, cb)]
    return PAL[-1][1:]


def rise(t, key, dist=260.0):
    """How far below its place a layer still is while it folds up (0 once in place)."""
    return (1.0 - back_out((t - RISE[key]) / 0.8)) * dist


def draw(P, t):
    pb = pulse(t)
    top, midc, hor = palette(t)
    P.fill_gradient(top, hor, mid=midc, mid_at=0.55)
    climax = _ss(V2["fill"], V2["fruit"], t) * (1.0 - 0.5 * _ss(MUSIC, MUSIC + 4.0, t))
    # ---- the sun rises in the intro and shines fullest at the climax
    sx = 1555.0 + cam(t, 0.12)
    sy = 238.0 + (1.0 - _ss(0.0, max(INTRO_END - 1.0, 2.0), t)) * 330.0
    shine = 0.6 * _ss(V1["face_line"], V1["face_line"] + 2.0, t) * (1 - _ss(V1["help"], V1["help"] + 2.0, t)) + climax
    rays = []
    for k in range(14):
        a = k * 2 * math.pi / 14 + 0.07 * t
        a1, a2 = a - 0.085, a + 0.085
        L = 170 + 10 * pb + 40 * shine
        rays.append(np.array([[sx + 96 * math.cos(a1), sy + 96 * math.sin(a1)], [sx + L * math.cos(a), sy + L * math.sin(a)],
                              [sx + 96 * math.cos(a2), sy + 96 * math.sin(a2)]]))
    P.layer(rays, mix(GOLD, "#ffffff", 0.45), shadow=(3, 5, 5, 0.12), rim=0.2)
    P.layer(circle(sx, sy, 98 + 3 * pb), mix(AMBER, "#ffffff", 0.18), shadow=(4, 6, 7, 0.18))
    P.layer(circle(sx, sy, 72 + 2 * pb), mix(GOLD, "#ffffff", 0.30), shadow=(2, 3, 4, 0.12))
    # ---- clouds slide in and drift
    for j, (cx, cy, r, v) in enumerate(((260, 300, 62, 7.0), (1260, 345, 44, 5.0), (430, 470, 38, -4.0), (1800, 470, 50, -6.0))):
        x = (cx + v * t + 300) % (W + 600) - 300 + cam(t, 0.2)
        k = _ss(0.2 + 0.3 * j, 1.4 + 0.3 * j, t)
        P.layer(cloud(x + (1 - k) * (-500 if v > 0 else 500), cy, r), CREAM, shadow=(4, 7, 8, 0.15), rim=0.0)
    # ---- hills
    P.layer(hills(650 + rise(t, "far"), 1.0, [(26, 900, 0.5 + cam(t, 0.3) / 140), (12, 410, 1.2)]),
            mix(GREEN, "#ffffff", 0.64), shadow=(0, -3, 8, 0.10))
    P.layer(hills(712 + rise(t, "mid"), 1.0, [(30, 720, 2.0 + cam(t, 0.5) / 115), (11, 300, 0.3)]),
            mix(GREEN, "#ffffff", 0.44), shadow=(0, -4, 9, 0.12))
    dx = cam(t, 0.7)
    P.layer(circle(960 + dx, 868 + rise(t, "island"), 430, ry=112, n=90), mix(GREEN, "#ffffff", 0.18), shadow=(0, -4, 9, 0.16))
    # ---- the lake and its mirror
    ly = rise(t, "lake", 300)
    P.layer(np.array([[-40, SHORE + ly], [W + 40, SHORE + ly], [W + 40, H + 40], [-40, H + 40]], float),
            mix(SKY, "#ffffff", 0.28), shadow=(0, -3, 6, 0.14), rim=0.6)
    g = tree_grow(t)
    ang = 0.010 * math.sin(1.05 * t) + 0.004 * math.sin(2.3 * t)
    wob = 5.0 * math.sin(1.7 * t)

    def flip(p):
        q = np.array(p, float).copy()
        q[:, 1] = SHORE + (SHORE - q[:, 1]) * 0.62 - 26
        q[:, 0] += wob * np.sin(q[:, 1] * 0.05 + 2.0 * t)
        return q

    refl = mix(mix(GREEN, SKY, 0.55), "#000000", 0.10)
    hearts = [(ev, heart_state(ev, t, g, dx, ang)) for ev in HEARTS]
    hearts = [(ev, s) for ev, s in hearts if s is not None]
    if g > 0 and ly < 1:
        for p in trunk_polys(ang, g, dx):
            P.layer(flip(p), refl, shadow=None, rim=0.0, alpha=0.42, grain=0.0)
        back, mid, _ = crown_polys(ang, g, pb, dx)
        if g > 0.3:
            P.layer([flip(back), flip(mid)], refl, shadow=None, rim=0.0, alpha=0.42 * _ss(0.3, 0.5, g), grain=0.0)
        for ev, (x, y, size, sxq, rot, h, al) in hearts:
            if h < 0.6:
                yy = SHORE + (SHORE - y) * 0.62 - 26
                if yy > SHORE + 8:
                    draw_heart(P, ev[2], x + wob * math.sin(yy * 0.05 + 2 * t), yy, size * 0.8, sxq, -rot, h, al, mirror=True)
    for yy, sp, ph in ((892, 14, 0.0), (955, -10, 1.3), (1022, 8, 2.1)):
        x = np.linspace(-130, W + 130, 130)
        off = (sp * t) % 180 - 90
        top_ = yy + ly + 4 * np.sin((x + off) / 90 + ph + 0.6 * t)
        P.layer(np.concatenate([np.stack([x + off, top_], 1), np.stack([x[::-1] + off, top_[::-1] + 7], 1)]),
                mix(SKY, "#ffffff", 0.62), shadow=None, rim=0.0, alpha=0.85)
    # ---- the tree
    if g > 0:
        P.layer(trunk_polys(ang, g, dx), KRAFT, shadow=(5, 8, 8, 0.24), rim=0.3)
        back, mid, front = crown_polys(ang, g, pb, dx)
        P.layer(back, mix(GREEN, "#000000", 0.20), shadow=(6, 10, 10, 0.26), rim=0.25)
        P.layer(mid, GREEN, shadow=(5, 8, 8, 0.24), rim=0.35)
        if front:
            P.layer(front, mix(GREEN, "#ffffff", 0.30), shadow=(5, 8, 8, 0.22), rim=0.4)
    # ---- cards (behind the floating hearts, in front of the sky)
    for name, a, z in CARDS:
        card(P, name, a, z, t)
    # ---- hearts and their confetti
    for ev, (x, y, size, sxq, rot, h, al) in sorted(hearts, key=lambda q: q[1][5]):
        draw_heart(P, ev[2], x, y, size, sxq, rot, h, al)
        u = t - ev[0]
        if 0.0 < u < 1.3:
            sx0, sy0 = spot_xy(ev[1], g, dx, ang)
            for k in range(7):
                a = k * 2 * math.pi / 7 + ev[1]
                d = 70 * (1 - math.exp(-4 * u))
                c = PRACTICE[(ev[1] + k) % 9][1] if k % 2 else mix(ev[2], "#ffffff", 0.4)
                P.layer(heart(sx0 + d * math.cos(a), sy0 + d * math.sin(a) + 40 * u * u, 15, 1.0, a), c,
                        shadow=(2, 3, 2, 0.15), rim=0.0, alpha=1.0 - _ss(0.7, 1.3, u))
    # ---- doves
    for k, (t0, ltr) in enumerate(DOVES):
        u = (t - t0) / 9.0
        if 0.0 <= u <= 1.0:
            x = -120 + (W + 240) * u if ltr else W + 120 - (W + 240) * u
            y = 360 + (k % 3) * 30 - 60 * math.sin(math.pi * u) + 8 * math.sin(2 * math.pi * 1.1 * t + k)
            dove(P, x, y, t, k, 1.0 if ltr else -1.0)
    # ---- the near banks and their flowers
    bk = rise(t, "banks", 220)
    P.layer(hills(965 + bk, 1.0, [(46, 900, 0.2), (10, 260, 1.0)], x0=-40, x1=560 + cam(t, 1.0)), GREEN, shadow=(3, -6, 10, 0.22))
    P.layer(hills(985 + bk, 1.0, [(40, 820, 2.4), (10, 240, 0.1)], x0=1380 + cam(t, 1.0), x1=W + 40), GREEN,
            shadow=(-3, -6, 10, 0.22))
    if bk < 40:
        for k, (x, y) in enumerate(FLOWERS):
            flower(P, x + cam(t, 1.0), y + bk, PRACTICE[(k * 4) % 9][1], t, k, pop((t - RISE["banks"] - 0.3 - 0.08 * k) / 0.5))
        for k, (x, y) in enumerate(MORE):
            flower(P, x + cam(t, 1.0), y, PRACTICE[(k * 2 + 1) % 9][1], t, k + 8, pop((t - MORE_T[k]) / 0.5))
    # ---- the title, cut from paper; its words hop when the blessing is sung
    drop = back_out((t - RISE["title"]) / 0.9)
    if drop > 0:
        ty = 152 - (1.0 - drop) * 220
        words = ["God", "Bless", "You!"]
        size = 104
        gap = P.text_width(" ", SERIF, size)
        widths = [P.text_width(w, SERIF, size) for w in words]
        x = 960 - (sum(widths) + 2 * gap) / 2
        for k, w in enumerate(words):
            hop = 0.0
            for ts, wi in HOPS:
                if wi == k and 0.0 <= t - ts < 0.42:
                    hop = max(hop, math.sin(math.pi * (t - ts) / 0.42))
            P.text(w, SERIF, size, (x + widths[k] / 2, ty - 20 * hop), NAVY, backing=MOUNT, back_px=9)
            x += widths[k] + gap
        sa = _ss(RISE["title"] + 0.6, RISE["title"] + 1.4, t)
        P.text("The Words of Mother’s Love That Bring Peace", ITALIC, 46, (960, 214 + 18 * (1 - sa)), ROSE,
               backing=MOUNT, back_px=7, alpha=sa)
        P.text("The Words of Mother’s Love Healing Concert", ITALIC, 30, (960, 1052), NAVY, backing=MOUNT, back_px=6,
               alpha=_ss(RISE["title"] + 1.2, RISE["title"] + 2.2, t))
    # from cream paper at the very start; the end never fades (the hold stays in the light)
    if t < 0.8:
        P.fade(_ss(0.0, 0.8, t), to=PP.rgb(CREAM))
