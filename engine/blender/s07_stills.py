"""Render Song 7 design stills with Blender in background mode.

blender -b -t 4 --python-exit-code 1 --python engine/blender/s07_stills.py -- --still 1 --out work/still-1.png
python engine/blender/post.py work/still-1.png work/still-1.jpg
"""

import argparse
from bisect import bisect_left
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit


CREAM = "#FFF0D4"
TAU = math.tau


def mesh(name, vertices, faces, material, uv=None):
    obj = kit.mesh_obj(name, vertices, faces, material, smooth=True)
    if uv is not None:
        layer = obj.data.uv_layers.new()
        for loop in obj.data.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index]
    return obj


def cord(name, points, radius, material):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, position in zip(spline.points, points):
        point.co = (*position, 1)
    obj = kit.link(bpy.data.objects.new(name, curve))
    obj.data.materials.append(material)
    return obj


def lantern_model():
    """An open, lobed paper shade bound to a turned wooden float."""
    wood = kit.principled("Smoked cedar", "#492530", rough=0.32, bump=0.14, noise_scale=28)
    brass = kit.principled("Patinated brass wire", "#A96838", rough=0.3, metal=0.7)
    paper = kit.paper_mat("Mulberry paper", "#F5D9A5", glow=0.8)
    nodes = paper.node_tree.nodes
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    tex = next(node for node in nodes if node.type == "TEX_COORD")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7
    paper.node_tree.links.new(tex.outputs["UV"], noise.inputs["Vector"])
    shade = nodes.new("ShaderNodeMapRange")
    shade.inputs["To Min"].default_value = 0.22
    shade.inputs["To Max"].default_value = 1.4
    paper.node_tree.links.new(noise.outputs["Fac"], shade.inputs["Value"])
    height = nodes.new("ShaderNodeSeparateXYZ")
    paper.node_tree.links.new(tex.outputs["UV"], height.inputs[0])
    amber = nodes.new("ShaderNodeValToRGB")
    amber.color_ramp.elements[0].color = kit.hex_rgb("#FFAA55")
    amber.color_ramp.elements[1].color = kit.hex_rgb("#FFF1CD")
    amber.color_ramp.elements.new(0.28).color = kit.hex_rgb("#FFD193")
    paper.node_tree.links.new(height.outputs["Y"], amber.inputs[0])
    paper.node_tree.links.new(amber.outputs[0], shader.inputs["Emission Color"])
    paper.node_tree.links.new(shade.outputs["Result"], shader.inputs["Emission Strength"])

    def rim(angle, t):
        radius = (0.216 + 0.079 * math.sin(math.pi * t * 0.92)) * (
            1 + 0.035 * math.cos(8 * angle)
        )
        return (radius * math.cos(angle), radius * math.sin(angle),
                0.06 + 0.455 * t + 0.012 * t ** 4 * math.cos(8 * angle))

    parts = [kit.lathe("Turned cedar float", [
        (0, -0.029), (0.213, -0.029), (0.24, -0.015), (0.25, 0.003),
        (0.25, 0.023), (0.238, 0.041), (0.216, 0.047), (0, 0.047)
    ], (0, 0, 0), wood)]
    columns, rows = 80, 16
    cells = [(i / columns, j / rows) for j in range(rows + 1) for i in range(columns + 1)]
    faces = [(a, a + 1, a + columns + 2, a + columns + 1)
             for j in range(rows) for i in range(columns) for a in [j * (columns + 1) + i]]
    parts.append(mesh("Hand-shaped mulberry paper", [rim(u * TAU, v) for u, v in cells],
                      faces, paper, cells))
    for t in (0, 0.05, 1):
        parts.append(cord("Bound rim", [rim(TAU * i / 96, t) for i in range(97)], 0.006, brass))
    for j in range(8):
        parts.append(cord("Curved frame rib", [rim(TAU * j / 8, i / 24) for i in range(25)],
                          0.0042, wood))

    wax = kit.principled("Ivory wax", "#F3D5A7", rough=0.52)
    parts.append(kit.lathe("Candle", [(0, .045), (.035, .045), (.035, .383),
                                    (.029, .389), (0, .384)], (0, 0, 0), wax, steps=24))
    parts.append(cord("Charred wick", [(0, 0, .386), (.006, 0, .410)], .003, wood))
    flame = kit.emission("Candle flame", "#FFBD57", 13)
    parts.append(kit.lathe("Tapered flame", [(0, .397), (.011, .406), (.017, .427),
                                            (.012, .456), (.005, .48), (0, .502)],
                           (.007, 0, 0), flame, steps=24))
    # The source objects are unlinked. Placed lanterns share their geometry and materials.
    for part in parts:
        bpy.context.scene.collection.objects.unlink(part)
    return parts


