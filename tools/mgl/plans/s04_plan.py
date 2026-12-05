"""Makes tools/mgl/presets/s04.json: Song 4's whole timeline (I'm Sorry, Please Forgive Me).

Every time here is from the music-sync data of the catalog's recording (Drive file
1zdEjaTvRAA-Xvx5TxAKZRd-cxgCId-Fr, 219.43 s): downbeats, section starts and phrase starts.
Numbers only: no lyric is kept here.

    python3 tools/mgl/plans/s04_plan.py tools/mgl/presets/s04.json
"""
import bisect, json, sys

MUSIC, HOLD = 219.0, 15.0
END = MUSIC + HOLD

# the music's downbeats, each with how bright the sound is there (0..1) and how loud (0..1)
DOWNBEATS = [(1.5, .15, .47), (4.58, .22, .48), (7.66, .27, .53), (10.72, .16, .52), (13.8, .14, .64), (16.88, .24, .6), (19.96, .13, .46),
 (23.04, .13, .61), (26.12, .29, .59), (29.2, .28, .43), (32.28, .1, .51), (35.36, .56, .56), (38.44, .47, .5), (41.52, .33, .52),
 (44.6, .29, .68), (47.68, .46, .61), (50.76, .13, .53), (53.84, .24, .55), (56.92, .25, .59), (59.98, .39, .57), (63.08, .22, .53),
 (66.16, .42, .6), (69.22, .49, .72), (72.3, .5, .65), (75.38, .39, .86), (78.44, .52, .78), (81.52, .6, .81), (84.6, .61, .98),
 (87.68, .37, .77), (90.76, .55, .79), (92.3, .67, .84), (93.84, .49, .83), (95.3, .51, .81), (96.82, .63, .82), (98.36, .47, .85),
 (99.98, .56, .77), (101.54, .55, .63), (103.06, .28, .47), (104.6, .24, .53), (106.12, .34, .54), (107.68, .59, .53), (109.22, .37, .58),
 (110.76, .44, .59), (112.3, .25, .68), (113.84, .23, .64), (115.36, .31, .61), (116.9, .3, .58), (118.44, .27, .6), (121.5, .28, .57),
 (124.58, .34, .57), (127.68, .16, .59), (130.76, .26, .56), (133.82, .13, .66), (136.9, .42, .66), (139.98, .13, .65), (143.06, .31, .63),
 (146.14, .31, .81), (149.18, .53, .8), (152.26, .61, .9), (155.34, .59, .83), (158.44, .69, .86), (161.52, .54, .97), (163.04, .46, .83),
 (164.6, .41, .87), (167.66, .59, .82), (169.2, .61, .85), (170.74, .51, .85), (172.28, .53, .87), (173.82, .63, .83), (175.36, .37, .84),
 (176.9, .5, .78), (178.42, .51, .79), (179.98, .48, .85), (183.06, .74, .89), (186.14, .61, .94), (187.66, .49, .9), (189.22, .42, .86),
 (190.76, .45, .73), (192.3, .65, .82), (193.86, .72, .85), (196.9, .58, .98), (199.98, .55, .83), (203.06, .44, .79), (206.14, .41, .87),
 (209.96, .37, .8), (213.86, .26, .68)]

