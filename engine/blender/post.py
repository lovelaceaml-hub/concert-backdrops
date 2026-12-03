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


def rays(src, dst, cx, cy, strength=1.0, threshold=0.72, n=28, reach=0.32, bloom_first=True):
    """Light rays streaming out of a bright centre (the heart, the lamp): a radial blur of the bright parts,
    screened over the bloomed frame. cx, cy are the centre in 0..1 (from the top left); strength 0 skips it."""
    if bloom_first:
        bloom(src, dst)
        src = dst
    im = Image.open(src).convert("RGB")
    if strength <= 0.001:
        im.save(dst, **({'quality': 93} if str(dst).endswith('.jpg') else {}))
        return
    W, H = im.size
    small = im.resize((W // 2, H // 2), Image.BILINEAR)
    a = np.asarray(small).astype(np.float32) / 255.0
    lum = a.max(axis=2, keepdims=True)
    hi = np.clip((lum - threshold) / (1 - threshold), 0, 1) ** 1.5 * a
    yy, xx = np.mgrid[0:hi.shape[0], 0:hi.shape[1]]          # only light near the centre streams out
    rr = np.hypot(xx - cx * hi.shape[1], yy - cy * hi.shape[0]) / hi.shape[1]
    hi = hi * np.exp(-(rr / 0.22) ** 2)[..., None]
    hi_im = Image.fromarray((hi * 255).astype(np.uint8))
    w, h = hi_im.size
    px, py = cx * w, cy * h
    acc = np.zeros_like(a)
    tot = 0.0
    for i in range(n):
        s = 1.0 + reach * i / n                      # sample the bright image pulled in toward the centre
        wgt = (1 - i / n) ** 1.2
        k = 1.0 / s
        tr = hi_im.transform((w, h), Image.AFFINE, (k, 0, px - k * px, 0, k, py - k * py), Image.BILINEAR)
        acc += np.asarray(tr).astype(np.float32) / 255.0 * wgt
        tot += wgt
    acc = acc / tot * 2.2 * strength
    ray = Image.fromarray((np.clip(acc, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    ray = ray.filter(ImageFilter.GaussianBlur(W * 0.002))
    b = np.asarray(im).astype(np.float32) / 255.0
    r = np.asarray(ray).astype(np.float32) / 255.0
    out = 1 - (1 - b) * (1 - r)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst, **({'quality': 93} if str(dst).endswith('.jpg') else {}))


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--rays":          # every PNG of a folder with its .json centre
        import json
        from pathlib import Path
        for f in sorted(Path(sys.argv[2]).glob("*.png")):
            j = f.with_suffix(".json")
            c = json.loads(j.read_text()) if j.exists() else dict(cx=0.5, cy=0.5, rays=0.0)
            rays(f, Path(sys.argv[3]) / f.name, c["cx"], c["cy"], c["rays"])
        sys.exit(0)
    if len(sys.argv) == 4 and sys.argv[1] == "--dir":            # every PNG of a folder, same names, in place
        from pathlib import Path
        for f in sorted(Path(sys.argv[2]).glob("*.png")):
            bloom(f, Path(sys.argv[3]) / f.name)
    else:
        bloom(sys.argv[1], sys.argv[2])
