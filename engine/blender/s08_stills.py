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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import kit
from p3d.words import EXPRESSIONS


CREAM = "#FFF4E4"
# Each view is close to a different limb of the same summit tree.
VIEWS = (
    ("Encouragement", -1, 48, 2.2, "#C77E69", 15, 9),
    ("Compliment", 1, 43, 2.5, "#A45F77", 23, 15),
    ("Gratitude", -1, 50, 2.4, "#835D8B", 30, 19),
)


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


def crown(rng, side, number, count, meshes):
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

    # The first limb climbs, the second hangs from above, and the third
    # reaches across the lower frame. Their tips leave a pocket for the words.
    profiles = (
        [(0.98, -0.15, -0.60), (0.62, 0.10, -0.33), (0.42, 0.02, -0.20),
         (0.36, 0.30, 0.04), (0.16, 0.23, 0.25)],
        [(1.08, -0.03, 0.49), (0.77, 0.18, 0.26), (0.55, 0.02, 0.12),
         (0.36, 0.18, -0.09), (0.14, 0.32, -0.21)],
        [(1.02, -0.10, -0.46), (0.67, 0.12, -0.29), (0.45, 0.01, -0.24),
         (0.24, 0.24, -0.30), (-0.13, 0.3, -0.39)],
    )
    limb = [p(*v) for v in profiles[number - 1]]
    twig(limb, 0.053 if number == 1 else 0.059, bark)
    tips = []
    for i in range(10):
        a, b = limb[i // 3], limb[i // 3 + 1]
        root = a.lerp(b, 0.25 + (i % 3) * 0.27)
        end = root + p(rng.uniform(-0.21, 0.03), rng.uniform(-0.21, 0.27),
                       rng.uniform(0.12, 0.31) * (-1 if number == 2 and i % 3 == 1 else 1))
        mid = root.lerp(end, 0.55) + p(0.016, -0.02, -0.043)
        twig([root, mid, end], rng.uniform(0.009, 0.018), bark)
        tips.append((mid, end))

    for i in range(count):
        mid, end = tips[i % len(tips)]
        center = mid.lerp(end, rng.uniform(0.18, 1.04))
        center += p(rng.uniform(-0.07, 0.07), rng.uniform(-0.082, 0.04), rng.uniform(-0.052, 0.061))
        twig([mid, mid.lerp(center, 0.53) + p(0, 0, -0.018), center], 0.0045, bark)
        opening = rng.uniform(0.82, 1.0) if i < (5, 19, 28)[number - 1] else rng.uniform(0.28, 0.48)
        blossom(center, rng.uniform(0.039, 0.087), opening, rng, meshes, pollen, heart)

    # Individual foreground flowers hold the focus while the crown falls away.
    clear = kit.principled("Clear dew", "#FFE4D5", 0.11, transmission=0.67,
                           emit="#FFD2A9", emit_strength=0.12)
    dew = kit.uv_sphere("Dew prototype", 1, (0, 20, -12), clear, 16, 10).data
    heroes = (
        [(0.40, -0.005, -0.15, 0.178, 0.96), (0.51, 0.055, 0.18, 0.126, 0.52)],
        [(0.40, 0.025, 0.05, 0.181, 0.97), (0.55, -0.012, -0.22, 0.133, 0.94)],
        [(0.39, 0.005, -0.12, 0.193, 0.98), (0.56, 0.085, 0.11, 0.147, 0.98)],
    )
    for i, (x, y, z, size, opening) in enumerate(heroes[number - 1]):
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
    tip = p(-0.48, 0.81, -0.48 if number != 2 else -0.42)
    twig([base, middle, tip], 0.027, bark)
    for i in range(6):
        root = middle.lerp(tip, i / 6)
        center = root + p(rng.uniform(-0.09, 0.14), rng.uniform(-0.045, 0.14), rng.uniform(0.025, 0.15))
        twig([root, root.lerp(center, 0.5) + p(0, 0, -0.023), center], 0.006, bark)
        blossom(center, rng.uniform(0.038, 0.068), rng.uniform(0.68, 1), rng, meshes, pollen, heart)
        leaf = instance(green, "Young leaf", root, rng.uniform(0.09, 0.17))
        leaf.rotation_euler = (0.55 + i * 0.22, 0.2, i * 1.7)

    # Out of focus limbs catch warm light deeper inside the crown.
    for i in range(13):
        z = rng.uniform(-0.67, 0.64)
        root = p(rng.uniform(1.3, 1.85), rng.uniform(0.65, 1.8), z)
        end = root + p(rng.uniform(-1.06, -0.46), rng.uniform(-0.35, 0.48), rng.uniform(-0.15, 0.43))
        twig([root + p(0.9, 0.12, -0.25), root, root.lerp(end, 0.5) + p(0, -0.13, -0.05), end], 0.017, bark)
        for t in (0.48, 0.76, 1):
            blossom(root.lerp(end, t), rng.uniform(0.05, 0.11), 0.9,
                    rng, meshes, pollen, heart)


def mountains(rng, number):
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
                             emit_strength=0.37 if number < 3 else 0.24)
        kit.mesh_obj("Layered summit ridge", verts, faces, mat)


