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

VOXEL_SIZE = 0.048

# Wide aerial, breakthrough at cloud level, and a close passing crest.
CAMERAS = (
    ((0, -7.1, 4.5), (-0.5, 12, 2.55), 32, 9, 12.5),
    ((0.52, -5, 2.12), (0.15, 12, 2.46), 41, 8, 8.0),
    ((-0.74, -3.4, 2.08), (0.32, 5, 1.70), 48, 16, 4.8),
)
SUNS = ((-8.9, 21, 3.58), (-3.95, 17, 5.05), (6.8, 22, 4.6))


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
    for frequency, power in ((2, 0.63), (5, 0.57), (10, 0.31), (21, 0.23), (34, 0.105)):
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
    density = 10.0 * np.maximum(0, 0.86 - radial + noise * 1.19) ** 0.82 * boundary
    return first, density.astype(np.float32)


def optical_fill(density, shot):
    """Estimate diffuse light returned by nearby droplets from their optical depth.

    The shallow east-facing pass gives the lit skin a broad warm glow. A vertical
    pass gives exposed crowns a cool-white sky fill and leaves deep folds dark.
    Direct shadows and scattering are still solved by Cycles.
    """
    vertical = (np.cumsum(density[:, :, ::-1], axis=2)[:, :, ::-1] - .5 * density)
    vertical *= VOXEL_SIZE
    result = density * (np.exp(-vertical * .90) * .41 + .027)
    del vertical
    depth = np.zeros((density.shape[0], density.shape[2]), dtype=np.float32)
    dx, dz = (-.48, .38) if shot < 2 else (.88, .45)
    for y in range(density.shape[1] - 1, -1, -1):
        sx = round(y * dx) - round((y + 1) * dx)
        sz = round(y * dz) - round((y + 1) * dz)
        depth = np.roll(depth, (sx, sz), axis=(0, 1))
        if sx > 0:
            depth[:sx, :] = 0
        elif sx < 0:
            depth[sx:, :] = 0
        if sz < 0:
            depth[:, sz:] = 0
        rho = density[:, y, :]
        result[:, y, :] += rho * np.exp(-(depth + rho * VOXEL_SIZE * .5) * .85) * .78
        depth += rho * VOXEL_SIZE
    return result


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
        if shot == 2:
            np.maximum(density[window], field, out=density[window])
        else:
            density[window] += field
    grid = openvdb.FloatGrid()
    grid.name = "density"
    grid.transform = openvdb.createLinearTransform(voxelSize=VOXEL_SIZE)
    grid.copyFromArray(density, tuple(int(n) for n in origin), tolerance=0.004)
    fill = openvdb.FloatGrid()
    fill.name = "cloud_fill"
    fill.transform = grid.transform
    fill.copyFromArray(optical_fill(density, shot), tuple(int(n) for n in origin), tolerance=.006)
    openvdb.write(str(path), grids=[grid, fill])

    volume = bpy.data.volumes.new("Volumetric cloud banks")
    volume.filepath = str(path)
    volume.render.step_size = 0.055
    material = kit.volume("Cloud water droplets", 1, (1, .99, 1, 1), .48)
    tree = material.node_tree
    fill_attribute = tree.nodes.new("ShaderNodeAttribute")
    fill_attribute.attribute_name = "cloud_fill"
    scatter = tree.nodes.get("Principled Volume")
    scatter.inputs["Emission Color"].default_value = (1, .92, .99, 1)
    tree.links.new(fill_attribute.outputs["Fac"], scatter.inputs["Emission Strength"])
    volume.materials.append(material)
    kit.link(bpy.data.objects.new("Cloud banks", volume))


