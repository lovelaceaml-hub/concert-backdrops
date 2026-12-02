"""Song 1 music reaction data: per-instrument hits, loudness, swells and phrase entries (2026-12-02).

Runs in the cloud (GitHub Actions, workflow "Song 1 full video", mode "analyze") after the Music sync has
separated the recording into stems (Demucs: drums, bass, other, vocals) and tracked beats, downbeats and sections.
Writes numbers only (no audio, no lyrics), so the output may be kept in Git:

    react_s01.json   events: beats, downbeats, sections, per-instrument hits (time, strength), phrase entries,
                     swell peaks (climaxes), quiet pockets, and how each was measured
    react_s01.npz    curves on a 100 per second grid, 0..1, stored as uint8: loudness, swell, build and the
                     energy of every instrument group

The live recording is a brass ensemble with percussion and no singing. Demucs has no brass stems, so the
instrument groups are measured as frequency bands of the separated stems (an honest estimate, not a score):

    tuba        bass stem (tuba, bass trombone)
    low_brass   "other" stem 140 to 520 Hz (trombones, euphonium, low horns)
    horns       "other" stem 520 to 1100 Hz (horns, the middle voices)
    trumpets    "other" stem 1100 to 4200 Hz (trumpet lead and brilliance)
    timpani     drums stem below 220 Hz (timpani, bass drum)
    snare       drums stem 1500 to 6000 Hz (snare, rolls)
    cymbals     drums stem above 6000 Hz (cymbals, bells, shimmer)

Usage:  python tools/full_s01/react_analyze.py <mix.wav> <stems dir> <sync.json> <total seconds> <out dir>
"""
import json
import sys
from pathlib import Path

import librosa
import numpy as np

RATE = 100            # curve samples per second
SR = 44100
HOP = SR // RATE      # 441
NFFT = 4096

GROUPS = {
    "tuba": ("bass", 30.0, 400.0),
    "low_brass": ("other", 140.0, 520.0),
    "horns": ("other", 520.0, 1100.0),
    "trumpets": ("other", 1100.0, 4200.0),
    "timpani": ("drums", 30.0, 220.0),
    "snare": ("drums", 1500.0, 6000.0),
    "cymbals": ("drums", 6000.0, 16000.0),
}
# the shortest gap between two hits of one group (seconds), and how many hits per minute at most
MIN_GAP = {"tuba": 0.18, "low_brass": 0.16, "horns": 0.16, "trumpets": 0.14, "timpani": 0.12, "snare": 0.08,
           "cymbals": 0.2}


def load(path, n):
    y, _ = librosa.load(str(path), sr=SR, mono=True)
    out = np.zeros(n * HOP + NFFT, dtype=np.float32)
    m = min(len(y), len(out))
    out[:m] = y[:m]
    return out


def spec(y):
    return np.abs(librosa.stft(y, n_fft=NFFT, hop_length=HOP, center=True)) ** 2


def norm(x, lo=5.0, hi=99.0, mask=None):
    v = x[mask] if mask is not None and mask.any() else x
    a, b = np.percentile(v, [lo, hi])
    return np.clip((x - a) / max(b - a, 1e-9), 0.0, 1.0)


def gauss(x, sigma):
    if sigma < 0.5:
        return x
    n = int(sigma * 4) + 1
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma) ** 2)
    return np.convolve(np.pad(x, n, mode="edge"), k / k.sum(), mode="valid")


def peaks(x, min_gap, thresh):
    """Local maxima above thresh, at least min_gap samples apart (the strongest wins)."""
    idx = [i for i in range(1, len(x) - 1) if x[i] >= thresh and x[i] >= x[i - 1] and x[i] > x[i + 1]]
    idx.sort(key=lambda i: -x[i])
    taken = []
    for i in idx:
        if all(abs(i - j) >= min_gap for j in taken):
            taken.append(i)
    return sorted(taken)


def band_curves(S, freqs, lo, hi, playing):
    m = (freqs >= lo) & (freqs < hi)
    e = S[m].sum(axis=0)
    db = 10.0 * np.log10(e + 1e-10)
    energy = norm(db, 20, 99.5, playing)
    # onset: positive log-spectral flux inside the band
    L = np.log1p(1000.0 * S[m] / (S[m].max() + 1e-12))
    flux = np.maximum(0.0, np.diff(L, axis=1, prepend=L[:, :1])).sum(axis=0)
    flux = gauss(flux, 1.0)
    # adaptive threshold: above a moving median
    med = np.array([np.median(flux[max(0, i - 50):i + 50]) for i in range(len(flux))])
    rel = np.maximum(0.0, flux - 1.4 * med)
    rel = norm(rel, 50, 99.7, playing)
    return energy, rel


