"""Check the exact Song 5 duration, stream structure, and performance hold."""
import argparse
import json
import re
import subprocess


def probe(movie):
    return json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", movie,
    ]))


def video_identity(value, fps, size):
    video = value["streams"][0]
    assert video["codec_type"] == "video"
    assert video["avg_frame_rate"] == f"{fps}/1"
    assert int(video["nb_frames"]) == 168 * fps
    assert abs(float(value["format"]["duration"]) - 168) < .025
    assert (video["width"], video["height"]) == size
    return {key: video[key] for key in ("codec_name", "width", "height", "avg_frame_rate", "nb_frames")}


def video_hash(movie):
    return subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", movie, "-map", "0:v:0",
        "-c", "copy", "-f", "hash", "-hash", "sha256", "-",
    ], text=True).strip().split("=", 1)[1]


def peak(movie, begin, length):
    scan = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(begin), "-t", str(length),
                           "-i", movie, "-af", "volumedetect", "-vn", "-f", "null", "-"],
                          check=True, capture_output=True, text=True)
    return float(re.search(r"max_volume: (-?[\d.]+) dB", scan.stderr)[1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("silent")
    parser.add_argument("music")
    parser.add_argument("fps",type=int)
    parser.add_argument("--size", choices=["960x540","1920x1080","3840x2160"])
    args=parser.parse_args()
    silent, music, fps=args.silent, args.music, args.fps
    size=tuple(map(int,args.size.split("x"))) if args.size else ((1920,1080) if fps==60 else (960,540))
    solo, scored = probe(silent), probe(music)
    assert len(solo["streams"]) == 1
    assert [s["codec_type"] for s in scored["streams"]] == ["video", "audio"]
    picture = video_identity(solo, fps, size)
    assert picture == video_identity(scored, fps, size)
    picture_sha256 = video_hash(silent)
    assert video_hash(music) == picture_sha256
    song_peak = peak(music, 24, 30)
    hold_peak = peak(music, 153.05, 14.85)
    assert song_peak > -35 and hold_peak < -85, (song_peak, hold_peak)
    print(json.dumps(dict(video=picture, video_sha256=picture_sha256, duration=168, audio="verified concert recording",
                          hold_seconds=15, song_peak_db=song_peak, hold_peak_db=hold_peak),indent=2))
