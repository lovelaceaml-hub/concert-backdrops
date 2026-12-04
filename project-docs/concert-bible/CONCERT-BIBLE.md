# Concert design bible: Songs 1 to 9 (2026-12-02)

The shared plan every song builder follows, so the nine films feel like one event and no two look the same.

## Anthony's direction (2026-12-02, his words)

- "The song builders are just making random things and putting random things together, and referencing old material. They need to make fresh designs based on the song and theme. Make sure they communicate with each other so there's some understanding and consistency instead of complete randomness."
- "fully fresh but at least some similarity so it looks and feels like the same event. but have them fresh ideas instead of just repeating the same look so that it doesnt look the same for each song"
- Earlier the same day: keep the title cards, end cards and bottom-left logo like his pictures (`project-docs/references/2026-12-02-cards/`); every ending has the expression lights circle the Earth, then the Earth becomes the emblem, as in the promo; no people needed; the camera is never stationary; everything moves with the music.
- Later the same day he approved all designs and dropped the approval step: "approve all the designs. no longer require to wait for my approval. have everythign in the concert planner and from there I will communicate and see samples, and videos".
- That evening (about 23:20 UTC) he stopped the full-song renders. His words: "No song should be rendering a full song right now. The only one that I've approved is song three." A full-song film now needs his approval for that song; designs, stills and short tests still go ahead without waiting.

## 0m. Emotion and drama: low moments, builds and climaxes (Anthony, 2026-12-04, overrides every "calm", "gentle", "slow" or "subtle" rule below)

After watching the newest full films: "Visually it looks great but the video is really boring. It barely has any effects. It needs emotion. It needs to be dramatic. There needs to be climax and low moments. None of the typography or text effects were applied." He then asked for the calm rules below to be rewritten, for this emotional arc in every song, for the lettering library to be required and for a drama check.

What went wrong: the bible said "calm", "gentle", "slow" and "subtle" again and again, the film check rewarded readable words and unbroken camera moves, nothing measured drama, and the learned effects library (`engine/blender/fx.py`) was finished after the films were built, so no film used it. Each builder read "enhance" through all that restraint and made small tweaks.

### 1. Every song has an emotional arc

Before building, write the song's arc as a table in its plan: for each section of the music (from the song's sync data, Drive Status/Sync), its time, its energy from 0 to 1, and what the light, camera, effects and words do. A typical song has at least two low moments and two climaxes, and the last climax is the biggest of the film.

- **Low moments** (quiet verses, the hush before a chorus): dim and cool, few effects, the camera nearly still (a slow push or drift), lettering small and quiet. Let the audience feel the loneliness or longing of the story's first step (0c section 2). The low moments make the climaxes hit.
- **Builds** (pre-chorus, rising lines): light gathers, colour warms, particles thicken, the camera starts to travel and rise, the music's beat starts to show in the picture.
- **Climaxes** (each chorus downbeat, the key sung line, the last chorus most of all): a burst of light (bloom, rays, a wave of glow across the world), a big camera move (a soaring crane, a sweeping orbit, a reveal of the whole world), and the strongest effects all at once (glitter bursts, comets, hearts of light, confetti in the nine colours), with the expression's lettering at its largest and boldest. It should give the audience chills.
- **Release** after each climax: the light settles, but not all the way back to the low.

### 2. Camera and cuts (replaces rule 4 of 0h, Songs 1 to 9)

- Graceful and dramatic, with real range: nearly still in the low moments, big sweeping moves in the builds and climaxes, always eased (no shaking or jitter). The camera still never stops (rule 3 of 0h).
- Cuts are allowed when they land on a strong downbeat and change the view with purpose (close to wide, low to high). No rapid strings of cuts: every shot lasts at least 4 seconds.

### 3. Light and effects

- Bold accents on the big hits: blooms of light, glitter bursts and waves of colour that land on the beat. Bright glow, never a white-out, and never a strobe (no more than three flashes a second; a concert audience can include people with light sensitivity).
- Effects in layers that grow with the song: few and soft in the lows, many and bold at the climaxes, all working as one piece.

### 4. The lettering library is required

- All of a film's lettering (expression names, phrases, meanings) is made with `fx.Line` from `engine/blender/fx.py`. It provides the learned entrances and exits: `write` (colour painted along the stroke as it writes), `rise` with `fx.stagger` (words rising one after another), `drop` (an arrival with one soft overshoot) and `leave` (the big line leaves first). The lessons behind each one are in `engine/blender/FX.md`. A film's own plain fade-in is not allowed.
- Give each expression in a song a different entrance, and make the lettering's size and energy follow the arc: quiet and small in the lows, large and bold on the climaxes. The words still read for at least 4 seconds (rule 5 of 0h).
- Use the other effects in FX.md as well (comets carrying a word, sparkle tiers, hearts of light, figures of light). Each film lists in its PR which ones it uses and where.

### 5. The drama check

`tools/film_check/filmcheck.py check` now ends with a **Drama** section and a **Lettering library** section, and the whole check fails when either fails:

- **Drama:** it finds the quietest and the loudest 8 seconds of the music. It fails the film unless, at the loudest moment, the camera moves at least 3 times as much as at the quietest, and the scene's light (lamps, sun, sky and glowing materials together) is at least 2 times as strong. It also reports how closely the film's intensity follows the music across the whole song.
- **Lettering library:** it fails the film if any lettering was not made with `fx.Line`.

Run it before every render, as before. A film that fails does not go to the render machines.

### 6. What this changes below

Sections 0b, 0c, 0d, 0e, 0h and 2 had wording that pulled the films toward calm. Each of those lines now carries the new wording, and this section wins wherever anything below still disagrees. Rules that stay: no people or hands in Songs 1 to 9 except the expression symbols, real 3D only, the camera never stops, every word readable for 4 seconds, nine expressions in their own colours, smooth (not jittery) movement of drifting things (0k), and the bookends (0g, 0j).

