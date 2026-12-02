"""Song 1 rich version: the music-driven point sets of "Living Constellations" (2026-12-02).

Every set here is a pure function of the video time t (engine/p3d/api.py) and reads the measured music through
engine/music_react_s01.py, so any frame of a parallel render is the same. Everything is laid out on the sky:
`Sky` turns (x, y, depth) metres on the picture plane into world points, so the camera may stay as approved
(looking up 59 degrees into open deep space, no ground, no water, no horizon).

    StarPeople      people of light drawn as constellations (stars at the joints, fine lines, a long robe
                    outlined in small stars, a faceless soft head): posed by the skeleton actors of
                    engine/p3d/actor.py, mapped upright onto the sky; they form star by star, glow on the beat,
                    hearts that can light, and can rise as comets to a place in the sky
    InstrumentStars star layers at several depths, each star belonging to one instrument group, flaring on
                    that group's measured hits (a different few stars on every hit)
    Nebula          deep, slow clouds of coloured light behind everything, breathing with the swell, the tuba
                    and the low brass, coloured by section
    ShootingStars   streaks on the strongest cymbal and trumpet hits
    Rings           rings of light that spread from a place on every timpani hit
    MorningStar     the warm four-point star of the song, pulsing on beats and bar lines
    Seeds           the nine dim places of the wheel, waiting; they breathe on the downbeats
    Threads         light passed hand to hand (never touching), one link per beat
    Torches         a flame-star in a raised hand, flaring on trumpet hits
    Beams           tapering beams from the torches up to Mother's light, pulses running up them on beats
    Rain            light falling from above into the people (power and strength)
    Stream          a stream of light from one hand into another's heart (encouragement)
    Bloom           new stars that bloom out round a place (the world answering)
    FarPeople       many small far constellation people across the sky, joined by a net of gold on hits
    NineAurora      nine slow ribbons in the campaign colours, waving with the horns and trumpets
    Gain            any point set multiplied by a function of time
"""
import numpy as np

from p3d.actor import Actor
from p3d.api import hash01, lin, ribbon

TAU = 2.0 * np.pi


def h1(i, salt=0):
    """One reproducible number in 0..1 for the integer i (the same on every machine)."""
    return float(hash01(1, salt=int(i) * 7919 + int(salt) * 104729 + 1)[0])


def ss(a, b, x):
    u = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def win(t, t0, t1, fin=1.0, fout=1.0):
    return float(ss(t0, t0 + fin, t) * (1.0 - ss(t1 - fout, t1, t)))


def _rng(seed):
    return np.random.default_rng(seed)


class Sky:
    """The picture plane through `center` seen from `eye`: x right, y up, d away from the camera (metres)."""

    def __init__(self, eye, center):
        self.eye, self.c = np.asarray(eye, np.float64), np.asarray(center, np.float64)
        d = self.c - self.eye
        self.dist = float(np.linalg.norm(d))
        self.D = d / self.dist
        r = np.cross(self.D, (0.0, 1.0, 0.0))
        self.R = r / np.linalg.norm(r)
        self.U = np.cross(self.R, self.D)

    def p(self, x, y, d=0.0):
        """One point, or arrays of points (x, y, d broadcast)."""
        x, y, d = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(y, np.float64), np.asarray(d, np.float64))
        out = self.c + x[..., None] * self.R + y[..., None] * self.U + d[..., None] * self.D
        return out

    def scale(self, d):
        """How much bigger a thing must be at depth d to look the same size as on the plane."""
        return (self.dist + d) / self.dist


# ----------------------------------------------------------------------------------------- utilities
class Gain:
    """Wraps a point set; its light is multiplied by fn(t) (0 hides it)."""

    def __init__(self, ps, fn):
        self.ps, self.fn = ps, fn
        self.wants_camera = getattr(ps, "wants_camera", False)

    def sample(self, t, cam=None):
        g = float(self.fn(t))
        if g <= 0.002:
            return None
        out = self.ps.sample(t, cam) if self.wants_camera else self.ps.sample(t)
        if out is None:
            return None
        lst = out if isinstance(out, list) else [out]
        res = []
        for b in lst:
            if b is None:
                continue
            b = dict(b)
            b["alpha"] = np.asarray(b.get("alpha", 1.0)) * g
            if "alpha2" in b:
                b["alpha2"] = np.asarray(b["alpha2"]) * g
            res.append(b)
        return res


# ----------------------------------------------------------------------------------------- people of light
ROBE_N = 34          # stars along each side of a robe
JOINTS = ("crown", "neck", "chest", "heart", "pelvis", "shoulder.L", "shoulder.R", "elbow.L", "elbow.R", "wrist.L",
          "wrist.R", "fingertips.L", "fingertips.R", "hip.L", "hip.R", "knee.L", "knee.R", "ankle.L", "ankle.R",
          "toe.L", "toe.R", "palm.L", "palm.R")
J = {n: i for i, n in enumerate(JOINTS)}
LINES = (("neck", "chest"), ("chest", "pelvis"), ("neck", "shoulder.L"), ("neck", "shoulder.R"),
         ("shoulder.L", "elbow.L"), ("elbow.L", "wrist.L"), ("wrist.L", "fingertips.L"),
         ("shoulder.R", "elbow.R"), ("elbow.R", "wrist.R"), ("wrist.R", "fingertips.R"),
         ("ankle.L", "toe.L"), ("ankle.R", "toe.R"))
LEG_LINES = (("pelvis", "hip.L"), ("pelvis", "hip.R"), ("hip.L", "knee.L"), ("knee.L", "ankle.L"),
             ("hip.R", "knee.R"), ("knee.R", "ankle.R"))
STAR_JOINTS = ("crown", "neck", "chest", "pelvis", "shoulder.L", "shoulder.R", "elbow.L", "elbow.R", "wrist.L",
               "wrist.R", "fingertips.L", "fingertips.R", "knee.L", "knee.R", "ankle.L", "ankle.R", "toe.L", "toe.R")
# the order the stars come out in when a person forms (from the heart outward)
FORM_ORDER = ("heart", "chest", "neck", "crown", "pelvis", "shoulder.L", "shoulder.R", "elbow.L", "elbow.R",
              "wrist.L", "wrist.R", "fingertips.L", "fingertips.R", "hip.L", "hip.R", "knee.L", "knee.R",
              "ankle.L", "ankle.R", "toe.L", "toe.R", "palm.L", "palm.R")


