# Song 1 temporal UHD version

The approved copy is in the [paper stars plan](../plans/stars_plan.py). The Greeting phrase settles at 0:22.02 and clears by 0:26.61. The returning wave begins at 0:26.57. The meaning starts at 0:28.15 and each of the three example thoughts has a separate place in the cloud mist. The final 15-second hold begins at 3:08. The centered card continues to 3:23.

The Answering Stars edition gives Compliment and Encouragement six distinct readings. The shortest of the four sayings holds for 250 complete frames. The blue light reaches the Compliment star near 1:02 as the voice clears. The speaker’s open arms fold into prayer during the violet flight at 2:00–2:03. The next thought appears beneath the receiving figure. The wordless brass passage at 1:30–1:49 uses the 7 m camera excursion, twin hearts and folded-star procession from the [Song 1 Flight score](https://github.com/lovelaceaml-hub/concert-backdrops/blob/bc133a3ead2f20185c9d8d06fade739152ca6e99/tools/mgl/stars_flight_score.py).

## Sources and permissions

- Cormorant Garamond, Cormorant Project Authors. The regular and italic static Latin 500 and 600 faces in `tools/mgl/type` use [SIL Open Font License 1.1](../type/LICENSE-cormorant-garamond.txt).
- Jost, Jost Project Authors. The regular static Latin 400 and 500 faces in the same folder use [SIL Open Font License 1.1](../type/LICENSE-jost.txt).
- The rig uses the project’s MakeHuman hm08-based asset bundle. The [body and movement source record](../../../assets/p3d/README.md) identifies the exact CC0 source and gives the CMU credit for the motion data distributed in that bundle. The dialogue acting and timing are authored for this film. The folded stars, clouds, engraved trim, sparkle patterns and lighting are procedural.
- The supplied reference photo and recovered scenes were visual references. Their images, lettering and recordings are absent from the source and renderer assets. The concert recording remains in private Drive.

## Reproduction

Run these from the checkout on the standard GitHub Linux runner with the workflow's pinned Python and Node dependencies.

```sh
python tools/mgl/plans/stars_plan.py tools/mgl/presets/stars.json
python tools/mgl/uhd/ink.py capture . stars out/native-ink
node apps/editor/render-uhd-ink.mjs out/native-ink
python tools/mgl/uhd/ink.py run . stars out/native-ink out/greeting.mp4 --frames 1338:1354 --size 3840x2160 --fps 60
```

The [private proof workflow](../../../.github/workflows/s01-temporal-proof.yml) also renders the whole Greeting comparison and the eight-second silent response. The [delivery workflow](../../../.github/workflows/s01-temporal-release.yml) uses the same masks and privately verifies both masters.
