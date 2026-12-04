# Song 6 film: the commit each slice used

The look fixes of 2026-12-04 (coordinator notes on PR 182) change nothing before 60 s (LOOK_GATE in
engine/blender/s06_film.py). Slices 00 to 29 end before 60 s (frame 3600; slice 30 holds it), so they match whichever commit they used.

| Slices | Commit | Note |
| --- | --- | --- |
| 00 to 20 | 946580e | started 08:42 UTC; slices 01, 08, 09 started by hand with the number written without its leading zero |
| 21 to 26 | the branch head when each starts (the look fixes or later) | refused for the session limit at first |
| 27 to 71 | 1dea778 or later | created as slots free |

Checked on the fixes commit: frame 3540 (59 s) from the old and new code differs only by sampling noise
(12 percent of pixels by 1 or 2 levels of 255, 0.002 percent by more), the same noise two runs of one commit show
(frame 6600 rendered alone against inside a run). No seam can show.
