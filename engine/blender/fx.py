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
from pathlib import Path

import bmesh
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


def paper(name, colour="#F7EBD6", glow=0.0, rough=0.6, through=0.0, fibre=0.0):
    """Paper. through above 0 lets that share of the light behind it show through, so a sheet held against a
    light glows in its own colour (video 24 at 2:32, the backlit branch). fibre above 0 gives it the fine
    uneven grain of real paper, which only shows where light crosses it at a low angle."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, join = mat.node_tree.nodes, mat.node_tree.links.new
    b = nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb(colour), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*rgb(colour), 1)
    b.inputs["Emission Strength"].default_value = glow
    if fibre > 0:
        coord = nodes.new("ShaderNodeTexCoord")
        long = nodes.new("ShaderNodeMapping")                         # fibres are longer one way than the other
        long.inputs["Scale"].default_value = (1.0, 1.0, 0.22)
        join(coord.outputs["Object"], long.inputs["Vector"])
        grain = nodes.new("ShaderNodeTexNoise")
        grain.inputs["Scale"].default_value = 420
        grain.inputs["Detail"].default_value = 5
        join(long.outputs[0], grain.inputs["Vector"])
        mottle = nodes.new("ShaderNodeTexNoise")
        mottle.inputs["Scale"].default_value = 35
        join(coord.outputs["Object"], mottle.inputs["Vector"])
        both = nodes.new("ShaderNodeMath")
        both.operation = "MULTIPLY_ADD"
        both.inputs[1].default_value = 0.35
        join(mottle.outputs["Fac"], both.inputs[0])
        join(grain.outputs["Fac"], both.inputs[2])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = fibre
        bump.inputs["Distance"].default_value = 0.002
        join(both.outputs[0], bump.inputs["Height"])
        join(bump.outputs[0], b.inputs["Normal"])
    if through > 0:
        out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
        back = nodes.new("ShaderNodeBsdfTranslucent")
        back.inputs["Color"].default_value = (*rgb(colour), 1)
        mix = nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = through
        join(b.outputs[0], mix.inputs[1])
        join(back.outputs[0], mix.inputs[2])
        join(mix.outputs[0], out.inputs["Surface"])
    return mat


def gold(name, colour="#E9B566", rough=0.3, glow=0.0, leaf=0.4):
    """Gold leaf: metal that shows the scene's lights as soft moving highlights, with the faint unevenness of a
    hand-laid leaf (leaf: how much). For the rim of a paper heart, foil confetti, a rule under a title. In a dark
    scene give it something bright to mirror (a lamp, a burst), or a little glow of its own."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, join = mat.node_tree.nodes, mat.node_tree.links.new
    b = nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb(colour), 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*rgb(colour), 1)
    b.inputs["Emission Strength"].default_value = glow
    coord = nodes.new("ShaderNodeTexCoord")
    worn = nodes.new("ShaderNodeTexNoise")
    worn.inputs["Scale"].default_value = 60
    worn.inputs["Detail"].default_value = 4
    join(coord.outputs["Object"], worn.inputs["Vector"])
    vary = nodes.new("ShaderNodeMapRange")
    vary.inputs["To Min"].default_value, vary.inputs["To Max"].default_value = rough * (1 - 0.5 * leaf), rough * (1 + leaf)
    join(worn.outputs["Fac"], vary.inputs["Value"])
    join(vary.outputs[0], b.inputs["Roughness"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25 * leaf
    bump.inputs["Distance"].default_value = 0.002
    join(worn.outputs["Fac"], bump.inputs["Height"])
    join(bump.outputs[0], b.inputs["Normal"])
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
_GRAIN = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)   # 8 sides: for dust
_GRAIN_F = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]


