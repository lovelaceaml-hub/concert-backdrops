"""Song 9 closing sequence, from the last lift through the 15-second concert hold."""
import argparse
import hashlib
import math
from pathlib import Path
import subprocess
import sys
import time

import moderngl as gl
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d

from render import AUDIO_HASH, FPS, HERE, ROOT, Renderer, design, ease, encode, image_texture, unit
from study import world_mesh

sys.path.insert(0, str(ROOT / "engine"))
from p3d import brand, brand_symbols  # noqa: E402

SOURCE_START = 253.70
SOURCE_END = 275.712
AUDIO_LENGTH = SOURCE_END - SOURCE_START
HOLD = 15
FRAME_COUNT = round(AUDIO_LENGTH * FPS) + HOLD * FPS
DURATION = FRAME_COUNT / FPS
LENS = .84
CHECKS = (.5, 1.56, 3.79, 6.3, 8.8, 10.6, 12.4, 14.4, 16.5, 19.8, 22.02, 29., 36.8)
PLANET_MAPS = (
    ("atlas", "2_no_clouds_4k.jpg", "RGB"),
    ("clouds", "fair_clouds_4k.jpg", "L"),
    ("elevation", "elev_bump_4k.jpg", "L"),
)


def coast_energy(audio):
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", str(SOURCE_START), "-i", str(audio),
        "-t", str(AUDIO_LENGTH), "-ac", "1", "-ar", "12000", "-f", "f32le", "-",
    ])
    sound = np.frombuffer(raw, dtype="<f4")
    cells = np.pad(sound, (0, -len(sound) % 200)).reshape(-1, 200)
    lift = gaussian_filter1d(np.sqrt(np.mean(cells**2, axis=1)), 8)
    return np.pad(np.clip(lift/max(.001, np.percentile(lift, 96)), 0, 1),
                  (0, FRAME_COUNT-len(lift)))


def ribbons():
    """Orbiting strips whose settled contours come from the official heart geometry."""
    vertices = []
    for lane, tip in enumerate((-.50, .50)):
        contour = brand.to_logo_units(brand.heart_outline((tip, 0.)))
        distances = np.r_[0., np.cumsum(np.linalg.norm(np.diff(contour, axis=0), axis=1))]
        arc = np.linspace(0., 1., 421)
        points = np.column_stack([
            np.interp(arc*distances[-1], distances, contour[:, i]) for i in (0, 1)
        ])
        points = (points - brand.GLOBE_CENTER)/brand.GLOBE_RADIUS
        for i in range(len(arc)-1):
            a, b = arc[i:i+2]
            p, q = points[i:i+2]
            vertices.extend(((a,-1,lane,*p),(b,-1,lane,*q),(a,1,lane,*p),
                             (a,1,lane,*p),(b,-1,lane,*q),(b,1,lane,*q)))
    return np.asarray(vertices, dtype="f4")


def expression_strokes():
    vertices = []
    rng = np.random.default_rng(912)
    for i, name in enumerate(brand.LABELS):
        glyph = brand_symbols.symbol_points(name, n=320)
        order, xy = glyph["order"], glyph["xy"]
        count = len(order)
        vertices.append(np.column_stack((xy, np.full(count,i), order, rng.random(count))))
    return np.concatenate(vertices).astype("f4")


def type_mesh():
    coords = [(-.5, -.5), (.5, -.5), (-.5, .5), (.5, .5)]
    return np.asarray(coords, dtype="f4")


