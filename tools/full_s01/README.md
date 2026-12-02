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
