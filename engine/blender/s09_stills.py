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
GOLD = "#F7AE69"
ROSE = "#EA5A5E"
BLUE = "#62B2FA"
ITALIC = "cormorant-garamond-latin-600-italic.ttf"
BOLD = "jost-latin-700-normal.ttf"
TAU = math.tau
SUN = (-0.91, -0.61, 0.77)
MAPS = kit.ROOT / "assets" / "p3d" / "song09"


def map_image(tree, name, data=False):
    image = tree.nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(MAPS / name), check_existing=True)
    if data:
        image.image.colorspace_settings.name = "Non-Color"
    return image


def space(sc):
    world = bpy.data.worlds.new("Daylight fading into violet space")
    sc.world = world
    world.use_nodes = True
    n, links = world.node_tree.nodes, world.node_tree.links
    link = links.new
    ray = n.new("ShaderNodeTexCoord").outputs["Normal"]
    toward_light = n.new("ShaderNodeVectorMath")
    toward_light.operation = "DOT_PRODUCT"
    toward_light.inputs[1].default_value = Vector((0.41, -0.83, -0.41)).normalized()
    link(ray, toward_light.inputs[0])
    gradient = n.new("ShaderNodeValToRGB")
    stops = gradient.color_ramp.elements
    stops[0].position, stops[0].color = 0.45, kit.hex_rgb("#0C102A")
    stops[1].position, stops[1].color = 1.0, kit.hex_rgb("#E4A075")
    stops.new(0.74).color = kit.hex_rgb("#251E40")
    stops.new(0.90).color = kit.hex_rgb("#6F4056")
    link(toward_light.outputs["Value"], gradient.inputs["Fac"])

    dust = n.new("ShaderNodeTexNoise")
    dust.inputs["Scale"].default_value = 8.5
    dust.inputs["Detail"].default_value = 4.0
    dust.inputs["Roughness"].default_value = 0.64
    dust.inputs["Distortion"].default_value = 2.0
    stretch = n.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (1.0, 2.5, 2.7)
    link(ray, stretch.inputs[0])
    link(stretch.outputs[0], dust.inputs["Vector"])
    veil = n.new("ShaderNodeValToRGB")
    veil.color_ramp.elements[0].position = 0.39
    veil.color_ramp.elements[0].color = (0.016, 0.01, 0.034, 1)
    veil.color_ramp.elements[1].position = 0.73
    veil.color_ramp.elements[1].color = (0.13, 0.055, 0.067, 1)
    link(dust.outputs["Fac"], veil.inputs[0])
    sky = n.new("ShaderNodeMixRGB")
    sky.blend_type = "ADD"
    sky.inputs[0].default_value = 0.57
    link(gradient.outputs[0], sky.inputs[1])
    link(veil.outputs[0], sky.inputs[2])
    link(sky.outputs[0], n["Background"].inputs["Color"])
    n["Background"].inputs["Strength"].default_value = 0.74
    kit.sun(-Vector(SUN), "#FFE7C9", 2.8, 8, "Warm orbital sunlight")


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
    relief.inputs["Distance"].default_value = 0.002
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
    n["Map Range.002"].inputs["To Min"].default_value = 0.24
    specular = n.new("ShaderNodeMapRange")
    specular.inputs["To Min"].default_value = 0.5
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


def atmosphere():
    mat = orbit.atmosphere_material()
    tree = mat.node_tree
    n, link = tree.nodes, tree.links.new
    n["Layer Weight"].inputs["Blend"].default_value = 0.5
    n["Math"].inputs[1].default_value = 6.5
    sunlight = n.new("ShaderNodeVectorMath")
    sunlight.operation = "DOT_PRODUCT"
    sunlight.inputs[1].default_value = Vector(SUN).normalized()
    link(n.new("ShaderNodeNewGeometry").outputs["Normal"], sunlight.inputs[0])
    rim = n.new("ShaderNodeValToRGB")
    rim.color_ramp.elements[0].position = 0.0
    rim.color_ramp.elements[0].color = kit.hex_rgb("#427EF3")
    rim.color_ramp.elements[1].position = 0.87
    rim.color_ramp.elements[1].color = kit.hex_rgb("#FFF5DD")
    rim.color_ramp.elements.new(0.44).color = kit.hex_rgb("#83D9FF")
    link(sunlight.outputs["Value"], rim.inputs[0])
    link(rim.outputs[0], n["Emission"].inputs["Color"])
    n["Emission"].inputs["Strength"].default_value = 0.84
    return mat


