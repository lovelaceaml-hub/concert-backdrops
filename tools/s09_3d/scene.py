"""Song 9, Let's Save the World: the 3D scene in Blender (Anthony, 2026-12-02: real 3D, lit words in the scene).

"The carnation wind": a stone cottage on a sunlit hillside, a carnation in its window box. Its petals lift on a
warm wind and carry the love out over the valley; where they settle the meadows bloom, the villages warm, and
lit words of Mother's love form in the air (Greeting, Gratitude, Inclusiveness, Concession, also in other
languages). At the end the wind rises above the clouds and the petals gather into a heart that holds the Earth.

Run (Blender in background):
    blender -b --factory-startup -P tools/s09_3d/scene.py -- --shot 1 --out work/s09_3d --res 1920x1080 --samples 64

Shots (the three design stills): 1 the carnation and the first word, 2 the valley in bloom with the peak word,
3 above the clouds, the heart of petals holding the Earth.
"""
import argparse
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Euler, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "fonts")
SERIF_IT = os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf")
SANS = os.path.join(FONTS, "jost-latin-500-normal.ttf")
KO = "/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf"
JP = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"

EXPR = {"Greeting": ("“How are you?”", "#EA5A5E"),
        "Gratitude": ("“Thank you. It’s all thanks to you.\nYou’ve worked hard.”", "#F2B25E"),
        "Inclusiveness": ("“It’s okay. I understand.”", "#5ABA5A"),
        "Concession": ("“Please, after you.”", "#62B2FA")}


def hexrgb(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)


# ------------------------------------------------------------------------------------------- materials
def mat(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0, sss=0.0, sheen=0.0, alpha=1.0, trans=0.0,
        coat=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.4, 0.2, 0.15)
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = hexrgb(emit)
        b.inputs["Emission Strength"].default_value = strength
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
    return m


def noise_mat(name, c1, c2, scale=8.0, rough=0.8, bump=0.3):
    """A two-tone material broken up by noise, with a little bump (stone, plaster, grass ground)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 8.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = hexrgb(c1)
    ramp.color_ramp.elements[1].color = hexrgb(c2)
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = bump
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(nz.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], b.inputs["Normal"])
    return m


def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj


def mesh_obj(name, verts, faces, material=None, smooth=True, coll=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    if material:
        o.data.materials.append(material)
    return link(o, coll)


def add_box(name, size, loc, material, bevel=0.0, coll=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        m = o.modifiers.new("bevel", "BEVEL")
        m.width = bevel
        m.segments = 2
    o.data.materials.append(material)
    if coll:
        for c in o.users_collection:
            c.objects.unlink(o)
        coll.objects.link(o)
    return o


# ------------------------------------------------------------------------------------------- the land
def ground_h(x, y):
    """Rolling green hills; the cottage sits on a low rise; a valley opens toward -y."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    h = (22.0 * np.sin(x * 0.007) * np.cos(y * 0.006) + 9.0 * np.sin(x * 0.019 + y * 0.013)
         + 2.0 * np.sin(x * 0.07 + 1.3) * np.cos(y * 0.06)) * (1 - np.exp(-(x ** 2 + y ** 2) / 4000.0)) + 8.0
    h += 4.0 * np.exp(-(x ** 2 + y ** 2) / 900.0)                    # the cottage's rise
    h -= 26.0 * np.exp(-((x - 0.25 * y) ** 2) / (2 * 40.0 ** 2)) * (1 - np.exp(-(y ** 2) / 3000.0)) * (y < 0)
    return h


def terrain(size=1600.0, n=360):
    xs = np.linspace(-size / 2, size / 2, n)
    X, Y = np.meshgrid(xs, xs - size * 0.35)
    Z = ground_h(X, Y)
    verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    faces = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)]
    m = noise_mat("meadow ground", "#5E9E4A", "#8CC46A", scale=0.05, rough=0.9, bump=0.15)
    return mesh_obj("land", verts, faces, m)


def river():
    t = np.linspace(0, 1, 260)
    y = -60 - 900 * t
    x = 0.25 * y + 14 * np.sin(t * 9)
    w = 5 + 9 * t
    L = np.stack([x - w, y, ground_h(x, y) + 0.4], 1)
    R = np.stack([x + w, y, ground_h(x, y) + 0.4], 1)
    verts = np.concatenate([L, R])
    n = len(t)
    faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    return mesh_obj("river", verts, faces, mat("river", "#7CC0E0", rough=0.05, coat=1.0, trans=0.3))


