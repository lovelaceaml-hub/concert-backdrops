"""Conform changed passages on intra frames; preserve camera packets elsewhere and verify the concert clock."""

from pathlib import Path
from fractions import Fraction
import hashlib, json, struct, subprocess as sp
from tempfile import TemporaryDirectory

from release_tools import publish, require

work = Path("/private/tmp/almighty-regal")
folder = Path(__file__).resolve().parents[2] / "outputs/Almighty God Review"
base = folder / "Almighty God - Marching Cut 1080p60.mp4"
edited = work / "polished.mp4"
coda = work / "last.mp4"
master = folder / "Almighty God - Nations to Zion 1080p60.mp4"
playback = folder / "Almighty God - Nations to Zion.mp4"


def ff(*args):
    return sp.check_output(["ffmpeg", "-y", "-nostdin", "-v", "error", *map(str, args)])


def probe(path, *args):
    return json.loads(sp.check_output(["ffprobe", "-v", "error", *args, "-of", "json", str(path)]))


def packets(path):
    return probe(
        path,
        "-select_streams",
        "v:0",
        "-show_packets",
        "-show_entries",
        "packet=pts,flags,pos,size",
    )["packets"]


def hashes(path, pkts):
    out = []
    with path.open("rb") as src:
        for pkt in pkts:
            src.seek(int(pkt["pos"]))
            data = src.read(int(pkt["size"]))
            off = 0
            digest = hashlib.blake2b(digest_size=16)
            while off < len(data):
                size = struct.unpack_from(">I", data, off)[0]
                off += 4
                if data[off] & 31 in (1, 2, 3, 4, 5):
                    digest.update(data[off : off + size])
                off += size
            require(off == len(data), f"Malformed H.264 sample at byte {pkt['pos']} of {path}")
            out.append(digest.digest())
    return out


def audio(path):
    return ff("-i", path, "-map", "0:a", "-c", "copy", "-f", "hash", "-")


def metadata(path, rate):
    info = probe(path, "-show_streams", "-show_format")
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    pkts = packets(path)
    dt = Fraction(video["time_base"])
    require(
        all(int(p["pts"]) * dt == Fraction(i, rate) for i, p in enumerate(pkts)),
        f"{path.name}: picture timestamps are not on the {rate} fps concert clock",
    )
    require(
        len(pkts) == 275 * rate and abs(float(info["format"]["duration"]) - 275) < 0.001,
        f"{path.name}: {len(pkts)} pictures, expected {275 * rate} over 275 s",
    )
    require(
        (video["width"], video["height"]) == ((1920, 1080) if rate == 60 else (1280, 720)),
        f"{path.name}: unexpected size {video['width']}x{video['height']}",
    )
    require(audio(path) == audio(base), f"{path.name}: the original soundtrack changed")
    return pkts


