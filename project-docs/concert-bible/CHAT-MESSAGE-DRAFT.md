# The message to every song chat (new concert bible, December 4)

Approved by Anthony and sent on December 4.

**Who gets it:** each chat building a film for Songs 1 to 9:

- Song 3 (Codex, Render upgrades)
- Song 4 v3 (Claude)
- Song 6 (the build session in Claude cloud, and its coordinator)
- Song 7 (Claude cloud)
- Song 9 (Codex)
- the Concert kit chat

The render-slice sessions only render what they are given, so they get nothing.

---

## Message

The concert bible on main has been rewritten (December 4). It is now one short rulebook, `project-docs/concert-bible/CONCERT-BIBLE.md`, in ten sections, with the shared setup in it too. Everything older is in `project-docs/archive` and is no longer a rule. Pull main and read the bible before you change anything.

Anthony's words, after watching the newest full films: "Visually it looks great but the video is really boring. It barely has any effects. It needs emotion. It needs to be dramatic. There needs to be climax and low moments. None of the typography or text effects were applied."

What went wrong: the old bible kept asking for calm, the effects study of his "Effects" playlist was only linked, never required, the film check measured no drama, and no film used the lettering and effects library. "Enhance" came out as tiny tweaks.

What to do now:

1. **Bring main into your branch, then read the bible there.** Run `git fetch origin && git merge origin/main`. The Claude song branches already have it; Codex branches need the merge. Delete any old bible text you copied into your own plan. `python3 tools/studio/studio.py rules` prints sections 1 to 3.
2. **Write your song's emotional arc before you change the film** (section 3). List every section of the music (sync data in Drive, Status/Sync) with its time, its energy from 0 to 1, and what the light, camera, effects and words do there. At least two low moments and two climaxes, the last climax the biggest.
   - **Low moments:** dim and cool, few effects, the camera nearly still, the lettering small and quiet.
   - **Builds:** the light gathers, colours warm, sparkle thickens, the camera starts to travel and rise.
   - **Climaxes:** a burst of light, a big camera move (a soaring crane, a sweeping orbit, a reveal of the whole world) and the strongest effects all at once, with the lettering at its largest.
3. **Build from the effects in the study** (section 4). Every film builds from these by default, from `engine/blender/fx.py`, and the PR lists the time of each (when your song has a better way to do the same job, use it and say so):
   - three-size sparkle that follows the arc (`sparkle_tiers`, `Stars`);
   - a comet carrying each kind word from giver to receiver (`Comet`);
   - call and answer between lights (`nearest`, `arc`, `stagger`, `spotlight`);
   - warmth that spreads from where a word lands and stays (`add_sweep`);
   - small, then wide after each word (camera);
   - parallax round one subject at a climax (`ring_of` with an arcing camera);
   - one reveal behind a passing object (`in_front`, `leaf`);
   - glitter or lights gathering into a heart or the emblem at the last climax (`LightFigure`, `outline`);
   - depth by tone and brighter means warmer in every shot;
   - one shape kept through the ending into the emblem.
4. **Add your song's own effects** from section 8 of the bible. For example: Song 3, the heart and nine birds become the emblem and a coral flower-sealed envelope on a gold thread; Song 4, warm water spreading from where the rings meet at 1:04.6 and the Earth framed through the water hearts; Song 6, a comet following the falling grain and parallax round the hero ear; Song 7, one lantern yielding so another passes ("Please, after you") and the heart as the emblem's two hearts; Song 9, light filling the puzzle seams and the view through the missing piece.
5. **All lettering is `fx.Line`** (section 5): `write`, `rise` with `fx.stagger`, `drop`, `leave`. Each expression gets its own entrance. A plain fade-in is not allowed.
6. **Camera and light** (section 2): nearly still in the lows, big eased moves at the climaxes, never jittery, never stopped; cuts only on strong downbeats with every shot at least 4 seconds. Bold bursts on the big hits, but never a white-out and never a strobe.
7. **Run the film check until it passes:** `python3 tools/film_check/filmcheck.py check --film engine/blender/sNN_film.py`. It fails a film unless the loudest 8 seconds move at least 3 times as much and are lit at least 2 times as strongly as the quietest 8 seconds, and it fails any lettering not made with `fx.Line`. Paste its Drama section into your PR. A film that fails does not go to the render machines.
8. **Before the full render,** put a sheet (`studio.py sheet NN`) and one clip of the biggest climax (`studio.py clip NN --from <climax time>`) in the PR, and look at them yourself against the bible.
9. **Render on your song's own route** (sections 8 and 9: Song 3 Codex Cloud, Song 4 GitHub Actions, Songs 6 and 7 Claude cloud, Codex songs on Codex's own machines). Keep every render moving until the film is in the top Drive folder. The nine colours stay, and there are still no people or hands.

