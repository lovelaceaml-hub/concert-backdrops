"""Song 3, "The Lamp in the Window" (approved design, 2026-12-02): the world's pieces.

Room: the near wall with a deep open window, the sill and a curtain, as dark solid shapes (p3d Mask "dark":
their silhouettes hide what is behind them) with the lamp's warm light falling on their surfaces as light points.
Lamp: a small oil lamp on the sill; its flame breathes with the beat and brightens with the voice.
Grass: the meadow beyond the window, blades of light that the lamp warms and the wind bends.
Fireflies: the memories. They wake, wander, and in the big moments stream home in long curving ribbons to a
target (the heart above the meadow, or the lamp itself).

Everything is a pure function of t (and the music reaction layer R). Units are metres; y up; the camera stands
inside the room at about z = 8 looking out (toward -z) through the window in the plane z = WIN_Z.
"""
import numpy as np

from p3d import brand as BR

TAU = 2 * np.pi
WIN_Z = 5.0                                   # the window wall's plane
OPEN = (-2.6, 2.6, 0.9, 3.9)                  # the window opening: x0, x1, y0 (the sill top), y1
LAMP = np.array([-0.55, 0.9, 4.72])           # the lamp's base on the sill
FLAME = LAMP + np.array([0.0, 0.34, 0.0])     # the flame


def _ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _v(f, t, d=0.0):
    return float(f(t)) if callable(f) else (d if f is None else float(f))


# --------------------------------------------------------------------------------------------- the room
class Solid:
    """A dark solid made of a grid of points (its silhouette is the shape; add it with mask=Mask("dark")). Its own
    points give a faint warm sheen so the shape is not pure black where the lamp reaches."""

    def __init__(self, pts, lamp_k=None, sheen=0.0, color="#3a2418"):
        self.p = np.asarray(pts, np.float32)
        self.lamp_k = lamp_k
        self.col = BR.lin(color)
        d = np.linalg.norm(self.p - FLAME[None, :], axis=1)
        self.fall = (1.0 / (1.0 + (d / 1.1) ** 2)).astype(np.float32)
        self.sheen = sheen

    def sample(self, t):
        k = _v(self.lamp_k, t, 1.0)
        return dict(pos=self.p, size=np.float32(0.16), color=self.col * self.sheen,
                    alpha=(0.05 + 0.5 * k * self.fall).astype(np.float32), kind="soft", fog=0.0, dof=0.6)


def _grid(x0, x1, y0, y1, z, step=0.12, hole=None, zfn=None):
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1e-6, step), np.arange(y0, y1 + 1e-6, step))
    p = np.stack([xs.ravel(), ys.ravel()], axis=1)
    if hole is not None:
        hx0, hx1, hy0, hy1 = hole
        keep = ~((p[:, 0] > hx0) & (p[:, 0] < hx1) & (p[:, 1] > hy0) & (p[:, 1] < hy1))
        p = p[keep]
    z = np.full(len(p), z) if zfn is None else zfn(p)
    return np.column_stack([p, z])


def wall_points():
    x0, x1, y0, y1 = OPEN
    return _grid(-9.0, 9.0, -4.0, 9.0, WIN_Z, 0.14, hole=(x0, x1, y0, y1))


def sill_points():
    x0, x1, y0, _ = OPEN
    top = []
    for z in np.arange(WIN_Z - 0.75, WIN_Z + 0.36, 0.1):
        xs = np.arange(x0 - 0.6, x1 + 0.6, 0.1)
        top.append(np.column_stack([xs, np.full(len(xs), y0), np.full(len(xs), z)]))
    face = _grid(x0 - 0.6, x1 + 0.6, -4.0, y0, WIN_Z - 0.75, 0.12)
    return np.vstack(top + [face])


def jamb_points():
    """The deep sides and top of the window opening (the wall's thickness)."""
    x0, x1, y0, y1 = OPEN
    out = []
    for z in np.arange(WIN_Z - 0.75, WIN_Z + 0.01, 0.1):
        ys = np.arange(y0, y1, 0.1)
        out.append(np.column_stack([np.full(len(ys), x0), ys, np.full(len(ys), z)]))
        out.append(np.column_stack([np.full(len(ys), x1), ys, np.full(len(ys), z)]))
        xs = np.arange(x0, x1, 0.1)
        out.append(np.column_stack([xs, np.full(len(xs), y1), np.full(len(xs), z)]))
    return np.vstack(out)


