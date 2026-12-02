"""Song 02, The Rose: "The Moonlit Rose Garden" (Blender 3D, Anthony's choice of 2026-12-02).

A vast rose garden lies frozen under snow and moonlight. One rose glows warm with a mother's love; its warmth spreads
through the garden to the music, thawing the frost and opening the roses and carnations in waves, then out over the
hills to the whole world. Respect, Inclusiveness and Encouragement form as words of light inside the scene.

Everything is built from code here (no downloaded assets). One number, the love radius, drives the thaw: every
material reads its distance from the first rose and turns from frost to bloom inside the radius.

    blender -b --factory-startup -P engine/styles/s02_garden/garden_s02.py -- --stills 1,2,3 --out DIR [--res 1080p]
"""
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
FONTS = os.path.join(ROOT, "fonts")

RES = {"1080p": (1920, 1080), "540p": (960, 540), "360p": (640, 360)}

# exact campaign wording and colours (engine/p3d/words.py)
WORDS = {
    "respect": ("RESPECT", ["“I’d love to hear more", "about your thoughts.”"], "#667AF6"),
    "inclusiveness": ("INCLUSIVENESS", ["“It’s okay. I understand.”"], "#5ABA5A"),
    "encouragement": ("ENCOURAGEMENT", ["“I’ll pray (or root) for you.", "Everything will go well.”"], "#9E6AF6"),
}


