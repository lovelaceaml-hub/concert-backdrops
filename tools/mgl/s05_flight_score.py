"""Camera excursions and campaign readings, in seconds from the approved recording."""
ROUTES = [
    (8, 16, 0.69, 1),
    (31.7, 44.8, 0.72, -1),
    (65, 75, 1.2, 1),
    (94, 109, 1.4, -1),
    (133.4, 140.8, 1.8, 1),
]
PALETTE = ((1.47, 0.84, 0.4), (0.96, 0.25, 0.7))

# One petal speaks, then the receiving figure answers without an inscription.
# The twelve examples unfold lower on traveling bracts while the dolly continues.
PAGES = [
    (18.72, 24.65, "Greeting", ["How are you?"], False, -1, "FF4B5A"),
    (25.85, 30.96, "", ["The first phrase to peace."], True, 1, "FF4B5A"),
    (31.12, 36.15, "", ["The neighbor you meet in the elevator,", "the friend you pass in the hallway,"], True, -1, "FF4B5A"),
    (36.32, 41.35, "", ["the grateful people who take care of", "and protect the neighborhood…"], True, 1, "FF4B5A"),
    (41.52, 46.60, "", ["Greet those you see every day or pass", "by casually with a hearfelt hello."], True, -1, "FF4B5A"),
    (46.81, 52.05, "Encouragement", ["I'll pray (or root) for you."], False, 1, "A768FF"),
    (53.00, 58.17, "", ["Everything will go well."], False, -1, "A768FF"),
    (58.60, 63.72, "", ["Offer sincere support", "and encouragement."], True, 1, "A768FF"),
    (63.86, 68.90, "", ["Knowing that there are people who support", "and cheer me on gives me strength in any situation."], True, -1, "A768FF"),
    (69.05, 74.10, "", ["Please send your heartfelt support", "and encouragement"], True, 1, "A768FF"),
    (74.26, 79.29, "", ["to those who are going through", "a difficult situation."], True, -1, "A768FF"),
    (79.42, 84.53, "Consideration", ["Can I give you a hand", "with anything?"], False, -1, "FF56AA"),
    (85.80, 90.92, "", ["Consideration begins with paying", "attention to those around you."], True, 1, "FF56AA"),
    (91.09, 96.12, "", ["Offer a hand to an older adult", "carrying something heavy,"], True, -1, "FF56AA"),
    (96.30, 101.35, "", ["a coworker struggling with", "a heavy workload,"], True, 1, "FF56AA"),
    (101.52, 106.55, "", ["or a neighbor going through", "a difficult time."], True, -1, "FF56AA"),
    (106.71, 111.77, "", ["Sometimes the smallest act of kindness", "becomes someone’s greatest encouragement."], True, 1, "FF56AA"),
    (112.00, 117.12, "Compliment", ["You're amazing."], False, 1, "304D9B"),
    (118.17, 123.29, "", ["You're doing great!"], False, -1, "304D9B"),
    (123.47, 128.55, "", ["Warm compliments bring", "happiness to both sides."], True, 1, "304D9B"),
    (128.74, 133.80, "", ["Affirm others’ efforts and growth", "with heartfelt praise."], True, -1, "304D9B"),
    (133.96, 139.04, "", ["Sometimes one kind word is enough", "to warm two hearts at once."], True, 1, "304D9B"),
    (141.20, 146.95, "", ["Today, achieve peace through", "the ‘Words of Mother's Love.’"], True, -1, "FFAF4C"),
]
# The camera slows for the saying and meaning. Example petals travel during the flythrough.
EXAMPLES = {2, 3, 4, 8, 9, 10, 13, 14, 15, 16, 20, 21}
# The last reply and meaning cross the camera cut on the way to the upper garden.
# Let their petals travel beside the pair until all their strokes have cleared.
TRAVELING = EXAMPLES | {18, 19}
HOLDS = [(p[0],p[1]) for i,p in enumerate(PAGES) if i not in EXAMPLES]
