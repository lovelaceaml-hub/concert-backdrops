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


def place_lantern(model, x, y, scale, angle, power=0, warmth=1):
    objects = []
    rotation = Matrix.Rotation(angle, 3, "Z")
    for part in model:
        obj = kit.link(part.copy())
        objects.append(obj)
        obj.location = Vector((x, y, 0)) + rotation @ (part.location * scale)
        obj.rotation_euler.z = angle
        obj.scale *= scale
        if warmth < 1 and part.name == "Hand-shaped mulberry paper":
            mat = obj.data.materials[0].copy()
            shader = next(node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
            emission = shader.inputs["Emission Strength"]
            strength = emission.links[0].from_socket
            dim = mat.node_tree.nodes.new("ShaderNodeMath")
            dim.operation = "MULTIPLY"
            dim.name = "Lantern warmth"
            dim.inputs[1].default_value = warmth
            mat.node_tree.links.new(strength, dim.inputs[0])
            mat.node_tree.links.new(dim.outputs[0], emission)
            obj.material_slots[0].link = "OBJECT"
            obj.material_slots[0].material = mat
    if power:
        objects.append(kit.point((x, y, 0.29 * scale), "#FFD499", power, 0.075 * scale, "Candle light"))
    return objects


def lake(scene, still):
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
    # The wakes are part of the water normal, so they catch the sky and candlelight.
    normal = bump.outputs["Normal"]
    origins = [(-0.38, 0.05)] if still == 1 else [(-0.72, 0.10), (0.43, 0.59)] if still == 2 else []
    for x, y in origins:
        wave = tree.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "RINGS"
        wave.rings_direction = "Z"
        wave.inputs["Scale"].default_value = 3.0
        centered = tree.nodes.new("ShaderNodeVectorMath")
        centered.operation = "SUBTRACT"
        centered.inputs[1].default_value = (x, y, 0)
        tree.links.new(tex.outputs["Object"], centered.inputs[0])
        tree.links.new(centered.outputs[0], wave.inputs["Vector"])
        distance = tree.nodes.new("ShaderNodeVectorMath")
        distance.operation = "LENGTH"
        tree.links.new(centered.outputs[0], distance.inputs[0])
        falloff = tree.nodes.new("ShaderNodeMapRange")
        falloff.interpolation_type = "SMOOTHERSTEP"
        falloff.inputs["From Min"].default_value = 0.28
        falloff.inputs["From Max"].default_value = 1.05
        falloff.inputs["To Min"].default_value = 0.24
        falloff.inputs["To Max"].default_value = 0
        tree.links.new(distance.outputs["Value"], falloff.inputs[0])
        wake = tree.nodes.new("ShaderNodeBump")
        wake.inputs["Distance"].default_value = 0.028
        tree.links.new(falloff.outputs[0], wake.inputs["Strength"])
        tree.links.new(wave.outputs["Fac"], wake.inputs["Height"])
        tree.links.new(normal, wake.inputs["Normal"])
        normal = wake.outputs["Normal"]
    for name in ("Normal", "Coat Normal"):
        tree.links.new(normal, bsdf.inputs[name])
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
    ramp.elements[0].color = (1.65, 0.51, 0.12, 1) if still != 1 else (0.46, 0.18, 0.14, 1)
    ramp.elements[1].color = kit.hex_rgb("#302443")
    horizon = "#D69A89" if still == 1 else "#F1AA60"
    for position, color in [(0.055, horizon), (0.20, "#986367"), (0.42, "#624257")]:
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


def greeting_on_water():
    """The first word runs ahead of the second float on the water's surface."""
    light = kit.emission("Cream light with a coral edge", "#FFD7BE", 2.5)
    text = kit.lit_text("How are you?", (0.50, -0.73, .023), .38, light,
                        font="cormorant-garamond-latin-600-italic.ttf",
                        extrude=.002, bevel=.002, name="Greeting on the lake")
    text.scale.y = 1.45
    text.rotation_euler.z = .06


def concession_in_mist(camera):
    """A spaced word catches the same amber light as the approaching flotillas."""
    material = kit.glow_glass("Candle glow in the mist", "#FFE0BE", 2.35, 1.3)
    tree = material.node_tree
    grain = tree.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 28
    texture = tree.nodes.new("ShaderNodeTexCoord")
    tree.links.new(texture.outputs["Object"], grain.inputs["Vector"])
    color = tree.nodes.new("ShaderNodeValToRGB")
    color.color_ramp.elements[0].color = kit.hex_rgb("#FFE0BE")
    color.color_ramp.elements[1].color = kit.hex_rgb("#C7DEF8")
    color.color_ramp.elements[0].position = .66
    color.color_ramp.elements[1].position = .86
    tree.links.new(grain.outputs["Fac"], color.inputs[0])
    emission = next(node for node in tree.nodes if node.type == "EMISSION")
    tree.links.new(color.outputs[0], emission.inputs["Color"])
    text = kit.lit_text("Concession", (0.35, 12.8, 1.68), 1.16, material,
                        font="jost-latin-500-normal.ttf", spacing=1.48,
                        extrude=.009, bevel=.004, name="Concession in mist")
    kit.face_camera(text, camera.location)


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


def build(scene, still, cast=None):
    rng = random.Random(707 + still)
    lake(scene, still)
    lantern = lantern_model()
    def place(x, y, scale, angle, **options):
        objects = place_lantern(lantern, x, y, scale, angle, **options)
        if cast is not None:
            cast.append((Vector((x, y, 0)), objects))

    sun_power = .13 if still == 1 else .39
    kit.sun((0.34, -0.76, -0.28), "#FFC78F", sun_power, angle=12, name="Late sun")
    kit.area((-3.5, -2, 5), (0, 0, 0), "#B9A2F6", 85, 8, "Violet sky fill")
    shore(rng, 22 if still == 3 else 24)

    if still == 3:
        camera = kit.camera((-.75, -16.1, 8.25), (0, 4.7, .38), lens=38, fstop=2.8, focus=21)
        kit.mist_volume("Mist over the far bank", (68, 22, 1.7), (0, 21, .82),
                        density=.058, color=kit.hex_rgb("#FFCFAB"))
        for x, y in heart_coordinates():
            place(x, y, rng.uniform(.54, .78), rng.uniform(0, TAU))
        # Pairs leave a channel for one another as two streams reach the heart.
        for side in (-1, 1):
            for i in range(7):
                progress = i / 6
                x = side * (3.2 + 3.2 * math.sin(progress * math.pi * .83))
                y = -4.0 + progress * 10.3
                for offset in (0, .53):
                    place(x + side * offset, y + offset * .55,
                                  rng.uniform(.61, .82), rng.uniform(0, TAU))
        for _ in range(23):
            place(rng.uniform(-23, 23), rng.uniform(13.8, 21),
                          rng.uniform(.36, .61), rng.uniform(0, TAU))
        concession_in_mist(camera)
        return

    kit.mist_volume("Low lake mist", (42, 15, .67), (0, 16, .34),
                    density=.036, color=kit.hex_rgb("#FFD6AD"))
    if still == 1:
        kit.camera((0.10, -2.30, .51), (-.05, .20, .37), lens=49, fstop=2.0, focus=2.38)
        place(-.38, .05, 1.04, .26, power=1.8, warmth=.47)
        for x, y, scale in [(.7, 10.2, .51), (2.65, 13.8, .56), (5.8, 17.9, .52)]:
            place(x, y, scale, rng.uniform(0, TAU), warmth=.32)
        motes(rng, -.4, .52, 21)
    else:
        kit.camera((.15, -4.2, 2.50), (0, .68, .12), lens=40, fstop=2.6, focus=4.9)
        place(-.72, .10, 1.12, .16, power=3.2, warmth=.77)
        place(.43, .59, 1.06, -.22, power=4.8)
        greeting_on_water()
        for x, y, size in [(-1.90, 4, .70), (1.65, 5.7, .62), (2.39, 7.5, .55),
                           (-2.49, 8.9, .57), (1.72, 11.5, .55), (3.66, 14, .57)]:
            place(x, y, size, rng.uniform(0, TAU), warmth=.72)
        for _ in range(19):
            distance = rng.uniform(11, 22)
            place(rng.uniform(-.62, .62) * distance, distance,
                          rng.uniform(.31, .59), rng.uniform(0, TAU))
        motes(rng, -.12, .83, 38)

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
    scene.cycles.adaptive_threshold = 0.04
    scene.cycles.volume_bounces = 0
    scene.render.resolution_percentage = args.scale
    build(scene, args.still)
    scene.render.filepath = str(args.out.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
