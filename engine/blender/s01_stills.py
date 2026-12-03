"""Render the three Song 1 design stills in headless Blender.

blender -b -P engine/blender/s01_stills.py -- --still 1 --out still-1.png
python engine/blender/post.py still-1.png still-1.jpg
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import interpolate_bezier

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit


CREAM = "#FFF0D9"
SHOTS = {
    1: (34, 3.5, "How are you?", "#EA5A5E"),
    2: (47, 2.8, "You’re doing great!", "#8C9FEA"),
    3: (56, 4.3, "Everything will go well.", "#9E6AF6"),
}


def sky(scene, quiet):
    """A violet cloud field at infinity, behind the out-of-focus stellar layers."""
    world = bpy.data.worlds.new("Violet interstellar clouds")
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    nodes, links = tree.nodes, tree.links
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.9
    noise.inputs["Detail"].default_value = 3.2
    noise.inputs["Roughness"].default_value = 0.61
    noise.inputs["Distortion"].default_value = 0.36
    mapping = nodes.new("ShaderNodeVectorMath")
    mapping.operation = "MULTIPLY"
    mapping.inputs[1].default_value = (1.0, 1.0, 2.7)
    links.new(nodes.new("ShaderNodeTexCoord").outputs["Normal"], mapping.inputs[0])
    links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    stops = [(0.22, "#100C20"), (0.47, "#201633"), (0.62, "#3C2855"),
             (0.79, "#634888" if quiet else "#754962")]
    for index, (position, color) in enumerate(stops):
        element = ramp.color_ramp.elements[index] if index < 2 else ramp.color_ramp.elements.new(position)
        element.position, element.color = position, kit.hex_rgb(color)
    # Blend the cloud texture with a bent dust lane across the distant sky.
    direction = nodes.new("ShaderNodeSeparateXYZ")
    links.new(mapping.outputs["Vector"], direction.inputs[0])
    lane = nodes.new("ShaderNodeMath")
    lane.operation = "MULTIPLY_ADD"
    lane.inputs[1].default_value = 0.74 if quiet else -0.77
    lane.inputs[2].default_value = 0.14
    links.new(direction.outputs["X"], lane.inputs[0])
    distance = nodes.new("ShaderNodeMath")
    distance.operation = "SUBTRACT"
    links.new(direction.outputs["Z"], distance.inputs[0])
    links.new(lane.outputs[0], distance.inputs[1])
    band = nodes.new("ShaderNodeMapRange")
    band.interpolation_type = "SMOOTHSTEP"
    band.inputs["From Min"].default_value = -0.18
    band.inputs["From Max"].default_value = 0.38
    band.inputs["To Min"].default_value = 0.11
    band.inputs["To Max"].default_value = -0.035
    links.new(distance.outputs[0], band.inputs[0])
    cloud = nodes.new("ShaderNodeMath")
    cloud.operation = "ADD"
    links.new(noise.outputs["Fac"], cloud.inputs[0])
    links.new(band.outputs["Result"], cloud.inputs[1])
    links.new(cloud.outputs[0], ramp.inputs[0])
    links.new(ramp.outputs["Color"], nodes["Background"].inputs["Color"])
    nodes["Background"].inputs["Strength"].default_value = 0.71


def quartz(name, color, metal):
    """Fine translucent veining and ridges in polished mineral."""
    material = kit.principled(name, color, 0.20, metal=metal, transmission=0.39,
                              emit=color, emit_strength=0.13)
    tree = material.node_tree
    nodes, links = tree.nodes, tree.links
    coord = nodes.new("ShaderNodeTexCoord")
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (2.5, 11, 0.7)
    links.new(coord.outputs["Generated"], scale.inputs[0])
    fissure = nodes.new("ShaderNodeTexVoronoi")
    fissure.feature = "DISTANCE_TO_EDGE"
    fissure.inputs["Scale"].default_value = 10
    links.new(scale.outputs["Vector"], fissure.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = kit.hex_rgb("#FFE4CE")
    ramp.color_ramp.elements[1].position = 0.045
    ramp.color_ramp.elements[1].color = kit.hex_rgb(color)
    links.new(fissure.outputs["Distance"], ramp.inputs[0])
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.002
    links.new(fissure.outputs["Distance"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def points(name, particles, materials):
    """Batch bright three-dimensional grains into one mesh."""
    vertices, faces, indices = [], [], []
    octahedron = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    sides = ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4),
             (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))
    for (x, y, z), r, material_index in particles:
        start = len(vertices)
        vertices.extend((x + dx * r, y + dy * r, z + dz * r) for dx, dy, dz in octahedron)
        faces.extend(tuple(start + index for index in face) for face in sides)
        indices.extend([material_index] * len(sides))
    obj = kit.mesh_obj(name, vertices, faces)
    for material in materials:
        obj.data.materials.append(material)
    obj.data.polygons.foreach_set("material_index", indices)
    return obj


def starfield(rng, width, palette, still):
    grains = []
    height = width * 0.5625
    for i in range(520):
        depth = rng.uniform(3, 22)
        projection = (9 + depth) / 9
        x = rng.uniform(-0.55, 0.55) * width
        z = rng.uniform(-0.55, 0.55) * height
        if still > 1 and -0.01 * width < z < 0.24 * width and abs(x) < 0.43 * width and i < 34:
            continue
        r = rng.uniform(0.0025, 0.009) if i >= 34 else rng.uniform(0.016, 0.031)
        grains.append(((x * projection, depth, z * projection), r * projection, rng.randrange(len(palette))))
    points("Distant star fields", grains, palette)


def filament(name, path, thickness, material):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 12
    data.bevel_depth = thickness
    data.bevel_resolution = 2
    spline = data.splines.new("POLY")
    spline.points.add(len(path) - 1)
    for i, (point, co) in enumerate(zip(spline.points, path)):
        point.co = (*co, 1)
        point.radius = 0.12 + 0.88 * max(0.0, math.sin(math.pi * (i / (len(path) - 1)))) ** 0.65
    obj = kit.link(bpy.data.objects.new(name, data))
    data.materials.append(material)
    return obj


def trail(name, a, b, bend, rng, palette, spread=0.13, strands=4):
    grains = []
    start, end = Vector(a), Vector(b)
    for j in range(strands):
        phase = math.tau * j / strands
        spine = []
        for i in range(100):
            t = i / 99
            position = start.lerp(end, t)
            envelope = math.sin(math.pi * t)
            angle = t * 8 + phase
            position.y += math.cos(angle) * spread * envelope
            position.z += bend * envelope + math.sin(angle) * spread * envelope
            spine.append(position.copy())
            if i % 2 == 0:
                for _ in range(4):
                    offset = Vector(tuple(rng.gauss(0, spread * 0.42) for _ in range(3)))
                    grains.append((position + offset, rng.uniform(0.004, 0.015), rng.randrange(len(palette))))
        if j == 0:
            filament(name, spine, 0.004 if strands <= 2 else 0.006, palette[1])
    points(name + " travelling dust", grains, palette)


def stellar_cloud(name, center, radius, stretch, rng, palette, spin, warm):
    """A tilted star cloud with a concentrated nucleus and loose tidal arms."""
    x, y, z = center
    particles = []
    for i in range(2650):
        r = radius * rng.random() ** 1.6
        theta = spin + math.tau * (i % 3) / 3 + r * 3.85 + rng.gauss(0, 0.27 + r * 0.1)
        dx, dz = r * math.cos(theta), r * math.sin(theta) * stretch
        point = (x + dx, y + 0.18 * dx + rng.gauss(0, 0.06 + 0.135 * r),
                 z + dz + 0.25 * dx + rng.gauss(0, 0.025 + r * 0.064))
        size = rng.uniform(0.003, 0.014) * (1.4 if r < radius * 0.2 else 1.0)
        shade = rng.choices((0, 1, 2, 3), (7, 4, 2, 2) if warm else (1, 4, 6, 3))[0]
        particles.append((point, size, shade))
    points(name, particles, palette)


def haze(name, position, size, strength, color):
    obj = kit.mist_volume(name, size, position, strength, kit.hex_rgb(color))
    tree = obj.data.materials[0].node_tree
    volume = tree.nodes.get("Principled Volume")
    coord = tree.nodes.new("ShaderNodeTexCoord")
    distance = tree.nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    distance.inputs[1].default_value = (0.5, 0.5, 0.5)
    fade = tree.nodes.new("ShaderNodeMapRange")
    fade.interpolation_type = "SMOOTHERSTEP"
    fade.inputs["From Min"].default_value = 0.08
    fade.inputs["From Max"].default_value = 0.5
    fade.inputs["To Min"].default_value = strength / 0.11
    fade.inputs["To Max"].default_value = 0.0
    tree.links.new(coord.outputs["Generated"], distance.inputs[0])
    tree.links.new(distance.outputs["Value"], fade.inputs[0])
    tree.links.new(fade.outputs["Result"], volume.inputs["Density"])
    return obj


def flare(name, loc, radius, color, power, material):
    kit.uv_sphere(name, radius, loc, material, 32, 16)
    kit.point(loc, color, power, radius * 1.6, name + " spill")


def crystal(name, location, width, length, rotation, material, facet):
    """A doubly terminated crystal with a six-sided prism and split shoulders."""
    vertices = [(0.09 * width, -0.12 * width, -0.93 * length)]
    for radius, height in ((0.79, -0.56), (1.00, -0.43), (0.95, 0.34), (0.72, 0.50)):
        for k in range(6):
            a = math.tau * k / 6
            vertices.append((radius * width * math.cos(a), radius * width * math.sin(a),
                             height * length + 0.065 * length * math.sin(a + 0.4)))
    tip = len(vertices)
    vertices.append((-0.15 * width, 0.11 * width, 0.93 * length))
    faces = [(0, 1 + (k + 1) % 6, k + 1) for k in range(6)]
    for ring in range(3):
        for k in range(6):
            a, b = 1 + ring * 6 + k, 1 + ring * 6 + (k + 1) % 6
            faces.append((a, b, b + 6, a + 6))
    faces.extend((19 + k, 19 + (k + 1) % 6, tip) for k in range(6))
    obj = kit.mesh_obj(name, vertices, faces, material)
    obj.data.materials.append(facet)
    for poly in obj.data.polygons:
        poly.material_index = int(poly.index % 6 in (1, 4))
    obj.location, obj.rotation_euler = location, rotation
    bevel = obj.modifiers.new("Polished edge highlights", "BEVEL")
    bevel.width, bevel.segments = width * 0.065, 2
    return obj


def crystals():
    colors = ("#A97AE0", "#E285A6", "#9CCDEB", "#F3B591")
    return [quartz("Translucent crystal " + c, c, 0.12) for c in colors]


def nebula_edge(center):
    """Give a glowing dust bank soft, turbulent edges with procedural density."""
    obj = haze("Backlit nebula rim", center, (4.25, 2.32, 2.85), 0.17, "#AB82E4")
    tree = obj.data.materials[0].node_tree
    nodes, links = tree.nodes, tree.links
    volume = nodes.get("Principled Volume")
    falloff = volume.inputs["Density"].links[0].from_socket
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.8
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.69
    noise.inputs["Distortion"].default_value = 1.25
    coord = nodes.new("ShaderNodeTexCoord")
    links.new(coord.outputs["Generated"], noise.inputs["Vector"])
    density = nodes.new("ShaderNodeMath")
    density.operation = "MULTIPLY"
    links.new(falloff, density.inputs[0])
    links.new(noise.outputs["Fac"], density.inputs[1])
    links.new(density.outputs[0], volume.inputs["Density"])
    color = nodes.new("ShaderNodeValToRGB")
    color.color_ramp.elements[0].position = 0.25
    color.color_ramp.elements[0].color = kit.hex_rgb("#5D49A3")
    color.color_ramp.elements[1].position = 0.76
    color.color_ramp.elements[1].color = kit.hex_rgb("#F6A8BC")
    links.new(noise.outputs["Fac"], color.inputs[0])
    links.new(color.outputs["Color"], volume.inputs["Emission Color"])
    glow = nodes.new("ShaderNodeMath")
    glow.operation = "MULTIPLY"
    glow.inputs[1].default_value = 0.72
    links.new(density.outputs[0], glow.inputs[0])
    links.new(glow.outputs[0], volume.inputs["Emission Strength"])


def typography(i, body):
    """Each phrase takes a distinct form within the path taken by the light."""
    material = kit.glow_glass("Cream starlight letters", CREAM, 2.2 if i == 1 else 2.75, 1.45)
    if i == 1:
        # The first warmth draws one continuous, softly rising line.
        font, size = "cormorant-garamond-latin-600-italic.ttf", 0.80
        center = (-0.09, 0.03, 0.74)
        tilt, spacing = 0.105, 1.05
    elif i == 2:
        # The returning arc writes the whole phrase at one weight and scale.
        font, size = "jost-latin-500-normal.ttf", 0.54
        center = (0.02, 0.0, 0.98)
        tilt, spacing = 0.035, 1.05
    else:
        # A single quiet line rides above the light spreading through the nebula.
        font, size = "cormorant-garamond-latin-600-normal.ttf", 0.425
        center = (0.60, 0.03, 0.80)
        tilt, spacing = 0.11, 1.04
    obj = kit.lit_text(body, center, size, material, font=font, extrude=0.008, bevel=0,
                       spacing=spacing, face=(math.pi / 2, 0, 0), name=body)
    obj.rotation_euler.rotate_axis("Z", tilt)
    obj.data.resolution_u = 24


def underline(rng, origin, pale, accent):
    """The answering pulse curves up and becomes the phrase's underline."""
    join = Vector((1.82, 0.05, 0.68))
    path = interpolate_bezier(Vector(origin), Vector((2.92, 0.20, -0.37)),
                              Vector((2.77, 0.09, 0.72)), join, 100)
    path += interpolate_bezier(join, Vector((0.76, 0.00, 0.64)),
                               Vector((-1.13, 0.08, 0.49)), Vector((-2.43, 0.25, 0.62)), 125)[1:]
    filament("Answering starlight underlines the words", path, 0.010, pale)
    grains = []
    for p in path:
        for _ in range(2):
            offset = Vector((rng.gauss(0, 0.020), rng.gauss(0, 0.046), rng.gauss(0, 0.025)))
            grains.append((p + offset, rng.uniform(0.004, 0.012), rng.randrange(2)))
    points("Crystalline sparks on the underline", grains, (pale, accent))


