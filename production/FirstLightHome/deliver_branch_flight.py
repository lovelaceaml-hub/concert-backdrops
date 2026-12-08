"""Assemble the Procession branch pictures, corrected performance/award takes, and moving entrances."""
from pathlib import Path
import os
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'FirstLightAwardFlight'))
from picture_hash import pictures
from splice import ff, probe

work = Path(os.environ.get('FIRST_LIGHT_WORK', '/private/tmp/firstlight-return'))
output = here.parents[1] / 'outputs'
title = 'First-Light-Spiral-Homecoming'
original = output / 'First-Light-Procession-1080p60.mp4'
revised = output / 'First-Light-City-of-Light-1080p60.mp4'
# For the original master, source is the storage frame before its edit list.
# The last card starts partway into a GOP. Re-encode only its first 58
# frames, then resume copying the original compressed pictures at the IDR.
timeline = [
    (0, 717, original, 0), (717, 1712, work/'opening.mp4', 0),
    (1712, 1740, work/'award-entry.mp4', 0),
    (1740, 9090, revised, 1740), (9090, 9494, work/'arrival.mp4', 0),
    (9494, 10150, revised, 9494), (10150, 10394, work/'river.mp4', 0),
    (10394, 11420, revised, 10394), (11420, 12490, original, 11910),
    (12490, 12565, original, 13055), (12565, 12623, original, 13192),
    (12623, 13620, original, 13250),
]

def segment(entry):
    start, end, src, first = entry
    if src.parent == work and int(probe(src)['streams'][0]['nb_frames']) == end-start:
        return src
    dest = work / f'cut-{start}.mp4'
    mode = ['-ignore_editlist', '1'] if src == original else []
    encode = ['-c:v', 'copy']
    if start == 12565:
        encode = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10', '-bf', '0', '-threads', '3',
                  '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709',
                  '-color_trc', 'bt709', '-colorspace', 'bt709']
    ff(*mode, '-ss', f'{first/60:.9f}', '-i', src, '-map', '0:v:0', '-frames:v', end-start,
       *encode, '-video_track_timescale', '15360', dest)
    return dest

def audio_hash(path):
    return sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-c','copy','-f','hash','-'])

def decode(path):
    ff('-xerror','-hwaccel','videotoolbox','-i',path,'-f','null','-')

def bridge_into_awards():
    # Rejoin the existing moving award shot over its original 28-frame musical pickup.
    ff('-ss', f'{995/60:.9f}', '-i', work/'opening.mp4',
       '-ss', f'{1712/60:.9f}', '-i', revised,
       '-filter_complex', '[0:v]setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];'
       '[a][b]blend=all_expr=A*(1-min(1\\,T*60/27))+B*min(1\\,T*60/27)',
       '-an', '-frames:v', 28, '-c:v', 'libx264', '-preset', 'veryfast',
       '-crf', '12', '-bf', '0', '-threads', '3', '-profile:v', 'high',
       '-video_track_timescale', '15360', work/'award-entry.mp4')

def main():
    bridge = work/'award-entry.mp4'
    if not bridge.exists() or int(probe(bridge)['streams'][0]['nb_frames']) != 28:
        bridge_into_awards()
    with ThreadPoolExecutor(3) as pool:
        parts = list(pool.map(segment, timeline))
    manifest = []
    for (a,b,src,_),path in zip(timeline,parts):
        assert int(probe(path)['streams'][0]['nb_frames']) == b-a, path
        manifest.append(f"file '{path}'\nduration {(b-a)/60:.9f}\n")
    sequence = work / 'conform.txt'
    sequence.write_text(''.join(manifest))
    master = work / (title+'-1080p60.mp4')
    ff('-f','concat','-safe','0','-i',sequence,'-i',original,'-map','0:v:0','-map','1:a:0',
       '-c','copy','-video_track_timescale','15360','-movflags','+faststart',master)
    result = pictures(master)
    assert len(result) == 13620 and float(probe(master)['format']['duration']) == 227
    for src in (original, revised):
        ref = pictures(src)
        for a,b,path,_ in timeline:
            if path == src and a != 12565:
                assert ref[a:b] == result[a:b], f'Frame mismatch at {a}'
    score = audio_hash(original)
    assert score == audio_hash(master)
    print('Conform, original pictures, and music verified.', flush=True)
    small = work / (title+'.mp4')
    with ThreadPoolExecutor(2) as pool:
        check = pool.submit(decode,master)
        ff('-hwaccel','videotoolbox','-hwaccel_output_format','videotoolbox_vld','-i',master,
           '-map','0:v','-map','0:a','-vf','fps=30,scale_vt=w=1280:h=720',
           '-c:v','h264_videotoolbox','-profile:v','main','-b:v','2110k','-g','60',
           '-c:a','copy','-movflags','+faststart',small)
        check.result()
    assert int(probe(small)['streams'][0]['nb_frames']) == 6810 and audio_hash(small) == score
    decode(small)
    for path in (master, small):
        path.replace(output / path.name)
    print('Full master and playback copy decoded and delivered.',flush=True)

if __name__ == '__main__':
    main()
