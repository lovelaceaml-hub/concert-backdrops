"""Song 7 in Blender: "No one is left alone", a golden lake at dusk (3D design, 2026-12-02).

The concert bible's section 0 "Nine different worlds" gives Song 7 its own world: a golden lake at dusk where single
floating lanterns drift alone, find each other and gather until they form a great heart; no one is left alone.
Signature motion: lanterns drifting together. No homes, houses, streets, villages or towns. Design:
project-docs/concert-bible/songs/s07.md.

Every moving part is set from the recording time t (measured music: tools/s07_rich/timing.json and react.json,
numbers only), so any frame renders alone and cloud parts join cleanly.

    blender -b --factory-startup -P tools/s07_lake/lake.py -- --range 3200 3260 --outdir out/frames
    blender -b --factory-startup -P tools/s07_lake/lake.py -- --stills 55.5,178,214 --samples 48 --outdir out/stills
"""
import bisect
import math
import os
import random
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "s07_3d"))
sys.path.insert(0, os.path.join(ROOT, "tools", "s07_rich"))
import scene as S                                   # noqa: E402  (shared Blender helpers: colours, glow, bloom)
from music_react_s07 import React                   # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


FPS = 60
RES = int(arg("--res", "1080"))
SAMPLES = int(arg("--samples", "8"))
OUTDIR = arg("--outdir", "out/frames")
R = React()

FILL, V1, LIFT1, CARE, V2, LIFT2, HUSH, V3 = 13.68, 25.10, 53.33, 65.72, 83.90, 112.23, 136.60, 147.18
LIFT3, WORLD, PEAK, LASTLINE, BK_WORLD = 174.70, 191.92, 209.23, 223.90, 234.5
LAST_3D = BK_WORLD + 0.5
GREETING, CONSIDERATION, RESPECT, CONCESSION = "#EA5A5E", "#EE62A6", "#667AF6", "#62B2FA"
RESPECT_GLOW = "#97A5FA"

LAKE_C = Vector((0.0, 120.0, 0.0))                  # the lake's centre; the heart forms here
N_LANTERNS = 240


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ease(t, a, b):
    return smooth((t - a) / max(b - a, 1e-6))


def lerp(a, b, u):
    return a + (b - a) * u


# ------------------------------------------------------------------------------------------------ camera
# (time, position, aim, lens, f-stop): low over the water, following the lanterns, rising at the end
CAM = [
    (0.0, (-10, -16, 7), (2, 30, 1), 30, 8),
    (13.7, (-6, -6, 3.0), (2, 14, 0.6), 34, 4),
    (25.1, (-3.0, 0.0, 1.4), (0.5, 9, 0.5), 40, 2.4),
    (40.0, (3.5, 1.5, 1.2), (0.8, 10, 0.5), 42, 2.4),
    (53.3, (1.5, 1.0, 1.6), (2.0, 11.5, 0.8), 38, 2.8),
    (61.0, (-3, 2, 2.6), (-6, 24, 0.8), 34, 4),
    (66.0, (-6, 10, 2.4), (-14, 30, 0.6), 36, 3.5),
    (76.0, (-9, 16, 3.2), (-14, 31, 0.6), 38, 3.5),
    (86.0, (-4, 14, 6), (0, 60, 1), 30, 5.6),
    (100.0, (6, 18, 9), (4, 80, 1), 28, 8),
    (112.2, (4, 24, 11), (0, 95, 1), 28, 8),
    (125.0, (-12, 34, 13), (0, 110, 1), 28, 8),
    (136.6, (-18, 44, 9), (0, 112, 1), 30, 8),
    (147.2, (-26, 60, 10), (0, 116, 1), 30, 8),
    (161.0, (-18, 66, 14), (0, 118, 1), 28, 8),
    (174.7, (0, 62, 16), (0, 122, 0), 28, 8),
    (184.0, (14, 58, 22), (0, 124, 0), 26, 11),
    (191.9, (8, 50, 30), (0, 124, 0), 26, 11),
    (209.2, (0, 40, 48), (0, 126, 0), 24, 16),
    (224.0, (0, 36, 66), (0, 128, 2), 24, 16),
    (236.0, (0, 30, 92), (0, 130, 10), 24, 16),
]
CT = [k[0] for k in CAM]


