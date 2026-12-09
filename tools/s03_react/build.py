#!/usr/bin/env python3
"""Song 03 music reaction data (cloud CPU, December 2, 2026).

Turns the song's recording plus its Music sync results into one compact, numbers-only file that the Song 03
film reads to move its picture with the music: engine/songs/s03_rich/react_s03.npz.

    python tools/s03_react/build.py RECORDING SYNC_JSON [--words WORDS_JSON] --out OUT_DIR

What it measures (60 per second, the video's frame grid):
  * loudness of the whole mix (0..1), its slow "build" (rising loudness over about 4 s) and the section map
  * separated instrument parts (Demucs htdemucs_6s: drums, bass, other, vocals, guitar, piano), split further
    by pitch range into the orchestra's families: timpani and deep drums, snare and toms, cymbals, double bass,
    low strings and horns, the strings' and brass's body, violins and high winds, piano, harp and plucked,
    the choir and soloists. For each: a loudness envelope (0..1) and its hits (time, strength).
  * beats and downbeats (from sync.json, the Music sync job).
  * sung-word timing from words.json WITHOUT the words: only start and end times, phrase starts, and the
    times of a few key words as plain tags (mother, heart, love, hands, pray, memory, everything, embrace,
    comfort, clean). The lyric text itself never leaves Drive.

Nothing here is audio that could be played back: envelopes are 60 numbers a second per family.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

import numpy as np

FPS = 60
SR = 22050

FAMILIES = [
    # name, stem, low Hz, high Hz, onset spacing (s)
    ("timpani", "drums", 30, 160, 0.12),
    ("snare", "drums", 160, 2500, 0.08),
    ("cymbal", "drums", 5000, 11000, 0.10),
    ("bass", "bass", 30, 400, 0.12),
    ("low_strings", "other", 60, 330, 0.12),
    ("strings", "other", 330, 2200, 0.10),
    ("violins", "other", 2200, 9000, 0.08),
    ("piano", "piano", 60, 9000, 0.06),
    ("harp", "guitar", 60, 9000, 0.06),
    ("choir", "vocals", 80, 9000, 0.10),
]

KEYWORDS = {
    "mother": r"^mother",
    "heart": r"^heart",
    "love": r"^lov",
    "hands": r"^hand",
    "pray": r"^pray|^together",
    "memory": r"^memor|^reminisc",
    "everything": r"^ev.?ry",
    "embrace": r"^embrac|^welcom",
    "comfort": r"^comfort",
    "clean": r"^clean|^pure|^living",
    "smile": r"^smil|^warm|^gentle",
    "engraved": r"^engrav",
}


def decode(path, sr, mono=True):
    ch = 1 if mono else 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", str(ch), "-ar", str(sr), "-"],
                         check=True, capture_output=True).stdout
    y = np.frombuffer(raw, np.float32)
    return y if mono else y.reshape(-1, 2).T.copy()


def separate(path, outdir):
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model
    model = get_model("htdemucs_6s")
    model.eval()
    msr = int(model.samplerate)
    wav = torch.from_numpy(decode(path, msr, mono=False)).unsqueeze(0)
    with torch.no_grad():
        src = apply_model(model, wav, device="cpu", shifts=0, split=True, overlap=0.25, progress=False)[0]
    stems = {}
    for name, t in zip(model.sources, src):
        y = t.mean(0).numpy()
        # to the analysis rate
        import librosa
        stems[name] = librosa.resample(y, orig_sr=msr, target_sr=SR).astype(np.float32)
    return stems


def band_env(y, lo, hi, n_frames):
    """Loudness of one pitch range, on the 60 per second grid (linear RMS), plus its spectral flux (for hits)."""
    import librosa
    nfft = 2048
    S = np.abs(librosa.stft(y, n_fft=nfft, hop_length=256, center=True))
    f = librosa.fft_frequencies(sr=SR, n_fft=nfft)
    m = (f >= lo) & (f < hi)
    band = S[m]
    rms = np.sqrt((band ** 2).mean(axis=0))
    logb = np.log1p(100.0 * band / (band.max() + 1e-9))
    flux = np.maximum(np.diff(logb, axis=1, prepend=logb[:, :1]), 0).mean(axis=0)
    t = np.arange(S.shape[1]) * 256 / SR
    ft = np.arange(n_frames) / FPS
    return t, rms, flux, ft


def follow(x, attack, release):
    a, r = np.exp(-1.0 / (FPS * attack)), np.exp(-1.0 / (FPS * release))
    out, v = np.empty(len(x)), 0.0
    for i, s in enumerate(x):
        k = a if s > v else r
        v = k * v + (1 - k) * s
        out[i] = v
    return out


def hits_from(t, flux, rms, spacing, music_end):
    from scipy.signal import find_peaks
    rate = 1.0 / (t[1] - t[0])
    base = np.convolve(flux, np.ones(int(rate * 1.0)) / int(rate * 1.0), mode="same")   # local average, 1 s
    nov = np.maximum(flux - 1.3 * base, 0)
    scale = np.percentile(nov[nov > 0], 98) if (nov > 0).any() else 1.0
    pk, _ = find_peaks(nov, distance=max(1, int(spacing * rate)), height=0.12 * scale)
    # ignore hits where the family is near silent
    lv = rms / (np.percentile(rms, 98) + 1e-9)
    keep = [(float(t[i]), float(min(nov[i] / scale, 1.0))) for i in pk if lv[i] > 0.06 and t[i] < music_end]
    return np.array(keep, np.float32).reshape(-1, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("recording")
    ap.add_argument("sync")
    ap.add_argument("--words", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sync = json.load(open(a.sync))
    y = decode(a.recording, SR)
    dur = len(y) / SR
    n = int(np.ceil(dur * FPS)) + 1
    ft = np.arange(n) / FPS
    music_end = dur
    data = dict(fps=np.float32(FPS), duration=np.float32(dur))

    # the whole mix: loudness (dB mapped to 0..1 over the song's own range) and the build
    import librosa
    rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=256)[0]
    tr = np.arange(len(rms)) * 256 / SR
    db = 20 * np.log10(np.maximum(rms, 1e-6))
    lo, hi = np.percentile(db, [8, 99.5])
    loud = np.clip((np.interp(ft, tr, db) - lo) / (hi - lo), 0, 1)
    loud = follow(loud, 0.05, 0.35)
    slow = follow(loud, 1.2, 2.5)
    build = np.clip(np.gradient(np.convolve(slow, np.ones(FPS) / FPS, mode="same")) * FPS * 4.0, -1, 1)
    data.update(loud=loud.astype(np.float32), loud_slow=slow.astype(np.float32), build=build.astype(np.float32))
    mix_on = librosa.onset.onset_strength(y=y, sr=SR, hop_length=256)
    data["mix_onset"] = np.clip(np.interp(ft, tr[:len(mix_on)], mix_on) / np.percentile(mix_on, 99), 0, 1.5).astype(np.float32)

    stems = separate(a.recording, out / "stems")
    summary = [f"duration {dur:.2f}s, frames {n}"]
    for name, stem, flo, fhi, sp in FAMILIES:
        ys = stems.get(stem)
        if ys is None:
            summary.append(f"{name}: stem {stem} missing")
            continue
        t, r, flux, _ = band_env(ys, flo, fhi, n)
        env = np.interp(ft, t, r)
        ref = np.percentile(env[env > 1e-6], 98) if (env > 1e-6).any() else 1.0
        env = np.clip(env / (ref + 1e-9), 0, 1.2)
        h = hits_from(t, flux, r, sp, music_end)
        data[f"env_{name}"] = env.astype(np.float32)
        data[f"hits_{name}"] = h
        summary.append(f"{name:12s} hits {len(h):5d}  mean level {env.mean():.3f}")

    data["beats"] = np.array(sync["beats"], np.float32)
    data["downbeats"] = np.array(sync["downbeats"], np.float32)
    data["sections"] = np.array([[s["start"], s["end"], s.get("energy", 0.0)] for s in sync["sections"]], np.float32)
    summary.append(f"beats {len(sync['beats'])}, downbeats {len(sync['downbeats'])}, sections {len(sync['sections'])}")

    if a.words and Path(a.words).is_file():
        w = json.load(open(a.words))["words"]
        st = np.array([x["start"] for x in w], np.float32)
        en = np.array([x["end"] for x in w], np.float32)
        data["word_start"], data["word_end"] = st, en
        # phrase starts: a word after a gap of 0.7 s or more
        gaps = np.r_[10.0, st[1:] - en[:-1]]
        data["phrase_start"] = st[gaps >= 0.7]
        for tag, pat in KEYWORDS.items():
            ts = [x["start"] for x in w if re.search(pat, re.sub(r"[^a-z']", "", x["word"].lower()))]
            data[f"key_{tag}"] = np.array(ts, np.float32)
            summary.append(f"key {tag:10s} {len(ts):3d} times")
        summary.append(f"words {len(st)}, phrases {len(data['phrase_start'])}")
    else:
        summary.append("no words.json: sung-word timing missing")

    np.savez_compressed(out / "react_s03.npz", **data)
    (out / "summary.txt").write_text("\n".join(summary) + "\n")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
