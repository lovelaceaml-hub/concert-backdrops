"""Run the UHD table with Remotion ink projected onto the existing 3D folios."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from PIL import Image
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
        from p3d import brand
        Image.fromarray(brand.logo_rgba(height=520)).save(public / "emblem.png")
        pages = []
        for cue in cfg["correspondence"]:
            for i, (a,b,content) in enumerate(cue["pages"]):
                duration = b-a-.55-.40
                if duration < 4:
                    raise ValueError(f"Reading hold for {cue['name']} is too short")
                pages.append({"inputProps":{"name":cue["name"],"content":content,"main":i==0},
                              "output":str(root / f"ink-{len(pages):03}.png")})
        cfg["words"].append(dict(id="campaign", at=[960, 992],
            enter=dict(t=351.4, takes=1.5), exit=dict(t=900, takes=1),
            lines=[dict(text="Today, achieve peace through the ‘Words of Mother's Love.'",
                        font="serif", size=34, colour="cream")]))
        first = args.start
        last = cfg["output"]["seconds"] if args.seconds is None else first + args.seconds
        if args.frames:
            first, last = (int(value)/cfg["output"]["fps"] for value in args.frames.split(":"))
        if args.still is not None:
            first = last = args.still
        if args.sheet:
            samples = [float(t) for t in args.sheet.split(",")]
            first, last = min(samples), max(samples)
        titles = []
        for item in cfg["words"]:
            if item["enter"]["t"] > last or item["exit"]["t"] + item["exit"]["takes"] < first:
                continue
            if item["id"] in ("concert", "title", "card"):
                item["at"][0] = 960
            titles.append(dict(inputProps=dict(entry=item),
                               output=str(root / f"title-{item['id']}.png")))
        request = root / "remotion.json"
        request.write_text(json.dumps(dict(public=str(public), pages=pages, titles=titles)))
        subprocess.run(["node", str(TYPE / "render.mjs"), str(request)], cwd=TYPE, check=True)
        if any(not Path(page["output"]).is_file() for page in pages+titles):
            raise RuntimeError("A Remotion ink page or title was not produced")
        cfg["words"] = []
        preset = root / "preset.json"
        preset.write_text(json.dumps(cfg))
        class InkTable(scene):
            def __init__(self, stage, config):
                config["remotion_folio"] = [page["output"] for page in pages]
                super().__init__(stage, config)
                self.titles = []
                for item in titles:
                    with Image.open(item["output"]) as source:
                        rgba = source.convert("RGBA")
                        bounds = rgba.getbbox()
                        x, y, _, _ = bounds
                        cropped = rgba.crop(bounds)
                        tex = self.letters.picture(cropped, cropped.height/2)
                    self.titles.append((item["inputProps"]["entry"], tex, x/2, y/2))

            def over(self, stage, t):
                super().over(stage, t)
                for item, tex, x, y in self.titles:
                    start, end = item["enter"], item["exit"]
                    arrive = kit.smooth(start["t"], start["t"]+start["takes"], t)
                    leave = kit.smooth(end["t"], end["t"]+end["takes"], t)
                    alpha = arrive * (1 - leave)
                    if alpha > .002:
                        self.letters.put(tex, x, y+18*(1-arrive)-11*leave, alpha=alpha)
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
