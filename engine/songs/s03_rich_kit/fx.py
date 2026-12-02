"""Song 03 living detail, each piece moved by the music (December 2, 2026).

Every class is a p3d point set (sample(t) or sample(t, cam) -> batches; see engine/p3d/api.py) and a pure
function of t, so any frame renders the same on any machine. `clock(t)` is the film's own time for drifting
things (it slows almost to a stop in the grand pause); `sig` arguments are functions of t, usually built from
the music reaction layer (react.MusicReact).
"""
import numpy as np

from p3d import brand as BR

TAU = 2 * np.pi
ONE = lambda t: 1.0           # noqa: E731
ZERO = lambda t: 0.0          # noqa: E731


def _ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _cols(colors, n, rng):
    c = np.array([BR.lin(x) for x in colors])
    return c[rng.integers(0, len(c), n)]


class Field:
    """Things floating in a box of air: dust, fireflies, petals, bokeh. They drift (wrapping round inside the
    box), sway, and react: `level(t)` scales their light and how many show, `glint(t)` makes a random share of
    them flash (cymbals, harp), `size_k(t)` breathes their size (beats)."""

    def __init__(self, center, box, n, colors, size=(0.03, 0.08), drift=(0.1, 0.05, 0.0), sway=0.3, kind="soft",
                 level=ONE, glint=ZERO, glint_share=0.3, size_k=ONE, bright=1.0, clock=None, seed=0, twinkle=0.3,
                 alpha=0.8, dof=True, fog=True, show=None):
        rng = np.random.default_rng(seed)
        self.c, self.box = np.asarray(center, float), np.asarray(box, float)
        self.base = rng.random((n, 3))
        self.ph = rng.random(n) * TAU
        self.sp = 0.6 + 0.8 * rng.random(n)
        self.size = size[0] + (size[1] - size[0]) * rng.random(n) ** 2
        self.col = _cols(colors, n, rng)
        self.order = rng.random(n)                 # which ones show first when level is low
        self.gl = rng.random(n) < glint_share
        self.glseed = rng.random(n)
        self.drift, self.sway = np.asarray(drift, float), sway
        self.kind, self.level, self.glint, self.size_k = kind, level, glint, size_k
        self.bright, self.clock, self.twinkle, self.alpha0 = bright, clock or (lambda t: t), twinkle, alpha
        self.dof, self.fog, self.show = dof, fog, show
        self.rot = rng.random((n, 2)) * TAU

    def sample(self, t):
        s = float(self.show(t)) if self.show is not None else 1.0
        if s <= 0.003:
            return None
        lv = float(self.level(t))
        tc = self.clock(t)
        p = self.base + (self.drift / self.box)[None, :] * tc * self.sp[:, None]
        p = (p % 1.0) - 0.5
        pos = self.c + p * self.box
        pos[:, 0] += self.sway * np.sin(0.35 * tc * self.sp + self.ph)
        pos[:, 1] += 0.5 * self.sway * np.sin(0.27 * tc * self.sp + 2.0 * self.ph)
        # fade near the box edges so wrapping is never seen
        edge = np.min(np.minimum(p + 0.5, 0.5 - p) / 0.08, axis=1).clip(0, 1)
        vis = _ss(0.0, 0.25, lv * 1.15 - self.order * 0.85)
        g = float(self.glint(t))
        flash = 1.0 + 3.0 * g * self.gl * (0.5 + 0.5 * np.sin(self.glseed * 40.0 + t * 3.0)) ** 2
        a = self.alpha0 * s * edge * vis * flash
        b = dict(pos=pos.astype(np.float32), size=(self.size * float(self.size_k(t))).astype(np.float32),
                 color=self.col * self.bright * (0.55 + 0.45 * lv), alpha=a.astype(np.float32), kind=self.kind,
                 twinkle=self.twinkle, dof=self.dof, fog=self.fog)
        if self.kind in ("petal", "flake"):
            b["rot"] = np.stack([self.rot[:, 0] + 0.6 * tc * self.sp, self.rot[:, 1] + 0.9 * tc * self.sp],
                                axis=1).astype(np.float32)
        return b


