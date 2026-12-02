"""Song 09 rich sync: per-instrument (per-register) hits and loudness for the audio-reactive film (cloud CPU only).

Extends the Music sync (tools/music_sync, sync.json) for Song 9, "Let's Save the World":

  * a six-stem Demucs split (htdemucs_6s: vocals/melody, drums, bass, guitar, piano, other). A stem more than
    MUTE_DB below the whole mix is treated as silent (no hits, flat envelope). The first run (2026-12-02) found
    the soloist recording is a solo piano: every stem but the piano (and a little bass) is silent.
  * the piano split into its registers, which play the parts an orchestra would:
      piano_low   30 to 220 Hz       the left hand's bass notes and octaves (the "timpani" of a piano)
      piano_mid   220 to 1000 Hz     the chords and the accompaniment
      piano_high  1000 to 4000 Hz    the right hand's melody (the sung line)
      piano_top   4000 to 10000 Hz   the bright top notes and the ring of the strings
  * for every channel: an energy envelope at 60 per second (0..1) and its onsets (time, strength 0..1)
  * the whole mix: loudness (0..1), percussive and harmonic envelopes, spectral brightness, onsets
  * beats, downbeats and sections copied from sync.json (Beat This)

Writes one numeric file (no audio, no words): react_s09.npz. Usage:

    python tools/s09_rich/extract.py <song.mp3> <sync.json> <out_dir>
"""
import json
import sys
from pathlib import Path

import numpy as np

RATE = 60                 # envelope samples per second (one per video frame at 60 fps)
SR = 24000                # analysis rate: hop 400 is exactly 60 per second
HOP = SR // RATE
BANDS = dict(piano_low=(30.0, 220.0), piano_mid=(220.0, 1000.0), piano_high=(1000.0, 4000.0),
             piano_top=(4000.0, 10000.0))
MUTE_DB = 30.0


def decode(path, sr, mono=True):
    import subprocess
    ch = 1 if mono else 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", str(ch), "-ar", str(sr), "-f", "f32le",
                          "-"], check=True, capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    return x if mono else x.reshape(-1, 2).T.copy()


def stems6(path, work):
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model
    model = get_model("htdemucs_6s")
    model.eval()
    sr = int(model.samplerate)
    wav = torch.from_numpy(decode(path, sr, mono=False)).unsqueeze(0)
    with torch.no_grad():
        src = apply_model(model, wav, device="cpu", shifts=0, split=True, overlap=0.25, progress=False)[0]
    out = {}
    for name, t in zip(model.sources, src):
        mono = t.mean(0).numpy().astype(np.float32)
        out[name] = resample(mono, sr, SR)
    return out


def resample(x, sr0, sr1):
    import scipy.signal as ss
    from math import gcd
    g = gcd(int(sr0), int(sr1))
    return ss.resample_poly(x, sr1 // g, sr0 // g).astype(np.float32)


def bandpass(x, lo, hi):
    import scipy.signal as ss
    sos = ss.butter(4, [lo, hi], btype="band", fs=SR, output="sos")
    return ss.sosfiltfilt(sos, x).astype(np.float32)


def envelope(x, n):
    """RMS per 1/60 s frame, in dB mapped to 0..1 (-60 dB .. the channel's 99.5th percentile)."""
    m = n * HOP
    x = np.pad(x[:m], (0, max(0, m - len(x))))
    r = np.sqrt((x.reshape(n, HOP) ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(r)
    top = np.percentile(db, 99.5)
    return np.clip((db - (top - 42.0)) / 42.0, 0.0, 1.0).astype(np.float32), float(top)


def onsets(x, n, gate):
    """Onset times and strengths (0..1) from spectral flux; gate (0..1) silences onsets in quiet stems."""
    import librosa
    o = librosa.onset.onset_strength(y=x, sr=SR, hop_length=HOP, n_fft=2048)[:n]
    o = np.pad(o, (0, n - len(o)))
    peaks = librosa.util.peak_pick(o, pre_max=6, post_max=6, pre_avg=18, post_avg=18, delta=np.percentile(o, 80) * 0.25,
                                   wait=7)
    if len(peaks) == 0:
        return np.zeros(0, np.float32), np.zeros(0, np.float32)
    s = o[peaks] / max(np.percentile(o[peaks], 98), 1e-9)
    s = np.clip(s, 0, 1) * gate[peaks]
    keep = s > 0.12
    return (peaks[keep] / RATE).astype(np.float32), s[keep].astype(np.float32)


def main():
    song, sync_path, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    import librosa
    mix = decode(song, SR)
    n = int(np.ceil(len(mix) / HOP))
    chans = {"mix": mix}
    st = stems6(song, out)
    chans.update({("melody" if k == "vocals" else k): v for k, v in st.items()})
    for name, (lo, hi) in BANDS.items():
        chans[name] = bandpass(st["piano"], lo, hi)
    yh, yp = librosa.effects.hpss(mix)
    chans["harmonic"], chans["percussive"] = yh, yp
    data, info = {}, {}
    _, mix_top = envelope(mix, n)
    for name, x in chans.items():
        env, top = envelope(x, n)
        if top < mix_top - MUTE_DB:          # a silent stem: only noise and leakage
            env = np.zeros_like(env)
        # a stem counts only where it carries real level against the mix
        gate = np.clip((env - 0.25) / 0.35, 0, 1)
        t, s = onsets(x, n, gate)
        data[f"env_{name}"] = np.round(env * 255).astype(np.uint8)
        data[f"hit_t_{name}"], data[f"hit_s_{name}"] = t, s
        info[name] = dict(top_db=round(top, 2), hits=int(len(t)), mean=round(float(env.mean()), 3),
                          silent=bool(top < mix_top - MUTE_DB))
    cent = librosa.feature.spectral_centroid(y=mix, sr=SR, hop_length=HOP)[0][:n]
    cent = np.pad(cent, (0, n - len(cent)), mode="edge")
    data["env_bright"] = np.round(np.clip((cent - 500) / 4500, 0, 1) * 255).astype(np.uint8)
    sync = json.load(open(sync_path))
    data["beats"] = np.asarray(sync["beats"], np.float32)
    data["downbeats"] = np.asarray(sync["downbeats"], np.float32)
    data["sections"] = np.asarray([[s["start"], s["end"], s["energy"]] for s in sync["sections"]], np.float32)
    data["rate"] = np.array(RATE)
    np.savez_compressed(out / "react_s09.npz", **data)
    (out / "react_s09_info.json").write_text(json.dumps(dict(frames=n, rate=RATE, channels=info), indent=1))
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
