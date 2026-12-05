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
TITLE = "08 Out of Heaven, Favor From God - UHD60 - Living Light"
PARTS = 60
SIZE = "3840x2160"
MUSIC = "11x03zfwMq51wk7T8Z6sL25QGlrunU1Xn"
# Previously delivered 1080p60 master, 448 frames per original segment.
PROOFS = [
    (5, "1wTG_94gOU1xRCq8PUFzgoNzRP1sixsMS", 2256, 132),
    (19, "1fC2xeo9MOaffLFo4jULOLf3_FCnMyhn7", 8550, 132),
]


def run(*args):
    subprocess.run(list(map(str,args)), cwd=ROOT, check=True)


def render(first, last, target, size=SIZE):
    plate = OUT / "plate.mp4"
    run(sys.executable, "tools/mgl/s08.py", plate, "--frames", f"{first}:{last}", "--size", size)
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
        sample = OUT / f"{TITLE} - native starlight proof.mp4"
        render(8550,8598,sample)
        publish(sample,WORKING)
        return
    orig_index, fid, first, count = PROOFS[index]
    old = drive.get_id(drive.service(),fid,OUT/"previous.mp4")
    updated = OUT/"updated.mp4"
    render(first,first+count,updated,"960x540")
    target = OUT/f"comparison{index}.mp4"
    # The left image is decoded from the actual published second round.
    a=first-orig_index*448
    filters = (f"[0:v]trim=start_frame={a}:end_frame={a+count},setpts=PTS-STARTPTS,scale=960:540[old];"
               "[old][1:v]hstack=inputs=2,pad=1920:590:0:50:color=0x101222,"
               "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=Previous delivery:x=24:y=14:fontsize=22:fontcolor=white,"
               "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=Cinematic UHD revision:x=984:y=14:fontsize=22:fontcolor=white")
    run("ffmpeg","-nostdin","-v","error","-i",old,"-i",updated,"-filter_complex",filters,
        "-frames:v",count,"-an","-c:v","libx264","-crf","17","-pix_fmt","yuv420p",target)
    publish(target,part_folder())


def finish_proofs():
    api=drive.service()
    for i in range(2):
        drive.get(api,f"comparison{i}.mp4",part_folder(),OUT)
    listing=OUT/"edits.txt"
    listing.write_text("file 'comparison0.mp4'\nfile 'comparison1.mp4'\n")
    comp=OUT/f"{TITLE} - starlight motion comparison.mp4"
    run("ffmpeg","-nostdin","-v","error","-f","concat","-safe","0","-i",listing,
        "-c","copy","-movflags","+faststart",comp)
    assert int(parts.probe(comp)["nb_read_packets"])==sum(x[3] for x in PROOFS)
    publish(comp,WORKING)


def film(index):
    a,b=parts.frames("s08",index,PARTS)
    dst=OUT/f"part{index:03}.mp4"
    render(a,b,dst)
    publish(dst,part_folder())


# The approved Living Light cut has sixty equal-length, independently encoded parts.
# Only these original parts contain the Gratitude camera insert at 33.76–43.22s.
GRATITUDE_PARTS = (9, 10, 11)
APPROVED_PARTS = f"{WORKING}/Cinematic UHD render parts/run-47517519529"


def finish_film(camera_patch=False):
    folder=OUT/"parts"
    def download(index):
        source = APPROVED_PARTS if camera_patch and index not in GRATITUDE_PARTS else part_folder()
        return drive.get(drive.service(), f"part{index:03}.mp4", source, folder)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download, range(PARTS)))
    title = f"{TITLE} - Gratitude sky" if camera_patch else TITLE
    silent=OUT/f"{title}.mp4"
    music=OUT/f"{title} - with music.mp4"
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
        mode=json.loads((ROOT/"tools/mgl/s08_uhd_request.json").read_text())["quality"]
        indices={"proof":range(3),"film":range(PARTS),"gratitude-camera":GRATITUDE_PARTS}[mode]
        drive.folder(drive.service(),part_folder(),create=True)
        with open(os.environ["GITHUB_OUTPUT"],"a") as output:
            print("mode="+mode,file=output)
            print("matrix="+json.dumps({"index":list(indices)}),file=output)
    elif cmd=="render":
        {"proof":proof,"film":film,"gratitude-camera":film}[sys.argv[2]](int(sys.argv[3]))
    elif cmd=="finish":
        if sys.argv[2] == "gratitude-camera":
            finish_film(camera_patch=True)
        else:
            {"proof":finish_proofs,"film":finish_film}[sys.argv[2]]()