def place_lantern(model, x, y, scale, angle, power=0):
    rotation = Matrix.Rotation(angle, 3, "Z")
    for part in model:
        obj = kit.link(part.copy())
        obj.location = Vector((x, y, 0)) + rotation @ (part.location * scale)
        obj.rotation_euler.z = angle
        obj.scale *= scale
    if power:
        kit.point((x, y, 0.29 * scale), "#FFD499", power, 0.075 * scale, "Candle light")


def lake(scene):
    water = kit.principled("Dark violet lake", "#281E37", rough=0.19)
    tree = water.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Coat Weight"].default_value = 0.40
    bsdf.inputs["Coat Roughness"].default_value = 0.13
    tex = tree.nodes.new("ShaderNodeTexCoord")
    stretch = tree.nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (0.72, 4.2, 1)
    tree.links.new(tex.outputs["Object"], stretch.inputs[0])
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.2
    noise.inputs["Detail"].default_value = 2.5
    tree.links.new(stretch.outputs["Vector"], noise.inputs["Vector"])
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.31
    bump.inputs["Distance"].default_value = 0.046
    tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    for name in ("Normal", "Coat Normal"):
        tree.links.new(bump.outputs["Normal"], bsdf.inputs[name])
    mesh("Lake surface", [(-180, -140, 0), (180, -140, 0), (180, 190, 0), (-180, 190, 0)],
         [(0, 1, 2, 3)], water)

    world = bpy.data.worlds.new("Amber dusk")
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    tex = tree.nodes.new("ShaderNodeTexCoord")
    xyz = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(tex.outputs["Normal"], xyz.inputs[0])
    height = tree.nodes.new("ShaderNodeMath")
    height.operation = "ABSOLUTE"
    tree.links.new(xyz.outputs["Z"], height.inputs[0])
    sky = tree.nodes.new("ShaderNodeValToRGB")
    ramp = sky.color_ramp
    ramp.elements[0].color = (1.65, 0.51, 0.12, 1)
    ramp.elements[1].color = kit.hex_rgb("#302443")
    for position, color in [(0.055, "#F1AA60"), (0.20, "#986367"), (0.42, "#624257")]:
        ramp.elements.new(position).color = kit.hex_rgb(color)
    tree.links.new(height.outputs[0], sky.inputs[0])
    # A broad break in the dusk clouds warms the water where it catches the sky.
    stretch = tree.nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (2.0, 2.0, 24.0)
    tree.links.new(tex.outputs["Normal"], stretch.inputs[0])
    cloud = tree.nodes.new("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value = 2.4
    cloud.inputs["Detail"].default_value = 2
    tree.links.new(stretch.outputs[0], cloud.inputs["Vector"])
    modulation = tree.nodes.new("ShaderNodeMapRange")
    modulation.inputs["To Min"].default_value = 0.55
    modulation.inputs["To Max"].default_value = 1.25
    tree.links.new(cloud.outputs["Fac"], modulation.inputs["Value"])

    glow = tree.nodes.new("ShaderNodeValToRGB")
    glow.color_ramp.elements[0].position = 0.0
    glow.color_ramp.elements[0].color = (0.22, 0.072, 0.012, 1)
    glow.color_ramp.elements[1].position = 0.67
    glow.color_ramp.elements[1].color = (0, 0, 0, 1)
    glow.color_ramp.elements.new(0.28).color = (0.145, 0.044, 0.009, 1)
    tree.links.new(height.outputs[0], glow.inputs[0])
    tint = tree.nodes.new("ShaderNodeVectorMath")
    tint.operation = "SCALE"
    tree.links.new(glow.outputs[0], tint.inputs[0])
    tree.links.new(modulation.outputs[0], tint.inputs["Scale"])
    combined = tree.nodes.new("ShaderNodeVectorMath")
    combined.operation = "ADD"
    tree.links.new(sky.outputs[0], combined.inputs[0])
    tree.links.new(tint.outputs[0], combined.inputs[1])
    tree.links.new(combined.outputs[0], tree.nodes["Background"].inputs["Color"])


def shore(rng, near_y):
    """Overlapping wooded headlands with irregular, scalloped crowns."""
    for distance, color, height in [(near_y + 10, "#8D5963", 2.0), (near_y + 5, "#614653", 1.45),
                                    (near_y, "#342938", 1.10)]:
        surface = kit.principled("Wooded bank " + color, color, rough=1,
                                 emit=color, emit_strength=0.38)
        verts = []
        for i in range(281):
            x = (i - 140) * 0.25
            y = distance + 1.3 * math.sin(x * 0.36)
            relief = 0.65 + 0.27 * math.sin(x * 0.47 + distance) + 0.16 * math.sin(x * 0.83)
            z = height * relief + rng.uniform(0.001, 0.16)
            verts.extend([(x, y, -0.02), (x, y + 0.65, z)])
        # The low, irregular ridge continues behind the individual crown silhouettes.
        mesh("Layered wooded shoreline", verts,
             [(i, i + 2, i + 3, i + 1) for i in range(0, len(verts) - 2, 2)], surface)
        if distance != near_y:
            continue
        for i in range(2, len(verts) - 2, 2):
            x, y, z = verts[i + 1]
            radius = rng.uniform(0.075, 0.24)
            crown = kit.uv_sphere("Lakeside foliage", radius, (x, y, z * 0.97), surface, seg=8, rings=5)
            crown.scale = (1.1, 0.9, rng.uniform(1.25, 2.15))


def lily_pad(x, y, radius, angle, leaf, vein):
    def surface(r, a):
        return (x + r * radius * math.cos(a), y + r * radius * math.sin(a),
                0.014 + radius * (0.034 * r ** 2 + 0.03 * r ** 3 * math.sin(6 * a)))
    angles = [angle + 0.16 + i * (TAU - 0.32) / 40 for i in range(41)]
    verts = [surface(0.025, angle)] + [surface(r, a) for r in (0.33, 0.66, 1) for a in angles]
    faces = [(0, i + 1, i + 2) for i in range(40)]
    faces += [(i, i + 41, i + 42, i + 1) for i in range(1, 82) if i % 41]
    obj = mesh("Notched, cupped lily leaf", verts, faces, leaf)
    obj.modifiers.new("Leaf thickness", "SOLIDIFY").thickness = 0.002
    for a in angles[3::5]:
        cord("Fine radiating leaf vein", [Vector(surface(i / 10, a)) + Vector((0, 0, .0015))
                                        for i in range(1, 10)], radius * .0035, vein)


def words(camera, label, quote, location, size):
    for body, offset, scale, font, glow in [
        (label, 0, 1, "jost-latin-700-normal.ttf", 4.8),
        (quote, -0.83, 0.47, "cormorant-garamond-latin-500-italic.ttf", 4.0),
    ]:
        pos = Vector(location) + camera.rotation_euler.to_matrix() @ Vector((0, offset * size, 0))
        mat = kit.glow_glass(body, CREAM, glow, 1.7)
        obj = kit.lit_text(body, pos, size * scale, mat, font=font,
                           extrude=size * scale * .035, bevel=size * scale * .008)
        kit.face_camera(obj, camera.location)


def motes(rng, x, y, count):
    material = kit.emission("Light in the mist", "#FFDAA4", 4.0)
    source = kit.uv_sphere("Mote", 1, (0, 0, 0), material, seg=8, rings=5)
    bpy.context.scene.collection.objects.unlink(source)
    for _ in range(count):
        obj = kit.link(source.copy())
        obj.location = (x + rng.uniform(-1.9, 1.9), y + rng.uniform(-0.25, 2.5),
                        rng.uniform(.09, 1.2))
        obj.scale *= rng.uniform(.002, .009)


def heart_coordinates():
    """Sample the contour by arc length so that the lobes and tip stay readable."""
    contour = []
    for i in range(721):
        t = i * TAU / 720
        contour.append(Vector((16 * math.sin(t) ** 3,
                               13 * math.cos(t) - 5 * math.cos(2*t)
                               - 2 * math.cos(3*t) - math.cos(4*t))))
    lengths = [0]
    for a, b in zip(contour, contour[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    for index in range(60):
        point = contour[bisect_left(lengths, index * lengths[-1] / 60)]
        yield point.x * .32, point.y * .44 + 5.2


def build(scene, still):
    rng = random.Random(707 + still)
    lake(scene)
    lantern = lantern_model()
    kit.sun((0.34, -0.76, -0.28), "#FFC78F", 0.46, angle=12, name="Late sun")
    kit.area((-3.5, -2, 5), (0, 0, 0), "#B9A2F6", 105, 8, "Violet sky fill")

    if still == 3:
        kit.camera((0, -15.2, 7.1), (0, 4.0, 0.20), lens=40, fstop=2.8, focus=20)
        shore(rng, 22)
        kit.mist_volume("Mist over the far bank", (68, 24, 1.6), (0, 20, .76),
                        density=.072, color=kit.hex_rgb("#FFCFAB"))
        for x, y in heart_coordinates():
            place_lantern(lantern, x, y, rng.uniform(.55, .81), rng.uniform(0, TAU))
        for x, y, size in [(-6.1, -.8, 1.05), (-6.8, 1.8, .82), (5.7, 1.0, .83),
                           (6.2, 4.7, .78), (-6.2, 7.9, .8), (5.2, 10.7, .75)]:
            place_lantern(lantern, x, y, size, rng.uniform(0, TAU))
        for _ in range(35):
            place_lantern(lantern, rng.uniform(-24, 24), rng.uniform(13, 20),
                          rng.uniform(.37, .7), rng.uniform(0, TAU))
        return

    shore(rng, 24)
    kit.mist_volume("Low lake mist", (45, 23, .8), (0, 13, .39),
                    density=.047, color=kit.hex_rgb("#FFD6AD"))
    kit.mist_volume("Candle haze", (5.5, 4.0, 1.35), (0, .9, .68),
                    density=.025, color=kit.hex_rgb("#FFCF9C"))
    leaf = kit.principled("Lily leaf", "#536248", rough=.33, bump=.24, noise_scale=35)
    vein = kit.principled("Leaf veins", "#858055", rough=.44)
    petals = [kit.principled("Water lily petal " + c, c, rough=.51, sss=.16)
              for c in ("#B86583", "#DC91A4", "#F4C3C5", "#FBE0C7")]
    if still == 1:
        camera = kit.camera((0, -3.28, .86), (0, .37, .40), lens=46, fstop=2.0, focus=3.65)
        for x, y, size, angle in [(-.48, -.02, 1, .2), (.33, .65, .88, -.18)]:
            place_lantern(lantern, x, y, size, angle, power=3.5)
        words(camera, "Greeting", "“How are you?”", (.31, .35, .97), .252)
        for x, y, radius, angle in [(-.66, -.57, .21, .7), (-.91, -.21, .26, 2.7),
                                    (-.71, .47, .19, .6), (.85, .34, .19, 2.1)]:
            lily_pad(x, y, radius, angle, leaf, vein)
        kit.carnation((-.76, -.31, .037), .23, petals, rng, open_=.92)
    else:
        camera = kit.camera((-.10, -4.35, 1.53), (0, .95, .59), lens=41, fstop=2.2, focus=4.55)
        for x, y, size, angle in [(.68, -.28, 1.23, .35), (-.47, .72, .98, .09),
                                  (1.16, 1.74, .99, .43), (-.98, 2.82, .86, .41),
                                  (.95, 3.46, .84, -.19), (-.52, 4.56, .82, .44),
                                  (.53, 5.6, .78, .11), (.19, 6.7, .76, -.13)]:
            place_lantern(lantern, x, y, size, angle, power=3.5 if y < 2 else 0)
        words(camera, "Concession", "“Please, after you.”", (-.67, .30, 1.26), .31)
        for x, y, radius, angle in [(-1.13, -.66, .30, -.7), (-1.47, -.11, .22, -.3),
                                    (.01, .04, .21, 1.6)]:
            lily_pad(x, y, radius, angle, leaf, vein)
        kit.carnation((-1.15, -.51, .048), .24, petals, rng, open_=.84)
    for _ in range(36):
        distance = rng.uniform(9.5, 22)
        place_lantern(lantern, rng.uniform(-.60, .60) * distance, distance,
                      rng.uniform(.34, .68), rng.uniform(0, TAU))
    motes(rng, 0, .34, 47)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--still", type=int, choices=(1, 2, 3), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--scale", type=int, choices=range(10, 101), default=100)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    scene = kit.reset()
    kit.render_setup(scene, samples=args.samples, bounces=5)
    scene.cycles.blur_glossy = 0.3
    scene.render.resolution_percentage = args.scale
    build(scene, args.still)
    scene.render.filepath = str(args.out.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
