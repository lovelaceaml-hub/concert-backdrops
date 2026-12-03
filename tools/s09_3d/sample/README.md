# Song 9 orbital samples

Run from the repository root. Requires Linux Mesa EGL, FFmpeg, Python with
ModernGL, NumPy, SciPy and Pillow, the repository fonts from
`scripts/bootstrap.py`, and Noto Sans CJK for the Korean and Japanese words.

```sh
LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=4 python tools/s09_3d/sample/render.py \
    --audio /path/to/song-09-soloist.mp3 \
    --sync /path/to/sync.json \
    --react /path/to/react_s09.npz \
    --seconds 90 \
    --output work/s09/sample-v5
```

Use the soloist recording and the Song 9 soloist files in Drive under
Status/Sync. The renderer checks the audio hash against the sync metadata
before it renders. The 90-second MP4 uses 162.66 to 252.66 seconds of the
source. Pass `--seconds 30` for the original cut, which ends at 192.66.
Add `--preview` for a fast composition check. A complete render writes the
1080p60 MP4 and the review frames.

The renderer traces a perspective camera through the atmosphere, cloud volume
and mapped Earth. The aurora curtains, heart ribbons, glitter, confetti and
multilingual speech bubbles have independent 3D trajectories and are occluded
by Earth. The expression is revealed as light on curved 3D lettering surfaces.
Bloom is applied to the rendered scene in linear light before tone mapping.

The close pass changes to daylight on the 172.66-second Music Sync downbeat.
The 182.36-second downbeat opens the wide shot. In the 90-second cut, the
camera continues around the daylight face of Earth. Concession starts at
231.26 seconds of the source, and the heart reveals over the 241.58 and
242.84-second downbeats. In the 30-second cut, the heart finishes forming
at 186.82 seconds. Piano attacks and sustained energy control the glints
and brightness between those cues.
