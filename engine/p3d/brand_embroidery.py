"""Embroidery in light: any line art (the nine symbols, hearts, the logo's outline) stitched into the sky by a
needle of light with a gold thread (engine/p3d; pure numpy, no graphics context).

Made for Song 8's style test ("The Embroidered Sky", Anthony 2026-12-01), reusable by any song:

  Embroidery(strokes, ...)     a needle runs along the strokes in order and leaves a running stitch of gold
                               thread; behind it the line fills in with its own colour (the satin), and the
                               gold stitches stay on top of it (the couching), so the finished piece reads as
                               a coloured line sewn down with gold
  symbol(name, **kw)           the same for one of the nine expression symbols (brand_symbols strokes), in its
                               exact campaign colour
  logo_outline(parts)          the logo's two hearts and the globe's ring as strokes, in logo units, so an
                               Embroidery can stitch the outline that a Logo then fills (same Place)
  Thread(points, ...)          a loose gold thread hanging between two places (a jump stitch), drawn in as the
                               needle travels and then left glowing softly

Placing is brand.Place (pos, size, facing, face, ...): local units are the strokes' own (a symbol is 1.0 high,
the logo outline is in logo units, also 1.0 high), scaled by `size` metres.

Times: t0 (the needle starts), dur (seconds to stitch everything), hold (seconds whole before it leaves;
None: never), out (seconds to fade). Everything is a pure function of t.
"""
import numpy as np

from . import brand as B
from . import brand_symbols as BS
from .api import lin

GOLD = "#F1C665"          # the logo's gold (brand.LOGO_COLORS["gold"]): the thread


def _ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / max(b - a, 1e-9), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _resample(line, step):
    """A polyline resampled to points about `step` apart (keeps its ends)."""
    p = np.asarray(line, np.float64)
    d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = max(int(np.ceil(d[-1] / step)), 1) + 1
    s = np.linspace(0.0, d[-1], n)
    return np.stack([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], axis=1)


def logo_outline(parts=("heart_l", "heart_r", "ring"), n=120):
    """The logo's outline as strokes in logo units (1.0 high, centred on its box, y up), in sewing order:
    each heart from its tip round its two lobes and back to the tip, then the globe's ring."""
    out = []

    def unit(p):
        p = np.asarray(p, np.float64)
        return np.stack([p[:, 0], p[:, 1] - B.A_YC], axis=1) / B.A_H

    for part in parts:
        if part == "heart_l":
            out.append(unit(B.heart_outline((-0.5, 0.0), n=n)[::-1]))       # mirrored sense: both start upward outward
        elif part == "heart_r":
            out.append(unit(B.heart_outline((0.5, 0.0), n=n)))
        elif part == "ring":
            a = np.radians(np.linspace(-90.0, 270.0, 2 * n))
            out.append(unit(np.stack([B.GC[0] + B.RG * np.cos(a), B.GC[1] + B.RG * np.sin(a)], axis=1)))
        else:
            raise ValueError(f"logo_outline: unknown part {part!r}")
    return out


