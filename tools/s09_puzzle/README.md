# Song 9, Let's Save the World

This review uses the puzzle Earth proposed in section 6 of the
[Effects and Campaign report](../../project-docs/research/EFFECTS-AND-CAMPAIGN-REPORT.md).
The mesh consists of 54 curved puzzle pieces with matching tabs and beveled
edges. Four pieces move to the globe in the colours of Greeting, Gratitude,
Inclusiveness, and Concession. Before the last piece seats, its neighbour
moves aside. The other campaign colours travel through the tile inlays and
glitter. The globe stays in view as the two hearts, grid, and branches form
the campaign emblem and the orbital sky brightens into the pastel card.

The review opens and closes within the same scene. It uses one continuous
excerpt from 3:51.26 through the end of the concert piano recording, plus
a 15-second closing hold. The concert and song titles shown at the start
are staged for this excerpt. Brightness follows a smoothed piano envelope
and downbeat accents from the project’s [Song 9 Music Sync](https://github.com/lovelaceaml-hub/concert-backdrops/blob/5fb90b1fb772ab64263449abb30ded3fed07047f/engine/songs/s09_sync.json).

## Render on Codex Cloud

Use Mesa EGL and FFmpeg with Python, ModernGL, NumPy, SciPy, and Pillow.
The renderer uses the Cormorant Garamond, Jost, and Outfit files from
`scripts/bootstrap.py`. Get the concert soloist recording listed in
`project-docs/production-system/catalogs/songs.json`.

```sh
tools/s09_puzzle/render_review.sh /path/to/soloist.mp3 work/s09/review
```

The script renders four independent frame ranges on the available host,
joins them without re-encoding the picture, and adds the original piano.
The target is 3,567 native frames at 1920 × 1080 and 60 fps. Each frame is
computed from its absolute time, so the ranges can also be assigned to
separate Codex Cloud machines with identical inputs and settings. To render
one range, call `render.py --audio AUDIO --range FIRST END --output PART.mp4`
with an inclusive start and exclusive end frame.

The renderer uses the Natural Earth land mask already in the repository,
the campaign emblem drawn by `engine/p3d/brand.py`, and exact campaign
phrases from `engine/p3d/words.py`. The master and recording stay outside
Git. There are no workflow changes.

## Revised Concession scene

The 30-second scene gives the action to two pieces. One rises and moves
aside while the blue piece turns into the gap. As it seats on the piano
accent, warm light follows the actual puzzle seams. Two streams spill
from the join, orbit the globe, and gather into rose and gold hearts on
the lift at 4:15.26. Their light falls on the globe and reflects in the
stage. The moving camera starts at the bevel and pulls back to reveal
the globe on its engraved brass instrument. The original concert piano
excerpt begins at 3:51.26.

The glaze uses the Natural Earth land mask, marbled roughness, etched
longitude and latitude, and warm metal bevels. The stage uses a cool
ambient fill, a warm key, a reflected globe, and depth of field.

```sh
tools/s09_puzzle/render_review.sh --study /path/to/soloist.mp3 work/s09/revised
```

This renders the Concession passage for creative review at 1080p60.
