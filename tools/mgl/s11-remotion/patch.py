"""Deliver the three-thanks patch against the exact 72-part released picture."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]
import drive_sync as drive
import parts

WORK = Path("work")
COUNT = 72
PATCH = range(27, 38)
# Slot selection used to assemble the released master in run 47546687114.
PREVIOUS_UPDATES = set(range(6)) | {10, 11, 12, 19, 20, 21} | set(range(26, 47)) | set(range(49, 54)) | set(range(65, 72))
ROOT = "Song 11 - ModernGL working files/UHD render parts"
BASE_RUN = "47515324085"
REVISED_RUN = "47518144355"
MUSIC_MASTER = "1pBusRbgSmGz-PVPcdK0DmkR4Lk1dVbF_"
TITLE = "11 Almighty God Who Knows the Future - Three Thanks - Cinematic UHD60"


def folder(index):
    run_id = os.environ["GITHUB_RUN_ID"] if index in PATCH else REVISED_RUN if index in PREVIOUS_UPDATES else BASE_RUN
    return f"{ROOT}/run-{run_id}"


def render(index):
    if index not in PATCH:
        raise ValueError(index)
    first, end = parts.frames("s11", index, COUNT, 60)
    movie = WORK / f"part{index:03}.mp4"
    subprocess.run([sys.executable, HERE / "render.py", movie, "--frames", f"{first}:{end}",
                    "--browser-executable", shutil.which("google-chrome")], check=True)
    video = parts.probe(movie)
    assert (video["width"], video["height"], video["r_frame_rate"], int(video["nb_read_packets"])) == (3840, 2160, "60/1", end-first)
    drive.put(drive.service(), movie, folder(index))


def stream_hash(path, stream):
    return subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-map", stream,
                                    "-c", "copy", "-f", "hash", "-hash", "sha256", "-"])


def finish():
    local = WORK / "parts"

    def fetch(index):
        return drive.get(drive.service(), f"part{index:03}.mp4", folder(index), local)

    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(fetch, range(COUNT)))
    service = drive.service()
    previous = drive.get_id(service, MUSIC_MASTER, WORK / "prior.mp4")
    previous_meta = service.files().get(fileId=MUSIC_MASTER, fields="description").execute()
    credits = previous_meta.get("description", "")
    if "Solar System Scope" not in credits:
        credits += ("\nNASA Earth Observatory / Reto Stöckli, NASA GSFC, Blue Marble. Earth Clouds by Solar System Scope, "
                    "CC BY 4.0, converted to grayscale and relit. https://www.solarsystemscope.com/textures/ "
                    "https://creativecommons.org/licenses/by/4.0/ Atmospheric phase functions adapted from Eric Bruneton "
                    "and INRIA (BSD). Source and notice: https://github.com/lovelaceaml-hub/concert-backdrops/blob/4a2ffb1dee7a518885b00d7548f43d79d0ccbd34/tools/mgl/data/s10/uhd/phase.glsl . Qwantani Dusk 1 (Pure Sky), Greg Zaal and Jarod Guest, Poly Haven (CC0).")
    silent, scored = [WORK / f"{TITLE}{suffix}.mp4" for suffix in ("", " - with music")]
    checked = WORK / "checked.mp4"
    parts.join(local, checked, "s11", 60, [3840, 2160])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", checked, "-map", "0:v:0", "-c", "copy",
                    "-metadata", f"comment={credits.strip()}", "-movflags", "+faststart", silent], check=True)
    assert stream_hash(checked, "0:v") == stream_hash(silent, "0:v")
    checked.unlink()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", previous, "-map", "0:v", "-map", "1:a",
                    "-c", "copy", "-movflags", "+faststart", scored], check=True)
    assert stream_hash(silent, "0:v") == stream_hash(scored, "0:v")
    assert stream_hash(scored, "0:a") == stream_hash(previous, "0:a")
    for movie in (silent, scored):
        with movie.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        fid = drive.put(service, movie, "")
        result = service.files().update(fileId=fid, body={"description": credits.strip()},
                                        fields="id,sha256Checksum,size,parents,permissions(type)").execute()
        assert result["sha256Checksum"] == digest and int(result["size"]) == movie.stat().st_size
        assert drive.FOLDER_ID in result["parents"] and all(p["type"] != "anyone" for p in result["permissions"])
        print(movie.name, fid, digest, flush=True)


if __name__ == "__main__":
    WORK.mkdir(exist_ok=True)
    if sys.argv[1] == "render":
        render(int(sys.argv[2]))
    elif sys.argv[1] == "finish":
        finish()
    else:
        raise ValueError(sys.argv[1])
