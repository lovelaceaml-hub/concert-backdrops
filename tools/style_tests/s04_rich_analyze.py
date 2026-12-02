"""Song 4 rich film: measure everything the picture reacts to (runs in the cloud, GitHub Actions CPU).

Input: the recording (from Drive, never committed) and, optionally, the Music sync words.json (from Drive; it holds
the sung words, so only numbers leave this script). Output (numbers only, safe for Git):

  s04_react.npz   envelopes at 100 per second (float16): the mix loudness, its slow build curve, brightness, and an
                  envelope for every separated instrument and drum band
  s04_react.json  hit lists per instrument (time, strength), word start and end times (no text), sung phrase
                  starts, and the times of a few cue words under our own labels

Instruments come from Demucs htdemucs_6s (vocals, drums, bass, guitar, piano, other). The drum stem is split into
kick, snare and cymbal bands; the "other" stem (strings, brass, pads) into low, middle and high bands, so each can
drive its own part of the picture.

    python s04_rich_analyze.py song.mp3 out_dir [--words words.json]
"""
import argparse
import json
import math
import re
from pathlib import Path

import numpy as np

SR = 44100
RATE = 100                     # envelope samples per second
HOP = SR // RATE

# our cue labels -> the lower-case sung word that marks them (only the label and its time are written out)
CUE_WORDS = {
    "sorry": ["sorry"], "forgive": ["forgive"], "pain": ["pain"], "hands": ["hands", "hand"],
    "humbled": ["humbled", "humble"], "heart": ["heart"], "thank": ["thank"], "first": ["first"],
    "embrace": ["embrace", "embraced"], "father": ["father"], "mother": ["mother", "mother's"],
    "love": ["love"], "kingdom": ["kingdom"], "heaven": ["heaven"], "change": ["change"],
    "warm": ["warm"], "compassion": ["compassion"], "unity": ["unity"], "one": ["one"],
    "practice": ["practice"], "proclaim": ["proclaim"], "boundless": ["boundless"],
}


def load(path, sr=SR):
    import librosa
    y, _ = librosa.load(str(path), sr=sr, mono=False)
    if y.ndim == 1:
        y = np.stack([y, y])
    return y


def env_rms(y):
    y = np.asarray(y, np.float64)
    n = int(math.ceil(len(y) / HOP))
    y = np.pad(y, (0, n * HOP - len(y)))
    return np.sqrt((y.reshape(n, HOP) ** 2).mean(axis=1))


def band(y, lo, hi):
    from scipy.signal import butter, sosfiltfilt
    nyq = SR / 2
    if lo <= 0:
        sos = butter(4, hi / nyq, btype="lowpass", output="sos")
    elif hi >= nyq:
        sos = butter(4, lo / nyq, btype="highpass", output="sos")
    else:
        sos = butter(4, [lo / nyq, hi / nyq], btype="bandpass", output="sos")
    return sosfiltfilt(sos, y)


def norm(e, pct=99.0):
    s = float(np.percentile(e, pct))
    return np.clip(e / max(s, 1e-9), 0.0, 1.5)


def hits_from(e, min_gap=0.09, thresh=0.12):
    """Onsets on an envelope (100/s): rises of the log envelope, peak picked, strength 0..1."""
    from scipy.signal import find_peaks
    le = np.log1p(60.0 * e)
    flux = np.maximum(np.diff(le, prepend=le[0]), 0.0)
    flux = np.convolve(flux, np.ones(3) / 3, mode="same")
    sc = max(float(np.percentile(flux[flux > 0], 99)) if (flux > 0).any() else 1.0, 1e-9)
    f = np.clip(flux / sc, 0, 1)
    pk, _ = find_peaks(f, height=thresh, distance=max(1, int(min_gap * RATE)))
    return [[round(i / RATE, 3), round(float(f[i]), 3)] for i in pk]


def smooth(x, sigma_s):
    n = int(sigma_s * RATE * 4) + 1
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / (sigma_s * RATE)) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(x, n, mode="edge"), k, mode="valid")


def separate(path, out):
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model
    model = get_model("htdemucs_6s")
    model.eval()
    y = load(path, model.samplerate)
    wav = torch.tensor(y, dtype=torch.float32)
    ref = wav.mean(0)
    wav = (wav - ref.mean()) / (ref.std() + 1e-8)
    with torch.no_grad():
        src = apply_model(model, wav[None], device="cpu", shifts=1, split=True, overlap=0.25, progress=False)[0]
    src = src * (ref.std() + 1e-8) + ref.mean()
    stems = {}
    import librosa
    for name, s in zip(model.sources, src):
        m = s.numpy().mean(axis=0)
        if model.samplerate != SR:
            m = librosa.resample(m, orig_sr=model.samplerate, target_sr=SR)
        stems[name] = m
    return stems


