"""Render the Song 7 three-shot climax sample at 1920x1080 and 60 fps."""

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
import s07_stills


FPS = 60
AUDIO_START = 188.96
# Cuts at 198.94 and 209.70, the measured downbeats around the peak.
CUTS = (0, 599, 1244, 1800)
PALETTE = ("#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA",
           "#667AF6", "#9E6AF6", "#EE62A6", "#364E96", "#FFD999")


def ease(progress):
    progress = min(1, max(0, progress))
    return progress * progress * (3 - 2 * progress)


def motion(shot, index, position, progress):
    if shot == 1 and index == 0:
        return Vector((.28 * progress - .12, .10 * progress, 0))
    if shot == 2 and index < 2:
        if index == 0:
            return Vector((-.08 + .23 * progress, .15 * progress, 0))
        approach = 1 - ease(progress / .65)
        return Vector((.76 * approach + .09 * progress, 1.35 * approach + .1 * progress, 0))
    if shot == 3 and index < 60:
        outward = position - Vector((0, 5.2, 0))
        distance_from_tip = abs(index - 30) / 30
        arrived = ease((progress - .24 * distance_from_tip) / .57)
        angle = (.20 + .18 * math.sin(index * 1.4)) * (1 - arrived)
        rotated = Vector((outward.x * math.cos(angle) - outward.y * math.sin(angle),
                          outward.x * math.sin(angle) + outward.y * math.cos(angle), 0))
        return rotated * (1 + .32 * (1 - arrived)) - outward
    if shot == 3 and index < 88:
        side = math.copysign(1, position.x)
        return Vector((side * .43 * (1 - progress), -.58 * (1 - progress), 0))
    return Vector((.09 * progress, .055 * progress, 0))


def camera_path(shot, p):
    """A water-level arc, a rising sweep alongside the pair, then a crane over the lake."""
    q = ease(p)
    if shot == 1:
        yaw = -.35 + .56 * p
        location = (2.45 * math.sin(yaw) - .32, -2.45 * math.cos(yaw), .52 + .16 * q)
        aim = (-.06 + .12 * p, .25, .34)
        return Vector(location), Vector(aim), 46
    if shot == 2:
        location = (1.15 - 1.48 * q, -4.65 + .47 * q, 1.13 + 1.52 * q)
        aim = (.07, .66 + .30 * (1 - q), .29 - .19 * q)
        return Vector(location), Vector(aim), 39
    location = (2.9 - 3.45 * q, -14.3 - 2.40 * q, 6.75 + 2.15 * q)
    aim = (.2 * (1 - q), 5.0, .34 + .56 * q)
    return Vector(location), Vector(aim), 34.5 + 1.2 * q


def light_ripples(count, radius):
    """Broken glints skim the lake as a ripple travels out from a kind word."""
    curves = []
    for index in range(count):
        material = kit.emission("Ripple glint", "#FFCF91", 1)
        points = [(0, 0, .02)] * 22
        obj = s07_stills.cord("Light along a water ripple", points, radius, material)
        emission = next(node for node in material.node_tree.nodes if node.type == "EMISSION")
        curves.append((obj, emission))
    return curves


