"""Makes tools/mgl/presets/s02.json: Song 2's whole timeline (The Rose, 212 s of music and the 15 s hold).

The times are the music's own: each phrase's entry after a breath, measured on the recording
(Drive file 1UoGwToBnpl-jlEJDRfqMnHMfluupGOhO, 212.244 s; the same file the Status/Sync data was made from).
Numbers only.
"""
import json, math, sys

# ---------------- the music: where each phrase enters (seconds)
STIR = 17.71                     # the bud first stirs
RINGS = [33.08, 48.55, 66.34, 81.69, 104.6, 119.62, 130.38, 148.73, 167.92, 178.89]   # a ring of petals opens on each
BREATH1 = (64.2, 66.0)           # the breath between the first and second verse
LOW1 = (108.2, 118.8)            # the soft lines before the first climax
CLIMAX1 = 122.95                 # the loudest phrase of the song
GAP = (127.9, 129.9)
HUSH = (159.6, 167.6)            # the quietest eight seconds
FINAL = 167.92                   # the last verse's turn
SUNUP = 188.97
PEAK = 194.39                    # the last and biggest climax
CODA = 206.42
END = 212.0

def lin(h):
    h = h.lstrip("#"); return [round((int(h[i:i + 2], 16) / 255) ** 2.2, 4) for i in (0, 2, 4)]

# ---------------- the sky and the air through the film
NIGHT = dict(moon=0.95, sun=0.0, sun_height=-10.0, night=1.0, dawn=0.0, haze=0.012, mist=2.2, cloud=0.65, frost=1.0, rays=0.0,
             sky_top=[0.004, 0.009, 0.036], sky_low=[0.030, 0.050, 0.13], haze_colour=[0.030, 0.048, 0.11], ambient=[0.030, 0.045, 0.095],
             sun_colour=[1.0, 0.60, 0.36], dust_colour=[0.62, 0.74, 1.0], dust=0.9)
WARM = dict(NIGHT, moon=1.05, sky_low=[0.045, 0.066, 0.16], ambient=[0.036, 0.050, 0.10], dust_colour=[1.0, 0.80, 0.55], dust=1.1)
BRIGHT = dict(WARM, moon=1.5, sky_top=[0.008, 0.016, 0.06], sky_low=[0.07, 0.085, 0.20], ambient=[0.055, 0.066, 0.12], haze_colour=[0.05, 0.06, 0.13], dust=1.6)
SOFT = dict(NIGHT, moon=0.75, cloud=0.8, ambient=[0.026, 0.040, 0.085], dust=0.7)
DARK = dict(NIGHT, moon=0.16, cloud=1.0, mist=2.8, sky_top=[0.004, 0.008, 0.028], sky_low=[0.014, 0.022, 0.060], haze_colour=[0.012, 0.020, 0.050],
            ambient=[0.010, 0.016, 0.036], dust=0.35)
PRE = dict(NIGHT, moon=0.55, sun_height=-5.0, night=0.8, dawn=0.40, cloud=0.8, sky_top=[0.020, 0.034, 0.11], sky_low=[0.15, 0.090, 0.16],
           haze_colour=[0.085, 0.066, 0.12], ambient=[0.060, 0.055, 0.10], dust_colour=[1.0, 0.78, 0.55], dust=1.1)
BLUSH = dict(moon=0.25, sun=0.35, sun_height=-1.0, night=0.4, dawn=0.85, haze=0.006, mist=1.2, cloud=0.9, frost=0.85, rays=0.0,
             sky_top=[0.055, 0.090, 0.25], sky_low=[0.46, 0.25, 0.28], haze_colour=[0.20, 0.12, 0.15], ambient=[0.10, 0.08, 0.12],
             sun_colour=[1.0, 0.58, 0.36], dust_colour=[1.0, 0.74, 0.50], dust=1.2)
DAWN = dict(moon=0.08, sun=1.0, sun_height=4.0, night=0.08, dawn=1.0, haze=0.004, mist=1.0, cloud=0.9, frost=0.7, rays=0.16,
            sky_top=[0.10, 0.17, 0.40], sky_low=[0.78, 0.45, 0.42], haze_colour=[0.40, 0.25, 0.26], ambient=[0.15, 0.115, 0.15],
            sun_colour=[1.0, 0.64, 0.38], dust_colour=[1.0, 0.78, 0.50], dust=1.3)
