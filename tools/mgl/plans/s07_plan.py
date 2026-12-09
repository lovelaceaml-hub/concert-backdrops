"""Makes tools/mgl/presets/s07.json: Song 7's whole timeline (May No One Ever Feel Lonely).

The music's times come from the recording's measured beats and loudness (work/sync/s07): the quiet opening to 13.7,
the first soft entry at 13.68, the voices at 26.02, the first lift at 52.9, a soft stretch from 76, the second lift at
109.04 and 112.14, the hush from 136.7 to 158 (quietest at 144.7), the build from 158.3, the last lift from 176.8 and
182.9 (loudest at 216 to 221), the ending from 224 and the last note fading by 246.5. Then the 15 second hold.
"""
import bisect, json, sys

# ---------------- the look of the lake through the film: dusk, blue hour, night, and at the end a peach and lapis dawn
DUSK = dict(sky_top=[0.010, 0.024, 0.10], sky_low=[0.045, 0.048, 0.12], glow=[1.0, 0.50, 0.14], glow_amount=0.9, cloud=[0.045, 0.036, 0.085],
            hill=[0.012, 0.012, 0.030], haze_colour=[0.15, 0.095, 0.085], haze=0.0045, water=[0.006, 0.012, 0.028], night=0.35, ambient=1.0,
            pool=1.0, ripple=0.62, far=1.0, globe=0.0)
BLUE = dict(DUSK, sky_top=[0.007, 0.018, 0.085], sky_low=[0.030, 0.040, 0.11], glow=[0.95, 0.40, 0.20], glow_amount=0.55, cloud=[0.03, 0.03, 0.08],
            hill=[0.010, 0.013, 0.036], haze_colour=[0.06, 0.055, 0.095], water=[0.005, 0.011, 0.028], night=0.7, ambient=0.9)
NIGHT = dict(BLUE, sky_top=[0.004, 0.010, 0.050], sky_low=[0.014, 0.024, 0.075], glow=[0.42, 0.26, 0.42], glow_amount=0.22, cloud=[0.015, 0.02, 0.06],
             hill=[0.006, 0.009, 0.026], haze_colour=[0.016, 0.022, 0.055], water=[0.0035, 0.008, 0.021], night=1.0, ambient=0.85, haze=0.004)
HUSH = dict(NIGHT, glow_amount=0.12, ambient=0.7, sky_low=[0.010, 0.018, 0.060], haze_colour=[0.011, 0.016, 0.042], water=[0.0025, 0.006, 0.016])
FIRST = dict(NIGHT, sky_top=[0.02, 0.04, 0.13], sky_low=[0.12, 0.10, 0.17], glow=[1.0, 0.55, 0.36], glow_amount=0.5, cloud=[0.08, 0.07, 0.14],
             hill=[0.03, 0.035, 0.08], haze_colour=[0.12, 0.10, 0.15], water=[0.012, 0.022, 0.05], night=0.6, ambient=1.0)
PEAK = dict(NIGHT, water=[0.024, 0.065, 0.132], pool=2.60, far=1.14, ambient=1.08,
            sky_low=[0.092, 0.045, 0.098], glow=[1.0, 0.45, 0.22], glow_amount=0.48)
DAWN = dict(FIRST, sky_top=[0.050, 0.185, 0.42], sky_low=[0.55, 0.245, 0.18],
            cloud=[0.55, 0.29, 0.29], hill=[0.042, 0.060, 0.145], haze_colour=[0.235, 0.13, 0.17],
            haze=0.0028, water=[0.042, 0.115, 0.205], night=0.04, ambient=1.16,
            pool=0.68, ripple=0.84, far=0.56, glow_amount=0.78)
skies = [(0, DUSK), (30, DUSK), (62, BLUE), (100, BLUE), (128, NIGHT), (138, HUSH), (156, HUSH), (178, NIGHT), (208, PEAK), (224.5, PEAK), (230, FIRST),
         (239, DAWN), (262, DAWN)]
# how strongly the flames burn: low in the hushes, full at the lifts, most at the last
levels = [(0, .50), (13.7, .55), (25.5, .62), (26.3, .85), (44, .8), (52.9, .85), (54.5, 1.0), (72, 1.0), (78, .55), (84.5, .5), (100, .6),
          (109, .7), (112.2, 1.0), (133, 1.0), (138, .34), (141, .26), (149, .26), (156, .36), (164.5, .55), (176.8, .8), (183, 1.0), (208, 1.0),
          (217.4, 1.42), (224, 1.0), (232, .9), (240, .62), (262, .55)]
