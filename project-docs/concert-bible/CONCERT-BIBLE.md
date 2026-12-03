# Concert design bible: Songs 1 to 9 (2026-12-02)

The shared plan every song builder follows, so the nine films feel like one event and no two look the same.

## Anthony's direction (2026-12-02, his words)

- "The song builders are just making random things and putting random things together, and referencing old material. They need to make fresh designs based on the song and theme. Make sure they communicate with each other so there's some understanding and consistency instead of complete randomness."
- "fully fresh but at least some similarity so it looks and feels like the same event. but have them fresh ideas instead of just repeating the same look so that it doesnt look the same for each song"
- Earlier the same day: keep the title cards, end cards and bottom-left logo like his pictures (`project-docs/references/2026-12-02-cards/`); every ending has the expression lights circle the Earth, then the Earth becomes the emblem, as in the promo; no people needed; the camera is never stationary; everything moves with the music.
- Later the same day he approved all designs and dropped the approval step: "approve all the designs. no longer require to wait for my approval. have everythign in the concert planner and from there I will communicate and see samples, and videos".
- That evening (about 23:20 UTC) he stopped the full-song renders. His words: "No song should be rendering a full song right now. The only one that I've approved is song three." A full-song film now needs his approval for that song; designs, stills and short tests still go ahead without waiting.

## 0a. The Song 3 look for every song (Anthony, 2026-12-02 evening)

Anthony: "I want the other songs to be similar to the style of song three so that they can be prettier looking." Song 3, "The Keepsake Table" (`claude/s03-rich-v2`, stills in `project-docs/concert-bible/songs/s03/`), is the reference. Every song keeps its own world (section 0, nine different worlds), but builds it the Song 3 way:

