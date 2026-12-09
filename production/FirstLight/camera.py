import numpy as np
from math import sin, cos, radians
from landscape import valley
from music import analyse

TIMES, ENV, PULSE, PEAKS, FLUX = analyse()


def accent(target, r=0.48):
    a = PEAKS[np.abs(TIMES[PEAKS] - target) < r]
    if not len(a):
        return round(target * 60) / 60
    weight = FLUX[a] / (1 + 2.2 * abs(TIMES[a] - target))
    return a[np.argmax(weight)] / 60


def ease(u):
    return u * u * (3.0 - 2.0 * u)


def lead(t):
    s = t * 0.89
    z = -28.0 + 39.0 * sin(s * 0.091 + 0.38)
    return np.array(
        [valley(z) + 2.8 * sin(s * 0.49), 4.4 + 2.3 * sin(s * 0.41) + 0.50 * cos(s * 0.99), z]
    )


# Each entry directly describes a different lens move in world space. Angles are in degrees.
# Flight: z start/end, height start/end, lateral offsets, horizontal look-ahead, pitch, bank, FOV.
# Tracking orbit around a live subject: azimuth start/end, distance start/end, elevation start/end, FOV, roll.
def fly(t, z0, z1, h0, h1, x0, x1, look, pitch, roll, fov):
    return (t, "fly", (z0, z1, h0, h1, x0, x1, look, pitch, roll, fov))


def orb(t, mode, a, b, r, s, h, j, f, g, roll):
    return (t, mode, (a, b, r, s, h, j, f, g, roll))


