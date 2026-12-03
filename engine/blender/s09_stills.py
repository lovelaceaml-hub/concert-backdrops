"""Song 9 orbit studies. Render a single composition with Blender in background.

Use the fonts installed by scripts/bootstrap.py and locate the pinned Blender
with python scripts/install-blender.py --check.

blender -b -t 4 --python-exit-code 1 -P engine/blender/s09_stills.py -- --still 1 --out work/s09/still-1.png
python engine/blender/post.py work/s09/still-1.png work/s09/still-1.jpg
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit

sys.path.insert(0, str(kit.ROOT / "tools" / "s09_3d"))
import scene as orbit

CREAM = "#FFF0D8"
ITALIC = "cormorant-garamond-latin-600-italic.ttf"
SANS = "jost-latin-500-normal.ttf"
SUNS = ((-0.70, 0.46, 0.54), (-0.75, -0.30, 0.59), (-0.64, -0.58, 0.60))
MAPS = kit.ROOT / "assets" / "p3d" / "song09"


def map_image(tree, name, data=False):
    image = tree.nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(MAPS / name), check_existing=True)
    if data:
        image.image.colorspace_settings.name = "Non-Color"
    return image


def surface(bloom):
    # The established Song 9 shader supplies the blossom colours and geographic land mask.
    mat = orbit.earth_material(bloom)
    tree = mat.node_tree
    n, link = tree.nodes, tree.links.new
    shader = n["Principled BSDF"]
    land = n["Map Range"].outputs["Result"]
    day = map_image(tree, "2_no_clouds_4k.jpg")
    elevation = map_image(tree, "elev_bump_4k.jpg", data=True)
    link(n["Texture Coordinate"].outputs["UV"], day.inputs[0])
    link(n["Texture Coordinate"].outputs["UV"], elevation.inputs[0])

    bloom_mask = n["Math"].outputs[0]
    amount = n.new("ShaderNodeMath")
    amount.operation = "MULTIPLY"
    amount.inputs[1].default_value = 0.41
    link(bloom_mask, amount.inputs[0])
    albedo = n.new("ShaderNodeMixRGB")
    link(amount.outputs[0], albedo.inputs[0])
    link(day.outputs["Color"], albedo.inputs[1])
    link(n["Color Ramp.002"].outputs["Color"], albedo.inputs[2])
    link(albedo.outputs[0], shader.inputs["Base Color"])
    n["Math.001"].inputs[1].default_value = 0.08

    relief = n.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = 0.24
    relief.inputs["Distance"].default_value = 0.00065
    link(elevation.outputs["Color"], relief.inputs["Height"])
    ripples = n.new("ShaderNodeTexNoise")
    ripples.inputs["Scale"].default_value = 135.0
    ripples.inputs["Detail"].default_value = 3.2
    water = n.new("ShaderNodeMath")
    water.operation = "SUBTRACT"
    water.inputs[0].default_value = 1.0
    link(land, water.inputs[1])
    water_normal = n.new("ShaderNodeBump")
    water_normal.inputs["Distance"].default_value = 0.00030
    link(water.outputs[0], water_normal.inputs["Strength"])
    link(ripples.outputs["Fac"], water_normal.inputs["Height"])
    link(water_normal.outputs["Normal"], relief.inputs["Normal"])
    link(relief.outputs["Normal"], shader.inputs["Normal"])
    n["Map Range.002"].inputs["To Min"].default_value = 0.42
    specular = n.new("ShaderNodeMapRange")
    specular.inputs["To Min"].default_value = 0.35
    specular.inputs["To Max"].default_value = 0.25
    link(land, specular.inputs["Value"])
    link(specular.outputs[0], shader.inputs["Specular IOR Level"])
    return mat


def cloud_top():
    mat = bpy.data.materials.new("Satellite cloud cover with raised tops")
    mat.use_nodes = True
    tree = mat.node_tree
    image = map_image(tree, "fair_clouds_4k.jpg", data=True)
    n, link = tree.nodes, tree.links.new
    shader = n["Principled BSDF"]
    shader.inputs["Base Color"].default_value = kit.hex_rgb("#FFEFDE")
    shader.inputs["Roughness"].default_value = 0.83
    relief = n.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = 0.32
    relief.inputs["Distance"].default_value = 0.0014
    link(image.outputs["Color"], relief.inputs["Height"])
    link(relief.outputs["Normal"], shader.inputs["Normal"])
    link(image.outputs["Color"], shader.inputs["Alpha"])
    return mat


def atmosphere(sun):
    mat = orbit.atmosphere_material()
    tree = mat.node_tree
    n, link = tree.nodes, tree.links.new
    n["Layer Weight"].inputs["Blend"].default_value = 0.5
    n["Math"].inputs[1].default_value = 6.5
    sunlight = n.new("ShaderNodeVectorMath")
    sunlight.operation = "DOT_PRODUCT"
    sunlight.inputs[1].default_value = Vector(sun).normalized()
    link(n.new("ShaderNodeNewGeometry").outputs["Normal"], sunlight.inputs[0])
    rim = n.new("ShaderNodeValToRGB")
    rim.color_ramp.elements[0].position = 0.0
    rim.color_ramp.elements[0].color = kit.hex_rgb("#27426C")
    rim.color_ramp.elements[1].position = 0.87
    rim.color_ramp.elements[1].color = kit.hex_rgb("#FFF5DD")
    rim.color_ramp.elements.new(0.44).color = kit.hex_rgb("#6FB3D5")
    link(sunlight.outputs["Value"], rim.inputs[0])
    link(rim.outputs[0], n["Emission"].inputs["Color"])
    n["Emission"].inputs["Strength"].default_value = 0.84
    return mat


def globe(center, radius, spin, tilt, bloom, still):
    rotation = (math.radians(11), math.radians(tilt), math.radians(spin))
    for name, ratio, mat in (
        ("Earth with terrain relief", 1, surface(bloom)),
        ("Cloud bands", 1.006, cloud_top()),
        ("Daylight atmosphere", 1.018, atmosphere(SUNS[still - 1])),
    ):
        shell = orbit.sphere(name, radius * ratio, mat, rot=rotation)
        shell.location = center
        if ratio > 1.01:
            shell.visible_shadow = False


def world(sc, still):
    world = bpy.data.worlds.new("Open sky")
    sc.world = world
    world.use_nodes = True
    n, link = world.node_tree.nodes, world.node_tree.links.new
    view = n.new("ShaderNodeTexCoord").outputs["Normal"]
    toward_sun = n.new("ShaderNodeVectorMath")
    toward_sun.operation = "DOT_PRODUCT"
    toward_sun.inputs[1].default_value = Vector((0.52, -0.83, -0.21)).normalized()
    link(view, toward_sun.inputs[0])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    a, b = ramp.color_ramp.elements
    a.position, a.color = 0.68, kit.hex_rgb("#050912")
    b.position, b.color = 0.997, kit.hex_rgb(("#473648", "#675367", "#63534B")[still - 1])
    ramp.color_ramp.elements.new(0.91).color = kit.hex_rgb("#162232")
    link(toward_sun.outputs["Value"], ramp.inputs["Fac"])
    link(ramp.outputs["Color"], n["Background"].inputs["Color"])
    n["Background"].inputs["Strength"].default_value = 0.75
    kit.sun(-Vector(SUNS[still - 1]), ("#CCDFFF", "#FFE2BD", "#FFE1AF")[still - 1],
            (2.3, 2.8, 3.15)[still - 1], 3, "Orbital sunlight")


def starfield(cam, seed, keep_clear=lambda x, z: False):
    rng = random.Random(seed)
    colors = [kit.emission("Distant starlight", c, e) for c, e in
              (("#B3CBFF", 1.4), ("#FFF3D8", 2.8), ("#C6DCEF", 0.85))]
    for i in range(195):
        x, z = rng.uniform(-0.58, 0.58), rng.uniform(-0.58, 0.58)
        if keep_clear(x, z):
            continue
        dist = rng.uniform(2.8, 5.1)
        span = dist * 36 / cam.data.lens
        p = cam.location + cam.rotation_euler.to_quaternion() @ Vector((x * span, z * span * 9 / 16, -dist))
        r = dist * rng.uniform(0.00009, 0.00031)
        star = kit.uv_sphere("Star", r, p, colors[i % 3], seg=8, rings=5)
        star.visible_shadow = False


def airglow_material(name, color, intensity):
    """Feather light into the surrounding air with uneven, streaked opacity."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n, link = mat.node_tree.nodes, mat.node_tree.links.new
    uv = n.new("ShaderNodeTexCoord").outputs["UV"]
    u = n.new("ShaderNodeSeparateXYZ")
    link(uv, u.inputs[0])
    falloff = n.new("ShaderNodeValToRGB")
    falloff.color_ramp.interpolation = "B_SPLINE"
    stops = falloff.color_ramp.elements
    stops[0].color = stops[1].color = (0, 0, 0, 1)
    for pos, shade in [(0.13, 0.015), (0.35, 0.18), (0.49, 0.54), (0.61, 0.29), (0.78, 0.04)]:
        stops.new(pos).color = (shade, shade, shade, 1)
    link(u.outputs["X"], falloff.inputs["Fac"])
    stretch = n.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (7.0, 2.6, 1)
    link(uv, stretch.inputs[0])
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.67
    link(stretch.outputs["Vector"], noise.inputs[0])
    strength = n.new("ShaderNodeMath")
    strength.operation = "MULTIPLY"
    link(noise.outputs["Fac"], strength.inputs[0])
    link(falloff.outputs["Color"], strength.inputs[1])
    ends = n.new("ShaderNodeValToRGB")
    ends.color_ramp.interpolation = "EASE"
    ends.color_ramp.elements[0].color = ends.color_ramp.elements[1].color = (0, 0, 0, 1)
    ends.color_ramp.elements.new(0.16).color = (1, 1, 1, 1)
    ends.color_ramp.elements.new(0.83).color = (1, 1, 1, 1)
    link(u.outputs["Y"], ends.inputs["Fac"])
    fade = n.new("ShaderNodeMath")
    fade.operation = "MULTIPLY"
    link(strength.outputs[0], fade.inputs[0])
    link(ends.outputs["Color"], fade.inputs[1])
    emission = n.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = kit.hex_rgb(color)
    emission.inputs["Strength"].default_value = intensity
    mix = n.new("ShaderNodeMixShader")
    link(fade.outputs[0], mix.inputs[0])
    link(n.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    link(emission.outputs[0], mix.inputs[2])
    link(mix.outputs[0], n["Material Output"].inputs["Surface"])
    return mat


def airglow(name, path, width, mat, phase=0):
    """A low ribbon in three-dimensional space with tapered ends."""
    rows, cols = 144, 20
    verts, faces = [], []
    for i in range(rows + 1):
        t = i / rows
        p = path(t)
        radius = width * max(0.002, math.sin(math.pi * t) ** 0.65)
        for j in range(cols + 1):
            u = j / cols - 0.5
            ripple = math.sin(14 * t + 5 * u + phase) * 0.075
            verts.append(p + Vector((0, radius * u * 0.37, radius * (u + ripple))))
            if i and j:
                a = (i - 1) * (cols + 1) + j - 1
                faces.append((a, a + 1, a + cols + 2, a + cols + 1))
    obj = kit.mesh_obj(name, verts, faces, mat, smooth=True)
    obj.visible_shadow = False
    uv = obj.data.uv_layers.new().uv
    for face in obj.data.polygons:
        for corner in face.loop_indices:
            row, col = divmod(obj.data.loops[corner].vertex_index, cols + 1)
            uv[corner].vector = (col / cols, row / rows)


def arc(a, b, c, d):
    a, b, c, d = (Vector(p) for p in (a, b, c, d))
    return lambda t: (1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d


def word(body, pos, size, font, color, energy, angle=0, spacing=1):
    material = kit.glow_glass("Light through air " + body, color, energy, 1.1)
    obj = kit.lit_text(body, pos, size, material, font=font, bevel=0, extrude=size * 0.014,
                       spacing=spacing, face=(math.pi / 2, -angle, 0), name=body)
    obj.visible_shadow = False
    obj.data.resolution_u = 16


def cold_horizon():
    cam = kit.camera((0, -2.32, 0), (0, 0, 0), lens=41, fstop=2.8, focus=1.88)
    cam.rotation_euler.rotate_axis("Z", math.radians(13))
    globe((0.76, 0.16, -0.77), 1.19, 145, -27, 0, 1)
    starfield(cam, 803)
    kit.sun((0.65, 0.65, -0.13), "#849ACC", 0.15, 14, "Faint reflected planet light")


def skim(center, radius, altitude, trajectory):
    """Follow a path in screen space at a fixed height above the cloud shell."""
    def point(t):
        x, _, z = trajectory(t)
        height = math.sqrt(max(0, (radius + altitude)**2 - (x-center[0])**2 - (z-center[2])**2))
        return Vector((x, center[1] - height, z))
    return point


def first_reply():
    cam = kit.camera((0, -2.23, 0), (0, 0, 0), lens=42, fstop=2.8, focus=1.27)
    center, radius = (-0.20, 0.36, -0.10), 1.32
    globe(center, radius, 36, 20, 0, 2)
    warm = airglow_material("Coral in the cloud tops", "#F6A388", 1.8)
    cream = airglow_material("The answering light", "#FFE3B0", 1.43)
    track = arc((-0.73, 0, -0.23), (-0.39, 0, -0.23),
                (-0.19, 0, 0.064), (0.60, 0, 0.19))
    path = skim(center, radius, 0.046, track)
    airglow("The greeting passing over the ocean", path, 0.145, warm)
    answer = skim(center, radius, 0.041, arc(
        (-0.14, 0, -0.006), (0.20, 0, 0.13), (0.44, 0, 0.06), (0.61, 0, 0.20)))
    airglow("First light answering", answer, 0.080, cream, 1.6)
    p = path(0.57) + Vector((0, -0.054, 0.032))
    word("How are you?", p, 0.058, ITALIC, CREAM, 2.4, 0.31)
    kit.area((0.16, -1.43, 0.19), (0.19, -0.94, 0.11),
             "#FFD1A8", 1.0, 0.36, "Warmth reaching the cloud field")


def daylight():
    cam = kit.camera((0, -2.62, 0), (0, 0, 0), lens=46, fstop=2.8, focus=2.32)
    center, radius = (0.205, 0.09, -0.023), 0.45
    globe(center, radius, -61, 26, 0.07, 3)
    starfield(cam, 99, lambda x, z: -0.46 < x < -0.13 and 0.02 < z < 0.31)
    gold = airglow_material("Gold at the edge of day", "#FFDBA8", 1.0)
    peach = airglow_material("Warm light in the shallower band", "#F0AD97", 0.73)
    current = arc((-0.92, -0.37, -0.235), (-0.68, -0.44, -0.12),
                  (-0.50, -0.27, 0.08), (-0.16, -0.22, 0.065))
    airglow("The next word reaches the dawn edge", current, 0.16, gold)
    airglow("A warmer layer in the current",
            arc((-0.81, -0.40, -0.30), (-0.54, -0.40, -0.13),
                (-0.36, -0.24, 0.04), (-0.165, -0.21, 0.06)), 0.073, peach, 2.4)
    onward = skim(center, radius, 0.023, arc(
        (-0.17, 0, 0.064), (0.012, 0, 0.13), (0.22, 0, 0.19), (0.42, 0, 0.30)))
    airglow("The word carried forward by cloud light", onward, 0.085, gold)
    late_reply = skim(center, radius, 0.021, arc(
        (-0.13, 0, -0.20), (0.05, 0, -0.28), (0.32, 0, -0.22), (0.55, 0, -0.11)))
    airglow("Light settling around Earth's shadow", late_reply, 0.082, peach, 1.7)
    word("Thank you.", (-0.50, -0.37, -0.039), 0.065, SANS, CREAM, 1.65, 0.24, 1.12)
    word("Merci", (-0.57, -0.36, -0.172), 0.032, ITALIC, "#FFD9AB", 1.25, 0.24)
    word("Gracias", (0.168, -0.40, -0.232), 0.028, ITALIC, "#FFE8C3", 1.30, 0.05)
    kit.area((-0.37, -0.76, 0.19), (0.06, -0.25, 0.11),
             "#FFD4A2", 1.6, 0.58, "Daylight reflected into high cloud")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--still", type=int, choices=(1, 2, 3), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--scale", type=int, default=100, help="Resolution percentage for previews")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    sc = kit.reset()
    kit.render_setup(sc, samples=args.samples, bounces=3)
    sc.cycles.adaptive_threshold = 0.035
    sc.render.resolution_percentage = args.scale
    world(sc, args.still)
    (cold_horizon, first_reply, daylight)[args.still - 1]()
    # The sun and the area lights illuminate the scene. Tiny emissive decorations
    # remain visible in camera rays without entering the direct-light sampler.
    for mat in bpy.data.materials:
        mat.cycles.emission_sampling = "NONE"
    sc.render.filepath = str(args.out.resolve())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
