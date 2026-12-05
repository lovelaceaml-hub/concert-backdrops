"""Makes tools/mgl/presets/s03.json: Song 3's whole timeline (I Reminisce About Your Love, the keepsake table).

Times come from the recording's measured loudness and the music-sync downbeats (work/sync/s03): the hush from
24.7 s, the first build at 63.8, the chorus at 102.8, the first climax at 156.8 and 165.8, the second hush from
174.8, the second climax at 249.8, and the last and biggest at 300.8 to 321.6, with the music ending at 355.
Numbers only: no lyric text.
"""
import bisect, json, sys
import numpy as np

LENGTH = 370.0          # 355 of music and the 15 second hold

# ---------------- the world's look through the film
RAIN = dict(rain=1.0, cover=1.0, night=0.0, moon=0.0, dawn=0.0, sun_disc=0.0, sun=0.0, sun_height=-12.0, sun_colour=[1.0, 0.60, 0.30],
            sky_top=[0.006, 0.012, 0.040], sky_low=[0.020, 0.036, 0.090], cloud=[0.028, 0.044, 0.090], amb=[0.040, 0.075, 0.19],
            fill=[0.0025, 0.0040, 0.0085], mist=0.4, rays=0.0, wind=0.0, actors=1.0)
EASING = dict(RAIN, rain=0.55, cover=0.78, night=0.35, moon=0.25, sky_low=[0.024, 0.042, 0.105], amb=[0.050, 0.090, 0.22])
CLEAR = dict(RAIN, rain=0.0, cover=0.34, night=1.0, moon=1.0, sky_top=[0.008, 0.018, 0.070], sky_low=[0.032, 0.056, 0.150],
             cloud=[0.045, 0.070, 0.150], amb=[0.085, 0.150, 0.35], fill=[0.004, 0.0065, 0.014], mist=0.5)
PREDAWN = dict(CLEAR, cover=0.40, night=0.7, moon=0.7, dawn=0.30, sun_height=-7.0, sky_top=[0.014, 0.028, 0.100], sky_low=[0.110, 0.080, 0.150],
               cloud=[0.10, 0.08, 0.14], amb=[0.14, 0.16, 0.32], fill=[0.008, 0.009, 0.016])
ROSE = dict(PREDAWN, cover=0.46, night=0.25, moon=0.3, dawn=0.85, sun_height=-2.5, sky_top=[0.050, 0.085, 0.250], sky_low=[0.40, 0.23, 0.27],
            cloud=[0.36, 0.20, 0.26], amb=[0.26, 0.17, 0.21], fill=[0.060, 0.044, 0.056], mist=0.6)
SUNUP = dict(ROSE, cover=0.42, night=0.0, moon=0.0, dawn=1.0, sun_disc=1.0, sun=1.0, sun_height=6.0, sky_top=[0.10, 0.18, 0.44],
             sky_low=[0.60, 0.44, 0.42], cloud=[0.70, 0.46, 0.42], amb=[0.46, 0.36, 0.34], fill=[0.15, 0.115, 0.105], mist=0.7, rays=0.16)
PASTEL = dict(SUNUP, cover=0.36, dawn=0.40, sun_disc=0.8, sun=0.85, sun_height=11.0, sun_colour=[1.0, 0.86, 0.68], sky_top=[0.082, 0.205, 0.47],
              sky_low=[0.55, 0.34, 0.27], cloud=[0.62, 0.46, 0.45], amb=[0.80, 0.74, 0.72], fill=[0.42, 0.38, 0.36], mist=0.8, rays=0.07)
skies = [(0, RAIN), (84.8, RAIN), (117.8, EASING), (150.0, EASING), (160.0, CLEAR), (198.8, CLEAR), (228.8, PREDAWN), (249.8, ROSE),
         (279.8, ROSE), (300.8, SUNUP), (326.0, SUNUP), (345.0, PASTEL), (LENGTH, PASTEL)]
