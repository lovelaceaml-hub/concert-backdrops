#!/usr/bin/env python3
"""Song 7 rich film: measure everything the picture reacts to, from the recording (cloud CPU only).

Anthony, 2026-12-02: the backdrops "need to really match the song beats and sound with their movements and
effects". The shared Music sync job (tools/music_sync) gives beats, downbeats, sections and four Demucs stems
(vocals, drums, bass, other) at 10 per second. This song is an orchestral ballad: nearly everything sits in
"other". So this script goes further, for Song 7 only:

  * Demucs htdemucs_6s: vocals, drums, bass, piano, guitar, other (strings, brass, winds, harp)
  * "other" split into three bands by spectral flux: low (cellos, basses, timpani roll), mid (horns, brass,
    violas), high (violins, harp, bells), each with its own hits and envelope
  * drums split by band: low (timpani, bass drum) and high (cymbal, shimmer)
  * vocals: envelope, onsets and phrase starts (a rise after a gap)
  * the full mix: short-term loudness in dB, brightness (spectral centroid), the build curve (loudness rising
    over the last few seconds), and the strongest whole-band hits ("impacts")

All output is numbers only (times in recording seconds, envelopes 0..1 at 30 per second). No lyric text, no
audio. The result (react.json) is safe to keep in Git.

    python tools/s07_rich/react_analyze.py work/src/s07.mp3 --out tools/s07_rich/react.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys

import numpy as np

SR = 22050
HOP = 256                 # 11.6 ms analysis hop
OUT_RATE = 30             # envelopes are stored at 30 per second (the renderer interpolates to 60)


def decode(path, sr):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"])
    return np.frombuffer(raw, np.float32).copy()


def stems_6s(path, workdir):
    """Demucs htdemucs_6s on CPU; returns {name: mono float32 at SR}."""
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model
    import librosa

    model = get_model("htdemucs_6s")
    model.eval()
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(model.samplerate),
                                   "-f", "f32le", "-"])
    wav = torch.from_numpy(np.frombuffer(raw, np.float32).copy().reshape(-1, 2).T)
    ref = wav.mean(0)
    mu, sd = ref.mean(), ref.std() + 1e-8
    with torch.no_grad():
        out = apply_model(model, ((wav - mu) / sd)[None], device="cpu", shifts=0, split=True, overlap=0.25,
                          progress=False)[0]
    out = out * sd + mu
    res = {}
    for name, t in zip(model.sources, out):
        mono = t.mean(0).numpy().astype(np.float32)
        res[name] = librosa.resample(mono, orig_sr=model.samplerate, target_sr=SR).astype(np.float32)
    return res


def stft_mag(y):
    import librosa
    return np.abs(librosa.stft(y, n_fft=2048, hop_length=HOP, center=True)).astype(np.float32)


def band_flux(S, freqs, lo, hi):
    m = (freqs >= lo) & (freqs < hi)
    B = np.log1p(100.0 * S[m])
    flux = np.maximum(np.diff(B, axis=1, prepend=B[:, :1]), 0).sum(0)
    rms = np.sqrt((S[m] ** 2).mean(0))
    return flux, rms


def pick(flux, min_gap_s=0.09, k=1.6, win_s=1.0):
    """Adaptive peak picking: peaks above a moving median + k * moving MAD. Returns (frame idx, strength 0..1)."""
    from scipy.ndimage import median_filter, maximum_filter
    fps = SR / HOP
    w = max(3, int(win_s * fps) | 1)
    med = median_filter(flux, w, mode="nearest")
    mad = median_filter(np.abs(flux - med), w, mode="nearest") + 1e-6
    thr = med + k * mad + 0.02 * flux.max()
    g = max(1, int(min_gap_s * fps))
    peak = (flux == maximum_filter(flux, 2 * g + 1, mode="nearest")) & (flux > thr)
    idx = np.nonzero(peak)[0]
    if idx.size == 0:
        return idx, np.zeros(0)
    s = (flux[idx] - thr[idx]) / (np.percentile(flux[idx] - thr[idx], 95) + 1e-6)
    return idx, np.clip(s, 0.05, 1.0)


def env_out(x, n_out, lo_pct=5, hi_pct=99.5, smooth_s=0.06, gamma=1.0):
    """Resample a per-hop curve to OUT_RATE, normalise robustly to 0..1, store as 0..1000 ints."""
    from scipy.ndimage import gaussian_filter1d
    fps = SR / HOP
    x = gaussian_filter1d(x.astype(np.float64), max(smooth_s * fps, 0.5))
    t_in = np.arange(x.size) / fps
    t_out = np.arange(n_out) / OUT_RATE
    v = np.interp(t_out, t_in, x)
    lo, hi = np.percentile(v, lo_pct), np.percentile(v, hi_pct)
    v = np.clip((v - lo) / max(hi - lo, 1e-9), 0, 1) ** gamma
    return [int(round(1000 * a)) for a in v]


def hits_out(idx, s, min_strength=0.12):
    fps = SR / HOP
    return [[round(float(i / fps), 3), round(float(a), 3)] for i, a in zip(idx, s) if a >= min_strength]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-demucs", action="store_true", help="band analysis of the full mix only (for testing)")
    a = ap.parse_args()
    import librosa

    sha = hashlib.sha256(open(a.audio, "rb").read()).hexdigest()
    y = decode(a.audio, SR)
    dur = y.size / SR
    n_out = int(dur * OUT_RATE) + 1
    stems = {} if a.no_demucs else stems_6s(a.audio, "work")
    print("stems:", sorted(stems), flush=True)
    freqs = librosa.fft_frequencies(sr=SR, n_fft=2048)

    out = dict(schema="s07-react-1", source_sha256=sha, duration_seconds=round(dur, 3), envelope_rate=OUT_RATE,
               note="Numbers only: times in recording seconds; envelopes 0..1000 at envelope_rate per second. "
                    "Automated (Demucs htdemucs_6s + band spectral flux), not verified by ear.",
               envelopes={}, hits={})
    E, Hh = out["envelopes"], out["hits"]

    # the full mix: loudness (dB, robust 0..1), brightness, whole-band impacts
    S = stft_mag(y)
    pw = (S ** 2).mean(0)
    db = 10 * np.log10(pw + 1e-10)
    E["loudness"] = env_out(db, n_out, lo_pct=8, hi_pct=99.7, smooth_s=0.25)
    E["loudness_fast"] = env_out(db, n_out, lo_pct=8, hi_pct=99.7, smooth_s=0.05)
    cen = (S * freqs[:, None]).sum(0) / (S.sum(0) + 1e-9)
    E["brightness"] = env_out(np.where(db > np.percentile(db, 20), cen, np.median(cen)), n_out, smooth_s=0.4)
    flux_all, _ = band_flux(S, freqs, 30, 8000)
    i, s = pick(flux_all, min_gap_s=0.25, k=3.0, win_s=2.0)
    Hh["impact"] = hits_out(i, s, 0.35)
    # build: loudness now against loudness 4 s ago (positive only), smoothed
    L = np.array(E["loudness"], np.float64) / 1000.0
    lag = 4 * OUT_RATE
    rise = np.clip(L - np.concatenate([np.full(lag, L[0]), L[:-lag]]), 0, None)
    from scipy.ndimage import gaussian_filter1d
    rise = gaussian_filter1d(rise, OUT_RATE * 0.8)
    E["build"] = [int(round(1000 * v)) for v in np.clip(rise / (np.percentile(rise, 99) + 1e-9), 0, 1)]

    def do(name, sig, bands=None, onset=True, min_gap=0.09, k=1.6):
        Sx = stft_mag(sig)
        if bands is None:
            bands = {name: (30, 10000)}
        for bname, (lo, hi) in bands.items():
            fl, rms = band_flux(Sx, freqs, lo, hi)
            E[bname] = env_out(20 * np.log10(rms + 1e-7), n_out, lo_pct=20, hi_pct=99.5, smooth_s=0.05)
            if onset:
                i, s = pick(fl, min_gap_s=min_gap, k=k)
                # ignore hits where the band is near silent
                lvl = np.array(E[bname]) / 1000.0
                keep = [j for j in range(len(i)) if lvl[min(int(i[j] * HOP / SR * OUT_RATE), n_out - 1)] > 0.25]
                Hh[bname] = hits_out(i[keep], s[keep])
        return Sx

    src = stems if stems else {"other": y, "vocals": y, "drums": y, "bass": y, "piano": y}
    do("vocals", src["vocals"], min_gap=0.18, k=2.0)
    do("piano", src.get("piano", y), min_gap=0.07, k=1.5)
    do("bass", src["bass"], min_gap=0.12, k=1.8)
    do("other", src["other"], bands={"strings_low": (30, 180), "brass_mid": (180, 1100),
                                      "strings_high": (1100, 7000)}, min_gap=0.10, k=1.7)
    do("drums", src["drums"], bands={"perc_low": (30, 160), "perc_high": (4000, 11000)}, min_gap=0.12, k=2.2)
    if "guitar" in src:
        do("guitar", src["guitar"], min_gap=0.08, k=1.8)

    # vocal phrase starts: the voice rises above 0.35 after at least 0.55 s below 0.2
    v = np.array(E["vocals"]) / 1000.0
    starts, quiet = [], 0
    for j, x in enumerate(v):
        if x < 0.2:
            quiet += 1
        else:
            if x > 0.35 and quiet >= 0.55 * OUT_RATE:
                starts.append(round(j / OUT_RATE, 3))
            if x > 0.35:
                quiet = 0
    Hh["vocal_phrase"] = [[t, 1.0] for t in starts]
    out["counts"] = {k: len(v) for k, v in Hh.items()}
    print(json.dumps(out["counts"]), flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(out, f, separators=(",", ":"))
    print("wrote", a.out, os.path.getsize(a.out), "bytes")


if __name__ == "__main__":
    sys.exit(main())
