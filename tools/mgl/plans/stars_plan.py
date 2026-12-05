"""Makes tools/mgl/presets/stars.json: Song 1's whole timeline."""
import json, sys
def lin(h):
    h = h.lstrip("#"); return [round((int(h[i:i+2], 16) / 255) ** 2.2, 4) for i in (0, 2, 4)]

# ---------------- the look of the sky through the film
NIGHT = dict(sun_height=-9, sun=0.0, moon=0.5, night=1.0, dawn=0.0, haze=0.0032, sky_top=[0.003, 0.009, 0.034], sky_low=[0.023, 0.039, 0.11],
             shade=[0.03, 0.045, 0.11], sun_colour=[1.0, 0.62, 0.3], rays=0.0, stars=1.0, actors=1.0)
PRE = dict(NIGHT, sun_height=-6, moon=0.45, night=0.85, dawn=0.22, sky_top=[0.02, 0.035, 0.12], sky_low=[0.10, 0.08, 0.17], shade=[0.045, 0.06, 0.14])
RISE0 = dict(PRE, sun_height=-3.0, moon=0.38, night=0.6, dawn=0.6, sky_top=[0.035, 0.06, 0.19], sky_low=[0.22, 0.16, 0.22], shade=[0.06, 0.08, 0.18])
SUNUP = dict(sun_height=5.6, sun=1.0, moon=0.15, night=0.12, dawn=1.0, haze=0.0036, sky_top=[0.07, 0.13, 0.36], sky_low=[0.56, 0.45, 0.5],
             shade=[0.11, 0.16, 0.34], sun_colour=[1.0, 0.62, 0.3], rays=0.15, stars=1.0, actors=1.0)
PASTEL = dict(sun_height=6.0, sun=.79, moon=0.0, night=0.0, dawn=0.42, haze=0.0045, sky_top=[0.075, 0.17, 0.42], sky_low=[0.49, 0.30, 0.30],
              shade=[0.34, 0.42, 0.62], sun_colour=[1.0, 0.86, 0.68], rays=0.07, stars=1.0, actors=0.0)
levels = [(0, .25), (7.0, .25), (8.2, .62), (13.5, .62), (17.1, 1.0), (21, .45), (25.5, .4), (27.4, .8), (36, 1.0), (44, 1.0), (53, 1.0),
          (56.3, .45), (60.5, .45), (62.5, .85), (70.3, 1.0), (78, .8), (85.5, .45), (89.5, .6), (98.7, 1.0), (108, 1.0), (114.8, .2),
          (117.5, .08), (123.4, .08), (126.6, .6), (138.1, 1.0), (147.2, .5), (152, .8), (160.6, .85), (170, .7), (180, .5), (203, .4)]
skies = [(0, NIGHT), (118, NIGHT), (131, PRE), (147.5, RISE0), (161, SUNUP), (167.5, SUNUP), (178.5, PASTEL), (203, PASTEL)]
import bisect

# Light has to reach the cloud deck as well as the paper. Far blue-hour light
# recedes a little ahead of the close star at each hush, then the sky opens.
def sky_at(t):
    ts = [s[0] for s in skies]; i = max(bisect.bisect_right(ts, t) - 1, 0)
    if i >= len(skies) - 1: return dict(skies[-1][1])
    (t0, a), (t1, b) = skies[i], skies[i + 1]; u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u)
    mix = lambda x, y: [p + (q - p) * u for p, q in zip(x, y)] if isinstance(x, list) else x + (y - x) * u
    return {k: mix(a[k], b[k]) for k in a}
def lev_at(t):
    ts = [l[0] for l in levels]; i = max(bisect.bisect_right(ts, t) - 1, 0)
    if i >= len(levels) - 1: return levels[-1][1]
    (t0, a), (t1, b) = levels[i], levels[i + 1]; u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u); return a + (b - a) * u
