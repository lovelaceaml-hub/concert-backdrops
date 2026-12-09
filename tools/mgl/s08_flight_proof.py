"""Private same-edit comparison against the three delivered Cinematic UHD segments."""
import os
from pathlib import Path
import sys

import parts
from s08_uhd_render import drive, OUT, WORKING, publish, run

HERE=Path(__file__).resolve().parent
PART_IDS=["1vLdOCgOi1jIgsbCvIwfLUIQiW3momRXy","1CuBVrP7XoWDYSH0cqjlH3U4I7eaOzTEU",
          "1hAtoK0phJjwHxhCUTFAXYtSnmrnFEZCa"]


def plate(first,last,fps,size,target):
    run(sys.executable,HERE/"s08.py",target,"--frames",f"{first}:{last}","--size",size,"--fps",fps)
    assert int(parts.probe(target)["nb_read_packets"])==last-first


def proof(which):
    OUT.mkdir(parents=True,exist_ok=True)
    edition="08 Out of Heaven, Favor From God - Cinematic Flight UHD60"
    stamp=os.environ["GITHUB_SHA"][:9]
    if which=="native":
        file=OUT/f"{edition} - native archivolt passage {stamp}.mp4"
        plate(2997,3045,60,"3840x2160",file)
    else:
        # No title or corner appears at 47.25–55.25. Both halves contain the
        # scene's physical inscription fade, and show the filmmaking at equal speed.
        for i,fid in enumerate(PART_IDS,12):
            drive.get_id(drive.service(),fid,OUT/f"part{i:03}.mp4")
        listing=OUT/"edit.txt"
        listing.write_text("".join(f"file 'part{i:03}.mp4'\n" for i in (12,13,14)))
        selected=OUT/"new.mp4"
        plate(1134,1326,24,"768x432",selected)
        file=OUT/f"{edition} - 8s matched flight {stamp}.mp4"
        filters=("[0:v]trim=start_frame=147:end_frame=627,setpts=PTS-STARTPTS,fps=24,scale=768:432[old];"
                 "[old][1:v]hstack,pad=1536:480:0:48:color=0x131322,"
                 "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=Cinematic UHD:x=24:y=12:fontsize=22:fontcolor=white,"
                 "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text=Cinematic Flight UHD:x=792:y=12:fontsize=22:fontcolor=white")
        run("ffmpeg","-nostdin","-v","error","-f","concat","-safe","0","-i",listing,"-i",selected,
            "-filter_complex",filters,"-an","-frames:v","192","-c:v","libx264","-crf","17","-pix_fmt","yuv420p",file)
        assert int(parts.probe(file)["nb_read_packets"])==192
    publish(file,WORKING)


if __name__=="__main__":
    proof(sys.argv[1])
