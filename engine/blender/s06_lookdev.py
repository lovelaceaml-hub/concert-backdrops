"""Song 6, Heavenly Mother Tells Us to Be Grains: look-development scene for "The Grain That Bows" (Blender Cycles).

A planning prototype, not the film. It builds the film's main world (the rolling wheat valley in instanced 3D ears
with real wind, the furrow, the hero ear, the sky from blue hour to golden morning, the sun, haze and the far
ridges) so the plan's look and render time can be checked on a cloud machine. The film script
(engine/blender/s06_film.py, see project-docs/concert-bible/songs/S06-RENDER-HANDOFF.md) grows out of it.

    blender -b -P engine/blender/s06_lookdev.py -- --times 10,33,64.8,120 --outdir stills --scale 0.75 --samples 8
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import kit  # noqa: E402

NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
GLOW9 = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#97A5FA", "#9E6AF6", "#EE62A6", "#8C9FEA"]
SUN_DIR = Vector((0.42, 1.0, 0.0)).normalized()        # the sunrise, right of the valley's axis (+y)
FURROW = (-0.55, 0.55, -14.0, 12.0)                    # the bare furrow the first grain falls into
TRACK = (3.8, 4.3, 3.0, 13.2)                          # the tramline track to the seedling's clearing
CLEARING = (4.05, 14.3, 1.5)                           # where the late seedling stands


def sock(sockets, name):
    """The enabled socket of that name (nodes such as Mix and Random Value carry one per data type)."""
    for x in sockets:
        if x.name == name and x.enabled:
            return x
    return sockets[name]


def ss(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


# ----------------------------------------------------------------------------------------- the light, by time
def dawn(t):
    """0 blue hour, 1 full golden morning."""
    return 0.10 * ss(14, 40, t) + 0.22 * ss(44, 58.2, t) + 0.48 * ss(58.14, 66, t) + 0.20 * ss(100, 120, t)


def sun_elevation(t):
    return math.radians(-3.0 + 5.2 * ss(55.0, 61.5, t) + 6.0 * ss(61.5, 100.0, t) + 5.0 * ss(100.0, 124.8, t))


def ripeness(t):
    """The furrow's new shoots: green to gold through chorus 1."""
    return ss(58.14, 68.0, t)


BLUE = [(0.30, 0.20, 0.34, 1), (0.10, 0.09, 0.22, 1), (0.035, 0.04, 0.12, 1), (0.012, 0.016, 0.05, 1)]
GOLD = [(1.55, 0.80, 0.34, 1), (0.80, 0.56, 0.42, 1), (0.30, 0.37, 0.60, 1), (0.09, 0.16, 0.40, 1)]
PASTEL = [(3.6, 2.75, 2.0, 1), (2.9, 2.15, 1.95, 1), (1.85, 2.15, 2.75, 1), (1.05, 1.62, 2.55, 1)]


