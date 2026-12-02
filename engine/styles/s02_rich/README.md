# Song 02, The Rose: rich music-reactive film (version 2, December 2, 2026)

Anthony's notes on the December 2 morning films: too simple; they must reflect the Words of Mother's Love and move
with every beat and sound. This folder rebuilds Song 2 in its approved watercolour look as a layered, story-led,
music-driven film. Self-contained so it merges cleanly beside the other songs' work.

| File | What it does |
| --- | --- |
| `music_react_s02.py` | Turns the measured music into per-frame signals: beat, downbeat, each track's hits and loudness, sung-word timing, sections. A hit peaks on its own first frame. |
| `react_s02.json` | The measured music, numbers only (made in the cloud by `tools/react_sync/analyze.py`, workflow "Song 2 audio-reactive sync"). No lyrics. |
| `plan_s02.py` | The story: scenes, people, words, and every music-driven effect, frame by frame. `python plan_s02.py cues` writes `cues/`. |
| `film_s02.py` | The renderer (one shader, paper and noise textures). `--stills` or `--range`, `--res 1080p`. |
| `check_sync_s02.py` | Counts audio-driven events per minute and checks on rendered frames that the picture jumps on the hit's own frame. Result in `sync_check_s02.json`. |
| `cues/` | Section and key-moment markers for show software and `engine/live.py`. |

Cloud render: workflow "Song 2 rich film" (`.github/workflows/s02-rich.yml`), started by changing
`tools/style_tests/s02_rich.json`. Output goes to Drive `Videos/02 The Rose/Full song`, beside the earlier files.

## Creative decisions (made without asking, per the brief)

- **Story:** the design's "Seed Under the Snow", told in watercolour. The warm star falls and is planted as a seed;
  women of light act out the words; the seed bursts on the sung word "seed"; Mother's hands of golden light warm
  it; the rose grows out of it and blooms on "rose".
- **Words shown:** Inclusiveness, Consideration, Encouragement (the song's own word, at its emotional centre) and
  Gratitude (the helped traveller's answer). Greeting is left out: the concert plan first lights it in Song 7.
  Exact campaign wording and colours. Gratitude's pale gold keeps its exact colour over a soft warm shadow wash
  so it reads on cream paper.
- **People:** all women (the song is sung by a female trio and the touches are same-gender), faceless, in long
  robes with head coverings. Heavenly Mother appears only as two open hands of light.
- **Music:** this recording separates into voice plus one accompaniment track (piano and strings together);
  drums are almost silent. So the accompaniment notes, the high and low strings, the beats, downbeats and every
  sung word drive their own elements; the few real percussion hits push gusts of snow. Hits from near-silent
  tracks are weighted to nothing so the picture never reacts to noise.

## Anthony's card, corner logo and ending direction (2026-12-02, relayed by the coordinating session)

References: `project-docs/references/2026-12-02-cards/` on branch `claude/stoic-brahmagupta-y90ho2`.

1. **Opening title card** (reference 1): the film opens on a deep navy to purple watercolour night; "The Rose",
   the italic line "The Words of Mother's Love That Bring Peace" and a thin gold rule assemble from glittering
   star particles under a gold and pink particle heart, with shooting stars in the campaign colours on the
   downbeats. On the downbeat at 7.90 s the particles fall away as the first snow and the night lifts into the
   winter page.
2. **Corner emblem** (references 3 and 4): the official emblem (`engine/p3d/brand.py`) stays bottom left from
   13.5 s to 203 s; the song title and the italic concert line appear beside it in four windows clear of the
   big moments (navy ink by day, white at night).
3. **Ending** (reference 5, the promo's transition): the star lifts out of the rose and becomes a watercolour
   Earth (203.5 s); the nine hearts rise as the nine expression lights and circle it, swelling on each beat
   (205.7 s); the Earth turns into the emblem's globe, grid and ring forming in place (208.54 s); the two hearts
   and olive branches assemble (209.48 to 211.52 s), settled before the music ends at 212.24 s.
4. **End card** (reference 6, pastel): the emblem with "The Words of Mother's Love" and "HEALING CONCERT" over the
   pastel dawn, no date, time or place; it holds through the calm 15 s.

People: Anthony said figures are not needed. The simple faceless figures are kept because they act out the
words (noticing, coming close, offering a hand, praying, giving thanks); they fade out before the ending.

## Camera (Anthony, 2026-12-02: "the camera shouldn't be stationary. But it should also move.")

`plan_s02.camera()`: a path of eased pushes and drifts that start and land on the music (section changes,
downbeats, key sung words), pushing toward what matters (the falling star, the seed at the planting and the
burst, the two women at Inclusiveness, the traveller, the rose at full bloom), plus a slow three-axis drift so
the view is never still (slowest about 1 pixel per second at 1080p, typical 6, up to about 49 on the big moves).
The depth layers move at different rates (parallax). Words and the corner emblem are drawn on the screen and
stay steady; on the word moments the camera frames the people low so the words stay clear of them.
