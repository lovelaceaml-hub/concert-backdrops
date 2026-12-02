"""Song 5, God Bless You!: the 3D world in Blender (Anthony, 2026-12-02: real 3D, lit words in the scene;
nine different worlds, Song 5's is "above the clouds at sunrise").

"Blessings above the clouds": a sea of clouds at sunrise seen from the sky. Before dawn the clouds are violet and
still; one word of blessing ("How are you?") lights in the air and the first glowing petals fall. As the blessings
are given the sun rises behind the towering clouds and its rays sweep through them, petals of light fall like a
soft rain of blessing, and carnations open on the cloud tops. At the end the petals rise and gather into the
Earth, which becomes the globe the emblem's heart holds (the shared ending).

Run (Blender in the background):
    blender -b --factory-startup -P tools/s05_3d/scene.py -- --shot 1 --out work/s05_3d --res 1920x1080 --samples 64

Shots (the three design stills): 1 before sunrise, the first word; 2 the sun's rays through the clouds, the peak
word; 3 high above the clouds, the petals gathering into the Earth.
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "fonts")
SERIF_IT = os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf")
SANS = os.path.join(FONTS, "jost-latin-500-normal.ttf")
CJK = next((p for p in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
                        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc") if os.path.exists(p)), None)

EXPR = {"Greeting": ("“How are you?”", "#EA5A5E"),
        "Encouragement": ("“I’ll pray (or root) for you.\nEverything will go well.”", "#9E6AF6"),
        "Consideration": ("“Can I give you a hand\nwith anything?”", "#EE62A6"),
        "Compliment": ("“You’re amazing.\nYou’re doing great!”", "#364E96")}
GLOW = {"Compliment": "#8C9FEA"}          # the navy's light (its letters keep the navy itself)
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
M = {}


def hexrgb(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)


# ------------------------------------------------------------------------------------------- helpers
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


def box(name, size, loc, material, bevel=0.0, rot=(0, 0, 0)):
    """An axis box (size = full x, y, z) as plain mesh data (no operators, so it is fast)."""
    sx, sy, sz = (s / 2 for s in size)
    V = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
         (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = mesh_obj(name, V, F, material, smooth=False)
    o.location = loc
    o.rotation_euler = rot
    if bevel:
        m = o.modifiers.new("bevel", "BEVEL")
        m.width = bevel
        m.segments = 2
        m.limit_method = "ANGLE"
    return o


def lathe(name, profile, material, seg=64, loc=(0, 0, 0)):
    """A turned shape from a (radius, height) profile, bottom to top."""
    V, F = [], []
    n = len(profile)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for r, z in profile:
            V.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n - 1):
            F.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    o = mesh_obj(name, V, F, material)
    o.location = loc
    return o


def nodes_clear(m):
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type not in ("OUTPUT_MATERIAL",):
            nt.nodes.remove(n)
    return nt


# ------------------------------------------------------------------------------------------- materials
def mat(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0, sss=0.0, sheen=0.0, trans=0.0, coat=0.0,
        ior=1.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["IOR"].default_value = ior
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.5, 0.25, 0.15)
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = hexrgb(emit)
        b.inputs["Emission Strength"].default_value = strength
    return m


def textured(name, c1, c2, scale=6.0, rough=(0.6, 0.9), bump=0.25, kind="noise", c3=None, coords="Object"):
    """Two colours broken up by a texture with a matching bump: plaster, limestone, roof tiles, cobbles."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if kind == "cobble":
        vt = nt.nodes.new("ShaderNodeTexVoronoi")
        vt.feature = "DISTANCE_TO_EDGE"
        vt.inputs["Scale"].default_value = scale
        nt.links.new(tc.outputs[coords], vt.inputs["Vector"])
        edge = nt.nodes.new("ShaderNodeMapRange")
        edge.inputs["From Min"].default_value = 0.0
        edge.inputs["From Max"].default_value = 0.14
        nt.links.new(vt.outputs["Distance"], edge.inputs["Value"])
        cell = nt.nodes.new("ShaderNodeTexVoronoi")
        cell.inputs["Scale"].default_value = scale
        nt.links.new(tc.outputs[coords], cell.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = hexrgb(c1)
        ramp.color_ramp.elements[1].color = hexrgb(c2)
        nt.links.new(cell.outputs["Color"], ramp.inputs["Fac"])
        gap = nt.nodes.new("ShaderNodeMix")
        gap.data_type = "RGBA"
        gap.inputs[7].default_value = ramp.color_ramp.elements[0].color
        nt.links.new(edge.outputs["Result"], gap.inputs["Factor"])
        gap.inputs[6].default_value = hexrgb(c3 or "#2A2420")
        nt.links.new(ramp.outputs["Color"], gap.inputs[7])
        nt.links.new(gap.outputs[2], b.inputs["Base Color"])
        rr = nt.nodes.new("ShaderNodeMapRange")              # wet, glossy gaps; satin stones
        rr.inputs["To Min"].default_value = rough[0]
        rr.inputs["To Max"].default_value = rough[1]
        nt.links.new(edge.outputs["Result"], rr.inputs["Value"])
        nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
        bm = nt.nodes.new("ShaderNodeBump")
        bm.inputs["Strength"].default_value = bump
        nt.links.new(edge.outputs["Result"], bm.inputs["Height"])
        nt.links.new(bm.outputs["Normal"], b.inputs["Normal"])
        return m
    if kind == "tiles":
        tx = nt.nodes.new("ShaderNodeTexWave")
        tx.wave_type = "BANDS"
        tx.bands_direction = "Z"
        tx.inputs["Scale"].default_value = scale
        tx.inputs["Distortion"].default_value = 0.6
    else:
        tx = nt.nodes.new("ShaderNodeTexNoise")
        tx.inputs["Scale"].default_value = scale
        tx.inputs["Detail"].default_value = 9.0
        tx.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs[coords], tx.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = hexrgb(c1)
    ramp.color_ramp.elements[1].color = hexrgb(c2)
    nt.links.new(tx.outputs["Fac"] if "Fac" in tx.outputs else tx.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value = rough[0]
    rr.inputs["To Max"].default_value = rough[1]
    nt.links.new(tx.outputs[0], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = bump
    nt.links.new(tx.outputs[0], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], b.inputs["Normal"])
    return m


def water_mat():
    m = bpy.data.materials.new("water")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb("#BFE4E8")
    b.inputs["Roughness"].default_value = 0.03
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.33
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "RINGS"
    wv.inputs["Scale"].default_value = 3.0
    wv.inputs["Distortion"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.12
    nt.links.new(wv.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], b.inputs["Normal"])
    # the blessing's glow in the water (strength set per shot)
    b.inputs["Emission Color"].default_value = hexrgb("#FFD7A0")
    b.inputs["Emission Strength"].default_value = 0.0
    return m


def stripes_mat(name, c1, c2, scale=9.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.8
    b.inputs["Sheen Weight"].default_value = 0.4
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.bands_direction = "X"
    wv.inputs["Scale"].default_value = scale
    wv.wave_profile = "SAW"
    nt.links.new(tc.outputs["UV"], wv.inputs["Vector"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.5
    nt.links.new(wv.outputs["Fac"], gt.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs[6].default_value = hexrgb(c1)
    mx.inputs[7].default_value = hexrgb(c2)
    nt.links.new(gt.outputs[0], mx.inputs["Factor"])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return m


def materials():
    M["cobble"] = textured("cobbles", "#8E7F78", "#B9A89A", scale=2.4, rough=(0.08, 0.55), bump=0.6, kind="cobble",
                           c3="#3A3230", coords="Object")
    M["stone"] = textured("limestone", "#D8C8B0", "#EFE3CE", scale=4.0, rough=(0.55, 0.85), bump=0.2)
    M["stone_dark"] = textured("stone base", "#9A8A7C", "#C2B2A0", scale=5.0, rough=(0.6, 0.9), bump=0.3)
    M["roof"] = textured("roof tiles", "#A4503C", "#D0745A", scale=14.0, rough=(0.6, 0.85), bump=0.5, kind="tiles")
    for i, (c1, c2) in enumerate([("#E9C9A8", "#F4DCC0"), ("#E7B9A4", "#F2CDB8"), ("#EAD6B4", "#F6E6CC"),
                                  ("#D9C2B8", "#EAD6CC"), ("#F0D3A8", "#F8E2C0"), ("#E2C4B0", "#F0D8C6")]):
        M[f"plaster{i}"] = textured(f"plaster {i}", c1, c2, scale=2.5, rough=(0.7, 0.95), bump=0.15)
    M["frame"] = mat("window frame", "#F4EEE6", rough=0.5)
    M["shutter"] = [mat(f"shutter {c}", c, rough=0.6) for c in ("#5E8C7A", "#6F8FB0", "#B0705E", "#8A7AA8")]
    M["glass"] = mat("window glass", "#2A2A36", rough=0.08, emit="#FFC27A", strength=0.0, coat=1.0)
    M["door"] = mat("door", "#6A4632", rough=0.55)
    M["iron"] = mat("iron", "#2E2A2C", rough=0.45, metal=0.9)
    M["lamp"] = mat("lamp glass", "#FFF2D8", rough=0.2, emit="#FFC88A", strength=12.0)
    M["water"] = water_mat()
    M["carnation"] = mat("carnation red", "#D8364A", rough=0.55, sss=0.25, sheen=0.5)
    M["carnation_pink"] = mat("carnation pink", "#F08AA8", rough=0.55, sss=0.25, sheen=0.5)
    M["carnation_white"] = mat("carnation white", "#FBF1EC", rough=0.55, sss=0.25, sheen=0.5)
    M["leaf"] = mat("leaf", "#4F8A5A", rough=0.55, sss=0.1)
    M["blossom"] = mat("blossom", "#F6B8CA", rough=0.6, sss=0.35, sheen=0.3)
    M["wood"] = mat("bark", "#5A4034", rough=0.85)
    M["soil"] = mat("soil", "#3E3028", rough=0.95)
    M["petal_glow"] = mat("petal glow", "#F7A0B8", rough=0.5, sss=0.3, emit="#FF8FAE", strength=2.6)
    M["cloud"] = cloud_mat()
    M["cloud_halo"] = cloud_halo_mat()
    M["petal_coral"] = mat("petal coral", "#FFB49A", rough=0.5, sss=0.3, emit="#FF9A7A", strength=2.6)
    M["awning"] = [stripes_mat(f"awning {c}", c, "#FFF4E6") for c in ("#D84A50", "#4E9A62", "#E0A040", "#4E86C8")]


# ------------------------------------------------------------------------------------------- carnations
def petal_mesh(n_u=12, n_v=8, length=1.0, width=0.75, ruffle=0.10, seed=0):
    """One carnation petal: a fan, cupped, with a frilled, toothed outer edge."""
    r = np.random.default_rng(seed)
    V, F = [], []
    for i in range(n_u):
        u = i / (n_u - 1)
        for j in range(n_v):
            v = (j / (n_v - 1) - 0.5)
            ang = v * width * (0.3 + 0.9 * u)
            rad = length * u * (1 + ruffle * 0.6 * u * math.sin(23 * v + seed))
            V.append((rad * math.sin(ang), rad * math.cos(ang),
                      0.25 * u * u + ruffle * u ** 2 * math.sin(31 * v + 3 * seed) + 0.03 * r.normal()))
    for i in range(n_u - 1):
        for j in range(n_v - 1):
            a = i * n_v + j
            F.append((a, a + 1, a + n_v + 1, a + n_v))
    return V, F


def carnation_head(name, material, open_k=1.0):
    """A carnation bloom (about 1 m across at scale 1, scaled down where used): layered frilled petals."""
    V, F = [], []
    k = 0
    for layer, (count, tilt, ln) in enumerate([(7, 70, 1.0), (9, 52, 0.9), (9, 36, 0.78), (8, 20, 0.62),
                                               (6, 8, 0.45)]):
        for p in range(count):
            pv, pf = petal_mesh(length=ln * (0.4 + 0.6 * open_k), seed=k)
            yaw = 2 * math.pi * (p + 0.5 * layer) / count
            t = 90 - (90 - tilt) * open_k
            R = Euler((math.radians(90 - t), 0, yaw)).to_matrix()
            base = len(V)
            for v in pv:
                V.append(tuple(R @ Vector(v) + Vector((0, 0, 0.05 * layer))))
            F.extend([tuple(i + base for i in f) for f in pf])
            k += 1
    o = mesh_obj(name, V, F, material)
    s = o.modifiers.new("thick", "SOLIDIFY")
    s.thickness = 0.015
    return o


# ------------------------------------------------------------------------------------------- scatter
def scatter(name, src, points, rots, scales, group=None):
    """Instances of `src` at the points (geometry nodes: Instance on Points), kept as instances (fast). The node
    group has a "grow" input that scales every instance (the film opens flowers and blossoms with it); `group`
    names the set the film animates together."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in points], [], [])
    me.attributes.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(rots, np.float32).ravel())
    me.attributes.new("scl", "FLOAT", "POINT").data.foreach_set("value", np.asarray(scales, np.float32).ravel())
    o = bpy.data.objects.new(name, me)
    link(o)
    ng = bpy.data.node_groups.new(name + " nodes", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes
    grow = N.new("ShaderNodeValue")
    grow.name = "grow"
    grow.outputs[0].default_value = 1.0
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    m2p = N.new("GeometryNodeMeshToPoints")
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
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
    L = ng.links
    L.new(gi.outputs["Geometry"], m2p.inputs["Mesh"])
    L.new(m2p.outputs["Points"], iop.inputs["Points"])
    L.new(info.outputs["Geometry"], iop.inputs["Instance"])
    L.new(ra.outputs["Attribute"], iop.inputs["Rotation"])
    L.new(sa.outputs["Attribute"], mul.inputs[0])
    L.new(grow.outputs[0], mul.inputs[1])
    L.new(mul.outputs[0], iop.inputs["Scale"])
    L.new(iop.outputs["Instances"], go.inputs["Geometry"])
    mod = o.modifiers.new("scatter", "NODES")
    mod.node_group = ng
    if group:
        M.setdefault("_grow", {}).setdefault(group, []).append(grow)
    src.hide_render = True
    src.hide_viewport = True
    return o


_SRC = {}


def carnation_src(kind):
    if kind not in _SRC:
        _SRC[kind] = carnation_head(f"carnation {kind}", M[kind])
    return _SRC[kind]


def carnation_patch(name, center, radius, n, seed, height=0.0, size=0.11, shape="disc", group=None):
    """A bed of carnations (red, pink and white, the campaign's flower) with leaves, as instances."""
    r = np.random.default_rng(seed)
    kinds = ["carnation", "carnation_pink", "carnation_white"]
    for ki, kind in enumerate(kinds):
        m = n // 3
        if shape == "disc":
            a = r.uniform(0, 2 * math.pi, m)
            d = radius * np.sqrt(r.uniform(0, 1, m))
            P = np.stack([center[0] + d * np.cos(a), center[1] + d * np.sin(a),
                          np.full(m, center[2] + height) + r.uniform(0, 0.12, m)], 1)
        else:                       # a line box (window box): radius = (half length, half depth)
            P = np.stack([center[0] + r.uniform(-radius[0], radius[0], m),
                          center[1] + r.uniform(-radius[1], radius[1], m),
                          np.full(m, center[2] + height) + r.uniform(0, 0.08, m)], 1)
        rot = np.stack([r.uniform(-0.5, 0.5, m), r.uniform(-0.5, 0.5, m), r.uniform(0, 6.3, m)], 1)
        scatter(f"{name} {kind}", carnation_src(kind), P, rot, r.uniform(0.75, 1.2, m) * size, group=group)
    # leaves
    if "leafsrc" not in _SRC:
        lv = [(0, 0, 0), (0.08, 0.02, 0.35), (0.0, 0.0, 0.9), (-0.08, -0.02, 0.35)]
        _SRC["leafsrc"] = mesh_obj("leaf src", lv, [(0, 1, 2, 3)], M["leaf"])
    m = n * 2
    if shape == "disc":
        a = r.uniform(0, 2 * math.pi, m)
        d = radius * np.sqrt(r.uniform(0, 1, m))
        P = np.stack([center[0] + d * np.cos(a), center[1] + d * np.sin(a), np.full(m, center[2] + height - 0.25)], 1)
    else:
        P = np.stack([center[0] + r.uniform(-radius[0], radius[0], m), center[1] + r.uniform(-radius[1], radius[1], m),
                      np.full(m, center[2] + height - 0.2)], 1)
    rot = np.stack([r.uniform(-0.6, 0.6, m), r.uniform(-0.6, 0.6, m), r.uniform(0, 6.3, m)], 1)
    scatter(f"{name} leaves", _SRC["leafsrc"], P, rot, r.uniform(0.25, 0.45, m))


def petals_air(center, size_box, n, seed=3, glow=False):
    r = np.random.default_rng(seed)
    P = np.asarray(center) + r.uniform(-1, 1, (n, 3)) * np.asarray(size_box)
    pv, pf = petal_mesh(n_u=6, n_v=5, length=1.0, width=0.7, ruffle=0.08, seed=98)
    src = mesh_obj(f"air petal {seed}", pv, pf, M["petal_glow"] if glow else M["carnation_pink"])
    return scatter(f"air petals {seed}", src, P, r.uniform(0, 6.28, (n, 3)), r.uniform(0.05, 0.1, n))


# ------------------------------------------------------------------------------------------- words
def word(text, color, loc, size, face_to, font=SERIF_IT, strength=3.0, glow=None, extrude=0.03, light=True):
    """A lit word in the scene: bevelled, extruded letters, their own colour, with a soft light into the mist."""
    cu = bpy.data.curves.new("word", "FONT")
    cu.body = text
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.size = size
    cu.extrude = extrude * size
    cu.bevel_depth = 0.01 * size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.space_line = 1.0
    o = bpy.data.objects.new("word " + text[:12], cu)
    link(o)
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
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    if light:
        L = bpy.data.lights.new("word light", "POINT")
        L.energy = 120 * size
        L.color = hexrgb(glow or color)[:3]
        L.shadow_soft_size = size * 2
        lo = bpy.data.objects.new("word light", L)
        link(lo)
        lo.parent = o
        lo.location = (0, 0, 0.6)
        o["light"] = lo.name
    return o


def label(text, color, loc, size, face_to, strength=5.0):
    return word("  ".join(text.upper()), color, loc, size, face_to, font=SANS, strength=strength, light=False)


# ------------------------------------------------------------------------------------------- world, mist, camera
def world_sky(sun_el=10.0, sun_az=80.0, strength=0.25, warm=0.4, sun_energy=4.0):
    w = bpy.context.scene.world or bpy.data.worlds.new("world")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_WORLD":
            nt.nodes.remove(n)
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    for k, v in (("sun_elevation", math.radians(max(sun_el, -4))), ("sun_rotation", math.radians(sun_az)),
                 ("air_density", 1.0), ("aerosol_density", 2.5), ("sun_disc", True), ("sun_size", math.radians(1.2))):
        try:
            setattr(sky, k, v)
        except (AttributeError, TypeError):
            pass
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = warm
    mix.inputs[7].default_value = hexrgb("#FFDCC0")
    nt.links.new(sky.outputs["Color"], mix.inputs[6])
    nt.links.new(mix.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], nt.nodes["World Output"].inputs["Surface"])
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = sun_energy
    sun.color = hexrgb("#FFD6A8")[:3]
    sun.angle = math.radians(1.2)
    so = bpy.data.objects.new("sun", sun)
    link(so)
    el, az = math.radians(sun_el), math.radians(sun_az)
    # sun_rotation 0 is +y in Blender's sky; turn the light the same way
    to_sun = Vector((math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)))
    so.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    return so, sky


def mist(density=0.012, color="#FFF1E4", height=9.0, aniso=0.55):
    """Morning mist over the square (a bounded volume, so the sky stays clear): it catches the sun's rays."""
    o = box("mist", (90, 90, height), (0, 0, height / 2), None)
    m = bpy.data.materials.new("mist")
    m.use_nodes = True
    nt = nodes_clear(m)
    vs = nt.nodes.new("ShaderNodeVolumePrincipled")
    vs.inputs["Density"].default_value = density
    vs.inputs["Color"].default_value = hexrgb(color)
    vs.inputs["Anisotropy"].default_value = aniso
    # thinner higher up
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = density * 1.6
    mr.inputs["To Max"].default_value = density * 0.2
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], vs.inputs["Density"])
    nt.links.new(vs.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
    o.data.materials.append(m)
    return o


def camera(loc, target, lens=35.0, focus=None, fstop=4.0):
    cd = bpy.data.cameras.new("camera")
    cd.lens = lens
    cd.clip_end = 40000.0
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


def earth(loc, radius):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc, segments=96, ring_count=48)
    e = bpy.context.active_object
    e.data.shade_smooth()
    e.rotation_euler = (math.radians(-18), 0, math.radians(200))
    m = bpy.data.materials.new("earth")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")          # the land from Natural Earth (public domain), as the emblem
    tex.image = bpy.data.images.load(os.path.join(ROOT, "assets", "p3d", "brand", "land_2048.png"))
    tex.image.colorspace_settings.name = "Non-Color"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = hexrgb("#3E8EDB")
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = hexrgb("#5ABA5A")
    nt.links.new(tex.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.5
    b.inputs["Coat Weight"].default_value = 0.4
    b.inputs["Emission Color"].default_value = hexrgb("#FFE6B8")
    b.inputs["Emission Strength"].default_value = 0.08
    e.data.materials.append(m)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius * 1.04, location=loc, segments=64, ring_count=32)
    atm = bpy.context.active_object
    atm.data.shade_smooth()
    am = bpy.data.materials.new("atmosphere")
    am.use_nodes = True
    an = nodes_clear(am)
    lw = an.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    em = an.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexrgb("#FFE2B0")
    em.inputs["Strength"].default_value = 0.9
    tr = an.nodes.new("ShaderNodeBsdfTransparent")
    mix = an.nodes.new("ShaderNodeMixShader")
    an.links.new(lw.outputs["Facing"], mix.inputs["Fac"])
    an.links.new(tr.outputs["BSDF"], mix.inputs[1])
    an.links.new(em.outputs["Emission"], mix.inputs[2])
    an.links.new(mix.outputs["Shader"], an.nodes["Material Output"].inputs["Surface"])
    atm.data.materials.append(am)
    return e


def nine_lights(center, radius):
    for i, c in enumerate(NINE):
        a = 2 * math.pi * i / 9 + 0.4
        p = (center[0] + radius * math.cos(a), center[1] + radius * 0.35 * math.sin(a),
             center[2] + radius * 0.3 * math.sin(a + 0.8))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=radius * 0.06, location=p, segments=24, ring_count=12)
        s = bpy.context.active_object
        s.data.materials.append(mat(f"light {c}", c, emit=c, strength=12.0))
        L = bpy.data.lights.new(f"nine {i}", "POINT")
        L.energy = 400.0
        L.color = hexrgb(c)[:3]
        lo = bpy.data.objects.new(f"nine {i}", L)
        lo.location = p
        link(lo)


# ------------------------------------------------------------------------------------------- the clouds
def cloud_mat(name="cloud", warm="#FFF6EE", shade="#B8B4D2"):
    """Cloud surface, built for speed (no volumes): soft white diffuse with light passing through thin edges,
    cool lavender in the hollows, and a warm silver lining where the edges face away (its colour and strength
    follow the sunrise: M["cloud_rim"]). Fine billows come from a soft bump."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = nodes_clear(m)
    out = nt.nodes["Material Output"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.06
    nz.inputs["Detail"].default_value = 10.0
    nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = hexrgb(shade)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = hexrgb(warm)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.3
    bm.inputs["Distance"].default_value = 3.0
    nt.links.new(nz.outputs["Fac"], bm.inputs["Height"])
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dif.inputs["Roughness"].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], dif.inputs["Color"])
    nt.links.new(bm.outputs["Normal"], dif.inputs["Normal"])
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = hexrgb("#FFE8D6")
    nt.links.new(bm.outputs["Normal"], tr.inputs["Normal"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.35
    nt.links.new(dif.outputs["BSDF"], mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.25
    nt.links.new(bm.outputs["Normal"], lw.inputs["Normal"])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.5
    nt.links.new(lw.outputs["Fresnel"], pw.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexrgb("#FFC9A0")
    em.inputs["Strength"].default_value = 1.0
    M["cloud_rim"] = em
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 0.8
    nt.links.new(pw.outputs[0], mul.inputs[0])
    add = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul.outputs[0], add.inputs["Fac"])
    nt.links.new(mix.outputs["Shader"], add.inputs[1])
    nt.links.new(em.outputs["Emission"], add.inputs[2])
    nt.links.new(add.outputs["Shader"], out.inputs["Surface"])
    return m


def displace(o, kind, scale, strength, mid=0.5, seed=0, coords="GLOBAL"):
    tex = bpy.data.textures.new(f"{o.name} {kind} {scale}", kind)
    if kind == "CLOUDS":
        tex.noise_scale = scale
        tex.noise_depth = 4
        tex.noise_basis = "ORIGINAL_PERLIN"
    elif kind == "VORONOI":
        tex.noise_scale = scale
        tex.distance_metric = "DISTANCE"
        tex.weight_1 = -1.0                         # inverted cells: round, puffy domes
        tex.noise_intensity = 1.0
    d = o.modifiers.new(f"disp {kind} {scale}", "DISPLACE")
    d.texture = tex
    d.strength = strength
    d.mid_level = mid
    d.texture_coords = coords
    d.direction = "Z" if o.get("sea") else "NORMAL"
    return d


def cloud_sea(size=4000.0, n=420, z=0.0, seed=1):
    """The sea of clouds below the camera: billows on billows, a few broad troughs where the light falls in."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=size, location=(0, 0, z))
    o = bpy.context.active_object
    o.name = "cloud sea"
    o["sea"] = 1
    o.data.shade_smooth()
    displace(o, "CLOUDS", 260.0, 90.0)
    displace(o, "VORONOI", 55.0, 38.0, mid=0.0)
    displace(o, "CLOUDS", 22.0, 9.0)
    sub = o.modifiers.new("smooth", "SUBSURF")
    sub.levels = sub.render_levels = 1
    o.data.materials.append(M["cloud"])
    return o


def cloud_tower(name, loc, r, h, seed):
    """A tall cumulus bank rising out of the sea (its gaps break the low sun into rays)."""
    rng = np.random.default_rng(seed)
    parts = []
    k = 0
    for j in range(40):
        # puffs spread wide at the base, fewer and smaller towards an uneven, leaning top
        u = rng.random() ** 1.6
        rr = r * (1.0 - 0.6 * u)
        a = rng.uniform(0, 2 * math.pi)
        d = r * rng.uniform(0.1, 1.1) * (1.0 - 0.5 * u)
        c = (loc[0] + d * math.cos(a) + 0.25 * h * u, loc[1] + d * math.sin(a) * 0.7, loc[2] + h * u)
        if True:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=rr * rng.uniform(0.22, 0.45), location=c)
            q = bpy.context.active_object
            q.name = f"{name} {k}"
            q.scale = (rng.uniform(1.0, 1.5), 1.0, rng.uniform(0.65, 0.9))
            q.data.shade_smooth()
            displace(q, "VORONOI", rr * 0.3, rr * 0.12, mid=0.0, coords="GLOBAL")
            displace(q, "CLOUDS", rr * 0.12, rr * 0.05)
            q.data.materials.append(M["cloud"])
            parts.append(q)

            k += 1
    return parts


def cloud_halo_mat(density=0.006):
    m = bpy.data.materials.new("cloud halo")
    m.use_nodes = True
    nt = nodes_clear(m)
    vs = nt.nodes.new("ShaderNodeVolumePrincipled")
    vs.inputs["Color"].default_value = hexrgb("#FFF6EE")
    vs.inputs["Anisotropy"].default_value = 0.6
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.03
    nz.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.42
    mr.inputs["From Max"].default_value = 0.7
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = density
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], vs.inputs["Density"])
    nt.links.new(vs.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
    return m


def sea_fog(z0=-70.0, z1=70.0, density=0.004):
    """A soft layer of cloud over the sea's surface, so its tops dissolve into mist instead of ending hard."""
    o = box("sea fog", (4200, 4200, z1 - z0), (0, 0, (z0 + z1) / 2), None)
    m = bpy.data.materials.new("sea fog")
    m.use_nodes = True
    nt = nodes_clear(m)
    vs = nt.nodes.new("ShaderNodeVolumePrincipled")
    vs.inputs["Color"].default_value = hexrgb("#FFF4EC")
    vs.inputs["Anisotropy"].default_value = 0.5
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.012
    nz.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    fall = nt.nodes.new("ShaderNodeMapRange")           # thick low down, thinning upward
    fall.inputs["From Min"].default_value = 0.0
    fall.inputs["From Max"].default_value = 1.0
    fall.inputs["To Min"].default_value = density
    fall.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], fall.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(fall.outputs["Result"], mul.inputs[0])
    nt.links.new(nz.outputs["Fac"], mul.inputs[1])
    nt.links.new(mul.outputs[0], vs.inputs["Density"])
    nt.links.new(vs.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
    o.data.materials.append(m)
    M["sea_fog"] = vs
    return o


def ray_mat():
    m = bpy.data.materials.new("sun ray")
    m.use_nodes = True
    nt = nodes_clear(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    across = nt.nodes.new("ShaderNodeMath")          # soft across the shaft (a bell over U)
    across.operation = "SINE"
    mulpi = nt.nodes.new("ShaderNodeMath")
    mulpi.operation = "MULTIPLY"
    mulpi.inputs[1].default_value = math.pi
    nt.links.new(sep.outputs["X"], mulpi.inputs[0])
    nt.links.new(mulpi.outputs[0], across.inputs[0])
    sq = nt.nodes.new("ShaderNodeMath")
    sq.operation = "POWER"
    sq.inputs[1].default_value = 3.0
    nt.links.new(across.outputs[0], sq.inputs[0])
    along = nt.nodes.new("ShaderNodeMapRange")       # fades out along its length
    along.inputs["From Min"].default_value = 0.0
    along.inputs["From Max"].default_value = 1.0
    along.inputs["To Min"].default_value = 1.0
    along.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Y"], along.inputs["Value"])
    a2 = nt.nodes.new("ShaderNodeMath")
    a2.operation = "MULTIPLY"
    nt.links.new(sq.outputs[0], a2.inputs[0])
    nt.links.new(along.outputs["Result"], a2.inputs[1])
    k = nt.nodes.new("ShaderNodeMath")
    k.operation = "MULTIPLY"
    k.inputs[1].default_value = 1.0
    M["ray_k"] = k
    nt.links.new(a2.outputs[0], k.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexrgb("#FFE2B8")
    em.inputs["Strength"].default_value = 12.0
    M["ray_em"] = em
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add.inputs[0])
    sc = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(k.outputs[0], sc.inputs["Fac"])
    blk = nt.nodes.new("ShaderNodeEmission")
    blk.inputs["Strength"].default_value = 0.0
    nt.links.new(blk.outputs["Emission"], sc.inputs[1])
    nt.links.new(em.outputs["Emission"], sc.inputs[2])
    nt.links.new(sc.outputs["Shader"], add.inputs[1])
    nt.links.new(add.outputs["Shader"], nt.nodes["Material Output"].inputs["Surface"])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    return m


def sun_rays(sun_el, sun_az, n=18, length=2600.0, seed=3):
    """Soft shafts of sunlight fanning out from the sun across the sky and down through the clouds (classic
    crepuscular rays): long thin wedges in a sheet facing the camera, hung at the sun's place in front of the
    horizon towers. The film tilts and turns the fan so the rays sweep through the clouds."""
    rng = np.random.default_rng(seed)
    hub = bpy.data.objects.new("ray hub", None)
    link(hub)
    el, az = math.radians(max(sun_el, -1.0)), math.radians(sun_az)
    d = 4200.0
    hub.location = (d * math.cos(el) * math.sin(az), d * math.cos(el) * math.cos(az), 320 + d * math.sin(el))
    m = ray_mat()
    for i in range(n):
        w = rng.uniform(25, 70)
        spread = rng.uniform(5.0, 9.0)
        L = length * rng.uniform(0.6, 1.1)
        V = [(-w / 2, 0, 0), (w / 2, 0, 0), (w * spread, 0, -L), (-w * spread, 0, -L)]
        o = mesh_obj(f"ray {i}", V, [(0, 1, 2, 3)], m, smooth=False)
        uv = o.data.uv_layers.new()
        for li, lp in enumerate(o.data.loops):
            uv.data[li].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][lp.vertex_index]
        o.parent = hub
        o.rotation_euler = (0, math.radians(rng.uniform(-115, 115)), 0)   # the fan, round the sun
        o.visible_shadow = False
        o.visible_diffuse = False
        o.visible_glossy = False
        o.visible_transmission = False
    hub.rotation_euler = (0, 0, az + math.pi)
    M["ray_hub"] = hub
    # the sun's golden glow: a soft radial light around the sun, facing the camera
    gm = bpy.data.materials.new("sun glow")
    gm.use_nodes = True
    nt = nodes_clear(gm)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    gr = nt.nodes.new("ShaderNodeTexGradient")
    gr.gradient_type = "QUADRATIC_SPHERE"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], gr.inputs["Vector"])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.2
    nt.links.new(gr.outputs["Fac"], pw.inputs[0])
    gk = nt.nodes.new("ShaderNodeMath")
    gk.operation = "MULTIPLY"
    gk.inputs[1].default_value = 1.0
    M["glow_k"] = gk
    nt.links.new(pw.outputs[0], gk.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexrgb("#FFB870")
    em.inputs["Strength"].default_value = 6.0
    M["glow_em"] = em
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    add = nt.nodes.new("ShaderNodeAddShader")
    mx = nt.nodes.new("ShaderNodeMixShader")
    blk = nt.nodes.new("ShaderNodeEmission")
    blk.inputs["Strength"].default_value = 0.0
    nt.links.new(gk.outputs[0], mx.inputs["Fac"])
    nt.links.new(blk.outputs["Emission"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(tr.outputs["BSDF"], add.inputs[0])
    nt.links.new(mx.outputs["Shader"], add.inputs[1])
    nt.links.new(add.outputs["Shader"], nt.nodes["Material Output"].inputs["Surface"])
    R_ = 1.0
    V = [(-R_, 0, -R_), (R_, 0, -R_), (R_, 0, R_), (-R_, 0, R_)]
    g = mesh_obj("sun glow", V, [(0, 1, 2, 3)], gm, smooth=False)
    g.parent = hub
    g.scale = (900.0, 900.0, 900.0)
    g.visible_shadow = g.visible_diffuse = g.visible_glossy = g.visible_transmission = False
    M["sun_glow"] = g
    return hub


def shafts(density=0.00035):
    """Thin sunlit air over the cloud tops: the low sun shining between the clouds (which cast shadows) makes
    real volumetric light shafts in it."""
    o = box("shaft air", (9000, 12000, 700), (0, 3000, 360), None)
    o.visible_shadow = False
    m = bpy.data.materials.new("shaft air")
    m.use_nodes = True
    nt = nodes_clear(m)
    vs = nt.nodes.new("ShaderNodeVolumePrincipled")
    vs.inputs["Density"].default_value = density
    vs.inputs["Color"].default_value = hexrgb("#FFF0E0")
    vs.inputs["Anisotropy"].default_value = 0.85
    nt.links.new(vs.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
    o.data.materials.append(m)
    M["shaft_vol"] = vs
    return o


def haze(density=0.00012, height=320.0, color="#FFF0E4", aniso=0.75):
    """Thin air over the cloud sea: it catches the sun's rays where the towers break them."""
    o = box("haze", (5000, 5000, height), (0, 0, height / 2 + 10), None)
    m = bpy.data.materials.new("haze")
    m.use_nodes = True
    nt = nodes_clear(m)
    vs = nt.nodes.new("ShaderNodeVolumePrincipled")
    vs.inputs["Density"].default_value = density
    vs.inputs["Color"].default_value = hexrgb(color)
    vs.inputs["Anisotropy"].default_value = aniso
    nt.links.new(vs.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
    o.data.materials.append(m)
    M["haze_vol"] = vs
    return o


def falling_petals(name, center, box_size, n, seed, size=(0.5, 1.0), glow=True):
    """Blessings falling as glowing carnation petals (instances; the film moves the cloud of them down)."""
    r = np.random.default_rng(seed)
    P = np.asarray(center) + r.uniform(-1, 1, (n, 3)) * np.asarray(box_size)
    if "petal_src" not in _SRC:
        pv, pf = petal_mesh(n_u=10, n_v=8, length=1.0, width=0.95, ruffle=0.12, seed=98)
        _SRC["petal_src"] = mesh_obj("petal src", pv, pf, M["petal_glow"])
        pv, pf = petal_mesh(n_u=10, n_v=8, length=1.0, width=0.95, ruffle=0.12, seed=97)
        _SRC["petal_src2"] = mesh_obj("petal src coral", pv, pf, M["petal_coral"])
    src = _SRC["petal_src"] if seed % 2 == 0 else _SRC["petal_src2"]
    return scatter(name, src, P, r.uniform(0, 6.28, (n, 3)), r.uniform(size[0], size[1], n), group=name)


def carnation_field(name, center, radius, n, seed, z_of, size=2.2):
    """Carnations resting on the cloud tops (they open as the blessings land)."""
    r = np.random.default_rng(seed)
    kinds = ["carnation", "carnation_pink", "carnation_white"]
    for kind in kinds:
        m = n // 3
        a = r.uniform(0, 2 * math.pi, m)
        d = radius * np.sqrt(r.uniform(0, 1, m))
        x, y = center[0] + d * np.cos(a), center[1] + d * np.sin(a)
        P = np.stack([x, y, [z_of(xx, yy) for xx, yy in zip(x, y)]], 1)
        rot = np.stack([r.uniform(-0.4, 0.4, m), r.uniform(-0.4, 0.4, m), r.uniform(0, 6.3, m)], 1)
        scatter(f"{name} {kind}", carnation_src(kind), P, rot, r.uniform(0.7, 1.2, m) * size, group=name)


def sea_height(sea):
    """A function giving the evaluated cloud-top height at (x, y) (for laying things on the clouds)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = sea.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) + np.asarray(sea.location)
    ev.to_mesh_clear()
    from mathutils.kdtree import KDTree
    kd = KDTree(len(co))
    for i, c in enumerate(co[:, :2]):
        kd.insert((c[0], c[1], 0.0), i)
    kd.balance()

    def z_of(x, y):
        _, i, _ = kd.find((x, y, 0.0))
        return float(co[i, 2]) + 1.0
    return z_of


SPRITES = os.environ.get("S05_SPRITES", os.path.join(ROOT, "work", "s05_sprites"))
FOG = {"color": None}


def sprite_mat(i):
    """A cloud card's material: the real volumetric cloud rendered by sprites.py, in its dawn and morning light
    (mixed by the film's "day" value), dimmed or brightened with the sunrise, fading into the sky with distance."""
    m = bpy.data.materials.new(f"cloud card {i}")
    m.use_nodes = True
    nt = nodes_clear(m)
    out = nt.nodes["Material Output"]
    imgs = []
    for kind in ("dawn", "morning"):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(SPRITES, f"cloud-{kind}-{i}.png"), check_existing=True)
        t.interpolation = "Cubic"
        t.extension = "CLIP"
        imgs.append(t)
    day = nt.nodes.new("ShaderNodeValue")
    day.name = "day"
    day.outputs[0].default_value = 0.0
    mc = nt.nodes.new("ShaderNodeMix")
    mc.data_type = "RGBA"
    nt.links.new(day.outputs[0], mc.inputs["Factor"])
    nt.links.new(imgs[0].outputs["Color"], mc.inputs[6])
    nt.links.new(imgs[1].outputs["Color"], mc.inputs[7])
    ma = nt.nodes.new("ShaderNodeMix")
    ma.data_type = "FLOAT"
    nt.links.new(day.outputs[0], ma.inputs["Factor"])
    nt.links.new(imgs[0].outputs["Alpha"], ma.inputs[2])
    nt.links.new(imgs[1].outputs["Alpha"], ma.inputs[3])
    # distance haze: far clouds melt into the sky's colour at the horizon
    cam = nt.nodes.new("ShaderNodeCameraData")
    fr = nt.nodes.new("ShaderNodeMapRange")
    fr.inputs["From Min"].default_value = 500.0
    fr.inputs["From Max"].default_value = 5200.0
    fr.inputs["To Min"].default_value = 0.0
    fr.inputs["To Max"].default_value = 0.85
    nt.links.new(cam.outputs["View Distance"], fr.inputs["Value"])
    fog = nt.nodes.new("ShaderNodeRGB")
    fog.name = "fog"
    fog.outputs[0].default_value = hexrgb("#E8C8C8")
    mf = nt.nodes.new("ShaderNodeMix")
    mf.data_type = "RGBA"
    nt.links.new(fr.outputs["Result"], mf.inputs["Factor"])
    nt.links.new(mc.outputs[2], mf.inputs[6])
    nt.links.new(fog.outputs[0], mf.inputs[7])
    bright = nt.nodes.new("ShaderNodeValue")
    bright.name = "bright"
    bright.outputs[0].default_value = 1.0
    gam = nt.nodes.new("ShaderNodeGamma")
    gam.inputs["Gamma"].default_value = 1.18
    nt.links.new(mf.outputs[2], gam.inputs["Color"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(gam.outputs["Color"], em.inputs["Color"])
    nt.links.new(bright.outputs[0], em.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ma.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    M.setdefault("_cards", []).append((day, bright, fog))
    return m


def card(name, material, w, loc):
    h = w * 0.75
    V = [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)]
    o = mesh_obj(name, V, [(0, 1, 2, 3)], material, smooth=False)
    uv = o.data.uv_layers.new()
    for li, lp in enumerate(o.data.loops):
        uv.data[li].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][lp.vertex_index]
    o.location = loc
    M.setdefault("_card_objs", []).append(o)
    return o


def face_cards(cam_pos):
    """Every cloud card turns to face the camera (upright), so the rendered volumes are always seen whole."""
    cp = Vector(cam_pos)
    for o in M.get("_card_objs", []):
        d = cp - o.location
        d.z *= 0.35                                   # mostly upright, leaning a little toward a high camera
        o.rotation_euler = d.to_track_quat("-Y", "Z").to_euler()


def cloud_sky(seed=5, n_sea=1500, path_x=(-300, 300), path_y=(-1400, 1400), path_z=105.0):
    """The sea of clouds as hundreds of rendered volumetric clouds, with great towers far off where the sun
    rises, and a deep cloud floor beneath (no gaps through to nothing)."""
    rng = np.random.default_rng(seed)
    mats = [sprite_mat(i) for i in range(8)]
    k = 0
    while k < n_sea:
        y = -1700 + 7500 * rng.random() ** 1.35          # denser near the camera
        x = rng.uniform(-3600, 3600) * (0.6 + 0.4 * (y + 1700) / 7500)
        w = rng.uniform(260, 820) * (1 + max(y, 0) / 3500)
        z = rng.uniform(-60, 0) + 0.12 * w
        near_path = path_x[0] - 150 < x < path_x[1] + 150 and path_y[0] - 200 < y < path_y[1] + 200
        if near_path and z + w * 0.375 > path_z - 45:
            z = path_z - 45 - w * 0.375                  # keep the camera's flight path clear
        card(f"cloud {k}", mats[k % 8], w, (x, y, z))
        k += 1
    for j in range(700):                                   # a low, dense layer so no gap shows the floor
        y = rng.uniform(-1800, 3200)
        x = rng.uniform(-2600, 2600)
        w = rng.uniform(240, 560)
        card(f"low {j}", mats[(j * 5) % 8], w, (x, y, rng.uniform(-75, -45) + 0.1 * w))
    for j in range(22):                                    # the great towers on the horizon
        x = rng.uniform(-5200, 5200)
        y = rng.uniform(6000, 9000)
        w = rng.uniform(1800, 3600)
        card(f"tower {j}", mats[(j * 3) % 8], w, (x, y, -80 + w * 0.3))
    floor = mesh_obj("cloud floor", [(-9000, -4000, -70), (9000, -4000, -70), (9000, 9000, -70), (-9000, 9000, -70)],
                     [(0, 1, 2, 3)], None, smooth=False)
    fm = mat("cloud floor", "#C8BCCC", rough=1.0, emit="#D8C8D2", strength=0.6)
    floor.data.materials.append(fm)
    M["floor"] = fm


def set_sky_light(day, bright, fog_hex):
    for d, b, f in M.get("_cards", []):
        d.outputs[0].default_value = day
        b.outputs[0].default_value = bright
        f.outputs[0].default_value = hexrgb(fog_hex)
    if "floor" in M:
        bs = M["floor"].node_tree.nodes["Principled BSDF"]
        bs.inputs["Emission Color"].default_value = hexrgb(fog_hex)
        bs.inputs["Emission Strength"].default_value = 0.75 * bright


def cloud_world(sun_el, sun_az=10.0, sky_strength=0.6, warm=0.4, sun_energy=4.0, day=0.0, bright=1.0,
                fog="#E8C8C8"):
    """The whole world: sky and sun, the sea of rendered clouds with towers on the horizon, the sun's rays."""
    sun, sky = world_sky(sun_el=sun_el, sun_az=sun_az, strength=sky_strength, warm=warm, sun_energy=sun_energy)
    cloud_sky()
    set_sky_light(day, bright, fog)
    rays = sun_rays(sun_el, sun_az)
    return sun, sky, rays


def _petal_mats_for_time(dawn):
    for k in ("petal_glow", "petal_coral"):
        M[k].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.0 + 3.0 * dawn


def shot1():
    """The first blessing (about 0:17): the sea of clouds at first light, the horizon on fire, gold rims on the
    cloud tops and blue-violet shadows beneath; GREETING "How are you?" glows in coral in front of the clouds and
    the first glowing petals of blessing fall, some close to the camera."""
    cloud_world(sun_el=1.5, sun_az=10, sky_strength=0.8, warm=0.35, sun_energy=9.0, day=0.0, bright=0.9,
                fog="#C8A4B8")
    M["ray_k"].inputs[1].default_value = 0.5
    cam = (0, -700, 112)
    camera(cam, (40, 400, 140), lens=32, focus=200.0, fstop=4.0)
    face_cards(cam)
    word(EXPR["Greeting"][0], EXPR["Greeting"][1], (0, -505, 150), 26.0, cam, strength=3.0)
    label("Greeting", EXPR["Greeting"][1], (0, -505, 171), 6.5, cam, strength=3.0)
    falling_petals("petals near", (0, -610, 120), (100, 70, 40), 120, seed=2, size=(1.4, 2.6))
    falling_petals("petals far", (0, -400, 160), (260, 180, 80), 220, seed=3, size=(2.0, 3.4))


def shot2():
    """The biggest moment (about 1:47): the sun above the horizon, its shafts of light breaking through the gaps
    between the clouds; COMPLIMENT stands lit in front of the clouds, kind words in other languages around it,
    petals of light falling all around."""
    cloud_world(sun_el=6.0, sun_az=12, sky_strength=0.55, warm=0.45, sun_energy=12.0, day=0.8, bright=1.2,
                fog="#F0D8C8")
    M["ray_k"].inputs[1].default_value = 0.9
    cam = (40, -760, 120)
    camera(cam, (-10, 400, 160), lens=30, focus=210.0, fstop=4.0)
    face_cards(cam)
    word(EXPR["Compliment"][0], EXPR["Compliment"][1], (20, -560, 165), 18.0, cam, strength=0.9,
         glow=GLOW["Compliment"])
    label("Compliment", EXPR["Compliment"][1], (20, -560, 190), 5.0, cam, strength=1.2)
    word("\u00bfC\u00f3mo est\u00e1s?", "#EA5A5E", (-150, -480, 150), 9.0, cam, strength=2.5, light=False)
    if CJK:
        word("\uc798 \uc9c0\ub0c8\uc5b4\uc694?", "#EE8FA8", (170, -470, 160), 8.5, cam, font=CJK, strength=2.5,
             light=False)
    word("Cheer up!", "#9E6AF6", (150, -560, 130), 7.5, cam, strength=2.5, light=False)
    falling_petals("petals near", (40, -650, 125), (110, 80, 45), 160, seed=2, size=(1.4, 2.6))
    falling_petals("petals far", (0, -420, 190), (360, 240, 100), 320, seed=3, size=(2.0, 3.4))


def shot3():
    """The climax (about 2:21): the sun's rays fan out across the whole sky and a great burst of glowing petals
    rises from the clouds toward the light (the Earth and the emblem come in the shared ending)."""
    cloud_world(sun_el=9.0, sun_az=8, sky_strength=0.55, warm=0.45, sun_energy=12.0, day=1.0, bright=1.25,
                fog="#F2DCCC")
    M["ray_k"].inputs[1].default_value = 1.3
    cam = (0, -560, 180)
    camera(cam, (0, 600, 300), lens=28, focus=320.0, fstop=5.6)
    face_cards(cam)
    r = np.random.default_rng(12)
    n = 900
    P = np.stack([r.normal(0, 240, n), r.uniform(-380, 600, n), 60 + r.gamma(2.0, 70, n)], 1)
    if "petal_src" not in _SRC:
        falling_petals("seed", (0, 0, -999), (1, 1, 1), 1, seed=0)
    scatter("rising petals", _SRC["petal_src"], P, r.uniform(0, 6.28, (n, 3)), r.uniform(2.0, 4.2, n))
    scatter("rising petals coral", _SRC["petal_src2"], P[::2] + 15, r.uniform(0, 6.28, (n // 2, 3)),
            r.uniform(2.0, 4.2, n // 2))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", type=int, default=1)
    ap.add_argument("--out", default="work/s05_3d")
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
    sc.cycles.volume_step_rate = 4.0
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.transparent_max_bounces = 256
    w, h = (int(v) for v in a.res.split("x"))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = "AgX"
    looks = [i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items]
    sc.view_settings.look = next((l for l in looks if "Medium High Contrast" in l), "None")
    sc.view_settings.exposure = {1: 0.0, 2: -0.6, 3: -0.9}[a.shot]
    os.makedirs(a.out, exist_ok=True)
    sc.render.filepath = os.path.join(os.path.abspath(a.out), f"still-{a.shot}.png")
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print("WROTE", sc.render.filepath)


if __name__ == "__main__":
    main()
