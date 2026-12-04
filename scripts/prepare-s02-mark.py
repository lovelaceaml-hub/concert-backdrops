#!/usr/bin/env python3
"""Export the campaign mark's colored geometry from the shared brand source."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from p3d import brand

out = Path(sys.argv[1])
height = 160
picture = brand.logo_rgba(height, pad=0)
parts = [brand.logo_rgba(height, parts=[name], pad=0)[..., 3] for name in brand.PARTS]
nearest = np.argmax(np.asarray(parts, dtype=np.int16) * 8 + np.arange(len(parts))[:, None, None], axis=0)
# Only the brand's visible ink gets geometry. Horizontal runs preserve the print
# contours and smooth gradient without storing a bitmap in the Blender scene.
rows = []
width = picture.shape[1]
for y in range(height):
    x = 0
    while x < width:
        color = picture[y, x]
        if color[3] < 105:
            x += 1
            continue
        part = nearest[y, x]
        end = x + 1
        while end < width and nearest[y, end] == part and picture[y, end, 3] >= 105:
            if np.max(np.abs(picture[y, end, :3].astype(int)-color[:3])) > 2:
                break
            end += 1
        rows.append(((x-width/2)/height, (end-width/2)/height, (height/2-y)/height,
                     *color[:3], part))
        x = end
np.save(out, np.asarray(rows, dtype=np.float32))
