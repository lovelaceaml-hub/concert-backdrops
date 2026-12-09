"""Score-derived accent envelope and edit points measured on the concert recording."""

import os
from pathlib import Path
import numpy as np, subprocess
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.signal import find_peaks


def score_path():
    return Path(
        os.environ.get("CONCERT_SONG10_SCORE", "/private/tmp/song10-concert-review/score.m4a")
    )


def analyse():
    src = str(score_path())
    y = np.frombuffer(
        subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "12000", "-f", "f32le", "-"]
        ),
        "f4",
    )
    sig = np.pad(y, (512, 1024))
    blocks = np.lib.stride_tricks.sliding_window_view(sig, 1024)[::200]
    spec = np.abs(np.fft.rfft(blocks * np.hanning(1024), axis=1))
    log = np.log1p(3 * spec)
    delta = np.maximum(0.0, np.diff(log, axis=0, prepend=log[:1]))
    flux = delta[:, 3:195].mean(1) + 0.45 * delta[:, 4:21].mean(1)
    flux = gaussian_filter1d(flux, 1.45)
    peaks, _ = find_peaks(flux - median_filter(flux, 35) * 0.64, distance=12, prominence=0.024)
    time = np.arange(len(flux)) / 60
    level = 20 * np.log10(1e-5 + np.sqrt(np.mean(blocks**2, axis=1)))
    env = gaussian_filter1d(
        np.clip(
            (level - np.percentile(level, 7))
            / (np.percentile(level, 94) - np.percentile(level, 7)),
            0,
            1,
        ),
        12,
    )
    punch = np.zeros_like(flux)
    for j in peaks:
        v = np.arange(min(80, len(flux) - j))
        punch[j : j + len(v)] = np.maximum(
            punch[j : j + len(v)],
            min(1.0, flux[j] / np.percentile(flux[peaks], 85)) * np.exp(-v / 12.0),
        )
    return time, env, punch, peaks, flux


if __name__ == "__main__":
    time, en, pu, peaks, flux = analyse()
    for i in range(0, 211, 5):
        ix = peaks[(time[peaks] >= i) & (time[peaks] < i + 5)]
        print(
            i,
            round(en[(time >= i) & (time < i + 5)].mean(), 2),
            [round(j / 60, 2) for j in sorted(ix[np.argsort(flux[ix])[-3:]])],
        )
