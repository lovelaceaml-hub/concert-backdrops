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
    "cinematic": "Cinematic UHD60", "living-light": "UHD60 - Living Light",
    "robe-daylight": "Cinematic UHD60 - Dawn Robes",
    "full-copy-dawn": "Dawn Robes - Full Copy UHD60"
}[REQUEST.get("edition","living-light")]
PARTS = 60
SIZE = "3840x2160"
MUSIC = "11x03zfwMq51wk7T8Z6sL25QGlrunU1Xn"
# Before footage is the delivered, scene-anchored UHD master selected for this review.
BASELINE = "1MaV9OcRBdUqblnpVhNU2BzQWeT-dpQEi"
PROOFS = REQUEST.get("proof_frames", [(810,1002), (3372,3564), (48,120), (2592,2664), (4632,4704)])
FULL_COPY = REQUEST.get("edition") == "full-copy-dawn"
if FULL_COPY:
    os.environ["S08_REMOTION_EXPRESSIONS"] = "1"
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


def part_folder(run_id=None):
    return f"{WORKING}/Cinematic UHD render parts/run-{run_id or os.environ['GITHUB_RUN_ID']}"


def proof(index):
    if index==len(PROOFS):
        samples = (("Gratitude words",3084),("Compliment words",5424),("Encouragement words",9264)) if FULL_COPY else (
            ("handoff",2196),("shoulder",8550))
        for label,first in samples:
            sample=OUT/f"{TITLE} - native {label} crop source.mp4"
            render(first,first+12,sample)
            publish(sample,WORKING)
        return
    first,last=PROOFS[index]
    start=first/PROOF_FPS
    previous=drive.get_id(drive.service(),REQUEST.get("baseline", BASELINE),OUT/"previous.mp4")
    updated=OUT/"updated.mp4"
    render(first,last,updated,"768x432",PROOF_FPS)
    target=OUT/f"comparison{index}.mp4"
    count=last-first
    filters = ("[0:v]setpts=PTS-STARTPTS,fps=24,scale=768:432[old];"
               "[old][1:v]hstack=inputs=2,pad=1536:480:0:48:color=0x101222,"
               "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=Earlier UHD:x=24:y=14:fontsize=22:fontcolor=white,"
               "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=Corrected robes and daylight:x=792:y=14:fontsize=22:fontcolor=white")
    run("ffmpeg","-nostdin","-v","error","-ss",f"{start:.6f}","-i",previous,"-i",updated,"-filter_complex",filters,
        "-frames:v",count,"-an","-c:v","libx264","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",target)
    assert int(parts.probe(target)["nb_read_packets"])==count
    publish(target,part_folder())
    sheet=OUT/f"ordered{index}.jpg"
    run("ffmpeg","-v","error","-i",target,"-vf","fps=1,scale=768:240,tile=2x4","-frames:v",1,"-q:v",3,sheet)
    publish(sheet,part_folder())


def proof_indices():
    chosen = REQUEST.get("proof_indices", list(range(len(PROOFS)+1)))
    assert chosen and len(chosen)==len(set(chosen)) and all(0<=i<=len(PROOFS) for i in chosen)
    return chosen


def finish_proofs():
    selected = [i for i in proof_indices() if i<len(PROOFS)]
    api=drive.service()
    for i in selected:
        drive.get(api,f"comparison{i}.mp4",part_folder(),OUT)
    listing=OUT/"edits.txt"
    listing.write_text("".join(f"file 'comparison{i}.mp4'\n" for i in selected))
    label = "refined light comparison" if "proof_indices" in REQUEST else "dawn and robe moving comparison"
    if FULL_COPY:
        label = "full-copy moving comparison"
    comp=OUT/f"{TITLE} - {label}.mp4"
    run("ffmpeg","-nostdin","-v","error","-f","concat","-safe","0","-i",listing,
        "-c","copy","-movflags","+faststart",comp)
    assert int(parts.probe(comp)["nb_read_packets"])==sum(PROOFS[i][1]-PROOFS[i][0] for i in selected)
    publish(comp,WORKING)


def film(index):
    a,b=parts.frames("s08",index,PARTS)
    dst=OUT/f"part{index:03}.mp4"
    render(a,b,dst)
    publish(dst,part_folder())


def revised_parts():
    windows = REQUEST.get("rerender_windows")
    if "reuse_run" not in REQUEST:
        return list(range(PARTS))
    if not windows:
        raise ValueError("Reusing a run requires the revised cue windows.")
    result = []
    for i in range(PARTS):
        first, end = parts.frames("s08", i, PARTS)
        if any(first < stop * 60 and end > start * 60 for start, stop in windows):
            result.append(i)
    if not result:
        raise ValueError("The revised cue windows did not select any picture parts.")
    return result


def finish_film():
    folder=OUT/"parts"
    updated = set(revised_parts())

    def download_part(i):
        run_id = None if i in updated else REQUEST["reuse_run"]
        return drive.get(drive.service(), f"part{i:03d}.mp4", part_folder(run_id), folder)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download_part, range(PARTS)))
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
    audit["private Drive files"] = ids
    audit["reused picture parts"] = PARTS - len(updated)
    audit["rendered picture parts"] = sorted(updated)
    if "reuse_run" in REQUEST:
        audit["source run for reused picture"] = REQUEST["reuse_run"]
    evidence = [report, OUT/"contact.jpg"]
    if FULL_COPY:
        cue_data = json.loads((ROOT/"tools/mgl/remotion/full-campaign.json").read_text())
        edit = cue_data["edit"]
        thought_times = [(start + stop) / 2 for spec in edit.values() for start,stop in spec["body"]]
        frame_select = "+".join(f"eq(n\\,{round(t*60)})" for t in sorted(thought_times))
        thoughts = OUT/"all-explanations.jpg"
        closing = OUT/"closing-hold.jpg"
        run("ffmpeg","-nostdin","-v","error","-i",silent,"-vf",
            f"select={frame_select},scale=864:-2,tile=3x3","-frames:v",1,"-q:v",2,thoughts)
        run("ffmpeg","-nostdin","-v","error","-ss",209.2,"-i",silent,"-vf",
            "fps=1/4,scale=704:-2,tile=3x1","-frames:v",1,"-q:v",2,closing)
        run("ffmpeg","-nostdin","-xerror","-v","error","-i",music,"-map","0:a","-f","null","-")
        audit["explanation frame times"] = thought_times
        evidence += [thoughts, closing]
    report.write_text(json.dumps(audit,indent=2))
    for file in evidence:
        publish(file,part_folder())


if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    cmd=sys.argv[1]
    if cmd=="plan":
        mode=REQUEST["quality"]
        indices = {"proof":proof_indices(), "film":revised_parts()}[mode]
        drive.folder(drive.service(),part_folder(),create=True)
        with open(os.environ["GITHUB_OUTPUT"],"a") as output:
            print("mode="+mode,file=output)
            print("matrix="+json.dumps({"index":indices}),file=output)
    elif cmd=="render":
        {"proof":proof,"film":film}[sys.argv[2]](int(sys.argv[3]))
    elif cmd=="finish":
        {"proof":finish_proofs,"film":finish_film}[sys.argv[2]]()