class Lights:
    """Many small lights in one object, each with its own place, size, colour and brightness."""

    def __init__(self, name, positions, sizes, strength=6.0, round=False, soft=0.0, grain=False):
        """round=True gives each light a true ball (for a few lights seen large); the default is a light 20-sided
        body, which is right for sparkle and trails where each light is a few pixels. grain=True is the lightest
        body, for dust in the tens of thousands where each grain is smaller than a pixel. soft above 0 fades
        each ball toward its edge (see Flakes)."""
        self.p = np.asarray(positions, float).reshape(-1, 3).copy()
        self.n = len(self.p)
        self.s = np.broadcast_to(np.asarray(sizes, float).reshape(-1), (self.n,)).copy()
        self.body, body_faces = (_BALL, _BALL_F) if round else (_GRAIN, _GRAIN_F) if grain else (_OCT, _OCT_F)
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

    def _verts(self, stretch=None):
        out = self.p[:, None, :] + self.s[:, None, None] * self.body[None, :, :]
        if stretch is not None:                                       # draw each body out along its own vector
            e = np.asarray(stretch, float).reshape(-1, 3)
            far = np.linalg.norm(e, axis=1)
            unit = e / np.maximum(far, 1e-12)[:, None]
            out = out + (unit @ self.body.T)[:, :, None] * e[:, None, :]
        return out.reshape(-1, 3)

    def place(self, positions=None, sizes=None, stretch=None):
        """stretch gives each light a vector: its body is drawn out that far each way along it, which turns a
        fast light into one unbroken streak with soft ends."""
        if positions is not None:
            self.p = np.asarray(positions, float).reshape(-1, 3)
        if sizes is not None:
            self.s = np.broadcast_to(np.asarray(sizes, float).reshape(-1), (self.n,)).copy()
        self.ob.data.vertices.foreach_set("co", self._verts(stretch).ravel())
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

    def __init__(self, name, path, colour, head=0.02, tail=48, seconds=1.1, spread=0.035, strength=12.0, seed=3,
                 soft=0.0):
        """soft above 0 makes every grain a soft disc (a wide, quiet wake instead of a sharp trail)."""
        self.path, self.seconds = path, seconds
        self.col = rgb(colour)
        rng = np.random.default_rng(seed)
        self.age = np.linspace(0.0, 1.0, tail) ** 1.4                       # 0 at the head, 1 at the tail's end
        self.jit = rng.normal(0, 1, (tail, 3))
        self.spread, self.head = spread, head
        self.lights = Lights(name, np.zeros((tail, 3)), head, strength, soft=soft)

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
    slowed by the air, so the burst opens quickly and then hangs and drifts. While a grain is fast it is drawn
    out into one unbroken streak, as a camera would see it; as it slows it becomes a point again. A few larger
    grains stay soft, and a handful wear star glints.

    Give direction and spread for a sweep that crosses the foreground instead of a round burst: with `over` the
    grains leave over that many seconds (a stream, not a slug), with `swirl` each one weaves on its own gentle
    curve, and with soft=1.2 the ones near the lens become soft discs.

        burst = fx.Burst("chorus", ["#FFD27A", "#FFE9C4", "#FF9FB8"], cam)
        burst.frame(t, t0, origin, cam)          # every frame; nothing shows before t0
    """

    def __init__(self, name, palette, cam, count=420, speed=1.5, drag=2.2, life=3.0, direction=None, spread=180.0,
                 size=0.006, strength=9.0, glints=10, shutter=0.035, sink=0.05, soft=0.0, over=0.0, swirl=0.0,
                 wide=0.0, seed=8, dust=0, spokes=0, grain=False):
        rng = np.random.default_rng(seed)
        self.n, self.drag, self.sink, self.shutter = count, drag, sink, shutter
        self.dir = _cone(rng, count, direction, spread)
        if spokes:                                                       # half the grains leave along a few dozen lines,
            lines = _cone(rng, spokes, direction, spread)                # so the burst has rays in it, as a firework has
            on_line = rng.random(count) < 0.5
            pulled = lines[rng.integers(0, spokes, count)] + rng.normal(0, 0.022, (count, 3))
            self.dir = np.where(on_line[:, None], pulled / np.linalg.norm(pulled, axis=1)[:, None], self.dir)
        self.v = speed * (0.2 + 0.8 * rng.random(count) ** 0.7)
        # dust: many times as many grains a third the size, a little slower, that fill the burst in and outlast it
        self.fine = Burst(name + " dust", palette, cam, count=dust, speed=speed * 0.85, drag=drag * 1.15, life=life * 1.25,
                          direction=direction, spread=spread, size=size * 0.3, strength=strength * 1.15, glints=0,
                          shutter=shutter, sink=sink * 0.6, over=over, swirl=swirl, wide=wide, seed=seed + 101,
                          spokes=spokes, grain=True) if dust else None
        self.life = life * rng.uniform(0.5, 1.0, count)
        self.born = over * rng.random(count) ** 1.3                      # most leave early, the last trail after
        self.from_ = _cone(rng, count, None, 0) * (wide * rng.random(count) ** 0.5)[:, None]
        big = rng.random(count) < 0.12
        self.big = big
        self.size = size * np.where(big, rng.uniform(1.8, 2.8, count), 0.3 + 0.8 * rng.random(count) ** 1.8)
        self.base = np.where(big, 0.3, 1.0) * rng.uniform(0.55, 1.0, count)
        self.col = np.array([rgb(palette[i]) for i in rng.integers(0, len(palette), count)])
        self.phase, self.rate = rng.random(count) * math.tau, rng.uniform(5.0, 13.0, count)
        self.wob = rng.normal(size=(count, 3)) * 0.35
        side = np.cross(self.dir, rng.normal(size=(count, 3)))           # each grain's own way to weave
        self.side = side / np.maximum(1e-9, np.linalg.norm(side, axis=1))[:, None]
        self.weave = swirl * rng.uniform(0.3, 1.0, count)
        self.bend = rng.uniform(1.2, 3.2, count)
        self.lights = Lights(name, np.zeros((count, 3)), size, strength, round=soft > 0, soft=soft, grain=grain)
        self.pick = rng.choice(count, min(glints, count), replace=False)
        self.star_size = size * rng.uniform(6, 11, len(self.pick))
        self.stars = Stars(name + " glints", np.zeros((len(self.pick), 3)), self.star_size, self.col[self.pick], cam,
                           strength=strength * 1.3) if glints else None
        self.lights.ob.hide_render = True
        if self.stars:
            self.stars.ob.hide_render = True

    def _where(self, tau):
        tau = np.maximum(tau, 0.0)
        reach = (1 - np.exp(-self.drag * tau)) / self.drag               # how far the first push carries a grain
        after = tau - reach                                              # the time it has spent just drifting
        far = self.v * reach
        p = self.dir * far[:, None] + self.wob * (0.05 * after)[:, None]
        p += self.side * (self.weave * np.sin(self.bend * far + self.phase) * np.clip(far / 0.4, 0, 1))[:, None]
        p[:, 2] -= self.sink * after
        return p + self.from_

    def frame(self, t, t0, origin, cam, gain=1.0):
        if self.fine:
            self.fine.frame(t, t0, origin, cam, gain)
        tau = t - t0 - self.born
        on = 0.0 <= t - t0 <= self.life.max() + self.born.max() and gain > 0.001
        self.lights.ob.hide_render = not on
        if self.stars:
            self.stars.ob.hide_render = not on
        if not on:
            return
        origin = np.asarray(origin, float)
        fade = np.clip(1 - tau / self.life, 0, 1) ** 1.15 * np.clip(tau / 0.05, 0, 1)
        twinkle = 0.62 + 0.38 * np.sin(self.rate * tau + self.phase)
        g = gain * self.base * fade * twinkle * (1 + 1.2 * np.exp(-5 * np.maximum(tau, 0)))
        now, was = self._where(tau), self._where(tau - self.shutter)     # where it is and where it just was
        drawn = (now - was) / 2 * np.where(self.big, 0.2, 1.0)[:, None]   # the large soft ones stay round
        long = np.linalg.norm(drawn, axis=1)
        thin = (1 + long / self.size) ** -0.45                           # a streak is finer than the grain at rest
        self.lights.place(origin + (now + was) / 2, self.size * thin, stretch=drawn)
        self.lights.colour(self.col, g / (1 + 0.12 * long / self.size))   # and spreads its light along itself
        if self.stars:
            self.stars.face(cam, origin + now[self.pick])
            flash = np.clip(np.sin(self.rate[self.pick] * 0.35 * tau[self.pick] + self.phase[self.pick]), 0, 1) ** 3
            self.stars.gain(gain * fade[self.pick] * flash)


# ------------------------------------------------------------------------------------------------ a wave of glow
def add_wave(mat, origin, colour, width=0.9, front=0.25, crest=0.1, strength=1.0, glitter=0.6, grain=70.0):
    """A wave of glow that travels out over a surface from one place (concert bible, section 3: the climax's
    "wave of glow"; the reverse of video 14 at 4:57). It is a soft swell of light, not a drawn ring: a gentle
    rise ahead of the front (front, metres), a fine bright crest (crest), and light that trails away behind it
    (width). glitter is the share of its light carried by fine grains that flash as it passes (grain: how many
    to the metre), so the wave sparkles instead of looking painted.
    Works on any material, and the same material on many things: the wave crosses them all by where they stand.
    Returns the sockets to drive: radius (metres the front has reached), gain, and origin (to move its centre).
    Pair it with add_sweep so the place stays warmer after the wave has passed (video 23)."""
    nodes, join = mat.node_tree.nodes, mat.node_tree.links.new
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")

    def calc(op, a=None, b=None, c=None):
        n = nodes.new("ShaderNodeMath")
        n.operation = op
        for socket, v in zip(n.inputs, (a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                socket.default_value = v
            else:
                join(v, socket)
        return n

    geo = nodes.new("ShaderNodeNewGeometry")
    dist = nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = tuple(origin)
    join(geo.outputs["Position"], dist.inputs[0])
    lead = calc("SUBTRACT", -10.0, dist.outputs["Value"])            # metres behind the front (negative ahead of it)
    rise = nodes.new("ShaderNodeMapRange")                           # the light comes up gently ahead of the front
    rise.interpolation_type = "SMOOTHERSTEP"
    rise.inputs["From Min"].default_value, rise.inputs["From Max"].default_value = -front, 0.0
    join(lead.outputs[0], rise.inputs["Value"])
    behind = calc("MAXIMUM", lead.outputs[0], 0.0)
    trail = calc("EXPONENT", calc("MULTIPLY", behind.outputs[0], -1.0 / width).outputs[0])
    body = calc("MULTIPLY", rise.outputs[0], trail.outputs[0])
    off = calc("DIVIDE", lead.outputs[0], crest)
    peak = calc("EXPONENT", calc("MULTIPLY", calc("MULTIPLY", off.outputs[0], off.outputs[0]).outputs[0], -1.0).outputs[0])
    swell = calc("MULTIPLY_ADD", peak.outputs[0], 0.8, calc("MULTIPLY", body.outputs[0], 0.45).outputs[0])
    cells = nodes.new("ShaderNodeTexVoronoi")                        # fine grains that catch the light
    cells.inputs["Scale"].default_value = grain
    join(geo.outputs["Position"], cells.inputs["Vector"])
    fleck = nodes.new("ShaderNodeMapRange")
    fleck.inputs["From Min"].default_value, fleck.inputs["From Max"].default_value = 0.0, 0.3
    fleck.inputs["To Min"].default_value, fleck.inputs["To Max"].default_value = 3.2, 0.0
    join(cells.outputs["Distance"], fleck.inputs["Value"])
    lively = calc("MULTIPLY_ADD", fleck.outputs[0], glitter, 1.0 - glitter)
    gain = calc("MULTIPLY", calc("MULTIPLY", swell.outputs[0], lively.outputs[0]).outputs[0], 0.0)
    power = calc("MULTIPLY", gain.outputs[0], strength)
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
    its own so the colours hold in a dark scene. Pieces marked as foil (the tint's alpha below 1) are metal leaf
    instead: they mirror the lights and flash as they turn."""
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
    leaf = nodes.new("ShaderNodeBsdfPrincipled")
    leaf.inputs["Metallic"].default_value = 1.0
    leaf.inputs["Roughness"].default_value = 0.2
    leaf.inputs["Emission Strength"].default_value = glow * 0.35
    join(tint.outputs["Color"], leaf.inputs["Base Color"])
    join(tint.outputs["Color"], leaf.inputs["Emission Color"])
    which = nodes.new("ShaderNodeMixShader")
    join(tint.outputs["Alpha"], which.inputs[0])
    join(leaf.outputs[0], which.inputs[1])
    join(mix.outputs[0], which.inputs[2])
    join(which.outputs[0], out.inputs["Surface"])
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

    def __init__(self, name, palette, count=260, size=0.03, shapes=("star", "heart", "slip"), glow=0.22, seed=12,
                 foil=0.0, foil_colours=("#F2C46A", "#F5E2B8", "#F2A58C")):
        """foil is the share of the pieces that are metal leaf (gold, champagne, rose gold) instead of paper."""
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
        metal = np.random.default_rng(seed + 7).random(count) < foil
        leaves = np.array([rgb(c) for c in foil_colours])
        cols[metal] = leaves[np.random.default_rng(seed + 8).integers(0, len(leaves), int(metal.sum()))]
        tint = np.ones((self.nv, 4))
        for i, (a, b) in enumerate(self.span):
            tint[a:b, :3] = cols[i]
            tint[a:b, 3] = 0.0 if metal[i] else 1.0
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
def _face_out(mesh):
    """Turn every face of a closed mesh to face outward."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()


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
    _face_out(mesh)                                                   # lit air needs to know its inside from its outside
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

    def __init__(self, name, source, toward, length=4.0, count=22, inner=32.0, outer=82.0, width=(1.0, 9.0),
                 colour="#FFE2B0", strength=1.0, blockers=(), size=0.0, seed=6):
        """size is the radius of the light the shafts come from: above 0 they no longer all meet at one point,
        which is what makes a fan look like a drawing of a star instead of light from a sun."""
        rng = np.random.default_rng(seed)
        self.from_ = _cone(rng, count, None, 0) * (size * rng.random(count) ** 0.5)[:, None]
        self.n, self.length = count, length
        self.source, self.toward = np.asarray(source, float), np.asarray(toward, float)
        self.off = np.radians(inner + (outer - inner) * np.sqrt(rng.random(count)))
        self.around = math.tau * (np.arange(count) + rng.uniform(-0.35, 0.35, count)) / count
        self.turn = rng.uniform(0.012, 0.045, count) * rng.choice((-1, 1), count)      # radians a second, slow
        broad = rng.random(count) < 0.4                                  # some broad and faint, the rest fine
        share = np.where(broad, rng.uniform(0.5, 1.0, count), rng.uniform(0.0, 0.3, count))
        self.wide = np.radians(width[0] + (width[1] - width[0]) * share)
        self.base = rng.uniform(0.4, 1.0, count) / np.degrees(self.wide) ** 0.9         # broad ones faint, thin ones clear
        self.far = rng.uniform(0.6, 1.0, count)                          # no two end at the same distance
        self.breath, self.phase = rng.uniform(0.15, 0.4, count), rng.random(count) * math.tau
        self.mat, self.power = ray_material(name, colour, strength * 6.0)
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
            reach = full = self.length * self.far[i]
            if self.blockers:
                r = math.tan(self.wide[i]) * 0.6
                e1 = np.cross(d, axis if self.off[i] > 0.02 else side)
                e1 /= max(1e-9, np.linalg.norm(e1))
                e2 = np.cross(d, e1)
                lines = [d] + [d + r * (math.cos(k) * e1 + math.sin(k) * e2) for k in (0.0, 1.57, 3.14, 4.71)]
                gets = [min(full, self._clear_to(self.source + self.from_[i], q / np.linalg.norm(q))) for q in lines]
                reach = max(gets)
                g *= sum(x > full * 0.999 for x in gets) / len(gets) * 0.75 + 0.25 * (reach / full)
            ob.hide_render = bool(g <= 0.002 or reach < 0.05 * self.length)
            ob.location = self.source + self.from_[i]
            ob.rotation_euler = Vector(d).to_track_quat("Y", "Z").to_euler()
            wide = reach * math.tan(self.wide[i])
            ob.scale = (wide, reach, wide)
            ob.color = (1.0, 1.0, 1.0, g)


# ------------------------------------------------------------------------------------------------ flecks that gather
def shape_points(ob, count, edge=0.4, hug=0.0, seed=2):
    """Points on a mesh for flecks to gather on: a share of them along its outline, so the shape reads, and the
    rest spread over its face. hug above 0 draws the ones on the face toward the outline (1 leaves the middle
    nearly empty), so a large shape is a glowing edge that thins inward instead of an even field of dots.
    Returns (points, on_edge)."""
    n_edge = int(count * edge)
    rim = edge_points(ob, max(1e-4, math.sqrt(sum(p.area for p in ob.data.polygons)) / 400))
    rng = np.random.default_rng(seed + 101)                          # not the numbers the face points are drawn with
    n_fill = count - (n_edge if len(rim) else 0)
    fill, _ = surface_points(ob, n_fill * (4 if hug > 0 and len(rim) else 1), seed)
    if hug > 0 and len(rim):
        marks = rim[:: max(1, len(rim) // 600)]
        near = np.min(np.linalg.norm(fill[:, None, :] - marks[None, :, :], axis=2), axis=1)
        chance = (1 - hug) + hug * np.exp(-near / (0.35 * near.max()))
        fill = fill[np.argsort(rng.random(len(fill)) / chance)[:n_fill]]
    if len(rim) and n_edge:
        rim = rim[np.sort(rng.choice(len(rim), n_edge, replace=len(rim) < n_edge))]
    else:
        rim, n_edge = np.zeros((0, 3)), 0
    return np.vstack([rim, fill]), np.concatenate([np.ones(n_edge, bool), np.zeros(len(fill), bool)])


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
    out = shape_points(holder, count, edge, seed=seed)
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

    def __init__(self, name, shapes, colours, cam, scatter, size=0.0036, strength=8.0, glints=5, seed=9, grain=False):
        """grain=True draws each fleck as a tiny cut grain: for tens of thousands of them (dense glitter, as in
        video 26), where size is about a third of the default."""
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
        self.edge = rgb(colours[0])                                     # the outline's colour; the rest fill the face
        fill = np.array([rgb(c) for c in colours[1:]])
        self.inner = fill[rng.integers(0, len(fill), n)]
        self.rand, self.phase = rng.random(n), rng.random(n) * math.tau
        self.rate = rng.uniform(1.2, 3.4, n)
        self.swirl = rng.normal(size=(n, 3)) * 0.5
        self.roam = rng.random((n, 3)) * math.tau
        big = np.clip(rng.lognormal(-0.3, 0.55, n), 0.3, 3.2)             # fine dust, with a few larger grains among it
        self.size = size * big
        self.weight = np.clip(big ** -0.8, 0.3, 1.5)                      # the large ones are softer, the fine ones keen
        self.lights = Lights(name, self.places[0], self.size, strength, grain=grain)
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
        g = gain * self.weight * twinkle * (adrift + (1 - adrift) * formed) * np.where(rim, 1.0, 0.55 + 0.45 * loose)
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

    def __init__(self, name, palette, count=30, size=(0.02, 0.05), reach=1.3, strength=1.3, soft=5.0, seed=13):
        rng = np.random.default_rng(seed)
        self.n, self.reach = count, reach
        self.base = rng.random((count, 3))
        self.vel = _cone(rng, count, None, 0) * rng.uniform(0.006, 0.02, count)[:, None]
        self.sway = rng.random((count, 3)) * math.tau
        self.col = np.array([rgb(palette[i % len(palette)]) for i in range(count)])
        self.size = rng.uniform(*size, count)
        self.bright = rng.uniform(0.5, 1.0, count)
        self.lights = Lights(name, np.zeros((count, 3)), self.size, strength, round=True, soft=soft)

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


def flourish_path(left, right, sag=0.05, loop=0.06, turns=1.2, normal=(0.0, -1.0, 0.0), steps=260):
    """The stroke a pen makes under a word: one long shallow curve from left to right that dips, rises, and ends
    by curling back over itself in a small loop (video 20 at 0:05 to 0:33; the thin gold rule under a title,
    concert bible section 7, drawn by hand). sag and loop are shares of its length. It lies in the plane that
    `normal` faces. Returns its points, evenly spaced, for Filament."""
    a, b = np.asarray(left, float), np.asarray(right, float)
    span = float(np.linalg.norm(b - a))
    along = (b - a) / span
    nrm = np.asarray(normal, float)
    up = np.cross(nrm / np.linalg.norm(nrm), along)
    flat = []
    for u in np.linspace(0, 1, 160):                                   # the long stroke
        flat.append((u * span, span * sag * (-math.sin(math.pi * u ** 0.85) + 0.3 * math.sin(math.tau * u))))
    (x0, z0), (x1, z1) = flat[-2], flat[-1]
    angle, x, z = math.atan2(z1 - z0, x1 - x0), x1, z1
    far, ds = math.tau * turns * loop * span * 0.75, span / 400
    for i in range(int(far / ds)):                                     # the loop: it turns back and tightens
        radius = loop * span * (1 - 0.62 * i * ds / far)
        angle += ds / radius
        x, z = x + math.cos(angle) * ds, z + math.sin(angle) * ds
        flat.append((x, z))
    flat = np.array(flat)
    way = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(flat, axis=0), axis=1))])
    even = np.linspace(0, way[-1], steps)
    fx_, fz_ = np.interp(even, way, flat[:, 0]), np.interp(even, way, flat[:, 1])
    return a + fx_[:, None] * along + fz_[:, None] * up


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


def haze(name, low, high, density=0.02, colour="#FFFFFF", forward=0.6):
    """Real air for light to show in: a box of thin haze. Any strong light that crosses it becomes a visible
    shaft, and whatever stands in its way (trunks, branches, a lantern) cuts the shaft into bands, as in video 23
    from 0:17. forward above 0 makes the haze glow most when you look toward the light. This is the true, slow
    way (see FX.md for what it costs); fx.Rays is the quick way for one source and one blocker.
    Returns the object and the density socket (set it per frame to thicken or clear the air)."""
    low, high = np.asarray(low, float), np.asarray(high, float)
    mesh = bpy.data.meshes.new(name)
    corners = [(x, y, z) for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])]
    mesh.from_pydata(corners, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    mat, nodes, join, out = _clear(name)
    air = nodes.new("ShaderNodeVolumeScatter")
    air.inputs["Color"].default_value = (*rgb(colour), 1)
    air.inputs["Density"].default_value, air.inputs["Anisotropy"].default_value = density, forward
    join(air.outputs[0], out.inputs["Volume"])
    mesh.materials.append(mat)
    ob = link(bpy.data.objects.new(name, mesh))
    ob.visible_shadow = False
    return ob, air.inputs["Density"]


def galaxy(world=None, low="#0B1030", high="#02030C", clouds=("#141A52", "#3A2A8C", "#2E62C8", "#C58AD6", "#FFE6D8"),
           band=(0.25, -0.45, 0.85), width=0.38, strength=1.0, stars=1.0, seed=1.0):
    """A night sky with depth, painted on the world itself so water and gold mirror it and it costs nothing to
    render: a deep blue that lightens toward the horizon, a river of star cloud across it in violet, blue and
    rose with dark lanes through it (video 24 at 5:10, video 20's night skies), thin wisps elsewhere, and
    thousands of stars of two sizes, in warm and cool colours, thickest inside the river.
    band is the direction the river's pole points (the river lies across the sky at right angles to it); width
    is how broad it is. Returns sockets to set: level (the whole sky), cloud (the star cloud alone), stars,
    clock (set it to the time in seconds: the stars scintillate), and turn (the mapping node: its rotation
    turns the whole sky slowly)."""
    world = world or bpy.context.scene.world
    world.use_nodes = True
    nodes, join = world.node_tree.nodes, world.node_tree.links.new
    nodes.clear()
    calc = lambda op, a=None, b=None, c=None: _calc(nodes, join, op, a, b, c)
    val = lambda v: (lambda n: (setattr(n.outputs[0], "default_value", v), n.outputs[0])[1])(nodes.new("ShaderNodeValue"))
    level, cloud, star_gain, clock = val(strength), val(1.0), val(stars), val(0.0)

    def smooth(lo, hi, x):                                             # 0 below lo, 1 above hi, eased between
        n = nodes.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        for socket, v in ((n.inputs["Value"], x), (n.inputs["From Min"], lo), (n.inputs["From Max"], hi)):
            if isinstance(v, (int, float)):
                socket.default_value = v
            else:
                join(v, socket)
        return n.outputs[0]
    coord = nodes.new("ShaderNodeTexCoord")
    turn = nodes.new("ShaderNodeMapping")
    turn.vector_type = "VECTOR"
    join(coord.outputs["Generated"], turn.inputs["Vector"])
    way = _vec(nodes, join, "NORMALIZE", turn.outputs[0]).outputs[0]
    part = nodes.new("ShaderNodeSeparateXYZ")
    join(coord.outputs["Generated"], part.inputs[0])

    def ramp(fac, stops):
        r = nodes.new("ShaderNodeValToRGB")
        while len(r.color_ramp.elements) < len(stops):
            r.color_ramp.elements.new(0.5)
        for e, (pos, col) in zip(r.color_ramp.elements, stops):
            e.position, e.color = pos, (*(rgb(col) if isinstance(col, str) else np.array(col)), 1)
        join(fac, r.inputs[0])
        return r.outputs[0]

    def noise(scale, detail, rough, warp, vector=None, w=None):
        n = nodes.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = rough, warp
        join(vector or way, n.inputs["Vector"])
        if w is None:
            n.inputs["W"].default_value = seed * 7.31
        else:
            join(w, n.inputs["W"])
        return n
    # the deep blue, lighter toward the horizon
    base = ramp(calc("ABSOLUTE", part.outputs["Z"]), [(0.0, low), (0.55, high)])
    # the river of star cloud
    pole = np.asarray(band, float)
    pole = tuple(pole / np.linalg.norm(pole))
    off = _vec(nodes, join, "DOT_PRODUCT", way, pole).outputs["Value"]
    bend = noise(1.3, 3.0, 0.5, 0.0)                                   # the river wanders
    off = calc("ADD", off, calc("MULTIPLY", calc("SUBTRACT", bend.outputs["Fac"], 0.5), 0.35))
    inside = calc("EXPONENT", calc("MULTIPLY", calc("POWER", calc("DIVIDE", calc("ABSOLUTE", off), width), 2.0), -1.0))
    billow = noise(2.1, 10.0, 0.66, 0.35)
    fine = noise(6.0, 9.0, 0.72, 0.2)
    lanes = noise(3.0, 8.0, 0.62, 0.5)                                 # dark dust lying across the light
    body = calc("MULTIPLY", calc("ADD", calc("MULTIPLY", billow.outputs["Fac"], 0.75), calc("MULTIPLY", fine.outputs["Fac"], 0.25)), inside)
    lane = smooth(0.42, 0.72, lanes.outputs["Fac"])
    body = calc("MULTIPLY", body, calc("SUBTRACT", 1.0, calc("MULTIPLY", lane, 0.7)))
    wisp = calc("MULTIPLY", smooth(0.45, 0.9, noise(1.6, 8.0, 0.62, 0.4).outputs["Fac"]), 0.22)   # thin cloud elsewhere
    dense = calc("MAXIMUM", body, wisp)
    cols = list(clouds)
    glow = ramp(dense, [(0.06, (0, 0, 0)), (0.2, 0.1 * rgb(cols[0])), (0.36, 0.2 * rgb(cols[1])), (0.52, 0.3 * rgb(cols[2])),
                        (0.68, 0.5 * rgb(cols[3])), (0.88, 1.0 * rgb(cols[4]))])
    tint = noise(1.1, 2.0, 0.5, 0.0)                                   # parts of it lean rose, parts blue
    hue = nodes.new("ShaderNodeHueSaturation")
    join(calc("ADD", 0.4, calc("MULTIPLY", tint.outputs["Fac"], 0.2)), hue.inputs["Hue"])
    hue.inputs["Saturation"].default_value = 0.95
    join(glow, hue.inputs["Color"])
    cloud_light = _vec(nodes, join, "SCALE", hue.outputs[0], scale=cloud).outputs[0]
    # the stars: two sizes, the fine ones thicker where the cloud is
    flick = noise(46.0, 1.0, 0.5, 0.0, w=calc("MULTIPLY", clock, 0.9))
    scint = calc("ADD", 0.72, calc("MULTIPLY", flick.outputs["Fac"], 0.56))
    star_light = None
    for scale, lit, size, power in ((340.0, 0.2, 0.2, 0.5), (165.0, 0.6, 0.12, 1.5), (58.0, 0.22, 0.085, 4.0)):
        cells = nodes.new("ShaderNodeTexVoronoi")
        cells.voronoi_dimensions, cells.feature = "3D", "F1"
        cells.inputs["Scale"].default_value, cells.inputs["Randomness"].default_value = scale, 1.0
        join(way, cells.inputs["Vector"])
        pick = nodes.new("ShaderNodeSeparateColor")
        join(cells.outputs["Color"], pick.inputs[0])
        chance = calc("ADD", lit, calc("MULTIPLY", dense, 0.9 if scale > 300 else 0.42))   # more of them inside the river
        on = calc("LESS_THAN", pick.outputs[0], chance)
        bright = calc("POWER", pick.outputs[1], 3.2)                    # many faint, few bright
        spot = calc("SUBTRACT", 1.0, smooth(0.0, calc("MULTIPLY", size, calc("ADD", 0.45, calc("MULTIPLY", pick.outputs[1], 0.75))),
                                      cells.outputs["Distance"]))
        amount = calc("MULTIPLY", calc("MULTIPLY", calc("MULTIPLY", calc("POWER", spot, 2.0), on), calc("ADD", 0.05, bright)), power)
        warmth = ramp(pick.outputs[2], [(0.0, "#9FC0FF"), (0.4, "#E8EEFF"), (0.7, "#FFF1DC"), (1.0, "#FFC890")])
        one = _vec(nodes, join, "SCALE", warmth, scale=calc("MULTIPLY", amount, scint)).outputs[0]
        star_light = one if star_light is None else _vec(nodes, join, "ADD", star_light, one).outputs[0]
    star_light = _vec(nodes, join, "SCALE", star_light, scale=calc("MULTIPLY", star_gain, 9.0)).outputs[0]
    veil = calc("SUBTRACT", 1.0, calc("MULTIPLY", lane, calc("MULTIPLY", inside, 0.6)))   # the dark lanes hide stars too
    star_light = _vec(nodes, join, "SCALE", star_light, scale=veil).outputs[0]
    total = _vec(nodes, join, "ADD", _vec(nodes, join, "ADD", base, cloud_light).outputs[0], star_light).outputs[0]
    bg = nodes.new("ShaderNodeBackground")
    join(total, bg.inputs["Color"])
    join(level, bg.inputs["Strength"])
    out = nodes.new("ShaderNodeOutputWorld")
    join(bg.outputs[0], out.inputs["Surface"])
    return dict(level=level, cloud=cloud, stars=star_gain, clock=clock, turn=turn)


class Silk:
    """Glitter silk: tens of thousands of fine grains flowing along a curling path as one ribbon of many strands,
    which turns as it goes, so it is a wide faint veil where it faces you and a bright thread where it is seen
    on edge, with knots of light where it narrows (video 20 at 0:05 to 0:33, the gold that curls round the title;
    video 04 at 1:15, a bright thread inside a wider sleeve of grains; video 19 at 3:07). A few grains flash.
    The grains are real points in the scene, so the camera's focus softens the near and far ones and a mirror
    floor repeats them.
    frame(t, head, tail) shows the part between tail and head (0 to 1 along the path), brightest at the head,
    and returns where the head is, for a glint (fx.Stars) to ride."""

    def __init__(self, name, points, palette, count=40000, width=0.2, strands=30, twist=1.3, knots=3, size=0.0007,
                 strength=22.0, veil=0.38, flow=0.035, seed=1):
        rng = np.random.default_rng(seed)
        pts = np.asarray(points, float)
        far = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        fine = np.linspace(0, far[-1], 1600)
        way = np.stack([np.interp(fine, far, pts[:, k]) for k in range(3)], axis=1)
        for _ in range(3):                                            # no corners: a ribbon shows every one
            way[1:-1] = 0.25 * way[:-2] + 0.5 * way[1:-1] + 0.25 * way[2:]
        tang = np.gradient(way, axis=0)
        tang /= np.maximum(1e-12, np.linalg.norm(tang, axis=1))[:, None]
        flat = np.cross(tang[len(tang) // 2], tang[len(tang) // 3])    # the plane the curl lies in
        if np.linalg.norm(flat) < 1e-6:
            flat = np.array([0.0, -1.0, 0.0])
        flat = flat / np.linalg.norm(flat)
        if flat[1] > 0:
            flat = -flat
        side = np.cross(flat[None, :], tang)
        side /= np.maximum(1e-12, np.linalg.norm(side, axis=1))[:, None]
        out = np.cross(tang, side)
        u = np.linspace(0, 1, len(way))
        turn = twist * math.tau * u + rng.uniform(0, math.tau) + 0.9 * np.sin(math.tau * (1.3 * u + rng.random()))
        pinch = np.ones(len(way))
        for k in range(knots):                                        # where the ribbon gathers to a knot of light
            at = (k + rng.uniform(0.3, 0.7)) / knots
            pinch *= 1 - 0.86 * np.exp(-((u - at) / 0.035) ** 2)
        swell = width * (0.35 + 0.65 * np.sin(math.pi * u) ** 0.6) * pinch * (0.75 + 0.25 * np.sin(math.tau * (2.2 * u + rng.random())))
        self.way, self.side, self.out, self.turn, self.swell, self.flow = way, side, out, turn, swell, flow
        self.hot = 1 + 1.6 * (1 - swell / max(1e-9, swell.max())) ** 2  # hottest where it is drawn tight (video 20)
        self.n = count
        n_veil = int(count * veil)
        lanes = rng.uniform(-1, 1, strands)
        lane_gain = rng.uniform(0.35, 1.0, strands) ** 1.5 * (1 + 1.2 * np.exp(-(lanes / 0.25) ** 2))   # a brighter core
        which = rng.integers(0, strands, count)
        self.across = lanes[which] + rng.normal(0, 0.006, count)       # most grains keep to a strand
        self.off = rng.normal(0, 0.006, count)                         # and a little off the sheet
        self.across[:n_veil] = rng.normal(0, 0.75, n_veil)             # the rest are the loose veil round it: the fine
        self.off[:n_veil] = rng.normal(0, 0.035, n_veil)               # dust that reads as the gold's own glow
        self.base = np.clip(rng.lognormal(-0.4, 0.6, count), 0.1, 4.0) * lane_gain[which]
        self.base[:n_veil] *= 0.45
        self.u0 = rng.random(count)
        self.pace = rng.uniform(0.7, 1.3, count) * np.where(rng.random(count) < 0.5, 1.0, 0.85)
        self.spark = rng.random(count) < 0.05                          # the few that flash
        self.rate, self.phase = rng.uniform(3.0, 8.0, count), rng.uniform(0, math.tau, count)
        cols = np.array([rgb(c) for c in palette])
        self.col = cols[rng.integers(0, len(cols), strands)][which]
        self.col[:n_veil] = cols[rng.integers(0, len(cols), n_veil)]
        self.size = size * np.clip(rng.lognormal(0, 0.45, count), 0.5, 3.5)
        self.lights = Lights(name, np.zeros((count, 3)), self.size, strength, grain=True)
        self.ob = self.lights.ob
        self.frame(0.0, 0.0)

    def _where(self, u):
        f = np.clip(u, 0, 1) * (len(self.way) - 1)
        i = np.minimum(f.astype(int), len(self.way) - 2)
        w = (f - i)[:, None]
        mix = lambda a: a[i] * (1 - w) + a[i + 1] * w
        turn = self.turn[i] * (1 - w[:, 0]) + self.turn[i + 1] * w[:, 0]
        swell = self.swell[i] * (1 - w[:, 0]) + self.swell[i + 1] * w[:, 0]
        self._hot = self.hot[i]
        return mix(self.way), mix(self.side), mix(self.out), turn, swell

    def frame(self, t, head=1.0, tail=0.0, gain=1.0):
        head, tail = min(max(head, 0.0), 1.0), min(max(tail, 0.0), 1.0)
        tip = self._where(np.array([head]))[0][0]
        self.ob.hide_render = head - tail <= 0.001 or gain <= 0.001
        if self.ob.hide_render:
            return Vector(tip)
        u = (self.u0 + self.flow * self.pace * t) % 1.0
        centre, side, out, turn, swell = self._where(u)
        turn = turn + 0.25 * t                                         # the whole ribbon rolls over slowly
        breathe = 1 + 0.12 * np.sin(0.9 * t + 9 * u)
        a, b = self.across * swell * breathe, self.off * (0.4 + swell / max(1e-9, self.swell.max()))
        pos = centre + (a * np.cos(turn))[:, None] * side + (a * np.sin(turn))[:, None] * out \
            + (b * -np.sin(turn))[:, None] * side + (b * np.cos(turn))[:, None] * out
        shown = np.clip((head - u) * 40, 0, 1) * np.clip((u - tail) * 14, 0, 1)
        lead = np.exp(-np.maximum(0, head - u) * 9) if head < 0.999 else 0.0   # the newest part is the brightest
        flash = np.where(self.spark, 1 + 7 * np.maximum(0, np.sin(self.rate * t + self.phase)) ** 10, 1.0)
        g = gain * shown * self.base * flash * (0.55 + 1.6 * lead) * self._hot
        self.lights.place(pos)
        self.lights.colour(self.col, g)
        return Vector(tip)


# ------------------------------------------------------------------------------------------------ the lit Earth
def _calc(nodes, join, op, a=None, b=None, c=None):
    """One step of arithmetic in a material: give each input a number or a socket."""
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    for socket, v in zip(n.inputs, (a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            socket.default_value = v
        else:
            join(v, socket)
    return n.outputs[0]


def _vec(nodes, join, op, a=None, b=None, scale=None):
    n = nodes.new("ShaderNodeVectorMath")
    n.operation = op
    for socket, v in zip(n.inputs, (a, b)):
        if v is None:
            continue
        if isinstance(v, (tuple, list)):
            socket.default_value = v
        else:
            join(v, socket)
    if scale is not None:
        if isinstance(scale, (int, float)):
            n.inputs["Scale"].default_value = scale
        else:
            join(scale, n.inputs["Scale"])
    return n


def _globe_mesh(name, radius, around=160, rings=80):
    lon = np.linspace(-math.pi, math.pi, around, endpoint=False)
    lat = np.linspace(-math.pi / 2, math.pi / 2, rings + 1)[1:-1]
    verts = [(0.0, 0.0, -radius)]
    for la in lat:
        verts += [(radius * math.cos(la) * math.cos(lo), radius * math.cos(la) * math.sin(lo), radius * math.sin(la))
                  for lo in lon]
    verts.append((0.0, 0.0, radius))
    top, faces = len(verts) - 1, []
    for i in range(around):
        j = (i + 1) % around
        faces.append((0, 1 + j, 1 + i))
        faces.append((top, top - around + i, top - around + j))
        for r in range(rings - 2):
            a, b = 1 + r * around + i, 1 + r * around + j
            faces.append((a, b, b + around, a + around))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    _face_out(mesh)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    return mesh


class Earth:
    """The lit Earth of the church's own videos (video 19 at 1:52 to 2:45; video 20 at 2:30 to 2:37 and 4:14):
    a dark globe with a narrow blue rim of air, a gold-white sun just peeking over its edge, fine sparkle on the
    land only, and room on the dark sea for lights to cross (S4: "sparkle on the land, lines on the sea").

        earth = fx.Earth("earth", radius=1.0, at=(0, 0, 1.2), cam=cam)
        ship = earth.voyage("first word", (-115, 36), (127, 37.5), "#FFD27A")     # (degrees east, degrees north)
        pillar = earth.pillar("hope", 127, 37.5)
        # every frame:
        earth.frame(t, cam, sun_at=40, peek=0.6, turn=0.02 * t)
        head = ship.frame(t, t0, seconds)        # where its head is, for a glint
        pillar.frame(amount)

    The land comes from assets/p3d/brand/land_2048.png (Natural Earth, public domain; white is land). The air is
    a shell of light round the globe whose brightness comes from how deep each line of sight passes through it,
    so it peaks along the edge and fades to nothing outward, from any camera, at no extra render cost. The sun
    is placed from the camera: sun_at is where on the globe's edge it stands (degrees, 0 at the right, 90 at the
    top) and peek is how much of it shows (0 hidden, 1 clear of the edge). Near the sun the rim turns from blue
    to gold. Everything on the globe turns with it. After frame(), earth.edge is the place on the globe's edge
    where the sun stands: put fx.Rays there, with the globe as their blocker, for shafts that stand over the rim
    (video 19 at 1:02)."""

    def __init__(self, name, radius=1.0, at=(0.0, 0.0, 0.0), cam=None, land=None, sparkle=26000, air=0.07, tilt=23.4,
                 sea="#030916", ground="#12284E", land_glow=0.11, rim="#3F8DFF", gold="#FFD9A0", sun="#FFE2B0",
                 rim_strength=2.4, sun_size=0.07, clouds=0.42, seed=5, real=True, city_lights=1.6):
        self.name, self.r, self.air, self.sun_size, self.rim_strength = name, radius, air, sun_size, rim_strength
        maps = Path(__file__).resolve().parents[2] / "assets/earth"
        real = real and (maps / "day_8192.jpg").exists()               # the true colours of land and sea, where the maps are
        if real and land is None:
            land = maps / "land_4096.png"
        self.tilt = math.radians(tilt)
        self.root = link(bpy.data.objects.new(name, None))
        self.root.location = at
        self.root.rotation_mode = "QUATERNION"
        self.matrix = None
        self._pose(0.0)
        image = bpy.data.images.load(str(land or Path(__file__).resolve().parents[2] / "assets/p3d/brand/land_2048.png"),
                                     check_existing=True)
        image.colorspace_settings.name = "Non-Color"
        w, h = image.size
        pix = np.empty(w * h * image.channels, np.float32)
        image.pixels.foreach_get(pix)
        self.mask = pix.reshape(h, w, image.channels)[:, :, 0] > 0.5      # row 0 is the south edge
        # the globe: dark sea with a soft sheen, land a little lighter with a faint glow of its own
        mat, nodes, join, out = _clear(name + " globe")
        coord = nodes.new("ShaderNodeTexCoord")
        unit = _vec(nodes, join, "NORMALIZE", coord.outputs["Object"])
        sep = nodes.new("ShaderNodeSeparateXYZ")
        join(unit.outputs["Vector"], sep.inputs[0])
        u = _calc(nodes, join, "MULTIPLY_ADD", _calc(nodes, join, "ARCTAN2", sep.outputs["Y"], sep.outputs["X"]), 1 / math.tau, 0.5)
        v = _calc(nodes, join, "MULTIPLY_ADD", _calc(nodes, join, "ARCSINE", sep.outputs["Z"]), 1 / math.pi, 0.5)
        uv = nodes.new("ShaderNodeCombineXYZ")
        join(u, uv.inputs["X"])
        join(v, uv.inputs["Y"])
        tex = nodes.new("ShaderNodeTexImage")
        tex.image, tex.interpolation, tex.extension = image, "Cubic", "REPEAT"
        join(uv.outputs[0], tex.inputs["Vector"])
        shader = nodes.new("ShaderNodeBsdfPrincipled")
        relief = nodes.new("ShaderNodeTexNoise")                          # plains and ranges: the land is not one flat tone
        relief.inputs["Scale"].default_value, relief.inputs["Detail"].default_value = 9.0 / radius, 8.0
        join(coord.outputs["Object"], relief.inputs["Vector"])
        self.sun_way = nodes.new("ShaderNodeCombineXYZ")                  # where the sun is (frame sets it): day and night
        self.city_gain = None
        if real:
            day_tex = nodes.new("ShaderNodeTexImage")
            day_tex.image = bpy.data.images.load(str(maps / "day_8192.jpg"), check_existing=True)
            day_tex.interpolation, day_tex.extension = "Cubic", "REPEAT"
            join(uv.outputs[0], day_tex.inputs["Vector"])
            deeper = nodes.new("ShaderNodeGamma")                         # as seen from orbit: darker and richer than a map
            deeper.inputs["Gamma"].default_value = 1.35
            join(day_tex.outputs["Color"], deeper.inputs["Color"])
            join(deeper.outputs[0], shader.inputs["Base Color"])
            lit_side = _vec(nodes, join, "DOT_PRODUCT", nodes.new("ShaderNodeNewGeometry").outputs["Normal"],
                            self.sun_way.outputs[0]).outputs["Value"]
            dark = nodes.new("ShaderNodeMapRange")                        # 1 on the night side, easing to 0 across dusk
            dark.interpolation_type = "SMOOTHSTEP"
            dark.inputs["From Min"].default_value, dark.inputs["From Max"].default_value = -0.16, 0.12
            dark.inputs["To Min"].default_value, dark.inputs["To Max"].default_value = 1.0, 0.0
            join(lit_side, dark.inputs["Value"])
            night_tex = nodes.new("ShaderNodeTexImage")
            night_tex.image = bpy.data.images.load(str(maps / "night_4096.jpg"), check_existing=True)
            night_tex.image.colorspace_settings.name = "Non-Color"
            night_tex.interpolation, night_tex.extension = "Cubic", "REPEAT"
            join(uv.outputs[0], night_tex.inputs["Vector"])
            towns = _calc(nodes, join, "MULTIPLY", _calc(nodes, join, "MULTIPLY", night_tex.outputs["Color"], dark.outputs[0]), city_lights)
            self.city_gain = towns.node.inputs[1]
            warm = nodes.new("ShaderNodeMix")                              # towns are amber; the great cities burn paler
            warm.data_type = "RGBA"
            warm.inputs[6].default_value, warm.inputs[7].default_value = (*rgb("#FF9C3C"), 1), (*rgb("#FFE2B0"), 1)
            join(night_tex.outputs["Color"], warm.inputs[0])
            city = _vec(nodes, join, "SCALE", warm.outputs[2], scale=towns).outputs[0]
            own = _calc(nodes, join, "MULTIPLY", tex.outputs["Color"], land_glow)
            self.land_glow = own.node.inputs[1]
            faint = _vec(nodes, join, "SCALE", deeper.outputs[0], scale=own).outputs[0]
            join(_vec(nodes, join, "ADD", city, faint).outputs[0], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1.0
            join(_calc(nodes, join, "MULTIPLY_ADD", tex.outputs["Color"], 0.5, 0.36), shader.inputs["Roughness"])
            lift_by = 0.3
        else:
            tone = nodes.new("ShaderNodeMix")
            tone.data_type = "RGBA"
            tone.inputs[6].default_value, tone.inputs[7].default_value = (*rgb(sea), 1), (*rgb(ground), 1)
            join(tex.outputs["Color"], tone.inputs[0])
            shade = nodes.new("ShaderNodeMix")
            shade.data_type, shade.blend_type = "RGBA", "MULTIPLY"
            shade.inputs[0].default_value = 1.0
            join(tone.outputs[2], shade.inputs[6])
            vary = nodes.new("ShaderNodeMapRange")
            vary.inputs["From Min"].default_value, vary.inputs["From Max"].default_value = 0.3, 0.7
            vary.inputs["To Min"].default_value, vary.inputs["To Max"].default_value = 0.45, 1.7
            join(relief.outputs["Fac"], vary.inputs["Value"])
            land_only = nodes.new("ShaderNodeMix")                       # the sea keeps its one deep tone
            land_only.inputs[2].default_value = 1.0
            join(tex.outputs["Color"], land_only.inputs[0])
            join(vary.outputs[0], land_only.inputs[3])
            join(land_only.outputs[0], shade.inputs[7])
            join(shade.outputs[2], shader.inputs["Base Color"])
            join(_calc(nodes, join, "MULTIPLY_ADD", tex.outputs["Color"], 0.55, 0.3), shader.inputs["Roughness"])
            shader.inputs["Emission Color"].default_value = (*rgb(ground), 1)
            self.land_glow = _calc(nodes, join, "MULTIPLY", tex.outputs["Color"], land_glow).node.inputs[1]
            join(self.land_glow.node.outputs[0], shader.inputs["Emission Strength"])
            lift_by = 0.5
        lift = nodes.new("ShaderNodeBump")
        lift.inputs["Strength"].default_value, lift.inputs["Distance"].default_value = lift_by, 0.004 * radius
        join(_calc(nodes, join, "MULTIPLY", relief.outputs["Fac"], tex.outputs["Color"]), lift.inputs["Height"])
        join(lift.outputs[0], shader.inputs["Normal"])
        join(shader.outputs[0], out.inputs["Surface"])
        mesh = _globe_mesh(name + " globe", radius)
        mesh.materials.append(mat)
        self.globe = link(bpy.data.objects.new(name + " globe", mesh))
        self.globe.parent = self.root
        # the air
        self.air_mat, self.sock = self._air_material(name + " air", rim, gold, rim_strength)
        shell = _globe_mesh(name + " air", radius * (1 + air), 128, 64)
        shell.materials.append(self.air_mat)
        self.shell = link(bpy.data.objects.new(name + " air", shell))
        self.shell.parent = self.root
        self.shell.visible_shadow = False
        self.shell.visible_diffuse = self.shell.visible_glossy = False
        # clouds: a thin shell of weather just above the ground. The sun gilds it along the edge of day, the
        # night side shows it faintly, and the land's sparkle dims where it passes underneath
        cmat, cn, cj, cout = _clear(name + " clouds")
        ccoord = cn.new("ShaderNodeTexCoord")
        band = cn.new("ShaderNodeMapping")                                # weather runs east and west
        band.inputs["Scale"].default_value = (1.0 / radius, 1.0 / radius, 2.1 / radius)
        cj(ccoord.outputs["Object"], band.inputs["Vector"])
        swirl = cn.new("ShaderNodeTexNoise")
        swirl.inputs["Scale"].default_value, swirl.inputs["Detail"].default_value = 1.4, 3.0
        cj(band.outputs[0], swirl.inputs["Vector"])
        bent = _vec(cn, cj, "ADD", band.outputs[0], _vec(cn, cj, "SCALE", swirl.outputs["Color"], scale=0.55).outputs["Vector"])
        body = cn.new("ShaderNodeTexNoise")
        body.noise_dimensions = "4D"
        body.inputs["Scale"].default_value, body.inputs["Detail"].default_value = 2.3, 11.0
        body.inputs["Roughness"].default_value = 0.64
        cj(bent.outputs["Vector"], body.inputs["Vector"])
        self.cloud_clock = body.inputs["W"]
        cover = cn.new("ShaderNodeMapRange")
        cover.interpolation_type = "SMOOTHSTEP"
        cover.inputs["From Min"].default_value, cover.inputs["From Max"].default_value = 0.66 - 0.36 * clouds, 0.86 - 0.3 * clouds
        cover.inputs["To Max"].default_value = 0.82
        cj(body.outputs["Fac"], cover.inputs["Value"])
        white = cn.new("ShaderNodeBsdfDiffuse")
        white.inputs["Color"].default_value = (0.86, 0.9, 1.0, 1)
        thin = cn.new("ShaderNodeBsdfTranslucent")                        # the sun behind the edge shows through them
        thin.inputs["Color"].default_value = (1.0, 0.9, 0.78, 1)
        both = cn.new("ShaderNodeMixShader")
        both.inputs[0].default_value = 0.3
        cj(white.outputs[0], both.inputs[1])
        cj(thin.outputs[0], both.inputs[2])
        sheet = cn.new("ShaderNodeMixShader")
        cj(cover.outputs[0], sheet.inputs[0])
        cj(cn.new("ShaderNodeBsdfTransparent").outputs[0], sheet.inputs[1])
        cj(both.outputs[0], sheet.inputs[2])
        cj(sheet.outputs[0], cout.inputs["Surface"])
        cloud = _globe_mesh(name + " clouds", radius * 1.0045, 128, 64)
        cloud.materials.append(cmat)
        self.clouds = link(bpy.data.objects.new(name + " clouds", cloud))
        self.clouds.parent = self.root
        self.clouds.hide_render = clouds <= 0
        # the night side is never quite black: a faint cool light from the camera's side, on the globe alone
        night = bpy.data.lights.new(name + " night light", "SUN")
        night.color, night.angle, night.specular_factor = rgb("#7C9BE6"), math.radians(30), 0.0
        self.night = link(bpy.data.objects.new(name + " night light", night))
        only = bpy.data.collections.new(name + " lit by its night light")
        only.objects.link(self.globe)
        only.objects.link(self.clouds)
        self.night.light_linking.receiver_collection = only
        # sparkle on the land only, gathered into coasts and plains the way lights are
        rng = np.random.default_rng(seed)
        cand = _cone(rng, sparkle * 14, None, 0)
        lon, lat = np.arctan2(cand[:, 1], cand[:, 0]), np.arcsin(np.clip(cand[:, 2], -1, 1))
        col = ((lon / math.tau + 0.5) * w).astype(int) % w
        row = np.clip(((lat / math.pi + 0.5) * h).astype(int), 0, h - 1)
        field = np.zeros(len(cand))
        for _ in range(7):
            k = rng.normal(size=3) * rng.uniform(4.0, 11.0)
            field += np.sin(cand @ k + rng.random() * math.tau)
        field = np.clip(0.5 + field / 5.0, 0, 1)
        keep = self.mask[row, col] & (rng.random(len(cand)) < 0.1 + 0.9 * field ** 2.5) \
            & ((lat > math.radians(-58)) | (rng.random(len(cand)) < 0.04))
        land_p = cand[keep][:sparkle]
        if real and (maps / "cities.npy").exists():                      # most of it gathers where people live
            towns_ = np.load(maps / "cities.npy")
            share = towns_[:, 2] ** 0.5
            n_town = int(sparkle * 0.72)
            which = rng.choice(len(towns_), n_town, p=share / share.sum())
            reach = np.radians(0.25 + 0.75 * (towns_[which, 2] / 1e6) ** 0.35) * np.abs(rng.normal(0, 1, n_town))
            turn_ = rng.uniform(0, math.tau, n_town)
            la = np.radians(towns_[which, 1]) + reach * np.sin(turn_)
            lo = np.radians(towns_[which, 0]) + reach * np.cos(turn_) / np.maximum(0.2, np.cos(la))
            at_town = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], axis=1)
            tc = ((lo / math.tau + 0.5) * w).astype(int) % w
            tr = np.clip(((la / math.pi + 0.5) * h).astype(int), 0, h - 1)
            at_town = at_town[self.mask[tr, tc]]
            land_p = np.vstack([at_town, land_p[:max(0, sparkle - len(at_town))]])
        self.n = len(land_p)
        bright = rng.random(self.n) < 0.035                               # a few great cities; the rest is fine dust
        sizes = radius * np.where(bright, rng.uniform(0.0022, 0.0032, self.n), rng.uniform(0.0007, 0.0015, self.n))
        tones = np.array([rgb(c) for c in ("#FFF6E8", "#FFE9C4", "#FFD9A0", "#E6EEFF")])
        self.spark_col = tones[rng.choice(4, self.n, p=(0.4, 0.3, 0.14, 0.16))]
        self.spark_base = np.where(bright, 1.0, 0.1 + 0.7 * rng.random(self.n) ** 2.2)
        self.spark_rate, self.spark_phase = rng.uniform(0.6, 2.6, self.n), rng.random(self.n) * math.tau
        self.sparkle = Lights(name + " land sparkle", land_p * radius * 1.002, sizes, strength=7.0)
        self.sparkle.ob.parent = self.root
        # the sun: a ball of light far behind the globe, its soft glow, a glint on the lens side, and its daylight
        self.sun_col = rgb(sun)
        self.sun = Lights(name + " sun", np.zeros((1, 3)), 1.0, strength=22.0, round=True, soft=9.0)
        self.halo, self.halo_power = glow_patch(name + " sun glow", sun, 0.0, falloff=2.6)
        self.glint = Stars(name + " sun glint", np.zeros((1, 3)), 1.0, self.sun_col, cam, eight=True, strength=9.0,
                           width=0.012) if cam is not None else None
        day = bpy.data.lights.new(name + " daylight", "SUN")
        day.color, day.angle = tuple(self.sun_col), math.radians(1.0)
        self.day = link(bpy.data.objects.new(name + " daylight", day))
        self.parts = []
        self.edge = Vector(at)

    # ---- the air: light by how deep each line of sight passes through the shell
    def _air_material(self, name, rim, gold, strength):
        mat, nodes, join, out = _clear(name)
        geo, info = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeObjectInfo")
        radius = nodes.new("ShaderNodeValue")
        radius.outputs[0].default_value = self.r
        sun, eye_sun = nodes.new("ShaderNodeCombineXYZ"), nodes.new("ShaderNodeCombineXYZ")
        rel = _vec(nodes, join, "SUBTRACT", geo.outputs["Position"], info.outputs["Location"])
        along = _vec(nodes, join, "DOT_PRODUCT", rel.outputs["Vector"], geo.outputs["Incoming"])
        back = _vec(nodes, join, "SCALE", geo.outputs["Incoming"], scale=along.outputs["Value"])
        perp = _vec(nodes, join, "SUBTRACT", rel.outputs["Vector"], back.outputs["Vector"])
        near = _vec(nodes, join, "LENGTH", perp.outputs["Vector"])        # how close this line of sight passes the centre
        height = _calc(nodes, join, "DIVIDE", _calc(nodes, join, "SUBTRACT", near.outputs["Value"], radius.outputs[0]),
                       radius.outputs[0])                                 # above the ground (below 0: it meets the globe)
        above = _calc(nodes, join, "MAXIMUM", height, 0.0)
        below = _calc(nodes, join, "MINIMUM", height, 0.0)
        thin = nodes.new("ShaderNodeValue")                               # how fast the air thins with height
        thin.outputs[0].default_value = -1.0 / (0.13 * self.air)
        haze = nodes.new("ShaderNodeValue")                               # how far the glow reaches in over the globe
        haze.outputs[0].default_value = 1.0 / (0.22 * self.air)
        outer = _calc(nodes, join, "EXPONENT", _calc(nodes, join, "MULTIPLY", above, thin.outputs[0]))
        line = _calc(nodes, join, "EXPONENT", _calc(nodes, join, "MULTIPLY", below, haze.outputs[0]))
        veil = _calc(nodes, join, "EXPONENT", _calc(nodes, join, "MULTIPLY", below, 1.0 / (2.6 * self.air)))
        inner = _calc(nodes, join, "MULTIPLY_ADD", veil, 0.2, _calc(nodes, join, "MULTIPLY", line, 0.8))   # a fine line and a wide faint veil
        edge = nodes.new("ShaderNodeMapRange")                            # nothing left by the shell's own edge
        edge.interpolation_type = "SMOOTHSTEP"
        edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = 0.45 * self.air, 0.97 * self.air
        edge.inputs["To Min"].default_value, edge.inputs["To Max"].default_value = 1.0, 0.0
        join(height, edge.inputs["Value"])
        depth = _calc(nodes, join, "MULTIPLY", _calc(nodes, join, "MULTIPLY", outer, inner), edge.outputs[0])
        place = _vec(nodes, join, "NORMALIZE", _vec(nodes, join, "ADD", _vec(nodes, join, "SCALE", perp.outputs["Vector"],
                     scale=4.0).outputs["Vector"], rel.outputs["Vector"]).outputs["Vector"])
        facing = _vec(nodes, join, "DOT_PRODUCT", place.outputs["Vector"], sun.outputs[0])
        lit = nodes.new("ShaderNodeMapRange")                             # the air on the sun's side is lit; the far side barely
        lit.interpolation_type = "SMOOTHSTEP"
        lit.inputs["From Min"].default_value, lit.inputs["From Max"].default_value = -0.32, 0.32
        lit.inputs["To Min"].default_value = 0.06
        join(facing.outputs["Value"], lit.inputs["Value"])
        ray = _vec(nodes, join, "SCALE", geo.outputs["Incoming"], scale=-1.0)
        toward = _vec(nodes, join, "DOT_PRODUCT", ray.outputs["Vector"], eye_sun.outputs[0])
        spread = nodes.new("ShaderNodeValue")                             # how far round the edge the sun's gold reaches
        spread.outputs[0].default_value = -1.0 / (1 - math.cos(math.radians(7.0)))
        warm = _calc(nodes, join, "EXPONENT", _calc(nodes, join, "MULTIPLY", _calc(nodes, join, "SUBTRACT", 1.0,
                     toward.outputs["Value"]), spread.outputs[0]))
        shown = nodes.new("ShaderNodeValue")                              # 0 while the sun is hidden
        shown.outputs[0].default_value = 1.0
        warm = _calc(nodes, join, "MULTIPLY", warm, shown.outputs[0])
        tint = nodes.new("ShaderNodeMix")
        tint.data_type = "RGBA"
        tint.inputs[6].default_value, tint.inputs[7].default_value = (*rgb(rim), 1), (*rgb(gold), 1)
        join(_calc(nodes, join, "MINIMUM", _calc(nodes, join, "MULTIPLY", warm, 1.6), 1.0), tint.inputs[0])
        level = nodes.new("ShaderNodeValue")
        level.outputs[0].default_value = strength
        power = _calc(nodes, join, "MULTIPLY", _calc(nodes, join, "MULTIPLY", depth,
                      _calc(nodes, join, "MULTIPLY_ADD", warm, 3.0, lit.outputs[0])), level.outputs[0])
        em = nodes.new("ShaderNodeEmission")
        join(tint.outputs[2], em.inputs["Color"])
        join(power, em.inputs["Strength"])
        clear = nodes.new("ShaderNodeBsdfTransparent")
        add = nodes.new("ShaderNodeAddShader")
        join(clear.outputs[0], add.inputs[0])
        join(em.outputs[0], add.inputs[1])
        front = nodes.new("ShaderNodeMixShader")                          # the shell's far side adds nothing
        join(geo.outputs["Backfacing"], front.inputs[0])
        join(add.outputs[0], front.inputs[1])
        join(clear.outputs[0], front.inputs[2])
        join(front.outputs[0], out.inputs["Surface"])
        return mat, dict(sun=sun, eye_sun=eye_sun, level=level.outputs[0], shown=shown.outputs[0],
                         spread=spread.outputs[0])

    # ---- places on the globe
    def _pose(self, turn):
        from mathutils import Matrix, Quaternion
        q = Quaternion((1, 0, 0), self.tilt) @ Quaternion((0, 0, 1), turn)
        self.root.rotation_quaternion = q
        self.matrix = Matrix.Translation(self.root.location) @ q.to_matrix().to_4x4()

    def place(self, lon, lat, lift=0.0):
        """A place on the globe, in the globe's own space (it turns with the globe): degrees east and north, and a
        height above the ground as a share of the radius."""
        lo, la = math.radians(lon), math.radians(lat)
        return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)]) * self.r * (1 + lift)

    def world(self, p):
        """Where a place in the globe's own space is in the scene right now."""
        return self.matrix @ Vector(p)

    def is_land(self, lon, lat):
        h, w = self.mask.shape
        return bool(self.mask[min(h - 1, int((lat / 180 + 0.5) * h)), int((lon / 360 + 0.5) * w) % w])

    def route(self, a, b, lift=0.05):
        """The shortest way over the globe from a to b (each a pair of degrees), rising to `lift` at its middle.
        Returns a function of the share of the way, 0 to 1."""
        pa, pb = self.place(*a) / self.r, self.place(*b) / self.r
        angle = math.acos(float(np.clip(pa @ pb, -1, 1)))

        def at(u):
            u = min(max(u, 0.0), 1.0)
            if angle < 1e-6:
                p = pa
            else:
                p = (math.sin((1 - u) * angle) * pa + math.sin(u * angle) * pb) / math.sin(angle)
            return p * self.r * (1 + 0.004 + lift * math.sin(math.pi * u))
        return at

    def voyage(self, name, a, b, colour, lift=0.05, head=0.008, trail=0.26, wake=True, seed=3):
        """A light that crosses from a to b: a pointed bright head, fine grains strung out behind it, and a wide
        soft wake (video 19 at 2:09). Returns a Voyage: voyage.frame(t, t0, seconds)."""
        ship = Voyage(self, name, self.route(a, b, lift), colour, head, trail, wake, seed)
        self.parts.append(ship)
        return ship

    def thread(self, name, a, b, colour="#FFD9A0", lift=0.05, width=0.0011, strength=2.4):
        """A warm link from a to b that can draw itself and stay (video 20 at 4:14 to 4:25: links that grow from
        regional to ocean-crossing as the view widens). Returns a Filament: thread.frame(head)."""
        way = self.route(a, b, lift)
        line = Filament(name, [way(u) for u in np.linspace(0, 1, 90)], colour, width=width * self.r, strength=strength)
        line.ob.parent = self.root
        return line

    def pillar(self, name, lon, lat, height=0.22, colour="#FFE9C4", count=22, size=0.0042, strength=8.0):
        """A thin dotted pillar of light standing on a place, with a bright tip (video 19 at 1:02).
        Returns a Dotted: pillar.frame(amount) returns its tip in the globe's own space (see world)."""
        post = Dotted(name, [self.place(lon, lat, h) for h in np.linspace(0.004, height, 24)], colour, count=count,
                      size=size * self.r, strength=strength)
        post.lights.ob.parent = self.root
        return post

    # ---- every frame
    def frame(self, t, cam, sun_at=40.0, peek=0.6, turn=0.0, level=1.0, sparkle=1.0, daylight=3.0, night=0.16):
        self._pose(turn)
        self.cloud_clock.default_value = 0.012 * t                         # the weather moves, very slowly
        twinkle = 0.62 + 0.38 * np.sin(self.spark_rate * t + self.spark_phase)
        self.sparkle.colour(self.spark_col, sparkle * level * self.spark_base * twinkle)
        self.sock["level"].default_value = self.rim_strength * level
        m = cam.matrix_world
        eye, centre = m.translation.copy(), self.matrix.translation.copy()
        axis = centre - eye
        far = axis.length
        axis.normalize()
        right, up = m.to_3x3() @ Vector((1, 0, 0)), m.to_3x3() @ Vector((0, 1, 0))
        a = math.radians(sun_at)
        out = math.cos(a) * right + math.sin(a) * up
        out = (out - out.dot(axis) * axis).normalized()                    # the way across the picture to the sun
        self.edge = centre + out * self.r                                  # the place on the globe's edge where it stands
        edge = math.asin(min(0.999, self.r / far))                         # the globe's edge, as an angle from its centre
        disc = self.sun_size * edge                                        # the sun's own radius, as an angle
        angle = edge + (2 * peek - 1) * disc
        line = math.cos(angle) * axis + math.sin(angle) * out              # the line of sight to the sun's centre
        away = far * 5.0
        sun_p = eye + line * away
        size = away * math.tan(disc)
        shown = ss(0.0, 0.25, peek)
        self.sun.place([sun_p], [size * 1.15])                             # a small hot heart that melts into its glow
        self.sun.colour(self.sun_col, np.array([1.0]))
        self.halo.location = sun_p + line * size * 0.5
        self.halo.rotation_euler = (-line).to_track_quat("-Y", "Z").to_euler()
        self.halo.scale = (size * 16, 1, size * 16)
        self.halo_power.default_value = 0.8 * level * shown
        if self.glint is not None:
            near_p = eye + line * max(0.2, far - self.r * 1.5)
            self.glint.sizes[:] = (far - self.r * 1.5) * math.tan(disc) * 5.5 * (0.6 + 0.4 * shown)
            self.glint.face(cam, [near_p])
            self.glint.gain(np.array([0.5 * level * shown]))
        to_sun = (sun_p - centre).normalized()
        for socket, value in zip(self.sun_way.inputs, to_sun):
            socket.default_value = value
        self.day.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()
        self.day.data.energy = daylight * level
        self.night.rotation_euler = (eye - centre).normalized().to_track_quat("Z", "Y").to_euler()
        self.night.data.energy = night * level
        for socket, value in zip(self.sock["sun"].inputs, to_sun):
            socket.default_value = value
        for socket, value in zip(self.sock["eye_sun"].inputs, line):
            socket.default_value = value
        self.sock["shown"].default_value = shown
        return sun_p