# the lamp: low in the hushes, full at the climaxes
levels = [(0, .46), (12.6, .46), (15.6, .80), (19.5, .62), (24.7, .30), (28.5, .20), (58.0, .20), (63.8, .28), (72.8, .50), (84.8, .64),
          (93.8, .80), (102.8, .92), (117.8, 1.0), (138.8, 1.05), (147.8, .80), (156.8, 1.15), (165.8, 1.25), (171.8, .80), (175.5, .32),
          (198.8, .30), (204.0, .30), (210.8, .46), (222.8, .58), (231.8, .78), (243.8, 1.0), (249.8, 1.25), (261.8, .95), (267.8, 1.1),
          (279.8, 1.2), (288.8, 1.25), (300.8, 1.3), (321.6, 1.4), (327.7, 1.15), (337.0, .85), (347.0, .60), (LENGTH, .55)]
# single values that come and go: the window, the wind, the seal's glow, the threads' light, light on the heart's fold
opens = [(0, 0), (156.6, 0), (162.4, 1.0), (LENGTH, 1.0)]
winds = [(0, 0), (156.6, 0), (159.0, 1.0), (166.0, .7), (175.0, .15), (236.0, .2), (249.8, .9), (262.0, .4), (288.8, .8), (321.6, 1.0), (340.0, .35), (LENGTH, .3)]
seals = [(0, .0), (44.0, .0), (56.0, .35), (63.8, 1.0), (74.0, .6), (100.0, .3), (172.0, .25), (179.0, .9), (192.0, .5), (236.0, .3), (330.0, .0), (LENGTH, 0)]
threads = [(0, 1.0), (140.0, 1.0), (150.0, .5), (176.0, .5), (182.0, 1.0), (240.0, 1.0), (262.0, .45), (330.0, .3), (342.0, .0), (LENGTH, 0)]
folds = [(0, 0), (188.2, 0), (196.0, 1.0), (LENGTH, 1.0)]

def at(table, t):
    ts = [k[0] for k in table]; i = max(bisect.bisect_right(ts, t) - 1, 0)
    if i >= len(table) - 1: return table[-1][1]
    (t0, a), (t1, b) = table[i], table[i + 1]; u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u)
    mix = lambda x, y: [p + (q - p) * u for p, q in zip(x, y)] if isinstance(x, list) else x + (y - x) * u
    return {k: mix(a[k], b[k]) for k in a} if isinstance(a, dict) else mix(a, b)

MARK_AT, MARK_TAKES = 337.6, 2.4
times = sorted(set([k[0] for tb in (skies, levels, opens, winds, seals, threads, folds) for k in tb] + [MARK_AT, MARK_AT + 1.2, MARK_AT + MARK_TAKES]))
look = []
for t in times:
    k = dict(at(skies, t)); k.update(t=t, level=at(levels, t), open=at(opens, t), wind=at(winds, t), seal=at(seals, t), thread=at(threads, t), fold=at(folds, t))
    k["actors"] = 1.0 if t <= MARK_AT else (0.0 if t >= MARK_AT + MARK_TAKES else 0.5)
    look.append(k)

# ---------------- the letters that become birds: when each lifts, its paper, when it leaves by the window, when it returns
rng = np.random.default_rng(303)
GRAT, APOL, INCL, CONS = 1, 2, 3, 7
FAR = 1e6
birds = []
def lift(t, paper, out, back=289.0):
    birds.append([round(float(t), 2), int(paper), round(float(out), 2), back])
def some(n, t0, t1, feature, share, out_fn, back=289.0, on=None):
    ts = np.sort(rng.uniform(t0, t1, n))
    if on:
        for i, b in enumerate(on[:n]): ts[i] = b
    for t in np.sort(ts):
        paper = feature if rng.random() < share else int(rng.integers(0, 9))
        lift(t, paper, out_fn(t), back)
