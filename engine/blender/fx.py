"""Learned effects: what Anthony's "Effects" playlist and the church's own videos teach, as reusable Blender parts.

Anthony, 2026-12-03, on the tutorial videos and the church's light figures: "I want them to be used and learned."
Each part below names the video and the moment it comes from. Everything is real 3D (meshes, curves, lights and
materials in the scene), is placed from the song clock so every render machine agrees, and needs only Blender.

    import fx
    comet = fx.Comet(path, "#FFD27A")      # then, every frame:  comet.frame(t)

Proofs of every part: tools/fx_demo (a short clip of each). Where each belongs in the songs: engine/blender/FX.md.
fx.LightFigure turns any mesh into a figure of light. In Songs 1 to 9 use it for hearts, the emblem and the
expression symbols (Anthony, 2026-12-03: no people or hands there); fx.robed_figure is for Songs 10 and 11.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector


# ------------------------------------------------------------------------------------------------ small things
def ss(a, b, x):
    """Smooth step from 0 at a to 1 at b."""
    if a == b:
        return 1.0 if x >= b else 0.0
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def settle(u, over=1.25):
    """0 to 1 with one soft overshoot (video 15 at 3:28: each word overshoots once and settles)."""
    u = min(1.0, max(0.0, u)) - 1
    return 1 + (over + 1) * u ** 3 + over * u ** 2


def rgb(hexcolour):
    """A web colour as linear red, green, blue."""
    out = []
    for i in (1, 3, 5):
        c = int(hexcolour[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return np.array(out)


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def stagger(count, start, gap):
    """Start times for arrivals that overlap (video 07 at 0:09 to 0:12: each card starts while the last still moves)."""
    return [start + gap * i for i in range(count)]


def spotlight(count, chosen, amount, dim=0.25):
    """Gains that keep one light bright and ease the others down (video 21 at 5:49, video 05 at 1:49)."""
    return [1.0 if i == chosen else 1.0 - (1.0 - dim) * amount for i in range(count)]


def nearest(points, query, k=3):
    """The k points nearest a query (video 09 at 6:00: a search picks the three nearest, which become the next event)."""
    d = [(Vector(p) - Vector(query)).length for p in points]
    return sorted(range(len(points)), key=d.__getitem__)[:k]


def in_front(cam, x, y, distance):
    """A place in front of the camera: x and y from -1 to 1 across the picture, at this distance in metres."""
    frame = cam.data.view_frame(scene=bpy.context.scene)
    depth = -frame[0].z
    half_w, half_h = abs(frame[0].x), abs(frame[0].y)
    return cam.matrix_world @ Vector((x * half_w * distance / depth, y * half_h * distance / depth, -distance))


class Cues:
    """Named moments of a song (video 12 at 15:08: every cue is tied to a moment in the sound)."""

    def __init__(self, downbeats=(), **named):
        self.downbeats = sorted(downbeats)
        self.named = dict(named)

    def at(self, name):
        return self.named[name]

    def on_downbeat(self, t):
        """The downbeat nearest t, so an arrival lands on the music."""
        return min(self.downbeats, key=lambda d: abs(d - t)) if self.downbeats else t


# ------------------------------------------------------------------------------------------------ materials
def _clear(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    for n in list(nodes):
        nodes.remove(n)
    return mat, nodes, mat.node_tree.links.new, nodes.new("ShaderNodeOutputMaterial")


def glow_material(name, strength=6.0):
    """Light whose colour and brightness come from each point (the "glow" colour on the mesh). Dark points vanish."""
    mat, nodes, join, out = _clear(name)
    attr = nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "glow"
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    mix = nodes.new("ShaderNodeMixShader")
    join(attr.outputs["Color"], em.inputs["Color"])
    join(attr.outputs["Alpha"], mix.inputs[0])
    join(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    join(em.outputs[0], mix.inputs[2])
    join(mix.outputs[0], out.inputs["Surface"])
    return mat


def paper(name, colour="#F7EBD6", glow=0.0, rough=0.6):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb(colour), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*rgb(colour), 1)
    b.inputs["Emission Strength"].default_value = glow
    return mat


def light(name, colour, strength):
    mat, nodes, join, out = _clear(name)
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb(colour), 1)
    em.inputs["Strength"].default_value = strength
    join(em.outputs[0], out.inputs["Surface"])
    mat["power"] = 0
    return mat, em.inputs["Strength"]


def add_sweep(mat, origin, tint, soft=0.4):
    """A colour that spreads through a surface from one place (video 14 at 4:57: a change that sweeps by depth;
    video 23: the light leaves the place warmer). Returns the sockets to drive: front (metres the colour has
    reached), trail (metres behind the front where it lets go; leave large for a change that stays) and amount."""
    nodes, join = mat.node_tree.nodes, mat.node_tree.links.new
    shader = nodes["Principled BSDF"]
    base = shader.inputs["Base Color"]
    geo = nodes.new("ShaderNodeNewGeometry")
    dist = nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = tuple(origin)
    join(geo.outputs["Position"], dist.inputs[0])
    lead = nodes.new("ShaderNodeMath")                       # front minus distance
    lead.operation = "SUBTRACT"
    lead.inputs[0].default_value = 0.0
    join(dist.outputs["Value"], lead.inputs[1])
    edge = nodes.new("ShaderNodeMapRange")
    edge.inputs["From Max"].default_value = soft
    join(lead.outputs[0], edge.inputs["Value"])
    back = nodes.new("ShaderNodeMath")                       # how far behind the front, minus the trail
    back.operation = "SUBTRACT"
    back.inputs[1].default_value = 1000.0
    join(lead.outputs[0], back.inputs[0])
    gone = nodes.new("ShaderNodeMapRange")
    gone.inputs["From Max"].default_value = soft
    join(back.outputs[0], gone.inputs["Value"])
    keep = nodes.new("ShaderNodeMath")
    keep.operation = "SUBTRACT"
    keep.inputs[0].default_value = 1.0
    join(gone.outputs[0], keep.inputs[1])
    both = nodes.new("ShaderNodeMath")
    both.operation = "MULTIPLY"
    join(edge.outputs[0], both.inputs[0])
    join(keep.outputs[0], both.inputs[1])
    amount = nodes.new("ShaderNodeMath")
    amount.operation = "MULTIPLY"
    amount.inputs[1].default_value = 1.0
    join(both.outputs[0], amount.inputs[0])
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    was = base.links[0].from_socket if base.is_linked else None
    if was is not None:
        join(was, mix.inputs[6])
    else:
        mix.inputs[6].default_value = base.default_value
    mix.inputs[7].default_value = (*rgb(tint), 1)
    join(amount.outputs[0], mix.inputs[0])
    join(mix.outputs[2], base)
    return dict(front=lead.inputs[0], trail=back.inputs[1], amount=amount.inputs[1])


# ------------------------------------------------------------------------------------------------ points of light
_G = (1 + 5 ** 0.5) / 2
_OCT = np.array([[-1, _G, 0], [1, _G, 0], [-1, -_G, 0], [1, -_G, 0], [0, -1, _G], [0, 1, _G], [0, -1, -_G], [0, 1, -_G],
                 [_G, 0, -1], [_G, 0, 1], [-_G, 0, -1], [-_G, 0, 1]], float) / (1 + _G * _G) ** 0.5
_OCT_F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
          (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7),
          (9, 8, 1)]                                                   # a small round body (an icosahedron) for each light
_NV = len(_OCT)


def _finer(verts, faces):
    """Each triangle into four, pushed out to the ball: a rounder body for a light that is seen large."""
    verts, seen, out = [tuple(v) for v in verts], {}, []

    def mid(a, b):
        key = (min(a, b), max(a, b))
        if key not in seen:
            m = np.add(verts[a], verts[b])
            seen[key] = len(verts)
            verts.append(tuple(m / np.linalg.norm(m)))
        return seen[key]
    for a, b, c in faces:
        ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
        out += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
    return np.array(verts), out


_BALL, _BALL_F = _finer(*_finer(_OCT, _OCT_F))                        # 162 points: a true round light


class Lights:
    """Many small lights in one object, each with its own place, size, colour and brightness."""

    def __init__(self, name, positions, sizes, strength=6.0, round=False):
        """round=True gives each light a true ball (for a few lights seen large); the default is a light 20-sided
        body, which is right for sparkle and trails where each light is a few pixels."""
        self.p = np.asarray(positions, float).reshape(-1, 3).copy()
        self.n = len(self.p)
        self.s = np.broadcast_to(np.asarray(sizes, float).reshape(-1), (self.n,)).copy()
        self.body, body_faces = (_BALL, _BALL_F) if round else (_OCT, _OCT_F)
        self.nv = len(self.body)
        mesh = bpy.data.meshes.new(name)
        faces = [(a + self.nv * i, b + self.nv * i, c + self.nv * i) for i in range(self.n) for a, b, c in body_faces]
        mesh.from_pydata(self._verts().tolist(), [], faces)
        mesh.color_attributes.new("glow", "FLOAT_COLOR", "POINT")
        mesh.materials.append(glow_material(name, strength))
        self.ob = link(bpy.data.objects.new(name, mesh))
        self.colour(np.ones(3), np.ones(self.n))

    def _verts(self):
        return (self.p[:, None, :] + self.s[:, None, None] * self.body[None, :, :]).reshape(-1, 3)

    def place(self, positions=None, sizes=None):
        if positions is not None:
            self.p = np.asarray(positions, float).reshape(-1, 3)
        if sizes is not None:
            self.s = np.broadcast_to(np.asarray(sizes, float).reshape(-1), (self.n,)).copy()
        self.ob.data.vertices.foreach_set("co", self._verts().ravel())
        self.ob.data.update()

    def colour(self, colours, gain):
        c = np.empty((self.n, 4))
        c[:, :3] = np.broadcast_to(np.asarray(colours, float).reshape(-1, 3), (self.n, 3)) * np.asarray(gain)[:, None]
        c[:, 3] = np.clip(np.asarray(gain) * 3, 0, 1)
        self.ob.data.color_attributes["glow"].data.foreach_set("color", np.repeat(c, self.nv, axis=0).ravel())
        self.ob.data.update()


class Stars:
    """Star glints on chosen lights only (video 03 at 2:58: a strong cross, with weaker diagonals at 45 degrees on
    the hero stars, each arm in the light's own colour). They are thin blades of light that face the camera."""

    def __init__(self, name, positions, sizes, colours, cam, eight=False, strength=10.0, width=0.07):
        self.p = np.asarray(positions, float).reshape(-1, 3)
        self.n = len(self.p)
        self.sizes = np.broadcast_to(np.asarray(sizes, float).reshape(-1), (self.n,)).copy()
        self.col = np.broadcast_to(np.asarray(colours, float).reshape(-1, 3), (self.n, 3)).copy()
        self.eight, self.width = eight, width
        self.arms = [(a, 1.0, 1.0) for a in (0, 90, 180, 270)]
        if eight:
            self.arms += [(a, 0.55, 0.5) for a in (45, 135, 225, 315)]
        self.per = 3 * len(self.arms)
        mesh = bpy.data.meshes.new(name)
        faces = [(3 * k + self.per * i, 3 * k + 1 + self.per * i, 3 * k + 2 + self.per * i)
                 for i in range(self.n) for k in range(len(self.arms))]
        mesh.from_pydata(self._verts(cam).tolist(), [], faces)
        mesh.color_attributes.new("glow", "FLOAT_COLOR", "POINT")
        mesh.materials.append(glow_material(name, strength))
        self.ob = link(bpy.data.objects.new(name, mesh))
        self.gain(np.ones(self.n))

    def _verts(self, cam):
        m = cam.matrix_world.to_3x3()
        right, up = np.array(m @ Vector((1, 0, 0))), np.array(m @ Vector((0, 1, 0)))
        out = np.empty((self.n, self.per, 3))
        for k, (deg, length, _) in enumerate(self.arms):
            a = math.radians(deg)
            along = math.cos(a) * right + math.sin(a) * up
            across = -math.sin(a) * right + math.cos(a) * up
            out[:, 3 * k] = self.p + self.sizes[:, None] * self.width * across
            out[:, 3 * k + 1] = self.p - self.sizes[:, None] * self.width * across
            out[:, 3 * k + 2] = self.p + self.sizes[:, None] * length * along
        return out.reshape(-1, 3)

    def face(self, cam, positions=None):
        """Turn the blades to the camera (call when the camera or the lights move)."""
        if positions is not None:
            self.p = np.asarray(positions, float).reshape(-1, 3)
        self.ob.data.vertices.foreach_set("co", self._verts(cam).ravel())
        self.ob.data.update()

    def gain(self, gain):
        c = np.zeros((self.n, self.per, 4))
        for k, (_, _, bright) in enumerate(self.arms):
            for j in (0, 1):
                c[:, 3 * k + j, :3] = self.col * (np.asarray(gain)[:, None] * bright)
                c[:, 3 * k + j, 3] = np.clip(np.asarray(gain) * bright, 0, 1)
        self.ob.data.color_attributes["glow"].data.foreach_set("color", c.ravel())
        self.ob.data.update()


def sparkle_tiers(name, box_low, box_high, palette, far=40, fine=260, seed=7, strength=5.0):
    """Sparkle in three sizes (video 03 at 2:58; video 23 at 3:15): a few large dim lights that the lens turns into
    soft discs, many fine grains, and room left for one to three sharp glints (add those with Stars).
    Returns (lights, update): call update(t) each frame for a slow twinkle."""
    rng = np.random.default_rng(seed)
    lo, hi = np.asarray(box_low, float), np.asarray(box_high, float)
    n = far + fine
    pos = lo + rng.random((n, 3)) * (hi - lo)
    sizes = np.concatenate([rng.uniform(0.012, 0.022, far), rng.uniform(0.0025, 0.005, fine)])
    cols = np.array([rgb(palette[i % len(palette)]) for i in rng.integers(0, len(palette), n)])
    base = np.concatenate([rng.uniform(0.25, 0.5, far), rng.uniform(0.5, 1.0, fine)])
    phase, rate = rng.random(n) * math.tau, rng.uniform(0.15, 0.6, n)
    lights = Lights(name, pos, sizes, strength)

    def update(t, level=1.0, drift=(0.0, 0.0, 0.0)):
        lights.colour(cols, level * base * (0.65 + 0.35 * np.sin(math.tau * rate * t + phase)))
        if any(drift):
            span = hi - lo
            lights.place(lo + (pos - lo + np.asarray(drift) * t * (0.6 + 0.8 * rate[:, None])) % span)
    update(0.0)
    return lights, update


class Comet:
    """A light that goes somewhere: one bright head, a dimmer trail that loosens behind it, dark space around it
    (video 06 at 9:01, video 04 at 0:40, video 09 at 1:07; the widening tail is video 18 at 2:33)."""

    def __init__(self, name, path, colour, head=0.02, tail=48, seconds=1.1, spread=0.035, strength=12.0, seed=3):
        self.path, self.seconds = path, seconds
        self.col = rgb(colour)
        rng = np.random.default_rng(seed)
        self.age = np.linspace(0.0, 1.0, tail) ** 1.4                       # 0 at the head, 1 at the tail's end
        self.jit = rng.normal(0, 1, (tail, 3))
        self.spread, self.head = spread, head
        self.lights = Lights(name, np.zeros((tail, 3)), head, strength)

    def frame(self, t, gain=1.0, widen=1.0):
        pos = np.array([self.path(t - a * self.seconds) for a in self.age])
        pos += self.jit * (self.spread * widen * self.age[:, None] ** 1.5)
        sizes = self.head * (1.0 - 0.72 * self.age)
        self.lights.place(pos, sizes)
        g = gain * np.where(self.age == 0, 1.0, 0.34 * (1 - self.age) ** 1.3)   # the head bright, the trail dim
        self.lights.colour(self.col, g)
        self.lights.ob.hide_render = gain <= 0.001           # at rest its lights sit on one point: take them away
        return Vector(pos[0])


def arc(name, a, b, lift, colour, width=0.004, strength=6.0, steps=40):
    """A curved link from one light to another that grows from its start (video 09 at 6:21). Returns the object
    and a function: grow(amount 0 to 1) returns where its tip is, for a glint to ride on."""
    a, b = Vector(a), Vector(b)
    pts = []
    for i in range(steps + 1):
        u = i / steps
        p = a.lerp(b, u)
        p.z += lift * 4 * u * (1 - u)
        pts.append(p)
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    sp.points.add(steps)
    for q, p in zip(sp.points, pts):
        q.co = (*p, 1)
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = width, 2, True
    cu.bevel_factor_end = 0.0
    mat, _ = light(name, colour, strength)
    cu.materials.append(mat)
    ob = link(bpy.data.objects.new(name, cu))

    def grow(amount):
        amount = min(1.0, max(0.0, amount))
        cu.bevel_factor_end = amount
        ob.hide_render = amount <= 0.001
        f = amount * steps
        i = min(steps - 1, int(f))
        return pts[i].lerp(pts[i + 1], f - i)
    return ob, grow


# ------------------------------------------------------------------------------------------------ shapes
def heart_points(n=64, size=1.0):
    pts = []
    for i in range(n):
        a = math.tau * i / n
        pts.append((size * 16 * math.sin(a) ** 3 / 17,
                    size * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 17))
    return pts


def paper_heart(name, size=0.3, fold=0.22, thick=0.004, mat=None):
    """A folded paper heart standing upright: two faces that meet at a centre ridge, so side light can show the fold
    (video 08 at 0:03: light and shadow tell you the shape)."""
    outline = heart_points(72, size)
    verts, faces = [], []
    for side in (1, -1):                                             # front and back skins, a little apart
        base = len(verts)
        verts.append((0.0, side * thick + fold * size * 0.55 * side * 0 - 0.0, 0.0))
        for x, z in outline:
            verts.append((x, side * thick - fold * abs(x), z))
        verts[base] = (0.0, side * thick, sum(z for _, z in outline) / len(outline))
        m = len(outline)
        for i in range(m):
            a, b = base + 1 + i, base + 1 + (i + 1) % m
            faces.append((base, a, b) if side == 1 else (base, b, a))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat or paper(name))
    for p in mesh.polygons:
        p.use_smooth = False
    return link(bpy.data.objects.new(name, mesh))


