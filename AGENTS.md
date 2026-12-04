# Concert backdrops: start here

Films for the Healing Concert, *The Words of Mother's Love That Bring Peace*, LV Zion, December 6, 2026. Eleven songs; each film plays behind the performers.

Read these three, in this order, and nothing else first:

1. **[Concert bible](project-docs/concert-bible/CONCERT-BIBLE.md)**: every rule for every film (what the concert needs, the hard rules, the emotional arc, the required effects, words, look, bookends, each song, how a film is made). It wins over every other page.
2. **[Project status](project-docs/production-system/PROJECT-STATUS.md)**: where each song is right now.
3. **[Studio](STUDIO.md)**: the one command for designing, looking at and checking a film (`python3 tools/studio/studio.py`).

Live dashboard and Anthony's notes: the [concert planner](https://claude.ai/artifact/1SAvCedZLDEPTJzr1kChaj). Finished videos: the top of the Google Drive folder **Concert Backdrops - Songs**.

**Concert kit: set up and render the same way on every machine (2026-12-04).** `bash tools/kit/setup.sh` (ends with KIT READY), `tools/kit/preview.sh SONG` before any full render, `tools/kit/render_part.sh SONG PART`, `tools/kit/finish.sh SONG`. Where each song renders, the Claude cloud setup line and copy-paste briefs for every role: [project-docs/concert-kit/README.md](project-docs/concert-kit/README.md).

## Working with Anthony

- His direct request or plain approval covers the action and its normal steps. Carry it through (branch, commit, push, PR, merge, render, deliver) without asking again. Ask only when a choice genuinely changes what he gets, with short options and a recommendation.
- When he gives a new direction, put it in the concert bible in his words with the date, and tell the song chats.
- Write for him in plain language. No long dashes.

## Standing setup

- **Where films render:** each song on its own machines (bible section 9). Codex tasks never use GitHub Actions. GPU work may use his Mac (an M1 Pro): check the one-minute load first, stop above 50, run with `nice -n 19`; `pipeline/render.py` needs its explicit local allowance.
- **Drive:** `tools/drive_sync.py` lists, gets and puts files in the Drive folder with the `GOOGLE_DRIVE_OAUTH` secret (GitHub) or environment variable (Claude cloud "Church media"). A song's chosen recording in `project-docs/production-system/catalogs/songs.json` may be downloaded even when it is shared from another account.
- **Music sync:** `tools/music_sync` and the "Music sync" cloud job give beats, sections, loudness and sung-word timing (Drive, Status/Sync). Word timing is copyrighted lyrics and stays in Drive. Timing is a suggestion until someone listens.
- **Playback at the concert** is not decided: every film exports its section markers for show software (`cues.csv`) and for the live engine (`cues.py`).
- **Git:** commit as `lovelaceaml-hub <281993171+lovelaceaml-hub@users.noreply.github.com>`. Never print, copy or commit secrets, lyric text or video.
- **Keep the tools:** Blender, the Three.js preview, Remotion, Video Shotcraft and the Blender MCP stay set up and reusable. Improve the current engine; do not replace it.

## Where things are

| Folder | What it holds |
| --- | --- |
| `engine/blender/` | `fx.py` and `FX.md`, the learned effects and lettering. Each song's film script and the shared film kit (`kit.py`, `post.py`, particles, compositing) are on that song's branch |
| `engine/` | the particle engine (`p3d`), live engine, songs' particle scenes |
| `tools/studio/`, `tools/film_check/`, `tools/kit/` | look at, check and render a film |
| `tools/` | `drive_sync.py`, `music_sync`, the Song 11 tools (`s11_*`, `nine_colours_minor`) and the older render tools; song-only tools live on their song's branch |
| `project-docs/concert-bible/` | the bible and each song's plan |
| `project-docs/research/` | the effects playlist and campaign study |
| `project-docs/production-system/` | status, song catalogs, Song 11 plan, deliveries |
| `project-docs/archive/` | everything superseded, kept for history, including retired tools (`archive/tools/`) |
| `.github/workflows/` | the cloud render, sync and check jobs |
