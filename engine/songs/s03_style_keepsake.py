"""Song 03, I Reminisce About Your Love: 15 second style test, "Keepsakes" (December 2, 2026).

Anthony (2026-12-01): songs 1 to 9 lean fully into the Words of Mother's Love and Peace campaign, calmer than
Song 11, each in its own diverse style, coloured like the campaign; the original videos are a reference for tone
only, not a look to copy. Song 03 is about remembering: its style is warm memory and soft focus. Keepsake
photographs made of light (a cream frame round a warm sepia-rose glow, like an old instant photo held to a
window) drift slowly through a soft-focus haze. Each keepsake holds one remembered act of Mother's care, drawn
as that practice's campaign symbol in its exact colour. One of them, Her prayer, drifts forward into focus and
dissolves into the words of Encouragement; small violet hearts rise off them; later the memories' light
gathers into one heart in the emblem's rose and gold. No lake, no stars, no mountains.

Music: the selected reference recording (Drive, catalogs/songs.json s03), chorus 1 "engraved deep in my heart",
reference 1:53.4 to 2:08.4 (113.4 to 128.4 s), cut by the Style test workflow; never in the repository.
Clip landmarks (measured loudness, 0.1 s steps): first swell 4.4, second phrase 6.8, breath 9.0 to 9.4,
third swell 10.2, last lift 13.2.

   0.0 to  3.0  Warm haze, keepsakes drifting at several depths (most out of focus); the song title, then it
                rests small in the top left corner.
   0.0 to  3.6  The prayer keepsake (praying hands in Encouragement violet) drifts forward into focus.
   2.8 to  4.4  It dissolves: its frame and drawing become the words of ENCOURAGEMENT, whole on the first swell.
   4.4 to  9.0  Read (4.6 s); violet hearts drift up from the letters.
   9.0 to 11.0  On the breath the words rise away as light (the prayer goes up).
  10.0 to 14.0  On the third swell the warm light gathers into one heart (emblem rose, gold, orange), holds,
                drifts up. Gentle fade out 14.4 to 15.0.

Colours: the campaign's exact paint values: the practices' colours (p3d.words.COLORS) for the drawings and the
word, the emblem's gold #F1C665, orange #EF9038 and rose #E25F70 (p3d.brand LOGO_COLORS "brand") for the
keepsakes' glow and the heart. The sepia haze is the air between them.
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

TOTAL = 15.0
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = 14.9
SONG_END = 15.0
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.45     # a lighter shadow behind the title on the warm haze
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE

ENC = PW.COLORS["Encouragement"]          # #9E6AF6
GOLD, ORANGE, ROSE = BR.LOGO_COLORS["gold"], BR.LOGO_COLORS["orange"], BR.LOGO_COLORS["rose"]
CREAM = "#fbecd6"

SWELL1, PHRASE2, BREATH, SWELL3, LIFT = 4.4, 6.8, 9.0, 10.2, 13.2


def _ss(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


# ------------------------------------------------------------------------------------------- the camera
# looking gently up into the warm air (the ground is far below the picture); a slow drift, nothing more
_P0, _P1 = (0.0, 2.0, 20.0), (0.4, 2.2, 18.6)
_LOOK = ((0.0, 7.6, 0.0), (0.2, 7.7, 0.0))
_LAYOUT = Rig([dolly(_P0, _P1, 0.0, TOTAL, look=_LOOK, aperture=0.0, fov=42.0)], blend=0.0)


def place(t, x, y, depth):
    return np.asarray(PW.place(_LAYOUT, t, x, y, depth), np.float64)


# ------------------------------------------------------------------------------------------ a keepsake
class Keepsake:
    """An instant photograph made of light: a cream frame (deeper at the bottom), a warm glow inside it from
    the emblem's gold at the top to its rose at the bottom, and one act of care drawn in its practice's
    colour. It faces the camera, drifts along `path(t)` and tilts gently. Its first batch (frame and drawing)
    is what a word made from it takes its particles from."""

    wants_camera = True

    def __init__(self, symbol, path, width, t_in=-1.0, t_out=99.0, fade=1.2, roll=0.0, spin=0.0, bright=1.0,
                 dissolve=None, n=(2600, 800, 3200), seed=0):
        self.path, self.W, self.t_in, self.t_out, self.fade = path, float(width), t_in, t_out, fade
        self.roll, self.spin, self.bright, self.dissolve = roll, spin, bright, dissolve
        rng = np.random.default_rng(seed)
        W, H = 1.0, 1.22                      # in widths
        side, top, bottom = 0.07, 0.07, 0.24
        nb, ns, nf = n
        # the frame: points spread evenly over the paper band
        pts = []
        while sum(len(p) for p in pts) < nb:
            q = rng.random((nb, 2)) * [W, H] - [W / 2, H / 2]
            inside = (np.abs(q[:, 0]) < W / 2 - side) & (q[:, 1] < H / 2 - top) & (q[:, 1] > -H / 2 + bottom)
            pts.append(q[~inside])
        self.frame = np.concatenate(pts)[:nb]
        # the drawing: the practice's symbol inside the picture area
        sp = BR.symbol_points(symbol, ns, seed=seed + 3)
        xy = sp["xy"] - sp["xy"].mean(axis=0)
        ph_w, ph_h = W - 2 * side, H - top - bottom
        k = 0.78 * min(ph_w / max(np.ptp(xy[:, 0]), 1e-6), ph_h / max(np.ptp(xy[:, 1]), 1e-6))
        cy = (H / 2 - top + (-H / 2 + bottom)) / 2
        self.draw = xy * k + [0.0, cy]
        # the glow inside the picture
        g = rng.random((nf, 2)) * [ph_w, ph_h] - [ph_w / 2, ph_h / 2] + [0.0, cy]
        self.fill = g
        v = np.clip((g[:, 1] - (cy - ph_h / 2)) / ph_h, 0, 1)[:, None]
        # mostly the emblem's rose, warming through its orange to a little gold at the top
        lo, hi = np.clip(v / 0.6, 0, 1), np.clip((v - 0.6) / 0.4, 0, 1)
        self.fill_col = (BR.lin(ROSE) * (1 - lo) + BR.lin(ORANGE) * lo) * (1 - hi) + BR.lin(GOLD) * hi
        self.draw_col = BR.lin(PW.COLORS[symbol] if symbol in PW.COLORS else GOLD)
        self.tw = rng.random(len(self.frame) + len(self.draw)) * 6.28

    def _alpha(self, t):
        a = float(_ss(self.t_in, self.t_in + self.fade, t) * (1.0 - _ss(self.t_out - self.fade, self.t_out, t)))
        if self.dissolve is not None:
            a *= float(1.0 - _ss(self.dissolve[0], self.dissolve[1], t))
        return a

    def _world(self, t, cam, uv):
        r, u, _f = cam.basis()
        ang = np.radians(self.roll + self.spin * t)
        rr, uu = r * np.cos(ang) + u * np.sin(ang), -r * np.sin(ang) + u * np.cos(ang)
        c = np.asarray(self.path(t), np.float64)
        return (c[None, :] + self.W * (uv[:, :1] * rr[None, :] + uv[:, 1:2] * uu[None, :])).astype(np.float32)

    def sample(self, t, cam=None):
        if cam is None:
            cam = PW._cam_at(_LAYOUT, t)
        a = self._alpha(t)
        if t > self.t_out or t < self.t_in:
            return None
        b = self.bright
        fr, dr = self._world(t, cam, self.frame), self._world(t, cam, self.draw)
        nb = len(fr)
        tw = 0.8 + 0.2 * np.sin(t * 1.1 + self.tw)
        pos = np.concatenate([fr, dr])
        col = np.concatenate([np.tile(BR.lin(CREAM) * 0.55 * b, (nb, 1)), np.tile(self.draw_col * 1.9 * b, (len(dr), 1))])
        size = np.concatenate([np.full(nb, 0.012 * self.W), np.full(len(dr), 0.016 * self.W)]).astype(np.float32)
        first = dict(pos=pos, size=size, color=col, alpha=(a * tw).astype(np.float32), kind="soft")
        glow = dict(pos=self._world(t, cam, self.fill), size=0.06 * self.W, color=self.fill_col * 0.17 * b,
                    alpha=np.full(len(self.fill), 0.55 * a, np.float32), kind="soft")
        return [first, glow]


# the keepsakes: (symbol, start screen place, end screen place, depth from the camera, width, roll, seed)
# Mother's care remembered: Her greeting, Her thanks, Her hand, Her embrace, Her apology, Her prayer (the hero)
_SPEC = [
    ("Consideration", (0.16, 0.66), (0.10, 0.74), 9.0, 1.7, -8.0, 1),
    ("Greeting", (0.83, 0.70), (0.88, 0.78), 10.5, 1.6, 7.0, 2),
    ("Gratitude", (0.30, 0.86), (0.36, 0.93), 26.0, 2.6, 4.0, 3),
    ("Inclusiveness", (0.82, 0.20), (0.88, 0.25), 24.0, 2.6, -5.0, 4),
    ("Apology", (0.13, 0.22), (0.08, 0.27), 30.0, 3.0, 6.0, 5),
    ("Compliment", (0.60, 0.90), (0.66, 0.96), 34.0, 3.2, -4.0, 6),
]


def _drift(a, b, depth):
    pa, pb = place(0.0, a[0], a[1], depth), place(TOTAL, b[0], b[1], depth)
    return lambda t: pa + (pb - pa) * (t / TOTAL)


CARDS = [Keepsake(s, _drift(a, b, d), w, roll=r, spin=0.25 * (1 if i % 2 else -1), seed=sd,
                  bright=0.75 if d > 20 else 0.9, n=(1500, 500, 1600))
         for i, (s, a, b, d, w, r, sd) in enumerate(_SPEC)]

# the prayer keepsake: from far behind and to the right, forward into focus at the middle, then dissolving
WORD_AT = place(6.6, 0.5, 0.50, 13.0)
WORD_EM = PW.em_for(_LAYOUT, 6.6, 13.0, 84.0)
_H0, _H1 = place(0.0, 0.64, 0.60, 30.0), place(3.0, 0.5, 0.53, 13.6)


def _hero_path(t):
    k = float(_ss(0.0, 3.2, t))
    return _H0 + (_H1 - _H0) * k


HERO = Keepsake("Encouragement", _hero_path, 2.3, roll=-6.0, spin=1.6, dissolve=(3.0, 4.3), seed=11)

WORDS = PW.Words([
    dict(expr="Encouragement", pos=tuple(WORD_AT), em=WORD_EM, t_in=2.8, t_read0=SWELL1, t_read1=BREATH,
         t_out=11.0, arrive="morph", source=HERO, leave="rise", pill=True),
], face="camera", camera=_LAYOUT)

CAMERA = Rig([dolly(_P0, _P1, 0.0, TOTAL, look=_LOOK, fov=42.0, aperture=0.10,
                    focus=lambda t: WORDS.focus_point(t, _hero_path))],
             blend=0.0, handheld=0.05)

HEART_AT = tuple(place(12.0, 0.5, 0.52, 14.0))

PIECES = [
    ("hero keepsake", HERO),
    ("word hearts", BR.HeartDrift(WORDS["Encouragement"], 5.0, 8.6, color=ENC, rate=5.0, life=3.0, rise=0.5,
                                  spread=0.9, size=(0.09, 0.18), style="sparkle")),
    ("memory heart", BR.HeartForm(HEART_AT, size=3.0, face="camera", camera=CAMERA, n=220, scatter=7.0,
                                  t0=SWELL3 - 0.3, t1=12.4, hold=1.6, release=1.3, then="up",
                                  color=[ROSE, GOLD, ORANGE, ROSE], point=0.08)),
    ("soft hearts", BR.Hearts("bokeh", n=7, center=tuple(place(7.0, 0.5, 0.45, 5.0)), box=(5.0, 3.0, 1.5),
                              size=(0.16, 0.30), colors=[ROSE, GOLD], t0=0.0, t1=TOTAL, fade=1.5)),
] + [("keepsake %d" % i, PW.KeepClear(c, WORDS)) for i, c in enumerate(CARDS)]


def _setup(scene):
    WORDS.add_to(scene)
    for name, s in PIECES:
        scene.add(name, s, reflect=False)
    WORDS.check(CAMERA, need_all=False, calm=0.335)


LOOKS = dict(keepsake=dict(
    base="dusk", sky_top="#170c10", sky_mid="#4a2b2e", sky_hor="#b97c66", sun_color="#ffcf9c", sun_int=0.40,
    sun_el=9.0, sun_az=200.0, sun_size=4.0, sun_disc=0.0, sun_glow=1.2, stars=0.0, milky=0.0, clouds=0.30,
    cloud_speed=0.4, hills=0.0, haze=0.85, haze_color="#9c6656", mist=0.9, mist_height=6.0, mist_color="#a06a5c",
    water="#3a2220", mirror=0.15, mirror_min=0.1, ripple=0.3, rays=0.22, dust=0.7, dust_color=GOLD,
    dust_color2="#f3a49a", bokeh=0.9, floats=0.0, lanterns=0.0,
))

P3D = dict(
    camera=CAMERA,
    world=WORDS.world(dict(look="keepsake", looks=LOOKS, arch=None, react=dict(beat=0.15, level=0.2))),
    setup=_setup,
)
