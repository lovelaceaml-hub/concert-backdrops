# Film render upgrades

The opt-in film path uses Blender Cycles and the existing p3d bookends. It keeps the recording timing and adds the concert opening and promo ending described below.

| Switch | Shared code | Song 3 | Song 4 |
| --- | --- | --- | --- |
| `--depth` | `passes.setup`, `composite_film.py`, p3d sprite and segment depth shaders | Blends to the shared ending from 333.9 to 336.5 s | Blends to the shared ending from 207.5 to 210.1 s |
| `--glow` | `passes.emitter` and `post.selective_glow` | Warm lampshade hero and the dust in lamplight | Candle flame hero and the ring and spray glints |
| `--motion-blur` | `motion_pass.Shutter` | Wing shape keys, bird and paper transforms, dust | Rain, falling beads, candle flame, motes and spray |
| `--instances` | `particles.Field` | 2,400 paper petals, glitter flakes and hearts | 2,700 water glitter flakes and hearts |

For another song, call `passes.setup` after configuring Cycles. Give each approved emitter its own material, then call `passes.emitter(material)` or set `hero=True` on one. Animate the returned Value socket when the emission changes. The two material AOVs carry only visible selected emission. Combined and AOV colour are half-float, and Cycles stores the Z channel in full float. The optical filters use the AOV RGB directly, at scene-linear brightness, with four cross arms and four weaker 45-degree arms for the hero. Paper and text can receive light in the scene while contributing zero to the emitter passes.

Pass the song's time evaluator to `Shutter.pose`. Pass moving objects and the deforming meshes to `Shutter`. Cycles integrates at a centred half-frame shutter, about 1/120 s at 60 fps. The film driver evaluates the three shutter poses at absolute times and starts the shutter render from a fresh Blender dependency graph.

Build a `Field` with bounds, sizes, speeds, shapes and a fixed seed. The Geometry Nodes graph uses Scene Time for each point's position, wrap fade and rotation. The prototypes use the nine colours in `engine/p3d/words.py`. Each song controls the amount and keeps the effect low during reading shots. Song 4's existing motes calculate travel by integrating the authored loudness curve at the requested time.

Set `FILM_JOIN`, `FILM_SKY_LOOK` and `FILM_DEPTH_SCALE` in a p3d bookend module. Register screen-aligned bookends in the film camera's depth scale using nearby foreground geometry. The p3d shader compares each sprite or ribbon fragment's camera-axis depth with the Cycles Z at the same pixel before p3d bloom. It retains the occluded share in proportion to the outgoing Blender world. The composite mixes the two linear worlds once and applies painted coverage and light before the AgX view. P3d lights can be occluded by Blender surfaces, while screen-anchored flat effects retain their screen placement. Cycles Z is a single surface sample per pixel, so fine alpha edges and volumetric occlusion are approximate.

## Run the ten-second local comparisons

Use Blender with Cycles and OpenImageDenoise, ffmpeg, the project's fonts from `tools/setup_fonts.py`, and a Python environment with NumPy, SciPy, Pillow, ModernGL, OpenEXR, OpenColorIO, librosa and soundfile. Pass the `config.ocio` from the Blender build used for rendering. Select the matching recording from the song's existing film request JSON.

```bash
tools/render_upgrade_comparison.sh 03 /path/to/blender /path/to/config.ocio /path/to/song03.mp3 /path/to/song03-test
tools/render_upgrade_comparison.sh 04 /path/to/blender /path/to/config.ocio /path/to/song04.mp3 /path/to/song04-test
```

The EXR reader accepts Blender 4 single-part files and Blender 5 multipart files. The compositor can finish reduced-resolution plates at delivery size, resampling the linear colour with Lanczos and taking the nearest depth sample.

The script uses 600 native 1920 by 1080 source frames per side at 60 fps, with the recording aligned to the excerpt. Song 3 covers frames 19740 through 20339, starting at 5:29. Song 4 covers frames 12180 through 12779, starting at 3:23. Each comparison fits both whole pictures in one 1920 by 1080 output. The baseline runs the ordinary PNG bloom and screen math on source pixels. The production workflows also resize, sharpen and encode their inputs before the join.

For one selective-glow EXR without p3d, use `python engine/blender/post.py --exr FRAME.exr --ocio CONFIG --out FRAME.png`. For still comparisons, pass `--frames` to `composite_film.py` in place of `--range`. `tests/blender/check_render_upgrades.py` checks emitter isolation, the star axes, overlapping EXR frames and Blender Z occlusion.

The shutter input check reads evaluated transforms, vertex positions and instance matrices at shutter open, midpoint and close.

```bash
blender -b --python-exit-code 1 -P tests/blender/check_shutter_poses.py -- 03 20100
blender -b --python-exit-code 1 -P tests/blender/check_shutter_poses.py -- 04 12480
```

## Concert opening and promo closing

Song 3's camera moves through its Blender keepsake room from frame zero. The title holds and dissolves follow Song 11's pacing. The concert name opens the film. The song title takes over around 0:06 and dissolves into the song's world by 0:14. The signature is set to 9 percent of frame width with a 5 percent left margin. It uses the song's existing appearance windows.

In Song 3 the paper heart separates into amber and rose folds while the coloured birds gather around the forming emblem. Cream, peach and sky blue light spread through the same room as the emblem rises into the bright promo layout with drifting expression hearts. In Song 4 the water crests lift and align behind the Earth before the globe-to-emblem animation. The finished card is visible before the 15-second calm hold. Concert title typography uses Cormorant Garamond and Jost. The pastel card uses Outfit and the promo colours.

Song 3 uses the nine colours on the small early flights, the chorus birds and the lamplight dust. Its birds and pages follow individual eased paths, with the smoothed music envelope setting their pace. Near the card, the camera lifts toward the bright wall and the emblem settles above the lettering. Song 4 carries the palette in its motes across the lake. The chorus and climax cues drive scene lights and emitter strengths so the worlds brighten into the musical peaks.
