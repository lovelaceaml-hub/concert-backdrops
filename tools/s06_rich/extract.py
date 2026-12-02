"""Song 6 rich film: numeric music features for the audio-reactive layer (engine/songs/s06_react.py).

Reads the song's recording and the cloud Music sync result (sync.json from Drive, Status/Sync/<song>), and writes
engine/songs/s06_music.json: numbers only (times in seconds of the recording, levels 0..1). No lyrics.

What it adds to sync.json:
- per-band drum hits from the percussive part of the mix (HPSS): low drum (kick and timpani), snare/clap and
  cymbal/shaker, each with its strength;
- tonal attack hits from the harmonic part (piano, plucked and bowed attacks), with a brightness value per hit so
  low strings, mid brass/keys and high strings/bells can drive different elements;
- smooth envelopes at 50 per second: overall loudness (perceptual), low strings/bass, mid (brass and keys),
  high strings/shimmer, percussion, vocals (from the Demucs vocal stem curve in sync.json) and a slow "build"
  curve (loudness rising over the last bars).
The instrument names are approximate: they come from frequency bands and the harmonic/percussive split, not from
separately recorded instruments. Timing is an automated suggestion until someone listens.

Run (cloud or this session, CPU): python tools/s06_rich/extract.py <recording> <sync.json> <out.json>
"""
import json
import sys

import librosa
import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

SR = 22050
HOP = 441          # 50 frames a second at 22050 Hz (0.02 s)
RATE = SR / HOP


def _norm(x, lo=5, hi=98):
    a, b = np.percentile(x, [lo, hi])
    return np.clip((x - a) / max(b - a, 1e-9), 0.0, 1.0)


def _band(S, freqs, f0, f1):
    m = (freqs >= f0) & (freqs < f1)
    return S[m].sum(axis=0)


def _peaks(env, min_gap, thresh, rel=1.4):
    """Onset peaks of a flux curve: local maxima above an adaptive threshold, min_gap seconds apart."""
    g = int(round(min_gap * RATE))
    loc = maximum_filter1d(env, size=2 * g + 1)
    med = gaussian_filter1d(env, RATE * 0.6)
    idx = np.nonzero((env == loc) & (env > thresh) & (env > rel * med))[0]
    out, last = [], -1e9
    for i in idx:
        if i - last >= g:
            out.append(i)
            last = i
    return np.array(out, dtype=int)


def _flux(S):
    d = np.diff(np.log1p(S), axis=1, prepend=np.log1p(S[:, :1]))
    return np.maximum(d, 0.0).sum(axis=0)


def main(rec, sync_path, out_path):
    y, _ = librosa.load(rec, sr=SR, mono=True)
    dur = len(y) / SR
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=HOP))
    H, P = librosa.decompose.hpss(S, margin=(1.0, 2.0))
    freqs = librosa.fft_frequencies(sr=SR, n_fft=2048)
    n = S.shape[1]
    t = np.arange(n) / RATE

    def band_flux(M, f0, f1):
        m = (freqs >= f0) & (freqs < f1)
        return _flux(M[m])

    out = dict(rate=RATE, duration=round(dur, 4), hits={}, env={})
    specs = dict(low_drum=(P, 30, 170, 0.18), snare=(P, 1500, 6000, 0.11), cymbal=(P, 7000, 11000, 0.09),
                 tonal=(H, 120, 4000, 0.16))
    for name, (M, f0, f1, gap) in specs.items():
        fl = gaussian_filter1d(band_flux(M, f0, f1), 0.7)
        fl = fl / (np.percentile(fl, 99.5) + 1e-9)
        idx = _peaks(fl, gap, thresh=0.10 if name == "tonal" else 0.18, rel=1.15 if name == "tonal" else 1.4)
        hits = []
        for i in idx:
            h = dict(t=round(float(t[i]), 3), s=round(float(min(fl[i], 1.5)), 3))
            if name == "tonal":
                col = H[:, i]
                c = float((col * freqs).sum() / (col.sum() + 1e-9))
                h["b"] = round(float(np.clip((np.log2(max(c, 60)) - np.log2(200)) / (np.log2(3000) - np.log2(200)), 0, 1)), 3)
            hits.append(h)
        out["hits"][name] = hits

    # envelopes
    rms = librosa.feature.rms(S=S, frame_length=2048)[0]
    db = librosa.amplitude_to_db(rms + 1e-7, ref=np.max(rms))
    loud = np.clip((db + 40.0) / 40.0, 0.0, 1.0)
    out_env = dict(
        loud=gaussian_filter1d(loud, 2.0),
        low=_norm(gaussian_filter1d(np.log1p(_band(H, freqs, 40, 250)), 6)),
        mid=_norm(gaussian_filter1d(np.log1p(_band(H, freqs, 400, 2000)), 6)),
        high=_norm(gaussian_filter1d(np.log1p(_band(H, freqs, 3000, 9000)), 6)),
        perc=_norm(gaussian_filter1d(np.log1p(_band(P, freqs, 30, 11000)), 4)),
    )
    sync = json.load(open(sync_path))
    hop = sync["stem_energy"]["frame_hop_seconds"]
    for stem in ("vocals", "drums", "bass", "other"):
        c = np.asarray(sync["stem_energy"]["stems"][stem]["curve"], float)
        out_env["stem_" + stem] = np.clip(np.interp(t, np.arange(len(c)) * hop, c), 0, 1)
    slow = gaussian_filter1d(loud, RATE * 2.5)
    lag = int(RATE * 4)
    build = np.clip((slow - np.concatenate([np.full(lag, slow[0]), slow[:-lag]])) * 4.0, 0.0, 1.0)
    out_env["build"] = gaussian_filter1d(build, RATE * 0.5)
    out_env["swell"] = _norm(slow, 2, 99.5)
    for k, v in out_env.items():
        out["env"][k] = [round(float(x), 3) for x in v]

    out["beats"] = [round(float(b), 3) for b in sync["beats"]]
    out["downbeats"] = [round(float(b), 3) for b in sync["downbeats"]]
    out["sections"] = [dict(start=s["start"], end=s["end"], energy=s["energy"]) for s in sync["sections"]]
    out["stem_hits"] = {k: [[round(h["time"], 3), round(h["strength"], 3)] for h in v]
                        for k, v in sync["stem_hits"].items()}
    out["tempo_bpm"] = sync["tempo_bpm"]
    out["note"] = ("Numbers only: times in seconds of the recording. Automated suggestions from tools/s06_rich/"
                   "extract.py and the cloud Music sync; instrument names are approximate (frequency bands).")
    json.dump(out, open(out_path, "w"), separators=(",", ":"))
    print({k: len(v) for k, v in out["hits"].items()}, "beats", len(out["beats"]), "frames", n)


if __name__ == "__main__":
    main(*sys.argv[1:4])
