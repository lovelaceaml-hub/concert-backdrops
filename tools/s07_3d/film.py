"""Song 7 in Blender, the whole film: "Where love reaches, no one is alone" (3D design, 2026-12-02).

Builds the 3D world once (tools/s07_3d/scene.py helpers) and sets every moving part from the recording time t, so
any frame can be rendered alone and the cloud parts join cleanly. Timing comes from the measured music
(tools/s07_rich/timing.json, react.json; numbers only, no lyrics). Design: project-docs/concert-bible/songs/s07.md.

    blender -b --factory-startup -P tools/s07_3d/film.py -- --range 3200 3260 --outdir out/frames [--res 1080]

Writes out/frames/fNNNNN.png for frames [a, b) at 60 fps. Frames from 235 s on are left to the shared bookends
(encode_part.py composes the title card, corner logo and Earth ending over these frames).
"""
import bisect
import math
import os
import random
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "s07_rich"))
import scene as S                                   # noqa: E402
from music_react_s07 import React                   # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


FPS = 60
RES = int(arg("--res", "1080"))
SAMPLES = int(arg("--samples", "8"))
OUTDIR = arg("--outdir", "out/frames")
R = React()

# measured times (seconds in the recording)
FILL, V1, LIFT1, CARE, V2, LIFT2, HUSH, V3 = 13.68, 25.10, 53.33, 65.72, 83.90, 112.23, 136.60, 147.18
LIFT3, WORLD, PEAK, LASTLINE, BK_WORLD = 174.70, 191.92, 209.23, 223.90, 234.5
LAST_3D = BK_WORLD + 0.5                       # after this the shared Earth ending fills the frame
COLS = [S.GREETING, S.CONSIDERATION, S.RESPECT, S.CONCESSION]


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ease(t, a, b):
    return smooth((t - a) / (b - a))


