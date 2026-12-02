"""Song 08, Out of Heaven, Favor From God: "Favor That Reaches Every Home" in real 3D (Blender, Cycles).

Anthony (2026-12-02): real 3D in Blender with modelled geometry, materials, lighting, depth of field, volumetric
atmosphere and particles and a moving camera; the expressions as lit words inside the scene. Campaign design
(concert bible section 0): a mother's love spreading from one warm home to the whole world, carnations and
blossoms, warm cream light; sunset into a glowing evening.

    .tools/blender-5.2.4-linux-x64/blender -b -noaudio --python tools/style_tests/s08/blender/scene.py -- \
        --still 1 --out project-docs/concert-bible/songs/s08/still-1.png [--samples 96]
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
FONT_I = os.path.join(ROOT, "fonts", "cormorant-garamond-latin-600-italic.ttf")
FONT_L = os.path.join(ROOT, "fonts", "jost-latin-500-normal.ttf")
# exact campaign wording and colours (engine/p3d/words.py EXPRESSIONS; checked by tools/style_tests/s08/blender/check_words.py)
WORDS = {
    "Encouragement": (["“I’ll pray (or root) for you.", "Everything will go well.”"], "#9E6AF6", "#9E6AF6"),
    "Compliment": (["“You’re amazing.", "You’re doing great!”"], "#364E96", "#8C9FEA"),
    "Gratitude": (["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"], "#F2B25E", "#F2B25E"),
}


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c) + (1.0,)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, base=None, emit=None, strength=0.0, rough=0.6, sss=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    if base:
        b.inputs["Base Color"].default_value = lin(base)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = lin(emit)
        b.inputs["Emission Strength"].default_value = strength
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
    return m


def link(ob, m):
    ob.data.materials.append(m)
    return ob


def terrain():
    """The near hillside (rising to the right) and the valley floor, with gentle noise."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=160, size=260, location=(0, 60, 0))
    g = bpy.context.object
    rnd = random.Random(3)
    ph = [rnd.random() * 6 for _ in range(4)]
    for v in g.data.vertices:
        x, y = v.co.x, v.co.y + 60.0          # world coordinates (the grid is centred at y = 60)
        h = 0.0
        # near hill: rises to the right and away
        h += 9.0 * (1 / (1 + math.exp(-(x - 10) / 18))) * math.exp(-((y - 10) / 45) ** 2)
        # far ridges across the valley
        h += 14.0 * math.exp(-((y - 120) / 22) ** 2) * (0.7 + 0.3 * math.sin(x * 0.03 + ph[0]))
        h += 22.0 * math.exp(-((y - 175) / 30) ** 2) * (0.6 + 0.4 * math.sin(x * 0.02 + ph[1]))
        h += 0.25 * math.sin(x * 0.21 + ph[2]) * math.sin(y * 0.17 + ph[3])
        v.co.z = h
    bpy.ops.object.shade_smooth()
    link(g, mat("grass", base="#2f3a24", rough=0.95))
    return g


def ground_z(x, y):
    h = 9.0 * (1 / (1 + math.exp(-(x - 10) / 18))) * math.exp(-((y - 10) / 45) ** 2)
    h += 14.0 * math.exp(-((y - 120) / 22) ** 2) * 0.85
    h += 22.0 * math.exp(-((y - 175) / 30) ** 2) * 0.8
    return h - 0.3


WALLS = ["#d9c3a8", "#c9b096", "#e0cdb2", "#bfa88e"]
ROOFS = ["#7a3a32", "#6a4038", "#8a4a3a", "#5a3a3a"]


