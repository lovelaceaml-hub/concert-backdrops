"""Extract performance, title, copy and closing evidence from the published Drive master."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "source" / "tools"))
import drive_sync as drive  # noqa: E402

work = ROOT / "review"
work.mkdir(exist_ok=True)
request = json.loads((ROOT / "tools/mgl/uhd/review-request.json").read_text())
number = request["scene"][1:]
score = json.loads((ROOT / "source" / "tools/mgl" / f"s{number}-remotion" / "score.json").read_text())
service = drive.service()
master = drive.get_id(service, request["file"], work / "published.mp4")
expected = score["output"]["seconds"]
dst = f"Song {number} - ModernGL working files/Remotion"

def get_frame(seconds, width):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{seconds:.8f}", "-i", str(master),
           "-frames:v", "1", "-vf", f"scale={width}:-2", "-f", "image2pipe", "-vcodec", "png", "-"]
    return Image.open(io.BytesIO(subprocess.check_output(cmd))).convert("RGB")

def save(image, filename, quality=94):
    path = work / filename
    image.save(path, quality=quality, subsampling=0)
    drive.put(service, path, dst)

font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
subtitle = "Title (settled)"
frames = [(13.0, subtitle)]
reaction = [23.3, 24.1, 25.15] if number == "10" else [122.8, 124.8, 126.8]
frames.extend((when, "Reaction with the wording cleared") for when in reaction)
for thought in score["thoughts"]:
    start = thought["start"] + thought["enter"]
    mid = (start + thought["hold"] // 2) / 60
    frames.append((mid, f'{thought["label"] or thought["role"].capitalize()} / {thought["hold"]/60:.2f} s'))
frames.extend([(expected - 14.9, "Start of closing hold"), (expected - .1, "Closing hold")])
frames.sort()
for offset in range(0, len(frames), 8):
    rows = frames[offset:offset + 8]
    sheet = Image.new("RGB", (1280, 394 * ((len(rows) + 1) // 2)), "#13192a")
    label = ImageDraw.Draw(sheet)
    for index, (stamp, caption) in enumerate(rows):
        x, y = index % 2 * 640, index // 2 * 394
        sheet.paste(get_frame(stamp, 640), (x, y))
        label.text((x + 12, y + 365), f"{int(stamp // 60)}:{stamp % 60:06.3f}  {caption}", font=font, fill="#fff0d9")
    save(sheet, f"S{number} UHD master cue frames {offset // 8 + 1:02}.jpg")
save(get_frame(13., 1920), f"S{number} UHD master centered title.jpg")
print(json.dumps({"audited_thoughts":len(score["thoughts"]), "total_cues":len(frames), "source_drive_id":request["file"]}))
