"""Regenerate the Song 5 preset from the measured concert recording's cue times."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
# Measured from the catalogued concert recording. The runtime needs no private audio or sync data.
RECORDING_SECONDS = 153.088
GREET, FIRST, QUIET, REPLY, LOW, BUILD, SECOND, BREATH, FINAL = (
    23.94, 48.92, 59.58, 68.92, 89.94, 101.44, 118.92, 131.44, 138.94
)
MUSIC_END = round(RECORDING_SECONDS)
HOLD = 15
END = MUSIC_END + HOLD


def camera(t, pos, look, fov, focus, blur, exposure, roll=0):
    return dict(t=t, pos=pos, look=look, fov=fov, focus=focus, blur=blur,
                exposure=exposure, roll=roll)


def look(t, level, warm, crowd, mist, pastel=0, prism=0):
    return dict(t=t, level=level, warm=warm, crowd=crowd, mist=mist,
                pastel=pastel, prism=prism)


def expression(name, start, phrase, at, lines, size, finish, style, exit_style):
    colour = name.lower()
    return [
        dict(id=colour, at=[at[0], at[1] + 13], enter=dict(style=style, t=start, takes=1.8),
             glint=colour, exit=dict(style="wipe", t=phrase - 1.0, takes=0.75),
             lines=[dict(text=name.upper(), font="sans-medium", size=31, track=0.42, colour=colour),
                    dict(rule=205, colour=colour, space=10)]),
        dict(id=colour + "_phrase", at=at, grains=7000, glint=colour,
             enter=dict(style=style, t=phrase, takes=2.1, far=72, swirl=73),
             exit=dict(style=exit_style, t=finish, takes=1.6),
             lines=[dict(text=line, font="serif-italic", size=size, colour="cream",
                         space=6) for line in lines]),
    ]


def main(out):
    stars = json.loads((HERE.parent / "presets/stars.json").read_text())
    shared = {spec["id"]: spec for spec in stars["words"]}
    opening = shared["concert"]
    opening["at"] = [607, 214]
    title = shared["title"]
    title["at"] = [607, 368]
    title["lines"] = [dict(text="God Bless You!", font="serif-bold", size=129, colour="cream"),
                      title["lines"][-1]]
    words = [opening, title]
    words += expression("Greeting", GREET, 28.92, [548, 425], ["How are you?"],
                        82, 34.5, "write", "wipe")
    words += expression("Encouragement", 39, 45.3, [506, 391],
                        ["I’ll pray (or root) for you.", "Everything will go well."],
                        83, 52.9, "gather", "leave")
    words += expression("Consideration", 80, 85.2, [527, 400],
                        ["Can I give you a hand", "with anything?"], 76, 93.6, "rise", "up")
    words += expression("Compliment", 109.1, 114.25, [505, 398],
                        ["You’re amazing.", "You’re doing great!"], 107, 125.0, "drop", "leave")
    for i, (start, end) in enumerate([(35.5, 38.3), (63.0, 68.5), (99.5, 105)], 1):
        for suffix, delay in [("a", 0), ("b", .3)]:
            block = shared[f"corner{i}{suffix}"]
            block["enter"]["t"] = start + delay
            block["exit"]["t"] = end
            if suffix == "b":
                block["lines"][0]["text"] = "God Bless You!"
            words.append(block)
    card = shared["card"]
    card["enter"]["t"], card["enter"]["takes"] = 149.5, 2.8
    words.append(card)

    # Each shot is a segment of the same eased path, through a clear corridor in the meadow.
    path = [
        camera(0, [-.9, 1.46, 10.5], [0.4, 2.05, -12], 37, 6.5, 1.27, .81),
        camera(10, [-.65, 1.63, 8.9], [.5, 2.42, -12], 38, 9, 1.0, .85),
        camera(21, [-.42, 1.76, 7.4], [.55, 2.68, -14], 38, 13, .7, .78),
        camera(33, [-.08, 2.14, 5.2], [1.0, 3.25, -15], 39, 14, .64, .86),
        camera(42, [-1.8, 2.88, 1.4], [.20, 4.6, -20], 41, 17, .59, .96, -.7),
        camera(FIRST - 4, [-2.1, 3.7, -.55], [1.2, 5.0, -25], 42, 19, .54, 1.02, -.5),
        camera(FIRST + 2, [2.0, 6.15, -8.0], [3.4, 5.1, -29], 45, 23, .51, 1.05, 1.0),
        camera(54, [2.7, 6.4, -9.0], [3.05, 5.22, -30], 43, 20, .57, .76),
        camera(QUIET-4, [2.82, 6.35, -9.15], [3.0, 5.14, -30], 42, 20, .82, .73),
        camera(QUIET+4, [2.84, 6.33, -9.25], [3.04, 5.15, -30], 42, 20, .82, .73),
        camera(REPLY, [2.65, 6.05, -12.3], [3.6, 4.9, -33], 42, 20, .62, .91, -.45),
        camera(74, [1.45, 5.22, -15.2], [2.15, 4.75, -35], 40, 18, .71, .85),
        camera(82, [.52, 4.44, -17.5], [1.22, 4.68, -37], 38, 18, .8, .77),
        camera(LOW, [.35, 4.35, -18.2], [1.24, 4.64, -37.3], 38, 18, .88, .72),
        camera(95, [.3, 4.32, -18.57], [1.2, 4.67, -37.5], 39, 18, .81, .75),
        camera(BUILD, [-.2, 4.8, -21.2], [1.4, 5.1, -44], 39, 20, .65, .86),
        camera(110, [-2.3, 6.12, -27.25], [.7, 6.4, -51], 39, 24, .62, .96, -.65),
        camera(SECOND, [-.5, 9.6, -36.4], [1.5, 6.55, -64], 44, 28, .49, 1.06, .55),
        camera(123, [1.1, 9.8, -39.9], [2, 6.9, -67], 43, 28, .51, .93),
        camera(BREATH, [1.5, 9.35, -42.0], [1.3, 7.3, -70], 42, 27, .57, .77),
        camera(135, [1.45, 9.65, -43.1], [.7, 8.4, -73], 43, 29, .55, .93),
        camera(FINAL, [-.9, 11.4, -47.45], [.15, 10.3, -77], 47, 32, .42, 1.09, -.9),
        camera(143.8, [-2.4, 13.35, -52.55], [.0, 10.9, -82], 48, 31, .43, 1.1, -.35),
        camera(148.1, [-.9, 13.8, -54.2], [0, 10.3, -85], 44, 30, .43, 1.01),
        camera(MUSIC_END, [-.2, 13.55, -55.2], [0, 10.0, -85], 42, 33, .43, 1.0),
        camera(END, [.25, 13.3, -55.9], [0, 9.9, -85.4], 42, 33, .47, .99),
    ]
    lighting = [
        look(0, .61, .25, .08, .76), look(11, .7, .30, .12, .67),
        look(21, .54, .24, .07, .75), look(33, .68, .42, .22, .65),
        look(40, .70, .49, .29, .53), look(FIRST - 3.8, 1.12, .77, .62, .44, prism=.24),
        look(FIRST + 1.4, 1.29, .83, .79, .41, prism=.45),
        look(54, .43, .46, .17, .71), look(QUIET - 3.9, .37, .19, .055, .92),
        look(QUIET + 4.0, .38, .19, .05, .91), look(REPLY, .79, .61, .40, .48, prism=.18),
        look(74, .67, .54, .3, .59), look(82, .53, .33, .14, .73),
        look(LOW, .40, .29, .08, .89), look(95, .46, .34, .10, .79),
        look(BUILD, .65, .52, .31, .62, prism=.15), look(110, .92, .67, .56, .49, prism=.25),
        look(SECOND+1.1, 1.34, .91, .86, .36, prism=.67),
        look(123, 1.04, .72, .55, .45, prism=.39), look(BREATH, .63, .43, .20, .70, prism=.12),
        look(135, .96, .67, .47, .51, prism=.36), look(FINAL, 1.54, .99, 1, .30, prism=1),
        look(143, 1.64, 1, 1, .23, .10, 1), look(147.1, 1.17, .76, .48, .31, .57, .56),
        look(151.9, 1.08, .56, .16, .62, 1, .15), look(END, 1.04, .54, .17, .64, 1, .14),
    ]
    # Heads of answering bubbles, in world coordinates, placed on measured musical cues.
    heroes = [
        [14, 36.5, 6.1, 1.4, -10.1, 1.32, 0],
        [21.42, 37, 7.5, .5, -13.8, .76, 0],
        [36.42, 57, 6.5, 2.0, -18.7, 1.72, 6],
        [43.92, 57.5, 10.8, 2.5, -25.2, 1.03, 6],
        [54, 67.6, 8.5, 2.3, -25.5, .86, 6],
        [66.42, 79, 7.7, 1.7, -30.5, 1.02, 7],
        [75.5, 98, 7.8, 1.6, -34.3, 1.57, 7],
        [83.92, 101, 9.8, 1.0, -40.0, .85, 7],
        [99.0, 116, 8.9, 2.0, -42.2, 1.24, 7],
        [105.0, 126.2, 8.2, 2.8, -50.4, 2.0, 8],
        [114, 127.5, 13.5, 4.2, -60.1, 1.25, 8],
        [125.7, 139.0, 8.9, 4.1, -64.4, 1.12, 8],
    ]
    cfg = dict(output=dict(size=[1920, 1080], fps=60, seconds=END, subframes=2),
               grade=dict(glow=.085, glow_from=.87, glow_spread=.72, vignette=.16, grain=.0025,
                          contrast=.08, saturation=1.035, tint=[1, 1, 1], peak=[1, .947, .847]),
               field=dict(seed=516, flowers=7750, grasses=12800, bubbles=510, dew=860),
               shapes=dict(centre=[0, 11.7, -83.7], count=760, height=8.0,
                           gather_at=139.6, gather_takes=6.9, mark_at=146.9, mark_takes=2.4,
                           card_at=148.05, card_takes=4.35, card=[960, 386, 278]),
               accents=[[0, 32.1, 36.3], [2, 51.4, 55.5], [6, 93.0, 97.1],
                        [9, 119.4, 123.5], [11, 132.9, 137.6]],
               camera=path, look=lighting, words=words, heroes=heroes)
    out.write_text(json.dumps(cfg, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