# ------------------------------------------------------------------------------------------- the cottages
def cottage(name, loc, yaw, scale=1.0, warm=True, coll=None, window_box=False):
    """A small stone cottage: plaster walls on a stone footing, a steep tiled roof with eaves, a chimney, a
    wooden door, deep windows with frames and warm light behind the glass."""
    parts = []
    plaster = M["plaster"]
    w, d, h = 5.0, 4.0, 3.0
    parts.append(add_box(name + " walls", (w, d, h), (0, 0, h / 2), plaster, bevel=0.05))
    parts.append(add_box(name + " footing", (w + 0.25, d + 0.25, 0.5), (0, 0, 0.25), M["stone"], bevel=0.06))
    # roof: two slabs meeting at the ridge, with eaves
    pitch = math.radians(42)
    run = d / 2 + 0.45
    slab = run / math.cos(pitch)
    for s in (-1, 1):
        parts.append(add_box(name + " roof", (w + 0.7, slab, 0.18),
                             (0, s * run / 2, h + math.tan(pitch) * run / 2 - 0.1), M["tiles"], bevel=0.03,
                             rot=(-s * pitch, 0, 0)))
    # gable ends
    for sx in (-1, 1):
        g = mesh_obj(name + " gable", [(sx * w / 2, -d / 2, h), (sx * w / 2, d / 2, h),
                                         (sx * w / 2, 0, h + math.tan(pitch) * d / 2)], [(0, 1, 2)], plaster,
                     smooth=False, coll=coll)
        parts.append(g)
    parts.append(add_box(name + " chimney", (0.6, 0.6, 2.2), (w * 0.28, 0.8, h + 1.4), M["stone"], bevel=0.04))
    # front (-y) door and windows
    parts.append(add_box(name + " door", (0.95, 0.12, 1.9), (0.0, -d / 2 - 0.02, 0.95 + 0.4), M["wood"], bevel=0.03))
    for sx in (-1.55, 1.55):
        parts.append(add_box(name + " frame", (1.05, 0.16, 1.05), (sx, -d / 2 - 0.03, 1.9), M["frame"], bevel=0.02))
        parts.append(add_box(name + " glass", (0.85, 0.05, 0.85), (sx, -d / 2 - 0.09, 1.9),
                             M["window warm"] if warm else M["window dim"]))
        parts.append(add_box(name + " sill", (1.25, 0.35, 0.1), (sx, -d / 2 - 0.15, 1.33), M["stone"], bevel=0.02))
    if window_box:
        parts.append(add_box(name + " window box", (1.2, 0.4, 0.35), (1.55, -d / 2 - 0.35, 1.2), M["wood"], bevel=0.03))
    root = bpy.data.objects.new(name, None)
    link(root, coll)
    for p in parts:
        p.parent = root
        if coll and p.name in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.unlink(p)
            coll.objects.link(p)
    root.location = loc
    root.rotation_euler = (0, 0, yaw)
    root.scale = (scale, scale, scale)
    return root


# ------------------------------------------------------------------------------------------- the carnation
def petal_mesh(n_u=14, n_v=9, length=1.0, width=0.75, ruffle=0.10, seed=0):
    """One carnation petal: a fan, cupped, with a frilled, toothed outer edge."""
    r = np.random.default_rng(seed)
    V, F = [], []
    for i in range(n_u):
        u = i / (n_u - 1)
        for j in range(n_v):
            v = (j / (n_v - 1) - 0.5)
            ang = v * width * (0.3 + 0.9 * u)
            rad = length * u * (1 + ruffle * 0.6 * u * math.sin(23 * v + seed))
            x = rad * math.sin(ang)
            y = rad * math.cos(ang)
            z = 0.25 * u * u + ruffle * u ** 2 * math.sin(31 * v + 3 * seed) + 0.04 * r.normal()
            V.append((x, y, z))
    for i in range(n_u - 1):
        for j in range(n_v - 1):
            a = i * n_v + j
            F.append((a, a + 1, a + n_v + 1, a + n_v))
    return V, F


