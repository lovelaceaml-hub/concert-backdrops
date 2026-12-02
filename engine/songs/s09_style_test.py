"""Song 09, Let's Save the World (songbook 335): a 15 second style test, "A world of hearts, by day".

Anthony, 2026-12-01: songs 1 to 9 lean fully into the Words of Mother's Love campaign, calmer than Song 11 and
in the spirit of the original Song 3 promo (calm, the song title over "The Words of Mother's Love That Bring
Peace", light gathering, warm campaign colours), but each song in its own visual style. Song 9's style: a bright,
hopeful daytime world in clean motion, the campaign globe in clear blue and green, hearts in the nine campaign
colours spreading city to city from Las Vegas, crisp and uplifting.

Music: 3:49.0 to 4:04.0 of the concert reference ("09 Let's Save the World (soloist, backdrop timing).mp3",
catalog id s09): the pause before the last chorus, the last chorus line "Let's save the world" (about 3:52.5 to
4:01.5 in the earlier sung-guide match), and its peak at 4:02. The clip is not in the repository: the Render
workflow cuts it from Drive in the job (drive_audio=1u4LgRODeqrMaKpdMDjkAVinLjF9QW2-l@229+15,
audio=audio/style-tests/s09.mp3).

Clip time (recording time minus 229.0):
   0.0 to  3.6   a soft pastel morning over a still mirror lake (cream, peach, sky blue: the campaign's day);
                 the song title and "The Words of Mother's Love That Bring Peace" in navy, centred, from 2.4 they
                 glide to rest small in the top left as the line "Let's save the world" is sung
   2.5 to  4.1   the globe grows in from a point of light with a clean, eased scale (a small overshoot), clear
                 blue ocean and soft green land, turning slowly; mirrored in the lake
   4.0 to 12.2   hearts in the nine colours open across it city to city from Las Vegas, joined by soft arcs
  12.4 to 15.0   the peak (13.0, 4:02): a soft warm bloom from the globe and heart petals in the nine colours
                 drift up through the frame
"""
import math

import numpy as np

import songs.s03_original as _base

TOTAL = 15.0
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = 14.9
_base.SONG_END = 15.0
_base.FADE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.WAVES = []
# the song title over the concert's words, as in the original promo; painted navy for the bright day sky
_base.CREDIT.update(song="Let’s Save the World",
                    concert="The Words of Mother’s Love That Bring Peace",
                    t_in=0.15, t_full=0.9, t_move=2.4, t_rest=3.6, scale=0.36, alpha_rest=0.9,
                    margin_x=0.030, margin_top=0.048, color="#272751", glow="#ffffff")
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d.brand_world import PASTEL  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402

AUDIO_FILE = "audio/style-tests/s09.mp3"
TOTAL = 15.0
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = 14.9
SONG_END = 15.0
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.0
SKYLINE_LANTERN = 0.0
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE

SUNG = 3.5            # "Let's save the world" (about 3:52.5 to 4:01.5)
PEAK = 13.0           # the peak (4:02)


def _sc(a, b, t):
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def _pop(a, b, t):
    """A clean motion-graphics ease: 0 to 1 with a small overshoot that settles."""
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    c = 1.4
    return 1.0 + (c + 1.0) * (u - 1.0) ** 3 + c * (u - 1.0) ** 2


# ------------------------------------------------------------------------------------------- the camera
GLOBE_AT = (0.0, 10.5, -44.0)
GLOBE_R = 8.5
CAMERA = Rig([
    dolly((0.0, 2.6, 15.0), (0.0, 3.0, 9.5), 0.0, TOTAL, look=((0.0, 9.0, -44.0), (0.0, 9.6, -44.0)), fov=40.0,
          aperture=0.0, blend=0.0, ease="smooth"),
], blend=1.5, handheld=0.04)

# ------------------------------------------------------------------------------------------- the world
# the globe grows in with a clean eased scale; hearts open city to city from Las Vegas
EARTH = BR.Globe(pos=GLOBE_AT, radius=GLOBE_R, camera=CAMERA, look="day", spin=5.0, front=-130.0, tilt=18.0,
                 scale=lambda t: max(_pop(2.5, 4.1, t), 0.02),
                 amount=lambda t: _sc(2.5, 3.0, t),
                 hearts=dict(t0=4.0, t1=12.2, n=44, size=0.2), arcs=dict(height=0.2, width=0.010, dur=1.0),
                 marks=lambda t: 1.0 + 0.3 * math.exp(-((t - PEAK - 0.2) / 0.5) ** 2), n=42000)

# heart petals in the nine colours drift up through the frame at the peak (painted: true on the bright sky)
PETALS = BR.Hearts("petal", n=110, center=(0.0, 6.0, -8.0), box=(30.0, 12.0, 14.0), size=(0.22, 0.42),
                   colors="nine", drift=(0.15, 0.6, 0.0), paint=1.0, t0=PEAK - 0.9, t1=TOTAL + 2.0, fade=1.0)
# a few soft heart bokeh near the lens from the start, warm and quiet
BOKEH = BR.Hearts("bokeh", n=8, center=(0.0, 3.6, 8.0), box=(12.0, 5.0, 3.0), size=(0.3, 0.55),
                  colors=["#F2B25E", "#EE62A6", "#62B2FA"], t0=0.0, t1=TOTAL + 2.0, fade=1.0)


def _setup(scene):
    scene.add("earth", EARTH)
    scene.add("heart petals", PETALS, reflect=False)
    scene.add("heart bokeh", BOKEH, reflect=False)


# the campaign's pastel day over a still mirror lake
DAY = dict(PASTEL, ripple=0.18, mirror=0.85)
_WORLD = dict(look="day9", looks=dict(day9=DAY), react=dict(beat=0.2, level=0.12))
_BURSTS = [dict(t=PEAK + 0.1, strength=0.10, rise=0.3, fall=0.9, color="#ffd9b4", at=GLOBE_AT, radius=0.25)]
P3D = dict(camera=CAMERA, world=_WORLD, setup=_setup, bursts=_BURSTS)
