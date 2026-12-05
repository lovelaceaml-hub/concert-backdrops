# Cloud motion review for Songs 4, 7 and 8

The prior with-music deliveries are the review controls. The reference check downloads the selected Drive files on a standard `ubuntu-24.04` runner and decodes them with FFmpeg. The review branch contains orchestration and original study camera keys.

| Song | Prior delivery PR | Earlier picture | Reviewed excerpt |
| --- | --- | --- | --- |
| 4 | #227 | 14,040 frames, 1920 × 1080 at 60 fps | 1:03–1:11 |
| 7 | #226 | 15,720 frames, 1920 × 1080 at 60 fps | 0:51–0:59 |
| 8 | #218 | 13,440 frames, 1920 × 1080 at 60 fps | 0:33.76–0:41.76 |

## Recovered references

The `UHD Production References` folder in the concert’s private Drive contains the two editable archives and the performer reference photo. The recovery workflow verifies the exact SHA-256 of each file against Drive. Archive paperwork documents original procedural geometry and appearance. This review uses the authored source to reproduce a shot and the archive’s other work as creative reference.

- **Song 4 – Revised Full Feature – Render Kit.zip**. SHA-256 `5964dd5dac6fdba50ceb59f6918edc2321aa0e659cc56b58b02f0754d378ca89`. Use `shore.py` from the root alongside the supplied shaders. The eight-second proof follows its original time and camera at 960 × 540, 30 fps. The alternate `currents.py` and water shaders are in the same archive.
- **Seven 3D Films – Editable Sources.zip**. SHA-256 `9c3794f56dcbf1bbb78e28e29c9ab49d9d3e3e9349c471fdd3f1170d27b34e5d`. *Ember Tide* is `lantern/crimson_v2.py`. *Sanctuary of Light* is inside `orbit/orbit-source.zip` at `seven/orbit/render.py` and `seven/orbit/shaders.py`. The lantern film separates the reflected pass from the above-water pass. The orbital film layers ribbons and spark depth, revealing a darker object against the haze.
- **1-Photo-1.jpg**. SHA-256 `5b81e271abd2ac793076c7929058462ed980a18b08d6d1000f80d5956174b17b`. The reference shows rose, white and lilac grains in a thin, porous silhouette against violet mist. Dense points at head, shoulder and forearm carry the gesture. Open space between figures and visible internal gaps preserve their volume. The original photo stays in private Drive.

## Shared Weight

A separate silent eight-second study on the Song 8 terrace. The camera begins close to the vessel so both grips read, then moves laterally and opens to reveal the recipient's head and reflected light. It reuses the Song 8 scene and credited cast assets at commit `42172d9499852f1b0f273a393ee9cf4d22eb49a7`, with its own continuous camera track in `tools/mgl/uhd_shared_weight_study.py`. The cloud workflow renders frames 2026 through 2505 at 1280 × 720, 60 fps. The build verifies decoding, exact frame count, the single video stream and a matching private-Drive checksum.

## Complete thought score

The Remotion score draws from the supplied campaign wording. Each cue has one or two lines, counted from the final word reaching full opacity to the first exit frame. These windows include writing time. The frame column excludes writing and fading.

| Song | Expression | Shortest fully readable beat at 60 fps | Cue windows in seconds |
| --- | --- | ---: | --- |
| 04 | Apology | 262 | 29.10–34.70, 40.80–46.40, 53.95–59.85, 60.50–66.16, 66.78–72.40, 73.00–79.06, 79.76–85.57 |
| 04 | Inclusiveness | 268 | 87.65–93.25, 93.98–100.12, 100.76–106.10, 106.76–113.30 |
| 04 | Concession | 276 | 119.30–124.94, 125.60–131.76, 132.40–138.13, 138.80–144.55, 145.25–151.54 |
| 04 | Respect | 267 | 154.00–160.05, 160.74–166.98, 167.70–174.10, 174.82–180.50, 181.25–188.02 |
| 07 | Greeting | 267 | 26.70–32.40, 33.10–38.74, 39.43–45.42, 45.98–51.65, 57.50–63.64 |
| 07 | Consideration | 281 | 64.15–70.20, 70.95–77.11, 77.86–83.84, 84.55–90.22, 90.94–96.80, 97.53–104.05 |
| 07 | Respect | 265 | 105.00–110.75, 111.50–117.45, 118.15–124.25, 125.00–130.65, 132.45–138.80 |
| 07 | Concession | 281 | 140.25–146.05, 147.40–153.45, 154.17–160.23, 160.95–166.87, 167.57–173.60 |

For Apology the screen clears from 0:46.84 to 0:53.95 during the reach and shared grip. For Greeting the screen clears from 0:52.09 to 0:57.50 over the response. The base picture is the scene rendered clean on the cloud, including the original lights and reflections. The type is a separate native-resolution Remotion pass. Bright tint is reserved for the incoming name and letter edges. Each title's visible center is the center of the presentation.

