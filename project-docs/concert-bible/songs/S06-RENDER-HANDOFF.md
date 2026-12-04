# Song 6 render hand-off: build, render on Claude cloud sessions, finish

For the render coordinator chat. The creative plan is [S06-FILM-PLAN.md](S06-FILM-PLAN.md); all numbers are in
[s06-plan.json](s06-plan.json). Nothing here needs a design decision. One setup choice is Anthony's (section 0).

The copy-paste prompt for the coordinator is in section 7. The brief for each render session is in section 8.

**Output.** "06 Heavenly Mother Tells Us to Be Grains - v2 - 1080p60", 1920 x 1080, 60 fps, 149.85 s (8,991 frames),
H.264 with the concert reference recording (AAC 256k), saved to the top of the Drive folder "Concert Backdrops - Songs"
(`tools/drive_sync.py put` with no `--path`). Check files and a contact sheet go to "Videos/06 Heavenly Mother Tells Us
to Be Grains". 1080p only; no 4K until Anthony approves (AGENTS.md); no phone version.

---

## 0. How the pieces reach Drive (decided: Route B, nothing for Anthony to do)

Claude cloud sessions can render but cannot save a large file to Drive: the Drive sign-in token is not in their
environment, and a Claude session must not put a secret into environment settings. Anthony asked (December 4) for no
setup work on his side, so the film uses the route Song 7 proved:

| Route | What Anthony does | How parts travel | Who joins and saves |
| --- | --- | --- | --- |
| **B (decided)** | Nothing | Each session pushes its part in 45 MB pieces to a temporary branch `claude/s06-film-part-NN` (the repository is public, so silent video pieces are briefly public) | GitHub Actions job `s06-film.yml`, stage "finish" (join, music, checks, Drive; it uses the `GOOGLE_DRIVE_OAUTH` Actions secret that is already set), then the part branches are deleted |
| A (only if the variable is ever present) | Nothing now | Each render session saves its silent part to Drive, `Status/Render/S06 parts` | A Claude cloud session (the finish session) |

`tools/s06_claude_part.sh` picks the route by itself: Route A only if `GOOGLE_DRIVE_OAUTH` is set in the session,
otherwise Route B. The coordinator does not ask Anthony about this.

---

## 1. Phases and sessions

| Phase | Sessions | What | Expected time |
| --- | ---: | --- | --- |
| A. Build | 1 | Writes the film code on branch `claude/s06-film`, renders 8 review stills and a 120-frame timing test, runs the camera and word checks, pushes | 3 to 4 hours |
| B. Render | 36 | One slice each (table in section 5) | about 2.6 hours of rendering plus 15 minutes of setup each, all in parallel |
| C. Finish | 1 (Route A) or the GitHub job (Route B) | Fetch the 36 parts, join, add music, check, save to Drive | 40 minutes |

Total from the build session's start to the film in Drive: about 7 hours if the 36 sessions run at the same time. If
the account cannot run 36 at once, run them in waves; each wave adds about 2.8 hours.

**Approval gate (concert bible 0i).** No full-song render starts until Anthony says so for Song 6. The build
session (phase A) only makes short test stretches and stills, which 0i allows. Before phase B, the coordinator shows
Anthony the build session's stills and asks one clickable question: "Start the full Song 6 render now?" (options:
"Yes, render it (Recommended)" and "Not yet"). Only a yes from Anthony for Song 6, in his own words, starts the 36
render sessions; record it with its date in the coordinator's report. Section 0f also holds: this is one version;
Anthony reviews it, then gives instructions; no second version without his word.

---

## 2. Base branch and the files to create

Create `claude/s06-film` from `origin/claude/s07-preview`. That branch has the whole Blender film toolchain that
`main` does not have yet: `engine/blender/passes.py`, `particles.py`, `motion_pass.py`, `composite_film.py`,
`engine/concert_bookends.py`, `tools/style_test_frames.py`, the Song 7 film and its Claude part script. Do not modify
shared files except where noted; Song 3, 4 and 7 renders depend on them.

