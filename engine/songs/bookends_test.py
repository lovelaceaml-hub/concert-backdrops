"""Test film for engine/concert_bookends.py (the shared title card, corner logo and ending), 60 s."""
import numpy as np

import songs.s03_original as _base

TOTAL = 60.0
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.CREDIT.update(t_in=1e9, t_full=1e9 + 1, t_move=1e9 + 2, t_rest=1e9 + 3)
_base.WAVES = []
from songs.s03_original import *  # noqa: E402,F401,F403
import os  # noqa: E402

from concert_bookends import Bookends  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402

TOTAL = 60.0
NFRAMES = int(round(TOTAL * FPS))  # noqa: F405
BOTTOM_CALM = 0.0
FADE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
CARD = os.environ.get("BOOKEND_CARD", "night")
DEP = float(os.environ.get("BOOKEND_DEPTH", "40"))

CAMERA = Rig([dolly((-6.0, 6.0, 10.0), (6.0, 7.0, -10.0), 0.0, TOTAL, look=((0.0, 60.0, -400.0), (0.0, 70.0, -400.0)),
                    fov=44.0, roll=(-2.0, 1.0), aperture=0.0, blend=0.0, ease="smooth")], blend=1.0, handheld=0.04)
BK = Bookends(CAMERA, title="All You Stars of Zion")
BK.title_card(t_in=0.8, t_read=3.2, t_leave=12.0, t_gone=14.0, beats=np.arange(0.6, 14.0, 0.8), depth=DEP)
BK.corner(windows=[(15.0, 24.0)], depth=DEP)
BK.ending(t_world=30.0, t_burst=36.5, t_logo=(36.0, 38.0), t_card=(38.0, 40.5), card=CARD)


def _setup(scene):
    BK.add_to(scene)


LOOKS = dict(test=dict(base="night", sky_top="#03041a", sky_mid="#0a0e38", sky_hor="#3a2468", stars=1.0, milky=0.8,
                       clouds=0.0, hills=0.6, mist=0.2, haze=0.3, sun_int=0.0, floats=0.5, mirror=1.0, ripple=0.3))
P3D = dict(camera=CAMERA, world=BK.world(dict(looks=LOOKS, look="test", arch=None)), setup=_setup)