def carnation(name, loc, scale=1.0, coll=None):
    root = bpy.data.objects.new(name, None)
    link(root, coll)
    V, F = [], []
    k = 0
    for layer, (count, tilt, ln) in enumerate([(7, 70, 1.0), (9, 52, 0.9), (9, 36, 0.78), (8, 20, 0.62), (6, 8, 0.45)]):
        for p in range(count):
            pv, pf = petal_mesh(length=ln, seed=k)
            yaw = 2 * math.pi * (p + 0.5 * layer) / count
            R = Euler((math.radians(90 - tilt), 0, yaw)).to_matrix()
            for v in pv:
                V.append(tuple(R @ Vector(v) + Vector((0, 0, 0.05 * layer))))
            F.extend([tuple(i + k * 0 + len(V) - len(pv) for i in f) for f in pf])
            k += 1
    head = mesh_obj(name + " head", V, F, M["carnation"], coll=coll)
    sol = head.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.015
    head.parent = root
    # calyx, stem and leaves
    bpy.ops.mesh.primitive_cone_add(radius1=0.18, radius2=0.28, depth=0.5, location=(0, 0, -0.2))
    cal = bpy.context.active_object
    cal.data.materials.append(M["leaf"])
    cal.parent = root
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=3.0, location=(0, 0, -1.9))
    st = bpy.context.active_object
    st.data.materials.append(M["leaf"])
    st.parent = root
    for s in (-1, 1):
        lv = [(0, 0, 0), (s * 0.6, 0.05, 0.25), (s * 1.3, 0.0, 0.55), (s * 0.7, -0.05, 0.3)]
        lf = mesh_obj(name + " leaf", lv, [(0, 1, 2, 3)], M["leaf"], coll=coll)
        lf.location = (0, 0, -2.2 + 0.5 * s)
        lf.parent = root
    for o in [cal, st]:
        if coll:
            for c in o.users_collection:
                c.objects.unlink(o)
            coll.objects.link(o)
    root.location = loc
    root.scale = (scale, scale, scale)
    return root


