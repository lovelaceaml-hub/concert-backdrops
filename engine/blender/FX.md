# Learned effects: from the playlist into the films

Anthony, 2026-12-03, on the tutorial videos and the church's figures of light: "I want them to be used and learned."

This page is the lesson list. Every "take" from the After Effects tutorials, the Claude motion tutorials and the
church's own videos is now a working part in [fx.py](fx.py), with a short rendered proof in
[tools/fx_demo](../../tools/fx_demo). The parts are real 3D, need only Blender, and are placed from the song clock so
every render machine agrees. Import the file from a song's film script and call the part you need.

```python
import fx
comet = fx.Comet("word", path, "#FFD27A")     # build once
comet.frame(t)                                 # every frame
```

To see all the proofs: `python3 tools/fx_demo/make_reel.py` (a labelled reel and a sheet of stills, made on the Mac).
The second set is heavier (real reflections, lit air, focus), so its reel is rendered in the cloud: change
`tools/fx_demo/cloud-reel.json` on a `claude/` branch and push, and the job `fx-reel.yml` renders it in parts on many
machines and puts the reel at the top of the Drive folder.
A working film that uses several parts together: `tools/studio/starter_film.py` (see [STUDIO.md](../../STUDIO.md)).

## What each video taught, and the part that does it

### After Effects tutorials

| Video | The lesson | The part | Use it for |
| --- | --- | --- | --- |
| 06 Motion design trends (9:01) | Two lights cross and both stay easy to find: bright tips, dim trails | `fx.Comet` | Any light that carries a word from one thing to another. Song 4: along a ripple crest. Song 3: a gold thread behind one lifting letter. Songs 10 and 11: one leading light over the Earth |
| 06 (1:20) | A fast thing carries short pale streaks | `fx.Comet` with a short `seconds` | Falling drops, quick sparks |
| 07 SaaS motion graphics (0:09) | Each arrival starts while the last is still moving | `fx.stagger` | Lanterns, paper birds, bowls, puzzle pieces arriving in turn |
| 07 (0:05) | Relief from a lit edge, a soft shadow and the tone of the face | `fx.paper_heart` with a fold, lit from the side | Song 3's heart and cards; any paper |
| 07 (4:14) | Colour painted along the stroke of a letter | `fx.Line.write` | A word taking its expression's colour as it writes |
| 08 Hollywood cinematic (0:03) | One moving shadow shows depth | Route any object through a spot lamp's beam (proof: `shadow`) | Song 3: one bird's shadow crossing the heart or the open book |
| 08 (lighting) | Bright key high behind, weak fill from below, a lighter patch behind the subject | `fx.three_light`, `fx.glow_patch` | Any hero object that looks flat |
| 13 SaaS transition (0:06) | Everything changes but one shape keeps its place | Keep the hero still while `fx.add_sweep` changes the world (proof: `sweep`) | The endings: the song's own things stay in place as they become the emblem |
| 14 Gradient techniques (4:57) | A colour change that sweeps through the picture by depth | `fx.add_sweep` | Song 4: warmth spreading from where the rings met. Song 9: light filling the puzzle's seams. Song 6: the table warming |
| 15 Text animations (0:09) | Words rise a short way and fade in, one after another | `fx.Line.rise` with `fx.stagger` | Meaning lines |
| 15 (1:10) | The line writes on with colour trailing the writing, then settles | `fx.Line.write` | Phrases. The colour always ends, so the resting word stays readable |
| 15 (3:28) | Each word overshoots once and settles | `fx.Line.drop`, `fx.settle` | Expression names |
| 16 Hyper visual 3D (0:05) | The camera arcs round a subject and near things sweep past faster | `fx.ring_of` and an arcing camera | Song 3: the nine birds round the heart. Song 1: paper stars |
| 16 (8:16) | A title set behind the subject's outline | Place the `fx.Line` behind the object in depth | A word behind a lantern, a heart or the Earth |
| 17 Infinite camera (0:07) | A near shape crosses the lens and the scene behind has changed | `fx.in_front`, `fx.leaf` (proof: `reveal`) | Song 3: a page edge. Song 2: a leaf. Song 9: a puzzle piece |
| 17 | Dark and rich near, softer in the middle, pale far away | `fx.ridge` in three tones | Song 4's mountains, Song 7's far hills |
| 18 Hyper-cinematic effects (0:13) | A band of light pinched between two dark shapes | `fx.glow_patch` stretched wide between two `fx.ridge` shapes | Song 4's dawn. The sunrise over the Earth in Songs 10 and 11 |
| 18 (2:07) | Dim blue pools give shape to the dark | Two weak blue area lamps (proof: `horizon`) | Any dark frame that reads as a void |
| 18 (2:33) | A point whose tail widens, then eases back | `fx.Comet.frame(t, widen=...)` | A light arriving on a phrase |

