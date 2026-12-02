"""Song 01, All You Stars of Zion: the rich full-length film in the approved look "Living Constellations"
(2026-12-02, second version of the day).

Owner notes (Anthony, 2026-12-02): last night's films were too simple. "They need to really reflect the words of
mother's love, and they need to really match the song beats and sound with their movements and effects." Keep the
chosen look but far richer (detail, depth, layers, motion, story); imagery plus key words at the right moments,
readable at least 2.5 s and never over a figure; music sync for everything: every beat pulses something, the
drums and percussion trigger effects, each instrument group drives its own element, swells grow the picture,
section changes change the scene, the big moments land on the measured climaxes. 1080p preview first, no 4K yet.

The look stays: open deep space in indigo, no ground, no water, no horizon, the camera looking up 59 degrees into
a sky that turns slowly; constellations in the exact campaign colours round a wheel of nine; the heart; the
emblem. New: the youth of Zion are people of light drawn as constellations (stars at the joints, fine lines, long
robes outlined in stars, faceless soft heads), and they act out this song's two Words of Mother's Love
(Compliment and Encouragement, as in the song catalog) in the pattern of CREATIVE-RULES: someone notices
another, chooses a loving act, the other responds, and the light of it changes the sky.

The music: the concert recording (brass ensemble, 3:08; Drive only), unstretched from 0.0 s, then the 15 s calm
hold. Every time below comes from the measured sync (tools/full_s01/sync/react_s01.json: beats, bar lines,
sections, per-instrument hits, loudness and swells; numbers only). The live version has no singing, so the
"sung moments" are the melody's measured phrase entries and the sections of the song's form.

   0:00  intro       the deep sky wakes star by star on the snare and cymbal; one warm morning star at the centre
   0:07  fanfare     the credit forms, the Milky Way brightens, the nine seeds of the wheel appear one by one;
                     every trumpet hit flares gold stars high in the sky, the horns rose stars, the low brass
                     violet clouds; a shooting star on every strong cymbal
   0:19  soft        the morning star rises; stars fall like a gentle snow and the youth of Zion form from them,
                     star by star, one on each bar line ("all you stars of Zion")
   0:26  the work    one after another the young people lift small lights and set them in the sky as new stars
   0:37  COMPLIMENT  one of them has worked the longest and straightens, tired; her friend notices, turns to her
                     and applauds; "Compliment: You're amazing. You're doing great!" Both hearts light at the same
                     moment; the sky answers with a bloom of new stars and the Compliment constellation is drawn
   0:50  unity       they reach toward each other and a thread of gold passes hand to hand, one link per bar;
                     in the hush at 0:56 Mother's light (light only) glows from the upper right, warming the sky
   1:02  torches     a flame-star appears in each raised hand, passed along the row, flaring on every trumpet hit
   1:18  arise       beams rise from every torch to Mother's light, pulses running up them on the beats
   1:27  glory       the strongest stretch (tuba and timpani): the sky flushes rose and gold, rings spread on every
                     timpani hit; light falls from above into every heart (power and strength); at the climax
                     (1:42) everyone raises their arms and the light bursts out over the sky
   1:43  let us arise  they turn outward, lights held high
   1:53  ENCOURAGEMENT  the music falls quiet and the sky deepens; one kneels, head bowed; her friend notices,
                     kneels beside her and lays a hand on her shoulder; "Encouragement: I'll pray (or root) for
                     you. Everything will go well." Violet strength flows into her heart with the horns; on the
                     build she rises, and the Encouragement constellation is drawn
   2:12  to the world  the youth rise as comets into the sky, each lighting a constellation of the wheel, one per
                     bar; small far people of light appear across the sky on the horn and trumpet hits, joined by
                     a net of gold that grows with the build
   2:32  theme       "The Words of Mother's Love That Bring Peace" forms from starlight; nine ribbons of light in
                     the campaign colours wave with the horns and trumpets
   2:48  final       a great heart is drawn; in the hush before the last climb every star lets go and gathers
                     into the campaign emblem, whole on the climax; the sky warms to violet; the emblem holds
                     through the last chord and the 15 s calm hold (never black)
"""
import numpy as np

from songs import s01_full as F
from songs.s01_full import *  # noqa: F401,F403  (the base settings: length, credit, looks, fonts)

from music_react_s01 import Music
from p3d import brand as BR
from p3d import master_brand as MB
from p3d.actor import Actor
from p3d.camera import Rig, dolly
from p3d.words import Word
from songs import s01_rich_fx as X

TOTAL = F.TOTAL
NFRAMES = F.NFRAMES
SONG_END, MUSIC_END = F.SONG_END, F.MUSIC_END

M = Music("tools/full_s01/sync/react_s01")
SKY = X.Sky(F.EYE, F.CENTER)
on_sky = F.on_sky
wheel_pos = F.wheel_pos
LABELS = list(BR.LABELS)
GLOW = {"Compliment": "#8C9FEA", "Respect": "#97A5FA"}
NINE_LIGHT = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#97A5FA", "#9E6AF6", "#EE62A6", "#8C9FEA"]


def bar(t):
    return M.nearest(t)


def sec(k):
    return M.section_start(k - 1)


