"""Replace the processional chapter in the verified concert film and verify every preserved picture."""

from deliver import folder, base, master, playback, packets, hashes, metadata, ff
from release_tools import publish, require, staging_path
from pathlib import Path
import sys

w = Path("/private/tmp/almighty-regal/grand")


def conform(rate):
    original = master if rate == 60 else playback
    insert = w / ("procession.mp4" if rate == 60 else "procession-30.mp4")
    if rate == 30:
        ff(
            "-hwaccel",
            "videotoolbox",
            "-hwaccel_output_format",
            "videotoolbox_vld",
            "-i",
            w / "procession.mp4",
            "-vf",
            "fps=30,scale_vt=w=1280:h=720",
            "-c:v",
            "h264_videotoolbox",
            "-profile:v",
            "main",
            "-bf",
            "0",
            "-b:v",
            "3000k",
            "-g",
            "60",
            "-video_track_timescale",
            "60000",
            insert,
        )
    name = "Almighty God - The Royal Procession" + (" 1080p60" if rate == 60 else "") + ".mp4"
    splice(original, insert, 96, 156, folder / name, rate, w)


def splice(original, insert, start_time, end_time, destination, rate, w):
    prior = packets(original)
    new = packets(insert)
    spans = [
        (original, 0, start_time),
        (insert, 0, end_time - start_time),
        (original, end_time, 275 - end_time),
    ]
    inputs = []
    for i, (p, start, duration) in enumerate(spans):
        piece = w / f"part-{rate}-{i}.mp4"
        require(
            "K" in (prior if p == original else new)[start * rate]["flags"],
            f"{p.name} has no keyframe at {start} s",
        )
        ff(
            "-ss",
            start,
            "-i",
            p,
            "-map",
            "0:v:0",
            "-frames:v",
            duration * rate,
            "-c",
            "copy",
            "-video_track_timescale",
            "60000",
            piece,
        )
        require(
            len(packets(piece)) == duration * rate,
            f"{piece.name} does not have {duration * rate} pictures",
        )
        inputs.append(f"file '{piece}'\nduration {duration}\n")
    manifest = w / f"royal-{rate}.txt"
    manifest.write_text("".join(inputs))
    # Stage beside the destination so a failed run never replaces the previous delivery.
    out = staging_path(destination)
    try:
        verified = _join(manifest, out, original, insert, prior, new, start_time, end_time, rate)
        publish([(out, destination)])
    finally:
        out.unlink(missing_ok=True)
    print(
        destination.name,
        "verified",
        verified,
        "pictures and soundtrack;",
        (275 - end_time + start_time) * rate,
        "original pictures outside the edit.",
        flush=True,
    )


def _join(manifest, out, original, insert, prior, new, start_time, end_time, rate):
    ff(
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        manifest,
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
        out,
    )
    result = metadata(out, rate)
    previous = hashes(original, prior)
    added = hashes(insert, new)
    require(
        hashes(out, result) == previous[: start_time * rate] + added + previous[end_time * rate :],
        "Delivered pictures differ from the original film and the insert",
    )
    # Decode all new footage and both adjacent joins. The remaining picture packets have been verified above.
    ff(
        "-xerror",
        "-ss",
        start_time - 2,
        "-hwaccel",
        "videotoolbox",
        "-hwaccel_output_format",
        "videotoolbox_vld",
        "-i",
        out,
        "-t",
        end_time - start_time + 4,
        "-map",
        "0:v",
        "-an",
        "-f",
        "null",
        "-",
    )
    return len(result)


if __name__ == "__main__":
    conform(int(sys.argv[1]))
