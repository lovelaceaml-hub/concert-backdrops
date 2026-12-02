"""Song 6 in real 3D (Blender, Cycles on CPU): "Where a Mother's Love Reaches" (2026-12-02).

Anthony's quality standard (2026-12-02): real modelled geometry, materials, lighting, depth of field, volumetric
atmosphere and particles, a real moving 3D camera; the expressions as lit words inside the scene; no flat drawing.

The scene: a hillside village of real cottages on a warm cream morning, with mist in the hollows and sun shafts
through it. Love begins at one cottage window where a carnation stands on the sill; its light spreads door to door;
carnations and blossoms fill the lanes; the three words (Concession, Consideration, Respect) hang as lit letters in
the air where the story calls for them; at the end the light rises to the heart that holds the globe.

Usage (background, no window):
    blender -b --factory-startup -P tools/s06_blender/build.py -- --still 1 --out out.png [--res 1920 --samples 96]
Stills: 1 the first window at dawn-morning, 2 Concession over the lane bridge, 3 the valley rising to the emblem.
"""
import argparse
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONT = os.path.join(ROOT, "fonts", "cormorant-garamond-latin-600-italic.ttf")
FONT_LABEL = os.path.join(ROOT, "fonts", "jost-latin-400-normal.ttf")
COL = dict(concession="#62B2FA", consideration="#EE62A6", respect="#667AF6", respect_glow="#97A5FA",
           coral="#F2846E", rose="#EE7FA4", blush="#F7D6C8", gold="#F6C75A", leaf="#7FB069", lav="#A9B6E8",
           cream="#F7ECD9", roof="#C9705A", heart_gold="#F2A93B", heart_rose="#E4586E")


def hexrgb(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(x ** 2.2 for x in c) + (a,)


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--still", type=int, default=1)
    p.add_argument("--out", default="/tmp/s06.png")
    p.add_argument("--res", type=int, default=960)
    p.add_argument("--samples", type=int, default=48)
    return p.parse_args(a)


# ------------------------------------------------------------------------------------------------ helpers
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, color, rough=0.6, sss=0.0, emit=None, strength=0.0, alpha=1.0, transmission=0.0, sheen=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb(color) if isinstance(color, str) else color
    b.inputs["Roughness"].default_value = rough
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.4, 0.2, 0.15)
        b.inputs["Subsurface Scale"].default_value = 0.02
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    if transmission:
        b.inputs["Transmission Weight"].default_value = transmission
    if emit:
        b.inputs["Emission Color"].default_value = hexrgb(emit) if isinstance(emit, str) else emit
        b.inputs["Emission Strength"].default_value = strength
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
    return m