def bez(a, m1, m2, b, u):
    return (1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * m1 + 3 * (1 - u) * u * u * m2 + u ** 3 * b


# ------------------------------------------------------------------------------------------------ camera
# (time, position, aim, lens, f-stop): a continuous flight; Catmull-Rom between keys plus a slow drift
CAM = [
    (0.0, (-24, -34, 15), (-7, 3, 3), 35, 8),
    (13.7, (-18, -20, 9), (-7, 2, 2.4), 38, 5.6),
    (25.1, (-15.5, -12.5, 2.6), (-6.5, 1, 0.9), 40, 2.8),
    (40.0, (-2.0, -12.0, 2.4), (-7, 1, 0.9), 40, 2.8),
    (53.3, (-1.5, -10.0, 6.0), (-4, 6, 2.6), 36, 4),
    (61.0, (6, -6, 10), (1, 18, 3), 32, 5.6),
    (67.0, (8, 6, 12), (14, 36, 4), 34, 5.6),
    (76.0, (5, 12, 12), (14, 36, 3.5), 38, 5.6),
    (86.0, (4, 16, 15), (6, 50, 3), 32, 8),
    (100.0, (2, 24, 18), (0, 90, 3), 28, 8),
    (112.2, (0, 28, 19), (0, 96, 4), 28, 8),
    (125.0, (-10, 36, 21), (2, 100, 4), 28, 8),
    (136.6, (-14, 40, 22), (0, 104, 6), 28, 8),
    (147.2, (-12, 12, 18), (2, 44, 5), 30, 8),
    (161.0, (-4, -6, 15), (2, 38, 5), 32, 5.6),
    (174.7, (0, -14, 14), (2, 40, 4), 32, 5.6),
    (184.0, (2, -16, 18), (2, 60, 4), 30, 8),
    (191.9, (0, -20, 26), (0, 90, 4), 28, 11),
    (209.2, (0, -28, 40), (0, 140, 6), 25, 16),
    (224.0, (0, -30, 48), (0, 160, 8), 24, 16),
    (236.0, (0, -40, 68), (0, 180, 0), 24, 16),
]
CT = [k[0] for k in CAM]


def _cr(p0, p1, p2, p3, u):
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def camera_at(t):
    t = min(max(t, CT[0]), CT[-1])
    i = max(0, min(len(CAM) - 2, bisect.bisect_right(CT, t) - 1))
    u = smooth((t - CT[i]) / (CT[i + 1] - CT[i])) * 0.35 + 0.65 * (t - CT[i]) / (CT[i + 1] - CT[i])
    g = lambda j, k: Vector(CAM[max(0, min(len(CAM) - 1, j))][k])  # noqa: E731
    pos = _cr(g(i - 1, 1), g(i, 1), g(i + 1, 1), g(i + 2, 1), u)
    aim = _cr(g(i - 1, 2), g(i, 2), g(i + 1, 2), g(i + 2, 2), u)
    lens = CAM[i][3] + (CAM[i + 1][3] - CAM[i][3]) * u
    fs = CAM[i][4] + (CAM[i + 1][4] - CAM[i][4]) * u
    # always moving: a slow breathing drift, a touch more with the music's loudness
    lo = R.env_smooth("loudness", t, 1.0) if t < R.duration else 0.0
    pos = pos + Vector((0.35 * math.sin(t * 0.21), 0.25 * math.sin(t * 0.17 + 1), 0.2 * math.sin(t * 0.13 + 2)))
    pos.z += 0.6 * lo
    return pos, aim, lens, fs


# ------------------------------------------------------------------------------------------------ world
class Film:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = self.sc = bpy.context.scene
        sc.render.engine = "BLENDER_EEVEE"
        sc.render.resolution_x, sc.render.resolution_y = RES * 16 // 9, RES
        sc.render.fps = FPS
        sc.eevee.taa_render_samples = SAMPLES
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGB"
        sc.render.use_persistent_data = True
        sc.eevee.volumetric_samples = 32
        rnd = random.Random(7)
        self.mats = mats = S.make_mats()
        S.make_land(mats)
        pts = [(-6 + 10 * u + 3 * math.sin(u * 7), -2 + 40 * u) for u in [i / 40 for i in range(41)]]
        homes, taken = S.place_homes(mats, rnd, pts)
        S.dress(mats, rnd, taken)
        self.homes = homes
        # a warm light inside every near home (its strength follows the window)
        self.home_light = {}
        for i, (wm, pos, role) in enumerate(homes):
            if role != "far":
                bpy.ops.object.light_add(type="POINT", location=pos)
                lt = bpy.context.object
                lt.data.color = S.hexc("#ffbf70")[:3]
                lt.data.shadow_soft_size = 0.4
                lt.data.energy = 0.0
                self.home_light[i] = (lt, 60.0 if role == "hero" else 25.0)
        self.sky, self.bg, self.sun, self.haze = S.light_rig(sc)
        self.towns = self.make_towns()
        self.lit = {}                                   # home index -> time its window lights
        self.ribbons = []
        self.plan()
        self.words = [
            self.make_words(["“How are you?”"], "Greeting", S.GREETING, LIFT1 + 0.3, 61.6, 22),
            self.make_words(["“Can I give you a hand", "with anything?”"], "Consideration", S.CONSIDERATION,
                            CARE + 0.3, 74.6, 22),
            self.make_words(["“I’d love to hear more", "about your thoughts.”"], "Respect", S.RESPECT,
                            LIFT2 + 0.35, 121.0, 30),
            self.make_words(["“Please, after you.”"], "Concession", S.CONCESSION, LIFT3 + 0.3, 183.5, 26),
        ]
        self.petals = self.make_petals(240)
        for i, (lt, e) in self.home_light.items():          # only the warm home's light casts shadows (speed)
            lt.data.use_shadow = homes[i][2] == "hero"
        for w in self.words:
            w["light"].data.use_shadow = False
        bpy.ops.object.camera_add()
        self.cam = bpy.context.object
        sc.camera = self.cam
        self.cam.data.dof.use_dof = True
        S.bloom(sc)

    # ............................................................................................ the towns
    def make_towns(self):
        """Towns all over the land beyond the valley: clusters of small warm windows, each cluster its own
        material so it can light when the love reaches it."""
        rr = random.Random(11)
        centres = [tuple(h[1]) for h in self.homes if h[2] == "far"][::3]
        while len(centres) < 70:
            x, y = rr.uniform(-300, 300), rr.uniform(130, 520)
            if all(math.hypot(x - c[0], y - c[1]) > 22 for c in centres):
                centres.append((x, y, S.hill_height(x, y)))
        bpy.ops.mesh.primitive_cube_add(size=0.4, location=(0, 0, -80))
        proto = bpy.context.object
        towns = []
        for k, (cx, cy, cz) in enumerate(centres):
            m = S.glow(f"town {k}", "#ffc06a", 0.0)
            me = proto.data.copy()
            me.materials.clear()
            me.materials.append(m)
            obs = []
            for j in range(rr.randint(14, 34)):
                x, y = cx + rr.gauss(0, 5), cy + rr.gauss(0, 5)
                ob = bpy.data.objects.new("town window", me)
                bpy.context.collection.objects.link(ob)
                ob.location = (x, y, S.hill_height(x, y) + 0.5)
                obs.append(ob)
            towns.append(dict(c=(cx, cy, cz + 1.0), mat=m, on=None, obs=obs))
        return towns

    # ............................................................................................ the story
    def ribbon(self, a, b, col, lift, width, t0, t1, target=None, town=None):
        a, b = Vector(a), Vector(b)
        mid = (a + b) / 2 + Vector((0, 0, lift))
        m1, m2 = a + (mid - a) * 0.7, b + (mid - b) * 0.7
        cu = bpy.data.curves.new("ribbon", "CURVE")
        cu.dimensions = "3D"
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(1)
        p0, p1 = sp.bezier_points
        p0.co, p0.handle_left, p0.handle_right = a, a, m1
        p1.co, p1.handle_left, p1.handle_right = b, m2, b
        cu.bevel_depth = width
        cu.bevel_resolution = 2
        cu.resolution_u = 24
        cu.bevel_factor_mapping_end = "SPLINE"
        cu.bevel_factor_end = 0.0
        ob = bpy.data.objects.new("ribbon", cu)
        bpy.context.collection.objects.link(ob)
        m = S.glow("ribbon", col, 0.0)
        ob.data.materials.append(m)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=width * 3.0, segments=14, ring_count=8, location=a)
        head = bpy.context.object
        hm = S.glow("ribbon head", "#fff6e8", 0.0)
        head.data.materials.append(hm)
        self.ribbons.append(dict(ob=ob, cu=cu, m=m, head=head, hm=hm, pts=(a, m1, m2, b), t0=t0, t1=t1))
        if target is not None:
            self.lit[target] = min(self.lit.get(target, 1e9), t1)
        if town is not None:
            tw = self.towns[town]
            tw["on"] = min(tw["on"] or 1e9, t1)

    def plan(self):
        H = self.homes
        hero = 0
        self.lit[hero] = -10.0
        street = [i for i, h in enumerate(H) if h[2] == "street"]
        apart = [i for i, h in enumerate(H) if h[2] == "apart"][0]
        far = [i for i, h in enumerate(H) if h[2] == "far"]
        P = lambda i: H[i][1]  # noqa: E731
        # first lift: greetings pass door to door, one home per beat
        order, cur, left = [], hero, list(street)
        while left:
            nxt = min(left, key=lambda j: (Vector(P(j)) - Vector(P(cur))).length)
            order.append((cur, nxt))
            left.remove(nxt)
            cur = nxt
        beats = R.beats_from(LIFT1, len(order) + 1)
        for k, (a, b) in enumerate(order):
            self.ribbon(P(a), P(b), S.GREETING, 2.6, 0.03, beats[k], beats[k + 1], target=b)
        # consideration: three neighbours reach the home apart up the hill
        near_apart = sorted(street, key=lambda j: (Vector(P(j)) - Vector(P(apart))).length)[:3]
        bt = R.beats_from(CARE + 0.1, 6)
        for k, j in enumerate(near_apart):
            self.ribbon(P(j), P(apart), S.CONSIDERATION, 4.0, 0.035, bt[k], bt[k + 2], target=apart)
        # second lift: across the valley to the far homes and back, one per beat
        crossing = (4.0, 38.0, S.hill_height(4, 38) + 1.0)
        self.crossing = crossing
        farq = sorted(far, key=lambda j: (P(j)[1], abs(P(j)[0])))
        bt = R.beats_from(LIFT2, len(farq) + 3)
        senders = [hero] + street + [apart]
        for k, j in enumerate(farq):
            src = P(senders[k % len(senders)]) if k < 8 else P(farq[max(0, k - 6)])
            self.ribbon(src, P(j), COLS[k % 4] if k % 3 else S.RESPECT, 6.0 + 0.04 * (P(j)[1] - src[1]), 0.04,
                        bt[k], bt[k + 2], target=j)
            if k % 3 == 1:                               # an answer comes back
                self.ribbon(P(j), src, S.RESPECT, 5.0, 0.03, bt[k + 2], bt[min(k + 4, len(bt) - 1)] + 0.6)
        # verse 3 and on: town to town, the clusters light one per downbeat then on every beat
        tw = self.towns
        order_t = sorted(range(len(tw)), key=lambda k: tw[k]["c"][1] + 0.3 * abs(tw[k]["c"][0]))
        downs = R.downs_from(V3 + 2.0, 30)
        beats = R.beats_from(WORLD, 80)
        times = downs[:8] + [b for b in beats if b > downs[7]][:len(order_t) - 8]
        times = (times + [PEAK] * len(order_t))[:len(order_t)]
        for n, k in enumerate(order_t):
            c = Vector(tw[k]["c"])
            prev = [tw[j]["c"] for j in order_t[:n]] or [P(farq[-1])]
            src = min(prev, key=lambda q: (Vector(q) - c).length)
            d = (Vector(src) - c).length
            t1 = min(times[n], PEAK)
            self.ribbon(src, c, COLS[n % 4], 0.18 * d, 0.05 + 0.0012 * (src[1] + c[1]) / 2, t1 - max(0.8, d / 60), t1,
                        town=k)
        # the long lift: streams from the hillside meet at the crossing and flow on together
        bt = R.beats_from(LIFT3, 16)
        for k, j in enumerate(([hero] + street)[:8]):
            self.ribbon(P(j), crossing, COLS[k % 4], 4.0, 0.045, bt[k], bt[k] + 1.6)
        for k, j in enumerate(farq[:: max(1, len(farq) // 7)][:7]):
            self.ribbon(crossing, P(j), COLS[k % 4], 9.0, 0.06, bt[8] + 0.12 * k, bt[11] + 0.12 * k)

    def make_words(self, lines, label, col, t_in, t_out, dist):
        """The expression as glowing 3D lettering standing in the scene, facing the camera's path at that moment,
        with its own coloured light on the roofs below."""
        tm = (t_in + t_out) / 2
        pos, aim, lens, _ = camera_at(tm)
        fwd = (aim - pos).normalized()
        up = Vector((0, 0, 1))
        loc = pos + fwd * dist + up * (dist * 0.16)
        width = dist * 36.0 / lens
        n = max(len(s) for s in lines)
        size = min(0.72 * width / (0.42 * n), width * 0.11)
        root = bpy.data.objects.new("words " + label, None)
        bpy.context.collection.objects.link(root)
        root.location = loc
        root.rotation_euler = (pos - loc).to_track_quat("Z", "Y").to_euler()
        fnt = bpy.data.fonts.load(os.path.join(S.FONTS, "cormorant-garamond-latin-700-italic.ttf"))
        fl = bpy.data.fonts.load(os.path.join(S.FONTS, "jost-latin-500-normal.ttf"))
        core = S.glow("word core " + label, "#fff4e4", 0.0)
        halo = S.glow("word halo " + label, col, 0.0)
        lab = S.glow("word label " + label, col, 0.0)
        top = (len(lines) - 1) * size * 0.58
        for i, line in enumerate(lines):
            for mat, z, off in ((core, 0.0, 0.0), (halo, -size * 0.06, size * 0.035)):
                cu = bpy.data.curves.new("line", "FONT")
                cu.body, cu.font, cu.size, cu.align_x, cu.align_y = line, fnt, size, "CENTER", "CENTER"
                cu.extrude = size * 0.03 if off == 0 else 0.0
                cu.offset = off
                ob = bpy.data.objects.new("line", cu)
                bpy.context.collection.objects.link(ob)
                ob.parent = root
                ob.location = (0, top - i * size * 1.16, z)
                ob.data.materials.append(mat)
        cu = bpy.data.curves.new("label", "FONT")
        cu.body, cu.font, cu.size, cu.align_x, cu.align_y = " ".join(label.upper()), fl, size * 0.3, "CENTER", "CENTER"
        ob = bpy.data.objects.new("label", cu)
        bpy.context.collection.objects.link(ob)
        ob.parent = root
        ob.location = (0, top + size * 0.95, 0)
        ob.data.materials.append(lab)
        bpy.ops.object.light_add(type="POINT", location=loc - up * size * 1.5)
        lt = bpy.context.object
        lt.data.color = S.hexc(col)[:3]
        lt.data.energy = 0.0
        lt.data.shadow_soft_size = size
        root.scale = (0, 0, 0)
        return dict(root=root, core=core, halo=halo, lab=lab, light=lt, t_in=t_in, t_out=t_out, size=size,
                    loc=loc.copy())

    def make_petals(self, n):
        rr = random.Random(5)
        bpy.ops.mesh.primitive_circle_add(vertices=10, radius=0.045, fill_type="NGON", location=(0, 0, -50))
        pb = bpy.context.object
        pb.data.materials.append(self.mats["blossom"])
        bpy.ops.mesh.primitive_plane_add(size=0.09, location=(0, 0, -50))
        pl = bpy.context.object
        pl.data.materials.append(self.mats["leaf"])
        bpy.ops.mesh.primitive_circle_add(vertices=10, radius=0.04, fill_type="NGON", location=(0, 0, -50))
        pc = bpy.context.object
        pc.data.materials.append(self.mats["carn"])
        out = []
        for i in range(n):
            r = rr.random()
            src = pb if r < 0.6 else (pl if r < 0.82 else pc)
            ob = bpy.data.objects.new("petal", src.data)
            bpy.context.collection.objects.link(ob)
            out.append(dict(ob=ob, base=Vector((rr.random(), rr.random(), rr.random())),
                            vel=Vector((rr.uniform(0.010, 0.022), rr.uniform(-0.006, 0.006), rr.uniform(-0.010, -0.004))),
                            spin=Vector((rr.uniform(-2, 2), rr.uniform(-2, 2), rr.uniform(-1, 1))),
                            sc=rr.uniform(0.7, 1.4) * (1.0 if src is not pl else 1.0)))
        return out

    # ............................................................................................ a frame
    def set_time(self, t):
        pos, aim, lens, fs = camera_at(t)
        cam = self.cam
        cam.location = pos
        cam.rotation_euler = (aim - pos).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.data.dof.aperture_fstop = fs
        cam.data.dof.focus_distance = max(2.0, (aim - pos).length)
        loud = R.env_smooth("loudness", t, 0.6) if t < R.duration else 0.0

        # light of the day: golden afternoon to rose dusk
        dusk = ease(t, 140.0, 232.0)
        self.sky.sun_elevation = math.radians(9 - 8 * dusk)
        self.bg.inputs["Strength"].default_value = 0.30 - 0.18 * dusk
        self.sun.data.energy = 8.0 - 5.0 * dusk
        a, b = S.hexc("#ffd29a"), S.hexc("#ff9e7a")
        self.sun.data.color = tuple(a[k] + (b[k] - a[k]) * dusk for k in range(3))
        self.sun.rotation_euler = (math.radians(80 + 8 * dusk), 0, math.radians(127))
        self.haze.inputs["Density"].default_value = 0.0045 - 0.0015 * dusk
        a, b = S.hexc("#ffe2bc"), S.hexc("#f2b8b8")
        self.haze.inputs["Color"].default_value = tuple(a[k] + (b[k] - a[k]) * dusk for k in range(3)) + (1,)

        # windows: dark until the love reaches them, then warm (a bright welcome flash on arrival)
        for i, (wm, p, role) in enumerate(self.homes):
            t_on = self.lit.get(i)
            if t_on is None:
                v = 0.0
            else:
                v = ease(t, t_on - 0.05, t_on + 0.35)
                v = v * (1.0 + 1.2 * math.exp(-max(0.0, t - t_on) / 0.5) * (t >= t_on)) * (0.9 + 0.15 * loud)
            wm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 14.0 * v
            if i in self.home_light:
                lt, e = self.home_light[i]
                lt.data.energy = e * v
        for tw in self.towns:
            v = 0.0 if tw["on"] is None else ease(t, tw["on"] - 0.1, tw["on"] + 0.5)
            pk = 1.0 + 0.35 * math.exp(-abs(t - PEAK) / 1.2)
            tw["mat"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 40.0 * v * pk
            for ob in tw["obs"]:
                ob.hide_render = v <= 0.0

        # ribbons grow from home to home with a bright head, then stay as a softer thread of light
        for rb in self.ribbons:
            u = (t - rb["t0"]) / max(rb["t1"] - rb["t0"], 1e-3)
            if u <= 0:
                rb["cu"].bevel_factor_end = 0.0
                rb["m"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 0.0
                rb["head"].scale = (0, 0, 0)
                rb["hm"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 0.0
                continue
            g = smooth(min(u, 1.0)) * 0.85 + 0.15 * min(u, 1.0)
            rb["cu"].bevel_factor_end = max(0.002, g)
            after = max(0.0, t - rb["t1"])
            rb["m"].node_tree.nodes["Emission"].inputs["Strength"].default_value = \
                16.0 * (0.4 + 0.6 * math.exp(-after / 3.0)) * (0.85 + 0.3 * loud)
            if u < 1.0:
                a, m1, m2, b = rb["pts"]
                rb["head"].location = bez(a, m1, m2, b, g)
                rb["head"].scale = (1, 1, 1)
                rb["hm"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 45.0
            else:
                rb["head"].scale = (0, 0, 0)
                rb["hm"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 0.0

        # the words in light
        for w in self.words:
            v = ease(t, w["t_in"], w["t_in"] + 1.1) * (1.0 - ease(t, w["t_out"], w["t_out"] + 1.4))
            s = (0.92 + 0.08 * v) if v > 0 else 0.0
            w["root"].scale = (s, s, s)
            w["root"].location = w["loc"] + Vector((0, 0, 0.6 * w["size"] * (1 - v)))
            w["core"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 7.0 * v
            w["halo"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 10.0 * v
            w["lab"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 14.0 * v
            w["light"].data.energy = 3500.0 * v * (w["size"] / 3.0) ** 2

        # petals, leaves and carnation petals drifting through the space in front of the camera, more with
        # the strings and the build of the music
        fwd = (aim - pos).normalized()
        dist = min(14.0, (aim - pos).length * 0.6)
        centre = pos + fwd * dist
        box = Vector((22.0, 22.0, 10.0)) * max(1.0, dist / 10)
        strings = R.env_smooth("strings_high", t, 0.8) if t < R.duration else 0.0
        amount = 0.35 + 0.45 * strings + 0.4 * ease(t, PEAK - 18, PEAK) - 0.25 * ease(t, HUSH, HUSH + 1) * (1 - ease(t, V3 - 2, V3))
        for k, p in enumerate(self.petals):
            q = p["base"] + p["vel"] * t
            f = Vector((q.x % 1.0, q.y % 1.0, q.z % 1.0))
            edge = min(f.x, 1 - f.x, f.y, 1 - f.y, f.z, 1 - f.z)
            vis = smooth(edge / 0.12) * (1.0 if (k / len(self.petals)) < amount else 0.0)
            p["ob"].location = centre + Vector(((f.x - 0.5) * box.x, (f.y - 0.5) * box.y, (f.z - 0.5) * box.z))
            p["ob"].rotation_euler = (p["spin"].x * t, p["spin"].y * t, p["spin"].z * t)
            s = p["sc"] * vis * max(1.0, dist / 10) ** 0.5
            p["ob"].scale = (s, s * 0.6, s)


def main():
    if "--list" in ARGS:                                 # chosen frames, for checking the look
        frames = [int(x) for x in arg("--list", "").split(",")]
    else:
        a, b = (int(x) for x in ARGS[ARGS.index("--range") + 1:ARGS.index("--range") + 3])
        frames = range(a, b)
    os.makedirs(OUTDIR, exist_ok=True)
    F = Film()
    t0 = time.time()
    for f in frames:
        t = f / FPS
        out = os.path.join(OUTDIR, f"f{f:05d}.png")
        if t >= LAST_3D:
            continue                                     # the shared Earth ending covers these frames
        F.set_time(t)
        F.sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print(f"FRAME {f} t={t:.3f} {time.time() - t0:.1f}s", flush=True)
    print("DONE", len(frames), f"{time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
