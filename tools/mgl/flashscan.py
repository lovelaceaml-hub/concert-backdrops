"""One-frame fault scan for a finished clip.

A broken pixel that the lens blur and glow spread shows as a speck that is there for a single
frame. This looks, frame by frame, for places far brighter or darker than the same place in
both the frame before and the frame after, and fails when one frame has many more of them
than the frames around it. Fast, thin things (wings, sparks) give a steady low count and pass.

    python tools/mgl/flashscan.py work/moderngl/hall-1080p60.mp4
"""
import json
import subprocess, sys
import numpy as np

W, H = 960, 540
STEP = 28          # how far a place must stand out from both neighbours, of 255
MANY = 1500        # this many such places in one frame ...
TIMES = 5          # ... and this many times the usual count around it, is a fault


def counts(path):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    last, out = [], []
    while True:
        b = p.stdout.read(W * H)
        if len(b) < W * H:
            break
        last.append(np.frombuffer(b, np.uint8).astype(np.int16).reshape(H, W))
        if len(last) == 3:
            a, c, d = last
            m = np.maximum(np.minimum(c - a, c - d), np.minimum(a - c, d - c))
            y, x = np.unravel_index(np.argmax(m), m.shape)
            out.append((int((m > STEP).sum()), int(x * 1920 // W), int(y * 1080 // H)))
            last.pop(0)
    if p.wait() != 0:
        raise SystemExit("FAIL: the clip could not be read to the end, so it was not checked")
    return out          # entry i is frame i + 1


def main():
    path = sys.argv[1]
    found = counts(path)
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                     "-show_entries", "stream=r_frame_rate", "-of", "json", str(path)],
                                    text=True)
    numerator, denominator = json.loads(probe)["streams"][0]["r_frame_rate"].split("/")
    rate = float(numerator) / float(denominator) if float(denominator) else 60.
    n = np.array([c for c, _, _ in found])
    faults = []
    for i, (c, x, y) in enumerate(found):
        around = np.median(n[max(0, i - 6):i + 7])
        if c > MANY and c > TIMES * (around + 50):
            faults.append((i + 1, c, x, y))
    print(f"{len(found) + 2} frames, usual count {int(np.median(n))}, highest {int(n.max())}")
    for f, c, x, y in faults:
        print(f"  fault at frame {f} ({f / rate:.2f} s): {c} places stand out, strongest near {x},{y}")
    print("PASS: no one-frame faults" if not faults else f"FAIL: {len(faults)} frames with a one-frame fault")
    sys.exit(1 if faults else 0)


if __name__ == "__main__":
    main()
