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
