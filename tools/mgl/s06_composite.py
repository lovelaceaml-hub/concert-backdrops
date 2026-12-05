"""Native Song 6 plates with frame-accurate Remotion titles and expression lettering."""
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
TYPE = HERE / "s06-remotion"

def run(*cmd, cwd=None):
    subprocess.run([str(x) for x in cmd], cwd=cwd, check=True)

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
        words = [word.copy() for word in cfg["words"]]
        for book in words:
            if book["id"] in ("concert", "title", "card"):
                book["at"] = [960, book["at"][1]]
        config = root / "plate.json"
        config.write_text(json.dumps(dict(cfg, words=[], word_planes={})))
        plate_args = [sys.argv[0], str(plate), "--preset", str(config),
                      "--frames", f"{first}:{last}", "--size", f"{width}x{height}", "--fps", str(fps)]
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
