"""The concert bible's drama test for a film on this kit, before it is rendered.

    python tools/mgl/drama.py s10 --loud work/sync/s10/react.npz

Finds the quietest and the loudest 8 seconds of the music (inside the song, away from the first
and last 12 seconds), then compares them: how much the camera moves (travel and turning, each
against its usual value in this film, as the film check does) and how strong the picture's light
is (the mean brightness of five small frames drawn in each window). It passes when the camera
moves at least 3 times as much and the light is at least 2 times as strong at the loudest.
The light passes on the whole picture's brightness or, where the preset's `look` track has a
`level` (the scene's own lamps), on that level; both are printed. Aim for the picture itself.

--loud takes a .npz with `loud` and `rate` (the music-sync reaction data), a .json with the same
two keys, or a .npy of loudness with --rate. Without it, give the two windows by hand:
--quiet-at SECONDS --loud-at SECONDS (the middle of each window).
"""
import argparse, importlib, json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit                                                                       # noqa: E402

WINDOW, MOVE, LIGHT, HOLD = 8.0, 3.0, 2.0, 15.0


def loudness(path, rate):
    path = Path(path)
    if path.suffix == ".npz":
        z = np.load(path); return np.asarray(z["loud"], float), float(z["rate"])
    if path.suffix == ".json":
        d = json.loads(path.read_text()); return np.asarray(d["loud"], float), float(d["rate"])
    return np.asarray(np.load(path), float), float(rate)


def windows(loud, rate, music_end):
    n = int(WINDOW * rate); box = np.convolve(loud, np.ones(n) / n, mode="valid")          # box[i] covers i .. i+n
    mid = (np.arange(len(box)) + n / 2) / rate
    ok = (mid >= 12.0) & (mid <= music_end - 12.0)
    if not ok.any():
        raise SystemExit("the song is too short to compare a quiet and a loud moment")
    q = np.where(ok, box, np.inf).argmin(); l = np.where(ok, box, -np.inf).argmax()
    return float(mid[q]), float(mid[l])


def movement(cfg, dt=0.1, lens_at=None):
    track = kit.Track(cfg["camera"]); T = cfg["output"]["seconds"]
    ts = np.arange(0, T + dt / 2, dt)
    if lens_at is not None:
        lenses = [lens_at(float(t), 16/9, (0.,0.)) for t in ts]
        P = np.array([lens.pos for lens in lenses])
        D = np.array([lens.f for lens in lenses])
    else:
        P = np.array([track("pos",t) for t in ts])
        D = np.array([kit.unit(np.asarray(track("look",t)) - p) for t,p in zip(ts,P)])
    step = np.r_[0, np.linalg.norm(np.diff(P, axis=0), axis=1)]
    turn = np.r_[0, np.degrees(np.arccos(np.clip((D[1:] * D[:-1]).sum(1), -1, 1)))]
    med = lambda v: (np.median(v) or v.max() or 1.0)
    return ts, 0.5 * (step / med(step) + turn / med(turn)), step, turn


def light(shot, preset, mid, size):
    times = ",".join(f"{mid + o:.2f}" for o in (-3.2, -1.6, 0, 1.6, 3.2))
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "sheet.png"
        cmd = [sys.executable, str(HERE / f"{shot}.py"), str(out), "--sheet", times, "--size", size, "--subframes", "1"]
        if preset: cmd += ["--preset", str(Path(preset).resolve())]        # the scene runs from this folder, so the path must be whole
        subprocess.run(cmd, check=True, capture_output=True, cwd=HERE)
        from PIL import Image
        files = list(Path(d).glob("sheet.*"))
        rgb = np.asarray(Image.open(files[0]).convert("RGB"), float) / 255.0
    w, h = (int(v) for v in size.split("x"))
    rgb = rgb[:h * 2, :w * 4]; used = np.ones(rgb.shape[:2], bool); used[h:, w:] = False       # five frames on a 4 x 2 sheet
    lum = (rgb ** 2.2) @ np.array([0.2126, 0.7152, 0.0722])
    return float(lum[used].mean())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--rendered-camera", action="store_true",
                   help="measure the composed scene lens, including its procedural moves")
    p.add_argument("shot"); p.add_argument("--preset", type=Path); p.add_argument("--loud", type=Path); p.add_argument("--rate", type=float, default=100.0)
    p.add_argument("--quiet-at", type=float); p.add_argument("--loud-at", type=float); p.add_argument("--size", default="320x180")
    p.add_argument("--no-light", action="store_true", help="camera only (quick)")
    a = p.parse_args()
    cfg = json.loads((a.preset or HERE / "presets" / f"{a.shot}.json").read_text())
    music_end = cfg["output"]["seconds"] - cfg["output"].get("hold", HOLD)
    if a.loud:
        q, l = windows(*loudness(a.loud, a.rate), music_end)
    elif a.quiet_at is not None and a.loud_at is not None:
        q, l = a.quiet_at, a.loud_at
    else:
        raise SystemExit("give --loud FILE, or --quiet-at and --loud-at")
    lens_at = None
    if a.rendered_camera:
        camera_cfg = {**cfg, "output":{**cfg["output"], "size":[96,54], "subframes":1}}
        stage = kit.Stage(camera_cfg)
        scene = importlib.import_module(a.shot).Scene(stage,camera_cfg)
        lens_at = scene.lens
    ts, move, step, turn = movement(cfg, lens_at=lens_at)
    inside = lambda mid, v: v[(ts >= mid - WINDOW / 2) & (ts <= mid + WINDOW / 2)]
    mq, ml = inside(q, move).mean(), inside(l, move).mean()
    out = {"quietest 8 s, middle at": round(q, 2), "loudest 8 s, middle at": round(l, 2),
           "camera travel, quietest (m)": round(float(inside(q, step).sum()), 2), "camera travel, loudest (m)": round(float(inside(l, step).sum()), 2),
           "camera turn, quietest (deg)": round(float(inside(q, turn).sum()), 1), "camera turn, loudest (deg)": round(float(inside(l, turn).sum()), 1),
           "movement, loudest / quietest": round(float(ml / max(mq, 1e-9)), 2), "movement needs": MOVE}
    ok = ml / max(mq, 1e-9) >= MOVE
    if not a.no_light:
        lq, ll = light(a.shot, a.preset, q, a.size), light(a.shot, a.preset, l, a.size)
        out.update({"light, quietest": round(lq, 4), "light, loudest": round(ll, 4), "light, loudest / quietest": round(ll / max(lq, 1e-9), 2), "light needs": LIGHT})
        lit = ll / max(lq, 1e-9) >= LIGHT
        if "look" in cfg and all("level" in k for k in cfg["look"]):               # the scene's own light level, where its preset has one
            look = kit.Track(cfg["look"]); lev = np.array([look("level", t) for t in ts])
            vq, vl = inside(q, lev).mean(), inside(l, lev).mean()
            out.update({"scene light level, quietest": round(float(vq), 3), "scene light level, loudest": round(float(vl), 3),
                        "scene light level, loudest / quietest": round(float(vl / max(vq, 1e-9)), 2)})
            lit = lit or vl / max(vq, 1e-9) >= LIGHT
        ok = ok and lit
    out["pass"] = bool(ok)
    print(json.dumps(out, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
