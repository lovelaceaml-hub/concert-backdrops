"""Song 7 in Blender: "Where love reaches, no one is alone" (3D design, 2026-12-02).

Anthony, 2026-12-02 (through the coordinator): the flat versions "look so cheap and low effort"; real 3D in Blender
with modelled geometry, materials, lighting, depth of field, volumetric atmosphere, particles and a moving camera;
the expressions appear as lit words inside the scene. Design: project-docs/concert-bible/songs/s07.md.

A hillside village of cream cottages at golden hour, seen as a living miniature world: warm light leaves one home
and travels as ribbons of light to the neighbours, to a home apart up the hill, and across the valley; carnations,
blossoms and leaves drift in the warm haze; the words of love stand in the air as lit lettering.

    blender -b --factory-startup -P tools/s07_3d/scene.py -- --shot 1 --out still-1.png
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "fonts")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


SHOT = int(arg("--shot", "1"))
OUT = arg("--out", "/tmp/s07_still.png")
RES = int(arg("--res", "1080"))
SAMPLES = int(arg("--samples", "32"))

GREETING, CONSIDERATION, RESPECT, CONCESSION = "#EA5A5E", "#EE62A6", "#97A5FA", "#62B2FA"


def hexc(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(x ** 2.2 for x in c) + (a,)          # sRGB to linear


# ------------------------------------------------------------------------------------------------ materials
def mat(name, base, rough=0.6, emit=None, strength=0.0, subsurface=0.0, sheen=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexc(base)
    b.inputs["Roughness"].default_value = rough
    if subsurface:
        b.inputs["Subsurface Weight"].default_value = subsurface
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    if emit:
        b.inputs["Emission Color"].default_value = hexc(emit)
        b.inputs["Emission Strength"].default_value = strength
    return m


def textured(name, c1, c2, scale, rough=0.7, kind="noise", bump=0.25):
    """A procedural material mixing two colours by noise (plaster, grass) or a brick pattern (roof tiles)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if kind == "brick":
        tex = nt.nodes.new("ShaderNodeTexBrick")
        tex.inputs["Scale"].default_value = scale
        tex.inputs["Color1"].default_value = hexc(c1)
        tex.inputs["Color2"].default_value = hexc(c2)
        tex.inputs["Mortar"].default_value = hexc(c2)
        tex.inputs["Mortar Size"].default_value = 0.015
        tex.offset = 0.5
        nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
        fac = tex.outputs["Fac"]
    else:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = scale
        tex.inputs["Detail"].default_value = 8.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = hexc(c1)
        ramp.color_ramp.elements[1].color = hexc(c2)
        nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        fac = tex.outputs["Fac"]
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    nt.links.new(fac, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def glow(name, col, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = hexc(col)
    e.inputs["Strength"].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


# ------------------------------------------------------------------------------------------------ the land
def hill_height(x, y):
    """The hillside: rising away from the camera (+y) with gentle rolls; a valley falls behind it."""
    h = 0.06 * y + 1.2 * math.sin(x * 0.11 + 0.4) * math.cos(y * 0.07) + 0.6 * math.sin(x * 0.23 + y * 0.17)
    if y > 38:                                  # beyond the crest the land dips into the valley
        h -= min(y - 38, 22) * 0.35
    if y > 70:                                  # and rolls on as far hills to the horizon
        h += min(y - 70, 30) * 0.2 + 3.0 * math.sin(x * 0.03 + y * 0.02) * min(1, (y - 70) / 40)
    return h


def make_land(mats):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=300, y_subdivisions=300, size=700, location=(0, 300, 0))
    g = bpy.context.object
    g.name = "land"
    for v in g.data.vertices:
        v.co.z = hill_height(v.co.x, v.co.y + 300)
    bpy.ops.object.shade_smooth()
    g.data.materials.append(mats["grass"])
    return g


def _box(name, loc, dims, material, parent, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = dims
    o.data.materials.append(material)
    if bevel:
        bv = o.modifiers.new("bev", "BEVEL")
        bv.width = bevel
        bv.segments = 2
    o.parent = parent
    return o


def _roof(w, d, h, rise, overhang, material, parent):
    """A gable roof as a real mesh: two tiled slopes and the end gables, with an overhang."""
    W, D = w / 2 + overhang, d / 2 + overhang
    t = 0.08 * rise
    verts = [(-W, -D, h), (W, -D, h), (W, D, h), (-W, D, h), (-W, 0, h + rise), (W, 0, h + rise),
             (-W, -D, h + t), (W, -D, h + t), (W, D, h + t), (-W, D, h + t), (-W, 0, h + rise + t), (W, 0, h + rise + t)]
    faces = [(0, 1, 5, 4), (3, 4, 5, 2), (6, 10, 11, 7), (9, 8, 11, 10), (0, 6, 7, 1), (2, 8, 9, 3),
             (0, 4, 10, 6), (1, 7, 11, 5), (3, 9, 10, 4), (2, 5, 11, 8)]
    me = bpy.data.meshes.new("roof")
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new("roof", me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(material)
    o.parent = parent.root
    # the gable walls under the roof
    gv = [(-w / 2, -d / 2, h), (-w / 2, d / 2, h), (-w / 2, 0, h + rise), (w / 2, -d / 2, h), (w / 2, d / 2, h),
          (w / 2, 0, h + rise)]
    gm = bpy.data.meshes.new("gable")
    gm.from_pydata(gv, [], [(0, 1, 2), (3, 5, 4)])
    g = bpy.data.objects.new("gable", gm)
    bpy.context.collection.objects.link(g)
    g.data.materials.append(parent.plaster)
    g.parent = parent.root
    return o


def cottage(x, y, s, mats, rot, lit_name, with_box=False):
    """A cream cottage: plaster walls, a tiled gable roof, a chimney, a door, a window (its own material, so it
    can glow when love reaches it), a window box of carnations if asked. Built around its own centre and turned
    as one piece."""
    z = hill_height(x, y)
    root = bpy.data.objects.new("cottage", None)
    bpy.context.collection.objects.link(root)
    root.location = (x, y, z - 0.15 * s)
    root.rotation_euler.z = rot
    w, d, h = 2.4 * s, 1.9 * s, 1.5 * s
    _box("walls", (0, 0, h / 2), (w, d, h + 0.3 * s), mats["plaster"], root, 0.03 * s)
    gable_mat = mats["plaster"]
    # roof (the gable helper reads the plaster material from here)
    rise = 0.95 * s
    _roof_obj = _roof(w, d, h + 0.15 * s, rise, 0.2 * s, mats["roof"], _Holder(root, gable_mat))
    _box("chimney", (w * 0.28, d * 0.18, h + 0.15 * s + rise * 0.75), (0.26 * s, 0.26 * s, 0.9 * s), mats["brick"], root)
    _box("door", (w * 0.26, -d / 2 - 0.02 * s, 0.55 * s), (0.42 * s, 0.06 * s, 0.95 * s), mats["door"], root)
    _box("step", (w * 0.26, -d / 2 - 0.2 * s, 0.1 * s), (0.6 * s, 0.35 * s, 0.12 * s), mats["path"], root)
    wm = bpy.data.materials.new(lit_name)
    wm.use_nodes = True
    bsdf = wm.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hexc("#4a5068")
    bsdf.inputs["Roughness"].default_value = 0.15
    bsdf.inputs["Emission Color"].default_value = hexc("#ffc06a")
    bsdf.inputs["Emission Strength"].default_value = 0.0
    wl = (-w * 0.18, -d / 2 - 0.02 * s, 0.85 * s)
    _box("frame", (wl[0], wl[1] - 0.02 * s, wl[2]), (0.66 * s, 0.05 * s, 0.6 * s), mats["frame"], root)
    _box("window", (wl[0], wl[1] - 0.05 * s, wl[2]), (0.54 * s, 0.04 * s, 0.48 * s), wm, root)
    _box("sill", (wl[0], wl[1] - 0.1 * s, wl[2] - 0.32 * s), (0.74 * s, 0.14 * s, 0.05 * s), mats["frame"], root)
    side = (w / 2 + 0.02 * s, 0.0, 0.85 * s)                 # a side window too, so homes glow from any angle
    _box("side window", side, (0.04 * s, 0.5 * s, 0.44 * s), wm, root)
    if with_box:
        _box("window box", (wl[0], wl[1] - 0.22 * s, wl[2] - 0.42 * s), (0.7 * s, 0.22 * s, 0.16 * s), mats["door"], root)
    bpy.context.view_layer.update()
    m = root.matrix_world
    if with_box:
        for k in range(6):
            c = m @ Vector((wl[0] - 0.28 * s + k * 0.112 * s, wl[1] - 0.22 * s, wl[2] - 0.28 * s))
            carnation(c.x, c.y, c.z, 0.075 * s, mats, "carn" if k % 2 else "carn2")
    return wm, tuple(m @ Vector((wl[0], wl[1] - 0.3 * s, wl[2])))


class _Holder:
    """Lets _roof parent to the cottage root while carrying the plaster material for the gables."""
    def __init__(self, root, plaster):
        self.root, self.plaster = root, plaster


def carnation(x, y, z, r, mats, col="carn"):
    """A carnation: a ruffled bloom of many small petals on a green stem."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=r * 0.12, depth=r * 3, location=(x, y, z - r * 1.4))
    st = bpy.context.object
    st.data.materials.append(mats["leaf"])
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, y, z))
    b = bpy.context.object
    disp = b.modifiers.new("ruffle", "DISPLACE")
    tex = bpy.data.textures.new("ruffle", "CLOUDS")
    tex.noise_scale = 0.08
    disp.texture = tex
    disp.strength = r * 0.6
    b.data.materials.append(mats[col])
    return b


def tree(x, y, s, mats):
    z = hill_height(x, y)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.16 * s, depth=1.4 * s, location=(x, y, z + 0.7 * s))
    tr = bpy.context.object
    tr.data.materials.append(mats["bark"])
    for k in range(3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=(0.95 - 0.18 * k) * s,
                                              location=(x + 0.25 * s * math.sin(k * 2.1), y + 0.2 * s * math.cos(k * 1.7),
                                                        z + (1.7 + 0.6 * k) * s))
        f = bpy.context.object
        dm = f.modifiers.new("leafy", "DISPLACE")
        tx = bpy.data.textures.new("leafy", "VORONOI")
        tx.noise_scale = 0.35
        dm.texture = tx
        dm.strength = 0.35 * s
        bpy.ops.object.shade_smooth()
        f.data.materials.append(mats["foliage"])


# --------------------------------------------------------------------------------------------- words in light
def words(text_lines, label, col, loc, size, rot=(math.radians(82), 0, 0)):
    """The expression as lit lettering standing in the air: warm white letters glowing in the word's colour,
    with the small label above."""
    objs = []
    fnt = bpy.data.fonts.load(os.path.join(FONTS, "cormorant-garamond-latin-700-italic.ttf"))
    fl = bpy.data.fonts.load(os.path.join(FONTS, "jost-latin-500-normal.ttf"))
    core = glow("word core " + label, "#fff4e4", 6.0)
    halo = glow("word halo " + label, col, 9.0)
    for i, line in enumerate(text_lines):
        bpy.ops.object.text_add(location=(loc[0], loc[1], loc[2] - i * size * 1.15))
        t = bpy.context.object
        t.data.body = line
        t.data.font = fnt
        t.data.size = size
        t.data.align_x = "CENTER"
        t.data.extrude = size * 0.03
        t.rotation_euler = rot
        t.data.materials.append(core)
        objs.append(t)
        # a soft halo copy just behind, in the word's colour
        bpy.ops.object.text_add(location=(loc[0], loc[1] + size * 0.08, loc[2] - i * size * 1.15))
        hh = bpy.context.object
        hh.data.body = line
        hh.data.font = fnt
        hh.data.size = size
        hh.data.align_x = "CENTER"
        hh.data.offset = size * 0.035
        hh.rotation_euler = rot
        hh.data.materials.append(halo)
        objs.append(hh)
    bpy.ops.object.text_add(location=(loc[0], loc[1], loc[2] + size * 0.95))
    lb = bpy.context.object
    lb.data.body = " ".join(label.upper())
    lb.data.font = fl
    lb.data.size = size * 0.32
    lb.data.align_x = "CENTER"
    lb.rotation_euler = rot
    lb.data.materials.append(glow("label " + label, col, 14.0))
    objs.append(lb)
    return objs


def ribbon(a, b, col, lift, width=0.06, strength=12.0):
    """A ribbon of light carrying a kind word from one home to another (a glowing arc)."""
    cu = bpy.data.curves.new("ribbon", "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(1)
    a, b = Vector(a), Vector(b)
    mid = (a + b) / 2 + Vector((0, 0, lift))
    for p, co, hl, hr in ((sp.bezier_points[0], a, a, a + (mid - a) * 0.7),
                          (sp.bezier_points[1], b, b + (mid - b) * 0.7, b)):
        p.co, p.handle_left, p.handle_right = co, hl, hr
    cu.bevel_depth = width
    cu.bevel_resolution = 3
    ob = bpy.data.objects.new("ribbon", cu)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(glow("ribbon", col, strength))
    # bright beads travelling along it (the kind words on their way)
    bead = glow("bead", "#fff6e8", strength * 2.5)
    for k in range(1, 6):
        u = k / 6
        q = (1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * (a + (mid - a) * 0.7) + 3 * (1 - u) * u * u * (b + (mid - b) * 0.7) + u ** 3 * b
        bpy.ops.mesh.primitive_uv_sphere_add(radius=width * 2.2, location=q, segments=12, ring_count=8)
        bpy.context.object.data.materials.append(bead)
    return ob


def petals(n, centre, spread, mats, seed):
    """Blossoms, leaves and carnation petals drifting in the warm air (instanced small meshes)."""
    rnd = random.Random(seed)
    bpy.ops.mesh.primitive_circle_add(vertices=10, radius=0.045, fill_type="NGON", location=(0, 0, -50))
    proto_b = bpy.context.object
    proto_b.data.materials.append(mats["blossom"])
    bpy.ops.mesh.primitive_plane_add(size=0.09, location=(0, 0, -50))
    proto_l = bpy.context.object
    proto_l.scale = (1.0, 0.35, 1.0)
    proto_l.data.materials.append(mats["leaf"])
    for i in range(n):
        p = proto_b if rnd.random() < 0.7 else proto_l
        ob = p.copy()
        ob.data = p.data
        bpy.context.collection.objects.link(ob)
        ob.location = (centre[0] + rnd.uniform(-spread[0], spread[0]), centre[1] + rnd.uniform(-spread[1], spread[1]),
                       centre[2] + rnd.uniform(-spread[2], spread[2]))
        ob.rotation_euler = (rnd.uniform(0, 6.3), rnd.uniform(0, 6.3), rnd.uniform(0, 6.3))
        sc = rnd.uniform(0.6, 1.5)
        ob.scale = (sc * ob.scale[0], sc * ob.scale[1], sc)


def bloom(sc):
    """Soft glow around every light (the compositor's fog glow), so lit windows, words and ribbons bloom."""
    try:
        ng = bpy.data.node_groups.new("bloom", "CompositorNodeTree")
        sc.compositing_node_group = ng
        gi = ng.nodes.new("NodeGroupInput")
        go = ng.nodes.new("NodeGroupOutput")
        ng.interface.new_socket("Image", in_out="INPUT", socket_type="NodeSocketColor")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        gl = ng.nodes.new("CompositorNodeGlare")
        for name, val in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", 1.2), ("Size", 0.6),
                          ("Strength", 0.55)):
            if name in gl.inputs:
                try:
                    gl.inputs[name].default_value = val
                except Exception as e:
                    print("GLARE", name, e)
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], go.inputs[0])
        print("BLOOM ON", [i.name for i in gl.inputs])
    except Exception as e:
        print("BLOOM OFF", e)


def make_mats():
    return dict(
        grass=textured("grass", "#6f9a4e", "#b8c876", 0.6, 0.8, bump=0.6),
        plaster=textured("plaster", "#f3e6d2", "#fbf3e6", 6.0, 0.85, bump=0.15),
        roof=textured("roof", "#c46a52", "#9e4c3c", 6.0, 0.7, kind="brick", bump=0.4),
        brick=textured("brick", "#b77a62", "#8e5a48", 9.0, 0.8, kind="brick"),
        door=mat("door", "#8a5a46", 0.6),
        frame=mat("frame", "#fbf6ee", 0.5),
        bark=mat("bark", "#7a5a44", 0.9),
        foliage=textured("foliage", "#5f9a52", "#9cc46c", 2.0, 0.85, bump=0.5),
        carn=mat("carnation", "#f0606e", 0.5, subsurface=0.3, sheen=0.5),
        carn2=mat("carnation pink", "#fa96aa", 0.5, subsurface=0.3, sheen=0.5),
        leaf=mat("leaf", "#6faa58", 0.6, subsurface=0.2),
        blossom=mat("blossom", "#ffb8c8", 0.45, emit="#ffd0dc", strength=0.6, subsurface=0.5),
        path=textured("path", "#e9d9b8", "#d8c49c", 3.0, 0.95),
    )


def place_homes(mats, rnd, pts):
    """The warm home (front), its neighbours along the street, the home apart up the hill, the valley villages.
    Returns [(window material, window position, role)] and the ground spots taken."""
    homes = []
    wm, hero_win = cottage(-7.0, 1.0, 1.25, mats, math.radians(8), "window hero", with_box=True)
    homes.append((wm, hero_win, "hero"))
    taken = [(-7.0, 1.0)]
    for i in range(12):
        u = (i + 1.6) / 13
        x, y = pts[int(u * 40)]
        side = 1 if i % 2 else -1
        hx, hy = x + side * (4.4 + 0.8 * rnd.random()), y + rnd.uniform(-0.5, 0.5)
        if min(math.hypot(hx - a, hy - b) for a, b in taken) < 5.0:
            continue
        taken.append((hx, hy))
        homes.append(cottage(hx, hy, 0.95 + 0.15 * rnd.random(), mats,
                             math.radians(rnd.uniform(-12, 12)), f"window {i}") + ("street",))
    homes.append(cottage(14.0, 36.0, 0.95, mats, math.radians(-20), "window apart") + ("apart",))
    taken.append((14.0, 36.0))
    for i in range(70):
        x = rnd.uniform(-70, 70)
        y = rnd.uniform(76, 120)
        if min(math.hypot(x - a, y - b) for a, b in taken) < 5.0:
            continue
        taken.append((x, y))
        homes.append(cottage(x, y, 1.2, mats, math.radians(rnd.uniform(-30, 30)), f"window far {i}") + ("far",))
    return homes, taken


def dress(mats, rnd, taken):
    """Trees on the hillside and a carnation bed in front of each nearby home."""
    for i in range(55):
        x, y = rnd.uniform(-30, 30), rnd.uniform(-1, 40)
        if min(math.hypot(x - a, y - b) for a, b in taken) > 4.0 and abs(x - (-6 + 0.25 * (y + 2))) > 2.5:
            tree(x, y, rnd.uniform(0.8, 1.4), mats)
    for (hx, hy) in taken[:14]:
        for k in range(14):
            x, y = hx + rnd.uniform(-1.6, 1.6), hy - rnd.uniform(1.4, 2.2)
            carnation(x, y, hill_height(x, y) + rnd.uniform(0.22, 0.34), 0.07, mats, "carn" if k % 3 else "carn2")


def light_rig(sc):
    """Physical sky, a low sun and warm volumetric haze over the whole land. Returns the parts that change with
    the time of day: (sky texture, background, sun, haze volume shader)."""
    world = bpy.data.worlds.new("sky")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_rotation = math.radians(127)
    sky.sun_intensity = 0.6
    sky.altitude = 200
    bg = nt.nodes["Background"]
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 300, 35))
    hz = bpy.context.object
    hz.name = "haze"
    hz.scale = (700, 700, 90)
    hm = bpy.data.materials.new("haze")
    hm.use_nodes = True
    hn = hm.node_tree
    for n in list(hn.nodes):
        hn.nodes.remove(n)
    pv = hn.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Anisotropy"].default_value = 0.55
    ho = hn.nodes.new("ShaderNodeOutputMaterial")
    hn.links.new(pv.outputs[0], ho.inputs["Volume"])
    hz.data.materials.append(hm)
    sc.eevee.volumetric_end = 600
    sc.eevee.volumetric_tile_size = "16"
    sc.eevee.use_volumetric_shadows = True
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(80), 0, math.radians(127)))
    sun = bpy.context.object
    sun.data.angle = math.radians(2)
    return sky, bg, sun, pv