class River:
    """The memory river: a long flowing band of golden motes across the sky, far back. The strings' loudness
    feeds it (brighter, wider, faster); each violin and harp hit sends a bright runner along it."""

    def __init__(self, a, b, n=1800, width=1.4, amp=1.6, waves=1.5, colors=("#F1C665", "#F7DCA0", "#EF9038"),
                 level=ONE, swell=ZERO, runners=(), runner_speed=0.18, runner_color="#FFF2D2", clock=None,
                 show=ONE, seed=3, size=0.07, flow=ZERO):
        rng = np.random.default_rng(seed)
        self.a, self.b = np.asarray(a, float), np.asarray(b, float)
        self.u0 = rng.random(n)
        self.off = rng.normal(0, 1, (n, 2))
        self.sp = 0.7 + 0.6 * rng.random(n)
        self.col = _cols(colors, n, rng)
        self.size = size * (0.5 + rng.random(n))
        self.n, self.width, self.amp, self.waves = n, width, amp, waves
        self.level, self.swell, self.clock, self.show = level, swell, clock or (lambda t: t), show
        self.flow = flow          # extra distance already flowed (an integral over time): accents speed it smoothly
        self.runners = np.asarray(runners, float).reshape(-1, 2)    # (time, strength)
        self.rs, self.rcol = runner_speed, BR.lin(runner_color)

    def point(self, u, tc, off=None):
        d = self.b - self.a
        p = self.a[None, :] + u[:, None] * d[None, :]
        y = self.amp * np.sin(TAU * (self.waves * u + 0.02 * tc)) + 0.4 * self.amp * np.sin(TAU * (2.7 * u - 0.031 * tc))
        p[:, 1] += y
        if off is not None:
            p[:, 1] += off[:, 0] * self.width * 0.35
            p[:, 2] += off[:, 1] * self.width
        return p

    def sample(self, t):
        s = float(self.show(t))
        if s <= 0.003:
            return None
        tc = self.clock(t)
        lv, sw = float(self.level(t)), float(self.swell(t))
        u = (self.u0 + 0.012 * self.sp * (tc + float(self.flow(t)))) % 1.0
        pos = self.point(u, tc, self.off * (1.0 + 0.5 * sw))
        edge = _ss(0.0, 0.08, u) * _ss(1.0, 0.92, u)
        a = s * edge * (0.35 + 0.65 * lv)
        out = [dict(pos=pos.astype(np.float32), size=self.size.astype(np.float32), color=self.col * (0.6 + 0.8 * lv),
                    alpha=a.astype(np.float32), kind="soft", twinkle=0.4)]
        # runners: a bright head with a tail, travelling along the river from its start
        live = self.runners[(self.runners[:, 0] <= t) & (self.runners[:, 0] > t - 1.0 / self.rs)]
        if len(live):
            k = 14
            heads = (t - live[:, 0]) * self.rs
            uu = (heads[:, None] - np.linspace(0, 0.05, k)[None, :]).ravel()
            ok = (uu > 0) & (uu < 1)
            st = np.repeat(live[:, 1], k)[ok]
            fall = np.tile(np.linspace(1, 0.1, k), len(live))[ok]
            pp = self.point(uu[ok], tc)
            out.append(dict(pos=pp.astype(np.float32), size=np.float32(0.16), color=self.rcol * 2.2,
                            alpha=(s * st * fall).astype(np.float32), kind="soft"))
        return out


class Rings:
    """A ring of light that spreads from a centre on each hit (timpani and deep drums): the heartbeat of the
    memory. hits: (time, strength) rows; center: a point or function of t."""

    wants_camera = True

    def __init__(self, hits, center, radius=(0.4, 6.0), life=1.6, n=160, color="#F7C873", gain=ONE, show=ONE,
                 size=0.09):
        self.h = np.asarray(hits, float).reshape(-1, 2)
        self.center, self.r, self.life, self.n = center, radius, life, n
        self.col, self.gain, self.show, self.size = BR.lin(color), gain, show, size
        self.ang = np.linspace(0, TAU, n, endpoint=False)

    def sample(self, t, cam=None):
        s = float(self.show(t))
        live = self.h[(self.h[:, 0] <= t) & (self.h[:, 0] > t - self.life)]
        if s <= 0.003 or not len(live) or cam is None:
            return None
        r, u, _f = cam.basis()
        c = np.asarray(self.center(t) if callable(self.center) else self.center, float)
        pos, al = [], []
        for ht, st in live:
            k = (t - ht) / self.life
            rad = self.r[0] + (self.r[1] - self.r[0]) * (1 - (1 - k) ** 2.2) * (0.6 + 0.4 * st)
            ring = c + rad * (np.cos(self.ang)[:, None] * r + 0.62 * np.sin(self.ang)[:, None] * u)
            pos.append(ring)
            al.append(np.full(self.n, st * (1 - k) ** 1.5 * s * float(self.gain(t))))
        return dict(pos=np.vstack(pos).astype(np.float32), size=np.float32(self.size), color=self.col * 1.6,
                    alpha=np.concatenate(al).astype(np.float32), kind="soft", fog=0.3)