# ------------------------------------------------------------------------------------------- scatter
def scatter(name, src, points, rots, scales, coll=None):
    """Instances of the object `src` at the given points (geometry nodes: Instance on Points)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in points], [], [])
    me.attributes.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(rots, np.float32).ravel())
    me.attributes.new("scl", "FLOAT", "POINT").data.foreach_set("value", np.asarray(scales, np.float32).ravel())
    o = bpy.data.objects.new(name, me)
    link(o, coll)
    ng = bpy.data.node_groups.new(name + " nodes", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    m2p = N.new("GeometryNodeMeshToPoints")
    info = N.new("GeometryNodeObjectInfo")
    info.inputs["Object"].default_value = src
    info.transform_space = "ORIGINAL"
    iop = N.new("GeometryNodeInstanceOnPoints")
    ra = N.new("GeometryNodeInputNamedAttribute")
    ra.data_type = "FLOAT_VECTOR"
    ra.inputs["Name"].default_value = "rot"
    sa = N.new("GeometryNodeInputNamedAttribute")
    sa.data_type = "FLOAT"
    sa.inputs["Name"].default_value = "scl"
    real = N.new("GeometryNodeRealizeInstances")
    L = ng.links
    L.new(gi.outputs["Geometry"], m2p.inputs["Mesh"])
    L.new(m2p.outputs["Points"], iop.inputs["Points"])
    L.new(info.outputs["Geometry"], iop.inputs["Instance"])
    L.new(ra.outputs["Attribute"], iop.inputs["Rotation"])
    L.new(sa.outputs["Attribute"], iop.inputs["Scale"])
    L.new(iop.outputs["Instances"], go.inputs["Geometry"])
    mod = o.modifiers.new("scatter", "NODES")
    mod.node_group = ng
    src.hide_render = True
    src.hide_viewport = True
    return o


def blade(name, material, h=0.5):
    V = [(-0.03, 0, 0), (0.03, 0, 0), (0.015, 0.02, h * 0.6), (-0.015, 0.02, h * 0.6), (0, 0.06, h)]
    return mesh_obj(name, V, [(0, 1, 2, 3), (3, 2, 4)], material)


def flower_head(name, material, r=0.12):
    V, F = [(0, 0, 0.32)], []
    for k in range(10):
        a = 2 * math.pi * k / 10
        rr = r * (1.0 if k % 2 == 0 else 0.6)
        V.append((rr * math.cos(a), rr * math.sin(a), 0.32 + 0.03 * (k % 2)))
    for k in range(10):
        F.append((0, 1 + k, 1 + (k + 1) % 10))
    V += [(0, 0, 0), (0.01, 0, 0.3), (-0.01, 0, 0.3)]
    F.append((11, 12, 13))
    return mesh_obj(name, V, F, material, smooth=False)


def meadow(center, radius, n_grass, n_flowers, seed=1, bloom=1.0, coll=None, avoid=None):
    r = np.random.default_rng(seed)
    a = r.uniform(0, 2 * math.pi, n_grass)
    d = radius * np.sqrt(r.random(n_grass))
    x, y = center[0] + d * np.cos(a), center[1] + d * np.sin(a)
    if avoid is not None:
        keep = (x - avoid[0]) ** 2 + (y - avoid[1]) ** 2 > avoid[2] ** 2
        x, y = x[keep], y[keep]
    P = np.stack([x, y, ground_h(x, y)], 1)
    rot = np.stack([r.normal(0, 0.15, len(x)), r.normal(0, 0.15, len(x)), r.uniform(0, 6.28, len(x))], 1)
    g = blade("blade", M["grass"])
    out = [scatter("grass", g, P, rot, r.uniform(0.6, 1.4, len(x)), coll)]
    if n_flowers and bloom > 0:
        nf = int(n_flowers * bloom)
        a = r.uniform(0, 2 * math.pi, nf)
        d = radius * np.sqrt(r.random(nf))
        x, y = center[0] + d * np.cos(a), center[1] + d * np.sin(a)
        if avoid is not None:
            keep = (x - avoid[0]) ** 2 + (y - avoid[1]) ** 2 > avoid[2] ** 2
            x, y = x[keep], y[keep]
        P = np.stack([x, y, ground_h(x, y)], 1)
        k = r.integers(0, 4, len(x))
        for j, mname in enumerate(["bloom coral", "bloom rose", "bloom gold", "bloom cream"]):
            sel = k == j
            if sel.sum():
                fh = flower_head("flower " + mname, M[mname])
                rot = np.stack([r.normal(0, 0.2, sel.sum()), r.normal(0, 0.2, sel.sum()), r.uniform(0, 6.28, sel.sum())], 1)
                out.append(scatter("flowers " + mname, fh, P[sel], rot, r.uniform(0.7, 1.5, sel.sum()), coll))
    return out


def petals_air(center, box, n, seed=3, size=0.12, coll=None):
    r = np.random.default_rng(seed)
    P = np.asarray(center) + (r.random((n, 3)) - 0.5) * np.asarray(box)
    pv, pf = petal_mesh(n_u=6, n_v=5, length=1.0, width=0.7, ruffle=0.08, seed=99)
    src = mesh_obj("petal", pv, pf, M["petal"])
    rot = r.uniform(0, 6.28, (n, 3))
    return scatter("petals", src, P, rot, r.uniform(0.6, 1.3, n) * size, coll)


# ------------------------------------------------------------------------------------------- lit words
def word(text, color, loc, size, face_to, font=SERIF_IT, strength=14.0, coll=None, extrude=0.04):
    """A lit word in the scene: extruded letters with a warm core and a glow of their colour."""
    cu = bpy.data.curves.new("word", "FONT")
    cu.body = text
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.size = size
    cu.extrude = extrude * size
    cu.bevel_depth = 0.012 * size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.space_line = 1.05
    o = bpy.data.objects.new("word " + text[:12], cu)
    link(o, coll)
    m = bpy.data.materials.new("word " + color)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb(color)
    b.inputs["Emission Color"].default_value = hexrgb(color)
    b.inputs["Emission Strength"].default_value = strength
    b.inputs["Roughness"].default_value = 0.3
    o.data.materials.append(m)
    o.location = loc
    d = Vector(face_to) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    o.rotation_euler.rotate_axis("Y", math.pi)
    return o


# ------------------------------------------------------------------------------------------- earth
def earth(loc, radius, coll=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc, segments=128, ring_count=64)
    e = bpy.context.active_object
    e.data.shade_smooth()
    m = bpy.data.materials.new("earth")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.2
    nz.inputs["Detail"].default_value = 10
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.52
    ramp.color_ramp.elements[0].color = hexrgb("#2F7FC6")
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = hexrgb("#8CC46A")
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.45
    e.data.materials.append(m)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius * 1.03, location=loc, segments=96, ring_count=48)
    atm = bpy.context.active_object
    atm.data.shade_smooth()
    am = bpy.data.materials.new("atmosphere")
    am.use_nodes = True
    an = am.node_tree
    for n in list(an.nodes):
        if n.type == "BSDF_PRINCIPLED":
            an.nodes.remove(n)
    lw = an.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    em = an.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexrgb("#9FD2FF")
    em.inputs["Strength"].default_value = 0.8
    tr = an.nodes.new("ShaderNodeBsdfTransparent")
    mix = an.nodes.new("ShaderNodeMixShader")
    an.links.new(lw.outputs["Facing"], mix.inputs["Fac"])
    an.links.new(tr.outputs["BSDF"], mix.inputs[1])
    an.links.new(em.outputs["Emission"], mix.inputs[2])
    an.links.new(mix.outputs["Shader"], an.nodes["Material Output"].inputs["Surface"])
    atm.data.materials.append(am)
    return e


def petal_heart(center, radius, n=9000, seed=7, coll=None):
    """Petals and light gathered into a heart that holds the Earth (the emblem's idea)."""
    r = np.random.default_rng(seed)
    s = r.uniform(0, 2 * math.pi, n)
    x = 16 * np.sin(s) ** 3
    z = 13 * np.cos(s) - 5 * np.cos(2 * s) - 2 * np.cos(3 * s) - np.cos(4 * s)
    k = radius * 1.35 / 16.0
    jitter = r.normal(0, radius * 0.035, (n, 3))
    P = np.asarray(center) + np.stack([x * k, np.full(n, -radius * 0.2), z * k + radius * 0.25], 1) + jitter
    pv, pf = petal_mesh(n_u=6, n_v=5, length=1.0, width=0.7, ruffle=0.08, seed=98)
    src = mesh_obj("heart petal", pv, pf, M["petal glow"])
    return scatter("petal heart", src, P, r.uniform(0, 6.28, (n, 3)), r.uniform(0.5, 1.2, n) * radius * 0.02, coll)


# ------------------------------------------------------------------------------------------- world and camera
def world_sky(sun_el=48.0, sun_rot=200.0, strength=0.12, haze=0.0004):
    w = bpy.context.scene.world or bpy.data.worlds.new("world")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_WORLD":
            nt.nodes.remove(n)
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    try:
        sky.sun_elevation = math.radians(sun_el)
        sky.sun_rotation = math.radians(sun_rot)
        sky.air_density = 1.2
        sky.aerosol_density = 2.0
        sky.sun_disc = False
    except AttributeError:
        pass
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    warm = nt.nodes.new("ShaderNodeMix")          # the campaign's warm cream light over the sky
    warm.data_type = "RGBA"
    warm.blend_type = "MULTIPLY"
    warm.inputs["Factor"].default_value = 0.45
    warm.inputs[7].default_value = hexrgb("#FFE2C2")
    nt.links.new(sky.outputs["Color"], warm.inputs[6])
    nt.links.new(warm.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], nt.nodes["World Output"].inputs["Surface"])
    if haze > 0:                    # warm air in a bounded box (a world volume would swallow the sky)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -500, 120))
        box = bpy.context.active_object
        box.name = "air"
        box.scale = (2400, 2400, 300)
        vm = bpy.data.materials.new("air")
        vm.use_nodes = True
        vn = vm.node_tree
        for n in list(vn.nodes):
            if n.type == "BSDF_PRINCIPLED":
                vn.nodes.remove(n)
        vs = vn.nodes.new("ShaderNodeVolumePrincipled")
        vs.inputs["Density"].default_value = haze
        vs.inputs["Color"].default_value = hexrgb("#FFF1DC")
        vs.inputs["Anisotropy"].default_value = 0.5
        vn.links.new(vs.outputs["Volume"], vn.nodes["Material Output"].inputs["Volume"])
        box.data.materials.append(vm)
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 3.2
    sun.color = hexrgb("#FFE9C8")[:3]
    sun.angle = math.radians(1.5)
    so = bpy.data.objects.new("sun", sun)
    link(so)
    el, az = math.radians(sun_el), math.radians(sun_rot)
    to_sun = Vector((math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)))
    so.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    return so