globes = [(0, 0.0), (229, 0.0), (233.5, 0.9), (237.5, 0.8), (242, 0.0), (262, 0.0)]

def at(table, t):
    ts = [s[0] for s in table]; i = max(bisect.bisect_right(ts, t) - 1, 0)
    if i >= len(table) - 1: return table[-1][1]
    (t0, a), (t1, b) = table[i], table[i + 1]; u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u)
    mix = lambda x, y: [p + (q - p) * u for p, q in zip(x, y)] if isinstance(x, list) else x + (y - x) * u
    return {k: mix(a[k], b[k]) for k in a} if isinstance(a, dict) else mix(a, b)

times = sorted(set([s[0] for s in skies] + [l[0] for l in levels] + [g[0] for g in globes] + [46, 81, 114, 147, 190, 200, 227, 234.5, 236.5, 245, 250]))
look = []
for t in times:
    k = dict(at(skies, t)); k["level"] = at(levels, t); k["globe"] = at(globes, t); k["t"] = t
    look.append(k)

# ---------------- the lanterns with a part to play. Paper: 0 cream, 1 Greeting, 2 Consideration, 3 Respect, 4 Concession
def H(t, x, z, yaw, glow, show=1.0):
    return dict(t=t, at=[x, z], yaw=yaw, glow=glow, show=show)