def globe(center, radius, spin, tilt, bloom):
    rotation = (math.radians(11), math.radians(tilt), math.radians(spin))
    for name, ratio, mat in (
        ("Earth with terrain relief", 1, surface(bloom)),
        ("Cloud bands", 1.006, cloud_top()),
        ("Daylight atmosphere", 1.018, atmosphere()),
    ):
        shell = orbit.sphere(name, radius * ratio, mat, rot=rotation)
        shell.location = center
        if ratio > 1.01:
            shell.visible_shadow = False


def orbital_path(center, radius, pitch, roll, phase):
    """A tilted orbital loop with a slight wave in its altitude."""
    def point(t):
        r = radius * (1 + 0.032 * math.sin(3 * t + phase))
        x = r * math.cos(t)
        y = -r * math.sin(t) * math.cos(pitch)
        z = r * math.sin(t) * math.sin(pitch) + 0.018 * math.sin(2 * t + phase)
        return Vector(center) + Vector((
            x * math.cos(roll) - z * math.sin(roll),
            y,
            x * math.sin(roll) + z * math.cos(roll),
        ))
    return point


def ribbon(name, path, color, width, phase, end=TAU):
    """A twisted glowing band with a cream seam and a finer colored filament."""
    band = kit.glow_glass(name + " satin", color, 0.58, 1.8)
    seam = kit.emission(name + " seam", CREAM, 3.6)
    filament = kit.emission(name + " filament", color, 2.8)
    fibers = (-0.50, -0.46, -0.29, -0.24, -0.05, 0.03, 0.08, 0.28, 0.34, 0.50)
    spans = 480
    verts, faces = [], []
    for i in range(spans + 1):
        t = end * i / spans
        point = path(t)
        tangent = (path(t + 0.001) - path(t - 0.001)).normalized()
        across = tangent.cross(Vector((0, 1, 0))).normalized()
        twist = 0.68 * math.sin(3 * t + phase)
        across = across * math.cos(twist) + tangent.cross(across) * math.sin(twist)
        normal = tangent.cross(across)
        taper = 1.0 if end == TAU else max(0.05, math.sin(math.pi * i / spans) ** 0.55)
        w = width * taper * (0.77 + 0.23 * math.sin(4 * t + phase))
        for edge in fibers:
            ripple = 0.07 * math.sin(14 * t + edge * 9 + phase)
            cup = 0.5 * edge ** 2 + ripple
            verts.append(point + (across * edge + normal * cup) * w)
        if i:
            for j in range(len(fibers) - 1):
                a = len(fibers) * (i - 1) + j
                b = a + len(fibers)
                faces.append((a, a + 1, b + 1, b))
    obj = kit.mesh_obj(name, verts, faces, band, smooth=True)
    obj.visible_shadow = False
    obj.data.materials.append(seam)
    obj.data.materials.append(filament)
    for face in obj.data.polygons:
        strip = face.index % (len(fibers) - 1)
        face.material_index = {0: 2, 2: 2, 4: 1, 7: 2}.get(strip, 0)


def word(body, loc, size, mat, font, angle=0):
    obj = kit.lit_text(body, loc, size, mat, font=font, extrude=size * 0.027,
                       bevel=0, face=(math.pi / 2, angle, 0), name=body)
    obj.data.resolution_u = 16
    return obj


def expression(label, x, y, z, size):
    quote, _ = orbit.EXPR[label]
    warm = kit.glow_glass(label + " cream light", CREAM, 5.1, 1.7)
    word(label, (x, y, z), size, warm, BOLD)
    word(quote, (x, y, z - size * 0.77), size * 0.52, warm, ITALIC)


def kind_words(entries):
    mat = kit.glow_glass("The words travelling on the ribbons", "#FFE8CD", 2.6, 1.4)
    for body, loc, size, angle in entries:
        word(body, loc, size, mat, ITALIC, angle)



