"""Score clock and staging for Song 11. Run with the destination preset path."""

import copy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DELAY = 0.1
MUSIC = 268
HOLD = 15
EARTH = [15.5, 18.0, -76.0]
END_AIM = [15.5, 13.7, -76.0]
CHOIR = [5.0, 3.1, -24.0]
CHURCH = [5.0, 5.1, -32.0]
PROCESSION = [5.0, 2.5, -12.0]


def picture(source_seconds):
    return round(source_seconds + DELAY, 3)


def camera(t, eye, aim, fov, blur, exposure, roll=0.0):
    focus = sum((a - b) ** 2 for a, b in zip(eye, aim)) ** 0.5
    return dict(
        t=t,
        pos=eye,
        look=aim,
        focus=round(focus, 3),
        fov=fov,
        blur=blur,
        exposure=exposure,
        roll=roll,
    )


def words():
    reference = json.loads((HERE.parent / "presets" / "stars.json").read_text())[
        "words"
    ]
    ids = (
        "concert",
        "title",
        "corner1a",
        "corner1b",
        "corner2a",
        "corner2b",
        "corner3a",
        "corner3b",
        "card",
    )
    blocks = {
        block["id"]: copy.deepcopy(block) for block in reference if block["id"] in ids
    }
    blocks["concert"]["at"] = [602, 222]
    title = blocks["title"]
    title["at"] = [602, 315]
    for line, text in zip(title["lines"], ("Almighty God", "Who Knows the Future")):
        line.update(text=text, size=114)
    for i, (start, stop) in enumerate(((42, 49), (125, 132), (204, 211)), 1):
        for suffix, offset in (("a", 0), ("b", 0.3)):
            block = blocks[f"corner{i}{suffix}"]
            block["enter"]["t"] = picture(start + offset)
            block["exit"]["t"] = picture(stop)
            if suffix == "b":
                block["lines"][0]["text"] = "Almighty God Who Knows the Future"
    card = blocks["card"]
    card["enter"].update(t=259.07, takes=0.83)
    card["at"] = [960, 514]
    card["grow"] = 0.0
    card["lines"] = [
        dict(
            text="HEALING CONCERT",
            font="sans-medium",
            size=34,
            track=0.36,
            colour="rose",
        ),
        dict(text="The Words of", font="serif", size=57, colour="ink", space=14),
        dict(
            text="Mother’s Love",
            font="serif-bold",
            size=146,
            colour="rose",
            leading=0.89,
        ),
        dict(text="That Bring Peace", font="serif-bold-italic", size=89, colour="navy"),
        dict(rule=362, colour="rose", space=10),
        dict(
            text="LAS VEGAS",
            font="sans-medium",
            size=27,
            track=0.53,
            colour="ink",
            space=16,
        ),
    ]
    return list(blocks.values())


