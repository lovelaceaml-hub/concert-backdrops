# The ModernGL shot kit

A faster way to make a shot than a full Blender scene: one Python file per scene, drawn with ModernGL on cloud CPU (no graphics card, no paid service) and sent frame by frame to FFmpeg. Made on December 4 after Anthony's word: "unfortunately i dont have the time for full blender models. i need to get through these videos faster."

Everything is real moving 3D: built geometry, lights, a moving camera and a lens. No AI images, no stills, no flat layers.

## One command for a shot

```bash
bash tools/mgl/shot.sh hall
```

```bash
bash tools/mgl/shot.sh cranes
```

Each writes `work/moderngl/<shot>-1080p60.mp4` at 1920 x 1080, 60 frames a second, silent, exactly as its preset says. The first run makes its own Python setup in `.tools/mgl-venv` from `requirements.txt`. The same seed and preset give the same film every time.

Looking before rendering (extra words are passed on to the scene):

```bash
bash tools/mgl/shot.sh hall --sheet 0.5,3.4,5,8 --size 960x540
```

```bash
bash tools/mgl/shot.sh cranes --size 640x360 --fps 30 --subframes 1
```

`--still T` writes one frame, `--sheet a,b,c` a row of frames, `--start` and `--seconds` a part of the shot, `--preset FILE` another preset. Set `MGL_OUT` to choose where the file goes.

## The two test shots

| Shot | What it is | The cue | Camera |
| --- | --- | --- | --- |
| `hall.py`, The Hall of Lamps, 8.4 s | a moonlit stone hall of 112 hanging glass lamps, one of them a glowing ember close to the lens | at 3.4 s the ember lamp swells to full flame and the light catches from lamp to lamp down the whole hall | a slow drift past the ember lamp, then a crane up and forward under the gilded, starry vault |
| `cranes.py`, First Light, 8.0 s | 520 folded paper cranes flying up a canyon in the clouds before dawn | at about 4.3 s the flock climbs out of the cloud and the sun rises behind the leader; the blue world turns gold | rides beside the leader, then swings wide and banks to show the whole flock over the cloud sea |

Both are free test subjects, tied to no song. They are there to prove depth, materials and camera with this kit. The finished clips are at the top of the Drive folder **Concert Backdrops - Songs**, named "ModernGL test ...".

## A whole film: Song 1, All You Stars of Zion (Paper Stars)

`stars.py` is the first whole song made on this kit, on Anthony's word of December 5 ("Song 1", "Paper stars", "Whole film now"): 203 seconds, 188 of music and the 15 second hold. A blue-hour sea of cloud with 2,600 folded paper stars, each with punched light holes, a gold foil edge, a cap and a tassel, and 29,000 small lights out to the horizon. One star is lit on the first brass; a comet carries its light to a second; the light then passes from star to star with the music until the whole sky glows. At the last climax the sun rises through a heart of stars, the heart becomes the emblem, and the day turns pastel for the end card.

Every time and number is in `presets/stars.json`: the camera journey, the sky from night to dawn, which stars carry the light (`heroes`), the comets, the waves of light, the glitter bursts, the words and how each arrives and leaves, and the heart and emblem.

Looking at any moment (a row of frames at these seconds):

```bash
bash tools/mgl/shot.sh stars --sheet 12,36,70,102,138,161,176,190 --size 960x540
```

A whole film takes hours on one machine, so it is rendered in parts side by side on GitHub (free for this public repository). Change `tools/mgl/request.json` on a working branch and push: the `ModernGL film` job renders the parts on 20 machines at once, joins them without encoding again, checks the frame count, size, rate and one-frame faults, and saves the film at the top of the private Drive folder (or the folder named in the request). A draft (960 x 540, 30 frames a second) took about 7 minutes. No part, film or recording is kept on GitHub: only the check report and a small sheet of stills.

Part of a film by hand, by the whole film's frame numbers:

```bash
bash tools/mgl/shot.sh stars --frames 3000:3200
```

`lettering.py` sets the words: blocks of lines in a 1920 x 1080 design space, each with its own way of arriving (written with a running light, rising, dropping, gathering from thousands of grains, one title turning into the next) and of leaving. The type is Cormorant Garamond and Jost (open licence, in `type/`).

## What is in the kit

| File | What it holds |
| --- | --- |
| `kit.py` | the shared part: camera tracks from a preset, mesh builders (lathe, sweep, tube, sheet, box), the stage (smooth edges, floor mirror, motion blur from shutter samples, lens blur by distance, glow, film grade with peaks held to warm cream, grain) and the encoder |
| `hall.py`, `cranes.py` | the two test scenes: geometry, shaders and the effect at the cue |
| `stars.py` | Song 1's whole film |
| `lettering.py`, `type/` | the words laid sharp over a film, and their type |
| `parts.py`, `request.json` | a film in parts: which frames each part holds, the join and its checks, and the request that starts the cloud render |
| `FIRST-ROUND-BRIEF.md`, `FIRST-ROUND-SONGS.md`, `SECOND-ROUND-HANDOFF.md` | the brief every film follows and its lessons, the first round's song briefs, and the handoff to Codex for the second round |
| `drama.py` | the bible's drama test before a render: the loudest 8 seconds against the quietest, camera movement and light |
| `plans/*_plan.py` | each film's timeline generator: it writes the film's preset from the music's times |
| `presets/*.json` | every number worth changing: size, length, the cue time, colours, the flock or the lamps, and the camera keys (time, position, look-at, lens, focus, blur, exposure) |
| `shot.sh` | the one command |
| `flashscan.py` | the one-frame fault scan for a finished clip |
| `requirements.txt` | moderngl 5.13.0, glcontext 3.2.0, numpy 2.5.5, Pillow 11.3.0 |

To change a shot, edit its preset: move `cue` and the effect moves with it; edit the `camera` keys to re-block the move. A new scene is a new file with a class that has `draw(stage, lens, t, mirror)` and, if wanted, `lens`, `air`, `over` (sharp things laid on top, such as lettering) and `grade`, ending in `kit.render("name", Scene)`. Keep everything a plain function of the time, so any part can be rendered on its own.

## Check a finished clip for one-frame faults

```bash
.tools/mgl-venv/bin/python tools/mgl/flashscan.py work/moderngl/hall-1080p60.mp4
```

It looks for specks that are there for a single frame (a broken pixel spread by the lens blur) and ends with PASS or FAIL and the frame numbers. The first full hall render had ten such frames; the kit now leaves broken pixels out, and every clip is scanned before it is sent.

A full render takes longer than 30 minutes for some shots, so start it as a background job with a long time limit, or it is cut off before the file is closed.

## What it needs

Python 3.12, FFmpeg with libx264, and Mesa with EGL and llvmpipe (software OpenGL 4.5). The Claude cloud environment has all three already. No graphics card is used.

## Render times

Measured on the Claude cloud machine (4 CPU cores, software OpenGL), full size, 1920 x 1080 at 60 frames a second:

| Shot | Frames | Time |
| --- | --- | --- |
| Song 4 kit control shot (`currents.py`, 8 s) | 480 | 84 s |
| The Hall of Lamps | 504 | 28 min 37 s (3.4 s a frame) |
| First Light | 480 | 16 min 46 s (2.1 s a frame) |

The two new shots take longer than the control shot because each frame is drawn several times for motion blur, with 4x smooth edges, per-pixel lamp light or a marched cloud volume, and a lens blur.
