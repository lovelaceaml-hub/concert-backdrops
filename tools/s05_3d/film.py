"""Song 5 "Blessings above the clouds": the 3D film frames, rendered in Blender (Cycles on CPU).

Builds the sky once (tools/s05_3d/scene.py: a sea of real volumetric clouds rendered by sprites.py, towers on
the horizon, the sun's rays), then for each frame sets everything that changes with the music
(tools/s05_3d/timeline.py) and renders it: the sunrise (sky, sun, the clouds' light from violet dawn to warm
morning, exposure), the rays breaking through and sweeping through the clouds, brighter on the downbeats; blessings
falling as glowing petals, more as the blessings are given; glowing carnations opening among the clouds on the
downbeats; the lit words of Mother's love ahead of the camera (each on a beat) and kind words in other languages;
a great burst of rising petals at the climax; and the camera gliding over the clouds toward the sunrise, always
moving, with depth of field.
The shared 2D bookends (title card, corner logo, Earth to emblem, end card) are laid on afterwards by overlay.py.

    blender -b --factory-startup -P tools/s05_3d/film.py -- --frames 0 120 --out work/s05_film/frames \
        [--res 1920x1080] [--samples 8]
"""
import argparse
import importlib.util
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timeline as TL                              # noqa: E402

_spec = importlib.util.spec_from_file_location("s05_scene", os.path.join(HERE, "scene.py"))
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
M = S.M
ss, lerp, window, T, R = TL.ss, TL.lerp, TL.window, TL.T, TL.R
STATE = {}


# ------------------------------------------------------------------------------------------- build once
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S.materials()
    sun, sky, rays = S.cloud_world(sun_el=-1.0, sun_az=10, sky_strength=0.9, warm=0.25, sun_energy=0.0)
    wt = bpy.context.scene.world.node_tree
    STATE["sun"], STATE["sky"], STATE["rays"] = sun, sky, rays
    STATE["bg"] = next(n for n in wt.nodes if n.type == "BACKGROUND")
    STATE["warm"] = next(n for n in wt.nodes if n.bl_idname == "ShaderNodeMix")
    # blessings falling as glowing petals: three layers around the camera's path, each falling and wrapping
    STATE["rain"] = []
    for i in range(3):
        o = S.falling_petals(f"rain {i}", (0, 0, 0), (140, 160, 70), 160, seed=20 + i, size=(1.4, 2.6))
        STATE["rain"].append((o, M["_grow"][f"rain {i}"][0], i / 3.0))
    # the climax: petals of light rising
    STATE["burst"] = S.falling_petals("burst", (0, 0, 0), (420, 300, 60), 900, seed=30, size=(2.0, 4.0))
    STATE["burst_grow"] = M["_grow"]["burst"][0]
    # glowing carnations drifting among the cloud tops, opening in turn
    rng = np.random.default_rng(4)
    STATE["blooms"] = []
    kinds = ["carnation", "carnation_pink", "carnation_white"]
    for j, tb in enumerate(TL.BLOOMS):
        y0 = lerp(-900.0, 300.0, j / max(len(TL.BLOOMS) - 1, 1))
        n = 24
        P = np.stack([rng.uniform(-320, 320, n), y0 + rng.uniform(0, 320, n), rng.uniform(55, 95, n)], 1)
        rot = np.stack([rng.uniform(-0.5, 0.5, n), rng.uniform(-0.5, 0.5, n), rng.uniform(0, 6.3, n)], 1)
        for kind in kinds:
            S.scatter(f"blooms {j} {kind}", S.carnation_src(kind), P[kinds.index(kind)::3], rot[kinds.index(kind)::3],
                      rng.uniform(5.0, 9.0, len(P[kinds.index(kind)::3])), group=f"blooms {j}")
        STATE["blooms"].append((tb, M["_grow"][f"blooms {j}"]))
    for k_ in ("carnation", "carnation_pink", "carnation_white"):   # they glow softly, like lanterns of blessing
        b = M[k_].node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value = b.inputs["Base Color"].default_value
        b.inputs["Emission Strength"].default_value = 0.6
    # the lit words (all built now, each placed ahead of the camera when its time comes)
    cam0 = (0, -1000, 120)
    words = []
    for c in TL.CARDS:
        text, col, glow = TL.EXPR[c["name"]]
        two = "\n" in text
        size = 19.0 if two else 27.0
        mid = (c["t_in"] + c["t_out"]) / 2
        pos = TL.forward_point(mid, 210.0, 0.0, 34.0)
        o = S.word(text, col, pos, size, cam0, strength=2.0, glow=glow)
        lab = S.label(c["name"], col, pos, size * 0.27, cam0, strength=2.0)
        o.hide_render = lab.hide_render = True
        words.append((c, o, lab, (1.45 if two else 1.0) * size, Vector(pos)))
    STATE["words"] = words
    small = []
    for (t0, text, col, side, up, cjk) in TL.SMALL:
        if cjk and not S.CJK:
            continue
        pos = TL.forward_point(t0 + TL.SMALL_DUR / 2, 300.0, side * 0.75, 30.0 + up * 0.5)
        o = S.word(text, col, pos, 10.0, cam0, font=S.CJK if cjk else S.SERIF_IT, strength=2.5, light=False)
        o.hide_render = True
        small.append((t0, o))
    STATE["small"] = small
    STATE["cam"] = S.camera((0, -1300, 150), (0, 600, 170), lens=30, focus=400.0, fstop=6.0)


