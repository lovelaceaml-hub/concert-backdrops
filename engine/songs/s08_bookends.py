"""Song 8 (Out of Heaven, Favor From God): the shared concert bookends alone, over black, as a layer.

The song's world ("The Overflowing Hill", tools/style_tests/s08/hill/hill.py) is drawn by its own 2D renderer;
the shared title card, bottom-left corner logo, Earth-to-emblem ending and night end card come from
engine/concert_bookends.py (Song 1's shared module, identical in all nine films). This file renders only those
pieces over black; hill.py adds them over its picture (screen blend), with the same 60 fps clock.
Times come from the measured music (tools/style_tests/s08/rich/react.json via hill.py's plan).
"""
import json
import os

import numpy as np

import songs.s03_original as _base

_HERE = os.path.dirname(os.path.abspath(__file__))
_PLAN = json.load(open(os.path.join(_HERE, "..", "..", "tools", "style_tests", "s08", "hill", "bookends_plan.json")))

TOTAL = 225.0
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.CREDIT.update(t_in=1e9, t_full=1e9 + 1, t_move=1e9 + 2, t_rest=1e9 + 3)
_base.WAVES = []
_ZERO = _base.Track([(0.0, 0.0), (TOTAL, 0.0)])
for _k in ("STARS", "MILKY", "CLOUDS", "AURORA", "RAIN", "MOTES", "LANTERNS", "PETALS", "TRAIL", "RAYS", "PART",
           "SUN_INT"):
    setattr(_base, _k, _ZERO)            # nothing of the base world: only the bookends, over black
from songs.s03_original import *  # noqa: E402,F401,F403

from concert_bookends import Bookends  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402

TOTAL = 225.0
NFRAMES = int(round(TOTAL * FPS))  # noqa: F405
BOTTOM_CALM = 0.0
SKYLINE_LANTERN = 0.0     # no light travelling along the base skyline: this layer holds only the bookends
FADE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])

# a slow, nearly level camera (the ending's Earth sits ahead of it; everything else is pinned to the picture)
CAMERA = Rig([dolly((-3.0, 6.0, 8.0), (3.0, 6.5, -8.0), 0.0, TOTAL, look=((0.0, 40.0, -400.0), (0.0, 44.0, -400.0)),
                    fov=44.0, roll=(-0.5, 0.5), aperture=0.0, blend=0.0, ease="smooth")], blend=1.0, handheld=0.0)
P = _PLAN
BK = Bookends(CAMERA, title=["Out of Heaven,", "Favor From God"])
BK.title_card(t_in=P["title"][0], t_read=P["title"][1], t_leave=P["title"][2], t_gone=P["title"][3],
              beats=np.array(P["beats"]))
BK.corner(windows=[tuple(w) for w in P["corner"]])
e = P["ending"]
BK.ending(t_world=e["world"], t_burst=e["burst"], t_logo=tuple(e["logo"]), t_card=tuple(e["card"]), card="night")


def _setup(scene):
    BK.add_to(scene)


BLACK = "#000000"
LOOKS = dict(black=dict(base="night", sky_top=BLACK, sky_mid=BLACK, sky_hor=BLACK, stars=0.0, milky=0.0, clouds=0.0,
                        hills=0.0, mist=0.0, haze=0.0, sun_int=0.0, floats=0.0, mirror=0.0, ripple=0.0, dust=0.0,
                        bokeh=0.0, lanterns=0.0, rays=0.0, sun_glow=0.0, sun_disc=0.0))
P3D = dict(camera=CAMERA, world=BK.world(dict(looks=LOOKS, look="black", arch=None)), setup=_setup)
