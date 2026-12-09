"""Lend time from surrounding award galleries to featured pieces without crossing protected frames."""

from pathlib import Path
import json
from performance import cue

here = Path(__file__).resolve().parent
original = json.loads((here.parent / "FirstLightHonors/edition.json").read_text())["shots"]


def build():
    shots = [dict(row) for row in original]
    for left, right in zip(shots, shots[1:]):
        if left["end_frame"] != right["first_frame"]:
            continue
        a = left["focus"] not in ("gallery", "finale")
        b = right["focus"] not in ("gallery", "finale")
        if a == b:
            continue
        target = left["end_frame"] + (39 if a else -44)
        boundary = cue(target - 12, target + 12, 0.5, 12)
        left["end_frame"] = right["first_frame"] = boundary
    assert sum(x["end_frame"] - x["first_frame"] for x in shots) == 9294
    return shots


if __name__ == "__main__":
    (here / "timeline.json").write_text(json.dumps(build(), indent=1) + "\n")