def camera(loc, target, lens=35.0, focus=None, fstop=4.0):
    cd = bpy.data.cameras.new("camera")
    cd.lens = lens
    cd.clip_end = 20000.0
    c = bpy.data.objects.new("camera", cd)
    link(c)
    c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if focus is not None:
        cd.dof.use_dof = True
        cd.dof.focus_distance = focus
        cd.dof.aperture_fstop = fstop
    bpy.context.scene.camera = c
    return c


def trees(spots, seed=2, coll=None):
    """Round broadleaf trees: a trunk and a lumpy, leafy canopy (displaced sphere), in a few greens."""
    r = random.Random(seed)
    for k, (x, y) in enumerate(spots):
        z = float(ground_h(x, y))
        h = r.uniform(5.0, 9.0)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.35, depth=h * 0.6, location=(x, y, z + h * 0.3))
        bpy.context.active_object.data.materials.append(M["wood"])
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=h * 0.38, location=(x, y, z + h * 0.72))
        c = bpy.context.active_object
        c.scale = (1.0, 1.0, 0.85)
        tex = bpy.data.textures.new(f"leafy {k}", "CLOUDS")
        tex.noise_scale = 0.8
        dm = c.modifiers.new("lumps", "DISPLACE")
        dm.texture = tex
        dm.strength = h * 0.18
        c.data.shade_smooth()
        c.data.materials.append(M[r.choice(["canopy a", "canopy b", "canopy c"])])


