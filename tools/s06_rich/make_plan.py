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
     "The shared title card gathers from sparkles over a soft dawn, then dissolves into a warm cream morning over a "
     "hillside village.", "", "From the sky, gently down toward the village."),
    ("home", "The first home", 9.0, 18.0, 0,
     "Still the introduction; the song is about to begin.",
     "Quiet, warm, building gently toward the first sung line.",
     "One small home with a warm window and a carnation on the sill; a 'Good morning' speech bubble. The rest of the "
     "village is still quiet.", "", "A slow push in to the first home's window."),
    ("seeds", "The seeds", 18.0, 26.68, 1,
     "Heavenly Mother asks her children to be like grains that give themselves.",
     "The voice enters; a steady pulse begins.",
     "On the first sung line the carnation lets its seeds of light go, one on each beat; they drift to the "
     "neighbours' doors, which warm and bloom ring by ring.", "", "Follows the seeds from the sill toward the neighbours."),
    ("words", "Kind words", 26.68, 35.86, 1,
     "Love one another.",
     "Verse continues, warm and steady.",
     "Kind words rise from the windows as lit 3D letters in many languages (Thank you, Korean, Spanish, Japanese, "
     "French), petals and leaves in the air.", "", "A slow glide up over the roofs."),
    ("lanes", "The lanes", 35.86, 44.7, 1,
     "Mother's word reaches a world that needs light.",
     "The verse lifts a little.",
     "The seeds drift down into the lower lanes, still quiet in the morning mist.", "",
     "Down toward the lower lane and the bridge."),
    ("concession", "Concession at the bridge", 44.7, 53.16, 2,
     "The world grows bright; building into the refrain.",
     "Build into the first refrain.",
     "Two streams of morning light meet at a narrow stone bridge; the coral one waits and the blue one goes first. "
     "'Please, after you.' stands in lit letters above the bridge in Concession blue.", "Concession",
     "A slow sideways drift at the bridge."),
    ("refrain1", "Refrain 1", 53.16, 69.3, 3,
     "We are God's children, shining for everyone.",
     "Full refrain; the loudest bar is about 1:04.",
     "The love reaches the whole village ring by ring: windows warm, carnations open, kind words rise from every "
     "street; the sun washes the valley on the loudest bar.", "", "A wide rising arc over the village."),
    ("interlude", "Interlude", 69.3, 80.6, 0,
     "Instrumental break.",
     "Softer; a breath between verses.",
     "A gentle breeze of petals over the village.", "", "A slow drift toward the blossom tree."),
    ("consideration", "Consideration at the blossom tree", 80.6, 88.7, 1,
     "Verse 2: giving yourself again.",
     "Verse 2 begins quietly.",
     "At the old blossom tree one branch is bowed under its load; the branches beside it lean in and lift it, and it "
     "opens in bloom. 'Can I give you a hand with anything?' in Consideration pink.", "Consideration",
     "A slow push to the bowed branch."),
    ("respect", "Respect in the orchard", 88.7, 97.72, 1,
     "Forgiving one another.",
     "The quietest, most tender part of verse 2.",
     "In the orchard meadow greetings in many languages stand in a ring of lit letters; on each beat one glows while "
     "the others turn toward it. 'I'd love to hear more about your thoughts.' in Respect's colour above the ring.",
     "Respect", "A slow orbit inside the orchard meadow."),
    ("valley", "The valley", 97.72, 104.88, 2,
     "Mother's word brings life to dry places.",
     "The verse builds again.",
     "The love flows out over the fields to the far villages of the valley; more windows warm.", "",
     "A long rise out over the valley."),
    ("fragrance", "Fragrance", 104.88, 115.32, 2,
     "The scent of her love spreads.",
     "Building toward the last refrain.",
     "Petals and leaves carry the fragrance across the valley; carnations along the roads.", "",
     "Continues the rise over the valley."),
    ("refrain2", "Refrain 2", 115.32, 127.02, 3,
     "We are God's children, carrying this love to the world.",
     "Final refrain, the fullest part of the song.",
     "Light rises from every home in a slow spiral toward the sky; kind words in more languages (Cheer up, Merci, "
     "Danke, Korean, Obrigado, Thank you).", "", "High, turning with the rising spiral."),
    ("ending", "Ending", 127.02, SONG_LEN, 2,
     "The last line and the last note.",
     "The peak at 2:07, then the music resolves.",
     "The gathered light forms the Earth in the sky and the emblem's two hearts close around it in 3D; at 2:12 it "
     "cross-fades into the shared ending and the pastel end card settles as the last note ends.", "",
     "A slow rise to the emblem in the sky."),
    ("hold", "Calm hold", SONG_LEN, SONG_LEN + 15.0, 0,
     "Silence after the song.",
     "No music (15 s).",
     "The end card over the peaceful morning valley, petals drifting.", "", "A very slow drift."),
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
        build=("Real 3D in Blender (Cycles): modelled cottages, carnations, blossom trees and a stone bridge, real "
               "sunlight and materials, depth of field, drifting petals and light, a camera always moving through one "
               "continuous village; rendered 1080p60 in the cloud. Shared title card and ending from Song 1's module."),
        stills=["project-docs/concert-bible/songs/s06/still-1.jpg", "project-docs/concert-bible/songs/s06/still-2.jpg",
                "project-docs/concert-bible/songs/s06/still-3.jpg"],
        idea=("On a warm morning a mother's love begins in one small home and, like a grain that gives itself away, "
              "spreads door to door to the whole village, the valley and the world: wherever it reaches, carnations "
              "bloom, windows warm, kind words pass between homes in many languages, and peace settles."),
        sections=[dict(id=i, name=n, start=round(a, 2), end=round(b, 2), level=lev, summary=s, music=mu, picture=p,
                       expression=e, camera=c) for i, n, a, b, lev, s, mu, p, e, c in S],
        loudness=[[round(float(a), 1), round(float(b), 3)] for a, b in zip(ts, lv)],
        downbeats=[round(float(x), 2) for x in m["downbeats"]],
        big_moments=[
            dict(t=21.46, what="First sung line: the carnation gives its seeds away, one on each beat."),
            dict(t=44.84, what="Concession at the bridge: 'Please, after you.'"),
            dict(t=64.8, what="Loudest bar of refrain 1: the sun washes the whole village in light."),
            dict(t=82.62, what="Consideration: the bowed branch is lifted by its neighbours."),
            dict(t=90.94, what="Respect: the kind words form a ring and listen in turn."),
            dict(t=127.02, what="The peak: every home glows and the light rises into the Earth and the emblem."),
        ],
        # the sung-word timing misses the first two lines (18 to 28.8 s); their times come from the earlier
        # alignment with the sung guide (first sung note 18.0 s, second line from about 22.6 s)
        lyric_lines=[dict(start=18.0, end=22.4), dict(start=22.6, end=28.4)] + lines_of(words),
        direction=[
            "Reflects the Mother's Love and Peace campaign: love spreading from one home to the world.",
            "Warm cream morning, carnations, blossoms and leaves, kind words in many languages.",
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
            dict(id="q2", section="words",
                 q="Which languages should the speech bubbles use?",
                 options=["A mix of English, Korean, Spanish, Japanese and a few more (Recommended)",
                          "English and Korean only", "Many languages, one per bubble, never repeated"]),
        ],
    )
    json.dump(plan, open(out, "w"), ensure_ascii=False, indent=1)
    print(plan["song"], len(plan["lyric_lines"]), "lines")


if __name__ == "__main__":
    main(*sys.argv[1:4])
