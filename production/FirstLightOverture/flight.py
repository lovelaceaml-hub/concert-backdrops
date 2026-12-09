"""A continuous award constellation with score-cued close orbits, resolves and departures."""

from pathlib import Path
import sys, json
import numpy as np
import moderngl as gl

HERE = Path(__file__).resolve().parent
prev = HERE.parent / "FirstLightConstellations"
sys.path.insert(0, str(prev))
import film as old
from film import model, matrix, pose, setu, smooth, lane, anchor, identity, labels, shots
import performance as music
import galaxy
import craft

out = Path("/private/tmp/s10-overture")
out.mkdir(exist_ok=True)
old.out = out
shots[:] = json.loads((HERE / "timeline.json").read_text())
# The protected choir and landscape shots are cutaways from this single world.
old.sections = [list(range(len(shots)))]


class Flight(old.AwardFlight):
    star_shader = HERE / "star.vert"
    relief_shader = HERE / "surface.frag"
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
            fragment_shader=(HERE / "effects.frag").read_text(),
        )
        seeds = np.repeat(np.random.default_rng(6187).random((7700, 4), dtype="f4"), 5, axis=0)
        self.effects_draw = c.vertex_array(
            self.effects, [(c.buffer(seeds.tobytes()), "4f", "seed")]
        )
        self.gal = c.program(
            vertex_shader=(HERE / "galaxy.vert").read_text(),
            fragment_shader=(prev / "star.frag").read_text(),
        )
        rnd = np.random.default_rng(1187)
        a, b = rnd.random((2, 68500, 4))
        locations, _ = galaxy.coordinates(a, b)
        starbuf = np.c_[locations, b].astype("f4")
        self.gal_stars = c.vertex_array(
            self.gal, [(c.buffer(starbuf.tobytes()), "3f 4f", "p", "seed")]
        )
        dust = rnd.uniform([-82, -42, -110], [82, 58, 52], (4100, 3))
        seeds = rnd.random((len(dust), 4))
        seeds[:, 3] = 0.87 + 0.13 * seeds[:, 3]
        self.deep_stars = c.vertex_array(
            self.gal, [(c.buffer(np.c_[dust, seeds].astype("f4").tobytes()), "3f 4f", "p", "seed")]
        )
        self.disks = [
            ((1.8, 2.6, 1.2), 1.62, 0.99, -0.37),
            ((-19.0, 7.0, -129.0), 1.72, 0.77, 0.36),
            ((27.0, -5.0, -265.0), 2.10, 1.05, -0.43),
            ((-15.0, 8.0, -422.0), 1.76, 0.75, 0.48),
        ]
        self.gal_awards = []
        for k in range(len(self.disks)):
            aa, bb = rnd.random((2, 700, 4))
            pos, _ = galaxy.coordinates(aa, bb)
            cloud = []
            for j, center in enumerate(pos):
                key = old.pool[(j * 73 + k * 67) % len(old.pool)]
                src = self.shapes[key]
                piece = src[rnd.choice(len(src), 340, False)].copy()
                # Small awards lie along the same tilted spiral surface as its stellar dust.
                p = piece[:, :3].copy()
                piece[:, :3] = center + np.c_[p[:, 0], p[:, 2] * 0.65, p[:, 1]] * rnd.uniform(
                    0.07, 0.23
                )
                cloud.append(piece)
            self.gal_awards.append(self.particles(np.concatenate(cloud)))
        self.cues = []
        for sh in shots:
            a, b = sh["first_frame"], sh["end_frame"]
            start = music.cue(a, b, 0.135, 9)
            finish = start + round(np.clip((b - a) * 0.205, 65, 86))
            launch = music.cue(a, b, 0.875, 8)
            self.cues.append((start, finish, launch))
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
        t = n / 60.0
        dt = b - a
        integ = music.speed
        s = 0.21 * u + 0.79 * (integ[n] - integ[a]) / (integ[b] - integ[a])
        q = i + s
        key, cx, cy, cz, side = self.featured[i]
        center = np.array([cx, cy, cz])
        beat = music.down[n]
        rise = music.lift[n]
        bass = music.low[n]
        wave = np.sin(np.pi * s)
        sway = 0.70 + 1.08 * rise
        eye = np.array(
            [
                lane(q) + 0.85 * np.sin(q * 1.84) * sway,
                anchor(q) + 0.98 * np.sin(q * 1.34 + 0.6),
                14.4 - 17.0 * q,
            ]
        )
        aim = np.array([lane(q + 0.73), anchor(q + 0.70) + 0.36 * np.sin(q * 0.81), eye[2] - 14.0])
        roll = (4.8 + 5.7 * rise) * np.sin(q * 1.22)
        fov = 53.0 + 4.6 * rise + 1.8 * bass
        start, finish, launch = self.cues[i]
        featured = sh["focus"] in labels
        launch_phase = float(np.clip((n - launch) / max(1, b - launch), 0, 1))
        last = i == len(shots) - 1
        if featured:
            settle = float(smooth((n - a) / (dt * 0.16)))
            leave = float(smooth(launch_phase))
            strength = settle * (1 - leave)
            sg = -1.0 if i % 3 == 0 else 1.0
            # The lens follows a slow circular dolly while the object takes on material.
            # Constant distance and a level horizon keep the entire award visible through the hold.
            angle = np.radians(
                sg * (-19.0 + 26.0 * smooth((u - 0.08) / 0.72)) + 3.2 * np.sin(t * 0.7)
            )
            radius = 6.78 + 0.14 * np.cos(u * np.pi)
            orbit = center + np.array(
                [
                    radius * np.sin(angle),
                    0.23 + 0.72 * np.sin(u * np.pi * 1.25 + sg * 0.65),
                    radius * np.cos(angle),
                ]
            )
            eye = eye * (1 - strength) + orbit * strength
            target = center + np.array([-0.39, -0.13, 0.0])
            aim = aim * (1 - strength) + target * strength
            fov = fov * (1 - strength) + (40.2 + 1.35 * np.cos(u * np.pi)) * strength
            roll = (
                roll * (1 - strength)
                + sg * 2.4 * np.sin(u * np.pi * 1.3) * strength
                + sg * 14.0 * np.sin(np.pi * leave)
            )
            fov += 8.8 * np.sin(leave * np.pi)
        else:
            fov += 4.0 * wave * (0.45 + beat)
            roll += 5.4 * wave * np.sin(s * np.pi * 1.5) * (0.45 + rise)
            eye[0] += 0.72 * wave * np.sin(q * 1.18)
        if i == 0:
            entry = 1.0 - smooth(s / 0.94)
            eye += np.array([-4.8 * entry, 3.1 * entry, 25.0 * entry])
            aim = (1 - entry) * aim + entry * np.array([-0.35, 2.55, -5.0])
            roll += (-13.0 + 6.0 * s) * entry
            fov -= 7.0 * entry
        if last:
            lift = float(smooth(s))
            eye += np.array([6.8 * lift, 9.8 * lift, 39.0 * lift])
            aim = (1 - lift) * aim + lift * np.array([lane(i + 0.3), anchor(i) + 1.9, cz - 13.0])
            fov += 7.4 * lift
            roll = roll * (1 - lift) + 7.0 * np.sin(lift * np.pi)
        paint = float(smooth((n - start) / (finish - start))) if featured else 0.0
        return eye, aim, fov, roll, paint, launch_phase, s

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
        return pose(x, y, z, sz, yaw, 1.55 * np.sin(i + t * 0.17))

    def frame(self, n, i, audit=False):
        sh = shots[i]
        a, b = sh["first_frame"], sh["end_frame"]
        u = (n - a) / (b - a)
        t = n / 60
        eye, aim, fov, roll, paint, release, s = self.motion(n, i)
        fw, rt, up, ln, vp = matrix(eye, aim, fov, roll)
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
        frontier = eye[2] - 4.0 - min(170.0, (n - last_accent) * 0.86)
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
        for tile in range(6):
            z = -tile * 113.0
            if -72.0 < eye[2] - z < 184.0:
                setu(
                    self.gal,
                    vp=vp,
                    world=model(0, 0, z, 1.0, 0),
                    seconds=t,
                    pixels=float(self.h),
                    accent=hit,
                    air=high,
                    opacity=0.72 + 0.33 * wind,
                    starScale=1.37,
                )
                self.deep_stars.render(gl.POINTS)
        for disk, (at, scale, tilt, bank) in enumerate(self.disks):
            distance = eye[2] - at[2]
            if not -32.0 < distance < 200.0:
                continue
            world = galaxy.transform(at, scale, tilt, bank, t * 0.015 + disk * 0.92)
            opacity = float(
                (0.64 + 0.18 * power) * (0.012 + 0.988 * (1.0 - smooth((distance - 53) / 69)))
            )
            setu(
                self.gal,
                vp=vp,
                world=world,
                seconds=t,
                pixels=float(self.h),
                accent=hit,
                air=high,
                opacity=opacity,
                starScale=1.0,
            )
            self.gal_stars.render(gl.POINTS)
            setu(self.stars, galaxyMode=1.0)
            self.sparkle(self.gal_awards[disk], world, 0.33 + 0.23 * power)
        setu(self.stars, galaxyMode=0.0)
        gate = float(0.04 + 0.96 * smooth((s - 0.27) / 0.69)) if i == 0 else 1.0
        for z, vao in self.groups[0]:
            if z < eye[2] + 8 and z + 24 > eye[2] - 158:
                self.sparkle(vao, identity, (0.37 + 0.34 * power) * gate)
        # The same vault is visible downrange throughout the last approach.
        if i >= 24:
            for row, strip in enumerate(self.arc):
                strength = float(smooth((i + s - 24 - row * 0.23) / 3.8))
                self.sparkle(strip, identity, strength * (0.51 + 0.54 * power + 0.31 * hit))
        for j in range(max(0, i - 1), min(i + 10, len(shots))):
            nk, xx, yy, zz, side = self.featured[j]
            if j == i or not -3 < eye[2] - zz < 155:
                continue
            self.sparkle(self.hero[nk][2], self.object_pose(j, t), (0.65 + 0.18 * rise) * gate)
        for tile in range(-1, 7):
            dz = eye[2] + tile * 88.0
            if -121.0 < dz < 150.0:
                setu(
                    self.dust,
                    vp=vp,
                    model=model(0, -1.0, -tile * 88.0, 1.2, 0),
                    t=t,
                    form=1.0,
                    mirror=1.0,
                    pixels=self.h / ln * 0.77,
                    gain=0.41 + 0.37 * power,
                    beat=hit,
                    isChoir=0.0,
                )
                self.field.render(gl.POINTS)
        focus = self.object_pose(i, t)
        aperture = 0.32 + 0.68 * smooth((u + 0.08) / 0.29) if featured else 1.0
        arrival = float(np.sin(np.pi * smooth(u / 0.28))) if featured else 0.0
        passfx = float(np.sin(np.pi * release)) if featured else float(0.58 + 0.42 * rise)
        setu(
            self.effects,
            vp=vp,
            eye=eye,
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
        pos = vp @ np.array([cx + 0.36, cy - 0.90 + 1.80 * paint, cz + 0.16, 1.0])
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