def preset():
    # Previous approved cue map, checked against this recording's envelope and onsets.
    # The measured quietest and loudest eight-second windows center at 12.00 and 223.75.
    shots = [
        # Low water glide, with the sanctuary and Earth on the right of the bookend.
        (0, [-19, 1.4, 23], [-8, 4.7, -25], 48, 1.2, 0.85, 0),
        (8, [-18.4, 1.5, 22.5], [-7.6, 4.8, -25], 48, 1.2, 0.85, 0),
        (16, [-18.2, 1.5, 22.35], [-7.5, 4.8, -25], 48, 1.2, 0.85, 0),
        (21, [-14, 2.0, 18], [1, 4.2, -26], 47, 1.05, 1.0, 0),
        (31.11, [-8, 3.4, 1], [5.0, 4.5, -26], 47, 1.0, 1.04, 1),
        (40.54, [1, 6.3, -4], CHURCH, 49, 0.9, 1.09, 0),
        (47.5, [9, 14.0, -16], EARTH, 43, 0.85, 1.07, -1.5),
        (53.78, [19, 17.0, -32], EARTH, 40, 0.7, 1.11, 0),
        (63, [34, 12.4, -29], [21.0, 6.8, -53.0], 40, 0.9, 0.99, 0.8),
        (69.4, [22, 10.0, 1], CHURCH, 44, 0.95, 1.12, 0),
        (77.46, [15, 4.0, -3], CHOIR, 44, 0.9, 1.09, 0),
        (82.08, [9.5, 3.2, -10], CHOIR, 48, 0.85, 1.24, -0.7),
        (86.7, [-4, 6.8, -8], [5, 3.1, -23], 46, 0.85, 1.15, 0),
        (97.7, [-3, 3.65, -1.5], [6.0, 4.15, -18.5], 43, 0.9, 1.2, 1),
        (105.14, [0.5, 3.0, -7.5], [5.0, 3.3, -24], 45, 0.9, 1.18, 0),
        # A guide on a lower stair notices the late arrival. Stay close enough
        # to read the turn of the head and the pause before they leave together.
        (111.7, [-4.1, 2.42, -4.9], [-1.25, 1.84, -12.8], 39, .62, 1.01, 0),
        (116.9, [-3.2, 2.28, -5.35], [-1.17, 1.83, -12.65], 37, .68, .88, 0),
        (123, [-2.15, 2.20, -7.24], [-.37, 1.84, -12.65], 37, .72, .94, 0),
        (130.29, [-.65, 2.34, -6.67], [1.16, 1.80, -13.2], 39, .61, 1.0, 0),
        (141.5, [-1.6, 2.62, -.4], [7.1, 3.15, -16], 41, 1.0, 1.08, 0.4),
        (154.2, [-3.1, 4.6, -1.5], [7, 4.0, -21], 44, 1.05, 0.97, 0),
        (160.6, [-2.5, 3.6, -4.5], CHOIR, 44, 0.9, 1.09, 0),
        (162.86, [2, 3.0, -9.8], CHOIR, 46, 0.85, 1.27, -0.8),
        (170, [17.5, 6.8, -8], [5, 4, -24], 48, 0.9, 1.21, -1.2),
        (183, [13.5, 4.0, -11.2], [5, 3.3, -21], 46, 0.9, 1.22, 0.3),
        (190, [0.0, 6.0, -7.5], CHURCH, 47, 0.9, 1.18, 0.5),
        (197.2, [-3.5, 4.65, -7.5], [6, 4, -24], 45, 0.9, 1.08, 0),
        (201.73, [1, 4.2, -10], CHOIR, 49, 0.9, 1.28, -0.7),
        (212, [-9, 9.3, -10], [7, 6.2, -35], 49, 0.85, 1.28, 0),
        (218, [-11.5, 14.0, -17], [11, 9.5, -49], 48, 0.85, 1.27, 0),
        (219.5, [-11.7, 14.4, -19], [11.7, 10.8, -52], 47, 0.85, 1.27, 0),
        (224.03, [-2.0, 20.0, -41], EARTH, 43, 0.8, 1.30, -0.6),
        (228.6, [22, 22, -40], EARTH, 44, 0.75, 1.30, 0.7),
        (235.6, [30, 19.5, -39], EARTH, 44, 0.8, 1.29, 0),
        # Dip back to the ensemble on the late diminuendo, then match the
        # same planet on the last chord as the globe inside the emblem.
        (241, [25, 16.3, -30], [13, 12.1, -55], 46, .8, 1.14, 0),
        (247.5, [12, 7.5, -10], [6.4, 6.9, -33], 47, .8, 1.05, 0),
        (254.07, [18.8, 18.0, -22.5], END_AIM, 49, 0.6, 1.16, 0),
        (259.9, [18.8, 18.0, -22.5], END_AIM, 49, 0.6, 1.0, 0),
        (283, [18.8, 18.0, -22.5], END_AIM, 49, 0.6, 1.0, 0),
    ]
    # t, motivated key intensity, terrestrial day, sunrise, walkers, assembly light.
    mood = [
        (0, 0.17, 0.04, 0, 0.0, 0.0),
        (12, 0.12, 0.03, 0, 0.0, 0.0),
        (21, 0.36, 0.04, 0, 0.08, 0.0),
        (40.54, 0.56, 0.10, 0.08, 0.15, 0.0),
        (53.78, 0.70, 0.22, 0.10, 0.28, 0.0),
        (64.05, 0.46, 0.09, 0.04, 0.38, 0.08),
        (77.46, 0.63, 0.14, 0.10, 0.45, 0.20),
        (82.08, 1.14, 0.22, 0.28, 0.65, 0.32),
        (102.9, 1.19, 0.29, 0.38, 0.95, 0.32),
        (110, 0.86, 0.21, 0.22, 0.70, 0.52),
        (117, 0.26, 0.05, 0.02, 0.22, 0.20),
        (123.07, 0.27, 0.07, 0.04, 0.29, 0.22),
        (130.29, 0.59, 0.15, 0.10, 0.65, 0.82),
        (141.5, 0.67, 0.18, 0.20, 0.92, 0.68),
        (154.2, 0.58, 0.16, 0.17, 0.62, 0.51),
        (159, 0.40, 0.12, 0.12, 0.38, 0.46),
        (162.86, 1.13, 0.25, 0.40, 0.95, 0.86),
        (183.11, 1.22, 0.39, 0.51, 0.95, 0.56),
        (194, 0.83, 0.38, 0.46, 0.72, 0.65),
        (201.73, 1.19, 0.61, 0.81, 0.93, 0.81),
        (218, 1.18, 0.73, 0.87, 0.98, 0.83),
        (223.75, 1.38, 0.89, 1.0, 1.0, 1.0),
        (235.6, 1.35, 1.0, 1.06, 1.0, 1.0),
        (241.0, 0.98, 0.82, 0.83, 0.51, 0.66),
        (247.5, 0.68, 0.67, 0.63, 0.28, 0.50),
        (254.07, 1.13, 0.84, 0.83, 0.52, 0.84),
        (260, 0.42, 0.96, 0.71, 0.0, 0.10),
        (283, 0.42, 0.96, 0.71, 0.0, 0.10),
    ]
    return {
        "output": {
            "size": [3840, 2160],
            "fps": 60,
            "seconds": MUSIC + HOLD,
            "subframes": 2,
            "samples": 2,
        },
        "seed": 11462,
        "camera": [
            camera(picture(t) if 0 < t < 283 else t, eye, aim, fov, blur, exp, roll)
            for t, eye, aim, fov, blur, exp, roll in shots
        ],
        "look": [
            dict(
                t=picture(t) if 0 < t < 283 else t,
                level=level,
                day=day,
                dawn=dawn,
                walkers=walkers,
                arrival=arrival,
            )
            for t, level, day, dawn, walkers, arrival in mood
        ],
        "grade": {
            "glow": 0.072,
            "glow_from": 0.83,
            "glow_spread": 0.83,
            "contrast": 0.10,
            "grain": 0.0022,
            "vignette": 0.2,
            "peak": [1, 0.95, 0.89],
        },
        "earth": {
            "centre": EARTH,
            "radius": 10.5,
            "turn": -0.4,
            "turn_rate": 0.0105,
            "city_count": 10500,
            "river_count": 30,
            "river_points": 190,
            "motion_stop": picture(254.07),
            "arrival": picture(41.6),
            "rim_start": picture(201.73),
            "rim_peak": picture(235.6),
        },
        "zion": {
            "centre_x": 5,
            "choir_z": -25.4,
            "church_z": -33.1,
            "leader_cues": [picture(99.4), picture(146.0)],
            "choir_count": [17, 15, 13],
            "walkers": 128,
            "choir_sparks": 2000,
            "brass_sparks": 790,
            "walker_sparks": 640,
            "first_choir": picture(21.5),
            "walk_start": 32.0,
            "procession": picture(125.92),
            "climax_cues": [picture(t) for t in (82.08, 162.86, 201.73, 224.03, 235.6)],
        },
        "coda": {
            "chord": picture(254.07),
            "ink_start": 255.05,
            "ink_full": 257.46,
            "rise_at": 257.46,
            "settle": 259.22,
            "day_full": 259.9,
            "card_emblem": [960, 362, 228],
            "actors": 10500,
        },
        "words": words(),
    }


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(
        json.dumps(preset(), ensure_ascii=False, indent=2) + "\n"
    )
