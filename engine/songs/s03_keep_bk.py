"""Song 03, I Reminisce About Your Love: the shared bookends alone, on black, for "The Keepsake Table".

The film itself is real 3D (engine/blender/s03_film.py). This module renders only the concert's shared opening title
card, bottom-left corner logo and Earth-to-emblem ending with its bright pastel end card, on a black world, so they can be
laid over the Blender film (screen blend) exactly as every other song shows them. From the ending on (the film has
faded to black by then) the usual night world returns behind the Earth.
"""
import numpy as np

import songs.s03_original as _base

MUSIC = 355.09
TOTAL = 370.1
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = 351.0
_base.SONG_END = MUSIC
_base.FADE = _base.Track([(0.0, 0.0), (1.0, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.WAVES = []
_base.CREDIT.update(t_in=1e9, t_full=1e9 + 1.0, t_move=1e9 + 2.0, t_rest=1e9 + 3.0)   # the shared bookends carry it
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d.camera import Rig, dolly  # noqa: E402
from songs.s03_rich_kit.react import MusicReact  # noqa: E402
from concert_bookends import Bookends, CONCERT_SKY  # noqa: E402

TOTAL = 370.1
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = 351.0
SONG_END = MUSIC
BOTTOM_CALM = 0.0
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE
R = MusicReact(total=TOTAL)
DOWNS = R.downbeats
TCL = 333.9

# a slow, always moving camera (only the ending's world is seen through it)
CAMERA = Rig([dolly((0.0, 2.0, 10.0), (0.6, 2.4, 8.0), 0.0, TCL, look=((0.0, 3.0, -30.0), (0.3, 3.4, -30.0)),
                    fov=50.0, ease="smooth"),
              dolly((0.6, 2.4, 8.0), (0.9, 2.9, 6.0), TCL, TOTAL, look=((0.3, 3.4, -30.0), (0.4, 4.4, -30.0)),
                    fov=50.0, blend=3.0, ease="smooth")], blend=3.0)

TITLE_LINES = ('I Reminisce', 'About Your Love')
SIGNATURE_WINDOWS = [(54.0, 64.0), (140.0, 150.0), (160.0, 170.0), (225.0, 235.0), (262.0, 272.0), (292.0, 302.0)]
FILM_OPEN = (12.0, 14.0)
FILM_CARDS = dict(lines=TITLE_LINES, windows=SIGNATURE_WINDOWS, pastel=(TCL + 5.8, TCL + 8.3))
BK = Bookends(CAMERA, title=TITLE_LINES)
BK.ending(t_world=TCL, t_burst=TCL + 3.0, t_logo=(TCL + 1.3, TCL + 5.6),
          t_settle=(TCL + 1.4, TCL + 3.0), t_card=FILM_CARDS["pastel"], card="pastel",
          hold_until=TOTAL, screen=(0.50, 0.60), radius=.087, promo=True)


def _setup(scene):
    BK.add_to(scene)
    BK.concert_opening(scene, R.beats)


_BLACK = dict(base="night", sky_top="#000000", sky_mid="#000000", sky_hor="#000000", sun_int=0.0, sun_glow=0.0,
              stars=0.0, milky=0.0, clouds=0.0, cloud_speed=0.0, hills=0.0, hill_height=0.0, hill_color="#000000",
              haze=0.0, haze_color="#000000", mist=0.0, mist_height=0.0, mist_color="#000000", water="#000000",
              mirror=0.0, mirror_min=0.0, ripple=0.0, rays=0.0, dust=0.0, dust_color="#000000",
              dust_color2="#000000", bokeh=0.0, lanterns=0.0, floats=0.0)
_NIGHT = dict(base="night", sky_top="#14143c", sky_mid="#2e2a5c", sky_hor="#8a6478", sun_int=0.0, sun_glow=0.0,
              stars=0.8, milky=0.2, clouds=0.15, cloud_speed=0.5, hills=0.0, hill_height=0.0, hill_color="#0a0918",
              haze=0.35, haze_color="#2a2448", mist=0.3, mist_height=1.5, mist_color="#2e2648", water="#08070f",
              mirror=0.0, mirror_min=0.0, ripple=0.0, rays=0.0, dust=0.1, dust_color="#ffd58a",
              dust_color2="#f4a7b9", bokeh=0.25, lanterns=0.0, floats=0.0)
LOOKS = dict(concert_open=CONCERT_SKY, black=_BLACK, night=_NIGHT)
LOOK = [(0.0, "concert_open"), (13.0, "black", 2.0), (TCL + 0.6, "night", 2.4)]

FILM_JOIN = (TCL, TCL + 2.6)
FILM_SKY_LOOK = "night"
FILM_DEPTH_SCALE = 0.0025

P3D = dict(camera=CAMERA, world=BK.world(dict(look=LOOK, looks=LOOKS, arch=None)),
           setup=_setup, bursts=BK.fin.bursts())

CUES = [("Title", 0.0, None), ("Intro: the lamp", 12.0, None), ("Verse 1: Apology", 24.2, None),
        ("Letters unfold", 48.7, None), ("Inclusiveness and the cleansing", 71.6, None),
        ("Chorus 1: letters take wing, Gratitude", 96.8, None), ("Verse 2: the draught", 173.5, None),
        ("Consideration", 197.8, None), ("Calm", 220.4, None), ("Chorus 2: the spiral", 240.5, None),
        ("Climax: the heart", 314.6, None), ("Grand pause", 331.9, None), ("Ending", TCL, None),
        ("Calm hold", MUSIC, None)]