### Making motion graphics with Claude

| Video | The lesson | The part | Use it for |
| --- | --- | --- | --- |
| 09 Three.js motion (6:00) | One light asks, the three nearest answer, and they become the next event | `fx.nearest`, `fx.arc` (proof: `answer`) | The campaign's story in light: one word, an answer, then it spreads. Song 7's lanterns, Song 1's stars |
| 09 (1:07) | A guide line with one bright tip | `fx.arc` with a glint on its tip (`fx.Stars`) | Any link between two things |
| 10 3D motion graphics (0:20) | A drawing gains its detail in stages, then one colour | `fx.outline` (proof: `drawing`) | Song 3: a pencil heart on the page that becomes the paper heart |
| 10 (10:53) | The same thing seen flat and seen in depth | Arc the camera so near parts hide far parts | Every hero object gets at least one arc |
| 11 Claude Motion (4:53) | Name the one mark that carries into the next picture | Decide the carried shape first, then build round it | Endings and every change of scene |
| 11 (11:24) | The big line leaves first, the small one after | `fx.Line.leave` with staggered times | All lettering |
| 11 (6:59) | A soft near shape fills the frame before the change | `fx.in_front` | The same as video 17 |
| 12 Claude Design (15:08) | Every cue is tied to a moment in the sound | `fx.Cues` | Landing arrivals on downbeats |
| 12 (2:40) | A small sharp thing stays put while a larger soft copy appears behind | Keep the hero in focus and bring the far copy in out of focus | A heart with its larger echo in light behind it |
| 21 Video editing (5:49) | One bright, the rest visible but dimmer | `fx.spotlight` | Song 11 at its busiest; any moment with a word on screen |

### The church's own videos (Anthony's pictures of December 3)

| Video | The look | The part | Use it for |
| --- | --- | --- | --- |
| 24 (5:10 to 5:31) | Figures drawn as a warm outline of lights, a few anchor stars and fine threads inside | `fx.LightFigure(..., "constellation")` | Songs 10 and 11: choir, orchestra, the nations. Songs 1 to 9: hearts, the emblem, the expression symbols |
| 19 (from 2:50) | Blue-white figures made of points on an even grid | `fx.LightFigure(..., "pixels")` | Songs 10 and 11 |
| 20 (5:10 to 5:22) | Rose and gold glitter figures rising out of cloud, one resolving before the other | `fx.LightFigure(..., "glitter")` with `form` | Songs 10 and 11. In Songs 1 to 9, a heart of glitter |
| 22 (1:43, 3:42) | Rough dark sand edges that frame a lit subject and open | `fx.cave_mouth` | An opening in Songs 1 to 9 that only suggests a heart |
| 03, 23 | Sparkle in three sizes; eight-armed stars on a few lights only | `fx.sparkle_tiers`, `fx.Stars(eight=True)` | Every song, following the music |

### The second set (December 4): the arc, light that breaks through, depth, the lit Earth, water

Anthony, 2026-12-04: "Continue to keep learning new effects. Make sure they're made with the highest quality and effort
and thoughtfulness." The same day: "make sure they are high quality high fidelity highly dynamic, high depth,
luxurious, maximum effort and design and details and features. i dont want cheap designs", and, on seeing the paper
lanterns on dark water (proof `lamps`): "Make ALL the models and effectrs to that quality and fidelity". So each of
these is a real thing built part by part, lit by its own light and mirrored in a real surface where it can be.

Later the same day, after seeing the first proofs: "these are what i mean by cheap. effects and design looks so basic
and lazy", then "go over the research and videos and learn the effects in great detail. then make them to the highest
possible fidelity", and, with frames of videos 19, 20, 23 and 24: "make beyond incredible with 3d rendering ... create
great depth. make it comprehensively dynamic. breathtakingly cinnematic". What those frames have that the cheap ones
lacked, and what every part below now does: fineness and number (tens of thousands of fine grains, never a few
hundred dots), a real sky, a real Earth, real air, a light source you can see, three depths in every frame, and soft
discs from a shallow lens. Bible section 6 has the full list.