def words_along(path, entries, lift=0.91):
    placements = []
    for body, t, size in entries:
        loc = path(t) + Vector((0, -0.011, lift * size))
        tangent = path(t + 0.005) - path(t - 0.005)
        angle = math.atan2(tangent.z, tangent.x)
        angle = (angle + math.pi / 2) % math.pi - math.pi / 2
        # The letters rise from the band while keeping a comfortable reading angle.
        placements.append((body, loc, size, max(-0.48, min(0.48, -angle))))
    kind_words(placements)


def ribbon_motes(path, start, end, seed):
    rng = random.Random(seed)
    mat = kit.emission("Warm dust in the ribbon light", "#FFD4AC", 4)
    for _ in range(155):
        point = path(rng.uniform(start, end))
        point += Vector(tuple(rng.gauss(0, spread) for spread in (0.009, 0.022, 0.012)))
        kit.uv_sphere("Ribbon dust", rng.uniform(0.00035, 0.0016), point, mat, seg=10, rings=6)


def sparkles(cam, seed, protected, petal_clusters=()):
    rng = random.Random(seed)
    palette = [kit.emission("Starlight", c, s) for c, s in
               [("#FFF2CD", 4.5), ("#FFD2A5", 3), ("#D9C7FF", 2.4), ("#AECFFF", 1.1)]]
    for i in range(320):
        x, z = rng.uniform(-0.55, 0.55), rng.uniform(-0.53, 0.53)
        if protected(x, z):
            continue
        # Positions are sampled in camera space so near motes and far stars share the framing.
        y = rng.uniform(cam.location.y + 0.21, -0.85) if i < 44 else rng.uniform(0.3, 2.8)
        depth = y - cam.location.y
        span = depth * cam.data.sensor_width / cam.data.lens
        loc = (x * span, y, z * span * 9 / 16)
        radius = depth * rng.uniform(0.00018, 0.00135)
        kit.uv_sphere("Soft star" if i >= 44 else "Near amber mote", radius, loc,
                      palette[rng.randrange(len(palette))], seg=12, rings=8)
    petal_mats = [kit.principled("Carnation " + c, c, rough=0.38, emit=c, emit_strength=0.15)
                  for c in ("#DA587B", "#F2929F", "#FFE0C7")]
    for center, spread, sizes in [
        ((-0.23, -0.70, -0.112), (0.085, 0.14, 0.038), (0.012, 0.030)),
        ((0.27, -0.57, 0.153), (0.038, 0.10, 0.050), (0.014, 0.028)),
    ] + list(petal_clusters):
        for petal in kit.scatter_petals(6, center, spread, petal_mats, rng, size=sizes):
            depth = petal.location.y - cam.location.y
            span = depth * cam.data.sensor_width / cam.data.lens
            if protected(petal.location.x / span, petal.location.z / (span * 9 / 16)):
                bpy.data.objects.remove(petal, do_unlink=True)


def petal_material(color):
    mat = kit.principled("Carnation silk " + color, color, rough=0.5, sss=0.09)
    tree = mat.node_tree
    n, link = tree.nodes, tree.links.new
    uv = n.new("ShaderNodeTexCoord").outputs["UV"]
    tint = n.new("ShaderNodeValToRGB")
    tint.color_ramp.elements[0].color = kit.hex_rgb(color)
    tint.color_ramp.elements[1].color = kit.hex_rgb("#FFCDB6")
    tint.color_ramp.elements.new(0.81).color = kit.hex_rgb(color)
    separate = n.new("ShaderNodeSeparateXYZ")
    link(uv, separate.inputs[0])
    link(separate.outputs["Y"], tint.inputs[0])
    shader = n["Principled BSDF"]
    link(tint.outputs[0], shader.inputs["Base Color"])

    waves = n.new("ShaderNodeTexWave")
    waves.inputs["Scale"].default_value = 10
    waves.inputs["Distortion"].default_value = 1.1
    link(uv, waves.inputs[0])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.00012
    bump.inputs["Strength"].default_value = 0.31
    link(waves.outputs["Color"], bump.inputs["Height"])
    link(bump.outputs["Normal"], shader.inputs["Normal"])
    translucence = n.new("ShaderNodeBsdfTranslucent")
    link(tint.outputs[0], translucence.inputs["Color"])
    mix = n.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = 0.24
    link(shader.outputs[0], mix.inputs[1])
    link(translucence.outputs[0], mix.inputs[2])
    link(mix.outputs[0], n["Material Output"].inputs["Surface"])
    return mat