heroes = [
 # the one alone, and the one that finds it
 dict(name="first", paper=0, size=1.0, joins=True, keys=[H(0, 0.6, -2.0, 0.35, 1.25), H(13.7, 0.7, -2.5, 0.42, 1.25), H(25.6, 0.9, -3.2, 0.5, 1.3),
      H(26.4, 0.9, -3.25, 0.5, 2.0), H(31, 0.95, -3.6, 0.55, 1.5), H(47, 1.4, -6.0, 0.7, 1.3), H(120, 2.4, -11.0, 1.2, 1.0), H(262, 2.4, -11.0, 2.0, 1.0)]),
 dict(name="second", paper=1, size=0.95, joins=True, keys=[H(0, 17.0, -50.0, -0.6, 0.0, 0.0), H(12.8, 17.0, -50.0, -0.6, 0.0, 0.0), H(14.6, 15.4, -44.5, -0.6, 1.0),
      H(19, 8.6, -20.5, -0.4, 1.1), H(23, 4.3, -8.6, -0.2, 1.2), H(26.02, 2.50, -3.75, -0.05, 1.3), H(26.5, 2.48, -3.74, -0.05, 2.0),
      H(31, 2.52, -4.1, 0.05, 1.5), H(47, 3.0, -6.5, 0.3, 1.3), H(120, 4.1, -11.4, 0.9, 1.0), H(262, 4.1, -11.4, 1.6, 1.0)]),
 # the one with no flame, and the one that offers its own
 dict(name="dark", paper=0, size=1.0, joins=False, keys=[H(0, -16.0, -95.0, 0.2, 0.0, 0.0), H(27, -16.0, -95.0, 0.2, 0.0, 0.0), H(30, -15.2, -92.0, 0.2, 0.0), H(40, -6.5, -47.0, 0.6, 0.0), H(47, -2.3, -27.6, 0.85, 0.0), H(52.5, -2.0, -26.0, 1.0, 0.0), H(53.5, -2.0, -26.0, 1.0, 1.9),
      H(58, -2.0, -26.2, 1.05, 1.3), H(262, -2.0, -27.0, 1.6, 1.0)]),
 dict(name="giver", paper=2, size=1.0, joins=False, keys=[H(0, 11.0, -72.0, 0.2, 0.0, 0.0), H(30, 11.0, -72.0, 0.2, 0.0, 0.0), H(32, 10.6, -70.0, 0.2, 1.0),
      H(44, 3.2, -37.0, 0.4, 1.1), H(50, 0.3, -27.9, 0.6, 1.2), H(52.9, -0.40, -26.5, 0.7, 1.3), H(54, -0.40, -26.5, 0.7, 1.8),
      H(60, -0.42, -26.8, 0.8, 1.3), H(262, -0.42, -27.6, 1.4, 1.0)]),
 # the one the others gather round to listen to
 dict(name="heard", paper=3, size=1.1, joins=False, keys=[H(0, 2.0, -108.0, 0.4, 0.0, 0.0), H(40, 2.0, -108.0, 0.4, 0.0, 0.0), H(46, 2.0, -108.0, 0.4, 1.0),
      H(84.5, 2.0, -108.0, 0.6, 1.2), H(112.1, 2.0, -108.0, 0.9, 1.3), H(112.6, 2.0, -108.0, 0.9, 2.0), H(120, 2.0, -108.0, 1.0, 1.3), H(262, 2.0, -108.0, 1.6, 1.0)]),
 # the one that turns aside at the narrow place, and the one it lets pass
 dict(name="yields", paper=4, size=1.0, joins=True, keys=[H(0, -9.0, -183.5, 0.9, 0.0, 0.0), H(100, -9.0, -183.5, 0.9, 0.0, 0.0), H(106, -9.0, -183.5, 0.9, 1.0),
      H(136, -6.6, -186.6, 0.9, 1.2), H(141, -4.1, -189.2, 0.85, 1.3), H(145.2, -2.4, -191.3, 0.8, 1.35), H(148.6, -3.1, -190.6, 1.5, 1.6),
      H(152.2, -2.9, -190.9, 1.55, 1.35), H(156, -1.4, -193.2, 1.0, 1.3), H(160, -0.2, -197.4, 0.8, 1.25), H(166, -0.5, -205.0, 0.8, 1.1), H(262, -0.5, -206.0, 1.4, 1.0)]),
 dict(name="passes", paper=0, size=0.95, joins=True, keys=[H(0, 9.5, -182.0, -0.5, 0.0, 0.0), H(100, 9.5, -182.0, -0.5, 0.0, 0.0), H(106, 9.5, -182.0, -0.5, 1.0),
      H(136, 5.9, -186.2, -0.5, 1.1), H(141, 3.3, -189.2, -0.45, 1.2), H(145.2, 2.3, -190.8, -0.4, 1.25), H(148.6, 0.75, -193.3, -0.2, 1.3),
      H(152.2, -0.05, -197.4, 0.0, 1.3), H(156, 0.25, -202.5, 0.1, 1.2), H(162, 0.9, -209.0, 0.3, 1.1), H(262, 0.9, -210.0, 0.9, 1.0)]),
]
import math
ring = [dict(at=[2.0 + 4.3 * math.cos(a), -108.0 + 4.3 * math.sin(a)], paper=[3, 0, 3, 1, 0, 3, 2, 0, 4][i], size=0.9, arrive=62 + 2.4 * i, takes=34,
             **{"from": [70 * math.cos(a + 0.5), -40 + 60 * math.sin(a + 0.5) - 30]})
        for i, a in enumerate([k * 2 * math.pi / 9 + 0.3 for k in range(9)])]
keep_out = [[-6.5, -47.0, 3.0], [-15.0, -92.0, 3.0], [1.5, -4.5, 9.0], [-1.4, -26.5, 7.0], [2.0, -108.0, 9.5], [0.0, -193.0, 13.0], [0.0, -203.0, 8.0], [17.0, -50.0, 3.0], [11.0, -72.0, 3.0]]
# the light is passed on (a share of the lanterns come with no flame), and rings of brightness travel over the water
waves = [
 dict(t=53.2, **{"from": "dark"}, speed=11, reach=150, scatter=1.2, flash=0.8),
 dict(t=62.9, at=[0, -60], speed=14, reach=120, scatter=1.0, flash=0.6),
 dict(t=112.3, **{"from": "heard"}, speed=13, scatter=1.0, flash=0.9),
 dict(t=121.4, at=[0, -150], speed=22, scatter=0.8, flash=0.7),
 dict(t=182.94, at=[0, -292], speed=26, scatter=0.8, flash=0.7),
 dict(t=208.14, at=[0, -292], speed=18, scatter=0.5, flash=0.8, lights=False),
 # The welcome is answered in the two lobes of the great heart at the recording's crest.
 dict(t=217.36, at=[-13, -301], speed=12, scatter=0.5, flash=1.6, lights=False),
 dict(t=218.20, at=[13, -301], speed=12, scatter=0.5, flash=1.4, lights=False),
 dict(t=221.86, at=[0, -275], speed=15, scatter=0.5, flash=0.85, lights=False),
 dict(t=225.06, at=[0, -292], speed=16, scatter=0.5, flash=0.6, lights=False),
]
comets = [dict(t=51.9, takes=1.1, **{"from": "giver"}, to="dark", paper=2, height=0.62, lift=0.55, life=1.8, spread=0.22)]
bursts = [
 dict(t=26.1, at=[1.7, -3.5], paper=0, speed=1.6, life=5.0, share=0.5, height=0.8),
 dict(t=26.3, at=[1.7, -3.5], paper=1, speed=2.4, life=5.5, share=0.5, height=0.6),
 dict(t=53.0, at="dark", paper=2, speed=2.0, life=4.5, share=0.6, height=0.7),
 dict(t=112.3, at="heard", paper=3, speed=3.0, life=5.0, share=0.8, height=0.8),
 dict(t=148.8, at="yields", paper=4, speed=1.2, life=4.0, share=0.25, height=0.7),
]
hits = [[26.02, .9], [35.26, .4], [44.48, .5], [52.9, 1.0], [56.78, .5], [62.9, .7], [69.06, .5], [75.26, .4], [102.92, .4], [112.14, 1.0],
        [118.32, .5], [124.5, .6], [130.62, .6], [176.76, .6], [182.94, 1.0], [189.06, .5], [195.92, .6], [202.0, .6], [208.14, .8], [212.94, .6],
        [217.36, 1.1], [221.86, .7], [225.06, .5]]

