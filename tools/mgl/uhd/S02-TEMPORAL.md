# Song 2 temporal UHD version

The approved copy is in the [rose garden plan](../plans/s02_plan.py). The Inclusiveness phrase occupies 0:36.20 to 0:44.05 before the rose handoff. The smaller meaning starts at 0:55.25. Each example is a separate thought, and the silk is held above the performers' faces. The centered closing hold begins at 3:32 and ends at 3:47.

## Sources and permissions

- Cormorant Garamond, Cormorant Project Authors. The four static Latin 500 and 600 regular and italic faces in `tools/mgl/type` use [SIL Open Font License 1.1](../type/LICENSE-cormorant-garamond.txt).
- Jost, Jost Project Authors. The static Latin 400 and 500 regular faces use [SIL Open Font License 1.1](../type/LICENSE-jost.txt).
- The head and hand geometry comes from the MakeHuman hm08 data in the project’s CC0 body bundle. The exact source and license are documented in [the model source record](../../../assets/p3d/README.md). The rose exchange, bow and articulated contact in this film are authored keyframes. The garden structure, petals, silk and gilt ornament are procedural.
- The recovered lighting and pose references informed the design. They are not renderer inputs. Video and the selected concert recording stay in private Drive.

## Reproduction

Run these from the checkout on the standard GitHub Linux runner with the workflow's pinned dependencies.

```sh
python tools/mgl/plans/s02_plan.py tools/mgl/presets/s02.json
python tools/mgl/uhd/ink.py capture . s02 out/native-ink
node apps/editor/render-uhd-ink.mjs out/native-ink
python tools/mgl/uhd/ink.py run . s02 out/native-ink out/rose.mp4 --frames 2370:2386 --size 3840x2160 --fps 60
```

The [private proof workflow](../../../.github/workflows/s02-temporal-proof.yml) also renders the full Inclusiveness comparison and the silent eight-second handoff. The [delivery workflow](../../../.github/workflows/s02-temporal-release.yml) joins the native pieces and verifies the copies and their closing silence.