def wide(rng, palette):
    west, east = (-3.22, 0.68, -0.50), (3.24, 1.62, 0.50)
    stellar_cloud("Warm source stars", west, 2.28, 0.46, rng, palette, 0.5, True)
    stellar_cloud("Quiet neighboring stars", east, 2.10, 0.54, rng, palette, -0.9, False)
    haze("Warm dust around the first cluster", west, (4.5, 2.2, 2.3), 0.083, "#F3B5A6")
    haze("Faint dust around the second cluster", east, (4.7, 2.8, 2.9), 0.071, "#B8B5F2")
    flare("First warm hello", west, 0.087, "#FFD8AA", 580, palette[0])
    flare("Distant answer", east, 0.052, "#B1B9F1", 115, palette[2])
    trail("First light crossing the silence", west, (2.44, 1.4, 0.22), 0.29, rng,
          (palette[1], palette[3], palette[0], palette[1]), 0.095, 3)
    distant = tuple(kit.emission("Remote cluster light", color, 0.65)
                    for color in ("#EFB89E", "#BDABEC", "#B2BCE6", "#9672B5"))
    for i in range(3):
        x = -2.35 + i * 2.41
        stellar_cloud("Remote field", (x * 1.4, 6.2, (-1) ** i * 1.86), 1.16, 0.46, rng, distant, i, False)