## 0l. Finish every film, enhanced, without stopping (Anthony, 2026-12-03 night; lifts the waits in 0f and 0i for the songs in progress)

Anthony, before sleeping: "Make sure that every video finishes its full complete video. do not let them stop, or stall. Go ahead with the full Song. Keep this look, but enhance it greatly, work on beautiful effects, and cinematic movements and shots, do not hold back. Make this into something glorious; far beyond what a professional can make. Make it cinematic shots and make it dynamic. Make the typography be so creative and smooth and truly fit the overall feel of the songs and the environment. Every single chat working on it must continue to finish it."

* Full-song renders are approved for every song in progress. Keep each song's look and build an enhanced version: richer effects, cinematic and dynamic camera work, and creative, smooth typography that belongs to the song's world. Keep the earlier film as the safety copy.
* No render may stall: rerun failed parts at once, restart any worker that stops, and watch every film until it is in the top Drive folder.
* Each song keeps its own render route (Song 3 Codex Cloud, Song 4 GitHub Actions, Songs 6 and 7 Claude cloud). Sections 0g, 0h, 0j and 0k still apply.

## 0k. Smooth, natural movement, not one direction (Anthony, 2026-12-03 night)

His words: "at one point i said have all the papers swirling around in video 3 or 4 go in the same direction because it was chaotic. At that time, you took it too literal and made EVERYTHING go in the same direction (left to right). That is not what I wanted. I said that because in that video the papers were moving in a jagged way that was back and forth that looked unnatural. ... The direction was not what I was focusing on. I was directing the smoothness of what was moving."

- Whatever drifts (papers, petals, glitter, sparkles, motes, spray) moves smoothly and naturally: each piece keeps its own gentle heading with a slow sway, the way things float on still air. No jagged back and forth, no fast jitter, and no march of everything one way across the picture.
- The music may set the pace, eased so it never jerks. Rain still falls straight down; things carried by a real current or wind can share it, but not the whole picture.
- Done for Songs 3 and 4 in `engine/blender/particles.py` and Song 4's motes and spray (branch `claude/s04-film-v2`, commit e690963).

## 0j. Openings and endings fit each song's own world (Anthony, 2026-12-03 night, clarifies 0g sections 1 and 3)

After watching the Song 4 ending test, with a screen recording of the promo's ending. His words on the opening: "for the intro I did not literally mean it has to look exactly like song 11. What I meant was how the camera traveled the scene, the time it spent showing the concert title, then words transitioning to show the song name. It needs to be done to fit the actual video its for." On the ending: "Why is it showing the exact same thing? That makes no sense. Also why is it transitioning into having earth with purple above and black beneath, then showing the ending card? None of that makes sense. It needs to match the song and then transform into the ending card like how the promo does. Do not put exactly how the promo transitions because its a different video. But it needs to transition smoothly into the logo and the bright ending card."

