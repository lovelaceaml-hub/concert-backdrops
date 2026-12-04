# Concert bible: the rules for every concert film

Healing Concert, Las Vegas, December 6, 2026. This is the one rulebook for every chat building a film (Claude or Codex), rewritten on December 4 from all of Anthony's directions and the effects study. Where anything else in the repository disagrees, this page wins, and Anthony's own words win over this page. The full older bible, with every direction quoted in his words as it arrived, is kept as history in [archive/CONCERT-BIBLE-2026-12-04.md](../archive/CONCERT-BIBLE-2026-12-04.md).

Anthony can edit this bible himself on the Concert bible tab of the [concert planner](https://claude.ai/artifact/1SAvCedZLDEPTJzr1kChaj). His edits there win and are copied back here.

## 1. What the concert needs

- **Songs 1 to 9 are about the campaign**, *The Words of Mother's Love That Bring Peace* (https://heavenlymotherslove.org/en). Each tells the campaign's story in its own world.
- **Songs 10 and 11 are about the Church of God.** They can be epic, with a sparkle choir, orchestra and people of light, and may cut faster on the music. Heavenly Mother is never shown as a figure.
- **Every film must move people.** Anthony, December 4: "Visually it looks great but the video is really boring. It barely has any effects. It needs emotion. It needs to be dramatic. There needs to be climax and low moments." Beautiful but flat is a failure.

## 2. Hard rules

1. **Real 3D only.** Every frame is rendered from a moving 3D scene. No AI images or video, no flat layers, no still images with pans, no stock or playlist clips.
2. **No people or hands in Songs 1 to 9.** The only figures are the campaign's nine expression symbols, as small raised tokens in their colour beside their word.
3. **The camera never stops.** Nearly still in the low moments, big eased moves at the builds and climaxes, never shaky or jittery. Cuts are allowed on strong downbeats; every shot lasts at least 4 seconds. Songs 10 and 11 may cut faster.
4. **Every word readable, in frame, for 4 seconds** while complete, uncovered and inside the picture.
5. **Nine expressions, each in its own colour**, from the first minute to the last:

   | Expression | Colour | Phrase (exact wording) | What it means |
   | --- | --- | --- | --- |
   | Greeting | #FF4B5A | How are you? | the first phrase to peace: a warm hello |
   | Gratitude | #FFAF4C | Thank you. It's all thanks to you. You've worked hard. | thanks for small efforts and kindness |
   | Apology | #FFCD01 | I'm sorry. It must have been hard on you. | understanding the other first, reaching out humbly |
   | Inclusiveness | #28BB4A | It's okay. I understand. | embracing others' faults |
   | Concession | #3DB4FF | Please, after you. | yielding when you are in a hurry |
   | Respect | #637AFF | I'd love to hear more about your thoughts. | pausing to listen when opinions differ |
   | Encouragement | #A768FF | I'll pray (or root) for you. Everything will go well. | sincere support in a hard time |
   | Consideration | #FF56AA | Can I give you a hand with anything? | noticing others and offering help |
   | Compliment | #304D9B | You're amazing. You're doing great! | warm praise that warms two hearts |

   The engine's copies are in `engine/p3d/words.py`.
6. **Bright, never blinding.** Peaks go to warm gold and cream, never a white-out, and nothing strobes (no more than three flashes a second): the films play on a wall of light behind performers in a dark hall.
7. **Music only.** No added sound effects. No lyric text in Git (sung-word timing stays in Drive).
8. **Format.** 1920 x 1080 at 60 frames a second until Anthony approves a film; the show master is 3840 x 2160 at 60 only after that. No phone versions.

## 3. The emotional arc (every song)

Before changing a film, write its arc as a table in the song's plan: each section of the music (sync data in Drive, Status/Sync) with its time, its energy from 0 to 1, and what the light, camera, effects and words do there. A song has at least two low moments and two climaxes; the last climax is the biggest of the film.

| Part | Light | Camera | Effects | Words |
| --- | --- | --- | --- | --- |
| **Low moment** (quiet verse, the hush before a chorus) | dim and cool, one warm light | nearly still: a slow push or drift | few: a little drifting grain | small and quiet |
| **Build** (pre-chorus, rising line) | light gathers, colour warms | starts to travel and rise | sparkle thickens, soft discs arrive | the next word forms |
| **Climax** (chorus downbeat, key line, last chorus most) | a burst of light: bloom, rays, a wave of glow across the world | a big move: soaring crane, sweeping orbit, reveal of the whole world | the strongest at once: glitter bursts, comets, hearts of light, confetti in the nine colours | largest and boldest |
| **Release** | settles, but warmer than before | glides on | sparkle clears | the word leaves in order |

The story under the arc is the campaign's own: **apart** (silent or hurting), **one word of mother's love** spoken first, humbly, **warmth answers**, **peace settles and spreads** ("Where a mother's love reaches, peace settles"). Every element must answer "which step of the story is this?"

## 4. Effects: required, from the study of Anthony's "Effects" playlist

The study of his 26-video playlist and the church's own films is [EFFECTS-AND-CAMPAIGN-REPORT.md](../research/EFFECTS-AND-CAMPAIGN-REPORT.md) (section 4 has every effect with the video and second it comes from). The effects are built as working parts in `engine/blender/fx.py`; `engine/blender/FX.md` says which part does which. **These are not suggestions.** Every film for Songs 1 to 9 uses at least the following, placed on its arc, and its PR lists the time of each:

| Code | Effect | Part in fx.py | Where it goes |
| --- | --- | --- | --- |
| S1, S2 | Sparkle in three sizes (far soft discs, fine middle grain, one to three sharp glints) whose level follows the arc | `sparkle_tiers`, `Stars` | all film; a little in the lows, a burst at each climax |
| L1 | A light that goes somewhere: a bright head and a trail, from one thing to another | `Comet` | carries each kind word from the giver to the receiver |
| L2 | Call and answer: one light brightens, another answers a beat later, then it spreads | `nearest`, `arc`, `stagger`, `spotlight` | the story's turn (the word spoken, warmth answers) |
| L3, G3 | The light leaves it warmer: colour spreads from where the word landed and stays | `add_sweep` | after each word lands |
| C2 | Small, then wide: a close moment, then the camera pulls back to show how far it reached | camera keys | after each word |
| C3 | Parallax round one subject: near things sweep past fast | `ring_of` and an arcing camera | at least one climax |
| C4 | A reveal behind a passing object (partial cover, the scene continues behind) | `in_front`, `leaf` | once, to give a look-alike stretch its own event |
| S3, S5 | Glitter or lights gather into a heart, the emblem or a word; the sweep comes last, after both subjects are seen | `LightFigure` (glitter or constellation), `outline` | the last climax and the ending |
| W1 to W5 | Lettering: colour trails the writing then leaves; words rise in turn; the big line leaves first; solid letters under any glitter; a dark calm patch right behind small type | `Line` (`write`, `rise`, `drop`, `leave`) | every word (section 5) |
| G2, G5, D1 | Depth by tone (paler with distance), brighter means warmer not whiter, near / subject / far layers in every wide shot | materials, lights | every shot |
| C5 | Keep one shape through the change (same place and size) | camera and object keys | the ending into the emblem |

Also from the study: L4 light across a fold (paper, petals), L6 a glowing rim on the Earth, L7 star glints on one to three chosen lights only, L9 a broken warm reflection on water, S4 sparkle on surfaces and moving lines across open space, S6 a soft flake near the lens between reads, C6 the subject seen through an opening, D3 staggered arrivals, M2 one contact landing within one frame of one chosen hit, M3 overlapping actions. Use them where they fit the song. Never use dashboards, interface panels, pixel grids, colour-cycling gradients or dotted networks.

**Where the study is overruled by section 3** (it was written before the December 4 direction and leaned calm):

- Its M4 ("loudness drives only small secondary motion") is replaced: the music's sections and loudness drive the big things (light, camera range, sparkle level). Slow swells belong to the low moments.
- Its C1 (the camera "slows almost to a stop" for words) applies only to small type in the lows. At a climax the word rides the big move and still reads for 4 seconds.
- Its S2 note ("the space around a word goes calm") means only the patch right behind the letters (W5). The rest of the frame can burst.
- Its reading of the church's videos ("very few cuts, long holds, slow drift") is replaced by section 3: take their deep blue and gold, their Earth with light on it, their glitter that forms things and their light breaking through, at full strength on the big moments.

## 5. Words

- **Made with the lettering library.** All lettering (names, phrases, meanings) is `fx.Line`. A film's own plain fade-in is not allowed. Each expression in a song gets its own entrance, and no two songs use the same treatment.
- **Art, not captions.** Show one piece at a time (the name alone, the phrase alone, a part of the phrase, or the meaning in a few words), never the same name-over-phrase stack. Keep the campaign's exact wording. Let the world write the words in its own material: starlight, ripples, grain, petals, light through mist.
- **Composed.** Big scale contrast, letters that follow a curve or the horizon, generous spacing for names, the phrase in a lighter italic. Cormorant Garamond and Jost (or Outfit), in cream with the expression's colour. Quiet and small in the lows, large and bold at the climaxes. Never on top of the subject; on a dark patch, never on a bright reflection.
- Other languages may echo a word as quiet accents (고마워요, Gracias, Merci).

## 6. The look

Every frame looks like a top title-sequence studio made it (Anthony: "extremely high quality detailed top level beyond professional"):

- detail where the eye lands; depth in layers (near, subject, far, sky); warm motivated light against a cool world, spilling onto surfaces; real textures (paper fibre, wax, water, grain); life in the air at several depths;
- the campaign's colours: warm cream light, coral and rose, orange and gold, sunny yellow, leaf green, lavender and sky blue, with the nine expression colours carried by the song's own things all film long;
- love shown in the world itself: hearts formed by light or the song's own things, two lights meeting and glowing brighter, the two-heart emblem holding the globe echoed in light;
- the campaign's own objects where they fit, made as real crafted 3D: the flower-sealed envelope, speech bubbles of kind words in many languages, confetti stars and sparkles, real blossoms and leaves, puzzle pieces;
- rich and alive: sparse and hushed in the lows, full and bold at the climaxes, never cluttered, never plain.

Never hand in: plain primitive shapes, flat or grey light, a muddy palette, large empty flat areas, a subject lost in space, floating flat cards, small or covered words, the spiky kit carnation or any decorative flower that the song's story does not need, another song's props.

Things that drift (papers, petals, glitter, motes) move smoothly and naturally, each with its own gentle heading and sway. No jagged back and forth, and not everything marching one way.

## 7. Opening, corner logo and ending (every song)

- **Opening:** the camera already travels through the song's own world from the first frame. The concert title (emblem, "HEALING CONCERT", "The Words of Mother's Love", "That Bring Peace", "LAS VEGAS") holds over it, then its words dissolve and gather into the song title (large, a long title on two lines with the second in italic, a thin gold rule). Song 11's way of opening, not its look. No date or time.
- **Corner logo:** bottom left, the emblem about 9% of the picture's width (about 170 pixels at 1080p), the song title beside it in white Cormorant Garamond with "The Words of Mother's Love That Bring Peace" beneath. Shown now and then, never over the subject or the words.
- **Ending:** stay in the song's own world to the last frame. The song's own central things line up and become the emblem where they stand (C5), while the scene brightens into the promo's pastel day; then the emblem rises into the promo's bright pastel end card. Never repeat a shot, never cut to a different stage, never a hard switch, no date or address. It settles before the 15-second calm hold. Method reference: `tools/nine_colours_minor/finale.py`.

## 8. Song by song

| Song | Words | World | Builder and route | From the study: must add |
| --- | --- | --- | --- | --- |
| 1 All You Stars of Zion | Greeting, Compliment, Encouragement | open: study's idea is a blue-hour sky of folded paper stars, each a hope message lit from inside, the glow passing star to star | Codex, its own machine | L2 star answers star, S1, C2 into a whole sky of stars |
| 2 The Rose | Inclusiveness, Respect, Encouragement | moonlit rose garden, or the study's rose with one creased petal in an opened gift box | Codex, its own machine | L4 light across the petal, C3 round the crease, a coral ribbon writing the phrase |
| 3 I Reminisce About Your Love | Gratitude, Apology, Inclusiveness, Consideration | the lamp-lit keepsake table: letters fold into birds and carnations | Codex Cloud | C5 heart and nine birds become the emblem; L4 on the heart's fold; nine-colour birds from the start; L1 gold thread with a coral flower-sealed envelope; C4 page-edge reveal 4:20 to 5:10 |
| 4 I'm Sorry, Please Forgive Me | Apology, Inclusiveness, Concession, Respect | rain on a still lake before dawn; the rain eases and the lake goes still | Claude, GitHub Actions | L3 and G3 warm water spreading from where the rings meet at 1:04.6, found by the camera at 1:16; W5 small line off the moon path; S4 sparkle on the ring crests; G2 ridges by tone; C6 Earth framed through the water hearts, L6 rim, C5 into the emblem |
| 5 God Bless You! | Greeting, Encouragement, Consideration, Compliment | the one daytime film: clear bubbles of kind words in many languages rising over daisies | Codex, its own machine | L2 bubbles answering, D3 staggered, S5 the sun through them in the nine colours |
| 6 Heavenly Mother Tells Us to Be Grains | Concession, Consideration, Respect | a golden grain field at morning: grain falls, sprouts and grows | Claude cloud (plan in PR 182) | L1 comet following the falling grain, L3 warmth that stays, C3 round the hero ear at a climax |
| 7 May No One Ever Feel Lonely | Greeting, Consideration, Respect, Concession | lanterns on a golden lake at dusk drift alone, find each other and form a heart | Claude cloud | each word's colour in its glow and its rim on the water; L2 and M3 one lantern yields so another passes ("Please, after you"); S5 hold the pair before the crowd; L6 globe with land and rim; the heart as the emblem's two hearts in orange and rose |
| 8 Out of Heaven, Favor From God | Gratitude, Compliment, Encouragement | open: study's idea is a well whose stone bowls fill and overflow one into the next, flowers opening at the rim | Codex, its own machine | L9 reflection carried bowl to bowl, D3, S3 the bowls form the two hearts from above |
| 9 Let's Save the World | Greeting, Gratitude, Inclusiveness, Concession | the puzzle Earth: kind words click pieces into place until the seams fill with light | Codex, its own machine | G3 light filling the seams, C6 the view through the missing piece, S3 the two hearts closing round the Earth |
| 10 Our Mother Saves the World | | choir and orchestra of sparkle, the Earth receiving their light | not started | the church's videos 19, 20 and 24: light crossing the oceans, figures of glitter, gold and dawn-bright |
| 11 Almighty God Who Knows the Future | | the journey to Zion; the Earth becomes the emblem on the final chord | Claude cloud (interview in progress) | one leader at 1:40 and 2:26 (G6, L2), better sparkle people (video 24 at 5:10), S4 on the Earth, L6 sunrise rim at 4:01 |

The study's full notes for each song are in its section 6. Songs 10 and 11 keep their own interview and plan ([S11-NEXT-CUT.md](../production-system/S11-NEXT-CUT.md)).

## 9. How a film is made

1. **Look and check in the studio** ([STUDIO.md](../../STUDIO.md)): `python3 tools/studio/studio.py rules | still NN --at T | check NN | sheet NN | clip NN --from T | open NN | new NN "Title" | fx`.
2. **The film check must pass before any render**: `python3 tools/film_check/filmcheck.py check --film engine/blender/sNN_film.py`. It fails a film unless, from the quietest 8 seconds of the music to the loudest, the camera moves at least 3 times as much and the scene's light is at least 2 times as strong, and it fails any lettering not made with `fx.Line`. It also reports reading time, cuts, stops, the moments that must be seen and each expression's colour. Paste its Drama section into the PR.
3. **Show before rendering:** a sheet and one clip of the biggest climax in the PR.
4. **Render on the song's own machines:** Song 3 on Codex Cloud, Song 4 on GitHub Actions, Songs 6, 7 and 11 on Claude cloud, the other Codex songs on Codex's own machines (never GitHub Actions for a Codex task). The Concert kit (`tools/kit`) runs the parts and the finish. GPU work may use Anthony's Mac (check the load first; stop above 50; `nice -n 19`).
5. **Never let a render stall:** rerun failed parts at once, restart stopped workers, and watch the film until it is in Drive.
6. **Deliver** every video for Anthony to the top of the Drive folder **Concert Backdrops - Songs** (`tools/drive_sync.py put FILE`, no `--path`). Working files stay in the song's own folder. Put the link, frames and notes in the PR and the planner.
7. **Versions:** full films are approved for the songs in progress (December 3 night: "Every single chat working on it must continue to finish it"). Keep the earlier film as the safety copy. Otherwise make one version, then wait for Anthony's review.
8. **Git:** commit as `lovelaceaml-hub <281993171+lovelaceaml-hub@users.noreply.github.com>`; never commit secrets, lyric text or video.
