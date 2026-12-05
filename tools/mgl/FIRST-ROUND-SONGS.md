# First-round films on the ModernGL route: one brief per song

Anthony, December 5: "I need you to just go through all the songs first because we don't have time to keep doing takes. Then after first round of all songs can start second round." The same day: "Any helpers that you need use codex sol 6.2 medium".

Songs 10, 6, 2, 3, 4 and 7 were already being built by helpers inside the Claude chat when he said it. Songs 5, 8, 9 and 11 are for Codex tasks (Sol 6.2, medium). For each, paste this one line into a new Codex task, with the song's number in place of N:

```text
In lovelaceaml-hub/concert-backdrops, on branch claude/moderngl-shot-kit-17964256407020, read tools/mgl/FIRST-ROUND-BRIEF.md and the "Song N" part of tools/mgl/FIRST-ROUND-SONGS.md, then build that song's first-round film exactly as they say and open the pull request they ask for.
```

The Claude chat that runs the round checks each pull request, takes the files in, and starts the cloud renders one after another (one small draft, then the full film, saved to the private Drive folder).

Every one of these films stands beside the films already delivered for its song and replaces nothing. Do not touch any other song's or route's files.

## Song 5

"God Bless You!". Shot name `s05` (`tools/mgl/s05.py`, `tools/mgl/presets/s05.json`, `tools/mgl/plans/s05_plan.py`).

