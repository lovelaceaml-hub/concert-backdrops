"""Song 08, Out of Heaven, Favor From God: "The Blossom Tree on the Summit", the 1080p60 film in real 3D (Blender).

A mountain top at sunset; light pours down from the sky like a slow golden waterfall onto one great blossom tree,
which flowers branch by branch into the glowing evening. Signature motion: light falling and blossoms bursting,
on the music (timeline.json: measured beats, loudness and story times). Encouragement, Compliment and Gratitude
stand as lit 3D words beside the tree. The scene is built once; each frame sets the sky, light, blossoms, petals,
words and camera, then EEVEE renders it (CPU, software OpenGL in the cloud). compose.py adds the glow, the fades
and the shared bookends layer, and encodes the part.

    .tools/blender-5.2.4-linux-x64/blender -b -noaudio --python tools/style_tests/s08/blender/film.py -- \
        --timeline timeline.json --range 0 450 --outdir frames [--samples 8] [--stills 16.5,72,105]
"""
import argparse
import json
import math
import os
import random
import sys
import time

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as SC  # noqa: E402
import tree as TR  # noqa: E402

lin, mat, link = SC.lin, SC.mat, SC.link


def ss(a, b, x):
    u = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def keys(t, ks):
    """Smooth interpolation through (time, value) keys."""
    if t <= ks[0][0]:
        return ks[0][1]
    for (a, va), (b, vb) in zip(ks[:-1], ks[1:]):
        if t < b:
            return va + (vb - va) * ss(a, b, t)
    return ks[-1][1]


def catmull(t, ks):
    """Camera path: Catmull-Rom through (time, Vector) keys, so the camera never stops at a key."""
    if t <= ks[0][0]:
        return ks[0][1].copy()
    if t >= ks[-1][0]:
        return ks[-1][1].copy()
    i = max(k for k in range(len(ks) - 1) if ks[k][0] <= t)
    p0 = ks[max(i - 1, 0)][1]
    p1, p2 = ks[i][1], ks[i + 1][1]
    p3 = ks[min(i + 2, len(ks) - 1)][1]
    u = (t - ks[i][0]) / (ks[i + 1][0] - ks[i][0])
    u = u * u * (3 - 2 * u) * 0.35 + u * 0.65            # a little easing, never a full stop
    u2, u3 = u * u, u * u * u
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3)


_PROTO = {}


def inst(kind, m, loc=(0, 0, 0), r=1.0):
    """A new object sharing one unit mesh per (shape, material): fast to build with thousands of objects."""
    key = (kind, m.name)
    if key not in _PROTO:
        if kind[0] == "ico":
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=kind[1], radius=1.0)
        else:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=1.0)
        ob = bpy.context.object
        if kind[1] >= 2:
            bpy.ops.object.shade_smooth()
        me = ob.data
        me.materials.append(m)
        bpy.data.objects.remove(ob)
        _PROTO[key] = me
    ob = bpy.data.objects.new(kind[0], _PROTO[key])
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.scale = (r, r, r)
    return ob