1. **Close and intimate.** Show the world through a few beautifully made hero objects seen up close (35 to 50 mm lens, macro moments), not a wide empty landscape. Wide shots are rare and earn their place.
2. **One warm light in the dark.** A dark surround (deep violet `#141228` to `#2A2236`, or the song's own night or dawn) with one or two warm, motivated light sources (a lamp, a lantern, a low sun, the moon) making a cream pool of light (`#FFE2B0` to `#FFF4E4`). Strong but soft contrast; never flat, even, grey or beige light.
3. **Shallow focus.** Real camera depth of field (f/2 to f/2.8) on the hero; the background melts into large soft bokeh orbs.
4. **Glowing air.** Warm motes and dust drifting in a light haze (`kit.mist_volume`), catching the light.
5. **Crafted, real objects.** Modelled with care and texture, like Song 3's paper with faint lines, layered paper carnations, paper cranes and the lathed brass lamp. No plain boxes, cones, flat discs, sticks or primitive placeholders, and no stray planes or slabs showing.
6. **Lit words like Song 3.** The expression name in bold glowing sans (Jost or Outfit) with the quote below in italic Cormorant Garamond, cream glow with a soft bloom, standing in the scene. Always fully inside the frame, never covered or cut off.
7. **Colour.** Warm cream and amber light, deep violet shadow, carnation coral and rose accents; the nine expression colours on accents only (for example the nine paper birds).
8. **Same tools.** Reuse Song 3's Blender kit: copy `engine/blender/kit.py` and `engine/blender/post.py` from `claude/s03-rich-v2` (Cycles, AgX Medium High Contrast, denoised, then the `post.py` bloom).

The Song 3 way for each world:

| Song | World | Built the Song 3 way |
| --- | --- | --- |
| 1 | Deep space; stars gather into a carnation | Close on a few crafted star crystals in soft violet dark; the stars beyond melt into bokeh; one warm core of light where the carnation forms. |
| 2 | Moonlit rose garden | Close on a few roses with dew and real petals; cool moonlight plus one warm lantern glow; the garden beyond as bokeh. |
| 4 | Rain on a still lake before dawn | Macro on the water surface: raindrops, rings and reflections; a low warm dawn glow on the horizon and one floating candle or lantern; mist on the water. |
| 5 | Above the clouds at sunrise | Close on sunlit cloud tops and a few glowing petals in the foreground with shallow focus; low gold sun, lilac shadows, real light shafts. |
| 6 | Golden grain field in the morning | Macro among the grain heads at golden hour; awns glowing against a low sun; grains sprouting into real ruffled carnations in focus. |
| 7 | Lanterns on a golden lake at dusk | Close on real paper lanterns (Song 3's paper material, frame and flame) on dark water with long reflections; the far lanterns as bokeh; mist. |
| 8 | Mountain-top blossom tree at sunset | Close on blossom branches with real petals backlit by the sunset; the summit and sky as bokeh; petals drifting in the light. |
| 9 | The whole Earth from orbit | Close, slow orbit with the Earth's limb glowing; kind words as lit ribbons in sharp focus, stars as soft bokeh. |

Stills first (three per song, real 3D, 1920x1080). Full films only after Anthony approves each song (see his 2026-12-02 direction above).

## 0b. The quality bar: very high and detailed (Anthony, 2026-12-03)

Anthony, looking at the first stills in the Song 3 look: "the design quality needs to be very high and detailed like these attached. some of the songs look cheap and plain and low effort." These five stills are the bar. Every still, and every frame of every film, must look at least this rich and detailed:

![Song 4, Apology: a frozen rain crown, rings and a floating candle at dusk](references/2026-12-03-quality/s04-apology-candle-and-rain.jpg)
![Song 7, Greeting: two ribbed paper lanterns, lily pads and a pink flower at dusk](references/2026-12-03-quality/s07-greeting-lanterns-dusk.jpg)
![Song 7, Greeting in golden light](references/2026-12-03-quality/s07-greeting-lanterns-golden.jpg)
![Song 7, Concession: lanterns gathering, many more behind them](references/2026-12-03-quality/s07-concession-lanterns.jpg)
![Song 7: the lantern heart, a wide shot done right](references/2026-12-03-quality/s07-lantern-heart-wide.jpg)

What makes them good (check every still against this list before it goes on the planner):

1. **A detailed hero up close.** One or two crafted objects fill the foreground with fine detail: the frozen crown splash and its flying droplets; the candle glowing through its wax in a clay bowl; lanterns with ribs, scalloped paper rims and a warm inner glow; a lily pad with a pink flower.
2. **Depth in layers.** A foreground hero, a middle ground (more lanterns, spreading rings), a far shore of misty hills, then a soft sky. No part of the frame is an empty flat area.
3. **Light that does the work.** A dusk or dawn sky gradient (rose, apricot, violet) plus warm practical lights (a flame, a lantern) that spill onto the scene and make long reflections and sparkling highlights on the water.
4. **Surface and texture.** Rippled water with real reflections, translucent paper, wax, glazed clay. No plain untextured surfaces.
5. **Life in the air.** Raindrops, motes and bokeh orbs at several depths.
6. **Words that belong.** A large, crisp, glowing name and quote set in open sky or water, fully inside the frame, never covered.
7. **Rich but calm.** Many details, one clear subject, one harmonious palette. Never busy, never plain.
8. **Wide shots only when they are this full.** The lantern heart works because it is made of many detailed lanterns under layered mountains and a warm sky.

What reads as cheap (never hand these in): plain primitive shapes (boxes, cones, discs, sticks); flat, even or grey light; a muddy palette; large empty areas of flat ground, water or sky; a hero that is small or far away; floating flat cards or planes; words that are small, flat, cut off or covered.

## 0. Reflect the campaign (Anthony, 2026-12-02, overrides anything below that disagrees)

After seeing Song 9's boats: "what the hell does boats of light have anything to do with mother words of love that bring peace????" Then: "you might be taking 'mothers words of love' too literal. What I mean is it should designed to reflect the campaign: https://heavenlymotherslove.org/en". Every first design took a picture from its song's lyrics (stars, a rose, fireflies, willows, lotus, desert, birds, pools, boats) that has nothing to do with the campaign. Each film must instead feel like the campaign itself.

**The campaign** (read https://heavenlymotherslove.org/en and /en/about before designing): Mother's Love and Peace Day (November 1, since 2024, with the UN International Day for Tolerance). Theme: "Beginning of Peace: The Words of Mother's Love." Its message: "Communicate with heartwarming words of understanding and consideration, through the 'Words of Mother's Love.' Where a mother's love reaches, peace settles." Its hope: that a mother's love spreads worldwide and brings lasting peace. People practise nine simple everyday expressions with family, neighbours, schools and workplaces, in many languages, in 134 countries, and peace grows from small daily kindness into a wave around the world.

**What every film must show:** the campaign's feeling (a mother's love, kind words, peace settling) inside this song's OWN world. Warm, gentle, hopeful, never grand for its own sake. Someone in the audience should feel "this is the Mother's Love and Peace campaign" in any few seconds of any song.

**Nine different worlds (Anthony, 2026-12-02: "oh my god why are they all making the same scenes? this is ridiculous").** All nine designs had become the same film: one glowing home, kind words passing to neighbours, the street, the village, the world. That is banned. Homes, windows, houses, streets, villages and towns are not used in any song (Song 2's garden may have a garden wall or gate). The "out to the whole world" journey happens only in the shared ending (Earth to emblem), and in Song 9, which owns the whole Earth. Each song uses its world below and nothing from another song's world:

| Song | Its own world (real 3D, Blender) | Signature motion |
| --- | --- | --- |
| 1 All You Stars of Zion | Deep space and a vast night sky: nebulae in the nine colours, stars that gather into a carnation constellation; the kind words are written in starlight. | stars streaming together into shapes |
| 2 The Rose | A moonlit rose garden (Anthony's choice in the Song 2 chat). | one rose opening, petals lifting in moonlight |
| 3 I Reminisce About Your Love | Close and intimate: a lamp-lit table of keepsakes, letters and pressed flowers seen up close; letters unfold and fold into paper carnations and birds; memories glow in the lamplight. | paper folding and unfolding |
| 4 I'm Sorry, Please Forgive Me | Water and rain before dawn: rain on a still lake, every drop a ripple; the rain eases, mist lifts, the drops catch the first light as the nine colours. | ripples spreading and meeting |
| 5 God Bless You! | Above the clouds at sunrise: a sea of clouds, rays breaking through, blessings falling as glowing petals. | light rays sweeping through clouds |
| 6 Heavenly Mother Tells Us to Be Grains | A golden grain field in the morning, seen big and close: grains falling to the soil, sprouting, growing into carnations. | wind waves rolling across the field |
| 7 May No One Ever Feel Lonely | A golden lake at dusk: single floating lanterns drift alone, find each other and gather until they form a great heart. | lanterns drifting together |
| 8 Out of Heaven, Favor From God | A mountain top at sunset: light pours down from the sky like a slow golden waterfall onto one great blossom tree that flowers branch by branch. | light falling and blossoms bursting |
| 9 Let's Save the World | The whole Earth in bright daylight, seen from orbit and travelling around it: kind words in many languages circle it as ribbons of light and the continents bloom. | orbiting the globe |

If a world above clashes with the song's music or meaning, keep its spirit and tell the coordinator; never fall back to homes and villages.

**The campaign's look** (the shared feel; each song still has its own world and time of light):
- warm cream and soft light as the base, never cold or gloomy for long;
- the carnation (the campaign's flower), soft blossoms, petals and green leaves drifting;
- the heart that holds the globe (the emblem): love embracing the world;
- kind words passing between places, like the site's speech bubbles, also in other languages (for example 고마워요, Gracias, ごめんなさい, Cheer Up);
- warm coral, rose pink, golden yellow, leaf green and soft lavender blue around the nine campaign colours.

**The nine expressions:** 3 to 4 per song (Anthony's choice), from the table below, in exact wording and campaign colour, readable at least 4 s, appearing where the song and the story naturally call for them, as the kind words that carry the love. They belong to the story, not a caption in a corner, and not a forced plot device.

The song's own words, mood and music still decide the setting, time of light and how the love spreads. A lyric picture may appear only if it serves the campaign's feeling above. Still no people drawn, no arch or row of nine lights, the camera always moves, effects follow the music as a whole.

| Song | Expressions |
| --- | --- |
| 1 All You Stars of Zion | Greeting, Compliment, Encouragement |
| 2 The Rose | Inclusiveness, Respect, Encouragement |
| 3 I Reminisce About Your Love | Gratitude, Apology, Inclusiveness, Consideration |
| 4 I'm Sorry, Please Forgive Me | Apology, Inclusiveness, Concession, Respect |
| 5 God Bless You! | Greeting, Encouragement, Consideration, Compliment |
| 6 Heavenly Mother Tells Us to Be Grains | Concession, Consideration, Respect |
| 7 May No One Ever Feel Lonely | Greeting, Consideration, Respect, Concession |
| 8 Out of Heaven, Favor From God | Gratitude, Compliment, Encouragement |
| 9 Let's Save the World | Greeting, Gratitude, Inclusiveness, Concession |

Exact wording and colours: `engine/p3d/words.py` (EXPRESSIONS).

**Quality bar: real 3D, never cheap (Anthony, 2026-12-02, overrides anything below that disagrees).** He said some videos "look so cheap and low effort": flat simple drawing (plain box shapes), flat speech bubbles and text, the idea itself, and the motion and effects. His choices (given for Song 2, applied to all nine):
- Real 3D in Blender: modelled geometry, real materials and lighting, depth of field, volumetric atmosphere and particles, a real moving 3D camera. No flat 2D drawing pretending to be a scene. Render in the cloud (GitHub Actions).
- Rethink any idea that reads as a cheap literal picture; keep section 0.
- The expressions appear as lit words inside the 3D scene, not flat bubbles or captions.
- Flat versions are stopped and not restarted.
- Order: 3 Blender stills first (on the Concert Planner), then the 1080p60 film once Anthony approves that song's film.

## 1. Fresh means fresh

Design each film from scratch, from **this song's own words and meaning** and the campaign theme, The Words of Mother's Love That Bring Peace (https://heavenlymotherslove.org/en/about and /en/checklist).

Do NOT take imagery, scenes, story or look from: `project-docs/designs/*`, last night's style tests and full films (`claude/sNN-style-test` branches), the older `backdrop/` and `backdrop2/` films, the promo films, the ten films, or Song 11. Those are history.

You MAY reuse plumbing only: the music sync data and your audio-reactive module, the render and delivery workflows, the official emblem and brand code, and the shared title card, corner logo and ending code (section 3).

Start from the campaign (section 0): how does a mother's love reach this song's world and how does peace settle there? Then use the song: read its sung words (the Music sync job's word timing in Drive, Status/Sync; never commit lyric text), listen to its structure, and ask "how does the campaign's love and peace live in this song's world, at these musical moments?" Every element on screen must answer to that idea. If you cannot say why something is there, remove it.

## 2. What every song shares (the "same event" feeling)

1. **The nine colours.** The expression colours from `engine/p3d/words.py` are the concert's light. Every song uses them as its accents, exactly.
2. **The expression words.** Your song's 3 to 4 expressions from section 0, where the story naturally calls for them, in exact wording and colour, readable for at least 4 s. There is NO row or arch of nine lights growing across the concert (Anthony, 2026-12-02: "I dont want that"). Do not show one.
3. **Typography**: Cormorant Garamond (titles, expression words) and Jost (small capitals), as on the cards.
4. **Bookends**: the same opening title card style, the same bottom-left corner logo, the same Earth-to-emblem ending and end card (section 3).
5. **A gentle, luminous, hopeful tone.** No people. Love is shown through light, nature, symbols and the words.
6. **Motion language**: the camera always moves (slow drift or push-in at rest, bigger moves on builds, moves that start and land on the music). Effects follow the music as a whole, not every little sound (Anthony, 2026-12-02: "There doesn't need to be an effect for every single little sound, but it just needs to be cohesive and have effects based on the music."). Let the beat and phrasing carry the motion, let the main instruments and loudness shape the picture, change the scene with the sections, and save the big effects for the real musical moments (builds, climaxes, key sung lines). Fewer, well chosen effects that feel like one piece beat many small reactions.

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
4. **How the music drives it**: a few lines on how the music shapes the picture (pulse, main instruments, loudness, sections) and which musical moments get the big effects. Cohesive, not an effect for every sound.
5. **Camera**: the moves per section.
6. **Bookends**: how the title card hands into your world, and how your world gathers into the Earth for the ending.
7. **How it differs** from the songs before and after, and what it shares with the whole concert.
8. **Three concept stills** at 1920x1080, drawn by your own new code (opening of the world, the biggest moment, just before the ending), saved as JPEG under 400 KB each at `project-docs/concert-bible/songs/sNN/still-1.jpg` to `still-3.jpg`. The repository ignores .jpg and .png files, so add them with `git add -f`.

Then build your 1080p60 film code, but render the full film only after the coordinator posts on your PR that Anthony approved this song's film (his direction, 2026-12-02 evening; Song 3 is the only one approved so far). Short tests of a few seconds are fine. Upload it as the sNN-preview Actions artifact and save it to Drive with its link in your PR. The coordinator puts designs, stills and videos on the Concert Planner, where Anthony gives notes; it relays them to you. No 4K until he approves a video.
