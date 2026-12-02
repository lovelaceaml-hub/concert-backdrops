"""Song 05, God Bless You! (songbook 247): 15 second style test, "The Paper Tree of Blessing".

Owner request (Anthony, 2026-12-01 and 2026-12-02): songs 1 to 9 lean fully into the Words of Mother's Love and
Peace campaign; each song a clearly different style, medium, palette and motion, calm, with the concert and the
theme readable. Song 5's medium: layered paper-cut illustration in bright daylight.

A blessing tree of cut paper stands on a little green island by a paper lake. On every second beat one of its
blossoms pops open as a paper heart in a practice colour (exact campaign paint values, engine/p3d/words.py);
each heart bounces gently on the beat, then lifts off and floats outward over the sky as a blessing, turning
like paper in the air. The lake mirrors the tree and its hearts. The song title is cut from paper at the top
with "The Words of Mother's Love That Bring Peace"; its words hop as the blessing is sung.

Rendered by engine/paper.py (CPU, numpy and Pillow) in the cloud (.github/workflows/style-test-s05.yml).
Audio: WINDOW of RECORDING (Drive folder root). The ver.3 recording is instrumental (no sung words in its music
sync), so the sung guide is used. Beat and word times below come from the music sync of that recording
(Drive, Status/Sync); they are suggestions until someone listens and confirms. No lyrics are kept here.
"""
import math

import numpy as np

import paper as PP
from paper import blob, circle, heart, hills, mix, rotate

TOTAL = 15.0
FPS = 30               # the cloud job sets OUT_FPS=60
WINDOW = (72.6, 87.6)  # seconds in RECORDING: the sister verse, from its first line to the end of its blessing
RECORDING = "05 God Bless You! (sung guide, for lyric timing).mp3"

# beats inside the clip (90.9 bpm) and the sung title words (clip seconds)
BEATS = [0.62, 1.28, 1.94, 2.58, 3.24, 3.88, 4.52, 5.18, 5.82, 6.48, 7.14, 7.80, 8.46, 9.12, 9.76, 10.42,
         11.06, 11.70, 12.36, 13.02, 13.66, 14.30]
DOWNBEATS = [1.94, 4.52, 7.14, 9.76, 12.36]
SUNG = [(3.88, 0), (4.04, 1), (4.32, 2), (7.48, 0), (8.94, 1), (9.46, 2)]   # (time, word of the title)

# the campaign's nine practice colours, in order (engine/p3d/words.py)
PRACTICE = [
    ("Greeting", "#EA5A5E"), ("Gratitude", "#F2B25E"), ("Apology", "#F6CE46"),
    ("Inclusiveness", "#5ABA5A"), ("Concession", "#62B2FA"), ("Respect", "#667AF6"),
    ("Encouragement", "#9E6AF6"), ("Consideration", "#EE62A6"), ("Compliment", "#364E96"),
]
GREEN, SKY, GOLD, AMBER, NAVY, ROSE, BLUE = "#5ABA5A", "#62B2FA", "#F6CE46", "#F2B25E", "#364E96", "#EE62A6", "#667AF6"
CREAM = "#FFFBF2"
KRAFT = "#C8935E"      # the tree's trunk: plain kraft paper

SHORE = 838.0          # the lake's far edge
BASE = (960.0, 792.0)  # foot of the tree
CROWN = (960.0, 478.0)
# the nine hearts: where each opens on the crown, and when (every second beat from the first bar)
SPOTS = [(806, 462), (1108, 430), (906, 360), (1022, 538), (1172, 532), (748, 556), (968, 476), (862, 572),
         (1064, 350)]
OPEN = [1.28, 2.58, 3.88, 5.18, 6.48, 7.80, 9.12, 10.42, 11.70]
REST = 2.4             # seconds a heart stays on the tree before it lifts off
HEART = 96.0           # heart height in pixels

SERIF = PP.font("cormorant-garamond-latin-600-normal.ttf")
ITALIC = PP.font("cormorant-garamond-latin-500-italic.ttf")


def _ss(a, b, x):
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def pulse(t, k=7.0):
    """1 on each beat, falling away quickly; a downbeat a little stronger."""
    past = [b for b in BEATS if b <= t]
    if not past:
        return 0.0
    b = past[-1]
    return math.exp(-(t - b) * k) * (1.25 if b in DOWNBEATS else 1.0)


def pop(u):
    """A paper blossom popping open: 0 before, overshoots, settles at 1."""
    if u <= 0:
        return 0.0
    return max(0.0, 1.0 - math.exp(-6.0 * u) * math.cos(9.0 * u))


