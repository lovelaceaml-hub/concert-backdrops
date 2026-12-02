"""Song 9, Let's Save the World: the 3D film in Blender (the whole Earth from orbit; design project-docs/concert-bible/
songs/s09.md). Builds the animated scene once (keyframes on the music sync's marks) and renders a range of frames.

    blender -b --factory-startup -P tools/s09_3d/film.py -- --start 270 --end 400 --out work/s09_film --res 1920x1080

Frames are at 30 per second (frame f is the film's time f / 30 s); the cloud job fills in the frames between to make
60 per second. The film covers 9 s to 266 s: the shared title card before it and the shared ending after it come from
the engine's bookends layer (engine/songs/s09_bookends.py), which the finishing step blends over and around it.

Story (times on the soloist recording): rising to the sunlit Earth; low orbit along the bright limb (verse 1); the
first ribbon of kind words and Greeting (1:00); more ribbons as we travel round, the land blooming where they pass;
the ribbon's ends meet and Gratitude (1:55); a high drift (interlude); a storm over one region, the ribbons there
thin (verse 2); the storm parts and Inclusiveness (2:52); a wide orbit with ribbons in all nine colours (chorus 2);
the pause; Concession and every ribbon flaring on the 4:02 peak; the ribbons drawn into a heart holding the Earth.
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene as SC  # noqa: E402

ROOT = SC.ROOT
FPS = 30
MARKS = {k: float(v) for k, v in json.load(open(os.path.join(ROOT, "engine", "songs", "s09_sync.json")))["marks"].items()}
M = MARKS
GREET = M["call"] + 1.0
GRAT = M["chorus1"] + 0.5
INCL = M["enc_form"]
PEAK = M["peak"]
CONC = PEAK - 2.5
CLIMB = M["ending"]
R = SC.R_EARTH


def fr(t):
    return int(round(t * FPS))


def smooth(a, b, x):
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def key(obj, path, t, value, index=-1):
    if index >= 0:
        getattr(obj, path)[index] = value
    else:
        setattr(obj, path, value)
    obj.keyframe_insert(path, index=index, frame=fr(t))


def key_input(node_input, t, value):
    node_input.default_value = value
    node_input.keyframe_insert("default_value", frame=fr(t))


def linear(obj):
    ad = obj.animation_data
    if ad and ad.action:
        for fc in _fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def _fcurves(action):
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    out = []                                   # layered actions (Blender 4.4 and later)
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out.extend(bag.fcurves)
    return out


# ------------------------------------------------------------------------------------------- the camera
CAM_KEYS = [  # t, azimuth (deg), elevation (deg), distance, look-along (0 = at the Earth, 1 = along the limb)
    (0.0, -40, 10, 900, 0.0), (9.0, -34, 11, 620, 0.0), (16.0, -24, 14, 330, 0.0), (M["globe"], -8, 18, 123, 0.85),
    (M["call"], 14, 20, 124, 0.8), (M["verse1b"], 24, 22, 138, 0.6), (M["w_mission"] + 15, 42, 24, 165, 0.4),
    (M["chorus1"], 62, 25, 195, 0.25), (M["interlude"], 80, 28, 255, 0.1), (M["verse2"], 95, 24, 300, 0.0),
    (M["enc_symbol"], 118, 18, 232, 0.1), (M["climax"], 136, 15, 262, 0.0), (M["climax"] + 21, 172, 22, 330, 0.0),
    (M["pause"], 208, 20, 330, 0.0), (PEAK, 224, 14, 285, 0.0), (CLIMB - 6.0, 234, 6, 380, 0.0),
    (CLIMB + 2.0, 238, 2, 520, 0.0), (291.0, 241, 2, 545, 0.0),
]


def _interp(t):
    ks = CAM_KEYS
    if t <= ks[0][0]:
        return ks[0][1:]
    for (t0, *a), (t1, *b) in zip(ks, ks[1:]):
        if t0 <= t <= t1:
            u = smooth(t0, t1, t) * 0.65 + 0.35 * (t - t0) / (t1 - t0)     # eased, but never stopping
            return [x + (y - x) * u for x, y in zip(a, b)]
    return ks[-1][1:]


def cam_pose(t):
    az, el, dist, k = _interp(t)
    az, el = math.radians(az), math.radians(el)
    pos = Vector((dist * math.cos(el) * math.sin(az), -dist * math.cos(el) * math.cos(az), dist * math.sin(el)))
    out = pos.normalized()
    travel = Vector((math.cos(az), math.sin(az), 0.0)).normalized()        # direction of increasing azimuth
    limb = pos + travel * 70.0 - out * 18.0 + Vector((0, 0, 14.0))
    tgt = Vector((0, 0, 0)).lerp(limb, k)
    return pos, tgt


def make_camera():
    cd = bpy.data.cameras.new("camera")
    cd.lens = 30.0
    cd.clip_start = 0.1
    cd.clip_end = 100000.0
    cam = SC.link(bpy.data.objects.new("camera", cd))
    bpy.context.scene.camera = cam
    cam.rotation_mode = "QUATERNION"
    t = 0.0
    while t <= 291.0:
        pos, tgt = cam_pose(t)
        cam.location = pos
        cam.rotation_quaternion = (tgt - pos).to_track_quat("-Z", "Y")
        cam.keyframe_insert("location", frame=fr(t))
        cam.keyframe_insert("rotation_quaternion", frame=fr(t))
        t += 0.5
    # the sun rides with the camera, from up and to the left behind it, so the side we see is always in daylight
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 5.0
    sun.color = SC.hexrgb("#FFF0DC")[:3]
    sun.angle = math.radians(0.6)
    so = SC.link(bpy.data.objects.new("sun", sun))
    so.parent = cam
    so.rotation_euler = Vector((0.45, -0.55, -1.0)).normalized().to_track_quat("-Z", "Y").to_euler()
    return cam


# ------------------------------------------------------------------------------------------- the Earth
def make_earth():
    e = SC.sphere("earth", R, SC.earth_material(0.03))
    c = SC.sphere("clouds", R * 1.012, SC.cloud_material(), segs=192, rings=96)
    a = SC.sphere("atmosphere", R * 1.045, SC.atmosphere_material(), segs=192, rings=96)
    a.visible_shadow = False
    for o, turn in ((e, 18.0), (c, 26.0)):           # the Earth turns slowly beneath; the clouds a little faster
        key(o, "rotation_euler", 0.0, 0.0, index=2)
        key(o, "rotation_euler", 291.0, math.radians(turn), index=2)
        linear(o)
    gate = [n for n in e.data.materials[0].node_tree.nodes if n.label == "bloom gate"][0]
    for t, reach in [(0, 0.03), (M["call"], 0.05), (M["verse1b"], 0.12), (M["chorus1"], 0.3), (M["interlude"], 0.35),
                     (INCL, 0.4), (INCL + 6, 0.5), (M["climax"], 0.55), (M["pause"], 0.8), (PEAK, 0.95),
                     (PEAK + 4, 1.0)]:
        r = 0.62 * reach
        key_input(gate.inputs["From Min"], t, 1.0 - r - 0.04)
        key_input(gate.inputs["From Max"], t, 1.0 - r + 0.04)
    return e, c


def make_storm(clouds):
    """A dark storm over one region in verse 2 (on the cloud layer, so it turns with it); it gathers, then parts."""
    pos, _ = cam_pose(INCL)
    d_world = pos.normalized()
    spin_at = math.radians(26.0) * INCL / 291.0
    d_local = Matrix.Rotation(-spin_at, 3, "Z") @ d_world
    m, nt = SC.new_mat("storm")
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = SC.hexrgb("#5A6070")
    b.inputs["Roughness"].default_value = 0.95
    tc = N.new("ShaderNodeTexCoord")
    nrm = N.new("ShaderNodeVectorMath")
    nrm.operation = "NORMALIZE"
    L.new(tc.outputs["Object"], nrm.inputs[0])
    dot = N.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = d_local
    L.new(nrm.outputs["Vector"], dot.inputs[0])
    cap = N.new("ShaderNodeMapRange")
    cap.inputs["From Min"].default_value = 0.80
    cap.inputs["From Max"].default_value = 0.95
    L.new(dot.outputs["Value"], cap.inputs["Value"])
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 9.0
    nz.inputs["Detail"].default_value = 10.0
    L.new(tc.outputs["Generated"], nz.inputs["Vector"])
    nzr = N.new("ShaderNodeMapRange")
    nzr.inputs["From Min"].default_value = 0.35
    nzr.inputs["From Max"].default_value = 0.6
    L.new(nz.outputs["Fac"], nzr.inputs["Value"])
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    L.new(cap.outputs["Result"], mul.inputs[0])
    L.new(nzr.outputs["Result"], mul.inputs[1])
    amt = N.new("ShaderNodeValue")
    amt.label = "storm amount"
    mul2 = N.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    L.new(mul.outputs[0], mul2.inputs[0])
    L.new(amt.outputs[0], mul2.inputs[1])
    L.new(mul2.outputs[0], b.inputs["Alpha"])
    for t, v in [(0, 0.0), (M["verse2"], 0.0), (M["verse2"] + 8, 1.0), (INCL - 1, 1.0), (INCL + 6, 0.0), (291, 0.0)]:
        amt.outputs[0].default_value = v
        amt.outputs[0].keyframe_insert("default_value", frame=fr(t))
    st = SC.sphere("storm", R * 1.016, m, segs=192, rings=96)
    st.parent = clouds
    return st


# ------------------------------------------------------------------------------------------- the ribbons and words
RINGS = [  # (normal, appears at, colour index, kind words)
    ((0.15, 0.25, 1.0), GREET - 1.5, 0, [0, 1, 2, 3]),
    ((0.8, 0.1, 0.6), M["verse1b"] + 6, 1, [4, 5, 6]),
    ((-0.6, 0.4, 0.7), M["w_mission"] + 6, 3, [7, 8, 9]),
    ((0.3, -0.7, 0.6), M["w_mission"] + 22, 4, [10, 11, 12]),
    ((-0.2, 0.9, 0.4), M["chorus1"] - 3, 7, [13, 14, 15]),
    ((0.9, -0.3, 0.2), M["interlude"] + 2, 2, [16, 17, 0]),
    ((-0.8, -0.4, 0.5), M["climax"] + 1, 5, [1, 6, 4]),
    ((0.5, 0.6, 0.6), M["climax"] + 9, 6, [2, 9, 13]),
    ((-0.4, -0.8, 0.4), M["climax"] + 17, 8, [5, 7, 14]),
]


def make_ribbons(cam):
    out = []
    for k, (nrm, t0, ci, words) in enumerate(RINGS):
        rr = R * (1.08 + 0.022 * k)
        pts = SC.ring_points(nrm, rr, wobble=0.008, phase=k)
        pts.append(pts[0])                    # an open line whose ends meet: Blender ignores draw-on on closed loops
        rb = SC.ribbon("ribbon %d" % k, pts, SC.NINE[ci], width=0.32, strength=8.0, cyclic=False)
        cu = rb.data
        cu.bevel_factor_mapping_end = "SPLINE"
        for t, v in [(0, 0.0), (t0, 0.0), (t0 + 7.0, 1.0)]:
            cu.bevel_factor_end = v
            cu.keyframe_insert("bevel_factor_end", frame=fr(t))
        em = cu.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        thin = 0.35 if k < 6 else 1.0            # the ribbons near the storm thin and flicker in verse 2
        for t, v in [(0, 8.0), (M["verse2"] + 6, 8.0), (M["verse2"] + 10, 8.0 * thin), (INCL - 1, 8.0 * thin),
                     (INCL + 3, 9.0), (PEAK - 0.4, 9.0), (PEAK + 0.2, 26.0), (PEAK + 3.0, 10.0), (CLIMB - 6, 9.0),
                     (CLIMB + 1, 0.0)]:
            key_input(em, t, v)
        # kind words in many languages riding the ribbon, each turned to the camera, appearing as it draws on
        a = Vector(nrm).normalized().orthogonal().normalized()
        b = Vector(nrm).normalized().cross(a).normalized()
        for j, wi in enumerate(words):
            th = 2 * math.pi * (0.08 + 0.27 * j + 0.05 * k)
            p = a * (rr * math.cos(th)) + b * (rr * math.sin(th))
            w, font = SC.KIND[wi]
            o = SC.lit_text(w, "#FFF1E4", p + p.normalized() * 3.0, 5.0, font=font, strength=4.0)
            c = o.constraints.new("TRACK_TO")
            c.target = cam
            c.track_axis = "TRACK_Z"
            c.up_axis = "UP_Y"
            ta = t0 + 7.0 * th / (2 * math.pi)
            for t, s in [(0, 0.001), (ta, 0.001), (ta + 1.0, 1.0), (CLIMB - 6, 1.0), (CLIMB - 3, 0.001)]:
                o.scale = (s, s, s)
                o.keyframe_insert("scale", frame=fr(t))
        out.append(rb)
    return out


def make_heart(cam):
    """At the end the ribbons are drawn into a heart that holds the Earth, facing where the camera will be."""
    pos, _ = cam_pose(CLIMB + 2.0)
    f = (-pos).normalized()
    right = f.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(f).normalized()
    cols = ["#EA5A5E", "#F2B25E", "#5ABA5A", "#62B2FA"]
    for k, col in enumerate(cols):
        pts = []
        for i in range(600):
            s = 2 * math.pi * i / 600
            x = 16 * math.sin(s) ** 3
            z = 13 * math.cos(s) - 5 * math.cos(2 * s) - 2 * math.cos(3 * s) - math.cos(4 * s)
            kk = R * (1.34 + 0.035 * k) / 16.0
            pts.append(right * (x * kk) + up * (z * kk + R * 0.22) - f * (R * 1.15 - 0.6 * k))
        pts.append(pts[0])
        rb = SC.ribbon("heart %d" % k, pts, col, width=0.55, strength=7.0, cyclic=False)
        cu = rb.data
        cu.bevel_factor_mapping_end = "SPLINE"
        for t, v in [(0, 0.0), (CLIMB - 7.0 + 0.4 * k, 0.0), (CLIMB - 1.0 + 0.4 * k, 1.0)]:
            cu.bevel_factor_end = v
            cu.keyframe_insert("bevel_factor_end", frame=fr(t))


EXPR_PLACES = [  # name, form time, readable seconds, (x, y) in the picture as a share of the half-height
    ("Greeting", GREET, 8.0, (0.0, 0.34)),
    ("Gratitude", GRAT, 9.0, (0.0, 0.32)),
    ("Inclusiveness", INCL, 8.0, (0.0, 0.34)),
    ("Concession", CONC, 9.0, (0.0, 0.34)),
]


def make_expressions(cam):
    """The four expressions, lit 3D words in front of the lens (riding with the camera so they stay readable),
    gathering in over 1.2 s, held, then drifting off and fading."""
    dist = 40.0
    half = dist * math.tan(math.atan(18.0 / cam.data.lens))
    for name, t0, read, (x, y) in EXPR_PLACES:
        text, col = SC.EXPR[name]
        size = 3.3 if "\n" not in text else 2.6
        o = SC.lit_text(text, col, (0, 0, 0), size, strength=6.0)
        o.parent = cam
        o.location = (x * half, y * half, -dist)
        for t, s, dz in [(0, 0.001, 0), (t0, 0.001, 0), (t0 + 1.2, 1.0, 0), (t0 + 1.2 + read, 1.0, 2.0),
                         (t0 + 2.6 + read, 0.001, 4.0)]:
            o.scale = (s, s, s)
            o.keyframe_insert("scale", frame=fr(t))
            o.location = (x * half, y * half + dz * 0.3, -dist + dz)
            o.keyframe_insert("location", frame=fr(t))


def make_petals(cam):
    """Carnation petals drifting in the sunlight in front of the lens, more as the love spreads."""
    SC.petals((0, 0, 0), (60, 34, 40), 110, size=0.42)
    holder = SC.link(bpy.data.objects.new("petal cloud", None))
    holder.parent = cam
    holder.location = (0, 0, -40)
    for o in [o for o in bpy.data.objects if o.name.startswith("petal ") and o.name != "petal cloud"]:
        o.parent = holder
    holder.rotation_mode = "XYZ"
    key(holder, "rotation_euler", 0.0, (0.0, 0.0, 0.0))
    key(holder, "rotation_euler", 291.0, (0.6, 1.4, 0.3))
    linear(holder)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    SC.space(sun_dir=(-0.55, -0.6, 0.35), sun_strength=0.0)
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)                    # the film's sun rides with the camera instead
    cam = make_camera()
    _, clouds = make_earth()
    make_storm(clouds)
    make_ribbons(cam)
    make_heart(cam)
    make_expressions(cam)
    make_petals(cam)
    return sc


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, required=True)
    ap.add_argument("--end", type=int, required=True)
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--out", default="work/s09_film")
    ap.add_argument("--res", default="1920x1080")
    ap.add_argument("--samples", type=int, default=12)
    a = ap.parse_args(argv)
    sc = build()
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = a.samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.use_persistent_data = True
    w, h = (int(v) for v in a.res.split("x"))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = "AgX"
    looks = [i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items]
    sc.view_settings.look = "AgX - Medium High Contrast" if "AgX - Medium High Contrast" in looks else "None"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.compression = 15
    os.makedirs(a.out, exist_ok=True)
    sc.frame_start, sc.frame_end, sc.frame_step = a.start, a.end, a.step
    sc.render.filepath = os.path.join(os.path.abspath(a.out), "f")
    bpy.ops.render.render(animation=True)
    print("RENDERED", a.start, a.end, a.step)


if __name__ == "__main__":
    main()
