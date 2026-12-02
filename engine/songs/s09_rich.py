"""Song 09, Let's Save the World (songbook 335): the rich full film, "A world of hearts, by day" (version 2).

Anthony, 2026-12-02: "The concert backdrops that were made early this morning were made too simple. They need to
really reflect the words of mother's love, and they need to really match the song beats and sound with their
movements and effects." Same approved look as the 15 second style test (a bright pastel morning over a still
mirror lake, the campaign globe in clear blue and green, hearts in the nine campaign colours), far richer.

THE STORY (Creative rules: someone notices another, chooses a loving action, the other responds, and the light
changes the world round them; one warm word at a time, passed person to person, until the world is lit):
  opening    0.0 to 28.5   dawn mist on the lake; every note of the solo is a glint on the water; the title
  globe     28.5 to 59.5   the world rises out of the lake as a point of light and grows; a ring of the nine
                           colours round it pulses on every beat
  the call  59.5 to 70.6   on the lake a woman of light notices another standing alone, lays a hand on her
                           shoulder; she turns and they greet. GREETING ("How are you?") reads above. From
                           their hands hearts rise to the globe and the first heart opens on Las Vegas
  verse 1   70.6 to 114.8  hearts spread city to city on the downbeats, joined by arcs; far across the lake
                           more people turn and wave; "to save the whole world"
  chorus 1 114.8 to 129.4  "hope for all humankind"; a man reaches down and helps another up (CONSIDERATION,
                           "Can I give you a hand with anything?"); a ring of the nine colours races over the
                           water; hearts open on every downbeat across the world
  interlude 129.4 to 141.1 a lilac rest; the camera eases back; slow soft rings on the water
  verse 2  141.1 to 169.1  hardship: clouds gather, a fine rain falls (heavier on the drums), the globe dims;
                           a woman kneels alone, head bowed
  encourage 169.1 to 186   a friend comes and kneels beside her, a hand on her shoulder; a violet shaft of light
                           answers from above; ENCOURAGEMENT ("I'll pray (or root) for you. Everything will go
                           well.") reads for nine seconds; the rain stops, the clouds part, a violet ring
                           calms the water and the world's hearts brighten again
  climax   186 to 228      golden: a ring of people raise lights round the one who knelt, lights rise in a wave
                           over the lake; columns of light stand up on the timpani; petals rise
  pause    228 to 230.5    everything holds still
  last     230.5 to 256.8  light gathers into a pearl over the lake; on the peak (242) it bursts into the nine
                           colours, the globe's hearts all flare; "Let's save the world" rises from the lake
  ending   256.8 to 276    the globe settles with Las Vegas in front; the camera eases back wide
  hold     276 to 291      15 s, calm and gently alive, never black

THE MUSIC (engine/music_react_s09.py, from the six-stem cloud sync; the recording is a solo piano, so its
"instruments" are the piano's registers): beats pulse the globe's ring, its heart marks, the near heart bokeh
and the exposure; downbeats open hearts on the globe and kick the ring and the globe's size; the struck attacks
throw rings of colour on the lake; every piano note is a glint on the water; the right hand's melody sends
hearts up from the people to the world; the left hand's bass notes raise columns of light at the horizon and
wide rings far out on the water; the chords open the sun's rays and the globe's air, and the strongest chords
spark in the sky; the piano's ringing sustain brightens a veil of sparkles and the floating dust; loudness and builds push the camera, grow the petals and warm
the light; the sections change the look and the scene.

Music: the whole soloist recording (catalog s09, 275.736 s) padded to 276.0 s, then the 15 s calm hold. Cut
from Drive in the render job (drive_audio=1u4LgRODeqrMaKpdMDjkAVinLjF9QW2-l@0+291), never committed.
"""
import json
import math
import os

import numpy as np

import songs.s03_original as _base

HERE = os.path.dirname(os.path.abspath(__file__))
_SYNC = json.load(open(os.path.join(HERE, "s09_sync.json")))
SEC = {k: float(v) for k, v in _SYNC["marks"].items()}
S = SEC

MUSIC_LEN = 276.0
HOLD = 15.0
TOTAL = MUSIC_LEN + HOLD

# moments of this film (recording seconds), from the Music sync sections and the sung-guide line times
GREET_T = S["call"] + 0.5          # the greeting is acted (the hand on the shoulder)
CONS_T = S["chorus1"] + 1.0         # the help up
PRAY_T = S["verse2"] + 5.0          # she kneels alone
ENC_T = S["enc_symbol"] + 0.3       # the friend kneels beside her
CLEAR_T = S["enc_form"] + 9.0       # the clouds part
PEAK = S["peak"]

_base.TOTAL = TOTAL
_base.NFRAMES = int(round(TOTAL * _base.FPS))
_base.MUSIC_END = S["last_note"]
_base.SONG_END = MUSIC_LEN
_base.FADE = _base.Track([(0.0, 0.0), (1.2, 1.0), (TOTAL, 1.0)])
_base.EXPOSURE = _base.Track([(0.0, 1.0), (TOTAL, 1.0)])
_base.TITLE["form"] = 1e9
_base.TITLE_HIT = _base.NINTH = 1e9
_base.TAGLINE = dict(text=" ", t0=1e9, t1=1e9 + 4.0)
_base.WAVES = []
for _p in _base.PHRASES:
    _p["form"] = _p["hold"] = _p["star"] = 1e9
