"""Render Song 4's three Blender design stills, then apply post.py bloom.

    "$(python scripts/install-blender.py --check)" -b --python-exit-code 1 \
        --python engine/blender/s04_stills.py -- --out /path/to/render
"""
import argparse
import math
from pathlib import Path
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector, noise
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit

sys.path.insert(0, str(kit.ROOT))
from engine.p3d.words import EXPRESSIONS

WORDS = {word["label"]: word for word in EXPRESSIONS}
CREAM = "#FFE5BA"


def sky(scene, shot):
    world = bpy.data.worlds.new("Rain clearing over the basin")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    link = world.node_tree.links.new
    coord = nodes.new("ShaderNodeTexCoord")
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (1.25, 0.0, 5.8)
    link(coord.outputs["Normal"], stretch.inputs[0])
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    distance.inputs[1].default_value = (-0.34, 0, -0.10)
    link(stretch.outputs["Vector"], distance.inputs[0])
    dawn = nodes.new("ShaderNodeValToRGB")
    ramp = dawn.color_ramp
    ramp.interpolation = "EASE"
    ramp.elements[0].color = ((2.25, 0.94, 0.44, 1) if shot == 3 else
                              (0.72, 0.25, 0.20, 1) if shot == 2 else (0.88, 0.36, 0.27, 1))
    ramp.elements[-1].color = (0.021, 0.028, 0.079, 1)
    ramp.elements.new(0.34).color = (0.31, 0.115, 0.16, 1) if shot == 3 else (0.24, 0.13, 0.21, 1)
    ramp.elements.new(0.68).color = (0.051, 0.048, 0.12, 1)
    link(distance.outputs["Value"], dawn.inputs["Fac"])
    clouds = nodes.new("ShaderNodeTexNoise")
    clouds.inputs["Scale"].default_value = 11.0
    clouds.inputs["Detail"].default_value = 3.0
    shear = nodes.new("ShaderNodeVectorMath")
    shear.operation = "MULTIPLY"
    shear.inputs[1].default_value = (1.1, 1.1, 6.0)
    link(coord.outputs["Normal"], shear.inputs[0])
    link(shear.outputs["Vector"], clouds.inputs["Vector"])
    shade = nodes.new("ShaderNodeMixRGB")
    shade.blend_type = "MULTIPLY"
    shade.inputs[0].default_value = 0.55
    link(dawn.outputs[0], shade.inputs[1])
    link(clouds.outputs["Fac"], shade.inputs[2])
    link(shade.outputs[0], nodes["Background"].inputs["Color"])


def terrain(shot):
    """Layered terrain strips converge on the distant opening in the basin."""
    ridges = ((49, 6.2, "#7C687D"), (35, 4.2, "#635A79"),
              (24, 2.7, "#485368"), (15, 1.65, "#324253")) if shot == 1 else (
        (49, 6.2, "#66516D"), (35, 4.2, "#48405F"), (24, 2.7, "#2E304E"), (15, 1.65, "#21253D"),
    )
    for layer, (depth, height, color) in enumerate(ridges):
        verts = []
        nx, ny = (640, 66) if shot == 1 else (280, 15)
        for j in range(ny):
            v = j / (ny - 1)
            for x in np.linspace(-depth * 1.3, depth * 1.3, nx):
                u = x / depth
                valley = 0.15 + 0.94 * abs(u - 0.26) ** 0.8
                rough = (0.19 * math.sin(11 * u + layer * 1.4) +
                         0.11 * math.sin(23 * u + layer) +
                         0.038 * math.sin(76 * u + v * 2.6) +
                         0.017 * math.sin(147 * u - v * 9))
                y = depth + (v - 0.5) * depth * 0.31 + 0.22 * depth * math.sin(u * 2.4 + layer)
                z = height * max(0.06, valley + rough) * math.sin(math.pi * v) ** 0.78 - 0.1
                if shot == 1:
                    # Folded slopes and small gullies share a continuous height field.
                    shape = Vector((x * 0.13, y * 0.20, layer * 1.73))
                    folded = noise.ridged_multi_fractal(shape, 0.93, 2.05, 4, 1.0, 1.7)
                    grain = noise.fractal(shape * 6.1, 1.15, 2.0, 3)
                    envelope = math.sin(math.pi * v) ** 0.65
                    z += height * envelope * (0.098 * (folded - 0.84) + 0.078 * grain)
                verts.append((x, y, z))
        faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
                 for j in range(ny - 1) for i in range(nx - 1)]
        lit = (0.52 - 0.077 * layer) if shot == 1 else 0.65
        mat = kit.principled("Wet ridgeline", color, rough=0.87, emit=color, emit_strength=lit,
                             noise=0.55, noise_scale=2.8, bump=0.2, bump_scale=4.0)
        nodes = mat.node_tree.nodes
        mix = nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 0.48
        mix.inputs[1].default_value = kit.hex_rgb(color)
        mat.node_tree.links.new(nodes.get("Noise Texture").outputs["Fac"], mix.inputs[2])
        mat.node_tree.links.new(mix.outputs[0], nodes["Principled BSDF"].inputs["Emission Color"])
        kit.mesh_obj("Layered basin slopes", verts, faces, mat, smooth=True)