def _cr(p0, p1, p2, p3, u):
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def camera_at(t):
    t = min(max(t, CT[0]), CT[-1])
    i = max(0, min(len(CAM) - 2, bisect.bisect_right(CT, t) - 1))
    v = (t - CT[i]) / (CT[i + 1] - CT[i])
    u = smooth(v) * 0.35 + 0.65 * v
    g = lambda j, k: Vector(CAM[max(0, min(len(CAM) - 1, j))][k])  # noqa: E731
    pos = _cr(g(i - 1, 1), g(i, 1), g(i + 1, 1), g(i + 2, 1), u)
    aim = _cr(g(i - 1, 2), g(i, 2), g(i + 1, 2), g(i + 2, 2), u)
    lens = lerp(CAM[i][3], CAM[i + 1][3], u)
    fs = lerp(CAM[i][4], CAM[i + 1][4], u)
    lo = R.env_smooth("loudness", t, 1.0) if t < R.duration else 0.0
    pos = pos + Vector((0.3 * math.sin(t * 0.21), 0.25 * math.sin(t * 0.17 + 1), 0.12 * math.sin(t * 0.13 + 2)))
    pos.z = max(pos.z + 0.4 * lo * min(1.0, pos.z / 4), 0.7)
    return pos, aim, lens, fs


def heart_point(u):
    """The classic heart curve, u in [0, 1), about 2 units wide, point toward -y (toward the camera)."""
    a = 2 * math.pi * u
    x = 16 * math.sin(a) ** 3
    y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
    return x / 17.0, (y + 2.0) / 17.0


