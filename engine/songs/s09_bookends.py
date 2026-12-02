"""Song 09, Let's Save the World: the shared bookends alone, for laying over the Blender film (tools/s09_3d).

The title card, the bottom-left corner logo and the Earth-to-emblem ending with the pastel end card (Song 1's
engine/concert_bookends.py, identical in all nine films), drawn on plain black between the title and the ending
so the finishing step can blend them over the 3D film ("screen": black adds nothing). Opening: the title card on
its night sky (shown full, then dissolving into the film). Ending: from the moment the Earth forms, this layer
takes over and carries the shared ending to the end card and the 15 s hold.

Music: the soloist recording (catalog s09), padded to 276.0 s, then the 15 s hold; cut from Drive in the render
job (drive_audio=1u4LgRODeqrMaKpdMDjkAVinLjF9QW2-l@0+291), never committed.
"""
import json
import math
import os

import songs.s03_original as _base

HERE = os.path.dirname(os.path.abspath(__file__))
S = {k: float(v) for k, v in json.load(open(os.path.join(HERE, "s09_sync.json")))["marks"].items()}
MUSIC_LEN, HOLD = 276.0, 15.0
TOTAL = MUSIC_LEN + HOLD
CLIMB = S["ending"]
END_WORLD = CLIMB + 4.8

_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = S["last_note"]
_base.SONG_END = MUSIC_LEN
_base.FADE = _base.Track([(0.0, 0.0), (1.0, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.WAVES = []
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.CREDIT.update(t_in=1e9, t_full=1e9 + 1.0, t_move=1e9 + 2.0, t_rest=1e9 + 3.0)
from songs.s03_original import *  # noqa: E402,F401,F403

import music_react_s09 as MR  # noqa: E402
from p3d import brand as _BR  # noqa: E402,F401  (loads brand before brand_world)
from p3d.camera import Rig, fly  # noqa: E402

AUDIO_FILE = "audio/full/s09.mp3"
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = S["last_note"]
SONG_END = MUSIC_LEN
BOTTOM_CALM = TEXT_SHADOW = SKYLINE_LANTERN = 0.0
FADE, EXPOSURE = _base.FADE, _base.EXPOSURE
R = MR.get()

# a slow drift so the camera-riding logo and the ending sit steady in the picture
CAMERA = Rig([fly([(0.0, (0.0, 2.0, 30.0), (0.0, 2.0, -100.0)), (TOTAL, (0.0, 2.6, 18.0), (0.0, 2.4, -112.0))],
                  fov=52.0, aperture=0.0, blend=0.0, ease="linear")], blend=1.5, handheld=0.0)

from concert_bookends import Bookends  # noqa: E402

BK = Bookends(CAMERA, title="Let’s Save the World")
BK.title_card(t_in=0.8, t_read=3.2, t_leave=10.5, t_gone=12.2, beats=list(R.downbeats))
# corner logo windows clear of the four words (1:00, 1:55, 2:52, 4:00) and the climb
BK.corner(windows=[(36.0, 46.0), (88.0, 99.0), (131.0, 140.0), (196.0, 208.0), (214.0, 224.0)])
BK.ending(t_world=END_WORLD, t_burst=END_WORLD + 6.5, t_logo=(END_WORLD + 6.1, END_WORLD + 8.1),
          t_card=(END_WORLD + 8.1, END_WORLD + 10.5), card="pastel")


def _setup(scene):
    BK.add_to(scene)


BLACK = dict(base="night", sky_top="#000000", sky_mid="#000000", sky_hor="#000000", stars=0.0, milky=0.0,
             clouds=0.0, hills=0.0, haze=0.0, mist=0.0, water="#000000", mirror=0.0, mirror_min=0.0, ripple=0.0,
             dust=0.0, bokeh=0.0, sun_int=0.0, sun_disc=0.0, sun_glow=0.0, lanterns=0.0, floats=0.0)
from p3d.brand_world import PASTEL  # noqa: E402

NIGHT_DRY = dict(base="night", mirror=0.0, mirror_min=0.0, ripple=0.0)
# no water reflection at the ending: the emblem's reflection would run over the end card's words
_WORLD = dict(look=[(0.0, "night"), (11.0, "black9", 1.5), (END_WORLD - 2.0, "night9", 2.0)],
              looks=dict(black9=BLACK, night9=NIGHT_DRY, pastel=dict(PASTEL, mirror=0.0, mirror_min=0.0)),
              react=dict(beat=0.0, level=0.0))
P3D = dict(camera=CAMERA, world=BK.world(_WORLD), setup=_setup)
FRAGMENTS = []
CUES = [("Opening (title card)", 0.0, None), ("The Earth and the emblem", END_WORLD, None),
        ("Hold (15 s silent)", MUSIC_LEN, TOTAL)]
