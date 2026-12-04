"""Song 04, I'm Sorry, Please Forgive Me: the shared bookends alone, on black, for "Rain on the Still Lake".

The film itself is real 3D (engine/blender/s04_film.py). This module renders only the concert's shared opening title
card, bottom-left corner logo and Earth-to-emblem ending with its bright pastel end card, on a black world, so they can be
laid over the Blender film (screen blend) exactly as every other song shows them. It reuses Song 3's bookend module
plumbing (every Song 3 picture element switched off) with Song 4's own times, title and music data.
"""
import os

import numpy as np

import songs.s03_original as _base

MUSIC = 219.435
TOTAL = 234.5
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = 213.86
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

TOTAL = 234.5
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = 213.86
SONG_END = MUSIC
BOTTOM_CALM = 0.0
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE
R = MusicReact(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "s04_film_data", "react_s04.npz"),
                total=TOTAL)
DOWNS = R.downbeats
TCL = 207.5

# the p3d camera only places the titles and the emblem; the picture's moving camera is the Blender film's
CAMERA = Rig([dolly((0.0, 2.0, 10.0), (0.6, 2.4, 8.0), 0.0, TCL, look=((0.0, 3.0, -30.0), (0.3, 3.4, -30.0)),
                    fov=50.0, ease="smooth"),
              # held through the ending: the emblem forms where the film's own hearts and Earth stand in the picture
              dolly((0.6, 2.4, 8.0), (0.6, 2.4, 7.98), TCL, TOTAL, look=((0.3, 3.4, -30.0), (0.3, 3.4, -30.0)),
                    fov=50.0, blend=3.0, ease="smooth")], blend=3.0)

TITLE_LINES = ('I’m Sorry,', 'Please Forgive Me')
SIGNATURE_WINDOWS = [(16.0, 26.0), (50.0, 56.0), (90.0, 100.0), (110.0, 120.0), (170.5, 179.5)]   # v3: clear of the chorus 2 burst
FILM_CARDS = dict(lines=TITLE_LINES, windows=SIGNATURE_WINDOWS, pastel=(TCL + 5.8, TCL + 8.3))
BK = Bookends(CAMERA, title=TITLE_LINES)
BK.ending(t_world=TCL, t_burst=TCL + 3.0, t_logo=(TCL + 1.3, TCL + 5.6),
          t_settle=(TCL + 1.4, TCL + 3.0), t_card=FILM_CARDS["pastel"], card="pastel",
          hold_until=TOTAL, screen=(0.50, 0.54), radius=.122, promo=True, dist=280.0, globe=False,
          card_logo=(0.5, 0.795, 0.165))     # a little higher and smaller: clear of the HEALING CONCERT line
# dist 280 at FILM_DEPTH_SCALE 0.018 is 5.04 m: just in front of the film's Earth (5.25 m) and water hearts (5.55 m),
# so the emblem forms over them and the nine symbols pass behind the Earth


def _setup(scene):
    BK.add_to(scene)
    BK.concert_opening(scene, R.beats, lake=False)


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
# the ending sits on the opening's starry mirror lake (as in Song 11), not on a black lake under the night sky
LOOKS = dict(concert_open=CONCERT_SKY, black=_BLACK, night=dict(CONCERT_SKY))
LOOK = [(0.0, "concert_open"), (13.0, "black", 2.0), (TCL + 0.6, "night", 2.4)]

# Song 4's own lake is the picture from the first frame to the last (Anthony, 2026-12-03: the opening fits the
# film's own scene, and the ending turns that scene into the logo and the bright card with no other stage). The p3d
# world is never shown; only the titles, the emblem and its light are drawn over the film.
FILM_JOIN = (TOTAL + 10.0, TOTAL + 11.0)
FILM_SKY_LOOK = None
FILM_DEPTH_SCALE = 0.018

P3D = dict(camera=CAMERA, world=BK.world(dict(look=LOOK, looks=LOOKS, arch=None)),
           setup=_setup, bursts=BK.fin.bursts())

CUES = [("Title over the rain on the lake", 0.0, None), ("Intro: rain on the lake", 12.0, None), ("Verse 1: Apology", 27.3, None),
        ("Inclusiveness answers", 50.76, None), ("Chorus 1", 75.38, None), ("Interlude: the sky pales", 101.54, None),
        ("Verse 2: Respect", 127.68, None), ("Chorus 2: first light", 153.7, None),
        ("Final chorus: the water hearts, Concession", 179.98, None), ("Ending", TCL, None),
        ("Calm hold", MUSIC, None)]