def answer(rng, palette):
    a, b = (-2.22, 0.21, -0.58), (1.47, 0.16, -0.42)
    gems = crystals()
    haze("Dust around the first star", a, (3.0, 1.8, 1.8), 0.042, "#BFB2EC")
    haze("Dust lit by the answering star", b, (3.6, 2.2, 2.1), 0.071, "#FFD5BE")
    flare("The first star", a, 0.068, "#FFD1A2", 135, palette[0])
    flare("The answering star", b, 0.105, "#FFE0B0", 340, palette[0])
    for i, (x, y, z, width, length, tilt) in enumerate((
        (1.13, -0.22, -0.70, 0.077, 0.27, -0.67),
        (1.71, -0.32, -0.63, 0.102, 0.30, 0.75),
        (2.08, 0.02, -0.20, 0.075, 0.24, 1.07),
        (1.76, 0.56, -0.09, 0.048, 0.17, -0.52),
        (0.92, 0.40, -0.11, 0.056, 0.24, -0.94),
        (1.36, 0.21, -1.02, 0.064, 0.18, -0.34),
        (2.33, 0.55, -0.65, 0.056, 0.17, 0.90),
        (0.64, 0.82, -0.60, 0.047, 0.16, -0.9),
        (-2.55, 0.44, -0.72, 0.055, 0.17, -0.75),
        (-2.12, 0.22, -0.89, 0.048, 0.14, 0.64),
    )):
        crystal("Veined crystal catching the star's light", (x, y, z), width, length,
                (0.31 * math.sin(i), tilt, i * 0.71), gems[i % 4], gems[(i + 1) % 4])
    trail("Warm light reaching the neighbor", a, b, 0.36, rng,
          (palette[0], palette[1], palette[3], palette[2]), 0.12, 3)
    underline(rng, b, palette[0], palette[3])
    distant = tuple(kit.emission("Far dust beneath the exchange", c, 0.85)
                    for c in ("#ECC39E", "#D89DAD", "#ACA8E8", "#A781CB"))
    stellar_cloud("Stars below the exchange", (-0.33, 3.5, -1.67), 2.54, 0.33, rng, distant, 2.2, False)
    kit.area((2.8, -2.0, 1.1), b, "#C0ABFF", 100, 2.2)