def hexrgb(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(x ** 2.2 for x in c) + (a,)                     # sRGB to linear


# ----------------------------------------------------------------------------------------------------------- materials
class Mats:
    """Shared materials. Frost-to-bloom materials read the love radius (R) and its soft edge from one node group."""

    def __init__(self):
        self.love = self._love_group()
        self.values = {}

    def _love_group(self):
        g = bpy.data.node_groups.new("Love", "ShaderNodeTree")
        g.interface.new_socket("Bloom", in_out="OUTPUT", socket_type="NodeSocketFloat")
        g.interface.new_socket("Edge", in_out="OUTPUT", socket_type="NodeSocketFloat")
        n, l = g.nodes, g.links
        geo = n.new("ShaderNodeNewGeometry")
        r = n.new("ShaderNodeValue"); r.name = "R"; r.outputs[0].default_value = 0.0
        soft = n.new("ShaderNodeValue"); soft.name = "Soft"; soft.outputs[0].default_value = 3.0
        hold = n.new("ShaderNodeAttribute"); hold.attribute_type = "OBJECT"; hold.attribute_name = "hold"
        # distance in the ground plane from the first rose, plus a little noise so the front is organic
        sep = n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Position"], sep.inputs[0])
        comb = n.new("ShaderNodeCombineXYZ")
        l.new(sep.outputs[0], comb.inputs[0]); l.new(sep.outputs[1], comb.inputs[1])
        ln = n.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; l.new(comb.outputs[0], ln.inputs[0])
        nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 3
        l.new(geo.outputs["Position"], nz.inputs["Vector"])
        nzm = n.new("ShaderNodeMath"); nzm.operation = "MULTIPLY_ADD"
        l.new(nz.outputs[0], nzm.inputs[0]); nzm.inputs[1].default_value = 4.0; nzm.inputs[2].default_value = -2.0
        d = n.new("ShaderNodeMath"); d.operation = "ADD"; l.new(ln.outputs["Value"], d.inputs[0]); l.new(nzm.outputs[0], d.inputs[1])
        diff = n.new("ShaderNodeMath"); diff.operation = "SUBTRACT"; l.new(r.outputs[0], diff.inputs[0]); l.new(d.outputs[0], diff.inputs[1])
        div = n.new("ShaderNodeMath"); div.operation = "DIVIDE"; div.use_clamp = True
        l.new(diff.outputs[0], div.inputs[0]); l.new(soft.outputs[0], div.inputs[1])
        # objects held back (the shut rose) multiply their bloom by (1 - hold)
        inv = n.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
        l.new(hold.outputs["Fac"], inv.inputs[1])
        bloom = n.new("ShaderNodeMath"); bloom.operation = "MULTIPLY"; l.new(div.outputs[0], bloom.inputs[0]); l.new(inv.outputs[0], bloom.inputs[1])
        # the travelling front: a bright band just inside the radius
        e1 = n.new("ShaderNodeMath"); e1.operation = "PINGPONG"; e1.inputs[1].default_value = 0.5
        l.new(div.outputs[0], e1.inputs[0])
        e2 = n.new("ShaderNodeMath"); e2.operation = "MULTIPLY"; e2.inputs[1].default_value = 2.0; e2.use_clamp = True
        l.new(e1.outputs[0], e2.inputs[0])
        e3 = n.new("ShaderNodeMath"); e3.operation = "MULTIPLY"; l.new(e2.outputs[0], e3.inputs[0]); l.new(inv.outputs[0], e3.inputs[1])
        out = n.new("NodeGroupOutput")
        l.new(bloom.outputs[0], out.inputs["Bloom"]); l.new(e3.outputs[0], out.inputs["Edge"])
        return g

    def set_love(self, radius, soft):
        self.love.nodes["R"].outputs[0].default_value = radius
        self.love.nodes["Soft"].outputs[0].default_value = soft

    def value(self, mat, name, v):
        mat.node_tree.nodes[name].outputs[0].default_value = v

    @staticmethod
    def new(name):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        for x in list(nt.nodes):
            nt.nodes.remove(x)
        return m, nt.nodes, nt.links

    def thaw(self, name, frost, bloom, glow=0.0, rough=0.45, sss=0.0, frost_spark=True):
        """A surface that is frosted outside the love radius and its own colour inside, glowing at the front."""
        m, n, l = self.new(name)
        lg = n.new("ShaderNodeGroup"); lg.node_tree = self.love
        bsdf = n.new("ShaderNodeBsdfPrincipled")
        mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs["A"].default_value = frost; mix.inputs["B"].default_value = bloom
        # per-object colour variation
        rnd = n.new("ShaderNodeObjectInfo")
        hue = n.new("ShaderNodeHueSaturation"); hue.inputs["Saturation"].default_value = 1.0
        hv = n.new("ShaderNodeMapRange"); hv.inputs["To Min"].default_value = 0.47; hv.inputs["To Max"].default_value = 0.53
        l.new(rnd.outputs["Random"], hv.inputs["Value"]); l.new(hv.outputs[0], hue.inputs["Hue"])
        l.new(mix.outputs["Result"], hue.inputs["Color"])
        l.new(lg.outputs["Bloom"], mix.inputs["Factor"])
        l.new(hue.outputs["Color"], bsdf.inputs["Base Color"])
        rmix = n.new("ShaderNodeMapRange"); rmix.inputs["To Min"].default_value = 0.18; rmix.inputs["To Max"].default_value = rough
        l.new(lg.outputs["Bloom"], rmix.inputs["Value"]); l.new(rmix.outputs[0], bsdf.inputs["Roughness"])
        if sss:
            bsdf.inputs["Subsurface Weight"].default_value = sss
            bsdf.inputs["Subsurface Radius"].default_value = (0.4, 0.1, 0.1)
        # glow: a warm front plus a steady inner glow once bloomed
        em = n.new("ShaderNodeMath"); em.operation = "MULTIPLY_ADD"
        l.new(lg.outputs["Edge"], em.inputs[0]); em.inputs[1].default_value = 1.5 + glow
        l.new(lg.outputs["Bloom"], em.inputs[2])
        em2 = n.new("ShaderNodeMath"); em2.operation = "MULTIPLY"; em2.inputs[1].default_value = 0.18 + 0.3 * glow
        l.new(em.outputs[0], em2.inputs[0])
        l.new(hue.outputs["Color"], bsdf.inputs["Emission Color"])
        l.new(em2.outputs[0], bsdf.inputs["Emission Strength"])
        if frost_spark:                                           # glints in the frost under the moon
            vor = n.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 90
            geo = n.new("ShaderNodeNewGeometry"); l.new(geo.outputs["Position"], vor.inputs["Vector"])
            sp = n.new("ShaderNodeMapRange"); sp.inputs["From Min"].default_value = 0.0; sp.inputs["From Max"].default_value = 0.06
            sp.inputs["To Min"].default_value = 0.05; sp.inputs["To Max"].default_value = rough
            l.new(vor.outputs["Distance"], sp.inputs["Value"])
            mx = n.new("ShaderNodeMix"); l.new(lg.outputs["Bloom"], mx.inputs["Factor"])
            l.new(sp.outputs[0], mx.inputs["A"]); l.new(rmix.outputs[0], mx.inputs["B"])
            l.new(mx.outputs["Result"], bsdf.inputs["Roughness"])
            bsdf.inputs["Specular IOR Level"].default_value = 0.8
        out = n.new("ShaderNodeOutputMaterial"); l.new(bsdf.outputs[0], out.inputs[0])
        return m

    def emit(self, name, colour, strength):
        m, n, l = self.new(name)
        e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = colour; e.inputs[1].default_value = strength
        v = n.new("ShaderNodeValue"); v.name = "Alpha"; v.outputs[0].default_value = 1.0
        tr = n.new("ShaderNodeBsdfTransparent")
        mx = n.new("ShaderNodeMixShader"); l.new(v.outputs[0], mx.inputs[0])
        l.new(tr.outputs[0], mx.inputs[1]); l.new(e.outputs[0], mx.inputs[2])
        out = n.new("ShaderNodeOutputMaterial"); l.new(mx.outputs[0], out.inputs[0])
        m.surface_render_method = "BLENDED"
        return m

    def snow(self):
        """The ground: moonlit snow with sparkles that melts to green grass inside the love radius."""
        m, n, l = self.new("Snow")
        lg = n.new("ShaderNodeGroup"); lg.node_tree = self.love
        geo = n.new("ShaderNodeNewGeometry")
        bsdf = n.new("ShaderNodeBsdfPrincipled")
        nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 6
        l.new(geo.outputs["Position"], nz.inputs["Vector"])
        grass = n.new("ShaderNodeMix"); grass.data_type = "RGBA"
        grass.inputs["A"].default_value = hexrgb("#24451F"); grass.inputs["B"].default_value = hexrgb("#558F42")
        l.new(nz.outputs["Fac"], grass.inputs["Factor"])
        mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs["A"].default_value = hexrgb("#DCE6FA")
        l.new(grass.outputs["Result"], mix.inputs["B"])
        # snow melts unevenly: the noise pushes the melt line around
        mt = n.new("ShaderNodeMath"); mt.operation = "MULTIPLY_ADD"
        l.new(lg.outputs["Bloom"], mt.inputs[0]); mt.inputs[1].default_value = 1.4; l.new(nz.outputs["Fac"], mt.inputs[2])
        mr2 = n.new("ShaderNodeMapRange"); mr2.inputs["From Min"].default_value = 1.05; mr2.inputs["From Max"].default_value = 1.45
        l.new(mt.outputs[0], mr2.inputs["Value"])
        l.new(mr2.outputs[0], mix.inputs["Factor"])
        l.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Subsurface Weight"].default_value = 0.25
        bsdf.inputs["Subsurface Radius"].default_value = (0.6, 0.7, 1.0)
        vor = n.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 900
        l.new(geo.outputs["Position"], vor.inputs["Vector"])
        sp = n.new("ShaderNodeMapRange"); sp.inputs["From Max"].default_value = 0.05
        sp.inputs["To Min"].default_value = 0.12; sp.inputs["To Max"].default_value = 0.55
        l.new(vor.outputs["Distance"], sp.inputs["Value"])
        rr = n.new("ShaderNodeMix"); l.new(mr2.outputs[0], rr.inputs["Factor"])
        l.new(sp.outputs[0], rr.inputs["A"]); rr.inputs["B"].default_value = 0.8
        l.new(rr.outputs["Result"], bsdf.inputs["Roughness"])
        bsdf.inputs["Specular IOR Level"].default_value = 0.9
        # warm light washing over the ground at the front
        em = n.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 0.5
        l.new(lg.outputs["Edge"], em.inputs[0])
        bsdf.inputs["Emission Color"].default_value = hexrgb("#FFC98A")
        l.new(em.outputs[0], bsdf.inputs["Emission Strength"])
        bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
        l.new(nz.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs[0], bsdf.inputs["Normal"])
        out = n.new("ShaderNodeOutputMaterial"); l.new(bsdf.outputs[0], out.inputs[0])
        return m


# --------------------------------------------------------------------------------------------------------- geometry
def mesh_obj(name, verts, faces, mat=None, smooth=True, coll=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        me.shade_smooth()
    if mat:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def petal_grid(nu, nv):
    faces = []
    for j in range(nv - 1):
        for i in range(nu - 1):
            a = j * nu + i
            faces.append((a, a + 1, a + nu + 1, a + nu))
    return faces


def rose_head(rng, petals=22, nu=7, nv=9, opened=0.0, scale=1.0, classic=False):
    """A rose bloom. Each petal is a curved shell wrapped round the centre on the golden angle: the inner ones stand
    up and close into a spiral bud, the outer ones lean out and roll back at the tip. `opened` 0 (bud) to 1."""
    verts, faces = [], []
    grid = petal_grid(nu, nv)
    GA = 2.39996323
    for k in range(petals):
        f = (k + 0.5) / petals                                   # 0 inner, 1 outer
        span = math.radians(120 + 30 * f)                        # how far round the centre the petal wraps
        L = (0.55 + 0.55 * f ** 0.6) * scale * rng.uniform(0.9, 1.08)
        r0 = (0.04 + 0.22 * f ** 0.8) * scale                    # where the petal leaves the centre
        lean = math.radians(4 + (10 + 42 * opened) * f ** 1.4)  # outward lean of the petal
        if classic:                                              # a tall, closed-centred show rose
            lean = math.radians(2 + (6 + 34 * opened) * f ** 2.2)
            L *= 1.0 + 0.25 * (1 - f)
        roll = (0.15 + 0.85 * opened) * f ** 1.5                 # backwards roll of the tip
        rot = k * GA + rng.uniform(-0.12, 0.12)
        base = len(verts)
        for j in range(nv):
            v = j / (nv - 1)
            # height and radius along the petal: rises, leaning out, then rolls back at the rim
            ang = lean + roll * 1.6 * v ** 2.2
            # a bowl, not a cone: the petal swells out quickly from the base, then rises
            rr = r0 + L * (1.25 * math.sin(lean) * math.sin(0.5 * math.pi * v) ** 0.75 + 0.25 * roll * v ** 2.5)
            zz = L * math.cos(lean) * v ** 1.1 - 0.35 * L * roll * v ** 3
            wv = math.sin(math.pi * min(1.0, 0.18 + 0.82 * v)) ** 0.6   # narrow base, round top
            for i in range(nu):
                u = (i / (nu - 1)) * 2 - 1
                phi = rot + u * span * 0.5 * (0.35 + 0.65 * wv)
                rim = 1.0 + 0.10 * (1 - u * u) * v                      # the middle of the petal bulges outward
                rad = rr * rim + 0.02 * scale * abs(u) * v               # edges flare a touch
                z = zz - 0.06 * L * abs(u) ** 2 * v - 0.02 * L * k / petals + 0.015 * L * math.sin(7 * u + k) * v ** 2
                verts.append((rad * math.cos(phi), rad * math.sin(phi), z))
        faces += [tuple(base + q for q in fc) for fc in grid]
    return verts, faces


def carnation_head(rng, scale=1.0):
    """A carnation: many narrow ruffled petals in a dome."""
    verts, faces = [], []
    nu, nv = 5, 6
    grid = petal_grid(nu, nv)
    GA = 2.39996323
    for k in range(34):
        f = k / 33
        L = (0.25 + 0.45 * f) * scale
        W = (0.30 + 0.25 * f) * scale
        tilt = math.radians(10 + 75 * f)
        rot = k * GA
        base = len(verts)
        for j in range(nv):
            v = j / (nv - 1)
            for i in range(nu):
                u = (i / (nu - 1)) * 2 - 1
                ruff = 0.06 * scale * math.sin(9 * u + 5 * v + k) * v
                x, y, z = u * W * 0.5 * (0.4 + v), v * L, ruff
                ct, st = math.cos(tilt), math.sin(tilt)
                yy, zz = y * st - z * ct, y * ct + z * st
                cr, sr = math.cos(rot), math.sin(rot)
                verts.append((yy * cr - x * sr, yy * sr + x * cr, zz))
        faces += [tuple(base + q for q in fc) for fc in grid]
    return verts, faces


def leaf(scale=1.0):
    nu, nv = 5, 7
    verts = []
    for j in range(nv):
        v = j / (nv - 1)
        w = 0.45 * math.sin(math.pi * v) * scale
        for i in range(nu):
            u = (i / (nu - 1)) * 2 - 1
            verts.append((u * w, v * scale * 1.1, -0.12 * scale * u * u + 0.15 * scale * v * v))
    return verts, petal_grid(nu, nv)


def icosphere(r, sub=2):
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7),
         (9, 8, 1)]
    v = [Vector(p).normalized() for p in v]
    for _ in range(sub):
        cache, nf = {}, []

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                v.append((v[a] + v[b]).normalized()); cache[k] = len(v) - 1
            return cache[k]
        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        f = nf
    return [tuple(p * r) for p in v], f


