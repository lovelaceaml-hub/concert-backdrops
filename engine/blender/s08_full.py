"""Song 8 enhanced full film. All picture frames are rendered from the summit scene."""

import argparse
import bisect
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s08_sample as sample
from p3d import brand

kit = sample.kit
FPS = 60
CONCERT_SECONDS = 209.0841
FRAMES = math.ceil((CONCERT_SECONDS + 15) * FPS)
PASTEL_SETTLED = CONCERT_SECONDS
CLIMAX = 194.76
CREAM = "#FFF2DE"
# Continuous, eased arc, with close passes aimed at the living crown.
CAMERA = (
    (0, (-7.8, -23, 8), (-3.6, 0.2, 4.1), 42),
    (15, (-5.4, -17, 5.5), (-3.3, 0.2, 4.1), 40),
    (29, (-4.3, -6.5, 3.5), (-1.4, 0.3, 3.6), 47),
    (42, (-1.1, -5.1, 4.2), (-0.4, 0.5, 4.3), 46),
    (56, (3.4, -9.0, 5.2), (0.0, 0.3, 4.1), 41),
    (70, (5.8, -15, 6.7), (-0.7, 0.4, 4.4), 42),
    (87, (8.4, -19, 9.4), (0.0, 0.4, 5.3), 37),
    (101, (5.7, -12.4, 6.9), (-1.55, 0.4, 4.4), 43),
    (115, (3.8, -6.8, 5.3), (0.8, 0.2, 4.5), 48),
    (133, (-0.6, -6.0, 5.9), (-0.0, 0.6, 4.4), 46),
    (151, (-7.0, -12.0, 7.4), (-0.4, 0.3, 4.4), 41),
    (176, (-5.7, -16.0, 7.4), (-0.65, 0.2, 4.5), 40),
    (194.76, (-2.5, -25.6, 10.4), (0, 0.5, 5.4), 37),
    (203, (-1.1, -30.0, 12.2), (-2.8, 0.9, 5.9), 37),
    (224.3, (1.1, -32.5, 12.9), (-8.1, 1.1, 7.2), 37),
)
EXPRESSIONS = (
    ("Encouragement", 16.34, 21.70, 28.72, "Sincere support in hard times", "#A768FF"),
    ("Compliment", 69.86, 75.22, 81.73, "Recognize someone’s effort and growth", "#637AFF"),
    ("Gratitude", 101.04, 106.56, 113.28, "Notice and thank everyday kindness", "#FFAF4C"),
)


def step(t, on, off):
    return sample.smooth((t - on) / (off - on))


def cubic(a, b, c, d, x):
    return b + 0.5*x*(c-a + x*(2*a-5*b+4*c-d + x*(3*(b-c)+d-a)))


def camera_at(t):
    j = min(len(CAMERA)-2, max(0, bisect.bisect_right([r[0] for r in CAMERA], t)-1))
    rows = [CAMERA[max(0, j-1)], CAMERA[j], CAMERA[j+1], CAMERA[min(len(CAMERA)-1, j+2)]]
    u = max(0, min(1, (t - rows[1][0])/(rows[2][0]-rows[1][0])))
    loc, look = (cubic(*(Vector(r[column]) for r in rows), u) for column in (1, 2))
    # Hold clear sky beside the closest branches during the phrase and the card.
    close_pocket = sample.envelope(t, 23.4, 40.2, 6.0)
    thanks_pocket = sample.envelope(t, 105.80, 121.3, 4.35)
    card_pocket = step(t, 205.5, 213.0)
    look.x -= 1.1*close_pocket + 2.65*thanks_pocket + 2.8*card_pocket
    return loc, (look-loc).to_track_quat("-Z", "Y"), cubic(*(r[3] for r in rows), u)


def flat_gradient(name, first, second, axis="Y"):
    material = kit.emission(name, first, 0.98)
    nt = material.node_tree
    output = next(n for n in nt.nodes if n.type == "EMISSION")
    coords = nt.nodes.new("ShaderNodeTexCoord")
    separate = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = kit.hex_rgb(first)
    ramp.color_ramp.elements[1].color = kit.hex_rgb(second)
    nt.links.new(coords.outputs["Generated"], separate.inputs[0])
    nt.links.new(separate.outputs[axis], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], output.inputs["Color"])
    return material


