"""The concert's shared bookends: the same opening title card, bottom-left corner logo, Earth-to-emblem ending and
end card in all nine song films (concert bible, section 3; Anthony's references in
project-docs/references/2026-12-02-cards/).

    from concert_bookends import Bookends
    BK = Bookends(CAMERA, title="All You Stars of Zion")
    BK.title_card(t_in=0.8, t_read=3.2, t_leave=13.5, t_gone=15.2, beats=M.beats)
    BK.corner(windows=[(16.0, 24.0), (140.0, 150.0)])
    BK.ending(t_world=173.3, t_burst=179.8, t_logo=(179.4, 181.4), t_card=(181.4, 183.8), card="night")
    def setup(scene):
        BK.add_to(scene)
        ... the song's own world ...
    P3D = dict(camera=CAMERA, world=BK.world(dict(looks=..., look=...)), setup=setup)

What each piece does (identical in every song):

  title_card   references 1, 2 and 7: the song title in Cormorant Garamond (upright) gathers from sparkles, an
               italic line beneath, a thin gold rule, the emblem's gold and pink hearts in glittering particles
               above, and shooting stars in the nine campaign colours (on the music's beats when `beats` is
               given). The whole card is pinned to the picture (it stays steady while the camera moves) and
               dissolves back into sparkles between t_leave and t_gone, handing over to the song's world.
  corner       references 3 and 4: the official emblem in the bottom-left corner with the song title (white,
               serif) and the italic "The Words of Mother's Love That Bring Peace" beside it, pinned to the
               picture, shown in the windows you give. Choose windows when nothing important is in that corner.
  ending       reference 5: an Earth of light forms ahead of the camera, the nine expression symbols circle it
               in their colours (SymbolSwirl), it settles and becomes the globe inside the emblem (the hearts
               sweep in, the ring and grid draw, the olive branches grow: brand Finale), and the end card's words
               form beneath it. Settle it all before the 15 s calm hold. Keep the camera within about 20 degrees
               of level from t_world on (the emblem turns to the camera about the vertical) and moving slowly.
  end card     card="night" (reference 7: the emblem and title over the song's night) or card="pastel"
               (reference 6: light blooms from the emblem into the pastel day; then pass your world settings
               through BK.world(...) so the pastel look is added). No date, time or address (the films play at
               the concert itself).

Every piece is a pure function of time (any frame renders the same in any part of a parallel render).
"""
import numpy as np

from p3d import brand as BR
from p3d.api import lin
from p3d.brand_hearts import heart_points
from p3d.master_brand import SymbolSwirl
from p3d.words import GLOWS, LABELS, Word, place

TAGLINE = "The Words of Mother’s Love That Bring Peace"
NINE = [GLOWS[n] for n in LABELS]          # the nine colours as light (dark ones in their lighter glow)
CONCERT_SKY = dict(base="night", sky_top="#14143c", sky_mid="#30265e", sky_hor="#9a6489",
                   stars=0.85, milky=0.25, clouds=0.16, hills=0.8, hill_height=1.15,
                   hill_color="#211735", water="#17132c", mirror=0.78, mirror_min=0.39,
                   dust=0.0, bokeh=0.0, mist=0.10, ripple=0.16)
DEPTH = 40.0                                # metres ahead of the lens for everything pinned to the picture


def _ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _h(i, salt):
    """A reproducible number in 0..1 for the integer i (the same on every machine)."""
    x = (int(i) * 2654435761 + int(salt) * 40503 + 12345) & 0xFFFFFFFF
    x ^= x >> 15
    x = (x * 2246822519) & 0xFFFFFFFF
    x ^= x >> 13
    return (x & 0xFFFFFF) / float(0x1000000)


