# Concert production workspace

This repository contains the Song 10 and Song 11 production code, shaders, small source assets, comparison players, and release records. The production workspace also has the delivered films in `outputs/`. A fresh clone needs the separately stored media for playback, restoration, and delivery checks. An earlier cut can still supply thousands of frames or the original soundtrack to a later one.

## Check a change

From a fresh repository checkout, run `uv sync --frozen` with Python 3.11, 3.12, or 3.13, then `make check PYTHON=.venv/bin/python`. From the media workspace, run `make check` with its production Python. It checks Python syntax, high-confidence lint rules, formatting, production data, release manifests, player link syntax, and edition regression tests. Use `make format` to apply the pinned Python formatter. Objective-C follows the checked-in clang-format style. Run `make verify-deliveries` with FFprobe installed to check each recorded file against its SHA-256 and size, and each movie against its format, frame count, and AAC track. Run `python3 tools/check_project.py --deliveries --review-media` to check the historical comparison players against local media as well.

Run `make check-native` on a production Mac to build the shared encoder and replay library from their Objective-C sources and decode test footage from both entry points. Set `RENDER_PYTHON` when the render environment is in a different location.

On the production M1 Pro, `make check-frames` compares eleven reference frames across First Light, Zion Opening, and The Royal Arrival. Its Song 10 fixture is the audio from `outputs/Song-10.mp4`. The royal frames require the existing scene assets and parent cut.

For a renderer change, capture the same frames before and after using the same audio, resolution, and GPU. Include a frame inside each changed scene and each side of a cut. For an export change, rebuild in a separate directory, compare the encoded pictures and original audio, then decode the phone copy. A clean source check alone cannot establish film parity.

## Reproduce the current edits

- **Song 10, First Light / Spiral Homecoming.** The [release record and editable archive](FirstLightHome/README.md) identify the inputs. Extract the ZIP into an empty directory. Set `FIRST_LIGHT_WORK` to its absolute `takes/` path and `FIRST_LIGHT_OUTPUTS` to its extracted `outputs/` path, which contains the two parent cuts. Run `python3 production/FirstLightHome/deliver_branch_flight.py` on a Mac with FFmpeg, FFprobe, libx264 and VideoToolbox. It writes the master and viewing copy beside those two cuts. The restore verifies the approved master checksum. To conform new camera takes, pass `--edit-output PATH` and choose a separate directory. The private award plates for a fresh render live in `original-source/production/FirstLightHome/award_materials/` in the editable archive.
- **Song 11, The Royal Arrival.** In the production workspace, the master, phone copy, procession preview, and manifest are in `outputs/Almighty God Review/`. The renderer and its finish command are in `production/AlmightyRoyal/flight/royal_arrival.py`. The edit uses the Gathering of Nations master and phone copy as parents. Its replacement take is `/private/tmp/s11-royal-arrival/flight-0.mp4`. The 60 fps edit replaces frames 6720 through 9839. The exporter checks every encoded picture, its presentation time, and the original audio, then uses AVFoundation to decode the entire phone copy.
- **Renderer dependencies.** On the production Mac, the shared Python environment is `~/Projects/concert-backdrops/.venv`. The engine and production assets default to `~/.codex/worktrees/song-10-new-film/concert-backdrops`. The frame references use engine commit `f500252cda4d14330632102f8c6df932ee355a93`. Create a detached checkout of that revision and set `CONCERT_BACKDROPS_ROOT` to its absolute path. `CONCERT_SONG10_SCORE` selects the audio input for the legacy Song 10 renderers. Several historical editions also need their original working files under `/private/tmp`.

## Keep the project maintainable

Keep an edition's artistic choices in its own module. Share render, splice, or verification code once two callers need the same behavior. Before removing a file, check dynamic imports, shader filenames, native builds, review links, release manifests, and archive restore instructions. Hold GPU contexts and buffers for the full draw even when a linter labels their local bindings unused.

Keep dependency changes small. In the shared engine checkout, run `uv lock --check` and `uv pip check --python .venv/bin/python`. Test an intentional upgrade on representative frames and a phone export before using it for production. Keep generated proofs and render scratch out of Git. Preserve the inputs, timing, checksums, and restore instructions for each delivered edit.

To trial the shared lock in an isolated environment, run the following from the root of a checkout containing these editions. The engine lockfile supplies the versions. The edition extra installs the font triangulator and image registration library.

```sh
UV_PROJECT_ENVIRONMENT="$PWD/.venv" uv sync --frozen --extra legacy --extra production-editions --no-install-project --python 3.11
make check-native check-frames RENDER_PYTHON="$PWD/.venv/bin/python"
```

If Git storage grows unexpectedly, inspect `git count-objects -vH` and `git rev-list --disk-usage --objects --all`. The second command includes Codex checkpoints as well as branches. An old media file can still be required by a reachable checkpoint.

See the [maintenance review and verification results](../project-docs/production-system/evidence/concert-maintenance-review.md) for the release comparisons and the limits of each check.