def ripple_frame(curves, ages, origin, speed, width, energy):
    for index, (obj, emission) in enumerate(curves):
        age = ages[index // 4]
        obj.hide_render = not (0 < age < 4.2)
        if obj.hide_render:
            continue
        radius = speed * age + width
        fade = ease(age / .35) * (1 - ease((age - 1.35) / 2.85))
        emission.inputs["Strength"].default_value = energy * fade * (.72 + .13 * (index % 4))
        start = index * 1.64 + .17 * age
        for i, point in enumerate(obj.data.splines[0].points):
            angle = start + i * (.84 / 21)
            distance = radius * (1 + .014 * math.sin(angle * 7 + age))
            point.co = (origin.x + distance * math.cos(angle),
                        origin.y + distance * math.sin(angle), .018, 1)
            point.radius = .12 + .88 * math.sin(math.pi * i / 21) ** .65


def embers(shot):
    rng = random.Random(183 + shot)
    materials = [kit.emission("Celebration light", color, 2.6) for color in PALETTE]
    sources = []
    for index, material in enumerate(materials):
        if index % 3 == 0:
            source = kit.mesh_obj("Confetti flake", [(-.8, 0, 0), (.8, 0, 0), (.15, .90, .12), (0, .25, .18)],
                                  [(0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0)], material)
        else:
            source = kit.uv_sphere("Lantern mote", 1, (0, 0, 0), material, seg=8, rings=5)
        bpy.context.scene.collection.objects.unlink(source)
        sources.append(source)
    motes = []
    for index in range({1: 34, 2: 128, 3: 220}[shot]):
        obj = kit.link(sources[(index if shot > 1 else 9) % len(sources)].copy())
        x = rng.uniform(-2, 2) if shot < 3 else rng.uniform(-7, 7)
        y = rng.uniform(-.9, 2.5) if shot < 3 else rng.uniform(-4, 13)
        pos = Vector((x, y, rng.uniform(.13, 1.08)))
        size = rng.uniform(.003, .012) * (1.6 if shot == 3 else 1)
        motes.append((obj, pos, rng.random(), size))
    return motes


def light_words():
    """Fade each thought as cream light is drawn across the lake."""
    words = []
    for body, size, font in [
        ("Concession", .215, "jost-latin-600-normal.ttf"),
        ("Please, after you.", .25, "cormorant-garamond-latin-600-italic.ttf"),
        ("Make room for others", .23, "jost-latin-500-normal.ttf"),
    ]:
        material = kit.emission("Cream lettering", "#FFF0D4", 3.1)
        obj = kit.lit_text(body, (0, 0, 0), size, material, font=font, spacing=1.13,
                           extrude=.005, bevel=.002)
        shader = next(n for n in material.node_tree.nodes if n.type == "EMISSION")
        words.append((obj, shader))
    return words


def show_words(scene, words, elapsed, shot):
    # Timings in sample seconds, derived from the concert downbeats.
    camera = scene.camera
    for (obj, shader), (start, stop) in zip(words, [(3.84, 9.81), (9.98, 15.97), (16.12, 20.74)]):
        glow = ease((elapsed - start) / .24) * (1 - ease((elapsed - stop + .23) / .23))
        obj.hide_render = glow <= .065
        if obj.hide_render:
            continue
        if shot == 1:
            obj.location = camera.location + camera.rotation_euler.to_matrix() @ Vector((.47, .23, -3.4))
            obj.rotation_euler = camera.rotation_euler
        else:
            obj.location = (.65, -.67, .032)
            obj.rotation_euler = (.40 - .22 * ease((elapsed - 10) / 10), 0, -.04)
            obj.scale.y = 1.36
        shader.inputs["Strength"].default_value = 3.1 * glow


def kind_bubbles():
    bubbles = []
    for title, color, origin in [
        ("Après vous", "#FFD19B", (-2.0, 2.3, .42)),
        ("Después de ti", "#FFA6CB", (1.88, 2.7, .30)),
        ("Nach Ihnen", "#B1DDFB", (3.1, 4.4, .46)),
    ]:
        material = kit.emission("Kind word in a lantern's light", color, 2)
        label = kit.lit_text(title, (0, 0, 0), .13, material,
                             font="cormorant-garamond-latin-600-italic.ttf", bevel=.001)
        points = [(.50 * math.cos(i * math.tau / 48), .135 * math.sin(i * math.tau / 48), 0)
                  for i in range(49)]
        # Continue the lower edge into a short tail pointing toward the water.
        points[33] = (-.20, -.235, 0)
        border = s07_stills.cord("Speech bubble of light", points, .005, material)
        shader = next(n for n in material.node_tree.nodes if n.type == "EMISSION")
        bubbles.append((label, border, Vector(origin), shader))
    return bubbles


def globe_emblem():
    """A small glass globe and a rose-gold heart drawn in three-dimensional light."""
    center = Vector((0, 4.95, 1.30))
    sea = kit.principled("Opaline blue globe", "#477BB0", rough=.25, metal=.25,
                         emit="#5381A5", emit_strength=.34, noise=.42, noise_scale=5)
    orb = kit.uv_sphere("Globe of blue light", .96, center, sea, seg=48, rings=24)
    grid = kit.emission("Pearl meridians", "#ACDCFF", 1.17)
    objects = []
    for longitude in range(0, 180, 30):
        a = math.radians(longitude)
        points = [(.966 * math.sin(t) * math.cos(a), .966 * math.sin(t) * math.sin(a), .966 * math.cos(t))
                  for t in (i * math.tau / 64 for i in range(65))]
        objects.append(s07_stills.cord("Meridian of light", points, .006, grid))
    for latitude in (-50, -25, 0, 25, 50):
        a = math.radians(latitude)
        points = [(.966 * math.cos(a) * math.cos(t), .966 * math.cos(a) * math.sin(t), .966 * math.sin(a))
                  for t in (i * math.tau / 64 for i in range(65))]
        objects.append(s07_stills.cord("Parallel of light", points, .006, grid))
    rose = kit.emission("Rose light around the globe", "#FFC09A", 2.2)
    points = []
    for i in range(161):
        t = i * math.tau / 160
        x = 2.12 * math.sin(t) ** 3
        z = .092 * (13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t))
        points.append((x, .16 * math.sin(t * 2), z + .21))
    heart = s07_stills.cord("A heart holding the globe", points, .011, rose)
    return orb, objects, heart, center