Copy the look-development scene from this plan's branch: `project-docs/concert-bible/songs/s06/s06_lookdev.py` (a
working planning prototype that made the four stills). Put it in `engine/blender/` on `claude/s06-film`; it runs with
`blender -b -P engine/blender/s06_lookdev.py -- --times 10,31.5,64.8,120 --outdir stills`. Its functions are the
starting point for `s06_film.py` (table below).

### 2.1 `engine/songs/s06_film_data/timing.json` and `features.npz`

Numbers only (no lyric text, no audio): `{"downbeats": [...], "loudness": [[t, v], ...]}` copied from
`s06-plan.json` (`downbeats`, `loudness`). `features.npz` is the output of `engine/analyze.py` on the concert reference
recording (Drive id `1YqFkD3lQprvotC32xRfC8Dqno0I24hqs`, sha256 `b0b0de6a...61d71`); the build session makes it once:

```bash
python3 tools/drive_sync.py get-id 1YqFkD3lQprvotC32xRfC8Dqno0I24hqs --as work/src/s06.m4a   # Route A, or the Drive connector
ffmpeg -v error -y -i work/src/s06.m4a -ac 1 -ar 22050 work/s06/audio.wav
.venv-s06/bin/python engine/analyze.py work/s06/audio.wav work/s06/features.npz
```

(`engine/analyze.py` takes the WAV path and the output path.) Commit only the `.npz`, as Song 7 did. The
recording itself never goes into Git.

### 2.2 `engine/songs/s06_grain_bk.py` (the bookends: concert title, corner emblem, ending, card)

Copy `engine/songs/s07_lantern_bk.py` and change only these values:

```python
"""Song 6, Heavenly Mother Tells Us to Be Grains: the concert bookends over the Blender film (s06_film.py)."""
import songs.s03_original as _base
...
TOTAL = 149.85
NFRAMES = round(TOTAL * 60)            # 8991
MUSIC_END = 134.8467
SONG_END = MUSIC_END
TCL = 124.80
TITLE_LINES = ("Heavenly Mother", "Tells Us to Be Grains")
SIGNATURE_WINDOWS = [(15.6, 22.4), (50.4, 57.6), (106.2, 116.0)]
FILM_CARDS = dict(lines=TITLE_LINES, windows=[(0.0, 13.0), (13.0, 22.4)], pastel=(TCL + 5.8, TCL + 8.3))
BK.ending(t_world=TCL, t_burst=TCL + 3.0, t_logo=(TCL + 1.3, TCL + 5.6), t_settle=(TCL + 1.4, TCL + 3.0),
          t_card=FILM_CARDS["pastel"], card="pastel", hold_until=TOTAL, screen=(0.50, 0.54), radius=0.122,
          promo=True, dist=280.0, globe=False, card_logo=(0.5, 0.795, 0.165))
FILM_JOIN = (TOTAL + 10, TOTAL + 11)
FILM_SKY_LOOK = None
FILM_DEPTH_SCALE = 0.018
# LOOKS: concert_open to black at 13.0, then the film's own picture; the night look returns only at TCL + 0.6
```

Keep `BK.concert_opening(scene, BEATS, lake=False)`, the CUES list (one cue per section start in the plan's
section 2), and every other line of the Song 7 module as it is. The concert title over the film follows section 7 of
the plan; the title-to-song-title dissolve is on the 13.68 downbeat (`FILM_CARDS["windows"]`).

### 2.3 `engine/blender/s06_film.py` (the film; model it on `s07_film.py` and `s04_film.py`)

Same skeleton, CLI and `main()` as `s07_film.py` (`--start --end --outdir --scale 0.75 --samples 8 --times --glow
--depth --motion-blur --instances`; `passes.render_range(a, FPS, TOTAL + 1.0 if a.depth else FADE_END, build)`).
Same `build()` render settings (bounces 4/1/2/3, volume bounces 0, adaptive 0.08, FAST denoise, volume step rate 8,
persistent data unless motion blur, seed 7, 8-bit).

