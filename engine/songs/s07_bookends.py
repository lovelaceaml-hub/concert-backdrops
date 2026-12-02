"""Song 7, May No One Ever Feel Lonely: only the concert's shared bookends (engine/concert_bookends.py), drawn by
the engine over a black sky so tools/s07_flock/s07_flock.py can lay them over its own world (the sea of clouds and
the flock). The opening title card, the bottom-left corner logo, then the Earth that the nine expression lights
circle, which becomes the emblem, and the night end card before the calm hold.

    SONG=s07_bookends FEATURES=work/s07_bookends/features.npz  (features of a silent track of TOTAL seconds)
"""
import json
import os

import numpy as np

import songs.s03_original as _base

TOTAL = 258.5
SONG_END, MUSIC_END = 243.5, 243.5
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END, _base.SONG_END = MUSIC_END, SONG_END
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.CREDIT.update(t_in=1e9, t_full=1e9 + 1, t_move=1e9 + 2, t_rest=1e9 + 3)
_base.WAVES = []
_base.FADE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
from songs.s03_original import *  # noqa: E402,F401,F403

from concert_bookends import Bookends  # noqa: E402
from p3d.camera import Rig, fly  # noqa: E402

TOTAL = 258.5
NFRAMES = int(round(TOTAL * FPS))  # noqa: F405
SONG_END, MUSIC_END = 243.5, 243.5
BOTTOM_CALM = 0.0
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_T = json.load(open(os.path.join(_ROOT, "tools", "s07_rich", "timing.json")))
BEATS = [b for b in _T["beats"]]

# times (recording seconds); the same numbers are in tools/s07_flock/s07_flock.py
T_CARD = (0.8, 3.2, 11.0, 13.2)                    # in, readable, leaving, gone (the world takes over as the music fills)
CORNER = [(16.0, 24.0), (98.0, 106.0), (150.0, 158.0), (226.0, 232.5)]
T_WORLD, T_BURST, T_LOGO, T_ENDCARD = 234.5, 239.8, (239.4, 241.4), (241.4, 243.4)

# a camera that drifts forward and slowly breathes (the bookends are pinned to the picture; the ending's Earth
# stands in the world ahead, so it grows a little as the camera drifts toward it)
CAMERA = Rig([fly([(0.0, (0.0, 6.0, 0.0), (0.0, 6.0, 100.0)), (120.0, (0.0, 6.2, 24.0), (0.0, 6.3, 124.0)),
                   (226.0, (0.0, 6.2, 45.0), (0.0, 6.4, 145.0)), (TOTAL, (0.0, 6.2, 52.0), (0.0, 6.4, 152.0))])],
             blend=1.5, handheld=0.0, min_height=0.5)

BK = Bookends(CAMERA, title="May No One Ever Feel Lonely")
BK.title_card(t_in=T_CARD[0], t_read=T_CARD[1], t_leave=T_CARD[2], t_gone=T_CARD[3],
              beats=[b for b in BEATS if b < T_CARD[3]])
BK.corner(windows=CORNER)
FIN = BK.ending(t_world=T_WORLD, t_burst=T_BURST, t_logo=T_LOGO, t_card=T_ENDCARD, card="night", dist=600.0,
                height=0.64, hold_until=TOTAL + 5.0)


def _setup(scene):
    BK.add_to(scene)


_BLACK = dict(base="night", clouds=0.0, hills=0.0, sun_int=0.0, water="#000000", ripple=0.0, bokeh=0.0,
              sky_top="#000000", sky_mid="#000000", sky_hor="#000000", stars=0.0, milky=0.0, mist=0.0, haze=0.0,
              mirror=0.0, dust=0.0, dust_color="#ffd9a0", dust_color2="#c8b8ff")
_NIGHT = dict(_BLACK, sky_top="#060a22", sky_mid="#0b1530", sky_hor="#2a2350", stars=1.0, milky=0.6, mist=0.35,
              mist_color="#2a2260", mist_height=1.0, haze=0.25, haze_color="#1a1650", water="#03051a", mirror=0.0,
              ripple=0.0, dust=0.15)
LOOKS = dict(black=_BLACK, night=_NIGHT)
CUES = [("Opening title card", 0.0, None), ("The Earth", T_WORLD, None), ("Emblem whole", T_LOGO[1], None),
        ("End card settled", T_ENDCARD[1], None), ("Music ends, calm hold", MUSIC_END, TOTAL)]

P3D = dict(
    camera=CAMERA,
    world=BK.world(dict(looks=LOOKS, look=[(0.0, "black"), (T_WORLD - 3.0, "night", 3.0)], arch=None,
                        star_turn=lambda t: 0.2 * t, react=dict(beat=0.0, level=0.0))),
    setup=_setup,
)