NAVY = "#272751"
# the expressions this song acts out, in their exact campaign words (words.EXPRESSIONS via s03_original);
# navy on the bright sky, each readable well over 2.5 s, never over a person (the people stand low on the lake)
_GREET, _ENC, _CONS = _base.PHRASES[0], _base.PHRASES[6], _base.PHRASES[7]
_GREET.update(form=GREET_T + 0.6, hold=GREET_T + 0.6 + 3.0 + 5.0, star=1e9, color=NAVY, glow="#ffffff", size=150,
              arrive=GREET_T + 0.6 + 3.0 + 5.0 + 2.5)
_CONS.update(form=CONS_T + 2.0, hold=CONS_T + 2.0 + 3.0 + 6.0, star=1e9, color=NAVY, glow="#ffffff", size=118,
             arrive=CONS_T + 2.0 + 3.0 + 6.0 + 2.5)
_ENC.update(form=S["enc_form"], hold=S["enc_form"] + 3.0 + 9.0, star=1e9, color=NAVY, glow="#ffffff",
            arrive=S["enc_form"] + 3.0 + 9.0 + 2.5)
_base.CREDIT.update(song="Let’s Save the World", concert="The Words of Mother’s Love That Bring Peace",
                    t_in=S["title_in"], t_full=S["title_in"] + 1.2, t_move=S["title_move"],
                    t_rest=S["title_move"] + 1.6, scale=0.36, alpha_rest=0.9, margin_x=0.030, margin_top=0.048,
                    color=NAVY, glow="#ffffff")
from songs.s03_original import *  # noqa: E402,F401,F403

import music_react_s09 as MR  # noqa: E402
from p3d import acting, pairs  # noqa: E402
from p3d.api import Mask, lin  # noqa: E402
from p3d.body import Body  # noqa: E402
from p3d.crowd import Crowd  # noqa: E402
from p3d import brand as BR  # noqa: E402
from p3d import master_fx as FX  # noqa: E402
from p3d.brand_world import PASTEL, LAS_VEGAS, _day  # noqa: E402
from p3d.camera import Rig, dolly  # noqa: E402
from songs import s09_rich_fx as RX  # noqa: E402

AUDIO_FILE = "audio/full/s09.mp3"
TOTAL = MUSIC_LEN + HOLD
NFRAMES = int(round(TOTAL * FPS))
MUSIC_END = S["last_note"]
SONG_END = MUSIC_LEN
BOTTOM_CALM = 0.0
TEXT_SHADOW = 0.0
SKYLINE_LANTERN = 0.0
FADE = _base.FADE
EXPOSURE = _base.EXPOSURE

R = MR.get()
R.mute = [(S["pause"], S["last_chorus"])]           # the pause: everything rests


def _sc(a, b, t):
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def _win(a, b, t, fin=1.0, fout=1.0):
    """1 inside [a, b], easing in over fin and out over fout."""
    return _sc(a - fin, a, t) * (1.0 - _sc(b, b + fout, t))


def _pop(a, b, t):
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    c = 1.4
    return 1.0 + (c + 1.0) * (u - 1.0) ** 3 + c * (u - 1.0) ** 2


def live(t):
    """How awake the music reactions are: full while the song plays, resting in the pause, calm in the hold."""
    return (1.0 - 0.85 * _win(S["pause"], S["last_chorus"] - 0.3, t, 0.4, 0.3)) * (1.0 - 0.8 * _sc(
        S["last_note"] - 2.0, MUSIC_LEN, t))


def beats_in(a, b, every=1):
    d = R.downbeats[(R.downbeats >= a) & (R.downbeats < b)]
    return list(d[::every])


# ------------------------------------------------------------------------------------------- the camera
GLOBE_AT = (0.0, 10.5, -44.0)
GLOBE_R = 8.5
LOOK = (0.0, 8.2, -44.0)


def _d(p0, p1, t0, t1, l0=LOOK, l1=None, ease="smooth", fov=40.0):
    return dolly(p0, p1, t0, t1, look=(l0, l1 if l1 is not None else l0), fov=fov, aperture=0.0, blend=0.0,
                 ease=ease)


