"""Prepare the two clothed, rigged Song 5 actors with the MPFB CC0 library."""
from pathlib import Path
import sys

import addon_utils
import bpy

root = Path(sys.argv[-2]).resolve()
out = Path(sys.argv[-1])
out.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(root / "mpfb2/src"))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.utils.extension_path_user = lambda package, path="", create=False: str(root / "blender-config" / path)
assert addon_utils.enable("mpfb", default_set=True)

from mpfb.services.humanservice import HumanService
from mpfb.services.targetservice import TargetService
from mpfb.services.exportservice import ExportService

forms = [
    ("flora", .08, .56, .48, .51, "african", "young_african_female", "long01", "female_casualsuit02", "shoes02"),
    ("rowan", .95, .58, .57, .59, "asian", "young_asian_male", "short01", "male_casualsuit04", "shoes04"),
]
for name, gender, age, weight, height, race, skin, hair, outfit, shoes in forms:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    macro = TargetService.get_default_macro_info_dict()
    macro.update(gender=gender, age=age, weight=weight, height=height)
    macro["race"] = {group: (0.87 if group == race else .065) for group in macro["race"]}
    human = HumanService.create_human(macro_detail_dict=macro)
    rig = HumanService.add_builtin_rig(human, "game_engine")
    pack = root / "pack"
    HumanService.set_character_skin(str(pack / "skins" / skin / (skin + ".mhmat")), human, skin_type="GAMEENGINE")
    for directory, piece, kind in [
        ("eyes", "low-poly", "Eyes"),
        ("eyebrows", "eyebrow001", "Eyebrows"),
        ("eyelashes", "eyelashes01", "Eyelashes"),
        ("hair", hair, "Hair"),
        ("clothes", outfit, "Clothes"),
        ("clothes", shoes, "Clothes"),
    ]:
        fitted = HumanService.add_mhclo_asset(str(pack / directory / piece / (piece + ".mhclo")), human,
                                             asset_type=kind, material_type="GAMEENGINE", subdiv_levels=0)
        fitted.name = kind + "-" + piece
    human.name = "Skin-" + name
    rig.name = "Rig-" + name
    for image in bpy.data.images:
        if max(image.size) > 1024:
            factor = 1024 / max(image.size)
            image.scale(round(image.size[0]*factor), round(image.size[1]*factor))
            image.pack()
    # Freeze the fitted face and body before removing helper vertices and exporting skin weights.
    # Outfit and eye meshes were already fitted to this shape above.
    bpy.ops.object.select_all(action="DESELECT")
    human.select_set(True)
    bpy.context.view_layer.objects.active = human
    bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    # Keep the armature and weights. Bake the skin masks so the clothing has no competing surface.
    ExportService.bake_modifiers_remove_helpers(human, bake_masks=True, bake_subdiv=False,
                                                 remove_helpers=True, also_proxy=True)
    bpy.ops.export_scene.gltf(filepath=str(out / f"{name}.glb"), export_format="GLB",
                              export_morph=False, export_yup=False, export_apply=False,
                              export_animations=False, export_all_influences=False,
                              export_cameras=False, export_lights=False)
