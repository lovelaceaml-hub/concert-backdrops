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
    blocks["concert"]["at"] = [960, 222]
    title = blocks["title"]
    title["at"] = [960, 315]
    title["glint"] = "gold"
    for line, text in zip(title["lines"], ("Almighty God", "Who Knows the Future")):
        line.update(text=text, size=114)
    for i, (start, stop) in enumerate(((44, 49), (118, 124), (194, 199.5)), 1):
        for suffix, offset in (("a", 0), ("b", 0.3)):
            block = blocks[f"corner{i}{suffix}"]
            block["enter"]["t"] = picture(start + offset)
            block["exit"]["t"] = picture(stop)
            block["enter"]["takes"] = min(
                block["enter"]["takes"], stop - start - offset - 4.05
            )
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
    return list(blocks.values()) + [
        dict(
            id="campaign_close",
            at=[960, 900],
            grow=0.0,
            shadow=0.0,
            lines=[
                dict(
                    text="Today, achieve peace through the ‘Words of Mother's Love.'",
                    size=37,
                    font="sans-medium",
                    colour="navy",
                )
            ],
            enter=dict(t=261.2, style="rise", takes=0.85, lag=0.0, far=8),
            exit=dict(t=284, style="up", takes=0.5),
        )
    ]


def expressions():
    # Verse assignments and phrase cues are in Song 11's archived score, section 7.
    # Phrase, explanation and accent are from Anthony's updated expression table.
    return [
        dict(
            name="Gratitude",
            phrase=["Thank you. It's all thanks to you.", "You've worked hard."],
            explanation=[
                "Express gratitude even for small",
                "efforts and acts of kindness.",
            ],
            colour="#FFAF4C",
            at=[1412, 274],
            enter=picture(111),
            clear=picture(116.50),
            spacing=0.14,
            gesture="bow",
        ),
        dict(
            name="Encouragement",
            phrase=["I'll pray (or root) for you.", "Everything will go well."],
            explanation=[],
            colour="#A768FF",
            at=[490, 310],
            enter=picture(131),
            clear=picture(137.10),
            spacing=0.18,
            gesture="joined",
        ),
    ]


def passages():
    # The phrase stays on its verse cue. Each complete sentence then has an
    # unbroken reading window, with Gratitude's sentence break on the scene cut.
    return [
        dict(
            passage=[
                "Express your gratitude for the",
                "hands that prepared a warm meal",
                "for you and the kindness that drove",
                "you safely to your destination.",
            ],
            colour="#FFAF4C",
            gesture="bow",
            at=[1471, 198],
            enter=117.10,
            clear=125.80,
        ),
        dict(
            passage=[
                "As warm hearts come and go,",
                "happiness blooms in your",
                "familiar daily life.",
            ],
            colour="#FFAF4C",
            gesture="bow",
            at=[462, 272],
            enter=126.02,
            clear=130.83,
        ),
        dict(
            passage=["Offer sincere support", "and encouragement"],
            role="meaning",
            spacing=0.15,
            colour="#A768FF",
            gesture="joined",
            at=[468, 338],
            enter=137.78,
            clear=143.12,
        ),
        dict(
            passage=[
                "Knowing that there are people",
                "who support and cheer me on",
                "gives me strength in any situation.",
            ],
            colour="#A768FF",
            gesture="joined",
            at=[468, 283],
            enter=143.40,
            clear=150.25,
        ),
        dict(
            passage=[
                "Please send your heartfelt support",
                "and encouragement to those who",
                "are going through a difficult situation.",
            ],
            colour="#A768FF",
            gesture="joined",
            at=[468, 283],
            enter=150.51,
            clear=157.32,
        ),
    ]


