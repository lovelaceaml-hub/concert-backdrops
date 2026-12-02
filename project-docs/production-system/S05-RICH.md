# Song 5, God Bless You!: the rich paper film (December 2, 2026)

Anthony, 2026-12-02: the morning's films "were made too simple. They need to really reflect the words of mother's
love, and they need to really match the song beats and sound with their movements and effects." This record
describes the rebuild of Song 5 in its approved paper-cut look ("Paper tree of blessing"), now at 1080p60 for his
review. No 4K render until he approves the preview.

## Files

- `engine/songs/s05_rich.py`: the film (thirteen story sections, four paper people, every effect).
- `engine/music_react_s05.py`: the audio-reactive layer (beat pulse, downbeat accent, per-instrument hits with
  attack and decay, smoothed envelopes, loudness swell and build curves, sections). Self-contained for Song 5.
- `engine/songs/s05_react_data.npz`: the measured numbers (no sound, no words), made by the cloud job
  "Song 5 music reactions" (`.github/workflows/s05-react.yml`, `tools/s05_react/extract.py`: Demucs six-stem
  separation of the concert recording, then eleven instrument groups split by register).
- `tools/s05_react/review.py`: the sync report and the show cues (`tools/s05_react/review/`).
- Render: `.github/workflows/style-test-s05.yml` with the request `tools/style_test/s05.json`.

## What the music drives

| Sound | What moves |
| --- | --- |
| every beat (242) | flowers bob, garland hearts and tree crown pulse, sun rays, tree growth surges |
| every downbeat (61) | a ripple ring from the island; story moments are placed on downbeats |
| bass drum and timpani | sun disc and crown thump, grass tufts jump |
| snare and hand percussion | one flower in the picture jumps and throws paper confetti |
| cymbals | a paper star flashes on the open water; confetti bursts in the climax |
| harp and plucked strings | glints on the water, pollen sparkle |
| piano | a blossom opens on the tree for each note (later it falls as a petal) |
| cellos, horns | clouds puff, rain density, crown sway, reeds |
| violas, violins | the sky ribbons wave |
| high violins, flutes | leaves flutter, butterflies' and doves' wings, petals blown across |
| choir | the people's glow, prayer sparks, the words of Encouragement arriving, Mother's hands breathing |
| loudness swells | sky brightness, sun size and rays, pollen amount and direction |
| sections | the scene, sky palette and camera change thirteen times |

Measured: 1082 audio-driven picture events in 153 s of music (424 per minute, 352 distinct moments per minute).
Every hit-driven response jumps on the first 60 fps frame at or after its measured hit (all 1,513 checked hits).
A pixel check in the real rendered pictures confirms it (16 of 16 lake glints, 15 of 15 flower jumps).

## Anthony's cards (his references of 2026-12-02, relayed the same afternoon)

His words: "Tell all the chats to have the title cards and ending cards to be like this, and also to have the
little logo printout showing at the bottom left, as I attached. Also, I want all the endings to have the
transition where the expressions circle something, the world, and then the world turns into that logo, just as it
does for the promo video. Also let them know that they do not need to make people." References:
`project-docs/references/2026-12-02-cards/` on branch `claude/stoic-brahmagupta-y90ho2`. Code:
`engine/songs/s05_rich_cards.py` (the emblem from `engine/p3d/brand.py`, the Earth's land from
`assets/p3d/brand/land_2048.png`).

1. Title card (0:00 to 0:10): a deep navy to purple night over the far hills and dark mirror water with coloured
   lights; "God Bless You!" in Cormorant Garamond with the italic line "The Words of Mother's Love That Bring
   Peace" and a thin gold rule, the letters assembling out of glittering star particles on the beats under a gold
   and rose particle heart, nine-colour shooting stars on the drum and cymbal hits; then it dissolves back into
   glitter as a rose and peach dawn breaks and the paper world folds up.
2. Corner logo: the official emblem with the song title (white serif) and the italic event line, bottom left, in
   four windows where that corner has no action (1:02 to 1:11, 1:26 to 1:34, 1:46 to 1:53, 2:06 to 2:11).
3. Ending (2:26 to 2:32): the garland's nine hearts leave one by one and circle a paper Earth as the music
   resolves; the island world folds flat on a downbeat; on the last downbeat the Earth becomes the emblem's globe
   (ring and grid form in place, the two hearts and the olive branches assemble).
4. End card (settled at 2:32, before the music ends): the emblem, HEALING CONCERT, "The Words of Mother's Love",
   "That Bring Peace", a gold rule and the campaign line "Where a mother's love reaches, peace settles." over the
   pastel sky and mirror water with floating hearts. No date, time or place. It holds through the calm 15 seconds.

People: Anthony said figures are not needed. The four simple paper figures stay because they act out the words
(noticing, praying, offering a hand, listening); they can be removed if he prefers light and symbols only.

## Creative decisions (made on my own, for Anthony to confirm)

- Casting: the touches are same-gender. A man in a long robe helps the brother (hand in hand, lifting the bundle
  together); a woman in a long dress and scarf helps the sister. The brother passes the kindness on: he sends
  the sister the same gold blessing, kneels to pray for her, listens, and carries her basket.
- Respect is the sister's own moment: her voice is shown as halos that reach the three who sit and listen.
- Heavenly Mother appears only as robed sleeves and cupped hands sheltering the tree, then opening into light.
- The words appear in the campaign's exact wording and colours, each built word by word on the music (rising
  from praying hands, from the stepping stones, descending from above, carried by the sister's voice, from both
  ends of two paths), readable 3.5 to 9.8 seconds, then folded into its heart on the garland of nine.
- Garland of nine (the arch): lit at the start 3, 4, 7, 9; Consideration and Respect light in this song.

## Status

Paused on 2026-12-02 by the coordinator, on Anthony's feedback that the song films need fresh designs from each song
and its theme, consistent across the nine songs. A shared design plan comes next. The 1080p60 render was cancelled
before it finished; no preview of this version was saved. Everything above is committed as a working draft.
Sung-word timing remains a suggestion until someone listens and confirms.
