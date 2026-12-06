"""Run a verified native UHD render from a pinned song revision on a standard public runner."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path.cwd()
SOURCE = ROOT / "source"
PYTHON = sys.executable
JOBS = ROOT / "work"
REQUEST = json.loads((ROOT / os.environ.get("UHD_DELIVERY_REQUEST", "tools/mgl/uhd/remotion-request.json")).read_text())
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
    assert re.fullmatch("[0-9a-f]{40}",ref) and REQUEST["scene"] in {"s10", "s11"}
    assert 1 <= len(indices) <= REQUEST["parts"] <= 160
    assert len(indices)==len(set(indices)) and all(0<=i<REQUEST["parts"] for i in indices)
    assert re.fullmatch(r"[0-9]{2} [A-Za-z0-9 ,'!.()-]+ - Cinematic UHD60", REQUEST["name"])
    assert Path("source/tools/mgl", REQUEST["scene"] + "-remotion", "render.py").is_file()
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
    renderer = SOURCE / "tools/mgl" / (REQUEST["scene"] + "-remotion") / "render.py"
    browser = shutil.which("google-chrome")
    if not browser:
        raise RuntimeError("The standard runner did not provide Chrome")
    run(PYTHON, renderer, movie, "--frames", f"{start}:{end}", "--browser-executable", browser)
    info=parts.probe(movie)
    assert (info["width"],info["height"],info["r_frame_rate"],int(info["nb_read_packets"]))==(3840,2160,"60/1",end-start)
    drive.put(drive.service(),movie,destination())

def repair_isolated_frames(repo_parts, repairs):
    """Repair an isolated flash from the adjacent native frames in its own section."""
    import parts
    scene = REQUEST["scene"]
    count = REQUEST["parts"]
    assert len(repairs)==len(set(repairs))
    previous_part = None
    for fault in sorted(repairs):
        index = next(i for i in range(count) if parts.frames(scene,i,count,60)[1] > fault)
        start, end = parts.frames(scene,index,count,60)
        local = fault - start
        assert 1 <= local < end-start-1
        assert index != previous_part, "Each repaired section must have only one specified flash"
        previous_part = index
        section = repo_parts / f"part{index:03}.mp4"
        corrected = repo_parts / f"part{index:03}.repair.mp4"
        graph = (
            "[0:v]split=4[begin][prior][next][end];"
            f"[begin]trim=end_frame={local},setpts=PTS-STARTPTS[head];"
            f"[prior]trim=start_frame={local-1}:end_frame={local},setpts=PTS-STARTPTS[a];"
            f"[next]trim=start_frame={local+1}:end_frame={local+2},setpts=PTS-STARTPTS[b];"
            f"[end]trim=start_frame={local+1},setpts=PTS-STARTPTS[tail];"
            "[a][b]blend=all_mode=average:shortest=1[replacement];"
            "[head][replacement][tail]concat=n=3:v=1:a=0,setpts=N/(60*TB)[picture]"
        )
        run("ffmpeg","-nostdin","-v","error","-y","-i",section,
            "-filter_complex_threads","2","-filter_complex",graph,"-map","[picture]",
            "-r","60","-an","-pix_fmt","yuv420p","-c:v","libx264","-crf","15",
            "-preset","slow","-threads","4","-profile:v","high","-g","120",
            "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
            "-movflags","+faststart",corrected)
        probe=parts.probe(corrected)
        assert (probe["width"],probe["height"],probe["r_frame_rate"],int(probe["nb_read_packets"])) == (3840,2160,"60/1",end-start)
        crop = repo_parts.parent / f"{scene}-frame-{fault}-native-comparison.jpg"
        crop_x, crop_y = REQUEST.get("repair_crop", [300,100])
        assert 0 <= crop_x <= 2840 and 0 <= crop_y <= 1560
        frames = (
            f"[0:v]trim=start_frame={local}:end_frame={local+1},setpts=PTS-STARTPTS,crop=1000:600:{crop_x}:{crop_y}[a];"
            f"[1:v]trim=start_frame={local}:end_frame={local+1},setpts=PTS-STARTPTS,crop=1000:600:{crop_x}:{crop_y}[b];"
            "[a][b]hstack"
        )
        run("ffmpeg","-nostdin","-v","error","-y","-i",section,"-i",corrected,
            "-filter_complex_threads","2","-filter_complex",frames,"-frames:v","1",crop)
        import drive_sync as drive
        drive.put(drive.service(),crop,f"Song {scene[1:]} - ModernGL working files/Dawn final review")
        corrected.replace(section)
        print(f"Repaired isolated flash at full-resolution frame {fault}, section {index}",flush=True)

def finish():
    import parts, drive_sync as drive
    repo_parts=JOBS/"parts"
    repo_parts.mkdir(parents=True,exist_ok=True)
    changed=set(REQUEST.get("changed",range(REQUEST["parts"])))
    remaining = set(range(REQUEST["parts"])) - changed
    if remaining:
        service = drive.service()
        deadline = time.monotonic() + 75 * 60
        while remaining:
            try:
                prior = drive.folder(service, REQUEST["previous_parts"])
                names = {f["name"] for f in drive.children(service, prior)}
            except SystemExit:
                names = set()
            remaining -= {i for i in remaining if f"part{i:03}.mp4" in names}
            if remaining:
                if time.monotonic() >= deadline:
                    raise RuntimeError(f"Baseline render has not published parts {sorted(remaining)}")
                time.sleep(45)
    def fetch(i):
        folder=(REQUEST.get("revised_parts") or destination()) if i in changed else REQUEST["previous_parts"]
        return drive.get(drive.service(),f"part{i:03}.mp4",folder,repo_parts)
    with ThreadPoolExecutor(max_workers=3) as pool:
        for path in pool.map(fetch,range(REQUEST["parts"])):
            print(path.name,flush=True)
    repair_isolated_frames(repo_parts,REQUEST.get("repairs",[]))
    delivery=JOBS/"film"
    silent=delivery/(REQUEST["name"]+".mp4")
    scored=delivery/(REQUEST["name"]+" - with music.mp4")
    parts.join(repo_parts,silent,REQUEST["scene"],60,[3840,2160])
    # The encoder copies the already-checked picture track without re-encoding.
    recording=drive.get_id(drive.service(),REQUEST["music"],JOBS/"recording")
    frames=parts.total(REQUEST["scene"],60); seconds=frames/60
    run("ffmpeg","-nostdin","-v","error","-y","-i",silent,"-i",recording,"-map","0:v:0","-map","1:a:0",
        "-c:v","copy","-af",f"atrim=duration={seconds-15},apad=whole_dur={seconds-15},afade=t=out:st={seconds-15.05:.3f}:d=0.05","-t",seconds,
        "-c:a","aac","-b:a","256k","-movflags","+faststart",scored)
    def video_hash(movie):
        return subprocess.check_output(["ffmpeg","-v","error","-i",str(movie),"-map","0:v:0","-c","copy","-f","hash","-hash","sha256","-"])
    silent_picture, scored_picture = video_hash(silent), video_hash(scored)
    assert silent_picture == scored_picture
    def audio_info(movie):
        command = ["ffprobe", "-v", "error", "-select_streams", "a",
                   "-show_entries", "stream=duration,sample_rate", "-of", "json", str(movie)]
        return json.loads(subprocess.check_output(command))["streams"]
    assert not audio_info(silent)
    tracks = audio_info(scored)
    assert len(tracks) == 1
    audio_end = float(tracks[0]["duration"])
    assert abs(seconds - 15 - audio_end) <= 1024 / int(tracks[0]["sample_rate"])
    (delivery / "music-check.json").write_text(json.dumps({
        "picture": silent_picture.decode().strip(),
        "frames": frames,
        "duration_seconds": seconds,
        "audio_end_seconds": audio_end,
        "silent_tail_seconds": seconds - audio_end,
    }, indent=2) + "\n")
    print((delivery / "music-check.json").read_text(), flush=True)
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
