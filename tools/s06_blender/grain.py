"""Song 6 in real 3D (Blender, Cycles on CPU): "The Grain That Gives Itself" (2026-12-02).

Bible section 0, "Nine different worlds": Song 6's world is a golden grain field in the morning, seen big and close:
grains falling to the soil, sprouting and growing into carnations. Signature motion: wind waves rolling across the
field. No homes, windows, streets or villages; the journey out to the whole world happens only in the shared ending.

The story (seconds of the recording; music numbers only from engine/songs/s06_music.json):
   9  low over the golden field at sunrise, wind waves rolling through it; down to one ripe, heavy head of grain
  21  on the first sung line its grains let go, one on each beat, and fall to the dark soil
  27  each grain sprouts on a beat; green shoots unfold
  36  the shoots grow tall and bud among the wheat
  45  Concession: the tall wheat around them bows aside to let the morning sun reach the young shoots
      ("Please, after you.")
  53  refrain 1: the buds open into carnations, and a wave of carnations blooms out across the whole field with the
      wind (the sun swells on the loudest bar, about 1:04)
  69  interlude: the wind rolls through gold and coral, petals and chaff on the air
  81  Consideration: one stalk bowed under its heavy head is lifted by the stalks beside it
  89  Respect: in a quiet clearing a ring of carnations; on each beat one opens its face to the light and the others
      turn toward it and listen
  98  a long rise over the field, now gold patterned with carnations, waves rolling across it
 115  refrain 2: light rises from the carnations across the field in a slow spiral, kind words in many languages
 127  the light gathers into the Earth in the sky and the emblem's two hearts close around it; at 132.3 s the shared
      ending and pastel end card take over (cross-faded by the cloud job)

Usage:
    blender -b --factory-startup -P tools/s06_blender/grain.py -- --frames A B --outdir DIR [--res 1920 --samples 8]
    blender -b --factory-startup -P tools/s06_blender/grain.py -- --at 25,49,64 --outdir DIR   (stills)
Frames are numbered on the song's 60 fps clock (frame 540 is 9.0 s).
"""
import argparse
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B  # noqa: E402

FPS = 60
T0, T1 = 9.0, 133.3
ROOT = B.ROOT
MUS = json.load(open(os.path.join(ROOT, "engine", "songs", "s06_music.json")))
BEATS = [float(b) for b in MUS["beats"]]
DOWN = [float(b) for b in MUS["downbeats"]]
RATE = float(MUS["rate"])
SWELL = [float(v) for v in MUS["env"]["swell"]]
CJK = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
COL = B.COL

P0 = (0.0, 0.0)             # the seed bed: the ripe head, the falling grains, the shoots (Concession here)
K = (-9.0, 16.0)            # Consideration: the bowed stalk
R = (-3.5, 22.5)            # Respect: the clearing with the ring of carnations
EMBLEM = Vector((0.0, 120.0, 26.0))
WAVE_K, WAVE_W = 0.33, 1.7  # wind waves: wavelength about 19 m, rolling downwind (+y) at about 5 m/s


def ss(a, b, t):
    if t <= a:
        return 0.0
    if t >= b:
        return 1.0
    u = (t - a) / (b - a)
    return u * u * (3 - 2 * u)


def swell(t):
    i = t * RATE
    k = int(i)
    if k < 0:
        return SWELL[0]
    if k >= len(SWELL) - 1:
        return SWELL[-1]
    f = i - k
    return SWELL[k] * (1 - f) + SWELL[k + 1] * f


def H(x, y):
    """Gently rolling farmland."""
    return 0.35 * math.sin(0.045 * x + 0.4) * math.sin(0.03 * y) + 0.004 * max(y, 0) + 0.25 * math.sin(0.021 * x)


def amp(t):
    """Wind strength: a calm morning breeze that the music's swell lifts (strongest in the refrains)."""
    return 0.10 + 0.30 * swell(t) + 0.08 * ss(69.0, 72.0, t) * (1 - ss(79.0, 81.0, t))


def lean(x, y, t):
    """How far the wind bends a stalk standing at (x, y) at time t (radians, downwind)."""
    g = 0.5 + 0.5 * math.sin(WAVE_K * (y + 0.3 * x) - WAVE_W * t)
    return 0.06 + amp(t) * g * g


def hermite(keys, t):
    if t <= keys[0][0]:
        return Vector(keys[0][1])
    if t >= keys[-1][0]:
        return Vector(keys[-1][1])
    n = len(keys)
    k = max(i for i in range(n - 1) if keys[i][0] <= t)
    (ta, pa), (tb, pb) = keys[k], keys[k + 1]

    def tan(i):
        j0, j1 = max(i - 1, 0), min(i + 1, n - 1)
        return (Vector(keys[j1][1]) - Vector(keys[j0][1])) / (keys[j1][0] - keys[j0][0])
    h = tb - ta
    u = (t - ta) / h
    ma, mb = tan(k) * h, tan(k + 1) * h
    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    return Vector(pa) * h00 + ma * h10 + Vector(pb) * h01 + mb * h11


z0, zk, zr = H(*P0), H(*K), H(*R)
HEAD = Vector((0.05, 0.42, z0 + 1.02))         # the ripe head that lets its grains go
CAM = [  # time, camera, look-at, lens
    (9.0, (-10.0, -30.0, 5.5), (0.0, 0.0, 0.6), 30),
    (15.0, (-3.0, -6.5, 3.2), (0.0, 0.2, 0.8), 34),
    (19.0, (-0.8, -1.2, 1.15), (HEAD.x, HEAD.y, HEAD.z - 0.05), 45),
    (22.5, (-0.5, -0.8, 0.7), (0.05, 0.12, 0.3), 45),
    (27.0, (-0.25, -0.7, 0.32), (0.0, 0.1, 0.06), 45),
    (32.0, (0.42, -0.62, 0.3), (0.0, 0.1, 0.08), 45),
    (36.5, (0.65, -0.85, 0.5), (0.0, 0.1, 0.2), 42),
    (41.0, (0.7, -1.2, 0.85), (0.0, 0.1, 0.4), 38),
    (45.0, (0.3, -1.45, 1.25), (0.0, 0.2, 0.6), 32),
    (49.0, (-0.7, -1.4, 1.45), (0.0, 0.3, 0.7), 30),
    (53.0, (-1.3, -1.5, 1.9), (0.0, 0.4, 0.5), 30),
    (58.0, (-6.0, -6.0, 5.0), (0.0, 8.0, 0.8), 30),
    (64.0, (-2.0, -14.0, 11.0), (0.0, 18.0, 0.5), 28),
    (69.5, (-11.0, -6.0, 7.0), (-8.0, 12.0, 1.0), 30),
    (76.0, (K[0] + 0.5, K[1] - 5.0, zk + 3.0), (K[0], K[1], zk + 0.9), 32),
    (80.8, (K[0] + 0.9, K[1] - 2.6, zk + 1.25), (K[0], K[1], zk + 0.9), 38),
    (88.4, (K[0] - 0.7, K[1] - 2.2, zk + 1.35), (K[0], K[1], zk + 1.0), 40),
    (90.2, (R[0] - 1.8, R[1] - 2.0, zr + 1.5), (R[0], R[1], zr + 0.8), 30),
    (93.8, (R[0] + 0.2, R[1] - 2.5, zr + 1.55), (R[0], R[1], zr + 0.8), 30),
    (97.6, (R[0] + 1.9, R[1] - 1.8, zr + 1.7), (R[0], R[1], zr + 0.9), 30),
    (104.0, (6.0, 18.0, 12.0), (0.0, 60.0, 0.5), 28),
    (115.0, (-6.0, 4.0, 22.0), (0.0, 60.0, 1.0), 28),
    (121.0, (-18.0, 14.0, 20.0), (0.0, 55.0, 4.0), 28),
    (127.0, (-5.0, 40.0, 16.0), (EMBLEM.x, EMBLEM.y, EMBLEM.z - 4.0), 30),
    (133.3, (0.0, 82.0, EMBLEM.z - 3.6), (EMBLEM.x, EMBLEM.y, EMBLEM.z - 6.4), 34),
]


