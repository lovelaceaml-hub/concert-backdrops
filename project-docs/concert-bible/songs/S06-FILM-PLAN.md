# Song 6, Heavenly Mother Tells Us to Be Grains: film plan ("The Grain That Bows")

Plan written December 4, 2026 for the Healing Concert on December 6. It is complete enough for a render coordinator
to build and render the film without design questions. The build and render steps are in
[S06-RENDER-HANDOFF.md](S06-RENDER-HANDOFF.md); every number below is also in [s06-plan.json](s06-plan.json), which is
the single source when the two disagree.

Rules followed: concert bible sections 0h (Songs 1 to 9 are about the campaign; six rules; no people or hands), 0j
(opening and ending), 0k (particles each with their own heading and slow sway), 0g (corner logo, nine colours, ending
becomes the emblem, pastel card, brighter toward the climaxes without whiting out), 0f (one version, then Anthony
reviews) and section 0's Song 6 world (golden grain field in the morning, grains fall to the soil, sprout and grow,
wind waves rolling across the field; Concession, Respect, Consideration; morning; no homes or streets).

Sung words are named by their times only. No lyric text is in this file.

---

## 1. The idea

**One sentence.** Before dawn one ripe ear of wheat bows over a bare furrow and gives up a single grain to the dark
soil, and from that small giving the whole valley rises, ripens, bows and pours its light out until the morning
harvest becomes the emblem.

**The paragraph.** The song says that a grain that falls into the ground and gives itself up bears much fruit, and
that Mother's children shine to all the world. So the hero is the humblest thing in a field: one grain. It is many
times over (a valley of ears), it sits in a world that doubles the light (dew on every awn, haze in the valley), the
light is warm and the world is cool (blue hour turning to golden morning), something small happens between two before
anything big (one ear gives one grain to one furrow), and at the peak the many gather into the two hearts and the globe.
The three expressions are what a grain does. **Concession**: it gives way first and goes down so that others may rise.
**Respect**: the fuller the head, the lower it bows, as if listening. **Consideration**: the tall stalks lean in to
shelter the small seedling beside them and give it their light. The light travels a single morning: indigo and
lavender blue hour (0 to 22 s), rose dawn (22 to 58 s), the sun breaking the ridge on the chorus downbeat (58.14 s),
golden morning (58 to 118 s), the brightest morning in the final chorus, then the campaign's pastel day for the
emblem and card. The nine colours live in the dew glints from the first minute, in the three words, in the cornfield
flowers that open in the bridge, and in the glitter of the grain-light currents.

**Why it is not like the others.** No water (Songs 4 and 7 own lakes), no table or paper (Song 3), no lanterns. Its
own surface for doubling light is dew and haze; its own signature motion is the wind wave rolling across the wheat.

**What PR #162's samples got wrong, and how this plan avoids it.** Sparse stalks over an empty muddy band, a flat white
sun disc, flat speech-bubble stickers and a dotted heart on flat hills. This plan has a dense instanced field to the
horizon, layered ridges with aerial haze, a warm sun with a real halo and glow pass, words written in the world, and an
emblem made from the film's own grain currents.

---

## 2. Structure (exact times; song 134.85 s, then a 15 s hold; film 149.85 s, 8,991 frames at 60 fps)

| Section | Start | End | Music | Picture | Expression |
| --- | ---: | ---: | --- | --- | --- |
| Opening | 0.00 | 22.62 | Strings and piano swell (4 to 12 s), dip 16 to 19 s, choir pad from 18 s | Blue hour over a wide wheat valley, dew on silver ears; concert title, then song title; slow glide low over the heads toward one bare furrow | |
| Verse 1a: the grain falls | 22.62 | 33.68 | Voice enters 28.86 | One ripe ear bows over the bare furrow, rimmed by cool light; one grain loosens at 32.9, falls and lands on the 33.68 downbeat; the soil takes it with a soft ring of gold | |
| Verse 1b: giving way | 33.68 | 58.14 | Quiet verse 34 to 42, lifting from 44, build 52 to 56 | CONCESSION forms in the furrow from the grain's light; a sprout rises at 44.84; by 51.48 the furrow fills with green shoots; the horizon warms | Concession |
| Chorus 1: sunrise | 58.14 | 69.26 | Full chorus, peak 62 to 66 | The sun breaks the ridge on the downbeat; a light wave and a wind wave roll down the valley together; the shoots ripen to gold as the light passes | |
| Interlude: the riper, the lower | 69.26 | 84.84 | Drums out, strings; Amen 80.64; title line 82.38 | A long row of ripe heads bows in a slow rolling wave as if listening; RESPECT rests on the bowed heads; on the title line every head rises together into the light | Respect |
| Verse 2: the one beside you | 84.84 | 104.88 | Fuller 84 to 94, quiet 96 to 104, Amen 97.72 | A late seedling small in a clearing; the tall stalks around it lean in to shade it and drop grains of light into its soil; CONSIDERATION forms around it; the seedling grows | Consideration |
| Bridge: the field gives its light | 104.88 | 118.16 | Build 106 to 116, repeated phrase 109.68 | Two currents of grain-light (gold and rose) rise from the field and turn over the valley; cornfield flowers open in the nine colours where grains land | |
| Final chorus | 118.16 | 124.80 | Final chorus | The whole valley at its brightest; the currents gather toward the centre of the sky; nine-colour glitter in three sizes | |
| Ending | 124.80 (TCL) | 149.85 | Final peak 126, last Amen 130.42, music ends 134.85, hold | The currents become the two hearts, the swirl becomes the globe, the valley brightens to the pastel day, the logo rises into the pastel card | |

