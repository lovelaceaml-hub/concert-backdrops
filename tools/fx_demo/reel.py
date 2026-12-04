"""Short proofs of every part in engine/blender/fx.py. Runs inside Blender; start it through make_reel.py.

    blender -b -P tools/fx_demo/reel.py -- --out DIR --fonts DIR [--only name] [--still] [--fps 24] [--gpu]

Each proof is a few seconds of a small real 3D scene. They are tests of the parts, not designs for any song.
"""
import argparse
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine" / "blender"))
import fx  # noqa: E402

NINE = ["#FF4B5A", "#FFAF4C", "#FFCD01", "#28BB4A", "#3DB4FF", "#637AFF", "#A768FF", "#FF56AA", "#304D9B"]
WARM = ["#FFD9A0", "#FFB8C6", "#FFE9C4", "#C8B6FF", "#A9E5C0"]


# ------------------------------------------------------------------------------------------------ a small stage
def stage(o, world="#0B0A1E", strength=1.0, samples=24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y = int(1920 * o.scale), int(1080 * o.scale)
    sc.render.resolution_percentage = 100
    sc.render.fps = int(o.fps)
    sc.cycles.samples = max(8, int(samples * getattr(o, "quality", 1.0)))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 4, 12
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    if o.gpu:
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "METAL" if sys.platform == "darwin" else "OPTIX"
            prefs.get_devices()
            for d in prefs.devices:
                d.use = True
            sc.cycles.device = "GPU"
        except Exception as error:
            print("FXDEMO processor render:", error, flush=True)
    w = bpy.data.worlds.new("world")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*fx.rgb(world), 1)
    bg.inputs["Strength"].default_value = strength
    sc.world = w
    cam = fx.link(bpy.data.objects.new("camera", bpy.data.cameras.new("camera")))
    sc.camera = cam
    return sc, cam


def look(cam, pos, target, lens=35, fstop=None):
    cam.location = pos
    cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    if fstop:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = (Vector(target) - Vector(pos)).length
        cam.data.dof.aperture_fstop = fstop
    bpy.context.view_layer.update()


def floor(colour="#0D0B1C", rough=0.2, size=30):
    mesh = bpy.data.meshes.new("floor")
    mesh.from_pydata([(-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)], [], [(0, 1, 2, 3)])
    mesh.materials.append(fx.paper("floor", colour, rough=rough))
    return fx.link(bpy.data.objects.new("floor", mesh))


def land(colour="#15122B", rough=0.7, size=14.0, steps=140, height=0.05, seed=3):
    """Ground with gentle relief and fine grain, so light that crosses it has something to show."""
    rng = np.random.default_rng(seed)
    waves = [(rng.uniform(0.5, 2.4), rng.uniform(0, math.tau), rng.uniform(0, math.tau), rng.uniform(0.3, 1.0)) for _ in range(9)]
    xs = np.linspace(-size, size, steps + 1)
    gx, gy = np.meshgrid(xs, xs, indexing="ij")
    gz = sum(a * np.sin(f * gx * math.cos(d) + f * gy * math.sin(d) + ph) for f, d, ph, a in waves) * height / 3
    verts = np.stack([gx, gy, gz], axis=-1).reshape(-1, 3)
    n = steps + 1
    faces = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(steps) for j in range(steps)]
    mesh = bpy.data.meshes.new("land")
    mesh.from_pydata(verts.tolist(), [], faces)
    mat = fx.paper("land", colour, rough=rough)
    nodes, join = mat.node_tree.nodes, mat.node_tree.links.new
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 60
    grain.inputs["Detail"].default_value = 6
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    join(grain.outputs["Fac"], bump.inputs["Height"])
    join(bump.outputs[0], nodes["Principled BSDF"].inputs["Normal"])
    mesh.materials.append(mat)
    for p in mesh.polygons:
        p.use_smooth = True
    return fx.link(bpy.data.objects.new("land", mesh))


def lamp(name, loc, target, colour, watts, size=0.4, spot=False, mirror=True):
    """mirror=False keeps the lamp's own shape out of polished floors and water (it still lights them)."""
    data = bpy.data.lights.new(name, "SPOT" if spot else "AREA")
    data.energy, data.color = watts, tuple(fx.rgb(colour))
    if spot:
        data.spot_size, data.shadow_soft_size = math.radians(48), 0.02
    else:
        data.size = size
    ob = fx.link(bpy.data.objects.new(name, data))
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    ob.visible_glossy = mirror
    return ob


def pool(name, loc, colour, watts, soft=1.2):
    """A dim pool of coloured light from above, to give the dark some shape (video 18 at 2:07). No hard edge."""
    data = bpy.data.lights.new(name, "POINT")
    data.energy, data.color, data.shadow_soft_size, data.specular_factor = watts, tuple(fx.rgb(colour)), soft, 0.0
    ob = fx.link(bpy.data.objects.new(name, data))
    ob.location = loc
    ob.visible_glossy = False
    return ob


# ------------------------------------------------------------------------------------------------ the proofs
def comets(o):
    """Two lights that go somewhere: bright heads, dim trails | videos 06 (9:01), 04 (0:40), 09 (1:07), 18 (2:33)"""
    sc, cam = stage(o)
    floor()
    a = fx.Comet("gold", lambda t: Vector((-1.7 + 1.05 * t, 0.25 * math.sin(1.2 * t), 0.55 + 0.28 * math.sin(1.3 * t))),
                 "#FFD27A", seconds=1.2)
    b = fx.Comet("rose", lambda t: Vector((1.6 - 0.95 * t, -0.35 + 0.2 * math.sin(0.9 * t + 1), 0.8 - 0.22 * math.sin(1.1 * t + 1))),
                 "#FF8FB2", seconds=1.2, seed=9)
    heads = fx.Stars("heads", np.zeros((2, 3)), 0.09, [fx.rgb("#FFE9C4"), fx.rgb("#FFD0E0")], cam)

    def frame(t):
        look(cam, (0.25 * math.sin(0.3 * t), -3.3, 0.95), (0, 0, 0.55), 35)
        pa = a.frame(t, widen=1.0 + 2.4 * fx.ss(2.3, 3.3, t))        # the gold tail loosens near the end
        pb = b.frame(t)
        heads.face(cam, [pa, pb])
    return 3.6, frame


def answer(o):
    """One light asks, the three nearest answer, and they pass it on | videos 09 (6:00), 07 (0:09), 21 (5:49)"""
    sc, cam = stage(o)
    floor()
    rng = np.random.default_rng(11)
    pts = [Vector((2.6 * (rng.random() - 0.5), 1.6 * (rng.random() - 0.5), 0.35 + 0.5 * rng.random())) for _ in range(16)]
    pts[0] = Vector((-0.9, -0.2, 0.55))
    cols = np.array([fx.rgb(NINE[i % 9]) for i in range(16)])
    lights = fx.Lights("lanterns", pts, 0.045, strength=7, round=True)
    first = fx.nearest(pts[1:], pts[0], 3)
    first = [i + 1 for i in first]
    second = []
    for i in first:
        rest = [k for k in range(16) if k not in (0, *first) and k not in second]
        second.append(rest[fx.nearest([pts[k] for k in rest], pts[i], 1)[0]])
    arcs = [fx.arc(f"arc{k}", pts[0], pts[i], 0.25, "#FFE9C4") for k, i in enumerate(first)]
    arcs2 = [fx.arc(f"arcb{k}", pts[i], pts[j], 0.2, "#FFE9C4") for k, (i, j) in enumerate(zip(first, second))]
    tips = fx.Stars("tips", np.zeros((6, 3)), 0.07, fx.rgb("#FFF4E4"), cam)
    starts = fx.stagger(3, 0.9, 0.22)                                # each answer starts while the last still travels
    starts2 = fx.stagger(3, 2.35, 0.22)

    def frame(t):
        look(cam, (0.3 * math.sin(0.25 * t), -3.4, 1.15), (0, 0, 0.5), 35)
        gain = np.full(16, 0.35)
        hush = fx.ss(0.3, 0.8, t) * (1 - fx.ss(3.4, 4.0, t))
        gain *= np.array(fx.spotlight(16, 0, hush, dim=0.45))
        gain[0] = 0.35 + 1.0 * fx.ss(0.3, 0.8, t)
        tip_pos, tip_gain = [], []
        for (ob, grow), i, s in zip(arcs, first, starts):
            u = fx.ss(s, s + 0.8, t)
            tip_pos.append(grow(u))
            tip_gain.append(math.sin(math.pi * u) ** 0.5 if 0 < u < 1 else 0.0)
            gain[i] = max(gain[i], 0.35 + 1.0 * fx.ss(s + 0.7, s + 1.0, t))
        for (ob, grow), j, s in zip(arcs2, second, starts2):
            u = fx.ss(s, s + 0.7, t)
            tip_pos.append(grow(u))
            tip_gain.append(math.sin(math.pi * u) ** 0.5 if 0 < u < 1 else 0.0)
            gain[j] = max(gain[j], 0.35 + 0.9 * fx.ss(s + 0.6, s + 0.9, t))
        lights.colour(cols, gain)
        tips.face(cam, tip_pos)
        tips.gain(np.array(tip_gain))
    return 4.2, frame


def shadow(o):
    """Light across a fold, and one moving shadow that shows depth | video 08 (0:03 and its lighting plan)"""
    sc, cam = stage(o, "#07061A")
    floor("#1A1410", rough=0.3)
    heart = fx.paper_heart("heart", 0.42, fold=0.3)
    heart.location = (0, 0, 0.6)
    look(cam, (0.0, -2.1, 0.75), (0, 0, 0.62), 50)
    fx.three_light((0, 0, 0.6), cam, key=120)
    lamp("lamp across the fold", (-1.5, -1.0, 1.25), (0, 0, 0.62), "#FFD9A0", 55, spot=True)
    star = fx.paper_star("star", 0.07)

    def frame(t):
        look(cam, (0.18 * math.sin(0.5 * t), -2.1, 0.75), (0, 0, 0.62), 50)
        u = t / 3.6
        star.location = (-0.95 + 0.42 * u, -0.62 + 0.25 * u, 1.18 - 0.62 * u)   # it crosses the lamp's beam
        star.rotation_euler = (0.6 * t, 0.2, 1.4 * t)
    return 3.6, frame


def sweep(o):
    """A colour spreads from one place and stays; one shape keeps still | videos 14 (4:57), 13 (0:06), 23"""
    sc, cam = stage(o, "#141033")
    ground = floor("#2B2540", rough=0.7)
    socks = [fx.add_sweep(ground.data.materials[0], (0, 0, 0), "#FF9C7A", soft=0.9)]
    for k, (y, h, col) in enumerate(((3.2, 0.7, "#2E2748"), (5.2, 1.1, "#3A3158"), (7.6, 1.6, "#4A416C"))):
        r = fx.ridge(f"ridge{k}", 22, h, 1.2, seed=k + 3, colour=col)
        r.location = (0, y, 0)
        socks.append(fx.add_sweep(r.data.materials[0], (0, 0, 0), ("#FFB48A", "#FFC9A0", "#FFE0BC")[k], soft=1.2))
    heart = fx.paper_heart("heart", 0.3, fold=0.25, mat=fx.paper("heart", "#FFF4E4", glow=0.6))
    heart.location = (0, 0, 0.42)
    lamp("soft sky", (0, -2, 5), (0, 2, 0), "#B9A8FF", 900, size=6)

    def frame(t):
        look(cam, (0.5 - 0.25 * t, -3.0 + 0.12 * t, 0.9), (0, 1.2, 0.55), 32)
        for s in socks:
            s["front"].default_value = 11.0 * fx.ss(0.5, 3.4, t)
    return 3.8, frame


def lettering(o):
    """Three ways for words to arrive, and leaving in order | videos 15 (0:09, 1:10, 3:28), 07 (4:14), 11 (11:24)"""
    sc, cam = stage(o, "#0B0A1E")
    floor()
    look(cam, (0, -3.0, 0.75), (0, 0, 0.72), 40)
    italic = Path(o.fonts) / "cormorant-garamond-latin-600-italic.ttf"
    caps = Path(o.fonts) / "jost-latin-500-normal.ttf"
    name = fx.Line("name", "GREETING", caps, 0.085, (0, 0, 1.12), accent=NINE[0], spacing=1.5)
    phrase = fx.Line("phrase", "“How are you?”", italic, 0.2, (0, 0, 0.78), accent=NINE[0], strength=3.5)
    words, x = [], -0.86
    for i, w in enumerate("The first phrase to peace.".split()):
        ln = fx.Line(f"w{i}", w, italic, 0.085, (0, 0, 0.42), core="#E8E4FF")
        bpy.context.view_layer.update()
        width = ln.ob.dimensions.x
        ln.home = Vector((x + width / 2, 0, 0.42))
        ln.ob.location = ln.home
        x += width + 0.045
        words.append(ln)
    for ln in (name, phrase, *words):
        ln.ob.hide_render = True
    starts = fx.stagger(len(words), 2.5, 0.16)

    def frame(t):
        look(cam, (0.12 * math.sin(0.4 * t), -3.0, 0.75), (0, 0, 0.72), 40)
        name.drop(t, 0.2)                                            # one soft overshoot
        phrase.write(t, 0.9, 1.4)                                    # the colour trails the writing, then settles
        for ln, s in zip(words, starts):
            ln.rise(t, s)                                            # each word comes up in turn
        phrase.leave(t, 5.0)                                         # the big line leaves first
        name.leave(t, 5.25)
        for ln in words:
            ln.leave(t, 5.5)
    return 6.4, frame


def ring(o):
    """Thirty paper stars round one heart; the near ones sweep past faster | video 16 (0:05, 2:03)"""
    sc, cam = stage(o, "#0B0A1E")
    floor("#16121F", rough=0.25)
    heart = fx.paper_heart("heart", 0.36, fold=0.28, mat=fx.paper("heart", "#FFF1DC"))
    heart.location = (0, 0, 0.62)
    src = fx.paper_star("paper star", 0.06, mat=fx.paper("star", "#FFE9C4", glow=0.4))
    src.hide_render = True
    copies, spin = fx.ring_of(src, 30, 1.25, height=0.32)
    for i, c in enumerate(copies):
        c.location.z += 0.62
    look(cam, (0.0, -3.4, 0.85), (0, 0, 0.62), 40)
    fx.three_light((0, 0, 0.62), cam, key=200)
    lamp("front", (-1.4, -2.2, 1.5), (0, 0, 0.6), "#FFD9A0", 160, size=0.8)
    lamp("front right", (1.6, -2.0, 0.9), (0, 0, 0.6), "#C8B6FF", 50, size=1.0)

    def frame(t):
        a = math.radians(-22 + 44 * fx.ss(0, 4.0, t)) - math.pi / 2
        look(cam, (3.4 * math.cos(a), 3.4 * math.sin(a), 0.85), (0, 0, 0.62), 40, fstop=2.8)
        spin(t)
    return 4.0, frame


