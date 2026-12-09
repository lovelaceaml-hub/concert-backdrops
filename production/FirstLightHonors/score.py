from pathlib import Path
import sys, json
import numpy as np

here = Path(__file__).resolve().parent
work = Path("/private/tmp/s10-honors")
sys.path.insert(0, str(here.parent / "FirstLight"))
from camera import ENV as ENV, PULSE as PULSE, FLUX, PEAKS

ranges = [
    (717, 1712),
    (2026, 3187),
    (3476, 4283),
    (4503, 5328),
    (5661, 7494),
    (7750, 7941),
    (8118, 9238),
    (9507, 11869),
]
sections = [
    ["gallery", "H19", "gallery"],
    ["H63", "gallery", "H745", "gallery"],
    ["UK", "gallery"],
    ["H758", "gallery", "H2177"],
    ["gallery", "H2184", "gallery", "H2246", "gallery", "H2268"],
    ["gallery"],
    ["H1612", "gallery", "H2573"],
    ["gallery", "H2655", "gallery", "UK", "gallery", "H2573", "finale"],
]
labels = {
    "UK": ("UNITED KINGDOM   /   2016", "The Queen’s Award for Voluntary Service", "UK Zion"),
    "H19": (
        "REPUBLIC OF KOREA   /   2003",
        "Presidential Citation",
        "World Mission Society Church of God",
    ),
    "H63": (
        "REPUBLIC OF KOREA   /   2004",
        "Medal of Merit",
        "World Mission Society Church of God",
    ),
    "H745": (
        "REPUBLIC OF KOREA   /   2015",
        "Presidential Group Citation",
        "World Mission Society Church of God",
    ),
    "H758": ("UNITED STATES   /   2015", "President’s Volunteer Service Award", "Gold Award"),
    "H2177": ("UNITED STATES   /   2023", "President’s Volunteer Service Award", "Gold Award"),
    "H2184": ("UNITED STATES   /   2022", "President’s Volunteer Service Award", "Gold Award"),
    "H2268": (
        "UNITED STATES   /   2023",
        "President’s Volunteer Service Award",
        "Portland, Oregon",
    ),
    "H2246": (
        "UNITED STATES   /   2023",
        "President’s Lifetime Achievement Award",
        "ASEZ WAO in Austin, Texas",
    ),
    "H1612": ("BRAZIL   /   2022", "Legislative Merit Medal", "Chamber of Deputies"),
    "H2573": ("REPUBLIC OF PERU   /   2024", "Congressional Medal of Honor", "Comendador Grade"),
    "H2655": (
        "REPUBLIC OF PERU   /   2024 EDITION",
        "Antonio Brack Egg National Environmental Award",
        "World Mission Society Church of God",
    ),
}


def accent(n, r=25):
    candidates = PEAKS[np.abs(PEAKS - n) <= r]
    if len(candidates):
        return int(candidates[np.argmax(FLUX[candidates] / (1 + np.abs(candidates - n) * 0.020))])
    return int(round(n))


records = json.loads((work / "catalog.json").read_text())
bykey = {r["key"]: r for r in records}
floors = [r["key"] for r in records if r["key"].startswith("A")]
cuts = []
offset = 0
for (a, b), names in zip(ranges, sections):
    weights = np.array([1.13 if n in labels else (1.65 if n == "finale" else 1.0) for n in names])
    at = [a] + [accent(a + (b - a) * v) for v in np.cumsum(weights)[:-1] / weights.sum()] + [b]
    for start, end, n in zip(at, at[1:], names):
        ids = []
        if n == "gallery":
            ids = floors[offset : offset + 8]
            offset += 8
            assert len(ids) == 8
        cuts.append((start, end, n, ids))
assert offset >= 100
