"""Assemble the verified picture reels, preserve the recorded performance, and publish both playback sizes."""

from pathlib import Path
import subprocess, json, struct, sys, time

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import require_success
from music import score_path
from reel_paths import REELS, choir_dir, reel_path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
import numpy as np
from scipy.ndimage import maximum_filter, gaussian_filter, label


def run(*args):
    subprocess.run(args, check=True)


def capture(*args):
    return subprocess.check_output(args)


def probe(path):
    return json.loads(
        capture("ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path))
    )


def audit(path, w, h, fps):
    data = probe(path)
    v, a = data["streams"]
    assert (
        v["codec_name"],
        int(v["width"]),
        int(v["height"]),
        v["avg_frame_rate"],
        int(v["nb_frames"]),
    ) == ("h264", w, h, f"{fps}/1", 227 * fps)
    assert (
        a["codec_name"] == "aac"
        and abs(float(a["duration"]) - 227) < 0.025
        and abs(float(data["format"]["duration"]) - 227) < 0.025
    )
    with path.open("rb") as f:
        boxes = []
        while len(header := f.read(8)) == 8:
            size, tag = struct.unpack(">I4s", header)
            boxes.append(tag)
            if size < 8:
                break
            f.seek(size - 8, 1)
    assert boxes.index(b"moov") < boxes.index(b"mdat")
    return data


def pcm(path):
    return np.frombuffer(
        capture(
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-i",
            str(path),
            "-map",
            "0:a",
            "-ac",
            "1",
            "-ar",
            "12000",
            "-f",
            "f32le",
            "-",
        ),
        "f4",
    )


def playback(master, small):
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
        "-level",
        "3.1",
        "-b:v",
        "1550k",
        "-maxrate",
        "2100k",
        "-bufsize",
        "4200k",
        "-g",
        "60",
        "-tag:v",
        "avc1",
        "-c:a",
        "aac",
        "-b:a",
        "112k",
        "-movflags",
        "+faststart",
        str(small),
    )
    audit(small, 1280, 720, 30)
    run(
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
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
    print("Playback copy decoded end to end.", flush=True)


def review(master, score, work):
    a, b = pcm(score), pcm(master)
    corr = float(np.corrcoef(a, b[: len(a)])[0, 1])
    assert corr > 0.997 and np.abs(b[len(a) + 2400 :]).max() < 1.0e-4
    # Decode the full picture and check the macro-to-wide build on representative shots.
    proc = subprocess.Popen(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(master),
            "-an",
            "-vf",
            "scale=128:72",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=subprocess.PIPE,
    )
    n = 128 * 72
    count = 0
    levels = []
    while buf := proc.stdout.read(n):
        assert len(buf) == n
        ar = np.frombuffer(buf, "u1").astype("i2")
        if count % 30 == 0:
            levels.append(float(ar.mean()))
        count += 1
    require_success(proc.wait(), "Master picture decode")
    assert count == 13620 and min(levels) > 2
    early = np.mean(levels[24:74])
    crest = np.mean(levels[370:400])
    assert crest > early * 1.35, (early, crest)
    times = [
        0.65,
        3.9,
        9.0,
        13.6,
        17.4,
        30.3,
        39.8,
        49.3,
        73.5,
        81.4,
        103.8,
        120.8,
        143.9,
        166.8,
        182.8,
        191.0,
        196.2,
        200.1,
        203.8,
        207.6,
        213.7,
        226.0,
    ]
    sheet = Image.new("RGB", (4 * 360, ((len(times) + 3) // 4) * 222))
    d = ImageDraw.Draw(sheet)
    peaks = {}
    for i, t in enumerate(times):
        raw = capture(
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            str(t),
            "-i",
            str(master),
            "-frames:v",
            "1",
            "-vf",
            "scale=960:540",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        )
        im = Image.frombytes("RGB", (960, 540), raw)
        x = i % 4 * 360
        y = i // 4 * 222
        sheet.paste(im.resize((360, 203)), (x, y))
        d.text((x + 5, y + 205), f"{t:.1f}s")
        ar = np.asarray(im.convert("L"), "f")
        spots = (ar == maximum_filter(ar, 5)) & (ar > 146) & (ar - gaussian_filter(ar, 3) > 22)
        peaks[t] = label(spots)[1]
    sheet.save(work / "delivery.jpg", quality=94)
    print(
        {
            "frames": count,
            "audio_match": round(corr, 7),
            "first_phrases_luma": round(early, 2),
            "final_chorus_luma": round(crest, 2),
            "late_frame_highlights": {t: peaks[t] for t in [182.8, 191.0, 196.2, 200.1]},
        },
        flush=True,
    )


def reel_sources(work, choir_reels=()):
    """The reel for every span: choir takes from the choir folder, the rest from work itself.

    Choir takes rendered for spans this edition does not use are an error, not silently dropped.
    """
    work = Path(work)
    choir = set(choir_reels)
    if outside := sorted(choir - set(range(REELS))):
        raise ValueError(f"Choir reels {outside} are outside 0..{REELS - 1}")
    used = {reel_path(work, i, choir=True).name for i in choir}
    stray = sorted(p.name for p in choir_dir(work).glob("p*.mp4") if p.name not in used)
    if stray:
        raise RuntimeError(
            f"{choir_dir(work)} holds choir reels {stray} that this finish does not use; "
            "pass them as choir_reels or move them away"
        )
    return [reel_path(work, i, choir=i in choir) for i in range(REELS)]


def finish(work, name, title, choir_reels=()):
    work = Path(work)
    score = score_path()
    dest = Path(__file__).resolve().parents[2] / "outputs"
    master = work / f"{name}-1080p60.mp4"
    small = work / f"{name}.mp4"
    parts = reel_sources(work, choir_reels)
    for i, p in enumerate(parts):
        deadline = time.monotonic() + 600
        while not p.is_file():
            if time.monotonic() > deadline:
                raise RuntimeError(f"Missing reel {p}")
            time.sleep(1)
        a = probe(p)["streams"][0]
        assert int(a["nb_frames"]) == min(600, 13620 - 600 * i)
    manifest = work / "reels.txt"
    manifest.write_text("".join(f"file '{p}'\n" for p in parts))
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
        str(score),
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c:v",
        "copy",
        "-af",
        "apad=whole_dur=227",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-t",
        "227",
        "-metadata",
        f"title=Our Mother Saves the World | {title}",
        "-movflags",
        "+faststart",
        str(master),
    )
    audit(master, 1920, 1080, 60)
    with ThreadPoolExecutor(max_workers=2) as ex:
        futures = [ex.submit(playback, master, small), ex.submit(review, master, score, work)]
        for task in futures:
            task.result()
    for p in [master, small]:
        out = dest / p.name
        assert not out.exists()
        p.rename(out)
        print(f"{out} ({out.stat().st_size:,} bytes)", flush=True)
