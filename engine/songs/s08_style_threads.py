"""Song 08, Out of Heaven, Favor From God: 15 second style test "The Embroidered Sky" (Anthony, 2026-12-01).

Anthony's direction for songs 1 to 9: lean fully into the Words of Mother's Love campaign, calmer than Song 11 and
closer to the original backdrops (open dark space, concentrated light, readable campaign typography, the nine
symbols, hearts, the emblem), coloured like the campaign. This song's style: golden threads of light stitch
slowly across a dark royal sky above the mirror lake, embroidering the nine practice symbols, the emblem's two
hearts and the Gratitude's words, in gold with each practice's own colour. One quiet camera, no flights.

Music: the chosen concert recording (catalog s08, ensemble, 3:29) from 0:14.0 to 0:29.0, the first full
statement of the main theme ("Out of Heaven, favor coming down, bright as gold"). Clip time t = recording time
minus 14.0. Beats measured on the recording (librosa, rubato): 0.40 1.07 1.75 2.40 3.05 3.64 4.24 4.81 5.54
6.33 7.11 7.81 8.53 9.28 10.06 10.91 11.67 12.44 13.21 14.00 14.76; strongest accents 4.81 to 5.53, 7.80,
8.53, 10.91 to 11.69 and 14.00.

   0.0 to  0.4   the royal night lake, perfectly still; the warm star at the centre of the horizon; a gold
                 thread comes down out of heaven to the left end of the arch
   0.40 to 6.3   the needle sews the nine symbols one per beat, left to right along an arch (Greeting,
                 Gratitude, ... Compliment); behind it each fills in with its exact campaign colour and the
                 gold stitches stay on top; a loose gold thread links each to the next
   6.33          the arch is complete (in this song star 2, the Gratitude, is lit for the first time): every
                 thread shimmers once
   6.33 to 7.8   two needles sew the emblem's two hearts up from their tips, gold and rose
   7.81 to 8.5   the globe's ring is sewn round
   8.53 to 10.1  the emblem fills with its exact colours inside the gold outline
   9.28 to 11.67 the Gratitude's words are stitched in (arrive "stitch"), whole on the accent at 11.67
  11.67 to 15.0  read (3.3 s); a last shimmer of the threads on the accent at 14.00
The corner signature (song title and concert) rests top left throughout.
"""
import numpy as np

import songs.s03_original as _base

TOTAL = 15.0
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = 15.0
_base.SONG_END = 15.0
_base.FADE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
# the signature rests small in the top left corner from the first frame
_base.CREDIT.update(song="Out of Heaven, Favor From God", t_in=-4.0, t_full=-3.5, t_move=-3.0, t_rest=-2.0)
_base.WAVES = []
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d import brand_embroidery as EM  # noqa: E402
from p3d import words as PW  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402

TOTAL = 15.0
NFRAMES = int(round(TOTAL * FPS))  # noqa: F405
MUSIC_END = 15.0
SONG_END = 15.0
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.0
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE

START_IN_RECORDING = 14.0          # clip time 0 is 0:14.0 of the chosen recording

BEATS = [0.40, 1.07, 1.75, 2.40, 3.05, 3.64, 4.24, 4.81, 5.54, 6.33, 7.11, 7.81, 8.53, 9.28, 10.06, 10.91, 11.67,
         12.44, 13.21, 14.00, 14.76]
ARCH_DONE = 6.33
HEARTS = (6.33, 7.81)
RING = (7.81, 8.53)
FILL = (8.53, 10.06)
WORDS_IN, WORDS_READ = 9.28, 11.67
LAST_SHIMMER = 14.00

# --------------------------------------------------------------------------------------------- the camera
# one calm view at eye level just above the still lake, a slow push in; nothing on screen moves the camera
STAGE_Z = -18.0
CAMERA = Rig([
    dolly((0.0, 2.0, 33.0), (0.0, 2.15, 29.5), 0.0, TOTAL, look=((0.0, 9.0, STAGE_Z), (0.0, 9.2, STAGE_Z)),
          fov=42.0, aperture=0.0, ease="linear"),
], blend=1.0, handheld=0.0)


def _pulse(at, k=0.7, tau=0.55):
    return lambda t: k * float(np.exp(-(t - at) / tau)) if t >= at else 0.0


def SWELL(t):
    """The threads' shimmer: once when the arch is complete, once on the last accent."""
    return _pulse(ARCH_DONE)(t) + _pulse(LAST_SHIMMER, 0.5, 0.7)(t)


