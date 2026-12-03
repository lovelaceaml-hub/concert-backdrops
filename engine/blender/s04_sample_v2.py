"""Song 4 sample v2. Render independent frame ranges with Blender Cycles.

Run from the repo with Blender in background mode, then pass --start, --stop
(exclusive), and --out after the double dash. The soundtrack starts at 164.65 s.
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
import s04_stills as lake
import kit

FPS = 60
FRAMES = 1800
SONG_START = 164.65
REVEAL = round((179.98 - SONG_START) * FPS) / FPS
CLIMAX = round((187.66 - SONG_START) * FPS) / FPS
A, B = (-0.85, -0.15), (0.85, 0.25)
GOLD = "#FFD8A2"


def ease(a, b, t):
    f = min(1., max(0., (t - a) / (b - a)))
    return f * f * (3 - 2 * f)


def curve(name, points, color, width, cyclic=False):
    points = list(points)
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 2
    data.bevel_depth = width
    data.bevel_resolution = 2
    spline = data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, xyz in zip(spline.points, points):
        point.co = (*xyz, 1)
    spline.use_cyclic_u = cyclic
    obj = kit.link(bpy.data.objects.new(name, data))
    data.materials.append(kit.emission(name, color, 3.2))
    return obj


def heart_points(scale, elevation, offset=0.0):
    for a in np.linspace(0, math.tau, 241):
        x = math.sin(a) ** 3
        y = (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16
        yield (x * scale, y * scale + 0.65 + offset, elevation + 0.008 * math.sin(12 * a))


def candle():
    center = (-1.64, 0.13, 0)
    brass = kit.principled("Water-beaded hammered bronze", "#A06242", metal=0.73, rough=0.28,
                          noise=0.37, bump=0.32, bump_scale=67)
    wax = kit.principled("Ivory wax", "#EFCE9B", rough=0.42, sss=0.23)
    kit.lathe("Floating bronze cup", [(0, -.025), (.105, -.024), (.154, .014), (.171, .042),
                                     (.166, .052), (.157, .046), (.123, .011), (0, .006)], center, brass)
    kit.lathe("Melted wax well", [(0,.014), (.067,.014), (.071,.117), (.062,.128),
                                 (.050,.121), (.041,.105), (0,.105)], center, wax)
    flame = kit.lathe("Pale flame", [(0,.115), (.015,.134), (.017,.158), (.010,.181),
                                    (.003,.208), (0,.221)], center, kit.emission("Flame", "#FFD18E", 12))
    return flame, kit.point((-1.64, .13, .204), "#FFC984", 9, .08, "Candle light")


def build(samples, *, decorations=True):
    rng = random.Random(4402)
    scene = kit.reset()
    kit.render_setup(scene, samples=samples, bounces=4)
    scene.render.fps = FPS
    scene.render.use_persistent_data = True
    scene.cycles.adaptive_threshold = 0.12
    scene.cycles.adaptive_min_samples = 1
    scene.cycles.denoising_prefilter = "FAST"
    scene.cycles.volume_step_rate = 8
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 12
    lake.sky(scene, 3)
    lake.terrain(1)
    lake.shoreline(rng)
    camera = kit.camera((0, -4.4, 1.1), (0, .7, .3), lens=36, fstop=3.2, focus=4.8)
    dawn = kit.area((1.5, 6.4, 3.2), (0, .3, 0), "#FFD1AA", 190, 5.4, "Dawn reflected across the lake")
    dawn.data.shape = "DISK"
    kit.area((-4, -.5, 4), (0, 1, 0), "#A9B9FF", 155, 5.2, "Rain sky")
    mist = kit.mist_volume("Dawn mist", (22, 13, .70), (0, 12.5, .35), density=.054,
                           color=kit.hex_rgb("#D6BDD1"))
    # Water is displaced in world space at every frame. Keep topology fixed for Cycles.
    xs = np.linspace(-6, 6, 365, dtype=np.float32)
    ys = np.linspace(-6, 11, 455, dtype=np.float32)
    x, y = np.meshgrid(xs, ys)
    z = np.zeros_like(x)
    coords = np.stack((x, y, z), axis=-1)
    grid = np.arange(x.size).reshape(x.shape)
    faces = np.stack((grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]), axis=-1)
    water_mat = kit.principled("Dawn lake", "#222338", rough=.094, bump=.065, bump_scale=17)
    water_mat.node_tree.nodes.get("Principled BSDF").inputs["IOR"].default_value = 1.333
    surface = kit.mesh_obj("Evolving water", coords.reshape(-1, 3).tolist(),
                           faces.reshape(-1, 4).tolist(), water_mat, smooth=True)
    kit.mesh_obj("Water to the far shore", [(-75,11,0),(75,11,0),(75,60,0),(-75,60,0)],
                 [(0,1,2,3)], water_mat)
    pools = [np.hypot(x-cx, y-cy) for cx, cy in (A, B, (0,.65))]
    heart_distance = np.full_like(x, np.inf)
    for hx, hy, _ in heart_points(1.52, .052):
        heart_distance = np.minimum(heart_distance, (x-hx)**2+(y-hy)**2)
    heart_distance = np.sqrt(heart_distance)
    rain_pools = [(np.hypot(x-rng.uniform(-3.8,3.8), y-rng.uniform(-2,7)), rng.random(), rng.uniform(.12,.27))
                  for _ in range(32)]
    edge = np.clip((6-abs(x))*2, 0, 1) * np.clip((11-y)*2, 0, 1)
    water = kit.principled("Rain and splash", "#D4E6FF", rough=.077, transmission=.85)
    crowns = []
    for cx, cy in (A, B):
        before = set(bpy.context.scene.objects)
        lake.splash((cx, cy), .145, .145, water, rng)
        crowns.append([(ob, ob.location.copy(), ob.scale.copy()) for ob in scene.objects if ob not in before])
    flame, candle_light = candle()
    colors = [word["color"] for word in lake.EXPRESSIONS] + [GOLD]
    rains = [kit.emission("Glitter " + str(i), c, 4.2) for i, c in enumerate(colors)]
    glitter = []
    for i in range(270):
        p = (rng.uniform(-5.2,5.2), rng.uniform(-3,10), rng.uniform(0,3.6))
        ob = kit.uv_sphere("Falling rain", rng.uniform(.004,.018), p,
                           rains[i % len(rains)] if i%5==0 else water, seg=8, rings=5)
        glitter.append((ob, p, rng.random(), rng.uniform(.69,1.62)))
    hearts, planet, words, bubbles = [], [], [], []
    if decorations:
        hearts = [curve("Coral heart crest", heart_points(1.52,.052), "#FF9C9D", .009),
                  curve("Gold heart crest", heart_points(1.72,.042,-.035), "#FFD49D", .011)]
        for latitude in (-.7,-.35,0,.35,.7):
            r = math.cos(latitude) * .24
            z = .43 + .24 * math.sin(latitude)
            planet.append(curve("Latitude of the globe in water light",
                                [(r*math.cos(a), .69+r*math.sin(a), z) for a in np.linspace(0,math.tau,65)],
                                "#B4DFFF", .0046))
        for longitude in np.linspace(0, math.pi, 5, endpoint=False):
            planet.append(curve("Meridian of the globe in water light",
                                [(.24*math.cos(a)*math.cos(longitude), .69+.24*math.cos(a)*math.sin(longitude),
                                  .43+.24*math.sin(a)) for a in np.linspace(0,math.tau,65)], "#FCE0B7", .005))
        apology = lake.WORDS["Apology"]
        for label, font, size in (
            (apology["label"], "jost-latin-600-normal.ttf", .24),
            ("\n".join(apology["lines"]), "cormorant-garamond-latin-600-italic.ttf", .158),
            ("Understand their feelings.\nReach out first.", "cormorant-garamond-latin-600-normal.ttf", .164),
        ):
            mat = kit.emission(label, "#FFE9CC", 3.4)
            ob = kit.lit_text(label, (0,0,0), size, mat, font=font, extrude=.004, bevel=0, spacing=1.02)
            nodes = mat.node_tree.nodes
            link = mat.node_tree.links.new
            flicker = nodes.new("ShaderNodeTexNoise")
            flicker.inputs["Scale"].default_value = 9
            flicker.inputs["Detail"].default_value = 2
            crest = nodes.new("ShaderNodeMapRange")
            crest.inputs["From Min"].default_value = .24
            crest.inputs["From Max"].default_value = .65
            crest.inputs["To Min"].default_value = .36
            crest.inputs["To Max"].default_value = 1.0
            link(flicker.outputs["Fac"], crest.inputs["Value"])
            strength = nodes.new("ShaderNodeMath")
            strength.operation = "MULTIPLY"
            link(crest.outputs["Result"], strength.inputs[0])
            link(strength.outputs[0], nodes.get("Emission").inputs["Strength"])
            words.append((ob, strength.inputs[1]))
        for i, (label, color) in enumerate((("Merci", "#FFC396"), ("Gracias", "#E5AEFF"), ("Danke", "#A4EADE"))):
            trace = [(0.31*math.cos(a), .125*math.sin(a), 0) for a in np.linspace(0,math.tau,70)]
            trace[49:53] = [(-.08,-.115,0),(-.139,-.174,0),(.02,-.125,0)]
            border = curve("A kind word traveling through the rain", trace, color, .006, cyclic=True)
            label_ob = kit.lit_text(label, (0,0,0), .109,
                                   kit.emission(label,color,3.3), font="jost-latin-500-normal.ttf",
                                   extrude=.001, bevel=0)
            bubbles.append((border, label_ob, i))
    return (scene, camera, dawn, mist, surface, x, y, coords, pools, heart_distance, rain_pools, edge, crowns,
            flame, candle_light, glitter, hearts, planet, words, bubbles)


def move(data, t, song):
    (scene, camera, dawn, mist, surface, x, y, coords, pools, heart_distance, rain_pools, edge, crowns,
     flame, candle_light, glitter, hearts, planet, words, bubbles) = data
    reveal = ease(REVEAL-3, REVEAL+1, t)
    lift = ease(9., REVEAL+.7, t)
    aftermath = ease(19, 30, t)
    drift = ease(0, 24, t)
    loc = Vector((-1.16 + 1.71*drift, -4.1 - .85*lift - .9*aftermath,
                  .86 + 2.38*lift + 1.1*aftermath))
    aim = Vector((-.22+.24*lift, .59+.48*aftermath, .27))
    camera.location = loc
    camera.rotation_euler = (aim-loc).to_track_quat("-Z","Y").to_euler()
    camera.data.dof.focus_distance = (aim-loc).length
    camera.data.lens = 40 - 7*lift
    beat = max(math.exp(-abs(t+SONG_START-b)*13) for b in song["downbeats"])
    music = np.interp(t+SONG_START, *np.asarray(song["loudness"]).T)
    dawn.data.energy = 69 + 180*lift + 84*aftermath + 25*beat + 42*music
    candle_light.data.energy = 9.5 + math.sin(t*9)*.8 + beat*.43
    flame.scale.x = 1 + .05*math.sin(t*8)
    mist.data.materials[0].node_tree.nodes.get("Principled Volume").inputs["Density"].default_value = .057 - .027*aftermath

    z = .0015*(np.sin(20*y + 2*np.sin(3*x) - t*2) + .5*np.sin(23*x + 14*y+t)
                + .62*np.sin(16*y-7*x + 2*np.cos(2.7*x+t*.8)))
    for r, phase, radius in rain_pools:
        age = (t*.65+phase)%1
        d = r - age*(radius+.17)
        z += .0057*(1-age)*(1-.62*aftermath)*np.cos(d*75)*np.exp(-(d/.097)**2)
    for i, r in enumerate(pools):
        impact = (1.8, 8.9, REVEAL)[i]
        age = max(0,t-impact)
        ring_speed = (math.dist(A,B)-.36)/(2*REVEAL-1.8-8.9)
        radius = .18 + age*(ring_speed if i < 2 else .43)
        offset = r-radius
        fade = ease(impact,impact+.45,t)
        z += .020*fade*(1-.48*aftermath)*np.cos(offset*43)*np.exp(-(offset/.23)**2)
    z += .021 * ease(REVEAL,REVEAL+1.4,t) * np.cos(heart_distance*31-t*2) * np.exp(-(heart_distance/.25)**2)
    coords[:, :, 2] = z * edge
    surface.data.vertices.foreach_set("co", coords.ravel())
    surface.data.update()
    for i, group in enumerate(crowns):
        trigger = (1.8, 8.9)[i]
        age = t-trigger
        cycle = age if age < 2 else (age-2)%3.85
        height = ease(-.04,.115,cycle)*(1-ease(.25,.88,cycle))
        for ob, pos, scale in group:
            ob.hide_render = height < .002
            ob.location.z = pos.z*height
            ob.scale.z = scale.z*max(.001,height)
    for i,(ob,(px,py,pz),phase,speed) in enumerate(glitter):
        color_drop = i%5==0
        launch = ease(REVEAL-.15,REVEAL+1.9,t) if color_drop else 0
        surge = math.exp(-abs(t-CLIMAX)*.55) if color_drop else 0
        height = (pz-t*speed)%3.6
        ob.location = (px+.12*math.sin(t+phase*6),py, height*(1-launch*.51)+launch*.65+surge*.52)
        ob.scale.z = 1.3+2.1*(1-reveal) if color_drop else 3.6-2*reveal
        ob.hide_render = not color_drop and i%4!=0 and aftermath>.73+phase*.25

    for i, obj in enumerate(hearts):
        draw = ease(REVEAL-1/FPS+i*.20,REVEAL+1.5+i*.18,t)
        obj.hide_render = draw < .001
        obj.data.bevel_factor_end = max(.001,draw)
        obj.data.bevel_depth = (.008+i*.002)*(1+beat*.24)*(.45+.55*draw)
        obj.scale = (1+.06*aftermath,1+.06*aftermath,1)
    for obj in planet:
        draw = ease(CLIMAX-.065,CLIMAX+1.65,t)
        obj.hide_render = draw < .001
        obj.data.bevel_factor_end = max(.001,draw)
    rotation = camera.rotation_euler.to_quaternion()
    distance = camera.data.dof.focus_distance-.18
    for (ob, strength), (start, finish), xoff in zip(words, ((2.2,8.5),(9.1,16.1),(17.3,23.6)),
                                                      (-.43,-.12,.17)):
        amount = ease(start,start+.65,t)*(1-ease(finish-.67,finish,t))
        ob.hide_render = amount < .002
        strength.default_value = amount*4.4
        ob.location = loc + rotation @ Vector((xoff, distance*.155-.12*(1-amount), -distance))
        ob.rotation_euler = camera.rotation_euler
        ob.scale = (.91+.09*amount,)*3
    for border,label,i in bubbles:
        amount = ease(23.7+i*.59,25.8+i*.44,t)
        border.hide_render = label.hide_render = amount < .002
        where = Vector(((-2.25,1.97,2.85)[i], (1.12,1.46,2.25)[i], .05+amount*.77))
        border.location = label.location = where
        border.rotation_euler = label.rotation_euler = camera.rotation_euler
        border.scale = label.scale = (max(.001,amount),)*3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--stop", type=int, default=FRAMES)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--resume", action="store_true", help="Keep frames already rendered with the same settings")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not 0 <= args.start < args.stop <= FRAMES:
        parser.error("frame range must fall within the 30-second sample")
    args.out.mkdir(parents=True, exist_ok=True)
    song = json.loads((kit.ROOT/"project-docs/concert-bible/songs/s04-plan.json").read_text())
    data = build(args.samples)
    scene = data[0]
    began = time.monotonic()
    frames = [0,300,600,900,1200,1500,1740] if args.check else range(args.start,args.stop)
    for index in frames:
        frame = (args.out/f"frame-{index:04}.png").resolve()
        if args.resume and frame.is_file():
            continue
        scene.frame_set(index+1)
        move(data, index/FPS, song)
        partial = frame.with_name(frame.stem + ".partial.png")
        scene.render.filepath = str(partial)
        bpy.ops.render.render(write_still=True)
        partial.replace(frame)
    print(f"Rendered {len(frames)} native 1920x1080 Cycles frames in {time.monotonic()-began:.2f} s", flush=True)


if __name__ == "__main__":
    main()
