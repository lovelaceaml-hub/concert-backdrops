"""Splice royal-procession takes into the previous master and verify the edit."""

from fractions import Fraction
import math
from numbers import Real
import sys
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

sys.path.append(str(Path(__file__).resolve().parents[2]))
from release_publish import destination_key, publish

from deliver import audio, ff, hashes, packets

DURATION = 275
PHONE_RATE = 30


def _seconds(value, label):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{label} must be a number of seconds, not {value!r}")
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{label} must be finite, not {value!r}")
        return Fraction(repr(value))
    return Fraction(value)


def preview_frames(start, length, rate=PHONE_RATE, duration=DURATION):
    """Return (first frame, frame count) for a preview that sits exactly on output frames."""
    start = _seconds(start, "Preview start")
    length = _seconds(length, "Preview length")
    first, count = start * rate, length * rate
    if first.denominator != 1 or count.denominator != 1:
        raise ValueError(
            f"Preview {float(start)}s for {float(length)}s does not fall on {rate} fps frames"
        )
    first, count = int(first), int(count)
    if first < 0 or count <= 0 or first + count > duration * rate:
        raise ValueError(
            f"Preview {float(start)}s for {float(length)}s lies outside the {duration}s film"
        )
    return first, count


def check_preview_cut(packet_list, first, count, rate=PHONE_RATE):
    """A stream-copied cut is only exact when it starts on a keyframe."""
    if first < 0 or count <= 0 or first + count > len(packet_list):
        raise ValueError(f"Preview frames {first}..{first + count} exceed {len(packet_list)}")
    if "K" in packet_list[first]["flags"]:
        return
    keys = [i for i, packet in enumerate(packet_list) if "K" in packet["flags"]]
    before = max((i for i in keys if i < first), default=None)
    after = min((i for i in keys if i > first), default=None)
    nearest = ", ".join(f"{i / rate:.3f}s" for i in (before, after) if i is not None)
    raise ValueError(
        f"Preview start {first / rate:.3f}s (frame {first}) is not a keyframe, so a stream copy "
        f"cannot begin there exactly; nearest keyframes: {nearest or 'none'}"
    )


def verify_preview(source_hashes, first, count, preview_packets, preview_hashes, rate=PHONE_RATE):
    if len(preview_packets) != count:
        raise ValueError(f"Preview has {len(preview_packets)} pictures, expected {count}")
    if "K" not in preview_packets[0]["flags"]:
        raise ValueError("Preview does not open on a keyframe")
    if preview_hashes != source_hashes[first : first + count]:
        raise ValueError("Preview pictures differ from the delivered film")
    step, origin = 60000 // rate, int(preview_packets[0]["pts"])
    if any(int(p["pts"]) - origin != i * step for i, p in enumerate(preview_packets)):
        raise ValueError("Preview picture timestamps are not on the concert clock")


def _name_part(value, label):
    if not isinstance(value, str) or not value.strip() or value in (".", ".."):
        raise ValueError(f"{label} must be a non-empty name, not {value!r}")
    if "/" in value or "\0" in value:
        raise ValueError(f"{label} {value!r} cannot contain path separators")
    return value


def validate_windows(windows, rate, frame_count):
    if rate not in (30, 60):
        raise ValueError("Choose 30 fps for phone or 60 fps for the master")
    divisor = 60 // rate
    end = 0
    for start, stop in windows:
        if type(start) is not int or type(stop) is not int:
            raise ValueError("Edit boundaries must be integer frame numbers")
        if not end <= start < stop <= frame_count * divisor:
            raise ValueError(f"Overlapping or out-of-range edit window {(start, stop)}")
        if start % divisor or stop % divisor:
            raise ValueError(f"Edit window {(start, stop)} falls between output frames")
        end = stop


def check_phone(path, frame_count, scratch):
    executable = scratch / "phonecheck"
    subprocess.run(
        [
            "xcrun",
            "clang",
            "-fobjc-arc",
            "-framework",
            "Foundation",
            "-framework",
            "AVFoundation",
            "-framework",
            "CoreMedia",
            "-framework",
            "CoreVideo",
            Path(__file__).with_name("phonecheck.m"),
            "-o",
            executable,
        ],
        check=True,
    )
    subprocess.run([executable, path, str(frame_count)], check=True)


