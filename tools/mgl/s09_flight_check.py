"""Small private motion comparison and native continuous passage from the final scene source."""
from pathlib import Path
import subprocess
import sys

import parts
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import drive_sync as drive

ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/"out/flight-proof"
FOLDER="Song 09 - ModernGL working files/Cinematic Flight proofs"
OLD="1wZRsQgQq2qbxLVBTtcuCgkjPGTMYXCva"
PREFIX="09 Let's Save the World - Cinematic Flight"
def run(*args):
    subprocess.run(list(map(str,args)),check=True)
def render(path,first,count,fps,size):
    run(sys.executable,ROOT/"tools/mgl/s09.py",path,"--plate-only","--frames",f"{first}:{first+count}",
        "--fps",fps,"--size",size)
    probe=parts.probe(path)
    assert int(probe["nb_read_packets"])==count and probe["r_frame_rate"]==f"{fps}/1"
    assert (probe["width"],probe["height"])==tuple(map(int,size.split("x")))
    run(sys.executable,ROOT/"tools/mgl/flashscan.py",path)
def upload(path):
    api=drive.service()
    p=drive.put(api,path,FOLDER)
    meta=api.files().get(fileId=p,fields="size,sha256Checksum,parents,permissions(type)").execute()
    import hashlib
    with path.open("rb") as f:
        assert meta["sha256Checksum"]==hashlib.file_digest(f,"sha256").hexdigest()
    assert all(x["type"]!="anyone" for x in meta["permissions"])
    print(f"{path.name}: https://drive.google.com/file/d/{p}/view",flush=True)
if __name__=="__main__":
    WORK.mkdir(parents=True,exist_ok=True)
    if sys.argv[1]=="native":
        sample=WORK/(PREFIX+" - native puzzle aperture.mp4")
        render(sample,11748,87,60,"3840x2160")
        upload(sample)
    else:
        before=drive.get_id(drive.service(),OLD,WORK/"previous.mp4")
        newer=WORK/"flight.mp4"; sample=WORK/(PREFIX+" - matched flight through the aperture.mp4")
        # Both sides begin on the same 25 fps presentation timestamp (3:12.440).
        render(newer,4811,215,25,"960x540")
        filt=("[0:v]fps=25,scale=960:540,setsar=1[old];[1:v]setsar=1[new];"
              "[old][new]hstack=2,pad=1920:590:0:50:color=0x0d1322,"
              "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=Delivered UHD:x=24:y=13:fontsize=22:fontcolor=white,"
              "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=Cinematic Flight:x=984:y=13:fontsize=22:fontcolor=white")
        run("ffmpeg","-nostdin","-v","error","-threads","2","-filter_complex_threads","2","-ss","192.44",
            "-i",before,"-i",newer,"-filter_complex",filt,"-frames:v","215","-an","-c:v","libx264",
            "-threads","3","-crf","16","-pix_fmt","yuv420p","-movflags","+faststart",sample)
        assert int(parts.probe(sample)["nb_read_packets"])==215
        upload(sample)
