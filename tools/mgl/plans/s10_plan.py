"""Makes tools/mgl/presets/s10.json: Song 10's whole timeline, from the music's measured times.

    python3 tools/mgl/plans/s10_plan.py tools/mgl/presets/s10.json

The times come from the recording (Drive file 1NbsvsPQO_wMWEl9OzJNFH6ZQAs_qg6WG, 211.6 s), measured for
loudness and onsets: the strong onset at 6.99, peaks at 12.07, 19.44, 22.95, 32.56, 39.06 (the loudest
8 seconds are 36.8 to 44.8), 42.46, 60.82, 65.36, 74.14, 82.51, 95.39, 101.93, 115.11, 129.84, 133.68,
144.03, 147.49, 165.47, 179.78, 185.32, 193.06 and the last chord at 207.1; silences at 24.7 and 50.4 to
51.4 (the quietest 8 seconds are 48.7 to 56.7); dips at 69.4, 79.6, 86.65, 104.9, 123.0, 137.95, 151.26,
157.27, 168.93, 189.01 and 204.66. Numbers only: no lyric text.
"""
import bisect, json, math, sys

LENGTH, MUSIC = 227.0, 211.6
E, R = [0.0, 60.0, -262.0], 100.0
ROUND = dict(t0=58.0, t1=117.0, ramp=0.15)                    # the Earth turns once round under the lens while the light crosses the seas
EARTH = dict(centre=E, radius=R, tilt=35.0, roll=-8.0, lon0=-26.5, spin=0.3, air=1.05, glints=60000, round=ROUND)

# ---------------- small maths (the same turning of the Earth as the scene's)
def mat(t):
    lon = EARTH["lon0"] - EARTH["spin"] * t
    u = min(max((t - ROUND["t0"]) / (ROUND["t1"] - ROUND["t0"]), 0.0), 1.0); a = ROUND["ramp"]
    lon -= 360.0 * (u * u / (2 * a * (1 - a)) if u < a else (1 - (1 - u) ** 2 / (2 * a * (1 - a)) if u > 1 - a else (u - a / 2) / (1 - a)))
    th, ti, ro = math.radians(-90.0 - lon), math.radians(EARTH["tilt"]), math.radians(EARTH["roll"])
    c, s = math.cos(th), math.sin(th); ry = [[c, 0, s], [0, 1, 0], [-s, 0, c]]
    c, s = math.cos(ti), math.sin(ti); rx = [[1, 0, 0], [0, c, -s], [0, s, c]]
    c, s = math.cos(ro), math.sin(ro); rz = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    mul = lambda a, b: [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mul(rz, mul(rx, ry))
def geo(lon, lat, alt, t):
    """A point above a place on the Earth at a time, in the world."""
    lo, la = math.radians(lon), math.radians(lat)
    d = [math.cos(la) * math.cos(lo), math.sin(la), -math.cos(la) * math.sin(lo)]
    m = mat(t)
    return [round(E[i] + sum(m[i][k] * d[k] for k in range(3)) * (R + alt), 3) for i in range(3)]
def unit(v):
    n = math.sqrt(sum(x * x for x in v)); return [x / n for x in v]
def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]

# ---------------- the sun: hidden behind the Earth all night, over the rim at the last climax, then the day
CAM_RISE = [0.0, 6.0, 44.0]                                   # where the lens is when the sun comes up
e_ref = unit([E[i] - CAM_RISE[i] for i in range(3)]); r_ref = unit(cross(e_ref, [0, 1, 0])); u_ref = cross(r_ref, e_ref)
def sun(alpha, az):
    a, z = math.radians(alpha), math.radians(az)
    return [round(math.cos(a) * e_ref[i] + math.sin(a) * (math.cos(z) * r_ref[i] + math.sin(z) * u_ref[i]), 4) for i in range(3)]

# ---------------- the look through the film
NIGHT = dict(night=1.0, day=0.0, sun=0.7, sun_stage=0.0, sun_dir=sun(9, 42), sun_colour=[1.0, 0.62, 0.3], moon=0.14, air=0.55, shine=0.5,
             rays=0.0, globe=0.0, earth_fade=0.0, actors=1.0, figures=1.0, lamps=1.0)