# ---------------- the shore: reeds near the lens and along the way, and the two rocks of the narrow place
reeds = [
 dict(at=[-6.3, 5.0], radius=1.5, count=110, height=2.3), dict(at=[-9.5, -1.5], radius=2.6, count=150, height=2.6),
 dict(at=[5.6, 4.6], radius=1.1, count=60, height=1.9), dict(at=[-17, -16], radius=4.5, count=220, height=2.6, long=1.6),
 dict(at=[15, -22], radius=3.2, count=130, height=2.4), dict(at=[-13, -44], radius=3.0, count=110, height=2.4),
 dict(at=[-14, -100], radius=4.0, count=170, height=2.5, long=1.5), dict(at=[13, -122], radius=3.2, count=120, height=2.4),
 dict(at=[-5.6, -197.6], radius=2.0, count=170, height=2.3, long=1.2), dict(at=[5.3, -199.2], radius=1.9, count=150, height=2.4, long=1.2),
 dict(at=[-9.5, -201.0], radius=2.6, count=120, height=2.6), dict(at=[9.8, -203.5], radius=2.4, count=110, height=2.5),
 dict(at=[-36, -70], radius=9, count=260, height=2.8, long=2.0), dict(at=[34, -150], radius=8, count=220, height=2.8, long=2.0),
]
rocks = [dict(at=[-5.0, -197.0], radius=3.1, height=1.25, long=1.25), dict(at=[5.0, -198.6], radius=2.9, height=1.05, long=1.2),
         dict(at=[-9.3, -200.2], radius=2.2, height=0.7), dict(at=[9.4, -202.5], radius=2.0, height=0.6), dict(at=[-9.0, -0.5], radius=1.6, height=0.45)]

# ---------------- the camera: one journey, nearly still in the hushes, big eased moves at the lifts
def K(t, pos, look, fov, focus, blur, exposure, roll=0):
    return dict(t=t, pos=pos, look=look, fov=fov, focus=focus, blur=blur, roll=roll, exposure=exposure)
