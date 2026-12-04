"""Song 9 close-up study of Concession, from the final chorus."""
import argparse
import hashlib
import math
from pathlib import Path
import time

import moderngl as gl
import numpy as np
from PIL import Image

from render import (
    AUDIO_HASH, FPS, HERE, ROOT, Renderer, design, ease, encode, image_texture,
    profile, puzzle_mesh, ribbon_mesh, song_energy, unit,
)

DURATION = 30
CHECKS = (0, 4, 8.5, 11.58, 14.5, 17.5, 20, 23.9, 26.2, 29.5)
FLOOR = -1.51
HERO = {(1, 1): (6.4, 11.58, 22, 0.), (1, 2): (0., 1., 20, 0.)}
POSES = np.array([
    [.92, .73, 2.14,   .035, .25, .96],
    [.65, .64, 2.27,   .14, .33, .85],
    [.31, .63, 2.61,   .45, .34, .65],
    [-.34, .82, 3.00,   .12, .14, .63],
    [-1.25, 1.13, 4.37,  -.04, -.22, .04],
    [-1.58, 1.32, 4.88,  -.06, -.16, -.02],
    [-1.43, 1.31, 4.90,  -.06, -.21, -.04],
    [-1.06, 1.25, 4.94,  -.04, -.18, -.055],
])
TIMES = (0., 4.8, 9.4, 13.0, 19.5, 22.5, 26., 30.)


def glide(t):
    """Cubic Hermite camera path with shared velocities at each knot."""
    index = int(np.clip(np.searchsorted(TIMES, t, side="right") - 1, 0, len(TIMES)-2))
    a, b = index, index+1
    prev, after = max(a-1, 0), min(b+1, len(TIMES)-1)
    dt = TIMES[b]-TIMES[a]
    x = (t-TIMES[a])/dt
    va = (POSES[b]-POSES[prev])/(TIMES[b]-TIMES[prev])
    vb = (POSES[after]-POSES[a])/(TIMES[after]-TIMES[a])
    return (
        (2*x**3-3*x**2+1)*POSES[a] + (x**3-2*x**2+x)*dt*va
        + (-2*x**3+3*x**2)*POSES[b] + (x**3-x**2)*dt*vb
    )


def instrument():
    """Turned agate pedestal with brass fillets, grooved lip and inset cradle."""
    profile = (
        (.001,-1.506,0), (1.28,-1.506,0), (1.33,-1.493,1),
        (1.349,-1.465,1), (1.349,-1.443,1), (1.328,-1.431,1),
        (1.314,-1.410,0), (1.321,-1.377,0), (1.311,-1.340,0),
        (1.291,-1.311,1), (1.272,-1.301,1), (1.256,-1.295,1),
        (1.234,-1.291,1), (1.221,-1.297,1), (1.207,-1.297,1),
        (1.195,-1.289,1), (1.185,-1.288,0), (.94,-1.285,0),
        (.85,-1.279,1), (.80,-1.266,1), (.73,-1.218,1),
        (.69,-1.199,1), (.62,-1.194,0), (.001,-1.194,0),
    )
    angles = np.linspace(0, math.tau, 281)
    x, z = np.sin(angles), np.cos(angles)
    rows = []
    for i, (r, y, metal) in enumerate(profile):
        early = np.array(profile[max(0, i-1)][:2])
        late = np.array(profile[min(i+1, len(profile)-1)][:2])
        dr, dy = late - early
        v = unit(np.array([dy, -dr]))
        rows.append(np.column_stack((r*x, np.full(len(x), y), r*z,
                                     v[0]*x, np.full(len(x), v[1]), v[0]*z,
                                     np.full(len(x), metal))))
    a, b = np.array(rows[:-1]), np.array(rows[1:])
    return np.stack((a[:,:-1], b[:,:-1], a[:,1:], a[:,1:], b[:,:-1], b[:,1:]),
                    axis=2).reshape(-1, 7).astype("f4")


def armillary():
    """Two low bronze arcs fitted behind the globe, with machined beads."""
    mesh = []
    for ring in (0, 1):
        radius = 1.29+ring*.085
        angle = np.linspace(.12+ring*.34, math.pi-.11-ring*.22, 257)
        section = np.linspace(0., math.tau, 15)
        phi, theta = np.meshgrid(angle, section, indexing="ij")
        roll = .22+ring*.16
        axis_a = np.array([math.cos(roll), math.sin(roll), 0.])
        axis_b = np.array([-.55*math.sin(roll), .55*math.cos(roll), -.835])
        inward = np.cross(axis_a, axis_b)
        radial = np.cos(phi)[...,None]*axis_a+np.sin(phi)[...,None]*axis_b
        normal = np.cos(theta)[...,None]*radial+np.sin(theta)[...,None]*inward
        cross = np.cos(theta)[...,None]*radial*.035+np.sin(theta)[...,None]*inward*.049
        origin = np.array([0., -.12-ring*.086, -.115])
        position = origin+radius*radial+cross
        surface = np.concatenate((position, normal, np.full((*phi.shape, 1), 2.)), axis=-1)
        a, b, c, d = surface[:-1,:-1], surface[1:,:-1], surface[:-1,1:], surface[1:,1:]
        mesh.append(np.stack((a,b,c,c,b,d), axis=2).reshape(-1,7))
    return np.concatenate(mesh).astype("f4")


