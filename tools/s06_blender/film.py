"""Song 6 film in real 3D (Blender, Cycles on CPU): "Where a Mother's Love Reaches" (2026-12-02).

One continuous hillside village on a warm cream morning, one moving camera from 9.0 s to 133.3 s of the song. The
shared title card (0 to 9.5 s) and the shared emblem ending and pastel card (from 132.3 s) come from Song 1's
bookend module through the p3d engine and are cross-faded onto this film by the cloud job.

The music drives the picture as one idea (the love carried outward): a seed of light leaves the first carnation on
each beat, each bar warms the next ring of homes, carnations open where the love arrives, the swell thickens the
petals and the sparkle, the expressions land on their musical moments, and the loudest bars wash the valley in sun.
Timing numbers only: engine/songs/s06_music.json.

Usage:
    blender -b --factory-startup -P tools/s06_blender/film.py -- --frames A B --outdir DIR [--res 1920 --samples 8]
    blender -b --factory-startup -P tools/s06_blender/film.py -- --at 12,30,49 --outdir DIR   (review stills)
Frames are numbered on the song's 60 fps clock (frame 540 is 9.0 s).
"""
import argparse
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B  # noqa: E402

FPS = 60
T0, T1 = 9.0, 133.3                      # the Blender part of the film (seconds on the song's clock)
ROOT = B.ROOT
MUS = json.load(open(os.path.join(ROOT, "engine", "songs", "s06_music.json")))
BEATS = [float(b) for b in MUS["beats"]]
DOWN = [float(b) for b in MUS["downbeats"]]
RATE = float(MUS["rate"])
SWELL = [float(v) for v in MUS["env"]["swell"]]
CJK = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"

FIRST = (0.0, 4.0)                       # the first home
BRIDGE = (14.0, 17.0)                    # Concession: the lane bridge
TREE = (-12.0, 21.0)                     # Consideration: the old blossom tree
ORCHARD = (-5.0, 42.0)                   # Respect: the orchard meadow
EMBLEM_Y = 96.0


# ------------------------------------------------------------------------------------------------ helpers
def ss(a, b, t):
    if t <= a:
        return 0.0
    if t >= b:
        return 1.0
    u = (t - a) / (b - a)
    return u * u * (3 - 2 * u)


def swell(t):
    i = t * RATE
    k = int(i)
    if k < 0:
        return SWELL[0]
    if k >= len(SWELL) - 1:
        return SWELL[-1]
    f = i - k
    return SWELL[k] * (1 - f) + SWELL[k + 1] * f


def next_down(t):
    for d in DOWN:
        if d >= t - 1e-6:
            return d
    return t


def hermite(keys, t):
    """Smooth path through (time, value-tuple) keys: cubic Hermite with time-aware tangents (no speed jumps)."""
    if t <= keys[0][0]:
        return Vector(keys[0][1])
    if t >= keys[-1][0]:
        return Vector(keys[-1][1])
    n = len(keys)
    k = max(i for i in range(n - 1) if keys[i][0] <= t)
    (ta, pa), (tb, pb) = keys[k], keys[k + 1]
    pa, pb = Vector(pa), Vector(pb)

    def tan(i):
        if i == 0 or i == n - 1:
            j0, j1 = max(i - 1, 0), min(i + 1, n - 1)
        else:
            j0, j1 = i - 1, i + 1
        return (Vector(keys[j1][1]) - Vector(keys[j0][1])) / (keys[j1][0] - keys[j0][0])
    h = tb - ta
    u = (t - ta) / h
    ma, mb = tan(k) * h, tan(k + 1) * h
    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    return pa * h00 + ma * h10 + pb * h01 + mb * h11


def H(x, y):
    return B.terrain_h(x, y)


# ------------------------------------------------------------------------------------------------ camera path
_SX, _SY = 0.27 * 3.2 * 1.05, FIRST[1] - 2.6 * 1.05 / 2 - 0.12          # the window box on the first home
_SZ = H(*FIRST) - 0.05 + 2.2 * 1.05 * 0.55 - 0.33 * 1.05 + 0.03
_bz = H(*BRIDGE)
_tz = H(*TREE)
_oz = H(*ORCHARD)
EZ = H(0, EMBLEM_Y) + 17.0


def _orbit(t, a0, a1, ta, tb, r, h):
    a = a0 + (a1 - a0) * (t - ta) / (tb - ta)
    return (ORCHARD[0] + r * math.sin(a), ORCHARD[1] - r * math.cos(a), _oz + h)