Module constants: `FPS = 60`, `SONG = 134.8467`, `TOTAL = 149.85`, `TCL = 124.80`, `FADE_END = TCL + 2.6`,
`PASTEL = (TCL + 0.6, TCL + 5.6)`, `HEARTS_GIVE = (TCL + 1.7, TCL + 3.8)`, `EARTH_GIVE = (TCL + 3.7, TCL + 4.9)`,
`GLOBE_FORM = (120.4, TCL - 0.6)`, `TIMING` from `s06_film_data/timing.json`, the layout constants of plan section 4.1
(`FURROW`, `WORD_BAY`, `TRACK`, `CLEARING`, `SEEDLING`, `G`, `HERO_FOOT`, `RESPECT_ROW`, `SUN_DIR`), `WORDS` (plan
section 5, values from `s06-plan.json["words"]`) and `CAM_KEYS` (plan section 3, from `s06-plan.json["camera_keys"]`;
read the JSON rather than retyping it).

Functions and classes (names are suggestions; behaviour is the requirement):

| Function | What it does | Source to start from |
| --- | --- | --- |
| `ss, loud, beat, dawn, sun_elevation, ripeness` | Smoothstep; loudness from timing.json; beat pulse; the light curves of plan 4.4 | `s07_film.py`, look-dev |
| `cam_at(t)` | Catmull-Rom through CAM_KEYS with the eased u, sine drift, loudness drift; resolves `hero_head` (max vertex of the hero ear head, world space) and `grain_land` (the falling grain's position, then G) | `s07_film.py cam_at` |
| `ground(x, y)` | Flat at z = 0 over the work area (x -8 to 8, y -16 to 27) with a 3 m blend into the rolling valley; every height in the plan is above this datum; the trench is carved to z = -0.04 and the grain rests at G = (-0.22, 0.50, -0.0385) | look-dev |
| `wheat_ear(name, rng, detail, awns)` | The ear mesh: culm, two rows of spikelets, awns, leaf blade; a vertex group `head` for the bow | look-dev `ear_mesh`, improved per plan 4.2 (nodes, glumes, twist) |
| `straw_material(...)` | Plan 4.3, with a shared `Ripeness` value node | look-dev |
| `field(name, protos, region, density, seed, camera, cut)` | GN instancing with Poisson spacing; cuts the furrow, word bay, track and clearing; deletes ears within 0.55 m of the camera; wind = 4D noise sway + travelling curved gust fronts (each gust its own heading); exposes Wind, Gust, Front sockets per gust. Fade the density across y 26 to 34 so the far field has no seam | look-dev `field` |
| `kernel_mesh`, `sprout`, `seedling`, `clods`, `dew` | Plan 4.2 items 3 to 7 | new |
| `flowers()` | Nine cornfield flowers, instanced; each opens over 1.2 s when its grain lands (bridge) | `kit.petal_mesh`, `kit.lathe` |
| `ridges()`, `sky()`, `sun` | Plan 4.4; sky gradient by view height with the sun halo; PASTEL_SKY ramp at the end | look-dev, `s04_film.py` PASTEL_SKY |
| `words(...)` | Build every word line with `fx.Line` from `engine/blender/fx.py` (bible section 5): name with `rise`, phrase with `write`, meaning with `write`, all three `leave` at the plan's leave time; colours and fonts from the plan's word table. Do not use `v3.inscription` | `engine/blender/FX.md` (lettering) |
| `class Film.__init__` | Builds everything once | |
| `Film.frame(t)` | Sets everything as a pure function of t: camera, sky and sun, haze, wind (gust fronts from the downbeat list), ripeness of the furrow shoots, hero ear bow, the grain's fall and landing, soil ring, sprout and shoots growth, Respect row bow wave (one wave per bar 69.26 to 82.62, all rise at 82.38), rim stalks lean (89.28 to 102.64), seedling growth, pink-gold grains, currents (104.88 to 127), flowers, globe forming, hearts forming, PASTEL brightening, word reveals | `s07_film.py frame` |
| `Film.motion_blur()` | `Shutter(self.sc, FPS, movers)` with the grain, kernels, currents, hero ear, rim stalks, Respect row | `s07_film.py` |
| `Film.instance_particles()` | `particles.Field("Dawn motes and glitter over the wheat", count=2700, bounds=((-14, -16, 0.2), (14, 60, 14)), sizes=(0.002, 0.014), speed=(0.03, 0.12), kinds=("glitter",), seed=66, emission=1.6)` | `s07_film.py` |
| `Film.update_particles(t, field)` | Amount 0.3 verses, 0.6 choruses, 1.0 final chorus, times (1 - 0.85 * reading) while a word is being read | `s07_film.py` |
| `Film.select_emitters()` | `passes.emitter()` on the sun disc, the grain kernels' emission, dew glints, the soil ring and word cores (hero glint: the falling grain) | `s07_film.py` |
| `Film.clear_view(t)` | Hide any mover within 0.55 m of the lens or within dot 0.9 of the sight line to a word being read | `s07_film.py clear_view` |
| `Film.assemble_emblem(t)` | Place the two current-hearts and the grain globe with `kit.camera_plane(scene, cam, (0.50, 0.59) hearts / (0.50, 0.54) globe, depth 5.3 to 5.55 / 5.25)` from 118.16 on, so they meet the Bookends logo exactly | `s04_film.py assemble_emblem` |

Code sketch of the gust fronts (Geometry Nodes inputs set per frame):

```python
GUSTS = [  # (start downbeat, heading degrees, speed m/s, strength)
    (0.36, 210, 4.5, 0.8), (9.26, 205, 4.5, 0.9), (18.08, 215, 4.0, 0.6),
    (58.14, 200, 6.5, 1.3), (62.58, 195, 6.0, 1.2), (67.00, 205, 5.5, 1.0),
    (104.88, 150, 5.0, 1.0), (109.28, 250, 5.0, 1.0), (113.70, 160, 5.5, 1.1),
    (118.16, 200, 6.0, 1.3), (122.60, 210, 6.0, 1.2)]

def gust_state(t):
    """Up to two live gusts: front distance travelled, heading, strength (fading in over 1 s, out after 9 s)."""
    live = [(t - t0) * v for t0, h, v, s in GUSTS if 0 <= t - t0 < 10]
    ...
```

### 2.4 `tools/s06_claude_part.sh` (one render session's whole job)

Copy `tools/s07_claude_part.sh` and change: `s07` to `s06` everywhere (venv `.venv-s06`, request
`style_tests/blender/s06_film.json`, `SONG=s06_grain_bk`, `FEATURES=engine/songs/s06_film_data/features.npz`,
`engine/blender/s06_film.py`, work folder `work/s06-sliceNN`). Then replace step 4 (the push) by:

```bash
# 4. deliver the part
if [ -n "${GOOGLE_DRIVE_OAUTH:-}" ]; then          # Route A: straight to Drive
  .venv-s06/bin/python -m pip -q install google-api-python-client==2.187.0 google-auth==2.43.0 2>/dev/null \
    || uv pip install -q --python .venv-s06/bin/python google-api-python-client==2.187.0 google-auth==2.43.0
  cp "$W/part.mp4" "$W/s06-part-$NN.mp4"; (cd "$W" && sha256sum "s06-part-$NN.mp4" > "s06-part-$NN.sha256")
  for f in "s06-part-$NN.mp4" "s06-part-$NN.sha256"; do
    for attempt in 1 2 3 4; do
      .venv-s06/bin/python tools/drive_sync.py put "$W/$f" --path "Status/Render/S06 parts" && break
      [ $attempt = 4 ] && { log "Drive save failed"; exit 1; }; sleep $((attempt * 20))
    done
  done
  log "SLICE $NN DONE: saved to Drive Status/Render/S06 parts"
else                                              # Route B: Song 7's temporary branch (unchanged code)
  ...
fi
```

Keep the two-worker 40-frame chunk loop, the resume logic, the frame-count checks and the encode
(`libx264 -preset medium -crf 14 -pix_fmt yuv420p`) exactly as Song 7.

### 2.5 `style_tests/blender/s06_film.json` (the request)

```json
{
 "stage": "render",
 "song": "s06_grain_bk",
 "audio_id": "1YqFkD3lQprvotC32xRfC8Dqno0I24hqs",
 "start": 0,
 "seconds": 149.85,
 "fade": false,
 "fps": 60,
 "res": "1080p",
 "name": "06 Heavenly Mother Tells Us to Be Grains - v2 - 1080p60",
 "folder": "Videos/06 Heavenly Mother Tells Us to Be Grains",
 "rev": 1,
 "branch_prefix": "claude/s06-film-part-",
 "slices": "copy s06-plan.json render.slices (36 pairs)"
}
```

Check `tools/style_test_vars.py` reads it the way it reads Song 7's (it gives S, AF, D, NAME, FPS, W, H, FOLDER, ID
to the finish step; the recording is 134.85 s and is padded with silence to 149.85).