class _CardSparkle:
    """The title card's particle hearts (gold and pink, overlapping like the emblem's), its gold rule and its
    shooting stars in the nine colours: all pinned to the picture."""
    wants_camera = True

    def __init__(self, camera, t_in, t_full, t_leave, t_gone, beats=None, heart_y=0.75, rule_y=0.385, n=700,
                 depth=DEPTH, decoration=True):
        self.camera, self.t_in, self.t_full, self.t_leave, self.t_gone = camera, t_in, t_full, t_leave, t_gone
        self.depth, self.k = float(depth), float(depth) / DEPTH
        self.heart_y, self.rule_y, self.decoration = heart_y, rule_y, decoration
        r = np.random.default_rng(31)
        self.hp = heart_points(n, fill=True, seed=4)
        self.scat = r.normal(0.0, 1.0, (2, n, 2))
        self.ph = r.random((2, n))
        self.cols = [np.array([lin(c) for c in ("#F2B25E", "#ffd98a", "#ffe9c4")]),
                     np.array([lin(c) for c in ("#EE62A6", "#f6a0c8", "#EA5A5E")])]
        self.ci = r.integers(0, 3, (2, n))
        self.rule_u = np.linspace(-1.0, 1.0, 120)
        if beats is None:
            beats = np.arange(t_in, t_gone, 0.9)
        self.comets = [b for b in beats if t_in - 0.2 < b < t_gone - 0.8]

    def _cam(self, t, cam):
        return cam if cam is not None else self.camera.state(t)

    def sample(self, t, cam=None):
        if t < self.t_in - 0.5 or t > self.t_gone + 0.5:
            return None
        c = self._cam(t, cam)
        out = []
        form = _ss(self.t_in + 0.2, self.t_full, t)
        go = _ss(self.t_leave, self.t_gone, t)
        # the two hearts: sparkles drift in and settle into the hearts, then scatter again
        D, k = self.depth, self.k
        half_h = D * np.tan(np.radians(c.fov) / 2.0)
        size = 0.13 * 2.0 * half_h
        for j, dx in enumerate((-0.022, 0.022) if self.decoration else ()):
            g = self.hp * size
            spread = (1.0 - form) * 1.8 + go * 1.6
            xy = g + self.scat[j] * size * spread
            cx = 0.5 + dx
            pts = place(c, t, cx, self.heart_y, D)
            r_, u_, _f = c.basis()
            pos = pts[None] + xy[:, 0:1] * r_[None] + xy[:, 1:2] * u_[None]
            tw = 0.7 + 0.3 * np.sin(t * 6.0 + self.ph[j] * 40.0)
            a = (0.35 + 0.65 * form) * (1.0 - go) * tw
            out.append(dict(pos=pos, size=0.05 * k, color=self.cols[j][self.ci[j]], alpha=a, emit=1.6, kind="spark",
                            twinkle=0.5, dof=0.0, fog=0.0, reflect=False))
        # the thin gold rule: it draws out from its middle, then goes to sparkles
        g = _ss(self.t_in + 1.2, self.t_full + 0.8, t)
        show = np.abs(self.rule_u) <= g
        if self.decoration and show.any():
            r_, u_, _f = c.basis()
            o = place(c, t, 0.5, self.rule_y, D)
            w = 0.045 * 2.0 * half_h * c.aspect
            pos = o[None] + (self.rule_u[show] * w)[:, None] * r_[None] + (go * 0.6 * np.sin(self.rule_u[show] * 9.0))[:, None] * u_[None]
            out.append(dict(pos=pos, size=0.035 * k, color=lin("#e8c070"), alpha=(1.0 - go) * 0.9, emit=1.3, kind="soft",
                            dof=0.0, fog=0.0, reflect=False))
        # shooting stars in the nine colours, one on each beat, across the card
        for i, t0 in enumerate(self.comets):
            u = (t - t0) / 1.1
            if not 0.0 <= u <= 1.0:
                continue
            y0 = 0.15 + 0.75 * _h(i, 1)
            x0 = -0.05 if _h(i, 2) < 0.5 else 1.05
            dirx = 1.0 if x0 < 0 else -1.0
            xs = x0 + dirx * (0.25 + 0.5 * u) * np.linspace(0.75, 1.0, 10)
            ys = y0 - 0.06 * u * np.linspace(0.75, 1.0, 10)
            pts = np.array([place(c, t, x, y, D * 1.6) for x, y in zip(xs, ys)])
            col = lin(NINE[i % 9])
            a = np.sin(np.pi * u) * np.linspace(0.0, 1.0, 10)
            out.append(dict(pos=pts[:-1], pos2=pts[1:], size=0.06 * k, color=col, alpha=a[1:], kind="line", dof=0.0,
                            fog=0.0, reflect=False))
            out.append(dict(pos=pts[-1:], size=0.12 * k, color=col * 0.5 + 0.5, alpha=float(a[-1]), emit=2.0, kind="spark",
                            dof=0.0, fog=0.0, reflect=False))
        return out


