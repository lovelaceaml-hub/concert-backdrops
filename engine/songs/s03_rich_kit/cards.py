"""Song 03's title card, corner logo and end card (Anthony, 2026-12-02: "have the title cards and ending cards to
be like this, and also to have the little logo printout showing at the bottom left").

The engine's own designed titles (engine/titles.py, song key TITLES), as Song 11 uses them
(tools/s11_full2/s11_cards.py), with three changes for this song:
  opening    the song's title card: "I Reminisce About Your Love" large in Cormorant Garamond, the concert line
             in italic beneath, a thin gold rule; it ASSEMBLES out of glittering star dust (the engine's dissolve
             run backward), holds, then crumbles back into dust. The particle heart and the shooting stars
             above it are 3D point sets in the song file.
  signature  the bottom left corner: the official emblem with the song title (white serif) and the italic line
             "The Words of Mother's Love That Bring Peace" beneath (two layers, Song 11's model: the emblem stays
             while the words come and go). No date or place.
  end card   the song title and the concert line beneath the emblem the finale has built (the emblem itself is
             the 3D one from p3d.brand.Finale). No date, time or address.
"""
import numpy as np
from PIL import Image, ImageDraw

import titles
from titles import CG, PALETTES, _ss

SONG_TITLE = "I Reminisce About Your Love"
CONCERT = "The Words of Mother’s Love That Bring Peace"


class Cards(titles.Titles):
    def __init__(self, R):
        op = (titles.S.TITLES.get("opening") or {})
        self.build_t = (float(op.get("build_from", 0.2)), float(op.get("build_to", 3.0)))
        super().__init__(R)

    # ------------------------------------------------------------------ the song title card
    def _opening(self, pal):
        s, W, H = self.s, self.w, self.h
        P = PALETTES[pal]
        col, acc = P["col"], P["acc"]
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        cx = W / 2.0
        y = self.op["y"] * H
        d.text((cx, y - 70 * s), SONG_TITLE, font=CG(500, 104 * s), fill=col + (255,), anchor="ma")
        d.text((cx, y + 52 * s), CONCERT, font=CG(500, 50 * s, it=True), fill=col + (245,), anchor="ma")
        d.line((cx - 70 * s, y + 132 * s, cx + 70 * s, y + 132 * s), fill=acc + (220,), width=max(1, int(round(2 * s))))
        self.op_logo = None
        return self._finish(L, 14, 0.55, pal, noise=True, prot=getattr(self, "op_prot", (40.0, 16.0)))

    def _rev(self, t):
        """Before the hold, the dissolve runs backward: the dust flies in and the letters assemble."""
        b0, b1 = self.build_t
        dur = min(self.op["dissolve"], max(self.op["t_end"], 0.2))
        td0 = self.op["t_end"] - dur
        span = dur + 1.0
        u = float(np.clip((t - b0) / (b1 - b0), 0.0, 1.0))
        return td0 + span * (1.0 - u)

    def _op_state(self, t):
        if self.op is not None and t < self.build_t[1]:
            a, front, prog = super()._op_state(self._rev(t))
            return (a * float(_ss(self.build_t[0] - 0.1, self.build_t[0] + 0.4, t)), front, prog)
        return super()._op_state(t)

    def _op_points(self, t, front):
        if t < self.build_t[1]:
            return super()._op_points(self._rev(t), front)
        return super()._op_points(t, front)

    # ------------------------------------------------------------------ the corner logo
    def _signature(self, corner, pal):
        """Song 11's model (s11_cards.py): "night:logo" is the emblem, "night:text" the two lines beside it."""
        pal, _, part = pal.partition(":")
        part = part or "logo"
        pal = "night"
        s, W, H = self.s * 1.0, self.w, self.h
        P = PALETTES[pal]
        col = P["col"]
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        right = corner[1] == "r"
        mx, my = 96 * self.s, 70 * self.s
        blk = 92.0 * s
        y0 = (H - my - blk) if corner[0] == "b" else my
        lg = self._logo("signature", 92 * s, pal)
        lw = lg[3] if lg is not None else 0.0
        if part == "logo":
            if lg is not None:
                im, ox, oy, lw = lg
                lhh = im.height - 2 * oy
                lx = (W - mx - lw) if right else mx
                L.alpha_composite(im, (int(round(lx - ox)), int(round(y0 + (blk - lhh) / 2.0 - oy))))
        else:
            gap = lw + 22 * s
            tx = (W - mx - gap) if right else (mx + gap)
            an = "ra" if right else "la"
            d.text((tx, y0 + 6 * s), SONG_TITLE, font=CG(600, 40 * s), fill=col + (250,), anchor=an)
            d.text((tx, y0 + 52 * s), CONCERT, font=CG(500, 29 * s, it=True), fill=col + (235,), anchor=an)
        return self._finish(L, 9, 0.5, pal, prot=getattr(self, "sig_prot", (30.0, 10.0)))

    def _sig_alpha(self, t):
        """The emblem fades in and out over 0.8 s; the two lines more slowly (window items 5 and 6)."""
        out = []
        wins = list((self.cfg.get("signature") or {}).get("windows", []))
        for i, (a, b, corner, pal, L) in enumerate(self.sig):
            w = wins[i] if i < len(wins) else ()
            fi = float(w[4]) if len(w) > 4 else 0.8
            fo = float(w[5]) if len(w) > 5 else 0.8
            k = float(_ss(a, a + fi, t) * (1.0 - _ss(b - fo, b, t)))
            if k > 0.002:
                out.append((L, k))
        return out

    # ------------------------------------------------------------------ the end card
    def _end_card(self):
        s, W, H = self.s * self.ec["scale"], self.w, self.h
        P = PALETTES["night"]
        col, acc = P["col"], P["acc"]
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        cx, y = W / 2.0, self.ec["y"] * H
        d.text((cx, y), SONG_TITLE, font=CG(500, 70 * s), fill=col + (255,), anchor="ma")
        d.line((cx - 60 * s, y + 98 * s, cx + 60 * s, y + 98 * s), fill=acc + (220,), width=max(1, int(round(2 * s))))
        d.text((cx, y + 116 * s), CONCERT, font=CG(500, 42 * s, it=True), fill=col + (240,), anchor="ma")
        T = self._finish(L, 10, 0.55, "night", noise=True)
        vo = np.zeros((4, 4, 4), np.float32)          # no veil: the night sky stays dark behind the card
        V = dict(tex=self._tex(vo), rect=(0.0, 0.0, 0.001, 0.001), box=(0, 0, 4, 4))
        return T, V
