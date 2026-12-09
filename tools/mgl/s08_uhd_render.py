"""Produce Song 8's matched motion comparison, native proof and checked private masters."""
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

import parts
from s08_verify_delivery import check

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drive_sync as drive

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "out/s08"
WORKING = "Song 08 - ModernGL working files"
REQUEST = json.loads((ROOT / "tools/mgl/s08_uhd_request.json").read_text())
TITLE = "08 Out of Heaven, Favor From God - " + {
    "cinematic": "Cinematic UHD60", "living-light": "UHD60 - Living Light"
}[REQUEST.get("edition","living-light")]
PARTS = 60
SIZE = "3840x2160"
MUSIC = "11x03zfwMq51wk7T8Z6sL25QGlrunU1Xn"
# The matched quotation starts at 32.25 s of the delivered film and leaves both
# actors and their reply on view through 47.25 s. Its source segments are 448 frames each.
ORIGINAL = {
    4: "1c6QGM2wnzYR-f9DyNNMTDBrWRZdg4wfm",
    5: "1wTG_94gOU1xRCq8PUFzgoNzRP1sixsMS",
    6: "1kcfC7zbBg9g3nsyt8qIQ7HzTzd2MgD6P"
}
PROOFS = [(774,954),(954,1134)]
PROOF_FPS = 24


def run(*args):
    subprocess.run(list(map(str,args)), cwd=ROOT, check=True)


def render(first, last, target, size=SIZE, fps=60):
    plate = OUT / "plate.mp4"
    run(sys.executable, "tools/mgl/s08.py", plate, "--frames", f"{first}:{last}", "--size", size, "--fps", fps)
    run("node","tools/mgl/remotion/render.mjs",plate,target,"-","-",first)
    assert int(parts.probe(target)["nb_read_packets"]) == last-first


def publish(file, path):
    api = drive.service()
    parent = drive.folder(api,path,create=True)
    with file.open("rb") as stream:
        digest = hashlib.file_digest(stream,"sha256").hexdigest()
    found = [f for f in drive.children(api,parent) if f["name"]==file.name]
    if len(found)>1:
        raise ValueError(f"More than one Drive file named {file.name}")
    fid = found[0]["id"] if found else drive.put(api,file,path)
    meta = api.files().get(fileId=fid,fields="size,sha256Checksum,parents,permissions(type)").execute()
    assert meta.get("sha256Checksum")==digest and int(meta["size"])==file.stat().st_size
    assert parent in meta["parents"] and all(v["type"]!="anyone" for v in meta["permissions"])
    print(f"{file.name}  https://drive.google.com/file/d/{fid}/view  SHA256 {digest}",flush=True)
    return fid


def part_folder():
    return f"{WORKING}/Cinematic UHD render parts/run-{os.environ['GITHUB_RUN_ID']}"


def proof(index):
    if index==2:
        sample = OUT / f"{TITLE} - native spoken-word proof.mp4"
        render(2520,2568,sample)
        publish(sample,WORKING)
        return
    first,last=PROOFS[index]
    start60,end60=(v*60//PROOF_FPS for v in (first,last))
    origin=start60//448
    sequence=[]
    for i in range(origin,(end60-1)//448+1):
        source=drive.get_id(drive.service(),ORIGINAL[i],OUT/f"previous{i}.mp4")
        sequence.append(f"file '{source.name}'")
    listing=OUT/"source-edits.txt"
    listing.write_text("\n".join(sequence)+"\n")
    updated=OUT/"updated.mp4"
    render(first,last,updated,"768x432",PROOF_FPS)
    target=OUT/f"comparison{index}.mp4"
    a=start60-origin*448
    b=end60-origin*448
    count=last-first
    filters = (f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,fps=24,scale=768:432[old];"
               "[old][1:v]hstack=inputs=2,pad=1536:480:0:48:color=0x101222,"
               "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=Previous delivery:x=24:y=14:fontsize=22:fontcolor=white,"
               "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=Words in the terrace:x=792:y=14:fontsize=22:fontcolor=white")
    run("ffmpeg","-nostdin","-v","error","-f","concat","-safe","0","-i",listing,"-i",updated,"-filter_complex",filters,
        "-frames:v",count,"-an","-c:v","libx264","-crf","17","-pix_fmt","yuv420p",target)
    publish(target,part_folder())


def finish_proofs():
    api=drive.service()
    for i in range(2):
        drive.get(api,f"comparison{i}.mp4",part_folder(),OUT)
    listing=OUT/"edits.txt"
    listing.write_text("file 'comparison0.mp4'\nfile 'comparison1.mp4'\n")
    comp=OUT/f"{TITLE} - quotation and response comparison.mp4"
    run("ffmpeg","-nostdin","-v","error","-f","concat","-safe","0","-i",listing,
        "-c","copy","-movflags","+faststart",comp)
    assert int(parts.probe(comp)["nb_read_packets"])==sum(b-a for a,b in PROOFS)
    publish(comp,WORKING)


def film(index):
    a,b=parts.frames("s08",index,PARTS)
    dst=OUT/f"part{index:03}.mp4"
    render(a,b,dst)
    publish(dst,part_folder())


def finish_film():
    folder=OUT/"parts"
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda i:drive.get(drive.service(),f"part{i:03}.mp4",part_folder(),folder),range(PARTS)))
    silent=OUT/f"{TITLE}.mp4"
    music=OUT/f"{TITLE} - with music.mp4"
    parts.join(folder,silent,"s08",60,[3840,2160])
    rec=drive.get_id(drive.service(),MUSIC,OUT/"recording")
    run("ffmpeg","-nostdin","-v","error","-i",silent,"-i",rec,"-map","0:v","-map","1:a",
        "-c:v","copy","-c:a","aac","-b:a","256k","-movflags","+faststart",music)
    check(silent,music,60,SIZE)
    ids={f.name:publish(f,"") for f in (silent,music)}
    report=OUT/"check.json"
    audit=json.loads(report.read_text())
    audit["private Drive files"]=ids
    report.write_text(json.dumps(audit,indent=2))
    for file in [report,OUT/"contact.jpg"]:
        publish(file,part_folder())


if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    cmd=sys.argv[1]
    if cmd=="plan":
        mode=REQUEST["quality"]
        count={"proof":3,"film":PARTS}[mode]
        drive.folder(drive.service(),part_folder(),create=True)
        with open(os.environ["GITHUB_OUTPUT"],"a") as output:
            print("mode="+mode,file=output)
            print("matrix="+json.dumps({"index":list(range(count))}),file=output)
    elif cmd=="render":
        {"proof":proof,"film":film}[sys.argv[2]](int(sys.argv[3]))
    elif cmd=="finish":
        {"proof":finish_proofs,"film":finish_film}[sys.argv[2]]()