PASTEL = dict(moon=0.0, sun=0.95, sun_height=8.0, night=0.0, dawn=0.42, haze=0.007, mist=1.2, cloud=0.65, frost=0.55, rays=0.06,
              sky_top=[0.24, 0.46, 0.82], sky_low=[0.90, 0.74, 0.70], haze_colour=[0.80, 0.72, 0.75], ambient=[0.42, 0.41, 0.50],
              sun_colour=[1.0, 0.88, 0.74], dust_colour=[1.0, 0.90, 0.75], dust=0.9)
skies = [(0, NIGHT), (26.0, NIGHT), (33.5, WARM), (60.0, WARM), (65.0, SOFT), (72.0, WARM), (104.0, WARM), (109.5, SOFT), (118.5, SOFT),
         (123.0, BRIGHT), (127.4, BRIGHT), (132.0, WARM), (156.0, WARM), (160.2, DARK), (166.8, DARK), (172.5, PRE), (180.5, BLUSH), (SUNUP + 1.5, DAWN), (198.0, DAWN),
         (206.5, PASTEL), (227.0, PASTEL)]
look = {name: [[t, s[name]] for t, s in skies] for name in NIGHT}

# ---------------- the rose: how far it has opened, the light in its heart, and the garden's answer
look["bloom"] = [[0, 0.0], [STIR, 0.0], [STIR + 5, 0.09], [RINGS[0] - 0.4, 0.10], [RINGS[0] + 5.5, 0.27], [RINGS[1] - 0.4, 0.28], [RINGS[1] + 6, 0.37],
                 [RINGS[2] - 0.4, 0.38], [RINGS[2] + 6, 0.48], [RINGS[3] - 0.4, 0.49], [RINGS[3] + 6, 0.58], [RINGS[4] - 0.4, 0.59], [RINGS[4] + 5, 0.66],
                 [RINGS[5] - 0.4, 0.67], [RINGS[5] + 6.5, 0.80], [RINGS[6] - 0.4, 0.80], [RINGS[6] + 6, 0.86], [RINGS[7] - 0.4, 0.86], [RINGS[7] + 6, 0.90],
                 [RINGS[8] - 0.4, 0.90], [RINGS[8] + 8, 0.97], [RINGS[9] + 8, 1.0], [227, 1.0]]
look["glow"] = [[0, 0.02], [STIR, 0.02], [STIR + 5, 0.07], [28.5, 0.09], [RINGS[0] + 3, 0.42], [44, 0.38], [RINGS[1] + 4, 0.46], [61, 0.40], [64.8, 0.22],
                [RINGS[2] + 3, 0.55], [RINGS[3] + 3, 0.68], [102.5, 0.60], [RINGS[4] + 1.5, 0.75], [109.5, 0.26], [118.6, 0.24], [CLIMAX1, 1.15], [127.0, 1.0],
                [129.0, 0.55], [RINGS[6] + 2, 0.80], [156.0, 0.75], [160.4, 0.045], [166.6, 0.04], [FINAL + 2.5, 0.9], [RINGS[9] + 2, 1.25], [PEAK, 1.6],
                [200.0, 1.1], [206.0, 0.8], [227, 0.75]]
look["garden"] = [[0, 0.0], [66.0, 0.0], [72.0, 0.45], [90.0, 0.62], [104.0, 0.62], [109.5, 0.22], [118.6, 0.20], [CLIMAX1, 1.0], [127.0, 0.9], [129.0, 0.5],
                  [133.0, 0.7], [156.0, 0.7], [160.4, 0.035], [166.6, 0.03], [FINAL + 3, 0.8], [RINGS[9] + 2, 1.1], [PEAK, 1.35], [201.0, 1.0], [227, 0.8]]
