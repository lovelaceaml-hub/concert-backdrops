"""Reusable Blender building blocks for the concert films (real 3D, Cycles, runs headless in the cloud).

Import inside Blender's Python:  sys.path.insert(0, <repo>/engine/blender); import kit
Everything is procedural and seeded, so a scene builds the same way every run.
"""
import math
import random
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT / "fonts"


# ------------------------------------------------------------------------------------------------ basics
def hex_rgb(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, a)


def reset(engine="CYCLES"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = engine
    return sc


def render_setup(sc, w=1920, h=1080, samples=96, bounces=4):
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    cy.use_denoising = True
    cy.max_bounces = bounces
    cy.diffuse_bounces = 2
    cy.glossy_bounces = 2
    cy.transmission_bounces = 4
    cy.volume_bounces = 1
    cy.transparent_max_bounces = 8
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.volume_step_rate = 4.0
    cy.blur_glossy = 1.0
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "16"


def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj


def mesh_obj(name, verts, faces, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    if mat:
        ob.data.materials.append(mat)
    return link(ob)


def box(name, size, loc, mat=None, rot=(0, 0, 0), bevel=0.0):
    sx, sy, sz = (s / 2 for s in size)
    v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
         (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = mesh_obj(name, v, f, mat)
    ob.location = loc
    ob.rotation_euler = rot
    if bevel > 0:
        m = ob.modifiers.new("bevel", "BEVEL")
        m.width = bevel
        m.segments = 2
        m.limit_method = "ANGLE"
    return ob


def uv_sphere(name, r, loc, mat=None, seg=24, rings=12):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    if mat:
        ob.data.materials.append(mat)
    ob.location = loc
    return link(ob)


# ------------------------------------------------------------------------------------------------ materials
def _nodes(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return nt, out


def principled(name, color, rough=0.6, metal=0.0, emit=None, emit_strength=0.0, alpha=1.0,
               noise=0.0, noise_scale=6.0, bump=0.0, bump_scale=20.0, sss=0.0, transmission=0.0):
    mat = bpy.data.materials.new(name)
    nt, out = _nodes(mat)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = hex_rgb(color) if isinstance(color, str) else color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
    if transmission:
        b.inputs["Transmission Weight"].default_value = transmission
    if emit:
        b.inputs["Emission Color"].default_value = hex_rgb(emit) if isinstance(emit, str) else emit
        b.inputs["Emission Strength"].default_value = emit_strength
    b.inputs["Alpha"].default_value = alpha
    if noise > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = noise_scale
        nz.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        base = b.inputs["Base Color"].default_value
        mix.inputs["A"].default_value = tuple(base)
        mix.inputs["B"].default_value = tuple(x * (1 - noise) for x in base[:3]) + (1,)
        nt.links.new(nz.outputs["Fac"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    if bump > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = bump_scale
        nz.inputs["Detail"].default_value = 8.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    return mat


def emission(name, color, strength=5.0):
    mat = bpy.data.materials.new(name)
    nt, out = _nodes(mat)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = hex_rgb(color) if isinstance(color, str) else color
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs["Emission"], out.inputs["Surface"])
    return mat


def glow_glass(name, color, strength=3.0, edge=2.5):
    """Emission that is brighter at grazing angles: lit letters and the heart of light."""
    mat = bpy.data.materials.new(name)
    nt, out = _nodes(mat)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["To Min"].default_value = strength
    mp.inputs["To Max"].default_value = strength * edge
    nt.links.new(lw.outputs["Facing"], mp.inputs["Value"])
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = hex_rgb(color) if isinstance(color, str) else color
    nt.links.new(mp.outputs["Result"], e.inputs["Strength"])
    nt.links.new(e.outputs["Emission"], out.inputs["Surface"])
    return mat


def window_glow(name, color="#FFE2B0", strength=6.0):
    """Lit window pane: warm emission with a soft curtain gradient and a little variation."""
    mat = bpy.data.materials.new(name)
    nt, out = _nodes(mat)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.0
    ramp.inputs["From Max"].default_value = 1.0
    ramp.inputs["To Min"].default_value = strength * 1.25
    ramp.inputs["To Max"].default_value = strength * 0.55
    nt.links.new(sep.outputs["Z"], ramp.inputs["Value"])
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = hex_rgb(color)
    nt.links.new(ramp.outputs["Result"], e.inputs["Strength"])
    nt.links.new(e.outputs["Emission"], out.inputs["Surface"])
    return mat


def volume(name, density=0.02, color=(0.8, 0.78, 0.9, 1), anisotropy=0.45):
    mat = bpy.data.materials.new(name)
    nt, out = _nodes(mat)
    v = nt.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Density"].default_value = density
    v.inputs["Color"].default_value = color
    v.inputs["Anisotropy"].default_value = anisotropy
    nt.links.new(v.outputs["Volume"], out.inputs["Volume"])
    return mat


def mist_volume(name, size, loc, density=0.02, color=(0.8, 0.78, 0.9, 1)):
    ob = box(name, size, loc, volume(name + "_m", density, color))
    ob.visible_shadow = False
    return ob


# ------------------------------------------------------------------------------------------------ sky
def night_sky(sc, top="#14143A", mid="#2E2A5C", horizon="#C98F8A", strength=1.0, stars=0.9):
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = hex_rgb(horizon)
    cr.elements[1].position = 0.22
    cr.elements[1].color = hex_rgb(mid)
    e = cr.elements.new(0.6)
    e.color = hex_rgb(top)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    # stars: tiny bright cells high in the sky
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 420.0
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    st = nt.nodes.new("ShaderNodeMapRange")
    st.inputs["From Min"].default_value = 0.035
    st.inputs["From Max"].default_value = 0.0
    st.inputs["To Min"].default_value = 0.0
    st.inputs["To Max"].default_value = 6.0 * stars
    st.clamp = True
    nt.links.new(vor.outputs["Distance"], st.inputs["Value"])
    hi = nt.nodes.new("ShaderNodeMapRange")
    hi.inputs["From Min"].default_value = 0.08
    hi.inputs["From Max"].default_value = 0.3
    hi.clamp = True
    nt.links.new(sep.outputs["Z"], hi.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(st.outputs["Result"], mul.inputs[0])
    nt.links.new(hi.outputs["Result"], mul.inputs[1])
    add = nt.nodes.new("ShaderNodeMix")
    add.data_type = "RGBA"
    add.blend_type = "ADD"
    add.inputs["Factor"].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], add.inputs["A"])
    comb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(mul.outputs["Value"], comb.inputs[0])
    nt.links.new(mul.outputs["Value"], comb.inputs[1])
    nt.links.new(mul.outputs["Value"], comb.inputs[2])
    nt.links.new(comb.outputs["Color"], add.inputs["B"])
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    nt.links.new(add.outputs["Result"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return w


# ------------------------------------------------------------------------------------------------ camera, lights
def camera(loc, target, lens=35, fstop=2.8, focus=None, name="cam"):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    cd.clip_end = 2000
    cam = link(bpy.data.objects.new(name, cd))
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cd.dof.use_dof = fstop is not None
    if fstop:
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = focus if focus else d.length
    bpy.context.scene.camera = cam
    return cam


def point(loc, color="#FFD9A0", power=60, radius=0.1, name="lamp"):
    ld = bpy.data.lights.new(name, "POINT")
    ld.color = hex_rgb(color)[:3]
    ld.energy = power
    ld.shadow_soft_size = radius
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = loc
    return ob


def area(loc, target, color="#9AA0E0", power=200, size=8, name="area"):
    ld = bpy.data.lights.new(name, "AREA")
    ld.color = hex_rgb(color)[:3]
    ld.energy = power
    ld.size = size
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def sun(direction, color="#8C94D8", strength=0.4, angle=2.0, name="moon"):
    ld = bpy.data.lights.new(name, "SUN")
    ld.color = hex_rgb(color)[:3]
    ld.energy = strength
    ld.angle = math.radians(angle)
    ob = link(bpy.data.objects.new(name, ld))
    ob.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    return ob


# ------------------------------------------------------------------------------------------------ text
def lit_text(body, loc, size, mat, font="cormorant-garamond-latin-600-normal.ttf", extrude=0.03, bevel=0.008,
             face=(0, 0, 0), align="CENTER", spacing=1.0, name="text"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(str(FONTS / font), check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = 2
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.space_character = spacing
    cu.resolution_u = 6
    ob = link(bpy.data.objects.new(name, cu))
    ob.data.materials.append(mat)
    ob.location = loc
    ob.rotation_euler = face
    return ob


def face_camera(ob, cam_loc):
    """Stand a text object up and turn it toward the camera (text faces local +Z; after X 90 it faces -Y)."""
    d = Vector(cam_loc) - ob.location
    ob.rotation_euler = (math.radians(90), 0, math.atan2(d.x, -d.y))


# ------------------------------------------------------------------------------------------------ flowers, petals
def petal_mesh(name="petal"):
    """A small cupped petal (one mesh, instanced many times)."""
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]
    verts, faces = [], []
    nu, nv = 6, 4
    for j in range(nv + 1):
        v = j / nv
        for i in range(nu + 1):
            u = i / nu - 0.5
            w = math.sin(math.pi * v) * (0.55 + 0.45 * v) * 0.5
            x = u * w * 2
            y = v
            z = (u * u) * 0.35 + 0.08 * math.sin(math.pi * v)
            verts.append((x * 0.5, y * 0.6, z * 0.4))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    return me


def carnation(loc, scale, mats, rng, stem_mat=None, open_=1.0):
    """A ruffled carnation head: rings of cupped petals, plus a short stem."""
    pm = petal_mesh()
    if len(pm.materials) == 0:
        pm.materials.append(mats[0])
    obs = []
    m = rng.choice(mats)
    rings = [(10, 0.15, 70), (8, 0.11, 45), (6, 0.06, 20)]
    for k, (n, r, tilt) in enumerate(rings):
        for i in range(n):
            ob = link(bpy.data.objects.new("pet", pm))
            a = 2 * math.pi * i / n + rng.uniform(-0.2, 0.2) + k * 0.4
            ob.location = (loc[0] + math.cos(a) * r * scale, loc[1] + math.sin(a) * r * scale,
                           loc[2] + (0.02 * k) * scale)
            t = math.radians(tilt * open_ + rng.uniform(-10, 10))
            ob.rotation_mode = "ZXY"
            ob.rotation_euler = (t, rng.uniform(-0.3, 0.3), a - math.pi / 2)
            s = scale * rng.uniform(0.8, 1.15) * (0.55 + 0.15 * (2 - k))
            ob.scale = (s, s, s)
            ob.material_slots[0].link = "OBJECT"
            ob.material_slots[0].material = m
            obs.append(ob)
    if stem_mat:
        st = box("stem", (0.012 * scale * 10, 0.012 * scale * 10, 0.25 * scale * 2),
                 (loc[0], loc[1], loc[2] - 0.25 * scale), stem_mat)
        obs.append(st)
    return obs


def scatter_petals(n, center, spread, mats, rng, size=(0.05, 0.11), name="drift"):
    pm = petal_mesh()
    if len(pm.materials) == 0:
        pm.materials.append(mats[0])
    out = []
    for i in range(n):
        ob = link(bpy.data.objects.new(name, pm))
        ob.material_slots[0].link = "OBJECT"
        ob.material_slots[0].material = rng.choice(mats)
        ob.location = (center[0] + rng.uniform(-1, 1) * spread[0], center[1] + rng.uniform(-1, 1) * spread[1],
                       center[2] + rng.uniform(-1, 1) * spread[2])
        ob.rotation_euler = (rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.uniform(0, 6.3))
        s = rng.uniform(*size)
        ob.scale = (s, s, s)
        out.append(ob)
    return out


# ------------------------------------------------------------------------------------------------ houses
class HouseMats:
    def __init__(self):
        self.walls = [principled("plaster_cream", "#C9B79C", 0.85, noise=0.18, noise_scale=3, bump=0.15),
                      principled("plaster_rose", "#B89A93", 0.85, noise=0.18, noise_scale=3, bump=0.15),
                      principled("plaster_sage", "#A8AE98", 0.85, noise=0.18, noise_scale=3, bump=0.15),
                      principled("plaster_blue", "#9EA4B8", 0.85, noise=0.18, noise_scale=3, bump=0.15)]
        self.roof = [principled("roof_clay", "#6E3A33", 0.7, noise=0.3, noise_scale=8, bump=0.35, bump_scale=40),
                     principled("roof_slate", "#3D3E52", 0.6, noise=0.25, noise_scale=8, bump=0.35, bump_scale=40)]
        self.wood = principled("wood", "#4A3528", 0.6, noise=0.25, noise_scale=20, bump=0.2)
        self.trim = principled("trim", "#E8E0D2", 0.5)
        self.glass_dark = principled("glass_dark", "#10122A", 0.08, metal=0.2)
        self.lit = window_glow("window_lit", "#FFE2B0", 7.0)
        self.lit_soft = window_glow("window_soft", "#FFD39A", 3.5)
        self.stone = principled("stone", "#5A5560", 0.9, noise=0.3, bump=0.4, bump_scale=12)
        self.leaf = principled("leaf", "#4E8A52", 0.6, sss=0.2)
        self.flowers = [principled("carn_coral", "#F7686F", 0.45, sss=0.35),
                        principled("carn_rose", "#F4A7B9", 0.45, sss=0.35),
                        principled("carn_cream", "#FFF4E4", 0.45, sss=0.35)]


def house(m, x, y, w, d, h, roof_h, rot, rng, lit=(), name="house", flowers=True, lamp_power=40.0):
    """A small cottage. Front faces -Y in local space (toward the lane). lit: indexes of windows lit."""
    grp = []
    wall = rng.choice(m.walls)
    roof = rng.choice(m.roof)
    R = Matrix.Rotation(rot, 4, "Z")
    T = Matrix.Translation((x, y, 0))
    M = T @ R

    def place(ob):
        ob.matrix_basis = M @ ob.matrix_basis
        grp.append(ob)
        return ob

    place(box(name + "_body", (w, d, h), (0, 0, h / 2), wall, bevel=0.03))
    place(box(name + "_plinth", (w + 0.08, d + 0.08, 0.35), (0, 0, 0.175), m.stone, bevel=0.02))
    # gabled roof (prism along x) with overhang
    ov = 0.3
    hw, hd = w / 2 + ov, d / 2 + ov
    v = [(-hw, -hd, h), (hw, -hd, h), (hw, hd, h), (-hw, hd, h), (-hw, 0, h + roof_h), (hw, 0, h + roof_h)]
    f = [(0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    rf = mesh_obj(name + "_roof", v, f, roof)
    sol = rf.modifiers.new("solid", "SOLIDIFY")
    sol.thickness = 0.12
    place(rf)
    # gable wall triangles
    g = [(-w / 2, -d / 2, h), (-w / 2, d / 2, h), (-w / 2, 0, h + roof_h * (d / 2) / hd)]
    place(mesh_obj(name + "_gable1", g, [(0, 1, 2)], wall))
    g2 = [(w / 2, d / 2, h), (w / 2, -d / 2, h), (w / 2, 0, h + roof_h * (d / 2) / hd)]
    place(mesh_obj(name + "_gable2", g2, [(0, 1, 2)], wall))
    # chimney
    cx = rng.uniform(-w / 3, w / 3)
    place(box(name + "_chim", (0.45, 0.45, roof_h + 0.6), (cx, d / 5, h + roof_h * 0.6), m.stone, bevel=0.02))
    # door
    dx = rng.choice([-1, 1]) * w * 0.28
    place(box(name + "_door", (0.8, 0.08, 1.75), (dx, -d / 2 - 0.02, 0.35 + 0.875), m.wood, bevel=0.01))
    place(box(name + "_step", (1.1, 0.5, 0.18), (dx, -d / 2 - 0.25, 0.09), m.stone))
    # windows on the front: ground floor (not where the door is) and upper floor
    slots = []
    for wx in (-w * 0.28, w * 0.28):
        if abs(wx - dx) > 0.5:
            slots.append((wx, 1.35))
    for wx in (-w * 0.25, w * 0.25) if w > 4 else (0.0,):
        if h > 3.4:
            slots.append((wx, h - 1.05))
    lamps = []
    for k, (wx, wz) in enumerate(slots):
        on = k in lit
        ww, wh = 0.95, 1.15
        pane = box(name + f"_pane{k}", (ww, 0.04, wh), (wx, -d / 2 - 0.02, wz),
                   m.lit if on else m.glass_dark)
        place(pane)
        # frame and cross bars
        t = 0.07
        for (sx, sz, px, pz) in [(ww + 2 * t, t, 0, wh / 2 + t / 2), (ww + 2 * t, t, 0, -wh / 2 - t / 2),
                                 (t, wh, -ww / 2 - t / 2, 0), (t, wh, ww / 2 + t / 2, 0),
                                 (t * 0.6, wh, 0, 0), (ww, t * 0.6, 0, 0.1)]:
            place(box(name + "_fr", (sx, 0.1, sz), (wx + px, -d / 2 - 0.06, wz + pz), m.trim))
        place(box(name + "_sill", (ww + 0.3, 0.22, 0.07), (wx, -d / 2 - 0.1, wz - wh / 2 - t - 0.035), m.trim))
        if flowers and wz < 2.5:
            bx = place(box(name + "_flbox", (ww + 0.2, 0.3, 0.26), (wx, -d / 2 - 0.22, wz - wh / 2 - t - 0.2),
                           m.wood, bevel=0.015))
            for j in range(7):
                fx = wx + (j / 6 - 0.5) * (ww * 0.95)
                lp = (fx + rng.uniform(-0.04, 0.04), -d / 2 - 0.22 + rng.uniform(-0.08, 0.08),
                      wz - wh / 2 - t + rng.uniform(0.02, 0.16))
                heads = carnation(lp, rng.uniform(0.32, 0.42) if on else 0.24, m.flowers, rng,
                                  open_=1.0 if on else 0.35)
                for ob in heads:
                    place(ob)
                for q in range(2):
                    lf = box(name + "_lf", (0.025, 0.12, 0.02),
                             (lp[0] + rng.uniform(-0.06, 0.06), lp[1] + rng.uniform(-0.05, 0.05), lp[2] - 0.08),
                             m.leaf, rot=(rng.uniform(-0.6, 0.6), 0, rng.uniform(0, 3.14)))
                    place(lf)
        if on:
            sp = M @ Vector((wx, -d / 2 - 0.9, wz + 0.1))
            lamps.append(point(tuple(sp), "#FFD9A6", lamp_power, 0.5, name + "_spill"))
    return grp, lamps


# ------------------------------------------------------------------------------------------------ paper, objects
def paper_mat(name="paper", color="#F3E6CF", lines=True, glow=0.0):
    """Warm, slightly translucent paper; optional faint rows of handwriting-like strokes (no real text)."""
    mat = bpy.data.materials.new(name)
    nt, out = _nodes(mat)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = hex_rgb(color)
    b.inputs["Roughness"].default_value = 0.8
    b.inputs["Subsurface Weight"].default_value = 0.25
    b.inputs["Subsurface Radius"].default_value = (0.4, 0.3, 0.2)
    b.inputs["Transmission Weight"].default_value = 0.08
    if glow:
        b.inputs["Emission Color"].default_value = hex_rgb("#FFE2B0")
        b.inputs["Emission Strength"].default_value = glow
    tc = nt.nodes.new("ShaderNodeTexCoord")
    fib = nt.nodes.new("ShaderNodeTexNoise")
    fib.inputs["Scale"].default_value = 90
    fib.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["UV"], fib.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.08
    nt.links.new(fib.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if lines:
        # rows of strokes: a wave across v, broken up by noise along u, kept inside the page margins
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
        wv = nt.nodes.new("ShaderNodeMath")
        wv.operation = "MULTIPLY"
        wv.inputs[1].default_value = 22 * 2 * math.pi
        nt.links.new(sep.outputs["Y"], wv.inputs[0])
        sn = nt.nodes.new("ShaderNodeMath")
        sn.operation = "SINE"
        nt.links.new(wv.outputs["Value"], sn.inputs[0])
        row = nt.nodes.new("ShaderNodeMapRange")
        row.inputs["From Min"].default_value = 0.82
        row.inputs["From Max"].default_value = 0.97
        row.clamp = True
        nt.links.new(sn.outputs["Value"], row.inputs["Value"])
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 35
        nz.inputs["Detail"].default_value = 3
        nt.links.new(tc.outputs["UV"], nz.inputs["Vector"])
        br = nt.nodes.new("ShaderNodeMapRange")
        br.inputs["From Min"].default_value = 0.42
        br.inputs["From Max"].default_value = 0.5
        br.clamp = True
        nt.links.new(nz.outputs["Fac"], br.inputs["Value"])
        mx = nt.nodes.new("ShaderNodeMapRange")       # margins
        mx.inputs["From Min"].default_value = 0.1
        mx.inputs["From Max"].default_value = 0.13
        mx.clamp = True
        nt.links.new(sep.outputs["X"], mx.inputs["Value"])
        mx2 = nt.nodes.new("ShaderNodeMapRange")
        mx2.inputs["From Min"].default_value = 0.9
        mx2.inputs["From Max"].default_value = 0.87
        mx2.clamp = True
        nt.links.new(sep.outputs["X"], mx2.inputs["Value"])
        my = nt.nodes.new("ShaderNodeMapRange")
        my.inputs["From Min"].default_value = 0.88
        my.inputs["From Max"].default_value = 0.85
        my.clamp = True
        nt.links.new(sep.outputs["Y"], my.inputs["Value"])
        prod = row
        for other in (br, mx, mx2, my):
            m_ = nt.nodes.new("ShaderNodeMath")
            m_.operation = "MULTIPLY"
            nt.links.new(prod.outputs[0], m_.inputs[0])
            nt.links.new(other.outputs[0], m_.inputs[1])
            prod = m_
        ink = nt.nodes.new("ShaderNodeMix")
        ink.data_type = "RGBA"
        ink.inputs["A"].default_value = hex_rgb(color)
        ink.inputs["B"].default_value = hex_rgb("#5A4A6A")
        sc_ = nt.nodes.new("ShaderNodeMath")
        sc_.operation = "MULTIPLY"
        sc_.inputs[1].default_value = 0.7
        nt.links.new(prod.outputs[0], sc_.inputs[0])
        nt.links.new(sc_.outputs[0], ink.inputs["Factor"])
        nt.links.new(ink.outputs["Result"], b.inputs["Base Color"])
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    return mat


def sheet(name, w, h, loc, rot, mat, curl=0.0, wave=0.0, nx=24, ny=32, fold=None):
    """A sheet of paper (w x h) with UVs, gently curled; fold=(axis_v, angle) bends it along a crease at v."""
    verts, faces, uvs = [], [], []
    for j in range(ny + 1):
        v = j / ny
        for i in range(nx + 1):
            u = i / nx
            x = (u - 0.5) * w
            y = (v - 0.5) * h
            z = curl * (2 * u - 1) ** 2 * w * 0.5 + wave * math.sin(v * math.pi * 2.0 + u) * 0.01
            if fold and v > fold[0]:
                yy = (v - fold[0]) * h
                y0 = (fold[0] - 0.5) * h
                y = y0 + yy * math.cos(fold[1])
                z += yy * math.sin(fold[1])
            verts.append((x, y, z))
            uvs.append((u, v))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    ob = mesh_obj(name, verts, faces, mat, smooth=True)
    uvl = ob.data.uv_layers.new(name="UVMap")
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            uvl.data[li].uv = uvs[ob.data.loops[li].vertex_index]
    sol = ob.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.0015
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def lathe(name, profile, loc, mat, steps=48):
    """Turn a (r, z) profile round the Z axis: cups, vases, lamp bases."""
    verts, faces = [], []
    n = len(profile)
    for s in range(steps):
        a = 2 * math.pi * s / steps
        for r, z in profile:
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for s in range(steps):
        s2 = (s + 1) % steps
        for k in range(n - 1):
            faces.append((s * n + k, s2 * n + k, s2 * n + k + 1, s * n + k + 1))
    ob = mesh_obj(name, verts, faces, mat, smooth=True)
    ob.location = loc
    return ob


def crane(name, loc, rot, scale, mat, flap=0.4):
    """A folded paper bird: diamond body, two flat wings, neck and tail as sharp points."""
    v = [(0, -0.35, 0), (0, 0.35, 0), (0, 0, 0.12), (0, 0, -0.08),            # body diamond
         (-0.9, 0.05, 0.12 + flap * 0.6), (-0.15, 0.2, 0.08), (-0.15, -0.15, 0.08),   # left wing
         (0.9, 0.05, 0.12 + flap * 0.6), (0.15, 0.2, 0.08), (0.15, -0.15, 0.08),      # right wing
         (0, -0.85, 0.45), (0, -0.92, 0.38),                                    # neck and head
         (0, 0.8, 0.35)]                                                        # tail
    f = [(0, 2, 1), (0, 1, 3), (4, 5, 6), (7, 9, 8), (0, 10, 2), (0, 3, 10), (10, 11, 2), (1, 2, 12), (1, 12, 3)]
    ob = mesh_obj(name, v, f, mat)
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = (scale, scale, scale)
    return ob


def paper_carnation(loc, scale, mat, rng, layers=4, per=9, rot=(0, 0, 0)):
    """A folded-paper carnation: layers of crisp zigzag-edged petals."""
    verts, faces = [], []
    for L in range(layers):
        r0 = 0.25 + 0.75 * (1 - L / layers)
        tilt = 0.25 + 0.9 * (L / layers)
        n = per - L
        for i in range(n):
            a = 2 * math.pi * (i + 0.5 * L) / n + rng.uniform(-0.1, 0.1)
            base = len(verts)
            pts = [(0, 0)]
            for k in range(7):                       # serrated tip
                t = k / 6
                rr = r0 * (0.92 if k % 2 else 1.0)
                pts.append((rr, (t - 0.5) * 0.9 * r0))
            for (rr, side) in pts:
                ca, sa = math.cos(a), math.sin(a)
                x = rr * ca - side * sa
                y = rr * sa + side * ca
                z = rr * tilt * 0.6 + L * 0.06
                verts.append((x * scale, y * scale, z * scale))
            for k in range(1, 7):
                faces.append((base, base + k, base + k + 1))
    ob = mesh_obj("paper_carnation", verts, faces, mat)
    sol = ob.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.002
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def camera_plane(scene, camera, xy, depth):
    """Place a 3D point at a normalized screen coordinate and camera-axis depth."""
    bounds = [corner * (depth / -corner.z) for corner in camera.data.view_frame(scene=scene)]
    x0 = min(p.x for p in bounds)
    x1 = max(p.x for p in bounds)
    y0 = min(p.y for p in bounds)
    y1 = max(p.y for p in bounds)
    view = Vector((x0 + (x1 - x0) * xy[0], y0 + (y1 - y0) * xy[1], -depth))
    return camera.location + camera.rotation_euler.to_matrix() @ view