def badge(name):
    """Build the official repository emblem out of its vector curves in scene space."""
    root = sample.parent(name)
    colors = brand.LOGO_COLORS
    white = kit.emission("Emblem ivory", "#FFFFFF", 1.06)
    gold = flat_gradient("Emblem gold through orange", colors["orange"], colors["gold"])
    rose = kit.emission("Emblem rose", colors["rose"], 1.02)
    earth = flat_gradient("Emblem Earth gradient", colors["globe_l"], colors["globe_r"], "X")
    parts = []

    def polygon(label, xy, depth, material):
        coords = [Vector((float(x), float(y)-brand.A_YC, depth)) for x, y in xy]
        if (coords[0]-coords[-1]).length < 0.000001:
            coords.pop()
        faces = tessellate_polygon([coords])
        if not faces:
            return
        indices = {tuple(v): i for i, v in enumerate(coords)}
        # Blender 5 returns index triples for tessellate_polygon.
        faces = [tuple(indices[tuple(v)] if isinstance(v, Vector) else int(v) for v in tri) for tri in faces]
        obj = kit.mesh_obj(label, coords, faces, material)
        obj.parent = root
        parts.append(obj)

    def disc(radius):
        return [(brand.GC[0]+radius*math.cos(j*math.tau/160),
                 brand.GC[1]+radius*math.sin(j*math.tau/160)) for j in range(160)]

    left = brand.heart_outline((-0.5, 0), lobes=(True, False))
    polygon("Official right heart", brand.heart_outline((0.5, 0), lobes=(False, True)), 0, rose)
    polygon("Official left heart", left, 0.008, gold)
    obj = sample.outline("Ivory seam", [(x, y-brand.A_YC, 0.007) for x, y in left[1:100]],
                         brand.GAP*0.42, white)
    obj.parent = root
    parts.append(obj)
    polygon("Official globe ring", disc(brand.RG), 0.016, white)
    polygon("Official globe", disc(brand.RD), 0.023, earth)
    polygon("Official polar cap", brand.far_cap_outline(), 0.026, white)
    for line in brand.grid_lines():
        obj = sample.outline("Official globe grid", [(x, y-brand.A_YC, 0.027) for x, y in line["pts"]],
                             line["w"]/2, white)
        obj.parent = root
        parts.append(obj)
    for side in ("branch_l", "branch_r"):
        for poly in brand._branch_polys(side):
            polygon("Official olive twig", poly, 0.037, white)
    return root, parts


def text_group(name, rows):
    root = sample.parent(name)
    objects = []
    for text, y, size, color, font, tracking in rows:
        mat = kit.emission(name+" lettering", color, 0.95 if name == "Pastel concert card" else 1.95)
        nt = mat.node_tree
        mix = nt.nodes.new("ShaderNodeMixShader")
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        glow = next(n for n in nt.nodes if n.type == "EMISSION")
        output = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        nt.links.new(clear.outputs[0], mix.inputs[1])
        nt.links.new(glow.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], output.inputs["Surface"])
        obj = kit.lit_text(text, (0, y, 0), size, mat, font=font, extrude=size*0.016,
                           bevel=0, spacing=tracking, name=text)
        obj.data.resolution_u = 14
        obj.parent = root
        objects.append((obj, mix))
    return root, objects


ROMAN = "cormorant-garamond-latin-600-normal.ttf"
ITALIC = "cormorant-garamond-latin-600-italic.ttf"
SANS = "jost-latin-600-normal.ttf"
BOLD = "outfit-latin-700-normal.ttf"


def reveal_text(group, opacity, frame_swirl=0):
    root, objects = group
    for j, (obj, mix) in enumerate(objects):
        obj.hide_render = opacity < 0.001
        mix.inputs[0].default_value = opacity
        obj.location.z = frame_swirl*(1+j*0.22)


def place(root, camera, rotation, x, y, scale=1, depth=8):
    width = 36 * depth / camera.data.lens
    root.location = camera.location + rotation @ Vector((x*width, y*width, -depth))
    root.rotation_euler = rotation.to_euler()
    root.scale = (scale*width,) * 3