def words_numeric(path):
    d = json.load(open(path, encoding="utf-8"))
    ws = d.get("words") or []
    times, cues = [], {k: [] for k in CUE_WORDS}
    for w in ws:
        s, e = float(w.get("start", 0)), float(w.get("end", 0))
        c = float(w.get("confidence", 0))
        times.append([round(s, 3), round(e, 3), round(c, 3)])
        txt = re.sub(r"[^a-z']", "", str(w.get("word", "")).lower())
        for k, keys in CUE_WORDS.items():
            if txt in keys:
                cues[k].append(round(s, 3))
    times.sort()
    phrases = []
    for i, (s, e, c) in enumerate(times):
        if i == 0 or s - times[i - 1][1] > 0.55:
            phrases.append(s)
    return times, phrases, {k: v for k, v in cues.items() if v}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("out")
    ap.add_argument("--words")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    mix = load(a.audio).mean(axis=0)
    dur = len(mix) / SR
    stems = separate(a.audio, out)

    E, H = {}, {}
    # the mix: loudness (dB mapped 0..1), the slow build curve, brightness
    rms = env_rms(mix)
    db = 20 * np.log10(np.maximum(rms, 1e-6))
    top = float(np.percentile(db, 99))
    loud = np.clip((db - (top - 30.0)) / 30.0, 0, 1)
    E["loud"] = loud
    E["loud_slow"] = smooth(loud, 2.0)
    E["build"] = np.clip(np.gradient(smooth(loud, 3.0)) * RATE * 4.0, -1, 1)   # rising loudness (per 1/4 s)
    hi = env_rms(band(mix, 4000, SR / 2))
    lo = env_rms(band(mix, 0, 300))
    E["bright"] = smooth(norm(hi / np.maximum(lo + hi, 1e-9), 98), 0.3)

    # the instruments
    for name in ("vocals", "bass", "guitar", "piano"):
        e = env_rms(stems[name])
        E[name] = norm(e)
        H[name] = hits_from(E[name], 0.12 if name != "piano" else 0.08)
    d = stems["drums"]
    for name, (b0, b1) in dict(kick=(0, 140), snare=(180, 2500), cymbal=(6000, SR / 2)).items():
        e = norm(env_rms(band(d, b0, b1)))
        E[name] = e
        H[name] = hits_from(e, 0.10, 0.18)
    E["drums"] = norm(env_rms(d))
    H["drums"] = hits_from(E["drums"], 0.10, 0.15)
    o = stems["other"]
    for name, (b0, b1) in dict(strings_low=(60, 400), strings_mid=(400, 2000), strings_high=(2000, 9000)).items():
        e = norm(env_rms(band(o, b0, b1)))
        E[name] = e
        H[name] = hits_from(e, 0.18, 0.2)
    E["other"] = norm(env_rms(o))
    H["other"] = hits_from(E["other"], 0.18, 0.2)
    # timpani and low booms: low band of drums + other together
    tl = norm(env_rms(band(d + o, 30, 110)))
    E["boom"] = tl
    H["boom"] = hits_from(tl, 0.25, 0.3)
    # the mix onsets (anything)
    H["mix"] = hits_from(norm(rms), 0.08, 0.15)

    n = min(len(v) for v in E.values())
    np.savez_compressed(out / "s04_react.npz", rate=np.array(RATE), dur=np.array(dur),
                        **{k: v[:n].astype(np.float16) for k, v in E.items()})
    info = dict(rate=RATE, duration=round(dur, 4), envelopes=sorted(E), hits=H,
                note="numbers only, from the recording; no words, no audio")
    if a.words and Path(a.words).exists():
        times, phrases, cues = words_numeric(a.words)
        info.update(word_times=times, phrase_starts=phrases, cue_times=cues)
    json.dump(info, open(out / "s04_react.json", "w"), separators=(",", ":"))
    print("duration", round(dur, 2), "envelopes", n, {k: len(v) for k, v in H.items()})
    if "cue_times" in info:
        print("words", len(info["word_times"]), "phrases", len(info["phrase_starts"]), "cues", info["cue_times"])


if __name__ == "__main__":
    main()