def reveal(o):
    """A leaf passes the lens and the scene behind it has changed | videos 17 (0:07 to 0:10), 11 (6:59)"""
    sc, cam = stage(o, "#06051A")
    floor("#16121F", rough=0.25)
    heart = fx.paper_heart("heart", 0.36, fold=0.28)
    heart.location = (0, 0, 0.62)
    cold = lamp("cold", (1.5, -1.5, 1.8), (0, 0, 0.6), "#7D8CFF", 40, size=1.0)
    warm = lamp("warm", (-1.3, -1.2, 1.5), (0, 0, 0.6), "#FFD0A0", 160, size=0.6)
    lights, twinkle = fx.sparkle_tiers("sparkle", (-2.5, 0.3, 0.1), (2.5, 3.5, 2.2), WARM, far=30, fine=160)
    lf = fx.leaf("leaf", 0.8, 0.34)
    lamp("on the leaf", (-0.6, -3.2, 1.3), (0, -2.3, 0.8), "#FFD9A0", 14, size=0.5)

    def frame(t):
        look(cam, (0.1 * t - 0.2, -2.6 + 0.08 * t, 0.8), (0, 0, 0.62), 40)
        u = (t - 0.9) / 1.5                                           # the leaf crosses from 0.9 s to 2.4 s
        lf.location = fx.in_front(cam, -2.6 + 5.2 * u, 0.1 * math.sin(3 * u), 0.3)
        lf.rotation_euler = (cam.rotation_euler.x - 1.45, 0.5 * u, cam.rotation_euler.z + 0.5 + 0.8 * u)
        lf.hide_render = not (-0.1 < u < 1.1)
        changed = 1.0 if t >= 1.65 else 0.0                           # the change happens while the leaf covers it
        warm.data.energy = 160 * changed
        cold.data.energy = 40 * (1 - changed) + 6
        twinkle(t, level=changed)
    return 3.8, frame


def horizon(o):
    """A band of light pinched between two dark shapes, with dim blue in the dark | video 18 (0:13 to 2:37)"""
    sc, cam = stage(o, "#04040F")
    floor("#070816", rough=0.22)
    land = fx.ridge("land", 40, 1.0, 2.0, seed=4, colour="#07081A")
    land.location = (0, 9, 0)
    cloud = fx.ridge("cloud", 40, 1.5, 2.0, seed=8, colour="#090A1E")
    cloud.location = (0, 9.5, 2.55)
    cloud.rotation_euler = (0, math.pi, 0)                           # hung upside down: the dark above the band
    above = bpy.data.meshes.new("dark above")                         # the cloud's body, up and out of the picture
    above.from_pydata([(-20, 9.5, 2.55), (20, 9.5, 2.55), (20, 9.5, 8), (-20, 9.5, 8)], [], [(0, 1, 2, 3)])
    above.materials.append(cloud.data.materials[0])
    fx.link(bpy.data.objects.new("dark above", above))
    band, power = fx.glow_patch("band", "#FFC58A", 1.0, falloff=1.5)
    band.location = (0, 13, 1.25)
    band.scale = (17, 1, 1.9)
    lamp("blue pool low", (-3, 3, 1.2), (0, 6, 0), "#3C5CFF", 320, size=4)
    lamp("blue pool high", (3, 5.5, 1.6), (2, 9.5, 2.3), "#4C6CFF", 240, size=3)
    c = fx.Comet("comet", lambda t: Vector((-4.5 + 2.6 * t, 7.5, 1.32 + 0.12 * math.sin(0.9 * t))), "#FFF1C8", head=0.04,
                 seconds=1.3, spread=0.07, strength=14)

    def frame(t):
        look(cam, (-0.6 + 0.35 * t, -1.5, 1.0), (0, 9, 1.75), 45)
        power.default_value = 0.6 + 1.5 * fx.ss(0.3, 3.2, t)
        c.frame(t, widen=1 + 2.0 * fx.ss(2.0, 3.2, t))
    return 3.8, frame


def drawing(o):
    """A line draws itself, takes one colour, and becomes the real thing | video 10 (0:20 to 0:28)"""
    sc, cam = stage(o, "#0B0A1E")
    floor("#16121F", rough=0.3)
    page = fx.link(bpy.data.objects.new("page", bpy.data.meshes.new("page")))
    page.data.from_pydata([(-0.7, 0, 0.15), (0.7, 0, 0.15), (0.7, 0, 1.15), (-0.7, 0, 1.15)], [], [(0, 1, 2, 3)])
    page.data.materials.append(fx.paper("page", "#F4E8D2"))
    pts = [(x, -0.004, z + 0.68) for x, z in fx.heart_points(90, 0.34)]
    line, draw = fx.outline("pencil", pts, "#5A4636", width=0.0035, strength=0.0)
    line.data.materials[0] = fx.paper("pencil", "#4A382C")
    fill = bpy.data.meshes.new("fill")
    fill.from_pydata([(0, -0.002, 0.66)] + [(x, -0.002, z) for x, _, z in pts], [],
                     [(0, 1 + i, 1 + (i + 1) % len(pts)) for i in range(len(pts))])
    mat = fx.paper("fill", "#F4E8D2")
    fill.materials.append(mat)
    fx.link(bpy.data.objects.new("fill", fill))
    base = mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"]
    cream, coral = fx.rgb("#F4E8D2"), fx.rgb("#EB616B")
    heart = fx.paper_heart("heart", 0.34, fold=0.3, mat=fx.paper("coral paper", "#EB616B"))
    lamp("lamp", (-1.2, -1.6, 1.6), (0, 0, 0.7), "#FFD9A0", 150, size=0.6)
    lamp("fill", (1.5, -1.5, 0.6), (0, 0, 0.7), "#9C8CFF", 25, size=1.2)

    def frame(t):
        look(cam, (0.1 * math.sin(0.5 * t), -2.3 + 0.05 * t, 0.72), (0, 0, 0.68), 45)
        draw(fx.ss(0.2, 1.7, t))
        k = fx.ss(1.8, 2.5, t)
        base.default_value = (*(cream * (1 - k) + coral * k), 1)
        lift = fx.ss(2.7, 4.0, t)
        heart.hide_render = lift <= 0.0
        heart.location = (0, -0.01 - 0.45 * lift, 0.68 + 0.08 * lift)
        heart.rotation_euler = (0, 0, 0.5 * lift)
    return 4.4, frame


def sparkle(o):
    """Sparkle in three sizes with a few eight-armed stars, in many colours that agree | video 03 (2:58)"""
    sc, cam = stage(o, "#06121A")
    floor("#081820", rough=0.2)
    heart = fx.paper_heart("heart", 0.3, fold=0.28, mat=fx.paper("heart", "#FFF1DC"))
    heart.location = (0, 0, 0.6)
    lamp("lamp", (-1.2, -1.6, 1.6), (0, 0, 0.6), "#FFD9A0", 110, size=0.6)
    palette = ["#9FE8C8", "#FFA896", "#FFE2A0", "#FF9CC8", "#FFF4E4", "#9CC8FF"]
    lights, twinkle = fx.sparkle_tiers("sparkle", (-2.4, -1.6, 0.05), (2.4, 4.5, 2.4), palette, far=60, fine=420)
    rng = np.random.default_rng(5)
    hero = np.array([[-1.1, 1.2, 1.5], [0.9, 0.6, 1.25], [1.5, 2.2, 0.7], [-0.6, 2.6, 0.9], [0.2, 1.6, 1.9]])
    stars = fx.Stars("hero stars", hero, 0.2, [fx.rgb(palette[i]) for i in (0, 1, 2, 3, 5)], cam, eight=True, strength=9)
    phase = rng.random(5) * math.tau

    def frame(t):
        look(cam, (0.5 * math.sin(0.35 * t), -2.9, 0.8), (0, 0, 0.62), 40, fstop=1.6)
        twinkle(t, level=0.5 + 0.5 * fx.ss(0.3, 2.2, t), drift=(0.02, 0.0, 0.015))
        stars.face(cam)
        stars.gain(0.45 + 0.55 * np.sin(1.6 * t + phase) ** 2)
    return 4.0, frame


def _figures(o, style, world, ground):
    sc, cam = stage(o, world)
    floor(ground, rough=0.15)
    look(cam, (0.0, -5.2, 1.15), (0, 0, 0.95), 40)
    heart = fx.paper_heart("heart shape", 0.62, fold=0.35)
    heart.location = (-1.35, 0, 1.0)
    person = fx.robed_figure("robed shape", 1.75)
    person.location = (0.95, 0, 0)
    bpy.context.view_layer.update()
    a = fx.LightFigure("heart of light", heart, style, cam, size=0.007)
    b = fx.LightFigure("figure of light", person, style, cam, size=0.007)
    lights, twinkle = fx.sparkle_tiers("far stars", (-6, 3, 0.2), (6, 9, 5), ["#FFFFFF", "#C8D8FF", "#FFE9C4"], far=12, fine=300,
                                       strength=3)

    def frame(t):
        ang = math.radians(-14 + 28 * fx.ss(0, 4.4, t)) - math.pi / 2
        look(cam, (5.2 * math.cos(ang), 5.2 * math.sin(ang), 1.15), (0, 0, 0.95), 40)
        a.frame(t, cam, fx.ss(0.2, 2.2, t))                           # the heart forms first
        b.frame(t, cam, fx.ss(1.0, 3.2, t))                           # then the figure answers
        twinkle(t)
    return 4.4, frame


def figure_constellation(o):
    """Figures of light: a warm outline, anchor stars and fine threads | video 24 (5:10 to 5:31)"""
    return _figures(o, "constellation", "#07103A", "#060A24")


def figure_pixels(o):
    """Figures of light: blue-white points on an even grid | video 19 (from 2:50)"""
    return _figures(o, "pixels", "#080A30", "#05061E")


def figure_glitter(o):
    """Figures of light: rose and gold glitter rising from the ground | video 20 (5:10 to 5:22)"""
    return _figures(o, "glitter", "#2A1A5A", "#3A2A70")


def opening(o):
    """Rough dark edges frame a lit subject and open as we come through | video 22 (1:43, 3:42)"""
    sc, cam = stage(o, "#E9CF96", strength=1.1)
    floor("#C9A866", rough=0.8)
    heart = fx.paper_heart("heart", 0.34, fold=0.3, mat=fx.paper("heart", "#EB616B"))
    heart.location = (0, 3.2, 0.75)
    lamp("sun", (2.5, 1.0, 3.5), (0, 3.2, 0.7), "#FFE2B0", 900, size=1.5)
    mouth = fx.cave_mouth("mouth", radius=0.5, depth=1.2, colour="#2A1F12")
    mouth.location = (0, 0.35, 0.75)

    def frame(t):
        look(cam, (0.06 * math.sin(0.6 * t), -1.7 + 0.3 * t, 0.75), (0, 3.2, 0.75), 30)
        s = 0.62 + 0.55 * fx.ss(0.3, 3.8, t)
        mouth.scale = (s, 1, s)
    return 4.0, frame


# ------------------------------------------------------------------------------------------------ the second set
# Anthony, 2026-12-04: "make sure they are high quality high fidelity highly dynamic, high depth, luxurious, maximum
# effort and design and details and features. i dont want cheap designs". So these proofs share a small world with
# real depth (things near the lens, the subject, hanging stars at several distances, far ridges, a sky), fine
# materials (paper with fibre, gold leaf, dark lacquer), a lens that focuses, and a camera that travels.
def lacquer(colour="#0A0918", size=40.0, rough=0.16, flecks=0.5):
    """A dark lacquered floor: it mirrors the lights softly, unevenly as a hand-polished surface does, and has
    fine gold dust under the lacquer that catches as the camera moves."""
    mesh = bpy.data.meshes.new("floor")
    mesh.from_pydata([(-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)], [], [(0, 1, 2, 3)])
    mat = fx.paper("floor", colour, rough=rough)
    nodes, join = mat.node_tree.nodes, mat.node_tree.links.new
    shader = nodes["Principled BSDF"]
    coord = nodes.new("ShaderNodeTexCoord")
    worn = nodes.new("ShaderNodeTexNoise")
    worn.inputs["Scale"].default_value = 1.6
    worn.inputs["Detail"].default_value = 5
    join(coord.outputs["Object"], worn.inputs["Vector"])
    vary = nodes.new("ShaderNodeMapRange")
    vary.inputs["To Min"].default_value, vary.inputs["To Max"].default_value = rough * 0.55, rough * 1.9
    join(worn.outputs["Fac"], vary.inputs["Value"])
    join(vary.outputs[0], shader.inputs["Roughness"])
    shader.inputs["Coat Weight"].default_value = 0.6
    shader.inputs["Coat Roughness"].default_value = 0.04
    dust = nodes.new("ShaderNodeTexVoronoi")
    dust.inputs["Scale"].default_value = 180
    join(coord.outputs["Object"], dust.inputs["Vector"])
    spark = nodes.new("ShaderNodeMapRange")
    spark.inputs["From Min"].default_value, spark.inputs["From Max"].default_value = 0.0, 0.05
    spark.inputs["To Min"].default_value, spark.inputs["To Max"].default_value = flecks, 0.0
    join(dust.outputs["Distance"], spark.inputs["Value"])
    join(spark.outputs[0], shader.inputs["Emission Strength"])
    shader.inputs["Emission Color"].default_value = (*fx.rgb("#FFCF85"), 1)
    mesh.materials.append(mat)
    return fx.link(bpy.data.objects.new("floor", mesh))