### 2.6 Finish: `tools/s06_finish.sh` (Route A) or `.github/workflows/s06-film.yml` (Route B)

Route B: copy `.github/workflows/s07-film.yml` to `s06-film.yml`, replace `s07` with `s06`, and trigger it by setting
`"stage": "finish"` in the request. Route A: a shell script with the same steps as that workflow's "Fetch every slice"
and "Join, add the music, check, save" steps, except that the parts come from Drive (`drive_sync.py list --path
"Status/Render/S06 parts"` and `get`), each checked against its `.sha256` and its frame count (`ffprobe
-count_frames`), joined in frame order with the concat demuxer (`-c copy`), then music, checks
(`tools/style_test_frames.py film.mp4 60 --joins <slice starts>`: seams, frozen frames, flashes), the ffprobe
PASS/FAIL check (1920 x 1080, 60/1, 8,991 frames, one audio stream, duration 149.85 plus or minus 0.1), volumedetect,
sha256, the 6 x 8 contact sheet, and `drive_sync.py put` of the film (top of the folder, no `--path`), the check
report and contact sheet (`--path "Videos/06 Heavenly Mother Tells Us to Be Grains"`). Delete the parts folder only
after the film's sha256 is confirmed in Drive (`drive_sync.py list`).

---

## 3. What the build session must check before any render session starts

