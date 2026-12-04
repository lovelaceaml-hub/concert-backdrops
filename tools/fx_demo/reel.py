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
    sc.cycles.samples = samples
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


def lamp(name, loc, target, colour, watts, size=0.4, spot=False):
    data = bpy.data.lights.new(name, "SPOT" if spot else "AREA")
    data.energy, data.color = watts, tuple(fx.rgb(colour))
    if spot:
        data.spot_size, data.shadow_soft_size = math.radians(48), 0.02
    else:
        data.size = size
    ob = fx.link(bpy.data.objects.new(name, data))
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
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
def _hero(cam, colour="#F2D6C0", size=0.3, at=(0, 0, 0.62), key=170.0):
    heart = fx.paper_heart("heart", size, fold=0.26, mat=fx.paper("heart", colour, glow=0.1))
    heart.location = at
    look(cam, (0, -3.2, 0.9), at, 35)
    fx.three_light(at, cam, key=key)
    lamp("side", (-1.6, -1.2, 1.1), at, "#FFD9B0", 60, size=0.8)
    return heart


def burst(o):
    """A burst of glitter on the downbeat, then a sweep across the foreground | videos 20 (5:18), 23 (3:03, kept warm)"""
    sc, cam = stage(o)
    floor()
    _hero(cam)
    behind = fx.Burst("behind", ["#FFD27A", "#FFE9C4", "#FF9FB8", "#FFB36B"], cam, count=520, speed=1.7, seed=8)
    across = fx.Burst("across", ["#FFE9C4", "#FFD27A", "#FFB8C6"], cam, count=700, speed=3.0, drag=0.25,
                      direction=(1, 0.1, 0.07), spread=9, life=2.4, glints=8, sink=0.02, size=0.0045, streak=5,
                      lag=0.0035, soft=1.2, strength=14, seed=21)
    flash, power = fx.glow_patch("flash", "#FFB870", 0.0, falloff=3.2)
    flash.location, flash.scale = (0, 1.2, 0.7), (1.3, 1, 1.3)

    def frame(t):
        look(cam, (0.18 * math.sin(0.4 * t), -3.3 + 0.1 * t, 0.9), (0, 0, 0.62), 35)
        behind.frame(t, 0.9, (0, 0.4, 0.7), cam)
        across.frame(t, 2.5, (-1.5, -1.9, 0.52), cam)
        power.default_value = 0.7 * fx.swell(t, 0.9, 0.1, 1.5)
    return 5.0, frame


def wave(o):
    """A wave of glow rolls out from where the word lands, and the place stays warmer | bible section 3; videos 14 (4:57), 23"""
    sc, cam = stage(o)
    ground = land("#1B1836", height=0.14)
    _hero(cam, at=(0, 0, 0.5), size=0.24, key=120)
    moon = fx.link(bpy.data.objects.new("low moon", bpy.data.lights.new("low moon", "SUN")))
    moon.data.energy, moon.data.color, moon.data.angle = 0.9, tuple(fx.rgb("#8E9BE8")), math.radians(6)
    moon.rotation_euler = (math.radians(78), 0, math.radians(-115))
    star_mat = fx.paper("stars", "#6A62A8", rough=0.5)
    rng = np.random.default_rng(5)
    for i in range(90):
        r, a = 0.6 + 4.2 * rng.random() ** 0.8, rng.random() * math.tau
        st = fx.paper_star(f"star{i}", size=rng.uniform(0.06, 0.12), mat=star_mat)
        st.location = (r * math.cos(a), r * math.sin(a) * 0.9 + 0.6, rng.uniform(0.12, 0.2))
        st.rotation_euler = (rng.uniform(-0.3, 0.3), rng.uniform(-0.5, 0.5), rng.uniform(-0.6, 0.6))
    drive = []
    for m, warm, amount in ((ground.data.materials[0], "#553040", 0.5), (star_mat, "#FFC98A", 0.9)):
        drive.append((fx.add_sweep(m, (0, 0, 0), warm, soft=1.2), fx.add_wave(m, (0, 0, 0), "#FFB45E"), amount))

    def frame(t):
        look(cam, (0.5 + 0.2 * t, -3.6 - 0.25 * t, 1.5 + 0.28 * t), (0, 0.6, 0.25), 32)
        radius = max(0.0, 2.1 * (t - 0.9))
        for sweep, wav, amount in drive:
            wav["radius"].default_value = radius - 0.05 if t > 0.9 else -10.0
            wav["gain"].default_value = 1.0 - fx.ss(3.2, 4.4, t)
            sweep["front"].default_value = radius - 0.4
            sweep["amount"].default_value = amount
    return 4.8, frame


