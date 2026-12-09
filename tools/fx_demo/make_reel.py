#!/usr/bin/env python3
"""Render the short proofs of the learned effects (engine/blender/fx.py) and join them into one reel.

    python3 tools/fx_demo/make_reel.py                 # every proof, the reel and a sheet of stills
    python3 tools/fx_demo/make_reel.py --still         # three frames of each proof only (about two minutes)
    python3 tools/fx_demo/make_reel.py --only comets,answer
    python3 tools/fx_demo/make_reel.py --cpu --scale 0.6667 --quality 1.5      # larger and cleaner, on the processor

A whole reel at that size takes many hours on one machine without a graphics chip. The cloud job
.github/workflows/fx-reel.yml renders it in parts on many machines at once and puts the reel in the Drive folder:
change tools/fx_demo/cloud-reel.json on a claude/ branch and push.

Runs on this computer's graphics chip at 640 x 360 and 24 frames a second: a proof reel, not a show film.
Results go to work/fx_demo/ unless --out says otherwise.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def find(cands, what):
    for c in cands:
        if c and Path(c).exists():
            return str(c)
    sys.exit(f"{what} was not found.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default=str(Path.cwd() / "work" / "fx_demo"))
    p.add_argument("--only", default="")
    p.add_argument("--still", action="store_true")
    p.add_argument("--at", default="", help="with --still: these moments instead, in seconds (1.5,3)")
    p.add_argument("--fonts", default="")
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--scale", type=float, default=1 / 3)
    p.add_argument("--cpu", action="store_true")
    p.add_argument("--force", action="store_true", help="run even when this computer is busy")
    p.add_argument("--keep", action="store_true", help="do not render again; join what is already there")
    p.add_argument("--quality", type=float, default=1.0, help="multiplies each proof's samples (2 is cleaner and twice as slow)")
    p.add_argument("--part", default="", help="render only part K of N of each proof's frames, as K/N")
    p.add_argument("--frames-only", action="store_true", help="render and stop: no sheet, no reel (for one part of a cloud job)")
    p.add_argument("--size", default="1280:720", help="the reel's width and height")
    p.add_argument("--strict", action="store_true", help="stop if any proof is missing frames (when joining parts)")
    a = p.parse_args()
    if not a.force and os.getloadavg()[0] > 50:
        sys.exit(f"This computer is busy (load {os.getloadavg()[0]:.0f}). Try later, or add --force.")
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    fonts = find([a.fonts, ROOT / "fonts", *Path.home().glob("Projects/concert-backdrops*/**/fonts")], "The fonts folder")
    frames = out / ("still" if a.still else "frames")
    if not a.keep:
        blender = find([os.environ.get("BLENDER", ""), *sorted(glob.glob(str(ROOT / ".tools/blender-*/blender"))),
                        "/Applications/Blender.app/Contents/MacOS/Blender", shutil.which("blender")], "Blender")
        cmd = ["nice", "-n", "19", blender, "-b", "--python-exit-code", "1", "-P", str(HERE / "reel.py"), "--",
               "--out", str(frames), "--fonts", fonts, "--fps", str(a.fps), "--scale", str(a.scale)]
        if a.only:
            cmd += ["--only", a.only]
        if a.still:
            cmd.append("--still")
        if a.at:
            cmd += ["--at", a.at]
        if a.part:
            cmd += ["--part", a.part]
        cmd += ["--quality", str(a.quality)]
        if not a.cpu:
            cmd.append("--gpu")
        proc = subprocess.run(cmd, capture_output=True, text=True)
        for line in proc.stdout.splitlines():
            if line.startswith("FXDEMO"):
                print("  " + line[7:])
        if proc.returncode:
            sys.exit("Blender stopped with an error:\n" + "\n".join((proc.stdout + proc.stderr).splitlines()[-25:]))
    if a.frames_only:
        return

    from PIL import Image, ImageDraw, ImageFont
    faces = {}

    def face(weight, size):
        if (weight, size) not in faces:
            try:
                faces[weight, size] = ImageFont.truetype(str(Path(fonts) / f"jost-latin-{weight}-normal.ttf"), size)
            except Exception:
                faces[weight, size] = ImageFont.load_default()
        return faces[weight, size]

    def label(im, about):
        title, _, source = about.partition("|")
        d = ImageDraw.Draw(im, "RGBA")
        w, h = im.size
        k = w / 640                                                    # the label keeps its share of any frame size
        d.rectangle((0, h - 40 * k, w, h), fill=(8, 7, 20, 170))
        d.text((10 * k, h - 37 * k), title.strip()[:96], fill=(250, 244, 232), font=face(500, round(15 * k)))
        d.text((10 * k, h - 18 * k), "learned from " + source.strip(), fill=(190, 186, 214), font=face(400, round(12 * k)))
        return im

    names = [d.name for d in sorted(frames.iterdir()) if d.is_dir() and (d / "about.txt").exists()]
    order = ["comets", "answer", "shadow", "sweep", "lettering", "ring", "reveal", "horizon", "drawing", "sparkle",
             "figure_constellation", "figure_pixels", "figure_glitter", "opening", "burst", "wave", "confetti", "rays", "gather",
             "flakes", "flourish", "earth", "lamps", "climax"]
    names.sort(key=lambda n: order.index(n) if n in order else 99)
    sheet_rows = []
    labelled = out / "labelled"
    shutil.rmtree(labelled, ignore_errors=True)
    labelled.mkdir()
    count = 0
    chosen = {n for n in a.only.split(",") if n}                       # with --only, the other folders may be old
    for name in names:
        about, seconds = (frames / name / "about.txt").read_text().splitlines()[:2]
        files = sorted((frames / name).glob("*.png"))
        short = int(float(seconds) * a.fps) - len(files)
        if short > 0 and not a.still and (not chosen or name in chosen):   # a proof with no frames at all counts too
            print(f"  {name} is missing {short} of its frames")
            if a.strict:
                sys.exit(1)
        if not files:
            continue
        picks = [files[int(len(files) * k)] for k in (0.3, 0.62, 0.9)] if len(files) > 3 else files
        sheet_rows.append((about, [Image.open(f).convert("RGB") for f in picks]))
        if a.still:
            continue
        for f in files:
            label(Image.open(f).convert("RGB"), about).save(labelled / f"{count:05d}.png")
            count += 1
    if sheet_rows:
        w, h = sheet_rows[0][1][0].size
        sheet = Image.new("RGB", (3 * w, len(sheet_rows) * h), (10, 9, 24))
        for r, (about, ims) in enumerate(sheet_rows):
            for c, im in enumerate(ims):
                sheet.paste(label(im.copy(), about) if c == 0 else im, (c * w, r * h))
        sheet.save(out / ("stills.jpg" if a.still else "sheet.jpg"), quality=88)
        print("Sheet:", out / ("stills.jpg" if a.still else "sheet.jpg"))
    if not a.still and count:
        reel = out / "effects-proof-reel.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(a.fps), "-i", str(labelled / "%05d.png"),
                        "-vf", f"scale={a.size}:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "15",
                        "-pix_fmt", "yuv420p", str(reel)], check=True)
        print(f"Reel: {reel}  ({count / a.fps:.0f} s)")


if __name__ == "__main__":
    main()