def transform(verts, m):
    return [tuple(m @ Vector(v)) for v in verts]


def add_shape(ob, closed_verts, open_verts):
    ob.shape_key_add(name="Bud")
    k = ob.shape_key_add(name="Open")
    for i, v in enumerate(open_verts):
        k.data[i].co = v
    return k


def stem_path(base, top, bend, segs=6, r=0.035):
    """A thin tapering tube from base to top with a gentle bend."""
    verts, faces = [], []
    ring = 6
    for s in range(segs + 1):
        t = s / segs
        p = base.lerp(top, t) + bend * math.sin(math.pi * t)
        rr = r * (1.2 - 0.5 * t)
        for k in range(ring):
            a = 2 * math.pi * k / ring
            verts.append((p.x + rr * math.cos(a), p.y + rr * math.sin(a), p.z))
    for s in range(segs):
        for k in range(ring):
            a, b = s * ring + k, s * ring + (k + 1) % ring
            faces.append((a, b, b + ring, a + ring))
    return verts, faces


class Garden:
    def __init__(self, seed=2):
        self.rng = random.Random(seed)
        self.M = Mats()
        self.bushes = []          # (object, shape key, distance)
        self.words = {}
        self.coll = bpy.context.scene.collection

    # ---- the world ----------------------------------------------------------------------------------------------
    def world(self):
        w = bpy.data.worlds.new("Night")
        bpy.context.scene.world = w
        w.use_nodes = True
        n, l = w.node_tree.nodes, w.node_tree.links
        for x in list(n):
            n.remove(x)
        tc = n.new("ShaderNodeTexCoord")
        sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Generated"], sep.inputs[0])
        ramp = n.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = hexrgb("#1B2547")
        ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = hexrgb("#070B1C")
        e = ramp.color_ramp.elements.new(0.52); e.color = hexrgb("#2A3566")
        l.new(sep.outputs["Z"], ramp.inputs[0])
        self.sky_ramp = ramp
        # stars
        vor = n.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 420
        vor.feature = "F1"
        l.new(tc.outputs["Generated"], vor.inputs["Vector"])
        st = n.new("ShaderNodeMapRange"); st.inputs["From Min"].default_value = 0.0; st.inputs["From Max"].default_value = 0.035
        st.inputs["To Min"].default_value = 1.0; st.inputs["To Max"].default_value = 0.0
        l.new(vor.outputs["Distance"], st.inputs["Value"])
        pw = n.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 6
        l.new(st.outputs[0], pw.inputs[0])
        hz = n.new("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = 0.5; hz.inputs["From Max"].default_value = 0.56
        l.new(sep.outputs["Z"], hz.inputs["Value"])
        sm = n.new("ShaderNodeMath"); sm.operation = "MULTIPLY"; l.new(pw.outputs[0], sm.inputs[0]); l.new(hz.outputs[0], sm.inputs[1])
        sm2 = n.new("ShaderNodeMath"); sm2.operation = "MULTIPLY"; sm2.inputs[1].default_value = 6.0
        l.new(sm.outputs[0], sm2.inputs[0])
        add = n.new("ShaderNodeMix"); add.data_type = "RGBA"; add.blend_type = "ADD"
        add.inputs["Factor"].default_value = 1.0
        l.new(ramp.outputs[0], add.inputs["A"])
        sc = n.new("ShaderNodeCombineColor"); l.new(sm2.outputs[0], sc.inputs[0]); l.new(sm2.outputs[0], sc.inputs[1]); l.new(sm2.outputs[0], sc.inputs[2])
        l.new(sc.outputs[0], add.inputs["B"])
        bg = n.new("ShaderNodeBackground"); bg.inputs[1].default_value = 1.0
        l.new(add.outputs["Result"], bg.inputs[0])
        out = n.new("ShaderNodeOutputWorld"); l.new(bg.outputs[0], out.inputs[0])

    def moon(self):
        sun = bpy.data.lights.new("Moonlight", "SUN")
        sun.energy = 1.6
        sun.color = (0.62, 0.72, 1.0)
        sun.angle = math.radians(1.5)
        ob = bpy.data.objects.new("Moonlight", sun)
        self.coll.objects.link(ob)
        ob.rotation_euler = Euler((math.radians(58), 0, math.radians(25)))
        self.moonlight = sun
        rim = bpy.data.lights.new("MoonRim", "SUN"); rim.energy = 1.2; rim.color = (0.55, 0.65, 1.0)
        rim.angle = math.radians(3)
        ro = bpy.data.objects.new("MoonRim", rim); self.coll.objects.link(ro)
        ro.rotation_euler = Euler((math.radians(70), 0, math.radians(195)))
        # the moon disc, far away behind the garden
        mat = self.M.emit("MoonDisc", hexrgb("#EEF1FF"), 9.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=14, location=(-70, 300, 70), segments=48, ring_count=24)
        mo = bpy.context.active_object; mo.name = "Moon"; mo.data.materials.append(mat)
        self.moon_obj = mo

    def ground(self):
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=220, size=320, location=(0, 0, 0))
        g = bpy.context.active_object
        g.name = "Ground"
        tex = bpy.data.textures.new("Drifts", "CLOUDS"); tex.noise_scale = 9.0
        d = g.modifiers.new("Drifts", "DISPLACE"); d.texture = tex; d.strength = 0.9; d.mid_level = 0.5
        # far hills rise around the garden
        bm_hills = []
        for v in g.data.vertices:
            x, y = v.co.x, v.co.y
            r = math.hypot(x, y)
            hill = max(0.0, r - 55) ** 1.2 * 0.07 * (0.7 + 0.3 * math.sin(x * 0.05 + 1.3) * math.cos(y * 0.04))
            v.co.z += hill + 0.35 * math.exp(-(r / 2.2) ** 2)
        g.data.shade_smooth()
        g.data.materials.append(self.M.snow())
        self.ground_obj = g

    def height(self, x, y):
        r = math.hypot(x, y)
        return (max(0.0, r - 55) ** 1.2 * 0.07 * (0.7 + 0.3 * math.sin(x * 0.05 + 1.3) * math.cos(y * 0.04))
                + 0.35 * math.exp(-(r / 2.2) ** 2))

    # ---- the flowers --------------------------------------------------------------------------------------------
    def materials(self):
        M = self.M
        frost = hexrgb("#D7E2F7")
        self.m_rose = M.thaw("Rose", frost, hexrgb("#D8294A"), glow=0.2, sss=0.35)
        self.m_rose_pink = M.thaw("RosePink", frost, hexrgb("#FFA0AE"), glow=0.2, sss=0.35)
        self.m_rose_cream = M.thaw("RoseCream", frost, hexrgb("#FFE3C4"), glow=0.25, sss=0.35)
        self.m_carn = M.thaw("Carnation", frost, hexrgb("#EE5A72"), glow=0.25, sss=0.3)
        self.m_leaf = M.thaw("Leaf", hexrgb("#B9C7E2"), hexrgb("#3E7A35"), glow=0.0, rough=0.5)
        self.m_stem = M.thaw("Stem", hexrgb("#9FAFCB"), hexrgb("#2E5A27"), glow=0.0, rough=0.6)
        # the first rose is always warm: deep rose red, lit from within
        m, n, l = M.new("HeroRose")
        b = n.new("ShaderNodeBsdfPrincipled")
        lw = n.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        cr = n.new("ShaderNodeMix"); cr.data_type = "RGBA"
        cr.inputs["A"].default_value = hexrgb("#A50F33"); cr.inputs["B"].default_value = hexrgb("#F2566E")
        l.new(lw.outputs["Facing"], cr.inputs["Factor"]); l.new(cr.outputs["Result"], b.inputs["Base Color"])
        b.inputs["Subsurface Weight"].default_value = 0.3; b.inputs["Subsurface Radius"].default_value = (0.5, 0.12, 0.1)
        b.inputs["Roughness"].default_value = 0.42
        b.inputs["Sheen Weight"].default_value = 0.4
        b.inputs["Emission Color"].default_value = hexrgb("#FF6F7E"); b.inputs["Emission Strength"].default_value = 0.15
        o = n.new("ShaderNodeOutputMaterial"); l.new(b.outputs[0], o.inputs[0])
        self.m_hero = m
        g = M.new("HeroGreen")
        gb = g[1].new("ShaderNodeBsdfPrincipled"); gb.inputs["Base Color"].default_value = hexrgb("#2F5E2A")
        gb.inputs["Roughness"].default_value = 0.5
        go = g[1].new("ShaderNodeOutputMaterial"); g[2].new(gb.outputs[0], go.inputs[0])
        self.m_hero_green = g[0]

    def bush(self, x, y, heads, kind, scale=1.0, petals=20, name="Bush", register=True, opened=0.0, nu=7, nv=9, leaves=3):
        rng = self.rng
        z0 = self.height(x, y) - 0.05
        mats = {"rose": [self.m_rose, self.m_rose_pink, self.m_rose_cream], "carn": [self.m_carn]}[kind]
        bud_v, open_v, faces, mat_idx = [], [], [], []
        stem_v, stem_f, leaf_v, leaf_f = [], [], [], []
        for h in range(heads):
            a = rng.uniform(0, 2 * math.pi)
            rr = rng.uniform(0, 0.45) * scale
            hx, hy = x + rr * math.cos(a), y + rr * math.sin(a)
            top = Vector((hx, hy, z0 + rng.uniform(0.55, 1.05) * scale))
            base = Vector((x + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.1, 0.1), z0))
            sv, sf = stem_path(base, top, Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0)), r=0.03 * scale)
            o = len(stem_v); stem_v += sv; stem_f += [tuple(o + q for q in f) for f in sf]
            for _ in range(leaves):                                    # leaves along the stem
                t = rng.uniform(0.2, 0.8)
                p = base.lerp(top, t)
                m = Matrix.Translation(p) @ Euler((rng.uniform(0.6, 1.2), 0, rng.uniform(0, 6.28))).to_matrix().to_4x4()
                lv, lf = leaf(0.22 * scale)
                o = len(leaf_v); leaf_v += transform(lv, m); leaf_f += [tuple(o + q for q in f) for f in lf]
            s = scale * rng.uniform(0.17, 0.24)
            seed = rng.random()
            m = Matrix.Translation(top) @ Euler((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(0, 6.28))).to_matrix().to_4x4()
            if kind == "rose":
                vb, fb = rose_head(random.Random(seed), petals=petals, nu=nu, nv=nv, opened=max(opened, 0.35), scale=s)
                vo, _ = rose_head(random.Random(seed), petals=petals, nu=nu, nv=nv, opened=1.0, scale=s * 1.15)
            else:
                vb, fb = carnation_head(random.Random(seed), scale=s * 0.7)
                vo, _ = carnation_head(random.Random(seed), scale=s)
            o = len(bud_v)
            bud_v += transform(vb, m); open_v += transform(vo, m)
            faces += [tuple(o + q for q in f) for f in fb]
            mat_idx += [rng.randrange(len(mats))] * len(fb)
        ob = mesh_obj(name, bud_v, faces)
        for mt in mats:
            ob.data.materials.append(mt)
        for p, mi in zip(ob.data.polygons, mat_idx):
            p.material_index = mi
        key = add_shape(ob, bud_v, open_v) if register else None
        st = mesh_obj(name + "Stems", stem_v, stem_f, self.m_stem)
        lf = mesh_obj(name + "Leaves", leaf_v, leaf_f, self.m_leaf)
        for o in (ob, st, lf):
            o["hold"] = 0.0
        self._last_extra = [st, lf]
        if register:
            self.bushes.append((ob, key, math.hypot(x, y), [st, lf]))
        return ob

    # The garden plan: the first rose on a low mound at the centre; beds in rings divided by six paths; clipped
    # hedges round each ring; blossom trees round the edge; open snowfields and hills with homes beyond.
    RINGS = [(2.2, 6.2), (7.4, 13.2), (14.4, 21.0), (22.2, 30.0)]
    HEDGES = [6.8, 13.8, 21.6]
    PATHS = 6

    def on_path(self, x, y, width=0.75):
        a = math.atan2(y, x)
        k = self.PATHS
        da = abs(((a + math.pi / k) % (2 * math.pi / k)) - math.pi / k)      # angular distance to the nearest path
        return math.hypot(x, y) * math.sin(da) < width

    def variants(self, n=10):
        """Bush shapes shared by the outer beds (instanced, so the garden can be dense)."""
        lib = bpy.data.collections.new("Variants")
        bpy.context.scene.collection.children.link(lib)
        self.var = []
        for i in range(n):
            ob = self.bush(0, 0, self.rng.randint(3, 6), "carn" if i % 3 == 2 else "rose", scale=1.0, petals=18,
                           name="Var%02d" % i, register=False, opened=0.45, nu=6, nv=7, leaves=2)
            for o in [ob] + list(self._last_extra):
                for c in list(o.users_collection):
                    c.objects.unlink(o)
                lib.objects.link(o)
            self.var.append(lib)
        lib.hide_render = False
        bpy.context.view_layer.layer_collection.children["Variants"].exclude = True
        # one collection per variant so each instance picks one shape
        self.var_colls = []
        objs = list(lib.objects)
        for i in range(n):
            c = bpy.data.collections.new("Var%02d" % i)
            for o in objs:
                if o.name.startswith("Var%02d" % i):
                    c.objects.link(o)
            self.var_colls.append(c)

    def flowers(self):
        rng = self.rng
        self.variants()
        inner, outer = 0, 0
        for ri, (r0, r1) in enumerate(self.RINGS):
            r = r0 + 0.45
            while r < r1:
                circ = 2 * math.pi * r
                n = int(circ / 0.95)
                off = rng.uniform(0, 1)
                for k in range(n):
                    a = 2 * math.pi * (k + off + rng.uniform(-0.2, 0.2)) / n
                    rr = r + rng.uniform(-0.2, 0.2)
                    x, y = rr * math.cos(a), rr * math.sin(a)
                    if self.on_path(x, y):
                        continue
                    if ri == 0:                                       # nearest beds: full bushes that open
                        self.bush(x, y, rng.randint(3, 5), "carn" if rng.random() < 0.3 else "rose",
                                  scale=rng.uniform(0.9, 1.2), petals=22, name="Bush%03d" % inner)
                        inner += 1
                    else:
                        e = bpy.data.objects.new("Bed%04d" % outer, None)
                        e.instance_type = "COLLECTION"
                        e.instance_collection = self.var_colls[rng.randrange(len(self.var_colls))]
                        e.location = (x, y, self.height(x, y) - self.height(0, 0))
                        e.rotation_euler = (0, 0, rng.uniform(0, 6.3))
                        e.scale = [rng.uniform(0.85, 1.2)] * 3
                        e.visible_shadow = ri == 1                   # far beds cast no shadows (render speed)
                        self.coll.objects.link(e)
                        outer += 1
                r += 0.95
        print("garden: %d open bushes, %d bed bushes" % (inner, outer), flush=True)
        # the first rose: larger, on a low mound at the centre, with a warm light inside it
        z0 = self.height(0, 0)
        vb, fb = rose_head(random.Random(11), petals=40, nu=9, nv=12, opened=0.22, scale=0.55, classic=True)
        vo, _ = rose_head(random.Random(11), petals=40, nu=9, nv=12, opened=0.5, scale=0.6, classic=True)
        top = Vector((0, 0, z0 + 1.55))
        m = Matrix.Translation(top) @ Euler((-0.12, 0.0, 0.0)).to_matrix().to_4x4()   # nods toward the path
        ob = mesh_obj("HeroRose", transform(vb, m), fb, self.m_hero)
        self.hero_key = add_shape(ob, None, transform(vo, m))
        sv, sf = stem_path(Vector((0, 0, z0 - 0.1)), top, Vector((0.08, 0.0, 0)), segs=8, r=0.06)
        lv, lf = [], []
        for t, rz in ((0.35, 0.4), (0.55, 2.6), (0.72, 4.4)):
            mm = Matrix.Translation(Vector((0, 0, z0)).lerp(top, t)) @ Euler((1.0, 0, rz)).to_matrix().to_4x4()
            v, f = leaf(0.32)
            o = len(lv); lv += transform(v, mm); lf += [tuple(o + q for q in fc) for fc in f]
        st = mesh_obj("HeroStem", sv, sf, self.m_hero_green)
        lfo = mesh_obj("HeroLeaves", lv, lf, self.m_hero_green)
        for o in (ob, st, lfo):
            o["hold"] = 0.0
        lt = bpy.data.lights.new("HeroGlow", "POINT"); lt.energy = 120; lt.color = hexrgb("#FFE6AD")[:3]
        lt.shadow_soft_size = 0.3
        lo = bpy.data.objects.new("HeroGlow", lt); self.coll.objects.link(lo)
        lo.location = (0, -0.05, z0 + 1.95)
        self.hero = ob
        self.hero_light = lt
        self.hero_top = z0 + 1.55

    def hedges(self):
        """Low clipped hedges round each ring of beds, built from many small leafy clusters, with openings for the
        paths. Frosted in winter, deep green once the love reaches them."""
        mat = self.M.thaw("Hedge", hexrgb("#D3DDF2"), hexrgb("#2F5E2A"), glow=0.0, rough=0.7)
        rng = self.rng
        iv, iff = icosphere(1.0, 1)
        for R in self.HEDGES:
            verts, faces = [], []
            n = int(2 * math.pi * R / 0.16)
            for k in range(n):
                a = 2 * math.pi * k / n
                for row in (-0.16, 0.0, 0.16):
                    x, y = (R + row) * math.cos(a), (R + row) * math.sin(a)
                    if self.on_path(x, y, 1.0):
                        continue
                    for h in (0.18, 0.42):
                        c = Vector((x + rng.gauss(0, .03), y + rng.gauss(0, .03), self.height(x, y) + h + rng.gauss(0, .03)))
                        rr = rng.uniform(0.11, 0.17)
                        o = len(verts); verts += [tuple(c + Vector(p) * rr) for p in iv]
                        faces += [tuple(o + q for q in t) for t in iff]
            h = mesh_obj("Hedge%.0f" % R, verts, faces, mat)
            h["hold"] = 0.0

    def tree(self, x, y, size, m_bark, m_bloom):
        rng = self.rng
        z0 = self.height(x, y)
        bv, bf, tips = [], [], []

        def branch(p, d, length, r, depth):
            q = p + d * length
            v, f = stem_path(p, q, Vector((rng.uniform(-.1, .1), rng.uniform(-.1, .1), 0)) * length, segs=3, r=r)
            o = len(bv); bv.extend(v); bf.extend(tuple(o + i for i in fc) for fc in f)
            if depth == 0:
                tips.append(q)
                return
            for _ in range(rng.choice((2, 3, 3))):
                nd = (d + Vector((rng.uniform(-.8, .8), rng.uniform(-.8, .8), rng.uniform(-.05, .5)))).normalized()
                branch(q, nd, length * rng.uniform(0.6, 0.78), r * 0.62, depth - 1)
        branch(Vector((x, y, z0 - 0.2)), Vector((0, 0, 1)), 1.5 * size, 0.15 * size, 5)
        mesh_obj("Tree", bv, bf, m_bark)
        # blossom clusters at the branch tips: snow-laden in winter, pink blossom in spring
        cv, cf = [], []
        for t in tips:
            for _ in range(9):
                c = t + Vector((rng.gauss(0, .45), rng.gauss(0, .45), rng.gauss(0.15, .3))) * size
                rad = rng.uniform(0.09, 0.18) * size
                ico_v, ico_f = icosphere(rad, 1)
                o = len(cv)
                cv += [tuple(c + Vector(p)) for p in ico_v]; cf += [tuple(o + i for i in f) for f in ico_f]
        ob = mesh_obj("Blossom", cv, cf, m_bloom)
        tex = bpy.data.textures.get("Puff") or bpy.data.textures.new("Puff", "CLOUDS")
        tex.noise_scale = 0.12
        dm = ob.modifiers.new("Puff", "DISPLACE"); dm.texture = tex; dm.strength = 0.05 * size

    def trees(self):
        m_bark = self.M.thaw("Bark", hexrgb("#B5C1DA"), hexrgb("#4B3A33"), glow=0.0, rough=0.8)
        m_bloom = self.M.thaw("Blossom", hexrgb("#E4ECFB"), hexrgb("#FFC2CE"), glow=0.35, sss=0.4)
        rng = self.rng
        n = 30
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            r = rng.uniform(32, 36)
            x, y = r * math.cos(a), r * math.sin(a)
            if self.on_path(x, y, 2.5):
                continue
            self.tree(x, y, rng.uniform(1.0, 1.35), m_bark, m_bloom)

    def far_lights(self):
        """Warm windows in the far hills (homes and other gardens) that wake when the love reaches them: small
        clusters of lights, villages scattered over the hills all round."""
        rng = self.rng
        self.lamps = []
        mats = []
        for i in range(8):
            mats.append(self.M.emit("Lamp%d" % i, hexrgb("#FFD79A"), 0.0))
        verts = {i: ([], []) for i in range(8)}
        for c in range(26):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(62, 140)
            cx, cy = r * math.cos(a), r * math.sin(a)
            band = min(7, int((r - 60) / 11))
            for _ in range(rng.randint(6, 16)):
                x, y = cx + rng.gauss(0, 3), cy + rng.gauss(0, 3)
                z = self.height(x, y) + 0.5
                s = rng.uniform(0.18, 0.32)
                v, f = icosphere(s, 1)
                vs, fs = verts[band]
                o = len(vs); vs += [(x + p[0], y + p[1], z + p[2]) for p in v]; fs += [tuple(o + q for q in t) for t in f]
        for i in range(8):
            if verts[i][0]:
                mesh_obj("Lamps%d" % i, verts[i][0], verts[i][1], mats[i], smooth=False)
            self.lamps.append((mats[i], 60 + 11 * i))

    def fog(self):
        """A low moonlit mist over the garden and the hills."""
        m, n, l = self.M.new("Mist")
        vol = n.new("ShaderNodeVolumePrincipled")
        vol.inputs["Color"].default_value = hexrgb("#AFC0F0")
        vol.inputs["Density"].default_value = 0.0045
        out = n.new("ShaderNodeOutputMaterial"); l.new(vol.outputs[0], out.inputs["Volume"])
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 25))
        c = bpy.context.active_object; c.name = "Mist"; c.scale = (420, 420, 52)
        c.data.materials.append(m)
        self.mist = vol

    def motes(self, n=300, centre=(0, 0, 1.5), spread=(10, 10, 4), colour="#FFE6AD", name="Motes", size=0.03):
        rng = self.rng
        mat = self.M.emit(name, hexrgb(colour), 25.0)
        verts, faces = [], []
        for i in range(n):
            c = Vector((centre[0] + rng.gauss(0, spread[0]), centre[1] + rng.gauss(0, spread[1]),
                        centre[2] + abs(rng.gauss(0, spread[2]))))
            s = size * rng.uniform(0.5, 1.5)
            o = len(verts)
            iv, iff = icosphere(s, 1)
            verts += [tuple(c + Vector(v)) for v in iv]
            faces += [tuple(o + q for q in t) for t in iff]
        ob = mesh_obj(name, verts, faces, mat, smooth=False)
        return ob, mat

    def petals_air(self, n=500, centre=(0, 8, 3), spread=(14, 14, 3)):
        rng = self.rng
        verts, faces = [], []
        for i in range(n):
            c = Vector((centre[0] + rng.gauss(0, spread[0]), centre[1] + rng.gauss(0, spread[1]),
                        centre[2] + rng.gauss(0, spread[2])))
            m = Matrix.Translation(c) @ Euler((rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.uniform(0, 6.3))).to_matrix().to_4x4()
            pv, pf = leaf(0.07)
            o = len(verts); verts += transform(pv, m); faces += [tuple(o + q for q in f) for f in pf]
        mat = self.M.thaw("AirPetal", hexrgb("#FFA0AE"), hexrgb("#FFB8C4"), glow=0.6, sss=0.3, frost_spark=False)
        ob = mesh_obj("AirPetals", verts, faces, mat)
        return ob

    # ---- the words of light -------------------------------------------------------------------------------------
    def word(self, key, loc, look_at, size=1.0):
        label, lines, col = WORDS[key]
        par = bpy.data.objects.new("Word_" + key, None)
        self.coll.objects.link(par)
        par.location = loc
        d = Vector(look_at) - Vector(loc)
        par.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        glow = hexrgb(col)
        core = tuple(0.55 * c + 0.45 for c in glow[:3]) + (1.0,)
        m_lab = self.M.emit("WordLabel_" + key, core, 14.0)
        m_txt = self.M.emit("WordText_" + key, core, 16.0)
        m_glow = self.M.emit("WordGlow_" + key, glow, 3.0)
        self.M.value(m_glow, "Alpha", 0.0)

        def text(body, font, sz, y, mat, spacing=1.0):
            cu = bpy.data.curves.new("T", "FONT")
            cu.body = body
            cu.font = bpy.data.fonts.load(os.path.join(FONTS, font), check_existing=True)
            cu.size = sz
            cu.align_x = "CENTER"; cu.align_y = "CENTER"
            cu.space_character = spacing
            cu.extrude = 0.004 * sz
            cu.materials.append(mat)
            o = bpy.data.objects.new("Text", cu)
            self.coll.objects.link(o)
            o.parent = par
            o.location = (0, y, 0)
            return o
        y = 0.55 * size * (len(lines) - 1) / 2 + 0.55 * size
        text(" ".join(label), "jost-latin-500-normal.ttf", 0.22 * size, y + 0.15 * size, m_lab, 1.6)
        for i, ln in enumerate(lines):
            text(ln, "cormorant-garamond-latin-600-italic.ttf", 0.62 * size, y - 0.55 * size * (i + 1) + 0.1 * size, m_txt)
        # light motes gathering around the words
        _, mm = self.motes(120, centre=(0, 0, 0), spread=(2.2 * size, 0.7 * size, 0.0), colour=col,
                           name="WordMotes_" + key, size=0.010 * size)
        mo = bpy.data.objects["WordMotes_" + key]
        mo.parent = par
        self.words[key] = (par, [m_lab, m_txt, mm])
        return par

    def set_word(self, key, alpha):
        par, mats = self.words[key]
        par.hide_render = alpha <= 0.001
        for c in par.children:
            c.hide_render = alpha <= 0.001
        for m in mats:
            self.M.value(m, "Alpha", alpha)

    # ---- state ----------------------------------------------------------------------------------------------------
    def set_state(self, radius, soft=3.0, open_lag=2.0, lamps=0.0, hold_shut=None):
        self.M.set_love(radius, soft)
        for ob, key, d, extra in self.bushes:
            key.value = max(0.0, min(1.0, (radius - d) / (soft + open_lag)))
            if hold_shut is not None and ob.name == hold_shut[0]:
                key.value *= 1 - hold_shut[1]
                for o in [ob] + extra:
                    o["hold"] = hold_shut[1]
        for mat, d in self.lamps:
            on = max(0.0, min(1.0, (lamps - d) / 15.0))
            self.M.value(mat, "Alpha", on)
            mat.node_tree.nodes["Emission"].inputs[1].default_value = 30.0 * on


