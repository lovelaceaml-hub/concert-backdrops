"""Write Song 1's plan data for the Concert Planner: project-docs/concert-bible/songs/s01-plan.json.

Numbers only from the measured music sync (no lyric text; the recording is a brass ensemble with no singing,
so there are no sung lines). Plain language for Anthony.

    python tools/s01_space/plan.py
"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from music_react_s01 import Music  # noqa: E402

M = Music(os.path.join(ROOT, "tools/full_s01/sync/react_s01"))

SECTIONS = [  # id, name, level, music, picture, expression, camera
    ("intro", "Opening", 0, "Quiet opening, the first soft brass.",
     "The shared title card written in starlight, with its gold and pink hearts, over a dark red nebula.", "",
     "Slow push toward the card."),
    ("fanfare", "First brass", 1, "The brass enters and grows.",
     "The title dissolves into stars. Deep space opens: nebulae in the campaign colours, a single bright star kindles.",
     "", "Glides forward through the stars toward the bright star."),
    ("verse1", "Verse 1", 1, "The melody begins, steady and warm.",
     "Stars stream out of the sky and write the Greeting in starlight. Then they begin to gather into the stem and "
     "leaves of a great carnation of stars.", "Greeting", "Slow orbit as the stars gather."),
    ("bridge1", "Verse 1, second half", 1, "A softer, gentler phrase.",
     "More stars stream in along curving paths; the stem and leaves are complete.", "", "The orbit continues."),
    ("chorus1", "Chorus 1", 2, "The full ensemble lifts.",
     "Streams of stars pour in on the beat and build the flower's head, ring by ring of ruffled petals.", "",
     "Rises and circles the flower."),
    ("chorus1b", "Chorus 1, second half", 2, "Stronger and fuller.",
     "The head fills out; the nebulae brighten with the swells.", "", "Comes closer, still circling."),
    ("climax", "Climax", 3, "The biggest moment of the song.",
     "The carnation blooms in full and flashes bright; the Compliment is written in starlight above it.",
     "Compliment", "The biggest push in, landing on the climax."),
    ("quiet", "Quiet verse", 0, "The music drops to a hush.",
     "The flower dims and rests; the camera drifts into a violet nebula, where the Encouragement is written in "
     "starlight.", "Encouragement", "Slow drift away from the flower into the violet sky."),
    ("build", "Build", 2, "The music builds again.",
     "Every star in the sky pours into the carnation from all sides; it blazes.", "",
     "Pulls back and rises to see the whole flower."),
    ("theme", "Theme", 3, "The main theme, broad and warm.",
     "The theme words The Words of Mother's Love That Bring Peace are written in starlight beneath the glowing "
     "flower; the corner logo is shown.", "", "Slow, wide circling."),
    ("final", "Final chorus and ending", 2, "The last chorus and the final chord, then 15 seconds of calm.",
     "The flower's stars gather into a globe of light; the nine expression symbols circle it; it becomes the "
     "official emblem and the end card is written in starlight beneath it.", "",
     "A slow, gentle approach, nearly still for the end card."),
]


def main():
    secs = [s for s in M.sections]
    out_sections = []
    for (sid, name, level, music, picture, expr, cam), (a, b, _) in zip(SECTIONS, secs):
        out_sections.append(dict(id=sid, name=name, start=round(float(a), 2), end=round(float(b), 2), level=level,
                                 summary="Instrumental (brass ensemble); no singing in this recording.",
                                 music=music, picture=picture, expression=expr, camera=cam))
    out_sections.append(dict(id="hold", name="Calm hold", start=round(float(secs[-1][1]), 2), end=203.0, level=0,
                             summary="Silence after the music.", music="Silence.",
                             picture="The emblem and end card rest in the starry sky.", expression="",
                             camera="Almost still."))
    t = np.arange(0.0, 203.0, 0.5)
    loud = np.array([M.loud(x) for x in t])
    loud = loud / max(loud.max(), 1e-9)
    plan = dict(
        song=dict(num=1, title="All You Stars of Zion", duration=203.0, bpm=round(float(M.tempo) if hasattr(M, "tempo")
                                                                                 else 75.0, 1), key=""),
        idea=("Deep space in real 3D: stars stream together on the music into a great carnation constellation, the "
              "campaign's flower, and the kind words are written in starlight, until its light becomes the Earth and "
              "the emblem."),
        sections=out_sections,
        loudness=[[round(float(a), 1), round(float(b), 3)] for a, b in zip(t, loud)],
        downbeats=[round(float(x), 3) for x in M.downbeats],
        big_moments=[
            dict(t=0.8, what="Title card written in starlight"),
            dict(t=16.2, what="The first bright star kindles"),
            dict(t=26.2, what="Greeting written in starlight"),
            dict(t=62.0, what="Chorus: stars pour in to build the flower's head"),
            dict(t=101.94, what="Climax: the carnation blooms in full; Compliment"),
            dict(t=120.58, what="Quiet: Encouragement in the violet nebula"),
            dict(t=131.94, what="Build: every star pours into the flower"),
            dict(t=151.98, what="Theme words in starlight"),
            dict(t=173.32, what="The globe of light; the nine symbols circle it"),
            dict(t=181.43, what="The emblem is whole; end card"),
        ],
        lyric_lines=[],
        direction=[
            "Real 3D in Blender (Cycles): stars, nebulae, depth of field, a moving camera.",
            "Deep space only: no homes, streets or towns.",
            "Signature motion: stars streaming together into shapes.",
            "Three expressions written in starlight: Greeting, Compliment, Encouragement.",
            "Shared bookends: title card, corner logo, Earth-to-emblem ending, night end card.",
            "1080p60 preview first; 4K only after approval.",
        ],
        questions=[
            dict(id="q1", section="chorus1",
                 q="Should the carnation stay pink and coral, or take on all nine campaign colours as it blooms?",
                 options=["Pink and coral (Recommended)", "All nine colours at the climax", "Cream and gold"]),
        ],
    )
    path = os.path.join(ROOT, "project-docs/concert-bible/songs/s01-plan.json")
    with open(path, "w") as f:
        json.dump(plan, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("wrote", path, len(out_sections), "sections")


if __name__ == "__main__":
    main()
