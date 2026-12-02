"""Song 01, All You Stars of Zion: 15 second style test "Living Constellations" (2026-12-02).

Owner brief (Anthony, 2026-12-01 and 12-02): lean fully into the Words of Mother's Love and peace campaign, calm
like the original backdrops in tone and quality but not copying their look; the nine songs visibly diverse in
style, medium, palette and motion, each clearly conveying the concert and Mother's words of love.

Song 01's style: an elegant particle and starlight piece in open deep space. No ground, no water, no horizon:
the camera looks up into an indigo sky that turns slowly overhead. Star by star, the nine practice symbols are
drawn as living constellations in their exact campaign colours, set round a wheel in campaign order. A heart is
drawn star by star at its centre in gold and rose, and then every star lets go and gathers into the campaign
emblem, which holds, glowing, among the turning stars.

Music: 15.0 s cut (fade in 0.25 s, fade out 0.7 s; not stored in the repo) from the concert recording (brass
ensemble, 3:08), 2:40.0 to 2:55.0: the final "Now let us arise" climax, ending as the phrase releases. The live
version has no singing, so no lyric words are shown; the only words are the song credit.

   0.0 to  1.0   fade in: the indigo star field, the Milky Way, slowly turning
   0.3 to  4.2   the credit (All You Stars of Zion, the concert) forms, then rests small in the top left corner
   1.4 to  8.0   the nine constellations are drawn round the wheel, clockwise from the top
   6.6 to  8.8   a heart is drawn star by star at the centre (gold and rose); it holds
   9.6 to 11.4   the constellations and the heart let go
   9.4 to 12.4   their light gathers into the emblem at the centre; it holds to the end, the sky warming to violet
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
# Standing on the ground and looking up 59 degrees into the sky: no horizon in the picture. The sky turns
# slowly overhead (the camera rolls a few degrees and the star dome turns about its pole).
EYE = np.array((0.0, 2.0, 0.0))
CENTER = np.array((0.0, 300.0, -180.0))
CAMERA = Rig([
    dolly(tuple(EYE), tuple(EYE + (0.0, 0.0, -4.0)), 0.0, TOTAL, look=(tuple(CENTER), tuple(CENTER)), fov=42.0,
          roll=(-2.5, 2.5), aperture=0.0, blend=0.0, ease="linear"),
], blend=1.5, handheld=0.04, min_height=0.5)

_D = (CENTER - EYE) / np.linalg.norm(CENTER - EYE)
_R = np.cross(_D, (0.0, 1.0, 0.0))
_R /= np.linalg.norm(_R)
_U = np.cross(_R, _D)


def on_sky(x, y, z=0.0):
    """A point on the picture plane through CENTER: x, y metres right and up of the centre."""
    return tuple(CENTER + x * _R + y * _U + z * _D)


# ------------------------------------------------------------------------------- the wheel of nine
WHEEL = (150.0, 88.0)      # half width and half height of the wheel (metres at about 350 m)
SYM_SIZE = 32.0
LET_GO = 9.6
OUT = 1.8
FORM = 1.7

# dark navy Compliment takes the lighter glow colour engine/p3d/words.py gives it as light (CREATIVE-RULES)
GLOW = {"Compliment": "#8C9FEA"}
SYMS = []
for _i, _name in enumerate(BR.LABELS):
    _a = np.pi / 2.0 - 2.0 * np.pi * _i / 9.0          # clockwise from the top
    _t0 = 1.4 + 0.62 * _i
    SYMS.append(BR.Constellation(_name, stars=30, pos=on_sky(WHEEL[0] * np.cos(_a), WHEEL[1] * np.sin(_a)),
                                 size=SYM_SIZE, face="screen", camera=CAMERA, t0=_t0, dur=FORM, hold=LET_GO - (_t0 + FORM),
                                 out=OUT, intensity=0.9, seed=11 + _i, reflect=False, color=GLOW.get(_name)))

# a heart drawn star by star at the centre of the wheel, in gold and rose; it rises apart as the emblem gathers
HEART = BR.HeartForm(on_sky(0.0, -4.0), size=62.0, face="screen", camera=CAMERA, n=150, scatter=90.0, t0=6.6,
                     t1=8.8, hold=1.0, release=1.4, then="up", color=["#F2B25E", "#EA5A5E", "#ffe2b0", "#EE62A6"],
                     point=1.1, bright=1.1, dof=0.0)

# ------------------------------------------------------------------------------------------- the emblem
EMBLEM = BR.Logo(pos=on_sky(0.0, 4.0), size=80.0, face="screen", camera=CAMERA, t_in=9.4, t_full=12.4,
                 t_out=None, arrive="gather", bright=0.42, white=0.42, glow=0.28, sparkle=0.2, n=60000,
                 reflect=False)

# small sparkling hearts in the nine colours drift through the sky once the emblem is whole
HEARTS = BR.Hearts("sparkle", n=30, center=on_sky(0.0, 0.0, -150.0), box=(110.0, 60.0, 20.0), size=(0.7, 1.4),
                   drift=(0.4, 1.6, 0.0), t0=11.8, t1=TOTAL + 1.0, fade=1.2, dof=0.0)


def _setup(scene):
    for i, s in enumerate(SYMS):
        scene.add("constellation %d" % i, s, reflect=False)
    scene.add("heart", HEART, reflect=False)
    scene.add("emblem", EMBLEM, reflect=False)
    scene.add("hearts", HEARTS, reflect=False)


# open deep space in indigo, warming to violet as the emblem forms (no dawn, no ground, no water)
LOOKS = dict(
    cosmos=dict(base="night", sky_top="#02031a", sky_mid="#080b36", sky_hor="#17154e", stars=1.0, milky=1.0,
                clouds=0.0, hills=0.0, mist=0.0, haze=0.2, sun_int=0.0, dust=0.35, bokeh=0.35,
                dust_color="#ffe2a8", dust_color2="#c8b8ff"),
    cosmos_warm=dict(base="night", sky_top="#0a0626", sky_mid="#1d1046", sky_hor="#3a1a5c", stars=0.9, milky=0.8,
                     clouds=0.0, hills=0.0, mist=0.0, haze=0.2, sun_int=0.0, dust=0.45, bokeh=0.45,
                     dust_color="#ffd9a0", dust_color2="#f2b0d0"),
)
P3D = dict(
    camera=CAMERA,
    world=dict(looks=LOOKS, look=[(0.0, "cosmos"), (11.5, "cosmos_warm", 4.0)], arch=None,
               star_turn=lambda t: 0.45 * t, react=dict(beat=0.25, level=0.2)),
    setup=_setup,
)
