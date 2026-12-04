"""Song 3, I Reminisce About Your Love: "The Keepsake Table", the 1080p60 film (Blender, Cycles).

The design (project-docs/concert-bible/songs/s03.md, approved by Anthony 2026-12-02): by one lamp, a mother's
letters and keepsakes are remembered; each letter unfolds and folds itself into paper carnations and birds, until
a heart folded from her letter glows in the light. Expressions (Apology, Inclusiveness, Gratitude, Consideration)
are written on floating pages. The p3d title and emblem (engine/songs/s03_keep_bk.py) share the keepsake room
through the depth composite.

Music sync: numbers only from engine/songs/s03_rich_kit/react_s03.npz (beats, downbeats, loudness, hits).

Run one range of frames (60 fps; frame f is time f / 60):
  blender -b -P engine/blender/s03_film.py -- --start 0 --end 120 --outdir frames [--scale 0.5 --samples 16]
Frames past the fade to black are written black without rendering.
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
import passes  # noqa: E402
from motion_pass import Shutter  # noqa: E402
import s03_stills as ST  # noqa: E402
from p3d.words import NINE  # noqa: E402

FPS = 60
TOTAL = 370.1
NFRAMES = int(round(TOTAL * FPS))
NPZ = HERE.parents[0] / "songs" / "s03_rich_kit" / "react_s03.npz"
D = np.load(NPZ)
DOWNS = D["downbeats"].astype(float)
LOUD = D["loud_slow"].astype(float)
LOUD = LOUD / max(1e-6, float(np.percentile(LOUD, 99)))
ENV_STR = D["env_strings"].astype(float)
ENV_STR = ENV_STR / max(1e-6, float(np.percentile(ENV_STR, 99)))

T = dict(swell=15.6, verse1=24.2, bore=37.1, gather=48.7, rise1=71.6, embrace=78.9, clean=84.9, chorus1=96.8,
         everything=120.5, orch=147.8, settle1=159.8, storm=173.5, comfort=187.6, hands=197.8, prayer=220.4,
         chorus2=240.5, swell2=246.7, climax=314.6, emblem=320.77, love_end=328.38, pause=331.9, closing=333.9)
TCL = T["closing"]
FADE_END = TCL + 2.6          # legacy PNG render only
PASTEL = (TCL + 0.45, TCL + 7.2)
HEARTS_GIVE = (TCL + 1.35, TCL + 3.40)
BIRDS_GIVE = (TCL + 1.10, TCL + 3.10)
EMBLEM_DEPTH = 0.83


def ss(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def win(t, a, b, fade_in=0.8, fade_out=1.2):
    return ss(a - fade_in, a, t) * (1 - ss(b, b + fade_out, t))


def loud(t):
    return float(LOUD[min(len(LOUD) - 1, max(0, int(t * 60)))])


# Integrate the smoothed music envelope into a travel clock. Each flight path sets its own heading and sway.
_LS = np.convolve(np.clip(LOUD, 0.0, 1.3), np.ones(120) / 120.0, mode="same")
TRAVEL = np.concatenate([[0.0], np.cumsum(0.045 + 0.12 * _LS) / 60.0])


def travel(t):
    x = t * 60.0
    n = len(TRAVEL) - 1
    if x >= n:
        return float(TRAVEL[-1] + (x - n) / 60.0 * 0.1)
    return float(np.interp(max(0.0, x), np.arange(n + 1), TRAVEL))


def flight(t, start, end):
    """Ease through a local path while the music sets the pace."""
    return ss(travel(start), travel(end), travel(t))


def strings(t):
    return float(ENV_STR[min(len(ENV_STR) - 1, max(0, int(t * 60)))])


def downs(a, b):
    return [float(x) for x in DOWNS[(DOWNS >= a) & (DOWNS < b)]]


def clock(t):
    """Story time: the grand pause slows everything to a near stop, then it carries on."""
    p0, p1, rate = T["pause"], TCL, 0.06
    if t <= p0:
        return t
    if t <= p1:
        return p0 + (t - p0) * rate
    return p0 + (p1 - p0) * rate + (t - p1)


# ------------------------------------------------------------------------------------------------ paper motion
def sheet_verts(w, h, nx, ny, curl, fold_v, angle):
    u = np.linspace(0, 1, nx + 1)
    v = np.linspace(0, 1, ny + 1)
    U, V = np.meshgrid(u, v)
    x = (U - 0.5) * w
    y = (V - 0.5) * h
    z = curl * (2 * U - 1) ** 2 * w * 0.5
    m = V > fold_v
    yy = (V - fold_v) * h
    y0 = (fold_v - 0.5) * h
    y = np.where(m, y0 + yy * math.cos(angle), y)
    z = z + np.where(m, yy * math.sin(angle), 0.0)
    return np.stack([x, y, z], -1).reshape(-1, 3)


class Letter:
    """A letter that lies folded, opens (its lines glow), then folds itself away into a paper carnation."""

    def __init__(self, name, loc, rot, t_open, t_fold, color="#F3E6CF", w=0.21, h=0.28, flower=None, rng=None):
        self.mat = kit.paper_mat("m_" + name, color, glow=0.0)
        self.ob = kit.sheet(name, w, h, loc, rot, self.mat, curl=0.03, nx=16, ny=20, fold=(0.5, 3.05))
        self.w, self.h, self.loc, self.rot = w, h, Vector(loc), rot
        self.t_open, self.t_fold = t_open, t_fold
        self.flower = flower
        b = self.mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value = kit.hex_rgb("#FFE2B0")
        self.emit = b.inputs["Emission Strength"]

    def update(self, t):
        op = ss(self.t_open, self.t_open + 2.2, t)
        fo = ss(self.t_fold, self.t_fold + 1.6, t) if self.t_fold else 0.0
        angle = 3.05 - 2.6 * op + 2.7 * fo
        lift = 0.02 * math.sin(math.pi * op) + 0.06 * fo
        vs = sheet_verts(self.w, self.h, 16, 20, 0.03 + 0.05 * fo, 0.5, angle)
        me = self.ob.data
        me.vertices.foreach_set("co", vs.ravel())
        me.update()
        s = 1.0 - 0.85 * fo
        self.ob.scale = (s, s, s)
        self.ob.location = (self.loc.x, self.loc.y, self.loc.z + lift)
        self.ob.rotation_euler = (self.rot[0], self.rot[1], self.rot[2] + 1.8 * fo)
        self.emit.default_value = 0.9 * ss(self.t_open + 0.8, self.t_open + 3.0, t) * (1 - fo)
        self.ob.hide_render = fo >= 0.999
        if self.flower is not None:
            self.flower.grow(t, self.t_fold + 0.7 if self.t_fold else 1e9)


class Flower:
    """A paper carnation that appears (unfolding from a point) at t and stays."""

    def __init__(self, loc, scale, mat, rng, rot=(0, 0, 0)):
        self.ob = kit.paper_carnation(loc, scale, mat, rng, rot=rot)
        self.loc = Vector(loc)
        self.ob.hide_render = True
        self.ob.scale = (0, 0, 0)

    def grow(self, t, t0):
        g = ss(t0, t0 + 1.4, t)
        self.ob.hide_render = g <= 0.001
        self.ob.scale = (g, g, g)
        self.ob.rotation_euler[2] = 0.8 * (1 - g)


class Bird:
    """A paper bird: wings flap; it flies a path given as a function of time."""

    def __init__(self, name, mat, scale):
        self.ob = kit.crane(name, (0, 0, -5), (0, 0, 0), scale, mat, flap=0.4)
        self.base = [v.co.copy() for v in self.ob.data.vertices]
        self.scale = scale
        self.ob.hide_render = True

    def flap(self, f):
        vs = self.ob.data.vertices
        for i in (4, 7):
            vs[i].co.z = 0.12 + 0.6 * f
        self.ob.data.update()

    def place(self, p, heading, f, s=1.0, bank=0.0):
        self.ob.hide_render = s <= 0.001
        self.ob.location = p
        self.ob.rotation_euler = (0.15, bank, heading)
        k = self.scale * s
        self.ob.scale = (k, k, k)
        self.flap(f)


# ------------------------------------------------------------------------------------------------ written pages
# Anthony, 2026-12-03: "the expression texts needs to be more thoughtful - it can be written on the papers that are
# floating and when theres a close up shot at that moment it can be read fully." Each expression is written by hand on
# a floating page: the name in its colour, the official phrase in ink, line by line, then its meaning. The camera
# follows each page to a reading position while the page eases in and out on its own heading.
INK = "#3B2A20"
EXPR = {  # label: colour, official phrase lines, official explanation (heavenlymotherslove.org checklist)
    "Apology": ("#F6CE46", ["“I’m sorry.", "It must have been hard on you.”"],
                "A phrase that melts the heart by understanding the other’s feelings first."),
    "Inclusiveness": ("#5ABA5A", ["“It’s okay. I understand.”"], "A phrase of forgiveness that embraces faults."),
    "Gratitude": ("#F2B25E", ["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"],
                  "Express gratitude even for small efforts and acts of kindness."),
    "Consideration": ("#EE62A6", ["“Can I give you a hand", "with anything?”"],
                      "Consideration begins with paying attention to those around you."),
}
# (label, in, out, direction of travel across the reading plane in radians)
PAGE_TIMES = [("Apology", T["bore"] - 0.6, T["bore"] + 8.6, -0.4),
              ("Inclusiveness", T["embrace"] - 0.6, T["embrace"] + 6.6, 2.55),
              ("Gratitude", 120.5, 129.5, 0.64),
              ("Consideration", T["hands"] + 6.0, T["hands"] + 14.0, 3.62)]
PW, PH = 0.22, 0.135          # page size (m)
CLOSE_LENS, CLOSE_FSTOP = 50, 7.0


def _ink_mat(name, color, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    rgba = list(kit.hex_rgb(color))
    if emit:                                             # names: a deeper tone of the colour, so it reads on cream
        rgba = [c * 0.5 for c in rgba[:3]] + rgba[3:]
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Roughness"].default_value = 0.55
    if emit:
        b.inputs["Emission Color"].default_value = kit.hex_rgb(color)
        b.inputs["Emission Strength"].default_value = emit
    b.inputs["Alpha"].default_value = 0.0
    return m, b.inputs["Alpha"]


class WrittenPage:
    def __init__(self, label, t_in, t_out, heading, base_cam):
        col, lines, meaning = EXPR[label]
        self.t_in, self.t_out, self.heading, self.base_cam = t_in, t_out, heading, base_cam
        self.paper = kit.paper_mat("wp_" + label, "#F7EBD6", lines=False, glow=0.0)
        bp = self.paper.node_tree.nodes["Principled BSDF"]
        bp.inputs["Emission Color"].default_value = kit.hex_rgb("#FFE2B0")
        self.paper_emit = bp.inputs["Emission Strength"]
        self.ob = kit.sheet("wpage_" + label, PW, PH, (0, 0, -5), (0, 0, 0), self.paper, curl=0.022, nx=18, ny=12)
        self.ob.hide_render = True
        self.parts = []                                  # (object, alpha socket, time it is written)
        name_m, name_a = _ink_mat("wpn_" + label, col, emit=0.15)
        top = PH * 0.5 - 0.024
        tx = kit.lit_text(label.upper(), (0, top, 0.0012), 0.0095, name_m, font="jost-latin-500-normal.ttf",
                          extrude=0.0, bevel=0.0, spacing=1.6, name="wpname_" + label)
        tx.parent = self.ob
        self.parts.append((tx, name_a, t_in - 0.2))
        ls = 0.0128 if max(len(x) for x in lines) > 26 else 0.015
        y = top - 0.026
        for i, ln in enumerate(lines):
            m, a = _ink_mat(f"wpl_{label}{i}", INK)
            o = kit.lit_text(ln, (0, y, 0.0012), ls, m, font="cormorant-garamond-latin-500-italic.ttf",
                             extrude=0.0, bevel=0.0, name=f"wpline_{label}{i}")
            o.parent = self.ob
            self.parts.append((o, a, t_in + 0.7 + 0.9 * i))
            y -= ls * 1.45
        m, a = _ink_mat("wpm_" + label, "#7A5A44")
        words, rows, cur = meaning.split(), [], ""
        for w in words:                                  # wrap the meaning to the page
            if len(cur) + len(w) + 1 > 44:
                rows.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        rows.append(cur)
        y -= 0.006
        for j, row in enumerate(rows):
            o = kit.lit_text(row, (0, y - j * 0.0115, 0.0012), 0.0088, m, font="cormorant-garamond-latin-400-italic.ttf",
                             extrude=0.0, bevel=0.0, name=f"wpmean_{label}{j}")
            o.parent = self.ob
            self.parts.append((o, a, t_in + 0.7 + 0.9 * len(lines) + 0.5))
        self._frame = None

    def frame_at(self):
        """The fixed place of the page while it is read: in front of the camera's path, half-way through."""
        if self._frame is None:
            tm = 0.5 * (self.t_in + self.t_out)
            p, g, _, _ = self.base_cam(tm)
            p, g = Vector(p), Vector(g)
            f = (g - p).normalized()
            r = f.cross(Vector((0, 0, 1))).normalized()
            u = r.cross(f).normalized()
            dc = PW * 1.62 * CLOSE_LENS / 36.0          # the page fills about 60 % of the frame width
            anchor = p + f * (dc + 0.12) + u * 0.02
            anchor.z = max(anchor.z, 0.16)
            self._frame = (anchor, f, r, u, dc)
        return self._frame

    def weight(self, t):
        return ss(self.t_in - 1.8, self.t_in + 0.4, t) * (1 - ss(self.t_out - 0.2, self.t_out + 1.8, t))

    def update(self, t):
        ein = flight(t, self.t_in - 2.0, self.t_in + 0.2)
        eout = flight(t, self.t_out, self.t_out + 1.8)
        if ein <= 0.0 or eout >= 1.0:
            self.ob.hide_render = True
            for o, _, _ in self.parts:
                o.hide_render = True
            return
        anchor, f, r, u, dc = self.frame_at()
        cam = anchor - f * dc
        bob = 0.004 * math.sin(t * 0.9)
        direction = r * math.cos(self.heading) + u * (0.55 * math.sin(self.heading))
        pos = anchor + direction * (-0.75 * (1 - ein) ** 2 + 0.95 * eout ** 1.5) + u * bob
        q = (cam - pos).to_track_quat("Z", "Y")
        tumble = (1 - ein) + eout
        e = q.to_euler()
        e.x += 0.5 * tumble * math.sin(t * 1.3) + 0.02 * math.sin(t * 0.7)
        e.y += 0.4 * tumble + 0.015 * math.sin(t * 0.55)
        self.ob.location = pos
        self.ob.rotation_euler = e
        self.ob.hide_render = False
        self.paper_emit.default_value = 0.12 + 0.1 * self.weight(t)
        for o, a, tw in self.parts:
            k = ss(tw, tw + 0.8, t)
            o.hide_render = k < 0.01
            a.default_value = k

    def camera(self, t, pos, tgt, lens, fstop):
        w = self.weight(t)
        if w <= 0.0:
            return pos, tgt, lens, fstop, None, 0.0
        anchor, f, _, _, dc = self.frame_at()
        cpos = anchor - f * dc + Vector((0.004 * math.sin(t * 0.21), 0.0, 0.003 * math.sin(t * 0.29)))
        pos = Vector(pos).lerp(cpos, w)
        tgt = Vector(tgt).lerp(anchor, w)
        return pos, tgt, lens + (CLOSE_LENS - lens) * w, fstop + (CLOSE_FSTOP - fstop) * w, dc, w


