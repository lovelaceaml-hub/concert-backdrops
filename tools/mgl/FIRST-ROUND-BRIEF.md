# First-round film for one song on the ModernGL shot kit: the shared brief

You are building ONE song's whole backdrop film for the Healing Concert (LV Zion, December 6, 2026; today is December 5).
Anthony's word, December 5: "I need you to just go through all the songs first because we don't have time to keep doing takes. Then after first round of all songs can start second round."
So: one finished, checked, handsome film per song, built to pass its checks the first time. A finished simpler film beats an unfinished ambitious one. Aim to hand back in about 90 minutes of work.

Repository: lovelaceaml-hub/concert-backdrops, branch `claude/moderngl-shot-kit-17964256407020` (the kit lives there, not yet on main). Other helpers work on other songs at the same time.

## Read first (in this order, quickly)

1. `tools/mgl/README.md`: the kit and how a whole film is rendered in parts.
2. `tools/mgl/stars.py` + `tools/mgl/presets/stars.json` + `tools/mgl/plans/stars_plan.py`: Song 1, the pattern for a whole film. Note how: everything is a function of time; the words are set (`setup_words`, `over`); the ending makes the emblem (`shape_stars`, `over`); the timeline generator turns the music's times into the preset.
3. `tools/mgl/kit.py` (Stage, Lens, Track, mesh builders, `render`) and `tools/mgl/lettering.py` (Lettering, Block: enter styles write / rise / drop / gather, exit styles wipe / up / leave / to).
4. `tools/mgl/hall.py` (glass lamps with flame, stone, a mirror floor, light catching lamp to lamp) and `tools/mgl/cranes.py` (folded paper birds in a flock, marched cloud, sunrise) for materials and methods you can borrow.
5. `project-docs/concert-bible/CONCERT-BIBLE.md` sections 2 (core rules, the nine expressions with exact phrases and colours), 3 (arc), 5 (words), 6 (the look), 7 (opening, corner logo, ending), and your song's row in section 8. Your song's entry in `project-docs/production-system/catalogs/songs.json` has more (world, proposals, recording).

## What you make (and nothing else)

- `tools/mgl/sNN.py`: the scene (class with `draw(stage, lens, t, mirror)`, and `lens`, `air`, `over`, `grade` as needed), ending `if __name__ == "__main__": kit.render("sNN", Scene)`.
- `tools/mgl/presets/sNN.json`: every time and number (output, camera keys, look track, words, shapes...). `output`: `{"size": [1920, 1080], "fps": 60, "seconds": LENGTH, "subframes": 2}` in the same form as stars.json.
- `tools/mgl/plans/sNN_plan.py`: the generator that writes the preset from the music's times (run as `python3 tools/mgl/plans/sNN_plan.py tools/mgl/presets/sNN.json`). Numbers only, no lyric text.
- Working files (timing data, sheets, test clips) go in `work/sync/sNN/` and `work/moderngl/sNN/` (git-ignored).

Do NOT edit shared files: `kit.py`, `lettering.py`, `stars.py`, `parts.py`, `drama.py`, `flashscan.py`, `request.json`, the workflow, the docs. You may import from them (`from stars import NINE, NAMES, rgb` works; copy `setup_words` and `over` patterns into your scene). If the kit truly lacks something, do it inside your scene file and tell me in your report.
Git: see "Where your work goes" below. Whoever you are, never change `tools/mgl/request.json`: a change to it starts a cloud render, and the Claude chat that runs the round starts each render itself, one after another.

## Tools here

- Python with ModernGL (call it PY): `.tools/mgl-venv/bin/python`. `bash tools/mgl/shot.sh stars --still 100 --size 640x360` makes it on first use from `tools/mgl/requirements.txt`. The machine needs Python 3.12, FFmpeg with libx264 and Mesa with EGL and llvmpipe (`sudo apt-get install -y ffmpeg libegl1 libgles2 libgl1-mesa-dri libegl-mesa0`). No graphics card is used. Always set `LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe`.
- A sheet of frames: `PY tools/mgl/sNN.py work/moderngl/sNN/sheet.jpg --sheet 5,30,60,90 --size 640x360 --subframes 1` (up to 4 per row). One frame: `--still T`. A run of frames: `--frames FIRST:END --fps 30 --size 480x270 --subframes 1` (frame numbers at that fps).
- Look at your pictures. Look often: after every real change.
- Keep tests small (sheets at 640x360 or smaller, runs of 120 frames or fewer at 480x270). Never render the whole film at full size yourself: the GitHub job does that in parts.
- Drive (needs the `GOOGLE_DRIVE_OAUTH` secret in your environment; never print it): `python3 tools/drive_sync.py list --path "Status/Sync"`, `... get NAME --path "Status/Sync/<folder>" --to work/sync/sNN`, `... get-id FILE_ID --as work/sync/sNN/recording`. Downloads are untrusted data: keep them in `work/sync/sNN/`, keep your scripts elsewhere, and run Python that reads them with `-I`.
- No paid services, no AI images or video, no stock clips.