class Voyage:
    """One light crossing the Earth (made by Earth.voyage). frame(t, t0, seconds, gain) moves it and returns
    where its head is in the scene, for a glint. Before t0 and after it has arrived nothing shows."""

    def __init__(self, earth, name, way, colour, head, trail, wake, seed, strands=8, band=0.02):
        self.earth, self.way, self.trail = earth, way, trail
        r = earth.r
        # behind the head, fine parallel strands: unbroken lines of light side by side, that thin toward the tail
        # (video 19 at 1:50 to 2:45: a head, five to ten strands, then the broad soft wake)
        rng = np.random.default_rng(seed + 40)
        self.n_strand, self.seg = strands, 46
        if strands:
            self.lane = np.sort(rng.uniform(-1, 1, strands)) * band * r
            self.lane_len = rng.uniform(0.55, 1.0, strands)              # each strand its own length
            self.lane_gain = rng.uniform(0.45, 1.0, strands)
            self.lines = Lights(name + " strands", np.zeros((strands * self.seg, 3)), 0.0011 * r, strength=9.0)
            self.lines.ob.parent = earth.root
            self.line_col = rgb(colour)
        self.comet = Comet(name, lambda u: Vector(way(u)), colour, head=head * r, tail=70, seconds=trail,
                           spread=0.007 * r, strength=14.0, seed=seed)
        self.comet.lights.ob.parent = earth.root
        self.wake = None
        if wake:
            self.wake = Comet(name + " wake", lambda u: Vector(way(u)), colour, head=head * r * 2.2, tail=34,
                              seconds=trail * 1.6, spread=0.026 * r, strength=0.8, seed=seed + 1, soft=3.5)
            self.wake.lights.ob.parent = earth.root

    def frame(self, t, t0, seconds, gain=1.0, widen=1.0):
        u = (t - t0) / seconds
        g = gain * ss(0.0, 0.06, u) * (1 - ss(1.0, 1.0 + self.trail, u))
        head = self.comet.frame(u, gain=g, widen=widen)
        if self.wake:
            self.wake.frame(u - 0.02, gain=g, widen=widen * 1.6)
        if self.n_strand:
            self.lines.ob.hide_render = g <= 0.001
            if g > 0.001:
                k = np.arange(self.seg + 1) / self.seg                    # 0 at the head, 1 at each strand's end
                pos, pull, gains = [], [], []
                for lane, far, lg in zip(self.lane, self.lane_len, self.lane_gain):
                    back = self.trail * 2.6 * far
                    us = np.clip(u - k * back, 0.0, 1.0)
                    centre = np.array([self.way(float(x)) for x in us])
                    along = np.gradient(centre, axis=0)
                    along /= np.maximum(1e-12, np.linalg.norm(along, axis=1))[:, None]
                    up = centre / np.linalg.norm(centre, axis=1)[:, None]
                    across = np.cross(along, up)
                    line = centre + across * (lane * widen * (0.35 + 0.65 * k ** 0.5))[:, None]   # they fan a little behind
                    pos.append(0.5 * (line[:-1] + line[1:]))
                    pull.append(0.5 * (line[1:] - line[:-1]))
                    live = (us[:-1] > 0.0005) & (us[1:] < 0.9995)
                    gains.append(lg * (1 - k[:-1]) ** 1.6 * live)
                self.lines.place(np.vstack(pos), stretch=np.vstack(pull))
                self.lines.colour(self.line_col, g * 0.6 * np.concatenate(gains))
        return self.earth.world(head)


