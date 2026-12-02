#!/usr/bin/env python3
"""Check the joined Song 7 rich film: size, rate, frame count, length, sound against the recording, the joins
between cloud parts, black frames and frozen stretches. Exits non-zero if anything fails.

    python3 tools/s07_rich/check_film.py film.mp4 recording.mp3 --total 258.5 --parts 40
"""
import argparse
import json
import subprocess

import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film")
    ap.add_argument("recording")
    ap.add_argument("--total", type=float, required=True)
    ap.add_argument("--parts", type=int, required=True)
    ap.add_argument("--res", type=int, default=1080)
    ap.add_argument("--fps", type=int, default=60)
    a = ap.parse_args()
    want_frames = round(a.total * a.fps)
    w = a.res * 16 // 9
    j = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                                            "stream=codec_type,width,height,avg_frame_rate,nb_read_frames:format=duration",
                                            "-of", "json", a.film]))
    v = [s for s in j["streams"] if s["codec_type"] == "video"][0]
    au = [s for s in j["streams"] if s["codec_type"] == "audio"]
    d = float(j["format"]["duration"])
    ok = v["width"] == w and v["height"] == a.res and v["avg_frame_rate"] == f"{a.fps}/1" \
        and int(v["nb_read_frames"]) == want_frames and len(au) == 1 and abs(d - a.total) < 0.05
    print("format:", dict(width=v["width"], height=v["height"], fps=v["avg_frame_rate"], frames=v["nb_read_frames"],
                          want_frames=want_frames, audio_streams=len(au), duration=d), "OK" if ok else "FAILED")

    def pcm(path, ss, dur):
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(ss), "-i", path, "-t", str(dur),
                                       "-ac", "1", "-ar", "8000", "-f", "f32le", "-"])
        return np.frombuffer(raw, np.float32)
    offs = []
    for ss in (20.0, 110.0, 200.0):
        x, y = pcm(a.film, ss, 8.0), pcm(a.recording, ss, 8.0)
        n = min(len(x), len(y))
        x, y = x[:n] - x[:n].mean(), y[:n] - y[:n].mean()
        c = np.fft.irfft(np.fft.rfft(x, 2 * n) * np.conj(np.fft.rfft(y, 2 * n)))
        c = np.concatenate([c[-400:], c[:401]])
        offs.append((int(np.argmax(c)) - 400) / 8.0)
    sync_ok = all(abs(o) <= 5.0 for o in offs)
    print("sound offset against the recording (ms) at 20, 110, 200 s:", offs, "OK" if sync_ok else "FAILED")
    sw, sh = 192, 108
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", a.film, "-vf", f"scale={sw}:{sh},format=gray",
                                   "-f", "rawvideo", "-"])
    fr = np.frombuffer(raw, np.uint8).reshape(-1, sh, sw).astype(np.float32)
    diff = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    cuts = [want_frames * p // a.parts for p in range(1, a.parts)]
    joins = [(c, float(diff[c - 1]), float(np.median(diff[max(c - 30, 0):c - 2]))) for c in cuts]
    bad_joins = [jn for jn in joins if jn[1] > 4.0 * jn[2] + 0.5]
    print("joins flagged:", bad_joins, "OK" if not bad_joins else "FAILED")
    still = diff < 0.003
    run = longest = 0
    for s_ in still:
        run = run + 1 if s_ else 0
        longest = max(longest, run)
    frozen_ok = longest < a.fps
    print("longest run of identical frames:", longest, "OK" if frozen_ok else "FAILED")
    means = fr.mean(axis=(1, 2))
    black = int((means < 6.0).sum())
    black_ok = black == 0 or (black <= 30 and np.all(np.nonzero(means < 6.0)[0] < 60))   # only the first fade in
    print("black frames:", black, "darkest mean:", round(float(means.min()), 2), "OK" if black_ok else "FAILED")
    good = ok and sync_ok and not bad_joins and frozen_ok and black_ok
    print("ALL CHECKS", "OK" if good else "FAILED")
    raise SystemExit(0 if good else 1)


if __name__ == "__main__":
    main()
