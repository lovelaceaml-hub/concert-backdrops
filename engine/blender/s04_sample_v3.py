"""Song 4 v3. Continuously animated Blender scene for the MacBook Metal render.

Use --metal for production and --check for eight independent reference frames.
The concert recording enters at 164.65 seconds, the same cut as v2.
"""
import argparse
import json
import math
from pathlib import Path
import random
import sys
import time

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit
import s04_sample_v2 as lake
import s04_stills as stills

ASSETS = Path(__file__).resolve().parent / "assets" / "s04-v3"
PALETTE = [word.get("glow", word["color"]) for word in stills.EXPRESSIONS] + ["#FFD388"]
CHECK_POINTS = (0, 5, 10, 15, 16, 20, 25, 29)


def tinted_water(name, body, edge):
    mat = kit.principled(name, body, rough=.20, metal=.27, transmission=.22,
                         emit=edge, emit_strength=.35, bump=.21, bump_scale=16)
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    shader = nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = .57
    shader.inputs["Coat Roughness"].default_value = .13
    shimmer = nodes.new("ShaderNodeTexNoise")
    shimmer.inputs["Scale"].default_value = 11
    shimmer.inputs["Detail"].default_value = 3
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .33
    ramp.color_ramp.elements[0].color = kit.hex_rgb(body)
    ramp.color_ramp.elements[1].position = .73
    ramp.color_ramp.elements[1].color = kit.hex_rgb(edge)
    link(shimmer.outputs["Fac"], ramp.inputs[0])
    link(ramp.outputs[0], shader.inputs["Base Color"])
    link(ramp.outputs[0], shader.inputs["Emission Color"])
    return mat


def heart_tube(i):
    """A broad, closed water crest whose centerline can morph without changing topology."""
    count, sides = 240, 12
    a = np.arange(count) * math.tau / count
    radius = 1.48 + .28 * i
    heart = np.array(list(lake.heart_points(radius, .08, -.09*i)))[:count, :2]
    cx, cy = (lake.A, lake.B)[i]
    impact = (1.8,8.9)[i]
    speed = (math.dist(lake.A,lake.B)-.36)/(2*lake.REVEAL-10.7)
    ring_radius = .18+(lake.REVEAL-impact)*speed
    circle = np.column_stack((cx + ring_radius*np.sin(a), cy + ring_radius*np.cos(a)))
    section = np.arange(sides) * math.tau / sides
    faces = [
        (j*sides+k, ((j+1)%count)*sides+k, ((j+1)%count)*sides+(k+1)%sides,
         j*sides+(k+1)%sides)
        for j in range(count) for k in range(sides)
    ]
    colors = (("#D33C69", "#FF8DAC"), ("#CD5616", "#FFB846"))[i]
    mat = tinted_water(("Rose", "Amber")[i] + " luminous water", *colors)
    obj = kit.mesh_obj(("Rose", "Amber")[i] + " heart swell",
                       [(0, 0, 0)] * (count*sides), faces, mat, smooth=True)
    return obj, heart, circle, a, section


def shape_heart(data, morph, swell, t, i):
    obj, heart, circle, a, section = data
    obj.hide_render = swell < .002
    if obj.hide_render:
        return
    path = circle*(1-morph) + heart*morph
    tangent = np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0)
    normal = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-5)
    # Let the wave narrow at the notch and tip so opposing banks meet cleanly.
    taper = 1 - morph*.73*np.exp(-(np.sin(a)/.24)**2)
    width = (.035 + .095*swell)*(1 + .20*np.sin(6*a-3*t+i))*taper
    points = np.empty((len(a), len(section), 3), dtype=np.float32)
    points[:, :, :2] = path[:, None, :] + normal[:, None, :] * width[:, None, None] * np.cos(section)[None,:,None]
    points[:, :, 2] = .040 + .026*swell + .018*swell*np.sin(9*a[:,None]-t*3) + (.018+.059*swell)*taper[:,None]*np.sin(section)
    obj.data.vertices.foreach_set("co", points.ravel())
    obj.data.update()
    obj.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .42 + 1.03*swell


