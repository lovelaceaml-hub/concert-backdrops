"""Extract review frames from the delivered dawn masters, with no picture rerender."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path("tools").resolve()))
import drive_sync

SAMPLES = {
    10: [("Dawn", 1.0), ("Title", 13.0), ("Orchestra and reflection", 24.0),
         ("Orchestra profile", 25.5), ("Quiet passage", 75.0), ("Warm peak", 181.0),
         ("Approach to hold", 211.9), ("Closing hold", 212.1), ("Final frame", 226.9)],
    11: [("Dawn", 1.0), ("Title", 13.0), ("Quiet approach", 64.0),
         ("Lead, three-quarter", 117.35), ("Leads, profile", 120.8), ("Handoff", 124.0),
         ("Response", 126.3), ("Warm peak", 222.0),
         ("Approach to hold", 267.9), ("Closing hold", 268.1), ("Final frame", 282.9)],
}
CROPS = {
    10: {24.0: (1100, 850, 2636, 2130), 25.5: (1100, 850, 2636, 2130)},
    11: {124.0: (1510, 340, 2854, 1620), 126.3: (1510, 340, 2854, 1620)},
}


def extract(movie, seconds):
    binary = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-ss", str(seconds), "-i", str(movie),
         "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"]
    )
    return Image.open(io.BytesIO(binary)).convert("RGB")


def stats(frame):
    reduced = frame.resize((480, 270), Image.Resampling.LANCZOS)
    luma = np.asarray(reduced) @ [.2126, .7152, .0722]
    return [round(float(x), 1) for x in np.quantile(luma, [.10, .50, .90])]


def main():
    song = int(os.environ["SONG"])
    ids = json.loads(Path("tools/mgl/uhd/dawn-audit.json").read_text())[str(song)]
    work = Path("work/dawn-audit")
    work.mkdir(parents=True, exist_ok=True)
    service = drive_sync.service()
    before = drive_sync.get_id(service, ids["before"], work / "before")
    after = drive_sync.get_id(service, ids["after"], work / "after")
    place = f"Song {song} - ModernGL working files/Dawn master audit"
    report = []
    for first in range(0, len(SAMPLES[song]), 4):
        group = SAMPLES[song][first:first+4]
        sheet = Image.new("RGB", (1024, len(group)*312), "#111827")
        pen = ImageDraw.Draw(sheet)
        for row, (label, mark) in enumerate(group):
            previous, corrected = extract(before, mark), extract(after, mark)
            assert corrected.size == (3840, 2160)
            y = row*312
            for col, (heading, frame) in enumerate((("Previous", previous), ("Corrected", corrected))):
                x = col*512
                sheet.paste(frame.resize((512,288), Image.Resampling.LANCZOS),(x,y))
                pen.text((x+8,y+293),f"{heading} | {mark:07.2f} s | {label}",fill="white")
            report.append({"label":label,"seconds":mark,"previous_luma":stats(previous),
                           "corrected_luma":stats(corrected)})
            if mark in CROPS[song]:
                cropped = work / f"S{song} master native crop {mark:.2f}.jpg"
                corrected.crop(CROPS[song][mark]).save(cropped, quality=94)
                drive_sync.put(service,cropped,place)
        proof = work / f"S{song} dawn master frame comparison {1+first//4:02d}.jpg"
        sheet.save(proof,quality=88)
        drive_sync.put(service,proof,place)
    (work/"report.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