stay = lambda t: 240.0 + rng.uniform(0, 9)
first_out = lambda t: 160.2 + rng.uniform(0, 10.5)
lift(72.78, GRAT, 166.0)                                             # the first: Gratitude's, on the downbeat
some(3, 78.0, 84.0, GRAT, 1.0, stay, on=[78.78, 81.78])
some(9, 84.8, 102.0, GRAT, 0.6, first_out, on=[84.8, 87.78, 90.78, 93.78, 96.78, 99.8])
some(4, 86.0, 101.0, GRAT, 0.5, stay)
some(34, 102.8, 147.0, APOL, 0.55, first_out, on=[102.78, 105.8, 108.8, 111.78, 114.78, 117.78, 120.8, 123.78, 129.76, 138.78])
some(16, 148.0, 163.0, APOL, 0.4, lambda t: max(first_out(t), t + 5.6))
some(42, 201.0, 236.0, INCL, 0.6, lambda t: max(240.5 + rng.uniform(0, 10), t + 5.6), on=[201.78, 204.78, 207.76, 210.78, 213.8, 216.8, 219.78, 222.78])
some(160, 236.0, 258.0, CONS, 0.32, lambda t: max(243.9 + rng.uniform(0, 8), t + 5.6))
some(26, 258.0, 263.5, CONS, 0.3, lambda t: t + 5.6)
some(44, 238.0, 263.0, 0, 0.0, lambda t: t + 5.6, back=FAR)          # these stay out in the morning
birds.sort(key=lambda b: b[0])

# ---------------- the camera: one journey, nearly still in the hushes, big eased moves at the climaxes
def K(t, pos, look, fov, focus, blur, exposure=1.0, roll=0):
    return dict(t=t, pos=pos, look=look, fov=fov, focus=focus, blur=blur, roll=roll, exposure=exposure)
