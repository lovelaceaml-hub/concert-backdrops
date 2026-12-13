"""Song 3, I Reminisce About Your Love: "The Keepsake Table" in real 3D (Blender, Cycles).

Close and intimate (concert bible section 0, "Nine different worlds"): a lamp-lit table of keepsakes seen up close,
letters and pressed flowers; letters unfold and fold into paper carnations and birds; memories glow in the
lamplight. Signature motion: paper folding and unfolding. Expressions are lit letters standing in the scene.

Three design stills (1920x1080):
  1  the lamp lights the table: a bundle of old letters, a pressed carnation in an open book; one letter has
     unfolded and Apology rises from it as lit letters
  2  chorus 1: letters lift and fold into paper carnations and paper birds rising through the lamplight;
     Gratitude glows above the table
  3  the climax: a heart folded from a glowing letter, paper birds in the nine colours circling it, paper
     carnations heaped round it on the table

Run:  blender -b -P engine/blender/s03_stills.py -- --still 1 --out out.png [--scale 0.5 --samples 32]
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit  # noqa: E402

NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#8C9FEA"]
CREAM = "#FFF4E4"


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--still", type=int, default=1)
    p.add_argument("--out", default="still.png")
    p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--samples", type=int, default=128)
    return p.parse_args(a)


# ------------------------------------------------------------------------------------------------ the room
def room(sc, lamp_power=60.0, air=0.25):
    kit.night_sky(sc, top="#0C0B1E", mid="#141228", horizon="#1E1830", strength=0.35, stars=0.0)
    wood = bpy.data.materials.new("table_wood")
    wood.use_nodes = True
    nt = wood.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 9.0, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "RINGS"
    wv.inputs["Scale"].default_value = 3.0
    wv.inputs["Distortion"].default_value = 6.0
    wv.inputs["Detail"].default_value = 4.0
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = kit.hex_rgb("#3A2418")
    ramp.color_ramp.elements[1].color = kit.hex_rgb("#6B4428")
    nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.32
    b.inputs["Coat Weight"].default_value = 0.35
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.08
    nt.links.new(wv.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    kit.box("table", (2.4, 1.4, 0.05), (0, 0.2, -0.025), wood, bevel=0.01)
    # the room far behind: dark wall with a few warm out-of-focus lights (a shelf of candles)
    wall = kit.principled("wall", "#2A2236", 0.9, noise=0.2, noise_scale=2)
    kit.box("wall", (8, 0.1, 4), (0, 2.6, 1.0), wall)
    for i in range(7):
        kit.uv_sphere("bokeh", 0.025, (-1.4 + i * 0.47 + random.Random(i).uniform(-0.1, 0.1), 2.45,
                                         0.55 + random.Random(i + 9).uniform(-0.1, 0.3)),
                      kit.emission(f"bk{i}", "#FFC98A", 25), 12, 6)
    # the lamp: brass base and stem, a fabric shade glowing from inside
    brass = kit.principled("brass", "#B8894A", 0.28, metal=1.0)
    kit.lathe("lamp_base", [(0.0, 0.0), (0.11, 0.0), (0.115, 0.012), (0.08, 0.03), (0.03, 0.05), (0.018, 0.07),
                            (0.0, 0.07)], (0.55, 0.65, 0), brass)
    kit.lathe("lamp_stem", [(0.0, 0.07), (0.012, 0.07), (0.012, 0.42), (0.0, 0.42)], (0.55, 0.65, 0), brass)
    shade = bpy.data.materials.new("shade")
    shade.use_nodes = True
    sn = shade.node_tree
    sb = sn.nodes["Principled BSDF"]
    sb.inputs["Base Color"].default_value = kit.hex_rgb("#F2DDB8")
    sb.inputs["Roughness"].default_value = 0.9
    sb.inputs["Transmission Weight"].default_value = 0.6
    sb.inputs["Emission Color"].default_value = kit.hex_rgb("#FFD39A")
    sb.inputs["Emission Strength"].default_value = 3.0
    kit.lathe("lamp_shade", [(0.09, 0.5), (0.2, 0.34), (0.2015, 0.338), (0.0915, 0.502)], (0.55, 0.65, 0), shade)
    kit.point((0.55, 0.65, 0.40), "#FFC781", lamp_power, 0.03, "bulb")
    kit.uv_sphere("bulb_glass", 0.03, (0.55, 0.65, 0.40), kit.emission("bulb_m", "#FFE2B0", 30), 16, 8)
    # a faint cool fill from the room so the shadows are violet, not black
    kit.area((-1.5, -1.0, 1.4), (0, 0.2, 0), "#8E90D8", 25, 2.0)
    # air in the lamplight (dust and a little haze for the glow)
    air_ob = kit.mist_volume("air", (3, 3, 1.4), (0, 0.4, 0.7), air, (0.95, 0.88, 0.8, 1))
    return dict(brass=brass, shade=shade, bulb=bpy.data.objects["bulb"], air=air_ob)


def dust(rng, center, spread, n, mat=None):
    m = mat or kit.emission("dust", "#FFE2B0", 6)
    dot = kit.uv_sphere("dust0", 0.0018, center, m, 6, 4)
    for i in range(n):
        d = dot.copy()
        d.location = (center[0] + rng.uniform(-1, 1) * spread[0], center[1] + rng.uniform(-1, 1) * spread[1],
                      center[2] + rng.uniform(-1, 1) * spread[2])
        s = rng.uniform(0.5, 1.6)
        d.scale = (s, s, s)
        kit.link(d)


def keepsakes(rng, pm):
    """The things on the table: a ribboned bundle of letters, an open book with a pressed carnation, a cup."""
    pm_old = kit.paper_mat("paper_old", "#E8D3AE")
    env = kit.paper_mat("envelope", "#EADCC2", lines=False)
    for i in range(5):
        kit.sheet(f"bundle{i}", 0.22, 0.13, (-0.55 + rng.uniform(-0.01, 0.01), 0.62 + rng.uniform(-0.01, 0.01),
                                              0.004 + i * 0.006), (0, 0, 0.25 + rng.uniform(-0.06, 0.06)),
                  env if i % 2 else pm_old, curl=0.01, nx=10, ny=8)
    ribbon = kit.principled("ribbon", "#C94F63", 0.45, sss=0.2)
    kit.box("ribbon_a", (0.018, 0.16, 0.036), (-0.55, 0.62, 0.016), ribbon, rot=(0, 0, 0.25))
    kit.box("ribbon_b", (0.25, 0.018, 0.036), (-0.55, 0.62, 0.016), ribbon, rot=(0, 0, 0.25))
    for s in (-1, 1):
        kit.sheet("bow", 0.045, 0.03, (-0.55 + s * 0.025, 0.62, 0.04), (0.3, s * 0.5, 0.25), ribbon, curl=0.25,
                  nx=6, ny=4)
    # open book: page blocks on a cover
    cover = kit.principled("cover", "#5E3A4E", 0.6, bump=0.2)
    kit.box("cover", (0.46, 0.32, 0.006), (-0.12, 0.36, 0.003), cover, rot=(0, 0, -0.12), bevel=0.003)
    for s in (-1, 1):
        for k in range(6):
            kit.sheet(f"page{s}{k}", 0.21, 0.29, (-0.12 + s * 0.112, 0.36, 0.008 + k * 0.0025),
                      (0, s * 0.06, -0.12), pm, curl=0.03, nx=12, ny=10)
    # the pressed carnation on the right page, flattened
    pressed = kit.principled("pressed", "#D9606C", 0.6, sss=0.2)
    pc = kit.paper_carnation((-0.02, 0.37, 0.026), 0.045, pressed, rng, layers=3, per=9)
    pc.scale = (1, 1, 0.15)
    kit.box("pressed_stem", (0.004, 0.11, 0.002), (-0.03, 0.31, 0.025),
            kit.principled("stem", "#6E8F5A", 0.6), rot=(0, 0, 0.3))
    # teacup
    china = kit.principled("china", "#F4EEE6", 0.15, sss=0.1)
    kit.lathe("cup", [(0.0, 0.0), (0.03, 0.0), (0.035, 0.005), (0.045, 0.05), (0.048, 0.07), (0.044, 0.07),
                      (0.041, 0.052), (0.031, 0.008), (0.0, 0.008)], (0.32, 0.72, 0), china)
    kit.lathe("saucer", [(0.0, 0.0), (0.07, 0.003), (0.08, 0.012), (0.075, 0.012), (0.06, 0.006), (0.0, 0.006)],
              (0.32, 0.72, 0), china)
    return dict(pressed=pc)


def lit_words(label, lines, color, loc, cam_loc, size, glow=5.0):
    lab_m = kit.glow_glass("w_" + label, color, glow, 1.8)
    line_m = kit.glow_glass("w_lines_" + label, CREAM, glow * 0.8, 1.6)
    t = kit.lit_text(label, loc, size, lab_m, font="jost-latin-500-normal.ttf", extrude=size * 0.06,
                     bevel=size * 0.012, spacing=1.05, name="label")
    kit.face_camera(t, cam_loc)
    objs = []
    ls = size * 0.36
    for i, ln in enumerate(lines):
        p = (loc[0], loc[1], loc[2] - size * 0.95 - i * ls * 1.25)
        o = kit.lit_text(ln, p, ls, line_m, font="cormorant-garamond-latin-500-italic.ttf", extrude=ls * 0.05,
                         bevel=ls * 0.01, name="line")
        kit.face_camera(o, cam_loc)
        objs.append(o)
    lamp = kit.point((loc[0], loc[1] - 0.05, loc[2] - size * 0.5), color, 8 * size, size * 0.8)
    return [t] + objs, (lab_m, line_m), lamp


# ------------------------------------------------------------------------------------------------ stills
def still_1(sc):
    rng = random.Random(31)
    room(sc, 45)
    pm = kit.paper_mat("paper")
    keepsakes(rng, pm)
    # one letter has unfolded in front of the bundle; its words rise
    glowp = kit.paper_mat("paper_glow", "#F6E8CE", glow=0.6)
    kit.sheet("letter_open", 0.21, 0.28, (-0.38, 0.12, 0.006), (0, 0, 0.18), glowp, curl=0.04, fold=(0.68, 0.5))
    cam = (0.05, -0.75, 0.32)
    lit_words("Apology", ["“I’m sorry.", "It must have been hard on you.”"], "#F6CE46",
              (-0.34, 0.24, 0.27), cam, 0.07)
    dust(rng, (-0.38, 0.14, 0.12), (0.1, 0.08, 0.1), 60, kit.emission("motes", "#FFE7B8", 10))
    dust(rng, (0.2, 0.5, 0.35), (0.6, 0.4, 0.3), 140)
    kit.camera(cam, (-0.3, 0.25, 0.15), lens=50, fstop=2.0,
               focus=(Vector((-0.38, 0.12, 0.05)) - Vector(cam)).length)


def still_2(sc):
    rng = random.Random(32)
    room(sc, 55)
    pm = kit.paper_mat("paper")
    keepsakes(rng, pm)
    paper_t = [kit.paper_mat(f"fold{i}", c, lines=(i % 2 == 0), glow=0.35)
               for i, c in enumerate(["#F6E8CE", "#F8D8D8", "#FBE3C4", "#E9F0DA"])]
    # letters lifting and half folded in the air, paper birds rising through the light
    for i in range(6):
        a = rng.uniform(0, 6.28)
        kit.sheet(f"lift{i}", 0.16, 0.2, (rng.uniform(-0.5, 0.3), rng.uniform(0.1, 0.5), rng.uniform(0.12, 0.3)),
                  (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), a), rng.choice(paper_t), curl=0.08,
                  fold=(0.5, rng.uniform(0.6, 1.6)), nx=12, ny=14)
    for i in range(16):
        p = (rng.uniform(-0.6, 0.6), rng.uniform(0.0, 0.7), rng.uniform(0.2, 0.75))
        kit.crane(f"bird{i}", p, (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 6.28)),
                  rng.uniform(0.035, 0.06), rng.choice(paper_t), flap=rng.uniform(-0.2, 0.8))
    pcm = [kit.paper_mat(f"pc{i}", c, lines=False) for i, c in enumerate(["#F7686F", "#F4A7B9", "#FFF4E4"])]
    for i in range(11):
        kit.paper_carnation((rng.uniform(-0.75, 0.45), rng.uniform(-0.05, 0.55), 0.012),
                            rng.uniform(0.035, 0.05), rng.choice(pcm), rng,
                            rot=(rng.uniform(-0.3, 0.3), 0, rng.uniform(0, 6)))
    for i in range(4):
        kit.paper_carnation((rng.uniform(-0.4, 0.3), rng.uniform(0.15, 0.5), rng.uniform(0.2, 0.5)),
                            0.045, rng.choice(pcm), rng, rot=(rng.uniform(0, 1.0), rng.uniform(0, 1.0), 0))
    cam = (-0.1, -1.05, 0.38)
    lit_words("Gratitude", ["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"],
              "#F2B25E", (-0.05, 0.45, 0.62), cam, 0.11)
    dust(rng, (0, 0.35, 0.4), (0.7, 0.4, 0.35), 260)
    kit.camera(cam, (-0.05, 0.3, 0.33), lens=42, fstop=2.8,
               focus=(Vector((-0.1, 0.25, 0.3)) - Vector(cam)).length)


def still_3(sc):
    rng = random.Random(33)
    room(sc, 30, air=0.08)
    # a heart folded from a glowing letter, standing on the table
    heart_p = kit.paper_mat("heart_paper", "#FFF1DC", lines=True, glow=0.35)
    verts, faces = [], []
    N = 64
    for i in range(N):
        t = 2 * math.pi * i / N
        x = 16 * math.sin(t) ** 3
        z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        verts.append((x * 0.009, 0.0, z * 0.009 + 0.2))
    verts.append((0, -0.07, 0.17))
    for i in range(N):
        faces.append((i, (i + 1) % N, N))
    hf = kit.mesh_obj("heart_front", verts, faces, heart_p)
    v2 = [(x, 0.03, z) for (x, y, z) in verts]
    v2[N] = (0, 0.04, 0.17)
    hb = kit.mesh_obj("heart_back", v2, [(c, b, a) for (a, b, c) in faces], heart_p)
    hf.location = hb.location = (0, 0.3, 0.0)
    kit.point((0, 0.36, 0.2), "#FFD39A", 10, 0.05)
    # nine paper birds in the nine colours circling the heart
    for k, col in enumerate(NINE):
        a = 2 * math.pi * k / 9 + 0.4
        p = (math.cos(a) * 0.36, 0.3 + math.sin(a) * 0.16, 0.2 + math.sin(a * 2) * 0.09 + 0.05)
        m = kit.principled(f"bird_m{k}", col, 0.7, sss=0.3, emit=col, emit_strength=1.6)
        kit.crane(f"nine{k}", p, (0.1, 0.0, a + math.pi), 0.05, m, flap=0.5)
        kit.point(p, col, 0.6, 0.02)
    pcm = [kit.paper_mat(f"pc{i}", c, lines=False) for i, c in enumerate(["#F7686F", "#F4A7B9", "#FFF4E4"])]
    for i in range(22):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.09, 0.3)
        kit.paper_carnation((math.cos(a) * r, 0.3 + math.sin(a) * r * 0.6, 0.012), rng.uniform(0.03, 0.05),
                            rng.choice(pcm), rng, rot=(rng.uniform(-0.3, 0.3), 0, rng.uniform(0, 6)))
    pm = kit.paper_mat("paper")
    for i in range(7):
        kit.sheet(f"fan{i}", 0.21, 0.28, (math.cos(i * 0.5) * 0.25 - 0.1, 0.18 + math.sin(i) * 0.05,
                                          0.003 + i * 0.001), (0, 0, -0.9 + i * 0.3), pm, curl=0.02, nx=10, ny=12)
    dust(rng, (0, 0.42, 0.3), (0.5, 0.15, 0.25), 160, kit.emission("motes3", "#FFE7B8", 9))
    cam = (0.12, -0.72, 0.26)
    kit.camera(cam, (0.0, 0.3, 0.19), lens=50, fstop=2.4, focus=(Vector((0, 0.3, 0.2)) - Vector(cam)).length)


def main():
    a = args()
    sc = kit.reset()
    kit.render_setup(sc, int(1920 * a.scale), int(1080 * a.scale), a.samples)
    sc.cycles.volume_step_rate = 1.0
    {1: still_1, 2: still_2, 3: still_3}[a.still](sc)
    sc.render.filepath = str(Path(a.out).resolve())
    bpy.ops.render.render(write_still=True)
    print("WROTE", sc.render.filepath)


if __name__ == "__main__":
    main()