CAMERA = Rig([
    # opening: low over the misty lake, drifting in
    _d((0.0, 1.3, 34.0), (0.0, 1.6, 28.0), 0.0, S["globe"], (0.0, 5.0, -44.0), (0.0, 6.5, -44.0)),
    # the globe rises; the camera lifts a little to meet it
    _d((0.0, 1.6, 28.0), (0.0, 2.2, 20.0), S["globe"], S["call"] - 1.5, (0.0, 6.5, -44.0), (0.0, 8.0, -44.0)),
    # the call: the two women whole in the lower left, the globe high behind them (a wider lens for people)
    _d((0.2, 1.45, 13.6), (0.4, 1.45, 12.8), S["call"] - 1.5, S["verse1b"], (-0.8, 4.4, -44.0), (-0.6, 4.6, -44.0),
       fov=50.0),
    # verse 1: a slow arc out to the right and back as the hearts spread and people wave far off
    _d((0.4, 1.45, 12.8), (5.5, 2.3, 17.0), S["verse1b"], S["chorus1"] - 1.5, (-0.6, 4.6, -44.0), (1.0, 7.0, -44.0),
       fov=46.0),
    # chorus 1: in to the pull up (lower right), the globe large behind
    _d((1.6, 1.45, 12.6), (1.4, 1.5, 11.8), S["chorus1"] - 1.5, S["interlude"], (2.0, 4.4, -44.0), (2.2, 4.7, -44.0),
       fov=50.0),
    # interlude: eases back wide and high
    _d((1.4, 1.5, 11.8), (0.0, 3.2, 24.0), S["interlude"], S["verse2"], (2.2, 4.7, -44.0), LOOK, fov=44.0),
    # verse 2: down low to the lone woman under the rain
    _d((0.0, 3.2, 24.0), (0.0, 1.4, 13.6), S["verse2"], S["enc_symbol"], LOOK, (-0.8, 4.4, -44.0), fov=50.0),
    # the Encouragement: still, close
    _d((0.0, 1.4, 13.6), (-0.1, 1.42, 12.8), S["enc_symbol"], S["climax"], (-0.8, 4.4, -44.0), (-0.6, 4.8, -44.0),
       fov=50.0),
    # climax: rises over the ring of people raising lights, then pushes toward the globe
    _d((-0.1, 1.42, 12.8), (0.0, 2.8, 10.0), S["climax"], S["climax"] + 18.0, (-0.6, 4.8, -44.0), (0.0, 5.6, -44.0),
       fov=50.0),
    _d((0.0, 2.8, 10.0), (0.0, 3.4, 4.5), S["climax"] + 18.0, S["pause"], (0.0, 5.6, -44.0), (0.0, 9.6, -44.0),
       fov=44.0),
    # pause and last chorus: still, then a slow pull back to see the whole world
    _d((0.0, 3.4, 4.5), (0.0, 2.6, 12.0), S["pause"], S["ending"], (0.0, 9.6, -44.0), (0.0, 8.6, -44.0)),
    _d((0.0, 2.6, 12.0), (0.0, 2.2, 22.0), S["ending"], MUSIC_LEN, (0.0, 8.6, -44.0), (0.0, 8.0, -44.0)),
    _d((0.0, 2.2, 22.0), (0.0, 2.15, 21.0), MUSIC_LEN, TOTAL, (0.0, 8.0, -44.0), (0.0, 8.0, -44.0), ease="linear"),
], blend=2.0, handheld=0.035)

# ------------------------------------------------------------------------------------------- the people
# one warm word at a time, person to person (faceless people of light, modest garments, same-gender touch)
P_GREET = (-2.0, 5.6)
P_CONS = (3.4, 4.6)
P_ENC = (-1.8, 5.2)
P_RING = (0.0, -2.0)
P_CROWD = (7.0, -6.0)
WARM = dict(look="glitter", color="#FFD08A", color2="#FFB0C8", bright=1.4)
COOL = dict(look="glitter", color="#C9D6FF", color2="#E0CCFF", bright=1.4)
# on the bright day sky a figure of fine light grains would vanish, so each person is also a window of light:
# the giver filled with warm gold, the one who receives with a soft violet that warms as they respond
WARM_FILL = Mask("sky", sky="flat", color="#F6BC7A", edge=1.0, strength=0.8, grow=0.035, soft=3.0, slot=0)
_VIOLET, _PEACH = lin("#9C8FE6"), lin("#F4A98A")


def _answer(t):
    """How far the one who receives has answered (0 violet, 1 warm): she turns and greets, he stands, she lifts
    her head as the words are said."""
    return max(_win(GREET_T + 4.5, GREET_T + 12.0, t, 2.0, 2.0), _win(CONS_T + 4.0, CONS_T + 12.0, t, 2.0, 2.0),
               _win(CLEAR_T - 2.0, S["climax"] + 3.0, t, 3.0, 2.0))


COOL_FILL = Mask("sky", sky="flat", color=lambda t: _VIOLET + (_PEACH - _VIOLET) * _answer(t), edge=1.0,
                 strength=0.8,
                 grow=0.035, soft=3.0, slot=1)
COOL_ROLES = {}
FIG = os.environ.get("S09_FIG", "flat")
if FIG == "dark":       # test: soft backlit silhouettes with a glowing rim in the colour
    WARM = dict(look=["rim", "glitter"], color="#FFC27A", color2="#FFB0C8", bright=2.2)
    COOL = dict(look=["rim", "glitter"], color="#B9A2FF", color2="#E0CCFF", bright=2.2)
    WARM_FILL = Mask("dark", strength=0.45, grow=0.03, soft=3.0)
    COOL_FILL = Mask("dark", strength=0.45, grow=0.03, soft=3.0)
