"""Render one Song 5 design still with headless Blender, then run post.py for bloom.

blender -b -P engine/blender/s05_stills.py -- --still 1 --out still-1.png
"""
import argparse
import math
import random
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np
import openvdb
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit

VOXEL_SIZE = 0.065

# Wide aerial, breakthrough at cloud level, and a close passing crest.
CAMERAS = (
    ((0, -6.1, 3.7), (-0.5, 8, 1.12), 31, 4.0, 9.8),
    ((0.52, -4.4, 1.46), (0.65, 8, 1.73), 41, 3.4, 5.0),
    ((-0.74, -3.4, 0.96), (0.32, 5, 1.18), 58, 2.8, 3.7),
)
SUNS = ((-6.0, 19, 1.48), (-4.7, 17, 4.31), (7.7, 15, 4.2))


def cloud_field(loc, size, rng):
    """Sample an eroded ellipsoid with coherent turbulence at four scales."""
    center = np.array(loc)
    radius = np.array(size) / 2
    first = np.floor((center - radius) / VOXEL_SIZE).astype(int)
    last = np.ceil((center + radius) / VOXEL_SIZE).astype(int)
    axes = [(np.arange(a, b + 1, dtype=np.float32) * VOXEL_SIZE - c) / r
            for a, b, c, r in zip(first, last, center, radius)]
    x, y, z = np.ix_(*axes)
    radial = np.sqrt(x**2 + y**2 + z**2)
    noise = np.zeros(radial.shape, dtype=np.float32)
    for frequency, power in ((2, 0.63), (5, 0.57), (10, 0.31), (21, 0.18)):
        lattice = rng.random((2 * frequency + 3,) * 3, dtype=np.float32) - 0.5
        position = [(np.clip(axis, -1, 1) + 1) * frequency + 0.5 for axis in (x, y, z)]
        index = [np.floor(axis).astype(int) for axis in position]
        weight = [axis - i for axis, i in zip(position, index)]
        weight = [t * t * (3 - 2 * t) for t in weight]
        ix, iy, iz = index
        tx, ty, tz = weight
        for k in (0, 1):
            for j in (0, 1):
                for i in (0, 1):
                    noise += power * lattice[ix + i, iy + j, iz + k] * (
                        (tx if i else 1 - tx) * (ty if j else 1 - ty) * (tz if k else 1 - tz))
    # Taper density smoothly at the sampled boundary even where turbulence is strong.
    boundary = np.clip((1.0 - radial) * 9, 0, 1)
    density = 14 * np.maximum(0, 0.88 - radial + noise * 1.7) ** 1.69 * boundary
    return first, density.astype(np.float32)


def clouds(banks, shot, path):
    """Bake the density into a sparse OpenVDB grid for CPU volume rendering."""
    rng = np.random.default_rng(505 + shot)
    fields = [cloud_field(loc, size, rng) for loc, size in banks]
    origin = np.min([first for first, _ in fields], axis=0)
    end = np.max([first + field.shape for first, field in fields], axis=0)
    density = np.zeros(end - origin, dtype=np.float32)
    for first, field in fields:
        window = tuple(slice(start, start + length)
                       for start, length in zip(first - origin, field.shape))
        density[window] += field
    grid = openvdb.FloatGrid()
    grid.name = "density"
    grid.transform = openvdb.createLinearTransform(voxelSize=VOXEL_SIZE)
    grid.copyFromArray(density, tuple(int(n) for n in origin), tolerance=0.004)
    openvdb.write(str(path), grids=[grid])

    volume = bpy.data.volumes.new("Volumetric cloud banks")
    volume.filepath = str(path)
    volume.render.step_size = 0.13
    material = kit.volume("Cloud water droplets", 1, (0.98, 0.89, 0.98, 1), 0.56)
    volume.materials.append(material)
    kit.link(bpy.data.objects.new("Cloud banks", volume))


def dawn_sky(sc, shot):
    world = kit.night_sky(sc, strength=0.62, stars=0)
    ramp = world.node_tree.nodes.get("Color Ramp").color_ramp
    ramp.interpolation = "EASE"
    ramp.elements.remove(ramp.elements[1])
    ramp.elements[0].position = 0
    ramp.elements[0].color = kit.hex_rgb(("#9D6D83", "#DB9C78", "#C88C89")[shot])
    ramp.elements[1].position = 0.25
    ramp.elements[1].color = kit.hex_rgb(("#161B39", "#201A3D", "#59446D")[shot])
    for height, color in ((0.064, "#AA6C84"), (0.135, "#4D4266")):
        ramp.elements.new(height).color = kit.hex_rgb(color)


