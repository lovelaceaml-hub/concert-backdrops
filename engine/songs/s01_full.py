"""Song 01, All You Stars of Zion: the full-length video in the approved style "Living Constellations" (2026-12-02).

Owner brief (Anthony, 2026-12-01 and 12-02): lean fully into the Words of Mother's Love and peace campaign, calm
like the original backdrops in tone and quality, the nine songs visibly diverse. Song 01 is open deep space: no
ground, no water, no horizon; the camera looks up into an indigo sky that turns slowly overhead. Full song
(Anthony, 2026-12-02): "Have them all create the full song video. Make sure that it is synced to the music and make
them at the highest quality." So this is the whole recording plus a 15 second calm hold, at 3840x2160, 60 fps.

Music: the concert recording (brass ensemble, 3:08; catalog s01, not stored in the repo), unstretched from 0.0 s,
then silence to TOTAL. The live version has no singing, so no lyrics are shown. The words are the campaign's own:
each of the nine expressions' phrases appears as starlight while its constellation is drawn.

Every time below comes from the Music sync of the recording (Status/Sync/01 ... on Drive; beats, downbeats and
sections): each change lands on a downbeat (bar line) of the music. SYNC holds the downbeats used.

   intro     the star field fades in; at the fanfare the Milky Way brightens and the credit forms, then rests
   soft      a small heart of stars is drawn at the centre and rises away
   verse 1   Greeting, Gratitude, Apology: each constellation is drawn star by star on its bar, round the wheel,
             while its words gather from starlight at the centre, are read, and go back to stars
   verse 2   Inclusiveness, Concession, Respect (the same)
   verse 3   Encouragement, Consideration, Compliment: the wheel of nine is complete
   interlude the music quietens: the wheel rests, a heart of gold and rose is drawn at its centre
   build     the nine flare again one after another on the bars; small hearts in the nine colours drift up
   theme     "The Words of Mother's Love That Bring Peace" forms from starlight at the centre
   climax    "Now let us arise": a great heart is drawn, every star lets go and gathers into the campaign emblem;
             the sky warms to violet
   ending    the emblem holds and glows among the turning stars through the last chord and the 15 s hold
             (never black, no fade out)
"""
import numpy as np

import songs.s03_original as _base