PRE = dict(NIGHT, sun_dir=sun(15.5, 42), air=1.0, shine=0.6)
RISE = dict(NIGHT, night=0.75, sun=1.0, sun_stage=0.55, sun_dir=sun(21.5, 42), air=2.3, shine=0.8, rays=0.1, moon=0.2)
UP = dict(RISE, night=0.4, sun_stage=0.9, sun_dir=sun(30, 44), air=1.6, rays=0.08, day=0.04, moon=0.3)
MORN = dict(UP, night=0.05, day=0.34, sun_dir=sun(112, 55), sun_colour=[1.0, 0.78, 0.52], air=0.9, rays=0.05, sun_stage=1.0, shine=1.0)
DAY = dict(MORN, night=0.0, day=0.86, sun_dir=sun(150, 60), sun_colour=[1.0, 0.88, 0.72], air=0.6, rays=0.0, moon=0.3, lamps=0.5)
PASTEL = dict(DAY, day=1.0, sun_dir=sun(155, 60))
GLOBE = dict(PASTEL, globe=1.0)
CARD = dict(GLOBE, earth_fade=1.0, actors=0.0, figures=0.0)
skies = [(0, NIGHT), (148, NIGHT), (158.5, PRE), (165.47, RISE), (169.5, UP), (175, dict(UP, night=0.2, day=0.14, sun_dir=sun(70, 50), sun_stage=1.0, rays=0.04, air=1.1)), (179.8, MORN), (191, DAY), (196, PASTEL), (201.5, GLOBE),
         (204.6, GLOBE), (208.2, CARD), (LENGTH, CARD)]
# the choir and orchestra's own light, and the light the Earth shows
levels = [(0, .5), (7, .5), (8.6, .7), (12.07, .9), (19.44, 1.0), (22.95, 1.0), (24.7, .22), (27.6, .28), (28.53, .5), (32.56, .8), (36.8, 1.0),
          (39.06, 1.15), (42.46, 1.1), (46, .8), (48.7, .2), (56.7, .2), (104.9, .5), (111, .9), (115.11, 1.15), (118.2, .5), (121, .2),
          (124.6, .2), (126.6, .6), (129.84, 1.2), (133.68, 1.0), (137.95, .55), (144.03, .95), (147.49, 1.0), (151.26, .38), (157.27, .38),
          (160.5, .7), (165.47, 1.25), (168.93, .8), (172, .9), (179.78, 1.1), (185.32, 1.1), (189.01, .8), (193.06, 1.2), (200, .8), (LENGTH, .7)]
earths = [(0, 0.0), (43.5, 0.0), (44.6, 1.0), (47.5, 1.0), (49.5, .42), (56.7, .42), (60.82, 1.0), (65.36, 1.0), (69.4, .65), (74.14, 1.0),
          (79.6, .65), (82.51, 1.0), (86.65, .65), (89.4, 1.0), (92.0, .7), (95.39, 1.0), (98.5, .7), (101.93, 1.1), (104.9, .6), (115.11, 1.3), (118.2, .7), (123.0, .45), (129.84, 1.2),
          (137.95, .7), (147.49, 1.2), (154, .6), (165.47, 1.5), (168.93, 1.0), (185.32, 1.3), (193.06, 1.0), (200, .6), (LENGTH, .5)]
voices = [(0, 0.0), (27.6, 0.0), (32.56, .6), (39.06, 1.0), (46, .6), (104.9, .5), (115.11, 1.0), (121, .15), (124.6, .15), (129.84, 1.0),
          (137.95, .5), (147.49, 1.0), (154, .3), (165.47, 1.0), (193.06, 1.0), (205, .5), (LENGTH, .4)]
def ease(u): return u * u * (3 - 2 * u)
def at(table, t):
    ts = [k[0] for k in table]; i = max(bisect.bisect_right(ts, t) - 1, 0)
    if i >= len(table) - 1: return table[-1][1]
    (t0, a), (t1, b) = table[i], table[i + 1]; u = ease((t - t0) / (t1 - t0))
    if isinstance(a, dict):
        mix = lambda x, y: [p + (q - p) * u for p, q in zip(x, y)] if isinstance(x, list) else x + (y - x) * u
        return {k: mix(a[k], b[k]) for k in a}
    return a + (b - a) * u
times = sorted(set([k[0] for k in levels + earths + voices + skies] + [150, 154, 161, 163.5, 167, 172, 183, 187, 194, 198.5, 206.4]))
look = []
for t in times:
    k = at(skies, t); k.update(level=at(levels, t), earth=at(earths, t), voice=at(voices, t), t=t); look.append(k)

# ---------------- when each part of the stage lights
sections = dict(conductor=6.99, violins=8.4, cellos=12.07, harp=14.6, brass=16.4, choir0=28.53, choir1=30.5, choir2=32.56, choir3=34.6)

