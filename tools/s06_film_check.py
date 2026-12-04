"""Song 6 film: the camera path and word checks of the render hand-off (S06-RENDER-HANDOFF.md section 3, items 2 and 3).

    blender -b -P tools/s06_film_check.py -- [--step 5] [--out work/s06-check.json]

Camera path, every 5th frame from 0 to 8,991:
  * below 1.6 m the lens is inside a cleared corridor (the furrow, the word bay, the track or the clearing);
  * nothing within 0.55 m of the lens: the hero ear, the listening row, the rim stalks, the seedling, the sprout, the
    words and their rules (from their posed vertices), and the field's ears (from every instanced foot, kept or cut by
    the same rule as the field's Geometry Nodes, with the worst lean and bow the wind can give a stalk);
  * from 124.8 on the camera is within 20 degrees of level.
Words, every frame of each word's window:
  * each line's projected box is inside the frame and the 90 % safe area while it is shown;
  * all lines are fully written and inside the safe area for at least 240 consecutive frames;
  * nothing is rendered between the lens and the line (rays to points across each line, against everything that is
    rendered at that moment, the instanced field included);
  * no corner emblem window overlaps a word.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine" / "blender"))
sys.argv = [sys.argv[0], "--"] + (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
import s06_film as F  # noqa: E402

opts = sys.argv[2:]
STEP = int(opts[opts.index("--step") + 1]) if "--step" in opts else 5
OUT = Path(opts[opts.index("--out") + 1]) if "--out" in opts else ROOT / "work" / "s06-check.json"
FPS = F.FPS
LAST = int(round(F.TOTAL * FPS))
CLEAR = 0.55
LEAN = 0.35          # most a field stalk's top moves sideways (wind 0.34 * 1.4 / 2, a gust 0.3 * 1.3, and the bow)

sc, film, _motion, _particles = F.build(F.args())
film.depth_composite = True


def inside_corridor(x, y):
    x0, x1, y0, y1 = F.FURROW
    if x0 <= x <= x1 and y0 <= y <= y1:
        return "furrow"
    if math.hypot(x - F.WORD_BAY[0], y - F.WORD_BAY[1]) <= F.WORD_BAY[2]:
        return "word bay"
    x0, x1, y0, y1 = F.TRACK
    if x0 <= x <= x1 and y0 <= y <= y1:
        return "track"
    if math.hypot(x - F.CLEARING[0], y - F.CLEARING[1]) <= F.CLEARING[2]:
        return "clearing"
    return None


def field_feet():
    """Every near-field ear's foot, from the evaluated Geometry Nodes with the camera moved far away (so none is cut
    for the lens), and the region cuts applied as in the field."""
    cam = film.cam
    keep = cam.location.copy()
    cam.location = (0, 0, 5000)
    sc.frame_set(0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    feet = []
    for inst in dg.object_instances:
        if inst.is_instance and inst.parent and inst.parent.original.name == "Near wheat":
            feet.append(inst.matrix_world.translation[:])
    cam.location = keep
    return np.array(feet)


def pose(t):
    frame = math.floor(t * FPS + 1e-6)
    sc.frame_set(frame, subframe=max(0.0, t * FPS - frame))
    film.frame(t)


def posed_points():
    """Posed world points of everything near the camera's path that is not instanced."""
    out = []
    obs = [film.hero, film.seedling, film.coleoptile, film.first_leaf] + [o for o, *_ in film.row]
    obs += [r["ob"] for r in film.rim]
    for word in film.words:
        obs += [p["ob"] for p in word["parts"]] + [word["rule"]]
    for ob in obs:
        if ob.hide_render:
            continue
        if ob.type == "MESH":
            n = len(ob.data.vertices)
            co = np.empty(n * 3)
            ob.data.vertices.foreach_get("co", co)
            co = co.reshape(n, 3)
        else:
            co = np.array([c[:] for c in ob.bound_box])
        m = np.array(F.mw(ob))
        out.append((ob.name, co @ m[:3, :3].T + m[:3, 3]))
    return out


def stalk_clearance(cam, feet):
    """The closest a field stalk can come to the lens: the ears the Geometry Nodes keep (stalk line at least 0.62 m
    away), each allowed to lean its top LEAN metres toward the lens."""
    d = feet[:, :2] - cam[:2]
    near = np.hypot(d[:, 0], d[:, 1]) < 2.0
    best = 99.0
    for x, y, z in feet[near]:
        dz = max(0.0, cam[2] - z - 1.05)
        if math.sqrt((x - cam[0]) ** 2 + (y - cam[1]) ** 2 + dz * dz) < 0.62:
            continue                                      # cut by the field for the lens
        s = np.linspace(0, 1, 23)
        pts = np.column_stack((np.full_like(s, x), np.full_like(s, y), z + 1.05 * s))
        dist = np.linalg.norm(pts - cam, axis=1) - LEAN * s * s
        best = min(best, float(dist.min()))
    return best


