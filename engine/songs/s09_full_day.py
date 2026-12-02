"""Song 09, Let's Save the World (songbook 335): the full concert video, "A world of hearts, by day".

The look approved in the 15 second style test (s09_style_test.py, PR #133): a bright, hopeful pastel morning over a
still mirror lake, the campaign globe in clear blue and green, hearts in the nine campaign colours opening city to
city from Las Vegas, the song title over "The Words of Mother's Love That Bring Peace" in navy.

Anthony, 2026-12-02: "Have them all create the full song video. Make sure that it is synced to the music and make
them at the highest quality." The final render is native 3840x2160 at 60 fps (his direct request for this render).

Music: the whole concert reference, "09 Let's Save the World (soloist, backdrop timing).mp3" (catalog id s09,
275.736 s), from 0, padded with silence to 276.0 s, then a 15 s calm hold (291.0 s in all). It is cut from Drive in
the render job (drive_audio=1u4LgRODeqrMaKpdMDjkAVinLjF9QW2-l@0+291), never committed.

Timing: every section, heart and word time below comes from the cloud Music sync of this recording
(engine/songs/s09_sync.json: downbeats and sections only; sung-word timing stays in Drive, Status/Sync). The
section markers are exported for show software in project-docs/backdrops/s09-full-day/ (cues.csv, cues.py).

Sections (recording seconds; see SECTIONS for the measured values):
  opening       soft pastel morning, still lake; the title reads, then rests in the top left
  globe         the globe grows in, far and small, mirrored in the lake
  verse 1       slow push in; at the call the first heart opens on Las Vegas, a few more on the downbeats
  verse 1b      hearts spread across the Americas, joined by arcs; "to save the whole world"
  chorus 1      hearts open on every downbeat across the world; heart petals drift; "hope for all humankind"
  interlude     rest: the globe turns calmly, the camera eases back, a few petals fall
  verse 2       the Encouragement symbol is traced beside the globe; the Encouragement phrase reads
  climax        the camera pushes in, the morning warms toward gold, hearts and arcs everywhere, petals rise
  pause         everything holds still
  last chorus   "Let's save the world" rises from the lake; on the peak a warm bloom and a burst of heart petals
  ending        the globe slows to rest with Las Vegas in front; the camera eases back wide
  hold          15 s, calm and gently alive, never black
"""
import json
import math
import os

import numpy as np

import songs.s03_original as _base

HERE = os.path.dirname(os.path.abspath(__file__))
_SYNC = json.load(open(os.path.join(HERE, "s09_sync.json")))
DOWNBEATS = np.array(_SYNC["downbeats"], np.float64)
SEC = {k: float(v) for k, v in _SYNC["marks"].items()}

MUSIC_LEN = 276.0                 # the recording (275.736 s) padded to the live length
HOLD = 15.0
TOTAL = MUSIC_LEN + HOLD          # 291.0 s, 17,460 frames at 60 fps

