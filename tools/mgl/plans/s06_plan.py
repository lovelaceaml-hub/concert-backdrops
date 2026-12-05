"""Makes tools/mgl/presets/s06.json: the whole timeline of Song 6, Heavenly Mother Tells Us to Be Grains.

The times come from the music (Drive, Status/Sync, "06 Heavenly Mother Tells Us to Be Grains (concert
reference)": sync.json's beats, downbeats and sections, and the loudness measured on the same recording,
Drive file 1YqFkD3lQprvotC32xRfC8Dqno0I24hqs, 134.85 s). Film: 135 s of music and the 15 s hold.

    python3 tools/mgl/plans/s06_plan.py tools/mgl/presets/s06.json
"""
import bisect, json, sys
import numpy as np

MUSIC, HOLD = 135.0, 15.0
END = MUSIC + HOLD
# moments in the music (seconds)
LAND = 18.08          # the voices enter: the grain lands
SPROUT = 22.62        # section 2: the sprout shows
LOW1 = (34.0, 41.6)   # the quiet middle of the first verse
SURGE = 42.66         # the stalk shoots up
EAR = 47.08           # its ear is whole and lit
FIELD = 44.84         # the field starts to grow outward
CLIMAX1 = 58.14       # section 3, the loudest 8 seconds (58.3 to 66.3)
PASS = 62.58          # the light passes the first ear
RELEASE = 69.26       # section 4: the voices rest
VERSE2 = 80.38
LOW2 = (95.92, 104.88)  # the quietest 8 seconds (96.5 to 104.5)
BUILD = 104.88        # section 6
SUNRISE = 118.16      # section 7: the sun clears the hills
RING = 120.36
LIFT = 122.6          # the grains lift from the ears
MARK, CARD, CARDWORDS = 127.4, 129.4, 131.4

def ease(u): return u * u * (3 - 2 * u)

# ---------------- the grain's fall (the scene uses the same sums)
GRAIN = dict(t=-1.0, takes=LAND + 1.0, size=0.026, sink=0.003, reach=0.13, halo=6.0, halo_gain=0.10, trail=1.5, life=2.6, spread=0.55,
             scale=0.011, rest=[0.5, 1.45, 0.25], turns=[0.9, 0.45, 0.3], **{"from": [0.62, 3.3, -0.5]}, via=[0.2, 1.35, 0.16], to=[0.0, 0.0045, 0.0])
def grain(t):
    s = min(max((t - GRAIN["t"]) / GRAIN["takes"], 0), 1); e = 0.4 * s + 0.6 * (2 * s - s * s)
    p0, p1, p2 = (np.array(GRAIN[k], float) for k in ("from", "via", "to"))
    a = p0 + (p1 - p0) * e; b = p1 + (p2 - p1) * e
    return a + (b - a) * e

# ---------------- the look of the sky and the field through the film
NIGHT = dict(sun_height=-9, sun=0.0, night=1.0, dawn=0.07, haze=0.0015, mist=0.02, mist_colour=[0.03, 0.05, 0.13], sky_top=[0.0035, 0.011, 0.044],
             sky_low=[0.012, 0.032, 0.107], sun_colour=[1.0, 0.62, 0.3], rays=0.0, amb=1.0)
