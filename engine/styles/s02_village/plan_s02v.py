"""Song 02, The Rose: "Where Love Reaches, Spring Comes" (approved design project-docs/concert-bible/songs/s02.md,
reflecting the Mother's Love and Peace Day campaign, 2026-12-02).

The timeline: one warm window in a moonlit winter village; kind words pass from it to the next house, down the
street, over the hills and round the world; each place the love reaches lights warm, its snow melts and carnations
open; Respect, Inclusiveness and Encouragement are the kind words the story calls for. Times are seconds of the
recording (Music sync); only numbers are kept here, never the song's words.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "s02_moon"))
import plan_s02m as M  # noqa: E402  (music data, bookend windows, shared timing helpers)

R = M.R
FPS = 60
MUSIC_END, TOTAL, WORLD_IN = M.MUSIC_END, M.TOTAL, M.WORLD_IN
CORNER, CORNER_FADE = M.CORNER, M.CORNER_FADE
ss, keys, strike = M.ss, M.keys, M.strike
SEED_BURST, FULL_BLOOM = 175.68, 196.36

# the exact campaign wording and colours (engine/p3d/words.py); (label, lines, colour, travel start, shown, fade
# start, fade end, from house, to house)
WORDS = [
    ("RESPECT", ["“I’d love to hear more", "about your thoughts.”"], "#667AF6", 32.28, 34.20, 39.60, 40.70),
    ("INCLUSIVENESS", ["“It’s okay. I understand.”"], "#5ABA5A", 68.20, 70.64, 76.10, 77.20),
    ("ENCOURAGEMENT", ["“I’ll pray (or root) for you.", "Everything will go well.”"], "#9E6AF6", 164.46, 166.34, 172.40, 173.50),
]

# kind words in other languages passing between places (short everyday words, not the song's)
SMALL = ["Gracias", "Merci", "Danke", "Grazie", "Obrigado", "ありがとう", "고마워요", "Cheer up!", "Thank you", "감사합니다",
         "Спасибо", "Salamat", "Asante", "धन्यवाद"]

# ---------------------------------------------------------------------------------------------- the village
# houses: (x, y, half width) in the village layer; row 0 is the far street, row 2 the near one. The home (where
# the love begins) and the shut house (fear) are named.
HOUSES = []
for row, (y, w, xs) in enumerate([(-0.10, 0.034, [-0.78, -0.61, -0.44, -0.27, -0.10, 0.07, 0.24, 0.41, 0.58, 0.75]),
                                  (-0.205, 0.048, [-0.72, -0.49, -0.26, -0.03, 0.20, 0.43, 0.66, 0.88]),
                                  (-0.345, 0.066, [-0.30, -0.02, 0.27, 0.56, 0.84])]):
    for k, x in enumerate(xs):
        HOUSES.append((x + 0.02 * math.sin(k * 2.3 + row), y + 0.008 * math.sin(k * 1.7 + row), w))
HOME = 12            # row 1, the near-middle street
NEIGHBOUR = 13
SHUT = 20            # a house on the near street, frosted and closed (fear)


def _order():
    """The order the love reaches the houses: outward from the home, nearest first."""
    hx, hy, _ = HOUSES[HOME]
    rest = [i for i in range(len(HOUSES)) if i not in (HOME, NEIGHBOUR, SHUT)]
    rest.sort(key=lambda i: math.hypot(HOUSES[i][0] - hx, (HOUSES[i][1] - hy) * 2.5))
    return rest


def _lit_times():
    """When each house lights: the home from the start; the neighbour when Respect arrives; the street on the
    downbeats after it; the shut house when Inclusiveness reaches it; the rest of the village before the long
    night; anything left on the burst."""
    t = {HOME: -1.0, NEIGHBOUR: WORDS[0][4]}
    order = _order()
    beats = [b for b in R.downbeats if 41.0 <= b <= 66.0][::2] + [b for b in R.downbeats if 78.0 <= b <= 104.0][::2]
    for i, b in zip(order, beats):
        t[i] = b
    for i in order:
        t.setdefault(i, SEED_BURST)
    t[SHUT] = 76.10
    return t


LIT = _lit_times()

# --------------------------------------------------------------------------------------------- seasons, light
SNOW = [(0, 0.0), (WORLD_IN, 0.6), (40.0, 0.45), (108.2, 0.5), (126.9, 0.8), (164.5, 0.7), (SEED_BURST, 0.6),
        (178.0, 0.0)]
SPRING = [(0, 0.0), (SEED_BURST, 0.0), (190.68, 1.0)]
FAR = [(0, 0.0), (SEED_BURST - 0.4, 0.0), (190.68, 1.0)]       # the villages on the hills light up
DAWN = [(0, 0.0), (180.0, 0.0), (198.2, 0.65), (205.7, 0.45), (TOTAL, 0.40)]   # a warm, soft glow (the night end card stays readable)
CLOUD = [(0, 0.0), (108.2, 0.0), (126.9, 0.8), (150.0, 1.0), (164.46, 0.9), (166.34, 0.0)]
WORLD = M.WORLD
PETALS = [(0, 0.0), (SEED_BURST, 0.0), (185.0, 0.7), (FULL_BLOOM, 1.0), (MUSIC_END, 0.8), (TOTAL, 0.5)]

# the camera never stands still: (time, zoom, focus x, focus y, rise); moves start and land on the music
CAMERA = [(0.0, 1.00, 0.0, -0.05, 0.0), (WORLD_IN, 1.00, -0.05, -0.10, 0.0), (28.3, 1.10, -0.10, -0.20, 0.0),
          (34.20, 1.18, -0.08, -0.21, 0.0), (54.78, 1.08, 0.10, -0.20, 0.0), (68.20, 1.14, 0.30, -0.22, 0.0),
          (76.10, 1.20, 0.26, -0.27, 0.0), (108.22, 1.02, 0.0, -0.10, 0.0), (126.94, 0.98, 0.10, -0.02, 0.0),
          (164.46, 1.00, 0.0, -0.05, 0.0), (SEED_BURST, 1.06, -0.05, -0.15, 0.0), (190.68, 1.00, 0.0, -0.05, 0.10),
          (FULL_BLOOM, 1.03, 0.0, -0.08, 0.25), (203.50, 1.00, 0.0, 0.0, 0.45), (TOTAL, 1.01, 0.0, 0.0, 0.5)]


def camera(t, vox=0.0):
    z = keys([(k[0], k[1]) for k in CAMERA], t)
    fx = keys([(k[0], k[2]) for k in CAMERA], t)
    fy = keys([(k[0], k[3]) for k in CAMERA], t)
    rise = keys([(k[0], k[4]) for k in CAMERA], t)
    z *= (1.0 + 0.004 * vox) * (1.0 + 0.010 * math.sin(t * 0.137 + 0.5) + 0.005 * math.sin(t * 0.311 + 2.1))
    dx = 0.022 * math.sin(t * 0.083) + 0.010 * math.sin(t * 0.197 + 1.3) + 0.005 * math.sin(t * 0.41 + 0.4)
    dy = 0.008 * math.sin(t * 0.121 + 2.0) + 0.004 * math.sin(t * 0.29 + 0.7)
    return z, (fx * (1.0 - 1.0 / z) + dx, fy * (1.0 - 1.0 / z) + dy), rise


def house_state(i, t, beat):
    """(warmth 0..1, frost 0..1) of house i at time t."""
    t0 = LIT.get(i, 1e9)
    warm = ss(t0, t0 + 1.2, t)
    if t0 > 0:
        warm = max(warm, 0.0)
    warm *= 0.92 + 0.08 * beat
    frost = 0.0
    if i == SHUT:
        frost = ss(60.0, 66.0, t) * (1.0 - ss(76.1, 78.5, t))
    return warm, frost


def bubble_paths(t):
    """The kind words in flight: (text or word index, x0, y0, x1, y1, progress, alpha, size) in village terms."""
    out = []
    # the three expressions: they leave a house, travel, and are shown large (drawn on the screen by the film)
    srcs = [(HOME, NEIGHBOUR), (HOME, SHUT), (HOME, None)]
    for k, (label, lines, col, t0, t1, f0, f1) in enumerate(WORDS):
        if t0 <= t <= t1 + 0.3:
            a, b = srcs[k]
            x0, y0, _ = HOUSES[a]
            if b is None:
                x1, y1 = 0.0, 0.25
            else:
                x1, y1, _ = HOUSES[b]
            out.append(("word", k, x0, y0 + 0.05, x1, y1 + 0.06, ss(t0, t1, t), 1.0 - ss(t1, t1 + 0.3, t), 0.0))
    # small kind words in many languages hopping between lit houses, more as the love grows; across the hills
    # after the burst
    start = 80.0
    k = 0
    tt = start
    while tt < min(t, MUSIC_END) + 0.01:
        life = 4.0
        if tt <= t <= tt + life:
            j = int(tt * 7) % len(HOUSES)
            lit = [i for i in range(len(HOUSES)) if LIT.get(i, 1e9) < tt]
            if len(lit) >= 2:
                a = lit[(k * 5) % len(lit)]
                b = lit[(k * 7 + 3) % len(lit)]
                x0, y0, _ = HOUSES[a]
                x1, y1, _ = HOUSES[b]
                if tt > SEED_BURST:
                    x1, y1 = (-0.85 + 1.7 * ((k * 0.37) % 1.0)), 0.02 + 0.06 * ((k * 0.61) % 1.0)
                u = (t - tt) / life
                out.append(("small", SMALL[k % len(SMALL)], x0, y0 + 0.06, x1, y1 + 0.12, u,
                            ss(0.0, 0.12, u) * (1.0 - ss(0.8, 1.0, u)), 1.0))
            del j
        step = 4.6 if tt < SEED_BURST else 1.1
        if 108.0 < tt < 164.0:
            step = 9.0
        tt += step
        k += 1
    return out


def state(t):
    tm = min(t, MUSIC_END - 0.01)
    music = 1.0 if t < MUSIC_END else math.exp(-(t - MUSIC_END) / 1.5)
    beat = R.beat(tm) * music
    down = R.downbeat(tm, 0.8) * music
    vox = min(1.0, R.env("vocals", tm)) * music
    hi = min(1.0, R.env("strings_high", tm) * 1.5) * music
    u = {}
    zoom, pan, rise = camera(t, vox)
    u["uZoom"], u["uPan"], u["uRise"] = zoom, pan, rise
    u["uMusic"] = (beat, down, vox, hi)
    u["uWorld"] = keys(WORLD, t)
    u["uSnow"] = keys(SNOW, t)
    u["uSpring"] = keys(SPRING, t)
    u["uFar"] = keys(FAR, t)
    u["uDawn"] = keys(DAWN, t)
    u["uCloud"] = keys(CLOUD, t)
    u["uPetals"] = keys(PETALS, t)
    u["uBurst"] = (strike(SEED_BURST, t, 2.0), strike(FULL_BLOOM, t, 1.6))
    w = M._W[min(int(t * FPS), len(M._W) - 1)]
    u["uWind"] = (w[0], w[1])
    hs = []
    for i in range(len(HOUSES)):
        warm, frost = house_state(i, t, beat)
        x, y, hw = HOUSES[i]
        hs.append((x, y, hw, warm))
        if i == SHUT:
            u["uShutFrost"] = frost
    u["uHouses"] = hs
    # the moon glides to where the shared Earth forms (picture centre, 0.12 up) and hands over to it
    g = ss(200.10, 203.50, t)
    u["uMoon"] = (0.66 + (0.0 - 0.66) * g, 0.32 + (0.12 - 0.32) * g, 1.0 - ss(203.6, 205.2, t))
    u["bubbles"] = bubble_paths(t)
    ph = None
    for k, (label, lines, col, t0, t1, f0, f1) in enumerate(WORDS):
        if t1 <= t <= f1:
            ph = (k, ss(t1, t1 + 0.5, t) * (1.0 - ss(f0, f1, t)))
    u["word"] = ph
    return u


def cues():
    rows = [("Section %d" % (k + 1), s) for k, s in enumerate(R.sections)]
    rows += [("World appears", WORLD_IN), ("Respect given", WORDS[0][4]), ("Inclusiveness given", WORDS[1][4]),
             ("The shut house opens", 76.1), ("Encouragement given", WORDS[2][4]), ("Spring breaks out", SEED_BURST),
             ("Full spring", FULL_BLOOM), ("The moon becomes the Earth", 203.5),
             ("Music ends and calm hold begins", MUSIC_END), ("End", TOTAL)]
    return sorted(rows, key=lambda r: r[1])


if __name__ == "__main__":
    import json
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
        live = [[n, round(s, 4), (TOTAL if n.startswith("Music ends") else None)] for n, s in rows if s < TOTAL - 1e-6]
        fo.write("# Song 02, The Rose (Where Love Reaches, Spring Comes): cue markers in seconds, for engine/live.py\n")
        fo.write("TOTAL = %r\n" % TOTAL)
        fo.write("CUES = " + json.dumps(live, indent=1).replace("null", "None") + "\n")
    print(len(rows), "cues written to", out)
