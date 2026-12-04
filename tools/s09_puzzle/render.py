"""Render the Song 9 puzzle-Earth review on Linux Mesa/EGL."""
import argparse
import hashlib
import math
from pathlib import Path
import subprocess
import sys
import time

import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "engine"))
from p3d import brand, words  # noqa: E402

FPS = 60
SOURCE_START = 231.26
SOURCE_END = 275.712
HOLD = 15
FRAME_COUNT = round((SOURCE_END - SOURCE_START + HOLD) * FPS)
AUDIO_HASH = "0b276d665905dfc32ef6509035246fa94f81760bf72daad299bce050ed5b7e97"
PEAKS = (241.58 - SOURCE_START, 242.84 - SOURCE_START, 255.26 - SOURCE_START)
CHECKS = (2, 8, 14, 20, 27, 34, 38, 41, 44, 51, 58)
QUAD = """
out vec2 uv;
void main(){
    uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(uv*2.-1.,0.,1.);
}
"""


def ease(start, stop, time):
    phase = np.clip((time - start) / (stop - start), 0, 1)
    return float(phase * phase * (3 - 2 * phase))


def unit(vector):
    return vector / np.linalg.norm(vector, axis=-1, keepdims=True)


def profile():
    """A symmetric, narrow-neck contour shared by both pieces at each seam."""
    points = [(0, 0), (.29, 0), (.39, 0), (.425, .025), (.425, .065),
              (.397, .116), (.411, .172), (.455, .208), (.5, .215)]
    points += [(1-x, y) for x, y in points[-2::-1]]
    p = np.array([points[0], *points, points[-1]])
    curve = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i-1:i+3]
        u = np.arange(3)[:, None] / 3
        curve.extend(.5 * ((2*b) + (c-a)*u + (2*a-5*b+4*c-d)*u**2
                            + (3*b-a-3*c+d)*u**3))
    return np.array(curve)


FACES = (
    ((0, 0, 1), (1, 0, 0), (0, 1, 0)),
    ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
    ((0, 0, -1), (-1, 0, 0), (0, 1, 0)),
    ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
    ((0, 1, 0), (1, 0, 0), (0, 0, -1)),
    ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
)
HERO = {
    (1, 2): (12.3, 17.5, 0, -1.),
    (2, 1): (18.6, 23.8, 1, 1.),
    (0, 1): (24.2, 29.1, 3, -1.),
    (1, 1): (30.2, 36.8, 4, 1.),
    (1, 0): (0., 1., 13, -1.),
}


def puzzle_mesh(hero=HERO):
    contour = profile()
    u, v = contour.T
    meshes = []
    indices = []
    count = 0
    for face, (face_z, face_x, face_y) in enumerate(np.array(FACES, float)):
        for row in range(3):
            for col in range(3):
                hand = (-1) ** (row + col + face)
                outline = np.concatenate((
                    np.column_stack((u, -hand*v*(row > 0))),
                    np.column_stack((1-hand*v*(col < 2), u)),
                    np.column_stack((1-u, 1+hand*v*(row < 2))),
                    np.column_stack((hand*v*(col > 0), 1-u)),
                ))
                axis = unit(face_z + (col-1)*face_x*2/3 + (row-1)*face_y*2/3)
                static = (0., 1., (row * 3 + col + face * 2) % 9, 0.)
                motion = hero.get((row, col), static) if face == 0 else static
                # The outer bevel and the inner wall share the same projected outline.
                rings = []
                for scale, radius, bevel, glazed in (
                    (.001, 1.001, 0., 1.), (.22, 1.002, 0., 1.),
                    (.46, 1.003, 0., 1.), (.69, 1.003, 0., 1.),
                    (.86, 1.002, 0., 1.), (.975, 1., .07, 1.),
                    (.990, .983, .8, 1.), (.990, .945, .34, .0),
                ):
                    coords = .5 + (outline - .5) * scale
                    x = 2*(coords[:, 0] + col)/3 - 1
                    y = 2*(coords[:, 1] + row)/3 - 1
                    normal = unit(face_z + x[:, None]*face_x + y[:, None]*face_y)
                    if bevel > .3:
                        edge = unit(normal - axis)
                        light_normal = unit(normal*.45 + edge*.9)
                    else:
                        light_normal = normal
                    parameters = np.broadcast_to([*axis, *motion, bevel, glazed], (len(x), 9))
                    rings.append(np.column_stack((normal*radius, light_normal, parameters)))
                shell = np.asarray(rings).reshape(-1, 15)
                ring_ids = np.arange(count, count + len(shell), dtype="i4").reshape(len(rings), -1)
                current = ring_ids[:-1]
                next_ring = ring_ids[1:]
                after = np.roll(current, -1, axis=1)
                after_next = np.roll(next_ring, -1, axis=1)
                indices.append(np.stack((current, next_ring, after, after, next_ring, after_next), axis=2))
                meshes.append(shell)
                count += len(shell)
    return np.concatenate(meshes).astype("f4"), np.concatenate(indices).ravel()


