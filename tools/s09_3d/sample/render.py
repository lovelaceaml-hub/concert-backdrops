"""Render Song 9’s orbital review samples with the approved piano recording.

Dependencies are ModernGL with EGL, NumPy, SciPy, Pillow and FFmpeg.
Use the Song 9 Music Sync JSON and Piano analysis NPZ from Status/Sync.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import time

import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter1d

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
START = 162.66
DEFAULT_DURATION = 30
FPS = 60
TURN = 172.66 - START
WIDE = 182.36 - START
CLIMAX = 186.82 - START
CROSSING = 193.50 - START
DAYLIGHT = 206.22 - START
CHORUS = 220.28 - START
CONCESSION = 231.26 - START
REVEAL = 241.58 - START
FINAL_PEAK = 242.84 - START
SHORT_CHECKS = (0, 5, 10, 15, 20, 25, 29)
LONG_CHECKS = (0, 5, 10, 15, 20, 25, 29, 34, 42, 49, 56, 62, 70, 77, 81, 89)


def sample_name(duration):
    version = 4 if duration == DEFAULT_DURATION else 5
    return f"Song 09 - Let's Save the World - {duration}-second sample v{version}.mp4"


QUAD = """#version 330
out vec2 uv;
void main(){
    uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(uv*2.0-1.0,0,1);
}
"""


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", required=True, type=Path)
    parser.add_argument("--sync", required=True, type=Path)
    parser.add_argument("--react", required=True, type=Path)
    parser.add_argument(
        "--seconds", type=int, choices=(30, 90), default=DEFAULT_DURATION
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Directory for the sample and review frames",
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Render only low-resolution review frames",
    )
    return parser.parse_args()


def music(args):
    sync = json.loads(args.sync.read_text())
    if hashlib.sha256(args.audio.read_bytes()).hexdigest() != sync["source"]["sha256"]:
        raise ValueError("The recording does not match the Music Sync source")
    cuts = (TURN, WIDE, CLIMAX)
    if args.seconds > DEFAULT_DURATION:
        cuts = (TURN, WIDE, CROSSING, DAYLIGHT, CHORUS, CONCESSION, REVEAL, FINAL_PEAK)
    for cue in cuts:
        if min(abs(START + cue - beat) for beat in sync["downbeats"]) > 1 / FPS:
            raise ValueError(f"Scene cue {cue:.3f} is not on a Music Sync downbeat")
    frames = np.arange(args.seconds * FPS) / FPS + START
    with np.load(args.react) as react:
        rate = float(react["rate"])

        def envelope(key, sigma):
            data = react[key]
            clip = np.interp(frames, np.arange(len(data)) / rate, data)
            return np.clip(
                gaussian_filter1d(clip, sigma) / max(1e-6, np.percentile(clip, 95)),
                0,
                1,
            )

        energy = envelope("env_piano", 11)
        accent = np.zeros(len(frames))
        times = react["hit_t_piano"]
        strength = react["hit_s_piano"]
        eligible = (START <= times) & (times < START + args.seconds)
        maximum = np.percentile(strength[eligible], 90)
        for instant, weight in zip(times[eligible], strength[eligible]):
            index = round((instant - START) * FPS)
            length = min(14, len(accent) - index)
            if length > 0:
                fade = np.exp(-np.arange(length) / 5) * min(1, weight / maximum)
                accent[index : index + length] = np.maximum(
                    accent[index : index + length], fade
                )
    return energy, accent


def ease(v):
    v = min(1, max(0, v))
    return v * v * (3 - 2 * v)


def unit(v):
    return v / np.linalg.norm(v)


def orbital_position(azimuth, radius, height):
    return np.array([math.sin(azimuth) * radius, -math.cos(azimuth) * radius, height])


def tangent_heading(eye, angle):
    inward = unit(-eye)
    east = unit(np.cross(inward, [0, 0, 1]))
    north = unit(np.cross(east, inward))
    return inward * math.cos(angle) + north * math.sin(angle)


def camera(t, duration):
    if t < TURN:
        a = ease(t / TURN)
        eye = np.array([-0.42 + 0.18 * a, -1.85 + 0.47 * a, 0.47 - 0.19 * a])
        direction = np.array([0.15 + 0.03 * a, 0.93 - 0.26 * a, 0.25 + 0.45 * a])
        shift = (0.52, 0.46)
        lens = 0.94
        roll = -0.16 + 0.15 * a
        shot = 0
    elif t < WIDE:
        a = ease((t - TURN) / (WIDE - TURN))
        eye = np.array([-0.38 + 0.32 * a, -1.36 - 0.33 * a, 0.025 + 0.22 * a])
        direction = np.array([0.13 - 0.038 * a, 0.677 + 0.17 * a, 0.735 - 0.20 * a])
        shift = (0.55, 0.54)
        lens = 0.99
        roll = -0.17 + 0.22 * a
        shot = 1
    elif duration == DEFAULT_DURATION or t < CROSSING:
        end = duration if duration == DEFAULT_DURATION else CROSSING
        a = ease((t - WIDE) / (end - WIDE))
        eye = orbital_position(-0.35 + 0.60 * a, 4.77, 1.43 - 0.39 * a)
        direction = -eye
        shift = (0.607, 0.456)
        lens = 0.81 + 0.05 * a
        roll = -0.11 + 0.15 * a
        shot = 2
    elif t < DAYLIGHT:
        a = ease((t - CROSSING) / (DAYLIGHT - CROSSING))
        eye = orbital_position(-0.29 + 0.43 * a, 1.97 - 0.26 * a, 0.16 + 0.16 * a)
        direction = tangent_heading(eye, 0.57 + 0.055 * a)
        shift = (0.505, 0.50)
        lens = 0.88
        roll = 0.23 - 0.32 * a
        shot = 3
    elif t < CHORUS:
        a = ease((t - DAYLIGHT) / (CHORUS - DAYLIGHT))
        eye = orbital_position(0.26 + 0.61 * a, 2.41 + 0.11 * a, 0.94 - 0.27 * a)
        direction = tangent_heading(eye, 0.12 - 0.24 * a)
        shift = (0.41 + 0.13 * a, 0.47)
        lens = 0.82 + 0.08 * a
        roll = -0.20 + 0.26 * a
        shot = 3
    elif t < CONCESSION:
        a = ease((t - CHORUS) / (CONCESSION - CHORUS))
        eye = orbital_position(0.94 + 0.38 * a, 4.24 + 0.41 * a, 0.77 - 0.29 * a)
        direction = -eye
        shift = (0.51 + 0.075 * a, 0.495)
        lens = 0.74 + 0.10 * a
        roll = 0.13 - 0.15 * a
        shot = 2
    elif t < REVEAL:
        a = ease((t - CONCESSION) / (REVEAL - CONCESSION))
        eye = orbital_position(0.16 - 0.43 * a, 3.79 + 0.67 * a, 0.92 + 0.16 * a)
        direction = -eye
        shift = (0.659 - 0.040 * a, 0.47)
        lens = 0.73 + 0.06 * a
        roll = -0.19 + 0.17 * a
        shot = 2
    else:
        a = ease((t - REVEAL) / (duration - REVEAL))
        eye = orbital_position(-0.25 + 0.53 * a, 4.75 + 0.34 * a, 1.13 - 0.29 * a)
        direction = -eye
        shift = (0.607, 0.456)
        lens = 0.81 + 0.03 * a
        roll = -0.05 + 0.09 * a
        shot = 2
    forward = unit(direction)
    right = unit(np.cross(forward, [0, 0, 1]))
    up = unit(np.cross(right, forward))
    return dict(
        eye=tuple(eye),
        forward=tuple(forward),
        right=tuple(right * math.cos(roll) + up * math.sin(roll)),
        up=tuple(up * math.cos(roll) - right * math.sin(roll)),
        shift=shift,
        lens=lens,
        shot=shot,
    )


def text_image(lines, font, size, dimensions, y=None):
    im = Image.new("L", dimensions)
    face = ImageFont.truetype(str(font), size)
    draw = ImageDraw.Draw(im)
    cx, cy = dimensions[0] / 2, dimensions[1] / 2 if y is None else y
    for i, line in enumerate(lines):
        yy = cy + (i - (len(lines) - 1) / 2) * size * 1.21
        draw.text((cx, yy), line, font=face, anchor="mm", fill=255)
    return Image.merge(
        "RGB", (im, im.filter(ImageFilter.GaussianBlur(size * 0.086)), im)
    )


def strips(bands, steps, across):
    vertices = []
    for band in range(bands):
        for i in range(steps):
            for j in range(across):
                a, b = i / steps, (i + 1) / steps
                c, d = j / across, (j + 1) / across
                vertices.extend(
                    [
                        (a, c, band),
                        (b, c, band),
                        (a, d, band),
                        (a, d, band),
                        (b, c, band),
                        (b, d, band),
                    ]
                )
    return np.asarray(vertices, dtype="f4")


class Renderer:
    def __init__(self, width, height, duration):
        self.duration = duration
        self.heart_peak = CLIMAX if duration == DEFAULT_DURATION else FINAL_PEAK
        self.width, self.height = width, height
        self.ctx = moderngl.create_standalone_context(backend="egl")
        self.common = "#version 330\n" + (HERE / "camera.glsl").read_text() + "\n"
        self.scene = self.target(width, height, "f2")
        self.halo_h = self.target(width // 4, height // 4, "f2")
        self.halo = self.target(width // 4, height // 4, "f2")
        self.output = self.target(width, height, "f1")
        self.earth = self.pass_("earth.glsl")
        self.glow = self.pass_("glow.glsl")
        self.finish = self.pass_("finish.glsl")
        self.curtain = self.pass_(
            "curtain.frag", "curtain.vert", strips(5, 200, 12), "strip", "3f"
        )
        self.heart = self.pass_(
            "heart.frag", "heart.vert", strips(3, 210, 8), "strip", "3f"
        )
        points = np.random.default_rng(904).random((7100, 4)).astype("f4")
        self.sparks = self.pass_("sparks.frag", "sparks.vert", points, "mote", "4f")
        self.bubble = self.pass_(
            "bubbles.frag",
            "bubbles.vert",
            np.asarray([(-1, -1), (1, -1), (-1, 1), (1, 1)], dtype="f4"),
            "corner",
            "2f",
        )

        title_strip = np.asarray(
            [(x, y) for x in np.linspace(-1, 1, 18) for y in (-1, 1)], dtype="f4"
        )
        self.type = self.pass_("text.frag", "text.vert", title_strip, "corner", "2f")
        self.type_cues = [
            ((0.50, 0.78, 0.52, 0.28), 2.68, 9.30),
            ((0.245, 0.657, 0.46, 0.269), 10.02, 19.35),
            ((0.194, 0.490, 0.394, 0.284), 22.6, 30.07),
        ]

        maps = ROOT / "assets/p3d/song09"
        self.maps = [
            self.texture(Image.open(maps / "2_no_clouds_4k.jpg").convert("RGB"), True),
            self.texture(Image.open(maps / "fair_clouds_4k.jpg").convert("L"), True),
        ]
        font = ROOT / "fonts"
        jost = font / "jost-latin-500-normal.ttf"
        italic = font / "cormorant-garamond-latin-600-italic.ttf"
        self.title_maps = [
            self.texture(text_image(["Inclusiveness"], jost, 108, (1024, 360))),
            self.texture(
                text_image(["It’s okay.", "I understand."], italic, 120, (1024, 462))
            ),
            self.texture(
                text_image(
                    ["Make room for someone’s mistakes.", "Everyone makes them."],
                    jost,
                    52,
                    (1024, 408),
                )
            ),
        ]
        if duration > DEFAULT_DURATION:
            self.type_cues.extend(
                [
                    ((0.235, 0.565, 0.43, 0.254), CONCESSION, 74.59),
                    ((0.218, 0.526, 0.43, 0.285), 74.65, 82.02),
                    ((0.197, 0.490, 0.38, 0.265), 82.08, 90.08),
                ]
            )
            self.title_maps.extend(
                [
                    self.texture(text_image(["Concession"], jost, 115, (1024, 360))),
                    self.texture(
                        text_image(["Please, after you."], italic, 112, (1024, 400))
                    ),
                    self.texture(
                        text_image(
                            ["Take a breath.", "Let someone go first."],
                            jost,
                            66,
                            (1024, 408),
                        )
                    ),
                ]
            )
        cjk = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
        self.bubble_maps = [
            self.texture(text_image([word], face, 33, (300, 100), 42))
            for word, face in (
                ("Está bien", jost),
                ("괜찮아요", cjk),
                ("Je comprends", jost),
                ("大丈夫だよ", cjk),
                ("Va tutto bene", jost),
            )
        ]

    def target(self, width, height, dtype):
        tex = self.ctx.texture((width, height), 4, dtype=dtype)
        tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        tex.repeat_x = tex.repeat_y = False
        return self.ctx.framebuffer(color_attachments=[tex]), tex

    def texture(self, im, wrap=False):
        tex = self.ctx.texture(im.size, len(im.getbands()), im.tobytes(), alignment=1)
        tex.build_mipmaps()
        tex.repeat_x, tex.repeat_y = wrap, False
        return tex

    def pass_(self, fragment, vertex=None, data=None, name=None, layout=None):
        vert = QUAD if vertex is None else self.common + (HERE / vertex).read_text()
        prog = self.ctx.program(
            vertex_shader=vert,
            fragment_shader=self.common + (HERE / fragment).read_text(),
        )
        if data is None:
            return prog, self.ctx.vertex_array(prog, [])
        return prog, self.ctx.vertex_array(
            prog, [(self.ctx.buffer(data.tobytes()), layout, name)]
        )

    @staticmethod
    def bind(program, uniforms, textures):
        for key, value in uniforms.items():
            if key in program:
                program[key].value = value
        for slot, (key, tex) in enumerate(textures.items()):
            tex.use(slot)
            program[key].value = slot

    def render(self, t, energy, attack):
        params = dict(
            camera(t, self.duration),
            heart_peak=self.heart_peak,
            sample_length=float(self.duration),
            res=(self.width, self.height),
            seconds=t,
            energy=float(energy),
            attack=float(attack),
        )
        self.scene[0].use()
        self.ctx.disable(moderngl.BLEND)
        prog, vao = self.earth
        self.bind(prog, params, dict(zip(("landmap", "cloudmap"), self.maps)))
        vao.render(vertices=3)
        self.ctx.enable(moderngl.BLEND | moderngl.PROGRAM_POINT_SIZE)
        self.ctx.blend_func = (moderngl.ONE, moderngl.ONE)
        if t > 5.7:
            prog, vao = self.curtain
            self.bind(prog, params, {})
            vao.render()
        show_ribbons = params["shot"] >= 2 or self.duration == DEFAULT_DURATION
        if t > 18.1 and show_ribbons:
            prog, vao = self.heart
            self.bind(prog, params, {})
            vao.render()
        if t > 8.9:
            prog, vao = self.sparks
            self.bind(prog, params, {})
            vao.render(mode=moderngl.POINTS)
        if t > 13.5:
            prog, vao = self.bubble
            for i, tex in enumerate(self.bubble_maps):
                self.bind(prog, dict(params, word_index=float(i)), {"letters": tex})
                vao.render(mode=moderngl.TRIANGLE_STRIP, vertices=4)
        prog, vao = self.type
        for tex, (layout, begin, end) in zip(self.title_maps, self.type_cues):
            if begin <= t < end:
                self.bind(
                    prog,
                    dict(params, layout_box=layout, begin=begin, end=end),
                    {"letters": tex},
                )
                vao.render(mode=moderngl.TRIANGLE_STRIP)
        self.ctx.disable(moderngl.BLEND)
        prog, vao = self.glow
        self.halo_h[0].use()
        self.bind(
            prog,
            dict(stepSize=(5 / self.width, 0.0), thresholded=True),
            {"image": self.scene[1]},
        )
        vao.render(vertices=3)
        self.halo[0].use()
        self.bind(
            prog,
            dict(stepSize=(0.0, 5 / self.height), thresholded=False),
            {"image": self.halo_h[1]},
        )
        vao.render(vertices=3)
        self.output[0].use()
        prog, vao = self.finish
        self.bind(prog, params, dict(scene=self.scene[1], glow=self.halo[1]))
        vao.render(vertices=3)
        return self.output[0].read(components=3, alignment=1)


def main():
    args = arguments()
    args.output.mkdir(parents=True, exist_ok=True)
    envelope = music(args)
    width, height = (800, 450) if args.preview else (1920, 1080)
    renderer = Renderer(width, height, args.seconds)
    checks = SHORT_CHECKS if args.seconds == DEFAULT_DURATION else LONG_CHECKS
    start = time.monotonic()
    encoder = None
    if not args.preview:
        encoder = subprocess.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pixel_format",
                "rgb24",
                "-video_size",
                f"{width}x{height}",
                "-framerate",
                str(FPS),
                "-i",
                "-",
                "-ss",
                str(START),
                "-i",
                str(args.audio),
                "-t",
                str(args.seconds),
                "-vf",
                "vflip",
                "-af",
                f"afade=t=in:d=0.24,afade=t=out:st={args.seconds - 0.73:.2f}:d=0.73",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-preset",
                "veryfast",
                "-crf",
                "19",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(args.output / sample_name(args.seconds)),
            ],
            stdin=subprocess.PIPE,
        )
    frames = [t * FPS for t in checks] if args.preview else range(args.seconds * FPS)
    try:
        for frame in frames:
            t = frame / FPS
            raw = renderer.render(t, *(track[frame] for track in envelope))
            if encoder:
                encoder.stdin.write(raw)
            if args.preview or (frame % FPS == 0 and int(t) in checks):
                photo = Image.frombytes("RGB", (width, height), raw).transpose(
                    Image.Transpose.FLIP_TOP_BOTTOM
                )
                photo.thumbnail((1280, 720), Image.Resampling.LANCZOS)
                photo.save(
                    args.output / f"frame-{t:04.1f}.jpg", quality=91, optimize=True
                )
                print(f"{t:g} seconds rendered", flush=True)
    finally:
        if encoder:
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("FFmpeg failed to encode the sample")
    print(f"Rendered in {time.monotonic()-start:.1f} seconds.", flush=True)


if __name__ == "__main__":
    main()
