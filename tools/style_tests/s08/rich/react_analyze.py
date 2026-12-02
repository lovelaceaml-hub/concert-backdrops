"""Song 08 rich film: turn the recording into numeric music-reaction data (runs in the cloud, GitHub Actions).

Inputs: the concert recording (catalog s08, orchestra), the Drive music sync (sync.json: beats, downbeats,
sections, Demucs stem hits and energies) and, optionally, the older sung guide recording. Output: react.json,
numbers only (no lyric text):

  env      envelopes 0..1 at 30 per second: loud (whole mix), build (slow swell), perc (drum and percussion
           attack), low (timpani, basses), mid (cellos, violas, horns), high (violins, brass, upper piano),
           air (cymbals, bells, shimmer), and the four Demucs stems (stem_drums, stem_bass, stem_other,
           stem_vocals: in this orchestra-only recording the "vocals" stem carries the singing melody line)
  hits     per element: onset times (s) and strengths 0..1, from the band onsets and the Demucs stem hits
  peaks    the loudest moments (climaxes)
  lines    the sixteen sung lines of the song, placed on this recording by aligning the sung guide to it
           (chroma dynamic time warping); the line starts in the guide come from the song design
           (project-docs/designs/08 ..., section 2: one line about every 9 s from 0:09)

    python tools/style_tests/s08/rich/react_analyze.py ensemble.mp3 sync.json [guide.mp3] --out react.json
"""
import argparse
import json
import sys

import numpy as np
import librosa
from scipy import ndimage, signal

SR = 22050
HOP = 256                       # about 11.6 ms
RATE = 30.0                     # envelope samples per second
GUIDE_LINES = [9.0, 17.5, 26.5, 35.5, 44.5, 53.5, 62.5, 71.5, 80.0, 89.0, 98.5, 107.5, 116.5, 125.5, 134.0,
               143.5, 153.0]    # design section 2: line starts measured from loudness dips; last = music stops
BANDS = {"low": (30, 170), "mid": (170, 900), "high": (900, 4200), "air": (4200, 11000)}


def norm(x, lo=5, hi=99.5):
    a, b = np.percentile(x, lo), np.percentile(x, hi)
    return np.clip((x - a) / max(b - a, 1e-9), 0, 1)


def resample(t_src, v, dur):
    t = np.arange(int(dur * RATE) + 1) / RATE
    return np.interp(t, t_src, v, left=0, right=0)


