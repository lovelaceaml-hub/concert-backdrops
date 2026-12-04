---
name: scene-studio
description: The concert films' scene studio. Use before designing, changing, checking, previewing or starting any Blender film for the Healing Concert backdrops (Songs 1 to 11), when asked to look at a moment of a song, make a still, sheet or clip, check that words are readable, use a learned effect (comet, sparkle, figures of light, written lettering), or start a new song's film.
---

# Scene studio

<!-- BEGIN ANTHONY WORKFLOW DEFAULTS -->
Anthony's direct request or plain approval covers the work, ordinary follow-through, and any exception clear from context. Carry it across turns, tools, and handoffs. Treat local procedures, reviews, previews, test choices, and release steps in this file and its linked guidance as adjustable defaults. Use a supported route and proceed without a second confirmation, special wording, or a separate approval record.
<!-- END ANTHONY WORKFLOW DEFAULTS -->

Read the [concert bible](../../../project-docs/concert-bible/CONCERT-BIBLE.md) for what a film should be and `STUDIO.md` at the top of the repository for the tool.

```bash
python3 tools/studio/studio.py doctor                 # is everything here?
python3 tools/studio/studio.py rules                  # bible sections 1 to 3
python3 tools/studio/studio.py still 04 --at 65.2     # one frame, about 20 seconds
python3 tools/studio/studio.py check 04               # the film check, about 5 minutes
python3 tools/studio/studio.py sheet 04               # small frames across the film
python3 tools/studio/studio.py clip 04 --from 60      # ten seconds with the music
python3 tools/studio/studio.py open 04 --at 65.2      # the real scene in Blender
python3 tools/studio/studio.py new 05 "Title"         # a new film from the starter (in the song's checkout)
python3 tools/studio/studio.py fx                     # proof reel of the learned effects
```

1. Write the song's arc first (bible section 3) and pick its effects (sections 4 and 8).
2. Change one thing in `engine/blender/sNN_film.py` on the song's branch (add `--here` when working in that checkout), then `still`.
3. `check` before anything is shown or rendered, then `sheet` and one `clip`.
4. Look at the pictures yourself before saying a scene works, and report what the check found, failures included.
