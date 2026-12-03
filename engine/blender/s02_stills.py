"""Three close views of the moonlit rose garden, made in Blender Cycles.

blender -b -P engine/blender/s02_stills.py -- --still 1 --out still.png
python3 engine/blender/post.py still.png still-1.jpg
"""

import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "styles" / "s02_garden")]
import kit
from garden_s02 import WORDS, carnation_head, petal_grid, rose_head


# Screen positions are offsets from center, as fractions of frame width/height.
# Each bloom includes its own depth, opening, tilt toward camera, and color.
SHOTS = {
    1: ("Respect", -0.17, 48, [
        (0.18, -0.075, 1.09, 0.117, 0.76, 1.03, "carmine"),
        (-0.28, -0.37, 1.13, 0.073, 0.19, 0.76, "frost"),
        (0.39, -0.39, 1.28, 0.066, 0.26, 0.60, "frost"),
    ]),
    2: ("Inclusiveness", 0.17, 46, [
        (-0.22, -0.11, 1.09, 0.121, 0.66, 1.04, "blush"),
        (0.10, -0.35, 1.12, 0.084, 0.30, 0.80, "frost"),
        (-0.38, -0.33, 1.28, 0.061, 0.95, 0.89, "carmine"),
        (0.35, -0.36, 1.30, 0.069, 0.77, 0.89, "peach"),
    ]),
    3: ("Encouragement", 0.0, 43, [
        (-0.10, -0.218, 1.09, 0.075, 1.0, 1.04, "peach"),
        (0.21, -0.26, 1.11, 0.076, 0.89, 1.04, "carmine"),
        (-0.31, -0.29, 1.14, 0.069, 0.88, 1.05, "blush"),
        (0.40, -0.42, 1.18, 0.063, 0.98, 0.99, "coral"),
        (-0.43, -0.44, 1.35, 0.073, 0.92, 0.86, "coral"),
    ]),
}

PALETTES = {
    "carmine": ("#63112D", "#AD254F", "#DF5370", "#F9869F"),
    "blush": ("#812D54", "#C45475", "#EE8FA3", "#F9B5BD"),
    "peach": ("#AA5147", "#E78A72", "#F7B29C", "#FFD8BF"),
    "frost": ("#404775", "#777DA6", "#ABB1CF", "#D3DDF2"),
    "coral": ("#841A3B", "#BB3659", "#E2647B", "#F998A5"),
}


def on_frame(camera, x, y, depth):
    width = depth * camera.data.sensor_width / camera.data.lens
    return camera.matrix_world @ Vector((x * width, y * width * 9 / 16, -depth))


def expression(camera, label, x):
    _, lines, _ = WORDS[label.lower()]

    cream = kit.glow_glass("Cream letters", "#FFE7C4", 4.3, 1.5)
    ivory = kit.glow_glass("Ivory quote", "#FFF1DC", 3.4, 1.35)
    rows = [(label, 0.282, 0.070, cream, "jost-latin-700-normal.ttf")]
    rows.extend((line, 0.151 - index * 0.068, 0.029, ivory,
                 "cormorant-garamond-latin-600-italic.ttf") for index, line in enumerate(lines))
    for body, y, size, material, font in rows:
        is_label = body == label
        text = kit.lit_text(body, on_frame(camera, x, y, 1.09), size, material, font=font,
                            extrude=size * 0.037, bevel=0 if is_label else size * 0.009)
        if is_label:
            # A bevel crosses the narrow counters in bold Jost.
            text.data.resolution_u = 16
        text.rotation_euler = camera.rotation_euler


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


def rose(location, scale, opened, tilt, color, palette, rng, dew, leaf_mat, vein, drops, detailed=True):
    petals = 30
    nu, nv = (19, 23) if drops else (9, 12)
    if color == "coral":
        verts, faces = carnation_head(rng, scale)
        nu, nv = 5, 6
        faces_per_petal = 20
    else:
        verts, faces = rose_head(rng, petals, nu, nv, opened, scale)
        faces_per_petal = (nu - 1) * (nv - 1)
    obj = kit.mesh_obj("Layered bloom", verts, faces, smooth=True)
    if detailed:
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

    stem_base = Vector((location.x + 0.12, location.y + 0.06, 0))
    bend = location + Vector((0.031, 0.019, -0.13))
    strand("Curved rose stem", [stem_base, bend, location + Vector((0, 0, -0.005))],
           vein, scale * 0.030)
    for side in (-1, 1):
        branch = location + Vector((0.015, 0.040, -scale * (0.90 if side > 0 else 1.05)))
        joint = branch + Vector((side * scale * 0.45, -0.010, scale * 0.11))
        strand("Leaf stalk", [branch, branch.lerp(joint, 0.55), joint], vein, scale * 0.012)
        for dx, dy, dz, factor in ((0.8, 0.19, 0.27, 1.0), (0.25, -0.34, 0.23, 0.72),
                                    (0.37, 0.8, 0.56, 0.64)):
            leaf(joint, (side * dx, dy, dz), scale * factor, leaf_mat, vein)
    for i in range(5):
        angle = i * math.tau / 5
        direction = rotation @ Vector((math.cos(angle), math.sin(angle), -0.48))
        leaf(location - rotation @ Vector((0, 0, scale * 0.10)), direction, scale * 0.22, leaf_mat, vein)


