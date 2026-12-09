from pathlib import Path
import json, struct, subprocess as sp, time
from concurrent.futures import ThreadPoolExecutor

root = Path(__file__).resolve().parents[2]
out = root / "outputs"
tmp = Path("/private/tmp/s10-inlays")
base = out / "First-Light-1080p60.mp4"
master = tmp / "First-Light-Awards-1080p60.mp4"
small = tmp / "First-Light-Awards.mp4"


def run(*args):
    sp.run(args, check=True)


def capture(*args):
    return sp.check_output(args)


def probe(p):
    return json.loads(
        capture("ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(p))
    )


def cut(a, b):
    p = tmp / f"original-{a}-{b}.mp4"
    run(
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-ss",
        str(a),
        "-t",
        str(b - a),
        "-i",
        str(base),
        "-map",
        "0:v",
        "-c",
        "copy",
        str(p),
    )
    return p


parts = []
touched = [(46, 54), (102, 108), (166, 174)]
for a, b, key in [
    (0, 46, None),
    (46, 54, "korea"),
    (54, 102, None),
    (102, 108, "us"),
    (108, 166, None),
    (166, 174, "uk"),
    (174, 227, None),
]:
    p = tmp / f"{key}.mp4" if key else cut(a, b)
    parts.append((p, b - a))
for p, d in parts:
    for i in range(240):
        if p.exists():
            try:
                n = int(probe(p)["streams"][0]["nb_frames"])
                if n == d * 60:
                    break
            except (KeyError, sp.CalledProcessError):
                pass
        time.sleep(1)
    else:
        raise RuntimeError(f"Incomplete segment {p}")
manifest = tmp / "final.txt"
manifest.write_text("".join(f"file '{p}'\n" for p, _ in parts))
run(
    "ffmpeg",
    "-nostdin",
    "-v",
    "error",
    "-y",
    "-f",
    "concat",
    "-safe",
    "0",
    "-i",
    str(manifest),
    "-i",
    str(base),
    "-map",
    "0:v",
    "-map",
    "1:a",
    "-c",
    "copy",
    "-metadata",
    "title=Our Mother Saves the World | First Light with Awards",
    "-movflags",
    "+faststart",
    str(master),
)


def structure(path, w, h, rate):
    d = probe(path)
    v, a = d["streams"]
    assert (v["width"], v["height"], v["avg_frame_rate"], int(v["nb_frames"])) == (
        w,
        h,
        f"{rate}/1",
        227 * rate,
    )
    assert a["codec_name"] == "aac" and abs(float(d["format"]["duration"]) - 227) < 0.001
    with path.open("rb") as f:
        tags = []
        while b := f.read(8):
            n, tag = struct.unpack(">I4s", b)
            tags.append(tag)
            if n < 8:
                break
            f.seek(n - 8, 1)
    assert tags.index(b"moov") < tags.index(b"mdat")


def audio(path):
    return capture(
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(path),
        "-map",
        "0:a",
        "-c:a",
        "copy",
        "-f",
        "hash",
        "-hash",
        "sha256",
        "-",
    )


def picture(path):
    data = capture(
        "ffmpeg",
        "-v",
        "error",
        "-xerror",
        "-hwaccel",
        "videotoolbox",
        "-hwaccel_output_format",
        "videotoolbox_vld",
        "-i",
        str(path),
        "-map",
        "0:v",
        "-vf",
        "scale_vt=w=192:h=108,hwdownload,format=nv12",
        "-f",
        "framemd5",
        "-",
    )
    return [line.split(b",")[-1].strip() for line in data.splitlines() if not line.startswith(b"#")]


def playback():
    run(
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-hwaccel",
        "videotoolbox",
        "-hwaccel_output_format",
        "videotoolbox_vld",
        "-i",
        str(master),
        "-map",
        "0:v",
        "-map",
        "0:a",
        "-vf",
        "fps=30,scale_vt=w=1280:h=720",
        "-c:v",
        "h264_videotoolbox",
        "-profile:v",
        "main",
        "-b:v",
        "1900k",
        "-maxrate",
        "2600k",
        "-bufsize",
        "5200k",
        "-g",
        "60",
        "-tag:v",
        "avc1",
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        str(small),
    )
    structure(small, 1280, 720, 30)
    assert audio(base) == audio(small)
    run(
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-hwaccel",
        "videotoolbox",
        "-i",
        str(small),
        "-map",
        "0:v",
        "-map",
        "0:a",
        "-f",
        "null",
        "-",
    )


def aligned():
    structure(master, 1920, 1080, 60)
    assert audio(base) == audio(master)
    aa = picture(base)
    bb = picture(master)
    assert len(aa) == len(bb) == 13620
    outside = [i for i in range(13620) if not any(a * 60 <= i < b * 60 for a, b in touched)]
    bad = [i for i in outside if aa[i] != bb[i]]
    assert len(bad) == 0, (len(bad), bad[:12])
    print(
        f"{len(outside)} frames outside the three award segments match the source. Original compressed audio matches end to end.",
        flush=True,
    )


with ThreadPoolExecutor(max_workers=2) as ex:
    fs = [ex.submit(aligned), ex.submit(playback)]
    for job in fs:
        job.result()
for p in [master, small]:
    target = out / p.name
    assert not target.exists()
    p.rename(target)
    print(target, flush=True)
