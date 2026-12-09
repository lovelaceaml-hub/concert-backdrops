"""Validate and hash displayed H.264 frames in the First Light editions."""

import hashlib
import json
import struct
import subprocess as sp
from fractions import Fraction


class ConformError(RuntimeError):
    """A failed delivery check. Raised explicitly so `python -O` cannot skip it."""


def require(ok, message):
    if not ok:
        raise ConformError(message)


def slice_hash(raw, where="packet"):
    """Hash only the coded slice NAL units, so in-band SPS/PPS/SEI never change a picture."""
    h = hashlib.blake2b(digest_size=16)
    offset = 0
    found = False
    while offset < len(raw):
        require(offset + 5 <= len(raw), f"Truncated NAL header in {where}")
        size = struct.unpack_from(">I", raw, offset)[0]
        offset += 4
        require(0 < size <= len(raw) - offset, f"Truncated NAL unit in {where}")
        if raw[offset] & 31 in (1, 2, 3, 4, 5):
            h.update(raw[offset : offset + size])
            found = True
        offset += size
    require(found, f"No coded slice in {where}")
    return h.hexdigest()


def pictures(path, *, allow_offset=False):
    """Read displayed frames in presentation order and validate their 60 fps clock."""
    info = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=time_base:packet=pts,flags,pos,size",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    tick = Fraction(info["streams"][0]["time_base"]) * 60
    shown = []
    for pkt in info.get("packets", []):
        if "D" in pkt.get("flags", ""):
            continue
        require(
            all(str(pkt.get(k, "N/A")) != "N/A" for k in ("pts", "pos", "size")),
            f"{path}: packet without timestamp or position",
        )
        shown.append((int(pkt["pts"]), int(pkt["pos"]), int(pkt["size"])))
    require(shown, f"{path}: no displayed pictures")
    shown.sort()
    origin = shown[0][0] if allow_offset else 0
    result = []
    with open(path, "rb") as f:
        for pts, pos, size in shown:
            require(
                (pts - origin) * tick == len(result),
                f"{path}: picture at pts {pts} is not frame {len(result)}",
            )
            f.seek(pos)
            raw = f.read(size)
            require(len(raw) == size, f"{path}: short read at byte {pos}")
            result.append(slice_hash(raw, f"{path} frame {len(result)}"))
    return result