# ------------------------------------------------------------------------------------------------ the world
def build(shot):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = RES * 16 // 9, RES
    sc.eevee.taa_render_samples = SAMPLES
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    rnd = random.Random(7)
    dusk = {1: 0.0, 2: 0.55, 3: 1.0}[shot]
    mats = make_mats()
    make_land(mats)
    pts = [(-6 + 10 * u + 3 * math.sin(u * 7), -2 + 40 * u) for u in [i / 40 for i in range(41)]]
    homes, taken = place_homes(mats, rnd, pts)
    dress(mats, rnd, taken)
    # which windows glow in each shot
    for wm_, pos, role in homes:
        b = wm_.node_tree.nodes["Principled BSDF"]
        on = role == "hero" or shot >= 2
        b.inputs["Emission Strength"].default_value = 14.0 if on else 0.0
        if on and role != "far":
            bpy.ops.object.light_add(type="POINT", location=pos)
            lt = bpy.context.object
            lt.data.energy = 60 if role == "hero" else 25
            lt.data.color = hexc("#ffbf70")[:3]
            lt.data.shadow_soft_size = 0.4
    sky, bg, sun, haze = light_rig(sc)
    sky.sun_elevation = math.radians(9 - 8 * dusk)
    bg.inputs["Strength"].default_value = 0.30 - 0.18 * dusk
    sun.data.energy = 8.0 - 5.0 * dusk
    sun.data.color = hexc("#ffd29a" if dusk < 0.5 else "#ffb58a")[:3]
    sun.rotation_euler = (math.radians(80 + 8 * dusk), 0, math.radians(127))
    haze.inputs["Density"].default_value = 0.0045 - 0.0015 * dusk
    haze.inputs["Color"].default_value = hexc("#ffe2bc" if dusk < 0.6 else "#f2b8b8")

    # the camera, the words, the ribbons, the drifting petals
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    sc.camera = cam
    cam.data.dof.use_dof = True
    hero = homes[0][1]
    if shot == 1:
        cam.location = (-12.5, -9.5, hero[2] + 2.0)
        aim = Vector((-5.0, 6.0, hero[2] + 0.6))
        cam.data.lens = 42
        cam.data.dof.focus_distance = (Vector(hero) - cam.location).length
        cam.data.dof.aperture_fstop = 2.2
        nb = homes[1][1]
        ribbon((hero[0], hero[1] - 0.6, hero[2] + 0.2), nb, GREETING, 4.5, 0.025, 14.0)
        petals(90, (-6, 2, hero[2] + 2.0), (8, 8, 2.5), mats, 3)
    elif shot == 2:
        cam.location = (0.0, -14.0, 14.0)
        aim = Vector((2.0, 40.0, 4.0))
        cam.data.lens = 32
        cam.data.dof.focus_distance = 40
        cam.data.dof.aperture_fstop = 5.6
        words(["“Please, after you.”"], "Concession", CONCESSION, (2.0, 34.0, 13.5), 3.0)
        bpy.ops.object.light_add(type="POINT", location=(2.0, 32.0, 11.0))
        bpy.context.object.data.energy = 4000
        bpy.context.object.data.color = hexc(CONCESSION)[:3]
        crossing = (4.0, 38.0, hill_height(4, 38) + 1.0)
        for k, h in enumerate(homes[1:17:3]):
            ribbon(h[1], crossing, [GREETING, CONSIDERATION, RESPECT, CONCESSION][k % 4], 4.0, 0.04, 16.0)
        farh = [h for h in homes if h[2] == "far"]
        for k, h in enumerate(farh[:: max(1, len(farh) // 7)][:7]):
            ribbon(crossing, h[1], [GREETING, CONSIDERATION, RESPECT, CONCESSION][k % 4], 9.0, 0.05, 16.0)
        petals(160, (0, 20, 8), (20, 20, 6), mats, 5)
    else:
        cam.location = (0.0, -30.0, 48.0)
        aim = Vector((0.0, 160.0, 8.0))
        cam.data.lens = 24
        cam.data.dof.focus_distance = 150
        cam.data.dof.aperture_fstop = 16
        # towns all over the land at dusk, every window warm
        rr = random.Random(11)
        town_glow = glow("town windows", "#ffc06a", 40.0)
        bpy.ops.mesh.primitive_cube_add(size=0.4, location=(0, 0, -80))
        proto = bpy.context.object
        proto.data.materials.append(town_glow)
        centres = [tuple(h[1]) for h in homes if h[2] == "far"][::3]
        while len(centres) < 70:
            x, y = rr.uniform(-300, 300), rr.uniform(130, 520)
            if all(math.hypot(x - c[0], y - c[1]) > 22 for c in centres):
                centres.append((x, y, hill_height(x, y)))
        for cx, cy, _ in centres:
            for k in range(rr.randint(14, 34)):
                x, y = cx + rr.gauss(0, 5), cy + rr.gauss(0, 5)
                ob = proto.copy()
                bpy.context.collection.objects.link(ob)
                ob.location = (x, y, hill_height(x, y) + 0.5)
        cols = [GREETING, CONSIDERATION, RESPECT, CONCESSION]
        street = [h for h in homes if h[2] != "far"]
        for k, h in enumerate(street):                        # the hillside sends its love on
            c = min(centres, key=lambda c: (c[0] - h[1][0] * 3) ** 2 + (c[1] - 90) ** 2)
            ribbon(h[1], (c[0], c[1], c[2] + 1), cols[k % 4], 8.0, 0.06, 16.0)
        done = set()
        for i, c in enumerate(centres):                       # and town passes it to town, to the horizon
            near2 = sorted(range(len(centres)), key=lambda j: math.hypot(centres[j][0] - c[0], centres[j][1] - c[1]))[1:3]
            for j in near2:
                if (j, i) in done:
                    continue
                done.add((i, j))
                d = centres[j]
                dist = math.hypot(d[0] - c[0], d[1] - c[1])
                ribbon((c[0], c[1], c[2] + 1), (d[0], d[1], d[2] + 1), cols[(i + j) % 4], 0.18 * dist,
                       0.05 + 0.0012 * (c[1] + d[1]) / 2, 18.0)
        petals(140, (0, 30, 18), (30, 30, 8), mats, 9)
    d = aim - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    bloom(sc)
    sc.render.filepath = OUT
    sc.render.image_settings.file_format = "PNG"
    return sc


if __name__ == "__main__":
    s = build(SHOT)
    bpy.ops.render.render(write_still=True)
    print("WROTE", OUT)