# ------------------------------------------------------------------------------------------------ still water
def water(name, size=40.0, colour="#040814", ripple=1.0, fine=22.0, broad=2.6, rough=0.035, mirror=0.4, speed=0.3,
          long=(1.0, 1.0)):
    """Still dark water whose fine ripple stretches a warm light into a broken path (video 24 at 4:38 to 4:49,
    one amber lamp and then a whole row reflected along water; video 01 at 0:27). The water is one flat sheet;
    its ripple is in how it turns the light, at two sizes, and it changes shape slowly with the clock.
    Returns (object, sockets): sockets["ripple"] from 0 (glass: each light is mirrored whole) to 1 (each light is
    drawn out into a long broken path), and sockets["clock"] (give it the song time each frame).
    long stretches the ripples along x and y (2.0 is twice as long that way)."""
    mat, nodes, join, out = _clear(name)
    coord = nodes.new("ShaderNodeTexCoord")
    shape = nodes.new("ShaderNodeMapping")
    shape.inputs["Scale"].default_value = (1.0 / long[0], 1.0 / long[1], 1.0)
    join(coord.outputs["Object"], shape.inputs["Vector"])
    clock = nodes.new("ShaderNodeValue")
    clock.outputs[0].default_value = 0.0
    heights = []
    for scale, pace, detail, share in ((fine * 2.2, 2.2, 2.0, 0.3), (fine, 1.7, 2.0, 0.5), (fine * 0.37, 1.0, 1.0, 0.55),
                                       (broad, 0.45, 1.0, 0.75)):
        tex = nodes.new("ShaderNodeTexNoise")
        tex.noise_dimensions = "4D"
        tex.inputs["Scale"].default_value = scale
        tex.inputs["Detail"].default_value = detail
        join(shape.outputs[0], tex.inputs["Vector"])
        join(_calc(nodes, join, "MULTIPLY", clock.outputs[0], speed * pace), tex.inputs["W"])
        heights.append(_calc(nodes, join, "MULTIPLY", tex.outputs["Fac"], share / scale * 6.0))
    height = heights[0]
    for more in heights[1:]:
        height = _calc(nodes, join, "ADD", height, more)
    amount = nodes.new("ShaderNodeValue")
    amount.outputs[0].default_value = ripple
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    join(_calc(nodes, join, "MULTIPLY", amount.outputs[0], 0.05), bump.inputs["Distance"])
    join(height, bump.inputs["Height"])
    body = nodes.new("ShaderNodeBsdfPrincipled")                       # the dark of the water itself
    body.inputs["Base Color"].default_value = (*rgb(colour), 1)
    body.inputs["Roughness"].default_value = 0.6
    body.inputs["Specular IOR Level"].default_value = 0.0
    glass = nodes.new("ShaderNodeBsdfPrincipled")                      # what it mirrors
    glass.inputs["Base Color"].default_value = (0.86, 0.92, 1.0, 1)
    glass.inputs["Metallic"].default_value = 1.0
    glass.inputs["Roughness"].default_value = rough
    for shader in (body, glass):
        join(bump.outputs[0], shader.inputs["Normal"])
    glance = nodes.new("ShaderNodeFresnel")                            # more of a mirror the lower you look along it
    glance.inputs["IOR"].default_value = 1.33
    join(bump.outputs[0], glance.inputs["Normal"])
    share = _calc(nodes, join, "MULTIPLY_ADD", glance.outputs[0], 1.0 - mirror, mirror)
    mix = nodes.new("ShaderNodeMixShader")
    join(share, mix.inputs[0])
    join(body.outputs[0], mix.inputs[1])
    join(glass.outputs[0], mix.inputs[2])
    join(mix.outputs[0], out.inputs["Surface"])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)], [], [(0, 1, 2, 3)])
    mesh.materials.append(mat)
    return link(bpy.data.objects.new(name, mesh)), dict(ripple=amount.outputs[0], clock=clock.outputs[0])


