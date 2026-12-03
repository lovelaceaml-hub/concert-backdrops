"""Render the three Song 4 design stills with the Song 3 Blender kit.

Run these commands from the repository root.
    "$(python scripts/install-blender.py --check)" -b --python-exit-code 1 \
        --python engine/blender/s04_stills.py -- --out /path/to/render
    python engine/blender/post.py /path/to/render/still-1.png /path/to/still-1.jpg
"""
import argparse
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit

sys.path.insert(0, str(kit.ROOT))
from engine.p3d.words import EXPRESSIONS


CREAM = "#FFE7BD"
WORDS = {word["label"]: word for word in EXPRESSIONS}
SHOTS = {
    1: WORDS["Apology"],
    2: WORDS["Inclusiveness"],
    3: WORDS["Concession"],
}


def sky(scene, shot):
    world = bpy.data.worlds.new("First light over the lake")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    connect = world.node_tree.links.new
    coord = nodes.new("ShaderNodeTexCoord")

    # An elliptical pool of dawn in the sky also lights the reflected water.
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (1.75, 0, 7.5)
    connect(coord.outputs["Normal"], stretch.inputs[0])
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    distance.inputs[1].default_value = (0.48 if shot != 2 else -0.48, 0, -0.06)
    connect(stretch.outputs["Vector"], distance.inputs[0])
    dawn = nodes.new("ShaderNodeValToRGB")
    ramp = dawn.color_ramp
    ramp.interpolation = "EASE"
    ramp.elements[0].color = ((1.5, 0.64, 0.30, 1) if shot == 3 else (0.68, 0.24, 0.15, 1))
    ramp.elements.new(0.33).color = (0.25, 0.085, 0.12, 1)
    ramp.elements.new(0.65).color = (0.08, 0.053, 0.115, 1)
    ramp.elements[-1].color = (0.024, 0.022, 0.065, 1)
    connect(distance.outputs["Value"], dawn.inputs["Fac"])
    connect(dawn.outputs[0], nodes["Background"].inputs["Color"])

    for layer, (y, height, color) in enumerate(
        ((51, 1.8, "#52405F"), (34, 1.1, "#332A48"), (21, 0.57, "#211D35"))
    ):
        ridge = kit.emission("Distant violet ridge", color, 0.51)
        verts = []
        for x in np.linspace(-y, y, 280):
            u = x / y
            profile = (0.18 + 1.1 * abs(u + 0.13) +
                       0.19 * math.sin(11 * u + layer) + 0.08 * math.sin(28 * u + layer) +
                       0.027 * math.sin(93 * u - layer))
            verts.extend(((x, y, -0.08), (x, y, height * max(0.08, profile))))
        kit.mesh_obj("Layered far shore", verts,
                     [(i, i + 1, i + 3, i + 2) for i in range(0, len(verts) - 2, 2)], ridge)


def water(impacts):
    material = kit.principled("Indigo rainwater", "#181932", rough=0.105, bump=0.14, bump_scale=20)
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["IOR"].default_value = 1.333
    shader.inputs["Coat Weight"].default_value = 0.24
    shader.inputs["Coat Roughness"].default_value = 0.09

    # The main rings are actual displacements. Taper the detail to the outer lake.
    nx, ny = 680, 560
    x, y = np.meshgrid(np.linspace(-3.4, 3.4, nx), np.linspace(-2.3, 3.6, ny))
    z = 0.0010 * (np.sin(20 * y + 2 * np.sin(3 * x)) + 0.6 * np.sin(31 * y - 3 * x))
    for cx, cy, radius, height, wavelength in impacts:
        r = np.hypot(x - cx, y - cy)
        offset = r - radius
        z += height * np.exp(-(offset / (2.0 * wavelength)) ** 2) * np.cos(math.tau * offset / wavelength)
    z *= np.clip((3.4 - abs(x)) * 8, 0, 1) * np.clip((3.6 - y) * 8, 0, 1)
    verts = np.column_stack((x.ravel(), y.ravel(), z.ravel())).tolist()
    grid = np.arange(nx * ny).reshape(ny, nx)
    faces = np.stack((grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]), axis=-1)
    kit.mesh_obj("Lake surface with intersecting rain rings", verts, faces.reshape(-1, 4).tolist(),
                 material, smooth=True)
    kit.mesh_obj("Lake to the far shore", [(-70, 3.6, 0), (70, 3.6, 0),
                                          (70, 54, 0), (-70, 54, 0)], [(0, 1, 2, 3)], material)


