"""Song 06, Heavenly Mother Tells Us to Be Grains: only the shared bookends (2026-12-02).

The film itself is real 3D in Blender (tools/s06_blender/grain.py, the golden grain field). This engine song renders
just the shared title card (0 to 9.5 s) and the shared Earth-to-emblem ending with the pastel end card (from 132.3 s)
from Song 1's module (engine/concert_bookends.py) over the morning land, for the cloud job to cross-fade onto the 3D
film. No houses or words of its own: the end card's lettering gets the paint slots it needs.
"""
from songs.s06_village import *  # noqa: F401,F403
from songs.s06_village import BK, Land, TOTAL, P3D as _P3D  # noqa: E402,F401


def _setup(scene):
    scene.add("land", Land(), reflect=False, depth_of_field=False)
    BK.add_to(scene)
    for name, e in list(scene._entries.items()):
        if name.startswith("bookend"):
            e.reflect = False


P3D = dict(_P3D, setup=_setup)

# the grain field film's sections (for cues.csv and cues.py; times in seconds of the recording)
SECTIONS = [(0.0, "title"), (9.0, "the golden field"), (18.0, "the grains let go"), (26.68, "sprouting"),
            (35.86, "growing"), (44.7, "concession"), (53.16, "refrain 1"), (69.3, "interlude"),
            (80.6, "consideration"), (88.7, "respect"), (97.72, "the field from above"), (104.88, "fragrance"),
            (115.32, "refrain 2"), (127.02, "ending"), (134.847, "hold")]
