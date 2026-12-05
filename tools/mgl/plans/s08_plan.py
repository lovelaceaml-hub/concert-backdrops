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
        camera(0, (4.95, 1.00, 10.82), (-.32, 1.22, 5.34), 6.1, 44, .92),
        camera(7.1, (4.60, 1.18, 10.30), (-.19, 1.20, 5.12), 5.9, 44, .90),
        camera(first, (4.25, 2.12, 9.77), (-.41, 1.39, 5.13), 5.3, 44, .65),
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
    # The actors occupy the open flank of a terrace. Each cut lands on a measured downbeat.
    cast = [
        dict(action="pass", centre=[-3.25,-2.934,.55], yaw=-12, cue=33.76),
        dict(action="praise", centre=[-5.16,-4.634,-4.76], yaw=9, cue=74.16),
        dict(action="support", centre=[-6.0,-4.634,-12.13], yaw=-5, cue=140.94),
    ]
    inserts = [
        dict(start=19.65, stop=62.56, camera=[
            camera(19.65, (-4.55,-1.91,2.90), (-3.53,-1.70,.30), 2.63, 47, .44),
            camera(31.77, (-4.47,-1.94,2.80), (-3.54,-1.70,.33), 2.56, 49, .49),
            camera(37.85, (-4.36,-1.92,2.69), (-3.51,-1.72,.30), 2.47, 46, .46),
            camera(46.95, (-4.21,-1.92,2.65), (-3.49,-1.73,.28), 2.41, 46, .49),
            # The held carafe catches light. Follow its drop beneath the archivolt,
            # cross its literal mirror, then let the first answering leaf turn the lens.
            camera(47.85, (-3.61,-1.80,2.24), (-2.97,-1.65,.60), 1.79, 44, .42),
            camera(48.85, (-3.43,-1.53,1.48), (-3.45,-1.78,-.85), 2.03, 48, .34),
            camera(49.95, (-3.51,-1.60,-.08), (-3.15,-2.54,-2.71), 2.67, 52, .32),
            camera(51.04, (-3.25,-2.40,-2.18), (-1.49,-3.00,-4.03), 2.22, 54, .26),
            camera(52.06, (-1.66,-2.96,-3.47), (-.44,-3.43,-4.31), 1.46, 54, .26),
            camera(52.84, (-.91,-3.13,-3.87), (-.09,-3.40,-4.65), 1.24, 52, .26),
            camera(53.84, (-.34,-2.98,-4.52), (-1.49,-2.99,-6.18), 2.05, 51, .32),
            camera(55.10, (-.19,-2.22,-5.19), (-2.87,-2.30,-6.78), 3.10, 48, .38),
            camera(56.62, (.66,-.96,-5.87), (-1.73,-2.20,-8.10), 4.05, 46, .41),
            camera(59.12, (2.59,1.44,-5.33), (-1.38,-2.50,-9.70), 7.10, 45, .45),
            camera(62.56, (4.00,3.04,-4.77), (-1.55,-2.73,-10.77), 9.60, 45, .42),
        ]),
        dict(start=62.56, stop=98.50, camera=[
            camera(62.56, (-4.68,-3.15,-2.83), (-5.03,-3.46,-4.89), 2.31, 57, .49),
            camera(69.56, (-4.62,-3.15,-2.88), (-5.00,-3.46,-4.88), 2.28, 57, .59),
            camera(78.08, (-4.56,-3.12,-2.92), (-4.97,-3.45,-4.88), 2.24, 57, .57),
            camera(86.45, (-4.52,-3.11,-2.96), (-4.96,-3.45,-4.86), 2.22, 57, .52),
            camera(87.95, (-3.28,-2.97,-3.59), (-3.13,-2.78,-6.52), 3.20, 47, .43),
            camera(89.60, (-2.22,-2.43,-6.05), (.05,-2.70,-8.82), 3.60, 49, .39),
            camera(92.00, (.92,-1.55,-7.32), (-.32,-2.12,-11.11), 4.12, 48, .38),
            camera(95.80, (3.83,1.24,-6.31), (-1.18,-2.15,-13.46), 8.40, 44, .42),
            camera(98.50, (4.71,3.28,-4.83), (.12,-2.65,-12.87), 10.18, 46, .40),
        ]),
        dict(start=bridge, stop=bridge + 7.04, camera=[
            camera(bridge, (1.54,-2.68,-2.64), (-.36,-3.40,-4.42), 2.58, 38, .89),
            camera(bridge+3.5, (1.45,-2.52,-2.76), (-.55,-3.34,-4.57), 2.6, 38, .82),
            camera(bridge+7.04, (1.18,-2.44,-2.95), (-.75,-3.35,-4.91), 2.85, 38, .76),
        ]),
        dict(start=128.84, stop=153.02, camera=[
            camera(128.84, (-6.66,-3.58,-8.67), (-5.79,-3.48,-12.13), 3.32, 39, .51),
            camera(135.20, (-6.58,-3.58,-8.67), (-5.76,-3.49,-12.13), 3.28, 39, .57),
            camera(143.04, (-6.05,-3.59,-8.73), (-5.74,-3.46,-12.13), 3.11, 39, .48),
            camera(153.02, (-5.72,-3.57,-8.81), (-5.67,-3.45,-12.13), 3.04, 39, .48),
        ]),
    ]
    for shot in inserts:
        shot["start"] = round(shot["start"], 2)
        shot["stop"] = round(shot["stop"], 2)
    # Level drives real reflected light, flower translucency and wet stone specular.
    levels = [
        (0, .19, 0), (first, .36, 0), (entrance, .55, 0), (swell, .85, 0),
        (swell + 5.5, .56, 0), (lull, .17, 0), (quiet - 3, .10, 0),
        (quiet + 4, .10, 0), (answer, .49, 0), (climb, .67, 0),
        (blue_peak - 2, .66, 0), (blue_peak + .8, .90, 0), (bridge, .35, 0),
        (hush - 4, .11, 0), (hush + 4, .11, 0), (violet, .51, 0),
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
    for i, start in enumerate((answer - 2.0, answer + 8, hush - 5.2, retreat + 1.7), 1):
        for j, suffix in enumerate("ab"):
            block = deepcopy(word[f"corner1{suffix}"])
            block.update(id=f"corner{i}{suffix}")
            block["enter"]["t"], block["exit"]["t"] = round(start + .3 * j, 2), round(start + 5.2, 2)
            if j:
                block["lines"][0]["text"] = "Out of Heaven, Favor From God"
            words.append(block)
    words.append(card)

    # The world positions preserve the original cascade cues. The inscription edit
    # holds one utterance at a time and clears the sky for the gesture before its meaning.
    def expression(name, centre, title, phrase, release, sizes, yaw, paragraphs, sweep=False):
        return dict(id=name, centre=centre, title=round(title, 2), phrase=round(phrase, 2),
                    release=round(release, 2), sizes=sizes, yaw=yaw, sweep=sweep,
                    paragraphs=[[round(t, 2) for t in span] for span in paragraphs])

    expressions = [
        expression("gratitude", [500, 513], 20.6, 24.0, 32.65, [88, 82, 82], .105,
                   [(33.85, 41.10), (41.78, 51.2)], sweep=True),
        expression("compliment", [1385, 480], climb - 9.7, climb - 5.3, climb + 3.2, [92, 89], -.09,
                   [(climb + 4.35, blue_peak + 2.1)]),
        expression("encouragement", [530, 402], violet - 2.2, violet - 1.05, violet_peak - 4.95,
                   [82, 81], .11, [(violet_peak - 3.86, violet_peak + 1.62),
                                   (violet_peak + 2.24, violet_peak + 7.82)]),
    ]
    # World coordinates are (right, up, downhill). The last basin opens into the two heart terraces.
    cascade = [
        [2.75, 0, 6.15, 1.48, round(first - .65, 2), 0],
        [1.10, -1.65, 1.72, 1.28, entrance, 0],
        [-1.31, -1.65, -.55, 1.10, round(swell - .6, 2), 0],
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
        output=dict(size=[3840, 2160], fps=60, seconds=end + hold, hold=hold, subframes=1,
                    samples=2, shutter=.55),
        camera=cam, inserts=inserts, look=look, words=words, expressions=expressions, cascade=cascade, cast=cast,
        closing_line=dict(at=1016, start=round(end - 1.36, 2)),
        air=dict(thread_in=[first - 1.7, first + .8], thread_out=[swell - 1.0, swell + 8],
                 arch_in=[blue_peak - 6, blue_peak - .8], arch_out=[blue_peak + 4, bridge],
                 descent_in=[climax - 9, climax - .8], descent_out=[climax + 2.4, resolve + 2.5]),
        shapes=shapes, garden=dict(seed=808, levels=[0, -1.65, -3.45],
                                  boundaries=[3.3, -.99], light_height=5.6),
        grade=dict(glow=.115, glow_from=1.05, glow_spread=.85, grain=.0016, vignette=.23,
                   contrast=.14, saturation=1.08, peak=[1, .96, .88]),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--timing", type=Path)
    args = parser.parse_args()
    preset = make_preset(*music_times(args.timing))
    args.output.write_text(json.dumps(preset, indent=2, ensure_ascii=False) + "\n")