# ------------------------------------------------------------------------------------------- the times
T_FANFARE = sec(2)              # 7.10
T_SEEDS = bar(8.7)              # 8.68
T_FALL = bar(19.2)              # 19.18  the soft pocket: stars fall
FORM = [bar(20.9), bar(22.5), bar(24.3), bar(25.7), bar(27.3)]     # each person forms on a bar line
FORM_WHO = [2, 1, 3, 0, 4]                                           # centre outward
T_WORK = [bar(28.0), bar(30.6), bar(32.2), bar(33.8), bar(35.4)]     # the lights set in the sky
WORK_WHO = [0, 3, 4, 2, 1]
T_NOTICE = 36.67                # melody phrase entry: she notices
T_CLAP = bar(38.7)              # 38.68
C_READ = (bar(40.3), bar(46.8) - 0.4)                                # Compliment readable 40.28 to 46.38
T_HEARTS = bar(40.3)            # both hearts light together
T_C_ANSWER = bar(42.0)          # 41.96 the sky answers
T_C_CONST = bar(43.6)           # 43.60 the Compliment constellation is drawn (timpani hit at 43.64)
T_UNITY = sec(4)                # 50.04
LINKS_T = [bar(50.0), bar(51.7), bar(53.3), bar(54.9)]
T_MOTHER = bar(56.5)            # 56.52 the hush: Mother's light glows
T_TORCH = sec(5)                # 62.00
TORCH_T = [bar(62.0), bar(64.6), bar(66.3), bar(67.9), bar(69.5)]
TORCH_WHO = [2, 1, 3, 0, 4]
T_ARISE = sec(6)                # 77.60
BEAM_T = [bar(77.6), bar(79.2), bar(80.8), bar(82.4), bar(84.1)]
T_GLORY = bar(87.3)             # 87.34 the strongest stretch begins
T_RAIN = (bar(89.0), bar(101.9))
T_CLIMAX = bar(101.9)           # 101.94 (swell peak 101.71)
T_OUT = bar(103.6)              # 103.58 let us arise: they turn outward
T_QUIET = sec(8)                # 113.12
T_KNEEL = bar(114.9)
T_E_NOTICE = bar(116.5)
T_E_TOUCH = bar(119.8)          # 119.78
E_READ = (bar(120.6), bar(127.1) - 0.5)                              # Encouragement readable 120.58 to 126.56
T_RISE = bar(125.4) + 1.2       # 126.62, the trumpet's entry at 126.64
T_E_CONST = bar(128.6)          # 128.64
T_BUILD = sec(9)                # 131.94
_i0 = int(np.argmin(np.abs(M.downbeats - T_BUILD)))
FLARE = [float(M.downbeats[_i0 + k]) for k in range(9)]   # the nine, one per bar
LEAVE_WHO = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4}     # constellation i is lit by person LEAVE_WHO[i] rising into it
T_THEME = sec(10)               # 151.98
T_FINAL = sec(11)               # 167.58
T_HEART = T_FINAL - 1.4         # the theme words have gone before the final section turns the camera
T_DESCEND = (T_FINAL, bar(174.1))   # 167.58 to 174.12 the gaze comes down from the stars to the mirror lake
T_GATHER = bar(173.3)           # 173.32 the sky's constellations have risen away; the Earth forms
T_SWIRL = (bar(173.3) + 0.2, bar(179.8))   # the nine expression symbols circle the Earth, burst at 179.78
T_SETTLE = (bar(178.5), bar(179.8))        # 178.54 to 179.78 the Earth slows, its pole swings to the logo's
T_EMBLEM = 181.43               # the last swell's measured peak (react_s01.json climaxes)
T_LOGO = (T_EMBLEM - 2.0, T_EMBLEM)        # the Earth becomes the emblem, whole on the last climax
T_CARD = (T_EMBLEM, bar(183.8))            # the end card's words form, settled at 183.82, before the hold
T_WARM = T_FINAL

GLORY_AT = SKY.p(205.0, 112.0, 0.0)     # Mother's light: only light, upper right
STAR_AT = lambda t: SKY.p(0.0, -42.0 + 154.0 * float(X.ss(T_FALL, T_FALL + 5.5, t)), 0.0)   # the morning star rises

# the old corner credit is replaced by the opening title card and the bottom-left signature (Anthony, 2026-12-02)
F.CREDIT.update(t_in=1e9, t_full=1e9 + 1.0, t_move=1e9 + 2.0, t_rest=1e9 + 3.0)
T_TITLE = (0.8, 3.2, bar(13.5), bar(15.2))   # the title card: forms, readable, dissolves on 13.54, gone 15.18
# the corner signature's windows: the corner is free of people and words then (the people stand right of it)
SIGNATURE = [(16.0, 24.0), (140.0, 150.0), (156.5, 165.0)]   # only while no person can pass under it
CREDIT = F.CREDIT

# ------------------------------------------------------------------------------------------- the camera
# As approved: standing on the ground looking up 59 degrees, the sky turning overhead; the eye drifts a few
# metres sideways over the song so the near and far layers of stars move against each other (depth).
# Anthony (2026-12-02): "the camera shouldn't be stationary. But it should also move." The view never sits
# still: one smooth path through keys that sit on bar lines and section starts (slow push-ins on the two acts,
# rises with the torches, a sweep toward Mother's light, the biggest push landing on the 1:42 climax, a wide
# sweep up with the comets, the descent to the lake), plus a slow wander so even the holds drift. The words and
# the corner signature are pinned to the screen (screen_at) so they stay steady while the sky moves behind them.
from p3d.camera import fly  # noqa: E402

