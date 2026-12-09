# Almighty God: Royal pipeline

All scratch work lives in one folder, `/private/tmp/almighty-regal` (called `WORK` below).
Deliveries go to `outputs/Almighty God Review/`.

## Asset layout

| File | Written by | Folder |
| --- | --- | --- |
| `atlas.npy`, `countries.json`, `flags/` | `art.py` | `WORK` |
| `earth.rgba`, `mark.rgba` | `finish_assets.py` | `WORK` |
| `cardtype.rgba` | `closing.py` | `WORK` |
| `native-<pass>.mp4`, `native-visible.json` | `registered.py` | `WORK/grand` |
| `coronation.mp4` | `royal_take.py` | `WORK/grand` |
| `matte.mp4` | `occlusion.py` | `WORK/grand` |
| `map.i32`, `mix.f32`, `layers.txt`, `registered-layers.mp4` | `assemble_layers.py [WORK]` | `WORK` |

`assemble_layers.py` reads the passes from `WORK/grand` (or from `WORK` itself when there is
no `grand` folder). It checks that every pass has exactly its `b - a` frames before joining,
because `conform.m` only checks the total.

`conform.m` takes one asset folder: `S11_ASSETS` if set, otherwise the folder of `map.i32`.
It reads the three `.rgba` files from that folder and the matte from `grand/matte.mp4`
inside it (or `matte.mp4` beside them).

## Build and run the native finisher

```sh
cd production/AlmightyRoyal
xcrun clang -fobjc-arc -O2 -framework Foundation -framework AVFoundation -framework Metal \
    -framework CoreMedia -framework CoreVideo conform.m -o "$WORK/conform"

SRC="../../outputs/Almighty God Review/Almighty God - Marching Cut 1080p60.mp4"
ARGS=(finish.metal "$BITRATE" "$WORK/registered-layers.mp4" "$WORK/map.i32" "$WORK/mix.f32")

"$WORK/conform" "$SRC" "$WORK/polished.mp4" "${ARGS[@]}"                         # full film
S11_CODA_ONLY=1 "$WORK/conform" "$SRC" "$WORK/last.mp4" "${ARGS[@]}"           # 254 s to the end
S11_MARCH_ONLY=1 "$WORK/conform" "$SRC" "$WORK/grand/procession.mp4" "${ARGS[@]}"  # 96 s to 156 s
```

Add `playback` as a ninth argument for the 1280x720, 30 fps variant. The bitrates used for
the published `polished.mp4`, `last.mp4` and `grand/procession.mp4` were not recorded.

A failed run cancels the encode and removes its partial output. In playback mode the matte
is read for every source frame, including dropped odd frames, so it stays aligned.

## Delivery

```sh
python3 deliver.py                 # master and playback copy, published together
python3 royal_release.py 60|30     # The Royal Procession
python3 stride/release.py 60|30 [--starlight]
python3 tides/release.py [--phone]
```

Every check raises `release_tools.DeliveryError`, so the checks also run under `python -O`.
Each result is built beside its destination and renamed into place only after it passes;
films delivered as a pair (master and playback copy, phone film and preview) are published
together or not at all. Importing any of these modules does nothing.

`tides/release.py` and `stride/release.py` share a module name. Callers load the tides one
with `release_tools.tides_release()` rather than `import release`.