def lin(h):
    h = h.lstrip("#"); return [(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]
def glow_of(h):
    c = lin(h); m = max(c); return [0.9 * v / m + 0.06 for v in c]
COLOUR = dict(apology="#FFCD01", inclusiveness="#28BB4A", concession="#3DB4FF", respect="#637AFF")

# ---------------- where things are on the lake (metres; the camera looks toward -z, where the moon stands and the dawn comes)
FLAT = [0.0, -70.0]            # the middle of the two hearts as they lie on the water
SIZE = 60.0                    # how deep the hearts lie on the water (the emblem's height, laid flat)
P1, P2, P3, P4 = [-13.0, -59.0], [14.4, -61.0], [30.0, -83.0], [-30.0, -83.0]

# ---------------- the warm places: where two rings meet, the water turns warm, and the warmth spreads with each phrase
pools = [
 dict(id="apology", colour="apology", at=P1, t=47.68, takes=2.6,
      grow=[[47.68, .4], [50.76, 1.6], [53.84, 2.3], [59.98, 3.1], [66.16, 3.9], [75.38, 5.0], [84.6, 7.2], [100, 8.2], [161.52, 10], [183.06, 13]]),
 dict(id="inclusiveness", colour="inclusiveness", at=P2, t=75.38, takes=2.6,
      grow=[[75.38, .4], [78.44, 2.6], [84.6, 5.6], [98.36, 7.4], [161.52, 10], [183.06, 13]]),
 dict(id="concession", colour="concession", at=P3, t=109.22, takes=3.0,
      grow=[[109.22, .4], [112.3, 2.0], [118.44, 3.4], [127.68, 4.8], [161.52, 9], [183.06, 12]]),
 dict(id="respect", colour="respect", at=P4, t=130.76, takes=3.0,
      grow=[[130.76, .4], [133.82, 2.4], [143.06, 4.6], [152.26, 7], [161.52, 9], [183.06, 12]]),
]

# ---------------- the rings
rings = []
def drop(t, at, speed=0.55, amp=0.30, lam=0.42, life=9.0, crests=3.0, light=(0, 0, 0)):
    rings.append(dict(t=round(t, 2), at=[round(at[0], 2), round(at[1], 2)], speed=speed, amp=amp, lam=lam, life=life, crests=crests, light=[round(v, 3) for v in light]))
# alone: three heavy drops whose rings spread and die without meeting another
drop(29.2, [P1[0] - 2.6, P1[1] + 1.4]); drop(35.36, [P1[0] + 3.4, P1[1] - 2.6]); drop(40.0, [P1[0] - 0.6, P1[1] + 4.2], amp=0.24)
# two rings set off a beat apart and meet on the downbeat: there the water turns warm
def meeting(p, t, turn=(0.99, -0.14), v=0.9):
    drop(t - 3.08, [p[0] - turn[0] * v * 3.08, p[1] - turn[1] * v * 3.08], speed=v, amp=0.34, lam=0.46, life=7.5)
    drop(t - 1.54, [p[0] + turn[0] * v * 1.54, p[1] + turn[1] * v * 1.54], speed=v, amp=0.34, lam=0.46, life=6.0)
meeting(P1, 47.68); meeting(P2, 75.38, turn=(-0.97, 0.24)); meeting(P3, 109.22, turn=(0.9, 0.44)); meeting(P4, 130.76, turn=(-0.9, 0.44))
# each warm place sends a ring of light out on the downbeats; its tone follows the music (deep amber when dark, pale gold when bright)
def tone(bright, colour, gain):
    a, b = (1.0, 0.40, 0.10), (1.0, 0.84, 0.52); g = glow_of(COLOUR[colour])
    return [((a[i] + (b[i] - a[i]) * bright) * 0.62 + g[i] * 0.38) * gain for i in range(3)]
for p in pools:
    last = -9
    for t, bright, loud in DOWNBEATS:
        if t < p["t"] - 0.01 or t > 179.0 or t - last < 2.9:
            continue
        last = t
        first = abs(t - p["t"]) < 0.01
        drop(t, p["at"], speed=0.714, amp=0.16 if first else 0.09, lam=0.9, life=10.0, crests=2.0,
             light=tone(min(bright * 1.5, 1.0), p["colour"], (1.2 if first else 0.35 + 0.75 * loud)))
# the climaxes: one wide wave of glow across the water
for t, who, gain in ((84.6, (0, 1), 1.5), (161.52, (0, 1, 2, 3), 1.3)):
    for i in who:
        drop(t, pools[i]["at"], speed=1.7, amp=0.22, lam=1.5, life=12.0, crests=2.0, light=tone(0.9, pools[i]["colour"], gain))
drop(183.06, [FLAT[0], FLAT[1] - 4], speed=5.5, amp=0.10, lam=4.2, life=15.0, crests=2.0, light=[0.9, 0.62, 0.34])
drop(196.9, [FLAT[0], FLAT[1] - 4], speed=5.5, amp=0.06, lam=4.2, life=15.0, crests=2.0, light=[0.7, 0.5, 0.3])

# ---------------- the look: rain easing, cloud thinning, then the dawn
RAIN = dict(rain=0.92, chop=0.80, cover=0.92, moon=0.50, night=0.6, dawn=0.0, sun=0.0, sun_height=-10, haze=0.0052, mist=1.0, mirror=0.03,
            sky_top=[0.010, 0.016, 0.045], sky_low=[0.035, 0.045, 0.10], shade=[0.030, 0.040, 0.085], deep=[0.004, 0.010, 0.022],
            sun_colour=[1.0, 0.62, 0.32], hearts=0.0, earth=0.0, emblem=1.0)
EASE = dict(RAIN, rain=0.40, chop=0.42, cover=0.72, moon=0.85, night=0.8, haze=0.0044, mirror=0.05,
            sky_top=[0.012, 0.020, 0.058], sky_low=[0.045, 0.058, 0.13], shade=[0.036, 0.048, 0.10])
HUSH = dict(EASE, rain=0.28, chop=0.30, cover=0.66, moon=0.80, haze=0.0046)
PRE = dict(HUSH, rain=0.10, chop=0.18, cover=0.52, moon=0.70, night=0.6, dawn=0.22, sun_height=-7, mirror=0.08,
           sky_top=[0.018, 0.030, 0.10], sky_low=[0.07, 0.07, 0.15], shade=[0.045, 0.055, 0.125], deep=[0.006, 0.014, 0.03])
LIFT = dict(PRE, rain=0.0, chop=0.10, cover=0.40, moon=0.5, night=0.35, dawn=0.55, sun_height=-3.5, mirror=0.14, haze=0.0040, mist=0.8,
            sky_top=[0.03, 0.05, 0.17], sky_low=[0.14, 0.12, 0.23], shade=[0.06, 0.07, 0.16], deep=[0.008, 0.02, 0.04])
OPEN = dict(rain=0.0, chop=0.10, cover=0.44, moon=0.15, night=0.08, dawn=1.0, sun=1.0, sun_height=4.6, haze=0.0019, mist=0.55, mirror=0.19,
            sky_top=[0.032, 0.162, 0.34], sky_low=[0.16, 0.27, 0.34], shade=[0.058, 0.084, 0.16], deep=[0.005, 0.026, 0.063],
            sun_colour=[1.0, 0.62, 0.32], hearts=1.0, earth=0.0, emblem=1.0)
PASTEL = dict(rain=0.0, chop=0.09, cover=0.30, moon=0.0, night=0.0, dawn=0.42, sun=0.85, sun_height=7.0, haze=0.0030, mist=0.22, mirror=0.30,
              sky_top=[0.062, 0.27, 0.52], sky_low=[0.28, 0.38, 0.43], shade=[0.10, 0.17, 0.23], deep=[0.006, 0.046, 0.091],
              sun_colour=[1.0, 0.86, 0.68], hearts=0.6, earth=0.0, emblem=0.0)
skies = [(0, RAIN), (75.38, RAIN), (84.6, EASE), (100, EASE), (109.22, HUSH), (139.98, HUSH), (152.26, PRE), (161.52, LIFT), (176.9, LIFT),
         (186.14, OPEN), (208.6, OPEN), (215.4, PASTEL), (END, PASTEL)]
# the warmth in the water: none until the rings meet, fullest at the climaxes, hushed in the second low
levels = [(0, 0), (47.5, 0), (48.6, .55), (53.84, .6), (66.16, .72), (75.38, .9), (84.6, 1.0), (98.36, 1.0), (104.6, .6), (127.68, .62),
          (139.98, .75), (152.26, .9), (161.52, 1.0), (END, 1.0)]
hearts = [(0, 0), (172.28, 0), (183.06, .85), (186.14, 1.0), (205.5, 1.0), (214.0, .2), (END, .2)]
earth = [(0, 0), (187.66, 0), (193.86, 1.0), (201.5, 1.0), (205.5, 0), (END, 0)]
emblem = [(0, 1), (210.5, 1), (212.7, 0), (END, 0)]
def at(table, t):
    ts = [k[0] for k in table]; i = max(bisect.bisect_right(ts, t) - 1, 0)
    if i >= len(table) - 1: return table[-1][1]
    (t0, a), (t1, b) = table[i], table[i + 1]; u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u)
    if isinstance(a, dict):
        return {k: ([p + (q - p) * u for p, q in zip(a[k], b[k])] if isinstance(a[k], list) else a[k] + (b[k] - a[k]) * u) for k in a}
    return a + (b - a) * u