class Person:
    """One person of light: an Actor plus how it is drawn and when."""

    def __init__(self, actor, color="#ffe2b0", color2="#f6c88a", form=(0.0, 2.0), leave=None, up_to=None,
                 heart=None, seed=0, bright=1.0):
        self.a = actor
        self.col, self.col2 = lin(color), lin(color2)
        self.form = form              # (t0, seconds): the stars come out in FORM_ORDER over that time
        self.leave = leave            # (t0, seconds): rise as a comet to up_to (sky x, y) and go
        self.up_to = up_to
        self.heart = heart or (lambda t: 0.0)    # extra heart glow 0..1
        self.seed = seed
        self.bright = bright
        self.order = np.array([FORM_ORDER.index(n) / (len(FORM_ORDER) - 1) for n in JOINTS])


class StarPeople:
    """A group of people sharing one stage (life size metres, x right, y up, z toward the camera), mapped
    upright onto the sky: stage point s goes to sky.p(origin_x + S*s.x, origin_y + S*s.y, origin_d - S*s.z)."""

    def __init__(self, sky, people, origin=(0.0, -128.0, -60.0), scale=40.0, music=None, glow=1.0):
        self.sky, self.people, self.o, self.S, self.M = sky, people, np.asarray(origin, np.float64), float(scale), music
        self.glow = glow
        r = _rng(5)
        self.rs = r.random((len(people), 2, ROBE_N, 3))
        self.fill = r.random((len(people), 140, 3))

    def stage_to_world(self, s):
        s = np.asarray(s, np.float64)
        return self.sky.p(self.o[0] + self.S * s[..., 0], self.o[1] + self.S * s[..., 1], self.o[2] - self.S * s[..., 2])

    def place(self, i, t, name):
        """A named place of person i at t, in the world (for other effects: hands, hearts)."""
        return self.stage_to_world(self.people[i].a.where(t, name))

    def _pts(self, p, t):
        return np.array([p.a.where(t, n) for n in JOINTS])

    def _robe(self, P, k, i):
        """The robe's outline (two sides from the shoulders to the hem) and fill points, stage space."""
        sh = [P[J["shoulder.L"]], P[J["shoulder.R"]]]
        hip = [P[J["hip.L"]], P[J["hip.R"]]]
        an = [P[J["ankle.L"]], P[J["ankle.R"]]]
        pel = P[J["pelvis"]]
        mid_an = 0.5 * (an[0] + an[1])
        sides = []
        for s in (0, 1):
            out = hip[s] + (hip[s] - pel) * 0.55
            hem = an[s] + (an[s] - mid_an) * 0.35 + (0.0, -0.03, 0.0)
            hem = hem + np.sign((hip[s] - pel)[0] + 1e-9) * np.array([0.10, 0.0, 0.0])
            u = np.linspace(0.0, 1.0, ROBE_N)[:, None]
            a = np.where(u < 0.4, 1.0, 0.0)
            seg1 = sh[s] + (out - sh[s]) * (u / 0.4)
            seg2 = out + (hem - out) * ((u - 0.4) / 0.6)
            line = a * seg1 + (1.0 - a) * seg2
            line = line + (self.rs[i, s] - 0.5) * 0.012
            sides.append(line)
        hem_line = sides[0][-1] + (sides[1][-1] - sides[0][-1]) * np.linspace(0.0, 1.0, 16)[:, None]
        # fill: between the two sides at the same height
        f = self.fill[i]
        k1 = (f[:, 0] * (ROBE_N - 1)).astype(int)
        fill = sides[0][k1] + (sides[1][k1] - sides[0][k1]) * f[:, 1:2]
        fill = fill + (f[:, 2:3] - 0.5) * np.array([[0.0, 0.0, 0.08]])
        return sides, hem_line, fill

    def sample(self, t):
        M = self.M
        beat = M.beat(t) if M else 0.0
        down = M.downbeat(t) if M else 0.0
        sw = M.swell(t) if M else 0.5
        out = []
        for i, p in enumerate(self.people):
            f0, fd = p.form
            if t < f0 - 0.1:
                continue
            P = self._pts(p, t)
            lvl = np.clip((t - (f0 + fd * p.order)) / 0.35, 0.0, 1.0)        # each star comes out on its turn
            flash = np.exp(-np.maximum(t - (f0 + fd * p.order), 0.0) / 0.4) * (lvl > 0)
            grow = float(ss(f0 + 0.4 * fd, f0 + fd + 0.8, t))                   # the lines and the robe
            go = 0.0
            if p.leave is not None:
                go = float(ss(p.leave[0], p.leave[0] + p.leave[1], t))
                if go >= 0.999:
                    continue
            W = self.stage_to_world(P)
            if go > 0.0:
                tgt = self.sky.p(p.up_to[0], p.up_to[1], 0.0)
                cen = W.mean(axis=0)
                e = go * go * (3.0 - 2.0 * go)
                W = cen + (W - cen) * (1.0 - 0.85 * e)       # gathers in
                W = W + (tgt - cen) * e                        # and flies up
            fade = 1.0 - go ** 3
            g = p.bright * self.glow * (0.75 + 0.35 * sw) * fade
            col = p.col
            # the stars at the joints
            idx = [J[n] for n in STAR_JOINTS]
            sz = self.S * 0.034 * (1.0 + 0.35 * beat + 0.4 * flash[idx])
            out.append(dict(pos=W[idx], size=sz, color=col * 1.1 + 0.15, alpha=g * lvl[idx] * (0.85 + 0.15 * down),
                            emit=1.4 + 1.5 * flash[idx], kind="spark", twinkle=0.35, dof=0.0, fog=0.2, reflect=False))
            # the head: a soft faceless glow with a fine halo of stars round it
            head = 0.55 * W[J["crown"]] + 0.45 * W[J["neck"]]
            hr = self.S * 0.13
            out.append(dict(pos=head[None], size=hr * 2.2, color=col, alpha=g * 0.55 * lvl[J["crown"]], kind="soft",
                            dof=0.0, fog=0.2, reflect=False))
            a = np.linspace(0.0, TAU, 14, endpoint=False) + 0.2 * t
            ring = head[None] + hr * 0.95 * (np.cos(a)[:, None] * self.sky.R + np.sin(a)[:, None] * self.sky.U)
            out.append(dict(pos=ring, size=self.S * 0.012, color=col + 0.2, alpha=g * 0.8 * grow, kind="soft",
                            emit=1.5, dof=0.0, fog=0.2, reflect=False))
            # the heart: it can light (a gift of love), and it breathes on the bar lines
            hg = float(p.heart(t))
            hs = self.S * (0.05 + 0.06 * hg + 0.02 * down)
            out.append(dict(pos=W[J["heart"]][None], size=hs * 2.2, color=lin("#ffd9a0") * 0.7 + col * 0.4,
                            alpha=g * (0.3 + 0.45 * hg) * lvl[J["heart"]], kind="soft", dof=0.0, fog=0.0, reflect=False))
            out.append(dict(pos=W[J["heart"]][None], size=hs * 0.6, color=np.array([1.0, 0.92, 0.8]),
                            alpha=g * (0.5 + 0.4 * hg) * lvl[J["heart"]], emit=1.4, kind="spark", dof=0.0, fog=0.0,
                            reflect=False))
            # the lines of the body
            pa = np.array([J[x] for x, _ in LINES])
            pb = np.array([J[y] for _, y in LINES])
            la = g * grow * np.minimum(lvl[pa], lvl[pb]) * 0.55
            out.append(dict(pos=W[pa], pos2=W[pb], size=self.S * 0.006, color=col * 1.1, alpha=la, kind="line",
                            dof=0.0, fog=0.2, reflect=False))
            # the robe: two sides and the hem in small stars, a faint fill of dust inside
            if grow > 0.0:
                sides, hem, fill = self._robe(P, grow, i)
                pts = np.concatenate([sides[0], sides[1], hem])
                Wr = self.stage_to_world(pts)
                Wf = self.stage_to_world(fill)
                if go > 0.0:
                    Wr = cen + (Wr - cen) * (1.0 - 0.85 * e) + (tgt - cen) * e
                    Wf = cen + (Wf - cen) * (1.0 - 0.85 * e) + (tgt - cen) * e
                u = np.concatenate([np.linspace(0, 1, ROBE_N), np.linspace(0, 1, ROBE_N), np.ones(16)])
                ar = g * np.clip((grow * 1.3 - u * 0.3), 0.0, 1.0) * 0.8
                tw = 0.8 + 0.2 * np.sin(7.0 * t + np.arange(len(u)) * 1.7)
                out.append(dict(pos=Wr, size=self.S * 0.011, color=p.col2 * 1.1, alpha=ar * tw, emit=1.2, kind="soft",
                                dof=0.0, fog=0.2, reflect=False))
                out.append(dict(pos=Wf, size=self.S * 0.03, color=p.col2 * 0.6, alpha=g * grow * 0.13, kind="soft",
                                dof=0.0, fog=0.2, reflect=False))
                # a few lines joining the robe's stars, like a constellation's drawing
                k = np.arange(0, ROBE_N - 1, 3)
                for s in (sides[0], sides[1]):
                    Ws = self.stage_to_world(s)
                    if go > 0.0:
                        Ws = cen + (Ws - cen) * (1.0 - 0.85 * e) + (tgt - cen) * e
                    out.append(dict(pos=Ws[k], pos2=Ws[np.minimum(k + 3, ROBE_N - 1)], size=self.S * 0.004,
                                    color=p.col2, alpha=g * grow * 0.35, kind="line", dof=0.0, fog=0.2, reflect=False))
            # the comet's tail as it rises
            if go > 0.0:
                c0 = self.stage_to_world(P).mean(axis=0)
                pts = c0[None] + (W.mean(axis=0) - c0)[None] * np.linspace(0.0, 1.0, 20)[:, None]
                al = np.linspace(0.0, 0.5, 20) * (1.0 - go) * 1.6
                out.append(ribbon(pts, width=np.linspace(0.5, 6.0, 20), color=col, alpha=al, emit=1.4, dof=0.0,
                                  fog=0.0, reflect=False))
        return out


