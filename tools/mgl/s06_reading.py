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


def reading_words(cfg):
    words = [dict(item) for item in cfg["words"] if item["id"] in {"concert", "title", "card"}]
    planes = {name: [] for name in READING}
    for name, (anchor, style, cues) in READING.items():
        for index, (start, end, copy) in enumerate(cues):
            key = f"{name}-{index}"
            if end - start - .8 - .49 < 4:
                raise ValueError(f"Insufficient complete reading time for {key}")
            planes[name].append(key)
            is_phrase = index == 0
            left, top = anchor
            if index > 1:
                left += (-35, 35)[index % 2]
                top += (18, -8)[index % 2]
            words.append(dict(
                id=key, at=[left, top], glint=name, outlined=False, settle=is_phrase,
                enter=dict(style=style if is_phrase else "rise", t=start, takes=.8),
                exit=dict(style="up", t=round(end-.49, 2), takes=.49),
                lines=[dict(text=text, font="serif-bold-italic" if is_phrase else
                            "serif-italic" if n == len(copy)-1 else "serif-bold",
                            size=110 if is_phrase else 59, colour="cream")
                       for n, text in enumerate(copy)]
            ))
    return words, {name: dict(cfg["word_planes"][name], blocks=keys)
                   for name, keys in planes.items()}
