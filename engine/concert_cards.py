"""Concert lockups over the moving bookend worlds, sized against Song 11 and the promo."""

import numpy as np
from PIL import Image, ImageDraw

from p3d.brand import logo_image
from titles import CG, JO, OF, _tracked

OPEN_RELEASE = 12.0
OPEN_GONE = 14.0
CONCERT_LINES = ("The Words of Mother’s Love", "That Bring Peace")
GOLD = (248, 215, 151, 255)
CREAM = (255, 246, 232, 255)
NAVY = (33, 46, 103, 255)
CORAL = (210, 61, 77, 255)
BLUE = (39, 72, 179, 255)


def ease(a, b, t):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3.0 - 2.0 * u)


class Cards:
    def __init__(self, width, height, config):
        self.w, self.h, self.cfg = width, height, config
        self.s = height / 1080
        self.layers = {name: self.build(name) for name in ("concert", "song", "signature", "pastel")}

    def build(self, kind):
        w, h, s = self.w, self.h, self.s
        x = w * 0.5
        img = Image.new("RGBA", (w, h))
        d = ImageDraw.Draw(img)

        def emblem(cx, y, span, align="center"):
            logo = logo_image(220, pad=0)
            logo.thumbnail((round(span * w), h), Image.Resampling.LANCZOS)
            left = cx - logo.width * 0.5 if align == "center" else cx
            img.alpha_composite(logo, (round(left), round(y * h)))
            return logo.width, logo.height

        def text(y, words, font, fill=CREAM, left=x, anchor="mm"):
            d.text((left, y * h), words, font=font, fill=fill, anchor=anchor)

        def rule(y, half):
            d.line((x - half * s, y * h, x + half * s, y * h), fill=GOLD, width=max(1, round(2 * s)))

        if kind == "concert":
            emblem(x, 0.21, 0.10)
            _tracked(d, (x, 0.398 * h), "HEALING CONCERT", JO(500, 30*s), GOLD, 9*s)
            text(0.49, CONCERT_LINES[0], CG(500, 96*s))
            text(0.585, CONCERT_LINES[1], CG(500, 70*s, it=True))
            rule(0.655, 60)
            _tracked(d, (x, 0.705 * h), "LAS VEGAS", JO(400, 26*s), GOLD, 8*s)
        elif kind == "song":
            first, second = self.cfg["lines"]
            text(0.43, first, CG(600, 126*s))
            text(0.56, second, CG(500, 112*s, it=True))
            rule(0.65, 76)
        elif kind == "signature":
            left = 0.05 * w
            reference = logo_image(220, pad=0)
            logo_height = 0.09 * w * reference.height / reference.width
            y = 0.91 - logo_height / h
            logo_width, _ = emblem(left, y, 0.09, align="left")
            tx = left + logo_width + 24 * s
            text(y + 0.033, " ".join(self.cfg["lines"]), CG(600, 43*s), left=tx, anchor="lm")
            text(y + 0.076, " ".join(CONCERT_LINES), CG(500, 34*s, it=True), left=tx, anchor="lm")
        else:
            _tracked(d, (x, 0.43 * h), "HEALING CONCERT", OF(600, 30*s), CORAL, 8*s)
            text(0.502, "The Words of", OF(500, 71*s), NAVY)
            text(0.625, "Mother’s Love", OF(800, 154*s), CORAL)
            text(0.782, "That Bring Peace", OF(800, 110*s), BLUE)

        rect = img.getbbox()
        return img.crop(rect), rect[:2]

    def apply(self, rgb, t):
        layers = []
        if t < 6.0:
            layers.append(("concert", 1 - ease(4.9, 6.0, t)))
        if 5.4 < t < OPEN_GONE:
            layers.append(("song", ease(5.4, 6.4, t) * (1 - ease(OPEN_RELEASE, OPEN_GONE, t))))
        for a, b in self.cfg["windows"]:
            if a < t < b:
                layers.append(("signature", ease(a, a + 0.7, t) * (1 - ease(b - 0.7, b, t))))
                break
        start, full = self.cfg["pastel"]
        if t > start:
            layers.append(("pastel", ease(start, full, t)))
        if not layers:
            return rgb
        image = Image.fromarray(rgb).convert("RGBA")
        for name, alpha in layers:
            source, position = self.layers[name]
            if alpha < 1.0:
                source = source.copy()
                source.putalpha(source.getchannel("A").point(lambda value: round(value * alpha)))
            image.alpha_composite(source, position)
        return np.asarray(image.convert("RGB"))


