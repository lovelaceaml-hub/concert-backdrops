"""Sample the skinned Walk action from Quaternius' CC0 Ultimate Animated Animal Pack.
Asset source https://quaternius.com/packs/ultimateanimatedanimals.html
GLB distribution https://github.com/trebeljahr/quaternius-showcase/tree/main/public/glb/animals_pack
"""

from pathlib import Path
import bpy, numpy as np

here = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(here / "Horse_White.glb"))
arm = bpy.data.objects["AnimalArmature"]
horse = bpy.data.objects["Horse"]
for tr in arm.animation_data.nla_tracks:
    tr.mute = True
act = bpy.data.actions["AnimalArmature|Walk"]
arm.animation_data.action = act
arm.animation_data.action_slot = act.slots[0]
sc = bpy.context.scene
coords = []
for t in np.arange(84) / 3:
    sc.frame_set(int(t), subframe=t % 1)
    o = horse.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = o.to_mesh()
    m.calc_loop_triangles()
    if not coords:
        tris = np.array([tuple(tr.vertices) for tr in m.loop_triangles])
        mats = [horse.material_slots[tr.material_index].name for tr in m.loop_triangles]
    v = np.empty(len(m.vertices) * 3, "f")
    m.vertices.foreach_get("co", v)
    M = np.array(o.matrix_world)
    v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    coords.append(v[:, [0, 2, 1]])
    o.to_mesh_clear()
xyz = np.stack(coords)
s = 2.48 / np.ptp(xyz[0, :, 1])
xyz *= s
xyz[:, :, 1] -= np.median(xyz[:, :, 1].min(1))
xyz[:, :, 2] -= (np.median(xyz[:, :, 2].max(1)) + np.median(xyz[:, :, 2].min(1))) / 2
# Measure the backward stance stroke from vertices in contact with the ground.
nxt = np.roll(xyz, -1, axis=0)
lo = np.maximum(nxt[:, :, 1], xyz[:, :, 1]) < 0.10
v = (nxt[:, :, 2] - xyz[:, :, 2])[lo] * len(xyz)
step = np.median(v[v > 0])
print(
    "dimensions",
    np.ptp(xyz[0], axis=0),
    "stride length",
    step,
    "raw",
    np.percentile(v, [10, 50, 90]),
)
np.savez("/private/tmp/s11-stride/walk.npz", xyz=xyz.astype("f4"), tri=tris, mat=mats, stride=step)
