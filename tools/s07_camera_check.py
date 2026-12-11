"""Check the Song 7 film camera over the whole song, without rendering (Blender, a few minutes on CPU).

    .tools/blender-5.2.4-linux-x64/blender -b -P tools/s07_camera_check.py

Steps the film (engine/blender/s07_film.py) every 0.1 s and reports:
  - the closest the lens comes to any lantern, the globe and the water (it must never pass through anything);
  - the fastest the camera moves and turns (bible 0h: it always moves, slowly, with no fast cuts);
  - that "Please, after you." is wholly in the picture while it is read (at least 4 s, bible 0h).
Prints CAMERA CHECK PASS or FAIL with the reasons.
"""
import importlib.util
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.argv = sys.argv[:1]
spec = importlib.util.spec_from_file_location("s07_film", ROOT / "engine" / "blender" / "s07_film.py")
film_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(film_mod)

LANTERN_R = 0.31 * 0.62 + 0.45      # the lantern's reach (paper radius at its scale) and a margin for the lens
MAX_SPEED = 1.6                     # metres a second
MAX_TURN = 14.0                     # degrees a second

sc, film, _, _ = film_mod.build(SimpleNamespace(scale=0.25, samples=1, depth=True, glow=False, motion_blur=False,
                                                instances=False))
cam = film.cam
fails, worst = [], dict(lantern=(9e9, 0, ""), globe=(9e9, 0), water=(9e9, 0), speed=(0, 0), turn=(0, 0))
prev = None
step = 0.1
n = int(film_mod.TOTAL / step)
for k in range(n + 1):
    t = k * step
    film.frame(t)
    bpy.context.view_layer.update()
    p = cam.location.copy()
    fwd = (cam.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    if t < film_mod.TCL - 2.5:          # before the ending's lift the lanterns are on the water
        for lan in film.lanterns:
            if lan.parts[0].hide_render:
                continue
            centre = lan.root.location + Vector((0, 0, 0.16 * lan.root.scale[0] / 0.62))
            d = (centre - p).length - LANTERN_R * lan.root.scale[0] / 0.62
            if d < worst["lantern"][0]:
                worst["lantern"] = (d, t, lan.i)
    if not film.planet[0].hide_render:
        d = (film.planet[0].location - p).length - film.planet[0].scale[0]
        worst["globe"] = min(worst["globe"], (d, t))
    worst["water"] = min(worst["water"], (p.z, t))
    if prev is not None:
        v = (p - prev[0]).length / step
        a = math.degrees(fwd.angle(prev[1], 0.0)) / step
        worst["speed"] = max(worst["speed"], (v, t))
        worst["turn"] = max(worst["turn"], (a, t))
    prev = (p, fwd)
    # the words: every corner of both lines inside the picture while they are read
    for word in film.words:
        w = word["w"]
        if not w["t0"] + 1.2 <= t <= w["t1"] - 1.1:
            continue
        for part in word["parts"]:
            ob = part["ob"]
            for c in ob.bound_box:
                x, y, z = world_to_camera_view(sc, cam, ob.matrix_world @ Vector(c))
                if not (0.03 <= x <= 0.97 and 0.03 <= y <= 0.97 and z > 0):
                    fails.append(f"t={t:.1f}: {w['phrase']!r} leaves the picture ({x:.2f}, {y:.2f})")
                    break

d, t, i = worst["lantern"]
print(f"closest lantern: {d:+.2f} m clear (lantern {i}, t={t:.1f})")
print(f"closest globe:   {worst['globe'][0]:+.2f} m clear (t={worst['globe'][1]:.1f})")
print(f"lowest lens:     {worst['water'][0]:.2f} m over the water (t={worst['water'][1]:.1f})")
print(f"fastest move:    {worst['speed'][0]:.2f} m/s (t={worst['speed'][1]:.1f})")
print(f"fastest turn:    {worst['turn'][0]:.1f} deg/s (t={worst['turn'][1]:.1f})")
if d < 0:
    fails.append(f"the camera reaches lantern {i} at t={t:.1f}")
if worst["globe"][0] < 0.3:
    fails.append("the camera comes within 0.3 m of the globe")
if worst["water"][0] < 0.22:
    fails.append("the lens dips under 0.22 m over the water")
if worst["speed"][0] > MAX_SPEED:
    fails.append(f"the camera moves faster than {MAX_SPEED} m/s")
if worst["turn"][0] > MAX_TURN:
    fails.append(f"the camera turns faster than {MAX_TURN} degrees a second")
for f in dict.fromkeys(fails):
    print("  ", f)
print("CAMERA CHECK", "FAIL" if fails else "PASS")
