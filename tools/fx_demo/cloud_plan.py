#!/usr/bin/env python3
"""Turn tools/fx_demo/cloud-reel.json into the list of jobs for the cloud reel render (.github/workflows/fx-reel.yml).

Prints lines for GitHub's step outputs: the list of (proof, part) pairs and the settings every job shares."""
import json
import re
from pathlib import Path

plan = json.loads((Path(__file__).resolve().parent / "cloud-reel.json").read_text())
names = [n for n in plan["only"].split(",") if n]
parts, scale, quality = int(plan["parts"]), float(plan["scale"]), float(plan["quality"])
safe = re.compile(r"[A-Za-z0-9 _.,:-]+")                                # these values reach a command line
for value in (*names, plan["size"], plan["reel_name"], plan["sheet_name"]):
    if not safe.fullmatch(value):
        raise SystemExit(f"Not a plain name: {value!r}")
if not (names and 1 <= parts <= 24 and len(names) * parts <= 250 and 0.1 <= scale <= 1.0 and 0.25 <= quality <= 4.0):
    raise SystemExit("cloud-reel.json asks for something out of range.")
jobs = [{"proof": name, "part": f"{k}/{parts}", "slot": f"{k:02d}"} for name in names for k in range(parts)]
print("jobs=" + json.dumps({"include": jobs}))
print(f"scale={scale}")
print(f"quality={quality}")
print(f"size={plan['size']}")
print(f"reel_name={plan['reel_name']}")
print(f"sheet_name={plan['sheet_name']}")
print("drive=" + ("true" if plan.get("drive", True) else "false"))      # false: a trial run that saves nothing to Drive
