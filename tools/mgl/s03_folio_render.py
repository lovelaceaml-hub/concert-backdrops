"""Run the UHD table with Remotion ink projected onto the existing 3D folios."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import kit

HERE = Path(__file__).resolve().parent
TYPE = HERE / "s03-remotion"

def render(scene):
    args, cfg = kit.options("s03")
    if cfg["output"]["size"][0] < 3840 and os.environ.get("S03_REMOTION") != "1":
        kit.render("s03", scene)
        return
    story=json.loads((HERE / "s03_uhd_reading.json").read_text())
    for cue in cfg["correspondence"]:
        original=" ".join(item for _,_,c in cue["pages"] for item in (c if isinstance(c,list) else [c]))
        revised=story[cue["name"]]
        if original != " ".join(item[3] for item in revised):
            raise ValueError(f"Approved wording changed for {cue['name']}")
        cue["pages"]=[[a,b,{"kind":kind,"copy":copy}] for a,b,kind,copy in revised]
    if not (TYPE / "node_modules" / "remotion" / "package.json").is_file():
        subprocess.run(["npm", "ci", "--no-audit", "--no-fund"], cwd=TYPE, check=True)
    args.output.resolve().parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="s03-ink-", dir=args.output.resolve().parent) as name:
        root = Path(name)
        public = root / "public"
        shutil.copytree(HERE / "type", public / "type")
        pages = []
        for cue in cfg["correspondence"]:
            for i, (a,b,content) in enumerate(cue["pages"]):
                duration = b-a-.55-.40
                if duration < 4:
                    raise ValueError(f"Reading hold for {cue['name']} is too short")
                pages.append({"inputProps":{"name":cue["name"],"content":content,"main":i==0},
                              "output":str(root / f"ink-{len(pages):03}.png")})
        request = root / "remotion.json"
        request.write_text(json.dumps(dict(public=str(public), pages=pages)))
        subprocess.run(["node", str(TYPE / "render.mjs"), str(request)], cwd=TYPE, check=True)
        if any(not Path(page["output"]).is_file() for page in pages):
            raise RuntimeError("A Remotion ink page was not produced")
        # Native holding marks and titles share the centered projection.
        for word in cfg["words"]:
            if word["id"] in ("concert","title","card"):
                word["at"][0] = 960
        preset = root / "preset.json"
        preset.write_text(json.dumps(cfg))
        class InkTable(scene):
            def __init__(self, stage, config):
                config["remotion_folio"] = [page["output"] for page in pages]
                super().__init__(stage, config)
        original = sys.argv
        rest = iter(original[1:])
        cli = []
        for arg in rest:
            if arg == "--preset":
                next(rest)
            elif not arg.startswith("--preset="):
                cli.append(arg)
        sys.argv = [original[0], *cli, "--preset", str(preset)]
        try:
            kit.render("s03", InkTable)
        finally:
            sys.argv = original