class Embroidery:
    """Strokes sewn in light. strokes: list of (n, 2) arrays in local units, in the order the needle sews them.

    color    the satin's colour (display hex), filled in just behind the needle
    thread   the stitches' colour (display hex, default the logo's gold)
    width    the line's width as a share of `size`
    stitch   length of one stitch as a share of `size` (a stitch shows, the next is under the cloth)
    fill     (delay, seconds): how long after the needle passes the satin starts, and how long it takes
    bright   overall strength of the light; glint: how bright a fresh stitch flares
    swell    a function of t giving extra brightness (a shimmer on a beat), or None
    needle   True: the needle of light shows while it sews
    """
    wants_camera = True

    def __init__(self, strokes, pos=(0.0, 4.0, 0.0), size=2.0, facing=0.0, face="fixed", tilt=0.0, roll=0.0,
                 ride=None, frac=0.2, place=None, camera=None, t0=0.0, dur=1.0, hold=None, out=1.0, color=GOLD,
                 thread=GOLD, width=0.030, stitch=0.045, fill=(0.10, 0.45), bright=1.0, glint=3.0, swell=None,
                 needle=True, reflect=True, dof=0.0, ease=0.25):
        self.place = place or B.Place(pos=pos, size=size, facing=facing, face=face, tilt=tilt, roll=roll, ride=ride,
                                      frac=frac)
        self.camera = camera
        self.t0, self.dur, self.hold, self.out = float(t0), float(dur), hold, float(out)
        self.c_fill = lin(color)
        self.c_thread = lin(thread)
        self.width, self.stitch = float(width), float(stitch)
        self.fill_delay, self.fill_dur = float(fill[0]), float(fill[1])
        self.bright, self.glint, self.swell = float(bright), float(glint), swell
        self.needle, self.reflect, self.dof, self.ease = needle, reflect, dof, float(ease)
        step = min(self.stitch / 3.0, 0.012)
        segs, sid = [], []
        for k, s in enumerate(strokes):
            r = _resample(s, step)
            segs.append(r)
            sid.append(np.full(len(r), k))
        self.xy = np.vstack(segs)
        self.sid = np.concatenate(sid)
        # arc length along the whole drawing (pen lifts cost nothing): the needle's clock
        d = np.zeros(len(self.xy))
        for k in range(len(segs)):
            ii = np.nonzero(self.sid == k)[0]
            seg = np.r_[0.0, np.cumsum(np.hypot(*np.diff(self.xy[ii], axis=0).T))]
            d[ii] = seg + (d[ii[0] - 1] if ii[0] > 0 else 0.0)
        self.L = float(d[-1])
        self.order = d / max(self.L, 1e-9)
        self.stitch_no = np.floor(d / self.stitch).astype(np.int64)
        # a segment joins point i to i + 1 inside one stroke
        self.seg = np.nonzero(self.sid[:-1] == self.sid[1:])[0]

    # ------------------------------------------------------------------ times
    @property
    def t_full(self):
        return self.t0 + self.dur

    def head(self, t):
        """How far the needle has sewn at t (0..1), easing in and out a little."""
        u = float(np.clip((t - self.t0) / max(self.dur, 1e-6), 0.0, 1.0))
        e = self.ease
        if e <= 0.0:
            return u
        lin_u = u
        smooth = u * u * (3.0 - 2.0 * u)
        return (1.0 - e) * lin_u + e * smooth

    def passed(self, t):
        """The time the needle passed each point (array)."""
        # invert head(): sample it finely
        ts = np.linspace(self.t0, self.t_full, 256)
        hs = np.array([self.head(x) for x in ts])
        return np.interp(self.order, hs, ts)

    def gain(self, t):
        if t < self.t0 - 0.05:
            return 0.0
        if self.hold is None:
            return 1.0
        return 1.0 - float(_ss(self.t_full + self.hold, self.t_full + self.hold + self.out, t))

    def _cam(self, t, cam):
        if cam is not None or self.camera is None:
            return cam
        return self.camera.state(t) if hasattr(self.camera, "state") else self.camera(t)

    def world(self, t, xy, cam=None):
        c, r, u, n, s = self.place.frame(t, self._cam(t, cam))
        return c[None, :] + s * (xy[:, 0:1] * r[None, :] + xy[:, 1:2] * u[None, :]), s, n

    def needle_at(self, t, cam=None):
        """Where the needle is at t, in the world."""
        h = self.head(t)
        j = int(np.clip(np.searchsorted(self.order, h), 0, len(self.xy) - 1))
        return self.world(t, self.xy[j:j + 1], cam)[0][0]

    def start(self, t=0.0, cam=None):
        return self.world(t, self.xy[:1], cam)[0][0]

    def end(self, t=0.0, cam=None):
        return self.world(t, self.xy[-1:], cam)[0][0]

    # ------------------------------------------------------------------ drawing
    def sample(self, t, cam=None):
        g = self.gain(t)
        if g <= 0.003:
            return None
        if not hasattr(self, "_tp"):
            self._tp = self.passed(0.0)
        tp = self._tp
        pos, s, nrm = self.world(t, self.xy, cam)
        sw = 1.0 + (float(self.swell(t)) if self.swell is not None else 0.0)
        a, b = self.seg, self.seg + 1
        done = tp[b] <= t
        out = []
        # the satin: the line in its own colour, filling in just behind the needle
        fk = np.clip((t - tp[a] - self.fill_delay) / max(self.fill_dur, 1e-6), 0.0, 1.0)
        fk = fk * fk * (3.0 - 2.0 * fk)
        on = done & (fk > 0.003)
        if on.any():
            ia, ib = a[on], b[on]
            out.append(dict(pos=pos[ia], pos2=pos[ib], size=s * self.width, size2=s * self.width,
                            alpha=fk[on] * g, alpha2=fk[on] * g, color=self.c_fill * 1.25 * self.bright * sw,
                            kind="ribbon", dof=self.dof, reflect=self.reflect, streak=0.0))
            out.append(dict(pos=pos[ia], pos2=pos[ib], size=s * self.width * 3.2, size2=s * self.width * 3.2,
                            alpha=0.10 * fk[on] * g, alpha2=0.10 * fk[on] * g, color=self.c_fill * self.bright * sw,
                            kind="ribbon", dof=self.dof, reflect=self.reflect, streak=0.0))
        # the gold stitches: every other stitch shows; a fresh one flares, then settles
        show = done & (self.stitch_no[a] % 2 == 0)
        if show.any():
            ia, ib = a[show], b[show]
            age = t - tp[ib]
            flare = 1.0 + self.glint * np.exp(-np.maximum(age, 0.0) / 0.18)
            lift = (s * 0.004) * nrm[None, :]                 # a hair in front of the satin
            out.append(dict(pos=pos[ia] + lift, pos2=pos[ib] + lift, size=s * self.width * 0.55,
                            size2=s * self.width * 0.55, alpha=0.95 * g, alpha2=0.95 * g,
                            color=self.c_thread * 1.6 * self.bright * sw, emit=flare, kind="ribbon", dof=self.dof,
                            reflect=self.reflect, streak=0.0))
        h = self.head(t)
        if self.needle and 0.0 < h < 1.0:
            nd = self.needle_at(t, cam)[None, :]
            out.append(dict(pos=nd, size=s * 0.045, color=lin("#fff4dc") * 1.6, alpha=g, emit=5.0, kind="spark",
                            twinkle=0.3, dof=self.dof, reflect=self.reflect))
            out.append(dict(pos=nd, size=s * 0.32, color=self.c_thread, alpha=0.20 * g, kind="soft", dof=1.0,
                            reflect=self.reflect))
        return out