def cam_state(t):
    pos = hermite([(k[0], k[1]) for k in CAM], t)
    tgt = hermite([(k[0], k[2]) for k in CAM], t)
    lens = hermite([(k[0], (k[3], 0.0)) for k in CAM], t)[0]
    big = 1.0 if pos.z > 2.5 else 0.25            # the drift is small in the close-ups
    pos = pos + big * Vector((0.06 * math.sin(0.31 * t), 0.05 * math.sin(0.23 * t + 1.0), 0.03 * math.sin(0.37 * t)))
    return pos, tgt, lens


# ------------------------------------------------------------------------------------------------ meshes
def stalk_mesh(name, height=1.05, seed=0, heavy=1.0):
    """A wheat stalk: a thin stem with two leaves and an ear of grain (rows of plump grains and fine awns)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    # stem
    bmesh.ops.create_cone(bm, cap_ends=False, segments=5, radius1=0.006, radius2=0.004, depth=height,
                          matrix=__import__("mathutils").Matrix.Translation((0, 0, height / 2)))
    # two leaves: long thin curved blades
    for k, (h0, ang) in enumerate(((0.25, 0.4), (0.45, 3.4))):
        L = 0.32
        prev = None
        for i in range(6):
            s = i / 5
            r = L * s
            z = h0 + r * 0.6 - 0.35 * r * r
            w = 0.012 * (1 - s) + 0.002
            cx, cy = r * math.cos(ang), r * math.sin(ang)
            px, py = -math.sin(ang) * w, math.cos(ang) * w
            a, b = bm.verts.new((cx + px, cy + py, z)), bm.verts.new((cx - px, cy - py, z))
            if prev:
                bm.faces.new((prev[0], prev[1], b, a))
            prev = (a, b)
    # the ear: grains in 4 rows up a short spike, slightly nodding
    n = 14
    for i in range(n):
        s = i / (n - 1)
        z = height + 0.012 + s * 0.085 * heavy
        for j in range(4):
            a = j * math.pi / 2 + (i % 2) * math.pi / 4
            r = 0.007 * (1.0 - 0.45 * s) * heavy
            c = Vector((r * math.cos(a), r * math.sin(a), z))
            mat = __import__("mathutils").Matrix.Translation(c) @ __import__("mathutils").Matrix.Diagonal(
                (0.0055 * heavy, 0.0055 * heavy, 0.0095 * heavy, 1.0))
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=mat)
            if rng.random() < 0.9:                # awns
                d = Vector((math.cos(a) * 0.25, math.sin(a) * 0.25, 1.0)).normalized()
                p0 = c + Vector((0, 0, 0.006))
                p1 = p0 + d * 0.07
                v = [bm.verts.new(p0), bm.verts.new(p0 + Vector((0.0008, 0, 0))), bm.verts.new(p1)]
                bm.faces.new(v)
    return B.obj_from_bm(name, bm, None, smooth=False)


def wheat_material():
    m = B.mat("Wheat", "#D9B25A", rough=0.55)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    # colour varies along the stalk and from plant to plant: green-gold low, warm gold high
    geo = nt.nodes.new("ShaderNodeObjectInfo")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = B.hexrgb("#9C9A4C")
    ramp.color_ramp.elements[1].color = B.hexrgb("#E8C46A")
    ramp.color_ramp.elements[1].position = 0.75
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(geo.outputs["Random"], mix.inputs[0])
    nt.links.new(ramp.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = B.hexrgb("#F0CF7E")
    mix.blend_type = "MIX"
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.inputs[0].default_value = 0.35
    nt.links.new(ramp.outputs["Color"], mul.inputs[6])
    nt.links.new(mix.outputs[2], mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    return m


# ------------------------------------------------------------------------------------------------ geometry nodes
def field_nodes(name, proto, density, scale=(0.85, 1.12), carnation=False, near=6.0, floor=0.05):
    """Instances `proto` over the mesh, each bent by the wind wave (values Phase, Amp set every frame); carnation
    layers also open with the bloom front (value Front, metres from the seed bed)."""
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes
    L = ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    dist = N.new("GeometryNodeDistributePointsOnFaces")
    dist.inputs["Density"].default_value = density
    seed = sum((i + 1) * ord(c) for i, c in enumerate(name)) % 100000      # each variant its own fixed seed
    dist.inputs["Seed"].default_value = seed
    L.new(gi.outputs[0], dist.inputs["Mesh"])
    # level of detail: full density within `near` metres of the camera, thinning as (near / distance)^2 to `floor`,
    # nothing behind the camera (Cam and Fwd values are set every frame). Points are kept by a fixed random value per
    # point, so they stay put as the camera moves.
    cam = N.new("ShaderNodeCombineXYZ")
    fwd = N.new("ShaderNodeCombineXYZ")
    for nm, node in (("Cam", cam), ("Fwd", fwd)):
        for ax in "XYZ":
            v = N.new("ShaderNodeValue")
            v.name = v.label = nm + ax
            L.new(v.outputs[0], node.inputs[ax])
    p0 = N.new("GeometryNodeInputPosition")
    rel = N.new("ShaderNodeVectorMath")
    rel.operation = "SUBTRACT"
    L.new(p0.outputs[0], rel.inputs[0])
    L.new(cam.outputs[0], rel.inputs[1])
    dl = N.new("ShaderNodeVectorMath")
    dl.operation = "LENGTH"
    L.new(rel.outputs[0], dl.inputs[0])
    q = N.new("ShaderNodeMath")
    q.operation = "DIVIDE"
    q.inputs[0].default_value = near
    L.new(dl.outputs["Value"], q.inputs[1])
    q2 = N.new("ShaderNodeMath")
    q2.operation = "POWER"
    L.new(q.outputs[0], q2.inputs[0])
    q2.inputs[1].default_value = 2.0
    cl = N.new("ShaderNodeClamp")
    cl.inputs["Min"].default_value = floor
    cl.inputs["Max"].default_value = 1.0
    L.new(q2.outputs[0], cl.inputs["Value"])
    dot = N.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    L.new(rel.outputs[0], dot.inputs[0])
    L.new(fwd.outputs[0], dot.inputs[1])
    ahead = N.new("ShaderNodeMath")
    ahead.operation = "GREATER_THAN"
    L.new(dot.outputs["Value"], ahead.inputs[0])
    ahead.inputs[1].default_value = -3.0
    fac = N.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    L.new(cl.outputs[0], fac.inputs[0])
    L.new(ahead.outputs[0], fac.inputs[1])
    L.new(fac.outputs[0], [i for i in dist.inputs if i.name == "Density Factor"][0])
    inst = N.new("GeometryNodeInstanceOnPoints")
    L.new(dist.outputs["Points"], inst.inputs["Points"])
    oi = N.new("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = proto
    L.new(oi.outputs["Geometry"], inst.inputs["Instance"])
    # random spin about the stalk and random size
    rnd = N.new("FunctionNodeRandomValue")
    rnd.data_type = "FLOAT"
    rnd.inputs["Max"].default_value = 6.283
    rnd.inputs["Seed"].default_value = seed + 1
    spin = N.new("ShaderNodeCombineXYZ")
    L.new(rnd.outputs["Value"], spin.inputs["Z"])
    L.new(spin.outputs[0], inst.inputs["Rotation"])
    rs = N.new("FunctionNodeRandomValue")
    rs.data_type = "FLOAT"
    rs.inputs["Min"].default_value = scale[0]
    rs.inputs["Max"].default_value = scale[1]
    rs.inputs["Seed"].default_value = seed + 7
    pos = N.new("GeometryNodeInputPosition")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(pos.outputs[0], sep.inputs[0])
    size = rs.outputs["Value"]
    if carnation:
        # open where the bloom front has passed: size * smoothstep(front - distance from the seed bed)
        front = N.new("ShaderNodeValue")
        front.name = front.label = "Front"
        ln = N.new("ShaderNodeVectorMath")
        ln.operation = "LENGTH"
        flat = N.new("ShaderNodeCombineXYZ")
        L.new(sep.outputs["X"], flat.inputs["X"])
        L.new(sep.outputs["Y"], flat.inputs["Y"])
        L.new(flat.outputs[0], ln.inputs[0])
        sub = N.new("ShaderNodeMath")
        sub.operation = "SUBTRACT"
        L.new(front.outputs[0], sub.inputs[0])
        L.new(ln.outputs["Value"], sub.inputs[1])
        mr = N.new("ShaderNodeMapRange")
        mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value = -0.5
        mr.inputs["From Max"].default_value = 3.0
        mr.inputs["To Min"].default_value = 0.02
        L.new(sub.outputs[0], mr.inputs["Value"])
        mul = N.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        L.new(size, mul.inputs[0])
        L.new(mr.outputs["Result"], mul.inputs[1])
        size = mul.outputs[0]
    L.new(size, inst.inputs["Scale"])
    # the wind wave: lean = 0.06 + Amp * g^2, g = 0.5 + 0.5 sin(k (y + 0.3 x) - Phase), downwind (+y)
    phase = N.new("ShaderNodeValue")
    phase.name = phase.label = "Phase"
    amp_ = N.new("ShaderNodeValue")
    amp_.name = amp_.label = "Amp"
    m1 = N.new("ShaderNodeMath")
    m1.operation = "MULTIPLY_ADD"
    L.new(sep.outputs["X"], m1.inputs[0])
    m1.inputs[1].default_value = 0.3
    L.new(sep.outputs["Y"], m1.inputs[2])
    m2 = N.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    L.new(m1.outputs[0], m2.inputs[0])
    m2.inputs[1].default_value = WAVE_K
    m3 = N.new("ShaderNodeMath")
    m3.operation = "SUBTRACT"
    L.new(m2.outputs[0], m3.inputs[0])
    L.new(phase.outputs[0], m3.inputs[1])
    s1 = N.new("ShaderNodeMath")
    s1.operation = "SINE"
    L.new(m3.outputs[0], s1.inputs[0])
    g = N.new("ShaderNodeMath")
    g.operation = "MULTIPLY_ADD"
    L.new(s1.outputs[0], g.inputs[0])
    g.inputs[1].default_value = 0.5
    g.inputs[2].default_value = 0.5
    g2 = N.new("ShaderNodeMath")
    g2.operation = "POWER"
    L.new(g.outputs[0], g2.inputs[0])
    g2.inputs[1].default_value = 2.0
    la = N.new("ShaderNodeMath")
    la.operation = "MULTIPLY_ADD"
    L.new(g2.outputs[0], la.inputs[0])
    L.new(amp_.outputs[0], la.inputs[1])
    la.inputs[2].default_value = 0.06
    neg = N.new("ShaderNodeMath")
    neg.operation = "MULTIPLY"
    L.new(la.outputs[0], neg.inputs[0])
    neg.inputs[1].default_value = -1.0
    # a little per-plant flutter on the side axis
    rf = N.new("FunctionNodeRandomValue")
    rf.data_type = "FLOAT"
    rf.inputs["Min"].default_value = -0.06
    rf.inputs["Max"].default_value = 0.06
    rf.inputs["Seed"].default_value = seed + 3
    bend = N.new("ShaderNodeCombineXYZ")
    L.new(neg.outputs[0], bend.inputs["X"])
    L.new(rf.outputs["Value"], bend.inputs["Y"])
    rot = N.new("GeometryNodeRotateInstances")
    rot.inputs["Local Space"].default_value = False
    L.new(inst.outputs["Instances"], rot.inputs["Instances"])
    ipos = N.new("GeometryNodeInputPosition")            # bend each stalk about its own base
    L.new(ipos.outputs[0], rot.inputs["Pivot Point"])
    e2r = N.new("FunctionNodeEulerToRotation")
    L.new(bend.outputs[0], e2r.inputs[0])
    L.new(e2r.outputs[0], rot.inputs["Rotation"])
    L.new(rot.outputs["Instances"], go.inputs[0])
    return ng


def area_mesh(name, x0, x1, y0, y1, step, holes=(), ground=True, cut=None):
    """A ground-following grid over a rectangle, with round holes (clearings) left out."""
    bm = bmesh.new()
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    vv = {}
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + i * step, y0 + j * step
            vv[i, j] = bm.verts.new((x, y, H(x, y)))
    for i in range(nx - 1):
        for j in range(ny - 1):
            cx, cy = x0 + (i + 0.5) * step, y0 + (j + 0.5) * step
            if any(math.hypot(cx - a, cy - b) < r for a, b, r in holes):
                continue
            if cut and cut[0] < cx < cut[1] and cut[2] < cy < cut[3]:
                continue
            bm.faces.new((vv[i, j], vv[i + 1, j], vv[i + 1, j + 1], vv[i, j + 1]))
    return B.obj_from_bm(name, bm, None, smooth=False)


# ------------------------------------------------------------------------------------------------ the world
class Field:
    def __init__(self, light=False):
        B.clear()
        self.sun = B.world(sun_el=19.0, sun_az=200.0, haze=0.0, warm=1.4)
        self._ground()
        self.wheat = wheat_material()
        protos = []
        for k in range(3):
            p = stalk_mesh("Stalk%d" % k, height=1.0 + 0.08 * k, seed=k)
            p.data.materials.append(self.wheat)
            p.hide_render = True
            p.hide_viewport = True
            protos.append(p)
        coll = bpy.data.collections.new("StalkProtos")
        for p in protos:
            coll.objects.link(p)
        self.gn = []
        holes = [(P0[0], P0[1], 2.1), (K[0], K[1], 0.9), (R[0], R[1], 3.0)]
        # a path through the wheat wherever the camera flies low
        for k in range(int((T1 - T0) / 0.25) + 1):
            c = cam_state(T0 + 0.25 * k)[0]
            if c.z < H(c.x, c.y) + 2.3:
                holes.append((c.x, c.y, 1.1))
        dens_near = 40 if light else 150
        near = area_mesh("Near", -40, 40, -40, 70, 1.0, holes)
        far = area_mesh("Far", -160, 160, -80, 260, 4.0, holes, cut=(-40, 40, -40, 70))
        for ob, dens, sc, nr, fl in ((near, dens_near, (0.85, 1.12), 7.0, 0.07),
                                     (far, 8 if light else 16, (0.95, 1.25), 40.0, 0.3)):
            for k, p in enumerate(protos):
                ng = field_nodes("%s%d" % (ob.name, k), p, dens / 3.0, scale=sc, near=nr, floor=fl)
                if k == 0:
                    host = ob
                else:
                    host = bpy.data.objects.new("%s%d" % (ob.name, k), ob.data)
                    bpy.context.scene.collection.objects.link(host)
                md = host.modifiers.new("field", "NODES")
                md.node_group = ng
                self.gn.append(ng)
        # carnations through the field: they open as the bloom front passes
        cprotos = [B.flower_proto("Carn%d" % k, c, k + 5) for k, c in
                   enumerate((COL["coral"], COL["rose"], COL["blush"], COL["gold"]))]
        fprotos = []
        for p in cprotos:
            p.hide_render = True
            p.hide_viewport = True
            # a field copy whose stem stands on the ground and whose head rises a little above the wheat
            fp = p.copy()
            fp.data = p.data.copy()
            fp.data.transform(__import__("mathutils").Matrix.Translation((0, 0, 0.95)))
            bpy.context.scene.collection.objects.link(fp)
            fp.hide_render = True
            fp.hide_viewport = True
            fprotos.append(fp)
        for ob, dens in ((near, 1.4 if light else 3.0), (far, 0.25 if light else 0.6)):
            for k, p in enumerate(fprotos):
                ng = field_nodes("C%s%d" % (ob.name, k), p, dens / 4.0, scale=(0.9, 1.35), carnation=True,
                                 near=18.0, floor=0.25)
                host = bpy.data.objects.new("C%s%d" % (ob.name, k), ob.data)
                bpy.context.scene.collection.objects.link(host)
                md = host.modifiers.new("field", "NODES")
                md.node_group = ng
                self.gn.append(ng)
        self.cprotos = cprotos
        self._seed_bed()
        self._parting()
        self._bowed()
        self.ring = self._respect_ring()
        self.words = self._expressions()
        self.kind = self._kind_words()
        self.motes = self._motes()
        self.chaff = self._chaff()
        self.orbs = self._orbs()
        self.emblem = self._emblem()
        self.cam = B.camera((0, -10, 3), (0, 0, 1), lens=35.0, focus=8.0, fstop=4.0)

    def _ground(self):
        bm = bmesh.new()
        n, size = 200, 900.0
        vv = {}
        for i in range(n):
            for j in range(n):
                u, v = i / (n - 1), j / (n - 1)
                x = (u - 0.5) * size
                y = -120.0 + (v ** 1.5) * size
                vv[i, j] = bm.verts.new((x, y, H(x, y)))
        for i in range(n - 1):
            for j in range(n - 1):
                bm.faces.new((vv[i, j], vv[i + 1, j], vv[i + 1, j + 1], vv[i, j + 1]))
        soil = B.noise_bump(B.mat("Soil", "#5A4030", rough=0.95), scale=60.0, strength=0.5,
                            mix_color=("#6A4C38", "#9A7656"))
        # far away the soil gives way to the gold of the field
        nt = soil.node_tree
        b = nt.nodes["Principled BSDF"]
        cam_d = nt.nodes.new("ShaderNodeCameraData")
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 8.0
        mr.inputs["From Max"].default_value = 30.0
        nt.links.new(cam_d.outputs["View Distance"], mr.inputs["Value"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(mr.outputs["Result"], mix.inputs[0])
        old = [l for l in nt.links if l.to_socket == b.inputs["Base Color"]][0].from_socket
        nt.links.new(old, mix.inputs[6])
        # the far field: gold with a fine stalk texture, and the wind waves as travelling bands of light
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        m1 = nt.nodes.new("ShaderNodeMath")
        m1.operation = "MULTIPLY_ADD"
        nt.links.new(sep.outputs["X"], m1.inputs[0])
        m1.inputs[1].default_value = 0.3
        nt.links.new(sep.outputs["Y"], m1.inputs[2])
        m2 = nt.nodes.new("ShaderNodeMath")
        m2.operation = "MULTIPLY"
        nt.links.new(m1.outputs[0], m2.inputs[0])
        m2.inputs[1].default_value = WAVE_K
        ph = nt.nodes.new("ShaderNodeValue")
        ph.name = ph.label = "Phase"
        am = nt.nodes.new("ShaderNodeValue")
        am.name = am.label = "Amp"
        m3 = nt.nodes.new("ShaderNodeMath")
        m3.operation = "SUBTRACT"
        nt.links.new(m2.outputs[0], m3.inputs[0])
        nt.links.new(ph.outputs[0], m3.inputs[1])
        sn = nt.nodes.new("ShaderNodeMath")
        sn.operation = "SINE"
        nt.links.new(m3.outputs[0], sn.inputs[0])
        g = nt.nodes.new("ShaderNodeMath")
        g.operation = "MULTIPLY_ADD"
        nt.links.new(sn.outputs[0], g.inputs[0])
        g.inputs[1].default_value = 0.5
        g.inputs[2].default_value = 0.5
        ga = nt.nodes.new("ShaderNodeMath")
        ga.operation = "MULTIPLY"
        nt.links.new(g.outputs[0], ga.inputs[0])
        nt.links.new(am.outputs[0], ga.inputs[1])
        wt = nt.nodes.new("ShaderNodeTexWave")
        wt.wave_type = "BANDS"
        wt.inputs["Scale"].default_value = 40.0
        wt.inputs["Distortion"].default_value = 8.0
        nt.links.new(tc.outputs["Object"], wt.inputs["Vector"])
        gold = nt.nodes.new("ShaderNodeValToRGB")
        gold.color_ramp.elements[0].color = B.hexrgb("#A88438")
        gold.color_ramp.elements[1].color = B.hexrgb("#D8B460")
        nt.links.new(wt.outputs["Fac"], gold.inputs["Fac"])
        bright = nt.nodes.new("ShaderNodeMix")
        bright.data_type = "RGBA"
        nt.links.new(ga.outputs[0], bright.inputs[0])
        nt.links.new(gold.outputs["Color"], bright.inputs[6])
        bright.inputs[7].default_value = B.hexrgb("#F6DC92")
        nt.links.new(bright.outputs[2], mix.inputs[7])
        nt.links.new(mix.outputs[2], b.inputs["Base Color"])
        self.ground_phase, self.ground_amp = ph, am
        B.obj_from_bm("Ground", bm, soil)

    def _seed_bed(self):
        """The ripe head and its grains; the shoots that grow from them and become the first carnations."""
        rng = random.Random(5)
        # the mother stalk, heavy with grain, nodding over the bed
        st = stalk_mesh("Mother", height=1.0, seed=9, heavy=2.2)
        st.data.materials.append(self.wheat)
        st.location = (HEAD.x, HEAD.y, z0)
        st.rotation_euler = (0.12, -0.05, 0.4)
        self.mother = st
        grain_m = B.mat("Grain", "#D7A94E", rough=0.45, sss=0.3, emit="#FFD58A", strength=0.0)
        self.grain_m = grain_m
        beats = [b for b in BEATS if 21.4 <= b <= 27.0][:8]
        self.grains, self.shoots = [], []
        leaf = B.mat("Shoot", "#6FA84A", rough=0.5, sss=0.4)
        sprout_beats = [b for b in BEATS if 27.4 <= b <= 36.0]
        for k, tb in enumerate(beats):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=12, ring_count=8)
            g = bpy.context.object
            g.scale = (0.006, 0.006, 0.011)
            g.data.materials.append(grain_m)
            a = 2 * math.pi * k / len(beats) + rng.uniform(-0.3, 0.3)
            r = 0.12 + 0.22 * rng.random()
            land = Vector((P0[0] + r * math.cos(a), P0[1] + r * math.sin(a) + 0.15, z0 + 0.006))
            self.grains.append(dict(ob=g, t=tb, land=land, spin=rng.uniform(4, 9)))
            # its shoot: a curved green stem that rises, two leaves, a bud that opens into a carnation
            ts = sprout_beats[k % len(sprout_beats)] if k < len(sprout_beats) else 27.4 + k
            piv = bpy.data.objects.new("ShootP%d" % k, None)
            bpy.context.scene.collection.objects.link(piv)
            piv.location = land
            bpy.ops.mesh.primitive_cylinder_add(radius=0.0035, depth=1.0, vertices=6, location=(0, 0, 0.5))
            stem = bpy.context.object
            stem.data.materials.append(leaf)
            stem.parent = piv
            leaves = []
            for j, ang in enumerate((0.3, 3.5)):
                bmx = bmesh.new()
                prev = None
                for i in range(6):
                    s = i / 5
                    rr = 0.09 * s
                    z = 0.25 + rr * 0.7 - 1.6 * rr * rr
                    w = 0.01 * math.sin(math.pi * min(s * 1.2, 1)) + 0.001
                    cx, cy = rr * math.cos(ang), rr * math.sin(ang)
                    px, py = -math.sin(ang) * w, math.cos(ang) * w
                    va, vb = bmx.verts.new((cx + px, cy + py, z)), bmx.verts.new((cx - px, cy - py, z))
                    if prev:
                        bmx.faces.new((prev[0], prev[1], vb, va))
                    prev = (va, vb)
                lf = B.obj_from_bm("Leaf%d_%d" % (k, j), bmx, leaf)
                lf.parent = piv
                leaves.append(lf)
            head = bpy.data.objects.new("Bloom%d" % k, self.cprotos[k % 4].data)
            bpy.context.scene.collection.objects.link(head)
            head.parent = piv
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, segments=10, ring_count=6)
            bud = bpy.context.object
            bud.scale = (1, 1, 1.6)
            bud.data.materials.append(leaf)
            bud.parent = piv
            self.shoots.append(dict(piv=piv, stem=stem, leaves=leaves, head=head, bud=bud, t=ts,
                                    tall=rng.uniform(0.75, 0.95), tilt=(rng.uniform(-0.12, 0.12),
                                                                        rng.uniform(-0.12, 0.12))))

    def _parting(self):
        """Concession: a ring of tall stalks around the seed bed that bow aside to let the sun reach the shoots."""
        rng = random.Random(12)
        self.part = []
        for i in range(70):
            a = rng.random() * 2 * math.pi
            r = 1.75 + 0.35 * rng.random()
            x, y = P0[0] + r * math.cos(a), P0[1] + r * math.sin(a)
            ob = bpy.data.objects.new("Pt%d" % i, bpy.data.objects["Stalk%d" % (i % 3)].data)
            bpy.context.scene.collection.objects.link(ob)
            ob.location = (x, y, H(x, y))
            s = rng.uniform(0.95, 1.15)
            ob.scale = (s, s, s)
            self.part.append(dict(ob=ob, a=a, spin=rng.random() * 6.28, x=x, y=y))

    def _bowed(self):
        """Consideration: one stalk bowed low under a heavy head, lifted by the stalks beside it."""
        x, y = K
        st = stalk_mesh("Heavy", height=1.0, seed=21, heavy=2.0)
        st.data.materials.append(self.wheat)
        st.location = (x, y, zk)
        self.heavy = st
        self.helpers = []
        for k, (dx, dy) in enumerate(((-0.35, 0.12), (0.35, 0.1), (-0.2, 0.35), (0.22, 0.32))):
            ob = bpy.data.objects.new("Help%d" % k, bpy.data.objects["Stalk%d" % (k % 3)].data)
            bpy.context.scene.collection.objects.link(ob)
            ob.location = (x + dx, y + dy, H(x + dx, y + dy))
            self.helpers.append(dict(ob=ob, dx=dx, dy=dy))
        for i in range(40):                       # a thicket around them
            rng = random.Random(i)
            a, r = rng.random() * 6.28, 0.55 + 0.4 * rng.random()
            ob = bpy.data.objects.new("Kt%d" % i, bpy.data.objects["Stalk%d" % (i % 3)].data)
            bpy.context.scene.collection.objects.link(ob)
            xx, yy = x + r * math.cos(a), y + r * math.sin(a)
            ob.location = (xx, yy, H(xx, yy))
            ob.rotation_euler = (0, 0, rng.random() * 6.28)
            self.helpers.append(dict(ob=ob, dx=None, x=xx, y=yy))

    def _text(self, txt, colour, size, font, strength=1.0):
        cu = bpy.data.curves.new("t" + txt[:8], "FONT")
        cu.body = txt
        cu.font = bpy.data.fonts.load(font, check_existing=True)
        cu.size = size
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.extrude = 0.012 * size
        ob = bpy.data.objects.new("t" + txt[:8], cu)
        bpy.context.scene.collection.objects.link(ob)
        c = B.hexrgb(colour)
        m = B.mat("M" + txt[:8], (c[0] ** 1.8, c[1] ** 1.8, c[2] ** 1.8, 1.0), rough=0.35, emit=colour,
                  strength=strength * 0.16)
        ob.data.materials.append(m)
        ob.visible_shadow = False
        return ob

    def _respect_ring(self):
        """Respect: a quiet clearing, seven carnations in a ring with a greeting above each in its own language."""
        hello = ["Hello", "안녕하세요", "Hola", "Bonjour", "Ciao", "Olá", "こんにちは"]
        out = []
        for k, w in enumerate(hello):
            a = 2 * math.pi * k / 7
            x, y = R[0] + 1.6 * math.sin(a), R[1] - 1.6 * math.cos(a)
            piv = bpy.data.objects.new("Rp%d" % k, None)
            bpy.context.scene.collection.objects.link(piv)
            piv.location = (x, y, H(x, y))
            f = bpy.data.objects.new("Rf%d" % k, self.cprotos[k % 4].data)
            bpy.context.scene.collection.objects.link(f)
            f.parent = piv
            f.scale = (1.5, 1.5, 1.5)
            f.location = (0, 0, 0.45 * 1.5)
            font = CJK if any(ord(ch) > 0x2000 for ch in w) else B.FONT
            col = (COL["coral"], COL["rose"], COL["gold"], COL["lav"])[k % 4]
            tx = self._text(w, col, size=0.13 * (0.85 if font == CJK else 1.0), font=font)
            tx.location = (x, y, H(x, y) + 1.12)
            out.append(dict(piv=piv, f=f, tx=tx, mat=tx.data.materials[0], p=Vector((x, y, H(x, y)))))
        return out

    def _expressions(self):
        spec = [
            ("Concession", "“Please, after you.”", COL["concession"], 44.84, 53.0,
             (P0[0], P0[1] + 1.2, z0 + 1.05), 0.26),
            ("Consideration", "“Can I give you a hand with anything?”", COL["consideration"], 82.62, 88.6,
             (K[0], K[1] + 1.2, zk + 1.32), 0.105),
            ("Respect", "“I'd love to hear more about your thoughts.”", COL["respect"], 90.94, 97.6,
             (R[0], R[1] + 1.9, zr + 1.62), 0.17),
        ]
        out = []
        for label, phrase, col, ta, tb, loc, size in spec:
            obs = B.lit_words(label, phrase, col, col, loc=loc, rot=(math.radians(88), 0, 0), size=size,
                              label_size=size * 0.3, strength=2.0)
            light = bpy.data.objects[[o.name for o in bpy.data.objects if o.name.startswith("WordLight")][-1]]
            light.data.energy = 6.0
            light.data.shadow_soft_size = 0.4
            out.append(dict(obs=obs, light=light, ta=ta, tb=tb, loc=Vector(loc), e=6.0))
        return out

    def _kind_words(self):
        spec = [("Thank you", 116.0, (-14, 40), COL["gold"]), ("고마워요", 117.6, (10, 48), COL["coral"]),
                ("Gracias", 119.2, (-6, 58), COL["rose"]), ("Merci", 120.8, (14, 66), COL["gold"]),
                ("ありがとう", 122.4, (-12, 72), COL["coral"]), ("Cheer up", 124.0, (4, 80), COL["rose"])]
        out = []
        for txt, ta, (x, y), col in spec:
            font = CJK if any(ord(ch) > 0x2000 for ch in txt) else B.FONT
            ob = self._text(txt, col, size=2.2 * (0.85 if font == CJK else 1.0), font=font, strength=1.4)
            out.append(dict(ob=ob, ta=ta, tb=ta + 5.0, base=Vector((x, y, H(x, y) + 3.0))))
        return out

    def _motes(self):
        rng = random.Random(41)
        self.mote_mat = B.mat("MoteM", "#FFF2D6", emit="#FFE2A8", strength=6.0)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=1)
        proto = bpy.context.object
        proto.data.materials.append(self.mote_mat)
        proto.hide_render = True
        out = []
        for i in range(240):
            ob = bpy.data.objects.new("mt%d" % i, proto.data)
            bpy.context.scene.collection.objects.link(ob)
            out.append(dict(ob=ob, u=(rng.random(), rng.random(), rng.random())))
        return out

    def _chaff(self):
        """Petals and bits of golden chaff on the breeze."""
        rng = random.Random(31)
        protos = []
        for k, c in enumerate((COL["coral"], COL["rose"], COL["blush"], "#E8C46A", "#E8C46A")):
            bm = bmesh.new()
            bmesh.ops.create_circle(bm, cap_ends=True, segments=10, radius=1.0)
            for v in bm.verts:
                v.co.y *= 0.6 if k < 3 else 0.25
                v.co.z = 0.3 * v.co.x ** 2
            protos.append(B.obj_from_bm("Chaff%d" % k, bm, B.mat("ChaffM%d" % k, c, rough=0.5, sss=0.4)))
        for p in protos:
            p.hide_render = True
        out = []
        for i in range(600):
            ob = bpy.data.objects.new("ch%d" % i, protos[rng.randrange(5)].data)
            bpy.context.scene.collection.objects.link(ob)
            out.append(dict(ob=ob, u=(rng.random(), rng.random(), rng.random()),
                            r=(rng.random() * 6, rng.random() * 6, rng.random() * 6),
                            w=(rng.uniform(0.6, 1.6), rng.uniform(0.6, 1.6), rng.uniform(0.6, 1.6)),
                            s=rng.uniform(0.7, 1.4), k=rng.random()))
        return out

    def _orbs(self):
        rng = random.Random(51)
        m = B.mat("OrbM", "#FFF1D0", emit="#FFD27F", strength=10.0)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=2)
        proto = bpy.context.object
        proto.data.materials.append(m)
        proto.hide_render = True
        out = []
        for i in range(300):
            ob = bpy.data.objects.new("orb%d" % i, proto.data)
            bpy.context.scene.collection.objects.link(ob)
            x, y = rng.uniform(-40, 40), rng.uniform(10, 90)
            out.append(dict(ob=ob, a=Vector((x, y, H(x, y) + 1.2)), ts=115.3 + rng.random() * 9.0,
                            ph=rng.random() * 6.28, s=rng.uniform(0.08, 0.16)))
        return out

    def _emblem(self):
        ey, ez = EMBLEM.y, EMBLEM.z
        gold = B.heart_curve("HeartGold", -2.3, ez, 5.0, COL["heart_gold"], ey + 0.5, strength=1.0)
        rose = B.heart_curve("HeartRose", 2.3, ez, 5.0, COL["heart_rose"], ey + 0.7, strength=1.0)
        before = set(bpy.data.objects)
        B.globe((0, ey, ez + 0.4), 2.9)
        globe = [o for o in bpy.data.objects if o not in before]
        piv = bpy.data.objects.new("GlobePivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (0, ey, ez + 0.4)
        for o in globe:
            loc = o.location.copy()
            o.parent = piv
            o.location = loc - piv.location
        hp = []
        for hrt in (gold, rose):
            p = bpy.data.objects.new(hrt.name + "P", None)
            bpy.context.scene.collection.objects.link(p)
            p.location = (0, ey, ez)
            hrt.parent = p
            hrt.location = (0, hrt.location.y - ey, -ez)
            hp.append(p)
        return dict(globe=piv, hearts=hp)

    # ---------------------------------------------------------------------------------------- one moment
    def update(self, t):
        sw = swell(t)
        pos, tgt, lens = cam_state(t)
        self.cam.location = pos
        self.cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
        self.cam.data.lens = lens
        d = (tgt - pos).length
        self.cam.data.dof.focus_distance = d
        self.cam.data.dof.aperture_fstop = 2.8 if d < 2.0 else (4.0 if d < 10 else 8.0)
        self.sun.data.energy = 4.8 + 2.2 * math.exp(-((t - 64.8) / 2.2) ** 2) + 1.6 * ss(124.0, 128.0, t) + 0.8 * sw
        # the field: wind waves and the bloom front
        ph, am = WAVE_W * t, amp(t)
        front = 0.0
        if t > 53.16:
            front = 2.0 + 60.0 * ss(53.16, 69.3, t) ** 1.2 + 140.0 * ss(97.7, 118.0, t)
        fw = (tgt - pos).normalized()
        self.ground_phase.outputs[0].default_value = ph
        self.ground_amp.outputs[0].default_value = am
        for ng in self.gn:
            for nm, v in (("Cam", pos), ("Fwd", fw)):
                for i, ax in enumerate("XYZ"):
                    ng.nodes[nm + ax].outputs[0].default_value = v[i]
            ng.nodes["Phase"].outputs[0].default_value = ph
            ng.nodes["Amp"].outputs[0].default_value = am
            if "Front" in ng.nodes:
                ng.nodes["Front"].outputs[0].default_value = front
        # the ripe head lets its grains go, one on each beat; they tumble down to the soil
        for g in self.grains:
            u = (t - g["t"]) / 0.9
            if u < 0:
                p = HEAD + Vector((0.004 * math.cos(g["spin"]), 0.004 * math.sin(g["spin"]), 0.02 * (g["spin"] - 6)))
                g["ob"].location = p
                g["ob"].hide_render = t < 19.0 and False
            else:
                e = min(u, 1.0)
                p = HEAD.lerp(g["land"], e) + Vector((0, 0, 0.12 * math.sin(math.pi * e)))
                if u > 1.0:                                       # a little bounce, then still
                    b = max(0.0, 1 - (u - 1) * 3) * 0.02 * abs(math.sin(9 * (u - 1)))
                    p = g["land"] + Vector((0, 0, b))
                g["ob"].location = p
                g["ob"].rotation_euler = (g["spin"] * e, 0.5 * g["spin"] * e, 0)
            sink = ss(g["t"] + 3.0, g["t"] + 5.0, t)               # it settles into the soil as it sprouts
            g["ob"].location.z -= 0.008 * sink
        self.grain_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = \
            1.5 * ss(21.0, 22.0, t) * (1 - ss(30.0, 36.0, t))
        # the shoots: sprout on their beat, grow tall, bud, and open into carnations on refrain 1
        for k, s in enumerate(self.shoots):
            grow = ss(s["t"], s["t"] + 2.0, t)
            tall = s["tall"] * (0.06 + 0.18 * grow + 0.76 * ss(36.0, 50.0, t))
            vis = t >= s["t"] - 0.05
            s["piv"].scale = (1.0, 1.0, 1.0)
            s["stem"].hide_render = not vis
            s["stem"].scale = (1.0, 1.0, max(tall, 0.001))
            s["stem"].location = (0, 0, max(tall, 0.001) / 2)        # the stem stands on the soil
            sway = lean(s["piv"].location.x, s["piv"].location.y, t) * 0.4
            s["piv"].rotation_euler = (s["tilt"][0] - sway, s["tilt"][1], 0)
            lf = ss(s["t"] + 0.6, s["t"] + 2.6, t)
            for j, l in enumerate(s["leaves"]):
                l.hide_render = lf < 0.02
                l.scale = (lf * (0.6 + 0.6 * ss(36.0, 50.0, t)),) * 3
                l.location = (0, 0, tall * (0.35 + 0.2 * j) - 0.25 * l.scale[2])
            bud = ss(38.0 + 0.3 * k, 41.0 + 0.3 * k, t)
            bloom = ss(53.16 + 0.25 * k, 55.5 + 0.25 * k, t)
            s["bud"].hide_render = bud < 0.02 or bloom > 0.9
            s["bud"].scale = (bud, bud, 1.6 * bud)
            s["bud"].location = (0, 0, tall + 0.01)
            s["head"].hide_render = bloom < 0.02
            s["head"].scale = (bloom * 0.9,) * 3
            s["head"].location = (0, 0, tall + 0.005)
        # the mother stalk: nods under its load, rises a little lighter as its grains go
        gone = sum(1 for g in self.grains if t > g["t"])
        self.mother.rotation_euler = (0.12 + 0.18 * (1 - gone / 8) - lean(*P0, t) * 0.6, -0.05, 0.4)
        # Concession: the tall wheat around the bed bows outward to let the morning sun in, then rises again
        open_ = ss(44.84, 47.5, t) * (1 - ss(53.5, 57.0, t))
        for p in self.part:
            out = math.radians(48) * open_
            w = lean(p["x"], p["y"], t)
            # bend away from the bed (about the tangent axis), plus the wind
            ax = Vector((-math.sin(p["a"]), math.cos(p["a"]), 0))
            from mathutils import Matrix, Quaternion
            q = Quaternion(ax, out) @ Quaternion((1, 0, 0), -w) @ Quaternion((0, 0, 1), p["spin"])
            p["ob"].rotation_euler = q.to_euler()
        # Consideration: the heavy stalk bows low; the stalks beside it lean in under it and lift it
        lift = ss(82.62, 86.0, t)
        hold = ss(81.8, 83.2, t) * (1 - ss(86.5, 88.5, t))
        self.heavy.rotation_euler = (math.radians(72) * (1 - lift) + math.radians(8) * lift - 0.3 * lean(*K, t), 0, 0)
        for h in self.helpers:
            w = lean(h["ob"].location.x, h["ob"].location.y, t)
            if h["dx"] is None:
                h["ob"].rotation_euler = (-w, 0, h["ob"].rotation_euler[2])
                continue
            toward = math.atan2(-h["dy"] + 0.4, -h["dx"])        # lean in under the heavy head (toward -y side)
            from mathutils import Quaternion
            ax = Vector((-math.sin(toward), math.cos(toward), 0))
            q = Quaternion(ax, math.radians(30) * hold) @ Quaternion((1, 0, 0), -w)
            h["ob"].rotation_euler = q.to_euler()
        # Respect: on each beat one carnation lifts its face to the light; the others turn toward it
        act = None
        if 89.0 <= t < 97.7:
            act = len([b for b in BEATS if 89.0 <= b <= t]) % len(self.ring)
        vis = ss(88.0, 89.5, t) * (1 - ss(98.0, 99.5, t))
        for k, r in enumerate(self.ring):
            p = r["p"]
            w = lean(p.x, p.y, t) * 0.5
            if act is None or k == act:
                r["piv"].rotation_euler = (-w + (0.0 if k != act else -0.05), 0, 0)
            else:
                q = self.ring[act]["p"]
                dvec = (q - p)
                yaw = math.atan2(dvec.y, dvec.x)
                from mathutils import Quaternion
                ax = Vector((-math.sin(yaw), math.cos(yaw), 0))
                r["piv"].rotation_euler = (Quaternion(ax, math.radians(22)) @ Quaternion((1, 0, 0), -w)).to_euler()
            r["tx"].hide_render = vis < 0.01
            r["tx"].scale = (max(vis, 0.01),) * 3
            yaw = math.atan2(-(pos.x - r["tx"].location.x), (pos.y - r["tx"].location.y))
            r["tx"].rotation_euler = (math.radians(88), 0, yaw + math.pi)
            r["mat"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = \
                0.16 * (1.0 if act is None else (4.0 if k == act else 0.6))
            sc_ = 1.5 if act != k else 1.75
            r["f"].scale = (sc_,) * 3
            r["f"].location = (0, 0, 0.45 * sc_)
        # the three expressions
        for w_ in self.words:
            u = ss(w_["ta"] - 0.3, w_["ta"] + 0.8, t) * (1 - ss(w_["tb"], w_["tb"] + 0.6, t))
            for o in w_["obs"]:
                o.hide_render = u < 0.01
                o.scale = (0.6 + 0.4 * u,) * 3 if u > 0 else (0.01,) * 3
            w_["obs"][0].location.z = w_["loc"].z + w_["obs"][1].data.size * 0.95 + 0.08 * (1 - u)
            w_["obs"][1].location.z = w_["loc"].z + 0.08 * (1 - u)
            for o in w_["obs"]:
                yaw = math.atan2(-(pos.x - o.location.x), (pos.y - o.location.y))
                o.rotation_euler = (math.radians(88), 0, yaw + math.pi)
            w_["light"].data.energy = w_["e"] * u
        # kind words rise over the field in refrain 2
        for kw in self.kind:
            u = (t - kw["ta"]) / (kw["tb"] - kw["ta"])
            v = 0.0 <= u <= 1.0
            kw["ob"].hide_render = not v
            if v:
                a = ss(0.0, 0.2, u) * (1 - ss(0.8, 1.0, u))
                p = kw["base"] + Vector((0, 0, 3.0 * u))
                kw["ob"].location = p
                kw["ob"].scale = (0.5 + 0.5 * a,) * 3 if a > 0.01 else (0.01,) * 3
                yaw = math.atan2(-(pos.x - p.x), (pos.y - p.y))
                kw["ob"].rotation_euler = (math.radians(88), 0, yaw + math.pi)
        # sparkles of morning light around the camera (brighter with the swell), sized to the shot
        scale = max(0.25, min(1.0, (tgt - pos).length / 8.0))
        self.mote_mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.0 + 9.0 * sw
        fwd = (tgt - pos).normalized()
        box = Vector((16.0, 16.0, 6.0)) * scale
        cen = pos + fwd * 6.0 * scale
        for m in self.motes:
            raw = Vector((m["u"][0] * box.x + 0.12 * t * scale, m["u"][1] * box.y + 0.25 * t * scale,
                          m["u"][2] * box.z + 0.05 * t * scale))
            rel = Vector(((raw.x - cen.x) % box.x - box.x / 2, (raw.y - cen.y) % box.y - box.y / 2,
                          (raw.z - cen.z) % box.z - box.z / 2))
            p = cen + rel
            p.z = max(p.z, H(p.x, p.y) + 0.05)
            m["ob"].location = p
            r_ = 0.0045 * scale
            m["ob"].scale = (r_,) * 3
        # chaff and petals on the wind (more with the swell, and in the interlude)
        dens = 0.2 + 0.8 * min(1.0, sw * 1.3)
        if 69.3 <= t < 80.6:
            dens = max(dens, 0.9)
        if t < 53.0:
            dens *= 0.5
        box = Vector((22.0, 22.0, 6.0)) * max(scale, 0.35)
        cen = pos + fwd * 8.0 * max(scale, 0.35)
        nv = int(len(self.chaff) * dens)
        for i, c in enumerate(self.chaff):
            c["ob"].hide_render = i >= nv
            if i >= nv:
                continue
            raw = Vector((c["u"][0] * box.x + 0.5 * t * c["w"][0], c["u"][1] * box.y + (1.2 + 2.0 * amp(t)) * t
                          * c["w"][1], c["u"][2] * box.z - 0.08 * t * c["w"][2]))
            rel = Vector(((raw.x - cen.x) % box.x - box.x / 2, (raw.y - cen.y) % box.y - box.y / 2,
                          (raw.z - cen.z) % box.z - box.z / 2))
            p = cen + rel + Vector((0.1 * math.sin(1.3 * t + 6 * c["k"]), 0, 0.06 * math.sin(2.1 * t + 9 * c["k"])))
            p.z = max(p.z, H(p.x, p.y) + 0.1)
            c["ob"].location = p
            c["ob"].rotation_euler = (c["r"][0] + 1.7 * t * c["w"][0], c["r"][1] + 1.1 * t, c["r"][2] + 0.9 * t)
            s = c["s"] * 0.03 * max(scale, 0.3)
            c["ob"].scale = (s,) * 3
        # refrain 2: light rises from across the field in a slow spiral, gathering into the Earth
        E = Vector((0.0, EMBLEM.y, EMBLEM.z + 0.4))
        for o in self.orbs:
            u = (t - o["ts"]) / (130.0 - o["ts"])
            v = 0.0 < u < 1.0
            o["ob"].hide_render = not v
            if not v:
                continue
            ang = o["ph"] + 5.0 * u
            spiral = Vector((math.cos(ang), math.sin(ang), 0)) * (8.0 * (1 - u) * math.sin(math.pi * min(u * 1.4, 1)))
            p = o["a"].lerp(E, u * u) + spiral + Vector((0, 0, 4.0 * math.sin(math.pi * u)))
            o["ob"].location = p
            k = o["s"] * ss(0.0, 0.08, u) * (1 - 0.6 * ss(0.85, 1.0, u))
            o["ob"].scale = (k,) * 3
        g = ss(127.2, 129.4, t)
        self.emblem["globe"].scale = (g,) * 3
        self.emblem["globe"].rotation_euler = (0, 0, 0.25 * t)
        for o in self.emblem["globe"].children:
            o.hide_render = g < 0.01
        for k, hp in enumerate(self.emblem["hearts"]):
            hgt = ss(129.4 + 0.3 * k, 131.4 + 0.3 * k, t)
            hp.scale = (hgt,) * 3
            for c in hp.children:
                c.hide_render = hgt < 0.01


def setup_render(res, samples):
    sc = bpy.context.scene
    B.render_setup(res, samples, "/tmp/x.png")
    sc.cycles.max_bounces = 2
    sc.cycles.diffuse_bounces = 1
    sc.cycles.glossy_bounces = 1
    sc.cycles.transmission_bounces = 2
    sc.cycles.seed = 7
    sc.cycles.use_animated_seed = False
    sc.render.use_persistent_data = True
    sc.render.fps = FPS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", nargs=2, type=int)
    ap.add_argument("--at", default="")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--res", type=int, default=1920)
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--light", action="store_true", help="fewer stalks, for quick local checks")
    ap.add_argument("--step", type=int, default=1, help="render every n-th frame (2: 30 fps, blended to 60 later)")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    os.makedirs(a.outdir, exist_ok=True)
    field = Field(light=a.light)
    setup_render(a.res, a.samples)
    sc = bpy.context.scene
    if a.at:
        jobs = [(float(x), os.path.join(a.outdir, "at_%06.2f.png" % float(x))) for x in a.at.split(",")]
    else:
        jobs = [(f / FPS, os.path.join(a.outdir, "f%06d.png" % f)) for f in range(a.frames[0], a.frames[1], a.step)]
    for t, path in jobs:
        if os.path.exists(path):
            continue
        field.update(min(max(t, T0), T1))
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("FRAME", path, flush=True)


if __name__ == "__main__":
    main()