def emission(m, k):
    m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = k


def face(o, cam_pos):
    d = Vector(cam_pos) - o.location
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()


def mixhex(a, b, u):
    ca, cb = S.hexrgb(a), S.hexrgb(b)
    return tuple(x * (1 - u) + y * u for x, y in zip(ca, cb))


# ------------------------------------------------------------------------------------------- each frame
def update(t):
    sc = bpy.context.scene
    s = TL.sunrise(t)
    music = t < TL.MUSIC
    loud = R.curve("swell", t) if music else 0.2
    kick = R.hit("kick", t, 0.35, 0.45) if music else 0.0
    down = R.down(t) if music else 0.0
    # ---- the light: sky, sun, exposure, the clouds' light
    el = lerp(-1.5, 4.0, ss(0.0, 0.62, s)) + 12.0 * ss(0.62, 1.0, s)
    try:
        STATE["sky"].sun_elevation = math.radians(el)
    except AttributeError:
        pass
    STATE["bg"].inputs["Strength"].default_value = lerp(0.85, 0.42, ss(0.3, 0.9, s)) * (1 + 0.06 * loud)
    STATE["warm"].inputs["Factor"].default_value = lerp(0.25, 0.45, ss(0.3, 0.8, s))
    sun = STATE["sun"]
    sun.data.energy = (4.0 + 1.5 * loud + 1.5 * kick) * ss(0.45, 0.66, s)
    az = math.radians(10)
    e = math.radians(max(el, 0.5))
    to_sun = Vector((math.cos(e) * math.sin(az), math.cos(e) * math.cos(az), math.sin(e)))
    sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    sc.view_settings.exposure = lerp(0.05, -0.65, ss(0.15, 0.9, s))
    day = ss(0.35, 0.85, s)
    fog = "#C9A6B8" if day < 0.01 else None
    fogc = mixhex("#C9A6B8", "#F4E2D6", day)
    for d_, b_, f_ in M.get("_cards", []):
        d_.outputs[0].default_value = day
        b_.outputs[0].default_value = lerp(0.75, 1.32, ss(0.1, 0.9, s)) * (1 + 0.05 * loud)
        f_.outputs[0].default_value = fogc
    if "floor" in M:
        bs = M["floor"].node_tree.nodes["Principled BSDF"]
        bs.inputs["Emission Color"].default_value = fogc
        bs.inputs["Emission Strength"].default_value = lerp(0.5, 0.85, s)
    # ---- the rays: they break through as the sun reaches the horizon and sweep slowly through the clouds,
    # brightening on the downbeats; a great fan at the climax
    rk = 0.25 * ss(T["pray1"], T["face1"], t) + 0.55 * ss(T["face1"] - 0.1, T["face1"] + 1.5, t)
    rk *= 1 - 0.35 * ss(0.85, 1.0, s)
    rk += 0.5 * window(t, T["climax"] - 0.05, T["gather"], 0.15, 3.0)
    rk *= (1 + 0.35 * down + 0.2 * loud) * (1 - ss(T["gather"], T["gather"] + 4, t))
    M["ray_k"].inputs[1].default_value = rk
    if "glow_k" in M:                                     # the golden glow round the sun
        M["glow_k"].inputs[1].default_value = (0.35 + 0.65 * ss(0.1, 0.62, s)) * (1 + 0.25 * loud + 0.3 * kick)
        M["glow_em"].inputs["Color"].default_value = mixhex("#FF9A5C", "#FFE6BC", day)
    M["ray_em"].inputs["Color"].default_value = mixhex("#FFC896", "#FFF0D8", day)
    hub = STATE["rays"]
    e_h = math.radians(max(el, 1.0))                       # the fan hangs where the sun is
    hub.location = (4200 * math.cos(e_h) * math.sin(az), 4200 * math.cos(e_h) * math.cos(az), 320 + 4200 * math.sin(e_h))
    hub.rotation_euler = (0.0, 0.22 * math.sin(2 * math.pi * t / 23.0) + 0.04 * t / 10.0,
                          math.radians(190) + 0.05 * math.sin(2 * math.pi * t / 31.0))
    # ---- camera
    p, l, lens, fs = TL.camera(t)
    cam = STATE["cam"]
    cam.location = p
    cam.rotation_euler = (Vector(l) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.dof.aperture_fstop = fs
    S.face_cards(p)
    # ---- blessings falling as glowing petals round the camera (each layer falls and wraps above it)
    amt = TL.petal_rain(t)
    for o, g, ph in STATE["rain"]:
        span = 180.0
        u = ((t * 0.035 + ph) % 1.0)
        o.location = (p[0], p[1] + 150.0, p[2] + 90.0 - span * u)
        o.rotation_euler = (0, 0, 0.05 * t + ph * 6)
        g.outputs[0].default_value = max(amt * ss(0.0, 0.12, u) * (1 - ss(0.85, 1.0, u)), 0.0001)
    for k_ in ("petal_glow", "petal_coral"):
        M[k_].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = \
            (2.2 + 1.2 * (1 - day)) * (1 + 0.3 * (R.env("choir", t) if music else 0))
    bk = ss(T["climax"] - 0.05, T["climax"] + 0.5, t)
    STATE["burst"].hide_render = bk <= 0.001
    if bk > 0.001:
        STATE["burst_grow"].outputs[0].default_value = bk * (1 - ss(T["gather"] + 2, T["gather"] + 5, t)) + 0.0001
        STATE["burst"].location = (0, 520, 60 + 22.0 * max(t - T["climax"], 0.0) ** 1.1)
        STATE["burst"].rotation_euler = (0, 0, 0.1 * (t - T["climax"]))
    # ---- carnations open in turn among the clouds
    for tb, grows in STATE["blooms"]:
        v = 0.0001 + ss(tb - 0.1, tb + 1.8, t) * (1 - ss(T["gather"], T["gather"] + 4, t))
        for g in grows:
            g.outputs[0].default_value = v
    # ---- the lit words: each rises in on a beat ahead of the camera, holds, then lifts away
    focus = (Vector(l) - Vector(p)).length
    beat = R.beat(t) if music else 0.0
    for c, o, lab, hgt, base in STATE["words"]:
        a = ss(c["t_in"] - 0.1, c["t_in"] + 0.9, t)
        b = ss(c["t_out"], c["t_out"] + 1.3, t)
        vis = a * (1 - b)
        o.hide_render = lab.hide_render = vis <= 0.005
        ln = bpy.data.objects.get(o.get("light", ""))
        if ln:
            ln.data.energy = 4000.0 * vis
            ln.hide_render = vis <= 0.005
        if vis <= 0.005:
            continue
        o.location = base + Vector((0, 0, 30.0 * b + 8.0 * (1 - a)))
        lab.location = o.location + Vector((0, 0, hgt * 0.55 + 8.0))
        face(o, p)
        face(lab, p)
        sc_ = 0.85 + 0.15 * a
        o.scale = lab.scale = (sc_, sc_, sc_)
        k_ = 0.8 if c["name"] == "Compliment" else 2.0
        emission(o.data.materials[0], k_ * vis * (1 + 0.15 * beat))
        emission(lab.data.materials[0], 2.0 * vis)
        focus = (o.location - Vector(p)).length
    cam.data.dof.focus_distance = focus
    for t0, o in STATE["small"]:
        u = (t - t0) / TL.SMALL_DUR
        vis = ss(0, 0.12, u) * (1 - ss(0.85, 1.0, u)) if 0 <= u <= 1 else 0
        o.hide_render = vis <= 0.005
        if vis > 0.005:
            face(o, p)
            o.scale = (0.8 + 0.2 * vis,) * 3
            emission(o.data.materials[0], 2.5 * vis)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", nargs=2, type=int, required=True)
    ap.add_argument("--out", default="work/s05_film/frames")
    ap.add_argument("--res", default="1920x1080")
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--fps", type=int, default=TL.FPS)
    a = ap.parse_args(argv)
    build()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = a.samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.volume_bounces = 0
    sc.cycles.volume_step_rate = 8.0
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.transparent_max_bounces = 256
    sc.cycles.seed = 5
    sc.render.use_persistent_data = True
    w, h = (int(v) for v in a.res.split("x"))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = "AgX"
    looks = [i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items]
    sc.view_settings.look = next((l for l in looks if "Medium High Contrast" in l), "None")
    sc.render.image_settings.file_format = "PNG"
    os.makedirs(a.out, exist_ok=True)
    f0, f1 = a.frames
    f1 = min(f1, TL.NFRAMES)
    for f in range(f0, f1):
        path = os.path.join(os.path.abspath(a.out), f"f{f:05d}.png")
        if os.path.exists(path):
            continue
        t0 = time.time()
        update(f / a.fps)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print(f"FRAME {f} {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
