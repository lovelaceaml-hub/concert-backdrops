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
from mathutils import Vector, noise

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
    material = kit.principled(name, color, 0.22, metal=metal, transmission=0.20,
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


def flare(name, loc, radius, color, power, material):
    kit.uv_sphere(name, radius, loc, material, 32, 16)
    kit.point(loc, color, power, radius * 1.6, name + " spill")


def mineral(name, location, radius, seed, material, edge, scale):
    """An asymmetrical faceted silicate fragment with mineral bands."""
    rng = random.Random(seed)
    verts, faces = [], []
    sides = 9
    for j, (ring, height) in enumerate(((0.48, -0.67), (0.94, -0.25), (1.0, 0.15), (0.64, 0.52))):
        for i in range(sides):
            angle = math.tau * i / sides + 0.21 * j
            r = radius * ring * rng.uniform(0.82, 1.12)
            verts.append((math.cos(angle) * r, math.sin(angle) * r, radius * (height + rng.uniform(-0.13, 0.13))))
    faces.append(tuple(reversed(range(sides))))
    for j in range(3):
        for i in range(sides):
            a, b = j * sides + i, j * sides + (i + 1) % sides
            faces.extend(((a, b, b + sides), (a, b + sides, a + sides)))
    faces.append(tuple(range(3 * sides, 4 * sides)))
    obj = kit.mesh_obj(name, verts, faces, material)
    obj.data.materials.append(edge)
    for poly in obj.data.polygons:
        poly.material_index = int(poly.index % 9 == 3)
    obj.location, obj.scale = location, scale
    obj.rotation_euler = (rng.uniform(-0.55, 0.55), rng.uniform(-0.62, 0.62), rng.uniform(-0.55, 0.55))
    bevel = obj.modifiers.new("Fine broken edges", "BEVEL")
    bevel.width, bevel.segments = radius * 0.022, 2
    return obj


def surface(name, loc, radius, material):
    """A close asteroid limb built from overlapping scales of stone relief."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=radius, location=loc)
    obj = bpy.context.object
    obj.name = name
    sites = [(Vector(direction).normalized(), width) for direction, width in (
        ((0.28, -0.92, 0.44), 0.19), ((-0.18, -0.92, 0.69), 0.28),
        ((0.45, -0.62, 0.88), 0.12), ((-0.28, -0.90, 0.12), 0.13),
        ((0.53, -0.92, 0.18), 0.17), ((0.09, -0.75, 0.89), 0.10),
        ((0.04, -0.98, 0.28), 0.09))]
    for vertex in obj.data.vertices:
        p = vertex.co.normalized()
        chips = noise.fractal(p * 6.4 + Vector((3, -7, 11)), 0.85, 2.08, 4)
        corrugation = noise.noise_vector(p * 17)[0]
        impact = 0.0
        for direction, width in sites:
            r = (p - direction).length / width
            impact += width * (0.13 * math.exp(-((r - 0.83) / 0.19) ** 2)
                               - 0.27 * math.exp(-(r / 0.62) ** 2))
        vertex.co *= 1 + 0.067 * chips + 0.021 * corrugation + impact
    obj.data.materials.append(material)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.scale = (1.12, 0.81, 0.77)
    return obj


def typography(i, body, accent):
    """Each phrase takes a distinct form within the path taken by the light."""
    material = kit.glow_glass("Cream starlight letters", CREAM, 2.2 if i == 1 else 2.75, 1.45)
    if i == 1:
        # The first warmth draws one continuous, softly rising line.
        font, size = "cormorant-garamond-latin-600-italic.ttf", 0.80
        center = (-0.09, 0.03, 0.74)
        tilt, spacing = 0.105, 1.05
    elif i == 2:
        # The answering pulse writes three words with increasing size.
        font, size = "jost-latin-500-normal.ttf", 0.49
        center = (0.16, 0.0, 1.16)
        tilt, spacing = -0.06, 1.11
    else:
        # A single quiet line rides above the ripples leaving the asteroid.
        font, size = "cormorant-garamond-latin-600-normal.ttf", 0.425
        center = (0.60, 0.03, 0.80)
        tilt, spacing = 0.11, 1.04
    if i == 2:
        words = (("You’re", -1.52, 0.0, 0.42), ("doing", -0.22, 0.02, 0.49), ("great!", 1.24, 0.0, 0.59))
    else:
        words = ((body, 0, 0, size),)
    for word, x, z, word_size in words:
        obj = kit.lit_text(word, (center[0] + x, center[1], center[2] + z + tilt * x),
                           word_size, material, font=font, extrude=0.008, bevel=0,
                           spacing=spacing, face=(math.pi / 2, 0, 0), name=word)
        obj.rotation_euler.rotate_axis("Z", tilt)
        obj.data.resolution_u = 24
    if i == 2:
        sparkle = kit.emission("Text trace accent", accent, 3.8)
        rng = random.Random(2002)
        grains = []
        for j in range(120):
            t = j / 119
            x = (2 * t - 1) * 2.16
            z = center[2] + tilt * x - size * (0.49 + 0.16 * math.sin(t * math.tau))
            grains.append(((center[0] + x, rng.uniform(-0.03, 0.32), z + rng.gauss(0, 0.025)),
                           rng.uniform(0.004, 0.011), int(j % 7 == 0)))
        points("Afterglow from the answering words", grains, (material, sparkle))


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
    a, b = (-2.00, -0.02, -0.49), (1.57, 0.18, -0.32)
    stone = quartz("Dark violet mineral veins", "#4C4377", 0.30)
    seam = quartz("Champagne mineral veins", "#B47D73", 0.42)
    for i, center in enumerate((a, b)):
        x, y, z = center
        haze("Dust lit by the answering stars", center, (3.8, 2.0, 2.2), 0.060, "#EDB4C5")
        flare("Warm focus", center, 0.075 if i == 0 else 0.116, "#FFD1A2", 220 + i * 80, palette[0])
        for j in range(35):
            angle = rng.uniform(0, math.tau)
            r = rng.uniform(0.26, 1.44)
            p = (x + math.cos(angle) * r, y + rng.uniform(-0.65, 1.7), z + math.sin(angle) * r * 0.71)
            if p[2] > 0.63:
                continue
            size = rng.uniform(0.035, 0.16) if j else 0.26
            mineral("Fragments lit from within the cluster", p, size, i * 60 + j,
                    stone, seam, (1, 0.82, rng.uniform(0.8, 1.65)))
    trail("Warm light reaching the neighbor", a, b, 0.58, rng,
          (palette[0], palette[1], palette[3], palette[2]), 0.15)
    trail("The neighbor answers", b, (3.52, 1.4, 0.37), -0.53, rng,
          (palette[1], palette[0], palette[2]), 0.12, 3)
    stellar_cloud("Stars below the exchange", (0.25, 3.5, -1.66), 2.78, 0.30, rng, palette, 2.2, False)
    kit.area((-1, -3, 1), (0, 0, -0.5), "#B7B1FF", 78, 3.4)


def settle(rng, palette):
    center = (-1.81, 0.04, -1.12)
    basalt = kit.principled("Weathered silicate", "#332A4C", rough=0.56, metal=0.32,
                            noise=0.67, noise_scale=6, bump=0.47, bump_scale=48)
    surface("Fractured asteroid limb", center, 1.56, basalt)
    inclusions = quartz("Exposed seams on the crater rim", "#7A647B", 0.24)
    crust = random.Random(855)
    for j in range(44):
        x = crust.uniform(-2.73, -0.76)
        z = crust.uniform(-1.30, -0.30)
        sx = (x - center[0]) / (1.56 * 1.12)
        sz = (z - center[2]) / (1.56 * 0.77)
        y = center[1] - 1.56 * 0.81 * math.sqrt(1 - sx * sx - sz * sz)
        size = crust.uniform(0.025, 0.087)
        mineral("Fractured grains along the near surface", (x, y, z), size, 200 + j,
                basalt, inclusions, (1.25, 0.68, 0.8))
    p = (-1.20, -1.25, -0.38)
    flare("Warmth caught along the limb", p, 0.062, "#FFD5A1", 82, palette[0])
    kit.area((-0.4, -3.45, 1.9), center, "#FFE0BA", 280, 2.5, "Warm glancing light")
    kit.area((-3.55, -2.45, 0.55), center, "#ACA7EA", 125, 2.9, "Cool reflected starlight")
    haze("A soft cloud of illuminated grains", p, (4.9, 3.1, 2.8), 0.073, "#D4BCF4")
    # Ripples travel from near fissures into open space toward new star fields.
    for j in range(4):
        start = (p[0], p[1] + j * 0.12, p[2] - j * 0.035)
        end = (1.32 + j * 0.66, 1.0 + j * 1.02, -0.99 + j * 0.27)
        trail("Widening wave of warmth", start, end, -0.15 - j * 0.11, rng,
              (palette[1], palette[3], palette[0], palette[2]), 0.05 + 0.021 * j, 2)
    distant = tuple(kit.emission("Far answering light", color, 1.0)
                    for color in ("#FFE0B4", "#DFAD9A", "#A5A5DA", "#C68ED4"))
    for i, p in enumerate(((1.32, 2.55, -1.02), (2.65, 4.0, -0.62), (4.0, 6.5, -0.11))):
        stellar_cloud("New lights wake in the distance", p, 0.48 + 0.12 * i, 0.68, rng,
                      distant, 0.3 + i, True)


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
    typography(still, body, accent)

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
