"""Song 6: the Concert Planner's plan data (project-docs/concert-bible/songs/s06-plan.json).

Numbers come from the music sync (engine/songs/s06_music.json); sung-line times (times only, never the words) from the
Music sync's words.json in Drive, passed as an argument; the musical key from the recording. Plain language for Anthony.
Run from the repository root: python tools/s06_rich/make_plan.py <recording.wav> <words.json> <out.json>
"""
import json
import sys

import numpy as np

SONG_LEN = 134.847


def key_of(wav, old=None):
    try:
        import librosa
    except ImportError:                      # no audio library here: keep the key from the earlier plan
        return json.load(open(old))["song"]["key"]
    y, sr = librosa.load(wav, sr=22050, mono=True)
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr).mean(axis=1)
    major = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    minor = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    names = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
    best = max(((np.corrcoef(np.roll(p, k), chroma)[0, 1], names[k] + (" major" if m == 0 else " minor"))
                for m, p in enumerate((major, minor)) for k in range(12)))
    return best[1]


def lines_of(words_path, gap=0.9):
    w = json.load(open(words_path))["words"]
    out, cur = [], None
    for x in w:
        s, e = float(x["start"]), float(x["end"])
        if cur and s - cur[1] <= gap:
            cur[1] = e
        else:
            if cur:
                out.append(cur)
            cur = [s, e]
    if cur:
        out.append(cur)
    return [dict(start=round(a, 2), end=round(b, 2)) for a, b in out if b - a > 0.6]


S = [  # id, name, start, end, level, summary, music, picture, expression, camera
    ("title", "Title card", 0.0, 9.0, 0,
     "The song opens; no singing yet.",
     "Soft instrumental opening.",
     "The shared title card, then it dissolves into a golden grain field at sunrise.", "",
     "Gliding low over the tops of the wheat."),
    ("field", "The golden field", 9.0, 18.0, 0,
     "Still the introduction; the song is about to begin.",
     "Quiet, warm, building gently toward the first sung line.",
     "Wind waves roll across the golden field; the camera comes down to one ripe, heavy head of grain.", "",
     "A glide over the field, then down to the ripe head."),
    ("grains", "The grains let go", 18.0, 26.68, 1,
     "Heavenly Mother asks her children to be like grains that give themselves.",
     "The voice enters; a steady pulse begins.",
     "On the first sung line the ripe head lets its grains go, one on each beat; they tumble down to the dark soil.",
     "", "Close, following the grains down to the soil."),
    ("sprout", "Sprouting", 26.68, 35.86, 1,
     "Love one another.",
     "Verse continues, warm and steady.",
     "Each grain sprouts on a beat: a green shoot pushes up and unfolds its first leaves.", "",
     "Very close to the soil, a slow turn around the shoots."),
    ("grow", "Growing", 35.86, 44.7, 1,
     "Mother's word reaches a world that needs light.",
     "The verse lifts a little.",
     "The shoots grow tall among the wheat and form buds.", "", "Rising with the shoots."),
    ("concession", "Concession: the wheat makes way", 44.7, 53.16, 2,
     "The world grows bright; building into the refrain.",
     "Build into the first refrain.",
     "The tall wheat around the young shoots bows aside to let the morning sun reach them. 'Please, after you.' "
     "in lit letters in Concession blue.", "Concession", "A slow drift around the shoots."),
    ("refrain1", "Refrain 1: the field blooms", 53.16, 69.3, 3,
     "We are God's children, shining for everyone.",
     "Full refrain; the loudest bar is about 1:04.",
     "The buds open into carnations, and a wave of carnations blooms out across the whole golden field with the "
     "wind; the sun swells on the loudest bar.", "", "Rising high and wide over the field."),
    ("interlude", "Interlude", 69.3, 80.6, 0,
     "Instrumental break.",
     "Softer; a breath between verses.",
     "The wind rolls through gold and coral; petals and chaff on the air.", "",
     "A slow drift over the field, then down."),
    ("consideration", "Consideration: the bowed stalk", 80.6, 88.7, 1,
     "Verse 2: giving yourself again.",
     "Verse 2 begins quietly.",
     "One stalk bowed low under its heavy head; the stalks beside it lean in under it and lift it. 'Can I give you "
     "a hand with anything?' in Consideration pink.", "Consideration", "Close, a slow push to the bowed stalk."),
    ("respect", "Respect: the listening clearing", 88.7, 97.72, 1,
     "Forgiving one another.",
     "The quietest, most tender part of verse 2.",
     "In a quiet clearing seven carnations stand in a ring with a greeting above each in its own language; on each "
     "beat one lifts its face to the light and the others turn toward it and listen. 'I'd love to hear more about "
     "your thoughts.' in Respect's colour.", "Respect", "A slow arc around the clearing."),
    ("rise", "The field from above", 97.72, 104.88, 2,
     "Mother's word brings life to dry places.",
     "The verse builds again.",
     "A long rise over the field, gold now patterned with carnations, wind waves rolling across it.", "",
     "A long rise."),
    ("fragrance", "Fragrance", 104.88, 115.32, 2,
     "The scent of her love spreads.",
     "Building toward the last refrain.",
     "The bloom reaches the far edges of the field; petals carry the fragrance on the wind.", "",
     "High, continuing the rise."),
    ("refrain2", "Refrain 2", 115.32, 127.02, 3,
     "We are God's children, carrying this love to the world.",
     "Final refrain, the fullest part of the song.",
     "Light rises from across the field in a slow spiral toward the sky; kind words in many languages float up "
     "(Thank you, Korean, Gracias, Merci, Japanese, Cheer up).", "", "High, turning with the rising spiral."),
    ("ending", "Ending", 127.02, SONG_LEN, 2,
     "The last line and the last note.",
     "The peak at 2:07, then the music resolves.",
     "The gathered light forms the Earth in the sky and the emblem's two hearts close around it; at 2:12 it "
     "cross-fades into the shared ending and the pastel end card settles as the last note ends.", "",
     "A slow rise to the emblem in the sky."),
    ("hold", "Calm hold", SONG_LEN, SONG_LEN + 15.0, 0,
     "Silence after the song.",
     "No music (15 s).",
     "The shared end card.", "", "Still."),
]