def noise_bump(m, scale=40.0, strength=0.15, mix_color=None):
    """Adds a fine noise bump (and an optional colour variation) to a Principled material."""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    if mix_color:
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = hexrgb(mix_color[0])
        ramp.color_ramp.elements[1].color = hexrgb(mix_color[1])
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def tiles(m, rng):
    """Roof tiles: rows of tiles as a wave-texture bump and a slight colour variation per row."""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    coord = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 9.0
    wave.inputs["Distortion"].default_value = 0.6
    nt.links.new(coord.outputs["Object"], wave.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = hexrgb(rng.choice(["#A9533F", "#B4604A", "#9E5A48"]))
    ramp.color_ramp.elements[1].color = hexrgb(rng.choice(["#D9826A", "#CF7A5E", "#D68B70"]))
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def obj_from_bm(name, bm, material=None, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if material:
        ob.data.materials.append(material)
    return ob


def terrain_h(x, y):
    """The hillside: rising away from the camera (toward +y), with soft rolls."""
    return 0.035 * max(y, 0.0) + 0.6 * math.sin(0.07 * x) * min(max(y / 30.0, 0), 1) + 0.25 * math.sin(0.11 * y + 0.5 * x * 0.1)


# ------------------------------------------------------------------------------------------------ world
def world(sun_el=12.0, sun_az=200.0, haze=0.012, warm=1.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    try:
        sky.sky_type = "NISHITA"
    except Exception:
        pass
    for attr, val in (("sun_elevation", math.radians(sun_el)), ("sun_rotation", math.radians(sun_az)),
                      ("altitude", 300.0), ("air_density", 1.2), ("dust_density", 2.5), ("ozone_density", 1.0),
                      ("sun_intensity", 0.6)):
        if hasattr(sky, attr):
            setattr(sky, attr, val)
    # a warm cream wash over the physical sky
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[0].default_value = 0.32 * warm
    nt.links.new(sky.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = hexrgb("#F3D9B8")
    nt.links.new(mix.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.2
    # haze in the air over the village (a bounded volume, so the sky beyond stays bright): sun shafts and mist
    # (skipped with haze=0: the film leaves it out, it costs a lot of render time for little change)
    if haze <= 0:
        return _sun(sc, sun_el, sun_az)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 70, 4))
    box = bpy.context.object
    box.name = "Haze"
    box.scale = (260, 160, 8)
    vm = bpy.data.materials.new("HazeM")
    vm.use_nodes = True
    vnt = vm.node_tree
    vnt.nodes.remove(vnt.nodes["Principled BSDF"])
    vol = vnt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = haze * 0.3
    vol.inputs["Color"].default_value = hexrgb("#FFF3E2")
    vol.inputs["Anisotropy"].default_value = 0.6
    vnt.links.new(vol.outputs["Volume"], vnt.nodes["Material Output"].inputs["Volume"])
    box.data.materials.append(vm)
    return _sun(sc, sun_el, sun_az)


def _sun(sc, sun_el, sun_az):
    sd = bpy.data.lights.new("Sun", "SUN")
    sd.energy = 5.5
    sd.color = hexrgb("#FFE6C4")[:3]
    sd.angle = math.radians(1.5)
    sun = bpy.data.objects.new("Sun", sd)
    sc.collection.objects.link(sun)
    sun.rotation_euler = Euler((math.radians(90 - sun_el), 0.0, math.radians(sun_az)), "XYZ")
    return sun


def ground():
    bm = bmesh.new()
    n, size = 240, 900.0
    verts = {}
    for i in range(n):
        for j in range(n):
            u, v = i / (n - 1), j / (n - 1)
            x = (u - 0.5) * size
            y = -20.0 + (v ** 1.6) * size
            verts[i, j] = bm.verts.new((x, y, terrain_h(x, y)))
    for i in range(n - 1):
        for j in range(n - 1):
            bm.faces.new((verts[i, j], verts[i + 1, j], verts[i + 1, j + 1], verts[i, j + 1]))
    m = noise_bump(mat("Meadow", "#5F9A3E", rough=0.9), scale=6.0, strength=0.25,
                   mix_color=("#4E8A33", "#86B85A"))
    return obj_from_bm("Ground", bm, m)


def lawn(x0, x1, y0, y1, count=120000, length=0.12, seed=2):
    """Real grass blades (hair) over a patch of the hillside near the camera."""
    bm = bmesh.new()
    nx, ny = 60, 60
    vv = {}
    for i in range(nx):
        for j in range(ny):
            x = x0 + (x1 - x0) * i / (nx - 1)
            y = y0 + (y1 - y0) * j / (ny - 1)
            vv[i, j] = bm.verts.new((x, y, terrain_h(x, y) + 0.005))
    for i in range(nx - 1):
        for j in range(ny - 1):
            bm.faces.new((vv[i, j], vv[i + 1, j], vv[i + 1, j + 1], vv[i, j + 1]))
    grass = noise_bump(mat("Grass", "#5E9A3C", rough=0.7, sss=0.2), scale=3.0, strength=0.0,
                       mix_color=("#4A8530", "#9BC468"))
    ob = obj_from_bm("Lawn", bm, grass)
    # one tapered, slightly bent blade, instanced as hair particles (short, upright, varied)
    bb = bmesh.new()
    pts = [(0, -0.006, 0), (0, 0.006, 0), (0.5, 0.004, 0.004), (0.5, -0.003, 0.006), (1.0, 0.0, 0.02)]  # along +X (the particle axis)
    vs = [bb.verts.new(q) for q in pts]
    bb.faces.new((vs[0], vs[1], vs[2], vs[3]))
    bb.faces.new((vs[3], vs[2], vs[4]))
    blade = obj_from_bm("Blade", bb, grass, smooth=False)
    blade.hide_render = True
    ps = ob.modifiers.new("hair", "PARTICLE_SYSTEM").particle_system
    st = ps.settings
    st.type = "HAIR"
    st.count = count
    st.hair_length = 1.0
    st.render_type = "OBJECT"
    st.instance_object = blade
    st.particle_size = length
    st.size_random = 0.6
    st.use_rotations = True
    st.rotation_mode = "NOR"
    st.phase_factor_random = 2.0
    st.rotation_factor_random = 0.12
    ps.seed = seed
    return ob


# ------------------------------------------------------------------------------------------------ cottages
def cottage(x, y, rot, scale=1.0, lit=True, seed=0):
    rng = random.Random(seed)
    z = terrain_h(x, y)
    w, d, h = 3.2 * scale, 2.6 * scale, 2.2 * scale
    parts = []
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, h / 2))
    body = bpy.context.object
    body.scale = (w, d, h)
    bev = body.modifiers.new("b", "BEVEL")
    bev.width = 0.04 * scale
    bev.segments = 2
    plaster = noise_bump(mat("Plaster%d" % seed, COL["cream"], rough=0.85), scale=18.0, strength=0.1,
                         mix_color=("#EADBC2", "#FAF1E2"))
    body.data.materials.append(plaster)
    parts.append(body)
    # gable roof
    bm = bmesh.new()
    o = 0.25 * scale
    a = [bm.verts.new(v) for v in ((-w / 2 - o, -d / 2 - o, h), (w / 2 + o, -d / 2 - o, h), (w / 2 + o, 0, h + 1.3 * scale),
                                   (-w / 2 - o, 0, h + 1.3 * scale), (-w / 2 - o, d / 2 + o, h), (w / 2 + o, d / 2 + o, h))]
    bm.faces.new((a[0], a[1], a[2], a[3]))
    bm.faces.new((a[3], a[2], a[5], a[4]))
    bm.faces.new((a[0], a[3], a[4]))
    bm.faces.new((a[1], a[5], a[2]))
    roofm = tiles(mat("Roof%d" % seed, COL["roof"], rough=0.7), rng)
    roof = obj_from_bm("Roof%d" % seed, bm, roofm, smooth=False)
    sol = roof.modifiers.new("s", "SOLIDIFY")
    sol.thickness = 0.12 * scale
    parts.append(roof)
    # chimney
    bpy.ops.mesh.primitive_cube_add(size=1, location=(w * 0.25, d * 0.15, h + 1.2 * scale))
    ch = bpy.context.object
    ch.scale = (0.35 * scale, 0.35 * scale, 1.0 * scale)
    ch.data.materials.append(plaster)
    parts.append(ch)
    # windows (warm when lit) with wooden frames, and a door
    glow = mat("Win%d" % seed, "#2A2622", rough=0.2, emit="#FFC77A", strength=22.0 if lit else 0.0)
    frame = mat("Frame%d" % seed, "#6E5340", rough=0.6)
    shutter = mat("Shutter%d" % seed, rng.choice(["#8FA98A", "#7E9DB4", "#B7A27A", "#9A8FB0"]), rough=0.55)
    for wx in (-0.27 * w, 0.27 * w):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(wx, -d / 2 - 0.01, h * 0.55), rotation=(math.pi / 2, 0, 0))
        pane = bpy.context.object
        pane.scale = (0.55 * scale, 0.6 * scale, 1)
        pane.data.materials.append(glow)
        parts.append(pane)
        # the window's wooden cross and frame, and a shutter each side
        for (sx_, sz_, ww_, hh_) in ((0, 0, 0.04, 0.62), (0, 0, 0.57, 0.04), (-0.285, 0, 0.035, 0.64),
                                     (0.285, 0, 0.035, 0.64), (0, 0.31, 0.6, 0.035)):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(wx + sx_ * scale, -d / 2 - 0.03, h * 0.55 + sz_ * scale))
            bar = bpy.context.object
            bar.scale = (ww_ * scale, 0.04, hh_ * scale)
            bar.data.materials.append(frame)
            parts.append(bar)
        for side in (-1, 1):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(wx + side * 0.46 * scale, -d / 2 - 0.03, h * 0.55))
            sh = bpy.context.object
            sh.scale = (0.3 * scale, 0.04, 0.66 * scale)
            sh.data.materials.append(shutter)
            parts.append(sh)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(wx, -d / 2 - 0.02, h * 0.55 - 0.33 * scale))
        sill = bpy.context.object
        sill.scale = (0.7 * scale, 0.14 * scale, 0.05 * scale)
        sill.data.materials.append(frame)
        parts.append(sill)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -d / 2 - 0.01, 0.55 * scale), rotation=(math.pi / 2, 0, 0))
    door = bpy.context.object
    door.scale = (0.6 * scale, 1.1 * scale, 1)
    door.data.materials.append(mat("Door%d" % seed, "#8A5A3C", rough=0.5))
    parts.append(door)
    # group under an empty at the place
    root = bpy.data.objects.new("Cottage%d" % seed, None)
    bpy.context.scene.collection.objects.link(root)
    for p in parts:
        p.parent = root
    root.location = (x, y, z - 0.05)
    root.rotation_euler = (0, 0, rot)
    if lit:
        lp = bpy.data.lights.new("Glow%d" % seed, "POINT")
        lp.energy = 60.0 * scale
        lp.color = hexrgb("#FFC07A")[:3]
        lp.shadow_soft_size = 0.5
        lo = bpy.data.objects.new("Glow%d" % seed, lp)
        bpy.context.scene.collection.objects.link(lo)
        lo.parent = root
        lo.location = (0, -d / 2 - 0.8, h * 0.55)
    return root