elif FIG == "light":    # test: a light fill that lets the light inside show
    WARM_FILL = Mask("sky", sky="flat", color="#FBD9B0", edge=1.0, strength=0.55, grow=0.02, soft=3.0, slot=0)
    COOL_FILL = Mask("sky", sky="flat", color=lambda t: _VIOLET + (_PEACH - _VIOLET) * _answer(t), edge=1.0,
                     strength=0.55, grow=0.02, soft=3.0, slot=1)
CROWD_FILL = Mask("sky", sky="flat", color="#F6BC7A", edge=1.0, strength=0.75, grow=0.012, soft=2.0, slot=0)


class Painted:
    """Wraps a body so its grains are also painted in their colour (true colour on the bright day sky)."""

    def __init__(self, inner, paint=0.55, light=0.5):
        self.inner, self.paint, self.light = inner, paint, light
        self.wants_camera = getattr(inner, "wants_camera", False)

    def __getattr__(self, k):
        return getattr(self.__dict__["inner"], k)

    def sample(self, t, cam=None):
        out = self.inner.sample(t, cam) if self.wants_camera else self.inner.sample(t)
        if out is None:
            return []
        bs = out if isinstance(out, list) else [out]
        for b in bs:
            if isinstance(b, dict):
                b.setdefault("paint", self.paint)
                b.setdefault("paint_light", self.light)
        return bs


def _view(p, cam=(0.0, 14.0)):
    return math.degrees(math.atan2(cam[0] - p[0], cam[1] - p[1]))


def _cast():
    C = {}
    # Greeting, staged without contact (a hand-on-shoulder turn makes each pose depend on the other's at every
    # simulation step, far too slow to render): she notices a woman standing alone looking out over the water,
    # comes near and greets her with a warm wave, leaning in; the other turns, lays a hand on her heart and nods
    va = _view(P_GREET, (0.3, 13.2))
    st = acting._Stage(P_GREET, va)
    show = (GREET_T - 2.5, GREET_T + 16.0)
    C["greeting"] = [
        Body("woman", at=st.place(0.45, 0.0), facing=st.face(-1.0, 25.0), motion=[(show[0], "stand")],
             gesture=[(GREET_T, GREET_T + 8.5, "wave", dict(side="R")),
                      (GREET_T + 0.2, GREET_T + 9.0, "lean_in", dict(amount=0.6)),
                      (GREET_T + 3.0, GREET_T + 9.0, "nod", dict(period=2.2, amount=4.0))],
             garment="dress", hair="bun", show=show, fade=1.0, points=60000, seed=21.0, **WARM),
        Body("woman", at=st.place(-0.45, 0.0),
             facing=[(show[0], va + 180.0), (GREET_T + 0.7, va + 180.0), (GREET_T + 1.8, st.face(1.0, 25.0))],
             motion=[(show[0], "stand")],
             gesture=[(GREET_T + 1.9, GREET_T + 9.0, "hand_on_heart", dict(side="R", bow=6.0)),
                      (GREET_T + 2.3, GREET_T + 9.0, "nod", dict(period=2.4, amount=5.0))],
             garment="robe", hair="covered", show=show, fade=1.0, points=60000, seed=22.0, **COOL)]
    C["wave"] = acting.perform("Greeting", 96.0, 112.0, at=P_CROWD, view=_view(P_CROWD), variant="crowd",
                               style=dict(WARM, points=26000), crowd=dict(n=12), pre=3.0, post=2.0, seed=3.0)
    # Consideration: the captured pull-up pair (CMU 22_01 and 23_01, no pose depends on the other's): a man sits
    # low and worn out; another walks up, takes his hand and pulls him to standing
    vc = _view(P_CONS, (1.5, 12.2))
    sc = (CONS_T - 0.5, CONS_T + 12.0)
    C["consideration"] = list(pairs.pull_up(CONS_T - 1.0, at=P_CONS, facing=vc + 90.0,
                                            a=dict(WARM, show=sc, fade=1.0, points=60000, garment="coat", seed=41.0),
                                            b=dict(COOL, show=sc, fade=1.0, points=60000, garment="tunic",
                                                   seed=42.0)))
    C["pray"] = acting.perform("Encouragement", PRAY_T, ENC_T - 1.0, at=P_ENC, view=_view(P_ENC, (0.0, 13.2)),
                               variant="pray", style=dict(COOL, shape="woman", points=60000, bright=1.0), pre=2.5,
                               post=0.6, seed=5.0)
    C["encouragement"] = acting.perform("Encouragement", ENC_T, S["climax"] - 1.0, at=P_ENC,
                                        view=_view(P_ENC, (0.0, 13.2)), variant="shoulder",
                                        style=dict(points=60000), style_a=dict(WARM, shape="woman"),
                                        style_b=dict(COOL, shape="woman"), pre=1.2, post=2.0, seed=6.0)
    C["lights"] = acting.perform("Encouragement", S["climax"] + 1.0, S["pause"] - 0.5, at=P_RING,
                                 view=_view(P_RING), variant="lights", style=dict(WARM, points=24000),
                                 crowd=dict(n=14), pre=2.0, post=1.0, seed=7.0)
    C["cheer"] = acting.perform("Greeting", S["last_chorus"] + 2.0, S["ending"], at=(0.0, -16.0), view=0.0,
                                variant="crowd", style=dict(WARM, points=22000), crowd=dict(n=16), pre=2.5, post=2.0,
                                seed=8.0)
    return C