def floating_candle(x, y, rng):
    brass = kit.principled("Hand-worked copper", "#A8663C", rough=0.26, metal=0.77,
                           noise=0.35, noise_scale=81, bump=0.20, bump_scale=206)
    edge = kit.principled("Rolled brass rim", "#D7A276", rough=0.22, metal=0.76)
    wax = kit.principled("Warm ivory beeswax", "#F1C889", rough=0.36, sss=0.25,
                         noise=0.2, bump=0.16, bump_scale=94)
    loc = (x, y, 0)
    kit.lathe("Floating copper dish", [(0.015, -0.02), (0.111, -0.02), (0.153, 0.006),
              (0.178, 0.039), (0.194, 0.066), (0.19, 0.075), (0.177, 0.069),
              (0.161, 0.038), (0.12, 0.013), (0.008, 0.013)], loc, brass, steps=96)
    for radius, z in ((0.188, 0.067), (0.155, 0.019)):
        kit.lathe("Fine beaded rim", [(radius + 0.004 * math.cos(a), z + 0.004 * math.sin(a))
                  for a in np.linspace(0, math.tau, 13)], loc, edge, steps=96)
    kit.lathe("Melted wax shoulder", [(0, 0.018), (0.076, 0.018), (0.082, 0.026),
              (0.081, 0.123), (0.075, 0.152), (0.067, 0.16), (0.052, 0.152),
              (0.041, 0.132), (0.016, 0.125), (0, 0.125)], loc, wax, steps=72)
    wick = kit.principled("Charred wick", "#271520", rough=0.75)
    kit.lathe("Wick", [(0.004, 0.126), (0.004, 0.154), (0.001, 0.158)], loc, wick)
    flame = kit.lathe("Tapered candle flame", [(0.001, 0.146), (0.012, 0.156), (0.020, 0.18),
                     (0.017, 0.208), (0.010, 0.23), (0.004, 0.25), (0.001, 0.266)],
                     loc, kit.emission("Flame", "#FFA548", 18))
    for vertex in flame.data.vertices:
        vertex.co.x += 0.017 * max(0, (vertex.co.z - 0.146) / 0.12) ** 2
    kit.point((x, y - 0.045, 0.2), "#FFC789", 12, 0.065, "Candle pool")
    for _ in range(18):
        a = rng.uniform(0, math.tau)
        bead = kit.uv_sphere("Water beads on copper", rng.uniform(0.002, 0.0045),
                             (x + 0.186 * math.cos(a), y + 0.186 * math.sin(a), 0.073),
                             edge, seg=10, rings=6)
        bead.scale.z = 0.7


def splash(center, radius, height, mat, rng):
    """An uneven sheet of water with a scalloped crown and detached beads."""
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
    crown = kit.mesh_obj("Raindrop impact crown", verts, faces, mat, smooth=True)
    crown.modifiers.new("Water film thickness", "SOLIDIFY").thickness = 0.0025
    for _ in range(12):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(0.2, 1.7) * radius
        bead = kit.uv_sphere("Crown spray", rng.uniform(0.003, 0.009),
                             (x + r * math.cos(a), y + r * math.sin(a),
                              rng.uniform(0.55, 2.8) * height), mat, seg=16, rings=8)
        bead.scale.z = rng.uniform(0.8, 1.45)


def lettering(camera, shot):
    label = SHOTS[shot]["label"]
    lines = SHOTS[shot]["lines"]
    rotation = camera.rotation_euler.to_quaternion()
    distance = camera.data.dof.focus_distance
    cream = kit.glow_glass("Cream 3D type", CREAM, 4.6, 1.8)
    quote = kit.glow_glass("Cream italic", "#FFF1D8", 3.8, 1.6)
    x = (0.015, -0.07, 0.06)[shot - 1]
    for body, y, size, mat, font in [
        (label, 0.29, 0.131, cream, "jost-latin-700-normal.ttf"),
        *((line, 0.189 - 0.055 * i, 0.061, quote, "cormorant-garamond-latin-500-italic.ttf")
          for i, line in enumerate(lines)),
    ]:
        pos = camera.location + rotation @ Vector((x, y, -distance))
        # Tight counters in the bold lowercase e need a clean extrusion.
        bevel = 0.0 if shot in (2, 3) and body == label else size * 0.010
        obj = kit.lit_text(body, pos, size, mat, font=font, extrude=size * 0.057,
                           bevel=bevel, spacing=1.035, name=body)
        obj.rotation_euler = camera.rotation_euler


