from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
import numpy as np

# Earcut triangulates the font outlines; the renderer receives ordinary triangle vertices.
import mapbox_earcut as ear


class Pen(BasePen):
    def __init__(self, gs):
        super().__init__(gs)
        self.rings = []
        self.p = []

    def _moveTo(self, p):
        self.p = [np.array(p)]

    def _lineTo(self, p):
        self.p.append(np.array(p))

    def _qCurveToOne(self, p1, p2):
        a = self.p[-1]
        b = np.array(p1)
        c = np.array(p2)
        for t in np.linspace(0.1, 1, 10):
            self.p.append((1 - t) ** 2 * a + 2 * (1 - t) * t * b + t * t * c)

    def _curveToOne(self, p1, p2, p3):
        a = self.p[-1]
        b = np.array(p1)
        c = np.array(p2)
        d = np.array(p3)
        for t in np.linspace(0.1, 1, 10):
            self.p.append(
                (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t**3 * d
            )

    def _closePath(self):
        if len(self.p) >= 3:
            self.rings.append(np.array(self.p))

    def _endPath(self):
        self._closePath()


def inside(x, y, v):
    a = v
    b = np.roll(v, 1, axis=0)
    return (
        np.count_nonzero(
            ((a[:, 1] > y) != (b[:, 1] > y))
            & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1] + 1e-20) + a[:, 0])
        )
        % 2
    )


def letters(text, font, fontsize, center):
    font = TTFont(font)
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    units = font["head"].unitsPerEm
    ids = [cmap.get(ord(t), "space") for t in text]
    sizes = [font["hmtx"][i][0] for i in ids]
    x = -sum(sizes) / 2
    verts = []
    for glyph, wide in zip(ids, sizes):
        pen = Pen(gs)
        gs[glyph].draw(pen)
        rings = sorted(
            pen.rings,
            key=lambda a: (
                -abs(np.sum(a[:, 0] * np.roll(a[:, 1], 1) - a[:, 1] * np.roll(a[:, 0], 1)))
            ),
        )
        groups = []
        for r in rings:
            dest = next((g for g in groups if inside(*r[0], g[0])), None)
            if dest is None:
                groups.append([r])
            else:
                dest.append(r)
        for g in groups:
            pts = np.vstack(g).astype("float64")
            idx = ear.triangulate_float64(pts, np.cumsum([len(p) for p in g], dtype=np.uint32))
            coords = pts[idx] + [x, 0]
            coords = coords * (fontsize / units) + center
            verts.append(coords)
        x += wide
    return np.concatenate(verts).astype("f4") if verts else np.empty((0, 2), dtype="f4")