def paper_star(name, size=0.05, points=5, depth=0.012, mat=None):
    """A small folded paper star (for rings, hope messages and things that pass the lens)."""
    verts, faces = [(0, depth, 0), (0, -depth, 0)], []
    for i in range(points * 2):
        a = math.pi * i / points + math.pi / 2
        r = size if i % 2 == 0 else size * 0.42
        verts.append((r * math.cos(a), 0, r * math.sin(a)))
    m = points * 2
    for i in range(m):
        a, b = 2 + i, 2 + (i + 1) % m
        faces += [(0, b, a), (1, a, b)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat or paper(name))
    return link(bpy.data.objects.new(name, mesh))


def leaf(name, length=0.22, width=0.09, colour="#6E8B3D"):
    """A broad curved leaf, for a near object that crosses the lens."""
    verts, faces, rows, cols = [], [], 14, 6
    for i in range(rows + 1):
        u = i / rows
        w = width * math.sin(math.pi * u) ** 0.8
        for j in range(cols + 1):
            v = j / cols - 0.5
            verts.append((2 * v * w, (u - 0.5) * length, 0.05 * length * math.sin(math.pi * u) - 0.25 * w * (2 * v) ** 2))
    for i in range(rows):
        for j in range(cols):
            a = i * (cols + 1) + j
            faces.append((a, a + 1, a + cols + 2, a + cols + 1))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(paper(name, colour, rough=0.45))
    for p in mesh.polygons:
        p.use_smooth = True
    return link(bpy.data.objects.new(name, mesh))


