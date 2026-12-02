"""Song 9 rich film: point sets that are triggered and shaped by the music (engine/music_react_s09.py).

Every class here is a pure function of time (any frame renders on its own). Hit-driven sets look up the hits
that are alive at t (born within their life) and draw each one from its own seeded randomness, so the same hit
always lands in the same place. Colours are painted (`paint`) so they hold their hue on the bright day sky.
"""
import numpy as np

from p3d.api import lin, show

NINE = ["#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6", "#9E6AF6", "#EE62A6", "#364E96"]
NINE_SOFT = ["#F28A8D", "#F5C487", "#F8DA74", "#86CC86", "#8CC6FB", "#8C9BF8", "#B693F8", "#F28CBC", "#7083C6"]


def _rng(k, salt):
    return np.random.default_rng((int(k) * 7919 + salt * 104729) & 0x7FFFFFFF)


def _alive(times, strengths, t, life, gate=None):
    m = (times <= t + 1e-4) & (times > t - life)          # a hit on a frame is alive on that frame
    idx = np.nonzero(m)[0]
    if gate is not None:
        idx = [i for i in idx if gate(times[i]) > 0.01]
    return idx


class HitRipples:
    """A ring of light on the lake for each hit: it opens out from where it lands and fades (drums, timpani).
    region: (x0, x1, z0, z1) on the water; speed m/s; life s."""

    def __init__(self, times, strengths, region, colors=NINE, speed=2.6, life=2.4, n=180, size=0.10, min_s=0.25,
                 gate=None, salt=1, width=1.0, alpha=0.9, paint=0.75):
        m = np.asarray(strengths) >= min_s
        self.t, self.s = np.asarray(times)[m], np.asarray(strengths)[m]
        self.region, self.colors = region, [show(c) for c in colors]
        self.speed, self.life, self.n, self.size, self.gate, self.salt = speed, life, n, size, gate, salt
        self.width, self.alpha, self.paint = width, alpha, paint

    def sample(self, t):
        out = []
        x0, x1, z0, z1 = self.region
        for i in _alive(self.t, self.s, t, self.life, self.gate):
            r = _rng(i, self.salt)
            cx, cz = r.uniform(x0, x1), r.uniform(z0, z1)
            dt = max(t - self.t[i], 0.0)
            g = self.gate(self.t[i]) if self.gate else 1.0
            rad = 0.25 + self.speed * dt * (0.7 + 0.6 * self.s[i])
            a = np.linspace(0, 2 * np.pi, self.n, endpoint=False) + r.uniform(0, 1)
            fade = np.exp(-dt / (0.35 * self.life))              # full on the hit's own frame
            col = self.colors[r.integers(len(self.colors))]
            pos = np.stack([cx + rad * np.cos(a), np.full(self.n, 0.03), cz + rad * np.sin(a) * 0.9], 1)
            out.append(dict(pos=pos, size=self.size * self.width * (1 + 0.6 * self.s[i]), color=col * 1.4,
                            alpha=self.alpha * fade * self.s[i] * g, kind="soft", reflect=False, paint=self.paint,
                            fog=0.4))
        return out


