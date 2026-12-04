#!/usr/bin/env python3
"""Shell assignments for the Style test workflow, from its request JSON in $REQ, each value shell-quoted.

    eval "$(python3 tools/style_test_vars.py)"
    # sets SONG ID S D N FPS ST FOLDER NAME RES W H CRF AF PREVIEW ("start seconds" of a 1080p excerpt, or empty)

AF is the ffmpeg audio filter for the music: a short fade in and out for an excerpt ("fade": true, the
default), none for a whole song; either way the music is padded with silence to exactly D seconds (a calm hold
after the song).
"""
import json
import os
import shlex

v = json.loads(os.environ["REQ"])
d = float(v["seconds"])
res = v.get("res", "1080p")
w, h = (3840, 2160) if res == "4k" else (1920, 1080)
af = f"apad=whole_dur={d}"
if v.get("fade", True):
    af = f"afade=t=in:d=0.35,afade=t=out:st={d - 1.0}:d=1.0,{af}"
out = dict(SONG=v["song"], ID=v["audio_id"], S=v["start"], D=d, N=v.get("parts", 1), FPS=v.get("fps", 60),
           ST=v.get("stills", ""), FOLDER=v["folder"], NAME=v["name"], RES=res, W=w, H=h,
           CRF=v.get("crf", 16 if res == "4k" else 14), AF=af,
           PREVIEW=" ".join(str(x) for x in v.get("preview", [])))
print("\n".join(f"{k}={shlex.quote(str(x))}" for k, x in out.items()))
