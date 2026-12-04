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
from mathutils.noise import fractal

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "styles" / "s02_garden")]
import kit
from garden_s02 import WORDS, petal_grid, rose_head

PALETTES = {
    "ruby": ("#551227", "#991B40", "#C44362", "#E27589"),
    "coral": ("#863244", "#C15262", "#E97678", "#F8A79B"),
    "cream": ("#A9624E", "#D29A7D", "#F0C7AF", "#F9E3CF"),
    "blush": ("#722741", "#AF4D67", "#D5798D", "#ECA3AD"),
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
        serration = 1 - 0.22 * (j % 2)
        width = length * 0.30 * math.sin(math.pi * v) ** 0.85 * serration + 0.0002
        for i in range(7):
            u = i / 3 - 1
            verts.append((length * v, u * width, length * (0.24 * math.sin(math.pi * v)
                                                            - 0.17 * u * u * math.sin(math.pi * v))))
    obj = kit.mesh_obj("Serrated leaflet", verts, petal_grid(7, 17), material, smooth=True)
    obj.location = origin
    obj.rotation_euler = Vector(direction).to_track_quat("X", "Z").to_euler()
    axis = obj.rotation_euler.to_matrix()
    for v in (0.24, 0.42, 0.60, 0.75):
        for side in (-1, 1):
            coords = [Vector((length * (v + t * 0.12),
                              side * length * 0.23 * math.sin(math.pi * v) * t,
                              length * (0.24 - 0.09 * t * t) *
                              math.sin(math.pi * (v + t * 0.12)) + 0.0006))
                      for t in (0, 0.5, 1)]
            strand("Fine lateral leaf vein", [origin + axis @ co for co in coords], vein, length * 0.0023)
    strand("Leaf midrib", [origin + axis @ Vector((length * v, 0, length * 0.24 *
                                                  math.sin(math.pi * v) + 0.0007))
                           for v in (0, 0.25, 0.5, 0.75, 0.98)], vein, length * 0.008)


def petal_material(name, color, roughness):
    material = kit.principled(name, color, roughness, sss=0.27)
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.40, 0.28)
    bsdf.inputs["Subsurface Scale"].default_value = 0.004
    bsdf.inputs["Specular IOR Level"].default_value = 0.25
    bsdf.inputs["Sheen Weight"].default_value = 0.20
    bsdf.inputs["Sheen Roughness"].default_value = 0.58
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
    vein_coord = nodes.new("ShaderNodeVectorMath")
    vein_coord.operation = "MULTIPLY"
    vein_coord.inputs[1].default_value = (13, 0.92, 1)
    links.new(uv.outputs["UV"], vein_coord.inputs[0])
    veins = nodes.new("ShaderNodeTexVoronoi")
    veins.feature = "DISTANCE_TO_EDGE"
    veins.inputs["Scale"].default_value = 3.9
    links.new(vein_coord.outputs[0], veins.inputs["Vector"])
    vein_profile = nodes.new("ShaderNodeValToRGB")
    vein_profile.color_ramp.elements[0].position = 0.02
    vein_profile.color_ramp.elements[0].color = (0.69, 0.53, 0.52, 1)
    vein_profile.color_ramp.elements[1].position = 0.17
    links.new(veins.outputs["Distance"], vein_profile.inputs[0])
    dyed = nodes.new("ShaderNodeMixRGB")
    dyed.name = "Pigment and vascular grain"
    dyed.blend_type = "MULTIPLY"
    dyed.inputs[0].default_value = 0.6
    links.new(pigment.outputs["Color"], dyed.inputs[1])
    links.new(vein_profile.outputs[0], dyed.inputs[2])
    links.new(dyed.outputs[0], bsdf.inputs["Base Color"])
    relief = nodes.new("ShaderNodeBump")
    relief.inputs["Distance"].default_value = 0.00074
    relief.inputs["Strength"].default_value = 0.20
    links.new(vein_profile.outputs[0], relief.inputs["Height"])
    links.new(bump.outputs["Normal"], relief.inputs["Normal"])
    links.new(relief.outputs["Normal"], bsdf.inputs["Normal"])
    # Light passing through the thin petal margins.
    translucent = nodes.new("ShaderNodeBsdfTranslucent")
    links.new(dyed.outputs[0], translucent.inputs["Color"])
    mix = nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = 0.15
    links.new(bsdf.outputs[0], mix.inputs[1])
    links.new(translucent.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    return material


def rose(location, scale, opened, tilt, palette, rng, dew, leaf_mat, vein, drops):
    petals = 30
    nu, nv = (19, 23) if drops else (9, 12)
    verts, faces = rose_head(rng, petals, nu, nv, opened, scale)
    for index, (x, y, z) in enumerate(verts):
        petal = index // (nu * nv)
        u = (index % nu) / (nu - 1)
        v = ((index // nu) % nv) / (nv - 1)
        rim = v ** 4.5
        curl = scale * rim * (0.035 * math.sin(u * 8 + petal * 1.7)
                              + 0.013 * math.sin(u * 17 + petal * 2.1))
        radius = max(0.001, math.hypot(x, y))
        verts[index] = (x + curl * x / radius, y + curl * y / radius, z + curl * 0.59)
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
        bead.location = location + rotation @ (p + normal * radius * 0.70)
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
                              noise_scale=55, bump=0.27, bump_scale=145, sss=0.08)
    frosted = kit.principled("Hoarfrost over leaf", "#697F9A", 0.45, noise=0.74,
                             noise_scale=44, bump=0.25, bump_scale=195)
    vein = kit.principled("Rose stems", "#52654B", 0.5, noise=0.34, bump=0.2, bump_scale=110)
    water = kit.principled("Thawing clear water", "#E6F3FF", 0.045, transmission=1)
    drops = water.node_tree.nodes["Principled BSDF"]
    drops.inputs["IOR"].default_value = 1.333
    drops.inputs["Coat Weight"].default_value = 0.19
    drops.inputs["Coat Roughness"].default_value = 0.047
    dew = kit.uv_sphere("Dew geometry", 1, (0, 0, -20), water, 24, 14)
    return petals, leaf_mat, frosted, vein, dew


def look(location, target, lens, aperture, focus):
    camera = kit.camera(location, target, lens=lens, fstop=aperture, focus=focus)
    bpy.context.view_layer.update()
    return camera


def skyline(scene, camera, colors, landscape=False):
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
    if landscape:
        hills()
        return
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


def hills():
    """Rounded hills with actual slopes, gullies and increasingly blue distant air."""
    for k, (distance, elevation, rock, haze) in enumerate((
        (34, 4.6, "#414A4E", "#273140"),
        (57, 8.6, "#3B4052", "#4B536E"),
        (86, 12.6, "#45485E", "#666D88"),
    )):
        verts = []
        nx, ny = 211, 56
        for row in range(ny):
            t = row / (ny - 1)
            y = distance + (t - 0.5) * (25 + 5 * k)
            slope = math.sin(math.pi * t) ** 1.5
            for col in range(nx):
                x = (col / (nx - 1) - 0.5) * (86 + 32 * k)
                hill_noise = fractal(Vector((x * 0.043 + k * 6.4, y * 0.060, k + 1.6)), 0.85, 2.02, 4)
                foothill = 0.22 * math.sin(x * 0.14 + k)
                h = -1.0 + max(0, elevation * (0.78 + foothill + hill_noise * 0.50)) * slope
                verts.append((x, y, h))
        stone = kit.principled(f"Weathered hillside {k + 1}", rock, 0.93, noise=0.45,
                               noise_scale=0.5, bump=0.24, bump_scale=1.5,
                               emit=haze, emit_strength=0.13 + 0.17 * k)
        kit.mesh_obj("Rounded and weathered ridge", verts, petal_grid(nx, ny), stone, smooth=True)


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
    soil = kit.principled("Granular frost over soil", "#5D574E", 0.91)
    nodes, links = soil.node_tree.nodes, soil.node_tree.links
    bsdf = nodes["Principled BSDF"]
    coord = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.75
    noise.inputs["Detail"].default_value = 3
    links.new(coord.outputs["Object"], noise.inputs[0])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = kit.hex_rgb("#403C31")
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = kit.hex_rgb("#AAA896")
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    sheltered = nodes.new("ShaderNodeAttribute")
    sheltered.attribute_name = "Snow cover"
    pigment = nodes.new("ShaderNodeMixRGB")
    pigment.inputs[2].default_value = kit.hex_rgb("#A19C87")
    links.new(sheltered.outputs["Fac"], pigment.inputs[0])
    links.new(ramp.outputs[0], pigment.inputs[1])
    links.new(pigment.outputs[0], bsdf.inputs["Base Color"])
    granular = nodes.new("ShaderNodeTexNoise")
    granular.inputs["Scale"].default_value = 76
    granular.inputs["Detail"].default_value = 2
    links.new(coord.outputs["Object"], granular.inputs[0])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.026
    bump.inputs["Strength"].default_value = 0.39
    links.new(granular.outputs[0], bump.inputs["Height"])
    links.new(bump.outputs[0], bsdf.inputs["Normal"])
    return soil


def terrain(x, y):
    return (0.076 * math.sin(x * 0.9 + y * 0.51) + 0.046 * math.cos(y * 1.24 - x * 0.8)
            + 0.075 * fractal(Vector((x * 0.70, y * 0.67, 1.44)), 0.9, 2.0, 3))


def arc(y):
    return 1.14 * math.sin(y * 0.22 + 0.5)


def field():
    verts = []
    for j in range(196):
        y = (j - 22) * 0.24
        for i in range(185):
            x = (i - 92) * 0.26
            bank = 0.20 * min(1.0, abs(x - arc(y)) * 0.32)
            verts.append((x, y, terrain(x, y) + bank))
    ground = kit.mesh_obj("Undulating frost and bare earth", verts, petal_grid(185, 196), frost_soil(), smooth=True)
    snow = ground.data.attributes.new("Snow cover", "FLOAT", "POINT")
    for idx, (x, y, _) in enumerate(verts):
        taper = 1.0 + 0.13 * math.sin(y * 3.7 + x * 1.6) + 0.08 * math.cos(x * 4 - y)
        weight = min(1.0, max(0.0, (taper - abs(x - arc(y))) / 0.95))
        snow.data[idx].value = 0.57 * weight * weight * (3 - 2 * weight)
    return ground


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


def frosted_beds(rng, foliage, frost, stem):
    """Two banks of woody roses with distinct branching silhouettes and closed buds."""
    buds = [([], []) for _ in range(3)]
    stems, leaves = [], [([], []), ([], [])]
    for side in (-1, 1):
        for index in range(50):
            y = rng.uniform(-5.8, 23)
            spacing = rng.uniform(1.72, 6.6) if index > 13 else rng.uniform(1.8, 3.05)
            x = arc(y) + side * spacing
            origin = Vector((x, y, terrain(x, y) + 0.17))
            height = rng.uniform(0.50, 1.46) * (1.15 if index < 14 else 0.88)
            for branch in range(rng.randrange(5, 8)):
                angle = rng.uniform(0, math.tau)
                direction = Vector((math.cos(angle), math.sin(angle), 0))
                tip = origin + direction * height * rng.uniform(0.25, 0.65)
                tip.z += height * rng.uniform(0.58, 1.21)
                elbow = origin.lerp(tip, 0.52) + direction * height * 0.12
                stem_radius = height * rng.uniform(0.012, 0.020)
                stems.append((origin, elbow, tip, stem_radius))
                if (index + branch) % 3 != 1:
                    variant = (index + branch) % len(buds)
                    bud_v, bud_f = rose_head(rng, petals=9 + variant * 3, nu=6, nv=8,
                                              opened=0.018 + variant * 0.066,
                                              scale=height * rng.uniform(0.083, 0.153))
                    transform = Euler((rng.uniform(-0.38, 0.38), rng.uniform(-0.45, 0.45), angle)).to_matrix()
                    verts, faces = buds[variant]
                    start = len(verts)
                    verts.extend(tip + transform @ Vector(v) for v in bud_v)
                    faces.extend(tuple(start + j for j in face) for face in bud_f)
                for layer in range(2, 7):
                    joint = elbow.lerp(tip, layer / 7) if layer >= 4 else origin.lerp(elbow, layer / 4)
                    azimuth = angle + layer * 2.04
                    for leaflet in (-1, 0, 1):
                        axis = Vector((math.cos(azimuth + leaflet * 0.97),
                                       math.sin(azimuth + leaflet * 0.97),
                                       rng.uniform(-0.12, 0.63)))
                        leaf_rot = axis.to_track_quat("X", "Z")
                        length = height * rng.uniform(0.16, 0.28) * (1 if leaflet == 0 else 0.83)
                        verts, faces = leaves[(layer + leaflet + branch) % 4 == 0]
                        start = len(verts)
                        for row in range(9):
                            v = row / 8
                            w = (0.24 * math.sin(math.pi * v) ** 0.83) * (1 - 0.14 * (row % 2))
                            for u in (-1, 0, 1):
                                p = Vector((length * v, length * w * u,
                                            length * math.sin(math.pi * v) * (0.20 - 0.15 * abs(u))))
                                verts.append(joint + leaf_rot @ p)
                        faces.extend(tuple(start + j for j in face) for face in petal_grid(3, 9))
    for (verts, faces), material in zip(leaves, (foliage, frost)):
        kit.mesh_obj("Compound leaves with serrated margins", verts, faces, material, smooth=True)
    for (verts, faces), color in zip(buds, ("#8B929F", "#ACA6AF", "#807B85")):
        material = kit.principled("Closed bud with pale frost", color, 0.64, noise=0.34,
                                  noise_scale=21, bump=0.16, bump_scale=120)
        kit.mesh_obj("Closed buds on the branching canes", verts, faces, material, smooth=True)

    curves = bpy.data.curves.new("Rooted arching canes", "CURVE")
    curves.dimensions = "3D"
    curves.resolution_u = 5
    curves.bevel_depth = 0.013
    curves.bevel_resolution = 1
    for origin, elbow, tip, width in stems:
        stem_curve = curves.splines.new("BEZIER")
        stem_curve.bezier_points.add(2)
        for point, location, taper in zip(stem_curve.bezier_points, (origin, elbow, tip), (1.0, 0.75, 0.39)):
            point.co = location
            point.handle_left_type = point.handle_right_type = "AUTO"
            point.radius = width / curves.bevel_depth * taper
    kit.link(bpy.data.objects.new("Branching rose canes", curves)).data.materials.append(stem)


def garden_floor(rng):
    # Dark soil and frost show between stones, grass litter and fallen rose leaves.
    rock = kit.principled("Frosted gravel", "#999383", 0.82, noise=0.55, noise_scale=36,
                          bump=0.27, bump_scale=100)
    pebble = kit.uv_sphere("Pebble source", 1, (0, 0, -10), rock, 8, 6)
    for i, v in enumerate(pebble.data.vertices):
        v.co *= 0.79 + 0.31 * math.sin(i * 1.8) ** 2
    stone_mesh = ([tuple(v.co) for v in pebble.data.vertices], [tuple(f.vertices) for f in pebble.data.polygons])
    gravel = []
    for _ in range(1800):
        y = rng.uniform(-6.2, 20)
        x = arc(y) + rng.uniform(-1.57, 1.57)
        if rng.random() < 0.44 and abs(x - arc(y)) < 0.56:
            continue
        radius = rng.uniform(0.014, 0.082)
        ground = terrain(x, y) + 0.20 * min(1.0, abs(x - arc(y)) * 0.32)
        gravel.append(((x, y, ground + radius * 0.20),
                       (radius, radius * rng.uniform(0.56, 1.13), radius * rng.uniform(0.28, 0.65))))
    scatter("Loose frost-gravel on the footpath", gravel, rock, stone_mesh)
    grass = kit.principled("Straw and dried grass under frost", "#777061", 0.86, noise=0.37,
                           noise_scale=12)
    verts, faces = [], []
    for _ in range(2600):
        y = rng.uniform(-6.5, 19)
        x = arc(y) + rng.choice((-1, 1)) * rng.uniform(1.08, 7.9)
        base = Vector((x, y, terrain(x, y) + 0.20 * min(1, abs(x - arc(y)) * 0.32)))
        h = rng.uniform(0.03, 0.27)
        theta = rng.uniform(0, math.tau)
        d = Vector((math.cos(theta), math.sin(theta), 0))
        width = rng.uniform(0.003, 0.014)
        sideways = d.cross(Vector((0, 0, 1))) * width
        mid = base + d * h * 0.18 + Vector((0, 0, 0.55 * h))
        tip = base + d * h * 0.56 + Vector((0, 0, h))
        i = len(verts)
        verts.extend((base - sideways, base + sideways, mid + sideways * 0.7,
                      mid - sideways * 0.7, tip))
        faces.extend(((i, i+1, i+2, i+3), (i+3, i+2, i+4)))
    kit.mesh_obj("Bent grass and fine litter under the rose beds", verts, faces, grass, smooth=True)


def camera_letters(camera, body, position, size, material, font, spacing=1.0):
    text = kit.lit_text(body, position, size, material, font, extrude=size * 0.010,
                        bevel=0, spacing=spacing, name=body)
    text.data.resolution_u = 16
    text.rotation_euler = camera.rotation_euler
    bpy.context.view_layer.update()
    return text


def letter_grains(text, rng, material, count, radius, depth_offset, bead_shape=None):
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
    scatter("Small glints along the lettering", grains, material, bead_shape)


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
    camera = look((-0.58, -7.4, 2.15), (0.22, 2.7, 0.99), 41, 3.2, 6.35)
    skyline(scene, camera, ("#1C2655", "#A16C90", "#535A91"), landscape=True)
    kit.sun((-0.55, -0.38, -0.56), "#B8CBFF", 1.22, 8, "Cool grazing moonlight")
    kit.area((4.9, 1.8, 4.1), (-0.8, -0.7, 1.15), "#8DADFF", 805, 4.0, "Moon rim on both beds")
    kit.area((-1.60, -3.4, 2.25), (-1.95, -0.9, 0.85), "#FFD0A7", 112, 1.9,
             "First warmth answering the moonlight")
    kit.area((0.5, -4.6, 3.7), (2.4, -0.6, 0.96), "#B4BBEF", 345, 4.2, "Soft fill across the path")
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
    kit.uv_sphere("Moon above the garden", 1.62, frame(camera, 0.33, 0.426, 79), moon, 48, 24)
    field()
    petals, foliage, frost, stem, dew = mats
    frosted_beds(rng, foliage, frost, stem)
    garden_floor(rng)
    # The two beds are composed of rooted clusters, with cool closed buds behind
    # the colored blooms and the strongest warmth beginning at the left bank.
    flowering = (
        (-0.375, -0.27, 5.3, 0.35, "coral", 0.83),
        (-0.26, -0.34, 5.9, 0.25, "cream", 0.59),
        (-0.45, -0.39, 5.8, 0.29, "blush", 0.61),
        (-0.305, -0.23, 7.1, 0.31, "ruby", 0.70),
        (-0.22, -0.15, 8.0, 0.23, "blush", 0.34),
        (-0.37, -0.13, 8.4, 0.31, "cream", 0.34),
        (0.33, -0.27, 5.8, 0.32, "blush", 0.71),
        (0.432, -0.34, 5.9, 0.30, "cream", 0.65),
        (0.265, -0.40, 5.7, 0.21, "coral", 0.50),
        (0.31, -0.22, 7.6, 0.26, "coral", 0.38),
        (0.43, -0.18, 7.7, 0.23, "ruby", 0.27),
        (0.23, -0.13, 8.3, 0.23, "ice", 0.12),
        (0.37, -0.10, 8.6, 0.21, "blush", 0.21),
    )
    for x, y, depth, size, color, openness in flowering:
        rose(frame(camera, x, y, depth), size, openness, rng.uniform(0.34, 0.83),
             petals[color], rng, dew, foliage, stem, 13)
    reflect = kit.area((-2.8, -5.8, 2.0), (-2.1, -1.7, 0.84), "#E0E8FF", 420, 0.65,
                       "Moon reflected in the foreground dew")
    reflect.data.diffuse_factor = 0.10
    kit.mist_volume("Mist lifting between the beds", (28, 45, 1.8), (0, 13, 1.11), 0.014)
    kit.mist_volume("Low mist in front of the hills", (75, 15, 4.0), (0, 23, 2.1), 0.028)

    moonlight = kit.glow_glass("Moonlight in the clearing", "#E5EBFF", 2.9, 1.4)
    inscription = camera_letters(camera, WORDS["respect"][0].title(),
                                 frame(camera, -0.015, 0.095, 8.1), 0.91, moonlight,
                                 "cormorant-garamond-latin-600-italic.ttf")
    inscription.rotation_euler.rotate_axis("Z", 0.06)
    bpy.context.view_layer.update()
    letter_grains(inscription, rng, kit.emission("Indigo refractions", WORDS["respect"][2], 2.3),
                  280, 0.009, 0.024)
    glints(camera, rng, 79, (5, 18), (0.00035, 0.0016), (-0.48, 0.48, -0.42, 0.35), "#BCD3FF", 2.2)
    glints(camera, rng, 22, (4.8, 10.5), (0.00031, 0.00105), (-0.49, -0.12, -0.43, 0.03), "#FFE0BF", 2.1)


def conversation(scene, rng, mats):
    camera = look((0, -2.22, 1.03), (0, 0, 0.93), 46, 2.8, 2.25)
    skyline(scene, camera, ("#202746", "#9B718C", "#4B567C"))
    petals, green, frost, vein, dew = mats
    field()
    reflection = kit.area((-0.29, -1.78, 1.83), (0, 0, 0.98), "#E1E9FF", 110, 0.42,
                          "Moonlight reflected in the drops")
    reflection.data.diffuse_factor = 0.12
    kit.area((-0.4, 0.6, 1.9), (0, 0, 0.92), "#A9C8FF", 48, 0.92, "Moon rim")
    first = frame(camera, -0.26, -0.22, 2.19)
    other = frame(camera, 0.27, -0.18, 2.24)
    rose(first, 0.220, 0.92, 0.94, petals["ruby"], rng, dew, green, vein, 25)
    rose(other, 0.168, 0.20, 0.62, petals["ice"], rng, dew, frost, vein, 16)
    kit.point(first + Vector((0.06, -0.25, 0.23)), "#FFAF86", 12, 0.18, "Warmth from the open rose")
    kit.point(other + Vector((-0.19, -0.19, 0.25)), "#FFC697", 7.7, 0.14, "Warmth answering on the bud")
    beds = [(rng.uniform(-3.5, 3.5), rng.uniform(0.9, 6.0), rng.uniform(0.09, 0.17), False)
            for _ in range(58)]
    quick_bushes(rng, beds, PALETTES, frost)
    kit.mist_volume("Garden mist", (9, 10, 2.3), (0, 2.3, 0.8), 0.029)
    phrase = WORDS["inclusiveness"][1][0].split(".")[0].lstrip("“") + "."
    pearl = kit.principled("Dew with refracted moonlight", "#E8F3E0", 0.13, transmission=0.65,
                           emit="#FFE9C6", emit_strength=1.8)
    pearl.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.333
    bead_mesh = kit.uv_sphere("Floating dew geometry", 1, (0, 0, -20), pearl, 8, 5)
    bead_shape = ([tuple(v.co) for v in bead_mesh.data.vertices],
                  [tuple(f.vertices) for f in bead_mesh.data.polygons])
    template = kit.emission("Faint optical overlap in the densest dew", "#FFEDD3", 0.39)
    script = camera_letters(camera, phrase, frame(camera, 0.015, 0.16, 2.24), 0.177,
                            template, "cormorant-garamond-latin-600-italic.ttf")
    script.rotation_euler.rotate_axis("Z", 0.10)
    bpy.context.view_layer.update()
    letter_grains(script, rng, pearl, 2300, 0.0025, 0.005, bead_shape)
    accent = kit.glow_glass("Green glints in the dew", WORDS["inclusiveness"][2], 1.6, 1.3)
    letter_grains(script, rng, accent, 110, 0.0015, 0.010, bead_shape)
    bridge = []
    for i in range(71):
        u = i / 70
        position = frame(camera, -0.246 + 0.50 * u,
                         0.023 + 0.126 * math.sin(math.pi * u) - 0.070 * u + rng.uniform(-0.008, 0.008),
                         2.27 + 0.09 * u)
        radius = rng.uniform(0.0014, 0.0048)
        bridge.append((position, (radius, radius, radius)))
    scatter("Dew carrying warmth from rose to rose", bridge, pearl, bead_shape)
    glints(camera, rng, 62, (2.65, 5.0), (0.0003, 0.0025), (-0.51, 0.51, -0.39, 0.39), "#AEC8FF", 2.2)
    glints(camera, rng, 29, (1.85, 2.7), (0.00032, 0.00116), (-0.42, 0.40, -0.34, 0.29), "#FFCF95", 3.2)


def petal_position(camera, u, v):
    """A single ovate outer petal, opening from its narrow heel to a reflexed lip."""
    across = 2 * u - 1
    spread = 0.16 + 0.78 * math.sin(math.pi * 0.52 * v) ** 0.78
    x = -0.18 * (1 - v) + across * spread * (0.66 + 0.033 * across)
    rim = (0.105 - 0.47 * abs(across + 0.10) ** 2.1
           + 0.077 * math.sin(across * 3.2 + 0.4)
           + 0.012 * math.sin(across * 15 + 0.2))
    y = -0.61 * (1 - v) + rim * v - 0.16 * math.sin(math.pi * v)
    y += v ** 9 * (0.0026 * math.sin(81 * u) + 0.002 * math.cos(167 * u))
    z = (1.55 - 0.30 * v + 0.078 * math.sin(math.pi * v)
         + 0.055 * across ** 2 + 0.027 * across + 0.031 * v ** 16)
    return frame(camera, x, y, z)


def outer_petal(camera, material):
    nu, nv = 181, 79
    verts = [petal_position(camera, i / (nu - 1), j / (nv - 1)) for j in range(nv) for i in range(nu)]
    petal = kit.mesh_obj("One reflexed outer rose petal", verts, petal_grid(nu, nv), material, smooth=True)
    uv = petal.data.uv_layers.new(name="Petal direction")
    uv.uv.foreach_set("vector", [value for loop in petal.data.loops for value in
                                 ((loop.vertex_index % nu) / (nu - 1), (loop.vertex_index // nu) / (nv - 1))])
    shell = petal.modifiers.new("Petal edge thickness", "SOLIDIFY")
    shell.thickness = 0.00055
    return verts, nu, nv


def macro_petal(name, color):
    mat = petal_material(name, color, 0.41)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    color_ramp = nodes["Pigment and vascular grain"]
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
    bump.inputs["Distance"].default_value = 0.0015
    shader.inputs["Sheen Weight"].default_value = 0.39
    shader.inputs["Subsurface Scale"].default_value = 0.011
    return mat


def petal_fuzz(camera, rng, count):
    fibers = bpy.data.curves.new("Pale microfibers at the rim", "CURVE")
    fibers.dimensions = "3D"
    fibers.bevel_depth = 0.00012
    fibers.bevel_resolution = 0
    for _ in range(count):
        u, v = rng.uniform(0.13, 0.89), rng.uniform(0.975, 1.0)
        p = petal_position(camera, u, v)
        q = petal_position(camera, u + 0.004, v)
        r = petal_position(camera, u, v + 0.004)
        toward = (q-p).cross(r-p).normalized()
        if toward.dot(camera.location - p) < 0:
            toward.negate()
        length = rng.uniform(0.0007, 0.0030)
        spline = fibers.splines.new("POLY")
        spline.points.add(2)
        direction = (r-p).normalized()
        for i, point in enumerate(spline.points):
            t = i / 2
            co = p + toward * (length * t) + direction * (length * t ** 2 * 0.7)
            point.co = (*co, 1.0)
            point.radius = 1.0 - 0.90 * t
    hair = kit.principled("Translucent petal fibers", "#ECC1AE", 0.73, sss=0.22)
    kit.link(bpy.data.objects.new("Fine rim fuzz catching grazing light", fibers)).data.materials.append(hair)


def macro(scene, rng, mats):
    camera = look((0, -1.08, 1.53), (0, 0, 0.92), 69, 2.35, 1.32)
    skyline(scene, camera, ("#291F46", "#735877", "#454667"))
    _, foliage, _, vein, dew = mats
    water = dew.data.materials[0].node_tree.nodes["Principled BSDF"]
    water.inputs["Base Color"].default_value = kit.hex_rgb("#FAF8FF")
    water.inputs["Coat Weight"].default_value = 0.27
    water.inputs["Coat Roughness"].default_value = 0.054
    water.inputs["Transmission Weight"].default_value = 0.92

    # The in-focus petal opens in front of the same bloom's softly layered cup.
    inner_petals = [kit.principled("Soft rose behind the focal rim", tint, 0.54, sss=0.14)
                    for tint in ("#63243B", "#943D58", "#C4687D", "#DB93A0")]
    rose(frame(camera, 0.072, -0.23, 1.92), 0.325, 0.81, 0.80, inner_petals,
         random.Random(308), dew, foliage, vein, 0)
    surface, nu, nv = outer_petal(camera, macro_petal("Velvet rose petal", "#C36177"))
    petal_fuzz(camera, random.Random(47), 670)
    kit.area((-0.51, -0.25, 1.92), (0, 0.22, 1.05), "#B9CBFF", 25, 0.41, "Moon rim grazing the petal")
    kit.area((0.49, 0.51, 1.4), (0.05, 0.19, 0.96), "#FFBA95", 14, 0.42, "Warmth through the rose")
    kit.area((0.33, -0.59, 1.21), (0, 0.01, 0.87), "#F9D8D0", 4.7, 0.44, "Soft front fill")
    catchlight = kit.area((-0.32, -0.82, 1.65), (0.0, 0.04, 0.91), "#E0EBFF", 66, 0.28,
                          "Wide moonlight reflection in the dew")
    catchlight.data.diffuse_factor = 0.08
    primary_drops = [(0.28, 0.85, 0.025), (0.35, 0.80, 0.013), (0.44, 0.90, 0.009),
                     (0.55, 0.84, 0.012), (0.68, 0.89, 0.007), (0.76, 0.78, 0.010)]
    finer_drops = []
    for u, v, _ in primary_drops:
        for _ in range(5):
            lu, lv = u + rng.uniform(-0.042, 0.042), v + rng.uniform(-0.09, 0.045)
            finer_drops.append((lu, lv, rng.uniform(0.0012, 0.0048)))
    for u, v, radius in primary_drops + finer_drops:
        q = round(v * (nv - 2)) * nu + round(u * (nu - 2))
        p = surface[q]
        n = (surface[q + 1] - p).cross(surface[q + nu] - p).normalized()
        if n.dot(camera.location - p) < 0:
            n.negate()
        bead = dew.copy()
        bead.location = p + n * radius * 0.69
        bead.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
        bead.scale = (radius * 1.10, radius, radius * 0.79)
        kit.link(bead)
    phrase = WORDS["encouragement"][1][1].rstrip("”")
    cream = kit.glow_glass("Warm cream light in a rose petal", "#FFE3C5", 2.25, 1.3)
    script = camera_letters(camera, phrase, frame(camera, 0, 0, 1.32), 0.058, cream,
                            "cormorant-garamond-latin-600-normal.ttf", spacing=1.03)
    source = script.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    bm = bmesh.new()
    bm.from_mesh(source)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=3, use_grid_fill=True)
    for v in bm.verts:
        u = 0.51 + v.co.x / 0.95
        height = 0.945 + v.co.y * 1.82
        on_petal = petal_position(camera, u, height)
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
