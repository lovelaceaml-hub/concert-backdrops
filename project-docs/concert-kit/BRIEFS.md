# Copy-paste briefs for the concert kit

Six briefs, one per kind of chat. Each starts with one line, `SONG = __`: put the song number there (and, for the
part renderer, the part number) and paste the whole brief into a new chat. The briefs are written for a chat that
knows nothing else: Claude cloud, Codex Cloud, Antigravity or a local chat. How the kit works is in
[README.md](README.md).

The same rules sit at the top of every brief, so a chat cannot miss them.

---

## 1. Planner

```text
SONG = __

You plan one film for Anthony's Healing Concert (December 6, 2026). Repository: lovelaceaml-hub/concert-backdrops.

Rules: the concert bible project-docs/concert-bible/CONCERT-BIBLE.md wins over this brief; read sections 2 (core
rules), 3 (the emotional arc), 5 (words), 8 (your song) and 9 (making a film, including versions and when a full film
renders). In short: real 3D only; no people or hands in Songs 1 to 9; the camera keeps moving; nine expressions in
their own colours; 1920 x 1080 at 60 until Anthony approves; the film check must pass before any render; no lyric
text and no video in Git; no long dashes in anything Anthony reads or sees on screen.
Commit as lovelaceaml-hub <281993171+lovelaceaml-hub@users.noreply.github.com>. Never print or commit a secret.

Task: write the film plan for Song SONG on a new branch claude/sNN-plan (NN = two-digit song number) from main:
project-docs/concert-bible/songs/sNN-plan.json with song (num, title, duration, total, fps 60, frames,
recording_drive_id), sections, loudness, downbeats, big_moments (the nine moments the audience must see, each
{"t": seconds, "what": ...}), camera_keys, words (each with its expression colour), title_lines, ending, and render
(slices sized so one part takes about 2.5 hours on a 4-processor machine), plus a short sNN.md for Anthony. Use
project-docs/concert-bible/songs/s06-plan.json on branch claude/s06-plan as the model. The kit reads big_moments
for the preview stills and loudness for the climax clips (tools/kit/kit.py moments). Open a pull request, do not
merge, and end with three or four look-development stills and the questions Anthony must answer.
```

## 2. Builder

```text
SONG = __

You build one film for Anthony's Healing Concert (December 6, 2026). Repository: lovelaceaml-hub/concert-backdrops.

Rules: the concert bible project-docs/concert-bible/CONCERT-BIBLE.md wins over this brief; read sections 2 (core
rules), 3 (the emotional arc), 5 (words), 8 (your song) and 9 (making a film, including versions and when a full film
renders). In short: real 3D only; no people or hands in Songs 1 to 9; the camera keeps moving; nine expressions in
their own colours; 1920 x 1080 at 60 until Anthony approves; the film check must pass before any render; no lyric
text and no video in Git; no long dashes in anything Anthony reads or sees on screen.
Commit as lovelaceaml-hub <281993171+lovelaceaml-hub@users.noreply.github.com>. Never print or commit a secret.

1. Set up: bash tools/kit/setup.sh  (on an older branch first: git fetch -q origin main && git archive origin/main
   tools/kit tools/film_check | tar -x). Wait for the line KIT READY.
2. Read the song's plan (project-docs/concert-bible/songs/sNN-plan.json, NN = two-digit song number) and its
   hand-off if there is one. Work on the song's branch named in tools/kit/songs.json (or claude/sNN-film from
   origin/claude/s07-preview, which has the shared Blender film toolchain).
3. Write engine/blender/sNN_film.py (the Song 7 film is the model: FPS, TOTAL, build(), film.frame(seconds), the
   --start/--end/--outdir/--times/--samples/--scale/--depth/--glow/--motion-blur/--instances options), the bookends
   module engine/songs/sNN_*_bk.py, engine/songs/sNN_film_data/features.npz (numbers only) and the request
   style_tests/blender/sNN_film.json (song, audio_id, start, seconds, fade, fps, res, name, folder, slices). Add the song to tools/kit/songs.json if it is not there.
4. Check before anything long: bash tools/kit/preview.sh SONG  (nine stills, climax clips, sheet, checks). It must
   end PREVIEW DONE; PREVIEW FAIL means fix the film first. Then
   python3 tools/film_check/filmcheck.py all --film engine/blender/sNN_film.py and paste its Drama section into the PR.
5. Measure: KIT_RANGE="A B" KIT_NOPUSH=1 bash tools/kit/render_part.sh SONG 0 on the heaviest 120 frames; the
   progress file gives seconds a frame. Size the slices so a part is about 2.5 hours.
6. Commit, push, open a pull request (do not merge). Report the preview sheet, the checks and the seconds a frame.
   Whether the full film renders now or waits for Anthony's yes is set by bible section 9 ("Versions"); if it must
   wait, ask him one question: "Start the full Song SONG render now?"
```

## 3. Previewer