D = [
    (0, "opening", ()),
    (6.98, "title", ()),
    orb(11.95, "seed", -58, 59, 1.75, 4.0, 0.62, 1.05, 39, 56, -9),
    fly(15.28, 27, -6, 1.1, 2.15, 1.9, -1.5, 14, 4.4, 12, 65),
    orb(18.57, "seed", 82, -32, 5.8, 2.1, -1.35, 0.72, 60, 43, 12),
    fly(22.58, 21, -20, 2.2, 12.3, -2.4, 5.0, 21, 2.2, -9, 58),
    orb(28.53, "voices", -40, 25, 3.9, 2.8, 0.38, 0.78, 45, 39, -4),
    orb(33.77, "stream", -76, 22, 13.0, 8.0, -1.5, 4.8, 55, 63, 9),
    fly(37.1, 16, -45, 2.3, 4.0, 1, -3, 22, 7.0, -12, 70),
    orb(40.18, "stream", 18, 95, 11, 31, 5, 19, 58, 53, -11),
    fly(43.75, -3, -63, 11, 26, 0, 5, 33, 9, -13, 62),
    orb(46.02, "seed", 125, 52, 7.8, 2.1, 1.7, 0.5, 48, 35, 3),
    orb(53.12, "voices", 62, -3, 3.1, 5.2, -0.35, 1.19, 40, 50, 4),
    fly(57.93, 40, 0, 1.2, 2.4, -3, 1, 18, 4, 8, 55),
    orb(62.18, "seed", -62, 54, 3.2, 8.1, -1.6, 2.0, 47, 57, 10),
    fly(66.52, 10, -35, 3.4, 14, 6, -3, 24, 10, -10, 62),
    orb(71.38, "wing", 58, -20, 25, 16, -4, 7, 60, 52, -12),
    fly(75.05, -5, -60, 17, 3, -4, 1.5, 24, 5, 13, 66),
    orb(79.62, "earth", -69, 0, 5.65, 7.4, 1.6, 2.1, 64, 51, -12),
    orb(83.73, "galaxy", 53, 120, 19, 8.6, 7.2, 2.8, 65, 54, 15),
    orb(88.80, "voices", -56, 22, 6, 3.6, 1.9, 0.55, 49, 39, -5),
    fly(94.35, 41, -23, 2, 7.6, 1.8, -4.0, 22, 5.2, 13, 66),
    orb(99.18, "stream", -72, 34, 12, 19, -2, 8, 65, 49, -14),
    orb(103.45, "seed", 34, 148, 4.5, 2.5, 1.8, -0.35, 54, 39, 8),
    fly(107.77, 19, -45, 4.6, 19, -5, 4, 18, 8, -9, 64),
    orb(112.02, "earth", 22, 97, 6.8, 8.3, 2.9, -0.9, 46, 55, 9),
    orb(116.33, "galaxy", -50, 36, 16, 23, 1.5, 15, 64, 48, -13),
    orb(120.65, "seed", -31, 14, 2.3, 2.0, 0.45, 0.24, 34, 37, 2),
    orb(124.9, "voices", 34, -63, 2.3, 5.7, 0.2, 2.05, 40, 55, -7),
    fly(129.17, 15, -58, 1.4, 12, -2.6, 2.0, 18, 6, 14, 72),
    orb(132.35, "wing", -58, 27, 25, 29, -2, 6, 67, 58, -11),
    orb(135.30, "galaxy", 112, 48, 7, 21, 3, 13, 65, 52, 10),
    fly(138.05, -10, -68, 19, 5, 7, -3, 19, 7.5, -12, 66),
    orb(143.43, "stream", 74, -27, 7.2, 15, 1.2, 12.2, 55, 62, 11),
    orb(148.33, "earth", -44, 24, 7.3, 12.5, 1.3, 5.8, 54, 45, -8),
    orb(153.97, "voices", -15, 42, 3.4, 4.6, 0.15, 1.2, 43, 48, 4),
    orb(158.45, "seed", -93, 40, 3.6, 9.0, -1.2, 2.95, 48, 62, 11),
    fly(162.95, 25, -40, 1.2, 5.1, 3.2, -3, 19, 9, -11, 71),
    orb(166.43, "summit", -62, 3, 35, 57, -3.0, 18.0, 62, 53, 12),
    orb(172.93, "earth", 105, 24, 5.8, 8.9, -1.2, 2.4, 64, 48, -9),
    orb(177.43, "stream", -81, 20, 14, 7.5, 6, -1, 59, 65, 12),
    fly(181.95, 16, -42, 1.2, 11, 1, -3, 17, 10, -15, 72),
    orb(185.9, "summit", 61, -17, 31, 43, -4, 10.1, 63, 57, -13),
    orb(189.43, "galaxy", -56, 47, 8.5, 21.5, 1.2, 13.3, 66, 55, 14),
    fly(191.97, 6, -47, 2.8, 20, -3, 4, 16, 16, 12, 73),
    orb(195.4, "summit", -32, 9, 30, 70, -5.5, 23.5, 63, 52, -8),
    orb(197.82, "earth", -49, 0, 6.95, 13.5, 2.5, 1.5, 65, 44, 8),
    (202.38, "resolve", ()),
    (210.0, "end", ()),
]
START = np.array([0] + [accent(a, 0.36) for a, _, _ in D[1:]])
# Integrate a per-frame camera-speed curve from the performance. The integral avoids
# shake at syllables while letting the travel surge on each accent and breathing phrase.
SPEED = 0.32 + 0.94 * ENV + 1.24 * PULSE
DIST = np.r_[0.0, np.cumsum(SPEED) / 60.0]
TICKS = np.arange(len(DIST)) / 60.0


def distance_at(t):
    return float(np.interp(t, TICKS, DIST))


HOME = np.array([2.6, 1.65, 17.0])