# ---------------- where the light lands on the Earth, and how it spreads (degrees of arc a second)
def land(name, lon, lat, t, colour, speed=1.6, reach=16, curve=1.0):
    return dict(name=name, lon=lon, lat=lat, t=t, colour=colour, speed=speed, reach=reach, curve=curve)
landings = [
 land("recife", -35, -8, 44.6, 0, 1.5, 13), land("dakar", -17, 15, 45.4, 1, 1.5, 15), land("newyork", -74, 41, 46.2, 2, 1.4, 13),
 land("lisbon", -9, 39, 47.0, 5, 1.2, 26), land("carib", -66, 18, 47.8, 4, 1.3, 11),
 land("rio", -43, -23, 60.82, 3, 1.4, 24), land("mexico", -99, 19, 65.36, 8, 1.3, 13),
 # once round the world, westward with the turning Earth: each coast lights as it comes under the lens
 land("honolulu", -158, 21, 74.14, 7, 2.6, 30), land("tokyo", 140, 36, 82.51, 6, 3.0, 50), land("india", 78, 20, 89.4, 4, 3.0, 45),
 land("sydney", 151, -34, 90.6, 1, 2.2, 45), land("cairo", 31, 30, 95.39, 2, 2.6, 35), land("london", 0, 51, 101.93, 5, 2.4, 32),
 land("capetown", 18, -34, 102.6, 9, 1.6, 40),
 # the second flight from the choir, at the swell
 land("vegas", -115, 36, 138.3, 0, 1.6, 17), land("chicago", -88, 42, 139.4, 5, 1.6, 12), land("bogota", -74, 4, 140.5, 8, 1.6, 16),
 land("lima", -77, -12, 144.03, 3, 1.5, 22), land("vancouver", -123, 50, 145.6, 7, 1.8, 26), land("accra", 0, 6, 147.49, 9, 1.8, 24),
 # sunrise: gold runs over everything that is still dark
 land("dawn", -60, 30, 165.47, 0, 16.0, 180),
]
# the flights of light: from the stage to a coast (coming in low over the sea), and arcs over the sea from coast to coast
def flight(t_land, src, to, colour, takes=7.2, emit=6.0, rise=(0, 24, -16), via=None, **kw):
    d = dict(t=round(t_land - takes, 2), takes=takes, emit=emit, to=to, colour=colour, rise=list(rise), **kw); d["from"] = src
    if via: d["via"] = list(via)
    return d
def arc(t_land, a, b, colour, takes=8.0, emit=6.0, **kw):
    return dict(t=round(t_land - takes, 2), takes=takes, emit=emit, over=[a, b], colour=colour, **kw)
