# Song 7 "May No One Ever Feel Lonely": version 2, section by section

Started 2026-12-01 for review in the Concert Planner ("Song 7 sections and render" view). Built on the song kit
(`tools/song_kit/songs/s07`), rendered on GitHub Actions cloud CPU at 1920x1080, 60 fps. No 4K and no phone copies until
Anthony approves. The plan is the Planner's "Song 7 plan" view (ten sections, Version 2 timing notes). Its saved
choices were empty, so the calls below are Claude's and can all be changed from the Planner.

## How it is made

- `song_data.SECTIONS` lists the ten sections. The Song kit cloud job (`.github/workflows/song-kit.yml`, input
  `sections`: `all` or numbers like `3,10`) shares its machines among the chosen sections by length, renders each
  section as its own clip, joins them into the whole film when all are there, and checks every clip (frame count,
  1920x1080, 60 fps, sound). Clips go to Drive: Videos, 07 May No One Ever Feel Lonely, Song kit, Sections v2, with a
  960x540 preview of each (under 14 MB) in "Planner previews" for the Planner page.
- Stills: the same job with quality `stills` and `times` renders chosen song times at half size to Drive (Stills).
- Music: the catalog recording, unstretched, 4:03.5 of music then a 15 s calm hold (4:19). Never black at the end.

## Calls per section (version 2)

| # | Section | Time | Call |
| --- | --- | --- | --- |
| 1 | Opening and title | 0:00 to 0:25 | Kept version 1: the concert title card over the blue dusk path, the small signature from 0:12, the traveler sits on the bench while the passers-by hurry past. |
| 2 | Verse 1: Mother's wish | 0:25 to 0:51.9 | Kept: footprints of light 0:27 to 0:34 under "on the path to heaven" (0:26); the passer-by turns back at 0:37; "our Mother's earnest wish" at 0:38. |
| 3 | Greeting and helping hand | 0:51.9 to 1:20 | Kept: Greeting on the first lift (0:53.3, a slight bow then kneeling to eye level), the first peace ring 1:02.5, Consideration 1:05 (helped up), the second ring 1:14.5. |
| 4 | The lost and Mother's lamp | 1:20 to 1:50 | Changed: "please return" now appears as it is sung (1:30.6, was 1:20.6). Mother with her lamp from behind at 1:36. |
| 5 | The search and reunions | 1:50 to 2:16.6 | Kept: the lantern river from above on the second lift (1:52.2), the bearers reach the lost, reunions on the shore (two sisters, a mother and child). |
| 6 | The hush | 2:16.6 to 2:27.18 | Kept: a perfect mirror, everyone still, nothing written. |
| 7 | The kingdom appears | 2:27.18 to 2:53 | Changed: "the eternal kingdom" now appears as it is sung (2:45.7, was 2:28.6), over the heavenly dawn as heads turn upward. |
| 8 | The long lift | 2:53 to 3:29.23 | Kept: the current through joined hands (2:54.7), far villages answer, the bridge of light (3:07), the procession into the sky (3:21). |
| 9 | Climax | 3:29.23 to 3:43.5 | Kept: "my heavenly home" on the peak, the gate opens, gold pours over the mountains and lake. |
| 10 | Ending and hold | 3:43.5 to 4:19 | Changed (the Planner's version 2 idea, "Bring back the footprints"): as the first wish returns at 3:44 the film comes home to the lake behind the bench; the opening's footprints glow once more, one by one down the path toward the bridge and the gate, and rest softly into the hold. Replaces "the last two look back from the gate". The end card arrives at about 3:47 over the lake (finding f05 suggests 3:56); 15 s hold, never black. |

## Render record (2026-12-01)

- Stills: run 46786291833 (22 times). At 3:46 the bridge seen end-on flared; fixed before the film.
- Sections: run 46788336121, all ten sections on 40 machines: every clip passed (frame counts, 1920x1080, 60 fps,
  sound); each clip's sound matches the full recording within 3 ms. Section 10 re-rendered alone (run 46800954540)
  after its first clip showed the footprints as one smear; the camera is higher and the bridge leaves on the cut.
- The joined whole film in Sections v2 predates the section 10 fix (finding f01 in the Planner).
- Planner: "Song 7 sections and render" view, findings in song7_findings, requests in song7_requests.

## Open

- Anthony's review of each section in the Planner (findings to approve or decline, requests).
- Line timing is measured but unconfirmed by ear; the Planner's lyric questions are still open.
- 4K60 render of the approved cut, after approval only.