Big moments: 13.68 concert title dissolves into the song title; 33.68 the grain lands; 44.84 the sprout rises; 58.14
sunrise; 64.8 chorus 1 peak; 82.38 the bowed heads rise; 104.88 the currents lift; 118.16 brightest morning; 124.80
emblem begins; 130.60 pastel card begins.

---

## 3. Shot list (CAM_KEYS)

One unbroken camera move (rule: the camera never stops; no cuts). Interpolation as Song 4: Catmull-Rom through the keys
with the eased parameter `u*u*(3-2u)*0.5 + u*0.5`, plus Song 4's small sine drift (amplitude about 1.5 cm, never zero),
and a drift distance integrated from loudness (`DRIFT_SPEED = 0.05 + 0.16 * loud`). Units are metres; +y runs up the
valley toward the sunrise side; the ground near the furrow is at about z = 0. Named targets: `hero_head` is the highest
point of the hero ear's head, computed every frame; `grain_land` follows the falling grain and then rests on its
landing point G = (-0.22, 0.50, -0.0385), the grain lying on the trench floor.

| Time s | Camera position | Target | Lens mm | f-stop |
| ---: | --- | --- | ---: | ---: |
| 0.00 | (6.5, -14, 1.66) | (2, 6, 0.95) | 30 | 4.0 |
| 7.04 | (4.4, -11.8, 1.64) | (1.6, 6, 0.9) | 30 | 4.0 |
| 13.68 | (0.9, -9.2, 1.62) | (0.4, 4, 0.75) | 32 | 3.5 |
| 18.08 | (0.4, -6.2, 0.95) | (-0.1, 2, 0.55) | 35 | 3.2 |
| 22.62 | (0.05, -3, 0.78) | (-0.2, 0.8, 0.7) | 40 | 3.0 |
| 27.06 | (0.1, -1.3, 0.86) | hero_head | 50 | 2.8 |
| 31.48 | (0.06, -0.62, 0.86) | hero_head | 55 | 2.8 |
| 33.68 | (0.12, -0.7, 0.5) | grain_land | 50 | 2.8 |
| 35.92 | (0.22, -1.05, 0.36) | (0.2, 1.55, 0.62) | 40 | 3.2 |
| 47.08 | (-0.1, -0.92, 0.38) | (0.2, 1.55, 0.6) | 40 | 3.2 |
| 51.48 | (0, -1.6, 0.55) | (-0.1, 1.5, 0.25) | 38 | 3.2 |
| 55.92 | (0, -2.4, 1.05) | (0.5, 8, 0.8) | 35 | 3.5 |
| 58.14 | (0.1, -2, 1.65) | (2.5, 14, 1.4) | 32 | 4.0 |
| 62.58 | (0, 1.5, 2.3) | (4.5, 30, 1.6) | 30 | 4.0 |
| 64.80 | (-0.5, 6, 2.6) | (6, 60, 3.5) | 30 | 4.0 |
| 67.00 | (-1.6, 11, 2.3) | (-3.6, 24, 1.4) | 32 | 4.0 |
| 69.26 | (-3.1, 20.4, 1.72) | (-3.6, 24, 1.45) | 35 | 3.5 |
| 81.50 | (-2.7, 20.9, 1.7) | (-3.6, 24, 1.45) | 35 | 3.5 |
| 84.84 | (-0.4, 18, 1.9) | (2, 30, 1.6) | 32 | 4.0 |
| 87.06 | (3.95, 9.4, 1.1) | (4.1, 14.3, 0.55) | 38 | 3.2 |
| 89.28 | (4.05, 11.6, 0.58) | (4.2, 15.1, 0.72) | 42 | 3.0 |
| 102.00 | (3.95, 12.25, 0.56) | (4.2, 15.1, 0.74) | 42 | 3.0 |
| 104.88 | (4, 11.9, 0.8) | (4.1, 15.5, 1.4) | 40 | 3.2 |
| 107.08 | (3.4, 10, 3.2) | (2, 28, 2.6) | 32 | 4.0 |
| 111.50 | (1.5, 6, 7.5) | (0.5, 40, 6) | 30 | 4.5 |
| 115.92 | (0, 4, 10.5) | (0, 50, 9.5) | 30 | 5.0 |
| 118.16 | (-1, 6.5, 11.5) | (0, 55, 10.6) | 30 | 5.6 |
| 122.60 | (-0.6, 9.5, 12.5) | (0, 60, 11) | 30 | 5.6 |
| 124.80 | (-0.4, 10.6, 12.8) | (0, 60, 11) | 30 | 5.6 |
| 131.50 | (-0.3, 11.3, 13.3) | (0, 60, 14.5) | 30 | 5.6 |
| 149.85 | (-0.2, 12, 13.6) | (0.05, 60, 16) | 30 | 5.6 |

