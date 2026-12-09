"""The exact visible chassis, horses and sovereign occlude lights behind the ceremonial team."""

from registered import passes, work, writer, original_time, song, proc, distance, stride
from state_carriage import StateChariot
from relief import Surface
import moderngl as gl
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import require_success


def render():
    c = gl.create_standalone_context(require=330)
    out = c.framebuffer([c.texture((1920, 1080), 3)], c.depth_renderbuffer((1920, 1080)))
    front = proc.king_base(0, 148.6)[2] - distance(148.6)
    carriage = StateChariot()
    carriage.carriage()
    surface = Surface(
        c,
        carriage,
        [[-4.4, 0, front + 5.45, 0.25], [5.9, 0, front + 20.7, 0.77], [-5.3, 0, front + 37, 0.1]],
    )
    del carriage
    enc = writer()
    a, b, _, _ = passes[-1]
    p = work / "grand" / "matte.wip.mp4"
    p.unlink(missing_ok=True)
    require_success(enc.startFilm(bytes(p), 1920, 1080), "startFilm")
    for n in range(a, b):
        t = original_time(n)
        cam = song.CAMERA.state(t)
        out.use()
        out.depth_mask = True
        out.clear(0, 0, 0, 1, depth=1)
        c.enable(gl.DEPTH_TEST)
        surface.draw(cam.proj() @ cam.view(), distance(t), stride(t), matte=1.0)
        require_success(enc.submitFilmFrame(out.glo), "submitFilmFrame")
    require_success(enc.endFilm(), "endFilm")
    p.rename(work / "grand" / "matte.mp4")


if __name__ == "__main__":
    render()
