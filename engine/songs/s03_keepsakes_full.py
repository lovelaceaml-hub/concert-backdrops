"""Song 03, I Reminisce About Your Love: the full song in the Keepsakes style (December 2, 2026).

Anthony (2026-12-02): "Have them all create the full song video. Make sure that it is synced to the music and
make them at the highest quality." The approved 15 second style test (s03_style_keepsake) grown into the whole
song: keepsake photographs made of light drift through a warm sepia and rose haze, each holding one remembered
act of Mother's care drawn as its practice's campaign symbol in its exact colour. The song builds and rests:
memories gather in the quiet verse, one becomes the words of Apology, the first chorus fills the air with light
that gathers into a heart, the drop leaves one memory alone (Her warm hands), Her prayer becomes the words of
Encouragement, the second chorus brings every memory back and the nine practices draw themselves in light, the
climax builds the campaign emblem, and the closing holds Mother's hands round a heart until the end.

Music: the selected reference recording (Drive, catalogs/songs.json s03, 355.09 s), whole and unchanged, then a
15 second calm hold (never black). Times below are seconds of the recording, measured (TIMELINE of the v2
build and the Music sync job's beats, downbeats and sections: SYNC below); every event starts on a downbeat.
"""
import numpy as np

import songs.s03_original as _base