look["coloured"] = [[0, 0.9], [104.0, 0.9], [109.5, 0.5], [118.6, 0.5], [CLIMAX1, 1.1], [156.0, 1.0], [160.4, 0.06], [166.6, 0.05], [FINAL + 3, 1.0], [PEAK, 1.3], [227, 0.9]]
# the crease: a ring of light gathers round it, then it holds a line of gold
look["ring"] = [[0, 0.0], [RINGS[1] - 0.5, 0.0], [RINGS[1] + 1.0, 1.0], [RINGS[1] + 3.6, 1.0], [RINGS[1] + 5.4, 0.0], [227, 0.0]]
look["ring_r"] = [[0, 0.46], [RINGS[1] - 0.5, 0.46], [RINGS[1] + 3.4, 0.13], [RINGS[1] + 5.4, 0.05], [227, 0.05]]
look["mend"] = [[0, 0.0], [RINGS[1] + 2.4, 0.0], [RINGS[1] + 5.0, 1.0], [64.0, 0.8], [158.0, 0.7], [160.4, 0.35], [166.6, 0.35], [FINAL + 2, 1.0], [227, 1.0]]
# light travelling across the petals, a little ahead of each ring that opens
sweep, sgain = [[0, -0.3]], [[0, 0.0]]
for t in [STIR] + RINGS + [PEAK - 0.6]:
    sweep += [[t - 0.8, -0.3], [t + 3.2, 1.35]]
    sgain += [[t - 0.8, 0.0], [t + 0.2, 1.0], [t + 2.2, 1.0], [t + 3.2, 0.0]]
look["sweep"] = sweep + [[227, 1.35]]; look["sweep_gain"] = sgain + [[227, 0.0]]
# motes of light drawn into the rose at the builds
look["gather"] = [[0, 0.0], [24.0, 0.0], [29.0, 0.7], [36.0, 0.5], [44.0, 0.2], [62.0, 0.15], [64.5, 0.0], [70.0, 0.4], [100.0, 0.35], [109.0, 0.08],
                  [116.0, 0.3], [CLIMAX1 - 0.6, 1.3], [127.0, 0.6], [129.0, 0.2], [156.0, 0.4], [160.0, 0.0], [165.5, 0.15], [FINAL + 1, 1.2], [PEAK, 1.5],
                  [199.0, 0.5], [205.0, 0.0], [227, 0.0]]
# the coral ribbon: its writing end and its tail, as shares of its whole length
look["rib_head"] = [[0, 0.0], [130.4, 0.0], [138.1, 0.42], [143.3, 0.66], [148.7, 1.0], [227, 1.0]]
look["rib_tail"] = [[0, 0.0], [143.3, 0.0], [148.7, 0.22], [153.0, 0.50], [159.4, 1.0], [227, 1.0]]
# the petals that become the emblem, and the light at its globe
look["actors"] = [[0, 1.0], [205.3, 1.0], [207.3, 0.0], [227, 0.0]]
look["globe"] = [[0, 0.0], [199.0, 0.0], [204.0, 0.55], [206.6, 0.35], [209.0, 0.0], [227, 0.0]]
for name, keys in look.items():                     # every track runs the whole film
    if keys[-1][0] < 227: keys.append([227, keys[-1][1]])

# ---------------- the garden
INCL, RESP, ENC = [-5.5, -1.5], [5.4, -8.6], [-2.6, -11.0]
ISLES = [[-9.4, -6.0], [5.0, -2.6], [-1.6, -6.2], [-10.2, -0.4], [8.4, -3.4], [-7.6, -8.6], [0.2, -12.4], [9.2, -9.5], [-4.4, -7.4], [11.5, 0.5]]
NEAR = [[-4.3, 5.6], [7.4, 6.4], [-8.6, 1.2]]
islands = [[0, 0, 1.5, 0.40]] + [[x, z, 1.4, 0.36] for x, z in (INCL, RESP, ENC)] + [[x, z, 1.2, 0.34] for x, z in ISLES] + [[x, z, 1.0, 0.30] for x, z in NEAR]
heroes = [
 dict(name="incl", at=INCL, height=2.5, size=0.86, colour=3, lit=43.6, light=1, toward=0.9),
 dict(name="resp", at=RESP, height=2.9, size=0.90, colour=5, lit=78.4, light=2, toward=2.2),
 dict(name="enc", at=ENC, height=3.3, size=0.92, colour=6, lit=148.2, light=3, toward=1.3),
]
answers = [dict(t=68.5, speed=1.25, reach=17.0, scatter=2.5), dict(t=119.6, speed=7.0, reach=34.0, scatter=2.0), dict(t=FINAL, speed=9.0, scatter=2.5)]
waves = [dict(t=43.7, colour=3, speed=4.5, gain=1.0, lasts=12, **{"from": "incl"}),
         dict(t=78.4, colour=5, speed=6.0, gain=1.0, lasts=12, **{"from": "resp"}),
         dict(t=148.4, colour=6, speed=6.0, gain=1.0, lasts=12, **{"from": "enc"})]