# ------------------------------------------------------------------------------------------------ the camera
CAM_KEYS = [  # (time, position, target, lens, f-stop)
    (0.0, (0.75, -1.45, 0.62), (0.05, 0.45, 0.18), 40, 2.8),
    (12.0, (0.55, -1.2, 0.5), (0.0, 0.45, 0.15), 40, 2.8),
    (24.2, (0.25, -0.95, 0.38), (-0.2, 0.35, 0.12), 45, 2.4),
    (37.1, (0.05, -0.75, 0.32), (-0.3, 0.25, 0.15), 50, 2.0),
    (46.0, (-0.05, -0.72, 0.3), (-0.3, 0.3, 0.12), 50, 2.0),
    (60.0, (-0.25, -0.65, 0.3), (-0.15, 0.35, 0.06), 45, 2.2),
    (75.0, (0.15, -0.55, 0.3), (-0.05, 0.38, 0.06), 45, 2.2),
    (82.0, (0.1, -0.4, 0.26), (-0.03, 0.38, 0.12), 50, 2.2),
    (95.0, (0.05, -0.62, 0.3), (-0.05, 0.38, 0.15), 45, 2.4),
    (110.0, (-0.1, -1.05, 0.38), (-0.05, 0.3, 0.33), 42, 2.8),
    (130.0, (-0.25, -1.0, 0.42), (0.0, 0.3, 0.35), 42, 2.8),
    (150.0, (0.15, -1.05, 0.45), (0.1, 0.35, 0.38), 40, 2.8),
    (172.0, (0.3, -0.95, 0.35), (0.05, 0.3, 0.25), 40, 2.8),
    (190.0, (0.35, -0.7, 0.25), (0.2, 0.05, 0.08), 45, 2.4),
    (201.0, (0.36, -0.5, 0.2), (0.23, 0.05, 0.1), 50, 2.4),
    (215.0, (0.3, -0.6, 0.3), (0.15, 0.1, 0.2), 45, 2.4),
    (232.0, (0.0, -0.95, 0.65), (0.0, 0.3, 0.1), 38, 2.8),
    (250.0, (-0.6, -0.75, 0.55), (0.15, 0.45, 0.35), 35, 3.2),
    # from 250 s the camera glides out to the left, rises and pulls back to the wide view of the whole table
    # with the pages in flight, then moves slowly in toward the heart for the climax (never behind the lamp)
    (260.0, (-0.85, -0.55, 0.62), (0.05, 0.38, 0.36), 35, 3.2),
    (270.0, (-0.95, -0.35, 0.72), (0.05, 0.38, 0.36), 35, 3.2),
    (280.0, (-0.6, -1.05, 0.85), (0.05, 0.36, 0.36), 35, 3.2),
    (290.0, (-0.15, -1.3, 0.92), (0.05, 0.35, 0.36), 35, 3.2),
    # straight in from the front: the lamp stays small and to the right, never crowding the edge
    (300.0, (0.0, -1.15, 0.72), (0.02, 0.33, 0.32), 37, 3.0),
    (308.0, (0.08, -0.95, 0.48), (0.0, 0.31, 0.26), 42, 2.8),
    (316.0, (0.12, -0.72, 0.26), (0.0, 0.3, 0.19), 50, 2.4),
    (331.9, (0.06, -0.56, 0.23), (0.0, 0.3, 0.2), 50, 2.4),
    (338.0, (0.02, -0.3, 0.21), (0.0, 0.3, 0.2), 50, 2.4),
    (343.0, (0.015, -0.60, 0.34), (0.0, 0.36, 0.50), 43, 3.2),
    (354.0, (0.008, -0.66, 0.36), (0.0, 0.38, 0.55), 43, 3.2),
    (TOTAL, (-0.025, -0.73, 0.37), (0.0, 0.42, 0.57), 43, 3.2),
]