def build(shot, samples, percent):
    rng = random.Random(804 + shot)
    scene = kit.reset()
    kit.render_setup(scene, samples=samples, bounces=6)
    scene.render.resolution_percentage = percent
    scene.cycles.adaptive_threshold = 0.035
    scene.cycles.blur_glossy = 0.24
    side = -1 if shot == 2 else 1
    candle = (0.57 * side, 0.05 + 0.06 * shot)
    impact = (-0.40 * side, -0.29)
    if shot == 3:
        candle = (0.36, -0.025)
        impact = (-0.49, -0.35)
    camera = kit.camera((0.05 * side, -2.03, 0.51 + 0.06 * (shot == 3)),
                        (0, 0.1, 0.27), lens=45 if shot != 2 else 43,
                        fstop=2.35, focus=1.88)
    sky(scene, shot)
    front = [(impact[0], impact[1], 0.29 if shot == 2 else 0.20, 0.0085, 0.067),
             (candle[0], candle[1], 0.34, 0.007, 0.095)]
    if shot == 2:
        front.append((-0.17, -0.47, 0.34, 0.009, 0.071))
    if shot == 3:
        front.extend(((-0.48, 0.60, 0.31, 0.0043, 0.082),
                      (-0.30, 1.30, 0.46, 0.0035, 0.107),
                      (0.70, 0.48, 0.24, 0.0040, 0.077)))
    front.extend((rng.uniform(-2.75, 2.75), rng.uniform(-1.8, 3.2),
                  rng.uniform(0.07, 0.25), rng.uniform(0.002, 0.006), rng.uniform(0.05, 0.09))
                 for _ in range(32 if shot != 3 else 18))
    water(front)
    floating_candle(*candle, rng)
    # Low warm grazing light brings out the water's silver edges and the wax.
    dawn_x = -0.58 if shot == 3 else 0.75 * side
    dawn = kit.area((dawn_x, 2.65, 0.86), (0, -0.35, 0), "#FFC8A3",
                    48 if shot == 3 else 33, 1.08, "Warm grazing light")
    dawn.data.shape = "DISK"
    kit.area((-1.55 * side, 0.4, 1.5), (0, 0, 0), "#9EADFF", 29, 1.2, "Blue sky fill")
    kit.point((impact[0], impact[1] + 0.05, 0.14), SHOTS[shot]["color"], 1.0, 0.10, "Expression accent")
    kit.mist_volume("Low lake mist", (15.0, 18.0, 0.40), (0, 7.2, 0.21),
                    density=0.075 if shot == 3 else 0.112, color=kit.hex_rgb("#D3BAD8"))
    silver = kit.principled("Clear rain", "#CBD8FF", rough=0.076, transmission=0.78)
    splash(impact, 0.085 if shot != 3 else 0.066, 0.060 if shot != 3 else 0.042, silver, rng)
    if shot == 2:
        splash((-0.17, -0.47), 0.056, 0.051, silver, rng)

    petals = [kit.principled("Ruffled carnation", c, rough=0.35, sss=0.17, noise=0.24,
                             bump=0.23, bump_scale=100) for c in ("#BB3A62", "#E76C8E", "#EDACAB")]
    if shot == 2:
        kit.area((0.46, -0.62, 0.47), (0.29, -0.10, 0.035), "#F9B1A8",
                 2.4, 0.44, "Soft petal light")
        kit.carnation((0.21, -0.18, 0.031), 0.208, petals, rng, open_=0.82)
        kit.carnation((0.57, 0.04, 0.025), 0.158, petals, rng)
    kit.scatter_petals(8 if shot != 1 else 4, (0, -0.13, 0.026), (0.91, 0.28, 0.005),
                       petals, rng, size=(0.041, 0.077), name="Floating petals")

    mote = kit.emission("Warm suspended rain glints", "#FFE2BE", 4.0)
    accents = [kit.glow_glass("Dawn colour in rain", c, 2.0) for c in (word["color"] for word in EXPRESSIONS)] if shot == 3 else []
    for i in range(56 if shot != 3 else 42):
        x = rng.uniform(-2.2, 2.2)
        y = rng.uniform(-1.30, 3.0)
        z = rng.uniform(0.035, 0.95)
        if abs(x) < 0.62 and z > 0.47:
            continue
        mat = (accents[i % len(accents)] if accents and i % 2 == 0
               else mote if i % 3 == 0 else silver)
        drop = kit.uv_sphere("Suspended raindrop", rng.uniform(0.0025, 0.011),
                             (x, y, z), mat, seg=12, rings=8)
        drop.scale.z = rng.uniform(1.02, 2.2) if mat == silver else 1.0
    lettering(camera, shot)
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--shot", type=int, choices=SHOTS)
    parser.add_argument("--samples", type=int, default=80)
    parser.add_argument("--percent", type=int, default=100)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.out.mkdir(parents=True, exist_ok=True)
    for shot in ([args.shot] if args.shot else SHOTS):
        scene = build(shot, args.samples, args.percent)
        scene.render.filepath = str(args.out.resolve() / f"still-{shot}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