times = sorted(set([l[0] for l in levels] + [s[0] for s in skies] + [174.5, 175.0, 177.6, 150, 154, 157.5, 164, 172]))
look = []
for t in times:
    k = sky_at(t); k["level"] = lev_at(t); k["t"] = t
    k["actors"] = 1.0 if t <= 175.0 else (0.0 if t >= 177.6 else 0.5)
    # The broad upper key and bounce come from different directions. Keeping the
    # near lamp independent leaves one warm fold visible in the deepest hush.
    night_share = 1.0 - min(1.0, k["dawn"])
    level = k["level"]
    moon_key = .08 + 1.30 * level ** 1.65
    ambient = .17 + .92 * level ** 1.4
    k["moon"] *= 1 + (moon_key - 1) * night_share
    k["night"] *= 1 + (ambient - 1) * night_share
    for channel in ("sky_top", "sky_low", "shade"):
        k[channel] = [round(v * (1 + (ambient - 1) * night_share), 5) for v in k[channel]]
    look.append(k)

# ---------------- the stars with a part to play
heroes = [
 dict(name="first", at=[2.2, 10.0, 6.0], size=1.5, paper=0, yaw=0.25, turn=0.03, tilt=0.06, lit=7.09),
 dict(name="second", at=[-7.0, 12.6, -10.0], size=1.35, paper=1, yaw=-0.2, turn=-0.03, tilt=-0.05),
 dict(name="g2", at=[6.5, 13.2, -40.0], size=1.3, paper=1, yaw=0.3, turn=0.03, tilt=0.04),
 dict(name="g3", at=[-8.0, 15.0, -72.0], size=1.4, paper=0, yaw=-0.3, turn=0.02, tilt=0.05),
 dict(name="pass", at=[1.9, 14.4, -87.0], size=2.2, paper=0, yaw=0.5, turn=0.06, tilt=0.08),
 dict(name="comp", at=[4.0, 13.5, -128.0], size=1.9, paper=9, yaw=-0.9, turn=0.035, tilt=0.05),
 dict(name="c2", at=[9.0, 16.0, -168.0], size=1.3, paper=9, yaw=0.2, turn=-0.03, tilt=0.03),
 dict(name="enc", at=[-3.0, 12.4, -262.0], size=1.7, paper=7, yaw=0.5, turn=0.03, tilt=0.05),
 dict(name="high", at=[-7.0, 30.0, -300.0], size=1.3, paper=7, yaw=0.1, turn=0.03, tilt=0.03),
]
comets = [
 dict(t=13.56, takes=1.66, **{"from": "first"}, to="second", paper=0, lift=[0, 3.2, 0]),
 dict(t=25.77, takes=1.7, **{"from": "second"}, to="g2", paper=1, lift=[0, 6, 0]),
 dict(t=32.24, takes=1.9, **{"from": "g2"}, to="g3", paper=1, lift=[0, 7, 0]),
 dict(t=46.75, takes=2.0, **{"from": "g3"}, to="pass", paper=0, lift=[0, 5, 0]),
 dict(t=60.1, takes=1.9, **{"from": "pass"}, to="comp", paper=9, lift=[0, 8, 0]),
 dict(t=72.8, takes=2.2, **{"from": "comp"}, to="c2", paper=9, lift=[0, 7, 0]),
 dict(t=120.4, takes=3.0, **{"from": "enc"}, to="high", paper=7, lift=[4, 9, 0], life=3.0),
 dict(t=131.52, takes=2.6, **{"from": "high"}, to=[0, 24, -372], paper=7, lift=[0, 10, 0], lights=False),
 dict(t=155.57, takes=2.6, **{"from": [-40, 12, -330]}, to=[0, 22, -374], paper=0, lift=[0, 14, 0], lights=False),
 dict(t=157.3, takes=2.4, **{"from": [40, 12, -330]}, to=[0, 22, -374], paper=1, lift=[0, 14, 0], lights=False),
]
waves = [
 dict(t=15.3, **{"from": "second"}, speed=20, reach=48, scatter=0.8, flash=0.9),
 dict(t=27.5, **{"from": "g2"}, speed=8, reach=38, scatter=1.0, flash=0.6),
 dict(t=35.93, **{"from": "g3"}, speed=24, reach=62, scatter=0.8, flash=0.9),
 dict(t=43.63, at=[0, 14, -92], speed=18, reach=70, scatter=0.8, flash=0.8),
 dict(t=52.95, at=[0, 12, -150], speed=30, reach=52, scatter=0.8, flash=1.0),
 dict(t=62.1, **{"from": "comp"}, speed=7, reach=20, scatter=0.8, flash=0.5),
 dict(t=70.26, **{"from": "comp"}, speed=22, reach=125, scatter=0.8, flash=1.0),
 dict(t=77.6, **{"from": "c2"}, speed=30, scatter=0.5, flash=0.7, reach=0),
 dict(t=89.56, at=[2, 13, -215], speed=10, reach=36, scatter=1.0, flash=0.5),
 dict(t=92.23, at=[0, 12, -235], speed=70, curve=0.82, scatter=1.6, flash=0.0),
 dict(t=101.71, at=[0, 10, -250], speed=90, scatter=0.5, flash=1.2, reach=0),
 dict(t=126.61, **{"from": "enc"}, speed=26, scatter=0.5, flash=0.8, reach=0),
 dict(t=138.13, at=[0, 14, -330], speed=60, scatter=0.5, flash=1.1, reach=0),
 dict(t=160.64, at=[0, 22, -374], speed=60, scatter=0.5, flash=1.3, reach=0),
 dict(t=181.43, at=[0, 22, -374], speed=50, scatter=0.5, flash=0.5, reach=0),
]
bursts = [
 dict(t=7.09, at="first", paper=0, speed=5, life=2.4, share=0.35),
 dict(t=15.22, at="second", paper=1, speed=7, life=2.6, share=0.6),
 dict(t=35.93, at="g3", paper=0, speed=10, life=3.0),
 dict(t=43.63, at=[1, 15, -70], paper=0, speed=12, life=3.0),
 dict(t=52.95, at=[0, 17, -128], paper=0, speed=14, life=3.2),
 dict(t=70.26, at="comp", paper=9, speed=11, life=3.0, share=0.5, gain=0.7),
 dict(t=101.71, at=[0, 22, -250], paper=0, speed=22, life=3.6),
 dict(t=101.9, at=[-22, 18, -262], paper=1, speed=16, life=3.4),
 dict(t=102.1, at=[24, 20, -268], paper=7, speed=16, life=3.4),
 dict(t=138.13, at=[0, 22, -330], paper=7, speed=16, life=3.4),
 dict(t=160.64, at=[0, 22, -374], paper=0, speed=24, life=4.0),
 dict(t=181.43, at=[0, 22, -374], paper=0, speed=16, life=4.0, gain=0.6),
]
hits = [[7.09, 1], [13.56, .6], [15.22, .8], [17.08, 1], [25.77, .6], [35.93, 1], [43.63, .9], [52.95, 1], [62.0, .5], [70.26, 1], [77.6, .5],
        [92.23, .6], [98.7, .7], [101.71, 1.2], [126.61, .6], [131.94, .5], [138.13, 1], [151.98, .6], [160.64, 1.2], [167.58, .6], [181.43, .8], [183.82, .6]]