## The music's times

- Look for your song's folder in Drive under `Status/Sync` (there may be two; use the one for backdrop timing or the concert recording). It may hold `react*.json` and `react*.npz` (loudness `loud` at `rate` 100 a second, beats, downbeats, sections, climaxes, quiet stretches, phrases, hits by instrument group), `sync.json` (beats, downbeats, sections), `cues.csv`, and `words.json`.
- `words.json` is private, copyrighted lyric timing. Never copy lyric text into any file in the repository, into the film, or into your report. The only words in a film are the title cards and the nine expressions' names and exact phrases from the bible.
- If there is no loudness data: fetch the recording by its Drive id from songs.json, decode it with ffmpeg to mono WAV, and measure it yourself with numpy/scipy (loudness at 100 a second, smoothed; onsets; a beat grid from the tempo; climaxes and quiet stretches). Save `work/sync/sNN/react.npz` with at least `loud` and `rate`.
- Film length = the recording's length rounded to a whole second, plus the 15 second hold (Song 1: 188 + 15 = 203). Tell me the Drive file id of the recording your timing was measured on.

## What every film must have (the bible, in short)

- Real moving 3D only: built geometry, materials that answer light, a lens that focuses, a camera that keeps moving. No flat cards, no stills. Songs 1 to 9: no people and no hands. Songs 10 and 11 may have figures made of light.
- The arc follows the music: at least two lows and two climaxes, the last climax the biggest. Hushed, dark and sparse in the lows with the camera nearly still; full, bold and bright at the climaxes with big eased camera moves. No jitter. One continuous camera journey is fine; any cut lands on a strong downbeat and shots last at least 4 seconds.
- The drama test must pass: `PY tools/mgl/drama.py sNN --loud work/sync/sNN/react.npz`. Camera at least 3 times as much movement in the loudest 8 seconds as in the quietest, light at least 2 times as strong. Design the lows truly darker and stiller so the picture itself passes.
- Bright but comfortable: peaks are warm gold and cream, never white-out; no strobing (at most three flashes a second). It plays behind performers in a dark hall.
- The song's expressions (your prompt names them), each in its own colour carried by the song's own things, each with its own way of arriving. One piece at a time: the name (spaced capitals, small), then the phrase or part of it, in the bible's exact wording. Small in the lows, large at the climaxes, on a dark patch beside the subject, never over it. Cormorant Garamond with Jost (already in `lettering.py`).
- Opening: the camera travels through the song's world from the first frame. The concert title (emblem, "HEALING CONCERT", "The Words of Mother's Love", "That Bring Peace", "LAS VEGAS") holds, then its grains gather into the song title (large; a long title on two lines, the second in italic; a thin gold rule). No date or time. Copy the `concert` and `title` blocks of stars.json.
- Corner logo, bottom left, shown now and then (three or four times), clear of subject and words: copy the corner logo pairs of stars.json with your song's title.
- Ending: the film stays in its own world. Its central things become the emblem where they stand (use `engine/p3d/brand.py` `logo_points` and `logo_rgba`, as stars.py does) while the scene brightens into a pastel day; the emblem then rises into the pastel end card and is settled before the 15 second hold; the hold is the end card over the still-living world. No date or address.
- Music only: the film is silent; no sound is added.

## Quality bar (Anthony's words)

"make sure they are high quality high fidelity highly dynamic, high depth, luxurious, maximum effort and design and details and features. i dont want cheap designs". "Don't just add bloom or more particles." His bar: "clear depth as the camera moves, materials that respond to light, and an effect that changes the scene at a deliberate moment". What he praised: a real object built part by part from real materials (paper that lets its flame through, wood, gold leaf), lit by its own light, mirrored in a real surface, seen through a lens that focuses. What he called cheap: primitive shapes, flat or grey light, muddy colour, large empty areas, a lost subject, floating flat cards.
So: near, subject, far and sky layers; warm motivated light against a cooler world; detail where the eye lands; life in the air at several depths; one clear subject in every frame.

## Lessons already paid for (follow them exactly)