class HitBurst:
    """A small burst of points for each hit, born at a hashed place in a box and drifting outward and up:
    glints for the piano, hearts for the melody, sparks for bells. box: (cx, cy, cz, sx, sy, sz)."""

    def __init__(self, times, strengths, box, kind="spark", colors=NINE, per=14, life=1.2, spread=0.6, rise=0.4,
                 size=0.10, min_s=0.2, gate=None, salt=2, emit=1.5, paint=0.6, alpha=1.0, gravity=0.0, dof=1.0,
                 tumble=True):
        m = np.asarray(strengths) >= min_s
        self.t, self.s = np.asarray(times)[m], np.asarray(strengths)[m]
        self.box, self.kind, self.colors = np.asarray(box, float), kind, [show(c) for c in colors]
        self.per, self.life, self.spread, self.rise, self.size = per, life, spread, rise, size
        self.gate, self.salt, self.emit, self.paint, self.alpha, self.gravity = gate, salt, emit, paint, alpha, gravity
        self.dof, self.tumble = dof, tumble

    def sample(self, t):
        P, C, A, S, R = [], [], [], [], []
        cx, cy, cz, sx, sy, sz = self.box
        for i in _alive(self.t, self.s, t, self.life, self.gate):
            r = _rng(i, self.salt)
            c = np.array([cx + r.uniform(-sx, sx), cy + r.uniform(-sy, sy), cz + r.uniform(-sz, sz)])
            k = max(1, int(round(self.per * (0.4 + 0.6 * self.s[i]))))
            d = r.normal(size=(k, 3))
            d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
            sp = r.uniform(0.4, 1.0, k)[:, None]
            dt = max(t - self.t[i], 0.0)
            u = dt / self.life
            ease = 1 - (1 - min(u, 1.0)) ** 3
            p = c + d * sp * self.spread * ease + np.array([0, self.rise * dt - 0.5 * self.gravity * dt * dt, 0])
            g = self.gate(self.t[i]) if self.gate else 1.0
            a = (1 - u) ** 1.5 * (0.5 + 0.5 * self.s[i]) * g     # brightest on the hit's own frame
            P.append(p)
            C.append(np.repeat(self.colors[r.integers(len(self.colors))][None], k, 0))
            A.append(np.full(k, a))
            S.append(self.size * r.uniform(0.6, 1.3, k) * (1.0 + 0.4 * (1 - u)))
            R.append(np.stack([r.uniform(-0.5, 0.5, k) + (dt * r.uniform(-1, 1, k) if self.tumble else 0),
                               dt * r.uniform(-2, 2, k) if self.tumble else np.zeros(k)], 1))
        if not P:
            return []
        return dict(pos=np.concatenate(P), color=np.concatenate(C) * 1.2, alpha=self.alpha * np.concatenate(A),
                    size=np.concatenate(S), rot=np.concatenate(R), kind=self.kind, emit=self.emit, paint=self.paint,
                    reflect=True, fog=0.5, dof=self.dof, twinkle=0.3 if self.kind == "spark" else 0.0)


class HitColumns:
    """A tall soft column of light standing up from the horizon for each strong low hit (timpani, low brass),
    with a bright foot; it rises and fades. xs: (x0, x1) along the far shore at depth z."""

    def __init__(self, times, strengths, xs=(-60.0, 60.0), z=-120.0, height=(18.0, 40.0), colors=NINE_SOFT,
                 life=1.6, min_s=0.45, gate=None, salt=3, n=160, width=1.6):
        m = np.asarray(strengths) >= min_s
        self.t, self.s = np.asarray(times)[m], np.asarray(strengths)[m]
        self.xs, self.z, self.h, self.colors = xs, z, height, [show(c) for c in colors]
        self.life, self.gate, self.salt, self.n, self.width = life, gate, salt, n, width

    def sample(self, t):
        out = []
        for i in _alive(self.t, self.s, t, self.life, self.gate):
            r = _rng(i, self.salt)
            x = r.uniform(*self.xs)
            dt = max(t - self.t[i], 0.0)
            u = dt / self.life
            top = self.h[0] + (self.h[1] - self.h[0]) * self.s[i]
            y = np.linspace(0, top * min(1.0, 0.35 + dt / 0.25), self.n)
            jitter = r.normal(0, 0.15, self.n)
            pos = np.stack([x + jitter * self.width, y, np.full(self.n, self.z + r.uniform(-20, 20))], 1)
            g = self.gate(self.t[i]) if self.gate else 1.0
            a = (1 - u) ** 2 * self.s[i] * g * (1 - y / (top + 1e-6)) ** 0.7
            out.append(dict(pos=pos, size=self.width * 1.6, color=self.colors[r.integers(len(self.colors))] * 1.3,
                            alpha=0.55 * a, kind="soft", paint=0.45, dof=0.3, fog=0.25))
        return out


class Shimmer:
    """A veil of fine sparkles high in the sky that brightens with the violins and bells (gain = level(t))."""
    static = True

    def __init__(self, level, n=2600, box=(0.0, 22.0, -70.0, 90.0, 14.0, 30.0), colors=("#ffffff", "#ffe7b0",
                 "#ffd6ea", "#d8e6ff"), seed=5, size=0.07):
        rng = np.random.default_rng(seed)
        cx, cy, cz, sx, sy, sz = box
        self.pos = np.stack([cx + rng.uniform(-sx, sx, n), cy + rng.uniform(-sy, sy, n), cz + rng.uniform(-sz, sz, n)], 1)
        cols = np.array([lin(c) for c in colors])
        self.col = cols[rng.integers(len(cols), size=n)]
        self.size = size * rng.uniform(0.5, 1.4, n)
        self.level = level

    def gain(self, t):
        return self.level(t)

    def sample(self, t):
        return dict(pos=self.pos, color=self.col * 1.6, size=self.size, kind="spark", twinkle=0.9, emit=1.8,
                    reflect=False, fog=0.3, dof=0.6)


