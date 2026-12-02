"""Song 8 timeline for the Blender film: the measured song times and the music reaction as plain numbers
(Blender's own Python has no scipy or librosa). Numbers only, no lyrics.

    python tools/style_tests/s08/blender/timeline.py tools/style_tests/s08/blender/timeline.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "hill"))
import hill as Hm  # noqa: E402


def main(out):
    M = Hm.M
    n = int(round(Hm.TOTAL * Hm.FPS))
    loud, beat, down = [], [], []
    for f in range(n):
        t = min(f / Hm.FPS, Hm.MUSIC)
        loud.append(round(float(M.loud(t)), 3) if f / Hm.FPS < Hm.MUSIC else 0.0)
        beat.append(round(float(M.beat(t, 0.3)), 3) if f / Hm.FPS < Hm.MUSIC else 0.0)
        down.append(round(float(M.downbeat(t)), 3) if f / Hm.FPS < Hm.MUSIC else 0.0)
    enc = (Hm.snap(Hm.T["entry"] + 0.4), Hm.snap(Hm.T["entry"] + 8.0))
    d = dict(fps=Hm.FPS, music=Hm.MUSIC, total=Hm.TOTAL, T={k: float(v) for k, v in Hm.T.items()},
             ENC=[float(x) for x in enc], CMP=[float(x) for x in Hm.CMP], GRA=[float(x) for x in Hm.GRA],
             BKP=Hm.BKP, beats=[round(float(b), 3) for b in M.beats], downbeats=[round(float(b), 3) for b in M.downbeats],
             peaks=[[round(float(p), 3), round(float(s), 3)] for p, s in M.peaks], loud=loud, beat=beat, down=down)
    with open(out, "w") as fh:
        json.dump(d, fh, separators=(",", ":"))
    print("wrote", out, {k: round(v, 2) for k, v in d["T"].items()}, "ENC", d["ENC"], "CMP", d["CMP"], "GRA", d["GRA"])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "timeline.json"))