LOW = F.EYE + 350.0 * np.array((0.0, np.sin(np.radians(7.0)), -np.cos(np.radians(7.0))))   # 7 degrees up
_ED = F.EYE + (14.0, 3.0, -24.0)
E = lambda x, y, z: tuple(F.EYE + (x, y, z))
L = lambda x, y: tuple(on_sky(x, y))
CAM_KEYS = [  # time, eye, look, fov, roll
    (0.0, E(-14, 0, 6), L(0, 0), 45.0, -4.0),
    (T_FANFARE, E(-12, 1, 0), L(0, 0), 44.0, -3.5),
    (bar(13.5), E(-9, 2, -6), L(0, 2), 42.5, -3.0),            # the title card dissolves
    (T_FALL, E(-7, 3, -10), L(0, 8), 42.0, -2.0),              # stars fall
    (sec(3), E(-3, 2, -14), L(20, 8), 43.0, 0.0),            # down to the youth
    (T_NOTICE, E(1, 2, -16), L(28, 10), 41.0, 1.0),
    (C_READ[0], E(4, 0, -22), L(36, 14), 37.0, 1.5),          # in on the Compliment pair
    (bar(46.8), E(6, 0, -25), L(40, 14), 36.5, 2.0),
    (T_UNITY, E(8, 2, -18), L(34, 6), 43.5, 1.0),            # back out: the whole row
    (T_MOTHER, E(10, 4, -18), L(50, 10), 43.0, 0.0),
    (T_TORCH, E(10, 8, -20), L(40, 12), 42.0, -1.0),          # the torches rise
    (T_ARISE, E(8, 10, -24), L(60, 16), 41.0, -2.0),            # toward Mother's light
    (T_GLORY, E(4, 6, -30), L(78, 10), 40.0, -2.0),
    (T_CLIMAX, E(0, 4, -44), L(60, 14), 34.0, 0.0),             # the biggest push lands on the climax
    (bar(106.8), E(-4, 4, -24), L(30, 8), 45.0, 1.0),         # and opens out
    (T_QUIET, E(-6, 2, -20), L(18, 6), 43.0, 2.0),
    (T_E_TOUCH, E(-8, 0, -28), L(10, 10), 36.0, 2.0),          # in on the Encouragement pair
    (bar(127.1), E(-6, 0, -30), L(10, 10), 36.5, 1.0),
    (T_BUILD, E(-4, 2, -20), L(0, -8), 44.0, 0.0),
    (bar(138.4), E(4, 6, -14), L(0, 22), 47.0, -2.0),          # up with the comets (swell peak 138.13)
    (bar(146.4), E(10, 6, -16), L(-10, 14), 46.0, -3.0),
    (T_THEME, E(12, 4, -20), L(0, 4), 43.0, -1.0),
    (bar(161.1), E(14, 4, -26), L(0, 0), 39.5, 0.0),           # in on the theme (swell peak 160.64)
    (T_DESCEND[0], E(12, 3, -22), L(0, 0), 42.0, 0.0),
    (T_DESCEND[1], tuple(_ED), tuple(LOW), 42.0, 0.0),         # down to the mirror lake
    (T_EMBLEM, tuple(_ED + (0.0, 0.0, -8.0)), tuple(LOW + (0.0, 4.0, 0.0)), 40.0, 0.0),
    (TOTAL, tuple(_ED + (2.0, 0.0, -14.0)), tuple(LOW + (0.0, 6.0, 0.0)), 39.0, 0.0),
]
_kt = np.array([k[0] for k in CAM_KEYS])


def _smooth_keys(vals):
    v = np.array(vals, np.float64)

    def f(t):
        i = int(np.clip(np.searchsorted(_kt, t) - 1, 0, len(_kt) - 2))
        u = float(np.clip((t - _kt[i]) / (_kt[i + 1] - _kt[i]), 0.0, 1.0))
        u = u * u * (3.0 - 2.0 * u)
        return float(v[i] * (1.0 - u) + v[i + 1] * u)
    return f


class _Wander(fly):
    """The keyed path, plus a slow wander of the eye so the view is never still (fades out on the lake)."""

    def pose(self, t):
        p, q = super().pose(t)
        k = 1.0 - float(X.ss(T_DESCEND[0], T_DESCEND[1], t)) * 0.7
        w = np.array((3.0 * np.sin(0.13 * t), 1.6 * np.sin(0.09 * t + 1.0), 2.0 * np.sin(0.07 * t + 2.0)))
        return p + k * w, q


CAMERA = Rig([_Wander([(k[0], k[1], k[2]) for k in CAM_KEYS], fov=_smooth_keys([k[3] for k in CAM_KEYS]),
                      roll=_smooth_keys([k[4] for k in CAM_KEYS]), aperture=0.0, blend=0.0)],
             blend=1.5, handheld=0.04, min_height=0.5)

_TAN0 = np.tan(np.radians(21.0))


def screen_at(x, y):
    """A place pinned to the picture: (x, y) metres as on the approved sky plane (half height 133.6), kept
    there whatever the camera does (the distance follows the lens so sizes stay the same)."""
    def f(t, cam=None):
        c = CAMERA.state(t)
        r, u, fw = c.basis()
        d = 348.0 * _TAN0 / np.tan(np.radians(c.fov) / 2.0)
        return np.asarray(c.pos, np.float64) + fw * d + r * x + u * y
    return f


# the Earth and the end card stand above the mirror lake, seen level
_dir = lambda el: np.array((0.0, np.sin(np.radians(el)), -np.cos(np.radians(el))))
EARTH_AT = _ED + 300.0 * _dir(15.5)
EARTH_R = 20.0
CARD_TITLE_AT = _ED + 300.0 * _dir(6.3)
CARD_TAG_AT = _ED + 300.0 * _dir(3.6)

# ------------------------------------------------------------------------------------------- the people
# Five young people of light on one stage, life size metres, x across the picture. Women and men; every touch
# is between two women (CREATIVE-RULES); the threads of light between neighbours never touch.
XS = [-2.75, -1.375, 0.0, 1.375, 2.75]     # shifted right on the sky (origin x 60): the bottom left stays free
SHAPES = ["woman", "woman", "woman", "man", "man"]
COLORS = [("#ffe2b0", "#f6c88a"), ("#ffe6c4", "#f2b0c8"), ("#fff0d8", "#c8b8ff"), ("#ffe2b0", "#9fd0ff"),
          ("#ffe2b0", "#f6c88a")]
A, B = 1, 2       # A works longest, is praised, later kneels; B notices and acts


def _neighbor_palm(i, side, frac=0.42):
    """A point between person i's hand and the neighbour's (so hands reach without touching)."""
    j = i - 1 if side == "L" else i + 1
    return lambda t: np.array((XS[i] + (XS[j] - XS[i]) * frac, 1.25, 0.12))


