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
ROSE = "#EA5A5E"
ITALIC = "cormorant-garamond-latin-600-italic.ttf"
SANS = "jost-latin-500-normal.ttf"
SUNS = ((0.72, 0.16, 0.67), (-0.62, -0.53, 0.67), (-0.75, -0.64, 0.63))
MAPS = kit.ROOT / "assets" / "p3d" / "song09"


def map_image(tree, name, data=False):
    image = tree.nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(MAPS / name), check_existing=True)
    if data:
        image.image.colorspace_settings.name = "Non-Color"
    return image


def space(sc, still):
    world = bpy.data.worlds.new("Daylight fading into violet space")
    sc.world = world
    world.use_nodes = True
    n, links = world.node_tree.nodes, world.node_tree.links
    link = links.new
    ray = n.new("ShaderNodeTexCoord").outputs["Normal"]
    toward_light = n.new("ShaderNodeVectorMath")
    toward_light.operation = "DOT_PRODUCT"
    toward_light.inputs[1].default_value = Vector(((-0.56, -0.83, -0.20), (-0.27, -0.90, -0.32), (0.43, -0.89, -0.27))[still - 1]).normalized()
    link(ray, toward_light.inputs[0])
    gradient = n.new("ShaderNodeValToRGB")
    stops = gradient.color_ramp.elements
    stops[0].position, stops[0].color = 0.45, kit.hex_rgb("#0C102A")
    stops[1].position, stops[1].color = 1.0, kit.hex_rgb(("#58517D", "#A96D81", "#D6A37A")[still - 1])
    stops.new(0.74).color = kit.hex_rgb("#251E40")
    stops.new(0.90).color = kit.hex_rgb(("#2B3157", "#503449", "#65444C")[still - 1])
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
    veil.color_ramp.elements[1].color = (0.067, 0.040, 0.073, 1)
    link(dust.outputs["Fac"], veil.inputs[0])
    sky = n.new("ShaderNodeMixRGB")
    sky.blend_type = "ADD"
    sky.inputs[0].default_value = 0.57
    link(gradient.outputs[0], sky.inputs[1])
    link(veil.outputs[0], sky.inputs[2])
    link(sky.outputs[0], n["Background"].inputs["Color"])
    n["Background"].inputs["Strength"].default_value = 0.74
    kit.sun(-Vector(SUNS[still - 1]), "#FFE7C9", (2.25, 2.65, 2.95)[still - 1], 6, "Warm orbital sunlight")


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
    rim.color_ramp.elements[0].color = kit.hex_rgb("#427EF3")
    rim.color_ramp.elements[1].position = 0.87
    rim.color_ramp.elements[1].color = kit.hex_rgb("#FFF5DD")
    rim.color_ramp.elements.new(0.44).color = kit.hex_rgb("#83D9FF")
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