def far_world(band="#FF9E6E", power=0.55, tones=("#141233", "#1C1840", "#272050"), sky=True, seed=3, far=1.0):
    """The far layers: three ridges that pale with distance, a low band of warm light pinched behind them
    (video 18), and a sky of sparkle in three sizes. Returns (band power socket, twinkle)."""
    for k, (y, h, col) in enumerate(zip((7.5, 10.0, 13.0), (0.7, 1.15, 1.7), tones)):
        r = fx.ridge(f"ridge{k}", 44, h, 1.2, seed=seed + k, colour=col)
        r.location, r.scale = (0, y * far, 0), (far, far, far)
    glow, socket = fx.glow_patch("horizon band", band, power, falloff=1.7)
    glow.location, glow.scale = (0, 16 * far, 1.6 * far), (20 * far, 1, 2.6 * far)
    glow.visible_glossy = False
    twinkle = None
    if sky:
        deep = fx.galaxy(low="#0C0F33", high="#03030D", band=(0.3, -0.35, 0.88), width=0.36, strength=0.8, seed=seed)
        _, near = fx.sparkle_tiers("sky", (-9, 3.5, 1.4), (9, 14, 7.5), ["#FFE9C4", "#C8D8FF", "#FFD9F2", "#FFF4E4"],
                                   far=46, fine=380, strength=3.2, seed=seed)

        def twinkle(t, level=1.0, *more):                             # the far sky scintillates; the near sparkle drifts
            deep["clock"].default_value = t
            deep["level"].default_value = 0.8 * (0.35 + 0.65 * min(1.0, level))
            near(t, level, *more)
    return socket, twinkle


def hang_stars(count=34, seed=2, keep_clear=0.85, near=6):
    """Paper and gold-leaf stars hung on fine threads at many distances, a few close to the lens: as the camera
    travels they slide past one another, which is what tells the eye how deep the place is (video 16).
    Returns update(t): each one turns slowly on its thread and sways a little, at its own pace."""
    rng = np.random.default_rng(seed)
    mats = [fx.gold("gold leaf star", "#E9B566", rough=0.26, glow=0.05), fx.paper("cream star", "#F6E7C8", glow=0.06, fibre=0.4),
            fx.gold("rose gold star", "#EBA98C", rough=0.3, glow=0.05), fx.paper("rose star", "#F4C1B4", glow=0.06, fibre=0.4)]
    thread = fx.paper("thread", "#3E3644", rough=0.8)                 # fine and dark: felt more than seen
    items = []
    for i in range(count):
        close = i < near
        for _ in range(40):
            x = rng.uniform(-3.4, 3.4) if not close else rng.choice((-1, 1)) * rng.uniform(0.45, 1.3)
            y = rng.uniform(-0.8, 5.5) if not close else rng.uniform(-2.5, -1.6)
            if abs(x) > keep_clear or y > 1.2:
                break
        z = rng.uniform(0.35, 2.5) if not close else rng.uniform(0.45, 1.5)
        size = rng.uniform(0.035, 0.08) * (0.7 if close else 1.0)
        holder = fx.link(bpy.data.objects.new(f"hung star {i}", None))
        holder.location = (x, y, 4.2)
        star = fx.paper_star(f"hung star {i}", size, depth=size * 0.26, mat=mats[int(rng.integers(0, 4))])
        star.parent = holder
        star.location = (0, 0, z - 4.2)
        cu = bpy.data.curves.new(f"thread {i}", "CURVE")
        cu.dimensions = "3D"
        sp = cu.splines.new("POLY")
        sp.points.add(1)
        sp.points[0].co, sp.points[1].co = (0, 0, 0, 1), (0, 0, z - 4.2 + size, 1)
        cu.bevel_depth = 0.0005
        cu.materials.append(thread)
        fx.link(bpy.data.objects.new(f"thread {i}", cu)).parent = holder
        items.append((holder, star, rng.uniform(0, math.tau), rng.uniform(0.12, 0.5) * rng.choice((-1, 1)),
                      rng.uniform(0, math.tau), rng.uniform(0.25, 0.6), rng.uniform(0.008, 0.02)))

    def update(t):
        for holder, star, phase, rate, sway, pace, far in items:
            star.rotation_euler = (0, 0, phase + rate * t)
            holder.rotation_euler = (far * math.sin(pace * t + sway), far * math.cos(pace * 0.8 * t + sway), 0)
    update(0.0)
    return update


def _hero(cam, colour="#F0705A", size=0.3, at=(0, 0, 0.62), key=170.0, side=90.0, watts=4.0):
    """The heart every proof of the second set is built round: fx.lantern_heart, a round paper lantern with a
    flame inside, cane hoops, gold wires and a tassel. The scene's lamps are kept off its paper, so it is lit from
    within; they still catch its gold and its silk (video 08).
    Returns its paper shell (the part that blocks light). _hero.shine(watts) sets the flame; _hero.root moves it."""
    at = Vector(at)
    made = fx.lantern_heart("heart", size, colour, watts=watts)
    made["root"].location = at
    look(cam, (0, -3.2, 0.9), at, 35)
    high, fill, _ = fx.three_light(at, cam, key=key * 0.45)
    high.visible_glossy = False                                       # the key lights the floor but is not mirrored in it
    not_paper = bpy.data.collections.new("lit by the stage, all but the heart's paper")
    for lit in (high, fill):
        lit.light_linking.receiver_collection = not_paper
    not_paper.objects.link(made["shell"])
    not_paper.collection_objects[0].light_linking.link_state = "EXCLUDE"
    only = bpy.data.collections.new("lit by the heart's own lamps")   # these touch the heart's gold and silk, nothing else
    for ob in made["parts"]:
        if ob.type != "LIGHT" and ob is not made["shell"]:
            only.objects.link(ob)
    for ob in (lamp("across the heart", at + Vector((-1.7, -0.8, 0.35)), at, "#FFC890", side * 0.5, size=0.35),
               lamp("in the shadow", at + Vector((1.8, -1.5, -0.1)), at, "#8E7BD6", side * 0.1, size=1.2)):
        ob.light_linking.receiver_collection = only
    inside = {ob.data for ob in made["parts"] if ob.type == "LIGHT"}
    _hero.lamps = [(ob.data, ob.data.energy) for ob in bpy.data.objects if ob.type == "LIGHT" and ob.data not in inside]
    _hero.flame, _hero.root, _hero.shine = made["flame"], made["root"], made["shine"]
    return made["shell"]


def burst(o):
    """A burst of glitter on the downbeat, then a sweep across the foreground | videos 20 (5:18), 23 (3:03, kept warm)"""
    sc, cam = stage(o, samples=40)
    lacquer()
    band, twinkle = far_world()
    stars = hang_stars()
    _hero(cam)
    behind = fx.Burst("behind", ["#FFB84A", "#FFD27A", "#E8962C", "#FFA880"], cam, count=2600, speed=2.1, glints=22,
                      size=0.0036, seed=8, dust=14000, spokes=44, strength=7)
    dust = fx.Burst("fine dust", ["#FFE2A8", "#F6C46A"], cam, count=5000, speed=1.1, drag=1.6, life=4.2, size=0.0011,
                    glints=0, sink=0.03, strength=9, seed=5, grain=True)
    across = fx.Burst("across", ["#FFE2A8", "#FFC860", "#FFB8C6"], cam, count=2200, speed=3.0, drag=0.3,
                      direction=(1, 0.16, 0.05), spread=14, life=2.6, glints=14, sink=0.02, size=0.0022, soft=1.0,
                      over=0.9, swirl=0.1, wide=0.15, shutter=0.012, strength=22, seed=21, dust=7000)
    flash, power = fx.glow_patch("flash", "#FFB870", 0.0, falloff=3.2)
    flash.location, flash.scale = (0, 1.2, 0.7), (1.5, 1, 1.5)
    pop = pool("the burst's light", (0, 0.6, 0.8), "#FFC27A", 0.0, soft=0.3)

    def frame(t):
        back = 0.55 * fx.swell(t, 0.95, 0.12, 2.2)                    # the camera is pushed back by the burst, then eases in
        a = math.radians(-9 + 22 * fx.ss(0.0, 5.0, t))
        look(cam, (3.3 * math.sin(a), -3.3 * math.cos(a) + 0.28 * t * 0.3 - back, 0.82 + 0.1 * back + 0.03 * t),
             (0, 0, 0.64), 35, fstop=2.4)
        hit = fx.swell(t, 0.9, 0.08, 1.6)
        behind.frame(t, 0.9, (0, 0.4, 0.7), cam)
        dust.frame(t, 0.9, (0, 0.4, 0.7), cam)
        across.frame(t, 2.6, (-1.7, -1.6, 0.5), cam)
        power.default_value = 0.8 * hit
        pop.data.energy = 420 * hit
        band.default_value = 0.45 + 0.5 * hit
        twinkle(t, 0.55 + 0.45 * fx.ss(0.9, 1.4, t))
        stars(t)
    return 5.0, frame


def wave(o):
    """A wave of glow rolls out over a dark lake from under the heart: every lantern it reaches kindles, and the lake stays warmer | bible section 3; videos 14 (4:57), 23"""
    sc, cam = stage(o, "#050818", samples=44)
    sock, cool_band, sky, rng = night_lake(band="#5868D8", power=0.3, tones=("#0B0D2A", "#111436", "#181B44"), moon=0.01)
    lake_mat = bpy.data.objects["lake"].data.materials[0]
    at = Vector((0, 0, 0.8))
    _hero(cam, at=at, size=0.26, key=30, side=22)
    warm_band, warm_power = fx.glow_patch("warm band", "#FF9E6E", 0.0, falloff=1.7)
    warm_band.location, warm_band.scale = (0, 79.5, 8.0), (100, 1, 14)   # mirrored in the lake, as the cool band is
    hung = hang_stars(20, seed=5, near=4)
    kits = [lantern_kit(c, glow=0.0) for c in ("#FFA94D", "#FFBE6A", "#FF9A5A")]
    spots = []
    while len(spots) < 64:                                            # unlit paper lanterns afloat, thinning with distance
        r, a = 1.1 + 8.5 * rng.random() ** 1.2, rng.uniform(0, math.tau)
        x, y = r * math.cos(a), r * math.sin(a)
        if all(math.hypot(x - a_, y - b_) > 0.5 for a_, b_ in spots) and not (abs(x - 0.4) < 0.8 and y < -1.6):
            spots.append((x, y))
    row = []
    for k, (x, y) in enumerate(spots):
        holder, flame = lantern(kits[k % 3], f"lantern {k:02d}", (x, y, 0.0), turn=rng.uniform(0, math.tau), watts=0.0)
        row.append((holder, flame, rng.uniform(0, math.tau), rng.uniform(0.7, 1.3), math.hypot(x, y)))
    n_far = 700                                                       # and hundreds more, out to the far shore
    fx_, fy = rng.uniform(-34, 34, n_far), -2.0 + 42.0 * rng.random(n_far) ** 0.8
    far_r = np.hypot(fx_, fy)
    keep = far_r > 9.5
    fx_, fy, far_r, n_far = fx_[keep], fy[keep], far_r[keep], int(keep.sum())
    far_lights = fx.Lights("far lanterns", np.stack([fx_, fy, np.full(n_far, 0.1)], axis=1), rng.uniform(0.045, 0.062, n_far),
                           strength=1.15)
    far_col = np.array([fx.rgb(c) for c in ("#FF9440", "#FFA552", "#FF8648", "#FFB060")])[rng.integers(0, 4, n_far)]
    far_base, far_rate, far_phase = rng.uniform(0.55, 1.0, n_far), rng.uniform(4.0, 9.0, n_far), rng.uniform(0, math.tau, n_far)
    # paper hearts and gold-leaf stars afloat: the wave crosses them and leaves them warmer
    afloat = [fx.paper("afloat paper", "#6C6498", rough=0.5, fibre=0.5), fx.gold("afloat gold", "#B89A6A", rough=0.3)]
    for i in range(260):
        r, a = 0.6 + 6.5 * rng.random() ** 0.9, rng.uniform(0, math.tau)
        if rng.random() < 0.35:
            ob = fx.paper_star(f"afloat {i}", size=rng.uniform(0.035, 0.075), mat=afloat[1])
        else:
            ob = fx.paper_heart(f"afloat {i}", rng.uniform(0.03, 0.06), fold=0.12, mat=afloat[0])
        ob.location = (r * math.cos(a), r * math.sin(a), 0.005)
        ob.rotation_euler = (math.pi / 2 + rng.uniform(-0.05, 0.05), 0, rng.uniform(0, math.tau))
    drive = [(fx.add_sweep(m, (0, 0, 0), warm, soft=1.2), fx.add_wave(m, (0, 0, 0), "#FFB45E", strength=power), amount)
             for m, warm, amount, power in ((afloat[0], "#FFC98A", 0.9, 1.5), (afloat[1], "#FFD08A", 0.5, 1.1))]
    ring = fx.add_wave(lake_mat, (0, 0, 0), "#FFA850", width=2.4, front=0.7, crest=0.3, strength=0.55, grain=30.0)
    glow = pool("the wave's own light", (0, 0.1, 0.35), "#FFB870", 0.0, soft=0.3)
    near = fx.Flakes("near", ["#BFD0FF", "#FFE2B0", "#FFC8E0"], count=20)
    t0 = 1.1

    def frame(t):
        up = fx.ss(0.8, 6.0, t)                                         # low over the water, then up and back as the wave opens
        eye = Vector((0.8 - 0.3 * up, -3.3 - 2.3 * up, 0.5 + 1.9 * up))
        look(cam, eye, (0, 0.6 * up, 0.72 - 0.3 * up), 40 - 8 * up, fstop=2.0 + 2.6 * up)
        cam.data.dof.focus_distance = (at - eye).length
        since = max(0.0, t - t0)
        reach = 2.6 * since + 0.75 * since * since if t > t0 else -10.0
        after = fx.ss(t0, t0 + 2.4, t)
        hit = fx.swell(t, t0, 0.1, 1.6)
        _hero.shine(1.1 + 1.3 * hit + 0.9 * after)
        for data, base in _hero.lamps:
            data.energy = base * (0.8 + 0.4 * after)
        sock["clock"].default_value = t
        sock["ripple"].default_value = 0.5 + 0.8 * fx.swell(t, t0 + 0.15, 0.25, 2.4)
        ring["radius"].default_value = reach
        ring["gain"].default_value = fx.ss(t0, t0 + 0.25, t) * (1.0 - fx.ss(t0 + 3.4, t0 + 4.8, t))
        for sweep, wav, amount in drive:
            wav["radius"].default_value = reach
            wav["gain"].default_value = fx.ss(t0, t0 + 0.25, t) * (1.0 - fx.ss(t0 + 3.0, t0 + 4.4, t))
            sweep["front"].default_value = reach - 0.4
            sweep["amount"].default_value = amount
        for holder, flame, phase, pace, r in row:
            holder.location.z = 0.006 * math.sin(pace * 1.1 * t + phase)
            holder.rotation_euler.x = 0.02 * math.sin(pace * 0.9 * t + phase)
            lit = fx.ss(r - 0.5, r + 0.3, reach)
            flare = max(0.0, 1.0 - abs(reach - r) / 1.5)
            flame.energy = 6.0 * (lit * (0.86 + 0.14 * math.sin(pace * 7.0 * t + phase) * math.sin(pace * 2.3 * t)) + 1.3 * flare)
        far_lit = np.clip((reach - far_r + 1.0) / 2.0, 0, 1)
        far_lights.colour(far_col, far_lit * far_base * (0.88 + 0.12 * np.sin(far_rate * t + far_phase))
                          + 0.8 * np.clip(1.0 - np.abs(reach - far_r) / 2.5, 0, 1))
        glow.data.energy = 200 * hit + 30 * after
        cool_band.default_value = 0.3 * (1 - after)
        warm_power.default_value = 0.6 * after
        sky(t, 0.45 + 0.4 * after)
        hung(t)
        near.frame(t, cam, 0.3, clear=[tuple(at)], radius=0.24)
    return 6.0, frame