times = sorted(set([k[0] for tb in (skies, levels, hearts, earth, emblem) for k in tb] + [80.0, 156.9, 165.0, 169.2, 181.0, 190.76, 196.9, 211.0, 212.0]))
look = []
for t in times:
    k = at(skies, t); k["level"] = at(levels, t); k["hearts"] = at(hearts, t); k["earth"] = at(earth, t); k["emblem"] = at(emblem, t); k["t"] = t
    look.append({n: ([round(x, 5) for x in v] if isinstance(v, list) else round(v, 5)) for n, v in k.items()})

# ---------------- the camera: one journey. Nearly still in the lows, lifting and travelling at the builds, highest at the last climax
def K(t, pos, look, fov, focus, blur, exposure, roll=0):
    return dict(t=t, pos=pos, look=look, fov=fov, focus=focus, blur=blur, roll=roll, exposure=exposure)
cam = [
 # Canter down the moon path, just above the chop. Near reed heads pass
 # rapidly. The horizon moves a few degrees and establishes the lake's scale.
 K(0.0,[7.5,.82,27.0],[.15,3.4,-38],43,14,.60,1.0),
 K(7.1,[4.9,.46,12.0],[-7,2.3,-46],40,16,.58,1.0),
 K(14.0,[-1.9,.30,-10.0],[-10,1.4,-49],43,18,.64,1.0,-2.0),
 K(18.6,[-6.2,.29,-28.7],[-14.4,1.18,-56.5],45,20,.64,1.0,-2.8),
 K(24.0,[-9.7,.50,-45.9],[-15.8,.95,-60.0],43,13,.62,1.0,1.2),
 K(29.7,[-13.3,1.43,-52.0],[-15.4,1.24,-60.0],39,8.7,.42,1.0),
 K(37.2,[-13.5,1.48,-52.36],[-15.51,1.23,-59.9],38,8.2,.42,1.0),
 K(44.55,[-13.85,1.38,-52.36],[-15.61,1.19,-59.81],38,8.,.44,1.0),
 # Leave the lettering behind. Skim through the real cut-out to see the
 # small light leave the giver, then track it up into the listener's hands.
 K(46.42,[-14.72,.61,-54.62],[-16.20,1.03,-59.35],42,5.2,.39,1.0,-3.1),
 K(47.66,[-15.18,.49,-55.70],[-16.20,1.08,-59.28],43,3.72,.30,1.0,-2.4),
 K(49.18,[-15.76,.89,-56.47],[-16.20,1.16,-59.22],41,2.93,.24,1.0,.5),
 K(50.67,[-16.12,1.19,-56.56],[-16.25,1.14,-59.22],39,2.76,.20,1.0,1.15),
 K(52.55,[-16.66,1.35,-56.05],[-16.22,1.12,-59.20],42,3.30,.27,1.0),
 K(54.10,[-17.10,1.57,-55.15],[-16.27,1.19,-59.23],42,4.37,.31,1.0),
 K(63.43,[-17.31,1.67,-54.81],[-16.23,1.24,-59.25],43,4.65,.32,1.0),
 # The musical swell opens from fingertips to the two connected pools.
 K(65.24,[-14.8,2.60,-51.35],[-15.1,.70,-59.1],46,8.9,.34,1.0,-1.5),
 K(67.3,[-7.5,4.80,-44.50],[-10.5,.05,-63.8],49,20.9,.34,1.0,-.8),
 K(75.38,[-5.0,5.72,-43.0],[-9.55,.06,-64.2],47,22.5,.32,1.0),
 K(82.20,[-3.65,6.20,-42.53],[-9.26,.08,-64.5],48,23,.32,1.0),
 K(84.72,[.7,8.5,-36.4],[-7.0,.0,-67.],48,31,.34,.96,1.4),
 K(91.3,[2.2,9.23,-36.6],[-6.50,.0,-68.0],48,32,.35,.96,.8),
 K(97.10,[3.25,9.0,-37.8],[-6.35,.0,-68.7],48,32,.35,.96),
 K(100.60,[15.3,4.2,-49.5],[17.1,.34,-77.1],49,27,.44,.97,-2.8),
 K(104.40,[25.8,2.35,-67.1],[29.1,.47,-82.3],43,16,.45,1.0,-.6),
 K(113.7,[26.0,2.26,-67.9],[29.2,.48,-82.5],43,15,.44,1.0),
 K(117.42,[26.32,2.12,-69.15],[29.1,.52,-83.],42,14.4,.43,1.0),
 K(126.45,[26.51,2.1,-69.83],[29.12,.52,-83.2],42,13.9,.43,1.0),
 K(129.35,[22.4,3.14,-70.8],[1.60,.48,-86.2],44,24,.4,1.0,-1.2),
 K(136.45,[19.8,3.15,-70.01],[.2,.0,-86.65],45,24,.37,1.0),
 K(143.12,[18.4,3.12,-69.91],[-.38,.0,-86.7],45,24,.37,1.0),
 K(146.48,[8.55,5.9,-63.6],[-11.25,.5,-83.3],46,27,.36,1.0,-1.3),
 K(153.80,[7.9,6.15,-62.7],[-11.6,.5,-83.5],46,28,.36,1.0),
 K(159.65,[7.35,6.25,-62.6],[-11.7,.5,-83.7],46,29,.36,1.0),
 K(165.0,[-5.2,11.5,-45.0],[-4.2,.4,-75.0],49,37,.3,.96,2.1),
 K(171.0,[-13.2,15.6,-32.8],[-1.9,1.1,-74.0],48,48,.3,.95,.6),
 K(176.9,[-13.9,19.0,-21.0],[-1.0,1.,-74.0],48,63,.3,.9,-.6),
 K(183.06,[-9.0,29.8,-7.0],[0.,1.,-76.],48,77,.25,.84,-.8),
 K(190.76,[3.5,43.9,10.2],[0.,1.4,-79.],48,99,.25,.8,1.2),
 K(199.98, [0.0, 46.0, 9.0], [0, 2, -83], 50, 100, 0.25, 0.8),
 K(206.14, [0.0, 30.0, 22.0], [0, 12, -74], 44, 100, 0.3, 0.8),
 K(212.6, [0.0, 9.0, 36.0], [0, 22, -70], 40, 106, 0.3, 0.8),
 K(219.0, [0.0, 5.4, 40.0], [0, 24, -70], 40, 110, 0.3, 0.8),
 K(END, [0.0, 5.0, 41.5], [0, 24, -70], 40, 110, 0.3, 0.8),
]

