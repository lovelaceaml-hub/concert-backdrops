"""Render Song 5's 1,800-frame sunrise sample, or a contiguous shard.

blender -b -P engine/blender/s05_sample.py -- --out work/sample --start 0 --end 30
Frame indices are zero-based and the end is exclusive.
"""
import argparse
import json
import math
import random
import sys
import tempfile
import time
from pathlib import Path

import bpy
import numpy as np
import openvdb
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit
import s05_stills as stills


FPS = 60
FRAME_COUNT = 1800
SOURCE_START = 121.40
REVEAL = 133.94 - SOURCE_START
CREST = 140.53 - SOURCE_START
PLAN = kit.ROOT / "project-docs/concert-bible/songs/s05-plan.json"
PALETTE = ("#EA5A5E", "#EE62A6", "#9E6AF6", "#364E96", "#F2B25E",
           "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#FFD399")

# Frame indices from the concert recording’s Status/Sync export, rounded to 60 fps.
BEAT_FRAMES = (
    0, 37, 76, 114, 151, 190, 228, 265, 302, 340, 378, 414, 451, 488, 526, 563, 601, 640,
    677, 714, 752, 790, 827, 865, 902, 938, 976, 1014, 1051, 1090, 1127, 1165, 1202, 1240,
    1278, 1314, 1352, 1390, 1427, 1464, 1502, 1540, 1577, 1614, 1651, 1688, 1726, 1762,
)

ORCHESTRA_HIT_FRAMES = (
    39, 76, 153, 228, 266, 433, 452, 565, 604, 677, 735, 758, 975, 1035, 1091, 1128, 1203,
    1277, 1334, 1428, 1652,
)

VOCAL_HIT_FRAMES = (
    305, 562, 680, 845, 976, 1429,
)


