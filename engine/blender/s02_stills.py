"""Three design stills for The Rose, staged in a moonlit garden.

blender -b -P engine/blender/s02_stills.py -- --still 1 --out still.png
python3 engine/blender/post.py still.png still-1.jpg
"""

import argparse
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "styles" / "s02_garden")]
import kit
from garden_s02 import WORDS, petal_grid, rose_head

PALETTES = {
    "ruby": ("#551227", "#991B40", "#C44362", "#E27589"),
    "ice": ("#384367", "#6C779E", "#929DC0", "#B8C8E9"),
}


def frame(camera, x, y, depth):
    width = depth * camera.data.sensor_width / camera.data.lens
    return camera.matrix_world @ Vector((x * width, y * width * 9 / 16, -depth))


def strand(name, points, material, radius):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for point, position in zip(spline.bezier_points, points):
        point.co = position
        point.handle_left_type = point.handle_right_type = "AUTO"
    obj = kit.link(bpy.data.objects.new(name, curve))
    obj.data.materials.append(material)


def leaf(origin, direction, length, material, vein):
    verts = []
    for j in range(17):
        v = j / 16
        serration = 1 - 0.13 * (j % 2)
        width = length * 0.30 * math.sin(math.pi * v) ** 0.85 * serration + 0.0002
        for i in range(7):
            u = i / 3 - 1
            verts.append((length * v, u * width, length * (0.24 * math.sin(math.pi * v)
                                                            - 0.17 * u * u * math.sin(math.pi * v))))
    obj = kit.mesh_obj("Serrated leaflet", verts, petal_grid(7, 17), material, smooth=True)
    obj.location = origin
    obj.rotation_euler = Vector(direction).to_track_quat("X", "Z").to_euler()
    axis = obj.rotation_euler.to_matrix()
    strand("Leaf midrib", [origin + axis @ Vector((length * v, 0, length * 0.24 *
                                                  math.sin(math.pi * v) + 0.0007))
                           for v in (0, 0.25, 0.5, 0.75, 0.98)], vein, length * 0.008)