FIRST = dict(NIGHT, sun_height=-7, night=0.75, dawn=0.35, haze=0.002, mist=0.02, mist_colour=[0.10, 0.11, 0.22], sky_top=[0.012, 0.028, 0.11], sky_low=[0.032, 0.068, 0.19])
REST = dict(NIGHT, sun_height=-7, night=0.85, dawn=0.22, mist=0.02, mist_colour=[0.07, 0.09, 0.19], sky_top=[0.009, 0.018, 0.07], sky_low=[0.055, 0.065, 0.16])
HUSH = dict(NIGHT, sun_height=-7, night=0.95, dawn=0.14, mist=0.03, mist_colour=[0.045, 0.055, 0.16], sky_top=[0.006, 0.011, 0.05], sky_low=[0.03, 0.04, 0.125])
PRE = dict(NIGHT, sun_height=-2.6, night=0.4, dawn=0.85, mist=0.02, mist_colour=[0.30, 0.20, 0.24], sky_top=[0.03, 0.05, 0.17], sky_low=[0.26, 0.17, 0.22])
SUNUP = dict(sun_height=2.6, sun=1.0, night=0.08, dawn=1.0, haze=0.0018, mist=0.02, mist_colour=[0.75, 0.42, 0.22], sky_top=[0.07, 0.13, 0.36],
             sky_low=[0.56, 0.42, 0.42], sun_colour=[1.0, 0.62, 0.3], rays=0.12, amb=0.8)
GOLD = dict(SUNUP, sun_height=4.2, rays=0.12)
PASTEL = dict(sun_height=6.0, sun=0.9, night=0.0, dawn=0.70, haze=0.0013, mist=0.012, mist_colour=[0.48, 0.32, 0.27], sky_top=[0.050, 0.13, 0.34],
              sky_low=[0.51, 0.31, 0.28], sun_colour=[1.0, 0.84, 0.62], rays=0.06, amb=0.42)
skies = [(0, NIGHT), (FIELD, NIGHT), (CLIMAX1, FIRST), (66.0, FIRST), (74.0, REST), (88.0, REST), (LOW2[0], HUSH), (LOW2[1], HUSH), (112.0, PRE),
         (117.2, PRE), (SUNRISE + 0.8, SUNUP), (LIFT, GOLD), (131.0, PASTEL), (END, PASTEL)]

def table(rows):
    ts = [r[0] for r in rows]
    def at(t):
        i = max(bisect.bisect_right(ts, t) - 1, 0)
        if i >= len(rows) - 1: return rows[-1][1]
        (t0, a), (t1, b) = rows[i], rows[i + 1]; u = ease((t - t0) / (t1 - t0))
        mix = lambda x, y: [p + (q - p) * u for p, q in zip(x, y)] if isinstance(x, list) else x + (y - x) * u
        return {k: mix(a[k], b[k]) for k in a} if isinstance(a, dict) else mix(a, b)
    return at, ts

