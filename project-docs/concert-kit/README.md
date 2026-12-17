# Concert kit

One way to set up and render every concert film, on any machine: a Claude cloud session, a Codex Cloud task, a
GitHub Actions runner, an Antigravity agent, or any Linux computer. Built December 4, 2026, so that no chat has to
build its own setup again. It reuses what already worked: Song 4's timed-retry setup, Song 7's resumable part runner
and temporary-branch hand-over, Song 9's ModernGL range renderer, `tools/drive_sync.py`,
`engine/blender/composite_film.py` and `tools/film_check`. What a film should be is in the
[concert bible](../concert-bible/CONCERT-BIBLE.md); the kit enforces its section 9 film check before any full render.

## The four commands

Run them from a checkout of the song's branch, with the kit laid over it (see "Getting the kit" below).

| Command | What it does | Time |
| --- | --- | --- |
| `bash tools/kit/setup.sh` | Installs Blender 5.2.4 (pinned, checksum-checked), ffmpeg, headless OpenGL, the Python packages and the fonts. Every download has a time limit and is retried. Ends with `KIT READY` or a list of what is missing. | first run: see the test below; second run: seconds |
| `bash tools/kit/preview.sh 6` | The look-and-check loop before any full render (ends PREVIEW FAIL, exit 2, when a check fails: then nothing renders): nine stills at the plan's key moments, a 10-second clip around each climax, a contact sheet, and the automatic checks (no people or hands in Songs 1 to 9, no long dashes on screen, the film check of bible section 9: camera at least 3 times and light at least 2 times from the quietest music to the loudest, all lettering `fx.Line`, every word readable; no frozen frames or flashes). | minutes, not hours |
| `bash tools/kit/render_part.sh 6 12` | Runs the film check first (`python3 tools/film_check/filmcheck.py check`, about 5 minutes, once per unchanged film on each machine) and refuses a Blender film that fails it: FILM CHECK FAIL, exit 4, nothing renders. Then renders part 12 of Song 6. Resumable: run it again after any stop. Saves the part to Drive `Status/Render/S06 parts`. Without the Drive sign-in it keeps the part on the machine and says PART NOT SAVED: video never goes into Git (the repository is public). | hours (one part) |
| `bash tools/kit/finish.sh 6` | Joins the parts, adds the concert recording, runs the seam, frozen-frame, audio and length checks, makes the contact sheet and saves the film to the top of the Drive folder. | 20 to 40 minutes |

`bash tools/kit/render_part.sh 6 list` shows the parts and their frames. The finish runs on GitHub, in the job
**Concert kit finish** (Actions tab, or `gh workflow run kit-finish.yml -f song=6 -f branch=claude/s06-film`), which
has the Drive sign-in and reads the parts from Drive.

**Parts reach Drive only from a machine with the Drive sign-in** (`GOOGLE_DRIVE_UPLOAD_OAUTH` and `DRIVE_UPLOAD_FOLDER_ID`, the same
values as the GitHub secret and variable). GitHub runners have it. A Claude cloud or Codex Cloud machine needs it set as a secret in its
environment; until then a part renders and is checked there but cannot be handed over. The older hand-over, parts
pushed in pieces to temporary branches (Songs 3, 7 and 9 used it), puts video on the public repository, so the kit
does it only when `KIT_PARTS_TO_GIT=1` is set on purpose.

## Where each song renders

Anthony, 2026-12-03 night: each song renders on its own machines; only one song uses GitHub.

| Song | Frames render on | Engine | Branch | Finished by |
| --- | --- | --- | --- | --- |
| 3 I Reminisce About Your Love | Codex Cloud | Blender | `claude/s03-rich-0g-review` | Concert kit finish (GitHub) |
| 4 I'm Sorry, Please Forgive Me | GitHub Actions | Blender | Song 4 v2 at `d23a6cae` | its own workflow `s04-film.yml` |
| 6 Heavenly Mother Tells Us to Be Grains | Claude cloud | Blender | `claude/s06-film` | Concert kit finish (GitHub) |
| 7 May No One Ever Feel Lonely | Claude cloud | Blender | `claude/s07-preview` | its own workflow `s07-film.yml`, or Concert kit finish |
| 9 Let's Save the World | Codex Cloud | ModernGL (p3d) | `codex/s09-puzzle-earth` | Concert kit finish (GitHub) |

The song list is `tools/kit/songs.json`. A song's request JSON on its branch (for example
`style_tests/blender/s06_film.json`) wins over it, and a `"kit"` block inside that request wins over both, so a
builder changes their own song without touching the kit.

## Setting the Claude cloud environment (the one thing for Anthony)

In Claude (claude.ai/code), open the environment **Church media**, choose to edit it, and paste this single line into
**Setup script**, then save:

```bash
cd "$(git rev-parse --show-toplevel 2>/dev/null || find / -maxdepth 4 -type d -name concert-backdrops 2>/dev/null | head -1)" && { test -f tools/kit/setup.sh || { git fetch -q origin main && git archive origin/main tools/kit tools/film_check | tar -x; }; } && bash tools/kit/setup.sh
```

