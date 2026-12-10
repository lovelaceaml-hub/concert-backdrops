"""A long film in parts: which frames each part holds, and joining the parts into one checked film.

    python tools/mgl/parts.py frames stars --index 3 --parts 40        prints FIRST:END for part 3
    python tools/mgl/parts.py join out/parts out/film/NAME.mp4 --shot stars

Each part is rendered by the scene itself with --frames FIRST:END (frame numbers of the whole
film, so every part draws exactly what the whole film would). Parts are joined without encoding
again. The join then counts the frames, looks for one-frame faults and makes a sheet of stills.
"""
import argparse, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def preset(shot):
    return json.loads((HERE / "presets" / f"{shot}.json").read_text())


def total(shot, fps=None):
    out = preset(shot)["output"]
    return round(out["seconds"] * (fps or out["fps"]))


def frames(shot, index, parts, fps=None):
    n = total(shot, fps)
    return n * index // parts, n * (index + 1) // parts


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                        "stream=nb_read_packets,width,height,r_frame_rate,codec_name,pix_fmt", "-of", "json", str(path)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)["streams"][0]


def join(parts_dir, out, shot, fps=None, size=None):
    parts_dir, out = Path(parts_dir), Path(out)
    files = sorted(parts_dir.glob("part*.mp4"))
    if not files:
        raise SystemExit("no parts found")
    count = len(files); want = total(shot, fps); report = {"parts": count, "frames_wanted": want, "checks": {}}
    got = 0
    for i, f in enumerate(files):
        if f.name != f"part{i:03d}.mp4":
            raise SystemExit(f"part {i} is missing (found {f.name})")
        a, b = frames(shot, i, count, fps); n = int(probe(f)["nb_read_packets"])
        if n != b - a:
            raise SystemExit(f"{f.name} holds {n} frames, not {b - a}")
        got += n
    out.parent.mkdir(parents=True, exist_ok=True)
    lst = out.parent / "parts.txt"
    lst.write_text("".join(f"file '{f.resolve()}'\n" for f in files))
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
    lst.unlink()
    info = probe(out); cfg = preset(shot)["output"]
    w, h = size or cfg["size"]; rate = fps or cfg["fps"]
    report["film"] = dict(name=out.name, frames=int(info["nb_read_packets"]), width=info["width"], height=info["height"],
                          rate=info["r_frame_rate"], codec=info["codec_name"], pixels=info["pix_fmt"])
    report["checks"]["frame count"] = int(info["nb_read_packets"]) == want == got
    report["checks"]["size"] = (info["width"], info["height"]) == (w, h)
    report["checks"]["frame rate"] = info["r_frame_rate"] == f"{rate}/1"
    scan = subprocess.run([sys.executable, str(HERE / "flashscan.py"), str(out)], capture_output=True, text=True)
    report["one-frame faults"] = scan.stdout.strip().splitlines()
    report["checks"]["no one-frame faults"] = scan.returncode == 0
    # a sheet of stills through the film, for a quick look without the film itself
    seconds = want / rate
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", str(out), "-vf",
                    f"fps=30/{seconds:.3f},scale=480:-1,tile=6x5", "-frames:v", "1", "-q:v", "3", str(out.parent / "contact.jpg")], check=True)
    report["pass"] = all(report["checks"].values())
    (out.parent / "check.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))
    if not report["pass"]:
        raise SystemExit("FAIL: the joined film did not pass its checks")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="action", required=True)
    f = sub.add_parser("frames"); f.add_argument("shot"); f.add_argument("--index", type=int, required=True)
    f.add_argument("--parts", type=int, required=True); f.add_argument("--fps", type=int)
    j = sub.add_parser("join"); j.add_argument("parts_dir"); j.add_argument("out"); j.add_argument("--shot", required=True)
    j.add_argument("--fps", type=int); j.add_argument("--size")
    a = p.parse_args()
    if a.action == "frames":
        print("%d:%d" % frames(a.shot, a.index, a.parts, a.fps))
    else:
        join(a.parts_dir, a.out, a.shot, a.fps, [int(v) for v in a.size.split("x")] if a.size else None)


if __name__ == "__main__":
    main()
