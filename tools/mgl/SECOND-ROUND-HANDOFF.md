# Second round on the ModernGL route: handoff to Codex

The concert is on December 6, 2026. Every one of the eleven songs has a first-round film on this route, and each passed its checks. This page hands the second round to Codex: enhance each film and fix what its first round left.

Anthony, December 5, once the first round was complete: "give me a hand off to give to codex to continue enhancing and fixing the versions". He chose all eleven songs, the name "second round" with the first-round films kept beside them, and for rendering: "can use codex renders and github".

## How to start a song

One Codex task for each song. Paste this line into a new task, with the song's number in place of N, and add any notes of Anthony's for that song underneath it:

```text
In lovelaceaml-hub/concert-backdrops, on branch claude/moderngl-shot-kit-17964256407020, read tools/mgl/SECOND-ROUND-HANDOFF.md and its "Song N" part, then make that song's second-round film exactly as they say, render it, deliver it and open the pull request they ask for.
```

Order, weakest first: 8, 11, 4, 7, 1, 6, 10, 2, 3, 5, 9. Several songs can run at the same time, each in its own task.

Notes from Anthony come first. Where he has written about a song (in the task, or on the [concert planner](https://claude.ai/artifact/1SAvCedZLDEPTJzr1kChaj)), do what he says before anything on this page, and where the two disagree he wins.

## Read first

1. `tools/mgl/FIRST-ROUND-BRIEF.md`: the kit, what every film must have, the quality bar in Anthony's words, and eleven lessons already paid for. Lessons 7 to 11 are the faults that failed renders in the first round. Follow them exactly.
2. `tools/mgl/README.md`: the kit and how a film is rendered in parts.
3. The song's own files: `tools/mgl/sNN.py`, `tools/mgl/presets/sNN.json`, `tools/mgl/plans/sNN_plan.py` (Song 1: `stars.py`, `presets/stars.json`, `plans/stars_plan.py`).
4. `project-docs/concert-bible/CONCERT-BIBLE.md` sections 2, 3, 5, 6 and the song's row in section 8.
5. The song's first-round film, at the top of the Drive folder **Concert Backdrops - Songs**. Watch the copy "with music" from start to end before changing anything.

## Rules for the round

- One second-round film for each song: one draft, then one full render. Repeat a render only when its automatic check fails. Then stop and wait for Anthony's review (bible section 9, items 8 to 10).
- The second-round film must be plainly better than the first. If a change does not show on a sheet of stills, it is not worth a render.
- Enhance what is there. Keep the song's world, its arc, its words and its timing unless Anthony asks for a new idea.
- Quality, in Anthony's words: "high quality high fidelity highly dynamic, high depth, luxurious, maximum effort and design and details and features. i dont want cheap designs". And: "Don't just add bloom or more particles". Add built detail, depth, materials, light that follows the music, and camera moves with purpose.
- Change only your song's three files, plus new files of its own. `kit.py`, `lettering.py`, `parts.py`, `flashscan.py` and the workflow are shared by all eleven films: change one only as an opt-in that leaves every other film frame for frame the same (see `blur_spin` in `kit.py`), and say so in the pull request.
- The bible's rules stand: real moving 3D only; people of lines and sparkles acting out the campaign’s words in all eleven songs, following Anthony’s December 5 direction in bible section 2; the camera never stops and never jitters; the nine expressions in their own colours with the exact phrases; bright but comfortable; 1920 x 1080 at 60 frames a second; at least two lows and two climaxes; the opening concert title gathering into the song title; the corner logo bottom left now and then, spread over the whole film; the emblem rising into the end card, settled before the 15 second hold.
- The repository is public. No recordings, video or lyric text in commits. Never print or commit secrets. Renders go to the private Drive folder only.
- No new spending: cloud CPU on GitHub or your own machine, no paid service.

## Faults that repeat across the films

Fix these in each song as you touch it.

1. **Expression names are small and faint** (GREETING, COMPLIMENT and the rest). They should read from the back of a hall: larger, in the expression's own colour, with its glint.
2. **Pale end cards and pale pastel endings.** The dawn before the card washes out. Keep colour and contrast in the sky and the scene until the card has fully arrived, and let nothing of the scene show through the card's words.
3. **Lows that go grey instead of dark and rich.** A low should be darker in the whole picture, with one warm thing still alive in it, not a grey veil.
4. **Corner logos bunched early.** Spread them: about one in each third of the film, each on screen long enough to read.
5. **Plain ground and far distance.** Hills, ground and horizon are often flat colour. Give them form: built shapes, mist in layers, lights at several depths.
6. **Words over busy picture.** A large phrase must sit over a calm, darker part of the frame.

## Working on a song

1. Branch from `claude/moderngl-shot-kit-17964256407020` as `codex/mgl-sNN-round2`.
2. Change the timeline in the plan (`plans/sNN_plan.py`) and write the preset from it, so the preset and the plan never disagree. Keep everything a plain function of the time.
3. Look as you go: `bash tools/mgl/shot.sh sNN --sheet a,b,c --size 960x540` for a row of stills at those seconds.
4. Before any render:
   - the drama test, `python tools/mgl/drama.py sNN --quiet-at Q --loud-at L` with the two times given in your song's part (it must still pass: camera at least 3 times, light at least 2 times);
   - the whole film small, to prove no moment crashes: `--fps 10 --size 320x180 --subframes 1`;
   - 30 full-size frames at the quietest moment and at a moment with fine bright detail (`--frames A:B`), then `python tools/mgl/flashscan.py CLIP` on each;
   - two full-size stills timed: a frame should cost no more than about 2.5 seconds on 4 cores.
5. Render (next part), read the check report and the sheet of stills, and deliver.

## Rendering and delivering

Either way is allowed. The GitHub render is the simplest, costs nothing, and checks the film on the same software OpenGL that showed the first round's faults.

**On GitHub.** On your own branch, change `tools/mgl/request.json` and push. That one push starts one render.

```json
{
 "about": "Changing this file on a working branch starts the ModernGL film render (.github/workflows/mgl-film.yml).",
 "shot": "s08",
 "quality": "draft",
 "parts": 20,
 "name": "08 Out of Heaven, Favor From God - ModernGL second round - draft",
 "folder": "Song 08 - ModernGL working files",
 "music": "11x03zfwMq51wk7T8Z6sL25QGlrunU1Xn"
}
```

- Draft first: `"quality": "draft"`, 20 parts, the name ending "- ModernGL second round - draft", the folder "Song NN - ModernGL working files". About 10 minutes.
- Then the film: `"quality": "film"`, 30 parts, the name "NN Title - ModernGL second round - 1080p60", `"folder": ""` (the top of the Drive folder). About 30 to 45 minutes.
- A name may hold only letters, digits, spaces and `, . ' ( ) _ -`. Song 5's is "05 God Bless You" with no exclamation mark.
- `music` is the Drive id of the song's recording, given in each song's part. It makes the second copy "- with music".
- The job joins the parts, checks frame count, size, rate and one-frame faults, and saves to Drive only when every check passes. The check report and a sheet of stills are the run's artifact. Read both.
- When the scan fails, the film job's log lists each "fault at frame N". Render those frames again at the size that failed (a draft is `--fps 30 --size 960x540`), compare the bad frame with its neighbours, find the cause, fix it, and render again. Do not loosen the scan. On a Mac some of these faults do not appear: on Linux, set `LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe` to see what the cloud sees.

**On your own machine.** Render the whole film at 1920 x 1080, 60 frames a second, run `flashscan.py` on it and confirm the frame count, make the copy with the recording, and put both at the top of the Drive folder with `python3 tools/drive_sync.py put FILE` under the same names.

**Names.** "NN Title - ModernGL second round - 1080p60.mp4" and "... - with music.mp4". The first-round films stay where they are, untouched, for comparison.

## Hand back

Open a pull request from your branch into `claude/moderngl-shot-kit-17964256407020`, titled "Song N second-round film (ModernGL)". In plain language, without long dashes:

- the two Drive links (with music first), the length, and that the checks passed;
- what changed since the first round, as a short list Anthony can check against the film;
- the drama test's two numbers;
- anything from this page or from his notes that you could not do, and why;
- notes for a third round, if any.

Your change to `request.json` is left out when the pull request is taken in, so it starts no render there.

Then add the film to the song's row in `project-docs/production-system/PROJECT-STATUS.md` (the first-round table gains a second-round note) in the same pull request.

## The songs

Each part gives the first-round film, what to fix first, and what is already good and must stay. Lengths include the 15 second hold.

### Song 8

"Out of Heaven, Favor From God". `s08`, 3:44 (224 s). Recording `11x03zfwMq51wk7T8Z6sL25QGlrunU1Xn`. Drama windows: quiet 43.62, loud 194.78 (first round: camera 108.9x, light 7.2x).

The film: a night garden of stone bowls. Gold light falls from above into the first bowl; flowers open round each rim as the water passes from bowl to bowl; the bowls end as two hearts, orange and violet, that rise into the emblem at dawn.

This is the weakest first-round film in look. Fix, in this order:

1. It is dark purple and sparse for most of its length, and the middle (about 1:15 to 2:10) is very dim. Give the garden light of its own from the start: the lit water throwing warm light on stone and plants, lamps or glowing blossoms along the paths, moonlit mist between the terraces, stars and a real sky.
2. The ground is flat and plain. Build it: planted beds, hedges, trees with form, steps and walls with carved detail, wet paving that catches the light.
3. The light from heaven is one thin stream. Make it the event the title promises: a broad fall of light with body, spray and a glow that spreads over the garden as each bowl fills.
4. The garden's paving and bowl outlines show faintly through the end card. Clear them before the words arrive.
5. Expression names are small and faint.

Keep: the bowls with flowers opening as the water arrives, the stream from bowl to bowl, the two hearts.

Already fixed, do not undo: petal normals at root and tip, broken pixels left out of the mirror passes, the lens with no sub-pixel shift, colour and distance kept in range.

### Song 11

"Almighty God Who Knows the Future". `s11`, 4:43 (283 s). Recording `108zDtdB4X189DOwsZn-K9p548nERubLG`. Drama windows: quiet 12.0, loud 223.75 (first round: camera 270x, light 6.3x). The concert's finale.

The film: a choir of light on a lamp-lit terrace before a church, the Earth behind; at the end the Earth turns to cloud and light, then the end card.

Read `project-docs/production-system/S11-NEXT-CUT.md` first: it holds Anthony's own scene-by-scene wishes for this song. The bible assigns no expressions, so there is no expression lettering.

Fix, in this order:

1. The Earth's land is a flat bright green. Use the maps in `assets/earth/` properly: real land colour, sea with depth and sun glint, cloud with shadow, city lights on the night side, an atmosphere rim.
2. The terrace and church are plain and look much the same for most of the film. Give the journey to Zion stages: more than one place, the terraces and churches as lights across the world, rivers of people of light arriving, the church itself with windows, carving and warm light inside.
3. The leader of light at the two big builds should read clearly as going ahead of the procession.
4. The end card has its own layout (pink and teal "Mother's Love"). Check it against the Song 11 plan and against the other ten films' cards, and say in the hand-back which you kept and why.

Keep: the choir of sparkle figures, the Earth turning to light on the final chord.

Already fixed, do not undo: every surface writes a colour between 0 and 24 and a distance never behind the lens.

### Song 4

"I'm Sorry, Please Forgive Me". `s04`, 3:54 (234 s). Recording `1zdEjaTvRAA-Xvx5TxAKZRd-cxgCId-Fr`. Drama windows: quiet 31.53, loud 186.62 (first round: camera 9.9x, light 7.2x).

The film: rain on a moonlit lake; each expression is a ring of light on the water; the rings become the emblem at dawn.

Fix: the dawn half turns pink and flat; the hearts read flat on the water (give them height, reflection and light of their own); the hills are plain; the end card is pale.

Keep: the rain and the rings on dark water.

### Song 7

"May No One Ever Feel Lonely". `s07`, 4:22 (262 s). Recording `1wL9dyLETDn3q9ECkIXKrDb3UIt_eAgEA`. Drama windows: quiet 144.72, loud 218.75 (first round: camera 10.7x, light 2.5x; light only just passes, so make the loud moments stronger in the picture).

The film: one lantern on a dusk lake, joined by more until the lake is lit; they form one heart, then the emblem.

Fix: big phrases sit over far lanterns and are hard to read; all the corner logos fall in the first 103 seconds; the pastel ending is pale.

Keep: the lanterns gathering, the painted sky held in focus (`skyDist`, lesson 7).

### Song 1

"All You Stars of Zion" (Paper Stars). `stars`, 3:23 (203 s). Recording `1wmWrkUIuIU_zE1Hogp_hPUFYBH0J5YJR`. Drama windows: quiet 120.64, loud 99.53 (first round: camera passes; light passes on the stars' own level, 11x, but the whole picture only 1.16x).

The film: a blue-hour sea of cloud with 2,600 folded paper stars; the light passes from star to star with the music; the sun rises through a heart of stars that becomes the emblem.

Fix: the lows must be truly darker in the whole picture, and the climaxes brighter, so the picture itself passes the light test at 2 times or more.

Keep everything else. Its first-round name is "01 All You Stars of Zion - Paper Stars - 1080p60".

### Song 6

"Heavenly Mother Tells Us to Be Grains". `s06`, 2:30 (150 s). Recording `1YqFkD3lQprvotC32xRfC8Dqno0I24hqs`. Drama windows: quiet 100.52, loud 62.28 (first round: camera 57.6x, light 3.8x).

The film: a grain falls at night, sprouts, becomes one ear, then a field from green to gold to sunrise.

Fix: from the crane shot the field breaks into dashes (give far wheat body and waves of wind); a pale strip sits before the hills; the bowing stalks are hard to read.

Keep: `blur_spin = 2.32` on the scene (lesson 7), or the out-of-focus ears boil.

### Song 10

"Our Mother Saves the World". `s10`, 3:47 (227 s). Recording `1NbsvsPQO_wMWEl9OzJNFH6ZQAs_qg6WG`. Drama windows: quiet 52.68, loud 40.82 (first round: camera 11.1x, light 2.4x; light only just passes).

The film: a choir and orchestra of light under a night Earth; ribbons of light cross the seas; sunrise; the Earth's light forms the emblem.

Fix: the figures are silvery and crowded (give them the nine colours and space); the hearts are speckled while they form; the second corner logo is short.

Keep: the lens with no jitter and the deck mirror's `reflGain` (lessons 7 and 8).

### Song 2

"The Rose". `s02`, 3:47 (227 s). Recording `1UoGwToBnpl-jlEJDRfqMnHMfluupGOhO`. Drama windows: quiet 163.11, loud 32.54 (first round: camera 26.8x, light 5.7x).

The film: a moonlit garden of rose buds on islands in still water; each expression lights its own flower; a ribbon; pastel dawn.

Fix: the rose looks angular from above (more petals, curled edges, soft shading); the islands look like stones; the green glow is stronger than the blue and the violet.

### Song 3

"I Reminisce About Your Love". `s03`, 6:10 (370 s), the longest: use 40 parts for the film. Recording `1XMKLgAG0s22AbWpo5nruwEQ-DPRQH8PM`. Drama windows: quiet 32.83, loud 320.68 (first round: camera 45.2x, light 9.6x).

The film: a lamp-lit writing table by a window; letters fold into paper birds that leave over the lake at dawn.

Fix: the birds forming the emblem read as a loose cloud; a bird reads as a boat from some angles; there are no carnations.

### Song 5

"God Bless You!". `s05`, 2:48 (168 s). Recording `1sc19zSxMPDEI5bxaaoiCVx7rndRY-F_D`. Drama windows: quiet 59.58, loud 49.37 (first round: camera 83.8x, light 10.8x). Render name "05 God Bless You".

The film: a daisy meadow under a soft sun; soap bubbles carry the expressions.

Fix: expression names small and faint; the two quiet stretches go grey and dark (this is the one daytime film: keep the lows soft, not grey); a bubble crosses "You're amazing".

### Song 9

"Let's Save the World". `s09`, 4:51 (291 s). Recording `1u4LgRODeqrMaKpdMDjkAVinLjF9QW2-l`. Drama windows: quiet 264.0, loud 219.03 (first round: camera 180x, light 3.3x).

The film: the Earth as a puzzle; gold-backed pieces lock in with waves of seam light; sunrise and two hearts. The strongest of the Codex films; least to do.

Fix: from about 2:08 to 2:25 the camera passes among the pieces and gold fills the whole screen (keep the camera clear of the pieces, or make the passage shorter and deeper); a piece crosses the right edge close to the lens near 3:20; expression names small.

Already fixed, do not undo: three waves of seam light for each colour, each running to its own end.