def confetti(o):
    """Nine-colour paper confetti with gold leaf among it: thrown on the downbeat, falling as paper falls, coming to rest | bible sections 3 and 6"""
    sc, cam = stage(o, samples=40)
    lacquer("#12102A", rough=0.3)
    band, twinkle = far_world()
    stars = hang_stars(26, seed=6)
    shell = _hero(cam, at=(0, 0.3, 0.55), size=0.26)
    no_paper = bpy.data.collections.new("on the confetti: all but the heart's paper")
    no_paper.objects.link(shell)
    no_paper.collection_objects[0].light_linking.link_state = "EXCLUDE"
    for ob in (lamp("above", (0.6, -1.4, 3.4), (0, 0.2, 1.2), "#FFE6C8", 260, size=2.6, mirror=False),
               lamp("back", (-1.8, 2.6, 1.9), (0, 0, 0.9), "#C8B6FF", 300, size=1.5, mirror=False),
               lamp("gold side", (2.6, -0.6, 1.2), (0, 0, 1.0), "#FFC27A", 220, size=0.8, mirror=False)):
        ob.light_linking.receiver_collection = no_paper                # the heart stays lit from within
    a = fx.Confetti("left", NINE, count=700, size=0.062, seed=12, foil=0.36)
    b = fx.Confetti("right", NINE, count=700, size=0.062, seed=31, foil=0.36)
    c = fx.Confetti("near", NINE, count=130, size=0.045, seed=44, foil=0.4)        # some pass close to the lens, soft and large
    ribbons = [fx.Streamers("ribbons left", NINE, count=30, seed=17), fx.Streamers("ribbons right", NINE, count=30, seed=23)]

    def frame(t):
        up = fx.ss(0.3, 2.4, t)                                         # the camera rises with the throw, then settles
        ang = math.radians(-12 + 24 * fx.ss(0.0, 6.0, t))
        look(cam, (3.3 * math.sin(ang), -3.3 * math.cos(ang) - 0.5 * up, 0.75 + 0.75 * up - 0.3 * fx.ss(3.2, 6.0, t)),
             (0, 0.1, 0.62 + 0.35 * up - 0.2 * fx.ss(3.2, 6.0, t)), 32, fstop=1.8)
        a.release(t, 0.5, (-1.7, -0.2, 0.05), direction=(0.5, 0.1, 1), spread=30, speed=4.8, floor=0.0)
        b.release(t, 0.66, (1.7, -0.2, 0.05), direction=(-0.5, 0.1, 1), spread=30, speed=4.8, floor=0.0)
        c.release(t, 0.6, (0.0, -2.1, 0.0), direction=(0, 0.05, 1), spread=30, speed=4.0, floor=0.0)
        ribbons[0].release(t, 0.48, (-1.7, -0.2, 0.05), direction=(0.55, 0.1, 1), spread=24, speed=5.6, floor=0.0)
        ribbons[1].release(t, 0.62, (1.7, -0.2, 0.05), direction=(-0.55, 0.1, 1), spread=24, speed=5.6, floor=0.0)
        twinkle(t, 0.8)
        stars(t)
    return 6.0, frame