def signal_material(name, color, energy):
    """A translucent ribbon with a bright folded seam and feathered edges."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n, link = mat.node_tree.nodes, mat.node_tree.links.new
    uv = n.new("ShaderNodeTexCoord").outputs["UV"]
    sep = n.new("ShaderNodeSeparateXYZ")
    link(uv, sep.inputs[0])
    folds = n.new("ShaderNodeValToRGB")
    folds.color_ramp.interpolation = "EASE"
    stops = folds.color_ramp.elements
    stops[0].color, stops[1].color = (0, 0, 0, 1), (0, 0, 0, 1)
    for offset, value in ((0.19, 0.07), (0.35, 0.28), (0.44, 0.95), (0.50, 0.42),
                          (0.62, 0.76), (0.69, 0.22), (0.81, 0.36)):
        stops.new(offset).color = (value, value, value, 1)
    link(sep.outputs["X"], folds.inputs[0])
    grain = n.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 13
    grain.inputs["Detail"].default_value = 3
    link(uv, grain.inputs[0])
    luster = n.new("ShaderNodeMixRGB")
    tint = n.new("ShaderNodeMath")
    tint.operation = "MULTIPLY_ADD"
    tint.inputs[1].default_value = 0.66
    tint.inputs[2].default_value = 0.06
    link(grain.outputs["Fac"], tint.inputs[0])
    link(tint.outputs[0], luster.inputs[0])
    luster.inputs[1].default_value = kit.hex_rgb(color)
    luster.inputs[2].default_value = kit.hex_rgb(CREAM)
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = energy
    link(luster.outputs[0], emit.inputs["Color"])
    mix = n.new("ShaderNodeMixShader")
    link(folds.outputs["Color"], mix.inputs[0])
    link(n.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    link(emit.outputs[0], mix.inputs[2])
    link(mix.outputs[0], n["Material Output"].inputs["Surface"])
    return mat


def ribbon(name, path, width, mat, phase=0):
    """Build an open, tapered strip whose folds twist around its trajectory."""
    length, cross = 144, 24
    verts, faces = [], []
    for i in range(length + 1):
        t = i / length
        point = path(t)
        tangent = (path(min(1, t + 0.001)) - path(max(0, t - 0.001))).normalized()
        side = tangent.cross(Vector((0, 1, 0))).normalized()
        normal = tangent.cross(side)
        taper = max(0.025, math.sin(math.pi * t) ** 0.48)
        twist = 0.68 * math.sin(t * 8 + phase)
        across = side * math.cos(twist) + normal * math.sin(twist)
        for j in range(cross + 1):
            u = j / cross - 0.5
            pleat = 0.19 * math.sin(u * 17 + 11 * t + phase) + 0.48 * u ** 2
            verts.append(point + width * taper * (u * across + pleat * normal))
        if i:
            for j in range(cross):
                a = (i - 1) * (cross + 1) + j
                b = a + cross + 1
                faces.append((a, a + 1, b + 1, b))
    obj = kit.mesh_obj(name, verts, faces, mat, smooth=True)
    obj.visible_shadow = False
    uv = obj.data.uv_layers.new().uv
    for face in obj.data.polygons:
        for corner in face.loop_indices:
            row, col = divmod(obj.data.loops[corner].vertex_index, cross + 1)
            uv[corner].vector = (col / cross, row / length)


def braid(name, path, width, mat, count=3):
    for i in range(count):
        phase = i * math.tau / count
        def strand(t):
            spread = width * 0.47 * math.sin(math.pi * t)
            return path(t) + Vector((0, math.cos(t * 10 + phase), math.sin(t * 10 + phase))) * spread
        ribbon(name, strand, width * (1 if i == 0 else 0.22), mat, phase)


def dust(name, path, count, width, color, seed):
    """Batch the small emissive grains into one mesh along each path."""
    rng = random.Random(seed)
    mat = kit.emission(name, color, 3.0)
    verts, faces = [], []
    for _ in range(count):
        t = rng.random()
        spread = width * (0.16 + math.sin(math.pi * t)) * rng.uniform(0.05, 1)
        x, y, z = path(t) + Vector((rng.gauss(0, spread * 0.38),
                                     rng.gauss(0, spread), rng.gauss(0, spread)))
        d = rng.uniform(0.00028, 0.00115)
        start = len(verts)
        verts.extend(((x-d, y, z), (x, y-d, z), (x+d, y, z), (x, y+d, z),
                      (x, y, z+d), (x, y, z-d)))
        for j in range(4):
            faces.extend(((start+j, start+(j+1)%4, start+4),
                          (start+(j+1)%4, start+j, start+5)))
    obj = kit.mesh_obj(name, verts, faces, mat)
    obj.visible_shadow = False


def night_stars(cam, seed, safe):
    rng = random.Random(seed)
    colors = [kit.emission("Starlight", c, strength) for c, strength in
              (("#BFD7FF", 1.7), ("#FFF4DF", 2), ("#EAB59B", 1.05))]
    for i in range(164):
        x, z = rng.uniform(-0.52, 0.52), rng.uniform(-0.53, 0.53)
        if safe(x, z):
            continue
        far = i % 9 != 0
        y = rng.uniform(0.9, 3.25) if far else rng.uniform(cam.location.y + 0.30, cam.location.y + 0.6)
        distance = y - cam.location.y
        span = distance * 36 / cam.data.lens
        radius = distance * (rng.uniform(0.00013, 0.00052) if far else rng.uniform(0.0007, 0.0013))
        star = kit.uv_sphere("Distant star" if far else "Soft orbital grain", radius,
                             (x * span, y, z * span * 9 / 16), rng.choice(colors), seg=10, rings=6)
        star.visible_shadow = False


def inscribe(body, path, size, font, color, start, stop, lift, tracking=1.0):
    """Bend a complete typeset phrase over the edge of a ribbon."""
    mat = kit.glow_glass("Letter light " + body, color, 4.2, 1.55)
    letterform = kit.lit_text(body, (0, 0, 0), size, mat, font=font, extrude=size * 0.022,
                              bevel=0, spacing=tracking, name=body)
    letterform.data.resolution_u = 16
    bpy.context.view_layer.update()
    evaluated = letterform.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = bpy.data.meshes.new_from_object(evaluated)
    bpy.data.objects.remove(letterform, do_unlink=True)
    typeset = kit.link(bpy.data.objects.new(body, mesh))
    typeset.visible_shadow = False

    start_x = min(v.co.x for v in mesh.vertices)
    width = max(v.co.x for v in mesh.vertices) - start_x
    samples = [path(start + (stop - start) * i / 120) for i in range(121)]
    distances = [0.0]
    for previous, point in zip(samples, samples[1:]):
        distances.append(distances[-1] + math.hypot(point.x - previous.x, point.z - previous.z))
    for vertex in mesh.vertices:
        x, y, z = vertex.co
        distance = distances[-1] * (x - start_x) / width
        j = next(j for j in range(1, len(samples)) if distances[j] >= distance)
        length = distances[j] - distances[j - 1]
        origin = samples[j - 1].lerp(samples[j], (distance - distances[j - 1]) / length)
        delta = samples[min(j + 1, 120)] - samples[max(0, j - 2)]
        rise = Vector((-delta.z, 0, delta.x)).normalized()
        vertex.co = origin + rise * (y + lift) - Vector((0, 0.006 + z, 0))
    mesh.update()


def cubic(a, b, c, d):
    a, b, c, d = map(Vector, (a, b, c, d))
    return lambda t: ((1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d)


def between(center, radius, a, b, height):
    """A route starts in one cloud bank, rises, and answers in another."""
    start, end = Vector(a).normalized(), Vector(b).normalized()
    def point(t):
        normal = start.slerp(end, t)
        return Vector(center) + normal * (radius * 1.009 + height * math.sin(math.pi * t)**0.85)
    return point


def beacon(position, color, strength, radius):
    mat = kit.emission("Warm reply", color, 9)
    dot = kit.uv_sphere("Seed of light", radius, position, mat, seg=16, rings=8)
    dot.visible_shadow = False
    kit.point(position, color, strength, radius * 2, "Light warming the clouds below")


def silence():
    cam = kit.camera((0, -2.48, 0), (0, 0, 0), lens=50, fstop=2.8, focus=1.86)
    center = (-0.14, 0.29, -0.80)
    cam.rotation_euler.rotate_axis("Z", math.radians(-7))
    globe(center, 1.01, 35, -22, 0.0, 1)
    night_stars(cam, 48, lambda x, z: False)
    # Two isolated cloud fields near the daybreak line. The intervening ocean stays cold.
    for v, color in (((-0.57, -0.50, 0.78), "#98B2F6"), ((0.45, -0.48, 0.80), "#E2AD9B")):
        normal = Vector(v).normalized()
        p = Vector(center) + normal * 1.035
        kit.point(p, color, 0.38, 0.061, "Light on an isolated bank")


def greeting():
    cam = kit.camera((0, -1.93, 0), (0, 0, 0), lens=44, fstop=2.8, focus=1.61)
    center, radius = (-0.26, 0.06, -0.19), 0.425
    globe(center, radius, 108, 17, 0.12, 2)
    a = Vector(center) + Vector((-0.35, -0.64, 0.62)).normalized() * (radius + 0.019)
    b = Vector(center) + Vector((0.87, -0.47, 0.11)).normalized() * (radius + 0.018)
    mat = signal_material("Greeting woven in coral and cream", ROSE, 3.5)
    lead = cubic(a, (-0.16, -0.30, 0.38), (0.21, -0.31, 0.225), (0.55, -0.21, 0.145))
    returning = cubic(b, (0.22, -0.18, -0.09), (0.54, -0.24, -0.025), (0.55, -0.21, 0.145))
    braid("The first hello", lead, 0.045, mat)
    braid("The first answer bending toward the globe", returning, 0.017,
          signal_material("Apricot reply", "#F4A76F", 3.2), 2)
    dust("Particles tracing the greeting", lead, 280, 0.032, "#FFD8BE", 84)
    dust("Faint returning sparks", returning, 95, 0.015, "#FFCF9C", 64)
    beacon(a, "#FF9F7E", 0.33, 0.0037)
    beacon(b, "#FFD18E", 0.33, 0.0032)
    inscribe("How are you?", lead, 0.073, ITALIC, CREAM, 0.32, 0.89, 0.040)
    night_stars(cam, 52, lambda x, z: -0.12 < x < 0.46 and 0.19 < z < 0.46)


def spread():
    cam = kit.camera((0, -2.35, 0), (0, 0, 0), lens=42, fstop=2.8, focus=2.12)
    center, radius = (0.195, 0.15, 0.035), 0.425
    globe(center, radius, -24, -10, 0.47, 3)
    sites = [
        (-0.70, -0.72, 0.50), (-0.10, -1.0, 0.57), (0.45, -0.86, 0.48),
        (0.69, -0.82, -0.08), (0.23, -0.83, -0.64), (-0.48, -0.86, -0.48),
        (-0.81, -0.70, -0.03), (0.04, -1.0, -0.03), (0.79, 0.48, 0.38),
        (-0.42, 0.40, 0.79), (0.30, 0.39, -0.86),
    ]
    links = [
        (0, 1, .070), (1, 3, .104), (3, 4, .073), (4, 6, .079), (6, 0, .045),
        (6, 7, .068), (7, 2, .086), (2, 8, .066), (0, 9, .102), (4, 10, .05),
        (5, 2, .146), (5, 0, .075), (2, 9, .057), (0, 7, .041),
    ]
    shades = ("#F3AD70", "#FAA99C", "#A3C2E2", "#FFE3AC")
    materials = [signal_material("Ribbon " + color, color, 2.85) for color in shades]
    for i, (a, b, height) in enumerate(links):
        path = between(center, radius, sites[a], sites[b], height)
        braid("A reply carried between skies", path, 0.024 if i in (1, 5, 10) else 0.011,
              materials[i % len(materials)], 2)
        dust("Light passing onward", path, 95, 0.02, shades[i % len(shades)], 307 + i)
    for i, site in enumerate(sites[:8]):
        point = Vector(center) + Vector(site).normalized() * (radius + 0.017)
        beacon(point, shades[i % len(shades)], 0.27, 0.0026)
    # The nearest answer trails into the foreground, with only the opening words of Gratitude.
    foreground = cubic((-0.77, -0.24, -0.29), (-0.59, -0.36, -0.20),
                       (-0.30, -0.31, -0.26), (-0.105, -0.28, -0.121))
    braid("Gratitude returning to Earth", foreground, 0.056, materials[0], 3)
    dust("A widening trail of gold", foreground, 235, 0.039, "#FFCA91", 62)
    inscribe("Thank you.", foreground, 0.069, SANS, CREAM, 0.12, 0.81, 0.052, tracking=1.13)
    # Echoes arrive on separate ribbons around the edges of the visible hemisphere.
    echoes = (
        ("Merci", cubic((-0.49, 0.13, 0.16), (-0.37, 0.04, 0.26),
                        (-0.26, 0.02, 0.33), (-0.14, -0.12, 0.26))),
        ("Gracias", cubic((0.53, 0.03, 0.25), (0.62, -0.01, 0.31),
                          (0.69, 0.12, 0.37), (0.80, 0.26, 0.30))),
        ("Obrigado", cubic((0.53, 0.07, -0.31), (0.62, -0.02, -0.36),
                           (0.73, 0.06, -0.28), (0.82, 0.19, -0.23))),
    )
    for i, (body, path) in enumerate(echoes):
        ribbon("Words travelling beyond the horizon", path, 0.013, materials[i])
        dust("Echoes crossing the horizon", path, 57, 0.012, "#EFC999", 71 + i)
        inscribe(body, path, 0.035, ITALIC, "#FFE4C4", 0.26, 0.81, 0.024)
    night_stars(cam, 38, lambda x, z: -0.47 < x < -0.06 and -0.43 < z < -0.07)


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
    space(sc, args.still)
    (silence, greeting, spread)[args.still - 1]()
    # The sun and the area lights illuminate the scene. Tiny emissive decorations
    # remain visible in camera rays without entering the direct-light sampler.
    for mat in bpy.data.materials:
        mat.cycles.emission_sampling = "NONE"
    sc.render.filepath = str(args.out.resolve())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