GREEN, GOLD, VIOLET, BLUE = [0.45, 1.0, 0.55], [1.0, 0.68, 0.30], [0.72, 0.52, 1.0], [0.45, 0.58, 1.0]
comets = [dict(t=40.9, takes=2.7, to="incl", tone=GREEN, lift=[0, 2.6, 0], life=2.4, spread=0.22)]
bursts = [dict(t=RINGS[0], tone=GOLD, speed=2.2, life=2.6, share=0.14), dict(t=43.6, at="incl", tone=GREEN, speed=2.6, life=2.6, share=0.35),
          dict(t=78.4, at="resp", tone=BLUE, speed=2.8, life=2.8, share=0.4), dict(t=CLIMAX1, tone=GOLD, speed=5.0, life=3.4, share=0.8),
          dict(t=148.3, at="enc", tone=VIOLET, speed=2.8, life=2.8, share=0.4), dict(t=FINAL, tone=GOLD, speed=3.6, life=3.2, share=0.5),
          dict(t=RINGS[9], tone=GOLD, speed=4.5, life=3.4, share=0.7), dict(t=PEAK, tone=GOLD, speed=6.5, life=4.0, share=1.0)]
ripples = [[t, 1.0] for t in RINGS] + [[STIR, 0.5], [CLIMAX1, 1.4], [PEAK, 1.5], [43.6, 0.8, INCL[0], INCL[1]], [78.4, 0.8, RESP[0], RESP[1]], [148.3, 0.8, ENC[0], ENC[1]]]
hits = [[t, 0.8] for t in RINGS] + [[CLIMAX1, 1.2], [171.3, 0.6], [SUNUP, 0.8], [PEAK, 1.3], [CODA, 0.5]]
ribbon = dict(colour=lin("#FF6B5A"), width=0.17, twist=7.0, points=800,
              path=[[17, 9.5, -24], [10, 7.0, -11], [5.0, 4.9, -2.5], [2.6, 3.7, 2.2], [-0.8, 3.0, 3.2], [-3.2, 3.3, 0.6], [-2.0, 4.3, -2.6], [1.6, 4.9, -2.0],
                    [3.0, 4.3, 1.2], [0.6, 4.5, 3.0], [-2.6, 5.2, 1.0], [-3.4, 4.8, -4.0], [-2.9, 4.0, -8.5], [ENC[0] + 0.25, 3.75, ENC[1] + 0.3]])

# ---------------- the camera: one journey round the rose; nearly still in the lows, big eased moves at the builds
FLOWER = [0.0, 2.9, 0.0]
def K(t, az, dist, height, shift, ty, fov, blur, exposure, roll=0, tz=0.0, focus=None):
    """A camera key round the rose: angle (0 = from the front), distance, height; `shift` moves the rose to the right of the
    picture (in metres at the rose), `ty` is the height looked at, `tz` looks deeper into the garden."""
    a = math.radians(az); pos = [round(math.sin(a) * dist, 3), height, round(math.cos(a) * dist, 3)]
    look = [round(-math.cos(a) * shift, 3), ty, round(math.sin(a) * shift + tz, 3)]
    if focus is None:
        focus = round(math.dist(pos, FLOWER), 2)
    return dict(t=t, pos=pos, look=look, fov=fov, focus=focus, blur=blur, roll=roll, exposure=exposure)
