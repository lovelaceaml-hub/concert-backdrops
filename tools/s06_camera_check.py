"""Check the Song 6 film camera and words over the whole song, without rendering (Blender, CPU).

    .tools/blender-5.2.4-linux-x64/blender -b -P tools/s06_camera_check.py [-- --step 5]

The checks of project-docs/concert-bible/songs/S06-RENDER-HANDOFF.md, section 3, items 2 and 3, on the interpolated
path (every 5th frame, 0 to 8,991):

  camera  - the lens is below 1.6 m only inside the furrow, word bay, track or clearing;
          - no ear, stalk, word or emblem piece within 0.55 m of the lens (the instanced field ears are taken from the
            evaluated scene once and posed with the film's gust tilt plus the largest breathing sway either way);
          - the camera pitch is within 20 degrees of level from 124.8 s on;
  words   - each of the three lines of each word is wholly inside the 90 % safe area while it is read, fully revealed
            and in frame for at least 240 consecutive frames; nothing (field ear, stalk, flower, grain) stands between
            the lens and the line; no corner emblem window overlaps a word.
Prints CAMERA CHECK PASS or FAIL and WORD CHECK PASS or FAIL with the reasons.
"""
import importlib.util
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STEP = int(argv[argv.index("--step") + 1]) if "--step" in argv else 5
TIMES = [float(x) for x in argv[argv.index("--times") + 1].split(",")] if "--times" in argv else None
sys.argv = sys.argv[:1]
spec = importlib.util.spec_from_file_location("s06_film", ROOT / "engine" / "blender" / "s06_film.py")
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)
sys.path.insert(0, str(ROOT / "engine"))
spec_bk = importlib.util.spec_from_file_location("s06_grain_bk_windows", ROOT / "engine" / "songs" / "s06_grain_bk.py")

CLEAR = 0.55
SWAY = 0.5 * 0.34 * 1.4          # the largest breathing sway (noise half-range x Wind at its peak), radians

sc, film, _, _ = F.build(SimpleNamespace(scale=0.25, samples=1, depth=True, glow=False, motion_blur=False,
                                         instances=False))
cam = film.cam


# --------------------------------------------------------------------------------- the field ears, from the scene
def capture_field():
    """Feet, yaw-and-scale matrices and prototype outlines of every instanced field ear, with no wind and the camera
    far away (so nothing is deleted round it)."""
    cam.location = (0, 0, 500)
    for f in film.fields:
        f.wind.default_value = 0.0
        for g in f.gusts:
            g["strength"].default_value = 0.0
    film.blades.grow.default_value = 1.0
    film.shoot_ears.grow.default_value = 1.0
    film.blades.object.hide_render = film.shoot_ears.object.hide_render = False
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    outline = {}
    feet, mats, kinds, owner = [], [], [], []
    names = {f.object.name: k for k, f in enumerate(film.fields)}
    for inst in dg.object_instances:
        if not inst.is_instance or inst.parent is None:
            continue
        k = names.get(inst.parent.original.name)
        if k is None:
            continue
        proto = inst.object.original
        if proto.name not in outline:
            co = np.array([v.co[:] for v in proto.data.vertices])
            top = co[np.argmax(co[:, 2])]
            far = co[np.argmax(np.hypot(co[:, 0], co[:, 1]) + 0.2 * co[:, 2])]
            outline[proto.name] = np.array([(0, 0, 0), (0, 0, top[2] * 0.6), top, far])
        m = np.array(inst.matrix_world)
        feet.append(m[:3, 3])
        mats.append(m[:3, :3])
        kinds.append(proto.name)
        owner.append(k)
    feet = np.array(feet)
    mats = np.array(mats)
    pts = np.array([outline[n] for n in kinds])                  # (n, 4, 3) local outline points
    return feet, mats, pts, np.array(owner)


FEET, MATS, OUTL, OWNER = capture_field()
NEAR_CLEAR = np.array([f.near_clear for f in film.fields])
print(f"field ears captured: {len(FEET)}")


def gust_np(t, x, y):
    """The film's gust tilt (F.gust_push) for many points at once."""
    tx = np.zeros_like(x)
    ty = np.zeros_like(x)
    for g in F.gust_state(t):
        r = np.hypot(x - g["cx"], y - g["cy"])
        push = np.exp(-0.06 * (r - g["front"]) ** 2) * g["strength"] * 0.30
        tx += -g["dy"] * push
        ty += g["dx"] * push
    return tx, ty