def dawn_sky(sc, origin, sun, shot):
    world = kit.night_sky(sc, strength=1, stars=0)
    tree = world.node_tree
    ramp = tree.nodes.get("Color Ramp").color_ramp
    ramp.interpolation = "EASE"
    ramp.elements.remove(ramp.elements[1])
    ramp.elements[0].position = 0
    ramp.elements[0].color = kit.hex_rgb(("#C97279", "#EC8E6C", "#F4A581")[shot])
    ramp.elements[1].position = .25
    ramp.elements[1].color = kit.hex_rgb("#181335")
    for height, color in ((.06, "#A34F80"), (.145, "#51316C")):
        ramp.elements.new(height).color = kit.hex_rgb(color)

    direction = (Vector(sun) - Vector(origin)).normalized()
    distance = tree.nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    distance.inputs[1].default_value = direction
    tree.links.new(tree.nodes.get("Texture Coordinate").outputs["Generated"], distance.inputs[0])
    halo = tree.nodes.new("ShaderNodeValToRGB")
    halo.color_ramp.interpolation = "EASE"
    halo.color_ramp.elements[0].color = (3.0, .84, .16, 1)
    halo.color_ramp.elements[1].position = .38
    halo.color_ramp.elements[1].color = (0, 0, 0, 1)
    halo.color_ramp.elements.new(.040).color = (1.08, .32, .052, 1)
    halo.color_ramp.elements.new(.11).color = (.45, .11, .024, 1)
    tree.links.new(distance.outputs["Value"], halo.inputs[0])
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "ADD"
    mix.inputs[0].default_value = 1
    tree.links.new(tree.nodes.get("Color Ramp").outputs["Color"], mix.inputs[1])
    tree.links.new(halo.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], tree.nodes.get("Background").inputs[0])


def billows(banks, shot):
    """Build the crowns from overlapping lobes, with smaller lobes along their shoulders."""
    rng = random.Random(711 + shot)
    crowns = []
    for (x, y, z), (w, d, h) in banks:
        if w > 12 or h < .28:
            continue
        count = max(7, min(30, int(w * d * 1.5)))
        for _ in range(count):
            angle = rng.uniform(0, math.tau)
            spread = rng.uniform(.10, .40)
            u, v = spread * math.cos(angle), spread * math.sin(angle)
            radius = rng.uniform(.12, .38) * min(w, d, h * 1.4)
            location = x + u * w, y + v * d, z + h * rng.uniform(.15, .38)
            crowns.append((location, (radius * 2, radius * rng.uniform(1.4, 2.5),
                                       radius * rng.uniform(1.4, 2.3))))
    return crowns


def atmosphere(sc, sun, shot, grid_path):
    dawn_sky(sc, CAMERAS[shot][0], sun, shot)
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
    if shot == 2:
        # Keep the far crowns below the close crest so the light can cross the frame.
        banks = [((x, y, z), (w, d, h * .55 if y > 5 else h))
                 for (x, y, z), (w, d, h) in banks]
        banks.extend([
            ((.92, 1.55, .97), (1.09, 1.46, 1.50)),
            ((.46, 1.23, .88), (.88, 1.22, 1.22)),
            ((.04, 1.02, .74), (.83, .87, 1.17)),
            ((1.45, 1.87, 1.12), (1.17, 1.50, 1.37)),
            ((1.81, 2.21, 1.02), (1.30, 1.45, 1.30)),
        ])
    # Small adjacent crowns occupy the focal plane, with larger banks behind them.
    focal_crowns = (
        ((-2.7, 4.9, 2.63), (4.7, 3.4, 1.9)),
        ((2.05, 3.0, 1.14), (2.8, 2.9, 1.48)),
        ((1.08, 1.40, 1.19), (1.45, 1.8, .94)),
    )
    banks.append(focal_crowns[shot])
    if shot == 2:
        # Short striations curl off the lit shoulder of the near crest.
        rng = random.Random(376)
        for index in range(18):
            offset = index / 17
            banks.append(((.16 + offset * 1.37, 1.12 + offset * .82,
                           1.40 + .34 * math.sin(offset * 2.6) + rng.uniform(-.08, .08)),
                          (rng.uniform(.24, .62), rng.uniform(.22, .51), rng.uniform(.10, .25))))
    if shot == 1:
        # Keep the foreground lip below the existing lettering and open the shaft landing.
        banks = [((x, y, z - .55), (w, d, h * .78)) if x > .6 and y < 17
                 else ((x, y, z), (w, d, h))
                 for (x, y, z), (w, d, h) in banks]
    for row in range(4):
        y = 29 + row * 6
        for col in range(-4, 5):
            rng = random.Random(900 + row * 9 + col)
            banks.append(((col * 6 + rng.uniform(-2, 2), y, rng.uniform(-.65, .38)),
                          (rng.uniform(4, 9), rng.uniform(3, 7), rng.uniform(.9, 2))))
    clouds(banks + billows(banks, shot), shot, grid_path)

    haze = kit.mist_volume("Sunlight in the air", (46, 47, 14), (0, 13, 2),
                           density=(.0012, .003, .0017)[shot], color=(1, .96, .94, 1))
    haze.data.materials[0].node_tree.nodes.get("Principled Volume").inputs[
        "Anisotropy"].default_value = .40

    disc = kit.emission("Gold solar photosphere", (1, .41, .085, 1), (4.5, 5.7, 5.3)[shot])
    disc.cycles.emission_sampling = "NONE"
    orb = kit.uv_sphere("Low gold sun", (.68, .82, .58)[shot], sun, disc, 48, 24)
    orb.visible_shadow = False
    orb.visible_diffuse = False
    orb.visible_glossy = False
    kit.sun((.46, -.88, -.33) if shot < 2 else (-.70, -.66, -.36),
            "#FFE5C3", (4.7, 4.5, 5.2)[shot], .8, "Grazing eastern sunlight")
    kit.area((-.5, -3, 10), (0, 5, 0), "#C1BCFF",
             (1400, 1200, 1650)[shot], 12, "Violet skylight")
    if shot == 1:
        cam = sc.camera
        rays = ((in_view(cam, 2.45, .10, 8), .095, 24000, .42),
                (in_view(cam, 1.45, -.96, 7), .058, 11500, .39),
                (in_view(cam, .82, -1.35, 7), .035, 7000, .32))
        add_shaft_scattering(haze.data.materials[0], sun, rays)
        for aim, angle, energy, _ in rays:
            beam = bpy.data.lights.new("Sunlight through the gap", "SPOT")
            beam.energy = energy
            beam.color = kit.hex_rgb("#FFBA76")[:3]
            beam.spot_size = angle
            beam.spot_blend = .78
            beam.shadow_soft_size = .08
            shaft = kit.link(bpy.data.objects.new(beam.name, beam))
            shaft.location = sun
            shaft.rotation_euler = (Vector(aim) - Vector(sun)).to_track_quat("-Z", "Y").to_euler()


