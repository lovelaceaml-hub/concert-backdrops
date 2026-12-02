"""Song 4, I'm Sorry, Please Forgive Me: "The Bridge of Kind Words" in real 3D (Blender, Cycles).

Anthony (2026-12-02): real 3D in Blender, real modelled geometry, materials, lighting, depth of field, volumetric
atmosphere and particles, a real moving camera; the expressions as lit words inside the scene.

A river town before dawn in the rain: stone houses on both banks, an old stone footbridge with lanterns, mist on
the water. The Apology crosses the bridge as lit golden words and the lanterns light from that bank; the answer
(Inclusiveness) comes back from the other bank, the lanterns meet in the middle, carnations bloom along the
parapet and the rain turns to warm light; then, at dawn, bridge after bridge lights down the river (Respect,
Concession). No people.

    blender -b -P scenes/blender/s04_bridge3d.py -- --t 31 62 190 --out still-{t}.png [--samples 64] [--res 1920x1080]
    blender -b -P scenes/blender/s04_bridge3d.py -- --frames 0 599 --out frames/ --samples 24
"""
import argparse
import math
import os
import random
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "fonts")
F_PHRASE = os.path.join(FONTS, "cormorant-garamond-latin-700-italic.ttf")
F_LABEL = os.path.join(FONTS, "jost-latin-500-normal.ttf")

T = dict(sorry=28.66, embrace=59.02, chorus1=75.38, loud1=84.6, interlude=101.54, verse2=127.68, respect=141.38,
         chorus2=153.7, warm2=162.96, final=179.98, concession=184.7, one=202.14, last=213.86)
WORDS = {
    "Apology": (T["sorry"] - 0.4, 6.4, "#F6CE46", ["“I’m sorry.", "It must have been hard on you.”"]),
    "Inclusiveness": (T["embrace"] - 0.4, 6.0, "#5ABA5A", ["“It’s okay. I understand.”"]),
    "Respect": (T["respect"] - 0.2, 6.0, "#97A5FA", ["“I’d love to hear more", "about your thoughts.”"]),
    "Concession": (T["concession"] - 0.2, 5.8, "#62B2FA", ["“Please, after you.”"]),
}
BRIDGE_Z = -12.0                       # the river runs along -Y in Blender (away from the camera); banks at |x| > 6
RIVER = 6.0
FAR_BRIDGES = [-40.0, -70.0, -105.0, -145.0, -190.0]