# ------------------------------------------------------------------------------- the arch of nine symbols
ARCH_HALF, ARCH_TOP, ARCH_DROP, SYM_SIZE = 19.2, 18.8, 2.2, 3.3


def _arch(i):
    x = -ARCH_HALF + 2.0 * ARCH_HALF * i / 8.0
    return (x, ARCH_TOP - ARCH_DROP * (x / ARCH_HALF) ** 2, STAGE_Z)


SYMBOLS = []
for _i, _name in enumerate(BR.LABELS):
    _t0 = BEATS[_i]
    _dur = BEATS[_i + 1] - _t0 - 0.05
    SYMBOLS.append(EM.symbol(_name, pos=_arch(_i), size=SYM_SIZE, t0=_t0, dur=_dur, width=0.034, stitch=0.05,
                             bright=1.1 if _name != "Gratitude" else 1.3, swell=SWELL, ease=0.15))

# loose gold threads: down out of heaven to the first needle, then from each symbol to the next
THREADS = [EM.Thread((-ARCH_HALF - 2.0, 40.0, STAGE_Z), SYMBOLS[0].start(), 0.0, BEATS[0], sag=0.0, width=0.035,
                     rest=0.25, swell=SWELL)]
for _i in range(8):
    THREADS.append(EM.Thread(SYMBOLS[_i].end(), SYMBOLS[_i + 1].start(), BEATS[_i + 1] - 0.06, BEATS[_i + 1] + 0.04,
                             sag=0.55, width=0.035, rest=0.30, swell=SWELL))

# --------------------------------------------------------------------------------------------- the emblem
LOGO_AT, LOGO_SIZE = (0.0, 10.0, STAGE_Z), 6.4
_hl, _hr, _ring = EM.logo_outline(("heart_l", "heart_r", "ring"))
OUTLINE = [
    EM.Embroidery([_hl], pos=LOGO_AT, size=LOGO_SIZE, t0=HEARTS[0], dur=HEARTS[1] - HEARTS[0],
                  color=BR.LOGO_COLORS["gold"], width=0.016, stitch=0.03, swell=SWELL, ease=0.3),
    EM.Embroidery([_hr], pos=LOGO_AT, size=LOGO_SIZE, t0=HEARTS[0], dur=HEARTS[1] - HEARTS[0],
                  color=BR.LOGO_COLORS["rose"], width=0.016, stitch=0.03, swell=SWELL, ease=0.3),
    EM.Embroidery([_ring], pos=LOGO_AT, size=LOGO_SIZE, t0=RING[0], dur=RING[1] - RING[0] - 0.04,
                  color="#fff3da", width=0.012, stitch=0.03, bright=0.8, swell=SWELL, ease=0.3),
]
LOGO = BR.Logo(pos=LOGO_AT, size=LOGO_SIZE, t_in=FILL[0], t_full=FILL[1], arrive="fade", bright=0.55, glow=0.30,
               sparkle=0.10, n=60000)

# ------------------------------------------------------------------------------ the Gratitude, stitched in
WORDS = PW.Words([
    dict(expr="Gratitude", pos=(0.0, 4.55, STAGE_Z), width=13.5, t_in=WORDS_IN, t_read0=WORDS_READ, t_read1=17.0,
         t_out=18.0, arrive="stitch", leave="fade", tint=0.6, pill=True, reflect=False),
], camera=CAMERA)


def _setup(scene):
    for i, s in enumerate(SYMBOLS):
        scene.add("symbol %d" % i, s)
    for i, th in enumerate(THREADS):
        scene.add("thread %d" % i, th)
    for i, o in enumerate(OUTLINE):
        scene.add("outline %d" % i, o)
    scene.add("logo", LOGO)
    WORDS.add_to(scene)


# the royal festival night of Song 8, warmed toward the campaign's rose at the horizon; a still mirror lake
ROYAL = dict(base="night", sky_top="#07020f", sky_mid="#1d0a36", sky_hor="#4a1848", haze_color="#3a1442",
             mist_color="#2a0f3a", hill_color="#050209", water="#030108", sun_az=180.0, sun_el=0.9,
             sun_color="#ffcf8a", sun_int=0.55, sun_size=0.55, sun_disc=5.0, sun_glow=0.8, stars=0.55, milky=0.0,
             clouds=0.04, mist=0.18, ripple=0.12, mirror=1.0, dust=0.35, dust_color="#ffd98a",
             dust_color2="#f2a0b0", bokeh=0.35, rays=0.0)

P3D = dict(camera=CAMERA,
           world=dict(look="royal", looks=dict(royal=ROYAL), arch=None, react=dict(beat=0.25, level=0.15)),
           setup=_setup)
