"""Run a verified native UHD render from a pinned song revision on a standard public runner."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path.cwd()
SOURCE = ROOT / "source"
PYTHON = sys.executable
JOBS = ROOT / "work"
REQUEST = json.loads((ROOT / "tools/mgl/uhd/request.json").read_text())
sys.path.insert(0, str(SOURCE / "tools"))
sys.path.insert(0, str(SOURCE / "tools/mgl"))

def run(*args):
    subprocess.run([str(x) for x in args], check=True)

def record(path):
    return hashlib.file_digest(path.open("rb"),"sha256").hexdigest()

def plan():
    import drive_sync as drive
    ref = REQUEST["source"]
    indices = REQUEST.get("changed", list(range(REQUEST["parts"])))
    assert re.fullmatch("[0-9a-f]{40}",ref) and re.fullmatch(r"(stars|s[0-9]{2})",REQUEST["scene"])
    assert 1 <= len(indices) <= REQUEST["parts"] <= 160
    assert len(indices)==len(set(indices)) and all(0<=i<REQUEST["parts"] for i in indices)
    assert re.fullmatch(r"[0-9]{2} [A-Za-z0-9 ,'!.()-]+ - Cinematic Flight UHD60", REQUEST["name"])
    assert Path("source/tools/mgl",REQUEST["scene"]+".py").is_file()
    drive.folder(drive.service(), destination(), create=True)
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print("matrix="+json.dumps({"part":indices}),file=out)

def destination():
    return "Song "+REQUEST["name"][:2]+" - ModernGL working files/UHD render parts/run-"+os.environ["GITHUB_RUN_ID"]

def render(index):
    import parts, drive_sync as drive
    start, end = parts.frames(REQUEST["scene"],index,REQUEST["parts"],60)
    JOBS.mkdir(exist_ok=True)
    movie=JOBS / f"part{index:03}.mp4"
    plate = JOBS / "clean.mp4" if REQUEST["scene"] == "s08" else movie
    run(PYTHON,SOURCE/"tools/mgl"/(REQUEST["scene"]+".py"),plate,"--frames",f"{start}:{end}",
        "--size","3840x2160","--fps","60")
    if plate != movie:
        subprocess.run(["node", SOURCE/"tools/mgl/remotion/render.mjs", plate, movie, "-", "-", str(start)],
                       env={**os.environ, "MGL_PYTHON": PYTHON}, check=True)
    info=parts.probe(movie)
    assert (info["width"],info["height"],info["r_frame_rate"],int(info["nb_read_packets"]))==(3840,2160,"60/1",end-start)
    drive.put(drive.service(),movie,destination())

def finish():
    import parts, drive_sync as drive
    repo_parts=JOBS/"parts"
    repo_parts.mkdir(parents=True,exist_ok=True)
    changed=set(REQUEST.get("changed",range(REQUEST["parts"])))
    def fetch(i):
        folder=destination() if i in changed else REQUEST["previous_parts"]
        return drive.get(drive.service(),f"part{i:03}.mp4",folder,repo_parts)
    with ThreadPoolExecutor(max_workers=3) as pool:
        for path in pool.map(fetch,range(REQUEST["parts"])):
            print(path.name,flush=True)
    delivery=JOBS/"film"
    silent=delivery/(REQUEST["name"]+".mp4")
    scored=delivery/(REQUEST["name"]+" - with music.mp4")
    parts.join(repo_parts,silent,REQUEST["scene"],60,[3840,2160])
    # The encoder copies the already-checked picture track without re-encoding.
    recording=drive.get_id(drive.service(),REQUEST["music"],JOBS/"recording")
    frames=parts.total(REQUEST["scene"],60); seconds=frames/60
    run("ffmpeg","-nostdin","-v","error","-y","-i",silent,"-i",recording,"-map","0:v:0","-map","1:a:0",
        "-c:v","copy","-af",f"atrim=duration={seconds-15},apad=whole_dur={seconds}","-t",seconds,
        "-c:a","aac","-b:a","256k","-movflags","+faststart",scored)
    def video_hash(movie):
        return subprocess.check_output(["ffmpeg","-v","error","-i",str(movie),"-map","0:v:0","-c","copy","-f","hash","-hash","sha256","-"])
    assert video_hash(silent)==video_hash(scored)
    sums=[record(p)+"  "+p.name for p in (silent,scored)]
    (delivery/"SHA256SUMS.txt").write_text("\n".join(sums)+"\n")
    for movie,digest in zip((silent,scored),sums):
        svc=drive.service()
        fid=drive.put(svc,movie,"")
        meta=svc.files().get(fileId=fid,fields="id,parents,sha256Checksum,size").execute()
        assert meta["sha256Checksum"]==digest.split()[0] and drive.FOLDER_ID in meta["parents"]
        print(movie.name,fid,meta["size"],flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("operation",choices=["plan","render","finish"])
    parser.add_argument("index",nargs="?",type=int)
    args=parser.parse_args()
    if args.operation=="plan": plan()
    elif args.operation=="render": render(args.index)
    else: finish()