def atmosphere(sc, sun, shot, grid_path):
    dawn_sky(sc, shot)
    # The shadowed valley between the two banks opens toward the eastern light.
    banks = [
        ((-2.8, .85, 0.14), (4.6, 5.8, 1.68)),
        ((3.0, 1.8, 0.20), (4.4, 6.9, 1.91)),
        ((-0.6, 4.0, -0.66), (8.7, 10.4, 1.6)),
        ((-4.4, 8.1, .31), (6.9, 6, 3.60)),
        ((4.7, 10.2, .48), (5.7, 8, 4.18)),
        ((-2.9, 12, .38), (3.0, 4, 2.7)),
        ((2.1, 14, .32), (3.7, 5.2, 2.56)),
        ((0, 17, -.23), (21, 12, 2.6)),
        ((0, 10, -1.2), (31, 31, 1.9)),
        ((-2.2, 22, 1.74), (7.7, 4.5, 1.6)),
        ((3.6, 23, 1.51), (7.4, 5.5, 1.7)),
    ]
    if shot == 0:
        for i in range(15):
            rng = random.Random(72 + i)
            side = (-1)**i
            banks.append(((side * rng.uniform(2.2, 12), 2 + i * 1.45, -.38),
                          (rng.uniform(2.1, 6), rng.uniform(2.5, 5.2), rng.uniform(1.0, 2.7))))
    elif shot == 1:
        banks += [
            ((-4.8, 12.0, 2.37), (3.8, 3.9, 2.8)),
            ((.12, 12.9, 1.42), (2.31, 3.2, 2.2)),
            ((.95, 13.6, 1.88), (2.5, 3.7, 2.21)),
            ((2.95, 6.55, .54), (4.2, 4.8, 2.1)),
            ((2.30, 3.75, .24), (2.84, 3.68, 1.65)),
        ]
    else:
        # Laced ridges across the close, side-lit cloud crest at several scales.
        banks += [
            ((.82, .9, .36), (3.4, 4.0, 1.50)),
            ((-.39, 1.14, .25), (2.5, 2.7, 1.37)),
            ((.25, .26, .37), (1.6, 1.65, 1.27)),
            ((1.08, 1.98, .62), (2.05, 2.06, 1.6)),
            ((1.59, 2.9, .57), (2.9, 3.3, 1.87)),
            ((-.18, 3.2, .07), (3.15, 4.2, 1.62)),
        ]
        for i in range(12):
            rng = random.Random(335 + i)
            banks.append(((rng.uniform(-.9, 1.95), rng.uniform(.55, 3.4), rng.uniform(.34, .83)),
                          (rng.uniform(.32, 1.4), rng.uniform(.31, 1.7), rng.uniform(.35, .91))))
    clouds(banks, shot, grid_path)

    haze = kit.mist_volume("Sunlight in the air", (39, 32, 19), (0, 8.6, 3.5),
                           density=(.009, .033, .0065)[shot],
                           color=(.98, .93, .99, 1))
    haze.data.materials[0].node_tree.nodes.get("Principled Volume").inputs[
        "Anisotropy"].default_value = (.64, .42, .64)[shot]

    # Light from the low eastern sun, with the flash at the gap in shot two.
    kit.point(sun, ("#FFCDA1", "#FFD298", "#FFDEB3")[shot],
              (1750, 14000, 9300)[shot], (.16, .11, .30)[shot], "Low sun")
    if shot == 1:
        disc = kit.emission("Sun seen through the cloud gap", "#FFE4B9", 40)
        disc.cycles.emission_sampling = "NONE"
        kit.uv_sphere("Sun", .21, sun, disc, 24, 12)
        beam = bpy.data.lights.new("Sunlight through the gap", "SPOT")
        beam.energy = 58000
        beam.color = kit.hex_rgb("#FFD69B")[:3]
        beam.spot_size = .265
        beam.spot_blend = .60
        beam.shadow_soft_size = .12
        shaft = kit.link(bpy.data.objects.new(beam.name, beam))
        shaft.location = sun
        shaft.rotation_euler = (Vector((2.3, 1.2, .55)) - Vector(sun)).to_track_quat("-Z", "Y").to_euler()
    kit.area((sun[0], 6, 5.2), (0, 1, 0), "#FFD09A",
             (250, 680, 1040)[shot], (4.2, 2.7, 3.4)[shot], "Sunlit cloud rim")
    kit.area((0, -1, 7), (0, 5, 0), ("#95A9FF", "#B2B8F9", "#C1AFF9")[shot],
             (2100, 1410, 790)[shot], 13, "High skylight")


def in_view(cam, x, y, depth):
    return cam.location + cam.rotation_euler.to_matrix() @ Vector((x, y, -depth))


def type_material(name, tint, strength, scale):
    """Cream light carried by a small turbulent density pattern across each letter."""
    material = kit.glow_glass(name, tint, strength, 1.55)
    tree = material.node_tree
    em = tree.nodes.get("Emission")
    tex = tree.nodes.new("ShaderNodeTexCoord")
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 3
    tree.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    light = tree.nodes.new("ShaderNodeValToRGB")
    light.color_ramp.elements[0].position = .23
    light.color_ramp.elements[0].color = kit.hex_rgb(tint)
    light.color_ramp.elements[1].position = .72
    light.color_ramp.elements[1].color = kit.hex_rgb("#FFF4E4")
    tree.links.new(noise.outputs["Fac"], light.inputs["Fac"])
    tree.links.new(light.outputs["Color"], em.inputs["Color"])
    material.cycles.emission_sampling = "NONE"
    return material