def setup_render(res, samples=32, engine="cycles"):
    """Cycles on the CPU: real shadows and soft light at a cost the cloud runners can carry (software Eevee spends
    minutes per frame on shadows)."""
    s = bpy.context.scene
    s.render.engine = "CYCLES" if engine == "cycles" else "BLENDER_EEVEE"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.max_bounces = 3
    s.cycles.diffuse_bounces = 1
    s.cycles.glossy_bounces = 1
    s.cycles.transmission_bounces = 1
    s.cycles.volume_bounces = 0
    s.cycles.blur_glossy = 1.0
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = RES[res]
    s.render.resolution_percentage = 100
    s.eevee.taa_render_samples = samples
    s.eevee.use_raytracing = True
    s.eevee.use_shadows = True
    s.eevee.shadow_resolution_scale = 0.5
    s.eevee.shadow_ray_count = 1
    s.eevee.shadow_step_count = 2
    s.eevee.use_volumetric_shadows = False
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = 0.0
    s.render.film_transparent = False
    # bloom and a soft haze through the compositor
    ng = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
    s.compositing_node_group = ng
    n, l = ng.nodes, ng.links
    rl = n.new("CompositorNodeRLayers")
    gl = n.new("CompositorNodeGlare")
    gl.inputs["Type"].default_value = "Bloom"
    gl.inputs["Quality"].default_value = "High"
    gl.inputs["Threshold"].default_value = 0.6
    gl.inputs["Strength"].default_value = 0.55
    gl.inputs["Size"].default_value = 0.8
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    out = n.new("NodeGroupOutput")
    l.new(rl.outputs["Image"], gl.inputs["Image"])
    l.new(gl.outputs["Image"], out.inputs["Image"])