class Rain:
    """Fine slanted rain over the lake (the hardship of verse 2), heavier on the drums. amount(t) 0..1."""
    wants_camera = True

    def __init__(self, amount, n=2400, box=(0.0, 9.0, -6.0, 26.0, 9.0, 22.0), speed=11.0, seed=9, color="#c9d4e6"):
        rng = np.random.default_rng(seed)
        self.n, self.box, self.speed, self.amount = n, box, speed, amount
        self.p0 = rng.random((n, 3))
        self.ph = rng.random(n)
        self.col = show(color)

    def sample(self, t, cam=None):
        a = self.amount(t)
        if a < 0.01:
            return []
        cx, cy, cz, sx, sy, sz = self.box
        k = int(self.n * min(1.0, a))
        f = (self.ph[:k] + t * self.speed / (2 * sy)) % 1.0
        y = cy + sy - 2 * sy * f
        x = cx - sx + 2 * sx * self.p0[:k, 0] + 0.25 * (cy + sy - y)
        z = cz - sz + 2 * sz * self.p0[:k, 2]
        pos = np.stack([x, y, z], 1)
        pos2 = pos + np.array([0.08, 0.55, 0.0])
        return dict(pos=pos, pos2=pos2, size=0.012, color=self.col, alpha=0.55 * min(1.0, a), kind="line",
                    paint=0.5, reflect=False, fog=0.6)


class Shaft:
    """A soft shaft of light from the sky onto a place (the answer to a prayer): a cone of slowly falling motes
    and a glow pooled round the foot. amount(t) 0..1."""

    def __init__(self, foot, amount, color="#B293E7", n=1800, top=24.0, r0=0.5, r1=3.2, seed=13):
        rng = np.random.default_rng(seed)
        self.foot, self.amount, self.top = np.asarray(foot, float), amount, top
        self.u = rng.random(n)
        self.a = rng.uniform(0, 2 * np.pi, n)
        self.rr = np.sqrt(rng.random(n))
        self.ph = rng.random(n)
        self.r0, self.r1 = r0, r1
        self.col = show(color)

    def sample(self, t):
        a = self.amount(t)
        if a < 0.01:
            return []
        h = ((self.ph - t * 0.05) % 1.0)
        rad = (self.r0 + (self.r1 - self.r0) * h) * self.rr
        pos = np.stack([self.foot[0] + rad * np.cos(self.a + t * 0.1), self.foot[1] + h * self.top,
                        self.foot[2] + rad * np.sin(self.a + t * 0.1)], 1)
        al = a * (0.35 + 0.65 * (1 - h)) * 0.6
        return dict(pos=pos, size=0.09 + 0.25 * h, color=self.col * 1.5, alpha=al, kind="soft", paint=0.5,
                    reflect=True, fog=0.3)


class HeartRise:
    """Hearts of light rising from a place to a target (a kind act sends love up to the world), one on each
    hit of a channel: each heart follows a gentle arc, turning, and fades as it arrives. src/dst: functions of t
    or points."""

    def __init__(self, times, strengths, src, dst, life=3.2, colors=NINE, size=0.32, min_s=0.25, gate=None,
                 salt=4, spread=1.2):
        m = np.asarray(strengths) >= min_s
        self.t, self.s = np.asarray(times)[m], np.asarray(strengths)[m]
        self.src, self.dst, self.life, self.colors = src, dst, life, [show(c) for c in colors]
        self.size, self.gate, self.salt, self.spread = size, gate, salt, spread

    def sample(self, t):
        P, C, A, R, S = [], [], [], [], []
        for i in _alive(self.t, self.s, t, self.life, self.gate):
            r = _rng(i, self.salt)
            t0 = self.t[i]
            s0 = np.asarray(self.src(t0) if callable(self.src) else self.src, float) + r.normal(0, 0.3, 3) * [1, 0.3, 1]
            d0 = np.asarray(self.dst(t) if callable(self.dst) else self.dst, float) + r.normal(0, self.spread, 3)
            u = (t - t0) / self.life
            e = u * u * (3 - 2 * u)
            mid = 0.5 * (s0 + d0) + np.array([r.uniform(-4, 4), 6.0, 0.0])
            p = (1 - e) ** 2 * s0 + 2 * (1 - e) * e * mid + e * e * d0
            P.append(p)
            C.append(self.colors[r.integers(len(self.colors))])
            g = self.gate(t0) if self.gate else 1.0
            A.append(min(1.0, (t - t0) / 0.15) * (1 - u ** 3) * g)
            R.append([0.25 * np.sin(6 * u + r.uniform(0, 6)), 2.0 * u])
            S.append(self.size * (0.7 + 0.5 * self.s[i]) * (1 - 0.5 * e))
        if not P:
            return []
        return dict(pos=np.array(P), color=np.array(C) * 1.3, alpha=np.array(A), rot=np.array(R),
                    size=np.array(S), kind="heart", paint=0.9, paint_light=0.4, emit=1.2, fog=0.3, reflect=True)


