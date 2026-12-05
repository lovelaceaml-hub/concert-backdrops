# Song 6 native UHD lettering

The 3840 × 2160 video route renders the existing ModernGL camera, lighting and harvest choreography as a clean plate. Remotion composites the existing cue text and line breaks from the checked Song 6 preset. The title stack uses the concert's Cormorant Garamond and Jost files and their SIL OFL notices in [type](type). The expression labels use the campaign colours, with short parallel word entrances over the held reading frames. The closing campaign sentence settles at 134.52 seconds and holds through frame 8999.

The geometry and motion come from the Song 6 branch. [Measured field sky credit](data/s06/lighting/SOURCES.md) · [Effects and Campaign Report](../../project-docs/research/EFFECTS-AND-CAMPAIGN-REPORT.md)

Cloud check: run `python tools/mgl/s06.py review.mp4 --size 3840x2160 --fps 60 --frames 2220:2280` to render one second of the first explanation from the text layer, or add `S06_REMOTION=1` before the command for a lower-resolution comparison. The standard 1080p path preserves the second-round rendering behavior.
