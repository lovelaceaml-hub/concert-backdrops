"""Song 03, I Reminisce About Your Love: 15 second style test, "the Lake of Memory" (December 1, 2026).

Anthony (2026-12-01): songs 1 to 9 lean fully into the Words of Mother's Love and Peace campaign, calmer than
Song 11 and closer to the original backdrops, each its own style, coloured like the campaign. This test is the
Song 03 style: a still, rose-gold mirror lake at dusk. Remembered acts of Mother's love rise out of the water as
soft light: the Encouragement (Her prayer, the practice this song relights) comes up out of its own reflection,
violet hearts drift off it, its light goes home to light 7 of the arch, and the lights resting on the water rise
into one heart. Open dark space, concentrated light, readable campaign words, a camera that barely moves.

Music: the selected reference recording (Drive, catalogs/songs.json s03), chorus 1 "engraved deep in my heart",
reference 1:53.4 to 2:08.4 (113.4 to 128.4 s), cut by the Style test workflow; never in the repository.
Clip landmarks (measured loudness, 0.1 s steps): first swell 4.4, second phrase 6.8, breath 9.0 to 9.4,
third swell 10.2, last lift 13.2.

   0.0 to  3.0  The lake at dusk, a mirror; rose-gold lights rest on the water; the song title shows, then rests
                small in the top left corner.
   2.4 to  4.4  ENCOURAGEMENT (#9E6AF6) lies in the water as a reflection, then rises out of it, whole on the
                first swell (4.4). Read 4.4 to 8.9 (4.5 s); small violet hearts drift up from its letters.
   8.9 to 10.9  On the breath the words stream into light 7 of the arch, which flares (relit, as in the concert).
  10.0 to 14.0  On the third swell the lights on the water rise and gather into a heart in the emblem's rose and
                gold, hold, and drift up; the praying hands (Encouragement's symbol) form over the water at the
                left, their reflection rippling. Gentle fade out 14.4 to 15.0.

Colours: the campaign's exact paint values only: Encouragement #9E6AF6 (p3d.words), the emblem's gold #F1C665,
orange #EF9038 and rose #E25F70 (p3d.brand LOGO_COLORS "brand"), Gratitude #F2B25E for the warm lights.
"""
import numpy as np

import songs.s03_original as _base

