# Song 10 native UHD Remotion lettering

The native 3840 × 2160 scene keeps its constellation performers, carved instruments, Earth and the turned medallions, veils and curved threads for all nine readings. The compositor owns the centered title, exact campaign copy, chapter marks and closing lettering. It preserves the established musical cue and page durations from the second-round score in #224. Word motion ends within the original 0.7-second entrance. Even the shortest page holds for at least 4.29 seconds outside entrances and exits.

Run `npm ci --prefix tools/mgl/s10-remotion`, then `python tools/mgl/s10-remotion/render.py OUTPUT --frames 6120:6156`. The frame range is half-open and always measured at 60 fps. When providing `--background`, use the matching clean scenery rendered with `S10_REMOTION_TYPE=1`. The flag retains the tokens and projected light threads and controls only the in-engine words.

The bookends and entrance treatment adapt the checked #221 Remotion work and the saved lettering proofs in `engine/blender/FX.md`. Jost and Cormorant Garamond use the repository's existing font files. For the UHD environments and their source terms, see `tools/mgl/data/s10/SOURCES.txt`. No media is embedded in the type assets.
