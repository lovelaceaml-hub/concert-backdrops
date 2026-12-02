"""Song 9, Let's Save the World: the 3D world in Blender (bible section 0, "Nine different worlds", 2026-12-02).

Song 9 owns the whole Earth. The camera is in orbit, travelling around the planet in bright daylight. Kind words
in many languages circle it as ribbons of light; where the ribbons pass, the continents bloom with the campaign's
blossom colours. The four expressions (Greeting, Gratitude, Inclusiveness, Concession) shine as lit 3D words in
orbit. At the end the ribbons draw together into a heart that holds the globe (the emblem's idea).

Run (Blender in background):
    blender -b --factory-startup -P tools/s09_3d/scene.py -- --shot 1 --out work/s09_3d --res 1920x1080 --samples 48

Shots (the three design stills): 1 low orbit over the sunlit limb, the first ribbon and "How are you?";
2 the biggest moment, ribbons in many colours wrapping the blooming Earth, "Please, after you."; 3 just before
the ending, the ribbons drawn into a heart holding the whole Earth.
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "fonts")
LAND = os.path.join(ROOT, "assets", "p3d", "brand", "land_2048.png")
SERIF_IT = os.path.join(FONTS, "cormorant-garamond-latin-600-italic.ttf")
SANS = os.path.join(FONTS, "jost-latin-500-normal.ttf")
KO = "/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf"
JP = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"

EXPR = {"Greeting": ("“How are you?”", "#EA5A5E"),
        "Gratitude": ("“Thank you. It’s all thanks to you.\nYou’ve worked hard.”", "#F2B25E"),
        "Inclusiveness": ("“It’s okay. I understand.”", "#5ABA5A"),
        "Concession": ("“Please, after you.”", "#62B2FA")}
NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
# kind words circling the Earth (the campaign's everyday words, in several languages; no song lyrics)
KIND = [("How are you?", SANS), ("안녕하세요", KO), ("Gracias", SANS), ("ありがとう", JP),
        ("Merci", SANS), ("고마워요", KO), ("Thank you", SANS), ("Obrigado", SANS), ("Cheer up", SANS),
        ("こんにちは", JP), ("Danke", SANS), ("Grazie", SANS), ("It's okay", SANS), ("After you", SANS),
        ("Hola", SANS), ("お先にどうぞ", JP), ("Bonjour", SANS), ("괜찮아요", KO)]
R_EARTH = 100.0


def hexrgb(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree


# ------------------------------------------------------------------------------------------- the Earth
def earth_material(bloom=0.0):
    """Oceans of deep and bright blue with a sun glint; land in greens and warm earth; where the love has
    reached (bloom 0..1) the land flowers with the campaign's blossom colours, softly glowing."""
    m, nt = new_mat("earth")
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    uv = N.new("ShaderNodeTexCoord")
    img = N.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(LAND, check_existing=True)
    img.image.colorspace_settings.name = "Non-Color"
    img.interpolation = "Cubic"
    L.new(uv.outputs["UV"], img.inputs["Vector"])
    soft = N.new("ShaderNodeMapRange")
    soft.inputs["From Min"].default_value = 0.2
    soft.inputs["From Max"].default_value = 0.8
    L.new(img.outputs["Color"], soft.inputs["Value"])
    land = soft.outputs["Result"]
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 6.0
    L.new(uv.outputs["Generated"], nz.inputs["Vector"])
    ocean = N.new("ShaderNodeValToRGB")
    ocean.color_ramp.elements[0].color = hexrgb("#0E4C8C")
    ocean.color_ramp.elements[1].color = hexrgb("#2A8FD0")
    L.new(nz.outputs["Fac"], ocean.inputs["Fac"])
    nz2 = N.new("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 14.0
    nz2.inputs["Detail"].default_value = 10.0
    L.new(uv.outputs["Generated"], nz2.inputs["Vector"])
    ground = N.new("ShaderNodeValToRGB")
    ground.color_ramp.elements[0].color = hexrgb("#4E8A3E")
    ground.color_ramp.elements[1].color = hexrgb("#B8A46A")
    ground.color_ramp.elements.new(0.5).color = hexrgb("#7DB45A")
    L.new(nz2.outputs["Fac"], ground.inputs["Fac"])
    vor = N.new("ShaderNodeTexNoise")
    vor.inputs["Scale"].default_value = 28.0
    vor.inputs["Detail"].default_value = 6.0
    L.new(uv.outputs["Generated"], vor.inputs["Vector"])
    nz3 = N.new("ShaderNodeTexNoise")
    nz3.inputs["Scale"].default_value = 3.0
    nz3.inputs["Detail"].default_value = 4.0
    L.new(uv.outputs["Generated"], nz3.inputs["Vector"])
    gate = N.new("ShaderNodeMapRange")
    gate.label = "bloom gate"
    reach = 0.62 * bloom
    gate.inputs["From Min"].default_value = 1.0 - reach - 0.04
    gate.inputs["From Max"].default_value = 1.0 - reach + 0.04
    L.new(nz3.outputs["Fac"], gate.inputs["Value"])
    flowers = N.new("ShaderNodeValToRGB")
    els = flowers.color_ramp.elements
    els[0].color = hexrgb("#F07A8C")
    els[1].color = hexrgb("#F6C64E")
    els.new(0.35).color = hexrgb("#F59AB2")
    els.new(0.7).color = hexrgb("#FFF0E0")
    sep = N.new("ShaderNodeSeparateColor")
    L.new(vor.outputs["Color"], sep.inputs["Color"])
    L.new(sep.outputs[0], flowers.inputs["Fac"])
    mixb = N.new("ShaderNodeMix")
    mixb.data_type = "RGBA"
    L.new(gate.outputs["Result"], mixb.inputs["Factor"])
    L.new(ground.outputs["Color"], mixb.inputs[6])
    L.new(flowers.outputs["Color"], mixb.inputs[7])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(land, mix.inputs["Factor"])
    L.new(ocean.outputs["Color"], mix.inputs[6])
    L.new(mixb.outputs[2], mix.inputs[7])
    L.new(mix.outputs[2], b.inputs["Base Color"])
    rough = N.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.18
    rough.inputs["To Max"].default_value = 0.85
    L.new(land, rough.inputs["Value"])
    L.new(rough.outputs["Result"], b.inputs["Roughness"])
    em = N.new("ShaderNodeMath")
    em.operation = "MULTIPLY"
    L.new(gate.outputs["Result"], em.inputs[0])
    L.new(land, em.inputs[1])
    L.new(flowers.outputs["Color"], b.inputs["Emission Color"])
    em2 = N.new("ShaderNodeMath")
    em2.operation = "MULTIPLY"
    em2.inputs[1].default_value = 0.6
    L.new(em.outputs[0], em2.inputs[0])
    L.new(em2.outputs[0], b.inputs["Emission Strength"])
    return m


def cloud_material():
    m, nt = new_mat("clouds")
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb("#FFFFFF")
    b.inputs["Roughness"].default_value = 0.9
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 5.0
    nz.inputs["Detail"].default_value = 12.0
    nz.inputs["Roughness"].default_value = 0.6
    L.new(tc.outputs["Generated"], nz.inputs["Vector"])
    ramp = N.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.52
    ramp.inputs["From Max"].default_value = 0.68
    L.new(nz.outputs["Fac"], ramp.inputs["Value"])
    L.new(ramp.outputs["Result"], b.inputs["Alpha"])
    return m


def atmosphere_material():
    """A thin shell that glows blue-white at the rim (the daylight atmosphere seen from orbit)."""
    m, nt = new_mat("atmosphere")
    N, L = nt.nodes, nt.links
    N.remove(N["Principled BSDF"])
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.06
    pw = N.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 3.5
    L.new(lw.outputs["Facing"], pw.inputs[0])
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexrgb("#A8D8FF")
    em.inputs["Strength"].default_value = 1.4
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader")
    L.new(pw.outputs[0], mix.inputs["Fac"])
    L.new(tr.outputs["BSDF"], mix.inputs[1])
    L.new(em.outputs["Emission"], mix.inputs[2])
    L.new(mix.outputs["Shader"], N["Material Output"].inputs["Surface"])
    return m


def sphere(name, radius, material, segs=256, rings=128, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=segs, ring_count=rings, location=(0, 0, 0))
    o = bpy.context.active_object
    o.name = name
    o.data.shade_smooth()
    o.data.materials.append(material)
    o.rotation_euler = rot
    return o


def earth(bloom, spin=0.0):
    rot = (0, 0, math.radians(spin))
    e = sphere("earth", R_EARTH, earth_material(bloom), rot=rot)
    sphere("clouds", R_EARTH * 1.012, cloud_material(), segs=192, rings=96, rot=rot)
    a = sphere("atmosphere", R_EARTH * 1.045, atmosphere_material(), segs=192, rings=96)
    a.visible_shadow = False
    return e


# ------------------------------------------------------------------------------------------- ribbons and words
def ring_points(normal, radius, n=512, wobble=0.0, phase=0.0):
    nrm = Vector(normal).normalized()
    a = nrm.orthogonal().normalized()
    b = nrm.cross(a).normalized()
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        r = radius * (1.0 + wobble * math.sin(3 * t + phase))
        pts.append(a * (r * math.cos(t)) + b * (r * math.sin(t)) + nrm * (wobble * radius * 0.6 * math.sin(2 * t + phase)))
    return pts


def ribbon(name, pts, color, width=0.35, strength=8.0, cyclic=True):
    """A ribbon of light: a thin glowing band of its colour."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts):
        p.co = (v.x, v.y, v.z, 1.0)
    sp.use_cyclic_u = cyclic
    cu.bevel_depth = width
    cu.bevel_resolution = 2
    o = link(bpy.data.objects.new(name, cu))
    m, nt = new_mat(name)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb(color)
    b.inputs["Emission Color"].default_value = hexrgb(color)
    b.inputs["Emission Strength"].default_value = strength
    o.data.materials.append(m)
    return o


def lit_text(text, color, loc, size, font=SERIF_IT, strength=6.0, extrude=0.06, face_to=None):
    cu = bpy.data.curves.new("word", "FONT")
    cu.body = text
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.size = size
    cu.extrude = extrude * size
    cu.bevel_depth = 0.012 * size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.space_line = 1.05
    o = link(bpy.data.objects.new("word " + text[:12], cu))
    m, nt = new_mat("lit " + color)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb(color)
    b.inputs["Emission Color"].default_value = hexrgb(color)
    b.inputs["Emission Strength"].default_value = strength
    b.inputs["Roughness"].default_value = 0.3
    o.data.materials.append(m)
    o.location = loc
    if face_to is not None:
        d = Vector(face_to) - Vector(loc)
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return o


def text_on_ring(words, normal, radius, color, size=3.2, strength=6.0, start=0.0, gap=1.0, face_to=None):
    """Kind words written along a ring round the Earth: each a lit 3D word standing on the ring and reading
    along it, facing outward."""
    nrm = Vector(normal).normalized()
    a = nrm.orthogonal().normalized()
    b = nrm.cross(a).normalized()
    out = []
    t = start
    for w, font in words:
        p = a * (radius * math.cos(t)) + b * (radius * math.sin(t))
        tang = (-a * math.sin(t) + b * math.cos(t)).normalized()
        out_dir = p.normalized()
        up = nrm
        if face_to is not None:                   # turned to the camera so the word reads from where it is seen
            out.append(lit_text(w, color, p + out_dir * size * 0.6, size, font=font, strength=strength, face_to=face_to))
            t += gap * (len(w) * 0.55 + 2.0) * size / radius
            continue
        o = lit_text(w, color, p, size, font=font, strength=strength)
        o.matrix_world = Matrix.Translation(p + out_dir * size * 0.6) @ Matrix((
            (tang.x, up.x, out_dir.x, 0), (tang.y, up.y, out_dir.y, 0), (tang.z, up.z, out_dir.z, 0), (0, 0, 0, 1)))
        out.append(o)
        t += gap * (len(w) * 0.55 + 2.0) * size / radius
    return out


def petals(center, box, n, size=0.35, seed=3, glow=0.8):
    """Carnation petals drifting in the sunlight in front of the camera."""
    r = np.random.default_rng(seed)
    V, F = [], []
    for i in range(6):
        u = i / 5
        for j in range(5):
            v = j / 4 - 0.5
            ang = v * 0.7 * (0.3 + 0.9 * u)
            V.append((u * math.sin(ang), u * math.cos(ang), 0.25 * u * u + 0.08 * u * u * math.sin(23 * v)))
    for i in range(5):
        for j in range(4):
            a = i * 5 + j
            F.append((a, a + 1, a + 6, a + 5))
    me = bpy.data.meshes.new("petal")
    me.from_pydata(V, [], F)
    me.shade_smooth()
    m, nt = new_mat("petal")
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb("#F59AB2")
    b.inputs["Subsurface Weight"].default_value = 0.4
    b.inputs["Emission Color"].default_value = hexrgb("#FFB0C4")
    b.inputs["Emission Strength"].default_value = glow
    me.materials.append(m)
    P = np.asarray(center) + (r.random((n, 3)) - 0.5) * np.asarray(box)
    for k in range(n):
        o = link(bpy.data.objects.new("petal %d" % k, me))
        o.location = tuple(P[k])
        o.rotation_euler = tuple(r.uniform(0, 6.28, 3))
        s = size * r.uniform(0.6, 1.3)
        o.scale = (s, s, s)


def heart_ribbons(center, radius, colors):
    """The ribbons drawn together into a heart holding the Earth, in front of it (toward -y)."""
    for k, col in enumerate(colors):
        s = np.linspace(0, 2 * math.pi, 600)
        x = 16 * np.sin(s) ** 3
        z = 13 * np.cos(s) - 5 * np.cos(2 * s) - 2 * np.cos(3 * s) - np.cos(4 * s)
        kk = radius * (1.34 + 0.035 * k) / 16.0
        pts = [Vector(center) + Vector((xi * kk, -radius * 1.15 + 0.6 * k, zi * kk + radius * 0.22)) for xi, zi in zip(x, z)]
        ribbon("heart %d" % k, pts, col, width=0.55, strength=7.0)


# ------------------------------------------------------------------------------------------- space and light
def space(sun_dir=(-0.6, -0.5, 0.35), sun_strength=5.0):
    """Space round the Earth: deep blue-violet, warmer toward the sun, with faint stars; a strong warm sun."""
    w = bpy.data.worlds.new("space")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != "OUTPUT_WORLD":
            N.remove(n)
    tc = N.new("ShaderNodeTexCoord")
    dot = N.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = Vector(sun_dir).normalized()
    L.new(tc.outputs["Generated"], dot.inputs[0])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = hexrgb("#101A48")
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = hexrgb("#E9C9B0")
    ramp.color_ramp.elements.new(0.75).color = hexrgb("#3B3470")
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1.0
    L.new(dot.outputs["Value"], mr.inputs["Value"])
    L.new(mr.outputs["Result"], ramp.inputs["Fac"])
    vor = N.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 420.0
    L.new(tc.outputs["Generated"], vor.inputs["Vector"])
    st = N.new("ShaderNodeMapRange")
    st.inputs["From Min"].default_value = 0.035
    st.inputs["From Max"].default_value = 0.0
    st.inputs["To Max"].default_value = 0.8
    L.new(vor.outputs["Distance"], st.inputs["Value"])
    add = N.new("ShaderNodeMix")
    add.data_type = "RGBA"
    add.blend_type = "ADD"
    add.inputs["Factor"].default_value = 1.0
    L.new(ramp.outputs["Color"], add.inputs[6])
    L.new(st.outputs["Result"], add.inputs[7])
    bg = N.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.9
    L.new(add.outputs[2], bg.inputs["Color"])
    L.new(bg.outputs["Background"], N["World Output"].inputs["Surface"])
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = sun_strength
    sun.color = hexrgb("#FFF0DC")[:3]
    sun.angle = math.radians(0.6)
    so = link(bpy.data.objects.new("sun", sun))
    so.rotation_euler = (-Vector(sun_dir)).to_track_quat("-Z", "Y").to_euler()
    return so


def camera(loc, target, lens=35.0, focus=None, fstop=2.8):
    cd = bpy.data.cameras.new("camera")
    cd.lens = lens
    cd.clip_start = 0.1
    cd.clip_end = 100000.0
    c = link(bpy.data.objects.new("camera", cd))
    c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if focus is not None:
        cd.dof.use_dof = True
        cd.dof.focus_distance = focus
        cd.dof.aperture_fstop = fstop
    bpy.context.scene.camera = c
    return c


# ------------------------------------------------------------------------------------------- shots
def shot1():
    """Low orbit over the sunlit limb: the first ribbon of light and the first word, "How are you?"."""
    space(sun_dir=(-0.3, -0.75, 0.45))
    earth(bloom=0.12, spin=-25.0)
    cam = Vector((10.0, -116.0, 36.0))
    tgt = Vector((-70.0, -60.0, 88.0))
    f = (tgt - cam).normalized()
    right = f.cross(Vector((0, 0, 1))).normalized()
    P = cam + f * 60.0 - Vector((0, 0, 9.0))           # the first ribbon passes across the view, below the word
    n1 = P.cross(right).normalized()
    ribbon("first ribbon", ring_points(n1, P.length, wobble=0.0), NINE[0], width=0.16, strength=10.0)
    a0 = n1.orthogonal().normalized()
    b0 = n1.cross(a0).normalized()
    t0 = math.atan2(P.dot(b0), P.dot(a0)) - 0.12
    text_on_ring(KIND[:7], n1, P.length, "#FFE3E8", size=1.5, strength=5.0, start=t0, gap=1.0, face_to=cam)
    lit_text(EXPR["Greeting"][0], EXPR["Greeting"][1], cam + (tgt - cam).normalized() * 34 + Vector((0, 0, 3.0)), 3.4,
             strength=6.0, face_to=cam)
    petals(cam + (tgt - cam).normalized() * 14, (22, 22, 14), 50, size=0.25)
    camera(tuple(cam), tuple(tgt), lens=24, focus=34.0, fstop=4.0)


def shot2():
    """Wide orbit at the climax: ribbons in many colours wrap the blooming Earth; "Please, after you."."""
    space(sun_dir=(-0.55, -0.6, 0.35))
    earth(bloom=0.85, spin=20.0)
    normals = [(0.1, 0.3, 1.0), (0.8, 0.1, 0.6), (-0.6, 0.4, 0.7), (0.3, -0.7, 0.6), (-0.2, 0.9, 0.4),
               (0.9, -0.3, 0.2), (-0.8, -0.4, 0.5)]
    for k, nrm in enumerate(normals):
        rr = R_EARTH * (1.08 + 0.025 * k)
        ribbon("ribbon %d" % k, ring_points(nrm, rr, wobble=0.01, phase=k), NINE[k % 9], width=0.3, strength=8.0)
        i0 = (3 * k) % len(KIND)
        text_on_ring(KIND[i0:i0 + 3], nrm, rr, "#FFF1E4", size=4.5, strength=4.0, start=k * 0.9, gap=1.3,
                     face_to=(60.0, -300.0, 70.0))
    cam = Vector((60.0, -300.0, 70.0))
    f = (Vector((0, 0, 8)) - cam).normalized()
    up = f.cross(Vector((0, 0, 1))).cross(f).normalized()
    lit_text(EXPR["Concession"][0], EXPR["Concession"][1], cam + f * 70.0 + up * 15.0, 7.0, strength=6.0,
             face_to=cam)
    petals(cam + Vector((0, 30, 0)), (70, 40, 40), 90, size=0.6)
    camera(tuple(cam), (0, 0, 8), lens=30, focus=72.0, fstop=5.6)


def shot3():
    """Before the ending: the ribbons drawn together into a heart holding the whole Earth."""
    space(sun_dir=(-0.5, -0.7, 0.4))
    earth(bloom=1.0, spin=10.0)
    heart_ribbons((0, 0, 0), R_EARTH, ["#EA5A5E", "#F2B25E", "#5ABA5A", "#62B2FA"])
    cam = Vector((0, -520, 4))
    petals(cam + Vector((0, 60, 0)), (140, 60, 90), 70, size=0.9)
    camera(tuple(cam), (0, 0, 4), lens=31)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", type=int, default=1)
    ap.add_argument("--out", default="work/s09_3d")
    ap.add_argument("--res", default="960x540")
    ap.add_argument("--samples", type=int, default=32)
    a = ap.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    {1: shot1, 2: shot2, 3: shot3}[a.shot]()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = a.samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    w, h = (int(v) for v in a.res.split("x"))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = "AgX"
    looks = [i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items]
    sc.view_settings.look = "AgX - Medium High Contrast" if "AgX - Medium High Contrast" in looks else "None"
    os.makedirs(a.out, exist_ok=True)
    sc.render.filepath = os.path.join(os.path.abspath(a.out), f"still-{a.shot}.png")
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print("WROTE", sc.render.filepath)


if __name__ == "__main__":
    main()