# ----------------------------------------------------------------------------------------- the wheat
def ear_mesh(name, rng, detail=1.0, awns=True):
    """One ear of wheat on its stalk: tapered culm, two rows of plump spikelets on the rachis, long awns.
    The origin is the stalk's foot; the ear hangs a little at the top (a ripe head bows)."""
    verts, faces = [], []

    def tube(points, radii, sides):
        base = len(verts)
        n = len(points)
        for i, (p, r) in enumerate(zip(points, radii)):
            d = Vector(points[min(i + 1, n - 1)]) - Vector(points[max(i - 1, 0)])
            d.normalize()
            a = d.orthogonal().normalized()
            b = d.cross(a)
            for k in range(sides):
                ang = k * math.tau / sides
                v = Vector(p) + r * (math.cos(ang) * a + math.sin(ang) * b)
                verts.append(tuple(v))
        for i in range(n - 1):
            for k in range(sides):
                faces.append((base + i * sides + k, base + i * sides + (k + 1) % sides,
                              base + (i + 1) * sides + (k + 1) % sides, base + (i + 1) * sides + k))

    h = rng.uniform(0.86, 1.02)
    bow = rng.uniform(0.10, 0.24)
    seg = max(5, int(8 * detail))
    stalk = []
    for i in range(seg + 1):
        u = i / seg
        stalk.append((0.0, bow * 0.55 * u ** 2.2, h * u))
    tube(stalk, [0.0042 * (1 - 0.35 * i / seg) for i in range(seg + 1)], 5 if detail < 1 else 6)
    top = Vector(stalk[-1])
    axis = Vector((0.0, 0.62, 0.78)).normalized()          # the head leans over toward +y and down
    length = rng.uniform(0.075, 0.095)
    spikes = int(16 * max(0.6, detail))
    for j in range(spikes):
        u = (j + 0.5) / spikes
        c = top + axis * (u * length)
        side = 1 if j % 2 else -1
        size = 0.0068 * (1.0 - 0.45 * abs(u - 0.4) ** 1.4)
        off = Vector((side * size * 0.75, 0, 0))
        center = c + off
        rings, segs = (4, 6) if detail >= 1 else (3, 5)
        base = len(verts)
        for r in range(rings + 1):
            phi = math.pi * r / rings
            for s in range(segs):
                th = s * math.tau / segs
                local = Vector((math.sin(phi) * math.cos(th) * size * 0.85,
                                math.sin(phi) * math.sin(th) * size * 0.55, math.cos(phi) * size * 1.35))
                q = axis.to_track_quat("Z", "Y")
                verts.append(tuple(center + q @ local))
        for r in range(rings):
            for s in range(segs):
                faces.append((base + r * segs + s, base + r * segs + (s + 1) % segs,
                              base + (r + 1) * segs + (s + 1) % segs, base + (r + 1) * segs + s))
        if awns and (j % 2 == 0 or detail >= 1):
            tip = center + axis * size * 1.2
            out = (axis * 0.9 + Vector((side * 0.32, rng.uniform(-0.15, 0.15), 0.25))).normalized()
            al = rng.uniform(0.055, 0.085)
            pts = [tuple(tip + out * (al * k / 3) + Vector((0, 0, -0.012 * (k / 3) ** 2))) for k in range(4)]
            tube(pts, [0.00055, 0.00042, 0.0003, 0.00012], 3)
    # one leaf blade, twisting off the stalk
    base = len(verts)
    lh = h * rng.uniform(0.35, 0.55)
    ang = rng.uniform(0, math.tau)
    dx, dy = math.cos(ang), math.sin(ang)
    for i in range(7):
        u = i / 6
        w = 0.007 * math.sin(math.pi * min(1.0, u * 1.15 + 0.05))
        x = dx * 0.16 * u
        y = dy * 0.16 * u
        z = lh + 0.12 * u - 0.10 * u * u
        nx, ny = -dy, dx
        verts.append((x + nx * w, y + ny * w, z))
        verts.append((x - nx * w, y - ny * w, z))
    for i in range(6):
        faces.append((base + 2 * i, base + 2 * i + 1, base + 2 * i + 3, base + 2 * i + 2))
    return kit.mesh_obj(name, verts, faces, None, smooth=True)


def straw_material(name, ripe_socket_holder):
    """Translucent straw that glows when the light comes through it. Ripeness 0 is young green, 1 ripe gold; each
    instance varies a little (Object Info Random)."""
    mat = kit.principled(name, "#D9B46A", rough=0.48, sss=0.25)
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Subsurface Radius"].default_value = (0.9, 0.55, 0.2)
    b.inputs["Transmission Weight"].default_value = 0.18
    b.inputs["Sheen Weight"].default_value = 0.35
    b.inputs["Sheen Tint"].default_value = kit.hex_rgb("#FFE6A8")
    info = nt.nodes.new("ShaderNodeObjectInfo")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    r = ramp.color_ramp
    r.elements[0].color = kit.hex_rgb("#C79A4E")
    r.elements[1].color = kit.hex_rgb("#E9CB82")
    r.elements.new(0.55).color = kit.hex_rgb("#DDB565")
    nt.links.new(info.outputs["Random"], ramp.inputs["Fac"])
    green = nt.nodes.new("ShaderNodeMix")
    green.data_type = "RGBA"
    sock(green.inputs, "B").default_value = kit.hex_rgb("#7FA650")
    ripe = nt.nodes.new("ShaderNodeValue")
    ripe.name = ripe.label = "Ripeness"
    ripe.outputs[0].default_value = 1.0
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(ripe.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], sock(green.inputs, "Factor"))
    nt.links.new(ramp.outputs[0], sock(green.inputs, "A"))
    nt.links.new(sock(green.outputs, "Result"), b.inputs["Base Color"])
    ripe_socket_holder.append(ripe.outputs[0])
    return mat