class Finale(Renderer):
    def __init__(self, width, height):
        self.width, self.height = width, height
        ctx = self.ctx = gl.create_standalone_context(backend="egl")
        planet = (HERE / "study_world.glsl").read_text()
        common = (HERE / "common.glsl").read_text().replace("LENS = .79", f"LENS = {LENS}")
        self.common = "#version 330\n" + common + "\n" + planet + "\n"
        self.scene = self.target(width, height, "f2", depth=True)
        self.glow_x = self.target(width//4, height//4, "f2")
        self.glow = self.target(width//4, height//4, "f2")
        self.output = self.target(width, height, "f1")

        shared = self.common
        self.common += (HERE / "study_space.glsl").read_text() + "\n"
        self.sky = self.program("finale_sky.glsl")
        self.common = shared
        self.finish = self.program("finish.glsl")
        self.glow_pass = self.program("bloom.glsl")
        mesh, indices = world_mesh(36)
        self.planet = self.program("study_planet.frag", "study_planet.vert", mesh,
                                   "3f", "normal", index=indices)
        contour = ribbons()
        self.streams = self.program("finale_stream.frag", "finale_stream.vert", contour,
                                    "3f 2f", "detail", "outline")
        rng = np.random.default_rng(9041)
        particles = contour[rng.integers(0,len(contour),3000)].copy()
        rands = rng.random((len(particles),2)).astype("f4")
        particles[:,1] = rands[:,0]
        vertices = np.column_stack((particles[:,:3], rands[:,1], particles[:,3:]))
        self.tracers = self.program("finale_symbols.frag", "finale_tracer.vert", vertices,
                                    "4f 2f", "seed", "exact")
        self.symbols = self.program("finale_symbols.frag", "finale_symbols.vert",
                                    expression_strokes(), "3f 2f", "glyph", "event")
        self.ambient = self.program("motes.frag", "motes.vert",
                                    rng.random((2300,6)).astype("f4"), "4f 2f", "seed", "extra")
        self.drift = self.program("finale_drift.frag", "finale_drift.vert",
                                  rng.random((100,4)).astype("f4"), "4f", "seed")
        self.seal = self.program("finale_seal.frag", "finale_seal.vert", type_mesh(), "2f", "point")
        self.type = self.program("type.frag", "type.vert", type_mesh(), "2f", "corner")

        land = ROOT / "assets/p3d/brand/land_2048.png"
        maps = ROOT / "assets/p3d/song09"
        self.maps = {}
        for name, path, mode in (("landmap", land, "L"), *[(n, maps/p, m) for n,p,m in PLANET_MAPS]):
            with Image.open(path) as img:
                im = img.convert(mode)
                tex = ctx.texture(im.size, len(mode), im.tobytes(), alignment=1)
            tex.build_mipmaps()
            tex.repeat_y = False
            self.maps[name] = tex

        self.ink = [
            image_texture(ctx, brand.logo_image(750, parts=parts, pad=0, ss=2))
            for parts in (("heart_r", "heart_l", "gap"), ("globe",), ("grid",), ("branch_l", "branch_r"))
        ]
        outer = brand.logo_rgba(750, parts=("ring",), pad=0, ss=2)
        inner = brand.logo_rgba(750, parts=("globe",), pad=0, ss=2)
        band = outer.copy()
        band[..., 3] = np.maximum(outer[..., 3].astype("i2")-inner[..., 3], 0)
        self.rim = image_texture(ctx, Image.fromarray(band, "RGBA"))
        self.end = image_texture(ctx, design((1040, 440), [
            ("HEALING CONCERT", 520, 52, 30, "jost-latin-600-normal", "#A3324E", 8),
            ("The Words of", 520, 130, 57, "outfit-latin-700-normal", "#273A60", 0),
            ("Mother’s Love", 520, 231, 110, "outfit-latin-700-normal", "#BE3651", 0),
            ("That Bring Peace", 520, 330, 81, "outfit-latin-700-normal", "#2D47A4", 0),
        ]))

    def mark_layer(self, texture, params, box, build, depth, layer):
        self.draw(self.seal, dict(params, mark=box, build=build,
                                  distanceToMark=depth, relief=.025, layer=layer),
                  {"paint": texture}, mode=gl.TRIANGLE_STRIP)

    def render(self, t, piano):
        ctx = self.ctx
        rise = ease(12.9, 21.7, t)
        pastel = ease(13.2, 20.8, t)
        converge = ease(4.22, 10.6, t)
        seal_ink = ease(9.34, 14.25, t)
        globe_ink = ease(10.45, 15.0, t)
        grid_ink = ease(9.7, 13.4, t)
        branch_ink = ease(12.3, 16.28, t)
        settle = ease(20.1, 24.1, t)
        orbital = (1-rise)*(-.23+.52*ease(0.,12.4,t)) + rise*.21
        # Follow the first current over the limb before revealing the world.
        near = 1.-ease(.75,5.95,t)
        d = 4.26+.81*ease(0,14.5,t)+.15*rise-1.95*near
        orbital -= .20*near
        eye = np.array([math.sin(orbital)*d + .055*math.sin(t*.17), .16+.39*rise,
                        math.cos(orbital)*d+.044*math.cos(t*.12)])
        aim = np.array([0., -.10+.37*rise+.018*math.sin(t*.15), 0.])
        forward = unit(aim-eye)
        right = unit(np.cross(forward, (0,1,0)))
        up = unit(np.cross(right, forward))
        depth = float(np.linalg.norm(aim-eye))
        r = (1.25-.23*ease(0.,4.7,t)-.17*ease(5.0,13.0,t))*(1.-rise)
        r += rise * (.167*self.width/self.height*LENS*depth*brand.GLOBE_RADIUS/brand.LOGO_ASPECT)
        logo_height = r/(math.sqrt(depth*depth-r*r)*LENS*brand.GLOBE_RADIUS)
        logo_width = logo_height * brand.LOGO_ASPECT * self.height/self.width
        screen = np.array([
            .518-.018*rise+.010*math.sin(t*.31)*(1.-rise),
            (.53-.025*ease(3.8,10,t))*(1.-rise)+(.794+brand.GLOBE_CENTER[1]*logo_height)*rise,
        ])
        screen = screen*(1.-near)+np.array([.64,.28])*near
        center = aim+((screen[0]-.5)*self.width/self.height*right+(screen[1]-.5)*up)*depth*LENS
        mark_box = (screen[0]-brand.GLOBE_CENTER[0]*logo_height*self.height/self.width,
                    screen[1]-brand.GLOBE_CENTER[1]*logo_height, logo_width, logo_height)
        light = unit(forward*.925-right*(.215+.077*ease(0,3.79,t))+up*.19)
        swell = .56*math.exp(-((t-1.54)/.44)**2)+.75*math.exp(-((t-3.79)/.57)**2)
        dawn = (.37+.53*ease(.1,4.0,t)+.16*swell)*(1.-pastel*.50)
        params = dict(resolution=(self.width,self.height), eye=tuple(eye), forward=tuple(forward),
                      right=tuple(right), up=tuple(up), center=tuple(center), time=t, radius=r,
                      world=1., dawn=dawn, sunrise=tuple(light), pastel=pastel,
                      piano=float(piano), peak=.24+swell*.72, convergence=converge,
                      sealed=seal_ink, finale=pastel)
        self.scene[0].use()
        self.scene[0].clear(depth=1.)
        ctx.disable(gl.BLEND | gl.DEPTH_TEST)
        self.draw(self.sky, params, vertices=3)

        ctx.enable(gl.BLEND | gl.DEPTH_TEST)
        ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        if globe_ink < .9999:
            ctx.disable(gl.BLEND)
            ctx.enable(gl.CULL_FACE)
            planet = dict(params, time=t+35., shell=1.)
            self.draw(self.planet, planet, self.maps)
            ctx.disable(gl.CULL_FACE)
            ctx.enable(gl.BLEND)
            ctx.blend_func = gl.ONE, gl.ONE
            self.scene[0].depth_mask = False
            self.draw(self.planet, dict(planet, shell=1.061, dawn=dawn*(1.-grid_ink),
                                        atmosphereOpacity=1.-grid_ink), self.maps)
            self.scene[0].depth_mask = True

        self.scene[0].depth_mask = False
        if seal_ink < .9999:
            ctx.blend_func = gl.ONE, gl.ONE
            ctx.enable(gl.PROGRAM_POINT_SIZE)
            self.draw(self.streams, params)
            self.draw(self.tracers, params, mode=gl.POINTS)
            self.draw(self.ambient, params, mode=gl.POINTS)
            if t < 12.7:
                self.draw(self.symbols, params, mode=gl.POINTS)
        ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        if seal_ink > 0.:
            self.mark_layer(self.ink[0], params, mark_box, 1.21*seal_ink, depth+r*.23, 0.)
        ctx.disable(gl.DEPTH_TEST)
        if globe_ink > 0.:
            self.mark_layer(self.ink[1], params, mark_box, 1.21*globe_ink, depth-r*1.02, 1.)
        if grid_ink > 0.:
            self.mark_layer(self.rim, params, mark_box, 1.21*grid_ink, depth-r*1.03, 2.)
            self.mark_layer(self.ink[2], params, mark_box, 1.21*grid_ink, depth-r*1.03, 2.)
        if branch_ink > 0.:
            self.mark_layer(self.ink[3], params, mark_box, 1.21*branch_ink, depth-r*1.04, 2.)
        if pastel > .04:
            ctx.enable(gl.PROGRAM_POINT_SIZE)
            self.draw(self.drift, dict(params, pastel=pastel*(.74-.10*settle)), mode=gl.POINTS)
        if rise > .30:
            self.card(self.end, params, .5, .431, .59, ease(16.0,21.7,t), 1.24, .012)
        self.scene[0].depth_mask = True
        ctx.disable(gl.BLEND)

        self.glow_x[0].use()
        self.draw(self.glow_pass, {"stepSize": (4.2/self.width,0.), "threshold":True},
                  {"image":self.scene[1]}, vertices=3)
        self.glow[0].use()
        self.draw(self.glow_pass, {"stepSize": (0.,4.2/self.height), "threshold":False},
                  {"image":self.glow_x[1]}, vertices=3)
        self.output[0].use()
        self.draw(self.finish, {}, {"scene": self.scene[1], "bloom": self.glow[1]}, vertices=3)
        return self.output[0].read(components=3, alignment=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--proof", action="store_true")
    mode.add_argument("--range", type=int, nargs=2, metavar=("FIRST", "END"))
    args = parser.parse_args()
    if hashlib.sha256(args.audio.read_bytes()).hexdigest() != AUDIO_HASH:
        raise ValueError("Use Song 9’s catalogued soloist recording")
    energy = coast_energy(args.audio)
    size = (960,540) if args.proof else (1920,1080)
    renderer = Finale(*size)
    started = time.monotonic()
    if args.proof:
        args.output.mkdir(parents=True, exist_ok=True)
        for sec in CHECKS:
            frame = round(sec*FPS)
            pixels = renderer.render(frame/FPS, energy[frame])
            image = Image.frombytes("RGB", size, pixels).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            image.save(args.output / f"{frame:04d}.jpg", quality=94)
    else:
        first, end = args.range
        if not 0 <= first < end <= FRAME_COUNT:
            raise ValueError(f"Frames must be within 0 to {FRAME_COUNT}")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        partial = args.output.with_suffix(".partial.mp4")
        encoder = encode(partial, *size)
        try:
            with encoder.stdin as stdin:
                for frame in range(first,end):
                    stdin.write(renderer.render(frame/FPS,energy[frame]))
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
