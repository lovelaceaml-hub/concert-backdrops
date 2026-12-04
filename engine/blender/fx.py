"""Learned effects: what Anthony's "Effects" playlist and the church's own videos teach, as reusable Blender parts.

Anthony, 2026-12-03, on the tutorial videos and the church's light figures: "I want them to be used and learned."
Each part below names the video and the moment it comes from. Everything is real 3D (meshes, curves, lights and
materials in the scene), is placed from the song clock so every render machine agrees, and needs only Blender.

    import fx
    comet = fx.Comet(path, "#FFD27A")      # then, every frame:  comet.frame(t)

Proofs of every part: tools/fx_demo (a short clip of each). Where each belongs in the songs: engine/blender/FX.md.
fx.LightFigure turns any mesh into a figure of light. In Songs 1 to 9 use it for hearts and the emblem (no people
or hands there: concert bible, section 2); fx.robed_figure is for Songs 10 and 11.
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


def swell(t, t0, attack=0.15, release=1.8):
    """A hit that lands on the beat: rises to 1 exactly at t0, then eases away (0 before and long after).
    For the burst of light on a chorus downbeat (concert bible, section 3)."""
    if t <= t0:
        return ss(t0 - attack, t0, t)
    u = min(1.0, (t - t0) / release)
    return (1 - u) ** 2 * (1 + 2 * u) if u < 1 else 0.0


class Arc:
    """The song's emotional arc as one curve (concert bible, section 3; video 23, where the picture changes with
    the song's sections). Give it each section's start time and energy from 0 (the lowest low) to 1 (the biggest
    climax). energy(t) rises into a louder section so that it arrives on its downbeat (the build), and eases
    down after a climax (the release). Drive light, camera range, sparkle and word size from it."""

    def __init__(self, sections, build=2.0, release=3.0):
        self.sections = sorted((float(a), float(e)) for a, e in sections)
        self.build, self.release = build, release

    def energy(self, t):
        e = self.sections[0][1]
        for (_, was), (start, now) in zip(self.sections, self.sections[1:]):
            e += (now - was) * (ss(start - self.build, start, t) if now > was else ss(start, start + self.release, t))
        return e

    def mix(self, t, low, high):
        """A value between its low-moment and climax settings."""
        return low + (high - low) * self.energy(t)

    def climaxes(self, level=0.8):
        """The downbeats where a climax begins: put the bursts here."""
        return [a for (_, was), (a, e) in zip(self.sections, self.sections[1:]) if e >= level > was]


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


def glow_material(name, strength=6.0, soft=0.0):
    """Light whose colour and brightness come from each point (the "glow" colour on the mesh). Dark points vanish.
    soft above 0 makes each ball fade to nothing toward its edge, like a light far out of focus."""
    mat, nodes, join, out = _clear(name)
    attr = nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "glow"
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    mix = nodes.new("ShaderNodeMixShader")
    join(attr.outputs["Color"], em.inputs["Color"])
    if soft > 0:
        edge = nodes.new("ShaderNodeLayerWeight")                     # 0 facing the camera, 1 at the ball's edge
        edge.inputs["Blend"].default_value = 0.5
        middle = nodes.new("ShaderNodeMath")
        middle.operation = "SUBTRACT"
        middle.inputs[0].default_value = 1.0
        join(edge.outputs["Facing"], middle.inputs[1])
        fade = nodes.new("ShaderNodeMath")
        fade.operation = "POWER"
        fade.inputs[1].default_value = soft
        join(middle.outputs[0], fade.inputs[0])
        alpha = nodes.new("ShaderNodeMath")
        alpha.operation = "MULTIPLY"
        join(attr.outputs["Alpha"], alpha.inputs[0])
        join(fade.outputs[0], alpha.inputs[1])
        join(alpha.outputs[0], mix.inputs[0])
    else:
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

    def __init__(self, name, positions, sizes, strength=6.0, round=False, soft=0.0):
        """round=True gives each light a true ball (for a few lights seen large); the default is a light 20-sided
        body, which is right for sparkle and trails where each light is a few pixels. soft above 0 fades each
        ball toward its edge (see Flakes)."""
        self.p = np.asarray(positions, float).reshape(-1, 3).copy()
        self.n = len(self.p)
        self.s = np.broadcast_to(np.asarray(sizes, float).reshape(-1), (self.n,)).copy()
        self.body, body_faces = (_BALL, _BALL_F) if round else (_OCT, _OCT_F)
        self.nv = len(self.body)
        mesh = bpy.data.meshes.new(name)
        faces = [(a + self.nv * i, b + self.nv * i, c + self.nv * i) for i in range(self.n) for a, b, c in body_faces]
        mesh.from_pydata(self._verts().tolist(), [], faces)
        mesh.color_attributes.new("glow", "FLOAT_COLOR", "POINT")
        mesh.materials.append(glow_material(name, strength, soft))
        if soft > 0:
            mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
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


# ================================================================================================ the second set
# Anthony, 2026-12-04: "Continue to keep learning new effects. Make sure they're made with the highest quality and
# effort and thoughtfulness." These are the parts a climax needs (concert bible, section 3: a burst, rays, a wave
# of glow, glitter bursts, hearts of light, nine-colour confetti) and the lessons of the church's own videos that
# were still only notes (the lit Earth, light that breaks through, flecks that gather into words).


def _cone(rng, count, direction, spread):
    """Unit directions: all round (direction None) or inside a cone of half-angle spread degrees."""
    if direction is None:
        d = rng.normal(size=(count, 3))
        return d / np.linalg.norm(d, axis=1)[:, None]
    axis = np.asarray(direction, float)
    axis = axis / np.linalg.norm(axis)
    side = np.cross(axis, (0.0, 0.0, 1.0) if abs(axis[2]) < 0.9 else (1.0, 0.0, 0.0))
    side /= np.linalg.norm(side)
    up = np.cross(side, axis)
    c = 1 - rng.random(count) * (1 - math.cos(math.radians(spread)))
    s, phi = np.sqrt(1 - c * c), rng.random(count) * math.tau
    return (s * np.cos(phi))[:, None] * side + (s * np.sin(phi))[:, None] * up + c[:, None] * axis


# ------------------------------------------------------------------------------------------------ a burst of glitter
class Burst:
    """A burst of glitter on a downbeat (video 20 at 5:18 to 5:22, the bright rush that comes after both subjects
    have been seen; video 23 at 3:03 for the moment, but warm instead of white). Each grain leaves fast and is
    slowed by the air, so the burst opens quickly and then hangs and drifts; the fast grains draw short streaks,
    a few larger ones stay soft, and a handful wear star glints. Give direction and spread for a sweep that
    crosses the foreground instead of a round burst (with soft=1.2 its near grains become soft discs, and a
    lag of about 1.5 x size / speed keeps their streaks unbroken).

        burst = fx.Burst("chorus", ["#FFD27A", "#FFE9C4", "#FF9FB8"], cam)
        burst.frame(t, t0, origin, cam)          # every frame; nothing shows before t0
    """

    def __init__(self, name, palette, cam, count=420, speed=1.5, drag=2.2, life=3.0, direction=None, spread=180.0,
                 size=0.006, strength=9.0, glints=10, streak=3, lag=0.02, sink=0.05, soft=0.0, seed=8):
        rng = np.random.default_rng(seed)
        self.n, self.drag, self.sink, self.streak, self.lag = count, drag, sink, streak, lag
        self.dir = _cone(rng, count, direction, spread)
        self.v = speed * (0.2 + 0.8 * rng.random(count) ** 0.7)
        self.life = life * rng.uniform(0.5, 1.0, count)
        big = rng.random(count) < 0.12
        self.size = size * np.where(big, rng.uniform(1.8, 2.8, count), rng.uniform(0.55, 1.1, count))
        self.base = np.where(big, 0.3, 1.0) * rng.uniform(0.55, 1.0, count)
        self.col = np.array([rgb(palette[i]) for i in rng.integers(0, len(palette), count)])
        self.phase, self.rate = rng.random(count) * math.tau, rng.uniform(5.0, 13.0, count)
        self.wob = rng.normal(size=(count, 3)) * 0.35
        copies = 1 + streak
        self.lights = Lights(name, np.zeros((count * copies, 3)), size, strength, soft=soft)
        self.pick = rng.choice(count, min(glints, count), replace=False)
        self.star_size = size * rng.uniform(6, 11, len(self.pick))
        self.stars = Stars(name + " glints", np.zeros((len(self.pick), 3)), self.star_size, self.col[self.pick], cam,
                           strength=strength * 1.3) if glints else None
        self.lights.ob.hide_render = True
        if self.stars:
            self.stars.ob.hide_render = True

    def _where(self, tau):
        tau = np.full(self.n, max(tau, 0.0))
        reach = (1 - np.exp(-self.drag * tau)) / self.drag               # how far the first push carries a grain
        after = tau - reach                                              # the time it has spent just drifting
        p = self.dir * (self.v * reach)[:, None] + self.wob * (0.05 * after)[:, None]
        p[:, 2] -= self.sink * after
        return p

    def frame(self, t, t0, origin, cam, gain=1.0):
        tau = t - t0
        on = 0.0 <= tau <= self.life.max() and gain > 0.001
        self.lights.ob.hide_render = not on
        if self.stars:
            self.stars.ob.hide_render = not on
        if not on:
            return
        origin = np.asarray(origin, float)
        fade = np.clip(1 - tau / self.life, 0, 1) ** 1.15 * ss(0.0, 0.05, tau)
        twinkle = 0.62 + 0.38 * np.sin(self.rate * tau + self.phase)
        g = gain * self.base * fade * twinkle * (1 + 1.2 * math.exp(-5 * tau))
        pos, sizes, gains = [], [], []
        for k in range(1 + self.streak):                                 # each grain and where it just was: a streak
            pos.append(origin + self._where(tau - self.lag * k))         # while it is fast, a dot once it has slowed
            sizes.append(self.size * (1 - 0.18 * k))
            gains.append(g * 0.5 ** k)
        self.lights.place(np.vstack(pos), np.concatenate(sizes))
        self.lights.colour(np.vstack([self.col] * (1 + self.streak)), np.concatenate(gains))
        if self.stars:
            self.stars.face(cam, pos[0][self.pick])
            flash = np.clip(np.sin(self.rate[self.pick] * 0.35 * tau + self.phase[self.pick]), 0, 1) ** 3
            self.stars.gain(gain * fade[self.pick] * flash)


# ------------------------------------------------------------------------------------------------ a wave of glow
def add_wave(mat, origin, colour, width=0.5, front=0.05, strength=1.3, tail=2.5):
    """A wave of glow that travels out over a surface from one place (concert bible, section 3: the climax's
    "wave of glow"; the reverse of video 14 at 4:57). Its leading edge is crisp and its light trails away behind (tail: higher is a thinner crest).
    Works on any material, and the same material on many things: the wave crosses them all by where they stand.
    Returns the sockets to drive: radius (metres the front has reached), gain, and origin (to move its centre).
    Pair it with add_sweep so the place stays warmer after the wave has passed (video 23)."""
    nodes, join = mat.node_tree.nodes, mat.node_tree.links.new
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    geo = nodes.new("ShaderNodeNewGeometry")
    dist = nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = tuple(origin)
    join(geo.outputs["Position"], dist.inputs[0])
    lead = nodes.new("ShaderNodeMath")                               # metres behind the front (negative ahead of it)
    lead.operation = "SUBTRACT"
    lead.inputs[0].default_value = -10.0
    join(dist.outputs["Value"], lead.inputs[1])
    rise = nodes.new("ShaderNodeMapRange")
    rise.interpolation_type = "SMOOTHSTEP"
    rise.inputs["From Min"].default_value, rise.inputs["From Max"].default_value = 0.0, front
    join(lead.outputs[0], rise.inputs["Value"])
    fall = nodes.new("ShaderNodeMapRange")
    fall.interpolation_type = "SMOOTHSTEP"
    fall.inputs["From Min"].default_value, fall.inputs["From Max"].default_value = front, front + width
    fall.inputs["To Min"].default_value, fall.inputs["To Max"].default_value = 1.0, 0.0
    join(lead.outputs[0], fall.inputs["Value"])
    thin = nodes.new("ShaderNodeMath")                               # most of the light sits just behind the front
    thin.operation = "POWER"
    thin.inputs[1].default_value = tail
    join(fall.outputs[0], thin.inputs[0])
    band = nodes.new("ShaderNodeMath")
    band.operation = "MULTIPLY"
    join(rise.outputs[0], band.inputs[0])
    join(thin.outputs[0], band.inputs[1])
    gain = nodes.new("ShaderNodeMath")
    gain.operation = "MULTIPLY"
    gain.inputs[1].default_value = 0.0
    join(band.outputs[0], gain.inputs[0])
    power = nodes.new("ShaderNodeMath")
    power.operation = "MULTIPLY"
    power.inputs[1].default_value = strength
    join(gain.outputs[0], power.inputs[0])
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb(colour), 1)
    join(power.outputs[0], em.inputs["Strength"])
    add = nodes.new("ShaderNodeAddShader")
    join(out.inputs["Surface"].links[0].from_socket, add.inputs[0])
    join(em.outputs[0], add.inputs[1])
    join(add.outputs[0], out.inputs["Surface"])
    return dict(radius=lead.inputs[0], gain=gain.inputs[1], origin=dist.inputs[1])


# ------------------------------------------------------------------------------------------------ confetti
def _piece(kind):
    """One paper piece about one unit across, lying flat with a small fold so light can show its shape."""
    if kind == "star":
        pts = [(0.0, 0.0, 0.1)]
        for i in range(10):
            a, r = math.pi * i / 5 + math.pi / 2, (0.5 if i % 2 == 0 else 0.21)
            pts.append((r * math.cos(a), r * math.sin(a), 0.0))
        tris = [(0, 1 + i, 1 + (i + 1) % 10) for i in range(10)]
    elif kind == "heart":
        ring = heart_points(22, 0.5)
        pts = [(0.0, 0.02, 0.0)] + [(x, y, -0.22 * abs(x)) for x, y in ring]
        tris = [(0, 1 + (i + 1) % 22, 1 + i) for i in range(22)]
    else:                                                               # a slip of paper with a gentle curl
        pts, tris = [], []
        for i in range(5):
            x = -0.5 + i / 4
            pts += [(x, -0.19, 0.5 * x * x), (x, 0.19, 0.5 * x * x)]
        for i in range(4):
            a = 2 * i
            tris += [(a, a + 2, a + 3), (a, a + 3, a + 1)]
    return np.array(pts, float), tris


def confetti_material(name, glow=0.22, rough=0.45, through=0.3):
    """Paper that takes its colour from each piece, lets some light through from behind, and keeps a little glow of
    its own so the colours hold in a dark scene."""
    mat, nodes, join, out = _clear(name)
    tint = nodes.new("ShaderNodeAttribute")
    tint.attribute_name = "tint"
    face = nodes.new("ShaderNodeBsdfPrincipled")
    face.inputs["Roughness"].default_value = rough
    face.inputs["Emission Strength"].default_value = glow
    join(tint.outputs["Color"], face.inputs["Base Color"])
    join(tint.outputs["Color"], face.inputs["Emission Color"])
    back = nodes.new("ShaderNodeBsdfTranslucent")
    join(tint.outputs["Color"], back.inputs["Color"])
    mix = nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = through
    join(face.outputs[0], mix.inputs[1])
    join(back.outputs[0], mix.inputs[2])
    join(mix.outputs[0], out.inputs["Surface"])
    return mat


class Confetti:
    """Paper confetti in the nine colours: stars, hearts and slips of real folded paper that the scene's own lights
    fall on (the campaign's confetti stars; concert bible, sections 3 and 6). Each piece moves the way falling
    paper does: some rock from side to side as they sink, some turn over and over and glide, each on its own
    heading, so nothing is jagged and nothing goes all one way.

        confetti = fx.Confetti("joy", NINE)
        confetti.release(t, t0, origin, floor=0.0)     # thrown up on a downbeat; falls and comes to rest
        confetti.fall(t, box_low, box_high, level)     # or: a quiet, endless fall whose amount follows the arc
    """

    def __init__(self, name, palette, count=260, size=0.03, shapes=("star", "heart", "slip"), glow=0.22, seed=12):
        rng = np.random.default_rng(seed)
        self.n = count
        self.kind = rng.integers(0, len(shapes), count)
        self.shapes = [_piece(k) for k in shapes]
        verts, faces, self.span = [], [], []
        for i in range(count):
            pts, tris = self.shapes[self.kind[i]]
            base = len(verts)
            self.span.append((base, base + len(pts)))
            verts += [(0.0, 0.0, 0.0)] * len(pts)
            faces += [(a + base, b + base, c + base) for a, b, c in tris]
        self.nv = len(verts)
        self.groups = []                                                # per shape: its pieces and their vertex rows
        for k, (pts, _) in enumerate(self.shapes):
            idx = np.nonzero(self.kind == k)[0]
            rows = np.array([np.arange(*self.span[i]) for i in idx], int).reshape(len(idx), len(pts))
            self.groups.append((idx, rows, pts))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
        cols = np.array([rgb(palette[i % len(palette)]) for i in rng.permutation(count)])
        tint = np.ones((self.nv, 4))
        for i, (a, b) in enumerate(self.span):
            tint[a:b, :3] = cols[i]
        mesh.color_attributes["tint"].data.foreach_set("color", tint.ravel())
        mesh.materials.append(confetti_material(name, glow))
        for p in mesh.polygons:
            p.use_smooth = False
        self.ob = link(bpy.data.objects.new(name, mesh))
        self.size = size * rng.uniform(0.7, 1.25, count)
        self.rank = rng.random(count)                                    # which pieces a low level leaves out
        self.tumbler = rng.random(count) < 0.4                           # the rest rock from side to side
        self.yaw = rng.random(count) * math.tau                          # each piece's own heading
        self.rate = np.where(self.tumbler, rng.uniform(5.0, 11.0, count), rng.uniform(2.2, 4.2, count))
        self.phase = rng.random(count) * math.tau
        self.rock = rng.uniform(0.6, 1.15, count)                        # how far a rocking piece tips (radians)
        self.sway = rng.uniform(0.035, 0.09, count)                      # how far it slides each way (metres)
        self.glide = rng.uniform(0.03, 0.11, count)                      # a turning piece's sideways travel (m/s)
        self.sink = rng.uniform(0.75, 1.3, count)                        # its own falling speed, as a share
        self.aim = rng.random((count, 3))
        self.rest = rng.uniform(0.0008, 0.004, count)                    # lies this far above the floor
        self.start = rng.random(count)
        self.turns = rng.integers(1, 3, count)                           # whole turns a rocking piece makes as it is thrown
        self._landing = None
        self.ob.hide_render = True

    def _write(self, pos, tilt, scale):
        cy, sy, c, s = np.cos(self.yaw), np.sin(self.yaw), np.cos(tilt), np.sin(tilt)
        rot = np.empty((self.n, 3, 3))                                   # turn to its heading, then tip about its axis
        rot[:, 0, 0], rot[:, 0, 1], rot[:, 0, 2] = cy, -sy * c, sy * s
        rot[:, 1, 0], rot[:, 1, 1], rot[:, 1, 2] = sy, cy * c, -cy * s
        rot[:, 2, 0], rot[:, 2, 1], rot[:, 2, 2] = 0.0, s, c
        out = np.empty((self.nv, 3))
        for idx, rows, pts in self.groups:
            world = np.einsum("nij,mj->nmi", rot[idx], pts) * (self.size[idx] * scale[idx])[:, None, None]
            out[rows.ravel()] = (pos[idx][:, None, :] + world).reshape(-1, 3)
        self.ob.data.vertices.foreach_set("co", out.ravel())
        self.ob.data.update()

    def _heading(self):
        return np.stack([-np.sin(self.yaw), np.cos(self.yaw), np.zeros(self.n)], axis=1)

    def _flight(self, tau, origin, v0, drag, fall, wind):
        """Where each piece is and how it is tipped, tau seconds after it left."""
        tau = np.maximum(tau, 0.0)
        reach = (1 - np.exp(-drag * tau)) / drag
        loose = 1 - np.exp(-drag * tau)                                  # 0 while it is thrown, 1 once it only falls
        after = tau - reach
        vt = fall * self.sink
        pos = origin + v0 * reach[:, None]
        pos[:, 2] -= vt * after
        pos += np.asarray(wind, float) * after[:, None]
        swing = self.rate * tau + self.phase
        head = self._heading()
        rocking = ~self.tumbler
        slide = np.where(rocking, self.sway * loose * np.sin(swing), self.glide * after)
        pos += head * slide[:, None]
        pos[:, 2] += np.where(rocking, 0.25 * self.sway * loose * np.cos(2 * swing), 0.0)
        tilt = np.where(rocking, self.rock * (0.25 + 0.75 * loose) * np.cos(swing) + math.tau * self.turns * loose, swing)
        return pos, tilt

    def release(self, t, t0, origin, direction=(0.0, 0.0, 1.0), spread=32.0, speed=3.2, drag=2.6, fall=0.42,
                over=0.5, wind=(0.0, 0.0, 0.0), floor=None, gain=1.0):
        """Thrown from origin at t0 (over the next `over` seconds), slowed by the air, then falling as paper falls.
        With floor, each piece comes to rest there and lies flat."""
        key = (t0, tuple(origin), tuple(direction), spread, speed, drag, fall, over, tuple(wind), floor)
        if self._landing is None or self._landing[0] != key:
            rng = np.random.default_rng(1 + int(abs(t0) * 1000) % 100000)
            v0 = _cone(rng, self.n, direction, spread) * (speed * (0.45 + 0.55 * self.aim[:, 0]))[:, None]
            born = t0 + over * self.start ** 1.5
            land = None
            if floor is not None:                                        # when each piece reaches the floor
                lo, hi = np.zeros(self.n), np.full(self.n, 120.0)
                for _ in range(40):
                    mid = (lo + hi) / 2
                    high = self._flight(mid, np.asarray(origin, float), v0, drag, fall, wind)[0][:, 2] > floor + self.rest
                    lo, hi = np.where(high, mid, lo), np.where(high, hi, mid)
                land = hi
            self._landing = (key, v0, born, land)
        _, v0, born, land = self._landing
        tau = t - born
        self.ob.hide_render = t < t0 or gain <= 0.001
        if self.ob.hide_render:
            return
        fly = tau if land is None else np.minimum(tau, land)
        pos, tilt = self._flight(fly, np.asarray(origin, float), v0, drag, fall, wind)
        if land is not None:
            down = np.clip((tau - land) / 0.4, 0, 1)
            down = down * down * (3 - 2 * down)
            flat = np.round(tilt / math.pi) * math.pi
            tilt = tilt + (flat - tilt) * down
            lift = 0.5 * self.size * np.abs(np.sin(tilt)) * (tau > land)   # an edge never dips under the floor
            pos[:, 2] = np.where(tau > land, floor + self.rest + lift, pos[:, 2])
        self._write(pos, tilt, gain * np.clip(tau / 0.12, 0, 1))

    def fall(self, t, box_low, box_high, level=1.0, fall=0.22, wind=(0.0, 0.0, 0.0)):
        """A quiet endless fall inside a box. level from 0 to 1 is how many of the pieces are there, so the arc can
        thin it for a low moment and fill it for a climax."""
        lo, hi = np.asarray(box_low, float), np.asarray(box_high, float)
        span = hi - lo
        self.ob.hide_render = level <= 0.001
        if self.ob.hide_render:
            return
        vt = fall * self.sink
        period = span[2] / vt
        tau = (t + self.start * period) % period
        swing = self.rate * 0.6 * tau + self.phase
        rocking = ~self.tumbler
        pos = lo + self.aim * span
        pos[:, 2] = hi[2] - vt * tau
        slide = np.where(rocking, self.sway * 1.6 * np.sin(swing), self.glide * tau)
        pos += self._heading() * slide[:, None] + np.asarray(wind, float) * tau[:, None]
        pos[:, :2] = lo[:2] + (pos[:, :2] - lo[:2]) % span[:2]
        tilt = np.where(rocking, self.rock * np.cos(swing), swing)
        edge = np.clip(tau / (0.12 * period), 0, 1) * np.clip((period - tau) / (0.12 * period), 0, 1)
        there = np.clip((level * 1.08 - self.rank) / 0.08, 0, 1)
        self._write(pos, tilt, edge * (2 - edge) * there)


# ------------------------------------------------------------------------------------------------ light that breaks through
def _shaft_mesh(name, mat):
    """One shaft of lit air: a cone that opens from its source along +Y, one unit long and one unit wide at its end."""
    seg, rows, verts, faces = 20, 6, [], []
    for j in range(rows + 1):
        y = 0.03 + 0.97 * j / rows
        for i in range(seg):
            a = math.tau * i / seg
            verts.append((y * math.cos(a), y, y * math.sin(a)))
    for j in range(rows):
        for i in range(seg):
            a, b = j * seg + i, j * seg + (i + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    faces.append(tuple(range(seg - 1, -1, -1)))
    faces.append(tuple(rows * seg + i for i in range(seg)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    return mesh


def ray_material(name, colour, strength=1.0, reach=1.6):
    """Lit air: it gives light all through its depth, so a shaft is soft at its edges and brightest through its
    middle from wherever it is seen. Strongest near its source, gone by its far end; each shaft's own brightness
    comes from the object (its colour's alpha)."""
    mat, nodes, join, out = _clear(name)
    coord = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    join(coord.outputs["Object"], sep.inputs[0])
    far = nodes.new("ShaderNodeMapRange")                             # 1 near the source, 0 at the far end
    far.inputs["To Min"].default_value, far.inputs["To Max"].default_value = 1.0, 0.0
    join(sep.outputs["Y"], far.inputs["Value"])
    ease = nodes.new("ShaderNodeMath")
    ease.operation = "POWER"
    ease.inputs[1].default_value = reach
    join(far.outputs[0], ease.inputs[0])
    begin = nodes.new("ShaderNodeMapRange")                           # no hard start at the source
    begin.interpolation_type = "SMOOTHSTEP"
    begin.inputs["From Min"].default_value, begin.inputs["From Max"].default_value = 0.03, 0.16
    join(sep.outputs["Y"], begin.inputs["Value"])
    flat = nodes.new("ShaderNodeCombineXYZ")                          # how far from the shaft's middle line, 0 to 1
    join(sep.outputs["X"], flat.inputs["X"])
    join(sep.outputs["Z"], flat.inputs["Z"])
    off = nodes.new("ShaderNodeVectorMath")
    off.operation = "LENGTH"
    join(flat.outputs[0], off.inputs[0])
    share = nodes.new("ShaderNodeMath")
    share.operation = "DIVIDE"
    join(off.outputs["Value"], share.inputs[0])
    join(sep.outputs["Y"], share.inputs[1])
    core = nodes.new("ShaderNodeMapRange")
    core.interpolation_type = "SMOOTHERSTEP"
    core.inputs["To Min"].default_value, core.inputs["To Max"].default_value = 1.0, 0.0
    join(share.outputs[0], core.inputs["Value"])
    shape = nodes.new("ShaderNodeMath")
    shape.operation = "MULTIPLY"
    join(ease.outputs[0], shape.inputs[0])
    join(begin.outputs[0], shape.inputs[1])
    shaped = nodes.new("ShaderNodeMath")
    shaped.operation = "MULTIPLY"
    join(shape.outputs[0], shaped.inputs[0])
    join(core.outputs[0], shaped.inputs[1])
    info = nodes.new("ShaderNodeObjectInfo")
    own = nodes.new("ShaderNodeMath")
    own.operation = "MULTIPLY"
    join(shaped.outputs[0], own.inputs[0])
    join(info.outputs["Alpha"], own.inputs[1])
    power = nodes.new("ShaderNodeMath")
    power.operation = "MULTIPLY"
    power.inputs[1].default_value = strength
    join(own.outputs[0], power.inputs[0])
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb(colour), 1)
    join(power.outputs[0], em.inputs["Strength"])
    join(em.outputs[0], out.inputs["Volume"])
    return mat, power.inputs[1]


class Rays:
    """Light that breaks through: soft shafts fanning out from a source behind a subject, or slanting down through
    gaps (video 19 at 1:02 to 1:50, broad shafts standing over the Earth's rim; video 23 from 0:17, shafts cut into
    bands by what stands in front of the sun). Each shaft is a volume of lit air, so it keeps its softness as the
    camera moves round it, and the shafts turn slowly past one another. Give blockers (objects) and a shaft that
    meets one stops there, which is what cuts the light into bands.

        rays = fx.Rays("dawn", source, toward, blockers=[heart])     # toward: usually the camera's side
        rays.frame(t, gain)

    inner and outer are the angles (degrees) between the shafts and the line from the source toward `toward`:
    32 to 82 is a fan that opens across the picture round a subject (smaller angles bring shafts past the lens,
    where they fill the frame); 0 to 10 is a bundle of nearly parallel beams."""

    def __init__(self, name, source, toward, length=4.0, count=22, inner=32.0, outer=82.0, width=(0.6, 3.4),
                 colour="#FFE2B0", strength=1.0, blockers=(), seed=6):
        rng = np.random.default_rng(seed)
        self.n, self.length = count, length
        self.source, self.toward = np.asarray(source, float), np.asarray(toward, float)
        self.off = np.radians(inner + (outer - inner) * np.sqrt(rng.random(count)))
        self.around = math.tau * (np.arange(count) + rng.uniform(-0.35, 0.35, count)) / count
        self.turn = rng.uniform(0.012, 0.045, count) * rng.choice((-1, 1), count)      # radians a second, slow
        self.wide = np.radians(rng.uniform(*width, count))
        self.base = rng.uniform(0.35, 1.0, count) / np.degrees(self.wide) ** 0.8        # thin shafts stay visible
        self.breath, self.phase = rng.uniform(0.15, 0.4, count), rng.random(count) * math.tau
        self.mat, self.power = ray_material(name, colour, strength * 0.9)
        self.shafts, mesh = [], _shaft_mesh(name, self.mat)
        for i in range(count):
            ob = link(bpy.data.objects.new(f"{name}.{i:02d}", mesh))
            ob.visible_shadow = False
            self.shafts.append(ob)
        self.blockers = []
        if blockers:
            from mathutils.bvhtree import BVHTree
            deps = bpy.context.evaluated_depsgraph_get()
            self.blockers = [(b, BVHTree.FromObject(b, deps)) for b in blockers]

    def _clear_to(self, origin, direction):
        """How far a line of light gets before it meets a blocker."""
        reach = self.length
        for ob, tree in self.blockers:
            inv = ob.matrix_world.inverted()
            o, d = inv @ Vector(origin), (inv.to_3x3() @ Vector(direction))
            scale = d.length
            hit = tree.ray_cast(o, d.normalized(), reach * scale)
            if hit[0] is not None:
                reach = min(reach, hit[3] / scale)
        return reach

    def frame(self, t, gain=1.0, source=None, toward=None):
        if source is not None:
            self.source = np.asarray(source, float)
        if toward is not None:
            self.toward = np.asarray(toward, float)
        axis = self.toward - self.source
        axis /= np.linalg.norm(axis)
        side = np.cross(axis, (0.0, 0.0, 1.0) if abs(axis[2]) < 0.9 else (1.0, 0.0, 0.0))
        side /= np.linalg.norm(side)
        up = np.cross(side, axis)
        for i, ob in enumerate(self.shafts):
            a = self.around[i] + self.turn[i] * t
            d = math.cos(self.off[i]) * axis + math.sin(self.off[i]) * (math.cos(a) * side + math.sin(a) * up)
            g = gain * self.base[i] * (1 - self.breath[i] * (0.5 + 0.5 * math.sin(0.5 * t + self.phase[i])))
            reach = self.length
            if self.blockers:
                r = math.tan(self.wide[i]) * 0.6
                e1 = np.cross(d, axis if self.off[i] > 0.02 else side)
                e1 /= max(1e-9, np.linalg.norm(e1))
                e2 = np.cross(d, e1)
                lines = [d] + [d + r * (math.cos(k) * e1 + math.sin(k) * e2) for k in (0.0, 1.57, 3.14, 4.71)]
                gets = [self._clear_to(self.source, q / np.linalg.norm(q)) for q in lines]
                reach = max(gets)
                g *= sum(x > self.length * 0.999 for x in gets) / len(gets) * 0.75 + 0.25 * (reach / self.length)
            ob.hide_render = g <= 0.002 or reach < 0.05 * self.length
            ob.location = self.source
            ob.rotation_euler = Vector(d).to_track_quat("Y", "Z").to_euler()
            wide = reach * math.tan(self.wide[i])
            ob.scale = (wide, reach, wide)
            ob.color = (1.0, 1.0, 1.0, g)


# ------------------------------------------------------------------------------------------------ flecks that gather
def shape_points(ob, count, edge=0.4, seed=2):
    """Points on a mesh for flecks to gather on: a share of them along its outline, so the shape reads, and the
    rest spread over its face. Returns (points, on_edge)."""
    n_edge = int(count * edge)
    rim = edge_points(ob, max(1e-4, math.sqrt(sum(p.area for p in ob.data.polygons)) / 400))
    rng = np.random.default_rng(seed)
    if len(rim) and n_edge:
        rim = rim[np.sort(rng.choice(len(rim), n_edge, replace=len(rim) < n_edge))]
    else:
        rim, n_edge = np.zeros((0, 3)), 0
    fill, _ = surface_points(ob, count - n_edge, seed)
    return np.vstack([rim, fill]), np.concatenate([np.ones(n_edge, bool), np.zeros(count - n_edge, bool)])


def text_points(body, font, size, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), count=2600, edge=0.45, spacing=1.0, seed=2):
    """Points on the faces of real lettering (video 26 at 5:21 to 5:27: gold flecks that gather into two lines of
    words). Returns (points, on_edge) for Gather."""
    cu = bpy.data.curves.new("letters for flecks", "FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(str(font), check_existing=True)
    cu.size, cu.space_character = size, spacing
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    ob = link(bpy.data.objects.new("letters for flecks", cu))
    ob.location, ob.rotation_euler = loc, rot
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    holder = link(bpy.data.objects.new("letters for flecks, mesh", mesh))
    holder.matrix_world = ob.matrix_world.copy()
    bpy.context.view_layer.update()
    out = shape_points(holder, count, edge, seed)
    for o in (holder, ob):
        bpy.data.objects.remove(o)
    bpy.data.meshes.remove(mesh)
    bpy.data.curves.remove(cu)
    return out


def _weave(points):
    """An order that keeps neighbours together (so flecks fly to a place near where they were, and do not cross)."""
    p = np.asarray(points, float)
    span = np.ptp(p, axis=0)
    a, b = np.argsort(span)[-1], np.argsort(span)[-2]
    code = np.zeros(len(p), np.int64)
    qa = ((p[:, a] - p[:, a].min()) / max(1e-9, span[a]) * 1023).astype(np.int64)
    qb = ((p[:, b] - p[:, b].min()) / max(1e-9, span[b]) * 1023).astype(np.int64)
    for bit in range(10):
        code |= ((qa >> bit) & 1) << (2 * bit + 1) | ((qb >> bit) & 1) << (2 * bit)
    return np.argsort(code, kind="stable")


class Gather:
    """Flecks of light that drift, gather into a word or a shape, and can let go and gather into the next one
    (video 26 at 5:21 to 5:27; video 24 at 5:10; the concert title dissolving into the song title, concert bible
    section 7). The flecks travel: each one flies on its own curved way to a place on the real shape, the
    outline first, and once they have arrived their twinkle stills so the word can be read. Put the solid
    lettering (fx.Line) under them for the read: a cloud of points is not a readable stroke by itself.

        word = fx.text_points("Thank you", font, 0.3, loc)
        heart = fx.shape_points(heart_object, 2600)
        flecks = fx.Gather("flecks", [word, heart], ("#FFE9C4", "#FFC46B"), cam, scatter=(low, high))
        flecks.frame(t, stage, cam)      # stage 0 adrift, 1 the word, 2 the heart; 1.5 is halfway between them
    """

    def __init__(self, name, shapes, colours, cam, scatter, size=0.0036, strength=8.0, glints=5, seed=9):
        rng = np.random.default_rng(seed)
        self.n = n = max(len(s[0]) for s in shapes)
        lo, hi = np.asarray(scatter[0], float), np.asarray(scatter[1], float)
        free = lo + rng.random((n, 3)) * (hi - lo)
        self.places, self.rim = [free[_weave(free)]], [np.zeros(n, bool)]
        for pts, on_edge in shapes:
            order = _weave(pts)
            take = order[(np.arange(n) * len(pts) // n)]
            self.places.append(np.asarray(pts, float)[take])
            self.rim.append(np.asarray(on_edge, bool)[take])
        self.edge, self.inner = rgb(colours[0]), rgb(colours[1])
        self.rand, self.phase = rng.random(n), rng.random(n) * math.tau
        self.rate = rng.uniform(1.2, 3.4, n)
        self.swirl = rng.normal(size=(n, 3)) * 0.5
        self.roam = rng.random((n, 3)) * math.tau
        self.size = size * rng.uniform(0.6, 1.25, n)
        self.lights = Lights(name, self.places[0], self.size, strength)
        self.pick = rng.choice(n, min(glints, n), replace=False) if glints else np.zeros(0, int)
        self.stars = Stars(name + " glints", self.places[0][self.pick], size * rng.uniform(7, 11, len(self.pick)),
                           self.edge, cam, strength=strength * 1.4) if glints else None

    def frame(self, t, stage, cam, gain=1.0, adrift=0.4):
        """adrift is how bright the flecks are while they are not part of a shape (0 hides them)."""
        stage = min(max(stage, 0.0), len(self.places) - 1.0)
        k = min(int(stage), len(self.places) - 2)
        f = stage - k
        a, b = self.places[k], self.places[k + 1]
        across = (np.arange(self.n) / self.n) * 0.35 + self.rand * 0.15 + np.where(self.rim[k + 1], 0.0, 0.12)
        u = np.clip((f * 1.62 - across) / 1.0, 0, 1)                       # the outline arrives first
        e = u * u * (3 - 2 * u)
        hop = np.linalg.norm(b - a, axis=1)[:, None]
        pos = a + (b - a) * e[:, None] + self.swirl * hop * (np.sin(math.pi * u) ** 2)[:, None] * 0.45
        formed = e if k == 0 else 1 - np.sin(math.pi * u) ** 2          # between two shapes it is loose in mid-flight
        loose = 1 - formed
        pos += 0.035 * loose[:, None] * np.sin(0.31 * t * (0.7 + 0.6 * self.rand[:, None]) + self.roam)
        rim = np.where(u > 0.5, self.rim[k + 1], self.rim[k])
        twinkle = 1 - (0.18 + 0.5 * loose) * (0.5 + 0.5 * np.sin(self.rate * t + self.phase))
        g = gain * twinkle * (adrift + (1 - adrift) * formed) * np.where(rim, 1.0, 0.55 + 0.45 * loose)
        cols = np.where(rim[:, None], self.edge, self.inner)
        self.lights.place(pos, self.size * (0.7 + 0.3 * formed))
        self.lights.colour(cols, g)
        if self.stars:
            self.stars.face(cam, pos[self.pick])
            turn = np.clip(np.sin(0.9 * t + self.phase[self.pick]), 0, 1) ** 6    # one or two at a time
            self.stars.gain(gain * formed[self.pick] * turn)
        return pos


# ------------------------------------------------------------------------------------------------ soft flakes near the lens
class Flakes:
    """A few large, very soft lights that cross close to the camera (video 24 at 1:50 and 2:08, one large soft
    snowflake near the lens; video 23 at 1:44, the big soft discs): depth at once. They live in the world, not on
    the lens, so the camera's own move slides them past; wherever the camera goes there are some near it. Each
    keeps its own slow heading. Name the places of words in `clear` and a flake dims as it comes in front of one.

        flakes = fx.Flakes("near", ["#FFE9C4", "#FFD9F2"])
        flakes.frame(t, cam, level, clear=[word_place])
    """

    def __init__(self, name, palette, count=22, size=(0.012, 0.03), reach=1.5, strength=2.2, seed=13):
        rng = np.random.default_rng(seed)
        self.n, self.reach = count, reach
        self.base = rng.random((count, 3))
        self.vel = _cone(rng, count, None, 0) * rng.uniform(0.006, 0.02, count)[:, None]
        self.sway = rng.random((count, 3)) * math.tau
        self.col = np.array([rgb(palette[i % len(palette)]) for i in range(count)])
        self.size = rng.uniform(*size, count)
        self.bright = rng.uniform(0.5, 1.0, count)
        self.lights = Lights(name, np.zeros((count, 3)), self.size, strength, round=True, soft=1.6)

    def frame(self, t, cam, level=1.0, drift=(0.012, 0.0, -0.01), clear=(), near=0.22, radius=0.16):
        m = cam.matrix_world
        eye = np.array(m.translation)
        fwd = -np.array(m.to_3x3() @ Vector((0, 0, 1)))
        right, up = np.array(m.to_3x3() @ Vector((1, 0, 0))), np.array(m.to_3x3() @ Vector((0, 1, 0)))
        span = 2 * self.reach
        centre = eye + fwd * self.reach * 0.75
        roam = self.base * span + (np.asarray(drift, float) + self.vel) * t + 0.02 * np.sin(0.4 * t + self.sway)
        pos = centre + (roam - centre) % span - span / 2                  # the same flakes, wrapped round the camera
        rel = pos - eye
        depth = rel @ fwd
        wall = np.min(np.minimum(pos - (centre - span / 2), (centre + span / 2) - pos), axis=1) / (0.12 * span)
        g = level * self.bright * np.clip(wall, 0, 1) * np.clip((depth - near * 0.6) / (near * 0.4), 0, 1) \
            * np.clip((1.5 * self.reach - depth) / (0.4 * self.reach), 0, 1)
        if len(clear):
            frame_ = cam.data.view_frame(scene=bpy.context.scene)
            half_w, focal = abs(frame_[0].x), -frame_[0].z
            safe = np.maximum(depth, 1e-3)
            sx, sy = (rel @ right) / safe * focal / half_w, (rel @ up) / safe * focal / half_w
            for place in clear:
                w = np.asarray(place, float) - eye
                wd = max(1e-3, float(w @ fwd))
                wx, wy = float(w @ right) / wd * focal / half_w, float(w @ up) / wd * focal / half_w
                apart = np.hypot(sx - wx, sy - wy)
                g *= np.clip((apart - radius) / (radius * 0.8), 0.0, 1.0)
        self.lights.place(pos, self.size)
        self.lights.colour(self.col, g)


# ------------------------------------------------------------------------------------------------ curling filaments
def curl_path(start, heading, length=1.2, curl=2.4, coil=5.0, lift=0.06, normal=(0.0, -1.0, 0.0), steps=220, seed=4):
    """A graceful curling line, like a pen flourish: its bend tightens and loosens smoothly and it ends in a coil
    (video 20 at 0:05 to 0:33, fine gold filaments curling; video 19 at 3:07, one curling glitter trail).
    It lies near the plane that `normal` faces. Returns its points, evenly spaced: draw them with Filament or
    Dotted, or send a Comet along them."""
    rng = np.random.default_rng(seed)
    h = np.asarray(heading, float)
    h = h / np.linalg.norm(h)
    nrm = np.asarray(normal, float)
    nrm = nrm / np.linalg.norm(nrm)
    side = np.cross(nrm, h)
    a1, a2, p1, p2 = rng.uniform(2.0, 3.4), rng.uniform(4.5, 7.0), rng.random() * math.tau, rng.random() * math.tau
    sign = rng.choice((-1.0, 1.0))
    pts, pos, angle, ds = [], np.asarray(start, float).copy(), 0.0, length / steps
    for i in range(steps + 1):
        u = i / steps
        pts.append(pos + nrm * lift * math.sin(math.pi * u) * math.sin(3.0 * u + p1))
        bend = curl * (math.sin(a1 * u + p1) + 0.5 * math.sin(a2 * u + p2)) + sign * coil * u ** 3 * 3.0
        angle += bend * ds / max(1e-9, length) * 2.2
        pos = pos + (math.cos(angle) * h + math.sin(angle) * side) * ds
    return np.array(pts)


def _along(points):
    """A function giving the place a share of the way (0 to 1) along a line of points."""
    pts = np.asarray(points, float)
    far = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])

    def at(u):
        d = min(max(u, 0.0), 1.0) * far[-1]
        i = min(len(pts) - 2, int(np.searchsorted(far, d, side="right")) - 1)
        w = (d - far[i]) / max(1e-12, far[i + 1] - far[i])
        return Vector(pts[i] + (pts[i + 1] - pts[i]) * w)
    return at


class Filament:
    """A fine line of light that draws itself along a path and lets go from its tail: thin at both ends, fuller
    through its curves, like a stroke of a pen. frame(head, tail) shows the part between tail and head (0 to 1
    along the path) and returns where its tip is, for a glint (fx.Stars) or a comet to ride."""

    def __init__(self, name, points, colour, width=0.0016, strength=6.0):
        pts = np.asarray(points, float)
        self.at = _along(pts)
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions = "3D"
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, (q, p) in enumerate(zip(sp.points, pts)):
            q.co = (*p, 1)
            q.radius = 0.25 + 0.75 * math.sin(math.pi * i / (len(pts) - 1)) ** 0.7
        cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = width, 3, True
        mat, self.power = light(name, colour, strength)
        self.strength = strength
        cu.materials.append(mat)
        self.cu, self.ob = cu, link(bpy.data.objects.new(name, cu))
        self.frame(0.0)

    def frame(self, head, tail=0.0, gain=1.0):
        head, tail = min(max(head, 0.0), 1.0), min(max(tail, 0.0), 1.0)
        self.cu.bevel_factor_start, self.cu.bevel_factor_end = min(tail, head), head
        self.power.default_value = self.strength * gain
        self.ob.hide_render = head - tail <= 0.001 or gain <= 0.001
        return self.at(head)


class Dotted:
    """A line of small lights with a bright tip (video 19 at 0:20 to 0:54, fans of dashed cream-gold lines bending
    toward a star; at 1:02, thin dotted pillars with bright tips). Same use as Filament."""

    def __init__(self, name, points, colour, count=40, size=0.004, strength=7.0):
        self.at = _along(points)
        self.u = (np.arange(count) + 0.5) / count
        self.p = np.array([self.at(u) for u in self.u])
        self.col, self.size = rgb(colour), size
        self.lights = Lights(name, self.p, size, strength)
        self.frame(0.0)

    def frame(self, head, tail=0.0, gain=1.0):
        shown = np.clip((head - self.u) * len(self.u), 0, 1) * np.clip((self.u - tail) * len(self.u), 0, 1)
        lead = np.clip(1 - (head - self.u) * 6, 0, 1) * shown                  # the last few before the tip are brighter
        self.lights.colour(self.col, gain * shown * (0.45 + 0.55 * lead))
        self.lights.ob.hide_render = head - tail <= 0.001 or gain <= 0.001
        return self.at(head)
