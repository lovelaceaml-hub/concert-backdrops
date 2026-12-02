"""Song 9 rich film: the cards (Anthony, 2026-12-02: title and ending cards like the promo, the little logo at
the bottom left, no date or address at the concert itself).

Built on the engine's designed titles (engine/titles.py, HOWTO Y) and Song 11's cards (tools/s11_full2/
s11_cards.py), for Song 9 only. The song module installs this class in place of titles.Titles when the 3D layer
is set up (engine/render.py makes the titles after the 3D layer), so no shared file changes.

  opening     the song title in large Cormorant Garamond, "The Words of Mother's Love That Bring Peace" in
              italic beneath, a thin gold rule; navy on the dawn sky (the song's day look). It gathers in over the
              first two seconds and, at t_end, dissolves into glittering dust that drifts up and away (the
              engine's dissolve). A heart of gold and rose particles above it and shooting stars in the nine
              colours are the 3D layer's (engine/songs/s09_rich.py).
  signature   the bottom-left corner logo: the official emblem with the song title in serif and the italic
              concert line beside it, as Song 11's signature (two layers: the emblem, and the words beside it,
              so the emblem never blinks when the words come and go); shown in windows clear of the words
              and the action.
  end card    after the world has turned into the emblem (the 3D layer's Finale; the emblem glides up into
              place), the song title and the concert line beneath it, over the pastel sky and mirror water. No
              date, time or address.
"""
import numpy as np
from PIL import Image, ImageDraw

import titles
from titles import CG, PALETTES, _ss

SONG_TITLE = "Let’s Save the World"
CONCERT = "The Words of Mother’s Love That Bring Peace"
NAVY = (39, 39, 81)
GOLD = (196, 150, 64)


class Cards(titles.Titles):
    BUILD = (0.25, 2.2)              # the opening gathers in between these times

    # ------------------------------------------------------------------ the opening
    def _opening(self, pal):
        s, W, H = self.s, self.w, self.h
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        cx, cy = W / 2.0, self.op["y"] * H
        d.text((cx, cy - 92 * s), SONG_TITLE, font=CG(600, 138 * s), fill=NAVY + (255,), anchor="ma")
        d.text((cx, cy + 74 * s), CONCERT, font=CG(500, 62 * s, it=True), fill=NAVY + (245,), anchor="ma")
        d.line((cx - 90 * s, cy + 170 * s, cx + 90 * s, cy + 170 * s), fill=GOLD + (230,), width=max(1, round(2 * s)))
        return self._finish(L, 14, 0.55, "day", noise=True, prot=getattr(self, "op_prot", (40.0, 16.0)))

    def _op_state(self, t):
        a, front, progress = super()._op_state(t)
        return a * float(_ss(self.BUILD[0], self.BUILD[1], t)), front, progress

    # ------------------------------------------------------------------ the corner logo
    def _signature(self, corner, pal):
        """Song 11's signature: the window's palette "day:logo" is the emblem, "day:text" the two lines beside
        it (the song title upright, the concert line in italic)."""
        pal, _, part = pal.partition(":")
        part = part or "logo"
        s, W, H = self.s * 1.1, self.w, self.h
        P = PALETTES[pal]
        col, acc = P["col"], P["acc"]
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        right = corner[1] == "r"
        mx, my = 104 * self.s, 92 * self.s
        blk = 96.0 * s
        y0 = (H - my - blk) if corner[0] == "b" else my
        lg = self._logo("signature", 96 * s, pal)
        lw = lg[3] if lg is not None else 0.0
        if part == "logo":
            if lg is not None:
                im, ox, oy, lw = lg
                lhh = im.height - 2 * oy
                lx = (W - mx - lw) if right else mx
                L.alpha_composite(im, (int(round(lx - ox)), int(round(y0 + (blk - lhh) / 2.0 - oy))))
        else:
            gap = lw + 24 * s
            tx = (W - mx - gap) if right else (mx + gap)
            an = "ra" if right else "la"
            d.text((tx, y0 + 2 * s), SONG_TITLE, font=CG(600, 42 * s), fill=col + (250,), anchor=an)
            d.text((tx, y0 + 50 * s), CONCERT, font=CG(500, 34 * s, it=True), fill=col + (235,), anchor=an)
        return self._finish(L, 9, 0.5, pal, prot=getattr(self, "sig_prot", (40.0, 16.0)))

    def _sig_alpha(self, t):
        out = []
        f = self.sig_fade if self.sig else 0.6
        wins = list((self.cfg.get("signature") or {}).get("windows", []))
        for i, (a, b, corner, pal, L) in enumerate(self.sig):
            w = wins[i] if i < len(wins) else ()
            fi = float(w[4]) if len(w) > 4 else f
            fo = float(w[5]) if len(w) > 5 else f
            k = float(_ss(a, a + fi, t) * (1.0 - _ss(b - fo, b, t)))
            if k > 0.002:
                out.append((L, k))
        return out

    # ------------------------------------------------------------------ the end card
    def _end_card(self):
        """The song title and the concert line under the emblem's resting place (the 3D logo glides there);
        navy on the pastel day, a thin gold rule between. Returns the text layer and a faint veil of light."""
        W, H = self.w, self.h
        k = self.s * self.ec["scale"]
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        cx, y = W / 2.0, self.ec["y"] * H
        d.text((cx, y), SONG_TITLE, font=CG(600, 96 * k), fill=NAVY + (255,), anchor="ma")
        d.line((cx - 70 * k, y + 128 * k, cx + 70 * k, y + 128 * k), fill=GOLD + (230,), width=max(1, round(2 * k)))
        d.text((cx, y + 150 * k), CONCERT, font=CG(500, 54 * k, it=True), fill=NAVY + (240,), anchor="ma")
        T = self._finish(L, 8, 0.35, "day", noise=True)
        V = dict(tex=self._tex(np.zeros((4, 4, 4), np.float32)), rect=(0.0, 0.0, 0.0, 0.0), box=(0, 0, 4, 4))
        return T, V