class Bookends:
    """The shared bookends for one song. camera: the song's Rig; title: the song title (one line, or two lines
    as a list: the second is set in italic beneath, as in reference 1); subtitle: the card's italic line
    under a one-line title (default: the concert's name)."""

    def __init__(self, camera, title, subtitle="The Words of Mother’s Love Healing Concert"):
        self.camera = camera
        self.lines = [title] if isinstance(title, str) else list(title)
        self.title = " ".join(self.lines)
        self.subtitle = subtitle if len(self.lines) == 1 else self.lines[1]
        self.fin = None
        self.fin_globe = True
        self.parts = []          # (name, point set) to add to the scene
        self.promo_hearts = None

    def _add(self, name, ps):
        self.parts.append((name, ps))

    def add_to(self, scene):
        """Adds every planned bookend piece to the scene (call from the song's setup)."""
        if self.fin is not None:
            # the emblem forms on the horizon over the mirror lake: no reflection, or it shows doubled
            self.fin.add_to(scene, name="bookend finale", reflect=False, globe=self.fin_globe)
        if self.promo_hearts is not None:
            from concert_cards import PastelHearts
            scene.add("promo expression hearts", PastelHearts(self.camera, *self.promo_hearts), reflect=False)
        for name, ps in self.parts:
            m = ps.mask() if isinstance(ps, Word) else None
            scene.add(name, ps, reflect=False, mask=m)
            if m is not None:                      # a painted word: its glints and halo as their own set
                scene.add(name + " light", ps.lights, reflect=False)

    # ------------------------------------------------------------------ opening title card
    def title_card(self, t_in=0.8, t_read=3.2, t_leave=13.5, t_gone=15.2, beats=None, depth=DEPTH):
        """The opening card, readable from t_read to t_leave; it dissolves to sparkles by t_gone. depth: metres
        ahead of the lens (smaller for a camera inside a room, so no wall hides it; the card looks the same)."""
        cam = self.camera
        D, q = float(depth), float(depth) / DEPTH
        common = dict(face="screen", camera=cam, arrive="stars", leave="stars")
        self._add("bookend title", Word(label="", lines=[self.lines[0]], font="title", ride=(0.5, 0.56, D),
                                        width=30.0 * q, t_in=t_in, t_read0=t_read, t_read1=t_leave, t_out=t_gone,
                                        color="#fff4e4", glow="#ffd9a0", bright=0.95, halo=0.8, sparkle=0.7,
                                        n=40000, **common))
        self._add("bookend title line", Word(label="", lines=[self.subtitle], ride=(0.5, 0.455, D), width=24.0 * q,
                                             t_in=t_in + 0.5, t_read0=t_read + 0.4, t_read1=t_leave - 0.2,
                                             t_out=t_gone - 0.2, color="#ffe9c4", glow="#ffd9a0", bright=0.85,
                                             halo=0.7, sparkle=0.6, n=30000, **common))
        self._add("bookend title sparkle", _CardSparkle(cam, t_in, t_read, t_leave, t_gone, beats=beats, depth=D))

    def concert_opening(self, scene, beats, lake=True):
        """Draw moving stars and title particles around the shared concert lockups. lake=False leaves out the
        p3d lake's nine lights (for a film whose own world is seen behind the titles)."""
        from concert_cards import LakeLights, TitleDust

        scene.add("concert opening comets",
                  _CardSparkle(self.camera, 0.0, 5.4, 12.0, 14.0, beats=beats, decoration=False), reflect=False)
        scene.add("concert opening letters", TitleDust(self.camera, self.lines), reflect=False)
        if lake:
            scene.add("nine concert lake lights", LakeLights(), fog=False, depth_of_field=False)

    # ------------------------------------------------------------------ corner logo
    def corner(self, windows, depth=DEPTH):
        """The bottom-left signature in each (t0, t1) window (it forms over 1.2 s and leaves at t1). depth as
        for title_card."""
        cam = self.camera
        D, q = float(depth), float(depth) / DEPTH
        for k, (w0, w1) in enumerate(windows):
            self._add("bookend corner logo %d" % k, BR.Logo(
                ride=(0.075, 0.085, D), frac=0.085, camera=cam, t_in=w0, t_full=w0 + 1.2, t_out=w1,
                arrive="gather", paint=1.0, bright=0.42, white=0.42, glow=0.2, sparkle=0.1, n=14000, reflect=False))
            common = dict(face="screen", camera=cam, arrive="stars", leave="stars", reflect=False, label="")
            self._add("bookend corner title %d" % k, Word(
                lines=[self.title], font="title", ride=(0.205, 0.105, D), width=9.0 * q, t_in=w0 + 0.3,
                t_read0=w0 + 1.4, t_read1=w1 - 1.0, t_out=w1, color="#ffffff", glow="#ffe9c4", bright=0.85, halo=0.4,
                sparkle=0.3, n=9000, **common))
            self._add("bookend corner tag %d" % k, Word(
                lines=[TAGLINE], ride=(0.215, 0.07, D), width=10.5 * q, t_in=w0 + 0.5, t_read0=w0 + 1.6,
                t_read1=w1 - 1.0, t_out=w1, color="#ffe9c4", glow="#ffd9a0", bright=0.75, halo=0.3, sparkle=0.3,
                n=8000, **common))

    # ------------------------------------------------------------------ the ending and the end card
    def ending(self, t_world, t_burst, t_logo, t_card, t_settle=None, card="night", dist=300.0, height=0.62,
               radius=None, hold_until=1e9, earth=None, screen=None, promo=False, globe=True,
               card_logo=(0.5, 0.76, 0.19)):
        """The Earth forms at t_world, the nine symbols circle it until t_burst, it becomes the emblem over
        t_logo (whole at t_logo[1]), and the end card's words form over t_card. card: "night" or "pastel".

        Where the Earth is (one of):
          earth=(x, y, z)     a point in the world (metres), with radius= in metres (default 0.075 of the
                              picture's height at that distance, as seen from the camera at t_world)
          screen=(x, y)       a place in the picture at t_world, as shares from the left and the bottom (0..1),
                              `dist` metres ahead of the lens; radius= as a share of the picture's height
          neither             where the camera looks at t_world, `height` of the picture up, `dist` metres away
        globe=False leaves out the p3d Earth: the film's own Earth stands where the emblem's globe forms.
        card_logo=(x, y, size): where the emblem rests on the promo card (shares of the picture; y from the bottom).
        """
        cam = self.camera
        c = cam.state(t_world)
        r_, u_, f_ = c.basis()
        if earth is not None:
            earth = np.asarray(earth, np.float64)
            d = float(np.linalg.norm(earth - np.asarray(c.pos, np.float64)))
            half = d * np.tan(np.radians(c.fov) / 2.0)
            R = radius or 0.075 * 2.0 * half
        else:
            half = dist * np.tan(np.radians(c.fov) / 2.0)
            if screen is not None:
                earth = place(c, t_world, float(screen[0]), float(screen[1]), dist)
                R = (radius or 0.075) * 2.0 * half
            else:
                earth = np.asarray(c.pos, np.float64) + f_ * dist + u_ * (2.0 * height - 1.0) * half
                R = radius or 0.075 * 2.0 * half
        t_settle = t_settle or (t_logo[0] - 0.9, t_burst)
        bloom = dict(t=t_logo[1] + 0.3, dur=1.2) if card == "pastel" else False
        end = (dict(t=(t_logo[1], t_card[1] - 0.5), ride=(card_logo[0], card_logo[1], 14.0), frac=card_logo[2])
               if promo else False)
        timing = dict(heart_l=(0.0, 0.56), heart_r=(0.0, 0.56)) if promo else None
        fin = BR.Finale(pos=tuple(earth), radius=R, camera=cam, look="night", t_world=t_world, spin=6.0,
                        front=-110.0, shrink=0.78, hearts=False, t_settle=t_settle, t_logo=t_logo, bloom=bloom,
                        end=end, timing=timing, n=50000)
        self.fin = fin
        self.fin_globe = globe
        self._add("bookend swirl", SymbolSwirl(tuple(earth), R, LABELS, [BR.EXPRESSION_COLORS[n] for n in LABELS],
                                               t_world + 0.2, t_burst, cam, scale=fin.scale, size=0.52,
                                               orbit=(2.6, 1.65), rise=(-0.2, 0.40), turns=1.5, n=700, life=0.85,
                                               bright=0.85, glow_world=0.55))
        # the end card's words beneath the emblem (in the world, so they stay with it)
        dark = card == "pastel"
        col, glow = ("#3a2a5a", "#ffffff") if dark else ("#fff4e4", "#ffd9a0")
        col2 = "#5a4070" if dark else "#ffe9c4"
        below = earth - u_ * R * 2.35
        below2 = earth - u_ * R * 3.05
        common = dict(face="screen", camera=cam, arrive="stars", leave="stars", reflect=False, label="")
        # on the pastel day the words are painted in their true colour (light alone would vanish on a pale sky)
        if not promo:
            p1 = dict(paint=col, mask_grow=0.6) if dark else {}
            p2 = dict(paint=col2, mask_grow=0.6) if dark else {}
            self._add("bookend card title", Word(
                lines=[self.title], font="title", pos=tuple(below), width=R * 6.2, t_in=t_card[0], t_read0=t_card[1],
                t_read1=hold_until, t_out=hold_until + 3.0, color=col, glow=glow, bright=0.9, halo=0.6, sparkle=0.4,
                n=26000, **common, **p1))
            self._add("bookend card tag", Word(
                lines=[TAGLINE], pos=tuple(below2), width=R * 6.6, t_in=t_card[0] + 0.5, t_read0=t_card[1] + 0.3,
                t_read1=hold_until, t_out=hold_until + 3.0, color=col2, glow=glow, bright=0.8, halo=0.5, sparkle=0.4,
                n=22000, **common, **p2))
        if promo:
            self.promo_hearts = (t_logo[1] + 0.5, hold_until)
        else:
            self._add("bookend card hearts", BR.Hearts(
                "sparkle", n=30, center=tuple(earth - u_ * R * 1.2 + f_ * (-0.2 * dist)),
                box=(R * 9.0, R * 2.5, R * 1.5), size=(R * 0.03, R * 0.06), drift=(0.4, 1.2, 0.0),
                t0=t_logo[1] - 0.6, t1=hold_until + 1.0, fade=1.5, dof=0.0))
        return fin

    def world(self, w):
        """The song's P3D world dict, with the pastel end card's look added when the ending uses it."""
        if self.fin is None:
            return w
        world = self.fin.world(w)
        if self.promo_hearts is not None:
            pastel = world["looks"]["pastel"]
            pastel["water"] = 0.66 * pastel["water"] + 0.34 * lin("#D5A9DC")
            pastel["sky_hor"] = 0.78 * pastel["sky_hor"] + 0.22 * lin("#FFD4A8")
        return world