# ------------------------------------------------------------------------------------------------ flowers
def carnation_mesh(name, color, r=0.12, rings=4, seed=1):
    """A frilled carnation head: rings of ruffled petals, each a small curved fan with a toothed edge."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for ring in range(rings):
        np_ = 9 + ring * 3
        rr = r * (0.35 + 0.65 * (ring + 1) / rings)
        tilt = math.radians(70 - ring * 14)
        for k in range(np_):
            ang = 2 * math.pi * k / np_ + rng.random() * 0.4 + ring * 0.3
            cols = 7
            rows = 4
            grid = []
            for i in range(rows):
                row = []
                for j in range(cols):
                    s = i / (rows - 1)
                    t = (j / (cols - 1) - 0.5)
                    edge = 1.0 + (0.12 * math.sin(j * 2.6 + k) if i == rows - 1 else 0.0)
                    L = rr * s * edge
                    wdt = t * rr * 0.75 * (0.3 + s)
                    # petal in local frame: out along u, width along v, curling up with tilt and ruffle
                    lu = L * math.cos(tilt * s)
                    lz = L * math.sin(tilt * s) + 0.012 * math.sin(9 * t + 5 * s + k) * s
                    x = lu * math.cos(ang) - wdt * math.sin(ang)
                    y = lu * math.sin(ang) + wdt * math.cos(ang)
                    row.append(bm.verts.new((x, y, lz + ring * 0.006)))
                grid.append(row)
            for i in range(rows - 1):
                for j in range(cols - 1):
                    bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    m = mat(name + "M", color, rough=0.55, sss=0.35, sheen=0.5)
    ob = obj_from_bm(name, bm, m)
    so = ob.modifiers.new("s", "SOLIDIFY")
    so.thickness = 0.002
    return ob


def stem(name, height=0.45):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=height, vertices=8, location=(0, 0, -height / 2))
    s = bpy.context.object
    s.name = name
    s.data.materials.append(mat(name + "M", COL["leaf"], rough=0.5))
    return s


def flower_proto(name, color, seed):
    """A complete carnation (head on a stem) as one object to scatter."""
    head = carnation_mesh(name + "Head", color, seed=seed)
    head.location = (0, 0, 0.45)
    st = stem(name + "Stem")
    st.location = (0, 0, 0.45 / 2 * 0 + 0.22)
    bpy.ops.object.select_all(action="DESELECT")
    head.select_set(True)
    st.select_set(True)
    bpy.context.view_layer.objects.active = head
    for o in (head,):
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier="s")
    bpy.ops.object.join()
    head.name = name
    return head


def scatter(protos, center, radius, n, seed=3, scale=(0.8, 1.3), avoid=None):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        a = rng.random() * 2 * math.pi
        r = radius * math.sqrt(rng.random())
        x, y = center[0] + r * math.cos(a), center[1] + r * math.sin(a)
        if avoid and any(math.hypot(x - ax, y - ay) < ar for ax, ay, ar in avoid):
            continue
        p = protos[rng.randrange(len(protos))]
        ob = bpy.data.objects.new(p.name + "_i%d" % i, p.data)
        bpy.context.scene.collection.objects.link(ob)
        s = rng.uniform(*scale)
        ob.scale = (s, s, s)
        ob.location = (x, y, terrain_h(x, y) + 0.4 * s)
        ob.rotation_euler = (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.random() * 6.28)
        out.append(ob)
    return out


def petals(n, box, seed=5):
    """Drifting petals in the air (real thin curved shapes, in the campaign's colours)."""
    rng = random.Random(seed)
    protos = []
    for k, c in enumerate((COL["coral"], COL["rose"], COL["blush"], COL["gold"])):
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, segments=10, radius=0.035)
        for v in bm.verts:
            v.co.x *= 1.0
            v.co.y *= 0.6
            v.co.z = 0.01 * (v.co.x * 30) ** 2
        protos.append(obj_from_bm("Petal%d" % k, bm, mat("PetalM%d" % k, c, rough=0.5, sss=0.4)))
    for p in protos:
        p.hide_render = True
        p.hide_viewport = True
    for i in range(n):
        p = protos[rng.randrange(4)]
        ob = bpy.data.objects.new("pt%d" % i, p.data)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = (rng.uniform(box[0][0], box[1][0]), rng.uniform(box[0][1], box[1][1]),
                       rng.uniform(box[0][2], box[1][2]))
        ob.rotation_euler = (rng.random() * 6, rng.random() * 6, rng.random() * 6)
        s = rng.uniform(0.7, 1.4)
        ob.scale = (s, s, s)