class Orbit:
    """A ring of the nine colours round the globe that brightens on every beat and spins with the loudness:
    the world held in Mother's love. amount(t), pulse(t), spin(t) are functions of time."""

    def __init__(self, center, radius, amount, pulse, spin, n=900, tilt=16.0, width=0.08, seed=17):
        rng = np.random.default_rng(seed)
        self.c, self.r, self.amount, self.pulse, self.spin = np.asarray(center, float), radius, amount, pulse, spin
        self.a0 = np.sort(rng.uniform(0, 2 * np.pi, n))
        self.col = np.array([show(NINE[int(k)]) for k in (self.a0 / (2 * np.pi) * 9) % 9])
        self.jit = rng.normal(0, 1, (n, 3)) * width
        self.tilt = np.radians(tilt)

    def sample(self, t):
        am = self.amount(t)
        if am < 0.01:
            return []
        pu = self.pulse(t)
        a = self.a0 + self.spin(t)
        rr = self.r * (1.0 + 0.04 * pu)
        x, y = rr * np.cos(a), rr * np.sin(a) * np.sin(self.tilt)
        z = rr * np.sin(a) * np.cos(self.tilt)
        pos = self.c + np.stack([x, y, z], 1) + self.jit
        front = 0.55 + 0.45 * (z > 0)
        return dict(pos=pos, color=self.col * (1.2 + 1.2 * pu), alpha=am * front * (0.6 + 0.4 * pu),
                    size=0.22 * (1.0 + 0.5 * pu),
                    kind="soft", paint=0.6, emit=1.0 + pu, fog=0.2)


class LakeHearts:
    """Heart lanterns floating on the lake, in the nine colours, bobbing gently; each note of a channel lights
    the next lantern in turn (round robin), so the whole lake twinkles with the melody. amount(t) 0..1."""

    def __init__(self, times, strengths, amount, n=70, region=(-26.0, 26.0, -70.0, 8.0), size=0.34, seed=23,
                 decay=0.9):
        rng = np.random.default_rng(seed)
        x0, x1, z0, z1 = region
        self.pos = np.stack([rng.uniform(x0, x1, n), np.full(n, 0.12), rng.uniform(z0, z1, n)], 1)
        self.ph = rng.uniform(0, 2 * np.pi, n)
        self.col = np.array([show(NINE[k % 9]) for k in range(n)])
        self.t, self.s = np.asarray(times, float), np.asarray(strengths, float)
        self.who = np.arange(len(self.t)) % n
        rng.shuffle(self.who)
        self.n, self.amount, self.size, self.decay = n, amount, size, decay

    def sample(self, t):
        a = self.amount(t)
        if a < 0.01:
            return []
        lit = np.zeros(self.n)
        m = (self.t <= t + 1e-4) & (self.t > t - 4 * self.decay)
        for i in np.nonzero(m)[0]:
            k = self.who[i]
            lit[k] = max(lit[k], self.s[i] * np.exp(-(t - self.t[i]) / self.decay))
        bob = 0.05 * np.sin(1.3 * t + self.ph)
        pos = self.pos + np.stack([np.zeros(self.n), bob, np.zeros(self.n)], 1)
        return dict(pos=pos, color=self.col * (0.7 + 2.2 * lit[:, None]), alpha=a * (0.45 + 0.55 * np.minimum(lit, 1)),
                    size=self.size * (1.0 + 0.35 * lit), rot=np.stack([0.15 * np.sin(t + self.ph), np.zeros(self.n)], 1),
                    kind="heart", paint=0.85, paint_light=0.5, emit=1.0 + 1.5 * lit, fog=0.5, reflect=True)