class Film:
    def __init__(self, tl, samples):
        self.tl = tl
        self.T = tl["T"]
        self.rnd = random.Random(8)
        SC.clear()
        sc = bpy.context.scene
        self.sc = sc
        TR.terrain()
        self.world()
        self.lamps()
        self.m_bark = mat("bark", base="#3a2a22", rough=0.85)
        self.m_blooms = [mat("bloom%d" % i, base=c, emit=c, strength=0.6, rough=0.55, sss=0.4)
                         for i, c in enumerate(("#f6a0c8", "#ffd0e0", "#EE62A6", "#fff0f4"))]
        self.m_glow = mat("bloom light", base="#fff4dc", emit="#ffe0a0", strength=30.0)
        self.m_drop = mat("drop", base="#fff0c0", emit="#ffd070", strength=40.0)
        self.m_star = mat("star", base="#fff6e8", emit="#fff6e8", strength=0.0)
        self.m_thanks = mat("thanks", base="#ffe0a0", emit="#F2B25E", strength=30.0)
        self.top = self.tree()
        self.light_column()
        self.petal_pool()
        self.thanks_pool()
        self.stars()
        self.words()
        self.cam = SC.camera((0, -80, self.top.z + 4), (0, 0, self.top.z + 11), 26, 60, 5.6)
        self.camera_path()
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = samples
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
        sc.view_settings.view_transform = "AgX"
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_depth = "8"

    # ------------------------------------------------------------------------------------------ the world
    def world(self):
        w = bpy.data.worlds.new("sky")
        self.sc.world = w
        w.use_nodes = True
        nt = w.node_tree
        self.bg = nt.nodes["Background"]
        self.sky = nt.nodes.new("ShaderNodeTexSky")
        try:
            self.sky.sky_type = "MULTIPLE_SCATTERING"
        except TypeError:
            self.sky.sky_type = "NISHITA"
        self.sky.sun_rotation = math.radians(185)
        self.sky.altitude = 200
        nt.links.new(self.sky.outputs["Color"], self.bg.inputs["Color"])

    def lamps(self):
        bpy.ops.object.light_add(type="SUN", location=(0, 0, 50))
        self.sun = bpy.context.object
        self.sun.data.color = lin("#ffb878")[:3]
        self.sun.data.angle = math.radians(2)
        bpy.ops.object.light_add(type="SUN", location=(0, 0, 50))
        self.moon = bpy.context.object
        self.moon.data.color = lin("#8aa0ff")[:3]
        self.moon.rotation_euler = (math.radians(40), 0, math.radians(30))
        bpy.ops.object.light_add(type="SUN", location=(0, 0, 50))
        self.fill = bpy.context.object
        self.fill.data.color = lin("#ffa070")[:3]
        self.fill.rotation_euler = (math.radians(70), 0, math.radians(-20))
        bpy.ops.object.light_add(type="POINT", location=(0, 0, 0))
        self.inner = bpy.context.object                 # the tree's own glow in the evening
        self.inner.data.color = lin("#ffc8a0")[:3]
        self.inner.data.shadow_soft_size = 4.0

    # ------------------------------------------------------------------------------------------- the tree
    def tree(self):
        rnd = self.rnd
        top = Vector((0, 0, TR.summit_height(0, 0) - 0.4))
        tips = []

        def branch(p, d, length, radius, depth):
            q = p + d * length
            cu = bpy.data.curves.new("b", "CURVE")
            cu.dimensions = "3D"
            cu.bevel_depth = radius
            cu.bevel_resolution = 3
            sp = cu.splines.new("BEZIER")
            sp.bezier_points.add(1)
            mid = (p + q) / 2 + Vector((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 0.2)) * length * 0.3
            for i, (pt, h1, h2) in enumerate(((p, p - d, mid), (q, mid, q + d))):
                bp = sp.bezier_points[i]
                bp.co, bp.handle_left, bp.handle_right = pt, h1, h2
            sp.bezier_points[0].radius = 1.0
            sp.bezier_points[1].radius = 0.6
            ob = bpy.data.objects.new("branch", cu)
            bpy.context.collection.objects.link(ob)
            ob.data.materials.append(self.m_bark)
            if depth >= 5:
                tips.append(q)
                return
            for _ in range(2 if depth > 1 else 3):
                ang = rnd.uniform(0, 2 * math.pi)
                nd = (d * 0.55 + Vector((math.cos(ang), math.sin(ang), 0)) * 0.7 + Vector((0, 0, 0.35))).normalized()
                branch(q, nd, length * rnd.uniform(0.62, 0.78), radius * 0.62, depth + 1)
        branch(top, Vector((0, 0, 1)), 6.5, 0.85, 0)
        tips.sort(key=lambda q: q.z)
        # each tip: two closed buds, seven blossoms that burst open on a beat, sometimes a bright heart
        bloom = [(self.T["entry"] - 0.5, 0.0), (self.T["entry"] + 5.0, 0.12), (self.T["wind"], 0.2),
                 (self.T["spread"], 0.26), (self.T["praise"], 0.40), (self.tl["CMP"][0] + 0.2, 0.44),
                 (self.tl["CMP"][0] + 3.0, 0.70), (self.T["meet"] - 0.2, 0.74), (self.T["meet"] + 2.5, 0.88),
                 (self.T["thanks"], 0.9), (self.T["answer"], 1.0)]
        beats = self.tl["beats"]
        self.clusters = []
        n = len(tips)
        for i, q in enumerate(tips):
            want = (i + 0.5) / n
            t0 = next((a + (b - a) * 0.5 for (a, va), (b, vb) in zip(bloom[:-1], bloom[1:]) if va <= want < vb or
                       (va < want <= vb)), bloom[-1][0])
            # inside its segment, open where the bloom curve crosses `want`, then on the next beat
            for (a, va), (b, vb) in zip(bloom[:-1], bloom[1:]):
                if va < want <= vb:
                    lo, hi = a, b
                    for _ in range(30):
                        m = (lo + hi) / 2
                        if keys(m, bloom) < want:
                            lo = m
                        else:
                            hi = m
                    t0 = hi
                    break
            t0 = next((b for b in beats if b >= t0), t0)
            parts = []
            for k in range(9):
                bud = k < 2
                p = q + Vector((rnd.gauss(0, 0.9), rnd.gauss(0, 0.9), rnd.gauss(0.2, 0.6)))
                r = rnd.uniform(0.35, 0.65) * (0.4 if bud else 1.0)
                ob = inst(("ico", 2 if bud else 3), self.m_bark if bud else rnd.choice(self.m_blooms), p, r)
                parts.append((ob, bud, t0 + rnd.uniform(0, 0.18), r))
                if not bud and rnd.random() < 0.18:
                    g = inst(("ico", 2), self.m_glow, p, r * 0.35)
                    parts.append((g, False, t0 + 0.25, r * 0.35))
            self.clusters.append((q, t0, parts))
        self.inner.location = top + Vector((0, -2, 11))
        return top

    # ------------------------------------------------------------------------------- the falling light
    def light_column(self):
        top = self.top
        bpy.ops.mesh.primitive_cylinder_add(radius=4.5, depth=140, location=(top.x + 1.0, top.y + 1.0, top.z + 76))
        c = bpy.context.object
        vm = bpy.data.materials.new("falling light")
        vm.use_nodes = True
        nt = vm.node_tree
        nt.nodes.remove(nt.nodes["Principled BSDF"])
        v = nt.nodes.new("ShaderNodeVolumePrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sx = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sx.inputs[0])
        m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
        nt.links.new(sx.outputs[0], m1.inputs[0]); nt.links.new(sx.outputs[0], m1.inputs[1])
        m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
        nt.links.new(sx.outputs[1], m2.inputs[0]); nt.links.new(sx.outputs[1], m2.inputs[1])
        m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = "ADD"
        nt.links.new(m1.outputs[0], m3.inputs[0]); nt.links.new(m2.outputs[0], m3.inputs[1])
        fall = nt.nodes.new("ShaderNodeMath"); fall.operation = "SUBTRACT"
        fall.inputs[0].default_value = 1.0
        nt.links.new(m3.outputs[0], fall.inputs[1])
        pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.use_clamp = True
        nt.links.new(fall.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 3.0
        self.col_d = nt.nodes.new("ShaderNodeMath"); self.col_d.operation = "MULTIPLY"
        nt.links.new(pw.outputs[0], self.col_d.inputs[0])
        self.col_e = nt.nodes.new("ShaderNodeMath"); self.col_e.operation = "MULTIPLY"
        nt.links.new(pw.outputs[0], self.col_e.inputs[0])
        nt.links.new(self.col_d.outputs[0], v.inputs["Density"])
        nt.links.new(self.col_e.outputs[0], v.inputs["Emission Strength"])
        v.inputs["Emission Color"].default_value = lin("#ffcf70")
        v.inputs["Color"].default_value = lin("#ffe2a0")
        nt.links.new(v.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
        c.data.materials.append(vm)
        self.column = c
        rnd = random.Random(11)
        self.drops = []
        for i in range(520):
            r = rnd.uniform(0.05, 0.16)
            ob = inst(("ico", 1), self.m_drop, (0, 0, 0), r)
            self.drops.append((ob, r, rnd.gauss(0, 3.0), 3 + rnd.gauss(0, 3.0), rnd.uniform(0, 86), rnd.uniform(0.8, 1.3),
                               rnd.random()))

    # ------------------------------------------------------------------------------------------- petals
    def petal_pool(self):
        rnd = random.Random(21)
        events = []
        # a burst from every tip as it opens, and a steady drift once blossoms are out (more when loud)
        for q, t0, _ in self.clusters:
            for _ in range(6):
                events.append((t0 + rnd.uniform(0, 0.4), q, 2.2))
        open_tips = sorted(self.clusters, key=lambda c: c[1])
        t = self.T["entry"]
        while t < self.tl["T"]["climax"] + 4:
            out = [c for c in open_tips if c[1] <= t]
            if out:
                q = rnd.choice(out)[0]
                events.append((t, q, 0.7))
            f = int(t * 60)
            loud = self.tl["loud"][min(f, len(self.tl["loud"]) - 1)]
            t += 0.5 / (0.6 + 2.2 * len(out) / max(len(open_tips), 1) * (0.5 + loud))
        events.sort(key=lambda e: e[0])
        self.petals = []
        for t0, q, kick in events:
            r = rnd.uniform(0.1, 0.22)
            ob = inst(("uv", 1), rnd.choice(self.m_blooms), (0, 0, 0), 0.0)
            v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.uniform(0.2, 1.0))).normalized() * kick
            self.petals.append((ob, r, t0, q + Vector((rnd.gauss(0, 0.8), rnd.gauss(0, 0.8), rnd.gauss(0, 0.5))), v,
                                rnd.uniform(0, 6.28), rnd.uniform(0.6, 1.6), rnd.uniform(16, 26)))

    def thanks_pool(self):
        """Thanks rising as small lights from the blossoms (Gratitude), then the warm answer falling back."""
        rnd = random.Random(31)
        self.thanks = []
        a, b = self.tl["GRA"][0] - 0.5, self.T["soul"]
        for i in range(160):
            q = rnd.choice(self.clusters)[0]
            r = rnd.uniform(0.1, 0.24)
            ob = inst(("ico", 1), self.m_thanks, (0, 0, 0), 0.0)
            self.thanks.append((ob, r, a + (b - a - 6) * rnd.random(), q + Vector((rnd.gauss(0, 1.2), rnd.gauss(0, 1.2), 0)),
                                rnd.uniform(1.4, 2.6), rnd.uniform(0, 6.28)))

    def stars(self):
        rs = random.Random(5)
        for _ in range(420):
            a, e = rs.uniform(-1.6, 1.6), rs.uniform(0.06, 0.9)
            p = Vector((400 * math.sin(a) * math.cos(e), 400 * math.cos(a) * math.cos(e), 400 * math.sin(e)))
            inst(("ico", 1), self.m_star, p, rs.uniform(0.3, 0.8))

    # -------------------------------------------------------------------------------------------- words
    def words(self):
        top = self.top
        place = {"Encouragement": ((17, -14, top.z + 16), (88, 0, -8), 1.9, "ENC"),
                 "Compliment": ((-17, -14, top.z + 16), (88, 0, 10), 1.9, "CMP"),
                 "Gratitude": ((-15, -18, top.z + 22), (88, 0, 8), 1.7, "GRA")}
        self.wordsets = []
        for label, (loc, rot, size, key) in place.items():
            obs = SC.lit_words(label, Vector(loc), tuple(math.radians(r) for r in rot), size, None)
            mats = {m for ob in obs for m in ob.data.materials}
            info = []
            for m in mats:
                b = m.node_tree.nodes["Principled BSDF"]
                info.append((b, b.inputs["Emission Strength"].default_value))
                try:
                    m.surface_render_method = "BLENDED"
                except (AttributeError, TypeError):
                    pass
            self.wordsets.append((obs, info, self.tl[key], Vector(loc)))

    # ------------------------------------------------------------------------------------------- camera
    def camera_path(self):
        T, z = self.T, self.top.z
        E, C, G = self.tl["ENC"], self.tl["CMP"], self.tl["GRA"]
        cl = T["climax"]
        V = Vector
        self.cpos = [(0.0, V((-4, -96, z + 2))), (T["favor"], V((-6, -78, z + 4))), (E[0] - 2, V((-9, -58, z + 6))),
                     (E[1], V((-7, -49, z + 7.5))), (T["wind"] + 2, V((-30, -50, z + 5))),
                     (T["spread"] + 3, V((-38, -32, z + 9))), (T["olive"], V((-20, -44, z + 4))),
                     (T["praise"] - 2, V((16, -52, z + 6))), (C[0] + 0.5, V((10, -47, z + 5))),
                     (C[1], V((8, -42, z + 5.5))), (T["meet"] - 3, V((-22, -36, z + 2))),
                     (T["meet"] + 4, V((18, -38, z + 3))), (G[0] - 0.5, V((1, -60, z + 4))),
                     (G[1], V((-1, -54, z + 5))), (T["soul"] + 4, V((24, -58, z + 10))),
                     (T["home"], V((-16, -66, z + 14))), (T["deeds"], V((10, -72, z + 22))),
                     (T["glory"], V((0, -78, z + 30))), (cl + 6, V((0, -84, z + 42))), (225.0, V((0, -86, z + 50)))]
        self.ctgt = [(0.0, V((0, 0, z + 12))), (E[0] - 2, V((3, 0, z + 11))), (E[1], V((3, 0, z + 11.5))),
                     (T["spread"] + 3, V((0, 0, z + 10))), (C[0] - 1, V((-1, 0, z + 11))), (C[1], V((-2, 0, z + 11.5))),
                     (T["meet"], V((0, 0, z + 12))), (G[0] - 0.5, V((-1, 0, z + 15))), (G[1], V((-1, 0, z + 15.5))),
                     (T["soul"] + 4, V((0, 0, z + 12))), (T["glory"], V((0, 0, z + 16))), (cl + 6, V((0, 0, z + 34))),
                     (225.0, V((0, 10, z + 70)))]

    # -------------------------------------------------------------------------------------- one frame
    def frame(self, f):
        tl, T = self.tl, self.T
        t = f / tl["fps"]
        fi = min(f, len(tl["loud"]) - 1)
        loud, beat = tl["loud"][fi], tl["beat"][fi]
        hour = ss(T["favor"], T["soul"] + 6.0, t)
        # sky and light: sunset, dusk, glowing evening
        el = keys(t, [(0, 6.0), (T["entry"], 4.0), (tl["CMP"][0], 1.4), (tl["GRA"][0], -0.6), (T["soul"] + 6, -3.5),
                      (T["climax"], -5.0)])
        self.sky.sun_elevation = math.radians(el)
        self.bg.inputs["Strength"].default_value = 0.55 - 0.2 * hour
        self.sun.rotation_euler = (math.radians(90 - el), 0, math.radians(185))
        self.sun.data.energy = 1.6 * (1 - hour) + 0.25 * hour
        self.moon.data.energy = 0.08 * hour
        self.fill.data.energy = 1.1 * (1 - hour) + 0.12 * hour
        self.m_star.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = \
            40.0 * ss(T["soul"], T["soul"] + 12, t)
        glow = 0.6 + 1.0 * ss(T["favor"], tl["CMP"][1], t) + 2.4 * ss(T["soul"] - 4, T["home"], t)
        glow *= 1.0 + 0.25 * beat * ss(T["entry"], T["entry"] + 2, t)
        for m in self.m_blooms:
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = glow
        self.inner.data.energy = 4000.0 * ss(T["soul"] - 6, T["home"], t) * (0.8 + 0.4 * loud)
        self.sc.view_settings.exposure = keys(t, [(0, -0.4), (tl["CMP"][0], -0.25), (T["soul"] + 6, 0.15)])
        # the falling light: begins on the first loud entry, grows with the music, swells at the big moments
        base = keys(t, [(T["entry"] - 0.6, 0.0), (T["entry"] + 0.4, 0.75), (T["olive"], 0.6), (T["praise"], 0.85),
                        (T["bride"], 0.7), (T["meet"], 1.1), (T["thanks"], 0.8), (T["soul"] + 6, 0.5),
                        (T["lamp"], 0.6), (T["glory"], 1.0), (T["climax"] + 3, 0.6), (T["climax"] + 8, 0.0)])
        swell = sum(s * math.exp(-max(t - p, 0) / 2.2) * (t >= p) for p, s in tl["peaks"] if p > T["entry"] - 1)
        amount = max(base * (0.65 + 0.5 * loud) + 0.25 * min(swell, 1.2) * (base > 0.05), 0.0)
        self.col_d.inputs[1].default_value = 0.012 * amount
        self.col_e.inputs[1].default_value = 2.2 * amount
        self.column.hide_render = amount < 0.01
        top = self.top
        speed = 5.0 + 4.0 * loud
        n_on = int(len(self.drops) * min(amount, 1.0))
        for i, (ob, r, dx, dy, z0, sp, ph) in enumerate(self.drops):
            if i >= n_on:
                ob.scale = (0, 0, 0)
                continue
            z = 4.0 + (z0 - t * 6.0 * sp - ph * speed) % 86.0
            ob.location = (top.x + dx, top.y + dy, top.z + z)
            ob.scale = (r, r, r * (1.0 + 1.6 * min(amount, 1.0)))
        # blossoms burst open on their beats
        for q, t0, parts in self.clusters:
            for ob, bud, ts, r in parts:
                u = (t - ts) / 0.55
                if bud:
                    s = 1.0 - ss(0.0, 0.4, u) if t >= ts - 0.1 else 1.0
                else:
                    s = 0.0 if u <= 0 else (1.28 * math.sin(min(u, 1.0) * math.pi * 0.62) / math.sin(math.pi * 0.62)
                                            if u < 1 else 1.0 + 0.28 * math.exp(-(u - 1) * 3) * math.cos((u - 1) * 6))
                    s *= 1.0 + 0.05 * beat
                s *= r
                ob.scale = (s, s, s)
        # petals: a burst as each tip opens, then drifting on the evening wind
        wind = Vector((1.4, 0.5, -0.55))
        for ob, r, t0, p0, v, ph, spin, life in self.petals:
            a = t - t0
            if a < 0 or a > life:
                ob.scale = (0, 0, 0)
                continue
            drag = 1.0 - math.exp(-a / 0.8)
            wv = Vector((wind.x * (0.6 + 0.5 * math.sin(ph * 3.1)), wind.y + 1.6 * math.cos(ph * 2.3),
                         wind.z * (0.8 + 0.3 * math.sin(ph * 1.7))))
            p = p0 + v * 0.8 * drag + wv * a + Vector((math.sin(a * 1.3 + ph) * 0.8, math.cos(a * 0.9 + ph), 0))
            ob.location = p
            k = min(a / 0.3, 1.0) * (1.0 - ss(life - 3, life, a)) * r
            ob.scale = (k, 0.5 * k, 0.15 * k)
            ob.rotation_euler = (a * spin + ph, a * spin * 0.7, ph)
        # thanks rising
        for ob, r, t0, p0, sp, ph in self.thanks:
            a = t - t0
            if a < 0 or a > 9:
                ob.scale = (0, 0, 0)
                continue
            ob.location = p0 + Vector((math.sin(a + ph) * 0.6, math.cos(a * 0.8 + ph) * 0.6, a * sp))
            k = min(a / 0.5, 1.0) * (1 - ss(6, 9, a)) * r
            ob.scale = (k, k, k)
        # the words: fade in, hold at least four seconds, fade out
        for obs, info, (a, b), loc in self.wordsets:
            vis = ss(a - 0.2, a + 0.6, t) * (1 - ss(b, b + 1.0, t))
            for ob in obs:
                ob.hide_render = vis <= 0.001
            for bsdf, e in info:
                bsdf.inputs["Alpha"].default_value = vis
                bsdf.inputs["Emission Strength"].default_value = e * vis
        # camera
        cam = self.cam
        p = catmull(t, self.cpos)
        g = catmull(t, self.ctgt)
        cam.location = p
        cam.rotation_euler = (g - p).to_track_quat("-Z", "Y").to_euler()
        cam.data.dof.focus_distance = (Vector((0, 0, top.z + 11)) - p).length
        cam.data.dof.aperture_fstop = 5.6


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--stills", default="")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--samples", type=int, default=8)
    a = ap.parse_args(argv)
    tl = json.load(open(a.timeline))
    tb = time.time()
    F = Film(tl, a.samples)
    print(f"built in {time.time() - tb:.0f}s: {len(F.petals)} petals, {len(F.clusters)} tips, {len(bpy.data.objects)} objects", flush=True)
    os.makedirs(a.outdir, exist_ok=True)
    frames = [int(round(float(s) * tl["fps"])) for s in a.stills.split(",")] if a.stills else range(*a.range)
    t0 = time.time()
    for i, f in enumerate(frames):
        F.frame(f)
        F.sc.frame_set(f)
        F.sc.render.filepath = os.path.join(os.path.abspath(a.outdir), f"f{f:05d}.png")
        bpy.ops.render.render(write_still=True)
        if i % 30 == 0:
            print(f"frame {f} ({i + 1}/{len(frames)}) {time.time() - t0:.0f}s", flush=True)
    print("done", len(frames), f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