def _actor(i):
    x = XS[i]
    at = (x, 0.0)
    g = []
    mo = [(-1e9, "stand")]
    face = [(0.0, 0.0)]
    # the work: each lifts a light into the sky
    k = WORK_WHO.index(i)
    tw = T_WORK[k]
    g.append((tw - 0.9, tw + 0.9, "offer"))
    g.append((tw + 0.3, tw + 1.8, "raise_hand", dict(side="R")))
    if i == A:
        # the longest worker: she lifts a second light, then straightens, tired, a small bow of the head
        g.append((T_WORK[1] - 0.9, T_WORK[1] + 1.4, "raise_hand", dict(side="L")))
        g.append((tw + 2.0, T_CLAP + 0.4, "bow", dict(amount=10.0)))
        g.append((T_CLAP + 0.5, C_READ[1] + 1.5, "hand_on_heart", dict(side="R", bow=6.0)))
        face = [(0.0, 0.0), (T_CLAP, 0.0), (T_CLAP + 1.0, 55.0), (C_READ[1] + 1.0, 55.0), (C_READ[1] + 2.5, 0.0)]
    if i == B:
        face = [(0.0, 0.0), (T_NOTICE, 0.0), (T_NOTICE + 1.2, -60.0), (C_READ[1] + 1.0, -60.0), (C_READ[1] + 2.5, 0.0)]
        g.append((T_CLAP, C_READ[1], "clap"))
    # unity: reach toward the neighbours (never touching)
    if i > 0:
        g.append((LINKS_T[i - 1] - 0.6, T_TORCH - 0.5, "reach", dict(side="L", to=_neighbor_palm(i, "L"))))
    if i < 4:
        g.append((LINKS_T[i] - 0.6, T_TORCH - 0.5, "reach", dict(side="R", to=_neighbor_palm(i, "R"))))
    # the torch held high from its time until the turn outward is done
    kt = TORCH_WHO.index(i)
    g.append((TORCH_T[kt] - 0.5, T_QUIET - 1.0, "raise_hand", dict(side="R")))
    # glory: they look up into the light; at the climax both arms go up
    g.append((T_GLORY + 2.0 + 0.3 * i, T_CLIMAX - 0.4, "look_up", dict(amount=14.0)))
    g.append((T_CLIMAX - 0.35, T_CLIMAX + 4.0, "cheer"))
    # let us arise: they turn outward (the middle one stays facing us)
    side = -1.0 if i < 2 else (1.0 if i > 2 else 0.0)
    if i not in (A, B):
        face = face + [(T_OUT, 0.0), (T_OUT + 1.5, 50.0 * side), (T_QUIET - 1.0, 50.0 * side), (T_QUIET + 1.0, 0.0)]
    else:
        face = face + [(T_OUT, 0.0), (T_OUT + 1.5, 50.0 * side), (T_QUIET - 1.0, 50.0 * side), (T_QUIET + 1.0, 0.0)]
    # encouragement
    if i == A:
        mo = [(-1e9, "stand"), (T_KNEEL - 0.3, "kneel", dict(dur=1.8, hands="pray", blend=0.1)),
              (T_RISE, "rise", dict(dur=1.9, hands="pray", blend=0.1))]
        g.append((T_KNEEL + 0.8, T_RISE - 0.2, "bow", dict(amount=16.0)))
        face = face + [(T_RISE + 1.5, 0.0), (T_RISE + 2.5, 25.0), (T_BUILD, 25.0)]
    if i == B:
        # she goes to her friend's side, kneels by her, and afterwards goes back to her place
        at = [(0.0, (x, 0.0)), (T_E_NOTICE + 0.3, (x, 0.0)), (T_E_NOTICE + 1.9, (XS[A] + 0.62, 0.22)),
              (T_RISE + 2.5, (XS[A] + 0.62, 0.22)), (T_BUILD - 2.5, (x, 0.0))]
        mo = [(-1e9, "stand"), (T_E_NOTICE + 0.3, "shuffle"), (T_E_NOTICE + 1.9, "kneel", dict(dur=1.5, one=True, blend=0.3)),
              (T_RISE + 0.2, "rise", dict(dur=1.5, one=True, blend=0.1)), (T_RISE + 2.6, "shuffle"), (T_BUILD - 2.5, "stand")]
        face = face + [(T_E_NOTICE, 0.0), (T_E_NOTICE + 1.2, -65.0), (T_RISE + 2.5, -30.0)]
        g.append((T_E_TOUCH, T_RISE + 0.6, "hand_on_shoulder",
                  dict(side="R", to=lambda t: PEOPLE_ACTORS[A].where(t, "shoulder.L", raw=True))))
        g.append((T_E_TOUCH + 0.6, T_RISE, "bow", dict(amount=10.0)))
    face.sort(key=lambda k: k[0])
    clean = []
    for k in face:                          # keep the keys strictly increasing in time
        if not clean or k[0] > clean[-1][0] + 1e-3:
            clean.append(k)
    return Actor(SHAPES[i], at=at, facing=clean, motion=mo, gesture=sorted(g, key=lambda q: q[0]),
                 seed=3.0 + i)


PEOPLE_ACTORS = [None] * 5
for _i in range(5):
    PEOPLE_ACTORS[_i] = _actor(_i)

# who is in focus: the others dim to stars while a pair acts
_FOCUS = [(T_NOTICE - 0.5, C_READ[1] + 2.0), (T_QUIET + 0.5, T_RISE + 2.0)]


def _dim(i):
    def f(t):
        if i in (A, B):
            return 1.0
        d = 0.0
        for a, b in _FOCUS:
            d = max(d, X.win(t, a, b, 1.5, 1.5))
        return 1.0 - 0.6 * d
    return f


def _heart(i):
    def f(t):
        h = 0.0
        if i in (A, B):
            h = max(h, X.win(t, T_HEARTS, C_READ[1] + 1.0, 0.25, 2.0))
        if i == A:
            h = max(h, 0.7 * X.win(t, E_READ[0], T_RISE + 1.0, 4.0, 0.3), X.win(t, T_RISE, T_RISE + 5.0, 0.2, 2.5))
        if i == B:
            h = max(h, 0.5 * X.win(t, T_E_TOUCH, T_RISE + 2.0, 1.0, 1.5))
        h = max(h, 0.8 * X.win(t, T_CLIMAX - 0.2, T_CLIMAX + 4.0, 0.15, 2.0))
        return h
    return f