def motes(n, box, seed=6, strength=8.0):
    rng = random.Random(seed)
    m = mat("Mote", "#FFF2D6", emit="#FFE2A8", strength=strength)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.005, subdivisions=1)
    proto = bpy.context.object
    proto.data.materials.append(m)
    proto.hide_render = True
    for i in range(n):
        ob = bpy.data.objects.new("mote%d" % i, proto.data)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = (rng.uniform(box[0][0], box[1][0]), rng.uniform(box[0][1], box[1][1]),
                       rng.uniform(box[0][2], box[1][2]))


# ------------------------------------------------------------------------------------------------ words
def lit_words(label, phrase, colour, glow, loc, rot, size=0.5, label_size=0.16, strength=3.0):
    """An expression as lit letters standing in the scene: the label in spaced capitals, the phrase in italic serif,
    glowing in the expression's colour (real 3D text with a little depth)."""
    out = []
    for txt, font, sz, dz in ((label.upper(), FONT_LABEL, label_size, size * 0.95), (phrase, FONT, size, 0.0)):
        cu = bpy.data.curves.new(txt[:10], "FONT")
        cu.body = txt
        cu.font = bpy.data.fonts.load(font, check_existing=True)
        cu.size = sz
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.extrude = 0.01 * sz
        cu.space_character = 1.35 if font == FONT_LABEL else 1.0
        ob = bpy.data.objects.new(txt[:10], cu)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = Vector(loc) + Vector((0, 0, dz))
        ob.rotation_euler = rot
        c = hexrgb(colour)
        m = mat("Word" + txt[:6], (c[0] ** 1.8, c[1] ** 1.8, c[2] ** 1.8, 1.0), rough=0.35, emit=glow, strength=strength * 0.08)
        ob.data.materials.append(m)
        ob.visible_shadow = False
        out.append(ob)
    # a soft light of the word's colour on the scene around it
    lp = bpy.data.lights.new("WordLight", "POINT")
    lp.energy = 150.0
    lp.color = hexrgb(glow)[:3]
    lp.shadow_soft_size = 1.5
    lo = bpy.data.objects.new("WordLight", lp)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = Vector(loc) + Vector((0, -0.6, 0.2))
    return out


