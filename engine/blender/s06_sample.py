"""Song 6 sample v2. Each delivered picture is a separate Cycles frame.

    blender -b --python-exit-code 1 -P engine/blender/s06_sample.py -- --start 0 --end 1799 --out frames

The sample spans 38.18 to 68.18 seconds of the catalogued concert recording.
"""
import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector
from mathutils.noise import fractal

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit
import s06_stills as field

FPS = 60
COUNT = 1800
START = 38.18
ROOT = HERE.parents[1]
SYNC = json.loads((ROOT / "engine/songs/s06_music.json").read_text())
BEATS = tuple(b - START for b in SYNC["beats"] if START <= b < START + 30)
DOWN = tuple(b - START for b in SYNC["downbeats"] if START <= b < START + 30)
YIELD = round(min(DOWN, key=lambda t: abs(t + START - 44.84)) * FPS) / FPS
SEEDBED = round(min(DOWN, key=lambda t: abs(t + START - 49.28)) * FPS) / FPS
REFRAIN = round(min(DOWN, key=lambda t: abs(t + START - 53.72)) * FPS) / FPS
CREST = round(min(DOWN, key=lambda t: abs(t + START - 64.8)) * FPS) / FPS
GOLD = "#FFE2A1"
COLORS = ("#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA",
          "#667AF6", "#9E6AF6", "#EE62A6", "#364E96")
FONT = "jost-latin-500-normal.ttf"
ITALIC = "cormorant-garamond-latin-600-italic.ttf"