cam = [
 K(0.0, [-1.02, 0.200, 0.76], [-0.34, 0.110, 0.00], 34, 0.95, 1.0, 1.05),
 K(7.1, [-0.86, 0.215, 0.82], [-0.30, 0.120, 0.00], 34, 0.95, 1.0, 1.05),
 K(15.6, [-0.60, 0.270, 0.94], [-0.22, 0.140, 0.00], 35, 1.00, 0.9, 1.0),
 K(21.6, [-0.44, 0.290, 0.98], [-0.20, 0.110, 0.05], 34, 0.95, 0.9, 1.0),
 K(27.4, [-0.38, 0.215, 0.76], [-0.17, 0.035, 0.22], 31, 0.60, 1.1, 1.1),
 K(36.8, [-0.365, 0.205, 0.745], [-0.165, 0.032, 0.22], 31, 0.58, 1.1, 1.1),
 K(46.8, [-0.33, 0.180, 0.70], [-0.15, 0.120, 0.14], 30.5, 0.58, 1.12, 1.08),
 K(51.6, [-0.28, 0.180, 0.65], [-0.14, 0.135, 0.14], 28.6, 0.53, 1.10, 1.06),
 K(57.5, [-0.160, 0.174, 0.642], [-0.130, 0.132, 0.14], 28.9, 0.51, 1.09, 1.06),
 K(61.5, [-0.143, 0.179, 0.656], [-0.118, 0.122, 0.14], 29.4, 0.52, 1.09, 1.06),
 K(66.8, [-0.20, 0.195, 0.72], [-0.07, 0.030, 0.15], 31, 0.60, 1.1, 1.05),
 K(72.78, [-0.05, 0.250, 0.80], [0.01, 0.150, -0.02], 32, 0.82, 1.0, 1.0),
 K(76.4, [-0.01, 0.300, 0.88], [0.03, 0.290, -0.02], 33, 0.90, 0.9, 1.0),
 K(79.6, [0.04, 0.400, 1.00], [-0.04, 0.500, -0.06], 34, 1.05, 0.85, 1.0),
 K(84.8, [0.14, 0.470, 1.18], [-0.02, 0.580, -0.10], 36, 1.28, 0.7, 1.0),
 K(93.8, [0.28, 0.520, 1.34], [0.08, 0.420, -0.10], 37, 1.50, 0.6, 0.98),
 K(102.78, [0.24, 0.660, 1.52], [0.10, 0.450, -0.20], 38, 1.75, 0.5, 0.95, -1),
 K(117.78, [-0.46, 0.740, 1.56], [0.06, 0.460, -0.20], 38, 1.80, 0.5, 0.93, 1.5),
 K(129.76, [-0.80, 0.660, 1.42], [0.06, 0.440, -0.20], 37, 1.75, 0.5, 0.93, 1),
 K(138.78, [-0.54, 0.840, 1.62], [0.08, 0.500, -0.30], 38, 1.95, 0.45, 0.92),
 K(147.8, [-0.24, 0.880, 1.72], [0.06, 0.540, -0.45], 39, 2.1, 0.45, 0.95),
 K(156.84, [0.00, 1.000, 1.80], [0.00, 0.760, -1.00], 40, 2.5, 0.4, 0.92),
 K(165.78, [0.36, 1.100, 1.50], [0.00, 0.860, -1.00], 41, 2.4, 0.4, 0.9, -1.5),
 K(171.8, [0.52, 0.820, 1.16], [0.20, 0.400, -0.25], 37, 1.5, 0.6, 0.95),
 K(177.8, [0.600, 0.400, 0.640], [0.345, 0.020, 0.125], 31, 0.68, 1.0, 1.1),
 K(186.8, [0.585, 0.390, 0.625], [0.342, 0.020, 0.123], 31, 0.66, 1.0, 1.1),
 K(198.8, [0.560, 0.380, 0.605], [0.338, 0.020, 0.120], 30.5, 0.64, 1.05, 1.1),
 K(204.8, [0.46, 0.360, 0.80], [0.16, 0.090, 0.02], 32, 0.86, 1.0, 1.05),
 K(210.78, [0.28, 0.400, 1.02], [0.03, 0.240, -0.04], 34, 1.08, 0.8, 1.0),
 K(222.78, [0.00, 0.520, 1.28], [0.00, 0.380, -0.20], 36, 1.48, 0.6, 0.98),
 K(231.78, [-0.20, 0.640, 1.44], [0.00, 0.500, -0.40], 38, 1.8, 0.5, 0.95),
 K(243.8, [-0.26, 0.820, 1.60], [0.06, 0.660, -1.00], 40, 2.4, 0.4, 0.92, 1),
 K(249.8, [-0.10, 0.960, 1.42], [0.06, 0.800, -1.00], 42, 2.6, 0.4, 0.88),
 K(258.8, [0.18, 1.000, 1.22], [0.04, 0.880, -1.00], 42, 3.2, 0.4, 0.86, -1),
 K(264.8, [0.86, 0.300, 0.52], [0.30, 0.200, -0.40], 38, 1.6, 0.6, 0.88),
 K(269.8, [1.06, 0.075, 0.02], [0.30, 0.150, -0.50], 36, 2.4, 0.8, 0.88),
 K(273.8, [1.05, 0.110, -0.02], [0.20, 0.360, -0.60], 36, 2.6, 0.8, 0.86),
 K(279.8, [0.98, 0.460, 0.26], [0.00, 0.800, -1.00], 38, 3.2, 0.6, 0.84),
 K(288.8, [0.60, 0.980, 1.62], [0.06, 0.660, -0.30], 41, 1.9, 0.45, 0.84, -1),
 K(300.8, [-0.60, 1.080, 1.70], [0.06, 0.660, -0.20], 42, 1.9, 0.45, 0.78, 1.5),
 K(309.78, [-0.94, 0.880, 1.56], [0.04, 0.680, -0.20], 42, 1.9, 0.45, 0.76, 1),
 K(318.78, [-0.32, 0.660, 1.86], [0.00, 0.800, -0.20], 45, 2.1, 0.45, 0.74),
 K(321.62, [0.00, 0.680, 1.98], [0.00, 0.840, -0.30], 45, 2.3, 0.4, 0.72),
 K(327.7, [0.14, 0.880, 1.96], [0.00, 0.960, -0.60], 42, 2.5, 0.4, 0.74),
 K(337.6, [0.04, 1.000, 1.60], [0.00, 1.020, -0.72], 40, 2.3, 0.4, 0.76),
 K(348.0, [0.00, 1.060, 0.86], [0.00, 1.085, -1.00], 39, 1.9, 0.4, 0.76),
 K(355.0, [0.00, 1.070, 0.74], [0.00, 1.095, -1.00], 39, 1.8, 0.4, 0.76),
 K(LENGTH, [0.00, 1.080, 0.62], [0.00, 1.100, -1.00], 39, 1.7, 0.4, 0.76),
]