def earth():
    material = kit.principled("Earth oceans and continents", "#2167B4", rough=.38, metal=.06)
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    shader = nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = .22
    mask = nodes.new("ShaderNodeTexImage")
    mask.image = bpy.data.images.load(str(ASSETS / "natural-earth-land.png"), check_existing=True)
    mask.image.colorspace_settings.name = "Non-Color"
    terrain = nodes.new("ShaderNodeTexNoise")
    terrain.inputs["Scale"].default_value = 16
    terrain.inputs["Detail"].default_value = 4
    colors = nodes.new("ShaderNodeValToRGB")
    colors.color_ramp.elements[0].color = kit.hex_rgb("#1C5849")
    colors.color_ramp.elements[1].color = kit.hex_rgb("#DDBE78")
    colors.color_ramp.elements.new(.54).color = kit.hex_rgb("#7B9F56")
    link(terrain.outputs["Fac"], colors.inputs[0])
    coasts = nodes.new("ShaderNodeMixRGB")
    coasts.inputs[1].default_value = kit.hex_rgb("#125DAD")
    link(mask.outputs["Color"], coasts.inputs[0])
    link(colors.outputs[0], coasts.inputs[2])
    clouds = nodes.new("ShaderNodeTexNoise")
    clouds.inputs["Scale"].default_value = 4.8
    clouds.inputs["Roughness"].default_value = .70
    clouds.inputs["Distortion"].default_value = 1.45
    density = nodes.new("ShaderNodeMapRange")
    density.inputs["From Min"].default_value = .56
    density.inputs["From Max"].default_value = .76
    density.inputs["To Max"].default_value = .80
    link(clouds.outputs["Fac"], density.inputs["Value"])
    cloud_mix = nodes.new("ShaderNodeMixRGB")
    cloud_mix.inputs[2].default_value = kit.hex_rgb("#D0F3FF")
    link(density.outputs[0], cloud_mix.inputs[0])
    link(coasts.outputs[0], cloud_mix.inputs[1])
    link(cloud_mix.outputs[0], shader.inputs["Base Color"])
    link(cloud_mix.outputs[0], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = .72

    bpy.ops.mesh.primitive_uv_sphere_add(segments=72, ring_count=44, radius=.405)
    globe = bpy.context.object
    globe.name = "Earth with geographic land and clouds"
    globe.data.materials.append(material)
    for polygon in globe.data.polygons:
        polygon.use_smooth = True

    rim = kit.emission("Blue atmospheric limb", "#7FD7FF", 2.0)
    nodes, link = rim.node_tree.nodes, rim.node_tree.links.new
    facing = nodes.new("ShaderNodeLayerWeight")
    power = nodes.new("ShaderNodeMath")
    power.operation = "POWER"
    power.inputs[1].default_value = 4.5
    link(facing.outputs["Facing"], power.inputs[0])
    mix = nodes.new("ShaderNodeMixShader")
    link(power.outputs[0], mix.inputs[0])
    link(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    link(nodes["Emission"].outputs[0], mix.inputs[2])
    link(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    air = kit.uv_sphere("Soft blue air around Earth", .418, (0,0,0), rim, seg=72, rings=44)
    return globe, air


def inscription(body, font, size, hues):
    material = tinted_water(body, *hues)
    text = kit.lit_text(body, (0, 0, 0), size, material, font=font, extrude=.008, bevel=0)
    nodes, link = material.node_tree.nodes, material.node_tree.links.new
    normal = nodes.new("ShaderNodeTexCoord")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    link(normal.outputs["Generated"], separate.inputs[0])
    threshold = nodes.new("ShaderNodeMath")
    threshold.operation = "SUBTRACT"
    link(separate.outputs["X"], threshold.inputs[1])
    feather = nodes.new("ShaderNodeMapRange")
    feather.inputs["From Max"].default_value = .12
    link(threshold.outputs[0], feather.inputs["Value"])
    reveal = nodes.new("ShaderNodeMixShader")
    shader = nodes["Principled BSDF"]
    link(feather.outputs[0], reveal.inputs[0])
    link(nodes.new("ShaderNodeBsdfTransparent").outputs[0], reveal.inputs[1])
    link(shader.outputs[0], reveal.inputs[2])
    link(reveal.outputs[0], nodes["Material Output"].inputs["Surface"])
    return text, shader.inputs["Emission Strength"], threshold.inputs[0]


def build(samples):
    base = lake.build(samples, decorations=False)
    scene, camera, *_ = base
    colored_rain = [obj for obj in scene.objects if obj.name.startswith("Falling rain")
                    and obj.data.materials[0].name.startswith("Glitter ")]
    for i, drop in enumerate(colored_rain):
        drop.data.materials[0] = bpy.data.materials[f"Glitter {i%10}"]
    scene.cycles.adaptive_threshold = .05
    scene.cycles.denoising_prefilter = "ACCURATE"
    ramp = next(n for n in scene.world.node_tree.nodes if n.type == "VALTORGB").color_ramp
    sky_colors = ((2.65,1.13,.42,1),(.67,.21,.30,1),(.20,.105,.305,1),(.051,.042,.141,1))
    for element, color in zip(ramp.elements, sky_colors):
        element.color = color
    kit.area((3.2, 2.8, 2.8), (0, .5, 0), "#FF859A", 95, 3.5, "Rose reflected light")
    kit.area((-3.7, 2.3, 2.5), (0, .5, 0), "#AA98FF", 117, 3.7, "Lavender reflected light")
    hearts = [heart_tube(i) for i in range(2)]
    planet = earth()
    apology = stills.WORDS["Apology"]
    words = [
        inscription(apology["label"], "jost-latin-600-normal.ttf", .255, ("#D87C27", "#FFF1B0")),
        inscription("\n".join(apology["lines"]), "cormorant-garamond-latin-600-italic.ttf", .184, ("#DF795D", "#FFEACA")),
        inscription("Understand their feelings.\nReach out first.", "cormorant-garamond-latin-600-normal.ttf",
                    .206, ("#AB7FE1", "#F0DEFF")),
    ]
    bubbles = []
    for i,(word,color) in enumerate((("Merci","#FFD1A2"),("Gracias","#E4ADFF"),("Danke","#B9F3D5"),("미안해요","#FFC3D7"))):
        trace = [(.55*math.cos(a), .202*math.sin(a), 0) for a in np.linspace(0,math.tau,94,endpoint=False)]
        trace[61:67] = [(-.31,-.165,0),(-.37,-.247,0),(-.16,-.197,0)]
        frame = lake.curve("Condensation around " + word, trace, color, .012, cyclic=True)
        label = kit.lit_text(word, (0,0,0), .163, kit.emission(word, color, 2.3),
                             font="jost-latin-600-normal.ttf", bevel=0, extrude=.006)
        if i == 3:
            label.data.font = bpy.data.fonts.load(str(ASSETS / "concert-korean-subset.otf"), check_existing=True)
        bubbles.append((frame,label))

    rng = random.Random(4403)
    glints = [kit.emission("Water glint " + str(i), hue, 9) for i,hue in enumerate(PALETTE)]
    ripples = [(x,y,rng.uniform(.15,.9)) for x,y in (lake.A,lake.B,(0,.65),(-2.3,1.3),(2.2,1.9),
                                                    (-1.3,3.6),(1.4,4.8),(.6,-1.2),(2.7,-.65))]
    sparkles = []
    for j,(x,y,r) in enumerate(ripples):
        for i in range(36):
            ob = kit.uv_sphere("Facet of reflected rain", rng.uniform(.006,.015), (0,0,0),
                               glints[(i+j*3)%10], seg=6, rings=4)
            sparkles.append((ob,x,y,r,rng.random(),rng.random(),j))
    confetti = []
    diamond = [(0,0,.018),(.015,0,0),(0,.011,0),(-.015,0,0),(0,-.011,0),(0,0,-.018)]
    faces = [(top, i, 1+i%4) for top in (0,5) for i in range(1,5)]
    for i in range(135):
        ob = kit.mesh_obj("Coral and gold spray facet", diamond, faces, glints[i%10])
        confetti.append((ob,rng.uniform(0,math.tau),rng.uniform(.45,2.5),rng.random(),rng.random()))
    return base, hearts, planet, words, bubbles, sparkles, confetti


def move(data, t, song):
    base, hearts, planet, words, bubbles, sparkles, confetti = data
    lake.move(base, t, song)
    camera = base[1]
    rise = lake.ease(9, lake.REVEAL+1, t)
    born = lake.ease(lake.REVEAL-1/lake.FPS, lake.REVEAL+.76, t)
    meld = lake.ease(lake.REVEAL+.04, lake.REVEAL+2.5, t)
    for i, heart in enumerate(hearts):
        shape_heart(heart, meld, born, t, i)
    orb = lake.ease(lake.CLIMAX-1/lake.FPS, lake.CLIMAX+1.45, t)
    for globe_part in planet:
        globe_part.hide_render = orb < .002
        globe_part.location = (0,.80,.34+.38*orb+.024*math.sin(t*1.2))
        globe_part.scale = (max(.001,orb),)*3
    planet[0].rotation_euler = (.15,-.26,2.42+(t-lake.CLIMAX)*.11)
    rotation = camera.rotation_euler.to_quaternion()

    for i, ((text, power, trace), (start,end)) in enumerate(zip(words, ((2.2,8.55),(9.0,16.08),(17.1,23.38)))):
        emergence = lake.ease(start,start+.74,t)
        amount = emergence*(1-lake.ease(end-.70,end,t))
        trace.default_value = 1.14*emergence
        text.hide_render = amount < .002
        power.default_value = amount*(2.35 + .22*math.sin(t*6))
        if i < 2:
            text.location = ((-.58,-.08)[i], (.23,1.10)[i]+.16*rise, .17+.17*amount)
            text.rotation_euler = (math.radians(68 if i == 0 else 61),0,0)
        else:
            depth = camera.data.dof.focus_distance - .30
            text.location = camera.location + rotation @ Vector((-.05,.143*depth-.17*(1-amount),-depth))
            text.rotation_euler = camera.rotation_euler
        text.scale = (.88+.12*amount,)*3

    for i,(border, label) in enumerate(bubbles):
        amount = lake.ease(23.22+i*.38,24.8+i*.57,t)
        where = Vector(((-2.24,2.16,-2.30,2.14)[i],(.49,.39,2.08,1.99)[i],
                        .045+amount*(.75+.08*i)+.024*math.sin(t*2+i)))
        for obj in (border,label):
            obj.hide_render = amount < .004
            obj.rotation_euler = camera.rotation_euler
            obj.scale = (max(.001,amount),)*3
        border.location = where
        label.location = where + rotation @ Vector((0,0,.012))

    for ob,x,y,r,phase,twinkle,j in sparkles:
        if j < 2:
            hit = (1.8,8.9)[j]
            grow = max(0,t-hit)
            speed = (math.dist(lake.A,lake.B)-.36)/(2*lake.REVEAL-10.7)
            radius = .18 + grow*speed
            appear = lake.ease(hit,hit+.6,t)
        elif j == 2:
            radius = .18 + max(0,t-lake.REVEAL)*.43
            appear = born
        else:
            radius = r*(.65+.35*math.sin(t*1.25+j))
            appear = .48+.35*born
        a = phase*math.tau+.14*t
        sparkle = (.18+.82*(.5+.5*math.sin(t*(4+3*twinkle)+phase*40))**4)*appear
        ob.location = (x+radius*math.cos(a),y+radius*math.sin(a),.026)
        ob.scale = (sparkle*1.5,sparkle*.75,sparkle)
        ob.hide_render = sparkle < .04 or radius > 4.6
    for ob, a, speed, phase, tilt in confetti:
        age = t-lake.REVEAL-phase*.27
        burst = lake.ease(0,.23,age)*(1-lake.ease(3.9,7.1,age))
        ob.hide_render = burst < .002
        if ob.hide_render:
            continue
        travel = speed*(1-math.exp(-age*.65))
        altitude = .07 + (1.1+phase*.9)*math.sin(min(age/6.9,1)*math.pi)**.85
        ob.location = (travel*math.cos(a),.65+travel*math.sin(a),altitude)
        ob.rotation_euler = (age*(2+tilt),a+age*tilt,age*1.3)
        ob.scale = (burst*(.85+phase),)*3


def enable_metal(scene):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == "METAL"
    if not any(device.use for device in prefs.devices):
        raise RuntimeError("No Cycles Metal device is available")
    scene.cycles.device = "GPU"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--metal", action="store_true")
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--stop", type=int, default=lake.FRAMES)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.samples < 1 or not 0 <= args.start < args.stop <= lake.FRAMES:
        parser.error("Supply a valid range within the 1,800 frames and at least one sample")
    args.out.mkdir(parents=True, exist_ok=True)
    data = build(args.samples)
    scene = data[0][0]
    if args.metal:
        enable_metal(scene)
    song = json.loads((kit.ROOT / "project-docs/concert-bible/songs/s04-plan.json").read_text())
    frames = ([t*lake.FPS for t in CHECK_POINTS if args.start <= t*lake.FPS < args.stop]
              if args.check else range(args.start,args.stop))
    if not frames:
        parser.error("The range does not contain any review checkpoints")
    began = time.monotonic()
    rendered = 0
    for index in frames:
        frame = (args.out / f"frame-{index:04}.png").resolve()
        if args.resume and frame.exists():
            continue
        scene.frame_set(index+1)
        move(data, index/lake.FPS, song)
        partial = frame.with_name(frame.stem + ".partial.png")
        scene.render.filepath = str(partial)
        bpy.ops.render.render(write_still=True)
        partial.replace(frame)
        rendered += 1
    print(f"Rendered {rendered} Cycles frames in {time.monotonic()-began:.1f} seconds")


if __name__ == "__main__":
    main()