# ----------------------------------------------------------------------------------------- the sky's layers
GROUP_STYLE = {   # colour, kind, size (metres on the plane), share of stars that flare on one hit, base alpha
    "trumpets": ("#ffd98a", "spark", 1.8, 0.30, 0.10),
    "horns": ("#ffb0cc", "spark", 1.5, 0.30, 0.10),
    "low_brass": ("#b9a2ff", "soft", 3.6, 0.35, 0.10),
    "tuba": ("#8d7dff", "soft", 6.0, 0.5, 0.06),
    "snare": ("#e8f2ff", "spark", 0.9, 0.18, 0.06),
    "cymbals": ("#c8fbff", "spark", 1.2, 0.25, 0.08),
    "timpani": ("#ffb489", "soft", 4.0, 0.4, 0.05),
}


class InstrumentStars:
    """Stars at several depths, each belonging to one instrument group; on every hit of that group a different
    share of its stars flares (attack and decay from music_react_s01.SHAPE). `gain(t)` scales everything;
    `groups` limits which groups are here; `region` (x0, x1, y0, y1) on the plane at depth 0."""

    def __init__(self, sky, music, n=2600, depth=(-120.0, 700.0), region=(-260.0, 260.0, -150.0, 150.0),
                 groups=None, gain=None, seed=17):
        self.sky, self.M = sky, music
        self.gain = gain or (lambda t: 1.0)
        groups = groups or list(GROUP_STYLE)
        r = _rng(seed)
        self.sets = []
        per = n // len(groups)
        for gi, gname in enumerate(groups):
            colr, kind, size, share, base = GROUP_STYLE[gname]
            d = r.uniform(depth[0], depth[1], per)
            k = self.sky.scale(d)
            x = r.uniform(region[0], region[1], per) * k
            y = r.uniform(region[2], region[3], per) * k
            if gname == "trumpets":                 # the trumpets' glints live higher in the sky
                y = np.abs(y) * 0.9 + 10.0 * k
            if gname in ("tuba", "low_brass", "timpani"):   # the low voices lower and deeper
                y = -np.abs(y) * 0.8
            pos = self.sky.p(x, y, d)
            c = lin(colr)[None] * (0.8 + 0.4 * r.random((per, 1)))
            self.sets.append(dict(name=gname, pos=pos, size=size * k * (0.6 + 0.8 * r.random(per)), color=c,
                                  kind=kind, share=share, base=base, sel=r.random(per), ph=r.random(per)))

    def sample(self, t):
        G = float(self.gain(t))
        if G <= 0.002:
            return None
        out = []
        for s in self.sets:
            ts, st = self.M.inst.get(s["name"], (np.zeros(0), np.zeros(0)))
            from music_react_s01 import SHAPE, DEFAULT_SHAPE
            atk, dec = SHAPE.get(s["name"], DEFAULT_SHAPE)
            lo = int(np.searchsorted(ts, t - dec * 6.0))
            hi = int(np.searchsorted(ts, t + atk))
            fl = np.zeros(len(s["sel"]))
            for h in range(lo, hi):
                dt = t - ts[h]
                env = (np.clip(1.0 + dt / atk, 0.0, 1.0) ** 2) if dt < 0 else np.exp(-dt / dec)
                # which stars this hit lights: a hashed window of the 0..1 selection numbers
                c0 = h1(h, salt=sum(map(ord, s["name"])))
                d = np.abs(((s["sel"] - c0) + 0.5) % 1.0 - 0.5)
                fl += env * st[h] * (d < s["share"] * 0.5)
            fl = np.minimum(fl, 1.5)
            tw = 0.7 + 0.3 * np.sin(t * (1.3 + 2.0 * s["ph"]) + s["ph"] * 40.0)
            soft = s["kind"] == "soft"
            a = G * (0.7 * s["base"] * tw + (0.35 if soft else 0.8) * fl)
            vis = a > 0.01
            if not vis.any():
                continue
            out.append(dict(pos=s["pos"][vis], size=s["size"][vis] * (1.0 + (0.25 if soft else 0.8) * fl[vis]), color=s["color"][vis],
                            alpha=a[vis], emit=1.0 + 2.0 * fl[vis], kind=s["kind"], dof=0.0, fog=0.1, reflect=False))
        return out