class Bursts:
    """Sparks thrown out from a place at each hit (snare, piano accents, big moments): they fly, slow, fall a
    little and fade. hits: (time, strength); where(i, t_hit) -> the place for the i-th hit."""

    def __init__(self, hits, where, n=40, speed=2.2, life=1.3, colors=("#FFE3A3", "#F1C665", "#E25F70"),
                 gravity=0.6, show=ONE, size=0.05, seed=5):
        self.h = np.asarray(hits, float).reshape(-1, 2)
        self.where, self.n, self.speed, self.life, self.g, self.show, self.size = where, n, speed, life, gravity, show, size
        rng = np.random.default_rng(seed)
        v = rng.normal(0, 1, (n, 3))
        self.v = v / np.linalg.norm(v, axis=1, keepdims=True) * (0.4 + 0.6 * rng.random((n, 1)))
        self.col = _cols(colors, n, rng)

    def sample(self, t):
        s = float(self.show(t))
        idx = np.nonzero((self.h[:, 0] <= t) & (self.h[:, 0] > t - self.life))[0]
        if s <= 0.003 or not len(idx):
            return None
        pos, al, col = [], [], []
        for i in idx:
            ht, st = self.h[i]
            dt = t - ht
            c = np.asarray(self.where(int(i), ht), float)
            travel = self.speed * st * (1 - np.exp(-dt * 2.5)) / 2.5
            p = c + self.v * travel
            p[:, 1] -= 0.5 * self.g * dt * dt
            pos.append(p)
            al.append(np.full(self.n, st * s * (1 - dt / self.life) ** 1.4))
            col.append(self.col)
        return dict(pos=np.vstack(pos).astype(np.float32), size=np.float32(self.size), color=np.vstack(col) * 2.0,
                    alpha=np.concatenate(al).astype(np.float32), kind="soft", fog=0.3)


class Rain:
    """Fine warm rain (Her hidden pain) or wind-driven streaks (the storm): line segments falling through a box.
    amount(t) 0..1 how much falls; wind(t) sideways speed; gust(t) extra (snare and strings hits)."""

    def __init__(self, center, box, n=1400, speed=7.0, length=0.35, amount=ONE, wind=ZERO, gust=ZERO,
                 color="#E9C9A6", bright=0.5, clock=None, seed=11, horizontal=False):
        rng = np.random.default_rng(seed)
        self.c, self.box = np.asarray(center, float), np.asarray(box, float)
        self.p = rng.random((n, 3))
        self.sp = 0.7 + 0.6 * rng.random(n)
        self.order = rng.random(n)
        self.speed, self.len, self.amount, self.wind, self.gust = speed, length, amount, wind, gust
        self.col, self.bright = BR.lin(color), bright
        self.clock, self.hz = clock or (lambda t: t), horizontal

    def _drift(self, t, rate=60.0):
        """How far the wind has carried the rain by t: the wind (with its gusts) summed over time on a fixed
        60 per second grid, so a gust speeds the drops up instead of moving the whole field at once."""
        if not hasattr(self, "_cum"):
            g = np.arange(0.0, 400.0, 1.0 / rate)
            v = np.array([float(self.wind(x)) + 2.5 * float(self.gust(x)) for x in g])
            self._cum = (g, np.concatenate([[0.0], np.cumsum(v[:-1]) / rate]))
        g, c = self._cum
        return float(np.interp(t, g, c))

    def sample(self, t):
        am = float(self.amount(t))
        if am <= 0.003:
            return None
        tc = self.clock(t)
        w = float(self.wind(t)) + 2.5 * float(self.gust(t))
        q = self.p.copy()
        if self.hz:
            q[:, 0] = (q[:, 0] + tc * self.speed * self.sp / self.box[0]) % 1.0
            q[:, 1] = (q[:, 1] + 0.05 * np.sin(tc * 0.7 + q[:, 2] * 9)) % 1.0
        else:
            q[:, 1] = (q[:, 1] - tc * self.speed * self.sp / self.box[1]) % 1.0
            q[:, 0] = (q[:, 0] + self._drift(t) * 0.3 / self.box[0]) % 1.0
        pos = self.c + (q - 0.5) * self.box
        if self.hz:
            d = np.stack([np.full(len(q), 1.0), 0.05 * np.ones(len(q)), np.zeros(len(q))], axis=1)
        else:
            d = np.stack([np.full(len(q), w / self.speed), -np.ones(len(q)), np.zeros(len(q))], axis=1)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        L = self.len * self.sp * (1.0 + 0.8 * float(self.gust(t)))
        edge = np.min(np.minimum(q, 1 - q) / 0.06, axis=1).clip(0, 1)
        a = (self.order < am).astype(float) * edge * 0.7
        return dict(pos=pos.astype(np.float32), pos2=(pos - d * L[:, None]).astype(np.float32),
                    size=np.float32(0.012), color=self.col * self.bright, alpha=a.astype(np.float32),
                    alpha2=np.zeros(len(a), np.float32), kind="line", fog=0.6)


