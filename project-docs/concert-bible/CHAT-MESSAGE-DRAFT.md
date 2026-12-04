# Draft: the message to every song chat (new concert bible, December 4)

Not sent yet. Anthony reviews it first.

**Who gets it:** each chat building a film for Songs 1 to 9:

- Song 3 (Codex, Render upgrades)
- Song 4 v3 (Claude)
- Song 6 (the build session in Claude cloud, and its coordinator)
- Song 7 (Claude cloud)
- Song 9 (Codex)
- the Concert kit chat

The render-slice sessions only render what they are given, so they get nothing.

**The one line still to choose:** what happens to the renders running now (Song 4 v3 on GitHub, Song 6 in Claude cloud). The message below has both versions; one will be kept.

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

**About the render running now (one of these will be kept):**

- (A) Stop your current full render now and start the new version as soon as its check passes.
- (B) Let your current full render finish as the safety copy, and start the new version right after.

Reply on your PR with your arc table, the list of effects with their times, the check's Drama section and the time you expect the film.