ribbons = [
 flight(44.6, "choirL", "recife", 0, rise=(-12, 22, -14), via=(-25, -18)), flight(45.4, "choirR", "dakar", 1, rise=(12, 24, -14), via=(-28, 8)),
 flight(46.2, "choirLL", "newyork", 2, rise=(-16, 26, -10), via=(-55, 34)), flight(47.0, "choirRR", "lisbon", 5, rise=(16, 28, -10), via=(-25, 40)),
 flight(47.8, "orchL", "carib", 4, rise=(-14, 30, -6), via=(-55, 22), takes=7.6),
 arc(60.82, "dakar", "rio", 3, takes=8.6, emit=7.0), arc(60.82, "carib", "dakar", 0, takes=8.4, emit=6.0, lift=0.06, gain=0.8), arc(65.36, "carib", "mexico", 8, takes=6.0, emit=5.0, lift=0.05),
 arc(74.14, "mexico", "honolulu", 7, takes=7.4, emit=6.0), arc(82.51, "honolulu", "tokyo", 6, takes=8.2, emit=6.0),
 arc(89.4, "tokyo", "india", 4, takes=6.8, emit=5.5), arc(90.6, "tokyo", "sydney", 1, takes=7.8, emit=5.0),
 arc(95.39, "india", "cairo", 2, takes=5.9, emit=5.0, lift=0.06), arc(101.93, "cairo", "london", 5, takes=6.4, emit=5.0, lift=0.05),
 arc(102.6, "cairo", "capetown", 9, takes=7.0, emit=5.0), arc(108.4, "london", "newyork", 0, takes=6.4, emit=5.5, gain=0.9),
 flight(138.3, "choirC", "vegas", 0, takes=8.4, rise=(0, 30, -20), via=(-110, 15), spread=1.3), flight(139.4, "choirL", "chicago", 5, takes=8.4, rise=(-10, 26, -14), via=(-75, 30)),
 flight(140.5, "choirR", "bogota", 8, takes=8.4, rise=(12, 24, -14), via=(-60, 12)), flight(144.03, "choirRR", "lima", 3, takes=8.0, rise=(16, 22, -12), via=(-90, -25)),
 flight(145.6, "choirLL", "vancouver", 7, takes=8.0, rise=(-16, 28, -12), via=(-140, 40)), flight(147.49, "orchR", "accra", 9, takes=8.0, rise=(14, 30, -8), via=(-15, -5)),
 flight(165.47, "choirC", [-83, 36], 0, takes=7.0, emit=6.0, rise=(0, 34, -20), spread=1.6, gain=1.2),
 flight(172.0, "choirL", [-100, 45], 1, takes=7.0, emit=5.0, rise=(-12, 30, -16)), flight(173.2, "choirR", [-60, -10], 4, takes=7.0, emit=5.0, rise=(12, 30, -16)),
 flight(179.78, "choirLL", [-120, 30], 6, takes=7.0, emit=5.0, rise=(-18, 30, -12)), flight(181.0, "choirRR", [-45, 0], 8, takes=7.0, emit=5.0, rise=(18, 30, -12)),
 flight(185.32, "choirC", [-95, 20], 2, takes=7.0, emit=5.0, rise=(0, 36, -20), spread=1.5),
 arc(179.78, [-58, -34], [18, -34], 5, takes=7.0, emit=6.0), arc(185.32, [-125, 40], [-158, 21], 7, takes=6.0, emit=5.0), arc(185.32, [-80, 26], [-9, 39], 3, takes=7.0, emit=6.0),
]
hits = [[6.99, 1], [12.07, .7], [19.44, 1], [22.95, .8], [32.56, .7], [39.06, 1.2], [42.46, 1], [60.82, .7], [65.36, .7], [74.14, .8], [82.51, .7],
        [95.39, .8], [101.93, .8], [115.11, 1.1], [129.84, 1.3], [133.68, .9], [144.03, .9], [147.49, 1], [165.47, 1.3], [179.78, .8], [185.32, .9],
        [193.06, 1.2], [207.1, .8]]

# ---------------- the camera: one journey, nearly still in the lows, big moves at the climaxes
def K(t, pos, look, fov, focus, blur, exposure, roll=0):
    return dict(t=t, pos=pos, look=look, fov=fov, focus=focus, blur=blur, roll=roll, exposure=exposure)
def over(t, lat, x, z, h, fov, focus, blur, exposure, roll=0, limb=0.8):
    """A key with the lens `h` above the Earth over latitude `lat`, on the side of the Earth given by x and z (from its centre),
    looking north past the place below so the Earth's edge sits near the top of the picture."""
    pole = [row[1] for row in mat(0)]; n = math.hypot(x, z); dx, dz = x / n, z / n; r = R + h
    y_of = lambda a: (r * math.sin(math.radians(lat)) - a * (pole[0] * dx + pole[2] * dz)) / pole[1]
    lo, hi = 0.0, r
    for _ in range(60):
        a = (lo + hi) / 2
        if a * a + y_of(a) ** 2 < r * r: lo = a
        else: hi = a
    v = [a * dx, y_of(a), a * dz]; u0 = unit(v); k = u0[1]; up = unit([-k * u0[0], 1 - k * u0[1], -k * u0[2]])
    ang = math.asin(R / r) - math.atan(limb * math.tan(math.radians(fov) / 2))
    pos = [round(E[i] + v[i], 2) for i in range(3)]
    look = [round(pos[i] + (-u0[i] * math.cos(ang) + up[i] * math.sin(ang)) * r, 2) for i in range(3)]
    return K(t, pos, look, fov, focus, blur, exposure, roll)
