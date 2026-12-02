"""Song 02, The Rose: "The Moon Rose" (approved design project-docs/concert-bible/songs/s02.md, 2026-12-02).

The timeline of the film and how the music shapes it. Times are seconds of the organisers' recording (Music sync,
sha256 45ba01ba...); the music ends at 212.244 s and the calm 15 s hold follows. Only numbers are kept here,
never the words of the song.

The music response is cohesive, not one effect per sound (Anthony, 2026-12-02): the beat and phrasing carry the
motion (the seed's heartbeat, the snow, the camera), the voice and strings shape the light (the moon's brightness,
its halo, the glow under the snow), the sections change the scene, and the big effects are kept for the real
moments: the seed answering (59.28), a bud cracking open (93.54), the clouds parting (164.46), the burst on "seed"
(175.68) and the bloom on "rose" (196.36).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "s02_rich"))
from music_react_s02 import React  # noqa: E402  (the song's measured music: beats, tracks, sung-word times)

R = React()
FPS = 60
MUSIC_END = 212.244
TOTAL = 227.25
WORLD_IN = 7.90             # the downbeat where the title card hands over to the world
SEED_ANSWER = 59.28
BUD_CRACK = 93.54
CLOUDS_PART = 164.46
SEED_BURST = 175.68
FULL_BLOOM = 196.36

MOON = (-0.50, 0.27)        # sky position (sky layer coordinates)
MOON_R = 0.075
SEED = (-0.20, -0.30)
ROSE = (-0.20, -0.10)

# the expression words: exact campaign wording and colours (engine/p3d/words.py)
WORDS = [  # label, lines, colour, reveal start, lands, fade start, fade end, centre x, centre y
    ("Inclusiveness", ["“It’s okay. I understand.”"], "#5ABA5A", 68.20, 70.64, 86.66, 88.52, 0.40, 0.25),
    ("Encouragement", ["“I’ll pray (or root) for you.", "Everything will go well.”"], "#9E6AF6",
     164.46, 166.34, 186.08, 188.84, 0.40, 0.25),
]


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


def strike(t0, t, decay):
    f0 = math.ceil(t0 * FPS - 1e-6) / FPS
    return math.exp(-(t - f0) / decay) if t >= f0 - 1e-6 else 0.0


WORLD = [(0, 0.0), (WORLD_IN, 0.0), (10.7, 1.0)]
# the bottom-left corner emblem with the song title (shared bookends), shown in these windows; each takes 1.2 s
# to form and 1.6 s to fade after its end (p3d.brand.Logo leave_dur), so it is drawn until 1.8 s after
CORNER = [(14.4, 26.5), (40.7, 52.0), (110.1, 123.2), (131.0, 141.9)]
CORNER_FADE = 1.8
SNOW = [(0, 0.0), (WORLD_IN, 0.6), (32.3, 0.5), (54.8, 0.55), (104, 0.3), (126.9, 0.7), (164.5, 0.55),
        (SEED_BURST, 0.55), (176.6, 0.0)]
COLD = [((8.6, 10.6), (12.68, 14.6)), ((12.68, 14.7), (20.4, 22.4)), ((20.4, 22.4), (28.3, 31.0))]
BEAM = [(0, 0.0), (32.28, 0.0), (40.0, 1.0), (60.0, 0.55), (104.0, 0.35), (110.0, 0.0), (CLOUDS_PART, 0.0),
        (166.34, 1.0), (186.0, 1.0), (192.0, 0.3)]
SEED_GLOW = [(0, 0.0), (44.0, 0.0), (SEED_ANSWER, 1.0), (108.2, 0.8), (126.9, 0.6), (164.5, 0.5),
             (SEED_BURST, 1.0), (190.7, 0.0)]
BRANCH = [(0, 0.0), (54.78, 0.0), (61.0, 1.0), (122.0, 1.0), (130.0, 0.0)]
NIGHT = [(0, 0.0), (104.0, 0.0), (110.0, 1.0), (126.9, 1.0), (140.0, 0.75), (CLOUDS_PART, 0.6), (167.0, 0.0)]
CLOUD = [(0, 0.0), (104.0, 0.0), (110.0, 1.0), (126.9, 0.9), (150.0, 0.6), (CLOUDS_PART, 0.55), (167.0, 0.0)]
TRAIL = [(0, 0.0), (126.94, 0.0), (133.0, 1.0), (164.46, 1.0), (171.0, 0.0)]
VIOLET = [(0, 0.0), (CLOUDS_PART, 0.0), (166.34, 1.0), (186.0, 1.0), (190.0, 0.0)]
SPIRAL = [(0, 0.0), (SEED_BURST, 0.0), (190.68, 1.0)]
WARM = [(0, 0.0), (SEED_BURST, 0.0), (FULL_BLOOM, 1.0)]
STEM = [(0, 0.0), (190.68, 0.0), (195.0, 1.0)]
BLOOM = [(0, 0.0), (194.42, 0.0), (FULL_BLOOM, 1.0)]
RISE = [(0, 0.0), (200.10, 0.0), (203.50, 1.0)]
EARTH = [(0, 0.0), (203.50, 0.0), (205.70, 1.0)]

# the camera never stands still: eased moves that start and land on the music, toward what matters, plus a
# slow drift; (time, zoom, focus x, focus y) in the near layer's coordinates
CAMERA = [(0.0, 1.00, 0.0, 0.05), (WORLD_IN, 1.00, 0.0, 0.05), (32.28, 1.03, -0.10, 0.0),
          (44.44, 1.08, -0.20, -0.18), (SEED_ANSWER, 1.18, -0.20, -0.30), (64.14, 1.06, 0.25, -0.10),
          (78.40, 1.10, 0.40, -0.06), (BUD_CRACK, 1.13, 0.42, -0.12), (108.22, 1.02, -0.35, 0.12),
          (126.94, 1.04, 0.30, -0.20), (150.36, 1.09, 0.50, -0.06), (CLOUDS_PART, 1.03, -0.45, 0.22),
          (SEED_BURST, 1.17, -0.20, -0.30), (190.68, 1.08, -0.20, -0.20), (FULL_BLOOM, 1.14, -0.20, -0.10),
          (203.50, 1.04, -0.40, 0.14), (211.52, 1.00, -0.30, 0.10), (TOTAL, 1.01, -0.28, 0.10)]


def camera(t, vox=0.0):
    z = keys([(k[0], k[1]) for k in CAMERA], t)
    fx = keys([(k[0], k[2]) for k in CAMERA], t)
    fy = keys([(k[0], k[3]) for k in CAMERA], t)
    z *= (1.0 + 0.004 * vox) * (1.0 + 0.012 * math.sin(t * 0.137 + 0.5) + 0.006 * math.sin(t * 0.311 + 2.1))
    dx = 0.030 * math.sin(t * 0.083) + 0.014 * math.sin(t * 0.197 + 1.3) + 0.006 * math.sin(t * 0.41 + 0.4)
    dy = 0.012 * math.sin(t * 0.121 + 2.0) + 0.006 * math.sin(t * 0.29 + 0.7)
    return z, (fx * (1.0 - 1.0 / z) + dx, fy * (1.0 - 1.0 / z) + dy)


# a gust of wind lifts a veil of snow on the rare percussion hits; the running integral keeps the snow continuous
_W = []
_acc, _g = 0.0, 0.0
_gust_hits = [h for h, s in R.hits("drums") if s >= 0.2]
for i in range(int(TOTAL * FPS) + 2):
    t = i / FPS
    g = sum(math.exp(-(t - h) / 0.8) * 0.8 for h in _gust_hits if 0 <= t - h < 5.0)
    _acc += (0.08 + g) / FPS
    _W.append((_acc, g))


def state(t):
    tm = min(t, MUSIC_END - 0.01)
    music = 1.0 if t < MUSIC_END else math.exp(-(t - MUSIC_END) / 1.5)
    beat = R.beat(tm) * music
    down = R.downbeat(tm, 0.8) * music
    vox = min(1.0, R.env("vocals", tm)) * music
    hi = min(1.0, R.env("strings_high", tm) * 1.5) * music
    lo = min(1.0, R.env("strings_low", tm) * 1.5) * music
    acc = min(1.0, R.env("other", tm) * 1.5) * music
    u = {}
    zoom, pan = camera(t, vox)
    u["uZoom"], u["uPan"] = zoom, pan
    w = _W[min(int(t * FPS), len(_W) - 1)]
    u["uWind"] = (w[0], w[1])
    u["uMusic"] = (beat, down, vox, acc)
    u["uStrings"] = (hi, lo)
    u["uWorld"] = keys(WORLD, t)
    u["uSnow"] = keys(SNOW, t)
    u["uCold"] = tuple(ss(a0, a1, t) * (1.0 - ss(b0, b1, t)) for (a0, a1), (b0, b1) in COLD)
    u["uBeam"] = (keys(BEAM, t), keys(VIOLET, t), ss(170.9, SEED_BURST, t))
    u["uSeed"] = (keys(SEED_GLOW, t), strike(SEED_ANSWER, t, 1.2) + strike(SEED_BURST, t, 1.8),
                  strike(BUD_CRACK + 1.4, t, 1.5) * 0.5)
    u["uBranch"] = (keys(BRANCH, t), strike(BUD_CRACK, t, 1.2), ss(78.4, 79.4, t) * (1.0 - ss(91.0, 92.5, t)),
                    keys(WORDS_GREEN, t))
    u["uNight"] = (keys(NIGHT, t), keys(CLOUD, t), strike(CLOUDS_PART, t, 2.5))
    u["uTrail"] = keys(TRAIL, t)
    u["uRose"] = (keys(SPIRAL, t), keys(STEM, t), keys(BLOOM, t), strike(FULL_BLOOM, t, 1.4))
    u["uMoonWarm"] = keys(WARM, t)
    u["uEnd"] = (keys(RISE, t), keys(EARTH, t))
    # the moon glides to where the shared Earth forms (picture centre, 0.12 up: the bookends' height 0.62), then
    # hands over to it: it fades as the Earth of light forms
    g = ss(200.10, 203.50, t)
    sx, sy = MOON[0] + (0.0 - MOON[0]) * g, MOON[1] + (0.12 - MOON[1]) * g      # where it should be on screen
    u["MOON"] = (sx / (1.0 + 0.2 * (zoom - 1.0)) + pan[0] * 0.2, sy / (1.0 + 0.2 * (zoom - 1.0)) + pan[1] * 0.2)
    u["uMoonA"] = 1.0 - ss(203.6, 205.2, t)
    u["uRoseA"] = 1.0 - ss(206.64, 209.48, t)
    ph = None
    for label, lines, col, r0, r1, f0, f1, cx, cy in WORDS:
        if r0 <= t <= f1:
            ph = (label, ss(r0, r1, t), 1.0 - ss(f0, f1, t), cx, cy, col)
    u["phrase"] = ph
    return u


WORDS_GREEN = [(0, 0.0), (68.2, 0.0), (70.64, 1.0), (86.66, 1.0), (88.52, 0.0)]


def cues():
    rows = [("Section %d" % (k + 1), s) for k, s in enumerate(R.sections)]
    rows += [("World appears", WORLD_IN), ("Seed answers", SEED_ANSWER), ("Inclusiveness lands", 70.64),
             ("Bud cracks open", BUD_CRACK), ("Clouds part", CLOUDS_PART), ("Encouragement lands", 166.34),
             ("Seed bursts", SEED_BURST), ("Full bloom", FULL_BLOOM), ("Moon becomes the Earth", 203.5),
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
        fo.write("# Song 02, The Rose (The Moon Rose): cue markers in seconds of the film, for engine/live.py\n")
        fo.write("TOTAL = %r\n" % TOTAL)
        fo.write("CUES = " + json.dumps(live, indent=1).replace("null", "None") + "\n")
    print(len(rows), "cues written to", out)
