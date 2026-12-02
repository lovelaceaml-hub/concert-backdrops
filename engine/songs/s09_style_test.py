"""Song 09, Let's Save the World (songbook 335): a 15 second style test, "The Shore of Calling, the globe in light".

Anthony, 2026-12-01: songs 1 to 9 lean fully into the Words of Mother's Love campaign, calmer than Song 11 and
closer to the original backdrops (open dark space, concentrated light, readable campaign typography, the nine
symbols' colours, hearts, the emblem). Each of the nine style tests has its own look; this one is the night
shore with the campaign globe.

Music: audio/style-tests/s09.mp3, 3:49.0 to 4:04.0 of the concert reference ("09 Let's Save the World (soloist,
backdrop timing).mp3", catalog id s09): the pause before the last chorus, the last chorus line "Let's save the
world" (about 3:52.5 to 4:01.5 in the earlier sung-guide match), and its peak at 4:02. The clip is not in the
repository: the Render workflow cuts it from Drive in the job (drive_audio=1u4LgRODeqrMaKpdMDjkAVinLjF9QW2-l@229+15,
audio=audio/style-tests/s09.mp3).

Clip time (recording time minus 229.0):
   0.0 to  1.5   the pause: a calm night shore fades in, a still mirror lake, stars, the arch of nine lights lit
                 in the nine campaign colours over the far shore
   0.5 to  3.4   the emblem's globe draws itself in light over the water: its white ring runs round, then its
                 meridians and parallels draw themselves (the logo's own geometry, brand.Logo ring and grid)
   1.5 to  3.6   as the chorus comes in, the Earth of light fills the drawn globe (deep campaign blue ocean,
                 golden continents); the white lines fade back into its rim (4.6 to 6.4)
   3.4 to 12.0   hearts in the nine colours light up across it from Las Vegas outward, joined by soft arcs
   3.5 to 12.6   "Let's save the world" rises out of the water as the line is sung
  13.0           the peak: a soft warm bloom from the globe, every light breathes once
  14.3 to 15.0   fade
The signature (logo, "The Words of Mother's Love That Bring Peace", the date) rests in the top left throughout.
"""
import math

import numpy as np

import songs.s03_original as _base

