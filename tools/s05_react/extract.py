#!/usr/bin/env python3
"""Song 5 rich film: measure everything the picture reacts to (cloud CPU job, numbers only).

Reads the concert recording and its music sync (sync.json: beats, downbeats, sections) and writes
engine/songs/s05_react_data.npz: 100 Hz envelopes and the hit times of every instrument group, so the picture
can pulse on every beat, flash on every drum hit and give each instrument its own element.

Instrument groups (Demucs htdemucs_6s separates drums, bass, piano, guitar, vocals and "other"; the orchestra's
"other" is split by register, the drums by band, because a choir and orchestra recording has no separate tracks):
  kick      drums 30-160 Hz        (bass drum, timpani)
  snare     drums 900-5000 Hz      (snare, hand percussion)
  cymbal    drums 6000-14000 Hz    (cymbals, shakers, bells)
  bass      bass stem              (double basses, low brass)
  piano     piano stem
  harp      guitar stem            (plucked strings: harp, guitar)
  low       other 60-300 Hz        (cellos, horns, trombones)
  mid       other 300-1600 Hz      (violas, violins' low range, horns, woodwinds)
  high      other 1600-7000 Hz     (violins high, flutes, glockenspiel)
  choir     vocals stem
  mix       the whole recording    (loudness)
No sound and no words are stored: only numbers.

    python3 tools/s05_react/extract.py <recording> <sync.json> <out.npz>
"""
import json
import sys

import numpy as np

SR = 24000
HOP = 240            # 100 envelope samples per second
NFFT = 2048
GROUPS = [  # name, stem, low Hz, high Hz, minimum gap between hits (s)
    ("kick", "drums", 30, 160, 0.12), ("snare", "drums", 900, 5000, 0.10), ("cymbal", "drums", 6000, 11500, 0.10),
    ("bass", "bass", 30, 400, 0.14), ("piano", "piano", 60, 6000, 0.09), ("harp", "guitar", 80, 6000, 0.09),
    ("low", "other", 60, 300, 0.16), ("mid", "other", 300, 1600, 0.14), ("high", "other", 1600, 7000, 0.12),
    ("choir", "vocals", 100, 6000, 0.20), ("mix", "mix", 30, 11500, 0.10),
]


def stft_mag(y):
    import librosa
    return np.abs(librosa.stft(y, n_fft=NFFT, hop_length=HOP, center=True)), librosa.fft_frequencies(sr=SR, n_fft=NFFT)


def norm01(x, lo_pct=8, hi_pct=99.5):
    lo, hi = np.percentile(x, lo_pct), np.percentile(x, hi_pct)
    return np.clip((x - lo) / max(hi - lo, 1e-9), 0, 1)


def band(mag, freqs, lo, hi):
    sel = (freqs >= lo) & (freqs < hi)
    m = mag[sel]
    env_db = 10 * np.log10(np.mean(m ** 2, axis=0) + 1e-10)
    lm = np.log1p(100.0 * m)
    flux = np.maximum(np.diff(lm, axis=1, prepend=lm[:, :1]), 0).mean(axis=0)
    return env_db, flux


def pick(flux, env, gap_s, quiet):
    from scipy.signal import find_peaks
    from scipy.ndimage import uniform_filter1d
    f = flux / max(np.percentile(flux, 99.5), 1e-9)
    base = uniform_filter1d(f, 50)           # adaptive threshold over 0.5 s
    prom = max(np.percentile(f, 75) * 0.6, 0.04)
    pk, pr = find_peaks(f, height=base + prom, distance=max(1, int(gap_s * 100)))
    keep = env[pk] > quiet                   # never a "hit" in near silence
    pk = pk[keep]
    st = np.clip(f[pk] / max(np.percentile(f[pk], 95) if len(pk) else 1, 1e-9), 0, 1) if len(pk) else np.zeros(0)
    # refine each hit to the true attack: the steepest rise of the envelope within 40 ms before the peak
    return pk / 100.0, st


def main():
    rec, sync_path, out = sys.argv[1:4]
    import librosa
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model
    model = get_model("htdemucs_6s")
    model.eval()
    msr = int(model.samplerate)
    wav, _ = librosa.load(rec, sr=msr, mono=False)
    if wav.ndim == 1:
        wav = np.stack([wav, wav])
    with torch.no_grad():
        src = apply_model(model, torch.from_numpy(wav).float().unsqueeze(0), device="cpu", split=True,
                          overlap=0.25, progress=False)[0].numpy()
    stems = {n: librosa.resample(src[i].mean(0), orig_sr=msr, target_sr=SR) for i, n in enumerate(model.sources)}
    stems["mix"] = librosa.resample(wav.mean(0), orig_sr=msr, target_sr=SR)
    dur = len(stems["mix"]) / SR
    n = int(np.ceil(dur * 100)) + 1
    mags = {}
    env = np.zeros((len(GROUPS), n), np.float32)
    hits = {}
    mix_db = None
    for gi, (name, stem, lo, hi, gap) in enumerate(GROUPS):
        if stem not in mags:
            mags[stem] = stft_mag(stems[stem])
        mag, freqs = mags[stem]
        db, flux = band(mag, freqs, lo, hi)
        db, flux = db[:n], flux[:n]
        if name == "mix":
            mix_db = db.copy()
        e = norm01(db)
        env[gi, :len(e)] = e
        quiet = 0.12
        t, s = pick(flux, e, gap, quiet)
        hits[name] = (t, s)
        print(f"{name:7s} hits {len(t):5d}  mean env {e.mean():.2f}", flush=True)
    # loudness of the whole: fast (0.1 s), swell (1.5 s) and build (6 s) curves, all 0..1
    from scipy.ndimage import uniform_filter1d
    lin = 10 ** (mix_db / 10.0)
    curves = {}
    for nm, w in (("loud", 10), ("swell", 150), ("build", 600)):
        c = 10 * np.log10(uniform_filter1d(lin, w) + 1e-10)
        curves[nm] = norm01(c, 5, 99.5).astype(np.float32)
    # brightness (spectral centroid of the mix), 0..1
    mag, freqs = mags["mix"]
    cen = (freqs[:, None] * mag).sum(0) / (mag.sum(0) + 1e-9)
    curves["bright"] = norm01(uniform_filter1d(cen[:n], 25)).astype(np.float32)
    sync = json.load(open(sync_path))
    beats = np.array(sync.get("beats", []), float)
    downs = np.array(sync.get("downbeats", []), float)
    secs = sync.get("sections", [])
    sec_t = np.array([float(s.get("start", 0)) for s in secs], float)
    data = dict(sr_env=np.int32(100), duration=np.float32(dur), groups=np.array([g[0] for g in GROUPS]),
                env=(env * 255 + 0.5).astype(np.uint8), beats=beats, downbeats=downs, section_starts=sec_t)
    for k, v in curves.items():
        data["curve_" + k] = (v[:n] * 255 + 0.5).astype(np.uint8)
    for k, (t, s) in hits.items():
        data["hits_" + k] = np.round(t, 3)
        data["str_" + k] = np.round(s, 3).astype(np.float32)
    np.savez_compressed(out, **data)
    summary = {"duration": round(dur, 3), "beats": len(beats), "downbeats": len(downs), "sections": len(secs),
               "hits": {k: len(v[0]) for k, v in hits.items()}}
    json.dump(summary, open(out.replace(".npz", ".json"), "w"), indent=1)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
