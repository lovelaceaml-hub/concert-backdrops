"""Travel through a spatial archive of engraved star outlines, with selective material reveals."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

import json
import numpy as np
import moderngl as gl
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "FirstLightHonors"))
from score import work, labels, ENV, PULSE, PEAKS, FLUX
from relief import build

sys.path.insert(0, str(HERE.parent / "FirstLightStarlight"))
from journey import Journey, model, matrix, setu, quadvs, root, previous, text_layer
from contour import trace, thumbnail
from scipy.interpolate import PchipInterpolator

travel = PchipInterpolator(
    [0, 0.22, 0.42, 0.60, 0.74, 0.85, 1.0], [0, 0.20, 0.36, 0.45, 0.55, 0.70, 1.0]
)
edition = json.loads((HERE.parent / "FirstLightHonors/edition.json").read_text())
shots = edition["shots"]
records = json.loads((work / "catalog.json").read_text())
pool = [r["key"] for r in records if r["key"].startswith("A")]
out = Path("/private/tmp/s10-constellations")
out.mkdir(exist_ok=True)
identity = np.eye(4)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def lane(q):
    return 1.7 * np.sin(q * 0.90) + 0.72 * np.sin(q * 1.81 + 0.3)


def anchor(q):
    return 2.1 + 0.84 * np.sin(q * 0.72 + 0.2)


def pose(x, y, z, size, yaw, tilt=0):
    m = model(x, y, z, size, yaw)
    a = np.radians(tilt)
    r = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    m[:3, :3] = m[:3, :3] @ r
    return m


def true_uk():
    im = Image.open(previous.work / "queen.jpg").convert("RGBA")
    w, h = im.size
    poly = [
        (25, 21),
        (176, 39),
        (176, 108),
        (187, 104),
        (201, 103),
        (218, 108),
        (227, 114),
        (227, 104),
        (298, 101),
        (312, 105),
        (312, 231),
        (289, 241),
        (230, 231),
        (230, 244),
        (215, 249),
        (175, 250),
        (157, 241),
        (156, 232),
        (24, 244),
    ]
    mask = Image.new("L", (w, h))
    ImageDraw.Draw(mask).polygon([(x * w / 330, y * h / 284) for x, y in poly], fill=255)
    im.putalpha(mask)
    im.save(work / "H99001.ref", format="PNG")


def actual(key):
    if key == "UK":
        return "H99001"
    if key == "H1612":
        return "H1612"
    if key == "H2655":
        return "D2655"
    return key


sections = []
for i, shot in enumerate(shots):
    if i == 0 or shots[i - 1]["end_frame"] != shot["first_frame"]:
        sections.append([])
    sections[-1].append(i)


class Constellations(Journey):
    def __init__(self, w, h):
        super().__init__(w, h)
        c = self.c
        true_uk()
        self.stars = c.program(
            vertex_shader=(getattr(self, "star_shader", HERE / "star.vert")).read_text(),
            fragment_shader=(HERE / "star.frag").read_text(),
        )
        self.rel = c.program(
            vertex_shader=(HERE.parent / "FirstLightHonors/relief.vert").read_text(),
            fragment_shader=getattr(
                self, "relief_shader", HERE.parent / "FirstLightHonors/relief.frag"
            ).read_text(),
        )
        self.shapes = {}
        self.hero = {}
        self.groups = {}
        for key in labels:
            geom, rgba, _, _, _ = (
                self.exhibit_builder(key)
                if hasattr(self, "exhibit_builder")
                else build(actual(key))
            )
            texture = c.texture((rgba.shape[1], rgba.shape[0]), 4, rgba.tobytes())
            texture.build_mipmaps()
            texture.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
            texture.repeat_x = texture.repeat_y = False
            face = c.vertex_array(
                self.rel, [(c.buffer(geom.tobytes()), "3f 2f f", "pos", "tc", "edge")]
            )
            star = trace(rgba, 108 + sum(map(ord, key)), 11500)
            self.shapes[key] = star
            self.hero[key] = (texture, face, self.particles(star))
            for j, line in enumerate(labels[key]):
                ft = (
                    "cormorant-garamond-latin-600-normal.ttf"
                    if j == 1
                    else "jost-latin-500-normal.ttf"
                )
                color = (
                    (255, 248, 229) if j == 1 else (248, 221, 176) if j == 0 else (253, 247, 229)
                )
                glyph = text_layer(line, root / "tools/mgl/type" / ft, 108, color, [13, 0, 2][j])
                alpha = glyph.getchannel("A").filter(ImageFilter.MaxFilter(3))
                glyph = Image.new("RGBA", glyph.size, color)
                glyph.putalpha(alpha)
                tx = c.texture(glyph.size, 4, glyph.tobytes())
                tx.build_mipmaps()
                self.cards.g[key, j] = (tx, glyph.width / glyph.height)
        # Take the engraved silhouette of the original volumetric medal, crystal and sash models.
        rng = np.random.default_rng(512)
        for ni, name in [(1, "crystal"), (2, "ribbon"), (3, "commander")]:
            raw = np.frombuffer(self.outlines[ni]._content[0][0].read(), dtype="f4").reshape(-1, 10)
            xyz = raw[:, :3].copy()
            lo, hi = xyz.min(0), xyz.max(0)
            xyz = (xyz - (lo + hi) * 0.5) * (3.8 / max(hi - lo))
            self.shapes[name] = np.c_[xyz, rng.random((len(xyz), 4))].astype("f4")
        for key in pool:
            self.shapes[key] = trace(thumbnail(work / (key + ".ref")), int(key[1:]), 3900)
        self.route = {}
        self.featured = {}
        self.placements = {}
        rng = np.random.default_rng(74945)
        ordering = rng.permutation(pool).tolist()
        # Every record gets a nearer station on one of the eight flights. Others extend each flight to the horizon.
        foreground = np.array_split(ordering, len(sections))
        self.primary = {}
        for k, section in enumerate(sections):
            self.build_section(k, section, list(foreground[k]), ordering, rng)
        self.velocity = np.r_[0, np.cumsum(0.64 + 0.69 * ENV + 0.72 * PULSE)]
        self.sky, self.skyq = self.fullscreen((HERE / "sky.frag").read_text())
        self.grade2, self.gradeq = self.fullscreen((HERE / "grade.frag").read_text())
        self.skytex = c.texture((w // 2, h // 2), 3, dtype="f2")
        self.skybuf = c.framebuffer([self.skytex])
        self.skytex.filter = (gl.LINEAR, gl.LINEAR)
        self.blit, self.bq2 = self.fullscreen(
            "#version 330\nin vec2 uv;out vec4 c;uniform sampler2D tex;void main(){c=texture(tex,uv);}"
        )
        self.earth = c.texture(
            (1024, 512),
            3,
            Image.open(root / "assets/earth/day_8192.jpg")
            .convert("RGB")
            .resize((1024, 512))
            .tobytes(),
        )
        self.earth.build_mipmaps()
        (out / "stations.json").write_text(json.dumps(self.primary))

    def fullscreen(self, fs):
        p = self.c.program(vertex_shader=quadvs, fragment_shader=fs)
        b = self.c.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes())
        return p, self.c.vertex_array(p, [(b, "2f", "p")])

    def particles(self, arr):
        return self.c.vertex_array(
            self.stars,
            [(self.c.buffer(np.ascontiguousarray(arr, "f4").tobytes()), "3f 4f", "pos", "seed")],
        )

    def build_section(self, k, section, near, ordering, rng):
        end = len(section)
        objects = []
        self.primary[k] = near
        self.placements[k] = []

        def add(key, mt, n):
            self.placements[k].append((key, mt.copy()))
            stars = self.shapes[key]
            idx = rng.choice(len(stars), min(n, len(stars)), replace=False)
            a = stars[idx].copy()
            a[:, :3] = a[:, :3] @ mt[:3, :3].T + mt[:3, 3]
            objects.append((mt[2, 3], a))

        # Open, alternating, staggered banks. Key pieces have breathing room and many layers recede behind them.
        for j, key in enumerate(near):
            q = (j + 0.4) / len(near) * end
            side = -1 if j % 2 == 0 else 1
            level = (j // 2) % 3
            x = lane(q) + side * (4.7 + 2.8 * level + rng.uniform(-0.6, 0.7))
            y = anchor(q) + [-0.9, 2.8, -2.0][level] + 1.2 * np.sin(q * 2.9 + side)
            add(
                key,
                pose(
                    x,
                    y,
                    7.0 - q * 17.0,
                    rng.uniform(0.67, 1.02),
                    -side * rng.uniform(10, 33),
                    rng.uniform(-7, 7),
                ),
                2350,
            )
        # Hundreds of separate objects in the wide view; distinct profiles and parallax create the distant vault.
        for j, key in enumerate(ordering):
            q = rng.uniform(-0.35, end + 4.8)
            side = -1 if j % 2 == 0 else 1
            spread = rng.uniform(10, 42)
            ang = rng.uniform(-0.91, 1.05)
            x = lane(q) + side * (spread * np.cos(ang))
            y = anchor(q) + spread * np.sin(ang) * 0.62
            add(
                key,
                pose(
                    x,
                    y,
                    5.0 - q * 17.0,
                    rng.uniform(0.58, 1.30),
                    -side * rng.uniform(5, 39),
                    rng.uniform(-12, 12),
                ),
                460,
            )
        for it, i in enumerate(section):
            self.route[i] = (k, it)
            side = 1 if shots[i]["focus"] in labels or it % 3 != 2 else -1
            cx = lane(it + 0.52) + side * 2.0
            cy = anchor(it + 0.48) + 0.51
            hero = shots[i]["focus"]
            key = (
                hero
                if hero in labels
                else (["H745", "UK", "H2573", "H19", "H1612", "H63", "H2655"][i % 7])
            )
            self.featured[i] = (key, cx, cy, -it * 17.0, side)
            # One additional ceremonial object balances the focus and gives the camera a silhouette to pass.
            second = ["commander", "crystal", "ribbon", "H19", "commander", "commander", "H63"][
                i % 7
            ]
            add(
                second,
                pose(
                    lane(it) - side * 3.7,
                    cy + 0.35,
                    -it * 17.0 - 3.8,
                    1.05,
                    -side * 24,
                    -4.0 * side,
                ),
                3800,
            )
            if hero == "gallery":
                for j, key2 in enumerate(shots[i]["gallery_records"]):
                    if key2 not in self.shapes:
                        continue
                    sg = -1 if j % 2 == 0 else 1
                    q = it + (j // 2) * 0.22
                    add(
                        key2,
                        pose(
                            lane(q) + sg * (4.6 + 1.35 * (j // 2)),
                            anchor(q) + 1.6 * np.sin(j * 1.2),
                            1.0 - q * 17.0,
                            0.79,
                            -sg * (13 + j),
                            3.0 * np.sin(j),
                        ),
                        1900,
                    )
        if shots[section[-1]]["focus"] == "finale":
            self.arc = []
            endz = -17.0 * (end - 1)
            for row in range(5):
                strips = []
                for col in range(45):
                    key = (
                        ordering[(row * 45 + col) % len(ordering)]
                        if col % 8
                        else ["ribbon", "commander", "crystal"][(col + row) % 3]
                    )
                    angle = -1.92 + 3.84 * (col + 0.40 * (row % 2) + rng.uniform(-0.21, 0.21)) / 44
                    radius = 22.0 + 3.5 * row + rng.uniform(-1.1, 1.1)
                    x = lane(end) + radius * np.sin(angle)
                    z = endz - 23.0 + (1 - np.cos(angle)) * radius * 0.5 - 3.6 * row
                    y = (
                        -8.4
                        + 4.0 * row
                        + 3.6 * np.sin(angle * 1.9 + row * 0.64)
                        + 0.15 * x
                        + rng.uniform(-1.35, 1.35)
                    )
                    mt = pose(x, y, z, 0.47 + 0.035 * row, -angle * 24.0, 12 * np.sin(angle))
                    ar = self.shapes[key]
                    a = ar[rng.choice(len(ar), min(775, len(ar)), False)].copy()
                    a[:, :3] = a[:, :3] @ mt[:3, :3].T + mt[:3, 3]
                    strips.append(a)
                self.arc.append(self.particles(np.concatenate(strips)))
        self.groups[k] = []
        for depth in range(-int((end + 6) * 17), 40, 24):
            local = [a for z, a in objects if depth <= z < depth + 24]
            if local:
                self.groups[k].append((depth, self.particles(np.concatenate(local))))

    def sparkle(self, vao, world, brightness, form=1.0, solid=0.0):
        setu(self.stars, world=world, glow=brightness, gather=form, solid=solid)
        vao.render(gl.POINTS)

    def frame(self, n, i, audit=False):
        sh = shots[i]
        a, b = sh["first_frame"], sh["end_frame"]
        u = (n - a) / (b - a)
        t = n / 60
        k, j = self.route[i]
        key, cx, cy, cz, side = self.featured[i]
        s = 0.40 * u + 0.60 * (self.velocity[n] - self.velocity[a]) / (
            self.velocity[b] - self.velocity[a]
        )
        q = j + float(travel(s))
        bt = float(PULSE[n])
        power = float(smooth((t - 15) / 179))
        last = sh["focus"] == "finale"
        ear = np.array(
            [
                lane(q) - side * 0.49 * np.sin(np.pi * s),
                anchor(q) + 0.51 * np.sin(q * 2.1),
                14.4 - 17.0 * q,
            ]
        )
        look = np.array([lane(q + 0.65), anchor(q + 0.68) + 0.13, ear[2] - 13.0])
        attention = 0.74 * smooth(s / 0.28) * (1.0 - smooth((s - 0.62) / 0.32))
        look = look * (1 - attention) + attention * np.array([cx - 1.48 * side, cy, cz])
        roll = 3.5 * np.sin(q * 1.65 + 0.4) + side * 2.9 * np.sin(s * np.pi) ** 2
        lens = 51.5 - 4.0 * np.sin(s * np.pi) ** 2 + 3.5 * smooth((s - 0.71) / 0.29)
        if last:
            # This gesture begins on the same route, then opens out above the ranks of stars.
            pull = smooth(s)
            ear += np.array([3.8 * pull, 7.7 * pull, 36.0 * pull])
            look = np.array([lane(q + 0.2), anchor(q) + 1.6 * pull, cz - 9.0 - 8.0 * pull])
            lens = 50 + 13 * pull
            roll *= 1.0 - pull
        fw, rt, up, ln, vp = matrix(ear, look, lens, roll)
        if audit:
            return vp
        c = self.c
        self.skybuf.use()
        c.disable(gl.DEPTH_TEST | gl.BLEND)
        self.earth.use(0)
        setu(
            self.sky,
            earth=0,
            fw=fw,
            rt=rt,
            up=up,
            lens=ln,
            seconds=t,
            power=power,
            pulse=bt,
            finale=(0.80 * smooth(s) if last else 0.0),
        )
        self.skyq.render(gl.TRIANGLE_STRIP)
        self.scene.use()
        self.scene.depth_mask = True
        self.scene.clear(0, 0, 0, 1, depth=1)
        self.skytex.use(0)
        setu(self.blit, tex=0)
        self.bq2.render(gl.TRIANGLE_STRIP)
        c.enable(gl.DEPTH_TEST | gl.PROGRAM_POINT_SIZE | gl.BLEND)
        c.blend_func = (gl.ONE, gl.ONE)
        self.scene.depth_mask = False
        setu(self.stars, vp=vp, seconds=t, pixelHeight=float(self.h), pulse=bt, farPlane=125.0)
        for z, vao in self.groups[k]:
            if z < ear[2] + 7 and z + 24 > ear[2] - 130:
                self.sparkle(vao, identity, 0.46 + 0.33 * power)
        if last:
            for row, strip in enumerate(self.arc):
                strength = float(smooth((s - row * 0.073) / 0.42))
                if strength > 0.01:
                    self.sparkle(strip, identity, strength * (0.62 + 0.45 * s + 0.22 * bt))
        for neighbor in sections[k]:
            nk, x, y, z, sg = self.featured[neighbor]
            if neighbor == i or not -2 < ear[2] - z < 95:
                continue
            self.sparkle(self.hero[nk][2], pose(x, y, z, 1.0, -sg * 11), 0.64)
        self.scene.depth_mask = False
        setu(
            self.dust,
            vp=vp,
            model=model(0, 0.1, -j * 17.0 - 15, 1.0, k * 20),
            t=t,
            form=1.0,
            mirror=1.0,
            pixels=self.h / ln * 0.68,
            gain=0.34 + 0.39 * power,
            beat=bt,
            isChoir=0.0,
        )
        self.field.render(gl.POINTS)
        focus = pose(
            cx,
            cy,
            cz,
            1.00 + 0.15 * (key == "H745"),
            side * (-17 + 21 * s),
            side * 2 * np.sin(np.pi * s),
        )
        pks = PEAKS[(PEAKS >= a + 0.35 * (b - a)) & (PEAKS <= a + 0.50 * (b - a))]
        hit = int(pks[np.argmax(FLUX[pks])]) if len(pks) else a + 0.43 * (b - a)
        paint = (
            float(smooth((n - hit) / (b - a) / 0.225))
            if i in (1, 5, 7, 15, 19, 21, 23, 25, 27)
            else 0.0
        )
        if paint > 0.001:
            c.disable(gl.BLEND)
            self.scene.depth_mask = True
            tx, face, _ = self.hero[key]
            tx.use(0)
            setu(
                self.rel,
                skin=0,
                vp=vp,
                model=focus,
                time=t,
                eye=ear,
                form=paint,
                gain=0.91,
                accent=bt,
            )
            face.render()
        c.enable(gl.BLEND)
        c.blend_func = (gl.ONE, gl.ONE)
        self.scene.depth_mask = False
        self.sparkle(
            self.hero[key][2],
            focus,
            1.10 + 0.37 * power,
            float(0.48 + 0.52 * smooth(s / 0.28)),
            paint,
        )
        self.scene.depth_mask = True
        c.disable(gl.BLEND | gl.DEPTH_TEST)
        self.hdr.build_mipmaps()
        self.out.use()
        self.hdr.use(0)
        setu(self.grade2, hdr=0, power=power, pulse=bt, titling=float(sh["focus"] in labels))
        self.gradeq.render(gl.TRIANGLE_STRIP)
        self.cards.paint(t)
        if sh["focus"] in labels:
            alpha = float(smooth((u - 0.06) / 0.13) * (1.0 - smooth((u - 0.78) / 0.17)))
            self.cards.show("laurel", (-0.816, -0.62), 0.091, alpha * 0.85, 1.0, True)
            for row, yy, hh in [(0, -0.48, 0.049), (1, -0.597, 0.11), (2, -0.706, 0.045)]:
                kk = (key, row)
                width = min(1.03, hh * self.cards.g[kk][1] * 9 / 16)
                self.cards.show(kk, (-0.726 + width * 0.5, yy), width, alpha, 1.0, True)


class AwardFlight(Constellations):
    """Add the common four-arm award formation to each section."""

    def build_section(self, k, section, near, ordering, rng):
        super().build_section(k, section, near, ordering, rng)
        buckets = {}
        # Seen from afar, these curving arms read as a river of light. Its stars are each an award.
        for j in range(1480):
            arm = j % 4
            v = (j // 4 + rng.uniform(-0.34, 0.34)) / 369
            q = -0.20 + v * (len(section) + 0.70)
            phi = q * 0.65 + arm * np.pi * 0.50
            rad = 9.8 + 3.0 * np.sin(q * 0.39 + arm) + rng.uniform(-1.35, 1.35)
            x = lane(q) + np.cos(phi) * rad
            y = anchor(q) + np.sin(phi) * (0.50 * rad) + rng.uniform(-1.2, 1.2)
            z = 6.2 - q * 17 + rng.uniform(-0.85, 0.85)
            key = ordering[(j * 73) % len(ordering)]
            scale = rng.uniform(0.21, 0.47)
            m = pose(x, y, z, scale, -np.cos(phi) * 26, rng.uniform(-12, 12))
            src = self.shapes[key]
            subset = src[rng.choice(len(src), 410, False)].copy()
            subset[:, :3] = subset[:, :3] @ m[:3, :3].T + m[:3, 3]
            buckets.setdefault(int(np.floor(z / 24)) * 24, []).append(subset)
        for z, particles in buckets.items():
            self.groups[k].append((z, self.particles(np.concatenate(particles))))


def main():
    proof = "--proof" in sys.argv
    f = Constellations(960, 540) if proof else Constellations(1920, 1080)
    if proof:
        for i, phase in [
            (0, 0.5),
            (5, 0.34),
            (5, 0.56),
            (5, 0.68),
            (7, 0.56),
            (19, 0.55),
            (24, 0.52),
            (28, 0.89),
        ]:
            s = shots[i]
            f.frame(round(s["first_frame"] + (s["end_frame"] - s["first_frame"]) * phase), i)
            f.read().save(out / f"check-{i}-{phase}.jpg", quality=95)
        return
    enc = native_library()

    for i, s in enumerate(shots):
        p = out / f"shot-{i:02}.mp4"
        if p.exists():
            continue
        temp = p.with_suffix(".partial.mp4")
        temp.unlink(missing_ok=True)
        require_success(enc.startFilm(bytes(temp), f.w, f.h), "startFilm")
        for n in range(s["first_frame"], s["end_frame"]):
            f.frame(n, i)
            require_success(enc.submitFilmFrame(f.out.glo), "submitFilmFrame")
        require_success(enc.endFilm(), "endFilm")
        temp.replace(p)
        print(i, s["focus"], flush=True)


if __name__ == "__main__":
    main()
