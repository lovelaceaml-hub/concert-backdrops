# Song 8 rich film: "Out of Heaven, Favor From God", Mother's Embroidery

Anthony's request (2026-12-02): the films "need to really reflect the words of mother's love, and they need to
really match the song beats and sound with their movements and effects." This keeps the approved
"Mother's Embroidery" look (plum damask silk, needles of light, satin and gold thread) and makes it a living,
layered tapestry that tells the song's story and answers every part of the orchestra.

Files

- `react_analyze.py`: cloud analysis of the recording (GitHub Actions, workflow "Song 8 rich film", mode
  analyze). Numbers only: envelopes and hits for percussion, timpani and basses, cellos and horns, violins and
  brass, cymbals and bells, the four Demucs stems, the loudest moments, and the 16 sung lines placed on this
  orchestra recording by aligning the older sung guide to it. No lyric text anywhere.
- `react.json`: its result (also saved in Drive, Status/Sync).
- `music_react_s08.py`: the reusable music-reaction layer: smooth per-frame signals (beat pulse, downbeat
  accent, per-instrument attack and decay, loudness, build, section index). Each pulse peaks on the frame of
  its measured event.
- `film.py`: the film. `--stills`, `--range`, `--cues`, `--plan`.
- `check_rich.py`: frame check of the finished preview (size, 60 fps, frame count, sound in sync, no freezes,
  never black, clean joins).

What happens (times on the concert recording)

| Time | Scene | Words of Mother's Love |
|---|---|---|
| 0:00 | Title card (Anthony's references of 2026-12-02): "Out of Heaven, Favor From God" assembles from glittering star particles under a gold and pink particle heart, a thin gold rule, shooting stars in the nine colours, navy night turning plum; the arch of nine practice symbols appears (Gratitude still dark); the letters dissolve into the falling gold | |
| 0:07 | Favor falls as gold sequins; the night lake and mountains are embroidered | |
| 0:16 | Blessings overflow: the sky is re-embroidered in gold, many more sequins | |
| 0:29 | The wind carries ribbons of rose and lavender with heart petals; lights bloom on the mountains, one per bass note | |
| 0:43 | A brother kneels and lights lamps for others, one on each downbeat; children come to the warmth | |
| 0:52 | An olive tree is sewn; leaves pop on the string notes | |
| 0:59 | A sister lifts a small fallen light from the water; a swan glides | |
| 1:10 | He notices her work and opens his hand to her; she answers, hand on heart; lavender light passes between them | COMPLIMENT, "You're amazing. You're doing great!" (5 s still hold), then it flies into its star, which flares |
| 1:20 | Bridegroom and bride walk in from the two shores and meet on the loud entry at 1:27; a ring of light spreads; lilies bloom | |
| 1:42 | The people bow in waves on the downbeats and release their lights, which rise into the words | GRATITUDE, "Thank you. It's all thanks to you. You've worked hard." (6 s hold) |
| 1:51 | Mother's answer: warm gold flows back down over everyone; the last star (Gratitude) lights and the whole arch glows | |
| 1:56 | A lone soul walks home on a path of gold stitches (one stitch per beat) toward open arms of light; reaches home on the climax at 2:12 | |
| 2:22 | The seven-branched lampstand is sewn; its flames light one per downbeat | |
| 2:29 | Fine linen unfurls across the sky; a sheen passes with the violins and brass | |
| 2:39 | Good deeds rise as gold stitches, one for every note | |
| 2:50 | Blue, red and gold yarns embroider the curtain, sewn on the beats; nine hearts in the nine colours are sewn across it, one per downbeat | |
| 3:15 | Climax: the curtain opens on the heavenly light and a glowing Earth; the nine lights of the arch fly down and circle it (as in the promo) | |
| 3:20 | The Earth becomes the emblem's globe (ring and grid form in place), then the two hearts and the olive branches assemble | |
| 3:23 to 3:45 | Night end card: emblem, HEALING CONCERT, "The Words of Mother's Love", "That Bring Peace", gold rule (no date, time or place); settled before the music ends; calm 15 s hold | "The Words of Mother's Love That Bring Peace" |

What the music drives: every beat (needles punch, the arch twinkles), every downbeat (rings of light on the
lake), percussion (sequin bursts), timpani and basses (the lake swells, a warm low glow), strings (flowing
ribbons, olive leaves), violins and brass (the star's rays, sheen on the linen, flares on the curtain), cymbals
and bells (sparkle in front, lamp flames flicker), melody (the star breathes), loudness and build (exposure,
sequin count, camera pull back), sections (the sky colour is re-sewn and the scene changes).

Corner logo: bottom left, four times (about 0:10 to 0:18, 0:30 to 0:41, 2:23 to 2:34, 2:40 to 2:49): the emblem, the song title in white serif, and "The Words of Mother's Love That Bring Peace" in italic. Never during the expression words or the opening and ending cards.

Camera (Anthony, 2026-12-02: "the camera shouldn't be stationary. But it should also move."): it never sits
still. Each scene has its own framing; each move starts on that line's downbeat and lands on a downbeat about
3 s later with eased starts and stops. Inside every scene there is a slow drift and push; each downbeat adds a
gentle breath; the build pulls the view back and the loudest climaxes push it in. Through the four depth layers
this gives parallax. The words and the corner logo stay steady while the scene moves behind them.

Decisions recorded

- No lyric text is shown or stored. The design's three lyric fragments were left out; only the campaign
  expressions (exact wording and colours from `engine/p3d/words.py`), the song title and the concert title appear.
- Line times come from aligning the sung guide (2:39) to the orchestra recording (3:29). They are suggestions
  until someone listens; the alignment places line 10 (thanksgiving) at 1:41 and the closing line at 3:10.
- Heavenly Mother appears only as light (open arms of light). Anthony said people are not needed; the simple
  faceless robed figures were kept because they carry the Compliment and Gratitude acting (noticing, honouring,
  bowing, releasing lights). No touch between people. They can be removed on his notes.
- The title card, corner logo and ending follow Anthony's references of 2026-12-02 (cards_s08.py), drawn with
  the official emblem code (engine/p3d/brand.py) in this song's embroidery night rather than the 3D promo engine.
- 1080p60 preview only. No 4K until Anthony approves. No phone version.