def field(name, protos, region, density, seed, camera, scale=(0.9, 1.1), cut=True):
    """Ears instanced over a ground mesh with Geometry Nodes: wind from 4D noise in Scene Time plus travelling gusts
    (each gust on its own curving heading), corridors and the camera's surroundings kept clear."""
    x0, x1, y0, y1 = region
    nx, ny = int((x1 - x0) / 1.0) + 1, int((y1 - y0) / 1.0) + 1
    xs, ys = np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)
    verts = [(x, y, ground(x, y)) for y in ys for x in xs]
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1)
             for i in range(nx - 1)]
    obj = kit.mesh_obj(name, verts, faces, None)
    tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
    tree.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    obj.modifiers.new(name, "NODES").node_group = tree
    N, L = tree.nodes, tree.links

    def m(op, a, b=None, c=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for s, v in zip(n.inputs, (a, b, c)):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                L.new(v, s)
            else:
                s.default_value = v
        return n.outputs[0]

    gin, gout = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    dist = N.new("GeometryNodeDistributePointsOnFaces")
    dist.distribute_method = "POISSON"
    dist.inputs["Distance Min"].default_value = 0.55 / math.sqrt(density)
    dist.inputs["Density Max"].default_value = density
    dist.inputs["Seed"].default_value = seed
    L.new(gin.outputs[0], dist.inputs["Mesh"])
    pos = N.new("GeometryNodeInputPosition").outputs[0]
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(pos, sep.inputs[0])
    X, Y = sep.outputs[0], sep.outputs[1]
    keep = None
    if cut:
        def inside(a, b, c, d):
            return m("MULTIPLY", m("MULTIPLY", m("GREATER_THAN", X, a), m("LESS_THAN", X, b)),
                     m("MULTIPLY", m("GREATER_THAN", Y, c), m("LESS_THAN", Y, d)))
        kx, ky, kr = CLEARING
        circle = m("LESS_THAN", m("SQRT", m("ADD", m("POWER", m("SUBTRACT", X, kx), 2.0),
                                              m("POWER", m("SUBTRACT", Y, ky), 2.0))), kr)
        keep = m("MAXIMUM", m("MAXIMUM", inside(*FURROW), inside(*TRACK)), circle)
    caminfo = N.new("GeometryNodeObjectInfo")
    caminfo.inputs["Object"].default_value = camera
    near = N.new("ShaderNodeVectorMath")
    near.operation = "DISTANCE"
    L.new(pos, near.inputs[0])
    L.new(caminfo.outputs["Location"], near.inputs[1])
    drop = m("LESS_THAN", near.outputs["Value"], 0.55)
    if keep is not None:
        drop = m("MAXIMUM", drop, keep)
    delete = N.new("GeometryNodeDeleteGeometry")
    L.new(dist.outputs["Points"], delete.inputs["Geometry"])
    L.new(drop, delete.inputs["Selection"])

    coll = bpy.data.collections.new(name + " ears")
    bpy.context.scene.collection.children.link(coll)
    for p in protos:
        for c in tuple(p.users_collection):
            c.objects.unlink(p)
        coll.objects.link(p)
    bpy.context.view_layer.layer_collection.children[coll.name].exclude = True
    cinfo = N.new("GeometryNodeCollectionInfo")
    cinfo.inputs["Collection"].default_value = coll
    cinfo.inputs["Separate Children"].default_value = True
    cinfo.inputs["Reset Children"].default_value = True
    rnd = N.new("FunctionNodeRandomValue")
    rnd.data_type = "INT"
    sock(rnd.inputs, "Max").default_value = len(protos) - 1
    sock(rnd.inputs, "Seed").default_value = seed + 1
    inst = N.new("GeometryNodeInstanceOnPoints")
    L.new(delete.outputs[0], inst.inputs["Points"])
    L.new(cinfo.outputs[0], inst.inputs["Instance"])
    inst.inputs["Pick Instance"].default_value = True
    L.new(sock(rnd.outputs, "Value"), inst.inputs["Instance Index"])
    yaw = N.new("FunctionNodeRandomValue")
    yaw.data_type = "FLOAT"
    sock(yaw.inputs, "Min").default_value = -0.9
    sock(yaw.inputs, "Max").default_value = 0.9
    sock(yaw.inputs, "Seed").default_value = seed + 2
    sc = N.new("FunctionNodeRandomValue")
    sc.data_type = "FLOAT"
    sock(sc.inputs, "Min").default_value = scale[0]
    sock(sc.inputs, "Max").default_value = scale[1]
    sock(sc.inputs, "Seed").default_value = seed + 3
    L.new(sock(sc.outputs, "Value"), inst.inputs["Scale"])

    # wind: a slow breathing sway (4D noise over Scene Time), plus gusts that roll across as waves
    time = N.new("GeometryNodeInputSceneTime").outputs["Seconds"]
    wind_value = N.new("ShaderNodeValue")
    wind_value.name = wind_value.label = "Wind"
    wind_value.outputs[0].default_value = 1.0
    noise = N.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value = 0.09
    noise.inputs["Detail"].default_value = 2.0
    L.new(pos, noise.inputs["Vector"])
    L.new(m("MULTIPLY", time, 0.11), noise.inputs["W"])
    nsep = N.new("FunctionNodeSeparateColor")
    L.new(noise.outputs["Color"], nsep.inputs[0])
    gust_value = N.new("ShaderNodeValue")
    gust_value.name = gust_value.label = "Gust"
    gust_value.outputs[0].default_value = 0.0
    gust_front = N.new("ShaderNodeValue")
    gust_front.name = gust_front.label = "Gust front"
    # a gust: a band of bowed heads whose front curves (distance from a far centre, not a straight line)
    gx, gy = -60.0, -40.0
    r = m("SQRT", m("ADD", m("POWER", m("SUBTRACT", X, gx), 2.0), m("POWER", m("SUBTRACT", Y, gy), 2.0)))
    band = m("EXPONENT", m("MULTIPLY", m("POWER", m("SUBTRACT", r, gust_front.outputs[0]), 2.0), -0.06))
    bend_x = m("ADD", m("MULTIPLY", m("SUBTRACT", nsep.outputs[0], 0.5), m("MULTIPLY", wind_value.outputs[0], 0.34)),
               m("MULTIPLY", band, m("MULTIPLY", gust_value.outputs[0], 0.30)))
    bend_y = m("ADD", m("MULTIPLY", m("SUBTRACT", nsep.outputs[1], 0.5), m("MULTIPLY", wind_value.outputs[0], 0.34)),
               m("MULTIPLY", band, m("MULTIPLY", gust_value.outputs[0], -0.22)))
    rot = N.new("ShaderNodeCombineXYZ")
    L.new(bend_x, rot.inputs[0])
    L.new(bend_y, rot.inputs[1])
    L.new(sock(yaw.outputs, "Value"), rot.inputs[2])
    L.new(rot.outputs[0], inst.inputs["Rotation"])
    L.new(inst.outputs[0], gout.inputs[0])
    return obj, dict(wind=wind_value.outputs[0], gust=gust_value.outputs[0], front=gust_front.outputs[0])


FLAT = (-8.0, 8.0, -16.0, 27.0)   # the work area (furrow, words, Respect row, track, clearing) is flat at z = 0


def ground(x, y):
    """The rolling valley: flat at z = 0 over the work area (every height in the plan is above this datum), gently
    rolling around it over a 3 m blend, falling to a basin beyond y = 30, hills beyond."""
    x0, x1, y0, y1 = FLAT
    out = max(x0 - x, x - x1, y0 - y, y - y1, 0.0)
    z = 0.18 * math.sin(x * 0.21 + 0.4) + 0.14 * math.sin(y * 0.17 + x * 0.05)
    z *= ss(0.0, 3.0, out)
    z -= 3.2 * ss(30, 90, y) * (1 - 0.3 * math.sin(x * 0.04))
    return z


def terrain_mesh(name, region, step, mat):
    x0, x1, y0, y1 = region
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    xs, ys = np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)
    verts = [(x, y, ground(x, y)) for y in ys for x in xs]
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1)
             for i in range(nx - 1)]
    return kit.mesh_obj(name, verts, faces, mat, smooth=True)