def water(shot, impacts):
    material = kit.principled("Moving rainwater", "#111933", rough=0.126 if shot == 2 else 0.093,
                              bump=0.095, bump_scale=18)
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    shader = nodes.get("Principled BSDF")
    shader.inputs["IOR"].default_value = 1.333
    shader.inputs["Coat Weight"].default_value = 0.26
    shader.inputs["Coat Roughness"].default_value = 0.115 if shot == 2 else 0.080
    glints = nodes.new("ShaderNodeVertexColor")
    glints.layer_name = "Rain crest light"
    link(glints.outputs["Color"], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = 2.0 if shot != 3 else 0.95

    nx, ny = (750, 650) if shot == 1 else (720, 540)
    extent = (-6.5, 6.5, -4.7, 12) if shot == 1 else (-3.6, 3.6, -3, 6)
    x, y = np.meshgrid(np.linspace(*extent[:2], nx), np.linspace(*extent[2:], ny))
    z = (0.0028 if shot == 1 else 0.0014) * (
        np.sin(19 * y + 2 * np.sin(3 * x)) + 0.37 * np.sin(28 * y - 5 * x) +
        0.51 * np.sin(13 * y - 3 * x + np.sin(7 * x)))
    rgb = np.zeros((*z.shape, 3), dtype=np.float32)
    for cx, cy, radius, height, wavelength, color, intensity in impacts:
        dx, dy = x - cx, y - cy
        angle = np.arctan2(dy, dx)
        r = np.hypot(dx, dy) * (1 + 0.011 * np.sin(5 * angle) + 0.009 * np.cos(9 * angle))
        offset = r - radius
        wave = np.cos(math.tau * offset / wavelength)
        envelope = np.exp(-(offset / (1.95 * wavelength)) ** 2)
        z += height * wave * envelope
        if intensity:
            spark = (0.39 + 0.36 * np.sin(6 * angle + cx) ** 2 +
                     0.24 * np.sin(25 * angle + cy) ** 6)
            crest = np.maximum(wave, 0) ** 7 * envelope * spark * intensity
            rgb += crest[..., None] * np.asarray(kit.hex_rgb(color)[:3])
    z *= np.clip((extent[1] - abs(x)) * 6, 0, 1) * np.clip((extent[3] - y) * 5, 0, 1)
    grid = np.arange(nx * ny).reshape(ny, nx)
    faces = np.stack((grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]), axis=-1)
    lake = kit.mesh_obj("Displaced water and rain wave fronts",
                        np.column_stack((x.ravel(), y.ravel(), z.ravel())).tolist(),
                        faces.reshape(-1, 4).tolist(), material, smooth=True)
    colors = lake.data.color_attributes.new(name="Rain crest light", type="FLOAT_COLOR", domain="POINT")
    rgba = np.ones((nx * ny, 4), dtype=np.float32)
    rgba[:, :3] = rgb.reshape(-1, 3)
    colors.data.foreach_set("color", rgba.ravel())
    left, right, bottom, top = extent
    for name, coords in (
        ("Far lake", [(-75, top, 0), (75, top, 0), (75, 60, 0), (-75, 60, 0)]),
        ("Left lake", [(-75, bottom, 0), (left, bottom, 0), (left, top, 0), (-75, top, 0)]),
        ("Right lake", [(right, bottom, 0), (75, bottom, 0), (75, top, 0), (right, top, 0)]),
    ):
        kit.mesh_obj(name, coords, [(0, 1, 2, 3)], material)


