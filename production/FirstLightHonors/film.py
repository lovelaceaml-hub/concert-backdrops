from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

import numpy as np
from score import ENV, PULSE, accent, cuts, floors, here, labels, offset, work
from relief import build
from PIL import Image, ImageFilter
import moderngl as gl

sys.path.insert(0, str(here.parent / "FirstLightStarlight"))
from journey import Journey, root, previous, model, matrix, setu, quadvs, text_layer
from card import smooth


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


class Honors(Journey):
    def __init__(self, w, h):
        super().__init__(w, h)
        c = self.c
        self.rel = c.program(
            vertex_shader=(here / "relief.vert").read_text(),
            fragment_shader=(here / "relief.frag").read_text(),
        )
        self.gas = c.program(
            vertex_shader=quadvs, fragment_shader=(here / "celestial.frag").read_text()
        )
        quad = c.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes())
        self.gasq = c.vertex_array(self.gas, [(quad, "2f", "p")])
        self.space = c.texture((w // 2, h // 2), 3, dtype="f2")
        self.space.filter = (gl.LINEAR, gl.LINEAR)
        self.spf = c.framebuffer([self.space])
        self.blit = c.program(
            vertex_shader=quadvs,
            fragment_shader="#version 330\nin vec2 uv;out vec4 c;uniform sampler2D tex;void main(){c=texture(tex,uv);}",
        )
        self.blt = c.vertex_array(self.blit, [(quad, "2f", "p")])
        self.earthmaps = []
        for nm in ["day_8192.jpg", "night_4096.jpg"]:
            im = Image.open(root / "assets/earth" / nm).convert("RGB")
            im.thumbnail((2048, 1024))
            tx = c.texture(im.size, 3, im.tobytes())
            tx.build_mipmaps()
            self.earthmaps.append(tx)
        # Sanitize HDR lighting before downsampling for bloom. A single invalid highlight can contaminate a whole mip tile.
        self.cleanTex = c.texture((w, h), 4, dtype="f2")
        self.cleanTex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        self.cleanTex.repeat_x = self.cleanTex.repeat_y = False
        self.cleanFb = c.framebuffer([self.cleanTex])
        self.clean = c.program(
            vertex_shader=quadvs,
            fragment_shader="#version 330\nin vec2 uv;out vec4 c;uniform sampler2D hdr;void main(){vec3 a=texelFetch(hdr,ivec2(gl_FragCoord.xy),0).rgb;if(any(isnan(a))||any(isinf(a))) a=vec3(.34,.24,.14);c=vec4(clamp(a,vec3(0.),vec3(22.)),1.);}",
        )
        self.cleanq = c.vertex_array(self.clean, [(quad, "2f", "p")])
        self.hdr.filter = (gl.LINEAR, gl.LINEAR)
        surface = (
            (previous.here / "surface.frag")
            .read_text()
            .replace("pow(1.-abs(dot(V,N)),2.4)", "pow(max(0.,1.-abs(dot(V,N))),2.4)")
        )
        self.surface = c.program(
            vertex_shader=(previous.here / "surface.vert").read_text(), fragment_shader=surface
        )
        self.art = [
            (c.vertex_array(self.surface, face._content), lights, details)
            for face, lights, details in self.art
        ]
        self.archive = {}
        for key in sorted(
            set(floors[:offset]) | (set(labels) - {"UK"}) | {"D19", "D63", "D1612", "D2655"}
        ):
            geom, rgba, grain, wt, ht = build(key)
            tex = c.texture((rgba.shape[1], rgba.shape[0]), 4, rgba.tobytes())
            tex.build_mipmaps()
            tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
            tex.repeat_x = tex.repeat_y = False
            face = c.vertex_array(
                self.rel, [(c.buffer(geom.tobytes()), "3f 2f f", "pos", "tc", "edge")]
            )
            spark = c.vertex_array(
                self.lights, [(c.buffer(grain.tobytes()), "3f 3f 4f", "goal", "tint", "randoms")]
            )
            self.archive[key] = (tex, face, spark, wt, ht)
        fonts = root / "tools/mgl/type"
        for key, lines in labels.items():
            for j, line in enumerate(lines):
                sz = 104
                font = (
                    "cormorant-garamond-latin-600-normal.ttf"
                    if j == 1
                    else "jost-latin-500-normal.ttf"
                )
                color = (255, 248, 225) if j == 1 else (248, 219, 169)
                im = text_layer(
                    line, fonts / font, sz, color, 0 if j == 1 else (13 if j == 0 else 2)
                )
                matte = im.getchannel("A").filter(ImageFilter.MaxFilter(3))
                im = Image.new("RGBA", im.size, color)
                im.putalpha(matte)
                tx = c.texture(im.size, 4, im.tobytes())
                tx.build_mipmaps()
                tx.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
                self.cards.g[key, j] = (tx, im.width / im.height)
        if self.cards.radiant:
            from radiant_titles import award_assets

            award_assets(self.cards, root, labels)
        self.rush = c.program(
            vertex_shader=(here / "rush.vert").read_text(),
            fragment_shader=(previous.prev / "swarm.frag").read_text(),
        )
        grains = np.repeat(np.random.default_rng(3671).random((7600, 4), dtype="f4"), 5, axis=0)
        self.rq = c.vertex_array(self.rush, [(c.buffer(grains.tobytes()), "4f", "seed")])
        self.shade = c.program(
            vertex_shader=quadvs,
            fragment_shader="#version 330\nin vec2 uv;out vec4 c;uniform float op;void main(){float a=(1.-smoothstep(.06,.35,uv.y))*(1.-smoothstep(.12,.66,uv.x));c=vec4(.017,.018,.044,.79*a*op);}",
        )
        self.shq = c.vertex_array(self.shade, [(quad, "2f", "p")])
        self.crown = c.program(
            vertex_shader=(here / "crown.vert").read_text(),
            fragment_shader=(previous.prev / "swarm.frag").read_text(),
        )
        seeds = np.repeat(np.random.default_rng(921).random((16800, 4), dtype="f4"), 4, axis=0)
        self.crownq = c.vertex_array(self.crown, [(c.buffer(seeds.tobytes()), "4f", "seed")])
        self.velocity = np.r_[0, np.cumsum(0.52 + 0.69 * ENV + 0.50 * PULSE)]

    def record(self, key, m, phase=2, gain=1, stars=True):
        c = self.c
        mesh = self.archive[key]
        reveal = float(ease((phase - 0.63) / 0.58))
        if reveal > 0.001:
            c.disable(gl.BLEND)
            self.scene.depth_mask = True
            mesh[0].use(0)
            setu(
                self.rel,
                skin=0,
                vp=self.vp,
                model=m,
                time=self.t,
                eye=self.eye,
                form=reveal,
                gain=gain,
                accent=self.beat,
            )
            mesh[1].render()
        if stars:
            c.enable(gl.BLEND)
            self.scene.depth_mask = False
            c.blend_func = (gl.ONE, gl.ONE)
            setu(
                self.lights,
                vp=self.vp,
                model=m,
                phase=phase,
                seconds=self.t,
                pixels=float(self.h),
                beat=self.beat,
                intensity=gain * (1.0 - 0.91 * reveal),
            )
            mesh[2].render(gl.POINTS)

    def carvemodel(self, idx, m, phase):
        obj, comets, det = self.art[idx]
        c = self.c
        cover = float(ease((phase - 0.58) / 0.64))
        if cover > 0.001:
            c.enable(gl.BLEND)
            c.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
            self.scene.depth_mask = True
            setu(
                self.surface,
                vp=self.vp,
                model=m,
                t=self.t,
                form=0.38 + 0.62 * cover,
                mirror=1.0,
                gain=1.08,
                beat=self.beat,
                eye=self.eye,
            )
            obj.render()
            self.fixed(det, m, cover * [0.62, 0.87, 0.44, 0.46][idx])
        c.enable(gl.BLEND)
        self.scene.depth_mask = False
        c.blend_func = (gl.ONE, gl.ONE)
        setu(
            self.lights,
            vp=self.vp,
            model=m,
            phase=phase,
            seconds=self.t,
            pixels=float(self.h),
            beat=self.beat,
            intensity=(1.0 - 0.87 * cover) * 1.1,
        )
        comets.render(gl.POINTS)

    def fixed(self, vao, m, gain):
        self.scene.depth_mask = False
        self.c.enable(gl.BLEND)
        self.c.blend_func = (gl.ONE, gl.ONE)
        setu(
            self.dust,
            vp=self.vp,
            model=m,
            t=self.t,
            form=1.0,
            mirror=1.0,
            pixels=self.h / self.ln * 0.76,
            gain=gain,
            beat=self.beat,
            isChoir=0.0,
        )
        vao.render(gl.POINTS)

    def camera_pose(self, n, ix, eye, aim, fov, roll):
        return eye, aim, fov, roll

    def motion_cue(self, n, ix):
        a, b, key, group = cuts[ix]
        u = (n - a) / (b - a)
        s = (self.velocity[n] - self.velocity[a]) / (self.velocity[b] - self.velocity[a])
        gather = accent(a + 0.29 * (b - a), 16)
        return u, float(0.30 * u + 0.70 * s), (n - a) / max(1, gather - a)

    def frame(self, n, ix):
        a, b, key, group = cuts[ix]
        t = self.t = n / 60
        u, s, phase = self.motion_cue(n, ix)
        self.beat = bt = float(PULSE[n])
        en = float(ENV[n])
        growth = 0.14 + 0.78 * smooth(10, 196, t)
        sign = 1 if ix % 2 == 0 else -1
        roll = sign * (3.6 * np.sin(s * np.pi * 1.4) - 1.2)
        strength = 0.51 + 0.48 * en
        if key == "gallery":
            x = sign * (-3.25 + 5.3 * s)
            y = 1.65 + 1.7 * np.sin(s * np.pi * 0.85)
            z = 14.6 - 5.1 * s - 1.3 * ease((s - 0.72) / 0.28)
            gix = sum(c[2] == "gallery" for c in cuts[:ix])
            layout = gix % 3
            endpass = float(ease((s - 0.68) / 0.32))
            if layout == 0:
                eye = np.array(
                    [sign * (1.6 - 2.5 * s), 1.05 + 1.45 * s, 12.3 - 11.2 * s - 3.6 * endpass]
                )
                aim = np.array([sign * 0.9 * np.sin(s * np.pi), 2.3, -8.0 - 5.0 * endpass])
                fov = 55 + 5 * endpass
                roll = sign * (7.5 * np.sin(s * np.pi) - 3.0)
            elif layout == 1:
                eye = np.array([sign * (-5.1 + 9.3 * s), 5.0 - 3.6 * s, z + 1.9 - 1.3 * endpass])
                aim = np.array([sign * (-2 + 3.5 * s), 2.65, -1.9])
                fov = 50.0
                roll = sign * (-5.0 + 10 * s)
            else:
                eye = np.array([x, y, z])
                aim = np.array([sign * (-0.75 + 2.0 * s), 2.55 + 0.25 * np.sin(s * np.pi), -1.5])
                fov = 46.0 + 5 * s
        elif key == "finale":
            pull = ease(s)
            eye = np.array([3.2 * np.sin(s * np.pi * 1.4), 2.9 + 6.3 * pull, 6.8 + 22.8 * pull])
            aim = np.array([0.0, 2.65 + 1.8 * pull, -2.1])
            fov = 48 + 11 * pull
            roll = 2.5 * (1 - pull)
        else:
            # Begin oblique. Come square to the inscription, sweep close to its metalwork, then pass its shoulder.
            ax = sign * (-2.3 + 3.9 * ease(s))
            y = 1.55 + 1.65 * ease(s)
            dist = 10.3 - 4.4 * ease(s / 0.83) - 1.65 * ease((s - 0.70) / 0.30)
            eye = np.array([ax, y, dist])
            aim = np.array([-0.90 + 0.64 * s, 2.05 + 0.33 * s, 0])
            fov = 44.3 - 3.2 * ease(s / 0.78) + 5.3 * ease((s - 0.78) / 0.22)
        if key in labels:
            if ix % 3 == 1:
                eye[1] += (1 - s) * 3.7
                eye[0] += sign * 1.8 * (1 - s)
                roll -= sign * (1 - s) * 5.2
            elif ix % 3 == 2:
                eye[1] -= 1.45 * (1 - s)
                eye[0] -= sign * 1.4 * np.sin(s * np.pi)
            if key in ("H745", "H1612", "H2573", "UK"):
                short = float(ease((s - 0.80) / 0.20))
                eye[0] += sign * 2.6 * short
                eye[2] -= 5.1 * short
                aim[0] += sign * 2.5 * short
                aim[2] -= 9.5 * short
                roll += sign * 7.5 * short
        eye, aim, fov, roll = self.camera_pose(n, ix, eye, aim, fov, roll)
        backdrop = self.route_scene if getattr(self, "route_scene", None) is not None else ix
        self.eye = eye
        fw, rt, up, self.ln, self.vp = matrix(eye, aim, fov, roll)
        c = self.c
        c.disable(gl.BLEND | gl.DEPTH_TEST)
        self.spf.use()
        self.earthmaps[0].use(0)
        self.earthmaps[1].use(1)
        setu(
            self.gas,
            eye=eye,
            fw=fw,
            rt=rt,
            up=up,
            lens=self.ln,
            time=t,
            intensity=strength,
            growth=growth,
            beat=bt,
            azimuth=float(backdrop * 0.71),
            worldMap=0,
            nightMap=1,
        )
        self.gasq.render(gl.TRIANGLE_STRIP)
        self.scene.use()
        self.scene.depth_mask = True
        self.scene.clear(0, 0, 0, 1, depth=1)
        self.space.use(0)
        setu(self.blit, tex=0)
        self.blt.render(gl.TRIANGLE_STRIP)
        c.enable(gl.PROGRAM_POINT_SIZE | gl.DEPTH_TEST)
        self.fixed(self.field, model(0, -1, -8, 1, backdrop * 13 + t * 0.07), 0.49 + 0.65 * growth)
        self.fixed(self.stream, model(0.4, -0.45, -7, 1.55, backdrop * 7), 0.22 + 0.55 * growth)
        if ix > 17:
            self.fixed(
                self.stream, model(-1.6, 1.2, -12, 2.05, 56 + t * 0.21), 0.18 + 0.40 * growth
            )
        peak = float(smooth(156, 197.5, t))
        setu(
            self.rush,
            vp=self.vp,
            time=t,
            birth=0.20 + 0.35 * growth + 0.44 * peak,
            peak=peak,
            beat=bt,
            px=float(self.h),
        )
        self.rq.render(gl.POINTS)
        if getattr(self, "route_scene", None) is not None:
            self.draw_procession(n)
        elif key == "finale":
            # Successive streams fan out on the accented climb, behind the individual awards.
            setu(self.crown, vp=self.vp, secs=t, progress=s, beat=bt, height=float(self.h))
            self.crownq.render(gl.POINTS)
            # Two rising orbital streams open around the audience. Every record has its own physical station.
            for j, award in enumerate(floors[:offset]):
                arm = j % 4
                v = (j // 4) / (offset // 4 - 1)
                ang = -2.55 + v * 5.1 + arm * 0.17 + 0.15 * s
                rad = 8.3 + arm * 2.85 + 2.2 * s
                x = rad * np.sin(ang)
                z = -5.3 - rad * (1 - np.cos(ang)) * 0.65
                y = -2.3 + arm * 3.1 + 2.1 * np.sin(ang * 1.34 + arm * 0.4)
                self.record(
                    award,
                    model(x, y, z, 0.46 + 0.09 * arm, -ang * 22),
                    1.5,
                    0.36 + 0.80 * ease((s - 0.07 * arm - 0.1 * v) / 0.40) + 0.10 * bt,
                    False,
                )
            self.carvemodel(3, model(0, 0.52, -1.3, 1.16, 8 + 12 * s), 1.8)
            self.fixed(self.stream, model(1.2, 3.2, -4, 2.0, 91 - 22 * s), 0.55 + 0.73 * s)
        elif key == "gallery":
            for j, award in enumerate(group):
                row, col = divmod(j, 4)
                x = (col - 1.5) * 3.27 + (row - 0.5) * 0.99
                y = 0.12 + row * 3.07 + 0.30 * np.sin(0.64 * x + ix * 0.37)
                z = -0.14 * x * x + 0.64 * np.sin(x * 0.48 + ix * 0.51) - row * 0.42
                if layout == 0:
                    side = 1 if j % 2 else -1
                    rank = j // 2
                    x = side * (3.85 + 0.46 * rank)
                    z = 2.7 - rank * 4.1
                    y = 0.55 + rank * 0.73 + side * 0.46
                elif layout == 1:
                    y += 0.54 * np.sin(0.66 * x + ix)
                    z += 0.65 * x * sign
                    x *= 1.03
                m = model(
                    x,
                    y + 1.27,
                    z,
                    0.79 + 0.04 * np.cos(ix + j),
                    -x * 3.8 + 5.6 * np.sin(t * 0.31 + j),
                )
                self.record(award, m, 0.25 + phase * 1.55 - 0.075 * col, 0.94 + 0.12 * row)
        else:
            # A different collection recedes behind each hero, creating depth along the flight.
            for j in range(8):
                side = 1 if j % 2 else -1
                k = j // 2
                x = side * (4.6 + 0.85 * k)
                z = -2.2 - k * 3.8
                self.record(
                    floors[(ix * 9 + j) % offset],
                    model(
                        x,
                        0.77 + 1.10 * np.sin(j * 1.8 + ix) + 1.2 * k,
                        z,
                        0.70,
                        -side * (22 + 3 * k),
                    ),
                    1.6,
                    0.56 + 0.06 * k,
                    False,
                )
            detailed = {"H745": 0, "UK": 1, "H758": 2, "H2573": 3}
            if key in detailed:
                self.carvemodel(
                    detailed[key], model(0.42, 0.10, 0.02, 1.0, sign * (-17 + 27 * s)), phase
                )
            elif key in ("H19", "H63", "H1612", "H2655"):
                self.record(key, model(-2.55, 2.04, -1.65, 0.91, 18 + 7 * s), phase, 0.76)
                self.record(
                    "D" + key[1:], model(0.68, 2.14, 0.27, 1.05, sign * (-24 + 35 * s)), phase, 1.12
                )
            else:
                self.record(key, model(0.50, 2.10, 0.12, 1.10, sign * (-21 + 31 * s)), phase, 1.05)
        self.scene.depth_mask = True
        self.cleanFb.use()
        c.disable(gl.DEPTH_TEST | gl.BLEND)
        self.hdr.use(0)
        setu(self.clean, hdr=0)
        self.cleanq.render(gl.TRIANGLE_STRIP)
        self.cleanTex.build_mipmaps()
        self.out.use()
        self.cleanTex.use(0)
        setu(
            self.grade,
            frameTex=0,
            T=t,
            screenH=float(self.h),
            dawn=0.38 + 0.50 * growth + 0.10 * en,
            energy=en,
            day=0.0,
            card=0.0,
        )
        self.gq.render(gl.TRIANGLE_STRIP)
        self.cards.paint(t)
        if key in labels:
            alpha = float(ease((u - 0.07) / 0.10) * (1 - ease((u - 0.86) / 0.14)))
            if getattr(self, "processional", False):
                alpha = self.caption_alpha(n, ix, alpha)
            c.enable(gl.BLEND)
            c.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
            if self.cards.radiant:
                from radiant_titles import place, signature

                right_label = (
                    bool(getattr(self, "route", None))
                    and next(st[4] for st in self.route[2] if st[0] == ix) < 0
                )
                place(self.cards, ("honor", key), 1075 if right_label else 56, 847, alpha)
                signature(self.cards, t)
                return
            setu(self.shade, op=alpha)
            self.shq.render(gl.TRIANGLE_STRIP)
            if getattr(self, "processional", False):
                from procession import signature

                for j, y, h in [(0, -0.345, 0.069), (1, -0.488, 0.160), (2, -0.623, 0.064)]:
                    k = key, j
                    width = min(1.55, h * self.cards.g[k][1] * 9 / 16)
                    self.cards.show(k, (-0.866 + width / 2, y), width, alpha, 1.0, True)
                signature(self.cards, t)
                return
            self.cards.show("laurel", (-0.81, -0.61), 0.09, alpha * 0.90, 1.0, True)
            for j, y, h in [(0, -0.474, 0.047), (1, -0.586, 0.106), (2, -0.687, 0.045)]:
                k = (key, j)
                width = min(1.01, h * self.cards.g[k][1] * 9 / 16)
                self.cards.show(k, (-0.723 + width / 2, y), width, alpha, 1.0, True)


def main():
    proof = "proof" in sys.argv
    f = Honors(768, 432) if proof else Honors(1920, 1080)
    if proof:
        sheet = Image.new("RGB", (5 * 252, 6 * 142))
        for i, (a, b, k, ids) in enumerate(cuts):
            f.frame(int(a + (b - a) * 0.68), i)
            sheet.paste(f.read().resize((252, 142)), (i % 5 * 252, i // 5 * 142))
        sheet.save(work / "camera-proof.jpg", quality=90)
        return
    enc = native_library()

    for i, (a, b, key, ids) in enumerate(cuts):
        p = work / f"shot-{i:02}.mp4"
        if "--finale" in sys.argv:
            if key != "finale":
                continue
        elif p.exists():
            continue
        draft = p.with_suffix(".partial.mp4")
        draft.unlink(missing_ok=True)
        require_success(enc.startFilm(bytes(draft), f.w, f.h), "startFilm")
        for n in range(a, b):
            f.frame(n, i)
            require_success(enc.submitFilmFrame(f.out.glo), "submitFilmFrame")
        require_success(enc.endFilm(), "endFilm")
        draft.rename(p)
        print(i, key, b - a, flush=True)


if __name__ == "__main__":
    main()
