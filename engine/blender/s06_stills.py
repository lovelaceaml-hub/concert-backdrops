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
from mathutils.noise import noise_vector, fractal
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


def earth_surface(rng, size=10, grain=1, elevation=-0.012):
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
    instance(mesh.finish("Uneven seedbed"), (0, size / 4, elevation))


def soil_relief(x, y):
    furrow = 0.024 * math.sin(29 * x + 10 * y + 1.9 * math.sin(7 * y))
    crumbs = fractal(Vector((62 * x, 62 * y, 1.6)), 1.07, 2.15, 3)
    return furrow + 0.026 * crumbs


def seedbed_detail(rng):
    """The raked bed has exposed dry crests, dark damp hollows and broken roots."""
    soil = kit.principled("Tilled loam", "#4B3429", 0.78)
    nodes = soil.node_tree
    shader = nodes.nodes["Principled BSDF"]
    coord = nodes.nodes.new("ShaderNodeTexCoord")
    noise = nodes.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 23
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.75
    nodes.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    ramp = nodes.nodes.new("ShaderNodeValToRGB")
    for stop, color in ((ramp.color_ramp.elements[0], "#211A17"),
                        (ramp.color_ramp.elements[1], "#A17D54")):
        stop.color = kit.hex_rgb(color)
    ramp.color_ramp.elements.new(0.49).color = kit.hex_rgb("#5B4131")
    nodes.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nodes.links.new(ramp.outputs[0], shader.inputs["Base Color"])
    roughness = nodes.nodes.new("ShaderNodeMapRange")
    roughness.inputs["To Min"].default_value = 0.32
    roughness.inputs["To Max"].default_value = 0.89
    nodes.links.new(noise.outputs["Fac"], roughness.inputs["Value"])
    nodes.links.new(roughness.outputs[0], shader.inputs["Roughness"])
    wet = nodes.nodes.new("ShaderNodeMapRange")
    wet.inputs["From Min"].default_value = 0.40
    wet.inputs["From Max"].default_value = 0.57
    wet.inputs["To Min"].default_value = 0.16
    wet.inputs["To Max"].default_value = 0.0
    nodes.links.new(noise.outputs["Fac"], wet.inputs["Value"])
    nodes.links.new(wet.outputs[0], shader.inputs["Coat Weight"])
    shader.inputs["Coat Roughness"].default_value = 0.32
    for scale, distance, strength in ((125, 0.008, 0.78), (760, 0.002, 0.67)):
        grit = nodes.nodes.new("ShaderNodeTexNoise")
        grit.inputs["Scale"].default_value = scale
        grit.inputs["Roughness"].default_value = 0.72
        nodes.links.new(coord.outputs["Object"], grit.inputs["Vector"])
        bump = nodes.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = distance
        nodes.links.new(grit.outputs["Fac"], bump.inputs["Height"])
        if shader.inputs["Normal"].is_linked:
            nodes.links.new(shader.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
        nodes.links.new(bump.outputs[0], shader.inputs["Normal"])
    bed = PlantMesh([soil])
    bed.grid([[(x, y, soil_relief(x, y)) for x in [-1.4 + col * 0.010 for col in range(281)]]
              for y in [-1.1 + row * 0.011 for row in range(221)]], 0)
    instance(bed.finish("Raised raked earth and irregular furrows"), (0, 0, 0))
    shades = [kit.principled(f"Broken loam {i}", c, 0.72, noise=0.52, noise_scale=9,
                            bump=0.58, bump_scale=72) for i, c in enumerate(
                                ("#4E3629", "#654936", "#59412E", "#826343"))]
    clods = []
    for i in range(12):
        template = kit.uv_sphere("Torn aggregate", 1, (0, 0, -5), shades[i % 4], 12, 9)
        for v in template.data.vertices:
            original = v.co.copy()
            irregularity = noise_vector(original * 2.65 + Vector((i * 1.8, 0, 0)))
            v.co = original * (1 + 0.42 * irregularity.x) + 0.32 * irregularity
        clods.append(template.data)
    for _ in range(5100):
        x, y = rng.uniform(-1, 1), rng.uniform(-0.8, 0.82)
        d = 0.001 + 0.027 * rng.random() ** 4.1
        height = soil_relief(x, y)
        ob = instance(rng.choice(clods), (x, y, height - d * 0.48), d, rng.uniform(0, TAU))
        ob.scale = (d * rng.uniform(0.63, 1.37), d * rng.uniform(0.58, 1.15), d * rng.uniform(0.50, 0.97))
    root = kit.principled("Frayed root fibers", "#977858", 0.81)
    roots = PlantMesh([root])
    for _ in range(180):
        x, y = rng.uniform(-0.80, 0.80), rng.uniform(-0.59, 0.65)
        angle = rng.uniform(0, TAU)
        d = rng.uniform(0.012, 0.076)
        points = []
        for i in range(7):
            bx = x + math.cos(angle) * d * i / 6 + rng.uniform(-0.004, 0.004)
            by = y + math.sin(angle) * d * i / 6
            points.append(Vector((bx, by, soil_relief(bx, by) + max(0.0012, 0.007 * math.sin(i * 0.51)))))
        roots.tube(points, [0.0010 * (1 - i / 7) for i in range(7)], 0, sides=4)
        roots.tube([points[2], points[3] + Vector((0.007, 0.004, 0.004)),
                    points[4] + Vector((0.009, 0.007, 0.002))], [0.00058, 0.00044, 0.00008], 0, sides=4)
    instance(roots.finish("Fine exposed rootlets"), (0, 0, 0))


def thread_lettering(camera, rng):
    straw = [kit.principled(f"Straw thread {i}", c, 0.39, emit=c, emit_strength=e)
             for i, (c, e) in enumerate((("#E1AB60", 0.31), ("#F1C97E", 0.52),
                                         ("#C88E55", 0.17), ("#D5A090", 0.26)))]
    for mat in straw:
        mat.cycles.emission_sampling = "NONE"
    text = stage_type(camera, "Consideration", "jost-latin-400-normal.ttf",
                      -0.112, 0.172, 1.32, 0.46, straw[0], spacing=1.19)
    evaluated = text.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    # Small twists bind two straw threads along the contours of each glyph.
    edges = {}
    for face in mesh.polygons:
        for edge in face.edge_keys:
            edges[edge] = edges.get(edge, 0) + 1
    points = [text.matrix_world @ vertex.co for vertex in mesh.vertices]
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(text, do_unlink=True)
    basis = camera.rotation_euler.to_matrix()
    fiber_mesh = PlantMesh(straw)
    for (i, j), uses in edges.items():
        a, b = points[i], points[j]
        length = (b - a).length
        if uses != 1 or length < 1e-6:
            continue
        axis = (b - a).normalized()
        across = basis.col[2].cross(axis)
        subdivisions = max(2, math.ceil(length / 0.0013))
        for thread in range(2):
            phase = thread * math.pi + rng.uniform(-0.35, 0.35)
            path = []
            for k in range(subdivisions + 1):
                t = k / subdivisions
                twist = phase + t * length * 1500
                offset = 0.0007 * math.sin(math.pi * t) * (math.cos(twist) * across +
                                                               math.sin(twist) * basis.col[2])
                path.append(a.lerp(b, t) + offset)
            fiber_mesh.tube(path, [0.00075 + 0.00015 * math.cos(k * 1.6 + phase) for k in range(len(path))],
                            rng.choices((0, 1, 2, 3), (4, 4, 2, 1))[0], sides=6)
    instance(fiber_mesh.finish("Consideration traced in twisted straw"), (0, 0, 0))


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
    earth_surface(random.Random(731), 9, elevation=-0.079)
    seedbed_detail(random.Random(920))
    stock = nearby_field(rng, wheat_mats, 0.53, 0.99, 580, 0.78)
    kit.area((-0.23, -0.13, 0.91), (0.02, 0.09, 0), "#FFD49A", 35, 0.38, "Sun falling through the wheat")
    kit.area((0.60, -0.95, 1.24), (0, 0, 0), "#C8C6FA", 8, 1.25, "Morning skylight")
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
        heroes.append(instance(seedling(shoots, rng.uniform(0, TAU), h), (x, y, soil_relief(x, y) - 0.003)))
        if i % 2 == 0:
            instance(seedling(shoots, 1.4, h * 0.64), (x - 0.07, y - 0.028, soil_relief(x - 0.07, y - 0.028) - 0.004))
    dew_on(heroes[:3], camera, 4, 0.0015)
    thread_lettering(camera, rng)
    chaff(camera, rng, (0.13, 0.37, 0.32), (0.85, 0.50, 0.28), 58, 0.008)


def contour(x, y):
    land = (1.05 * math.sin(x * 0.115 + y * 0.072)
            + 0.75 * math.cos(y * 0.19 - x * 0.11)
            + 0.26 * math.sin(x * 0.41 + y * 0.17))
    return land + 0.37 * fractal(Vector((x * 0.18, y * 0.18, 2.1)), 1.0, 2.05, 3)


def crop_band(x, y):
    return math.hypot(x + 9, (y - 6) * 0.86) + 0.84 * math.sin(y * 0.32 + x * 0.11)


def growth(band, x, y):
    return band < 11.8 + 0.75 * math.sin(y * 0.4) or (
        abs(band - 15.4 - math.sin(x * 0.26)) < 0.52 + 0.35 * math.sin(y * 0.37))


def distant_hills():
    """Smooth fractal hills with lit terrain normals and depth-dependent haze."""
    for i, (depth, shade, mist) in enumerate(((128, "#49413F", "#9C7C80"),
                                               (166, "#555065", "#BA929D"),
                                               (207, "#777384", "#CFABB0"))):
        material = kit.principled(f"Rock and grasses through haze {i}", shade, 0.91,
                                  noise=0.65, noise_scale=0.26, bump=0.32, bump_scale=1.8,
                                  emit=mist, emit_strength=(0.13, 0.23, 0.36)[i])
        hill = PlantMesh([material])
        rows = []
        for row in range(77):
            t = row / 76
            y = depth - 37 + t * 79
            section = math.sin(t * math.pi * 0.86) ** 1.54
            points = []
            for j in range(281):
                x = -depth + j * depth / 140
                ridge = (0.071 + 0.038 * math.sin(x * 0.046 + i * 2.0)
                         + 0.022 * math.cos(x * 0.072 - i * 0.75))
                detail = fractal(Vector((x * 0.073, y * 0.064, i * 1.3)), 0.90, 2.13, 5)
                z = -2.6 + section * (depth * ridge + 3.5 * detail)
                points.append((x, y, z))
            rows.append(points)
        hill.grid(rows, 0)
        ob = instance(hill.finish("Eroded distant slopes"), (0, 0, 0))
        subdiv = ob.modifiers.new("Smooth terrain sampling", "SUBSURF")
        subdiv.render_levels = 1
        subdiv.levels = 1
    for y, depth, density in ((81, 41, 0.0075), (147, 79, 0.0045)):
        fog = kit.mist_volume("Thin morning mist settling into the distant folds",
                              (292, depth, 17), (0, y, 3.5), density,
                              (0.88, 0.78, 0.86, 1))
        fog.visible_diffuse = fog.visible_glossy = False


def small_ears(materials, rng, lean):
    """A lower-detail but fully modeled ear and stem for distant crop instances."""
    plant = PlantMesh(materials)
    end = Vector((lean, 0.075, 0.50))
    plant.tube([Vector((0, 0, -0.025)), end * 0.53, end],
               [0.007, 0.006, 0.004], 0, 4)
    plant.leaf(end * 0.45, rng.uniform(0, TAU), 0.23, 0.022, 1.32, 0)
    for i in range(7):
        t = i / 6
        for side in (-1, 1):
            x = end.x + side * (0.011 + 0.017 * math.sin(t * math.pi))
            point = Vector((x + lean * t * 0.35, end.y + 0.025 * t, end.z + 0.022 * i))
            direction = Vector((lean + side * 0.26, 0.22, 1)).normalized()
            # The two folded husk faces catch the low sun at different angles.
            rim = Vector((0.016 * side * (1 - 0.3 * t), 0, 0))
            tip = point + direction * (0.051 - 0.014 * t)
            plant.grid([[point - rim * 0.45, point, point + rim * 0.3],
                        [point - rim + direction * 0.022, point + Vector((0, -0.013, 0.021)),
                         point + rim + direction * 0.022],
                        [tip - rim * 0.04, tip, tip + rim * 0.04]], 1 + ((i + side) % 2))
            plant.tube([tip, tip + direction * 0.056 + Vector((0.01 * side, 0, 0))],
                       [0.0018, 0.0002], 3, 3)
    return plant.finish("Modeled wheat ear with seven pairs of husks")


def golden_canopy(rng):
    colors = [
        ("#AD883F", "#C39143", "#D6A34F", "#DFB76B"),
        ("#A78443", "#C4A159", "#DEB96E", "#E2C285"),
        ("#547335", "#8F9E46", "#A6AD54", "#B5BA62"),
        ("#65753A", "#A39D53", "#C4AE65", "#C1B375"),
    ]
    palettes = [[plant_material(f"Wheat in dawn {i}-{j}", c, (0.35, 0.32, 0.38, 0.50)[j])
                 for j, c in enumerate(palette)] for i, palette in enumerate(colors)]
    # A dense foreground falls away into smaller real stalks as the rows approach the hills.
    for y0, step, row_count, limit in ((-5.3, 0.225, 141, 31), (26.3, 0.55, 107, 65)):
        stock = [[small_ears(palette, rng, lean) for lean in (0.055, 0.21, 0.40, 0.63)]
                 for palette in palettes]
        for row in range(row_count):
            y = y0 + row * step
            width = min(limit, 11.4 + (y + 5) * 0.63)
            for col in range(math.ceil(width * 2 / step)):
                x = col * step - width + rng.uniform(-0.47, 0.47) * step
                cy = y + rng.uniform(-0.47, 0.47) * step
                wave = math.sin(crop_band(x, cy) * 1.38 + 0.35 * math.sin(cy * 0.34))
                if rng.random() > (0.82 + 0.13 * wave):
                    continue
                green = growth(crop_band(x, cy), x, cy)
                sunbreak = math.exp(-((x + 2.0 - (cy - 5) * 0.14) / 4.9) ** 2)
                color = 2 * int(green) + int(rng.random() < 0.12 + 0.75 * sunbreak)
                lean = min(3, max(0, round(1.5 + 1.45 * wave + rng.uniform(-0.36, 0.36))))
                size = rng.uniform(0.67, 1.24) * (1 - 0.18 * green)
                instance(stock[color][lean], (x, cy, contour(x, cy) - 0.061), size,
                         0.38 + 0.24 * wave + rng.uniform(-0.48, 0.48))


def standing_ears(camera, rng):
    """Individual bearded ears mark Respect along the newly warmed ground."""
    mats = [plant_material(name, color, transmission) for name, color, transmission in (
        ("Amber stems", "#AD8A42", 0.28),
        ("Copper husks", "#E1AB55", 0.35),
        ("Golden kernels", "#FFDE92", 0.38),
        ("Pale awns", "#F8D491", 0.50),
    )]
    for material, color, power in zip(mats[1:], ("#E5AB55", "#FFE3A0", "#FFD281"), (0.30, 0.57, 0.38)):
        shader = material.node_tree.nodes["Principled BSDF"]
        shader.inputs["Emission Color"].default_value = kit.hex_rgb(color)
        shader.inputs["Emission Strength"].default_value = power
        material.cycles.emission_sampling = "NONE"
    indigo = plant_material("Indigo reflected from the dawn", "#A5A2BE", 0.36)
    shape = stage_type(camera, "Respect", "jost-latin-600-normal.ttf", 0.60, -1.68, 19.5, 9.2,
                       mats[2], spacing=1.15)
    samples = list(sample_type(shape, 0.140, rng))
    heads = PlantMesh(mats + [indigo])
    for point in samples:
        ray = point - camera.location
        distance = (0.85 - camera.location.z) / ray.z
        for _ in range(6):
            x, y, _ = camera.location + distance * ray
            distance = (contour(x, y) + 1.12 - camera.location.z) / ray.z
        tip = camera.location + ray * distance
        root = Vector((tip.x - 0.12, tip.y + 0.09, contour(tip.x - 0.12, tip.y + 0.09)))
        axis = Vector((0.40 + rng.uniform(-0.13, 0.13), -0.29, 0.88)).normalized()
        throat = tip - axis * 0.155
        heads.tube([root, root.lerp(throat, 0.65) - Vector((0.035, 0, 0)), throat],
                   [0.006, 0.008, 0.004], 0, 5)
        for row in range(6):
            for side in (-1, 1):
                radial = Vector((side * 0.032, 0.006 * (-1) ** row, 0))
                base = throat + axis * (0.043 * row) + radial
                aim = (axis + radial * 13).normalized()
                length = rng.uniform(0.071, 0.094) * (1 - row * 0.065)
                heads.kernel(base, aim, length, 0.033 - row * 0.0021,
                             4 if rng.random() < 0.045 else rng.choice((1, 2, 2)))
                awn = base + aim * length * 0.82
                heads.tube([awn, awn + axis * 0.108 + radial * 1.1], [0.0022, 0.00019], 3, 4)
    instance(heads.finish("Visible wheat heads forming Respect"), (0, 0, 0))


def widespread(scene, rng):
    """Gold light crosses wind-bent rows and picks out the shared field's new growth."""
    camera = kit.camera((1.7, -12.1, 7.5), (-0.4, 19.4, 1.9), lens=39, fstop=9, focus=24)
    dawn(scene, camera, -0.32, 0.032, 3.2, air=False)
    bpy.data.objects["Distant dawn"].scale = (2.6,) * 3
    bpy.data.objects["Low sun"].location = camera.location + Vector((-0.395, 1, 0.061)) * 380
    bpy.data.objects["Low sun"].scale = (15.9,) * 3
    bpy.data.objects["Low morning key"].rotation_euler = Vector((0.40, -1, -0.21)).to_track_quat("-Z", "Y").to_euler()
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.32
    earth = kit.principled("Earth under dense wheat", "#756143", 0.92, noise=0.49,
                           noise_scale=2.8, bump=0.47, bump_scale=22)
    terrain = PlantMesh([earth])
    terrain.grid([[(x, y, contour(x, y) - 0.07) for x in [-84 + col * 0.49 for col in range(345)]]
                  for y in [-12 + row * 0.53 for row in range(209)]], 0)
    instance(terrain.finish("Uneven farmland beneath the wheat canopy"), (0, 0, 0))
    distant_hills()
    golden_canopy(rng)
    # A patch of warm light picks out the ears that yield together in the foreground.
    kit.area((-7.5, -0.5, 10.6), (0.0, 8.8, 0.7), "#FFD294", 2600, 5.3, "Sunbreak across the young wheat")
    kit.area((-1.6, 0.6, 6.5), (0.4, 7.8, 0.88), "#FFDAA0", 830, 4.4, "Warm reflection on the nearer grain")
    standing_ears(camera, random.Random(7638))
    chaff(camera, rng, (0.1, 1.6, 4.4), (11, 8, 2), 82, 0.031)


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
