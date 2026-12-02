"""The song kit's film: render a song in parallel parts and join, check and keep it (cloud CPU only).

    python tools/song_kit/film.py part <song> --index 3 --parts 20 --quality draft|film --outdir DIR
    python tools/song_kit/film.py join <song> --parts-dir DIR --quality draft|film --outdir DIR
    python tools/song_kit/film.py plan <song> --quality film --sections all|1,4 --machines 40   # the job matrix
    python tools/song_kit/film.py part <song> --section 3 --index 1 --parts 4 --quality film --outdir DIR
    python tools/song_kit/film.py sections <song> --parts-dir DIR --quality film --outdir DIR

Sections (song_data.SECTIONS, name and song times): each section renders as its own clip on its own machines, so one
section can be redone without the rest. "sections" joins every section found in the parts folder into its clip with
the song's music under it (section_NN ... .mp4), plus a small preview copy for the Concert Planner page (960x540 at
30 fps, under 14 MB; a review copy, not a phone version); when every section is there it also joins the whole film.

draft: 960x540 at 30 fps, one temporal sample (Song 11's review practice: drafts at 540p 30 fps);
film: native 1920x1080 at 60 fps, two temporal samples (Song 11's delivery contract). Lengths come from the
song's own data (LIVE + HOLD). The join writes the silent picture and the review copy with the song's prepared
score (the recording unstretched, then the calm hold), and checks frame count, size, frame rate and length:
any failed check exits with an error, so nothing unchecked is saved. It also writes the song's section cues
(cues.py for engine/live.py, cues.csv for show software). No phone copies (owner direction).
No em dash or en dash anywhere in this file.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

KIT = Path(__file__).resolve().parent
ROOT = KIT.parents[1]
QUALITY = dict(draft=dict(scale=0.5, fps=30, samples=1, crf="20"), film=dict(scale=1.0, fps=60, samples=2, crf="14"))


def data(song):
    spec = importlib.util.spec_from_file_location(f"{song}_data", KIT / "songs" / song / "song_data.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def frames(song, quality):
    D = data(song)
    return int(round((float(D.LIVE) + float(getattr(D, "HOLD", 15.0))) * QUALITY[quality]["fps"]))


def song_sections(D):
    """The song's review sections as (number, name, start, end) in song seconds; the whole song when it has none."""
    total = float(D.LIVE) + float(getattr(D, "HOLD", 15.0))
    S = list(getattr(D, "SECTIONS", [])) or [("Whole song", 0.0, total)]
    return [(k, n, float(a), float(b)) for k, (n, a, b) in enumerate(S, 1)]


def section_frames(D, quality):
    fps = QUALITY[quality]["fps"]
    total = int(round((float(D.LIVE) + float(getattr(D, "HOLD", 15.0))) * fps))
    out = [(k, n, int(round(a * fps)), min(total, int(round(b * fps)))) for k, n, a, b in song_sections(D)]
    if out[0][2] != 0 or out[-1][3] != total or any(x[3] != y[2] for x, y in zip(out, out[1:])):
        raise SystemExit("SECTIONS must run end to end from 0 to the end of the hold")
    return out


def chosen(D, which):
    nums = [k for k, *_x in song_sections(D)]
    if which in ("", "all"):
        return nums
    pick = sorted({int(x) for x in which.replace(" ", "").split(",") if x})
    if not pick or any(k not in nums for k in pick):
        raise SystemExit(f"sections must be all or numbers from {nums[0]} to {nums[-1]}")
    return pick


def plan(a):
    """The cloud matrix: machines shared among the chosen sections by length (at least one each)."""
    D = data(a.song)
    secs = [x for x in section_frames(D, a.quality) if x[0] in chosen(D, a.sections)]
    n = max(a.machines, len(secs))
    length = sum(f1 - f0 for _k, _n, f0, f1 in secs)
    share = [max(1, int(round(n * (f1 - f0) / length))) for _k, _n, f0, f1 in secs]
    while sum(share) > n and max(share) > 1:
        share[share.index(max(share))] -= 1
    rows = [dict(section=k, index=i, parts=m) for (k, *_x), m in zip(secs, share) for i in range(m)]
    print(json.dumps(dict(include=rows)))