# ------------------------------------------------------------------------------------------------ emblem
def heart_curve(name, cx, cz, size, colour, y, depth=0.12, strength=1.5):
    """A heart (the emblem's two overlapping hearts) as an extruded curve standing upright."""
    pts = []
    for k in range(64):
        t = 2 * math.pi * k / 64
        x = 16 * math.sin(t) ** 3
        z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x / 17.0 * size, cz + z / 17.0 * size))
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = depth
    cu.bevel_depth = depth * 0.4
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, (x, z) in zip(sp.points, pts):
        p.co = (x, z, 0, 1)
    sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_euler = (math.pi / 2, 0, 0)
    ob.location = (0, y, 0)
    ob.data.materials.append(mat(name + "M", colour, rough=0.35, sss=0.2, emit=colour, strength=strength * 0.25))
    return ob


def globe(loc, r):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=64, ring_count=32, location=loc)
    g = bpy.context.object
    bpy.ops.object.shade_smooth()
    m = mat("Globe", "#4D8FC4", rough=0.35, emit="#9FD0F2", strength=0.6)
    nt = m.node_tree
    img = os.path.join(ROOT, "assets", "p3d", "brand", "land_2048.png")
    if os.path.exists(img):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(img)
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = hexrgb("#4D8FC4")
        mix.inputs[7].default_value = hexrgb("#9CCB7A")
        nt.links.new(tex.outputs["Color"], mix.inputs[0])
        nt.links.new(mix.outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"])
    g.data.materials.append(m)
    # the grid of the emblem's globe: thin glowing rings
    gm = mat("Grid", "#FFFFFF", emit="#FFF6E6", strength=3.0)
    for k in range(-2, 3):
        lat = k * math.radians(28)
        bpy.ops.mesh.primitive_torus_add(major_radius=r * math.cos(lat) * 1.005, minor_radius=r * 0.012,
                                         location=(loc[0], loc[1], loc[2] + r * math.sin(lat)))
        bpy.context.object.data.materials.append(gm)
    for k in range(4):
        bpy.ops.mesh.primitive_torus_add(major_radius=r * 1.005, minor_radius=r * 0.012, location=loc,
                                         rotation=(math.pi / 2, 0, k * math.pi / 4))
        bpy.context.object.data.materials.append(gm)
    return g


# ------------------------------------------------------------------------------------------------ camera
def camera(loc, target, lens=40.0, focus=None, fstop=2.8):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cam = bpy.data.objects.new("Cam", cd)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if focus is not None:
        cd.dof.use_dof = True
        cd.dof.focus_distance = focus
        cd.dof.aperture_fstop = fstop
    bpy.context.scene.camera = cam
    return cam


def render_setup(res, samples, out):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.volume_bounces = 1
    sc.cycles.volume_step_rate = 4.0
    sc.render.resolution_x = res
    sc.render.resolution_y = res * 9 // 16
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    try:                                   # (the enum is not listed in background mode; set it directly)
        sc.view_settings.look = "AgX - Punchy"
    except TypeError:
        pass
    sc.view_settings.exposure = -0.35
    sc.render.filepath = out
    sc.render.image_settings.file_format = "PNG"


# ------------------------------------------------------------------------------------------------ stills
def village(seed=11, n=26, lit_radius=1e9, first=(0.0, 4.0), keep_clear=()):
    rng = random.Random(seed)
    places = [first]
    tries = 0
    while len(places) < n and tries < 5000:
        tries += 1
        x, y = rng.uniform(-28, 28), rng.uniform(8, 70)
        if any(math.hypot(x - a, y - b) < r for a, b, r in keep_clear):
            continue
        if all(math.hypot(x - a, y - b) > 6.5 for a, b in places):
            places.append((x, y))
    for i, (x, y) in enumerate(places):
        d = math.hypot(x - first[0], y - first[1])
        rot = 0.0 if i == 0 else rng.uniform(-0.4, 0.4) + math.atan2(-x, -y + 30) * 0.3
        cottage(x, y, rot, scale=1.0 if i else 1.05, lit=d <= lit_radius, seed=i)
    # round trees among the houses
    for k in range(int(n * 0.7)):
        x, y = rng.uniform(-32, 32), rng.uniform(6, 75)
        if any(math.hypot(x - a, y - b) < 3.5 for a, b in places) or any(
                math.hypot(x - a, y - b) < r for a, b, r in keep_clear):
            continue
        tree(x, y, rng.uniform(0.8, 1.4), seed=100 + k, blossom=rng.random() < 0.4)
    return places


def tree(x, y, s, seed=0, blossom=False):
    """A round tree: a trunk and a full crown of displaced leaves (pink blossom on some)."""
    z = terrain_h(x, y)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.14 * s, depth=2.2 * s, vertices=10, location=(x, y, z + 1.1 * s))
    bpy.context.object.data.materials.append(_TRUNK())
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1.5 * s, subdivisions=4, location=(x, y, z + 2.9 * s))
    crown = bpy.context.object
    tex = bpy.data.textures.new("crown%d" % seed, "CLOUDS")
    tex.noise_scale = 0.6
    dsp = crown.modifiers.new("d", "DISPLACE")
    dsp.texture = tex
    dsp.strength = 0.7 * s
    crown.scale = (1.0, 1.0, 0.85)
    bpy.ops.object.shade_smooth()
    crown.data.materials.append(_LEAVES(blossom))


