"""Validate the authored environment cues for the UHD letter compositor."""


def reading_words(cfg):
    words = [dict(item) for item in cfg["words"]]
    by_id = {entry["id"]: entry for entry in words}
    planes = cfg["word_planes"]
    for name, plane in planes.items():
        blocks = [by_id[key] for key in plane["blocks"]]
        if len(blocks) != 3 or blocks[0]["lines"][0]["text"] != name.upper():
            raise ValueError(f"{name} requires its name, quotation and meaning")
        previous_end = 0
        for block in blocks:
            enter, exit = block["enter"], block["exit"]
            if enter["t"] <= previous_end or exit["t"] - (enter["t"] + enter["takes"]) < 4:
                raise ValueError(f"Overlapping or short reading at {block['id']}")
            previous_end = exit["t"] + exit["takes"]
    return words, planes