def shoreline(rng):
    stone = kit.principled("Rain-polished slate", "#31324A", rough=0.28,
                           noise=0.78, noise_scale=4.3, bump=0.38, bump_scale=17.0)
    for side in (-1, 1):
        for i in range(30):
            y = rng.uniform(-3.4, 11.0)
            x = side * (2.45 + 0.31 * (y + 0.3) + rng.uniform(0.0, 1.6))
            r = rng.uniform(0.16, 0.70) * (1 + 0.035 * (y + 4))
            loc = (x, y, -0.11)
            obj = kit.uv_sphere("Fractured wet slate at the edge of the basin", r, loc,
                                stone, seg=35, rings=19)
            for vertex in obj.data.vertices:
                a, b, c = vertex.co / r
                fac = 1 + 0.12 * math.sin(a * 9 + b * 5) + 0.09 * math.sin(b * 12 + c * 7)
                vertex.co *= fac
            obj.scale = (rng.uniform(0.9, 1.8), rng.uniform(0.75, 1.6), rng.uniform(0.35, 0.80))
            obj.rotation_euler.z = rng.uniform(0, math.tau)


def visible_type(camera, shot):
    rotation = camera.rotation_euler.to_quaternion()
    depth = camera.data.dof.focus_distance
    if shot == 1:
        apology = WORDS["Apology"]["lines"][0].lstrip("“")
        mat = kit.glow_glass("Condensed dawn light in the rain", "#FFEBCB", 3.8, 1.65)
        obj = kit.lit_text(apology, camera.location + rotation @ Vector((-1.02, 0.55, -depth)),
                           0.67, mat, font="cormorant-garamond-latin-600-italic.ttf",
                           extrude=0.006, bevel=0, name="Apology caught in fog")
        obj.rotation_euler = camera.rotation_euler
        keep_clear = (0.14, 0.62, 0.50, 0.75)
    elif shot == 2:
        answer = WORDS["Inclusiveness"]["lines"][0].split(".")[0].lstrip("“") + "."
        mat = kit.principled("Pearl light grazing the water", "#DBEEE3", rough=0.23,
                             metal=0.31, transmission=0.18, emit="#FFEBD3", emit_strength=1.9,
                             bump=0.18, bump_scale=43)
        answer_obj = kit.lit_text(answer, (-0.15, 0.86, 0.079), 0.350, mat,
                                  font="cormorant-garamond-latin-700-italic.ttf", spacing=1.04,
                                  extrude=0.004, bevel=0, name="The answer written on water")
        answer_obj.rotation_euler.x = math.radians(22)
        bpy.context.view_layer.objects.active = answer_obj
        answer_obj.select_set(True)
        bpy.ops.object.convert(target="MESH")
        for vertex in answer_obj.data.vertices:
            x = vertex.co.x
            vertex.co.y += 0.082 * x * x
            vertex.co.z += 0.004 * math.sin(31 * x + 12 * vertex.co.y)
        answer_obj.select_set(False)
        keep_clear = (0.24, 0.65, 0.47, 0.80)
    else:
        mat = kit.principled("Light caught in translucent water lettering", "#C2DDFF",
                             rough=0.12, transmission=0.31, emit="#DCEEFF", emit_strength=1.52)
        obj = kit.lit_text(WORDS["Concession"]["label"], (0.17, 0.04, 0.222), 0.073, mat,
                           font="jost-latin-400-normal.ttf", spacing=1.42,
                           extrude=0.005, bevel=0, name="Concession caught in dawn light")
        kit.face_camera(obj, camera.location)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.convert(target="MESH")
        for vertex in obj.data.vertices:
            vertex.co.y += 0.18 * vertex.co.x ** 2
        obj.select_set(False)
        keep_clear = (0.30, 0.95, 0.43, 0.87)
    return keep_clear


def atmosphere(scene, camera, shot, bounds, rng, liquid):
    cream = kit.emission("Rain catching first light", CREAM, 4.0)
    dim = kit.emission("Cold rain glints", "#91A9F1", 0.40)
    warm_rain = kit.emission("Rain backlit by dawn", "#EAD2D5", 0.76)
    for i in range((530, 75, 42)[shot - 1]):
        if shot == 1:
            pos = Vector((rng.uniform(-5.6, 5.6), rng.uniform(-3.1, 13.0), rng.uniform(0.18, 3.1)))
            size = rng.uniform(0.0017, 0.0092)
        else:
            pos = Vector((rng.uniform(-1.7, 1.7), rng.uniform(-1.0, 5.0), rng.uniform(0.02, 0.73)))
            size = rng.uniform(0.002, 0.010)
        uv = world_to_camera_view(scene, camera, pos)
        xmin, xmax, ymin, ymax = bounds
        if xmin - 0.035 < uv.x < xmax + 0.035 and ymin - 0.035 < uv.y < ymax + 0.035:
            continue
        if shot == 1:
            mat = warm_rain if pos.x > -0.5 and i % 3 == 0 else dim
        else:
            mat = cream if i % 7 == 0 else liquid
        ob = kit.uv_sphere("Rain glint at depth", size, pos, mat, seg=10, rings=6)
        if mat != cream:
            ob.scale.z = rng.uniform(6.0, 13.6) if shot == 1 else rng.uniform(1.0, 2.6)
            ob.rotation_euler.y = -0.23 if shot == 1 else -0.15


