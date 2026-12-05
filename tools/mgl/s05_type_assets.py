"""Prepare the approved logo, optical title positions and camera tracks for Remotion."""
import argparse
import json
from pathlib import Path
from PIL import Image
import numpy as np

import kit
import lettering
from s05 import Scene, brand


class Layout:
    def __init__(self, stage, cfg):
        self.setup_words(stage, cfg)

    @staticmethod
    def ink_bounds(piece):
        """Measure the artwork, ignoring transparent padding around glyphs and logos."""
        mask = piece["cover"]
        y, x = np.nonzero(mask >= .30)
        dx, dy = piece["w"]/mask.shape[1], piece["h"]/mask.shape[0]
        return np.array([x.min()*dx, y.min()*dy, (x.max()+1)*dx, (y.max()+1)*dy])

    def centre_bookend(self, block, emblem_top=None):
        middle_x = self.letters.aspect*540.
        ink = [self.ink_bounds(item[0]) for item in block.items]
        for line in range(block.lines):
            row = [i for i,item in enumerate(block.items) if item[4] == line]
            left = min(block.items[i][1]+ink[i][0] for i in row)
            right = max(block.items[i][1]+ink[i][2] for i in row)
            shift = middle_x - (left+right)*.5
            for i in row:
                item = block.items[i]
                item[1] += shift
                item[6] += shift
        top = min(item[2]+bounds[1] for item,bounds in zip(block.items,ink))
        bottom = max(item[2]+bounds[3] for item,bounds in zip(block.items,ink))
        if emblem_top is not None:
            top = min(top,emblem_top)
        shift = 540. - (top+bottom)*.5
        for item in block.items:
            item[2] += shift
        left = min(item[1] for item in block.items)
        right = max(item[1]+item[0]["w"] for item in block.items)
        block.box = (left,top+shift,right,bottom+shift)
        block.pivot = (middle_x,540.)
        return shift

    def setup_words(self, stage, cfg):
        self.letters = typography = lettering.Lettering(stage)
        logo = brand.logo_rgba(height=max(80, int(520 * typography.k)))
        # The legacy block provides approved positions. Remotion supplies the actual ink.
        palette = dict.fromkeys(("cream", "white", "gold", "ink"), (1., 1., 1.))
        self.blocks = {
            spec["id"]: lettering.Block(typography, spec, palette, {"emblem": logo})
            for spec in cfg["words"]
        }
        self.emblem = typography.picture(logo, 1.)
        mark = self.ink_bounds(self.emblem)
        self.mark_offset = (mark[0]+mark[2])*.5 - self.emblem["w"]*.5
        for name in ("concert","title"):
            self.centre_bookend(self.blocks[name])
        _, y, height = cfg["shapes"]["card"]
        top = y + (mark[1]-.5)*height
        self.closing_mark_y = y + self.centre_bookend(self.blocks["card"],emblem_top=top)


def assets(out, fps):
    cfg = json.loads(Path(__file__).with_name("presets").joinpath("s05.json").read_text())
    cfg["output"].update(size=[960,540],fps=fps,subframes=1)
    stage = kit.Stage(cfg)
    scene, layout = Scene(stage,cfg), Layout(stage,cfg)
    out.mkdir(parents=True,exist_ok=True)
    Image.fromarray(brand.logo_rgba(height=1152)).save(out/"mark.png")
    layouts = {}
    for key,block in layout.blocks.items():
        rows = []
        for line,spec in enumerate(block.spec["lines"]):
            items = [item for item in block.items if item[4]==line]
            boxes = np.array([layout.ink_bounds(p)+np.tile([x,y],2) for p,x,y,*_ in items])
            lo,hi = boxes[:,:2].min(axis=0),boxes[:,2:].max(axis=0)
            rows.append(dict(spec,x=float((lo[0]+hi[0])/2),y=float((lo[1]+hi[1])/2)))
        layouts[key] = dict(enter=block.enter,exit=block.exit,rows=rows)
    frames = []
    sh = cfg["shapes"]
    cues = [*cfg["expressions"], *cfg["passages"]]
    lettering_planes = []
    for cue in cues:
        if not cue["depth"]:
            continue
        for part in cue["parts"]:
            x, y = part.get("at", cue["at"])
            # Place the ink on a fixed plane at the creek, meadow or valley bank.
            ref_t = (part["start"] + part["arrive"] + part["fade"]) * .5
            reference = scene.lens(ref_t, 1920/1080, (0,0))
            depth = cue["depth"]
            unit = 540 / (depth * reference.tan)
            centre = (reference.pos + depth * reference.f
                      + (x - 960) / unit * reference.r
                      + (540 - y) / unit * reference.u)
            lettering_planes.append((part, centre, unit, x, y, reference.r))
    words = ["Merci","Danke","Gracias","Grazie","Obrigado"]
    for i in range(round(cfg["output"]["seconds"]*fps)):
        t = i/fps
        lens = scene.lens(t,1920/1080,(0,0))
        accents,mark = [],None
        for index,(hero,start,end) in enumerate(cfg["accents"]):
            if start < t < end:
                b = scene.answer(t)[hero]
                x,y,scale,z = scene.screen_position(lens,b[:3])
                if z>5:
                    a = kit.smooth(start,start+1.5,t)*(1-kit.smooth(end-1.4,end,t))*b[7]*.72
                    accents.append([words[index],round(x,2),round(y,2),round(a,4),round(scale*b[3],2)])
        if t>=sh["mark_at"]:
            x,y,scale,_ = scene.screen_position(lens,sh["centre"])
            k = kit.smooth(sh["card_at"],sh["card_at"]+sh["card_takes"],t)
            _,_,ch = sh["card"]
            target = 960.-layout.mark_offset*ch
            mark = [round((1-k)*x+k*target,2),round((1-k)*y+k*layout.closing_mark_y,2),
                    round((1-k)*scale*sh["height"]+k*ch,2),
                    round(float(kit.smooth(sh["mark_at"],sh["mark_at"]+sh["mark_takes"],t)),4)]
        projected = {}
        for part, centre, unit, original_x, original_y, right in lettering_planes:
            if not part["start"] <= t < part["fade"] + part["leave"]:
                continue
            x, y, scale, z = scene.screen_position(lens, centre)
            if z > .5:
                projected[part["kind"]] = [
                    round(float(np.clip(x, original_x - 84, original_x + 84)), 3),
                    round(float(np.clip(y, original_y - 50, original_y + 50)), 3),
                    round(float(np.clip(scale / unit, .90, 1.10)), 4),
                    round(float(np.clip(right @ lens.u, -.035, .035)), 5),
                ]
        frames.append([accents,mark,round(scene.look("warm",t),3),projected])
    metadata = dict(fps=fps, layouts=layouts, expressions=cfg["expressions"],
                    passages=cfg["passages"], frames=frames)
    (out / "type.json").write_text(json.dumps(metadata, separators=(",", ":")), encoding="utf-8")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--fps",type=int,choices=[12,24,30,60],default=24)
    args=parser.parse_args()
    assets(args.directory,args.fps)
