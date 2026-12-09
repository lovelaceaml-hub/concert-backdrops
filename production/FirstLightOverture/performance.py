"""Extract frame-aligned attacks, orchestral swells and upper-register motion from the delivery audio."""

import os
import subprocess as sp
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks


def norm(x):
    a, b = np.percentile(x, [8, 95])
    return np.clip((x - a) / max(1e-8, b - a), 0, 1)


def envelopes(events, length, decay):
    out = np.zeros(length)
    for i, amount in events:
        v = np.arange(min(length - i, int(6 * decay)))
        out[i : i + len(v)] = np.maximum(out[i : i + len(v)], amount * np.exp(-v / decay))
    return out


def analyze():
    y = np.frombuffer(
        sp.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                os.environ.get(
                    "CONCERT_SONG10_SCORE", "/private/tmp/song10-concert-review/score.m4a"
                ),
                "-ac",
                "1",
                "-ar",
                "24000",
                "-f",
                "f32le",
                "-",
            ]
        ),
        "f4",
    )
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(y, (1024, 2048)), 2048)[::400]
    spc = np.abs(np.fft.rfft(frames * np.hanning(2048), axis=1))
    freq = np.fft.rfftfreq(2048, 1 / 24000)
    bands = []
    attacks = []
    for low, high in [(35, 235), (235, 2300), (2300, 10000)]:
        band = spc[:, (freq >= low) & (freq < high)]
        bands.append(norm(gaussian_filter1d(np.log1p(np.sqrt((band**2).mean(1))), 8)))
        attacks.append(
            norm(
                gaussian_filter1d(
                    np.maximum(0, np.diff(np.log1p(band), axis=0, prepend=np.log1p(band[:1]))).mean(
                        1
                    ),
                    1.2,
                )
            )
        )
    low, voice, air = bands
    flux = 0.48 * attacks[0] + 0.31 * attacks[1] + 0.21 * attacks[2]
    peaks, _ = find_peaks(flux, distance=15, prominence=0.095)
    down = envelopes([(n, float(np.clip(flux[n], 0.16, 1))) for n in peaks], len(flux), 10)
    highpeaks, _ = find_peaks(attacks[2], distance=9, prominence=0.16)
    shimmer = envelopes([(n, attacks[2][n]) for n in highpeaks], len(flux), 6.5)
    dynamic = gaussian_filter1d(0.33 * low + 0.52 * voice + 0.15 * air, 16)
    lift = np.clip((dynamic - gaussian_filter1d(dynamic, 90)) * 4.0 + 0.22, 0, 1)
    speed = np.r_[0, np.cumsum(0.26 + 0.36 * voice + 1.9 * down**2 + 1.05 * lift + 0.22 * air)]
    return low, voice, air, down, shimmer, lift, speed, peaks, flux


low, voice, air, down, shimmer, lift, speed, peaks, flux = analyze()


def cue(a, b, fraction, radius):
    center = a + (b - a) * fraction
    c = peaks[np.abs(peaks - center) < radius]
    return (
        int(c[np.argmax(flux[c] - 0.18 * abs(c - center) / radius)])
        if len(c)
        else int(round(center))
    )


major, _ = find_peaks(flux, distance=46, prominence=0.14)