# ------------------------------------------------------------------------------------ the globe and its hearts
HEART_TIMES = sorted(
    [S["call"]]
    + beats_in(S["call"] + 0.5, S["verse1b"], every=2)
    + beats_in(S["verse1b"], S["chorus1"], every=1)
    + beats_in(S["chorus1"], S["interlude"] - 1.0, every=1)
    + beats_in(S["climax"], S["pause"] - 1.0, every=1)
    + beats_in(S["last_chorus"], PEAK + 0.1, every=1)
)
N_HEARTS = len(HEART_TIMES)


def _globe_marks(t):
    """The hearts and arcs: they pulse on the beats, dim in the hardship, flare on the peak."""
    dim = 1.0 - 0.55 * _win(S["verse2"] + 3.0, CLEAR_T - 2.0, t, 3.0, 3.0)
    return dim * (1.0 + 0.35 * live(t) * R.beat(t) + 0.25 * live(t) * R.downbeat(t)) \
        + 0.5 * math.exp(-((t - PEAK - 0.2) / 0.6) ** 2)


def _globe_air(t):
    return 0.85 + 0.5 * live(t) * R.env("piano_mid", t) + 0.25 * live(t) * R.hit("piano_low", t, 0.5)


EARTH = BR.Globe(pos=GLOBE_AT, radius=GLOBE_R, camera=CAMERA, look="day", spin=2.4,
                 front=LAS_VEGAS[1] - 2.4 * S["call"] + 8.0, tilt=18.0,
                 scale=lambda t: max(_pop(S["globe"], S["globe"] + 2.4, t), 0.02)
                 * (1.0 + 0.012 * live(t) * R.downbeat(t)),
                 amount=lambda t: _sc(S["globe"], S["globe"] + 0.8, t),
                 settle=dict(t0=S["ending"], t1=S["ending"] + 14.0, front=LAS_VEGAS[1]),
                 hearts=dict(times=HEART_TIMES, n=N_HEARTS, size=0.13, start=LAS_VEGAS),
                 arcs=dict(height=0.22, width=0.010, dur=1.0), marks=_globe_marks, air=_globe_air,
                 cradle=dict(t0=S["climax"], t1=S["pause"], color="#ffcf8f", glow=1.0, motes=220), n=60000)

ORBIT = RX.Orbit(GLOBE_AT, GLOBE_R * 1.28, amount=lambda t: 0.85 * _sc(S["globe"] + 2.0, S["globe"] + 5.0, t)
                 * (1.0 - 0.6 * _win(S["verse2"] + 3.0, CLEAR_T - 2.0, t, 3.0, 3.0)),
                 pulse=lambda t: live(t) * max(R.beat(t), 1.3 * R.downbeat(t)),
                 spin=lambda t: 0.05 * t + 0.6 * R.build(t), n=2600, width=0.12)

# a pearl of light gathers over the lake before the peak; on the peak it bursts into the nine colours
GATHER = FX.Gather((0.0, 4.2, -14.0), PEAK - 6.0, PEAK, n=2400, colors=RX.NINE, size=1.0)
PEAK_RING = FX.ColorRing((0.0, 0.05, -14.0), PEAK, RX.NINE, speed=55.0, reach=900.0)
CHORUS_RING = FX.ColorRing((3.0, 0.05, -6.0), S["chorus1"], RX.NINE, speed=45.0, reach=700.0, seed=98)
CALM_RING = FX.ColorRing((P_ENC[0], 0.04, P_ENC[1]), CLEAR_T - 1.0, ["#B293E7", "#9E6AF6", "#C9B4F0"] * 3,
                         speed=22.0, reach=500.0, seed=99)

# ---------------------------------------------------------------------------- the music, made visible
_gate = live
DRUM_RINGS = RX.HitRipples(R.hit_t.get("percussive", []), R.hit_s.get("percussive", []), region=(-14.0, 14.0, -30.0, 6.0),
                           speed=2.8, life=2.4, min_s=0.3, gate=_gate, salt=11)
LOW_RINGS = RX.HitRipples(R.hit_t.get("piano_low", []), R.hit_s.get("piano_low", []),
                          region=(-24.0, 24.0, -60.0, -20.0), speed=5.0, life=3.0, min_s=0.55, n=260, size=0.18,
                          gate=_gate, salt=12, colors=RX.NINE_SOFT)
PIANO_GLINTS = RX.HitBurst(R.hit_t.get("piano", []), R.hit_s.get("piano", []), box=(0.0, 0.25, -12.0, 16.0, 0.2, 20.0),
                           kind="spark", colors=["#ffe2a0", "#ffc98a", "#ffd0e4", "#fff3d6"], per=14, life=1.0,
                           spread=0.35, rise=0.18, size=0.16, min_s=0.15, gate=_gate, salt=13, emit=2.4, paint=0.45)