# ---------------- the words: the title, then each expression's name and its phrase a part at a time
W = "The Words of Mother’s Love That Bring Peace"
def corner(i, t0, t1):
    return [dict(id=f"corner{i}a", at=[70, 890], align="left", shadow=0.0, grow=0.0, enter=dict(style="write", t=t0, takes=1.2), exit=dict(style="wipe", t=t1, takes=1.0),
                 lines=[dict(picture="emblem", height=110)]),
            dict(id=f"corner{i}b", at=[258, 908], align="left", grow=0.0, enter=dict(style="write", t=t0 + 0.3, takes=1.6), exit=dict(style="wipe", t=t1, takes=1.0),
                 lines=[dict(text="I Reminisce About Your Love", font="serif", size=44, colour="white"), dict(text=W, font="serif-italic", size=25, colour="white", space=2)])]
words = [
 dict(id="concert", at=[1240, 250], grow=0.02, enter=dict(style="write", t=0.5, takes=2.2, step=0.35), exit=dict(style="to", t=7.1, takes=0.8), glint="gold",
      lines=[dict(picture="emblem", height=176), dict(text="HEALING CONCERT", font="sans-medium", size=40, track=0.36, colour="gold", space=30),
             dict(text="The Words of Mother’s Love", font="serif", size=74, colour="cream", space=22), dict(text="That Bring Peace", font="serif-italic", size=74, colour="cream"),
             dict(rule=300, colour="gold", space=18), dict(text="LAS VEGAS", font="sans", size=24, track=0.6, colour="cream", space=20)]),
 dict(id="title", at=[1240, 330], grains=14000, enter=dict(style="gather", t=7.1, takes=3.3, **{"from": "concert"}, swirl=150), exit=dict(style="leave", t=19.4, takes=2.4),
      lines=[dict(text="I Reminisce", font="serif-bold", size=150, colour="cream"), dict(text="About Your Love", font="serif-bold-italic", size=150, colour="cream", leading=1.05),
             dict(rule=460, colour="gold", space=26, thick=2.0)]),
 *corner(1, 27.6, 34.6), *corner(2, 201.2, 209.0), *corner(3, 266.2, 274.4),
 dict(id="card", at=[960, 612], shadow=0.0, grow=0.01, enter=dict(style="rise", t=348.2, takes=2.6, far=30), exit=dict(style="up", t=900, takes=1),
      lines=[dict(text="HEALING CONCERT", font="sans-medium", size=42, track=0.36, colour="cream"),
             dict(text="The Words of Mother’s Love", font="serif-bold", size=78, colour="cream", space=20), dict(text="That Bring Peace", font="serif-bold-italic", size=78, colour="cream"),
             dict(rule=320, colour="cream", space=18), dict(text="LAS VEGAS", font="sans-medium", size=25, track=0.6, colour="cream", space=20)]),
]

# Salutations are followed by the complete explanation, printed on the
# next folded leaf. A new leaf has 1.1 s to unfurl and .8 s to withdraw.
correspondence = [
 dict(name="Gratitude",colour="#FFAF4C",side=1,pages=[
   (62.0,71.6,["Thank you. It’s all thanks to you. You’ve worked hard.",
       "Express gratitude even for small efforts and acts of kindness."]),
   (78.9,95.4,"Express your gratitude for the hands that prepared a warm meal for you and the kindness that drove you safely to your destination."),
   (98.0,113.6,"As warm hearts come and go, happiness blooms in your familiar daily life.")]),
 dict(name="Apology",colour="#FFCD01",side=1,pages=[
   (117.8,134.8,["I’m sorry. It must have been hard on you.",
       "A phrase that melts the heart by understanding the other’s feelings first."]),
   (135.2,147.4,"Do you need a peaceful relationship with someone? How about reflecting on your words and actions from the other person’s perspective?"),
   (148.0,158.0,"Apologize for your mistakes and extend your hand first. Peace comes with a humble heart.")]),
 dict(name="Inclusiveness",colour="#28BB4A",side=-1,pages=[
   (178.6,198.6,["It’s okay. I understand.","A phrase of forgiveness that embraces faults."]),
   (210.8,234.6,"Anyone can make mistakes. Kindly embrace those in awkward situations with generosity.")]),
 dict(name="Consideration",colour="#FF56AA",side=1,pages=[
   (280.6,296.0,["Can I give you a hand with anything?",
       "Consideration begins with paying attention to those around you."]),
   (296.6,308.0,"Offer a hand to an older adult carrying something heavy, a coworker struggling with a heavy workload, or a neighbor going through a difficult time."),
   (308.6,318.0,"Sometimes the smallest act of kindness becomes someone’s greatest encouragement.")]),
]
hits = [[15.6, .6], [72.78, .5], [102.78, .7], [117.78, .8], [123.78, .7], [129.76, .7], [138.78, .9], [156.84, 1], [165.78, 1.1], [249.8, 1.1],
        [267.8, .9], [273.8, 1], [279.8, 1], [288.8, 1], [300.8, 1], [306.84, .9], [309.78, .9], [318.78, 1], [321.62, 1.2]]