def seam_paths():
    """Trace the actual puzzle tabs and sockets on the front of the globe."""
    curve = profile()
    u, v = curve.T
    rows = []
    for lane in range(9):
        if lane < 6:
            col, row = divmod(lane, 3)
            hand = (-1)**(row+col)
            xy = np.column_stack((1-hand*v+col, u+row))
        else:
            row = lane-6 if lane<8 else 1
            col = 1 if lane<8 else 2
            hand = (-1)**(row+col)
            xy = np.column_stack((1-u+col, 1+hand*v+row))
        xy = xy * (2/3) - 1
        path = unit(np.column_stack((xy, np.ones(len(xy)))))
        distance = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        by_length = np.linspace(0., distance[-1], 170)
        p = unit(np.stack([np.interp(by_length, distance, path[:, k]) for k in range(3)], axis=1))
        for j, point in enumerate(p):
            age = j/(len(p)-1)
            rows.append((*point, age, lane, np.sin(lane*18.3+j*37.11)))
    return np.array(rows, dtype="f4")


class Study(Renderer):
    def __init__(self, width, height):
        self.width, self.height = width, height
        ctx = self.ctx = gl.create_standalone_context(backend="egl")
        common = (HERE / "common.glsl").read_text().replace("LENS = .79", "LENS = .84")
        self.common = "#version 330\n" + common + "\n"
        tex = ctx.texture((width, height), 4, dtype="f2")
        depth = self.depth = ctx.depth_texture((width, height))
        depth.compare_func = ""
        self.scene = ctx.framebuffer([tex], depth), tex
        self.halo_x = self.target(width//4, height//4, "f2")
        self.halo = self.target(width//4, height//4, "f2")
        self.output = self.target(width, height, "f1")
        self.sky = self.program("study_sky.glsl")
        self.bloom = self.program("bloom.glsl")
        self.finish = self.program("study_finish.glsl")
        tiles, indices = puzzle_mesh(HERO)
        self.tile = self.program("study_tile.frag", "study_tile.vert", tiles, "3f 3f 3f 4f 2f",
                                 "position", "normal", "moveAxis", "movement", "detail", index=indices)
        self.base = self.program("study_brass.frag", "study_brass.vert", np.concatenate((instrument(), armillary())), "3f 3f 1f",
                                 "position", "normal", "surfaceType")
        motes = np.random.default_rng(925).random((1100, 6)).astype("f4")
        self.motes = self.program("motes.frag", "motes.vert", motes, "4f 2f", "seed", "extra")
        grains = np.random.default_rng(942).random((4700, 4)).astype("f4")
        common = self.common
        self.common += (HERE / "study_heart.glsl").read_text() + "\n"
        self.current = self.program("study_current.frag", "study_current.vert", grains, "4f", "grain")
        self.filament = self.program("study_filament.frag", "study_filament.vert", ribbon_mesh(), "3f", "strip")
        self.common = common
        self.seams = self.program("study_seam.frag", "study_seam.vert", seam_paths(), "3f 3f",
                                  "position", "progress")
        corners = np.array([(x, y) for x in np.linspace(-.5, .5, 19) for y in (-.5, .5)], dtype="f4")
        self.type = self.program("type.frag", "type.vert", corners, "2f", "corner")
        land = Image.open(ROOT / "assets/p3d/brand/land_2048.png").convert("L")
        self.land = ctx.texture(land.size, 1, land.tobytes(), alignment=1)
        self.land.build_mipmaps()
        self.phrase = image_texture(ctx, design((1040, 380), [
            ("CONCESSION", 520, 130, 43, "jost-latin-500-normal", "#78C8F8", 10),
            ("“Please, after you.”", 520, 232, 105, "cormorant-garamond-latin-700-italic", "#FFF1D8", 0),
        ], underline=(520, 165, 106, "#DAAB71")))

    def render(self, t, piano):
        ctx = self.ctx
        pose = glide(t)
        eye = pose[:3]
        forward = unit(pose[3:]-eye)
        right = unit(np.cross(forward, [0, 1, 0]))
        up = unit(np.cross(right, forward))
        contact = math.exp(-((t - 11.58) / .94)**2)
        swell = math.exp(-((t-24.)/1.25)**2)
        warmth = .21+.55*ease(6.4, 15.6, t)+.41*contact+.45*swell
        center = (0., -.07, 0.)
        focusAt = np.array([-.15, .27, 1.13])*(1-ease(11.5, 18.4, t))
        focus = float(np.dot(focusAt-eye, forward))
        params = dict(resolution=(self.width, self.height), eye=tuple(eye), forward=tuple(forward),
                      right=tuple(right), up=tuple(up), center=center, time=t, radius=1.,
                      finale=0., peak=.13+.37*contact+.27*ease(11., 17., t)+.22*swell,
                      piano=float(piano), floorLevel=FLOOR, warmth=warmth)
        self.scene[0].use()
        self.scene[0].clear(depth=1.)
        ctx.disable(gl.BLEND | gl.DEPTH_TEST)
        self.draw(self.sky, params, vertices=3)
        ctx.enable(gl.DEPTH_TEST | gl.BLEND)
        ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        self.draw(self.base, dict(params, mirror=True))
        self.draw(self.tile, dict(params, mirror=True), {"landmap": self.land})
        if t > 12:
            ctx.enable(gl.PROGRAM_POINT_SIZE)
            ctx.blend_func = gl.ONE, gl.ONE
            self.draw(self.current, dict(params, mirror=True), mode=gl.POINTS)
            if t > 17.3:
                self.draw(self.filament, dict(params, mirror=True))
        ctx.disable(gl.BLEND)
        self.draw(self.base, dict(params, mirror=False))
        self.draw(self.tile, dict(params, mirror=False), {"landmap": self.land})
        ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        ctx.blend_func = gl.ONE, gl.ONE
        self.draw(self.motes, params, mode=gl.POINTS)
        if t > 10.8:
            self.draw(self.seams, params, mode=gl.POINTS)
        if t > 12:
            self.draw(self.current, dict(params, mirror=False), mode=gl.POINTS)
            if t > 17.3:
                self.draw(self.filament, dict(params, mirror=False))
        ctx.disable(gl.DEPTH_TEST | gl.BLEND)
        self.halo_x[0].use()
        self.draw(self.bloom, {"stepSize": (4./self.width, 0.), "threshold": True},
                  {"image": self.scene[1]}, vertices=3)
        self.halo[0].use()
        self.draw(self.bloom, {"stepSize": (0., 4./self.height), "threshold": False},
                  {"image": self.halo_x[1]}, vertices=3)
        self.output[0].use()
        self.draw(self.finish, dict(params, focus=focus),
                  {"bloom": self.halo[1], "scene": self.scene[1], "depthMap": self.depth}, vertices=3)
        ctx.enable(gl.BLEND)
        ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        self.cue(self.phrase, dict(params, displayInk=1.), 5.8, 13., .804, .305, .37)
        ctx.disable(gl.BLEND)
        return self.output[0].read(components=3, alignment=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--proof", action="store_true")
    selection.add_argument("--range", nargs=2, type=int, metavar=("FIRST", "END"))
    args = parser.parse_args()
    if hashlib.sha256(args.audio.read_bytes()).hexdigest() != AUDIO_HASH:
        raise ValueError("Use the concert soloist recording from the Song 9 catalog")
    energy = song_energy(args.audio)
    size = (960, 540) if args.proof else (1920, 1080)
    renderer = Study(*size)
    started = time.monotonic()
    if args.proof:
        args.output.mkdir(parents=True, exist_ok=True)
        for t in CHECKS:
            raw = renderer.render(t, energy[round(t*FPS)])
            im = Image.frombytes("RGB", size, raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            im.save(args.output / f"{round(t*FPS):04d}.jpg", quality=95)
    else:
        first, end = args.range
        if not 0 <= first < end <= DURATION*FPS:
            raise ValueError(f"The range must be within 0 to {DURATION*FPS}")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        partial = args.output.with_suffix(".partial.mp4")
        encoder = encode(partial, *size)
        try:
            with encoder.stdin as pipe:
                for frame in range(first, end):
                    pipe.write(renderer.render(frame/FPS, energy[frame]))
                    if (frame-first) % 100 == 0:
                        print(f"Frame {frame}", flush=True)
            if encoder.wait():
                raise RuntimeError("FFmpeg video encoding failed")
        except BaseException:
            encoder.terminate()
            encoder.wait()
            partial.unlink(missing_ok=True)
            raise
        partial.replace(args.output)
    print(f"Finished in {time.monotonic()-started:.2f} seconds", flush=True)


if __name__ == "__main__":
    main()