def house(x, y, rot, s, lit, rnd, m_win_on, m_win_off, m_wall, m_roof):
    """A small home: bevelled walls, a pitched roof, four glowing windows and a door."""
    z = ground_z(x, y)
    bpy.ops.mesh.primitive_cube_add(size=2, location=(x, y, z + 1.4 * s))
    body = bpy.context.object
    body.scale = (2.6 * s, 2.0 * s, 1.4 * s)
    body.rotation_euler[2] = rot
    mod = body.modifiers.new("bevel", "BEVEL")
    mod.width = 0.06
    mod.segments = 2
    link(body, m_wall)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.0 * s * 1.42, depth=1.8 * s, location=(x, y, z + 3.7 * s))
    roof = bpy.context.object
    roof.scale = (1.4, 1.1, 1.0)
    roof.rotation_euler[2] = rot + math.pi / 4
    link(roof, m_roof)
    fwd = Vector((math.sin(rot), -math.cos(rot), 0))
    side = Vector((math.cos(rot), math.sin(rot), 0))
    for k, dx in enumerate((-1.2, 1.2)):
        for dz in (0.9, 2.0):
            p = Vector((x, y, z + dz * s)) + fwd * (2.01 * s) + side * dx * s
            bpy.ops.mesh.primitive_plane_add(size=0.7 * s, location=p)
            w = bpy.context.object
            w.rotation_euler = (math.pi / 2, 0, rot)
            link(w, m_win_on if lit else m_win_off)
    return body


def carnations(x, y, rot, s, rnd):
    """A window box of carnations in front of the first home."""
    z = ground_z(x, y)
    fwd = Vector((math.sin(rot), -math.cos(rot), 0))
    side = Vector((math.cos(rot), math.sin(rot), 0))
    m_leaf = mat("leaf", base="#4f7a3a", rough=0.7)
    m_pink = mat("carnation", base="#EE62A6", emit="#EE62A6", strength=0.4, rough=0.5, sss=0.3)
    m_light = mat("carnation light", base="#f6a0c8", emit="#f6a0c8", strength=0.3, rough=0.5, sss=0.3)
    m_box = mat("box", base="#6a4a3a", rough=0.8)
    base = Vector((x, y, z + 0.45 * s)) + fwd * (2.25 * s)
    bpy.ops.mesh.primitive_cube_add(size=1, location=base)
    bx = bpy.context.object
    bx.scale = (4.4 * s, 0.35 * s, 0.25 * s)
    bx.rotation_euler[2] = rot
    link(bx, m_box)
    for i in range(14):
        p = base + side * ((i / 13 - 0.5) * 4.2 * s) + Vector((0, 0, 0.4 * s + rnd.random() * 0.35 * s))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.22 * s, location=p)
        f = bpy.context.object
        f.scale = (1, 1, 0.7)
        link(f, m_pink if i % 3 else m_light)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.03 * s, depth=0.5 * s, location=p - Vector((0, 0, 0.25 * s)))
        link(bpy.context.object, m_leaf)


def blossom_tree(x, y, s, rnd, m_bark, m_bloom):
    z = ground_z(x, y)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.22 * s, depth=3.2 * s, location=(x, y, z + 1.6 * s))
    link(bpy.context.object, m_bark)
    for _ in range(18):
        p = Vector((x + rnd.gauss(0, 1.1) * s, y + rnd.gauss(0, 1.1) * s, z + (3.4 + rnd.gauss(0, 0.6)) * s))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=(0.5 + 0.4 * rnd.random()) * s, location=p)
        bpy.ops.object.shade_smooth()
        link(bpy.context.object, m_bloom)


