"""The timeline of Song 02, The Rose, in the watercolour style: every change placed on the Music sync of the
organisers' recording (Drive: Status/Sync/02 The Rose/sync.json and words.json, sha256 45ba01ba...).

Only times are kept here, never the words of the song (they stay in Drive). Times are seconds of the recording;
the music ends at 212.24 s and a calm 15 second hold follows, so the film is 227.25 s.

Sections found by the sync (cues.csv): 0.00, 32.28, 54.78, 108.22, 126.94, 164.46, 190.68.
How the picture follows the song:
  0 to 32       verse 1: winter page, cool washes, snow; the title; a bare stem and a closed silver bud.
                Greeting is painted in as the third "some say" line begins.
  32 to 61      the turn ("I say love ... a flower ... seed"): the snow thins, the first warmth comes in, the bud
                grows; one golden drop lands in its heart exactly on "seed" (59.28).
  61 to 65      the breath before verse 2 (the music rests at about 64): nothing moves but the wet paint.
  65 to 127     verse 2, the fears: the leaves unfold ("breaking" 70.64, "dance" 78.40); Inclusiveness lands on
                "breaking"; Encouragement lands on "chance" (93.54); the third ring of the rose is painted.
  127 to 159    the long lonely road: Consideration lands at 130.6; colour drops on the downbeats.
  160 to 176    "remember ... winter ... bitter snow" (164.32, 171.74): the snow returns, heavier.
  175.6         "seed": the snow stops.
  176 to 203    spring (183.12, 188.78) to "rose" (196.36): warmth floods in, the rose opens ring by ring, the
                nine hearts bloom on the downbeats, the nine-colour wreath, full bloom on "rose"; Compliment.
  203 to 212    the last notes: stillness.
  212 to 227    the hold: the concert's name painted in under the title; the rose breathes. Never black.
"""
import json
import os

import numpy as np

MUSIC_END = 212.244
TOTAL = 227.25

CARD = ["The Words of Mother’s Love", "Healing Concert"]

# the exact campaign wording (engine/p3d/words.py)
PHRASES = {
    "Greeting": ["“How are you?”"],
    "Inclusiveness": ["“It’s okay. I understand.”"],
    "Encouragement": ["“I’ll pray (or root) for you.", "Everything will go well.”"],
    "Consideration": ["“Can I give you a hand", "with anything?”"],
    "Compliment": ["“You’re amazing.", "You’re doing great!”"],
}
INK = {"Greeting": "#EA5A5E", "Inclusiveness": "#5ABA5A", "Encouragement": "#9E6AF6", "Consideration": "#EE62A6",
       "Compliment": "#364E96"}
CAMPAIGN_ORDER = ["Greeting", "Gratitude", "Apology", "Inclusiveness", "Concession", "Respect", "Encouragement",
                  "Consideration", "Compliment"]

# (label, reveal start, reveal end = the sung moment it lands on, fade start, fade end); one at a time
WORDS = [
    ("Greeting", 20.40, 22.94, 30.42, 32.28),
    ("Inclusiveness", 68.20, 70.64, 84.78, 86.66),
    ("Encouragement", 90.60, 93.54, 111.94, 113.82),
    ("Consideration", 128.30, 130.74, 155.10, 157.22),
    ("Compliment", 194.42, 197.28, 209.48, 211.52),
]
WORD_POS = (0.43, -0.03)