SEEN = [0.0, 350.0, 105.0]                                    # where the lens is when the hearts hold the Earth
cam = [
 # the Earth at night beyond the dark stage
 K(0.0, [0.0, 15.0, 78.0], [0, 30, -120], 44, 200, 0.25, 1.0),
 K(6.99, [0.0, 13.6, 68.0], [0, 29, -120], 44, 200, 0.25, 1.0),
 # the orchestra lights section by section: sweep down to it
 K(12.07, [-4.0, 10.5, 52.0], [0, 24, -110], 43, 120, 0.3, 1.0),
 K(19.44, [-9.0, 5.0, 30.0], [0, 10, -40], 41, 34, 0.5, 0.95, -1.5),
 K(22.95, [-5.84, 2.12, 8.52], [-2.80, 1.25, 2.68], 36, 7.6, 0.8, 0.95),
 # silence: close on the strings and their lamps, nearly still
 K(24.7, [-4.61, 1.73, 5.96], [-2.70, 1.17, 2.74], 32, 4.35, 1.0, 1.0),
 K(27.6, [-4.37, 1.74, 5.93], [-2.61, 1.16, 2.74], 32, 4.16, 1.0, 1.0),
 # the choir lights row by row: travel across the front, rising
 K(32.56, [3.5, 3.4, 20.0], [0.5, 4.2, -8], 40, 27, 0.8, 0.95, 1.5),
 K(36.8, [5.5, 6.2, 22.5], [0, 9.0, -30], 42, 40, 0.5, 1.1),
 # the loudest: the light leaves them; crane up over the choir and fly with it to the Earth
 K(39.06, [1.5, 8.0, 25.0], [0, 17, -60], 46, 50, 0.4, 1.25, -2),
 K(42.46, [0.0, 19.0, 17.0], [0, 36, -120], 46, 120, 0.3, 1.25),
 K(44.8, [-1.0, 29.0, -30.0], [-4, 54, -200], 46, 160, 0.25, 1.15, 2),
 K(47.2, [-13.0, 35.0, -92.0], [-52, 66, -196], 44, 110, 0.3, 0.85),
 # silence, then the choir enters softly: low over the night sea off a lit coast, nearly still
 K(48.7, [-20.5, 38.4, -117.0], [-78, 77, -212], 42, 95, 0.35, 0.43),
 K(52.7, [-21.4, 38.8, -118.6], [-80, 78, -213], 42, 92, 0.35, 0.40),
 K(56.7, [-22.4, 39.2, -120.2], [-82, 79, -214], 42, 90, 0.35, 0.43),
 # the light crosses the seas: a long glide over the coasts as they light
 K(60.82, [-22.9, 39.5, -121.2], [-82, 79, -214], 42, 90, 0.35, 0.80),
 K(66.7, [-23.8, 40.0, -122.0], [-83, 79, -215], 42, 90, 0.35, 0.85),
 # once round the world: the Earth turns under the lens, which follows the light from coast to coast (see `over`)
 over(71.6, 14, -40, 134, 55, 44, 110, 0.3, 0.92, 2),          # out over the Pacific
 over(74.14, 13, -52, 140, 64, 45, 120, 0.3, 0.92),            # Hawaii
 # A wider view keeps Japan and the receiving coast on the right as the words turn up on the left.
 K(80.0, [-48, 74, -34], [-115, 70, -250], 46, 165, .3, .92),
 K(89.4, [-47, 74.5, -33], [-114, 71, -250], 46, 165, .3, .92),
 K(98.6, [-45.5, 75, -32], [-113, 72, -250], 46, 165, .3, .92),
 over(101.93, 39, -28, 188, 93, 46, 150, 0.3, 0.9),            # Europe
 over(104.9, 40, -25, 192, 97, 46, 160, 0.3, 0.92),
 # the second climax: rise away from the Earth and fly back to find the choir ablaze
 K(108.4, [-16.0, 80.0, -40.0], [0, 66, -262], 46, 200, 0.25, 0.9, -2),
 K(112.08, [-4.0, 44.0, 20.0], [0, 40, -200], 46, 200, 0.25, 0.88),
 K(115.11, [0.0, 12.0, 46.0], [0, 16, -60], 44, 60, 0.4, 0.85),
 K(118.2, [3.5, 6.0, 34.0], [2, 6, -20], 42, 40, 0.5, 0.92),
 # the hush: close on the singers, nearly still
 K(121.0, [6.2, 3.6, 21.0], [5.0, 3.2, -6], 38, 24, 1.0, 0.8),
 K(124.6, [6.6, 3.4, 20.0], [5.0, 3.2, -6], 38, 23, 1.1, 0.8),
 # the swell: the second flight of light leaves; crane up and round
 K(129.84, [3.0, 7.5, 25.0], [0, 14, -50], 42, 50, 0.45, 0.88, 2),
 K(133.68, [-6.0, 11.0, 32.0], [0, 22, -90], 44, 90, 0.35, 0.88),
 K(137.95, [-12.0, 10.0, 36.0], [0, 26, -110], 44, 120, 0.3, 0.9),
 K(140.0, [-16, 9, 39], [-43, 32, -145], 46, 145, .25, .88),
 K(148.5, [-16.8, 9.6, 40.5], [-43, 32.5, -145], 46, 145, .25, .88),
 K(158.0, [-17.2, 10, 42.0], [-43, 33, -145], 46, 145, .25, .92),
 # sunrise over the rim
 K(161.0, [-4.0, 6.2, 44.0], [0, 31, -130], 44, 240, 0.25, 0.9),
 K(165.47, CAM_RISE, [0, 31, -120], 44, 240, 0.25, 0.72),
 K(168.93, [0.6, 6.4, 45.0], [0, 31, -120], 44, 240, 0.25, 0.72),
 # the day comes: rise high over the choir until the Earth and its hearts fill the picture
 K(175.0, [1.0, 16.0, 56.0], [0, 34, -120], 45, 240, 0.25, 0.74),
 K(179.78, [0.5, 44.0, 82.0], [0, 36, -130], 46, 280, 0.2, 0.76, -1.5),
 K(185.32, [0.0, 150.0, 128.0], [0, 30, -170], 49, 400, 0.15, 0.76),
 K(193.06, [0.0, 318.0, 112.0], [0, 21, -226], 52, 480, 0.1, 0.76),
 K(200.0, SEEN, [0, 20, -230.4], 52, 480, 0.1, 0.76),
 K(205.0, [0.0, 352.0, 105.4], [0, 20.5, -230.4], 52, 480, 0.1, 0.76),
 # the emblem rises to its card and the lens lifts a little with it into the pastel sky
 K(213.0, [0.0, 356.0, 106.0], [0, 52, -230.4], 52, 480, 0.1, 0.76),
 K(LENGTH, [0.0, 362.0, 107.0], [0, 60, -230.4], 52, 480, 0.1, 0.76),
]

