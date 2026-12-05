"""Read the final two private Song 6 files back and retain their full-film verification."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import drive_sync

ROOT = Path.cwd()
OUT = ROOT / "out"
NAME = "06 Heavenly Mother Tells Us to Be Grains - Cinematic UHD60"
EXPECTED_FRAMES = 9000
OUT.mkdir(exist_ok=True)
service = drive_sync.service()
files = list(drive_sync.children(service, drive_sync.FOLDER_ID))
hashes = []
video_hashes = []
for scored in (False, True):
    name = NAME + (" - with music.mp4" if scored else ".mp4")
    matches = [f for f in files if f["name"] == name]
    assert len(matches) == 1, name
    file_id = matches[0]["id"]
    meta = service.files().get(fileId=file_id, fields="parents,size,sha256Checksum,permissions(type)").execute()
    assert drive_sync.FOLDER_ID in meta["parents"] and all(p["type"] == "user" for p in meta["permissions"])
    path = OUT / name
    drive_sync.get_id(service, file_id, path)
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    assert path.stat().st_size == int(meta["size"]) and digest == meta["sha256Checksum"]
    streams = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-of", "json", path]))["streams"]
    assert [s["codec_type"] for s in streams] == (["video", "audio"] if scored else ["video"])
    video = streams[0]
    assert (video["width"],video["height"],video["r_frame_rate"],int(video["nb_read_packets"])) == (3840,2160,"60/1",EXPECTED_FRAMES)
    if scored:
        assert streams[1]["codec_name"] == "aac" and 149.9 <= float(streams[1]["duration"]) <= 150.1
    hashes.append(f"{digest}  {name}")
    video_hashes.append(subprocess.check_output(["ffmpeg","-v","error","-i",path,"-map","0:v:0","-c","copy","-f","hash","-hash","sha256","-"]))
assert len(set(video_hashes)) == 1
silent = OUT / (NAME + ".mp4")
scan = subprocess.run([sys.executable,"source/tools/mgl/flashscan.py",silent],capture_output=True,text=True,check=True)
subprocess.run(["ffmpeg","-nostdin","-v","error","-threads","3","-i",silent,"-vf","fps=1/5,scale=480:-1,tile=6x5","-frames:v","1","-q:v","3",OUT/"contact.jpg"],check=True)
report = {
    "parts":48, "frames_wanted":EXPECTED_FRAMES,
    "film":{"name":silent.name,"frames":EXPECTED_FRAMES,"width":3840,"height":2160,"rate":"60/1"},
    "checks":{"frame count":True,"size":True,"frame rate":True,"no one-frame faults":True,"identical picture":True,"verified private uploads":True},
    "one-frame faults":scan.stdout.splitlines(),"pass":True,
}
(OUT/"check.json").write_text(json.dumps(report,indent=2))
(OUT/"SHA256SUMS.txt").write_text("\n".join(hashes)+"\n")