SECTION_TINTS = [   # nebula colours per sync section (three colours each)
    ("#1a1450", "#2a1d6a", "#3a2a7a"),       # 1 intro: deep indigo
    ("#2b1d70", "#5a2f8a", "#7a4aa8"),       # 2 fanfare: violet
    ("#20306a", "#3d2a80", "#6a3a8a"),       # 3 the work: blue violet
    ("#4a2a70", "#7a3a7a", "#a85a7a"),       # 4 unity: plum and rose (Mother's joy)
    ("#3a2a80", "#7a4aa8", "#b07a5a"),       # 5 torches: violet and gold
    ("#5a2a6a", "#a8507a", "#d0905a"),       # 6 arise: rose gold
    ("#5a2a5a", "#a8506a", "#c08a50"),       # 7 glory: rose gold, warm
    ("#101640", "#1d2a5a", "#3a2a6a"),       # 8 quiet: deep blue hush
    ("#2a2a80", "#5a3aa8", "#3a7aa8"),       # 9 build: violet and teal
    ("#3a2470", "#7a3a90", "#a8704a"),       # 10 theme: violet, rose and gold
    ("#3a1d5a", "#7a3a6a", "#9a7050"),       # 11 final: warm violet and gold
]


class Nebula:
    """Deep, slow clouds of coloured light behind the stars: big soft points in layers. Their brightness follows
    the swell, the tuba and the low brass; their colours follow the sections (crossfading over 4 s)."""

    def __init__(self, sky, music, n=520, depth=(250.0, 900.0), gain=None, seed=23):
        self.sky, self.M = sky, music
        self.gain = gain or (lambda t: 1.0)
        r = _rng(seed)
        d = r.uniform(depth[0], depth[1], n)
        k = self.sky.scale(d)
        # clouds in a few drifting lanes (like the arms of a galaxy) rather than evenly
        lane = r.integers(0, 4, n)
        u = r.uniform(-1.0, 1.0, n)
        x = u * 300.0
        y = 45.0 * np.sin(u * 2.2 + lane * 1.6) + (lane - 1.5) * 55.0 + r.normal(0.0, 22.0, n)
        self.base = np.stack([x * k, y * k, d], 1)
        self.size = r.uniform(40.0, 130.0, n) * k
        self.ci = r.integers(0, 3, n)
        self.s = r.random((n, 3))
        self.low = r.random(n) < 0.45            # these breathe with the low brass

    def _tint(self, t):
        st = self.M.starts
        k = self.M.section(t)
        a = np.array([lin(c) for c in SECTION_TINTS[min(k, len(SECTION_TINTS) - 1)]])
        if k > 0:
            b = np.array([lin(c) for c in SECTION_TINTS[k - 1]])
            w = float(ss(0.0, 4.0, t - st[k]))
            a = b * (1.0 - w) + a * w
        return a

    def sample(self, t):
        G = float(self.gain(t))
        if G <= 0.002:
            return None
        M = self.M
        sw, tu, lb = M.swell(t), M.env(t, "tuba", 0.3), M.env(t, "low_brass", 0.3)
        drift = np.stack([np.sin(t * 0.02 + self.s[:, 0] * TAU) * 10.0 + t * 0.15,
                          np.cos(t * 0.017 + self.s[:, 1] * TAU) * 6.0, np.zeros(len(self.s))], 1)
        b = self.base + drift
        pos = self.sky.p(b[:, 0], b[:, 1], b[:, 2])
        col = self._tint(t)[self.ci]
        breath = 0.5 + 0.5 * np.sin(t * 0.25 + self.s[:, 2] * TAU)
        a = 0.75 * (0.018 + 0.024 * sw + 0.016 * breath + np.where(self.low, 0.04 * tu + 0.025 * lb, 0.0))
        return dict(pos=pos, size=self.size * (1.0 + 0.08 * tu * self.low), color=col * 1.6, alpha=a * G, kind="soft",
                    dof=0.0, fog=0.0, reflect=False)


