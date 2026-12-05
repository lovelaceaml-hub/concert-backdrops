"""Produce private matched moving reviews and native-pixel torso crops."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path.cwd() / "tools"))
import drive_sync

FPS = 24
ROOT = Path("/tmp/concert-daylight")
ROOT.mkdir(exist_ok=True)


def run(*args):
    subprocess.run([str(value) for value in args], check=True)


def publish(file, version):
    api = drive_sync.service()
    file_id = drive_sync.put(api, file, "Working/" + version)
    row = api.files().get(fileId=file_id, fields="id,sha256Checksum,size,permissions(type)").execute()
    assert row["sha256Checksum"] == hashlib.sha256(file.read_bytes()).hexdigest()
    assert int(row["size"]) == file.stat().st_size and all(p["type"] != "anyone" for p in row["permissions"])
    print("PRIVATE_ROBE_REVIEW", file_id, file.name, row["sha256Checksum"], flush=True)


def match(scene, recording, windows, folder):
    api = drive_sync.service()
    before = drive_sync.get_id(api, recording, ROOT / "before.mp4")
    clips = []
    for index, (start, seconds) in enumerate(windows):
        first, last = round(start * FPS), round((start + seconds) * FPS)
        after = ROOT / f"after-{index}.mp4"
        run(sys.executable, f"scene/tools/mgl/{scene}.py", after, "--size", "768x432",
            "--fps", FPS, "--subframes", 1, "--frames", f"{first}:{last}")
        comparison = ROOT / f"{scene}-Dawn-Robes-Matched-{index+1}.mp4"
        run("ffmpeg", "-nostdin", "-v", "error", "-ss", start, "-i", before, "-i", after, "-an",
            "-filter_complex", "[0:v]fps=24,scale=768:432,setpts=PTS-STARTPTS[a];[a][1:v]hstack=shortest=1",
            "-frames:v", last-first, "-c:v", "libx264", "-crf", 17, "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", comparison)
        count = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
            "-count_frames", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", comparison], text=True)
        assert int(count.strip()) == last-first
        run("ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", comparison, "-f", "null", "-")
        publish(comparison, folder)
        sheet=ROOT / f"{scene}-Dawn-Robes-Ordered-{index+1}.jpg"
        run("ffmpeg", "-nostdin", "-v", "error", "-i", comparison, "-vf",
            "fps=1,scale=768:216,tile=2x4", "-frames:v", 1, "-q:v", 3, sheet)
        publish(sheet, folder)
        clips.append(comparison)
    if len(clips)>1:
        listing=ROOT/"shots.txt"
        listing.write_text("".join(f"file '{clip.name}'\n" for clip in clips))
        joined=ROOT/f"{scene}-Dawn-Robes-Full-Review.mp4"
        run("ffmpeg","-nostdin","-v","error","-f","concat","-safe",0,"-i",listing,
            "-c","copy","-movflags","+faststart",joined)
        publish(joined,folder)


def native(scene, times, folder):
    for index, (t, x, y, w, h) in enumerate(times):
        frame = ROOT / f"native-{index}.png"
        run(sys.executable, f"scene/tools/mgl/{scene}.py", frame, "--size", "3840x2160", "--still", t)
        crop = ROOT / f"{scene}-Dawn-Robes-Native-Crop-{index+1}.png"
        run("ffmpeg", "-nostdin", "-v", "error", "-i", frame, "-vf", f"crop={w}:{h}:{x}:{y}",
            "-frames:v", 1, crop)
        publish(crop, folder)


if __name__ == "__main__":
    spec=json.loads(os.environ["PROOF_SPECS"])
    scene=spec["song"]
    folder=f"{scene.upper()}-Dawn-Robes-Proof-{os.environ['GITHUB_RUN_ID']}/{spec['label']}"
    if spec["mode"]=="native":
        native(scene,spec["windows"],folder)
    else:
        match(scene,spec["previous"],spec["windows"],folder)