class Curtain:
    """The curtain at the right of the window: vertical folds, gathered, swaying; the wind blows it in."""

    wants_camera = False

    def __init__(self, wind=None, lamp_k=None, n_cols=26, n_rows=40):
        x0, x1, y0, y1 = OPEN
        self.u = np.linspace(0, 1, n_cols)
        self.v = np.linspace(0, 1, n_rows)
        self.x0, self.x1, self.y0, self.y1 = x1 - 0.95, x1 + 0.25, y0, y1 + 0.2
        self.wind, self.lamp_k = wind, lamp_k
        self.col = BR.lin("#ff9a52")

    def points(self, t):
        U, V = np.meshgrid(self.u, self.v)
        w = _v(self.wind, t, 0.0)
        x = self.x0 + (self.x1 - self.x0) * U
        y = self.y1 - (self.y1 - self.y0) * V
        sway = 0.04 * np.sin(0.6 * t + 3 * U) + w * 0.55 * V ** 1.6 * (0.7 + 0.3 * np.sin(2.3 * t + 5 * U))
        z = WIN_Z - 0.1 + 0.09 * np.sin(U * 22.0) + sway
        x = x - w * 0.25 * V ** 2
        return np.column_stack([x.ravel(), y.ravel(), z.ravel()]), U.ravel()

    def sample(self, t):
        p, U = self.points(t)
        k = _v(self.lamp_k, t, 1.0)
        d = np.linalg.norm(p - FLAME[None, :], axis=1)
        fold = 0.55 + 0.45 * np.cos(U * 22.0) ** 2               # the lit side of each fold
        a = k * fold / (1.0 + (d / 1.6) ** 2)
        return dict(pos=p.astype(np.float32), size=np.float32(0.09), color=self.col * 0.16,
                    alpha=a.astype(np.float32), kind="soft", fog=0.0)


class CurtainShape(Curtain):
    """The curtain's silhouette (for its Mask): the same points, a little denser."""

    def __init__(self, wind=None):
        super().__init__(wind=wind, n_cols=40, n_rows=60)

    def sample(self, t):
        p, _ = self.points(t)
        return dict(pos=p.astype(np.float32), size=np.float32(0.07), color=np.zeros(3), alpha=np.float32(0.0),
                    kind="soft")


