"""Song 3, I Reminisce About Your Love: the 30 second climax sample (5:05.5 to 5:35.5), "The Keepsake Table".

Built on the film (engine/blender/s03_film.py) and lifted for the climax: a sweeping camera that circles the lamp,
descends to meet the heart as it forms and pulls back to reveal it crowned by the four expressions; letters written
by light (a bright front sweeps across each word and sheds sparks); the flying pages and birds converge and fold into
the heart; a ring of light and a burst of paper petals on each big hit; the nine coloured birds draw trails of light;
the grand pause holds still under the campaign line. Light rays from the heart are added after rendering
(engine/blender/post.py --rays, from the per-frame centre written next to each frame).

Wording is the official "Words of Mother's Love" text (heavenlymotherslove.org, checklist and about pages).

  blender -b -P engine/blender/s03_climax.py -- --start 0 --end 120 --outdir frames [--times 306,318,322,329.5]
Frame numbers count from the start of the sample (frame 0 is 5:04 in the song).
"""
import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit  # noqa: E402
import s03_film as F  # noqa: E402

T = F.T
ss, win, loud = F.ss, F.win, F.loud
T0 = 305.5                     # the sample starts here in the song (5:05.5)
T1 = 335.5                     # and ends here: exactly 30 seconds, through the grand pause
FPS = 60
HEART = Vector((0.0, 0.3, 0.2))
CREAM = "#FFF4E4"

# ------------------------------------------------------------------------------------------------ the words
WORDS = [  # label, colour, official headline, official explanation, in, out
    ("Apology", "#F6CE46", ["“I’m sorry.", "It must have been hard on you.”"],
     "A phrase that melts the heart by understanding the other’s feelings first.", 305.9, 309.6),
    ("Inclusiveness", "#5ABA5A", ["“It’s okay. I understand.”"],
     "A phrase of forgiveness that embraces faults.", 310.2, 315.0),
    ("Consideration", "#EE62A6", ["“Can I give you a hand", "with anything?”"],
     "Consideration begins with paying attention to those around you.", 315.2, 320.5),
    ("Gratitude", "#F2B25E", ["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"],
     "Express gratitude even for small efforts and acts of kindness.", 321.0, 327.9),
]
PAGES = [  # label, in, out, sideways place in the close-up (the heart glows on the other side). Three pages, spaced
    # so one has gone before the next arrives; the heart's reveal (5:20.8) and the last hit stay wide.
    ("Apology", 305.6, 310.0, 0.035), ("Inclusiveness", 312.2, 316.6, -0.035),
    ("Gratitude", 322.3, 326.4, -0.035)]
CLOSING = ["Where a mother’s love reaches,", "peace settles."]
TITLE = "The Words of Mother’s Love"

# ------------------------------------------------------------------------------------------------ the camera
CAM = [  # (time, position, target, lens, f-stop): circle the lamp high, descend to the heart, pull back for the crown
    (300.0, (-0.95, -0.2, 0.82), (0.15, 0.42, 0.36), 28, 4.5),
    (304.0, (-0.8, -0.6, 0.78), (0.15, 0.42, 0.36), 28, 4.5),
    (309.6, (0.05, -1.0, 0.66), (0.15, 0.4, 0.34), 30, 4.0),
    (315.0, (0.78, -0.62, 0.48), (0.06, 0.32, 0.27), 32, 3.4),
    (320.77, (0.3, -0.78, 0.33), (0.0, 0.3, 0.27), 32, 3.0),
    (325.0, (-0.18, -0.8, 0.32), (0.0, 0.3, 0.28), 32, 3.0),
    (328.38, (-0.03, -0.98, 0.34), (0.0, 0.3, 0.27), 30, 3.2),
    (331.9, (0.0, -0.94, 0.33), (0.0, 0.3, 0.27), 30, 3.2),
    (338.0, (0.0, -0.86, 0.32), (0.0, 0.3, 0.27), 30, 3.2),
]