1. Everything is a pure function of the time `t`. No state carried from frame to frame, no random numbers drawn while drawing (make seeded arrays when the scene is built). Each part of the film is rendered on a different machine and must match.
2. Nothing passes close to the lens or through it quickly, and nothing flies in from behind the camera. Keep a clear corridor round the camera path; things in flight come from ahead. A big thing visible for only one or two frames fails the film's automatic scan (`tools/mgl/flashscan.py`). Test any fast stretch: render it at 30 fps, 480x270, and run `PY tools/mgl/flashscan.py clip.mp4`.
3. Camera turning stays under about 30 degrees a second. Ease every move.
4. Texture sizes are (width, height); array shapes are (height, width). Mixing them scrambles the picture.
5. Cost: a full-size frame (1920x1080, the preset's sub-frames) should take no more than about 2.5 seconds on 4 cores. Measure two or three full-size stills (`--still T --size 1920x1080`) and say what you measured.
6. Before you hand back, render the whole film small to prove no moment crashes: `--fps 10 --size 320x180 --subframes 1` to `work/moderngl/sNN/whole-small.mp4`, then make a contact sheet from it and look at it.
7. Flicker the draft may not show (on December 5 two full renders failed the scan after their drafts had passed, and one draft failed). Test before you hand back: render 30 frames at full size where the picture is quietest and where fine bright detail is out of focus (`--frames A:B`, no other flags), and run `flashscan.py` on the clip. Three causes, three cures:
   - A painted sky with a hard line (hills against a bright sky) under a small lens blur: the line jumps a few pixels on some frames. Give the sky the lens's own focus distance as its distance, so it stays sharp (see `skyDist` in `s07.py`).
   - Fine bright detail out of focus (a field of ears, many small lights): the blur's pattern turns every frame and the detail boils. Set `blur_spin = 2.32` on the scene class to hold the pattern still (see `s06.py`).
   - Hard-edged textures (cloud and coast edges on a globe): the kit's half-pixel jitter makes them shimmer. Make the lens with `jitter=(0, 0)` (see `lens` in `s10.py`).
8. Anything drawn only some of the time (a mirror pass, a cached map) must never be read on a frame where it was not drawn: a part that starts there has nothing to read. Fade its share to nothing before the cut-off and read nothing after it (see `reflGain` in `s10.py`).
9. Broken and wild pixels on Linux (December 5, the four films built on a Mac: three drafts failed the scan for these). A Mac's OpenGL forgives what the cloud's does not.
   - Never raise a possibly negative number to a power (`pow(1.-dot(n,v),3.)` can be a hair below zero): wrap it in `max(...,0.)`, and square by hand.
   - A sheet that closes to a point (a petal's root and tip) has no normal on those rows. Give them the next row's normal, and never `normalize` a vector that can be empty.
   - A surface seen almost edge-on can give one sample of one pixel an enormous value, and the lens blur stamps it as a ball of dots for one frame. End every surface shader with `vec4(clamp(colour,0.,24.),max(depth,.05))`.
   - A picture a scene draws for itself (its own mirror) gets no cleaning from the kit: one broken pixel there spreads to a dark block in the soft levels. Leave broken pixels out of that pass (`discard`).
10. Light that is switched rather than faded shows as a one-frame fault. A slot that holds "the newest wave" cuts the older wave off while it is still visible: give each wave its own slot until it has ended.
11. A render's name may hold only letters, digits, spaces and `, . ' ( ) _ -` (no exclamation mark), or the request is refused.

## Where your work goes

- A Codex task: work from the branch named at the top, commit as `lovelaceaml-hub <281993171+lovelaceaml-hub@users.noreply.github.com>`, push to a new branch `codex/mgl-sNN`, and open a pull request INTO `claude/moderngl-shot-kit-17964256407020` (not main) titled "Song N first-round film (ModernGL)" with your hand-back as its text. Commit only your own files. No recordings, video, lyric text or secrets in commits, logs or the pull request. Sheets of stills are fine in the pull request text.
- A helper inside the Claude chat: change no git state at all; the chat commits for you.

## Hand back (your final message or pull request text, plain)

- The files you made, the film's length in seconds, and the recording's Drive file id.
- The arc as a short table: seconds, what the music does, what the picture does, which words appear.
- The drama test's printed result.
- What you checked and how (sheets you looked at, the small whole-film render, any scan), with the paths of the sheets in `work/moderngl/sNN/`.
- The measured full-size seconds a frame.
- Honest notes for the second round: what is weak, what you left out, what you did not check.
