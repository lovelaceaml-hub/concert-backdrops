"""Regenerate the Song 5 preset from the measured concert recording's cue times."""

import math
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
# Measured from the catalogued concert recording. The runtime needs no private audio or sync data.
RECORDING_SECONDS = 153.088
FIRST, QUIET, REPLY, LOW, BUILD, SECOND, BREATH, FINAL = (
    48.92, 59.58, 68.92, 89.94, 101.44, 118.92, 131.44, 138.94
)
MUSIC_END = round(RECORDING_SECONDS)
HOLD = 15
END = MUSIC_END + HOLD


def camera(t, pos, look, fov, focus, blur, exposure, roll=0):
    return dict(t=t, pos=pos, look=look, fov=fov, focus=focus, blur=blur,
                exposure=exposure*1.20, roll=roll)


def look(t, level, warm, crowd, mist, pastel=0, prism=0, gates=None):
    return dict(t=t, level=.35+.83*level, warm=max(.54,warm), crowd=crowd, mist=mist, pastel=pastel,
                prism=prism, gates=.15+.38*warm+.37*prism if gates is None else gates,
                sun_az=.26-.15*prism, sun_el=.135+.075*warm)


def expression(name, hue, hero, quote, meaning, timing, size=106):
    """A headline, one saying, a wordless answer, then its meaning on a fresh horizon."""
    start, phrase_fade, meaning_start, meaning_fade = timing
    parts = [
        dict(kind="name", start=start-.19, arrive=.60, fade=phrase_fade+.04, leave=.27,
             lines=[name.upper()],font="sans-medium",size=34,tracking=.28,y=-88,style="etch"),
        dict(kind="phrase", start=start, arrive=.94, fade=phrase_fade, leave=.42,
             lines=[quote],font="serif-bold-italic",size=size,tracking=0,y=0,style="horizon"),
        dict(kind="meaning",start=meaning_start,arrive=.83,fade=meaning_fade,leave=.36,
             lines=meaning,font="serif",size=71,tracking=0,y=14,style="answer")
    ]
    return dict(name=name,colour=hue,hero=hero,at=[960,265],start=round(start-.19,2),
                end=round(meaning_fade+.36,2),parts=parts)


def passage(name,colour,start,end,lines,closing=False):
    return dict(name=name,colour=colour,at=[960,290],start=start,end=end,closing=closing,parts=[
        dict(kind="passage",start=start,arrive=.62,fade=round(end-.33,2),leave=.33,
             lines=lines,font="serif",size=69 if closing else 63,tracking=0,
             y=0,style="answer")
    ])


def verify_reading(cues):
    """Each complete thought is a separate picture and survives 240 full native frames."""
    last_end=0.
    for cue in sorted(cues,key=lambda q:q["start"]):
        for part in cue["parts"]:
            if part["kind"]=="name":
                continue
            start=part["start"];formed=math.ceil((start+part["arrive"])*60-1e-6)
            ending=math.ceil(part["fade"]*60-1e-6)
            if start<last_end-1e-6 or ending-formed<240 or len(part["lines"])>2:
                raise ValueError(f"Unreadable or overlapping {cue['name']}: {part['lines']}")
            last_end=part["fade"]+part["leave"]