def add_shaft_scattering(material, sun, rays):
    """Integrate a single-scattering term in the air along each spotlight cone."""
    tree = material.node_tree
    position = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    span = tree.nodes.new("ShaderNodeVectorMath")
    span.operation = "SUBTRACT"
    tree.links.new(position, span.inputs[0])
    span.inputs[1].default_value = sun
    bearing = tree.nodes.new("ShaderNodeVectorMath")
    bearing.operation = "NORMALIZE"
    tree.links.new(span.outputs["Vector"], bearing.inputs[0])
    distance = tree.nodes.new("ShaderNodeVectorMath")
    distance.operation = "LENGTH"
    tree.links.new(span.outputs["Vector"], distance.inputs[0])

    envelope = tree.nodes.new("ShaderNodeValToRGB")
    envelope.color_ramp.interpolation = "EASE"
    envelope.color_ramp.elements[0].color = (.30, .30, .30, 1)
    envelope.color_ramp.elements.new(13 / 32).color = (1, 1, 1, 1)
    envelope.color_ramp.elements[2].color = (0, 0, 0, 1)
    normalized = tree.nodes.new("ShaderNodeMath")
    normalized.operation = "DIVIDE"
    tree.links.new(distance.outputs["Value"], normalized.inputs[0])
    normalized.inputs[1].default_value = 32
    tree.links.new(normalized.outputs[0], envelope.inputs[0])

    total = None
    for aim, angle, _, strength in rays:
        alignment = tree.nodes.new("ShaderNodeVectorMath")
        alignment.operation = "DOT_PRODUCT"
        tree.links.new(bearing.outputs["Vector"], alignment.inputs[0])
        alignment.inputs[1].default_value = (aim - Vector(sun)).normalized()
        falloff = tree.nodes.new("ShaderNodeMapRange")
        falloff.interpolation_type = "SMOOTHERSTEP"
        falloff.inputs["From Min"].default_value = math.cos(angle * .56)
        falloff.inputs["From Max"].default_value = math.cos(angle * .20)
        falloff.inputs["To Max"].default_value = strength
        tree.links.new(alignment.outputs["Value"], falloff.inputs["Value"])
        if total is None:
            total = falloff.outputs["Result"]
        else:
            add = tree.nodes.new("ShaderNodeMath")
            add.operation = "ADD"
            tree.links.new(total, add.inputs[0])
            tree.links.new(falloff.outputs["Result"], add.inputs[1])
            total = add.outputs[0]
    attenuation = tree.nodes.new("ShaderNodeMath")
    attenuation.operation = "MULTIPLY"
    tree.links.new(total, attenuation.inputs[0])
    tree.links.new(envelope.outputs["Color"], attenuation.inputs[1])
    volume = tree.nodes.get("Principled Volume")
    volume.inputs["Emission Color"].default_value = (1, .52, .15, 1)
    tree.links.new(attenuation.outputs[0], volume.inputs["Emission Strength"])