def carnation(center, radius, rotation, seed):
    """Build five overlapping whorls of veined, scalloped petals."""
    rng = random.Random(seed)
    mats = [petal_material(color) for color in ("#A82F58", "#D74F73", "#EA7F91", "#F0A398")]
    verts, uvs, faces, shades = [], [], [], []
    nx, ny = 24, 13
    for layer, count in enumerate((12, 11, 10, 8, 6)):
        reach = 1.0 - layer * 0.14
        for j in range(count):
            angle = TAU * (j + layer * 0.37) / count + rng.uniform(-0.08, 0.08)
            ca, sa = math.cos(angle), math.sin(angle)
            length = radius * reach * rng.uniform(0.90, 1.09)
            width = length * rng.uniform(0.70, 0.85)
            ripple = rng.uniform(0, TAU)
            color = min(3, max(0, 3 - layer + rng.choice((-1, 0, 0, 1))))
            start = len(verts)
            for iy in range(ny + 1):
                v = iy / ny
                for ix in range(nx + 1):
                    u = ix / nx
                    side = (u - 0.5) * width * (0.12 + 0.88 * math.sin(1.74 * v))
                    flute = math.sin(u * TAU * 4.5 + ripple) + 0.34 * math.sin(u * TAU * 10.5)
                    r = length * (0.08 + 0.93 * v + 0.066 * v ** 5 * flute)
                    cup = v * (0.2 + layer * 0.08) + 0.15 * (2 * u - 1) ** 2 * v
                    depth = radius * (0.043 * layer + cup - 0.24 * v ** 5 + flute * v ** 3 * 0.064)
                    verts.append((r * ca - side * sa, r * sa + side * ca, depth))
                    uvs.append((u, v))
                    if iy and ix:
                        a = start + (iy - 1) * (nx + 1) + ix - 1
                        faces.append((a, a + 1, a + nx + 2, a + nx + 1))
                        shades.append(color)
    obj = kit.mesh_obj("Ruffled orbital carnation", verts, faces, mats[0], smooth=True)
    obj.location, obj.rotation_euler = center, rotation
    for mat in mats[1:]:
        obj.data.materials.append(mat)
    layer = obj.data.uv_layers.new()
    for face, shade in zip(obj.data.polygons, shades):
        face.material_index = shade
        for index in face.loop_indices:
            layer.data[index].uv = uvs[obj.data.loops[index].vertex_index]
    return obj


def flower_light(sc):
    flowers = bpy.data.collections.new("Carnation light receivers")
    for obj in sc.objects:
        if obj.name.startswith("Ruffled orbital carnation"):
            flowers.objects.link(obj)
    key = kit.area((-0.68, -1.0, 0.52), (0, -0.23, -0.13),
                   color="#FFBC8D", power=13, size=0.27, name="Warm light on drifting blossoms")
    fill = kit.area((0.48, -0.9, 0.09), (0.06, -0.25, -0.08),
                    color="#D8C7FF", power=4.5, size=0.44, name="Cool reflected fill")
    for light in (key, fill):
        light.light_linking.receiver_collection = flowers


def greeting():
    cam = kit.camera((0, -1.47, 0), (0, 0, 0), lens=44, fstop=2.2, focus=1.12)
    carnation((-0.294, -0.34, -0.147), 0.092, (1.20, 0.24, -0.14), 985)
    center = (0.29, 0.01, -0.291)
    globe(center, 0.435, 42, -19, 0.36)
    path = orbital_path(center, 0.517, 0.64, 0.72, 1.9)
    ribbon("First coral ribbon", path, ROSE, 0.017, 0.6)
    drift = orbital_path((0.28, 0.020, -0.292), 0.54, 0.68, 0.727, 1.3)
    ribbon("Fine gold edging", drift, GOLD, 0.005, 2, 4.7)
    expression("Greeting", -0.218, -0.335, 0.154, 0.093)
    words_along(path, [("Hola", 1.86, 0.031), ("Bonjour", 1.40, 0.034), ("Ciao", 0.87, 0.031)])
    ribbon_motes(path, 0.48, 2.0, 76)
    sparkles(cam, 25, lambda x, z: -0.46 < x < -0.02 and 0.16 < z < 0.47,
             [((-0.31, -0.46, -0.165), (0.073, 0.08, 0.081), (0.023, 0.041))])


