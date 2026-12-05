"""Keep required asset notices with the private video even when it is viewed without the PR."""
import json
from pathlib import Path
import drive_sync

SOURCES={
 3: "Leather normals and paisley from Sheen Wood Leather Sofa by Fran Calvente (CC0), updated by Eric Chadwick for Darmstadt Graphics Group GmbH (CC BY 4.0). The two maps are used on the writing surface and curtains, tinted in the scene lighting. Source: https://github.com/KhronosGroup/glTF-Sample-Assets/tree/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/SheenWoodLeatherSofa . License: https://creativecommons.org/licenses/by/4.0/",
 10: "Earth surface: NASA Earth Observatory, Reto Stöckli, NASA Goddard Space Flight Center, Blue Marble: Next Generation. Earth Clouds by Solar System Scope, used under CC BY 4.0, converted to grayscale density, filtered and re-lit with a separately evaluated cloud shadow. Source: https://www.solarsystemscope.com/textures/ . License: https://creativecommons.org/licenses/by/4.0/ . Atmospheric phase functions adapted from Eric Bruneton and INRIA. Source and BSD license: https://github.com/lovelaceaml-hub/concert-backdrops/blob/4a2ffb1dee7a518885b00d7548f43d79d0ccbd34/tools/mgl/data/s10/uhd/phase.glsl",
}
SOURCES[11]=SOURCES[10]+" Qwantani Dusk 1 (Pure Sky) photographed by Greg Zaal and processed by Jarod Guest, Poly Haven, CC0. https://polyhaven.com/a/qwantani_dusk_1_puresky"
SOURCES[0] = ("Eleven chaptered silent studies from The Words of Mother's Love That Bring Peace. "
              "The earlier film and the revised film appear side by side in ten chapters. Song 7 plays its "
              "complete revised reading and camera return. " + SOURCES[3] + " " + SOURCES[11]
              + " The garden, field and lakeshore also use CC0 environment lighting from Poly Haven. "
              "Selected lamps use Microsoft's CC0 Lantern by sbtron for Khronos. "
              "The original production rigs include MakeHuman CC0 topology and credited CMU motion. "
              "Full sources and notices: https://github.com/lovelaceaml-hub/concert-backdrops/blob/codex/uhd-s10/project-docs/research/UHD-ASSET-DECISIONS.md")
SOURCES[12] = ("The Words of Mother's Love. Eleven silent camera studies, with the earlier and revised shot at the same cue in ten chapters. "
               "The fifth chapter follows the visitor and the inscription in the revised meadow. "
               + SOURCES[3] + " " + SOURCES[11]
               + " Independent asset credits and license records: https://github.com/lovelaceaml-hub/concert-backdrops/blob/codex/uhd-s10/project-docs/research/UHD-ASSET-DECISIONS.md")
drive=drive_sync.service()
for row in json.loads(Path("tools/mgl/uhd/credit-request.json").read_text()):
 song,file_id=row
 assert song in SOURCES and drive_sync.inside_songs_folder(drive,file_id)
 meta=drive.files().get(fileId=file_id, fields="name,description,mimeType,trashed").execute()
 assert meta["mimeType"] in ("video/mp4","image/jpeg") and not meta["trashed"]
 text=SOURCES[song]
 old=meta.get("description","")
 if text not in old:
  desc=(old.rstrip()+"\n\n"+text).strip()
  after=drive.files().update(fileId=file_id,body={"description":desc},fields="description").execute()
  assert text in after["description"]
 print(meta["name"],"credited")
