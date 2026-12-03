"""Song 6 design stills at 21.46, 49, and 64 seconds.

Use the repository bootstrap to prepare the fonts and Blender. From the repo root:
    "$(python scripts/install-blender.py --check)" -b -P engine/blender/s06_stills.py -- --still 1 --out work/still-1.png
Then apply engine/blender/post.py to the PNG.
"""

import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit  # noqa: E402

TAU = math.tau


class PlantMesh:
    """Accumulate a plant in one mesh so the field can share its geometry."""

    def __init__(self, materials):
        self.materials = materials
        self.vertices = []
        self.faces = []
        self.indices = []

    def grid(self, rows, material, closed=False):
        offset = len(self.vertices)
        width = len(rows[0])
        for row in rows:
            self.vertices.extend(row)
        for r in range(len(rows) - 1):
            for c in range(width if closed else width - 1):
                a = offset + r * width + c
                b = offset + r * width + (c + 1) % width
                self.faces.append((a, b, b + width, a + width))
                self.indices.append(material)

    def tube(self, points, radii, material, sides=8):
        rows = []
        for i, point in enumerate(points):
            axis = (points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]).normalized()
            u = axis.cross(Vector((0, 1, 0))).normalized()
            v = axis.cross(u)
            rows.append([point + radii[i] * (u * math.cos(TAU * j / sides) + v * math.sin(TAU * j / sides))
                         for j in range(sides)])
        self.grid(rows, material, closed=True)

    def kernel(self, base, axis, length, width, material):
        # A tapered grain with a shallow crease on its outer face.
        u = axis.cross(Vector((0, 1, 0))).normalized()
        v = axis.cross(u)
        rows = []
        for i in range(11):
            t = i / 10
            radius = max(0.004, math.sin(math.pi * t)) ** 0.63 * (1.12 - 0.38 * t)
            row = []
            for j in range(14):
                angle = TAU * j / 14
                crease = 0.68 if j == 0 else 1.0
                row.append(base + axis * length * t + width * radius * (
                    u * (crease * math.cos(angle)) + v * (0.8 * math.sin(angle))))
            rows.append(row)
        self.grid(rows, material, closed=True)

    def leaf(self, base, angle, length, width, lift, material):
        out = Vector((math.cos(angle), math.sin(angle), 0))
        across = Vector((-out.y, out.x, 0))
        rows = []
        for i in range(13):
            t = i / 12
            center = base + out * length * t ** 1.25
            center.z += length * (lift * t - 0.72 * t ** 2.3)
            radius = width * max(0.015, math.sin(math.pi * t ** 0.65)) ** 0.9
            row = []
            for u in (-1, -0.52, 0, 0.52, 1):
                co = center + across * (radius * u)
                co.z += radius * (0.45 * abs(u) + 0.34 * u * math.sin(5 * t))
                row.append(co)
            rows.append(row)
        self.grid(rows, material)

    def finish(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        for material in self.materials:
            mesh.materials.append(material)
        mesh.polygons.foreach_set("material_index", self.indices)
        mesh.polygons.foreach_set("use_smooth", [True] * len(self.faces))
        mesh.update()
        return mesh


def instance(mesh, position, scale=1, turn=0):
    ob = kit.link(bpy.data.objects.new(mesh.name, mesh))
    ob.location = position
    ob.scale = (scale,) * 3
    ob.rotation_euler.z = turn
    return ob


def plant_material(name, color, light_through, roughness=0.5):
    mat = kit.principled(name, color, roughness, noise=0.26, noise_scale=120,
                        bump=0.10, bump_scale=460)
    nodes = mat.node_tree
    for node in nodes.nodes:
        if node.type == "TEX_NOISE":
            node.inputs["Detail"].default_value = 2.0
    surface = next(node for node in nodes.nodes if node.type == "OUTPUT_MATERIAL")
    scatter = nodes.nodes.new("ShaderNodeBsdfTranslucent")
    scatter.inputs["Color"].default_value = kit.hex_rgb(color)
    mix = nodes.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = light_through
    nodes.links.new(surface.inputs["Surface"].links[0].from_socket, mix.inputs[1])
    nodes.links.new(scatter.outputs[0], mix.inputs[2])
    nodes.links.new(mix.outputs[0], surface.inputs["Surface"])
    return mat


def wheat(materials, rng, bend, height=0.38, shedding=False):
    plant = PlantMesh(materials)

    def spine(t):
        return Vector((bend * t ** 2.4, 0.036 * t ** 2, height * t - 0.22 * abs(bend) * t ** 3))

    plant.tube([spine(i / 18) for i in range(19)],
               [0.0025 - 0.0013 * i / 18 for i in range(19)], 0)
    for i, t in enumerate((0.27, 0.51, 0.76)):
        plant.leaf(spine(t), i * 2.7 + rng.uniform(-0.5, 0.5), 0.10 + t * 0.04,
                   0.008 - t * 0.003, 1.08, i % 2)

    end = spine(1)
    axis = (end - spine(0.96)).normalized()
    right = axis.cross(Vector((0, 1, 0))).normalized()
    forward = axis.cross(right)
    plant.tube([end + axis * i * 0.012 for i in range(9)],
               [0.0019 - 0.0016 * i / 8 for i in range(9)], 1)
    for i in range(10):
        t = i / 9
        for j in range(3):
            if shedding and (i, j) in {(1, 1), (2, 1), (3, 2), (4, 2)}:
                continue
            angle = j * TAU / 3 + (i % 2) * 0.63
            radial = right * math.cos(angle) + forward * math.sin(angle)
            origin = end + axis * (0.003 + 0.0088 * i) + radial * (0.0025 + 0.0024 * math.sin(math.pi * t))
            direction = (axis + radial * (0.55 - 0.29 * t)).normalized()
            length = (0.015 + 0.008 * math.sin(math.pi * t)) * rng.uniform(0.87, 1.09)
            plant.kernel(origin, direction, length, 0.0058 * (1 - 0.44 * t), rng.choice((1, 2, 2, 3)))
            tip = origin + direction * length * 0.88
            ray = axis + radial * (0.29 + 0.27 * (1 - t))
            awn = rng.uniform(0.046, 0.081)
            plant.tube([tip, tip + ray * awn * 0.46,
                        tip + (ray + radial * 0.18) * awn], [0.00044, 0.00023, 0.000027], 3, sides=5)
    return plant.finish("Bearded wheat")


def flower(materials, rng, opening, lean):
    plant = PlantMesh(materials)
    height = 0.38

    def stalk(t):
        return Vector((0.048 * t * t, -0.035 * t ** 2, height * t))

    plant.tube([stalk(i / 12) for i in range(13)], [0.0027 - i * 0.0001 for i in range(13)], 0)
    for k, t in enumerate((0.26, 0.45, 0.64, 0.76)):
        plant.leaf(stalk(t), k * 2.8, 0.08 - t * 0.04, 0.006 - t * 0.003, 1.25, k % 2)
    base = stalk(1)
    axis = Vector((lean * 0.3, -lean, 1)).normalized()
    u = Vector((1, 0, 0))
    u = (u - u.dot(axis) * axis).normalized()
    v = axis.cross(u)
    plant.tube([base + axis * z for z in (0, 0.008, 0.016, 0.026)],
               [0.0030, 0.0067, 0.010, 0.0085], 1)
    for j in range(5):
        angle = j * TAU / 5
        plant.leaf(base + axis * 0.006, angle, 0.013, 0.003, 1.7, 1)
    # Staggered whorls, each with its own cup, rippled folds and finely toothed rim.
    for ring, count in enumerate((13, 12, 10, 8, 6)):
        for j in range(count):
            angle = TAU * j / count + ring * 1.49 + rng.uniform(-0.10, 0.10)
            out = u * math.cos(angle) + v * math.sin(angle)
            across = -u * math.sin(angle) + v * math.cos(angle)
            radius = (0.065 - ring * 0.010) * opening * rng.uniform(0.88, 1.12)
            width = (0.021 - ring * 0.002) * max(opening, 0.49)
            rise = (0.019 + ring * 0.0035 + (1 - opening) * 0.016) * rng.uniform(0.78, 1.24)
            phase = rng.uniform(0, TAU)
            rows = []
            for r in range(13):
                t = r / 12
                row = []
                for c in range(31):
                    s = c / 15 - 1
                    fan = 0.12 + 0.88 * math.sin(t * 1.75) ** 1.35
                    teeth = t ** 6 * (0.0016 * math.sin(c * 2.39 + phase) + 0.0028 * math.sin(14 * s + phase))
                    fold = (t ** 1.9 * (0.0036 * math.sin(12 * s + phase + 3 * t)
                                        + 0.0017 * math.sin(25 * s + phase))
                            + 0.006 * s * s * t)
                    row.append(base + axis * (0.014 + rise * math.sin(t * 1.86) + fold)
                               + out * (0.004 + radius * t + teeth - 0.005 * s * s * t)
                               + across * (width * s * fan))
                rows.append(row)
            plant.grid(rows, rng.choices((2, 3, 4), (4, 5, 2))[0])
    return plant.finish("Ruffled carnation")


def dawn(scene, camera, side, altitude_angle):
    """One low sun with an amber aureole and violet skylight."""
    sun = Vector((side, 1, altitude_angle)).normalized()
    world = bpy.data.worlds.new("Violet skylight")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = kit.hex_rgb("#8683B7")
    background.inputs["Strength"].default_value = 0.19

    # The camera sees a distant dawn sky. Its bright horizon stays separate from
    # the low skylight that supplies the field's ambient illumination.
    material = kit.emission("Dawn sky gradient", "#D98261", 0.85)
    nodes = material.node_tree
    coord = nodes.nodes.new("ShaderNodeTexCoord")
    direction = nodes.nodes.new("ShaderNodeVectorMath")
    direction.operation = "NORMALIZE"
    nodes.links.new(coord.outputs["Object"], direction.inputs[0])
    split = nodes.nodes.new("ShaderNodeSeparateXYZ")
    nodes.links.new(direction.outputs["Vector"], split.inputs[0])
    altitude = nodes.nodes.new("ShaderNodeMapRange")
    altitude.inputs["From Min"].default_value = 0.005
    altitude.inputs["From Max"].default_value = 0.19
    nodes.links.new(split.outputs["Z"], altitude.inputs["Value"])
    gradient = nodes.nodes.new("ShaderNodeValToRGB")
    gradient.color_ramp.elements[0].color = kit.hex_rgb("#F2A37D")
    gradient.color_ramp.elements[1].color = kit.hex_rgb("#22203E")
    gradient.color_ramp.elements.new(0.42).color = kit.hex_rgb("#815173")
    gradient.color_ramp.interpolation = "EASE"
    nodes.links.new(altitude.outputs[0], gradient.inputs[0])
    dot = nodes.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = sun
    nodes.links.new(direction.outputs["Vector"], dot.inputs[0])
    halo = nodes.nodes.new("ShaderNodeMapRange")
    halo.interpolation_type = "SMOOTHERSTEP"
    halo.inputs["From Min"].default_value = 0.975
    halo.inputs["From Max"].default_value = 1
    nodes.links.new(dot.outputs["Value"], halo.inputs["Value"])
    sky = nodes.nodes.new("ShaderNodeMixRGB")
    sky.inputs[2].default_value = kit.hex_rgb("#F9BA80")
    nodes.links.new(halo.outputs[0], sky.inputs[0])
    nodes.links.new(gradient.outputs[0], sky.inputs[1])
    nodes.links.new(sky.outputs[0], nodes.nodes["Emission"].inputs["Color"])
    dome = kit.uv_sphere("Distant dawn", 170, camera.location, material, 64, 32)
    dome.visible_diffuse = dome.visible_glossy = dome.visible_shadow = dome.visible_volume_scatter = False
    disk = kit.uv_sphere("Low sun", 0.33, camera.location + sun * 22,
                         kit.emission("Sun through morning haze", "#FFE0AA", 14), 48, 24)
    disk.visible_diffuse = False
    disk.visible_shadow = False
    kit.sun(-sun, "#FFE0AE", 3.0, angle=3.5, name="Low morning key")
    kit.area((-0.55, -0.56, 0.84), (0, 0, 0.42), "#CAC5FF", 7, 0.95, "Cool sky fill")
    kit.area((0.44 if side > 0 else -0.44, -0.20, 0.63), (0, 0.02, 0.39),
             "#FFDAA6", 17, 0.34, "Sunlight bounced into the canopy")
    mist = kit.mist_volume("Morning haze", (6, 5.0, 2.0), (0, 2.75, 0.9),
                           0.023, (0.92, 0.78, 0.85, 1))
    mist.visible_diffuse = mist.visible_glossy = False


def ridges():
    """Rolling farmland layers, with distant contours softened by aerial perspective."""
    for depth, color, phase in ((31, "#44324D", 0.3), (51, "#684858", 1.6), (86, "#986275", 2.1)):
        width = depth * 1.45
        vertices = []
        for row in range(13):
            v = row / 12
            for col in range(91):
                u = col / 90 * 2 - 1
                profile = (0.038 + 0.015 * math.sin(8 * u + phase)
                           + 0.011 * math.cos(14 * u - phase) + 0.006 * math.sin(27 * u + phase))
                vertices.append((u * width, depth + v * 6,
                                 depth * profile * math.sin(math.pi * v) - 0.1))
        faces = [(a, a + 1, a + 92, a + 91) for row in range(12)
                 for a in range(row * 91, row * 91 + 90)]
        hill = kit.mesh_obj("Rolling field in haze", vertices, faces,
                            kit.emission("Aerial perspective", color, 0.65), smooth=True)
        hill.visible_diffuse = hill.visible_shadow = False



def field(rng, wheat_mats, camera, number):
    soil = kit.principled("Earth beneath the canopy", "#2C201F", 0.98, noise=0.55,
                         noise_scale=28, bump=0.35, bump_scale=180)
    kit.box("Field floor", (80, 80, 0.1), (0, 10, -0.05), soil)
    stock = [wheat(wheat_mats, rng, rng.uniform(-0.12, 0.14), rng.uniform(0.31, 0.44))
             for _ in range(12)]
    for i in range(1420):
        y = rng.uniform(0.24, 7.5)
        x = rng.uniform(-0.62 - 0.54 * y, 0.62 + 0.54 * y)
        waves = 1 + 0.12 * math.sin(5.7 * y + 4 * x)
        scale = waves * rng.uniform(0.68, 1.10)
        if number == 2:
            # Lower the canopy behind the words to open a pocket of shadow.
            scale *= 0.82
        instance(rng.choice(stock), (x, y, 0), scale, rng.uniform(-0.8, 0.8))

    for i in range(42):
        side = rng.choice((-1, 1))
        y = rng.uniform(camera.location.y + 0.19, 0.20)
        x = side * rng.uniform(0.23, 0.83)
        scale = rng.uniform(0.63, 1.08)
        instance(rng.choice(stock), (x, y, 0), scale, rng.uniform(-0.9, 0.9))


def motes(rng, camera, quiet_text):
    dot = kit.uv_sphere("Airborne chaff", 0.0016, (0, 0, -1),
                        kit.emission("Lit chaff", "#FFDC9E", 3.6), 8, 5)
    for i in range(236):
        y = rng.uniform(-0.38, 3.5)
        x = rng.uniform(-0.42 - y * 0.24, 0.42 + y * 0.24)
        z = rng.uniform(0.28, 0.94)
        if quiet_text and abs(x + 0.045) < 0.22 + y * 0.24 and z > 0.49:
            continue
        radius = rng.uniform(0.38, 1.63) * (1 + y * 0.31)
        instance(dot.data, (x, y, z), radius)


def dew_on(heroes, camera, count, radius):
    """Clear beads on camera-facing petals and husks reflect the dawn."""
    rng = random.Random(906)
    water = kit.principled("Morning dew", "#FFFFFF", rough=0.075, transmission=1.0)
    water.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.333
    drop = kit.uv_sphere("Dew bead prototype", 1.0, (0, 0, -3), water, 14, 9)
    bpy.context.view_layer.update()
    for hero in heroes:
        matrix = hero.matrix_world
        surface_normal = matrix.to_3x3()
        candidates = []
        for face in hero.data.polygons:
            if face.material_index < 1 or face.area < 2e-7:
                continue
            point = matrix @ face.center
            normal = (surface_normal @ face.normal).normalized()
            ray = (camera.location - point).normalized()
            if point.z > hero.dimensions.z * 0.69 and abs(normal.dot(ray)) > 0.6:
                candidates.append((point, normal if normal.dot(ray) > 0 else -normal))
        rng.shuffle(candidates)
        used = []
        for point, normal in candidates:
            if any((point - older).length < radius * 6 for older in used):
                continue
            size = radius * rng.uniform(0.45, 1.22)
            ob = instance(drop.data, point + normal * size * 0.34)
            ob.scale = (size, size * 0.79, size * 0.87)
            used.append(point)
            if len(used) >= count:
                break


def concession(camera):
    # Keep both lines at the focus plane and in the pocket between the bowed ears.
    rotation = camera.rotation_euler.to_matrix()
    center = camera.location + rotation @ Vector((-0.035, 0.117, -0.78))
    words = (
        ("Concession", "jost-latin-700-normal.ttf", 0.064, 0.0, "#FFE6B9"),
        ("“Please, after you.”", "cormorant-garamond-latin-600-italic.ttf", 0.041, -0.049, "#FFF4E4"),
    )
    for body, font, size, offset, color in words:
        point = center + rotation @ Vector((0, offset, 0))
        mat = kit.glow_glass(body, color, 3.8, 1.25)
        text = kit.lit_text(body, point, size, mat, font=font, extrude=size * 0.055,
                     bevel=0, face=camera.rotation_euler, name=body)
        bpy.context.view_layer.update()
        projected = [world_to_camera_view(bpy.context.scene, camera, text.matrix_world @ Vector(corner))
                     for corner in text.bound_box]
        if any(not (0.06 < p.x < 0.94 and 0.06 < p.y < 0.94) for p in projected):
            raise ValueError(f"Text outside the safe frame: {body}")
    kit.point(center + Vector((0, 0.02, -0.1)), "#62B2FA", 1.0, 0.11, "Concession blue accent")


def build(scene, number):
    rng = random.Random(6010 + number)
    camera = {
        1: ((-0.025, -0.74, 0.43), (0, 0.035, 0.407), 50, 2.2),
        2: ((0, -0.76, 0.44), (0, 0.05, 0.435), 46, 2.8),
        3: ((0.025, -1.03, 0.57), (0, 0.14, 0.452), 49, 2.8),
    }[number]
    camera = kit.camera(camera[0], camera[1], lens=camera[2], fstop=camera[3],
                        focus=(0.76, 0.78, 1.11)[number - 1])
    dawn(scene, camera, (0.225, 0.29, -0.235)[number - 1], 0.065 if number == 3 else 0.09)
    wheat_mats = [plant_material(name, color, transmission) for name, color, transmission in (
        ("Olive stem", "#8D743A", 0.24),
        ("Amber husk", "#B98338", 0.32),
        ("Honey grain", "#DFAA56", 0.34),
        ("Sunlit awn", "#F2C674", 0.52),
    )]
    ridges()
    field(rng, wheat_mats, camera, number)
    motes(rng, camera, number == 2)

    if number == 1:
        ripe = instance(wheat(wheat_mats, rng, 0.17, 0.365, shedding=True), (-0.272, 0.002, 0), 1.14)
        instance(wheat(wheat_mats, rng, -0.092, 0.38), (0.226, 0.105, 0))
        instance(wheat(wheat_mats, rng, -0.034, 0.415), (-0.195, 0.052, 0), 0.98, 0.7)
        for i in range(6):
            seed = PlantMesh(wheat_mats)
            axis = Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.45, 0.45), 0.8)).normalized()
            seed.kernel(Vector((0, 0, 0)), axis, rng.uniform(0.015, 0.021), 0.0060, 2)
            x = -0.050 + 0.022 * i + rng.uniform(-0.009, 0.009)
            instance(seed.finish("Falling kernel"), (x, 0.022 - 0.013 * i, 0.413 - 0.026 * i))

        dew_on([ripe], camera, 8, 0.00125)
        return

    leaf_mats = [plant_material("Sage stem", "#4C763E", 0.24),
                 plant_material("Green sepals", "#70974E", 0.42)]
    petals = [
        ("Coral", ("#A82D43", "#DC4D62", "#F68783")),
        ("Rose", ("#992547", "#C4476D", "#F487A1")),
        ("Blush", ("#CF7170", "#F29885", "#FFBD9B")),
        ("Bud", ("#754C4B", "#A65655", "#C47367")),
    ]
    palettes = [leaf_mats + [plant_material(name + " petal " + str(i), color, 0.43, 0.52)
                            for i, color in enumerate(colors)] for name, colors in petals]
    if number == 2:
        instance(wheat(wheat_mats, rng, -0.16, 0.47), (-0.095, 0.065, 0))
        instance(wheat(wheat_mats, rng, 0.18, 0.44), (0.075, 0.098, 0))
        buds = []
        for x, y, scale, turn in ((-0.13, 0.08, 0.83, 1.5), (-0.015, 0.01, 1.03, 0.12),
                                   (0.06, 0.10, 0.84, -0.4), (0.125, 0.16, 1.01, -1.1)):
            buds.append(instance(flower(palettes[3], rng, 0.19, 0.10), (x, y, 0), scale, turn))
        dew_on(buds[1::2], camera, 5, 0.00135)
        concession(camera)
    else:
        foreground = []
        for x, y, scale, shade, opening, lean, turn in (
            (-0.23, 0.11, 1.20, 1, 0.91, 1.0, -0.58),
            (-0.092, 0.075, 1.42, 0, 1.0, 1.45, 0.09),
            (0.076, 0.107, 1.20, 2, 0.95, 1.1, 0.35),
            (0.22, 0.16, 1.29, 1, 0.88, 0.76, 0.8),
            (0.25, 0.03, 0.89, 0, 0.81, 1.4, 0.48),
            (-0.13, 0.02, 0.91, 2, 0.8, 0.97, -0.4),
        ):
            foreground.append(instance(flower(palettes[shade], rng, opening, lean), (x, y, 0), scale, turn))
        dew_on(foreground[:3], camera, 9, 0.00175)
        blooms = [flower(palettes[k % 3], rng, rng.uniform(0.75, 1), 0.75) for k in range(9)]
        for i in range(130):
            y = rng.uniform(0.33, 5.5)
            x = rng.uniform(-0.45 - 0.42 * y, 0.45 + 0.42 * y)
            crest = 0.10 * math.sin(7 * y - 4 * x)
            instance(rng.choice(blooms), (x, y, 0), rng.uniform(0.88, 1.35) + crest,
                     rng.uniform(-1.2, 1.2))
        kit.scatter_petals(10, (0, 0.29, 0.56), (0.5, 0.22, 0.16),
                           [palette[3] for palette in palettes[:3]], rng, size=(0.016, 0.031))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--still", type=int, choices=(1, 2, 3), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--samples", type=int, default=64)
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    options = parser.parse_args(arguments)
    scene = kit.reset()
    kit.render_setup(scene, int(1920 * options.scale), int(1080 * options.scale), options.samples)
    scene.cycles.adaptive_threshold = 0.08
    scene.cycles.adaptive_min_samples = 12
    build(scene, options.still)
    scene.render.filepath = str(options.out.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
