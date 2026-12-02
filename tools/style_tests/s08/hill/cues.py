"""Song 8 cues: cues.csv and cues.py (measured sections, for show software and engine/live.py) and film-cues.csv
(the film's own story moments). Times are suggestions from the measured music until someone listens.

    python tools/style_tests/s08/hill/cues.py out
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hill as Hm  # noqa: E402

FPS = 60


def tc(x):
    f = int(round(x * FPS))
    return f"{f // (3600 * FPS):02d}:{f // (60 * FPS) % 60:02d}:{f // FPS % 60:02d}:{f % FPS:02d}"


def main(out):
    os.makedirs(out, exist_ok=True)
    T, P = Hm.T, Hm.BKP
    story = [("Title card", P["title"][0]), ("Favor pours into the highest pool", T["favor"]),
             ("First overflow", T["entry"]), ("Wind and fragrance across the pools", T["wind"]),
             ("The olive tree pours its light", T["olive"]), ("The swan lights the water", T["sister"]),
             ("Compliment", Hm.CMP[0]), ("Two streams run down the hill", T["bride"]),
             ("The streams meet", T["meet"]), ("Gratitude: lights rise", Hm.GRA[0]),
             ("The answering wave of gold", T["answer"]), ("A small trickle climbs home", T["soul"]),
             ("Home at the top", T["home"]), ("Lamps of oil kindle", T["lamp"]), ("Linen mist", T["linen"]),
             ("Good deeds rise", T["deeds"]), ("Blue, crimson and gold", T["yarns"]),
             ("Climax: the Earth forms", T["climax"]), ("Emblem", P["ending"]["logo"][0]),
             ("End card settled", P["ending"]["card"][1]), ("Music ends, calm hold", Hm.MUSIC),
             ("End of hold", Hm.TOTAL)]
    with open(os.path.join(out, "film-cues.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["name", "start_seconds", "start_timecode_60fps"])
        for n, s in story:
            w.writerow([n, f"{s:.3f}", tc(s)])
    secs = [(s["name"], float(s["start"])) for s in Hm.M.sections]
    with open(os.path.join(out, "cues.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["name", "start_seconds", "start_timecode_60fps"])
        for n, x in secs:
            w.writerow([n, f"{x:.4f}", tc(x)])
    lines = ['"""Suggested live section cues for Song 8 (measured music sync; unverified until reviewed)."""',
             "# Source: 08 Out of Heaven, Favor From God (ensemble, backdrop timing).mp3",
             f"TOTAL = {Hm.MUSIC}", "CUES = ["] + [f"    ({n!r}, {x}, None)," for n, x in secs] + ["]",
             "STORY = ["] + [f"    ({n!r}, {round(x, 3)})," for n, x in story] + ["]", ""]
    with open(os.path.join(out, "cues.py"), "w") as fh:
        fh.write("\n".join(lines))
    print("wrote cues to", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out")