cam = [
 K(0.0, -16, 9.4, 1.25, 1.75, 2.70, 30, 1.0, 1.0),
 K(7.1, -14, 9.0, 1.30, 1.70, 2.72, 30, 1.0, 1.0),
 K(STIR, -9, 8.2, 1.50, 1.40, 2.78, 30, 1.0, 1.0),
 K(25.5, -3, 5.9, 2.04, 0.45, 2.81, 27, 1.16, 1.0),
 K(28.5, 9, 5.15, 2.32, 0.25, 2.87, 27, 1.1, 1.0),
 K(RINGS[0], 26, 5.7, 2.85, 0.0, 2.92, 29, 1.1, 0.98, 1.5),
 K(36.6, 44, 5.8, 3.30, 0.5, 2.92, 30, 1.0, 0.96),
 K(41.0, 50, 6.8, 3.45, 1.5, 2.86, 31, 0.9, 0.96),
 K(RINGS[1], 53, 6.3, 3.40, 1.4, 2.86, 30, 1.0, 0.96),
 K(58.9, 57, 5.5, 3.30, 1.2, 2.88, 29, 1.1, 0.96),
 K(64.6, 59, 5.3, 3.25, 1.1, 2.88, 29, 1.1, 0.96),
 K(70.9, 46, 7.0, 3.60, 0.2, 2.95, 32, 0.9, 0.95, -1.5),
 K(77.8, 28, 8.8, 4.10, -1.6, 3.00, 34, 0.7, 0.95),
 K(85.5, 12, 9.8, 4.50, -2.2, 3.00, 35, 0.6, 0.95),
 K(93.5, -2, 10.0, 4.40, -2.2, 3.00, 35, 0.6, 0.95, 1.0),
 K(RINGS[4], -14, 9.0, 3.60, -1.4, 2.95, 33, 0.8, 0.96),
 K(109.5, -21, 7.6, 2.75, -1.2, 2.90, 31, 1.0, 0.98),
 K(118.8, -25, 7.1, 2.55, -1.2, 2.90, 31, 1.0, 0.98),
 K(CLIMAX1, -15, 9.5, 4.80, -0.3, 3.00, 36, 0.6, 0.94, 2.0),
 K(127.4, 7, 14.3, 6.15, 0.0, 3.00, 39, 0.45, 0.92, 0, -2.0),
 K(131.0, 10, 12.3, 6.40, 0.2, 3.10, 39, 0.45, 0.93, -1.0, -2.0),
 K(138.1, 24, 10.5, 4.80, 1.2, 3.30, 36, 0.6, 0.94),
 K(148.7, 38, 9.2, 4.10, 1.3, 3.30, 34, 0.7, 0.95),
 K(156.5, 46, 7.0, 3.35, 1.0, 2.95, 31, 0.9, 0.96),
 K(159.6, 48, 6.5, 3.20, 0.8, 2.92, 30, 1.0, 0.96),
 K(167.6, 49, 6.35, 3.16, 0.78, 2.92, 30, 1.0, 0.96),
 K(171.3, 44, 7.2, 3.50, 0.4, 2.60, 32, 0.9, 0.94, 1.5),
 K(RINGS[9], 26, 9.5, 4.60, 0.0, 2.40, 35, 0.6, 0.88),
 K(SUNUP, 13, 13.9, 4.45, .24, 3.45, 36, 0.5, 0.78, -1.5),
 K(PEAK, -4, 12.0, 5.80, 0.0, 4.00, 38, 0.45, 0.70),
 K(199.5, -2, 13.0, 5.60, 0.0, 6.20, 39, 0.4, 0.70, 1.0),
 K(205.0, 0, 14.0, 5.20, 0.0, 7.80, 39, 0.4, 0.72),
 K(END, 0, 14.6, 5.00, 0.0, 8.20, 39, 0.4, 0.74),
 K(227.0, 0, 15.4, 4.90, 0.0, 8.30, 39, 0.4, 0.74),
]

# ---------------- the words
W = "The Words of Mother’s Love That Bring Peace"
def corner(i, t0, t1):
    return [dict(id=f"corner{i}a", at=[70, 890], align="left", shadow=0.0, grow=0.0, enter=dict(style="write", t=t0, takes=1.2), exit=dict(style="wipe", t=t1, takes=1.0),
                 lines=[dict(picture="emblem", height=110)]),
            dict(id=f"corner{i}b", at=[258, 908], align="left", grow=0.0, enter=dict(style="write", t=t0 + 0.3, takes=1.6), exit=dict(style="wipe", t=t1, takes=1.0),
                 lines=[dict(text="The Rose", font="serif", size=44, colour="white"), dict(text=W, font="serif-italic", size=25, colour="white", space=2)])]
