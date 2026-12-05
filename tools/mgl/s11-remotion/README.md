# Song 11 render

Run from the repository root with the ModernGL dependencies from `tools/mgl/requirements.txt`, FFmpeg, Node.js and Chrome available.

```sh
npm ci --prefix tools/mgl/s11-remotion
python tools/mgl/s11-remotion/render.py work/s11-gratitude.mp4 --frames 6660:7026 \
  --browser-executable "$(command -v google-chrome)"
```

`render.py` makes the finished picture. `s11.py` supplies the scenery pass, including the continuous Earth-to-emblem move. Remotion renders the lettering and church signs to a transparent ProRes 4444 plate, which FFmpeg composites frame for frame. Both passes read the same score preset. The expression groups and façade sign use the ModernGL camera to calculate their projection. The small Church of God emblem is from Anthony’s supplied mask in `tools/s11_full2/s11_church.py`. The concert emblem is from `engine/p3d/brand.py`.

Omit `--frames` for the full 4:43 cut. Ranges are half-open on the 60 fps picture clock. For review, `--fps 30 --scale 0.5` renders 960 × 540 at 30 fps. At lower rates, choose range boundaries that fall on preview frames. Run `tools/mgl/flashscan.py` on the composited file.