def ridge(name, width=14.0, height=1.2, depth=1.6, seed=1, colour="#141228", steps=90):
    """A dark land shape with an uneven top, for a horizon or the near edge of an opening."""
    rng = random.Random(seed)
    waves = [(rng.uniform(0.3, 2.2), rng.uniform(0, math.tau), rng.uniform(0.15, 1.0)) for _ in range(6)]
    verts, faces = [], []
    for i in range(steps + 1):
        x = (i / steps - 0.5) * width
        top = height * (0.55 + 0.45 * sum(a * math.sin(f * x + p) for f, p, a in waves) / sum(a for _, _, a in waves))
        verts += [(x, 0, 0), (x, 0, top), (x, depth, top * 0.7), (x, depth, 0)]
    for i in range(steps):
        a = 4 * i
        faces += [(a, a + 4, a + 5, a + 1), (a + 1, a + 5, a + 6, a + 2), (a + 2, a + 6, a + 7, a + 3)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(paper(name, colour, rough=0.9))
    for p in mesh.polygons:
        p.use_smooth = True
    return link(bpy.data.objects.new(name, mesh))


def robed_figure(name, height=1.7, arms=0.55):
    """A plain standing figure in a long robe, arms open, with no face: a shape to turn into light with LightFigure.
    For Songs 10 and 11 only (Anthony, 2026-12-03: no people or hands in Songs 1 to 9)."""
    verts, faces = [], []

    def lathe(profile, seg=20, x0=0.0):
        base = len(verts)
        for z, r in profile:
            for k in range(seg):
                a = math.tau * k / seg
                verts.append((x0 + r * math.cos(a), r * 0.72 * math.sin(a), z))
        for i in range(len(profile) - 1):
            for k in range(seg):
                a, b = base + i * seg + k, base + i * seg + (k + 1) % seg
                faces.append((a, b, b + seg, a + seg))

    h = height
    lathe([(0.0, 0.40 * h / 1.7), (0.06, 0.41 * h / 1.7), (0.45 * h, 0.24 * h / 1.7), (0.62 * h, 0.15 * h / 1.7),
           (0.74 * h, 0.17 * h / 1.7), (0.82 * h, 0.15 * h / 1.7), (0.855 * h, 0.06 * h / 1.7)])
    lathe([(0.855 * h + 0.105 * h * (1 - math.cos(math.pi * i / 8)) / 2, 0.062 * h * math.sin(math.pi * i / 8) + 0.004)
           for i in range(9)])                                        # the head, a smooth oval
    for side in (-1, 1):                                              # sleeves, open a little below level
        base = len(verts)
        seg, n = 10, 8
        for i in range(n + 1):
            u = i / n
            cx = side * (0.15 * h / 1.7 + u * arms * h * 0.5)
            cz = 0.79 * h - u * 0.10 * h * (1.0 - arms * 0.3)
            r = (0.075 - 0.035 * u) * h / 1.7 * (1.25 if i == n else 1.0)
            for k in range(seg):
                a = math.tau * k / seg
                verts.append((cx, r * math.cos(a), cz + r * math.sin(a)))
        for i in range(n):
            for k in range(seg):
                a, b = base + i * seg + k, base + i * seg + (k + 1) % seg
                faces.append((a, b, b + seg, a + seg))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(paper(name, "#D8D2E8"))
    return link(bpy.data.objects.new(name, mesh))


def cave_mouth(name, radius=1.0, depth=1.6, seed=2, colour="#2A1F12", around=220, across=14, rough=0.3):
    """Rough dark edges that frame a lit subject and open as the camera comes through (the sand pictures of video 22
    at 1:43 and 3:42: an irregular opening that only suggests a shape). Real, uneven rock, not a flat mask."""
    rng = random.Random(seed)
    lobes = [(k, rng.uniform(0, math.tau), rng.uniform(0.4, 1.0) / k ** 0.75) for k in (2, 3, 5, 7, 11, 17, 23, 31, 41)]
    verts, faces = [], []
    for i in range(around):
        a = math.tau * i / around
        wob = sum(amp * math.sin(k * a + ph) for k, ph, amp in lobes)
        for j in range(across + 1):
            v = j / across
            crumb = 1 + 0.07 * (rng.random() - 0.5)
            r = radius * crumb * (1 + rough * wob * (0.55 + 0.45 * math.cos(math.pi * (v - 0.25)))) + 2.6 * radius * max(0.0, v - 0.25) ** 1.5 \
                + 1.2 * radius * max(0.0, 0.25 - v) ** 1.5
            y = depth * (v - 0.25) + 0.12 * radius * math.sin(3 * a + 7 * v)
            verts.append((r * math.cos(a), y, r * math.sin(a)))
    for i in range(around):
        for j in range(across):
            a, b = i * (across + 1) + j, ((i + 1) % around) * (across + 1) + j
            faces.append((a, b, b + 1, a + 1))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mat = paper(name, colour, rough=0.95)
    nodes, join = mat.node_tree.nodes, mat.node_tree.links.new
    grain = nodes.new("ShaderNodeTexNoise")                           # sand grain you can see, and a few bright flecks
    grain.inputs["Scale"].default_value = 260
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.6
    join(grain.outputs["Fac"], bump.inputs["Height"])
    join(bump.outputs[0], nodes["Principled BSDF"].inputs["Normal"])
    fleck = nodes.new("ShaderNodeTexVoronoi")
    fleck.inputs["Scale"].default_value = 90
    spark = nodes.new("ShaderNodeMapRange")
    spark.inputs["From Min"].default_value = 0.0
    spark.inputs["From Max"].default_value = 0.035
    spark.inputs["To Min"].default_value = 1.6
    spark.inputs["To Max"].default_value = 0.0
    join(fleck.outputs["Distance"], spark.inputs["Value"])
    join(spark.outputs[0], nodes["Principled BSDF"].inputs["Emission Strength"])
    nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*rgb("#FFE2B0"), 1)
    mesh.materials.append(mat)
    for p in mesh.polygons:
        p.use_smooth = True
    return link(bpy.data.objects.new(name, mesh))