PINK, BLUE, INDIGO = "#FF56AA", "#3DB4FF", "#637AFF"
def lin(h, k=1.0):
    h = h.lstrip("#"); c = [(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]; m = max(c); return [round(v / m * k, 4) for v in c]
COOL, WARMDEW = [0.55, 0.7, 1.0], [1.0, 0.85, 0.6]
singles = dict(
 # the glow inside the ears (the scene's own light)
 level=[(0, .6), (EAR, .8), (CLIMAX1 - 1.2, .5), (CLIMAX1 + 0.6, 1.5), (66.0, 1.5), (RELEASE + 2, .7), (VERSE2, .5), (92.0, .3), (LOW2[0], .07), (LOW2[1], .07),
        (112.0, .5), (SUNRISE, 1.0), (LIFT + 4, .9), (132.0, .55), (END, .5)],
 # the first ear keeps its light when the field dims
 hero_glow=[(0, .9), (CLIMAX1, .9), (VERSE2, .9), (LOW2[0], 1.0), (LOW2[1], 1.0), (SUNRISE, 1.2), (LIFT + 3, .8), (END, .6)],
 # how far grown the first stalk is
 hero=[(0, 0), (SPROUT, 0), (27.0, .10), (LOW1[0], .29), (LOW1[1], .35), (SURGE, .37), (EAR, 1.0), (END, 1.0)],
 ripe=[(0, 0), (CLIMAX1, .12), (RELEASE, .30), (LOW2[1], .45), (SUNRISE, .85), (LIFT + 2, 1.0), (END, 1.0)],
 canopy=[(0, 0), (FIELD + 2, 0), (CLIMAX1, 1.0), (END, 1.0)],
 wind=[(0, .05), (FIELD, .05), (CLIMAX1, .16), (66, .16), (RELEASE + 4, .10), (LOW2[0], .04), (LOW2[1], .04), (112, .12), (SUNRISE, .17), (LIFT, .15), (132, .08), (END, .07)],
 gust=[(0, .04), (FIELD, .05), (CLIMAX1, .34), (66, .30), (RELEASE + 4, .18), (LOW2[0], .04), (LOW2[1], .04), (112, .26), (SUNRISE, .38), (LIFT, .32), (132, .14), (END, .12)],
 listen=[(0, 0), (VERSE2 + 1.5, 0), (87.0, 1.0), (LOW2[1], 1.0), (110.5, 0), (END, 0)],
 # the warmth in the soil: how strong, and how far it has spread (metres)
 warm=[(0, 0), (LAND - 0.3, 0), (LAND + 0.5, 1.5), (SPROUT, 1.2), (LOW1[0], .9), (LOW1[1], .8), (EAR, 1.1), (CLIMAX1, .8), (LOW2[0], .45), (LOW2[1], .45), (SUNRISE, .5), (END, .3)],
 warm_r=[(0, .01), (LAND, .01), (LAND + 1.2, .16), (SPROUT, .38), (LOW1[0], .85), (LOW1[1], 1.1), (EAR, 2.4), (CLIMAX1, 30.0), (END, 60.0)],
 comet=[(0, 1.6), (LAND - 0.5, 1.6), (LAND + 0.4, 1.9), (SPROUT, 1.3), (LOW1[0], 1.0), (EAR, .7), (CLIMAX1, .3), (END, .3)],
 grain_glow=[(0, .85), (LAND - 0.5, .85), (LAND + 0.3, 1.0), (SPROUT, .9), (LOW1[0], .8), (EAR, .7), (END, .6)],
 dew=[(0, .5), (SPROUT, .5), (26.0, 1.5), (LOW1[1], 1.5), (EAR, .7), (VERSE2, .7), (86.0, 1.3), (LOW2[1], 1.3), (112, .8), (SUNRISE, 1.2), (END, .8)],
 dew_colour=[(0, COOL), (SPROUT + 1, COOL), (26.0, lin(PINK)), (LOW1[1], lin(PINK)), (EAR, COOL), (VERSE2, COOL), (86.0, lin(INDIGO)), (LOW2[1], lin(INDIGO)),
             (112.0, COOL), (SUNRISE, WARMDEW), (END, WARMDEW)],
 mote=[(0, .5), (LAND, .5), (SPROUT, .45), (LOW1[1], .4), (CLIMAX1, .9), (66, .9), (RELEASE + 3, .55), (LOW2[0], .28), (LOW2[1], .28), (SUNRISE, 1.0), (LIFT + 3, 1.4), (132, 1.0), (END, .9)],
 mote_colour=[(0, [.35, .5, .9]), (FIELD, [.35, .5, .9]), (CLIMAX1, [.6, .65, .9]), (LOW2[0], [.3, .4, .85]), (LOW2[1], [.3, .4, .85]), (116, [.9, .6, .5]),
              (SUNRISE + 1, [1.0, .72, .36]), (131, [1.0, .88, .66]), (END, [1.0, .88, .66])],
 lift=[(0, .0), (LAND, .0), (LAND + 1, .05), (CLIMAX1, .03), (SUNRISE, .03), (LIFT, .16), (130, .10), (END, .04)],
 actors=[(0, 1), (MARK + 0.6, 1), (MARK + 2.6, 0), (END, 0)],
)
sky_at, sky_ts = table(skies)
fns = {k: table(v) for k, v in singles.items()}
times = sorted(set(sky_ts + [t for f in fns.values() for t in f[1]] + [50.0, 54.0, 61.0, 63.5, 71.5, 77.0, 84.0, 100.4, 108.0, 114.6, 120.4, 125.0, 127.0, 129.0, 134.0, 142.0]))
look = []
for t in times:
    k = dict(sky_at(t)); k.update({name: f[0](t) for name, f in fns.items()}); k["t"] = t
    look.append({a: ([round(float(x), 4) for x in b] if isinstance(b, list) else round(float(b), 4)) for a, b in k.items()})

# ---------------- the camera: one journey, nearly still in the lows, big moves at the climaxes
def K(t, pos, look_, fov, focus, blur, exposure, roll=0):
    if focus is None: focus = float(np.linalg.norm(np.array(pos) - np.array(look_)))
    return dict(t=t, pos=[round(float(v), 4) for v in pos], look=[round(float(v), 4) for v in look_], fov=fov, focus=round(focus, 3), blur=blur, roll=roll, exposure=exposure)
def with_grain(t, off, aim, fov, blur, exposure):
    g = grain(t); pos = g + np.array(off); return K(t, pos, g + np.array(aim), fov, float(np.linalg.norm(pos - g)), blur, exposure)
cam = [
 # falling with the grain, the dark land turning slowly behind it
 with_grain(0.0, [-0.05, 0.015, 0.40], [-0.115, -0.004, 0], 30, 2.2, 1.25),
 with_grain(3.5, [-0.07, 0.02, 0.385], [-0.110, -0.004, 0], 30, 2.2, 1.25),
 with_grain(7.1, [-0.095, 0.03, 0.365], [-0.105, -0.004, 0], 30, 2.2, 1.25),
 with_grain(10.5, [-0.115, 0.04, 0.35], [-0.100, -0.005, 0], 30, 2.2, 1.25),
 with_grain(14.0, [-0.13, 0.055, 0.34], [-0.090, -0.008, 0], 30, 2.2, 1.2),
 with_grain(16.4, [-0.135, 0.068, 0.335], [-0.080, -0.010, 0], 30, 2.2, 1.2),
 K(LAND, [-0.135, 0.082, 0.335], [-0.072, 0.000, 0.0], 30, 0.345, 2.2, 1.15),
 K(SPROUT, [-0.12, 0.092, 0.36], [-0.060, 0.022, 0.0], 30, 0.36, 2.2, 1.15),
 K(27.0, [-0.05, 0.10, 0.36], [-0.050, 0.050, 0.0], 31, 0.36, 2.2, 1.15),
 K(LOW1[0], [0.13, 0.19, 0.50], [-0.075, 0.150, 0.0], 32, 0.53, 2.0, 1.15),
 K(38.0, [0.142, 0.193, 0.495], [-0.075, 0.156, 0.0], 32, 0.525, 2.0, 1.15),
 K(LOW1[1], [0.155, 0.197, 0.49], [-0.074, 0.164, 0.0], 32, 0.52, 2.0, 1.15),
 K(SURGE, [0.17, 0.215, 0.505], [-0.070, 0.19, 0.0], 32, 0.535, 2.0, 1.15),
 K(EAR, [0.25, 1.27, 0.62], [-0.06, 1.23, 0.0], 34, 0.69, 1.9, 1.1, 1),
 K(49.7, [0.45, 1.23, 1.58], [0.02, .89, -2.24], 38, 3.83, 1.4, 1.08),
 K(54.0, [0.75, 1.38, 1.91], [0.04, .90, -2.24], 37, 4.21, 1.2, 1.08),
 K(CLIMAX1, [1.4, 1.75, 5.2], [0.0, 1.1, -9.0], 40, 5.4, 0.8, 1.05),
 K(61.0, [2.4, 3.2, 9.0], [0.0, 1.6, -22.0], 43, 10.0, 0.5, 1.2, -2),
 K(64.8, [3.3, 4.3, 12.6], [0.0, 2.0, -28.0], 44, 14.0, 0.45, 1.2, -1),
 K(RELEASE, [2.5, 4.5, 13.6], [-0.4, 2.0, -28.0], 44, 15.0, 0.45, 1.08),
 K(74.0, [-3.2, 3.4, 10.4], [0.0, 1.3, -12.0], 42, 11.5, 0.55, 1.03, 1),
 K(VERSE2, [-4.3, 2.1, 6.5], [0.0, 1.05, -2.0], 40, 7.0, 0.8, 1.06),
 K(87.0, [-3.0, 1.62, 3.9], [0.0, 1.20, 0.0], 38, 4.9, 1.0, 1.1),
 K(92.0, [-1.9, 1.5, 2.55], [0.0, 1.22, 0.0], 36, 3.2, 1.2, 1.12),
 K(LOW2[0], [-1.26, 1.43, 1.76], [0.0, 1.23, 0.0], 34, 2.17, 1.3, 1.0),
 K(100.4, [-1.235, 1.425, 1.74], [0.0, 1.23, 0.0], 34, 2.14, 1.3, 1.0),
 K(LOW2[1], [-1.20, 1.42, 1.715], [0.0, 1.23, 0.0], 34, 2.10, 1.3, 1.0),
 K(108.0, [-1.0, 1.44, 1.95], [0.05, 1.22, -0.4], 35, 2.2, 1.3, 1.1),
 K(112.0, [-0.5, 1.5, 2.3], [0.25, 1.22, -2.0], 36, 2.4, 1.2, 0.95, -1),
 K(SUNRISE, [0.02, 1.42, 1.66], [0.42, 1.28, -3.0], 36, 1.68, 1.2, 0.66),
 K(RING, [0.10, 1.41, 1.60], [0.46, 1.29, -3.0], 36, 1.62, 1.2, 0.62),
 K(LIFT, [0.45, 1.62, 2.6], [0.3, 1.8, -8.0], 38, 4.0, 0.8, 0.6, 1),
 K(125.0, [0.5, 3.0, 6.2], [0.0, 6.0, -40.0], 40, 30.0, 0.4, 0.6, 1),
 K(127.4, [0.3, 4.0, 8.6], [0.0, 8.6, -40.0], 40, 45.0, 0.35, 0.64),
 K(CARD, [0.0, 3.6, 9.8], [0.0, 9.6, -40.0], 40, 48.0, 0.35, 0.68),
 K(134.0, [0.0, 1.95, 10.9], [0.0, 14.1, -40.0], 40, 50.0, 0.35, 0.72),
 K(142.0, [0.12, 1.98, 11.3], [0.0, 14.2, -40.0], 40, 50.0, 0.35, 0.72),
 K(END, [0.25, 2.0, 11.7], [0.0, 14.3, -40.0], 40, 50.0, 0.35, 0.72),
]

# ---------------- the words
W = "The Words of Mother’s Love That Bring Peace"
TITLE = "Heavenly Mother Tells Us to Be Grains"
def corner(i, t0, t1):
    return [dict(id=f"corner{i}a", at=[70, 890], align="left", shadow=0.0, grow=0.0, enter=dict(style="write", t=t0, takes=1.2), exit=dict(style="wipe", t=t1, takes=1.0),
                 lines=[dict(picture="emblem", height=110)]),
            dict(id=f"corner{i}b", at=[258, 908], align="left", grow=0.0, enter=dict(style="write", t=t0 + 0.3, takes=1.6), exit=dict(style="wipe", t=t1, takes=1.0),
                 lines=[dict(text=TITLE, font="serif", size=44, colour="white"), dict(text=W, font="serif-italic", size=25, colour="white", space=2)])]
def name(id_, text, at, align, enter, exit_, width):
    return dict(id=id_, at=at, align=align, enter=enter, exit=exit_, glint=text.lower(), grains=5000,
                lines=[dict(text=text.upper(), font="sans-medium", size=61, track=0.20, colour=text.lower()), dict(rule=width, colour=text.lower(), space=9, thick=2.4)])
words = [
 dict(id="concert", at=[700, 262], grow=0.02, enter=dict(style="write", t=0.5, takes=2.2, step=0.35), exit=dict(style="to", t=7.1, takes=0.8), glint="gold",
      lines=[dict(picture="emblem", height=176), dict(text="HEALING CONCERT", font="sans-medium", size=40, track=0.36, colour="gold", space=30),
             dict(text="The Words of Mother’s Love", font="serif", size=74, colour="cream", space=22), dict(text="That Bring Peace", font="serif-italic", size=74, colour="cream"),
             dict(rule=300, colour="gold", space=18), dict(text="LAS VEGAS", font="sans", size=24, track=0.6, colour="cream", space=20)]),
 dict(id="title", at=[700, 360], grains=14000, enter=dict(style="gather", t=7.1, takes=3.3, **{"from": "concert"}, swirl=150), exit=dict(style="leave", t=15.6, takes=2.4),
      lines=[dict(text="Heavenly Mother Tells Us", font="serif-bold", size=104, colour="cream"), dict(text="to Be Grains", font="serif-bold-italic", size=132, colour="cream", leading=1.05),
             dict(rule=460, colour="gold", space=26, thick=2.0)]),
 # Dew collects on the seedling, a passage opens across the field, and the ears bow.
 name("consid", "Consideration", [188, 210], "left", dict(style="write", t=18.3, takes=1.05), dict(style="wipe", t=23.85, takes=.7), 348),
 dict(id="consid1", at=[500, 162], settle=True, enter=dict(style="rise", t=24.35, takes=1.48, lag=.68, far=31), exit=dict(style="up", t=30.50, takes=.85),
      lines=[dict(text="“Can I give you a hand", font="serif-bold-italic", size=78, colour="cream"),
             dict(text="with anything?”", font="serif-bold-italic", size=78, colour="cream")]),
 dict(id="considMeaning", at=[102, 106], align="left", enter=dict(style="rise", t=31.0, takes=1.3, far=20), exit=dict(style="wipe", t=43.7, takes=.65),
      lines=[dict(text="Consideration begins with paying", font="sans-medium", size=44),
             dict(text="attention to those around you.", font="sans-medium", size=44)]),
 name("conc", "Concession", [960, 142], "center", dict(style="drop", t=53.4, takes=1.1), dict(style="up", t=59.3, takes=.8), 340),
 dict(id="conc1", at=[960, 107], enter=dict(style="write", t=60.0, takes=1.65, pen=.9), exit=dict(style="leave", t=67.4, takes=1.15), glint="concession", grains=8500,
      lines=[dict(text="“Please, after you.”", font="serif-bold-italic", size=135, colour="cream")]),
 dict(id="concMeaning", at=[960, 66], enter=dict(style="rise", t=68.1, takes=1.1, far=22), exit=dict(style="up", t=79.2, takes=.65),
      lines=[dict(text="When feeling impatient, take a breath", font="sans-medium", size=53),
             dict(text="and yield to others.", font="sans-medium", size=53)]),
 name("resp", "Respect", [1300, 111], "center", dict(style="gather", t=81.1, takes=1.4, swirl=55, spread=.4), dict(style="wipe", t=87.1, takes=.7), 265),
 dict(id="resp1", at=[1125, 85], settle=True, enter=dict(style="rise", t=87.4, takes=1.8, lag=.70, far=32), exit=dict(style="up", t=95.0, takes=.9),
      lines=[dict(text="“I’d love to hear more", font="serif-bold-italic", size=76),
             dict(text="about your thoughts.”", font="serif-bold-italic", size=76)]),
 dict(id="respMeaning", at=[1190, 66], enter=dict(style="rise", t=95.4, takes=1.20, far=20), exit=dict(style="wipe", t=107.6, takes=.7),
      lines=[dict(text="When opinions differ,", font="sans-medium", size=50),
             dict(text="listen carefully to others.", font="sans-medium", size=50)]),
 dict(id="considStory", at=[102, 237], align="left", grow=0., enter=dict(style="write", t=31.85,takes=1.45,pen=.13), exit=dict(style="up",t=44.55,takes=.72,far=15),glint="consideration",
      lines=[dict(text=t,font="sans",size=39,leading=1.18) for t in (
       "Offer a hand to an older adult carrying something",
       "heavy, a coworker struggling with a heavy workload,",
       "or a neighbor going through a difficult time.",
       "Sometimes the smallest act of kindness becomes",
       "someone’s greatest encouragement.")]),
 dict(id="concStory", at=[960, 219], grow=0., enter=dict(style="rise",t=68.8,takes=1.5,far=14), exit=dict(style="up",t=80.05,takes=.67,far=16),
      lines=[dict(text=t,font="sans",size=41,leading=1.17) for t in (
       "At the subway turnstile, supermarket checkout, or behind the wheel…",
       "try yielding first in busy situations. A moment of patience",
       "brings peace to your day.")]),
 dict(id="respStory", at=[1160, 212], grow=0., enter=dict(style="rise",t=96.12,takes=1.5,far=15), exit=dict(style="up",t=108.45,takes=.7,far=16),
      lines=[dict(text=t,font="sans",size=39,leading=1.19) for t in (
       "In a situation where opinions differ and each person",
       "asserts their own, please pause for a moment and listen.",
       "Respect and consideration for others are the keys",
       "to effective communication.")]),
 *corner(1, 18.3, 24.5), *corner(2, 74.1, 80.4), *corner(3, 106.0, 113.0),
 dict(id="card", at=[960, 612], shadow=0.0, grow=0.01, enter=dict(style="rise", t=CARDWORDS, takes=2.6, far=30), exit=dict(style="up", t=400, takes=1),
      lines=[dict(text="HEALING CONCERT", font="sans-medium", size=42, track=0.36, colour="cream"),
             dict(text="The Words of Mother’s Love", font="serif-bold", size=78, colour="cream", space=20), dict(text="That Bring Peace", font="serif-bold-italic", size=78, colour="cream"),
             dict(rule=320, colour="gold", space=18), dict(text="LAS VEGAS", font="sans-medium", size=25, track=0.6, colour="cream", space=20)]),
]

HERO_EAR = [0.0, 1.24, 0.0]
cfg = dict(
 about="Heavenly Mother Tells Us to Be Grains (Song 6), 150 seconds: 135 of music and the 15 second hold. Every number here can be changed and the film re-rendered.",
 output=dict(size=[3840, 2160], fps=60, seconds=END, subframes=2, shutter=0.5, samples=4, hold=HOLD),
 # rings of the field: inner radius, outer radius, plants a square metre, 1 where each place is a clump of three
 field=dict(seed=11, rings=[[0, 9, 46, 0], [9, 22, 13, 0], [22, 52, 2.6, 1]], clear=0.11, row=0.16, hero_turn=0.6, lod=[60, 850, 3500],
            lod_reach=[2.4, 13.0, 36.0], hero_size=1.28, clear_path=0.42, clear_below=1.2, thin_from=38.0, motes=7000),
 sky=dict(sun_turn=24, wind_turn=100, warm_colour=[1.0, 0.50, 0.13], glow_colour=[1.0, 0.56, 0.17], sheen=0.9),
 motes=[[0.9, 0.0005, 0.6], [5.0, 0.003, 0.7], [22.0, 0.016, 0.6]],
 grain=GRAIN,
 grow=dict(t=FIELD, speed=0.54, curve=0.55, takes=4.6, scatter=1.6),
 glow=dict(t=CLIMAX1, speed=16.0, hero=EAR - 0.6),
 lane=dict(t=PASS - 3.0, takes=6.0, width=2.0, colour=BLUE, height=1.12, reach=3.2, light=3.2, gain=1.3, head=0.55, spread=0.9, life=2.6,
           **{"from": [-22.0, -3.4]}, to=[22.0, -1.6]),
 ripples=[dict(t=EAR, speed=5, gain=0.5), dict(t=CLIMAX1, speed=16, gain=0.9), dict(t=PASS + 2.2, speed=20, gain=0.5), dict(t=84.84, speed=12, gain=0.35),
          dict(t=106.49, speed=18, gain=0.4), dict(t=109.06, speed=18, gain=0.45), dict(t=111.97, speed=18, gain=0.5), dict(t=114.24, speed=20, gain=0.6),
          dict(t=116.63, speed=20, gain=0.7), dict(t=SUNRISE, speed=24, gain=1.2), dict(t=RING, speed=24, gain=0.8), dict(t=LIFT, speed=24, gain=0.9), dict(t=124.8, speed=24, gain=0.6)],
 # bands of colour that cross the field with the wind
 bands=[dict(t=84.84, takes=7.0, colour=INDIGO, gain=0.6, width=5.0, to=34, **{"from": -34}),
        dict(t=91.5, takes=8.0, colour=INDIGO, gain=0.5, width=6.0, to=34, **{"from": -34}),
        dict(t=106.49, takes=5.0, colour=BLUE, gain=0.38, width=4.0, to=40, **{"from": -30}),
        dict(t=109.06, takes=5.0, colour=PINK, gain=0.38, width=4.0, to=40, **{"from": -30}),
        dict(t=111.97, takes=5.0, colour=INDIGO, gain=0.38, width=4.0, to=40, **{"from": -30})],
 bursts=[dict(t=LAND, at=[0, 0.012, 0], speed=0.9, life=2.6, share=0.5, scale=0.05, gain=1.2, sharp=True),
         dict(t=EAR, at=HERO_EAR, speed=4.0, life=2.6, share=0.4, scale=0.12, gain=0.9),
         ],
 rings=[dict(t=RING, life=5.2, at=HERO_EAR, size=0.17, scale=0.05, tone=[1.0, 0.74, 0.34], gain=1.4, halo=0.5, share=0.5, light=1.6, reach=0.5)],
 hits=[[LAND, 1], [SPROUT, .5], [SURGE, .7], [EAR, .8], [CLIMAX1, 1], [60.38, .6], [PASS, 1], [64.8, .6], [84.84, .5], [106.49, .6], [109.06, .6], [111.97, .7],
       [114.24, .8], [116.63, .8], [SUNRISE, 1.2], [RING, .8], [LIFT, 1], [124.8, .7]],
 shapes=dict(centre=[0, 9.4, -40], count=2400, emblem_height=9.0, ahead_of=-5.0, from_z=-24.0, wide=1.5, spread=1.7, emblem_at=LIFT, emblem_takes=3.8,
             grain0=0.03, grain1=0.25, glow=1.3, mark_at=MARK, mark_takes=2.0, mark_glow=0.5, card_at=CARD, card_takes=4.4, card=[960, 392, 320]),
 harvest_times=[43.8, 49.1, 51.7, 52.1, 53.8, 57.6],
 word_planes=dict(consideration=dict(metres=.74, blocks=["consid", "consid1", "considMeaning", "considStory"]),
                  concession=dict(metres=14., blocks=["conc", "conc1", "concMeaning", "concStory"]),
                  respect=dict(metres=4.2, blocks=["resp", "resp1", "respMeaning", "respStory"])),
 card_solid=CARDWORDS, words=words,
 grade=dict(glow=0.075, glow_from=1.15, glow_spread=0.8, vignette=0.26, grain=0.006, contrast=0.2, saturation=1.08, tint=[1, 1, 1], peak=[1.0, 0.95, 0.86]),
 look=look, camera=cam)
json.dump(cfg, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print("keys:", len(cam), "camera,", len(look), "look,", len(words), "word blocks")
