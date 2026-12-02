#!/usr/bin/env python3
"""Checks the finished Song 4 film before it is saved (fails with an error on any problem).

    s04_full_check.py film.mp4 recording.mp3 parts_list.txt --frames N --fps 60 --res 4k --out check.json

- picture: frame count, size, frame rate, length
- sound: one stream; its offset from the recording measured by cross-correlation (must be within 5 ms)
- motion: one decode of the whole film at 480x270 gives the change between every pair of frames: no frozen
  stretch (a second or more without change) and no jump at the joins between parts (the change across a join
  is compared with the ordinary changes round it)
"""
import argparse
import json
import subprocess
import sys

import numpy as np

RES = {"1080p": (1920, 1080), "4k": (3840, 2160)}


def probe(path, extra):
    out = subprocess.check_output(["ffprobe", "-v", "error", *extra, "-of", "json", path])
    return json.loads(out)


def pcm(path, seconds, sr=8000, start=0.0):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(seconds), "-i", path,
                                   "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"])
    return np.frombuffer(raw, np.float32)


def offset_ms(film, rec, start=20.0, seconds=40.0, sr=8000):
    """Lag of the film's sound against the recording (positive: the film is late), by FFT cross-correlation."""
    a, b = pcm(film, seconds, sr, start), pcm(rec, seconds, sr, start)
    n = min(len(a), len(b))
    a, b = a[:n] - a[:n].mean(), b[:n] - b[:n].mean()
    m = 1 << int(np.ceil(np.log2(2 * n)))
    c = np.fft.irfft(np.fft.rfft(a, m) * np.conj(np.fft.rfft(b, m)), m)
    c = np.concatenate([c[-n + 1:], c[:n]])
    k = int(np.argmax(c)) - (n - 1)
    # parabolic refinement
    i = int(np.argmax(c))
    if 0 < i < len(c) - 1:
        y0, y1, y2 = c[i - 1], c[i], c[i + 1]
        k += 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 + 1e-12)
    peak = float(c.max() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-12))
    return 1000.0 * k / sr, peak


def changes(film, w=480, h=270):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", film, "-vf", f"scale={w}:{h}:flags=area,format=gray",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    size = w * h
    prev, out = None, []
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        f = np.frombuffer(buf, np.uint8).astype(np.int16)
        if prev is not None:
            out.append(float(np.abs(f - prev).mean()))
        prev = f
    p.wait()
    return np.array(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film"); ap.add_argument("recording"); ap.add_argument("parts_list")
    ap.add_argument("--frames", type=int, required=True); ap.add_argument("--fps", type=int, required=True)
    ap.add_argument("--res", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    bad = []
    v = probe(a.film, ["-count_packets", "-show_entries",
                       "stream=codec_type,codec_name,width,height,r_frame_rate,nb_read_packets,start_time,sample_rate,channels:format=duration"])
    vs = [s for s in v["streams"] if s["codec_type"] == "video"]
    au = [s for s in v["streams"] if s["codec_type"] == "audio"]
    want_w, want_h = RES[a.res]
    rep = dict(file=a.film.split("/")[-1], frames=int(vs[0]["nb_read_packets"]), expected_frames=a.frames,
               width=vs[0]["width"], height=vs[0]["height"], frame_rate=vs[0]["r_frame_rate"],
               duration=float(v["format"]["duration"]), expected_duration=a.frames / a.fps,
               audio_streams=len(au), audio=au[0] if au else None, video_codec=vs[0]["codec_name"])
    if rep["frames"] != a.frames: bad.append("frame count")
    if (rep["width"], rep["height"]) != (want_w, want_h): bad.append("size")
    if rep["frame_rate"] != f"{a.fps}/1": bad.append("frame rate")
    if abs(rep["duration"] - a.frames / a.fps) > 0.05: bad.append("length")
    if len(au) != 1: bad.append("audio streams")
    off, peak = offset_ms(a.film, a.recording)
    rep["sound_offset_ms"], rep["sound_match"] = round(off, 2), round(peak, 4)
    if abs(off) > 5.0 or peak < 0.9: bad.append("sound offset")
    # joins between parts: cumulative frame counts of the parts
    joins, n = [], 0
    for line in open(a.parts_list):
        part = line.strip()[len("file '"):-1]
        n += int(probe(part, ["-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets"])["streams"][0]["nb_read_packets"])
        joins.append(n)
    joins = joins[:-1]
    d = changes(a.film)
    rep["motion_mean"] = round(float(d.mean()), 4)
    still = d < 0.02
    run, longest, at = 0, 0, 0
    for i, s in enumerate(still):
        run = run + 1 if s else 0
        if run > longest:
            longest, at = run, i - run + 1
    rep["longest_still_frames"], rep["longest_still_at_s"] = int(longest), round(at / a.fps, 2)
    if longest >= a.fps: bad.append("frozen frames")
    # every frame's change against the ordinary changes round it; encoder keyframes give small regular bumps,
    # so a join only counts as a seam when it stands out beyond the bumps found everywhere else
    ratios = np.zeros(len(d))
    for k in range(len(d)):
        loc = np.median(np.concatenate([d[max(k - 30, 0):k], d[k + 1:k + 31]]))
        ratios[k] = d[k] / max(loc, 0.05)
    others = np.delete(ratios, [j - 1 for j in joins if 0 <= j - 1 < len(d)])
    usual = float(np.percentile(others, 99.5)) if len(others) else 1.0
    rep["usual_bump_ratio_p995"] = round(usual, 2)
    seams = []
    for j in joins:
        k = j - 1                         # d[k] is the change from frame j-1 to frame j
        local = np.median(np.concatenate([d[max(k - 30, 0):k], d[k + 1:k + 31]]))
        ratio = float(d[k] / max(local, 0.05))
        seams.append(dict(frame=j, seconds=round(j / a.fps, 3), change=round(float(d[k]), 4),
                          ordinary=round(float(local), 4), ratio=round(ratio, 2)))
        if ratio > max(3.0, 1.5 * usual) and d[k] > 0.5: bad.append(f"seam at frame {j}")
    rep["joins"] = seams
    rep["worst_join_ratio"] = max((s["ratio"] for s in seams), default=0.0)
    rep["problems"] = bad
    rep["ok"] = not bad
    json.dump(rep, open(a.out, "w"), indent=1, default=float)
    print(json.dumps({k: rep[k] for k in rep if k not in ("joins", "audio")}, indent=1, default=float))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