class ShootingStars:
    """A streak of light on each strong hit of the groups named, from a place hashed from the hit."""

    def __init__(self, sky, music, groups=(("cymbals", 0.55), ("trumpets", 0.8)), gain=None, life=0.9,
                 color="#fff3dc", region=(-220.0, 220.0, 20.0, 130.0), events=None, colors=None):
        """events: your own (time, strength) list instead of the groups' hits; colors: a list of colours the
        streaks take in turn (the nine colours) instead of one colour."""
        self.sky, self.M = sky, music
        self.gain = gain or (lambda t: 1.0)
        self.life, self.col, self.reg = life, lin(color), region
        self.cols = [lin(c) for c in colors] if colors else None
        ev = list(events) if events is not None else []
        if events is None:
            for g, thr in groups:
                ev += [(tt, s) for tt, s in music.hits(g, -1.0, 1e9, thr)]
        ev.sort()
        self.ev = ev

    def sample(self, t):
        G = float(self.gain(t))
        if G <= 0.002:
            return None
        out = []
        for k, (t0, s) in enumerate(self.ev):
            u = (t - t0) / self.life
            if u < 0.0 or u > 1.0:
                continue
            h = [h1(k, salt=j + 11) for j in range(5)]
            x0 = self.reg[0] + (self.reg[1] - self.reg[0]) * h[0]
            y0 = self.reg[2] + (self.reg[3] - self.reg[2]) * h[1]
            ang = np.radians(200.0 + 50.0 * h[2]) if h[3] < 0.5 else np.radians(-20.0 - 50.0 * h[2])
            L = 70.0 + 60.0 * s
            head = np.array([x0, y0]) + L * u * np.array([np.cos(ang), np.sin(ang)])
            tail = head - 0.45 * L * min(u * 3.0, 1.0) * np.array([np.cos(ang), np.sin(ang)])
            d = 150.0 + 300.0 * h[4]
            k2 = self.sky.scale(d)
            pts = self.sky.p(np.linspace(tail[0], head[0], 12) * k2, np.linspace(tail[1], head[1], 12) * k2, d)
            a = G * s * np.sin(np.pi * u) ** 0.6
            col = self.cols[k % len(self.cols)] if self.cols else self.col
            out.append(ribbon(pts, width=np.linspace(0.0, 1.4, 12) * k2, color=col,
                              alpha=np.linspace(0.0, 1.0, 12) * a, emit=2.0, dof=0.0, fog=0.0, reflect=False))
            out.append(dict(pos=pts[-1:], size=2.2 * k2, color=col * 0.5 + 0.5, alpha=a, emit=2.5, kind="spark", dof=0.0,
                            fog=0.0, reflect=False))
        return out


class Rings:
    """A ring of light spreading from at(t) on each hit of `group` (timpani): radius to `reach` metres."""

    def __init__(self, sky, music, at, group="timpani", min_strength=0.3, reach=140.0, life=1.6,
                 color="#ffc89a", gain=None, n=260):
        self.sky, self.M, self.at = sky, music, at
        self.ev = music.hits(group, -1.0, 1e9, min_strength)
        self.reach, self.life, self.col, self.n = reach, life, lin(color), n
        self.gain = gain or (lambda t: 1.0)
        self.a = np.linspace(0.0, TAU, n, endpoint=False)

    def sample(self, t):
        G = float(self.gain(t))
        if G <= 0.002:
            return None
        out = []
        for t0, s in self.ev:
            u = (t - t0) / self.life
            if u < 0.0 or u > 1.0:
                continue
            c = np.asarray(self.at(t0) if callable(self.at) else self.at, np.float64)
            r = self.reach * (1.0 - (1.0 - u) ** 2.2) * (0.6 + 0.4 * s)
            pts = c[None] + r * (np.cos(self.a)[:, None] * self.sky.R + 0.62 * np.sin(self.a)[:, None] * self.sky.U)
            a = G * s * (1.0 - u) ** 2.0 * 0.3
            out.append(dict(pos=pts, size=2.5 + 4.0 * u, color=self.col, alpha=a, emit=1.0, kind="soft",
                            dof=0.0, fog=0.0, reflect=False))
        return out


class MorningStar:
    """The warm star of the song: a bright core with a fine four-point glint and halo; it pulses on the beats,
    swells on the bar lines and with the music. pos(t) may move; gain(t) its strength."""

    def __init__(self, at, music, gain=None, size=7.0, color="#ffe6b8"):
        self.at, self.M = at, music
        self.gain = gain or (lambda t: 1.0)
        self.size, self.col = size, lin(color)

    def sample(self, t):
        g = float(self.gain(t))
        if g <= 0.002:
            return None
        M = self.M
        p = np.asarray(self.at(t) if callable(self.at) else self.at, np.float64)[None]
        b, d, sw = M.beat(t), M.downbeat(t), M.swell(t)
        tr = M.hit(t, "trumpets")
        s = self.size * (1.0 + 0.25 * b + 0.35 * d + 0.4 * tr)
        return [dict(pos=p, size=s * 9.0, color=self.col, alpha=g * (0.10 + 0.08 * sw + 0.08 * d), kind="soft",
                     dof=0.0, fog=0.0, reflect=False),
                dict(pos=p, size=s * 3.0, color=self.col, alpha=g * (0.25 + 0.2 * b), kind="soft", dof=0.0, fog=0.0,
                     reflect=False),
                dict(pos=p, size=s, color=self.col * 1.2 + 0.2, alpha=g, emit=2.6 + 2.0 * tr, kind="spark",
                     twinkle=0.2, dof=0.0, fog=0.0, reflect=False)]


class Seeds:
    """The nine places of the wheel as dim seeds of light in their colours, waiting; each breathes on the
    downbeats. lit[i] = (t0, t1): a seed burns bright between those times (its constellation is drawn there)."""

    def __init__(self, places, colors, music, t_in, lit=None, t_out=1e9):
        self.p = np.asarray(places, np.float64)
        self.c = np.array([lin(c) for c in colors])
        self.M, self.t_in, self.t_out = music, t_in, t_out
        self.lit = lit or {}
        self.order = np.arange(len(places))

    def sample(self, t):
        if t < self.t_in or t > self.t_out + 2.0:
            return None
        d = self.M.downbeat(t)
        on = ss(self.t_in + 0.35 * self.order, self.t_in + 0.35 * self.order + 0.6, t) * (1.0 - ss(self.t_out, self.t_out + 2.0, t))
        a = on * (0.35 + 0.25 * d)
        for i, (a0, _a1) in self.lit.items():
            a[i] *= 1.0 - 0.7 * ss(a0, a0 + 1.0, t)
        return [dict(pos=self.p, size=6.0 * (1.0 + 0.3 * d), color=self.c, alpha=a * 0.5, kind="soft", dof=0.0,
                     fog=0.0, reflect=False),
                dict(pos=self.p, size=2.0, color=self.c * 0.6 + 0.5, alpha=a, emit=1.6, kind="spark", dof=0.0, fog=0.0,
                     reflect=False)]


