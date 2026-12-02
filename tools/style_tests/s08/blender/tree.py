"""Song 08, Out of Heaven, Favor From God: "The Blossoming Summit" in real 3D (Blender, Cycles).

Concert bible section 0 "Nine different worlds" (2026-12-02): a mountain top at sunset; light pours down from the sky
like a slow golden waterfall onto one great blossom tree that flowers branch by branch into the glowing evening.
Signature motion: light falling and blossoms bursting. The expressions (Encouragement, Compliment, Gratitude) stand
as lit words in the scene. No homes, streets or villages.

    .tools/blender-5.2.4-linux-x64/blender -b -noaudio --python tools/style_tests/s08/blender/tree.py -- \
        --still 1 --out still-1.png [--samples 48]
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as SC  # noqa: E402  (materials, sky, words, camera helpers)

lin, mat, link = SC.lin, SC.mat, SC.link


def summit_height(x, y):
    """The summit (foreground, the tree stands on its crown) and the ranges beyond."""
    h = 30.0 * math.exp(-((x / 38) ** 2 + (y / 30) ** 2))
    h += 26.0 * math.exp(-(((y - 160) / 40) ** 2)) * (0.6 + 0.4 * math.sin(x * 0.025 + 1.0))
    h += 40.0 * math.exp(-(((y - 260) / 50) ** 2)) * (0.5 + 0.5 * math.sin(x * 0.017 + 2.3))
    return h


def terrain():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=220, size=520, location=(0, 120, 0))
    g = bpy.context.object
    rnd = random.Random(2)
    for v in g.data.vertices:
        x, y = v.co.x, v.co.y + 120.0
        v.co.z = summit_height(x, y) + 0.4 * math.sin(x * 0.4 + y * 0.3) * math.exp(-((x / 60) ** 2 + (y / 60) ** 2)) \
            + rnd.uniform(-0.05, 0.05)
    bpy.ops.object.shade_smooth()
    link(g, mat("rock and grass", base="#5a4634", rough=0.95))


def tree(bloom, rnd, m_bark, m_blooms, m_glow):
    """One great blossom tree on the crown: a trunk and recursive branches (bevelled curves), blossom clusters on
    the branch tips; `bloom` 0..1 is how far it has flowered (branch by branch, from the lowest)."""
    top = Vector((0, 0, summit_height(0, 0) - 0.4))
    tips = []

    def branch(p, d, length, radius, depth):
        q = p + d * length
        cu = bpy.data.curves.new("b", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = radius
        cu.bevel_resolution = 4
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(1)
        mid = (p + q) / 2 + Vector((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 0.2)) * length * 0.3
        for i, (pt, h1, h2) in enumerate(((p, p - d, mid), (q, mid, q + d))):
            bp = sp.bezier_points[i]
            bp.co, bp.handle_left, bp.handle_right = pt, h1, h2
        sp.bezier_points[0].radius = 1.0
        sp.bezier_points[1].radius = 0.6
        ob = bpy.data.objects.new("branch", cu)
        bpy.context.collection.objects.link(ob)
        ob.data.materials.append(m_bark)
        if depth >= 5:
            tips.append((q, depth))
            return
        for k in range(2 if depth > 1 else 3):
            ang = rnd.uniform(0, 2 * math.pi)
            nd = (d * 0.55 + Vector((math.cos(ang), math.sin(ang), 0)) * 0.7 + Vector((0, 0, 0.35))).normalized()
            branch(q, nd, length * rnd.uniform(0.62, 0.78), radius * 0.62, depth + 1)
    branch(top, Vector((0, 0, 1)), 6.5, 0.85, 0)
    # blossom clusters: they open from the lowest tips upward as `bloom` grows
    tips.sort(key=lambda t: t[0].z)
    n_open = int(len(tips) * bloom)
    for i, (q, _) in enumerate(tips):
        opened = i < n_open
        for _ in range(7 if opened else 2):
            p = q + Vector((rnd.gauss(0, 0.9), rnd.gauss(0, 0.9), rnd.gauss(0.2, 0.6)))
            r = rnd.uniform(0.35, 0.65) * (1.0 if opened else 0.4)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=p)
            bpy.ops.object.shade_smooth()
            m = rnd.choice(m_blooms) if opened else m_bark
            link(bpy.context.object, m)
            if opened and rnd.random() < 0.18:
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r * 0.35, location=p)
                link(bpy.context.object, m_glow)
    return top


def falling_light(top, amount, rnd, m_fall, m_drop):
    """The golden waterfall of light pouring from the sky onto the tree: a soft glowing column and drops."""
    if amount <= 0:
        return
    bpy.ops.mesh.primitive_cylinder_add(radius=4.5, depth=140, location=(top.x + 1.0, top.y + 1.0, top.z + 76))
    c = bpy.context.object
    vm = bpy.data.materials.new("falling light")
    vm.use_nodes = True
    nt = vm.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    v = nt.nodes.new("ShaderNodeVolumePrincipled")
    # soft edges: density and glow fall off from the axis of the column (object coordinates, radius 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sx = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sx.inputs[0])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
    nt.links.new(sx.outputs[0], m1.inputs[0]); nt.links.new(sx.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
    nt.links.new(sx.outputs[1], m2.inputs[0]); nt.links.new(sx.outputs[1], m2.inputs[1])
    m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = "ADD"
    nt.links.new(m1.outputs[0], m3.inputs[0]); nt.links.new(m2.outputs[0], m3.inputs[1])
    fall = nt.nodes.new("ShaderNodeMath"); fall.operation = "SUBTRACT"
    fall.inputs[0].default_value = 1.0
    nt.links.new(m3.outputs[0], fall.inputs[1])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.use_clamp = True
    nt.links.new(fall.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 3.0
    d = nt.nodes.new("ShaderNodeMath"); d.operation = "MULTIPLY"
    nt.links.new(pw.outputs[0], d.inputs[0]); d.inputs[1].default_value = 0.012 * amount
    e = nt.nodes.new("ShaderNodeMath"); e.operation = "MULTIPLY"
    nt.links.new(pw.outputs[0], e.inputs[0]); e.inputs[1].default_value = 2.2 * amount
    nt.links.new(d.outputs[0], v.inputs["Density"])
    nt.links.new(e.outputs[0], v.inputs["Emission Strength"])
    v.inputs["Emission Color"].default_value = lin("#ffcf70")
    v.inputs["Color"].default_value = lin("#ffe2a0")
    nt.links.new(v.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
    c.data.materials.append(vm)
    for _ in range(int(500 * amount)):
        p = Vector((top.x + rnd.gauss(0, 3.0), top.y + 3 + rnd.gauss(0, 3.0), top.z + rnd.uniform(4, 90)))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(0.05, 0.16), location=p)
        link(bpy.context.object, m_drop)


def petals(top, n, rnd, m_blooms):
    for _ in range(n):
        p = top + Vector((rnd.gauss(0, 14), rnd.gauss(-6, 10), rnd.uniform(1, 22)))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=rnd.uniform(0.1, 0.22), location=p)
        ob = bpy.context.object
        ob.scale = (1, 0.5, 0.15)
        ob.rotation_euler = (rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3))
        link(ob, rnd.choice(m_blooms))


def build(kind):
    SC.clear()
    rnd = random.Random(8)
    sc = bpy.context.scene
    evening = kind == "3"
    sun_el = {"1": 4.0, "2": 1.2, "3": -3.0}[kind]
    terrain()
    SC.world(sun_el, evening)
    SC.lights(sun_el, evening)
    m_bark = mat("bark", base="#3a2a22", rough=0.85)
    glow = {"1": 0.6, "2": 1.6, "3": 4.0}[kind]
    m_blooms = [mat("bloom%d" % i, base=c, emit=c, strength=glow, rough=0.55, sss=0.4)
                for i, c in enumerate(("#f6a0c8", "#ffd0e0", "#EE62A6", "#fff0f4"))]
    m_glow = mat("bloom light", base="#fff4dc", emit="#ffe0a0", strength=30.0)
    m_drop = mat("drop", base="#fff0c0", emit="#ffd070", strength=40.0)
    bloom = {"1": 0.15, "2": 0.65, "3": 1.0}[kind]
    top = tree(bloom, rnd, m_bark, m_blooms, m_glow)
    falling_light(top, {"1": 0.7, "2": 1.0, "3": 0.45}[kind], rnd, mat("fall", base="#ffe2a0", emit="#ffcf70", strength=2.0),
                  m_drop)
    petals(top, {"1": 40, "2": 220, "3": 420}[kind], rnd, m_blooms)
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = {"1": -0.4, "2": -0.2, "3": 0.2}[kind]
    # the camera looks toward the sunset across the summit, the tree against the sky
    if kind == "1":
        cam = SC.camera((-8, -52, top.z + 7), (2, 0, top.z + 11), 26, 52, 5.6)
        SC.lit_words("Encouragement", Vector((17, -14, top.z + 16)), (math.radians(88), 0, math.radians(-8)), 1.9, cam)
    elif kind == "2":
        cam = SC.camera((9, -46, top.z + 5), (-1, 0, top.z + 11), 26, 46, 5.0)
        SC.lit_words("Compliment", Vector((-17, -14, top.z + 16)), (math.radians(88), 0, math.radians(10)), 1.9, cam)
    else:
        cam = SC.camera((0, -58, top.z + 4), (0, 0, top.z + 15), 26, 58, 6.0)
        SC.lit_words("Gratitude", Vector((-15, -18, top.z + 22)), (math.radians(88), 0, math.radians(8)), 1.7, cam)
        rs = random.Random(5)
        m_star = mat("star", base="#fff6e8", emit="#fff6e8", strength=40)
        for _ in range(400):
            a, e = rs.uniform(-1.3, 1.3), rs.uniform(0.08, 0.7)
            p = Vector((400 * math.sin(a) * math.cos(e), 400 * math.cos(a) * math.cos(e), 400 * math.sin(e)))
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rs.uniform(0.3, 0.8), location=p)
            link(bpy.context.object, m_star)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", default="1")
    ap.add_argument("--out", required=True)
    ap.add_argument("--samples", type=int, default=48)
    a = ap.parse_args(argv)
    build(a.still)
    sc = bpy.context.scene
    sc.cycles.samples = a.samples
    sc.render.filepath = os.path.abspath(a.out)
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