def sky_and_hills(scene, camera):
    world = bpy.data.worlds.new("Violet moonrise")
    scene.world = world
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    coord = nodes.new("ShaderNodeTexCoord")
    height = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coord.outputs["Normal"], height.inputs[0])
    horizon = nodes.new("ShaderNodeMapRange")

    horizon.inputs["From Min"].default_value = -0.32
    horizon.inputs["From Max"].default_value = 0.32
    links.new(height.outputs["Z"], horizon.inputs["Value"])
    colors = nodes.new("ShaderNodeValToRGB")
    stops = colors.color_ramp
    stops.elements[0].color = kit.hex_rgb("#1C264A")
    stops.elements[1].color = kit.hex_rgb("#1C264A")
    for fraction, color in ((0.23, "#414B76"), (0.36, "#766888"), (0.50, "#AC7D93"),
                            (0.64, "#766888"), (0.77, "#414B76")):
        stops.elements.new(fraction).color = kit.hex_rgb(color)
    links.new(horizon.outputs["Result"], colors.inputs[0])
    links.new(colors.outputs["Color"], nodes["Background"].inputs["Color"])
    nodes["Background"].inputs["Strength"].default_value = 0.56


    for index, (depth, elevation, color) in enumerate((
        (30, 0.12, "#565377"), (17, 0.055, "#434569"), (8.5, -0.028, "#272D49"),
    )):
        verts = []
        for row in range(5):
            for i in range(121):
                x = (i - 60) / 80
                ridge = (0.030 * math.sin(x * 13 + index * 2) + 0.019 * math.cos(x * 23 - index)
                         + 0.010 * math.sin(x * 48 + index) + 0.005 * math.cos(x * 137))
                y = elevation + ridge - (0.10 if row > 2 else 0.065) * (row - 2) ** 2
                verts.append(on_frame(camera, x, y, depth * (1 + (row - 2) * 0.055)))
        mat = kit.principled("Moonlit hillside", color, 0.94, emit=color, emit_strength=0.57,
                             noise=0.37, noise_scale=1.8)
        kit.mesh_obj("Layered distant garden ridge", verts, petal_grid(121, 5), mat, smooth=True)


def wet_stone(position, rng):
    stone = kit.principled("Rain-dark slate", "#3C394B", 0.24, noise=0.62, noise_scale=13,
                           bump=0.20, bump_scale=78)
    bsdf = stone.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Coat Weight"].default_value = 0.38
    bsdf.inputs["Coat Roughness"].default_value = 0.15
    moss = kit.principled("Moss in stone joints", "#33453A", 0.68, noise=0.66, noise_scale=85,
                          bump=0.24, bump_scale=130)
    for index in range(13):
        x, y = rng.uniform(-0.24, 0.24), rng.uniform(-0.15, 0.19)
        if index == 0:
            x, y = 0, 0
        z = -0.053 - 0.30 * abs(y) - 0.17 * abs(x)
        rock = kit.uv_sphere("Weathered garden stone", 1, position + Vector((x, y, z)),
                             stone, 26, 14)
        for vertex in rock.data.vertices:
            v = vertex.co
            # Keep a smooth worn top with broken, irregular edges below it.
            distortion = 1 + 0.12 * math.sin(v.x * 12 + v.y * 8) * math.cos(v.z * 5 + index)
            vertex.co = v * distortion
        rock.scale = (0.13, 0.11, 0.052) if index == 0 else (
            rng.uniform(0.033, 0.074), rng.uniform(0.023, 0.062), rng.uniform(0.023, 0.050))
        rock.rotation_euler.z = rng.uniform(0, math.tau)
        if index:
            tuft = kit.uv_sphere("Moss cushion", 1, rock.location + Vector((0, 0, 0.027)), moss, 12, 7)
            tuft.scale = (0.032, 0.018, 0.010)



