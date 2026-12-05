# Song 6 native UHD lettering

The 3840 × 2160 video route renders the existing ModernGL camera, lighting and harvest choreography as a clean plate. Remotion composites the existing cue text and line breaks from the checked Song 6 preset. The title stack uses the concert's Cormorant Garamond and Jost files and their SIL OFL notices in [type](type). The small expression names use the campaign colours and a pale contour. The quotation and meaning arrive in sequence, with short staggered entrances that settle onto the same field plane. The closing campaign sentence settles at 134.52 seconds and holds through frame 8999.

The geometry and motion come from the Song 6 branch. [Measured field sky credit](data/s06/lighting/SOURCES.md) · [Effects and Campaign Report](../../project-docs/research/EFFECTS-AND-CAMPAIGN-REPORT.md)

Run `python tools/mgl/s06.py review.mp4 --size 3840x2160 --fps 60 --frames 3000:3060` for one second of the first meaning above the sheaf handoff. Set `S06_REMOTION=1` to inspect this composite at a lower resolution. The previous 1080p60 masters and their source revision are recorded in [the second-round pull request](https://github.com/lovelaceaml-hub/concert-backdrops/pull/222).