class _People(X.StarPeople):
    def sample(self, t):
        for i, p in enumerate(self.people):
            p.bright = _dim(i)(t)
        return super().sample(t)


PEOPLE = []
for _i in range(5):
    k = FORM_WHO.index(_i)
    wi = [w for w, who in LEAVE_WHO.items() if who == _i][0]
    PEOPLE.append(X.Person(PEOPLE_ACTORS[_i], color=COLORS[_i][0], color2=COLORS[_i][1], form=(FORM[k], 1.6),
                           leave=(FLARE[wi] - 1.7, 1.7), up_to=None,
                           heart=_heart(_i), seed=_i))
# the place in the sky each one rises to: their constellation of the wheel (picture-plane x, y)
for _wi, _who in LEAVE_WHO.items():
    _a = np.pi / 2.0 - 2.0 * np.pi * _wi / 9.0
    PEOPLE[_who].up_to = (F.WHEEL[0] * np.cos(_a), F.WHEEL[1] * np.sin(_a))

STAGE = _People(SKY, PEOPLE, origin=(75.0, -104.0, -60.0), scale=52.0, music=M)


def hand(i, name="palm.R"):
    return lambda t: STAGE.place(i, t, name)


# ------------------------------------------------------------------------------------------- the work
class Lifted:
    """The lights the youth set in the sky: each leaves a palm at its time, rises and stays as a star that
    flares on the horn hits."""

    def __init__(self):
        r = np.random.default_rng(9)
        self.items = []
        for k, (t0, who) in enumerate(zip(T_WORK, WORK_WHO)):
            for j in range(3 if who == A else 2):
                self.items.append((t0 + 0.6 * j, who, r.uniform(-200, 200), r.uniform(-10, 120)))
        self.items.append((T_WORK[1] + 0.4, A, -150.0, 95.0))

    def sample(self, t):
        if t < T_WORK[0] - 0.5 or t > T_GATHER + 2.0:
            return None
        P, A_, S = [], [], []
        hn = M.hit(t, "horns")
        for k, (t0, who, x, y) in enumerate(self.items):
            if t < t0:
                continue
            u = float(X.ss(t0, t0 + 2.2, t))
            src = STAGE.place(who, t0, "palm.R") if t < t0 + 2.2 else None
            dst = SKY.p(x, y, 40.0)
            p = dst if src is None else src + (dst - src) * u
            P.append(p)
            A_.append(1.0 - X.ss(T_GATHER, T_GATHER + 2.0, t))
            S.append(3.0 + 2.5 * hn * (k % 2) + 3.0 * (1.0 - u))
        if not P:
            return None
        return dict(pos=np.array(P), size=np.array(S), color=X.lin("#ffe9c0"), alpha=np.array(A_), emit=2.0,
                    kind="spark", twinkle=0.3, dof=0.0, fog=0.0, reflect=False)


# ------------------------------------------------------------------------------------------- falling stars
class StarFall:
    """The soft pocket: stars fall slowly like snow, each to a place on a person about to form."""

    def __init__(self, n=420):
        r = np.random.default_rng(13)
        self.who = r.integers(0, 5, n)
        self.j = r.integers(0, len(X.JOINTS), n)
        self.x0 = r.uniform(-240, 240, n)
        self.y0 = r.uniform(120, 170, n)
        self.t0 = T_FALL + r.uniform(0.0, 3.0, n)

    def sample(self, t):
        if t < T_FALL or t > FORM[-1] + 2.0:
            return None
        tgt_t = np.array([FORM[FORM_WHO.index(w)] for w in self.who])
        u = np.clip((t - self.t0) / np.maximum(tgt_t + 0.3 - self.t0, 0.5), 0.0, 1.0)
        if getattr(self, "dst", None) is None:       # where each lands: the person's star at their forming time
            self.dst = np.array([STAGE.place(w, tgt_t[k], X.JOINTS[self.j[k]]) for k, w in enumerate(self.who)])
        dst = self.dst
        src = SKY.p(self.x0, self.y0, 0.0)
        e = u ** 1.3
        sway = np.sin(t * 1.3 + self.x0) [:, None] * SKY.R[None] * 6.0 * (1 - u)[:, None]
        pos = src + (dst - src) * e[:, None] + sway
        a = (u > 0) * (u < 1) * 0.9
        return dict(pos=pos, size=1.4, color=X.lin("#fff2dc"), alpha=a, emit=1.8, kind="spark",
                    vel=(dst - src) / 3.0, dof=0.0, fog=0.0, reflect=False)


# ------------------------------------------------------------------------------------------- the scene
def calm(t):
    """1 normally, lower while words are read (the layers behind the words settle)."""
    w = max(X.win(t, C_READ[0] - 1.0, C_READ[1] + 1.0, 1.0, 1.0), X.win(t, E_READ[0] - 1.0, E_READ[1] + 1.0, 1.0, 1.0),
            X.win(t, T_THEME + 1.0, T_HEART, 1.5, 1.0))
    return 1.0 - 0.45 * w


