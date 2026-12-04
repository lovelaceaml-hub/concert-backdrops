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

## Concession to dawn

One 36-second camera move follows the Concession phrase from the original
piano recording. The first pose keeps the blue piece near the camera while
its neighbour makes room. The joining chord comes at 4:02.84 in the recording.
As the phrase relaxes, coastlines, cloud cover and atmosphere develop over
the same globe. The camera follows that surface out into orbit while the
stand and room light recede. The rising sun and the rose and gold trails
follow the later piano lift, then settle as the notes decay.

The macro glaze uses the Natural Earth land mask, marbled roughness,
etched longitude and latitude, and warm metal bevels. The orbital world
uses the [Natural Earth III maps](../../assets/p3d/song09/README.md) for
land, elevation and a moving cloud deck.

```sh
tools/s09_puzzle/render_review.sh --study /path/to/soloist.mp3 work/s09/cinematic
```

The sample is 2,160 native frames at 1080p60. It plays the original concert
piano from 3:51.26 through 4:27.26.

## Grand finale

The ending uses the last 22.012 seconds of the original recording, from
4:13.70 through its decay, followed by the 15-second concert hold. The
brightest orbit accents follow the piano at 4:15.24 and 4:17.49.

The nine campaign symbols travel in depth around Earth. The two glow
streams settle into the official heart contours beside the original
Earth, and the grid, ring and olive branches draw on at that position.
The camera lifts into clear pastel air as the mark rises into the final
card. The emblem leaves a clear gap above the title. The cloud deck and
small floating hearts continue moving through the hold.

This follows concert bible sections 0g, 0j and 0k and the ending work on
Claude’s Songs 4 and 7 branches, including the lifted gaze, clean light
behind the title and higher emblem placement. Song 9 keeps its orbital
world through the transition.

```sh
tools/s09_puzzle/render_review.sh --finale /path/to/soloist.mp3 work/s09/finale
```

The finale renders 2,221 native frames at 1080p60, with 900 frames in the
closing hold. Frame ranges are independent and joined without re-encoding
the picture. The song recording and finished film stay outside Git.

The [Codex Cloud setup](CODEX-CLOUD-SETUP.md) covers starting a new review
and rendering other songs with the same frame-range worker contract.