def concession():
    cam = kit.camera((0, -1.68, 0), (0, 0, 0), lens=45, fstop=2.5, focus=1.41)
    carnation((0.349, -0.255, -0.167), 0.112, (1.33, -0.30, 0.22), 932)
    center = (-0.172, 0.035, -0.026)
    globe(center, 0.299, 123, 14, 0.78)
    blue_path = orbital_path(center, 0.386, 0.24, -0.40, 2)
    ribbon("Concession in blue", blue_path, BLUE, 0.019, 2.4)
    coral_path = orbital_path(center, 0.369, -0.22, 0.41, 1)
    ribbon("Coral passing over blue", coral_path, ROSE, 0.016, 1)
    ribbon("Amber echo", orbital_path(center, 0.412, 0.29, -0.44, 1.2),
           GOLD, 0.010, 1.5)
    for i, color in enumerate(("#5ABA5A", "#F6CE46", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96")):
        path = orbital_path(center, 0.337 + 0.006 * i, -0.40 + 0.045 * i, 0.39, i)
        ribbon("Campaign thread " + color, path, color, 0.005, i)
    expression("Concession", 0.312, -0.284, 0.155, 0.079)
    words_along(coral_path, [("Gracias", 2.72, 0.033)], lift=1.38)
    words_along(blue_path, [("Obrigado", 0.40, 0.033), ("Merci", 1.96, 0.030)], lift=1.55)
    ribbon_motes(coral_path, 1.12, 2.86, 68)
    sparkles(cam, 81, lambda x, z: 0.08 < x < 0.48 and 0.16 < z < 0.46,
             [((0.24, -0.58, -0.135), (0.065, 0.13, 0.045), (0.017, 0.033))])


def heart_path(radius, phase):
    def point(t):
        x = 16 * math.sin(t) ** 3
        z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        return Vector((radius * x, -0.010 + 0.073 * math.sin(t + phase),
                       radius * z + 0.047 + 0.009 * math.sin(4 * t + phase)
                       + 0.042 * max(0, math.cos(t)) ** 14))
    return point


def heart():
    cam = kit.camera((0, -1.65, 0), (0, 0, 0), lens=44, fstop=2.8, focus=1.49)
    carnation((-0.397, -0.20, -0.150), 0.108, (1.03, 0.35, 0.21), 924)
    carnation((0.36, 0.02, -0.143), 0.076, (1.43, -0.50, 0.21), 219)
    center = (0.0, 0.045, -0.014)
    globe(center, 0.187, -24, -11, 0.68)
    for i, (color, radius, width) in enumerate([
        (ROSE, 0.0200, 0.023), (GOLD, 0.0216, 0.013), ("#EE83AF", 0.0226, 0.009),
    ]):
        ribbon("Heart ribbon " + color, heart_path(radius, 0.55 * i), color, width, 0.9 * i)
    ribbon("The last orbit", orbital_path(center, 0.233, 0.29, -0.24, 1.6),
           "#B6A4ED", 0.007, 0.4)
    outer = heart_path(0.0226, 1.10)
    words_along(outer, [("Merci", 4.88, 0.036), ("Danke", 1.38, 0.036)])
    ribbon_motes(outer, 0.4, 5.8, 54)
    sparkles(cam, 103, lambda x, z: 0.17 < abs(x) < 0.31 and 0.28 < z < 0.46,
             [((-0.34, -0.47, -0.074), (0.07, 0.12, 0.07), (0.021, 0.050)),
              ((0.37, -0.42, -0.089), (0.06, 0.12, 0.055), (0.021, 0.045))])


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
    space(sc)
    (greeting, concession, heart)[args.still - 1]()
    flower_light(sc)
    # The sun and the area lights illuminate the scene. Tiny emissive decorations
    # remain visible in camera rays without entering the direct-light sampler.
    for mat in bpy.data.materials:
        mat.cycles.emission_sampling = "NONE"
    sc.render.filepath = str(args.out.resolve())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