def camera_check(feet):
    worst = dict(clearance=(99.0, None, None), stalk=(99.0, None), pitch=(0.0, None))
    corridor_fail = []
    for f in range(0, LAST + 1, STEP):
        t = f / FPS
        pose(t)
        cam = np.array(film.cam.location)
        if cam[2] < 1.6 and not inside_corridor(cam[0], cam[1]):
            corridor_fail.append((f, [round(v, 3) for v in cam]))
        for name, pts in posed_points():
            d = float(np.min(np.linalg.norm(pts - cam, axis=1)))
            if d < worst["clearance"][0]:
                worst["clearance"] = (d, f, name)
        if cam[2] < 2.4:
            d = stalk_clearance(cam, feet)
            if d < worst["stalk"][0]:
                worst["stalk"] = (d, f)
        if t >= F.TCL:
            fwd = film.cam.rotation_euler.to_matrix() @ Vector((0, 0, -1))
            pitch = abs(math.degrees(math.asin(max(-1.0, min(1.0, fwd.z)))))
            if pitch > worst["pitch"][0]:
                worst["pitch"] = (pitch, f)
    return dict(
        corridor_ok=not corridor_fail, corridor_fail=corridor_fail[:20],
        nearest_object=dict(metres=round(worst["clearance"][0], 3), frame=worst["clearance"][1],
                            name=worst["clearance"][2], ok=worst["clearance"][0] >= CLEAR),
        nearest_field_stalk=dict(metres=round(worst["stalk"][0], 3), frame=worst["stalk"][1],
                                 ok=worst["stalk"][0] >= CLEAR),
        pitch_after_tcl=dict(degrees=round(worst["pitch"][0], 2), frame=worst["pitch"][1], ok=worst["pitch"][0] <= 20))


def sync_visibility():
    """Ray casts see what the viewport shows: make it match what renders now."""
    for ob in sc.objects:
        hide = ob.hide_render
        if ob.hide_get() != hide:
            ob.hide_set(hide)
    bpy.context.view_layer.update()


def blocked(word, part, dg):
    """Rays from the lens to points across the line; anything hit before the line blocks it."""
    cam = film.cam.location.copy()
    ob = part["ob"]
    lo, hi = part["box"]
    m = F.mw(ob)
    hits = []
    for u in np.linspace(0.03, 0.97, 9):
        for v in (0.3, 0.7):
            p = m @ Vector((lo[0] + (hi[0] - lo[0]) * u, lo[1] + (hi[1] - lo[1]) * v, hi[2]))
            d = p - cam
            ok, loc, _n, _i, hit, _mx = sc.ray_cast(dg, cam, d.normalized(), distance=d.length - 0.02)
            if ok and hit is not None and hit.original != ob:
                name = hit.original.name
                if name.startswith("Grains of light"):
                    continue          # the grains that settle into the letters are part of the words
                hits.append(name)
    return hits


def word_check():
    out = {}
    for word in film.words:
        w = word["w"]
        t0, t1 = w["name_in"], w["leave"][0]
        run = best = 0
        problems = []
        blockers = {}
        for f in range(int(math.ceil(t0 * FPS)), int(t1 * FPS)):
            t = f / FPS
            pose(t)
            cam = film.cam
            all_in = True
            for p in word["parts"]:
                if p["ob"].hide_render:
                    all_in = False
                    continue
                m = F.mw(p["ob"])
                lo, hi = p["box"]
                xs, ys = [], []
                for cx in (lo[0], hi[0]):
                    for cy in (lo[1], hi[1]):
                        for cz in (lo[2], hi[2]):
                            q = world_to_camera_view(sc, cam, m @ Vector((cx, cy, cz)))
                            xs.append(q.x)
                            ys.append(q.y)
                inside = min(xs) >= 0.05 and max(xs) <= 0.95 and min(ys) >= 0.05 and max(ys) <= 0.95
                if not inside and len(problems) < 6:
                    problems.append((f, p["kind"], [round(min(xs), 3), round(max(xs), 3), round(min(ys), 3),
                                                     round(max(ys), 3)]))
                written = t >= p["t0"] + p["dur"]
                all_in = all_in and inside and written
            run = run + 1 if all_in else 0
            best = max(best, run)
            if f % 10 == 0:
                sync_visibility()
                dg = bpy.context.evaluated_depsgraph_get()
                for p in word["parts"]:
                    if not p["ob"].hide_render and t >= p["t0"] + p["dur"]:
                        for name in blocked(word, p, dg):
                            blockers.setdefault(name, []).append(f)
        overlap = [win for win in F.PLAN["signature_windows"] if win[0] < t1 + 1.1 and win[1] > t0]
        out[w["key"]] = dict(window=[t0, t1], longest_full_run_frames=best, run_ok=best >= 240,
                             outside_safe_area=problems, safe_ok=not problems,
                             blocked_by={k: v[:5] for k, v in blockers.items()}, clear_ok=not blockers,
                             corner_emblem_overlap=overlap, emblem_ok=not overlap)
    return out


feet = field_feet()
print("field feet", len(feet), flush=True)
result = dict(step=STEP, camera=camera_check(feet))
print(json.dumps(result["camera"], indent=1), flush=True)
result["words"] = word_check()
print(json.dumps(result["words"], indent=1), flush=True)
ok = (result["camera"]["corridor_ok"] and result["camera"]["nearest_object"]["ok"]
      and result["camera"]["nearest_field_stalk"]["ok"] and result["camera"]["pitch_after_tcl"]["ok"]
      and all(v["run_ok"] and v["safe_ok"] and v["clear_ok"] and v["emblem_ok"] for v in result["words"].values()))
result["pass"] = ok
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(result, indent=1) + "\n")
print("CHECK", "PASS" if ok else "FAIL", flush=True)
