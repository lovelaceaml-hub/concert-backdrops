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
        (a, -27, 13.65, 1.67, 2.35, 38, .31, 0, .95, -12),
        (7.10, -17, 12.85, 1.12, 2.02, 39, .29, 0, .95, -10),
        (b, -6, 12.3, .72, 1.85, 39, .30, 0, .95, -9),
        (22.0, -4.9, 12.1, .68, 3.85, 39, .26, 0, .92, -8),
        (c, -4.0, 12.0, .64, 3.60, 39, .38, 0, .96, -7),
        (37.70, 4.0, 11.65, 1.02, 3.45, 39, .51, 0, .98, -4.2),
        (50.80, 5.4, 11.59, 1.07, 3.42, 39, .56, 0, .99, -3.6),
        (55.04, 25, 10.55, 2.43, 2.08, 40, .92, 0, 1.04, 3),
        (d, 56, 8.55, 3.80, .64, 43, 1.18, .02, 1.08, 6),
        (68.58, 53, 10.6, 2.78, .78, 43, .60, 0, 1.00, 8),
        (71.91, 45, 11.4, 1.21, -2.95, 40, .62, 0, 1.00, 9),
        (78.30, 40, 11.7, .89, -3.38, 39, .65, 0, 1.00, 9.8),
        (109.72, 37.8, 11.58, .81, -3.33, 39, .85, 0, 1.045, 10.4),
        (112.61, 13, 7.2, 1.05, .09, 44, 1.13, 0, 1.07, 6),
        (e, 5, 8.10, .12, .43, 44, 1.26, .02, 1.09, 3),
        (122.98, 0, 6.35, .02, .13, 53, .61, 0, .99, 0),
        (127.82, 0, 4.58, .12, .02, 55, .41, 0, .96, 0),
        (f, 0, 3.69, .05, .04, 57, .36, 0, .93, 0),
        (135.04, 0, 2.80, -.05, -.10, 60, .27, 0, .87, 0),
        (g, 0, 3.28, .06, .03, 58, .36, 0, .97, 0),
        (145.7, 0, 3.79, .08, .10, 54, .61, 0, .99, 0),
        (151.20, 4, 8.55, .20, 2.25, 45, .69, 0, 1.0, 1),
        (157.50, 18, 11.14, .46, 3.52, 39, .77, 0, 1.03, 4.8),
        (173.72, 19.7, 11.07, .53, 3.55, 39, .92, 0, 1.04, 5.6),
        (176.36, 48, 11.6, 1.59, 3.75, 39, .64, 0, 1.00, 10),
        (188.40, 55, 11.3, 1.50, -2.52, 39, .75, 0, 1.03, 14),
        (191.20, 60, 11.48, 1.35, -3.48, 39, .80, 0, 1.03, 15.7),
        (213.25, 62.3, 11.34, 1.34, -3.45, 39, .95, .02, 1.04, 17.25),
        (216.32, 105, 9.67, 1.19, -.65, 45, 1.32, .06, 1.05, 21),
        (LOUD_WINDOW, 155, 10.30, 2.89, .13, 40, 1.93, .24, 1.09, 24),
        (i+3, 177, 10.83, 3.51, .11, 39, 1.73, .26, 1.07, 25),
        (229.72, 179, 12.9, 2.62, .13, 40, 1.04, .17, 1.02, 25),
        (j, 185, 13.1, 1.65, .08, 41, .90, .10, 1.01, 26),
        (k, 189, 13.3, .95, .03, 41, .48, .12, .95, 27),
        (QUIET_WINDOW-4, 189.30, 13.32, .91, .017, 41, .32, .10, .94, 27.05),
        (QUIET_WINDOW+4, 189.52, 13.36, .86, 0, 41, .30, .11, .94, 27.1),
        (274.80, 189.82, 13.46, .73, 0, 41, .53, 1, 1.01, 27.15),
        (MUSIC+HOLD, 190.45, 13.66, .63, 0, 42, .51, 1, 1.01, 27.3),
    ]
    keys = [camera_key(*r) for r in rows]
    banks = {0: -2.8, 28.48: -.6, 49.22: -4, 59.46: -10, 68.58: -5,
             114.82: -3, 135.04: 3, 161.54: -2, 169.10: -6,
             216.32: 5.5, LOUD_WINDOW: -5.5, 223.28: -7, 229.72: -2.7}
    for key in keys:
        key["roll"] = banks.get(round(key["t"], 2), 0.)
        if key["t"] <= b:
            key["look"][1] = 1.17
            key["focus"] = 17.
            key["blur"] = 1.26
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
        block["at"][0] = 960
        block["grow"] = 0.
    title = words[1]
    title["lines"][0].update(text="Let's Save the World", size=110)
    del title["lines"][1]
    title["at"] = [960, 450]
    for i, (start, end) in enumerate([(55.42, 58.92), (176.36, 182.36),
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
    card["at"][1] = 560
    card["grow"] = 0.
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
        [17, 195.34, 7.2, 3], [20, 202.54, 7.4, 3], [19, 206.22, 7.8, 3],
        [25, 209.36, 8.0, 3], [23, 212.54, 8.5, 3], [24, 215.58, 8.5, 3],
        [26, 217.22, 7.4, 3], [22, 218.74, 10.5, 3],
    ]
    return dict(
        output=dict(size=[1920, 1080], fps=60, seconds=MUSIC+HOLD, subframes=2,
                    samples=2, shutter=.50),
        camera=camera(),
        look=[{k: row[k] for k in ("t", "level", "dawn")} for row in camera()],
        grade=dict(glow=.115, glow_from=.94, glow_spread=.90, vignette=.30,
                   grain=.0035, contrast=.18, saturation=.96, peak=[1., .96, .88]),
        puzzle=dict(radius=3.12, depth=.19, gap=.021, bevel=.042, face_steps=28,
                    map_size=3072, placements=placements, sunrise=[213.98, 221.66],
                    foreground=[7, 20.40, 6.75, -3.32, 1.72], title_clear=[17.4, 21.10],
                    windows=[127.82, 145.7], wave_life=8.4, wave_speed=.72,
                    filaments=[[47, 69, 1.06, 1.36, 2, 0],
                               [101, 122, -.95, -.42, 2, 1],
                               [153, 175, .58, .90, 2, 2],
                               [207.74, 238.7, .83, -.72, 4, 3],
                               [214, 241, 4.12, .85, 3, 3]],
                    # Each beat is entrance, first complete frame, start of exit, and clear.
                    # Name, phrase, and meaning lead the verbatim paragraph beats.
                    campaign_close=dict(anchor=[960, 902], enter=273.40, rise=1.60, size=47),
                    # The two people share one physical threshold. Each exchange answers the song's words.
                    # Start, stop, camera reference, side of frame, and accent peak.
                    performances=[[21.7, 32.0, 26.1, 1, 25.5], [71.45, 81.8, 76.8, -1, 75.0],
                                  [151.25, 158.45, 154.1, 1, 154.4], [186.15, 200.3, 191.75, -1, 193.8]],
                    concession_yield=[17, 192.84, 193.65, 194.48, 195.34, 1.04],
                    expressions=[
                        dict(expression=0, anchor=[486, 493], width=640, sizes=[55, 101, 55, 50],
                             beats=[[22.08, 23.08, 30.01, 30.63], [23.05, 24.23, 29.59, 30.10],
                                    [30.55, 31.64, 36.03, 36.55],
                                    [36.60, 37.60, 42.42, 42.91],
                                    [42.94, 43.94, 48.43, 48.94],
                                    [48.98, 49.96, 54.77, 55.28]]),
                        dict(expression=1, anchor=[1449, 498], width=638, sizes=[55, 83, 54, 49],
                             beats=[[71.91, 72.90, 81.36, 81.93], [72.65, 74.33, 80.84, 81.35],
                                    [81.41, 82.53, 87.35, 87.80],
                                    [87.85, 88.89, 94.18, 94.64],
                                    [94.70, 95.75, 101.03, 101.50],
                                    [101.55, 102.58, 108.58, 109.03]]),
                        dict(expression=2, anchor=[478, 495], width=625, sizes=[52, 83, 57, 51],
                             beats=[[150.85, 151.89, 157.71, 158.24], [151.53, 152.89, 157.17, 157.71],
                                    [158.21, 159.27, 163.69, 164.20],
                                    [164.26, 165.32, 172.11, 172.66]]),
                        dict(expression=3, anchor=[1450, 490], meaning_anchor=[1414, 526],
                             width=628, sizes=[55, 99, 54, 50],
                             beats=[[186.66, 187.68, 193.23, 193.72],
                                    [187.25, 188.37, 192.82, 193.29],
                                    [194.28, 195.41, 200.15, 200.61],
                                    [200.66, 201.65, 206.37, 206.86],
                                    [206.91, 207.95, 212.74, 213.20]])]),
        shapes=dict(seed=919, star_count=9500, actor_count=9500, heart=[247, 257],
                    emblem=[263.2, 270.6], mark=[269.4, 271.8], rise=[270.8, 275],
                    card=[960, 354, 310], height=5.65, tilt=189.52),
        words=words,
    )


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(build(), ensure_ascii=False, indent=2) + "\n")
