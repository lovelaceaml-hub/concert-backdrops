"""Song 01, All You Stars of Zion: 15 second style test "Starlight Gathers" (2026-12-01).

Owner brief (Anthony, 2026-12-01): lean fully into the Words of Mother's Love and peace campaign, calmer and
closer to the original backdrops than Song 11, each song its own style, colour themed like the campaign.

Song 01's style: the stars themselves become the campaign. Over a still mirror lake in deep navy night, starlight
gathers, one practice at a time and in campaign order, into the nine practice symbols as constellations in their
exact campaign colours, strung across the sky like the arch of nine lights and mirrored in the water. As the
night warms toward dawn the nine constellations let go and their light gathers into the campaign emblem, which
holds over the dawn lake. No people, no camera flight: one slow, steady push toward the far shore.

Builds on the original promo "From Starlight to Sunrise" (s01_stars_of_zion.py): the low horizon and big sky,
the navy night warming toward gold, the mirror lake.

Music: 15.0 s cut (fade in 0.25 s, fade out 0.7 s; not stored in the repo) from the concert recording (brass ensemble, 3:08), 2:40.0 to 2:55.0:
the final "Now let us arise" climax, ending as the phrase releases. The live version has no singing, so no lyric
words are shown; the only words are the song credit.

   0.0 to  1.0   fade in: navy night, the star dome and the Milky Way doubled in the lake
   0.3 to  4.2   the credit (All You Stars of Zion) forms, then rests small in the top left corner
   1.6 to  9.2   the nine constellations come out one after another, left to right, each in its colour
   7.0           the night begins to warm (predawn), then dawn from 11.5
   9.8 to 11.6   the constellations let go
   9.4 to 12.4   their light gathers into the emblem over the lake; it holds to the end
  14.3 to 15.0   a gentle fade
"""
import numpy as np

import songs.s03_original as _base

TOTAL = 15.0
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = 14.9
_base.SONG_END = 15.0
_base.FADE = _base.Track([(0.0, 0.0), (1.0, 1.0), (14.3, 1.0), (15.0, 0.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.CREDIT.update(song="All You Stars of Zion", concert="The Words of Mother’s Love Healing Concert",
                    t_in=0.3, t_full=1.3, t_move=2.8, t_rest=4.2)
_base.WAVES = []
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402

TOTAL = 15.0
NFRAMES = int(round(TOTAL * FPS))  # noqa: F405
MUSIC_END = 14.9
SONG_END = 15.0
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.6
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE

# ------------------------------------------------------------------------------------------- the camera
# Low over the water near the shore, looking a little up at a big sky; one slow push, no flight.
SKY_AT = (0.0, 34.0, -220.0)
CAMERA = Rig([
    dolly((0.0, 2.4, 34.0), (0.0, 2.9, 22.0), 0.0, TOTAL, look=(SKY_AT, (0.0, 36.0, -220.0)), fov=42.0,
          aperture=0.0, blend=0.0, ease="smooth"),
], blend=1.5, handheld=0.06)

# ---------------------------------------------------------------------------- the nine constellations
# Strung across the sky like the arch of nine lights (campaign order, left to right), each in its campaign
# colour, far off among the stars and mirrored in the lake. They come out one by one, hold together, then let go.
ARC_X = 124.0              # half the span of the arc (metres at 220 m)
SYM_SIZE = 25.0            # each symbol's height in metres
LET_GO = 9.8               # every constellation starts to go at this time
OUT = 1.8                  # and is gone 1.8 s later
FORM = 1.6                 # seconds each takes to form


def _arc(i):
    u = (i - 4) / 4.0
    return (ARC_X * u, 52.0 + 34.0 * (1.0 - u * u), -220.0 - 6.0 * abs(u))


SYMS = []
for _i, _name in enumerate(BR.LABELS):
    _t0 = 1.6 + 0.7 * _i
    SYMS.append(BR.Constellation(_name, stars=26, pos=_arc(_i), size=SYM_SIZE, camera=CAMERA, t0=_t0, dur=FORM,
                                 hold=LET_GO - (_t0 + FORM), out=OUT, intensity=0.85, seed=11 + _i))

# ------------------------------------------------------------------------------------------- the emblem
# The starlight gathers into the campaign emblem over the dawn lake (the "gather" build: every point flies in
# from a loose cloud, the hearts first), then it holds with a soft glow and a few glints.
EMBLEM = BR.Logo(pos=(0.0, 58.0, -220.0), size=50.0, face="camera", camera=CAMERA, t_in=9.4, t_full=12.4,
                 t_out=None, arrive="gather", bright=0.55, white=0.6, glow=0.35, sparkle=0.18, n=60000)

# a few small sparkling hearts in the nine colours drift up round the emblem once it is whole
HEARTS = BR.Hearts("sparkle", n=26, center=(0.0, 15.0, -95.0), box=(80.0, 26.0, 20.0), size=(0.5, 1.0),
                   drift=(0.5, 1.4, 0.0), t0=11.8, t1=TOTAL + 1.0, fade=1.2)


def _setup(scene):
    for i, s in enumerate(SYMS):
        scene.add("constellation %d" % i, s)
    scene.add("emblem", EMBLEM)
    scene.add("hearts", HEARTS)


P3D = dict(
    camera=CAMERA,
    world=dict(look=[(0.0, "night"), (7.0, "predawn", 4.0), (11.5, "dawn", 3.5)], arch=None, hill_height=0.6,
               ripple=0.25, react=dict(beat=0.25, level=0.2)),
    setup=_setup,
)
