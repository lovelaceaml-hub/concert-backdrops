"""Write Song 8's preset from the ensemble timing analysis.

Pass --timing work/sync/s08/react.json to rebuild from the Drive analysis.
The default numeric anchors reproduce the checked-in preset without Drive.
"""
import argparse
import json
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ANCHORS = (16.34, 22.50, 25.62, 38.06, 43.63, 56.02, 76.88, 87.44,
           98.50, 112.03, 121.80, 132.48, 153.50, 174.40, 194.80, 202.22)
# Search intervals for the two measured lows and the final musical peak.
WINDOWS = ((38, 50, False), (105, 117, False), (180, 197, True))


def music_times(path):
    if path is None:
        return 209, ANCHORS
    timing = json.loads(path.read_text())
    loud = timing["env"]["loud"]
    rate = timing["rate"]
    n = round(8 * rate)
    sums = [0]
    for value in loud:
        sums.append(sums[-1] + value)
    means = [(sums[i + n] - sums[i], (i + n / 2) / rate) for i in range(len(loud) - n + 1)]
    anchors = list(ANCHORS)
    for idx, (lo, hi, highest) in zip((4, 9, 14), WINDOWS):
        select = max if highest else min
        _, midpoint = select((m for m in means if lo <= m[1] <= hi), key=lambda m: m[0])
        anchors[idx] = round(midpoint, 2)
    for idx, t in enumerate(anchors):
        if idx not in (4, 9, 14):
            anchors[idx] = min(timing["downbeats"], key=lambda b: abs(b - t))
    return round(timing["duration"]), anchors


def camera(t, pos, look, focus, fov=42, blur=.30, exposure=1):
    return dict(t=round(t, 2), pos=pos, look=look, focus=focus, fov=fov,
                blur=blur, exposure=exposure)


