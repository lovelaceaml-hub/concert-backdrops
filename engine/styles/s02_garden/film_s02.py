"""Song 02, The Rose, "The Moonlit Rose Garden": the 3D film frames, rendered in Blender (Cycles on the CPU).

Builds the garden once (garden_s02.py), then for each frame sets what changes with the music (timeline_s02.py) and
renders it: the camera's glide, the warmth spreading from the first rose (on the downbeats), the first rose slowly
opening, the frozen rose that opens when Inclusiveness reaches it, the lit words, snow falling through the winter,
petals lifting in the moonlight, the glow breathing with the music, and the rise into the night sky at the end.
The 3D frames are rendered at 30 per second and interpolated to 60; the shared 2D bookends (title card, corner logo,
Earth to emblem, end card) are laid on afterwards by overlay_s02.py.

    blender -b --factory-startup -P engine/styles/s02_garden/film_s02.py -- --frames 0 30 --out work/s02_frames \
        [--res 1080p] [--samples 8]
"""
import argparse
import math
import os
import random
import sys
import time
import zlib

import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import garden_s02 as GS                          # noqa: E402
import timeline_s02 as TL                        # noqa: E402

CJK_FONTS = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
             "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
             "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"]


def drift_layer(name, n, half, height, mat, maker, seed):
    """A tiling block of falling (or rising) things: two identical copies one block apart, so moving it by
    (speed * t) modulo the block height never shows a jump."""
    rng = random.Random(seed)
    verts, faces = [], []
    for i in range(n):
        c = Vector((rng.uniform(-half, half), rng.uniform(-half, half), rng.uniform(0, height)))
        m = Matrix.Translation(c) @ Euler((rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.uniform(0, 6.3))).to_matrix().to_4x4()
        v, f = maker(rng)
        for dz in (0.0, height):
            o = len(verts)
            verts += [tuple(m @ Vector(p) + Vector((0, 0, dz))) for p in v]
            faces += [tuple(o + q for q in t) for t in f]
    ob = GS.mesh_obj(name, verts, faces, mat)
    ob["hold"] = 0.0
    return ob