def cam_at(t, t_real):
    ks = CAM
    t = min(max(t, ks[0][0]), ks[-1][0])
    i = max(0, min(len(ks) - 2, int(np.searchsorted([k[0] for k in ks], t, side="right")) - 1))
    a, b = ks[i], ks[i + 1]
    u = (t - a[0]) / (b[0] - a[0])
    u = u * u * (3 - 2 * u) * 0.45 + u * 0.55
    k0, k3 = ks[max(0, i - 1)], ks[min(len(ks) - 1, i + 2)]
    pos = F._catmull(k0[1], a[1], b[1], k3[1], u)
    tgt = F._catmull(k0[2], a[2], b[2], k3[2], u)
    lens = a[3] + (b[3] - a[3]) * u
    fstop = a[4] + (b[4] - a[4]) * u
    pos = pos + np.array([0.008 * math.sin(t_real * 0.23), 0.006 * math.sin(t_real * 0.19 + 1.0),
                          0.005 * math.sin(t_real * 0.31)])
    return Vector(pos), Vector(tgt), lens, fstop


def basis(pos, tgt):
    fwd = (tgt - pos).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd).normalized()
    return fwd, right, up


# ------------------------------------------------------------------------------------------------ materials
def reveal_glass(name, color, strength, edge=1.8, spark="#FFFFFF"):
    """Lit letters written by light: a bright front sweeps left to right; behind it the letters glow in their colour.

    Returns (material, reveal value socket, strength socket). Reveal runs -0.15 (hidden) to 1.15 (fully written)."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    rv = nt.nodes.new("ShaderNodeValue")
    rv.outputs[0].default_value = -0.2
    d = nt.nodes.new("ShaderNodeMath")          # d = reveal - x  (positive behind the front)
    d.operation = "SUBTRACT"
    nt.links.new(rv.outputs[0], d.inputs[0])
    nt.links.new(sep.outputs["X"], d.inputs[1])
    body = nt.nodes.new("ShaderNodeMapRange")   # 0 ahead of the front, 1 a little behind it
    body.inputs["From Min"].default_value = 0.0
    body.inputs["From Max"].default_value = 0.08
    body.clamp = True
    nt.links.new(d.outputs[0], body.inputs["Value"])
    ab = nt.nodes.new("ShaderNodeMath")         # the bright front: a narrow band at d ~ 0
    ab.operation = "ABSOLUTE"
    nt.links.new(d.outputs[0], ab.inputs[0])
    band = nt.nodes.new("ShaderNodeMapRange")
    band.inputs["From Min"].default_value = 0.05
    band.inputs["From Max"].default_value = 0.0
    band.inputs["To Max"].default_value = 6.0
    band.clamp = True
    nt.links.new(ab.outputs[0], band.inputs["Value"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    fr = nt.nodes.new("ShaderNodeMapRange")
    st = nt.nodes.new("ShaderNodeValue")
    st.outputs[0].default_value = strength
    fr.inputs["To Min"].default_value = 1.0
    fr.inputs["To Max"].default_value = edge
    nt.links.new(lw.outputs["Facing"], fr.inputs["Value"])
    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(fr.outputs["Result"], m1.inputs[0])
    nt.links.new(st.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(body.outputs["Result"], m2.inputs[1])
    e1 = nt.nodes.new("ShaderNodeEmission")
    e1.inputs["Color"].default_value = kit.hex_rgb(color)
    nt.links.new(m2.outputs[0], e1.inputs["Strength"])
    m3 = nt.nodes.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    nt.links.new(band.outputs["Result"], m3.inputs[0])
    nt.links.new(st.outputs[0], m3.inputs[1])
    e2 = nt.nodes.new("ShaderNodeEmission")
    e2.inputs["Color"].default_value = kit.hex_rgb(spark)
    nt.links.new(m3.outputs[0], e2.inputs["Strength"])
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(e1.outputs[0], add.inputs[0])
    nt.links.new(e2.outputs[0], add.inputs[1])
    # fully transparent where nothing is written yet, so unrevealed letters never show as dark shapes
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    vis = nt.nodes.new("ShaderNodeMath")
    vis.operation = "MAXIMUM"
    nt.links.new(body.outputs["Result"], vis.inputs[0])
    bmul = nt.nodes.new("ShaderNodeMath")
    bmul.operation = "MULTIPLY"
    bmul.inputs[1].default_value = 0.5
    nt.links.new(band.outputs["Result"], bmul.inputs[0])
    nt.links.new(bmul.outputs[0], vis.inputs[1])
    vc = nt.nodes.new("ShaderNodeMath")
    vc.operation = "MINIMUM"
    vc.inputs[1].default_value = 1.0
    nt.links.new(vis.outputs[0], vc.inputs[0])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(vc.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(add.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat, rv.outputs[0], st.outputs[0]


# ------------------------------------------------------------------------------------------------ word groups
class WordGroup:
    """A label, its headline and its explanation: each line written by light in turn, then the group fades away."""

    def __init__(self, lines, t_in, t_out, anchor_fn, sizes, delays, durs, fonts, colors, strengths, spark_mat,
                 rng, light_color=None, sparks=24):
        self.t_in, self.t_out = t_in, t_out
        self.anchor_fn = anchor_fn
        self.items = []
        y = 0.0
        for k, (body, size, delay, dur, font, col, stg) in enumerate(zip(lines, sizes, delays, durs, fonts, colors,
                                                                          strengths)):
            mat, rv, st = reveal_glass(f"rv_{body[:10]}_{k}_{t_in}", col, stg)
            ob = kit.lit_text(body, (0, 0, -5), size, mat, font=font, extrude=size * 0.05, bevel=size * 0.01,
                              spacing=1.04 if k == 0 else 1.0, name="w")
            ob.hide_render = True
            if k > 0:
                y -= sizes[k - 1] * (0.62 if k == 1 else 0.55) + size * 0.75
            self.items.append(dict(ob=ob, rv=rv, st=st, st0=stg, off=y, delay=delay, dur=dur, size=size))
        self.light = kit.point((0, 0, -5), light_color or colors[0], 0.0, sizes[0] * 0.8, "wl")
        self.power = 9 * sizes[0]
        self.sparks = []
        for i in range(sparks):
            s = kit.uv_sphere("spk", 0.0016, (0, 0, -5), spark_mat, 6, 4)
            s.hide_render = True
            self.sparks.append((s, rng.random(), rng.uniform(-1, 1), rng.uniform(0.6, 1.4)))

    def update(self, t, cam):
        a_out = 1 - ss(self.t_out, self.t_out + 1.4, t)
        live = t >= self.t_in - 0.05 and a_out > 0.002
        anchor, right, up = self.anchor_fn(t)
        dims_ready = False
        front = None
        for it in self.items:
            ob = it["ob"]
            ob.hide_render = not live
            if not live:
                continue
            u = ss(self.t_in + it["delay"], self.t_in + it["delay"] + it["dur"], t)
            it["rv"].default_value = -0.12 + 1.3 * u
            it["st"].default_value = it["st0"] * a_out
            p = anchor + up * it["off"] + up * (0.006 * (1 - a_out))
            ob.location = p
            kit.face_camera(ob, cam)
            if 0.0 < u < 1.0 and front is None:
                if not dims_ready:
                    bpy.context.view_layer.update()
                    dims_ready = True
                w = ob.dimensions.x
                front = (p, right, w, -0.12 + 1.3 * u, it["size"])
        self.light.location = anchor - (cam - anchor).normalized() * -0.04 if live else Vector((0, 0, -5))
        self.light.data.energy = self.power * a_out * ss(self.t_in, self.t_in + 0.8, t) if live else 0.0
        # sparks shed by the writing front, drifting up and fading
        for s, r, side, sp in self.sparks:
            if front is None:
                s.hide_render = True
                continue
            p, rt, w, rv, size = front
            age = (t * sp + r) % 1.0
            x = (min(1.0, max(0.0, rv)) - 0.5) * w - age * 0.02 * sp
            pos = p + rt * x + Vector((0, 0, 1)) * (side * size * 0.35 + age * 0.05 * sp)
            s.location = pos
            k = (1 - age) * 1.6
            s.scale = (k, k, k)
            s.hide_render = False


# ------------------------------------------------------------------------------------------------ the climax
class Climax(F.Film):
    def __init__(self):
        super().__init__()
        rng = random.Random(305)
        # the film's own words are replaced by the climax words
        for w in self.words:
            for o in w["obs"]:
                o.hide_render = True
            w["light"].data.energy = 0.0
        self.words = []
        F.CAM_KEYS[:] = [(k[0], k[1], k[2], k[3], k[4]) for k in CAM]
        spark_m = kit.emission("spark_m", "#FFF6E2", 22)
        fonts = ["jost-latin-500-normal.ttf", "cormorant-garamond-latin-500-italic.ttf",
                 "cormorant-garamond-latin-500-italic.ttf", "cormorant-garamond-latin-500-italic.ttf"]
        sides = {"Apology": (-0.07, 0.03, 0.62), "Inclusiveness": (0.1, 0.04, 0.62),
                 "Consideration": (-0.17, 0.1, 0.6)}
        self.groups = []
        # Anthony, 2026-12-03: the expressions are written on floating pages, read fully in close-ups
        self.wpages = [F.WrittenPage(lb, a, b, sd, lambda tm: cam_at(tm, tm)) for lb, a, b, sd in PAGES]
        for label, col, head, expl, t_in, t_out in []:
            lines = [label] + head + [expl]
            n = len(lines)
            sizes = [0.052] + [0.022] * len(head) + [0.0155]
            delays = [0.0] + [0.9 + 0.55 * i for i in range(len(head))] + [0.9 + 0.55 * len(head) + 0.5]
            durs = [1.3] + [1.2] * len(head) + [1.6]
            colors = [col] + [CREAM] * len(head) + ["#F3D9B8"]
            stg = [2.6] + [2.2] * len(head) + [1.8]
            if label == "Gratitude":
                def anchor(t, _tm=0.5 * (t_in + t_out)):
                    p, g, _, _ = cam_at(_tm, _tm)
                    _, r, u = basis(p, g)
                    return HERE_HEART_TOP, r, u
                sizes = [0.06] + [0.022] * len(head) + [0.0155]
            else:
                rx, uy, dist = sides[label]

                def anchor(t, _tm=0.5 * (t_in + t_out), rx=rx, uy=uy, dist=dist):
                    p, g, _, _ = cam_at(_tm, _tm)
                    f, r, u = basis(p, g)
                    return p + f * dist + r * rx + u * uy, r, u
            self.groups.append(WordGroup(lines, t_in, t_out, anchor, sizes, delays, durs, fonts[:1] + fonts[1:n],
                                         colors, stg, spark_m, rng))
        # the crown: the four words circle the heart in their colours on the last "I love You, Mother"
        self.crown = []
        for k, (label, col, *_rest) in enumerate(WORDS):
            ang = [2.45, 0.69, 3.6, 5.82][k]

            def anchor(t, ang=ang):
                p, g, _, _ = cam_at(T["love_end"] + 2, T["love_end"] + 2)
                f, r, u = basis(p, g)
                a = ang + 0.03 * math.sin(t * 0.4)
                return HEART + Vector((0, 0, 0.03)) + r * math.cos(a) * 0.25 + u * math.sin(a) * 0.13 - f * 0.04, r, u
            if False:
                self.crown.append(WordGroup([label], T["love_end"] - 0.25 + 0.18 * k, 1e9, anchor, [0.04], [0.0], [1.2],
                                        fonts[:1], [col], [2.8], spark_m, rng, sparks=10))

        def closing_anchor(t):
            p, g, _, _ = cam_at(T["pause"], T["pause"])
            f, r, u = basis(p, g)
            return HERE_HEART_TOP + Vector((0, 0, 0.02)), r, u
        self.closing = WordGroup(CLOSING + [TITLE], T["pause"] - 0.6, 1e9, closing_anchor, [0.03, 0.03, 0.015],
                                 [0.0, 0.9, 1.6], [1.1, 0.9, 0.9], ["cormorant-garamond-latin-500-italic.ttf"] * 2
                                 + ["jost-latin-500-normal.ttf"], [CREAM, CREAM, "#F3D9B8"], [2.4, 2.4, 1.8], spark_m,
                                 rng, light_color="#FFE2B0")
        # rings of light on the two big hits
        self.rings = []
        for t_hit, col in ((T["emblem"], "#FFE6BE"), (T["love_end"], "#FFF1DC")):
            m = kit.emission(f"ring{t_hit}", col, 0.0)
            bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.012, major_segments=96,
                                             minor_segments=8, location=(0, 0, -5))
            ob = bpy.context.active_object
            ob.data.materials.append(m)
            ob.hide_render = True
            self.rings.append((ob, m.node_tree.nodes["Emission"].inputs["Strength"], t_hit))
        # a burst of paper petals on each hit, then a slow glowing fall through the light
        pm = kit.petal_mesh()
        if len(pm.materials) == 0:
            pm.materials.append(kit.principled("pet_base", "#F4A7B9", 0.6))
        pmats = [kit.principled(f"pet{i}", c, 0.6, sss=0.4, emit=c, emit_strength=0.25) for i, c in
                 enumerate(["#F7686F", "#F4A7B9", "#FFF4E4", "#FBE3C4"])]
        self.petals = []
        for i in range(150):
            ob = bpy.data.objects.new(f"pt{i}", pm)
            kit.link(ob)
            ob.material_slots[0].link = "OBJECT"
            ob.material_slots[0].material = rng.choice(pmats)
            ob.hide_render = True
            d = Vector((rng.gauss(0, 1), abs(rng.gauss(0, 0.8)), rng.gauss(0.5, 0.5))).normalized()
            self.petals.append((ob, d, rng.uniform(0.35, 1.0), rng.uniform(0, 6.28), rng.uniform(0.008, 0.014),
                                T["emblem"] if i % 2 == 0 else T["love_end"]))
        # trails of light behind the nine birds
        self.trails = []
        for k, col in enumerate(F.NINE):
            m = kit.emission(f"trail{k}", col, 9)
            dots = [kit.uv_sphere(f"tr{k}_{j}", 0.0022, (0, 0, -5), m, 6, 4) for j in range(14)]
            self.trails.append(dots)

    # -------------------------------------------------------------------------------------------- per frame
    def frame(self, t_real):
        super().frame(t_real)
        t = F.clock(t_real)
        pos, tgt, lens, fstop = cam_at(t, t_real)
        self.cam.location = pos
        self.cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
        self.cam.data.lens = lens
        self.cam.data.dof.aperture_fstop = fstop
        focus = (tgt - pos).length
        for g in self.groups:                      # the word being written is in focus
            a = ss(g.t_in, g.t_in + 1.0, t) * (1 - ss(g.t_out, g.t_out + 1.4, t))
            if a > 0:
                focus = focus * (1 - a) + (g.anchor_fn(t)[0] - pos).length * a
        self.cam.data.dof.focus_distance = focus
        self.set_camera(t, pos, tgt, lens, fstop, focus)   # close-ups on the written pages
        for g in self.groups + self.crown:
            g.update(t, pos)
        self.closing.update(t_real, pos)          # the closing line is written in real time through the pause
        self._converge(t)
        self._rings(t)
        self._petals(t)
        self._trails(t)
        self.clear_view(t)
        self._clear_closing(t)
        # the lamp and the heart swell with the music; a soft pulse on every downbeat of the climax
        pulse = 0.0
        for d in F.downs(T["climax"], T["pause"]):
            if t >= d:
                pulse = max(pulse, math.exp(-(t - d) * 3.0))
        hp = ss(T["climax"], T["emblem"], t)
        self.heart_emit.default_value = 0.6 * self.heart_emit.default_value + 0.35 * pulse * hp
        self.heart_light.data.energy = 0.55 * self.heart_light.data.energy + 4.0 * pulse * hp
        self.shade_emit.default_value *= 0.6
        self.bulb.data.energy *= 0.8
        # the sample fades in from black and out at its end
        fade = ss(T0, T0 + 0.9, t_real) * (1 - ss(T1 - 0.5, T1, t_real))
        self.sc.view_settings.exposure = math.log2(max(1e-4, fade))

    def _converge(self, t):
        """Through the climax the flying pages and the birds spiral in and fold into the heart."""
        c = ss(T["climax"] - 1.0, T["emblem"] - 0.3, t)
        if c <= 0:
            return
        for i, pg in enumerate(self.pages):
            ob = pg["ob"]
            k = ss(0.0, 1.0, c * 1.25 - (i % 5) * 0.06)
            a = i * 0.63 + t * (0.4 + 2.0 * k)
            r = (1 - k) * 0.4
            p = HEART + Vector((math.cos(a) * r, math.sin(a) * r * 0.5, 0.12 * (1 - k) + 0.02 * math.sin(a)))
            ob.location = ob.location.lerp(p, k)
            s = (1 - k) * max(ob.scale.x, 0.6)
            ob.scale = (s, s, s)
            ob.hide_render = s < 0.01
        for i, b in enumerate(self.birds):
            if b.ob.hide_render:
                continue
            k = ss(0.0, 1.0, c * 1.2 - (i % 7) * 0.03)
            b.ob.location = b.ob.location.lerp(HEART, k * 0.9)
            s = b.scale * (1 - k)
            b.ob.scale = (s, s, s)
            b.ob.hide_render = s < 0.002

    def _rings(self, t):
        for ob, st, th in self.rings:
            u = (t - th) / 2.6
            if u < 0 or u > 1:
                ob.hide_render = True
                st.default_value = 0.0
                continue
            ob.hide_render = False
            r = 0.05 + 0.95 * (1 - (1 - u) ** 3)
            ob.location = HEART + Vector((0, 0, 0.0))
            ob.rotation_euler = (math.radians(90) * 0.0 + 1.35, 0, 0.0)
            ob.scale = (r, r, r * 0.5 + 0.5)
            st.default_value = 30.0 * (1 - u) ** 2

    def _petals(self, t):
        for ob, d, sp, ph, sz, th in self.petals:
            age = t - th
            if age < 0:
                ob.hide_render = True
                continue
            ob.hide_render = False
            burst = d * (0.42 * sp) * (1 - math.exp(-age * 2.2))
            fall = Vector((0.03 * math.sin(age * 1.3 + ph), 0.02 * math.cos(age * 1.1 + ph), -0.05 * age * sp))
            p = HEART + burst + fall
            if p.z < 0.006:
                p.z = 0.006
            ob.location = p
            ob.rotation_euler = (age * 1.7 + ph, age * 1.1, ph + age * 0.6)
            g = min(1.0, age * 4.0)
            ob.scale = (sz * g * 6, sz * g * 6, sz * g * 6)

    def _clear_closing(self, t):
        """While the closing line is written, background lights and petals behind or across it fade away,
        so the words read cleanly."""
        if not hasattr(self, "_bokeh_base"):
            self._bokeh_base = {b.name: tuple(b.scale) for b in self.bokeh}
        c = ss(T["pause"] - 2.0, T["pause"] - 0.4, t)
        sc = self.sc
        a = world_to_camera_view(sc, self.cam, HERE_HEART_TOP + Vector((0, 0, 0.02)))
        for ob in self.bokeh + [p[0] for p in self.petals]:
            base = self._bokeh_base.get(ob.name)
            if base is not None:
                ob.scale = base
            if c <= 0.0 or ob.hide_render:
                continue
            v = world_to_camera_view(sc, self.cam, ob.location)
            inside = (1 - ss(0.13, 0.17, abs(v.x - a.x))) * (1 - ss(0.07, 0.10, abs(v.y - (a.y - 0.03))))
            k = 1 - c * inside
            ob.scale = tuple(s * k for s in ob.scale)
            ob.hide_render = k < 0.02

    def _trails(self, t):
        for k, dots in enumerate(self.trails):
            for j, d in enumerate(dots):
                tt = t - 0.045 * (j + 1)
                p, arrive, show = self.nine_pos(k, tt)
                d.location = p
                s = show * (1 - arrive) * (1 - j / len(dots))      # a trail while they fly in, none at rest
                d.scale = (s, s, s)
                d.hide_render = s < 0.02

    def ray_centre(self):
        sc = self.sc
        p = HEART if not self.heart.hide_render else self.bulb.location
        c = world_to_camera_view(sc, self.cam, p)
        return float(c.x), float(1 - c.y), float(c.z)


HERE_HEART_TOP = HEART + Vector((0, 0, 0.27))


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--end", type=int, default=1)
    p.add_argument("--outdir", default="frames")
    p.add_argument("--scale", type=float, default=0.75)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--times", default="", help="comma-separated song seconds instead of a frame range (stills)")
    return p.parse_args(a)


def main():
    a = args()
    sc = kit.reset()
    kit.render_setup(sc, int(1920 * a.scale), int(1080 * a.scale), a.samples)
    cy = sc.cycles
    cy.seed = 7
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 4, 1, 1, 4
    cy.transparent_max_bounces = 8
    cy.denoising_prefilter = "FAST"
    cy.denoising_quality = "FAST"
    sc.render.use_persistent_data = True
    sc.render.image_settings.color_depth = "8"
    film = Climax()
    film.room["air"].hide_render = True
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    if a.times:
        jobs = [(f"t{float(x):07.2f}", float(x)) for x in a.times.split(",")]
    else:
        jobs = [(f"{f:06d}", T0 + f / FPS) for f in range(a.start, a.end)]
    for name, t in jobs:
        path = out / f"{name}.png"
        film.frame(t)
        sc.render.filepath = str(path.resolve())
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        cx, cy_, cz = film.ray_centre()
        tt = F.clock(t)
        rays = 0.18 + 0.27 * ss(T["climax"], T["emblem"], tt) + 0.2 * ss(T["love_end"] - 0.3, T["love_end"] + 1.5, tt)
        rays *= 1 - 0.5 * ss(T["pause"], T["pause"] + 0.6, t)
        rays *= ss(T0, T0 + 0.9, t) * (1 - ss(T1 - 0.5, T1, t)) * (1.0 if cz > 0 else 0.0)
        (out / f"{name}.json").write_text(json.dumps(dict(cx=cx, cy=cy_, rays=round(rays, 3))))
        print("FRAME", name, round(time.time() - t0, 1), flush=True)


if __name__ == "__main__":
    main()