def rot_xy(ax, ay):
    """Ry(ay) @ Rx(ax) for arrays of angles: (n, 3, 3)."""
    ca, sa, cb, sb = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay)
    z, o = np.zeros_like(ax), np.ones_like(ax)
    rx = np.stack([np.stack([o, z, z], -1), np.stack([z, ca, -sa], -1), np.stack([z, sa, ca], -1)], -2)
    ry = np.stack([np.stack([cb, z, sb], -1), np.stack([z, o, z], -1), np.stack([-sb, z, cb], -1)], -2)
    return ry @ rx


def grow_of(t, own):
    grow = np.ones(len(own))
    grow[own == 2] = 0.35 * F.ss(47.0, 58.0, t)
    grow[own == 3] = 0.9 * F.ss(57.0, 68.0, t)
    return grow


def ears_near(t, p, radius):
    """Outlines (n, 4, 3) in world space of the instanced ears whose feet are within radius (horizontally) of p, as
    the Geometry Nodes leave them at time t (deleted near the lens, grown), with the largest sway either way."""
    d = np.hypot(FEET[:, 0] - p[0], FEET[:, 1] - p[1])
    sel = np.where(d < radius)[0]
    if len(sel) == 0:
        return np.zeros((0, 4, 3))
    c = np.array(cam.location)
    dc = np.hypot(FEET[sel, 0] - c[0], FEET[sel, 1] - c[1])
    full = np.linalg.norm(FEET[sel] - c, axis=1)
    grow = grow_of(t, OWNER[sel])
    x0, x1, y0, y1 = F.RESPECT_TRIM                   # the shorter wheat before the Respect words (near field)
    trim = (OWNER[sel] == 0) & (FEET[sel, 0] > x0) & (FEET[sel, 0] < x1) & (FEET[sel, 1] > y0) & (FEET[sel, 1] < y1)
    grow[trim] *= 1.0 - (1.0 - F.TRIM_SCALE) * (1.0 - F.ss(*F.REGROW, t))
    keep = (full >= 0.55) & ~((dc < NEAR_CLEAR[OWNER[sel]]) & (c[2] < 1.8)) & (grow > 1e-3)
    sel, grow = sel[keep], grow[keep]
    if len(sel) == 0:
        return np.zeros((0, 4, 3))
    feet = FEET[sel]
    local = np.einsum("nij,nkj->nki", MATS[sel], OUTL[sel]) * grow[:, None, None]
    gx, gy = gust_np(t, feet[:, 0], feet[:, 1])
    out = []
    for ax, ay in ((SWAY, 0), (-SWAY, 0), (0, SWAY), (0, -SWAY)):
        r = rot_xy(gx + ax, gy + ay)
        out.append(np.einsum("nij,nkj->nki", r, local) + feet[:, None, :])
    return np.concatenate(out, axis=0)


def seg_dist(p, a, b):
    """Distance from point p to segments a-b (arrays (n, 3))."""
    ab = b - a
    u = np.clip(np.einsum("ij,ij->i", p - a, ab) / np.maximum(1e-12, np.einsum("ij,ij->i", ab, ab)), 0, 1)
    return np.linalg.norm(a + ab * u[:, None] - p, axis=1)


def seg_seg_close(a0, a1, b0, b1, tol):
    """True where segment b (arrays) passes within tol of the single segment a0-a1 (sampled along b)."""
    hit = np.zeros(len(b0), bool)
    for u in np.linspace(0, 1, 9):
        q = b0 + (b1 - b0) * u
        hit |= seg_dist_line(q, a0, a1) < tol
    return hit


def seg_dist_line(q, a, b):
    ab = b - a
    u = np.clip((q - a) @ ab / max(1e-12, ab @ ab), 0, 1)
    return np.linalg.norm(a + np.outer(u, ab) - q, axis=1)


def mesh_points(ob, step=12):
    co = np.array([v.co[:] for v in ob.data.vertices])[::step]
    return co


ROW_PTS = {id(r["ob"].data): mesh_points(r["ob"]) for r in film.row}
RIM_PTS = {id(r["ob"].data): mesh_points(r["ob"]) for r in film.rim_stalks}
HERO_IDX = np.arange(0, len(film.hero_basis), 6)
SPROUT = mesh_points(film.sprout, 2)
SEEDLING = mesh_points(film.seedling, 2)


def world(ob, pts):
    m = np.array(ob.matrix_world)
    return pts @ m[:3, :3].T + m[:3, 3]


def objects_points(t):
    """World points of every hero-detail object at time t: (name, points)."""
    out = [("hero ear", film.hero_points(t, HERO_IDX))]
    for r in film.row:
        out.append((r["ob"].name, world(r["ob"], ROW_PTS[id(r["ob"].data)])))
    for r in film.rim_stalks:
        out.append((r["ob"].name, world(r["ob"], RIM_PTS[id(r["ob"].data)])))
    if not film.sprout.hide_render:
        out.append(("sprout", world(film.sprout, SPROUT)))
    out.append(("seedling", world(film.seedling, SEEDLING)))
    return out