_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = SEC["last_note"]
_base.SONG_END = MUSIC_LEN
_base.FADE = _base.Track([(0.0, 0.0), (1.2, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.WAVES = []
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
# the Encouragement (Song 9's expression): its campaign words read in navy on the bright sky
_ENC = _base.PHRASES[6]
_ENC.update(form=SEC["enc_form"], hold=SEC["enc_form"] + 3.0 + 9.0, star=1e9, color="#272751", glow="#ffffff",
            arrive=SEC["enc_form"] + 3.0 + 9.0 + 2.5)       # the words fly off and are gone before the climax
# the song title over the concert's words, as in the original promo; painted navy for the bright sky
_base.CREDIT.update(song="Let’s Save the World", concert="The Words of Mother’s Love That Bring Peace",
                    t_in=SEC["title_in"], t_full=SEC["title_in"] + 1.2, t_move=SEC["title_move"],
                    t_rest=SEC["title_move"] + 1.6, scale=0.36, alpha_rest=0.9, margin_x=0.030, margin_top=0.048,
                    color="#272751", glow="#ffffff")
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d.brand_world import PASTEL, LAS_VEGAS  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402

AUDIO_FILE = "audio/full/s09.mp3"
TOTAL = MUSIC_LEN + HOLD
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = SEC["last_note"]
SONG_END = MUSIC_LEN
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.0
SKYLINE_LANTERN = 0.0
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE


def _sc(a, b, t):
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def _pop(a, b, t):
    """A clean motion-graphics ease: 0 to 1 with a small overshoot that settles."""
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    c = 1.4
    return 1.0 + (c + 1.0) * (u - 1.0) ** 3 + c * (u - 1.0) ** 2


def beats(a, b, every=1, offset=0):
    """The downbeats in [a, b), every `every`-th one."""
    d = DOWNBEATS[(DOWNBEATS >= a) & (DOWNBEATS < b)]
    return list(d[offset::every])


# ------------------------------------------------------------------------------------------- the camera
GLOBE_AT = (0.0, 10.5, -44.0)
GLOBE_R = 8.5
LOOK = (0.0, 9.3, -44.0)


def _d(p0, p1, t0, t1, l0=LOOK, l1=LOOK, ease="smooth", fov=40.0):
    return dolly(p0, p1, t0, t1, look=(l0, l1), fov=fov, aperture=0.0, blend=0.0, ease=ease)


S = SEC
CAMERA = Rig([
    # opening: wide and still over the lake, drifting a little
    _d((0.0, 2.4, 26.0), (0.0, 2.5, 24.0), 0.0, S["globe"], (0.0, 8.0, -44.0), (0.0, 8.4, -44.0)),
    # the globe arrives; verse 1 pushes in slowly
    _d((0.0, 2.5, 24.0), (0.0, 2.7, 16.0), S["globe"], S["verse1b"], (0.0, 8.4, -44.0), LOOK),
    _d((0.0, 2.7, 16.0), (1.5, 2.9, 11.0), S["verse1b"], S["chorus1"], LOOK, (0.4, 9.5, -44.0)),
    # chorus 1: a gentle arc round the globe
    _d((1.5, 2.9, 11.0), (-2.5, 3.1, 9.5), S["chorus1"], S["interlude"], (0.4, 9.5, -44.0), (-0.4, 9.6, -44.0)),
    # interlude: eases back to rest
    _d((-2.5, 3.1, 9.5), (-1.0, 2.8, 15.0), S["interlude"], S["verse2"], (-0.4, 9.6, -44.0), LOOK),
    # verse 2: the globe to the right of the words (the Encouragement reads in the middle)
    _d((-1.0, 2.8, 15.0), (-6.0, 3.2, 14.0), S["verse2"], S["enc_form"] - 2.0, LOOK, (-11.0, 18.5, -44.0)),
    _d((-6.0, 3.2, 14.0), (-6.5, 3.3, 13.0), S["enc_form"] - 2.0, S["climax"], (-11.0, 18.5, -44.0),
       (-11.2, 18.7, -44.0)),
    # climax: back to centre and close, the globe large
    _d((-6.5, 3.3, 13.0), (0.0, 4.2, -12.0), S["climax"], S["pause"], (-11.2, 18.7, -44.0), (0.0, 10.4, -44.0)),
    # pause and last chorus: still, then a slow pull back
    _d((0.0, 4.2, -12.0), (0.0, 3.6, -4.0), S["pause"], S["ending"], (0.0, 10.4, -44.0), LOOK),
    # ending and hold: wide and calm
    _d((0.0, 3.6, -4.0), (0.0, 2.6, 18.0), S["ending"], MUSIC_LEN, LOOK, (0.0, 9.0, -44.0)),
    _d((0.0, 2.6, 18.0), (0.0, 2.55, 17.0), MUSIC_LEN, TOTAL, (0.0, 9.0, -44.0), (0.0, 9.0, -44.0), ease="linear"),
], blend=2.0, handheld=0.04)

# ------------------------------------------------------------------------------------ the globe and its hearts
# one heart on each downbeat as the song builds (none in the interlude or the pause): the call, verse 1, chorus 1,
# verse 2, the climax, the last chorus
HEART_TIMES = sorted(
    [S["call"]]
    + beats(S["call"] + 0.5, S["verse1b"], every=2)
    + beats(S["verse1b"], S["chorus1"], every=1)
    + beats(S["chorus1"], S["interlude"] - 1.0, every=1)
    + beats(S["verse2"] + 4.0, S["enc_form"] - 2.0, every=2)
    + beats(S["climax"], S["pause"] - 1.0, every=1)
    + beats(S["last_chorus"], S["peak"] + 0.1, every=1)
)
N_HEARTS = len(HEART_TIMES)

PEAK = S["peak"]
EARTH = BR.Globe(pos=GLOBE_AT, radius=GLOBE_R, camera=CAMERA, look="day", spin=2.4, front=LAS_VEGAS[1] - 2.4 * SEC["call"] + 8.0, tilt=18.0,
                 scale=lambda t: max(_pop(S["globe"], S["globe"] + 1.8, t), 0.02),
                 amount=lambda t: _sc(S["globe"], S["globe"] + 0.6, t),
                 settle=dict(t0=S["ending"], t1=S["ending"] + 14.0, front=LAS_VEGAS[1]),
                 hearts=dict(times=HEART_TIMES, n=N_HEARTS, size=0.13, start=LAS_VEGAS),
                 arcs=dict(height=0.2, width=0.009, dur=1.0),
                 marks=lambda t: 1.0 + 0.3 * math.exp(-((t - PEAK - 0.2) / 0.5) ** 2), n=60000)

# ---------------------------------------------------------------------------------------- hearts in the air
PETALS_C1 = BR.Hearts("petal", n=40, center=(0.0, 7.0, -14.0), box=(30.0, 12.0, 14.0), size=(0.18, 0.34),
                      colors="nine", drift=(0.15, -0.25, 0.0), paint=1.0, t0=S["chorus1"], t1=S["interlude"] + 10.0,
                      fade=2.5)
PETALS_UP = BR.Hearts("petal", n=70, center=(0.0, 6.0, -10.0), box=(30.0, 12.0, 14.0), size=(0.2, 0.38),
                      colors="nine", drift=(0.12, 0.45, 0.0), paint=1.0, t0=S["climax"] + 8.0, t1=S["pause"],
                      fade=2.0)
PETALS_PEAK = BR.Hearts("petal", n=110, center=(0.0, 6.0, -8.0), box=(30.0, 12.0, 14.0), size=(0.22, 0.42),
                        colors="nine", drift=(0.15, 0.6, 0.0), paint=1.0, t0=PEAK - 0.9, t1=S["ending"] + 12.0,
                        fade=3.0)
PETALS_HOLD = BR.Hearts("petal", n=24, center=(0.0, 7.0, -14.0), box=(30.0, 12.0, 14.0), size=(0.18, 0.3),
                        colors="nine", drift=(0.1, 0.2, 0.0), paint=1.0, t0=MUSIC_LEN - 6.0, t1=TOTAL + 3.0,
                        fade=3.0)
BOKEH = BR.Hearts("bokeh", n=8, center=(0.0, 3.6, 8.0), box=(12.0, 5.0, 3.0), size=(0.3, 0.55),
                  colors=["#F2B25E", "#EE62A6", "#62B2FA"], t0=0.0, t1=TOTAL + 3.0, fade=2.0)

# the Encouragement symbol (two hands pressed together) traced in its own violet beside the globe, before its words
ENC_SYMBOL = BR.Traced("Encouragement", style="fireflies", pos=(-10.5, 18.0, -30.0), size=7.0, camera=CAMERA,
                       t0=S["enc_symbol"] - 1.6, dur=1.8, hold=2.2, out=1.4, intensity=1.0, paint=1.0, n=1400)


def _setup(scene):
    scene.add("earth", EARTH)
    scene.add("petals chorus 1", PETALS_C1, reflect=False)
    scene.add("petals climax", PETALS_UP, reflect=False)
    scene.add("petals peak", PETALS_PEAK, reflect=False)
    scene.add("petals hold", PETALS_HOLD, reflect=False)
    scene.add("heart bokeh", BOKEH, reflect=False)
    scene.add("encouragement symbol", ENC_SYMBOL, reflect=False)


# ------------------------------------------------------------------------------------------- the world
# the campaign's pastel day over a still mirror lake; the climax warms toward gold, then the morning settles back
DAY = dict(PASTEL, ripple=0.18, mirror=0.85)
WARM = dict(DAY, sky_hor=PASTEL["sky_hor"] * np.array([1.08, 1.0, 0.86]),
            haze_color=PASTEL["haze_color"] * np.array([1.08, 0.98, 0.84]), sun_int=0.9)
_WORLD = dict(look=[(0.0, "day9"), (S["climax"] + 6.0, "warm9", 8.0), (S["ending"], "day9", 10.0)],
              looks=dict(day9=DAY, warm9=WARM), react=dict(beat=0.2, level=0.12))
_BURSTS = [dict(t=PEAK + 0.1, strength=0.10, rise=0.3, fall=0.9, color="#ffd9b4", at=GLOBE_AT, radius=0.25)]
P3D = dict(camera=CAMERA, world=_WORLD, setup=_setup, bursts=_BURSTS)

# ------------------------------------------------------------------------------------------- the words
# three short lines of the song, each whole as its first word is sung (the sung-word timing); never with the
# expression
FRAGMENTS = [
    dict(text="to save the whole world", t0=S["w_mission"], t1=S["w_mission"] + 1.5, out=S["w_mission"] + 9.0,
         dy=-0.405, size=96, color="#272751", glow="#ffffff", style="reflection"),
    dict(text="hope for all humankind", t0=S["w_hope"], t1=S["w_hope"] + 1.5, out=S["w_hope"] + 9.0, dy=-0.405,
         size=96, color="#272751", glow="#ffffff", style="reflection"),
    dict(text="Let’s save the world", t0=S["w_save"], t1=S["w_save"] + 1.5, out=S["w_save"] + 9.0,
         dy=-0.405, size=104, color="#272751", glow="#ffffff", style="reflection"),
]

# ------------------------------------------------------------------------------------------- live cues
# section cues for engine/live.py (the same list is exported for show software in
# project-docs/backdrops/s09-full-day/cues.csv and cues.py); the hold loops so an operator can wait there
CUES = [
    ("Opening", 0.0, None), ("The globe", S["globe"], None), ("Verse 1 the call", S["call"], None),
    ("Verse 1 hearts spread", S["verse1b"], None), ("Chorus 1", S["chorus1"], None),
    ("Interlude", S["interlude"], None), ("Verse 2", S["verse2"], None), ("Encouragement", S["enc_symbol"], None),
    ("Climax", S["climax"], None), ("Pause", S["pause"], None), ("Last chorus", S["last_chorus"], None),
    ("Peak", S["peak"], None), ("Ending", S["ending"], None), ("Hold (15 s, silent)", MUSIC_LEN, TOTAL),
]