LANTERNS = RX.LakeHearts(R.hit_t.get("piano_high", []), R.hit_s.get("piano_high", []), n=90,
                         region=(-18.0, 18.0, -45.0, 24.0), size=0.5,
                         amount=lambda t: _sc(2.0, 8.0, t) * (1.0 - 0.6 * _win(S["verse2"] + 3.0, CLEAR_T - 2.0, t,
                                                                               3.0, 3.0)) * (1.0 - 0.5 * live(t) * 0))
BIRDS = [RX.Birds(8.0, 26.0, (-26.0, 6.5, -20.0), (26.0, 9.0, -28.0), n=12, seed=31, size=0.8),
         RX.Birds(31.0, 52.0, (30.0, 10.0, -36.0), (-30.0, 12.0, -32.0), n=9, seed=32, size=0.8),
         RX.Birds(CLEAR_T + 1.0, CLEAR_T + 20.0, (-24.0, 7.0, -18.0), (24.0, 11.0, -30.0), n=16, seed=33, size=0.8),
         RX.Birds(S["ending"], S["ending"] + 18.0, (28.0, 8.0, -26.0), (-28.0, 10.0, -22.0), n=10, seed=34, size=0.8)]


def _pearl_at(t):
    """Mother's calling light: low on the horizon in the dawn, rising into the place of the globe as it forms."""
    u = _sc(S["globe"] - 3.0, S["globe"] + 0.6, t)
    return (0.0, 2.2 + (GLOBE_AT[1] - 2.2) * u, -44.0)


CALL_LIGHT = RX.Pearl(_pearl_at, amount=lambda t: _sc(1.0, 6.0, t) * (1.0 - _sc(S["globe"] + 0.2, S["globe"] + 1.6, t))
                      * (0.6 + 0.4 * R.build(t)), pulse=lambda t: max(R.beat(t), 1.2 * R.downbeat(t)), radius=1.4)
CALL_RINGS = RX.HitRipples(R.downbeats, np.ones(len(R.downbeats)), region=(-0.5, 0.5, -44.5, -43.5), speed=9.0,
                           life=5.0, n=420, size=0.22, min_s=0.0,
                           gate=lambda t: _sc(1.0, 4.0, t) * (1.0 - _sc(S["globe"], S["globe"] + 2.0, t)), salt=17,
                           colors=["#F6BC7A", "#F4A98A", "#F2B25E"], alpha=1.0)
BELLS = RX.HitBurst(R.hit_t.get("piano_mid", []), R.hit_s.get("piano_mid", []), box=(0.0, 16.0, -40.0, 36.0, 8.0, 10.0),
                    kind="spark", colors=["#ffffff", "#ffeccc", "#e6d8ff"], per=16, life=1.4, spread=1.4, rise=0.2,
                    size=0.16, min_s=0.5, gate=_gate, salt=14, emit=2.4, paint=0.2)
MELODY_HEARTS = RX.HitBurst(R.hit_t.get("piano_high", []), R.hit_s.get("piano_high", []), box=(0.0, 3.5, -2.0, 10.0, 1.8, 6.0),
                            kind="heart", colors=RX.NINE, per=2, life=3.4, spread=0.5, rise=0.55, size=0.22,
                            min_s=0.3, gate=lambda t: _gate(t) * _sc(S["globe"] + 2.0, S["globe"] + 6.0, t), salt=15,
                            emit=1.0, paint=0.9, tumble=True)
COLUMNS = RX.HitColumns(R.hit_t.get("piano_low", []), R.hit_s.get("piano_low", []), xs=(-70.0, 70.0), z=-130.0,
                        min_s=0.6, gate=lambda t: _gate(t) * _sc(S["globe"], S["globe"] + 4.0, t), salt=16)
SHIMMER = RX.Shimmer(box=(0.0, 26.0, -120.0, 110.0, 16.0, 40.0), level=lambda t: live(t) * (0.15 + 1.1 * R.env("harmonic", t)) * (
    1.0 - 0.7 * _win(S["verse2"] + 3.0, CLEAR_T - 2.0, t, 3.0, 3.0)))
RAIN = RX.Rain(color="#8592a8", amount=lambda t: _win(S["verse2"] + 4.0, CLEAR_T - 1.0, t, 4.0, 2.5) * (0.55 + 0.6 * R.hit("percussive", t, 0.4)))
SHAFT = RX.Shaft((P_ENC[0], 0.0, P_ENC[1]), lambda t: _win(ENC_T + 1.0, S["climax"] + 2.0, t, 2.5, 4.0)
                 * (0.75 + 0.35 * R.env("piano_high", t)))


def _src_pair(t):
    return (P_GREET[0], 1.4, P_GREET[1])


GREET_HEARTS = RX.HeartRise(*R.hits("piano_high", GREET_T + 1.5, S["verse1b"] + 6.0, 0.2), src=_src_pair,
                            dst=GLOBE_AT, life=3.6, salt=21)
CONS_HEARTS = RX.HeartRise(*R.hits("piano_high", CONS_T + 3.0, S["interlude"], 0.2), src=(P_CONS[0], 1.3, P_CONS[1]),
                           dst=GLOBE_AT, life=3.6, salt=22)