def preset():
    # Cue boundaries come from the existing score map. Local views and orbit views
    # use independent sets, with the final orbit continuing through the emblem.
    shots = [
        (
            0,
            "lake",
            [
                (0, [-10.7, 0.69, 21.4], [-15.2, 2.45, -21.8], 41, 2.7, 0.88, 0),
                (8, [-10.0, 0.78, 20.1], [-14.4, 2.45, -22.0], 41, 2.7, 0.89, 0),
                (16, [-9.8, 0.79, 19.9], [-14.1, 2.46, -22.1], 41, 2.7, 0.89, 0),
                (21.5, [-8.7, 1.25, 17.5], [-11.8, 3.0, -24.2], 41, 2.3, 0.94, 0.2),
            ],
        ),
        (
            21.5,
            "performance",
            [
                (
                    21.5,
                    [6.54, 3.19, -16.62],
                    [5.01, 2.97, -18.72],
                    36,
                    2.4,
                    0.92,
                    -0.32,
                ),
                (29.2, [8.38, 3.45, -16.54], [6.50, 2.91, -21.4], 39, 4.0, 1.0, 0),
                (35.2, [10.2, 3.32, -17.3], [5.4, 2.87, -21.8], 36, 3.7, 1.05, 0.3),
                (
                    41.18,
                    [10.12, 4.63, -16.03],
                    [3.808, 3.286, -23.57],
                    41.89,
                    3.021,
                    1.076,
                    0.016,
                ),
                (41.6, [10.1, 4.66, -16.0], [3.75, 3.3, -23.6], 42, 3.0, 1.08, 0),
            ],
        ),
        (
            41.6,
            "orbit",
            [
                (41.6, [6.0, 23.1, -51.4], [14.7, 16.9, -75.8], 48, 0.75, 1.10, 3),
                (47.5, [-2.0, 22.3, -55.0], [15.1, 17.1, -75.8], 54, 0.8, 1.13, -0.7),
                (53.78, [-8.2, 21.0, -63.0], [16.0, 18.6, -75.8], 52, 0.8, 1.19, -2),
            ],
        ),
        (
            53.78,
            "zion",
            [
                (53.78, [41.0, 22.0, 5.5], [6.1, 5.8, -28.6], 41, 2.0, 1.0, -0.9),
                (64.2, [33.3, 18.5, -9.0], [6.0, 6.9, -30.0], 41, 1.8, 1.0, -0.7),
                (70.54, [24.5, 13.4, -2.5], [5.5, 6.7, -31.0], 43, 1.8, 1.10, 0),
                (77.46, [18.0, 8.8, -1.7], [5.0, 5.0, -30.1], 44, 1.8, 1.12, 0.3),
                (82.08, [13.0, 6.0, -6.5], [5.0, 5.0, -30.0], 43, 1.8, 1.15, 0.4),
            ],
        ),
        (
            82.08,
            "performance",
            [
                (
                    82.08,
                    [3.13, 2.63, -16.35],
                    [4.91, 2.97, -18.65],
                    32,
                    4.6,
                    1.18,
                    -0.4,
                ),
                (86.7, [1.91, 3.00, -16.40], [4.86, 2.97, -18.65], 34, 4.0, 1.15, 0.6),
                (91.2, [1.0, 4.60, -15.70], [5.05, 3.15, -22.20], 43, 2.8, 1.15, 0.5),
                (97.7, [0.1, 6.10, -13.15], [5.0, 3.70, -24.3], 44, 2.0, 1.19, 0),
            ],
        ),
        (
            97.7,
            "path",
            [
                (97.7, [12.2, 1.7, 0.8], [7.7, 3.48, -15.2], 35, 2.65, 1.06, 1.4),
                (101.24, [11.8, 2.37, -5.6], [7.98, 3.99, -21.2], 37, 2.4, 1.13, 0.35),
            ],
        ),
        (
            101.24,
            "welcome",
            [
                (
                    101.24,
                    [8.58, 2.20, -10.32],
                    [8.46, 2.11, -15.24],
                    27,
                    2.4,
                    1.03,
                    -0.35,
                ),
                (103.55, [8.75, 2.24, -10.62], [8.45, 2.12, -15.25], 26, 2.45, 1.09, 0),
                (
                    106.43,
                    [9.06, 2.26, -10.82],
                    [8.45, 2.14, -15.26],
                    27,
                    2.45,
                    1.04,
                    0.20,
                ),
            ],
        ),
        (
            106.43,
            "path",
            [
                (106.43, [9.1, 3.70, -9.15], [10.4, 7.85, -28.9], 43, 2.48, 1.06, 0),
                (110.8, [8.0, 4.82, -10.8], [12.9, 9.1, -30.0], 44, 2.4, 0.99, 0),
                (116.95, [7.97, 4.84, -10.84], [12.9, 9.1, -30.0], 44, 2.4, 0.99, 0),
            ],
        ),
        (
            117,
            "lake",
            [
                (117, [-14.1, 0.94, 9.9], [1.3, 2.95, -23.7], 43, 3.0, 0.80, 0),
                (123, [-13.89, 1.05, 9.60], [1.4, 2.98, -23.9], 43, 3.0, 0.81, 0),
                (125.92, [-13.71, 1.13, 9.16], [1.6, 3.0, -23.9], 43, 3.0, 0.83, 0),
            ],
        ),
        (
            125.92,
            "path",
            [
                (125.92, [18.1, 2.75, 1.0], [5.35, 5.6, -15.2], 38, 2.8, 0.99, -0.3),
                (130.5, [16.8, 2.82, -0.2], [5.05, 6.18, -15.9], 42, 2.9, 1.01, 0),
                (137.55, [16.76, 2.84, -0.24], [5.05, 6.18, -15.9], 42, 2.9, 1.01, 0),
                (141.1, [15.7, 3.17, -3.75], [5.1, 6.9, -18.0], 42, 2.8, 1.02, 0),
                (157.45, [15.45, 3.30, -4.07], [5.13, 6.83, -18.3], 42, 2.8, 1.00, 0),
                (
                    159.75,
                    [14.18, 2.50, -10.34],
                    [11.9, 2.28, -17.86],
                    34,
                    2.6,
                    1.04,
                    -0.2,
                ),
                (
                    162.86,
                    [13.66, 2.60, -12.14],
                    [11.21, 2.34, -18.31],
                    36,
                    2.55,
                    1.1,
                    0,
                ),
            ],
        ),
        (
            162.86,
            "performance",
            [
                (162.86, [10.7, 3.01, -16.58], [6.7, 2.89, -20.49], 38, 4.2, 1.18, 0.2),
                (167.01, [12.3, 4.37, -14.91], [6.2, 3.47, -22.2], 42, 3.4, 1.18, -0.5),
                (175.0, [18.15, 9.70, -8.7], [5.0, 5.1, -27.5], 43, 2.4, 1.14, -0.9),
                (183.0, [16.1, 9.5, -7.75], [5.0, 4.7, -26.5], 43, 2.2, 1.14, 0),
            ],
        ),
        (
            183.0,
            "performance",
            [
                (183.0, [1.2, 3.0, -18.55], [2.0, 2.72, -21.3], 34, 4.6, 1.19, -0.55),
                (188.27, [1.38, 3.27, -17.7], [2.3, 2.83, -21.1], 35, 4.2, 1.11, 0),
                (195.2, [-1.23, 4.0, -16.9], [5.2, 3.5, -22.6], 36, 3.2, 1.02, 0.45),
                (201.73, [-2.3, 4.5, -15.6], [5.1, 3.7, -23.7], 39, 2.8, 1.02, 0),
            ],
        ),
        (
            201.73,
            "zion",
            [
                (201.73, [22.0, 4.9, 4.6], [5.7, 6.5, -29.0], 49, 2.6, 1.13, -0.8),
                (209.0, [11.7, 11.5, 2.8], [5.5, 6.56, -29.6], 47, 2.3, 1.18, -0.25),
                (216.0, [-0.95, 16.0, -4.0], [5.0, 7.8, -31.4], 48, 2.3, 1.18, 0.35),
                (224.03, [-15.2, 23.1, -10.4], [5.55, 7.5, -32.0], 48, 1.8, 1.18, 0.65),
            ],
        ),
        (
            224.03,
            "orbit",
            [
                (224.03, [-12.0, 19.7, -46.2], [12.4, 17.7, -76.0], 41, 0.85, 1.24, -2),
                (229.0, [5.1, 23.0, -47.3], [15.3, 18.4, -76.0], 41, 0.7, 1.3, 0),
                (235.6, [28.7, 25.0, -47.2], [17.0, 17.9, -76.0], 40, 0.7, 1.32, 1.5),
                (238.8, [33.6, 23.1, -48.8], [16.0, 18.5, -76.0], 41, 0.75, 1.14, 0),
            ],
        ),
        (
            238.8,
            "performance",
            [
                (238.8, [5.48, 3.0, -16.48], [5.02, 2.91, -18.67], 32, 4.3, 0.95, 0.45),
                (244.8, [5.28, 3.06, -16.45], [5.0, 2.98, -18.67], 32, 4.3, 0.87, 0.2),
                (247.5, [5.19, 3.17, -16.59], [4.99, 3.02, -18.66], 32, 4.1, 0.89, 0),
                (249.43, [5.13, 3.19, -16.62], [4.99, 3.05, -18.66], 32, 4.1, 0.96, 0),
            ],
        ),
        (
            249.43,
            "finale",
            [
                (249.43, [28.4, 20.8, -31.5], [15.5, 14.4, -76.0], 47, 0.65, 1.10, 0.3),
                (254.07, [18.8, 18.0, -22.5], END_AIM, 49, 0.6, 1.16, 0),
                (259.9, [18.8, 18.0, -22.5], END_AIM, 49, 0.6, 1.0, 0),
                (283, [18.8, 18.0, -22.5], END_AIM, 49, 0.6, 1.0, 0),
            ],
        ),
    ]
    focus_pulls = {
        21.5: [-0.04, -0.18, 0.92, 0.41, 0.41],
        82.08: [0.0, 0.21, 0.55, 0.0],
        162.86: [-0.44, 0.24, 0.29, 0.0],
        183.0: [-0.46, 0.16, 0.61, 0.28],
        238.8: [-0.18, 0.39, 0.26, 0.0],
    }
    cuts = []
    timeline = []
    for start, view, keys in shots:
        start_frame = round(picture(start) * 60) if start else 0
        track = [
            camera(picture(t) if 0 < t < 283 else t, eye, target, fov, blur, exp, roll)
            for t, eye, target, fov, blur, exp, roll in keys
        ]
        if start in focus_pulls:
            for key, delta in zip(track, focus_pulls[start]):
                key["focus"] = round(key["focus"] + delta, 3)
        track[0]["t"] = start_frame / 60
        if timeline:
            timeline[-1]["t"] = (start_frame - 1) / 60
            cuts[-1]["camera"][-1]["t"] = (start_frame - 1) / 60
        cut = dict(frame=start_frame, view=view, camera=track)
        if start == 106.43:
            cut["camera_ease_in"] = 0.38
        cuts.append(cut)
        timeline.extend(track)
    # t, motivated key intensity, terrestrial day, sunrise, walkers, assembly light.
    mood = [
        (0, 0.15, 0.04, 0, 0.0, 0.0),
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
            "size": [1920, 1080],
            "fps": 60,
            "seconds": MUSIC + HOLD,
            "subframes": 2,
            "samples": 4,
        },
        "seed": 11462,
        "camera": timeline,
        "shots": cuts,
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
            "glow": 0.064,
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
            "turn": 0.65,
            "turn_rate": -0.006,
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
            "choir_sparks": 410,
            "brass_sparks": 340,
            "walker_sparks": 125,
            "beacons": [
                [picture(a), picture(b), gain]
                for a, b, gain in (
                    (53.78, 60, 0.57),
                    (109.8, 115.8, 1.02),
                    (202.18, 213.5, 0.87),
                )
            ],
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
            "card_emblem": [960, 306.6, 228],
            "actors": 10500,
        },
        "title_centre": [960, 540],
        "words": words(),
        "expressions": expressions(),
        "passages": passages(),
        "actors": [
            {
                "at": picture(101.52),
                "host": [7.78, 0.795, -15.46],
                "guest": [9.13, 0.795, -15.07],
            },
            {
                "at": picture(154.31),
                "host": [11.25, 1.02, -17.64],
                "guest": [12.57, 1.02, -17.23],
                "lead": True,
            },
        ],
        "heart_pass": {
            "start": picture(137.68),
            "end": picture(141.05),
            "from": [8.0, 1.29, -18.70],
            "to": [2.0, 1.52, -20.97],
        },
    }


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(
        json.dumps(preset(), ensure_ascii=False, indent=2) + "\n"
    )
