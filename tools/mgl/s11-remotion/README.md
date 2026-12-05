# Song 11 scene-anchored lettering

The Remotion score expresses one thought at a time. The quote and meaning use separate entrances. The explanations keep their original words across the reading beats, with no passage displayed as a paragraph. The shortest complete reading is 4.35 seconds once all glyphs have settled. The early Gratitude sequence includes a clear moment for the physical response. The score stores absolute frame positions at 60 fps.

Each thought keeps its own 3D anchor and baseline. The render projects them through the animated ModernGL camera, then applies a stage-safe placement limit so letterforms stay inside the screen. The performer material, gesture and lighting respond inside the scene. The existing world and Earth-to-emblem move stay in the picture pass. The original letterwork is muted only for a clean Remotion render.

Run `npm ci --prefix tools/mgl/s11-remotion` and `python tools/mgl/s11-remotion/render.py OUTPUT --frames 6720:6756`. The output defaults to direct 3840 × 2160, 60 fps. Supplied backgrounds must be the matching clean native range, with the corresponding `S11_REMOTION_TYPE` flag enabled in ModernGL.

The contrast, restrained glints and pauses follow the recovered private constellation and reflected-light references, the light/distance treatment in the Lantern Current and Sanctuary source studies, and the repository lettering proofs in `engine/blender/FX.md`. The reference images and archives are kept in private storage. Existing typefaces and environmental assets retain their upstream acknowledgements.
