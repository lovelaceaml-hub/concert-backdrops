"""Exercise both native writer entry points with a real OpenGL framebuffer on macOS."""

from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

import moderngl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "production"))
from concert_runtime import native_library

W, H = 128, 72
GL_TRIANGLES, GL_ONE, GL_ZERO = 4, 1, 0
GL_DEPTH_TEST, GL_BLEND = 0x0B71, 0x0BE2
UNKNOWN_OP, MALFORMED, GL_ERROR = -5, -6, -8

VERTEX = """
#version 330
uniform mat4 transform;
uniform vec2 offset;
in vec2 in_pos;
out vec2 uv;
void main() {
    uv = in_pos * 0.5 + 0.5;
    gl_Position = transform * vec4(in_pos + offset, 0.0, 1.0);
}
"""
FRAGMENT = """
#version 330
uniform sampler2D tex;
uniform vec4 tint;
uniform float gain;
uniform vec3 bias;
in vec2 uv;
out vec4 color;
void main() {
    color = vec4(texture(tex, uv).rgb * tint.rgb * gain + bias, tint.a);
}
"""
IDENTITY = (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)


def cmd(op, a=0, b=0, d=0, payload=b""):
    return struct.pack("=4i", op, a, b, d) + payload


def floats(*values):
    return struct.pack(f"={len(values)}f", *values)


def decode(path):
    """Average each frame to one RGB pixel."""
    rgb = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-xerror", "-i", path, "-vf", "scale=1:1"]
        + ["-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    )
    return list(zip(rgb[::3], rgb[1::3], rgb[2::3]))


def expect_colors(path, expected):
    frames = decode(path)
    if len(frames) != len(expected):
        raise ValueError(f"{path.name}: {len(frames)} frames, expected {len(expected)}")
    for i, (pixel, channel) in enumerate(zip(frames, expected)):
        if any((v < 200) if c == channel else (v > 40) for c, v in enumerate(pixel)):
            raise ValueError(f"{path.name} frame {i}: unexpected color {pixel}")


class Scene:
    """A textured full-screen triangle whose color comes only from replayed uniforms."""

    def __init__(self, gl, target):
        self.target = target
        self.prog = gl.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        vbo = gl.buffer(floats(-1, -1, 3, -1, -1, 3))
        self.vao = gl.vertex_array(self.prog, [(vbo, "2f", "in_pos")])
        self.tex = gl.texture((2, 2), 3, b"\xff" * 12)
        self.loc = {name: self.prog[name].location for name in self.prog}

    def setup(self):
        return cmd(3, self.tex.glo)

    def frame(self, tint, gain, bias):
        return b"".join(self.frame_commands(tint, gain, bias))

    def frame_commands(self, tint, gain, bias):
        """One frame as separate commands; the last three are mat4, draw and frame."""
        p, loc = self.prog.glo, self.loc
        return [
            cmd(1, self.target.glo, W, H),
            cmd(4, 1),
            cmd(5),
            cmd(6, GL_DEPTH_TEST, 0),
            cmd(6, GL_BLEND, 1),
            cmd(7, GL_ONE, GL_ZERO),
            cmd(2, self.tex.glo, 1),
            cmd(10, p, loc["tex"], 1),
            cmd(11, p, loc["gain"], 0, floats(gain)),
            cmd(12, p, loc["offset"], 0, floats(0, 0)),
            cmd(13, p, loc["bias"], 0, floats(*bias)),
            cmd(14, p, loc["tint"], 0, floats(*tint, 1)),
            cmd(15, p, loc["transform"], 0, floats(*IDENTITY)),
            self.draw(3),
            cmd(9),
        ]

    def draw(self, count):
        return cmd(8, self.vao.glo, GL_TRIANGLES, self.prog.glo, struct.pack("=i", count))


def smoke(directory):
    gl = moderngl.create_standalone_context(require=330)
    target = gl.simple_framebuffer((W, H))
    target.use()
    target.clear(1, 0, 0)
    writer = native_library()
    direct = directory / "direct.mp4"
    if writer.startFilm(bytes(direct), W, H):
        raise RuntimeError("Could not open test movie")
    for _ in range(12):
        if writer.submitFilmFrame(target.glo):
            raise RuntimeError("Could not submit framebuffer")
    if writer.endFilm():
        raise RuntimeError("Could not finalize movie")
    expect_colors(direct, [0] * 12)

    # Green needs gain and transform to apply; blue comes only from the bias uniform.
    scene = Scene(gl, target)
    green = scene.frame((0, 0.5, 0), 2.0, (0, 0, 0))
    blue = scene.frame((0, 0, 0), 1.0, (0, 0, 1))
    good = scene.setup() + green * 6 + blue * 6

    # Interrupted writes: a frame cut inside the mat4 payload, the draw count, or a header.
    parts = scene.frame_commands((0, 0.5, 0), 2.0, (0, 0, 0))
    cut_matrix = scene.setup() + b"".join(parts[:-3]) + parts[-3][:40]
    cut_draw = scene.setup() + green + scene.draw(3)[:18]
    started = scene.setup() + green * 2
    track = directory / "track.bin"
    replay = directory / "replay.mp4"
    invalid = {
        "empty track": (b"", MALFORMED),
        "truncated header": (good[:-6], MALFORMED),
        "truncated uniform payload": (cut_matrix, MALFORMED),
        "truncated draw count": (cut_draw, MALFORMED),
        "unknown op": (good + cmd(99), UNKNOWN_OP),
        "negative draw count": (scene.setup() + scene.draw(-1) + cmd(9), MALFORMED),
        "no frames": (scene.setup(), MALFORMED),
        # Structurally valid, so the movie opens; GL rejects the enum mid-replay.
        "GL error after frames": (started + cmd(6, 0x1234, 1) + cmd(9), GL_ERROR),
    }
    for name, (data, code) in invalid.items():
        track.write_bytes(data)
        result = writer.playShot(bytes(track), bytes(replay), W, H, target.glo)
        if result != code:
            raise RuntimeError(f"{name}: playShot returned {result}, expected {code}")
        if replay.exists():
            raise RuntimeError(f"{name}: failed replay left {replay.name} behind")

    track.write_bytes(good)
    result = writer.playShot(bytes(track), bytes(replay), W, H, target.glo)
    if result:
        raise RuntimeError(f"Retry after invalid tracks failed with {result}")
    expect_colors(replay, [1] * 6 + [2] * 6)
    print(
        f"Direct: 12 red frames. Replay: rejected {len(invalid)} invalid tracks, "
        "then encoded 6 green and 6 blue uniform-driven frames."
    )


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        smoke(Path(directory))