def settle(rng, palette):
    p = (-1.36, -0.44, -0.43)
    gems = crystals()
    nebula_edge((-1.55, 0.89, -0.65))
    haze("Violet dust behind the settling light", (-1.0, 1.77, -0.57), (4.7, 2.8, 2.6), 0.077, "#A68ED2")
    flare("Warmth waking at the nebula edge", p, 0.067, "#FFD5A1", 190, palette[0])
    kit.area((-0.64, -2.55, 1.42), p, "#FFC99F", 150, 2.15)
    kit.area((-2.88, 0.57, 0.2), p, "#B5A1FA", 150, 2.45)
    for i, (x, y, z, width, length, tilt) in enumerate((
        (-1.82, -0.36, -0.60, 0.140, 0.59, -0.88),
        (-1.21, -0.46, -0.93, 0.098, 0.33, -0.70),
        (-2.29, 0.03, -0.39, 0.084, 0.34, -1.12),
        (-0.86, -0.01, -0.52, 0.073, 0.23, -0.99),
        (-1.61, 0.33, -0.18, 0.069, 0.26, -0.58),
        (-2.44, 0.42, -0.77, 0.051, 0.20, -0.83),
        (-0.54, 0.56, -0.69, 0.041, 0.16, -0.81),
    )):
        crystal("Crystal star at the nebula edge", (x, y, z), width, length,
                (0.24 * math.sin(i * 1.9), tilt, i * 0.47), gems[i % 4], gems[(i + 3) % 4])
    dust = tuple(kit.emission("Dust inside the nebula rim", color, 0.78)
                 for color in ("#FFE0B4", "#EF9DB2", "#9189E3", "#BB86E3"))
    stellar_cloud("Fine grains inside the nebula", (-1.54, 0.44, -0.55), 1.17, 0.42, rng, dust, 1.8, True)
    for j in range(3):
        start = (p[0], p[1] + j * 0.17, p[2] - j * 0.03)
        end = (1.18 + j * 1.07, 1.1 + j * 1.46, -1.01 + j * 0.43)
        trail("Widening wave of warmth", start, end, -0.22 - j * 0.17, rng,
              (palette[1], palette[3], palette[0], palette[2]), 0.062 + 0.018 * j, 2)
    for i, center in enumerate(((1.18, 1.1, -1.01), (2.25, 2.56, -0.58), (3.32, 4.02, -0.15))):
        stellar_cloud("New lights wake in the distance", center, 0.43 + 0.09 * i, 0.56, rng,
                      dust, 0.58 + i, True)