def ridges():
    """Three far ridges, paler with distance (aerial perspective)."""
    out = []
    for k, (dist, height, color) in enumerate(((620, 46, "#8C8AB4"), (380, 30, "#6C6E9A"), (210, 16, "#4E5A78"))):
        verts, faces = [], []
        nx = 220
        for j in range(2):
            for i in range(nx):
                u = i / (nx - 1)
                x = (u - 0.5) * dist * 3.2
                z = height * (0.55 + 0.25 * math.sin(u * 9 + k) + 0.12 * math.sin(u * 23 + k * 2)
                              + 0.05 * math.sin(u * 61)) if j else -20
                verts.append((x, dist + 0.05 * dist * math.sin(u * 5 + k), z - 4))
        for i in range(nx - 1):
            faces.append((i, i + 1, nx + i + 1, nx + i))
        mat = kit.principled("Far ridge %d" % k, color, rough=0.9)
        out.append((kit.mesh_obj("Far ridge %d" % k, verts, faces, mat, smooth=True), mat))
    return out


def sky(sc):
    w = bpy.data.worlds.new("Morning over the valley")
    sc.world = w
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    coord = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(coord.outputs["Generated"], sep.inputs[0])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements.new(0.05)
    ramp.color_ramp.elements.new(0.22)
    L.new(sep.outputs["Z"], ramp.inputs["Fac"])
    # a soft glow around the sun's direction
    dot = N.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    L.new(coord.outputs["Generated"], dot.inputs[0])
    sun_vec = dot.inputs[1]
    glow = N.new("ShaderNodeMapRange")
    glow.inputs["From Min"].default_value = 0.88
    glow.inputs["From Max"].default_value = 1.0
    glow.interpolation_type = "SMOOTHERSTEP"
    L.new(dot.outputs["Value"], glow.inputs["Value"])
    halo = N.new("ShaderNodeMix")
    halo.data_type = "RGBA"
    halo.blend_type = "ADD"
    L.new(glow.outputs[0], sock(halo.inputs, "Factor"))
    L.new(ramp.outputs[0], sock(halo.inputs, "A"))
    sock(halo.inputs, "B").default_value = kit.hex_rgb("#FFB878")
    bg = N["Background"]
    L.new(sock(halo.outputs, "Result"), bg.inputs["Color"])
    return ramp.color_ramp, sun_vec, sock(halo.inputs, "B"), bg.inputs["Strength"]