# ------------------------------------------------------------------------------------------- shots
def materials():
    global M
    M = dict(
        plaster=noise_mat("plaster", "#EFE3CC", "#F8EEDC", scale=3.0, rough=0.85, bump=0.08),
        stone=noise_mat("stone", "#A89884", "#D2C3AA", scale=6.0, rough=0.9, bump=0.5),
        tiles=noise_mat("tiles", "#B9604A", "#D98C72", scale=12.0, rough=0.7, bump=0.4),
        wood=mat("wood", "#7A5236", rough=0.6),
        frame=mat("frame", "#F4EFE6", rough=0.5),
        **{"window warm": mat("window warm", "#FFD9A0", rough=0.1, emit="#FFC779", strength=6.0),
           "window dim": mat("window dim", "#55606A", rough=0.1)},
        carnation=mat("carnation", "#E8586A", rough=0.45, sss=0.35, sheen=0.4),
        leaf=mat("leaf", "#5E9E55", rough=0.5, sss=0.1),
        grass=mat("grass", "#6FB257", rough=0.6, sss=0.2),
        **{"canopy a": mat("canopy a", "#4F8F45", rough=0.7, sss=0.15), "canopy b": mat("canopy b", "#6CA94E", rough=0.7, sss=0.15),
           "canopy c": mat("canopy c", "#88B85A", rough=0.7, sss=0.15)},
        petal=mat("petal", "#F38FA6", rough=0.4, sss=0.4, emit="#F79AB2", strength=0.4),
        **{"petal glow": mat("petal glow", "#FFB8C6", rough=0.4, emit="#FF9FB8", strength=3.0),
           "bloom coral": mat("bloom coral", "#EE6F5E", rough=0.5, sss=0.2),
           "bloom rose": mat("bloom rose", "#F294B0", rough=0.5, sss=0.2),
           "bloom gold": mat("bloom gold", "#F6C64E", rough=0.5, sss=0.2),
           "bloom cream": mat("bloom cream", "#FFF3E0", rough=0.5, sss=0.2)})


def shot1():
    """The carnation in the cottage's window box, the valley beyond, the first word in the air."""
    terrain()
    river()
    world_sky(sun_el=34, sun_rot=150, haze=0.0005)
    z0 = float(ground_h(0, 0))
    cottage("home", (0, 0, z0), 0.0, window_box=True)
    carnation("carnation", (1.55, -2.35, z0 + 2.25), scale=0.42)
    for k, (x, y) in enumerate([(-62, 6), (-78, -14), (-96, 12), (-120, -26), (-140, 4), (-70, -40), (-170, -30)]):
        cottage(f"village {k}", (x, y, float(ground_h(x, y))), random.Random(k).uniform(-0.8, 0.8), warm=(k == 0))
    meadow((0, -10), 60, 220000, 26000, bloom=1.0, avoid=(0, 0, 4.2))
    trees([(x, y) for x, y in np.random.default_rng(12).uniform([-260, -420], [120, -30], (60, 2))])
    petals_air((1.0, -6.0, z0 + 4.0), (6.0, 10.0, 4.0), 60, size=0.09)
    cam = (5.6, -3.3, z0 + 2.85)
    word(EXPR["Greeting"][0], EXPR["Greeting"][1], (-24.0, -14.0, z0 + 7.0), 3.2, cam, strength=4.0)
    camera(cam, (-30.0, -8.0, z0 + 3.6), lens=30, focus=4.1, fstop=2.2)