| Video | The lesson | The part | Use it for |
| --- | --- | --- | --- |
| 23 (the picture changes with the song's sections); bible section 3 | A film has lows, builds, climaxes and releases, and everything follows them | `fx.Arc` (`energy`, `mix`, `climaxes`), `fx.swell` for the hit on a downbeat (proof: `climax`) | Every film: drive light, camera range, sparkle and word size from one curve. Read the proof's script as the worked example |
| 20 (5:18 to 5:22), 23 (3:03, kept warm) | A burst of glitter on the downbeat, and a sweep across the foreground that comes last | `fx.Burst` (give `direction` and `spread` for the sweep; `dust=` adds many times as many fine grains that fill it in, `spokes=` puts rays in it as a firework has). Fast grains are drawn out into unbroken streaks (`fx.Lights.place(stretch=)`) (proof: `burst`) | Chorus downbeats. Song 1's stars, Song 8's overflow, the last chorus of any song |
| Bible section 3; the reverse of 14 (4:57) | A wave of glow rolls out over a surface and the place stays warmer | `fx.add_wave` with `fx.add_sweep` behind it; works on ground, paper, gold and water (proof: `wave`) | The moment a word lands. Song 4: over the lake. Song 6: over the field |
| Bible sections 3 and 6 | Confetti in the nine colours that falls the way paper falls and comes to rest | `fx.Confetti` (`release` for a throw, `fall` for a steady fall; `foil` for gold-leaf pieces) (proofs: `confetti`, `flakes`) | Climaxes of the bright songs (5, 8, 9); a quiet fall of slips and hearts in a low |
| 19 (1:02 to 1:50), 23 (from 0:17) | Light breaks through: soft shafts that the subject cuts into bands | `fx.Rays` (name the `blockers`): the quick way, for one source and one subject (proofs: `climax`, `earth`) | Behind a heart, a lantern, a rose; over the Earth's rim |
| 23 (0:17, 1:15, 2:49, 3:25) | Real light in real air: shafts cut into bands by whatever stands in the way, a visible sun, violet shadows, and a light that warms from mauve to gold and leaves the place changed | `fx.haze` (a box of thin air; any strong lamp that crosses it shows), with the fill lamps kept out of the air by light linking (proof: `rays`, a wood built by `_woods` in the proof script: 130 trunks, 220,000 leaves, backlit grass) | Song 2's wood, Song 6's field at sunrise, any dawn. Slower than `fx.Rays`; see the costs below |
| 26 (5:21 to 5:27), 24 (5:10), 20 (0:10) | Flecks drift, gather into words, let go and gather into a shape | `fx.Gather` with `fx.text_points` and `fx.shape_points` (`grain=True` and a count of 20,000 or more for dense glitter), solid `fx.Letters` underneath (proof: `gather`) | The title into a song's name; a phrase into a heart; a halo that forms in a build |
| 24 (1:50, 2:08), 23 (1:44) | One large soft flake near the lens gives depth at once | `fx.Flakes` (name words in `clear`) (proof: `flakes`) | Any shot that feels flat; snow, petals out of focus, dust in lamp light |
| 20 (0:05 to 0:33), 19 (0:20, 3:07) | Fine gold lines that curl, a flourish under a word, dotted lines bending to a star | `fx.curl_path`, `fx.flourish_path`, `fx.Filament`, `fx.Dotted` | The hand-drawn rule under a title; curls round a word at a climax |
| 20 (0:05 to 0:33), 04 (1:15), 19 (3:07) | A ribbon of glitter is not a line: it is tens of thousands of grains that keep to strands, with a brighter core, a loose veil of dust round it, twists, knots and dark gaps, and it flashes where it bends | `fx.Silk` along any path (`fx.curl_path`, `fx.flourish_path`); `frame(t, head=)` draws it on and returns the head's place for a star glint (proof: `flourish`) | Gold round a title; the ribbon that carries a word; the Earth's crossing lights seen close |
| 16 (8:16), 20 (0:10), 26 (5:21) | Lettering as a made thing: real depth, a lit face that reads in the dark, gold-leaf sides that catch the lamps, mirrored in water or lacquer | `fx.Letters` (letters rise one after another and sink away; `in_place=True` opens and closes them where they stand, for letters under glitter) (proofs: `flourish`, `gather`, `flakes`, `climax`) | A phrase that should be an object in the world. Keep `fx.Line` where a word writes itself on in its expression's colour |
| 08 (lighting), 24 (2:32) | The hero is a real object lit from inside: a round paper heart lantern with dye that deepens to the tip, cane hoops, gold wires, turned gold fittings, a silk tassel, and a flame you can see through the paper | `fx.lantern_heart` (returns `shine(watts)` for the flame; keep stage lamps off its paper with light linking, as `_hero` does) (every proof with a heart) | The heart of Songs 1 to 9 |
| 19, 20, 24 (every night frame) | A sky is never plain black: a band of cloud in deep colours and stars in three sizes, slowly alive | `fx.galaxy` (it is the world itself, so water, gold and lacquer mirror it for nothing) (all night proofs) | Every night scene; space behind the Earth |
| Bible sections 3 and 6 | Ribbons thrown with the confetti, that unspool behind their leading end | `fx.Streamers` (proofs: `confetti`, `climax`) | Climaxes of the bright songs |
| 19 (1:02, 1:52 to 2:45), 20 (2:30 to 2:37, 4:14) | The lit Earth: a narrow blue rim of air, the sun peeking over the edge, sparkle on the land only, lights crossing the sea | `fx.Earth` with `voyage`, `thread` and `pillar`; `fx.Rays` at `earth.edge`. With the maps in `assets/earth` it is the real Earth: true continents and seas, city lights that come on across the night side, and sparkle gathered where people live (proof: `earth`) | Songs 9, 10 and 11. Kind words crossing oceans; the world receiving light |
| 24 (0:36, 4:38 to 4:49), 01 (0:27) | Still dark water draws each warm light out into a broken path | `fx.water` (`ripple` can ease to calm; `clock`) (proofs: `lamps`, `climax`) | Song 4's lake, Song 7's lanterns, any reflection |
| 24 (2:32) | Paper held against a light glows in its own colour | `fx.paper(through=, fibre=)`; `fx.gold` for gold leaf | Lanterns, backlit hearts and petals; gilded rims, foil |

How the lantern in `lamps` is made, as the pattern for any object: four paper panels that let the flame through, a
wooden frame with a gold-leaf top rim, a paper heart pasted on each side, a wooden float, and a real flame light
inside (`lantern_kit` and `lantern` in [tools/fx_demo/reel.py](../../tools/fx_demo/reel.py)). The stage those proofs
share is there too: `lacquer` (a dark mirror floor with gold dust under it), `far_world` (ridges that pale with
distance, a band of last light, a sky), `hang_stars` (paper and gold-leaf stars on threads at many depths),
`night_lake` (dark water, a far shore, the galaxy and a low moon), and `_hero` (the heart lantern with its own lamps).

The Earth's maps in `assets/earth` are made from Natural Earth (naturalearthdata.com, public domain): the day map
and land mask from Natural Earth II, the city lights and the sparkle from its list of populated places.

What the heavier parts cost, measured on one frame at 960 x 540 on four processor cores (no graphics chip), with the
part and without it:

| Part | Frame with it | Without it | What it adds |
| --- | --- | --- | --- |
| `fx.haze` (the wood in `rays`) | 101 s | 61 s | 40 s, about two thirds more |
| `fx.Rays` (26 shafts behind the heart in `climax`) | 147 s | 94 s | 53 s, about half more |
| `fx.water` (the lake in `lamps`, against a plain dark floor) | 93 s | 76 s | 17 s, about a fifth more |
| `fx.Earth`: the air | 75 s | 76 s | nothing measurable |
| `fx.Earth`: the clouds | 76 s | 65 s | 11 s |
| `fx.Rays` over the Earth's rim | 65 s | 53 s | 13 s |

So use `fx.Rays` and `fx.haze` for the stretch of a song that needs them and hide them outside it; water and the
Earth's air can stay on for a whole film.

## Rules these parts keep

- **Real 3D only.** Every part is geometry, light or material in the scene. Nothing is a flat layer or a picture.
- **No people or hands in Songs 1 to 9** (concert bible, section 2). `fx.LightFigure` takes any mesh: give it hearts and
  the emblem there. `fx.robed_figure` is for Songs 10 and 11.
- **The figures are built in 3D, not from drawings.** `fx.LightFigure` needs no picture: it reads the outline from
  the mesh and from where the camera is. (The older line-art figure pictures in `assets/figures`, used by some earlier
  scenes, were made with an image generator in November. Anthony's rule is now "No AI images or video", so new work
  should not start from them. The renewed Song 11's conductor and orchestra are already real 3D figures.)
- **Readable words.** `fx.Line.write` always ends its colour, and its material is read correctly by the film check
  (`tools/film_check`).
- **Bright goes warm, never white.** Bursts, rays and the sun are gold and cream; keep lamps and glow patches out
  of mirror floors (`visible_glossy = False`) so a reflection never blows out.
- **Nothing drifts all one way.** Confetti, flakes, flecks and grains each keep their own heading and pace.
- **Stars on chosen lights only.** `fx.Stars` puts a glint on the lights you name, never on everything bright.

## What a builder does

1. Read the row for the effect you want and watch its proof in the reel.
2. `import fx` in the song's film script. To get the file on a song's branch without merging:
   `git fetch -q origin main && git archive origin/main engine/blender/fx.py | tar -x`.
3. Build the part once, call its `frame(t)` from `Film.frame`.
4. Look with `python3 tools/studio/studio.py still NN --at SECONDS --here`, then run `check` before any render.

Nothing here changes a film by itself. Using a part in a song is a new version of that song, which waits for
Anthony's word.