**Tied to the downbeats.** Every change of direction sits on a downbeat: 13.68 (title change), 18.08 (descent into
the furrow), 22.62 (verse), 27.06 and 31.48 (closing on the ear), 33.68 (landing), 35.92 (Concession), 47.08, 51.48,
55.92, 58.14 (sunrise), 62.58, 64.8, 67.0, 69.26 (Respect), 84.84 (verse 2), 87.06, 89.28 (Consideration), 104.88
(bridge), 107.08, 111.5, 115.92, 118.16 (final chorus), 122.6, 124.8 (TCL). The keys at 81.50 and 102.00 are mid-bar
on purpose so the camera is still drifting while the words leave.

**Lens clearance (checked against the layout in section 4).** Wheat heads stand 0.95 to 1.15 m. Whenever the camera
is below 1.6 m it is inside a cleared corridor: the furrow (x -0.55 to 0.55, y -14 to 12, widened to a bay of radius
1.2 m around the Concession words at (0.2, 1.8)), the tramline track (x 3.8 to 4.3, y 3 to 13.2) or the clearing
(centre (4.05, 14.3), radius 1.5). The field's Geometry Nodes also delete any ear within 0.55 m of the camera, as a
safety net only. The closest designed approach is the hero ear at 31.48 (about 0.62 m from the lens to the head, a
55 mm close-up). The build session must run the per-frame check in the hand-off (section 4 of
[S06-RENDER-HANDOFF.md](S06-RENDER-HANDOFF.md)) on the interpolated path, not only on the keys.

**Word crossing (checked).** Concession: the line from the camera to the words passes 0.5 m clear of the hero ear's
head and clear of the sprout (it rises at x = -0.22, the sight line is at x = 0.21). Respect: the camera is 0.6 m
above the bowed heads, looking slightly down onto letters that rest just above them; nothing stands between. The
Consideration seedling is 1.1 m in front of the words and below the meaning line (seedling top 0.32 m at 95 s, meaning
line from 0.53 m). Song 4's clear_view rule still applies to anything that moves: hide any mover within 0.55 m of the
lens or within a dot product of 0.9 toward a word that is being read.

**Travel, then read.** The camera moves faster between places (58 to 67 s, 84.84 to 89.28 s, 104.88 to 118 s) and
slows almost to a stop, never quite, during each word.

---

## 4. Models, materials, lights and particles

All models are procedural in Blender 5.2.4 (no AI images, no photographs). Colours are given as hex (sRGB); convert
with `kit.hex_rgb`.

### 4.1 World layout (metres)

| Thing | Where |
| --- | --- |
| Ground datum | Every height in this plan is metres above a flat datum z = 0. The ground is exactly flat at z = 0 over the work area x -8 to 8, y -16 to 27 (furrow, Concession words, Respect row, track, clearing), and blends over 3 m into the gentle roll and the valley beyond (`ground(x, y)` in `s06/s06_lookdev.py`). The trench is carved 4 cm below the datum |
| Near field | Instanced ears over x -16 to 16, y -18 to 32, about 120 ears per square metre (Poisson), on the ground described above |
| Far field | Lower-detail ears over x -60 to 60, y 30 to 100, about 15 per square metre, scale 1.0 to 1.35 |
| Valley floor beyond | Displaced terrain with a wheat-carpet shader (warm straw with fine stripes along the wind), y 30 to 260, falling 3.2 m into a basin |
| Far ridges | Three layered ridges at 210, 380 and 620 m, heights 16, 30, 46 m, paler and bluer with distance (aerial haze via emission tint, see 4.4) |
| Furrow | Bare soil corridor x -0.55 to 0.55, y -14 to 12; clods and a shallow trench 4 cm deep along x = -0.22; bay of radius 1.2 m at (0.2, 1.8) |
| Hero ear | Foot at (-0.62, 0.30); head bowed over the furrow at about (-0.35, 0.42, 0.88) |
| Grain landing point G | (-0.22, 0.50, -0.0385): the 5 mm grain lying on the trench floor (z = -0.04); the soil-glow ring sits on that floor and spreads up onto the furrow surface (z = 0) |
| Concession words | Centre (0.20, 1.55), facing the camera key at 35.92 |
| Respect row | A row of 40 hero-detail ears along y = 24.6, x -6 to -1.2 (the "listening row"), words at (-3.6, 24.0) |
| Tramline track | x 3.8 to 4.3, y 3 to 13.2, bare and slightly lighter soil |
| Clearing and seedling | Clearing centre (4.05, 14.3), radius 1.5 m; seedling S at (4.0, 14.0); words at (4.25, 15.1) |
| Rim stalks | 24 hero-detail stalks on the clearing's edge, 1.05 to 1.25 m, able to lean inward |
| Sun | Direction (0.42, 1.0) horizontally (22.8 degrees right of the valley axis); disc 9 m radius at 900 m |

