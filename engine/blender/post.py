"""Soft bloom for Blender stills: bright lights (windows, lit words, the heart) glow into the night air.

python3 engine/blender/post.py in.png out.jpg
"""
import sys

import numpy as np
from PIL import Image, ImageFilter


def bloom(src, dst, threshold=0.62, strength=0.55):
    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(np.float32) / 255.0
    lum = a.max(axis=2, keepdims=True)
    hi = np.clip((lum - threshold) / (1 - threshold), 0, 1) * a
    hi_im = Image.fromarray((hi * 255).astype(np.uint8))
    w = im.size[0]
    glow = np.zeros_like(a)
    for r, wgt in ((w * 0.004, 0.5), (w * 0.012, 0.35), (w * 0.03, 0.25)):
        glow += np.asarray(hi_im.filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255.0 * wgt
    out = 1 - (1 - a) * (1 - np.clip(glow * strength, 0, 1))
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst, **({'quality': 93} if str(dst).endswith('.jpg') else {}))


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--dir":            # every PNG of a folder, same names, in place
        from pathlib import Path
        for f in sorted(Path(sys.argv[2]).glob("*.png")):
            bloom(f, Path(sys.argv[3]) / f.name)
    else:
        bloom(sys.argv[1], sys.argv[2])
