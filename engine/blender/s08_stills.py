"""Render one Song 8 design still in Blender.

blender -b -P engine/blender/s08_stills.py -- --still 1 --out still.png
python3 engine/blender/post.py still.png still.jpg
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Quaternion, Vector
from mathutils.noise import fractal

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import kit
from p3d.words import EXPRESSIONS


CREAM = "#FFF4E4"


def twig(points, radius, material):
    curve = bpy.data.curves.new("Tapering wood", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 12
    curve.bevel_resolution = 3
    curve.bevel_depth = radius
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for index, (point, xyz) in enumerate(zip(spline.bezier_points, points)):
        point.co = xyz
        point.handle_left_type = point.handle_right_type = "AUTO"
        point.radius = (1 - index / (len(points) - 1)) ** 0.8 + 0.05
    curve.materials.append(material)
    kit.link(bpy.data.objects.new("Blossom branch", curve))


def petal_mesh(material, phase):
    """A cupped petal with a cleft tip and rippled edge, oriented along +X."""
    verts, faces = [], []
    rows, cols = 15, 11
    for i in range(rows):
        t = i / (rows - 1)
        width = 0.022 + 0.46 * math.sin(math.pi * t * 0.78) ** 1.2
        for j in range(cols):
            u = 2 * j / (cols - 1) - 1
            x = t - t ** 7 * (0.15 * u ** 4 + 0.07 * math.exp(-20 * u * u))
            y = width * u + 0.06 * t * t * math.sin(phase)
            z = 0.27 * t ** 2 + 0.16 * u * u * t + 0.045 * t ** 3 * math.sin(11 * u + phase)
            verts.append((x, y, z))
            if i and j:
                v = i * cols + j
                faces.append((v - cols - 1, v - cols, v, v - 1))
    mesh = bpy.data.meshes.new("Cupped petal")
    mesh.from_pydata(verts, [], faces)
    uv = mesh.uv_layers.new(name="Petal coordinates")
    for face in mesh.polygons:
        for loop in face.loop_indices:
            row, col = divmod(mesh.loops[loop].vertex_index, cols)
            uv.data[loop].uv = (row / (rows - 1), col / (cols - 1))
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    return mesh


def petals():
    meshes = []
    for color in ("#F4AFBB", "#E66489", "#FFE3D3", "#CF597A", "#F8C4C4"):
        mat = kit.principled("Silk petal " + color, color, 0.49, bump=0.16, bump_scale=57)
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        diffuse = nodes.get("Principled BSDF")
        coords = nodes.new("ShaderNodeTexCoord")
        axes = nodes.new("ShaderNodeSeparateXYZ")
        links.new(coords.outputs["UV"], axes.inputs[0])
        tone = nodes.new("ShaderNodeValToRGB")
        tone.color_ramp.elements[0].color = kit.hex_rgb("#AA385D")
        tone.color_ramp.elements[1].color = kit.hex_rgb(color)
        tone.color_ramp.elements[1].position = 0.81
        links.new(axes.outputs["X"], tone.inputs[0])
        links.new(tone.outputs[0], diffuse.inputs["Base Color"])
        grain = nodes.new("ShaderNodeVectorMath")
        grain.operation = "MULTIPLY"
        links.new(coords.outputs["UV"], grain.inputs[0])
        grain.inputs[1].default_value = (2, 35, 1)
        filigree = nodes.new("ShaderNodeTexNoise")
        filigree.inputs["Scale"].default_value = 2.8
        links.new(grain.outputs["Vector"], filigree.inputs["Vector"])
        bump = next(node for node in nodes if node.type == "BUMP")
        links.new(filigree.outputs["Fac"], bump.inputs["Height"])
        bump.inputs["Distance"].default_value = 0.004
        translucent = nodes.new("ShaderNodeBsdfTranslucent")
        links.new(tone.outputs[0], translucent.inputs["Color"])
        mix = nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = 0.36
        links.new(diffuse.outputs[0], mix.inputs[1])
        links.new(translucent.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], nodes.get("Material Output").inputs["Surface"])
        meshes.append(petal_mesh(mat, len(meshes) * 1.8))
    return meshes


def instance(mesh, name, loc, scale):
    obj = kit.link(bpy.data.objects.new(name, mesh))
    obj.location = loc
    obj.scale = (scale,) * 3
    return obj


def blossom(center, size, opening, rng, meshes, pollen, heart, axis=None, dew=None):
    axis = axis or Vector((rng.uniform(-0.56, 0.56), -1, rng.uniform(-0.28, 0.78)))
    rotation = axis.to_track_quat("Z", "Y")
    angle = rng.uniform(0, math.tau)
    for i in range(5):
        a = angle + i * math.tau / 5 + rng.uniform(-0.1, 0.1)
        petal = instance(rng.choice(meshes), "Blossom petal", center, size * rng.uniform(0.89, 1.12))
        spin = Quaternion((0, 0, 1), a)
        cup = Quaternion((0, 1, 0), -(1 - opening) * 1.75)
        turn = rotation @ spin @ cup
        petal.rotation_euler = turn.to_euler()
        if dew is not None:
            for j in range(2):
                t = rng.uniform(0.48, 0.83)
                u = rng.uniform(-0.17, 0.17)
                local = Vector((t, u, 0.27 * t * t + 0.04))
                drop = instance(dew, "Dew resting on petal", center + turn @ local * size,
                                size * rng.uniform(0.022, 0.047))
                drop.scale.z *= 0.79
                drop.rotation_euler = turn.to_euler()
    instance(heart, "Rose calyx", center, size * 0.14)
    if opening < 0.7:
        return
    for i in range(17):
        a = i * 2.4
        r = rng.uniform(0.14, 0.34)
        tip = center + rotation @ Vector((math.cos(a) * r, math.sin(a) * r, rng.uniform(0.17, 0.42))) * size
        stamen = instance(pollen, "Filament", (center + tip) * 0.5, size * 0.018)
        stamen.scale.z = (tip - center).length * 0.54
        stamen.rotation_euler = (tip - center).to_track_quat("Z", "Y").to_euler()
        instance(pollen, "Golden anther", tip, size * rng.uniform(0.034, 0.052))


def leaf_mesh():
    material = kit.principled("Bronze-green leaf", "#566141", 0.33, noise=0.3,
                              noise_scale=17, bump=0.18, bump_scale=56)
    verts, faces = [], []
    for i in range(17):
        t = i / 16
        width = (0.015 + 0.24 * math.sin(math.pi * t) ** 0.8) * (1 + 0.07 * (-1) ** i)
        for j in range(9):
            u = (j - 4) / 4
            verts.append((t, u * width + 0.11 * t * t,
                          0.25 * t ** 2 + 0.18 * width * (1 - abs(u)) - 0.09 * t * u))
            if i and j:
                k = len(verts) - 1
                faces.append((k - 10, k - 9, k, k - 1))
    leaf = kit.mesh_obj("Serrated leaf prototype", verts, faces, material, smooth=True)
    leaf.location = (0, 20, -12)
    return leaf.data


def close_branch(rng, side, meshes):
    bark = kit.principled("Fissured plum bark", "#574044", 0.8, noise=0.65,
                          noise_scale=21, bump=0.54, bump_scale=72)
    nodes = bark.node_tree.nodes
    links = bark.node_tree.links
    bark_coords = nodes.new("ShaderNodeTexCoord")
    grain = nodes.new("ShaderNodeVectorMath")
    grain.operation = "MULTIPLY"
    grain.inputs[1].default_value = (2.5, 4, 0.46)
    links.new(bark_coords.outputs["Object"], grain.inputs[0])
    for node in nodes:
        if node.type == "TEX_NOISE":
            links.new(grain.outputs["Vector"], node.inputs["Vector"])
        if node.type == "BUMP":
            node.inputs["Distance"].default_value = 0.037

    gold = kit.principled("Honey pollen", "#EDB25F", 0.56)
    rose = kit.principled("Calyx", "#922C4D", 0.64)
    anther = kit.uv_sphere("Anther prototype", 1, (0, 20, -12), gold, 8, 5)
    pollen = anther.data
    heart = kit.uv_sphere("Calyx prototype", 1, (0, 20, -12), rose, 12, 8).data

    def p(x, y, z):
        return Vector((x * side, y, z))

    # Keep the branch across the lower frame, leaving the valley open above it.
    limb = [p(1.02, -0.10, -0.46), p(0.67, 0.12, -0.29), p(0.45, 0.01, -0.24),
            p(0.24, 0.24, -0.30), p(-0.13, 0.3, -0.39)]
    twig(limb, 0.059, bark)
    tips = []
    for i in range(10):
        a, b = limb[i // 3], limb[i // 3 + 1]
        root = a.lerp(b, 0.25 + (i % 3) * 0.27)
        end = root + p(rng.uniform(-0.21, 0.03), rng.uniform(-0.21, 0.27),
                       rng.uniform(0.12, 0.31))
        mid = root.lerp(end, 0.55) + p(0.016, -0.02, -0.043)
        twig([root, mid, end], rng.uniform(0.006, 0.012), bark)
        tips.append((mid, end))

    for i in range(30):
        mid, end = tips[i % len(tips)]
        center = mid.lerp(end, rng.uniform(0.18, 1.04))
        center += p(rng.uniform(-0.07, 0.07), rng.uniform(-0.082, 0.04), rng.uniform(-0.052, 0.061))
        if abs(center.x) < 0.59 and -0.31 < center.z < 0.19:
            continue
        twig([mid, mid.lerp(center, 0.53) + p(0, 0, -0.018), center], 0.0045, bark)
        opening = rng.uniform(0.82, 1.0) if i < 28 else rng.uniform(0.28, 0.48)
        blossom(center, rng.uniform(0.039, 0.087), opening, rng, meshes, pollen, heart)

    # Individual foreground flowers hold the focus while the crown falls away.
    clear = kit.principled("Clear dew", "#FFE4D5", 0.11, transmission=0.67,
                           emit="#FFD2A9", emit_strength=0.12)
    dew = kit.uv_sphere("Dew prototype", 1, (0, 20, -12), clear, 16, 10).data
    heroes = [(0.38, -0.11, -0.13, 0.165, 0.98), (0.57, -0.061, 0.15, 0.122, 0.98)]
    for i, (x, y, z, size, opening) in enumerate(heroes):
        root = min(limb, key=lambda v: abs(v.x - side * x))
        center = p(x, y, z)
        mid = root.lerp(center, 0.54) + p(0.045, 0.045, -0.025)
        twig([root, mid, center], 0.012, bark)
        blossom(center, size, opening, rng, meshes, pollen, heart,
                axis=p(-0.28 if i == 0 else 0.49, -1, 0.29), dew=dew)

    green = leaf_mesh()
    for i in range(12):
        mid, end = tips[i % len(tips)]
        root = mid.lerp(end, rng.uniform(0.18, 0.72))
        leaf = instance(green, "Young leaf", root, rng.uniform(0.085, 0.15))
        leaf.rotation_euler = (rng.uniform(0.62, 2.15), rng.uniform(-0.8, 0.1), rng.uniform(0, math.tau))

    # A softer adjacent spray below the words connects the tree to the valley.
    base = p(-1.38, 0.70, -0.60)
    middle = p(-0.88, 0.73, -0.53)
    tip = p(-0.48, 0.81, -0.48)
    twig([base, middle, tip], 0.027, bark)
    for i in range(6):
        root = middle.lerp(tip, i / 6)
        center = root + p(rng.uniform(-0.09, 0.14), rng.uniform(-0.045, 0.14), rng.uniform(0.025, 0.15))
        twig([root, root.lerp(center, 0.5) + p(0, 0, -0.023), center], 0.006, bark)
        blossom(center, rng.uniform(0.038, 0.068), rng.uniform(0.68, 1), rng, meshes, pollen, heart)
        leaf = instance(green, "Young leaf", root, rng.uniform(0.09, 0.17))
        leaf.rotation_euler = (0.55 + i * 0.22, 0.2, i * 1.7)

    # Out of focus limbs catch warm light deeper inside the crown.
    for i in range(7):
        z = rng.uniform(-0.67, 0.64)
        root = p(rng.uniform(1.3, 1.85), rng.uniform(0.65, 1.8), z)
        end = root + p(rng.uniform(-1.06, -0.46), rng.uniform(-0.35, 0.48), rng.uniform(-0.15, 0.43))
        twig([root + p(0.9, 0.12, -0.25), root, root.lerp(end, 0.5) + p(0, -0.13, -0.05), end], 0.017, bark)
        for t in (0.48, 0.76, 1):
            blossom(root.lerp(end, t), rng.uniform(0.05, 0.11), 0.9,
                    rng, meshes, pollen, heart)


def close_ridges(rng):
    # Layered terrain meshes give the slopes actual depth and parallax.
    for layer, (depth, base, color) in enumerate((
        (32, -3.0, "#A7788E"), (20, -2.6, "#725477"), (12, -2.2, "#453A58"),
        (5.5, -1.45, "#232134"),
    )):
        verts, faces = [], []
        peaks = [(rng.uniform(-1.3, 1.3), rng.uniform(0.4, 1.45), rng.uniform(0.08, 0.35))
                 for _ in range(7)]
        for row in range(7):
            for i in range(130):
                u = i / 129 * 3.4 - 1.7
                h = max(height * math.exp(-abs((u - x) / width) ** 1.4)
                        for x, height, width in peaks)
                h += 0.065 * math.sin(u * 35 + layer) + 0.018 * math.sin(u * 113)
                verts.append((u * depth * 0.53, depth + row * 0.22,
                              base + h * depth * 0.065 - (abs(row - 3) / 3) ** 4 * 4.5))
                if row and i:
                    j = len(verts) - 1
                    faces.append((j - 131, j - 130, j, j - 1))
        mat = kit.principled("Haze on distant stone", color, 0.92, emit=color,
                             emit_strength=0.24)
        kit.mesh_obj("Layered summit ridge", verts, faces, mat)


def close_atmosphere(scene, rng, meshes):
    side = -1
    sky = kit.night_sky(scene, top="#181633", mid="#704766", horizon="#835D8B",
                        strength=0.46, stars=0.52)
    nodes = sky.node_tree.nodes
    links = sky.node_tree.links
    ramp = next(node.color_ramp for node in nodes if node.type == "VALTORGB")
    ramp.elements[0].position = 0.32
    ramp.elements[1].position = 0.48
    ramp.elements[2].position = 0.69
    ramp.interpolation = "EASE"
    axes = next(node for node in nodes if node.type == "SEPXYZ")
    altitude = nodes.new("ShaderNodeMapRange")
    altitude.inputs["From Min"].default_value = -0.29
    altitude.inputs["From Max"].default_value = 0.32
    links.new(axes.outputs["Z"], altitude.inputs["Value"])
    ramp_node = next(node for node in nodes if node.type == "VALTORGB")
    links.new(altitude.outputs[0], ramp_node.inputs["Fac"])
    close_ridges(rng)

    warm = "#FFCC97"
    kit.sun((0.12, -1, -0.33), warm, 0.92, 11)
    kit.area((0.05, -1.7, 1.25), (0, 0, -0.05), "#B5A9EF", 53, 2.6, "Sky fill")
    kit.area((side * 0.68, 0.84, 0.73), (side * 0.46, 0, -0.13), "#FFBA88", 45, 0.82, "Gold through petals")
    kit.mist_volume("Sunlit summit air", (8, 8, 5), (0, 2.0, 0.7), 0.015, (0.91, 0.82, 0.83, 1))

    # Crossed spot cones describe the fall of light in the mist.
    for i, offset in enumerate((-0.19, 0.04, 0.25)):
        loc = Vector((side * (0.97 + offset), 0.98 + i * 0.11, 1.79))
        target = Vector((side * (0.39 + offset * 0.45), 0.05, -0.38))
        light = bpy.data.lights.new("Descending sunshine", "SPOT")
        light.energy = (41, 60, 47)[i]
        light.color = kit.hex_rgb("#FFD499")[:3]
        light.spot_size = math.radians((16, 24, 14)[i])
        light.spot_blend = 0.88
        light.shadow_soft_size = 0.11
        obj = kit.link(bpy.data.objects.new(light.name, light))
        obj.location = loc
        obj.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()

    motes = kit.emission("Amber sparks", "#FFD695", 6)
    dot = kit.uv_sphere("Mote prototype", 1, (0, 20, -12), motes, 8, 5).data
    # Distant motes resolve into larger amber and lilac bokeh through the near focus.
    blur = kit.uv_sphere("Bokeh prototype", 1, (0, 20, -12),
                         kit.emission("Warm distant sparks", "#FFD8A4", 3.4), 12, 8).data
    for i in range(24):
        loc = (rng.uniform(-2.05, 2.05), rng.uniform(1.5, 5.2), rng.uniform(-0.75, 0.72))
        if not in_word_pocket(scene, loc, side):
            instance(blur, "Distant light", loc, rng.uniform(0.008, 0.022))

    for i in range(70):
        y = rng.uniform(-0.38, 4.0)
        if i < 50:
            z = rng.uniform(-0.48, 0.99)
            x = side * (0.47 + 0.32 * (z + 0.25) + rng.gauss(0, 0.14))
        else:
            x, z = rng.uniform(-1.9, 1.9), rng.uniform(-0.65, 0.89)
        if in_word_pocket(scene, (x, y, z), side):
            continue
        size = rng.uniform(0.0012, 0.0042) * (1 + 0.28 * y)
        spark = instance(dot, "Light in the air", (x, y, z), size)
        if i < 8:
            spark.scale.z *= rng.uniform(2, 4)
            spark.rotation_euler.y = side * 0.29

    for i in range(38):
        loc = (rng.uniform(-0.98, 1.0), rng.uniform(-0.40, 1.1), rng.uniform(-0.58, 0.61))
        if in_word_pocket(scene, loc, side):
            continue
        petal = instance(rng.choice(meshes), "Drifting petal", loc, rng.uniform(0.018, 0.077))
        petal.rotation_euler = (rng.uniform(0.3, 2.8), rng.uniform(-1, 1), rng.uniform(0, math.tau))


def in_word_pocket(scene, loc, side):
    xy = world_to_camera_view(scene, scene.camera, Vector(loc))
    center = 0.5 - 0.21 * side
    return abs(xy.x - center) < 0.23 and 0.39 < xy.y < 0.75


def skyline(scene, medium):
    world = bpy.data.worlds.new("Last light over the mountain")
    world.use_nodes = True
    scene.world = world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    sky = nodes.get("Background")
    sky.inputs["Strength"].default_value = 0.6
    coord = nodes.new("ShaderNodeTexCoord")
    axis = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coord.outputs["Normal"], axis.inputs[0])
    altitude = nodes.new("ShaderNodeMapRange")
    altitude.inputs["From Min"].default_value = -0.13
    altitude.inputs["From Max"].default_value = 0.25
    links.new(axis.outputs["Z"], altitude.inputs[0])
    ramp = nodes.new("ShaderNodeValToRGB")
    for i, (position, color) in enumerate(((0, "#77728E"), (0.29, "#F8B57E"),
                                           (0.42, "#C98791"), (0.65, "#504366"),
                                           (1, "#222747"))):
        element = ramp.color_ramp.elements[i] if i < 2 else ramp.color_ramp.elements.new(position)
        element.position = position
        element.color = kit.hex_rgb(color)
    links.new(altitude.outputs[0], ramp.inputs[0])
    stretched = nodes.new("ShaderNodeVectorMath")
    stretched.operation = "MULTIPLY"
    stretched.inputs[1].default_value = (2, 2, 13)
    links.new(coord.outputs["Normal"], stretched.inputs[0])
    clouds = nodes.new("ShaderNodeTexNoise")
    clouds.inputs["Scale"].default_value = 5
    clouds.inputs["Detail"].default_value = 4
    links.new(stretched.outputs[0], clouds.inputs["Vector"])
    haze = nodes.new("ShaderNodeValToRGB")
    haze.color_ramp.elements[0].position = 0.47
    haze.color_ramp.elements[1].position = 0.77
    haze.color_ramp.elements[1].color = kit.hex_rgb("#D6A1A2")
    links.new(clouds.outputs["Fac"], haze.inputs[0])
    mix = nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "SCREEN"
    mix.inputs[0].default_value = 0.23 if medium else 0.31
    links.new(ramp.outputs[0], mix.inputs[1])
    links.new(haze.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], sky.inputs["Color"])


def mountain_surface(x, y):
    spine = (abs(x + 0.33 * y) / 13) ** 1.48 + (abs(y) / 13) ** 1.5
    stone = fractal(Vector((x * 0.18, y * 0.18, 0.72)), 0.92, 2.19, 5)
    shoulder = 2.1 * math.exp(-((x + 5) / 3.9) ** 2 - ((y + 3) / 7.6) ** 2)
    return -2.6 * spine + 0.73 * stone + shoulder - 0.31


def terrain(scene, rng, medium):
    stone = kit.principled("Fractured blue slate", "#49455B", 0.86, noise=0.73,
                          noise_scale=0.64, bump=0.48, bump_scale=3.6)
    nodes, links = stone.node_tree.nodes, stone.node_tree.links
    for node in nodes:
        if node.type == "BUMP":
            node.inputs["Distance"].default_value = 0.27
    n = 209
    verts, faces = [], []
    for j in range(n):
        y = (j / (n - 1) - 0.5) * 69
        for i in range(n):
            x = (i / (n - 1) - 0.5) * 69
            verts.append((x, y, mountain_surface(x, y)))
            k = len(verts) - 1
            if i and j:
                faces.append((k - n - 1, k - n, k, k - 1))
    kit.mesh_obj("Summit and eroded slopes", verts, faces, stone, smooth=True)

    for layer, (depth, height, tint) in enumerate((
        (29, 3.8, "#4B4968"), (44, 6.6, "#625973"), (68, 10, "#8B7184"),
        (100, 14, "#AA8693"), (140, 20, "#BC9098"),
    )):
        verts, faces = [], []
        peaks = [(rng.uniform(-1.1, 1.1), rng.uniform(0.24, 0.98), rng.uniform(0.06, 0.27))
                 for _ in range(12)]
        for j in range(14):
            for i in range(166):
                u = i / 165 * 5.6 - 2.8
                peak = max(a * math.exp(-abs((u - x) / w) ** 1.4) for x, a, w in peaks)
                variation = fractal(Vector((u * 9.2, j * 0.12, 1.2 + layer)), 1, 2, 4)
                z = -height * 0.47 + height * (peak + variation * 0.24)
                z -= height * (abs(j - 9) / 9) ** 1.8 * 4.7
                verts.append((u * depth * 0.72, depth + (j - 6) * depth * 0.019, z))
                k = len(verts) - 1
                if i and j:
                    faces.append((k - 167, k - 166, k, k - 1))
        mat = kit.principled("Ridge in violet haze", tint, 0.94, emit=tint,
                             emit_strength=0.43 + 0.075 * layer)
        kit.mesh_obj("Folded distant range", verts, faces, mat, smooth=True)

    # The summit's scree catches low light along the same fractures as the cliff.
    for i in range(92 if medium else 142):
        x = rng.uniform(-13, 13)
        y = rng.uniform(-15, 6)
        z = mountain_surface(x, y)
        size = rng.uniform(0.15, 0.9)
        points = []
        for row in range(3):
            for k in range(7):
                angle = k * math.tau / 7 + row * 0.39
                radius = size * (1.0, 0.8, 0.43)[row] * rng.uniform(0.73, 1.3)
                points.append((math.cos(angle) * radius, math.sin(angle) * radius,
                               (-0.34, 0.09, 0.55)[row] * size * rng.uniform(0.74, 1.31)))
        sides = [(k + 7*j, (k+1) % 7 + 7*j, (k+1) % 7 + 7*(j+1), k + 7*(j+1))
                 for j in range(2) for k in range(7)]
        rock = kit.mesh_obj("Weathered summit scree", points, sides + [tuple(range(14, 21))], stone)
        rock.location = (x, y, z - 0.08)
        rock.rotation_euler.z = rng.random() * math.tau


def summit_tree(rng, medium, meshes):
    wood = kit.principled("Storm-dark bark", "#4C3440", 0.76, noise=0.61,
                         noise_scale=3.8, bump=0.48, bump_scale=12)
    base = Vector((0.0, 0.2, mountain_surface(0, 0.2) - 0.36))
    trunk = [base, base + Vector((-0.24, 0.19, 1.04)), base + Vector((0.15, 0.24, 2.34)),
             base + Vector((0.42, 0.28, 3.51)), base + Vector((0.13, 0.36, 4.62))]
    twig(trunk, 0.43, wood)
    gold = kit.principled("Pollen", "#EBC076", 0.61)
    rose = kit.principled("Calyx", "#803349")
    pollen = kit.uv_sphere("Anther prototype", 1, (0, 1, -40), gold, 8, 5).data
    heart = kit.uv_sphere("Calyx prototype", 1, (0, 1, -40), rose, 8, 5).data

    def fork(root, direction, length, radius, levels, warm):
        end = root + direction * length
        elbow = root.lerp(end, 0.51) + Vector((0, 0, -length * 0.12))
        twig([root, elbow, end], radius, wood)
        if levels:
            for j in range(3):
                start = elbow.lerp(end, 0.12 + j * 0.39)
                varied = direction + Vector((rng.uniform(-0.52, 0.52), rng.uniform(-0.6, 0.6),
                                             rng.uniform(0.06, 0.58)))
                fork(start, varied.normalized(), length * rng.uniform(0.42, 0.65),
                     radius * (0.35 + j * 0.022), levels - 1, warm)
        elif warm:
            for j in range(rng.randint(3, 6)):
                loc = elbow.lerp(end, rng.uniform(0.07, 1)) + Vector(
                    (rng.gauss(0, 0.077), rng.gauss(0, 0.097), rng.gauss(0, 0.079)))
                blossom(loc, rng.uniform(0.067, 0.13), rng.uniform(0.73, 1), rng, meshes, pollen, heart)

    for j in range(13):
        root = trunk[1 + j // 5].lerp(trunk[2 + j // 5], (j % 5) * 0.19)
        angle = j * 2.4 + 0.8
        direction = Vector((math.cos(angle), math.sin(angle) * 0.72, 0.43 + 0.053 * j)).normalized()
        warm = (medium and direction.x > -0.43 and j > 2) or (not medium and j == 7)
        fork(root, direction, rng.uniform(1.48, 2.51) - 0.046 * j,
             0.15 - j * 0.0073, 2, warm)

    for j in range(7):
        a = j * math.tau / 7
        end = base + Vector((math.cos(a) * 1.5, math.sin(a) * 1.45, 0))
        end.z = mountain_surface(end.x, end.y) - 0.19
        twig([base + Vector((0, 0, 0.82)), base.lerp(end, 0.48) + Vector((0, 0, 0.37)), end], 0.17, wood)
    return base


def ray_bundle(rng, base, medium):
    # The column opens into thinner rays higher up and gathers at the first branch.
    loc = base + Vector((0.7, 0.24, 3.8))
    material = kit.emission("Gold caught in falling light", "#FFCB91", 3.8)
    mote = kit.uv_sphere("Ray mote prototype", 1, (0, 1, -40), material, 8, 5).data
    for i in range(102 if medium else 32):
        z = rng.uniform(-0.35, 10.1)
        width = (0.21 + z * 0.048) if medium else 0.13 + z * 0.015
        position = loc + Vector((z * 0.24 + rng.gauss(0, width), rng.gauss(0.18, width * 0.83), z))
        obj = instance(mote, "Falling light", position, rng.uniform(0.018, 0.046))
        obj.scale.z *= rng.uniform(1.15, 4.6)
        obj.rotation_euler.y = 0.24
    if medium:
        # Soft radial falloff keeps the shaft brightest at the first open branches.
        shaft = kit.box("Warmth descending through the mist", (2.2, 2.2, 15),
                        loc + Vector((1.65, 0.15, 6.3)), rot=(0, 0.24, 0))
        mist = bpy.data.materials.new("Sunlit shaft with soft edges")
        mist.use_nodes = True
        shaft.data.materials.append(mist)
        nodes, links = mist.node_tree.nodes, mist.node_tree.links
        nodes.remove(nodes.get("Principled BSDF"))
        out = nodes.get("Material Output")
        position = nodes.new("ShaderNodeTexCoord")
        scale = nodes.new("ShaderNodeVectorMath")
        scale.operation = "MULTIPLY"
        links.new(position.outputs["Generated"], scale.inputs[0])
        scale.inputs[1].default_value = (1, 1, 0)
        dist = nodes.new("ShaderNodeVectorMath")
        dist.operation = "DISTANCE"
        links.new(scale.outputs["Vector"], dist.inputs[0])
        dist.inputs[1].default_value = (0.5, 0.5, 0)
        fade = nodes.new("ShaderNodeMapRange")
        fade.interpolation_type = "SMOOTHERSTEP"
        fade.inputs["From Max"].default_value = 0.48
        fade.inputs["To Min"].default_value = 0.22
        fade.inputs["To Max"].default_value = 0
        links.new(dist.outputs["Value"], fade.inputs[0])
        volume = nodes.new("ShaderNodeVolumePrincipled")
        volume.inputs["Density"].default_value = 0
        volume.inputs["Emission Color"].default_value = kit.hex_rgb("#FFD5A3")
        links.new(fade.outputs[0], volume.inputs["Emission Strength"])
        links.new(volume.outputs[0], out.inputs["Volume"])
    for offset, energy, angle in ((0, 8800, 16), (0.56, 5300, 11), (-0.47, 4200, 10)):
        source = loc + Vector((2.6 + offset, 0.46, 10))
        spot = bpy.data.lights.new("Light through the high mist", "SPOT")
        spot.energy = energy * (1 if medium else 0.40)
        spot.color = kit.hex_rgb("#FFD3A4")[:3]
        spot.spot_size = math.radians(angle)
        spot.spot_blend = 0.90
        spot.shadow_soft_size = 0.40
        obj = kit.link(bpy.data.objects.new(spot.name, spot))
        obj.location = source
        obj.rotation_euler = (loc + Vector((offset * 0.4, -0.12, -0.7)) - source).to_track_quat("-Z", "Y").to_euler()


def landscape(scene, rng, number, meshes):
    medium = number == 2
    skyline(scene, medium)
    terrain(scene, rng, medium)
    base = summit_tree(rng, medium, meshes)
    if medium:
        cam = kit.camera((9.5, -15.8, 5.5), (-0.44, 0.26, 3.82), lens=42, fstop=4.0)
    else:
        cam = kit.camera((-17, -40, 9.3), (-4.4, 0.5, 3.6), lens=39, fstop=6.3)
    kit.sun((0.65, -0.93, -0.28), "#FFC19A", 2.75 if medium else 2.55, 8)
    kit.sun((-0.46, 0.43, -0.71), "#A2AAFD", 0.38, 21, "Violet sky fill")
    kit.area((-3.6, -6, 8), (0, 0, 3), "#C0B8F2", 610 if medium else 310, 8, "Cool air at the summit")
    kit.mist_volume("High mountain air", (98, 108, 53), (0, 8, 9), 0.0045 if medium else 0.004,
                    (0.78, 0.75, 0.85, 1))
    ray_bundle(rng, base, medium)
    if not medium:
        kit.uv_sphere("Sun touching the far ridge", 0.95, (4, 145, 16),
                      kit.emission("Apricot sunset disc", "#FFD7A6", 7), 36, 18)
    return cam


def word_material(number):
    name = ("Violet rim on sunset mist", "Warm light in falling mist", "Pollen and cream light")[number - 1]
    color = ("#FFF1DB", "#FFF3DD", "#FFF2CC")[number - 1]
    mat = kit.emission(name, color, 2.3)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    emission = next(node for node in nodes if node.type == "EMISSION")
    coord = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = (26, 39, 82)[number - 1]
    noise.inputs["Detail"].default_value = 2.3
    links.new(coord.outputs["Generated"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.16
    ramp.color_ramp.elements[1].position = 0.72
    accent = ("#C0A6F3", "#A5B9EF", "#DFA067")[number - 1]
    ramp.color_ramp.elements[0].color = kit.hex_rgb(accent)
    ramp.color_ramp.elements[1].color = kit.hex_rgb(color)
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(ramp.outputs[0], emission.inputs["Color"])
    return mat


def words(scene, cam, rng, number):
    label = ("Encouragement", "Compliment", "Gratitude")[number - 1]
    entry = next(item for item in EXPRESSIONS if item["label"] == label)
    text = (entry["label"].upper(), entry["lines"][1].rstrip("”"),
            entry["lines"][0].split(".")[0].lstrip("“") + ".")[number - 1]
    font = ("jost-latin-400-normal.ttf", "cormorant-garamond-latin-600-italic.ttf",
            "cormorant-garamond-latin-500-normal.ttf")[number - 1]
    depth = cam.data.dof.focus_distance
    width = depth * cam.data.sensor_width / cam.data.lens
    height = width * 9 / 16
    screen_x, screen_y = ((-0.17, 0.26), (-0.22, 0.20), (0.22, 0.15))[number - 1]
    size = width * (0.038, 0.058, 0.079)[number - 1]
    bpy.context.view_layer.update()
    place = cam.matrix_world @ Vector((screen_x * width, screen_y * height, -depth))
    material = word_material(number)
    title = kit.lit_text(text, place, size, material, font=font, extrude=0.019 * size,
                         bevel=0, spacing=(1.31, 1.01, 1.03)[number - 1], name=label)
    title.data.resolution_u = 18
    title.rotation_euler = cam.rotation_euler
    title.rotation_euler.rotate_axis("Z", (0.016, 0.095, -0.053)[number - 1])
    bpy.context.view_layer.update()

    # The word bends and carries the same falling light or pollen as the scene.
    edge = kit.emission("Quiet edge of the word", entry.get("glow", entry["color"]), 2.0)
    dot = kit.uv_sphere("Word mote prototype", 1, (0, 0, -80), edge, 8, 5).data
    if number == 3:
        glyph = title.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = glyph.to_mesh()
        pollen_material = kit.emission("Cream pollen marking the letters", "#FFDF9D", 3.6)
        pollen = kit.uv_sphere("Letter pollen prototype", 1, (0, 0, -80),
                               pollen_material, 8, 5).data
        vertices = [v.co.copy() for v in mesh.vertices if v.co.z > 0]
        for point in rng.sample(vertices, min(215, len(vertices))):
            point += Vector((rng.gauss(0, size * 0.018), rng.gauss(0, size * 0.018),
                             rng.uniform(0, size * 0.083)))
            instance(pollen, "Pollen settling into a letter", title.matrix_world @ point,
                     width * rng.uniform(0.00022, 0.00072))
        glyph.to_mesh_clear()

    count = (50, 74, 107)[number - 1]
    for i in range(count):
        t = rng.uniform(-1, 1)
        if number == 1:
            u, v = t * 0.229, -0.044 + t * 0.042 + t * t * 0.026
        elif number == 2:
            u, v = t * 0.216, -0.054 + t * 0.110 + 0.037 * t * t
        else:
            u, v = t * 0.202, -0.066 - 0.055 * t + 0.10 * t * t
        v += rng.gauss(0, (0.008, 0.012, 0.017)[number - 1])
        p = cam.matrix_world @ Vector(((screen_x + u) * width, (screen_y + v) * height,
                                       -depth + rng.uniform(-0.012, 0.012) * depth))
        if abs(u) < 0.14 and abs(v) < 0.048:
            continue
        mote = instance(dot, "Light carrying the word", p, width * rng.uniform(0.00040, 0.0014))
        if number == 2:
            mote.scale.z *= rng.uniform(1, 2.9)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--still", type=int, choices=(1, 2, 3), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--samples", type=int, default=64)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    number = args.still
    rng = random.Random(623 + number)
    scene = kit.reset()
    kit.render_setup(scene, round(1920 * args.scale), round(1080 * args.scale), args.samples)
    scene.cycles.adaptive_threshold = 0.048
    meshes = petals()
    if number < 3:
        cam = landscape(scene, rng, number, meshes)
    else:
        cam = kit.camera((0, -2.32, 0.14), (0, 0.04, 0.03), lens=50, fstop=2.4, focus=2.39)
        bpy.context.view_layer.update()
        close_atmosphere(scene, rng, meshes)
        close_branch(rng, -1, meshes)
    words(scene, cam, rng, number)
    scene.render.filepath = str(args.out.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
