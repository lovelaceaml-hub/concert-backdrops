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
        camera(0, (3.75, 3.96, 9.45), (-.52, .58, 5.18), 6.5, 40, .58),
        camera(7.1, (3.58, 3.62, 9.22), (-.41, .58, 5.12), 6.1, 40, .56),
        camera(first, (3.40, 3.18, 8.83), (-.32, .44, 5.10), 5.7, 41, .49),
        camera(entrance, (3.78, 2.98, 8.34), (1.38, -.52, 1.65), 6.9, 43, .42),
        camera(swell, (2.06, 4.15, 6.45), (.24, -1.51, -1.8), 7.6, 44, .41),
        camera(swell + 4.0, (-1.2, 4.96, 4.70), (-.24, -1.12, -4.23), 10.6, 46, .36),
        camera(lull, (-4.64, -.02, 2.46), (-3.36, -1.27, -.91), 3.7, 39, .86),
        camera(quiet - 5, (-4.68, -.00, 2.38), (-3.38, -1.28, -.93), 3.65, 39, .86),
        camera(quiet + 5, (-4.74, .04, 2.28), (-3.44, -1.30, -.98), 3.58, 39, .86),
        camera(answer, (-5.14, .65, 1.40), (-1.83, -1.70, -3.72), 6.1, 41, .65),
        camera(answer + 10, (-6.38, 2.13, -1.50), (-2.37, -2.80, -7.29), 8.1, 42),
        camera(climb, (-6.12, 2.74, -2.70), (-2.62, -3.25, -8.35), 9.3, 46),
        camera(blue_peak - 4, (-6.12, 4.75, -1.70), (-1.20, -2.83, -10.85), 12.2, 44),
        camera(blue_peak, (-4.10, 8.45, -.12), (0, -2.61, -13.28), 15.6, 46),
        camera(bridge, (4.81, 3.91, -4.35), (1.39, -2.67, -10.05), 9.7, 43),
        camera(hush - 5, (5.18, -1.48, -5.87), (2.12, -2.98, -9.67), 5.7, 41, .70),
        camera(hush + 5, (5.23, -1.43, -5.91), (2.17, -3.00, -9.71), 5.6, 41, .70),
        camera(violet, (5.87, -.38, -6.11), (2.78, -3.0, -10.74), 6.1, 42, .55),
        camera(violet_peak, (6.86, 7.03, -2.75), (-.86, -2.89, -13.79), 14.5, 46),
        camera(violet_peak + 12, (6.28, 5.28, -4.18), (-.68, -2.98, -13.2), 12.7, 45),
        camera(retreat, (6.92, -.91, -8.22), (4.22, -3.02, -13.38), 6.5, 42, .73),
        camera(ascent - 5, (5.71, 1.24, -6.15), (3.00, -3.05, -12.31), 8.5, 42),
        camera(ascent, (3.14, 3.89, -3.27), (.30, -2.86, -14.50), 13.1, 42),
        camera(climax - 9, (3.50, 6.90, -3.04), (0, -2.62, -14.5), 15.8, 44),
        camera(climax - 4, (2.31, 12.65, -4.93), (0, -3.15, -14.80), 19.0, 44),
        camera(climax, (.46, 22.8, -10.15), (0, -3.34, -14.87), 26.5, 33, .20),
        camera(climax + 3.7, (0, 24.2, -13.05), (0, -3.40, -14.60), 27.7, 33, .15),
        camera(resolve, (0, 24.0, -13.05), (0, -3.20, -14.65), 28, 36, .25),
        camera(resolve + 2.5, (0, 23.6, -11.85), (.12, -1.85, -20.4), 30, 37, .31),
        camera(end, (0, 22.40, -9.75), (.22, 9.2, -42.35), 40, 38, .40),
        camera(end + hold, (.54, 21.8, -9.21), (.55, 10.80, -45.70), 44, 38, .44),
    ]
    # The lower garden answers in two close inserts. Cuts sit on measured downbeats.
    inserts = [
        dict(start=bridge, stop=bridge + 7.04, camera=[
            camera(bridge, (1.54, -2.68, -2.64), (-.36, -3.40, -4.42), 2.58, 38, 1.16),
            camera(bridge + 3.5, (1.45, -2.52, -2.76), (-.55, -3.34, -4.57), 2.6, 38, .93),
            camera(bridge + 7.04, (1.18, -2.44, -2.95), (-.75, -3.35, -4.91), 2.85, 38, .77),
        ]),
        dict(start=violet_peak + 8.46, stop=violet_peak + 13.68, camera=[
            camera(violet_peak + 8.46, (-5.65, -2.99, -10.35), (-5.32, -3.31, -14.52), 2.95, 37, 1.10),
            camera(violet_peak + 10.3, (-5.51, -2.92, -10.61), (-5.23, -3.29, -14.9), 3.38, 38, .94),
            camera(violet_peak + 13.68, (-5.36, -2.79, -11.04), (-5.05, -3.19, -15.72), 4.12, 39, .69),
        ]),
    ]
    # At the end of the low passage the camera meets two neighbours down by
    # the receiving pool. The vessel sags, transfers, then the first turns.
    inserts.append(dict(start=49.64, stop=69.80, camera=[
        camera(49.64, (3.2,-2.49,-.74), (1.23,-3.64,-5.18), 4.85, 37, .35),
        camera(58.1, (3.05,-2.68,-.98), (1.29,-3.65,-5.22), 4.62, 37, .33),
        camera(69.8, (2.91,-2.52,-.87), (1.34,-3.58,-5.28), 4.72, 38, .35)]))
    for shot in inserts:
        shot["start"] = round(shot["start"], 2)
        shot["stop"] = round(shot["stop"], 2)
    # Level drives real reflected light, flower translucency and wet stone specular.
    levels = [
        (0, .19, 0), (first, .36, 0), (entrance, .55, 0), (swell, .85, 0),
        (swell + 5.5, .56, 0), (lull, .17, 0), (quiet - 3, .10, 0),
        (quiet + 4, .10, 0), (answer, .39, 0), (climb, .50, 0),
        (blue_peak - 2, .87, 0), (blue_peak + .8, 1.2, 0), (bridge, .52, 0),
        (hush - 4, .18, 0), (hush + 4, .18, 0), (violet, .60, 0),
        (violet_peak, .97, .04), (violet_peak + 12, .58, .07),
        (retreat, .33, .07), (ascent, .53, .10), (climax - 7, .66, .09),
        (climax - 4, 1.05, .16), (climax, 1.85, .34), (climax + 3.7, 1.32, .47),
        (resolve, .57, .76), (end - .8, .46, 1), (end + hold, .42, 1),
    ]
    look = [dict(t=round(t, 2), level=level, dawn=dawn) for t, level, dawn in levels]

    reference = json.loads((HERE / "presets" / "stars.json").read_text())
    word = {block["id"]: block for block in reference["words"]}
    concert, title, card = (deepcopy(word[k]) for k in ("concert", "title", "card"))
    concert["at"][0] = 960
    title["at"][0] = 960
    title["lines"][0].update(text="Out of Heaven,", size=138)
    title["lines"][1].update(text="Favor From God", size=148)
    title["exit"]["t"] = first + .8
    card["enter"].update(t=round(resolve + 3.7, 2), takes=2.18)
    words = [concert, title]
    for i, start in enumerate((35.8, 141.0, 181.3), 1):
        for j, suffix in enumerate("ab"):
            block = deepcopy(word[f"corner1{suffix}"])
            block.update(id=f"corner{i}{suffix}")
            block["enter"]["t"], block["exit"]["t"] = round(start + .3 * j, 2), round(start + 6.4, 2)
            if j:
                block["lines"][0]["text"] = "Out of Heaven, Favor From God"
            words.append(block)
    for line in card["lines"]:
        line["colour"] = "gold" if "rule" in line or line.get("font")=="sans-medium" else "cream"
    card["grow"] = 0
    card["lines"].append(dict(text="Today, achieve peace through the ‘Words of Mother's Love.’",
                              size=41, font="serif-italic", colour="cream", space=12))
    words.append(card)

    # One gesture, its words, and its application. New water arrives during the
    # addresses; the camera makes room for the longer readings in the releases.
    expressions = []
    def page(name, role, start, end, at, size, rows, motion="rise"):
        if end-start < 5.2:
            raise ValueError(f"Page {name} at {start} needs four seconds settled")
        expressions.append(dict(id=f"{name}-{len(expressions)}", expression=name, role=role,
                                start=start, exit=end, at=at, size=size, rows=rows, motion=motion))

    left, right = [116, 282], [1790, 260]
    page("gratitude", "name", 19.8, 30.2, [116, 198], 54, ["GRATITUDE"])
    page("gratitude", "phrase", 22.50, 29.5, left, 113, ["Thank you."], "write")
    page("gratitude", "phrase", 30.9, 36.5, left, 91, ["It's all thanks to you."])
    page("gratitude", "phrase", 37.2, 43.0, left, 91, ["You've worked hard."])
    page("gratitude", "meaning", 43.9, 50.9, left, 58, [
        "Express gratitude even for small efforts", "and acts of kindness."])
    page("gratitude", "example", 51.6, 61.1, [104, 32], 59, [
        "Express your gratitude for the hands", "that prepared a warm meal for you and the",
        "kindness that drove you safely to your destination."])
    page("gratitude", "example", 62.0, 69.8, [104, 44], 62, [
        "As warm hearts come and go, happiness", "blooms in your familiar daily life."])

    page("compliment", "name", 71.1, 83.9, [1790, 175], 54, ["COMPLIMENT"], "drop")
    page("compliment", "phrase", 74.1, 83.1, right, 100, ["You're amazing."], "drop")
    page("compliment", "phrase", 84.5, 92.3, right, 98, ["You're doing great!"])
    page("compliment", "meaning", 93.1, 100.0, right, 56, [
        "Warm compliments bring happiness", "to both sides"])
    page("compliment", "example", 100.9, 108.0, right, 58, [
        "Affirm others’ efforts and growth", "with heartfelt praise."])
    page("compliment", "example", 109.0, 116.6, right, 61, [
        "Sometimes one kind word is enough", "to warm two hearts at once."])

    page("encouragement", "name", 118.2, 132.4, [116, 198], 54, ["ENCOURAGEMENT"], "gather")
    page("encouragement", "phrase", 121.8, 131.7, left, 91, ["I'll pray (or root) for you."])
    page("encouragement", "phrase", 133.1, 140.3, left, 88, ["Everything will go well."])
    page("encouragement", "meaning", 146.6, 154.4, left, 60, [
        "Offer sincere support and encouragement"])
    page("encouragement", "example", 155.2, 166.8, left, 60, [
        "Knowing that there are people who support", "and cheer me on gives me strength",
        "in any situation."])
    page("encouragement", "example", 167.8, 180.1, left, 60, [
        "Please send your heartfelt support", "and encouragement to those who are",
        "going through a difficult situation."])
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
                  heart_scale=5.55, heart_bowls=15, globe=1.64, globe_rise=[round(climax - 3.1, 2), round(climax + 1.5, 2)], heart_at=[round(violet_peak - 2, 2), round(retreat - 5, 2)],
                  reveal=round(ascent, 2), morph=round(climax + 2.7, 2),
                  morph_end=round(resolve + 1.4, 2), mark=round(resolve + .5, 2),
                  card_at=round(resolve + .85, 2), card_takes=2.8, card=[960, 384, 298])
    return dict(
        output=dict(size=[1920, 1080], fps=60, seconds=end + hold, hold=hold, subframes=2,
                    samples=2, shutter=.55),
        camera=cam, inserts=inserts, carriers=dict(anchor=[2.32,-4.71,-5.32], present=[0,224]), look=look, words=words, expressions=expressions, cascade=cascade,
        air=dict(thread_in=[first - 1.7, first + .8], thread_out=[swell - 1.0, swell + 8],
                 arch_in=[blue_peak - 6, blue_peak - .8], arch_out=[blue_peak + 4, bridge],
                 descent_in=[climax - 9, climax - .8], descent_out=[climax + 2.4, resolve + 2.5]),
        shapes=shapes, garden=dict(seed=808, levels=[0, -1.65, -3.45],
                                  boundaries=[3.3, -.99], light_height=5.6),
        grade=dict(glow=.082, glow_from=1.05, glow_spread=.85, grain=.0030, vignette=.23,
                   contrast=.14, saturation=1.08, peak=[1, .96, .88]),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--timing", type=Path)
    args = parser.parse_args()
    preset = make_preset(*music_times(args.timing))
    args.output.write_text(json.dumps(preset, indent=2, ensure_ascii=False) + "\n")