# Give the reading passages negative space beside the players and the globe.
# Offsets are fractions of the half-frame width in the original camera plane.
framing = [(0, 0), (19.44, 0), (24.7, .40), (32.56, .48), (36.8, .53),
           (39.06, .48), (42.46, .42), (44.8, -.48), (48.7, 0),
           (66.7, 0), (71.6, -.54), (74.14, -.52), (80, 0), (98.6, 0),
           (101.93, -.55), (104.9, -.58), (112.08, -.56), (118.2, -.64),
           (124.6, -.60), (133.68, -.50), (137.95, -.3), (140, 0), (158, 0),
           (161, -.46), (165.47, -.50), (175, -.50), (185.32, -.52), (193.06, -.32), (200, 0), (LENGTH, 0)]
for key in cam:
    sight = [b-a for a,b in zip(key["pos"], key["look"])]
    right = unit(cross(sight, [0, 1, 0]))
    half_width = math.sqrt(sum(x*x for x in sight)) * math.tan(math.radians(key["fov"]/2)) * 16/9
    offset = half_width * at(framing, key["t"])
    key["look"] = [round(a + offset*b, 4) for a,b in zip(key["look"], right)]

# ---------------- the words
W = "The Words of Mother’s Love That Bring Peace"
TITLE = "Our Mother Saves the World"
def corner(i, t0, t1):
    return [dict(id=f"corner{i}a", at=[70, 890], align="left", shadow=0.0, grow=0.0, enter=dict(style="write", t=t0, takes=1.2), exit=dict(style="wipe", t=t1, takes=1.0),
                 lines=[dict(picture="emblem", height=110)]),
            dict(id=f"corner{i}b", at=[258, 908], align="left", grow=0.0, enter=dict(style="write", t=t0 + 0.3, takes=1.6), exit=dict(style="wipe", t=t1, takes=1.0),
                 lines=[dict(text=TITLE, font="serif", size=44, colour="white"), dict(text=W, font="serif-italic", size=25, colour="white", space=2)])]
