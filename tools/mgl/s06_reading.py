"""One complete reading thought at a time, with gaps for the performers."""
READING = {
    "consideration": (
        [675,138], "rise", [
            (20.3, 26.1, ["Can I give you a hand","with anything?"]),
            (26.4, 32.6, ["Consideration begins with paying","attention to those around you"]),
            (32.9, 39, ["Offer a hand to an older adult","carrying something heavy,"]),
            (39.3, 45.85, ["a coworker struggling with a heavy workload,","or a neighbor going through a difficult time."]),
            (54.35, 60.45, ["Sometimes the smallest act of kindness","becomes someone’s greatest encouragement."]),
        ],
    ),
    "concession": (
        [960,166], "write", [
            (60.85, 66.55, ["Please, after you."]),
            (71.65, 77.45, ["When feeling impatient, take a breath","and yield to others."]),
            (77.75, 84, ["At the subway turnstile, supermarket checkout,","or behind the wheel…"]),
            (84.3, 89.7, ["try yielding first in busy situations."]),
            (90, 95.6, ["A moment of patience","brings peace to your day."]),
        ],
    ),
    "respect": (
        [1190,155], "gather", [
            (95.95, 101.65, ["I'd love to hear more","about your thoughts."]),
            (104.1, 109.55, ["When opinions differ,","listen carefully to others."]),
            (109.9, 116.1, ["In a situation where opinions differ","and each person asserts their own,"]),
            (116.4, 121.8, ["please pause for a moment and listen."]),
            (122.1, 128.45, ["Respect and consideration for others","are the keys to effective communication."]),
        ],
    ),
}

# The first two positions frame the saying and its meaning on different surfaces.
# Later thoughts follow the furrow, the high watercourse and the returning ear.
ANCHORS = {
    "consideration": [(565,128),(1095,111),(703,143),(958,99),(824,82)],
    "concession": [(784,97),(1055,130),(965,108),(760,157),(1085,105)],
    "respect": [(1060,127),(745,112),(930,95),(1105,122),(650,116)],
}


def add_readings(cfg):
    words = list(cfg["words"])
    planes = {name: [] for name in READING}
    for name, (anchor, style, cues) in READING.items():
        for index, (start, end, copy) in enumerate(cues):
            key = f"{name}-{index}"
            if end - start - .8 - .49 < 4:
                raise ValueError(f"Insufficient complete reading time for {key}")
            planes[name].append(key)
            is_phrase = index == 0
            left, top = ANCHORS[name][index]
            category = [dict(text=name.upper(), role="name", font="sans-medium", size=27,
                             track=.36, colour=name, leading=1.23)] if is_phrase else []
            words.append(dict(
                id=key, at=[left, top], glint=name, outlined=False, settle=is_phrase,
                enter=dict(style=style if is_phrase else "rise", t=start, takes=.8),
                exit=dict(style="up", t=round(end-.49, 2), takes=.49),
                lines=category+[dict(text=text, font="serif-bold-italic" if is_phrase else
                            "serif-italic" if n == len(copy)-1 else "serif-bold",
                            size=109 if is_phrase else 57, space=10 if is_phrase and n==0 else 0, colour="cream")
                       for n, text in enumerate(copy)]
            ))
    return dict(cfg, words=words, word_planes={
        name: dict(cfg["word_planes"][name], blocks=keys)
        for name, keys in planes.items()
    })


def reading_words(cfg):
    words = cfg["words"]
    by_id = {item["id"]: item for item in words}
    previous = 18.
    for name, (_, _, cues) in READING.items():
        blocks = cfg["word_planes"][name]["blocks"]
        if len(blocks) != len(cues):
            raise ValueError(f"Incomplete copy for {name}")
        for key, (_, _, copy) in zip(blocks, cues, strict=True):
            item = by_id[key]
            if [line["text"] for line in item["lines"] if line.get("role")!="name"] != copy:
                raise ValueError(f"Campaign copy changed at {key}")
            start = item["enter"]
            end = item["exit"]
            if start["t"] < previous or end["t"] - start["t"] - start["takes"] < 4:
                raise ValueError(f"Overlapping or short reading at {key}")
            previous = end["t"] + end["takes"]
    return words, cfg["word_planes"]