cam = [
 K(0.0, [-2.4, 1.15, 9.6], [-1.7, -0.75, -2.0], 34, 11.9, 0.9, 1.0),
 K(7.44, [-2.2, 1.18, 8.6], [-1.6, -0.70, -2.2], 34, 11.0, 0.9, 1.0),
 K(13.68, [-1.8, 1.22, 7.2], [-1.1, -0.50, -2.5], 34, 9.9, 0.95, 1.0),
 K(20.0, [-1.2, 1.25, 5.8], [-0.4, -0.30, -3.0], 35, 8.9, 1.0, 1.0),
 K(26.02, [-0.8, 1.25, 4.8], [0.1, -0.05, -3.3], 36, 8.3, 1.0, 0.95),
 K(32.2, [-1.9, 1.5, 5.4], [-0.1, 0.5, -4.0], 38, 9.8, 0.9, 0.95),
 K(41.4, [-3.7, 2.5, 4.6], [-0.3, 0.4, -9.0], 40, 12.5, 0.8, 0.95),
 K(47.54, [-4.9, 2.6, -5.5], [-3.2, 0.5, -26.0], 40, 20.0, 0.7, 0.95),
 K(52.9, [-5.2, 1.7, -17.6], [-2.9, 0.55, -26.2], 36, 9.4, 1.0, 0.92),
 K(56.78, [-5.6, 4.2, -15.5], [-1.0, 0.0, -46.0], 44, 22.0, 0.6, 0.9, -1.5),
 K(62.9, [-3.0, 10.0, -22.0], [0.0, 0.0, -80.0], 48, 45.0, 0.4, 0.88),
 K(69.06, [0.0, 13.0, -40.0], [0.0, 0.0, -110.0], 50, 60.0, 0.35, 0.88, 1.5),
 K(75.26, [-2.5, 9.5, -62.0], [1.0, 0.0, -112.0], 46, 50.0, 0.4, 0.9),
 K(81.4, [-5.4, 3.2, -84.0], [1.0, 0.5, -108.0], 40, 26.0, 0.6, 0.92),
 K(84.5, [-6.0, 2.2, -90.0], [1.3, 0.55, -108.0], 38, 20.0, 0.8, 0.95),
 K(93.7, [-5.0, 1.6, -96.5], [1.5, 0.6, -108.0], 36, 13.5, 0.95, 0.95),
 K(102.92, [-2.6, 1.9, -97.5], [1.9, 0.55, -108.0], 37, 11.8, 0.95, 0.95),
 K(109.04, [0.4, 3.5, -96.0], [2.0, 0.0, -120.0], 42, 20.0, 0.7, 0.92),
 K(112.14, [1.0, 8.0, -98.0], [0.0, 0.0, -150.0], 48, 45.0, 0.4, 0.88, -1.5),
 K(121.38, [-4.0, 15.0, -120.0], [0.0, 0.0, -190.0], 50, 70.0, 0.3, 0.86),
 K(130.62, [3.0, 16.0, -150.0], [0.0, 0.0, -215.0], 50, 70.0, 0.3, 0.86, 1.5),
 K(136.74, [2.0, 7.0, -170.0], [-0.2, 0.4, -194.0], 44, 28.0, 0.6, 0.9),
 K(141.0, [1.25, 1.55, -181.5], [-1.1, 0.55, -194.0], 37, 12.6, 0.95, 0.92),
 K(149.06, [1.55, 1.60, -181.9], [-1.1, 0.55, -194.3], 37, 12.8, 0.95, 0.92),
 K(155.22, [1.7, 1.85, -182.5], [-0.7, 0.5, -196.0], 37, 14.0, 0.9, 0.92),
 K(158.26, [1.3, 2.6, -183.5], [-0.2, 0.4, -200.0], 38, 17.0, 0.8, 0.92),
 K(164.46, [0.0, 7.0, -190.0], [0.0, 0.0, -230.0], 44, 40.0, 0.45, 0.9),
 K(170.62, [-2.0, 11.0, -202.0], [0.0, 0.0, -262.0], 46, 60.0, 0.35, 0.88),
 K(176.76, [-5.0, 15.0, -214.0], [0.0, 0.0, -282.0], 46, 70.0, 0.3, 0.88, -1.5),
 K(182.94, [-8.0, 25.0, -218.0], [0.0, 0.0, -288.0], 47, 72.0, 0.25, 0.86),
 K(190.0, [-7.0, 34.0, -220.0], [0.0, 0.0, -289.0], 46, 76.0, 0.2, 0.85),
 K(198.94, [4.0, 42.0, -222.0], [0.0, 0.0, -289.0], 46, 80.0, 0.2, 0.84, 1.0),
 K(208.14, [12.0, 46.0, -224.0], [0.0, 0.0, -289.0], 46, 82.0, 0.2, 0.82),
 K(217.36, [0.0, 52.0, -221.0], [0.0, 0.0, -289.0], 46, 84.0, 0.2, 0.80, -1.0),
 K(222.0, [-10.0, 49.0, -224.0], [0.0, 0.0, -289.0], 46, 84.0, 0.2, 0.80),
 K(228.3, [-3.5, 57.0, -245.0], [0.0, 0.0, -290.0], 43, 76.0, 0.2, 0.82),
 K(234.5, [0.0, 62.0, -262.0], [0.0, 0.0, -290.0], 40, 68.0, 0.2, 0.82),
 K(237.5, [0.0, 62.0, -262.3], [0.0, 0.0, -290.0], 40, 68.0, 0.2, 0.82),
 K(245.0, [0.0, 53.0, -268.0], [0.0, 30.0, -420.0], 41, 160.0, 0.2, 0.80),
 K(262.0, [0.0, 52.0, -273.0], [0.0, 30.5, -420.0], 41, 160.0, 0.2, 0.80),
]

