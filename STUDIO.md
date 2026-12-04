# The scene studio

One command for designing, looking at and checking a concert film, the same way from any chat (Claude, Codex, Antigravity). Built at Anthony's request on December 3: "Combine all of this, everything we talked about, into a real useable environment." What a film should be is in the [concert bible](project-docs/concert-bible/CONCERT-BIBLE.md); this page is only about the tool.

## How a film is built

Each Blender film is a Python script, `engine/blender/sNN_film.py` on the song's branch, that builds a real 3D world and poses it for any second of the song. Beside it on that branch sit the shared film kit (`kit.py`, `passes.py`, `post.py`, `composite_film.py`, `motion_pass.py`, `particles.py`) and the song's music plan (`project-docs/concert-bible/songs/sNN-plan.json`, from `tools/music_sync`). The learned effects and lettering are in `engine/blender/fx.py` on main. Fonts come from `tools/setup_fonts.py`.

## Commands

```bash
python3 tools/studio/studio.py doctor
```

| Command | What you get | Time on the Mac |
| --- | --- | --- |
| `doctor` | everything the studio needs, each marked ok or missing, with the fix | seconds |
| `songs` | which songs have a film script, and on which branch | seconds |
| `rules` | the bible's sections 1 to 3 | seconds |
| `still 04 --at 65.2` | one frame at 1:05.2 | about 20 seconds |
| `check 04` | the film check: the whole film stepped through without rendering ([its guide](tools/film_check/README.md)) | about 5 minutes |
| `sheet 04` | small frames across the whole film on one page | about 2 minutes |
| `clip 04 --from 60` | ten moving seconds with the recording | minutes; up to 40 for a heavy scene |
| `open 04 --at 65.2` | the real scene open in Blender to turn, look through and relight | seconds |
| `new 05 "God Bless You!"` | a new film script from the starter, with the kit and effects beside it | seconds |
| `fx` | the proof reel of the learned effects | about an hour |

The studio fetches each song's branch into `work/studio/songs`, so it works from any checkout without touching yours; add `--here` to use the folder you are in. Results go to `work/studio/out/<song>/`. `clip --to-drive` copies the clip to the top of the Drive folder.

## The loop

1. `rules`, and the song's notes in the [effects and campaign report](project-docs/research/EFFECTS-AND-CAMPAIGN-REPORT.md).
2. Change one thing in the film script (or start one with `new`).
3. `still` after each change; `open` when a frame is not enough.
4. `check` and fix what it finds, then `sheet`, then a `clip` of the biggest climax.
5. Show Anthony, then render (bible section 9).

Steps 3 and 4 take minutes; a full film takes about 90 machine-hours, so those hours go only to a film that has passed.

## Using an effect

[FX.md](engine/blender/FX.md) lists each playlist video, what it taught and the `fx.py` part that does it:

```python
import fx
comet = fx.Comet("word", path, "#FFD27A")     # build once
comet.frame(t)                                 # every frame
```

The starter film (`tools/studio/starter_film.py`) is a working example that passes the check.

The second set (December 4) adds the song's arc (`fx.Arc`, `fx.swell`), `fx.Burst`, `fx.add_wave`, `fx.Confetti`, `fx.Rays`, `fx.Gather`, `fx.Flakes`, curling lines (`fx.Filament`, `fx.Dotted`), the lit `fx.Earth`, `fx.water`, see-through `fx.paper` and `fx.gold`, and, after Anthony asked for every model to reach the lantern's quality, the heart lantern (`fx.lantern_heart`), lettering as an object (`fx.Letters`), glitter ribbons (`fx.Silk`), a real night sky (`fx.galaxy`), real air for light shafts (`fx.haze`), `fx.Streamers`, and the real Earth's maps (`assets/earth`). Their proofs (`burst`, `wave`, `confetti`, `rays`, `gather`, `flakes`, `flourish`, `earth`, `lamps`, `climax`) are in `tools/fx_demo/reel.py`; `climax` shows a whole low, build, climax and release driven by one arc, and `lamps` is the standard every model is held to. One frame of any proof: `python3 tools/fx_demo/make_reel.py --cpu --still --only lamps --at 0.5,8.6 --scale 0.5`. These proofs are heavy, so the whole reel is rendered by the cloud job `fx-reel.yml` (push a change to `tools/fx_demo/cloud-reel.json` on a `claude/` branch).

## Limits

- Studio pictures are plain small renders (no finishing glow, motion blur, title or emblem); they show composition, colour, timing and words.
- A change made inside Blender with `open` is not saved back to the script.
- The studio waits while the Mac's load is above 50.
- Songs 9 and 11 use the particle engine and preview with the Concert kit (`tools/kit/preview.sh`, PR 185).
- The Blender MCP connection in `.mcp.json` works only while Blender is open with its connection started; the studio does not need it.
