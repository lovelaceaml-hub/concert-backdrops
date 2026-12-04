# The scene studio

Anthony, 2026-12-03, looking at the sheets of Songs 3, 4 and 7: "What environments were set up to make these designs.
That is what I want. Combine all of this, everything we talked about, into a real useable environment."

This page is that environment: what made those three films, gathered into one place with one command, so any chat
(Claude, Codex, Antigravity) can design, look, check and render a song the same way.

## What made Songs 3, 4 and 7

Those films did not come from an editing program. Each one is a **scene written as a script**: a Python file that
builds a real 3D world in Blender (the paper table, the lake, the lanterns) and poses it for any moment of the song.
Six things worked together:

| Piece | What it is | Where it lives |
| --- | --- | --- |
| The film script | One file per song. It builds the world once and answers "what does second 65.2 look like?" | `engine/blender/sNN_film.py` on the song's branch |
| The shared kit | Paper, glass, mist, night sky, camera, lamps, lettering, the finishing glow and the join to the title and ending | `kit.py`, `passes.py`, `post.py`, `composite_film.py`, `motion_pass.py`, `particles.py` beside the film script |
| The music plan | Real beats, downbeats, loudness and sections measured from the recording, so things land on the music | `project-docs/concert-bible/songs/sNN-plan.json`, made by `tools/music_sync` |
| The fonts and colours | Cormorant Garamond and Jost; the campaign's nine colours | `tools/setup_fonts.py`; the colour list is in every film script |
| The render machines | Many cloud machines each render a few seconds; a last job joins them with the recording | GitHub Actions, Claude cloud, Codex Cloud (see "Machines") |
| The rules | Anthony's three main things and six rules | [Concert bible](project-docs/concert-bible/CONCERT-BIBLE.md), section 0h first |

What was missing was the part in the middle: a fast way to **look** before spending hours of rendering, a list of
**learned effects** ready to use, and a **starting point** for a new song. Those are now built, and the studio command
ties them together.

## The studio in one command

```bash
python3 tools/studio/studio.py doctor
```

| Command | What you get | Time on the Mac |
| --- | --- | --- |
| `doctor` | A list of everything the studio needs, each marked ok or missing, with the fix | seconds |
| `songs` | Which songs have a film script and on which branch | seconds |
| `rules` | Anthony's standing rules, printed from the concert bible | seconds |
| `still 04 --at 65.2` | One frame of Song 4 at 1:05.2 | about 20 seconds |
| `check 04` | The whole film stepped through without rendering: is every word readable for 4 seconds, does the camera ever stop, is each moment in the picture, is each expression in its colour | about 5 minutes |
| `sheet 04` | Small frames across the whole film on one page | about 2 minutes |
| `clip 04 --from 60` | Ten moving seconds with the very recording the film was timed to | minutes for a light scene; up to 40 for a heavy one like Song 4's lake |
| `open 04 --at 65.2` | The real scene open in Blender: turn it, look through the camera, move a light | seconds |
| `new 05 "God Bless You!"` | A new film script for Song 5 from the starter, with the shared kit and the effects beside it | seconds |
| `fx` | The proof reel of the learned effects | about an hour |

The studio fetches each song's branch into its own folder (`work/studio/songs`), so the commands work from any
checkout and never disturb the folder you are in. Add `--here` to use the folder you are in. Results go to
`work/studio/out/<song>/`. `clip` adds `--to-drive` to copy the clip to the top of the Drive folder.

## The loop that keeps scenes beautiful

1. **Read the rules** (`rules`) and the song's notes in the [effects and campaign report](project-docs/research/EFFECTS-AND-CAMPAIGN-REPORT.md).
2. **Start or open the film script** (`new`, or the song's branch). Change one thing.
3. **Look at one frame** (`still`). Twenty seconds, not twenty minutes.
4. **Look at the scene itself** when a frame is not enough (`open`).
5. **Check the whole film without rendering** (`check`). Fix what it finds.
6. **Look at the whole film small** (`sheet`), then **one moving moment with the music** (`clip`).
7. **Show Anthony.** One version, then wait for his word (bible 0f), unless he has said to finish (bible 0l).
8. **Render on the cloud machines** with the Concert kit, and finish.

Steps 3 to 6 cost minutes on the Mac. A full film costs about 90 machine-hours. The loop exists so that those hours
are only spent on a film that has already passed.

## The learned effects

Every lesson from the 26 videos in the Effects playlist, and the figures of light from the church's own videos, is a
working part in [engine/blender/fx.py](engine/blender/fx.py). [FX.md](engine/blender/FX.md) lists each video, what it
taught, the part that does it and where to use it. The proof reel shows each part moving. A film script uses one with
two lines:

```python
import fx
comet = fx.Comet("word", path, "#FFD27A")     # build once
comet.frame(t)                                 # every frame
```

The starter film (`tools/studio/starter_film.py`) is a working example: nine lights in the nine colours arriving in
turn, a light that travels to a paper heart, an expression written in its colour, a camera that never stops. It
passes the check as it stands.

## Machines

| Where | Used for | How |
| --- | --- | --- |
| The Mac (M1 Pro) | Looking: stills, sheets, clips, the check, the open scene, the proof reel | `tools/studio/studio.py`. It waits when the Mac is busy (load above 50) |
| Cloud machines | The full films | The Concert kit: `tools/kit` (`setup.sh`, `preview.sh`, `render_part.sh`, `finish.sh`), guide in `project-docs/concert-kit/README.md` |
| GitHub Actions | One song at a time, 40 machines | The song's own workflow |

Each builder renders on its own machines: Song 3 on Codex Cloud, Song 4 on GitHub Actions, Songs 6 and 7 on Claude
cloud. The studio and the Concert kit read the same song list, so a song set up for one is set up for the other.

## Rules the studio keeps in front of you

From the concert bible, sections 0m (Anthony, 2026-12-04) and 0h (2026-12-03). Run `studio.py rules` for the current words.

- Songs 1 to 9 are about the campaign. Songs 10 and 11 are about the Church of God and can be epic.
- No still images. No AI images or video. Real 3D only, no flat layers.
- Every song has an emotional arc: dim, nearly still low moments, builds, and climaxes with a burst of light, a big
  camera move and the strongest effects. The last climax is the biggest. The camera never stops.
- All lettering is made with `fx.Line` (write, rise, drop, leave). `check` fails a film without real drama or with
  lettering made any other way.
- Every word readable, in frame, for 4 seconds. Nine expressions, each in its own colour.
- No people or hands in Songs 1 to 9, only the expression symbols.

## What the studio does not do

- It does not make a design by itself. It makes looking fast, so many more ideas can be tried and judged.
- The `still`, `sheet` and `clip` pictures are plain small renders: no finishing glow, no motion blur, no title or
  emblem. They show composition, colour, timing and words. The finished look comes from the full render.
- `open` shows the scene for looking. A change made inside Blender is not saved back to the film script.
- Songs made with the particle engine (Song 9, Song 11) are not Blender film scripts. They preview with the Concert
  kit (`tools/kit/preview.sh`).
- Claude's live link into Blender (the Blender connection in `.mcp.json`) only works while Blender is open on the Mac
  with its connection started. The studio does not need it.