# ----------------------------------------------------------------------------------------- acts of light
class Threads:
    """Light passed hand to hand along a row of people (never touching): link k lights at times[k] and runs
    from person k's hand to person k+1's; pulses run along on the beats. people: StarPeople."""

    def __init__(self, sp, links, times, t_out, color="#ffd27a", music=None):
        self.sp, self.links, self.times, self.t_out = sp, links, times, t_out
        self.col, self.M = lin(color), music

    def sample(self, t):
        out = []
        b = self.M.beat(t) if self.M else 0.0
        fo = 1.0 - ss(self.t_out - 1.5, self.t_out, t)
        if fo <= 0.0:
            return None
        for (i, hi, j, hj), t0 in zip(self.links, self.times):
            g = float(ss(t0, t0 + 0.6, t))
            if g <= 0.0:
                continue
            a = self.sp.place(i, t, hi)
            c = self.sp.place(j, t, hj)
            mid = 0.5 * (a + c) + self.sp.sky.U * (np.linalg.norm(c - a) * 0.12)
            q = np.linspace(0.0, 1.0, 24)[:, None]
            pts = (1 - q) ** 2 * a + 2 * (1 - q) * q * mid + q * q * c
            n = max(2, int(24 * g))
            out.append(ribbon(pts[:n], width=1.2 + 0.8 * b, color=self.col, alpha=fo * (0.6 + 0.4 * b), emit=1.6,
                              pulse=(40.0, 8.0, 1.5, 60.0), dof=0.0, fog=0.0, reflect=False))
            out.append(dict(pos=np.stack([a, c]), size=5.0 * (1 + b), color=self.col, alpha=0.5 * g * fo, kind="soft",
                            dof=0.0, fog=0.0, reflect=False))
        return out


class Torches:
    """A flame-star in a hand of each person from times[k] (passed along the row), flaring on trumpet hits.
    hands[k] = (person index, place name)."""

    def __init__(self, sp, hands, times, t_out, music, color="#ffcf7a"):
        self.sp, self.hands, self.times, self.t_out, self.M = sp, hands, times, t_out, music
        self.col = lin(color)

    def where(self, k, t):
        i, h = self.hands[k]
        return self.sp.place(i, t, h) + self.sp.sky.U * 2.5

    def sample(self, t):
        fo = 1.0 - ss(self.t_out - 1.0, self.t_out, t)
        if fo <= 0.0:
            return None
        tr, b = self.M.hit(t, "trumpets"), self.M.beat(t)
        P, A = [], []
        for k, t0 in enumerate(self.times):
            g = float(ss(t0, t0 + 0.4, t))
            if g <= 0.0:
                continue
            P.append(self.where(k, t))
            A.append(g * fo)
        if not P:
            return None
        P, A = np.array(P), np.array(A)
        fl = 0.5 + 0.5 * np.sin(t * 17.0 + np.arange(len(P)) * 2.1)
        return [dict(pos=P, size=22.0 * (1.0 + 0.6 * tr), color=self.col, alpha=A * (0.25 + 0.2 * b), kind="soft",
                     dof=0.0, fog=0.0, reflect=False),
                dict(pos=P, size=5.0 * (1.0 + 0.8 * tr + 0.1 * fl), color=self.col * 1.3 + 0.1, alpha=A, emit=2.4 + 3 * tr,
                     kind="spark", twinkle=0.3, dof=0.0, fog=0.0, reflect=False)]


class Beams:
    """Tapering beams from each torch up to a far source; they grow over `grow` s from times[k]; a pulse runs
    up each beam on every beat."""

    def __init__(self, torches, src, times, t_out, music, grow=2.0, color="#ffe0a0"):
        self.T, self.src, self.times, self.t_out, self.M, self.grow = torches, src, times, t_out, music, grow
        self.col = lin(color)

    def sample(self, t):
        fo = 1.0 - ss(self.t_out - 2.0, self.t_out, t)
        if fo <= 0.0:
            return None
        s = np.asarray(self.src(t) if callable(self.src) else self.src, np.float64)
        b, sw = self.M.beat(t), self.M.swell(t)
        out = []
        for k, t0 in enumerate(self.times):
            g = float(ss(t0, t0 + self.grow, t))
            if g <= 0.0:
                continue
            a = self.T.where(k, t)
            q = np.linspace(0.0, g, 26)[:, None]
            bend = a + (s - a) * 0.5 + self.T.sp.sky.R * 0.0
            pts = (1 - q) ** 2 * a + 2 * (1 - q) * q * bend + q * q * s
            al = fo * (0.35 + 0.25 * sw + 0.25 * b) * (1.0 - q[:, 0] * 0.6)
            out.append(ribbon(pts, width=np.linspace(3.0, 0.8, 26), color=self.col, alpha=al, emit=1.5,
                              pulse=(160.0, 30.0, 2.0, 400.0), dof=0.0, fog=0.0, reflect=False))
        return out


class Rain:
    """Light falling from above into the people (power and strength), denser with the loudness; each drop
    falls from the top to a person's heart."""

    def __init__(self, sp, t0, t1, music, n=900, color="#ffe7b0", top=150.0, seed=31):
        self.sp, self.t0, self.t1, self.M = sp, t0, t1, music
        r = _rng(seed)
        self.n = n
        self.who = r.integers(0, len(sp.people), n)
        self.x = r.normal(0.0, 1.0, n)
        self.ph = r.random(n)
        self.sp_ = r.uniform(0.55, 1.0, n)
        self.top, self.col = top, lin(color)

    def sample(self, t):
        g = win(t, self.t0, self.t1, 1.5, 2.0)
        if g <= 0.0:
            return None
        hearts = np.array([self.sp.place(i, t, "heart") for i in range(len(self.sp.people))])
        dur = 2.6 / self.sp_
        u = ((t - self.t0) / dur + self.ph) % 1.0
        tgt = hearts[self.who]
        start = tgt + self.sp.sky.U[None] * self.top + self.sp.sky.R[None] * (self.x[:, None] * 40.0)
        e = u ** 1.6
        pos = start + (tgt - start) * e[:, None]
        a = g * (0.25 + 0.6 * self.M.loud(t)) * np.sin(np.pi * u) ** 0.5
        return dict(pos=pos, size=1.3, color=self.col, alpha=a, emit=1.6, kind="spark", vel=(tgt - start) / dur[:, None],
                    dof=0.0, fog=0.0, reflect=False)