# ---------------- the words
W = "The Words of Mother’s Love That Bring Peace"
def corner(i, t0, t1):
    return [dict(id=f"corner{i}a", at=[70, 890], align="left", shadow=0.0, grow=0.0, enter=dict(style="write", t=t0, takes=1.2), exit=dict(style="wipe", t=t1, takes=1.0),
                 lines=[dict(picture="emblem", height=110)]),
            dict(id=f"corner{i}b", at=[258, 908], align="left", grow=0.0, enter=dict(style="write", t=t0 + 0.3, takes=1.6), exit=dict(style="wipe", t=t1, takes=1.0),
                 lines=[dict(text="I’m Sorry, Please Forgive Me", font="serif", size=44, colour="white"), dict(text=W, font="serif-italic", size=25, colour="white", space=2)])]
# The two readings share a height above each pool and the same colour.
# Separate pages give the meaning and its everyday application time to settle.
readings = [
 dict(name="Apology", colour="apology", pool=0, x=.66, example_first=True, start=30.1, change=44.6, end=64.5,
      phrase=["I’m sorry.", "It must have been hard on you."],
      meaning=["A phrase that melts the heart by", "understanding the other’s feelings first."],
      example=["Do you need a peaceful relationship with someone?",
               "How about reflecting on your words and actions", "from the other person’s perspective?",
               "Apologize for your mistakes and extend your hand first.", "Peace comes with a humble heart."]),
 dict(name="Inclusiveness", colour="inclusiveness", pool=1, x=.34, start=66.4, change=83.6, end=99.0,
      phrase=["It’s okay. I understand."], meaning=["A phrase of forgiveness that embraces faults."],
      example=["Anyone can make mistakes.", "Kindly embrace those in awkward situations", "with generosity."]),
 dict(name="Concession", colour="concession", pool=2, x=.62, start=103.8, change=116.0, end=127.6,
      phrase=["Please, after you."], meaning=["When feeling impatient, take a breath", "and yield to others."],
      example=["At the subway turnstile, supermarket checkout,", "or behind the wheel… try yielding first in busy situations.",
               "A moment of patience brings peace to your day."]),
 dict(name="Respect", colour="respect", pool=3, x=.60, start=129.4, change=144.9, end=160.2,
      phrase=["I’d love to hear more", "about your thoughts."], meaning=["When opinions differ, listen carefully to others."],
      example=["In a situation where opinions differ and each person", "asserts their own, please pause for a moment and listen.",
               "Respect and consideration for others are the keys", "to effective communication."]),
]
words = [
 dict(id="concert", at=[1180, 262], grow=0.02, enter=dict(style="write", t=0.5, takes=2.2, step=0.35), exit=dict(style="to", t=7.1, takes=0.8), glint="gold",
      lines=[dict(picture="emblem", height=176), dict(text="HEALING CONCERT", font="sans-medium", size=40, track=0.36, colour="gold", space=30),
             dict(text="The Words of Mother’s Love", font="serif", size=74, colour="cream", space=22), dict(text="That Bring Peace", font="serif-italic", size=74, colour="cream"),
             dict(rule=300, colour="gold", space=18), dict(text="LAS VEGAS", font="sans", size=24, track=0.6, colour="cream", space=20)]),
 dict(id="title", at=[1180, 300], grains=14000, enter=dict(style="gather", t=7.1, takes=3.3, **{"from": "concert"}, swirl=150), exit=dict(style="leave", t=18.6, takes=2.4),
      lines=[dict(text="I’m Sorry,", font="serif-bold", size=150, colour="cream"), dict(text="Please Forgive Me", font="serif-bold-italic", size=150, colour="cream", leading=1.05),
             dict(rule=460, colour="gold", space=26, thick=2.0)]),
 *corner(1, 21.0, 26.4), *corner(2, 118.6, 124.6), *corner(3, 196.9, 202.6),
 dict(id="card", at=[960, 588], shadow=0.0, grow=0.01, enter=dict(style="rise", t=215.7, takes=2.4, far=30), exit=dict(style="up", t=400, takes=1),
      lines=[dict(text="HEALING CONCERT", font="sans-medium", size=48, track=0.31, colour="ink"),
             dict(text="The Words of Mother’s Love", font="serif-bold", size=78, colour="ink", space=20), dict(text="That Bring Peace", font="serif-bold-italic", size=78, colour="ink"),
             dict(rule=320, colour="ink", space=18), dict(text="LAS VEGAS", font="sans-medium", size=33, track=0.48, colour="ink", space=20)]),
]

