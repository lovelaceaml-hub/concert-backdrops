#!/usr/bin/env python3
"""Checks a finished Song 5 paper film before it is saved (exits non-zero on a failure).

- picture: frame count, width x height, frame rate, length (within one frame)
- sound: one audio stream as long as the picture, and its offset against the recording, measured by
  cross-correlating the first 30 seconds (must be within 5 ms)
- joins: around every part join, the change between neighbouring frames must look like its surroundings (no
  repeated frame, no jump), and ffmpeg's freezedetect must find no still stretch of 2 s or more in the music

    python3 tools/style_test/check_film.py film.mp4 --recording rec.m4a --start 0 --total 168.15 --frames 10089 \
        --res 4k --fps 60 --parts out/parts --out check.json
"""
import argparse
import glob
import json
import re
import subprocess
import sys

import numpy as np

RES = {"540p": (960, 540), "1080p": (1920, 1080), "4k": (3840, 2160)}


def probe(f):
    p = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                                            "stream=codec_type,codec_name,width,height,r_frame_rate,nb_read_frames,"
                                            "duration,sample_rate,channels:format=duration", "-of", "json", f]))
    return p


def pcm(f, start, dur, sr=8000):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", f, "-vn", "-ac", "1",
                                   "-ar", str(sr), "-f", "f32le", "-"])
    return np.frombuffer(raw, np.float32)


def offset_ms(film, rec, start, sr=8000):
    a = pcm(film, 0, 30, sr)
    b = pcm(rec, start, 30, sr)
    n = min(len(a), len(b))
    a, b = a[:n] - a[:n].mean(), b[:n] - b[:n].mean()
    m = 1 << int(np.ceil(np.log2(2 * n)))
    c = np.fft.irfft(np.fft.rfft(a, m) * np.conj(np.fft.rfft(b, m)), m)
    lag = int(np.argmax(np.concatenate([c[-sr // 10:], c[:sr // 10 + 1]]))) - sr // 10
    # refine to a fraction of a sample with a parabola through the peak
    k = lag % m
    y0, y1, y2 = c[(k - 1) % m], c[k], c[(k + 1) % m]
    frac = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2) if (y0 - 2 * y1 + y2) != 0 else 0.0
    corr = float(c[k] / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))
    return float(1000.0 * (lag + frac) / sr), corr


def frames_at(film, idx, fps, w=480, h=270):
    """Small grey frames at the given indices (by exact frame number)."""
    sel = "+".join(f"eq(n\\,{i})" for i in idx)
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", film, "-vf", f"select='{sel}',scale={w}:{h},format=gray",
                                   "-vsync", "0", "-f", "rawvideo", "-"])
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film")
    ap.add_argument("--recording", required=True)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--total", type=float, required=True)
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--res", required=True)
    ap.add_argument("--fps", type=int, required=True)
    ap.add_argument("--parts", default="")
    ap.add_argument("--music", type=float, default=0.0, help="seconds of music (freeze check stops there)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    p = probe(a.film)
    v = [s for s in p["streams"] if s["codec_type"] == "video"][0]
    au = [s for s in p["streams"] if s["codec_type"] == "audio"]
    rep = dict(file=a.film.split("/")[-1], frames=int(v["nb_read_frames"]), frames_expected=a.frames,
               size=[v["width"], v["height"]], fps=v["r_frame_rate"], duration=float(p["format"]["duration"]),
               total=a.total, audio_streams=len(au),
               audio_duration=float(au[0].get("duration", 0)) if au else None)
    fails = []
    if rep["frames"] != a.frames:
        fails.append("frame count")
    if tuple(rep["size"]) != RES[a.res]:
        fails.append("size")
    if rep["fps"] != f"{a.fps}/1":
        fails.append("fps")
    if abs(rep["duration"] - a.frames / a.fps) > 1.5 / a.fps:
        fails.append("length")
    if len(au) != 1 or abs(rep["audio_duration"] - a.frames / a.fps) > 0.05:
        fails.append("audio stream or length")
    off, corr = offset_ms(a.film, a.recording, a.start)
    rep["audio_offset_ms"], rep["audio_correlation"] = round(off, 2), round(corr, 3)
    if abs(off) > 5.0 or corr < 0.5:
        fails.append("audio offset")
    # part joins
    joins = []
    if a.parts:
        counts = []
        for f in sorted(glob.glob(a.parts.rstrip("/") + "/part*.mp4")):
            q = probe(f)
            counts.append(int([s for s in q["streams"] if s["codec_type"] == "video"][0]["nb_read_frames"]))
        edges = list(np.cumsum(counts)[:-1])
        for e in edges:
            idx = [e - 3, e - 2, e - 1, e, e + 1, e + 2]
            fr = frames_at(a.film, idx, a.fps)
            d = [float(np.abs(fr[i + 1] - fr[i]).mean()) for i in range(len(fr) - 1)]
            at = d[2]                 # the step from the last frame of one part to the first of the next
            around = [d[0], d[1], d[3], d[4]]
            med = float(np.median(around))
            ok = not (at < 1e-3 and med > 0.05) and at <= max(3.0 * med, med + 1.5)
            joins.append(dict(frame=int(e), step=round(at, 3), neighbours=[round(x, 3) for x in around], ok=bool(ok)))
            if not ok:
                fails.append(f"join at frame {e}")
    rep["joins"] = joins
    # still stretches (frozen picture) during the music
    music = a.music or a.total
    fd = subprocess.run(["ffmpeg", "-v", "info", "-t", str(music), "-i", a.film, "-vf", "scale=480:270,freezedetect=n=0.0002:d=2",
                         "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
    freezes = re.findall(r"freeze_start: ([0-9.]+)", fd)
    rep["freezes_in_music"] = [float(x) for x in freezes]
    if freezes:
        fails.append("frozen picture")
    rep["fails"], rep["ok"] = fails, not fails
    print(json.dumps(rep, indent=1))
    json.dump(rep, open(a.out, "w"), indent=1)
    sys.exit(0 if not fails else 1)


if __name__ == "__main__":
    main()
