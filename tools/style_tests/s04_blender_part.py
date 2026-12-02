"""One part of the Song 4 3D film: the Blender picture with the shared bookends, encoded as one mp4 part.

The picture is scenes/blender/s04_lake3d.py (Blender Cycles). The shared bookends come from the p3d engine
(engine/songs/s04_bridge.py with S04_LAYER): the title card and corner logos rendered on black and added over the
3D picture (screen blend), and the shared ending (Earth to emblem, pastel end card), into which the 3D dawn
dissolves on the last "one in your love". Frames A..B-1 of the film at --fps.

    python tools/style_tests/s04_blender_part.py --part 3 --parts 120 --frames 14070 --fps 60 --samples 10 --out out/part003.mp4
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# the bookend windows of engine/songs/s04_bridge.py (BOOK): the title card, the corner logo windows, the ending
TITLE = (0.0, 15.6)
CORNERS = [(16.5, 25.5), (104.0, 113.0), (118.5, 126.5), (166.0, 175.0)]
E0, E1 = 206.82, 209.8                    # the second "one in your love": the 3D dawn lake dissolves into the ending


def ss(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3 - 2 * u)


def overlay_needed(t0, t1):
    # each logo keeps fading for its leave time (1.6 s) after its window ends: include the whole fade
    return any(t0 < b + 2.0 and t1 > a - 0.5 for a, b in [TITLE] + CORNERS)


def p3d(layer, a, b, out, env):
    e = dict(env, S04_LAYER=layer, SONG="s04_bridge")
    subprocess.run([sys.executable, "render.py", "--range", str(a), str(b), "--out", out, "--crf", "10",
                    "--preset", "fast"], cwd=os.path.join(ROOT, "engine"), env=e, check=True)


def frames_of(path, w, h):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    p.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", type=int, required=True)
    ap.add_argument("--parts", type=int, required=True)
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--res", default="1920x1080")
    ap.add_argument("--blender", default=os.environ.get("BLENDER_BIN", "blender"))
    ap.add_argument("--work", default="work/s04_blender")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    W, H = (int(x) for x in a.res.split("x"))
    A, B = a.frames * a.part // a.parts, a.frames * (a.part + 1) // a.parts
    fps = a.fps
    bl_end = min(B, int(np.ceil(E1 * fps)) + 1)          # the 3D picture is needed until the dissolve ends
    work = os.path.abspath(os.path.join(a.work, "part%03d" % a.part))   # p3d renders from engine/
    os.makedirs(work, exist_ok=True)
    env = dict(os.environ, OUT_FPS=str(fps), OUT_RES="1080p")

    if A < bl_end:
        subprocess.run([a.blender, "-b", "-P", os.path.join(ROOT, "scenes/blender/s04_lake3d.py"), "--",
                        "--frames", str(A), str(bl_end - 1), "--fps", str(fps), "--out", os.path.join(work, "bl"),
                        "--samples", str(a.samples), "--res", a.res], check=True)
    ov = os.path.join(work, "overlay.mp4")
    has_ov = A < bl_end and overlay_needed(A / fps, bl_end / fps)
    if has_ov:
        p3d("overlay", A, bl_end, ov, env)
    en = os.path.join(work, "ending.mp4")
    e_a = max(A, int(np.floor(E0 * fps)))
    has_en = B > e_a
    if has_en:
        p3d("ending", e_a, B, en, env)

    ov_it = frames_of(ov, W, H) if has_ov else None
    en_it = frames_of(en, W, H) if has_en else None
    a.out = os.path.abspath(a.out)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
                            "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    for f in range(A, B):
        t = f / fps
        pic = None
        if f < bl_end:
            im = Image.open(os.path.join(work, "bl", "f%06d.png" % f)).convert("RGB")
            if im.size != (W, H):
                im = im.resize((W, H), Image.LANCZOS)
            pic = np.asarray(im).astype(np.float32) / 255.0
            if ov_it is not None:
                o = next(ov_it).astype(np.float32) / 255.0
                pic = 1.0 - (1.0 - pic) * (1.0 - o)
        if f >= e_a:
            e = next(en_it).astype(np.float32) / 255.0
            w = float(ss(E0, E1, t)) if pic is not None else 1.0
            pic = e if pic is None else pic * (1.0 - w) + e * w
        enc.stdin.write((np.clip(pic, 0, 1) * 255.0 + 0.5).astype(np.uint8).tobytes())
    enc.stdin.close()
    if enc.wait() != 0:
        raise SystemExit("encoding failed")
    print("part %d: frames %d to %d (%d), 3D to %d, overlay %s, ending from %s" % (a.part, A, B, B - A, bl_end, has_ov,
                                                                                    e_a if has_en else "-"))


if __name__ == "__main__":
    main()