# ---------------- the camera: one journey, nearly still in the lows, big moves at the climaxes
def K(t, pos, look, fov, focus, blur, exposure, roll=0):
    return dict(t=t, pos=pos, look=look, fov=fov, focus=focus, blur=blur, roll=roll, exposure=exposure)
cam = [
 K(0.0, [-3.2, 9.1, 24.8], [-2.8, 10.3, -10], 36, 19, 0.7, 1.0),
 K(7.1, [-2.4, 9.4, 22.2], [-2.4, 10.6, -10], 36, 17, 0.7, 1.0),
 K(13.5, [-0.4, 9.8, 15.6], [0.3, 10.3, 0], 33, 10.5, 0.9, 0.95),
 K(15.3, [-0.6, 10.5, 16.0], [-4.0, 11.6, -6], 34, 22, 0.6, 0.95),
 K(17.1, [0.0, 13.5, 21.0], [-3.0, 11.0, -30], 44, 34, 0.4, 0.9, -2),
 K(20.5, [-3.5, 13.8, 18.4], [-1.1, 11.85, -28], 38, 43, 0.42, 0.92),
 K(25.7, [1.8, 13.1, 16.7], [-1.4, 11.75, -28], 37, 42, 0.44, 0.95),
 K(30.0, [4.1, 12.95, 9.0], [-.8, 12.35, -30], 41, 35, 0.6, 0.92, 1.2),
 K(36.0, [5.0, 12.2, -14.0], [0.0, 12.5, -60], 42, 36, 0.45, 0.88),
 K(43.6, [3.0, 13.0, -38.0], [0.0, 13.5, -100], 42, 40, 0.45, 0.88, -2),
 K(50.0, [-2.0, 14.2, -76.0], [0.5, 13.5, -130], 40, 18, 0.8, 0.88),
 K(52.95, [-2.0, 19.0, -97.0], [0.0, 12.0, -170], 48, 50, 0.35, 0.85, 2),
 K(56.3, [-1.5, 18.6, -104.0], [2.0, 13.0, -140], 46, 40, 0.4, 0.92),
 K(60.5, [-2.2, 17.6, -107.0], [3.0, 13.2, -132], 44, 30, 0.5, 0.95),
 K(66.0, [-5.5, 14.6, -121.0], [4.0, 13.3, -129.8], 34, 11.5, 1.1, 0.9),
 K(70.26, [-4.5, 13.7, -130.0], [4.3, 13.3, -129.6], 34, 8.8, 1.2, 0.86, 3),
 K(74.0, [-3.0, 14.6, -140.0], [12.0, 13.0, -152], 38, 22, 0.6, 0.88),
 K(77.6, [0.0, 15.0, -152.0], [4.0, 12.5, -215], 40, 40, 0.45, 0.9, -2),
 K(82.0, [1.0, 15.0, -166.0], [2.0, 12.0, -230], 40, 40, 0.45, 0.92),
 K(85.5, [1.5, 14.7, -172.0], [1.5, 12.2, -240], 40, 40, 0.45, 0.95),
 K(89.5, [1.5, 14.8, -175.0], [1.0, 12.4, -245], 40, 40, 0.45, 0.95),
 K(92.2, [1.0, 15.5, -181.0], [0.0, 13.0, -250], 41, 45, 0.4, 0.92),
 K(98.7, [0.0, 19.0, -196.0], [0.0, 10.0, -290], 46, 60, 0.3, 0.85, 2),
 K(101.71, [0.0, 30.0, -214.0], [0.0, 6.0, -310], 50, 70, 0.25, 0.8),
 K(105.0, [-2.0, 34.0, -230.0], [0.0, 5.0, -325], 50, 70, 0.25, 0.8, -2),
 K(108.0, [-1.0, 33.0, -240.0], [0.0, 5.0, -330], 50, 70, 0.25, 0.8, -1),
 K(111.3, [0.5, 25.0, -243.5], [-1.5, 9.0, -290], 44, 45, 0.4, 0.88),
 K(114.8, [1.6, 16.3, -245.8], [-3.0, 12.3, -262], 37, 20, 0.8, 0.9),
 K(118.5, [1.55, 15.7, -246.8], [-3.0, 12.4, -262], 36, 17.5, 0.9, 0.9),
 K(124.5, [1.3, 14.7, -248.5], [-3.0, 12.6, -262], 35, 15.5, 1.0, 0.9),
 K(131.5, [3.0, 14.0, -262.0], [0.0, 14.0, -330], 40, 40, 0.45, 0.95, 2),
 K(138.13, [2.0, 20.0, -282.0], [0.0, 13.0, -380], 46, 60, 0.3, 0.88),
 K(147.2, [0.5, 18.0, -288.0], [0.0, 16.0, -374], 42, 60, 0.35, 0.9),
 K(152.0, [-5.0, 14.5, -293.0], [0.0, 19.0, -374], 42, 70, 0.35, 0.8),
 K(156.5, [-3.6, 14.4, -302.5], [0.0, 21.0, -374], 41, 68, 0.35, 0.7, -2),
 K(160.64, [0.0, 16.0, -312.0], [0.0, 22.0, -374], 40, 62, 0.35, 0.6),
 K(164.0, [1.5, 16.6, -316.0], [0.0, 22.0, -374], 40, 58, 0.35, 0.6, 1),
 K(167.5, [1.0, 16.8, -319.0], [0.0, 22.0, -374], 40, 55, 0.35, 0.62),
 K(178.0, [0.0, 16.8, -322.0], [0.0, 21.5, -374], 40, 52, 0.35, 0.74),
 K(186.0, [0.0, 17.2, -324.0], [0.0, 17.0, -374], 41, 50, 0.35, 0.74),
 K(203.0, [0.0, 17.5, -327.5], [0.0, 16.6, -374], 41, 47, 0.35, 0.74),
]