class Stream:
    """A stream of small lights from src(t) to dst(t) between t0 and t1, its strength following `env(t)`."""

    def __init__(self, src, dst, t0, t1, env, n=260, color="#b48cff", arc=12.0, sky=None, seed=41):
        self.src, self.dst, self.t0, self.t1, self.env = src, dst, t0, t1, env
        r = _rng(seed)
        self.ph, self.j = r.random(n), r.normal(0.0, 1.0, (n, 2))
        self.col, self.arc, self.sky = lin(color), arc, sky

    def sample(self, t):
        g = win(t, self.t0, self.t1, 1.0, 1.5)
        if g <= 0.0:
            return None
        a, b = np.asarray(self.src(t), np.float64), np.asarray(self.dst(t), np.float64)
        u = (t * 0.6 + self.ph) % 1.0
        mid = 0.5 * (a + b) + self.sky.U * self.arc
        q = u[:, None]
        pos = (1 - q) ** 2 * a + 2 * (1 - q) * q * mid + q * q * b
        pos = pos + (self.sky.R[None] * self.j[:, :1] + self.sky.U[None] * self.j[:, 1:]) * 1.2 * np.sin(np.pi * q)
        al = g * (0.3 + 0.7 * float(self.env(t))) * np.sin(np.pi * u) ** 0.7
        return dict(pos=pos, size=1.4, color=self.col, alpha=al, emit=1.8, kind="spark", dof=0.0, fog=0.0,
                    reflect=False)


class Bloom:
    """New stars bloom out round at(t0) from t0 (the world answering a loving act): they fly out and stay,
    twinkling, until t_out."""

    def __init__(self, at, t0, t_out, color, n=220, reach=90.0, sky=None, seed=51, music=None, up=False):
        self.at, self.t0, self.t_out = at, t0, t_out
        r = _rng(seed)
        a = r.uniform(0.15, np.pi - 0.15, n) if up else r.uniform(0.0, TAU, n)
        d = reach * np.sqrt(r.random(n)) * (np.where(np.sin(a) > 0, 1.0, 1.0))
        self.off = np.stack([np.cos(a) * d, np.sin(a) * d * 0.7 + (0.25 * reach if up else 0.0)], 1)
        self.delay = d / reach * 0.8 + 0.2 * r.random(n)
        self.s = r.random(n)
        self.col = lin(color)
        self.sky, self.M = sky, music

    def sample(self, t):
        if t < self.t0 or t > self.t_out + 2.0:
            return None
        c = np.asarray(self.at(self.t0) if callable(self.at) else self.at, np.float64)
        u = np.clip((t - self.t0 - self.delay) / 1.2, 0.0, 1.0)
        e = 1.0 - (1.0 - u) ** 3
        pos = c[None] + (self.off[:, :1] * e[:, None]) * self.sky.R[None] + (self.off[:, 1:] * e[:, None]) * self.sky.U[None]
        fl = np.exp(-np.maximum(t - self.t0 - self.delay - 1.2, 0.0) / 0.8)
        b = self.M.beat(t) if self.M else 0.0
        a = (u > 0) * (0.35 + 0.6 * fl + 0.15 * b * self.s) * (1.0 - ss(self.t_out, self.t_out + 2.0, t))
        return dict(pos=pos, size=1.1 + 1.2 * self.s + 1.5 * fl, color=self.col * 0.8 + 0.25, alpha=a,
                    emit=1.4 + fl, kind="spark", twinkle=0.6, dof=0.0, fog=0.0, reflect=False)