ENC_HEARTS = RX.HeartRise(*R.hits("piano_high", CLEAR_T - 1.0, S["climax"] + 10.0, 0.2), src=(P_ENC[0], 1.0, P_ENC[1]),
                          dst=GLOBE_AT, life=3.8, salt=23, colors=["#9E6AF6", "#B293E7", "#C9B4F0"])
RISING = FX.RisingLights((P_RING[0], 0.0, P_RING[1]), S["climax"] + 6.0, r0=2.0, r1=40.0, n=700, speed=12.0,
                         until=S["pause"], color="#ffcf7a", color2="#ffb0c0", seed=62)

# hearts in the air
PETALS_C1 = BR.Hearts("petal", n=50, center=(0.0, 6.0, -8.0), box=(30.0, 12.0, 16.0), size=(0.18, 0.34),
                      colors="nine", drift=(0.15, -0.25, 0.0), paint=1.0, t0=S["chorus1"], t1=S["interlude"] + 6.0,
                      fade=2.5)
PETALS_UP = BR.Hearts("petal", n=90, center=(0.0, 6.0, -6.0), box=(30.0, 12.0, 16.0), size=(0.2, 0.38),
                      colors="nine", drift=(0.12, 0.45, 0.0), paint=1.0, t0=S["climax"] + 8.0, t1=S["pause"],
                      fade=2.0)
PETALS_PEAK = BR.Hearts("petal", n=140, center=(0.0, 6.0, -4.0), box=(30.0, 12.0, 16.0), size=(0.22, 0.42),
                        colors="nine", drift=(0.15, 0.6, 0.0), paint=1.0, t0=PEAK - 0.4, t1=S["ending"] + 12.0,
                        fade=3.0, seed=12)
PETALS_HOLD = BR.Hearts("petal", n=30, center=(0.0, 7.0, -2.0), box=(30.0, 12.0, 14.0), size=(0.18, 0.3),
                        colors="nine", drift=(0.1, 0.2, 0.0), paint=1.0, t0=MUSIC_LEN - 6.0, t1=TOTAL + 3.0,
                        fade=3.0, seed=13)


class _Pulsed:
    """A set whose light swells on the beat (the near heart bokeh breathe with the music)."""

    def __init__(self, inner, pulse):
        self.inner, self.pulse = inner, pulse
        for k in ("static", "wants_camera"):
            if hasattr(inner, k):
                setattr(self, k, getattr(inner, k))

    def gain(self, t):
        g = self.inner.gain(t) if hasattr(self.inner, "gain") else 1.0
        return g * (1.0 + self.pulse(t))

    def sample(self, *a):
        return self.inner.sample(*a)


BOKEH = _Pulsed(BR.Hearts("bokeh", n=12, center=(0.0, 3.0, 9.0), box=(14.0, 5.0, 3.0), size=(0.3, 0.6),
                          colors=["#F2B25E", "#EE62A6", "#62B2FA", "#9E6AF6"], t0=0.0, t1=TOTAL + 3.0, fade=2.0),
                lambda t: 0.9 * live(t) * R.beat(t))


def _setup(scene):
    scene.add("earth", EARTH)
    scene.add("orbit", ORBIT, reflect=True)
    for name, sets in _cast().items():
        for k, s in enumerate(sets):
            mask = None
            if isinstance(s, (Body, Crowd)):
                warm = name not in COOL_ROLES.get(k, ()) and not (name in ("greeting", "consideration",
                                                                           "encouragement") and k == 1)
                mask = WARM_FILL if (warm and name != "pray") else COOL_FILL
                if isinstance(s, Crowd):
                    mask = CROWD_FILL
            # people stay out of the lake's mirror: a filled silhouette and its reflection read as one tall column
            scene.add("%s %d" % (name, k), Painted(s), mask=mask, reflect=mask is None)
    for name, s in [("drum rings", DRUM_RINGS), ("low rings", LOW_RINGS), ("piano glints", PIANO_GLINTS),
                    ("melody hearts", MELODY_HEARTS), ("greet hearts", GREET_HEARTS), ("cons hearts", CONS_HEARTS),
                    ("enc hearts", ENC_HEARTS), ("calm ring", CALM_RING), ("chorus ring", CHORUS_RING),
                    ("peak ring", PEAK_RING), ("gather", GATHER), ("shaft", SHAFT), ("rising", RISING),
                    ("lanterns", LANTERNS), ("call light", CALL_LIGHT), ("call rings", CALL_RINGS)] + [("birds %d" % k, b) for k, b in enumerate(BIRDS)]:
        scene.add(name, s)
    for name, s in [("bells", BELLS), ("columns", COLUMNS), ("shimmer", SHIMMER), ("rain", RAIN),
                    ("petals chorus 1", PETALS_C1), ("petals climax", PETALS_UP), ("petals peak", PETALS_PEAK),
                    ("petals hold", PETALS_HOLD), ("heart bokeh", BOKEH)]:
        scene.add(name, s, reflect=False)


# ------------------------------------------------------------------------------------------- the world
DAY = dict(PASTEL, ripple=0.18, mirror=0.85)
DAWN = dict(DAY, mist=0.55, mist_height=3.0, sky_hor=PASTEL["sky_hor"] * np.array([1.06, 0.98, 0.94]),
            haze=0.7)
