"""Song 6 design stills for the falling grain, first shoots and the field renewed.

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
from mathutils.bvhtree import BVHTree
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


def dawn(scene, camera, side, altitude_angle, key, air=True):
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
    kit.sun(-sun, "#FFE0AE", key, angle=2.0, name="Low morning key")
    if air:
        mist = kit.mist_volume("Morning haze", (6, 5, 2), (0, 2.75, 0.9),
                               0.014, (0.92, 0.78, 0.85, 1))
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



def dew_on(heroes, camera, count, radius):
    """Clear beads on camera-facing leaves and husks reflect the dawn."""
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


def stage_type(camera, body, font, x, y, depth, width, mat, spacing=1.0):
    """Size one piece of type against the camera's horizontal gate."""
    basis = camera.rotation_euler.to_matrix()
    position = camera.location + basis @ Vector((x, y, -depth))
    ob = kit.lit_text(body, position, 1.0, mat, font=font, extrude=0, bevel=0,
                      face=camera.rotation_euler, spacing=spacing)
    bpy.context.view_layer.update()
    local_width = max(p[0] for p in ob.bound_box) - min(p[0] for p in ob.bound_box)
    factor = width / local_width
    ob.scale = (factor,) * 3
    bpy.context.view_layer.update()
    for corner in ob.bound_box:
        p = world_to_camera_view(bpy.context.scene, camera, ob.matrix_world @ Vector(corner))
        if not (0.055 < p.x < 0.945 and 0.055 < p.y < 0.945):
            raise ValueError(f"Words outside the safe area: {body}")
    return ob