def confetti(o):
    """Nine-colour paper confetti: thrown on the downbeat, falling as paper falls, coming to rest | bible sections 3 and 6"""
    sc, cam = stage(o)
    floor("#191631", rough=0.85)
    _hero(cam, at=(0, 0.3, 0.55), size=0.26)
    lamp("above", (0.6, -1.4, 3.4), (0, 0.2, 1.2), "#FFE6C8", 150, size=2.6)
    lamp("back", (-1.8, 2.6, 1.9), (0, 0, 0.9), "#C8B6FF", 300, size=1.5)
    a = fx.Confetti("left", NINE, count=260, size=0.05, seed=12)
    b = fx.Confetti("right", NINE, count=260, size=0.05, seed=31)

    def frame(t):
        look(cam, (0.5 * math.sin(0.22 * t), -3.2, 0.95 + 0.03 * t), (0, 0, 0.7), 32)
        a.release(t, 0.5, (-1.7, -0.2, 0.05), direction=(0.5, 0.1, 1), spread=30, speed=4.8, floor=0.0)
        b.release(t, 0.66, (1.7, -0.2, 0.05), direction=(-0.5, 0.1, 1), spread=30, speed=4.8, floor=0.0)
    return 6.0, frame


def rays(o):
    """Light breaks through behind the heart: soft shafts that the heart itself cuts | videos 19 (1:02), 23 (0:17)"""
    sc, cam = stage(o)
    floor()
    heart = _hero(cam, colour="#E9C8B8", key=60)
    source = (0.05, 1.5, 0.74)
    beams = fx.Rays("dawn", source, (0, -3.2, 0.9), length=3.6, count=26, colour="#FFD9A0", blockers=[heart])
    sun, power = fx.glow_patch("sun", "#FFD9A0", 0.0, falloff=2.0)
    sun.location, sun.scale = (0.05, 1.55, 0.74), (0.9, 1, 0.9)
    motes, twinkle = fx.sparkle_tiers("motes", (-1.8, -1.5, 0.1), (1.8, 1.2, 1.8), ["#FFE9C4", "#FFD27A"], far=14, fine=120)

    def frame(t):
        look(cam, (0.7 * math.sin(0.35 * t - 0.6), -3.2, 0.9 + 0.05 * t), (0, 0, 0.66), 35)
        up = fx.ss(0.5, 2.0, t)
        beams.frame(t, 1.0 * up, toward=cam.location)
        power.default_value = 3.0 * up
        twinkle(t, 0.3 + 0.7 * up)
    return 5.0, frame


def gather(o):
    """Flecks drift, gather into the words, let go and gather into a heart | videos 26 (5:21), 24 (5:10), 20 (0:10)"""
    sc, cam = stage(o)
    floor()
    look(cam, (0, -3.0, 0.8), (0, 0, 0.8), 40)
    italic = Path(o.fonts) / "cormorant-garamond-latin-600-italic.ttf"
    words = fx.text_points("Thank you", italic, 0.36, (0, 0, 0.82), count=3000)
    solid = fx.Line("solid", "Thank you", italic, 0.36, (0, 0.004, 0.82), core="#FFF1DC", accent=NINE[1], strength=2.2)
    shape = fx.paper_heart("shape", 0.42, fold=0.0)
    shape.location = (0, 0, 0.85)
    bpy.context.view_layer.update()
    heart = fx.shape_points(shape, 3000, edge=0.5)
    shape.hide_render = True
    flecks = fx.Gather("flecks", [words, heart], ("#FFE9C4", "#FFC46B"), cam, scatter=((-2.2, -0.6, 0.15), (2.2, 1.4, 1.7)))

    def frame(t):
        look(cam, (0.25 * math.sin(0.3 * t), -3.0 + 0.04 * t, 0.8), (0, 0, 0.8), 40)
        stage_ = fx.ss(0.3, 2.3, t) + fx.ss(4.3, 6.2, t)
        flecks.frame(t, stage_, cam)
        solid.rise(t, 1.9, seconds=0.7, lift=0.0)                      # the solid letters come up under the flecks
        solid.leave(t, 4.1, seconds=0.5)
    return 7.2, frame


PROOFS = [comets, answer, shadow, sweep, lettering, ring, reveal, horizon, drawing, sparkle,
          figure_constellation, figure_pixels, figure_glitter, opening,
          burst, wave, confetti, rays, gather]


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
    o = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    for proof in PROOFS:
        if o.only and proof.__name__ not in o.only.split(","):
            continue
        seconds, frame = proof(o)
        out = Path(o.out) / proof.__name__
        out.mkdir(parents=True, exist_ok=True)
        (out / "about.txt").write_text(proof.__doc__.strip() + f"\n{seconds}\n")
        steps = [int(seconds * o.fps * k) for k in (0.3, 0.62, 0.9)] if o.still else range(int(seconds * o.fps))
        if o.at:
            steps = [int(float(x) * o.fps) for x in o.at.split(",")]
        for k in steps:
            frame(k / o.fps)
            bpy.context.scene.render.filepath = str((out / f"{k:04d}.png").resolve())
            bpy.ops.render.render(write_still=True)
        print(f"FXDEMO {proof.__name__} done ({len(list(steps))} frames)", flush=True)


if __name__ == "__main__":
    main()