GREY = dict(DAY, sky_top=_day("#8d9bb3", 0.86), sky_mid=_day("#b0b8c6", 0.80), sky_hor=_day("#d2d0d4", 0.70),
            haze_color=_day("#c2c4cc", 0.56), mist_color=_day("#c8cad2", 0.56), hill_color=_day("#7d88a0", 0.56),
            water=_day("#8a9bb2", 0.50), sun_int=0.15, clouds=0.9, mist=0.55, haze=0.8)
LILAC = dict(DAY, sky_top=_day("#a9b6ee", 0.9), sky_mid=_day("#e2d8f6", 0.84), sky_hor=_day("#f6e4ee", 0.72),
             haze_color=_day("#eadcf0", 0.56), hill_color=_day("#b9b4dc", 0.56), water=_day("#b6c0ec", 0.5))
GOLD = dict(DAY, sky_hor=PASTEL["sky_hor"] * np.array([1.10, 1.0, 0.82]),
            sky_mid=PASTEL["sky_mid"] * np.array([1.06, 1.0, 0.9]),
            haze_color=PASTEL["haze_color"] * np.array([1.1, 0.98, 0.8]), sun_int=1.0, sun_disc=1.5)


def _ripple(t):
    calm = 1.0 - 0.8 * _win(CLEAR_T - 0.5, S["climax"] + 4.0, t, 1.5, 3.0)
    storm = 0.4 * _win(S["verse2"] + 4.0, CLEAR_T - 1.0, t, 4.0, 1.5)
    return (0.12 + storm + 0.22 * live(t) * R.hit("percussive", t, 0.5) + 0.12 * live(t) * R.env("percussive", t)) * calm


_WORLD = dict(
    look=[(0.0, "dawn9"), (S["globe"], "day9", 6.0), (S["interlude"], "lilac9", 4.0), (S["verse2"] + 3.0, "grey9", 6.0),
          (CLEAR_T - 1.5, "day9", 4.0), (S["climax"] + 4.0, "gold9", 8.0), (S["ending"], "day9", 10.0)],
    looks=dict(dawn9=DAWN, day9=DAY, lilac9=LILAC, grey9=GREY, gold9=GOLD),
    ripple=_ripple,
    sun_el=lambda t: 8.0 + 38.0 * _sc(0.0, S["call"], t),
    rays=lambda t: 0.08 + 0.55 * live(t) * R.env("piano_mid", t) * (1.0 - 0.7 * _win(S["verse2"] + 3, CLEAR_T - 2, t)),
    dust=lambda t: 0.15 + 0.6 * live(t) * R.env("harmonic", t),
    bokeh=lambda t: 0.15 + 0.3 * live(t) * R.beat(t),
    floats=lambda t: 0.2 + 0.6 * R.env("piano", t) * live(t),
    exposure=lambda t: 1.0 + 0.045 * live(t) * R.beat(t) + 0.05 * live(t) * R.hit("piano_low", t, 0.45)
    + 0.06 * math.exp(-((t - PEAK - 0.15) / 0.5) ** 2),
    react=dict(beat=0.0, level=0.0))
_BURSTS = [dict(t=PEAK + 0.1, strength=0.14, rise=0.3, fall=1.2, color="#ffd9b4", at=GLOBE_AT, radius=0.3),
           dict(t=CLEAR_T, strength=0.08, rise=0.6, fall=2.5, color="#e6d6ff", at=(P_ENC[0], 1.0, P_ENC[1]),
                radius=0.25)]
P3D = dict(camera=CAMERA, world=_WORLD, setup=_setup, bursts=_BURSTS)

# ------------------------------------------------------------------------------------------- the words
FRAGMENTS = [
    dict(text="to save the whole world", t0=S["w_mission"], t1=S["w_mission"] + 1.5, out=S["w_mission"] + 8.0,
         dy=-0.405, size=96, color=NAVY, glow="#ffffff", style="reflection"),
    dict(text="hope for all humankind", t0=S["w_hope"] - 5.0, t1=S["w_hope"] - 3.5, out=S["w_hope"] + 1.5,
         dy=-0.405, size=96, color=NAVY, glow="#ffffff", style="reflection"),
    dict(text="Let’s save the world", t0=S["w_save"], t1=S["w_save"] + 1.5, out=S["w_save"] + 9.0,
         dy=-0.405, size=104, color=NAVY, glow="#ffffff", style="reflection"),
]

# ------------------------------------------------------------------------------------------- live cues
CUES = [
    ("Opening", 0.0, None), ("The globe", S["globe"], None), ("Verse 1 the call (Greeting)", S["call"], None),
    ("Verse 1 hearts spread", S["verse1b"], None), ("Chorus 1 (Consideration)", S["chorus1"], None),
    ("Interlude", S["interlude"], None), ("Verse 2 hardship", S["verse2"], None),
    ("Encouragement", S["enc_symbol"], None), ("Climax", S["climax"], None), ("Pause", S["pause"], None),
    ("Last chorus", S["last_chorus"], None), ("Peak", PEAK, None), ("Ending", S["ending"], None),
    ("Hold (15 s, silent)", MUSIC_LEN, TOTAL),
]
