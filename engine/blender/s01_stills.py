"""Three Song 1 design stills, rendered with Blender Cycles on CPU.

blender -b -P engine/blender/s01_stills.py -- --still 1 --out still-1.png
python engine/blender/post.py still-1.png still-1.jpg
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit

CREAM = "#FFF0D9"
SHOTS = {
    1: ("Greeting", ("“How are you?”",), (-1.52, 0, 0.72), (1.35, 0, -0.26), 45),
    2: ("Compliment", ("“You’re amazing.", "You’re doing great!”"),
        (-1.63, 0, 0.66), (1.26, 0, 0.30), 43),
    3: ("Encouragement", ("“I’ll pray (or root) for you.", "Everything will go well.”"),
        (1.46, 0, 0.72), (-1.41, 0, 0.12), 46),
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


def bokeh(rng, text_x):
    colors = ["#FAD7AB", "#B5A5F4", "#D58DAA", "#8295CC"]
    materials = [[kit.emission(f"Distant star {color} {strength}", color, strength)
                  for color in colors] for strength in (0.9, 3.5)]
    for i in range(101):
        depth = rng.uniform(7, 30)
        projection = (9 + depth) / 9
        x, z = rng.uniform(-3.7, 3.7), rng.uniform(-2, 2)
        if abs(x - text_x) < 1.50 and -0.42 < z < 1.19:
            continue
        radius = rng.uniform(0.006, 0.038) * projection
        if i % 17 == 0:
            radius *= 1.65
        kit.uv_sphere("Far star", radius, (x * projection, depth, z * projection),
                      rng.choice(materials[int(i % 3 == 0)]), 12, 8)


    # A softer, finer layer follows the galactic cloud band below the word block.
    silver = kit.emission("Faint dust-lane stars", "#C2ADDD", 0.58)
    for _ in range(185):
        x = rng.uniform(-4.0, 4.0)
        z = -0.78 + 0.29 * math.sin(1.1 * x) + rng.gauss(0, 0.23)
        depth = rng.uniform(2.2, 7)
        projection = (9 + depth) / 9
        if abs(x - text_x) < 1.55 and z > -0.63:
            continue
        radius = rng.uniform(0.003, 0.014) * projection
        kit.uv_sphere("Dust-lane pinprick", radius, (x * projection, depth, z * projection),
                      silver, 6, 4)


def crystal(name, loc, size, rotation, material, facet):
    """A cut five-point star with a raised crown, girdle and tapered pavilion."""
    verts = []
    for radius, depth in ((0.19, -0.26), (0.45, -0.15), (1, -0.026),
                          (0.95, 0.047), (0.63, 0.16), (0.29, 0.29)):
        for i in range(10):
            angle = math.tau * i / 10 + math.pi / 2
            r = radius * (1 if i % 2 == 0 else 0.43)
            verts.append((r * math.cos(angle), depth, r * math.sin(angle)))
    faces = [tuple(range(10))]
    for ring in range(5):
        for i in range(10):
            a, b = ring * 10 + i, ring * 10 + (i + 1) % 10
            faces.extend([(a, a + 10, b + 10), (a, b + 10, b)])
    faces.append(tuple(reversed(range(50, 60))))
    obj = kit.mesh_obj(name, verts, faces, material)
    obj.data.materials.append(facet)
    for poly in obj.data.polygons:
        poly.material_index = int(poly.index % 11 in (3, 7))
    obj.location, obj.rotation_euler, obj.scale = loc, rotation, (size,) * 3
    bevel = obj.modifiers.new("Polished facet edges", "BEVEL")
    bevel.width, bevel.segments = 0.006, 2
    return obj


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


def mineral_fragments(still, material, accent):
    """Small broken points in front of and behind the focused star cluster."""
    rng = random.Random(270 + still)
    sides = (1, 1, -1)
    toward_hero = sides[still - 1]
    for i in range(27):
        t = rng.random()
        x = toward_hero * (0.65 + t * 2.6) + rng.uniform(-0.21, 0.21)
        y = rng.uniform(0.70, 5.0)
        z = -1.45 + 0.65 * t + 0.27 * math.sin(t * 8) + rng.uniform(-0.22, 0.22)
        size = rng.uniform(0.035, 0.12)
        obj = crystal("Drifting quartz fragment", (x, y, z), size,
                      tuple(rng.uniform(-1.0, 1.0) for _ in range(3)), material, accent)
        obj.scale.x *= rng.uniform(0.44, 0.82)
        obj.scale.z *= rng.uniform(1.0, 1.9)
    for i in range(8):
        x = toward_hero * rng.uniform(0.76, 2.9)
        z = rng.uniform(-1.82, -1.40)
        size = rng.uniform(0.036, 0.093)
        crystal("Near glittering chip", (x, rng.uniform(-1.45, -0.42), z), size,
                tuple(rng.uniform(-1.0, 1.0) for _ in range(3)), material, accent)


def dust(rng, center, palette, quiet):
    materials = [kit.emission("Stardust " + color, color, level)
                 for color, level in zip(palette, (6.0, 3.1, 3.7))]
    for i in range(240):
        t = rng.random()
        arm = i % 3
        angle = (0.28, 2.86, 4.75)[arm] + 1.30 * (1 - t)
        radius = 0.12 + t ** 1.5 * (1.45, 2.06, 1.65)[arm]
        scatter = 0.055 + 0.19 * t
        dx = radius * math.cos(angle) + rng.gauss(0, scatter)
        dz = radius * math.sin(angle) * 0.72 + rng.gauss(0, scatter)
        dy = rng.uniform(-0.35, 1.5)
        dot = rng.uniform(0.005, 0.015) * (1.0 if quiet else 1.2)
        kit.uv_sphere("Gathering mote", dot, (center[0] + dx, center[1] + dy, center[2] + dz),
                      rng.choice(materials), 8, 5)


def petal(origin, tilt, angle, radius, layer, phase, material, seam, glints, rng):
    """A cupped petal with an irregular serrated edge and radial folds."""
    verts, faces = [], []
    width_steps, length_steps = 32, 12
    ca, sa = math.cos(angle), math.sin(angle)
    for j in range(length_steps + 1):
        v = j / length_steps
        for i in range(width_steps + 1):
            u = 2 * i / width_steps - 1
            rib = math.sin(14 * u + phase + 3 * v)
            tooth = 0.13 * (abs(math.sin(14 * u + phase)) - 0.5)
            side = u * radius * (0.035 + 0.44 * math.sin(v * 1.73))
            outward = radius * (0.12 + v * 0.89 - 0.16 * u * u * v + v ** 5 * tooth)
            depth = layer + radius * (-0.36 * math.sin(v * 1.95) + 0.21 * u * u * v
                                      + 0.12 * v ** 3 * rib + 0.22 * v ** 6)
            offset = Vector((ca * outward - sa * side,
                             depth + 0.24 * sa * outward + 0.12 * ca * side,
                             sa * outward + ca * side))
            verts.append(origin + tilt @ offset)
    for j in range(length_steps):
        for i in range(width_steps):
            a = j * (width_steps + 1) + i
            b = a + width_steps + 1
            faces.append((a, a + 1, b + 1, b))
    obj = kit.mesh_obj("Fluted carnation petal", verts, faces, material, smooth=True)
    solid = obj.modifiers.new("Crystal thickness", "SOLIDIFY")
    solid.thickness = 0.012
    obj.data.materials.append(seam)
    solid.material_offset_rim = 1
    for v in verts[-width_steps - 1::4]:
        if rng.random() < 0.64:
            kit.uv_sphere("Starlight on petal rim", rng.uniform(0.005, 0.015),
                          (v[0], v[1] - 0.012, v[2]), rng.choice(glints), 8, 5)


def stem(center, rng, material):
    """The star trail under the bloom divides into two leaf shapes."""
    x, y, z = center
    paths = [
        lambda t: (x - 0.32 * t + 0.13 * math.sin(5 * t), y + 0.16, z - 2.02 * t),
        lambda t: (x - 0.13 - 0.93 * t, y + 0.17, z - 1.68 + 0.23 * t + 0.17 * math.sin(math.pi * t)),
        lambda t: (x - 0.12 + 0.79 * t, y + 0.19, z - 1.72 + 0.30 * t + 0.10 * math.sin(math.pi * t)),
    ]
    for path in paths:
        for _ in range(100):
            t = rng.random()
            p = path(t)
            point = [component + rng.gauss(0, 0.019 + 0.027 * math.sin(math.pi * t))
                     for component in p]
            kit.uv_sphere("Stem and leaf stars", rng.uniform(0.004, 0.012), point, material, 8, 5)


def bloom(center, rng, quiet):
    colors = ("#C64C72", "#E8798A", "#A7315D", "#F89B97", "#E46269")
    surfaces = [kit.principled("Rose crystal " + c, c, rough=0.31, metal=0.26, transmission=0.13,
                               emit=c, emit_strength=0.16, noise=0.27, noise_scale=9,
                               bump=0.13, bump_scale=38)
                for c in colors]
    seam = kit.principled("Warm petal edges", "#FBB6A4", rough=0.33, metal=0.26,
                          emit="#FFA289", emit_strength=0.8)
    glints = [kit.emission("Petal star " + c, c, 5) for c in (CREAM, "#FF9B9F", "#FFCD95")]
    tilt = Matrix.Rotation(-0.47 if quiet else 0.14, 3, "Z") @ Matrix.Rotation(0.12, 3, "X")
    for tier, count in enumerate((10, 9, 8, 6, 5)):
        for i in range(count):
            angle = math.tau * (i + 0.40 * tier) / count + rng.uniform(-0.085, 0.085)
            radius = (1.27 - 0.219 * tier) * rng.uniform(0.85, 1.12)
            if quiet:
                radius *= 0.91
            petal(Vector(center), tilt, angle, radius, 0.28 - 0.13 * tier, rng.uniform(0, math.tau),
                  rng.choice(surfaces), seam, glints, rng)
    stem(center, rng, kit.emission("Pale green leaf stars", "#B6D5A2", 1.9))


def taper_haze(mist, scale):
    tree = mist.data.materials[0].node_tree
    volume = tree.nodes.get("Principled Volume")
    coord = tree.nodes.new("ShaderNodeTexCoord")
    distance = tree.nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    distance.inputs[1].default_value = (0.5, 0.5, 0.5)
    tree.links.new(coord.outputs["Generated"], distance.inputs[0])
    fade = tree.nodes.new("ShaderNodeMapRange")
    fade.interpolation_type = "SMOOTHERSTEP"
    fade.inputs["From Min"].default_value = 0.09
    fade.inputs["From Max"].default_value = 0.49
    fade.inputs["To Min"].default_value = volume.inputs["Density"].default_value / scale
    fade.inputs["To Max"].default_value = 0
    tree.links.new(distance.outputs["Value"], fade.inputs[0])
    tree.links.new(fade.outputs["Result"], volume.inputs["Density"])


def words(camera, still, label, lines, loc):
    title_size = (0.60, 0.52, 0.48)[still - 1]
    body_size = 0.315
    for i, (text, size, font) in enumerate([
        (label, title_size, "jost-latin-700-normal.ttf"),
        *((line, body_size, "cormorant-garamond-latin-600-italic.ttf") for line in lines),
    ]):
        z = loc[2] if i == 0 else loc[2] - 0.49 - (i - 1) * 0.30
        material = kit.glow_glass("Cream " + str(i), CREAM, 3.8 if i == 0 else 2.9, 1.5)
        obj = kit.lit_text(text, (loc[0], loc[1], z), size, material, font=font,
                           extrude=size * 0.035, bevel=0, name=text)
        obj.data.resolution_u = 24
        obj.rotation_euler = camera.rotation_euler


def build(scene, still):
    label, lines, text_loc, center, lens = SHOTS[still]
    quiet = still == 3
    rng = random.Random(130 + still)
    sky(scene, quiet)
    cam = kit.camera((0, -9, 0), (0, 0, 0), lens=lens, fstop=(2.2, 2.8, 2.4)[still - 1])
    cam.data.dof.aperture_blades = 9
    bokeh(rng, text_loc[0])
    mist = kit.mist_volume("Lit interstellar dust", (7.1, 4.3, 3.7),
                           (center[0] * 0.48, -0.12, center[2]), 0.056)
    core = Vector(center) + Vector((-0.12, -0.58, 0.06))
    kit.point(core, "#FFD4A0", (90, 112, 41)[still - 1], 0.28, "Carnation heart")
    kit.area((center[0] - 1.3, -2.7, 1.95), center, "#FFD2A4", 145 if quiet else 220, 2.7)
    kit.area((center[0] + 2.5, -0.8, 1.2), center, "#AC9AE8", 155, 2.1, "Violet rim")
    stellar = kit.emission("Hot stellar core", "#FFE0A9", (14, 12, 7)[still - 1])
    rim = kit.emission("Amber core facets", "#FFB670", (5, 4, 2.8)[still - 1])
    heart = crystal("Warm star at the heart", core, (0.19, 0.15, 0.113)[still - 1],
                    (0.18, 0.51, 0.17), stellar, rim)
    heart.scale.z *= 0.85
    accent = ("#EA5A5E", "#364E96", "#9E6AF6")[still - 1]
    dust(rng, center, (CREAM, "#F5A496", accent), quiet)
    rose = quartz("Veined rose quartz", "#AC527E", 0.34)
    champagne = quartz("Champagne crystal", "#D69E7E", 0.42)
    mineral_fragments(still, rose, champagne)
    if still == 1:
        shards = [
            ((1.48, 0, -0.20), 1.12, (0.12, 0.24, -0.28)),
            ((2.79, 0.12, 0.77), 0.41, (0.45, 0.51, -0.36)),
            ((0.06, 0.65, -1.23), 0.36, (-0.22, -0.55, 0.48)),
            ((2.79, -1.25, -1.37), 0.25, (0.32, 0.17, 0.71)),
        ]
    elif still == 2:
        bloom(center, rng, quiet)
        shards = [
            ((2.90, -0.30, 1.13), 0.31, (0.38, 0.28, 0.48)),
            ((-2.57, 0.65, -1.13), 0.35, (-0.28, 0.64, -0.40)),
        ]
    else:
        bloom(center, rng, quiet)
        shards = [
            ((-2.78, -0.30, 1.03), 0.43, (-0.50, 0.18, -0.4)),
            ((0.33, -0.27, -0.96), 0.42, (0.38, -0.33, 0.45)),
            ((2.73, 0.60, -1.24), 0.22, (0.55, 0.31, 0.20)),
        ]
    for i, (loc, size, rotation) in enumerate(shards):
        crystal("Faceted star " + str(i + 1), loc, size, rotation, rose, champagne)
    words(cam, still, label, lines, text_loc)

    # Work in comfortable composition units, then shrink to macro scale for optical bokeh.
    scale = 0.077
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
    taper_haze(mist, scale)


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