def ease(a, b, t):
    u = min(1, max(0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def emission(name, color, strength):
    mat = kit.emission(name, color, strength)
    mat.cycles.emission_sampling = "NONE"
    return mat


def surface(name, color, roughness=0.57):
    return kit.principled(name, color, roughness, noise=0.30, noise_scale=12,
                          bump=0.16, bump_scale=130)


def dimmer(t):
    values = SYNC["env"]["swell"]
    i = (START + t) * SYNC["rate"]
    k = int(i)
    return values[k] + (i - k) * (values[k + 1] - values[k])


def hit(t):
    before = max((b for b in BEATS if b <= t + 1e-6), default=-1.0)
    age = max(0.0, t - before)
    return ease(0, 0.065, age) * (1 - ease(0.07, 0.37, age))


def aim(camera, position, target):
    camera.location = position
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()


def ground_z(x, y):
    return (0.62 * math.sin(0.29*x + 0.16*y)
            + 0.57 * math.sin(0.38*y - 0.12*x)
            + 0.20 * math.sin(0.60*x + 0.51*y))


def ground(width, back, step, height, mat):
    bed = field.PlantMesh([mat])
    nx = int(2 * width / step) + 1
    ny = int((back + width) / step) + 1
    bed.grid([[(x, y, height(x, y)) for x in [-width + i * step for i in range(nx)]]
              for y in [-width + j * step for j in range(ny)]], 0)
    return field.instance(bed.finish("Continuous sculpted earth"), (0, 0, 0))


def grain_stock():
    return [surface(n, c) for n, c in (("Wheat culms", "#857336"), ("Amber glumes", "#AC7936"),
                                       ("Ripe kernels", "#D5A956"), ("Awns", "#F1C26F"))]


def wheat_bed(rng, mats, count, size, start):
    meshes = [field.wheat(mats, rng, b, .41) for b in (-.04, .07, .13, .20)]
    plants = []
    for i in range(count):
        x, y = rng.uniform(-size, size), rng.uniform(start, size * 2.0)
        plant = field.instance(rng.choice(meshes), (x, y, 0), rng.uniform(0.47, 0.78))
        plants.append((plant, rng.uniform(-1.4, 1.4), x, y))
    return plants


def orient_wheat(plants, t, amplitude):
    for ob, spin, x, y in plants:
        wave = math.sin(2.7 * y + 2.1 * x - t * 1.7)
        ob.rotation_euler = (0.12 * wave, (0.08 + wave * 0.17) * amplitude, spin + 0.12 * wave)


def text_object(text, font, mat):
    return kit.lit_text(text, (0, 0, 0), 1, mat, font=font, extrude=0.003,
                        bevel=0.0018, spacing=1.06)


def place_word(ob, cam, x, y, depth, width):
    basis = cam.rotation_euler.to_matrix()
    ob.location = cam.location + basis @ Vector((x, y, -depth))
    ob.rotation_euler = cam.rotation_euler
    box = ob.bound_box
    extent = max(v[0] for v in box) - min(v[0] for v in box)
    if extent:
        ob.scale = (width / extent,) * 3


def grain_word(rng):
    """Tessellate the exact phrase in small, individually animated wheat ears."""
    guide = text_object("“Please, after you.”", ITALIC, emission("Guide", GOLD, 1))
    guide.scale = (0.133,) * 3
    bpy.context.view_layer.update()
    mats = [emission("Type straw", "#DCAC5C", .8), emission("Type gold", "#FFCE7B", 3.2),
            emission("Type cream", "#FFF0CA", 3.7), emission("Type awns", "#F2B653", 2.1)]
    stock = field.small_ears(mats, rng, 0.10)
    samples = list(field.sample_type(guide, 0.0021, rng))
    xmax = max(abs(p.x) for p in samples)
    return [(field.instance(stock, (0, 0, -4), rng.uniform(0.0050, 0.0082)), p.copy(),
             rng.uniform(-0.32, 0.48), rng.uniform(0.0, 1.0))
            for p in (v * (.178 / xmax) for v in samples)]


def multicolor(rng, count):
    mats = [emission(f"Glitter {i}", c, 4.2) for i, c in enumerate((*COLORS, GOLD))]
    stock = [kit.uv_sphere("Pollen jewel", 1, (0, 0, -600), m, 6, 4).data for m in mats]
    return [(field.instance(stock[i % len(stock)], (0, 0, -610)), rng.random(), rng.random(),
             rng.random(), rng.random()) for i in range(count)]


def drifting(particles, t, radius, z, size, burst):
    for ob, u, v, w, phase in particles:
        angle = math.tau * u + t * (0.11 + v * 0.26)
        distance = radius * math.sqrt(v) * (1 + burst * w * .37)
        ob.location = (math.cos(angle) * distance, math.sin(angle) * distance + 0.25 * radius,
                       z * ((w + t * (0.024 + phase * 0.041)) % 1))
        scale = size * (0.39 + phase) * (0.52 + 0.48 * math.sin(phase * 41 + t * 7) ** 2)
        ob.scale = (scale, scale * (0.55 + w), scale * 0.83)


def garden_flower(materials, rng):
    """Soft meadow cosmos with a raised center and cupped, petaled corolla."""
    plant = field.PlantMesh(materials)
    center = Vector((0.09, -0.035, 0.44))
    plant.tube([Vector((0, 0, -0.03)), center * .46, center], [.012, .010, .007], 0, 6)
    plant.leaf(center * 0.48, rng.uniform(0, 6.28), .23, .024, 1.5, 0)
    plant.leaf(center * 0.64, rng.uniform(0, 6.28), .17, .020, 1.4, 0)
    n = rng.randrange(8, 12)
    for i in range(n):
        a = i * math.tau / n
        direction = Vector((math.cos(a), math.sin(a), .29))
        across = Vector((-direction.y, direction.x, 0))
        length = rng.uniform(.105, .15)
        rows = []
        for j in range(7):
            t = j / 6
            width = .054 * math.sin(t * 2.3) + .008
            rows.append([center + direction * length * t + across * s * width
                         + Vector((0, 0, .039 * s*s*t - .031*t*t
                                   + .008*math.cos(i+s*4)*t**4)) for s in (-1, -.5, 0, .5, 1)])
        plant.grid(rows, 1 + (i % 4 == 0))
    for i in range(17):
        a = i * 2.39996
        r = .031 * math.sqrt(i / 17)
        p = center + Vector((r * math.cos(a), r * math.sin(a), .005))
        plant.tube([p, p + Vector((0, 0, .022 - r*.3))], [.005, .004], 3, 5)
    return plant.finish("Cupped meadow blossom")


def speech_bubble(body, color, anchor, width):
    mat = emission(f"Voice rim {body}", color, 2.0)
    text = text_object(body, FONT, emission(f"Voice {body}", "#FFF2CB", 2.6))
    curve = bpy.data.curves.new(f"Speech tail {body}", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = width * .013
    curve.bevel_resolution = 2
    spline = curve.splines.new("POLY")
    spline.points.add(64)
    for i in range(65):
        a = math.tau * i / 64
        x = .60 * width * math.copysign(abs(math.cos(a)) ** .64, math.cos(a))
        y = .23 * width * math.copysign(abs(math.sin(a)) ** .64, math.sin(a))
        if i == 45:
            y -= width * .15
            x -= width * .10
        spline.points[i].co = (x, y, 0, 1)
    ob = kit.link(bpy.data.objects.new(body, curve))
    ob.data.materials.append(mat)
    bpy.context.view_layer.update()
    xs = [p[0] for p in text.bound_box]
    text.scale = (.86 * width / (max(xs) - min(xs)),) * 3
    return ob, text, Vector(anchor)


def wide_hills():
    for i, (depth, shade, glow) in enumerate(((64, "#524C5A", "#B48C94"),
                                               (96, "#676176", "#D2A1A4"),
                                               (128, "#898297", "#DBB0BA"))):
        def relief(x, y):
            age = math.exp(-((y - depth) / 20) ** 2)
            return -2.2 + age * (4.0 + i * 2.6 + 2.5 * math.sin(x * .13 + i)
                                 + 1.18 * fractal(Vector((x*.14, y*.11, i)), 1, 2.1, 4))
        mat = kit.principled(f"Hazy ridgeline {i}", shade, .89, noise=.50, noise_scale=.25,
                             emit=glow, emit_strength=.16 + i * .13)
        mesh = field.PlantMesh([mat])
        mesh.grid([[(x, y, relief(x, y)) for x in range(-120, 121, 2)]
                   for y in range(depth - 33, depth + 35, 2)], 0)
        ob = field.instance(mesh.finish("Eroded ridge in sunrise"), (0, 0, 0))
        subdiv = ob.modifiers.new("Smooth distant topography", "SUBSURF")
        subdiv.render_levels = 1
    fog = kit.mist_volume("Ribbons of dawn trapped in the folds", (180, 93, 15),
                          (0, 82, 3), .0046, (.92, .80, .84, 1))
    fog.visible_diffuse = fog.visible_glossy = False


class Shot:
    def __init__(self, number, width, samples):
        self.number = number
        self.scene = kit.reset()
        kit.render_setup(self.scene, width, int(width * 9 / 16), samples, bounces=2 if samples <= 4 else 4)
        self.scene.render.use_persistent_data = True
        self.scene.render.image_settings.compression = 10
        self.scene.render.fps = FPS
        self.scene.render.image_settings.color_depth = "8"
        self.scene.cycles.adaptive_threshold = 0.095
        self.scene.cycles.adaptive_min_samples = min(samples, 3)
        if samples <= 4:
            self.scene.cycles.denoising_quality = "FAST"
            self.scene.cycles.denoising_prefilter = "FAST"
            self.scene.cycles.denoising_input_passes = "RGB_ALBEDO"
            self.scene.cycles.use_light_tree = False
        if samples > 4:
            self.scene.cycles.use_light_tree = True
        self.rng = random.Random(61023 + number)
        self.wheat = grain_stock()
        self.dirt = surface("Fine earth and damp hollows", "#594137", .81)
        if number == 1:
            self.close()
        elif number == 2:
            self.answer()
        else:
            self.reveal()
        self.cam = self.scene.camera
        self.sun = bpy.data.objects.get("Low morning key")

    def close(self):
        cam = kit.camera((-.08, -.64, .37), (.01, .07, .31), lens=45, fstop=2.8, focus=.71)
        field.dawn(self.scene, cam, .29, .068, 2.2, air=False)
        field.ridges()
        kit.box("Soft earth below ripe wheat", (8, 13, .06), (0, 4, -.04), self.dirt)
        self.stalks = wheat_bed(self.rng, self.wheat, 294, 1.9, .32)
        self.hero = field.instance(field.wheat(self.wheat, self.rng, -.14, .325, shedding=True),
                                   (.29, .01, -.008), 1.03)
        field.instance(field.wheat(self.wheat, self.rng, .06, .31), (-.23, .30, -.01))
        kit.area((-.36, -.29, .69), (.19, .03, .36), "#D9CAFF", 9, .51, "Cool open sky")
        self.warm = kit.area((.40, -.09, .68), (.13, .05, .28), "#FFD18E", 14, .32, "Light on the ripe ear")
        seed = field.seed_mesh(self.wheat, .024, .0072, 2)
        self.seeds = [field.instance(seed, (0, 0, -2)) for b in BEATS if YIELD - .02 <= b < SEEDBED - .12]
        self.seed_beats = [round(b * FPS) / FPS for b in BEATS if YIELD - .02 <= b < SEEDBED - .12]
        self.name = text_object("Concession", FONT, emission("First word, warm gold", "#FFE7AE", 3.3))
        self.letters = grain_word(self.rng)
        self.particles = multicolor(self.rng, 115)

    def answer(self):
        cam = kit.camera((.20, -1.22, .75), (.02, .16, .10), lens=43, fstop=5, focus=1.47)
        field.dawn(self.scene, cam, -.40, .16, 3.3, air=False)
        kit.box("Earth under field", (10, 12, .1), (0, 3, -.112), self.dirt)
        def soil(x, y):
            return .018 * math.sin(x * 25 + y * 13) + .016 * fractal(Vector((x*54, y*54, 2)), 1, 2.0, 3)
        ground(1.5, 2.3, .023, soil, self.dirt)
        self.stalks = wheat_bed(self.rng, self.wheat, 210, 1.8, .41)
        leaf = [surface("New wheat", "#608C34"), surface("New leaf opening", "#A5B34C"), self.wheat[2]]
        self.plants = []
        for i in range(16):
            x = self.rng.uniform(-.37, .42)
            y = self.rng.uniform(-.23, .46)
            ob = field.instance(field.seedling(leaf, self.rng.uniform(0, math.tau),
                                                self.rng.uniform(.10, .24)), (x, y, soil(x, y)))
            self.plants.append((ob, self.rng.uniform(0, 1.42), self.rng.uniform(-.9,.9)))
        self.warm = kit.area((-.33, -.20, .83), (.04, .17, .05), "#FFD396", 26, .45, "Morning reaches the roots")
        self.meaning = text_object("Make room for others", ITALIC, emission("Meaning in flax light", "#FFE4A3", 3.1))
        self.particles = multicolor(self.rng, 120)

    def reveal(self):
        cam = kit.camera((1.60,-12.8,4.7), (-.50, 13.5, 1.7), lens=42, fstop=7.0, focus=22)
        field.dawn(self.scene, cam, -.28, .046, 3.75, air=False)
        bpy.data.objects["Distant dawn"].scale = (2.2,) * 3
        disk = bpy.data.objects["Low sun"]
        disk.location = (-51, 178, 12.3)
        disk.scale = (7.2,) * 3
        wide_hills()
        ground(47, 70, .60, ground_z, surface("Rolling land in cream dawn", "#766740"))
        self.stalks = []
        golds = self.wheat
        greens = [surface("Leaf in morning", "#52843A"), surface("Fresh ear", "#8DA845"),
                  surface("Young wheat berries", "#B4BD59"), surface("Young awns", "#C9BC77")]
        stocks = [[field.small_ears(mats, self.rng, lean) for lean in (.10, .27, .52)]
                  for mats in (golds, greens)]
        for row in range(91):
            y0 = -3 + row * .52
            width = min(38, (y0+17) * .72)
            for col in range(round(2 * width / .36)):
                x = -width + col * .36 + self.rng.uniform(-.17,.17)
                y = y0 + self.rng.uniform(-.24,.24)
                wave = math.cos(x * .57 + y * .71)
                green = wave > -.18 and self.rng.random() < .74
                ob = field.instance(stocks[green][min(2, int((wave+1)*1.49))],
                                    (x, y, ground_z(x,y)-.02), self.rng.uniform(.65, 1.26))
                if y < 27:
                    self.stalks.append((ob, self.rng.uniform(-.7,.9), x, y))
        leaf = surface("Wildflower leaves", "#4A873C")
        pollen = surface("Meadow seed center", "#ECB755")
        shades = (("#EE8069","#FFAF96"),("#DB6494","#FCA1BC"),("#F2B63D","#FFE579"),
                  ("#9D87C8","#C9B7E9"),("#F8ECD2","#FFFBEF"))
        flowers = [garden_flower([leaf, surface("Petal", c, .47), surface("Petal edges", r, .48), pollen],
                                 self.rng) for c,r in shades]
        self.flowers = []
        for i in range(1610):
            x = self.rng.uniform(-16.5,16.5)
            y = self.rng.uniform(-4.0,28)
            if math.cos(.49*x + .6*y + .3*math.sin(x)) < -.52:
                continue
            base = self.rng.uniform(.59,1.26)
            plant = field.instance(flowers[(i//7 + i//29)%len(flowers)],
                                   (x,y,ground_z(x,y)), base, self.rng.uniform(0,math.tau))
            self.flowers.append((plant, x, y, base, self.rng.uniform(0,.57)))
        self.particles = multicolor(self.rng, 340)
        self.heart = multicolor(self.rng, 535)
        heart_mats = [emission("Pink heart", "#FFA2C0", 6), emission("Gold heart", "#FFD28B", 6)]
        heart_meshes = [kit.uv_sphere("Heart pollen", 1, (0, 0, -600), m, 6, 4).data
                        for m in heart_mats]
        for i,(ob,*_) in enumerate(self.heart):
            if i % 5:
                ob.data = heart_meshes[i % 2]
        self.globe = multicolor(self.rng, 154)
        self.voices = [speech_bubble(word,c,p,w) for word,c,p,w in (
            ("Gracias","#F2B25E",(-4.5,5.0,2.00),1.57),("Merci","#EE62A6",(4.1,8.4,2.75),1.53),
            ("Danke","#62B2FA",(-6.1,11.5,2.62),1.45),("Cheer Up","#9E6AF6",(5.9,13.4,3.64),1.90))]
        self.warm = kit.area((-5,0,7), (0,7,.3), "#FFD69D", 1300, 4.8, "Sun spill across wildflowers")
        light = bpy.data.lights.new("Sunbreak traveling with the wheat", "SPOT")
        light.color = kit.hex_rgb("#FFE2AB")[:3]
        light.spot_size = math.radians(56)
        light.spot_blend = .88
        light.shadow_soft_size = 1.6
        self.sunbreak = kit.link(bpy.data.objects.new(light.name, light))

    def pose(self, frame):
        t = frame / FPS
        pulse, swell = hit(t), dimmer(t)
        if self.number == 1:
            self.pose_close(t)
        elif self.number == 2:
            self.pose_answer(t)
        else:
            self.pose_reveal(t)
        self.sun.data.energy = (2.1, 3.0, 3.45)[self.number-1] + .48*swell + .21*pulse
        self.warm.data.energy = (9.0, 23.0, 1380.0)[self.number-1] * (1 + .43*swell + .13*pulse)

    def pose_close(self,t):
        u = ease(0,SEEDBED,t)
        aim(self.cam,(-.105+.148*u,-.71+.076*u,.368-.086*u),
            (.009+.063*u,.08,.311-.06*u))
        self.cam.data.dof.focus_distance = .755
        self.hero.rotation_euler.y = .046 * math.sin(t*1.27) + .14*ease(YIELD-.4,YIELD+.7,t)
        orient_wheat(self.stalks,t,.65)
        place_word(self.name,self.cam,-.116,.098,.76,.292)
        g = ease(0,.48,t)*(1-ease(5.57,6.04,t))
        self.name.hide_render = g < .005
        self.name.scale *= .91 + .09*g
        self.name.data.materials[0].node_tree.nodes["Emission"].inputs["Strength"].default_value = 3.3*g
        basis = self.cam.rotation_euler.to_matrix()
        anchor = self.cam.location + basis @ Vector((-.098,.102,-.755))
        for ob,p,tilt,jitter in self.letters:
            appear = ease(YIELD+jitter*.15,YIELD+.25+jitter*.15,t)
            ob.hide_render = appear < .02
            ob.location = anchor + basis @ (p + Vector(((1-appear)*.024*(jitter-.5),
                                                        -(1-appear)*.033, .009*jitter)))
            ob.rotation_euler = (basis @ Vector((.16+tilt,.96,.04))).to_track_quat("Z","Y").to_euler()
            ob.scale = (.0072*appear, .0072*appear, .0072*appear)
        for i,(ob,b) in enumerate(zip(self.seeds,self.seed_beats)):
            age = t-b
            ob.hide_render = not 0 <= age <= 1.13
            ob.location = (.161-.112*age+.009*i,.056+.038*age,.436-.045*age-.31*age*age)
            ob.rotation_euler = (i*.63+age*2.2,age*6.7,i*.48)
        drifting(self.particles,t,.51,.67,.0021,ease(YIELD,YIELD+.23,t)*(1-ease(YIELD+.55,YIELD+1.8,t)))

    def pose_answer(self,t):
        dt = t-SEEDBED
        u = ease(SEEDBED,REFRAIN,t)
        aim(self.cam,(.20-.29*u,-1.21+.13*u,.71+.47*u),
            (.04-.02*u,.13+.26*u,.074+.08*u))
        self.cam.data.dof.focus_distance = 1.43+.35*u
        orient_wheat(self.stalks,t,1.1)
        for ob,delay,spin in self.plants:
            size = ease(.05+delay,2.42+delay,dt)
            ob.scale = (.29+.71*size,.29+.71*size,max(.012,size))
            ob.rotation_euler = (.14*math.sin(1.7*t+spin),.08*math.cos(1.2*t+spin),spin)
        place_word(self.meaning,self.cam,-.13,.224,1.51,.66)
        g = ease(0,.18,dt)
        self.meaning.data.materials[0].node_tree.nodes["Emission"].inputs["Strength"].default_value = 3.24*g
        drifting(self.particles,t,1.02,.87,.0035,0)

    def pose_reveal(self,t):
        u = ease(REFRAIN,25.7,t)
        lift = ease(REFRAIN,28.9,t)
        aim(self.cam,(1.67-3.24*u,-12.8+.45*u,4.70+4.02*lift),
            (-.48+.84*u,13.6+3.8*lift,1.9+.9*lift))
        self.cam.data.dof.focus_distance=22+5*lift
        orient_wheat(self.stalks,t,1.3)
        front = ease(REFRAIN,REFRAIN+8.2,t)
        x, y = -8.8 + front * 15.6, 1.5 + front * 22
        self.sunbreak.location = (x-6.8,y-3.0,8.1)
        ray = Vector((x, y, ground_z(x,y))) - self.sunbreak.location
        self.sunbreak.rotation_euler = ray.to_track_quat("-Z","Y").to_euler()
        self.sunbreak.data.energy = (1300+1900*dimmer(t))*(1.0-.62*ease(25.9,29.8,t))
        for ob,x,y,base,delay in self.flowers:
            wave = ease(REFRAIN-.20+y*.14+delay,REFRAIN+1.30+y*.15+delay,t)
            ob.hide_render = wave < .015
            ob.scale = (base*wave,base*wave,base*(.18+.82*wave))
            ob.rotation_euler.y = .18*math.sin(y*.83+x*.29-t*1.89)
        drifting(self.particles,t,18,7,.035,.8*ease(REFRAIN,REFRAIN+.8,t))
        heart_time = ease(REFRAIN+2.08,REFRAIN+7.35,t)
        heart_on = ease(REFRAIN+.78,REFRAIN+3.6,t)
        shine = 1 + .21*math.exp(-((t-CREST)/.76)**2)
        for i,(ob,a,b,c,d) in enumerate(self.heart):
            phase = math.tau*(i/len(self.heart)) + .09*math.sin(t*.79+d*8)
            lane = .95 + (.13 if i%2 else -.04) + (b-.5)*.15
            x = 3.13*lane*(math.sin(phase)**3)
            z = .163*lane*(13*math.cos(phase)-5*math.cos(2*phase)-2*math.cos(3*phase)-math.cos(4*phase))
            swirl = math.tau*a + (t-REFRAIN)*(.44+c*.50)
            spread = (1-heart_time)*(2.3+3.2*b)
            ob.location = (x+spread*math.cos(swirl), 12.0+(b-.5)*1.69+spread*.45*math.sin(swirl),
                           4.58+z*heart_time+(1-heart_time)*.6+spread*.31*math.sin(swirl))
            size = (.026+.042*c)*heart_on*shine*(.63+.37*math.sin(t*8+d*23)**2)
            ob.scale=(size,size*.81,size*.92)
        globe_on=ease(REFRAIN+4.0,REFRAIN+7.7,t)
        for i,(ob,a,b,c,d) in enumerate(self.globe):
            phase = math.tau*a+t*.27
            angle = math.acos(1-2*b)
            r = 1.02
            ob.location=(r*math.cos(phase)*math.sin(angle),12.05+r*math.sin(phase)*math.sin(angle),
                         4.62+r*math.cos(angle))
            size=(.018+.025*c)*globe_on*(.48+.52*math.sin(t*4+d*14)**2)
            ob.scale=(size,)*3
        for i,(rim, label, anchor) in enumerate(self.voices):
            dt=t-(REFRAIN+3.82+i*.74)
            f=ease(0,.55,dt)
            basis=self.cam.rotation_euler.to_matrix()
            p=anchor+Vector((.39*math.sin(dt*.63+i),0,.24*dt))
            rim.hide_render=label.hide_render=f<.01
            rim.location=p
            label.location=p+basis@Vector((0,0,.017))
            rim.rotation_euler=label.rotation_euler=self.cam.rotation_euler
            rim.scale=(.75+.25*f,)*3
            rim.data.materials[0].node_tree.nodes["Emission"].inputs["Strength"].default_value=2.1*f
            label.data.materials[0].node_tree.nodes["Emission"].inputs["Strength"].default_value=2.7*f


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start",type=int,default=0)
    parser.add_argument("--end",type=int,default=COUNT-1)
    parser.add_argument("--at",type=int,nargs="+")
    parser.add_argument("--width",type=int,default=1920)
    parser.add_argument("--samples",type=int,default=12)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--resume",action="store_true",help="Skip existing completed PNG frames")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    frames=args.at or range(args.start,args.end+1)
    if any(n<0 or n>=COUNT for n in frames):
        parser.error("Sample frames must be in [0, 1799]")
    output=args.out.resolve()
    output.mkdir(parents=True,exist_ok=True)
    scene=None
    start=time.monotonic()
    for index in frames:
        destination = output / f"{index:04d}.png"
        if args.resume and destination.exists():
            continue
        number=1+int(index/FPS>=SEEDBED)+int(index/FPS>=REFRAIN)
        if scene is None or scene.number!=number:
            scene=Shot(number,args.width,args.samples)
        scene.pose(index)
        temporary = destination.with_name(f".{destination.stem}.tmp.png")
        scene.scene.render.filepath = str(temporary)
        bpy.ops.render.render(write_still=True)
        temporary.replace(destination)
        print(f"FRAME {index:04d} ELAPSED {time.monotonic()-start:.2f}",flush=True)


if __name__=="__main__":
    main()
