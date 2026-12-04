"""Song 03 people of light: Mother and the child, drawn in fine warm light like the campaign's symbols
(December 2, 2026).

A figure is a line drawing made of glowing points: a faceless head, a long modest robe with its own A-line
silhouette (never body-conforming), sleeves to the wrist; Mother wears a veil. It is posed by a few numbers that
change smoothly over time (bow, kneel, two arms, a lean, how far it has turned), so it can notice, reach out,
embrace, pray and respond. It always faces the camera's picture plane (it is a drawing in the air, like the
keepsakes), placed in 3D at `path(t)`, `height` metres tall.

Pose (all optional, each a number or a function of t):
    bow     0..1   head and shoulders bend forward (a humble bow at 1)
    kneel   0..1   kneeling down (the robe folds under)
    lean    -1..1  the whole figure leans toward (+) or away from (-) where it faces
    arm_f   (shoulder deg, elbow deg)   the arm nearer the viewer: 0 hangs down, 90 reaches forward, 160 up
    arm_b   (shoulder deg, elbow deg)   the far arm
    face    +1 faces right on screen, -1 left
    pray    0..1   both hands come together in front of the chest, fingers up
"""
import numpy as np

from p3d import brand as BR

GOLD = BR.LOGO_COLORS["gold"]
TAU = 2 * np.pi


def _bez(p0, p1, p2, p3, n=20):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = (np.asarray(p, float) for p in (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def _circle(c, r, n=26, a0=0.0, a1=TAU):
    a = np.linspace(a0, a1, n)
    return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], axis=1)


def _resample(stroke, k):
    d = np.linalg.norm(np.diff(stroke, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(d)])
    u = np.linspace(0, cum[-1], k)
    return np.stack([np.interp(u, cum, stroke[:, 0]), np.interp(u, cum, stroke[:, 1])], axis=1)


def _v(x, t):
    return x(t) if callable(x) else x


def _rot(p, ang, c):
    ca, sa = np.cos(ang), np.sin(ang)
    q = p - c
    return np.stack([c[0] + q[:, 0] * ca - q[:, 1] * sa, c[1] + q[:, 0] * sa + q[:, 1] * ca], axis=1)


def _arm(shoulder, a_sh, a_el, up=0.19, fore=0.16, sleeve=(0.026, 0.042)):
    """An arm in a sleeve, from the shoulder: two edge lines and a hand. Angles in degrees: 0 hangs down,
    90 reaches forward (+x), 180 straight up."""
    s = np.radians(a_sh)
    e = np.radians(a_sh + a_el)
    d1 = np.array([np.sin(s), -np.cos(s)])
    d2 = np.array([np.sin(e), -np.cos(e)])
    sh = np.asarray(shoulder, float)
    el = sh + up * d1
    wr = el + fore * d2
    n1, n2 = np.array([-d1[1], d1[0]]), np.array([-d2[1], d2[0]])
    w0, w1 = sleeve
    top = np.vstack([np.linspace(sh + n1 * w0, el + n1 * w0, 7), np.linspace(el + n2 * w0, wr + n2 * w1, 7)])
    bot = np.vstack([np.linspace(sh - n1 * w0, el - n1 * w0, 7), np.linspace(el - n2 * w0, wr - n2 * w1, 7)])
    # the hand: a slim leaf, fingers together, along the forearm
    hand = np.vstack([wr + n2 * 0.022, wr + d2 * 0.05 + n2 * 0.018, wr + d2 * 0.085, wr + d2 * 0.05 - n2 * 0.018,
                      wr - n2 * 0.022])
    hand = _resample(np.vstack([hand[:1], _bez(hand[0], hand[1], hand[2] + n2 * 0.01, hand[2], 6)[1:],
                                _bez(hand[2], hand[2] - n2 * 0.01, hand[3], hand[4], 6)[1:]]), 12)
    return [top, bot, hand], wr + d2 * 0.05