# ---------------- the words
W = "The Words of Mother’s Love That Bring Peace"
def corner(i, t0, t1):
    return [dict(id=f"corner{i}a", at=[70, 890], align="left", shadow=0.0, grow=0.0, enter=dict(style="write", t=t0, takes=1.2), exit=dict(style="wipe", t=t1, takes=1.0),
                 lines=[dict(picture="emblem", height=110)]),
            dict(id=f"corner{i}b", at=[258, 908], align="left", grow=0.0, enter=dict(style="write", t=t0 + 0.3, takes=1.6), exit=dict(style="wipe", t=t1, takes=1.0),
                 lines=[dict(text="All You Stars of Zion", font="serif", size=44, colour="white"), dict(text=W, font="serif-italic", size=25, colour="white", space=2)])]
words = [
 dict(id="concert", at=[960, 262], grow=0.02, enter=dict(style="write", t=0.5, takes=2.2, step=0.35), exit=dict(style="to", t=7.1, takes=0.8), glint="gold",
      lines=[dict(picture="emblem", height=176), dict(text="HEALING CONCERT", font="sans-medium", size=40, track=0.36, colour="gold", space=30),
             dict(text="The Words of Mother’s Love", font="serif", size=74, colour="cream", space=22), dict(text="That Bring Peace", font="serif-italic", size=74, colour="cream"),
             dict(rule=300, colour="gold", space=18), dict(text="LAS VEGAS", font="sans", size=24, track=0.6, colour="cream", space=20)]),
 dict(id="title", at=[960, 330], grains=14000, enter=dict(style="gather", t=7.1, takes=3.3, **{"from": "concert"}, swirl=150), exit=dict(style="leave", t=18.4, takes=2.4),
      lines=[dict(text="All You Stars", font="serif-bold", size=164, colour="cream"), dict(text="of Zion", font="serif-bold-italic", size=164, colour="cream", leading=1.05),
             dict(rule=460, colour="gold", space=26, thick=2.0)]),
 # Each complete thought has its own mist location and a settled reading hold.
 dict(id="greeting", inscription=True, at=[957, 678], depth=36, enter=dict(style="write", t=20.9, takes=1.12, far=13), exit=dict(style="up", t=26.31, takes=0.3, far=12), lines=[dict(text="GREETING", font="sans-medium", size=48, track=0.2, colour="greeting"), dict(text="How are you?", font="serif-bold-italic", size=122, colour="cream", space=12)], glint="greeting"),
 dict(id="greetingMeaning", inscription=True, at=[876, 728], depth=42, enter=dict(style="rise", t=28.15, takes=0.48, far=13), exit=dict(style="up", t=33.4, takes=0.3, far=12), lines=[dict(text="The first phrase to peace.", font="serif", size=75, colour="cream")]),
 dict(id="greetingNeighbor", inscription=True, at=[978, 718], depth=44, enter=dict(style="rise", t=34.04, takes=0.48, far=13), exit=dict(style="up", t=39.3, takes=0.3, far=12), lines=[dict(text="The neighbor you meet in the elevator,", font="serif", size=68, colour="cream"), dict(text="the friend you pass in the hallway,", font="serif-bold-italic", size=68, colour="cream")]),
 dict(id="greetingNeighborhood", inscription=True, at=[1050, 699], depth=48, enter=dict(style="rise", t=39.87, takes=0.48, far=13), exit=dict(style="up", t=45.13, takes=0.3, far=12), lines=[dict(text="the grateful people who take care", font="serif", size=68, colour="cream"), dict(text="of and protect the neighborhood…", font="serif-bold-italic", size=68, colour="cream")]),
 dict(id="greetingHello", inscription=True, at=[887, 752], depth=44, enter=dict(style="rise", t=45.68, takes=0.48, far=13), exit=dict(style="up", t=51.16, takes=0.3, far=12), lines=[dict(text="Greet those you see every day", font="serif", size=67, colour="cream"), dict(text="or pass by casually with a hearfelt hello.", font="serif-bold-italic", size=67, colour="cream")]),
 dict(id="compliment", inscription=True, at=[835, 707], depth=50, enter=dict(style="rise", t=51.83, takes=0.5, far=16), exit=dict(style="up", t=56.61, takes=0.3, far=12), lines=[dict(text="COMPLIMENT", font="sans-medium", size=63, colour="compliment")], glint="compliment"),
 dict(id="complimentFirst", inscription=True, at=[810, 709], depth=43, enter=dict(style="write", t=57.08, takes=0.64, far=16), exit=dict(style="up", t=61.89, takes=0.3, far=12), lines=[dict(text="You’re amazing.", font="serif-bold-italic", size=112, colour="cream")], glint="compliment"),
 dict(id="complimentReply", inscription=True, at=[1048, 847], depth=34, enter=dict(style="rise", t=63.2, takes=0.52, far=16), exit=dict(style="up", t=68.5, takes=0.3, far=12), lines=[dict(text="You’re doing great!", font="serif-bold-italic", size=100, colour="cream")], glint="compliment"),
 dict(id="complimentMeaning", inscription=True, at=[754, 813], depth=44, enter=dict(style="rise", t=69.05, takes=0.48, far=13), exit=dict(style="up", t=74.28, takes=0.3, far=12), lines=[dict(text="Warm compliments bring", font="serif", size=72, colour="cream"), dict(text="happiness to both sides", font="serif-bold-italic", size=72, colour="cream")]),
 dict(id="complimentEffort", inscription=True, at=[852, 812], depth=43, enter=dict(style="rise", t=75.02, takes=0.48, far=13), exit=dict(style="up", t=80.51, takes=0.3, far=12), lines=[dict(text="Affirm others’ efforts and growth", font="serif", size=68, colour="cream"), dict(text="with heartfelt praise.", font="serif-bold-italic", size=68, colour="cream")]),
 dict(id="complimentHearts", inscription=True, at=[1020, 818], depth=46, enter=dict(style="rise", t=81.22, takes=0.48, far=13), exit=dict(style="up", t=87.41, takes=0.3, far=12), lines=[dict(text="Sometimes one kind word is enough", font="serif", size=73, colour="cream"), dict(text="to warm two hearts at once.", font="serif-bold-italic", size=73, colour="cream")]),
 dict(id="encouragement", inscription=True, at=[807, 715], depth=50, enter=dict(style="rise", t=109.05, takes=0.52, far=16), exit=dict(style="up", t=113.84, takes=0.3, far=12), lines=[dict(text="ENCOURAGEMENT", font="sans-medium", size=60, colour="encouragement")], glint="encouragement"),
 dict(id="encouragementFirst", inscription=True, at=[853, 807], depth=39, enter=dict(style="write", t=114.35, takes=0.76, far=16), exit=dict(style="up", t=119.68, takes=0.3, far=12), lines=[dict(text="I'll pray (or root) for you.", font="serif-bold-italic", size=87, colour="cream")], glint="encouragement"),
 dict(id="encouragementReply", inscription=True, at=[1002, 887], depth=33, enter=dict(style="rise", t=123.57, takes=0.58, far=16), exit=dict(style="up", t=128.56, takes=0.3, far=12), lines=[dict(text="Everything will go well.", font="serif-bold-italic", size=89, colour="cream")], glint="encouragement"),
 dict(id="encouragementMeaning", inscription=True, at=[1306, 800], depth=44, enter=dict(style="rise", t=129.12, takes=0.48, far=13), exit=dict(style="up", t=134.3, takes=0.3, far=12), lines=[dict(text="Offer sincere support", font="serif", size=71, colour="cream"), dict(text="and encouragement", font="serif-bold-italic", size=72, colour="cream")]),
 dict(id="encouragementSupport", inscription=True, at=[915, 818], depth=46, enter=dict(style="rise", t=134.95, takes=0.48, far=13), exit=dict(style="up", t=140.35, takes=0.3, far=12), lines=[dict(text="Knowing that there are people", font="serif", size=70, colour="cream"), dict(text="who support and cheer me on", font="serif-bold-italic", size=70, colour="cream")]),
 dict(id="encouragementStrength", inscription=True, at=[1010, 879], depth=52, enter=dict(style="rise", t=140.95, takes=0.48, far=13), exit=dict(style="up", t=146.22, takes=0.3, far=12), lines=[dict(text="gives me strength in any situation.", font="serif", size=73, colour="cream")]),
 dict(id="encouragementSend", inscription=True, at=[891, 831], depth=44, enter=dict(style="rise", t=146.85, takes=0.48, far=13), exit=dict(style="up", t=152.25, takes=0.3, far=12), lines=[dict(text="Please send your heartfelt support", font="serif", size=68, colour="cream"), dict(text="and encouragement to those who", font="serif-bold-italic", size=68, colour="cream")]),
 dict(id="encouragementDifficult", inscription=True, at=[940, 888], depth=49, enter=dict(style="rise", t=152.88, takes=0.48, far=13), exit=dict(style="up", t=158.22, takes=0.3, far=12), lines=[dict(text="are going through a difficult situation.", font="serif", size=72, colour="cream")]),
 *corner(1, 12.5, 18.2), *corner(2, 90.2, 96.4), *corner(3, 164.8, 171.0),
 dict(id="card", at=[960, 612], shadow=0.0, grow=0.01, enter=dict(style="rise", t=183.4, takes=2.6, far=30), exit=dict(style="up", t=400, takes=1),
      lines=[dict(text="HEALING CONCERT", font="sans-medium", size=42, track=0.36, colour="cream"),
             dict(text="The Words of Mother’s Love", font="serif-bold", size=78, colour="cream", space=20), dict(text="That Bring Peace", font="serif-bold-italic", size=78, colour="cream"),
             dict(rule=320, colour="gold", space=18), dict(text="LAS VEGAS", font="sans-medium", size=25, track=0.6, colour="cream", space=20)]),
]