class LampLight:
    """The lamp's warm light falling on the sill, the window's jambs and the wall round it (light points on
    those surfaces, brightest near the flame)."""

    def __init__(self, lamp_k, seed=3):
        rng = np.random.default_rng(seed)
        x0, x1, y0, y1 = OPEN
        n = 5000
        sill = np.column_stack([x0 - 0.5 + (x1 - x0 + 1.0) * rng.random(n), np.full(n, y0 + 0.01),
                                WIN_Z - 0.40 + 0.74 * rng.random(n)])       # the back of the sill (the front is near the lens)
        jl = np.column_stack([np.full(n // 3, x0 + 0.01), y0 + (y1 - y0) * rng.random(n // 3),
                              WIN_Z - 0.75 + 0.75 * rng.random(n // 3)])
        jr = jl.copy()
        jr[:, 0] = x1 - 0.01
        top = np.column_stack([x0 + (x1 - x0) * rng.random(n // 3), np.full(n // 3, y1 - 0.01),
                               WIN_Z - 0.75 + 0.75 * rng.random(n // 3)])
        face = np.column_stack([x0 - 0.5 + (x1 - x0 + 1.0) * rng.random(n // 2), -1.2 + 2.1 * rng.random(n // 2),
                                np.full(n // 2, WIN_Z - 0.76)])
        wall = np.column_stack([-5 + 10 * rng.random(n), -1.5 + 7 * rng.random(n), np.full(n, WIN_Z + 0.02)])
        ox0, ox1, oy0, oy1 = OPEN
        inside = (wall[:, 0] > ox0) & (wall[:, 0] < ox1) & (wall[:, 1] > oy0) & (wall[:, 1] < oy1)
        del face
        # the sill top is seen edge on from inside the room (it would read as a dotted line): only a small pool
        # of light right round the lamp's foot, then the window's sides and top
        pool = sill[np.hypot(sill[:, 0] - LAMP[0], sill[:, 2] - LAMP[2]) < 0.35]
        self.p = np.vstack([pool, jl, jr, top]).astype(np.float32)
        d = np.linalg.norm(self.p - FLAME[None, :], axis=1)
        self.fall = (1.0 / (1.0 + (d / 0.7) ** 2)).astype(np.float32)
        keep = self.fall > 0.12                            # only near the lamp (the rest stays in shadow)
        self.p, self.fall = self.p[keep], self.fall[keep]
        w = wall[~inside][:1500]
        self.wall = w.astype(np.float32)
        dw = np.linalg.norm(w - FLAME[None, :], axis=1)
        self.wfall = (0.5 / (1.0 + (dw / 1.8) ** 2)).astype(np.float32)
        self.lamp_k = lamp_k
        self.col = BR.lin("#ffb45a")

    def sample(self, t):
        k = _v(self.lamp_k, t, 1.0)
        if k <= 0.002:
            return None
        return [dict(pos=self.p, size=np.float32(0.035), color=self.col * 0.25, alpha=(k * self.fall).astype(np.float32),
                     kind="soft", fog=0.0, reflect=False, dof=0.0),
                dict(pos=self.wall, size=np.float32(0.6), color=BR.lin("#ff9a52") * 0.05,
                     alpha=(k * self.wfall).astype(np.float32), kind="soft", fog=0.0, reflect=False, dof=0.0)]


# ---------------------------------------------------------------------------------------------- the lamp
class Lamp:
    """The oil lamp: a brass base, a glass chimney (fine outline), and the flame. flame(t) 0..1 how lit; height,
    bend and glow are functions of t (the beat, the voice, the wind)."""

    def __init__(self, lit, height=None, bend=None, glow=None, seed=5):
        rng = np.random.default_rng(seed)
        a = np.linspace(0, TAU, 60, endpoint=False)
        prof = [(0.00, 0.13), (0.05, 0.14), (0.08, 0.10), (0.12, 0.05), (0.16, 0.06), (0.24, 0.09), (0.34, 0.085),
                (0.46, 0.055), (0.56, 0.045)]
        pts = []
        for i, (y, r) in enumerate(prof):
            pts.append(np.column_stack([r * np.cos(a), np.full(len(a), y), r * np.sin(a)]))
        self.body = (np.vstack(pts) + LAMP).astype(np.float32)
        self.glass = (np.vstack(pts[4:]) + LAMP).astype(np.float32)
        self.base = (np.vstack(pts[:4]) + LAMP).astype(np.float32)
        self.lit, self.height, self.bend, self.glow = lit, height, bend, glow
        self.fl = rng.random((260, 3))

    def flame_tip(self, t):
        h = 0.11 * (1.0 + _v(self.height, t, 0.0))
        b = _v(self.bend, t, 0.0)
        return FLAME + np.array([0.6 * b * h, h, 0.0])

    def sample(self, t):
        lit = _v(self.lit, t, 1.0)
        g = 1.0 + _v(self.glow, t, 0.0)
        out = [dict(pos=self.base, size=np.float32(0.018), color=BR.lin("#c8913c") * (0.15 + 0.9 * lit),
                    alpha=np.float32(0.9), kind="soft", fog=0.0),
               dict(pos=self.glass, size=np.float32(0.012), color=BR.lin("#ffe6c0") * (0.05 + 0.5 * lit * g),
                    alpha=np.float32(0.6), kind="soft", fog=0.0)]
        if lit > 0.002:
            h = 0.11 * (1.0 + _v(self.height, t, 0.0))
            b = _v(self.bend, t, 0.0)
            q = self.fl
            yy = q[:, 1] ** 0.8
            r = 0.022 * np.sin(np.pi * np.clip(yy * 0.95 + 0.05, 0, 1)) ** 0.7 * (1 - 0.6 * yy)
            ang = q[:, 0] * TAU
            fx = r * np.cos(ang) + 0.6 * b * h * yy ** 1.5 + 0.004 * np.sin(23 * t + 9 * q[:, 2])
            fp = FLAME + np.column_stack([fx, yy * h, r * np.sin(ang)])
            col = np.where((yy < 0.25)[:, None], BR.lin("#9fc4ff")[None, :] * 0.6,
                           BR.lin("#ffd58a")[None, :] * (1.4 - 0.6 * yy[:, None]))
            out.append(dict(pos=fp.astype(np.float32), size=np.float32(0.016), color=col * 3.0 * g * lit,
                            alpha=np.float32(1.0), kind="soft", fog=0.0, dof=0.5))
            out.append(dict(pos=(FLAME + np.array([0.0, 0.5 * h, 0.0]))[None, :].astype(np.float32),
                            size=np.float32(0.35 + 0.08 * min(g, 3.0)), color=BR.lin("#ffb45a") * 0.55 * g * lit,
                            alpha=np.float32(1.0), kind="soft", fog=0.0, dof=0.3))
        return out


# --------------------------------------------------------------------------------------------- the meadow
class Grass:
    """Blades of grass across the meadow, lit warm where the lamp's light falls out of the window (and by the
    cleansing wave as it passes), bending in the wind."""

    def __init__(self, n=9000, lamp_k=None, wind=None, wave=None, seed=7):
        rng = np.random.default_rng(seed)
        z = -2.0 - 70.0 * rng.random(n) ** 1.7
        x = (rng.random(n) - 0.5) * (14.0 + 2.2 * np.abs(z))
        self.base = np.column_stack([x, np.zeros(n), z]).astype(np.float32)
        self.h = (0.25 + 0.45 * rng.random(n)) * (1.0 + 0.012 * np.abs(z))
        self.lean = (rng.random(n) - 0.5) * 0.3
        self.ph = rng.random(n) * TAU
        d = np.hypot(x - LAMP[0], z - 2.0)
        self.near = np.exp(-(d / 9.0) ** 1.4).astype(np.float32)
        self.dist = np.hypot(x - LAMP[0], z - WIN_Z).astype(np.float32)
        self.lamp_k, self.wind, self.wave = lamp_k, wind, wave
        self.col = BR.lin("#ffcf8a")

    def sample(self, t):
        k = _v(self.lamp_k, t, 1.0)
        w = _v(self.wind, t, 0.0)
        sway = 0.06 * np.sin(0.8 * t + self.ph) + w * (0.5 + 0.3 * np.sin(3.1 * t + self.ph))
        tip = self.base + np.column_stack([(self.lean + sway) * self.h, self.h * (1 - 0.3 * abs(w)), np.zeros(len(self.h))])
        a = 0.035 + 0.8 * k * self.near
        if self.wave is not None:
            r = _v(self.wave, t, -1.0)                       # the wave's radius (m from the window), or < 0
            if r > 0:
                a = a + 1.6 * np.exp(-((self.dist - r) / 2.5) ** 2)
        return dict(pos=self.base, pos2=tip.astype(np.float32), size=np.float32(0.012), color=self.col * 0.36,
                    alpha=np.clip(a, 0, 3).astype(np.float32), alpha2=(0.4 * a).astype(np.float32), kind="line",
                    fog=0.7, reflect=False)


# -------------------------------------------------------------------------------------------- the fireflies
class Fireflies:
    """The memories. n fireflies in `streams` groups. Each has a home in the meadow where it wanders.
    awake(t) -> how many are awake (0..1 share, in order); bright(t) their light; gold(t) 0..1 from dim amber to
    clear gold (the cleansing). GATHER: a list of dict(t0, t1, hold, release, target) where target(i, t) gives the
    place firefly i flies to (on the heart, into the lamp); they leave home staggered by stream and by place in
    the stream, so they travel as long curving ribbons, arrive by t1, stay until `hold`, then go home or burst.
    scatter(t): wind that blows them sideways (the storm). colors: None (gold) or a function of (i, t) -> mix to
    the nine colours."""

    def __init__(self, n=1400, streams=12, awake=None, bright=None, gold=None, gather=(), scatter=None, clock=None,
                 nine=None, seed=11):
        rng = np.random.default_rng(seed)
        self.n = n
        self.stream = rng.integers(0, streams, n)
        self.order = rng.random(n)
        # stream homes: spread over the meadow; members close to their stream's centre
        cs = np.column_stack([(rng.random(streams) - 0.5) * 40.0, 0.6 + 1.2 * rng.random(streams),
                              -6.0 - 40.0 * rng.random(streams)])
        self.home = cs[self.stream] + rng.normal(0, 1, (n, 3)) * np.array([4.0, 0.6, 4.0])
        self.home[:, 1] = np.clip(self.home[:, 1], 0.25, 3.5)
        self.ph = rng.random((n, 3)) * TAU
        self.sp = 0.5 + rng.random(n)
        self.wake_rank = np.argsort(np.argsort(rng.random(n))) / n
        self.awake, self.bright, self.gold = awake, bright, gold
        self.gather = list(gather)
        self.scatter, self.clock = scatter, clock or (lambda t: t)
        self.nine = nine
        self.amber, self.goldc = BR.lin("#e0a24a"), BR.lin("#ffe6a0")
        self.ninec = np.array([BR.lin(c) for c in ("#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#667AF6",
                                                   "#9E6AF6", "#EE62A6", "#8C9FEA")])[np.arange(n) % 9]
        self.lift = 3.0 + 4.0 * rng.random(n)
        self.size = 0.08 + 0.08 * rng.random(n)
        self.jit = rng.normal(0, 1, (n, 3)) * np.array([0.18, 0.18, 0.4])

    def wander(self, t):
        tc = self.clock(t)
        p = self.home.copy()
        p[:, 0] += 0.9 * np.sin(0.21 * tc * self.sp + self.ph[:, 0])
        p[:, 1] += 0.35 * np.sin(0.33 * tc * self.sp + self.ph[:, 1])
        p[:, 2] += 0.9 * np.sin(0.17 * tc * self.sp + self.ph[:, 2])
        s = _v(self.scatter, t, 0.0)
        if s:
            p[:, 0] += s * (3.0 + 2.0 * np.sin(self.ph[:, 0])) * (0.6 + 0.4 * np.sin(1.3 * tc + self.ph[:, 1]))
            p[:, 1] += 0.5 * s * np.sin(2.1 * tc + self.ph[:, 2])
        return p

    def sample(self, t):
        aw = _v(self.awake, t, 1.0)
        vis = _ss(-0.02, 0.0, aw - self.wake_rank)
        if not np.any(vis > 0.003):
            return None
        p = self.wander(t)
        k_any = np.zeros(self.n)
        fade = np.ones(self.n)
        for g in self.gather:
            back = g.get("back", 6.0)
            burst = g.get("then") == "burst"
            if burst and g["release"] + back <= t < g["release"] + back + 3.0:
                fade = np.minimum(fade, float((t - g["release"] - back) / 3.0))     # home again, fading back in
            if t < g["t0"] - 1 or t > g["release"] + back:
                continue
            span = g["t1"] - g["t0"]
            lag = (self.stream / max(self.stream.max(), 1)) * 0.35 + self.order * 0.4
            start = g["t0"] + lag * span * 0.6
            u = np.clip((t - start) / (span * 0.4 + 1e-6), 0, 1)
            u = u * u * (3 - 2 * u)
            if not burst:
                r = np.clip((t - g["release"] - self.order * 1.5) / back, 0, 1)
                u = u * (1 - r * r * (3 - 2 * r))
            tgt = g["target"](np.arange(self.n), t) + self.jit * g.get("spread", 1.0)
            # a curved path: lift through the air between home and target (quadratic Bezier)
            mid = 0.5 * (p + tgt) + np.column_stack([np.zeros(self.n), self.lift, np.zeros(self.n)])
            q = (1 - u)[:, None] ** 2 * p + 2 * ((1 - u) * u)[:, None] * mid + (u ** 2)[:, None] * tgt
            if burst and t > g["release"]:
                b = min((t - g["release"]) / back, 1.0)
                c = np.asarray(g.get("center", tgt.mean(axis=0)), np.float64)
                q = q + (tgt - c) * 2.2 * (1 - (1 - b) ** 3)
                fade = np.minimum(fade, 1.0 - b)
            if g.get("absorb"):
                fade = fade * (1.0 - u ** 4)                    # each one sinks into the flame as it arrives
            p = q
            k_any = np.maximum(k_any, u)
        tc = self.clock(t)
        blink = 0.55 + 0.45 * np.sin(1.7 * tc * self.sp + self.ph[:, 0]) ** 2
        blink = blink * (1 - k_any) + k_any                     # travelling and gathered: steady light
        gd = _v(self.gold, t, 0.0)
        col = self.amber * (1 - gd) + self.goldc * gd
        col = np.tile(col, (self.n, 1))
        if self.nine is not None:
            m = np.asarray(self.nine(np.arange(self.n), t), np.float64).reshape(-1)
            col = col * (1 - m[:, None]) + self.ninec * m[:, None]
        br = _v(self.bright, t, 1.0)
        a = vis * blink * (0.35 + 0.65 * k_any) * fade
        return dict(pos=p.astype(np.float32), size=(self.size * (1 + 0.6 * k_any)).astype(np.float32),
                    color=(col * 2.2 * br).astype(np.float32), alpha=a.astype(np.float32), kind="soft", fog=0.4,
                    twinkle=0.2, reflect=False)
