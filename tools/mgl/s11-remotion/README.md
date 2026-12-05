# Song 11 native UHD Remotion lettering

The animation and wording are carried forward from the checked second-round Remotion film in #221. The stage and performers come from the cinematic UHD study. The original score cues, both complete campaign expressions, centered titles, ordered exits, and closing card timing are retained.

This compositor draws directly to 3840 × 2160 at 60 fps by default. The picture is rendered at the same resolution with the built-in words turned off. The scene keeps its Earth-to-emblem move. Use a verified clean picture for the same absolute frame window if passing `--background`. The interface accepts half-open frame ranges on the 60 fps score clock even for reduced-resolution previews.

```sh
npm ci --prefix tools/mgl/s11-remotion
python tools/mgl/s11-remotion/render.py stage.mp4 --frames 6750:6810 \
  --browser-executable "$(command -v google-chrome)"
```

The independent clock, sequential entrances, established cream strokes and reading holds follow the saved effects study §§4.3–4.7 and the lettering proofs in `engine/blender/FX.md`. The Jost and Cormorant Garamond faces are the existing repository typefaces in `tools/mgl/type`. No new media assets are included here.