def _catmull(p0, p1, p2, p3, u):
    p0, p1, p2, p3 = map(np.asarray, (p0, p1, p2, p3))
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def cam_at(t, t_real=None):
    t_real = t if t_real is None else t_real
    ks = CAM_KEYS
    t = min(max(t, ks[0][0]), ks[-1][0])
    i = max(0, min(len(ks) - 2, int(np.searchsorted([k[0] for k in ks], t, side="right")) - 1))
    a, b = ks[i], ks[i + 1]
    u = (t - a[0]) / (b[0] - a[0])
    u = u * u * (3 - 2 * u) * 0.5 + u * 0.5          # gentle ease, still moving at every key
    k0, k3 = ks[max(0, i - 1)], ks[min(len(ks) - 1, i + 2)]
    pos = _catmull(k0[1], a[1], b[1], k3[1], u)
    tgt = _catmull(k0[2], a[2], b[2], k3[2], u)
    lens = a[3] + (b[3] - a[3]) * u
    fstop = a[4] + (b[4] - a[4]) * u
    # a breathing drift so the camera is never still
    tr = t_real
    pos = pos + np.array([0.012 * math.sin(tr * 0.21), 0.008 * math.sin(tr * 0.17 + 1.0), 0.006 * math.sin(tr * 0.29)])
    return pos, tgt, lens, fstop


