"""A stand-in ModernGL film for testing the kit on GitHub: no song, no music, nothing from any concert film.

Same contract as a song's ModernGL renderer (Song 9's tools/s09_puzzle/render.py):

    python3 tools/kit/test/p3d_fixture.py --range FIRST END --output part.mp4 [--audio FILE] [--size 1920x1080]

renders frames FIRST to END-1 of a 60 fps test scene (slowly turning coloured rings, drawn by a fragment shader on
the headless EGL context, the same path a real ModernGL film takes) and writes them to an H.264 file. It exists so
the GitHub test (.github/workflows/kit-test.yml) exercises the ModernGL engine without rendering a song there:
each song renders only on its own machines.
"""
import argparse
import subprocess
import sys

import moderngl
import numpy as np

FRAG = """
#version 330
uniform float t;
uniform vec2 res;
out vec4 col;
void main() {
    vec2 p = (gl_FragCoord.xy - 0.5 * res) / res.y;
    float a = atan(p.y, p.x) + 0.15 * t;
    float r = length(p);
    float ring = 0.5 + 0.5 * sin(40.0 * r - 2.0 * t + 3.0 * sin(a * 3.0));
    vec3 c = 0.5 + 0.5 * cos(vec3(0.0, 2.1, 4.2) + a + 0.3 * t);
    col = vec4(c * ring * smoothstep(0.75, 0.1, r), 1.0);
}
"""
VERT = """
#version 330
in vec2 v;
void main() { gl_Position = vec4(v, 0.0, 1.0); }
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--range", nargs=2, type=int, required=True, metavar=("FIRST", "END"))
    ap.add_argument("--output", required=True)
    ap.add_argument("--audio", default="")      # accepted for the same contract; the test scene has no music
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--fps", type=int, default=60)
    a = ap.parse_args()
    w, h = map(int, a.size.split("x"))
    first, end = a.range
    # headless EGL on Linux (as the songs render in the cloud); a Mac has no EGL and uses its own OpenGL
    ctx = moderngl.create_standalone_context(**({"backend": "egl"} if sys.platform.startswith("linux") else {}))
    prog = ctx.program(vertex_shader=VERT, fragment_shader=FRAG)
    quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
    vao = ctx.vertex_array(prog, [(quad, "2f", "v")])
    fbo = ctx.simple_framebuffer((w, h), components=3)
    fbo.use()
    prog["res"].value = (w, h)
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(a.fps),
         "-i", "-", "-vf", "vflip", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
         a.output], stdin=subprocess.PIPE)
    for f in range(first, end):
        prog["t"].value = f / a.fps
        vao.render(moderngl.TRIANGLE_STRIP)
        enc.stdin.write(fbo.read(components=3))
    enc.stdin.close()
    if enc.wait() != 0:
        raise SystemExit("ffmpeg could not write the test part")


if __name__ == "__main__":
    main()