def _setup(scene):
    # depth layers, far to near
    scene.add("nebula", X.Nebula(SKY, M, gain=lambda t: calm(t) * X.ss(0.0, 5.0, t) * (1.0 - 0.45 * X.ss(SONG_END, TOTAL, t))),
              reflect=False)
    scene.add("instrument stars far", X.InstrumentStars(SKY, M, n=1100, depth=(250.0, 800.0), seed=17,
                                                         gain=lambda t: X.ss(0.0, 3.0, t)), reflect=False)
    scene.add("instrument stars near", X.InstrumentStars(SKY, M, n=320, depth=(-160.0, 60.0), seed=19,
                                                          groups=["trumpets", "horns", "snare", "cymbals"],
                                                          gain=lambda t: calm(t) * X.ss(0.0, 3.0, t)), reflect=False)
    scene.add("shooting", X.ShootingStars(SKY, M, groups=(("cymbals", 0.8), ("trumpets", 0.92)), gain=lambda t: 1.0 if t > T_FANFARE else 0.0), reflect=False)
    scene.add("morning star", X.MorningStar(STAR_AT, M, gain=lambda t: X.ss(T_TITLE[2], T_TITLE[3] + 1.0, t) * (1.0 - X.ss(T_GATHER - 3.0, T_GATHER, t))),
              reflect=False)

    # the nine seeds of the wheel, and the constellations as they are lit
    places = [wheel_pos(i) for i in range(9)]
    lit = {8: (T_C_CONST, T_GATHER), 6: (T_E_CONST, T_GATHER)}
    for i in range(9):
        lit.setdefault(i, (FLARE[i], T_GATHER))
    scene.add("seeds", X.Seeds(places, NINE_LIGHT, M, T_SEEDS, lit=lit, t_out=T_GATHER), reflect=False)
    for i, name in enumerate(LABELS):
        t0 = lit[i][0]
        scene.add("constellation %d" % i, X.Gain(BR.Constellation(
            name, stars=30, pos=wheel_pos(i), size=F.SYM_SIZE, face="screen", camera=CAMERA, t0=t0, dur=2.4,
            hold=T_GATHER - (t0 + 2.4), out=1.8, intensity=0.95, seed=11 + i, reflect=False, color=GLOW.get(name)),
            lambda t, i=i: 0.8 + 0.25 * M.downbeat(t) + 0.2 * M.hit(t, "horns" if i % 2 else "trumpets")), reflect=False)
        if i in (6, 8):        # the two of this song flare again in the build, on their bar
            f0 = FLARE[i]
            scene.add("flare %d" % i, BR.Constellation(
                name, stars=30, pos=wheel_pos(i), size=F.SYM_SIZE * 1.05, face="screen", camera=CAMERA, t0=f0,
                dur=1.4, hold=1.2, out=2.0, intensity=0.7, seed=11 + i, reflect=False, color=GLOW.get(name)),
                reflect=False)

    # the youth of Zion
    scene.add("star fall", StarFall(), reflect=False)
    scene.add("people", STAGE, reflect=False)
    scene.add("lifted", Lifted(), reflect=False)

    # Compliment: both hearts, the sky answers
    mid_ab = lambda t: 0.5 * (STAGE.place(A, t, "heart") + STAGE.place(B, t, "heart")) + SKY.U * 70.0
    scene.add("compliment bloom", X.Bloom(mid_ab, T_C_ANSWER, T_C_ANSWER + 9.0, "#8C9FEA", n=70, reach=300.0, sky=SKY,
                                          music=M, seed=52, up=True), reflect=False)
    scene.add("compliment words", Word(
        expr="Compliment", pos=screen_at(0.0, 30.0), width=128.0, face="screen", camera=CAMERA, t_in=T_CLAP,
        t_read0=C_READ[0], t_read1=C_READ[1], t_out=C_READ[1] + 1.4, arrive="stars", leave="stars", bright=0.95,
        halo=0.8, sparkle=0.6, n=28000, reflect=False))

    # unity: threads of gold hand to hand; Mother's light answers
    links = [(i, "palm.R", i + 1, "palm.L") for i in range(4)]
    scene.add("threads", X.Threads(STAGE, links, LINKS_T, T_TORCH + 1.0, music=M), reflect=False)
    import p3d.master_fx as MF

    def glory_gain(t):
        g = 0.55 * X.win(t, T_MOTHER, T_GATHER, 2.5, 3.0)
        g += 0.5 * X.win(t, T_GLORY, T_OUT + 3.0, 0.6, 3.0) + 0.6 * X.win(t, T_CLIMAX - 0.1, T_CLIMAX + 3.0, 0.15, 2.5)
        g *= 1.0 - 0.8 * X.win(t, T_QUIET + 1.0, T_BUILD, 2.0, 2.0)
        # the timpani and the tuba pulse Mother's light (it answers the drums)
        return g * (0.85 + 0.3 * M.swell(t) + 0.6 * M.hit(t, "timpani")) + 0.25 * M.hit(t, "tuba") * (t > T_MOTHER)

    scene.add("mother's light", MF.Glory(GLORY_AT, n=28, length=(120.0, 380.0), width=(4.0, 12.0), color="#ffe2b0",
                                         color2="#ffb8c8", gain=glory_gain, halo=160.0, turn=0.02), reflect=False)
    # torches and beams
    torches = X.Torches(STAGE, [(w, "palm.R") for w in TORCH_WHO], TORCH_T, T_QUIET - 0.5, M)
    scene.add("torches", torches, reflect=False)
    scene.add("beams", X.Beams(torches, GLORY_AT, BEAM_T, T_OUT + 2.0, M), reflect=False)
    # glory: light falls into every heart; the climax bursts
    scene.add("rain", X.Rain(STAGE, T_RAIN[0], T_RAIN[1], M, n=320), reflect=False)
    scene.add("climax bloom", X.Bloom(GLORY_AT, T_CLIMAX, T_CLIMAX + 6.0, "#ffd9a0", n=110, reach=320.0, sky=SKY,
                                      music=M, seed=53), reflect=False)

    # Encouragement
    scene.add("encouragement stream", X.Stream(hand(B, "palm.R"), lambda t: STAGE.place(A, t, "heart"),
                                               E_READ[0] - 0.4, T_RISE + 0.5, lambda t: M.env(t, "horns", 0.3),
                                               color="#b48cff", arc=10.0, sky=SKY), reflect=False)
    scene.add("encouragement bloom", X.Bloom(lambda t: STAGE.place(A, t, "heart") + SKY.U * 75.0, T_RISE + 0.3, T_RISE + 9.0, "#b48cff",
                                             n=70, reach=300.0, sky=SKY, music=M, seed=54, up=True), reflect=False)
    scene.add("encouragement words", Word(
        expr="Encouragement", pos=screen_at(0.0, 32.0), width=150.0, face="screen", camera=CAMERA, t_in=T_E_TOUCH,
        t_read0=E_READ[0], t_read1=E_READ[1], t_out=E_READ[1] + 1.4, arrive="stars", leave="stars", bright=0.95,
        halo=0.8, sparkle=0.6, n=30000, reflect=False))

    # to the whole world
    
    scene.add("build hearts", BR.Hearts(
        "sparkle", n=14, center=on_sky(0.0, 0.0, -150.0), box=(130.0, 70.0, 20.0), size=(0.6, 1.2),
        drift=(0.3, 1.4, 0.0), t0=T_BUILD, t1=T_THEME + 6.0, fade=2.0, dof=0.0), reflect=False)
    scene.add("theme", Word(
        label="", lines=["The Words of Mother’s Love", "That Bring Peace"], pos=screen_at(0.0, 0.0), width=150.0,
        face="screen", camera=CAMERA, t_in=T_THEME, t_read0=T_THEME + 2.4, t_read1=T_HEART - 1.2, t_out=T_HEART + 0.4,
        arrive="stars", leave="stars", color="#ffe9c4", glow="#ffd9a0", bright=0.95, halo=0.9, sparkle=0.7,
        n=34000, reflect=False))

    # ---- the ending, as in the promo: the nine expressions circle the Earth, the Earth becomes the emblem's
    # globe (the ring and grid form in place, the hearts and olive branches assemble), the end card settles
    fin = BR.Finale(pos=tuple(EARTH_AT), radius=EARTH_R, camera=CAMERA, look="night", t_world=T_GATHER, spin=6.0,
                    front=-110.0, shrink=0.78, hearts=False, t_settle=T_SETTLE, t_logo=T_LOGO, bloom=False, end=False,
                    n=50000)
    fin.add_to(scene)
    swirl = MB.SymbolSwirl(tuple(EARTH_AT), EARTH_R, BR.LABELS, [BR.EXPRESSION_COLORS[n] for n in BR.LABELS],
                           T_SWIRL[0], T_SWIRL[1], CAMERA, scale=fin.scale, size=0.52, orbit=(2.6, 1.65),
                           rise=(-0.2, 0.40), turns=1.5, n=700, life=0.85, bright=0.85, glow_world=0.55)
    scene.add("swirl", swirl, reflect=False)
    # the end card (night version): the emblem with the song's title and the campaign's line beneath
    scene.add("card title", Word(
        label="", lines=["All You Stars of Zion"], font="title", pos=tuple(CARD_TITLE_AT), width=120.0, face="screen",
        camera=CAMERA, t_in=T_CARD[0], t_read0=T_CARD[1], t_read1=TOTAL + 5.0, t_out=TOTAL + 8.0, arrive="stars",
        leave="stars", color="#fff4e4", glow="#ffd9a0", bright=0.9, halo=0.6, sparkle=0.4, n=26000, reflect=False))
    scene.add("card tag", Word(
        label="", lines=["The Words of Mother\u2019s Love That Bring Peace"], pos=tuple(CARD_TAG_AT), width=132.0,
        face="screen", camera=CAMERA, t_in=T_CARD[0] + 0.5, t_read0=T_CARD[1] + 0.3, t_read1=TOTAL + 5.0,
        t_out=TOTAL + 8.0, arrive="stars", leave="stars", color="#ffe9c4", glow="#ffd9a0", bright=0.8, halo=0.5,
        sparkle=0.4, n=22000, reflect=False))
    scene.add("hearts", BR.Hearts(
        "sparkle", n=30, center=tuple(_ED + 240.0 * _dir(11.0)), box=(170.0, 45.0, 30.0), size=(0.6, 1.2),
        drift=(0.4, 1.2, 0.0), t0=T_EMBLEM - 0.6, t1=TOTAL + 1.0, fade=1.5, dof=0.0), reflect=False)

    # ---- the opening title card: the letters gather from star particles (and go back to them); a particle
    # heart in gold and pink above, a thin gold rule beneath, shooting stars in the nine colours on the beats
    a, r0, r1, z = T_TITLE
    scene.add("title heart gold", BR.HeartForm(
        on_sky(-10.0, 74.0), size=30.0, face="screen", camera=CAMERA, n=900, scatter=70.0, t0=a + 0.4, t1=a + 2.6,
        hold=r1 - (a + 2.6), release=1.6, then="up", fill=True, color=["#F2B25E", "#ffd98a", "#ffe2b0"], point=0.8, bright=0.9,
        dof=0.0), reflect=False)
    scene.add("title heart rose", BR.HeartForm(
        on_sky(10.0, 74.0), size=30.0, face="screen", camera=CAMERA, n=900, scatter=70.0, t0=a + 0.6, t1=a + 2.8,
        hold=r1 - (a + 2.8), release=1.6, then="up", fill=True, color=["#EE62A6", "#f6a0c8", "#EA5A5E"], point=0.8, bright=0.9,
        seed=12, dof=0.0), reflect=False)
    scene.add("title", Word(
        label="", lines=["All You Stars of Zion"], font="title", pos=on_sky(0.0, 24.0), width=250.0, face="screen",
        camera=CAMERA, t_in=a, t_read0=r0, t_read1=r1, t_out=z, arrive="stars", leave="stars", color="#fff4e4",
        glow="#ffd9a0", bright=0.95, halo=0.8, sparkle=0.7, n=40000, reflect=False))
    scene.add("title line", Word(
        label="", lines=["The Words of Mother\u2019s Love Healing Concert"], pos=on_sky(0.0, -12.0), width=200.0,
        face="screen", camera=CAMERA, t_in=a + 0.5, t_read0=r0 + 0.4, t_read1=r1 - 0.2, t_out=z - 0.2, arrive="stars",
        leave="stars", color="#ffe9c4", glow="#ffd9a0", bright=0.85, halo=0.7, sparkle=0.6, n=30000, reflect=False))
    scene.add("title rule", X.Rule(SKY, (0.0, -33.0), 34.0, a + 1.4, a + 2.8, r1, z, music=M), reflect=False)
    scene.add("title comets", X.ShootingStars(SKY, M, events=[(b, 0.8) for b in M.beats if 0.5 < b < z - 0.8],
                                              colors=NINE_LIGHT, region=(-230.0, 230.0, -60.0, 110.0), life=1.1),
              reflect=False)

    # ---- the signature in the bottom left corner (the emblem, the song title, the campaign's line), shown in
    # windows when the corner is free, never over the people or the expression words
    for k, (w0, w1) in enumerate(SIGNATURE):
        scene.add("signature logo %d" % k, BR.Logo(
            pos=screen_at(-206.0, -104.0), size=24.0, face="screen", camera=CAMERA, t_in=w0, t_full=w0 + 1.2,
            t_out=w1, arrive="gather", bright=0.42, white=0.42, glow=0.2, sparkle=0.1, n=14000, reflect=False),
            reflect=False)
        scene.add("signature title %d" % k, Word(
            label="", lines=["All You Stars of Zion"], font="title", pos=screen_at(-141.0, -97.0), width=78.0,
            face="screen", camera=CAMERA, t_in=w0 + 0.3, t_read0=w0 + 1.4, t_read1=w1 - 1.0, t_out=w1,
            arrive="stars", leave="stars", color="#ffffff", glow="#ffe9c4", bright=0.8, halo=0.4, sparkle=0.3,
            n=9000, reflect=False))
        scene.add("signature tag %d" % k, Word(
            label="", lines=["The Words of Mother\u2019s Love That Bring Peace"], pos=screen_at(-139.0, -111.0),
            width=86.0, face="screen", camera=CAMERA, t_in=w0 + 0.5, t_read0=w0 + 1.6, t_read1=w1 - 1.0, t_out=w1,
            arrive="stars", leave="stars", color="#ffe9c4", glow="#ffd9a0", bright=0.7, halo=0.3, sparkle=0.3,
            n=8000, reflect=False))


