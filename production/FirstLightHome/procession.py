"""Story and typography for the First Light processional edit."""

from pathlib import Path
import numpy as np
import os

WORK = Path(
    "/private/tmp/s10-radiance"
    if os.environ.get("FIRST_LIGHT_RADIANCE")
    else "/private/tmp/s10-home/procession"
)
# WATV church introduction and Major Awards; the number includes citations and certificates.
OPENING = [
    (12.02, 16.12, "1964   /   REPUBLIC OF KOREA", "The Church of God is established in Korea."),
    (16.12, 20.72, "WORLDWIDE GROWTH", "Nearly 7,800 churches in 175 countries."),
    (20.72, 24.92, "SERVICE TO OUR NEIGHBORS", "More than 6,300 awards and honors."),
    (24.92, 28.95, "NEW JERUSALEM", "We give all glory to Heavenly Mother."),
]
WINDOWS = [(36.8, 44.8), (75.3, 83.3), (111.0, 119.0), (158.5, 166.5), (192.8, 200.8)]


def signature_assets(cards, c, root, text_layer):
    if cards.radiant:
        from radiant_titles import sign_assets

        return sign_assets(cards, root)
    fonts = root / "tools/mgl/type"
    for i, (line, font, size) in enumerate(
        [
            ("Our Mother Saves the World", "cormorant-garamond-latin-600-normal.ttf", 84),
            (
                "The Words of Mother’s Love That Bring Peace",
                "cormorant-garamond-latin-600-italic.ttf",
                68,
            ),
        ]
    ):
        im = text_layer(line, fonts / font, size, (255, 246, 228), 0)
        tex = c.texture(im.size, 4, im.tobytes())
        tex.build_mipmaps()
        cards.g["signature", i] = (tex, im.width / im.height)


def signature(cards, t):
    if cards.radiant:
        from radiant_titles import signature as show

        return show(cards, t)
    for a, b in WINDOWS:
        if a < t < b:
            u = np.clip(min((t - a) / 0.85, (b - t) / 0.95), 0.0, 1.0)
            alpha = float(u * u * (3.0 - 2.0 * u))
            for i, y, h in [(0, -0.823, 0.076), (1, -0.891, 0.060)]:
                w = h * cards.g["signature", i][1] * 9 / 16
                cards.show(("signature", i), (-0.827 + w / 2, y), w, alpha, 1.0, True)
            break


def city_fan(data):
    # Terraced districts occupy the far banks. Preserve the river, gates and open
    # sightline in the central foreground while broadening the distant skyline.
    rng = np.random.default_rng(61021)
    layers = [data]
    buildings = data[(data[:, 1] > 2.0) & (data[:, 3] != 3)]
    for side in (-1, 1):
        for j in range(3):
            part = buildings[rng.choice(len(buildings), 22000, False)].copy()
            part[:, :3] *= [0.52 + 0.10 * j, 0.95 + 0.40 * j, 0.60]
            part[:, 0] += side * (52 + 38 * j)
            part[:, 1] += 3 * j
            part[:, 2] -= 70 + 36 * j
            layers.append(part)
    return np.concatenate(layers)


# Fixed, staggered stations. Camera and labels share a clock; a turn starts while
# the next recognition is still a constellation across the aisle.
ROUTES = [
    (
        1712,
        2947,
        [
            (1, 1712, 1819, 2006, -2.55, 0.0),
            (3, 2006, 2128, 2482, 2.1, -7.6),
            (5, 2482, 2724, 2947, -1.7, -16.2),
        ],
    ),
    (5918, 6936, [(13, 5918, 6087, 6380, -2.5, 0.0), (15, 6380, 6647, 6936, 1.9, -8.4)]),
    (8118, 9090, [(19, 8118, 8279, 8665, 2.15, 0.0), (21, 8665, 8919, 9090, -2.35, -8.5)]),
]


def route_at(n):
    return next((r for r in ROUTES if r[0] <= n < r[1]), None)


def build_route_curves():
    from scipy.interpolate import PchipInterpolator

    curves = {}
    for a, b, stations in ROUTES:
        frames = [a]
        rows = [[0.0, 3.4, 11.5, 0.0, 2.35, -2.5, 55.0, -4.0]]
        for i, (_, begin, solid, end, x, z) in enumerate(stations):
            direction = np.sign(x)
            frames.extend([solid, round(solid + 0.54 * (end - solid))])
            rows.extend(
                [
                    [x * 0.08, 2.65, z + 8.25, x * 0.44, 2.25, z - 1.25, 48.0, direction * 1.8],
                    [x * 0.12, 2.90, z + 7.50, x * 0.50, 2.35, z - 1.40, 47.0, direction * 0.6],
                ]
            )
            if i + 1 < len(stations):
                frames.append(end)
                rows.append(
                    [-0.47 * x, 2.1, z + 3.45, -0.45 * x, 2.3, z - 4.8, 55.0, direction * 4.2]
                )
        frames.append(b - 1)
        rows.append([-0.72 * x, 3.3, z + 3.4, -0.60 * x, 2.35, z - 4.6, 54.0, -direction * 2.0])
        curves[a] = PchipInterpolator(frames, rows)
    return curves