def atmosphere(scene, rng, number, side, horizon, meshes, drift_count):
    sky = kit.night_sky(scene, top="#181633", mid="#704766", horizon=horizon,
                        strength=0.46, stars=0.52 if number == 3 else 0)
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
    mountains(rng, number)

    warm = "#FFCC97"
    sun = (side * 2.1, 15, -0.6 if number == 1 else -0.84)
    if number < 3:
        kit.uv_sphere("Low sunset", 0.22 if number == 1 else 0.13, sun,
                      kit.emission("Sun disc", "#FFD6A5", 13), 32, 16)
    kit.sun((0.12 * -side, -1, -0.33), warm, (2.25, 1.9, 0.92)[number - 1], 11)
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

    for i in range(135):
        y = rng.uniform(-0.38, 4.0)
        if i < 102:
            z = rng.uniform(-0.48, 0.99)
            x = side * (0.47 + 0.32 * (z + 0.25) + rng.gauss(0, 0.14))
        else:
            x, z = rng.uniform(-1.9, 1.9), rng.uniform(-0.65, 0.89)
        if in_word_pocket(scene, (x, y, z), side):
            continue
        size = rng.uniform(0.0012, 0.0042) * (1 + 0.28 * y)
        spark = instance(dot, "Light in the air", (x, y, z), size)
        if i < 29:
            spark.scale.z *= rng.uniform(2, 4)
            spark.rotation_euler.y = side * 0.29

    for i in range(drift_count * 2):
        loc = (rng.uniform(-0.98, 1.0), rng.uniform(-0.40, 1.1), rng.uniform(-0.58, 0.61))
        if in_word_pocket(scene, loc, side):
            continue
        petal = instance(rng.choice(meshes), "Drifting petal", loc, rng.uniform(0.018, 0.077))
        petal.rotation_euler = (rng.uniform(0.3, 2.8), rng.uniform(-1, 1), rng.uniform(0, math.tau))


def in_word_pocket(scene, loc, side):
    xy = world_to_camera_view(scene, scene.camera, Vector(loc))
    center = 0.5 - 0.21 * side
    return abs(xy.x - center) < 0.23 and 0.39 < xy.y < 0.75


def lettering(cam, label, side):
    words = next(entry for entry in EXPRESSIONS if entry["label"] == label)
    accent = words.get("glow", words["color"])
    color = tuple(0.85 * c + 0.15 * a for c, a in zip(kit.hex_rgb(CREAM), kit.hex_rgb(accent)))
    # Keep the warm cream lettering with a subtle campaign tint.
    face = kit.glow_glass("Cream letters", color, 3.6, 1.45)
    quote = kit.glow_glass("Cream quote", CREAM, 2.4, 1.4)
    lens = cam.data.lens
    width = cam.data.dof.focus_distance * cam.data.sensor_width / lens
    height = width * 9 / 16
    x = -side * 0.21 * width
    depth = cam.data.dof.focus_distance
    for i, text in enumerate([label, *words["lines"]]):
        size = width * ({"Encouragement": 0.054, "Compliment": 0.066, "Gratitude": 0.073}[label]
                        if i == 0 else 0.028)
        loc = cam.matrix_world @ Vector((x, height * (0.174, 0.04, -0.027)[i], -depth))
        obj = kit.lit_text(text, loc, size, face if i == 0 else quote,
                           font="jost-latin-700-normal.ttf" if i == 0 else "cormorant-garamond-latin-600-italic.ttf",
                           extrude=size * 0.025, bevel=0.0, name=label if i == 0 else "Campaign quote")
        obj.data.resolution_u = 18
        obj.rotation_euler = cam.rotation_euler
    kit.point((x, 0.04, height * 0.07), accent, 0.24, 0.13, "Letter glow in the air")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--still", type=int, choices=(1, 2, 3), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--samples", type=int, default=72)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    label, side, lens, aperture, horizon, count, drift_count = VIEWS[args.still - 1]
    rng = random.Random(802 + args.still)
    scene = kit.reset()
    kit.render_setup(scene, round(1920 * args.scale), round(1080 * args.scale), args.samples)
    cam = kit.camera((0, -2.32, 0.14), (0, 0.04, 0.03), lens=lens, fstop=aperture,
                     focus=2.39)
    bpy.context.view_layer.update()
    meshes = petals()
    atmosphere(scene, rng, args.still, side, horizon, meshes, drift_count)
    crown(rng, side, args.still, count, meshes)
    lettering(cam, label, side)
    scene.cycles.adaptive_threshold = 0.036
    scene.render.filepath = str(args.out.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