# ---------------- the words
W = "The Words of Mother’s Love That Bring Peace"
def corner(i, t0, t1):
    return dict(id=f"corner{i}", at=[70, 890], align="left", shadow=0., grow=0.,
                enter=dict(style="write", t=t0, takes=1.2),
                exit=dict(style="wipe", t=t1, takes=1.0),
                lines=[dict(picture="emblem", height=110)])
# Only one complete thought appears in the sky at a time; gestures occupy the intervals.
# The full everyday examples are retained as direction for the performers.
inscriptions = [
    dict(name="Greeting", colour="#FF4B5A", start=29.6, end=45.7, source="first", other="second",
         beats=[[29.6,36.5,"phrase"],[38.3,45.7,"meaning"]],
         phrase="How are you?", meaning="The first phrase to peace.",
         example="The neighbor you meet in the elevator, the friend you pass in the hallway, the grateful people who take care of and protect the neighborhood… Greet those you see every day or pass by casually with a heartfelt hello."),
    dict(name="Consideration", colour="#FF56AA", start=55.6, end=78.2, source="dark", other="giver",
         fragments=["Can I give you a hand","with anything?"],
         beats=[[55.6,61.9,"phrase.0"],[62.8,69.1,"phrase.1"],[70.6,78.2,"meaning"]],
         phrase="Can I give you a hand with anything?", meaning="Consideration begins with paying attention to those around you.",
         example="Offer a hand to an older adult carrying something heavy, a coworker struggling with a heavy workload, or a neighbor going through a difficult time. Sometimes the smallest act of kindness becomes someone’s greatest encouragement."),
    dict(name="Respect", colour="#637AFF", start=87.2, end=110.2, source="heard",
         fragments=["I'd love to hear more","about your thoughts."],
         beats=[[87.2,93.6,"phrase.0"],[94.6,101.4,"phrase.1"],[102.8,110.2,"meaning"]],
         phrase="I'd love to hear more about your thoughts.", meaning="When opinions differ, listen carefully to others.",
         example="In a situation where opinions differ and each person asserts their own, please pause for a moment and listen. Respect and consideration for others are the keys to effective communication."),
    dict(name="Concession", colour="#3DB4FF", start=135.4, end=170.4, source="yields", other="passes",
         beats=[[135.4,143.8,"phrase"],[154.1,161.2,"When feeling impatient,"],
                [163.1,170.4,"take a breath and yield to others."]],
         phrase="Please, after you.", meaning="When feeling impatient, take a breath and yield to others.",
         example="At the subway turnstile, supermarket checkout, or behind the wheel… try yielding first in busy situations. A moment of patience brings peace to your day."),
]
words = [
 dict(id="concert", at=[640, 350], grow=0.02, enter=dict(style="write", t=0.5, takes=2.2, step=0.35), exit=dict(style="to", t=7.44, takes=0.8), glint="gold",
      lines=[dict(picture="emblem", height=176), dict(text="HEALING CONCERT", font="sans-medium", size=40, track=0.36, colour="gold", space=30),
             dict(text="The Words of Mother’s Love", font="serif", size=74, colour="cream", space=22), dict(text="That Bring Peace", font="serif-italic", size=74, colour="cream"),
             dict(rule=300, colour="gold", space=18), dict(text="LAS VEGAS", font="sans", size=24, track=0.6, colour="cream", space=20)]),
 dict(id="title", at=[640, 410], grains=14000, enter=dict(style="gather", t=7.44, takes=3.3, **{"from": "concert"}, swirl=150), exit=dict(style="leave", t=14.2, takes=1.6),
      lines=[dict(text="May No One Ever", font="serif-bold", size=132, colour="cream"), dict(text="Feel Lonely", font="serif-bold-italic", size=132, colour="cream", leading=1.05),
             dict(rule=460, colour="gold", space=26, thick=2.0)]),
 corner(1, 79.24, 84.4), corner(2, 124.5, 131.0), corner(3, 199.0, 207.3),
 dict(id="card", at=[960, 612], shadow=0.0, grow=0.01, enter=dict(style="rise", t=242.0, takes=2.6, far=30), exit=dict(style="up", t=500, takes=1),
      lines=[dict(text="HEALING CONCERT", font="sans-medium", size=42, track=0.36, colour="gold"),
             dict(text="The Words of Mother’s Love", font="serif-bold", size=78, colour="cream", space=20), dict(text="That Bring Peace", font="serif-bold-italic", size=78, colour="cream"),
             dict(rule=320, colour="cream", space=18), dict(text="LAS VEGAS", font="sans-medium", size=25, track=0.6, colour="cream", space=20)]),
]

