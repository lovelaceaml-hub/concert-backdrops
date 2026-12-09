# Concert bible

Healing Concert, LV Zion, Las Vegas, December 6, 2026. This is the one guide for every chat building a film (Claude, Codex, Antigravity): the rules, the craft and the shared setup. Anthony's own words win over this page. His edits on the Concert bible tab of the [concert planner](https://claude.ai/artifact/1SAvCedZLDEPTJzr1kChaj) are copied here, and each new direction goes into the section it belongs to, in his words with the date. Earlier versions are in [the archive](../archive/CONCERT-BIBLE-2026-12-04.md).

## 1. The aim

- **Songs 1 to 9 are about the campaign**, *The Words of Mother's Love That Bring Peace* (https://heavenlymotherslove.org/en), each told in its own world.
- **Songs 10 and 11 are about the Church of God.** They can be epic, with a sparkle choir, orchestra and people of light, and can cut faster. Heavenly Mother is not shown as a figure.
- **Every film should move people.** Anthony, December 4: "Visually it looks great but the video is really boring. It barely has any effects. It needs emotion. It needs to be dramatic. There needs to be climax and low moments."

## 2. Core rules

1. **Real 3D.** Every frame comes from a moving 3D scene: no AI images or video, flat layers, panned stills or stock clips.
2. **Show people living out the words in all eleven second-round films.** Anthony, December 5, asked for “people like models of lines and sparkls” and for the theme to be heavily based on the Words of Mother’s Love website. Stage a recognizable gesture between people in the song’s own world. Give the recipient time to respond. The guide and choir carry this idea through Song 11 without expression lettering.
3. **The camera keeps moving:** nearly still in the low moments, big eased moves at the builds and climaxes, no jitter. Cuts land on strong downbeats and shots last at least 4 seconds (Songs 10 and 11 can cut faster).
4. **Nine expressions in their own colours**, carried through the whole film (`engine/p3d/words.py` holds the engine's copies):

   | Expression | Colour | Phrase (exact wording) | Meaning |
   | --- | --- | --- | --- |
   | Greeting | #FF4B5A | How are you? | a warm hello, the first phrase to peace |
   | Gratitude | #FFAF4C | Thank you. It's all thanks to you. You've worked hard. | thanks for small efforts and kindness |
   | Apology | #FFCD01 | I'm sorry. It must have been hard on you. | understanding the other first, reaching out humbly |
   | Inclusiveness | #28BB4A | It's okay. I understand. | embracing others' faults |
   | Concession | #3DB4FF | Please, after you. | yielding when you are in a hurry |
   | Respect | #637AFF | I'd love to hear more about your thoughts. | listening when opinions differ |
   | Encouragement | #A768FF | I'll pray (or root) for you. Everything will go well. | support in a hard time |
   | Consideration | #FF56AA | Can I give you a hand with anything? | noticing others and offering help |
   | Compliment | #304D9B | You're amazing. You're doing great! | praise that warms two hearts |

5. **Bright but comfortable.** Peaks go warm gold and cream, with no white-out and no strobing (at most three flashes a second): the films play behind performers in a dark hall.
6. **Music only.** No added sound effects.
7. **1920 x 1080 at 60 frames a second** while a film is in progress; 3840 x 2160 at 60 once Anthony approves it.

## 3. The emotional arc

Before changing a film, write its arc in the song's plan: each section of the music (sync data in Drive, Status/Sync) with its time, its energy from 0 to 1, and what the light, camera, effects and words do. Aim for at least two low moments and two climaxes, with the last climax the biggest.

| Part | Light | Camera | Effects | Words |
| --- | --- | --- | --- | --- |
| **Low** (quiet verse, hush before a chorus) | dim and cool, one warm light | a slow push or drift | a little drifting grain | small and quiet |
| **Build** (pre-chorus, rising line) | gathers and warms | starts to travel and rise | sparkle thickens | the next word forms |
| **Climax** (chorus downbeat, key line, last chorus most) | a burst: bloom, rays, a wave of glow | a big move: crane, sweeping orbit, reveal of the whole world | the strongest together: glitter bursts, comets, hearts of light, nine-colour confetti | largest and boldest |
| **Release** | settles, warmer than before | glides on | sparkle clears | the word leaves |

Underneath is the campaign's story: **apart** (silent or hurting), **one word of mother's love**, spoken first and humbly, **warmth answers**, **peace settles and spreads** ("Where a mother's love reaches, peace settles"). Each element should serve one of these steps.

## 4. Effects from the study

Anthony's 26-video "Effects" playlist and the church's films were studied in [EFFECTS-AND-CAMPAIGN-REPORT.md](../research/EFFECTS-AND-CAMPAIGN-REPORT.md) (section 4 gives each effect's video and time). The effects are working parts in `engine/blender/fx.py`, mapped in `engine/blender/FX.md`. Build every film for Songs 1 to 9 from these, placed on its arc, and list each one's time in the PR. When a song has a better way to do the same job, use it and say so.

| Code | Effect | fx.py part | Where |
| --- | --- | --- | --- |
| S1, S2 | Sparkle in three sizes (far soft discs, fine grain, one to three sharp glints), its level following the arc | `sparkle_tiers`, `Stars` | all film |
| L1 | A light with a bright head and trail that travels from one thing to another | `Comet` | carrying each kind word from giver to receiver |
| L2 | Call and answer: one light brightens, another answers a beat later, then it spreads | `nearest`, `arc`, `stagger`, `spotlight` | the story's turn |
| L3, G3 | Warmth spreads from where a word lands and stays | `add_sweep` | after each word |
| C2 | Small, then wide: a close moment, then the camera pulls back to show how far it reached | camera keys | after each word |
| C3 | Parallax round one subject, near things sweeping past | `ring_of`, arcing camera | a climax |
| C4 | A reveal behind a passing object | `in_front`, `leaf` | once, to lift a look-alike stretch |
| S3, S5 | Glitter or lights gather into a heart, the emblem or a word; the sweep comes after both subjects are seen | `LightFigure`, `outline` | the last climax and the ending |
| W1 to W5 | Lettering: colour trails the writing, words rise in turn, the big line leaves first, solid letters under glitter, a dark patch behind small type | `Line` (`write`, `rise`, `drop`, `leave`) | every word |
| G2, G5, D1 | Paler with distance, warmer (not whiter) when brighter, near, subject and far layers | materials, lights | every shot |
| C5 | One shape kept through a change (same place and size) | camera and object keys | the ending into the emblem |
| M1 | The song's lows, builds, climaxes and releases as one curve that light, camera, sparkle and word size follow | `Arc`, `swell` | every film (section 3); the `climax` proof is the worked example |
| S5 | A burst of glitter on the downbeat with fine dust and rays in it, then a sweep across the foreground | `Burst` (`dust`, `spokes`) | chorus downbeats |
| Wave | A wave of glow rolls out from where a word lands and leaves the place warmer | `add_wave` with `add_sweep` | a climax; after a key word |
| Confetti | Paper confetti in the nine colours with gold leaf among it, thrown or falling | `Confetti` (`release`, `fall`) | climaxes of the bright songs; a quiet fall in a low |
| L8 | Light breaks through: soft shafts cut by the subject | `Rays` | behind the hero object at a climax; over the Earth's rim |
| L8 | Real light in real air: shafts cut into bands by trees or any object, a sun you can see, violet shadows, a light that warms from mauve to gold | `haze` | a wood, a field at sunrise, any dawn (the `rays` proof) |
| S3 | Tens of thousands of gold grains gather over real letters, let go and gather into a shape | `Gather` (`grain`), `text_points`, `shape_points`, `Letters` | titles, phrases, the halo of a build |
| Silk | A ribbon of glitter: strands, a bright core, a loose veil of dust, knots, flashes on the bends | `Silk` | gold round a title; a ribbon that carries a word |
| Letters | Lettering as an object: real depth, a lit face, gold-leaf sides, mirrored in water | `Letters` | a phrase that stands in the world |
| Hero | A round paper heart lantern lit from inside: dye, cane hoops, gold wires and fittings, a silk tassel, a flame seen through the paper | `lantern_heart` | the heart of Songs 1 to 9 |
| Sky | A night sky that is never plain black: a band of cloud in deep colours, stars in three sizes | `galaxy` | every night scene; space behind the Earth |
| Streamers | Ribbons thrown with the confetti | `Streamers` | climaxes of the bright songs |
| S6 | Large soft flakes near the lens | `Flakes` | depth in any shot |
| Flourish | A flourish under a word, curling gold lines, dotted lines bending to a star | `flourish_path`, `curl_path`, `Filament`, `Dotted` | titles and key phrases |
| L6 | The real Earth, lit: true continents, city lights on the night side, a blue rim of air, the sun over its edge, sparkle where people live, lights crossing the sea | `Earth` (`voyage`, `thread`, `pillar`) with the maps in `assets/earth` | Songs 9, 10 and 11 |
| L9 | Still dark water that draws each light into a broken path | `water` | lakes, lanterns, reflections |
| D2 | Paper that lets light through; gold leaf | `paper(through, fibre)`, `gold` | lanterns, backlit hearts, gilded rims, foil |

Also available: L4 light across a fold, L6 a glowing rim on the Earth, L7 star glints on one to three chosen lights, L9 a broken warm reflection on water, S4 sparkle on surfaces and moving lines, S6 a soft flake near the lens, C6 the subject seen through an opening, D3 staggered arrivals, M2 a contact landing on a chosen hit, M3 overlapping actions. Leave out dashboards, interface panels, pixel grids, colour-cycling gradients and dotted networks.

The study was written before December 4 and leans calm; where it does, section 3 wins. Loudness and sections drive the big things (light, camera range, sparkle), not only small motion (its M4). The camera slows for words only for small type in the lows; at a climax the word rides the big move (its C1). Only the patch right behind small type goes calm (its S2). From the church's videos take the deep blue and gold, the lit Earth, glitter that forms things and light breaking through, at full strength on the big moments.

Anthony, December 5, on the camera and the campaign images: “The camera needs to fly.” Let one person's gesture start the move. Follow what they give through near leaves, light, water or bubbles, then show the person who receives it. Reserve the widest reveal for the rise in the recording. A reading has its own quiet position and a complete hold. Song 11 makes the journey through gestures and light between its bookends.

## 5. Words

- **Lettering is made with `fx.Line`** (`write`, `rise`, `drop`, `leave`) rather than a plain fade. Give each expression its own entrance and each song its own treatment.
- **One piece at a time:** the name, the phrase, part of the phrase or the meaning in a few words, in the campaign's exact wording, rather than the same name-over-phrase stack. Let the world write it in its own material: starlight, ripples, grain, petals, light through mist.
- **Composed like the scene:** strong scale contrast, letters following a curve or the horizon, spaced-out names, the phrase in a lighter italic. Cormorant Garamond with Jost or Outfit, cream with the expression's colour. Small in the lows, large at the climaxes. Set on a dark patch beside the subject, not over it or on a bright reflection.
- Other languages can echo a word as quiet accents (고마워요, Gracias, Merci).

## 6. The look

Aim for what Anthony called "extremely high quality detailed top level beyond professional". On December 4, about the learned effects and everything built from them: "make sure they are high quality high fidelity highly dynamic, high depth, luxurious, maximum effort and design and details and features. i dont want cheap designs". The same day, on seeing the paper lanterns afloat on dark water (the `lamps` proof): "that quality is SO good" and "Make ALL the models and effectrs to that quality and fidelity". That shot is the bar: a real object built part by part from real materials (paper that lets its flame through, wood, gold leaf), lit by its own light, mirrored in a real surface, seen through a lens that focuses. Later that day, shown the first climax, flourish, gather and confetti proofs: "these are what i mean by cheap. effects and design looks so basic and lazy." What those frames had in common, and what to avoid: flat cut-out shapes, flat glowing type pasted on, dots all of one size, thin glowing lines on black, a bare floor. Then: "I need you to go over the research and videos and learn the effects in great detail. then make them to the highest possible fidelity. do not hold back but make them to the highest professional 3d animated level." And, sending frames of the playlist's own videos (Holy Is Today, To Where Father Is, Between Light and Darkness, the star figures): "Here are refernces that you should make beyond incredible with 3d rendering. do not hold back. render it in a quality that is immanulate. create great depth. make it comprehensively dynamic. breathtakingly cinnematic". What the references have that the cheap frames lacked: fineness and number (tens of thousands of fine grains, not a few hundred dots), a real Earth and a real sky, light with a source you can see, and three depths in every frame. The study of each video (frames and a written analysis) is in the Drive folder under Research, Effects playlist research.

- detail where the eye lands; near, subject, far and sky layers; warm motivated light against a cool world, spilling onto real textures (paper fibre, wax, water, grain); life in the air at several depths;
- the campaign's colours (warm cream, coral and rose, orange and gold, sunny yellow, leaf green, lavender, sky blue) with the nine expression colours carried by the song's own things;
- love shown in the world: hearts formed by light or the song's things, two lights meeting and glowing brighter, the emblem's two hearts holding the globe echoed in light;
- the campaign's objects where they fit, as crafted 3D: the flower-sealed envelope, speech bubbles of kind words in many languages, confetti stars, real blossoms and leaves, puzzle pieces;
- hushed and sparse in the lows, full and bold at the climaxes, without clutter.

Signs a frame needs more work: primitive shapes, flat or grey light, a muddy palette, large empty areas, a lost subject, floating flat cards, small or covered words, a decorative flower the story does not need (above all the spiky kit carnation), another song's props. Drifting things (papers, petals, glitter, motes) move smoothly, each on its own heading and sway, not jagged and not all one way.

## 7. Opening, corner logo and ending

- **Opening:** the camera travels through the song's own world from the first frame. The concert title (emblem, "HEALING CONCERT", "The Words of Mother's Love", "That Bring Peace", "LAS VEGAS") holds over it, then its words dissolve and gather into the song title (large; a long title on two lines, the second in italic; a thin gold rule). This is Song 11's way of opening, in the song's own look. No date or time.
- **Corner logo:** bottom left, the emblem about 9% of the picture's width (about 170 pixels at 1080p), the song title beside it in white Cormorant Garamond with "The Words of Mother's Love That Bring Peace" beneath. Shown now and then, clear of the subject and the words.
- **Ending:** the film stays in its own world. Its central things line up and become the emblem where they stand (C5) while the scene brightens into the promo's pastel day, then the emblem rises into the promo's bright pastel end card, settling before the 15-second hold. No repeated shot, no cut to a different stage, no date or address. Method: `tools/nine_colours_minor/finale.py`.

## 8. Song by song

| Song | Expressions | World | Builder and route | Effects to add (study section 6 has more) |
| --- | --- | --- | --- | --- |
| 1 All You Stars of Zion | Greeting, Compliment, Encouragement | Two films stand side by side until Anthony chooses: Codex's Amber Across the Clouds, and the Paper Stars film on the ModernGL route. Anthony, December 5, asked which song to make whole first: "Song 1"; he chose "Paper stars" (a blue-hour sky of folded paper stars lit from inside, the glow passing star to star, rising to a gold sunrise at the last climax) and "Whole film now". Paper Stars: `tools/mgl/stars.py` with every time and number in `tools/mgl/presets/stars.json` | Codex, its own machine (Amber); Claude cloud with the parallel GitHub render (Paper Stars) | L2 star answers star, S1, C2 into a whole sky; Paper Stars adds L1 comets carrying each word, L3 warmth that stays, C3 round the Compliment star, C4 behind a passing star, S3 a heart of stars round the sunrise that becomes the emblem, S5, L8 |
| 2 The Rose | Inclusiveness, Respect, Encouragement | a moonlit rose garden, or the study's rose with one creased petal in an opened gift box | Codex, its own machine | L4 across the petal, C3 round the crease, a coral ribbon writing the phrase |
| 3 I Reminisce About Your Love | Gratitude, Apology, Inclusiveness, Consideration | the lamp-lit keepsake table; letters fold into birds and carnations | Codex Cloud | nine-colour birds from the start, L1 gold thread with a coral flower-sealed envelope, L4 on the heart's fold, C4 page-edge reveal (4:20 to 5:10), C5 heart and birds become the emblem |
| 4 I'm Sorry, Please Forgive Me | Apology, Inclusiveness, Concession, Respect | rain on a still lake before dawn, easing until the lake is still | Claude, GitHub Actions | L3 and G3 warm water spreading from where the rings meet (1:04.6, found by the camera at 1:16), S4 on the ring crests, W5 small line off the moon path, G2 ridges by tone, C6 Earth through the water hearts, L6 rim, C5 into the emblem |
| 5 God Bless You! | Greeting, Encouragement, Consideration, Compliment | the daytime film: clear bubbles of kind words in many languages rising over daisies | Codex, its own machine | L2 bubbles answering, D3 staggered, S5 sun through them in the nine colours |
| 6 Heavenly Mother Tells Us to Be Grains | Concession, Consideration, Respect | a golden grain field at morning; grain falls, sprouts and grows | Claude cloud (PR 182) | L1 comet with the falling grain, L3 warmth that stays, C3 round the hero ear at a climax |
| 7 May No One Ever Feel Lonely | Greeting, Consideration, Respect, Concession | lanterns on a golden lake at dusk drift alone, find each other and form a heart | Claude cloud | each word's colour in its lantern's glow and rim on the water, L2 and M3 one lantern yields so another passes, S5 the pair before the crowd, L6 globe rim, the heart as the emblem's orange and rose hearts |
| 8 Out of Heaven, Favor From God | Gratitude, Compliment, Encouragement | open; the study suggests a well of stone bowls overflowing one into the next, flowers opening at the rims | Codex, its own machine | L9 reflection carried bowl to bowl, D3, S3 the bowls form the two hearts from above |
| 9 Let's Save the World | Greeting, Gratitude, Inclusiveness, Concession | the puzzle Earth: kind words click pieces in until the seams fill with light | Codex, its own machine | G3 light filling the seams, C6 the view through the missing piece, S3 the hearts closing round the Earth |
| 10 Our Mother Saves the World | | Preserve the *Procession* lake title sequence, closing card and starlight Jerusalem. Anthony, December 7, described the city as “A city made of starlight, with pearl gates and a river emerging from the same particles as the awards”. At galaxy scale the center is light. Fly through the spiral arms to reach it. The opening flight is already moving when the cards give way. Background honors are glowing outlines. Selected awards turn solid and hold through their musical phrase. Keep the choir and orchestra in their performance environment. | [First Light · Spiral Homecoming, December 7](../../production/FirstLightHome/README.md) | The Almighty God choir and the Church’s award films guide the on-screen treatment. |
| 11 Almighty God Who Knows the Future | | the journey to Zion; the Earth becomes the emblem on the final chord | Claude cloud, interview in progress ([S11-NEXT-CUT.md](../production-system/S11-NEXT-CUT.md)) | one leader at 1:40 and 2:26 (G6, L2), sparkle people as in video 24 at 5:10, S4 on the Earth, L6 sunrise rim at 4:01 |

**First-round films (December 5).** On Anthony's word (section 9, item 8), all eleven songs have a first-round film on the ModernGL route (`tools/mgl/stars.py` and `s02.py` to `s11.py`), delivered by 06:16 UTC beside the films in the table and replacing none of them. Song 10's first-round film is a sparkle choir and orchestra with the Earth receiving their light, guided by the church's videos 19, 20 and 24. Songs 5, 8, 9 and 11 were built by Codex from the song briefs, then checked on Linux, fixed where a check failed and rendered in the ModernGL chat. The first round is complete; the second round waits for Anthony's notes. Each film's state and its notes for the second round are on the [status page](../production-system/PROJECT-STATUS.md).

## 9. Making a film

1. **Design and look with the studio** ([STUDIO.md](../../STUDIO.md)): a still after each change, then the check, a sheet and a clip.
2. **Pass the film check before rendering** (`python3 tools/film_check/filmcheck.py check --film engine/blender/sNN_film.py`). It passes when, from the quietest 8 seconds of the music to the loudest, the camera moves at least 3 times as much and the light is at least 2 times as strong, and all lettering is `fx.Line`. It also reports reading time, cuts, stops, key moments and colours. Paste its Drama section into the PR, with a sheet and a clip of the biggest climax.
3. **Render on the song's route** (section 8). Codex tasks render on Codex's own machines rather than GitHub Actions. The Concert kit (`tools/kit`, PR 185) runs the parts and the finish. GPU work can use Anthony's Mac: check the one-minute load first, prefer the cloud above 50, run with `nice -n 19`, and pass `pipeline/render.py` its local flag.
4. **New effects are made in the cloud.** Building, test-rendering and proofing new parts for `engine/blender/fx.py` (`tools/fx_demo`) happens in a Claude cloud session (environment "Church media"), on a pushed branch, not on Anthony's Mac. Anthony, December 4: "this should be made and learned in cloud session, not local rendering".
5. **A faster route is on trial: the ModernGL shot kit** (`tools/mgl`, [README](../../tools/mgl/README.md)). Anthony, December 4: "unfortunately i dont have the time for full blender models. i need to get through these videos faster." A scene is one Python file drawn on cloud CPU with no new spending; `bash tools/mgl/shot.sh NAME` renders it at 1920 x 1080, 60 frames a second. Core rule 1 still holds: built geometry, light and a moving camera, never stills. His bar for it: "clear depth as the camera moves, materials that respond to light, and an effect that changes the scene at a deliberate moment", and "Don't just add bloom or more particles." Two test shots (a hall of lamps, a flight of paper cranes) are with him for review. On December 5, seeing they were 8 seconds each, he said: "I thought you were making the whole song. Will it be faster if you use GitHub?" It is: a whole film is rendered in parallel parts by the `ModernGL film` job (`.github/workflows/mgl-film.yml`, started by changing `tools/mgl/request.json` on a working branch; parts and film stay in the private Drive folder). He chose Song 1 as the first whole film on this route (section 8). No other song moves to it until he says so.
6. **Keep renders moving:** rerun failed parts, restart stopped workers, and watch each film until it is in Drive.
7. **Deliver** videos for Anthony to the top of the Drive folder **Concert Backdrops - Songs** (`tools/drive_sync.py put FILE`, no `--path`); working files go in the song's own folder. Put the link, frames and notes in the PR and the planner.
8. **First round before second takes.** Anthony, December 5, after Song 1's Paper Stars film needed three renders: "I need you to just go through all the songs first because we don't have time to keep doing takes. Then after first round of all songs can start second round." Each song gets one first-round film (one draft to look at, one full render) before any song gets a second take; a render is repeated in the first round only when its automatic check fails. Notes for the second round are kept in the song's PR. Asked the same day which songs and at what pace, he chose "Gaps first, then all" (Song 10, then Song 6, then new films for 2, 3, 4, 5, 7, 8 and 9, Song 11 last; the films other chats delivered stay beside the new ones and nothing is replaced) and "Several at once" (helpers build three or four songs side by side on the ModernGL route, `tools/mgl`, and the renders run on GitHub one after another). Before a render each film passes `tools/mgl/drama.py`, the same drama test as the film check. Later that day: "Any helpers that you need use codex sol 6.2 medium". The Claude chat cannot start Codex itself, so he chose "Keep six, Codex for the rest": the six helpers already building Songs 10, 6, 2, 3, 4 and 7 finish, and Songs 5, 8, 9 and 11 are Codex tasks he starts from the briefs in [tools/mgl/FIRST-ROUND-SONGS.md](../../tools/mgl/FIRST-ROUND-SONGS.md).
9. **Second round, handed to Codex.** Anthony, December 5, once all eleven songs had a first-round film: "give me a hand off to give to codex to continue enhancing and fixing the versions". He chose all eleven songs, the name "NN Title - ModernGL second round - 1080p60" with the first-round films kept beside them, and for rendering: "can use codex renders and github". The handoff is [tools/mgl/SECOND-ROUND-HANDOFF.md](../../tools/mgl/SECOND-ROUND-HANDOFF.md): one Codex task for each song, weakest first (8, 11, 4, 7, 1, 6, 10, 2, 3, 5, 9), one draft and one full render each, his notes first, then wait for his review.
10. **Versions:** finish the version Anthony asked for, then wait for his review before starting a newer one, even one that passes the film check. Anthony, December 4, when Song 4 started v4 while v3 was being finished: "No I don't want you to continue. I just wanted you to finish that last work." A render he has started keeps going until the film is in Drive (December 3 night: "Every single chat working on it must continue to finish it").

11. **UHD concert films, December 5.** Anthony asked for all eleven existing films at 3840 × 2160, 60 fps. His references show people traced in gold against deep blue space and figures emerging above lavender clouds. Refine choreography, camera course, depth, typography and materials. Compare a passage against the last master, inspect the actual moving result and then render in the authorized cloud. Keep the new silent and scored films alongside earlier rounds. Retain attribution with every imported asset.

## 10. Shared setup

- **Drive:** `tools/drive_sync.py` lists, gets and puts files with the `GOOGLE_DRIVE_OAUTH` secret (GitHub) or environment variable (Claude cloud "Church media"). A song's chosen recording in `project-docs/production-system/catalogs/songs.json` can be downloaded even when it is shared from another account.
- **Music sync:** `tools/music_sync` and the "Music sync" cloud job give beats, sections, loudness and sung-word timing in Drive (Status/Sync). Word timing is copyrighted lyrics and stays in Drive; treat it as a suggestion until someone listens.
- **Playback** at the concert is not decided, so every film exports its section markers for show software (`cues.csv`) and the live engine (`cues.py`).
- **Git:** commit as `lovelaceaml-hub <281993171+lovelaceaml-hub@users.noreply.github.com>`, keeping secrets, lyric text and video out of commits and logs.
- **Tools:** Blender, the Three.js preview, Remotion, Video Shotcraft and the Blender MCP stay set up and reusable. Build on the current engine rather than replacing it.

For this UHD pass, Anthony specified “People must be sparkling figures like the attached photo” and asked for the research on “text and words and transitions.” Put the stars on the people, let the location show through their clothing and keep the hand movement legible when the camera travels. Time the build to the recording. Give one thought the frame at a time. Set the saying into the world, clear it for the receiver’s gesture, then introduce the concise meaning at its own depth. Keep the longer everyday examples in the action. Hold each complete reading for at least 240 frames at 60 fps. [Playlist study](../research/EFFECTS-AND-CAMPAIGN-REPORT.md#44-words-and-typography)