def ribbon(points, m, bevel=0.06):
    """A ribbon of light (a kind word travelling) along points."""
    cu = bpy.data.curves.new("ribbon", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = bevel
    cu.bevel_resolution = 3
    sp = cu.splines.new("NURBS")
    sp.points.add(len(points) - 1)
    for i, p in enumerate(points):
        sp.points[i].co = (p[0], p[1], p[2], 1)
    sp.use_endpoint_u = True
    sp.order_u = 4
    ob = bpy.data.objects.new("ribbon", cu)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(m)
    return ob


def lit_words(label, loc, rot, size, cam):
    """The expression as glowing 3D lettering in the scene, its label above in spaced small capitals."""
    lines, col, glow = WORDS[label]
    fi = bpy.data.fonts.load(FONT_I)
    fl = bpy.data.fonts.load(FONT_L)
    m = mat("word " + label, base="#fff6e8", emit=glow, strength=9.0, rough=0.3)
    m_core = mat("word core " + label, base="#fff6e8", emit="#fff3e0", strength=6.0, rough=0.3)
    obs = []
    for j, line in enumerate(lines):
        cu = bpy.data.curves.new("w", "FONT")
        cu.body = line
        cu.font = fi
        cu.align_x = "CENTER"
        cu.size = size
        cu.extrude = size * 0.06
        cu.bevel_depth = size * 0.01
        ob = bpy.data.objects.new("words", cu)
        bpy.context.collection.objects.link(ob)
        ob.location = loc + Vector((0, 0, -j * size * 1.25))
        ob.rotation_euler = rot
        ob.data.materials.append(m_core)
        ob.data.materials.append(m)
        obs.append(ob)
    cu = bpy.data.curves.new("l", "FONT")
    cu.body = " ".join(label.upper())
    cu.font = fl
    cu.align_x = "CENTER"
    cu.size = size * 0.34
    ob = bpy.data.objects.new("label", cu)
    bpy.context.collection.objects.link(ob)
    ob.location = loc + Vector((0, 0, size * 0.95))
    ob.rotation_euler = rot
    ob.data.materials.append(mat("label " + label, base=col, emit=glow, strength=12.0))
    obs.append(ob)
    return obs


def world(sun_el, evening):
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    try:
        sky.sky_type = "MULTIPLE_SCATTERING"
    except TypeError:
        sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(sun_el)
    sky.sun_rotation = math.radians(185)
    sky.altitude = 200
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.35 if evening else 0.55
    # volumetric atmosphere (soft evening haze through the valley)
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 70, 30))
    box = bpy.context.object
    box.scale = (160, 130, 32)
    hm = bpy.data.materials.new("haze")
    hm.use_nodes = True
    hn = hm.node_tree
    hn.nodes.remove(hn.nodes["Principled BSDF"])
    vol = hn.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = 0.0012 if not evening else 0.0009
    vol.inputs["Color"].default_value = lin("#ffd9b8")
    hn.links.new(vol.outputs["Volume"], hn.nodes["Material Output"].inputs["Volume"])
    box.data.materials.append(hm)


def lights(sun_el, evening):
    bpy.ops.object.light_add(type="SUN", location=(0, 0, 50))
    s = bpy.context.object
    s.data.energy = 1.6 if not evening else 0.25
    s.data.color = lin("#ffb878")[:3]
    s.data.angle = math.radians(2)
    s.rotation_euler = (math.radians(90 - sun_el), 0, math.radians(185))
    if evening:
        bpy.ops.object.light_add(type="SUN", location=(0, 0, 50))
        m = bpy.context.object
        m.data.energy = 0.08
        m.data.color = lin("#8aa0ff")[:3]
        m.rotation_euler = (math.radians(40), 0, math.radians(30))


def camera(loc, target, lens, focus, fstop):
    bpy.ops.object.camera_add(location=loc)
    c = bpy.context.object
    d = Vector(target) - Vector(loc)
    c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    c.data.lens = lens
    c.data.dof.use_dof = True
    c.data.dof.focus_distance = focus
    c.data.dof.aperture_fstop = fstop
    bpy.context.scene.camera = c
    return c