_CACHE = {}


def _TRUNK():
    if "trunk" not in _CACHE:
        _CACHE["trunk"] = noise_bump(mat("Trunk", "#6E5240", rough=0.8), scale=30, strength=0.4)
    return _CACHE["trunk"]


def _LEAVES(blossom):
    k = "blossom" if blossom else "leaves"
    if k not in _CACHE:
        if blossom:
            _CACHE[k] = noise_bump(mat("Blossom", "#F4C3CF", rough=0.6, sss=0.4, sheen=0.4), scale=8, strength=0.8,
                                   mix_color=("#EFA9BC", "#FBE2E6"))
        else:
            _CACHE[k] = noise_bump(mat("Leaves", "#6F9F55", rough=0.7, sss=0.3), scale=8, strength=0.8,
                                   mix_color=("#5E8E48", "#9CC277"))
    return _CACHE[k]


def still_1(a):
    """The first window: a carnation on the sill of a warm cottage window, morning light and mist, the village
    in soft focus behind."""
    world(sun_el=9.0, sun_az=215.0, haze=0.006)
    ground()
    lawn(-6, 9, -3, 9, count=90000, length=0.14)
    village(lit_radius=0.5, keep_clear=((-6.0, 12.0, 6.0),))
    protos = [flower_proto("CarnA", COL["coral"], 1), flower_proto("CarnB", COL["rose"], 2),
              flower_proto("CarnC", COL["blush"], 3)]
    for p in protos:
        p.hide_render = True
    # the first cottage is at (0, 4), facing the camera (-y): a window box of carnations on its right sill
    w, d, h = 3.2 * 1.05, 2.6 * 1.05, 2.2 * 1.05
    sx, sy, sz = 0.27 * w, 4.0 - d / 2 - 0.12, terrain_h(0, 4.0) - 0.05 + h * 0.55 - 0.33 * 1.05 + 0.03
    bpy.ops.mesh.primitive_cube_add(size=1, location=(sx, sy, sz + 0.07))
    box = bpy.context.object
    box.scale = (0.72, 0.16, 0.14)
    box.data.materials.append(noise_bump(mat("Box", "#B9684C", rough=0.7), scale=20, strength=0.2))
    for k, dx in enumerate((-0.24, -0.08, 0.08, 0.24)):
        f = bpy.data.objects.new("Sill%d" % k, protos[k % 3].data)
        bpy.context.scene.collection.objects.link(f)
        s = 1.05 + 0.15 * (k % 2)
        f.scale = (s, s, s)
        f.location = (sx + dx, sy, sz + 0.12 + 0.36 * s)
        f.rotation_euler = (0.08 * (k - 1.5), -0.1, k * 1.3)
    motes(140, ((-1, -1.0, 0.6), (8, 14.0, 4.0)), strength=4.0)
    petals(24, ((0, -0.5, 0.6), (6, 8, 3.0)))
    # from the right, along the facade: the window box sharp, the hillside village soft beyond the cottage
    cam = (sx - 2.2, sy - 3.6, sz + 0.55)
    camera(cam, (sx + 2.6, sy + 5.0, sz + 1.2), lens=38.0, focus=math.dist(cam, (sx, sy, sz + 0.3)), fstop=2.0)