# Six companions appear in pairs: welcome, sharing a flame, then making room in the passage.
companions = [
    dict(lamp="first", start=0, end=180, size=1.16, colour="#FFB972", gesture=20.3, yaw=.15, turn=1.10, hand=1),
    dict(lamp="second", start=13.0, end=180, size=1.09, colour="#FF727B", gesture=23.0, yaw=-.36, turn=-.72, hand=-1),
    dict(lamp="giver", start=31, end=160, size=1.15, colour="#F88EC6", gesture=49.8, yaw=-.42, turn=-.75, hand=-1),
    dict(lamp="dark", start=29, end=160, size=1.02, colour="#FFC47E", gesture=52.7, yaw=.12, turn=.87, hand=1),
    dict(lamp="yields", start=104, end=210, size=1.13, colour="#7BCFFF", gesture=145.2, yaw=.65, turn=-.8, hand=1),
    dict(lamp="passes", start=104, end=210, size=1.07, colour="#F6B18E", gesture=148.6, yaw=-.72, turn=.9, hand=-1),
]

cfg = dict(
 about="May No One Ever Feel Lonely (Song 7), 262 seconds: 247 of music and the 15 second hold. Every number here can be changed and the film re-rendered.",
 output=dict(size=[3840, 2160], fps=60, seconds=262.0, subframes=2, shutter=0.5, samples=4),
 field=dict(seed=7, count=1150, spread=48, half_width=150, z_near=14, z_far=-470, clear=4.2, low_camera=6.5, apart=2.6, sizes=[0.8, 1.25], cream_share=0.40,
            dark_share=0.34, first_arrival=58, last_arrival=172, sets_off_after=14, far_count=2600, far_half_width=520, far_z=-1300, far_from=40, far_until=150, dust=7000),
 lake=dict(glow_turn=14, cloud=0.85, near_light=0.55, pool=0.36, mirror=1.0, halo=0.45, far=1.0, dust=1.0, dust_colour=[1.0, 0.72, 0.36],
           globe_colour=[0.45, 0.62, 1.0], light_map=dict(x0=-170, z0=-480, width=340, depth=510, cells=[1024, 1536])),
 shapes=dict(centre=[0, -292], count=520, from_among=1.7, heart_height=58, heart_stretch=1.22, heart_at=184.0, heart_takes=18.0, heart_spread=6.0, heart_tint=0.6,
             heart_lantern=0.9, emblem_lantern=0.62, emblem_frac=0.47, emblem_at=226.0, emblem_takes=6.0, emblem_spread=1.6, globe_size=1.0,
             card_clear=[400, 560, 1520, 1010], mark_at=234.6, mark_takes=2.4, mark_glow=0.5, card_at=237.6, card_takes=6.4, card=[960, 392, 320]),
 heroes=heroes, placed=ring, keep_out=keep_out, waves=waves, comets=comets, bursts=bursts, hits=hits, reeds=reeds, rocks=rocks, words=words, inscriptions=inscriptions, companions=companions,
 grade=dict(glow=0.062, glow_from=1.2, glow_spread=0.85, vignette=0.26, grain=0.003, contrast=0.2, saturation=1.08, tint=[1, 1, 1], peak=[1.0, 0.95, 0.86]),
 look=look, camera=cam)
json.dump(cfg, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print("keys:", len(cam), "camera,", len(look), "look,", len(words), "word blocks,", len(heroes), "lanterns with a part")