def ribbon_mesh():
    rows = []
    for lane in range(4):
        for u in np.linspace(0., 1., 400, endpoint=False):
            v = u + 1 / 400
            rows.extend(((u, -1, lane), (v, -1, lane), (u, 1, lane),
                         (u, 1, lane), (v, -1, lane), (v, 1, lane)))
    return np.asarray(rows, dtype="f4")


def image_texture(context, image):
    image = image.convert("RGBA")
    texture = context.texture(image.size, 4, image.tobytes(), alignment=1)
    texture.build_mipmaps()
    texture.repeat_x = texture.repeat_y = False
    return texture


def design(size, lines, logo=None, underline=None):
    image = Image.new("RGBA", size)
    draw = ImageDraw.Draw(image)
    if logo:
        height, x, y = logo
        icon = brand.logo_image(height, pad=.02, ss=2)
        image.alpha_composite(icon, (round(x-icon.width/2), round(y-icon.height/2)))
    for message, x, y, px, font_name, color, spacing in lines:
        font = ImageFont.truetype(str(ROOT / "fonts" / f"{font_name}.ttf"), px)
        if not spacing:
            draw.text((x, y), message, font=font, anchor="mm", fill=color)
            continue
        widths = [font.getlength(char) for char in message]
        left = x - (sum(widths) + spacing * (len(widths) - 1)) / 2
        for char, width in zip(message, widths):
            draw.text((left, y), char, font=font, anchor="lm", fill=color)
            left += width + spacing
    if underline:
        x, y, width, color = underline
        draw.line((x-width/2, y, x+width/2, y), fill=color, width=2)
    return image


def typography():
    serif = "cormorant-garamond-latin-700-normal"
    italic = "cormorant-garamond-latin-700-italic"
    jost = "jost-latin-500-normal"
    outfit = "outfit-latin-700-normal"
    ivory, gold = "#FFF1DD", "#FFD490"
    title = design((1024, 620), [
        ("HEALING CONCERT", 512, 200, 42, jost, gold, 7),
        ("The Words of Mother's Love", 512, 290, 72, serif, ivory, 0),
        ("That Bring Peace", 512, 384, 93, italic, ivory, 0),
        ("LAS VEGAS", 512, 496, 28, jost, gold, 6),
    ], logo=(98, 512, 92), underline=(512, 448, 120, gold))
    song = design((1024, 500), [
        ("Let's Save", 512, 170, 132, serif, ivory, 0),
        ("the World", 512, 310, 144, italic, ivory, 0),
    ], underline=(512, 417, 136, gold))
    bug = design((700, 166), [
        ("Let's Save the World", 435, 58, 49, serif, ivory, 0),
        ("The Words of Mother's Love That Bring Peace", 435, 115, 25, italic, ivory, 0),
    ], logo=(127, 104, 83))
    end = design((1040, 420), [
        ("HEALING CONCERT", 520, 52, 27, jost, "#A03148", 8),
        ("The Words of", 520, 120, 54, outfit, "#293653", 0),
        ("Mother's Love", 520, 213, 110, outfit, "#BE354D", 0),
        ("That Bring Peace", 520, 313, 82, outfit, "#314EAF", 0),
    ])
    exact = {row["label"]: row["lines"] for row in words.EXPRESSIONS}
    expressions = []
    for label, hue, begin, end_at in (
        ("Greeting", "#FF4B5A", 11.7, 18.25),
        ("Gratitude", "#FFAF4C", 18.3, 24.05),
        ("Inclusiveness", "#28BB4A", 24.1, 30.55),
        ("Concession", "#3DB4FF", 30.6, 38.0),
    ):
        phrases = exact[label]
        rows = [(label.upper(), 500, 106, 40, jost, hue, 6)]
        size = 67 if len(phrases) > 1 else 80
        for i, phrase in enumerate(phrases):
            rows.append((phrase, 500, 200 + i*79, size, italic, ivory, 0))
        expressions.append((design((1000, 380), rows, underline=(500, 143, 88, hue)), begin, end_at))
    return title, song, bug, end, expressions