def ring_of(source, count, radius, seed=5, height=0.3, size=(0.6, 1.5)):
    """Copies of one thing set round a centre with seeded size, height and spin (video 16 at 2:03: about 30 of them),
    so that an arcing camera sweeps the near ones past faster than the far ones. Returns (copies, spin): spin(t)."""
    rng = random.Random(seed)
    items = []
    for i in range(count):
        ob = link(bpy.data.objects.new(f"{source.name}.{i:02d}", source.data))
        a = math.tau * (i + rng.uniform(-0.3, 0.3)) / count
        r = radius * rng.uniform(0.75, 1.3)
        ob.location = (r * math.cos(a), r * math.sin(a), rng.uniform(-height, height))
        s = rng.uniform(*size)
        ob.scale = (s, s, s)
        items.append((ob, rng.uniform(0, math.tau), rng.uniform(0.15, 0.6) * rng.choice((-1, 1)), rng.uniform(0, math.tau)))

    def spin(t):
        for ob, phase, rate, tilt in items:
            ob.rotation_euler = (0.4 * math.sin(tilt + 0.3 * t), 0.3 * math.cos(tilt), phase + rate * t)
    spin(0.0)
    return [i[0] for i in items], spin


def glow_patch(name, colour, strength, falloff=2.4):
    """A soft patch of light that fades to nothing before its edge: a lighter place behind a subject (video 08),
    or, stretched wide and low, the band of light at a horizon (video 18 at 0:13). Returns (object, strength).
    It stands upright facing -Y, one metre each way; place, turn and scale it."""
    mat, nodes, join, out = _clear(name)
    coord = nodes.new("ShaderNodeTexCoord")
    grad = nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "SPHERICAL"
    join(coord.outputs["Object"], grad.inputs[0])
    soft = nodes.new("ShaderNodeMath")
    soft.operation = "POWER"
    soft.inputs[1].default_value = falloff
    join(grad.outputs["Fac"], soft.inputs[0])
    mul = nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = strength
    join(soft.outputs[0], mul.inputs[0])
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb(colour), 1)
    join(mul.outputs[0], em.inputs["Strength"])
    mix = nodes.new("ShaderNodeMixShader")                            # clear where it gives no light
    join(soft.outputs[0], mix.inputs[0])
    join(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    join(em.outputs[0], mix.inputs[2])
    join(mix.outputs[0], out.inputs["Surface"])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [], [(0, 1, 2, 3)])
    mesh.materials.append(mat)
    return link(bpy.data.objects.new(name, mesh)), mul.inputs[1]


