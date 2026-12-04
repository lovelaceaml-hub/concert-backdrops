# Codex Cloud concert rendering

This kit reproduces Song 9’s ModernGL picture pipeline on a single Linux
Codex Cloud machine. It includes the exact renderer, shared campaign
geometry, shaders, Earth maps and five typefaces. Use the private catalogued
piano recording when reproducing Song 9.

The picture is rasterized by Mesa llvmpipe through EGL. Triangles,
procedural lighting, particle trails and the camera are evaluated for
each frame. The work is split into independent frame ranges. Each range
encodes H.264 once. FFmpeg joins those streams and adds the score in one
pass. The same 37-second 1080p60 finale took about 7 minutes 25 seconds
to render on one four-core Cloud host.

## Run the included scene

Extract the kit inside a Codex Cloud workspace and run:

```sh
cd codex-cloud-concert-render
bash setup.sh
source .venv/bin/activate
```

Setup verifies FFmpeg, libx264 and the Mesa EGL context. It installs the
pinned Python packages into the kit directory. Python 3.12 and the tools
above are available in the tested concert environment.

Check camera blocks before a full review render:

```sh
LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 \
  python tools/s09_puzzle/finale.py --audio /path/to/concert-piano.mp3 \
  --proof --output work/ending-checks
```

Render the verified finale from the same input:

```sh
tools/s09_puzzle/render_review.sh --finale /path/to/concert-piano.mp3 work/finale
```

## Build the source kit from a checkout

On Codex Cloud, prepare the locked fonts if they are missing. The kit builder
packages the renderer, assets and font licenses. It reads the score only when
you run the renderer later.

```sh
python3 scripts/bootstrap.py --p3d-only --reference-fonts
tools/s09_puzzle/build_cloud_kit.sh work/song9-cloud-kit.tar.gz
```

The archive contains the installer, its pinned requirements, and the
frame runner. Existing render output and recordings stay in the workspace.

## Use the pipeline in a different song chat

Keep the common brand geometry, camera projection and frame runner.
Build the new song’s stage, lighting, blocking and camera paths from its
own treatment. A real scene change is what makes one song feel different
from another. Plan the close, medium and wide views at the music cues
before allocating machines.

Implement the renderer as a function of absolute frame time. Its CLI takes
`--audio AUDIO --range FIRST END --output VIDEO_PART`. The range includes
FIRST and excludes END. A worker writes a video-only H.264 MP4 of exactly
that range. Independent workers must use identical inputs, dimensions,
frame rate, codec and color metadata.

```sh
python tools/codex_cloud_render.py \
  --renderer tools/YOUR_SCENE/render.py \
  --audio /path/to/song.mp3 \
  --output work/song-review.mp4 \
  --cuts 0 450 900 1350 1800 \
  --source-start 0 --audio-duration 30 --workers 4
```

The runner caps workers to available CPU, checks each part, joins video
without re-encoding it, and adds the same recording once. To keep a film’s
existing valid ranges when changing a shot, pass `--reuse-part INDEX FILE`
for those ranges from the exact same inputs and encoder settings. INDEX
starts at zero. Reuse applies to production parts rendered for that review
and keeps the revised shot and its seams easy to check.

For a hold, render its animated picture frames as part of the timeline
and use `--audio-duration` for the duration of music before silence. Read
the final video to check frame count, title readability, the cuts, piano
sync and movement during the hold.

## Short handoff for another Codex chat

> Use this kit on Codex Cloud and start from the current concert bible and
> the approved song recording. Use the ModernGL renderer for the new 3D
> world, plan close and wide shots against the music, and send independent
> native 1080p60 ranges through `tools/codex_cloud_render.py`. Check the
> rendered motion, spacing, joins and audio before delivery. Keep the
> project's approval scope for full-song renders.

A Blender Cycles scene needs deliberate porting if the review is to use
this route. The largest speed difference comes from the renderer and the
scene’s lighting and materials. The range runner is reusable with any
compatible scene renderer, including one that uses another engine.
