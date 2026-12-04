"""Song 6, Heavenly Mother Tells Us to Be Grains: the concert bookends over the Blender film (s06_film.py).

The film itself is real 3D (engine/blender/s06_film.py, "The Grain That Bows"). This module renders only the
concert's shared opening (the concert title over the film's own blue-hour valley, its words gathering into the song
title), the bottom-left corner logo at Song 11's size, and the ending: the film's two currents of grain-light become
the emblem's two hearts and its grain globe the emblem's globe where they stand, then the emblem rises into the
promo's bright pastel card. It follows the Song 7 pattern (engine/songs/s07_lantern_bk.py): Song 3's bookend plumbing
with every Song 3 picture element switched off, and Song 6's own times, title and music.
"""
import json
import os

import numpy as np

import songs.s03_original as _base

MUSIC = 134.8467
TOTAL = 149.85
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = MUSIC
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
from concert_bookends import Bookends, CONCERT_SKY  # noqa: E402

TOTAL = 149.85
NFRAMES = int(round(TOTAL * FPS))           # 8991
MUSIC_END = MUSIC
SONG_END = MUSIC
BOTTOM_CALM = 0.0
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE

_TIMING = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "s06_film_data", "timing.json")))
DOWNS = np.asarray(_TIMING["downbeats"], float)
# four beats to the bar between the measured downbeats (the song is in 4 at about 107 beats a minute)
BEATS = np.concatenate([np.linspace(a, b, 4, endpoint=False) for a, b in zip(DOWNS[:-1], DOWNS[1:])] + [DOWNS[-1:]])
TCL = 124.80                 # the ending begins on the downbeat after the final chorus (plan section 2)

# the p3d camera only places the titles and the emblem; the picture's moving camera is the Blender film's
CAMERA = Rig([dolly((0.0, 2.0, 10.0), (0.6, 2.4, 8.0), 0.0, TCL, look=((0.0, 3.0, -30.0), (0.3, 3.4, -30.0)),
                    fov=50.0, ease="smooth"),
              # held through the ending: the emblem forms where the film's own grain hearts and globe stand
              dolly((0.6, 2.4, 8.0), (0.6, 2.4, 7.98), TCL, TOTAL, look=((0.3, 3.4, -30.0), (0.3, 3.4, -30.0)),
                    fov=50.0, blend=3.0, ease="smooth")], blend=3.0)

TITLE_LINES = ("Heavenly Mother", "Tells Us to Be Grains")
# the corner logo (plan section 7): after the song title, in the quiet before Concession leaves, and in the bridge;
# never over a word. Cards reads FILM_CARDS["windows"] as these corner windows (the opening's concert title and song
# title times are the shared ones in engine/concert_cards.py), so they go here.
SIGNATURE_WINDOWS = [(15.6, 22.4), (50.4, 57.6), (106.2, 116.0)]
FILM_CARDS = dict(lines=TITLE_LINES, windows=SIGNATURE_WINDOWS, pastel=(TCL + 5.8, TCL + 8.3))
BK = Bookends(CAMERA, title=TITLE_LINES)
EMBLEM_SCREEN = (0.50, 0.54)
EMBLEM_RADIUS = 0.122
EMBLEM_DIST = 280.0
BK.ending(t_world=TCL, t_burst=TCL + 3.0, t_logo=(TCL + 1.3, TCL + 5.6),
          t_settle=(TCL + 1.4, TCL + 3.0), t_card=FILM_CARDS["pastel"], card="pastel",
          hold_until=TOTAL, screen=EMBLEM_SCREEN, radius=EMBLEM_RADIUS, promo=True, dist=EMBLEM_DIST, globe=False,
          card_logo=(0.5, 0.795, 0.165))     # a little higher and smaller: clear of the HEALING CONCERT line
# dist 280 at FILM_DEPTH_SCALE 0.018 is 5.04 m ahead of the Blender lens: the film draws its grain hearts just behind
# that (engine/blender/s06_film.py, HEART_DEPTH 5.35 and 5.5 m, the globe at 5.25 m), so the emblem forms over the
# film's own grain hearts and globe, and the nine symbols pass behind the globe


def _setup(scene):
    BK.add_to(scene)
    BK.concert_opening(scene, BEATS, lake=False)


_BLACK = dict(base="night", sky_top="#000000", sky_mid="#000000", sky_hor="#000000", sun_int=0.0, sun_glow=0.0,
              stars=0.0, milky=0.0, clouds=0.0, cloud_speed=0.0, hills=0.0, hill_height=0.0, hill_color="#000000",
              haze=0.0, haze_color="#000000", mist=0.0, mist_height=0.0, mist_color="#000000", water="#000000",
              mirror=0.0, mirror_min=0.0, ripple=0.0, rays=0.0, dust=0.0, dust_color="#000000",
              dust_color2="#000000", bokeh=0.0, lanterns=0.0, floats=0.0)
LOOKS = dict(concert_open=CONCERT_SKY, black=_BLACK, night=dict(CONCERT_SKY))
LOOK = [(0.0, "concert_open"), (13.0, "black", 2.0), (TCL + 0.6, "night", 2.4)]

# Song 6's own valley is the picture from the first frame to the last (Anthony, 2026-12-03, bible 0j). The p3d
# world is never shown; only the titles, the emblem and its light are drawn over the film.
FILM_JOIN = (TOTAL + 10.0, TOTAL + 11.0)
FILM_SKY_LOOK = None
FILM_DEPTH_SCALE = 0.018

P3D = dict(camera=CAMERA, world=BK.world(dict(look=LOOK, looks=LOOKS, arch=None)),
           setup=_setup, bursts=BK.fin.bursts())

CUES = [("Title over the blue-hour valley", 0.0, None), ("Verse 1: the ear bows over the furrow", 22.62, None),
        ("The grain lands: Concession", 33.68, None), ("Chorus 1: sunrise over the valley", 58.14, None),
        ("Interlude: the listening row, Respect", 69.26, None),
        ("Verse 2: the late seedling, Consideration", 84.84, None),
        ("Bridge: the field gives its light", 104.88, None), ("Final chorus", 118.16, None), ("Ending", TCL, None),
        ("Calm hold", MUSIC, None)]
