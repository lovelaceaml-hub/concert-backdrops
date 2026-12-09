# Song 8 typography and compositing

ModernGL renders the silent garden plate, including the emblem, the moving bowls and the
reflected traveling heart. Remotion reads the song’s timing preset and renders every visible
word over that clean plate. Campaign copy and word timings live in `campaign.json`.
Remotion uses the same local typefaces and the same official emblem generator as the
ModernGL shot kit.

From the repository root, with the existing ModernGL Python environment, Node.js 22 or newer
and FFmpeg installed:

```sh
npm ci --prefix tools/mgl/remotion
python3 tools/mgl/s08.py work/moderngl/s08/clean-plate.mp4
npm --prefix tools/mgl/remotion run render -- \
  "$PWD/work/moderngl/s08/clean-plate.mp4" "$PWD/work/moderngl/s08/s08-remotion.mp4"
python3 tools/mgl/flashscan.py work/moderngl/s08/s08-remotion.mp4
```

Use the project's cloud renderer for the full-size plate and final composite. Set
`MGL_PYTHON` when the Python interpreter with Pillow and NumPy is elsewhere. A third
argument can point to a review preset with a `review` object containing `starts` in
original film seconds and a common segment `duration` in seconds. A fourth argument accepts
a frame number for a still, or a half-open `FIRST:END` interval for a render part.

The optional fifth argument is the partial plate’s first global frame number. For a plate
rendered with ModernGL `--frames 3000:3300`, pass `- - 3000` after the output path.
Each part then uses the exact global typography timeline before the checked join.