- **Opening:** take Song 11's way of opening, not its look. The camera already travels through the song's own world from the first frame; the concert title holds over it for a while, then its words dissolve and gather into the song title. No borrowed starry lake or other separate stage.
- **Ending:** stay in the song's own world to the last frame. The song's own things (Song 4: the water hearts and the Earth) become the logo where they stand, while the scene itself brightens into the promo's bright pastel day; then the logo rises into the pastel card. Never show the same thing twice, never cut to a different stage (no night sky over a black lake), never a hard switch to the card. The promo's method for reference: `tools/nine_colours_minor/finale.py` (the world turns to day while the logo builds on the globe, then rides to the card's place).

## 0i. No full-song renders until Anthony says so; finished videos in the top Drive folder (Anthony, 2026-12-03 evening)

His words: "dont do full song renders until I say so". And: "I dont even know where you are putting these videos. put them in the top folder of the concert folder".

- Do not start or restart a full-song render for any song until Anthony says so for that song. Short test stretches and samples are still fine. (Claude cancelled the Song 3 and Song 4 full runs that had just started.)
- Every video made for Anthony to watch goes in the top of the Drive folder **Concert Backdrops - Songs** (with `tools/drive_sync.py put FILE` and no `--path`), not in `Videos/...` subfolders. Working files (parts, checks, contact sheets, cue files) can stay in the song's folder. On December 3 the newest version of each song was moved to the top folder; older versions stay in `Videos` as history.

## 0h. The reset: three main things, six rules, no people in Songs 1 to 9 (Anthony, 2026-12-03 afternoon, overrides everything below that disagrees; 0g and 0f still stand)

Anthony, after reading the study of his "Effects" playlist and asking for the campaign website to be studied in full:

- "Do not feel bound to older instructions or 'bible'. besides the songs 3 & 4 & 7 & 11, i dont really favor the rest."
- "The only main things are: songs 1-9 are focused on the campaign; songs 10-11 are focused on the Church of God (these can be epic, with choir and orchestra, and sparkle people); I dont want still images."
- "Keep these rule differences: No AI images or video. Real 3D only, no flat layers, no stills with pans. The camera never stops. Slow, graceful, no fast cuts (only for 1-9). Every word readable, in frame, for 4 seconds. Nine expressions, each with its own colour."
- On people in Songs 1 to 9 he first allowed hands and people ("just dont make it look weird") and then settled it: "nevermind. no people or hands (only the expression symbols acceptable)".

What this means for every builder:

### 1. The three main things

1. Songs 1 to 9 are about the campaign (https://heavenlymotherslove.org/en).
2. Songs 10 and 11 are about the Church of God. They can be grand, with choir, orchestra and people made of sparkle, and may cut faster on the music.
3. No still images.

### 2. The six rules that remain

1. No AI images or video.
2. Real 3D only: no flat layers, no stills with pans.
3. The camera never stops.
4. Graceful and dramatic, no rapid cuts (Songs 1 to 9). Rewritten by 0m (Anthony, 2026-12-04): nearly still in the low moments, big sweeping moves at the builds and climaxes, cuts allowed on strong downbeats with every shot at least 4 seconds.
5. Every word readable, in frame, for 4 seconds.
6. Nine expressions, each with its own colour (the campaign site's: Greeting #FF4B5A, Gratitude #FFAF4C, Apology #FFCD01, Inclusiveness #28BB4A, Concession #3DB4FF, Respect #637AFF, Encouragement #A768FF, Consideration #FF56AA, Compliment #304D9B; `engine/p3d/words.py` holds the engine's close matches).

### 3. People

- Songs 1 to 9: no people and no hands. The one exception is the campaign's own nine expression symbols (the small gesture pictures on the site's About and Daily Check pages, for example the waving hand for Greeting), used as the campaign draws them, as small raised tokens in the expression's colour beside its word.
- Songs 10 and 11: the sparkle choir, orchestra and people are welcome. Carried over from the Song 11 plan: Heavenly Mother is not shown as a figure.

### 4. What is no longer a rule

- The nine fixed worlds in section 0 and the "built the Song 3 way" table in 0a. The films he likes are Songs 3, 4, 7 and 11. The current designs of Songs 1, 2, 5, 6, 8 and 9 are open to a fresh start from the campaign website itself.
- The detailed lists below of what a song may or may not contain (homes, shared props, a single light, and so on) are guidance, not rules. Where they disagree with this section or with 0g, this section and 0g win.

### 5. Still standing

- 0g: the opening and corner logo match Song 11, the ending transforms into the logo and the bright card, nine colours all the way through, brighter toward the climaxes.
- 0f: one version of a song, then wait for his review.
- The show plays at 4K and 60 frames a second; work stays at 1080p until a film is approved.

### 6. The study behind this

The full report is [EFFECTS-AND-CAMPAIGN-REPORT.md](../research/EFFECTS-AND-CAMPAIGN-REPORT.md): his 26-video "Effects" playlist, the campaign website page by page (its story, its nine expressions with colours and symbols, an inventory of its pictures a 3D artist can build from), what to add to Songs 3, 4 and 7, a fresh idea from the website for each of Songs 1, 2, 5, 6, 8 and 9, proposals for Songs 10 and 11, and a plan that starts with making sure every song has a full-length film to play. It proposes; Anthony decides.

## 0g. Match Song 11 and the promo; colours all the way through; brighter at the climaxes (Anthony, 2026-12-03, overrides section 3 and anything else that disagrees)

Anthony, after watching the Song 3 and Song 4 films:

1. "the videos intro and the logo+song title in the corner dont match song 11. They need to match that song. The Logo and song title are too small. The final ending card needs to be the brighter color card"
2. "the ending and final card dont match the promo. they need to match the promo. Whatever the videos are, the ending needs to somehow transition by transforming into the final logo (example: video 4 the heart and world can line up and transform into the final logo card; video 3 the colored birds and heart can transform into the logo somehow)"
3. "the nine expressions colors need to be shown somehow throughout the video (example: video 3 paper birds can be colored throughout the whole video isntead of at the end)"
4. "the videos should grow brighter towards the climatical parts of the songs"

These apply to every song (Songs 1 to 9). What they mean in practice, measured from Song 11 (`Almighty God Who Knows the Future`, 1080p60 review cut) and the promo (references 5 and 6 in `project-docs/references/2026-12-02-cards/`):

### 1. The opening, as Song 11 opens

- **Concert title card first**, as Song 11 at 0:00 to about 0:06: the emblem (about 10% of the picture's width) over "HEALING CONCERT" in spaced gold capitals, "The Words of Mother's Love" in large Cormorant Garamond, italic "That Bring Peace", a short thin gold rule and "LAS VEGAS" in small spaced capitals, over a deep starry sky with a purple horizon, mountains and a mirror lake of coloured lights. No date or time (the films play at the concert itself).
- **Then the song title card**, as Song 11 at about 0:06 to 0:14: the song title large and centred (capital letters about 7% of the picture's height; two lines when the title is long, the second line in italic), a short thin gold rule beneath, shooting stars in the nine colours crossing the sky. The letters gather from sparkles and leave as sparkles into the song's own world.
- Both cards sit over the same night sky and mirror lake as Song 11, so every film opens the same way; the song's own world appears as the title card dissolves.

### 2. The corner logo and song title, at Song 11's size

- Bottom left, as Song 11: the official emblem about 9% of the picture's width (about 170 pixels wide at 1920 by 1080), its left edge about 5% in from the left and its bottom about 9% up from the bottom; beside it the song title in white Cormorant Garamond (capitals about 2.6% of the picture's height) and the italic "The Words of Mother's Love That Bring Peace" beneath it, slightly smaller. That is about three times the size used in Songs 3 and 4 so far.
- Shown periodically, never over the main subject or the words.

### 3. The ending: the song's own things become the logo, then the promo's bright card

- The ending grows out of the song itself: the song's central things line up and transform into the emblem (the two hearts, gold and pink, holding the globe with its ring, grid and olive branches), as the promo's Earth becomes the globe inside the hearts (reference 5). Examples from Anthony: Song 4, the heart and the world line up and become the emblem; Song 3, the coloured paper birds and the paper heart become the emblem. Each song finds its own way; a separate Earth pasted over a black screen is not enough.
- Then the light blooms into **the promo's bright pastel end card** (reference 6): a light pastel sky (sky blue at the top, warm peach and gold at the horizon, soft lilac below), pastel mountains and mirror water, small floating hearts in the nine colours, the emblem at the top, then "HEALING CONCERT" in small spaced coral capitals, "The Words of" in navy, "Mother's Love" large in coral red and "That Bring Peace" large in royal blue, in the promo's bold rounded lettering. No date, time, address or ribbon (section 3 still holds). It settles before the 15 s calm hold and stays bright: no dark night end card.

### 4. The nine colours all the way through

- The nine expression colours (`engine/p3d/words.py`) appear throughout the film, not only at the end: carried by the song's own things from the first minute (Song 3: the paper birds folded in the nine colours all film long; Song 4: the rings, motes and candles in the nine colours), always harmonious.

### 5. Brighter toward the climaxes

- Each film's light follows the song's shape: quieter and darker in the verses, growing brighter through each build, brightest at the climaxes (the last chorus most of all), and settling toward the ending. Make it with the scene's own light (sky, lamps, glow, sparkle, colour), not only a brightness change on the finished picture, and never white out.

## 0e. Beyond professional: detailed, colourful, sparkling with love (Anthony, 2026-12-03, adds to 0d and 0c)

Anthony: "Make sure that the designs are extremely high quality detailed top level beyond professional. Do not just have simple, plain, rendering. It needs to be highly detailed and expressive. We must feel and understand mother's words of love that bring peace. Beautiful sparkles glitter and expressions of love. Use more color and pieces that reflect the actual campaign websites."

### 1. Beyond professional, never plain

- Every frame looks like a top feature-film or title-sequence studio made it: many layers of fine detail, rich materials, light that glows and spills, and motion everywhere (particles, mist, ripples, petals, light). A frame with large plain areas, simple shapes, one flat colour or nothing moving is not finished.
- Expressive: the picture itself shows the feeling (lonely and cold, then warmed, then overflowing with joy and peace). Someone who reads no words should still feel a mother's love arriving and peace spreading.

### 2. Sparkles, glitter and love

- Beautiful sparkle and glitter in every song: twinkling glints, fine glitter dust, star flares and soft bokeh at several depths, in the nine expression colours and warm gold. Glitter swirls and bursts on the big musical moments, gently drifts in the quiet ones.
- Expressions of love in the world itself: soft heart shapes formed by light, particles or the song's own elements (lanterns, ripples, stars, petals, clouds), warm embraces of light, two lights meeting and glowing brighter.

### 3. More colour, like the campaign's own pages

The campaign pages (https://heavenlymotherslove.org/en, /en/checklist, /en/about) are warm, bright and joyful. Bring their pieces into each song's own world, made in rich 3D, not flat drawings:

- **Warm cream light and the campaign's colours:** coral pink and rose (its "Peace" headings), warm orange and gold (its heart logo), sunny yellow, leaf green, lavender and sky blue, with the nine expression colours from `engine/p3d/words.py`. More colour than a dark, single-tone frame, always harmonious, never muddy.
- **The heart that holds the globe:** the emblem's two warm hearts (orange and pink) embracing the Earth; echo its shape in light, never as a flat logo pasted in, except the bookends.
- **Celebration confetti:** the site's small stars, sparkles, squiggles, triangles and dots in many colours, as glowing 3D confetti and glitter that celebrates when the word of love is spoken.
- **Bouquets of soft blossoms and green leaves** in coral, pink, yellow and white, like the site's flower bunches: real, crafted, believable blossoms where the song's world allows them. The spiky kit carnation stays banned (0c).
- **Speech bubbles of kind words in many languages:** like the site's bubbles (고마워요, Cheer Up, Gracias, धन्यवाद), as rounded shapes of light floating in the scene with a kind word inside, passing from one place to another.

Each song uses these in its own world and its own way (section 0 and 4): a lantern's glow forming a heart in Song 7, star confetti in Song 1, rain rings meeting as hearts in Song 4, blossoms and glitter falling with the golden light in Song 8. No people, homes or streets.

## 0f. One version, then wait for Anthony (Anthony, 2026-12-03)

Anthony: "Do not keep making versions of any song until I say so. Just create one version then I will review and give instructions. This goes for all chats."

- Every builder (Claude or Codex) makes one version of its song, delivers it to Drive and the planner, and then stops. No v2, v3 or "small fix" re-renders on your own initiative, even when you spot a problem: write the problem down in the PR and the planner instead, so Anthony sees it when he reviews.
- The next version starts only when Anthony gives his review and instructions for that song.
- A render already running when this rule arrived may finish; it is the version he reviews.

## 0d. The 30-second samples: real 3D, majestic, moved by the music (Anthony, 2026-12-03)

Anthony: "Make sure that chatgpt is NOT just making images for these videos. Give all approval to upload to drive. Continue with making a 30 second sample. Make it beautiful with glorious and majestic effects. Make it beyond all expectations to completely leave us in awe. Deeply move us to feel the music through the visual effects. Include effects for the text so that it interprets well with the designs. You can theatrically explain them with the words nicely integrated cinematically through the video so that people can better understand the expressions. Bring us on a magnificent and peaceful adventure through the camera work. Make the effects and overall feel and movements match the main musical parts."

A 30-second sample is a short test of the film, not a film. Only Songs 3 and 4 may render a full film until Anthony approves each song's film (Song 4 from 2026-12-03: "Learn from song 3. Complete song 4."). Sections 0c, 0b and 0a still apply to every frame.

### 1. Real 3D animation, never pictures

- Every frame is rendered from a moving 3D scene (Blender, Cycles with denoising, or the engine's own 3D renderer). The camera, light, water, particles and words really move in the scene.
- Not allowed: still images with pans, zooms or crossfades; AI-generated images or video; flat 2D layers slid over each other; a slideshow of the three stills.
- Write in the PR how it was made: the script, the scene, the frame count and the render time. Commit the script that makes the sample.
- **Codex renders on its own machine** (Anthony, 2026-12-03: "This codex chats are using GitHub's rendering. They should be using their own"). Codex tasks render in their own Codex cloud workspace, not on GitHub Actions: no new `.github/workflows` files, no Actions runs from `codex/` branches. GitHub Actions stays for the Claude song builders (for example Song 3's film).
- **Where each song renders** (Anthony, 2026-12-03, on the Codex chats "moving insanely slow": "keep song 3 in github. render im sorry please forgive me on macbook"). Song 3 keeps rendering on GitHub Actions. Song 4 renders on Anthony's MacBook graphics chip (Blender Cycles on Metal, about twice as fast as a processor-only render): the Codex task writes and pushes the scene script and frame checks, and the coordinator renders it on the MacBook, adds the concert recording, checks it and uploads it. The other Codex songs render on Codex's own machine. Later the same day Anthony moved Song 4 to GitHub ("Move to GitHub. Remove the thanks in different languages. Learn from song 3. Complete song 4."): the coordinator builds Song 4's full film on Song 3's method and renders it on GitHub Actions, with no thank-you words in other languages.

### 2. Format

- 1920x1080 at 60 fps, 30 seconds, H.264 MP4 with the song's own concert recording, from its biggest musical section (the build into the chorus or the climax). No 4K and no phone versions.
- Name: `Song NN - <title> - 30-second sample vN.mp4`.

### 3. Glorious, majestic, moved by the music

- Leave people in awe: light that blooms and breaks through, depth that opens up, scale that grows, life in the air (light motes, mist, ripples, petals or stars that belong to this song's world).
- Match the music, using the song's sync data (beats, downbeats, sections and hits from the Music sync job in Drive, Status/Sync): quiet verse, dim and nearly still; the lift, the light gathers and the camera starts to travel; the downbeat of the chorus, the big reveal with a burst of light; bold accents on the big hits, bright glow but never a white-out or a strobe (rewritten by 0m, 2026-12-04). Hits land within one frame of the beat.
- Tell the story from 0c inside the 30 seconds: apart, the word, warmth answers, peace spreads.

### 4. A magnificent, peaceful camera journey

- One continuous move or several long shots with motivated cuts on strong downbeats: glide low over the world, rise as the music lifts, reveal the wide view on the big moment.
- Eased and graceful, with real range (rewritten by 0m, 2026-12-04): nearly still in the low moments, big soaring or sweeping moves at the climaxes. No shaking, no jitter, no rapid strings of cuts (every shot at least 4 seconds). Nothing feels like a slideshow.

### 5. Words that explain the expression, theatrically

- Show the expression in sequence, one part at a time: the name, then the phrase (exact wording, `engine/p3d/words.py`), then the meaning in a few words, each readable for at least 4 seconds while it forms, rests and dissolves.
- The words are made of the world and enter with an effect that fits it (starlight drawing the letters, ripples carrying the phrase, light through mist, petals settling). They appear on musical moments and leave before the next one. Fully inside the frame, never over the subject.

### 6. Hand-in

- Look at the whole sample yourself (frames at 0, 5, 10, 15, 20, 25 and 29 seconds) against 0c and this section before handing it in.
- Upload it to Anthony's Drive, folder "Concert Backdrops - Songs" / Videos. Anthony approved uploading every sample (with its concert audio) there, including revised versions: no need to ask again.
- Put the Drive link, the frames and the how-it-was-made note in the PR and in the song's .md section 7.

## 0c. Tell the story, vary the shots, make the words art (Anthony, 2026-12-03, overrides 0a, 0b and anything below that disagrees)

Anthony, on the first stills after the quality bar: "The attached pictures look terrible. Why are they all putting that weird flower in there? And they all don't have to be the exact same close-up. I was just talking about the detail-wise, the level of quality. Remember it needs to really reflect and tell the story of the theme." And on the words: "the expressions dont need to list the whole thing. parts of it, the expression name, and/or meaning can be shared together or separately. really think how to artistically dispaly the typography." He pointed to https://heavenlymotherslove.org/en, /en/about, /en/checklist, /en/video and /en/special/anniversary2nd as the stories to learn from.

What he rejected (do not hand in anything like these):

![Rejected: the spiky flower beside a globe and heart, every song reusing the same flower](references/2026-12-03-rejected/earth-heart-and-spiky-flowers.jpg)
![Rejected: a rose and lantern close-up with the name and full phrase stacked as a caption](references/2026-12-03-rejected/respect-rose-and-lantern.jpg)
![Rejected: the lone spiky flower floating in petals, a picture with no story](references/2026-12-03-rejected/lone-spiky-flower.jpg)
![Rejected: the same rose and lantern close-up again, the same caption layout again](references/2026-12-03-rejected/inclusiveness-roses-and-lantern.jpg)

### 1. The quality bar is about finish, not one layout

Section 0b's five stills show the **level of detail and finish** every frame needs: crafted surfaces, layered depth, warm motivated light, life in the air. They are not a composition, a prop list or a lens to copy. Never copy their candle, lanterns, flower or close-up framing into another song.

- **No shared flower.** The spiky kit carnation is out of Songs 1, 2 and 4 to 9 (Song 3's paper carnations belong to its approved film). No song places a flower just to decorate. A flower appears only if this song's own story needs one, and then it is a real, beautiful, believable flower made for this song.
- **No shared props.** `kit.py` and `post.py` are for materials, light, atmosphere and post. Do not reuse Song 3's or another song's objects (carnation, candle, lantern, paper bird, lamp) as your hero.
- **Vary the shots.** Each song's three stills are three different kinds of picture, for example one wide or aerial view of the world, one medium shot where the story turns, one close detail. Different camera heights, angles and framings. Not the same close-up three times, and not one object repeated in every still. Every shot, wide or close, must be as full and finished as the 0b references.

### 2. Tell the campaign's story

Every film is a small story of the campaign told in this song's own world (section 0), without people, homes or streets. The campaign's own stories all share one shape, and each film should have it:

1. **Apart, silent or hurting.** The campaign's films open on a cold, quiet moment: a family at a meal with nothing said, a crowded elevator where nobody speaks, an office that freezes. Its real stories include a couple in conflict.
2. **One word of mother's love.** A greeting, a thank you, an "I'm sorry", an "It's okay" is spoken first, by one, humbly.
3. **Warmth answers.** The silence breaks, the other side warms and answers, distance closes.
4. **Peace settles, then spreads.** "Where a mother's love reaches, peace settles." One kind word warms two hearts, then ripples out: in its first year the campaign reached 131 countries and millions of people practising the words, with "Hello" and "Thank you" the most used. The closing hope: may Mother's love bring peace to the world. A mother plants seeds of hope in her children's hearts every day, and the stories bloom.

Show each step through the world itself: in Song 4, for example, separate ripples in the rain that finally meet and calm the lake; in Song 7, a lone lantern adrift until one comes alongside, then many. Every element must answer "which step of the story is this?" If it is only pretty, it does not belong.

The nine expressions and what each one means (from the campaign's checklist; use the meaning in the picture, not only the word):

| Expression | What it means | The phrase (exact wording: `engine/p3d/words.py`) |
| --- | --- | --- |
| Greeting | the first phrase to peace: a warm hello to the people you pass every day | How are you? |
| Gratitude | thanking people for small efforts and kindness | Thank you. It's all thanks to you. You've worked hard. |
| Apology | understanding the other's feelings first, and reaching out first, humbly | I'm sorry. It must have been hard on you. |
| Inclusiveness | embracing others' faults; anyone can make a mistake | It's okay. I understand. |
| Concession | taking a breath and yielding when you are in a hurry | Please, after you. |
| Respect | pausing to listen when opinions differ | I'd love to hear more about your thoughts. |
| Encouragement | sincere support for someone going through a hard time | I'll pray (or root) for you. Everything will go well. |
| Consideration | noticing the people around you and offering help | Can I give you a hand with anything? |
| Compliment | warm praise for effort and growth that warms two hearts | You're amazing. You're doing great! |

### 3. Make the words art

The words are part of the picture, designed with as much care as the scene. Not a caption block.

- **Show part of it, not all of it.** At any moment show one piece: the expression name alone, the phrase alone, a part of the phrase ("It's okay."), or the meaning in a few words. Name and phrase may appear together, or at different times and places. Never the same name-over-phrase stack in every still or every expression. Keep the campaign's exact wording for whatever part you show; never reword it.
- **Made of the world.** Let the world write the words in its own material and motion: starlight drawing a name, rain rings carrying a phrase across the water, light through cloud gaps, grain or petals settling into letters, ribbons of light orbiting the Earth, a word reflected in water or cast as light on mist. The words should look like they could only exist in this song.
- **Composed, not placed.** Treat each word as a design element: big scale contrast (one large word against a small, quiet phrase), letters that follow a curve or the horizon or a ripple, generous letter spacing for names, the phrase in a lighter italic. Place it in open space in balance with the scene, never on top of the subject.
- **Typefaces.** The concert's pair stays (Cormorant Garamond and Jost or Outfit), so all nine songs feel like one event, but use their range: weight, italic, small capitals, spacing and size. Glow in cream with the expression's own colour as the accent (`engine/p3d/words.py`).
- **Every word readable.** Fully inside the frame with safe margins, never cut off or covered, and in films readable for at least 4 s while it forms, rests and dissolves. Other languages may echo a word (for example 고마워요, Gracias, Merci) as quiet accents.
- **Different treatments.** Each expression in a song gets its own treatment, and no two songs use the same one.

### 4. Check before handing in

For each still, answer yes to all of these, or redo it:

1. Can you say which step of the story (apart, the word, warmth, peace spreading) this picture shows, and how it shows it without people, homes or streets?
2. Is it as detailed and finished as the 0b references, edge to edge?
3. Is it a different kind of shot from the song's other two stills, with a different hero or view?
4. Is there no spiky carnation, no decorative flower, and no prop from another song?
5. Are the words designed for this moment (a part, not the whole stack), made of the world, beautiful, and fully readable?

## 0a. The Song 3 finish for every song (Anthony, 2026-12-02 evening; corrected by 0c)

Anthony: "I want the other songs to be similar to the style of song three so that they can be prettier looking." Song 3, "The Keepsake Table" (`claude/s03-rich-v2`, stills in `project-docs/concert-bible/songs/s03/`), is the reference. Every song keeps its own world (section 0, nine different worlds), but builds it the Song 3 way:

1. **Varied, finished shots** (corrected 2026-12-03, see 0c). Wide, aerial, medium, close and macro shots are all welcome. What carries over from Song 3 is its care and finish, not its close-up framing.
2. **One warm light in the dark.** A dark surround (deep violet `#141228` to `#2A2236`, or the song's own night or dawn) with one or two warm, motivated light sources (a lamp, a lantern, a low sun, the moon) making a cream pool of light (`#FFE2B0` to `#FFF4E4`). Strong but soft contrast; never flat, even, grey or beige light.
3. **Shallow focus.** Real camera depth of field (f/2 to f/2.8) on the hero; the background melts into large soft bokeh orbs.
4. **Glowing air.** Warm motes and dust drifting in a light haze (`kit.mist_volume`), catching the light.
5. **Crafted, real objects.** Modelled with care and texture, with the care of Song 3's paper and lathed brass lamp (its objects themselves stay in Song 3). No plain boxes, cones, flat discs, sticks or primitive placeholders, and no stray planes or slabs showing.
6. **Lit words.** Crisp and glowing, standing in the scene, always fully inside the frame, never covered or cut off. How they are designed is in 0c section 3: not the same name-over-phrase caption every time.
7. **Colour.** Warm cream and amber light, deep violet shadow, coral and rose accents; the nine expression colours on accents only (for example the nine paper birds).
8. **Same tools.** Reuse Song 3's Blender kit: copy `engine/blender/kit.py` and `engine/blender/post.py` from `claude/s03-rich-v2` (Cycles, AgX Medium High Contrast, denoised, then the `post.py` bloom).

The Song 3 way for each world:

| Song | World | Built the Song 3 way |
| --- | --- | --- |
| 1 | Deep space; stars gather into the story's shapes | Crafted star crystals and nebulae in soft violet dark, from vast views to close details; stars gathering where a kind word reaches. |
| 2 | Moonlit rose garden | Close on a few roses with dew and real petals; cool moonlight plus one warm lantern glow; the garden beyond as bokeh. |
| 4 | Rain on a still lake before dawn | Macro on the water surface: raindrops, rings and reflections; a low warm dawn glow on the horizon and one floating candle or lantern; mist on the water. |
| 5 | Above the clouds at sunrise | Close on sunlit cloud tops and a few glowing petals in the foreground with shallow focus; low gold sun, lilac shadows, real light shafts. |
| 6 | Golden grain field in the morning | Macro among the grain heads at golden hour; awns glowing against a low sun; grains falling, sprouting and growing, from wide wind waves to macro grain heads. |
| 7 | Lanterns on a golden lake at dusk | Close on real paper lanterns (Song 3's paper material, frame and flame) on dark water with long reflections; the far lanterns as bokeh; mist. |
| 8 | Mountain-top blossom tree at sunset | Close on blossom branches with real petals backlit by the sunset; the summit and sky as bokeh; petals drifting in the light. |
| 9 | The whole Earth from orbit | Close, slow orbit with the Earth's limb glowing; kind words as lit ribbons in sharp focus, stars as soft bokeh. |

These are starting points for the finish; per 0c, each song's three stills mix wide, medium and close shots. Stills first (three per song, real 3D, 1920x1080). Full films only after Anthony approves each song (see his 2026-12-02 direction above).

## 0b. The quality bar: very high and detailed (Anthony, 2026-12-03; the level of finish, see 0c)

Anthony, looking at the first stills in the Song 3 look: "the design quality needs to be very high and detailed like these attached. some of the songs look cheap and plain and low effort." These five stills are the bar. Every still, and every frame of every film, must look at least this rich and detailed. They show the level of detail, not a layout, prop or close-up to copy (0c):

![Song 4, Apology: a frozen rain crown, rings and a floating candle at dusk](references/2026-12-03-quality/s04-apology-candle-and-rain.jpg)
![Song 7, Greeting: two ribbed paper lanterns, lily pads and a pink flower at dusk](references/2026-12-03-quality/s07-greeting-lanterns-dusk.jpg)
![Song 7, Greeting in golden light](references/2026-12-03-quality/s07-greeting-lanterns-golden.jpg)
![Song 7, Concession: lanterns gathering, many more behind them](references/2026-12-03-quality/s07-concession-lanterns.jpg)
![Song 7: the lantern heart, a wide shot done right](references/2026-12-03-quality/s07-lantern-heart-wide.jpg)

What makes them good (check every still against this list before it goes on the planner):

1. **Detail where the eye lands.** Whatever the shot, its subject is crafted in fine detail, as here: the frozen crown splash and its flying droplets; the candle glowing through its wax in a clay bowl; lanterns with ribs, scalloped paper rims and a warm inner glow; a lily pad with a pink flower.
2. **Depth in layers.** A foreground hero, a middle ground (more lanterns, spreading rings), a far shore of misty hills, then a soft sky. No part of the frame is an empty flat area.
3. **Light that does the work.** A dusk or dawn sky gradient (rose, apricot, violet) plus warm practical lights (a flame, a lantern) that spill onto the scene and make long reflections and sparkling highlights on the water.
4. **Surface and texture.** Rippled water with real reflections, translucent paper, wax, glazed clay. No plain untextured surfaces.
5. **Life in the air.** Raindrops, motes and bokeh orbs at several depths.
6. **Words that belong.** Crisp, glowing and designed for the moment (0c section 3), set in open space, fully inside the frame, never covered.
7. **Rich and alive** (rewritten by 0m, 2026-12-04). Many details, one clear subject, one harmonious palette: sparse and hushed in the low moments, full and bold at the climaxes. Never cluttered, never plain.
8. **Wide shots as full as close ones.** The lantern heart works because it is made of many detailed lanterns under layered mountains and a warm sky.

What reads as cheap (never hand these in): plain primitive shapes (boxes, cones, discs, sticks); flat, even or grey light; a muddy palette; large empty areas of flat ground, water or sky; a subject lost in empty space; floating flat cards or planes; words that are small, flat, cut off or covered.

## 0. Reflect the campaign (Anthony, 2026-12-02, overrides anything below that disagrees)

After seeing Song 9's boats: "what the hell does boats of light have anything to do with mother words of love that bring peace????" Then: "you might be taking 'mothers words of love' too literal. What I mean is it should designed to reflect the campaign: https://heavenlymotherslove.org/en". Every first design took a picture from its song's lyrics (stars, a rose, fireflies, willows, lotus, desert, birds, pools, boats) that has nothing to do with the campaign. Each film must instead feel like the campaign itself.

**The campaign** (read https://heavenlymotherslove.org/en and /en/about before designing): Mother's Love and Peace Day (November 1, since 2024, with the UN International Day for Tolerance). Theme: "Beginning of Peace: The Words of Mother's Love." Its message: "Communicate with heartwarming words of understanding and consideration, through the 'Words of Mother's Love.' Where a mother's love reaches, peace settles." Its hope: that a mother's love spreads worldwide and brings lasting peace. People practise nine simple everyday expressions with family, neighbours, schools and workplaces, in many languages, in 134 countries, and peace grows from small daily kindness into a wave around the world.

**What every film must show:** the campaign's feeling (a mother's love, kind words, peace settling) inside this song's OWN world. Warm and hopeful, with real emotion (rewritten by 0m, 2026-12-04): tender and hushed in the low moments, grand and overwhelming at the climaxes. Someone in the audience should feel "this is the Mother's Love and Peace campaign" in any few seconds of any song.

**Nine different worlds (Anthony, 2026-12-02: "oh my god why are they all making the same scenes? this is ridiculous").** All nine designs had become the same film: one glowing home, kind words passing to neighbours, the street, the village, the world. That is banned. Homes, windows, houses, streets, villages and towns are not used in any song (Song 2's garden may have a garden wall or gate). The "out to the whole world" journey happens only in the shared ending (Earth to emblem), and in Song 9, which owns the whole Earth. Each song uses its world below and nothing from another song's world:

| Song | Its own world (real 3D, Blender) | Signature motion |
| --- | --- | --- |
| 1 All You Stars of Zion | Deep space and a vast night sky: nebulae in the nine colours, stars that gather into shapes of the story; the kind words are written in starlight. | stars streaming together into shapes |
| 2 The Rose | A moonlit rose garden (Anthony's choice in the Song 2 chat). | one rose opening, petals lifting in moonlight |
| 3 I Reminisce About Your Love | Close and intimate: a lamp-lit table of keepsakes, letters and pressed flowers seen up close; letters unfold and fold into paper carnations and birds; memories glow in the lamplight. | paper folding and unfolding |
| 4 I'm Sorry, Please Forgive Me | Water and rain before dawn: rain on a still lake, every drop a ripple; the rain eases, mist lifts, the drops catch the first light as the nine colours. | ripples spreading and meeting |
| 5 God Bless You! | Above the clouds at sunrise: a sea of clouds, rays breaking through, blessings falling as glowing petals. | light rays sweeping through clouds |
| 6 Heavenly Mother Tells Us to Be Grains | A golden grain field in the morning, seen big and close: grains falling to the soil, sprouting and growing into new life. | wind waves rolling across the field |
| 7 May No One Ever Feel Lonely | A golden lake at dusk: single floating lanterns drift alone, find each other and gather until they form a great heart. | lanterns drifting together |
| 8 Out of Heaven, Favor From God | A mountain top at sunset: light pours down from the sky like a slow golden waterfall onto one great blossom tree that flowers branch by branch. | light falling and blossoms bursting |
| 9 Let's Save the World | The whole Earth in bright daylight, seen from orbit and travelling around it: kind words in many languages circle it as ribbons of light and the continents bloom. | orbiting the globe |

If a world above clashes with the song's music or meaning, keep its spirit and tell the coordinator; never fall back to homes and villages.

**The campaign's look** (the shared feel; each song still has its own world and time of light):
- warm cream and soft light as the base, never cold or gloomy for long;
- soft blossoms, petals and green leaves where a song's world calls for them (no shared flower, see 0c);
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
3. **Typography**: Cormorant Garamond (titles, expression words) and Jost (small capitals), as on the cards; the expression words are designed per 0c section 3.
4. **Bookends**: the same opening title card style, the same bottom-left corner logo, the same Earth-to-emblem ending and end card (section 3).
5. **A luminous, hopeful, emotional tone** (rewritten by 0m, 2026-12-04): hushed lows and overwhelming climaxes. No people. Love is shown through light, nature, symbols and the words.
6. **Motion language**: the camera always moves (slow drift or push-in at rest, bigger moves on builds, moves that start and land on the music). Effects follow the music as a whole, not every little sound (Anthony, 2026-12-02: "There doesn't need to be an effect for every single little sound, but it just needs to be cohesive and have effects based on the music."). Let the beat and phrasing carry the motion, let the main instruments and loudness shape the picture, change the scene with the sections, and save the big effects for the real musical moments (builds, climaxes, key sung lines). Effects come in layers that grow with the song (rewritten by 0m, 2026-12-04): few and soft in the low moments, many and bold at the climaxes, all working as one piece rather than many small reactions.

## 3. Bookends (identical behaviour in every song)

Section 0g (Anthony, 2026-12-03) sets the opening, corner logo, ending and end card: match Song 11 and the promo. Summary:

- **Opening**: Song 11's concert title card, then the song title card at Song 11's size (gathers from sparkles, italic second line, thin gold rule, shooting stars in the nine colours) over Song 11's night sky and mirror lake, then a dissolve into the song's own world.
- **Corner logo** (references 3 and 4, Song 11's size): emblem about 9% of the picture's width, song title and "The Words of Mother's Love That Bring Peace" beside it, shown periodically, never over the main subject or the words.
- **Ending** (reference 5): the song's own central things line up and transform into the emblem; then the bloom into the promo's bright pastel end card (reference 6), settled before the 15 s calm hold. No date, time or address.
- Shared code: `engine/concert_bookends.py` (on the Claude song branches) carries the shared pieces; each song builds its own transformation into the emblem.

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
