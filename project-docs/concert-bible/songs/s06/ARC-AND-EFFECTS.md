# Song 6: the emotional arc and the effects (December 4 bible)

Anthony, 2026-12-04, on the films so far: "Visually it looks great but the video is really boring. It barely has any
effects. It needs emotion. It needs to be dramatic. There needs to be climax and low moments. None of the typography or
text effects were applied." This page is the Song 6 answer, following the concert bible (sections 3, 4, 5 and 8). The
look stays as it was; the code is `engine/blender/s06_film.py` (`ARC`, `HITS`, `Film.build_fx`, `Film.fx_frame`,
`Film.lettering`).

The plan page `S06-FILM-PLAN.md` is on the plan branch. Where it repeats older bible text, this page and the bible
take its place.

## The arc (bible, section 3)

Energy runs from 0 to 1. The stage light is `0.38 + 0.64 x energy`. It sets every lamp, the sun, the sky and every glow
except the words. Sparkle follows energy too, and the camera's small drift shrinks almost to nothing in the lows.

| Time (s) | Music | Energy | Light | Camera | Effects | Words |
| --- | --- | --- | --- | --- | --- | --- |
| 0 to 13.68 | Opening: strings and piano swell | 0.22 to 0.38 | Blue hour, dim | Slow low glide over the field | Concert title, then song title | |
| 13.68 to 22.62 | Soft dip 16 to 19, choir pad | 0.38 to 0.28 | Blue hour | Descends into the furrow | Dew sparkle begins (14) | |
| 22.62 to 33.68 | Verse 1, voice enters 28.86 | 0.30 to 0.55 | Cool rim light on the hero ear | Close and low, then follows the grain down | Comet with the falling grain (32.9 to 33.68); glint and a small burst as it lands (33.68) | |
| 33.68 to 44.84 | **Low 1**: quiet verse 34 to 42 | 0.55 down to **0.14** (40.5) | About half: only the soil's warmth and the words glow | Nearly still, a slow arc across the words | Warmth spreads through the furrow from the grain (33.68 to 47, stays) | Concession: name written (35.92), phrase written (37.5), meaning rises word by word (40.9) |
| 44.84 to 58.14 | Lifting from 44, build 52 to 56 | 0.30 to 0.68 | Grows; the horizon warms | Rises with the shoots | Sprout (44.84); ring of golden grains round the hero ear (55 to 65) | Concession leaves (48.18): sinks and is unwritten |
| 58.14 to 69.26 | **Climax 1**: full chorus, peak 62 to 66 | **0.92**, 0.88, 0.90 | Full; warm bursts at 58.14 and 64.8 | Small then wide: out of the furrow, a 6 m glide toward the sun, banking 3.5 degrees | Comet: the first light runs down the valley (58.14 to 61); the valley turns gold as the light rolls in (58.14 to 66, stays); wide sparkle | |
| 69.26 to 84.84 | Interlude, Amen 80.64, title line 82.38 | 0.42 to 0.30, up to 0.66 (82.38) | Settles, then a burst on the title line | Nearly still on the listening row | Call and answer along the row (70 to 80) | Respect: name drops in (69.26), phrase rises word by word (70.66), meaning written (73.46); leaves 81.5 |
| 84.84 to 96 | Verse 2, fuller 84 to 94 | 0.45 to 0.50 to 0.36 | Morning | Down the track into the clearing | A wheat leaf crosses the lens and uncovers the clearing (85.9 to 87) | Consideration: name rises letter by letter (89.28), phrase handed down (90.78), meaning written (93.88) |
| 96 to 104.88 | **Low 2**: quiet 96 to 104, Amen 97.72 | 0.16 down to **0.10** (100.5) | Lowest: a thin cloud over the sun, the clearing in soft shadow, the words lit | Nearly still | Dew glints only; more haze (depth by tone) | Consideration leaves (102.64) |
| 104.88 to 118.16 | Bridge: build 106 to 116 | 0.50 to 0.82 | Rising; burst at 104.88 | Cranes up from 0.8 m to 10 m | A gold and a rose light spiral up out of the clearing and lift the currents (104.88 to 109); the currents cross (109.68); flowers open | |
| 118.16 to 126 | **Climax 2, the biggest**: final chorus, loudest at 126 | **1.00**, 0.95, 0.97, **1.00** (126) | Brightest, never white; the strongest burst (118.16), another at 126 | The biggest move: dives low and wide to the left on the hit, then cranes up and right, banking 5 degrees | A heart of light gathers from the field up (118.16 to 121.8); the currents draw into the emblem's two hearts; the heart gives its light to them (124.8 to 126.8) | |
| 126 to 149.85 | Last chord, held silence | 1.00 to 0.55 to 0.30 | Eases into the pastel | Settles | The emblem, then the pastel end card (130.6) | |

## The effects and their times (bible, section 4; Song 6's own in section 8)

| Effect | fx part | When (s) | Where |
| --- | --- | --- | --- |
| S1/S2 sparkle in three sizes | `fx.sparkle_tiers` x3 | 14 to 60 furrow; 84 to 106 clearing; 55 to 127.8 valley | Level follows the arc; lifted by each hit |
| L1 comet, **Song 6's own**: with the falling grain | `fx.Comet`, `fx.Stars` | 32.9 to 33.68, glint 33.68 | From the hero ear to the furrow floor |
| L1 comet: the first light | `fx.Comet` | 58.14 to 61 | Down the valley toward the camera |
| L1 comets: the currents lift | `fx.Comet` x2 | 104.88 to 109.8 | Spiralling up out of the clearing |
| L2 call and answer | `fx.nearest`, `fx.arc`, `fx.stagger`, `fx.spotlight`, `fx.Stars` | Four calls on the downbeats from 70 to 80 | The listening row, clear of the Respect words |
| L3/G3 warmth that stays | `fx.add_sweep` x2 | Furrow 33.68 to 47; valley 58.14 to 66 | Furrow soil from the fallen grain; the far valley toward the camera |
| C2 small then wide | camera | 55.9 to 64.8 | From the furrow out over the valley |
| C3 parallax ring, **Song 6's own**: round the hero ear at a climax | `fx.ring_of` | 55 to 65 | 30 golden grains round the hero ear as the camera rises past |
| C4 one reveal | `fx.leaf`, `fx.in_front` | 85.9 to 87 | A leaf across the lens into the clearing |
| S3/S5 figure of light at the last climax | `fx.LightFigure` ("glitter") | 118.16 to 126.8 | A heart of light over the field |
| G2/G5/D1 depth by tone | mist and ridge glow | Throughout, more haze in the lows | Far ridges paler and cooler |
| C5 one shape carried into the emblem | the heart, and the grain | 118.16 to 126.8 | The heart of light and the grain currents become the emblem's two hearts |
| W1 to W5 lettering | `fx.Line` (write, rise with `fx.stagger`, drop, leave) | See the arc table | Every piece of lettering, the dark halos included |
| Bold bursts | lamp from the sun's side, sun halo, sparkle | 33.68, 58.14, 64.8, 82.38, 104.88, 118.16, 126 | Rise in 0.12 s and die away over about a second; never two within 2 s; never white |
