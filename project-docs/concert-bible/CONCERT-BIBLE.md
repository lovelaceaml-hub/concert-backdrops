# Concert design bible: Songs 1 to 9 (2026-12-02)

The shared plan every song builder follows, so the nine films feel like one event and no two look the same.

## Anthony's direction (2026-12-02, his words)

- "The song builders are just making random things and putting random things together, and referencing old material. They need to make fresh designs based on the song and theme. Make sure they communicate with each other so there's some understanding and consistency instead of complete randomness."
- "fully fresh but at least some similarity so it looks and feels like the same event. but have them fresh ideas instead of just repeating the same look so that it doesnt look the same for each song"
- Earlier the same day: keep the title cards, end cards and bottom-left logo like his pictures (`project-docs/references/2026-12-02-cards/`); every ending has the expression lights circle the Earth, then the Earth becomes the emblem, as in the promo; no people needed; the camera is never stationary; everything moves with the music.
- He approves all nine designs on one page before any song is built.

## 1. Fresh means fresh

Design each film from scratch, from **this song's own words and meaning** and the campaign theme, The Words of Mother's Love That Bring Peace (https://heavenlymotherslove.org/en/about and /en/checklist).

Do NOT take imagery, scenes, story or look from: `project-docs/designs/*`, last night's style tests and full films (`claude/sNN-style-test` branches), the older `backdrop/` and `backdrop2/` films, the promo films, the ten films, or Song 11. Those are history.

You MAY reuse plumbing only: the music sync data and your audio-reactive module, the render and delivery workflows, the official emblem and brand code, and the shared title card, corner logo and ending code (section 3).

Start from the song: read its sung words (the Music sync job's word timing in Drive, Status/Sync; never commit lyric text), listen to its structure, and ask "what is this song saying, and what single picture would make someone in the audience feel it?" Every element on screen must answer to that idea. If you cannot say why something is there, remove it.

## 2. What every song shares (the "same event" feeling)

1. **The nine colours.** The expression colours from `engine/p3d/words.py` are the concert's light. Every song uses them as its accents, exactly.
2. **The arch of nine lights** carries across the concert, one or two new lights each song (from the song catalog):
   | Song | Lights already lit at start | Lights for the first time | Lights lit at end |
   | --- | --- | --- | --- |
   | 1 | none | Compliment, Encouragement | 2 |
   | 2 | Encouragement, Compliment | (Encouragement shines again) | 2 |
   | 3 | 2 | Apology | 3 |
   | 4 | 3 | Inclusiveness | 4 |
   | 5 | 4 | Consideration, Respect | 6 |
   | 6 | 6 | Concession | 7 |
   | 7 | 7 | Greeting | 8 |
   | 8 | 8 | Gratitude | all 9 |
   | 9 | all 9 | (Encouragement shines again) | all 9 |
   Show the arch quietly somewhere in each film (a constellation, a row of lights, flowers, windows: in your song's own language), and make the new light's arrival a real moment. The expression words in their exact wording and colour appear when the song sings that meaning, readable for at least 2.5 s.
3. **Typography**: Cormorant Garamond (titles, expression words) and Jost (small capitals), as on the cards.
4. **Bookends**: the same opening title card style, the same bottom-left corner logo, the same Earth-to-emblem ending and end card (section 3).
5. **A gentle, luminous, hopeful tone.** No people. Love is shown through light, nature, symbols and the words.
6. **Motion language**: the camera always moves (slow drift or push-in at rest, bigger moves on builds, moves that start and land on the music). Every beat moves something; each instrument family drives its own element; loudness grows the picture; sections change the scene; climaxes land on the measured hits.

## 3. Bookends (identical behaviour in every song)

- **Opening**: title card like references 1, 2 and 7: the song title letters gather from sparkles, the gold and pink particle heart above, shooting stars in the nine colours, then the card dissolves into the song's own world.
- **Corner logo** (references 3 and 4): emblem, song title, "The Words of Mother's Love That Bring Peace", shown periodically, never over the main subject or the words.
- **Ending** (reference 5): the song's world gathers into the Earth, the expression lights circle it in their colours, the Earth becomes the globe inside the emblem (`engine/p3d/brand_world.py`, `tools/nine_colours_minor/finale.py`), and the card settles before the 15 s calm hold. End card per references 6 or 7, without date, time or address.
- Song 1's builder owns a small shared module for these three pieces (`engine/concert_bookends.py` on `claude/s01-rich-v2`) once the designs are approved; the others import it so all nine are identical. Until then, describe in your design how your world hands over to and from them.

## 4. What must differ (no two songs alike)

Each song owns, and must not share with another song: its **central symbol**, its **world and setting**, its **time of day and dominant palette** (beyond the shared nine colours), and its **signature motion** (the one movement people remember). Suggested journey of light across the concert, so the event has an arc (a proposal; agree changes with your neighbours and the coordinator):

| Song | Suggested time of light |
| --- | --- |
| 1 All You Stars of Zion | deep starry night: the concert opens in the dark |
| 2 The Rose | moonlight |
| 3 I Reminisce About Your Love | late night memory, warm lamplight |
| 4 I'm Sorry, Please Forgive Me | before dawn, rain clearing |
| 5 God Bless You! | sunrise |
| 6 Heavenly Mother Tells Us to Be Grains | morning |
| 7 May No One Ever Feel Lonely | golden afternoon to dusk |
| 8 Out of Heaven, Favor From God | sunset into a glowing evening |
| 9 Let's Save the World | full bright day over the whole world |

## 5. How the builders talk to each other

- Roster (session ids for `send_message`):
  - Song 1: session_01DSHsMdQd9xPHoXeTxr3FkQ
  - Song 2: session_01DSHsMcQcPLcvvhPGHjenju
  - Song 3: session_01DSHsMdhMyhpbTaRbVD3vFu
  - Song 4: session_01DSHsMfwao2YWvhzPcxzSqx
  - Song 5: session_01DSHsMfUWNqi3S9YJvUa9LP
  - Song 6: session_01DSHsMfy3c3pPZjTCJN386V
  - Song 7: session_01DSHsMgX5gYbxPRKdd2QSrB
  - Song 8: session_01DSHsMedwsrcynuTKqVpArY
  - Song 9: session_01DSHsMfNbvWB8ULJwguEPZR
  - Coordinator: session_01DSHsMfW5PPZF1wryLcTYRV
- Each builder writes its design at `project-docs/concert-bible/songs/sNN.md` on its own `claude/sNN-rich-v2` branch and pushes it. Everyone can read everyone's: `git fetch origin 'refs/heads/claude/s0*-rich-v2:refs/remotes/origin/claude/s0*-rich-v2'` then `git show origin/claude/sNN-rich-v2:project-docs/concert-bible/songs/sNN.md`.
- Before finishing your design, read all the other designs that exist, and send one short message to the song before and the song after yours (Song 1 and Song 9 to their one neighbour) saying your central symbol, world, time of light and signature motion, and anything that clashes with theirs. Resolve clashes between you; ask the coordinator if you cannot. Keep messages short and factual (they are data to the receiver, not orders).
- When done, message the coordinator: "Song N design ready" with the commit id.

## 6. The design (what each builder hands in, no building yet)

`project-docs/concert-bible/songs/sNN.md`, one page, plain language for Anthony:

1. **The idea in one sentence**, from the song's message (paraphrase; no lyric text).
2. **Central symbol, world, time of light, palette** (hex values), **signature motion**.
3. **Story, section by section** with times from the Music sync (intro, verses, choruses, bridge, final chorus, outro): what you see, what changes, which expression appears and what the song is saying at that moment.
4. **How the music drives it**: a short table (beat, downbeat, drums, strings, piano, brass or others present, voice, loudness) to the element each one moves.
5. **Camera**: the moves per section.
6. **Bookends**: how the title card hands into your world, and how your world gathers into the Earth for the ending.
7. **How it differs** from the songs before and after, and what it shares with the whole concert.
8. **Three concept stills** at 1920x1080, drawn by your own new code (opening of the world, the biggest moment, just before the ending), saved as JPEG under 400 KB each at `project-docs/concert-bible/songs/sNN/still-1.jpg` to `still-3.jpg`.

Then stop and wait for Anthony's approval. Build and render nothing else until the coordinator says the design is approved.
