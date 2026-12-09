"""Conform the new procession into the HD and phone films on their original musical clock."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from deliver import folder, ff, packets, hashes, audio, metadata, probe
from release_tools import publish, require, staging_path
from fractions import Fraction

work = Path("/private/tmp/s11-tides")
sections = [(96, 100), (116, 128), (130, 156), (156, 162)]
hd = folder / "Almighty God - Starlight Procession 1080p60.mp4"
phone = folder / "Song 11 - Starlight Procession - Phone.mp4"


def phone_insert(scene, a, b, fine_detail=False):
    small = work / f"scene-{a}-phone.mp4"
    if (
        small.exists()
        and small.stat().st_mtime >= scene.stat().st_mtime
        and len(packets(small)) == (b - a) * 30
    ):
        return small
    tmp = small.with_suffix(".wip.mp4")
    ff(
        "-hwaccel",
        "videotoolbox",
        "-hwaccel_output_format",
        "videotoolbox_vld",
        "-i",
        scene,
        "-t",
        b - a,
        "-an",
        "-vf",
        "fps=30,scale_vt=w=960:h=540,hwdownload,format=nv12,setsar=1",
        "-c:v",
        "libx264",
        "-threads",
        4,
        "-pix_fmt",
        "yuv420p",
        "-profile:v",
        "baseline",
        "-level",
        "3.1",
        "-crf",
        19 if fine_detail else 22,
        "-maxrate",
        "4200k" if fine_detail else "1400k",
        "-bufsize",
        "6300k" if fine_detail else "2100k",
        "-preset",
        "veryfast",
        "-g",
        60,
        "-keyint_min",
        60,
        "-sc_threshold",
        0,
        tmp,
    )
    require(len(packets(tmp)) == (b - a) * 30, f"{tmp.name} is not {(b - a) * 30} pictures")
    tmp.replace(small)
    return small


def conform(
    mobile,
    edition="The Nations Gather",
    preview_name="Song 11 - Procession and Kings - Phone Preview.mp4",
    fine_detail=False,
    preview_start=130,
    preview_length=32,
):
    rate = 30 if mobile else 60
    source = phone if mobile else hd
    dest = folder / (
        f"Song 11 - {edition} - Phone.mp4" if mobile else f"Almighty God - {edition} 1080p60.mp4"
    )
    spans = []
    start = 0
    for a, b in sections:
        if a > start:
            spans.append((source, start, a - start))
        scene = work / f"scene-{a}.mp4"
        if mobile:
            scene = phone_insert(scene, a, b, fine_detail)
        spans.append((scene, 0, b - a))
        start = b
    spans.append((source, start, 275 - start))
    expected = []
    original = packets(source)
    source_hashes = hashes(source, original)
    lst = []
    for i, (path, start, duration) in enumerate(spans):
        ps = original if path == source else packets(path)
        digest = source_hashes if path == source else hashes(path, ps)
        require("K" in ps[start * rate]["flags"], f"{path.name} has no keyframe at {start} s")
        part = work / f"part-{rate}-{i}.mp4"
        ff(
            "-ss",
            start,
            "-i",
            path,
            "-map",
            "0:v:0",
            "-frames:v",
            duration * rate,
            "-c:v",
            "copy",
            "-video_track_timescale",
            "60000",
            part,
        )
        expected.extend(digest[start * rate : (start + duration) * rate])
        lst.append(f"file '{part}'\nduration {duration}\n")
    manifest = work / f"conform-{rate}.txt"
    manifest.write_text("".join(lst))
    # Stage beside the destination; nothing replaces a delivery until every check passes.
    tmp = staging_path(dest)
    staged = [tmp]
    try:
        ps = _join(manifest, tmp, source, expected, mobile)
        outputs = [(tmp, dest)]
        if mobile:
            preview = staging_path(folder / preview_name)
            staged.append(preview)
            ff(
                "-ss",
                preview_start,
                "-i",
                tmp,
                "-t",
                preview_length,
                "-map",
                "0:v",
                "-map",
                "0:a",
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                preview,
            )
            require(packets(preview), "The phone preview has no pictures")
            outputs.append((preview, folder / preview_name))
        publish(outputs)
    finally:
        for path in staged:
            path.unlink(missing_ok=True)
    print(dest.name, len(ps), "verified frames and original audio.", flush=True)


def _join(manifest, tmp, source, expected, mobile):
    ff(
        "-f",
        "concat",
        "-safe",
        0,
        "-i",
        manifest,
        "-i",
        source,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c",
        "copy",
        "-movflags",
        "+faststart",
        "-video_track_timescale",
        60000,
        tmp,
    )
    if mobile:
        video = probe(tmp, "-show_streams")["streams"][0]
        require(
            (video["width"], video["height"]) == (960, 540)
            and video["profile"] == "Constrained Baseline",
            "The phone film is not 960x540 Constrained Baseline",
        )
        ps = packets(tmp)
        dt = Fraction(video["time_base"])
        on_clock = all(int(p["pts"]) * dt == Fraction(i, 30) for i, p in enumerate(ps))
        require(
            on_clock and len(ps) == 8250,
            "The phone film is not 8,250 pictures on the 30 fps concert clock",
        )
        require(audio(tmp) == audio(source), "The original soundtrack changed")
    else:
        ps = metadata(tmp, 60)
    require(hashes(tmp, ps) == expected, "Delivered pictures differ from the edit list")
    ff(
        "-xerror",
        "-hwaccel",
        "videotoolbox",
        "-hwaccel_output_format",
        "videotoolbox_vld",
        "-i",
        tmp,
        "-map",
        "0:v",
        "-an",
        "-f",
        "null",
        "-",
    )
    return ps


if __name__ == "__main__":
    conform("--phone" in sys.argv)