**About the render running now:** Anthony's decision (December 4): "You can stop them". Stop any full render you have running now, keep the parts already finished, delete nothing, and start the new version as soon as its film check passes. The Song 4 v3 render (GitHub run 47302673391, 79 of 81 parts) and the Song 6 render were stopped on his word.

Reply on your PR with your arc table, the list of effects with their times, the check's Drama section and the time you expect the film.

---

# Second message: the quality bar and the second set of effects (December 4)

Draft, waiting for Anthony's word before it is sent. Same chats as above.

## Message

Anthony set a quality bar on December 4, after seeing the first proofs of the second set of effects. It is in the bible, section 6, in his words. The short of it:

- "make sure they are high quality high fidelity highly dynamic, high depth, luxurious, maximum effort and design and details and features. i dont want cheap designs"
- On the paper lanterns on dark water: "that quality is SO good", "Make ALL the models and effectrs to that quality and fidelity"
- On plain shapes, flat type and a few hundred dots: "these are what i mean by cheap. effects and design looks so basic and lazy."
- With frames of the church's films (videos 19, 20, 23, 24): "make beyond incredible with 3d rendering. do not hold back. render it in a quality that is immanulate. create great depth. make it comprehensively dynamic. breathtakingly cinnematic"

What that means for your film:

1. **Every model is a made thing**, built part by part and lit by its own light, as the lantern is (`lantern_kit` in `tools/fx_demo/reel.py`) and as the heart now is (`fx.lantern_heart`: paper with dye, cane hoops, gold wires, a tassel, a flame seen through the paper). A plain shape with a glow is not enough.
2. **Fineness and number.** Glitter is tens of thousands of fine grains, never a few hundred dots: `fx.Silk` for ribbons of gold, `fx.Gather(grain=True)` for words and shapes, `fx.Burst(dust=, spokes=)` for bursts.
3. **A real sky, a real Earth, real air.** `fx.galaxy` instead of a plain dark sky (water and gold mirror it for nothing). `fx.Earth` now uses true maps (`assets/earth`). `fx.haze` gives real shafts of light in a wood or at dawn.
4. **Lettering that should be an object is `fx.Letters`** (real depth, gold-leaf sides, mirrored in water). `fx.Line` stays for words that write themselves on.
5. **Three depths in every frame** (far, subject, something soft by the lens: `fx.Flakes`), a light source you can see, and a shallow lens.
6. **Bright still goes warm gold and cream, never white.**

Pull main for the parts and their proofs; `engine/blender/FX.md` (the second set) says which video each came from, where to use it and what the heavier ones cost to render. The proof reel is at the top of the Drive folder: `Learned effects - second set - proof reel 2026-12-04.mp4`.

---

# Third message: the faster ModernGL route (December 4)

Draft, waiting for Anthony's review of the two test shots before it is sent. Same chats as above.

Anthony, December 4: "unfortunately i dont have the time for full blender models. i need to get through these videos faster."

A faster way to make a shot is on trial in `tools/mgl` (bible section 9, item 5): one Python file per scene, drawn with ModernGL on cloud CPU, `bash tools/mgl/shot.sh NAME` for a 1920 x 1080, 60 frames a second clip. Two test shots are with Anthony. Nothing changes for your song yet: keep your film on its current route until he approves the new one for it.

December 5: Anthony chose Song 1 as the first whole film on this route ("Song 1", "Paper stars", "Whole film now"). It is made in `tools/mgl/stars.py` and rendered in parallel parts on GitHub. Codex's Amber Across the Clouds for Song 1 is not replaced; both wait for his choice. Still nothing changes for any other song. Later on December 5 he set the order of work for every chat: "I need you to just go through all the songs first because we don't have time to keep doing takes. Then after first round of all songs can start second round." One first-round film for each song before anyone starts a second take (bible section 9, item 8). By 05:08 UTC on December 5 the ModernGL chat had delivered first-round films for Songs 1, 2, 3, 4, 6, 7 and 10 (top of the Drive folder, "NN Title - ModernGL first round - 1080p60", silent and with music). They stand beside your films and replace none. Songs 5, 8, 9 and 11 were built by Codex from `tools/mgl/FIRST-ROUND-SONGS.md` and delivered the same way by 06:16 UTC, so the first round is complete for all eleven songs. What the four Mac-built films taught on Linux is in `tools/mgl/FIRST-ROUND-BRIEF.md`, lessons 9 to 11. Later on December 5 Anthony handed the second round on this route to Codex ("give me a hand off to give to codex to continue enhancing and fixing the versions"): one task for each song from `tools/mgl/SECOND-ROUND-HANDOFF.md`, delivered as "NN Title - ModernGL second round - 1080p60" beside the first-round films. On your own route, please still hold second takes until he asks.