def box_dist(ob, p):
    """Distance from p to an object's bounding box."""
    inv = ob.matrix_world.inverted()
    q = inv @ Vector(p)
    bb = np.array([c[:] for c in ob.bound_box])
    lo, hi = bb.min(axis=0), bb.max(axis=0)
    c = np.clip(np.array(q), lo, hi)
    return (ob.matrix_world @ Vector(c) - Vector(p)).length


# --------------------------------------------------------------------------------- the walk
fails, notes = [], []
worst = dict(low=(9e9, 0), ear=(9e9, 0, ""), obj=(9e9, 0, ""), word=(9e9, 0, ""), emblem=(9e9, 0, ""),
             pitch=(0.0, 0), speed=(0.0, 0), turn=(0.0, 0))
reading = {}                    # (word, line) -> list of (frame, inside, clear)
prev = None
nframes = int(round(F.TOTAL * F.FPS))
for f in ([round(x * F.FPS) for x in TIMES] if TIMES else range(0, nframes + 1, STEP)):
    t = f / F.FPS
    film.frame(t)
    sc.frame_set(f)
    film.frame(t)
    bpy.context.view_layer.update()
    p = np.array(cam.location)
    fwd = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
    if p[2] < 1.6 and not F.in_corridor(p[0], p[1]):
        fails.append(f"t={t:.2f}: the lens is {p[2]:.2f} m up outside the corridors at ({p[0]:.2f}, {p[1]:.2f})")
    worst["low"] = min(worst["low"], (p[2], t))
    # instanced ears near the lens
    ears = ears_near(t, p, 2.5)
    if len(ears):
        dmin = min(seg_dist(p, ears[:, k], ears[:, k + 1]).min() for k in range(3))
        if dmin < worst["ear"][0]:
            worst["ear"] = (dmin, t, "field ear")
        if dmin < CLEAR:
            fails.append(f"t={t:.2f}: a field ear {dmin:.2f} m from the lens")
    for name, pts in objects_points(t):
        dmin = float(np.min(np.linalg.norm(pts - p, axis=1)))
        if dmin < worst["obj"][0]:
            worst["obj"] = (dmin, t, name)
        if dmin < CLEAR:
            fails.append(f"t={t:.2f}: {name} {dmin:.2f} m from the lens")
    for word in film.words:
        for part in word["parts"]:
            if part["ob"].hide_render:
                continue
            dmin = box_dist(part["ob"], p)
            if dmin < worst["word"][0]:
                worst["word"] = (dmin, t, part["ob"].name)
            if dmin < CLEAR:
                fails.append(f"t={t:.2f}: {part['ob'].name} {dmin:.2f} m from the lens")
    for piece in [c["ob"] for c in film.currents + film.swirl] + [film.planet]:
        if piece.hide_render:
            continue
        dmin = (piece.location - Vector(p)).length - (piece.scale[0] if piece is film.planet else 0.0)
        if dmin < worst["emblem"][0]:
            worst["emblem"] = (dmin, t, piece.name)
        if dmin < CLEAR:
            fails.append(f"t={t:.2f}: {piece.name} {dmin:.2f} m from the lens")
    if t >= F.TCL:
        pitch = abs(math.degrees(math.asin(max(-1.0, min(1.0, fwd.z)))))
        worst["pitch"] = max(worst["pitch"], (pitch, t))
        if pitch > 20:
            fails.append(f"t={t:.2f}: the camera pitch is {pitch:.1f} degrees from level after TCL")
    if prev is not None:
        dt = STEP / F.FPS
        worst["speed"] = max(worst["speed"], (float(np.linalg.norm(p - prev[0])) / dt, t))
        worst["turn"] = max(worst["turn"], (math.degrees(fwd.angle(prev[1], 0.0)) / dt, t))
    prev = (p, fwd)
    # the words: each line in the safe area, revealed, and clear of anything between it and the lens
    for word in film.words:
        w = word["w"]
        for j, part in enumerate(word["parts"]):
            ob = part["ob"]
            if ob.hide_render:
                continue
            revealed = t >= part["t_in"] + part["dur"] and t < w["leave"][0]
            if not revealed:
                continue
            corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
            inside = True
            proj = [world_to_camera_view(sc, cam, c) for c in corners]
            for x, y, z in proj:
                if not (0.05 <= x <= 0.95 and 0.05 <= y <= 0.95 and z > 0):
                    inside = False
            if not inside:
                xs, ys = [q[0] for q in proj], [q[1] for q in proj]
                notes.append(f"t={t:.2f}: {ob.name} spans x {min(xs):.2f} to {max(xs):.2f}, "
                             f"y {min(ys):.2f} to {max(ys):.2f}")
            # sight lines from the lens to a grid over the line's face (13 across, 3 down), so a thin stalk between
            # two sample points cannot slip through: the grid spacing is under the width of an ear's head as seen
            bb = np.array([c[:] for c in corners])
            centre = bb.mean(axis=0)
            lo, hi = np.array(ob.bound_box[0]), np.array(ob.bound_box[6])
            mw = np.array(ob.matrix_world)
            grid = [mw[:3, :3] @ np.array((lo[0] + (hi[0] - lo[0]) * i / 12, lo[1] + (hi[1] - lo[1]) * j / 2,
                                           0.5 * (lo[2] + hi[2]))) + mw[:3, 3] for i in range(13) for j in range(3)]
            clear = True
            blockers = ears_near(t, (p + centre) / 2, 0.6 * float(np.linalg.norm(centre - p)) + 1.0)
            objs = objects_points(t)
            blocked = {}
            for e in grid:
                a1 = p + (e - p) * 0.97
                if len(blockers):
                    for k in range(3):
                        if seg_seg_close(p, a1, blockers[:, k], blockers[:, k + 1], 0.02).any():
                            blocked["field ear"] = blocked.get("field ear", 0) + 1
                            break
                for name, pts in objs:
                    if (seg_dist_line(pts, p, a1) < 0.015).any():
                        blocked[name] = blocked.get(name, 0) + 1
            if blocked:
                clear = False
                notes.append(f"t={t:.2f}: {ob.name} sight lines crossed: {blocked}")
            reading.setdefault(ob.name, []).append((f, inside, clear))

