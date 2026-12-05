"""Bake Remotion typography into keyed ink for projection on Song 3's moving paper."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import subprocess
import tempfile

from PIL import Image, ImageFont

HERE = Path(__file__).resolve().parent
TYPE = HERE / "s03-remotion"
ASSETS = TYPE / "ink"
SPECS = {"name": (238, 119, "jost-latin-500-normal.ttf"),
         "quote": (360, 134, "cormorant-garamond-latin-600-italic.ttf"),
         "meaning": (367, 107, "cormorant-garamond-latin-500-normal.ttf")}


def inscriptions(cue):
    yield "name", *cue["name_at"], cue["name"]
    for quote in cue["quote"]:
        yield "quote", *quote
    yield "meaning", *cue["meaning"]
    for beat in cue.get("meaning_beats", []):
        yield "meaning", *beat
    for example in cue["examples"]:
        yield "meaning", *example


def ink_file(kind, text):
    key = hashlib.sha256((kind+"\n"+text).encode()).hexdigest()[:12]
    return ASSETS / f"{kind}-{key}.png"


def layout(kind, text):
    height, maximum, face = SPECS[kind]
    content = text.upper() if kind=="name" else (f'“{text}”' if kind=="quote" else text)
    for size in range(maximum,43,-2):
        font=ImageFont.truetype(str(HERE/"type"/face),size*2)
        lines=[""]
        for word in content.split():
            candidate=(lines[-1]+" "+word).strip()
            if lines[-1] and font.getlength(candidate)>2130:
                lines.append(word)
            else:
                lines[-1]=candidate
        leading=round(size*1.15)
        block=leading*(len(lines)-1)+size
        if block<=height-118 and all(font.getlength(line)<=2140 for line in lines):
            return dict(kind=kind, lines=lines, size=size, leading=leading,
                        top=round((height-36-block)*.50), height=height)
    raise ValueError(f"The inscription does not fit: {text}")


def bake():
    story=json.loads((HERE/"s03_uhd_reading.json").read_text())
    ASSETS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="s03-remotion-ink-") as folder:
        root=Path(folder);public=root/"public"
        shutil.copytree(HERE/"type",public/"type")
        sys.path.insert(0,str(HERE.parents[1]/"engine"))
        from p3d import brand
        Image.fromarray(brand.logo_rgba(height=520)).save(public/"emblem.png")
        preset=json.loads((HERE/"presets/s03.json").read_text())
        titles=[dict(inputProps=dict(entry=w), output=str(root/f"title-{w['id']}.png")) for w in preset['words']]
        pages=[]
        for cue in story:
            for kind,start,end,text in inscriptions(cue):
                if end-start-.85<4-1e-8: raise ValueError(f"Short reading hold at {start}")
                output=root/ink_file(kind,text).name
                pages.append(dict(inputProps=layout(kind,text),output=str(output)))
        job=root/"render.json";job.write_text(json.dumps(dict(public=str(public),pages=pages,titles=titles)))
        if not (TYPE/"node_modules/remotion").is_dir():
            subprocess.run(["npm","ci","--no-audit","--no-fund"],cwd=TYPE,check=True)
        subprocess.run(["node",str(TYPE/"render.mjs"),str(job)],cwd=TYPE,check=True)
        for page in pages:
            path=Path(page["output"])
            with Image.open(path) as src:
                rgba=src.convert("RGBA").crop((0,0,2480,2*page['inputProps']['height']))
                ink=Image.new('RGB',rgba.size);ink.paste(rgba,mask=rgba.getchannel('A'))
                channel={"name":0,"quote":1,"meaning":2}[page['inputProps']['kind']]
                bounds=ink.getchannel(channel).point(lambda v: 255 if v>220 else 0).getbbox()
                if bounds is None or bounds[2]-bounds[0]<180 or bounds[3]-bounds[1]<55:
                    raise ValueError(f"Remotion omitted the inscription on {path.name}")
                ink.save(ASSETS/path.name,optimize=True)

        positions={}
        for title in titles:
            path=Path(title['output'])
            with Image.open(path) as src:
                rgba=src.convert('RGBA');bounds=rgba.getchannel('A').getbbox()
                if not bounds or bounds[2]-bounds[0]<40: raise ValueError(f"Empty Remotion bookend: {path.name}")
                rgba.crop(bounds).save(ASSETS/path.name,optimize=True)
                positions[title['inputProps']['entry']['id']]=[bounds[0]/2,bounds[1]/2]
        active={Path(page['output']).name for page in pages+titles}
        for old in ASSETS.glob('*.png'):
            if old.name not in active: old.unlink()
        (ASSETS/'titles.json').write_text(json.dumps(positions,indent=2)+'\n')


if __name__ == "__main__":
    bake()