def camera(t, terrain):
    i = np.searchsorted(START, t, side="right") - 1
    mode, p = D[i][1:]
    dt = (START[i + 1] if i + 1 < len(D) else 227.0) - START[i]
    u = np.clip((t - START[i]) / dt, 0, 1)
    if mode not in ("opening", "title", "end", "resolve"):
        first = distance_at(START[i])
        last = distance_at(START[i] + dt)
        musical = (distance_at(t) - first) / max(1e-6, last - first)
        u = np.clip(0.23 * u + 0.77 * musical, 0.0, 1.0)
    e = 0.49 * u + 0.51 * ease(u)
    ep = e + 0.042 * np.sin(np.pi * u * 2.0) * np.sin(np.pi * u)
    mix = lambda a, b: a + (b - a) * e
    if mode in ["opening", "title", "end", "resolve"]:
        if mode == "opening":
            eye = np.array([mix(-0.9, 0.4), mix(1.6, 2.35), mix(55, 41)])
            target = eye + [0.2, 5.4, -28]
            fov = mix(55, 52)
            roll = 0
        elif mode == "title":
            eye = np.array([mix(0.4, 1.6), mix(2.35, 3.2), mix(41, 26)])
            target = eye + [0.2, 5.4, -28]
            fov = mix(52, 50)
            roll = 0
        else:
            e0 = np.clip((t - START[-2]) / 8.0, 0, 1)
            eye = np.array(
                [0.35 * e0, 3.6 + 0.65 * e0, 32.0 - 4.8 * e0 - 0.021 * max(0, t - 211.0)]
            )
            target = eye + [0.1, 5.1, 29.0]
            fov = 47.0
            roll = 0
    elif mode == "fly":
        z0, z1, h0, h1, x0, x1, look, pitch, bank, fov = p
        z = z0 + (z1 - z0) * ep
        x = valley(z) + mix(x0, x1) + 1.1 * sin(u * np.pi)
        eye = np.array([x, mix(h0, h1), z])
        za = z - look
        target = np.array([valley(za), pitch + 0.22 * eye[1], za])
        roll = bank * np.sin(np.pi * u + 0.18)
        fov += 4.0 * np.sin(np.pi * u)
    else:
        a, b, r, s, h, j, f, g, bank = p
        an = radians(a + (b - a) * ep)
        radius = mix(r, s)
        if mode == "voices":
            an += radians({28: 28, 53: -16, 88: 33, 124: -6, 153: 54}.get(int(START[i]), 16))
        if mode == "seed":
            center = lead(t)
        elif mode == "voices":
            center = HOME.copy()
            center[1] = terrain.ground(HOME[0], HOME[2]) + 1.33
            center[1] = max(1.55, center[1])
            center[0] += 0.36 * e
        elif mode == "summit":
            center = np.array([0.7, 38.5, -82.0])
        elif mode == "wing":
            center = np.array([-0.6 + 1.2 * e, 12.0 + 1.8 * sin(u * np.pi), -65.0])
        elif mode == "stream":
            center = np.array(
                [
                    valley(-27) + 2.5 * sin(t * 0.26),
                    6.1 + 1.1 * cos(t * 0.18),
                    -27.0 + 4.0 * sin(t * 0.15),
                ]
            )
        elif mode == "earth":
            center = np.zeros(3)
        else:
            center = np.array([0.0, 0.3, 0.0])
        eye = center + np.array([sin(an) * radius, mix(h, j), cos(an) * radius])
        target = center.copy()
        fov = mix(f, g)
        roll = bank * sin(u * np.pi * 1.12 - 0.43)
        if mode == "voices":
            if 85 < t < 96 or 150 < t < 160:
                target += np.array([-3.1 * e, 1.65 * e, -1.55 * e])
                eye[1] += 0.85 * np.sin(np.pi * u)
            elif 123 < t < 131:
                target[1] -= 0.31 * (1.0 - u)
                eye[1] -= 0.12 * (1.0 - u)
        if mode == "earth":
            target[0] += 0.68 * cos(u * np.pi)
            target[1] += 0.75 * (1 - u)
    if mode not in ("earth", "galaxy"):
        eye[1] = max(eye[1], terrain.ground(eye[0], eye[2]) + 1.15)
    return mode, eye, target, fov, roll
