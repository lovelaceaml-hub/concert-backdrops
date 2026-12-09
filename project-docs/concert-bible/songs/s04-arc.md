# Song 4, I'm Sorry, Please Forgive Me: the emotional arc (version 4)

Written before changing the film, as the concert bible asks (section 3). Times are from the song's music plan
(`s04-plan.json`, from the "Music sync" job). Energy is the film's own intensity from 0 to 1; `energy(t)` in
`engine/blender/s04_film.py` follows this table and drives the sparkle, the lamps and the sky.

Anthony, December 4: "Visually it looks great but the video is really boring. It barely has any effects. It needs
emotion. It needs to be dramatic. There needs to be climax and low moments."

Two lows (the hush before the golden drop, the interlude) and three climaxes (chorus 1, chorus 2, the last chorus with
the two sung "one"), the last the biggest. The campaign's story runs underneath: **apart** (a lone candle in the night
rain), **one word of mother's love** spoken first and humbly (the golden drop of Apology), **warmth answers** (the green
drop; the rings meet; warm water spreads), **peace settles and spreads** (first light, the water hearts, the Earth, the
emblem).

| Time | Music | Part | Energy | Light | Camera | Effects | Words |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| 0:00 to 0:20 | quiet piano and strings | the titles over the night lake | 0.25 | cool night, the low moon, one warm candle | a slow crane down through the rain | rain, fine grain sparkle, a few shooting stars | the shared titles |
| 0:20 to 0:27 | soft drum fill | apart | 0.2 | dims toward the candle | an arc round the lone candle, slowing | a comet leaves the candle (0:26.6) | |
| **0:27 to 0:37** | voice enters | **Low 1: the hush** | **0.15** | dimmest: the candle and the moon, sky lowered | **nearly still**, a 10 cm push | the comet carries Apology from the candle and falls as the golden drop (0:28.66); one ring; sparkle almost gone | APOLOGY, small, rises out of the ring |
| 0:37 to 0:51 | verse 1 | the word spoken | 0.3 | still cool, the ring's gold | a slow drift with a focus pull | the golden ring spreads and waits | the phrase writes itself in gold, line by line; the meaning rises a line at a time |
| 0:51 to 1:04 | bass and drums join | Build 1 | 0.45 | gathers; the call: the golden ring brightens | starts to travel and rise; small, then wide after Apology | a comet carries Inclusiveness out of the dark and falls as the green drop (0:59.02) | INCLUSIVENESS drops in with one overshoot, like a drop |
| 1:04.6 | | **warmth answers** | 0.6 | warm water spreads from where the rings meet, and stays | close on the meeting | call and answer: the three nearest floating lights answer, then theirs, spreading across the lake on the beat | the phrase writes in green; the meaning rises |
| 1:12 to 1:24 | building | Build 2 | 0.75 | the warm water widening, sparkle thickening, the rain stops | small, then wide: pulls back to find the warm water (1:16), then cranes up | glints on the ring crests | the words leave, the big line first |
| **1:24.6** | full chorus, loudest | **Climax 1** | **0.95** | a golden bloom and a wave of glow mid-lake, the floating lights flare | a big crane and a sweeping orbit to the left | spray of nine-colour light, full sparkle, star glints, shooting stars | |
| **1:42 to 2:07** | strings and piano | **Low 2: the interlude** | **0.25** | settles, warmer than before; the moon sets, mist | a slow glide, almost still by 1:50 | sparkle clears; a hint of ribbons of first light | |
| 2:07.68 | downbeat | the reveal | 0.45 | | a reed blade crosses the lens; behind it, far out on the water at first light | | |
| 2:08 to 2:33 | voice returns, building | Build 3 | 0.55 to 0.8 | dawn gathers, rays begin | travels and rises toward Respect | a comet carries Respect from where the rings met far out to the blue drop (2:21.38) | RESPECT writes slowly, a listening; the phrase rises line by line; the meaning writes |
| **2:33 to 2:59** | chorus 2, peak at 2:43 | **Climax 2** | **0.95** | first light, rose and violet blooms, rays, coloured rain | small, then wide after Respect; a crane rise and a wide orbit | full sparkle, spray, ribbons | |
| 3:00 to 3:12 | the last chorus | the water hearts | 0.9 to 1.0 | rays pour, warm gold | **parallax round the hearts**: a wide arc with nine-colour drops of light sweeping past (C3) | a comet carries Concession up out of the hearts (3:04.6) | CONCESSION, largest, drops in |
| 3:11 to 3:20 | | the Earth | 0.9 | the Earth's rim lights | low, the Earth seen through the water hearts (C6) | a star glint on the Earth's rim | the phrase writes in blue beside the Earth; the meaning rises |
| **3:20 to 3:27** | the two sung "one" (3:22.1, 3:26.8) | **Climax 3, the biggest** | **1.0** | the brightest: warm gold and cream bursts, never white | a crane up to the whole lake | glitter gathers into a heart of light round the Earth (S3); rings of every colour cross the lake | the words leave |
| 3:27.5 to 3:54.5 | last chord, calm hold | the ending | 0.6 to 0.3 | the scene brightens into the promo's pastel day | glides on | the hearts and the Earth become the emblem where they stand (C5) | the end card |