# ------------------------------------------------------------------------------------------------ the film
class Lake:
    def __init__(self, samples=SAMPLES):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = self.sc = bpy.context.scene
        sc.render.engine = "BLENDER_EEVEE"
        sc.render.resolution_x, sc.render.resolution_y = RES * 16 // 9, RES
        sc.render.fps = FPS
        sc.eevee.taa_render_samples = samples
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGB"
        sc.render.use_persistent_data = True
        sc.eevee.use_raytracing = True                 # the water mirrors the lanterns and the sky
        try:
            sc.eevee.ray_tracing_method = "SCREEN"
            sc.eevee.ray_tracing_options.resolution_scale = "2"
        except Exception as e:                           # noqa: BLE001
            print("RAYTRACE", e)
        sc.eevee.volumetric_samples = 32
        self.rnd = random.Random(7)
        self.make_water()
        self.make_shore()
        self.make_lilies()
        self.sky, self.bg, self.sun, self.haze = S.light_rig(sc)
        self.sky.sun_rotation = math.radians(180)          # the sun sets beyond the far shore
        self.sky.aerosol_density = 3.0
        self.sky.air_density = 1.6
        self.sky.sun_intensity = 0.35
        self.sky.sun_size = math.radians(1.2)
        self.haze.inputs["Anisotropy"].default_value = 0.3
        self.sun.data.specular_factor = 0.0
        self.sun.data.angle = math.radians(6)
        self.sun.rotation_euler.z = math.radians(180)
        self.haze_obj = bpy.data.objects["haze"]
        self.haze_obj.location = (0, 300, 40)
        self.make_lanterns()
        self.plan()
        self.words = [
            self.make_words(["“How are you?”"], "Greeting", GREETING, GREETING, LIFT1 + 0.3, 61.6, 9),
            self.make_words(["“Can I give you a hand", "with anything?”"], "Consideration", CONSIDERATION,
                            CONSIDERATION, CARE + 0.3, 74.6, 12),
            self.make_words(["“I’d love to hear more", "about your thoughts.”"], "Respect", RESPECT,
                            RESPECT_GLOW, LIFT2 + 0.35, 121.0, 30),
            self.make_words(["“Please, after you.”"], "Concession", CONCESSION, CONCESSION, LIFT3 + 0.3,
                            183.5, 34),
        ]
        self.petals = self.make_petals(200)
        bpy.ops.object.camera_add()
        self.cam = bpy.context.object
        sc.camera = self.cam
        self.cam.data.dof.use_dof = True
        self.cam.data.clip_end = 2000
        S.bloom(sc)

    # ............................................................................................ the world
    def make_water(self):
        bpy.ops.mesh.primitive_plane_add(size=1400, location=(0, 300, 0))
        w = bpy.context.object
        w.name = "lake"
        m = bpy.data.materials.new("lake water")
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = S.hexc("#1c2630")
        b.inputs["Roughness"].default_value = 0.03
        b.inputs["Specular IOR Level"].default_value = 0.6
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.0, 2.6, 1.0)  # ripples stretched across the view
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.noise_dimensions = "4D"
        nz.inputs["Scale"].default_value = 0.35
        nz.inputs["Detail"].default_value = 6.0
        nz.inputs["Roughness"].default_value = 0.55
        self.water_w = nz.inputs["W"]
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.05
        bp.inputs["Distance"].default_value = 0.05
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        w.data.materials.append(m)

    def make_shore(self):
        """Low hills and dark trees round the far shore, the sun setting beyond them."""
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=260, y_subdivisions=260, size=1400, location=(0, 300, 0))
        g = bpy.context.object
        g.name = "shore"
        for v in g.data.vertices:
            x, y = v.co.x, v.co.y + 300
            r = math.hypot(x / 1.4, y - 140)
            h = (r - 260) * 0.09 + 6 * math.sin(x * 0.012 + 1.3) + 3 * math.sin(x * 0.031 + y * 0.01)
            v.co.z = max(-2.0, min(h, 30 + 10 * math.sin(x * 0.007)))
        bpy.ops.object.shade_smooth()
        g.data.materials.append(S.textured("shore", "#3c4a34", "#5c6a3c", 0.05, 0.9, bump=0.3))
        foliage = S.textured("far trees", "#2f3f2e", "#465a3a", 1.5, 0.9, bump=0.4)
        rr = random.Random(3)
        for i in range(160):
            a = rr.uniform(math.radians(15), math.radians(165))
            r = rr.uniform(275, 330)
            x, y = math.cos(a) * r * 1.4, 140 + math.sin(a) * r
            rr2 = math.hypot(x / 1.4, y - 140)
            z = max(-2.0, (rr2 - 260) * 0.09 + 6 * math.sin(x * 0.012 + 1.3) + 3 * math.sin(x * 0.031 + y * 0.01))
            s = rr.uniform(4, 9)
            bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=s * 0.45, depth=s * 1.6, location=(x, y, z + s * 0.75))
            bpy.context.object.data.materials.append(foliage)

    def make_lilies(self):
        """Lily pads with soft pink carnation-like blooms floating near where the story begins."""
        pad = S.mat("lily pad", "#4f7a3e", 0.45, subsurface=0.1)
        bloom_a = S.mat("bloom", "#f6889a", 0.5, subsurface=0.4, sheen=0.5)
        bloom_b = S.mat("bloom pale", "#ffc4cc", 0.5, subsurface=0.4, sheen=0.5)
        leaf = S.mat("leaf", "#6faa58", 0.6, subsurface=0.2)
        rr = random.Random(9)
        spots = []
        while len(spots) < 70:
            x, y = rr.uniform(-22, 22), rr.uniform(2, 44)
            if abs(x) < 3.5 and y < 14:                  # keep the hero lantern's water open
                continue
            if all(math.hypot(x - a, y - b) > 1.6 for a, b in spots):
                spots.append((x, y))
        for k, (x, y) in enumerate(spots):
            r = rr.uniform(0.35, 0.8)
            bpy.ops.mesh.primitive_circle_add(vertices=20, radius=r, fill_type="NGON", location=(x, y, 0.015))
            o = bpy.context.object
            o.rotation_euler.z = rr.uniform(0, 6.3)
            o.data.materials.append(pad)
            if k % 3 == 0:
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.16, location=(x, y, 0.12))
                b = bpy.context.object
                d = b.modifiers.new("ruffle", "DISPLACE")
                tx = bpy.data.textures.new("ruffle", "CLOUDS")
                tx.noise_scale = 0.05
                d.texture = tx
                d.strength = 0.08
                b.scale = (1, 1, 0.7)
                b.data.materials.append(bloom_a if k % 2 else bloom_b)
        self.leaf = leaf
        self.bloom_mat = bloom_b

    def make_lanterns(self):
        """Floating paper lanterns: a little wooden float, a glowing paper shade (its warmth carried by the
        object colour, so one material serves every lantern) and a flame."""
        wood = S.mat("lantern wood", "#6b4a34", 0.7)
        paper = bpy.data.materials.new("lantern paper")
        paper.use_nodes = True
        nt = paper.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = S.hexc("#f2c890")
        b.inputs["Roughness"].default_value = 0.8
        b.inputs["Subsurface Weight"].default_value = 0.3
        oi = nt.nodes.new("ShaderNodeObjectInfo")
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 6.0
        nt.links.new(oi.outputs["Color"], b.inputs["Emission Color"])
        nt.links.new(oi.outputs["Alpha"], mul.inputs[0])
        nt.links.new(mul.outputs[0], b.inputs["Emission Strength"])
        # the shade: a tapered box with an open top, built once and shared
        r0, r1, h = 0.26, 0.21, 0.5
        verts = [(-r0, -r0, 0.06), (r0, -r0, 0.06), (r0, r0, 0.06), (-r0, r0, 0.06),
                 (-r1, -r1, h), (r1, -r1, h), (r1, r1, h), (-r1, r1, h)]
        faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0)]
        shade = bpy.data.meshes.new("shade")
        shade.from_pydata(verts, [], faces)
        shade.update()
        shade.materials.append(paper)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -60))
        fl = bpy.context.object
        fl.scale = (0.66, 0.66, 0.08)
        bpy.ops.object.transform_apply(scale=True)
        float_mesh = fl.data
        float_mesh.materials.append(wood)
        bpy.data.objects.remove(fl)
        flame = S.glow("flame", "#ffd08a", 60.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, segments=10, ring_count=6, location=(0, 0, -60))
        fo = bpy.context.object
        fo.scale = (1, 1, 1.8)
        bpy.ops.object.transform_apply(scale=True)
        flame_mesh = fo.data
        flame_mesh.materials.append(flame)
        bpy.data.objects.remove(fo)
        # frame edges of the shade (thin dark wood)
        edges = bpy.data.meshes.new("frame")
        ev = []
        ef = []
        for (x0, y0, z0), (x1, y1, z1) in [(verts[i], verts[i + 4]) for i in range(4)] + \
                [(verts[4 + i], verts[4 + (i + 1) % 4]) for i in range(4)]:
            n = len(ev)
            d = 0.012
            ev += [(x0 - d, y0 - d, z0), (x0 + d, y0 + d, z0), (x1 + d, y1 + d, z1), (x1 - d, y1 - d, z1)]
            ef.append((n, n + 1, n + 2, n + 3))
        edges.from_pydata(ev, [], ef)
        edges.update()
        edges.materials.append(wood)
        self.lanterns = []
        for i in range(N_LANTERNS):
            root = bpy.data.objects.new("lantern", None)
            bpy.context.collection.objects.link(root)
            for me in (float_mesh, shade, flame_mesh, edges):
                o = bpy.data.objects.new("lantern part", me)
                bpy.context.collection.objects.link(o)
                o.parent = root
                if me is flame_mesh:
                    o.location = (0, 0, 0.16)
                if me is shade:
                    self_shade = o
            self.lanterns.append(dict(root=root, shade=self_shade, phase=self.rnd.uniform(0, 6.3),
                                      sc=self.rnd.uniform(0.9, 1.15)))
        # the first lantern's warmth falls on the water around it
        bpy.ops.object.light_add(type="POINT", location=(0, 0, 0.35))
        self.hero_light = bpy.context.object
        self.hero_light.data.color = S.hexc("#ffbe72")[:3]
        self.hero_light.data.shadow_soft_size = 0.3
        self.hero_light.data.use_shadow = False
        bpy.ops.object.light_add(type="POINT", location=(0, 0, 0.35))
        self.partner_light = bpy.context.object
        self.partner_light.data.color = S.hexc("#ffbe72")[:3]
        self.partner_light.data.use_shadow = False

    # ............................................................................................ the story
    def plan(self):
        """Each lantern's journey: alone, then paired, then a small flotilla, then its place in the heart.
        Waypoints are (arrival time, position, brightness); they move between waypoints over a while before."""
        rr = random.Random(21)
        n = N_LANTERNS
        # alone: scattered over the lake, far apart
        pos0 = [Vector((0.6, 10.0, 0)), Vector((5.5, 16.0, 0)), Vector((-14.0, 30.0, 0))]
        while len(pos0) < n:
            a, r = rr.uniform(0, 2 * math.pi), 220 * math.sqrt(rr.random())
            p = Vector((math.cos(a) * r * 1.2, 125 + math.sin(a) * r * 0.75, 0))
            if p.y < 18 or (p - Vector((0, 10, 0))).length < 14:
                continue
            if all((p - q).length > 7.0 for q in pos0):
                pos0.append(p)
        self.pos0 = pos0
        # pairs: the first two meet on the Greeting; then pairs form across the lake one per beat
        left = list(range(3, n))
        pairs = [(0, 1)]
        while len(left) > 1:
            i = min(left, key=lambda k: (pos0[k] - Vector((0, 10, 0))).length)
            left.remove(i)
            j = min(left, key=lambda k: (pos0[k] - pos0[i]).length)
            left.remove(j)
            pairs.append((i, j))
        beats = R.beats_from(LIFT1, len(pairs) + 2)
        way = {i: [(0.0, pos0[i], 0.38)] for i in range(n)}
        for k, (i, j) in enumerate(pairs):
            tp = beats[k] if k < len(beats) else beats[-1]
            mid = (pos0[i] + pos0[j]) / 2
            d = (pos0[j] - pos0[i])
            d = d.normalized() if d.length > 1e-3 else Vector((1, 0, 0))
            way[i].append((tp, mid - d * 0.42, 0.75))
            way[j].append((tp, mid + d * 0.42, 0.75))
        self.pairs = pairs
        self.pair_time = {i: beats[k] for k, (a, b) in enumerate(pairs) for i in (a, b)}
        # the lonely one (lantern 2) is nearly out until three pairs come round it on Consideration
        lonely = 2
        bt = R.beats_from(CARE + 0.1, 8)
        helpers = sorted([p for p in pairs[1:12]], key=lambda p: (pos0[p[0]] - pos0[lonely]).length)[:3]
        for k, (i, j) in enumerate(helpers):
            ang = math.radians(-60 + 60 * k)
            for m, idx in enumerate((i, j)):
                way[idx] = [w for w in way[idx] if w[0] < bt[k]]
                spot = pos0[lonely] + Vector((math.sin(ang + m * 0.35), -math.cos(ang + m * 0.35), 0)) * 1.15
                way[idx].append((bt[k + 2], spot, 0.85))
        way[lonely] = [(0.0, pos0[lonely], 0.08), (bt[2], pos0[lonely], 0.08), (bt[3], pos0[lonely], 0.9)]
        self.lonely, self.care_t = lonely, bt[3]
        # flotillas: pairs gather into small groups across the lake, one group per beat on Respect
        mids = [((pos0[a] + pos0[b]) / 2, (a, b)) for a, b in pairs]
        n_groups = 22
        centres = [mids[k * len(mids) // n_groups][0].copy() for k in range(n_groups)]
        for _ in range(8):
            groups = [[] for _ in centres]
            for m, ab in mids:
                g = min(range(len(centres)), key=lambda c: (centres[c] - m).length)
                groups[g].append(ab)
            centres = [sum((((pos0[a] + pos0[b]) / 2) for a, b in grp), Vector()) / max(1, len(grp)) if grp
                       else centres[k] for k, grp in enumerate(groups)]
        order = sorted(range(len(centres)), key=lambda g: (centres[g] - LAKE_C).length, reverse=True)
        bt = R.beats_from(LIFT2, len(order) + 3)
        self.group_t = {}
        for k, g in enumerate(order):
            members = [i for ab in groups[g] for i in ab]
            c = centres[g].copy()
            # each flotilla also drifts a third of the way toward the middle of the lake
            c = c + (LAKE_C - c) * 0.33
            for m, i in enumerate(members):
                a = m * 2.4
                rad = 0.9 * math.sqrt(m + 0.5)
                way[i].append((max(bt[k], way[i][-1][0] + 6.0), c + Vector((math.cos(a) * rad, math.sin(a) * rad, 0)),
                               0.85))
                self.group_t[i] = bt[k]
        # the heart: from the long lift the flotillas flow in streams, giving way to each other, into the heart;
        # complete on the peak
        slots = []
        n_out = int(n * 0.72)
        for k in range(n_out):
            hx, hy = heart_point(k / n_out)
            slots.append(LAKE_C + Vector((hx * 34, hy * 30 - 6, 0)))
        rr2 = random.Random(5)
        while len(slots) < n:
            hx, hy = heart_point(rr2.random())
            f = rr2.uniform(0.15, 0.85)
            slots.append(LAKE_C + Vector((hx * 34 * f, (hy - 0.15) * 30 * f + 0.15 * 30 - 6 + (-2), 0)))
        # assign lanterns to slots by angle around the lake centre, so streams do not cross
        ang = lambda p: math.atan2(p.y - LAKE_C.y, p.x - LAKE_C.x)  # noqa: E731
        cur = sorted(range(n), key=lambda i: ang(way[i][-1][1]))
        sl = sorted(range(n), key=lambda s: ang(slots[s]))
        assign = {cur[k]: slots[sl[k]] for k in range(n)}
        # arrival times: streams alternate sides (one gives way, then the other), on the beat
        beats = [b for b in R.beats_from(LIFT3, 60) if b < PEAK - 0.5]
        by_side = sorted(range(n), key=lambda i: (abs(assign[i].x - LAKE_C.x) < 4, -(assign[i].y)))
        self.heart_t = {}
        for k, i in enumerate(by_side):
            ta = beats[min(len(beats) - 1, (k * len(beats)) // n)]
            ta = max(ta, way[i][-1][0] + 8.0)
            ta = min(ta, PEAK)
            way[i].append((ta, assign[i], 1.0))
            self.heart_t[i] = ta
        self.way = way

    def lantern_state(self, i, t):
        w = self.way[i]
        k = bisect.bisect_right([x[0] for x in w], t)
        if k >= len(w):
            p, br = w[-1][1], w[-1][2]
        elif k == 0:
            p, br = w[0][1], w[0][2]
        else:
            (t0, p0, b0), (t1, p1, b1) = w[k - 1], w[k]
            span = min(t1 - t0, 9.0 if i > 2 else 6.5)      # they set off a while before they arrive
            u = smooth((t - (t1 - span)) / span)
            p = p0.lerp(p1, u)
            br = b0 + (b1 - b0) * smooth((t - (t1 - 0.6)) / 0.9)
        return p.copy(), br

    def make_words(self, lines, label, col, glow_col, t_in, t_out, dist):
        """The expression as glowing lettering standing over the water, facing the camera's path, its light
        falling on the lake (and mirrored in it)."""
        tm = (t_in + t_out) / 2
        pos, aim, lens, _ = camera_at(tm)
        fwd = (aim - pos).normalized()
        flat = Vector((fwd.x, fwd.y, 0)).normalized()
        width = dist * 36.0 / lens
        n = max(len(s) for s in lines)
        size = min(0.70 * width / (0.42 * n), width * 0.11)
        loc = pos + fwd * dist
        loc.z = max(loc.z, 0) + size * (0.6 + 0.5 * (len(lines) - 1))
        root = bpy.data.objects.new("words " + label, None)
        bpy.context.collection.objects.link(root)
        root.location = loc
        root.rotation_euler = (-flat).to_track_quat("Z", "Y").to_euler()
        fnt = bpy.data.fonts.load(os.path.join(S.FONTS, "cormorant-garamond-latin-700-italic.ttf"))
        fl = bpy.data.fonts.load(os.path.join(S.FONTS, "jost-latin-500-normal.ttf"))
        core = S.glow("word core " + label, "#fff4e4", 0.0)
        halo = S.glow("word halo " + label, glow_col, 0.0)
        lab = S.glow("word label " + label, glow_col, 0.0)
        top = (len(lines) - 1) * size * 0.58
        for i, line in enumerate(lines):
            for mt, z, off in ((core, 0.0, 0.0), (halo, -size * 0.06, size * 0.035)):
                cu = bpy.data.curves.new("line", "FONT")
                cu.body, cu.font, cu.size, cu.align_x, cu.align_y = line, fnt, size, "CENTER", "CENTER"
                cu.extrude = size * 0.03 if off == 0 else 0.0
                cu.offset = off
                ob = bpy.data.objects.new("line", cu)
                bpy.context.collection.objects.link(ob)
                ob.parent = root
                ob.location = (0, top - i * size * 1.16, z)
                ob.data.materials.append(mt)
        cu = bpy.data.curves.new("label", "FONT")
        cu.body, cu.font, cu.size, cu.align_x, cu.align_y = " ".join(label.upper()), fl, size * 0.3, "CENTER", "CENTER"
        ob = bpy.data.objects.new("label", cu)
        bpy.context.collection.objects.link(ob)
        ob.parent = root
        ob.location = (0, top + size * 0.95, 0)
        ob.data.materials.append(lab)
        bpy.ops.object.light_add(type="POINT", location=loc - Vector((0, 0, size * 1.4)))
        lt = bpy.context.object
        lt.data.color = S.hexc(glow_col)[:3]
        lt.data.energy = 0.0
        lt.data.use_shadow = False
        lt.data.specular_factor = 0.0
        lt.data.shadow_soft_size = 0.2
        root.scale = (0, 0, 0)
        return dict(root=root, core=core, halo=halo, lab=lab, light=lt, t_in=t_in, t_out=t_out, size=size,
                    loc=loc.copy())

    def make_petals(self, n):
        rr = random.Random(5)
        blossom = S.mat("blossom", "#ffb8c8", 0.45, emit="#ffd0dc", strength=0.6, subsurface=0.5)
        carn = S.mat("carnation petal", "#f0606e", 0.5, subsurface=0.3)
        protos = []
        for m, rad in ((blossom, 0.045), (carn, 0.04)):
            bpy.ops.mesh.primitive_circle_add(vertices=10, radius=rad, fill_type="NGON", location=(0, 0, -50))
            o = bpy.context.object
            o.data.materials.append(m)
            protos.append(o)
        bpy.ops.mesh.primitive_plane_add(size=0.09, location=(0, 0, -50))
        o = bpy.context.object
        o.data.materials.append(self.leaf)
        protos.append(o)
        out = []
        for i in range(n):
            r = rr.random()
            src = protos[0] if r < 0.6 else (protos[1] if r < 0.8 else protos[2])
            ob = bpy.data.objects.new("petal", src.data)
            bpy.context.collection.objects.link(ob)
            out.append(dict(ob=ob, base=Vector((rr.random(), rr.random(), rr.random())),
                            vel=Vector((rr.uniform(0.010, 0.022), rr.uniform(-0.006, 0.006), rr.uniform(-0.010, -0.004))),
                            spin=Vector((rr.uniform(-2, 2), rr.uniform(-2, 2), rr.uniform(-1, 1))),
                            sc=rr.uniform(0.7, 1.4)))
        return out

    # ............................................................................................ a frame
    def set_time(self, t):
        pos, aim, lens, fs = camera_at(t)
        cam = self.cam
        cam.location = pos
        cam.rotation_euler = (aim - pos).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.data.dof.aperture_fstop = fs
        cam.data.dof.focus_distance = max(2.0, (aim - pos).length)
        loud = R.env_smooth("loudness", t, 0.6) if t < R.duration else 0.0
        self.water_w.default_value = t * 0.06

        # golden dusk deepening to rose and lavender; the sun sinks behind the far hills
        dusk = ease(t, 120.0, 232.0)
        self.sky.sun_elevation = math.radians(2.6 - 2.3 * dusk)
        self.bg.inputs["Strength"].default_value = 0.30 - 0.06 * dusk
        self.sun.data.energy = 3.0 - 2.2 * dusk
        a, b = S.hexc("#ffc887"), S.hexc("#ff8a6a")
        self.sun.data.color = tuple(a[k] + (b[k] - a[k]) * dusk for k in range(3))
        self.sun.rotation_euler = (math.radians(87.4 + 2.3 * dusk), 0, math.radians(180))
        self.haze.inputs["Density"].default_value = 0.0016 - 0.0005 * dusk
        a, b = S.hexc("#ffdcae"), S.hexc("#e8a8b8")
        self.haze.inputs["Color"].default_value = tuple(a[k] + (b[k] - a[k]) * dusk for k in range(3)) + (1,)

        # lanterns: drift, bob on the ripples, glow brighter once they are together; at the peak the heart
        # breathes, then the lanterns lift gently into the air
        warm, rose = S.hexc("#ff9a3c"), S.hexc("#ff7a5a")
        lift = ease(t, PEAK + 2.0, BK_WORLD)
        for i, L in enumerate(self.lanterns):
            p, br = self.lantern_state(i, t)
            ph = L["phase"]
            drift = Vector((0.25 * math.sin(t * 0.11 + ph), 0.2 * math.sin(t * 0.09 + 2 * ph), 0))
            togetherness = br
            p = p + drift * (1.0 - 0.7 * togetherness)
            p.z = 0.03 * math.sin(t * 1.3 + ph) + lift * (2.5 + 2.0 * math.sin(ph * 3)) * (0.6 + 0.4 * (i % 3) / 2)
            L["root"].location = p
            L["root"].rotation_euler = (0.04 * math.sin(t * 1.1 + ph), 0.04 * math.cos(t * 0.9 + ph), ph + 0.1 * t * 0.2)
            L["root"].scale = (L["sc"],) * 3
            pk = 1.0 + 0.5 * math.exp(-abs(t - PEAK) / 1.0) * (t > PEAK - 0.3)
            meet = 0.0
            for key in ("pair", "group", "heart"):
                tt = (self.pair_time if key == "pair" else self.group_t if key == "group" else self.heart_t).get(i)
                if tt is not None and t >= tt:
                    meet = max(meet, math.exp(-(t - tt) / 0.45))
            v = br * (1.0 + 0.9 * meet) * pk * (0.92 + 0.14 * loud + 0.06 * math.sin(t * 3.1 + ph))
            c = tuple(warm[k] + (rose[k] - warm[k]) * 0.35 * dusk for k in range(3))
            L["shade"].color = (c[0], c[1], c[2], min(1.0, 0.6 * v))
        for lt, idx in ((self.hero_light, 0), (self.partner_light, 1)):
            p, br = self.lantern_state(idx, t)
            lt.location = self.lanterns[idx]["root"].location + Vector((0, 0, 0.3))
            lt.data.energy = 6.0 * br * (1.0 - ease(t, 90, 110))

        # the words in light over the water
        for w in self.words:
            v = ease(t, w["t_in"], w["t_in"] + 1.1) * (1.0 - ease(t, w["t_out"], w["t_out"] + 1.4))
            s = (0.92 + 0.08 * v) if v > 0 else 0.0
            w["root"].scale = (s, s, s)
            w["root"].location = w["loc"] + Vector((0, 0, 0.5 * w["size"] * (1 - v)))
            w["core"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 7.0 * v
            w["halo"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 10.0 * v
            w["lab"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 14.0 * v
            w["light"].data.energy = 2500.0 * v * (w["size"] / 3.0) ** 2

        # blossom and carnation petals drifting over the water in front of the camera
        fwd = (aim - pos).normalized()
        dist = min(14.0, (aim - pos).length * 0.6)
        centre = pos + fwd * dist
        box = Vector((22.0, 22.0, 8.0)) * max(1.0, dist / 10)
        strings = R.env_smooth("strings_high", t, 0.8) if t < R.duration else 0.0
        amount = 0.25 + 0.45 * strings + 0.4 * ease(t, PEAK - 18, PEAK) - 0.2 * ease(t, HUSH, HUSH + 1) * (1 - ease(t, V3 - 2, V3))
        for k, p in enumerate(self.petals):
            q = p["base"] + p["vel"] * t
            f = Vector((q.x % 1.0, q.y % 1.0, q.z % 1.0))
            edge = min(f.x, 1 - f.x, f.y, 1 - f.y, f.z, 1 - f.z)
            vis = smooth(edge / 0.12) * (1.0 if (k / len(self.petals)) < amount else 0.0)
            loc = centre + Vector(((f.x - 0.5) * box.x, (f.y - 0.5) * box.y, (f.z - 0.5) * box.z))
            loc.z = max(loc.z, 0.05)
            p["ob"].location = loc
            p["ob"].rotation_euler = (p["spin"].x * t, p["spin"].y * t, p["spin"].z * t)
            s = p["sc"] * vis * max(1.0, dist / 10) ** 0.5
            p["ob"].scale = (s, s * 0.6, s)


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    if "--stills" in ARGS:
        L = Lake(samples=SAMPLES)
        for k, s in enumerate(arg("--stills", "").split(",")):
            L.set_time(float(s))
            L.sc.render.filepath = os.path.join(OUTDIR, f"still-{k + 1}.png")
            bpy.ops.render.render(write_still=True)
            print("STILL", k + 1, s, flush=True)
        return
    if "--list" in ARGS:
        frames = [int(x) for x in arg("--list", "").split(",")]
    else:
        a, b = (int(x) for x in ARGS[ARGS.index("--range") + 1:ARGS.index("--range") + 3])
        frames = range(a, b)
    L = Lake()
    t0 = time.time()
    for f in frames:
        t = f / FPS
        if t >= LAST_3D:
            continue                                     # the shared Earth ending covers these frames
        L.set_time(t)
        L.sc.render.filepath = os.path.join(OUTDIR, f"f{f:05d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"FRAME {f} t={t:.3f} {time.time() - t0:.1f}s", flush=True)
    print("DONE", len(frames), f"{time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