class Birds:
    """A small flock gliding across the sky along a gentle arc between t0 and t1 (wings beat, each bird on its
    own phase), as a sign of a world waking."""

    def __init__(self, t0, t1, start, end, n=14, spread=(4.0, 1.5, 3.0), size=0.5, color="#5c6a8a", seed=31,
                 lift=4.0):
        rng = np.random.default_rng(seed)
        self.t0, self.t1 = t0, t1
        self.a, self.b = np.asarray(start, float), np.asarray(end, float)
        self.off = rng.normal(0, 1, (n, 3)) * np.asarray(spread)
        self.lag = rng.uniform(0, 0.08, n)
        self.n, self.size, self.col, self.lift = n, size, show(color), lift

    def sample(self, t):
        if not (self.t0 <= t <= self.t1):
            return []
        u = np.clip((t - self.t0) / (self.t1 - self.t0) - self.lag, 0, 1)
        p = self.a[None] + (self.b - self.a)[None] * u[:, None] + self.off
        p[:, 1] += self.lift * np.sin(np.pi * u) + 0.3 * np.sin(3 * t + self.off[:, 0])
        d = self.b - self.a
        head = np.arctan2(d[1], d[0])
        fade = np.clip(np.minimum(u, 1 - u) / 0.08, 0, 1)
        return dict(pos=p, color=np.repeat(self.col[None], self.n, 0), alpha=0.85 * fade, size=self.size,
                    rot=np.stack([np.full(self.n, head), np.zeros(self.n)], 1), kind="bird", paint=0.9,
                    paint_light=0.2, fog=0.6, seed=np.linspace(0, 1, self.n), vel=np.repeat(
                        (d / (self.t1 - self.t0))[None], self.n, 0))


class Pearl:
    """A soft pearl of warm light (Mother's calling light): a glowing core with a halo of motes, pulsing with
    pulse(t), at place(t), amount(t) 0..1."""

    def __init__(self, place, amount, pulse, n=900, radius=0.9, color="#FFD9A0", core="#FFF4E0", seed=41):
        rng = np.random.default_rng(seed)
        self.d = rng.normal(0, 1, (n, 3))
        self.d /= np.linalg.norm(self.d, axis=1, keepdims=True)
        self.r = rng.random(n) ** 2
        self.ph = rng.uniform(0, 2 * np.pi, n)
        self.place, self.amount, self.pulse, self.radius = place, amount, pulse, radius
        self.c0, self.c1 = show(color), show(core)

    def sample(self, t):
        a = self.amount(t)
        if a < 0.01:
            return []
        p = np.asarray(self.place(t), float)
        pu = self.pulse(t)
        rad = self.radius * (1.0 + 0.25 * pu) * (0.3 + self.r[:, None] * (1.0 + 0.15 * np.sin(0.7 * t + self.ph))[:, None])
        pos = p + self.d * rad
        k = (1 - self.r)[:, None]
        col = self.c0 * (1 - k) + self.c1 * k
        return [dict(pos=pos, color=col * (1.2 + 1.5 * pu), alpha=a * (0.35 + 0.65 * (1 - self.r)), size=0.12,
                     kind="soft", emit=1.5 + pu, paint=0.35, fog=0.2),
                dict(pos=p[None], color=self.c1[None] * (2.0 + 2.0 * pu), alpha=a, size=self.radius * 1.4,
                     kind="soft", emit=2.0, paint=0.3, fog=0.2, dof=0.0)]


class ShootingStars:
    """Shooting stars in the nine colours crossing the sky, one launched on each given time (the downbeats of
    the opening): a bright head and a tapering tail, each on its own path. area: (x0, x1, y0, y1, z)."""

    def __init__(self, times, area=(-40.0, 40.0, 14.0, 26.0, -70.0), life=1.4, length=9.0, n=60, seed=51,
                 colors=NINE):
        self.t = np.asarray(times, float)
        self.area, self.life, self.length, self.n = area, life, length, n
        self.colors = [show(c) for c in colors]
        self.seed = seed

    def sample(self, t):
        out = []
        x0, x1, y0, y1, z = self.area
        for i in _alive(self.t, np.ones(len(self.t)), t, self.life):
            r = _rng(i, self.seed)
            p0 = np.array([r.uniform(x0, x1), r.uniform(y0, y1), z + r.uniform(-15, 15)])
            ang = r.uniform(0.15, 0.45) * (1 if r.random() < 0.5 else -1)
            d = np.array([np.cos(ang) * np.sign(ang), -abs(np.sin(ang)), 0.0])
            u = (t - self.t[i]) / self.life
            head = p0 + d * 26.0 * u
            k = np.linspace(0, 1, self.n)
            pos = head[None] - d[None] * self.length * k[:, None] * min(1.0, u * 4)
            col = self.colors[r.integers(len(self.colors))]
            a = (1 - k) ** 1.6 * min(1.0, u / 0.08) * (1 - u) ** 1.2
            out.append(dict(pos=pos, color=np.repeat(col[None], self.n, 0) * (1.5 + 2.5 * (1 - k)[:, None]),
                            alpha=a, size=0.16 * (1 - 0.7 * k) + 0.04, kind="soft", emit=2.0, paint=0.55,
                            fog=0.2, reflect=True))
        return out