class Shaft:
    """Light answering from above: a soft column of light and motes rising up it (the prayer goes up)."""

    def __init__(self, base, height=14.0, radius=1.4, n=500, amount=ONE, color="#E8D6FF", core="#FFF3DA", clock=None,
                 seed=13):
        rng = np.random.default_rng(seed)
        self.base, self.h, self.r = np.asarray(base, float), height, radius
        self.p = rng.random((n, 3))
        self.amount, self.col, self.core = amount, BR.lin(color), BR.lin(core)
        self.clock = clock or (lambda t: t)
        self.glow_y = np.linspace(0, 1, 40)

    def sample(self, t):
        am = float(self.amount(t))
        if am <= 0.003:
            return None
        tc = self.clock(t)
        q = self.p.copy()
        q[:, 1] = (q[:, 1] + 0.05 * tc) % 1.0
        ang, rr = q[:, 0] * TAU, np.sqrt(q[:, 2]) * self.r
        pos = self.base + np.stack([np.cos(ang) * rr, q[:, 1] * self.h, np.sin(ang) * rr * 0.5], axis=1)
        fade = _ss(0, 0.1, q[:, 1]) * _ss(1.0, 0.7, q[:, 1])
        col = self.base + np.stack([np.zeros(40), self.glow_y * self.h, np.zeros(40)], axis=1)
        return [dict(pos=pos.astype(np.float32), size=np.float32(0.06), color=self.col * 1.6,
                     alpha=(am * fade * 0.8).astype(np.float32), kind="soft"),
                dict(pos=col.astype(np.float32), size=np.float32(self.r * 1.6), color=self.core * 0.05,
                     alpha=(am * _ss(1.0, 0.3, self.glow_y)).astype(np.float32), kind="soft", fog=0.3)]


class Glow:
    """One soft orb of light (a small flame held in the hands, a heart's warmth): its size and light follow
    `level(t)` (and its flicker the timpani: a heartbeat)."""

    def __init__(self, where, size=0.5, color="#FFD59A", level=ONE, n=60, seed=17):
        rng = np.random.default_rng(seed)
        self.where, self.size, self.col, self.level = where, size, BR.lin(color), level
        self.off = rng.normal(0, 0.18, (n, 3))
        self.sz = size * (0.3 + 0.7 * rng.random(n))

    def sample(self, t):
        lv = float(self.level(t))
        if lv <= 0.003:
            return None
        c = np.asarray(self.where(t), float)
        pos = c + self.off * self.size * (0.8 + 0.4 * lv)
        return [dict(pos=pos.astype(np.float32), size=(self.sz * (0.7 + 0.5 * lv)).astype(np.float32),
                     color=self.col * 0.6 * lv, alpha=np.float32(0.8), kind="soft", fog=0.2),
                dict(pos=c[None, :].astype(np.float32), size=np.float32(self.size * 0.35), color=self.col * 3.0 * lv,
                     alpha=np.float32(1.0), kind="soft", fog=0.2)]