def still_2(a):
    """Concession: two streams of light and petals meet at the little stone bridge in the lane; the words hang lit
    in the morning air above it."""
    world(sun_el=14.0, sun_az=230.0, haze=0.004)
    ground()
    lawn(-6, 14, -2, 14, count=140000, length=0.14)
    village(lit_radius=22.0, keep_clear=((4.0, 9.0, 6.0), (5.0, 2.0, 5.0)))
    protos = [flower_proto("C%d" % k, c, k) for k, c in enumerate((COL["coral"], COL["rose"], COL["blush"],
                                                                     COL["gold"]))]
    for p in protos:
        p.hide_render = True
    scatter(protos, (0, 10), 14, 320, avoid=[(0, 4, 2.5)])
    # the stone bridge over a small stream in the lane
    bx, by = 4.0, 9.0
    bz = terrain_h(bx, by)
    # a humped stone deck with an arch cut beneath it, low parapets, over a little stream of water
    stone = noise_bump(mat("Stone", "#C9BBA6", rough=0.85), scale=12.0, strength=0.4,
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
    obj_from_bm("Bridge", bm, stone, smooth=False)
    # two streams of light approaching the bridge, one waiting
    lm_b = mat("StreamB", COL["concession"], emit=COL["concession"], strength=8.0)
    lm_c = mat("StreamC", COL["coral"], emit=COL["coral"], strength=6.0)
    rng = random.Random(4)
    for side, m, stop in ((-1, lm_b, 1.0), (1, lm_c, 0.75)):
        for k in range(120):
            u = rng.random() * stop
            x = bx + side * (9.0 * (1 - u)) + rng.gauss(0, 0.15)
            y = by - 3.0 * (1 - u) * (1 - u) + rng.gauss(0, 0.15)
            bpy.ops.mesh.primitive_ico_sphere_add(radius=0.03 + 0.02 * rng.random(), subdivisions=1,
                                                  location=(x, y, terrain_h(x, y) + 0.5 + 0.2 * math.sin(6 * u)))
            bpy.context.object.data.materials.append(m)
    lit_words("Concession", "“Please, after you.”", COL["concession"], COL["concession"],
              loc=(bx + 0.3, by + 0.5, bz + 3.3), rot=(math.radians(88), 0, math.radians(-12)), size=1.25,
              label_size=0.34, strength=2.0)
    petals(160, ((0, 1, 0.6), (10, 14, 4.5)))
    motes(200, ((0, 1, 0.5), (10, 14, 4.0)))
    cam = (6.5, -1.5, 2.4)
    camera(cam, (bx - 0.4, by + 1.5, bz + 1.9), lens=30.0, focus=math.dist(cam, (bx, by + 0.5, bz + 2.0)), fstop=8.0)


def still_3(a):
    """Before the ending: the whole valley in bloom, every window warm, the morning light rising into the heart
    that holds the globe above the valley."""
    world(sun_el=16.0, sun_az=200.0, haze=0.004, warm=1.7)
    ground()
    village(n=40, lit_radius=1e9)
    protos = [flower_proto("C%d" % k, c, k) for k, c in enumerate((COL["coral"], COL["rose"], COL["blush"],
                                                                     COL["gold"]))]
    for p in protos:
        p.hide_render = True
    scatter(protos, (0, 22), 30, 700, seed=7, scale=(1.0, 1.8))
    ey = 60.0
    ez = terrain_h(0, ey) + 16.0
    heart_curve("HeartGold", -2.6, ez, 6.0, COL["heart_gold"], ey + 0.6, strength=1.2)
    heart_curve("HeartRose", 2.6, ez, 6.0, COL["heart_rose"], ey + 0.8, strength=1.2)
    globe((0, ey, ez + 0.6), 3.4)
    petals(260, ((-20, 0, 1), (20, 50, 14)))
    motes(400, ((-20, 0, 1), (20, 55, 18)), strength=10.0)
    camera((0.0, 2.0, 5.5), (0.0, ey, ez - 5.0), lens=34.0, focus=50.0, fstop=8.0)


def main():
    a = args()
    clear()
    {1: still_1, 2: still_2, 3: still_3}[a.still](a)
    render_setup(a.res, a.samples, a.out)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