- Choir and orchestra. Timing in Drive under `Status/Sync`: "05 God Bless You! (concert recording)" (use this one if it has loudness data), "05 God Bless You!" and a sung-guide folder (lyric timing only, private). The catalog's recording is Drive id `1sc19zSxMPDEI5bxaaoiCVx7rndRY-F_D` (about 153.1 s). Film length: the recording your timing was measured on, rounded, plus the 15 s hold (about 153 + 15 = 168 s). Report the recording's id and length.
- Expressions: Greeting (#FF4B5A, "How are you?"), Encouragement (#A768FF, "I'll pray (or root) for you. Everything will go well."), Consideration (#FF56AA, "Can I give you a hand with anything?"), Compliment (#304D9B, lettered in the lighter #6F8CFF, "You're amazing. You're doing great!").
- The bible's world: "the daytime film: clear bubbles of kind words in many languages rising over daisies". Effects to draw on: bubbles answering one another, arriving staggered, the sun through them in the nine colours. No people or hands. This is the one daytime film: bright, but keep the lows softer and shaded (cloud shadow, early light) so the drama test passes, and keep peaks cream, never white.
- A suggested shape, yours to improve: early morning in a meadow, dew, low mist; daisies built part by part (ray petals with a curl and veins, a domed yellow centre of many florets, hairy stems, leaves) from lens-close to the horizon; one clear soap bubble rises from the grass, a true thin film (rainbow sheen that shifts with the view, a mirror image of sky and meadow, a bright rim, a slight wobble), and inside it a kind word floats as light; a second bubble answers; with each build more rise, staggered, each carrying one expression's colour; the camera rises with them from the grass to above the meadow; at the last climax the sun stands behind hundreds of bubbles and throws the nine colours across the daisies. Words in other languages as quiet accents inside bubbles may use only Latin letters (Gracias, Merci, Danke, Grazie, Obrigado): the kit's type has no other scripts. Ending: the bubbles gather into the emblem's two hearts round a globe where they are as the day turns pastel.
- Nothing may pass close to the lens quickly: bubbles rise ahead of the camera, never through it.

## Song 8

"Out of Heaven, Favor From God". Shot name `s08` (`tools/mgl/s08.py`, `tools/mgl/presets/s08.json`, `tools/mgl/plans/s08_plan.py`).

- Orchestra only, no singing. Timing in Drive: `Status/Sync/08 Out of Heaven, Favor From God (ensemble, backdrop timing)`. The catalog's recording is Drive id `11x03zfwMq51wk7T8Z6sL25QGlrunU1Xn` (about 209.1 s). Film: 209 + 15 = 224 s.
- Expressions: Gratitude (#FFAF4C, "Thank you. It's all thanks to you. You've worked hard."), Compliment (#304D9B, lettered in #6F8CFF, "You're amazing. You're doing great!"), Encouragement (#A768FF, "I'll pray (or root) for you. Everything will go well."). Show a long phrase one part at a time.
- The bible's world: open; "the study suggests a well of stone bowls overflowing one into the next, flowers opening at the rims". Effects to draw on: a reflection carried from bowl to bowl, things arriving staggered, the bowls forming the two hearts seen from above. The older palette for this song: royal purple, crimson and gold. No people or hands.
- A suggested shape, yours to improve: night on a terraced hillside garden; a cascade of carved stone bowls (lathe-turned, chiselled rims, moss, gold leaf in the carving), each holding still water that mirrors the sky; from high above one thread of golden light falls into the top bowl, the water glows, brims and overflows in a thin lit stream into the next bowl, and so on down the hill with the music, each bowl waking in turn; where the water reaches a rim, flowers open (built petal by petal) in the three expressions' colours; the camera starts close and nearly still on the dark top bowl, follows the light down, and at the builds rises to show terraces of bowls; at the last climax, from above, the lit bowls and streams are seen to form two hearts and light pours from the sky into all of them. Ending: the two hearts of bowls become the emblem's two hearts round a globe of light where they lie as the night turns to pastel day.
- Water and stone are the film: true reflections (the kit has a mirror; see `hall.py`), ripples that move them, wet stone that answers the light, falling water with depth and soft blur, mist where it lands.

## Song 9

"Let's Save the World". Shot name `s09` (`tools/mgl/s09.py`, `tools/mgl/presets/s09.json`, `tools/mgl/plans/s09_plan.py`).

- Piano solo, no singing. Timing in Drive: `Status/Sync/09 Let's Save the World (soloist, backdrop timing)` (the sung-guide folder is lyric timing only, private). The catalog's recording is Drive id `1u4LgRODeqrMaKpdMDjkAVinLjF9QW2-l` (about 275.7 s). Film: 276 + 15 = 291 s. It is a long film: keep a full-size frame at 2 seconds or less.
- Expressions: Greeting (#FF4B5A, "How are you?"), Gratitude (#FFAF4C, "Thank you. It's all thanks to you. You've worked hard."), Inclusiveness (#28BB4A, "It's okay. I understand."), Concession (#3DB4FF, "Please, after you.").
- The bible's world: "the puzzle Earth: kind words click pieces in until the seams fill with light". Effects to draw on: light filling the seams, the view through the missing piece, the hearts closing round the Earth. No people or hands.
- Codex already made a Song 9 film on branch `codex/s09-puzzle-earth` (the p3d engine). You may draw on its ideas and timings; this one is a new scene on `tools/mgl/kit.py`.
- Earth maps are in the repository: `assets/earth/` (`day_8192.jpg`, `land_4096.png`, `night_4096.jpg`, `cities.npy`). The cloud render machines have the repository, so read them from there (scale them down when the scene is built; an 8192 map need not go to the card whole).
- A suggested shape, yours to improve: deep space, quiet; the Earth as a globe of thick puzzle pieces (real pieces with interlocking knobs, bevelled edges that catch a rim of light, the map printed on their faces, a card-like body seen at the edges), with many pieces missing and dark; pieces drift in the dark around it, turning slowly; on the piano's phrases a piece glides home and clicks in (eased, with a small settle), and light runs along the seams from that piece; each expression's colour arrives as the seam light of a region; a passage looks out through a missing piece from inside (warm light within); at the builds several pieces come home in a staggered run and the camera sweeps round the globe; at the last climax the final piece goes in, every seam is lit, and sunrise breaks round the Earth's rim. Ending: two hearts of light close round the finished Earth and it becomes the emblem (two hearts holding a white globe) as space turns to the pastel day.
- Pieces in flight come from ahead and to the side, never from behind the camera, and never close across the lens.

## Song 11

"Almighty God Who Knows the Future". Shot name `s11` (`tools/mgl/s11.py`, `tools/mgl/presets/s11.json`, `tools/mgl/plans/s11_plan.py`). Start this one last.

- Choir and orchestra; the concert's finale. The catalog's recording is Drive id `108zDtdB4X189DOwsZn-K9p548nERubLG` ("11 Almighty God Who Knows the Future (choir, backdrop timing)", about 268.2 s). Look for a Song 11 folder under `Status/Sync`; if there is none, measure the recording yourself as the shared brief says. Film: 268 + 15 = 283 s. Keep a full-size frame at 2 seconds or less.
- Read `project-docs/production-system/S11-NEXT-CUT.md` first: it holds Anthony's own scene-by-scene wishes for this song from his interview. Follow his wishes where this kit can; say in your hand-back which ones you could not meet. The existing Song 11 film (Blender) and that plan stay as they are.
- No expressions are assigned in the bible: no expression lettering. Words are the opening title, the corner logo now and then, and the end card. The nine colours may travel as light.
- The bible's world: "the journey to Zion; the Earth becomes the emblem on the final chord". Effects to draw on: one leader of light going ahead at the two big builds, sparkle people (figures made of thousands of glittering points, allowed in Songs 10 and 11), sparkle on the Earth, a sunrise rim late in the song. The catalog's world: emerald Earth, Zion terraces and churches as lights across the world, rivers of people of light, a blue sparkling choir and orchestra, gold instruments.
- Earth maps are in the repository: `assets/earth/` (`day_8192.jpg`, `land_4096.png`, `night_4096.jpg`, `cities.npy`).
- A suggested shape, yours to improve: night over the Earth; lights wake city by city (from `cities.npy`) and from each a thread of light sets out; the threads become rivers of sparkle figures crossing land and sea toward one place, with one brighter leader ahead; the camera travels with a river, low and fast at the builds, high and still in the lows; they arrive at terraces of light (Zion) where a choir and orchestra of blue and gold sparkle figures stand; the last climax is the whole Earth ringed with rivers of light and sunrise on its rim. Ending: on the final chord the Earth becomes the emblem's white globe, held by two hearts made of the gathered light, and the scene turns to the pastel day.
- Songs 10 and 11 can cut faster than the others, but every cut still lands on a strong downbeat.