1. **Stills** at 1440 x 810 with `--depth --glow --instances` and through `composite_film.py` (so titles, corner
   emblem and card are in): 10.0, 31.5, 38.5 (Concession phrase), 64.8, 74.0 (Respect), 94.0 (Consideration), 112.0
   (bridge flowers), 127.5 (hearts and globe meeting the logo), 140.0 (card). Compare with the look-dev stills in
   `project-docs/concert-bible/songs/s06/` and with Songs 3, 4 and 7 (plan section 10). Send them to the coordinator.
2. **Camera path check** (script, every 5th frame 0 to 8,991): camera z below 1.6 m only inside the furrow, word bay,
   track or clearing; no ear, stalk, word or emblem piece within 0.55 m of the lens; camera pitch within 20 degrees of
   level from 124.8 on.
3. **Word check**: for each word, project its three lines' bounding boxes into the camera every frame of its window;
   each line fully inside the frame and the 90 % safe area, and fully revealed for at least 240 consecutive frames;
   nothing rendered between the camera and the line (`clear_view` plus the furrow bay); no corner emblem window overlaps.
4. **Timing test**: frames 3800 to 3920 (63.3 to 65.3 s, the heaviest wide shot) with all four flags through
   `composite_film.py`, on one session, two workers, as the part script runs it. Record seconds per finished frame.
   If it is above 50 s, split each slice in section 5 into two and use 72 sessions; if below 30 s, keep 36.
5. **Seam test**: render frames 235 to 245 twice as two separate chunks (235 to 240, 240 to 245) and confirm frame 240
   matches the single-run result (no particle or wind jump at a slice boundary: everything must be a function of t).
6. **Film check** (bible section 9): `python3 tools/film_check/filmcheck.py all --film engine/blender/s06_film.py`
   must pass. From the quietest 8 s of the music to the loudest, the camera must move at least 3 times as much and the
   light must be at least 2 times as strong, and every word must be built with `fx.Line`. If it fails, fix the film
   (camera keys, light gates) and run it again; no render session starts until it passes.
7. Commit and push `claude/s06-film`. Do not merge it. Post the **S06 BUILD REPORT** on the film PR with the film
   check's Drama section pasted in, its `sheet.jpg`, a Drive link to a clip of the biggest climax (the final chorus,
   about 118 to 128 s; the repository is public, so no video on GitHub), the stills from check 1 and the seconds per
   frame from check 4.

---

## 4. Seconds per frame