# ------------------------------------------------------------------------------------------------ build
class Film:
    def __init__(self):
        rng = random.Random(3)
        self.rng = rng
        sc = bpy.context.scene
        self.depth_composite = False
        self.sc = sc
        self.room = ST.room(sc, 45)
        self._setup_bookend_lighting()
        self.keep = ST.keepsakes(rng, kit.paper_mat("paper"))
        self.shade_emit = self.room["shade"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        self.bulb = self.room["bulb"]
        self.bulb_glass = bpy.data.objects["bulb_glass"]
        self.bokeh = [o for o in bpy.data.objects if o.name.startswith("bokeh")]
        self.cam = kit.camera((0, -1, 0.4), (0, 0.3, 0.2), lens=45, fstop=2.4)
        pcm = [kit.paper_mat(f"pcf{i}", c, lines=False, glow=0.0) for i, c in
               enumerate(["#F7686F", "#F4A7B9", "#FFF4E4"])]
        self.flower_mats = pcm
        for m in pcm:
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Emission Color"].default_value = kit.hex_rgb("#FFD8C0")
        # letters on the table: the Apology letter, then the letters of "gathering my memories"
        self.letters = []
        spots = [(-0.38, 0.12), (-0.7, 0.3), (-0.25, 0.02), (0.05, 0.1), (-0.58, 0.08), (0.2, 0.25), (-0.85, 0.12),
                 (0.02, 0.0), (-0.45, 0.0)]
        gather = downs(T["gather"], 76.0)[::1][:8]
        for k, (x, y) in enumerate(spots):
            if k == 0:
                t_open, t_fold = 30.0, 46.4
            else:
                t_open = gather[k - 1] if k - 1 < len(gather) else 70.0
                t_fold = t_open + 4.2
            fl = Flower((x, y, 0.012), rng.uniform(0.035, 0.05), rng.choice(pcm), rng,
                        rot=(rng.uniform(-0.2, 0.2), 0, rng.uniform(0, 6)))
            self.letters.append(Letter(f"letter{k}", (x, y, 0.004 + 0.001 * k), (0, 0, rng.uniform(-0.5, 0.5)),
                                       t_open, t_fold, rng.choice(["#F3E6CF", "#EFE0C6", "#F6E8CE"]), flower=fl,
                                       rng=rng))
        # more paper carnations that appear on the downbeats of chorus 1 and chorus 2
        self.extra = []
        for k, d in enumerate(downs(98.0, 172.0)[::2] + downs(242.0, 312.0)[::2]):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(0.15, 0.75)
            p = (0.1 + math.cos(a) * r, 0.25 + math.sin(a) * r * 0.5, 0.012)
            if math.hypot(p[0] - 0.55, p[1] - 0.65) < 0.16:
                continue
            self.extra.append((Flower(p, rng.uniform(0.03, 0.045), rng.choice(pcm), rng,
                                      rot=(rng.uniform(-0.25, 0.25), 0, rng.uniform(0, 6))), d))
        # flying pages (chorus 1 and chorus 2) and the birds
        self.pages = []
        fold_m = [kit.paper_mat(f"fly{i}", c, lines=(i % 2 == 0), glow=0.3)
                  for i, c in enumerate(["#F6E8CE", "#F8D8D8", "#FBE3C4", "#E9F0DA"])]
        for i in range(10):
            ob = kit.sheet(f"page_fly{i}", 0.16, 0.2, (0, 0, -5), (0, 0, 0), rng.choice(fold_m), curl=0.08,
                           fold=(0.5, rng.uniform(0.6, 1.6)), nx=10, ny=12)
            ob.hide_render = True
            self.pages.append(dict(ob=ob, seed=rng.random() * 100, t0=0.0))
        bird_m = [kit.paper_mat(f"bird{i}", c, lines=False, glow=0.21)
                  for i, c in enumerate(NINE)]
        self.birds = [Bird(f"bird{i}", bird_m[i % len(NINE)], rng.uniform(0.04, 0.06)) for i in range(28)]
        self.bird_seed = [(rng.random(), rng.random(), rng.random()) for _ in self.birds]
        bd = downs(99.0, 172.0)
        self.bird_born = [bd[i % len(bd)] + (i // len(bd)) * 0.7 for i in range(len(self.birds))]
        # the small bird that falls in the draught and is lifted by warm hands
        self.little = Bird("little", kit.paper_mat("little_m", "#FFF1DC", lines=False, glow=0.5), 0.07)
        self.warm = kit.point((0.25, -0.05, 0.12), "#FFC98A", 0.0, 0.05, "warm_hands")
        # the cleansing wave: a soft warm light that runs across the pages
        self.wave = kit.point((-0.9, 0.3, 0.12), "#FFE2B0", 0.0, 0.08, "wave")
        # the heart folded from her letter, and the nine coloured birds
        self.heart = self._heart()
        self.emblem_hearts = []
        for name, color in (("Amber folded heart", "#F2B25E"), ("Rose folded heart", "#EE62A6")):
            piece = self.heart.copy()
            piece.name = name
            piece.data = self.heart.data.copy()
            piece.data.materials[0] = kit.paper_mat(name, color, lines=False, glow=0.40)
            kit.link(piece)
            self.emblem_hearts.append(piece)
        self.nine = []
        for k, col in enumerate(NINE):
            m = kit.principled(f"nine_m{k}", col, 0.7, sss=0.3, emit=col, emit_strength=1.6)
            b = Bird(f"nine{k}", m, 0.05)
            light = kit.point((0, 0, -5), col, 0.0, 0.02, f"nine_l{k}")
            self.nine.append((b, light))
        self.heart_light = kit.point((0, 0.36, 0.2), "#FFD39A", 0.0, 0.05, "heart_light")
        # dust in the lamplight
        self.dust_materials = [kit.emission(f"Dust in expression colour {i}", color, 7)
                               for i, color in enumerate(NINE)]
        self.dust_emit = [m.node_tree.nodes["Emission"].inputs["Strength"] for m in self.dust_materials]
        dot = kit.uv_sphere("dustf0", 0.0018, (0, 0, -5), self.dust_materials[0], 6, 4)
        self.dust = []
        for i in range(240):
            d = dot.copy()
            kit.link(d)
            d.material_slots[0].link = "OBJECT"
            d.material_slots[0].material = self.dust_materials[i % len(NINE)]
            self.dust.append((d, np.array([rng.uniform(-0.9, 0.9), rng.uniform(-0.2, 0.9), rng.uniform(0.02, 0.8)]),
                              np.array([rng.uniform(-0.01, 0.01), rng.uniform(-0.01, 0.01), rng.uniform(0.004, 0.015)]),
                              rng.uniform(0.5, 1.6)))
        # the four expressions, written on floating pages (the old lit letters are kept below, unused)
        self.words = []
        self.base_cam = cam_at
        self.wpages = [WrittenPage(lb, a, b, heading, lambda tm: self.base_cam(tm, tm)) for lb, a, b, heading in PAGE_TIMES]
        for label, lines, color, pos, size, t_in, t_out in [] and [
            ("Apology", ["“I’m sorry.", "It must have been hard on you.”"], "#F6CE46",
             (-0.34, 0.24, 0.27), 0.07, T["bore"] - 0.6, T["bore"] + 9.0),
            ("Inclusiveness", ["“It’s okay. I understand.”"], "#5ABA5A",
             (-0.05, 0.42, 0.26), 0.06, T["embrace"] - 0.6, T["embrace"] + 7.6),
            ("Gratitude", ["“Thank you. It’s all thanks to you.", "You’ve worked hard.”"], "#F2B25E",
             (-0.05, 0.45, 0.62), 0.11, 120.0, 130.5),
            ("Consideration", ["“Can I give you a hand", "with anything?”"], "#EE62A6",
             (0.22, 0.03, 0.17), 0.035, T["hands"] - 0.4, T["hands"] + 8.6),
        ]:
            obs, mats, light = ST.lit_words(label, lines, color, pos, (0, -1, 0.3), size)
            base = [(m, m.node_tree.nodes["Map Range"].inputs["To Min"].default_value,
                     m.node_tree.nodes["Map Range"].inputs["To Max"].default_value) for m in mats]
            self.words.append(dict(obs=obs, base=base, light=light, power=light.data.energy, pos=Vector(pos),
                                   t_in=t_in, t_out=t_out, z0=[o.location.z for o in obs]))

    def motion_blur(self):
        birds = [bird.ob for bird in self.birds + [self.little] + [bird for bird, _ in self.nine]]
        movers = [page["ob"] for page in self.pages] + [obj for obj, *_ in self.dust]
        return Shutter(self.sc, FPS, birds + movers, deform=birds)

    def instance_particles(self):
        sys.path.insert(0, str(HERE.parent))
        from particles import Field

        return Field("Paper fragments in lamplight", count=2400,
                     bounds=((-1.0, 0.14, 0.19), (1.0, 1.35, 0.8)),
                     sizes=(0.0005, 0.0028), speed=(0.07, 0.22),
                     kinds=("petal", "glitter", "heart"), seed=31, emission=0.85)

    def update_particles(self, t, field):
        on = ss(T["swell"], T["swell"] + 1.4, t)
        reading = max(win(t, a, b, 0.6, 0.6) for _, a, b, _ in PAGE_TIMES)
        field.set_amount(on * (0.42 + 0.45 * loud(t)) * (1 - 0.94 * reading))

    def _setup_bookend_lighting(self):
        """Keep the same wall, table and props as the room turns toward day."""
        self.title_fill = kit.area((0.65, -0.45, 0.93), (0.0, 0.25, 0.02),
                                  "#FFD8B8", 0.0, 0.87, "Warm opening bounce")
        self.day_key = kit.area((0.8, -0.85, 1.10), (0.05, 0.38, 0.13),
                                "#FFE5CD", 0.0, 1.85, "Peach afternoon key")
        self.day_fill = kit.area((-1.1, 0.65, 1.55), (0.0, 0.45, 0.13),
                                 "#B9DCFF", 0.0, 1.95, "Sky-blue afternoon fill")
        world = self.sc.world.node_tree
        self.sky_power = world.nodes.get("Background").inputs["Strength"]
        self.sky_ramp = next(node.color_ramp for node in world.nodes if node.type == "VALTORGB")
        self.night_colors = [tuple(element.color) for element in self.sky_ramp.elements]
        self.day_colors = [kit.hex_rgb(color) for color in ("#FFE4C8", "#FFCDB4", "#A7CCF1")]

        wall = bpy.data.objects["wall"].data.materials[0].node_tree
        nodes, link = wall.nodes, wall.links.new
        surface = nodes.get("Principled BSDF")
        base = surface.inputs["Base Color"]
        original = base.links[0].from_socket
        coordinates = nodes.new("ShaderNodeTexCoord")
        split = nodes.new("ShaderNodeSeparateXYZ")
        link(coordinates.outputs["Generated"], split.inputs[0])
        gradient = nodes.new("ShaderNodeValToRGB")
        ramp = gradient.color_ramp
        low, high = ramp.elements
        low.position, low.color = 0.25, kit.hex_rgb("#FFEED2")
        high.position, high.color = 0.56, kit.hex_rgb("#88B9E7")
        ramp.elements.new(0.40).color = kit.hex_rgb("#F5BFAF")
        link(split.outputs["Z"], gradient.inputs["Fac"])
        blend = nodes.new("ShaderNodeMixRGB")
        link(original, blend.inputs[1])
        link(gradient.outputs["Color"], blend.inputs[2])
        link(blend.outputs[0], base)
        link(gradient.outputs["Color"], surface.inputs["Emission Color"])
        self.wall_day = blend.inputs[0]
        self.wall_light = surface.inputs["Emission Strength"]

    def _bookend_lighting(self, seconds):
        pastel = ss(*PASTEL, seconds) if self.depth_composite else 0.0
        self.title_fill.data.energy = 11.0 * (1 - ss(12.8, 17.2, seconds))
        self.day_key.data.energy = 62.0 * pastel
        self.day_fill.data.energy = 34.0 * pastel
        self.sky_power.default_value = 0.35 + 0.72 * pastel
        self.wall_day.default_value = pastel
        self.wall_light.default_value = 0.78 * pastel
        for element, dark, light in zip(self.sky_ramp.elements, self.night_colors, self.day_colors):
            element.color = tuple(a + (b - a) * pastel for a, b in zip(dark, light))
        return pastel

    def select_emitters(self):
        self.shade_emit = passes.emitter(self.room["shade"], hero=True)
        self.dust_emit = [passes.emitter(material) for material in self.dust_materials]

    def _heart(self):
        heart_p = kit.paper_mat("heart_paper_f", "#FFF1DC", lines=True, glow=0.35)
        verts, faces = [], []
        N = 64
        for i in range(N):
            t = 2 * math.pi * i / N
            x = 16 * math.sin(t) ** 3
            z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            verts.append((x * 0.009, 0.0, z * 0.009))
        verts.append((0, -0.07, -0.03))
        faces = [(i, (i + 1) % N, N) for i in range(N)]
        hf = kit.mesh_obj("heart_front_f", verts, faces, heart_p)
        v2 = [(x, 0.03, z) for (x, y, z) in verts]
        v2[N] = (0, 0.04, -0.03)
        hb = kit.mesh_obj("heart_back_f", v2, [(c, b, a) for (a, b, c) in faces], heart_p)
        hb.parent = hf
        hf.location = (0, 0.3, 0.2)
        hf.scale = (0, 0, 0)
        hf.hide_render = hb.hide_render = True
        self.heart_back = hb
        self.heart_emit = heart_p.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        return hf

    # -------------------------------------------------------------------------------------------- per frame
    def frame(self, t_real):
        t = clock(t_real)
        L = loud(t)
        pastel = self._bookend_lighting(t_real)
        # the lamp: dark until the swell, breathing with the music, flickering in the draught
        on = ss(T["swell"] - 0.4, T["swell"] + 1.4, t)
        storm = win(t, T["storm"], T["hands"] + 1.5, 0.6, 2.5)
        flick = 1.0 - storm * (0.25 + 0.2 * math.sin(t * 23.0) * math.sin(t * 7.3 + 1.0))
        handoff = 1.0 if self.depth_composite else 1 - ss(TCL + 0.5, FADE_END, t_real)
        glow = on * (0.85 + 0.3 * L) * flick * handoff
        first_lift = win(t, 96.8, 122.0, 12.0, 20.0)
        second_lift = win(t, 240.5, 255.0, 13.0, 22.0)
        final_lift = win(t_real, 314.6, 329.0, 20.0, 5.0)
        lift = 1 + 0.16 * first_lift + 0.22 * second_lift + 0.52 * final_lift
        self.bulb.data.energy = 45.0 * glow * lift * (1 - 0.8 * pastel)
        self.shade_emit.default_value = 3.0 * glow * (1 + 0.4 * (lift - 1)) * (1 - 0.92 * pastel)
        self.bulb_glass.hide_render = glow < 0.01
        for b in self.bokeh:
            b.hide_render = on < 0.05 or pastel > 0.997
            b.scale = (1 - 0.88 * pastel,) * 3
        # camera
        pos, tgt, lens, fstop = cam_at(t, t_real)
        self.set_camera(t, pos, tgt, lens, fstop, (Vector(tgt) - Vector(pos)).length)
        # letters and flowers
        for le in self.letters:
            le.update(t)
        for fl, d in self.extra:
            fl.grow(t, d)
        calm = win(t, T["prayer"], T["chorus2"] + 4.0, 2.0, 3.0)
        for m in self.flower_mats:
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = (
                0.25 * calm + 0.15 * ss(T["chorus2"], T["chorus2"] + 4, t))
        # the pressed carnation refolds full and fresh (Inclusiveness)
        pc = self.keep["pressed"]
        r = ss(T["embrace"] - 0.5, T["embrace"] + 2.0, t)
        pc.scale = (1 + 0.25 * r, 1 + 0.25 * r, 0.15 + 0.85 * r)
        pc.location.z = 0.026 + 0.03 * r
        pc.rotation_euler[2] = 0.6 * r
        # the cleansing wave of warm light over the pages
        w = win(t, T["clean"], T["clean"] + 5.5, 0.4, 1.2)
        self.wave.data.energy = 6.0 * w
        self.wave.location.x = -0.9 + 1.6 * ss(T["clean"], T["clean"] + 6.5, t)
        self._pages(t, storm)
        self._birds(t, L, storm)
        self._little(t)
        self._heart_frame(t)
        self._assemble_emblem(t_real)
        self._words(t)
        self.clear_view(t)
        # dust: more, and brighter, when the music is fuller
        for socket in self.dust_emit:
            socket.default_value = on * (3.6 + 4.0 * L) * lift * handoff * (1 - 0.86 * pastel)
        dust_travel = 10 * travel(t)
        low, size = (-1.2, -0.35, 0.02), (2.4, 1.55, 0.85)
        for i, (d, p0, v, s) in enumerate(self.dust):
            phase = ((p0 + v * dust_travel - low) / size) % 1.0
            p = low + phase * size
            p[0] += 0.025 * math.sin(t * 0.55 + i) * (1 + storm)
            d.location = tuple(p)
            edge = ss(0.0, 0.08, np.minimum(phase, 1 - phase).min())
            k = s * edge * (0.6 + 0.6 * L) * (1 - 0.7 * pastel)
            d.scale = (k, k, k)
        # fade the 3D scene to black for the shared ending
        if not self.depth_composite:
            opening = ss(12.0, 14.0, t_real)
            self.sc.view_settings.exposure = math.log2(max(1e-4, opening * (1 - ss(TCL + 0.4, FADE_END, t_real))))

    def set_camera(self, t, pos, tgt, lens, fstop, focus):
        """Place the camera; while a written page is being read the camera comes in close to it."""
        for pg in self.wpages:
            pos2, tgt2, lens2, fstop2, dc, w = pg.camera(t, pos, tgt, lens, fstop)
            if w > 0:
                focus = focus * (1 - w) + (pg.frame_at()[0] - pos2).length * w
                pos, tgt, lens, fstop = pos2, tgt2, lens2, fstop2
        pos, tgt = Vector(pos), Vector(tgt)
        self.cam.location = pos
        self.cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
        self.cam.data.lens = lens
        self.cam.data.dof.aperture_fstop = fstop
        self.cam.data.dof.focus_distance = focus
        for pg in self.wpages:
            pg.update(t)

    def clear_view(self, t):
        """While a written page is read, flying pages and birds near the camera step aside, so nothing crosses it."""
        w = max([pg.weight(t) for pg in self.wpages] + [0.0])
        cam = self.cam.location
        for ob in [pg["ob"] for pg in self.pages] + [b.ob for b in self.birds]:
            if ob.hide_render:
                continue
            d = (ob.location - cam).length
            near = 1 - ss(0.45, 0.7, d)
            lens_guard = 1 - ss(0.25, 0.5, d)      # at any time, nothing flies into the lens
            k = (1 - w * near) * (1 - lens_guard)
            if k >= 1.0:
                continue
            ob.scale = tuple(c * k for c in ob.scale)
            ob.hide_render = k < 0.02

    def _pages(self, t, storm):
        c1 = win(t, T["chorus1"], T["settle1"], 1.5, 4.0)
        c2 = win(t, T["chorus2"], T["climax"] + 1.0, 1.5, 3.0)
        show = max(c1, c2, storm * 0.8)
        tr = travel(t)
        for i, pg in enumerate(self.pages):
            ob, sd = pg["ob"], pg["seed"]
            direction = -1 if i % 2 else 1
            phase = sd + direction * tr * (0.55 + 0.004 * (sd % 20))
            x = 0.88 * math.cos(phase)
            y = 0.48 + 0.31 * math.sin(phase) + 0.03 * math.sin(phase * 0.7 + sd)
            z = 0.12 + 0.3 * ((sd * 3.1) % 1.0) + 0.045 * math.sin(phase * 1.4 + sd)
            ob.location = (x, y, z + 0.15 * c2 + 0.12 * storm)
            ob.rotation_euler = (0.28 * math.sin(phase), 0.22 * math.sin(phase + sd),
                                 sd + direction * 0.38 * tr)
            size = show * ss(0, 1, show * 3 - (i % 5) * 0.4)
            ob.scale = (size,) * 3
            ob.hide_render = size < 0.01

    def _birds(self, t, L, storm):
        c1 = win(t, T["chorus1"], T["storm"] + 0.5, 1.0, 1.5)
        c2 = win(t, T["chorus2"], T["climax"] + 2.0, 1.0, 3.0)
        reading = max(win(t, a, b, 0.6, 0.6) for _, a, b, _ in PAGE_TIMES)
        quiet = win(t, 18.0, T["chorus1"] - 1.0, 2.0, 2.5) * (1 - reading)
        tr = travel(t)
        for i, (b, (r1, r2, r3)) in enumerate(zip(self.birds, self.bird_seed)):
            born = self.bird_born[i]
            born2 = T["chorus2"] + 0.5 + i * 0.9
            g1 = ss(born, born + 0.8, t) * c1
            g2 = ss(born2, born2 + 0.8, t) * c2
            # The first folded birds pass in the back of the room a few at a time.
            cycle = (t - 18.0 - 2.2 * i) % 23.0
            glimpse = 0.68 * quiet * ss(0.0, 1.8, cycle) * (1 - ss(4.2, 6.0, cycle)) if i < len(NINE) else 0.0
            g = max(g1, g2, glimpse)
            scatter = ss(T["storm"], T["storm"] + 2.5, t) * (1 - ss(T["chorus2"] - 1, T["chorus2"], t))
            if g < 0.001 and scatter < 0.001:
                b.ob.hide_render = True
                continue
            pace = 0.65 + 0.3 * r1
            direction = -1 if i % 2 else 1
            angle = math.tau * r2 + direction * pace * tr
            width, reach = 0.76 + 0.32 * r3, 0.26 + 0.16 * r1
            x = width * math.cos(angle)
            y = 0.51 + reach * math.sin(angle)
            z = 0.23 + 0.38 * r1 + 0.06 * math.sin(1.3 * angle + r3 * 5) + 0.1 * c2
            # The early flights stay behind the table and ease into the main flight lanes.
            early = 1 - ss(T["chorus1"] - 3.0, T["chorus1"], t)
            y += 0.30 * early
            z += 0.08 * early
            vx, vy = -direction * width * math.sin(angle), direction * reach * math.cos(angle)
            if scatter > 0:
                angle_out = math.tau * r3
                x += 1.0 * math.cos(angle_out) * scatter
                y += 0.55 * math.sin(angle_out) * scatter
                z += 0.25 * scatter
                g = max(g, scatter) * (1 - scatter)
            wings = 0.5 + 0.5 * math.sin(tr * 40.0 * pace + r2 * 9)
            heading = math.atan2(vx, -vy)
            reference = angle - (math.pi if direction > 0 else 0.0)
            # Keep the Euler turn continuous across the shutter at the atan2 branch.
            heading += math.tau * round((reference - heading) / math.tau)
            b.place(Vector((x, y, z)), heading, wings - 0.4, g,
                    bank=0.08 * direction * math.sin(angle + r1 * 4))

    def _little(self, t):
        fall = ss(T["storm"] + 6.0, T["storm"] + 8.0, t)
        lift = ss(T["hands"] + 0.3, T["hands"] + 4.0, t)
        gone = ss(T["prayer"] - 2.0, T["prayer"] + 1.0, t)
        if fall < 0.001 or gone > 0.999:
            self.little.ob.hide_render = True
            self.warm.data.energy = 0.0
            return
        rest = Vector((0.25, -0.05, 0.008))
        start = Vector((0.1, 0.25, 0.4))
        p = start.lerp(rest, fall)
        up = Vector((0.24, 0.0, 0.07))
        p = p.lerp(up, lift) + Vector((0, 0, 0.02 * math.sin(t * 2) * lift))
        p = p + Vector((0.5, 0.6, 0.3)) * gone
        wing = (-0.35 * (1 - lift)) + lift * (0.5 + 0.5 * math.sin(t * 8))
        self.little.place(p, 0.6 + 2.0 * lift, wing, 1.0, bank=(1 - lift) * 1.1 * fall)
        self.warm.location = (p.x, p.y - 0.04, p.z + 0.06)
        self.warm.data.energy = 2.5 * win(t, T["hands"] - 0.5, T["hands"] + 8.0, 1.0, 3.0)

    def _heart_frame(self, t):
        form = ss(T["climax"] + 0.2, T["emblem"], t)
        if form < 0.001:
            self.heart.hide_render = self.heart_back.hide_render = True
            for b, l in self.nine:
                b.ob.hide_render = True
                l.data.energy = 0.0
            self.heart_light.data.energy = 0.0
            return
        self.heart.hide_render = self.heart_back.hide_render = False
        s = form * (1 + 0.04 * math.sin(t * 2.0))
        self.heart.scale = (s, s, s)
        self.heart.rotation_euler = (0, 0, (1 - form) * 2.5 + 0.08 * math.sin(t * 0.5))
        self.heart.location = (0, 0.3, 0.2 + 0.01 * math.sin(t * 0.8))
        full = ss(T["love_end"] - 0.3, T["love_end"] + 1.5, t)
        hit = math.exp(-max(0.0, t - T["emblem"]) * 2.0) if t >= T["emblem"] else 0.0
        self.heart_emit.default_value = 0.35 + 0.6 * form + 1.2 * hit + 1.6 * full
        self.heart_light.data.energy = 10.0 * form + 14.0 * full
        for k, (b, l) in enumerate(self.nine):
            p, arrive, show = self.nine_pos(k, t)
            flying = 1 - arrive
            f = (0.5 + 0.5 * math.sin(t * 9 + k)) * flying + (0.45 + 0.15 * math.sin(t * 2.5 + k)) * arrive
            heading = 0.82 * math.cos(math.pi * (0.08 + 0.84 * k / 8)) * flying
            b.place(p, heading, f - 0.2, show, bank=0.05 * math.sin(t * 0.8 + k))
            l.location = p
            l.data.energy = 0.6 * show

    def _assemble_emblem(self, t):
        # The fold splits into two coloured hearts. The birds gather along the ring.
        k = ss(TCL - 1.6, TCL + 1.65, t)
        for piece in self.emblem_hearts:
            piece.hide_render = k < 0.002
        if k < 0.002 or self.heart.hide_render:
            return
        center = self.heart.location.copy()
        depth = EMBLEM_DEPTH if self.depth_composite else max(
            0.1, (center - self.cam.location).dot(self.cam.rotation_euler.to_matrix() @ Vector((0, 0, -1))))
        self.heart.scale *= max(0.002, 1 - k)
        give = ss(*HEARTS_GIVE, t) if self.depth_composite else 0.0
        birds_give = ss(*BIRDS_GIVE, t) if self.depth_composite else 0.0
        settle = 1 - 0.63 * ss(TCL - 0.65, TCL + 1.5, t)
        for i, piece in enumerate(self.emblem_hearts):
            side = 1 if i else -1
            target = kit.camera_plane(self.sc, self.cam, (0.50 + side * 0.057, 0.57), depth)
            piece.location = center.lerp(target, k)
            piece.rotation_euler = (0.14 + 0.21 * k, side * 0.18 * k, side * 0.10 * k)
            piece.scale = (k * settle * (1 - 0.06 * i) * (1 - 0.96 * give),) * 3
            piece.hide_render = give > 0.995
        for i, (bird, light) in enumerate(self.nine):
            angle = math.tau * i / len(self.nine)
            goal = kit.camera_plane(self.sc, self.cam, (0.50 + 0.115 * math.cos(angle),
                                                        0.60 + 0.115 * math.sin(angle)), depth * 0.95)
            bird.ob.location = bird.ob.location.lerp(goal, k)
            bird.ob.scale *= (1 - 0.87 * k) * (1 - 0.99 * birds_give)
            bird.ob.hide_render = bird.ob.hide_render or birds_give > 0.995
            light.location = bird.ob.location
            light.data.energy *= 1 - max(k, birds_give)
        self.heart_light.data.energy *= 1 - give

    def nine_pos(self, k, t):
        """The nine coloured birds glide into an arc round the heart and settle into a hover."""
        a = math.pi * (0.08 + 0.84 * k / 8)
        # as the closing words are written above the heart, the arc lowers and widens so no bird crosses them
        c = ss(T["pause"] - 2.6, T["pause"] - 0.6, t)
        rest = Vector((math.cos(a) * 0.36 * (1 + 0.15 * c), 0.3 + 0.03 * math.sin(a * 3),
                       0.2 + math.sin(a) * 0.24 * (1 - 0.42 * c)))
        t0 = T["climax"] + 1.2 + 0.28 * k
        arrive = flight(t, t0, t0 + 3.6)
        offset = Vector((0.95 * math.cos(a), 0.24 + 0.22 * math.sin(a * 2), 0.19 + 0.13 * math.sin(a)))
        p = rest + offset * (1 - arrive) ** 2
        p = p + Vector((0, 0, 0.008 * math.sin(t * 1.6 + k) * arrive))
        return p, arrive, ss(t0 - 0.2, t0 + 0.6, t)

    def _words(self, t):
        for w in self.words:
            a = ss(w["t_in"], w["t_in"] + 1.2, t) * (1 - ss(w["t_out"], w["t_out"] + 1.6, t))
            for o in w["obs"]:
                o.hide_render = a < 0.002
            if a < 0.002:
                w["light"].data.energy = 0.0
                continue
            for (m, lo, hi) in w["base"]:
                n = m.node_tree.nodes["Map Range"]
                n.inputs["To Min"].default_value = lo * a
                n.inputs["To Max"].default_value = hi * a
            w["light"].data.energy = w["power"] * a
            rise = 0.015 * (1 - a) + 0.004 * math.sin(t * 0.6)
            for o, z0 in zip(w["obs"], w["z0"]):
                o.location.z = z0 + rise
                kit.face_camera(o, self.cam.location)


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--end", type=int, default=1)
    p.add_argument("--outdir", default="frames")
    p.add_argument("--scale", type=float, default=0.75)     # rendered at 1440x810, scaled to 1920x1080 on encode
    p.add_argument("--samples", type=int, default=6)
    p.add_argument("--times", default="", help="comma-separated seconds instead of a frame range (review stills)")
    p.add_argument("--glow", action="store_true", help="export selected HDR emitters")
    p.add_argument("--depth", action="store_true", help="export Z and leave the world handoff to the compositor")
    p.add_argument("--motion-blur", action="store_true", help="enable a 180 degree Cycles shutter")
    p.add_argument("--instances", action="store_true", help="enable the expression colour particle instances")
    return p.parse_args(a)


def build(a):
    sc = kit.reset()
    kit.render_setup(sc, int(1920 * a.scale), int(1080 * a.scale), a.samples)
    cy = sc.cycles
    cy.seed = 7
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 3, 1, 1, 2
    cy.denoising_prefilter = "FAST"
    cy.denoising_quality = "FAST"
    sc.render.fps = FPS
    sc.render.use_persistent_data = not a.motion_blur
    sc.render.image_settings.color_depth = "8"
    film = Film()
    film.room["air"].hide_render = True           # optical glow is added during finishing
    film.depth_composite = a.depth
    if a.glow or a.depth:
        passes.setup(sc, glow=a.glow, depth=a.depth)
    if a.glow:
        film.select_emitters()
    motion = film.motion_blur() if a.motion_blur else None
    particles = film.instance_particles() if a.instances else None
    return sc, film, motion, particles


def main():
    options = args()
    passes.render_range(options, FPS, TOTAL + 1.0 if options.depth else FADE_END, build)


if __name__ == "__main__":
    main()
