"""A continuous award constellation with score-cued close orbits, resolves and departures."""

from pathlib import Path
import sys, json
import numpy as np
import moderngl as gl

HERE = Path(__file__).resolve().parent
prev = HERE.parent / "FirstLightConstellations"
sys.path.insert(0, str(prev))
import film as old
from film import model, matrix, pose, setu, smooth, identity, labels, shots

assets = HERE.parent / "FirstLightOverture"
sys.path.append(str(assets))
import route
import performance as music
import craft

out = Path("/private/tmp/s10-inside")
out.mkdir(exist_ok=True)
old.out = out
shots[:] = json.loads((assets / "timeline.json").read_text())
# The protected choir and landscape shots are cutaways from this single world.
old.sections = [list(range(len(shots)))]


class Flight(old.AwardFlight):
    star_shader = HERE / "star.vert"
    relief_shader = assets / "surface.frag"
    exhibit_builder = staticmethod(craft.build)
    review_shots = (0, 4, 5, 6, 28)
    extra_resources = ("effects", "effects_draw", "gal", "gal_stars", "gal_awards", "deep_stars")

    def __init__(self, w, h):
        super().__init__(w, h)
        c = self.c
        self.sky, self.skyq = self.fullscreen((HERE / "aurora.frag").read_text())
        self.grade2, self.gradeq = self.fullscreen((HERE / "lens.frag").read_text())
        self.effects = c.program(
            vertex_shader=(HERE / "effects.vert").read_text(),
            fragment_shader=(assets / "effects.frag").read_text(),
        )
        seeds = np.repeat(np.random.default_rng(6187).random((7700, 4), dtype="f4"), 5, axis=0)
        self.effects_draw = c.vertex_array(
            self.effects, [(c.buffer(seeds.tobytes()), "4f", "seed")]
        )
        self.gal = c.program(
            vertex_shader=(HERE / "galaxy.vert").read_text(),
            fragment_shader=(prev / "star.frag").read_text(),
        )
        # Reconstruct the exact First Light swarm, using its random stream and arm equation.
        rng = np.random.default_rng(15073)
        for count in [77000, 9000, 51000, 7700, 1750, 57000, 34000]:
            rng.random((count, 8), dtype="f4")
        seeds = rng.random((135000, 8), dtype="f4")
        a, b = seeds[:, :4], seeds[:, 4:]
        r = 0.28 + 19 * a[:, 0] ** 0.72
        phi = (
            np.floor(a[:, 1] * 4) * np.pi * 0.5
            + 2.05 * np.log(r + 0.45)
            + route.config["time"] * 0.031
            + (a[:, 2] - 0.5) * (0.28 + 0.62 * a[:, 0])
        )
        yy = (b[:, 2] - 0.5) * (0.45 + 0.058 * r)
        core = b[:, 3] > 0.87
        r[core] = a[core, 0] ** 1.7 * 4
        phi[core] = a[core, 1] * 2 * np.pi
        yy[core] = (b[core, 1] - 0.5) * (2.5 - 0.4 * r[core])
        locations = np.c_[r * np.cos(phi), yy, r * np.sin(phi)]

        def cloud(xyz, seed):
            return c.vertex_array(
                self.gal,
                [(c.buffer(np.c_[xyz, seed].astype("f4").tobytes()), "3f 4f", "p", "seed")],
            )

        self.gal_stars = cloud(locations, np.c_[a[:, 2], a[:, 3], b[:, 2], a[:, 3]])
        # Near each selected star, its silhouette resolves into points traced from a Church award.
        pieces = {}
        for j, k in enumerate(rng.choice(np.where(~core)[0], 2600, False)):
            key = old.pool[(j * 73) % len(old.pool)]
            ar = self.shapes[key]
            piece = ar[rng.choice(len(ar), 230, False)].copy()
            center = locations[k] * route.SCALE
            ang = np.arctan2(center[2], center[0]) + 1.1
            dx, dy, dz = piece[:, 0].copy(), piece[:, 1].copy(), piece[:, 2].copy()
            sc = rng.uniform(0.38, 1.35)
            piece[:, :3] = (
                center
                + sc
                * np.c_[
                    dx * np.cos(ang) + dz * np.sin(ang), dy, -dx * np.sin(ang) + dz * np.cos(ang)
                ]
            )
            cell = tuple(np.floor(center[[0, 2]] / 72).astype(int))
            pieces.setdefault(cell, []).append(piece)
        self.gal_awards = {
            cell: self.particles(np.concatenate(group)) for cell, group in pieces.items()
        }
        rnd = np.random.default_rng(7103)
        dust = rnd.normal(size=(7800, 3))
        dust /= np.linalg.norm(dust, axis=1)[:, None]
        dust *= rnd.uniform(340, 950, (len(dust), 1))
        self.deep_stars = cloud(dust, rnd.random((len(dust), 4)))
        self.cues = []
        for sh in shots:
            a, b = sh["first_frame"], sh["end_frame"]
            start = music.cue(a, b, 0.135, 9)
            finish = start + round(np.clip((b - a) * 0.205, 65, 86))
            launch = music.cue(a, b, 0.875, 8)
            if sh["focus"] in labels and launch not in music.peaks:
                nearby = music.peaks[(music.peaks > finish + 72) & (music.peaks < b - 5)]
                launch = int(nearby[np.argmin(np.abs(nearby - launch))])
            self.cues.append((start, finish, launch))
        self.dolly = route.Dolly(shots, self.featured, self.cues, labels)
        self.feature_size = {}
        for key in labels:
            xyz = self.shapes[key][:, :3]
            span = np.ptp(xyz, axis=0)
            self.feature_size[key] = min(3.94 / span[1], 6.75 / span[0])
        # Fit the actual relief into the lens for every angle of its full-color orbit.
        for i, sh in enumerate(shots):
            name = sh["focus"]
            if name not in labels:
                continue
            _, finish, release = self.cues[i]
            shape = self.shapes[name][::12, :3]
            vertices = np.c_[shape, np.ones(len(shape))]
            for attempt in range(3):
                maxedge = 0.0
                for frame in range(finish, release + 1, 9):
                    view = self.frame(frame, i, True)
                    points = vertices @ (view @ self.object_pose(i, frame / 60)).T
                    maxedge = max(maxedge, np.abs(points[:, :2] / points[:, 3:]).max())
                if maxedge <= 0.951:
                    break
                self.feature_size[name] *= 0.94 / maxedge

    def motion(self, n, i):
        sh = shots[i]
        a, b = sh["first_frame"], sh["end_frame"]
        u = (n - a) / (b - a)
        local_eye, local_aim = self.dolly.at(n, i)
        self.local_eye = local_eye
        eye, aim = route.point(local_eye), route.point(local_aim)
        fov = 44.0
        roll = 0.0
        if i == 0:
            # The lens leaves the source shot for one continuous descent onto its visible arm.
            rec = route.config["camera"][n - a]
            start_eye = np.array(rec[0])
            start_aim = np.array(rec[1])
            dest = route.point(np.array([0.0, 1.0, -2.0]))
            k = route.ease((u - 0.15) / 0.83)
            # Geometric dolly-in slows as individual star shapes become readable.
            distance = np.linalg.norm(start_eye - dest)
            close = max(8.0, np.linalg.norm(eye - dest))
            ratio = (close / distance) ** k
            linear = (start_eye - dest) * ratio
            offset = eye - dest
            eye = dest + (1 - k) * linear + k * offset
            direction = start_aim - start_eye
            direction /= np.linalg.norm(direction)
            target = route.point([local_aim[0], local_aim[1], local_aim[2] - 8.0 * (1 - k)])
            toward = target - eye
            toward /= np.linalg.norm(toward)
            lock = route.ease((u - 0.10) / 0.32)
            aim = eye + (1 - lock) * direction + lock * toward
            fov = (1 - k) * rec[2] + k * fov
            roll = (1 - k) * rec[3]
        start, finish, launch = self.cues[i]
        paint = float(smooth((n - start) / (finish - start))) if sh["focus"] in labels else 0.0
        return eye, aim, fov, roll, paint, float(np.clip((n - launch) / (b - launch), 0, 1)), u

    def object_pose(self, i, t):
        key, x, y, z, side = self.featured[i]
        a, b, _ = self.cues[i]
        hero = shots[i]["focus"] in labels
        sz = self.feature_size[key] if hero else 1.03
        yaw = (
            (-8.0 + 6.0 * np.sin(i * 1.4 + t * 0.13))
            if hero
            else -side * (14 + 3 * np.sin(t * 0.3))
        )
        return route.frame(pose(x, y, z, sz, yaw, 1.55 * np.sin(i + t * 0.17)))

    def frame(self, n, i, audit=False):
        sh = shots[i]
        a, b = sh["first_frame"], sh["end_frame"]
        u = (n - a) / (b - a)
        t = n / 60
        eye, aim, fov, roll, paint, release, s = self.motion(n, i)
        fw, rt, up, ln, vp = matrix(eye, aim, fov, roll)
        # Increase the far clipping distance to include the whole galaxy at its true scale.
        vp[2] = vp[3] * 1.000032
        vp[2, 3] -= 0.10
        if audit:
            return vp
        c = self.c
        key, cx, cy, cz, sg = self.featured[i]
        last = i == len(shots) - 1
        featured = sh["focus"] in labels
        hit = float(music.down[n])
        high = float(music.shimmer[n])
        rise = float(music.lift[n])
        bass = float(music.low[n])
        wind = float(music.air[n])
        drive = float(0.48 * hit + 0.34 * rise + 0.18 * bass)
        power = float(0.19 + 0.59 * smooth((t - 14) / 182) + 0.17 * music.voice[n] + 0.12 * rise)
        if last:
            power += 0.17 * s
        last_accent = music.major[max(0, np.searchsorted(music.major, n, side="right") - 1)]
        frontier = self.local_eye[2] - 4.0 - min(170.0, (n - last_accent) * 0.86)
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
            pulse=hit,
            breath=float(music.voice[n]),
            wind=wind,
            rise=rise,
            finale=(0.74 * smooth(s) if last else 0.0),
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
        setu(
            self.stars,
            radius0=route.R,
            angle0=route.ANGLE,
            vp=vp,
            seconds=t,
            pixelHeight=float(self.h),
            pulse=hit,
            farPlane=151.0,
            high=high,
            drive=drive,
            front=float(frontier),
            macro=float(1.0 - smooth(s / 0.91)) if i == 0 else 0.0,
        )
        wide = 1.0 - route.ease((s - 0.16) / 0.74) if i == 0 else 0.0
        setu(
            self.gal,
            vp=vp,
            world=model(0, 0, 0, route.SCALE, 0),
            seconds=t,
            pixels=float(self.h),
            accent=hit,
            air=high,
            opacity=0.54 + 0.39 * wide,
            starScale=1.0,
            sizeUnit=route.SCALE,
            wide=wide,
        )
        self.gal_stars.render(gl.POINTS)
        setu(
            self.gal,
            world=model(*eye, 1.0, 0),
            opacity=0.53,
            starScale=0.72,
            sizeUnit=19.0,
            wide=0.0,
        )
        self.deep_stars.render(gl.POINTS)
        setu(self.stars, galaxyMode=1.0, bent=0.0)
        for (gx, gz), vao in self.gal_awards.items():
            if abs((gx + 0.5) * 72 - eye[0]) < 178 and abs((gz + 0.5) * 72 - eye[2]) < 178:
                self.sparkle(vao, identity, 0.48 + 0.28 * power)
        setu(self.stars, galaxyMode=0.0, bent=1.0)
        gate = float(0.04 + 0.96 * smooth((s - 0.27) / 0.69)) if i == 0 else 1.0
        for z, vao in self.groups[0]:
            if z < self.local_eye[2] + 8 and z + 24 > self.local_eye[2] - 158:
                self.sparkle(vao, identity, (0.34 + 0.25 * power) * gate)
        # The same vault is visible downrange throughout the last approach.
        if i >= 24:
            for row, strip in enumerate(self.arc):
                strength = float(smooth((i + s - 24 - row * 0.23) / 3.8))
                self.sparkle(strip, identity, strength * (0.51 + 0.54 * power + 0.31 * hit))
        setu(self.stars, bent=0.0)
        for j in range(max(0, i - 1), min(i + 10, len(shots))):
            nk, xx, yy, zz, side = self.featured[j]
            if j == i or not -3 < self.local_eye[2] - zz < 155:
                continue
            self.sparkle(self.hero[nk][2], self.object_pose(j, t), (0.65 + 0.18 * rise) * gate)
        focus = self.object_pose(i, t)
        aperture = 0.32 + 0.68 * smooth((u + 0.08) / 0.29) if featured else 1.0
        arrival = float(np.sin(np.pi * smooth(u / 0.28))) if featured else 0.0
        passfx = float(np.sin(np.pi * release)) if featured else float(0.58 + 0.42 * rise)
        setu(
            self.effects,
            radius0=route.R,
            angle0=route.ANGLE,
            vp=vp,
            eye=self.local_eye,
            focus=np.array([cx, cy, cz]),
            time=t,
            travelTime=float(music.speed[n] / 60),
            hit=hit,
            treble=high,
            swelling=rise,
            power=power,
            passage=passfx,
            reveal=paint if featured else 1.0,
            arrival=arrival,
            launch=release if featured else 0.0,
            pixels=float(self.h),
        )
        self.effects_draw.render(gl.POINTS)
        if paint > 0.0001:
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
                eye=eye,
                form=paint,
                gain=1.01,
                accent=hit,
            )
            face.render()
        c.enable(gl.BLEND)
        c.blend_func = (gl.ONE, gl.ONE)
        self.scene.depth_mask = False
        self.sparkle(self.hero[key][2], focus, (1.32 + 0.36 * power) * gate, aperture, paint)
        self.scene.depth_mask = True
        c.disable(gl.BLEND | gl.DEPTH_TEST)
        self.hdr.build_mipmaps()
        self.out.use()
        self.hdr.use(0)
        pos = vp @ np.r_[route.point([cx + 0.36, cy - 0.90 + 1.80 * paint, cz + 0.16]), 1.0]
        xy = np.clip(pos[:2] / max(0.1, pos[3]) * 0.5 + 0.5, -1.0, 2.0)
        setu(
            self.grade2,
            hdr=0,
            power=power,
            pulse=hit,
            titling=float(featured),
            source=xy,
            sweep=float(np.sin(np.pi * paint)) if featured else 0.0,
            speed=passfx,
            treble=high,
        )
        self.gradeq.render(gl.TRIANGLE_STRIP)
        self.cards.paint(t)
        if featured:
            alpha = float(smooth((u - 0.05) / 0.13) * (1.0 - smooth((u - 0.82) / 0.15)))
            self.cards.show("laurel", (-0.838, -0.71), 0.075, alpha * 0.9, 1.0, True)
            for row, yy, hh in [(0, -0.60, 0.041), (1, -0.706, 0.088), (2, -0.795, 0.037)]:
                kk = (key, row)
                width = min(0.94, hh * self.cards.g[kk][1] * 9 / 16)
                self.cards.show(kk, (-0.758 + width * 0.5, yy), width, alpha, 1.0, True)