# the sky: the approved looks, plus a rose and gold glory and a deeper hush
LOOKS = dict(F.LOOKS)
_SPACE = dict(base="night", clouds=0.0, hills=0.0, mist=0.0, haze=0.2, sun_int=0.0)
LOOKS["glory"] = dict(_SPACE, sky_top="#0e0628", sky_mid="#2a1248", sky_hor="#5a2350", stars=0.85, milky=0.9,
                      dust=0.5, bokeh=0.45, dust_color="#ffd9a0", dust_color2="#f2b0d0")
LOOKS["unity"] = dict(_SPACE, sky_top="#06041e", sky_mid="#140c3e", sky_hor="#2a1650", stars=1.0, milky=1.0,
                      dust=0.4, bokeh=0.4, dust_color="#ffd9a0", dust_color2="#f2b0d0")
# the final: the gaze comes down to a mirror lake of coloured lights under the night (the promo's ending)
LOOKS["lake"] = dict(base="night", sky_top="#070420", sky_mid="#1a0f44", sky_hor="#4a2468", stars=1.0, milky=0.8,
                     clouds=0.0, hills=0.55, hill_height=0.7, hill_color="#07051a", mist=0.25, mist_color="#5a3a80",
                     haze=0.35, haze_color="#4a2a6a", sun_int=0.0, water="#04031a", mirror=1.0, ripple=0.25,
                     dust=0.3, bokeh=0.2, dust_color="#ffd9a0", dust_color2="#f2b0d0")
