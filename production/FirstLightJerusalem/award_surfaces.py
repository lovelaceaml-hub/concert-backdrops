"""Recover fine detail from the Church's original exhibit photography, in the native object UVs."""

from PIL import Image
import numpy as np

import cv2
import craft

original = craft.source


def document_scan(key, im):
    # Only these two archival pairs show the exact same certificate, date, lettering and seal.
    if key not in ("H19", "H63"):
        return im
    ref = np.array(
        Image.open(craft.REF / ("KOR.ref" if key == "H19" else "KOR2.ref")).convert("RGB")
    )
    base = np.array(im.convert("RGB"))
    detector = cv2.SIFT_create(4200, contrastThreshold=0.009)
    pts, a = detector.detectAndCompute(cv2.cvtColor(ref, cv2.COLOR_RGB2GRAY), None)
    pts2, b = detector.detectAndCompute(cv2.cvtColor(base, cv2.COLOR_RGB2GRAY), None)
    if a is None or b is None or len(b) < 2:
        return im
    good = [
        pair[0]
        for pair in cv2.BFMatcher().knnMatch(a, b, k=2)
        if len(pair) == 2 and pair[0].distance < 0.73 * pair[1].distance
    ]
    if len(good) < 12:
        return im
    src = np.float32([pts[m.queryIdx].pt for m in good])
    dst = np.float32([pts2[m.trainIdx].pt for m in good])
    matrix, mask = cv2.estimateAffinePartial2D(
        src, dst, method=cv2.RANSAC, ransacReprojThreshold=2.0
    )
    if matrix is None or mask.sum() < 15:
        return im
    h, w = base.shape[:2]
    scale = 3
    bw, bh = w * scale, h * scale
    enlarged = cv2.resize(base, (bw, bh), interpolation=cv2.INTER_LANCZOS4)
    reg = cv2.warpAffine(ref, matrix * scale, (bw, bh), flags=cv2.INTER_LANCZOS4)
    # Retain the original mounting, native ink color and the unobstructed top right corner.
    yy, xx = np.indices((bh, bw))
    x = xx / scale / w
    y = yy / scale / h
    region = (x > 0.14) & (x < 0.559) & (y > 0.149) & (y < 0.855) & ~((x > 0.39) & (y < 0.45))
    low = cv2.GaussianBlur(reg, (0, 0), 2.4).astype(float)
    high = reg.astype(float) - low
    m = cv2.GaussianBlur(region.astype("f4"), (0, 0), 5.5)
    eq = cv2.GaussianBlur(enlarged, (0, 0), 2.1) + high * 1.13
    mixed = enlarged * (1.0 - m[:, :, None] * 0.72) + eq * m[:, :, None] * 0.72
    print("Registered verified archival certificate", key, int(mask.sum()), flush=True)
    return Image.fromarray(np.uint8(np.clip(mixed, 0, 255))).convert("RGBA")


def archival(key):
    return document_scan(key, original(key))


def plate(im):
    alpha = im.getchannel("A")
    raw = np.asarray(im.convert("RGB"))
    scale = 2450 / max(im.size)
    sz = (round(im.width * scale), round(im.height * scale))
    color = cv2.resize(raw, sz, interpolation=cv2.INTER_LANCZOS4)
    lab = cv2.cvtColor(color, cv2.COLOR_RGB2LAB)
    lum = lab[:, :, 0].astype("f4")
    low = cv2.GaussianBlur(lum, (0, 0), 1.22)
    mid = cv2.GaussianBlur(lum, (0, 0), 5.6)
    detail = np.clip(lum - low, -15, 15) * 0.68 + np.clip(low - mid, -19, 19) * 0.36
    lab[:, :, 0] = np.clip(lum + detail, 0, 255).astype("u1")
    final = Image.fromarray(cv2.cvtColor(lab, cv2.COLOR_LAB2RGB))
    final.putalpha(alpha.resize(sz, Image.Resampling.LANCZOS))
    return final