def main(wav, words, out):
    m = json.load(open("engine/songs/s06_music.json"))
    rate = m["rate"]
    loud = np.asarray(m["env"]["swell"])
    t = np.arange(len(loud)) / rate
    ts = np.arange(0.0, SONG_LEN, 0.5)
    lv = np.interp(ts, t, loud)
    plan = dict(
        song=dict(num=6, title="Heavenly Mother Tells Us to Be Grains", duration=SONG_LEN,
                  bpm=round(float(m["tempo_bpm"]), 1), key=key_of(wav, out)),
        build=("Real 3D in Blender (Cycles): a golden wheat field of modelled stalks bent by rolling wind waves, "
               "grains, shoots and carnations, real morning sunlight, depth of field, drifting petals and chaff, a "
               "camera always moving; rendered 1080p60 in the cloud. Shared title card and ending from Song 1's "
               "module."),
        stills=["project-docs/concert-bible/songs/s06/still-1.jpg", "project-docs/concert-bible/songs/s06/still-2.jpg",
                "project-docs/concert-bible/songs/s06/still-3.jpg"],
        idea=("A golden grain field in the morning, seen big and close: a ripe head gives its grains away, they fall "
              "to the soil, sprout and grow into carnations, and the bloom rolls out across the whole field with the "
              "wind; the three expressions are the kind words the field lives by"),
        sections=[dict(id=i, name=n, start=round(a, 2), end=round(b, 2), level=lev, summary=s, music=mu, picture=p,
                       expression=e, camera=c) for i, n, a, b, lev, s, mu, p, e, c in S],
        loudness=[[round(float(a), 1), round(float(b), 3)] for a, b in zip(ts, lv)],
        downbeats=[round(float(x), 2) for x in m["downbeats"]],
        big_moments=[
            dict(t=21.46, what="First sung line: the ripe head lets its grains go, one on each beat."),
            dict(t=44.84, what="Concession: the wheat bows aside for the young shoots, 'Please, after you.'"),
            dict(t=53.16, what="Refrain 1: the buds open into carnations and the bloom rolls out over the field."),
            dict(t=64.8, what="Loudest bar of refrain 1: the sun swells over the whole field."),
            dict(t=82.62, what="Consideration: the bowed stalk is lifted by the stalks beside it."),
            dict(t=90.94, what="Respect: the ring of carnations listens, one at a time."),
            dict(t=127.02, what="The peak: the light gathers into the Earth and the emblem."),
        ],
        # the sung-word timing misses the first two lines (18 to 28.8 s); their times come from the earlier
        # alignment with the sung guide (first sung note 18.0 s, second line from about 22.6 s)
        lyric_lines=[dict(start=18.0, end=22.4), dict(start=22.6, end=28.4)] + lines_of(words),
        direction=[
            "Song 6's own world (bible section 0, nine different worlds): a golden grain field in the morning; no "
            "homes, streets or villages. The journey to the whole world is only in the shared ending.",
            "Signature motion: wind waves rolling across the field. Warm morning light, carnations, petals.",
            "Concession, Consideration and Respect appear where the story calls for them as lit letters inside the 3D "
            "scene, in their colours.",
            "No people; the camera always moves; the music as a whole drives the picture.",
            "Shared title card, corner logo, Earth-to-emblem ending and pastel end card.",
        ],
        questions=[
            dict(id="q1", section="refrain2",
                 q="In the last refrain, should the three words (Concession, Consideration, Respect) come back on "
                   "screen, or only the kind words in many languages?",
                 options=["Only kind words in many languages (Recommended)", "All three words return briefly",
                          "One combined line with all three"]),
            dict(id="q2", section="refrain1",
                 q="How should the carnations fill the field in refrain 1?",
                 options=["Scattered through the gold, so the field stays golden (Recommended)",
                          "Thick drifts of carnations", "Carnations only along the wind waves"]),
        ],
    )
    json.dump(plan, open(out, "w"), ensure_ascii=False, indent=1)
    print(plan["song"], len(plan["lyric_lines"]), "lines")


if __name__ == "__main__":
    main(*sys.argv[1:4])