def song_energy(audio):
    source = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", str(SOURCE_START), "-i", str(audio),
        "-t", str(SOURCE_END-SOURCE_START), "-ac", "1", "-ar", "12000", "-f", "f32le", "-",
    ])
    samples = np.frombuffer(source, dtype="<f4")
    samples = np.pad(samples, (0, -len(samples) % 200)).reshape(-1, 200)
    rms = gaussian_filter1d(np.sqrt(np.mean(samples**2, axis=1)), 9)
    return np.pad(np.clip(rms / np.percentile(rms, 96), 0, 1), (0, FRAME_COUNT-len(rms)))


class Renderer:
    def __init__(self, width, height):
        self.width, self.height = width, height
        ctx = self.ctx = gl.create_standalone_context(backend="egl")
        self.common = "#version 330\n" + (HERE / "common.glsl").read_text()
        self.scene = self.target(width, height, "f2", depth=True)
        self.halo_x = self.target(width//4, height//4, "f2")
        self.halo = self.target(width//4, height//4, "f2")
        self.output = self.target(width, height, "f1")
        self.sky = self.program("sky.glsl")
        self.bloom = self.program("bloom.glsl")
        self.finish = self.program("finish.glsl")
        tiles, indices = puzzle_mesh()
        self.tile = self.program("tile.frag", "tile.vert", tiles, "3f 3f 3f 4f 2f",
                                 "position", "normal", "moveAxis", "movement", "detail", index=indices)
        self.ribbons = self.program("ribbon.frag", "ribbon.vert", ribbon_mesh(), "3f", "strip")
        motes = np.random.default_rng(925).random((5200, 6)).astype("f4")
        self.motes = self.program("motes.frag", "motes.vert", motes, "4f 2f", "seed", "extra")
        corners = np.array([(x, y) for x in np.linspace(-.5, .5, 19) for y in (-.5, .5)], dtype="f4")
        self.type = self.program("type.frag", "type.vert", corners, "2f", "corner")
        land = Image.open(ROOT / "assets/p3d/brand/land_2048.png").convert("L")
        self.land = ctx.texture(land.size, 1, land.tobytes(), alignment=1)
        self.land.build_mipmaps()
        title, song, bug, end, phrases = typography()
        self.title, self.song, self.bug, self.end = [image_texture(ctx, im) for im in (title, song, bug, end)]
        self.phrases = [(image_texture(ctx, im), a, b) for im, a, b in phrases]
        self.hearts = image_texture(ctx, brand.logo_image(640, parts=("heart_r", "heart_l", "gap"), pad=0, ss=2))
        self.emblem = image_texture(ctx, brand.logo_image(640, pad=0, ss=2))

    def target(self, width, height, dtype, depth=False):
        ctx = self.ctx
        tex = ctx.texture((width, height), 4, dtype=dtype)
        tex.repeat_x = tex.repeat_y = False
        attach = ctx.depth_renderbuffer((width, height)) if depth else None
        return ctx.framebuffer([tex], attach), tex

    def program(self, fragment, vertex=None, data=None, layout=None, *attrs, index=None):
        vert = (HERE / vertex).read_text() if vertex else QUAD
        prog = self.ctx.program(vertex_shader=self.common+vert,
                                fragment_shader=self.common+(HERE / fragment).read_text())
        buffers = [(self.ctx.buffer(data.tobytes()), layout, *attrs)] if attrs else []
        index_buffer = self.ctx.buffer(index.tobytes()) if index is not None else None
        return prog, self.ctx.vertex_array(prog, buffers, index_buffer)

    @staticmethod
    def draw(pass_, values, textures=None, mode=gl.TRIANGLES, vertices=-1):
        prog, vao = pass_
        for k, value in values.items():
            if k in prog:
                prog[k].value = value
        for i, (name, texture) in enumerate((textures or {}).items()):
            texture.use(i)
            prog[name].value = i
        vao.render(mode=mode, vertices=vertices)

    def card(self, texture, params, x, y, width, opacity=1., writing=1.20, curved=.19,
             layer=2.2):
        height = width * self.width/self.height * texture.height/texture.width
        self.draw(self.type, dict(params, box=(x, y, width, height), opacity=opacity,
                                  writing=writing, shine=.72, curved=curved, layer=layer),
                  {"ink": texture}, mode=gl.TRIANGLE_STRIP)

    def cue(self, texture, params, start, stop, x, y, width, layer=2.1):
        t = params["time"]
        opacity = ease(start, start+.54, t) * (1-ease(stop-.62, stop, t))
        if opacity > 0:
            write = 1.24 * ease(start, start+.84, t)
            self.card(texture, params, x, y, width, opacity, write, layer=layer)

    def render(self, t, piano):
        ctx = self.ctx
        phase = ease(36.0, 44.0, t)
        finale = ease(39.74, 44.35, t)
        peak = max(math.exp(-((t - beat) / .9)**2) for beat in PEAKS)
        peak = min(1., .29*ease(5, 17, t)+.42*ease(24, 37, t)+peak*.68)
        eye = np.array([-.85+1.42*ease(0, 44, t)+.05*math.sin(t*.22),
                        .18+.19*math.sin(t*.076), 4.42+.17*math.cos(t*.073)])
        forward = unit(-eye)
        right = unit(np.cross(forward, [0, 1, 0]))
        up = unit(np.cross(right, forward))
        distance = float(np.linalg.norm(eye))
        screen_x = (1-phase) * (.690 + .020*math.sin(t*.14)) + phase*.500
        screen_y = (1-phase) * (.523 + .025*math.sin(t*.20)) + phase*.794
        center = (.79*distance * ((screen_x-.5)*self.width/self.height*right
                                 + (screen_y-.5)*up))
        radius = (.925+.077*math.sin(t*.17))*(1-phase)+.253*phase
        params = dict(resolution=(self.width, self.height), eye=tuple(eye),
                      forward=tuple(forward), right=tuple(right), up=tuple(up),
                      center=tuple(center), time=t, radius=radius,
                      finale=finale, peak=peak, piano=float(piano))
        framebuffer = self.scene[0]
        framebuffer.use()
        framebuffer.clear(depth=1.)
        ctx.disable(gl.BLEND | gl.DEPTH_TEST)
        self.draw(self.sky, params, vertices=3)
        # The mark's globe aligns with the puzzle Earth's center and projected size.
        mark_height = radius / (brand.GLOBE_RADIUS * .79 * distance)
        mark_width = mark_height * brand.LOGO_ASPECT * self.height/self.width
        mark_x = screen_x-brand.GLOBE_CENTER[0]*mark_height*self.height/self.width
        mark_y = screen_y-brand.GLOBE_CENTER[1]*mark_height
        if phase > .66:
            ctx.enable(gl.BLEND)
            ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
            self.card(self.hearts, params, mark_x, mark_y, mark_width,
                      ease(40.0, 42.3, t), 1.22*ease(39.8, 42.1, t), .024, 4.9)
            ctx.disable(gl.BLEND)
        if finale < 1:
            ctx.enable(gl.DEPTH_TEST)
            self.draw(self.tile, params, {"landmap": self.land})
        ctx.enable(gl.PROGRAM_POINT_SIZE | gl.BLEND)
        ctx.blend_func = gl.ONE, gl.ONE
        if 8.9 < t < 44.2:
            self.draw(self.ribbons, params)
        self.draw(self.motes, params, mode=gl.POINTS)
        ctx.disable(gl.DEPTH_TEST)
        ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        if finale > 0:
            self.card(self.emblem, params, mark_x, mark_y, mark_width,
                      ease(39.74, 43.8, t), 1.22, .020, 4.1)
        self.cue(self.title, params, -.9, 6.10, .275, .56, .49)
        self.cue(self.song, params, 5.8, 11.7, .273, .56, .49)
        self.cue(self.bug, params, 12.5, 38.8, .225, .124, .35)
        for i, (phrase, a, b) in enumerate(self.phrases):
            self.cue(phrase, params, a, b, .272, .55+i*.016, .46, layer=2.55+i*.14)
        if finale > .25:
            self.card(self.end, params, .5, .413, .58, ease(41.1, 44.4, t), 1.24, .01)
        ctx.disable(gl.BLEND)
        self.halo_x[0].use()
        self.draw(self.bloom, {"stepSize": (3.5/self.width, 0.), "threshold": True},
                  {"image": self.scene[1]}, vertices=3)
        self.halo[0].use()
        self.draw(self.bloom, {"stepSize": (0., 3.5/self.height), "threshold": False},
                  {"image": self.halo_x[1]}, vertices=3)
        self.output[0].use()
        self.draw(self.finish, {}, {"bloom": self.halo[1], "scene": self.scene[1]}, vertices=3)
        return self.output[0].read(components=3, alignment=1)


def encode(output, width, height):
    video_filter = (
        "vflip,scale=out_color_matrix=bt709,format=yuv420p,"
        "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709"
    )
    return subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
        "-video_size", f"{width}x{height}", "-framerate", str(FPS), "-i", "-",
        "-vf", video_filter, "-filter_threads", "1",
        "-c:v", "libx264", "-threads", "1", "-preset", "veryfast", "-crf", "17",
        "-movflags", "+faststart", str(output),
    ], stdin=subprocess.PIPE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--range", type=int, nargs=2, metavar=("FIRST", "END"))
    selection.add_argument("--proof", action="store_true")
    args = parser.parse_args()
    if hashlib.sha256(args.audio.read_bytes()).hexdigest() != AUDIO_HASH:
        raise ValueError("Use the concert soloist recording from the Song 9 catalog")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    size = (960, 540) if args.proof else (1920, 1080)
    if args.proof:
        frames = [round(t*FPS) for t in CHECKS]
    else:
        first, end = args.range
        if not 0 <= first < end <= FRAME_COUNT:
            raise ValueError(f"Frame range must be within 0 to {FRAME_COUNT}")
        frames = range(first, end)
    energy = song_energy(args.audio)
    renderer = Renderer(*size)
    print(renderer.ctx.info["GL_RENDERER"], flush=True)
    start = time.monotonic()
    if args.proof:
        args.output.mkdir(parents=True, exist_ok=True)
        for frame in frames:
            raw = renderer.render(frame / FPS, energy[frame])
            image = Image.frombytes("RGB", size, raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            image.save(args.output / f"{frame:04d}.jpg", quality=94)
    else:
        partial = args.output.with_suffix(".partial.mp4")
        encoder = encode(partial, *size)
        try:
            with encoder.stdin as pipe:
                for frame in frames:
                    pipe.write(renderer.render(frame / FPS, energy[frame]))
                    if (frame - first) % 300 == 0:
                        print(f"Frame {frame}", flush=True)
            if encoder.wait():
                raise RuntimeError("FFmpeg failed during video encoding")
        except BaseException:
            encoder.terminate()
            encoder.wait()
            partial.unlink(missing_ok=True)
            raise
        partial.replace(args.output)
    print(f"Finished {len(frames)} frames in {time.monotonic()-start:.2f}s", flush=True)


if __name__ == "__main__":
    main()