def in_view(cam, x, y, depth):
    return cam.location + cam.rotation_euler.to_matrix() @ Vector((x, y, -depth))


def type_material(name, tint, strength, scale, streak=False):
    """Cream light carried by a small turbulent density pattern across each letter."""
    material = kit.glow_glass(name, tint, strength, 1.55)
    tree = material.node_tree
    em = tree.nodes.get("Emission")
    tex = tree.nodes.new("ShaderNodeTexCoord")
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 3
    tree.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    if streak:
        stretch = tree.nodes.new("ShaderNodeVectorMath")
        stretch.operation = "MULTIPLY"
        stretch.inputs[1].default_value = (.28, 4.0, 1.0)
        tree.links.new(tex.outputs["Object"], stretch.inputs[0])
        tree.links.new(stretch.outputs[0], noise.inputs["Vector"])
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
    sans = "jost-latin-400-normal.ttf"
    if shot == 0:
        # A small coral greeting is the first warmth at the mouth of the valley.
        mat = type_material("First warmth in the mist", "#FFA6AD", 2.55, 19)
        text = text_object(cam, "How are you?", (-.05, 1.72), depth, .91, italic, mat, .032)
    elif shot == 1:
        # Spaced letters follow the angle of the beam beyond the cloud wall.
        mat = type_material("Words caught in the light shaft", "#FFBB87", 2.05, 42, streak=True)
        text = text_object(cam, "Consideration", (.49, .43), depth, .50, sans, mat, -.174, 1.0)
    else:
        # The bright leading edge of the letter is echoed by loose points of light.
        mat = type_material("Cream light on the cloud rim", "#CBD4FA", 2.45, 50)
        text = text_object(cam, "You’re doing great!", (-.26, .58), depth, .237,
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

    if shot in (1, 2):
        # Sample the strokes and shed particles along the direction of the light.
        evaluated = text.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        try:
            front = [v.co.copy() for v in mesh.vertices if v.co.z > 0]
            start = min(v.x for v in front)
            end = max(v.x for v in front)
            for vertex in rng.sample(front, min(190, len(front))):
                fraction = (vertex.x - start) / (end - start)
                if shot == 2 and rng.random() > .18 + .82 * fraction:
                    continue
                travel = rng.random() ** 2
                direction = 1 if shot == 2 else -1
                vertex.x += direction * travel * (.42 if shot == 2 else .23)
                vertex.y += (travel * (.105 if shot == 2 else .06) + rng.uniform(-.009, .009))
                vertex.z += rng.uniform(.008, .038)
                kit.uv_sphere("Light shed from the letters",
                              rng.uniform(.0011, .0044) * (1 - travel * .41),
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
    samples = args.samples or (64, 96, 96)[shot]
    origin, target, lens, aperture, focus = CAMERAS[shot]
    sc = kit.reset()
    kit.render_setup(sc, int(1920 * args.scale), int(1080 * args.scale), samples)
    sc.cycles.adaptive_threshold = (.085, .045, .05)[shot]
    sc.cycles.adaptive_min_samples = min((9, 9, 14)[shot], samples)
    sc.cycles.denoising_input_passes = "RGB_ALBEDO"
    sc.cycles.volume_bounces = 0
    cam = kit.camera(origin, target, lens=lens, fstop=aperture, focus=focus)
    bpy.context.view_layer.update()
    text = typography(sc, cam, shot)
    airborne(cam, text, shot)
    if shot == 2:
        # Set the lens after staging the lettering so the composition stays fixed.
        focal_crest = Vector((1.08, 1.40, 1.19))
        forward = cam.rotation_euler.to_matrix() @ Vector((0, 0, -1))
        cam.data.dof.focus_distance = (focal_crest - cam.location).dot(forward)
        cam.data.dof.aperture_fstop = 22
    sc.render.filepath = str(args.out.resolve())
    with tempfile.TemporaryDirectory(prefix="s05-clouds-") as folder:
        atmosphere(sc, SUNS[shot], shot, Path(folder) / "clouds.vdb")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