def petal_material(name, color, roughness):
    material = kit.principled(name, color, roughness, sss=0.12)
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    bsdf = nodes["Principled BSDF"]
    uv = nodes.new("ShaderNodeTexCoord")
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(uv.outputs["UV"], split.inputs[0])
    pigment = nodes.new("ShaderNodeValToRGB")
    shade = kit.hex_rgb(color)
    pigment.color_ramp.elements[0].color = (*[v * 0.51 for v in shade[:3]], 1)
    pigment.color_ramp.elements[1].color = shade
    pigment.color_ramp.elements[1].position = 0.86
    links.new(split.outputs["Y"], pigment.inputs[0])
    links.new(pigment.outputs["Color"], bsdf.inputs["Base Color"])

    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (13, 1.35, 1)
    links.new(uv.outputs["UV"], stretch.inputs[0])
    fibers = nodes.new("ShaderNodeTexNoise")
    fibers.inputs["Scale"].default_value = 13
    fibers.inputs["Detail"].default_value = 2
    links.new(stretch.outputs[0], fibers.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.00035
    links.new(fibers.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return material


def rose(location, scale, opened, tilt, palette, rng, dew, leaf_mat, vein, drops):
    petals = 30
    nu, nv = (19, 23) if drops else (9, 12)
    verts, faces = rose_head(rng, petals, nu, nv, opened, scale)
    faces_per_petal = (nu - 1) * (nv - 1)
    obj = kit.mesh_obj("Layered bloom", verts, faces, smooth=True)
    uv = obj.data.uv_layers.new(name="Petal fiber direction")
    values = []
    for corner in obj.data.loops:
        vertex = corner.vertex_index
        values.extend(((vertex % nu) / (nu - 1), ((vertex // nu) % nv) / (nv - 1)))
    uv.uv.foreach_set("vector", values)
    obj.location = location
    obj.rotation_euler = Euler((tilt, rng.uniform(-0.22, 0.22), rng.uniform(-0.8, 0.8)))
    for mat in palette:
        obj.data.materials.append(mat)
    for face in obj.data.polygons:
        petal = face.index // faces_per_petal
        face.material_index = min(3, (petal + petal % 4) // 8)
    solid = obj.modifiers.new("Petal thickness", "SOLIDIFY")
    solid.thickness = 0.00065

    rotation = obj.rotation_euler.to_matrix()
    for i in range(drops):
        petal = rng.randrange(9, petals)
        row, col = rng.randrange(13, 22), rng.randrange(3, 16)
        vertex = (petal * nv + row) * nu + col
        p = Vector(verts[vertex])
        normal = (Vector(verts[vertex + 1]) - p).cross(Vector(verts[vertex + nu]) - p).normalized()
        radius = scale * rng.uniform(0.009, 0.026)
        bead = dew.copy()
        bead.location = location + rotation @ (p + normal * radius * 0.42)
        bead.rotation_euler = (rotation @ normal).to_track_quat("Z", "Y").to_euler()
        bead.scale = (radius, radius * 0.92, radius * 0.73)
        kit.link(bead)

    stem_base = location + Vector((scale * 0.7, scale * 0.35, -scale * 3.8))
    bend = location + Vector((scale * 0.15, scale * 0.12, -scale * 0.72))
    strand("Curved rose stem", [stem_base, bend, location + Vector((0, 0, -0.005))],
           vein, scale * 0.030)
    for side in (-1, 1):
        branch = location + Vector((0.015, 0.040, -scale * (0.90 if side > 0 else 1.05)))
        joint = branch + Vector((side * scale * 0.45, -0.010, scale * 0.11))
        strand("Leaf stalk", [branch, branch.lerp(joint, 0.55), joint], vein, scale * 0.012)
        for dx, dy, dz, factor in ((0.8, 0.19, 0.27, 1.0), (0.25, -0.34, 0.23, 0.72),
                                    (0.37, 0.8, 0.56, 0.64)):
            leaf(joint, (side * dx, dy, dz), scale * factor, leaf_mat, vein)


def garden_materials():
    petals = {name: [petal_material(f"{name} petal {i}", c, 0.36 + i * 0.014)
                     for i, c in enumerate(colors)] for name, colors in PALETTES.items()}
    leaf_mat = kit.principled("Waxy green leaf", "#31534A", 0.32, noise=0.55,
                              noise_scale=55, bump=0.20, bump_scale=145)
    frosted = kit.principled("Hoarfrost over leaf", "#697F9A", 0.45, noise=0.74,
                             noise_scale=44, bump=0.25, bump_scale=195)
    vein = kit.principled("Rose stems", "#52654B", 0.5, noise=0.34, bump=0.2, bump_scale=110)
    water = kit.principled("Thawing clear water", "#E6F3FF", 0.045, transmission=1)
    water.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.333
    dew = kit.uv_sphere("Dew geometry", 1, (0, 0, -20), water, 24, 14)
    return petals, leaf_mat, frosted, vein, dew


def look(location, target, lens, aperture, focus):
    camera = kit.camera(location, target, lens=lens, fstop=aperture, focus=focus)
    bpy.context.view_layer.update()
    return camera


def skyline(scene, camera, colors):
    world = bpy.data.worlds.new("Last twilight")
    scene.world = world
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    tex = nodes.new("ShaderNodeTexCoord")
    xyz = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tex.outputs["Normal"], xyz.inputs[0])
    interval = nodes.new("ShaderNodeMapRange")
    interval.inputs["From Min"].default_value = -0.6
    interval.inputs["From Max"].default_value = 0.6
    links.new(xyz.outputs["Z"], interval.inputs[0])
    tint = nodes.new("ShaderNodeValToRGB")
    stops = tint.color_ramp
    stops.elements[0].color = stops.elements[1].color = kit.hex_rgb(colors[0])
    stops.elements.new(0.5).color = kit.hex_rgb(colors[1])
    stops.elements.new(0.30).color = stops.elements.new(0.70).color = kit.hex_rgb(colors[2])
    links.new(interval.outputs["Result"], tint.inputs[0])
    links.new(tint.outputs["Color"], nodes["Background"].inputs["Color"])
    nodes["Background"].inputs["Strength"].default_value = 0.58
    for k, (depth, level, color) in enumerate(((70, 0.31, "#575D82"), (48, 0.255, "#363F65"),
                                                (30, 0.19, "#202C47"))):
        verts = []
        for row in range(4):
            for j in range(111):
                x = (j - 55) / 70
                skyline_y = level + 0.039 * math.sin(12 * x + k) + 0.022 * math.cos(28 * x - k)
                skyline_y += 0.009 * math.sin(109 * x)
                verts.append(frame(camera, x, skyline_y - 0.085 * (row - 1) ** 2,
                                   depth + row * 1.1))
        mat = kit.principled("Haze on distant hills", color, 0.93, emit=color, emit_strength=0.63)
        kit.mesh_obj("Garden ridge", verts, petal_grid(111, 4), mat, smooth=True)


def scatter(name, placements, material, mesh=None):
    """Small shared meshes, merged so thousands of glints stay cheap in Cycles."""
    if mesh is None:
        mesh = [(0, 0, 1), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1)]
        shape = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1),
                 (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
    else:
        mesh, shape = mesh
    verts, faces = [], []
    for p, (sx, sy, sz) in placements:
        base = len(verts)
        verts.extend((p[0] + x * sx, p[1] + y * sy, p[2] + z * sz) for x, y, z in mesh)
        faces.extend(tuple(base + j for j in face) for face in shape)
    return kit.mesh_obj(name, verts, faces, material, smooth=True)


def frost_soil():
    soil = kit.principled("Frost over earth", "#626889", 0.66)
    nodes, links = soil.node_tree.nodes, soil.node_tree.links
    bsdf = nodes["Principled BSDF"]
    coord = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.75
    noise.inputs["Detail"].default_value = 3
    links.new(coord.outputs["Object"], noise.inputs[0])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = kit.hex_rgb("#222840")
    ramp.color_ramp.elements[1].position = 0.73
    ramp.color_ramp.elements[1].color = kit.hex_rgb("#909CB4")
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    sheltered = nodes.new("ShaderNodeAttribute")
    sheltered.attribute_name = "Snow cover"
    pigment = nodes.new("ShaderNodeMixRGB")
    pigment.inputs[2].default_value = kit.hex_rgb("#9DAABE")
    links.new(sheltered.outputs["Fac"], pigment.inputs[0])
    links.new(ramp.outputs[0], pigment.inputs[1])
    links.new(pigment.outputs[0], bsdf.inputs["Base Color"])
    granular = nodes.new("ShaderNodeTexNoise")
    granular.inputs["Scale"].default_value = 76
    granular.inputs["Detail"].default_value = 2
    links.new(coord.outputs["Object"], granular.inputs[0])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.018
    bump.inputs["Strength"].default_value = 0.27
    links.new(granular.outputs[0], bump.inputs["Height"])
    links.new(bump.outputs[0], bsdf.inputs["Normal"])
    return soil


def terrain(x, y):
    return 0.055 * math.sin(x * 0.9 + y * 0.51) + 0.040 * math.cos(y * 1.24 - x * 0.8)


def arc(y):
    return 1.9 * math.sin(y * 0.22 + 0.5)


def field():
    verts = []
    for j in range(82):
        y = (j - 15) * 0.42
        for i in range(95):
            x = (i - 47) * 0.5
            bank = 0.20 * min(1.0, abs(x - arc(y)) * 0.32)
            verts.append((x, y, terrain(x, y) + bank))
    ground = kit.mesh_obj("Undulating frost and bare earth", verts, petal_grid(95, 82), frost_soil(), smooth=True)
    snow = ground.data.attributes.new("Snow cover", "FLOAT", "POINT")
    for idx, (x, y, _) in enumerate(verts):
        taper = 1.0 + 0.13 * math.sin(y * 3.7 + x * 1.6) + 0.08 * math.cos(x * 4 - y)
        weight = min(1.0, max(0.0, (taper - abs(x - arc(y))) / 0.95))
        snow.data[idx].value = 0.57 * weight * weight * (3 - 2 * weight)


def quick_bushes(rng, positions, colors, foliage):
    """Build each bed from a few actual bud, stem and leaflet meshes."""
    for k, (tint, openness) in enumerate((("ice", 0.055), ("ice", 0.16), ("ruby", 0.76))):
        material = kit.principled("Closed frostbud" if k < 2 else "First warm roses",
                                  colors[tint][2], 0.44, noise=0.25, noise_scale=16,
                                  emit=None if k < 2 else "#F77E60", emit_strength=0 if k < 2 else 0.16)
        bloom, faces = rose_head(rng, petals=16, nu=7, nv=9, opened=openness, scale=1)
        buds, leaves, blades = [], [], []
        for i, (x, y, size, warm) in enumerate(positions):
            if (2 if warm else i % 2) != k:
                continue
            ground = terrain(x, y) + 0.18
            h = size * rng.uniform(2.1, 3.5)
            buds.append(((x, y, ground + h), (size, size, size)))
            blades.append(((x, y, ground + h * 0.48), (size * 0.047, size * 0.047, h * 0.53)))
            for side in (-1, 1):
                leaves.append(((x + size * 0.43 * side, y - size * 0.23, ground + h * 0.58),
                               (size * 0.84, size * 0.46, size * 0.17)))
        scatter("Beds of rooted rose buds", buds, material, (bloom, faces))
        scatter("Leaf clusters", leaves, foliage)
        scatter("Stems rooted in the frost", blades, foliage)


def camera_letters(camera, body, position, size, material, font, spacing=1.0):
    text = kit.lit_text(body, position, size, material, font, extrude=size * 0.010,
                        bevel=0, spacing=spacing, name=body)
    text.data.resolution_u = 16
    text.rotation_euler = camera.rotation_euler
    bpy.context.view_layer.update()
    return text


def letter_grains(text, rng, material, count, radius, depth_offset):
    mesh = text.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    mesh.calc_loop_triangles()
    triangles = [t for t in mesh.loop_triangles if t.normal.z > 0.9 and t.area > 0]
    selection = rng.choices(triangles, weights=[t.area for t in triangles], k=count)
    grains = []
    for t in selection:
        a, b, c = (mesh.vertices[j].co for j in t.vertices)
        u, v = rng.random(), rng.random()
        if u + v > 1:
            u, v = 1 - u, 1 - v
        p = a + u * (b - a) + v * (c - a)
        p.z += depth_offset
        r = radius * rng.uniform(0.45, 1.5)
        grains.append((text.matrix_world @ p, (r, r, r * 1.14)))
    text.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    scatter("Small crystals of light along the lettering", grains, material)


def glints(camera, rng, count, depth, scale, area, color, strength):
    x0, x1, y0, y1 = area
    motes = []
    for _ in range(count):
        z = rng.uniform(*depth)
        p = frame(camera, rng.uniform(x0, x1), rng.uniform(y0, y1), z)
        r = z * rng.uniform(*scale)
        motes.append((p, (r, r, r)))
    scatter("Airborne glints", motes, kit.emission("Light in the air", color, strength))


def wide(scene, rng, mats):
    camera = look((-1.45, -11.0, 3.1), (0.3, 3.2, 0.56), 38, 4.5, 14.2)
    skyline(scene, camera, ("#172341", "#A688A1", "#445981"))
    kit.sun((0.38, 0.27, -0.8), "#B7CDFF", 1.55, 9, "Low moonlight")
    kit.area((-4.5, -5, 5), (0, -2.0, 0.7), "#C5C8F3", 690, 5, "Moonlight on the near buds")
    moon = kit.principled("Fine-grained moon", "#E0DDFC", 0.88, emit="#D8DBFF",
                          emit_strength=2.1, noise=0.65, noise_scale=23, bump=0.36, bump_scale=40)
    lunar = moon.node_tree
    mare = lunar.nodes.new("ShaderNodeTexNoise")
    mare.inputs["Scale"].default_value = 4.2
    mare.inputs["Detail"].default_value = 4
    tint = lunar.nodes.new("ShaderNodeValToRGB")
    tint.color_ramp.elements[0].position = 0.30
    tint.color_ramp.elements[0].color = kit.hex_rgb("#8994C1")
    tint.color_ramp.elements[1].position = 0.70
    tint.color_ramp.elements[1].color = kit.hex_rgb("#F4EBE8")
    lunar.links.new(mare.outputs["Fac"], tint.inputs[0])
    lunar.links.new(tint.outputs[0], lunar.nodes["Principled BSDF"].inputs["Emission Color"])
    kit.uv_sphere("Moon above the garden", 1.62, frame(camera, 0.33, 0.355, 79), moon, 48, 24)
    field()
    positions = []
    for side in (-1, 1):
        for row in range(5):
            for j in range(28):
                y = -4.6 + j * 0.80 + rng.uniform(-0.22, 0.22)
                x = arc(y) + side * (1.9 + row * 0.78) + rng.uniform(-0.19, 0.19)
                warm = side > 0 and row < 2 and 2 < y < 4.8
                positions.append((x, y, rng.uniform(0.105, 0.205), warm))
    quick_bushes(rng, positions, PALETTES, mats[2])
    petals, _, frost, vein, dew = mats
    for x, y, depth, size in ((-0.35, -0.20, 6.5, 0.31), (-0.42, -0.27, 7.4, 0.27),
                               (0.39, -0.23, 6.1, 0.32), (0.33, -0.31, 7.7, 0.27)):
        rose(frame(camera, x, y, depth), size, 0.052, 0.30, petals["ice"], rng, dew, frost, vein, 0)
    warm = (arc(3.3) + 1.9, 3.1, 1.0)
    kit.point(warm, "#FF9F72", 48, 0.7, "First warmth in the garden")
    kit.mist_volume("Mist just above the beds", (28, 38, 2.2), (0, 10, 1.0), 0.018)
    shimmer = kit.emission("Frost crystals in indigo moonlight", "#B7C8FF", 1.12)
    sprinkles = []
    for _ in range(1200):
        x, y = rng.uniform(-10, 10), rng.uniform(-5, 18)
        if abs(x - arc(y)) < 1.28:
            continue
        s = rng.uniform(0.010, 0.044)
        sprinkles.append(((x, y, terrain(x, y) + 0.21), (s, s, s * 0.6)))
    scatter("Ground frost catching the moon", sprinkles, shimmer)

    silver = kit.principled("Ice lettering", "#D6DBFF", 0.29, metal=0.25, emit="#D8E0FF",
                            emit_strength=1.3, noise=0.44, noise_scale=15, bump=0.20, bump_scale=70)
    inscription = camera_letters(camera, WORDS["respect"][0].title(),
                                 frame(camera, -0.075, 0.074, 11.5), 1.01, silver,
                                 "jost-latin-500-normal.ttf", spacing=1.24)
    # Pitch the lettering toward the frozen ground so the moon catches its ridges.
    inscription.rotation_euler.rotate_axis("X", -0.38)
    bpy.context.view_layer.update()
    letter_grains(inscription, rng, kit.emission("Indigo crystal glints", WORDS["respect"][2], 2.1),
                  540, 0.013, 0.04)
    glints(camera, rng, 68, (9, 27), (0.00025, 0.0013), (-0.48, 0.48, -0.4, 0.42), "#C1D2FF", 1.9)


def conversation(scene, rng, mats):
    camera = look((0, -2.22, 1.03), (0, 0, 0.93), 46, 2.8, 2.25)
    skyline(scene, camera, ("#202746", "#9B718C", "#4B567C"))
    petals, green, frost, vein, dew = mats
    field()
    kit.area((-0.4, 0.6, 1.9), (0, 0, 0.92), "#A9C8FF", 64, 0.92, "Moon rim")
    first = frame(camera, -0.26, -0.22, 2.19)
    other = frame(camera, 0.27, -0.18, 2.24)
    rose(first, 0.220, 0.92, 0.94, petals["ruby"], rng, dew, green, vein, 25)
    rose(other, 0.168, 0.20, 0.62, petals["ice"], rng, dew, frost, vein, 16)
    kit.point(first + Vector((0.06, -0.25, 0.23)), "#FFAF86", 20, 0.18, "Warmth from the open rose")
    kit.point(other + Vector((-0.19, -0.19, 0.25)), "#FFC697", 10, 0.14, "Warmth answering on the bud")
    beds = [(rng.uniform(-3.5, 3.5), rng.uniform(0.9, 6.0), rng.uniform(0.09, 0.17), False)
            for _ in range(58)]
    quick_bushes(rng, beds, PALETTES, frost)
    kit.mist_volume("Garden mist", (9, 10, 2.3), (0, 2.3, 0.8), 0.029)
    phrase = WORDS["inclusiveness"][1][0].split(".")[0].lstrip("“") + "."
    glass = kit.glow_glass("Fine warm light through suspended dew", "#FFE9C6", 2.05, 1.23)
    center = frame(camera, 0.015, 0.19, 2.24)
    script = camera_letters(camera, phrase, center, 0.176, glass, "cormorant-garamond-latin-600-italic.ttf")
    script.rotation_euler.rotate_axis("Z", 0.12)
    bpy.context.view_layer.update()
    letter_grains(script, rng, kit.glow_glass("Dew with a green tinge", WORDS["inclusiveness"][2], 2.8, 1.3),
                  290, 0.0024, 0.007)
    bridge = []
    for i in range(55):
        u = i / 54
        position = frame(camera, -0.23 + 0.46 * u,
                         0.024 + 0.112 * math.sin(math.pi * u) - 0.083 * u + rng.uniform(-0.009, 0.009), 2.28 + 0.12 * u)
        radius = rng.uniform(0.0015, 0.0057)
        bridge.append((position, (radius, radius, radius)))
    scatter("Dew carrying warmth from rose to rose", bridge,
            kit.glow_glass("Pearl-colored dew along the opening gap", "#FFDBAF", 3.4, 1.3))
    glints(camera, rng, 62, (2.65, 5.0), (0.0003, 0.0025), (-0.51, 0.51, -0.39, 0.39), "#AEC8FF", 2.2)
    glints(camera, rng, 29, (1.85, 2.7), (0.00032, 0.00116), (-0.42, 0.40, -0.34, 0.29), "#FFCF95", 3.2)


def petal_position(camera, u, v, lower, upper, bend, depth):
    x = -0.73 + 1.46 * u
    ridge = bend * math.sin(u * math.pi * 1.35 - 0.9) + 0.037 * math.cos(u * 12)
    y = lower + (upper - lower) * v + ridge + 0.035 * math.sin(u * 14.1) * v ** 5
    z = depth + 0.12 * math.cos(u * math.pi) + 0.11 * math.sin(v * math.pi) - 0.075 * v ** 8
    z += 0.016 * math.sin(31 * u + v * 8) * v ** 10
    return frame(camera, x, y, z)


def petal_fold(camera, material, lower, upper, bend, depth):
    """A broad rose petal in extreme close-up, with a rolling edge and vein UVs."""
    nu, nv = 73, 31
    verts = []
    for j in range(nv):
        v = j / (nv - 1)
        for i in range(nu):
            u = i / (nu - 1)
            verts.append(petal_position(camera, u, v, lower, upper, bend, depth))
    petal = kit.mesh_obj("Translucent rose petal curl", verts, petal_grid(nu, nv), material, smooth=True)
    uv = petal.data.uv_layers.new(name="Petal direction")
    uv.uv.foreach_set("vector", [value for loop in petal.data.loops for value in
                                 ((loop.vertex_index % nu) / (nu - 1), (loop.vertex_index // nu) / (nv - 1))])
    shell = petal.modifiers.new("Petal edge thickness", "SOLIDIFY")
    shell.thickness = 0.0008
    return verts, nu, nv


def macro_petal(name, color):
    mat = petal_material(name, color, 0.41)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    color_ramp = nodes.get("Color Ramp")
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (12, 1.1, 1)
    links.new(nodes.get("Texture Coordinate").outputs["UV"], stretch.inputs[0])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.1
    noise.inputs["Detail"].default_value = 3.2
    links.new(stretch.outputs[0], noise.inputs["Vector"])
    fibers = nodes.new("ShaderNodeValToRGB")
    fibers.color_ramp.elements[0].color = (0.45, 0.30, 0.33, 1)
    fibers.color_ramp.elements[1].color = (1, 0.93, 0.95, 1)
    links.new(noise.outputs["Fac"], fibers.inputs[0])
    tinted = nodes.new("ShaderNodeMixRGB")
    tinted.blend_type = "MULTIPLY"
    tinted.inputs[0].default_value = 0.83
    links.new(color_ramp.outputs[0], tinted.inputs[1])
    links.new(fibers.outputs[0], tinted.inputs[2])
    links.new(tinted.outputs[0], shader.inputs["Base Color"])
    bump = nodes.get("Bump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.0011
    return mat


def macro(scene, rng, mats):
    camera = look((0, -1.11, 1.62), (0, 0, 0.74), 52, 2.6, 1.45)
    skyline(scene, camera, ("#362037", "#946070", "#53456D"))
    dew = mats[-1]
    water = dew.data.materials[0].node_tree.nodes["Principled BSDF"]
    water.inputs["Base Color"].default_value = kit.hex_rgb("#FAF8FF")
    water.inputs["Coat Weight"].default_value = 0.32
    water.inputs["Coat Roughness"].default_value = 0.055
    water.inputs["Transmission Weight"].default_value = 0.89
    rear = macro_petal("Warm deep rose", "#B84C73")
    middle = macro_petal("Apricot where the thaw reaches", "#DC8C7E")
    near = macro_petal("Closer curled rose edge", "#8C284A")
    rear_fold = (-0.75, 0.24, 0.15, 1.55)
    petal_fold(camera, rear, *rear_fold)
    surface, nu, nv = petal_fold(camera, middle, -0.60, -0.12, 0.22, 1.44)
    petal_fold(camera, near, -0.77, -0.39, -0.055, 1.29)
    kit.area((0.36, 0.34, 1.23), (0, 0, 0.68), "#FFC4A1", 13, 0.42, "Warmth through the rose")
    kit.area((-0.6, -0.26, 1.8), (0, 0, 0.63), "#A2BBFF", 21, 0.51, "Moonlight reflected in dew")
    kit.area((0.15, -0.59, 1.1), (-0.12, 0, 0.60), "#FFDEAA", 3.4, 0.32, "Soft warmth across the petals")
    catchlight = kit.area((-0.23, -0.82, 1.58), (0, -0.05, 0.67), "#E0EBFF", 68, 0.36,
                          "Wide moonlight reflection in the beads")
    catchlight.data.diffuse_factor = 0.12
    primary_drops = [(0.30, 0.78, 0.037), (0.39, 0.72, 0.025), (0.49, 0.87, 0.019),
                     (0.58, 0.80, 0.011), (0.67, 0.82, 0.009), (0.75, 0.83, 0.007)]
    finer_drops = []
    for u, v, r in primary_drops:
        for _ in range(7):
            angle = rng.uniform(0, math.tau)
            offset = rng.uniform(0.047, 0.104) + r * 0.34
            lu = u + 0.64 * offset * math.cos(angle)
            lv = v + offset * math.sin(angle)
            if lv < 0.96:
                finer_drops.append((lu, lv, rng.uniform(0.0015, 0.0052)))
    for index, (u, v, r) in enumerate(primary_drops + finer_drops):
        i, j = round(u * (nu - 2)), round(v * (nv - 2))
        q = j * nu + i
        p = surface[q]
        n = (surface[q + 1] - p).cross(surface[q + nu] - p).normalized()
        if n.dot(camera.location - p) < 0:
            n.negate()
        bead = dew.copy()
        bead.location = p + n * r * 0.76
        bead.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
        bead.scale = (r * 1.04, r, r * (0.76 if index == 0 else 0.82))
        kit.link(bead)
    phrase = WORDS["encouragement"][1][1].rstrip("”")
    cream = kit.glow_glass("Warm cream light in a rose petal", "#FFE3C5", 2.25, 1.3)
    script = camera_letters(camera, phrase, frame(camera, 0, 0, 1.55), 0.074, cream,
                            "cormorant-garamond-latin-600-normal.ttf", spacing=1.03)
    source = script.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    bm = bmesh.new()
    bm.from_mesh(source)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=3, use_grid_fill=True)
    for v in bm.verts:
        u = 0.52 + v.co.x / 1.51
        height = 0.895 + v.co.y * 1.89
        on_petal = petal_position(camera, u, height, *rear_fold)
        offset = (camera.location - on_petal).normalized() * (0.0028 + v.co.z)
        v.co = on_petal + offset
    engraving = bpy.data.meshes.new("Lettering following the curl of the petal")
    bm.to_mesh(engraving)
    bm.free()
    script.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    bpy.data.objects.remove(script, do_unlink=True)
    engraving.materials.append(cream)
    kit.link(bpy.data.objects.new("Everything will go well, written along the petal", engraving))
    glints(camera, rng, 55, (1.65, 2.5), (0.0005, 0.00225), (-0.53, 0.53, -0.30, 0.42), "#FFB486", 2.7)
    glints(camera, rng, 20, (1.22, 1.64), (0.0005, 0.00127), (-0.50, 0.50, -0.40, 0.45), "#FFF0CA", 2.1)
    glints(camera, rng, 18, (1.8, 3.1), (0.0005, 0.0010), (-0.46, 0.48, 0.28, 0.43),
           WORDS["encouragement"][2], 2.3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--still", type=int, choices=(1, 2, 3), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--samples", type=int, default=64)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = kit.reset()
    kit.render_setup(scene, int(1920 * args.scale), int(1080 * args.scale), args.samples, bounces=5)
    scene.cycles.adaptive_threshold = 0.065
    scene.cycles.volume_bounces = 0
    scenes = {1: wide, 2: conversation, 3: macro}
    scenes[args.still](scene, random.Random(282 + args.still), garden_materials())
    scene.render.filepath = str(args.out.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