MUSIC = 355.09                  # the recording
HOLD = 15.0
TOTAL = 370.1                   # 22206 frames at 60 fps
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = 351.0
_base.SONG_END = MUSIC
_base.FADE = _base.Track([(0.0, 0.0), (1.4, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
# the song's title, whole from 2.0 to 9.0, then it glides to the top left corner and rests there to the end
_base.CREDIT.update(t_in=0.6, t_full=2.0, t_move=9.0, t_rest=11.0, t_out=(1e9, 1e9 + 1.0))
_base.WAVES = []
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d import words as PW  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from songs.s03_keepsake_kit import CREAM, GOLD, ORANGE, ROSE, Keepsake, _ss  # noqa: E402,F401

TOTAL = 370.1
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = 351.0
SONG_END = MUSIC
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.45
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE

# ------------------------------------------------------------------------------------- the music's times
# Section map (reference seconds), from the Music sync job (Drive Status/Sync/03 ...: sync.json beats, downbeats
# and sections; words.json sung-word starts, kept on Drive) and the measured loudness of the pause and ending.
SYNC = dict(
    swell=15.6,            # the introduction swells (downbeat)
    verse1=24.2,           # verse 1 begins (first sung word)
    apology=37.1,          # second line of verse 1: the Apology is whole here
    gather=48.7,           # "Gathering my memories": more keepsakes come
    rise1=71.6,            # verse 1 second half, rising
    chorus1=96.8,          # chorus 1 (downbeat)
    engraved=107.4,        # "engraved deep in my heart" (first time)
    everything=120.5,      # "Oh Mother, ... my everything"
    settle1=159.8,         # chorus 1 calms (downbeat)
    drop=173.5,            # the sudden drop: verse 2 ("In the rising winds" 173.7)
    comfort=187.6,         # "Mother comforted my heart"
    hands=197.8,           # "I used to feel Her warm hands"
    prayer=222.0,          # "Putting Her hands together"
    together=224.9,        # "...together": the Encouragement is whole here
    chorus2=240.5,         # chorus 2 arrives
    heart2=252.6,          # the second "Mother's" of chorus 2
    repeat=273.1,          # the repeated passage
    nine=282.8,            # section change: the nine practices draw themselves
    climax=314.6,          # building to the loudest moment (321 to 324)
    emblem=320.9,          # the emblem is whole
    pause=332.0,           # grand pause (near silence to 333.9)
    closing=333.9,         # "I love You Mother", soft
    fade=350.0,            # the music has faded; silence to 355.09, then the hold
)
T = SYNC

# ------------------------------------------------------------------------------------------- the camera
# looking gently up into the warm air; one slow move for each part of the song, each blending into the next
_MOVES = [
    ((0.0, 2.0, 22.0), (0.0, 2.1, 19.2), ((0.0, 7.6, 0.0), (0.0, 7.6, 0.0)), 0.0, T["chorus1"], 0.0),
    ((-1.4, 2.3, 19.2), (1.4, 2.6, 17.4), ((-0.4, 7.7, 0.0), (0.4, 7.8, 0.0)), T["chorus1"], T["drop"], 5.0),
    ((0.6, 1.9, 21.0), (0.0, 2.0, 18.6), ((0.2, 7.5, 0.0), (0.0, 7.6, 0.0)), T["drop"], T["chorus2"], 3.0),
    ((-1.0, 2.3, 19.0), (1.0, 3.0, 16.6), ((-0.3, 7.8, 0.0), (0.3, 8.2, 0.0)), T["chorus2"], T["closing"], 4.0),
    ((0.2, 2.6, 18.0), (0.0, 2.7, 17.2), ((0.0, 7.9, 0.0), (0.0, 7.9, 0.0)), T["closing"], TOTAL, 6.0),
]


def _rig(focus=None, aperture=0.0, handheld=0.0):
    moves = []
    for p0, p1, look, t0, t1, bl in _MOVES:
        kw = dict(look=look, fov=42.0, aperture=aperture, blend=bl, ease="smooth")
        if focus is not None:
            kw["focus"] = focus
        moves.append(dolly(p0, p1, t0, t1, **kw))
    return Rig(moves, blend=3.0, handheld=handheld)


_LAYOUT = _rig()


def place(t, x, y, depth):
    return np.asarray(PW.place(_LAYOUT, t, x, y, depth), np.float64)


def card(*a, **kw):
    return Keepsake(*a, layout=_LAYOUT, **kw)


# --------------------------------------------------------------------------- the drifting keepsakes
NINE = list(PW.LABELS)
_rng = np.random.default_rng(2026)


_ZONES = [((0.05, 0.20), (0.55, 0.90)), ((0.80, 0.95), (0.20, 0.55)), ((0.30, 0.70), (0.84, 0.95)),
          ((0.05, 0.20), (0.18, 0.52)), ((0.80, 0.95), (0.58, 0.92)), ((0.22, 0.34), (0.70, 0.90)),
          ((0.66, 0.78), (0.70, 0.90))]


def _slot(rng, i):
    """A screen place round the edges, clear of the middle where words and hero keepsakes are read: the zones
    are taken in turn so that the keepsakes spread out instead of piling up."""
    (x0, x1), (y0, y1) = _ZONES[(i * 3) % len(_ZONES)]
    return (x0 + (x1 - x0) * rng.random(), y0 + (y1 - y0) * rng.random())


def _density(t):
    """Seconds between new keepsakes: fewer in the quiet parts, more in the choruses."""
    if t < T["verse1"]:
        return 4.0
    if T["gather"] <= t < T["gather"] + 10.0:
        return 3.2
    if T["chorus1"] <= t < T["drop"] or T["chorus2"] <= t < T["pause"]:
        return 3.4
    if T["drop"] <= t < T["prayer"]:
        return 8.0
    if t >= T["closing"]:
        return 6.0
    return 5.0


def _drift(a, b, depth, t0, t1):
    pa, pb = place(t0, a[0], a[1], depth), place(t1, b[0], b[1], depth)
    return lambda t: pa + (pb - pa) * float(np.clip((t - t0) / (t1 - t0), 0, 1))


CARDS = []
_t, _i = 1.5, 0
while _t < TOTAL - 6.0:
    life = 24.0 + 10.0 * _rng.random()
    a = _slot(_rng, _i)
    b = (a[0] + 0.06 * (_rng.random() - 0.5), a[1] + 0.03 + 0.05 * _rng.random())
    depth = 12.0 + 22.0 * _rng.random() ** 0.8
    t_out = min(_t + life, TOTAL + 4.0)
    CARDS.append(card(NINE[_i % 9], _drift(a, b, depth, _t, _t + life), 0.105 * depth + 0.6, t_in=_t,
                      t_out=t_out, fade=3.0, roll=float(_rng.normal(0, 7)), spin=0.2 * (1 if _i % 2 else -1),
                      bright=0.72 if depth > 20 else 0.88, n=(1300, 450, 1300), seed=100 + _i))
    _t += _density(_t) * (0.8 + 0.4 * _rng.random())
    _i += 1
# the drop leaves one memory alone: the chorus's keepsakes fade out on it
for c in CARDS:
    if c.t_in < T["drop"] < c.t_out:
        c.t_out = T["drop"] + 2.5
        c.fade = 2.5
# the closing hold keeps living: the last keepsakes stay till the end
for c in CARDS:
    if c.t_out > TOTAL - 8.0:
        c.t_out = TOTAL + 4.0

# ----------------------------------------------------------------------------- the hero keepsakes
WORD_DEPTH = 13.0


def _hero(symbol, t_start, t_arrive, start, t_leave=None, end=None, **kw):
    p0 = place(t_start, start[0], start[1], 30.0)
    p1 = place(t_arrive, 0.5, 0.53, WORD_DEPTH + 0.6)
    p2 = None if end is None else place(t_leave + 6.0, end[0], end[1], 26.0)

    def path(t):
        p = p0 + (p1 - p0) * float(_ss(t_start, t_arrive, t))
        if p2 is not None:
            p = p + (p2 - p1) * float(_ss(t_leave, t_leave + 6.0, t))
        return p
    kw.setdefault("seed", sum(map(ord, symbol)) % 97)
    kw.setdefault("t_out", TOTAL + 5.0)            # stays (fading by its own dissolve) unless told otherwise
    return card(symbol, path, 2.3, t_in=t_start - 0.5, fade=2.0, **kw), path


# Apology: a remembered face with a tear comes forward in the quiet verse and becomes the words
AP_IN, AP_READ0, AP_READ1, AP_OUT = T["apology"] - 2.1, T["apology"], T["gather"] - 2.1, T["gather"]
HERO_AP, PATH_AP = _hero("Apology", AP_IN - 6.5, AP_IN + 0.4, (0.70, 0.64), dissolve=(AP_IN + 0.2, AP_READ0),
                         roll=5.0, spin=-1.2)
# Her warm hands: alone after the drop, hands round a heart (Consideration), lit up on "Her warm hands"
HERO_HANDS, PATH_HANDS = _hero("Consideration", T["drop"] + 4.0, T["comfort"], (0.34, 0.62), t_leave=T["hands"] + 6.0,
                               end=(0.22, 0.80), t_out=T["hands"] + 14.0,
                               glow=lambda t: 1.6 * float(_ss(T["hands"] - 1.0, T["hands"] + 0.8, t)
                                                          * (1 - _ss(T["hands"] + 6.0, T["hands"] + 10.0, t))))
# Her prayer: praying hands come forward and become the words of Encouragement
EN_IN, EN_READ0, EN_READ1, EN_OUT = T["prayer"], T["together"], T["together"] + 10.1, T["together"] + 13.1
HERO_EN, PATH_EN = _hero("Encouragement", T["prayer"] - 6.5, EN_IN + 0.4, (0.66, 0.60),
                         dissolve=(EN_IN + 0.2, EN_READ0), roll=-6.0, spin=1.4)
# the closing: Mother's hands round a heart, centred, breathing softly to the very end
HERO_END, PATH_END = _hero("Consideration", T["closing"] + 0.8, T["closing"] + 9.0, (0.5, 0.72),
                           glow=lambda t: 0.5 * float(_ss(T["closing"] + 8.0, T["closing"] + 12.0, t))
                           * (1.0 + 0.25 * np.sin(t * 0.9)), seed=7)

WORDS = PW.Words([
    dict(expr="Apology", pos=tuple(place(AP_READ0 + 4.0, 0.5, 0.50, WORD_DEPTH)), em=PW.em_for(_LAYOUT, AP_READ0 + 4.0, WORD_DEPTH, 84.0),
         t_in=AP_IN, t_read0=AP_READ0, t_read1=AP_READ1, t_out=AP_OUT, arrive="morph", source=HERO_AP,
         leave="wind", pill=True),
    dict(expr="Encouragement", pos=tuple(place(EN_READ0 + 4.0, 0.5, 0.50, WORD_DEPTH)),
         em=PW.em_for(_LAYOUT, EN_READ0 + 4.0, WORD_DEPTH, 84.0),
         t_in=EN_IN, t_read0=EN_READ0, t_read1=EN_READ1, t_out=EN_OUT, arrive="morph", source=HERO_EN,
         leave="rise", pill=True),
], face="camera", camera=_LAYOUT)


def _focus_default(t):
    """Between the words the lens rests on the hero keepsake of the moment (or the middle distance)."""
    for path, a, b in ((PATH_AP, AP_IN - 7.0, AP_IN), (PATH_HANDS, T["drop"] + 2.0, T["hands"] + 12.0),
                       (PATH_EN, T["prayer"] - 7.0, EN_IN), (PATH_END, T["closing"] + 1.0, TOTAL + 1.0)):
        if a <= t <= b:
            return path(t)
    return place(t, 0.5, 0.5, 15.0)


CAMERA = _rig(focus=lambda t: WORDS.focus_point(t, _focus_default), aperture=0.10, handheld=0.05)

# ------------------------------------------------------------------------------- hearts and symbols
H1 = tuple(place(T["engraved"] + 6.0, 0.5, 0.52, 14.0))
H2 = tuple(place(T["heart2"] + 4.0, 0.5, 0.52, 14.0))
_ring = [(0.5 + 0.30 * np.cos(a), 0.52 + 0.30 * np.sin(a)) for a in np.radians(np.linspace(90, 90 - 320, 9))]

PIECES = [
    ("hero apology", HERO_AP), ("hero hands", HERO_HANDS), ("hero prayer", HERO_EN), ("hero end", HERO_END),
    ("apology hearts", BR.HeartDrift(WORDS["Apology"], AP_READ0 + 1.0, AP_READ1 - 0.6, color="Apology", rate=4.0,
                                     life=3.0, rise=0.5, spread=0.9, size=(0.09, 0.18), style="sparkle")),
    ("prayer hearts", BR.HeartDrift(WORDS["Encouragement"], EN_READ0 + 1.0, EN_READ1 - 0.6, color="Encouragement",
                                    rate=5.0, life=3.0, rise=0.5, spread=0.9, size=(0.09, 0.18), style="sparkle")),
    # chorus 1: the memories' light gathers into a heart on "engraved deep in my heart", held, and on "Mother is
    # my ev'rything" it bursts into hearts of all nine colours that hang in the air through the chorus
    ("engraved heart", BR.HeartForm(H1, size=3.4, face="camera", camera=CAMERA, n=320, scatter=9.0,
                                    t0=T["engraved"] - 3.0, t1=T["engraved"], hold=T["everything"] - T["engraved"] - 1.4,
                                    release=1.4, then="burst", color=[ROSE, GOLD, ORANGE, ROSE], point=0.085)),
    ("chorus hearts", BR.Hearts("sparkle", n=46, center=tuple(place(140.0, 0.5, 0.55, 15.0)), box=(20.0, 9.0, 8.0),
                                colors="nine", t0=T["everything"] - 0.6, t1=T["drop"] - 0.5, fade=3.0)),
    # chorus 2: every memory back; the heart again, in the nine colours, rising away
    ("chorus2 heart", BR.HeartForm(H2, size=3.6, face="camera", camera=CAMERA, n=360, scatter=10.0,
                                   t0=T["heart2"] - 3.0, t1=T["heart2"], hold=12.0, release=2.0, then="up",
                                   color="nine", point=0.085)),
    ("petal hearts", BR.Hearts("petal", n=44, center=tuple(place(290.0, 0.5, 0.5, 14.0)), box=(22.0, 10.0, 8.0),
                               drift=(0.5, -0.12, 0.1), colors=[ROSE, GOLD, "#EE62A6", "#F2B25E"],
                               t0=T["chorus2"], t1=T["pause"], fade=3.0)),
    ("soft hearts", BR.Hearts("bokeh", n=8, center=tuple(place(180.0, 0.5, 0.45, 5.0)), box=(5.0, 3.0, 1.5),
                              size=(0.16, 0.30), colors=[ROSE, GOLD], t0=0.0, t1=TOTAL + 5.0, fade=3.0)),
]
# the nine practices draw themselves in light round the middle, one on each downbeat pair of the repeat
PRACTICE_FX = []   # (not SYMBOLS: that name is the 2D engine's own song key)
for _k, _name in enumerate(NINE):
    _t0 = T["nine"] + 3.0 * _k
    _x, _y = _ring[_k]
    PRACTICE_FX.append(BR.Traced(_name, style="sparks", pos=tuple(place(_t0 + 1.5, _x, _y, 18.0)), size=2.6,
                             camera=CAMERA, t0=_t0, dur=1.6, hold=2.4, out=1.4, intensity=0.55))
# the climax: the campaign emblem builds out of light and is painted in its exact colours, held through the
# grand pause, then rises away as the closing begins
LOGO = BR.Logo(pos=tuple(place(T["emblem"] + 2.0, 0.5, 0.52, 15.0)), size=4.4, face="camera", camera=CAMERA,
               t_in=T["climax"], t_full=T["emblem"], t_out=T["closing"] + 0.5, leave_dur=2.6,
               arrive="build", leave="rise", n=60000,
               paint=lambda t: float(np.clip((t - (T["emblem"] - 1.2)) / 1.2, 0, 1)))


def _setup(scene):
    WORDS.add_to(scene)
    for name, s in PIECES:
        scene.add(name, s, reflect=False)
    for i, c in enumerate(CARDS):
        scene.add("keepsake %d" % i, PW.KeepClear(c, WORDS), reflect=False)
    for i, s in enumerate(PRACTICE_FX):
        scene.add("practice %d" % i, s, reflect=False)
    scene.add("emblem", LOGO, reflect=False)
    WORDS.check(CAMERA, need_all=False, calm=0.335)


_KEEP = dict(base="dusk", sky_top="#170c10", sky_mid="#4a2b2e", sky_hor="#b97c66", sun_color="#ffcf9c", sun_int=0.40,
             sun_el=9.0, sun_az=200.0, sun_size=4.0, sun_disc=0.0, sun_glow=1.2, stars=0.0, milky=0.0, clouds=0.30,
             cloud_speed=0.4, hills=0.0, haze=0.85, haze_color="#9c6656", mist=0.9, mist_height=6.0,
             mist_color="#a06a5c", water="#3a2220", mirror=0.15, mirror_min=0.1, ripple=0.3, rays=0.22, dust=0.7,
             dust_color=GOLD, dust_color2="#f3a49a", bokeh=0.9, floats=0.0, lanterns=0.0)
LOOKS = dict(
    keepsake=_KEEP,
    dim=dict(_KEEP, sky_top="#0c0608", sky_mid="#2c181b", sky_hor="#76483f", sun_int=0.22, sun_glow=0.9,
             haze_color="#6a4238", mist_color="#6e463c", rays=0.10, dust=0.45),
    glow=dict(_KEEP, sky_top="#22121a", sky_mid="#6a3a3c", sky_hor="#df9e7f", sun_int=0.52, sun_glow=1.35,
              haze_color="#b07462", mist_color="#b47866", rays=0.30, dust=0.85),
)
LOOK = [(0.0, "dim"), (T["swell"], "keepsake", 5.0), (T["chorus1"], "glow", 3.0), (T["settle1"], "keepsake", 8.0),
        (T["drop"], "dim", 1.2), (T["prayer"], "keepsake", 6.0), (T["chorus2"], "glow", 2.0),
        (T["pause"], "keepsake", 1.6), (T["fade"], "keepsake", 1.0)]

P3D = dict(
    camera=CAMERA,
    world=WORDS.world(dict(look=LOOK, looks=LOOKS, arch=None, react=dict(beat=0.15, level=0.2))),
    setup=_setup,
    bursts=[dict(t=T["chorus2"], strength=1.3, rise=0.3, fall=1.2, color="#ffe8cc")],
)