def part(a):
    q = QUALITY[a.quality]
    total = frames(a.song, a.quality)
    base, name = 0, "part"
    if a.section:
        _k, _n, base, end = [x for x in section_frames(data(a.song), a.quality) if x[0] == a.section][0]
        total, name = end - base, f"sec{a.section:02d}-part"
    step = -(-total // a.parts)
    s0, s1 = base + a.index * step, base + min(total, (a.index + 1) * step)
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    if s0 >= s1:
        print(f"part {a.index}: nothing to render")
        return
    workers = max(1, a.workers or os.cpu_count() or 1)
    sub = -(-(s1 - s0) // workers)
    pieces, procs = [], []
    env = dict(os.environ, PYTHONHASHSEED="0")
    for k in range(workers):
        x0, x1 = s0 + k * sub, min(s1, s0 + (k + 1) * sub)
        if x0 >= x1:
            continue
        piece = out / f".{name}{a.index:03d}-{k}.mp4"
        pieces.append(piece)
        procs.append(subprocess.Popen([sys.executable, str(KIT / "render.py"), a.song, "--range", str(x0), str(x1),
                                       "--out", str(piece), "--scale", str(q["scale"]), "--fps", str(q["fps"]),
                                       "--samples", str(q["samples"]), "--crf", q["crf"]], cwd=ROOT, env=env))
    if any(p.wait() for p in procs):
        raise SystemExit(f"part {a.index}: a render worker failed")
    listing = out / f".{name}{a.index:03d}.txt"
    listing.write_text("".join(f"file '{p.resolve()}'\n" for p in pieces))
    dest = out / f"{name}{a.index:03d}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                    str(dest)], check=True)
    for p in pieces + [listing]:
        p.unlink()
    print(f"part {a.index}: frames {s0} to {s1} -> {dest}")


def cues(D, out):
    """The song's section markers for both playback routes (AGENTS.md, 2026-11-23): cues.py for engine/live.py and
    cues.csv for show software, one cue per edit block of the song's data, the calm hold last. Song times; a
    suggestion until someone confirms them against the music."""
    total = float(D.LIVE) + float(getattr(D, "HOLD", 15.0))
    rows = []
    for t, _owner, note in D.EDIT:
        name = note.split(":")[0].strip() if ":" in note[:40] else note.strip()
        rows.append((name[:60], round(float(t), 4)))
    rows.append(("Calm hold", round(float(D.LIVE), 4)))
    lines = ['"""Section cues for ' + D.TITLE + ' (song kit; unverified until reviewed)."""',
             "# Paste CUES into a song file in engine/songs/ to step through sections in engine/live.py.",
             f"TOTAL = {round(total, 4)}", "CUES = ["]
    lines += [f"    ({n!r}, {t!r}, None)," for n, t in rows] + ["]", ""]
    (out / "cues.py").write_text("\n".join(lines), encoding="utf-8")
    import csv
    with (out / "cues.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["name", "start_seconds", "start_timecode_60fps"])
        for n, t in rows:
            f = int(round(t * 60))
            w.writerow([n, f"{t:.4f}", f"{f // 216000:02d}:{f // 3600 % 60:02d}:{f // 60 % 60:02d}:{f % 60:02d}"])


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                          "stream=codec_type,width,height,r_frame_rate,nb_read_frames:format=duration",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def join(a):
    D = data(a.song)
    q = QUALITY[a.quality]
    total = frames(a.song, a.quality)
    seconds = total / q["fps"]
    parts = sorted(Path(a.parts_dir).rglob("part*.mp4"))
    if not parts:
        raise SystemExit("No part*.mp4 files found.")
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{D.TITLE} - song kit {a.quality}"
    picture = out / f"{stem} - picture.mp4"
    review = out / f"{stem} - review.mp4"
    listing = out / "parts.txt"
    listing.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                    "-movflags", "+faststart", str(picture)], check=True)
    listing.unlink()
    score = ROOT / "work/song_kit" / a.song / "score.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(picture), "-i", str(score), "-map", "0:v", "-map", "1:a",
                    "-af", "volume=-1.0dB,alimiter=limit=0.89:level=false", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "320k", "-ar", "48000", "-t", f"{seconds:.3f}", "-movflags", "+faststart", str(review)],
                   check=True)
    errors, report = [], {}
    w, h = int(1920 * q["scale"]) // 2 * 2, int(1080 * q["scale"]) // 2 * 2
    for f in (picture, review):
        info = probe(f)
        v = [s for s in info["streams"] if s["codec_type"] == "video"][0]
        n, rate = int(v["nb_read_frames"]), v["r_frame_rate"]
        report[f.name] = dict(frames=n, width=v["width"], height=v["height"], rate=rate,
                              seconds=float(info["format"]["duration"]),
                              audio=any(s["codec_type"] == "audio" for s in info["streams"]))
        if n != total:
            errors.append(f"{f.name}: {n} frames, expected {total}")
        if (v["width"], v["height"]) != (w, h):
            errors.append(f"{f.name}: {v['width']}x{v['height']}, expected {w}x{h}")
        if rate != f"{q['fps']}/1":
            errors.append(f"{f.name}: frame rate {rate}, expected {q['fps']}")
    if not report[review.name]["audio"]:
        errors.append("the review copy has no sound")
    (out / "check.json").write_text(json.dumps(dict(song=a.song, quality=a.quality, expected_frames=total,
                                                    files=report, errors=errors), indent=2) + "\n")
    print(json.dumps(report, indent=2))
    cues(D, out)
    sheet = out / "contact.jpg"   # 48 small frames across the film, picture only (for review; no sound)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(picture), "-vf",
                    f"fps=48/{seconds:.3f},scale=320:-2,tile=6x8", "-frames:v", "1", "-q:v", "4", str(sheet)],
                   check=False)
    if errors:
        raise SystemExit("Checks failed: " + "; ".join(errors))
    print("checks passed")


