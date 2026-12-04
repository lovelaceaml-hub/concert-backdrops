"""Song 8 sample v2. Render inclusive start, exclusive stop, at 60 fps in Cycles."""
import argparse
import json
import math
import random
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s08_stills as stills

kit = stills.kit
FPS, FRAMES, OFFSET = 60, 1800, 177.35
# Measured beat and drum-hit times from the Song 8 Music Sync file in Drive.
# The sample comes from section 6, the build through the final chord.
BEAT_TIMES = (
    177.36, 177.86, 178.32, 178.84, 179.32, 179.8, 180.28, 180.78,
    181.26, 181.74, 182.22, 182.7, 183.2, 183.66, 184.14, 184.62,
    185.1, 185.6, 186.1, 186.6, 187.08, 187.56, 187.98, 188.44,
    188.98, 189.48, 189.98, 190.48, 191.02, 191.52, 192.0, 192.52,
    193.34, 193.84, 194.32, 194.76, 195.2, 195.6, 196.08, 196.64,
    197.26, 199.36, 200.82, 202.22,
)
DRUM_HITS = (
    (177.354, 0.8096), (188.4764, 0.4252), (190.4733, 1.0), (191.5414, 0.981),
    (192.5863, 0.4779), (199.413, 1.0), (202.2458, 0.9849),
)
PALETTE = ("#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6",
           "#9E6AF6", "#EE62A6", "#8C9FEA", "#FFD285")


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def envelope(t, on, off, fade=0.55):
    return smooth((t - on) / fade) * smooth((off - t) / fade)


def parent(name, loc=(0, 0, 0)):
    item = kit.link(bpy.data.objects.new(name, None))
    item.location = loc
    return item


def emission_strength(material, value):
    next(n for n in material.node_tree.nodes if n.type == "EMISSION").inputs["Strength"].default_value = value