class Film:
    def __init__(self):
        self.G = GS.build()
        G = self.G
        G.air.hide_render = True                                 # the still's static petals; the film's drift
        # the lit words (placed when their time comes, facing the camera)
        for k in GS.WORDS:
            G.word(k, (0, 0, -50), (0, -10, 0), size=1.0)
            G.set_word(k, 0.0)
        self.word_pos = {}
        for k, a, b, c in TL.WORDS:
            mid = b + 0.35 * (c - b)
            pos, tgt, _ = TL.camera(mid)
            # a little above the camera's line of sight, so the words float over the flowers, never behind them
            # in the upper part of the picture (camera space at the word's middle moment)
            pos, tgt, lens = TL.camera(mid)
            fwd = (Vector(tgt) - Vector(pos)).normalized()
            right = fwd.cross(Vector((0, 0, 1))).normalized()
            up = right.cross(fwd).normalized()
            dist = {"respect": 6.0, "inclusiveness": 4.2, "encouragement": 12.0}[k]
            half_h = dist * (18.0 / lens) * 0.5625                     # half the picture height at that distance
            p = Vector(pos) + fwd * dist + up * (0.42 * half_h)
            self.word_pos[k] = (p, 0.105 * dist * (30.0 / lens))
        # the frozen rose (fear): the first-ring bush nearest its spot
        sx, sy = TL.SHUT_R * math.cos(TL.SHUT_ANGLE), TL.SHUT_R * math.sin(TL.SHUT_ANGLE)
        self.shut = min(G.bushes, key=lambda b: (b[0]["cx"] - sx) ** 2 + (b[0]["cy"] - sy) ** 2)[0].name
        # snow and petals
        snow_m = G.M.emit("SnowFlake", GS.hexrgb("#EEF3FF"), 1.2)
        self.snow = [drift_layer("Snow%d" % i, 1600, 34, 18, snow_m,
                                 lambda r: GS.icosphere(r.uniform(0.012, 0.03), 0), 40 + i) for i in range(3)]
        pet_m = G.M.thaw("LiftPetal", GS.hexrgb("#FFC2CE"), GS.hexrgb("#FFB0BE"), glow=0.8, sss=0.3, frost_spark=False)
        self.petals = [drift_layer("Petals%d" % i, 650, 26, 12, pet_m,
                                   lambda r: GS.leaf(r.uniform(0.05, 0.09)), 60 + i) for i in range(3)]
        self.small = []
        for txt, t0 in TL.SMALL:
            font = "cormorant-garamond-latin-600-italic.ttf"
            path = os.path.join(GS.FONTS, font)
            if any(ord(ch) > 0x2FF for ch in txt):
                path = next((f for f in CJK_FONTS if os.path.exists(f)), None)
                if path is None:
                    continue
            cu = bpy.data.curves.new("Small", "FONT")
            cu.body = txt
            try:
                cu.font = bpy.data.fonts.load(path, check_existing=True)
            except Exception:
                continue
            cu.size = 0.55
            cu.align_x = cu.align_y = "CENTER"
            m = G.M.emit("Small_" + txt, GS.hexrgb("#FFF3DA"), 9.0)
            cu.materials.append(m)
            o = bpy.data.objects.new("Small_" + txt, cu)
            bpy.context.scene.collection.objects.link(o)
            rng = random.Random(zlib.crc32(txt.encode("utf-8")))   # the same in every part
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(6, 16)
            o["base"] = (r * math.cos(a), r * math.sin(a), rng.uniform(2.0, 4.5))
            o.hide_render = True
            self.small.append((o, m, t0))
        self.cam = GS.camera((0, -10, 2), (0, 0, 1))
        self.cam.data.dof.use_dof = True
        self.cam.data.dof.aperture_fstop = 4.0
        self.moon_m = bpy.data.materials["MoonDisc"]
        self.hero_motes = bpy.data.materials["HeroMotes"]

    def update(self, t):
        G, sc = self.G, bpy.context.scene
        L = TL.loud(t)
        beat = TL.pulse(t, TL.BEATS, 0.30)
        down = TL.pulse(t, TL.DOWNS, 0.45)
        # camera
        pos, tgt, lens = TL.camera(t)
        GS.aim(self.cam, pos, tgt)
        self.cam.data.lens = lens
        self.cam.data.dof.focus_distance = max((Vector(tgt) - Vector(pos)).length, 1.0)
        sc.view_settings.exposure = TL.exposure(t)
        # the thaw and the roses
        G.set_state(TL.love(t), soft=TL.love_soft(t), hold_shut=(self.shut, TL.shut_hold(t)))
        G.hero_key.value = TL.hero_open(t)
        G.hero_light.energy = 70 + 110 * L + 70 * down
        self.hero_motes.node_tree.nodes["Emission"].inputs[1].default_value = 12 + 30 * beat
        self.moon_m.node_tree.nodes["Emission"].inputs[1].default_value = 9.0 * TL.moon_light(t)
        # the words of light
        for k, a, b, c in TL.WORDS:
            al = TL.word_alpha(k, t)
            G.set_word(k, al)
            if al > 0.001:
                par = G.words[k][0]
                p, sz = self.word_pos[k]
                rise = 0.25 * (1.0 - TL.ss(a, b, t))                 # the letters settle as they form
                par.location = p + Vector((0, 0, rise))
                s = sz * (1.0 + 0.04 * (1.0 - TL.ss(a, b, t)))
                par.scale = (s, s, s)
                par.rotation_euler = (Vector(pos) - par.location).to_track_quat("Z", "Y").to_euler()
        for o, m, t0 in self.small:
            al = TL.window(t, t0, t0 + TL.SMALL_DUR, 1.2, 1.5)
            o.hide_render = al <= 0.002
            if al > 0.002:
                bx, by, bz = o["base"]
                o.location = (bx, by, bz + 0.25 * (t - t0))
                o.rotation_euler = (Vector(pos) - Vector(o.location)).to_track_quat("Z", "Y").to_euler()
                m.node_tree.nodes["Alpha"].outputs[0].default_value = al
        # snow falls; petals lift
        sn = TL.snow(t)
        for i, o in enumerate(self.snow):
            o.hide_render = sn <= i / 3.0 + 0.01
            o.location = (0.0, 0.0, -((0.55 + 0.2 * i) * t % 18.0))
            o.rotation_euler = (0, 0, 0.01 * t * (i + 1))
        pt = TL.petals(t)
        for i, o in enumerate(self.petals):
            o.hide_render = pt <= i / 3.0 + 0.01
            lift = (0.22 + 0.08 * i) * t * (1.0 + 0.0 * L)
            o.location = (0.6 * math.sin(0.05 * t + i), 0.0, ((lift % 12.0) - 12.0) + 0.4)
            o.rotation_euler = (0, 0, 0.02 * t * (1 + i) + 0.4 * i)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", nargs=2, type=int, required=True, help="30 fps frame range, end included")
    ap.add_argument("--out", default="work/s02_frames")
    ap.add_argument("--res", default="1080p")
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--odd", action="store_true",
                    help="render the in-between 60 fps frames (t = (f + 0.5) / 30) as h%%05d.png, for a true-60 rejoin")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    F = Film()
    GS.setup_render(a.res, a.samples)
    sc = bpy.context.scene
    sc.cycles.adaptive_threshold = 0.1
    sc.cycles.max_bounces = 2
    sc.cycles.glossy_bounces = 0
    sc.cycles.transparent_max_bounces = 4
    sc.cycles.seed = 0
    sc.cycles.use_animated_seed = False
    sc.render.image_settings.file_format = "PNG"
    f0, f1 = a.frames
    for f in range(f0, min(f1, TL.NRFRAMES - 1) + 1):
        path = os.path.join(a.out, ("h%05d.png" if a.odd else "f%05d.png") % f)
        if os.path.exists(path):
            continue
        t0 = time.time()
        F.update((f + (0.5 if a.odd else 0.0)) / TL.RFPS)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("FRAME", f, round(time.time() - t0, 1), flush=True)


if __name__ == "__main__":
    main()