words = [
 dict(id="concert", at=[960, 250], grow=0.02, enter=dict(style="write", t=0.5, takes=2.2, step=0.35), exit=dict(style="to", t=7.1, takes=0.8), glint="gold",
      lines=[dict(picture="emblem", height=176), dict(text="HEALING CONCERT", font="sans-medium", size=40, track=0.36, colour="gold", space=30),
             dict(text="The Words of Mother’s Love", font="serif", size=74, colour="cream", space=22), dict(text="That Bring Peace", font="serif-italic", size=74, colour="cream"),
             dict(rule=300, colour="gold", space=18), dict(text="LAS VEGAS", font="sans", size=24, track=0.6, colour="cream", space=20)]),
 dict(id="title", at=[960, 400], grains=14000, enter=dict(style="gather", t=7.1, takes=3.3, **{"from": "concert"}, swirl=150), exit=dict(style="leave", t=17.4, takes=2.4),
      lines=[dict(text="The Rose", font="serif-bold", size=190, colour="cream"), dict(rule=460, colour="gold", space=30, thick=2.0)]),
 *corner(1, 22.0, 29.0), *corner(2, 102.2, 110.0), *corner(3, 185.5, 193.0),
 dict(id="card", at=[960, 536], shadow=0.0, grow=0.01, enter=dict(style="rise", t=208.6, takes=2.4, far=30), exit=dict(style="up", t=400, takes=1),
      lines=[dict(text="HEALING CONCERT", font="sans-medium", size=42, track=0.36, colour="cream"),
             dict(text="The Words of Mother’s Love", font="serif-bold", size=78, colour="cream", space=20), dict(text="That Bring Peace", font="serif-bold-italic", size=78, colour="cream"),
             dict(rule=320, colour="cream", space=18), dict(text="LAS VEGAS", font="sans-medium", size=25, track=0.6, colour="cream", space=20)]),
]

# The camera follows the gift down to the jetty and then lifts back to the rose.
for k in cam:
    if 58 <= k["t"] < 65:
        k.update(pos=[1.48+(k["t"]-58.9)*.068, 1.63+(k["t"]-58.9)*.022, 5.94-(k["t"]-58.9)*.029],
                 look=[1.68,1.50,1.36],focus=4.60,fov=32,blur=.72)
# As the visitor reaches out, frame both faces below the last inches of silk.
cam.append(dict(t=54.4, pos=[1.22,1.99,7.08],look=[1.43,1.91,1.25],
                fov=33.5,focus=5.79,blur=.69,roll=0,exposure=.96))
