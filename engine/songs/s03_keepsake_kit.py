"""Song 03 keepsakes: an instant photograph made of light, for the Keepsakes style (s03_style_keepsake,
s03_keepsakes_full). Campaign colours only: the practices' colours for the drawings (p3d.words.COLORS) and the
emblem's rose, orange and gold (p3d.brand LOGO_COLORS "brand") for the glow; CREAM is the paper's light."""
import numpy as np

from p3d import brand as BR
from p3d import words as PW

GOLD, ORANGE, ROSE = BR.LOGO_COLORS["gold"], BR.LOGO_COLORS["orange"], BR.LOGO_COLORS["rose"]
CREAM = "#fbecd6"


def _ss(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


class Keepsake:
    """An instant photograph made of light: a cream frame (deeper at the bottom), a warm glow inside it from
    the emblem's gold at the top to its rose at the bottom, and one act of care drawn in its practice's
    colour. It faces the camera, drifts along `path(t)` and tilts gently. Its first batch (frame and drawing)
    is what a word made from it takes its particles from."""

    wants_camera = True

    def __init__(self, symbol, path, width, t_in=-1.0, t_out=99.0, fade=1.2, roll=0.0, spin=0.0, bright=1.0,
                 dissolve=None, n=(2600, 800, 3200), seed=0, layout=None, glow=None):
        self.path, self.W, self.t_in, self.t_out, self.fade = path, float(width), t_in, t_out, fade
        self.roll, self.spin, self.bright, self.dissolve = roll, spin, bright, dissolve
        self.layout = layout                  # a camera to face when the renderer gives none (checks, morph sources)
        self.boost = glow                     # optional function of t: extra light on the drawing (a memory lit up)
        rng = np.random.default_rng(seed)
        W, H = 1.0, 1.22                      # in widths
        side, top, bottom = 0.07, 0.07, 0.24
        nb, ns, nf = n
        # the frame: points spread evenly over the paper band
        pts = []
        while sum(len(p) for p in pts) < nb:
            q = rng.random((nb, 2)) * [W, H] - [W / 2, H / 2]
            inside = (np.abs(q[:, 0]) < W / 2 - side) & (q[:, 1] < H / 2 - top) & (q[:, 1] > -H / 2 + bottom)
            pts.append(q[~inside])
        self.frame = np.concatenate(pts)[:nb]
        # the drawing: the practice's symbol inside the picture area
        sp = BR.symbol_points(symbol, ns, seed=seed + 3)
        xy = sp["xy"] - sp["xy"].mean(axis=0)
        ph_w, ph_h = W - 2 * side, H - top - bottom
        k = 0.78 * min(ph_w / max(np.ptp(xy[:, 0]), 1e-6), ph_h / max(np.ptp(xy[:, 1]), 1e-6))
        cy = (H / 2 - top + (-H / 2 + bottom)) / 2
        self.draw = xy * k + [0.0, cy]
        # the glow inside the picture
        g = rng.random((nf, 2)) * [ph_w, ph_h] - [ph_w / 2, ph_h / 2] + [0.0, cy]
        self.fill = g
        v = np.clip((g[:, 1] - (cy - ph_h / 2)) / ph_h, 0, 1)[:, None]
        # mostly the emblem's rose, warming through its orange to a little gold at the top
        lo, hi = np.clip(v / 0.6, 0, 1), np.clip((v - 0.6) / 0.4, 0, 1)
        self.fill_col = (BR.lin(ROSE) * (1 - lo) + BR.lin(ORANGE) * lo) * (1 - hi) + BR.lin(GOLD) * hi
        self.draw_col = BR.lin(PW.COLORS[symbol] if symbol in PW.COLORS else GOLD)
        self.tw = rng.random(len(self.frame) + len(self.draw)) * 6.28

    def _alpha(self, t):
        a = float(_ss(self.t_in, self.t_in + self.fade, t) * (1.0 - _ss(self.t_out - self.fade, self.t_out, t)))
        if self.dissolve is not None:
            a *= float(1.0 - _ss(self.dissolve[0], self.dissolve[1], t))
        return a

    def _world(self, t, cam, uv):
        r, u, _f = cam.basis()
        ang = np.radians(self.roll + self.spin * t)
        rr, uu = r * np.cos(ang) + u * np.sin(ang), -r * np.sin(ang) + u * np.cos(ang)
        c = np.asarray(self.path(t), np.float64)
        return (c[None, :] + self.W * (uv[:, :1] * rr[None, :] + uv[:, 1:2] * uu[None, :])).astype(np.float32)

    def sample(self, t, cam=None):
        if cam is None:
            cam = PW._cam_at(self.layout, t)
        a = self._alpha(t)
        if t > self.t_out or t < self.t_in:
            return None
        b = self.bright
        lift = 1.0 if self.boost is None else 1.0 + float(self.boost(t))
        fr, dr = self._world(t, cam, self.frame), self._world(t, cam, self.draw)
        nb = len(fr)
        tw = 0.8 + 0.2 * np.sin(t * 1.1 + self.tw)
        pos = np.concatenate([fr, dr])
        col = np.concatenate([np.tile(BR.lin(CREAM) * 0.55 * b, (nb, 1)), np.tile(self.draw_col * 1.9 * b * lift, (len(dr), 1))])
        size = np.concatenate([np.full(nb, 0.012 * self.W), np.full(len(dr), 0.016 * self.W)]).astype(np.float32)
        first = dict(pos=pos, size=size, color=col, alpha=(a * tw).astype(np.float32), kind="soft")
        glow = dict(pos=self._world(t, cam, self.fill), size=0.06 * self.W, color=self.fill_col * 0.17 * b,
                    alpha=np.full(len(self.fill), 0.55 * a, np.float32), kind="soft")
        return [first, glow]
