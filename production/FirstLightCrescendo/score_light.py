"""Translate musical attacks into moving waves; keep lens motion independent of level."""

import numpy as np
import performance as music
from scipy.signal import find_peaks

power = 0.64 * music.flux + 0.24 * music.low + 0.12 * music.voice
hits, _ = find_peaks(power, distance=39, prominence=0.092)


def cues(n):
    nearest = hits[: np.searchsorted(hits, n, side="right")][-3:][::-1]
    ages = np.full(3, 9.0)
    weights = np.zeros(3)
    ages[: len(nearest)] = (n - nearest) / 60
    weights[: len(nearest)] = np.clip(power[nearest], 0.12, 1.0) ** 1.35
    return dict(
        ages=tuple(ages), weights=tuple(weights), crescendo=float(np.clip((n - 717) / 11500, 0, 1))
    )