def build(kind):
    clear()
    rnd = random.Random(8)
    sc = bpy.context.scene
    evening = kind == "3"
    sun_el = {"1": 3.5, "2": 0.6, "3": -4.0}[kind]
    terrain()
    world(sun_el, evening)
    lights(sun_el, evening)
    m_on = mat("window on", base="#ffe6b8", emit="#ffd9a0", strength=12.0)
    m_off = mat("window off", base="#1a1424", rough=0.2)
    m_walls = [mat("wall%d" % i, base=c, rough=0.85) for i, c in enumerate(WALLS)]
    m_roofs = [mat("roof%d" % i, base=c, rough=0.7) for i, c in enumerate(ROOFS)]
    m_bark = mat("bark", base="#4a3426", rough=0.9)
    m_bloom = mat("bloom", base="#f6a0c8", emit="#f6a0c8", strength=0.25 if not evening else 1.2, rough=0.6, sss=0.4)
    # the street: homes up the near hill; the first is lit from the start, the rest as the words reach them
    street = []
    for i in range(14):
        u = i / 13
        x = -26 + 60 * u + 3 * math.sin(i * 1.7)
        y = -6 + 26 * u + 2 * math.sin(i * 2.3)
        street.append((x, y, 0.15 * math.sin(i)))
    n_lit = {"1": 1, "2": 14, "3": 14}[kind]
    for i, (x, y, r) in enumerate(street):
        house(x, y, r, 1.0, i < n_lit, rnd, m_on, m_off, m_walls[i % 4], m_roofs[i % 4])
        if (kind != "1" or i == 0) and i % 2 == 0:
            blossom_tree(x + 5, y + 2.5, 0.9, rnd, m_bark, m_bloom)
    carnations(street[0][0], street[0][1], street[0][2], 1.0, rnd)
    # villages across the valley (lit in the evening)
    for k in range(90 if evening else 40):
        x, y = rnd.uniform(-110, 110), rnd.uniform(95, 190)
        house(x, y, rnd.uniform(-0.4, 0.4), 0.9, evening or kind == "2" and x < -20, rnd, m_on, m_off,
              m_walls[k % 4], m_roofs[k % 4])
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast" if "AgX - Medium High Contrast" in [
        i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items] else "None"
    sc.render.film_transparent = False
    sc.view_settings.exposure = -0.6 if kind == "1" else (-0.3 if kind == "2" else 0.0)
    if kind == "1":
        # sunset, close on the first warm home; a ribbon of light (the first kind word) sets out to the dark
        # neighbour; Encouragement glows above the street
        x0, y0, r0 = street[0]
        z0 = ground_z(x0, y0)
        cam = camera((x0 - 5, y0 - 17, z0 + 4.2), (x0 + 7, y0 + 6, z0 + 3.0), 32, 14.5, 2.8)
        m_rib = mat("ribbon enc", base="#d8c0ff", emit="#9E6AF6", strength=14.0)
        x1, y1, _ = street[1]
        x2, y2, _ = street[2]
        ribbon([(x0 + 1, y0 - 1.5, z0 + 2.4), (x0 + 3, y0 + 1, z0 + 6), (x1, y1, ground_z(x1, y1) + 6.5),
                (x1, y1 - 1.8, ground_z(x1, y1) + 2.2)], m_rib)
        ribbon([(x0 + 1, y0 - 1.5, z0 + 2.4), (x1 + 2, y1 + 2, z0 + 8), (x2, y2, ground_z(x2, y2) + 7),
                (x2, y2 - 1.8, ground_z(x2, y2) + 2.2)], m_rib, 0.04)
        lit_words("Encouragement", Vector((x0 + 9, y0 + 18, z0 + 9.5)), (math.radians(84), 0, math.radians(-14)), 1.7, cam)
    elif kind == "2":
        # dusk: the whole street lit, blossoms out, ribbons of praise passing between the homes
        cam = camera((-34, -34, 12), (6, 12, 6), 30, 40, 4.0)
        m_rib = mat("ribbon cmp", base="#c8d0ff", emit="#8C9FEA", strength=12.0)
        for i in range(0, 12, 2):
            (xa, ya, _), (xb, yb, _) = street[i], street[i + 2]
            ribbon([(xa, ya - 1.8, ground_z(xa, ya) + 2.4), ((xa + xb) / 2, (ya + yb) / 2, ground_z(xa, ya) + 8),
                    (xb, yb - 1.8, ground_z(xb, yb) + 2.4)], m_rib, 0.05)
        lit_words("Compliment", Vector((2, 24, 20)), (math.radians(80), 0, math.radians(-38)), 3.4, cam)
    else:
        # glowing evening over the valley: every home lit, thanks rising as small lights, Gratitude above
        cam = camera((-20, -60, 30), (0, 80, 10), 26, 90, 8.0)
        m_rise = mat("thanks", base="#ffe0a0", emit="#F2B25E", strength=25.0)
        for _ in range(420):
            x, y = rnd.uniform(-90, 90), rnd.uniform(-10, 180)
            z = ground_z(x, y) + rnd.uniform(4, 40)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(0.12, 0.3), location=(x, y, z))
            link(bpy.context.object, m_rise)
        lit_words("Gratitude", Vector((-6, 50, 34)), (math.radians(78), 0, math.radians(-12)), 4.6, cam)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", default="1")
    ap.add_argument("--out", required=True)
    ap.add_argument("--samples", type=int, default=96)
    a = ap.parse_args(argv)
    build(a.still)
    sc = bpy.context.scene
    sc.cycles.samples = a.samples
    sc.render.filepath = os.path.abspath(a.out)
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