words = [
 dict(id="concert", at=[960, 250], grow=0.02, enter=dict(style="write", t=0.5, takes=2.2, step=0.35), exit=dict(style="to", t=6.99, takes=0.8), glint="gold",
      lines=[dict(picture="emblem", height=176), dict(text="HEALING CONCERT", font="sans-medium", size=40, track=0.36, colour="gold", space=30),
             dict(text="The Words of Mother’s Love", font="serif", size=74, colour="cream", space=22), dict(text="That Bring Peace", font="serif-italic", size=74, colour="cream"),
             dict(rule=300, colour="gold", space=18), dict(text="LAS VEGAS", font="sans", size=24, track=0.6, colour="cream", space=20)]),
 dict(id="title", at=[960, 300], grains=14000, enter=dict(style="gather", t=6.99, takes=3.3, **{"from": "concert"}, swirl=150), exit=dict(style="leave", t=19.6, takes=2.6),
      lines=[dict(text="Our Mother", font="serif-bold", size=160, colour="cream"), dict(text="Saves the World", font="serif-bold-italic", size=160, colour="cream", leading=1.05),
             dict(rule=460, colour="gold", space=26, thick=2.0)]),
 *corner(1, 58.2, 66.0), *corner(2, 109.0, 117.0), *corner(3, 173.4, 182.0),
 dict(id="peace", at=[960, 932], grow=0, shadow=0,
      enter=dict(style="rise", t=196.2, takes=1.1, far=12), exit=dict(style="up", t=204.5, takes=.8, far=12),
      lines=[dict(text="Today, achieve peace through the", font="sans-medium", size=36, colour="cream"),
             dict(text="‘Words of Mother's Love.’", font="serif-bold-italic", size=49, colour="cream")]),
 dict(id="card", at=[960, 612], shadow=0.0, grow=0.01, enter=dict(style="rise", t=208.8, takes=2.6, far=30), exit=dict(style="up", t=400, takes=1),
      lines=[dict(text="HEALING CONCERT", font="sans-medium", size=42, track=0.36, colour="cream"),
             dict(text="The Words of Mother’s Love", font="serif-bold", size=78, colour="cream", space=20), dict(text="That Bring Peace", font="serif-bold-italic", size=78, colour="cream"),
             dict(rule=320, colour="gold", space=18), dict(text="LAS VEGAS", font="sans-medium", size=25, track=0.6, colour="cream", space=20)]),
]

# Each page is an editorial reading unit. The explanations and examples are
# the full campaign copy; the two obvious spelling errors are corrected.
def passage(name, city, at, depth, phrase, meaning, examples, arrival="rise", track_rate=4):
    return dict(name=name, city=city, at=at, depth=depth, pages=[phrase, meaning, *examples],
                arrival=arrival, track_rate=track_rate)

inscriptions = [
 passage("Greeting", "dakar", [1508, 258], 13,
         "How are you?", "The first phrase to peace.", [
             "The neighbor you meet in the elevator, the friend you pass in the hallway,",
             "the grateful people who take care of and protect the neighborhood…",
             "Greet those you see every day or pass by casually with a heartfelt hello."]),
 passage("Gratitude", "newyork", [475, 326], 23,
         "Thank you. It's all thanks to you. You've worked hard.",
         "Express gratitude even for small efforts and acts of kindness.", [
             "Express your gratitude for the hands that prepared a warm meal for you",
             "and the kindness that drove you safely to your destination. As warm hearts come and go, happiness blooms in your familiar daily life."]),
 passage("Apology", "rio", [450, 350], 24,
         "I'm sorry. It must have been hard on you.",
         "A phrase that melts the heart by understanding the other's feelings first.", [
             "Do you need a peaceful relationship with someone? How about reflecting on your words and actions from the other person's perspective?",
             "Apologize for your mistakes and extend your hand first. Peace comes with a humble heart."], track_rate=30),
 passage("Inclusiveness", "india", [445, 430], 130,
         "It's okay. I understand.", "A phrase of forgiveness that embraces faults.", [
             "Anyone can make mistakes. Kindly embrace those in awkward situations with generosity."], "write"),
 passage("Concession", "london", [448, 345], 30,
         "Please, after you.", "When feeling impatient, take a breath and yield to others.", [
             "At the subway turnstile, supermarket checkout, or behind the wheel… try yielding first in busy situations.",
             "A moment of patience brings peace to your day."], track_rate=60),
 passage("Respect", "tokyo", [448, 285], 14,
         "I'd love to hear more about your thoughts.", "When opinions differ, listen carefully to others.", [
             "In a situation where opinions differ and each person asserts their own, please pause for a moment and listen.",
             "Respect and consideration for others are the keys to effective communication."]),
 passage("Encouragement", "vancouver", [452, 365], 36,
         "I'll pray (or root) for you. Everything will go well.", "Offer sincere support and encouragement", [
             "Knowing that there are people who support and cheer me on gives me strength in any situation.",
             "Please send your heartfelt support and encouragement to those who are going through a difficult situation."]),
 passage("Consideration", "bogota", [450, 370], 38,
         "Can I give you a hand with anything?", "Consideration begins with paying attention to those around you", [
             "Offer a hand to an older adult carrying something heavy, a coworker struggling with a heavy workload,",
             "or a neighbor going through a difficult time. Sometimes the smallest act of kindness becomes someone’s greatest encouragement."], "settle"),
 passage("Compliment", "accra", [452, 385], 55,
         "You’re amazing. You’re doing great!", "Warm compliments bring happiness to both sides", [
             "Affirm others’ efforts and growth with heartfelt praise.",
             "Sometimes one kind word is enough to warm two hearts at once."]),
]
# Each city has a fixed musical window. The line clears for the character's
# response before the city's light writes the meaning on a second arc.
windows = [22.10,22.30,22.65,10.50,17.20,18.95,19.50,20.90,15.75]
clock = 22.4
for colour, (cue, window) in enumerate(zip(inscriptions, windows), 1):
    phrase, meaning, *examples = cue.pop("pages")
    quotes = [phrase]
    if cue["name"] in {"Gratitude","Apology","Encouragement","Compliment"}:
        quotes = [part + ("." if not part.endswith(("!","?",".")) else "")
                  for part in phrase.replace("! ","!|").replace(". ",".|").split("|")]
    lines = [*quotes,meaning]
    interval = min(7.,window/len(lines))
    durations = [interval] * len(lines)
    durations[-1] += window - sum(durations)
    cue.update(start=round(clock,3),colour=colour,lines=lines,
               durations=[round(d,4) for d in durations], examples=examples)
    if cue["name"] == "Greeting":
        # Hear the musicians play in close-up before the camera finds room in the sky.
        cue.update(durations=[13.8,8.3], first_rest=7.6)
    cue["at"][0]=int(960+.89*(cue["at"][0]-960))
    clock += window