TOTAL = 15.0
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = 14.9
_base.SONG_END = 15.0
_base.FADE = _base.Track([(0.0, 0.0), (0.9, 1.0), (14.3, 1.0), (TOTAL, 0.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.CREDIT["t_in"], _base.CREDIT["t_full"] = 1e9, 1e9 + 1.0
_base.CREDIT["t_move"], _base.CREDIT["t_rest"] = 1e9 + 2.0, 1e9 + 3.0
_base.WAVES = []
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d.brand_world import PASTEL  # noqa: E402,F401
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

CHORUS = 1.5          # the last chorus comes in (3:50.5)
SUNG = 3.5            # "Let's save the world" (about 3:52.5 to 4:01.5)
PEAK = 13.0           # the peak (4:02)


def _sc(a, b, t):
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


# ------------------------------------------------------------------------------------------- the camera
# low over the still water, straight on to the globe (x = 0 keeps the drawn lines on the Earth), a slow push
GLOBE_AT = (0.0, 11.5, -46.0)
GLOBE_R = 8.0
CAMERA = Rig([
    dolly((0.0, 2.4, 16.0), (0.0, 2.9, 9.0), 0.0, TOTAL, look=((0.0, 10.2, -46.0), (0.0, 10.6, -46.0)), fov=40.0,
          aperture=0.0, blend=0.0, ease="smooth"),
], blend=1.5, handheld=0.06)

# ---------------------------------------------------------------------------- the globe of the emblem
# the Earth of light: it fills the drawn globe as the chorus comes in, then hearts bloom from Las Vegas
EARTH = BR.Globe(pos=GLOBE_AT, radius=GLOBE_R, camera=CAMERA, look="night", spin=4.0, front=-128.0, tilt=18.0,
                 amount=lambda t: _sc(CHORUS, CHORUS + 2.1, t),
                 hearts=dict(t0=3.4, t1=12.0, n=40, size=0.15), arcs=dict(height=0.18, width=0.008, dur=1.1),
                 air=lambda t: 0.4 + 0.6 * _sc(4.6, 6.4, t),
                 marks=lambda t: 1.0 + 0.35 * math.exp(-((t - PEAK - 0.2) / 0.5) ** 2), n=42000)

# the emblem's white ring and grid, drawn in light round the same place (the Finale's alignment: its globe disc
# is the Earth's radius, its globe centre on the Earth's centre)
_GX, _GY = BR.GLOBE_CENTER
_SIZE = GLOBE_R / BR.GLOBE_DISC


def _logo_pos(t, cam=None):
    cam = cam or CAMERA.state(t)
    c = np.asarray(GLOBE_AT, np.float64)
    d = np.asarray(cam.pos, np.float64) - c
    az = math.atan2(d[0], d[2])
    right = np.array([math.cos(az), 0.0, -math.sin(az)])
    return c - _SIZE * (_GX * right + _GY * np.array([0.0, 1.0, 0.0]))


def _ramp(a, b):
    return lambda t: float(np.clip((t - a) / (b - a), 0.0, 1.0))


LINES = BR.Logo(place=BR.Place(pos=_logo_pos, size=_SIZE, face="camera"), camera=CAMERA, parts=["ring", "grid"],
                t_in=0.5, t_full=3.4, t_out=4.6, leave_dur=1.8, arrive="build", leave="fade",
                amount=dict(ring=_ramp(0.5, 2.2), grid=_ramp(1.1, 3.4)), paint=0.0, bright=0.6, white=0.55,
                glow=0.3, sparkle=0.12, n=60000,
                globe_cover=lambda t: _sc(CHORUS + 0.6, CHORUS + 2.4, t))

# a few heart sparkles drift up off the water toward the globe as the hearts spread
DRIFT = BR.Hearts("sparkle", n=26, center=(0.0, 4.0, -30.0), box=(34.0, 6.0, 10.0), colors="nine",
                  drift=(0.0, 0.25, 0.0), t0=4.0, t1=TOTAL, fade=1.2)


def _setup(scene):
    scene.add("earth", EARTH)
    scene.add("emblem lines", LINES)
    scene.add("heart sparkles", DRIFT, reflect=False)


# ------------------------------------------------------------------------------------------- the world
# the Shore of Calling at night: open dark sky, a faint rose-violet glow low on the horizon (the emblem's rose
# and gold in the far air), a still mirror lake, stars, a soft sea mist
SHORE = dict(base="night", sky_top="#02030c", sky_mid="#0a1030", sky_hor="#33264c", haze_color="#2a2346",
             water="#010309", mirror=1.0, mirror_min=0.6, ripple=0.22, stars=0.85, milky=0.35, clouds=0.05,
             hills=0.55, hill_color="#04050f", mist=0.22, mist_color="#2a2752", dust=0.35, bokeh=0.35,
             dust_color="#ffe2a8", dust_color2="#f6b7cf", floats=0.25, sun_int=0.06)
_WORLD = dict(
    look="shore", looks=dict(shore=SHORE), react=dict(beat=0.25, level=0.15),
    # the arch of nine lights over the far shore, all lit (songs 01 to 08 lit them), each in its campaign colour
    arch=dict(lit=[-100.0] * 9, colors=BR.NINE, span=46.0, height=17.0, center=(0.0, 6.0, -64.0), line=0.45,
              bright=0.9, pulse=0.2),
)
_BURSTS = [dict(t=PEAK + 0.1, strength=0.10, rise=0.3, fall=0.9, color="#ffd9b4", at=GLOBE_AT, radius=0.25)]
P3D = dict(camera=CAMERA, world=_WORLD, setup=_setup, bursts=_BURSTS)

# ------------------------------------------------------------------------------------------- the words
# the song's own line, sung at the last chorus: it appears in the water and rises (fragment style "reflection")
FRAGMENTS = [
    dict(text="Let’s save the world", t0=SUNG, t1=SUNG + 2.0, out=SUNG + 9.0, dy=-0.405, size=104,
         glow="#F2B25E", style="reflection"),
]

# the campaign signature rests in the top left (engine/UPGRADE-HOWTO.md section Y)
TITLES = dict(signature=dict(windows=[(0.8, 14.4, "tl", "night")]))
