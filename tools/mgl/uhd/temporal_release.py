"""Render and deliver the temporal reading edition on the standard cloud CPU workers."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np


ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/mgl")]
import drive_sync as drive
import parts

REQUEST = json.loads((ROOT / "tools/mgl/uhd/temporal_request.json").read_text())
SCENE = REQUEST["scene"]
PARTS = REQUEST["parts"]
TITLE = REQUEST["name"]
WORK = ROOT / "work" / "temporal"
NATIVE = [3840, 2160]


def run(*args):
    subprocess.run([str(arg) for arg in args], check=True)


def directory():
    return f"Song {TITLE[:2]} - ModernGL working files/UHD temporal render parts/{os.environ['GITHUB_RUN_ID']}"


def prepare():
    if SCENE not in ("stars", "s02") or not 20 <= PARTS <= 120:
        raise ValueError("The request must specify the song and its segment count")
    atlas = WORK / "atlas"
    run(sys.executable, "tools/mgl/uhd/ink.py", "capture", ".", SCENE, atlas)
    run("node", "apps/editor/render-uhd-ink.mjs", atlas)
    package = WORK / "remotion-ink.zip"
    # The package contains just the Remotion masks and their coordinates.
    with ZipFile(package, "w", compression=ZIP_DEFLATED) as bundle:
        for item in [atlas / "atlas.json", *atlas.glob("page-*.png")]:
            bundle.write(item, arcname=item.name)
    drive.put(drive.service(), package, directory())
    selected = REQUEST.get("repair_parts", list(range(PARTS)))
    if sorted(set(selected)) != sorted(selected) or not all(0 <= i < PARTS for i in selected):
        raise ValueError("Every repair index must be unique and in range")
    if selected != list(range(PARTS)) and not REQUEST.get("previous_parts"):
        raise ValueError("A targeted repair needs the original private render part folder")
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print("matrix=" + json.dumps({"part": sorted(selected)}), file=output)


def render(index):
    archive = drive.get(drive.service(), "remotion-ink.zip", directory(), WORK)
    atlas = WORK / "atlas"
    with ZipFile(archive) as bundle:
        if any(Path(name).name != name or (name != "atlas.json" and not name.startswith("page-")) for name in bundle.namelist()):
            raise ValueError("The atlas package includes an unexpected path")
        bundle.extractall(atlas)
    first, stop = parts.frames(SCENE, index, PARTS, 60)
    movie = WORK / f"part{index:03}.mp4"
    run(sys.executable, "tools/mgl/uhd/ink.py", "run", ".", SCENE, atlas, movie,
        "--frames", f"{first}:{stop}", "--size", "3840x2160", "--fps", "60")
    info = parts.probe(movie)
    actual = (info["width"], info["height"], info["r_frame_rate"], int(info["nb_read_packets"]))
    if actual != (*NATIVE, "60/1", stop - first):
        raise ValueError(f"Incorrect native part {index}: {actual}")
    drive.put(drive.service(), movie, directory())


def tracks(movie):
    output = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(movie)])
    return json.loads(output)["streams"]


def picture(movie):
    return subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(movie), "-map", "0:v:0", "-c", "copy",
        "-f", "hash", "-hash", "sha256", "-"
    ]).decode().strip()



def compare_readings(silent, delivery):
    """Compare the published previous master at the same three score intervals."""
    prior = drive.get_id(drive.service(), REQUEST["comparison_master"], WORK / "previous.mp4")
    clips = []
    passages = REQUEST["comparison_passages"]
    for begin, seconds in passages:
        clip = delivery / f"compare-{len(clips)}.mp4"
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "2", "-ss", begin, "-i", prior,
            "-threads", "2", "-ss", begin, "-i", silent, "-t", seconds, "-an",
            "-filter_complex_threads", "2", "-filter_complex",
            "[0:v]fps=24,scale=800:450[left];[1:v]fps=24,scale=800:450[right];"
            "[left][right]hstack,pad=1600:494:0:44:color=0x121423,"
            "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=Previous UHD master:x=22:y=12:fontsize=19:fontcolor=white,"
            "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=The Answering Stars:x=822:y=12:fontsize=19:fontcolor=white",
            "-c:v", "libx264", "-threads", "3", "-preset", "fast", "-crf", "17", clip)
        clips.append(clip)
    edits = delivery / "screening.txt"
    edits.write_text("".join(f"file '{item.name}'\n" for item in clips))
    screening = delivery / "The Answering Stars - three matched passages.mp4"
    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", edits,
        "-c", "copy", "-movflags", "+faststart", screening)
    if int(parts.probe(screening)["nb_read_packets"]) != sum(round(seconds * 24) for _, seconds in passages):
        raise ValueError("The comparison must contain all three score intervals")
    return drive.put(drive.service(), screening, directory())

def finish():
    pieces, delivery = WORK / "parts", WORK / "delivery"
    pieces.mkdir(parents=True, exist_ok=True)
    selected = set(REQUEST.get("repair_parts", range(PARTS)))

    def retrieve(index):
        if index in selected:
            target = directory()
        else:
            target = REQUEST.get("previous_part_overrides", {}).get(str(index), REQUEST["previous_parts"])
        return drive.get(drive.service(), f"part{index:03}.mp4", target, pieces)

    with ThreadPoolExecutor(max_workers=4) as pool:
        for part in pool.map(retrieve, range(PARTS)):
            print(part.name, flush=True)

    delivery.mkdir(exist_ok=True)
    silent = delivery / (TITLE + ".mp4")
    music = delivery / (TITLE + " - with music.mp4")
    parts.join(pieces, silent, SCENE, 60, NATIVE)
    frames = parts.total(SCENE, 60)
    duration = frames / 60
    stop_music = duration - 15
    recording = drive.get_id(drive.service(), REQUEST["music"], WORK / "recording")
    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", silent, "-i", recording,
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
        "-af", f"atrim=duration={stop_music},afade=t=out:st={stop_music-.1}:d=0.1,apad=whole_dur={duration}",
        "-t", duration, "-movflags", "+faststart", music)

    if [item["codec_type"] for item in tracks(silent)] != ["video"]:
        raise ValueError("The silent master should only contain video")
    info = tracks(music)
    if [item["codec_type"] for item in info] != ["video", "audio"]:
        raise ValueError("The scored master must contain one picture and one recording")
    if round(float(info[1]["duration"]),3) != round(duration,3) or picture(silent) != picture(music):
        raise ValueError("The scored master differs from the checked picture or duration")
    samples = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", str(stop_music), "-i", str(music),
        "-t", "15", "-map", "0:a:0", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"
    ])
    audio = np.frombuffer(samples, dtype="<f4")
    peak = float(np.max(np.abs(audio), initial=0))
    if len(audio) < 719990 or peak > .0001:
        raise ValueError(f"The complete 15-second hold must be silent, measured sample peak={peak}")

    files = []
    service = drive.service()
    for movie in (music, silent):
        with movie.open("rb") as handle:
            sha = hashlib.file_digest(handle, "sha256").hexdigest()
        identity = drive.put(service, movie, "")
        remote = service.files().get(fileId=identity, fields="id,size,parents,sha256Checksum").execute()
        if drive.FOLDER_ID not in remote["parents"] or remote["sha256Checksum"] != sha:
            raise ValueError(f"Private Drive verification failed for {movie.name}")
        files.append({"id": identity, "name": movie.name, "sha256": sha})
    drive.put(service, delivery / "contact.jpg", directory())
    report = {
        "dimensions": NATIVE, "fps": 60, "frames": frames, "duration": duration,
        "one_frame_scan": "passed", "picture": picture(silent),
        "silent_hold_seconds": 15, "hold_sample_peak": peak, "masters": files,
    }
    if "comparison_master" in REQUEST:
        report["comparison"] = compare_readings(silent, delivery)
    (delivery / "delivery.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "render", "finish"))
    parser.add_argument("part", nargs="?", type=int)
    args = parser.parse_args()
    if args.mode == "prepare":
        prepare()
    elif args.mode == "render":
        render(args.part)
    else:
        finish()