def three_light(subject, cam, key=260.0, warm="#FFD9A0", cool="#8E7BD6"):
    """The lighting plan of video 08: a bright key high and behind the subject, a weak fill from below in front,
    and a lighter patch of background behind it. Returns (key, fill, patch)."""
    subject = Vector(subject)
    back = (subject - cam.matrix_world.translation)
    back.z = 0
    if back.length < 1e-6:
        back = Vector((0, 1, 0))
    back.normalize()
    side = Vector((-back.y, back.x, 0))

    def area(name, loc, colour, watts, size):
        data = bpy.data.lights.new(name, "AREA")
        data.energy, data.size, data.color = watts, size, tuple(rgb(colour))
        ob = link(bpy.data.objects.new(name, data))
        ob.location = loc
        ob.rotation_euler = (subject - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return ob
    k = area("Key, high behind", subject + back * 1.1 + side * 0.7 + Vector((0, 0, 1.3)), warm, key, 0.5)
    f = area("Fill, low in front", subject - back * 1.2 - side * 0.5 + Vector((0, 0, -0.25)), cool, key * 0.07, 1.4)
    patch, _ = glow_patch("Lighter patch behind", cool, 0.4)
    patch.location = subject + back * 2.6
    patch.scale = (1.7, 1, 1.7)
    patch.rotation_euler = (0, 0, math.atan2(back.y, back.x) - math.pi / 2)
    return k, f, patch


def outline(name, points, colour, width=0.004, strength=5.0, closed=True):
    """A line that draws itself (video 10 at 0:20: a drawing gains its detail in stages). Returns (object, draw):
    draw(amount 0 to 1)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    pts = list(points) + ([points[0]] if closed else [])
    sp.points.add(len(pts) - 1)
    for q, p in zip(sp.points, pts):
        q.co = (*p, 1)
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = width, 2, True
    mat, _ = light(name, colour, strength)
    cu.materials.append(mat)
    ob = link(bpy.data.objects.new(name, cu))

    def draw(amount):
        cu.bevel_factor_end = min(1.0, max(0.0, amount))
        ob.hide_render = amount <= 0.001
    draw(0.0)
    return ob, draw


# ------------------------------------------------------------------------------------------------ lettering
def reveal_material(name, core="#FFF4E4", accent="#3DB4FF", strength=3.0, feather=0.12, band=0.3):
    """Lettering that writes on from left to right with the expression's colour trailing just behind the writing
    and settling to the resting colour (video 15 at 1:10 to 3:18; video 07 at 4:14). Returns the material and the
    sockets to drive: trace (0 to 1 + feather writes the line), accent (1 while writing, 0 once it has settled, so
    the colour always ends) and power (its light)."""
    mat, nodes, join, out = _clear(name)
    coord = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    join(coord.outputs["Generated"], sep.inputs[0])
    trace = nodes.new("ShaderNodeMath")
    trace.operation = "SUBTRACT"
    trace.inputs[0].default_value = 0.0
    join(sep.outputs["X"], trace.inputs[1])
    edge = nodes.new("ShaderNodeMapRange")
    edge.inputs["From Max"].default_value = feather
    join(trace.outputs[0], edge.inputs["Value"])
    behind = nodes.new("ShaderNodeMapRange")                          # 1 at the writing edge, 0 a band behind it
    behind.inputs["From Max"].default_value = band
    behind.inputs["To Min"].default_value = 1.0
    behind.inputs["To Max"].default_value = 0.0
    join(trace.outputs[0], behind.inputs["Value"])
    amount = nodes.new("ShaderNodeMath")
    amount.operation = "MULTIPLY"
    amount.inputs[1].default_value = 1.0
    join(behind.outputs[0], amount.inputs[0])
    tint = nodes.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.inputs[6].default_value = (*rgb(core), 1)
    tint.inputs[7].default_value = (*rgb(accent), 1)
    join(amount.outputs[0], tint.inputs[0])
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    join(tint.outputs[2], em.inputs["Color"])
    mix = nodes.new("ShaderNodeMixShader")
    join(edge.outputs[0], mix.inputs[0])
    join(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    join(em.outputs[0], mix.inputs[2])
    join(mix.outputs[0], out.inputs["Surface"])
    return mat, dict(trace=trace.inputs[0], accent=amount.inputs[1], power=em.inputs["Strength"], full=1.0 + feather)


def text(name, body, font, size, mat, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), extrude=0.003, spacing=1.0):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(str(font), check_existing=True)
    cu.size, cu.extrude, cu.space_character = size, extrude, spacing
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.materials.append(mat)
    ob = link(bpy.data.objects.new(name, cu))
    ob.location, ob.rotation_euler = loc, rot
    return ob


class Line:
    """One line of lettering with the three entrances of video 15 and the ordered exit of video 11 at 11:24.

    write(t, t0, seconds)   writes on with the colour trailing the writing, then settles
    rise(t, t0)             comes up a short way and fades in (use on each word in turn with fx.stagger)
    drop(t, t0)             arrives with one soft overshoot
    leave(t, t0)            sinks a little and goes dark; give the big line an earlier t0 than the small one
    """

    def __init__(self, name, body, font, size, loc, core="#FFF4E4", accent="#3DB4FF", strength=3.0, rot=(math.pi / 2, 0, 0),
                 spacing=1.0):
        self.mat, self.sock = reveal_material(name, core, accent, strength)
        self.ob = text(name, body, font, size, self.mat, loc, rot, spacing=spacing)
        self.ob["fx_line"] = True                    # the film check's lettering-library test looks for this (concert bible, section 5)
        self.home = Vector(loc)
        self.size, self.strength = size, strength
        self.sock["trace"].default_value = self.sock["full"]
        self.sock["accent"].default_value = 0.0

    def write(self, t, t0, seconds=1.6, settle_after=0.5):
        self.sock["trace"].default_value = self.sock["full"] * 1.02 * ss(t0, t0 + seconds, t)
        self.sock["accent"].default_value = 1.0 - ss(t0 + seconds, t0 + seconds + settle_after, t)
        self.ob.hide_render = t < t0

    def rise(self, t, t0, seconds=0.6, lift=0.6):
        u = ss(t0, t0 + seconds, t)
        self.ob.location = self.home + Vector((0, 0, -lift * self.size * (1 - u)))
        self.sock["power"].default_value = self.strength * u
        self.ob.hide_render = u <= 0.001

    def drop(self, t, t0, seconds=0.7, lift=1.2):
        u = min(1.0, max(0.0, (t - t0) / seconds))
        self.ob.location = self.home + Vector((0, 0, lift * self.size * (1 - settle(u))))
        self.sock["power"].default_value = self.strength * ss(0, 0.35, u)
        self.ob.hide_render = t < t0

    def leave(self, t, t0, seconds=0.9):
        u = ss(t0, t0 + seconds, t)
        if u > 0:
            self.ob.location = self.home + Vector((0, 0, -0.5 * self.size * u))
            self.sock["power"].default_value = self.strength * (1 - u)
            self.ob.hide_render = u >= 0.999


# ------------------------------------------------------------------------------------------------ figures of light
def surface_points(ob, count, seed=1):
    """Evenly spread points on a mesh, with the way each one faces."""
    mesh = ob.data
    mesh.calc_loop_triangles()
    co = np.array([v.co for v in mesh.vertices], float)
    tris = np.array([t.vertices[:] for t in mesh.loop_triangles], int)
    a, b, c = co[tris[:, 0]], co[tris[:, 1]], co[tris[:, 2]]
    normal = np.cross(b - a, c - a)
    area = np.linalg.norm(normal, axis=1) / 2
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(tris), count, p=area / area.sum())
    u, v = rng.random(count), rng.random(count)
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    p = a[pick] + u[:, None] * (b[pick] - a[pick]) + v[:, None] * (c[pick] - a[pick])
    n = normal[pick] / np.maximum(1e-12, np.linalg.norm(normal[pick], axis=1))[:, None]
    m = np.array(ob.matrix_world)
    return p @ m[:3, :3].T + m[:3, 3], n @ np.linalg.inv(m[:3, :3])


def edge_points(ob, spacing):
    """Points along a mesh's open and sharp edges: the outline of a flat or folded shape, whatever the view."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    m = ob.matrix_world
    out = []
    for e in bm.edges:
        if e.is_boundary or (len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.9):
            a, b = m @ e.verts[0].co, m @ e.verts[1].co
            n = max(1, int((b - a).length / spacing))
            out += [tuple(a.lerp(b, (k + 0.5) / n)) for k in range(n)]
    bm.free()
    return np.array(out, float).reshape(-1, 3)


class LightFigure:
    """Any shape, drawn in light, in the three ways the church's own videos do it:

    "constellation"  a warm bright outline, a few anchor stars and fine threads inside (video 24 at 5:10)
    "pixels"         cool blue-white points on an even grid, brightest along the outline (video 19 from 2:50)
    "glitter"        rose and gold glitter with many small star glints, forming from the ground up (video 20 at 5:10)

    The shape is a real mesh, so the figure turns correctly as the camera moves; the outline is found again every
    frame from where the camera is. frame(t, cam, form) with form from 0 (nothing) to 1 (complete).
    """

    STYLES = dict(constellation=("#FFE2B0", "#9DB8FF", 5200), pixels=("#DDEBFF", "#7FB4FF", 3200),
                  glitter=("#FFD9F2", "#FFC98A", 2200))

    def __init__(self, name, shape, style, cam, count=0, seed=4, size=0.006, strength=7.0):
        self.style = style
        edge, inner, default = self.STYLES[style]
        self.edge, self.inner = rgb(edge), rgb(inner)
        self.p, self.nrm = surface_points(shape, count or default, seed)
        rng = np.random.default_rng(seed)
        self.fixed = np.zeros(len(self.p))
        if style != "pixels":                                          # the shape's own edges are always outline
            ep = edge_points(shape, size * (1.6 if style == "constellation" else 3.0))
            if len(ep):
                self.p = np.vstack([self.p, ep])
                self.nrm = np.vstack([self.nrm, np.tile([0.0, 0.0, 1.0], (len(ep), 1))])
                self.fixed = np.concatenate([self.fixed, np.ones(len(ep))])
        if style == "pixels":                                           # snap to an even grid, like lit pixels
            cell = size * 3.2
            self.p = np.round(self.p / cell) * cell
            keep = np.unique(self.p, axis=0, return_index=True)[1]
            self.p, self.nrm, self.fixed = self.p[keep], self.nrm[keep], self.fixed[keep]
        self.n = len(self.p)
        self.rand = rng.random(self.n)
        self.phase = rng.random(self.n) * math.tau
        lo, hi = self.p[:, 2].min(), self.p[:, 2].max()
        self.height = (self.p[:, 2] - lo) / max(1e-6, hi - lo)
        sizes = size * (1.0 if style == "pixels" else rng.uniform(0.6, 1.3, self.n))
        self.lights = Lights(name, self.p, sizes, strength)
        shape.hide_render = True
        self.threads = self.anchors = None
        if style == "constellation":
            pick = self._spread(30, rng)
            self.anchor_i = pick
            self.anchors = Stars(name + " anchors", self.p[pick], size * 8, self.edge, cam, strength=strength * 1.6)
            self.threads = self._threads(name, self.p[self._spread(70, rng)], size * 0.09, strength * 0.22)
        elif style == "glitter":
            pick = rng.choice(self.n, min(self.n, 260), replace=False)
            self.anchor_i = pick
            cols = np.where(rng.random((len(pick), 1)) < 0.5, self.edge, self.inner)
            self.anchors = Stars(name + " glints", self.p[pick], size * rng.uniform(3, 8, len(pick)), cols, cam,
                                 strength=strength * 1.3)

    def _spread(self, k, rng):
        """k points far apart from one another (so anchors and threads cover the whole shape)."""
        chosen = [int(rng.integers(self.n))]
        d = np.linalg.norm(self.p - self.p[chosen[0]], axis=1)
        for _ in range(k - 1):
            chosen.append(int(d.argmax()))
            d = np.minimum(d, np.linalg.norm(self.p - self.p[chosen[-1]], axis=1))
        return np.array(chosen)

    def _threads(self, name, nodes_p, width, strength):
        cu = bpy.data.curves.new(name + " threads", "CURVE")
        cu.dimensions = "3D"
        done = set()
        for i, p in enumerate(nodes_p):
            d = np.linalg.norm(nodes_p - p, axis=1)
            for j in np.argsort(d)[1:4]:
                key = (min(i, int(j)), max(i, int(j)))
                if key in done:
                    continue
                done.add(key)
                sp = cu.splines.new("POLY")
                sp.points.add(1)
                sp.points[0].co, sp.points[1].co = (*p, 1), (*nodes_p[j], 1)
        cu.bevel_depth, cu.bevel_resolution = width, 1
        mat, self.thread_power = light(name + " threads", "#BFD2FF", strength)
        self.thread_full = strength
        cu.materials.append(mat)
        return link(bpy.data.objects.new(name + " threads", cu))

    def frame(self, t, cam, form=1.0):
        eye = np.array(cam.matrix_world.translation)
        view = eye - self.p
        view /= np.linalg.norm(view, axis=1)[:, None]
        rim = 1.0 - np.abs(np.sum(self.nrm * view, axis=1))               # 1 on the outline, 0 facing the camera
        on_edge = np.maximum(np.clip((rim - 0.55) / 0.3, 0, 1), self.fixed)
        twinkle = 0.75 + 0.25 * np.sin(1.7 * t + self.phase)
        if self.style == "constellation":
            gain = on_edge * 1.0 + (self.rand < 0.05) * 0.2
            formed = np.clip((form * 1.25 - self.rand * 0.25 - (1 - on_edge) * 0.25) * 4, 0, 1)
        elif self.style == "pixels":
            gain = on_edge * 1.0 + 0.16
            formed = np.clip((form * 1.3 - self.rand * 0.3) * 4, 0, 1)
        else:                                                             # glitter gathers from the ground up
            gain = 0.35 + 0.65 * on_edge
            formed = np.clip((form * 1.35 - self.height - self.rand * 0.3) * 3.5, 0, 1) \
                * np.clip(0.25 + self.height * 2.2, 0, 1)                 # thinner at the foot, as if rising from cloud
        gain = gain * formed * twinkle
        cols = self.edge[None, :] * on_edge[:, None] + self.inner[None, :] * (1 - on_edge[:, None])
        self.lights.colour(cols, gain)
        if self.anchors is not None:
            self.anchors.face(cam)
            a = formed[self.anchor_i] * (0.55 + 0.45 * np.sin(2.3 * t + self.phase[self.anchor_i]))
            self.anchors.gain(a if self.style == "glitter" else a * (0.4 + 0.6 * on_edge[self.anchor_i]) + 0.25 * a)
        if self.threads is not None:
            self.thread_power.default_value = self.thread_full * ss(0.55, 1.0, form)
            self.threads.hide_render = form < 0.55
