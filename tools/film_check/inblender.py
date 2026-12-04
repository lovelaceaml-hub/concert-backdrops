"""The part of the film check that runs inside Blender. Start it through filmcheck.py, not by hand.

It loads a film script (engine/blender/sNN_film.py on that song's branch), builds its scene once without rendering,
and then does one of three jobs:

  scan    step through the whole film and write what the camera and every piece of lettering are doing
  repeat  see whether a frame looks the same when a render part starts on it as when the part before arrives at it
  render  render a few small frames for the look sheet

A film script fits if it has FPS, TOTAL, build(options) returning (scene, film, motion, particles) and
film.frame(seconds). Songs 3, 4 and 7 do. Lettering is found by itself: every text object made with kit.lit_text.
"""
import argparse
import importlib.util
import json
import math
import sys
import time
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def options():
    p = argparse.ArgumentParser()
    p.add_argument("--film", required=True)
    p.add_argument("--mode", choices=("scan", "repeat", "render", "open"), required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--fonts", default="")
    p.add_argument("--fps", type=float, default=10.0)
    p.add_argument("--start", type=float, default=0.0)
    p.add_argument("--end", type=float, default=0.0)
    p.add_argument("--cues", default="")
    p.add_argument("--times", default="")
    p.add_argument("--part-seconds", type=float, default=2.0)
    p.add_argument("--scale", type=float, default=1 / 3)
    p.add_argument("--samples", type=int, default=0)
    p.add_argument("--gpu", action="store_true")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def load(path, fonts):
    path = Path(path).resolve()
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = mod
    spec.loader.exec_module(mod)
    kit = sys.modules.get("kit")
    if kit is not None and fonts and not Path(kit.FONTS).is_dir():
        kit.FONTS = Path(fonts)                       # the fonts folder is made on the render machines, not kept in Git
    return mod


def build(mod, scale, samples, depth=True):
    ns = argparse.Namespace(start=0, end=1, outdir="", scale=scale, samples=samples, times="", glow=False,
                            depth=depth, motion_blur=False, instances=False)
    scene, film, _, _ = mod.build(ns)
    return scene, film


def show(mod, scene, film, t):
    frame = math.floor(t * mod.FPS + 1e-6)
    scene.frame_set(frame, subframe=max(0.0, t * mod.FPS - frame))
    film.frame(t)
    bpy.context.view_layer.update()


# ------------------------------------------------------------------------------------------------ lettering
def probes(ob):
    """How a text object is brought in: a left-to-right reveal, a fade (alpha) or a light that is turned up."""
    found = []
    for mat in ob.data.materials:
        if not mat or not mat.node_tree:
            continue
        for n in mat.node_tree.nodes:
            if n.type == "MATH" and n.operation == "SUBTRACT" and n.inputs[1].is_linked and not n.inputs[0].is_linked:
                # the soft edge of the writing; when the same trace also feeds a wider colour band, the edge is the narrower
                edges = [link.to_node.inputs["From Max"].default_value for link in n.outputs[0].links
                         if link.to_node.type == "MAP_RANGE"]
                found.append(("reveal", n.inputs[0], 1.0 + (min(edges) if edges else 0.0)))
            elif n.type == "BSDF_PRINCIPLED":
                if not n.inputs["Alpha"].is_linked:
                    found.append(("alpha", n.inputs["Alpha"], 1.0))
                if not n.inputs["Emission Strength"].is_linked:
                    found.append(("light", n.inputs["Emission Strength"], None))
            elif n.type == "EMISSION" and not n.inputs["Strength"].is_linked:
                found.append(("light", n.inputs["Strength"], None))
    return found


def colours(ob):
    """The plain colours set on a text object's material (linear RGB), to compare with its expression's colour."""
    found = []
    for mat in ob.data.materials:
        if not mat or not mat.node_tree:
            continue
        for n in mat.node_tree.nodes:
            names = {"EMISSION": ("Color",), "BSDF_PRINCIPLED": ("Base Color", "Emission Color"), "MIX": ("A", "B"),
                     "RGB": ()}.get(n.type)
            if n.type == "VALTORGB":                 # a colour ramp: its stops are the lettering's colours
                found += [[round(v, 4) for v in e.color[:3]] for e in n.color_ramp.elements]
            if names is None:
                continue
            if n.type == "RGB":
                found.append(list(n.outputs[0].default_value)[:3])
            for sock in n.inputs:
                if sock.name in names and sock.type == "RGBA" and not sock.is_linked and sock.enabled:
                    found.append([round(v, 4) for v in sock.default_value[:3]])
    return found


def solid(ob, cache={}):
    """Can this object hide something? Not if it only holds mist or has no surface at all."""
    if ob.name not in cache:
        ok = False
        if ob.type in {"MESH", "CURVE", "FONT", "SURFACE", "META"}:
            mats = [m for m in getattr(ob.data, "materials", []) if m]
            ok = not mats
            for m in mats:
                if not m.node_tree:
                    ok = True
                    continue
                out = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
                if out is not None and out.inputs["Surface"].is_linked:
                    ok = True
        cache[ob.name] = ok
    return cache[ob.name]


def first_hit(scene, deps, origin, direction, reach, ignore=()):
    """The first solid, shown object along a ray, skipping hidden ones, mist and the lettering being tested."""
    origin = Vector(origin)
    travelled = 0.0
    for _ in range(12):
        left = reach - travelled
        if left <= 1e-5:
            return None, None
        hit, loc, _, _, ob, _ = scene.ray_cast(deps, origin, direction, distance=left)
        if not hit:
            return None, None
        step = (loc - origin).length
        src = ob.original if ob is not None else None
        if src is not None and src.name not in ignore and not src.hide_render and solid(src):
            return src.name, travelled + step
        travelled += step + 2e-4
        origin = loc + direction * 2e-4
    return None, None


def text_state(scene, deps, cam, ob, probe_list):
    cam_pos = cam.matrix_world.translation
    mw = ob.matrix_world
    corners = [mw @ Vector(c) for c in ob.bound_box]
    proj = [world_to_camera_view(scene, cam, c) for c in corners]
    xs, ys, zs = [p.x for p in proj], [p.y for p in proj], [p.z for p in proj]
    lo = Vector((min(c[0] for c in ob.bound_box), min(c[1] for c in ob.bound_box), 0.0))
    hi = Vector((max(c[0] for c in ob.bound_box), max(c[1] for c in ob.bound_box), 0.0))
    mid_z = 0.5 * (min(c[2] for c in ob.bound_box) + max(c[2] for c in ob.bound_box))
    centre = mw @ Vector((0.5 * (lo.x + hi.x), 0.5 * (lo.y + hi.y), mid_z))
    # how tall one line of letters is on screen (font size, as a share of the picture height)
    a = world_to_camera_view(scene, cam, centre)
    b = world_to_camera_view(scene, cam, centre + mw.to_3x3() @ Vector((0, ob.data.size, 0)))
    letter = math.hypot((b.x - a.x) * scene.render.resolution_x / scene.render.resolution_y, b.y - a.y)
    # is the lettering turned toward the camera
    normal = (mw.to_3x3() @ Vector((0, 0, 1))).normalized()
    to_cam = (cam_pos - centre).normalized()
    facing = abs(normal.dot(to_cam))
    # does anything stand between the camera and the lettering (nine points across it)
    crossed, by = 0, {}
    for u in (0.08, 0.5, 0.92):
        for v in (0.15, 0.5, 0.85):
            target = mw @ Vector((lo.x + u * (hi.x - lo.x), lo.y + v * (hi.y - lo.y), mid_z))
            d = target - cam_pos
            reach = d.length
            name, _ = first_hit(scene, deps, cam_pos, d / reach, reach - 2e-3, ignore=(ob.name,))
            if name:
                crossed += 1
                by[name] = by.get(name, 0) + 1
    return dict(box=[round(min(xs), 4), round(min(ys), 4), round(max(xs), 4), round(max(ys), 4)],
                front=min(zs) > 0, letter=round(letter, 5), facing=round(facing, 3), crossed=crossed,
                by=sorted(by, key=by.get, reverse=True)[:2],
                values=[round(float(s.default_value), 4) for _, s, _ in probe_list])


def near_distance(scene, deps, cam):
    """The closest solid thing in view, from fifteen rays spread over the picture."""
    frame = [cam.matrix_world @ v for v in cam.data.view_frame(scene=scene)]
    pos = cam.matrix_world.translation
    tr, br, bl, tl = frame
    best, what = None, None
    for i in range(5):
        for j in range(3):
            u, v = (i + 0.5) / 5, (j + 0.5) / 3
            p = tl.lerp(tr, u).lerp(bl.lerp(br, u), v)
            name, dist = first_hit(scene, deps, pos, (p - pos).normalized(), 50.0)
            if name and (best is None or dist < best):
                best, what = dist, name
    return best, what


# ------------------------------------------------------------------------------------------------ how strong the scene is
def _value(sock, depth=0):
    """A socket's number, following simple multiply, add and value nodes; anything else counts as 1."""
    if not sock.is_linked:
        try:
            return float(sock.default_value)
        except TypeError:
            return 1.0
    if depth > 4:
        return 1.0
    node = sock.links[0].from_node
    if node.type == "VALUE":
        return float(node.outputs[0].default_value)
    if node.type == "MATH" and node.operation in ("MULTIPLY", "ADD", "MAXIMUM"):
        a, b = (_value(node.inputs[i], depth + 1) for i in (0, 1))
        return a * b if node.operation == "MULTIPLY" else a + b if node.operation == "ADD" else max(a, b)
    return 1.0


def intensity(scene):
    """What the drama check compares between the quietest and the loudest moments: the lamps, the sun, the sky, the
    glow of every shown material, the light carried by glowing points (fx.Lights, fx.Stars and the like) and how many
    things are shown."""
    lamps = sun = glow = points = 0.0
    shown = 0
    mats = set()
    for ob in scene.objects:
        if ob.hide_render or not ob.visible_get():
            continue
        if ob.type == "LIGHT":
            if ob.data.type == "SUN":
                sun += ob.data.energy
            else:
                lamps += ob.data.energy
            continue
        if ob.type not in {"MESH", "CURVE", "FONT", "SURFACE", "META"}:
            continue
        shown += 1
        for slot in ob.material_slots:
            if slot.material is not None:
                mats.add(slot.material)
        if ob.type == "MESH" and "glow" in ob.data.color_attributes:
            attr = ob.data.color_attributes["glow"]
            n = len(attr.data)
            if n:
                import numpy as np
                c = np.empty(n * 4, np.float32)
                attr.data.foreach_get("color", c)
                points += float(c.reshape(-1, 4)[:, :3].max(axis=1).sum())
    for m in mats:
        if not m.node_tree:
            continue
        for n in m.node_tree.nodes:
            if n.type == "EMISSION":
                glow += _value(n.inputs["Strength"])
            elif n.type == "BSDF_PRINCIPLED":
                glow += _value(n.inputs["Emission Strength"])
    sky = 0.0
    world = scene.world
    if world and world.node_tree:
        for n in world.node_tree.nodes:
            if n.type == "BACKGROUND":
                sky += _value(n.inputs["Strength"])
    return dict(lamps=round(lamps, 3), sun=round(sun, 4), sky=round(sky, 4), glow=round(glow, 3),
                points=round(points, 3), shown=shown)


# ------------------------------------------------------------------------------------------------ the three jobs
def scan(o, mod):
    scene, film = build(mod, 0.25, 1)
    cam = scene.camera
    cues = json.loads(Path(o.cues).read_text()).get("moments", []) if o.cues else []
    texts = {}
    end = o.end or float(mod.TOTAL)
    steps = int(round((end - o.start) * o.fps)) + 1
    loud = getattr(mod, "loud", None)
    rows = []
    began = time.perf_counter()
    for k in range(steps):
        t = o.start + k / o.fps
        show(mod, scene, film, t)
        cam = scene.camera
        deps = bpy.context.evaluated_depsgraph_get()
        for ob in scene.objects:                     # films may add lettering late, so look every step
            if ob.type == "FONT" and ob.name not in texts:
                texts[ob.name] = dict(body=ob.data.body, size=ob.data.size, probes=probes(ob), colours=colours(ob),
                                      fx=bool(ob.get("fx_line")))
        q = cam.matrix_world.to_quaternion()
        p = cam.matrix_world.translation
        near, near_ob = near_distance(scene, deps, cam)
        row = dict(t=round(t, 4), cam=[round(v, 5) for v in p], rot=[round(v, 6) for v in q],
                   lens=round(cam.data.lens, 3), near=None if near is None else round(near, 4), near_ob=near_ob,
                   words={}, cues={}, scene=intensity(scene))
        if loud:
            try:
                row["loud"] = round(float(loud(t)), 4)
            except Exception:
                pass
        for name, info in texts.items():
            ob = scene.objects.get(name)
            if ob is None or ob.hide_render or not ob.visible_get():
                continue
            row["words"][name] = text_state(scene, deps, cam, ob, info["probes"])
        for c in cues:
            pt = None
            if "object" in c and scene.objects.get(c["object"]) is not None:
                pt = scene.objects[c["object"]].matrix_world.translation
            elif "point" in c:
                pt = Vector(c["point"])
            if pt is not None:
                v = world_to_camera_view(scene, cam, pt)
                row["cues"][c["name"]] = [round(v.x, 4), round(v.y, 4), round(v.z, 4)]
        rows.append(row)
        if k and k % 200 == 0:
            print(f"FILMCHECK scan {k}/{steps} at {time.perf_counter() - began:.0f} s", flush=True)
    meta = dict(film=str(Path(o.film).name), fps=o.fps, total=float(mod.TOTAL), film_fps=mod.FPS,
                fade_end=float(getattr(mod, "FADE_END", mod.TOTAL)), start=o.start, end=end,
                texts={n: dict(body=i["body"], size=i["size"], colours=i["colours"], fx=i["fx"],
                               probes=[[kind, full] for kind, _, full in i["probes"]]) for n, i in texts.items()},
                cues=cues, seconds=round(time.perf_counter() - began, 1))
    Path(o.out).mkdir(parents=True, exist_ok=True)
    (Path(o.out) / "scan.json").write_text(json.dumps(dict(meta=meta, rows=rows)))
    print(f"FILMCHECK scan done: {steps} steps, {len(texts)} text objects, {meta['seconds']} s", flush=True)


def snapshot(scene):
    bpy.context.view_layer.update()
    return {ob.name: (tuple(ob.matrix_world.translation), tuple(ob.matrix_world.to_scale()), bool(ob.hide_render))
            for ob in scene.objects}


def repeat(o, mod):
    """Arrive at a frame the way the end of a render part does, then jump straight to it the way the next part does."""
    times = [float(x) for x in o.times.split(",") if x]
    out = []
    for t in times:
        scene, film = build(mod, 0.25, 1)
        n = max(2, int(round(o.part_seconds * 30)))
        for k in range(n + 1):
            show(mod, scene, film, t - o.part_seconds + o.part_seconds * k / n)
        arrived = snapshot(scene)
        size = max((Vector(v[0]).length for v in arrived.values()), default=1.0)
        scene, film = build(mod, 0.25, 1)
        show(mod, scene, film, t)
        jumped = snapshot(scene)
        moved = []
        for name, (loc, scale, hidden) in arrived.items():
            if name not in jumped:
                continue
            loc2, scale2, hidden2 = jumped[name]
            if hidden and hidden2:
                continue
            d = (Vector(loc) - Vector(loc2)).length
            ds = (Vector(scale) - Vector(scale2)).length
            if hidden != hidden2 or d > 1e-4 or ds > 1e-4:
                moved.append(dict(name=name, moved=round(d, 5), scale=round(ds, 5), shown=[not hidden, not hidden2]))
        moved.sort(key=lambda m: -m["moved"])
        out.append(dict(t=t, objects=len(arrived), differ=len(moved), scene_size=round(size, 2), worst=moved[:12]))
        print(f"FILMCHECK repeat at {t}: {len(moved)} of {len(arrived)} objects differ", flush=True)
    Path(o.out).mkdir(parents=True, exist_ok=True)
    (Path(o.out) / "repeat.json").write_text(json.dumps(dict(part_seconds=o.part_seconds, checks=out)))


def render(o, mod):
    times = [float(x) for x in o.times.split(",") if x]
    scene, film = build(mod, o.scale, o.samples or 8, depth=False)
    if hasattr(film, "depth_composite"):
        film.depth_composite = True                  # the film's own opening and ending, as the show render makes them
    if o.gpu:
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "METAL" if sys.platform == "darwin" else "OPTIX"
            prefs.get_devices()
            for d in prefs.devices:
                d.use = True
            scene.cycles.device = "GPU"
        except Exception as error:
            print("FILMCHECK no graphics chip render:", error, flush=True)
    out = Path(o.out) / "raw"
    out.mkdir(parents=True, exist_ok=True)
    took = []
    for t in times:
        began = time.perf_counter()
        show(mod, scene, film, t)
        scene.render.filepath = str((out / (f"t{t:07.2f}.png" if round(t, 2) == t else f"t{t:09.4f}.png")).resolve())
        bpy.ops.render.render(write_still=True)
        took.append(round(time.perf_counter() - began, 2))
        print(f"FILMCHECK frame {t:.2f} s in {took[-1]} s", flush=True)
    (Path(o.out) / "render.json").write_text(json.dumps(dict(times=times, seconds=took, scale=o.scale,
                                                             samples=scene.cycles.samples,
                                                             device=scene.cycles.device)))


def open_scene(o, mod):
    """Build the film at one moment and leave it open in Blender to look around (start Blender without -b)."""
    t = float(o.times.split(",")[0]) if o.times else 0.0
    scene, film = build(mod, 0.5, 16, depth=False)
    if hasattr(film, "depth_composite"):
        film.depth_composite = True
    show(mod, scene, film, t)
    try:
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == "VIEW_3D":
                    area.spaces[0].region_3d.view_perspective = "CAMERA"
                    area.spaces[0].shading.type = "MATERIAL"
    except Exception as error:
        print("FILMCHECK view not set:", error, flush=True)
    print(f"FILMCHECK open at {t:.2f} s: {len(scene.objects)} objects", flush=True)


def main():
    o = options()
    mod = load(o.film, o.fonts)
    {"scan": scan, "repeat": repeat, "render": render, "open": open_scene}[o.mode](o, mod)


if __name__ == "__main__":
    main()