# downbeats of the recording (sync.json; the drops of colour and the gentle pulse use them)
DOWNBEATS = [0.42, 1.8, 2.74, 3.22, 3.68, 5.52, 6.0, 6.94, 7.9, 10.7, 11.64, 13.5, 14.44, 16.3, 17.2, 18.16, 19.14,
             20.54, 21.02, 22.94, 24.76, 25.72, 28.52, 30.42, 32.28, 33.22, 37.04, 37.92, 40.72, 44.44, 48.22, 50.06,
             51.94, 54.78, 55.7, 57.58, 58.52, 59.48, 60.42, 61.36, 62.28, 63.2, 64.14, 65.98, 66.96, 69.72, 70.7,
             71.66, 74.46, 75.4, 77.2, 79.18, 81.02, 81.96, 82.88, 83.82, 84.78, 85.72, 86.66, 87.6, 88.52, 89.0,
             89.74, 91.34, 92.24, 93.0, 93.78, 96.0, 96.96, 98.54, 99.3, 100.02, 100.72, 101.18, 101.64, 102.1,
             104.0, 104.48, 105.38, 106.8, 107.26, 108.22, 110.1, 111.0, 111.94, 112.9, 113.82, 114.76, 115.68,
             116.64, 117.58, 118.98, 119.72, 123.2, 126.94, 130.74, 134.48, 138.2, 140.06, 141.94, 145.66, 147.54,
             148.5, 149.44, 150.36, 152.26, 153.22, 154.12, 156.0, 156.94, 157.86, 160.72, 164.46, 166.34, 168.2,
             172.0, 172.9, 175.68, 178.52, 179.44, 180.4, 183.24, 184.16, 186.08, 188.84, 189.74, 190.68, 191.64,
             193.48, 194.42, 196.32, 197.28, 198.22, 199.14, 200.1, 201.04, 201.96, 202.88, 205.7, 206.64, 208.54,
             209.48, 210.56, 211.52]
SECTIONS = [0.0, 32.28, 54.78, 108.22, 126.94, 164.46, 190.68]

# drops of colour: every second downbeat of the lonely road, every downbeat of the spring
DROP_TIMES = [b for b in DOWNBEATS if 134.0 <= b <= 157.9][::2] + [b for b in DOWNBEATS if 176.0 <= b <= 203.0]
# the nine hearts, one per downbeat from "spring", in campaign order
HEART_TIMES = [b for b in DOWNBEATS if b >= 183.2][:9]
SEED_DROP = 59.28


