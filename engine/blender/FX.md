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

## Rules these parts keep

- **Real 3D only.** Every part is geometry, light or material in the scene. Nothing is a flat layer or a picture.
- **No people or hands in Songs 1 to 9.** `fx.LightFigure` takes any mesh. Give it hearts, the emblem and the nine
  expression symbols there. `fx.robed_figure` is for Songs 10 and 11.
- **The figures are built in 3D, not from drawings.** `fx.LightFigure` needs no picture: it reads the outline from
  the mesh and from where the camera is. (The older line-art figure pictures in `assets/figures`, used by some earlier
  scenes, were made with an image generator in November. Anthony's rule is now "No AI images or video", so new work
  should not start from them. The renewed Song 11's conductor and orchestra are already real 3D figures.)
- **Readable words.** `fx.Line.write` always ends its colour, and its material is read correctly by the film check
  (`tools/film_check`).
- **Stars on chosen lights only.** `fx.Stars` puts a glint on the lights you name, never on everything bright.

## What a builder does

1. Read the row for the effect you want and watch its proof in the reel.
2. `import fx` in the song's film script. To get the file on a song's branch without merging:
   `git fetch -q origin main && git archive origin/main engine/blender/fx.py | tar -x`.
3. Build the part once, call its `frame(t)` from `Film.frame`.
4. Look with `python3 tools/studio/studio.py still NN --at SECONDS --here`, then run `check` before any render.

Nothing here changes a film by itself. Using a part in a song is a new version of that song, which waits for
Anthony's word.
