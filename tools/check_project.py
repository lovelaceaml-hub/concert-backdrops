"""Check the local production tree. Optionally verify all recorded release artifacts."""

import argparse
import hashlib
import json
import re
import subprocess
from fractions import Fraction
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]


# Released editions whose files and roles must always be accounted for.
RELEASES = {
    "First-Light-Spiral-Homecoming-Delivery.json": (
        10,
        {"master", "viewing copy", "editable source archive"},
    ),
    "Almighty God Review/The Royal Arrival - Delivery.json": (
        11,
        {"master", "viewing copy", "excerpt"},
    ),
}


def read_manifest(path, song, roles):
    manifest = json.loads(path.read_text())
    entries = manifest["files"]
    if (
        manifest["song"] != song
        or {e["role"] for e in entries} != roles
        or len(entries) != len(roles)
    ):
        raise ValueError(f"Unexpected song or release roles in {path}")
    duration = manifest["duration_seconds"]
    names = set()
    for entry in entries:
        name = entry["local_filename"]
        if not name or Path(name).name != name or name in (".", "..") or name.casefold() in names:
            raise ValueError(f"Invalid or duplicated release filename in {path}: {name!r}")
        names.add(name.casefold())
        if (
            type(entry["bytes"]) is not int
            or entry["bytes"] <= 0
            or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])
        ):
            raise ValueError(f"Invalid size or SHA-256 for {name}")
        if entry["role"] == "editable source archive":
            if Path(name).suffix != ".zip":
                raise ValueError(f"Expected a source archive for {name}")
            continue
        video = entry["video"]
        if (
            Path(name).suffix != ".mp4"
            or video["codec"] != "H.264"
            or any(
                type(video[k]) is not int or video[k] <= 0
                for k in ("width", "height", "frames", "frames_per_second")
            )
        ):
            raise ValueError(f"Invalid video description for {name}")
        full_length = duration * video["frames_per_second"]
        if entry["role"] == "excerpt":
            if video["frames"] > full_length:
                raise ValueError(f"Excerpt exceeds the full film: {name}")
        elif video["frames"] != full_length:
            raise ValueError(f"Frame count and duration disagree for {name}")
    return entries


def check_sources():
    production = ROOT / "production"
    sources = sorted(production.rglob("*.py"))
    for path in sources:
        compile(path.read_bytes(), str(path), "exec")
    data = sorted(p for p in production.rglob("*") if p.suffix in {".json", ".geojson"})
    for path in data:
        json.loads(path.read_text())
    print(f"Compiled {len(sources)} edition sources and parsed {len(data)} data files.")


def check_players(directory, require_media):
    for path in directory.rglob("*.html"):
        for name in re.findall(r"""["']([^"'< >][^"'<>\n]*?\.mp4)["']""", path.read_text(), re.I):
            if "://" in name:
                continue
            relative = Path(unquote(name))
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError(f"Unsafe player link in {path}: {name}")
            if require_media and not (path.parent / relative).is_file():
                raise FileNotFoundError(f"{path.name} references missing {name}")


def verify_artifact(directory, entry):
    path = directory / entry["local_filename"]
    if path.stat().st_size != entry["bytes"]:
        raise ValueError(f"Size mismatch for {path}")
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != entry["sha256"]:
        raise ValueError(f"SHA-256 mismatch for {path}")
    if video := entry.get("video"):
        streams = json.loads(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]
            )
        )["streams"]
        picture = next(s for s in streams if s["codec_type"] == "video")
        actual = (
            picture["codec_name"],
            picture["width"],
            picture["height"],
            Fraction(picture["avg_frame_rate"]),
            int(picture["nb_frames"]),
        )
        expected = (
            video["codec"].lower().replace(".", ""),
            video["width"],
            video["height"],
            video["frames_per_second"],
            video["frames"],
        )
        if actual != expected or sorted((s["codec_type"], s["codec_name"]) for s in streams) != [
            ("audio", "aac"),
            ("video", expected[0]),
        ]:
            raise ValueError(f"Unexpected streams in {path}: {actual}")
    print(f"Verified {path.name}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deliveries", action="store_true")
    parser.add_argument(
        "--review-media",
        action="store_true",
        help="also require all historical player media locally",
    )
    args = parser.parse_args()
    check_sources()
    directory = ROOT / "outputs"
    check_players(directory, args.review_media)
    registered = {directory / name for name in RELEASES}
    unknown = set(directory.rglob("*Delivery.json")) - registered
    if unknown:
        raise ValueError(f"Register the required roles for these deliveries: {sorted(unknown)}")
    for name, (song, roles) in RELEASES.items():
        path = directory / name
        for entry in read_manifest(path, song, roles):
            if args.deliveries:
                verify_artifact(path.parent, entry)
    print(f"Checked {len(RELEASES)} release manifests.")


if __name__ == "__main__":
    main()