class Figure:
    """One person of light (see the module notes)."""

    wants_camera = True

    def __init__(self, path, height, pose=None, t_in=-1.0, t_out=1e9, fade=1.5, veil=False, child=False,
                 color=GOLD, glow=None, bright=1.0, alpha=None, n=900, seed=0, layout=None):
        self.path, self.h = path, height
        self.pose = pose or {}
        self.t_in, self.t_out, self.fade = t_in, t_out, fade
        self.veil, self.child = veil, child
        self.col = BR.lin(color)
        self.glow = glow                     # function of t: extra light (a moment of warmth)
        self.bright = bright
        self.alpha_fn = alpha
        self.n = n
        self.layout = layout
        rng = np.random.default_rng(seed)
        self.fill_uv = rng.random((n // 2, 2))
        self.seed = rng.random(n * 2)

    # ---------------------------------------------------------------------------------- the drawing
    def strokes(self, t):
        p = {k: _v(v, t) for k, v in self.pose.items()}
        bow, kneel, pray = float(p.get("bow", 0.0)), float(p.get("kneel", 0.0)), float(p.get("pray", 0.0))
        child = self.child
        hr = 0.095 if child else 0.072                # head radius (children have larger heads)
        sh_y = 0.80 if child else 0.82
        hem = 0.17 if child else 0.21
        head = np.array([0.02, sh_y + 0.035 + hr])
        # the robe: back edge, hem, front edge (A-line, its own silhouette)
        back = _bez((-0.075, sh_y), (-0.12, 0.60), (-0.15, 0.30), (-hem, 0.0), 22)
        hemline = _bez((-hem, 0.0), (-0.06, -0.018), (0.06, -0.018), (hem - 0.01, 0.0), 16)
        front = _bez((hem - 0.01, 0.0), (0.13, 0.30), (0.11, 0.60), (0.075, sh_y), 22)
        neck = _bez((-0.075, sh_y), (-0.03, sh_y + 0.035), (0.03, sh_y + 0.035), (0.075, sh_y), 8)
        robe = [back, hemline, front, neck]
        # a fold down the robe (a line of the cloth, not the body)
        fold = _bez((0.01, sh_y - 0.08), (0.03, 0.5), (0.0, 0.25), (0.03, 0.02), 14)
        heads = [_circle(head, hr, 28)]
        if self.veil:
            heads.append(_bez(head + [-hr * 0.2, hr * 1.12], head + [-hr * 1.9, hr * 0.9],
                              head + [-hr * 1.7, -hr * 1.6], (-0.085, sh_y - 0.05), 18))
            heads.append(_bez(head + [hr * 0.6, hr * 0.95], head + [hr * 1.25, hr * 0.2],
                              head + [hr * 1.0, -hr * 1.0], (0.06, sh_y + 0.01), 12))
        shoulder = np.array([0.0, sh_y - 0.03])
        arm_f = p.get("arm_f", (8.0, 10.0))
        arm_b = p.get("arm_b", (-6.0, 8.0))
        if pray > 0:
            arm_f = (arm_f[0] * (1 - pray) + 20.0 * pray, arm_f[1] * (1 - pray) + 130.0 * pray)
            arm_b = (arm_b[0] * (1 - pray) + 14.0 * pray, arm_b[1] * (1 - pray) + 136.0 * pray)
        k = 0.9 if child else 1.0
        af, tipf = _arm(shoulder + [0.02, 0.0], *arm_f, up=0.19 * k, fore=0.16 * k)
        ab, tipb = _arm(shoulder - [0.03, 0.0], *arm_b, up=0.19 * k, fore=0.16 * k)
        parts = [(s, "robe") for s in robe + [fold]] + [(s, "head") for s in heads] + \
                [(s, "arm") for s in ab] + [(s, "arm") for s in af]
        out = []
        hip = np.array([0.0, 0.45])
        for s, kind in parts:
            q = np.asarray(s, float).copy()
            if kneel > 0:
                low = q[:, 1] < 0.45
                q[low, 1] = q[low, 1] * (1 - 0.55 * kneel)
                q[~low, 1] -= 0.45 * 0.55 * kneel
            if bow > 0:
                w = np.clip((q[:, 1] - 0.40) / 0.45, 0, 1) ** 1.3
                ang = -np.radians(38.0) * bow * w
                c, si = np.cos(ang), np.sin(ang)
                d = q - hip
                q = np.stack([hip[0] + d[:, 0] * c - d[:, 1] * si, hip[1] + d[:, 0] * si + d[:, 1] * c], axis=1)
            out.append((q, kind))
        lean = float(p.get("lean", 0.0))
        if lean:
            out = [(_rot(q, -0.18 * lean, (0.0, 0.0)), k) for q, k in out]
        face = float(p.get("face", 1.0))
        return [(q * [face, 1.0], k) for q, k in out], (tipf * [face, 1.0], tipb * [face, 1.0])

    def outline(self, t):
        """The robe outline (for the fill)."""
        st, _ = self.strokes(t)
        return st[0][0], st[2][0]

    def _alpha(self, t):
        a = float(BR._ss(self.t_in, self.t_in + self.fade, t) * (1 - BR._ss(self.t_out - self.fade, self.t_out, t)))
        if self.alpha_fn is not None:
            a *= float(self.alpha_fn(t))
        return a

    def hands(self, t, cam=None):
        """World positions of the two hands (near, far): for light passed between people."""
        _, (hf, hb) = self.strokes(t)
        return self._to_world(t, cam, np.array([hf, hb]))

    def _to_world(self, t, cam, uv):
        if cam is None:
            from p3d import words as PW
            cam = PW._cam_at(self.layout, t)
        r, u, _f = cam.basis()
        c = np.asarray(self.path(t), np.float64)
        return (c[None, :] + self.h * (uv[:, :1] * r[None, :] + uv[:, 1:2] * u[None, :])).astype(np.float32)

    def sample(self, t, cam=None):
        a = self._alpha(t)
        if a <= 0.002:
            return None
        st, _ = self.strokes(t)
        k_line = max(self.n // len(st), 12)
        pts, w = [], []
        for q, kind in st:
            q = _resample(q, k_line)
            pts.append(q)
            w.append(np.full(len(q), 1.25 if kind == "head" else 1.0))
        line = np.vstack(pts)
        lw = np.concatenate(w)
        # the luminous inside of the robe: between the back and front edges
        back, front = st[0][0], st[2][0][::-1]
        u, v = self.fill_uv[:, 0], self.fill_uv[:, 1]
        yb = np.interp(v, np.linspace(0, 1, len(back)), back[::-1, 1])
        xb = np.interp(v, np.linspace(0, 1, len(back)), back[::-1, 0])
        xf = np.interp(v, np.linspace(0, 1, len(front)), front[:, 0])
        yf = np.interp(v, np.linspace(0, 1, len(front)), front[:, 1])
        fill = np.stack([xb + (xf - xb) * (0.1 + 0.8 * u), yb + (yf - yb) * u], axis=1)
        hd = next(q for q, k in st if k == "head")          # the head circle (not the robe's fold)
        hc, hrad = hd.mean(axis=0), 0.5 * np.ptp(hd[:, 1])
        nh = len(fill) // 6
        ang, rr = u[:nh] * TAU, np.sqrt(v[:nh]) * hrad * 0.85
        fill = np.vstack([fill, hc + np.stack([np.cos(ang) * rr, np.sin(ang) * rr], axis=1)])
        g = 1.0 + (float(self.glow(t)) if self.glow is not None else 0.0)
        b = self.bright * g
        lp = self._to_world(t, cam, line)
        fp = self._to_world(t, cam, fill)
        tw = 0.82 + 0.18 * np.sin(t * 1.7 + self.seed[:len(lp)] * TAU)
        warm = BR.lin("#fff1d8")
        return [
            dict(pos=lp, size=0.011 * self.h * lw, color=self.col * 1.6 * b, alpha=(a * tw).astype(np.float32),
                 kind="soft", fog=0.4),
            dict(pos=fp, size=0.05 * self.h, color=(0.6 * self.col + 0.4 * warm) * 0.10 * b,
                 alpha=np.full(len(fp), 0.7 * a, np.float32), kind="soft", fog=0.4),
        ]
