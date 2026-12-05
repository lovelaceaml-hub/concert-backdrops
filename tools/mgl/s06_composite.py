"""Native Song 6 plates with frame-accurate Remotion titles and expression lettering."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image
import kit
from s06_reading import reading_words

HERE = Path(__file__).resolve().parent
TYPE = HERE / "s06-remotion"

def run(*cmd, cwd=None):
    subprocess.run([str(x) for x in cmd], cwd=cwd, check=True)

def projected_words(scene, cfg, first, last, fps, aspect):
    """Place the reading near the same curved field plane as the native stroke pass."""
    words, planes = reading_words(cfg)
    by_id = {word["id"]: word for word in words}
    track = kit.Track(cfg["camera"])
    for plane in planes.values():
        depth = plane["metres"]
        for key in plane["blocks"]:
            word = by_id[key]
            begin, end = word["enter"]["t"], word["exit"]["t"]
            # Nearby leaves carry the first thought; the waterline and terrace air carry later ones.
            local_depth=depth*(.73+int(key.rsplit("-",1)[-1])*.38)
            ref = scene.harvest_lens(track,(begin+end)*.5,aspect)
            px, py = word["at"]
            x, y = px/960.-1., 1.-py/540.
            bend = .07*x*x-.035*y
            anchor = ref.pos+local_depth*(ref.f*(1.+bend)+ref.tan*(ref.r*aspect*x+ref.u*y))
            positions = []
            for index in range(first,last):
                t = index/fps
                if not begin <= t <= end+word["exit"]["takes"]:
                    positions.append(None)
                    continue
                lens = scene.harvest_lens(track,t,aspect)
                delta = anchor-lens.pos
                distance = max(.02,float(delta@lens.f))
                dx = .43*np.tanh(((delta@lens.r)/(distance*lens.tan*aspect)-x)/.43)
                dy = .19*np.tanh(((delta@lens.u)/(distance*lens.tan)-y)/.19)
                x_now=x+.23*dx
                projected_cradle=float(np.dot(lens.r,ref.u))
                positions.append([round(float(960*.23*dx),3),
                                  round(float(-540*(.20*dy+.014*(1.-x_now*x_now))),3),
                                  round(2.4*np.tanh(projected_cradle*2.4),3)])
            word["positions"] = positions
    for word in words:
        if word["id"] in ("concert","title","card"):
            word["at"]=[960,word["at"][1]]
    return words


def render(scene, emblem):
    args, cfg = kit.options("s06")
    width, height = cfg["output"]["size"]
    # The existing standard-definition route remains available for comparisons.
    if args.still is not None or args.sheet or (width < 3840 and os.environ.get("S06_REMOTION") != "1"):
        kit.render("s06", scene)
        return
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    fps = cfg["output"]["fps"]
    first = round(args.start * fps)
    last = (round(cfg["output"]["seconds"] * fps) if args.seconds is None
            else first + round(args.seconds * fps))
    if args.frames:
        first, last = map(int, args.frames.split(":"))
    count = last - first
    if count < 1:
        raise ValueError("Song 6 needs at least one output frame")
    if not (TYPE / "node_modules" / "remotion" / "package.json").is_file():
        run("npm", "ci", "--no-audit", "--no-fund", cwd=TYPE)
    with tempfile.TemporaryDirectory(prefix="s06-composite-", dir=output.parent) as directory:
        root = Path(directory)
        plate = root / "plate.mp4"
        final = root / "final.mp4"
        public = root / "public"
        public.mkdir()
        shutil.copytree(HERE / "type", public / "type")
        Image.fromarray(emblem(height=750)).save(public / "emblem.png")
        words = projected_words(scene, cfg, first, last, fps, width / height)
        config = root / "plate.json"
        config.write_text(json.dumps(dict(cfg, words=[], word_planes={})))
        plate_args = [sys.argv[0], str(plate), "--preset", str(config),
                      "--frames", f"{first}:{last}", "--size", f"{width}x{height}", "--fps", str(fps)]
        if args.subframes:
            plate_args.extend(["--subframes",str(args.subframes)])
        original = sys.argv
        try:
            sys.argv = plate_args
            kit.render("s06", scene)
        finally:
            sys.argv = original
        images = root / "ink"
        images.mkdir()
        props = dict(width=width, height=height, fps=fps, frames=count, offset=first / fps, words=words)
        request = root / "job.json"
        request.write_text(json.dumps(dict(public=str(public), stills=False,
                                            jobs=[dict(output=str(images), props=props)])))
        run("node", TYPE / "render.mjs", request, cwd=TYPE)
        if sum(1 for _ in images.glob("element-*.png")) != count:
            raise RuntimeError("Incomplete Song 6 typography track")
        run("ffmpeg", "-nostdin", "-loglevel", "error", "-i", plate,
            "-framerate", fps, "-pattern_type", "glob", "-i", images / "element-*.png",
            "-filter_complex_threads", 2, "-filter_complex",
            "[0:v][1:v]overlay=alpha=straight:shortest=1", "-an", "-c:v", "libx264",
            "-preset", "fast", "-crf", 17, "-pix_fmt", "yuv420p", "-threads", 4,
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-movflags", "+faststart", final)
        final.replace(output)