cfg = dict(
 about="I'm Sorry, Please Forgive Me (Song 4), 234 seconds: 219 of music and the 15 second hold. Rain on a still lake before dawn. Every number here can be changed and the film re-rendered.",
 output=dict(size=[3840, 2160], fps=60, seconds=END, subframes=2, shutter=0.5, samples=4),
 world=dict(seed=4, lake_centre=FLAT, lake_radius=560.0, sun_turn=-9.0, moon_toward=[-0.22, 0.21, -0.9], moon_colour=[0.62, 0.74, 1.0],
            rain_count=18000, rain_gain=0.75, splash=0.5, sparks_each=5000, spark_gain=2.2, hearts_gain=0.98, glow_in_mist=1.4,
            heart_left=[1.0, 0.50, 0.10], heart_right=[1.0, 0.22, 0.30], earth_ball=[-1.7, -40.0, -158.0, 35.0], emblem_gain=1.65,
            clumps_near=30, clumps_far=46, blades=150, head_share=0.12, clear=2.8, reeds_until=30.0),
 shapes=dict(flat_centre=FLAT, flat_size=SIZE, centre=[FLAT[0], 17.0, FLAT[1]], emblem_height=24.0, lift_at=203.06, lift_takes=4.6, lift_spread=3.0,
             mark_at=210.5, mark_takes=2.2, mark_glow=0.4, card_at=212.1, card_takes=3.4, card=[960, 372, 312]),
 pools=pools, rings=rings, words=words, readings=readings,
 grade=dict(glow=0.07, glow_from=1.2, glow_spread=0.85, vignette=0.24, grain=0.006, contrast=0.2, saturation=1.08, tint=[1, 1, 1], peak=[1.0, 0.95, 0.86]),
 look=look, camera=cam)
json.dump(cfg, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print("keys:", len(cam), "camera,", len(look), "look,", len(words), "word blocks,", len(rings), "rings,", len(pools), "warm places")