def symbol(name, **kw):
    """One of the nine expression symbols embroidered: its strokes, in its exact campaign colour."""
    nm = BS._name(name)
    kw.setdefault("color", B.EXPRESSION_COLORS[nm])
    return Embroidery(BS.strokes(nm), **kw)


class Thread:
    """A loose thread of light hanging from `a` to `b` (world points, or functions of t), sagging by `sag`
    metres. It is drawn in from `a` toward `b` between t0 and t1 (the needle travelling), then stays with
    `rest` of its light. gain(t) and `out` fade it like an Embroidery."""
    wants_camera = False

    def __init__(self, a, b, t0, t1, sag=0.6, color=GOLD, width=0.03, rest=0.35, hold=None, out=1.0, n=40,
                 swell=None, reflect=True):
        self.a, self.b, self.t0, self.t1 = a, b, float(t0), float(t1)
        self.sag, self.col, self.width, self.rest = float(sag), lin(color), float(width), float(rest)
        self.hold, self.out, self.n, self.swell, self.reflect = hold, float(out), int(n), swell, reflect

    def _p(self, v, t):
        return np.asarray(v(t) if callable(v) else v, np.float64)

    def gain(self, t):
        if t < self.t0:
            return 0.0
        if self.hold is None:
            return 1.0
        return 1.0 - float(_ss(self.t1 + self.hold, self.t1 + self.hold + self.out, t))

    def sample(self, t):
        g = self.gain(t)
        if g <= 0.003:
            return None
        a, b = self._p(self.a, t), self._p(self.b, t)
        u = np.linspace(0.0, 1.0, self.n)
        p = a[None, :] + (b - a)[None, :] * u[:, None]
        p[:, 1] -= self.sag * 4.0 * u * (1.0 - u)
        k = float(np.clip((t - self.t0) / max(self.t1 - self.t0, 1e-6), 0.0, 1.0))
        m = max(int(np.ceil(k * (self.n - 1))), 1)
        fresh = 1.0 - float(_ss(self.t1, self.t1 + 0.8, t))
        alpha = g * (self.rest + (1.0 - self.rest) * fresh)
        sw = 1.0 + (float(self.swell(t)) if self.swell is not None else 0.0)
        return dict(pos=p[:m], pos2=p[1:m + 1], size=self.width, size2=self.width, alpha=alpha, alpha2=alpha,
                    color=self.col * 1.2 * sw, kind="ribbon", streak=0.0, reflect=self.reflect)