def splash(center, radius, height, mat, rng):
    """A thin water sheet with an irregular rim and falling spray."""
    x, y = center
    sides = 72
    verts = []
    for i in range(sides):
        a = math.tau * i / sides
        peak = ((1 + math.cos(11 * a + 0.65 * math.sin(4 * a))) * 0.5) ** 5
        for ring_r, z in ((0.62, -0.004), (0.70, 0.014), (0.83, height * 0.4),
                          (1.0, height * (0.52 + 0.48 * peak) * (0.87 + 0.13 * math.sin(3 * a + 0.6)))):
            r = radius * ring_r * (1 + 0.07 * math.sin(5 * a))
            verts.append((x + r * math.cos(a), y + r * math.sin(a), z))
    faces = [(4 * i + j, 4 * ((i + 1) % sides) + j, 4 * ((i + 1) % sides) + j + 1, 4 * i + j + 1)
             for i in range(sides) for j in range(3)]
    crown = kit.mesh_obj("Water sheet at the impact point", verts, faces, mat, smooth=True)
    crown.modifiers.new("Water film thickness", "SOLIDIFY").thickness = 0.0018
    for _ in range(17):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(0.32, 1.52) * radius
        bead = kit.uv_sphere("Detached impact spray", rng.uniform(0.0023, 0.0074),
                             (x + r * math.cos(a), y + r * math.sin(a),
                              rng.uniform(0.55, 2.6) * height), mat, seg=16, rings=8)
        bead.scale.z = rng.uniform(0.8, 1.36)


