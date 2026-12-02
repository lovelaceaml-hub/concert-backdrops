"""Song 5, God Bless You!: the 3D scene in Blender (Anthony, 2026-12-02: real 3D, lit words in the scene).

"The Fountain of Blessing": an old cobbled town square at sunrise with a stone fountain at its heart. Before
dawn the square is blue and still, its lamps lit; one warm word of blessing ("How are you?") rises in light above
the fountain, and the water begins to glow. Each blessing flows out of the fountain like its water: light runs
along the wet cobbles to every doorway, windows warm, carnations open in the window boxes and planters, and the
sunrise pours between the rooftops through the morning mist. At the end the camera rises over the roofs and the
light of the whole town gathers into the Earth, which becomes the globe the emblem's heart holds.

Run (Blender in the background):
    blender -b --factory-startup -P tools/s05_3d/scene.py -- --shot 1 --out work/s05_3d --res 1920x1080 --samples 64

Shots (the three design stills): 1 before dawn, the first word over the fountain; 2 sunrise through the mist,
the square in bloom, the peak word; 3 above the rooftops, the town's light gathering into the Earth.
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
    M["petal_glow"] = mat("petal glow", "#FFD0DC", rough=0.5, sss=0.3, emit="#FFB8CC", strength=4.0)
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


# ------------------------------------------------------------------------------------------- the square
def ground():
    V = [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)]
    g = mesh_obj("cobbles", V, [(0, 1, 2, 3)], M["cobble"], smooth=False)
    sub = g.modifiers.new("sub", "SUBSURF")
    sub.subdivision_type = "SIMPLE"
    sub.levels = sub.render_levels = 4
    return g


def fountain(glow=0.0):
    """The stone fountain: a wide basin with a moulded rim, a pedestal and an upper bowl spilling water."""
    lathe("basin", [(3.6, 0.0), (3.62, 0.08), (3.55, 0.12), (3.55, 0.55), (3.68, 0.6), (3.72, 0.72), (3.55, 0.78),
                    (3.3, 0.78), (3.25, 0.7), (3.25, 0.2), (0.0, 0.2)], M["stone"], seg=96)
    w = lathe("basin water", [(0.0, 0.62), (3.26, 0.62)], M["water"], seg=96)
    w.data.materials[0] = M["water"]
    lathe("pedestal", [(0.75, 0.2), (0.72, 0.35), (0.42, 0.5), (0.34, 0.9), (0.30, 1.4), (0.36, 1.6),
                       (0.5, 1.7), (0.0, 1.72)], M["stone"], seg=48)
    lathe("upper bowl", [(0.25, 1.65), (0.9, 1.75), (1.45, 1.95), (1.55, 2.08), (1.48, 2.12), (1.35, 2.02),
                         (0.0, 2.0)], M["stone"], seg=64)
    lathe("upper water", [(0.0, 2.05), (1.38, 2.05)], M["water"], seg=64)
    lathe("finial", [(0.18, 2.0), (0.22, 2.3), (0.12, 2.6), (0.2, 2.75), (0.08, 2.95), (0.0, 3.0)], M["stone"],
          seg=32)
    # water spilling from the upper bowl's lip in thin streams (a gap between each), arcing down into the basin
    V, F = [], []
    seg = 28
    for i in range(seg):
        a0 = 2 * math.pi * i / seg
        for side, da in enumerate((-0.045, 0.045)):
            pass
        base = len(V)
        for k in range(10):
            u = k / 9
            r = 1.55 + 0.6 * u ** 0.8
            z = 2.06 - 1.44 * u * u
            wdt = 0.04 + 0.03 * u
            for da in (-wdt, wdt):
                a = a0 + da / r
                V.append((r * math.cos(a), r * math.sin(a), z))
        for k in range(9):
            F.append((base + 2 * k, base + 2 * k + 1, base + 2 * k + 3, base + 2 * k + 2))
    cur = mesh_obj("falling water", V, F, None)
    sol = cur.modifiers.new("t", "SOLIDIFY")
    sol.thickness = 0.012
    cm = mat("falling water", "#CFE8EE", rough=0.12, trans=1.0, ior=1.33, emit="#FFE2B8", strength=0.0)
    cur.data.materials.append(cm)
    M["falling"] = cm
    set_water_glow(glow)
    # carnations floating on the basin water
    carnation_patch("floating", (0, 0, 0.62), 2.9, 18, seed=5, size=0.16, group="floating")


def set_water_glow(k):
    M["water"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.6 * k
    M["falling"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.25 * k


def building(name, x0, x1, y, depth, h, facing, plaster, lit=0.0, shutter=0, awning=None, gable=False, floors=3,
             seed=0):
    """A town house on the square. facing: +1 faces -y (back row), 'L'/'R' rows face +x / -x."""
    r = np.random.default_rng(seed)
    w = x1 - x0
    cx = (x0 + x1) / 2
    # build facing -y around the origin, then place
    root = bpy.data.objects.new(name, None)
    link(root)
    parts = []
    parts.append(box(name + " body", (w, depth, h), (0, depth / 2, h / 2), M[plaster], bevel=0.04))
    parts.append(box(name + " base", (w + 0.06, depth + 0.06, 0.9), (0, depth / 2, 0.45), M["stone_dark"], 0.03))
    parts.append(box(name + " cornice", (w + 0.3, 0.45, 0.28), (0, 0.05, h + 0.02), M["stone"], 0.05))
    # roof
    rh = 2.6 if gable else 1.6
    if gable:
        V = [(-w / 2 - 0.3, -0.3, h), (w / 2 + 0.3, -0.3, h), (w / 2 + 0.3, depth + 0.3, h), (-w / 2 - 0.3, depth + 0.3, h),
             (-w / 2 - 0.3, depth / 2, h + rh), (w / 2 + 0.3, depth / 2, h + rh)]
        F = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)]
    else:
        V = [(-w / 2 - 0.3, -0.3, h), (w / 2 + 0.3, -0.3, h), (w / 2 + 0.3, depth + 0.3, h), (-w / 2 - 0.3, depth + 0.3, h),
             (-w / 2 + 0.8, depth / 2 - 0.4, h + rh), (w / 2 - 0.8, depth / 2 - 0.4, h + rh),
             (w / 2 - 0.8, depth / 2 + 0.4, h + rh), (-w / 2 + 0.8, depth / 2 + 0.4, h + rh)]
        F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    parts.append(mesh_obj(name + " roof", V, F, M["roof"], smooth=False))
    # chimney
    parts.append(box(name + " chimney", (0.6, 0.6, 1.6), (w * 0.25 * (1 if seed % 2 else -1), depth * 0.6, h + rh * 0.6 + 0.4),
                     M[plaster], 0.03))
    # windows on the upper floors
    n = max(2, int(w // 2.6))
    fh = (h - 4.2) / floors
    warm = ["#FFC27A", "#FFD39A", "#FFB86E"][seed % 3]
    glass = mat(f"{name} glass", "#3A3036", rough=0.08, emit=warm, strength=3.5 * lit, coat=1.0)
    M.setdefault("_glass", {})[name] = glass
    for f in range(floors):
        zc = 4.2 + fh * (f + 0.5)
        for j in range(n):
            xc = -w / 2 + w * (j + 0.5) / n
            ww, wh = 1.0, min(1.8, fh * 0.62)
            parts.append(box(f"{name} frame {f}{j}", (ww + 0.24, 0.16, wh + 0.24), (xc, -0.02, zc), M["frame"], 0.02))
            parts.append(box(f"{name} glass {f}{j}", (ww, 0.06, wh), (xc, -0.1, zc), glass))
            parts.append(box(f"{name} sill {f}{j}", (ww + 0.5, 0.4, 0.12), (xc, -0.2, zc - wh / 2 - 0.12), M["stone"], 0.02))
            for s in (-1, 1):
                sh = box(f"{name} shutter {f}{j}{s}", (0.5, 0.06, wh), (xc + s * (ww / 2 + 0.33), -0.12, zc),
                         M["shutter"][shutter % 4])
                parts.append(sh)
            if f == 0 or r.random() < 0.35:          # window boxes of carnations
                parts.append(box(f"{name} wbox {f}{j}", (ww + 0.3, 0.32, 0.3), (xc, -0.42, zc - wh / 2 - 0.02),
                                 M["wood"], 0.02))
                M.setdefault("_boxes", []).append((name, (xc, -0.42, zc - wh / 2 + 0.12)))
    # the shop front
    parts.append(box(name + " shop", (w - 1.4, 0.1, 2.6), (0, -0.04, 1.9), glass))
    parts.append(box(name + " shopframe", (w - 1.1, 0.14, 0.25), (0, -0.06, 3.3), M["frame"]))
    dx = w / 2 - 1.4 if seed % 2 else -w / 2 + 1.4
    parts.append(box(name + " door", (1.2, 0.12, 2.5), (dx, -0.07, 1.25), M["door"], 0.02))
    if awning is not None:
        V = [(-w / 2 + 0.5, -0.1, 3.5), (w / 2 - 0.5, -0.1, 3.5), (w / 2 - 0.5, -1.7, 2.85), (-w / 2 + 0.5, -1.7, 2.85)]
        aw = mesh_obj(name + " awning", V, [(0, 1, 2, 3)], M["awning"][awning], smooth=False)
        me = aw.data
        uv = me.uv_layers.new()
        for li, lp in enumerate(me.loops):
            vx = me.vertices[lp.vertex_index].co.x
            uv.data[li].uv = ((vx + w / 2) / 1.0, 0)
        sol = aw.modifiers.new("t", "SOLIDIFY")
        sol.thickness = 0.03
        parts.append(aw)
    for p in parts:
        p.parent = root
    # place the house: back row faces -y at y; left/right rows face toward the square
    if facing == "B":
        root.location = (cx, y, 0)
    elif facing == "L":
        root.location = (y, cx, 0)
        root.rotation_euler = (0, 0, math.radians(90))
    elif facing == "R":
        root.location = (y, cx, 0)
        root.rotation_euler = (0, 0, math.radians(-90))
    M.setdefault("_houses", []).append(root)
    return root


def window_glass(lit, seed):
    key = f"glass lit {round(lit, 2)} {seed % 3}"
    if key not in M:
        warm = ["#FFC27A", "#FFD39A", "#FFB86E"][seed % 3]
        M[key] = mat(key, "#3A3036", rough=0.08, emit=warm, strength=3.5 * lit, coat=1.0)
    return M[key]


def lamp(name, loc, on=1.0):
    x, y = loc
    parts = [box(name + " post", (0.14, 0.14, 3.6), (x, y, 1.8), M["iron"], 0.03),
             box(name + " foot", (0.4, 0.4, 0.3), (x, y, 0.15), M["iron"], 0.04)]
    lathe(name + " cap", [(0.32, 3.95), (0.05, 4.25), (0.0, 4.3)], M["iron"], seg=24, loc=(x, y, 0))
    lm = mat(name + " glass", "#FFF2D8", rough=0.2, emit="#FFC88A", strength=12.0 * on)
    box(name + " lantern", (0.42, 0.42, 0.55), (x, y, 3.75), lm, 0.02)
    L = bpy.data.lights.new(name, "POINT")
    L.energy = 260 * on
    L.color = hexrgb("#FFC07A")[:3]
    L.shadow_soft_size = 0.25
    lo = bpy.data.objects.new(name + " light", L)
    lo.location = (x, y, 3.7)
    link(lo)
    M.setdefault("_lamps", []).append((name, (x, y), lm, L))
    return parts


def blossom_tree(name, loc, scale=1.0, seed=0, bloom=1.0):
    x, y = loc
    r = np.random.default_rng(seed)
    lathe(name + " planter", [(1.1, 0.0), (1.2, 0.7), (1.25, 0.8), (1.1, 0.8)], M["stone"], seg=32, loc=(x, y, 0))
    lathe(name + " soil", [(0.0, 0.72), (1.12, 0.72)], M["soil"], seg=32, loc=(x, y, 0))
    lathe(name + " trunk", [(0.16 * scale, 0.7), (0.12 * scale, 2.6 * scale), (0.06 * scale, 3.6 * scale)],
          M["wood"], seg=12, loc=(x, y, 0))
    # crown: clusters of blossom, a little leaf green between
    if "bloomsrc" not in _SRC:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0)
        s = bpy.context.active_object
        s.name = "bloom src"
        s.data.shade_smooth()
        d = s.modifiers.new("d", "DISPLACE")
        d.texture = bpy.data.textures.new("bloom", "CLOUDS")
        d.texture.noise_scale = 0.35
        d.strength = 0.35
        s.data.materials.append(M["blossom"])
        _SRC["bloomsrc"] = s
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
        s2 = bpy.context.active_object
        s2.name = "leafball src"
        s2.data.materials.append(M["leaf"])
        _SRC["leafball"] = s2
    n = 220
    P = np.array([x, y, 3.4 * scale]) + r.normal(0, 1, (n, 3)) * np.array([1.3, 1.3, 0.75]) * scale
    nb = int(n * bloom)
    scatter(name + " blossoms", _SRC["bloomsrc"], P[:nb], r.uniform(0, 6.3, (nb, 3)), r.uniform(0.18, 0.32, nb) * scale,
            group=f"{name} blossoms")
    if n - nb > 0:
        scatter(name + " leaves", _SRC["leafball"], P[nb:], r.uniform(0, 6.3, (n - nb, 3)),
                r.uniform(0.16, 0.28, n - nb) * scale)


def town_beyond(seed=21):
    """The rest of the town around the square (instanced houses), fields beyond and soft far hills."""
    big = mesh_obj("fields", [(-3000, -3000, -0.03), (3000, -3000, -0.03), (3000, 3000, -0.03), (-3000, 3000, -0.03)],
                   [(0, 1, 2, 3)], textured("fields", "#7FA866", "#B8C884", scale=0.02, rough=(0.8, 0.95), bump=0.0),
                   smooth=False)
    r = np.random.default_rng(seed)
    srcs = []
    for i in range(4):
        w, d, h = 7 + 2 * i, 8.0, 9 + 2 * (i % 3)
        body = box(f"house src {i}", (w, d, h), (0, 0, h / 2), M[f"plaster{i}"])
        V = [(-w / 2 - 0.3, -d / 2 - 0.3, h), (w / 2 + 0.3, -d / 2 - 0.3, h), (w / 2 + 0.3, d / 2 + 0.3, h),
             (-w / 2 - 0.3, d / 2 + 0.3, h), (-w / 2 - 0.3, 0, h + 2.6), (w / 2 + 0.3, 0, h + 2.6)]
        roof = mesh_obj(f"house roof {i}", V, [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], M["roof"], smooth=False)
        bpy.ops.object.select_all(action="DESELECT")
        body.select_set(True)
        roof.select_set(True)
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.join()
        srcs.append(body)
    pts = [[] for _ in srcs]
    for k in range(1400):
        a = r.uniform(0, 2 * math.pi)
        d = 34 + 380 * r.random() ** 1.6
        x, y = d * math.cos(a), d * math.sin(a)
        if abs(x) < 32 and abs(y) < 28:
            continue
        pts[k % 4].append((x, y, 0.0))
    for i, P in enumerate(pts):
        n = len(P)
        scatter(f"town {i}", srcs[i], P, np.stack([np.zeros(n), np.zeros(n), r.choice([0, 1.5708], n) +
                                                   r.normal(0, 0.15, n)], 1), r.uniform(0.85, 1.15, n))
    for i in range(9):
        a = 2 * math.pi * i / 9 + 0.3
        bpy.ops.mesh.primitive_uv_sphere_add(radius=900, location=(2600 * math.cos(a), 2600 * math.sin(a), -620))
        hll = bpy.context.active_object
        hll.scale = (1.0, 1.0, 0.75)
        hll.data.materials.append(mat(f"hill {i}", "#8FAE86", rough=0.95))


def square(lit, lamps_on=1.0, bloom=1.0):
    """The whole square: houses on three sides with a gap to the east where the sunrise comes in, lamps,
    blossom trees, carnation planters and the fountain."""
    ground()
    town_beyond()
    B = [  # (x0, x1, height, plaster, shutter, awning, gable)
        (-21, -14, 13.0, 0, 0, 0, True), (-14, -7.5, 11.5, 1, 1, None, False), (-7.5, 0.5, 14.5, 2, 2, 1, False),
        (0.5, 7.0, 12.0, 3, 3, None, True), (7.0, 12.5, 13.5, 4, 0, 2, False),
    ]
    for i, (a, b, h, pl, sh, aw, gb) in enumerate(B):
        building(f"back{i}", a, b, 16.0, 9.0, h, "B", f"plaster{pl}", lit=lit[i % len(lit)], shutter=sh, awning=aw,
                 gable=gb, floors=3 if h > 12.5 else 2, seed=i)
    L = [(-14, -6, 12.5, 5, 1, 3, True), (-6, 2, 11.0, 1, 2, None, False), (2, 10, 13.0, 2, 3, 0, True),
         (10, 16, 12.0, 4, 0, None, False)]
    for i, (a, b, h, pl, sh, aw, gb) in enumerate(L):
        building(f"left{i}", a, b, -21.0, 9.0, h, "L", f"plaster{pl}", lit=lit[(i + 2) % len(lit)], shutter=sh,
                 awning=aw, gable=gb, floors=3 if h > 12.5 else 2, seed=10 + i)
    R = [(-14, -6, 12.0, 3, 2, 2, False), (4, 16, 13.5, 0, 1, 1, True)]      # a street opening between -6 and 4
    for i, (a, b, h, pl, sh, aw, gb) in enumerate(R):
        building(f"right{i}", a, b, 21.0, 9.0, h, "R", f"plaster{pl}", lit=lit[(i + 4) % len(lit)], shutter=sh,
                 awning=aw, gable=gb, floors=3 if h > 12.5 else 2, seed=20 + i)
    # houses further down the east street (the sun comes up behind them)
    for i, (yy, h) in enumerate([(-8, 10), (6, 12)]):
        building(f"far{i}", yy - 4, yy + 4, 34.0, 8.0, h, "R", f"plaster{(i + 2) % 6}", lit=0.0, gable=bool(i),
                 seed=30 + i)
    # window boxes of carnations on every house
    bpy.context.view_layer.update()
    pts = {}
    for hname, (bx, by, bz) in M.get("_boxes", []):
        root = bpy.data.objects[hname]
        p = root.matrix_world @ Vector((bx, by, bz))
        rot = root.rotation_euler.z
        pts.setdefault(round(rot, 3), []).append((p, rot))
    rng = np.random.default_rng(9)
    kinds = ["carnation", "carnation_pink", "carnation_white"]
    for rot, lst in pts.items():
        for ki, kind in enumerate(kinds):
            P, Rt, S = [], [], []
            for p, rz in lst:
                for q in range(2):
                    off = Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.08, 0.08), rng.uniform(0, 0.08)))
                    off.rotate(Euler((0, 0, rz)))
                    P.append(tuple(p + off))
                    Rt.append((rng.uniform(-0.4, 0.4) - 0.3, rng.uniform(-0.3, 0.3), rng.uniform(0, 6.3)))
                    S.append(rng.uniform(0.09, 0.13) * bloom)
            if P:
                scatter(f"window carnations {rot} {kind}", carnation_src(kind), P, Rt, S, group="windows")
    # lamps around the square
    for i, (x, y) in enumerate([(-9, -6), (9, -6), (-9, 8), (9, 8), (-15, 1), (15, 1)]):
        lamp(f"lamp{i}", (x, y), lamps_on)
    # blossom trees in stone planters
    for i, (x, y) in enumerate([(-15, 11), (14, 11), (-15, -10), (15, -11)]):
        blossom_tree(f"tree{i}", (x, y), scale=1.25, seed=i, bloom=bloom)
    # round carnation planters
    for i, (x, y) in enumerate([(-6.5, 10), (6.5, 10), (-11, -1), (11, -1)]):
        lathe(f"planter{i}", [(1.3, 0.0), (1.45, 0.55), (1.5, 0.65), (1.3, 0.65)], M["stone"], seg=40, loc=(x, y, 0))
        lathe(f"planter soil{i}", [(0.0, 0.58), (1.32, 0.58)], M["soil"], seg=40, loc=(x, y, 0))
        carnation_patch(f"planter{i}", (x, y, 0.62), 1.15, int(48 * bloom) + 3, seed=40 + i, height=0.32, size=0.13,
                        group=f"planter{i}")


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
    cd.clip_end = 5000.0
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


# ------------------------------------------------------------------------------------------- the shots
def shot1():
    """Before dawn (about 0:17): the square blue and still, lamps lit, one window warm; the first word of blessing,
    GREETING "How are you?", glows in the mist above the fountain, and the water has begun to glow."""
    world_sky(sun_el=-2.5, sun_az=80, strength=0.35, warm=0.25, sun_energy=0.0)
    square(lit=[0.0, 0.0, 1.0, 0.0, 0.25, 0.0], lamps_on=1.0, bloom=0.35)
    fountain(glow=0.45)
    mist(density=0.018, color="#E8E0F4", height=8.0, aniso=0.3)
    cam = (-2.6, -13.5, 1.5)
    tgt = (0.3, 2.0, 4.4)
    c = camera(cam, tgt, lens=24, focus=13.0, fstop=2.8)
    w = word(EXPR["Greeting"][0], EXPR["Greeting"][1], (0.0, -0.6, 4.3), 1.6, cam, strength=2.2)
    label("Greeting", EXPR["Greeting"][1], (0.0, -0.6, 5.7), 0.4, cam, strength=3.0)
    petals_air((0, 0, 4.5), (5, 4, 2.5), 60, seed=4, glow=True)


def shot2():
    """The biggest moment (about 1:47): the sun pours between the rooftops through the morning mist, rays across
    the wet cobbles; every window warm, the planters and window boxes full of carnations, petals in the air;
    COMPLIMENT stands lit above the fountain, kind words in other languages around the square."""
    world_sky(sun_el=5.0, sun_az=100, strength=0.45, warm=0.5, sun_energy=12.0)
    square(lit=[0.6, 0.5, 0.7, 0.4, 0.6, 0.5], lamps_on=0.0, bloom=1.0)
    fountain(glow=0.25)
    mist(density=0.0045, color="#FFE8D2", height=12.0, aniso=0.7)
    cam = (-11.0, -13.5, 2.6)
    tgt = (7.0, 2.0, 5.4)
    camera(cam, tgt, lens=26, focus=15.0, fstop=4.0)
    word(EXPR["Compliment"][0], EXPR["Compliment"][1], (-0.5, -2.8, 5.6), 1.35, cam, strength=1.2,
         glow=GLOW["Compliment"])
    label("Compliment", EXPR["Compliment"][1], (-0.5, -2.8, 7.55), 0.38, cam, strength=1.2)
    word("¿Cómo estás?", "#EA5A5E", (-10.5, 7.0, 6.5), 0.65, cam, strength=5.0, light=False)
    if CJK:
        word("잘 지냈어요?", "#EE8FA8", (10.0, 9.0, 7.4), 0.6, cam, font=CJK, strength=5.0,
             light=False)
        word("お元気ですか?", "#F2B25E", (-13.5, -3.0, 8.4), 0.55, cam, font=CJK, strength=5.0,
             light=False)
    word("Cheer up!", "#9E6AF6", (12.5, -2.0, 6.0), 0.62, cam, strength=5.0, light=False)
    petals_air((0, 0, 5), (16, 14, 4), 600, seed=6)


def shot3():
    """Just before the ending (about 2:28): above the rooftops in the full morning, the town below; the light of
    the square rises in petals and gathers into the Earth, the nine expression lights circling it."""
    world_sky(sun_el=14.0, sun_az=100, strength=0.8, warm=0.45, sun_energy=6.0)
    square(lit=[0.4] * 6, lamps_on=0.0, bloom=1.0)
    fountain(glow=0.8)
    mist(density=0.004, color="#FFF2E6", height=14.0, aniso=0.6)
    c = (0, 4, 30)
    earth(c, 6.0)
    nine_lights(c, 11.0)
    r = np.random.default_rng(12)
    n = 900
    u = r.uniform(0, 1, n)
    start = np.stack([r.uniform(-14, 14, n), r.uniform(-12, 14, n), r.uniform(1, 6, n)], 1)
    P = start + (np.asarray(c) - start) * (u ** 0.7)[:, None] + r.normal(0, 0.6, (n, 3)) * (1 - u)[:, None]
    pv, pf = petal_mesh(n_u=6, n_v=5, seed=98)
    src = mesh_obj("rising petal", pv, pf, M["petal_glow"])
    scatter("rising petals", src, P, r.uniform(0, 6.28, (n, 3)), r.uniform(0.14, 0.26, n))
    cam = (0, -46, 22)
    camera(cam, (0, 2, 25.5), lens=32, focus=50.0, fstop=8.0)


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
    w, h = (int(v) for v in a.res.split("x"))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = "AgX"
    looks = [i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items]
    sc.view_settings.look = next((l for l in looks if "Medium High Contrast" in l), "None")
    sc.view_settings.exposure = {1: 0.0, 2: -0.35, 3: -0.45}[a.shot]
    os.makedirs(a.out, exist_ok=True)
    sc.render.filepath = os.path.join(os.path.abspath(a.out), f"still-{a.shot}.png")
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print("WROTE", sc.render.filepath)


if __name__ == "__main__":
    main()
