"""Render Song 9 with a ModernGL plate and a Remotion typography track."""
from pathlib import Path
import json
import math
import shutil
import subprocess
import sys
import tempfile

from PIL import Image
import kit
from s09_reading import verify


HERE = Path(__file__).resolve().parent
REMOTION = HERE / "s09-remotion"


def mark_path(cfg, aspect):
    track = kit.Track(cfg["camera"])
    shape = cfg["shapes"]
    samples = sorted(set([shape["mark"][0], *[n/60 for n in
                         range(math.ceil(shape["mark"][0]*60),
                               math.ceil(shape["rise"][1]*60)+1)]]))
    result = []
    for t in samples:
        lens = kit.lens_at(track,t,aspect)
        d = -lens.pos
        z = d @ lens.f
        x = (0.5 + .5*(d @ lens.r)/(z*lens.tan*aspect))*1080*aspect
        y = (0.5 - .5*(d @ lens.u)/(z*lens.tan))*1080
        h = shape["height"]*1080/(2*z*lens.tan)
        k = kit.smooth(*shape["rise"],t)
        cx,cy,ch = shape["card"]
        result.append([t, x+(cx-x)*k, y+(cy-y)*k, h+(ch-h)*k])
    return result


def render(scene, expression_data, campaign, names, colours, logo):
    args, cfg = kit.options("s09")
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    width,height = cfg["output"]["size"]
    fps = cfg["output"]["fps"]
    first = round(args.start*fps)
    duration = cfg["output"]["seconds"]-args.start if args.seconds is None else args.seconds
    frames = round(duration*fps)
    if args.frames:
        first, end = map(int,args.frames.split(":"))
        frames = end-first
    stills = ([args.still] if args.still is not None else
              [float(t) for t in args.sheet.split(",")] if args.sheet else [])
    if not stills and frames < 1:
        raise ValueError("The Song 9 render needs a positive frame count")
    # All four expressions and their explanations are drawn by the native scene.
    # Render the bookend typography track only when the span contains one of its cues.
    if not stills:
        spans=[(w["enter"]["t"],w["exit"]["t"]+w["exit"].get("takes",1)) for w in cfg["words"]]
        spans.extend([(7.1,10.4),(cfg["shapes"]["mark"][0],cfg["output"]["seconds"])])
        if all((first+frames)/fps<=a or first/fps>=b for a,b in spans):
            kit.render("s09",scene)
            return
    if not (REMOTION/"node_modules"/"@remotion"/"renderer").exists():
        if not shutil.which("npm"):
            raise RuntimeError("Song 9 typography requires Node.js and npm")
        subprocess.run(["npm","ci","--no-audit","--no-fund"],cwd=REMOTION,check=True)
    with tempfile.TemporaryDirectory(prefix="s09-composite-",dir=output.parent) as tmp:
        root = Path(tmp)
        public = root/"public"
        public.mkdir()
        shutil.copytree(HERE/"type",public/"type")
        Image.fromarray(logo(height=750)).save(public/"emblem.png")
        plate = root/("plate.png" if stills else "plate.mp4")
        original = sys.argv
        try:
            plat_args = [original[0],str(plate),"--preset",str(args.preset),"--size",f"{width}x{height}",
                         "--fps",str(fps)]
            if args.subframes is not None:
                plat_args += ["--subframes",str(args.subframes)]
            if stills:
                plat_args += ["--sheet",",".join(str(t) for t in stills)]
            else:
                plat_args += ["--frames",f"{first}:{first+frames}"]
            sys.argv = plat_args
            kit.render("s09",scene)
        finally:
            sys.argv = original
        data = [dict(name=names[k], colour=colours[k], phrase=phrase,
                     meaning=meaning, paragraph=paragraph)
                for k,phrase,meaning,paragraph in expression_data]
        common = dict(width=width,height=height,fps=fps,frames=frames,offset=first/fps,
                      words=cfg["words"], expressions=verify(expression_data),copy=data,
                      campaign=campaign,campaignCue=cfg["puzzle"]["campaign_close"],
                      mark=cfg["shapes"]["mark"],markPath=mark_path(cfg,width/height))
        if stills:
            cols = min(4,len(stills))
            with Image.open(plate) as mosaic:
                for i in range(len(stills)):
                    x,y = i%cols*width,i//cols*height
                    mosaic.crop((x,y,x+width,y+height)).save(public/f"plate-{i}.png")
            jobs = [dict(output=str(root/f"still-{i}.png"),props=dict(
                         common, frames=1,offset=t,still=f"plate-{i}.png"))
                    for i,t in enumerate(stills)]
        else:
            typography = root/"typography"
            typography.mkdir()
            jobs = [dict(output=str(typography),props=common)]
        job = root/"jobs.json"
        job.write_text(json.dumps(dict(public=str(public),stills=bool(stills),jobs=jobs)))
        subprocess.run(["node",str(REMOTION/"render.mjs"),str(job)],cwd=REMOTION,check=True)
        if stills:
            cols = min(4,len(stills))
            result = Image.new("RGB",(cols*width,math.ceil(len(stills)/cols)*height))
            for i,item in enumerate(jobs):
                with Image.open(item["output"]) as frame:
                    result.paste(frame.convert("RGB"),(i%cols*width,i//cols*height))
            if output.suffix.lower() not in (".jpg",".jpeg",".png"):
                output = output.with_suffix(".png" if args.still is not None else ".jpg")
            result.save(output,quality=94)
        else:
            if sum(1 for _ in typography.glob("element-*.png")) != frames:
                raise RuntimeError(f"Remotion did not return all {frames} typography frames")
            composited = root/"composited.mp4"
            subprocess.run([
                "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
                "-threads", "2", "-filter_complex_threads", "2",
                "-i", str(plate), "-framerate", str(fps), "-pattern_type", "glob",
                "-i", str(typography/"element-*.png"),
                "-filter_complex", "[0:v][1:v]overlay=alpha=straight:shortest=1",
                "-an", "-c:v", "libx264", "-threads", "3", "-crf", "15", "-pix_fmt", "yuv420p",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                "-movflags", "+faststart", str(composited),
            ], check=True)
            composited.replace(output)
        print(f"Song 9 Remotion composition: {output}",flush=True)