def geography(globe):
    """Map the official equirectangular mask with north up and Greenwich at -Y."""
    mesh = globe.data
    uv = mesh.uv_layers.new(name="Earth latitude and longitude")
    for face in mesh.polygons:
        longitudes = {}
        latitudes = {}
        for index in face.loop_indices:
            vertex = mesh.vertices[mesh.loops[index].vertex_index].co
            radial = math.hypot(vertex.x, vertex.y)
            latitudes[index] = 0.5 + math.atan2(vertex.z, radial) / math.pi
            if radial > 1e-6:
                longitudes[index] = 0.5 + math.atan2(vertex.x, -vertex.y) / math.tau
        crosses_seam = max(longitudes.values()) - min(longitudes.values()) > 0.5
        if crosses_seam:
            longitudes = {i: u + (u < 0.5) for i, u in longitudes.items()}
        pole = sum(longitudes.values()) / len(longitudes)
        for index in face.loop_indices:
            uv.uv[index].vector = (longitudes.get(index, pole), latitudes[index])
    mat = globe.data.materials[0]
    nt = mat.node_tree
    shader = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    coords = next(n for n in nt.nodes if n.type == "TEX_COORD")
    map_node = nt.nodes.new("ShaderNodeTexImage")
    map_node.image = bpy.data.images.load(str(kit.ROOT / "assets/p3d/brand/land_2048.png"))
    map_node.image.colorspace_settings.name = "Non-Color"
    map_node.extension = "REPEAT"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = kit.hex_rgb("#2679AC")
    ramp.color_ramp.elements[1].color = kit.hex_rgb("#B0DD9E")
    nt.links.new(coords.outputs["UV"], map_node.inputs["Vector"])
    nt.links.new(map_node.outputs["Color"], ramp.inputs[0])
    for socket in ("Base Color", "Emission Color"):
        nt.links.new(ramp.outputs[0], shader.inputs[socket])


