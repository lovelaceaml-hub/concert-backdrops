"""Render Song 7's 30-second bookend review as moving 1080p60 Cycles scenes."""
import argparse
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit
import s07_sample as sample
import s07_stills as stills

sys.path.insert(0, str(kit.ROOT / "engine"))
from p3d import brand

FPS = 60
CUTS = (0, 480, 727, 1244, 1680, 1800)
PALETTE = brand.NINE
GOLD, ROSE = "#F1C665", "#E25F70"


def emission_node(material):
    return next(node for node in material.node_tree.nodes if node.type == "EMISSION")


def sky_ramp(scene, colors):
    ramp = next(node for node in scene.world.node_tree.nodes if node.type == "VALTORGB").color_ramp
    for stop, color in zip(ramp.elements, colors):
        stop.color = kit.hex_rgb(color)
    detail = [node for node in scene.world.node_tree.nodes if node.type == "VALTORGB"]
    if len(detail) > 1:
        for stop in detail[1].color_ramp.elements:
            stop.color = (0, 0, 0, 1)
    return ramp


def card_world(scene, pastel):
    rng = random.Random(7078)
    stills.lake(scene, 1)
    ramp = sky_ramp(scene, ("#FFD3BD", "#FFF1E5", "#B6DCFB", "#8FC8F3", "#A6D6FC") if pastel else
                    ("#55335F", "#35294F", "#171B46", "#151938", "#101632"))
    for stop, altitude in zip(ramp.elements, (0, .055, .14, .30, 1)):
        stop.position = altitude
    stills.shore(rng, 34)
    for mat in bpy.data.materials:
        if not mat.name.startswith("Wooded bank"):
            continue
        shader = next(node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
        if pastel:
            shader.inputs["Base Color"].default_value = kit.hex_rgb("#D1B6DE")
            shader.inputs["Emission Color"].default_value = kit.hex_rgb("#BA9CCD")
            shader.inputs["Emission Strength"].default_value = .73
    water = bpy.data.materials["Dark violet lake"]
    shader = next(node for node in water.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = kit.hex_rgb("#CCADD8" if pastel else "#171939")
    for vertex in bpy.data.objects["Lake surface"].data.vertices:
        if vertex.co.y > 0:
            vertex.co.y = 950
    camera = kit.camera((0, -10, 2.4), (0, 30, 3.7), lens=37, fstop=None)
    lights, shooting, hearts = [], [], []
    for index, color in enumerate(PALETTE):
        mat = kit.emission("Expression light " + color, color, 2.0 if pastel else 4.0)
        if not pastel:
            for _ in range(11):
                kit.uv_sphere("Night sky star", rng.uniform(.012, .039),
                                     (rng.uniform(-43, 43), rng.uniform(41, 64), rng.uniform(3, 29)),
                                     mat, seg=8, rings=5)
            for _ in range(7):
                x, y = rng.uniform(-24, 24), rng.uniform(8, 30)
                radius = rng.uniform(.025, .065)
                obj = kit.uv_sphere("A reflected lake light", radius, (x, y, .14), mat, seg=8, rings=5)
                lights.append((obj, x, y))
            tail = stills.cord("Coloured shooting star", [(0, 0, 0), (1.4, 0, -.19)], .020, mat)
            tail.data.splines[0].points[1].radius = .05
            head = kit.uv_sphere("Meteor head", .055, (0, 0, 0), mat, seg=12, rings=6)
            shooting.append((tail, head, index))
        else:
            shape = brand.heart_shape(24)
            for j in range(2):
                x = (-1 if j else 1) * (9.4 + 1.1 * (index % 3))
                z = .55 + .66 * index
                scale = .25 + .027 * (index % 4)
                verts = [(scale * px, .017, scale * pz) for px, pz in shape[:-1]]
                obj = kit.mesh_obj("A floating pastel heart", verts, [tuple(range(len(verts)))], mat)
                obj.location = (x, 15 + index * .7, z)
                hearts.append((obj, z, index / 8))
    return camera, lights, shooting, hearts


def advance_card(state, t):
    camera, lights, shooting, hearts = state
    camera.location.x = .17 * math.sin(.45 * t)
    for i, (obj, x, y) in enumerate(lights):
        obj.location = (x + .033 * t, y, .14 + .027 * math.sin(t * 1.4 + i))
    for tail, head, index in shooting:
        age = t - (2.9 + .49 * index)
        tail.hide_render = head.hide_render = not 0 < age < 1.25
        x = -13 + index * 2.8 - age * 9.0
        head.location = tail.location = (x, 39 + index % 3, 9.1 + .88 * (index % 3) - age)
    for obj, z, phase in hearts:
        obj.location.z = z + .23 * t + .10 * math.sin(t * 1.5 + phase * math.tau)
        obj.rotation_euler.z = .17 * math.sin(t + phase * math.tau)


def colour_lanterns(cast, shot):
    # Share the nine shade materials across each flotilla. The solo lantern stays warm cream.
    pool = {}
    active = []
    for index, (_, parts) in enumerate(cast):
        if index == 0 and shot < 3:
            continue
        obj = next(p for p in parts if p.name.startswith("Hand-shaped mulberry paper"))
        key = index % len(PALETTE)
        if key not in pool:
            material = obj.material_slots[0].material.copy()
            shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            color = shader.inputs["Emission Color"]
            previous = color.links[0].from_socket
            mix = material.node_tree.nodes.new("ShaderNodeMixRGB")
            mix.inputs[0].default_value = .58
            mix.inputs[2].default_value = kit.hex_rgb(PALETTE[key])
            material.node_tree.links.new(previous, mix.inputs[1])
            material.node_tree.links.new(mix.outputs[0], color)
            strength = shader.inputs["Emission Strength"]
            prior = strength.links[0].from_socket
            drive = material.node_tree.nodes.new("ShaderNodeMath")
            drive.operation = "MULTIPLY"
            material.node_tree.links.new(prior, drive.inputs[0])
            material.node_tree.links.new(drive.outputs[0], strength)
            pool[key] = material
            active.append(drive.inputs[1])
        obj.material_slots[0].link = "OBJECT"
        obj.material_slots[0].material = pool[key]
    return active


def nearest_point(points, count):
    """Even arclength positions around the official contours."""
    lengths = [0.0]
    for a, b in zip(points, points[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    from bisect import bisect_right
    out = []
    for index in range(count):
        target = lengths[-1] * index / count
        step = bisect_right(lengths, target) - 1
        weight = (target - lengths[step]) / (lengths[step+1] - lengths[step])
        out.append(Vector(points[step]).lerp(Vector(points[step+1]), weight))
    return out


def emblem():
    unit = 1.13
    origin = Vector((0, 4.8, 2.1))
    contours, points, lights = [], [], []
    for gold, tip, lobes in [(True, (-.5, 0), (True, False)), (False, (.5, 0), (False, True))]:
        color = GOLD if gold else ROSE
        shape = brand.heart_outline(tip, n=72, lobes=lobes)
        strand = [(unit * x, -.05 if gold else .05, unit * z) for x, z in shape]
        mat = kit.emission("Emblem heart " + color, color, 1.0)
        obj = stills.cord("Heart traced by lantern light", strand, .024, mat)
        contours.append((obj, emission_node(mat)))
        material = kit.emission("A lantern becomes a pearl of light", color, 2.6)
        for target in nearest_point(strand, 30):
            points.append(target)
            lights.append(kit.uv_sphere("Lantern wick becoming light", .09, (0, 0, 0), material, seg=12, rings=6))
    # Globe and ring share the emblem's measured center and radius. Meridians follow its pole.
    center = Vector((unit * brand.GC[0], -.10, unit * brand.GC[1]))
    orb = kit.uv_sphere("Glass globe becoming emblem", unit * brand.RD, (0, 0, 0),
                        kit.principled("Blue globe", "#477BB0", rough=.29, metal=.23,
                                       emit="#4786C9", emit_strength=.46), seg=48, rings=24)
    white = kit.emission("Emblem pearl accents", "#FFF4DF", 2.15)
    def curve(name, coords, radius):
        ob = stills.cord(name, coords, radius, white)
        return ob
    ring = curve("Round emblem ring", [(center.x + unit * brand.RG * math.cos(t), center.y - .12,
                 center.z + unit * brand.RG * math.sin(t)) for t in (math.tau * i / 96 for i in range(97))], .021)
    for line in brand.grid_lines():
        coords = [(unit*x, center.y-unit*brand.RD*z, unit*y) for (x,y),z in zip(line["pts"], line["z"])]
        contours.append((curve("Globe grid in light", coords, .008), None))
    for part in ("branch_l", "branch_r"):
        contours.append((curve("Olive branch of light", [(unit*x, -.17, unit*y) for x,y in brand.stem_path(part)], .013), None))
        for poly in brand._branch_polys(part)[1:]:
            vertices = [(unit*x, -.17, unit*y) for x,y in poly]
            contours.append((kit.mesh_obj("Olive leaf of light", vertices, [tuple(range(len(vertices)))], white), None))
    contours.append((ring, None))
    return origin, points, lights, contours, orb, center


def lake_state(shot, args):
    scene, cast = sample.prepare_scene(shot, args)
    for node in scene.world.node_tree.nodes:
        if node.type == "BACKGROUND":
            node.inputs["Strength"].default_value = .63 if shot == 1 else .84
    words = sample.light_words()
    lamps = colour_lanterns(cast, shot)
    motifs = emblem() if shot == 3 else None
    starts = [[(obj.location.copy(), obj.scale.copy()) for obj in parts] for _, parts in cast]
    motes = sample.embers(max(2, shot))
    bubbles = sample.kind_bubbles() if shot == 2 else []
    plan = json.loads((kit.ROOT / "project-docs/concert-bible/songs/s07-plan.json").read_text())
    beats = [round((beat - sample.AUDIO_START) * FPS) / FPS for beat in plan["downbeats"]]
    wakes = sample.light_ripples(12, .006 if shot == 2 else .013) if shot > 1 else []
    return scene, cast, words, lamps, motifs, starts, motes, bubbles, beats, wakes


def glow_text(words, camera, shot, t):
    spans = ((8.0, 12.12), (12.12, 16.42), (16.42, 20.72))
    basis = camera.rotation_euler.to_matrix()
    for i, ((obj, emission), (begin, end)) in enumerate(zip(words, spans)):
        alpha = sample.ease((t-begin)/.045) * (1-sample.ease((t-end+.045)/.045))
        obj.hide_render = alpha < .04
        if obj.hide_render:
            continue
        if shot == 1:
            obj.location = camera.location + basis @ Vector((.46, .24, -3.6))
            obj.rotation_euler = camera.rotation_euler
        else:
            obj.location = (.65, -.67, .032)
            obj.rotation_euler = (.40 - .22 * sample.ease((t-12.12) / 8.6), 0, -.04)
            obj.scale.y = 1.36
        emission.inputs["Strength"].default_value = 3.1*alpha


def advance_lake(state, shot, t, p):
    scene, cast, words, lamps, motifs, starts, motes, bubbles, beats, ripples = state
    camera = scene.camera
    eye, aim, lens = sample.camera_path(shot, p)
    lift = sample.ease((t - 23.2) / 3.65)
    settled = sample.ease((t - 20.73) / 2.45)
    if shot == 3:
        eye = eye.lerp(Vector((0, -14, 4.55)), lift)
        # Give the forming mark an unobstructed silhouette in the upper third.
        aim = aim.lerp(Vector((0, 4.8, .68)), lift)
    camera.location = eye
    camera.rotation_euler = (aim - eye).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = lens + 3.5 * lift
    camera.data.dof.focus_distance = (aim - eye).length
    glow_text(words, camera, shot, t)
    sun = bpy.data.objects["Late sun"]
    build = sample.ease((t - 8.0) / 12.73)
    afterglow = sample.ease((t - 24.65) / 3.1)
    ages = [t - beat for beat in beats if beat <= t][-3:]
    swell = math.exp(-min(ages, default=5)/.55)
    sun.data.energy = .16 + .67 * build + .055 * build * swell - .21 * afterglow
    if ripples:
        sample.ripple_frame(ripples, ages + [-1] * (3 - len(ages)),
                            Vector((-.02, .48, 0) if shot == 2 else (0, 5.2, 0)),
                            .53 if shot == 2 else 1.35, .36 if shot == 2 else 1.9, 1.23)
    for index, (label, border, origin, shader) in enumerate(bubbles):
        age = t - 15.05 - .45 * index
        visible = sample.ease(age / .65) * (1 - sample.ease((age - 2.18) / .85))
        position = origin + Vector((-.42 if index == 1 else 0, 0, .075*age))
        basis = camera.rotation_euler.to_matrix()
        local = basis.transposed() @ (position - camera.location)
        edge = -local.z * camera.data.sensor_width * 9 / (32 * camera.data.lens)
        position -= basis @ Vector((0, max(0, local.y - .70*edge), 0))
        rotation = (camera.location-position).to_track_quat("Z", "Y").to_euler()
        for obj in (label, border):
            obj.location = position
            obj.rotation_euler = rotation
            obj.hide_render = visible < .012
        shader.inputs["Strength"].default_value = 1.55 * visible
    for lamp in lamps:
        lamp.default_value = .66 + .90 * build - .14 * afterglow
    if motifs:
        origin, targets, pearls, contours, orb, center = motifs
        basis = camera.rotation_euler.to_matrix()
        distance = 16.5
        final_origin = camera.location + basis @ Vector((0, 2.29, -distance))
        # The outline finishes at the pastel card logo's center. Perspective correction still moves its depth.
        deformation = .63 + .37 * (1 - lift)
        origin = origin.lerp(final_origin, lift)
        # Convert the logo's x, depth, height convention to the camera-facing coordinates.
        def at_point(value):
            return origin + basis @ Vector((value.x, value.z - 1.25, value.y)) * deformation
    for i, ((position, objects), baseline) in enumerate(zip(cast, starts)):
        delta = sample.motion(shot, i, position, settled if shot == 3 else p)
        pivot = position + delta
        if motifs and i < 60:
            target = at_point(targets[i])
            travel = sample.ease((t - 23.05 - .34 * (i % 6)/5) / 3.40)
            pivot = pivot.lerp(target, travel)
            pivot.z += .46 * math.sin(math.pi * travel)
            pearls[i].location = pivot
            pearls[i].scale = (sample.ease((travel-.45)/.5),) * 3
            pearls[i].hide_render = travel < .46
            shade_size = 1 - sample.ease((travel - .40) / .56)
        else:
            shade_size = 1 - .9 * lift if shot == 3 else 1.0
        for obj, (location, scale) in zip(objects, baseline):
            obj.location = pivot + (location - position) * shade_size
            obj.scale = scale * max(shade_size, .005)
            obj.hide_render = shade_size < .02
    if motifs:
        from mathutils import Euler
        turn = (basis @ Euler((-math.pi / 2, 0, 0)).to_matrix()).to_euler()
        reveal = sample.ease((t - 24.45) / 2.55)
        for obj, shader in contours:
            obj.location = at_point(Vector((0, 0, 0)))
            obj.rotation_euler = turn
            obj.scale = (max(.001, deformation * reveal),) * 3
            obj.hide_render = reveal < .01
            if shader:
                shader.inputs["Strength"].default_value = 1.4 + 1.7 * reveal
        orb.location = at_point(center)
        orb.scale = (max(.001, deformation * sample.ease((t-22.0)/2.7)),) * 3
        orb.hide_render = t < 22.02
        orb_shader = next(n for n in orb.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        warm = sample.ease((t - 25.15) / 2.2)
        blue = Vector(kit.hex_rgb("#4786C9"))
        coral = Vector(kit.hex_rgb("#EB8D56"))
        orb_shader.inputs["Emission Color"].default_value = blue.lerp(coral, warm)
    if shot == 2:
        wakes = [node for node in bpy.data.materials["Dark violet lake"].node_tree.nodes
                 if node.type == "VECT_MATH" and node.operation == "SUBTRACT"]
        for i, node in enumerate(wakes):
            position = cast[i][0]
            node.inputs[1].default_value = position + sample.motion(shot, i, position, p)
    for obj, base, phase, radius in motes:
        age = (phase + .096 * t) % 1
        obj.location = base + Vector((.19 * math.sin(t + phase), 0, age * .85))
        power = radius * math.sin(math.pi*age) ** 1.4 * (.48 + .76*build)
        obj.scale = (power,) * 3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--end", type=int, default=1800)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--samples", type=int, default=1)
    parser.add_argument("--review", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    args.output.mkdir(parents=True, exist_ok=True)
    selected = (0, 220, 340, 479, 540, 840, 1200, 1310, 1510, 1630, 1740) if args.review else range(args.start,args.end)
    for phase in range(len(CUTS)-1):
        frames = [i for i in selected if CUTS[phase] <= i < CUTS[phase+1]]
        if not frames:
            continue
        if phase in (0,4):
            scene = kit.reset()
            kit.render_setup(scene, args.width, args.width*9//16, args.samples, bounces=2)
            state = card_world(scene, phase == 4)
        else:
            state = lake_state(phase, args)
            scene = state[0]
        scene.render.fps = FPS
        scene.render.use_persistent_data = True
        scene.cycles.denoising_prefilter = "FAST"
        scene.cycles.denoising_quality = "BALANCED"
        scene.cycles.volume_bounces = 0
        scene.render.image_settings.color_depth = "8"
        for frame in frames:
            if phase in (0,4):
                advance_card(state, (frame-CUTS[phase])/FPS)
            else:
                p = (frame-CUTS[phase])/(CUTS[phase+1]-CUTS[phase]-1)
                advance_lake(state, phase, frame/FPS, p)
            scene.render.filepath = str((args.output / f"{frame:04d}.png").resolve())
            bpy.ops.render.render(write_still=True)
            print(f"Rendered {frame+1}/1800", flush=True)


if __name__ == "__main__":
    main()
