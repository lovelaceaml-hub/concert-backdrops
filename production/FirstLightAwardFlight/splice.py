"""Match cuts on the exact source frame using ISO BMFF edit lists and original camera packets."""

from pathlib import Path
import subprocess as sp, struct, json

work = Path("/private/tmp/s10-awardflight")
base = Path(__file__).resolve().parents[2] / "outputs/First-Light-1080p60.mp4"


def ff(*cmd):
    sp.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *map(str, cmd)], check=True)


def probe(p):
    return json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)]
        )
    )


def cut(src, start, frames, dest):
    ff(
        "-ss",
        f"{start / 60:.12f}",
        "-i",
        src,
        "-map",
        "0:v",
        "-frames:v",
        frames,
        "-c",
        "copy",
        "-video_track_timescale",
        "15360",
        dest,
    )
    assert int(probe(dest)["streams"][0]["nb_frames"]) == frames


def atoms(b):
    i = 0
    while i < len(b):
        n, t = struct.unpack_from(">I4s", b, i)
        assert n >= 8
        yield t, b[i + 8 : i + n]
        i += n


def box(t, b):
    return struct.pack(">I4s", len(b) + 8, t) + b


def kids(b):
    return dict(atoms(b))


def fix32(buf, idx, val):
    return buf[:idx] + struct.pack(">I", val) + buf[idx + 4 :]


def patch_moov(buf, edit_table, shift):
    total = sum(n for n, _ in edit_table) * 1000

    def traverse(b, video=False):
        out = b""
        for t, p in atoms(b):
            if t == b"mvhd":
                assert p[0] == 0 and struct.unpack_from(">I", p, 12)[0] == 60000
                p = fix32(p, 16, total)
            elif t == b"trak":
                h = kids(kids(p)[b"mdia"])[b"hdlr"]
                p = traverse(p, h[8:12] == b"vide")
            elif t == b"tkhd" and video:
                assert p[0] == 0
                p = fix32(p, 20, total)
            elif t in (b"mdia", b"minf", b"stbl", b"edts"):
                p = traverse(p, video)
            elif t == b"elst" and video:
                p = (
                    b"\0\0\0\0"
                    + struct.pack(">I", len(edit_table))
                    + b"".join(
                        struct.pack(">Iihh", dur * 1000, start * 256, 1, 0)
                        for dur, start in edit_table
                    )
                )
            elif t in (b"stco", b"co64"):
                fmt = "I" if t == b"stco" else "Q"
                p = p[:8] + b"".join(
                    struct.pack(">" + fmt, k[0] + shift)
                    for k in struct.iter_unpack(">" + fmt, p[8:])
                )
            out += box(t, p)
        return out

    return box(b"moov", traverse(buf))


def write_timeline(src, dst, edits):
    records = []
    with src.open("rb") as f:
        while head := f.read(8):
            n, t = struct.unpack(">I4s", head)
            assert n >= 8
            offset = f.tell() - 8
            if t == b"moov":
                moov = f.read(n - 8)
            else:
                f.seek(n - 8, 1)
            records.append((offset, n, t))
        assert records[-1][2] == b"moov" and records[0][2] == b"ftyp"
        future = patch_moov(moov, edits, 0)
        future = patch_moov(moov, edits, len(future))
        with dst.open("wb") as out:
            for idx, (offset, n, t) in enumerate(records):
                if t == b"moov":
                    continue
                f.seek(offset)
                while n:
                    data = f.read(min(n, 4 << 20))
                    out.write(data)
                    n -= len(data)
                if idx == 0:
                    out.write(future)


def join(parts, dest, edits, audio=None):
    manifest = work / (dest.stem + ".txt")
    manifest.write_text(
        "".join(
            f"file '{p}'\nduration {int(probe(p)['streams'][0]['nb_frames']) / 60:.9f}\n"
            for p in parts
        )
    )
    raw = work / (dest.stem + "-storage.mp4")
    args = ["-f", "concat", "-safe", "0", "-i", manifest]
    if audio:
        args += ["-i", audio, "-map", "0:v", "-map", "1:a"]
    else:
        args += ["-map", "0:v"]
    ff(*args, "-c", "copy", "-movie_timescale", "60000", "-video_track_timescale", "15360", raw)
    write_timeline(raw, dest, edits)


if __name__ == "__main__":
    cut(base, 600, 240, work / "test-a.mp4")
    cut(base, 2760, 180, work / "test-b.mp4")
    join([work / "test-a.mp4", work / "test-b.mp4"], work / "test.mp4", [(240, 0), (150, 270)])
