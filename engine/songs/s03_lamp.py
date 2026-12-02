"""Song 03, I Reminisce About Your Love: "The Lamp in the Window" (design approved 2026-12-02; Anthony: "approve
the designs. i need to see what it looks like.").

The idea (project-docs/concert-bible/songs/s03.md): through every night we forgot Her, Mother kept a lamp burning in
the window; remembering, every scattered memory of Her love comes home to that light like fireflies across a dark
meadow. Late night, warm lamplight. No people. The camera stands inside a quiet room and never stops moving.

Music: the selected reference recording (Drive, catalogs/songs.json s03, 355.09 s), whole and unchanged, then the
15 s calm hold. Times are seconds of the recording from the Music sync (sections, downbeats, phrase starts and key
words: numbers only, s03_rich_kit/react_s03.npz). Effects follow the music as a whole: the beat and phrasing
carry the motion, the piano, strings and voice shape the picture, sections change the scene, and the big effects
land on the real musical moments.
"""
import numpy as np

import songs.s03_original as _base

MUSIC = 355.09
TOTAL = 370.1
_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = 351.0
_base.SONG_END = MUSIC
_base.FADE = _base.Track([(0.0, 0.0), (1.0, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.WAVES = []
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d import words as PW  # noqa: E402
from p3d import world as _world  # noqa: E402
from p3d.api import Mask  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from p3d.master_brand import SymbolSwirl  # noqa: E402
from songs.s03_rich_kit import fx  # noqa: E402
from songs.s03_rich_kit import lamp as L  # noqa: E402
from songs.s03_rich_kit.react import MusicReact  # noqa: E402

TOTAL = 370.1
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = 351.0
SONG_END = MUSIC
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.45
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE

R = MusicReact(total=TOTAL)


def _ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def K(*keys):
    """A value that eases between keyframes: K((t0, v0), (t1, v1), ...)."""
    ts = np.array([k[0] for k in keys], float)
    vs = np.array([k[1] for k in keys], float)

    def f(t):
        if t <= ts[0]:
            return float(vs[0])
        if t >= ts[-1]:
            return float(vs[-1])
        i = int(np.searchsorted(ts, t)) - 1
        return float(vs[i] + (vs[i + 1] - vs[i]) * _ss(ts[i], ts[i + 1], t))
    return f


# ------------------------------------------------------------------------------------------ the music's times
T = dict(swell=15.6, verse1=24.2, bore=37.1, gather=48.7, rise1=71.6, clean=84.9, chorus1=96.8, heart1=111.6,
         everything=120.5, orch=147.8, settle1=159.8, storm=173.5, comfort=187.6, hands=197.8, prayer=220.4,
         together=224.9, feeble=228.0, chorus2=240.5, swell2=246.7, heart2=252.6, climax=314.6, emblem=320.9,
         love_end=328.4, pause=331.9, closing=333.9)
T["lit"] = R.nearest_hit(T["swell"], window=0.6)                         # the lamp is lit on the swell
T["burst1"] = R.nearest_hit(T["everything"], window=0.5)                 # the heart sparks on "my everything"
T["burst2"] = R.nearest_hit(T["swell2"], ("cymbal", "timpani"), window=0.4)
T["blaze"] = R.nearest_hit(T["emblem"], window=0.5)                      # the loudest hit
T["final"] = R.nearest_hit(T["love_end"] + 0.5, ("cymbal", "timpani", "strings"), window=0.8)
CLOCK = fx.warp_clock(T["pause"] + 0.2, T["closing"] - 0.2, rate=0.08, ease=0.6)
TCL = T["closing"]
BEAT, DOWN = R.beat, R.down

# --------------------------------------------------------------------------------------------- the camera
# inside the room, looking out through the window; one move per part of the song, and a motion that never stops
LOOK_SKY = (0.0, 3.2, -20.0)
_MOVES = [
    ((0.0, 1.55, 9.4), (0.0, 1.5, 8.4), ((0.0, 3.0, -20.0), (0.0, 2.7, -20.0)), 0.0, T["verse1"], 0.0),
    ((-0.7, 1.45, 8.0), (0.5, 1.5, 7.7), ((-0.3, 2.6, -20.0), (0.3, 2.7, -20.0)), T["verse1"], T["gather"], 4.0),
    ((0.5, 1.55, 7.7), (-0.4, 1.7, 7.1), ((0.2, 2.8, -20.0), (-0.2, 3.0, -20.0)), T["gather"], T["chorus1"], 4.0),
    ((-0.3, 1.75, 7.1), (0.3, 2.3, 6.5), ((0.0, 3.6, -20.0), (0.0, 5.2, -20.0)), T["chorus1"], T["storm"], 4.0),
    ((0.4, 1.4, 8.5), (0.1, 1.45, 8.0), ((0.1, 2.5, -20.0), (0.0, 2.6, -20.0)), T["storm"], T["hands"], 2.0),
    ((0.0, 1.45, 7.6), (0.0, 1.6, 7.2), ((-0.2, 2.4, -20.0), (0.0, 5.0, -20.0)), T["hands"], T["chorus2"], 4.0),
    ((0.0, 1.8, 7.2), (0.0, 3.2, 5.9), ((0.0, 4.0, -20.0), (0.0, 6.0, -20.0)), T["chorus2"], T["climax"], 4.0),
    ((-0.2, 2.0, 7.6), (-0.35, 1.9, 6.9), ((-0.4, 1.6, -20.0), (-0.45, 1.5, -20.0)), T["climax"], TCL, 3.0),
    ((-0.2, 1.6, 6.8), (0.0, 1.9, 7.6), ((0.0, 4.0, -20.0), (0.0, 5.6, -20.0)), TCL, TOTAL, 3.0),
]


class MusicRig(Rig):
    """The section moves plus a gentle motion that never stops: a slow drift and sway (parallax between the room,
    the meadow and the sky) and a small push toward the window as the music swells."""

    def raw(self, t, ref=None, swing=True):
        x = super().raw(t, ref, swing).copy()
        w = 2 * np.pi * t
        drift = np.array([0.22 * np.sin(w / 41.0) + 0.06 * np.sin(w / 17.0 + 0.7),
                          0.08 * np.sin(w / 29.0 + 1.0), 0.15 * np.sin(w / 53.0 + 2.0)])
        x[0:3] = x[0:3] + drift + np.array([0.0, 0.08 * R.slow(t), -0.35 * R.slow(t)])
        x[3:6] = x[3:6] + 2.0 * drift
        return x


def _rig(cls=Rig, focus=None, aperture=0.0):
    moves = []
    for p0, p1, look, t0, t1, bl in _MOVES:
        kw = dict(look=look, fov=50.0, aperture=aperture, blend=bl, ease="smooth")
        if focus is not None:
            kw["focus"] = focus
        moves.append(dolly(p0, p1, t0, t1, **kw))
    return cls(moves, blend=3.0)


_LAYOUT = _rig()


def place(t, x, y, depth):
    return np.asarray(PW.place(_LAYOUT, t, x, y, depth), np.float64)


# ---------------------------------------------------------------------------------------- the lamp and room
LIT = K((0.0, 0.0), (T["lit"] - 0.05, 0.0), (T["lit"] + 1.4, 1.0))
# the lamp's light: steady, breathing a little with the beat, brighter with the voice and the loudness; it
# blazes on the climax and goes out of the window as the flame rises at the end
LAMP_K = lambda t: LIT(t) * (0.75 + 0.25 * R.slow(t) + 0.08 * BEAT(t)  # noqa: E731
                             + 1.2 * float(_ss(T["climax"], T["blaze"], t) * (1 - _ss(T["final"], T["final"] + 3, t)))) \
    * (1 - 0.75 * float(_ss(TCL + 0.5, TCL + 3.5, t)))
WIND = K((T["storm"] - 0.5, 0.0), (T["storm"] + 0.6, 1.0), (T["comfort"], 1.0), (T["comfort"] + 4.0, 0.0))


def wind_now(t):
    """The storm's wind with its gusts on the strings and snare (cohesive: one wind, not one effect per sound)."""
    w = WIND(t)
    return w * (0.6 + 0.4 * max(R.env("strings", t), R.hit("snare", t)))


FLAME_RISE = K((TCL + 0.2, 0.0), (TCL + 3.8, 1.0))
FX_LAMP = L.Lamp(lit=lambda t: LIT(t) * (1 - float(_ss(TCL + 0.3, TCL + 1.5, t))),
                 height=lambda t: 0.25 * BEAT(t) + 0.45 * R.env("choir", t) + 1.8 * float(_ss(T["prayer"], T["together"], t)
                                                                            * (1 - _ss(T["chorus2"] - 2, T["chorus2"], t))),
                 bend=lambda t: -0.9 * wind_now(t),
                 glow=lambda t: 0.6 * R.env("choir", t) + 2.0 * float(_ss(T["climax"], T["blaze"], t)
                                                                     * (1 - _ss(T["final"], T["final"] + 2.5, t))))
FX_LIGHT = L.LampLight(LAMP_K)
FX_CURTAIN = L.Curtain(wind=wind_now, lamp_k=LAMP_K)
WALL, SILL, JAMB = L.Solid(L.wall_points(), LAMP_K), L.Solid(L.sill_points(), LAMP_K), L.Solid(L.jamb_points(), LAMP_K)


# --------------------------------------------------------------------------------------------- the meadow
def wave_radius(t):
    """The cleansing wave: a ring of light rolling out across the meadow from the window."""
    if not (T["clean"] - 0.1 < t < T["clean"] + 9.0):
        return -1.0
    return 3.0 + 70.0 * float(_ss(T["clean"], T["clean"] + 8.5, t))


FX_GRASS = L.Grass(lamp_k=LAMP_K, wind=lambda t: 0.8 * wind_now(t), wave=wave_radius)

# the fireflies: they wake one by one on the piano's notes as the memories gather; the heart in each chorus;
# all of them into the lamp at the climax
_piano = R.hits("piano", T["gather"], T["rise1"] + 6.0, 0.25)
_wake_t = np.concatenate([[0.0], _piano[:, 0]])


def awake(t):
    if t < T["swell"]:
        return 0.05 + 0.05 * float(_ss(8.0, 13.0, t))
    if t < T["gather"]:
        return 0.12
    n = int(np.searchsorted(_wake_t, t))                   # notes heard since the gathering began
    return min(0.12 + 0.88 * n / max(len(_wake_t) - 1, 1), 1.0)


HEART_C = np.array([0.0, 6.2, -16.0])
_hp = BR.heart_points(2000)
_hp = _hp - _hp.mean(axis=0)
_hp = _hp / np.ptp(_hp[:, 1])


def heart_target(size, beat=True):
    def target(i, t):
        q = _hp[(i * 7919) % len(_hp)]
        s = size * (1.0 + (0.05 * BEAT(t) + 0.03 * DOWN(t) if beat else 0.0))
        return HEART_C[None, :] + np.column_stack([q[:, 0] * s, q[:, 1] * s, np.zeros(len(q))])
    return target


def lamp_target(i, t):
    rng = np.random.default_rng(5)
    off = rng.normal(0, 1, (len(i), 3)) * 0.06
    return L.FLAME[None, :] + off + np.array([0.0, 0.08, 0.0])


GATHER = [
    dict(t0=T["chorus1"] + 1.0, t1=T["heart1"], release=T["burst1"], target=heart_target(6.0), then="burst",
         center=HEART_C, back=2.6),
    dict(t0=T["heart2"] - 8.0, t1=T["heart2"] + 1.0, release=T["heart2"] + 18.0, target=heart_target(8.5),
         then="home", back=7.0),
    dict(t0=T["climax"], t1=T["blaze"], release=T["final"], target=lamp_target, then="burst", spread=0.25, absorb=True,
         center=L.FLAME, back=3.0),
]
NINE_MIX = lambda i, t: float(_ss(T["heart2"] - 2, T["heart2"] + 2, t) * (1 - _ss(T["heart2"] + 16, T["heart2"] + 22, t))) \
    * ((i % 3) == 0) + float(_ss(T["final"], T["final"] + 0.4, t))   # noqa: E731
FX_FIREFLIES = L.Fireflies(n=1100, streams=14, awake=awake,
                           bright=lambda t: (0.7 + 0.3 * R.slow(t) + 0.25 * BEAT(t))
                           * (1 - 0.9 * float(_ss(TCL + 2.0, TCL + 6.0, t))),
                           gold=K((T["clean"], 0.0), (T["clean"] + 8.0, 1.0)), gather=GATHER,
                           scatter=lambda t: 1.2 * WIND(t), clock=CLOCK, nine=NINE_MIX)
FX_WIND = fx.Rain(np.array([0.0, 2.5, -10.0]), (40.0, 6.0, 26.0), n=900, speed=11.0, length=1.2, horizontal=True,
                  amount=WIND, gust=lambda t: R.hit("snare", t), color="#b9aeb8", bright=0.35, clock=CLOCK, seed=29)
# chorus sparkle: the heart sparks once in all nine colours on "my everything", and the final burst
FX_SPARK = fx.Bursts([(T["burst1"], 1.0), (T["final"], 1.0)],
                     lambda i, ht: HEART_C if i == 0 else L.FLAME + np.array([0.0, 0.3, 0.0]),
                     n=500, speed=10.0, life=3.0, colors=PW.NINE + ["#ffe6a0"], gravity=0.3, size=0.07, seed=53)
FX_PULSE = fx.Rings([(T["lit"], 0.6), (T["blaze"], 1.0), (T["burst2"], 0.8)], L.FLAME + np.array([0.0, 0.15, 0.0]),
                    radius=(0.2, 3.5), life=2.0, n=200, color="#ffd58a", size=0.03)
# the timpani's heartbeat: a soft ring of warm light that pulses out from the lamp across the sill (gentle)
_th = R.hits("timpani", smin=0.5)
FX_HEARTBEAT = fx.Rings(np.column_stack([_th[:, 0], 0.35 * _th[:, 1]]), L.FLAME + np.array([0.0, 0.1, 0.0]),
                        radius=(0.15, 1.6), life=1.2, n=120, color="#ffb45a", size=0.02,
                        gain=lambda t: LIT(t) * (0.3 + 0.7 * R.slow(t)))
# Her warm hands: the Consideration symbol drawn in light round the flame, cupping it
FX_HANDS = fx.Drawing("Consideration", lambda t: L.FLAME + np.array([0.0, 0.08, 0.05]), 0.75, T["hands"] - 0.2,
                      T["prayer"] + 1.0, draw=3.0, fade=2.5, level=lambda t: 0.6 * R.env("choir", t) + 0.3 * BEAT(t))
# Her prayer: a thin column of light from the flame into the sky
FX_SHAFT = fx.Shaft(L.FLAME + np.array([0.0, 0.2, -0.05]), height=26.0, radius=0.35,
                    amount=lambda t: float(_ss(T["prayer"], T["together"], t) * (1 - _ss(T["chorus2"], T["chorus2"] + 6, t)))
                    * (0.8 + 0.3 * R.env("choir", t)), color="#d8c4ff", clock=CLOCK)
# the night air: a few motes near the lens (parallax) and the stars beyond
FX_MOTES = fx.Field(np.array([0.0, 1.8, 6.0]), (5.0, 2.6, 2.0), 90, ("#ffd58a", "#ffb45a"), size=(0.008, 0.02),
                    drift=(0.03, 0.02, 0.0), sway=0.15, level=lambda t: 0.3 + 0.7 * LIT(t), clock=CLOCK, seed=41,
                    alpha=0.5, twinkle=0.4)

# ------------------------------------------------------------------------------------------------ the words
WORD_DEPTH = 15.0
WY = 0.74


def _word(expr, t_in, r0, r1, t_out, **kw):
    tm = 0.5 * (r0 + r1)
    return dict(expr=expr, pos=tuple(place(tm, 0.5, WY, WORD_DEPTH)), em=PW.em_for(_LAYOUT, tm, WORD_DEPTH, 86.0),
                t_in=t_in, t_read0=r0, t_read1=r1, t_out=t_out, pill=True, **kw)


WORDS = PW.Words([
    _word("Gratitude", T["bore"] - 0.6, T["bore"] + 0.6, T["bore"] + 9.6, T["bore"] + 11.2, arrive="stars",
          leave="rise"),
    _word("Consideration", T["hands"] + 1.2, T["hands"] + 2.6, T["hands"] + 12.0, T["hands"] + 13.6, arrive="palm",
          leave="petals"),
    _word("Encouragement", T["together"] - 1.0, T["together"] + 0.4, T["together"] + 10.5, T["together"] + 12.5,
          arrive="shaft", leave="rise"),
], face="camera", camera=_LAYOUT)

CAMERA = _rig(MusicRig, focus=lambda t: WORDS.focus_point(t, lambda _t: L.FLAME + np.array([0.0, 2.0, -12.0])),
              aperture=0.05)

# ------------------------------------------------------------------------------------------------ the ending
# the flame lifts off the wick, rises out through the window and grows into a sphere of warm light: it becomes
# the Earth, the nine expression lights circle it, it turns into the emblem, the end card settles (the shared
# bookend; s03_rich_kit/cards.py until Song 1's engine/concert_bookends.py arrives)
EARTH_AT = np.array([0.0, 5.6, -14.0])
EARTH_R = 2.6
FINALE = BR.Finale(pos=tuple(EARTH_AT), radius=EARTH_R, camera=CAMERA, look="night", t_world=TCL + 3.2, spin=6.0,
                   front=-110.0, hearts=False, t_settle=(TCL + 8.4, TCL + 10.0), t_logo=(TCL + 9.6, TCL + 11.9),
                   shrink=0.72, bloom=False, end=dict(t=(TCL + 12.1, TCL + 13.9), ride=(0.5, 0.66, 20.0), frac=0.28),
                   logo=dict(reflect=False), n=40000)
SWIRL = SymbolSwirl(EARTH_AT, EARTH_R, BR.LABELS, [BR.EXPRESSION_COLORS[n] for n in BR.LABELS], TCL + 3.6,
                    TCL + 9.5, CAMERA, scale=FINALE.scale, size=0.5, orbit=(2.4, 1.7), rise=(-0.3, 0.4), turns=0.9,
                    n=700, life=1.4, bright=0.9, glow_world=0.7)
FX_RISE = fx.Glow(lambda t: L.FLAME + (EARTH_AT - L.FLAME) * FLAME_RISE(t), size=0.6, color="#ffcf8a",
                  level=lambda t: float(_ss(TCL + 0.2, TCL + 1.0, t) * (1 - _ss(TCL + 3.4, TCL + 4.6, t))) * (1.0 + 3.0 * FLAME_RISE(t)))

# the title card's particle heart and shooting stars in the nine colours (on the intro's measured hits)
_intro = np.vstack([R.hits(f, 0.6, T["verse1"] - 1.0, 0.4) for f in ("harp", "violins", "piano", "cymbal", "timpani")])
_intro = _intro[np.argsort(-_intro[:, 1])]
_pick = []
for ht, st in _intro:
    if all(abs(ht - q) > 1.6 for q, _ in _pick) and ht < 12.0:
        _pick.append((ht, st))
_pick = sorted(_pick)[:8]
FX_SHOOT = fx.ShootingStars(_pick, lambda i: place(5.0, 0.2 if i % 2 == 0 else 0.8, 0.86 - 0.03 * (i % 3), 40.0),
                            span=(20.0, -5.0, 0.0), life=1.4)
FX_TITLE_HEART = BR.HeartForm(tuple(place(5.0, 0.5, 0.80, 24.0)), size=2.4, face="camera", camera=CAMERA, n=900,
                              scatter=7.0, t0=0.4, t1=3.2, hold=8.2, release=2.2, then="up", fill=True,
                              color=["#F1C665", "#E25F70", "#F2B25E", "#EE62A6"], point=0.07)


def _setup(scene):
    import os
    skip = set(filter(None, os.environ.get("S03_SKIP", "").split(",")))    # review aid: leave pieces out
    _add = scene.add
    scene.add = lambda name, *a, **kw: None if name.split(" ")[0] in skip else _add(name, *a, **kw)
    WORDS.add_to(scene)
    dark = dict(reflect=False, fog=False, lod=False)
    scene.add("wall", WALL, mask=Mask("dark", grow=0.08, soft=2.0), **dark)
    scene.add("sill", SILL, mask=Mask("dark", grow=0.06, soft=2.0), **dark)
    scene.add("jamb", JAMB, mask=Mask("dark", grow=0.06, soft=2.0), **dark)
    scene.add("curtain", FX_CURTAIN, mask=Mask("dark", grow=0.05, soft=2.0, source=L.CurtainShape(wind_now)), **dark)
    for name, s in [("lamp", FX_LAMP), ("lamplight", FX_LIGHT), ("grass", FX_GRASS), ("fireflies", FX_FIREFLIES),
                    ("wind", FX_WIND), ("spark", FX_SPARK), ("pulse", FX_PULSE), ("heartbeat", FX_HEARTBEAT),
                    ("hands", FX_HANDS), ("shaft", FX_SHAFT), ("motes", FX_MOTES), ("rise", FX_RISE),
                    ("shooting", FX_SHOOT), ("titleheart", FX_TITLE_HEART), ("swirl", SWIRL)]:
        scene.add(name, PW.KeepClear(s, WORDS) if name in ("fireflies", "motes") else s, reflect=False)
    FINALE.add_to(scene)
    import titles                                   # the shared cards (title, corner logo, end card)
    from songs.s03_rich_kit import cards
    cards.SONG_TITLE = "I Reminisce About Your Love"
    titles.Titles = cards.Cards
    WORDS.check(CAMERA, need_all=False, calm=0.3)


# ------------------------------------------------------------------------------------------------- the world
_NIGHT = dict(base="night", sky_top="#04061a", sky_mid="#121236", sky_hor="#3a2340", sun_int=0.0, sun_glow=0.0,
              stars=0.9, milky=0.35, clouds=0.12, cloud_speed=0.5, hills=1.0, hill_height=0.8, hill_color="#07060e",
              haze=0.35, haze_color="#1c1530", mist=0.35, mist_height=1.2, mist_color="#241a34", water="#05050a",
              mirror=0.0, mirror_min=0.0, ripple=0.0, rays=0.0, dust=0.15, dust_color="#ffd58a",
              dust_color2="#ffb45a", bokeh=0.25, lanterns=0.0, floats=0.0)
LOOKS = dict(
    night=_NIGHT,
    warm=dict(_NIGHT, sky_hor="#4a2a3e", haze_color="#2a1a2c", mist_color="#33203a", dust=0.3),
    golden=dict(_NIGHT, sky_mid="#1a1636", sky_hor="#5a3040", haze=0.45, haze_color="#3a2230", mist=0.45,
                mist_color="#45283a", dust=0.4, stars=0.8),
    storm=dict(_NIGHT, sky_top="#020308", sky_mid="#0a0c1c", sky_hor="#1e1a2c", stars=0.15, milky=0.0, clouds=0.85,
               cloud_speed=2.4, haze=0.5, haze_color="#14121e", mist=0.55, mist_color="#1a1826"),
    violet=dict(_NIGHT, sky_mid="#18123a", sky_hor="#3e2852", haze_color="#241a3a", stars=1.0, clouds=0.05),
    glow=dict(_NIGHT, sky_mid="#1c1638", sky_hor="#5e3244", haze=0.45, haze_color="#3a2232", mist=0.5,
              mist_color="#4a2a3a", stars=0.75, dust=0.45),
)
LOOK = [(0.0, "night"), (T["lit"], "warm", 4.0), (T["clean"] + 4.0, "golden", 8.0), (T["chorus1"], "glow", 4.0),
        (T["settle1"], "warm", 8.0), (T["storm"], "storm", 1.0), (T["comfort"] + 2.0, "warm", 6.0),
        (T["prayer"], "violet", 5.0), (T["chorus2"], "glow", 3.0), (T["pause"], "warm", 1.5), (TCL + 2.0, "night", 5.0)]


def _react_world(s, t):
    """The night air follows the music as a whole: the dust glows a little on the beat and with the loudness."""
    s = dict(s)
    s["dust"] *= 0.8 + 0.3 * R.slow(t) + 0.3 * BEAT(t)
    s["exposure"] *= 0.98 + 0.03 * BEAT(t) * LIT(t)
    if T["pause"] + 0.2 < t < T["closing"]:
        s["exposure"] *= 1.0 - 0.12 * float(_ss(T["pause"], T["pause"] + 0.6, t))
    s["_beat"] = 0.0
    return s


_WORLD_CFG = WORDS.world(dict(look=LOOK, looks=LOOKS, arch=None))
_orig_state, _orig_init = _world.World.state, _world.World.__init__


def _state(self, t):
    s = _orig_state(self, t)
    return _react_world(s, t) if getattr(self, "_s03", False) else s


def _init(self, cfg=None):
    _orig_init(self, cfg)
    self._s03 = isinstance(cfg, dict) and cfg.get("look") is LOOK


_world.World.state, _world.World.__init__ = _state, _init

# the cards: the title, the bottom left corner logo now and then (away from the lamp and the words), the end card
_SIG = [(52.0, 62.0), (128.0, 139.0), (160.0, 171.0), (212.0, 219.0), (258.0, 268.0), (290.0, 302.0)]
TITLES = dict(
    opening=dict(t_end=12.0, y=0.40, palette="night", dissolve=2.2, build=0.0, build_from=0.3, build_to=3.2),
    signature=dict(windows=[w for a, b in _SIG for w in ((a, b, "bl", "night:logo"),
                                                          (a + 1.0, b - 1.0, "bl", "night:text", 1.5, 1.5))],
                   protect=dict(keep=0.6, blur=30.0, gain=10.0)),
    end_card=dict(t_in=TCL + 13.5, y=0.57, fade=1.8, reveal="sweep"),
)

P3D = dict(
    camera=CAMERA,
    world=_WORLD_CFG,
    setup=_setup,
    bursts=[dict(t=T["burst1"], strength=0.12, rise=0.017, fall=1.0, color="#ffe0c8"),
            dict(t=T["blaze"], strength=0.18, rise=0.017, fall=1.4, color="#ffd9a8"),
            dict(t=T["final"], strength=0.15, rise=0.017, fall=1.2, color="#fff0d8")],
)

CUES = [("Title", 0.0, None), ("Intro: the lamp is lit", 12.0, None), ("Verse 1: Gratitude", T["verse1"], None),
        ("Memories gather", T["gather"], None), ("The welcome and the cleansing", T["rise1"], None),
        ("Chorus 1: the heart of memories", T["chorus1"], None), ("Verse 2: the storm", T["storm"], None),
        ("Her warm hands: Consideration", T["hands"], None), ("Her prayer: Encouragement", T["prayer"], None),
        ("Chorus 2", T["chorus2"], None), ("Climax: every memory into the lamp", T["climax"], None),
        ("Grand pause", T["pause"], None), ("Ending: the lamp becomes the world", TCL, None),
        ("Calm hold", MUSIC, None)]
