#!/usr/bin/env python3
"""Shell assignments for the Style test workflow, from its request JSON in $REQ, each value shell-quoted.

    eval "$(python3 tools/style_test_vars.py)"   # sets SONG ID S D N FPS ST FOLDER NAME
"""
import json
import os
import shlex

v = json.loads(os.environ["REQ"])
out = dict(SONG=v["song"], ID=v["audio_id"], S=v["start"], D=v["seconds"], N=v.get("parts", 1),
           FPS=v.get("fps", 60), ST=v.get("stills", ""), FOLDER=v["folder"], NAME=v["name"])
print("\n".join(f"{k}={shlex.quote(str(x))}" for k, x in out.items()))