class TitleDust:
    """Lift moving points from the letter outlines at the title changes."""

    wants_camera = True

    def __init__(self, camera, lines):
        from p3d.api import lin
        from p3d.words import GLOWS, LABELS

        self.camera = camera
        cards = Cards(960, 540, dict(lines=lines, windows=(), pastel=(50.0, 51.0)))
        rng = np.random.default_rng(31)
        self.points = {}
        for name in ("concert", "song"):
            image, offset = cards.layers[name]
            y, x = np.nonzero(np.asarray(image.getchannel("A")) > 160)
            pick = rng.choice(len(x), min(4200, len(x)), replace=False)
            coords = np.column_stack(((x[pick] + offset[0]) / cards.w, 1 - (y[pick] + offset[1]) / cards.h))
            drift = rng.normal(size=coords.shape) * (0.048, 0.032)
            color = np.array([lin(GLOWS[label]) for label in LABELS])[rng.integers(0, 9, len(pick))]
            self.points[name] = coords, drift, color, rng.random(len(pick))

    def sample(self, t, cam=None):
        cam = cam or self.camera.state(t)
        out = []
        right, up, forward = cam.basis()
        depth = 20.0
        half = depth * np.tan(np.deg2rad(cam.fov) * 0.5)
        center = cam.pos + forward * depth
        for name, start, end, arrival in (("concert", 4.9, 6.1, False), ("song", 5.4, 6.5, True),
                                          ("song", OPEN_RELEASE, OPEN_GONE, False)):
            if not start < t < end:
                continue
            progress = (t - start) / (end - start)
            xy, velocity, color, phase = self.points[name]
            travel = 1 - progress if arrival else progress
            moved = (xy - 0.5) + velocity * travel
            position = center + 2 * half * (moved[:, :1] * cam.aspect * right + moved[:, 1:] * up)
            alpha = 0.55 * np.sin(np.pi * progress) * (0.55 + 0.45 * np.sin(phase * 25 + t * 12) ** 2)
            out.append(dict(pos=position, color=color, alpha=alpha, size=0.015, emit=0.9,
                            kind="spark", dof=0.0, fog=0.0, reflect=False))
        return out


class LakeLights:
    """Nine coloured lights gliding over the opening lake with reflections."""

    def __init__(self):
        from p3d.api import lin
        from p3d.words import GLOWS, LABELS

        rng = np.random.default_rng(92)
        self.pos = rng.uniform((-44, 0.25, -78), (44, 1.4, -25), size=(72, 3))
        self.phase = rng.uniform(0, 2 * np.pi, size=len(self.pos))
        self.colors = np.array([lin(GLOWS[label]) for label in LABELS])[np.arange(len(self.pos)) % 9]
        self.sizes = rng.uniform(0.035, 0.15, len(self.pos))

    def sample(self, t):
        if t >= OPEN_GONE:
            return None
        p = self.pos.copy()
        p[:, 0] += np.sin(self.phase + t * 0.5) * 0.35
        p[:, 1] += np.sin(self.phase + t * 0.8) * 0.10
        alpha = (0.45 + 0.25 * np.sin(self.phase + t * 1.2)) * (1 - ease(OPEN_RELEASE, OPEN_GONE, t))
        return dict(pos=p, color=self.colors, alpha=alpha, size=self.sizes, emit=1.5, kind="spark", reflect=True)


class PastelHearts:
    """The promo's small expression hearts drift at the sides of its wording."""

    wants_camera = True

    def __init__(self, camera, start, hold):
        from p3d.api import lin
        from p3d.words import NINE

        self.camera, self.start, self.hold = camera, start, hold
        rng = np.random.default_rng(172)
        self.x = np.concatenate((rng.uniform(0.04, 0.20, 13), rng.uniform(0.80, 0.96, 13)))
        self.y = rng.random(len(self.x))
        self.depth = rng.uniform(13.0, 25.0, len(self.x))
        self.phase = rng.uniform(0, 2 * np.pi, len(self.x))
        self.size = rng.uniform(0.30, 0.70, len(self.x))      # about 20 to 45 px tall at 1080p, as in the promo
        self.colors = np.array([lin(color) for color in NINE])[np.arange(len(self.x)) % 9]

    def sample(self, t, cam=None):
        if not self.start < t < self.hold + 1.0:
            return None
        cam = cam or self.camera.state(t)
        right, up, forward = cam.basis()
        y = (self.y + 0.023 * (t - self.start)) % 1.0
        x = self.x + 0.009 * np.sin(self.phase + t * 0.85)
        plane = self.depth * np.tan(np.deg2rad(cam.fov) * 0.5)
        pos = (cam.pos + self.depth[:, None] * forward +
               ((2*x - 1) * plane * cam.aspect)[:, None] * right + ((2*y - 1) * plane)[:, None] * up)
        edges = np.clip(np.minimum(y, 1 - y) * 9, 0.0, 1.0)
        alpha = 0.78 * edges * ease(self.start, self.start + 1.2, t)
        rotation = np.column_stack((0.33 * np.sin(self.phase + 0.9 * t), np.zeros(len(self.x))))
        return dict(pos=pos, size=self.size, color=self.colors, alpha=alpha, kind="heart", rot=rotation,
                    paint=1.0, paint_light=0.0, dof=0.0, reflect=False)