def prepare_scene(shot, args):
    scene = kit.reset()
    kit.render_setup(scene, args.width, args.width * 9 // 16, args.samples, bounces=3)
    scene.render.fps = FPS
    scene.cycles.diffuse_bounces = 1
    scene.cycles.volume_bounces = 0
    scene.cycles.blur_glossy = .3
    scene.render.use_persistent_data = True
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.color_mode = "RGB"
    cast = []
    s07_stills.build(scene, shot, cast)
    if shot == 3:
        bpy.data.objects["Concession in mist"].hide_render = True
        for vertex in bpy.data.objects["Lake surface"].data.vertices:
            if vertex.co.y > 0:
                vertex.co.x *= 3
                vertex.co.y = 1250
        disk = kit.emission("Sun low through the haze", "#FFD2A1", 3.6)
        kit.uv_sphere("Last light above the ridgeline", .56, (-12.8, 44, 2.8), disk, seg=32, rings=16)
    if shot == 2:
        bpy.data.objects["Greeting on the lake"].hide_render = True
    # Colour the real world and its reflections together.
    sky = next(n for n in scene.world.node_tree.nodes if n.type == "VALTORGB")
    for element, color in zip(sky.color_ramp.elements[1:],
                              ("#FFC18B", "#D491AC", "#8063A6", "#3C5684")):
        element.color = kit.hex_rgb(color)
    return scene, cast


def render_shot(shot, frames, args, downbeats):
    scene, cast = prepare_scene(shot, args)
    words = light_words()
    bubbles = kind_bubbles() if shot == 2 else []
    globe = globe_emblem() if shot == 3 else None
    camera = scene.camera
    starts = [[obj.location.copy() for obj in objects] for _, objects in cast]
    water = bpy.data.materials["Dark violet lake"]
    wakes = [n for n in water.node_tree.nodes if n.type == "VECT_MATH" and n.operation == "SUBTRACT"]
    sun = bpy.data.objects["Late sun"]
    sun_energy = sun.data.energy
    motes = embers(shot)
    ripples = light_ripples(12, .005 if shot == 2 else .012) if shot > 1 else []
    if shot == 2:
        shade = next(obj for obj in cast[0][1] if obj.name.startswith("Hand-shaped mulberry paper"))
        warmth = shade.material_slots[0].material.node_tree.nodes["Lantern warmth"].inputs[1]
    for frame in frames:
        elapsed = frame / FPS
        t = (frame - CUTS[shot - 1]) / FPS
        progress = (frame - CUTS[shot - 1]) / (CUTS[shot] - CUTS[shot - 1] - 1)
        for index, ((position, objects), locations) in enumerate(zip(cast, starts)):
            delta = motion(shot, index, position, progress)
            bob = .006 * math.sin(2.1 * t + index * .81)
            for obj, start in zip(objects, locations):
                obj.location = start + delta + Vector((0, 0, bob))
            if index < len(wakes):
                wakes[index].inputs[1].default_value = position + delta
        camera.location, target, camera.data.lens = camera_path(shot, progress)
        sightline = target - camera.location
        camera.rotation_euler = sightline.to_track_quat("-Z", "Y").to_euler()
        camera.data.dof.focus_distance = sightline.length
        show_words(scene, words, elapsed, shot)
        beats = [frame / FPS - beat for beat in downbeats if beat <= elapsed][-3:]
        pulse = math.sin(math.pi * min(1, min(beats, default=2) / 1.7)) ** 2
        sun.data.energy = sun_energy * (1 + .37 * ease((elapsed - 8) / 15) + .15 * pulse)
        for obj, base, phase, radius in motes:
            lift = (.12 if shot > 1 else .047) * t + phase
            born = math.sin(math.pi * (lift % 1)) ** 1.5
            obj.location = base + Vector((.31 * math.sin(lift * 2.2), .14 * math.cos(lift * 2), .95 * (lift % 1)))
            obj.rotation_euler = (lift * .87, phase * math.tau, lift * 1.25)
            size = radius * born * (1 + .48 * pulse)
            obj.scale = (size, size, size)
        if ripples:
            ages = beats + [-1] * (3 - len(beats))
            origin = Vector((-.08, .4, 0)) if shot == 2 else Vector((0, 5.2, 0))
            ripple_frame(ripples, ages, origin, .53 if shot == 2 else 1.4,
                         .35 if shot == 2 else 2.4, 1.55 if shot == 2 else 1.27)
        if shot == 2:
            warmth.default_value = .63 + .37 * ease((t - 2.0) / 3.6)
            for index, (label, border, origin, shader) in enumerate(bubbles):
                stage = t - 5.3 - .58 * index
                fade = ease(stage / .66) * (1 - ease((stage - 2.4) / 1.0))
                position = origin + Vector((.17 * stage, .07 * stage, .085 * stage))
                # Leave air above the whole outline while the camera tilts toward the water.
                basis = camera.rotation_euler.to_matrix()
                local = basis.transposed() @ (position - camera.location)
                visible_half_height = -local.z * camera.data.sensor_width * 9 / (32 * camera.data.lens)
                margin = (.79 if index == 2 else .71) * visible_half_height
                position -= basis @ Vector((0, max(0, local.y - margin), 0))
                rotation = (camera.location - position).to_track_quat("Z", "Y").to_euler()
                for obj in (label, border):
                    obj.hide_render = fade <= .001
                    obj.location = position
                    obj.rotation_euler = rotation
                shader.inputs["Strength"].default_value = fade * 1.72
        if globe:
            orb, grid, heart, center = globe
            arrival = ease((t - 3.15) / 3.0)
            orbit = (.13 * t)
            orb.hide_render = arrival <= .001
            orb.scale = (arrival,) * 3
            orb.location.z = center.z * arrival + .14
            orb.rotation_euler.z = orbit
            for obj in grid:
                obj.hide_render = arrival <= .001
                obj.location = orb.location
                obj.scale = (arrival,) * 3
                obj.rotation_euler.z = orbit
            heart.hide_render = arrival <= .001
            heart.location = orb.location
            heart.rotation_euler.z = -.10 - .09 * progress
            heart.scale = (arrival,) * 3
        scene.render.filepath = str((args.output / f"{frame:04}.png").resolve())
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {frame + 1}/1800", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--end", type=int, default=1800)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--review", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not 0 <= args.start < args.end <= 1800:
        parser.error("Expected 0 <= start < end <= 1800")
    args.output.mkdir(parents=True, exist_ok=True)
    cue_path = kit.ROOT / "project-docs/concert-bible/songs/s07-plan.json"
    cue_plan = json.loads(cue_path.read_text())
    downbeats = [round((beat - AUDIO_START) * FPS) / FPS for beat in cue_plan["downbeats"]]
    selected = [t * FPS for t in (0, 5, 10, 15, 20, 25, 29)] if args.review else range(args.start, args.end)
    for shot in (1, 2, 3):
        frames = [frame for frame in selected if CUTS[shot - 1] <= frame < CUTS[shot]]
        if frames:
            render_shot(shot, frames, args, downbeats)


if __name__ == "__main__":
    main()