TOTAL = 15.0
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = 14.9
_base.SONG_END = 15.0
_base.FADE = _base.Track([(0.0, 0.0), (0.6, 1.0), (14.4, 1.0), (TOTAL, 0.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
# the song's title: whole by 0.8, then it glides to the top left corner and rests there
_base.CREDIT.update(t_in=0.1, t_full=0.8, t_move=1.9, t_rest=3.2, t_out=(1e9, 1e9 + 1.0))
_base.WAVES = []
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d import words as PW  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from p3d.world import arch_points  # noqa: E402

TOTAL = 15.0
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = 14.9
SONG_END = 15.0
BOTTOM_CALM = 0.0
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE

# the campaign's paint (exact)
ENC = PW.COLORS["Encouragement"]          # #9E6AF6
GOLD, ORANGE, ROSE = BR.LOGO_COLORS["gold"], BR.LOGO_COLORS["orange"], BR.LOGO_COLORS["rose"]
GRAT = PW.COLORS["Gratitude"]             # #F2B25E

# landmarks (clip seconds)
SWELL1, PHRASE2, BREATH, SWELL3, LIFT = 4.4, 6.8, 9.0, 10.2, 13.2

# ------------------------------------------------------------------------------------------- the camera
# low over the still water, a very slow glide forward; nothing else moves the picture
_MOVE = dict(fov=42.0)
_P0, _P1 = (0.0, 1.55, 24.0), (0.0, 1.75, 20.0)
_LOOK = ((0.0, 3.0, 0.0), (0.0, 3.1, 0.0))
_LAYOUT = Rig([dolly(_P0, _P1, 0.0, TOTAL, look=_LOOK, aperture=0.0, **_MOVE)], blend=0.0)

WORD_AT = PW.place(_LAYOUT, 6.6, 0.5, 0.47, 17.5)
WORD_EM = PW.em_for(_LAYOUT, 6.6, 17.5, 84.0)

# the arch of nine lights, smaller and further back than the default so it rests in the upper sky
ARCH = dict(span=34.0, height=12.5, z=-14.0)
ARCH_PTS = arch_points(**ARCH)
LIGHT7 = tuple(ARCH_PTS[6])
RELIGHT = 10.9


def _arch_lit(t):
    """Lights 7 and 9 lit from the start (concert continuity); 7 flares again when the words reach it."""
    out = [(0.0, 0.0)] * 9
    out[8] = (0.60, 100.0)
    age = t - RELIGHT
    out[6] = (0.60 + (1.5 * np.exp(-age * 1.2) if age >= 0 else 0.0), age if age >= 0 else 100.0)
    return out


WORDS = PW.Words([
    dict(expr="Encouragement", pos=tuple(WORD_AT), em=WORD_EM, t_in=2.4, t_read0=SWELL1, t_read1=8.9,
         t_out=RELIGHT, arrive="lake", leave="arch", to=LIGHT7, water=0.0, pill=True),
], face="camera", camera=_LAYOUT)

CAMERA = Rig([dolly(_P0, _P1, 0.0, TOTAL, look=_LOOK, aperture=0.03,
                    focus=lambda t: WORDS.focus_point(t, (0.0, 3.0, 4.0)), **_MOVE)],
             blend=0.0, handheld=0.06)

# ------------------------------------------------------------------------ the lights resting on the water
_rng = np.random.default_rng(303)
_K = 150
_ang = _rng.random(_K) * 2.0 * np.pi
_rad = 2.0 + 7.0 * np.sqrt(_rng.random(_K))
REST = np.stack([WORD_AT[0] + _rad * np.cos(_ang) * 1.4, np.full(_K, 0.04),
                 WORD_AT[2] - 2.0 + _rad * np.sin(_ang) * 0.8], axis=1)
_COLS = [BR.lin(c) for c in (GOLD, ROSE, GRAT, ORANGE)]
_REST_COL = np.array([_COLS[i % 4] for i in range(_K)])


class Resting:
    """Small rose-gold lights resting on the still water (each on its own mirror image), breathing softly;
    they leave the water when the heart gathers them."""

    def sample(self, t):
        a = float(np.clip(t / 1.2, 0, 1) * np.clip((SWELL3 - 0.2 - t) / 0.5, 0, 1))
        if a <= 0:
            return None
        tw = 0.65 + 0.35 * np.sin(t * 1.3 + np.arange(_K) * 1.7)
        return dict(pos=REST, size=0.07, color=_REST_COL * 1.6, alpha=a * tw, kind="spark", emit=1.2)


HEART_AT = tuple(PW.place(_LAYOUT, 12.0, 0.56, 0.55, 18.0))
SYMBOL_AT = PW.place(_LAYOUT, 12.0, 0.24, 0.50, 17.0)
SYMBOL_AT = (float(SYMBOL_AT[0]), 2.3, float(SYMBOL_AT[2]))

PIECES = [
    ("resting", Resting(), True),
    # violet hearts drift up off the letters while they are read
    ("word hearts", BR.HeartDrift(WORDS["Encouragement"], 5.0, 8.6, color=ENC, rate=5.0, life=3.0, rise=0.55,
                                  spread=0.9, size=(0.10, 0.20), style="sparkle"), True),
    # the lights of the water rise into one heart in the emblem's rose and gold
    ("lake heart", BR.HeartForm(HEART_AT, size=3.2, face="camera", camera=CAMERA, start=REST, t0=SWELL3 - 0.2,
                                t1=12.4, hold=1.8, release=1.2, then="up", color=[ROSE, GOLD, ORANGE, ROSE],
                                point=0.09), True),
    # quiet rose-gold heart bokeh near the lens
    ("bokeh hearts", BR.Hearts("bokeh", n=8, center=(0.0, 2.6, 15.5), box=(10.0, 3.0, 2.0), size=(0.22, 0.38),
                               colors=[ROSE, GOLD], t0=0.0, t1=TOTAL, fade=1.2), True),
    # Her prayer: the praying hands over the water, only their reflection moves
    ("symbol", BR.Ripples("Encouragement", pos=SYMBOL_AT, size=3.2, camera=CAMERA, t0=10.6, dur=1.6, hold=1.4,
                          out=1.2, intensity=0.45), False),
]


def _setup(scene):
    WORDS.add_to(scene)
    for name, s, refl in PIECES:
        scene.add(name, s, reflect=refl)
    WORDS.check(CAMERA, need_all=False, calm=0.335)


LOOKS = dict(memory=dict(
    base="dusk", sky_top="#07061c", sky_mid="#2a1d50", sky_hor="#c9837e", sun_color="#f6b79c", sun_int=0.32,
    sun_el=-3.5, sun_az=180.0, stars=0.55, milky=0.15, clouds=0.12, haze=0.55, haze_color="#8a5672",
    mist=0.30, mist_color="#6c4766", hills=0.85, hill_color="#0a0714", water="#040309", mirror=1.0,
    mirror_min=0.6, ripple=0.06, dust=0.35, dust_color="#ffd9a8", dust_color2="#f4a6b4", bokeh=0.35,
    floats=0.0, lanterns=0.0, rays=0.0,
))

P3D = dict(
    camera=CAMERA,
    world=WORDS.world(dict(look="memory", looks=LOOKS, arch=dict(lit=_arch_lit, colors=("#fff1dc", "#f6c2a8"),
                                                                    **ARCH),
                           react=dict(beat=0.2, level=0.2))),
    setup=_setup,
)