def back_out(u):
    u = min(max(u, 0.0), 1.0) - 1.0
    return 1.0 + 2.7 * u ** 3 + 1.7 * u ** 2


def heart_state(i, t):
    """Centre, size, sideways squeeze, rotation, height above the paper (0 on the tree) and opacity."""
    x0, y0 = SPOTS[i]
    t0 = OPEN[i]
    s = pop((t - t0) / 0.55)
    if s <= 0.0:
        return None
    lift = t - (t0 + REST)
    sway = 0.04 * math.sin(1.1 * t + i)
    if lift <= 0:
        size = HEART * s * (1.0 + 0.07 * pulse(t))
        return x0, y0, size, min(1.0, 0.25 + 0.75 * s), sway, 0.0, 1.0
    # lift off: up and outward from the crown, turning like a paper heart in the air
    dx = x0 - CROWN[0]
    dirx = (1.0 if dx >= 0 else -1.0) * (1.0 + min(abs(dx) / 200.0, 0.8))   # mostly sideways, clear of the title
    a = lift
    x = x0 + dirx * (34 * a + 14 * a * a) + 14 * math.sin(1.6 * a + i)
    y = y0 - (22 * a + 7 * a * a) - 10 * math.sin(1.2 * a)
    if y < 330:   # stay below the title and its line: rise more slowly near them
        y = 330 - (330 - y) * 0.3
    sx = 0.45 + 0.55 * abs(math.cos(1.5 * a + 0.3 * i))
    rot = sway + 0.22 * math.sin(1.3 * a + i)
    size = HEART * (1.0 + 0.05 * a)
    alpha = 1.0 - _ss(5.5, 7.5, a)
    return x, y, size, sx, rot, min(a / 2.5, 1.0), alpha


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


def cloud(cx, cy, r):
    return [circle(cx - 1.1 * r, cy + 0.2 * r, 0.62 * r), circle(cx - 0.35 * r, cy - 0.25 * r, 0.82 * r),
            circle(cx + 0.55 * r, cy - 0.05 * r, 0.7 * r), circle(cx + 1.15 * r, cy + 0.25 * r, 0.5 * r),
            np.array([[cx - 1.5 * r, cy + 0.3 * r], [cx + 1.5 * r, cy + 0.3 * r], [cx + 1.5 * r, cy + 0.75 * r],
                      [cx - 1.5 * r, cy + 0.75 * r]])]


def trunk_polys(ang):
    bx, by = BASE
    trunk = np.array([[bx - 40, by + 8], [bx - 26, by - 90], [bx - 20, by - 200], [bx - 16, by - 270],
                      [bx + 16, by - 270], [bx + 20, by - 200], [bx + 28, by - 90], [bx + 44, by + 8]], float)
    br = [np.array([[bx - 12, by - 200], [bx - 120, by - 300], [bx - 104, by - 314], [bx + 4, by - 226]], float),
          np.array([[bx + 10, by - 180], [bx + 130, by - 280], [bx + 142, by - 262], [bx + 18, by - 150]], float),
          np.array([[bx - 6, by - 260], [bx - 30, by - 360], [bx - 12, by - 364], [bx + 8, by - 262]], float)]
    return [rotate(p, bx, by, ang) for p in [trunk] + br]


def crown_polys(ang, grow):
    cx, cy = CROWN
    out = []
    for (x, y, r, ry, b, d, ph) in ((0, 0, 300, 205, 11, 0.10, 0.0), (0, 12, 258, 172, 9, 0.12, 0.7)):
        out.append(blob(cx + x, cy + y, r * grow, bumps=b, depth=d, phase=ph, ry=ry * grow))
    # small lighter leaf clusters catching the sun, layered on the crown like cut paper scallops
    front = [blob(cx + dx, cy + dy, r * grow, bumps=6, depth=0.16, phase=ph)
             for dx, dy, r, ph in ((-170, -40, 62, 0.4), (-60, -120, 66, 1.1), (90, -110, 58, 2.0),
                                   (190, -20, 60, 0.8), (-110, 80, 56, 1.7), (120, 90, 54, 2.6), (0, 10, 50, 0.2))]
    return [rotate(p, BASE[0], BASE[1], ang) for p in out] + [[rotate(p, BASE[0], BASE[1], ang) for p in front]]