print(f"lowest lens:      {worst['low'][0]:.2f} m (t={worst['low'][1]:.2f})")
print(f"closest field ear: {worst['ear'][0]:.2f} m (t={worst['ear'][1]:.2f})")
print(f"closest stalk:    {worst['obj'][0]:.2f} m ({worst['obj'][2]}, t={worst['obj'][1]:.2f})")
print(f"closest word:     {worst['word'][0]:.2f} m ({worst['word'][2]}, t={worst['word'][1]:.2f})")
print(f"closest emblem:   {worst['emblem'][0]:.2f} m ({worst['emblem'][2]}, t={worst['emblem'][1]:.2f})")
print(f"pitch after TCL:  {worst['pitch'][0]:.1f} degrees at most (t={worst['pitch'][1]:.2f})")
print(f"fastest move:     {worst['speed'][0]:.2f} m/s (t={worst['speed'][1]:.2f})")
print(f"fastest turn:     {worst['turn'][0]:.1f} deg/s (t={worst['turn'][1]:.2f})")
cam_fails = list(fails)
print("CAMERA CHECK", "PASS" if not cam_fails else "FAIL")
for line in cam_fails[:40]:
    print("  ", line)
if len(cam_fails) > 40:
    print(f"   ... and {len(cam_fails) - 40} more")

word_fails = []
for name, rows in reading.items():
    best = run = 0
    first_bad = None
    for f, inside, clear in rows:
        if inside and clear:
            run += STEP
            best = max(best, run)
        else:
            run = 0
            first_bad = first_bad or (f, inside, clear)
    print(f"{name:<22} readable {best:4d} consecutive frames ({best / F.FPS:.1f} s)"
          + ("" if first_bad is None else f"; first not readable at frame {first_bad[0]} "
                                          f"(in safe area {first_bad[1]}, clear {first_bad[2]})"))
    if best < 240:
        word_fails.append(f"{name}: readable for only {best} consecutive frames")
for w in film.words:
    for part in w["parts"]:
        if part["ob"].name not in reading:
            word_fails.append(f"{part['ob'].name}: never fully revealed in frame")
bk = {}
text = (ROOT / "engine" / "songs" / "s06_grain_bk.py").read_text()
exec(text[text.index("SIGNATURE_WINDOWS"):text.index("\n", text.index("SIGNATURE_WINDOWS"))], {}, bk)
for a, b in bk["SIGNATURE_WINDOWS"]:
    for w in F.WORDS:
        if a < w["leave"][1] and w["name_in"] < b:
            word_fails.append(f"corner emblem window {a} to {b} overlaps {w['key']}")
print("corner emblem windows:", bk["SIGNATURE_WINDOWS"])
for n in sorted(set(notes))[:40]:
    print("  note:", n)
print("WORD CHECK", "PASS" if not word_fails else "FAIL")
for line in word_fails:
    print("  ", line)
