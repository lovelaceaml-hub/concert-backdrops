# Concert backdrops: start here

<!-- BEGIN ANTHONY WORKFLOW DEFAULTS -->
Anthony's direct request or plain approval covers the work, ordinary follow-through, and any exception clear from context. Carry it across turns, tools, and handoffs. Treat local procedures, reviews, previews, test choices, and release steps in this file and its linked guidance as adjustable defaults. Use a supported route and proceed without a second confirmation, special wording, or a separate approval record.
<!-- END ANTHONY WORKFLOW DEFAULTS -->

Films for the Healing Concert, *The Words of Mother's Love That Bring Peace*, LV Zion, December 6, 2026: eleven songs, each with a film behind the performers.

1. **[Concert bible](project-docs/concert-bible/CONCERT-BIBLE.md)**: everything about making a film, in one place (the aim, core rules, emotional arc, effects, words, look, bookends, each song, how a film is made, shared setup).
2. **[Project status](project-docs/production-system/PROJECT-STATUS.md)**: where each song is now.
3. **[Studio](STUDIO.md)**: the tool for looking at and checking a film (`python3 tools/studio/studio.py`).

Anthony's notes and the newest stills are on the [concert planner](https://claude.ai/artifact/1SAvCedZLDEPTJzr1kChaj); finished videos are at the top of the Google Drive folder **Concert Backdrops - Songs**.

**Concert kit: set up and render the same way on every machine (2026-12-04).** `bash tools/kit/setup.sh` (ends with KIT READY), `tools/kit/preview.sh SONG` before any full render, `tools/kit/render_part.sh SONG PART`, `tools/kit/finish.sh SONG`. Where each song renders, the Claude cloud setup line and copy-paste briefs for every role: [project-docs/concert-kit/README.md](project-docs/concert-kit/README.md).

## Working with Anthony

- When a choice changes what he gets, pick the recommended option and state it.
- Put each new direction into the bible section it belongs to, in his words with the date, and tell the song chats.
- Write for him in plain language, without long dashes.

## Where things are

| Folder | What it holds |
| --- | --- |
| `project-docs/concert-bible/` | the bible, planner files and reference cards |
| `project-docs/production-system/` | the status page, song catalogs, deliveries and the Song 11 plan |
| `project-docs/research/` | the effects playlist and campaign study |
| `project-docs/archive/` | superseded pages and retired tools, for history only |
| `engine/blender/` | `fx.py` and `FX.md`, the learned effects and lettering; each song's film script and the shared film kit are on that song's branch |
| `engine/` | the particle engine (`p3d`), the live engine and the particle songs |
| `tools/` | the studio, film check, the concert kit (`tools/kit`), `drive_sync.py`, `music_sync`, the Song 11 tools and the render tools |
| `.github/workflows/` | the cloud render, sync and check jobs |
