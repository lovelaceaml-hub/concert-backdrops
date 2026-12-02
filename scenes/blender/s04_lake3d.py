"""Song 4, I'm Sorry, Please Forgive Me: "Rain on the Still Lake" in real 3D (Blender, Cycles).

Concert bible section 0, "Nine different worlds" (2026-12-02): Song 4's world is water and rain before dawn. Rain
on a still lake, every drop a ripple; the rain eases, the mist lifts, and the drops catch the first light as the
nine colours. Signature motion: ripples spreading and meeting. No homes, streets or towns; no people.

The kind words fall as single lit drops: the Apology lands as a golden drop and its ring spreads across the dark
water while the words rise out of the lake; the answer (Inclusiveness) lands as a green drop and the two rings meet
(where they cross, the water lights); carnations surface where they met. Respect and Concession fall later in the
growing dawn; at the end rings of every colour cross the whole lake.

The water is real geometry with a reflective water material whose surface is moved, every frame, by a height map
of every ripple (computed here with numpy: hundreds of raindrop rings near the camera, and the large lit rings of
the kind words across the lake). Rain streaks, volumetric mist, floating carnations and petals, mountains around
the lake, reeds on the near shore, depth of field and a soft bloom.

    blender -b -P scenes/blender/s04_lake3d.py -- --t 31 63.5 186.5 --out still-{t}.png [--samples 128] [--res 1920x1080]
    blender -b -P scenes/blender/s04_lake3d.py -- --frames 0 599 --out frames/ --samples 8
"""
import argparse
import math
import os
import random
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "fonts")
F_PHRASE = os.path.join(FONTS, "cormorant-garamond-latin-700-italic.ttf")
F_LABEL = os.path.join(FONTS, "jost-latin-500-normal.ttf")

T = dict(sorry=28.66, embrace=59.02, chorus1=75.38, loud1=84.6, interlude=101.54, verse2=127.68, respect=141.38,
         chorus2=153.7, warm2=162.96, final=179.98, concession=184.7, one=202.14, one2=206.82, last=213.86)
# label: (drop time, readable seconds, colour, glow, words, where the drop lands (x, y))
WORDS = {
    "Apology": (T["sorry"] - 0.6, 6.4, "#F6CE46", "#F6CE46", ["“I’m sorry.", "It must have been hard on you.”"], (-3.2, -15.0)),
    "Inclusiveness": (T["embrace"] - 0.6, 6.0, "#5ABA5A", "#5ABA5A", ["“It’s okay. I understand.”"], (5.0, -20.0)),
    "Respect": (T["respect"] - 0.4, 6.0, "#667AF6", "#97A5FA", ["“I’d love to hear more", "about your thoughts.”"], (-7.0, -30.0)),
    "Concession": (T["concession"] - 0.4, 5.8, "#62B2FA", "#62B2FA", ["“Please, after you.”"], (6.5, -34.0)),
}
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#97A5FA", "#9E6AF6", "#EE62A6", "#8C9FEA"]

# the two first rings: the Apology's spreads to APOLOGY_R metres and waits; the answer's ring reaches it at MEET
APOLOGY_R = 5.0
_DA = math.hypot(WORDS["Inclusiveness"][5][0] - WORDS["Apology"][5][0], WORDS["Inclusiveness"][5][1] - WORDS["Apology"][5][1])
MEET = WORDS["Inclusiveness"][0] + (_DA - APOLOGY_R - 0.3) / 0.7
MEET_XY = tuple(a + (b - a) * (APOLOGY_R / _DA) for a, b in zip(WORDS["Apology"][5], WORDS["Inclusiveness"][5]))

# the ripple maps: fine raindrop rings near the camera (A) and the large lit rings across the lake (B)
A_BOX, A_RES = (-20.0, -42.0, 40.0, 40.0), 2048           # x0, y0, width, depth (m): about 2 cm a pixel
B_BOX, B_RES = (-60.0, -122.0, 120.0, 120.0), 1024        # about 12 cm a pixel


