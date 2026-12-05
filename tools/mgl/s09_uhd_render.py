"""Produce Song 9's matched motion comparison, native proof and checked private masters."""
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

import parts


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drive_sync as drive

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "out/s09"
WORKING = "Song 09 - ModernGL working files"
TITLE = "09 Let's Save the World - Cinematic UHD60"
PARTS = 60
SIZE = "3840x2160"
MUSIC = "1u4LgRODeqrMaKpdMDjkAVinLjF9QW2-l"
ORIGINAL = "1hE7o_NyGYI1d83xqezLDnn0Vlutp-zTr"
PROOF_START = 189.50
PROOF_SECONDS = 12

def run(*args):
    subprocess.run(list(map(str,args)), cwd=ROOT, check=True)


def render(first, last, target, size=SIZE, fps=60):
    run(sys.executable, "tools/mgl/s09.py", target, "--frames", f"{first}:{last}",
        "--size",size,"--fps",str(fps))
    assert int(parts.probe(target)["nb_read_packets"]) == last-first


def publish(file, path, replace_id=None):
    api = drive.service()
    parent = drive.folder(api,path,create=True)
    with file.open("rb") as stream:
        digest = hashlib.file_digest(stream,"sha256").hexdigest()
    found = [f for f in drive.children(api,parent) if f["name"]==file.name]
    if len(found)>1:
        raise ValueError(f"More than one Drive file named {file.name}")
    if replace_id:
        if path or len(found)!=1 or found[0]["id"]!=replace_id:
            raise ValueError(f"The previous verified delivery changed for {file.name}")
        previous=api.files().get(fileId=replace_id,fields="sha256Checksum").execute()
        fid=replace_id if previous["sha256Checksum"]==digest else drive.put(api,file,path)
        assert fid==replace_id
    else:
        fid = found[0]["id"] if found else drive.put(api,file,path)
    meta = api.files().get(fileId=fid,fields="size,sha256Checksum,parents,permissions(type)").execute()
    assert meta.get("sha256Checksum")==digest and int(meta["size"])==file.stat().st_size
    assert parent in meta["parents"] and all(v["type"]!="anyone" for v in meta["permissions"])
    print(f"{file.name}  https://drive.google.com/file/d/{fid}/view  SHA256 {digest}",flush=True)
    return fid


def part_folder(run_id=None):
    return f"{WORKING}/Cinematic UHD render parts/run-{run_id or os.environ['GITHUB_RUN_ID']}"


def proof(index):
    if index==0:
        sample = OUT / f"{TITLE} - palm to meaning native proof.mp4"
        render(11664,11796,sample)
        publish(sample,WORKING)
        return
    frames=PROOF_SECONDS*30
    first=round(PROOF_START*30)
    sample=OUT / "lettering-proof.mp4"
    render(first,first+frames,sample,"1280x720",30)
    old = drive.get_id(drive.service(),ORIGINAL,OUT/"previous.mp4")
    comp = OUT / f"{TITLE} - quote to gesture to meaning comparison.mp4"
    filt = ("[0:v]fps=30,scale=960:540,setsar=1[old];[1:v]scale=960:540,setsar=1[new];"
            "[old][new]hstack=2,pad=1920:592:0:52:color=0x101222,"
            "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=Second round:x=24:y=14:fontsize=22:fontcolor=white,"
            "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=Cinematic UHD:x=984:y=14:fontsize=22:fontcolor=white")
    run("ffmpeg","-nostdin","-v","error","-threads","2","-filter_complex_threads","2",
        "-ss",str(PROOF_START),"-i",old,"-i",sample,"-filter_complex",filt,"-frames:v",frames,
        "-an","-c:v","libx264","-threads","2","-crf","16","-pix_fmt","yuv420p",
        "-movflags","+faststart",comp)
    assert int(parts.probe(comp)["nb_read_packets"])==frames
    publish(comp,WORKING)


def film(index):
    a,b=parts.frames("s09",index,PARTS)
    dst=OUT/f"part{index:03}.mp4"
    render(a,b,dst)
    publish(dst,part_folder())


def finish_film(selection=None):
    folder=OUT/"parts"
    base_folder=part_folder(selection["base_run"]) if selection else part_folder()
    new_folder=part_folder(selection["patch_run"]) if selection else base_folder
    replaced=set(selection["sections"]) if selection else set()
    if selection and replaced!={44,45}:
        raise ValueError("The final sunrise cue spans only sections 44 and 45")
    previous_ids={}
    if selection:
        old_report=drive.get(drive.service(),"check.json",base_folder,OUT/"prior")
        previous=json.loads(old_report.read_text())
        assert previous["pass"] and previous["parts"]==PARTS
        previous_ids=previous["private Drive files"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda i:drive.get(drive.service(),f"part{i:03}.mp4",new_folder if i in replaced else base_folder,folder),range(PARTS)))
    silent=OUT/f"{TITLE}.mp4"
    music=OUT/f"{TITLE} - with music.mp4"
    parts.join(folder,silent,"s09",60,[3840,2160])
    rec=drive.get_id(drive.service(),MUSIC,OUT/"recording")
    run("ffmpeg","-nostdin","-v","error","-i",silent,"-i",rec,"-map","0:v","-map","1:a",
        "-c:v","copy","-c:a","aac","-b:a","256k","-movflags","+faststart",music)
    assert int(parts.probe(music)["nb_read_packets"])==parts.total("s09",60)
    def picture_hash(path):
        return subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-map","0:v:0",
                                        "-c","copy","-f","hash","-hash","sha256","-"])
    assert picture_hash(silent)==picture_hash(music)
    audio = json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","a",
                        "-show_streams","-of","json",str(music)]))["streams"]
    assert len(audio)==1 and audio[0]["codec_name"]=="aac" and 275.4<float(audio[0]["duration"])<276.
    ids={f.name:publish(f,"",previous_ids.get(f.name)) for f in (silent,music)}
    report=OUT/"check.json"
    audit=json.loads(report.read_text())
    audit["private Drive files"]=ids
    if selection:
        audit["selected sections"]=selection
        audit["selected section SHA256"]={}
        for i in sorted(replaced):
            with (folder/f"part{i:03}.mp4").open("rb") as stream:
                audit["selected section SHA256"][i]=hashlib.file_digest(stream,"sha256").hexdigest()
    report.write_text(json.dumps(audit,indent=2))
    for file in [report,OUT/"contact.jpg"]:
        publish(file,part_folder())


if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    cmd=sys.argv[1]
    if cmd=="plan":
        mode=json.loads((ROOT/"tools/mgl/s09_uhd_request.json").read_text())["quality"]
        indices={"proof":[0,1],"film":list(range(PARTS)),"inset":[44,45],"assemble":[0]}[mode]
        drive.folder(drive.service(),part_folder(),create=True)
        with open(os.environ["GITHUB_OUTPUT"],"a") as output:
            print("mode="+mode,file=output)
            print("matrix="+json.dumps({"index":indices}),file=output)
    elif cmd=="render":
        {"proof":proof,"film":film,"inset":film}[sys.argv[2]](int(sys.argv[3]))
    elif cmd=="finish":
        if sys.argv[2]=="film":
            finish_film()
        elif sys.argv[2]=="assemble":
            request=json.loads((ROOT/"tools/mgl/s09_uhd_request.json").read_text())
            finish_film(request["selection"])