def lantern(position, hero, rng):
    wet_stone(position, rng)
    metal = kit.principled("Antique bronze", "#A97D50", 0.29, metal=0.82, noise=0.45,
                           noise_scale=54, bump=0.17, bump_scale=220)
    amber = kit.principled("Amber seeded glass", "#FFAD59", 0.32, emit="#FFB065", emit_strength=2.8,
                           noise=0.18, bump=0.075, bump_scale=150)
    kit.lathe("Turned lantern foot", [(0, 0), (0.075, 0), (0.080, 0.007), (0.076, 0.014),
                                      (0.069, 0.018), (0.067, 0.029), (0, 0.030)], position, metal)
    kit.lathe("Lantern glass", [(0.063, 0.028), (0.059, 0.151)], position, amber, steps=24)
    for z, radius in ((0.021, 0.073), (0.036, 0.066), (0.142, 0.063), (0.161, 0.072)):
        kit.lathe("Beaded bronze collar", [(radius - 0.004, z - 0.003), (radius, z - 0.001),
                                            (radius, z + 0.001), (radius - 0.004, z + 0.003)],
                  position, metal)
    for i in range(16):
        angle = i * math.tau / 16
        head = position + Vector((0.069 * math.cos(angle), 0.069 * math.sin(angle), 0.022))
        kit.uv_sphere("Bronze rivet", 0.0028, head, metal, 12, 6)
    kit.lathe("Domed lantern cap", [(0, 0.151), (0.069, 0.151), (0.074, 0.156),
                                     (0.065, 0.165), (0.048, 0.177), (0.021, 0.192),
                                     (0.016, 0.202), (0, 0.205)], position, metal)
    for i in range(8):
        angle = i * math.tau / 8
        coords = [(0.066, angle, 0.026), (0.063, angle, 0.149)]
        coords += [(0.063, angle + 0.27 * math.sin(t * math.pi), 0.149 - t * 0.043)
                   for t in (0.25, 0.50, 0.75, 1.0)]
        strand("Bronze tracery", [position + Vector((r * math.cos(a), r * math.sin(a), z))
                                   for r, a, z in coords], metal, 0.0021)
    strand("Lantern handle", [position + Vector((0.026 * math.cos(t), 0, 0.206 + 0.033 * math.sin(t)))
                                for t in (0, 0.65, 1.57, 2.48, math.pi)], metal, 0.003)
    # The soft key extends the light from the lantern toward the nearest petals.
    kit.point(position + Vector((0, -0.025, 0.185)), "#FFC178", 5, 0.045, "Lantern glow")
    key = hero.lerp(position, 0.50) + Vector((0, -0.23, 0.25))
    kit.point(key, "#FFD3AA", 5.5, 0.13, "Soft lantern bounce")
    kit.area(position + Vector((0, -0.035, 0.105)), position + Vector((0, -0.11, 0)),
             "#FFAC60", 1.9, 0.10, "Amber light on wet stone")


def sparkle_field(camera, rng, still, mats, template):
    # Moonlight glinting on wet foliage beyond the plane of focus.
    for i in range(79):
        x = rng.uniform(-0.63, 0.63)
        y = rng.uniform(-0.50, 0.51)
        if abs(x) < 0.30 and y > 0.04 and i % 4:
            continue
        depth = rng.uniform(1.75, 5.7)
        glint = template.copy()
        glint.data = mats[i % len(mats)]
        glint.location = on_frame(camera, x, y, depth)
        radius = rng.uniform(0.0024, 0.009) * depth / 2.6
        glint.scale = (radius,) * 3
        kit.link(glint)

    for i in range(104):
        x, y = rng.gauss(0, 0.29), rng.uniform(-0.52, 0.52)
        if abs(x - SHOTS[still][1]) < 0.27 and 0.065 < y < 0.34:
            continue
        mote = template.copy()
        mote.data = mats[-1]
        mote.location = on_frame(camera, x, y, rng.uniform(0.73, 1.75))
        mote.scale = (rng.uniform(0.00045, 0.00155),) * 3
        kit.link(mote)