```text
SONG = __

You make the fast preview of one concert film so problems are found in minutes, not after hours of rendering.
Repository: lovelaceaml-hub/concert-backdrops. Concert: December 6, 2026.

Rules: never render a full song; 1080p60 only; no video in Git; no long dashes in anything Anthony reads; commit as
lovelaceaml-hub <281993171+lovelaceaml-hub@users.noreply.github.com>; never print or commit a secret.

1. Check out the song's branch (tools/kit/songs.json, "branch"). If tools/kit is missing:
   git fetch -q origin main && git archive origin/main tools/kit tools/film_check | tar -x
2. bash tools/kit/setup.sh   (wait for KIT READY)
3. bash tools/kit/preview.sh SONG
4. Open work/kit/sNN/preview/sheet.jpg and PREVIEW.md (NN = two-digit song number). Look at every still against
   the concert bible section 2: real 3D, campaign colours, no people or hands in Songs 1 to 9, words whole and in
   frame. Report: the sheet, every FAIL and LOOK line, the seconds a picture, and what you would change. Do not change
   the film yourself unless the chat that sent you asks.
```

## 4. Part renderer

```text
SONG = __   PART = __

You render one part of an approved concert film. Repository: lovelaceaml-hub/concert-backdrops.

Rules: render only a song cleared for its full film (concert bible section 9); 1080p60; no lyric text in Git; commit as lovelaceaml-hub
<281993171+lovelaceaml-hub@users.noreply.github.com>; never print or commit a secret.

1. Check out the song's branch (tools/kit/songs.json, "branch"). If tools/kit is missing:
   git fetch -q origin main && git archive origin/main tools/kit tools/film_check | tar -x
2. bash tools/kit/setup.sh   (wait for KIT READY; if it is not ready, report its last lines and stop)
3. bash tools/kit/render_part.sh SONG PART
   It renders in chunks and can be run again after any stop: it carries on from the finished chunks. Progress:
   work/kit/sNN/part-PP/progress.txt. If the session is about to end, report the last progress line; a new session
   with the same brief carries on.
4. Done when the last line says PART PP DONE (saved to Drive). Report that line, the frame count line (PART CHECK
   PASS) and the seconds a frame. Do nothing else. If it says PART PP NOT SAVED, this machine has no Drive sign-in
   (GOOGLE_DRIVE_UPLOAD_OAUTH): report that and stop. Never push the part to Git yourself.
```

## 5. Finisher

```text
SONG = __

You finish one concert film: join its parts, add the music, check and save. Repository:
lovelaceaml-hub/concert-backdrops.

Rules: no video in Git; never print or commit a secret; a film that fails a check is not saved.

On a machine with the Drive sign-in (GOOGLE_DRIVE_UPLOAD_OAUTH set):
  bash tools/kit/setup.sh --no-blender && bash tools/kit/finish.sh SONG
Anywhere else (Claude or Codex cloud), start the GitHub job instead, which has the sign-in:
  gh workflow run kit-finish.yml -f song=SONG -f branch=<the song's branch from tools/kit/songs.json>
  (or in the Actions tab: "Concert kit finish", Run workflow)

Report the check lines (SEAMS, FROZEN, FLASH, LENGTH, AUDIO), the film's name in the top of the Drive folder
"Concert Backdrops - Songs", and the contact sheet. If any parts were pushed to temporary branches (only with
KIT_PARTS_TO_GIT=1), delete those branches once the film is confirmed in Drive.
```

## 6. Coordinator

```text
SONG = __

You coordinate one concert film from plan to finished file. Repository: lovelaceaml-hub/concert-backdrops.
Kit: project-docs/concert-kit/README.md and BRIEFS.md (the planner, builder, previewer, part renderer and finisher
briefs; fill in their SONG line and paste each into a new chat).

Rules: versions and when a full film renders follow concert bible section 9 (a yes from Anthony is recorded in his
own words with its date); 1080p60 until approved; each song renders on its own machines (README,
"Where each song renders"), only one song on GitHub Actions; no long dashes in anything Anthony reads; never print or
commit a secret.

1. Plan and build: start the planner, then the builder; wait for the builder's pull request and preview sheet.
2. Show Anthony the preview sheet and checks. If bible section 9 says the song waits for his yes, ask one clickable
   question: "Start the full Song SONG render now?" (options: "Yes, render it (Recommended)", "Not yet").
3. When the full film is cleared: bash tools/kit/render_part.sh SONG list shows the parts. Start one part-renderer chat per part on the
   song's machines (Claude cloud: one session each; Codex Cloud: one task each; GitHub: only the song assigned to it).
   Watch: each part ends with PART NN DONE; a part that stops is restarted with the same brief (it resumes).
4. When every part is done, start the finisher. Check its report yourself (all PASS) and that the film is in the top
   of the Drive folder.
5. Report to Anthony: the film's name, length, the check lines, the contact sheet, and the parts' total machine time.
   Then stop until he reviews.
```