def build(scene, still):
    lens, stop, body, accent = SHOTS[still]
    rng = random.Random(714 + still)
    sky(scene, still == 3)
    cam = kit.camera((0, -9, 0), (0, 0, 0), lens=lens, fstop=stop, focus=(9.4, 9.0, 8.43)[still - 1])
    cam.data.dof.aperture_blades = 9
    palette = [kit.emission(name, color, power) for name, color, power in (
        ("Warm reply", "#FFE5BA", 8.2), ("Amber afterglow", "#FFBA86", 3.2),
        ("Quiet lilac stars", "#B7BCF4", 2.35), ("Expression color", accent, 2.7))]
    starfield(rng, 9 * 36 / lens, palette, still)
    (wide, answer, settle)[still - 1](rng, palette)
    typography(still, body)

    scale = 0.11
    for obj in scene.objects:
        obj.location *= scale
        if obj.type == "LIGHT":
            obj.data.energy *= scale ** 2
            if obj.data.type == "AREA":
                obj.data.size *= scale
            else:
                obj.data.shadow_soft_size *= scale
        elif obj.type != "CAMERA":
            obj.scale *= scale
    cam.data.dof.focus_distance *= scale
    cam.data.clip_start = 0.003


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--still", type=int, choices=SHOTS, required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--samples", type=int, default=72)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = kit.reset()
    kit.render_setup(scene, round(1920 * args.scale), round(1080 * args.scale), args.samples)
    scene.cycles.adaptive_threshold = 0.04
    build(scene, args.still)
    scene.render.filepath = str(Path(args.out).resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
