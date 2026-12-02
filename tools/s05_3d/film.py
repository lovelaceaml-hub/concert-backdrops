"""Song 5 "The Fountain of Blessing": the 3D film frames, rendered in Blender (Cycles on CPU).

Builds the square once (tools/s05_3d/scene.py), then for each frame sets everything that changes with the music
(tools/s05_3d/timeline.py) and renders it:
  the sunrise (sky, sun and exposure follow the measured sunrise steps), the windows warming house by house as the
  morning reaches them, the lamps handing their light to the sun, the fountain's water glowing with each blessing
  and pulsing on the drums, rings of light running out across the wet cobbles on every downbeat, the carnations
  and blossom trees opening, petals drifting in the morning air, a burst of petals at the climax, the lit words
  of Mother's love above the fountain (each on a beat), kind words in other languages around the square, and the
  camera, always moving, with depth of field.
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
def ring_mesh(name, r0=3.9, r1=4.15, seg=128):
    V, F = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        V += [(r0 * math.cos(a), r0 * math.sin(a), 0.0), (r1 * math.cos(a), r1 * math.sin(a), 0.0)]
    for i in range(seg):
        j = (i + 1) % seg
        F.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    o = S.mesh_obj(name, V, F, None, smooth=False)
    m = S.mat(name, "#FFE2B0", rough=0.3, emit="#FFD08A", strength=0.0)
    o.data.materials.append(m)
    o.location = (0, 0, 0.03)
    return o, m


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S.materials()
    sun, sky = S.world_sky(sun_el=-3.0, sun_az=100, strength=0.35, warm=0.3, sun_energy=0.0)
    wt = bpy.context.scene.world.node_tree
    STATE["sun"], STATE["sky"] = sun, sky
    STATE["bg"] = next(n for n in wt.nodes if n.type == "BACKGROUND")
    STATE["warm"] = next(n for n in wt.nodes if n.bl_idname == "ShaderNodeMix")
    S.square(lit=[0.0] * 6, lamps_on=1.0, bloom=1.0)
    S.fountain(glow=0.0)
    mo = S.mist(density=0.016, color="#F2E6F2", height=11.0, aniso=0.6)
    mn = mo.data.materials[0].node_tree
    STATE["mist_range"] = next(n for n in mn.nodes if n.bl_idname == "ShaderNodeMapRange")
    STATE["mist_vol"] = next(n for n in mn.nodes if n.bl_idname == "ShaderNodeVolumePrincipled")
    # petals in the morning air (a slow swirl round the fountain) and the climax burst
    STATE["air"] = S.petals_air((0, 0, 5.0), (16, 14, 4.5), 700, seed=6)
    STATE["air_mod"] = STATE["air"].modifiers["scatter"].node_group.nodes["grow"]
    STATE["burst"] = S.petals_air((0, 0, 1.0), (9, 9, 1.0), 900, seed=8, glow=True)
    STATE["burst_mod"] = STATE["burst"].modifiers["scatter"].node_group.nodes["grow"]
    # rings of light on the cobbles, one per downbeat (three in flight at most)
    STATE["rings"] = [ring_mesh(f"ring {i}") for i in range(3)]
    # the lit words (all built now, shown in turn)
    cam0 = (0, -14, 1.6)
    words = []
    for i, c in enumerate(TL.CARDS):
        text, col, glow = TL.EXPR[c["name"]]
        two = "\n" in text
        size = 1.05 if two else 1.55
        o = S.word(text, col, (0.0, -0.6, 4.4), size, cam0, strength=2.0, glow=glow)
        lab = S.label(c["name"], col, (0.0, -0.6, 4.4), size * 0.27, cam0, strength=2.0)
        o.hide_render = lab.hide_render = True
        words.append((c, o, lab, (1.45 if two else 1.0) * size))
    STATE["words"] = words
    small = []
    for (t0, text, col, ang, hgt, cjk) in TL.SMALL:
        if cjk and not S.CJK:
            continue
        a_ = math.radians(ang)
        pos = (TL.SMALL_RADIUS * math.cos(a_), TL.SMALL_RADIUS * math.sin(a_), hgt)
        o = S.word(text, col, pos, 0.6, cam0, font=S.CJK if cjk else S.SERIF_IT, strength=2.5, light=False)
        o.hide_render = True
        small.append((t0, o))
    STATE["small"] = small
    STATE["cam"] = S.camera((0, -30, 2), (0, 2, 4), lens=28, focus=20.0, fstop=4.0)
    # lamps go out as the morning reaches them (on downbeats), all out in full morning
    outs = [T["face1"] + 1.5, T["face1"] + 3.0, T["face1"] + 4.5, T["c1"], T["meet1"], T["fill1"]]
    STATE["lamp_out"] = [TL.next_beat(x, True) for x in outs]


def emission(m, k):
    m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = k


def face(o, cam_pos):
    d = Vector(cam_pos) - o.location
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()


# ------------------------------------------------------------------------------------------- each frame
def update(t):
    sc = bpy.context.scene
    s = TL.sunrise(t)
    music = t < TL.MUSIC
    loud = R.curve("swell", t) if music else 0.2
    beat = R.beat(t) if music else 0.0
    kick = R.hit("kick", t, 0.35, 0.45) if music else 0.0
    # ---- the light: sky, sun, exposure
    el = lerp(-3.0, 4.5, ss(0.0, 0.62, s)) + 10.0 * ss(0.62, 1.0, s)
    sky = STATE["sky"]
    try:
        sky.sun_elevation = math.radians(el)
    except AttributeError:
        pass
    STATE["bg"].inputs["Strength"].default_value = lerp(0.55, 0.5, ss(0.2, 0.9, s)) * (1 + 0.06 * loud)
    STATE["warm"].inputs["Factor"].default_value = lerp(0.25, 0.5, ss(0.3, 0.8, s))
    sun = STATE["sun"]
    sun.data.energy = (9.0 + 2.5 * loud + 2.0 * kick) * ss(0.45, 0.66, s)
    az = math.radians(100)
    e = math.radians(max(el, 0.5))
    to_sun = Vector((math.cos(e) * math.sin(az), math.cos(e) * math.cos(az), math.sin(e)))
    sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    sc.view_settings.exposure = lerp(0.45, -0.35, ss(0.15, 0.9, s))
    # mist: thick and violet-blue before dawn, warm and thinner in the morning; it breathes with the strings
    dens = lerp(0.016, 0.0045, ss(0.3, 0.85, s)) * (1 + 0.25 * (R.env("low", t) if music else 0))
    if T["climax"] < t:
        dens *= 1 - 0.5 * ss(T["climax"], T["gather"], t)
    STATE["mist_range"].inputs["To Min"].default_value = dens * 1.6
    STATE["mist_range"].inputs["To Max"].default_value = dens * 0.2
    tint = S.hexrgb("#E2DAF2") if s < 0.3 else S.hexrgb("#FFE8D2")
    for c in TL.CARDS:                                    # the word's own light tints the mist a little
        if c["name"] == "Encouragement":
            w = window(t, c["t_in"], c["t_out"], 1.0, 1.5)
            if w > 0:
                tint = tuple(a * (1 - 0.35 * w) + b * 0.35 * w for a, b in zip(tint, S.hexrgb("#C9B4FF")))
    STATE["mist_vol"].inputs["Color"].default_value = tint
    # ---- windows warm as the morning reaches each house; lamps hand their light to the sun
    for name, gm in M.get("_glass", {}).items():
        t0 = TL.SWEEP.get(name)
        lit = 0.0 if t0 is None else ss(t0 - 0.3, t0 + 0.7, t)
        if name == "back2":
            lit = max(lit, ss(10.6, 11.4, t))            # someone is already up in the corner house
        emission(gm, 3.5 * lit * (1 - 0.55 * ss(0.7, 1.0, s)))
    for i, (name, pos, lm, L) in enumerate(M.get("_lamps", [])):
        out = STATE["lamp_out"][i % len(STATE["lamp_out"])]
        on = (1 - ss(out, out + 1.2, t)) * (1 - ss(0.8, 0.9, s))
        emission(lm, 12.0 * on)
        L.energy = 260.0 * on
    # ---- the fountain: its water glows from the first blessing, brighter with the choir, pulsing on the drums
    g = ss(T["v1"], T["v1"] + 2.0, t) * (0.55 + 0.35 * (R.env("choir", t) if music else 0.3)) + 0.5 * kick
    g += 0.6 * window(t, T["climax"] - 0.1, T["gather"], 0.2, 3.0)
    S.set_water_glow(g)
    # rings of light out across the wet cobbles on each downbeat (from the first word on)
    i = int(np.searchsorted(R.downs, t, side="right"))
    recent = [d for d in R.downs[max(0, i - 3):i] if d >= T["v1"] - 0.1 and t - d < 2.6 and d < T["gather"]]
    for k_, (o, m) in enumerate(STATE["rings"]):
        if k_ < len(recent):
            u = (t - recent[-1 - k_]) / 2.6
            o.hide_render = False
            sc_ = 1.0 + 3.2 * (1 - (1 - u) ** 2)
            o.scale = (sc_, sc_, 1)
            emission(m, 6.0 * (1 - u) ** 1.5 * (0.5 + 0.5 * ss(0.0, 0.5, 1 - s)) + 1.5 * (1 - u))
        else:
            o.hide_render = True
    # ---- carnations and blossoms open
    for grp, t0 in TL.GARDEN.items():
        for node in M.get("_grow", {}).get(grp, []):
            node.outputs[0].default_value = 0.3 + 0.7 * ss(t0 - 0.1, t0 + (6.0 if grp == "windows" else 1.6), t)
    for grp, t0 in TL.TREES.items():
        pianos = R.count("piano", t0, min(t, t0 + 12)) if music and t > t0 else 0
        v = 0.08 + min(0.92, 0.04 * pianos + 0.7 * ss(t0, t0 + 12, t))
        for node in M.get("_grow", {}).get(grp, []):
            node.outputs[0].default_value = v
    # ---- petals in the air: a slow swirl, more as the square wakes; the climax burst rises
    amt = 0.15 * ss(T["v1"], T["v1"] + 4, t) + 0.5 * ss(T["fill1"] - 3, T["fill1"] + 6, t) + 0.35 * ss(T["bloom"], T["climax"], t)
    STATE["air_mod"].outputs[0].default_value = max(amt, 0.0001)
    STATE["air"].rotation_euler = (0, 0, 0.05 * t)
    STATE["air"].location = (0, 0, 0.3 * math.sin(0.4 * t))
    bk = ss(T["climax"] - 0.05, T["climax"] + 0.5, t)
    STATE["burst"].hide_render = bk <= 0.001
    if bk > 0.001:
        STATE["burst_mod"].outputs[0].default_value = bk * (1 - ss(T["gather"] + 2, T["gather"] + 5, t)) + 0.0001
        STATE["burst"].location = (0, 0, 1.5 * (t - T["climax"]) ** 0.9 * 2.0)
        STATE["burst"].rotation_euler = (0, 0, 0.3 * (t - T["climax"]))
    # ---- camera
    p, l, lens, fs = TL.camera(t)
    cam = STATE["cam"]
    cam.location = p
    cam.rotation_euler = (Vector(l) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.dof.aperture_fstop = fs
    # ---- the lit words: each rises in on a beat above the fountain, holds, then lifts away
    focus = (Vector(l) - Vector(p)).length
    for c, o, lab, hgt in STATE["words"]:
        a = ss(c["t_in"] - 0.1, c["t_in"] + 0.9, t)
        b = ss(c["t_out"], c["t_out"] + 1.3, t)
        vis = a * (1 - b)
        o.hide_render = lab.hide_render = vis <= 0.005
        if vis <= 0.005:
            continue
        base = Vector((0.0, -0.6, 4.0 + 1.2 * b + 0.25 * (1 - a)))
        o.location = base
        lab.location = base + Vector((0, 0, hgt * 0.55 + 0.25))
        face(o, p)
        face(lab, p)
        sc_ = 0.85 + 0.15 * a
        o.scale = lab.scale = (sc_, sc_, sc_)
        k_ = 0.8 if c["name"] == "Compliment" else 2.0       # the navy keeps its colour
        emission(o.data.materials[0], k_ * vis * (1 + 0.15 * beat))
        emission(lab.data.materials[0], 2.0 * vis)
        ln = bpy.data.objects.get(o.get("light", ""))
        if ln:
            ln.data.energy = 140.0 * vis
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