def kernel_mesh(name):
    """One grain of wheat: a plump ellipsoid with its crease."""
    verts, faces = [], []
    rings, segs = 6, 10
    for r in range(rings + 1):
        phi = math.pi * r / rings
        for s in range(segs):
            th = s * math.tau / segs
            crease = 1 - 0.28 * math.exp(-((th - math.pi) / 0.35) ** 2) * math.sin(phi)
            verts.append((math.sin(phi) * math.cos(th) * 0.55 * crease, math.sin(phi) * math.sin(th) * 0.5 * crease,
                          math.cos(phi)))
    for r in range(rings):
        for s in range(segs):
            faces.append((r * segs + s, r * segs + (s + 1) % segs, (r + 1) * segs + (s + 1) % segs,
                          (r + 1) * segs + s))
    return verts, faces


class Look:
    def __init__(self, a):
        rng = random.Random(606)
        self.sc = sc = bpy.context.scene
        self.ramp, self.sun_vec, self.halo, self.sky_power = sky(sc)
        self.cam = kit.camera((0, -5, 1.2), (0, 2, 0.8), lens=35, fstop=2.8)
        soil = kit.principled("Dark furrow soil", "#3B2A20", rough=0.82, bump=0.6, bump_scale=38, noise=0.35,
                              noise_scale=14)
        carpet = kit.principled("Wheat seen from afar", "#B98C46", rough=0.7, bump=0.25, bump_scale=3, noise=0.3,
                                noise_scale=1.2)
        terrain_mesh("Field ground", (-20, 20, -22, 40), 0.5, soil)
        terrain_mesh("Valley", (-260, 260, 30, 260), 4.0, carpet)
        self.ridges = ridges()
        self.ripe = []
        straw = straw_material("Straw", self.ripe)
        young = straw_material("Young wheat", self.ripe)
        protos = []
        for i in range(4):
            ob = ear_mesh("Ear %d" % i, rng, detail=0.7)
            ob.data.materials.append(straw)
            protos.append(ob)
        far = []
        for i in range(3):
            ob = ear_mesh("Far ear %d" % i, rng, detail=0.45, awns=False)
            ob.data.materials.append(straw)
            far.append(ob)
        self.near, self.near_ctl = field("Near wheat", protos, (-16, 16, -18, 32), a.density, 11, self.cam)
        self.mid, self.mid_ctl = field("Far wheat", far, (-60, 60, 30, 100), max(4.0, a.density / 8), 12,
                                       self.cam, scale=(1.0, 1.35), cut=False)
        # the hero ear bowing over the furrow, at full detail
        self.hero = ear_mesh("The ear that gives the first grain", random.Random(7), detail=1.6)
        self.hero.data.materials.append(straw)
        self.hero.location = (-0.62, 0.30, ground(-0.62, 0.30))
        self.hero.rotation_euler = (0.0, 0.0, -1.2)
        # the sun and its light
        self.sun_disc = kit.uv_sphere("Morning sun", 9.0, (0, 900, 0), kit.emission("Sun", "#FFC77A", 18.0),
                                      seg=32, rings=16)
        self.sun_power = self.sun_disc.data.materials[0].node_tree.nodes["Emission"].inputs["Strength"]
        self.sun = kit.sun((0, -1, -0.1), "#FFC98A", 0.0, 1.2, "Sun light")
        self.sky_fill = kit.area((-6, -8, 9), (0, 4, 0), "#93A0E8", 400, 18, "Blue hour fill")
        self.rim = kit.area((0.4, 3.5, 1.4), (-0.4, 0.3, 0.9), "#B9B2F0", 600, 1.6, "Rim on the ear")
        self.rim.visible_camera = False
        self.rim.visible_volume_scatter = False
        self.sky_fill.visible_volume_scatter = False
        self.sky_fill.visible_camera = False
        self.mist = kit.mist_volume("Morning haze", (60, 70, 3.2), (0, 18, 1.0), density=0.010,
                                    color=kit.hex_rgb("#E3D2E8"))
        self.mist_density = self.mist.data.materials[0].node_tree.nodes.get("Principled Volume").inputs["Density"]
        # grains of light in the nine colours (the currents of the bridge and final chorus): kernels on a swirl
        kv, kf = kernel_mesh("kernel")
        self.kernels = []
        mats = [kit.principled("Grain of light %d" % i, "#E8C27A", rough=0.35, emit=GLOW9[i], emit_strength=2.2)
                for i in range(9)]
        gold = kit.principled("Golden grain of light", "#E8C27A", rough=0.35, emit="#F2A640", emit_strength=2.6)
        for i in range(a.kernels):
            ob = kit.mesh_obj("Grain of light", kv, kf, gold if i % 3 else mats[i % 9], smooth=True)
            self.kernels.append((ob, rng.random(), rng.random(), rng.uniform(0.6, 1.4)))

    def frame(self, t, cam_key):
        d = dawn(t)
        for e, b, g in zip(self.ramp.elements, BLUE, GOLD):
            e.color = tuple(b[k] + (g[k] - b[k]) * d for k in range(4))
        el = sun_elevation(t)
        sd = Vector((SUN_DIR.x * math.cos(el), SUN_DIR.y * math.cos(el), math.sin(el)))
        self.sun_vec.default_value = tuple(sd)
        self.sun_disc.location = tuple(sd * 900)
        self.sun_power.default_value = 10 + 14 * d
        self.sun.rotation_euler = (-sd).to_track_quat("-Z", "Y").to_euler()
        self.sun.data.energy = 4.2 * ss(-0.02, 0.06, el) + 1.0 * d
        self.halo.default_value = kit.hex_rgb("#FFB070", 1) if el > 0 else (0.5, 0.22, 0.25, 1)
        self.sky_power.default_value = 0.9 + 0.35 * d
        self.sky_fill.data.energy = 2600 * (1 - 0.7 * d)
        self.mist_density.default_value = 0.012 - 0.006 * d
        for k, (ob, mat) in enumerate(self.ridges):
            b = mat.node_tree.nodes["Principled BSDF"]
            haze = [(0.20, 0.17, 0.34, 1), (0.95, 0.62, 0.52, 1)]
            col = tuple(haze[0][i] + (haze[1][i] - haze[0][i]) * d for i in range(4))
            b.inputs["Emission Color"].default_value = col
            b.inputs["Emission Strength"].default_value = (0.55, 0.35, 0.18)[k] * (0.4 + 0.8 * d)
        self.rim.data.energy = (900 * (1 - d) + 300) * ss(20, 24, t) * (1 - ss(34, 37, t))
        for s in self.ripe:
            s.default_value = 1.0
        for ctl in (self.near_ctl, self.mid_ctl):
            ctl["wind"].default_value = 0.6 + 0.8 * ss(58, 64, t)
            ctl["gust"].default_value = 1.0
            ctl["front"].default_value = 40 + (t % 20) * 6.0
        # camera
        pos, tgt, lens, fstop = cam_key
        if tgt == "hero":
            mw = self.hero.matrix_world
            tgt = tuple(max((mw @ v.co for v in self.hero.data.vertices), key=lambda v: v.z - 0.3 * v.y))
        cam = self.cam
        cam.location = pos
        cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.data.dof.aperture_fstop = fstop
        cam.data.dof.focus_distance = (Vector(tgt) - Vector(pos)).length
        # grains of light: two currents rising and turning over the valley (only after the sun is up)
        on = ss(104.88, 110, t)
        for ob, ph, h2, sp in self.kernels:
            ob.hide_render = on < 0.01
            if ob.hide_render:
                continue
            side = 1 if ph < 0.5 else -1
            u = (ph * 2) % 1.0
            a = u * math.tau * 1.3 + t * 0.10 * side
            r = 5.5 + 0.35 * (h2 - 0.5)
            ob.location = (side * 4.0 + r * math.cos(a) * side, 30 + r * math.sin(a) * 0.8,
                           2.0 + 9.0 * u + 0.4 * (sp - 1))
            ob.scale = (0.06, 0.06, 0.1)
            ob.rotation_euler = (a, ph * 9, a * 0.5)