## Effects and their times (bible section 4 and section 8)

| Code | Effect | fx.py part | Times |
| --- | --- | --- | --- |
| S1, S2 | sparkle in three sizes, its level following the energy above | `sparkle_tiers`, `Stars` | whole film; near nothing at 0:29 to 0:37, full at 1:24.6, 2:43, 3:06 and 3:22 |
| S2 | sharp eight-armed glints on three chosen lights only: the candle, where the rings meet, the Earth's rim | `Stars(eight=True)` | candle 0:00 to 1:42; the meeting from 1:04.6; the Earth from 3:11.5 |
| L1 | a comet carrying each kind word from giver to receiver | `Comet` | Apology 0:26.6 to 0:28.66 (candle to the golden drop); Inclusiveness 0:57.2 to 0:59.02; Respect 2:19.0 to 2:21.38; Concession 3:02.6 to 3:04.6 |
| L2 | call and answer: the golden ring brightens, the green answers; then the three nearest floating lights answer and theirs after them, on the beat | `nearest`, `arc`, `stagger`, `spotlight` | call 1:01; answer 1:04.6 to about 1:12 |
| L3, G3 | warm water spreading from where the rings meet, and staying | `add_sweep` on the lake | from 1:04.6; found by the camera at 1:16 |
| C2 | small, then wide after each word | camera keys | 0:52.6, 1:16.6, 2:37.4, 3:23.5 |
| C3 | parallax round the water hearts, nine-colour drops of light sweeping past | `ring_of`, arcing camera | 3:00 to 3:16 |
| C4 | a reveal behind a passing reed blade | `in_front`, `leaf` | 2:07.68 (the one cut, on a downbeat) |
| S3, S5 | glitter gathering into a heart round the Earth, after the hearts and the Earth are both seen | `LightFigure` (glitter) | forms 3:19 to 3:22.6, flares 3:26.8, gives way to the emblem from 3:27 |
| W1 to W4 | lettering: each expression its own entrance | `Line` (`write`, `rise`, `drop`, `leave`) | every word (below) |
| G2, G5, D1 | paler with distance, warmer when brighter: ridges by tone, the mist, gold at the peaks | materials, lights | every shot |
| C5 | one shape kept through the ending | camera and object keys | the water hearts and the Earth into the emblem, 3:25 to 3:31 |
| C6 | the Earth seen through the water hearts | camera keys | 3:11.5 to 3:20 |
| L6 | a glowing rim on the Earth | the Earth's air and a star glint | from 3:11.5 |
| S4 | sparkle riding the ring crests | glints on the rings | every ring |

## Words (bible section 5)

| Expression | Name | Phrase | Meaning |
| --- | --- | --- | --- |
| Apology (low, humble) | `rise` slowly out of the golden ring, small | `write`, each line in turn, gold trailing the writing | `rise`, a line at a time |
| Inclusiveness (the answer) | `drop`, one overshoot, like the drop landing | `write` in green | `rise`, a line at a time |
| Respect (listening) | `write`, slowly | `rise`, a line at a time | `write`, slowly |
| Concession (the last chorus, largest) | `drop` from high, the largest lettering of the film | `write` in blue | `rise`, a line at a time |

Every piece leaves with `leave`, its first (bigger) line first.