# (time, camera position, look-at point, lens mm)
CAM = [
    (9.0, (-3.6, -9.0, 4.2), (_SX, _SY + 2.0, _SZ + 0.6), 35),
    (14.0, (-2.4, -4.6, 2.6), (_SX, _SY + 1.0, _SZ + 0.5), 38),
    (19.0, (-1.4, -1.9, 1.9), (_SX + 0.1, _SY + 0.6, _SZ + 0.35), 40),
    (23.5, (3.6, -2.6, 2.3), (5.0, 9.0, 1.8), 34),
    (27.5, (5.2, -0.4, 4.6), (3.0, 14.0, 2.2), 32),
    (32.0, (1.0, 3.0, 8.0), (0.0, 18.0, 2.6), 32),
    (37.0, (7.0, 4.0, 6.0), (12.0, 15.0, 1.6), 32),
    (41.5, (10.0, 7.5, 3.4), (BRIDGE[0], BRIDGE[1], _bz + 1.4), 32),
    (45.5, (10.6, 9.0, _bz + 2.0), (BRIDGE[0], BRIDGE[1] + 0.4, _bz + 2.4), 30),
    (49.5, (12.6, 8.8, _bz + 2.1), (BRIDGE[0], BRIDGE[1] + 0.4, _bz + 2.5), 30),
    (53.2, (15.6, 9.2, _bz + 2.6), (BRIDGE[0] - 0.5, BRIDGE[1] + 0.6, _bz + 2.6), 30),
    (58.0, (22.0, 6.0, 11.0), (2.0, 26.0, 1.0), 30),
    (64.0, (8.0, -9.0, 18.0), (0.0, 26.0, 1.0), 30),
    (69.5, (-12.0, -2.0, 12.0), (-8.0, 22.0, 2.0), 30),
    (75.0, (-15.0, 5.0, 6.0), (TREE[0], TREE[1], _tz + 3.0), 30),
    (80.8, (TREE[0] + 1.6, TREE[1] - 10.5, _tz + 3.2), (TREE[0] + 0.4, TREE[1] - 1.5, _tz + 3.6), 32),
    (88.4, (TREE[0] + 0.4, TREE[1] - 8.6, _tz + 3.4), (TREE[0] + 0.4, TREE[1] - 1.5, _tz + 3.8), 34),
    (90.0, _orbit(90.0, -0.7, 0.7, 90.0, 97.5, 5.8, 2.4), (ORCHARD[0], ORCHARD[1], _oz + 2.5), 30),
    (93.75, _orbit(93.75, -0.7, 0.7, 90.0, 97.5, 5.8, 2.6), (ORCHARD[0], ORCHARD[1], _oz + 2.5), 30),
    (97.5, _orbit(97.5, -0.7, 0.7, 90.0, 97.5, 5.8, 2.9), (ORCHARD[0], ORCHARD[1], _oz + 2.6), 30),
    (104.0, (2.0, 22.0, 16.0), (0.0, 60.0, 2.0), 30),
    (115.0, (-4.0, 6.0, 28.0), (0.0, 62.0, 4.0), 30),
    (121.0, (-16.0, 14.0, 26.0), (0.0, 50.0, 6.0), 30),
    (127.0, (-4.0, 30.0, 20.0), (0.0, EMBLEM_Y, EZ - 4.0), 32),
    (133.3, (0.0, 62.0, EZ - 3.6), (0.0, EMBLEM_Y, EZ - 6.2), 34),
]


def cam_state(t):
    pos = hermite([(k[0], k[1]) for k in CAM], t)
    tgt = hermite([(k[0], k[2]) for k in CAM], t)
    lens = hermite([(k[0], (k[3], 0.0)) for k in CAM], t)[0]
    # always moving: a slow breathing drift on top of the path
    pos = pos + Vector((0.06 * math.sin(0.31 * t), 0.05 * math.sin(0.23 * t + 1.0), 0.04 * math.sin(0.37 * t + 2.0)))
    return pos, tgt, lens