def ss(a, b, x):
    u = min(max((x - a) / (b - a), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def lin(h):
    h = h.lstrip("#")
    return [((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in
            (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))]


def hexc(h, a=1.0):
    return tuple(lin(h)) + (a,)


def mixc(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(hexc(a), hexc(b)))


# ------------------------------------------------------------------------------------------------- story at t
def state(t):
    s = dict(t=t)
    a0, i0 = WORDS["Apology"][0], WORDS["Inclusiveness"][0]
    # rain: steady before dawn, a hush as the Apology falls, easing through chorus 1, gone before the loudest
    # moment; a light shower of coloured drops in chorus 2 (the drops catch the first light)
    s["rain"] = ((1.0 - 0.65 * ss(a0 - 2, a0, t) * (1 - ss(a0 + 7, a0 + 11, t)))
                 * (1.0 - 0.5 * ss(i0, i0 + 10, t)) * (1.0 - ss(T["loud1"] - 8.0, T["loud1"] - 1.0, t))
                 + 0.28 * ss(T["chorus2"] - 4, T["chorus2"] + 4, t) * (1 - ss(T["final"] + 8, T["one"], t)))
    s["color_rain"] = ss(T["chorus2"] - 6, T["chorus2"] + 6, t)      # drops in the nine colours
    s["mist"] = 1.0 - 0.45 * ss(T["chorus1"], T["interlude"], t) - 0.4 * ss(T["verse2"], T["final"], t)
    s["mist_h"] = 1.6 + 2.0 * ss(T["chorus1"], T["final"], t)          # the mist lifts off the water
    s["dawn"] = 0.12 * ss(a0, i0 + 8, t) + 0.38 * ss(T["chorus1"], T["verse2"], t) + 0.5 * ss(T["verse2"], T["final"], t)
    s["bloom"] = ss(MEET - 0.5, MEET + 7.0, t)                       # carnations surface where the rings met
    s["petals"] = ss(i0 + 6.0, T["chorus1"], t)
    s["words"] = {}
    for k, (w0, dur, *_r) in WORDS.items():
        s["words"][k] = ss(w0 + 0.6, w0 + 1.8, t) * (1.0 - ss(w0 + 1.2 + dur, w0 + 2.8 + dur, t))
    return s


def camera_at(t):
    """(location, target): low over the water, gliding toward where the kind words fall, rising with the dawn.
    A Hermite spline through the keys (it never stops) plus a slow breathing drift."""
    keys = [
        (0.0, (0.0, 7.0, 0.9), (0.0, -30.0, 1.6)),
        (24.0, (0.6, 3.0, 1.1), (-1.0, -18.0, 1.6)),
        (34.0, (-1.6, -1.0, 1.4), (-3.0, -15.0, 2.4)),
        (56.0, (0.4, -2.5, 2.0), (0.5, -17.0, 1.8)),
        (66.0, (1.4, -4.0, 1.7), (1.0, -17.0, 2.2)),
        (86.0, (0.0, -5.0, 3.6), (0.4, -20.0, 0.6)),
        (101.5, (-1.5, -4.0, 5.2), (-1.0, -34.0, 1.0)),
        (127.7, (-4.0, -10.0, 3.6), (-6.0, -28.0, 2.6)),
        (148.0, (-1.0, -12.0, 4.6), (-3.0, -40.0, 1.6)),
        (165.0, (3.0, -14.0, 4.0), (5.0, -40.0, 2.0)),
        (184.0, (4.0, -18.0, 3.4), (6.5, -34.0, 2.8)),
        (202.0, (0.0, -14.0, 7.5), (0.0, -60.0, 2.5)),
        (234.5, (0.0, -12.0, 10.0), (0.0, -90.0, 5.0)),
    ]
    t = min(max(t, 0.0), keys[-1][0])
    i = max(k for k in range(len(keys) - 1) if keys[k][0] <= t) if t > 0 else 0
    i = min(i, len(keys) - 2)

    def tan(k, j):
        k0, k1 = max(k - 1, 0), min(k + 1, len(keys) - 1)
        return [(y - x) / (keys[k1][0] - keys[k0][0]) for x, y in zip(keys[k0][j], keys[k1][j])]
    ta, tb = keys[i][0], keys[i + 1][0]
    u, h = (t - ta) / (tb - ta), tb - ta
    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    out = []
    for j in (1, 2):
        m0, m1 = tan(i, j), tan(i + 1, j)
        out.append(Vector([h00 * a_ + h10 * h * c + h01 * b_ + h11 * h * d
                           for a_, b_, c, d in zip(keys[i][j], keys[i + 1][j], m0, m1)]))
    drift = Vector((0.25 * math.sin(t * 0.21), 0.2 * math.sin(t * 0.17 + 1.0), 0.08 * math.sin(t * 0.29 + 2.0)))
    return out[0] + drift, out[1]


# ------------------------------------------------------------------------------------------------- ripples
class Ripples:
    """Every raindrop is a ring on the water: a deterministic schedule of drops, rendered each frame into two
    height maps (fine rain rings near the camera, the large lit rings of the kind words across the lake)."""

    LIFE = 2.6

    def __init__(self, total=240.0, seed=4):
        g = np.random.default_rng(seed)
        rate = 520.0                                          # drops per second in map A at full rain
        n = int(total * rate)
        t0 = np.sort(g.random(n) * total)
        self.t0 = t0
        self.x = A_BOX[0] + A_BOX[2] * g.random(n)
        self.y = A_BOX[1] + A_BOX[3] * g.random(n)
        self.keep = g.random(n)                               # thinned by the rain at its time
        self.amp = 0.6 + 0.6 * g.random(n)
        self.col = g.integers(0, 9, n)
        self.big = []                                         # (t0, x, y, colour, strength, kind)
        for k, (w0, dur, col, glow, lines, (x, y)) in WORDS.items():
            self.big.append((w0, x, y, glow, 1.0, k))
        for tb, x, y, c in [(T["loud1"], 0.0, -24.0, "#F2B25E"), (T["warm2"], -10.0, -40.0, "#EE62A6"),
                            (T["warm2"] + 0.4, 9.0, -44.0, "#9E6AF6"), (T["one"], 0.0, -48.0, "#EA5A5E"),
                            (T["one2"], -4.0, -36.0, "#8C9FEA"), (T["one2"] + 0.3, 5.0, -52.0, "#F6CE46")]:
            self.big.append((tb, x, y, c, 0.8, ""))
        ya, xa = np.mgrid[0:A_RES, 0:A_RES].astype(np.float32)
        self.ax = A_BOX[0] + (xa + 0.5) * A_BOX[2] / A_RES
        self.ay = A_BOX[1] + (ya + 0.5) * A_BOX[3] / A_RES
        yb, xb = np.mgrid[0:B_RES, 0:B_RES].astype(np.float32)
        self.bx = B_BOX[0] + (xb + 0.5) * B_BOX[2] / B_RES
        self.by = B_BOX[1] + (yb + 0.5) * B_BOX[3] / B_RES

    def rain_map(self, t, rain_at):
        h = np.zeros((A_RES, A_RES), np.float32)
        lo, hi = np.searchsorted(self.t0, [t - self.LIFE, t])
        px = A_RES / A_BOX[2]
        for j in range(lo, hi):
            age = t - self.t0[j]
            if self.keep[j] > rain_at(self.t0[j]):
                continue
            r_front = 0.03 + 0.32 * age
            w = 0.035 + 0.05 * age
            rr = r_front + 3 * w
            cx, cy = (self.x[j] - A_BOX[0]) * px, (self.y[j] - A_BOX[1]) * px
            i0, i1 = max(int(cy - rr * px), 0), min(int(cy + rr * px) + 1, A_RES)
            j0, j1 = max(int(cx - rr * px), 0), min(int(cx + rr * px) + 1, A_RES)
            if i0 >= i1 or j0 >= j1:
                continue
            dx = self.ax[i0:i1, j0:j1] - self.x[j]
            dy = self.ay[i0:i1, j0:j1] - self.y[j]
            r = np.sqrt(dx * dx + dy * dy)
            d = r - r_front
            env = np.exp(-(d / w) ** 2) * (self.amp[j] * math.exp(-age / 0.9) / (1.0 + 4.0 * r_front))
            h[i0:i1, j0:j1] += env * np.cos(d * (2 * math.pi / 0.055))
        return h

    def big_map(self, t):
        """Height (the rings) and light (each ring's colour on its crest) for the kind words' drops."""
        h = np.zeros((B_RES, B_RES), np.float32)
        glow = np.zeros((B_RES, B_RES, 3), np.float32)
        fronts = []
        for (t0, x, y, col, s, kind) in self.big:
            age = t - t0
            if age < 0 or age > 60.0:
                continue
            if kind == "Apology":                            # spreads a little, then waits for the answer
                after = max(0.0, t - MEET)
                r_front = 0.15 + APOLOGY_R * (1.0 - math.exp(-age / 4.0)) + 0.7 * after
                w = 0.35 + 0.05 * min(age, 6.0) + 0.05 * after
                fade = s * min(1.0, age / 0.3) * (0.75 + 0.25 * math.exp(-age / 3.0)) * math.exp(-after / 14.0)
            elif kind == "Inclusiveness":
                r_front = 0.15 + 0.7 * age
                w = 0.35 + 0.05 * age
                fade = s * math.exp(-max(0.0, t - MEET) / 14.0) * min(1.0, age / 0.3)
            else:
                r_front = 0.15 + 0.85 * age
                w = 0.35 + 0.05 * age
                fade = s * math.exp(-age / 14.0) * min(1.0, age / 0.3)
            fade *= 1.0 - ss(45.0, 60.0, age)                # taper to nothing before the ring is dropped
            d = np.sqrt((self.bx - x) ** 2 + (self.by - y) ** 2) - r_front
            band = np.exp(-(d / w) ** 2)
            # the ring is a short train of waves behind its front
            h += band * fade * np.cos(d * (2 * math.pi / 0.9)) / (1.0 + 0.08 * r_front)
            light = np.exp(-(d / 0.3) ** 2) * fade
            glow += light[..., None] * np.array(lin(col), np.float32)[None, None, :]
            fronts.append((x, y, r_front, w, fade, col))
        # where two rings meet, the water lights warm cream (their crossing)
        for a in range(len(fronts)):
            for b in range(a + 1, len(fronts)):
                xa, ya, ra, wa, fa, _ = fronts[a]
                xb, yb, rb, wb, fb, _ = fronts[b]
                da = np.abs(np.sqrt((self.bx - xa) ** 2 + (self.by - ya) ** 2) - ra)
                db = np.abs(np.sqrt((self.bx - xb) ** 2 + (self.by - yb) ** 2) - rb)
                meet = np.exp(-(da / (wa * 1.6)) ** 2 - (db / (wb * 1.6)) ** 2) * (fa * fb) ** 0.5
                glow += 2.2 * meet[..., None] * np.array(lin("#fff1dc"), np.float32)[None, None, :]
        return h, glow


# ------------------------------------------------------------------------------------------------- materials
def mat_principled(name, color, rough=0.6, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit is not None:
        b.inputs["Emission Color"].default_value = emit
        b.inputs["Emission Strength"].default_value = strength
    return m


def _map_image(name, res):
    img = bpy.data.images.new(name, res, res, alpha=True, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    img.alpha_mode = "CHANNEL_PACKED"
    return img


def _box_uv(nt, box):
    """Texture coordinates of a map covering box (x0, y0, width, depth) from the world position."""
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.vector_type = "POINT"
    mp.inputs["Location"].default_value = (-box[0] / box[2], -box[1] / box[3], 0)
    mp.inputs["Scale"].default_value = (1 / box[2], 1 / box[3], 1)
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def mat_water(img_a, img_b):
    m = bpy.data.materials.new("lake")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexc("#060a14")
    b.inputs["Roughness"].default_value = 0.035
    b.inputs["IOR"].default_value = 1.33
    ta = nt.nodes.new("ShaderNodeTexImage")
    ta.image, ta.extension, ta.interpolation = img_a, "CLIP", "Cubic"
    nt.links.new(_box_uv(nt, A_BOX), ta.inputs["Vector"])
    tb = nt.nodes.new("ShaderNodeTexImage")
    tb.image, tb.extension, tb.interpolation = img_b, "CLIP", "Cubic"
    nt.links.new(_box_uv(nt, B_BOX), tb.inputs["Vector"])
    sa = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(ta.outputs["Color"], sa.inputs["Color"])
    # the height: fine rain rings + the large rings (alpha of map B) + a faint breeze far away
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0           # per metre (world position): small rain-roughened facets
    noise.inputs["Detail"].default_value = 4.0
    geo_n = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(geo_n.outputs["Position"], noise.inputs["Vector"])
    mul_a = nt.nodes.new("ShaderNodeMath")
    mul_a.operation, mul_a.inputs[1].default_value = "MULTIPLY", 0.010
    nt.links.new(sa.outputs[0], mul_a.inputs[0])
    mul_b = nt.nodes.new("ShaderNodeMath")
    mul_b.operation, mul_b.inputs[1].default_value = "MULTIPLY", 0.11
    nt.links.new(tb.outputs["Alpha"], mul_b.inputs[0])
    mul_n = nt.nodes.new("ShaderNodeMath")
    mul_n.operation, mul_n.inputs[1].default_value = "MULTIPLY", 0.004
    nt.links.new(noise.outputs["Fac"], mul_n.inputs[0])
    add1 = nt.nodes.new("ShaderNodeMath")
    add1.operation = "ADD"
    nt.links.new(mul_a.outputs[0], add1.inputs[0])
    nt.links.new(mul_b.outputs[0], add1.inputs[1])
    add2 = nt.nodes.new("ShaderNodeMath")
    add2.operation = "ADD"
    nt.links.new(add1.outputs[0], add2.inputs[0])
    nt.links.new(mul_n.outputs[0], add2.inputs[1])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 1.0
    nt.links.new(add2.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    # the kind words' rings carry their colour as light on their crests
    nt.links.new(tb.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 6.0
    m.cycles.emission_sampling = "NONE"
    return m


def carnation_template(mats):
    """One floating carnation: a ruffled head (a displaced, flattened sphere) on a ring of leaves."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=0.16, location=(0, 0, 0.04))
    head = bpy.context.object
    head.scale = (1.0, 1.0, 0.5)
    tex = bpy.data.textures.new("ruffle", "CLOUDS")
    tex.noise_scale = 0.03
    d = head.modifiers.new("ruffle", "DISPLACE")
    d.texture = tex
    d.strength = 0.06
    head.data.materials.append(mats["carnation"])
    bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=0.3, radius2=0.0, depth=0.02, location=(0, 0, -0.01))
    leaf = bpy.context.object
    leaf.data.materials.append(mats["leaf"])
    bpy.ops.object.select_all(action="DESELECT")
    head.select_set(True)
    leaf.select_set(True)
    bpy.context.view_layer.objects.active = head
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    head.name = "carnation"
    head.hide_render = True
    head.location = (0, 0, -100)
    return head


def add_text(body_lines, font, size, name, extrude=0.03):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = "\n".join(body_lines)
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.extrude = extrude
    cu.bevel_depth = 0.004
    cu.space_line = 0.95
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    m = mat_principled(name + "_m", hexc("#fff6e8"), 0.4, emit=hexc("#ffffff"), strength=0.0)
    o.data.materials.append(m)
    return o


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def face_camera(obj, cam_loc):
    d = Vector(cam_loc) - obj.location                   # upright lettering, turned to the camera
    obj.rotation_euler = (math.pi / 2, 0.0, math.atan2(d.x, -d.y))


def _ridge(name, dist, hmax, seed, mat):
    """A mountain ridge: a curved wall of rock along an arc at dist metres, its skyline from layered noise."""
    import bmesh
    g = np.random.default_rng(seed)
    n = 400
    ang = np.linspace(-1.25, 1.25, n)
    prof = np.zeros(n)
    for octave in range(5):
        f = 2.0 ** octave
        ph = g.random() * 6.28
        prof += np.sin(ang * 3.1 * f + ph) / f + 0.5 * np.sin(ang * 5.3 * f + 2 * ph) / f
    prof = (prof - prof.min()) / (prof.max() - prof.min())
    prof = 0.25 + 0.75 * prof ** 1.6
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    top, bot = [], []
    for a_, p_ in zip(ang, prof):
        x, y = dist * math.sin(a_), -dist * math.cos(a_) - 20
        top.append(bm.verts.new((x, y, hmax * p_)))
        bot.append(bm.verts.new((x, y, -3.0)))
    for i in range(n - 1):
        bm.faces.new((bot[i], bot[i + 1], top[i + 1], top[i]))
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    return o


def _point_cloud(name, n, inst):
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.instance_type = "VERTS"
    inst.parent = o
    inst.location = (0, 0, 0)
    return o


def _glow(sc):
    """A soft bloom around every light, as a lens in the wet air would give."""
    try:
        ng = bpy.data.node_groups.new("glow", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        gl = ng.nodes.new("CompositorNodeGlare")
        out = ng.nodes.new("NodeGroupOutput")
        gl.inputs["Type"].default_value = "Fog Glow"
        gl.inputs["Quality"].default_value = "High"
        gl.inputs["Threshold"].default_value = 0.55
        gl.inputs["Strength"].default_value = 0.6
        gl.inputs["Size"].default_value = 0.7
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs[0], out.inputs[0])
        sc.compositing_node_group = ng
    except Exception as e:
        print("glow unavailable:", e)


# ------------------------------------------------------------------------------------------------- the world
def build(samples, res):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    rng = random.Random(4)
    R = dict(sc=sc)
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.seed = 4
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
    sc.cycles.glossy_bounces = 3
    sc.cycles.volume_bounces = 0
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "PNG"
    if os.environ.get("S04_GLOW", "1") != "0":
        _glow(sc)

    # the sky: deep blue before dawn to cream and rose; a glow low where the sun will rise
    world = bpy.data.worlds.new("sky")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(coord.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    ramp.color_ramp.elements[0].position = 0.5
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements.new(0.55)
    R["sky"], R["sky_strength"] = ramp.color_ramp.elements, bg.inputs["Strength"]

    mats = dict(
        carnation=mat_principled("carnation", hexc("#f4859b"), 0.55),
        leaf=mat_principled("leaf", hexc("#4f8c46"), 0.6),
        petal=mat_principled("petal", hexc("#f48fb1"), 0.5, emit=hexc("#ffb0c0"), strength=0.06),
        mountain=mat_principled("mountain", hexc("#1c1d2c"), 0.9),
        reed=mat_principled("reed", hexc("#1e2a22"), 0.7),
        stone=mat_principled("stone", hexc("#2a2a30"), 0.5),
    )
    mats["carnation"].node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.3

    # the lake: a large still water plane; the ripple maps move its surface
    R["rip"] = Ripples()
    R["img_a"], R["img_b"] = _map_image("ripples_a", A_RES), _map_image("ripples_b", B_RES)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -150, 0.0))
    lake = bpy.context.object
    lake.scale = (700, 700, 1)
    wm = mat_water(R["img_a"], R["img_b"])
    lake.data.materials.append(wm)
    R["breeze"] = [n for n in wm.node_tree.nodes if n.type == "MATH" and abs(n.inputs[1].default_value - 0.004) < 1e-6][0].inputs[1]

    # mountain ridges round the lake in three layers, the farther ones paler in the haze
    R["ridges"] = []
    for li, (dist, hmax, seed) in enumerate(((150.0, 34.0, 1), (240.0, 58.0, 2), (380.0, 95.0, 3))):
        m = mat_principled("ridge%d" % li, hexc("#14152a"), 0.95)
        R["ridges"].append((li, m.node_tree.nodes["Principled BSDF"]))
        _ridge("ridge%d" % li, dist, hmax, seed, m)
    for side in (-1, 1):
        for k in range(160):
            x = side * (11 + 9 * rng.random() ** 1.5)
            y = 10 - 70 * rng.random()
            hgt = 0.8 + 1.4 * rng.random()
            bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.025, radius2=0.002, depth=hgt,
                                            location=(x, y, hgt / 2 - 0.05),
                                            rotation=(rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0))
            bpy.context.object.data.materials.append(mats["reed"])
        for k in range(10):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1,
                                                  location=(side * (12 + 6 * rng.random()), 8 - 60 * rng.random(), -0.2))
            o = bpy.context.object
            o.scale = (0.6 + rng.random(), 0.5 + rng.random(), 0.35 + 0.3 * rng.random())
            o.data.materials.append(mats["stone"])

    # the mist on the water (volumetric), lifting with the dawn
    bpy.ops.mesh.primitive_cube_add(location=(0, -80, 1.0))
    fog = bpy.context.object
    fog.scale = (120, 140, 1.0)
    fm = bpy.data.materials.new("mist")
    fm.use_nodes = True
    fm.node_tree.nodes.remove(fm.node_tree.nodes["Principled BSDF"])
    vol = fm.node_tree.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.82, 0.84, 0.92, 1)
    fm.node_tree.links.new(vol.outputs[0], fm.node_tree.nodes["Material Output"].inputs["Volume"])
    fog.data.materials.append(fm)
    R["mist"], R["mist_obj"] = vol.inputs["Density"], fog

    # rain: thin streaks in nine point clouds (one per campaign colour, cool grey before the dawn)
    R["rain"] = []
    g = np.random.default_rng(5)
    for c in NINE:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.004, depth=0.4, vertices=6)
        streak = bpy.context.object
        m = mat_principled("rain_" + c, hexc("#aebbd4"), 0.1, emit=hexc("#aebbd4"), strength=0.1)
        streak.data.materials.append(m)
        R["rain"].append((_point_cloud("rain_" + c, 320, streak), m.node_tree.nodes["Principled BSDF"], c,
                          g.random((320, 3))))

    # floating carnations where the first two rings met, drifting slowly; petals on the water
    tpl = carnation_template(mats)
    R["carnations"] = []
    mx, my = MEET_XY
    for k in range(26):
        o = tpl.copy()
        o.data = tpl.data
        bpy.context.collection.objects.link(o)
        a, r = rng.uniform(0, 6.28), 0.4 + 3.0 * rng.random() ** 0.7
        R["carnations"].append((o, mx + r * math.cos(a), my + r * math.sin(a), rng.uniform(0, 6.28), rng.random()))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
    petal = bpy.context.object
    petal.scale = (0.04, 0.026, 0.004)
    bpy.ops.object.transform_apply(scale=True)
    petal.data.materials.append(mats["petal"])
    R["petals"] = _point_cloud("petals", 360, petal)
    R["petal_seed"] = g.random((360, 4))
    # a warm light where the first two rings met, so the carnations glow softly there
    ml = bpy.data.lights.new("meeting", "POINT")
    ml.color = lin("#ffe2c0")
    ml.shadow_soft_size = 1.0
    mo = bpy.data.objects.new("meeting", ml)
    mo.location = (MEET_XY[0], MEET_XY[1] + 1.0, 1.2)
    mo.visible_glossy = False
    bpy.context.collection.objects.link(mo)
    R["meet_light"] = ml

    # camera with depth of field
    camd = bpy.data.cameras.new("cam")
    camd.lens = 30
    camd.dof.use_dof = True
    camd.dof.aperture_fstop = 2.4
    cam = bpy.data.objects.new("cam", camd)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    R["cam"] = cam

    # the kind words: lit 3D lettering standing over the place its drop fell, rising out of the water
    R["words"] = {}
    for k, (w0, dur, col, glow, lines, (x, y)) in WORDS.items():
        cl, _ = camera_at(w0 + 1.5 + dur * 0.5)
        size = 0.58 if len(lines) > 1 else 0.66
        ph = add_text(lines, F_PHRASE, size, "word_" + k)
        lab = add_text([k.upper()], F_LABEL, 0.26, "label_" + k)
        lt = bpy.data.lights.new("glow_" + k, "POINT")
        lt.color = lin(glow)
        lt.shadow_soft_size = 1.5
        lo = bpy.data.objects.new(lt.name, lt)
        lo.visible_glossy = False                          # it lights the mist and lake, but makes no blob in the water
        bpy.context.collection.objects.link(lo)
        # the falling drop itself: a small bright bead of the word's colour
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, segments=16, ring_count=8)
        bead = bpy.context.object
        bead.data.materials.append(mat_principled("bead_" + k, hexc(glow), 0.2, emit=hexc(glow), strength=40.0))
        R["words"][k] = (ph, lab, lt, lo, bead, cl, len(lines))

    mm = mat_principled("moon", hexc("#fff4e0"), 1.0, emit=hexc("#fff1dc"), strength=0.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=6, location=(-55, -320, 88), segments=48, ring_count=24)
    bpy.context.object.data.materials.append(mm)
    R["moon_obj"] = bpy.context.object
    R["moon"] = mm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    sun = bpy.data.lights.new("dawn", "SUN")
    so = bpy.data.objects.new("dawn", sun)
    so.rotation_euler = (math.radians(84), 0, math.radians(180))
    bpy.context.collection.objects.link(so)
    R["sun"] = sun
    gm = mat_principled("dawnglow", hexc("#ffe6c8"), 1.0, emit=hexc("#ffd6b0"), strength=0.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, -420, -4))
    o = bpy.context.object
    o.scale = (90, 2, 22)
    o.data.materials.append(gm)
    R["dawn_glow"] = gm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]

    try:
        sys.path.insert(0, os.path.join(ROOT, "engine"))
        from music_react_s04 import React
        R["rx"] = React(60, int(234.5 * 60) + 2)
    except Exception as e:
        print("music layer unavailable:", e)
        R["rx"] = None
    for m in bpy.data.materials:                          # emissive surfaces glow but are not sampled as lights
        if m.name not in ("dawnglow", "moon"):
            m.cycles.emission_sampling = "NONE"
    return R


def apply(R, t):
    st = state(t)
    rx = R["rx"]
    loud = 0.0 if rx is None else rx.loud(t)
    pulse = 0.0 if rx is None else 0.5 * rx.downbeat(t) + 0.3 * rx.env("other", t)
    dw = st["dawn"]
    sky = R["sky"]
    sky[0].color = mixc("#2c3a66", "#f6cdb8", dw)
    sky[1].color = mixc("#03061a", "#6a6aa8", dw)
    sky[2].color = mixc("#10183a", "#e8bcc4", dw)
    R["sky_strength"].default_value = 0.55 + 0.9 * dw + 0.12 * loud
    R["dawn_glow"].default_value = 0.3 + 7.0 * dw * dw
    R["moon"].default_value = 9.0 * (1.0 - ss(0.25, 0.6, dw))
    R["moon_obj"].hide_render = dw > 0.6                  # the moon has set behind the far ridge by dawn
    R["moon_obj"].location.z = 88.0 - 50.0 * ss(0.2, 0.6, dw)
    R["breeze"].default_value = 0.003 + 0.016 * st["rain"]   # far rain roughens the water, breaking the reflections
    for li, bsdf in R["ridges"]:                          # the farther the ridge, the more it melts into the sky
        near, far = mixc("#0b0c1c", "#3c3350", dw), mixc("#2a3050", "#d8b8c0", dw)
        k = (0.0, 0.45, 0.8)[li]
        bsdf.inputs["Base Color"].default_value = tuple(a + (b - a) * k for a, b in zip(near, far))
        bsdf.inputs["Emission Color"].default_value = tuple(a + (b - a) * k for a, b in zip(near, far))
        bsdf.inputs["Emission Strength"].default_value = (0.0, 0.25, 0.6)[li] * (0.4 + 0.6 * dw)
    R["sun"].energy = 0.12 + 2.2 * dw
    R["sun"].color = tuple(a + (b - a) * dw for a, b in zip((0.6, 0.7, 1.0), (1.0, 0.86, 0.72)))
    R["mist"].default_value = 0.035 * st["mist"]
    R["mist_obj"].location.z = st["mist_h"] * 0.6
    R["mist_obj"].scale.z = st["mist_h"]

    # the ripples: the rain's rings near the camera, the kind words' rings across the lake
    rip = R["rip"]
    ha = rip.rain_map(t, lambda tt: state(tt)["rain"])
    pa = np.zeros((A_RES, A_RES, 4), np.float32)
    pa[..., 0] = ha
    pa[..., 3] = 1.0
    R["img_a"].pixels.foreach_set(pa.ravel())
    R["img_a"].update()
    hb, gb = rip.big_map(t)
    pb = np.zeros((B_RES, B_RES, 4), np.float32)
    pb[..., :3] = gb * (1.0 + 0.3 * pulse)
    pb[..., 3] = hb
    R["img_b"].pixels.foreach_set(pb.ravel())
    R["img_b"].update()

    cl, tgt = camera_at(t)
    # rain streaks falling around the camera; at dawn they take the nine colours
    nrain = st["rain"]
    for (obj, bsdf, c, sd) in R["rain"]:
        n_on = int(len(sd) * min(1.0, nrain))
        x = cl.x - 14 + 28 * sd[:, 0]
        y = cl.y - 3 - (((sd[:, 1] * 34) - (cl.y % 34)) % 34)
        z = 12 - ((sd[:, 2] * 12 + 8.0 * t) % 12)
        pts = np.stack([x, y, z], 1)
        pts[n_on:] = (0, 0, -500)
        obj.data.vertices.foreach_set("co", pts.astype(np.float32).ravel())
        obj.data.update()
        k = st["color_rain"]
        col = mixc("#aebbd4", c, k)
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Emission Color"].default_value = col
        bsdf.inputs["Emission Strength"].default_value = 0.1 + 0.25 * st["dawn"] + 0.9 * k

    # carnations surface and drift on the gentle swell
    bloom = st["bloom"]
    R["meet_light"].energy = 120.0 * bloom * (1.0 + 0.3 * pulse)
    for o, x, y, ph, sz in R["carnations"]:
        s_ = (0.2 + 0.9 * sz) * bloom
        o.hide_render = s_ < 0.02
        o.scale = (s_, s_, s_)
        o.location = (x + 0.15 * math.sin(0.13 * t + ph), y + 0.15 * math.cos(0.11 * t + ph), 0.02 + 0.015 * math.sin(1.3 * t + ph))
        o.rotation_euler = (0, 0, ph + 0.05 * t)
    sd = R["petal_seed"]
    n_on = int(len(sd) * st["petals"])
    x = -8 + 16 * sd[:, 0] + 0.4 * np.sin(0.1 * t + sd[:, 3] * 6.28)
    y = -26 + 20 * sd[:, 1] + 0.4 * np.cos(0.08 * t + sd[:, 3] * 6.28)
    z = 0.01 + 0.004 * np.sin(1.1 * t + sd[:, 2] * 6.28)
    pts = np.stack([x, y, z], 1)
    pts[n_on:] = (0, 0, -500)
    R["petals"].data.vertices.foreach_set("co", pts.astype(np.float32).ravel())
    R["petals"].data.update()

    cam = R["cam"]
    cam.location = cl
    look_at(cam, tgt)
    cam.data.dof.focus_distance = max(4.0, (tgt - cl).length * 0.8)

    for k, (ph, lab, lt, lo, bead, cfix, nl) in R["words"].items():
        w0, dur, col, glow, lines, (x, y) = WORDS[k]
        v = st["words"][k]
        rise = ss(w0 + 0.6, w0 + 2.4, t)
        base = Vector((x, y, 0.4 + 2.4 * rise))
        ph.location = base
        lab.location = base + Vector((0, 0, 0.58 * nl + 0.32))
        face_camera(ph, cfix)
        face_camera(lab, cfix)
        for o, e in ((ph, 7.0), (lab, 6.0)):
            o.hide_render = v <= 0.01
            b = o.data.materials[0].node_tree.nodes["Principled BSDF"]
            b.inputs["Emission Color"].default_value = hexc(glow)
            b.inputs["Emission Strength"].default_value = e * v
        lo.location = base + Vector((0, 0.6, 0.2))
        lt.energy = 260.0 * v
        # the drop falls for 1.2 s before its ring
        fall = (t - (w0 - 1.2)) / 1.2
        bead.hide_render = not (0.0 <= fall <= 1.0)
        bead.location = (x, y, 9.0 * (1.0 - min(max(fall, 0.0), 1.0)) ** 1.6 + 0.05)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=float, nargs="*", default=[])
    ap.add_argument("--frames", type=int, nargs=2, default=None)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--out", required=True)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--res", default="1920x1080")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    res = tuple(int(x) for x in a.res.split("x"))
    R = build(a.samples, res)
    sc = R["sc"]
    jobs = [(t, a.out.replace("{t}", "%g" % t)) for t in a.t]
    if a.frames:
        os.makedirs(a.out, exist_ok=True)
        jobs += [(f / a.fps, os.path.join(a.out, "f%06d.png" % f)) for f in range(a.frames[0], a.frames[1] + 1)
                 if not os.path.exists(os.path.join(a.out, "f%06d.png" % f))]
    for t, path in jobs:
        t0 = time.time()
        apply(R, t)
        t1 = time.time()
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("frame t=%.3f apply %.1fs render %.1fs" % (t, t1 - t0, time.time() - t1), flush=True)


if __name__ == "__main__":
    main()