class FarPeople:
    """Many small far constellation people across the sky (the light reaching the whole world): each appears
    on a hit after t0, a few stars and lines in the shape of a standing person with a light raised; a net of
    gold joins neighbours, growing with the build."""

    def __init__(self, sky, music, t0, t_out, n=72, seed=61, region=(-230.0, 230.0, -120.0, 120.0), depth=(80.0, 420.0),
                 net=True):
        self.net = net
        self.sky, self.M, self.t_out = sky, music, t_out
        r = _rng(seed)
        hits = sorted(music.hits("horns", t0, t_out - 8.0) + music.hits("trumpets", t0, t_out - 8.0))
        times = [h[0] for h in hits][:: max(1, len(hits) // n)][:n]
        while len(times) < n:
            times.append(t0 + (t_out - 8.0 - t0) * len(times) / n)
        self.born = np.array(sorted(times))
        d = r.uniform(depth[0], depth[1], n)
        k = sky.scale(d)
        x, y = r.uniform(region[0], region[1], n), r.uniform(region[2], region[3], n)
        inside = (np.abs(x) < 125.0) & (y > -45.0) & (y < 55.0)      # keep clear of the words in the middle
        y = np.where(inside, np.where(y > 5.0, y + 60.0, y - 55.0), y)
        corner = (x < -85.0) & (y < -75.0)                            # and of the signature in the bottom left
        y = np.where(corner, y + 60.0, y)
        self.c = sky.p(x * k, y * k, d)
        self.h = 9.0 * k * (0.8 + 0.4 * r.random(n))
        self.raise_ = r.random(n) < 0.6
        # stick figure in units of height: head, neck, hips, feet, hands
        # the net: each joins its two nearest neighbours on the picture (short links only)
        self.pairs = set()
        xy = self.c          # neighbours in space (near on the picture and at a similar depth)
        for i in range(n):
            dd = np.linalg.norm(xy - xy[i], axis=1)
            dd[i] = 1e9
            for j in np.argsort(dd)[:2]:
                if dd[j] < 50.0:
                    self.pairs.add((min(i, int(j)), max(i, int(j))))
        self.pairs = np.array(sorted(self.pairs)).reshape(-1, 2)
        self.col = lin("#ffe2b0")
        self.cols = np.array([lin(c) for c in ("#EA5A5E", "#F2B25E", "#F6CE46", "#5ABA5A", "#62B2FA", "#97A5FA",
                                               "#9E6AF6", "#EE62A6", "#8C9FEA")])

    def sample(self, t):
        if t < self.born[0] or t > self.t_out + 2.0:
            return None
        g = np.clip((t - self.born) / 0.5, 0.0, 1.0) * (1.0 - ss(self.t_out - 1.0, self.t_out + 2.0, t))
        on = g > 0
        if not on.any():
            return None
        R, U = self.sky.R, self.sky.U
        h = self.h[:, None]
        c = self.c
        head = c + U * h * 0.92
        neck = c + U * h * 0.78
        hip = c + U * h * 0.45
        fl = c - R * h * 0.12
        fr = c + R * h * 0.12
        hl = np.where(self.raise_[:, None], neck - R * h * 0.22 + U * h * 0.3, hip - R * h * 0.22)
        hr = neck + R * h * 0.2 + U * h * 0.32
        b = self.M.beat(t)
        P = np.concatenate([head, neck, hip, fl, fr, hl, hr])
        A = np.tile(g, 7)
        out = [dict(pos=P[np.tile(on, 7)], size=np.tile(self.h * 0.06, 7)[np.tile(on, 7)], color=self.col,
                    alpha=A[np.tile(on, 7)] * 0.9, emit=1.4, kind="spark", dof=0.0, fog=0.0, reflect=False)]
        segs = [(head, neck), (neck, hip), (hip, fl), (hip, fr), (neck, hl), (neck, hr)]
        p0 = np.concatenate([s[0] for s in segs])
        p1 = np.concatenate([s[1] for s in segs])
        a = np.tile(g, len(segs)) * 0.5
        m = a > 0.01
        out.append(dict(pos=p0[m], pos2=p1[m], size=np.tile(self.h * 0.012, len(segs))[m], color=self.col,
                        alpha=a[m], kind="line", dof=0.0, fog=0.0, reflect=False))
        # the light each one raises, in one of the nine colours
        ci = np.arange(len(self.c)) % 9
        out.append(dict(pos=hr[on] + U * self.h[on, None] * 0.06, size=self.h[on] * 0.5, color=self.cols[ci[on]],
                        alpha=g[on] * (0.35 + 0.3 * b), kind="soft", dof=0.0, fog=0.0, reflect=False))
        # the net: a link lights once both ends are there, brighter with the build and on downbeats
        if not self.net or len(self.pairs) == 0:
            return out
        pa, pb = self.pairs[:, 0], self.pairs[:, 1]
        ln = np.minimum(g[pa], g[pb])
        net = ln * (0.08 + 0.16 * self.M.build(t) + 0.22 * self.M.downbeat(t))
        m = net > 0.01
        if m.any():
            out.append(dict(pos=hr[pa][m], pos2=hr[pb][m], size=0.5, color=lin("#ffd27a"), alpha=net[m], kind="line",
                            dof=0.0, fog=0.0, reflect=False, pulse=(80.0, 20.0, 2.0, 200.0)))
        return out


class NineAurora:
    """Nine slow ribbons of light in the campaign colours across the top of the sky, waving with the horns
    and trumpets, brighter with the loudness."""

    def __init__(self, sky, music, colors, gain, depth=500.0, seed=71):
        self.sky, self.M, self.gain = sky, music, gain
        self.cols = [lin(c) for c in colors]
        self.d = depth
        r = _rng(seed)
        self.ph = r.random((9, 3))

    def sample(self, t):
        g = float(self.gain(t))
        if g <= 0.002:
            return None
        M = self.M
        k = self.sky.scale(self.d)
        hn, tr, ld = M.env(t, "horns", 0.3), M.env(t, "trumpets", 0.3), M.loud(t)
        out = []
        x = np.linspace(-320.0, 320.0, 60)
        for i in range(9):
            y0 = 40.0 + i * 11.0
            amp = 10.0 + 14.0 * (hn if i % 2 else tr)
            y = y0 + amp * np.sin(x / 90.0 + t * (0.3 + 0.1 * self.ph[i, 0]) + self.ph[i, 1] * TAU)
            pts = self.sky.p(x * k, y * k, self.d)
            al = g * (0.025 + 0.04 * ld) * np.sin(np.linspace(0.0, np.pi, 60)) ** 1.5
            out.append(ribbon(pts, width=(4.0 + 4.0 * ld) * k, color=self.cols[i], alpha=al, emit=1.0, dof=0.0,
                              fog=0.0, reflect=False))
        return out


class Rule:
    """A thin gold rule under a title: it draws out from its middle, twinkles on the beats, and goes back to
    sparkles. at (x, y) on the plane; half: half its length (metres)."""

    def __init__(self, sky, at, half, t0, t1, t_off, t_gone, music=None, color="#e8c070", n=90):
        self.sky, self.at, self.half = sky, at, half
        self.t0, self.t1, self.t_off, self.t_gone, self.M = t0, t1, t_off, t_gone, music
        self.col = lin(color)
        self.u = np.linspace(-1.0, 1.0, n)
        r = _rng(81)
        self.j = r.normal(0.0, 1.0, (n, 2))

    def sample(self, t):
        if t < self.t0 or t > self.t_gone:
            return None
        g = float(ss(self.t0, self.t1, t))
        off = float(ss(self.t_off, self.t_gone, t))
        show = np.abs(self.u) <= g
        x = self.at[0] + self.half * self.u + self.j[:, 0] * 14.0 * off
        y = self.at[1] + self.j[:, 1] * 8.0 * off + 10.0 * off * off
        pos = self.sky.p(x, y, 0.0)
        b = self.M.beat(t) if self.M else 0.0
        a = show * (1.0 - off) * (0.75 + 0.25 * b)
        out = [dict(pos=pos[show], size=0.9, color=self.col, alpha=a[show], emit=1.3, kind="soft", dof=0.0, fog=0.0,
                    reflect=False)]
        if off > 0.0:
            out.append(dict(pos=pos, size=1.2, color=self.col * 0.6 + 0.4, alpha=np.sin(np.pi * off) * 0.8, emit=1.8,
                            kind="spark", dof=0.0, fog=0.0, reflect=False))
        return out