def text_object(cam, body, xy, depth, size, font, material, roll=0, spacing=1.0):
    loc = in_view(cam, *xy, depth)
    obj = kit.lit_text(body, loc, size, material, font=font, bevel=0, spacing=spacing,
                       extrude=size * .017, name="Words of Mother's Love")
    rotation = cam.rotation_euler.to_quaternion() @ Quaternion((0, 0, 1), roll)
    obj.rotation_euler = rotation.to_euler()
    return obj


def typography(sc, cam, shot):
    depth = cam.data.dof.focus_distance
    italic = "cormorant-garamond-latin-600-italic.ttf"
    sans = "jost-latin-600-normal.ttf"
    if shot == 0:
        # A small coral greeting is the first warmth at the mouth of the valley.
        mat = type_material("First warmth in the mist", "#FFA6AD", 2.55, 19)
        text = text_object(cam, "How are you?", (-.24, 1.47), depth, .75, italic, mat, .032)
    elif shot == 1:
        # Spaced letters follow the angle of the beam beyond the cloud wall.
        mat = type_material("Words caught in the light shaft", "#E2ACDA", 3.8, 34)
        text = text_object(cam, "Consideration", (.38, .68), depth, .35, sans, mat, -.112, 1.21)
    else:
        # The bright leading edge of the letter is echoed by loose points of light.
        mat = type_material("Cream light on the cloud rim", "#CBD4FA", 2.45, 50)
        text = text_object(cam, "You’re doing great!", (-.18, .37), depth, .185,
                           "cormorant-garamond-latin-500-italic.ttf", mat, -.057)
    bpy.context.view_layer.update()
    for corner in text.bound_box:
        p = world_to_camera_view(sc, cam, text.matrix_world @ Vector(corner))
        if not (.075 < p.x < .925 and .075 < p.y < .925):
            raise ValueError(f"Word leaves the stage-safe frame: {text.data.body}")
    return text


def airborne(cam, text, shot):
    rng = random.Random(172 + shot)
    pearl = kit.emission("Light on airborne droplets", "#FFE3B4", (2.5, 4.2, 4.7)[shot])
    pearl.cycles.emission_sampling = "NONE"
    # The first light is isolated. Later, illuminated drops spread along the crest.
    for i in range((23, 51, 92)[shot]):
        depth = rng.uniform((4.6, 2.0, 1.3)[shot], (14, 10, 7.8)[shot])
        if shot == 0:
            x, y = rng.gauss(-.145, .105), rng.gauss(.11, .045)
            if abs(x + .08) < .24 and abs(y - .15) < .067:
                continue
        else:
            x = rng.uniform(-.40, .40) * 39 / cam.data.lens
            y = rng.gauss(-.056 + x * .28, .036)
        radius = depth * rng.uniform(.0002, .0015)
        kit.uv_sphere("Light on a droplet", radius, in_view(cam, x * depth, y * depth, depth),
                      pearl, 8, 5)

    if shot == 2:
        # In the close shot only, beads of light break away from the italic strokes.
        evaluated = text.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        try:
            front = [v.co.copy() for v in mesh.vertices if v.co.z > 0]
            for vertex in rng.sample(front, min(60, len(front))):
                vertex.x += rng.uniform(-.010, .010)
                vertex.y += rng.uniform(-.012, .012)
                vertex.z += rng.uniform(.006, .021)
                kit.uv_sphere("Droplet at the edge of a letter", rng.uniform(.0007, .0027),
                              text.matrix_world @ vertex, pearl, 8, 5)
        finally:
            evaluated.to_mesh_clear()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--still", type=int, choices=(1, 2, 3), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scale", type=float, default=1)
    parser.add_argument("--samples", type=int, default=None)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    shot = args.still - 1
    samples = args.samples or (64, 96, 64)[shot]
    origin, target, lens, aperture, focus = CAMERAS[shot]
    sc = kit.reset()
    kit.render_setup(sc, int(1920 * args.scale), int(1080 * args.scale), samples)
    sc.cycles.adaptive_threshold = .045 if shot == 1 else .085
    sc.cycles.adaptive_min_samples = min(9, samples)
    sc.cycles.volume_bounces = 0
    cam = kit.camera(origin, target, lens=lens, fstop=aperture, focus=focus)
    bpy.context.view_layer.update()
    text = typography(sc, cam, shot)
    airborne(cam, text, shot)
    sc.render.filepath = str(args.out.resolve())
    with tempfile.TemporaryDirectory(prefix="s05-clouds-") as folder:
        atmosphere(sc, SUNS[shot], shot, Path(folder) / "clouds.vdb")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
