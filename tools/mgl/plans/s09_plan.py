"""Write the Song 9 preset from the soloist's backdrop timing.

The section boundaries, measured envelope windows, and chosen downbeats below
come from the concert-reference MP3 (Drive 1u4LgRODeqrMaKpdMDjkAVinLjF9QW2-l).
Run with the destination preset as the only argument.
"""
import json
import math
from pathlib import Path
import sys

PRESETS = Path(__file__).resolve().parents[1] / "presets"
MUSIC = round(275.712)
HOLD = 15
SECTIONS = [0, 15.10, 28.48, 59.46, 114.82, 129.40, 141.12, 169.10,
            220.28, 240.98, 256.76]
QUIET_WINDOW = 264.0
LOUD_WINDOW = 219.03


def camera_key(t, azimuth, distance, y, framing, fov, level, dawn, exposure, turn,
               focus=None, look_y=0.0, blur=0.48):
    """Position and aim on a horizontal orbit, with room on the left for words."""
    azimuth = math.radians(azimuth)
    s, c = math.sin(azimuth), math.cos(azimuth)
    return dict(t=t, pos=[round(distance * s, 4), y, round(distance * c, 4)],
                look=[round(-framing * c, 4), look_y, round(framing * s, 4)],
                fov=fov, focus=(focus if focus is not None else round(distance - 2.1, 4)),
                blur=blur, level=level, dawn=dawn, exposure=exposure, turn=turn)


def camera():
    a, b, c, d, e, f, g, h, i, j, k = SECTIONS
    # t, heading, radius, elevation, left framing, fov, light, day, exposure, globe heading
    rows = [
        (a, -23, 13.5, 1.45, 4.80, 39, .28, 0, .95, -12),
        (7.10, -15, 12.7, 1.00, 4.40, 39, .29, 0, .95, -10),
        (b, -6, 12.3, .72, 4.05, 39, .30, 0, .95, -9),
        (22.0, -4.9, 12.1, .68, 3.85, 39, .26, 0, .92, -8),
        (c, -4.0, 12.0, .64, 3.60, 39, .38, 0, .96, -7),
        (38.70, 5, 11.6, 1.05, 3.32, 39, .53, 0, .98, -4),
        (49.22, 24, 10.4, 1.65, 2.34, 42, .81, 0, 1.02, 3),
        (d, 45, 10.3, 1.95, 2.90, 41, .98, 0, 1.05, 6),
        (68.58, 48, 11.3, 1.8, 3.45, 39, .59, 0, 1.00, 8),
        (80.76, 37, 11.7, .85, 3.65, 39, .65, 0, 1.00, 10),
        (94.18, 29, 11.1, .52, 3.36, 39, .77, 0, 1.02, 10),
        (104.34, 19, 10.8, .32, 2.65, 40, .90, 0, 1.07, 8),
        (e, 5, 9.75, .12, 1.21, 43, 1.08, 0, 1.07, 3),
        (122.98, 0, 6.35, .02, .13, 53, .61, 0, .99, 0),
        (127.82, 0, 3.32, .01, .05, 58, .41, 0, .96, 0),
        (f, 0, 2.49, .00, .01, 60, .36, 0, .93, 0),
        (135.04, 0, 1.48, -.03, -.08, 57, .27, 0, .92, 0),
        (g, 0, 2.19, .05, .05, 58, .36, 0, .97, 0),
        (145.7, 0, 3.79, .08, .10, 54, .61, 0, .99, 0),
        (151.20, 4, 8.55, .20, 2.25, 45, .69, 0, 1.0, 1),
        (161.54, 27, 11.1, .42, 3.50, 39, .76, 0, 1.03, 5),
        (h, 43, 11.4, 1.25, 3.68, 39, .87, 0, 1.04, 8),
        (176.36, 48, 11.6, 1.59, 3.75, 39, .64, 0, 1.00, 10),
        (188.40, 55, 11.3, 1.50, 3.68, 39, .75, 0, 1.03, 14),
        (198.50, 63, 11.1, 1.34, 3.37, 39, .82, 0, 1.03, 16),
        (207.74, 76, 11.6, 1.48, 2.31, 40, .94, .02, 1.04, 18),
        (213.98, 101, 11.9, 1.50, 1.31, 41, 1.31, .06, 1.04, 21),
        (LOUD_WINDOW, 144, 12.15, 2.40, .43, 42, 1.83, .24, 1.07, 24),
        (i+3, 170, 12.65, 2.95, .15, 41, 1.64, .26, 1.06, 25),
        (229.72, 179, 12.9, 2.62, .13, 40, 1.04, .17, 1.02, 25),
        (j, 185, 13.1, 1.65, .08, 41, .90, .10, 1.01, 26),
        (k, 189, 13.3, .95, .03, 41, .48, .12, .95, 27),
        (QUIET_WINDOW-4, 189.30, 13.32, .91, .017, 41, .32, .10, .94, 27.05),
        (QUIET_WINDOW+4, 189.52, 13.36, .86, 0, 41, .30, .11, .94, 27.1),
        (274.80, 189.82, 13.46, .73, 0, 41, .53, 1, 1.01, 27.15),
        (MUSIC+HOLD, 190.45, 13.66, .63, 0, 42, .51, 1, 1.01, 27.3),
    ]
    keys = [camera_key(*r) for r in rows]
    # Rack focus from the entering lip to the far lip and space beyond it.
    for key in keys:
        if 122.98 <= key["t"] <= 145.7:
            key["focus"] = round(abs(key["pos"][2]) + 2.5, 4)
            key["blur"] = .72
    return keys