def camera(loc, target, lens=35):
    cam = bpy.data.cameras.new("Cam")
    cam.lens = lens
    cam.clip_end = 1000
    ob = bpy.data.objects.new("Cam", cam)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.scene.camera = ob
    aim(ob, loc, target)
    return ob


def aim(ob, loc, target):
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def build():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    G = Garden()
    G.materials()
    G.world()
    G.moon()
    G.ground()
    G.flowers()
    G.hedges()
    G.trees()
    G.far_lights()
    G.fog()
    G.motes(70, centre=(0, 0, 1.7), spread=(1.6, 1.6, 0.8), name="HeroMotes", size=0.012)
    G.air = G.petals_air()
    return G


# The three concept stills: (camera, target, lens, love radius, lamps, words shown, petals in the air)
STILLS = {
    1: dict(cam=(0.9, -3.3, 3.4), tgt=(-0.1, 0.6, 2.35), lens=32, dof=3.5, radius=1.4, lamps=0,
            word=("respect", (0.2, 3.6, 2.95), 0.62), petals=False),
    2: dict(cam=(-4.0, -15.0, 6.5), tgt=(0.0, 4.0, 2.2), lens=26, radius=16.0, lamps=0,
            word=("encouragement", (0.0, 5.0, 6.8), 1.6), petals=True),
    3: dict(cam=(9.0, -36.0, 14.0), tgt=(0.0, 20.0, 3.0), lens=24, radius=200.0, lamps=200, word=None, petals=True),
}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="1,2,3")
    ap.add_argument("--out", default=os.path.join(ROOT, "work", "s02_garden"))
    ap.add_argument("--res", default="1080p")
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--engine", default="cycles")
    ap.add_argument("--blend", default=None, help="also save the built scene as a .blend file")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    G = build()
    setup_render(a.res, a.samples, a.engine)
    cam = camera((0, -10, 2), (0, 0, 1))
    for k, w in WORDS.items():
        G.word(k, (0, 0, 4), (0, -10, 2), size=1.0)
        G.set_word(k, 0.0)
    for s in [int(x) for x in a.stills.split(",") if x]:
        st = STILLS[s]
        aim(cam, st["cam"], st["tgt"])
        cam.data.lens = st["lens"]
        cam.data.dof.use_dof = "dof" in st
        if "dof" in st:
            cam.data.dof.focus_distance = st["dof"]
            cam.data.dof.aperture_fstop = 2.8
        G.set_state(st["radius"], soft=3.0 if st["radius"] < 50 else 12.0, lamps=st["lamps"])
        G.air.hide_render = not st["petals"]
        for k in WORDS:
            G.set_word(k, 0.0)
        if st["word"]:
            k, loc, sz = st["word"]
            par = G.words[k][0]
            par.scale = (sz, sz, sz)
            par = G.words[k][0]
            par.location = loc
            par.rotation_euler = (Vector(st["cam"]) - Vector(loc)).to_track_quat("Z", "Y").to_euler()
            G.set_word(k, 1.0)
        bpy.context.scene.render.filepath = os.path.join(a.out, "still-%d.png" % s)
        bpy.ops.render.render(write_still=True)
        print("STILL", s, bpy.context.scene.render.filepath, flush=True)
    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=a.blend)


if __name__ == "__main__":
    main()