# Follow a greeting as it moves through the community. The camera passes each
# group in world space; at the two silences one pair occupies the clear sky.
def neighbour(shape, foot, size, facing, seed, visible, actions, colour):
    return dict(shape=shape, foot=foot, size=size, facing=facing, seed=seed,
                visible=visible, actions=actions, colour=colour)

rose = [1.0, .31, .22]
champagne = [1.0, .70, .37]
moonstone = [.43, .65, 1.0]
amethyst = [.66, .43, 1.0]
cast = [
    neighbour("woman", [12.0,6.6,-13.0], 7.2, -47, 3, [-2,17.8],
              [[2,11,"look_up",{"amount":24}],[8,16,"offer",{"side":"R"}]], champagne),
    neighbour("woman", [-8.8,6.8,-23.0], 10.4, 55, 17, [15.9,35.3],
              [[18,22,"lean_in",{"side":"L"}],[21.4,26.7,"wave",{"side":"L","fingers":"spread","period":1.7}],
               [27.1,34.0,"hand_on_heart",{"side":"R"}]], rose),
    neighbour("man", [5.8,6.7,-26.8], 10.8, -49, 29, [17.1,35.2],
              [[20,25.5,"listen",{"side":"R"}],[26.57,31.2,"wave",{"side":"R","period":1.8}],
               [31.0,34.7,"nod",{}]], champagne),
    neighbour("man", [9.5,7.8,-96.0], 8.6, -42, 31, [32,54.3],
              [[34,42,"look_up",{"amount":22}],[41,52,"raise_hand",{"side":"R","ease":2.0}]], rose),
    neighbour("woman", [14.6,11.3,-132.4], 5.1, 42, 39, [52.0,78.0],
              [[54,63,"listen",{"side":"L"}],[63,74,"clap",{"height":.46,"period":1.35}]], moonstone),
    neighbour("man", [16.7,11.65,-126.5], 5.3, -67, 46, [52.9,77.8],
              [[55,63,"look_up",{}],[64.5,75.4,"hand_on_heart",{"side":"R"}]], champagne),
    neighbour("woman", [-7.,7.8,-202.0], 7.5, 28, 53, [74,94],
              [[76,86,"open_arms",{}],[86,93,"look_up",{}]], moonstone),
    neighbour("man", [7.8,8.1,-241.0], 7.2, -43, 61, [89,112.5],
              [[92,102,"raise_hand",{"side":"L"}],[100,110,"open_arms",{}]], champagne),
    neighbour("woman", [-8.0,8.6,-266.0], 7.3, 56, 71, [108.4,133.6],
              [[111,119,"open_arms",{}],[119,129.5,"pray",{}],[129,133,"look_up",{}]], amethyst),
    neighbour("man", [1.4,8.3,-269.6], 7.6, -58, 73, [109.7,133.7],
              [[112,120,"lean_in",{}],[119.4,129.4,"hand_on_heart",{"side":"R"}]], champagne),
    neighbour("woman", [17.9,8.1,-326.0], 7.1, -45, 79, [129,151.9],
              [[132,143,"open_arms",{}],[143,150,"look_up",{}]], amethyst),
    neighbour("woman", [-11.,8.8,-349.], 6.0, 152, 83, [148.0,176.2],
              [[150,159,"look_up",{"amount":25}],[158,174,"open_arms",{}]], rose),
    neighbour("man", [12.4,8.2,-350.], 6.3, -151, 89, [149.6,177.0],
              [[152,162,"look_up",{}],[160,174,"raise_hand",{"side":"L"}]], champagne),
]

