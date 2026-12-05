# Project status

Updated December 4, 2026, 15:33 UTC. The concert is December 6. How to make a film is in the [concert bible](../concert-bible/CONCERT-BIBLE.md); Anthony's notes are on the [concert planner](https://claude.ai/artifact/1SAvCedZLDEPTJzr1kChaj); finished videos are at the top of the Drive folder **Concert Backdrops - Songs**.

**What changed today:** Anthony found the newest films "really boring". The bible now asks every film for an emotional arc, the effects from his playlist study and the lettering library, and the film check fails a film without real drama. No film in progress meets it yet (Song 4 v3 was tested: camera 1.9 times, light 1.7 times, no library lettering), so each song's next version is built to the new bible. Anthony stopped the Song 6 render ("You can stop them"); Song 4 v3, at 79 of 81 parts, is being finished on his word.

| Song | Builder and machines | Newest film in Drive | Now | PR |
| --- | --- | --- | --- | --- |
| 1 All You Stars of Zion | Codex, its own machine (Amber Across the Clouds); Claude cloud with the parallel GitHub render (Paper Stars, the ModernGL route) | Amber Across the Clouds, full enhanced (December 4, 08:40 UTC); Paper Stars, 1080p60, 3:23 (December 5, 02:21 UTC; passed its checks on the third render) | both delivered, waiting for Anthony to choose; neither replaces the other. Paper Stars is Song 1's first-round film: no more takes until every song has one (Anthony, December 5) | #157, #207 |
| 2 The Rose | Codex, its own machine | Enhanced full film (December 4, 14:43 UTC) | delivered, waiting for review | #163 |
| 3 I Reminisce About Your Love | Codex Cloud (Render upgrades chat) | v2 full film, 6:10 (December 4, 11:37 UTC) | delivered, waiting for review | #176 |
| 4 I'm Sorry, Please Forgive Me | Claude, GitHub Actions | v2 (December 4, 01:08 UTC) | v3 finishing on Anthony's word ("Finish doing 4 since it's 79/81"): parts 53 and 67 and the film rendering in run 47360204555 (its own queue, started 15:02 UTC); v4 code passed the film check (camera 19.3x, light 3.87x) and stays on the branch; no v4 render (Anthony: "I just wanted you to finish that last work") | #188 |
| 5 God Bless You! | Codex, its own machine | Enhanced full film (December 4, 08:09 UTC) | delivered, waiting for review | #164 |
| 6 Heavenly Mother Tells Us to Be Grains | Claude cloud | 30-second sample | full render stopped on Anthony's word, finished parts kept in Drive; next version built to the new bible | #182 (closed; Song 6 reports there) |
| 7 May No One Ever Feel Lonely | Claude cloud | v2 full film (December 4, 10:32 UTC) | delivered, waiting for review | #179 |
| 8 Out of Heaven, Favor From God | Codex, its own machine | Enhanced full film, 3:44, and a smaller copy (December 4, 13:05 UTC) | delivered, waiting for review | #160 |
| 9 Let's Save the World | Codex, its own machine | Enhanced full film, 4:50 (December 4, 11:35 UTC) | delivered, waiting for review | #156 |
| 10 Our Mother Saves the World | Claude cloud, the ModernGL route (`tools/mgl/s10.py`) | first-round film, 1080p60, 3:47 (December 5, 04:50 UTC) | delivered, waiting for review; its first film | #207 |
| 11 Almighty God Who Knows the Future | Claude | 4:35 comparison film | scene-by-scene interview; [next-cut plan](S11-NEXT-CUT.md) | |

**First round (Anthony, December 5):** "I need you to just go through all the songs first because we don't have time to keep doing takes. Then after first round of all songs can start second round." On the ModernGL route the order is 10, 6, then 2, 3, 4, 5, 7, 8, 9, then 11; These films stand beside the ones in the table and replace nothing. Each is at the top of the Drive folder under the name "NN Title - ModernGL first round - 1080p60", silent and "- with music".

| Song | First-round film (ModernGL route) | Drama test before rendering (loudest 8 s against quietest) | Kept for the second round |
| --- | --- | --- | --- |
| 1 | delivered: Paper Stars, 3:23 | camera passes; light passes on the stars' own level (11x), the whole picture only 1.16x | lows should be truly darker in the picture |
| 2 | delivered December 5, 04:31 UTC: 3:47, passed its checks on the first full render | camera 26.8x, light 5.7x | rose angular from above, islands like stones, green glow stronger than blue and violet |
| 3 | delivered December 5, 04:08 UTC: 6:10, passed its checks on the first full render | camera 45.2x, light 9.6x | the birds forming the emblem read as a loose cloud; a bird reads as a boat from some angles; no carnations |
| 4 | delivered December 5, 04:04 UTC: 3:54, passed its checks on the first full render | camera 9.9x, light 7.2x | dawn half pinker and flatter, hearts read flat on the water, plain hills, pale end card |
| 6 | delivered December 5, 05:08 UTC: 2:30, passed its checks on the second full render. The first failed its scan (7 one-frame faults: the out-of-focus ears boiled); fixed by holding the blur's pattern still | camera 57.6x, light 3.8x | field becomes dashes from the crane, pale strip before the hills, bowing stalks hard to read |
| 7 | delivered December 5, 05:04 UTC: 4:22, passed its checks on the second full render. The first failed its scan (171 one-frame faults: the line of the hills jumped under a small blur); fixed by keeping the painted sky in focus | camera 10.7x, light 2.5x | big phrases over far lanterns, corner logos all in the first 103 s, pale pastel ending |
| 10 | delivered December 5, 04:50 UTC: 3:47, passed its checks on its full render. The draft had failed its scan (8 one-frame faults in the ending: the Earth's cloud edges shimmered); fixed with no sub-pixel jitter | camera 11.1x, light 2.4x | figures silvery and crowded, hearts speckled while they form, second corner logo short |
| 5, 8, 9, 11 | Codex tasks (Sol 6.2, medium) that Anthony starts from [the song briefs](../../tools/mgl/FIRST-ROUND-SONGS.md); checked and rendered in the ModernGL chat when they arrive | | |

Each PR holds the newest Drive link, review frames and notes. Older status pages and handoffs are in [the archive](../archive).
