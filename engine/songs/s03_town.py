"""Song 03, I Reminisce About Your Love: "Where Her Love Reaches" (campaign design, approved 2026-12-02;
project-docs/concert-bible/songs/s03.md).

Late at night one home remembers a mother's love, and the love does not stay inside: kind words float from window
to window in many languages, carnations open in the window boxes, and the warm light spreads down the street, over
the town and out to the world ("Where a mother's love reaches, peace settles"). No people. The expressions:
Apology, Inclusiveness, Gratitude, Consideration, where the song calls for them.

Music: the selected reference recording (Drive, catalogs/songs.json s03, 355.09 s), whole and unchanged, then the
15 s calm hold. Times are seconds of the recording from the Music sync (numbers only, s03_rich_kit/react_s03.npz).
Effects follow the music as a whole: windows light and words travel with the phrases and downbeats, the strings
and voice set the warmth, loudness brings more petals and light, the big moments land on measured hits.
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
_base.CREDIT.update(t_in=1e9, t_full=1e9 + 1.0, t_move=1e9 + 2.0, t_rest=1e9 + 3.0)   # the shared bookends carry it
from songs.s03_original import *  # noqa: E402,F401,F403

from p3d import brand as BR  # noqa: E402
from p3d import words as PW  # noqa: E402
from p3d import world as _world  # noqa: E402
from p3d.api import Mask  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from songs.s03_rich_kit import fx  # noqa: E402
from songs.s03_rich_kit import town as TW  # noqa: E402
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
BEAT, DOWN = R.beat_soft, R.down_soft          # pulses with a two-to-three-frame rise: nothing snaps


def _ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


T = dict(swell=15.6, verse1=24.2, bore=37.1, gather=48.7, rise1=71.6, embrace=78.9, clean=84.9, chorus1=96.8,
         everything=120.5, orch=147.8, settle1=159.8, storm=173.5, comfort=187.6, hands=197.8, prayer=220.4,
         chorus2=240.5, swell2=246.7, climax=314.6, emblem=320.9, love_end=328.4, pause=331.9, closing=333.9)
T["first"] = R.nearest_hit(T["swell"], window=0.6)                # the first window lights on the swell
T["burst1"] = R.nearest_hit(T["everything"], window=0.5)
T["burst2"] = R.nearest_hit(T["swell2"], ("cymbal", "timpani"), window=0.4)
T["blaze"] = R.nearest_hit(T["emblem"], window=0.5)
T["final"] = R.nearest_hit(T["love_end"] + 0.5, ("cymbal", "timpani", "strings"), window=0.8)
TCL = T["closing"]
CLOCK = fx.warp_clock(T["pause"] + 0.2, TCL - 0.2, rate=0.08, ease=0.6)
DOWNS = R.downbeats


def downbeats(t0, t1):
    return [float(x) for x in DOWNS[(DOWNS >= t0) & (DOWNS < t1)]]


# ---------------------------------------------------------------------------------------------- the street
HOUSES = TW.make_street()
_near = [i for i, h in enumerate(HOUSES) if h.z > -12]
H0 = min(_near, key=lambda i: abs(HOUSES[i].x + 3.0))                       # the home that remembers
_d = np.array([np.hypot(h.x - HOUSES[H0].x, (h.z - HOUSES[H0].z) * 0.7) for h in HOUSES])
ORDER = [int(i) for i in np.argsort(_d)]                                    # the love spreads by nearness
H_INC = ORDER[9]                                                            # the house that stayed dark
H_LONE = max(_near, key=lambda i: HOUSES[i].x)                              # the lonely house at the edge
ON = {H0: T["first"]}
_db = downbeats(T["gather"] + 2.0, T["rise1"] + 4.0)
for k, hi in enumerate([h for h in ORDER[1:9]]):
    ON[hi] = _db[min(int(k * len(_db) / 8), len(_db) - 1)]
ON[H_INC] = T["embrace"] + 4.5
_rest_near = [h for h in ORDER[10:] if HOUSES[h].z > -30]
_db = downbeats(T["chorus1"] + 1.0, T["orch"])
for k, hi in enumerate(_rest_near):
    ON[hi] = _db[min(int(k * len(_db) / max(len(_rest_near), 1)), len(_db) - 1)] + 0.15 * (k % 2)
_far = [h for h in ORDER[10:] if HOUSES[h].z <= -30]
_db = downbeats(T["orch"], T["settle1"] + 4.0)
for k, hi in enumerate(_far):
    ON[hi] = _db[min(int(k * len(_db) / max(len(_far), 1)), len(_db) - 1)]
# the storm puts some lights out (the lonely house among them); Consideration brings them back
_rng = np.random.default_rng(31)
OUT = {h: T["storm"] + 1.0 + 5.0 * _rng.random() for h in ORDER if _rng.random() < 0.32 and h != H0}
OUT[H_LONE] = T["storm"] + 1.5
BACK = {H_LONE: T["hands"] + 8.5}
_db = downbeats(T["hands"] + 9.0, T["prayer"])
for k, hi in enumerate(sorted(h for h in OUT if h != H_LONE)):
    BACK[hi] = _db[min(int(k * len(_db) / max(len(OUT) - 1, 1)), len(_db) - 1)]


def window_on(i, t):
    h = i // 2
    t_on = ON.get(h, 1e9) + 0.25 * (i % 2)
    lv = float(_ss(t_on, t_on + 1.2, t))
    if h in OUT:
        off = float(_ss(OUT[h], OUT[h] + 0.8, t)) * (1 - float(_ss(BACK.get(h, 1e9), BACK.get(h, 1e9) + 1.2, t)))
        # a flicker before it goes out (the wind), then dark
        if OUT[h] - 1.5 < t < OUT[h]:
            off = max(off, 0.4 * (np.sin(37.0 * t + h) > 0.3))
        lv *= 1 - off
    # at the end every light gathers toward the world: the town softly dims as the Earth forms
    return lv * (1 - 0.7 * float(_ss(TCL + 1.0, TCL + 5.0, t)))


FX_FRONTS = TW.Fronts(HOUSES)
FX_WINDOWS = TW.Windows(HOUSES, window_on, breath=lambda t: 0.10 * BEAT(t) + 0.15 * R.env("strings", t))

# ------------------------------------------------------------------------------------- the kind words travelling
LANGS = [("Gracias", "es"), ("ありがとう", "ja"), ("고마워요", "ko"),
         ("Merci", "fr"), ("Danke", "de"), ("Obrigado", "pt"), ("Thank you", "en"), ("It’s okay", "en"),
         ("Grazie", "it"), ("Cheer up!", "en"), ("ごめんなさい", "ja"), ("Asante", "sw"),
         ("사랑해요", "ko"), ("Gracias", "es")]


def _win(h, k=0):
    return HOUSES[h].windows[k] + np.array([0.0, 0.3, 0.3])


TRIPS = []
_li = 0
for h, t_on in sorted(ON.items(), key=lambda kv: kv[1]):
    if h == H0 or t_on > T["settle1"] + 6:
        continue
    lit_before = [g for g, tg in ON.items() if tg < t_on - 3.5 and g != h]
    if not lit_before:
        continue
    src = min(lit_before, key=lambda g: np.hypot(HOUSES[g].x - HOUSES[h].x, HOUSES[g].z - HOUSES[h].z))
    if t_on > T["chorus1"] and (_li % 2):          # in the chorus not every light needs its own bubble
        _li += 1
        continue
    text, lang = LANGS[_li % len(LANGS)]
    TRIPS.append(dict(t0=t_on - 3.6, t1=t_on, a=_win(src), b=_win(h), text=text, lang=lang, height=1.5))
    _li += 1
# the lonely house: a word of help carried to it after Consideration
_nb = min((g for g in _near if g != H_LONE), key=lambda g: abs(HOUSES[g].x - HOUSES[H_LONE].x))
TRIPS.append(dict(t0=BACK[H_LONE] - 4.0, t1=BACK[H_LONE], a=_win(_nb), b=_win(H_LONE), text="Can I help?",
                  lang="en", height=1.6))
FX_BUBBLES = TW.Bubbles(TRIPS)

# ------------------------------------------------------------------------------------------ the camera
_MOVES = [
    ((-1.0, 2.0, 11.0), (-1.5, 2.1, 9.0), ((0.0, 4.5, -30.0), (-1.5, 3.6, -30.0)), 0.0, T["verse1"], 0.0),
    ((-2.6, 2.1, 8.6), (-1.6, 2.2, 7.6), ((-2.5, 3.4, -30.0), (-1.8, 3.4, -30.0)), T["verse1"], T["gather"], 4.0),
    ((-1.6, 2.3, 7.8), (1.2, 2.6, 7.0), ((-1.2, 3.6, -30.0), (1.0, 3.8, -30.0)), T["gather"], T["chorus1"], 4.0),
    ((1.2, 2.8, 7.4), (-0.5, 4.2, 6.4), ((0.6, 4.4, -30.0), (0.0, 5.4, -30.0)), T["chorus1"], T["storm"], 4.0),
    ((2.0, 1.9, 8.4), (3.0, 2.0, 7.8), ((4.0, 3.0, -30.0), (5.0, 3.2, -30.0)), T["storm"], T["hands"], 2.0),
    ((3.0, 2.2, 7.8), (0.0, 2.6, 7.4), ((5.0, 3.4, -30.0), (0.0, 4.2, -30.0)), T["hands"], T["chorus2"], 4.0),
    ((0.0, 3.0, 7.4), (0.0, 16.0, 14.0), ((0.0, 4.6, -60.0), (0.0, 6.0, -260.0)), T["chorus2"], T["climax"], 5.0),
    ((0.0, 16.0, 14.0), (0.0, 17.0, 12.0), ((0.0, 9.0, -200.0), (0.0, 12.0, -200.0)), T["climax"], TCL, 3.0),
    ((0.0, 17.0, 12.0), (0.0, 17.5, 10.5), ((0.0, 14.0, -200.0), (0.0, 16.0, -200.0)), TCL, TOTAL, 3.0),
]


class MusicRig(Rig):
    """The section moves plus a gentle motion that never stops (drift and sway along the street, a small push in
    as the music swells)."""

    def raw(self, t, ref=None, swing=True):
        x = super().raw(t, ref, swing).copy()
        w = 2 * np.pi * t
        drift = np.array([0.35 * np.sin(w / 43.0) + 0.1 * np.sin(w / 17.0 + 0.7), 0.1 * np.sin(w / 29.0 + 1.0),
                          0.25 * np.sin(w / 53.0 + 2.0)])
        x[0:3] = x[0:3] + drift + np.array([0.0, 0.1 * R.slow(t), -0.5 * R.slow(t)])
        x[3:6] = x[3:6] + 3.0 * drift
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


# ------------------------------------------------------------------------------------------ the expressions
WORD_DEPTH = 15.0
WY = 0.72


def _word(expr, t_in, r0, r1, t_out, **kw):
    tm = 0.5 * (r0 + r1)
    return dict(expr=expr, pos=tuple(place(tm, 0.5, WY, WORD_DEPTH)), em=PW.em_for(_LAYOUT, tm, WORD_DEPTH, 104.0),
                t_in=t_in, t_read0=r0, t_read1=r1, t_out=t_out, pill=True, **kw)


WORDS = PW.Words([
    _word("Apology", T["bore"] - 0.6, T["bore"] + 0.6, T["bore"] + 8.8, T["bore"] + 10.4, arrive="stars",
          leave="rise"),
    _word("Inclusiveness", T["embrace"] - 0.6, T["embrace"] + 0.6, T["embrace"] + 7.0, T["embrace"] + 8.6,
          arrive="stars", leave="wind"),
    _word("Gratitude", T["burst1"] - 0.5, T["burst1"] + 0.7, T["burst1"] + 9.0, T["burst1"] + 10.8, arrive="petals",
          leave="rise"),
    _word("Consideration", T["hands"] - 0.4, T["hands"] + 0.8, T["hands"] + 8.0, T["hands"] + 9.6, arrive="palm",
          leave="petals"),
], face="camera", camera=_LAYOUT)

CAMERA = _rig(MusicRig, focus=lambda t: WORDS.focus_point(t, lambda _t: np.array([0.0, 3.0, -16.0])),
              aperture=0.04)

# ------------------------------------------------------------------------------------------ living detail
LIT_SHARE = lambda t: float(np.mean([window_on(i, t) for i in range(0, 2 * len(HOUSES), 3)]))  # noqa: E731
_lit_cache = {}


def lit_share(t):
    k = round(t * 4) / 4                                   # a quarter-second grid (smooth enough for petals)
    if k not in _lit_cache:
        _lit_cache[k] = LIT_SHARE(k)
    return _lit_cache[k]


WIND = lambda t: float(_ss(T["storm"] - 0.3, T["storm"] + 0.8, t) * (1 - _ss(T["hands"] + 2, T["hands"] + 7, t)))  # noqa: E731
FX_PETALS = fx.Field(np.array([0.0, 3.0, -6.0]), (34.0, 8.0, 26.0), 520, (TW.CORAL, TW.ROSE, TW.PINK, TW.LEAF, "#FFF4E4"),
                     size=(0.07, 0.15), drift=(0.45, -0.25, 0.1), sway=1.0, kind="petal",
                     level=lambda t: min(1.0, 0.15 + 1.2 * lit_share(t)) * (1 - 0.4 * WIND(t)),
                     glint=lambda t: R.hit("cymbal", t), glint_share=0.4, clock=CLOCK, seed=37, alpha=0.9, twinkle=0.2,
                     show=lambda t: float(_ss(T["first"], T["first"] + 6.0, t)) * (1 - 0.8 * float(_ss(TCL, TCL + 5, t))))
FX_WIND = fx.Rain(np.array([0.0, 3.0, -10.0]), (44.0, 7.0, 30.0), n=700, speed=12.0, length=1.4, horizontal=True,
                  amount=WIND, gust=lambda t: R.hit("snare", t), color="#a9b8f0", bright=0.30, clock=CLOCK, seed=29)
FX_DISTANT = TW.Distant(reach=lambda t: float(_ss(T["chorus2"] + 4.0, T["climax"] + 4.0, t))
                        * (1 - 0.6 * float(_ss(TCL + 1.0, TCL + 5.0, t))))
# the cleansing wave: a soft band of cream light rolling along the street
_wave_pts = np.random.default_rng(23).random((1200, 3))


class _Wave:
    def sample(self, t):
        if not (T["clean"] - 0.2 < t < T["clean"] + 8.5):
            return None
        u = float(np.clip((t - T["clean"]) / 8.0, 0, 1))
        x = -30.0 + 60.0 * u
        q = _wave_pts
        pos = np.column_stack([x + (q[:, 0] - 0.5) * 3.0, q[:, 1] * 7.0, -8.0 - q[:, 2] * 30.0])
        a = float(_ss(T["clean"] - 0.2, T["clean"] + 0.6, t) * (1 - _ss(T["clean"] + 7.0, T["clean"] + 8.5, t)))
        return dict(pos=pos.astype(np.float32), size=np.float32(0.14), color=BR.lin("#FFF4E4") * 1.2,
                    alpha=np.full(len(pos), 0.6 * a, np.float32), kind="soft", twinkle=0.5, reflect=False)


FX_WAVE = _Wave()
# the climax: a heart of light closes round the glowing town and the world beyond it; the nine colours bloom
HEART_AT = (0.0, 22.0, -90.0)
FX_HEART = BR.HeartForm(HEART_AT, size=34.0, face="camera", camera=CAMERA, n=900, scatter=40.0,
                        t0=T["climax"] + 0.5, t1=T["blaze"], hold=T["final"] - T["blaze"], release=2.4, then="burst",
                        color=[TW.CORAL, TW.ROSE, "#FFD7DE", "#F2B25E"], point=0.35)
FX_BIG = fx.Bursts([(T["burst1"], 0.8), (T["burst2"], 0.8), (T["final"], 1.0)],
                   lambda i, ht: np.array([0.0, 7.0, -18.0]) if i < 2 else np.array(HEART_AT),
                   n=420, speed=14.0, life=3.2, colors=PW.NINE + ["#FFF4E4"], gravity=0.4, size=0.12, seed=53)

# ------------------------------------------------------------------------------------------ the bookends
from concert_bookends import Bookends  # noqa: E402

BK = Bookends(CAMERA, title="I Reminisce About Your Love")
_bar = float(DOWNS[np.argmin(np.abs(DOWNS - 12.0))])
BK.title_card(t_in=0.8, t_read=3.2, t_leave=_bar, t_gone=_bar + 1.6, beats=R.beats)
BK.corner(windows=[(52.0, 62.0), (128.0, 139.0), (160.0, 171.0), (212.0, 219.0), (258.0, 268.0), (290.0, 302.0)],
          depth=1.2)
BK.ending(t_world=TCL + 0.3, t_burst=TCL + 9.4, t_logo=(TCL + 9.8, TCL + 11.8), t_card=(TCL + 11.8, TCL + 15.1),
          card="night", hold_until=TOTAL)


def _setup(scene):
    import os
    skip = set(filter(None, os.environ.get("S03_SKIP", "").split(",")))    # review aid: leave pieces out
    _add = scene.add
    scene.add = lambda name, *a, **kw: None if name.split(" ")[0] in skip else _add(name, *a, **kw)
    WORDS.add_to(scene)
    scene.add("fronts", FX_FRONTS, mask=Mask("dark", grow=0.12, soft=2.0), reflect=False, fog=False, lod=False)
    for name, s in [("windows", FX_WINDOWS), ("bubbles", FX_BUBBLES), ("petals", FX_PETALS), ("wind", FX_WIND),
                    ("distant", FX_DISTANT), ("wave", FX_WAVE), ("heart", FX_HEART), ("big", FX_BIG)]:
        scene.add(name, PW.KeepClear(s, WORDS) if name in ("petals", "bubbles") else s, reflect=False)
    BK.add_to(scene)
    WORDS.check(CAMERA, need_all=False, calm=0.3)


# ------------------------------------------------------------------------------------------ the world
_NIGHT = dict(base="night", sky_top="#14143c", sky_mid="#2e2a5c", sky_hor="#8a6478", sun_int=0.0, sun_glow=0.0,
              stars=0.8, milky=0.2, clouds=0.15, cloud_speed=0.5, hills=1.0, hill_height=0.7, hill_color="#0a0918",
              haze=0.35, haze_color="#2a2448", mist=0.3, mist_height=1.5, mist_color="#2e2648", water="#08070f",
              mirror=0.0, mirror_min=0.0, ripple=0.0, rays=0.0, dust=0.1, dust_color="#ffd58a",
              dust_color2="#f4a7b9", bokeh=0.25, lanterns=0.0, floats=0.0)
LOOKS = dict(
    night=_NIGHT,
    warm=dict(_NIGHT, sky_mid="#3a3466", sky_hor="#c98f8a", haze=0.4, haze_color="#3a2c50", mist_color="#3e2e52"),
    glow=dict(_NIGHT, sky_top="#1e1a48", sky_mid="#4a3c70", sky_hor="#f0b49a", haze=0.45, haze_color="#4a3452",
              mist=0.4, mist_color="#54385a", stars=0.6, dust=0.3),
    storm=dict(_NIGHT, sky_top="#08081c", sky_mid="#161630", sky_hor="#3a3450", stars=0.1, milky=0.0, clouds=0.8,
               cloud_speed=2.2, haze=0.5, haze_color="#1e1c30", mist=0.5, mist_color="#22203a"),
)
LOOK = [(0.0, "night"), (T["first"], "warm", 6.0), (T["chorus1"], "glow", 4.0), (T["settle1"], "warm", 8.0),
        (T["storm"], "storm", 1.0), (T["hands"] + 4.0, "warm", 6.0), (T["chorus2"], "glow", 4.0),
        (TCL + 1.0, "night", 5.0)]


def _react_world(s, t):
    s = dict(s)
    s["exposure"] *= 0.98 + 0.03 * BEAT(t)
    if T["pause"] + 0.2 < t < TCL:
        s["exposure"] *= 1.0 - 0.1 * float(_ss(T["pause"], T["pause"] + 0.6, t))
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

P3D = dict(
    camera=CAMERA,
    world=BK.world(_WORLD_CFG),
    setup=_setup,
    bursts=[dict(t=T["burst1"], strength=0.10, rise=0.05, fall=1.0, color="#ffe0c8"),
            dict(t=T["blaze"], strength=0.14, rise=0.05, fall=1.4, color="#ffd9a8"),
            dict(t=T["final"], strength=0.12, rise=0.05, fall=1.2, color="#fff0d8")],
)

CUES = [("Title", 0.0, None), ("Intro: the first window", 12.0, None), ("Verse 1: Apology", T["verse1"], None),
        ("Window to window", T["gather"], None), ("Inclusiveness and the cleansing", T["rise1"], None),
        ("Chorus 1: the street aglow, Gratitude", T["chorus1"], None), ("Verse 2: the storm", T["storm"], None),
        ("Consideration", T["hands"], None), ("Calm", T["prayer"], None), ("Chorus 2: to the world", T["chorus2"], None),
        ("Climax: the heart", T["climax"], None), ("Grand pause", T["pause"], None), ("Ending", TCL, None),
        ("Calm hold", MUSIC, None)]