def ss(a, b, x):
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def hexc(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (a,)


# ------------------------------------------------------------------------------------------------- state at t
def state(t):
    a0, i0 = WORDS["Apology"][0], WORDS["Inclusiveness"][0]
    s = dict(t=t)
    s["left"] = ss(a0 + 0.5, a0 + 7.0, t)                     # lanterns lit from the near-left bank
    s["right"] = ss(i0 + 0.5, i0 + 6.0, t)
    s["bloom"] = ss(i0 + 3.0, i0 + 9.0, t)
    s["warm"] = 0.3 * ss(a0, a0 + 8, t) + 0.3 * ss(i0, i0 + 8, t) + 0.4 * ss(T["chorus1"], T["interlude"], t)
    s["spread"] = 0.25 * ss(T["chorus1"], T["interlude"], t) + 0.75 * ss(T["verse2"], T["final"], t)
    s["rain"] = (1.0 - 0.5 * ss(a0, a0 + 9, t)) * (1.0 - ss(T["loud1"] - 6.0, T["loud1"], t))
    s["dawn"] = 0.15 * ss(a0, a0 + 9, t) + 0.35 * ss(T["loud1"] - 2, T["chorus2"], t) + 0.5 * ss(T["chorus2"], T["final"], t)
    s["words"] = {}
    for k, (w0, dur, col, lines) in WORDS.items():
        v = ss(w0, w0 + 1.0, t) * (1.0 - ss(w0 + dur, w0 + dur + 1.6, t))
        s["words"][k] = v
    return s


def camera_at(t):
    """(location, target): a slow drift up the river to the bridge, rising over it, then high down the river."""
    keys = [
        (0.0, (0.0, 22.0, 3.5), (0.0, -12.0, 4.0)),
        (27.0, (0.6, 12.0, 2.4), (0.0, -12.0, 4.2)),
        (37.0, (-0.6, 10.0, 2.8), (0.0, -12.0, 4.8)),
        (57.0, (0.5, 8.0, 2.0), (0.0, -12.0, 3.4)),
        (66.0, (-0.5, 10.5, 2.9), (0.0, -12.0, 4.8)),
        (86.0, (0.0, 4.0, 3.6), (0.0, -14.0, 4.2)),
        (101.5, (0.0, -6.0, 7.5), (0.0, -50.0, 3.0)),
        (127.7, (0.0, -22.0, 8.5), (0.0, -80.0, 3.0)),
        (153.7, (0.0, -26.0, 10.5), (0.0, -110.0, 5.0)),
        (180.0, (0.0, -24.0, 14.0), (0.0, -130.0, 8.0)),
        (234.5, (0.0, -20.0, 18.0), (0.0, -150.0, 11.0)),
    ]
    t = min(max(t, 0.0), keys[-1][0])
    i = max(k for k in range(len(keys) - 1) if keys[k][0] <= t) if t > 0 else 0
    i = min(i, len(keys) - 2)

    def tan(k, j):
        k0, k1 = max(k - 1, 0), min(k + 1, len(keys) - 1)
        return [(y - x) / (keys[k1][0] - keys[k0][0]) for x, y in zip(keys[k0][j], keys[k1][j])]
    ta, tb = keys[i][0], keys[i + 1][0]
    u, h = (t - ta) / (tb - ta), tb - ta
    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    out = []
    for j in (1, 2):
        m0, m1 = tan(i, j), tan(i + 1, j)
        out.append(Vector([h00 * a_ + h10 * h * c + h01 * b_ + h11 * h * d
                           for a_, b_, c, d in zip(keys[i][j], keys[i + 1][j], m0, m1)]))
    drift = Vector((0.35 * math.sin(t * 0.21), 0.25 * math.sin(t * 0.17 + 1.0), 0.18 * math.sin(t * 0.29 + 2.0)))
    return out[0] + drift, out[1]


# ------------------------------------------------------------------------------------------------- materials
def mat_principled(name, color, rough=0.6, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit is not None:
        b.inputs["Emission Color"].default_value = emit
        b.inputs["Emission Strength"].default_value = strength
    return m


def mat_emit_by_object(name, cold, warm):
    """An emission whose colour and strength come from the object's colour: rgb = mix amount, alpha = strength."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    info = nt.nodes.new("ShaderNodeObjectInfo")
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = cold
    mix.inputs[7].default_value = warm
    nt.links.new(info.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs[0], mix.inputs[0])
    nt.links.new(mix.outputs[2], em.inputs["Color"])
    nt.links.new(info.outputs["Alpha"], em.inputs["Strength"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def mat_water():
    m = bpy.data.materials.new("water")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexc("#0b1424")
    b.inputs["Roughness"].default_value = 0.06
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_stone():
    m = bpy.data.materials.new("stone")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = hexc("#3a3540")
    ramp.color_ramp.elements[1].color = hexc("#8a7e78")
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55                       # wet stone
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


# ------------------------------------------------------------------------------------------------- geometry
_SHARED = {}


def _shared(kind):
    """One mesh shared by many objects (built with bmesh: much faster than operators for thousands of objects)."""
    import bmesh
    if kind not in _SHARED:
        me = bpy.data.meshes.new("shared_" + kind)
        bm = bmesh.new()
        if kind == "plane":
            bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
        elif kind == "ball":
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        elif kind == "trunk":
            bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=1.0, radius2=0.7, depth=1.0)
        bm.to_mesh(me)
        _SHARED[kind] = me
    return _SHARED[kind]


def _instance(kind, loc, scale, mat, rot=(0, 0, 0), name=None):
    o = bpy.data.objects.new(name or kind, _shared(kind))
    bpy.context.collection.objects.link(o)
    o.location, o.scale, o.rotation_euler = loc, scale, rot
    if not o.data.materials:
        o.data.materials.append(mat)
    else:
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = mat
    return o


def add_box(name, loc, size, mat, bevel=0.04):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0] + loc[0], v.co.y * size[1] + loc[1], v.co.z * size[2] + loc[2]))
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    o.data.materials.append(mat)
    return o


def add_roof(name, loc, w, d, h, mat):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    x, y, z = loc
    v = [bm.verts.new(p) for p in ((x - w / 2 - 0.15, y - d / 2 - 0.15, z), (x + w / 2 + 0.15, y - d / 2 - 0.15, z),
                                   (x + w / 2 + 0.15, y + d / 2 + 0.15, z), (x - w / 2 - 0.15, y + d / 2 + 0.15, z),
                                   (x, y - d / 2 - 0.15, z + h), (x, y + d / 2 + 0.15, z + h))]
    for f in ((0, 1, 4), (2, 3, 5), (0, 4, 5, 3), (1, 2, 5, 4), (0, 3, 2, 1)):
        bm.faces.new([v[i] for i in f])
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    return o


def _window(x, y, z, side, mats, w=0.7, h=0.95):
    return _instance("plane", (x, y, z), (h, w, 1), mats["window"], rot=(0, math.pi / 2, 0), name="window")


def build_town(rng, mats):
    """Rows of stone houses along both banks (facing the river), with chimneys, window grids, doors, and trees."""
    houses = []
    k = 0
    for side in (-1, 1):
        for row in range(4):
            y = 14.0 - rng.uniform(0, 3)
            while y > -230:
                w, d = 3.2 + 1.6 * rng.random(), 3.4 + 1.8 * rng.random()
                floors = 1 + (rng.random() < 0.6) + (row == 0 and rng.random() < 0.35)
                h = 0.6 + 2.3 * floors
                x = side * (RIVER + 3.2 + row * 7.5 + rng.uniform(-0.6, 0.6) + w / 2)
                if abs(y - BRIDGE_Z) < 2.6 and row == 0:            # the bridge's landing: an open little square
                    y -= 5.5
                    continue
                if rng.random() < 0.18 and row > 0:
                    _tree(side * (abs(x) + rng.uniform(-1, 1)), y, mats, rng)
                    y -= 3.5 + rng.uniform(0, 1.5)
                    continue
                wall = mats["walls"][k % len(mats["walls"])]
                add_box("house%d" % k, (x, y, h / 2), (w, d, h), wall)
                add_roof("roof%d" % k, (x, y, h), w, d, 1.3 + 0.7 * rng.random(), mats["roof"])
                if rng.random() < 0.7:
                    add_box("chim%d" % k, (x + side * w * 0.2, y + d * 0.25, h + 1.1), (0.45, 0.45, 1.6), mats["stone"], bevel=0.02)
                wins = []
                fx = x - side * (w / 2 + 0.01)
                cols = max(2, int(d / 1.3))
                for f in range(floors):
                    for c in range(cols):
                        if f == 0 and c == cols // 2:
                            add_box("door%d" % k, (fx, y - d / 2 + (c + 0.5) * d / cols, 0.95), (0.05, 0.8, 1.7), mats["roof"], bevel=0)
                            continue
                        wins.append(_window(fx, y - d / 2 + (c + 0.5) * d / cols, 1.35 + 2.3 * f, side, mats))
                houses.append(dict(x=x, y=y, wins=wins, order=math.hypot(x * 0.5, y - BRIDGE_Z), row=row))
                k += 1
                y -= d + 0.4 + rng.uniform(0, 1.6)
    mx = max(h["order"] for h in houses)
    for h in houses:
        h["order"] /= mx
    return houses


def _tree(x, y, mats, rng):
    _instance("trunk", (x, y, 1.1), (0.14, 0.14, 2.2), mats["bark"])
    for j in range(3):
        r = 1.1 + 0.5 * rng.random()
        _instance("ball", (x + rng.uniform(-0.6, 0.6), y + rng.uniform(-0.6, 0.6), 2.6 + 0.6 * j), (r, r, r), mats["foliage"])


def strip_solid(name, xs, top, bot, y0, y1, mat):
    """A solid between two curves over x (top and bottom), extruded from y0 to y1: smooth, convex quads only."""
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    F = [(bm.verts.new((x, y0, t)), bm.verts.new((x, y0, b_))) for x, t, b_ in zip(xs, top, bot)]
    B = [(bm.verts.new((x, y1, t)), bm.verts.new((x, y1, b_))) for x, t, b_ in zip(xs, top, bot)]
    for i in range(len(xs) - 1):
        bm.faces.new((F[i][1], F[i + 1][1], F[i + 1][0], F[i][0]))
        bm.faces.new((B[i][0], B[i + 1][0], B[i + 1][1], B[i][1]))
        bm.faces.new((F[i][0], F[i + 1][0], B[i + 1][0], B[i][0]))
        bm.faces.new((B[i][1], B[i + 1][1], F[i + 1][1], F[i][1]))
    for e in (0, -1):
        f = (F[e][0], F[e][1], B[e][1], B[e][0])
        bm.faces.new(f if e == -1 else f[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    for poly in me.polygons:
        poly.use_smooth = False
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    return o


def build_bridge(y, mats, scale=1.0, name="bridge", point_lights=True):
    """A stone arch footbridge across the river at depth y: arched body, parapets, lanterns, planters."""
    span = RIVER + 1.2
    parts = dict(lanterns=[], lights=[], planters=[])
    xs = [(-1 + 2 * i / 96) * (span + 1.6) for i in range(97)]

    def deck(x):
        u = min(abs(x) / span, 1.0)
        return 1.0 + 2.2 * (1 - u * u)
    R = RIVER * 0.95
    top = [deck(x) + 0.25 for x in xs]
    bot = [min(2.35 * math.sqrt(max(0.0, 1 - (x / R) ** 2)), deck(x) - 0.45) if abs(x) < R else 0.0 for x in xs]
    sx = [x * scale for x in xs]
    strip_solid(name + "_body", sx, [z * scale for z in top], [z * scale for z in bot], y - 1.25 * scale, y + 1.25 * scale, mats["stone"])
    for sgn in (-1, 1):
        y0 = y + sgn * 1.25 * scale
        strip_solid("%s_par%d" % (name, sgn), sx, [(z + 0.8) * scale for z in top], [(z - 0.02) * scale for z in top],
                    min(y0, y0 - sgn * 0.26 * scale), max(y0, y0 - sgn * 0.26 * scale), mats["stone"])
    n = 24
    for i in range(n):
        um = -1 + 2 * (i + 0.5) / n
        x = um * span
        zdeck = deck(x) + 0.25
        if i % 3 == 1:
            for sgn in (-1, 1):
                p = Vector((x * scale, y + sgn * 1.12 * scale, (zdeck + 1.15) * scale))
                bpy.ops.mesh.primitive_cylinder_add(radius=0.05 * scale, depth=0.4 * scale, location=p - Vector((0, 0, 0.3 * scale)))
                bpy.context.object.data.materials.append(mats["iron"])
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16 * scale, location=p, segments=16, ring_count=8)
                o = bpy.context.object
                o.data.materials.append(mats["lantern"])
                parts["lanterns"].append((um, o))
                if point_lights:
                    lt = bpy.data.lights.new("%s_l%d_%d" % (name, i, sgn), "POINT")
                    lt.color = hexc("#ffcf8a")[:3]
                    lt.shadow_soft_size = 0.2
                    lo = bpy.data.objects.new(lt.name, lt)
                    lo.location = p + Vector((0, 0, 0.05))
                    bpy.context.collection.objects.link(lo)
                    parts["lights"].append((um, lt))
        if i % 2 == 0:
            for sgn in (-1, 1):
                parts["planters"].append(Vector((x * scale, y + sgn * 1.12 * scale, (zdeck + 0.8) * scale)))
    if not point_lights:
        lt = bpy.data.lights.new(name + "_bar", "AREA")
        lt.shape = "RECTANGLE"
        lt.size, lt.size_y = 2 * span * scale, 3.0 * scale
        lt.color = hexc("#ffcf8a")[:3]
        lo = bpy.data.objects.new(lt.name, lt)
        lo.location = (0, y, 5.2 * scale)
        bpy.context.collection.objects.link(lo)
        parts["lights"].append((0.0, lt))
    # the arch below (a few stone rings) and its piers
    for sgn in (-1, 1):
        add_box("%s_pier%d" % (name, sgn), (sgn * (span + 0.8) * scale, y, 1.2 * scale), (2.0 * scale, 2.6 * scale, 2.6 * scale), mats["stone"])
    return parts


def carnation_template(mats):
    """One carnation: a ruffled head (a displaced, flattened sphere), a stem and two leaves."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=0.13, location=(0, 0, 0.32))
    head = bpy.context.object
    head.scale = (1.0, 1.0, 0.55)
    tex = bpy.data.textures.new("ruffle", "CLOUDS")
    tex.noise_scale = 0.03
    d = head.modifiers.new("ruffle", "DISPLACE")
    d.texture = tex
    d.strength = 0.05
    head.data.materials.append(mats["carnation"])
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.32, location=(0, 0, 0.16))
    stem = bpy.context.object
    stem.data.materials.append(mats["leaf"])
    bpy.ops.object.select_all(action="DESELECT")
    head.select_set(True)
    stem.select_set(True)
    bpy.context.view_layer.objects.active = head
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    head.name = "carnation"
    head.hide_render = True
    head.location = (0, 0, -100)
    return head


def place_carnations(tpl, spots, bloom, rng):
    out = []
    for p in spots:
        for j in range(5):
            o = tpl.copy()
            o.data = tpl.data
            bpy.context.collection.objects.link(o)
            o.location = p + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.08, 0.08), 0))
            s = 0.15 + 1.5 * bloom
            o.scale = (s, s, s)
            o.rotation_euler = (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, 6.28))
            o.hide_render = bloom < 0.02
            out.append(o)
    return out