class Drawing:
    """A campaign symbol drawn large in light, without a frame (Her warm hands round a heart): it draws itself
    in, glows with `level(t)` and breathes with `pulse(t)`."""

    wants_camera = True

    def __init__(self, symbol, where, size, t_in, t_out, draw=2.5, fade=2.0, color=None, level=ONE, pulse=ZERO,
                 n=2600, seed=19):
        from p3d import words as PW
        sp = BR.symbol_points(symbol, n, seed=seed)
        self.xy, self.order = sp["xy"] - sp["xy"].mean(axis=0), sp["order"]
        self.where, self.size, self.t_in, self.t_out, self.draw, self.fade = where, size, t_in, t_out, draw, fade
        self.col = BR.lin(color or PW.COLORS.get(symbol, "#F1C665"))
        self.level, self.pulse = level, pulse
        rng = np.random.default_rng(seed)
        self.jit = rng.normal(0, 0.01, self.xy.shape)

    def sample(self, t, cam=None):
        if t < self.t_in or t > self.t_out or cam is None:
            return None
        k = float(_ss(self.t_in, self.t_in + self.draw, t))
        out = float(1 - _ss(self.t_out - self.fade, self.t_out, t))
        vis = (self.order <= k * 1.02).astype(float) * out
        r, u, _f = cam.basis()
        c = np.asarray(self.where(t), float)
        sc = self.size * (1.0 + 0.05 * float(self.pulse(t)))
        q = (self.xy + self.jit) * sc
        pos = c + q[:, :1] * r + q[:, 1:2] * u
        lv = float(self.level(t))
        return [dict(pos=pos.astype(np.float32), size=np.float32(0.022 * self.size), color=self.col * (1.2 + 1.5 * lv),
                     alpha=vis.astype(np.float32), kind="soft", fog=0.3),
                dict(pos=pos[::6].astype(np.float32), size=np.float32(0.12 * self.size), color=self.col * 0.06 * (1 + lv),
                     alpha=vis[::6].astype(np.float32), kind="soft", fog=0.3)]


def warp_clock(slow_from, slow_to, rate=0.12, ease=0.5):
    """The film's own clock: real time, except that it nearly stops between slow_from and slow_to (the grand
    pause: everything holds its breath), easing in and out over `ease` seconds."""
    def clock(t):
        t = float(t)

        def integral(x):
            # integral of the rate from 0 to x: rate(x) = 1 - (1 - rate) * window(x)
            a0, a1, b0, b1 = slow_from - ease, slow_from, slow_to, slow_to + ease
            def win_int(y):
                y = min(max(y, a0), b1)
                if y <= a1:
                    u = (y - a0) / ease
                    return ease * (u * u * u - 0.5 * u ** 4)          # integral of smoothstep 3u^2-2u^3
                s = ease * 0.5
                if y <= b0:
                    return s + (y - a1)
                u = (y - b0) / ease
                return s + (b0 - a1) + ease * (u - (u ** 3 - 0.5 * u ** 4))
            return x - (1 - rate) * win_int(x)
        return integral(t)
    return clock


class ShootingStars:
    """Shooting stars in the campaign's nine colours, each launched on a measured hit: a bright head with a
    fading tail crossing the sky. hits: (time, strength) rows; colors cycle."""

    def __init__(self, hits, start, span=(14.0, -3.0, 0.0), life=1.3, colors=None, k=26, seed=61):
        from p3d import words as PW
        self.h = np.asarray(hits, float).reshape(-1, 2)
        rng = np.random.default_rng(seed)
        self.start = [np.asarray(start(i), float) + rng.normal(0, 1.0, 3) * (3.0, 1.0, 2.0) for i in range(len(self.h))]
        self.vel = [np.asarray(span, float) * (0.8 + 0.4 * rng.random()) * (1 if i % 2 == 0 else -1) * np.array([1, 1, 1])
                    for i in range(len(self.h))]
        cols = colors or PW.NINE
        self.col = [BR.lin(cols[i % len(cols)]) for i in range(len(self.h))]
        self.life, self.k = life, k

    def sample(self, t):
        idx = np.nonzero((self.h[:, 0] <= t) & (self.h[:, 0] > t - self.life))[0]
        if not len(idx):
            return None
        pos, pos2, al, col = [], [], [], []
        for i in idx:
            u = (t - self.h[i, 0]) / self.life
            v = self.vel[i]
            head = self.start[i] + v * u
            tail = head - v * 0.22
            pos.append(head)
            pos2.append(tail)
            al.append(self.h[i, 1] * np.sin(np.pi * min(u * 1.3, 1.0)) ** 0.6)
            col.append(self.col[i])
        a = np.asarray(al, np.float32)
        return [dict(pos=np.array(pos, np.float32), pos2=np.array(pos2, np.float32), size=np.float32(0.05),
                     color=np.array(col) * 2.5, alpha=a, alpha2=np.zeros(len(a), np.float32), kind="line", fog=0.2),
                dict(pos=np.array(pos, np.float32), size=np.float32(0.14), color=np.array(col) * 3.0, alpha=a,
                     kind="soft", fog=0.2)]