It is `bash tools/kit/setup.sh` with two safety steps in front: it finds the project folder, and on an older song
branch that does not have the kit yet it takes the kit from `main` without changing the branch. Claude keeps a copy
of the finished machine when setup takes under about five minutes, so later sessions start ready.

If the environment's network setting is **Limited**, add `download.blender.org` (and, as spares,
`mirrors.ocf.berkeley.edu` and `ftp.nluug.nl`) to its allowed domains. Package sites (Python, npm, Ubuntu) are
already allowed there.

## Getting the kit onto a song's branch

New song branches made from `main` already have it. On an older branch, take it from `main` without committing it:

```bash
git fetch -q origin main && git archive origin/main tools/kit tools/film_check | tar -x
```

GitHub workflows do the same with two checkouts (see `.github/workflows/kit-finish.yml`). Song 4's workflow is left
as it is while its film is unfinished; when that film is done, its setup steps can be replaced by
`bash tools/kit/setup.sh` (render jobs) and `bash tools/kit/setup.sh --no-blender` (the finish job).

## Settings worth knowing

All optional, set in front of a command: `KIT_CHUNK` frames per chunk, `KIT_WORKERS` processes, `KIT_RANGE="A B"`
a test stretch, `KIT_NOPUSH=1` keep the part here, `KIT_AUDIO=/path` the recording when there is no Drive sign-in,
`KIT_SAMPLES` and `KIT_SCALE` for previews, `KIT_FILMCHECK=0` skip the 5-minute film check in the preview (`render_part.sh` always runs it), `KIT_CACHE` where
downloads live (default `~/.cache/concert-kit`).

## Rules the kit keeps

Versions and when a full film renders follow the concert bible, section 9. A film must pass its preview and film
check before any part renders (section 9): `render_part.sh` runs the check itself and will not render a film that
fails (test stretches with `KIT_RANGE` skip it; ModernGL films cannot be read by the check). `preview.sh` never
renders a full song. 1080p60 until a film is approved. No lyric text and no video in
Git: parts go to Drive (temporary part branches only with `KIT_PARTS_TO_GIT=1`). Commits as `lovelaceaml-hub
<281993171+lovelaceaml-hub@users.noreply.github.com>`. Secrets are never printed or committed.

Copy-paste briefs for each kind of chat: [BRIEFS.md](BRIEFS.md).

## Test record (December 4, 2026, clean GitHub runners, 4 processors, `.github/workflows/kit-test.yml`)

| What | Result |
| --- | --- |
| `setup.sh` first run on a clean machine | 42 s and 58 s in the two dedicated runs; 38 to 246 s across all seven clean machines (one slow Ubuntu mirror) |
| `setup.sh` second run | 1 s, both times |
| `setup.sh --no-blender` (finishing machine) | 22 to 27 s |
| Song 4 preview (Blender, `claude/s04-film-v2`): nine stills and frames 5400 to 5520 at 960 x 540, 2 samples | 4.2 s a picture (wall clock, two Blender processes); titles and ending 0.5 s a picture; 15 minutes in all, including the 5-minute word and camera check |
| Song 4 part runner, same 120 frames, finished at 1920 x 1080 | 5.3 s a finished frame; frame count PASS; running it again took 5 s (nothing re-rendered) |
| Song 9 preview (ModernGL, `codex/s09-puzzle-earth`): nine stills and frames 1800 to 1920 at 1920 x 1080 | 0.3 s a picture (wall clock, one process per processor); 52 s in all |
| Song 9 part runner, same 120 frames | 0.1 s a finished frame (three workers); frame count PASS; running it again took 1 s |
| Note | These two Song 9 runs were on GitHub, where Song 9 should not render (it is a Codex Cloud song). The test now uses a stand-in ModernGL scene with no song, `tools/kit/test/p3d_fixture.py` (test number 98), instead. |
| `finish.sh` on three generated test parts, out of frame order | checksums, join, SEAMS, FROZEN, FLASH, LENGTH and AUDIO all PASS; contact sheet made |
| Checks on real films | Song 4: no people modules and no long dashes; the word check found 2 of 12 pieces of lettering short of 4 seconds and two named moments out of the picture ("the green ring reaches the gold ring" at 1:04.6, "the blue drop far out" at 2:21.4). Song 9: the person detector asked for a look at one still (a puzzle piece) |

Not yet run for real: a part's hand-over to Drive from `render_part.sh`, `finish.sh` reading parts from Drive or branches, and the kit inside a Claude cloud or Codex Cloud
session. The two contact sheets are in Drive, `Status/Preview/S04` and `Status/Preview/S09`.

## Keeping a render reproducible

The kit stamps each new part with the inputs used to render it. It checks the recording, source code, assets, font inputs and render settings before reusing work. An old partial render without a matching stamp is rebuilt once. Finish checks every part's transport checksum, frame count and input stamp. A complete set of legacy parts without stamps can still be joined, with its provenance limitation recorded in the report.

The portable font downloader verifies the three npm package checksums. When upgrading these fonts, update the root npm lock and the portable kit pins together, then run the font-pin regression and reconstruct the reference fonts. Use a separate output directory to compare the typography before adopting an upgrade.