cfg = dict(
 about="I Reminisce About Your Love (Song 3), 370 seconds: 355 of music and the 15 second hold. The keepsake table by the window. Every number here can be changed and the film re-rendered.",
 output=dict(size=[3840, 2160], fps=60, seconds=LENGTH, subframes=2, shutter=0.5, samples=4),
 scene=dict(lamp=[-0.48, 0.0, -0.22], lamp_colour=[0.62, 0.37, 0.165], stack=[0.02, 0.0, -0.06], stack_turn=8, envelope=[-0.16, 0.0, 0.24], envelope_turn=16,
            heart=[0.34, 0.0, 0.12], heart_turn=-25, key=[0.50, 0.0, 0.26], thimble=[0.26, 0.0, 0.56], books=[0.66, 0.0, -0.26], inkwell=[-0.66, 0.0, 0.30],
            sun_turn=-14, moon_toward=[0.30, 0.42, -0.85], open_angle=112, motes=1500, mote_gain=1.0),
 flock=dict(seed=17, lamp_circle=dict(centre=[-0.20, 0.68, -0.10], radius=[0.30, 0.72], height=[-0.16, 0.26], rate=[0.34, 0.60]),
            outside=dict(centre=[0.0, 1.7, -6.5], radius=[3.2, 0.0, 2.6], height=[-0.6, 1.0], rate=[0.16, 0.30]),
            wheel=dict(centre=[0.0, 0.92, -0.05], radius=[0.34, 0.98], height=[-0.34, 0.50], rate=[0.60, 0.95], share_outside=0.5, outside_offset=[0.0, 0.25, -2.6], outside_scale=1.5),
            out_takes=7.0, back_takes=7.0, back_spread=9.0),
 threads=[dict(t=63.84, takes=8.4, to="stack", via=[[-0.10, 0.004, 0.20], [-0.02, 0.003, 0.22], [0.04, 0.003, 0.14], [-0.04, 0.003, 0.09]]),
          dict(t=179.6, takes=8.6, to="heart", via=[[-0.08, 0.004, 0.21], [0.05, 0.003, 0.27], [0.16, 0.003, 0.20], [0.27, 0.003, 0.27]])],
 shapes=dict(centre=[0.0, 1.02, -0.72], emblem_height=0.64, emblem_bird=0.021, emblem_at=327.68, emblem_takes=6.0, emblem_spread=3.2,
             mark_at=MARK_AT, mark_takes=MARK_TAKES, mark_glow=0.5, card_at=341.0, card_takes=6.4, card=[960, 392, 320]),
 birds=birds, hits=hits, words=words, correspondence=correspondence,
 performance=dict(anchor=[-.145,.001,.140],scale=.119,present=[38.0,81.0]),
 grade=dict(glow=0.075, glow_from=1.2, glow_spread=0.85, vignette=0.30, grain=0.006, contrast=0.2, saturation=1.08, tint=[1, 1, 1], peak=[1.0, 0.95, 0.86]),
 look=look, camera=cam)
json.dump(cfg, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print("keys:", len(cam), "camera,", len(look), "look,", len(words), "word blocks,", len(birds), "birds")
