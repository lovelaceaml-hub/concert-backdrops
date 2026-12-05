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
