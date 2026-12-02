"""Song 02, The Rose ("The Moon Rose"): the shared bookends alone, over a black world.

engine/concert_bookends.py (Song 1's shared module: title card, corner logo, Earth-to-emblem ending, night end
card) drawn by the engine with every other element switched off, so the frames hold only the bookends' light on
black. engine/styles/s02_moon/film_s02m.py adds them as light over the Moon Rose world (screen blend).
Timing on Song 2's Music sync: the world appears on the downbeat at 7.90; the moon becomes the Earth at 203.50;
the card is settled on the last downbeat (211.52), before the music ends (212.24) and the calm hold.
"""
import json
import os

import numpy as np

# the bookends do not react to the audio: give the base a flat, silent feature file (made once, outside Git)
_FEAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "work", "s02_moon_bookends", "features.npz")
if not os.path.isfile(_FEAT):
    os.makedirs(os.path.dirname(_FEAT), exist_ok=True)
    _t = np.arange(0.0, 230.0, 0.02)
    np.savez(_FEAT, times=_t, rms=np.full_like(_t, 1e-4), high=np.full_like(_t, 1e-4) + 1e-6 * (_t % 1.0),
             onset=np.zeros_like(_t) + 1e-6 * (_t % 1.0), onsets=np.array([500.0]))
os.environ.setdefault("FEATURES", os.path.abspath(_FEAT))

import songs.s03_original as _base  # noqa: E402

TOTAL = 227.25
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

from concert_bookends import Bookends  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402

TOTAL = 227.25
NFRAMES = int(round(TOTAL * FPS))  # noqa: F405
BOTTOM_CALM = 0.0
FADE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])

_HERE = os.path.dirname(os.path.abspath(__file__))
_SYNC = json.load(open(os.path.join(_HERE, "..", "styles", "s02_rich", "react_s02.json")))
BEATS = np.array(_SYNC["beats"])

# a level camera looking ahead, moving very slowly (the cards and corner are pinned to the picture anyway)
CAMERA = Rig([dolly((0.0, 6.0, 10.0), (0.0, 6.2, 8.0), 0.0, TOTAL, look=((0.0, 60.0, -400.0), (0.0, 60.0, -400.0)),
                    fov=44.0, roll=(0.0, 0.0), aperture=0.0, blend=0.0, ease="smooth")], blend=1.0, handheld=0.0)
BK = Bookends(CAMERA, title="The Rose", subtitle="The Words of Mother’s Love That Bring Peace")
BK.title_card(t_in=0.8, t_read=3.2, t_leave=7.90, t_gone=10.7, beats=BEATS[BEATS < 10.0])
import sys as _sys  # noqa: E402
_sys.path.insert(0, os.path.join(_HERE, "..", "styles", "s02_moon"))
from plan_s02m import CORNER  # noqa: E402  (one list for the windows, shared with the film's overlay)
BK.corner(windows=CORNER)
BK.ending(t_world=203.50, t_burst=208.54, t_logo=(208.54, 210.56), t_card=(210.56, 211.9), card="night",
          height=0.62)


class _Nothing:
    """An empty point set: replaces the engine's own background stars, sun, dust, lanterns and floats, so the
    frames hold only the bookends (the Moon Rose world has its own sky)."""
    def sample(self, t):
        return None


def _setup(scene):
    for name in ("_stars", "_sun", "_dust", "_lanterns", "_floats"):
        scene.add(name, _Nothing())
    BK.add_to(scene)


BLACK = "#000000"
LOOKS = dict(black=dict(base="night", sky_top=BLACK, sky_mid=BLACK, sky_hor=BLACK, stars=0.0, milky=0.0, clouds=0.0,
                        hills=0.0, mist=0.0, haze=0.0, sun_int=0.0, floats=0.0, mirror=0.0, ripple=0.0))
P3D = dict(camera=CAMERA, world=BK.world(dict(looks=LOOKS, look="black", arch=None)), setup=_setup)