### 4.2 Models

1. **Hero wheat ear** (`wheat_ear(detail=1.6)`): culm as a tapered tube with 3 nodes (slight swellings) and a gentle
   bow; 18 to 22 spikelets in two alternating rows on the rachis, each a plump lemma with a visible glume; awns 5.5 to
   8.5 cm, three-sided tubes tapering to a point, splaying slightly outward and drooping at the tip; one or two leaf
   blades that twist as they leave the stalk. Shape keys or a bend modifier give the bow (0 upright, 1 deep bow); the
   build session drives it per frame.
2. **Field ears** (`wheat_ear(detail=0.7)` x 4 variants near, `detail=0.45, awns=False` x 3 variants far): the same
   builder at lower detail, instanced by Geometry Nodes (look-dev function `field()`).
3. **Grain kernel** (`kernel_mesh`): an ellipsoid 5 mm long with its crease; used as the falling grain (hero size),
   as the soil-glow particles, and as the grain-light currents.
4. **Sprout**: a coleoptile (pale green tube) that splits to release one unrolling leaf; grows 0 to 0.14 m from 44.84 to
   51.48 s, and the furrow's other shoots (instanced, 600 of them along the trench) grow 0 to 0.35 m from 47 to 58 s,
   then ripen and lengthen to 0.9 m by 68 s (green #7FA650 to straw).
5. **Seedling**: two-leaf young wheat, 0.12 m at 84.84 s, growing to 0.32 m by 102 s.
6. **Soil clods**: displaced icospheres, 1 to 6 cm, scattered along the furrow (about 400).
7. **Dew**: small glass spheres (1.5 to 3 mm, IOR 1.33) on the hero ear's awns and the Respect row (about 300 each).
   They are the film's "surface that doubles the light": each catches the sky and, from 58 s, a sun glint.
8. **Cornfield flowers** (bridge onward, 104.88 s): nine kinds, one per expression colour, built from `petal_mesh`
   and `lathe`: poppy (Greeting #FF4B5A), marigold (Gratitude #FFAF4C), mustard (Apology #FFCD01), flax leaf sprig
   (Inclusiveness #28BB4A), cornflower (Concession #3DB4FF), chicory (Respect #637AFF), phacelia (Encouragement
   #A768FF), corncockle (Consideration #FF56AA), larkspur (Compliment #304D9B). About 900 instanced along the furrow
   and the field edges near the camera path; each opens over 1.2 s when a grain of light lands beside it. No carnations
   (Song 3 owns them; and no spiky carnation anywhere).
9. **Emblem pieces for the ending**: see section 8.

### 4.3 Materials

| Material | Recipe |
| --- | --- |
| Straw (ripe ears) | Principled, base from a ramp on Object Info Random between #C79A4E, #DDB565, #E9CB82; subsurface 0.25 (radius 0.9, 0.55, 0.2); transmission 0.18; sheen 0.35 tinted #FFE6A8; roughness 0.48. A shared `Ripeness` value mixes toward young green #7FA650 (used by the furrow's shoots, 0 before 58.14, 1 by 68) |
| Awns | Same as straw, lighter #E8CF8F, transmission 0.35 so they glow when backlit |
| Soil | #3B2A20, roughness 0.82, noise bump (scale 38); darker and slightly glossier in the trench (wet with dew) |
| Grain kernel | #D7A45A, subsurface 0.3, roughness 0.35; the falling grain gains emission #F2A640 strength 0 to 2.4 as it loosens |
| Soil-glow ring | Emission ring in #F2B25E (Gratitude glow) on the soil surface at G, radius 0 to 0.35 m from 33.68 to 35.4 s, fading by 37 s |
| Grain-light currents | Kernel mesh, emission strength 2.2 to 2.6; one current gold #F2A640 to #FFAF4C, the other rose #FF56AA to #EE62A6; every seventh grain takes one of the nine colours |
| Dew | Glass, IOR 1.33, roughness 0.02 |
| Far ridges | Principled #4E5A78 / #6C6E9A / #8C8AB4 (near to far) with emission tinted from blue-hour haze (0.20, 0.17, 0.34) to morning haze (0.95, 0.62, 0.52), strength 0.18 / 0.35 / 0.55 times (0.4 + 0.8 * dawn) |
| Sun disc | Emission #FFC77A, strength 10 + 14 * dawn; its halo comes from the world shader and the glow pass, never a flat white disc |

### 4.4 Light over time

`dawn(t) = 0.10*ss(14,40) + 0.22*ss(44,58.2) + 0.48*ss(58.14,66) + 0.20*ss(100,120)` (0 blue hour, 1 full morning).
`sun_elevation(t) = -3 + 5.2*ss(55,61.5) + 6*ss(61.5,100) + 5*ss(100,124.8)` degrees. `ss` is smoothstep.

| Time | Sky (world gradient by view height: horizon, low, mid, top) | Sun | Fill and rim | Haze |
| --- | --- | --- | --- | --- |
| 0 to 22 blue hour | (0.30,0.20,0.34) rose horizon, (0.10,0.09,0.22), (0.035,0.04,0.12), (0.012,0.016,0.05) indigo top; a rose glow around the sun's direction | Below the horizon (-3 degrees); sun lamp 0 | Area fill #93A0E8 2600 W, 18 m, high camera-left; invisible to camera and haze | Volume 60 x 70 x 3.2 m, density 0.012, colour #E3D2E8 |
| 22 to 34 | Starts warming | Below | Rim area #B9B2F0 600 W, 1.6 m, behind the hero ear (0.4, 3.5, 1.4), only 22 to 36 s, invisible to camera and haze | Same |
| 34 to 58 rose dawn | Mixing toward the morning ramp by `dawn` | Rises from -3 to about 0 degrees by 57 | Fill fades to 70 % | Density 0.011 |
| 58.14 sunrise | The disc breaks the near ridge exactly on the downbeat (tune the azimuth so the ridge line is crossed at 58.14) | Sun lamp #FFC98A, energy 4.2 * ss(-0.02, 0.06, elevation) + 1.0 * dawn, angle 1.2 degrees | Fill to 30 % | Light shafts in the haze (volume step rate 8 is enough at this density) |
| 58 to 118 golden morning | (1.55,0.80,0.34) gold horizon, (0.80,0.56,0.42), (0.30,0.37,0.60), (0.09,0.16,0.40) clear blue top | Climbs to about 8 degrees by 100 s | Low | Density 0.006 |
| 118 to 124.8 final chorus | Same, sky strength up 15 % | 13 degrees | | |
| 125.4 to 130.4 pastel | Ramps to the promo pastel sky `PASTEL_SKY` (Song 4) and `sky_bg += 1.4 * pastel` | Disc dissolves into the bright sky by 129 | | Haze thins to 0.003 |

The scene's own light grows through each build and is brightest in the final chorus; it never goes white (AgX
Medium High Contrast; check that the brightest straw stays below about 0.92 in the finished frame).

### 4.5 Wind (the signature motion)

Two layers, both in the field's Geometry Nodes, both functions of Scene Time so every render part matches:

1. **Breathing sway**: 4D noise over position (scale 0.09) and time (0.11 per second); amplitude `Wind` 0.6 in the
   opening rising to 1.4 at the chorus peaks (driven by loudness).
2. **Wind waves**: bands of bowed heads that roll across the field. Each gust is a curved front (distance from a far
   centre, not a straight line) moving at 4 to 7 m/s, band width about 4 m. Each gust has its own heading (rule 0k):
   opening 210 degrees, chorus 1 from the sun's side (200 degrees, the light wave and wind wave together), interlude a
   slow wave along the Respect row (5 per 13 s, see section 5), bridge from two sides (150 and 250 degrees). Gust start
   times sit on downbeats: 0.36, 9.26, 18.08 (opening), 58.14, 62.58, 67.0 (chorus 1), 69.26 to 82.62 every bar
   (Respect row), 104.88, 109.28, 113.7 (bridge), 118.16, 122.6 (final). The furrow shoots and the hero ear take the
   same wind at reduced strength so they belong to the field.

### 4.6 Particle systems (each with its own heading and slow sway, rule 0k)

| System | When | Count and sizes | Motion |
| --- | --- | --- | --- |
| Dawn motes (pollen in the haze) | 0 to 124.8 | `particles.Field` 2200, sizes 0.0012 to 0.006 m, kinds glitter; warm white then gold | Each its own slow heading (0.03 to 0.12 m/s) plus slow sway; 30 % drift with the current gust |
| Dew glints | 0 to 124.8 | Four-point star glints on 3 to 6 dew drops at a time in the nine colours (prismatic); one hero glint at a time | Sit on the dew; twinkle with the sway |
| Falling grain | 32.9 to 33.68 | 1 hero kernel | Loosens with a small shiver (32.9 to 33.1), falls with a slight tumble, lands on the downbeat |
| Soil sparks | 33.68 to 37 | 120 tiny gold kernels from the ring | Rise 2 to 6 cm and settle into the Concession letters' strokes as the trace passes |
| Pink-gold grains | 89.28 to 96 | 260 kernels from the leaning rim stalks | Pour down, circle the seedling once (each on its own radius and speed), settle into the Consideration letters |
| Grain-light currents | 104.88 to 127 | 2 x 900 kernels plus `particles.Field` glitter 2700 in the nine colours, three sizes (0.002, 0.006, 0.014 m) | Two helical ribbons (gold left, rose right), radius 5.5 m, each grain with its own phase and slight offset; ribbons drift over the valley; glitter has its own headings |
| Confetti burst | t_burst 127.8 | Bookends standard | As Song 4 |

The glitter level follows the song (effect S2): 0.3 in verses, 0.6 in choruses, 1.0 in the final chorus, using
`Field.set_amount()`.

---

## 5. The words

Exact campaign wording from `engine/p3d/words.py` (the phrase lines below are the campaign's own words, not the song's
lyrics). Built with `fx.Line` from `engine/blender/fx.py`, as bible section 5 requires (name `rise`, phrase and meaning `write`, all `leave` together; the hues pair is the letter colour and its bright core): name in Jost 500 spaced 1.25, phrase
in Cormorant Garamond 600 italic, meaning in Cormorant Garamond 500. Each word is lit in its own colour; the crisp lit
lettering is always the readable layer, and the grains are decoration that settles into it.

| Word | Phrase (campaign) | Meaning line (this film's own) | Colour, glow (words.py); letter hues | Placed | Name in | Phrase writes | Meaning writes | Leaves | Readable |
| --- | --- | --- | --- | --- | ---: | --- | --- | --- | --- |
| CONCESSION | "Please, after you." | Give way first, so others may rise. | #62B2FA, #62B2FA; (#3D8FD8, #E2F2FF) | Standing over the furrow at (0.20, 1.55), z 0.95 / 0.70 / 0.40 | 35.92 | 37.50 to 39.90 | 40.90 to 42.90 | 48.18 to 49.28 | phrase 8.3 s, meaning 5.3 s |
| RESPECT | "I'd love to hear more / about your thoughts." | The fuller the grain, the lower it bows to listen. | #667AF6, #97A5FA; (#5C6FE8, #E6E9FF) | Resting above the bowing row at (-3.6, 24.0), z 1.79 / 1.46 / 1.07 | 69.26 | 70.66 to 73.26 | 73.46 to 75.46 | 81.50 to 82.60 | phrase 8.2 s, meaning 6.0 s |
| CONSIDERATION | "Can I give you a hand / with anything?" | Notice the one beside you, and give. | #EE62A6, #EE62A6; (#D8468E, #FFE6F2) | In the clearing behind the seedling at (4.25, 15.1), z 1.19 / 0.89 / 0.53 | 89.28 | 90.78 to 93.38 | 93.88 to 95.88 | 102.64 to 103.74 | phrase 9.3 s, meaning 6.8 s |

**Sizes.** Song 4's sizes (name 0.05, phrase 0.083, meaning 0.043 at a 1.64 m reading distance) scaled by the reading
distance: Concession x 1.59 (0.080, 0.132, 0.068), Respect x 2.07 (0.104, 0.172, 0.089), Consideration x 1.90 (0.095,
0.158, 0.082). Each word faces its reading camera key (yaw from `atan2`, pitch 84 degrees as Song 4). Check in a
still that the phrase fills no more than 60 % of the frame width and sits inside the 90 % title-safe area.

**How each is written into the world.**

* **Concession** (the grain's own act). The fallen grain's soil-glow ring rises as a faint blue-gold veil; CONCESSION
  traces on in light standing over the furrow; tiny gold kernels from the ring settle along the strokes of the phrase as
  its trace passes; the meaning line writes below on the dark soil, never over the bright sky. The sprout rises at
  44.84 just to the left of the words, a small green answer to the giving. The words leave by sinking toward the soil
  as the shoots fill the furrow (48.18 to 49.28).
* **Respect** (the bowing row). The row of 40 ripe heads bows in a slow wave that travels along it once per bar; the
  letters rest a few centimetres above the heads and dip 2 cm with each bow (never enough to blur). Blue-violet dew
  glints run along the row with the wave. On the title line (82.38) the heads rise together and the words lift away
  with them into the light (81.5 to 82.6).
* **Consideration** (the sheltering stalks). From 89.28 the rim stalks lean in 12 to 18 degrees over the seedling,
  shading it from the climbing sun; pink-gold grains of light pour from their heads, circle the seedling once and
  settle into the letters; the seedling grows a hand's width while the words are read. The words leave by rising as
  the stalks straighten (102.64 to 103.74).

**Background behind small type.** Concession's meaning line sits on dark soil; Respect's on the shaded flank of the
row (the sun is behind and to the right); Consideration's on the shaded inside of the clearing. Check the meaning line
contrast at both ends of each reading move.

**The nine expression symbols** appear only in the ending's standard symbol swirl (Bookends), never as tokens next to
the words. No people or hands anywhere.

---

## 6. Corner logo and title windows

* **Title lines**: ("Heavenly Mother", "Tells Us to Be Grains").
* **Opening card windows** (`FILM_CARDS["windows"]`): concert title 0.0 to 13.0; song title 13.0 to 22.4 (the concert
  title's words dissolve into the song title at 13.68, a downbeat).
* **Corner emblem windows** (`SIGNATURE_WINDOWS`): (15.6, 22.4), (50.4, 57.6), (106.2, 116.0). About 9 % of the frame
  width, left 5 %, bottom 9 % (as Song 11). None overlaps a word: Concession has left by 49.28; no word is on screen in
  the bridge. In each window the lower-left of the frame is wheat or soil, never a bright sky.
* **Pastel card** (`FILM_CARDS["pastel"]`): 130.60 to 133.10, card logo at (0.5, 0.795), size 0.165; holds to 149.85.

---

## 7. Opening, 0 to about 22 s (section 0j)

The opening travels Song 6's own world under the concert title: a wide, slow glide low over the dewy heads of the
valley at blue hour, from the right flank toward the valley's centre line, about 1.65 m above the ground (0.5 m above
the heads), lens 30 mm. The concert title rests over the upper third of the sky (the far ridges and the rose glow of the
coming sun sit below it). The wind breathes through the field and two gusts roll across (0.36 and 9.26 s), each with its
own heading. Dawn motes drift in the haze; dew glints twinkle in the nine colours. On the 13.68 downbeat the concert
title's letters dissolve into fine gold motes that drift (each with its own heading) and re-gather as the song title,
while the camera starts to sink toward the bare furrow ahead. The first corner emblem appears at 15.6. By 18.08 the
camera has dropped into the furrow and the song title leaves (22.4) as the camera finds the bowing ear (22.62).

Look check: [lookdev-1.jpg](s06/lookdev-1.jpg) (10 s; the plan's world without titles or motes).

---

## 8. Ending (section 0j), TCL = 124.80

**Which objects become the emblem.** The film's own two grain-light currents. Through the final chorus (118.16 to
124.80) they gather toward the centre of the sky above the valley; between them the swirl of loose grains condenses
into a globe of grain (`GLOBE_FORM` 120.4 to 124.2, the kernels settling onto a sphere with `v3.earth()` inside).

**Where in the picture.** The emblem is placed by `kit.camera_plane` at screen (0.50, 0.54) for the hearts and (0.50,
0.54) for the globe (Bookends `screen`, `radius` 0.122), depth 5.3 to 5.55 m for the hearts and 5.25 m for the globe,
so it sits exactly where Bookends draws the logo (`dist` 280, `FILM_DEPTH_SCALE` 0.018 gives 5.04 m). The sun is at the
upper right (about (0.85, 0.86) of the frame at 124.8), well clear of the emblem; it dissolves into the brightening sky
by 129.

**The sequence.**

| Time | What happens |
| ---: | --- |
| 118.16 to 126.5 | The gold current draws into the left heart outline (orange-gold #FFAF4C to #F2A640), the rose current into the right (pink #FF56AA); they overlap as the emblem's two hearts. Keep one shape through the change (effect C5): the outlines form at their final place and size and only fill in |
| 120.4 to 124.2 | The swirl between them condenses into the grain globe |
| 124.80 | TCL. The camera is within 2 degrees of level (rule: within about 20 degrees of level from t_world) |
| 125.4 to 130.4 | PASTEL: the valley and sky brighten into the promo pastel day (PASTEL_SKY, `sky_bg += 1.4 * pastel`); the haze thins |
| 126.10 to 130.40 | Bookends logo rises (t_logo); settle 126.2 to 127.8 |
| 126.50 to 128.60 | HEARTS_GIVE: the film's hearts hand over to the logo's hearts at the same place and size |
| 127.80 | Confetti burst (t_burst) |
| 128.50 to 129.70 | EARTH_GIVE: the grain globe hands over to the logo's globe |
| 124.8 to 149.85 | The camera lifts slowly to clean sky (targets z 11 to 16), so the card rests on bright sky, not on the field |
| 130.60 to 133.10 | Pastel card fades in; logo at (0.5, 0.795), 0.165; clear of the HEALING CONCERT line beneath it |
| 133.10 to 149.85 | Hold (music ends 134.85; 15 s hold) |

Optional flourish (only if a still reads clearly, otherwise leave out): two hero wheat ears arc up into the olive
branch positions of the emblem and give way as the logo's branches grow.

Bookends call (Song 7 pattern): `BK.ending(t_world=124.80, t_burst=127.80, t_logo=(126.10, 130.40),
t_settle=(126.20, 127.80), t_card=(130.60, 133.10), card="pastel", hold_until=149.85, screen=(0.50, 0.54),
radius=0.122, promo=True, dist=280.0, globe=False, card_logo=(0.5, 0.795, 0.165))`.

---

## 9. Music sync

From the Drive sync folder "06 Heavenly Mother Tells Us to Be Grains (concert reference)" (beats, downbeats, sections,
loudness) and this session's own analysis of the recording (`engine/analyze.py`). 107.1 bpm in 4/4; downbeats are in
s06-plan.json. All timing is a suggestion until someone listens and confirms.

| Music | Time | Picture |
| --- | ---: | --- |
| String swell | 4 to 12 | Gust 2 rolls across; motes brighten slightly |
| Dip | 16 to 19 | Camera sinks into the furrow; wind calms |
| Voice enters | 28.86 | The hero ear's rim light swells a little |
| End of the first sung phrase | 33.54 to 34.76 | The grain lands on 33.68; the soil-glow ring spreads |
| Quiet verse | 34 to 42 | Concession is read; the camera nearly still |
| Verse lifts | 44.84 | The sprout rises |
| Build | 52 to 56 | Shoots fill the furrow; the horizon brightens |
| Chorus downbeat | 58.14 | Sunrise; light wave and wind wave |
| Chorus peak | 62 to 66 (64.8) | The furrow is ripe gold; widest view |
| Strings interlude | 69.26 to 80 | The Respect row bows once per bar |
| Amen | 80.64 to 82.34 | The row rests at its lowest bow |
| Title line | 82.38 | Every head rises together into the light |
| Verse 2 | 84.84 to 94 | Into the clearing; stalks lean in |
| Amen | 97.72 to 99.02 | The seedling's first leaf unfolds fully |
| Quiet | 96 to 104 | Consideration read; nearly still |
| Bridge build | 104.88 to 116 | Currents lift; flowers open; camera climbs; glitter rises |
| Repeated phrase | 109.68 to 113.78 | The currents cross each other once, gold over rose |
| Final chorus | 115.32 to 130.08 | Brightest morning; the currents gather into hearts |
| Final peak | 126 | Hearts give way to the logo; just before the burst |
| Final Amen | 130.42 to 130.94 | The pastel card begins |
| Music ends | 134.85 | Card holds |

Sung-word timing is used by time only (words.json stays in Drive).

---

## 10. Look references

Match or beat these, and check against them at review:

* **Song 4** ([plan stills](https://github.com/lovelaceaml-hub/concert-backdrops/tree/claude/s04-film-v2/project-docs/concert-bible/songs/s04)):
  31 s (one small golden thing falls, its ring spreads, the words rise in light out of the world): the model for 33.68
  to 43; 186.5 s (Concession at dawn in the nine colours): the colour level for the morning.
* **Song 3** (full film v4 in Drive): the single warm light against a cool world, the photographic focus (shallow for
  beauty shots, deeper for words), letters as objects in the scene, nine coloured birds arriving 0.28 s apart (use the
  same staggered arrivals for the flowers opening and the currents rising).
* **Song 7** (full film in Drive): the rose and violet dusk with a peach sky (our 34 to 58 s), a single lantern first,
  then a pair, then the crowd (our one ear, one grain, then the field), the rise to the view from above where the many
  form a heart round a globe (our ending).
* **The promo / Song 11 ending**: the pastel day, the emblem and the card.
* **This plan's look-development stills** (procedural, real 3D, 1440 x 810 at 8 samples, no glow pass or titles):
  [10 s blue hour](s06/lookdev-1.jpg), [31.5 s the hero ear](s06/lookdev-2.jpg),
  [64.8 s chorus 1 peak](s06/lookdev-3.jpg), [120 s the currents](s06/lookdev-4.jpg). They prove the field, the wind,
  the ear and the light arc read. Still to come in the build session: the glow pass on the sun, the words, the motes and
  glints, the flowers and the emblem; the far field's seam near y = 30 (visible in the 120 s still) must be hidden with a
  gradual fade of instance density and the carpet shader's stripes.
