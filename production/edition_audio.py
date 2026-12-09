"""Fingerprint the AAC payload, presentation time and duration of each packet."""

import hashlib
from pathlib import Path
import subprocess


def audio_signature(path: Path) -> bytes:
    packets = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_packets",
            "-show_entries",
            "packet=pts_time,duration_time,data_hash:packet_side_data=side_data_type,skip_samples,discard_padding",
            "-show_data_hash",
            "sha256",
            "-of",
            "compact",
            str(path),
        ]
    )
    if b"data_hash=SHA256:" not in packets:
        raise ValueError(f"No audio packets with checksums in {path}")
    return ("SHA256=" + hashlib.sha256(packets).hexdigest() + "\n").encode("ascii")
