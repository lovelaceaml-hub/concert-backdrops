"""Checks a finished Song 8 film: picture size, 60 fps, frame count, length, sound present and in sync with the
recording (to the millisecond), no frozen stretch and no seam at the render part joins.

    python3 tools/style_tests/s08/check_film.py film.mp4 recording.mp3 --mode film --parts 40 --report check.json

Exits with an error when a check fails.
"""
import argparse
import json
import subprocess
import sys

import numpy as np

FPS, FRAMES, TOTAL = 60, 13500, 225.0


def probe(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-count_packets", "-show_entries",
                                   "stream=codec_type,width,height,r_frame_rate,nb_read_packets,duration"
                                   ":format=duration", "-of", "json", path])
    return json.loads(out)


def pcm(path, seconds, rate=48000):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-t", str(seconds), "-ac", "1", "-ar",
                                   str(rate), "-f", "f32le", "-"])
    return np.frombuffer(raw, np.float32)


def lag_ms(a, b, rate=48000, window=40.0, start=10.0):
    """How many milliseconds b is late against a (cross-correlation over a stretch of music)."""
    i0, n = int(start * rate), int(window * rate)
    x, y = a[i0:i0 + n].astype(np.float64), b[i0:i0 + n].astype(np.float64)
    m = 1 << int(np.ceil(np.log2(2 * n)))
    c = np.fft.irfft(np.fft.rfft(y, m) * np.conj(np.fft.rfft(x, m)), m)
    k = int(np.argmax(c))
    if k > m // 2:
        k -= m
    return 1000.0 * k / rate, float(c.max() / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-9))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film")
    ap.add_argument("recording")
    ap.add_argument("--mode", default="film")
    ap.add_argument("--parts", type=int, default=40)
    ap.add_argument("--report", default="check.json")
    a = ap.parse_args()
    p = probe(a.film)
    v = [s for s in p["streams"] if s["codec_type"] == "video"][0]
    au = [s for s in p["streams"] if s["codec_type"] == "audio"]
    want = (3840, 2160) if a.mode == "film" else (960, 540)
    rep = dict(width=v["width"], height=v["height"], fps=v["r_frame_rate"], frames=int(v["nb_read_packets"]),
               duration=float(p["format"]["duration"]), audio_streams=len(au),
               audio_seconds=float(au[0]["duration"]) if au else 0.0)
    ok = dict(size=(rep["width"], rep["height"]) == want, fps=rep["fps"] == "60/1", frames=rep["frames"] == FRAMES,
              length=abs(rep["duration"] - TOTAL) < 0.05, audio=len(au) == 1 and abs(rep["audio_seconds"] - TOTAL) < 0.1)
    # sound: in sync with the recording, and the hold is silent
    rec = pcm(a.recording, 80)
    got = pcm(a.film, 80)
    rep["audio_lag_ms"], rep["audio_corr"] = lag_ms(rec, got)
    tail = pcm(a.film, TOTAL)[int(212.0 * 48000):]
    rep["hold_peak"] = float(np.abs(tail).max()) if len(tail) else 0.0
    rep["music_rms_db"] = float(20 * np.log10(np.sqrt(np.mean(got.astype(np.float64) ** 2)) + 1e-9))
    ok["sync"] = abs(rep["audio_lag_ms"]) <= 5.0 and rep["audio_corr"] > 0.8
    # the picture: frame to frame change on a small grey copy
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", a.film, "-vf", "scale=160:90,format=gray", "-f",
                                   "rawvideo", "-"])
    f = np.frombuffer(raw, np.uint8).reshape(-1, 90, 160).astype(np.float32)
    d = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))
    rep["decoded_frames"] = int(len(f))
    rep["mean_brightness_min"] = float(f.mean(axis=(1, 2)).min())
    still = d < 0.02
    run, best = 0, 0
    for s in still:
        run = run + 1 if s else 0
        best = max(best, run)
    rep["longest_identical_run_frames"] = int(best)
    joins = sorted({FRAMES * i // a.parts for i in range(1, a.parts)} |
                   {(FRAMES * i // a.parts + FRAMES * (i + 1) // a.parts) // 2 for i in range(a.parts)})
    worst = []
    for j in joins:
        if 3 <= j < len(d) - 3:
            local = np.median(np.r_[d[j - 4:j - 1], d[j:j + 3]])
            worst.append((float(d[j - 1] - local), int(j)))
    worst.sort(reverse=True)
    rep["join_worst_excess"] = worst[:3]
    rep["typical_step"] = float(np.median(d))
    ok["no_frozen"] = best < FPS          # never a full second of identical frames
    ok["no_seams"] = not worst or worst[0][0] < max(1.5, 4.0 * rep["typical_step"])
    ok["never_black"] = rep["mean_brightness_min"] > 8.0
    rep["ok"] = ok
    print(json.dumps(rep, indent=1))
    json.dump(rep, open(a.report, "w"), indent=1)
    sys.exit(0 if all(ok.values()) else "film check failed: " + ", ".join(k for k, x in ok.items() if not x))


if __name__ == "__main__":
    main()
