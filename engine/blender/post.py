"""Scene-linear film finishing plus the legacy PNG bloom for old callers."""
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
    result = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))
    if hasattr(dst, "write"):
        result.save(dst, format="PNG")
    else:
        result.save(dst, **({"quality": 93} if str(dst).endswith(".jpg") else {}))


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


def exr_channels(exr):
    """Collect channels from every part of a Blender EXR."""
    return {name: channel for part in exr.parts for name, channel in part.channels.items()}


def read_passes(path, *, require_depth=False):
    """Decode Blender's named EXR channels as scene-linear arrays."""
    import OpenEXR

    with OpenEXR.File(str(path), separate_channels=True) as exr:
        channels = exr_channels(exr)
        layer, = (name.removesuffix(".Combined.R") for name in channels if name.endswith(".Combined.R"))

        def rgb(name):
            return np.stack([channels[f"{layer}.{name}.{c}"].pixels for c in "RGB"], axis=-1).astype("f4")

        combined = rgb("Combined")
        z = channels.get(f"{layer}.Depth.Z")
        if z is None and require_depth:
            raise ValueError(f"{path} has no Cycles Z pass")
        depth = z.pixels.astype("f4") if z is not None else np.full(combined.shape[:2], np.inf, "f4")
        if z is not None:
            depth[~np.isfinite(depth) | (depth <= 0.0) | (depth >= 1e9)] = np.inf
        sources = {name: rgb(name) for name in ("Glint", "HeroGlint") if f"{layer}.{name}.R" in channels}
    return combined, depth, sources


def selective_glow(beauty, sources):
    """Add a soft halo and four arms to chosen emitters, with weaker hero diagonals."""
    from scipy.ndimage import gaussian_filter
    from scipy.signal import fftconvolve

    if not sources:
        return beauty
    h, w = beauty.shape[:2]
    rgb = beauty.copy()
    for name, source in sources.items():
        source = np.maximum(source, 0.0)
        # Limit optical energy without altering the emitter's RGB ratios.
        peak = source.max(axis=2, keepdims=True)
        source *= np.minimum(1.0, 16.0 / np.maximum(peak, 1e-6))
        radius = max(3, round(w * (0.030 if name == "HeroGlint" else 0.012)))
        offsets = np.arange(-radius, radius + 1, dtype=np.float32)
        profile = np.exp(-np.abs(offsets) / (radius * 0.24)) * (1.0 - np.abs(offsets) / radius)
        profile[radius] = 0.0
        profile /= profile.sum()
        rgb += gaussian_filter(source, (w * 0.004, w * 0.004, 0)) * 0.43
        rgb += gaussian_filter(source, (w * 0.011, w * 0.011, 0)) * 0.22
        rgb += fftconvolve(source, profile[None, :, None], axes=(1,), mode="same") * 0.28
        rgb += fftconvolve(source, profile[:, None, None], axes=(0,), mode="same") * 0.22
        if name == "HeroGlint":
            diagonal = np.diag(profile / np.sqrt(2.0)).astype("f4")
            rgb += fftconvolve(source, diagonal[:, :, None], axes=(0, 1), mode="same") * 0.11
            rgb += fftconvolve(source, diagonal[:, ::-1, None], axes=(0, 1), mode="same") * 0.11
    return np.maximum(rgb, 0.0)


def agx_display(config_path):
    """Use the same Blender AgX display and look as the Cycles kit."""
    import PyOpenColorIO as ocio

    config = ocio.Config.CreateFromFile(str(config_path))
    view = ocio.DisplayViewTransform(src="Linear Rec.709", display="sRGB", view="AgX")
    pipeline = ocio.LegacyViewingPipeline()
    pipeline.setDisplayViewTransform(view)
    pipeline.setLooksOverride("AgX - Medium High Contrast")
    pipeline.setLooksOverrideEnabled(True)
    return pipeline.getProcessor(config).getDefaultCPUProcessor()


def display_rgb(image, display):
    linear = np.array(image, dtype=np.float32, order="C", copy=True)
    display.applyRGB(linear)
    return np.rint(np.clip(linear, 0.0, 1.0) * 255.0).astype(np.uint8)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--exr"]:
        import argparse

        parser = argparse.ArgumentParser(description="Develop a selected-emitter EXR with AgX")
        parser.add_argument("--exr", required=True)
        parser.add_argument("--ocio", required=True)
        parser.add_argument("--out", required=True)
        args = parser.parse_args()
        beauty, _, sources = read_passes(args.exr)
        rgb = display_rgb(selective_glow(beauty, sources), agx_display(args.ocio))
        Image.fromarray(rgb).save(args.out)
        sys.exit(0)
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
