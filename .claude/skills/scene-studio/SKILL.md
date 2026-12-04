---
name: scene-studio
description: The concert films' scene studio. Use before designing, changing, checking, previewing or starting any Blender film for the Healing Concert backdrops (Songs 1 to 11), when asked to look at a moment of a song, make a still, sheet or clip, check that words are readable, use a learned effect (comet, sparkle, figures of light, written lettering), or start a new song's film.
---

# Scene studio

Read `STUDIO.md` at the top of the repository first. It explains what made Songs 3, 4 and 7 and the loop to follow.

One command does the looking and checking on the Mac, from any checkout:

```bash
python3 tools/studio/studio.py doctor                 # is everything here?
python3 tools/studio/studio.py rules                  # Anthony's standing rules (concert bible 0m and 0h)
python3 tools/studio/studio.py still 04 --at 65.2     # one frame, about 20 seconds
python3 tools/studio/studio.py check 04               # whole film, no rendering, about 5 minutes
python3 tools/studio/studio.py sheet 04               # small frames across the film
python3 tools/studio/studio.py clip 04 --from 60      # ten seconds with the music
python3 tools/studio/studio.py open 04 --at 65.2      # the real scene, open in Blender
python3 tools/studio/studio.py new 05 "Title"         # start a film from the starter (run in the song's checkout)
python3 tools/studio/studio.py fx                     # proof reel of the learned effects
```

How to work:

1. Run `rules`, then read the song's notes in `project-docs/research/EFFECTS-AND-CAMPAIGN-REPORT.md`.
2. Change one thing in the film script (`engine/blender/sNN_film.py` on the song's branch). Add `--here` to the
   commands when you are working in that branch's checkout.
3. `still` after every change. `check` before anything is shown or rendered. Then `sheet`, then one `clip`.
4. Learned effects are in `engine/blender/fx.py`; `engine/blender/FX.md` says which part does what. `import fx`.
   All lettering must be `fx.Line` (bible 0m). Write the song's emotional arc first (low moments, builds,
   climaxes) and make the loudest moment look and move very differently from the quietest: `check` fails it
   otherwise.
5. Look at the pictures yourself before you say a scene works. Report what the check found, including failures.
6. One version, then wait for Anthony (bible 0f) unless he has said to finish (bible 0l). Full films render on cloud
   machines with the Concert kit (`tools/kit`, `project-docs/concert-kit/README.md`), not on the Mac.

Limits: studio pictures are plain small renders (no finishing glow, motion blur, title or emblem). The studio waits
when the Mac's load is above 50. Songs 9 and 11 use the particle engine and preview with `tools/kit/preview.sh`.
No people or hands in Songs 1 to 9; no AI images or video anywhere.