cfg = dict(
 about="Our Mother Saves the World (Song 10), 227 seconds: 212 of music and the 15 second hold. Every number here can be changed and the film re-rendered.",
 output=dict(size=[3840, 2160], fps=60, seconds=LENGTH, subframes=2, shutter=0.5, samples=4),
 music=dict(seconds=MUSIC, beat=0.4995, recording="1NbsvsPQO_wMWEl9OzJNFH6ZQAs_qg6WG"),
 earth=EARTH,
 stage=dict(centre=[0.0, 0.0, 7.0], deck=17.5, fluting=dict(count=48, twist=0.34, radius=0.055), orch_rows=[3.4, 5.2, 7.0, 8.8], orch_half=68, orch_gap=1.62, choir_rows=[11.2, 12.6, 14.0, 15.4],
            choir_heights=[0.5, 1.0, 1.5, 2.0], choir_half=60, choir_gap=1.28, density=1.0, grain=1.35, seed=3),
 sky=dict(day_top=[0.26, 0.50, 0.90], day_mid=[0.80, 0.80, 0.92], day_low=[1.0, 0.66, 0.56], day_up=[0.0, 0.9, -0.43], moon_colour=[0.50, 0.64, 1.0], moon_toward=[-0.3, 0.35, 0.9], cities=1.1,
          earth_colour=[0.16, 0.26, 0.60], ambient=[0.012, 0.018, 0.045], pool=1.0, cloud_drift=0.0008, dust_colour=[1.0, 0.75, 0.4], dust=0.9,
          dust_count=7000, ribbon_grains=9000),
 shapes=dict(seen_from=SEEN, globe_fit=1.03, points=56000, count=60000, grain=2.6, heart_at=186.2, heart_takes=4.6, heart_spread=3.2,
             mark_at=204.7, mark_takes=2.4, mark_glow=0.5, mark_fit=1.12, card_at=206.4, card_takes=5.0, card=[960, 392, 320]),
 inscriptions=inscriptions, inscription_timing=dict(enter=.70, exit=.20),
 sections=sections, landings=landings, ribbons=ribbons, hits=hits, words=words,
 grade=dict(glow=0.07, glow_from=1.2, glow_spread=0.85, vignette=0.24, grain=0.006, contrast=0.2, saturation=1.08, tint=[1, 1, 1], peak=[1.0, 0.95, 0.86]),
 look=look, camera=cam)
json.dump(cfg, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print("keys:", len(cam), "camera,", len(look), "look,", len(words), "word blocks,", len(ribbons), "flights of light,", len(landings), "landings")