def make_preset(end, anchors):
    first, entrance, swell, lull, quiet, answer, climb, blue_peak, bridge, hush,         violet, violet_peak, retreat, ascent, climax, resolve = anchors
    hold = 15
    # Keep a clear flight corridor. Closest views pass beside the bowls, above their rims.
    cam = [
        camera(0, (5.7, 1.45, 11.85), (.30, .43, 5.05), 7.5, 42, .68),
        camera(7.1, (5.55, 1.57, 11.55), (.27, .43, 5.03), 7.1, 42, .65),
        camera(first, (4.55, 2.21, 10.7), (.17, .40, 4.67), 6.1, 43, .53),
        camera(entrance, (3.45, 3.4, 8.65), (.3, -.45, 1.6), 7.8, 44),
        camera(swell, (1.5, 4.8, 7.0), (-.4, -1.5, -.25), 8.5, 45),
        camera(swell + 5.5, (-1.65, 5.0, 5.05), (-2.1, -1.35, -3.7), 9.5),
        camera(lull, (-3.84, 1.64, 4.24), (-3.26, -1.45, -2.22), 6.3, 39, .64),
        camera(quiet - 5, (-3.88, 1.67, 4.18), (-3.30, -1.45, -2.23), 6.2, 39, .66),
        camera(quiet + 5, (-3.94, 1.72, 4.11), (-3.37, -1.45, -2.32), 6.2, 39, .66),
        camera(answer, (-4.6, 2.35, 2.70), (-.8, -1.7, -3.0), 6.5, 43),
        camera(answer + 10, (-6.5, 3.45, -.65), (-1.0, -2.15, -8.6), 10.6),
        camera(climb, (-7.2, 4.1, -.9), (-1.7, -2.9, -9.4), 10.4),
        camera(blue_peak - 4, (-7.2, 6.2, 1.2), (-1.35, -3.0, -11.1), 14.5, 44),
        camera(blue_peak, (-4.8, 10.8, 2.5), (-.3, -3.0, -12.0), 18, 46),
        camera(bridge, (5.5, 5.2, -3.2), (2.5, -3, -10.8), 10.6, 43),
        camera(hush - 5, (5.9, -.45, -4.27), (2.86, -3.2, -9.3), 6.2, 38, .55),
        camera(hush + 5, (5.96, -.42, -4.35), (2.90, -3.2, -9.35), 6.2, 38, .55),
        camera(violet, (6.2, 1.2, -4.7), (3.5, -3.3, -10.4), 7.4, 43),
        camera(violet_peak, (8.15, 9.2, -1.28), (-.65, -3.35, -12.1), 17, 46),
        camera(violet_peak + 12, (7.2, 7.4, -2.1), (-.55, -3.35, -11.5), 14.5, 44),
        camera(retreat, (8.1, 1.75, -7.7), (4.05, -3.33, -12.3), 7.6, 39, .48),
        camera(ascent - 5, (6.25, 2.45, -5.80), (2.82, -3.40, -12.1), 9.2, 40),
        camera(ascent, (2.7, 5.8, -1.4), (.1, -3.3, -12.55), 14.5, 43),
        camera(climax - 9, (3.2, 12.0, -1.0), (0, -3.45, -13.4), 19, 43),
        camera(climax - 4, (2.8, 20, -5.0), (0, -3.36, -14.15), 25, 39),
        camera(climax, (.3, 26.5, -11.3), (0, -3.35, -14.50), 30, 35, .16),
        camera(climax + 3.7, (0, 28, -13.6), (0, -3.4, -14.6), 31, 34, .15),
        camera(resolve, (0, 28.5, -13.72), (0, -3.4, -14.50), 32, 36, .20),
        camera(end, (0, 29.4, -13.62), (0, -3.4, -14.58), 33, 36, .24),
        camera(end + hold, (.13, 30.3, -13.57), (0, -3.4, -14.68), 34, 37, .24),
    ]
    # Level drives real reflected light, flower translucency and wet stone specular.
    levels = [
        (0, .19, 0), (first, .36, 0), (entrance, .55, 0), (swell, .85, 0),
        (swell + 5.5, .56, 0), (lull, .17, 0), (quiet - 3, .10, 0),
        (quiet + 4, .10, 0), (answer, .39, 0), (climb, .50, 0),
        (blue_peak - 2, .66, 0), (blue_peak + .8, .90, 0), (bridge, .35, 0),
        (hush - 4, .11, 0), (hush + 4, .11, 0), (violet, .34, 0),
        (violet_peak, .97, .04), (violet_peak + 12, .58, .07),
        (retreat, .33, .07), (ascent, .53, .10), (climax - 7, .77, .07),
        (climax - 4, 1.05, .10), (climax, 1.85, .18), (climax + 3.7, 1.30, .34),
        (resolve, .57, .76), (end - .8, .46, 1), (end + hold, .42, 1),
    ]
    look = [dict(t=round(t, 2), level=level, dawn=dawn) for t, level, dawn in levels]

    reference = json.loads((HERE / "presets" / "stars.json").read_text())
    word = {block["id"]: block for block in reference["words"]}
    concert, title, card = (deepcopy(word[k]) for k in ("concert", "title", "card"))
    concert["at"][0] = 630
    title["at"][0] = 630
    title["lines"][0].update(text="Out of Heaven,", size=138)
    title["lines"][1].update(text="Favor From God", size=148)
    title["exit"]["t"] = first + .8
    card["enter"].update(t=resolve + 1.8, takes=2.8)
    words = [concert, title]
    for i, start in enumerate((swell + 3, answer + 8, bridge + 1.5, retreat + 1.7), 1):
        for j, suffix in enumerate("ab"):
            block = deepcopy(word[f"corner1{suffix}"])
            block.update(id=f"corner{i}{suffix}")
            block["enter"]["t"], block["exit"]["t"] = round(start + .3 * j, 2), round(start + 5.2, 2)
            if j:
                block["lines"][0]["text"] = "Out of Heaven, Favor From God"
            words.append(block)
    words.append(card)

    # Each line takes the same clear space as the name, one at a time.
    expressions = [
        dict(id="gratitude", at=[140, 555], style="write", exit="wipe", name=32,
             sizes=[91, 70, 77], times=[20.6, 24.0, 34.9, 45.1, 52.2]),
        dict(id="compliment", at=[1800, 620], style="drop", exit="up", name=32,
             sizes=[78, 97], times=[climb - 9.7, climb - 5.3, climb + 1.8, blue_peak + 3.2]),
        dict(id="encouragement", at=[95, 285], style="gather", exit="leave", name=32,
             sizes=[71, 78], times=[violet - 2.2, violet + 2.4, violet_peak - 1.7, violet_peak + 8.5]),
    ]
    expressions = [dict(q, times=[round(t, 2) for t in q["times"]]) for q in expressions]
    # World coordinates are (right, up, downhill). The last basin opens into the two heart terraces.
    cascade = [
        [2.75, 0, 6.15, 1.48, round(first - .65, 2), 0],
        [1.10, -1.65, 1.72, 1.28, entrance, 0],
        [-2.05, -1.65, -.40, 1.10, round(swell - .6, 2), 0],
        [-.45, -3.45, -4.25, 1.06, answer, 1],
        [-2.88, -3.45, -6.77, .92, round(climb - 2.0, 2), 1],
        [.05, -3.45, -8.82, .88, blue_peak, 1],
    ]
    shapes = dict(centre=[0, -3.45, -14.48], height=7.0, heart_centres=[-3.90, 3.90],
                  heart_scale=5.55, heart_bowls=15, globe=1.38, heart_at=[round(violet_peak - 2, 2), round(retreat - 5, 2)],
                  reveal=round(ascent, 2), morph=round(climax + 1.7, 2),
                  morph_end=round(resolve + 1.4, 2), mark=round(resolve + .5, 2),
                  card_at=round(resolve + 1.1, 2), card_takes=4.8, card=[960, 384, 298])
    return dict(
        output=dict(size=[1920, 1080], fps=60, seconds=end + hold, hold=hold, subframes=2,
                    samples=2, shutter=.55),
        camera=cam, look=look, words=words, expressions=expressions, cascade=cascade,
        shapes=shapes, garden=dict(seed=808, levels=[0, -1.65, -3.45],
                                  boundaries=[3.3, -.99], light_height=5.6),
        grade=dict(glow=.063, glow_from=.79, glow_spread=.79, grain=.0018, vignette=.19,
                   contrast=.14, saturation=1.08, peak=[1, .96, .88]),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--timing", type=Path)
    args = parser.parse_args()
    preset = make_preset(*music_times(args.timing))
    args.output.write_text(json.dumps(preset, indent=2, ensure_ascii=False) + "\n")