# ------------------------------------------------------------------------------------------------ the world
class Film:
    def __init__(self):
        B.clear()
        self.sun = B.world(sun_el=12.0, sun_az=212.0, haze=0.0, warm=1.3)
        B.ground()
        B.lawn(-6, 9, -4, 8, count=70000, length=0.14, seed=2)
        B.lawn(BRIDGE[0] - 7, BRIDGE[0] + 7, BRIDGE[1] - 9, BRIDGE[1] + 4, count=70000, length=0.14, seed=3)
        B.lawn(TREE[0] - 6, TREE[0] + 6, TREE[1] - 8, TREE[1] + 4, count=50000, length=0.14, seed=4)
        B.lawn(ORCHARD[0] - 9, ORCHARD[0] + 9, ORCHARD[1] - 9, ORCHARD[1] + 9, count=80000, length=0.14, seed=5)
        self.homes = self._village()
        self._window_box()
        self.flowers = self._flowers()
        self._bridge()
        self.streams = self._streams()
        self.branch, self.lean = self._blossom_tree()
        self.ring = self._orchard()
        self.words = self._expressions()
        self.kind = self._kind_words()
        self.seeds = self._seeds()
        self.petals = self._petals()
        self.motes = self._motes()
        self.orbs = self._orbs()
        self.emblem = self._emblem()
        self.cam = B.camera((0, -10, 3), (0, 0, 1), lens=35.0, focus=8.0, fstop=4.0)

    # -- homes: the first home, its neighbours and the village up the hill; love arrives ring by ring
    def _village(self):
        rng = random.Random(11)
        places = [FIRST]
        clear = ((BRIDGE[0], BRIDGE[1], 6.0), (TREE[0], TREE[1], 6.5), (ORCHARD[0], ORCHARD[1], 10.0),
                 (FIRST[0] + 2, FIRST[1] - 6, 5.0))
        tries = 0
        while len(places) < 46 and tries < 8000:
            tries += 1
            x, y = rng.uniform(-30, 30), rng.uniform(7, 84)
            if any(math.hypot(x - a, y - b) < r for a, b, r in clear):
                continue
            if all(math.hypot(x - a, y - b) > 6.3 for a, b in places):
                places.append((x, y))
        path = [cam_state(T0 + 0.2 * k)[0] for k in range(int((T1 - T0) / 0.2) + 1)]

        def near_path(x, y, r, up):
            return any(math.hypot(x - p.x, y - p.y) < r and p.z < H(x, y) + up for p in path)
        places = [places[0]] + [q for q in places[1:] if not near_path(q[0], q[1], 5.0, 6.5)]
        homes = []
        for i, (x, y) in enumerate(places):
            rot = 0.0 if i == 0 else rng.uniform(-0.35, 0.35) + math.atan2(-x, 40.0) * 0.4
            B.cottage(x, y, rot, scale=1.05 if i == 0 else 1.0, lit=True, seed=i)
            d = math.hypot(x - FIRST[0], y - FIRST[1])
            homes.append(dict(i=i, p=(x, y), d=d, win=bpy.data.materials["Win%d" % i],
                              light=bpy.data.lights["Glow%d" % i], at=None))
        for k in range(40):
            x, y = rng.uniform(-34, 34), rng.uniform(5, 88)
            if any(math.hypot(x - a, y - b) < 3.6 for a, b in places) or any(
                    math.hypot(x - a, y - b) < r for a, b, r in clear) or near_path(x, y, 3.5, 7.0):
                continue
            B.tree(x, y, rng.uniform(0.8, 1.4), seed=100 + k, blossom=rng.random() < 0.45)
        # the first home is lit from the start; the 8 nearest neighbours get a seed each; the rest ring by ring
        homes[0]["at"] = 0.0
        near = sorted(homes[1:], key=lambda h: h["d"])
        ahead = [h for h in near if h["p"][1] > FIRST[1] + 3.0 and h["p"][0] > -6.0][:8]
        self.seed_targets = ahead
        near = [h for h in near if h not in ahead]
        for h in near:
            h["at"] = next_down(self.arrival(h["d"]))
        return homes

    @staticmethod
    def arrival(d):
        """When the love reaches a place d metres from the first home (bars warm the next ring; faster in refrain 1
        and again in the valley)."""
        pts = [(0, 21.5), (6, 26.0), (12, 33.0), (20, 44.0), (28, 55.0), (40, 62.0), (55, 68.0), (70, 101.0),
               (90, 112.0), (200, 118.0)]
        for (d0, t0), (d1, t1) in zip(pts, pts[1:]):
            if d <= d1:
                return t0 + (t1 - t0) * (d - d0) / (d1 - d0)
        return pts[-1][1]

    def _window_box(self):
        protos = [B.flower_proto("CarnA", B.COL["coral"], 1), B.flower_proto("CarnB", B.COL["rose"], 2),
                  B.flower_proto("CarnC", B.COL["blush"], 3)]
        for p in protos:
            p.hide_render = True
        bpy.ops.mesh.primitive_cube_add(size=1, location=(_SX, _SY, _SZ + 0.07))
        box = bpy.context.object
        box.scale = (0.72, 0.16, 0.14)
        box.data.materials.append(B.noise_bump(B.mat("Box", "#B9684C", rough=0.7), scale=20, strength=0.2))
        self.sill = []
        for k, dx in enumerate((-0.24, -0.08, 0.08, 0.24)):
            f = bpy.data.objects.new("Sill%d" % k, protos[k % 3].data)
            bpy.context.scene.collection.objects.link(f)
            s = 1.05 + 0.15 * (k % 2)
            f.scale = (s, s, s)
            f.location = (_SX + dx, _SY, _SZ + 0.12 + 0.36 * s)
            f.rotation_euler = (0.08 * (k - 1.5), -0.1, k * 1.3)
            self.sill.append(f)

    def _flowers(self):
        protos = [B.flower_proto("C%d" % k, c, k + 5) for k, c in
                  enumerate((B.COL["coral"], B.COL["rose"], B.COL["blush"], B.COL["gold"]))]
        for p in protos:
            p.hide_render = True
        out = []
        rng = random.Random(21)
        spots = [(FIRST[0], FIRST[1] - 3.0, 5.0, 120), (BRIDGE[0], BRIDGE[1] - 3.0, 7.0, 160),
                 (TREE[0], TREE[1] - 2.0, 6.0, 120), (ORCHARD[0], ORCHARD[1], 9.0, 150), (0.0, 30.0, 30.0, 500),
                 (0.0, 60.0, 30.0, 360)]
        for cx, cy, r, n in spots:
            for i in range(n):
                a = rng.random() * 2 * math.pi
                rr = r * math.sqrt(rng.random())
                x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
                if any(math.hypot(x - h["p"][0], y - h["p"][1]) < 2.4 for h in self.homes):
                    continue
                if math.hypot(x - BRIDGE[0], y - BRIDGE[1]) < 3.0 or math.hypot(x - ORCHARD[0], y - ORCHARD[1]) < 3.6:
                    continue
                p = protos[rng.randrange(4)]
                ob = bpy.data.objects.new("fl%d" % len(out), p.data)
                bpy.context.scene.collection.objects.link(ob)
                s = rng.uniform(0.9, 1.5)
                ob.rotation_euler = (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.random() * 6.28)
                d = math.hypot(x - FIRST[0], y - FIRST[1])
                out.append(dict(ob=ob, s=s, p=(x, y), at=self.arrival(d) + rng.uniform(0.0, 1.6)))
        return out

    def _bridge(self):
        bx, by = BRIDGE
        bz = _bz
        import bmesh
        stone = B.noise_bump(B.mat("Stone", "#C9BBA6", rough=0.85), scale=12.0, strength=0.4,
                             mix_color=("#B3A691", "#D9CDB8"))
        bm = bmesh.new()
        n = 24
        prof = []
        for k in range(n + 1):
            u = -1 + 2 * k / n
            top = 0.75 * (1 - u * u) ** 0.6 + 0.35
            under = max(0.0, 0.55 * (1 - (u / 0.7) ** 2)) ** 0.5 * 0.9 if abs(u) < 0.7 else 0.0
            prof.append((u * 2.6, under - 0.25, top))
        rows = []
        for yy in (-0.75, 0.75):
            rows.append([(bm.verts.new((bx + x, by + yy, bz + lo)), bm.verts.new((bx + x, by + yy, bz + hi)))
                         for x, lo, hi in prof])
        for k in range(n):
            for (a0, a1), (b0, b1) in ((rows[0][k], rows[0][k + 1]), (rows[1][k + 1], rows[1][k])):
                bm.faces.new((a0, b0, b1, a1))
            bm.faces.new((rows[0][k][1], rows[0][k + 1][1], rows[1][k + 1][1], rows[1][k][1]))
            bm.faces.new((rows[1][k][0], rows[1][k + 1][0], rows[0][k + 1][0], rows[0][k][0]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        B.obj_from_bm("Bridge", bm, stone, smooth=False)

    @staticmethod
    def deck(x):
        u = (x - BRIDGE[0]) / 2.6
        if abs(u) >= 1:
            return H(x, BRIDGE[1]) + 0.0
        return _bz + 0.75 * (1 - u * u) ** 0.6 + 0.35

    def _streams(self):
        out = []
        for name, col, n in (("blue", B.COL["concession"], 70), ("coral", B.COL["coral"], 70)):
            m = B.mat("Stream" + name, col, emit=col, strength=7.0)
            bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=2)
            proto = bpy.context.object
            proto.data.materials.append(m)
            proto.hide_render = True
            rng = random.Random(len(name))
            for i in range(n):
                ob = bpy.data.objects.new("st%s%d" % (name, i), proto.data)
                bpy.context.scene.collection.objects.link(ob)
                out.append(dict(ob=ob, side=name, i=i, r=0.025 + 0.025 * rng.random(), j=(rng.gauss(0, 0.12),
                                rng.gauss(0, 0.12), rng.gauss(0, 0.08)), ph=rng.random() * 6.28))
        return out

    def _blossom_tree(self):
        x, y = TREE
        z = _tz
        trunk = B._TRUNK()
        bloss = B._LEAVES(True)
        bpy.ops.mesh.primitive_cone_add(radius1=0.35, radius2=0.18, depth=3.2, vertices=16, location=(x, y, z + 1.6))
        bpy.context.object.data.materials.append(trunk)
        for (dx, dy, dz, r) in ((0, 0.2, 4.4, 1.9), (-1.3, 0.4, 3.9, 1.3), (1.2, 0.5, 4.0, 1.2)):
            bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=4, location=(x + dx, y + dy, z + dz))
            c = bpy.context.object
            tex = bpy.data.textures.new("bt%d" % int(dx * 10), "CLOUDS")
            tex.noise_scale = 0.5
            dsp = c.modifiers.new("d", "DISPLACE")
            dsp.texture = tex
            dsp.strength = 0.5
            bpy.ops.object.shade_smooth()
            c.data.materials.append(bloss)

        def branch(name, base, yaw, length, crown_r):
            piv = bpy.data.objects.new(name, None)
            bpy.context.scene.collection.objects.link(piv)
            piv.location = base
            piv.rotation_euler = (0, 0, yaw)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=length, vertices=10,
                                                location=(length / 2, 0, 0), rotation=(0, math.pi / 2, 0))
            br = bpy.context.object
            br.data.materials.append(trunk)
            br.parent = piv
            bpy.ops.mesh.primitive_ico_sphere_add(radius=crown_r, subdivisions=3, location=(length + 0.1, 0, 0.1))
            cr = bpy.context.object
            tex = bpy.data.textures.new(name + "t", "CLOUDS")
            tex.noise_scale = 0.4
            dsp = cr.modifiers.new("d", "DISPLACE")
            dsp.texture = tex
            dsp.strength = 0.35
            bpy.ops.object.shade_smooth()
            cr.data.materials.append(bloss)
            cr.parent = piv
            return piv
        # the bowed branch reaches toward the camera side (-y); its neighbours either side
        bowed = branch("Bowed", (x + 0.2, y - 0.2, z + 2.6), -math.pi / 2 + 0.25, 2.6, 0.85)
        left = branch("LeanL", (x - 0.3, y - 0.1, z + 3.0), -math.pi / 2 - 0.7, 2.0, 0.7)
        right = branch("LeanR", (x + 0.4, y - 0.1, z + 3.1), -math.pi / 2 + 1.1, 2.0, 0.7)
        return bowed, (left, right)

    def _orchard(self):
        ox, oy = ORCHARD
        rng = random.Random(8)
        for k in range(14):                      # blossom trees in loose rows around the meadow
            a = 2 * math.pi * k / 14 + rng.uniform(-0.1, 0.1)
            r = 8.0 + rng.uniform(-0.6, 0.8)
            B.tree(ox + r * math.sin(a), oy + r * math.cos(a), rng.uniform(0.8, 1.05), seed=300 + k,
                   blossom=k % 3 != 0)
        hello = ["Hello", "안녕하세요", "Hola", "Bonjour", "Ciao", "Hallo", "Olá", "こんにちは"]
        cols = [B.COL["coral"], B.COL["rose"], B.COL["gold"], B.COL["lav"], B.COL["coral"], B.COL["rose"],
                B.COL["gold"], B.COL["lav"]]
        out = []
        for k, (w, c) in enumerate(zip(hello, cols)):
            a = 2 * math.pi * k / 8
            ob = self._text(w, c, size=0.55, font=CJK if any(ord(ch) > 0x2000 for ch in w) else B.FONT,
                            strength=1.0)
            ob.location = (ox + 3.2 * math.sin(a), oy - 3.2 * math.cos(a), _oz + 1.5)
            out.append(dict(ob=ob, a=a, mat=ob.data.materials[0]))
        return out

    def _text(self, txt, colour, size, font, strength=1.0, extrude=0.012):
        cu = bpy.data.curves.new("t" + txt[:8], "FONT")
        cu.body = txt
        cu.font = bpy.data.fonts.load(font, check_existing=True)
        cu.size = size
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.extrude = extrude * size
        ob = bpy.data.objects.new("t" + txt[:8], cu)
        bpy.context.scene.collection.objects.link(ob)
        c = B.hexrgb(colour)
        m = B.mat("M" + txt[:8], (c[0] ** 1.8, c[1] ** 1.8, c[2] ** 1.8, 1.0), rough=0.35, emit=colour,
                  strength=strength * 0.16)
        ob.data.materials.append(m)
        ob.visible_shadow = False
        return ob

    def _expressions(self):
        """The three expressions as lit letters in the scene, each landing on its musical moment."""
        out = []
        spec = [
            ("Concession", "“Please, after you.”", B.COL["concession"], 44.84, 53.0,
             (BRIDGE[0] + 0.2, BRIDGE[1] + 0.8, _bz + 3.1), 1.0),
            ("Consideration", "“Can I give you a hand with anything?”", B.COL["consideration"], 82.62, 88.6,
             (TREE[0] + 0.4, TREE[1] - 3.4, _tz + 4.7), 0.5),
            ("Respect", "“I'd love to hear more about your thoughts.”", B.COL["respect"], 90.94, 97.6,
             (ORCHARD[0], ORCHARD[1], _oz + 3.0), 0.34),
        ]
        for label, phrase, col, ta, tb, loc, size in spec:
            obs = B.lit_words(label, phrase, col, col, loc=loc, rot=(math.radians(88), 0, 0), size=size,
                              label_size=size * 0.3, strength=2.0)
            light = bpy.data.objects[[o.name for o in bpy.data.objects if o.name.startswith("WordLight")][-1]]
            out.append(dict(obs=obs, light=light, ta=ta, tb=tb, loc=Vector(loc), label=label,
                            e=light.data.energy))
        return out

    def _kind_words(self):
        """Kind words in many languages rising from the windows (verse 1 and refrain 2)."""
        spec = [("Good morning", 11.0, 0, B.COL["gold"]), ("Thank you", 28.2, 1, B.COL["coral"]),
                ("고마워요", 29.8, 2, B.COL["rose"]), ("Gracias", 31.3, 3, B.COL["gold"]),
                ("ありがとう", 32.9, 4, B.COL["coral"]), ("Merci", 34.4, 5, B.COL["rose"]),
                ("Cheer up", 116.0, 9, B.COL["gold"]), ("Merci", 117.6, 14, B.COL["coral"]),
                ("Danke", 119.2, 20, B.COL["rose"]), ("감사합니다", 120.8, 25, B.COL["gold"]),
                ("Obrigado", 122.4, 30, B.COL["coral"]), ("Thank you", 124.0, 36, B.COL["rose"])]
        out = []
        for txt, ta, hi, col in spec:
            big = ta > 100
            font = CJK if any(ord(ch) > 0x2000 for ch in txt) else B.FONT
            ob = self._text(txt, col, size=(1.3 if big else 0.36) * (0.85 if font == CJK else 1.0), font=font,
                            strength=1.2)
            h = self.homes[hi] if hi < len(self.homes) else self.homes[-1]
            hx, hy = h["p"]
            out.append(dict(ob=ob, ta=ta, tb=ta + (5.0 if big else 4.2), base=Vector((hx, hy - 1.9,
                            H(hx, hy) + (3.2 if big else 1.6))), big=big))
        return out

    def _seeds(self):
        m = B.mat("SeedM", "#FFF4D8", emit="#FFD58A", strength=14.0)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.08, subdivisions=2)
        proto = bpy.context.object
        proto.data.materials.append(m)
        proto.hide_render = True
        beats = [b for b in BEATS if 21.4 <= b <= 27.0][:8]
        out = []
        for k, (h, tb) in enumerate(zip(self.seed_targets, beats)):
            ob = bpy.data.objects.new("seed%d" % k, proto.data)
            bpy.context.scene.collection.objects.link(ob)
            lp = bpy.data.lights.new("SeedL%d" % k, "POINT")
            lp.color = B.hexrgb("#FFD58A")[:3]
            lp.shadow_soft_size = 0.2
            lo = bpy.data.objects.new("SeedL%d" % k, lp)
            bpy.context.scene.collection.objects.link(lo)
            hx, hy = h["p"]
            door = Vector((hx, hy - 1.6, H(hx, hy) + 1.1))
            h["at"] = tb + 2.6
            out.append(dict(ob=ob, light=lo, t=tb, dur=2.6, a=Vector((_SX - 0.24 + 0.16 * (k % 4), _SY, _SZ + 0.6)),
                            b=door))
        return out

    def _petals(self):
        rng = random.Random(31)
        protos = []
        import bmesh
        for k, c in enumerate((B.COL["coral"], B.COL["rose"], B.COL["blush"], B.COL["gold"], B.COL["leaf"])):
            bm = bmesh.new()
            bmesh.ops.create_circle(bm, cap_ends=True, segments=10, radius=0.04)
            for v in bm.verts:
                v.co.y *= 0.6
                v.co.z = 0.01 * (v.co.x * 30) ** 2
            protos.append(B.obj_from_bm("Petal%d" % k, bm, B.mat("PetalM%d" % k, c, rough=0.5, sss=0.4)))
        for p in protos:
            p.hide_render = True
        out = []
        for i in range(700):
            ob = bpy.data.objects.new("pt%d" % i, protos[rng.randrange(5)].data)
            bpy.context.scene.collection.objects.link(ob)
            out.append(dict(ob=ob, u=(rng.random(), rng.random(), rng.random()), r=(rng.random() * 6,
                            rng.random() * 6, rng.random() * 6), w=(rng.uniform(0.6, 1.6), rng.uniform(0.6, 1.6),
                            rng.uniform(0.6, 1.6)), s=rng.uniform(0.7, 1.4), k=rng.random()))
        return out

    def _motes(self):
        rng = random.Random(41)
        self.mote_mat = B.mat("MoteM", "#FFF2D6", emit="#FFE2A8", strength=6.0)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.012, subdivisions=1)
        proto = bpy.context.object
        proto.data.materials.append(self.mote_mat)
        proto.hide_render = True
        out = []
        for i in range(260):
            ob = bpy.data.objects.new("mt%d" % i, proto.data)
            bpy.context.scene.collection.objects.link(ob)
            out.append(dict(ob=ob, u=(rng.random(), rng.random(), rng.random()), ph=rng.random() * 6.28))
        return out

    def _orbs(self):
        """Refrain 2: light rises from every home in a slow spiral toward the sky, gathering into the Earth."""
        rng = random.Random(51)
        m = B.mat("OrbM", "#FFF1D0", emit="#FFD27F", strength=10.0)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.11, subdivisions=2)
        proto = bpy.context.object
        proto.data.materials.append(m)
        proto.hide_render = True
        out = []
        for i in range(260):
            h = self.homes[rng.randrange(len(self.homes))]
            ob = bpy.data.objects.new("orb%d" % i, proto.data)
            bpy.context.scene.collection.objects.link(ob)
            hx, hy = h["p"]
            out.append(dict(ob=ob, a=Vector((hx, hy, H(hx, hy) + 2.4)), ts=115.3 + rng.random() * 9.0,
                            ph=rng.random() * 6.28, s=rng.uniform(0.6, 1.3)))
        return out

    def _emblem(self):
        ey = EMBLEM_Y
        gold = B.heart_curve("HeartGold", -2.3, EZ, 5.0, B.COL["heart_gold"], ey + 0.5, strength=1.0)
        rose = B.heart_curve("HeartRose", 2.3, EZ, 5.0, B.COL["heart_rose"], ey + 0.7, strength=1.0)
        before = set(bpy.data.objects)
        B.globe((0, ey, EZ + 0.4), 2.9)
        globe = [o for o in bpy.data.objects if o not in before]
        piv = bpy.data.objects.new("GlobePivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (0, ey, EZ + 0.4)
        for o in globe:
            loc = o.location.copy()
            o.parent = piv
            o.location = loc - piv.location
        hp = []
        for hrt in (gold, rose):
            p = bpy.data.objects.new(hrt.name + "P", None)
            bpy.context.scene.collection.objects.link(p)
            p.location = (0, ey, EZ)
            hrt.parent = p
            hrt.location = (0, hrt.location.y - ey, -EZ)
            hp.append(p)
        return dict(globe=piv, hearts=hp)

    # ---------------------------------------------------------------------------------------- one moment
    def update(self, t):
        sc = bpy.context.scene
        sw = swell(t)
        # camera
        pos, tgt, lens = cam_state(t)
        self.cam.location = pos
        self.cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
        self.cam.data.lens = lens
        self.cam.data.dof.focus_distance = (tgt - pos).length
        self.cam.data.dof.aperture_fstop = 5.6 if (tgt - pos).length < 12 else 8.0
        # the sun: the loudest bars (about 1:04 and 2:07) wash the valley in light
        self.sun.data.energy = 5.0 + 2.2 * math.exp(-((t - 64.8) / 2.2) ** 2) + 1.6 * ss(124.0, 128.0, t) \
            + 0.8 * sw
        # homes warm as the love arrives
        for h in self.homes:
            u = 1.0 if h["at"] is not None and h["at"] <= 0 else ss(h["at"] or 1e9, (h["at"] or 1e9) + 1.2, t)
            h["win"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.0 + 21.0 * u
            h["light"].energy = 60.0 * u
        # carnations open where the love arrives
        for f in self.flowers:
            u = ss(f["at"], f["at"] + 1.4, t)
            s = f["s"] * (0.05 + 0.95 * u)
            f["ob"].scale = (s, s, s)
            x, y = f["p"]
            f["ob"].location = (x, y, H(x, y) - 0.45 * f["s"] * (1 - u) + 0.4 * s)
        # seeds of light: one leaves the window box on each beat and drifts to a neighbour's door
        for sd in self.seeds:
            u = (t - sd["t"]) / sd["dur"]
            vis = 0.0 < u < 1.15
            sd["ob"].hide_render = not vis
            sd["light"].hide_render = not vis
            if vis:
                uu = min(u, 1.0)
                e = uu * uu * (3 - 2 * uu)
                p = sd["a"].lerp(sd["b"], e) + Vector((0, 0, 1.6 * math.sin(math.pi * e)))
                p += Vector((0.05 * math.sin(9 * t + sd["t"]), 0.05 * math.cos(7 * t), 0))
                sd["ob"].location = p
                sd["light"].location = p
                k = 1.0 - max(0.0, (u - 1.0) / 0.15)
                sd["ob"].scale = (k, k, k)
                sd["light"].data.energy = 25.0 * k
        # Concession: the blue stream crosses first while the coral one waits, then the coral one crosses
        bx = BRIDGE[0]
        for st in self.streams:
            vis = 42.0 < t < 56.0
            st["ob"].hide_render = not vis
            if not vis:
                continue
            i = st["i"]
            if st["side"] == "blue":
                head = -12.0 + 3.6 * (t - 42.0)                 # x offset from the bridge centre, moving +x
                x = bx + head - 0.12 * i
            else:                                               # moving -x; waits at +3.6 until the blue has crossed
                head = max(12.0 - 3.6 * (t - 42.0), 3.6) if t < 49.2 else 3.6 - 3.6 * (t - 49.2)
                x = bx + head + 0.12 * i
            y = BRIDGE[1] + st["j"][1]
            z = self.deck(x) + 0.55 + st["j"][2] + 0.08 * math.sin(3 * t + st["ph"])
            st["ob"].location = (x + st["j"][0], y, z)
            fade = ss(42.0, 43.0, t) * (1 - ss(54.5, 56.0, t))
            r = st["r"] * (0.2 + 0.8 * fade) * (1.0 + 0.4 * sw)
            st["ob"].scale = (r, r, r)
        # Consideration: the bowed branch is lifted by the branches beside it
        lift = ss(82.62, 85.6, t)
        lean = ss(81.9, 83.0, t) * (1 - ss(85.6, 87.0, t))
        self.branch.rotation_euler = (0, math.radians(38) * (1 - lift) + math.radians(-6) * lift,
                                      self.branch.rotation_euler[2])
        for k, pv in enumerate(self.lean):                   # they swing in under it, then settle back
            base = -math.pi / 2 - 0.7 if k == 0 else -math.pi / 2 + 1.1
            pv.rotation_euler = (0, math.radians(8) * lean, base + (0.45 if k == 0 else -0.6) * lean)
        # Respect: the hello words in a ring; one at a time glows (on the beats) while the others turn toward it
        act = None
        if 89.0 <= t < 97.7:
            bb = [b for b in BEATS if 89.0 <= b <= t]
            act = len(bb) % len(self.ring)
        for k, r in enumerate(self.ring):
            ob = r["ob"]
            p = ob.location
            cam_yaw = math.atan2(-(pos.x - p.x), (pos.y - p.y))
            yaw = cam_yaw
            if act is not None and k != act:
                q = self.ring[act]["ob"].location
                to = math.atan2(-(q.x - p.x), (q.y - p.y))
                dd = (to - cam_yaw + math.pi) % (2 * math.pi) - math.pi
                yaw = cam_yaw + max(-0.6, min(0.6, dd)) * 0.8
            ob.rotation_euler = (math.radians(90), 0, yaw + math.pi)
            vis = ss(88.4, 89.4, t) * (1 - ss(98.0, 99.0, t))
            glow = 1.0 if act is None else (3.0 if k == act else 0.6)
            ob.scale = (vis, vis, vis)
            ob.hide_render = vis < 0.01
            r["mat"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.16 * glow
        # the three expressions
        for w in self.words:
            u = ss(w["ta"] - 0.3, w["ta"] + 0.8, t) * (1 - ss(w["tb"], w["tb"] + 0.6, t))
            for o in w["obs"]:
                o.hide_render = u < 0.01
                o.scale = (0.6 + 0.4 * u, 0.6 + 0.4 * u, 0.6 + 0.4 * u) if u > 0 else (0.01, 0.01, 0.01)
            w["obs"][0].location.z = w["loc"].z + w["obs"][1].data.size * 0.95 + 0.25 * (1 - u)
            w["obs"][1].location.z = w["loc"].z + 0.25 * (1 - u)
            for o in w["obs"]:                                  # turn toward the camera, upright
                yaw = math.atan2(-(pos.x - o.location.x), (pos.y - o.location.y))
                o.rotation_euler = (math.radians(88), 0, yaw + math.pi)
            w["light"].data.energy = w["e"] * u
        # kind words rise from the windows
        for kw in self.kind:
            u = (t - kw["ta"]) / (kw["tb"] - kw["ta"])
            vis = 0.0 <= u <= 1.0
            kw["ob"].hide_render = not vis
            if vis:
                a = ss(0.0, 0.2, u) * (1 - ss(0.8, 1.0, u))
                p = kw["base"] + Vector((0.3 * math.sin(2 * u), 0, (2.0 if kw["big"] else 0.9) * u))
                kw["ob"].location = p
                kw["ob"].scale = (0.5 + 0.5 * a, 0.5 + 0.5 * a, 0.5 + 0.5 * a) if a > 0.01 else (0.01,) * 3
                yaw = math.atan2(-(pos.x - p.x), (pos.y - p.y))
                kw["ob"].rotation_euler = (math.radians(88), 0, yaw + math.pi)
        # petals on the breeze, around the camera; the swell thickens them
        dens = 0.25 + 0.75 * min(1.0, sw * 1.3)
        if 69.3 <= t < 80.6:
            dens = max(dens, 0.9)
        fwd = (tgt - pos).normalized()
        centre = pos + fwd * 9.0
        size = Vector((26.0, 26.0, 10.0))
        wind = Vector((0.7, 1.1, -0.18))
        n_vis = int(len(self.petals) * dens)
        for i, pt in enumerate(self.petals):
            vis = i < n_vis
            pt["ob"].hide_render = not vis
            if not vis:
                continue
            raw = Vector((pt["u"][0] * size.x + wind.x * t * pt["w"][0], pt["u"][1] * size.y + wind.y * t * pt["w"][1],
                          pt["u"][2] * size.z + wind.z * t * pt["w"][2]))
            rel = Vector(((raw.x - centre.x) % size.x - size.x / 2, (raw.y - centre.y) % size.y - size.y / 2,
                          (raw.z - centre.z) % size.z - size.z / 2))
            p = centre + rel + Vector((0.15 * math.sin(1.3 * t + 6 * pt["k"]), 0, 0.1 * math.sin(2.1 * t + 9 * pt["k"])))
            gz = H(p.x, p.y) + 0.15
            if p.z < gz:
                p.z = gz + (gz - p.z) * 0.2
            pt["ob"].location = p
            pt["ob"].rotation_euler = (pt["r"][0] + 1.7 * t * pt["w"][0], pt["r"][1] + 1.1 * t, pt["r"][2] + 0.9 * t)
            s = pt["s"] * (1.6 if t > 97.0 and (p - pos).length > 14 else 1.0)
            pt["ob"].scale = (s, s, s)
        # sparkles of morning light: brighter with the swell
        self.mote_mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.0 + 9.0 * sw
        msize = Vector((18.0, 18.0, 7.0))
        mcentre = pos + fwd * 7.0
        for m in self.motes:
            raw = Vector((m["u"][0] * msize.x + 0.12 * t, m["u"][1] * msize.y + 0.2 * t, m["u"][2] * msize.z + 0.1 * t))
            rel = Vector(((raw.x - mcentre.x) % msize.x - msize.x / 2, (raw.y - mcentre.y) % msize.y - msize.y / 2,
                          (raw.z - mcentre.z) % msize.z - msize.z / 2))
            p = mcentre + rel
            p.z = max(p.z, H(p.x, p.y) + 0.3)
            m["ob"].location = p
        # refrain 2: light rises from every home in a slow spiral and gathers into the Earth
        E = Vector((0.0, EMBLEM_Y, EZ + 0.4))
        for o in self.orbs:
            u = (t - o["ts"]) / (130.0 - o["ts"])
            vis = 0.0 < u < 1.0
            o["ob"].hide_render = not vis
            if not vis:
                continue
            e = u * u
            ang = o["ph"] + 5.0 * u
            spiral = Vector((math.cos(ang), math.sin(ang), 0)) * (6.0 * (1 - u) * math.sin(math.pi * min(u * 1.4, 1)))
            p = o["a"].lerp(E, e) + spiral + Vector((0, 0, 4.0 * math.sin(math.pi * u)))
            o["ob"].location = p
            k = o["s"] * ss(0.0, 0.08, u) * (1 - 0.6 * ss(0.85, 1.0, u))
            o["ob"].scale = (k, k, k)
        # the ending: the Earth forms where the light gathers, then the two hearts embrace it
        g = ss(127.2, 129.4, t)
        self.emblem["globe"].scale = (g, g, g)
        self.emblem["globe"].rotation_euler = (0, 0, 0.25 * t)
        self.emblem["globe"].hide_render = g < 0.01
        for k, hp in enumerate(self.emblem["hearts"]):
            hgt = ss(129.4 + 0.3 * k, 131.4 + 0.3 * k, t)
            hp.scale = (hgt, hgt, hgt)
            hp.hide_render = hgt < 0.01
        for o in self.emblem["globe"].children:
            o.hide_render = g < 0.01
        for hp in self.emblem["hearts"]:
            for c in hp.children:
                c.hide_render = hp.hide_render


def setup_render(res, samples):
    sc = bpy.context.scene
    B.render_setup(res, samples, "/tmp/x.png")
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    sc.cycles.transmission_bounces = 2
    sc.cycles.seed = 7
    sc.cycles.use_animated_seed = False
    sc.render.use_persistent_data = True
    sc.render.fps = FPS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", nargs=2, type=int)
    ap.add_argument("--at", default="")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--res", type=int, default=1920)
    ap.add_argument("--samples", type=int, default=8)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    os.makedirs(a.outdir, exist_ok=True)
    film = Film()
    setup_render(a.res, a.samples)
    sc = bpy.context.scene
    if a.at:
        jobs = [(float(x), os.path.join(a.outdir, "at_%06.2f.png" % float(x))) for x in a.at.split(",")]
    else:
        f0, f1 = a.frames
        jobs = [(f / FPS, os.path.join(a.outdir, "f%06d.png" % f)) for f in range(f0, f1)]
    for t, path in jobs:
        if os.path.exists(path):
            continue
        film.update(min(max(t, T0), T1))
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("FRAME", path, flush=True)


if __name__ == "__main__":
    main()