def model_tree(rng, downbeats):
    bark = kit.principled("Mahogany with split bark", "#52243E", 0.78, noise=0.75,
                          noise_scale=5, bump=0.58, bump_scale=16)
    bump = next(n for n in bark.node_tree.nodes if n.type == "BUMP")
    bump.inputs["Distance"].default_value = 0.085
    flower = stills.petals()
    leaf = stills.leaf_mesh()
    gold = kit.principled("Yellow anther", "#FFC46A", 0.48)
    anther = kit.uv_sphere("Pollen mesh", 1, (0, 0, -90), gold, 8, 5).data
    z = stills.mountain_surface(0, 0)
    trunk = [Vector(v) for v in ((0, 0, z - 0.35), (-0.16, 0.16, z + 1.15),
                                  (0.34, 0.15, z + 2.6), (0.17, 0.47, z + 4.2),
                                  (-0.27, 0.56, z + 5.5))]
    stills.twig(trunk, 0.40, bark)
    for j in range(7):
        theta = j * math.tau / 7
        x, y = 1.75 * math.cos(theta), 1.48 * math.sin(theta)
        tip = Vector((x, y, stills.mountain_surface(x, y) - 0.25))
        stills.twig([trunk[0] + Vector((0, 0, 0.70)), tip.lerp(trunk[0], 0.68), tip], 0.19, bark)
    flowers = []
    for j in range(15):
        angle = j * 2.399 + 0.26
        start = trunk[1 + j // 6].lerp(trunk[2 + j // 6], 0.13 + (j % 6) * 0.13)
        direction = Vector((math.cos(angle), math.sin(angle) * 0.72, 0.52 + j * 0.033))
        end = start + direction * (2.8 - 0.055 * j)
        elbow = start.lerp(end, 0.46) + Vector((0, 0, -0.20))
        stills.twig([start, elbow, end], 0.175 - 0.0078 * j, bark)
        cue = downbeats[1 + min(j // 2, len(downbeats) - 2)]
        for k in range(5):
            origin = elbow.lerp(end, k / 5)
            side = Vector((math.sin(angle), -math.cos(angle), 0.36))
            tip = origin + direction * (0.44 + k * 0.08) + side * (-1 if k % 2 else 1) * 0.56
            stills.twig([origin, origin.lerp(tip, 0.5) - Vector((0, 0, 0.09)), tip], 0.034, bark)
            for q in range(4):
                bud = origin.lerp(tip, 0.37 + 0.20 * q)
                bud += Vector((rng.gauss(0, 0.076), rng.gauss(0, 0.080), rng.uniform(-0.07, 0.14)))
                size = rng.uniform(0.096, 0.207)
                bloom = parent("Branch blossom", bud)
                axis = Vector((rng.uniform(-0.9, 0.9), rng.uniform(-1, -0.17), rng.uniform(0.18, 1)))
                bloom.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
                hue = rng.randrange(len(flower))
                for index in range(5):
                    petal = stills.instance(flower[hue if index < 4 else (hue + 1) % len(flower)],
                                           "Translucent blossom petal", (0, 0, 0), size)
                    petal.parent = bloom
                    petal.rotation_euler.z = (index + q * 0.35) * math.tau / 5
                core = stills.instance(anther, "Golden heart", (0, 0, size * 0.15), size * 0.15)
                core.parent = bloom
                if q == 3:
                    blade = stills.instance(leaf, "Green leaf", (0, 0, 0), size * 1.48)
                    blade.parent = bloom
                    blade.rotation_euler = (0.4, 0.8, rng.uniform(0, math.tau))
                first = j in (0, 4, 9, 12)
                flowers.append((bloom, cue + q * 0.08, 0.63 if first else 0.025))
    return flowers, z


def outline(name, vertices, bevel, mat):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = bevel
    curve.bevel_resolution = 2
    line = curve.splines.new("POLY")
    line.points.add(len(vertices) - 1)
    for p, v in zip(line.points, vertices):
        p.co = (*v, 1)
    curve.materials.append(mat)
    return kit.link(bpy.data.objects.new(name, curve))


def sky(scene):
    stills.skyline(scene, True)
    nt = scene.world.node_tree
    ramp = next(n.color_ramp for n in nt.nodes if n.type == "VALTORGB")
    for el, color in zip(ramp.elements, ("#CB669C", "#FFB554", "#FA7B7E", "#8956B5", "#242A70")):
        el.color = kit.hex_rgb(color)
    nt.nodes["Background"].inputs["Strength"].default_value = 0.64
    # A separate sun disc stays luminous behind the ridgeline.
    kit.uv_sphere("Sun setting over the valley", 2.0, (-10, 123, 13),
                  kit.emission("Apricot sun", "#FFD0A0", 11), 32, 16)


def build(scene, rng, downbeats, peak):
    sky(scene)
    stills.terrain(scene, rng, medium=True)
    flowers, z = model_tree(rng, downbeats)
    kit.sun((0.39, -0.74, -0.37), "#FFBD80", 2.8, 9)
    kit.sun((-0.55, 0.27, -0.82), "#B4AEFF", 0.67, 28, "Lavender skylight")
    key = kit.area((0.4, -0.1, 9.3), (0.0, 0.1, 3.5), "#FFC27D", 800, 4.8, "Light catching the bloom")
    cam = kit.camera((4.7, -15.0, 4.0), (-1.55, 0.25, 3.60), lens=44, fstop=None)

    sources = [kit.emission("Expression sparkle " + c, c, 4.5) for c in PALETTE]
    dots = [kit.uv_sphere("Spark mesh", 1, (0, 0, -90), m, 8, 5).data for m in sources]
    petal_mesh = stills.petals()
    rain = [(stills.instance(dots[-1], "Golden waterfall droplet", (0, 0, 0), 1),
             rng.random(), rng.gauss(0, 0.6), rng.gauss(0, 0.57), rng.uniform(0.010, 0.025))
            for _ in range(310)]
    drift = [(stills.instance((dots[i % 10] if i % 3 else petal_mesh[i % len(petal_mesh)]),
                              "Pollen, confetti and petals", (0, 0, 0), 1),
              rng.uniform(-7, 7), rng.uniform(-2.7, 10), rng.uniform(0.4, 11),
              rng.uniform(0.015, 0.052), rng.uniform(0, math.tau))
             for i in range(390)]

    heart_dots = []
    for i in range(320):
        a = rng.uniform(0, math.tau)
        h = (rng.gauss(0, 0.085), rng.gauss(0, 0.11), rng.gauss(0, 0.065))
        shape = Vector((0.093 * 16 * math.sin(a)**3, h[1],
                        0.093 * (13 * math.cos(a) - 5 * math.cos(2*a) - 2 * math.cos(3*a) - math.cos(4*a))))
        if i % 3 == 0:
            shape *= 0.86
            shape.x += 0.48
        heart_dots.append((stills.instance(dots[(0, 7, 9)[i % 3]], "Petal light tracing a heart", (0, 0, 0), 1),
                           shape + Vector(h), rng.uniform(0.016, 0.040), rng.random()))

    globe = kit.uv_sphere("Earth held in the light", 0.52, (0, 0, -90),
                          kit.principled("Globe with illuminated shores", "#235CAA", 0.3,
                                         emit="#2A64A0", emit_strength=0.58), 48, 28)
    material = globe.data.materials[0]
    nt = material.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    coordinate = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.8
    noise.inputs["Detail"].default_value = 4.5
    nt.links.new(coordinate.outputs["Generated"], noise.inputs["Vector"])
    shore = nt.nodes.new("ShaderNodeValToRGB")
    for item, color, p in zip(shore.color_ramp.elements, ("#2C73BE", "#8BD4A5"), (0.49, 0.57)):
        item.color, item.position = kit.hex_rgb(color), p
    nt.links.new(noise.outputs["Fac"], shore.inputs[0])
    for socket in ("Base Color", "Emission Color"):
        nt.links.new(shore.outputs["Color"], bsdf.inputs[socket])

    row = next(e for e in stills.EXPRESSIONS if e["label"] == "Encouragement")
    lines = ((row["label"].upper(),), tuple(s.strip("“”") for s in row["lines"]),
             ("Sincere support in hard times",))
    timings = ((downbeats[1], downbeats[6]), (downbeats[6], downbeats[11]),
               (peak + 0.45, downbeats[-1] + 0.8))
    titles = []
    for index, block in enumerate(lines):
        grp = parent("Words formed in the golden air")
        mat = kit.emission("Lit cream lettering " + str(index), "#FFF2DA", 3.4)
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        fade = nodes.new("ShaderNodeMixShader")
        clear = nodes.new("ShaderNodeBsdfTransparent")
        emissive = next(n for n in nodes if n.type == "EMISSION")
        out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
        links.new(clear.outputs[0], fade.inputs[1])
        links.new(emissive.outputs[0], fade.inputs[2])
        links.new(fade.outputs[0], out.inputs["Surface"])
        size = (0.048, 0.044, 0.042)[index]
        for j, line in enumerate(block):
            txt = kit.lit_text(line, (0, -(j - (len(block)-1)/2)*0.040, 0), size, mat,
                               font="jost-latin-600-normal.ttf" if index == 0 else "cormorant-garamond-latin-600-italic.ttf",
                               extrude=0.0016, bevel=0, spacing=1.16 if index == 0 else 1.0)
            txt.parent = grp
            txt.data.resolution_u = 16
            glyph = txt.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = glyph.to_mesh()
            points = [v.co.copy() for v in mesh.vertices if v.co.z > 0]
            for pt in rng.sample(points, min(len(points), 63)):
                pt += txt.location + Vector((rng.gauss(0, 0.0011), rng.gauss(0, 0.0011), 0.001))
                speck = stills.instance(dots[9], "Pollen edging the word", pt, rng.uniform(0.00039, 0.001))
                speck.parent = grp
            glyph.to_mesh_clear()
        titles.append((grp, fade, *timings[index]))

    bubbles = []
    for i, phrase in enumerate(("Cheer up!", "¡Ánimo!", "Courage !", "Força!")):
        mat = kit.emission("Bubble light " + str(i), ("#FFD29A", "#FFAADA", "#B8D8FF", "#AFF0C2")[i], 2.1)
        grp = parent("Kind words passing from branch to valley")
        rim = [(0.75 * math.copysign(abs(math.cos(v))**0.55, math.cos(v)),
                0.26 * math.copysign(abs(math.sin(v))**0.55, math.sin(v)), 0)
               for v in (j*math.tau/90 for j in range(91))]
        frame = outline("Rounded light bubble", rim, 0.013, mat)
        frame.parent = grp
        tail = outline("Light bubble tail", [(-0.29,-0.26,0),(-0.47,-0.39,0),(-0.47,-0.26,0)], 0.013, mat)
        tail.parent = grp
        txt = kit.lit_text(phrase, (0, -0.008, 0), 0.24, mat, font="jost-latin-500-normal.ttf",
                           extrude=0.005, bevel=0)
        txt.parent = grp
        bubbles.append((grp, mat))

    def animate(sc, *_):
        t = (sc.frame_current - 1) / FPS
        reveal = smooth((t - peak + 1.7) / 6.5)
        travel = smooth(t / 28)
        cam.location = (4.7 - 7.8 * travel, -15.0 - 10.7 * reveal, 4.05 + 4.9 * reveal)
        target = Vector((-1.55 + reveal * 1.08, 0.28, 3.55 + reveal * 1.32))
        rotation = (target - cam.location).to_track_quat("-Z", "Y")
        cam.rotation_euler = rotation.to_euler()
        cam.data.lens = 39 - 2.5 * reveal
        audio_time = t + OFFSET
        beat = max(math.exp(-((audio_time - b) / 0.18)**2) for b in BEAT_TIMES)
        drum = max((amp * math.exp(-((audio_time - b) / 0.16)**2) for b, amp in DRUM_HITS),
                   default=0.0)
        crest = math.exp(-((t - peak - 0.34) / 1.45)**2)
        warmed = smooth((t - downbeats[1]) / 3.4)
        key.data.energy = 480 + warmed * 950 + 140 * beat + 165 * drum + 1750 * crest

        for obj, cue, initial in flowers:
            scale = initial + (1 - initial) * smooth((t - cue) / 1.32)
            obj.scale = (scale,) * 3
        for obj, phase, x, y, size in rain:
            progress = (phase + t * (0.13 + phase * 0.044)) % 1.0
            height = 14.0 - 9.8 * progress
            spread = 0.31 + (1-progress) * 0.43
            obj.location = (0.24 + x * spread + 0.13 * (height - 5) + 0.13 * math.sin(t * 1.1 + phase * 11),
                            0.25 + y * spread, height)
            amp = (0.42 + 0.62 * warmed + crest * 0.51) * envelope(progress, 0, 1, 0.14)
            obj.scale = (size * amp, size * amp, size * (3.1 + phase * 3.5) * amp)
            obj.rotation_euler.y = 0.13
        for obj, x, y, height, scale, angle in drift:
            dt = max(0, t - peak)
            obj.location = (x + 0.65 * math.sin(t * 0.39 + angle) + dt * (0.18 + abs(x) * 0.039),
                            y + 0.14 * t, height + 0.68 * math.cos(t * 0.38 + angle) + 0.13 * dt)
            amount = (0.21 + 0.28 * warmed + 0.95 * crest + 0.32 * reveal) * (0.73 + 0.27 * math.cos(t*2 + angle))
            obj.scale = (scale * amount,) * 3
            obj.rotation_euler = (angle + t*0.55, angle - t*0.34, angle + t*0.41)
        center = Vector((3.31 + 0.20 * max(0,t-peak), 1.13 + 0.24*max(0,t-peak), 7.17))
        heart = envelope(t, peak - 1.12, 30.65, 1.12)
        for obj, dest, size, phase in heart_dots:
            swirl = (1 - heart) * 2.0
            obj.location = center + dest + Vector((math.sin(t + phase*20)*swirl, 0,
                                                    math.cos(t + phase*20)*swirl))
            s = size * heart * (0.83 + 0.17 * math.cos(t*3 + phase*29))
            obj.scale = (s,) * 3
        globe.location = center + Vector((0.24, 0.20, -0.03))
        globe.scale = (heart * 0.82,) * 3
        globe.rotation_euler.z = t*0.29
        globe.hide_render = heart < 0.001
        for grp, fade, on, off in titles:
            appear = envelope(t, on, off, 0.63)
            for child in grp.children:
                child.hide_render = appear < 0.001
            depth = 12.0
            span = 36 * depth / cam.data.lens
            grp.location = cam.location + rotation @ Vector((-span*0.263, span*(0.080+0.018*appear), -depth))
            grp.rotation_euler = rotation.to_euler()
            grp.scale = (span * (0.985 + 0.015*appear),) * 3
            fade.inputs[0].default_value = appear
        for i, (grp, mat) in enumerate(bubbles):
            dt = t - peak - 1.05 - i * 1.35
            opacity = envelope(dt, 0, 10, 1.1)
            grp.scale = (0.66 * opacity,) * 3
            grp.location = (1.45 + i * 1.42 + 0.24*max(dt,0), 0.85 + 0.52*max(dt,0),
                            2.65 + i * 0.45 + 0.11 * max(dt,0) + 0.13*math.sin(dt*0.6+i))
            grp.rotation_euler = rotation.to_euler()
            emission_strength(mat, opacity * 2.35)

    bpy.app.handlers.frame_change_pre.append(animate)
    return SimpleNamespace(camera=cam, key=key, flowers=flowers, rain=rain, drift=drift,
                           hearts=heart_dots, globe=globe, titles=titles, bubbles=bubbles,
                           sample_animation=animate, summit=z)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--stop", type=int, default=FRAMES)
    parser.add_argument("--samples", type=int, default=2)
    parser.add_argument("--scale", type=float, default=1)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--review", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not 0 <= args.start < args.stop <= FRAMES:
        parser.error("frame range must be inside 0..1800")
    plan = json.loads((kit.ROOT / "project-docs/concert-bible/songs/s08-plan.json").read_text())
    beats = [v-OFFSET for v in plan["downbeats"] if OFFSET <= v < OFFSET+30]
    peak = min(beats, key=lambda t: abs(t + OFFSET - plan["big_moments"][-1]["t"]))
    scene = kit.reset()
    kit.render_setup(scene, round(1920*args.scale), round(1080*args.scale), args.samples, bounces=2)
    scene.render.use_persistent_data = True
    scene.cycles.adaptive_threshold = 0.075
    scene.cycles.use_light_tree = False
    scene.cycles.diffuse_bounces = 1
    scene.cycles.denoising_use_gpu = False
    scene.cycles.denoising_prefilter = "FAST"
    scene.cycles.denoising_quality = "FAST"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 2
    scene.render.fps = FPS
    scene.render.use_file_extension = True
    args.out.mkdir(parents=True, exist_ok=True)
    build(scene, random.Random(8054), beats, peak)
    # Highlights remain visible to camera. The area and sun lights illuminate the geometry.
    for material in bpy.data.materials:
        material.cycles.emission_sampling = "NONE"
    if args.review:
        for second in (0, 5, 10, 15, 20, 25, 29):
            scene.frame_set(second*FPS + 1)
            scene.render.filepath = str(args.out / f"{second:02d}.png")
            bpy.ops.render.render(write_still=True)
    else:
        scene.frame_start, scene.frame_end = args.start + 1, args.stop
        scene.render.filepath = str(args.out / "frame-")
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