def main():
    mix_p, stems_p, sync_p, total, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), float(sys.argv[4]), Path(sys.argv[5])
    out.mkdir(parents=True, exist_ok=True)
    n = int(round(total * RATE))
    sync = json.loads(sync_p.read_text())
    mix = load(mix_p, n)
    Smix = spec(mix)[:, :n]
    freqs = librosa.fft_frequencies(sr=SR, n_fft=NFFT)
    t = np.arange(n) / RATE

    # loudness (the whole ensemble): fast, the swell (about 2 s) and the build (rising swell over 4 s)
    rms = np.sqrt(Smix.sum(axis=0) / NFFT + 1e-12)
    db = 20.0 * np.log10(rms + 1e-9)
    playing = db > (np.max(db) - 50.0)
    loud = norm(db, 10, 99.5, playing)
    swell = norm(gauss(loud, 0.9 * RATE), 2, 99.8, playing)
    slope = np.gradient(gauss(swell, 1.2 * RATE)) * RATE * 4.0     # change over 4 s
    build = np.clip(gauss(slope, 0.5 * RATE) / 0.6, 0.0, 1.0)

    curves = {"loud": loud, "swell": swell, "build": build}
    hits = {}
    stems = {}
    for name, (stem, lo, hi) in GROUPS.items():
        if stem not in stems:
            p = stems_p / f"{stem}.wav"
            stems[stem] = spec(load(p, n))[:, :n] if p.exists() else Smix
        energy, onset = band_curves(stems[stem], freqs, lo, hi, playing)
        curves[name] = energy
        curves[name + "_on"] = onset
        pk = peaks(onset, int(MIN_GAP[name] * RATE), 0.22)
        # a hit counts only where its group is actually sounding
        pk = [i for i in pk if energy[i] > 0.25]
        hits[name] = [[round(i / RATE, 2), round(float(onset[i]), 3)] for i in pk]

    # phrase entries of the melody (the lead brass, where the sung lines would be): the lead's energy rises
    # clearly after a breath (a dip of at least 0.25 s)
    lead = gauss(np.maximum(curves["trumpets"], curves["horns"]), 8)
    rise = np.maximum(0.0, lead - np.array([lead[max(0, i - 40):i + 1].min() for i in range(n)]))
    ph = peaks(gauss(np.diff(rise, prepend=0.0) * RATE, 6), int(2.4 * RATE), 1.2)
    phrases = [round(i / RATE, 2) for i in ph if lead[min(n - 1, i + 30)] > 0.35]

    # climaxes: the loudest swells, at least 14 s apart; quiet pockets: the softest stretches
    cl = peaks(swell, int(14 * RATE), 0.6)
    climaxes = sorted([[round(i / RATE, 2), round(float(swell[i]), 3)] for i in cl], key=lambda c: -c[1])[:8]
    sm = gauss(loud, 0.5 * RATE)
    q = peaks(1.0 - sm, int(8 * RATE), 0.55)
    quiet = [round(i / RATE, 2) for i in q if playing[i] and t[i] < sync["duration_seconds"] - 2]

    data = {
        "note": "Song 1 (brass ensemble 3m08) music reaction data: numbers only, measured in the cloud. "
                "Instrument groups are frequency bands of Demucs stems (estimates). Listen before locking.",
        "rate": RATE,
        "total": total,
        "duration": sync["duration_seconds"],
        "tempo_bpm": sync.get("tempo_bpm"),
        "beats": [round(b, 3) for b in sync["beats"]],
        "downbeats": [round(b, 3) for b in sync["downbeats"]],
        "sections": [[s["start"], s["end"], s["energy"]] for s in sync["sections"]],
        "hits": hits,
        "stem_hits": {k: [[h["time"], h["strength"]] for h in v] for k, v in sync.get("stem_hits", {}).items()},
        "phrases": phrases,
        "climaxes": climaxes,
        "quiet": quiet,
        "groups": {k: {"stem": v[0], "band_hz": [v[1], v[2]]} for k, v in GROUPS.items()},
        "tools": sync.get("tools", {}),
    }
    (out / "react_s01.json").write_text(json.dumps(data, indent=1))
    np.savez_compressed(out / "react_s01.npz", rate=RATE, **{k: np.round(v * 255).astype(np.uint8) for k, v in curves.items()})
    print({k: len(v) for k, v in hits.items()}, "phrases", len(phrases), "climaxes", climaxes[:4], "quiet", quiet)


if __name__ == "__main__":
    main()