def sample_type(ob, step, rng):
    """Sample the filled outlines of the font before replacing it with crop geometry."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = ob.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    vertices = [v.co.copy() for v in mesh.vertices]
    tree = BVHTree.FromPolygons(vertices, [list(p.vertices) for p in mesh.polygons])
    evaluated.to_mesh_clear()
    corners = [Vector(point) for point in ob.bound_box]
    step /= ob.scale.x
    low_x, high_x = min(p.x for p in corners), max(p.x for p in corners)
    low_y, high_y = min(p.y for p in corners), max(p.y for p in corners)
    matrix = ob.matrix_world.copy()
    bpy.data.objects.remove(ob, do_unlink=True)
    for row in range(math.ceil((high_y - low_y) / step)):
        for col in range(math.ceil((high_x - low_x) / step)):
            x = low_x + step * (col + rng.uniform(0.16, 0.84))
            y = low_y + step * (row + rng.uniform(0.16, 0.84))
            point, *_ = tree.ray_cast(Vector((x, y, 1)), Vector((0, 0, -1)))
            if point is not None:
                yield matrix @ point


def seed_mesh(materials, length=0.021, width=0.006, index=0):
    grain = PlantMesh(materials)
    grain.kernel(Vector((0, 0, 0)), Vector((0.26, 0.12, 0.96)).normalized(), length, width, index)
    return grain.finish("Creased wheat kernel")


def chaff(camera, rng, center, spread, count, size):
    material = kit.emission("Sunlit husk fragments", "#FFE2AF", 2.3)
    material.cycles.emission_sampling = "NONE"
    mesh = seed_mesh([material], size, size * 0.16)
    for _ in range(count):
        point = Vector(center) + Vector(tuple(rng.uniform(-s, s) for s in spread))
        p = world_to_camera_view(bpy.context.scene, camera, point)
        if 0.12 < p.x < 0.53 and 0.60 < p.y < 0.88:
            continue
        ob = instance(mesh, point, rng.uniform(0.4, 1.3), rng.uniform(0, TAU))
        ob.rotation_euler.x = rng.uniform(-1.0, 1.0)


def nearby_field(rng, wheat_mats, y_start, height, count, patch_width):
    stock = [wheat(wheat_mats, rng, rng.uniform(-0.13, 0.13), rng.uniform(0.31, 0.45))
             for _ in range(8)]
    for _ in range(count):
        y = rng.uniform(y_start, 5.0)
        x = rng.uniform(-patch_width - 0.37 * y, patch_width + 0.37 * y)
        scale = height * rng.uniform(0.70, 1.05) * (1 + 0.13 * math.sin(5.7 * y + 4 * x))
        instance(rng.choice(stock), (x, y, 0), scale, rng.uniform(-1.1, 1.1))
    return stock


def earth_surface(rng, size=10, grain=1):
    soil = kit.principled("Fine soil and mineral grit", "#463128", 0.89, noise=0.59,
                         noise_scale=35 * grain, bump=0.4, bump_scale=240 * grain)
    mesh = PlantMesh([soil])
    rows = []
    for i in range(101):
        y = -size / 2 + i * size / 100
        row = []
        for j in range(101):
            x = -size / 2 + j * size / 100
            z = 0.006 * math.sin(x * 34 + y * 16) * math.cos(y * 25) + rng.uniform(-0.003, 0.003)
            row.append((x, y, z))
        rows.append(row)
    mesh.grid(rows, 0)
    instance(mesh.finish("Uneven seedbed"), (0, size / 4, -0.012))


def seedbed_detail(rng):
    """Granular clods, worn husks and grains on a shallow irregular bed."""
    shades = [kit.principled(f"Earth crumb {i}", color, 0.85, noise=0.32, noise_scale=31)
              for i, color in enumerate(("#412B29", "#573928", "#654832", "#886548"))]
    meshes = [kit.uv_sphere("Crumbled soil", 1, (0, 0, -5), shade, 7, 5).data for shade in shades]
    for i in range(2200):
        x, y = rng.uniform(-0.93, 0.93), rng.uniform(-0.75, 0.72)
        radius = rng.uniform(0.002, 0.019) * (0.55 + 0.45 * rng.random() ** 2)
        base = -0.011 + 0.006 * math.sin(x * 34 + y * 16) * math.cos(y * 25)
        lump = instance(rng.choices(meshes, (5, 6, 5, 1))[0], (x, y, base), radius, rng.uniform(0, TAU))
        lump.scale = (radius * rng.uniform(0.75, 1.35), radius * rng.uniform(0.61, 1.17), radius * 0.65)
    straw = kit.principled("Broken straw", "#B18549", 0.68)
    straw_mesh = PlantMesh([straw])
    for _ in range(420):
        x, y = rng.uniform(-0.83, 0.83), rng.uniform(-0.58, 0.68)
        root = Vector((x, y, -0.005 + 0.005 * math.sin(x * 34 + y * 16) * math.cos(y * 25)))
        angle = rng.uniform(0, TAU)
        d = rng.uniform(0.006, 0.062)
        end = root + Vector((d * math.cos(angle), d * math.sin(angle), rng.uniform(0.001, 0.01)))
        straw_mesh.tube([root, root.lerp(end, 0.54) + Vector((0, 0, 0.003)), end],
                        [0.00065, 0.00095, 0.00025], 0, sides=4)
    instance(straw_mesh.finish("Small broken straw across the seedbed"), (0, 0, 0))


def close_release(scene, rng, wheat_mats):
    """A cool, quiet gap. An ear bends and releases the first kernels."""
    camera = kit.camera((-0.035, -0.57, 0.32), (0, 0.045, 0.275), lens=52, fstop=2.6, focus=0.59)
    dawn(scene, camera, 0.32, 0.075, 1.95)
    ridges()
    earth_surface(rng, 6)
    nearby_field(rng, wheat_mats, 0.31, 0.68, 420, 0.66)
    kit.area((-0.40, -0.42, 0.73), (0, 0, 0.25), "#BEBBFF", 9, 0.83, "Before sunrise")
    kit.area((0.44, -0.13, 0.52), (0.11, 0, 0.25), "#FFD39A", 11, 0.30, "First warmth")
    ripe = instance(wheat(wheat_mats, rng, -0.155, 0.305, shedding=True), (0.275, 0.02, 0), 1.01)
    instance(wheat(wheat_mats, rng, -0.025, 0.21), (-0.205, 0.065, 0), 0.98, 0.9)
    seed = seed_mesh(wheat_mats, 0.023, 0.0065, 2)
    for i in range(6):
        grain = instance(seed, (0.123 - 0.025 * i, 0.006 + 0.005 * i, 0.325 - 0.025 * i),
                         rng.uniform(0.76, 1.07), rng.uniform(-1.0, 2.4))
        grain.rotation_euler.y = rng.uniform(-0.8, 0.65)
    dew_on([ripe], camera, 5, 0.00125)
    warm = kit.emission("Husk catching the first light", "#FFE5B6", 3.4)
    cool = kit.emission("Pale blue reflected in the grain", "#AFDBFC", 1.7)
    for material in (warm, cool):
        material.cycles.emission_sampling = "NONE"
    letters = stage_type(camera, "Please, after you.", "cormorant-garamond-latin-700-italic.ttf",
                         -0.075, 0.074, 0.59, 0.194, warm)
    type_seeds = [seed_mesh([warm], 0.0020, 0.00069),
                  seed_mesh([cool], 0.0020, 0.00069)]
    basis = camera.rotation_euler.to_matrix()
    for p in sample_type(letters, 0.00086, rng):
        ob = instance(type_seeds[rng.random() < 0.12], p + basis @ Vector((0, 0, rng.uniform(-0.0009, 0.0009))),
                      rng.uniform(0.80, 1.31))
        ob.rotation_euler = (basis @ Vector((rng.uniform(-0.35, 0.35), 0.92, 0.16))).to_track_quat("Z", "Y").to_euler()
    chaff(camera, rng, (0.12, 0.7, 0.38), (0.54, 0.95, 0.24), 57, 0.004)


def seedling(materials, phase, height):
    plant = PlantMesh(materials)
    base = Vector((0, 0, 0.004))
    for i, angle in enumerate((-0.75, 2.4, 0.9)):
        plant.leaf(base + Vector((0, 0, 0.009 * i)), angle + phase,
                   height * (1 - i * 0.18), height * (0.068 - i * 0.008),
                   1.45 + i * 0.55, i % 2)
    plant.kernel(Vector((-0.011, 0.003, 0.005)), Vector((0.94, 0.22, 0.24)).normalized(), 0.026, 0.007, 2)
    return plant.finish("Split seed and unfurling wheat blades")


def warm_answer(scene, rng, wheat_mats, shoots):
    """From above the seedbed, the gap has become room for the new shoots."""
    camera = kit.camera((0.07, -1.36, 0.94), (0, 0.18, 0.115), lens=48, fstop=5.0, focus=1.65)
    dawn(scene, camera, -0.44, 0.20, 3.9, air=False)
    earth_surface(rng, 6)
    seedbed_detail(random.Random(920))
    stock = nearby_field(rng, wheat_mats, 0.53, 0.99, 580, 0.78)
    kit.area((-0.23, -0.13, 0.91), (0.02, 0.09, 0), "#FFDAA7", 30, 0.61, "Sun falling through the wheat")
    kit.area((0.60, -0.95, 1.24), (0, 0, 0), "#C8C6FA", 13, 1.25, "Morning skylight")
    for i in range(63):
        side = -1 if i % 2 else 1
        x = side * rng.uniform(0.39, 0.88)
        y = rng.uniform(-0.43, 0.58)
        if x < 0 and -0.19 < y < 0.51:
            continue
        instance(rng.choice(stock), (x, y, 0), rng.uniform(0.71, 1.08), rng.uniform(-1.0, 1.0))
    instance(wheat(wheat_mats, rng, -0.18, 0.40), (-0.31, 0.09, 0))
    instance(wheat(wheat_mats, rng, 0.20, 0.39), (0.35, 0.14, 0))
    heroes = []
    for i, (x, y, h) in enumerate(((0.06, -0.24, 0.16), (0.24, -0.03, 0.19),
                                   (0.11, 0.19, 0.21), (-0.09, 0.13, 0.13),
                                   (0.31, 0.28, 0.14), (-0.21, 0.39, 0.108))):
        heroes.append(instance(seedling(shoots, rng.uniform(0, TAU), h), (x, y, -0.005)))
        if i % 2 == 0:
            instance(seedling(shoots, 1.4, h * 0.64), (x - 0.07, y - 0.028, -0.006))
    dew_on(heroes[:3], camera, 4, 0.0015)
    litter = seed_mesh([wheat_mats[1]], 0.017, 0.0042)
    for _ in range(105):
        ob = instance(litter, (rng.uniform(-0.61, 0.61), rng.uniform(-0.5, 0.54), -0.007),
                      rng.uniform(0.41, 0.83), rng.uniform(-math.pi, math.pi))
        ob.rotation_euler.x = math.pi / 2
    # Horizontal cuts through the glyphs turn the word into short, overlapping straw fibers.
    fibers = [kit.principled(f"Warm straw fibers {i}", color, 0.48, emit=color, emit_strength=emission)
              for i, (color, emission) in enumerate((("#FFE4B5", 1.8), ("#E8B985", 1.3), ("#EDB5BE", 1.45)))]
    for material in fibers:
        material.cycles.emission_sampling = "NONE"
    text = stage_type(camera, "Consideration", "jost-latin-600-normal.ttf",
                      -0.091, 0.185, 1.33, 0.54, fibers[0], spacing=1.10)
    basis = camera.rotation_euler.to_matrix()
    right = basis.col[0]
    up = basis.col[1]
    face = basis.col[2]
    woven = PlantMesh(fibers)
    for point in sample_type(text, 0.0027, rng):
        half = rng.uniform(0.0011, 0.0021)
        tilt = up * rng.uniform(-0.00035, 0.00035)
        woven.tube([point - right * half, point + face * 0.0009, point + right * half + tilt],
                   [0.00063, 0.0014, 0.00040], rng.choices((0, 1, 2), (7, 3, 1))[0], sides=5)
    instance(woven.finish("Broken straw woven into the word Consideration"), (0, 0, 0))
    chaff(camera, rng, (0.13, 0.37, 0.32), (0.85, 0.50, 0.28), 58, 0.008)


def contour(x, y):
    return (0.72 * math.sin(x * 0.127 + y * 0.10) + 0.42 * math.cos(y * 0.27 - x * 0.087)
            + 0.24 * math.sin(x * 0.38 + y * 0.17))


def crop_band(x, y):
    return math.hypot(x + 13, (y - 10) * 1.36) + 0.79 * math.sin(y * 0.31 + x * 0.08)


def new_growth(band, x, y):
    """The first patch has taken root. Farther out, green breaks through along two crests."""
    if band < 18 + math.sin(y * 0.37) * 0.62:
        return True
    for crest, width in ((22.4, 0.50), (27.3, 0.37)):
        if abs(band - crest) < width * (1.05 + math.sin(x * 0.17 - y * 0.22)):
            return True
    return False


def widespread(scene, rng):
    """A high view of green growth spreading across the mature gold in wind waves."""
    camera = kit.camera((1.5, -19, 13.4), (-0.5, 18.5, 3.4), lens=35, fstop=8, focus=38)
    dawn(scene, camera, -0.27, 0.044, 4.0, air=False)
    dome = bpy.data.objects["Distant dawn"]
    dome.scale = (2.2,) * 3
    nodes = dome.data.materials[0].node_tree
    emission = nodes.nodes["Emission"]
    source = emission.inputs["Color"].links[0].from_socket
    direction = next(node for node in nodes.nodes if node.type == "VECT_MATH" and node.operation == "NORMALIZE")
    stretch = nodes.nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (2.5, 8.0, 41.0)
    nodes.links.new(direction.outputs["Vector"], stretch.inputs[0])
    cloud = nodes.nodes.new("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value = 3.1
    cloud.inputs["Detail"].default_value = 3.0
    nodes.links.new(stretch.outputs[0], cloud.inputs["Vector"])
    color = nodes.nodes.new("ShaderNodeMixRGB")
    color.blend_type = "MULTIPLY"
    color.inputs[0].default_value = 0.36
    nodes.links.new(source, color.inputs[1])
    nodes.links.new(cloud.outputs["Fac"], color.inputs[2])
    nodes.links.new(color.outputs[0], emission.inputs["Color"])
    # Long overlapping slopes meet the canopy so the horizon has no flat gaps.
    for depth, color, phase in ((127, "#625268", 0.3), (153, "#796376", 1.6), (190, "#987B83", 2.1)):
        slope = PlantMesh([kit.emission("Distant hazy slope", color, 0.62)])
        rows = []
        for row in range(22):
            v = row / 21
            row_points = []
            for col in range(151):
                x = depth * 1.34 * (col / 75 - 1)
                u = x / depth
                profile = (0.048 + 0.015 * math.sin(5 * u + phase) + 0.014 * math.sin(12 * u - phase)
                           + 0.005 * math.sin(31 * u + phase) + 0.002 * math.cos(71 * u))
                row_points.append((x, depth - 35 + v * 58,
                                   -1.8 + depth * profile * math.sin(math.pi * v * 0.65) ** 2))
            rows.append(row_points)
        slope.grid(rows, 0)
        hill = instance(slope.finish("Overlapping ridges in dawn haze"), (0, 0, 0))
        hill.visible_diffuse = hill.visible_shadow = False

    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.34
    bpy.data.objects["Low morning key"].rotation_euler = Vector((0.43, -1, -0.29)).to_track_quat("-Z", "Y").to_euler()
    terrain_materials = [kit.principled(f"Canopy floor {i}", c, 0.90, noise=0.43, noise_scale=3.4,
                                       bump=0.30, bump_scale=26) for i, c in enumerate(
                                           ("#9A6B3F", "#B58B50", "#536B41", "#74864C"))]
    terrain = PlantMesh(terrain_materials)
    rows = []
    for row in range(143):
        y = -18 + row * 0.79
        rows.append([(x, y, contour(x, y)) for x in [-65 + j * 0.87 for j in range(150)]])
    terrain.grid(rows, 0)
    for row in range(len(rows) - 1):
        for col in range(len(rows[0]) - 1):
            x, y, _ = rows[row][col]
            band = crop_band(x, y)
            terrain.indices[row * 149 + col] = (2 if new_growth(band, x, y) else 0) + int(math.cos(band * 1.62) > -0.07)
    ground = instance(terrain.finish("Rolling soil under the wheat"), (0, 0, -0.09))
    ground.visible_glossy = False
    straw = [kit.principled(f"Sunlit crop {i}", c, 0.68, emit=c, emit_strength=0.10) for i, c in enumerate(
        ("#C79447", "#D8A854", "#F6CB79", "#9CB866", "#B0B960", "#6F9147"))]
    stems = PlantMesh(straw)
    # Denser near terraces. Each stalk consists of a folded blade and a tapered head.
    for row in range(224):
        y0 = -12 + row * 0.41
        width = max(19, min(60, (y0 + 20) * 0.57))
        for col in range(int(width * 2 / 0.27)):
            x = col * 0.27 - width + rng.uniform(-0.115, 0.115)
            y = y0 + rng.uniform(-0.155, 0.155)
            band = crop_band(x, y)
            if math.cos(band * 1.62) < -0.74 and rng.random() < 0.84:
                continue
            idx = rng.choices((3, 4, 5) if new_growth(band, x, y) else (0, 1, 2), (4, 6, 2))[0]
            z = contour(x, y)
            height = rng.uniform(0.29, 0.63) * (1 + 0.20 * math.cos(band * 1.62))
            bend = 0.11 + 0.083 * math.sin(band * 1.62)
            stem_width = rng.uniform(0.018, 0.040)
            stems.grid([[(x - stem_width, y, z), (x + stem_width, y, z)],
                        [(x + bend * 0.27, y + 0.035, z + height * 0.46),
                         (x + bend * 0.27 + stem_width, y - 0.006, z + height * 0.57)],
                        [(x + bend, y + 0.09, z + height), (x + bend + 0.004, y + 0.08, z + height)]], idx)
            stems.grid([[(x + bend * 0.55, y + 0.06, z + height * 0.71),
                         (x + bend * 0.55 + stem_width * 1.5, y + 0.06, z + height * 0.75)],
                        [(x + bend, y + 0.11, z + height * 1.17),
                         (x + bend + stem_width * 0.4, y + 0.09, z + height * 1.16)]], idx)
    instance(stems.finish("Thousands of individual windblown crop silhouettes"), (0, 0, 0))
    # Near the camera, translucent leaves and individually modeled heads replace the distant silhouettes.
    gold = [plant_material("Gold culm", "#9E7E3B", 0.35),
            plant_material("Golden husk", "#B8853D", 0.38),
            plant_material("Golden kernel", "#DFAB54", 0.38),
            plant_material("Fine awns", "#F2C475", 0.50)]
    green = [plant_material("Green culm", "#577638", 0.35),
             plant_material("Green husk", "#839B4A", 0.40),
             plant_material("Young kernel", "#A2AB54", 0.40),
             plant_material("Fine green awns", "#ACB86B", 0.50)]
    shapes = [[wheat(mats, rng, rng.uniform(0.03, 0.12), rng.uniform(0.34, 0.46))
               for _ in range(4)] for mats in (gold, green)]
    for _ in range(2600):
        x, y = rng.uniform(-24, 24), rng.uniform(7.5, 23.0)
        band = crop_band(x, y)
        if math.cos(band * 1.62) < -0.64:
            continue
        color_index = int(new_growth(band, x, y))
        instance(rng.choice(shapes[color_index]), (x, y, contour(x, y) - 0.02),
                 rng.uniform(0.88, 1.45), rng.uniform(-0.4, 1.0))
    # The cream crests of bent wheat spell the name in the field's perspective.
    lit = kit.principled("Cream wheat heads in a sunbreak", "#FFF2CC", 0.42,
                         emit="#FFEDC3", emit_strength=0.38)
    blue = kit.principled("A little indigo in the lee of the heads", "#CBD2F1", 0.52,
                          emit="#D1CAFF", emit_strength=0.30)
    for material in (lit, blue):
        material.cycles.emission_sampling = "NONE"
    shape = stage_type(camera, "Respect", "jost-latin-600-normal.ttf", -1.2, -1.55, 32, 12,
                       lit, spacing=1.19)
    heads = PlantMesh([lit, blue])
    for position in sample_type(shape, 0.054, rng):
        ray = position - camera.location
        distance = (0.45 - camera.location.z) / ray.z
        for _ in range(8):
            x, y, _ = camera.location + ray * distance
            distance = (contour(x, y) + 0.52 - camera.location.z) / ray.z
        x, y, z = camera.location + ray * distance
        d = rng.uniform(0.027, 0.062)
        heads.grid([[(x - d, y, z - 0.21), (x + d, y, z - 0.16)],
                    [(x - d * 0.65, y + d * 1.0, z + 0.045),
                     (x + d * 0.43, y + d * 0.89, z + 0.071)]], int(rng.random() < 0.12))
    lettering = instance(heads.finish("Respect formed by illumination on grain crests"), (0, 0, 0))
    lettering.visible_shadow = False
    chaff(camera, rng, (-0.6, 2.2, 6.5), (13, 10, 2.0), 67, 0.050)


def build(scene, number):
    rng = random.Random(7617 + number)
    if number == 3:
        widespread(scene, rng)
        return
    wheat_mats = [plant_material(name, color, transmission) for name, color, transmission in (
        ("Olive stem", "#8D743A", 0.24),
        ("Amber husk", "#B98338", 0.32),
        ("Honey grain", "#DFAA56", 0.34),
        ("Sunlit awn", "#F2C674", 0.52),
    )]
    if number == 1:
        close_release(scene, rng, wheat_mats)
    else:
        shoots = [plant_material("Young green leaf", "#6B8E39", 0.53, 0.44),
                  plant_material("Sunlit inner blade", "#98AC4F", 0.48, 0.48),
                  wheat_mats[2]]
        warm_answer(scene, rng, wheat_mats, shoots)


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