Measured on this planning session's Claude cloud machine (4 vCPU, 15 GB), Blender 5.2.4 Cycles CPU at 1440 x 810,
8 samples, the look-dev world (about 200,000 instanced ears, haze volume, no glow pass, no motion blur, no words):
**33.5 s** (10 s, wide over the field), **21.0 s** (31.5 s, close on the ear), **22.5 s** (64.8 s, wide sunrise),
**14.6 s** (120 s, high view). Scene build 0.4 s.

Estimate for the real film per finished frame on the same kind of machine: Blender with `--depth --glow
--motion-blur --instances` about 1.3 to 1.5 times the look-dev time (motion blur rebuilds the scene each frame;
Song 4's measured increase with these features was 1.4 times), plus 4 to 8 s for `composite_film.py`.
**Planning figure: 40 s a frame up to the card (frames 0 to 7,986) and 12 s a frame for the card hold (7,986 to
8,991). Total about 92 machine-hours.** (Song 7, a lighter scene, measured 15 to 17 s a frame on the same route.)

---

## 5. Frame split (36 render sessions)

Slices are `[start, end)` frame numbers at 60 fps. Slices 0 to 33 are 234 or 235 frames each (about 2.6 hours at
40 s); slices 34 and 35 are the card hold (502 and 503 frames, about 1.7 hours at 12 s).

| Slice | Frames | Seconds | Slice | Frames | Seconds |
| ---: | --- | --- | ---: | --- | --- |
| 00 | 0 to 235 | 0.00 to 3.92 | 18 | 4228 to 4463 | 70.47 to 74.38 |
| 01 | 235 to 470 | 3.92 to 7.83 | 19 | 4463 to 4698 | 74.38 to 78.30 |
| 02 | 470 to 705 | 7.83 to 11.75 | 20 | 4698 to 4933 | 78.30 to 82.22 |
| 03 | 705 to 940 | 11.75 to 15.67 | 21 | 4933 to 5167 | 82.22 to 86.12 |
| 04 | 940 to 1174 | 15.67 to 19.57 | 22 | 5167 to 5402 | 86.12 to 90.03 |
| 05 | 1174 to 1409 | 19.57 to 23.48 | 23 | 5402 to 5637 | 90.03 to 93.95 |
| 06 | 1409 to 1644 | 23.48 to 27.40 | 24 | 5637 to 5872 | 93.95 to 97.87 |
| 07 | 1644 to 1879 | 27.40 to 31.32 | 25 | 5872 to 6107 | 97.87 to 101.78 |
| 08 | 1879 to 2114 | 31.32 to 35.23 | 26 | 6107 to 6342 | 101.78 to 105.70 |
| 09 | 2114 to 2349 | 35.23 to 39.15 | 27 | 6342 to 6577 | 105.70 to 109.62 |
| 10 | 2349 to 2584 | 39.15 to 43.07 | 28 | 6577 to 6812 | 109.62 to 113.53 |
| 11 | 2584 to 2819 | 43.07 to 46.98 | 29 | 6812 to 7046 | 113.53 to 117.43 |
| 12 | 2819 to 3053 | 46.98 to 50.88 | 30 | 7046 to 7281 | 117.43 to 121.35 |
| 13 | 3053 to 3288 | 50.88 to 54.80 | 31 | 7281 to 7516 | 121.35 to 125.27 |
| 14 | 3288 to 3523 | 54.80 to 58.72 | 32 | 7516 to 7751 | 125.27 to 129.18 |
| 15 | 3523 to 3758 | 58.72 to 62.63 | 33 | 7751 to 7986 | 129.18 to 133.10 |
| 16 | 3758 to 3993 | 62.63 to 66.55 | 34 | 7986 to 8488 | 133.10 to 141.47 |
| 17 | 3993 to 4228 | 66.55 to 70.47 | 35 | 8488 to 8991 | 141.47 to 149.85 |

The exact list is `s06-plan.json["render"]["slices"]`; copy it into `style_tests/blender/s06_film.json`.

---

## 6. How each render session gets its tools

All inside `tools/s06_claude_part.sh` (as Song 7):

* Blender 5.2.4: `python3 scripts/install-blender.py` (to `.tools/blender-5.2.4-linux-x64`).
* Python packages: `uv venv .venv-s06` then numpy, scipy, librosa, moderngl, pillow, fonttools, brotli, soundfile,
  OpenEXR 3.3 or later, opencolorio (and, for Route A, google-api-python-client 2.187.0 and google-auth 2.43.0).
* Fonts: `npm pack @fontsource/cormorant-garamond @fontsource/jost @fontsource/outfit` and
  `tools/setup_fonts.py <packs> fonts`.
* The recording is **not** needed by render sessions: the music features are committed as numbers
  (`engine/songs/s06_film_data/features.npz`, `timing.json`). Only the finish step downloads the recording.
* Environment for the finish pass: `LIBGL_ALWAYS_SOFTWARE=1 SONG=s06_grain_bk OUT_FPS=60
  FEATURES=engine/songs/s06_film_data/features.npz PYTHONPATH=engine`, `--ocio` Blender's `config.ocio`.
* Never `git add` `.venv-s06`, `work/`, `.tools/` or `fonts/` (`.venv-s06` is not in `.gitignore`).

---

## 7. Copy-paste prompt for the coordinator chat

```text
You are the render coordinator for Song 6 of the Healing Concert, "Heavenly Mother Tells Us to Be Grains".
Repository lovelaceaml-hub/concert-backdrops. Read, in this order:
project-docs/concert-bible/songs/S06-RENDER-HANDOFF.md (your instructions), S06-FILM-PLAN.md (the film) and
s06-plan.json (all numbers), on the branch of the pull request "Song 6 film plan". Do not change the design; if
something in the plan cannot be built as written, choose the closest thing that keeps its meaning and write down what
you changed. Concert bible 0i: no full-song render until Anthony says so for Song 6, so step 3 waits for his yes.

1. Drive route: Route B (hand-off section 0) is decided; do not ask Anthony about it. Parts go to temporary branches
   and the GitHub job s06-film.yml joins them and saves the film to Drive.
2. Build session: start one Claude cloud session with the build brief (hand-off section 8, "Build session brief").
   Wait for its stills, camera and word checks and timing test. If the timing test is above 50 s a frame, split every
   slice in two before launching.
3. Approval: show Anthony the build session's stills and ask "Start the full Song 6 render now?" with the options
   "Yes, render it (Recommended)" and "Not yet". Stop here unless he says yes for Song 6.
   Render sessions: after his yes, start one Claude cloud session per slice (36), each with the render brief (hand-off section 8)
   and its slice number. Track progress lines; restart any session that stops (the script resumes).
4. Finish: Route A, start one finish session with the finish brief; Route B, push "stage": "finish" in
   style_tests/blender/s06_film.json on claude/s06-film so the GitHub job runs, then delete the part branches after it
   passes.
5. Report to Anthony in plain words: the Drive link of "06 Heavenly Mother Tells Us to Be Grains - v2 - 1080p60",
   the check result, the contact sheet, total render time, and anything that differs from the plan.
Rules: Commit as lovelaceaml-hub <281993171+lovelaceaml-hub@users.noreply.github.com>. Never print, copy or commit
secrets. No sung lyric text in Git (the sung-word timing stays in Drive). No em or en dashes in anything Anthony
reads. No video files in Git except Route B's temporary part branches. 1080p60 only; no 4K, no phone version.
Render on Claude cloud sessions only (not Anthony's Mac).
```

---

## 8. Copy-paste briefs for the sessions

### Build session brief

```text
Build the Song 6 film code for the Healing Concert. Repository lovelaceaml-hub/concert-backdrops. Read
project-docs/concert-bible/songs/S06-FILM-PLAN.md, s06-plan.json and S06-RENDER-HANDOFF.md (sections 2 to 4) on the
branch of the pull request "Song 6 film plan". Create branch claude/s06-film from origin/claude/s07-preview and write
the files in hand-off section 2 (timing data, s06_grain_bk.py, s06_film.py, tools/s06_claude_part.sh, the request
JSON, and the finish script or workflow). Start s06_film.py from s07_film.py and s04_film.py and from the look-dev
scene described in the plan. Build every word line with fx.Line (bible section 5), not v3.inscription. Then run every
check in hand-off section 3, render the nine stills, run the 120-frame timing test, and run
python3 tools/film_check/filmcheck.py all --film engine/blender/s06_film.py until it passes. Push claude/s06-film (do
not merge). Report: the stills and the film check's sheet.jpg (as small JPEGs attached to a comment on the plan pull
request), the film check's Drama section pasted in, a Drive link to the climax clip (118 to 128 s; never video on
GitHub), seconds per frame, the check results, and anything you changed from the plan and why.
Commit as lovelaceaml-hub <281993171+lovelaceaml-hub@users.noreply.github.com>. Never print or commit secrets. No
lyric text in Git. No em or en dashes in anything Anthony reads. Do not render the full film.
```

### Render session brief (one per slice; replace NN)

NN is the slice number. Write it without a leading zero (8, not 08): the Song 7 script this one is copied from reads
`printf %02d 08` as a bad octal number and stops. The Song 6 script accepts both forms since commit 6712858 on
`claude/s06-film`.

```text
Render slice NN of the Song 6 film. Repository lovelaceaml-hub/concert-backdrops, branch claude/s06-film.
  git fetch origin claude/s06-film && git checkout claude/s06-film
  bash tools/s06_claude_part.sh NN
The script installs Blender 5.2.4, the Python packages and the fonts, renders the slice's frames listed in
style_tests/blender/s06_film.json with --depth --glow --motion-blur --instances in 40-frame chunks on two workers,
finishes each chunk with composite_film.py, encodes, checks the frame count and delivers the part (to Drive
"Status/Render/S06 parts" when GOOGLE_DRIVE_OAUTH is set, otherwise to branch claude/s06-film-part-NN). It resumes
after an interruption: if anything stops, run the same command again. Report every 30 minutes with the last line of
work/s06-sliceNN/progress.txt, and finally the line "SLICE NN DONE". Do not change any file in the repository. Do not
print secrets. Do not open a pull request.
```

### Finish session brief (Route A)

```text
Finish the Song 6 film. Repository lovelaceaml-hub/concert-backdrops, branch claude/s06-film. Check that
GOOGLE_DRIVE_OAUTH is set (do not print it), then run: bash tools/s06_finish.sh
It fetches the 36 parts from Drive "Status/Render/S06 parts", checks each sha256 and frame count, joins them, adds the
concert reference recording, runs the seam, frozen-frame, audio and length checks, and saves
"06 Heavenly Mother Tells Us to Be Grains - v2 - 1080p60" to the top of the Drive folder "Concert Backdrops - Songs",
with the check report and contact sheet in "Videos/06 Heavenly Mother Tells Us to Be Grains". Report the CHECK line,
the film's sha256 and Drive link. Do not commit video.
```

---

## 9. Review checklist (for the coordinator, then Anthony)

* [ ] Length 149.85 s, 8,991 frames, 1920 x 1080, 60 fps, one audio stream; the CHECK line says PASS.
* [ ] No seam, jump or frozen frame at any of the 35 slice joins (`style_test_frames.py` report) and none by eye at
      the joins in the contact sheet.
* [ ] The camera never stops and never cuts; nothing passes close in front of the lens.
* [ ] Opening: concert title over the blue-hour valley, dissolving into the song title at 13.68; corner emblem in its
      three windows only, never over a word.
* [ ] The grain lands on 33.68; the sprout rises at 44.84; the sun breaks the ridge on 58.14; the bowed heads rise
      on 82.38.
* [ ] CONCESSION, RESPECT, CONSIDERATION: exact campaign wording, each in its own colour, every line fully readable in
      frame for at least 4 s, small type on a dark background.
* [ ] No people or hands; no water, table, lanterns, carnations or homes.
* [ ] Nine colours present throughout (dew glints from the first minute, words, flowers, glitter); light brightest in
      the final chorus without white-out.
* [ ] Every particle drifts on its own heading with slow sway; only the wind moves many together.
* [ ] Ending: the gold and rose currents become the two hearts in place, the grain globe becomes the globe, the scene
      brightens to the pastel day, the logo rises clear of the HEALING CONCERT line, the card holds to the end.
* [ ] Music: picture changes land on the downbeats in plan section 9; nothing drifts out of sync toward the end.