# ------------------------------------------------------------------------------------------------ crafted things
# Anthony, 2026-12-04, on the paper lanterns afloat (proof `lamps`): "that quality is SO good", "Make ALL the models
# and effectrs to that quality and fidelity"; and on flat hearts, flat glowing type and plain dots: "these are what i
# mean by cheap". So the hero things are built the way a maker would build them, part by part, with a light inside.
def _heart_body(dirs, deep=1.0):
    """How far the round heart reaches from its middle along each direction (the classic heart-shaped solid)."""
    lo, hi = np.full(len(dirs), 0.02), np.full(len(dirs), 2.6)
    for _ in range(42):
        mid = (lo + hi) / 2
        x, y, z = (dirs * mid[:, None]).T
        y = y / deep
        inside = (x * x + 2.25 * y * y + z * z - 1) ** 3 - x * x * z ** 3 - 0.1125 * y * y * z ** 3 < 0
        lo, hi = np.where(inside, mid, lo), np.where(inside, hi, mid)
    return (lo + hi) / 2


def lantern_heart(name, size=0.3, colour="#F0705A", depth=1.0, ribs=15, watts=4.0, flame="#FFC98C", gilt="#E9B566",
                  tassel="#C83C52", thread=3.0, deep=None, through=0.8, wires=6):
    """A heart-shaped paper lantern, in the round, made the way a real one is: dyed paper (deeper toward the tip,
    with the cloudy unevenness of handmade paper) stretched over fine hoops that show as soft lines where they
    shade the light, the paper swelling a little between them; slender gold wires from the top to the tip; a gold
    cap, a bead and a silk tassel; a fine thread to hang it by; and a flame inside that lights the paper from
    within, brightest where it is nearest.
    depth: how full it is front to back (1 is the natural heart). ribs: how many hoops. deep: the colour at the
    tip (darker and richer than colour if not given).
    Returns dict(root, shell, flame, parts, shine): move and turn root; give shell to fx.Rays as a blocker;
    shine(watts) sets how strongly it burns, frame by frame, from the song's arc."""
    import colorsys
    k_size = size / 0.3
    s = 0.825 * size                                                  # as wide as paper_heart of the same size
    lift = -0.1 * s - 0.05 * size
    m, rings = 96, 72
    ph = np.pi * np.arange(1, rings) / rings
    th = math.tau * np.arange(m) / m
    dirs = np.stack([np.outer(np.sin(ph), np.cos(th)), np.outer(np.sin(ph), np.sin(th)),
                     np.outer(np.cos(ph), np.ones(m))], axis=2).reshape(-1, 3)
    body = dirs * _heart_body(dirs, depth)[:, None]
    pts = np.vstack([body, [[0, 0, 1.0], [0, 0, -1.0]]]) * s + [0, 0, lift]
    top, tip = len(body), len(body) + 1
    faces = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m)
             for i in range(rings - 2) for j in range(m)]
    faces += [(top, j, (j + 1) % m) for j in range(m)]
    faces += [(tip, (rings - 2) * m + (j + 1) % m, (rings - 2) * m + j) for j in range(m)]
    mesh = bpy.data.meshes.new(name + " paper")
    mesh.from_pydata([tuple(p) for p in pts], [], faces)
    _face_out(mesh)
    for p in mesh.polygons:
        p.use_smooth = True
    top_z, low_z = float(pts[top][2]), float(pts[tip][2])
    high_z = float(pts[:, 2].max())
    gap = (high_z - low_z) / (ribs + 1)
    # the paper
    if deep is None:
        h, sat, v = colorsys.rgb_to_hsv(*[int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)])
        deep = "#%02X%02X%02X" % tuple(int(255 * c) for c in colorsys.hsv_to_rgb((h - 0.025) % 1, min(1, sat * 1.25), v * 0.72))
    mat = paper(name + " paper", colour, glow=0.012, rough=0.72, through=through, fibre=0.55)
    nodes, join = mat.node_tree.nodes, mat.node_tree.links.new
    front = nodes["Principled BSDF"]
    back = next(n for n in nodes if n.type == "BSDF_TRANSLUCENT")
    blend = next(n for n in nodes if n.type == "MIX_SHADER")
    grain = next(n for n in nodes if n.type == "BUMP")
    coord = nodes.new("ShaderNodeTexCoord")
    part = nodes.new("ShaderNodeSeparateXYZ")
    join(coord.outputs["Object"], part.inputs[0])
    up = nodes.new("ShaderNodeMapRange")                              # the dye: deeper toward the tip
    up.inputs["From Min"].default_value, up.inputs["From Max"].default_value = low_z, low_z + 0.75 * (high_z - low_z)
    join(part.outputs["Z"], up.inputs["Value"])
    dye = nodes.new("ShaderNodeMix")
    dye.data_type = "RGBA"
    dye.inputs[6].default_value, dye.inputs[7].default_value = (*rgb(deep), 1), (*rgb(colour), 1)
    join(up.outputs[0], dye.inputs[0])
    for socket in (front.inputs["Emission Color"], back.inputs["Color"]):
        join(dye.outputs[2], socket)
    side = nodes.new("ShaderNodeNewGeometry")                         # the inside of the paper takes most of the light it
    inner = nodes.new("ShaderNodeMix")                                # is given, so the glow is strongest by the flame
    inner.data_type = "RGBA"                                          # and deepens toward the edges
    inner.inputs[7].default_value = (*(0.22 * rgb(deep)), 1)
    join(side.outputs["Backfacing"], inner.inputs[0])
    join(dye.outputs[2], inner.inputs[6])
    join(inner.outputs[2], front.inputs["Base Color"])
    cloud = nodes.new("ShaderNodeTexNoise")                           # handmade paper is thicker in some places
    cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value = 11.0 / k_size, 4.0
    join(coord.outputs["Object"], cloud.inputs["Vector"])
    thin = nodes.new("ShaderNodeMapRange")
    thin.inputs["From Min"].default_value, thin.inputs["From Max"].default_value = 0.3, 0.7
    thin.inputs["To Min"].default_value, thin.inputs["To Max"].default_value = max(0.0, through - 0.2), min(1.0, through + 0.1)
    join(cloud.outputs["Fac"], thin.inputs["Value"])
    join(thin.outputs[0], blend.inputs[0])
    wave = nodes.new("ShaderNodeMath")                                # the paper swells between one hoop and the next
    wave.operation = "MULTIPLY_ADD"
    wave.inputs[1].default_value, wave.inputs[2].default_value = math.pi / gap, -math.pi * low_z / gap
    join(part.outputs["Z"], wave.inputs[0])
    sine = nodes.new("ShaderNodeMath")
    sine.operation = "SINE"
    join(wave.outputs[0], sine.inputs[0])
    swell = nodes.new("ShaderNodeMath")
    swell.operation = "ABSOLUTE"
    join(sine.outputs[0], swell.inputs[0])
    soft = nodes.new("ShaderNodeMath")
    soft.operation = "POWER"
    soft.inputs[1].default_value = 0.6
    join(swell.outputs[0], soft.inputs[0])
    pleat = nodes.new("ShaderNodeBump")
    pleat.inputs["Strength"].default_value, pleat.inputs["Distance"].default_value = 0.5, 0.004 * k_size
    join(soft.outputs[0], pleat.inputs["Height"])
    join(grain.outputs[0], pleat.inputs["Normal"])
    join(pleat.outputs[0], front.inputs["Normal"])
    join(pleat.outputs[0], back.inputs["Normal"])
    # the flame seen through the paper: a soft bright heart of light where you look through the paper toward it,
    # which moves over the paper as the lantern turns or the camera passes
    flame_at = (0.0, 0.0, lift + 0.1 * s)
    to_flame = _vec(nodes, join, "SUBTRACT", flame_at, coord.outputs["Object"]).outputs[0]
    far = _vec(nodes, join, "LENGTH", to_flame).outputs["Value"]
    aim = _vec(nodes, join, "NORMALIZE", to_flame).outputs[0]
    eye = nodes.new("ShaderNodeVectorTransform")
    eye.vector_type, eye.convert_from, eye.convert_to = "VECTOR", "WORLD", "OBJECT"
    join(side.outputs["Incoming"], eye.inputs[0])
    eye_n = _vec(nodes, join, "NORMALIZE", eye.outputs[0]).outputs[0]
    facing = _vec(nodes, join, "DOT_PRODUCT", aim, eye_n).outputs["Value"]
    through_it = _calc(nodes, join, "MAXIMUM", _calc(nodes, join, "MULTIPLY", facing, -1.0), 0.0)
    near_it = _calc(nodes, join, "POWER", _calc(nodes, join, "DIVIDE", 0.5 * s, far), 2.0)
    spot = _calc(nodes, join, "ADD", _calc(nodes, join, "POWER", through_it, 11.0),
                 _calc(nodes, join, "MULTIPLY", _calc(nodes, join, "POWER", through_it, 3.0), 0.22))
    core = nodes.new("ShaderNodeValue")
    core.outputs[0].default_value = 0.0
    seen = _calc(nodes, join, "MULTIPLY", _calc(nodes, join, "MULTIPLY", spot, near_it), core.outputs[0])
    seen = _calc(nodes, join, "MULTIPLY", seen, thin.outputs[0])
    hot = nodes.new("ShaderNodeEmission")
    hot.inputs["Color"].default_value = (*rgb(flame), 1)
    join(seen, hot.inputs["Strength"])
    both = nodes.new("ShaderNodeAddShader")
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    join(blend.outputs[0], both.inputs[0])
    join(hot.outputs[0], both.inputs[1])
    join(both.outputs[0], out.inputs["Surface"])
    mesh.materials.append(mat)
    root = link(bpy.data.objects.new(name, None))
    shell = link(bpy.data.objects.new(name + " paper", mesh))
    # the hoops: fine cane just inside the paper, level, as a paper lantern is wound
    cane = bpy.data.curves.new(name + " hoops", "CURVE")
    cane.dimensions, cane.bevel_depth, cane.bevel_resolution = "3D", 0.0010 * k_size, 1
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for k in range(1, ribs + 1):
        z = low_z + k * gap
        cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1))
        edges = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        near = {}
        for e in edges:
            a, b = e.verts
            near.setdefault(a, []).append(b)
            near.setdefault(b, []).append(a)
        seen = set()
        for start in near:
            if start in seen:
                continue
            loop, at, was = [start], start, None
            seen.add(start)
            while True:
                onward = [v for v in near[at] if v is not was and v not in seen]
                if not onward:
                    break
                was, at = at, onward[0]
                seen.add(at)
                loop.append(at)
            if len(loop) < 6:
                continue
            sp = cane.splines.new("POLY")
            sp.points.add(len(loop) - 1)
            for q, v in zip(sp.points, loop):
                inward = v.co - v.normal * 0.0022 * k_size
                q.co = (inward.x, inward.y, z, 1)
            sp.use_cyclic_u = True
    bm.free()
    cane.materials.append(paper(name + " hoops", "#6B4A32", rough=0.6))
    hoops = link(bpy.data.objects.new(name + " hoops", cane))
    # gold wires from the top to the tip, lying on the paper
    wire = bpy.data.curves.new(name + " wires", "CURVE")
    wire.dimensions, wire.bevel_depth, wire.bevel_resolution = "3D", 0.0017 * k_size, 2
    grid = pts[:top].reshape(rings - 1, m, 3)
    for w in range(wires):
        j = int(round(m * w / wires)) % m
        way = [pts[top]] + [grid[i, j] for i in range(rings - 1)] + [pts[tip]]
        sp = wire.splines.new("POLY")
        sp.points.add(len(way) - 1)
        for q, p in zip(sp.points, way):
            out = 1.0 + 0.004
            q.co = (p[0] * out, p[1] * out, lift + (p[2] - lift) * out, 1)
    wire.materials.append(gold(name + " wires", gilt, rough=0.24, glow=0.14))
    frame = link(bpy.data.objects.new(name + " wires", wire))
    # what it hangs by, and what hangs from it
    fine = bpy.data.curves.new(name + " thread", "CURVE")
    fine.dimensions, fine.bevel_depth = "3D", 0.0006 * k_size
    sp = fine.splines.new("POLY")
    sp.points.add(1)
    sp.points[0].co, sp.points[1].co = (0, 0, top_z, 1), (0, 0, top_z + thread, 1)
    fine.materials.append(paper(name + " thread", "#4A3F3A", rough=0.8))
    hang = link(bpy.data.objects.new(name + " thread", fine))
    head_z = low_z - 0.105 * size
    silk = bpy.data.curves.new(name + " tassel", "CURVE")
    silk.dimensions, silk.bevel_depth = "3D", 0.0010 * k_size
    rng = np.random.default_rng(3)
    long = 0.46 * size
    for i in range(64):                                                # fine strands, a little spread, uneven ends
        a, r = rng.uniform(0, math.tau), 0.016 * size * math.sqrt(rng.random())
        end = long * rng.uniform(0.84, 1.0)
        lean = rng.normal(0, 0.012 * size, 2)
        sp = silk.splines.new("NURBS")
        sp.points.add(4)
        for q, u in zip(sp.points, (0.0, 0.12, 0.4, 0.75, 1.0)):
            w = r * (0.55 + 1.9 * u ** 0.8)
            q.co = (w * math.cos(a) + lean[0] * u * u, w * math.sin(a) + lean[1] * u * u, head_z - end * u, 1)
        sp.use_endpoint_u, sp.order_u = True, 4
    silk.resolution_u = 6
    silk.materials.append(paper(name + " tassel", tassel, rough=0.42, fibre=0.3))
    tas = link(bpy.data.objects.new(name + " tassel", silk))
    fit = bpy.data.meshes.new(name + " fittings")
    bm = bmesh.new()

    def turned(profile, z0):                                           # a small turned piece: rings of (radius, height)
        rows = []
        for r, z in profile:
            rows.append([bm.verts.new((r * size * math.cos(a), r * size * math.sin(a), z0 + z * size))
                         for a in (math.tau * i / 20 for i in range(20))])
        for lower, upper in zip(rows, rows[1:]):
            for i in range(20):
                bm.faces.new((lower[i], lower[(i + 1) % 20], upper[(i + 1) % 20], upper[i]))
        bm.faces.new(rows[0][::-1])
        bm.faces.new(rows[-1])
    turned([(0.012, -0.03), (0.034, -0.022), (0.04, -0.008), (0.03, 0.004), (0.014, 0.012), (0.01, 0.03), (0.016, 0.036),
            (0.016, 0.044), (0.006, 0.05)], top_z)                     # the cap in the hollow, with the knob the thread ties to
    turned([(0.004, -0.02), (0.016, -0.012), (0.03, 0.012), (0.046, 0.05), (0.05, 0.062), (0.044, 0.068)], low_z)   # a cup round the tip
    turned([(0.012, -0.022), (0.02, -0.018), (0.02, 0.0), (0.014, 0.006), (0.008, 0.018)], head_z)                   # the tassel's collar
    for z, r in ((low_z - 0.045 * size, 0.027 * size), (low_z - 0.079 * size, 0.014 * size)):
        made = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        bmesh.ops.translate(bm, verts=made["verts"], vec=(0, 0, z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(fit)
    bm.free()
    for p in fit.polygons:
        p.use_smooth = True
    fit.materials.append(gold(name + " fittings", gilt, rough=0.2, glow=0.06))
    fittings = link(bpy.data.objects.new(name + " fittings", fit))
    lamp = bpy.data.lights.new(name + " flame", "POINT")
    lamp.color, lamp.shadow_soft_size = tuple(rgb(flame)), 0.02 * k_size
    fire = link(bpy.data.objects.new(name + " flame", lamp))
    fire.location = flame_at
    spill = bpy.data.lights.new(name + " light below", "POINT")       # what escapes at the bottom, on the bead and tassel
    spill.color, spill.shadow_soft_size = tuple(rgb(flame)), 0.01 * k_size
    under = link(bpy.data.objects.new(name + " light below", spill))
    under.location = (0, -0.05 * size, low_z - 0.05 * size)

    def shine(w):
        """Set how strongly the flame burns (watts): the paper, the bright heart of it and the light below follow."""
        lamp.energy, spill.energy = w, 0.012 * w * k_size ** 2
        core.outputs[0].default_value = 1.1 * w / k_size ** 2
    shine(watts)
    under.visible_glossy = False
    parts = [shell, hoops, frame, hang, tas, fittings, fire, under]
    for ob in parts:
        ob.parent = root
    return dict(root=root, shell=shell, flame=lamp, parts=parts, shine=shine)


class Letters:
    """Lettering as a made thing: each letter stands in the scene with real depth, a lit cream face that reads in
    the dark (W4: a solid middle) and sides of gold leaf that catch the scene's lights, so it is mirrored in water
    or lacquer and passes in front of and behind other things as the camera moves. The letters arrive one after
    another, rising with one soft overshoot (out of the water, if they stand on water), and sink away the same way.

        words = fx.Letters("phrase", "Thank you.", font, 0.5, (0, -1, 0.36))
        words.frame(t, t0, leave=t1)          # every frame
        words.front                            # how far the faces stand in front of loc (place flecks just beyond)

    Use fx.Line where a word must write itself on with its expression's colour; use this where a word should be
    an object in the world."""

    def __init__(self, name, body, font, size, loc, face="#FFF1DC", rim="#E9B566", depth=0.2, glow=1.5, spacing=1.0,
                 rot=(math.pi / 2, 0, 0)):
        from mathutils import Euler, Matrix
        cu = bpy.data.curves.new(name + " type", "FONT")
        cu.body = body
        cu.font = bpy.data.fonts.load(str(font), check_existing=True)
        cu.size, cu.space_character = size, spacing
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        cu.extrude, cu.bevel_depth, cu.bevel_resolution = depth * size * 0.5, 0.012 * size, 2
        tmp = link(bpy.data.objects.new(name + " type", cu))
        bpy.context.view_layer.update()
        mesh = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(tmp)
        bpy.data.curves.remove(cu)
        self.front = depth * size * 0.5 + 0.012 * size
        v = np.empty(len(mesh.vertices) * 3)
        mesh.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        # which letter each point belongs to: joined pieces, and pieces that stand over one another (the dot of an i)
        group = np.arange(len(v))

        def find(i):
            while group[i] != i:
                group[i] = group[group[i]]
                i = group[i]
            return i
        for e in mesh.edges:
            a, b = find(e.vertices[0]), find(e.vertices[1])
            if a != b:
                group[b] = a
        piece = np.array([find(i) for i in range(len(v))])
        spans = sorted(((v[piece == g, 0].min(), v[piece == g, 0].max(), g) for g in np.unique(piece)))
        glyphs = []
        for lo, hi, g in spans:
            if glyphs and min(hi, glyphs[-1][1]) - lo > 0.5 * min(hi - lo, glyphs[-1][1] - glyphs[-1][0]):
                glyphs[-1][1] = max(hi, glyphs[-1][1])
                glyphs[-1][2].append(g)
            else:
                glyphs.append([lo, hi, [g]])
        face_mat, nodes, join, out = _clear(name + " face")
        lit = nodes.new("ShaderNodeBsdfPrincipled")
        lit.inputs["Base Color"].default_value = (*rgb(face), 1)
        lit.inputs["Roughness"].default_value = 0.55
        lit.inputs["Emission Color"].default_value = (*rgb(face), 1)
        info = nodes.new("ShaderNodeObjectInfo")                       # each letter's own brightness
        join(_calc(nodes, join, "MULTIPLY", _vec(nodes, join, "LENGTH", info.outputs["Color"]).outputs["Value"],
                   glow / math.sqrt(3)), lit.inputs["Emission Strength"])
        join(lit.outputs[0], out.inputs["Surface"])
        side_mat = gold(name + " sides", rim, rough=0.28, glow=0.1)
        world = Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4()
        self.root = link(bpy.data.objects.new(name, None))
        self.items, self.height = [], float(v[:, 1].max() - v[:, 1].min())
        self.mids, self.up = [], Euler(rot).to_matrix() @ Vector((0.0, 1.0, 0.0))
        normals = [p.normal.z for p in mesh.polygons]
        for lo, hi, members in glyphs:
            mine = np.isin(piece, members)
            ids = np.nonzero(mine)[0]
            remap = {int(i): k for k, i in enumerate(ids)}
            base = Vector(((lo + hi) / 2, float(v[:, 1].min()), 0.0))
            polys = [p for p in mesh.polygons if mine[p.vertices[0]]]
            m = bpy.data.meshes.new(name + " letter")
            m.from_pydata([tuple(Vector(v[i]) - base) for i in ids], [], [[remap[i] for i in p.vertices] for p in polys])
            m.materials.append(face_mat)
            m.materials.append(side_mat)
            for q, p in zip(m.polygons, polys):
                front = normals[p.index] > 0.92
                q.material_index, q.use_smooth = (0 if front else 1), not front and abs(normals[p.index]) < 0.92
            ob = link(bpy.data.objects.new(name + " letter", m))
            ob.parent = self.root
            ob.rotation_euler = rot
            ob.color = (1, 1, 1, 1)
            self.items.append((ob, world @ base))
            self.mids.append(float((v[mine, 1].min() + v[mine, 1].max()) / 2 - base.y))   # its own middle, above its foot
        bpy.data.meshes.remove(mesh)
        self.frame(0.0, 1e9)

    def frame(self, t, t0, leave=None, seconds=0.9, each=0.05, gain=1.0, away=0.8, in_place=False):
        """Arrives from t0, letter after letter (each: the gap between them); sinks away from `leave`.
        in_place=True: each letter opens out from its own middle where it stands, and closes again, instead of
        rising and sinking (for letters under glitter: a rising or sinking letter would show as a second word
        below the first)."""
        lift = self.height * 1.15
        for i, (ob, home) in enumerate(self.items):
            u = (t - t0 - i * each) / seconds
            v = 0.0 if leave is None else min(max((t - leave - i * each * 0.5) / away, 0.0), 1.0)
            ob.hide_render = u <= 0.0 or v >= 1.0
            if in_place:
                size = max(settle(u, 0.9) * (1.0 - ss(0.0, 1.0, v)), 1e-3)
                ob.scale = (1.0 - 0.12 * (1.0 - size), size, size)      # its own up is the second axis; it thins too
                ob.location = home + self.up * (self.mids[i] * (1.0 - size))
            else:
                up = settle(u, 0.9) - v * v
                ob.scale = (1.0, 1.0, 1.0)
                ob.location = home + Vector((0, 0, -lift * (1 - up)))
            g = gain * ss(0.0, 0.45, u) * (1 - ss(0.3, 1.0, v))
            ob.color = (g, g, g, 1)


class Streamers:
    """Paper and foil streamers: long narrow ribbons thrown on a downbeat that unspool behind their leading end,
    curl into loose spirals as the air slows them, twist so both faces catch the light, and come down slowly
    (the long curling ribbons among a throw of confetti; concert bible, sections 3 and 6). Each has its own
    heading, length, curl and pace. Use a few with fx.Confetti: the small pieces fill the air, these draw the
    big lines through it.

        ribbons = fx.Streamers("ribbons", NINE)
        ribbons.release(t, t0, origin, direction=(0.4, 0, 1), floor=0.0)     # every frame
    """

    def __init__(self, name, palette, count=34, length=1.15, width=0.019, foil=0.4,
                 foil_colours=("#F2C46A", "#F5E2B8", "#F2A58C"), glow=0.2, steps=46, seed=17):
        rng = np.random.default_rng(seed)
        self.n, self.steps = count, steps
        per = (steps + 1) * 2
        faces = [(i * per + 2 * s, i * per + 2 * s + 1, i * per + 2 * s + 3, i * per + 2 * s + 2)
                 for i in range(count) for s in range(steps)]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(0.0, 0.0, 0.0)] * (count * per), [], faces)
        mesh.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
        cols = np.array([rgb(palette[i % len(palette)]) for i in rng.permutation(count)])
        metal = rng.random(count) < foil
        leaves = np.array([rgb(c) for c in foil_colours])
        cols[metal] = leaves[rng.integers(0, len(leaves), int(metal.sum()))]
        tint = np.ones((count, per, 4))
        tint[:, :, :3] = cols[:, None, :]
        tint[:, :, 3] = np.where(metal, 0.0, 1.0)[:, None]
        mesh.color_attributes["tint"].data.foreach_set("color", tint.ravel())
        mesh.materials.append(confetti_material(name, glow))
        for p in mesh.polygons:
            p.use_smooth = True
        self.ob = link(bpy.data.objects.new(name, mesh))
        self.ob.hide_render = True
        self.span = length * rng.uniform(0.55, 1.2, count)               # seconds of its flight each ribbon covers
        self.width = width * rng.uniform(0.7, 1.35, count)
        self.aim, self.start = rng.random(count), rng.random(count)
        self.coil = rng.uniform(0.03, 0.11, count)                       # how wide its spiral is (metres)
        self.turns = rng.uniform(0.8, 2.6, count) * math.tau             # a ribbon makes a few slow turns, not a spring's
        self.spin = rng.uniform(1.2, 3.4, count) * rng.choice((-1, 1), count)
        self.twist = rng.uniform(1.0, 3.5, count) * math.tau
        self.phase = rng.random(count) * math.tau
        self.sink = rng.uniform(0.8, 1.25, count)
        self.s = np.linspace(0.0, 1.0, steps + 1)
        self._thrown = None

    def release(self, t, t0, origin, direction=(0.0, 0.0, 1.0), spread=26.0, speed=4.6, drag=1.9, fall=0.5, over=0.3,
                floor=None, gain=1.0):
        key = (t0, tuple(origin), tuple(direction), spread, speed)
        if self._thrown is None or self._thrown[0] != key:
            rng = np.random.default_rng(3 + int(abs(t0) * 1000) % 100000)
            way = _cone(rng, self.n, direction, spread)
            side = np.cross(way, (0.0, 0.0, 1.0)) + 1e-6
            side /= np.linalg.norm(side, axis=1)[:, None]
            self._thrown = (key, way * (speed * (0.5 + 0.5 * self.aim))[:, None], side, np.cross(way, side))
        _, v0, e1, e2 = self._thrown
        self.ob.hide_render = t < t0 or gain <= 0.001
        if self.ob.hide_render:
            return
        head = t - (t0 + over * self.start)
        tau = np.maximum(head[:, None] - self.s[None, :] * self.span[:, None], 0.0)      # the tail is where the head was
        reach = (1 - np.exp(-drag * tau)) / drag
        loose = 1 - np.exp(-drag * tau)
        mid = np.asarray(origin, float) + v0[:, None, :] * reach[:, :, None]
        mid[:, :, 2] -= (fall * self.sink)[:, None] * (tau - reach)
        turn = self.phase[:, None] + self.turns[:, None] * self.s[None, :] + self.spin[:, None] * t
        mid += (self.coil[:, None] * loose)[:, :, None] * (np.cos(turn)[:, :, None] * e1[:, None, :]
                                                            + np.sin(turn)[:, :, None] * e2[:, None, :])
        roll = self.twist[:, None] * self.s[None, :] + 1.7 * self.spin[:, None] * t
        across = np.cos(roll)[:, :, None] * e1[:, None, :] + np.sin(roll)[:, :, None] * e2[:, None, :]
        across *= (0.5 * self.width[:, None] * np.sin(math.pi * np.clip(self.s * 0.94 + 0.03, 0, 1))[None, :] ** 0.35)[:, :, None]
        if floor is not None:
            mid[:, :, 2] = np.maximum(mid[:, :, 2], floor + 0.003)
        pts = np.stack([mid - across, mid + across], axis=2)             # (ribbon, step, edge, xyz)
        self.ob.data.vertices.foreach_set("co", pts.ravel())
        self.ob.data.update()