cfg = dict(
 about="All You Stars of Zion (Song 1), 203 seconds: 188 of music and the 15 second hold. Every number here can be changed and the film re-rendered.",
 output=dict(size=[3840, 2160], fps=60, seconds=203.0, subframes=2, shutter=0.5, samples=4),
 field=dict(seed=11, count=2600, half_width=110, z_near=40, z_far=-560, low=3.5, high=34, sizes=[0.55, 1.7], clear=4.5, cream_share=0.58,
            far_count=30000, far_half_width=900, far_z=-2400, far_high=120, dust=9000),
 sky=dict(thick=0.55, lamp=1.3, sun_turn=0, moon_toward=[-0.45, 0.62, 0.45], moon_colour=[0.55, 0.68, 1.0], halo=0.5, far=1.0, dust_colour=[1.0, 0.75, 0.4], dust=1.0),
 shapes=dict(centre=[0, 22, -374], count=640, ahead_of=-300, heart_height=31, emblem_height=21, band=1.0, heart_at=152.0, heart_takes=6.0, heart_spread=2.4,
             emblem_at=167.3, emblem_takes=5.6, emblem_spread=1.6, star_size=0.95, emblem_star=0.5, face=0.0,
             mark_at=174.0, mark_takes=2.4, mark_glow=0.5, card_at=178.0, card_takes=6.6, card=[960, 392, 320]),
 neighbours=cast,
 heroes=heroes, comets=comets, waves=waves, bursts=bursts, hits=hits, words=words,
 grade=dict(glow=0.055, glow_from=1.2, glow_spread=0.85, vignette=0.24, grain=0.006, contrast=0.2, saturation=1.04, tint=[1, 1, 1], peak=[1.0, 0.95, 0.86]),
 look=look, camera=cam)
json.dump(cfg, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print("keys:", len(cam), "camera,", len(look), "look,", len(words), "word blocks")