# ------------------------------------------------------------------------------------- music and length
SONG_END = 187.97          # the recording (catalog: 187.966 s decoded)
MUSIC_END = 186.9          # the last sounding moment
HOLD = 15.0
TOTAL = 203.0              # 188 s (the recording padded) + the 15 s calm hold
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = MUSIC_END
_base.SONG_END = SONG_END
_base.FADE = _base.Track([(0.0, 0.0), (1.2, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.WAVES = []
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402

TOTAL = 203.0
NFRAMES = int(round(TOTAL * FPS))  # noqa: F405
SONG_END = 187.97
MUSIC_END = 186.9
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.6
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE

# ---------------------------------------------------------------------------------------- the sync
# From the cloud Music sync of the recording (2026-12-02, run 46849853293; Drive Status/Sync/01 All You Stars of
# Zion (brass ensemble 3m08, backdrop timing)/sync.json, sha256 2ef650dc... matches the catalog): the downbeats
# (bar lines, seconds) and the eleven sections (start, end, energy). Sync tempo 75 bpm (a bar about 1.62 s).
SYNC_DOWNBEATS = [
    0.62, 2.22, 3.84, 5.46, 7.10, 8.68, 10.30, 11.96, 13.54, 15.18, 16.00, 17.60,
    19.18, 20.90, 22.50, 22.70, 24.32, 25.72, 27.34, 27.96, 30.00, 30.58, 31.20, 31.64,
    32.22, 33.34, 33.60, 33.80, 35.44, 37.04, 38.68, 39.28, 40.28, 41.96, 43.60, 45.16,
    46.78, 48.42, 50.04, 51.68, 53.30, 54.90, 56.52, 58.14, 59.80, 61.40, 62.00, 64.60,
    66.26, 67.88, 69.52, 71.10, 72.76, 74.40, 75.98, 76.56, 77.60, 79.20, 80.80, 82.44,
    84.10, 84.70, 85.70, 87.34, 88.94, 89.52, 91.18, 93.80, 95.44, 96.26, 97.06, 98.70,
    100.32, 101.94, 103.58, 105.16, 106.78, 108.38, 110.02, 113.12, 113.90, 114.90, 116.52, 119.78,
    120.58, 122.18, 123.78, 125.42, 127.06, 128.64, 130.18, 130.28, 131.94, 133.56, 135.18, 136.78,
    138.38, 141.66, 143.26, 144.84, 146.38, 146.50, 148.14, 148.96, 149.74, 150.56, 151.34, 151.98,
    152.18, 152.82, 152.98, 154.62, 155.44, 156.22, 157.06, 157.88, 158.70, 159.52, 161.14, 163.56,
    164.38, 165.98, 167.58, 168.36, 169.20, 170.84, 171.70, 172.50, 173.32, 174.12, 175.74, 177.34,
    178.54, 178.96, 179.78, 180.58, 183.82,
]
SECTIONS = [(0.00, 7.10, 0.07), (7.10, 25.72, 0.43), (25.72, 50.04, 0.50), (50.04, 62.00, 0.42), (62.00, 77.60, 0.56), (77.60, 98.70, 0.57), (98.70, 113.12, 0.62), (113.12, 131.94, 0.24), (131.94, 151.98, 0.57), (151.98, 167.58, 0.61), (167.58, 187.97, 0.47)]


def bar(t):
    """The downbeat nearest to t."""
    d = np.asarray(SYNC_DOWNBEATS)
    return float(d[np.argmin(np.abs(d - t))])


def sec(k):
    """Start of sync section k (1..11)."""
    return SECTIONS[k - 1][0]


# the times of the film, each on a downbeat of the music
T_FANFARE = sec(2)                 # 7.10   the brass enters in full: the Milky Way brightens, the credit forms
T_SOFT = bar(20.9)                 # 20.90  the music softens: a small heart of stars
T_QUIET = sec(8)                   # 113.12 the quiet interlude (lowest energy section)
T_BUILD = sec(9)                   # 131.94 the build
T_THEME = sec(10)                  # 151.98 the last great section: the campaign's name
T_FINAL = sec(11)                  # 167.58 the final section ("Now let us arise")
T_HEART = bar(166.0)               # 165.98 the great heart is drawn ...
T_HEART_FULL = bar(168.4)          # 168.36 ... and is whole
T_GATHER = bar(169.2)              # 169.20 every star lets go and gathers into the emblem
T_EMBLEM = bar(172.5)              # 172.50 the emblem is whole
T_WARM = bar(171.7)                # 171.70 the sky warms to violet

# the nine constellations: three in sync section 3, then six across sections 5 to 7 (two per section, the
# first on the section's own first bar), each drawn on a downbeat
DRAW = [sec(3), bar(sec(3) + 8.1), bar(sec(3) + 16.2),
        sec(5), bar(sec(5) + 7.8), sec(6), bar(sec(6) + 10.55), sec(7), bar(sec(7) + 7.2)]
# the build: each of the nine flares again, one bar apart, from the build's first bar
_i0 = SYNC_DOWNBEATS.index(T_BUILD)
FLARE = [SYNC_DOWNBEATS[_i0 + k] for k in range(9)]

_base.CREDIT.update(song="All You Stars of Zion", concert="The Words of Mother’s Love Healing Concert",
                    t_in=T_FANFARE, t_full=T_FANFARE + 1.2, t_move=T_FANFARE + 4.5, t_rest=T_FANFARE + 6.0)
CREDIT = _base.CREDIT

# ------------------------------------------------------------------------------------------- the camera
# Standing on the ground and looking up 59 degrees into the sky: no horizon in the picture. The sky turns
# slowly overhead (the camera rolls a few degrees over the song and the star dome turns about its pole).
EYE = np.array((0.0, 2.0, 0.0))
CENTER = np.array((0.0, 300.0, -180.0))
CAMERA = Rig([
    dolly(tuple(EYE), tuple(EYE + (0.0, 0.0, -14.0)), 0.0, TOTAL, look=(tuple(CENTER), tuple(CENTER)), fov=42.0,
          roll=(-5.0, 4.0), aperture=0.0, blend=0.0, ease="linear"),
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
FORM = 2.4                 # seconds to draw one constellation
LET_GO = T_GATHER          # every star lets go into the emblem
OUT = 1.8
GLOW = {"Compliment": "#8C9FEA"}     # the dark navy Compliment as the lighter glow words.py gives it


def wheel_pos(i):
    a = np.pi / 2.0 - 2.0 * np.pi * i / 9.0          # clockwise from the top
    return on_sky(WHEEL[0] * np.cos(a), WHEEL[1] * np.sin(a))


def _setup(scene):
    from p3d.words import Word

    for i, name in enumerate(BR.LABELS):
        t0 = DRAW[i]
        # its words leave before the next words (or the interlude's heart) arrive at the centre
        nxt = DRAW[i + 1] if i + 1 < len(DRAW) else T_QUIET
        w_out = min(t0 + 7.6, nxt + 0.1)
        scene.add("constellation %d" % i, BR.Constellation(
            name, stars=30, pos=wheel_pos(i), size=SYM_SIZE, face="screen", camera=CAMERA, t0=t0, dur=FORM,
            hold=LET_GO - (t0 + FORM), out=OUT, intensity=0.9, seed=11 + i, reflect=False, color=GLOW.get(name)),
            reflect=False)
        # its words gather from starlight at the centre while it is drawn, are read, and go back to stars
        scene.add("words %d" % i, Word(
            expr=name, pos=on_sky(0.0, -2.0), width=120.0, face="screen", camera=CAMERA, t_in=t0 + 0.3,
            t_read0=t0 + 1.9, t_read1=w_out - 1.6, t_out=w_out, arrive="stars", leave="stars", bright=0.9,
            halo=0.8, sparkle=0.6, n=26000, reflect=False))
        # the build: it flares again, brighter, on its bar
        f0 = FLARE[i]
        scene.add("flare %d" % i, BR.Constellation(
            name, stars=30, pos=wheel_pos(i), size=SYM_SIZE * 1.04, face="screen", camera=CAMERA, t0=f0, dur=1.4,
            hold=1.2, out=2.0, intensity=0.6, seed=11 + i, reflect=False, color=GLOW.get(name)), reflect=False)

    # the soft section: a small heart of stars is drawn at the centre and rises away
    scene.add("small heart", BR.HeartForm(
        on_sky(0.0, 0.0), size=36.0, face="screen", camera=CAMERA, n=90, scatter=60.0, t0=T_SOFT, t1=T_SOFT + 3.2,
        hold=3.0, release=2.0, then="up", color=["#ffe2b0", "#F2B25E", "#EE62A6"], point=0.9, bright=0.9, dof=0.0),
        reflect=False)
    # the interlude: a heart of gold and rose at the centre of the completed wheel
    scene.add("quiet heart", BR.HeartForm(
        on_sky(0.0, -4.0), size=54.0, face="screen", camera=CAMERA, n=140, scatter=80.0, t0=T_QUIET,
        t1=T_QUIET + 3.6, hold=T_BUILD + 4.0 - (T_QUIET + 3.6), release=2.4, then="up",
        color=["#F2B25E", "#EA5A5E", "#ffe2b0", "#EE62A6"], point=1.0, bright=1.0, dof=0.0), reflect=False)
    # the theme: the campaign's name in starlight
    scene.add("theme", Word(
        label="", lines=["The Words of Mother’s Love", "That Bring Peace"], pos=on_sky(0.0, -2.0), width=150.0,
        face="screen", camera=CAMERA, t_in=T_THEME, t_read0=T_THEME + 2.4, t_read1=T_HEART - 1.6,
        t_out=T_HEART, arrive="stars", leave="stars", color="#ffe9c4", glow="#ffd9a0", bright=0.95,
        halo=0.9, sparkle=0.7, n=34000, reflect=False))
    # the climax: a great heart drawn star by star, then everything gathers into the emblem
    scene.add("heart", BR.HeartForm(
        on_sky(0.0, -4.0), size=62.0, face="screen", camera=CAMERA, n=150, scatter=90.0, t0=T_HEART,
        t1=T_HEART_FULL, hold=T_GATHER - T_HEART_FULL, release=1.4, then="up", color=["#F2B25E", "#EA5A5E", "#ffe2b0", "#EE62A6"],
        point=1.1, bright=1.1, dof=0.0), reflect=False)
    scene.add("emblem", BR.Logo(
        pos=on_sky(0.0, 4.0), size=80.0, face="screen", camera=CAMERA, t_in=T_GATHER,
        t_full=T_EMBLEM, t_out=None, arrive="gather", bright=0.42, white=0.42, glow=0.28, sparkle=0.2,
        n=60000, reflect=False), reflect=False)
    # small sparkling hearts in the nine colours: through the build, and again once the emblem is whole
    scene.add("build hearts", BR.Hearts(
        "sparkle", n=22, center=on_sky(0.0, 0.0, -150.0), box=(130.0, 70.0, 20.0), size=(0.6, 1.2),
        drift=(0.3, 1.4, 0.0), t0=T_BUILD, t1=T_THEME + 4.0, fade=2.0, dof=0.0), reflect=False)
    scene.add("hearts", BR.Hearts(
        "sparkle", n=30, center=on_sky(0.0, 0.0, -150.0), box=(110.0, 60.0, 20.0), size=(0.7, 1.4),
        drift=(0.4, 1.6, 0.0), t0=T_EMBLEM - 0.6, t1=TOTAL + 1.0, fade=1.5, dof=0.0), reflect=False)


# open deep space in indigo; the Milky Way brightens at the fanfare; deeper and quieter in the interlude;
# warming to violet as the emblem forms (no dawn, no ground, no water)
_SPACE = dict(base="night", clouds=0.0, hills=0.0, mist=0.0, haze=0.2, sun_int=0.0)
LOOKS = dict(
    dawnless=dict(_SPACE, sky_top="#01020f", sky_mid="#050828", sky_hor="#100f3a", stars=0.8, milky=0.35,
                  dust=0.2, bokeh=0.2, dust_color="#ffe2a8", dust_color2="#c8b8ff"),
    cosmos=dict(_SPACE, sky_top="#02031a", sky_mid="#080b36", sky_hor="#17154e", stars=1.0, milky=1.0,
                dust=0.35, bokeh=0.35, dust_color="#ffe2a8", dust_color2="#c8b8ff"),
    hush=dict(_SPACE, sky_top="#020214", sky_mid="#070930", sky_hor="#141245", stars=0.95, milky=0.75,
              dust=0.25, bokeh=0.25, dust_color="#ffe2a8", dust_color2="#d8c0ff"),
    cosmos_warm=dict(_SPACE, sky_top="#0a0626", sky_mid="#1d1046", sky_hor="#3a1a5c", stars=0.9, milky=0.8,
                     dust=0.45, bokeh=0.45, dust_color="#ffd9a0", dust_color2="#f2b0d0"),
)
# section cues on the video clock (engine/live.py CUES; tools/full_s01/cues.py writes cues.csv and cues.py)
CUES = [("Opening", 0.0, None), ("Fanfare and credit", T_FANFARE, None), ("Small heart", T_SOFT, None)] + \
    [(name, DRAW[i], None) for i, name in enumerate(BR.LABELS)] + \
    [("Interlude heart", T_QUIET, None), ("Build: the nine flare", T_BUILD, None), ("Theme words", T_THEME, None),
     ("Great heart", T_HEART, None), ("Final section", T_FINAL, None), ("Emblem gathers", T_GATHER, None),
     ("Emblem whole", T_EMBLEM, None), ("Music ends, calm hold", SONG_END, TOTAL)]
CUES.sort(key=lambda c: c[1])

P3D = dict(
    camera=CAMERA,
    world=dict(looks=LOOKS,
               look=[(0.0, "dawnless"), (T_FANFARE, "cosmos", 3.0), (T_QUIET - 2.0, "hush", 4.0),
                     (T_BUILD, "cosmos", 6.0), (T_WARM, "cosmos_warm", 4.0)],
               arch=None, star_turn=lambda t: 0.3 * t, react=dict(beat=0.25, level=0.2)),
    setup=_setup,
)