def build(scene, still):
    rng = random.Random(22 + still)
    label, text_x, lens, blooms = SHOTS[still]
    camera = kit.camera((0, -1.05, 0.69), (0, 0, 0.62), lens=lens, fstop=2.2, focus=1.09)
    bpy.context.view_layer.update()
    sky_and_hills(scene, camera)
    kit.area((-0.55, 0.41, 1.23), (0, 0, 0.46), "#9AB5FF", 22, 0.50, "Moonlight")
    kit.area((0.61, 0.15, 0.87), (0, 0, 0.50), "#AFA1E6", 6, 0.48, "Moonlit foliage bounce")
    kit.mist_volume("Thin moonlit haze", (5, 6, 2.8), (0, 1.2, 1.1), 0.027)

    leaf_mat = kit.principled("Satin rose leaves", "#294F40", 0.34, noise=0.60, noise_scale=54,
                              bump=0.13, bump_scale=150, sss=0.11)
    vein = kit.principled("Stems and veins", "#5D7350", 0.51, noise=0.4, bump=0.14, bump_scale=90)
    icy = kit.principled("Frosted leaves", "#697C8B", 0.55, noise=0.60, noise_scale=85,
                         bump=0.24, bump_scale=170)
    dew_mat = kit.principled("Clear dew", "#F1F8FF", 0.065, transmission=1.0)
    dew_mat.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.333
    dew = kit.uv_sphere("Dew source", 1, (0, 0, -5), dew_mat, 16, 10)
    palettes = {name: [petal_material(f"{name} {i}", color, 0.34 + i * 0.018)
                       for i, color in enumerate(colors)] for name, colors in PALETTES.items()}

    for index, (x, y, depth, size, opened, tilt, color) in enumerate(blooms):
        rose(on_frame(camera, x, y, depth), size, opened, tilt, color, palettes[color], rng,
             dew, icy if color == "frost" else leaf_mat, vein,
             0 if color == "coral" else (21 if index == 0 else 8))

    distant = {name: [kit.principled(f"{name} beyond focus", colors[2], 0.56)] * 4
               for name, colors in PALETTES.items()}
    for _ in range(26):
        x = rng.uniform(-0.68, 0.68)
        y = rng.uniform(-0.53, -0.12 if abs(x) < 0.36 else 0.28)
        color = rng.choice(("frost", "frost", "blush") if still == 1 else
                           ("carmine", "blush", "peach", "frost" if still == 2 else "coral"))
        rose(on_frame(camera, x, y, rng.uniform(1.8, 4.8)), rng.uniform(0.052, 0.145),
             0.55 if still == 1 else 0.88, rng.uniform(0.58, 1.20), color, distant[color], rng,
             dew, icy if color == "frost" else leaf_mat, vein, 0, detailed=False)

    lx = -0.34 if still != 2 else 0.35
    lantern(on_frame(camera, lx, -0.28, 1.37), on_frame(camera, blooms[0][0], -0.17, 1.0), rng)
    sparkle_mats = []
    for color, strength in (("#8EAEFF", 2.8), ("#C8DCFF", 4.2), ("#AFA0F5", 1.4),
                            ("#F6BDEA", 1.9), ("#FFE4A9", 5.5)):
        source = kit.uv_sphere("Glint source", 1, (0, 0, -5), kit.emission(color, color, strength), 12, 8)
        sparkle_mats.append(source.data)
    sparkle_field(camera, rng, still, sparkle_mats, source)

    if still == 3:
        mesh = kit.petal_mesh()
        mesh.materials.append(palettes["blush"][2])
        for x, y, depth, size, rotation in ((-0.20, 0.015, 1.16, 0.051, (0.5, 0.1, 2.0)),
                                             (0.32, 0.08, 1.30, 0.066, (1.5, 0.55, -0.5)),
                                             (-0.37, 0.15, 1.24, 0.045, (1.0, -0.4, 0.2)),
                                             (0.39, 0.29, 1.50, 0.055, (1.0, -0.4, 0.9))):
            petal = kit.link(bpy.data.objects.new("Drifting petal", mesh))
            petal.location = on_frame(camera, x, y, depth)
            petal.rotation_euler = rotation
            petal.scale = (size,) * 3

    expression(camera, label, text_x)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--still", type=int, choices=SHOTS, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--samples", type=int, default=64)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = kit.reset()
    kit.render_setup(scene, int(1920 * args.scale), int(1080 * args.scale), args.samples, bounces=6)
    scene.cycles.adaptive_threshold = 0.045
    scene.cycles.volume_bounces = 0
    build(scene, args.still)
    scene.render.filepath = str(args.out.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