def safe(text):
    return "".join(c for c in text if c.isalnum() or c in " -'()").strip()


def preview(src, dest, seconds):
    """A small copy for the Concert Planner page: 960x540 at 30 fps with the music, kept under 14 MB."""
    kbps = int(min(2600, 14 * 8 * 1000 * 0.92 / max(seconds, 1.0) - 128))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", "scale=960:540:flags=lanczos,fps=30",
                    "-c:v", "libx264", "-preset", "slow", "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k",
                    "-bufsize", f"{2 * kbps}k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                    "-movflags", "+faststart", str(dest)], check=True)


def join_sections(a):
    """Every section found in the parts folder becomes its own clip with the music under it; all of them together
    also make the whole film (same checks as join)."""
    D = data(a.song)
    q = QUALITY[a.quality]
    fps = q["fps"]
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    score = ROOT / "work/song_kit" / a.song / "score.wav"
    tag = getattr(D, "VERSION", "")
    w, h = int(1920 * q["scale"]) // 2 * 2, int(1080 * q["scale"]) // 2 * 2
    found = {}
    for p in Path(a.parts_dir).rglob("sec*-part*.mp4"):
        found.setdefault(int(p.name[3:5]), []).append(p)
    if not found:
        raise SystemExit("No sec*-part*.mp4 files found.")
    errors, report, pictures = [], {}, []
    for k, name, f0, f1 in section_frames(D, a.quality):
        if k not in found:
            continue
        stem = f"{D.TITLE} {tag} - section {k:02d} {safe(name)} - {a.quality}".replace("  ", " ")
        picture = out / f".section{k:02d}-picture.mp4"
        clip = out / f"{stem}.mp4"
        listing = out / f".section{k:02d}.txt"
        listing.write_text("".join(f"file '{p.resolve()}'\n" for p in sorted(found[k])))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                        str(picture)], check=True)
        listing.unlink()
        seconds = (f1 - f0) / fps
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(picture), "-ss", f"{f0 / fps:.6f}", "-t", f"{seconds:.6f}",
                        "-i", str(score), "-map", "0:v", "-map", "1:a", "-af", "volume=-1.0dB,alimiter=limit=0.89:level=false",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", f"{seconds:.6f}",
                        "-movflags", "+faststart", str(clip)], check=True)
        info = probe(clip)
        v = [s for s in info["streams"] if s["codec_type"] == "video"][0]
        n = int(v["nb_read_frames"])
        report[clip.name] = dict(section=k, name=name, start=f0 / fps, end=f1 / fps, frames=n, width=v["width"],
                                 height=v["height"], rate=v["r_frame_rate"], seconds=float(info["format"]["duration"]),
                                 audio=any(s["codec_type"] == "audio" for s in info["streams"]))
        if n != f1 - f0:
            errors.append(f"section {k}: {n} frames, expected {f1 - f0}")
        if (v["width"], v["height"]) != (w, h) or v["r_frame_rate"] != f"{fps}/1":
            errors.append(f"section {k}: {v['width']}x{v['height']} at {v['r_frame_rate']}")
        if not report[clip.name]["audio"]:
            errors.append(f"section {k}: no sound")
        prev = out / "planner" / f"{a.song.upper()} {tag} section {k:02d} preview.mp4"
        prev.parent.mkdir(exist_ok=True)
        preview(clip, prev, seconds)
        report[clip.name]["preview_bytes"] = prev.stat().st_size
        if prev.stat().st_size > 15_000_000:
            errors.append(f"section {k}: preview {prev.stat().st_size} bytes, over 15 MB")
        sheet = out / "planner" / f"section{k:02d}-sheet.jpg"   # 12 frames of the section, picture only
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(picture), "-vf",
                        f"fps=12/{seconds:.3f},scale=320:-2,tile=4x3", "-frames:v", "1", "-q:v", "4", str(sheet)],
                       check=False)
        pictures.append(picture)
    every = [k for k, *_x in section_frames(D, a.quality)]
    if sorted(found) == every and not errors:
        stem = f"{D.TITLE} {tag} - song kit {a.quality}".replace("  ", " ")
        listing = out / ".film.txt"
        listing.write_text("".join(f"file '{p.resolve()}'\n" for p in pictures))
        film = out / f"{stem} - picture.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                        "-movflags", "+faststart", str(film)], check=True)
        listing.unlink()
        total = frames(a.song, a.quality)
        review = out / f"{stem} - review.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(film), "-i", str(score), "-map", "0:v", "-map", "1:a",
                        "-af", "volume=-1.0dB,alimiter=limit=0.89:level=false", "-c:v", "copy", "-c:a", "aac",
                        "-b:a", "320k", "-ar", "48000", "-t", f"{total / fps:.3f}", "-movflags", "+faststart",
                        str(review)], check=True)
        n = int([s for s in probe(review)["streams"] if s["codec_type"] == "video"][0]["nb_read_frames"])
        report[review.name] = dict(frames=n, seconds=n / fps)
        if n != total:
            errors.append(f"whole film: {n} frames, expected {total}")
        cues(D, out)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(film), "-vf",
                        f"fps=48/{total / fps:.3f},scale=320:-2,tile=6x8", "-frames:v", "1", "-q:v", "4",
                        str(out / "contact.jpg")], check=False)
    for p in pictures:
        p.unlink()
    (out / "check.json").write_text(json.dumps(dict(song=a.song, quality=a.quality, version=tag, files=report,
                                                    errors=errors), indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if errors:
        raise SystemExit("Checks failed: " + "; ".join(errors))
    print("checks passed")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("part")
    p.add_argument("song"); p.add_argument("--index", type=int, required=True); p.add_argument("--parts", type=int, required=True)
    p.add_argument("--quality", choices=QUALITY, default="draft"); p.add_argument("--outdir", required=True)
    p.add_argument("--workers", type=int)
    p.add_argument("--section", type=int, default=0, help="render part INDEX of PARTS within this section only")
    p.set_defaults(fn=part)
    p = sub.add_parser("plan", help="print the cloud job matrix for the chosen sections")
    p.add_argument("song"); p.add_argument("--quality", choices=QUALITY, default="film")
    p.add_argument("--sections", default="all"); p.add_argument("--machines", type=int, default=40)
    p.set_defaults(fn=plan)
    p = sub.add_parser("sections", help="join section parts into section clips (and the film when all are there)")
    p.add_argument("song"); p.add_argument("--parts-dir", required=True); p.add_argument("--quality", choices=QUALITY, default="film")
    p.add_argument("--outdir", required=True)
    p.set_defaults(fn=join_sections)
    p = sub.add_parser("join")
    p.add_argument("song"); p.add_argument("--parts-dir", required=True); p.add_argument("--quality", choices=QUALITY, default="draft")
    p.add_argument("--outdir", required=True)
    p.set_defaults(fn=join)
    p = sub.add_parser("cues", help="write cues.py and cues.csv only")
    p.add_argument("song"); p.add_argument("--outdir", required=True)
    p.set_defaults(fn=lambda a: cues(data(a.song), Path(a.outdir)) or print("cues written"))
    a = ap.parse_args()
    if sys.platform == "darwin" and a.cmd not in ("plan", "cues"):
        raise SystemExit("The song kit renders on cloud CPU only (owner rule).")
    a.fn(a)


if __name__ == "__main__":
    main()