def build_master(temp):
    """Splice the edit into temp and verify it. Returns the edit ranges and spans."""
    bp = packets(base)
    ep = packets(edited)
    require(
        len(bp) == len(ep) == 16500,
        f"Expected 16,500 pictures in both films, found {len(bp)} and {len(ep)}",
    )
    keys = lambda pk: [i for i, p in enumerate(pk) if "K" in p["flags"]]
    original_keys = keys(bp) + [16500]
    edit_keys = keys(ep)
    sections = []
    for a, b in [
        (47.72, 54.18),
        (97.78, 99.51),
        (117.07, 126.04),
        (130.4, 139.27),
        (141.6, 154.27),
        (185.92, 189.18),
        (197.2, 210.40),
    ]:
        start = max(i for i in edit_keys if i <= a * 60)
        end = min(i for i in original_keys if i >= b * 60)
        if sections and start <= sections[-1][1]:
            sections[-1] = (sections[-1][0], end)
        else:
            sections.append((start, end))
    spans = []
    last = 0
    for a, b in sections:
        if a > last:
            spans.append((base, last, a))
        spans.append((edited, a, b))
        last = b
    if last < 15240:
        spans.append((base, last, 15240))
    spans.append((coda, 15240, 16500))
    manifest = []
    for j, (src, a, b) in enumerate(spans):
        p = work / f"cut-{j:02}.mp4"
        ff(
            "-ss",
            f"{(0 if src == coda else a) / 60:.12f}",
            "-i",
            src,
            "-map",
            "0:v:0",
            "-frames:v",
            b - a,
            "-c",
            "copy",
            "-video_track_timescale",
            "60000",
            p,
        )
        require(len(packets(p)) == b - a, f"Cut from {src.name} {a}..{b} has the wrong length")
        manifest.append(f"file '{p}'\nduration {(b - a) / 60:.12f}\n")
    listing = work / "sequence.ffconcat"
    listing.write_text("".join(manifest))
    ff(
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        listing,
        "-i",
        base,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c",
        "copy",
        "-video_track_timescale",
        "60000",
        "-movflags",
        "+faststart",
        temp,
    )
    mp = metadata(temp, 60)
    dest = hashes(temp, mp)
    orig = hashes(base, bp)
    new = hashes(edited, ep)
    tail = hashes(coda, packets(coda))
    for source, a, b in spans:
        expected = tail if source == coda else (orig if source == base else new)[a:b]
        require(dest[a:b] == expected, f"Pictures {a}..{b} differ from {source.name}")
    # Verify that the stream can be decoded end to end before publishing.
    ff("-xerror", "-hwaccel", "videotoolbox", "-i", temp, "-map", "0:v", "-an", "-f", "null", "-")
    return sections, spans


def report_master(sections, spans):
    print(
        "Verified master: 16,500 H.264 pictures, AAC checksum",
        audio(master).decode().strip(),
        "original pictures",
        sum(b - a for s, a, b in spans if s == base),
        "edit ranges",
        sections,
        flush=True,
    )


def build_playback(source, temp):
    """Transcode the verified master at source into the 30 fps playback copy at temp."""
    ff(
        "-hwaccel",
        "videotoolbox",
        "-hwaccel_output_format",
        "videotoolbox_vld",
        "-i",
        source,
        "-vf",
        "fps=30,scale_vt=w=1280:h=720",
        "-c:v",
        "h264_videotoolbox",
        "-profile:v",
        "main",
        "-b:v",
        "2550k",
        "-g",
        "60",
        "-bf",
        "0",
        "-c:a",
        "copy",
        "-video_track_timescale",
        "60000",
        "-movflags",
        "+faststart",
        temp,
    )
    metadata(temp, 30)
    ff("-xerror", "-hwaccel", "videotoolbox", "-i", temp, "-map", "0:v", "-an", "-f", "null", "-")


def assemble():
    """Publish only the master. deliver() also rebuilds the playback copy and keeps them paired."""
    with TemporaryDirectory(prefix=".deliver-", dir=folder) as scratch:
        temp = Path(scratch) / "master.mp4"
        ranges = build_master(temp)
        publish([(temp, master)])
    report_master(*ranges)


def compact():
    """Rebuild only the playback copy from the published master."""
    with TemporaryDirectory(prefix=".deliver-", dir=folder) as scratch:
        temp = Path(scratch) / "view.mp4"
        build_playback(master, temp)
        publish([(temp, playback)])
    print("Verified 8,250-frame playback copy and original AAC.", flush=True)


def deliver():
    """Build and verify the master and its playback copy, then publish both together."""
    with TemporaryDirectory(prefix=".deliver-", dir=folder) as scratch:
        staged_master = Path(scratch) / "master.mp4"
        staged_playback = Path(scratch) / "view.mp4"
        ranges = build_master(staged_master)
        build_playback(staged_master, staged_playback)
        publish([(staged_master, master), (staged_playback, playback)])
    report_master(*ranges)
    print("Verified 8,250-frame playback copy and original AAC.", flush=True)


if __name__ == "__main__":
    deliver()