def _woods(rng, path=lambda y: 0.9 * np.sin(0.16 * y), count=130, window=None):
    """A stand of tall bare-trunked trees with dead side branches, dark clumps of leaf high up, a rolling mossy
    floor with a clear way through it, and three mossy rocks close to the lens. Real shapes, for light to be cut by."""
    verts, faces = [], []

    def tube(points, radii, sides):
        base = len(verts)
        for k, (p, r) in enumerate(zip(points, radii)):
            ahead = Vector(points[min(k + 1, len(points) - 1)]) - Vector(points[max(k - 1, 0)])
            ahead.normalize()
            e1 = ahead.cross(Vector((0.3, 0.9, 0.1))).normalized()
            e2 = ahead.cross(e1)
            for j in range(sides):
                a = math.tau * j / sides
                verts.append(tuple(Vector(p) + (math.cos(a) * e1 + math.sin(a) * e2) * r))
        for k in range(len(points) - 1):
            for j in range(sides):
                a, b = base + k * sides + j, base + k * sides + (j + 1) % sides
                faces.append((a, b, b + sides, a + sides))
    tops = []
    for i in range(count):
        for _ in range(60):
            y = rng.uniform(-3.0, 66.0) if i > 5 else rng.uniform(-4.0, 1.0)
            x = rng.uniform(-19, 19) * (0.45 + 0.55 * min(1.0, (y + 4) / 50))
            if abs(x - path(y)) > 1.5 + 0.05 * max(0.0, y):
                break
        tall, r0 = rng.uniform(15, 24), rng.uniform(0.14, 0.38)
        tops.append((x, y, tall))
        lean, wave, ph = rng.normal(0, 0.02, 2), rng.uniform(0.05, 0.2), rng.uniform(0, math.tau)
        zs = np.concatenate([[-0.4, 0.0, 0.25, 0.7], np.linspace(1.6, tall, 11)])
        pts = [(x + lean[0] * z + wave * math.sin(0.25 * z + ph), y + lean[1] * z + wave * math.cos(0.21 * z + ph), z) for z in zs]
        rad = [r0 * (1 - 0.55 * max(0.0, z) / tall) * (1 + 0.7 * math.exp(-max(0.0, z) / 0.35)) for z in zs]
        tube(pts, rad, 10)
        for _ in range(int(rng.integers(3, 9))):                       # dead side branches: they droop and thin
            z0, turn_, far = rng.uniform(2.6, tall * 0.8), rng.uniform(0, math.tau), rng.uniform(0.7, 2.8)
            k0 = int(np.searchsorted(zs, z0)) - 1
            root = Vector(pts[k0]) + (Vector(pts[k0 + 1]) - Vector(pts[k0])) * ((z0 - zs[k0]) / (zs[k0 + 1] - zs[k0]))
            way = Vector((math.cos(turn_), math.sin(turn_), rng.uniform(-0.1, 0.35)))
            bp = [tuple(root + way * (far * u) + Vector((0, 0, -0.35 * far * u * u))) for u in (0, 0.3, 0.65, 1.0)]
            tube(bp, [0.035, 0.026, 0.016, 0.004], 5)
    mesh = bpy.data.meshes.new("trees")
    mesh.from_pydata(verts, [], faces)
    for p_ in mesh.polygons:
        p_.use_smooth = True
    bark = fx.paper("bark", "#4A3C34", rough=0.9)
    nodes, join = bark.node_tree.nodes, bark.node_tree.links.new
    coord = nodes.new("ShaderNodeTexCoord")
    tall_ = nodes.new("ShaderNodeMapping")
    tall_.inputs["Scale"].default_value = (9.0, 9.0, 0.9)
    join(coord.outputs["Object"], tall_.inputs["Vector"])
    furrow = nodes.new("ShaderNodeTexNoise")
    furrow.inputs["Scale"].default_value, furrow.inputs["Detail"].default_value = 3.0, 6.0
    join(tall_.outputs[0], furrow.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 1.0, 0.09
    join(furrow.outputs["Fac"], bump.inputs["Height"])
    shader = nodes["Principled BSDF"]
    join(bump.outputs[0], shader.inputs["Normal"])
    part = nodes.new("ShaderNodeSeparateXYZ")                          # moss climbs the foot of each trunk
    join(coord.outputs["Object"], part.inputs[0])
    low_ = nodes.new("ShaderNodeMapRange")
    low_.inputs["From Min"].default_value, low_.inputs["From Max"].default_value = 0.2, 2.6
    low_.inputs["To Min"].default_value, low_.inputs["To Max"].default_value = 0.9, 0.0
    join(part.outputs["Z"], low_.inputs["Value"])
    patch = nodes.new("ShaderNodeTexNoise")
    patch.inputs["Scale"].default_value = 2.2
    join(coord.outputs["Object"], patch.inputs["Vector"])
    grown = nodes.new("ShaderNodeMath")
    grown.operation = "MULTIPLY"
    join(low_.outputs[0], grown.inputs[0])
    join(patch.outputs["Fac"], grown.inputs[1])
    tone = nodes.new("ShaderNodeMix")
    tone.data_type = "RGBA"
    tone.inputs[6].default_value, tone.inputs[7].default_value = (*fx.rgb("#4A3C34"), 1), (*fx.rgb("#4E6A1C"), 1)
    join(grown.outputs[0], tone.inputs[0])
    join(tone.outputs[2], shader.inputs["Base Color"])
    mesh.materials.append(bark)
    fx.link(bpy.data.objects.new("trees", mesh))
    # leaf high up: seventy thousand small leaves in clumps, so the sun comes through in a thousand gaps
    import bmesh
    from mathutils import noise as mn
    clumps, each = 300, 620
    tops = np.array(tops)                                              # every bough belongs to a tree: none hangs in the open
    own = rng.integers(0, len(tops), clumps)
    mid = np.stack([tops[own, 0] + rng.normal(0, 2.4, clumps), tops[own, 1] + rng.normal(0, 2.4, clumps),
                    tops[own, 2] * rng.uniform(0.78, 1.05, clumps)], axis=1)
    if window:                                                         # (eye, light, degrees): a gap in the leaves where the
        eye, light, wide = window                                      # light stands, so its shafts fan out from one place
        to_bough, to_light = mid - np.array(eye), np.array(light) - np.array(eye)
        cos = to_bough @ to_light / (np.linalg.norm(to_bough, axis=1) * np.linalg.norm(to_light))
        off_light = np.degrees(np.arccos(np.clip(cos, -1, 1)))
        mid, off_light = mid[off_light > wide], off_light[off_light > wide]
        clumps = len(mid)
    else:
        off_light, wide = np.full(clumps, 90.0), 0.0
    reach = np.stack([rng.uniform(1.8, 4.6, clumps), rng.uniform(1.8, 4.6, clumps), rng.uniform(0.9, 2.0, clumps)], axis=1)
    c = (mid[:, None, :] + rng.normal(0, 1, (clumps, each, 3)) * reach[:, None, :]).reshape(-1, 3)
    u = rng.normal(size=(len(c), 3))
    u /= np.linalg.norm(u, axis=1)[:, None]
    v = np.cross(u, rng.normal(size=(len(c), 3)))
    v /= np.linalg.norm(v, axis=1)[:, None]
    half = rng.uniform(0.035, 0.085, len(c))[:, None]                   # a pointed leaf, twice as long as it is wide
    quad = np.stack([c - u * half * 2.0, c - v * half * 0.8, c + u * half * 2.0, c + v * half * 0.8], axis=1).reshape(-1, 3)
    leaf_mesh = bpy.data.meshes.new("leaf")
    leaf_mesh.from_pydata(quad.tolist(), [], np.arange(len(quad)).reshape(-1, 4).tolist())
    leaf_mesh.materials.append(fx.paper("leaf", "#2A3D10", rough=0.6, through=0.35))
    fx.link(bpy.data.objects.new("leaf", leaf_mesh))
    bm = bmesh.new()                                                   # the heart of each bough is dense: light comes
    for at_, size_, off_ in zip(mid, reach, off_light):                # through the gaps between boughs, in shafts
        for _ in range(0 if off_ < 1.5 * wide else 5):                 # round the light itself there is only leaf                                             # each bough is a cluster of lumps, never one smooth shape
            made = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
            seed_ = Vector(rng.uniform(0, 50, 3))
            lump = rng.uniform(0.3, 0.52) * Vector((size_[0], size_[1], 0.5 * (size_[0] + size_[1]) * rng.uniform(0.45, 0.8)))
            off = Vector(rng.normal(0, 0.42, 3))
            centre = Vector(at_) + Vector((off.x * size_[0], off.y * size_[1], off.z * size_[2] * 1.6))
            for v_ in made["verts"]:
                q = v_.co * (0.8 + 0.45 * mn.noise(v_.co * 1.9 + seed_))
                v_.co = Vector((q.x * lump.x, q.y * lump.y, q.z * lump.z)) + centre
    bough = bpy.data.meshes.new("boughs")
    bm.to_mesh(bough)
    bm.free()
    for p_ in bough.polygons:
        p_.use_smooth = True
    bough.materials.append(fx.paper("bough", "#0C1206", rough=0.9))
    fx.link(bpy.data.objects.new("boughs", bough))
    # the floor: rolling, mossy, with a mound the light lands on
    n = 240
    gx, gy = np.meshgrid(np.linspace(-40, 40, n), np.linspace(-12, 78, n), indexing="ij")
    rolls = [(rng.normal(0, 0.55), rng.normal(0, 0.55), rng.uniform(0, math.tau)) for _ in range(9)]

    def height(x, y):
        z = sum(0.13 * np.sin(kx * x + ky * y + ph_) / (0.6 + math.hypot(kx, ky)) for kx, ky, ph_ in rolls)
        z = z + 0.42 * np.exp(-((x - 0.6) ** 2 + (y - 5.5) ** 2) / 3.2) + 0.25 * np.exp(-((x + 2.6) ** 2 + (y - 1.0) ** 2) / 1.6)
        return z - 0.12 * np.exp(-((x - path(y)) ** 2) / 1.4)   # the way through lies a little lower
    gz = height(gx, gy)
    floor = bpy.data.meshes.new("moss")
    idx = np.arange(n * n).reshape(n, n)
    floor.from_pydata(np.stack([gx, gy, gz], axis=2).reshape(-1, 3).tolist(), [],
                      np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], axis=2).reshape(-1, 4).tolist())
    for p_ in floor.polygons:
        p_.use_smooth = True
    moss = fx.paper("moss", "#2C3D12", rough=0.85)
    nodes, join = moss.node_tree.nodes, moss.node_tree.links.new
    coord = nodes.new("ShaderNodeTexCoord")
    big = nodes.new("ShaderNodeTexNoise")
    big.inputs["Scale"].default_value, big.inputs["Detail"].default_value = 0.35, 6.0
    join(coord.outputs["Object"], big.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.32, (*fx.rgb("#161B0C"), 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.7, (*fx.rgb("#5C7A1E"), 1)
    mid = ramp.color_ramp.elements.new(0.5)
    mid.color = (*fx.rgb("#33491A"), 1)
    join(big.outputs["Fac"], ramp.inputs[0])
    shader = nodes["Principled BSDF"]
    join(ramp.outputs[0], shader.inputs["Base Color"])
    tuft = nodes.new("ShaderNodeTexNoise")
    tuft.inputs["Scale"].default_value, tuft.inputs["Detail"].default_value = 26.0, 8.0
    join(coord.outputs["Object"], tuft.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 1.0, 0.05
    join(tuft.outputs["Fac"], bump.inputs["Height"])
    join(bump.outputs[0], shader.inputs["Normal"])
    shader.inputs["Sheen Weight"].default_value = 0.6
    floor.materials.append(moss)
    fx.link(bpy.data.objects.new("moss", floor))
    # grass and fern on the floor near the lens: thin blades the low sun shines through
    blades = 26000
    bx, by = rng.uniform(-7, 7, blades), -8.5 + 20 * rng.random(blades) ** 1.3
    tall = rng.uniform(0.08, 0.34, blades) * (0.6 + 0.8 * (np.sin(0.9 * bx + 1.3) * np.sin(0.7 * by) > -0.2))
    turn_ = rng.uniform(0, math.tau, blades)
    lean = np.stack([np.cos(turn_), np.sin(turn_), np.zeros(blades)], axis=1) * (tall * rng.uniform(0.2, 0.7, blades))[:, None]
    wide = np.stack([-np.sin(turn_), np.cos(turn_), np.zeros(blades)], axis=1) * rng.uniform(0.004, 0.011, blades)[:, None]
    foot = np.stack([bx, by, height(bx, by) - 0.01], axis=1)
    up = np.array([0, 0, 1.0]) * tall[:, None]
    strip = np.stack([foot - wide, foot + wide, foot + 0.5 * up + 0.25 * lean + 0.7 * wide, foot + 0.5 * up + 0.25 * lean - 0.7 * wide,
                      foot + up + lean], axis=1).reshape(-1, 3)
    k = np.arange(blades)[:, None] * 5
    grass = bpy.data.meshes.new("grass")
    grass.from_pydata(strip.tolist(), [], (k + np.array([[0, 1, 2, 3]])).tolist() + (k + np.array([[3, 2, 4]])).tolist())
    grass.materials.append(fx.paper("grass", "#55741C", rough=0.5, through=0.7))
    fx.link(bpy.data.objects.new("grass", grass))
    bm = bmesh.new()                                                   # rocks close to the lens: the near layer
    for at, size in (((-2.3, -4.3, 0.0), 0.75), ((2.5, -4.6, -0.1), 0.95), ((3.6, -1.2, 0.0), 0.6)):
        made = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        seed_ = Vector(rng.uniform(0, 50, 3))
        for v in made["verts"]:
            v.co = v.co * (0.8 + 0.5 * mn.noise(v.co * 1.3 + seed_))
            v.co = Vector((v.co.x * size * 1.3, v.co.y * size, v.co.z * size * 0.7)) + Vector(at)
    rock = bpy.data.meshes.new("rocks")
    bm.to_mesh(rock)
    bm.free()
    for p_ in rock.polygons:
        p_.use_smooth = True
    rock.materials.append(moss)
    fx.link(bpy.data.objects.new("rocks", rock))


def rays(o):
    """Light comes through the trees: true shafts in the air, cut into bands by the trunks, that warm from mauve to gold and leave the wood changed | video 23 (0:17, 1:15, 2:49, 3:25)"""
    sc, cam = stage(o, "#0A080D", samples=56)
    sc.cycles.volume_bounces, sc.cycles.max_bounces = 0, 3
    rng = np.random.default_rng(11)
    sun_at = Vector((-5.0, 70.0, 27.0))
    _woods(rng, window=((0.7, -7.0, 1.4), tuple(sun_at), 5.5))
    world = sc.world.node_tree.nodes["Background"]
    aim = Vector((1.2, 3.0, 0.0))
    sun = fx.link(bpy.data.objects.new("the low sun", bpy.data.lights.new("the low sun", "SUN")))
    sun.data.angle = math.radians(2.2)
    sun.rotation_euler = (sun_at - aim).to_track_quat("Z", "Y").to_euler()
    disc = fx.Lights("sun disc", [tuple(sun_at)], 1.7, strength=60.0, round=True, soft=1.5)
    halo, halo_power = fx.glow_patch("sun halo", "#FFE2C0", 0.0, falloff=2.2)
    halo.location = sun_at + Vector((0, -2, 0))
    fog, air = fx.haze("air", (-40, -14, -2), (40, 76, 34), density=0.016, forward=0.62)
    fill = fx.link(bpy.data.objects.new("violet in the shadows", bpy.data.lights.new("violet in the shadows", "SUN")))
    fill.data.color, fill.data.angle = tuple(fx.rgb("#7460B4")), math.radians(50)   # shadows stay violet, never grey
    fill.rotation_euler = Vector((0.3, -0.8, 0.5)).to_track_quat("Z", "Y").to_euler()
    rim = fx.link(bpy.data.objects.new("gold along the trunks", bpy.data.lights.new("gold along the trunks", "SUN")))
    rim.data.angle = math.radians(8)
    rim.rotation_euler = Vector((-0.8, 0.5, 0.32)).to_track_quat("Z", "Y").to_euler()   # from behind and to the left
    solid_only = bpy.data.collections.new("lit by the fill and the rim: everything but the air")
    solid_only.objects.link(fog)                                       # these two shape the trees; only the sun shows in the air
    solid_only.collection_objects[0].light_linking.link_state = "EXCLUDE"
    fill.light_linking.receiver_collection = rim.light_linking.receiver_collection = solid_only
    _, specks = fx.sparkle_tiers("specks", (-6, -4, 0.2), (6, 12, 6.5), ["#FFF1DC", "#FFE2B0", "#FFD9F2"], far=0, fine=900,
                                 strength=2.4, seed=5)
    discs = fx.Flakes("discs", ["#FFE2B0", "#FFD08C", "#F6E2B4"], count=44, size=(0.02, 0.085), reach=2.2, strength=0.9, seed=8)
    stops = [(0.0, "#6A4F6E", 1.0), (2.6, "#B88298", 1.8), (4.6, "#F0A9A0", 2.6), (6.0, "#F9BE86", 3.4), (7.2, "#FFCB8E", 4.2),
             (9.0, "#FFCB84", 4.4)]

    def story(t):                                                      # the colour and strength of the light over the song
        for (t0, c0, e0), (t1, c1, e1) in zip(stops, stops[1:]):
            if t <= t1:
                u = fx.ss(t0, t1, t)
                return fx.rgb(c0) * (1 - u) + fx.rgb(c1) * u, e0 + (e1 - e0) * u
        return fx.rgb(stops[-1][1]), stops[-1][2]

    def frame(t):
        u = fx.ss(0.0, 9.5, t)
        eye = Vector((0.9 - 0.5 * u, -8.2 + 2.3 * u, 1.25 + 0.3 * u))
        look(cam, eye, (-0.5 - 0.3 * u, 14.0, 5.2 - 0.6 * u), 30, fstop=2.8)
        cam.data.dof.focus_distance = 9.0
        colour, power = story(t)
        sun.data.color, sun.data.energy = tuple(colour), 4.0 * power
        disc.colour(colour, np.array([1.0]))
        halo.rotation_euler = (eye - halo.location).to_track_quat("Y", "Z").to_euler()
        grow = 3.0 + 9.0 * fx.ss(1.0, 9.0, t)                          # the halo grows from a small disc to a third of the frame
        halo.scale = (grow, 1, grow)
        halo_power.default_value = 0.5 + 1.3 * fx.ss(0.5, 9.0, t)
        world.inputs["Color"].default_value = (*(0.25 * colour + 0.75 * fx.rgb("#3A2A78")), 1)   # the shadowed air is violet
        world.inputs["Strength"].default_value = 0.04 + 0.03 * fx.ss(2.0, 9.0, t)
        air.default_value = 0.010 + 0.006 * fx.ss(0.0, 5.0, t)
        fill.data.energy = 1.5 + 1.3 * fx.ss(3.0, 9.0, t)
        rim.data.color, rim.data.energy = tuple(colour), 0.8 * power
        specks(t, 0.25 + 0.75 * fx.ss(1.0, 5.0, t), (0.02, 0.0, 0.012))
        discs.frame(t, cam, fx.ss(6.4, 8.2, t), drift=(0.03, 0.0, 0.02))      # the big soft discs arrive only at the peak
    return 9.5, frame


def gather(o):
    """Twenty-six thousand grains of gold drift, gather over real letters, let go and gather into a heart | videos 26 (5:21), 24 (5:10), 20 (0:10)"""
    sc, cam = stage(o, "#080A22", samples=36)
    lacquer("#0A0B20", rough=0.16)                                    # the gold is mirrored in it as it gathers
    look(cam, (0, -3.0, 0.8), (0, 0, 0.8), 40)
    pool("blue pool", (-2.2, 2.6, 2.2), "#3C5CFF", 500)               # shape in the dark (video 18)
    pool("violet pool", (2.6, 1.2, 1.6), "#7A4CFF", 160)
    lamp("on the gold", (-1.6, -2.4, 2.6), (0, 0, 0.82), "#FFE2B0", 120, size=1.2, mirror=False)
    lamp("along the bevels", (2.4, -1.4, 0.45), (0, 0, 0.82), "#FFB86A", 50, size=0.5, mirror=False)
    band, twinkle = far_world(band="#8A6CE8", power=0.35, tones=("#10123A", "#161846", "#1E2056"))
    hung = hang_stars(18, seed=7, keep_clear=1.5, near=4)
    italic = Path(o.fonts) / "cormorant-garamond-latin-600-italic.ttf"
    count = 26000
    solid = fx.Letters("solid", "Thank you", italic, 0.36, (0, 0.0, 0.82), face="#A87A2A", rim="#E9B566", depth=0.16, glow=0.1)
    pts, on_edge = fx.text_points("Thank you", italic, 0.36, (0, -solid.front - 0.008, 0.82), count=count)
    hr = np.random.default_rng(3)
    words = (pts + np.array([0, 1.0, 0]) * hr.normal(0, 0.005, count)[:, None], on_edge)   # a skin of glitter with some depth
    dirs = hr.normal(size=(count, 3))                                 # then a round heart: the grains lie all over its
    dirs /= np.linalg.norm(dirs, axis=1)[:, None]                     # body, so you see through the near side to the far
    body = dirs * (fx._heart_body(dirs) * 0.35 * (1 - 0.06 * hr.random(count) ** 3))[:, None]
    heart = (body + np.array([0, 0.1, 0.78]), hr.random(count) < 0.1)
    inner = pool("the heart's own light", (0, 0.1, 0.82), "#FFB45E", 0.0, soft=0.2)
    flecks = fx.Gather("flecks", [words, heart], ("#FFE6B4", "#F2B544", "#E89A2C", "#FFD27A", "#D98A1E"), cam,
                       scatter=((-2.4, -0.8, 0.12), (2.4, 1.6, 1.8)), size=0.0011, strength=17, glints=18, grain=True)
    motes = fx.Flakes("motes", ["#FFD27A", "#FFE2A8", "#C8B6FF"], count=22, size=(0.012, 0.04), reach=1.5, strength=0.9, seed=4)

    def frame(t):
        a = 0.1 * math.sin(0.3 * t) + 0.3 * fx.ss(4.2, 7.2, t) - 0.12        # the camera swings round the heart: it has depth
        look(cam, (3.0 * math.sin(a), -3.0 * math.cos(a) + 0.06 * t, 0.74 + 0.02 * t), (0, 0, 0.8), 40, fstop=2.4)
        hung(t)
        stage_ = fx.ss(0.3, 2.3, t) + fx.ss(4.3, 6.2, t)
        flecks.frame(t, stage_, cam, adrift=0.5)
        solid.frame(t, 1.7, leave=4.32, each=0.01, seconds=0.8, away=0.2, in_place=True)   # the letters open under the gold
        # where they stand, and close again in the instant it lets go
        inner.data.energy = 26 * fx.ss(5.2, 6.4, t)
        motes.frame(t, cam, 0.5, drift=(0.02, 0.0, 0.01), clear=[(0, 0, 0.82), (-0.5, 0, 0.82), (0.5, 0, 0.82)], radius=0.22)
        twinkle(t, 0.7)
    return 7.2, frame


def flakes(o):
    """Three depths at once: a far sky, paper falling in the middle, large soft flakes by the lens | videos 24 (1:50, 2:08), 23 (1:44)"""
    sc, cam = stage(o, "#0A0C26", samples=40)
    lacquer("#0C0D24", rough=0.3)
    band, twinkle = far_world(band="#7FA0FF", power=0.4, tones=("#10143A", "#161C48", "#1E2658"))
    stars = hang_stars(24, seed=4, near=3)
    heart = _hero(cam, at=(0.75, 0.4, 0.6), size=0.26, key=150)
    pool("blue pool", (-2.6, 3.0, 2.4), "#3C5CFF", 500)
    italic = Path(o.fonts) / "cormorant-garamond-latin-500-italic.ttf"
    word_at = (-0.72, 0.0, 0.78)
    word = fx.Letters("word", "It’s okay.", italic, 0.3, word_at, depth=0.14, glow=1.1)   # cream faces, gold sides
    paper_fall = fx.Confetti("falling paper", ["#F7EBD6", "#FFD9A0", "#BFE8C8", "#FFC8D8"], count=420, size=0.05,
                             shapes=("slip", "heart"), glow=0.12, seed=4, foil=0.2)
    near = fx.Flakes("near", ["#FFE2B0", "#FFC8E0", "#BFDCFF", "#FFD890"], count=46, size=(0.02, 0.07))
    lamp("on the paper", (-1.0, -1.6, 2.6), (0, 0.6, 1.0), "#FFE6C8", 260, size=2.0, mirror=False)
    lamp("gold side", (-2.6, -1.2, 0.6), word_at, "#FFC27A", 70, size=0.5, mirror=False)

    def frame(t):
        look(cam, (-1.1 + 0.44 * t, -3.3 + 0.12 * t, 0.8 + 0.04 * t), (0, 0.1, 0.72), 38, fstop=2.8)
        word.frame(t, 0.6, each=0.07)
        twinkle(t, 0.8)
        stars(t)
        paper_fall.fall(t, (-2.6, 0.4, 0.0), (2.6, 3.0, 2.6), level=0.25 + 0.75 * fx.ss(0.5, 3.5, t))
        near.frame(t, cam, 0.35 + 0.65 * fx.ss(0.0, 1.5, t), clear=[word_at, (-1.05, 0, 0.78), (-0.4, 0, 0.78)])
    return 5.2, frame


def flourish(o):
    """Gold silk curls round a title as it rises, and a flourish of the same gold draws itself under it | videos 20 (0:05 to 0:33), 04 (1:15), 19 (3:07)"""
    sc, cam = stage(o, "#090A06", samples=40)                         # the olive-black of video 20
    lacquer("#0A0B08", rough=0.16, flecks=0.3)                        # the gold is mirrored, broken, in the floor
    at = Vector((0, 0, 0.92))
    look(cam, (0, -3.2, 0.9), at, 40)
    for name, colour, power, loc, scale in (("olive glow", "#59601F", 0.5, (0.3, 6.0, 1.5), (5.5, 1, 2.8)),
                                             ("aubergine glow", "#3A1238", 0.42, (-3.2, 5.0, 0.3), (3.6, 1, 2.0)),
                                             ("amber glow", "#6A3A0C", 0.3, (3.4, 5.5, 2.4), (3.0, 1, 1.8))):
        patch, _ = fx.glow_patch(name, colour, power, falloff=1.5)     # the dark has colours and a centre, never flat black
        patch.location, patch.scale = loc, scale
    lamp("on the gold", (-1.8, -2.2, 2.8), (0, 0.2, 0.9), "#FFE2B0", 150, size=1.4, mirror=False)
    lamp("along the bevels", (2.6, -1.6, 0.5), (0, 0, 0.9), "#FFB86A", 60, size=0.5, mirror=False)
    gold = ["#F2B544", "#E89A2C", "#FFD27A", "#D98A1E", "#FFE2A8"]
    pale = ["#FFD27A", "#FFE2A8", "#F2B544", "#FFF0CC"]
    ways = (((-3.0, 1.6, 0.05), (0.16, 0, 1.0), 5.0, 21, 0.24, gold),      # start, heading, length, seed, width, colours
            ((2.5, 0.9, 0.2), (-0.5, 0, 1.0), 4.6, 27, 0.22, gold),
            ((-2.4, 2.6, 2.05), (1, 0, -0.12), 4.8, 29, 0.26, pale),
            ((2.6, 2.2, 1.75), (-1, 0, 0.18), 4.2, 23, 0.22, gold),
            ((-2.0, -1.2, 0.1), (1, 0, 0.22), 2.2, 31, 0.08, pale),         # two close to the lens, soft with nearness
            ((2.1, -1.3, 1.62), (-1, 0, -0.1), 2.0, 33, 0.08, gold),
            ((-0.4, 3.6, 2.5), (1, 0, 0.1), 5.2, 35, 0.3, gold))
    silks = [fx.Silk(f"silk{k}", fx.curl_path(start, heading, length=ln, curl=2.2, coil=2.6, seed=seed, steps=420), cols,
                     count=36000 if ln > 3 else 9000, width=w, strength=22 if ln > 3 else 9, seed=seed)
             for k, (start, heading, ln, seed, w, cols) in enumerate(ways)]
    italic = Path(o.fonts) / "cormorant-garamond-latin-500-italic.ttf"
    word = fx.Letters("title", "Everything will go well.", italic, 0.21, tuple(at), face="#F6D592", rim="#E9B566", depth=0.2, glow=0.5)
    under = fx.Silk("flourish", fx.flourish_path((-0.86, -0.05, 0.69), (0.8, -0.05, 0.67)), pale, count=9000, width=0.022,
                    strands=6, twist=0.5, knots=0, veil=0.3, size=0.0007, strength=9, seed=5)
    tips = fx.Stars("tips", np.zeros((1 + len(silks), 3)), 0.07, fx.rgb("#FFF1DC"), cam, eight=True, strength=10)
    motes = fx.Flakes("motes", ["#FFD27A", "#FFE2A8", "#E89A2C"], count=26, size=(0.012, 0.04), reach=1.5, strength=1.0, seed=4)
    dust, dust_tw = fx.sparkle_tiers("gold dust", (-3.5, -1.5, 0.1), (3.5, 4.5, 2.6), gold, far=0, fine=520, strength=3.0, seed=6)
    starts = [0.0, 0.35, 0.7, 1.0, 1.5, 1.9, 0.2]

    def frame(t):
        push = fx.ss(0.0, 6.0, t)
        look(cam, (0.34 * math.sin(0.32 * t) - 0.1, -3.2 + 0.42 * push, 0.9 + 0.05 * math.sin(0.4 * t)), at, 40, fstop=2.2)
        dust_tw(t, 0.8)
        motes.frame(t, cam, 0.55, drift=(0.02, 0.0, 0.012), clear=[tuple(at), (-0.7, 0, 0.92), (0.7, 0, 0.92)], radius=0.2)
        where, glow = [], []
        tip = under.frame(t, head=fx.ss(2.3, 3.7, t))
        where.append(tip)
        glow.append(math.sin(math.pi * fx.ss(2.3, 3.8, t)) ** 0.5)
        for k, (f, s0) in enumerate(zip(silks, starts)):               # each draws itself on, one after another, and flows on
            head = fx.ss(s0, s0 + 2.6, t)
            where.append(f.frame(t, head=head, gain=0.85 + 0.25 * math.sin(0.7 * t + k)))
            glow.append(math.sin(math.pi * head) ** 0.5 if 0 < head < 1 else 0.0)
        tips.face(cam, where)
        tips.gain(np.array(glow))
        word.frame(t, 1.1, each=0.07, gain=0.75 + 0.35 * fx.ss(2.6, 4.4, t))     # it rises, then warms as the gold arrives under it
    return 6.0, frame


PLACES = dict(seoul=(127.0, 37.5), vegas=(-115.1, 36.2), sydney=(151.2, -33.9), lima=(-77.0, -12.0), manila=(121.0, 14.6),
              honolulu=(-157.8, 21.3), tokyo=(139.7, 35.7), vancouver=(-123.1, 49.3), auckland=(174.8, -36.8),
              santiago=(-70.7, -33.4), mexico=(-99.1, 19.4), anchorage=(-150.0, 61.2), delhi=(77.2, 28.6),
              singapore=(103.8, 1.35), mumbai=(72.9, 19.1), perth=(115.9, -31.9), jakarta=(106.8, -6.2), beijing=(116.4, 39.9),
              guam=(144.8, 13.5), fiji=(178.4, -18.1), bangkok=(100.5, 13.75))


def earth(o):
    """The lit Earth: a blue rim of air, the sun breaking over its edge, sparkle on the land, lights crossing the sea | videos 19 (1:02, 1:52 to 2:45), 20 (2:30, 4:14)"""
    sc, cam = stage(o, "#01020A", samples=40)
    look(cam, (0.9, -2.8, 1.1), (0, 0, 0.7), 40)
    globe = fx.Earth("earth", radius=1.0, at=(0, 0, 0), cam=cam)
    space = fx.galaxy(sc.world, low="#03040F", high="#01020A", band=(0.5, 0.3, 0.8), width=0.34, strength=0.85)
    _, twinkle = fx.sparkle_tiers("stars", (-16, 6, -9), (16, 22, 9), ["#FFFFFF", "#C8D8FF", "#FFE9C4", "#FFD9F2"], far=0,
                                  fine=260, strength=2.6, seed=3)
    gold, cream, rose, sky = "#FFD27A", "#FFE9C4", "#FFB8C6", "#BFE0FF"
    trips = [("seoul", "vegas", gold, 0.3, 3.4), ("tokyo", "sydney", cream, 0.9, 2.8), ("manila", "honolulu", rose, 1.5, 3.0),
             ("delhi", "seoul", gold, 2.0, 2.4), ("singapore", "tokyo", sky, 2.6, 2.4), ("auckland", "santiago", cream, 3.2, 3.2),
             ("seoul", "anchorage", rose, 3.6, 2.8), ("honolulu", "seoul", gold, 4.4, 2.6), ("perth", "singapore", cream, 4.8, 2.2),
             ("bangkok", "guam", rose, 5.2, 2.4), ("beijing", "jakarta", gold, 5.6, 2.4), ("fiji", "tokyo", sky, 6.0, 2.6),
             ("sydney", "lima", gold, 6.2, 3.2), ("mumbai", "manila", cream, 6.6, 2.2), ("tokyo", "vancouver", rose, 6.9, 2.4),
             ("guam", "sydney", gold, 7.2, 2.0)]
    ships = [(globe.voyage(f"{a} to {b}", PLACES[a], PLACES[b], col, lift=0.045, seed=k + 3), t0, secs)
             for k, (a, b, col, t0, secs) in enumerate(trips)]
    links = [(globe.thread(f"link {a} {b}", PLACES[a], PLACES[b], lift=0.045), t0 + secs * 0.15, secs)
             for a, b, _, t0, secs in trips[:4]]
    posts = [globe.pillar(f"pillar {name}", *PLACES[name], height=h, colour="#FFDFA8", strength=4.5)
             for name, h in (("seoul", 0.16), ("sydney", 0.12), ("manila", 0.11), ("tokyo", 0.12), ("delhi", 0.11),
                             ("singapore", 0.1), ("beijing", 0.09), ("perth", 0.09), ("bangkok", 0.08), ("guam", 0.09),
                             ("jakarta", 0.08), ("mumbai", 0.09))]
    rises = fx.stagger(len(posts), 2.6, 0.22)
    heads = fx.Stars("heads", np.zeros((len(ships), 3)), 0.035, [fx.rgb(c) for _, _, c, _, _ in trips], cam, strength=10)
    tips = fx.Stars("pillar tips", np.zeros((len(posts), 3)), 0.022, fx.rgb("#FFE9C4"), cam, strength=7)
    bpy.context.view_layer.update()
    beams = fx.Rays("over the rim", (0, 0, 0), (0, -3, 0), length=1.9, count=20, inner=38, outer=86, width=(1.5, 11.0),
                    colour="#FFDCA8", strength=0.55, blockers=[globe.globe], size=0.05, seed=4)

    def frame(t):
        pull = fx.ss(1.5, 8.5, t)                                       # close over the edge first, then the whole Earth
        az = math.radians(-20 + 34 * fx.ss(0.0, 9.0, t))
        far = 2.75 + 2.45 * pull
        eye = Vector((far * math.sin(az), -far * math.cos(az), 1.15 - 0.75 * pull))
        look(cam, eye, (0.25 * pull, 0, 0.72 - 0.66 * pull), 40)
        peek = 0.92 * fx.ss(2.3, 4.4, t)
        facing = 80 + 3.5 * t                                           # the view follows the lights east, from Asia toward the sea
        globe.frame(t, cam, sun_at=58 - 14 * pull, peek=peek, turn=math.radians(-90 - facing), night=0.3)
        bpy.context.view_layer.update()
        where = [ship.frame(t, t0, secs) for ship, t0, secs in ships]
        heads.face(cam, where)
        heads.gain(np.array([fx.ss(0.0, 0.1, (t - t0) / secs) * (1 - fx.ss(0.95, 1.1, (t - t0) / secs)) for _, t0, secs in ships]))
        for line, t0, secs in links:
            line.frame(fx.ss(t0, t0 + secs, t), tail=fx.ss(t0 + secs * 0.45, t0 + secs * 1.4, t))   # it follows, then lets go
        top, lit = [], []
        for post, t0 in zip(posts, rises):
            up = fx.ss(t0, t0 + 1.6, t)
            top.append(globe.world(post.frame(up)))
            lit.append(up * (0.75 + 0.25 * math.sin(3.0 * t + t0)))
        tips.face(cam, top)
        tips.gain(np.array(lit))
        away = (Vector(globe.edge) - eye).normalized()
        beams.frame(t, fx.ss(2.6, 4.6, t), source=Vector(globe.edge) * 0.985 + away * 0.12, toward=eye)
        twinkle(t, 0.9)
        space["clock"].default_value = t
    return 9.0, frame


def night_lake(band="#FF9A78", power=0.4, tones=("#0C1030", "#12173C", "#1A2048"), moon=0.014, seed=7):
    """Still dark water under a far shore: ridges a long way off, the last light of the sky behind them and
    mirrored in the water, a sky of stars, and a low moon ahead that lays a faint cool path on the ripples.
    Returns (water sockets, band power, sky(t, level), the random source it used)."""
    lake, sock = fx.water("lake", size=95.0, colour="#030612", ripple=1.0)
    band_power, _ = far_world(band=band, power=power, tones=tones, sky=False, far=5.0)
    bpy.data.objects["horizon band"].visible_glossy = True            # the water carries the last light of the sky
    deep = fx.galaxy(low="#0A0E30", high="#02030C", band=(0.2, -0.3, 0.93), width=0.4, strength=0.8, seed=seed)
    rng = np.random.default_rng(seed)
    n_sky = 160                                                       # the few great stars, which the water also carries
    sky = fx.Lights("sky", np.stack([rng.uniform(-120, 120, n_sky), rng.uniform(96, 118, n_sky), rng.uniform(5, 80, n_sky)], axis=1),
                    rng.uniform(0.04, 0.12, n_sky) * (1 + 1.5 * (rng.random(n_sky) < 0.04)), strength=3.0)
    sky_col = np.array([fx.rgb(c) for c in ("#FFE9C4", "#C8D8FF", "#FFD9F2", "#FFF4E4")])[rng.integers(0, 4, n_sky)]
    sky_gain, sky_rate, sky_phase = rng.uniform(0.15, 1.0, n_sky) ** 2, rng.uniform(0.6, 2.4, n_sky), rng.uniform(0, math.tau, n_sky)
    light = fx.link(bpy.data.objects.new("moonlight", bpy.data.lights.new("moonlight", "SUN")))
    light.data.energy, light.data.color, light.data.angle = moon, tuple(fx.rgb("#8E9BE8")), math.radians(9)
    light.rotation_euler = Vector((0.12, 0.93, 0.34)).to_track_quat("Z", "Y").to_euler()   # low and ahead: a cool path on the water

    def update(t, level=1.0):
        sky.colour(sky_col, level * sky_gain * (0.7 + 0.3 * np.sin(sky_rate * t + sky_phase)))
        deep["clock"].default_value = t
        deep["level"].default_value = 0.8 * (0.3 + 0.7 * min(1.0, level))
    return sock, band_power, update, rng


def lantern_kit(colour="#FFB45E", size=0.16, glow=0.13):
    """The parts of one paper lantern, made once and shared by every copy: a square shade of four paper panels
    in a dark wooden frame, a small paper heart pasted on each panel, and a wooden float."""
    w, h, top = size * 0.42, size * 1.15, size * 0.5
    panel = bpy.data.meshes.new("lantern paper")
    verts, faces = [], []
    for k in range(4):
        a0, a1 = math.pi / 4 + k * math.pi / 2, math.pi / 4 + (k + 1) * math.pi / 2
        base = len(verts)
        for a in (a0, a1):
            verts += [(w * 1.4142 * math.cos(a), w * 1.4142 * math.sin(a), 0.02 * size),
                      (top * 1.4142 * math.cos(a), top * 1.4142 * math.sin(a), h)]
        faces.append((base, base + 2, base + 3, base + 1))
    panel.from_pydata(verts, [], faces)
    panel.materials.append(fx.paper("lantern paper", colour, glow=glow, rough=0.7, through=0.66, fibre=0.7))
    wood = fx.paper("lantern wood", "#2A1A10", rough=0.6)
    frame_mesh = bpy.data.meshes.new("lantern frame")
    fv, ff = [], []

    def bar(p, q, r=size * 0.016):
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        e1 = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized() * r
        e2 = d.cross(e1).normalized() * r
        base = len(fv)
        for end in (p, q):
            fv.extend([tuple(end + e1 + e2), tuple(end - e1 + e2), tuple(end - e1 - e2), tuple(end + e1 - e2)])
        ff.extend([(base + i, base + (i + 1) % 4, base + 4 + (i + 1) % 4, base + 4 + i) for i in range(4)])
        ff.extend([(base + 3, base + 2, base + 1, base), (base + 4, base + 5, base + 6, base + 7)])
    low = [(w * 1.4142 * math.cos(math.pi / 4 + k * math.pi / 2), w * 1.4142 * math.sin(math.pi / 4 + k * math.pi / 2), 0.02 * size)
           for k in range(4)]
    high = [(top * 1.4142 * math.cos(math.pi / 4 + k * math.pi / 2), top * 1.4142 * math.sin(math.pi / 4 + k * math.pi / 2), h)
            for k in range(4)]
    for k in range(4):
        bar(low[k], high[k])
        bar(low[k], low[(k + 1) % 4])
        bar(high[k], high[(k + 1) % 4], size * 0.022)
    raft = size * 0.62
    base = len(fv)
    fv.extend([(-raft, -raft, -0.01 * size), (raft, -raft, -0.01 * size), (raft, raft, -0.01 * size), (-raft, raft, -0.01 * size),
               (-raft, -raft, 0.02 * size), (raft, -raft, 0.02 * size), (raft, raft, 0.02 * size), (-raft, raft, 0.02 * size)])
    ff.extend([(base + 4, base + 5, base + 6, base + 7), (base, base + 1, base + 5, base + 4), (base + 1, base + 2, base + 6, base + 5),
               (base + 2, base + 3, base + 7, base + 6), (base + 3, base, base + 4, base + 7)])
    frame_mesh.from_pydata(fv, [], ff)
    frame_mesh.materials.append(wood)
    frame_mesh.materials.append(fx.gold("lantern gilt", "#E9B566", rough=0.28, glow=0.04))
    for poly in frame_mesh.polygons:                                  # the top rim is gold leaf
        if all(frame_mesh.vertices[v].co.z > h - size * 0.05 for v in poly.vertices):
            poly.material_index = 1
    seal = fx.paper_heart("lantern heart", size * 0.2, fold=0.0, mat=fx.paper("lantern heart", "#E8505E", glow=0.25, through=0.5))
    seal.hide_render = True
    return dict(panel=panel, frame=frame_mesh, seal=seal.data, size=size, w=(w + top) / 2, h=h, colour=colour)


def lantern(kit, name, loc, turn=0.0, watts=5.0):
    """One lantern afloat: a copy of the kit with its own flame inside. Returns (holder, flame)."""
    holder = fx.link(bpy.data.objects.new(name, None))
    holder.location, holder.rotation_euler = loc, (0, 0, turn)
    for part in ("panel", "frame"):
        fx.link(bpy.data.objects.new(f"{name} {part}", kit[part])).parent = holder
    for k in range(4):
        a = k * math.pi / 2
        seal = fx.link(bpy.data.objects.new(f"{name} heart {k}", kit["seal"]))
        seal.parent = holder
        seal.location = ((kit["w"] + 0.004) * math.sin(a), -(kit["w"] + 0.004) * math.cos(a), kit["h"] * 0.52)
        seal.rotation_euler = (math.radians(-4), 0, a)
    flame = bpy.data.lights.new(name + " flame", "POINT")
    flame.energy, flame.color, flame.shadow_soft_size = watts, tuple(fx.rgb("#FFB25A")), kit["size"] * 0.12
    ob = fx.link(bpy.data.objects.new(name + " flame", flame))
    ob.parent = holder
    ob.location = (0, 0, kit["h"] * 0.3)
    return holder, flame


def lamps(o):
    """One lantern on still dark water, then a whole row, each drawn out into a broken path of light | videos 24 (0:36, 4:38 to 4:49), 01 (0:27)"""
    sc, cam = stage(o, "#050818", samples=48)
    sock, band, sky, rng = night_lake()
    kits = [lantern_kit(c) for c in ("#FFA94D", "#FFBE6A", "#FF9A5A")]

    def path(y):                                                      # the river of lanterns winds away toward the last light
        return -0.55 + (1.9 + 0.09 * y) * math.sin(0.33 * y) + 0.035 * y

    row = []
    spots = [(path(0.1 + 0.7 * k), 0.1 + 0.7 * k) for k in range(26)]
    spots = [(x + rng.uniform(-0.14, 0.14) * min(k, 1), y + rng.uniform(-0.15, 0.15) * min(k, 1)) for k, (x, y) in enumerate(spots)]
    for k in range(9):                                                # a few have drifted out of the row
        y = rng.uniform(2.5, 17.0)
        spots.append((path(y) + rng.choice((-1, 1)) * rng.uniform(0.7, 1.9), y))
    for k, (x, y) in enumerate(spots):
        holder, flame = lantern(kits[k % 3], f"lantern {k:02d}", (x, y, 0.0), turn=rng.uniform(0, math.tau))
        row.append((holder, flame, rng.uniform(0, math.tau), rng.uniform(0.7, 1.3)))
    # further off the row opens into hundreds more, too far to be more than their light
    n_far = 1000
    fy = 13.0 + 30.0 * rng.random(n_far) ** 0.9
    stray = rng.random(n_far) < 0.14                                  # most keep to the river; some have wandered
    fx_ = np.array([path(y) for y in fy]) + rng.normal(0, 1, n_far) * np.where(stray, 4.5, 0.3 + 0.07 * (fy - 13.0))
    far_p = np.stack([fx_, fy, np.full(n_far, 0.1)], axis=1)
    far_lights = fx.Lights("far lanterns", far_p, rng.uniform(0.045, 0.062, n_far), strength=1.15)
    far_col = np.array([fx.rgb(c) for c in ("#FF9440", "#FFA552", "#FF8648", "#FFB060")])[rng.integers(0, 4, n_far)]
    far_base, far_rate, far_phase = rng.uniform(0.55, 1.0, n_far), rng.uniform(4.0, 9.0, n_far), rng.uniform(0, math.tau, n_far)
    petal = fx.paper_heart("petal", 0.035, fold=0.12, mat=fx.paper("petal", "#F4B8B0", glow=0.05, fibre=0.5))
    petal.hide_render = True
    for k in range(130):                                              # paper hearts floating among the lanterns
        j = int(rng.integers(0, len(row)))
        ob = fx.link(bpy.data.objects.new(f"petal {k}", petal.data))
        ob.location = (row[j][0].location.x + rng.normal(0, 0.45), row[j][0].location.y + rng.normal(0, 0.45), 0.004)
        ob.rotation_euler = (math.pi / 2, 0, rng.uniform(0, math.tau))
        s_ = rng.uniform(0.6, 1.4)
        ob.scale = (s_, s_, s_)

    def frame(t):
        back = fx.ss(1.6, 8.4, t)                                       # close on one lantern, then the river of them is revealed
        eye = Vector((-0.95, -1.25, 0.22)).lerp(Vector((-2.4, -7.6, 4.8)), back)
        aim = Vector((-0.5, 0.2, 0.1)).lerp(Vector((0.9, 10.0, 0.0)), back)
        look(cam, eye + Vector((0.12 * math.sin(0.4 * t), 0, 0)), aim, 50 - 18 * back, fstop=2.0 + 4.0 * back)
        cam.data.dof.focus_distance = (Vector((-0.55, 0.1, 0.1)).lerp(Vector((0.2, 4.0, 0.1)), back) - eye).length
        sock["clock"].default_value = t
        sock["ripple"].default_value = 1.0 - 0.45 * fx.ss(5.0, 9.0, t)   # the water stills as the picture widens
        for holder, flame, phase, pace in row:
            holder.location.z = 0.006 * math.sin(pace * 1.1 * t + phase)
            holder.rotation_euler.x = 0.02 * math.sin(pace * 0.9 * t + phase)
            flame.energy = 5.0 * (0.86 + 0.14 * math.sin(pace * 7.0 * t + phase) * math.sin(pace * 2.3 * t))
        far_lights.colour(far_col, far_base * (0.88 + 0.12 * np.sin(far_rate * t + far_phase)))
        sky(t)
    return 9.0, frame


def climax(o):
    """Low, build, climax, release on a dark lake: one flame, then the lanterns kindle, the light breaks through, and the whole lake is alight | bible section 3; fx.Arc drives it"""
    sc, cam = stage(o, "#050818", samples=48)
    arc = fx.Arc([(0.0, 0.1), (5.0, 1.0), (7.8, 0.45)], build=1.7, release=2.6)
    beat = arc.climaxes()[0]                                          # the downbeat everything lands on
    sock, cool_band, sky, rng = night_lake(band="#5868D8", power=0.3, tones=("#0B0D2A", "#111436", "#181B44"), moon=0.01)
    lake_mat = bpy.data.objects["lake"].data.materials[0]
    at = Vector((0, 0, 0.92))
    heart = _hero(cam, at=at, size=0.3, key=30, side=22)
    hero_lamps, heart_flame, heart_root = list(_hero.lamps), _hero.flame, _hero.root
    warm_band, warm_power = fx.glow_patch("warm band", "#FF9E6E", 0.0, falloff=1.7)
    warm_band.location, warm_band.scale = (0, 79.5, 8.0), (100, 1, 14)   # mirrored in the lake, as the cool band is
    hung = hang_stars(22, seed=11)
    dawn = fx.link(bpy.data.objects.new("dawn", bpy.data.lights.new("dawn", "SUN")))
    dawn.data.color, dawn.data.angle = tuple(fx.rgb("#FFB880")), math.radians(10)
    dawn.rotation_euler = Vector((0.05, 0.95, 0.3)).to_track_quat("Z", "Y").to_euler()   # low, from behind the heart
    # the lanterns: unlit paper on the water until their turn comes. One burns through the low; those behind the
    # heart kindle one by one in the build; the downbeat sends a ring of kindling out across the whole lake
    kits = [lantern_kit(c, glow=0.0) for c in ("#FFA94D", "#FFBE6A", "#FF9A5A")]
    spots = [(-1.75, 2.9)]                                            # the one that burns through the low, left of the name
    while len(spots) < 13:                                            # behind the heart, where the close view can see them
        x, y = rng.uniform(-2.6, 2.6), rng.uniform(2.2, 6.0)
        if min(math.hypot(x - a, y - b) for a, b in spots) > 0.55:
            spots.append((x, y))
    while len(spots) < 50:                                            # all round, thinning with distance
        r, a = 1.0 + 7.5 * rng.random() ** 1.25, rng.uniform(0, math.tau)
        x, y = r * math.cos(a), r * math.sin(a)
        if min(math.hypot(x - a_, y - b_) for a_, b_ in spots) > 0.5 and not (abs(x) < 1.5 and -1.4 < y < -0.6) \
                and not (abs(x - 0.4) < 0.9 and y < -1.8):            # clear of the words and of the lens
            spots.append((x, y))
    row = []
    order = sorted(range(1, 13), key=lambda k: math.hypot(spots[k][0] - spots[0][0], spots[k][1] - spots[0][1]))
    early = {k: beat - 2.4 + 1.9 * n / 12 for n, k in enumerate(order)}
    for k, (x, y) in enumerate(spots):
        holder, flame = lantern(kits[k % 3], f"lantern {k:02d}", (x, y, 0.0), turn=rng.uniform(0, math.tau), watts=0.0)
        row.append((holder, flame, rng.uniform(0, math.tau), rng.uniform(0.7, 1.3), math.hypot(x, y), early.get(k)))
    n_far = 700                                                       # and hundreds more, out to the far shore
    fx_, fy = rng.uniform(-34, 34, n_far), 4.0 + 36.0 * rng.random(n_far) ** 0.8
    far_r = np.hypot(fx_, fy)
    keep = far_r > 8.5
    fx_, fy, far_r, n_far = fx_[keep], fy[keep], far_r[keep], int(keep.sum())
    far_lights = fx.Lights("far lanterns", np.stack([fx_, fy, np.full(n_far, 0.1)], axis=1), rng.uniform(0.045, 0.062, n_far),
                           strength=1.15)
    far_col = np.array([fx.rgb(c) for c in ("#FF9440", "#FFA552", "#FF8648", "#FFB060")])[rng.integers(0, 4, n_far)]
    far_base, far_rate, far_phase = rng.uniform(0.55, 1.0, n_far), rng.uniform(4.0, 9.0, n_far), rng.uniform(0, math.tau, n_far)
    # paper hearts and gold-leaf stars afloat: the ring of light crosses them and leaves them warmer
    afloat = [fx.paper("afloat paper", "#6C6498", rough=0.5, fibre=0.5), fx.gold("afloat gold", "#B89A6A", rough=0.3)]
    for i in range(150):
        r, a = 0.7 + 6.0 * rng.random() ** 0.9, rng.uniform(0, math.tau)
        if rng.random() < 0.3:
            ob = fx.paper_star(f"afloat {i}", size=rng.uniform(0.035, 0.07), mat=afloat[1])
        else:
            ob = fx.paper_heart(f"afloat {i}", rng.uniform(0.03, 0.055), fold=0.12, mat=afloat[0])
        ob.location = (r * math.cos(a), r * math.sin(a), 0.005)
        ob.rotation_euler = (math.pi / 2 + rng.uniform(-0.05, 0.05), 0, rng.uniform(0, math.tau))
    drive = [(fx.add_sweep(m, (0, 0, 0), warm, soft=1.2), fx.add_wave(m, (0, 0, 0), "#FFB45E", strength=power), amount)
             for m, warm, amount, power in ((afloat[0], "#FFC98A", 0.9, 1.5), (afloat[1], "#FFD08A", 0.5, 1.1))]
    ring = fx.add_wave(lake_mat, (0, 0, 0), "#FFA850", width=2.4, front=0.7, crest=0.3, strength=0.5, grain=30.0)
    # the light behind the heart: the one warm light of the low, and the sun of the climax
    source = Vector((0.05, 1.5, 1.02))
    beams = fx.Rays("breaking through", source, (0, -3, 1), length=4.6, count=26, colour="#FFC673", blockers=[heart], size=0.12)
    sun, sun_power = fx.glow_patch("sun", "#FFCF8A", 0.0, falloff=2.0)
    sun.location, sun.scale, sun.visible_glossy = source + Vector((0, 0.05, 0)), (1.0, 1, 1.0), False
    ember = pool("the one warm light", (0.05, 1.0, 1.0), "#FFB86A", 0.0, soft=0.12)
    no_paper = bpy.data.collections.new("the light behind the heart: all but its paper")
    no_paper.objects.link(heart)                                      # so the heart keeps its own glow and its hoops
    no_paper.collection_objects[0].light_linking.link_state = "EXCLUDE"   # when the light breaks through behind it
    ember.light_linking.receiver_collection = sun.light_linking.receiver_collection = no_paper
    # the burst, its dust, the sweep that comes last, and the confetti
    burst_ = fx.Burst("burst", ["#FFB84A", "#FFD27A", "#E8962C", "#FFA880"], cam, count=3000, speed=2.5, glints=22, size=0.0038,
                      life=3.4, seed=8, dust=16000, spokes=48, strength=6.5)
    dust = fx.Burst("dust", ["#FFE2A8", "#F6C46A"], cam, count=6000, speed=1.4, drag=1.5, life=4.6, size=0.0012, glints=0,
                    sink=0.03, strength=9, seed=5, grain=True)
    across = fx.Burst("across", ["#FFE2A8", "#FFC860", "#FFB8C6"], cam, count=2200, speed=3.2, drag=0.3,
                      direction=(1, 0.2, 0.08), spread=15, life=2.8, glints=14, sink=0.02, size=0.0024, soft=1.0, over=1.0,
                      swirl=0.12, wide=0.2, shutter=0.012, strength=22, seed=21, dust=7000)
    left = fx.Confetti("left", NINE, count=420, size=0.055, seed=12, foil=0.22)
    right = fx.Confetti("right", NINE, count=420, size=0.055, seed=31, foil=0.22)
    ribbons = [fx.Streamers("ribbons left", NINE, count=26, seed=17), fx.Streamers("ribbons right", NINE, count=26, seed=23)]
    lamp("on the confetti", (0.4, -2.4, 4.0), (0, 0.2, 1.4), "#FFE6C8", 0.0, size=3.0, mirror=False)
    on_paper = bpy.data.objects["on the confetti"].data
    near = fx.Flakes("near", ["#BFD0FF", "#FFE2B0", "#FFC8E0"], count=22)
    # the words: a small quiet name in the low; flecks that gather into a halo round the heart as the build rises,
    # and fly to the phrase as it lands, large, on the downbeat
    caps = Path(o.fonts) / "jost-latin-500-normal.ttf"
    italic = Path(o.fonts) / "cormorant-garamond-latin-600-italic.ttf"
    name = fx.Line("name", "GRATITUDE", caps, 0.045, (0, -0.25, 0.47), core="#D8D4F0", accent=NINE[1], strength=1.6, spacing=1.7)
    word_at = (0, -1.0, 0.36)
    phrase = fx.Letters("phrase", "Thank you.", italic, 0.5, word_at)   # real letters that rise out of the lake
    points = fx.text_points("Thank you.", italic, 0.5, (0, -1.004 - phrase.front, 0.36), count=3200)
    hrng = np.random.default_rng(14)                                  # a halo in the heart's own shape, for the build
    rim_pts = np.array(fx.heart_points(500, 0.3))[hrng.integers(0, 500, 3200)]
    grow = hrng.uniform(1.42, 1.8, 3200)
    halo = np.stack([at.x + rim_pts[:, 0] * grow + hrng.normal(0, 0.006, 3200), at.y + 0.1 + hrng.normal(0, 0.05, 3200),
                     at.z + (rim_pts[:, 1] + 0.045) * grow - 0.045 + hrng.normal(0, 0.006, 3200)], axis=1)
    flecks = fx.Gather("flecks", [(halo, grow < 1.52), points], ("#FFE9C4", "#FFC46B", "#FFD9A0"), cam,
                       scatter=((-2.6, -1.6, 0.15), (2.6, 1.2, 1.9)), size=0.004, glints=8)
    name.ob.hide_render = True

    def frame(t):
        e = arc.energy(t)
        hit = fx.swell(t, beat, 0.1, 2.6)                               # the downbeat itself
        warm = fx.ss(beat, beat + 1.2, t)                               # what the climax leaves behind
        build = fx.ss(beat - 1.9, beat - 0.2, t)
        hush = 1.0 - 0.5 * fx.ss(beat - 0.42, beat - 0.2, t) * (1.0 - fx.ss(beat - 0.08, beat, t))   # the breath before
        # the camera: a slow push in the low; it draws back a little as the build gathers; the downbeat throws it
        # back and up, fast at first and settling; then it glides on
        u = min(max((t - (beat - 0.1)) / 1.9, 0.0), 1.0)
        wide = 1.0 - (1.0 - u) ** 3
        close = Vector((0.55 - 0.08 * t, -2.9 + 0.09 * t - 0.55 * build, 0.86 + 0.2 * build))
        far = Vector((-1.5 + 0.22 * (t - beat), -5.5, 2.0 - 0.05 * (t - beat)))
        eye = close.lerp(far, wide)
        look(cam, eye, at.lerp(Vector((0, 0, 0.7)), wide), 46 - 4 * build - 14 * wide, fstop=2.0 + 2.5 * wide)
        cam.data.dof.focus_distance = (at - eye).length * (1 - 0.12 * wide)
        # light: dim and cool with one warm light; it gathers; a burst; then it settles warmer than it began
        dawn.data.energy = 0.02 * warm + 0.03 * hit
        for data, base in hero_lamps:
            data.energy = base * (0.7 + 0.5 * build * hush + 0.45 * hit + 0.35 * warm)
        _hero.shine((0.7 + 1.9 * build) * hush + 0.7 * hit + 1.7 * warm * (0.5 + 0.5 * e))   # the one warm light
        heart_root.rotation_euler = (0, 0, 0.1 * math.sin(0.5 * t) + 0.3 * fx.swell(t, beat + 0.2, 0.3, 2.5))
        ember.data.energy = (4 + 40 * build) * hush + 240 * hit + 70 * warm * e
        sun_power.default_value = (0.18 + 1.0 * build) * hush + 3.0 * (0.25 * warm + 0.75 * hit) * (0.5 + 0.5 * e)
        cool_band.default_value = 0.3 * (1 - warm)
        warm_power.default_value = 0.3 * build * hush + 0.75 * warm * (0.45 + 0.55 * e) + 0.4 * hit
        leak = 0.16 * fx.ss(beat - 1.3, beat - 0.3, t) * hush            # the light starts to find its way round the heart
        beams.frame(t, max(leak, fx.ss(beat - 0.05, beat + 0.35, t) * (0.35 + 0.65 * e)), toward=eye)
        sky(t, 0.35 + 0.65 * e)
        hung(t)
        near.frame(t, cam, 0.08 + 0.42 * e - 0.15 * warm, clear=[word_at, at], radius=0.24)
        # the lake: calm, shaken by the downbeat, calm again; the ring of kindling runs out over it
        since = max(0.0, t - beat)
        reach = 3.2 * since + 1.6 * since * since if t > beat else -10.0
        sock["clock"].default_value = t
        sock["ripple"].default_value = 0.5 + 1.0 * fx.swell(t, beat + 0.15, 0.25, 2.8) + 0.1 * warm
        ring["radius"].default_value = reach
        ring["gain"].default_value = fx.ss(beat, beat + 0.25, t) * (1.0 - fx.ss(beat + 2.2, beat + 3.6, t))
        for sweep, wav, amount in drive:
            wav["radius"].default_value = reach
            wav["gain"].default_value = fx.ss(beat, beat + 0.25, t) * (1.0 - fx.ss(beat + 1.9, beat + 3.2, t))
            sweep["front"].default_value = reach - 0.4
            sweep["amount"].default_value = amount
        for k, (holder, flame, phase, pace, r, t_lit) in enumerate(row):
            holder.location.z = 0.006 * math.sin(pace * 1.1 * t + phase)
            holder.rotation_euler.x = 0.02 * math.sin(pace * 0.9 * t + phase)
            lit = fx.ss(r - 0.5, r + 0.3, reach)
            if k == 0:
                lit = max(lit, 0.5)                                    # the one that burns through the low
            elif t_lit is not None:
                lit = max(lit, 0.8 * fx.ss(t_lit, t_lit + 0.5, t) * hush)
            flare = max(0.0, 1.0 - abs(reach - r) / 1.5)
            flame.energy = 6.0 * (lit * (0.86 + 0.14 * math.sin(pace * 7.0 * t + phase) * math.sin(pace * 2.3 * t)) + 1.3 * flare)
        far_lit = np.clip((reach - far_r + 1.0) / 2.0, 0, 1)
        far_lights.colour(far_col, far_lit * far_base * (0.88 + 0.12 * np.sin(far_rate * t + far_phase))
                          + 0.8 * np.clip(1.0 - np.abs(reach - far_r) / 2.5, 0, 1))
        # the hit
        burst_.frame(t, beat, (0, 0.4, 1.0), cam)
        dust.frame(t, beat, (0, 0.4, 1.0), cam)
        across.frame(t, beat + 1.5, eye + Vector((-2.1, 1.6, -0.7)), cam)   # the sweep comes last (video 20)
        left.release(t, beat + 0.05, (-2.0, -0.4, 0.05), direction=(0.45, 0.1, 1), spread=30, speed=5.6, floor=0.004)
        right.release(t, beat + 0.2, (2.0, -0.4, 0.05), direction=(-0.45, 0.1, 1), spread=30, speed=5.6, floor=0.004)
        ribbons[0].release(t, beat + 0.02, (-2.0, -0.4, 0.05), direction=(0.5, 0.15, 1), spread=24, speed=6.4, floor=0.0)
        ribbons[1].release(t, beat + 0.14, (2.0, -0.4, 0.05), direction=(-0.5, 0.15, 1), spread=24, speed=6.4, floor=0.0)
        on_paper.energy = 420 * fx.ss(beat, beat + 0.4, t)
        # the words
        name.rise(t, 0.9, seconds=1.2, lift=0.4)
        name.leave(t, beat - 1.9, seconds=0.8)
        flecks.frame(t, fx.ss(beat - 2.5, beat - 0.45, t) + fx.ss(beat - 0.05, beat + 1.25, t), cam, adrift=0.2,
                     gain=(0.12 + 0.88 * fx.ss(beat - 2.7, beat - 1.2, t)) * (1.0 - 0.6 * fx.ss(beat + 1.8, beat + 3.4, t)))
        phrase.frame(t, beat + 0.15, leave=beat + 4.5)                  # the burst first, then the word
    return 10.5, frame


PROOFS = [comets, answer, shadow, sweep, lettering, ring, reveal, horizon, drawing, sparkle,
          figure_constellation, figure_pixels, figure_glitter, opening,
          burst, wave, confetti, rays, gather, flakes, flourish, earth, lamps, climax]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--fonts", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--still", action="store_true", help="three frames of each proof")
    p.add_argument("--at", default="", help="only these moments of each proof, in seconds (1.5,3)")
    p.add_argument("--fps", type=float, default=24.0)
    p.add_argument("--scale", type=float, default=1 / 3)
    p.add_argument("--gpu", action="store_true")
    p.add_argument("--quality", type=float, default=1.0, help="multiplies each proof's samples (2 is cleaner and twice as slow)")
    p.add_argument("--part", default="", help="render only part K of N of each proof's frames, as K/N (0/4 is the first quarter)")
    o = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    for proof in PROOFS:
        if o.only and proof.__name__ not in o.only.split(","):
            continue
        seconds, frame = proof(o)
        out = Path(o.out) / proof.__name__
        out.mkdir(parents=True, exist_ok=True)
        (out / "about.txt").write_text(proof.__doc__.strip() + f"\n{seconds}\n")
        total = int(seconds * o.fps)
        steps = [int(seconds * o.fps * k) for k in (0.3, 0.62, 0.9)] if o.still else range(total)
        if o.at:
            steps = [int(float(x) * o.fps) for x in o.at.split(",")]
        elif o.part and not o.still:
            k, n = (int(x) for x in o.part.split("/"))
            steps = [i for i in range(total) if i * n // total == k]
        for k in steps:
            frame(k / o.fps)
            bpy.context.scene.render.filepath = str((out / f"{k:04d}.png").resolve())
            bpy.ops.render.render(write_still=True)
        print(f"FXDEMO {proof.__name__} done ({len(list(steps))} frames)", flush=True)


if __name__ == "__main__":
    main()
