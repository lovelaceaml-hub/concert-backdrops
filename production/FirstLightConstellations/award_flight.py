"""Render and review both editions of the award flight."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import numpy as np
from PIL import Image


def render_formation(flight_type, out):
    # Overture and Spiral have no native.py of their own; both use this Constellations recorder.
    spec = spec_from_file_location("constellation_native", Path(__file__).with_name("native.py"))
    native = module_from_spec(spec)
    spec.loader.exec_module(native)
    native.main(flight_type, out)


def review_formation(flight_type, shots, labels, out):
    f = flight_type(768, 432)
    thumb = Image.new("RGB", (4 * 296, 3 * 166))
    checks = [
        (0, 0.04),
        (0, 0.63),
        (4, 0.75),
        (5, 0.14),
        (5, 0.31),
        (5, 0.65),
        (5, 0.93),
        (6, 0.39),
        (19, 0.62),
        (24, 0.58),
        (28, 0.25),
        (28, 0.85),
    ]
    for cell, (i, u) in enumerate(checks):
        sh = shots[i]
        n = round(sh["first_frame"] + u * (sh["end_frame"] - sh["first_frame"]))
        f.frame(n, i)
        im = f.read()
        thumb.paste(im.resize((296, 166)), (296 * (cell % 4), 166 * (cell // 4)))
    thumb.save(out / "contact.jpg", quality=92)
    counts = []
    for i, sh in enumerate(shots):
        if sh["focus"] not in labels:
            continue
        start, finish, release = f.cues[i]
        span = f.shapes[sh["focus"]][:, :3][::8]
        xyz = np.c_[span, np.ones(len(span))]
        small = 1
        inframe = True
        for n in range(finish, release, 6):
            vp = f.frame(n, i, True)
            m = f.object_pose(i, n / 60)
            project = xyz @ (vp @ m).T
            coords = project[:, :2] / project[:, 3:]
            small = min(small, np.ptp(coords[:, 1]) / 2)
            inframe = inframe and (np.abs(coords).max() < 1)
        counts.append(
            dict(
                award=sh["focus"],
                hold=(release - finish) / 60.0,
                minimum_height=round(small, 3),
                inside=bool(inframe),
            )
        )
    print(
        "Fully colored holds",
        min(x["hold"] for x in counts),
        max(x["hold"] for x in counts),
        "height",
        min(x["minimum_height"] for x in counts),
        max(x["minimum_height"] for x in counts),
        "all framed",
        all(x["inside"] for x in counts),
        flush=True,
    )
    (out / "holds.json").write_text(json.dumps(counts, indent=1))
