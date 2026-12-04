# Draft: the drama message to every song chat (bible 0m)

Not sent yet. Anthony reviews it first.

**Who gets it:** each chat building a film for Songs 1 to 9:

- Song 3 (Codex, Render upgrades)
- Song 4 v3 (Claude, on this Mac)
- Song 6 (the build session in Claude cloud, and its coordinator)
- Song 7 (Claude cloud)
- Song 9 (Codex)
- the Concert kit chat

The render-slice sessions only render what they are given, so they get nothing.

**The one line still to choose:** what happens to the renders running now (Song 4 v3 on GitHub, Song 6 in Claude cloud). The message below has both versions; one will be kept.

---

## Message

Anthony's new direction (2026-12-04), now concert bible section 0m on main. It overrides every "calm", "gentle", "slow" and "subtle" rule in the bible.

His words, after watching the newest full films: "Visually it looks great but the video is really boring. It barely has any effects. It needs emotion. It needs to be dramatic. There needs to be climax and low moments. None of the typography or text effects were applied."

What went wrong: the bible kept asking for calm, the film check rewarded readable words and unbroken camera moves, nothing measured drama, and no film used the lettering and effects library. "Enhance" came out as tiny tweaks: a few millimetres of drift, letters rising 5 cm.

What to do now:

1. **Pull main.** Read bible section 0m, then run `python3 tools/studio/studio.py rules`, which now prints 0m first.
2. **Write your song's emotional arc before you change the film.** List every section of the music (sync data in Drive, Status/Sync) with its time, its energy from 0 to 1, and what the light, camera, effects and words do there. Plan at least two low moments and two climaxes, with the last climax the biggest of the film.
   - **Low moments:** dim and cool, few effects, the camera nearly still, the lettering small and quiet.
   - **Builds:** the light gathers, colours warm, particles thicken, and the camera starts to travel and rise.
   - **Climaxes:** a burst of light, a big camera move (a soaring crane, a sweeping orbit, a reveal of the whole world) and the strongest effects all at once, with the lettering at its largest. It should give the audience chills.
3. **Use the lettering library for all lettering.** Make every name, phrase and meaning with `fx.Line` from `engine/blender/fx.py`, using `write`, `rise` with `fx.stagger`, `drop` and `leave`. Give each expression its own entrance. A film's own plain fade-in is no longer allowed. Use the other effects in `engine/blender/FX.md` too (comets, sparkle tiers, hearts and figures of light), and list in your PR which ones you used and where.
4. **Camera:** nearly still in the low moments, big eased moves in the builds and climaxes, never jittery, and it never stops. Cuts are allowed on strong downbeats, but every shot lasts at least 4 seconds.
5. **Light:** bold bursts on the big hits. Bright glow, but never a white-out and never a strobe (no more than three flashes a second).
6. **Run the film check until it passes:** `python3 tools/film_check/filmcheck.py check --film engine/blender/sNN_film.py`. It now fails a film unless the loudest 8 seconds move at least 3 times as much and are lit at least 2 times as strongly as the quietest 8 seconds, and it fails any lettering not made with `fx.Line`. Paste its Drama section into your PR. A film that fails does not go to the render machines.
7. **Before the full render,** put a sheet (`studio.py sheet NN`) and one clip of the biggest climax (`studio.py clip NN --from <climax time>`) in the PR, and look at them yourself against 0m.
8. **Render on your song's own route,** as before (Song 3 Codex Cloud, Song 4 GitHub Actions, Songs 6 and 7 Claude cloud). Keep every render moving until the film is in the top Drive folder (bible 0l). The words still read for 4 seconds, the nine colours stay, and there are still no people or hands.

**About the render running now (one of these will be kept):**

- (A) Stop your current full render now and start the 0m version as soon as its check passes.
- (B) Let your current full render finish as the safety copy, and start the 0m version right after.

Reply on your PR with your arc table, the check's Drama section and the time you expect the film.