SHOTS = {
    # time: (camera position, target, lens, f-stop) from the plan's CAM_KEYS
    10.0: ((4.2, -11.0, 1.42), (2.0, 6.0, 0.9), 32, 3.2),
    31.5: ((0.05, -0.55, 0.86), "hero", 55, 2.8),
    64.8: ((-0.5, 6.0, 2.6), (6.0, 60.0, 3.5), 30, 4.0),
    120.0: ((-0.9, 7.6, 11.8), (0.0, 60.0, 11.2), 30, 5.6),
}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--times", default="10,31.5,64.8,120")
    p.add_argument("--outdir", default="stills")
    p.add_argument("--scale", type=float, default=0.75)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--density", type=float, default=70.0)
    p.add_argument("--kernels", type=int, default=600)
    a = p.parse_args(argv)
    sc = kit.reset()
    kit.render_setup(sc, int(1920 * a.scale), int(1080 * a.scale), a.samples)
    cy = sc.cycles
    cy.seed = 7
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 4, 1, 2, 3
    cy.adaptive_threshold = 0.08
    cy.denoising_prefilter = "FAST"
    cy.denoising_quality = "FAST"
    cy.volume_step_rate = 8
    sc.render.fps = 60
    sc.render.image_settings.color_depth = "8"
    import time as clock
    t0 = clock.perf_counter()
    look = Look(a)
    print("BUILD", round(clock.perf_counter() - t0, 1), flush=True)
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    for t in map(float, a.times.split(",")):
        key = SHOTS[min(SHOTS, key=lambda k: abs(k - t))]
        f = math.floor(t * 60)
        sc.frame_set(f)
        look.frame(t, key)
        sc.render.filepath = str((out / ("t%06.2f.png" % t)).resolve())
        s = clock.perf_counter()
        bpy.ops.render.render(write_still=True)
        print("FRAME", t, round(clock.perf_counter() - s, 1), flush=True)


if __name__ == "__main__":
    main()