def shot2():
    """High over the valley in bloom: villages warm, the river of petals, the peak word."""
    terrain()
    river()
    world_sky(sun_el=40, sun_rot=160, haze=0.00015)
    r = random.Random(4)
    for v in range(14):
        cx, cy = r.uniform(-200, 200), r.uniform(-500, -70)
        for h in range(r.randint(4, 8)):
            x, y = cx + r.gauss(0, 10), cy + r.gauss(0, 10)
            cottage(f"v{v} h{h}", (x, y, float(ground_h(x, y))), r.uniform(0, 6.28), scale=1.3)
    meadow((0, -110), 110, 420000, 200000, bloom=1.0, seed=5)
    trees([(x, y) for x, y in np.random.default_rng(13).uniform([-300, -600], [300, -40], (140, 2))])
    # the river of petals sweeping up the valley
    rr = np.random.default_rng(8)
    t = rr.random(9000)
    x = -120 + 240 * t + rr.normal(0, 10, 9000)
    y = -380 + 160 * np.sin(t * 3.0) + rr.normal(0, 14, 9000)
    z = ground_h(x, y) + 18 + 22 * np.sin(t * math.pi) + rr.normal(0, 4, 9000)
    pv, pf = petal_mesh(n_u=6, n_v=5, length=1.0, width=0.7, ruffle=0.08, seed=97)
    src = mesh_obj("petal river", pv, pf, M["petal glow"])
    scatter("petal river", src, np.stack([x, y, z], 1), rr.uniform(0, 6.28, (9000, 3)), rr.uniform(0.6, 1.3, 9000) * 0.5)
    g = lambda x, y: float(ground_h(x, y))  # noqa: E731
    cam = (0, -20, g(0, -20) + 36)
    word(EXPR["Concession"][0], EXPR["Concession"][1], (0, -110, g(0, -110) + 32), 10.0, cam, strength=4.0)
    word("Gracias", "#F2B25E", (-60, -190, g(-60, -190) + 24), 5.5, cam, font=SANS, strength=3.0)
    word("고마워요", "#EE8FA8", (70, -210, g(70, -210) + 26), 5.5, cam, font=KO, strength=3.0)
    word("ありがとう", "#5ABA5A", (15, -300, g(15, -300) + 32), 6.5, cam, font=JP, strength=3.0)
    camera(cam, (0, -190, g(0, -190) + 6), lens=30)


def shot3():
    """Above the clouds: the whole Earth in daylight, held by a heart of petals and light."""
    world_sky(sun_el=40, sun_rot=150, haze=0.0)
    # high above the clouds: a soft sky all round, warm cream below shading to clear blue above
    nt = bpy.context.scene.world.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.1
    ramp.color_ramp.elements[0].color = hexrgb("#FFE4C4")
    ramp.color_ramp.elements[1].position = 0.9
    ramp.color_ramp.elements[1].color = hexrgb("#6FAEE8")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.3
    mr.inputs["From Max"].default_value = 0.4
    bg = [n for n in nt.nodes if n.type == "BACKGROUND"][0]
    bg.inputs["Strength"].default_value = 1.3
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    c = (0, 0, 300)
    earth(c, 100.0)
    petal_heart((0, -60, 300), 100.0)
    camera((0, -720, 300), (0, 0, 312), lens=40)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", type=int, default=1)
    ap.add_argument("--out", default="work/s09_3d")
    ap.add_argument("--res", default="960x540")
    ap.add_argument("--samples", type=int, default=32)
    a = ap.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials()
    {1: shot1, 2: shot2, 3: shot3}[a.shot]()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = a.samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.volume_bounces = 1
    w, h = (int(v) for v in a.res.split("x"))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast" if "AgX - Medium High Contrast" in [
        i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items] else "None"
    sc.view_settings.exposure = 0.0
    os.makedirs(a.out, exist_ok=True)
    sc.render.filepath = os.path.join(os.path.abspath(a.out), f"still-{a.shot}.png")
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print("WROTE", sc.render.filepath)


M = {}
if __name__ == "__main__":
    main()