Source proof [cloud recipe](https://github.com/lovelaceaml-hub/concert-backdrops/actions/runs/47516644573). [Original shoreline reproduction](https://drive.google.com/file/d/1t__yrtGvnYLJ2vxa9hnKnxhKA3y5Ou_p/view) · [Shared Weight](https://drive.google.com/file/d/1TtG1cNUdliCIW1B70jJwVOBF2gY9XEzl/view) · [Song 4 figure lighting comparison](https://drive.google.com/file/d/1j9CmrUA2tojVw8Z1IXfnbSYdRpopUK0L/view) · [Song 8 full Gratitude comparison](https://drive.google.com/file/d/1jEsr10bzKMgeDE5orOE09TpAQEd7HEGr/view).

## Asset credits

- Song 4 uses Greg Zaal’s [Spruit Sunrise](https://polyhaven.com/a/spruit_sunrise), CC0 1.0. The source blob and conversion are recorded with the [scene asset](https://github.com/lovelaceaml-hub/concert-backdrops/blob/f35b88fdf4835d20248bcb28d6ed1dcec5eb80c0/tools/mgl/data/s04/README.md).
- Song 7 uses Greg Zaal and Jarod Guest’s [Qwantani Dusk 1 (Pure Sky)](https://polyhaven.com/a/qwantani_dusk_1_puresky), CC0 1.0. Its HDR checksum and light-probe conversion are recorded in the [scene source](https://github.com/lovelaceaml-hub/concert-backdrops/blob/c4ac1a566a3ad95afded65c30ed87384e9208bbc/tools/mgl/data/s07/lighting/SOURCES.md).
- Song 8 uses Microsoft’s [Lantern](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/Lantern/README.md) and cropped [MakeHuman hm08 geometry](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.ASSETS.md), both CC0 1.0. Original and converted sources are documented with [the model converters](https://github.com/lovelaceaml-hub/concert-backdrops/blob/b9c309784f801925b5b5698232140f480febb683/tools/mgl/assets/s08/README.md).
- The existing concert fonts are [Cormorant Garamond](https://github.com/google/fonts/blob/main/ofl/cormorantgaramond/OFL.txt) and [Jost](https://github.com/google/fonts/blob/main/ofl/jost/OFL.txt), SIL Open Font License 1.1.

## Private motion comparisons

- **Song 4 Apology:** [continuous with-music comparison](https://drive.google.com/file/d/1Nbg9NW-IPZfEBnMvx1AIf5D1wazkXZzR/view) and [ordered frame review](https://drive.google.com/file/d/1tdchZVzCfkOL_BiSKZ07eiutrK33f0fe/view). Right side separates the two lines across the width of the lake, clears the screen for the mutual grip, then places each complete thought by the gold ripple.
- **Song 7 Greeting:** [continuous with-music comparison](https://drive.google.com/file/d/1lednAys200whm7UmSps2r3VXF-jQSzFF/view) and [ordered frame review](https://drive.google.com/file/d/1Jxq46ezIv8ICiizcS6RE_JJVQuT1r2yc/view). The final cue positions are raised by 104 pixels in the 1920 × 1080 type layout and ten percent larger so the words clear the performers and lanterns.
- **Song 8 Gratitude:** [continuous with-music comparison](https://drive.google.com/file/d/1jEsr10bzKMgeDE5orOE09TpAQEd7HEGr/view), [ordered frame review](https://drive.google.com/file/d/1aCqVZ4Zj53FNyVlxiRYgKTBqCHbiyGGd/view), and [updated porous-light motion](https://drive.google.com/file/d/1QG_4psKkAzQ6CNRmihJbNSVkkGBXmsJe/view). The continuous review retains the recorded original soundtrack; the cast sample checks visible terraces through the head and shoulders.

| Song | Native finish target | Full-copy cloud run | Review |
| --- | --- | --- | --- |
| 4 | 3840 × 2160, 60 fps, 14,040 frames | [S04 and S07 full-copy render](https://github.com/lovelaceaml-hub/concert-backdrops/actions/runs/47519664877) | [PR 231](https://github.com/lovelaceaml-hub/concert-backdrops/pull/231) |
| 7 | 3840 × 2160, 60 fps, 15,720 frames | [S04 and S07 full-copy render](https://github.com/lovelaceaml-hub/concert-backdrops/actions/runs/47519664877) | [PR 240](https://github.com/lovelaceaml-hub/concert-backdrops/pull/240) |
| 8 | 3840 × 2160, 60 fps, 13,440 frames | [S08 full-copy render](https://github.com/lovelaceaml-hub/concert-backdrops/actions/runs/47517519529) | [PR 241](https://github.com/lovelaceaml-hub/concert-backdrops/pull/241) |