def ease(a, b, t):
    u = max(0.0, min(1.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def volume_for_bank(path, banks, seed):
    """Bake sparse density and optical-depth lighting, then move the volume in 3D."""
    rng = np.random.default_rng(seed)
    fields = [stills.cloud_field(location, size, rng) for location, size in banks]
    origin = np.min([first for first, _ in fields], axis=0)
    end = np.max([first + field.shape for first, field in fields], axis=0)
    density = np.zeros(end - origin, dtype=np.float32)
    for first, field in fields:
        window = tuple(slice(offset, offset + length)
                       for offset, length in zip(first - origin, field.shape))
        density[window] += field
    grids = []
    for name, field in (("density", density), ("cloud_fill", stills.optical_fill(density, 0))):
        grid = openvdb.FloatGrid()
        grid.name = name
        grid.transform = openvdb.createLinearTransform(voxelSize=stills.VOXEL_SIZE)
        grid.copyFromArray(field, tuple(int(n) for n in origin), tolerance=.013)
        grids.append(grid)
    openvdb.write(str(path), grids=grids)
    data = bpy.data.volumes.new(path.stem)
    data.filepath = str(path)
    data.render.step_size = .13

    material = bpy.data.materials.new(path.stem)
    tree, out = kit._nodes(material)
    rho = tree.nodes.new("ShaderNodeAttribute")
    rho.attribute_name = "density"
    attenuation = tree.nodes.new("ShaderNodeVolumeAbsorption")
    attenuation.inputs["Color"].default_value = (.82, .79, .89, 1)
    tree.links.new(rho.outputs["Fac"], attenuation.inputs["Density"])
    field = tree.nodes.new("ShaderNodeAttribute")
    field.attribute_name = "cloud_fill"
    light = tree.nodes.new("ShaderNodeEmission")
    light.inputs["Color"].default_value = (.92, .78, .91, 1)
    boost = tree.nodes.new("ShaderNodeMath")
    boost.operation = "MULTIPLY"
    tree.links.new(field.outputs["Fac"], boost.inputs[0])
    tree.links.new(boost.outputs[0], light.inputs["Strength"])
    add = tree.nodes.new("ShaderNodeAddShader")
    tree.links.new(attenuation.outputs[0], add.inputs[0])
    tree.links.new(light.outputs[0], add.inputs[1])
    tree.links.new(add.outputs[0], out.inputs["Volume"])
    data.materials.append(material)
    return kit.link(bpy.data.objects.new(data.name, data)), boost.inputs[1], light.inputs["Color"]


def cloud_banks(folder):
    banks = []
    for side in (-1, 1):
        rng = random.Random(501 + side)
        bases = []
        for row in range(7):
            y = row * 2.65 - .3
            x = side * (2.4 + .14 * row + rng.uniform(-.26, .26))
            z = rng.uniform(.12, .60)
            bases.append(((x, y, z), (3.6 + row * .34, 4.1, 1.5 + rng.random())))
        geometry = bases + stills.billows(bases, side + 1)
        banks.append(volume_for_bank(folder / f"Cloud bank {side}.vdb", geometry, 415 + side))
    rng = random.Random(881)
    far = [((x * 4.9, y * 5.5 + 19, rng.uniform(-.69, -.13)),
            (rng.uniform(4.2, 7.8), 6.3, rng.uniform(.85, 2.55)))
           for x in range(-3, 4) for y in range(5)]
    far.extend([((rng.uniform(-2, 2), y * 2.7 - 3.2, -1.12 - .028*y),
                 (rng.uniform(5.1, 7.8), 4.9, rng.uniform(.77, 1.15)))
                for y in range(10)])
    banks.append(volume_for_bank(folder / "Cloud horizon.vdb", far + stills.billows(far, 0), 884))
    return banks


def glow(name, rgb, strength):
    material = kit.emission(name, rgb, strength)
    material.cycles.emission_sampling = "NONE"
    return material


def petal_mesh(name, material):
    """A double-sided, curled petal with a tapered root and scalloped lip."""
    verts, faces = [], []
    for row in range(9):
        v = row / 8
        for col in range(13):
            u = col / 6 - 1
            width = .04 + .45 * math.sin(v * 2.32) ** 1.2
            verts.append((u * width, v - .38 - .10 * u*u*v,
                          .24 * u*u*v + .14 * v*v + .045 * math.sin(u * 9) * v**3))
            if row and col:
                i = row * 13 + col
                faces.append((i - 14, i - 13, i, i - 1))
    obj = kit.mesh_obj(name, verts, faces, material, smooth=True)
    obj.hide_render = True
    return obj


def clone(source, label):
    result = bpy.data.objects.new(label, source.data)
    return kit.link(result)


def heart_point(angle):
    return Vector((math.sin(angle)**3,
                   (13 * math.cos(angle) - 5 * math.cos(2 * angle)
                    - 2 * math.cos(3 * angle) - math.cos(4 * angle)) / 17,
                   .17 * math.sin(angle * 2)))


def particles():
    rng = random.Random(508)
    petals = [petal_mesh(color, glow("Backlit petal", color, .95 + i * .22))
              for i, color in enumerate(("#DC506F", "#F497B0", "#FFD184"))]
    sparks = [kit.uv_sphere("Glitter prototype", 1, (0, 0, 0), glow(color, color, 3.7), 8, 5)
              for color in PALETTE]
    for source in sparks:
        source.hide_render = True
    result = []
    for i in range(530):
        is_petal = i < 108
        prototype = petals[i % 3] if is_petal else sparks[i % len(sparks)]
        obj = clone(prototype, "Blessing petal" if is_petal else "Airborne glint")
        start = Vector((rng.uniform(-7, 7), rng.uniform(-3.6, 19), rng.uniform(.8, 6.5)))
        phase = rng.uniform(0, math.tau)
        scale = rng.uniform(.064, .209) if is_petal else rng.uniform(.006, .025)
        result.append((obj, start, phase, scale, is_petal))
    return result


def path_curve(name, points, radius, material, closed=False):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, coordinate in zip(spline.points, points):
        point.co = (*coordinate, 1)
    spline.use_cyclic_u = closed
    curve.materials.append(material)
    return kit.link(bpy.data.objects.new(name, curve))


def globe_of_light():
    root = kit.link(bpy.data.objects.new("Earth held in light", None))
    mat = glow("Globe light", "#9FCFFB", 1.55)
    for index in range(5):
        h = (index - 2) * .19
        radial = math.sqrt(.58**2 - h*h)
        orbit = path_curve("Earth latitude", [
            (radial * math.cos(a), h, radial * math.sin(a))
            for a in np.linspace(0, math.tau, 65, endpoint=False)], .006, mat, True)
        orbit.parent = root
    for index in range(8):
        angle = index * math.pi / 8
        orbit = path_curve("Earth longitude", [
            (.58 * math.sin(a) * math.cos(angle), .58 * math.cos(a),
             .58 * math.sin(a) * math.sin(angle))
            for a in np.linspace(0, math.tau, 65, endpoint=False)], .006, mat, True)
        orbit.parent = root
    return root


def expressions():
    titles = [
        ("Consideration", "jost-latin-500-normal.ttf", .234, 2.0, 3.6, 8.4, 9.72),
        ("Can I give you a hand with anything?", "cormorant-garamond-latin-600-italic.ttf",
         .142, REVEAL, 14.15, 18.40, 19.6),
        ("Notice who might need help", "jost-latin-400-normal.ttf", .149, 19.9, 21.0, 26.2, 27.5),
    ]
    result = []
    for body, font, size, start, ready, leave, gone in titles:
        mat = stills.type_material(body, "#FFCB9A", 2.1, 40, streak=True)
        obj = kit.lit_text(body, (0, 0, 0), size, mat, font=font, bevel=0, extrude=.003)
        tree = mat.node_tree
        output = tree.nodes.get("Material Output")
        surface = output.inputs["Surface"].links[0].from_socket
        transparency = tree.nodes.new("ShaderNodeBsdfTransparent")
        blend = tree.nodes.new("ShaderNodeMixShader")
        tree.links.new(transparency.outputs[0], blend.inputs[1])
        tree.links.new(surface, blend.inputs[2])
        tree.links.new(blend.outputs[0], output.inputs["Surface"])
        result.append((obj, blend.inputs[0], start, ready, leave, gone))
    return result


def speech_bubbles(korean_font):
    words = [("Gracias", None), ("Merci", None), ("고마워요", korean_font),
             ("Cheer up!", None), ("Thank you", None)]
    result = []
    for i, (word, font) in enumerate(words):
        if word == "고마워요" and not font:
            continue
        mat = glow("Bubble light", PALETTE[(i * 2 + 1) % len(PALETTE)], 3.0)
        ring = []
        for point in range(95):
            a = math.tau * point / 95
            x, z = .58 * math.cos(a), .24 * math.sin(a)
            if 4.25 < a < 4.65:
                z -= .14 * math.sin((a - 4.25) / .40 * math.pi)
            ring.append((x, z, .055 * math.cos(a)))
        bubble = path_curve("Speech bubble", ring, .012, mat, True)
        text = kit.lit_text(word, (0, 0, .06), .16, glow("Kind words", "#FFF1CC", 2.2),
                            font=font or "jost-latin-500-normal.ttf", bevel=0, extrude=.002)
        text.parent = bubble
        result.append(bubble)
    return result


def sun_rays(sc, location):
    # Animated spotlights aimed into a thin three-dimensional mist volume.
    haze = kit.mist_volume("Cloud valley haze", (30, 29, 11), (0, 10, 1),
                           density=.0022, color=(1, .88, .71, 1))
    beams = []
    rays = []
    for index in range(3):
        lamp = bpy.data.lights.new("Grazing sun shaft", "SPOT")
        lamp.color = (.99, .53, .175)
        lamp.spot_size = .05 + index * .02
        lamp.spot_blend = .68
        lamp.shadow_soft_size = .06
        obj = kit.link(bpy.data.objects.new(lamp.name, lamp))
        obj.location = location
        aim = Vector((.4 + index * 1.45, 1.4, .2 + index * .56))
        rays.append((aim, lamp.spot_size, 0, .21 + index * .02))
        beams.append(obj)
    stills.add_shaft_scattering(haze.data.materials[0], location, rays)
    tree = haze.data.materials[0].node_tree
    volume = tree.nodes.get("Principled Volume")
    source = volume.inputs["Emission Strength"].links[0].from_socket
    gate = tree.nodes.new("ShaderNodeMath")
    gate.operation = "MULTIPLY"
    tree.links.new(source, gate.inputs[0])
    tree.links.new(gate.outputs[0], volume.inputs["Emission Strength"])
    return beams, gate.inputs[1]


def animate(t, cam, banks, particles_, titles, bubbles, globe, light, sun_disk, beams, gate, halo, beats, loudness):
    reveal = ease(REVEAL, REVEAL + 1.55, t)
    spread = ease(17.6, 23.8, t)
    drift = ease(0, REVEAL, t) - .65 * spread
    beat = max((math.exp(-4.7 * (t-b)) for b in beats if b <= t < b+.9), default=0)
    level = np.interp(t + SOURCE_START, loudness[:, 0], loudness[:, 1])
    grid = max((math.exp(-9*(t-f/FPS)) for f in BEAT_FRAMES if 0 <= t-f/FPS < .32), default=0)
    orchestra = max((math.exp(-8*(t-f/FPS)) for f in ORCHESTRA_HIT_FRAMES if 0 <= t-f/FPS < .3), default=0)
    vocal = max((math.exp(-5*(t-f/FPS)) for f in VOCAL_HIT_FRAMES if 0 <= t-f/FPS < .45), default=0)
    glow_amount = .09 * beat + .12 * level + .033 * grid + .033 * orchestra
    for i, (bank, energy, tint) in enumerate(banks):
        bank.location.x = (i * 2 - 1) * .57 * drift if i < 2 else 0
        bank.location.y = .085 * t * (1 if i == 2 else -.5)
        energy.default_value = .62 + .50 * reveal + glow_amount * reveal
        tint.default_value = (.81 + .19 * reveal, .77 + .13 * reveal, 1 - .18 * reveal, 1)

    cam.location = (.19 * math.sin(t * .11), -5.2 + 6.4 * ease(0, 30, t),
                    1.51 + 1.31 * ease(REVEAL - 2, 18, t))
    target = Vector((.18 + .36 * spread, 14.5 + .17 * t, 1.98 + .38 * spread))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    orientation = cam.rotation_euler.to_quaternion()

    halo.default_value = .22 + .78 * reveal
    light.data.energy = .24 + 3.2 * reveal
    sun_disk.hide_render = t < REVEAL
    sun_disk.scale = (max(.001, reveal),) * 3
    gate.default_value = reveal * (.68 + glow_amount)
    for i, beam in enumerate(beams):
        aim = Vector((.4 + i*1.45 + .70*spread, 1.4 + .11*t, .2 + i*.56))
        beam.rotation_euler = (aim - beam.location).to_track_quat("-Z", "Y").to_euler()
        beam.data.energy = 2150 * reveal * (1 + glow_amount) / (1 + i*.22)

    center = Vector((1.65, 12.1, 2.62))
    form = ease(CREST - 3.7, CREST + .25, t)
    release = ease(24.0, 30.0, t)
    for i, (obj, original, phase, size, is_petal) in enumerate(particles_):
        flow = original + Vector((.26 * math.sin(t*.37 + phase) + .030*t,
                                  .17*t,
                                  .13*math.cos(t*.50 + phase) - .027*t))
        if i < 300:
            shape = heart_point(math.tau * (i % 108) / 108 + .022*t)
            radius = (1.67 if i < 108 else 1.48) + .12*math.sin(phase)
            outline = center + Vector((shape.x*radius, shape.z + .15*math.sin(phase), shape.y*radius))
            flow = flow.lerp(outline, form * (1 - .82*release))
        obj.location = flow
        obj.rotation_euler = (.60 * t + phase, .34 * t + phase, .31 * t + phase)
        pulse = .67 + .27*math.sin(2.6*t + phase) ** 2 + .43*beat + .15*vocal
        pulse += .36 * math.exp(-((t - CREST) / .71)**2)
        visible = (.02 + .98*reveal) if is_petal else (.36 + .64 * reveal)
        obj.scale = (max(.0001, size * pulse * visible),) * 3

    globe.location = center
    globe.rotation_euler = (.08, 0, .12*t)
    globe.hide_render = form < .65
    globe.scale = (max(.0001, form * (1 - .65 * release)),) * 3
    for obj, strength, start, ready, leave, gone in titles:
        amount = ease(start, ready, t) * (1 - ease(leave, gone, t))
        obj.hide_render = not amount
        obj.location = stills.in_view(cam, .02, .83 + .10*(1-amount), 4.65)
        obj.rotation_euler = orientation.to_euler()
        obj.scale = (.9 + .1 * amount,) * 3
        strength.default_value = amount
    for i, bubble in enumerate(bubbles):
        u = ease(21.5 + i * .68, 26.4 + i*.51, t)
        bubble.hide_render = u == 0
        for child in bubble.children:
            child.hide_render = u == 0
        bubble.location = (-4.6 + i * 2.14 + .54*u, 11.1 + (i % 2) * 2.35 + 3.1*u,
                           2.2 + (i % 3)*.49 + .49*u)
        bubble.rotation_euler = orientation.to_euler()
        bubble.scale = (max(.001, .81*u),) * 3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--end", type=int, default=FRAME_COUNT)
    parser.add_argument("--samples", type=int, default=2)
    parser.add_argument("--scale", type=float, default=1)
    parser.add_argument("--frames", type=int, nargs="+")
    parser.add_argument("--resume", action="store_true", help="Skip completed frames in this output directory")
    parser.add_argument("--korean-font", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    frames = args.frames if args.frames is not None else range(args.start, args.end)
    if not frames or min(frames) < 0 or max(frames) >= FRAME_COUNT:
        parser.error("Render frames must be inside the 30-second sample")
    args.out.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    plan = json.loads(PLAN.read_text())
    beats = [b - SOURCE_START for b in plan["downbeats"]]
    loudness = np.array(plan["loudness"])
    # A coarser grid for the moving scene keeps the sparse banks small enough for CPU shards.
    stills.VOXEL_SIZE = .095
    sc = kit.reset()
    kit.render_setup(sc, int(1920*args.scale), int(1080*args.scale), args.samples)
    sc.cycles.adaptive_threshold = .10
    sc.cycles.adaptive_min_samples = min(8, args.samples)
    sc.cycles.volume_bounces = 0
    sc.cycles.volume_biased = True
    sc.cycles.volume_step_rate = 10
    sc.cycles.denoising_input_passes = "RGB_ALBEDO"
    sc.render.fps = FPS
    sc.render.image_settings.color_depth = "8"
    cam = kit.camera((0, -5, 1.5), (0, 15, 2.2), lens=38, fstop=7.1, focus=5.2)
    sun = (-4.1, 24, 4.4)
    stills.dawn_sky(sc, cam.location, sun, 1)
    halo = next(node.inputs[0] for node in sc.world.node_tree.nodes if node.type == "MIX_RGB")
    light = kit.sun((.46, -.88, -.33), "#FFE2BA", 2, .7, "Dawn sunlight")
    sun_disk = kit.uv_sphere("Sun beyond the gap", .95, sun, glow("Sun disc", "#FFD99E", 6), 32, 16)
    sun_disk.visible_shadow = False
    beams, gate = sun_rays(sc, sun)
    particles_ = particles()
    titles = expressions()
    bubbles = speech_bubbles(args.korean_font)
    globe = globe_of_light()
    with tempfile.TemporaryDirectory(prefix="s05-sample-") as directory:
        banks = cloud_banks(Path(directory))
        rendered = 0
        for frame in frames:
            path = (args.out / f"frame-{frame:04d}.png").resolve()
            if args.resume and path.is_file():
                continue
            sc.frame_set(frame + 1)
            animate(frame/FPS, cam, banks, particles_, titles, bubbles, globe,
                    light, sun_disk, beams, gate, halo, beats, loudness)
            temporary_frame = path.with_suffix(".pending.png")
            sc.render.filepath = str(temporary_frame)
            bpy.ops.render.render(write_still=True)
            temporary_frame.replace(path)
            rendered += 1
    elapsed = time.perf_counter() - started
    (args.out / "timing.json").write_text(json.dumps({"frames": rendered, "seconds": elapsed}) + "\n")
    print(f"Rendered {rendered} distinct Cycles frames in {elapsed:.1f} seconds", flush=True)


if __name__ == "__main__":
    main()