def build(shot, samples, percent):
    rng = random.Random(410 + shot)
    scene = kit.reset()
    kit.render_setup(scene, samples=samples, bounces=5)
    scene.render.resolution_percentage = percent
    scene.cycles.adaptive_threshold = 0.055
    scene.cycles.blur_glossy = 0.28
    sky(scene, shot)
    terrain(shot)
    liquid = kit.principled("Translucent rain", "#D7E7FF", rough=0.068, transmission=0.84)
    gold = WORDS["Apology"]["color"]
    green = WORDS["Inclusiveness"]["color"]
    blue = WORDS["Concession"]["color"]
    if shot == 1:
        camera = kit.camera((0, -4.55, 2.08), (0, 4.0, 0.50), lens=30, fstop=3.2, focus=6.8)
        shoreline(rng)
        impacts = [(-1.10, 0.33, 0.63, 0.018, 0.18, gold, 0.23),
                   (1.84, 1.50, 0.75, 0.024, 0.19, "#8DABE0", 0.16),
                   (0.25, 3.8, 0.94, 0.018, 0.23, "#7E94D3", 0.10)]
        ambient_range = (-4.3, 4.4, -2.3, 10.3)
        kit.area((-2.9, 6.2, 4.4), (-0.6, 1.0, 0), "#C3C6EA", 350, 5.8, "Cool rain opening")
        dawn = kit.area((5.2, 12, 3.2), (0.4, 1.3, 0), "#FFCEAB", 430, 5.8, "Reflection of first light")
        dawn.data.shape = "DISK"
        kit.sun((-0.71, -0.55, -0.27), "#F2D3CD", 0.51, 18, "Dawn grazing the ridges")
        mist = kit.mist_volume("Rain mist suspended over the basin", (34, 42, 2.5),
                               (0, 18, 1.04), density=0.12, color=kit.hex_rgb("#D0C6E0"))
        volume_mat = mist.data.materials[0]
        nodes = volume_mat.node_tree.nodes
        link = volume_mat.node_tree.links.new
        coords = nodes.new("ShaderNodeTexCoord")
        streak = nodes.new("ShaderNodeVectorMath")
        streak.operation = "MULTIPLY"
        streak.inputs[1].default_value = (1.4, 2.1, 4.8)
        link(coords.outputs["Generated"], streak.inputs[0])
        mist_noise = nodes.new("ShaderNodeTexNoise")
        mist_noise.inputs["Scale"].default_value = 3.6
        link(streak.outputs["Vector"], mist_noise.inputs["Vector"])
        density = nodes.new("ShaderNodeMapRange")
        density.inputs["From Min"].default_value = 0.34
        density.inputs["From Max"].default_value = 0.74
        density.inputs["To Min"].default_value = 0.027
        density.inputs["To Max"].default_value = 0.145
        link(mist_noise.outputs["Fac"], density.inputs["Value"])
        link(density.outputs["Result"], nodes.get("Principled Volume").inputs["Density"])
    elif shot == 2:
        camera = kit.camera((0.08, -2.65, 1.62), (0, 0.43, 0.10), lens=40, fstop=2.8, focus=3.54)
        impacts = [(-0.65, 0.13, 0.69, 0.013, 0.105, gold, 0),
                   (0.61, 0.25, 0.58, 0.014, 0.103, green, 0),
                   (-0.02, 0.29, 0.22, 0.008, 0.064, CREAM, 0),
                   (0.53, 1.51, 0.34, 0.0061, 0.076, CREAM, 0.038),
                   (-0.81, 1.93, 0.29, 0.0070, 0.079, "#A2B1EB", 0.10)]
        ambient_range = (-2.75, 2.75, -1.6, 5.0)
        splash((-0.65, 0.13), 0.075, 0.085, liquid, rng)
        splash((0.61, 0.25), 0.065, 0.070, liquid, rng)
        kit.point((-0.03, 0.22, 0.13), CREAM, 5.0, 0.14, "Light where the rings touch")
        warm = kit.area((-0.94, 1.84, 1.11), (-0.52, 0.22, 0), "#FFE1AE", 24, 1.40,
                        "Soft gold reflected by the first ring")
        warm.data.shape = "DISK"
        response = kit.area((1.01, 2.35, 1.41), (0.55, 0.29, 0), "#D5EDD8", 33, 1.58,
                            "Soft sage reflected by the answering ring")
        response.data.shape = "DISK"
        kit.area((0.14, 3.68, 2.01), (0, 0, 0), "#F9D1C7", 42, 2.55, "Dawn through rain")
        kit.mist_volume("Mist over the answering rings", (12, 12, 0.35), (0, 4.5, 0.18),
                        density=0.12, color=kit.hex_rgb("#C0B4D2"))
    else:
        camera = kit.camera((-0.055, -1.35, 0.245), (0, 0.2, 0.15), lens=52, fstop=2.35, focus=1.30)
        impacts = [(-0.29, -0.07, 0.19, 0.0082, 0.051, blue, 0.17),
                   (0.01, 0.63, 0.48, 0.0039, 0.075, CREAM, 0.14),
                   (0.22, 1.16, 0.73, 0.0021, 0.10, CREAM, 0.071)]
        ambient_range = (-2.3, 2.3, -1.25, 5.2)
        splash((-0.29, -0.07), 0.068, 0.062, liquid, rng)
        drop = kit.uv_sphere("Last falling raindrop", 0.031, (-0.292, -0.083, 0.145), liquid,
                             seg=64, rings=32)
        drop.scale.z = 0.93
        light = kit.area((0.54, 2.7, 0.69), (-0.10, 0, 0), "#FFBD87", 30, 1.16, "First light on the lake")
        light.data.shape = "DISK"
        kit.area((-1.1, 0.09, 0.56), (-0.3, 0, 0.11), "#ADB7FF", 15, 0.72, "Cool edge in the drop")
        kit.mist_volume("Thinning dawn mist", (12, 16, 0.24), (0, 8, 0.125),
                        density=0.095, color=kit.hex_rgb("#DFC1CA"))
    for _ in range((104, 23, 13)[shot - 1]):
        bounds = ambient_range
        scale = 2 if shot == 1 else 1
        impacts.append((rng.uniform(*bounds[:2]), rng.uniform(*bounds[2:]),
                        rng.uniform(0.07, 0.25) * scale, rng.uniform(0.0014, 0.0058) * scale,
                        rng.uniform(0.046, 0.09) * scale, "#A2B1EB",
                        rng.uniform(0, 0.028) if shot != 3 else 0))
    water(shot, impacts)
    bpy.context.view_layer.update()
    text_bounds = visible_type(camera, shot)
    atmosphere(scene, camera, shot, text_bounds, rng, liquid)
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--shot", type=int, choices=(1, 2, 3))
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--percent", type=int, default=100)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.out.mkdir(parents=True, exist_ok=True)
    for shot in ([args.shot] if args.shot else (1, 2, 3)):
        scene = build(shot, args.samples, args.percent)
        scene.render.filepath = str(args.out.resolve() / f"still-{shot}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