def add_text(body_lines, font, size, color, strength, loc, cam_loc, name, extrude=0.03):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = "\n".join(body_lines)
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.extrude = extrude
    cu.bevel_depth = 0.004
    cu.space_line = 0.95
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    o.location = loc
    d = Vector(cam_loc) - Vector(loc)
    o.rotation_euler = (math.pi / 2 - math.atan2(-d.z, math.hypot(d.x, d.y)) * 0.0, 0, math.atan2(d.x, -d.y) * 0 + math.atan2(-d.x, d.y) * -1)
    m = mat_principled(name + "_m", hexc("#fff6e8"), 0.4, emit=color, strength=strength)
    o.data.materials.append(m)
    return o


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def face_camera(obj, cam_loc):
    d = Vector(cam_loc) - obj.location
    obj.rotation_euler = d.to_track_quat("Z", "Y").to_euler()


# ------------------------------------------------------------------------------------------------- the scene
def _mixc(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(hexc(a), hexc(b)))


def _emit_mat(name, base, color):
    m = mat_principled(name, hexc(base), 0.3, emit=hexc(color), strength=0.0)
    return m, m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]


def _point_cloud(name, n, inst, rotate=False):
    """A mesh of n vertices that instances `inst` on every vertex (positions are set per frame)."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.instance_type = "VERTS"
    o.use_instance_vertices_rotation = rotate
    inst.parent = o
    inst.location = (0, 0, 0)
    inst.hide_render = False
    return o


def _glow(sc):
    """A soft bloom around every light (lanterns, windows, words), as a lens and the rain would give."""
    try:
        ng = bpy.data.node_groups.new("glow", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        gl = ng.nodes.new("CompositorNodeGlare")
        out = ng.nodes.new("NodeGroupOutput")
        gl.inputs["Type"].default_value = "Fog Glow"
        gl.inputs["Quality"].default_value = "High"
        gl.inputs["Threshold"].default_value = 0.6
        gl.inputs["Strength"].default_value = 0.55
        gl.inputs["Size"].default_value = 0.7
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs[0], out.inputs[0])
        sc.compositing_node_group = ng
    except Exception as e:                               # older or newer API: render without the bloom
        print("glow unavailable:", e)


def build(samples, res):
    """Builds the whole world once; apply(R, t) then sets everything that changes with time."""
    import numpy as np
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    rng = random.Random(4)
    R = dict(sc=sc)
    sc.render.engine = os.environ.get("S04_ENGINE", "CYCLES")
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.seed = 4                                   # a fixed noise pattern from frame to frame
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.cycles.max_bounces = 4
    sc.cycles.volume_bounces = 0
    sc.cycles.volume_step_rate = float(os.environ.get("S04_VOLUME_STEP", "1.0"))
    sc.cycles.use_adaptive_sampling = True
    sc.render.use_persistent_data = True                 # keep the scene between film frames (only changes re-sync)
    sc.render.image_settings.file_format = "PNG"
    if os.environ.get("S04_GLOW", "1") != "0":
        _glow(sc)

    # sky: night rain blue to cream and rose dawn
    world = bpy.data.worlds.new("sky")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(coord.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    ramp.color_ramp.elements[0].position = 0.5
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements.new(0.56)
    R["sky"], R["sky_strength"] = ramp.color_ramp.elements, bg.inputs["Strength"]

    mats = dict(
        stone=mat_stone(),
        roof=mat_principled("roof", hexc("#2b2430"), 0.5),
        walls=[mat_principled("wall%d" % i, hexc(c), 0.8) for i, c in enumerate(("#c9b8a8", "#b8a89a", "#d8c8b4", "#a89888"))],
        window=mat_emit_by_object("window", hexc("#5f7fd0"), hexc("#ffe2b8")),
        lantern=mat_principled("lantern", hexc("#fff0d0"), 0.3, emit=hexc("#ffcf8a"), strength=0.0),
        carnation=mat_principled("carnation", hexc("#f4859b"), 0.55),
        petal=mat_principled("petal", hexc("#ff9a8a"), 0.5, emit=hexc("#ffb0a0"), strength=0.4),
        leaf=mat_principled("leaf", hexc("#5a9a4a"), 0.6),
        iron=mat_principled("iron", hexc("#1a1a1e"), 0.4, metal=0.8),
        bark=mat_principled("bark", hexc("#2a2020"), 0.8),
        foliage=mat_principled("foliage", hexc("#2f4a34"), 0.8),
    )
    mats["carnation"].node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.3

    # water, banks, the river walls and low hills on the horizon
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -150, 0.0))
    w = bpy.context.object
    w.scale = (RIVER * 2 + 0.4, 700, 1)
    w.data.materials.append(mat_water())
    ground = mat_principled("ground", hexc("#2e2b33"), 0.9)
    for sgn in (-1, 1):
        add_box("bank%d" % sgn, (sgn * (RIVER + 200), -150, 0.25), (400, 700, 0.5), ground, bevel=0)
        add_box("wall%d" % sgn, (sgn * (RIVER + 0.3), -150, 0.3), (0.6, 700, 1.2), mats["stone"], bevel=0.02)
    hill = mat_principled("hill", hexc("#262434"), 0.95)
    for k in range(9):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(-260 + 65 * k + rng.uniform(-20, 20), -330 - 40 * rng.random(), -8))
        o = bpy.context.object
        o.scale = (70 + 30 * rng.random(), 40, 18 + 14 * rng.random())
        o.data.materials.append(hill)

    R["houses"] = build_town(rng, mats)
    # the dawn glow low on the horizon behind the hills, down the river (the sun stays just below)
    gm = mat_principled("dawnglow", hexc("#ffe6c8"), 1.0, emit=hexc("#ffd6b0"), strength=0.0)
    _instance("ball", (0, -420, -6), (70, 2, 26), gm, name="dawn glow")
    R["dawn_glow"] = gm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]

    # the bridge (each lantern its own glow) and the bridges down the river
    def lanterns(parts):
        glows = []
        for um, lo in parts["lanterns"]:
            m = mats["lantern"].copy()
            lo.data = lo.data.copy()
            lo.data.materials[0] = m
            glows.append((um, m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]))
        return glows, parts["lights"]
    br = build_bridge(BRIDGE_Z, mats)
    R["lanterns"] = lanterns(br)
    tpl = carnation_template(mats)
    R["carnations"] = place_carnations(tpl, br["planters"], 1.0, rng)
    R["far"] = [lanterns(build_bridge(y, mats, 1.0 + 0.1 * k, name="fb%d" % k, point_lights=False))
                for k, y in enumerate(FAR_BRIDGES)]

    # mist over the river (volumetric)
    bpy.ops.mesh.primitive_cube_add(location=(0, -150, 2.0))
    fog = bpy.context.object
    fog.scale = (80, 330, 2.5)
    fm = bpy.data.materials.new("mist")
    fm.use_nodes = True
    fm.node_tree.nodes.remove(fm.node_tree.nodes["Principled BSDF"])
    vol = fm.node_tree.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.8, 0.82, 0.9, 1)
    fm.node_tree.links.new(vol.outputs[0], fm.node_tree.nodes["Material Output"].inputs["Volume"])
    fog.data.materials.append(fm)
    R["mist"] = vol.inputs["Density"]

    # rain: thin streaks on a point cloud that falls with time; petals: small curled ellipsoids drifting down
    bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=0.45, vertices=6)
    streak = bpy.context.object
    rm = mat_principled("rain", hexc("#aebbd4"), 0.1, emit=hexc("#aebbd4"), strength=0.12)
    streak.data.materials.append(rm)
    R["rain_mat"] = rm.node_tree.nodes["Principled BSDF"]
    R["rain"] = _point_cloud("rain", 2600, streak)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
    petal = bpy.context.object
    petal.scale = (0.07, 0.045, 0.014)
    bpy.ops.object.transform_apply(scale=True)
    petal.data.materials.append(mats["petal"])
    R["petals"] = _point_cloud("petals", 1400, petal)
    g = np.random.default_rng(4)
    R["rain_seed"] = g.random((2600, 3))
    R["petal_seed"] = g.random((1400, 5))

    # camera
    camd = bpy.data.cameras.new("cam")
    camd.lens = 32
    camd.dof.use_dof = True
    camd.dof.aperture_fstop = 2.8
    cam = bpy.data.objects.new("cam", camd)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    R["cam"] = cam

    # the lit words, standing in the air over the river (each with its own glow lighting the scene)
    R["words"] = {}
    for k, (w0, dur, col, lines) in WORDS.items():
        if k == "Apology":
            pos = Vector((-1.6, BRIDGE_Z + 1.5, 6.6))
        elif k == "Inclusiveness":
            pos = Vector((1.6, BRIDGE_Z + 1.5, 6.4))
        else:                                             # ahead of where the camera will be, so it drifts past
            cl, ct = camera_at(w0 + dur * 0.5)
            pos = cl + (ct - cl).normalized() * 12.0 + Vector((0, 0, 1.2))
        cl, _ = camera_at(w0 + dur * 0.5)
        size = 0.62 if len(lines) > 1 else 0.72
        ph = add_text(lines, F_PHRASE, size, hexc(col), 0.0, pos, cl, "word_" + k)
        face_camera(ph, cl)
        lab = add_text([k.upper()], F_LABEL, 0.3, hexc(col), 0.0, pos + Vector((0, 0, 0.62 * len(lines) + 0.35)), cl,
                       "label_" + k)
        face_camera(lab, cl)
        lt = bpy.data.lights.new("glow_" + k, "POINT")
        lt.color = hexc(col)[:3]
        lt.shadow_soft_size = 2.0
        lo = bpy.data.objects.new(lt.name, lt)
        lo.location = pos
        bpy.context.collection.objects.link(lo)
        R["words"][k] = (ph, lab, lt)

    sun = bpy.data.lights.new("sun", "SUN")
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = (math.radians(80), 0, math.radians(180))
    bpy.context.collection.objects.link(so)
    R["sun"] = sun
    try:
        sys.path.insert(0, os.path.join(ROOT, "engine"))
        from music_react_s04 import React
        R["rx"] = React(60, int(234.5 * 60) + 2)
    except Exception as e:                               # the picture still works without the music layer
        print("music layer unavailable:", e)
        R["rx"] = None
    return R


def apply(R, t):
    """Sets everything that changes with time to its value at t seconds."""
    import numpy as np
    st = state(t)
    rx = R["rx"]
    pulse = 0.0 if rx is None else 0.35 * rx.downbeat(t) + 0.25 * rx.env("other", t)
    loud = 0.0 if rx is None else rx.loud(t)
    dw = st["dawn"]
    sky = R["sky"]
    sky[0].color = _mixc("#2a3458", "#f6c6b4", dw)
    sky[1].color = _mixc("#05081c", "#5a5c9a", dw)
    sky[2].color = _mixc("#151c3c", "#e3b4c0", dw)
    R["sky_strength"].default_value = 0.6 + 0.8 * dw + 0.15 * loud

    warm = st["warm"]
    for h in R["houses"]:
        k = min(max((warm * 1.25 - h["order"]) / 0.15, 0.0), 1.0)
        if h["row"] == 0 and abs(h["y"] - BRIDGE_Z) < 9:
            k = max(k, st["left"] if h["x"] < 0 else st["right"])
        for wobj in h["wins"]:
            wobj.color = (k, k, k, 1.5 + 8.0 * k * (1.0 + 0.15 * pulse))

    def lit_at(um):
        v = (st["left"] * 1.05 - (1 + um)) / 0.12 if um < 0 else (st["right"] * 1.05 - (1 - um)) / 0.12
        return min(max(v, 0.0), 1.0)
    glows, lights = R["lanterns"]
    for um, strength in glows:
        strength.default_value = 0.3 + 25.0 * lit_at(um) * (1.0 + 0.25 * pulse)
    for um, lt in lights:
        lt.energy = 2.0 + 120.0 * lit_at(um) * (1.0 + 0.25 * pulse)
    for k, (glows, lights) in enumerate(R["far"]):
        f = min(max((st["spread"] * 1.15 - k / len(FAR_BRIDGES)) / 0.25, 0.0), 1.0)
        for _, strength in glows:
            strength.default_value = 0.2 + 30.0 * f * (1.0 + 0.2 * pulse)
        for _, lt in lights:
            lt.energy = 20.0 + 3000.0 * f
    bloom = st["bloom"]
    for o in R["carnations"]:
        s_ = 0.15 + 1.5 * bloom
        o.scale = (s_, s_, s_)
        o.hide_render = bloom < 0.02
    R["mist"].default_value = 0.018 + 0.01 * st["rain"]

    cl, tgt = camera_at(t)
    # rain: falls at 9 m/s in a box that keeps around the camera (wrapping), warming as love arrives
    sd = R["rain_seed"]
    n_on = int(len(sd) * st["rain"])
    x = cl.x - 18 + 36 * sd[:, 0]
    y = cl.y - 4 - (((sd[:, 1] * 44) - (cl.y % 44)) % 44)
    z = 16 - ((sd[:, 2] * 16 + 9.0 * t) % 16)
    pts = np.stack([x, y, z], 1)
    pts[n_on:] = (0, 0, -500)
    R["rain"].data.vertices.foreach_set("co", pts.astype(np.float32).ravel())
    R["rain"].data.update()
    wr = min(1.0, warm * 1.5)
    R["rain_mat"].inputs["Base Color"].default_value = _mixc("#aebbd4", "#ffe2b8", wr)
    R["rain_mat"].inputs["Emission Color"].default_value = _mixc("#aebbd4", "#ffe2b8", wr)
    R["rain_mat"].inputs["Emission Strength"].default_value = 0.12 + 0.5 * wr

    # petals: once the carnations bloom, they drift and turn over the river ahead of the camera
    pdn = R["petal_seed"]
    n_on = int(len(pdn) * min(1.0, bloom * (0.5 + 0.5 * st["spread"])))
    sway = np.sin(t * (0.6 + 0.5 * pdn[:, 3]) + pdn[:, 4] * 6.28)
    x = cl.x - 12 + 24 * pdn[:, 0] + 0.5 * sway
    y = cl.y - 2 - (((pdn[:, 1] * 34) - (cl.y % 34) + 0.3 * t) % 34)
    z = 9 - ((pdn[:, 2] * 9 + (0.45 + 0.3 * pdn[:, 3]) * t) % 9)
    pts = np.stack([x, y, z], 1)
    pts[n_on:] = (0, 0, -500)
    me = R["petals"].data
    me.vertices.foreach_set("co", pts.astype(np.float32).ravel())
    me.update()
    nrm = np.stack([np.sin(pdn[:, 4] * 6.28 + t), np.cos(pdn[:, 3] * 6.28 + 0.7 * t), 0.6 + 0.4 * sway], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    if hasattr(me, "normals_split_custom_set_from_vertices"):
        try:
            me.normals_split_custom_set_from_vertices(nrm.tolist())
        except Exception:
            pass

    cam = R["cam"]
    cam.location = cl
    look_at(cam, tgt)
    cam.data.dof.focus_distance = max(3.0, (tgt - cl).length * 0.55)

    for k, (ph, lab, lt) in R["words"].items():
        v = st["words"][k]
        col = hexc(WORDS[k][2])
        for o, e in ((ph, 6.0), (lab, 5.0)):
            o.hide_render = v <= 0.01
            b = o.data.materials[0].node_tree.nodes["Principled BSDF"]
            b.inputs["Emission Strength"].default_value = e * v
            b.inputs["Alpha"].default_value = min(1.0, v * 1.5)
        lt.energy = 400.0 * v

    R["dawn_glow"].default_value = 6.0 * dw * dw
    sun = R["sun"]
    sun.energy = 0.15 + 2.5 * dw
    sun.color = tuple(a + (b - a) * dw for a, b in zip((0.6, 0.7, 1.0), (1.0, 0.85, 0.7)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=float, nargs="*", default=[], help="still times (s)")
    ap.add_argument("--frames", type=int, nargs=2, default=None, help="film frames A B (inclusive, at --fps)")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--out", required=True, help="a still path with {t}, or a folder for film frames")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--res", default="1920x1080")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    res = tuple(int(x) for x in a.res.split("x"))
    R = build(a.samples, res)
    sc = R["sc"]
    jobs = [(t, a.out.replace("{t}", "%g" % t)) for t in a.t]
    if a.frames:
        os.makedirs(a.out, exist_ok=True)
        jobs += [(f / a.fps, os.path.join(a.out, "f%06d.png" % f)) for f in range(a.frames[0], a.frames[1] + 1)
                 if not os.path.exists(os.path.join(a.out, "f%06d.png" % f))]
    import time
    for m in bpy.data.materials:                         # emissive surfaces glow but are not sampled as lights
        if m.name != "dawnglow":                          # (the real point lights do that): far less noise and time
            m.cycles.emission_sampling = "NONE"
    for t, path in jobs:
        t0 = time.time()
        apply(R, t)
        t1 = time.time()
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("frame t=%.3f apply %.1fs render %.1fs" % (t, t1 - t0, time.time() - t1), flush=True)


if __name__ == "__main__":
    main()