LOOKS["hush"] = dict(_SPACE, sky_top="#010110", sky_mid="#04062a", sky_hor="#0c0e3a", stars=1.0, milky=0.7,
                     dust=0.2, bokeh=0.2, dust_color="#e0d0ff", dust_color2="#c8b8ff")

CUES = [("Opening title card", 0.0, None), ("Fanfare", T_FANFARE, None), ("Stars fall, the youth form", T_FALL, None),
        ("The work", FORM[-2], None), ("Compliment", T_CLAP, None), ("Unity threads", T_UNITY, None),
        ("Mother's light", T_MOTHER, None), ("Torches", T_TORCH, None), ("Arise beams", T_ARISE, None),
        ("Glory", T_GLORY, None), ("Climax", T_CLIMAX, None), ("Let us arise", T_OUT, None),
        ("Encouragement", T_QUIET, None), ("To the whole world", T_BUILD, None), ("Theme words", T_THEME, None),
        ("Final section, down to the lake", T_FINAL, None), ("Earth and the nine expressions", T_GATHER, None),
        ("Earth becomes the emblem", T_LOGO[0], None), ("Emblem whole", T_EMBLEM, None), ("End card settled", T_CARD[1], None),
        ("Music ends, calm hold", SONG_END, TOTAL)]
CUES.sort(key=lambda c: c[1])

P3D = dict(
    camera=CAMERA,
    world=dict(looks=LOOKS,
               look=[(0.0, "dawnless"), (T_FANFARE, "cosmos", 3.0), (T_UNITY + 6.0, "unity", 5.0),
                     (T_TORCH, "cosmos", 4.0), (T_GLORY, "glory", 1.2), (T_OUT + 4.0, "cosmos", 6.0),
                     (T_QUIET, "hush", 4.0), (T_BUILD, "cosmos", 4.0), (T_WARM, "lake", 5.0)],
               # the lake's floating lights pulse on the beats and bar lines once the lake is in sight
               floats=lambda t: float(X.ss(T_FINAL + 2.0, T_DESCEND[1], t)) * (0.45 + 0.3 * M.beat(t) + 0.25 * M.downbeat(t)),
               arch=None, star_turn=lambda t: 0.3 * t, react=dict(beat=0.25, level=0.2)),
    setup=_setup,
)