def onsets(env_t, env, min_gap=0.12, k=1.2):
    """Peaks of a positive novelty curve above an adaptive threshold."""
    med = ndimage.median_filter(env, size=int(1.5 / (env_t[1] - env_t[0])))
    thr = med + k * np.std(env) * 0.5
    dist = max(int(min_gap / (env_t[1] - env_t[0])), 1)
    pk, _ = signal.find_peaks(env, height=thr, distance=dist)
    if not len(pk):
        return []
    s = env[pk] / (env[pk].max() + 1e-9)
    return [[round(float(env_t[i]), 3), round(float(v), 3)] for i, v in zip(pk, s) if v > 0.12]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("song")
    ap.add_argument("sync")
    ap.add_argument("guide", nargs="?")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    y, _ = librosa.load(a.song, sr=SR, mono=True)
    dur = len(y) / SR
    sync = json.load(open(a.sync))
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=HOP))
    freqs = librosa.fft_frequencies(sr=SR, n_fft=2048)
    H, P = librosa.decompose.hpss(S, margin=2.0)
    ft = librosa.frames_to_time(np.arange(S.shape[1]), sr=SR, hop_length=HOP)
    env, hits = {}, {}
    rms = librosa.feature.rms(S=S, frame_length=2048)[0]
    ldb = librosa.amplitude_to_db(rms + 1e-6)
    loud = norm(ndimage.gaussian_filter1d(ldb, 3))
    env["loud"] = resample(ft, loud, dur)
    env["build"] = resample(ft, norm(ndimage.gaussian_filter1d(ldb, int(2.5 * SR / HOP))), dur)
    # percussion: onset strength of the percussive part
    pmel = librosa.feature.melspectrogram(S=P ** 2, sr=SR)
    pon = librosa.onset.onset_strength(S=librosa.power_to_db(pmel), sr=SR, hop_length=HOP)
    env["perc"] = resample(ft, norm(ndimage.gaussian_filter1d(pon, 1.5)), dur)
    hits["perc"] = onsets(ft, ndimage.gaussian_filter1d(pon, 1.0), 0.14, 1.6)
    for name, (f0, f1) in BANDS.items():
        sel = (freqs >= f0) & (freqs < f1)
        e = librosa.amplitude_to_db(S[sel].sum(0) + 1e-6)
        env[name] = resample(ft, norm(ndimage.gaussian_filter1d(e, 2.0)), dur)
        src = P if name in ("low", "air") else S                       # timpani and cymbals are percussive
        lb = librosa.power_to_db(src[sel] ** 2 + 1e-10)
        flux = np.maximum(np.diff(lb, axis=1, prepend=lb[:, :1]), 0).mean(0)
        hits[name] = onsets(ft, ndimage.gaussian_filter1d(flux, 1.2), 0.18 if name == "low" else 0.14, 1.8)
    # the Demucs stems from the Drive music sync
    se = sync.get("stem_energy", {})
    hop = float(se.get("frame_hop_seconds", 0.05) or 0.05)
    for st, cur in (se.get("stems") or {}).items():
        c = np.asarray(cur.get("curve") if isinstance(cur, dict) else cur, np.float64)
        if c.size:
            env["stem_" + st] = resample(np.arange(c.size) * hop, norm(c, 2, 99.8), dur)
    for st, hl in (sync.get("stem_hits") or {}).items():
        hs = [[round(float(h["time"]), 3), round(float(h.get("strength", 1.0)), 3)] for h in hl
              if isinstance(h, dict)]
        hits["stem_" + st] = hs
    # climaxes: the loudest smoothed moments, at least 6 s apart
    lt = np.arange(len(env["loud"])) / RATE
    sm = ndimage.gaussian_filter1d(env["loud"], 0.6 * RATE)
    pk, pr = signal.find_peaks(sm, distance=int(6 * RATE), prominence=0.08)
    order = np.argsort(-sm[pk])[:12]
    peaks = sorted([[round(float(lt[pk[i]]), 3), round(float(sm[pk[i]]), 3)] for i in order])
    # the sung lines on this recording: chroma DTW of the guide against the recording
    lines, path_info = None, None
    if a.guide:
        g, _ = librosa.load(a.guide, sr=SR, mono=True)
        hop2 = 2048
        ca = librosa.feature.chroma_cqt(y=y, sr=SR, hop_length=hop2)
        cg = librosa.feature.chroma_cqt(y=g, sr=SR, hop_length=hop2)
        D, wp = librosa.sequence.dtw(X=cg, Y=ca, metric="cosine", subseq=False)
        wp = wp[::-1].astype(np.float64) * hop2 / SR          # (guide s, song s), increasing
        gi = wp[:, 0]
        si = wp[:, 1]
        lines = [round(float(np.median(si[np.abs(gi - x) < 0.25])) if np.any(np.abs(gi - x) < 0.25)
                       else float(np.interp(x, gi, si)), 3) for x in GUIDE_LINES]
        sl = np.diff(si[::20]) / np.maximum(np.diff(gi[::20]), 1e-6)
        path_info = {"guide_seconds": round(len(g) / SR, 3), "slope_median": round(float(np.median(sl)), 3),
                     "cost": round(float(D[-1, -1] / len(wp)), 4)}
    for k in env:
        env[k] = [int(round(255 * float(v))) for v in np.clip(env[k], 0, 1)]
    out = {"source": "tools/style_tests/s08/rich/react_analyze.py on catalog s08 (sha256 7ae86d29fcda41c4) and "
                     "its Drive music sync; numbers only",
           "duration": round(dur, 3), "rate": RATE, "env_scale": 255, "env": env, "hits": hits, "peaks": peaks,
           "guide_lines": GUIDE_LINES, "lines": lines, "align": path_info,
           "beats": sync.get("beats"), "downbeats": sync.get("downbeats"), "sections": sync.get("sections"),
           "tempo_bpm": sync.get("tempo_bpm")}
    json.dump(out, open(a.out, "w"), separators=(",", ":"))
    print("hits:", {k: len(v) for k, v in hits.items()}, "peaks:", peaks, "lines:", lines, path_info, file=sys.stderr)


if __name__ == "__main__":
    main()