def build(scene, sync):
    rng = random.Random(8054)
    objects = sample.build(scene, rng, sync["downbeats"], CLIMAX)
    bpy.app.handlers.frame_change_pre.remove(objects.sample_animation)
    for group, *_ in objects.titles:
        for child in group.children:
            child.hide_render = True
    geography(objects.globe)
    cam = objects.camera
    opening_badge, opening_parts = badge("Concert opening emblem")
    corner_badge, corner_parts = badge("Corner emblem")
    ending_badge, ending_parts = badge("Emblem from the summit")
    concert = text_group("Healing Concert title", (
        ("H E A L I N G   C O N C E R T", 0.036, 0.024, "#F6C775", SANS, 1),
        ("The Words of Mother’s Love", -0.017, 0.064, CREAM, ROMAN, 1),
        ("That Bring Peace", -0.063, 0.046, "#FFD9AF", ITALIC, 1),
        ("L A S   V E G A S", -0.106, 0.019, "#F6C775", SANS, 1),
    ))
    song = text_group("Song title", (
        ("Out of Heaven,", 0.036, 0.079, CREAM, ROMAN, 1),
        ("Favor From God", -0.021, 0.066, "#FFD6A4", ITALIC, 1),
    ))
    corner = text_group("Corner title", (
        ("Out of Heaven, Favor From God", 0.008, 0.026, CREAM, ROMAN, 1),
        ("The Words of Mother’s Love That Bring Peace", -0.016, 0.019, CREAM, ITALIC, 1),
    ))
    card = text_group("Pastel concert card", (
        ("H E A L I N G   C O N C E R T", 0.090, 0.020, "#E65671", SANS, 1),
        ("The Words of", 0.036, 0.037, "#244278", BOLD, 1),
        ("Mother’s Love", -0.030, 0.067, "#EC5269", BOLD, 1),
        ("That Bring Peace", -0.083, 0.057, "#3658B7", BOLD, 1),
    ))
    phrases = []
    for name, first, second, third, meaning, accent in EXPRESSIONS:
        entry = next(e for e in sample.stills.EXPRESSIONS if e["label"] == name)
        words = entry["lines"]
        if name == "Gratitude":
            opening_clause, following = words[0].strip("“”").split(". ", 1)
            words = (opening_clause + ".", following, words[-1])
        phrases.extend((
            (first, second, text_group(name, ((name.upper(), 0, 0.047, accent, SANS, 1.18),))),
            (second, third, text_group(name+" phrase", tuple(
                (line.strip("“”"), (0.5*(len(words)-1)-k)*0.030,
                 min(0.046, 1.35/max(len(line), 1)), CREAM, ITALIC, 1)
                for k, line in enumerate(words)))),
            (third, third+5.65, text_group(name+" meaning", ((meaning, 0, 0.037, CREAM, ITALIC, 1),))),
        ))

    sky_nodes = scene.world.node_tree.nodes
    ramp = next(n.color_ramp for n in sky_nodes if n.type == "VALTORGB")
    sky_start = [Vector(e.color) for e in ramp.elements]
    sky_day = [Vector(kit.hex_rgb(c)) for c in ("#E1C5E9", "#EFC7B9", "#FCE0BE", "#A6D8F6", "#70B5EB")]
    rock_lights = []
    for mat in bpy.data.materials:
        if mat.name.startswith("Ridge in violet haze"):
            p = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            val = p.inputs["Emission Color"].default_value
            rock_lights.append((p, Vector(val), p.inputs["Emission Strength"].default_value))
    suns = [o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN"]
    ridges = [o for o in bpy.data.objects if o.name.startswith("Folded distant range")]
    pastel_fill = kit.area((-5.0,-13.0,13.0), (0,0,2), "#FFD3CB", 0, 16,
                          "Pastel light spreading across the summit")
    impact = (16.34, 33.76, 69.86, 87.44, 101.04, 111.00, 132.48, 173.89, CLIMAX)
    bloom_beats = (16.34, 19.50, 22.50, 28.72, 38.06, 52.82, 65.58, 69.86, 70.96,
                   73.08, 76.88, 79.58, 87.44, 101.04, 111.00)
    flower_motion = []
    for j, (obj, _, initial) in enumerate(objects.flowers):
        stem = min(len(bloom_beats)-1, j//20)
        flower_motion.append((obj, bloom_beats[stem]+0.04*(j % 20), initial*0.16,
                              obj.rotation_euler.copy(), rng.random()*math.tau))
    weather = [(rng.uniform(-0.16, 0.16), rng.uniform(-0.12, 0.15),
                rng.uniform(-0.10, 0.12)) for _ in objects.drift]
    downbeats = sync["downbeats"]
    beats = sync["beats"]
    drums = [h for h in sync.get("stem_hits", {}).get("drums", []) if h["strength"] >= 0.37]
    matte = kit.emission("Gold fragment", "#FFDA83", 3)
    flake = kit.uv_sphere("Card glitter source", 1, (0, 0, -90), matte, 6, 4).data
    motes = [(sample.stills.instance(flake, "Title pollen", (0,0,0), 1),
              rng.uniform(-1,1), rng.uniform(-1,1), rng.random(), rng.uniform(0.00045,0.00125))
             for _ in range(125)]

    def set_badge(parts, amount):
        for obj in parts:
            obj.hide_render = amount < 0.001

    def animate(sc, *_):
        t = (sc.frame_current-1)/FPS
        loc, quat, lens = camera_at(t)
        cam.location, cam.rotation_euler, cam.data.lens = loc, quat.to_euler(), lens
        daylight = step(t, 199.1, PASTEL_SETTLED)
        for element, dusk, day in zip(ramp.elements, sky_start, sky_day):
            element.color = dusk.lerp(day, daylight)
        for ridge in ridges:
            ridge.scale.x = 1.0 + 0.42*daylight
        pastel_fill.data.energy = 4300*daylight
        pastel_fill.location.x = -5 + 4*daylight + 0.16*math.sin(0.12*t)
        for index, (node, dusk, strength) in enumerate(rock_lights):
            day = Vector(kit.hex_rgb(("#A490BC", "#C2A5CE", "#D7B8D3", "#E0C3D6", "#F1D0D5")[index % 5]))
            node.inputs["Emission Color"].default_value = dusk.lerp(day, daylight)
            node.inputs["Emission Strength"].default_value = strength+0.43*daylight
        for sun in suns:
            sun.data.energy = (2.8 if sun.name != "Lavender skylight" else 0.67) + daylight*1.0
        close = bisect.bisect_left(beats, t)
        pulse = max((math.exp(-((t-x)/0.105)**2)
                     for x in beats[max(0,close-2):close+2]), default=0)
        lift = max(math.exp(-((t-x)/2.25)**2)*(0.47+0.53*(x/CLIMAX)) for x in impact)
        percussion = max((h["strength"]*math.exp(-((t-h["time"])/0.13)**2)
                          for h in drums if abs(h["time"]-t)<0.7), default=0)
        warmed = step(t, 14.0, 28.72)
        climax = math.exp(-((t-CLIMAX)/4.2)**2)
        objects.key.data.energy = 315 + 690*warmed + 86*pulse + 145*percussion + 850*lift + 680*climax

        for obj, cue, bud, base, phase in flower_motion:
            opening = step(t, cue, cue+2.1)
            s = bud+(1-bud)*opening
            obj.scale = (s,) * 3
            obj.rotation_euler = (base.x + 0.025*math.sin(0.57*t+phase), base.y,
                                  base.z + 0.038*math.sin(0.42*t+phase))
        for obj, phase, x, y, size in objects.rain:
            u = (phase+t*(0.103+phase*0.038)) % 1.0
            z = 13.9-10.4*u
            spread = 0.34+(1-u)*0.72
            obj.location = (0.25+x*spread+0.10*(z-5)+0.14*math.sin(t*0.76+phase*9),
                            0.23+y*spread+0.05*math.cos(t*0.51+phase*14), z)
            intensity = (0.15+0.50*warmed+0.69*lift+0.30*climax)*(1-0.69*daylight)
            s = size*intensity*sample.envelope(u,0,1,0.16)
            obj.scale = (s,s,s*(3+phase*4))
            obj.rotation_euler.y = 0.12

        for (obj,x,y,z,size,angle),(vx,vy,vz) in zip(objects.drift,weather):
            drift = Vector((x+vx*t+1.7*math.sin(t*0.145+angle),
                            y+vy*t+1.6*math.cos(t*0.13+angle),
                            z+vz*t+0.66*math.sin(t*0.24+angle)))
            # Fade through the ends of each flight as the particle is reseeded in depth.
            drift.x = (drift.x+10)%20-10
            drift.y = (drift.y+7)%26-7
            drift.z = (drift.z+0.7)%13-0.7
            edge = sample.envelope(drift.x,-10,10,1.6)*sample.envelope(drift.y,-7,19,2)
            edge *= sample.envelope(drift.z,-0.7,12.3,1.3)
            obj.location = drift
            s = size*(0.50+0.64*lift+0.31*climax)*(0.80+0.20*math.cos(1.3*t+angle))*edge
            obj.scale = (s,) * 3
            obj.rotation_euler = (angle+t*(0.15+vx), angle-t*(0.17+vy), angle+t*(0.22+vz))

        rise = step(t,187.56,CLIMAX)
        lock = step(t,196.08,204.9)
        center = Vector((0.85+0.85*rise,0.75+0.45*rise,5.3+2.45*rise))
        card_pos = loc+quat @ Vector((0,0.155*(36*8/lens),-8))
        merge = center.lerp(card_pos,lock)
        size = 0.85+0.26*rise
        for dot, dest, radius, phase in objects.hearts:
            angle = t*0.52+phase*math.tau
            source = Vector((1.9*math.cos(angle),0.6*math.sin(angle*1.2),0.65*math.sin(angle)))
            dot.location = center+source.lerp(dest, rise)
            s = radius*rise*(1-lock)*(0.75+0.25*math.sin(angle*3)**2)
            dot.scale = (s,) * 3
        objects.globe.location = merge
        objects.globe.rotation_euler.z = t*0.225
        objects.globe.scale = (size*rise*(1-lock),) * 3
        objects.globe.hide_render = rise*(1-lock)<0.001
        set_badge(ending_parts, lock)
        ending_badge.location = merge - quat @ Vector((brand.GC[0], brand.GC[1]-brand.A_YC,0))*0.58*lock
        ending_badge.rotation_euler = quat.to_euler()
        ending_badge.scale = (lock*(0.56+0.08*daylight),) * 3

        for j,(bubble,mat) in enumerate(objects.bubbles):
            local = (t-(85.75 if t<190 else CLIMAX)-j*1.48-1.2)
            a = sample.envelope(local,0,11,1.05)
            bubble.location = (0.85+j*0.90+0.24*local, 0.6+0.35*local,2.8+j*0.35+0.085*local)
            bubble.rotation_euler = quat.to_euler()
            bubble.scale = (0.64*a,) * 3
            sample.emission_strength(mat, 2.1*a)

        title1 = 1-step(t,5.93,7.01)
        title2 = sample.envelope(t,6.58,14.6,0.88)
        card_up = step(t,202.22,208.1)
        for group, amount, h in ((concert,title1,-0.012),(song,title2,0.004),(card,card_up,-0.058)):
            place(group[0],cam,quat,0,h,0.99+0.01*amount)
            reveal_text(group,amount,(1-amount)*0.15)
        set_badge(opening_parts,title1)
        place(opening_badge,cam,quat,0,0.143,0.043*title1)
        show_corner = max(sample.envelope(t,start,start+8.5,0.8) for start in (41.0, 129.0, 161.0))
        set_badge(corner_parts,show_corner)
        place(corner_badge,cam,quat,-0.399,-0.192,0.053*show_corner)
        place(corner[0],cam,quat,-0.221,-0.190)
        reveal_text(corner,show_corner)
        for start, end, group in phrases:
            a = sample.envelope(t,start,end,0.58)
            place(group[0],cam,quat,-0.262,0.107,0.98+0.02*a,7)
            reveal_text(group,a,(1-a)*0.16)
        sparkle = max(sample.envelope(t,5.7,8.3,0.5), sample.envelope(t,13.2,15.4,0.6))
        for obj,x,y,phase,r in motes:
            width=288/lens
            obj.location=loc+quat@Vector((x*width*(.28+.14*phase), (y*.105+.035)*width,-8+phase*.18))
            obj.scale=(width*r*sparkle,) * 3

    # Run the handler directly at representative times so preflight errors fail the process.
    initial = scene.frame_current
    for at in (0, 24, 72, 109, 195, 213, 223):
        scene.frame_set(at * FPS + 1)
        animate(scene)
    scene.frame_set(initial)
    bpy.app.handlers.frame_change_pre.append(animate)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--start",type=int,default=0)
    parser.add_argument("--stop",type=int,default=FRAMES)
    parser.add_argument("--samples",type=int,default=1)
    parser.add_argument("--engine",choices=("cycles","eevee"),default="cycles")
    parser.add_argument("--scale",type=float,default=1)
    parser.add_argument("--check-seconds",type=float,nargs="+")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not 0 <= args.start < args.stop <= FRAMES:
        parser.error("invalid frame range")
    sync=json.loads(args.sync.read_text())
    args.out.mkdir(parents=True,exist_ok=True)
    sc=kit.reset()
    kit.render_setup(sc,round(1920*args.scale),round(1080*args.scale),args.samples,bounces=2)
    sc.render.fps=FPS
    sc.render.use_persistent_data=True
    sc.render.image_settings.file_format="JPEG"
    sc.render.image_settings.color_mode="RGB"
    sc.render.image_settings.quality=98
    sc.cycles.use_light_tree=False
    sc.cycles.diffuse_bounces=1
    sc.cycles.denoising_use_gpu=False
    sc.cycles.denoising_prefilter="FAST"
    sc.cycles.denoising_quality="FAST"
    sc.cycles.denoising_input_passes="RGB_ALBEDO"
    build(sc,sync)
    for mat in bpy.data.materials:
        mat.cycles.emission_sampling="NONE"
    if args.engine=="eevee":
        sc.render.engine="BLENDER_EEVEE"
        sc.eevee.taa_render_samples=args.samples
    if args.check_seconds is not None:
        for second in args.check_seconds:
            sc.frame_set(round(second*FPS)+1)
            sc.render.filepath=str(args.out/f"check-{second:g}.jpg")
            bpy.ops.render.render(write_still=True)
    else:
        sc.frame_start, sc.frame_end=args.start+1,args.stop
        sc.render.filepath=str(args.out/"frame-")
        bpy.ops.render.render(animation=True)


if __name__=="__main__":
    main()
