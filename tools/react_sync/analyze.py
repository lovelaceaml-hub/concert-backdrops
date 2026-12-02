"""Audio-reactive analysis for one song: everything a backdrop needs to move with the music, frame by frame.

Extends the Music sync (tools/music_sync, sync.json) with what it does not measure:
  * six instrument tracks (Demucs htdemucs_6s: vocals, drums, bass, guitar, piano, other), each with a 60 fps
    loudness envelope and its own onset hits (time, strength);
  * the "other" track (strings, pads, choir) split into a low band (cellos, below 300 Hz) and a high band
    (violins, bells, above 2 kHz), each with an envelope and hits;
  * the whole mix: 60 fps loudness (0..1 on a 48 dB range), a slow "build" curve (rising loudness) and
    spectral brightness;
  * sung-word timing as numbers only (start and end of each sung word, and the start of each sung line),
    read from the private words.json. The words themselves are never written.

Output react.json holds numbers only, so it may be kept in Git. Runs on a cloud CPU runner:

    python tools/react_sync/analyze.py SONG.m4a --sync sync.json [--words words.json] --out react.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.music_sync.io import decode_audio  # noqa: E402
from tools.music_sync.io import write_wav  # noqa: E402

FPS = 60
SR = 48000
HOP = SR // FPS          # 800 samples, exactly one film frame


def separate6(audio, out_dir):
    """All six Demucs htdemucs_6s tracks (the Music sync keeps only four)."""
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model
    model = get_model("htdemucs_6s").to("cpu").eval()
    msr = int(getattr(model, "samplerate", 44100))
    wav, _ = decode_audio(audio, sr=msr, mono=False)
    with torch.no_grad():
        src = apply_model(model, torch.from_numpy(wav).unsqueeze(0), device="cpu", shifts=0, split=True,
                          overlap=0.25, progress=False)[0]
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name, ten in zip(model.sources, src):
        paths[name] = out_dir / f"{name}.wav"
        write_wav(paths[name], ten.numpy(), msr)
    return paths, {"method": "demucs.htdemucs_6s", "sources": list(model.sources)}


def envelope(y):
    """RMS per film frame (window two frames, centred), as 0..1 of the track's 99.5th percentile."""
    n = int(np.ceil(y.size / HOP))
    pad = np.pad(y.astype(np.float64), (HOP, HOP * 2))
    sq = np.cumsum(pad * pad)
    out = np.empty(n)
    for i in range(n):
        a, b = i * HOP + HOP // 2, i * HOP + HOP // 2 + 2 * HOP
        out[i] = (sq[b] - sq[a]) / (2 * HOP)
    rms = np.sqrt(out)
    ref = max(float(np.percentile(rms, 99.5)), 1e-7)
    return np.clip(rms / ref, 0, 1.5), float(ref)


def to_db01(rms, rng=48.0):
    db = 20 * np.log10(np.maximum(rms, 1e-6))
    return np.clip((db + rng) / rng, 0, 1)


def onsets(y, sr=SR, delta=0.07, wait_s=0.09):
    import librosa
    env = librosa.onset.onset_strength(y=y.astype(np.float32), sr=sr, hop_length=HOP // 2)
    fr = librosa.onset.onset_detect(onset_envelope=env, sr=sr, hop_length=HOP // 2, units="frames",
                                    delta=delta, wait=max(1, int(wait_s * sr / (HOP // 2))), backtrack=False)
    if env.size == 0 or len(fr) == 0:
        return []
    scale = max(float(np.percentile(env, 99)), 1e-8)
    t = librosa.frames_to_time(fr, sr=sr, hop_length=HOP // 2)
    return [[round(float(a), 4), round(float(min(env[f] / scale, 1.0)), 3)] for a, f in zip(t, fr)
            if env[f] / scale >= 0.12]


def band(y, lo, hi, sr=SR):
    from scipy.signal import butter, sosfiltfilt
    if lo and hi:
        sos = butter(4, [lo, hi], btype="band", fs=sr, output="sos")
    elif lo:
        sos = butter(4, lo, btype="high", fs=sr, output="sos")
    else:
        sos = butter(4, hi, btype="low", fs=sr, output="sos")
    return sosfiltfilt(sos, y)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("--sync", required=True)
    ap.add_argument("--words", default="")
    ap.add_argument("--stems", default="work/react/stems")
    ap.add_argument("--out", default="react.json")
    a = ap.parse_args()
    sync = json.load(open(a.sync))
    mix, _ = decode_audio(Path(a.audio), sr=SR, mono=True)
    n = int(np.ceil(mix.size / HOP))
    res = dict(fps=FPS, frames=n, duration=round(mix.size / SR, 4),
               beats=sync["beats"], downbeats=sync["downbeats"],
               sections=[[s["start"], s["end"]] for s in sync["sections"]],
               tracks={}, note="Numbers only. Automated suggestions: listen and confirm before locking timing.")
    # the whole mix
    rms, _ = envelope(mix)
    loud = to_db01(rms * 1.0)
    k = np.ones(FPS * 4) / (FPS * 4)
    slow = np.convolve(loud, k, mode="same")
    build = np.clip(np.gradient(np.convolve(slow, np.ones(FPS) / FPS, mode="same")) * FPS * 4, -1, 1)
    from scipy.signal import stft
    _, _, Z = stft(mix, fs=SR, nperseg=2048, noverlap=2048 - HOP)
    mag = np.abs(Z)
    freqs = np.linspace(0, SR / 2, mag.shape[0])
    cen = (freqs[:, None] * mag).sum(0) / np.maximum(mag.sum(0), 1e-9)
    bright = np.clip(cen[:n] / 4000.0, 0, 1)
    bright = np.pad(bright, (0, max(0, n - bright.size)))
    res["mix"] = dict(loud=np.round(loud[:n], 3).tolist(), build=np.round(build[:n], 3).tolist(),
                      bright=np.round(bright, 3).tolist(), hits=onsets(mix, delta=0.1))
    # six instrument tracks
    stems, meta = separate6(Path(a.audio), Path(a.stems))
    res["stem_tool"] = meta
    for name, path in stems.items():
        y, _ = decode_audio(Path(path), sr=SR, mono=True)
        y = np.pad(y, (0, max(0, mix.size - y.size)))[:mix.size]
        env, ref = envelope(y)
        res["tracks"][name] = dict(env=np.round(env[:n], 3).tolist(), hits=onsets(y), level=round(ref, 6))
        if name == "other":
            for bname, lo, hi in (("strings_low", None, 300.0), ("strings_high", 2000.0, None)):
                yb = band(y, lo, hi)
                eb, rb = envelope(yb)
                res["tracks"][bname] = dict(env=np.round(eb[:n], 3).tolist(), hits=onsets(yb, delta=0.09),
                                            level=round(rb, 6))
    # sung words: times only
    if a.words and Path(a.words).is_file():
        w = json.load(open(a.words))
        ws = [[round(float(x["start"]), 3), round(float(x["end"]), 3)] for x in w.get("words", [])]
        lines = [ws[0][0]] if ws else []
        for (s0, e0), (s1, _) in zip(ws, ws[1:]):
            if s1 - e0 > 0.6:
                lines.append(s1)
        res["sung"] = dict(words=ws, line_starts=lines)
    json.dump(res, open(a.out, "w"), separators=(",", ":"))
    print("tracks:", {k: len(v["hits"]) for k, v in res["tracks"].items()}, "mix hits:", len(res["mix"]["hits"]),
          "sung words:", len(res.get("sung", {}).get("words", [])))


if __name__ == "__main__":
    main()