def _ss(a, b, x):
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def keys(k, t):
    """Smooth value through (time, value) keys."""
    if t <= k[0][0]:
        return k[0][1]
    for (t0, v0), (t1, v1) in zip(k, k[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * _ss(t0, t1, t)
    return k[-1][1]


WINTER = [(0, 0.0), (6.0, 1.0), (47.98, 1.0), (61.3, 0.75), (126.9, 0.55), (160.2, 0.55), (172.0, 0.8),
          (175.6, 0.8), (189.0, 0.0)]
WARM = [(0, 0.0), (47.98, 0.0), (61.3, 0.22), (93.5, 0.30), (126.9, 0.42), (158.6, 0.50), (164.3, 0.30),
        (175.6, 0.30), (189.0, 1.0)]
WREATH = [(0, 0.0), (188.8, 0.0), (200.1, 1.0)]
SNOW = [(0, 0.0), (2.0, 0.0), (8.0, 0.55), (32.3, 0.55), (48.0, 0.35), (61.3, 0.12), (108.2, 0.12),
        (127.0, 0.0), (160.2, 0.0), (164.3, 0.45), (171.7, 0.85), (175.6, 0.85), (178.5, 0.0)]
STEM = [(0, 0.0), (5.5, 0.0), (12.0, 1.0)]
LEAF1 = [(0, 0.0), (65.98, 0.0), (70.64, 1.0)]
LEAF2 = [(0, 0.0), (74.46, 0.0), (78.40, 1.0)]
SPIRAL = [(0, 0.0), (51.76, 0.0), (59.28, 1.0)]
ZOOM = [(0, 1.0), (160.0, 1.035), (196.4, 1.07), (MUSIC_END, 1.07), (TOTAL, 1.06)]
# each ring: (paint keys, open keys); ring 0 is the bud
RINGS = [
    ([(0, 0.0), (9.0, 0.0), (14.44, 1.0)], [(0, 0.0), (48.0, 0.0), (61.3, 0.35), (176.0, 0.40), (184.2, 1.0)]),
    ([(0, 0.0), (48.0, 0.0), (55.7, 1.0)], [(0, 0.0), (55.7, 0.0), (61.3, 0.25), (176.0, 0.35), (186.1, 1.0)]),
    ([(0, 0.0), (86.66, 0.0), (93.54, 1.0)], [(0, 0.0), (93.5, 0.1), (126.9, 0.30), (176.0, 0.35), (188.8, 1.0)]),
    ([(0, 0.0), (140.06, 0.0), (147.54, 1.0)], [(0, 0.0), (147.5, 0.15), (178.5, 0.25), (190.7, 1.0)]),
    ([(0, 0.0), (183.12, 0.0), (189.74, 1.0)], [(0, 0.0), (183.1, 0.2), (196.36, 1.0)]),
]
TITLE_REVEAL = [(0, 0.0), (0.8, 0.0), (4.44, 1.0)]
TITLE_MOVE = [(0, 0.0), (14.44, 0.0), (17.2, 1.0)]
CARD_REVEAL = [(0, 0.0), (MUSIC_END + 0.8, 0.0), (MUSIC_END + 4.4, 1.0)]


def _drop_place(i):
    """Drops land on the left half of the page, clear of the rose, its hearts and the words (picture heights)."""
    rng = np.random.default_rng(500 + i)
    while True:
        x, y = -0.84 + 0.80 * rng.random(), -0.45 + 0.88 * rng.random()
        d = np.hypot(x + 0.37, (y + 0.03) * 1.1)
        if d > 0.50 and x < -0.05:
            return (float(x), float(y))


def state(t):
    u = dict(uWinter=keys(WINTER, t), uWarm=keys(WARM, t), uWreath=keys(WREATH, t), uSnow=keys(SNOW, t),
             uStem=keys(STEM, t), uLeaf1=keys(LEAF1, t), uLeaf2=keys(LEAF2, t), uSpiral=keys(SPIRAL, t),
             uZoom=keys(ZOOM, t), uPan=(0.0, 0.0))
    u["uRingP"] = [keys(p, t) for p, _ in RINGS]
    u["uRingO"] = [keys(o, t) for _, o in RINGS]
    # the breath of the rose and hearts on each downbeat, stronger in the spring
    i = int(np.searchsorted(DOWNBEATS, t, side="right")) - 1
    age = t - DOWNBEATS[i] if i >= 0 and t < MUSIC_END else 9.0
    u["uBeat"] = float(np.exp(-age / 0.45)) * (0.4 + 0.6 * keys(WARM, t))
    u["uHeartG"] = [_ss(h, h + 0.9, t) for h in HEART_TIMES] + [0.0] * (9 - len(HEART_TIMES))
    u["uTitleS"] = (keys(TITLE_MOVE, t), keys(TITLE_REVEAL, t), 1.0, 0.0)
    # the card sits where the words were, under the title
    u["uCardS"] = (keys(CARD_REVEAL, t), 1.0, WORD_POS[0], -0.05)
    # drops: the eight most recent (x, y, age, colour index)
    drops = []
    seq = [(SEED_DROP, 1, (-0.37, -0.03))] + [(d, k % 9, _drop_place(k)) for k, d in enumerate(DROP_TIMES)]
    for td, col, (x, y) in seq:
        if td <= t:
            drops.append((x, y, t - td, col))
    drops = drops[-8:]
    drops += [(0.0, 0.0, -1.0, -1.0)] * (8 - len(drops))
    u["uDrops"] = drops
    ph = None
    for label, r0, r1, f0, f1 in WORDS:
        if r0 <= t <= f1:
            ph = (label, _ss(r0, r1, t), 1.0 - _ss(f0, f1, t), WORD_POS[0], WORD_POS[1])
    u["phraseA"], u["phraseB"] = ph, None
    return u


def cues():
    """Section and word markers for show software (cues.csv) and engine/live.py (cues.py)."""
    rows = [("Section %d" % (k + 1), s) for k, s in enumerate(SECTIONS)]
    rows += [(label + " lands", r1) for label, _, r1, _, _ in WORDS]
    rows += [("Seed drop", SEED_DROP), ("Full bloom", 196.36), ("Music ends, calm hold begins".replace(",", ""), MUSIC_END), ("End", TOTAL)]
    return sorted(rows, key=lambda r: r[1])


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    rows = cues()

    def tc(s):
        f = int(round(s * 60))
        return "%02d:%02d:%02d:%02d" % (f // 216000, f // 3600 % 60, f // 60 % 60, f % 60)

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
        fo.write("# Song 02, The Rose (watercolour, full song): cue markers in seconds of the film, for engine/live.py\n")
        fo.write("TOTAL = %r\n" % TOTAL)
        fo.write("CUES = " + json.dumps(live, indent=1).replace("null", "None") + "\n")
    print(len(rows), "cues written to", out)
