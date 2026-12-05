# Song 3 correspondence

The camera comes around the table as the complete Gratitude quote is written on a bowed letter at 0:44.12. The leaf clears before a second person takes the flower-sealed envelope at 0:51. The meaning has its own page at 1:02.10. A later silent gesture shows the same two people sharing a meal. Apology, Inclusiveness and Consideration use the same sequence of an isolated name, spoken line, human response and concise meaning. The longer examples are enacted at the writing table.

The [reading score](s03_uhd_reading.json) gives every phrase and time. The shader curls the corners, catches lamplight on the gilt rule and reveals the letters across the upper sheet. A separate sheet underneath makes the paper thickness visible as it turns.

Remotion draws each line using the concert’s Cormorant and Jost typefaces. The resulting keyed ink textures are included in `s03-remotion/ink`, so every render worker projects the same glyphs onto the geometry. The score supplies the new preset and the Remotion inputs. After changing it, regenerate both from the repo root.

```sh
python tools/mgl/plans/s03_plan.py tools/mgl/presets/s03.json
python tools/mgl/s03_folio_render.py
```

The baker uses the pinned npm dependencies and a local Chrome installation when `REMOTION_BROWSER_EXECUTABLE` is set. It checks all reading holds, verifies each inscription has rasterized and identifies its texture by a digest of the exact copy. The opening and final bookends are centered. [Atelier texture credits](assets/s03-atelier/LICENSE.md) · [Character credits](../../assets/p3d/README.md)
