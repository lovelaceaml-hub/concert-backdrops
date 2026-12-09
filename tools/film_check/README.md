# Film check and look sheet

Finds a Blender film's faults in minutes on one computer, before it spends hours on render machines (Anthony, December 3). What a film should be is in the [concert bible](../../project-docs/concert-bible/CONCERT-BIBLE.md); `studio.py check` and `studio.py sheet` run this tool for you.

## What to run

From a checkout of the song's branch (the film scripts live on the song branches, this tool lives on main):

```bash
python3 /path/to/main/tools/film_check/filmcheck.py all --film engine/blender/s04_film.py
```

- `check` steps through the whole film in Blender without rendering and writes `CHECK.md`. About 5 minutes.
- `sheet` renders a few small frames on this computer and writes `sheet.jpg` and `SHEET.md`. A few minutes on a Mac's
  graphics chip.
- `all` does both, and the sheet then includes the middle of every read and every named moment.

Results go to `work/film_check/<song>/` unless `--out` says otherwise. Nothing is uploaded.

## What the check tells you

| Question | Rule it serves | How it is answered |
| --- | --- | --- |
| How long can each piece of lettering really be read? | readable words (bible section 5) | The longest stretch in which every letter is formed, the whole text is at least 3% inside the picture, it faces the camera and nothing stands in front of it. |
| Does any lettering leave the picture while it is lit? | the same | Its outline is followed through the camera at every step. |
| Does the camera ever stop? | "The camera never stops" | Any second in which it neither moves nor turns. |
| Are there cuts, and how short is the shortest shot? | shots of at least 4 seconds (bible section 2) | Sudden jumps of the camera. |
| Is there real drama? | the emotional arc (bible section 3) | The quietest and loudest 8 seconds of the music are compared. It passes when at the loudest the camera moves at least 3 times as much and the scene's light (lamps, sun, sky, glowing materials and points) is at least 2 times as strong. |
| Is all lettering made with the lettering library? | bible section 5 | It passes when every text object comes from `fx.Line`. |
| Is each named moment in the picture when it happens? | show where the kindness lands | The cue file gives a time and a place; the place is followed through the camera. |
| Does each expression's lettering carry its own colour? | "Nine expressions, each with its own colour" | The colours set on the lettering are compared with the campaign site's nine. |
| How close do things come to the lens? | nothing passes through the camera | Fifteen rays across the picture at every step. |
| Does a frame come out the same wherever a render part starts? | films render in parts | A time is reached by stepping and by jumping, and every object's place is compared. |

### What fails the film

`check` (and `all`) exits 2 with `RESULT: FAIL` when the film fails the bible's section 9 check, and the kit then
refuses to render it:

- the drama test fails, or cannot be measured (no `loud(t)`, loudness missing or not a number at some steps, a film
  too short to compare);
- any lettering is not made with `fx.Line`, or there is no lettering at all;
- the scan did not cover the whole film (`--start` or `--end`, or a scan cut short). Use those flags to look at a
  stretch; only a whole-film check can pass a film.

Reading time, outside the picture, covered words, stops, cuts, the lens, key moments, colours and the render-part
join are reported in `CHECK.md` (its "Result" section lists them as "Reported only") and never fail the film. Every
run starts from a fresh scan: an earlier `scan.json` or `repeat.json` in the same folder is removed first, and a
`--reuse` scan of a different film is refused. Exit 1 means the check could not finish.

## What the sheet tells you

One picture of small frames across the film, each with its time, its brightness and how much of it is near white,
plus a table with the music's loudness at each frame and which campaign colours are on screen. Use it to judge
layout, colour and whether the light rises with the music. It is a plain small render of the film's own scene from first frame to last:
no glow pass, no motion blur, and no title, corner logo or emblem (the other engine adds those).

## Cue files

`cues/<song>.json` lists the moments the audience must see:

```json
{"moments": [{"name": "the green ring reaches the gold ring", "t": 64.6, "point": [-0.013, 0.047, 0.0]}]}
```

`point` is a place in the scene in metres; `object` (a Blender object name) can be used instead; `hold` asks that it
stay in view for that many seconds. Add a moment whenever the story depends on something being seen.

## What a film script needs

`FPS`, `TOTAL`, `build(options)` returning `(scene, film, motion, particles)` and `film.frame(seconds)`. Lettering
is found by itself: every text object in the scene. Its reveal is read from its material: a
left-to-right write-on, a fade, or a light that is turned up.

## Limits

- The check reads the scene, not the finished picture. It cannot tell whether a word is hard to read against a bright
  background, or how it looks after glow and encoding. The sheet is for that.
- The title, corner logo and ending card are made by the other engine and are not checked here.
- "Nothing in front of it" is tested at nine points on each text, ten times a second. A thin thing that crosses
  quickly can be missed.
- Times are good to one step (a tenth of a second by default).
- The colour table reads only the lettering's own material. A colour carried by its glow or by light on the scene
  does not show there.
- The fonts folder is not kept in Git. The tool looks for one beside the film and in other checkouts, or takes
  `--fonts`.
- It refuses to start when the computer's load is above 50 (`--force` overrides).