def main(out):
    stars = json.loads((HERE.parent / "presets/stars.json").read_text())
    shared = {spec["id"]: spec for spec in stars["words"]}
    opening = shared["concert"]
    opening.update(at=[960, 214], grow=0., shadow=.68)
    title = shared["title"]
    title.update(at=[960, 368], grow=0., shadow=.72)
    title["lines"] = [dict(text="God Bless You!", font="serif-bold", size=129, colour="cream"),
                      title["lines"][-1]]
    title["exit"].update(t=16.04,takes=1.36)
    words = [opening, title]
    expressions = [
        expression("Greeting",0,0,"How are you?",["The first phrase to peace."],
                   (18.93,24.37,25.90,30.91),size=112),
        expression("Encouragement",6,2,"I'll pray (or root) for you. Everything will go well.",
                   ["Offer sincere support and encouragement"],(47.78,53.18,54.55,59.62),size=79),
        expression("Consideration",7,6,"Can I give you a hand with anything?",
                   ["Consideration begins with paying attention","to those around you"],
                   (78.82,84.04,85.65,90.56),size=97),
        expression("Compliment",8,9,"You’re amazing. You’re doing great!",
                   ["Warm compliments bring happiness to both sides"],(113.03,118.46,119.91,124.90),size=100),
    ]
    passages = [
        passage("Greeting",0,31.56,36.76,
                ["The neighbor you meet in the elevator,","the friend you pass in the hallway,"]),
        passage("Greeting",0,37.00,42.18,
                ["the grateful people who take care of","and protect the neighborhood…"]),
        passage("Greeting",0,42.40,47.53,
                ["Greet those you see every day or pass","by casually with a hearfelt hello."]),
        passage("Encouragement",6,60.15,65.44,
                ["Knowing that there are people who support and cheer me on","gives me strength in any situation."]),
        passage("Encouragement",6,65.74,70.96,
                ["Please send your heartfelt support and encouragement"]),
        passage("Encouragement",6,71.15,76.35,
                ["to those who are going through a difficult situation."]),
        passage("Consideration",7,91.16,96.36,
                ["Offer a hand to an older adult carrying something heavy,"]),
        passage("Consideration",7,96.61,101.84,
                ["a coworker struggling with a heavy workload,"]),
        passage("Consideration",7,102.04,107.21,
                ["or a neighbor going through a difficult time."]),
        passage("Consideration",7,107.43,112.70,
                ["Sometimes the smallest act of kindness","becomes someone’s greatest encouragement."]),
        passage("Compliment",8,125.40,130.59,
                ["Affirm others’ efforts and growth with heartfelt praise."]),
        passage("Compliment",8,130.82,136.04,
                ["Sometimes one kind word is enough to warm two hearts at once."]),
        passage("Campaign closing",4,141.20,146.43,
                ["Today, achieve peace through","the ‘Words of Mother's Love.'"],closing=True),
    ]
    verify_reading(expressions+passages)
    # Each third still carries its corner emblem. The sayings get their own screen.
    for i,(start,end) in enumerate([(13.9,16.5),(73.8,77.4),(137.0,139.8)],1):
        block=shared[f"corner{i}a"]
        block["enter"]["t"],block["exit"]["t"]=start,end
        words.append(block)
    card = shared["card"]
    card["grow"] = 0.
    card["enter"]["t"], card["enter"]["takes"] = 149.5, 2.8
    for row in card["lines"]:
        row["colour"]="gold" if row.get("rule") or row.get("text")=="HEALING CONCERT" else "cream"
    words.append(card)

    # These are strong downbeats in the concert recording. Lens changes happen at the edits.
    shots = [
        [camera(0, [-2.95, 1.48, 8.50], [.66, 1.31, 2.70], 42, 5.85, 3.8, .88, -.48),
         camera(4, [-2.48, 1.66, 7.94], [.58, 1.34, 1.66], 43, 5.5, 3.15, .90, -.28),
         camera(8, [-1.95, 1.44, 7.49], [.12, 1.41, .22], 43, 5.6, 3.0, .89, .1),
         camera(13.91, [-1.42, 1.66, 6.81], [.70, 1.58, -2.8], 42, 7.6, 2.1, .97, .46)],
        [camera(13.92, [-3.6, 1.98, 6.0], [.8, 2.86, -12.5], 38, 17, 1.6, .92, -.6),
         camera(20, [-2.65, 1.72, 3.6], [1.2, 1.87, -15.8], 38, 8.3, 1.3, .91, -.25),
         camera(27, [-2.34, 1.81, .88], [1.8, 1.62, -15.9], 38, 6.35, 1.28, .93, .34),
         camera(33.91, [-1.5, 3.27, -.8], [1.44, 5.1, -19.0], 38, 18, 1.0, .93, 0)],
        [camera(33.92, [-5.2, 1.93, -1.7], [-.2, 2.65, -16.9], 33, 13, 2.2, .91, -.75),
         camera(39, [-4.2, 2.32, -4.2], [.50, 3.2, -22], 35, 17.0, 1.8, .96, -.48),
         camera(43.91, [-2.7, 3.22, -6.1], [1.2, 5.0, -28], 36, 19, 1.45, 1.0, 0)],
        [camera(43.92, [-3.7, 3.68, -5.0], [.2, 4.4, -27], 43, 24, 1.15, .97, -1.1),
         camera(47.53, [2.60, 11.0, -11.30], [2.10, 7.1, -39.00], 51, 36, .72, 1.05, .72),
         camera(54.06, [2.82, 11.16, -11.73], [2.22, 7.15, -39.20], 51, 36, .72, 1.03, .69),
         camera(55.43, [4.65, 12.4, -14.50], [3.45, 7.1, -42.00], 48, 28, .95, .89, .3),
         camera(QUIET-4, [4.68, 12.43, -14.58], [3.45, 7.1, -42.0], 48, 28, 1.0, .86, .24),
         camera(QUIET+4, [4.71, 12.42, -14.7], [3.44, 7.09, -42.1], 48, 28, 1.0, .86, .24),
         camera(REPLY, [3.0, 10.3, -17.7], [2.25, 6.8, -44.1], 45, 27, .96, .96, -.15),
         camera(73.91, [2.2, 8.0, -19.9], [1.9, 5.9, -44.2], 44, 25, 1.1, .96, -.4)],
        [camera(73.92, [-.95, 2.34, -20.95], [.8, 1.43, -24.34], 38, 3.64, 2.7, .99, -.72),
         camera(79, [-.53, 2.45, -21.45], [1.36, 1.74, -25.05], 39, 3.46, 2.27, .96, -.38),
         camera(84, [.47, 1.74, -24.2], [4.56, 1.87, -43.3], 42, 8.5, 1.25, .94),
         camera(LOW, [.92, 1.86, -24.52], [4.2, 1.68, -44.0], 39, 7.9, 1.22, .90, .3),
         camera(95, [1.32, 2.39, -25.2], [4.08, 1.59, -45.8], 40, 8.2, 1.2, .94, .3),
         camera(101.43, [-.8, 4.05, -26.1], [1.71, 4.95, -49], 39, 21, 1.18, .99)],
        [camera(101.44, [-6.0, 4.3, -25.4], [.35, 5.0, -50], 39, 24, 1.14, .99, -.6),
         camera(110, [-5.8, 7.1, -30.2], [1.9, 7.8, -57], 40, 26, 1.06, 1.03, -.7),
         camera(112.62, [-4.4, 9.9, -35.8], [2.0, 9.15, -62], 44, 28, .88, 1.08, -.4),
         camera(114.47, [-.55, 16.6, -41.4], [2.1, 9.1, -69], 52, 36, .65, 1.09, .62),
         camera(122.56, [-.29, 16.77, -41.83], [2.19, 9.19, -69.4], 52, 36, .65, 1.09, .60),
         camera(123.91, [1.8, 17.7, -43.8], [1.95, 10.6, -78], 49, 34, .70, 1.05, .4)],
        [camera(123.92, [2.1, 8.6, -39.7], [.85, 7.4, -70.5], 43, 27, 1.12, .98, .25),
         camera(BREATH, [1.48, 8.66, -42.0], [.60, 8.27, -74], 42, 30, 1.0, .91, 0),
         camera(135, [1.15, 9.29, -43.25], [.5, 9.61, -76.6], 43, 31, .89, 1.04, -.2),
         camera(FINAL, [-2.5, 14.7, -47.8], [.1, 13.3, -82.0], 51, 35, .70, 1.11, -.85),
         camera(143.85, [-5.05, 22.0, -53.9], [.2, 16.3, -90.0], 53, 39, .68, 1.13, -.75),
         camera(148, [-2.7, 20.7, -58.4], [.4, 15.3, -91.0], 48, 35, .75, 1.0, -.2),
         camera(MUSIC_END, [-1.25, 19.82, -60.0], [0, 15.1, -91.5], 46, 36, .77, .98, 0),
         camera(END, [-.85, 19.36, -60.68], [0, 14.7, -92.0], 46, 36, .77, .98, 0)],
    ]
    path = [key for shot in shots for key in shot]
    cuts = [sum(len(shot) for shot in shots[:i]) for i in range(len(shots))]
    lighting = [
        look(0, .83, .45, .005, .74, gates=.60), look(11, .84, .46, .009, .65, gates=.63),
        look(21, .62, .44, .07, .49), look(33, .68, .53, .22, .51),
        look(40, .70, .49, .29, .53), look(FIRST - 3.8, 1.12, .77, .62, .44, prism=.24),
        look(FIRST + 1.4, 1.26, .89, .55, .54, prism=.57, gates=.96),
        look(54, .43, .46, .17, .71), look(QUIET - 3.9, .47, .54, .055, .39, gates=.29),
        look(QUIET + 4.0, .48, .54, .05, .41, gates=.31), look(REPLY, .79, .61, .40, .48, prism=.18),
        look(74, .67, .54, .3, .59), look(82, .53, .33, .14, .73),
        look(LOW, .48, .52, .08, .46), look(95, .49, .54, .10, .51),
        look(BUILD, .65, .52, .31, .62, prism=.15), look(110, .92, .67, .56, .49, prism=.25),
        look(SECOND+1.1, 1.36, .92, .68, .53, prism=.78, gates=.98),
        look(123, 1.04, .72, .55, .45, prism=.39), look(BREATH, .63, .43, .20, .70, prism=.12),
        look(135, .96, .67, .47, .51, prism=.36), look(FINAL, 1.54, .99, .86, .50, prism=1, gates=1),
        look(143, 1.65, 1, 1, .51, .08, 1, gates=1), look(147.1, 1.17, .76, .48, .31, .57, .56),
        look(151.9, 1.03, .66, .16, .44, .76, .15), look(END, 1.02, .60, .17, .44, .79, .14),
    ]
    # Heads of answering bubbles, in world coordinates, placed on measured musical cues.
    heroes = [
        [14, 36.5, 5.4, 2.10, -14.0, 1.31, 0],
        [25.2, 37, 7.9, 1.6, -17.6, .84, 0],
        [36.42, 57, 7.8, 2.7, -23.5, 2.65, 6],
        [43.92, 57.5, 10.8, 2.5, -25.2, 1.03, 6],
        [54, 67.6, 9.6, 5.6, -30.5, 1.31, 6],
        [66.42, 79, 7.7, 1.7, -30.5, 1.02, 7],
        [75.5, 98, 10.0, 2.7, -44.3, 1.69, 7],
        [83.92, 101, 9.8, 1.0, -40.0, .85, 7],
        [99.0, 116, 8.9, 2.0, -42.2, 1.24, 7],
        [105.0, 126.2, 9.8, 4.9, -56.4, 3.58, 8],
        [114, 127.5, 13.5, 4.2, -60.1, 1.25, 8],
        [125.7, 139.0, 10.4, 5.7, -65.5, 2.62, 8],
        [135.25, 147.1, 9.1, 10.5, -80.0, 4.32, 4],
        [137.5, 148.0, -9.3, 11.3, -85.4, 3.12, 0],
    ]
    # Look first, lift the palm, wait for the reply. The second exchange answers an offer.
    people = [
        dict(kind="greeting", at=[13.92,33.92], marks=[[.56,-4.3,24,84],[1.84,-4.65,-24,-68]],
             attention=[20.25,23.10,29.4,33.1],
             gesture=[21.34,22.94,24.06,25.84], response=[24.04,25.72,27.56,30.10]),
        dict(kind="blessing", at=[43.92,73.92], marks=[[-1.98,-18.0,34,72],[-.75,-18.20,-25,-68]],
             attention=[44.1,46.9,55.7,63.0],
             gesture=[46.7,48.4,51.0,53.0], response=[49.7,51.55,54.0,56.3]),
        dict(kind="praise", at=[101.44,123.92], marks=[[-1.15,-49.3,27,77],[.16,-49.45,-20,-67]],
             attention=[105.,111.4,119.9,123.9],
             gesture=[111.6,113.8,116.82,118.77], response=[114.2,116.30,119.4,121.6]),
        dict(kind="offer", at=[73.92,101.44], marks=[[4.54,-31.65,27,86],[5.70,-32.12,-29,-67]],
             attention=[78.50,81.25,91.4,99.5],
             gesture=[80.25,81.89,84.85,87.70], response=[82.91,84.75,87.97,90.80]),
    ]
    cfg = dict(output=dict(size=[3840, 2160], fps=60, seconds=END, subframes=2, samples=2),
               grade=dict(glow=.105, glow_from=1.16, glow_spread=.90, vignette=.13, grain=.0027,
                          contrast=.18, saturation=1.080, tint=[1.025, 1, .985], peak=[1, .938, .811]),
               field=dict(seed=516, flowers=11000, grasses=17600, bubbles=820, dew=1080),
               shapes=dict(centre=[.1, 18.0, -88.7], count=1010, height=11.9,
                           gather_at=140.6, gather_takes=6.3, mark_at=146.9, mark_takes=2.4,
                           card_at=148.05, card_takes=4.35, card=[960, 386, 278]),
               accents=[[0, 32.1, 36.3], [2, 51.4, 55.5], [6, 93.0, 97.1],
                        [9, 119.4, 123.5], [11, 132.9, 137.6]],
               title_clearance=[1.93,19.6,23.6],
               camera=path, cuts=cuts, look=lighting, words=words,
               opening_light_release=[18.4,2.4],
               greeting_camera=[[21.24,21.24],[21.58,21.58],[24.65,26.74],
                                [31.15,27.19],[33.25,33.25],[33.58,33.58]],
               heart_reply=[85.24,87.74,6,7], expressions=expressions,
               passages=passages, heroes=heroes, people=people,
               gift=dict(show=[73.92,101.44], **{"pass":[84.68,85.40]}))
    out.write_text(json.dumps(cfg, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
