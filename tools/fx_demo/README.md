# Proof reel of the learned effects

> Reference only. The rules for every concert film are in the [concert bible](../../project-docs/concert-bible/CONCERT-BIBLE.md); where this page disagrees, the bible wins.

Short rendered proofs of every part in [engine/blender/fx.py](../../engine/blender/fx.py). What each part is for:
[engine/blender/FX.md](../../engine/blender/FX.md).

```bash
python3 tools/fx_demo/make_reel.py            # all fourteen proofs, a labelled reel and a sheet of stills
python3 tools/fx_demo/make_reel.py --still    # three frames of each, about two minutes
python3 tools/fx_demo/make_reel.py --only comets,answer
```

It renders on this computer's graphics chip at 640 x 360 and 24 frames a second and writes to `work/fx_demo/`.
It refuses to start when the computer's load is above 50 (`--force` overrides). The proofs are tests of the parts on
a small stage, not designs for any song.
