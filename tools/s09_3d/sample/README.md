# Song 9 30-second orbital sample

Run from the repository root. Requires Linux Mesa EGL, FFmpeg, Python with
ModernGL, NumPy, SciPy and Pillow, the repository fonts from
`scripts/bootstrap.py`, and Noto Sans CJK for the Korean and Japanese words.

```sh
LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=4 python tools/s09_3d/sample/render.py \
    --audio /path/to/song-09-soloist.mp3 \
    --sync /path/to/sync.json \
    --react /path/to/react_s09.npz \
    --output work/s09/sample-v4
```

Use the soloist recording and the Song 9 soloist files in Drive under
Status/Sync. The renderer checks the audio hash against the sync metadata
before it renders. The MP4 uses 162.66 to 192.66 seconds of the source.
Add `--preview` for a fast composition check. The full render writes the MP4
and the seven section 0d review frames.

The renderer traces a perspective camera through the atmosphere, cloud volume
and mapped Earth. The aurora curtains, heart ribbons, glitter, confetti and
multilingual speech bubbles have independent 3D trajectories and are occluded
by Earth. The expression is revealed as light on curved 3D lettering surfaces.
Bloom is applied to the rendered scene in linear light before tone mapping.

The close pass changes to daylight on the 172.66-second Music Sync downbeat.
The 182.36-second downbeat opens the wide shot. The ribbons finish forming
the heart on the 186.82-second downbeat. Piano attacks and sustained energy
control the glints and brightness between those cues.
