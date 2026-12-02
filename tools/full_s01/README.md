# Song 1 full video (Living Constellations)

Anthony, 2026-12-02: "Have them all create the full song video. Make sure that it is synced to the music and make
them at the highest quality."

- Scene: `engine/songs/s01_full.py` (the approved 15 s style test `s01_style_test.py`, developed across the song).
- Sync: cloud Music sync of the catalog recording (run 46849853293, Drive `Status/Sync/01 All You Stars of Zion
  (brass ensemble 3m08, backdrop timing)`). Every change sits on a downbeat or a section start from it. The live
  version has no singing, so there are no sung words to time (the 7 words whisper reported on the brass are noise).
- Cues: `cues.csv` (show software, 60 fps timecode) and `cues.py` (engine/live.py CUES), written by
  `python tools/full_s01/write_cues.py` from the song file.
- Render: `.github/workflows/full-s01.yml`, started by a push that changes `request.json` (`mode` stills or
  video). 3840x2160, 60 fps, in parallel parts on CPU runners; the recording, parts and the finished video go only
  to the private Drive folder `Videos/01 All You Stars of Zion/Full song`. Length: the recording (188 s) plus a 15 s
  calm hold, 203 s, 12180 frames.

## Rich version (2026-12-02, second pass)

Anthony, 2026-12-02: last night's films were "too simple"; they must "really reflect the words of mother's love"
and "really match the song beats and sound with their movements and effects".

- Scene: `engine/songs/s01_rich.py` (story and times) and `engine/songs/s01_rich_fx.py` (the music-driven
  point sets: constellation people, instrument star layers, nebula, shooting stars, timpani rings, threads,
  torches, beams, rain, blooms, far people, nine-colour ribbons).
- Music reaction: `engine/music_react_s01.py` turns the measured sync into per-frame signals (beat, bar line,
  per-instrument hit envelopes, loudness, swell, build, sections). Self-contained; other songs can copy it.
- Measurements: `sync/react_s01.json` and `sync/react_s01.npz` (numbers only, no audio, no lyrics), made in the
  cloud by `react_analyze.py` (workflow mode `analyze`: Demucs stems, then frequency bands per instrument group).
- Cues: `rich/cues.csv` and `rich/cues.py` (`python tools/full_s01/write_cues.py --song s01_rich --out tools/full_s01/rich`).
- Render: `request.json` mode `video`, res `1080p` (preview; no 4K until Anthony approves). The finish step runs
  `frame_check.py` (no black, no frozen stretch, clean joins).

## Concert bible version (2026-12-02, approved design "The Mountain of Kindled Stars")

- Design: `project-docs/concert-bible/songs/s01.md`. Film: `engine/songs/s01_zion.py`; shared bookends:
  `engine/concert_bookends.py` (title card, corner logo, Earth-to-emblem ending, end card; used by all nine songs).
- Cues: `zion/cues.csv` and `zion/cues.py`. Render: `request.json` with song `s01_zion`, 1080p preview.