def stitch(source, windows, takes, scratch, rate):
    original = packets(source)
    validate_windows(windows, rate, len(original))
    original_hashes = hashes(source, original)
    manifest = []
    expected = []

    def append_clip(path, start, end, packet_list, frame_hashes):
        if start == end:
            return
        if "K" not in packet_list[start]["flags"]:
            raise ValueError(f"Frame {start} of {path} is not a keyframe")
        part = scratch / f"part-{len(manifest)}.mp4"
        ff(
            "-ss",
            f"{start / rate:.10f}",
            "-i",
            path,
            "-map",
            "0:v:0",
            "-frames:v",
            end - start,
            "-c:v",
            "copy",
            "-video_track_timescale",
            60000,
            part,
        )
        expected.extend(frame_hashes[start:end])
        manifest.append(f"file '{part.name}'\nduration {(end - start) / rate:.9f}\n")

    cursor = 0
    for number, (first, last) in enumerate(windows):
        start, stop = first * rate // 60, last * rate // 60
        append_clip(source, cursor, start, original, original_hashes)
        clip = takes / f"flight-{number}.mp4"
        if rate == 30:
            phone = scratch / f"take-{number}-phone.mp4"
            ff(
                "-hwaccel",
                "videotoolbox",
                "-hwaccel_output_format",
                "videotoolbox_vld",
                "-i",
                clip,
                "-vf",
                "fps=30,scale_vt=w=960:h=540",
                "-c:v",
                "h264_videotoolbox",
                "-profile:v",
                "baseline",
                "-level:v",
                "3.1",
                "-b:v",
                "4100k",
                "-g",
                60,
                "-bf",
                0,
                "-an",
                phone,
            )
            clip = phone
        replacement = packets(clip)
        if len(replacement) != stop - start:
            raise ValueError(f"{clip} has {len(replacement)} frames, expected {stop - start}")
        append_clip(clip, 0, len(replacement), replacement, hashes(clip, replacement))
        cursor = stop
    append_clip(source, cursor, len(original), original, original_hashes)
    plan = scratch / "sequence.ffconcat"
    plan.write_text("".join(manifest))
    result = scratch / "complete.mp4"
    ff(
        "-f",
        "concat",
        "-safe",
        1,
        "-i",
        plan,
        "-i",
        source,
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c",
        "copy",
        "-video_track_timescale",
        60000,
        "-movflags",
        "+faststart",
        result,
    )
    actual = packets(result)
    if len(actual) != 275 * rate or hashes(result, actual) != expected:
        raise ValueError("Delivered pictures differ from the edit list")
    if audio(result) != audio(source):
        raise ValueError("The original soundtrack changed")
    if any(int(packet["pts"]) != i * (60000 // rate) for i, packet in enumerate(actual)):
        raise ValueError("Output picture timestamps are not on the concert clock")
    return result


def finish_edit(
    rate,
    *,
    edition,
    master,
    phone,
    windows,
    takes,
    preview_start=140,
    preview_length=22,
    preview_title="Kings Reveal",
):
    if rate not in (30, 60):
        raise ValueError("Choose 30 fps for phone or 60 fps for the master")
    _name_part(edition, "Edition")
    source = Path(master if rate == 60 else phone)
    name = (
        f"Almighty God - {edition} 1080p60.mp4"
        if rate == 60
        else f"Song 11 - {edition} - Phone.mp4"
    )
    destination = source.with_name(name)
    if destination_key(destination) == destination_key(source):
        raise ValueError("Edition would overwrite its source film")
    outputs = [destination]
    if rate == 30:
        cut_first, cut_count = preview_frames(preview_start, preview_length, rate)
        _name_part(preview_title, "Preview title")
        preview_destination = source.with_name(f"Song 11 - {edition} - {preview_title}.mp4")
        if destination_key(preview_destination) in {
            destination_key(destination),
            destination_key(source),
        }:
            raise ValueError(f"Preview title {preview_title!r} would overwrite the phone film")
        outputs.append(preview_destination)
    with TemporaryDirectory(prefix=".flight-", dir=destination.parent) as directory:
        scratch = Path(directory)
        result = stitch(source, windows, takes, scratch, rate)
        for first_frame, last_frame in windows:
            first, last = first_frame / 60, last_frame / 60
            ff(
                "-xerror",
                "-ss",
                max(0, first - 0.2),
                "-hwaccel",
                "videotoolbox",
                "-hwaccel_output_format",
                "videotoolbox_vld",
                "-i",
                result,
                "-t",
                min(DURATION, last + 0.2) - max(0, first - 0.2),
                "-map",
                "0:v",
                "-an",
                "-f",
                "null",
                "-",
            )
        staged = [result]
        if rate == 30:
            preview = scratch / "preview.mp4"
            check_phone(result, 275 * rate, scratch)
            delivered = packets(result)
            check_preview_cut(delivered, cut_first, cut_count, rate)
            ff(
                "-ss",
                f"{cut_first / rate:.10f}",
                "-i",
                result,
                "-t",
                f"{cut_count / rate:.10f}",
                "-map",
                "0:v",
                "-map",
                "0:a",
                "-c",
                "copy",
                "-video_track_timescale",
                60000,
                "-movflags",
                "+faststart",
                preview,
            )
            cut = packets(preview)
            verify_preview(
                hashes(result, delivered), cut_first, cut_count, cut, hashes(preview, cut), rate
            )
            staged.append(preview)
        publish(zip(staged, outputs))
        for path in outputs:
            print(path, flush=True)
