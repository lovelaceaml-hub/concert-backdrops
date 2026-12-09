# Concert project maintenance review

The review covered all 18 production edition folders and their shared dependencies, including the render kit, Studio, the browser editor, film checks, delivery scripts, and cloud workflows. The large addition to Git in this review brings previously local edition sources under version control. The release manifests identify the approved pictures, music, and timing.

## Verification

| Check | Observed result |
| --- | --- |
| Edition source check | 159 Python source files compiled, four data files parsed, both release manifests validated, and 96 edition regression tests passed. This check also runs on a fresh Ubuntu checkout. |
| Local regression suite | 410 Python tests and 175 subtests passed on macOS. Ten FFmpeg color checks and two historical audio checks skipped. All 21 editor motion and delivery tests passed on Linux. |
| Song 10 archive restore | An ordinary restore and an optimized Python restore reproduced the 1080p60 master byte for byte. Its SHA-256 is `34413d70b2435738035a1c33fcb96a2f40c1a3253923b57f6fbd587bd4a9fdce`. |
| Song 11 re-export | All 16,500 master pictures, 8,250 phone pictures, and 1,980 preview pictures matched the approved files. AAC packet content and timing matched, including the final packet. AVFoundation decoded the full phone export. |
| Published files | Every SHA-256 and byte size matched across five movies and the Song 10 editable ZIP. The movies also passed the format, frame-count, and AAC checks. |
| Reference images and native encoding | Eleven reference frames matched on the production M1 Pro. The direct encoder produced 12 red frames. Replay rejected eight malformed tracks, then produced six green and six blue frames. |
| Browser and Blender | The editor build and type check passed. Browser capture reproduced a requested frame after out-of-order seeks and showed motion at a different time. Blender passed the animation and study checks. |
| Render inputs | The reference fonts rebuilt to the expected set of 74 files. The kit checks source, audio, fonts, and tool inputs when reusing a fingerprinted part and rejects mixed sets. |

The re-export exposed a truncated AAC tail that a picture comparison alone had missed. Other regressions covered here include unchecked native failures under optimized Python, simultaneous or interrupted publishing, an incomplete film scan passing with duplicate samples, and stale render parts surviving changes to their inputs.

Fourteen Opus threads worked through the production sources and shared tools. Astra independently exercised failure cases and verified the five published movies and source archive.

The production Mac supplied the private media and GPU for the release checks. Historical editions received source and regression coverage. The frame comparisons cover three editions, and full delivery rebuilds cover the two current releases. Playback verification used software decoding. The color-conversion tests require FFmpeg with zscale and ran on Linux. Two historical choreography checks require the exact prepared solo and ensemble WAVs. The current Mac and Ubuntu encoders did not reproduce the recorded solo WAV checksum. Its release pin remains in force. Separate tests rebuild both songs in temporary directories and compare the decoded sample count, original speed, gain, and fades to the source recordings.

## Repeat the checks

From the repository root, run the following for source, Python, and editor changes. The historical delivery tests need Git history for the original producing commit.

```sh
uv sync --frozen --extra legacy --group test
make check PYTHON=.venv/bin/python
uv run --frozen --extra legacy --group test python -m pytest -q
npm ci
npm run typecheck
npm run build
npm run test:motion
```

For the exact checked revisions and execution logs, see the [edition source run](https://github.com/lovelaceaml-hub/concert-backdrops/actions/runs/48319410312) and the [Linux pipeline run](https://github.com/lovelaceaml-hub/concert-backdrops/actions/runs/48319399730).

Run the native, reference-frame, and delivery checks on a prepared production workspace. A renderer change also warrants playing the affected sequence with the music, particularly through lyric entrances, cuts, and camera moves. The storage locations and restore commands are in the [edition guide](../../../production/README.md).

## Keeping the project small and reproducible

- Use one implementation for a genuinely shared operation. Keep shot choreography, typography, and timing with the edition that owns them.
- Trace a suspected orphan through imports, scene names, shaders, native build lists, manifests, comparison players, and archive restores before deleting it. A parent film can still provide most of a later edit.
- Keep generated takes and large media in the existing media store. The legacy manual Render workflow publishes its movies as GitHub Actions artifacts. Use the existing private Drive delivery route for private footage. Record their checksums and restoration inputs alongside the code. Rebuild into a temporary directory when checking a release.
- Upgrade one dependency or toolchain component at a time. Commit the lockfile with the change and run the affected pipeline. For a rendering or encoding upgrade, compare representative pixels, packet timing, and playback.
- When a review finds an escaping defect, add the smallest check that reproduces it. Run fast source checks on pull requests and the broader pipeline and media proofs when their inputs change.
