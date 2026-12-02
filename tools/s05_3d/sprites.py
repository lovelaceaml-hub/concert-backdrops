"""Song 5: real volumetric cumulus clouds rendered once in Blender (Cycles volumes) as transparent images, so the
film can fill its sky with them cheaply (each film frame then needs no volume rendering).

Each cloud is a volume: puffs (spheres of density with soft edges) broken up by fractal noise, lit by the low sun
from behind and to the side (a warm silver lining) and by the sky. Two lights: "dawn" (rose and gold, the sun on
the horizon) and "morning" (warm white, the sun up).

    blender -b --factory-startup -P tools/s05_3d/sprites.py -- --out work/s05_sprites [--n 8] [--res 1024] [--samples 96]
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector


def hexrgb(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)


LIGHT = {  # sun elevation, azimuth (0 = straight behind the cloud, away from the camera), colour, energy; sky
    # (fill) colour and strength. The low sun sits behind and to the side of each cloud, so its edges and tops
    # catch a golden rim while the side facing the camera stays in cool blue-violet shadow: contrast and depth.
    "dawn": (9.0, 72.0, "#FFA866", 26.0, "#9C94D0", 1.15),
    "morning": (24.0, 78.0, "#FFE6C0", 20.0, "#A2BEEA", 1.35),
}


def cloud(seed):
    """One cumulus: a cluster of soft puffs (wide base, rising, leaning) eroded by fractal noise, as a volume."""
    r = np.random.default_rng(seed)
    HX, HY, HZ = 3.2, 1.6, 2.4                      # the volume box's half size (cloud units)
    puffs = []
    for i in range(34):
        u = r.random() ** 1.5
        rad = (0.75 - 0.4 * u) * r.uniform(0.7, 1.15)
        puffs.append((r.normal(0, 1.0) * (1 - 0.45 * u) + 0.5 * u, r.normal(0, 0.3), -1.3 + 2.4 * u, rad))
    bpy.ops.mesh.primitive_cube_add(size=2.0)
    dom = bpy.context.active_object
    dom.scale = (HX, HY, HZ)
    m = bpy.data.materials.new(f"cloud {seed}")
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(nd)
    out = nt.nodes["Material Output"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sc = nt.nodes.new("ShaderNodeVectorMath")         # object coordinates in cloud units
    sc.operation = "MULTIPLY"
    sc.inputs[1].default_value = (HX, HY, HZ)
    nt.links.new(tc.outputs["Object"], sc.inputs[0])
    acc = None
    for (x, y, z, rad) in puffs:
        vm = nt.nodes.new("ShaderNodeVectorMath")
        vm.operation = "DISTANCE"
        vm.inputs[1].default_value = (x, y, z)
        nt.links.new(sc.outputs["Vector"], vm.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = rad * 1.25
        mr.inputs["From Max"].default_value = rad * 0.2
        nt.links.new(vm.outputs["Value"], mr.inputs["Value"])
        if acc is None:
            acc = mr.outputs["Result"]
        else:
            mx = nt.nodes.new("ShaderNodeMath")
            mx.operation = "MAXIMUM"
            nt.links.new(acc, mx.inputs[0])
            nt.links.new(mr.outputs["Result"], mx.inputs[1])
            acc = mx.outputs[0]
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["W"].default_value = seed * 3.1
    nz.inputs["Scale"].default_value = 1.6
    nz.inputs["Detail"].default_value = 14.0
    nz.inputs["Roughness"].default_value = 0.65
    nt.links.new(sc.outputs["Vector"], nz.inputs["Vector"])
    er = nt.nodes.new("ShaderNodeMath")
    er.operation = "SUBTRACT"
    nt.links.new(acc, er.inputs[0])
    sh = nt.nodes.new("ShaderNodeMath")
    sh.operation = "MULTIPLY"
    sh.inputs[1].default_value = 1.1
    nt.links.new(nz.outputs["Fac"], sh.inputs[0])
    nt.links.new(sh.outputs[0], er.inputs[1])
    cl = nt.nodes.new("ShaderNodeMapRange")
    cl.inputs["From Min"].default_value = -0.45
    cl.inputs["From Max"].default_value = 0.12
    cl.inputs["To Min"].default_value = 0.0
    cl.inputs["To Max"].default_value = 16.0
    nt.links.new(er.outputs[0], cl.inputs["Value"])
    gt = nt.nodes.new("ShaderNodeMath")               # no stray wisps outside the puffs
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.02
    nt.links.new(acc, gt.inputs[0])
    msk = nt.nodes.new("ShaderNodeMath")
    msk.operation = "MULTIPLY"
    nt.links.new(cl.outputs["Result"], msk.inputs[0])
    nt.links.new(gt.outputs[0], msk.inputs[1])
    vs = nt.nodes.new("ShaderNodeVolumePrincipled")
    vs.inputs["Color"].default_value = hexrgb("#FFFFFF")
    vs.inputs["Anisotropy"].default_value = 0.6
    nt.links.new(msk.outputs[0], vs.inputs["Density"])
    nt.links.new(vs.outputs["Volume"], out.inputs["Volume"])
    dom.data.materials.append(m)
    return dom


def lights(kind):
    el, az, col, energy, skyc, skys = LIGHT[kind]
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = hexrgb(skyc)
    bg.inputs["Strength"].default_value = skys
    L = bpy.data.lights.new("sun", "SUN")
    L.energy = energy
    L.color = hexrgb(col)[:3]
    L.angle = math.radians(2)
    o = bpy.data.objects.new("sun", L)
    bpy.context.scene.collection.objects.link(o)
    e, a = math.radians(el), math.radians(az)
    to_sun = Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))
    o.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="work/s05_sprites")
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--res", type=int, default=1024)
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    for kind in ("dawn", "morning"):
        for i in range(a.n):
            if a.only and a.only != f"{kind}-{i}":
                continue
            bpy.ops.wm.read_factory_settings(use_empty=True)
            sc = bpy.context.scene
            cloud(100 + i)
            lights(kind)
            cd = bpy.data.cameras.new("cam")
            cd.type = "ORTHO"
            cd.ortho_scale = 7.2
            c = bpy.data.objects.new("cam", cd)
            sc.collection.objects.link(c)
            c.location = (0, -30, 0.0)
            c.rotation_euler = (math.radians(90), 0, 0)
            sc.camera = c
            sc.render.engine = "CYCLES"
            sc.cycles.device = "CPU"
            sc.cycles.samples = a.samples
            sc.cycles.use_denoising = True
            sc.cycles.volume_bounces = 2
            sc.cycles.volume_step_rate = 1.0
            sc.render.film_transparent = True
            sc.render.resolution_x = a.res
            sc.render.resolution_y = int(a.res * 0.75)
            sc.view_settings.view_transform = "AgX"
            sc.render.image_settings.file_format = "PNG"
            sc.render.image_settings.color_mode = "RGBA"
            sc.render.filepath = os.path.abspath(os.path.join(a.out, f"cloud-{kind}-{i}.png"))
            bpy.ops.render.render(write_still=True)
            print("SPRITE", sc.render.filepath, flush=True)


if __name__ == "__main__":
    main()