def build():
    template = {block["id"]: block for block in json.loads(
        (PRESETS / "stars.json").read_text())["words"]}
    words = [template["concert"], template["title"]]
    for block in words:
        block["at"][0] = 610
    title = words[1]
    title["lines"][0].update(text="Let's Save the World", size=110)
    del title["lines"][1]
    title["at"] = [590, 465]
    for i, (start, end) in enumerate([(46.32, 51.72), (176.36, 182.36),
                                     (238.70, 244.58)], start=1):
        for letter in "ab":
            block = template[f"corner{i}{letter}"]
            block["enter"]["t"] = round(start + (0.3 if letter == "b" else 0), 2)
            block["exit"]["t"] = end
            if letter == "b":
                block["lines"][0]["text"] = "Let's Save the World"
            words.append(block)
    card = template["card"]
    card["enter"]["t"] = 271.90
    words.append(card)

    # Tile numbers refer to the row-major faces +Z, +X, -Z, -X, +Y, -Y.
    # Time is when the edge seats. Followed by approach time and expression number.
    placements = [
        [7, 33.12, 5.7, 0], [10, 42.42, 6.5, 0], [2, 59.46, 7.5, 0],
        [9, 61.54, 7.1, 1], [11, 64.96, 7.6, 1], [15, 80.76, 6.8, 1],
        [12, 88.08, 6.4, 1], [16, 97.96, 7.0, 1], [29, 108.92, 6.5, 1],
        [37, 113.34, 8.0, 1], [41, 114.82, 8.1, 1],
        [4, 156.82, 4.9, 2], [30, 156.82, 7.4, 2], [45, 165.50, 7.8, 2],
        [36, 169.10, 7.2, 2], [39, 170.88, 7.4, 2], [46, 185.30, 7.8, 3],
        [17, 193.50, 7.2, 3], [20, 202.54, 7.4, 3], [19, 206.22, 7.8, 3],
        [25, 209.36, 8.0, 3], [23, 212.54, 8.5, 3], [24, 215.58, 8.5, 3],
        [26, 217.22, 7.4, 3], [22, 218.74, 10.5, 3],
    ]
    return dict(
        output=dict(size=[1920, 1080], fps=60, seconds=MUSIC+HOLD, subframes=2,
                    samples=2, shutter=.50),
        camera=camera(),
        look=[{k: row[k] for k in ("t", "level", "dawn")} for row in camera()],
        grade=dict(glow=.13, glow_from=.70, glow_spread=.89, vignette=.15,
                   grain=.003, contrast=.14, saturation=1.07, peak=[1., .96, .89]),
        puzzle=dict(radius=3.12, depth=.19, gap=.021, bevel=.042, face_steps=28,
                    map_size=3072, placements=placements, sunrise=[213.98, 221.66],
                    windows=[127.82, 145.7], wave_life=8.4, wave_speed=.72,
                    expressions=[[0, 28.48, 33.12, 44.42, 500, 104],
                                 [1, 74.04, 78.72, 103.30, 500, 89],
                                 [2, 153.26, 159.02, 174.52, 500, 80],
                                 [3, 188.40, 193.50, 207.74, 500, 110]]),
        shapes=dict(seed=919, star_count=9500, actor_count=9500, heart=[247, 257],
                    emblem=[263.2, 270.6], mark=[269.4, 271.8], rise=[270.8, 275],
                    card=[960, 392, 320], height=5.65, tilt=189.52),
        words=words,
    )


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(build(), ensure_ascii=False, indent=2) + "\n")
