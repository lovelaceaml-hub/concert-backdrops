"""Song 3, I Reminisce About Your Love: "Where Her Love Reaches" in real 3D (Blender, Cycles).

Three design stills (1920x1080):
  1  deep night, one cottage window lit on a misty lane; Apology as lit words standing in the mist
  2  chorus 1 from above the rooftops: every window aglow, carnations, petals drifting, the light spreading
     over the valley to the far hills; Gratitude lit above the town
  3  just before the ending: the Earth of warm windows held in a heart of light, the nine colours circling

Run:  blender -b -P engine/blender/s03_stills.py -- --still 1 --out out.png [--scale 0.5 --samples 32]
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit  # noqa: E402

NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
CREAM = "#FFF4E4"
WINDOW = "#FFE2B0"


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--still", type=int, default=1)
    p.add_argument("--out", default="still.png")
    p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--samples", type=int, default=128)
    return p.parse_args(a)


# ------------------------------------------------------------------------------------------------ town
def ground(size=400):
    g = kit.principled("grass", "#1E2A22", 0.95, noise=0.4, noise_scale=0.6, bump=0.3, bump_scale=30)
    kit.mesh_obj("ground", [(-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)],
                 [(0, 1, 2, 3)], g)
    lane = kit.bpy.data.materials.new("cobbles")
    lane.use_nodes = True
    nt = lane.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = kit.hex_rgb("#5C5660")
    b.inputs["Roughness"].default_value = 0.55
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 3.2
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.6
    bp.inputs["Distance"].default_value = 0.05
    nt.links.new(vor.outputs["Distance"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    # dew: the cobbles are slightly wet, so the windows reflect in them
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["From Min"].default_value = 0.0
    rr.inputs["From Max"].default_value = 0.12
    rr.inputs["To Min"].default_value = 0.85
    rr.inputs["To Max"].default_value = 0.22
    nt.links.new(vor.outputs["Distance"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    ob = kit.box("lane", (5.0, 160, 0.06), (0, 40, 0.03), lane)
    return ob


def hills(rng, lit_frac=0.0, z0=0.0):
    """Rolling hills behind the town, dotted with the windows of other towns."""
    hm = kit.principled("hill", "#1A1C34", 0.95, noise=0.3, noise_scale=0.05)
    verts, faces = [], []
    nx, ny = 120, 40
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = (i / nx - 0.5) * 900
            y = 140 + j / ny * 420
            h = (noise.noise(Vector((x * 0.006, y * 0.006, 0.3))) * 0.5 + 0.5) * 70 * (j / ny) ** 0.7
            h += (8 + 12 * math.sin(x * 0.01 + 1.3)) * (j / ny) - 1.0
            verts.append((x, y, h + z0))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    ob = kit.mesh_obj("hills", verts, faces, hm, smooth=True)
    lights = []
    if lit_frac > 0:
        wm = kit.emission("far_windows", WINDOW, 40.0)
        dot = kit.uv_sphere("dot", 0.35, (0, 0, -50), wm, 6, 4)
        # clusters: villages on the hills
        for c in range(40):
            vi = rng.randrange(len(verts) // 8, len(verts) * 2 // 3)
            cx, cy, cz = verts[vi]
            if cy < 180 or abs(cx) > 380:
                continue
            for k in range(int(rng.uniform(25, 80) * lit_frac)):
                px, py = cx + rng.gauss(0, 9), cy + rng.gauss(0, 6)
                pz = cz + rng.uniform(0.3, 1.6)
                d = dot.copy()
                d.location = (px, py, pz)
                s = rng.uniform(0.6, 1.4)
                d.scale = (s, s, s)
                kit.link(d)
                lights.append(d)
    return ob, lights


def street(rng, m, lit_all=False, first=None, n_pairs=8, spacing=9.5, start=6.0):
    """Cottages on both sides of the lane (lane along +Y). first: (side, k) of the one lit house."""
    lamps = []
    houses = []
    for k in range(n_pairs):
        for side in (-1, 1):
            y = start + k * spacing + rng.uniform(-1.2, 1.2) + (side > 0) * spacing * 0.45
            w = rng.uniform(5.2, 6.8)
            d = rng.uniform(4.8, 5.6)
            h = rng.choice([3.2, 5.6, 5.9])
            x = side * (2.5 + 2.2 + d / 2 + rng.uniform(0, 0.6))
            rot = math.radians(-90 if side > 0 else 90)
            on = lit_all or (first is not None and (side, k) == first)
            lit = (0, 1, 2, 3) if on else ()
            if lit_all and rng.random() < 0.12:
                lit = (0,)
            g, l = house(m, x, y, w, d, h, rng.uniform(1.8, 2.6), rot, rng, lit, f"h{side}{k}")
            lamps += l
            houses.append((side, k, x, y, h))
    return houses, lamps


def house(m, x, y, w, d, h, roof_h, rot, rng, lit, name):
    # houses are built facing -Y; here they face the lane, so swap width/depth along the street
    return kit.house(m, x, y, w, d, h, roof_h, rot, rng, lit, name)


def fence_and_lamps(rng, n=8, spacing=9.5, lit=True):
    iron = kit.principled("iron", "#1B1A22", 0.4, metal=0.8)
    glass = kit.emission("lantern", "#FFD9A0", 14.0 if lit else 0.2)
    out = []
    for k in range(n):
        for side in (-1, 1):
            if (k + (side > 0)) % 2:
                continue
            x = side * 3.2
            y = 9 + k * spacing
            kit.box("post", (0.12, 0.12, 3.4), (x, y, 1.7), iron, bevel=0.02)
            kit.box("arm", (0.5 * 1, 0.07, 0.07), (x - side * 0.2, y, 3.4), iron)
            kit.box("lant", (0.28, 0.28, 0.42), (x - side * 0.42, y, 3.15), glass, bevel=0.03)
            kit.box("cap", (0.36, 0.36, 0.08), (x - side * 0.42, y, 3.4), iron)
            if lit:
                out.append(kit.point((x - side * 0.42, y, 3.1), "#FFC98A", 90, 0.15))
    return out


def trees(rng, m, n=24, region=((-40, 40), (0, 110)), avoid=10.0):
    bark = kit.principled("bark", "#2A2020", 0.9, bump=0.4)
    leaves = [kit.principled("foliage_a", "#24402E", 0.8, sss=0.15, noise=0.3, noise_scale=4, bump=0.5),
              kit.principled("foliage_b", "#2F4A36", 0.8, sss=0.15, noise=0.3, noise_scale=4, bump=0.5)]
    for i in range(n):
        x = rng.uniform(*region[0])
        if abs(x) < avoid:
            x = math.copysign(avoid + rng.uniform(0, 6), x if x else 1)
        y = rng.uniform(*region[1])
        hgt = rng.uniform(5, 9)
        kit.box("trunk", (0.35, 0.35, hgt * 0.5), (x, y, hgt * 0.25), bark)
        for c in range(5):
            r = rng.uniform(1.4, 2.4)
            s = kit.uv_sphere("crown", r, (x + rng.uniform(-1, 1), y + rng.uniform(-1, 1),
                                           hgt * 0.55 + rng.uniform(0, hgt * 0.4)), rng.choice(leaves), 14, 8)
            dm = s.modifiers.new("disp", "DISPLACE")
            tx = kit.bpy.data.textures.new("lumpy", "CLOUDS")
            tx.noise_scale = 0.6
            dm.texture = tx
            dm.strength = 0.6


def lit_words(label, lines, color, loc, cam_loc, size, line_size=None, glow=4.5, gap=None):
    """The expression as lit letters standing in the scene: the label large in its colour, its words below."""
    lab_m = kit.glow_glass("w_" + label, color, glow, 1.8)
    line_m = kit.glow_glass("w_lines_" + label, CREAM, glow * 0.75, 1.6)
    obs = []
    t = kit.lit_text(label, loc, size, lab_m, font="jost-latin-500-normal.ttf", extrude=size * 0.06,
                     bevel=size * 0.012, spacing=1.05, name="label")
    kit.face_camera(t, cam_loc)
    obs.append(t)
    ls = line_size or size * 0.36
    gap = gap or size * 0.95
    for i, ln in enumerate(lines):
        p = (loc[0], loc[1], loc[2] - gap - i * ls * 1.25)
        o = kit.lit_text(ln, p, ls, line_m, font="cormorant-garamond-latin-500-italic.ttf", extrude=ls * 0.05,
                         bevel=ls * 0.01, name="line")
        kit.face_camera(o, cam_loc)
        obs.append(o)
    # the words light the mist and the street around them
    kit.point((loc[0], loc[1] - 0.5, loc[2] - gap * 0.5), color, 220 * size, size * 1.2)
    return obs


def drift(rng, center, spread, n, glow=0.0):
    mats = [kit.principled("drift_coral", "#F7686F", 0.4, sss=0.4, emit="#F7686F", emit_strength=glow),
            kit.principled("drift_rose", "#F4A7B9", 0.4, sss=0.4, emit="#F4A7B9", emit_strength=glow),
            kit.principled("drift_cream", "#FFF4E4", 0.4, sss=0.4, emit="#FFE2B0", emit_strength=glow),
            kit.principled("drift_leaf", "#7CC47F", 0.5, sss=0.3, emit="#7CC47F", emit_strength=glow * 0.5)]
    return kit.scatter_petals(n, center, spread, mats, rng, size=(0.12, 0.22))


# ------------------------------------------------------------------------------------------------ stills
def still_1(sc):
    rng = random.Random(31)
    kit.night_sky(sc, top="#0E0E2C", mid="#24224E", horizon="#3A3466", strength=0.55, stars=1.0)
    kit.sun((0.4, 0.8, -0.5), "#7E86D0", 0.4, 1.0)
    m = kit.HouseMats()
    ground()
    houses, lamps = street(rng, m, first=(-1, 1))
    fence_and_lamps(rng, lit=False)
    trees(rng, m, 18, ((-45, 45), (20, 120)), 14)
    hills(random.Random(5), 0.0)
    kit.mist_volume("mist", (120, 220, 18), (0, 80, 9), 0.018, (0.78, 0.76, 0.92, 1))
    lit = [h for h in houses if (h[0], h[1]) == (-1, 1)][0]
    cam = (1.6, lit[3] - 14.0, 1.7)
    tgt = (-1.5, lit[3] + 6.0, 2.6)
    kit.camera(cam, tgt, lens=32, fstop=2.4,
               focus=(Vector((lit[2] + 2.8, lit[3], 1.6)) - Vector(cam)).length)
    lit_words("Apology", ["“I’m sorry.", "It must have been hard on you.”"], "#F6CE46",
              (1.2, lit[3] + 14.0, 5.4), cam, 1.6)
    # a few petals already stirring from the lit window box
    drift(rng, (lit[2] + 3.4, lit[3], 1.8), (1.2, 2.5, 0.8), 14, 0.15)


def still_2(sc):
    rng = random.Random(32)
    kit.night_sky(sc, top="#14143A", mid="#2E2A5C", horizon="#F0B49A", strength=0.7, stars=0.9)
    kit.sun((0.2, 0.9, -0.35), "#C9A0B8", 0.25, 2.0)
    m = kit.HouseMats()
    ground()
    houses, lamps = street(rng, m, lit_all=True, n_pairs=9)
    for l in lamps:
        l.data.energy *= 1.6
    fence_and_lamps(rng, n=9)
    trees(rng, m, 22, ((-50, 50), (10, 120)), 15)
    hills(random.Random(6), 1.0)
    kit.mist_volume("mist", (160, 300, 14), (0, 120, 7), 0.006, (0.95, 0.82, 0.8, 1))
    cam = (-2.0, -8.0, 11.5)
    tgt = (1.0, 60.0, 8.0)
    kit.camera(cam, tgt, lens=28, fstop=4.0, focus=38.0)
    lit_words("Gratitude", ["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"],
              "#F2B25E", (0.0, 62.0, 27.5), cam, 5.2)
    drift(rng, (0, 26, 7), (9, 22, 5), 380, 0.6)


def globe_mats():
    mat = kit.bpy.data.materials.new("earth")
    mat.use_nodes = True
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    out = nt.nodes["Material Output"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.9
    nz.inputs["Detail"].default_value = 6
    nz.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    land = nt.nodes.new("ShaderNodeMapRange")
    land.inputs["From Min"].default_value = 0.5
    land.inputs["From Max"].default_value = 0.53
    land.clamp = True
    nt.links.new(nz.outputs["Fac"], land.inputs["Value"])
    col = nt.nodes.new("ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs["A"].default_value = kit.hex_rgb("#1E2C78")
    col.inputs["B"].default_value = kit.hex_rgb("#241C2C")
    nt.links.new(land.outputs["Result"], col.inputs["Factor"])
    nt.links.new(col.outputs["Result"], b.inputs["Base Color"])
    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.25
    rough.inputs["To Max"].default_value = 0.85
    nt.links.new(land.outputs["Result"], rough.inputs["Value"])
    nt.links.new(rough.outputs["Result"], b.inputs["Roughness"])
    # warm windows: small bright cells on the land only
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 90
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    dots = nt.nodes.new("ShaderNodeMapRange")
    dots.inputs["From Min"].default_value = 0.07
    dots.inputs["From Max"].default_value = 0.0
    dots.clamp = True
    nt.links.new(vor.outputs["Distance"], dots.inputs["Value"])
    nz2 = nt.nodes.new("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 5
    nt.links.new(tc.outputs["Object"], nz2.inputs["Vector"])
    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(dots.outputs["Result"], m1.inputs[0])
    nt.links.new(land.outputs["Result"], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(nz2.outputs["Fac"], m2.inputs[1])
    m3 = nt.nodes.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    m3.inputs[1].default_value = 220.0
    nt.links.new(m2.outputs["Value"], m3.inputs[0])
    b.inputs["Emission Color"].default_value = kit.hex_rgb(WINDOW)
    nt.links.new(m3.outputs["Value"], b.inputs["Emission Strength"])
    atm = kit.bpy.data.materials.new("atmosphere")
    atm.use_nodes = True
    an = atm.node_tree
    for n in list(an.nodes):
        an.nodes.remove(n)
    ao = an.nodes.new("ShaderNodeOutputMaterial")
    lw = an.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.12
    pw = an.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 3.0
    an.links.new(lw.outputs["Facing"], pw.inputs[0])
    em = an.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = kit.hex_rgb("#F0B49A")
    mul = an.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 3.5
    an.links.new(pw.outputs["Value"], mul.inputs[0])
    an.links.new(mul.outputs["Value"], em.inputs["Strength"])
    tr = an.nodes.new("ShaderNodeBsdfTransparent")
    add = an.nodes.new("ShaderNodeAddShader")
    an.links.new(em.outputs["Emission"], add.inputs[0])
    an.links.new(tr.outputs["BSDF"], add.inputs[1])
    an.links.new(add.outputs["Shader"], ao.inputs["Surface"])
    return mat, atm


def heart_curve(name, scale, loc, mat, depth=0.06, tilt=0.0):
    cu = kit.bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = depth
    cu.bevel_resolution = 4
    sp = cu.splines.new("POLY")
    pts = []
    for i in range(240):
        t = 2 * math.pi * i / 240
        x = 16 * math.sin(t) ** 3
        z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        y = 0.6 * math.sin(3 * t + tilt)
        pts.append((x * scale, y * scale, z * scale))
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    sp.use_cyclic_u = True
    ob = kit.link(kit.bpy.data.objects.new(name, cu))
    ob.data.materials.append(mat)
    ob.location = loc
    return ob


def still_3(sc):
    rng = random.Random(33)
    kit.night_sky(sc, top="#0E0E2C", mid="#1C1C48", horizon="#3A3466", strength=0.5, stars=1.2)
    earth, atm = globe_mats()
    R = 6.0
    g = kit.uv_sphere("earth", R, (0, 0, 0), earth, 96, 48)
    g.rotation_euler = (0.4, 0.2, 1.1)
    kit.uv_sphere("atmo", R * 1.035, (0, 0, 0), atm, 96, 48)
    # the heart of light holding the globe: several glowing strands, slightly different, like ribbons
    for i, (col, sc_, dp, st) in enumerate([(CREAM, 0.62, 0.07, 7.0), ("#FFE2B0", 0.635, 0.035, 5.0),
                                            ("#F4A7B9", 0.605, 0.03, 4.0), ("#F7686F", 0.65, 0.022, 3.5)]):
        h = heart_curve(f"heart{i}", sc_, (0, 0.4 - i * 0.25, -1.2), kit.glow_glass(f"heart_m{i}", col, st, 1.5),
                        dp, tilt=i * 0.9)
    # the nine expression lights circling
    for k, col in enumerate(NINE):
        a = 2 * math.pi * k / 9 + 0.3
        p = (math.cos(a) * 12.5, math.sin(a) * 4.0 + 1.0, math.sin(a) * 3.2 + 0.6)
        kit.uv_sphere(f"orb{k}", 0.38, p, kit.emission(f"orb_m{k}", col, 12.0), 24, 12)
        kit.point(p, col, 160, 0.4)
        # a short trail of light behind each orb
        for j in range(1, 14):
            b = a - j * 0.028
            q = (math.cos(b) * 12.5, math.sin(b) * 4.0 + 1.0, math.sin(b) * 3.2 + 0.6)
            kit.uv_sphere(f"trail{k}_{j}", 0.38 * (1 - j / 15), q,
                          kit.emission(f"trail_m{k}_{j}", col, 9.0 * (1 - j / 14)), 10, 6)
    # carnations at the foot of the heart and petals in the air
    fl = [kit.principled("carn_c", "#F7686F", 0.45, sss=0.35), kit.principled("carn_r", "#F4A7B9", 0.45, sss=0.35),
          kit.principled("carn_w", "#FFF4E4", 0.45, sss=0.35)]
    for i in range(11):
        a = -math.pi / 2 + (i - 5) * 0.17
        kit.carnation((math.cos(a) * 1.2, -3.6 + rng.uniform(-0.3, 0.3), -9.0 + abs(i - 5) * 0.32),
                      rng.uniform(2.0, 2.6), fl, rng)
    drift(rng, (0, -2, 0), (16, 6, 9), 260, 0.8)
    kit.point((0, -10, 4), "#FFE2B0", 2500, 3)
    kit.area((-14, -12, 10), (0, 0, 0), "#C9B7F0", 1800, 10)
    kit.mist_volume("haze", (80, 60, 50), (0, 10, 0), 0.006, (0.85, 0.8, 0.95, 1))
    kit.camera((0.0, -46.0, 1.0), (0, 0, -1.6), lens=50, fstop=5.6, focus=44.0)


def main():
    a = args()
    sc = kit.reset()
    kit.render_setup(sc, int(1920 * a.scale), int(1080 * a.scale), a.samples)
    {1: still_1, 2: still_2, 3: still_3}[a.still](sc)
    sc.render.filepath = str(Path(a.out).resolve())
    bpy.ops.render.render(write_still=True)
    print("WROTE", sc.render.filepath)


main()