def flower(P, x, y, col, t, i):
    b = pulse(t) * (1.0 if i % 2 == 0 else 0.6)
    hy = y - 46 - 7 * b
    sw = 0.06 * math.sin(1.4 * t + i)
    stem = np.array([[x - 2.5, y], [x + 2.5, y], [x + 2.5 + 46 * sw, hy], [x - 2.5 + 46 * sw, hy]])
    P.layer(stem, mix(GREEN, "#000000", 0.22), shadow=(2, 3, 3, 0.15), rim=0.0)
    hx = x + 46 * sw
    angs = np.linspace(0, 2 * math.pi, 5, endpoint=False) + i
    petals = [circle(hx + 13 * math.cos(a), hy + 13 * math.sin(a), 10.5) for a in angs]
    P.layer(petals, col, shadow=(3, 4, 4, 0.2), rim=0.35)
    P.layer(circle(hx, hy, 7.5), GOLD if col != GOLD else AMBER, shadow=(1, 2, 2, 0.15), rim=0.2)


def draw(P, t):
    pb = pulse(t)
    # ---- sky: pale campaign sky blue warming to a cream horizon
    P.fill_gradient(mix(SKY, "#ffffff", 0.50), mix(GOLD, "#fffaf0", 0.82), mid=mix(SKY, "#ffffff", 0.74), mid_at=0.55)
    # ---- the sun with turning paper rays
    sx, sy = 1555.0, 238.0
    rays = []
    for k in range(14):
        a = k * 2 * math.pi / 14 + 0.07 * t
        a1, a2 = a - 0.085, a + 0.085
        rays.append(np.array([[sx + 96 * math.cos(a1), sy + 96 * math.sin(a1)],
                              [sx + (170 + 10 * pb) * math.cos(a), sy + (170 + 10 * pb) * math.sin(a)],
                              [sx + 96 * math.cos(a2), sy + 96 * math.sin(a2)]]))
    P.layer(rays, mix(GOLD, "#ffffff", 0.45), shadow=(3, 5, 5, 0.12), rim=0.2)
    P.layer(circle(sx, sy, 98 + 3 * pb), mix(AMBER, "#ffffff", 0.18), shadow=(4, 6, 7, 0.18))
    P.layer(circle(sx, sy, 72 + 2 * pb), mix(GOLD, "#ffffff", 0.30), shadow=(2, 3, 4, 0.12))
    # ---- drifting paper clouds
    for cx, cy, r, v in ((260, 300, 62, 9.0), (1260, 345, 44, 6.0), (430, 470, 38, -5.0), (1800, 470, 50, -7.0)):
        P.layer(cloud(cx + v * t, cy, r), CREAM, shadow=(4, 7, 8, 0.15), rim=0.0)
    # ---- far and middle hills
    P.layer(hills(650, 1.0, [(26, 900, 0.5), (12, 410, 1.2)]), mix(GREEN, "#ffffff", 0.64), shadow=(0, -3, 8, 0.10))
    P.layer(hills(712, 1.0, [(30, 720, 2.0), (11, 300, 0.3)]), mix(GREEN, "#ffffff", 0.44), shadow=(0, -4, 9, 0.12))
    # ---- the island the tree stands on
    P.layer(circle(960, 868, 430, ry=112, n=90), mix(GREEN, "#ffffff", 0.18), shadow=(0, -4, 9, 0.16))
    # ---- the paper lake, mirroring the tree and its hearts
    lake = np.array([[-40, SHORE], [W + 40, SHORE], [W + 40, H + 40], [-40, H + 40]], float)
    P.layer(lake, mix(SKY, "#ffffff", 0.28), shadow=(0, -3, 6, 0.14), rim=0.6)
    ang = 0.010 * math.sin(1.05 * t) + 0.004 * math.sin(2.3 * t)
    grow = 1.0 + 0.012 * pb
    wob = 5.0 * math.sin(1.7 * t)

    def flip(p):
        q = p.copy()
        q[:, 1] = SHORE + (SHORE - q[:, 1]) * 0.62 - 26
        q[:, 0] += wob * np.sin(q[:, 1] * 0.05 + 2.0 * t)
        return q

    refl = mix(mix(GREEN, SKY, 0.55), "#000000", 0.10)
    for p in trunk_polys(ang):
        P.layer(flip(p), refl, shadow=None, rim=0.0, alpha=0.42, grain=0.0)
    cr = crown_polys(ang, grow)
    P.layer([flip(p) for p in cr[:2]], refl, shadow=None, rim=0.0, alpha=0.42, grain=0.0)
    for i, (name, col) in enumerate(PRACTICE):
        st = heart_state(i, t)
        if st is not None and st[5] < 0.6:
            x, y, size, sxq, rot, h, al = st
            yy = SHORE + (SHORE - y) * 0.62 - 26
            if yy > SHORE + 8:
                draw_heart(P, col, x + wob * math.sin(yy * 0.05 + 2 * t), yy, size * 0.8, sxq, -rot, h, al, mirror=True)
    # paper ripples drifting across the water
    for yy, sp, ph in ((892, 14, 0.0), (955, -10, 1.3), (1022, 8, 2.1)):
        x = np.linspace(-130, W + 130, 130)
        off = (sp * t) % 180 - 90
        top = yy + 4 * np.sin((x + off) / 90 + ph + 0.6 * t)
        strip = np.concatenate([np.stack([x + off, top], 1), np.stack([x[::-1] + off, top[::-1] + 7], 1)])
        P.layer(strip, mix(SKY, "#ffffff", 0.62), shadow=None, rim=0.0, alpha=0.85)
    # ---- the tree of blessing
    tps = trunk_polys(ang)
    P.layer(tps, KRAFT, shadow=(5, 8, 8, 0.24), rim=0.3)
    P.layer(cr[0], mix(GREEN, "#000000", 0.20), shadow=(6, 10, 10, 0.26), rim=0.25)
    P.layer(cr[1], GREEN, shadow=(5, 8, 8, 0.24), rim=0.35)
    P.layer(cr[2], mix(GREEN, "#ffffff", 0.30), shadow=(5, 8, 8, 0.22), rim=0.4)
    # ---- hearts on the tree, then floating away as blessings (the highest ones drawn last)
    states = [(i, heart_state(i, t)) for i in range(9)]
    states = [(i, s) for i, s in states if s is not None]
    for i, st in sorted(states, key=lambda q: q[1][5]):
        x, y, size, sxq, rot, h, al = st
        if h == 0.0:
            x, y = rotate(np.array([[x, y]], float), BASE[0], BASE[1], ang)[0]
        draw_heart(P, PRACTICE[i][1], x, y, size, sxq, rot, h, al)
        # a little burst of paper confetti as it pops
        u = t - OPEN[i]
        if 0.0 < u < 1.3:
            for k in range(7):
                a = k * 2 * math.pi / 7 + i
                d = 70 * (1 - math.exp(-4 * u))
                cx = SPOTS[i][0] + d * math.cos(a)
                cy = SPOTS[i][1] + d * math.sin(a) + 40 * u * u
                c = PRACTICE[(i + k) % 9][1] if k % 2 else mix(PRACTICE[i][1], "#ffffff", 0.4)
                P.layer(heart(cx, cy, 15, 1.0, a), c, shadow=(2, 3, 2, 0.15), rim=0.0, alpha=1.0 - _ss(0.7, 1.3, u))
    # ---- the near banks with paper flowers that nod on the beat
    P.layer(hills(965, 1.0, [(46, 900, 0.2), (10, 260, 1.0)], x0=-40, x1=560), GREEN, shadow=(3, -6, 10, 0.22))
    P.layer(hills(985, 1.0, [(40, 820, 2.4), (10, 240, 0.1)], x0=1380, x1=PP.W + 40), GREEN, shadow=(-3, -6, 10, 0.22))
    for k, (x, y) in enumerate(((70, 980), (170, 952), (285, 958), (395, 990), (1490, 1000), (1600, 975),
                                (1720, 968), (1840, 990))):
        flower(P, x, y, PRACTICE[(k * 4) % 9][1], t, k)
    # ---- the title, cut from paper; its words hop as they are sung
    drop = back_out((t - 0.25) / 0.9)
    ty = 152 - (1.0 - drop) * 220
    words = ["God", "Bless", "You!"]
    size = 104
    gap = P.text_width(" ", SERIF, size)
    widths = [P.text_width(w, SERIF, size) for w in words]
    x = 960 - (sum(widths) + 2 * gap) / 2
    for k, w in enumerate(words):
        hop = 0.0
        for ts, wi in SUNG:
            if wi == k and 0.0 <= t - ts < 0.42:
                hop = max(hop, math.sin(math.pi * (t - ts) / 0.42))
        P.text(w, SERIF, size, (x + widths[k] / 2, ty - 20 * hop), NAVY, backing="#FFFDF6", back_px=9)
        x += widths[k] + gap
    sa = _ss(0.9, 1.7, t)
    if sa > 0:
        P.text("The Words of Mother’s Love That Bring Peace", ITALIC, 46, (960, 214 + 18 * (1 - sa)), ROSE,
               backing="#FFFDF6", back_px=7, alpha=sa)
    ca = _ss(1.6, 2.6, t)
    if ca > 0:
        P.text("The Words of Mother’s Love Healing Concert", ITALIC, 30, (960, 1052), NAVY,
               backing="#FFFDF6", back_px=6, alpha=ca)
    P.fade(_ss(0.0, 0.4, t) * (1.0 - _ss(TOTAL - 0.6, TOTAL, t)))


W, H = PP.W, PP.H