cam.sort(key=lambda key:key["t"])
# A phrase, a text-free response, then a succession of individual thoughts.
readings = [
 dict(name="Inclusiveness", colour="#28BB4A", source="incl", side=-1, mode="phrase", start=36.2, end=44.05, copy="It's okay. I understand.", depth=3.8, scale=2.22),
 dict(name="Inclusiveness", colour="#28BB4A", source="incl", side=-1, mode="meaning", start=55.25, end=60.82, copy="A phrase of forgivness that embraces faults.", depth=4.05, scale=1.98),
 dict(name="Inclusiveness", colour="#28BB4A", source="incl", side=-1, mode="thought", start=61.04, end=66.45, copy="Anyone can make mistakes.", depth=4.5, scale=1.83),
 dict(name="Inclusiveness", colour="#28BB4A", source="incl", side=-1, mode="thought", start=66.67, end=72.16, copy="Kindly embrace those in awkward situations with generosity.", depth=4.6, scale=2.07),
 dict(name="Respect", colour="#637AFF", source="resp", side=1, mode="phrase", start=72.65, end=80.38, copy="I'd love to hear more about your thoughts.", depth=3.95, scale=2.2),
 dict(name="Respect", colour="#637AFF", source="resp", side=1, mode="meaning", start=82.31, end=88.6, copy="When opinions differ, listen carefully to others.", depth=4.34, scale=1.98),
 dict(name="Respect", colour="#637AFF", source="resp", side=1, mode="thought", start=88.94, end=95.52, copy="In a situation where opinions differ and each person asserts their own,", depth=4.7, scale=2.14),
 dict(name="Respect", colour="#637AFF", source="resp", side=1, mode="thought", start=95.88, end=101.26, copy="please pause for a moment and listen.", depth=5.1, scale=1.87),
 dict(name="Respect", colour="#637AFF", source="resp", side=1, mode="thought", start=101.59, end=107.57, copy="Respect and consideration for others are the keys to effective communication.", depth=4.8, scale=2.18),
 dict(name="Encouragement", colour="#A768FF", source="enc", side=-1, mode="phrase", start=131.2, end=138.61, copy="I'll pray (or root) for you. Everything will go well.", depth=3.95, scale=2.23),
 dict(name="Encouragement", colour="#A768FF", source="enc", side=-1, mode="meaning", start=141.29, end=147.38, copy="Offer sincere support and encouragement", depth=4.41, scale=2.04),
 dict(name="Encouragement", colour="#A768FF", source="enc", side=-1, mode="thought", start=147.85, end=154.06, copy="Knowing that there are people who support and cheer me on", depth=5.2, scale=2.11),
 dict(name="Encouragement", colour="#A768FF", source="enc", side=-1, mode="thought", start=154.41, end=160.18, copy="gives me strength in any situation.", depth=5.4, scale=1.92),
 dict(name="Encouragement", colour="#A768FF", source="enc", side=-1, mode="thought", start=171.3, end=177.55, copy="Please send your heartfelt support and encouragement", depth=4.78, scale=2.07),
 dict(name="Encouragement", colour="#A768FF", source="enc", side=-1, mode="thought", start=178.04, end=184.6, copy="to those who are going through a difficult situation.", depth=4.5, scale=2.07),
]

cfg = dict(
 about="The Rose (Song 2), 227 seconds: 212 of music and the 15 second hold. Every number here can be changed and the film re-rendered.",
 output=dict(size=[3840, 2160], fps=60, seconds=227.0, subframes=2, shutter=0.5, samples=4),
 garden=dict(seed=21, bush_leaves=34, hedges=[[31.0, 2.5, 1.5, 3.0, 5.0], [21.0, 1.5, 0.9, 1.25, 7.0]], pool=13.5, pool_front=0.40, reach=52.0, front=4.0, bushes=46, apart=3.4, clear=3.2, petals=20, mesh=[9, 13], near_open=FINAL, islands=islands,
             near=len(NEAR), isles=len(ISLES), motes=1400, dust=7000,
             hero=dict(at=[0.0, 2.45, 0.0], lean=[0.05, 0.16], petals=52, mesh=[27, 39], colour=[0.88, 0.40, 0.38], colour_in=[0.80, 0.13, 0.15],
                       glow=[1.0, 0.58, 0.24], crease_toward=0.70)),
 sky=dict(sun_turn=27, moon_toward=[0.39, 0.30, -0.87], moon_colour=[0.55, 0.68, 1.0], halo=0.46, halo_size=3.85, light_fall=[0.09, 0.16], light_gain=[2.2, 1.2],
          gather_reach=7.5, gather_colour=[1.0, 0.72, 0.36]),
 shapes=dict(centre=[0.0, 8.6, -1.0], count=760, ahead_of=7.0, within=30.0, hero_share=7.0, emblem_height=5.0, petal=0.27, globe=[-0.0154, 0.1624, 0.0],
             fly_at=196.4, fly_takes=5.0, spread=1.8, speed=14.0,
             mark_at=203.9, mark_takes=2.2, mark_glow=0.5, card_at=206.4, card_takes=5.2, card=[960, 330, 300]),
 readings=readings, gift=dict(anchor=[1.7,.45,1.4]),
 heroes=heroes, answers=answers, waves=waves, comets=comets, bursts=bursts, ripples=ripples, hits=hits, ribbon=ribbon, words=words,
 grade=dict(glow=0.07, glow_from=1.2, glow_spread=0.85, vignette=0.26, grain=0.003, contrast=0.2, saturation=1.08, tint=[1, 1, 1], peak=[1.0, 0.95, 0.86]),
 look=look, camera=cam)
json.dump(cfg, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print("keys:", len(cam), "camera,", len(look), "look tracks,", len(words), "word blocks")
