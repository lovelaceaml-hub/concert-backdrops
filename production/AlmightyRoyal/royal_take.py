from registered import Registered, passes, work, writer
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import require_success


def render():
    r = Registered()
    enc = writer()
    a, b, _, _ = passes[-1]
    p = work / "grand" / "coronation.wip.mp4"
    p.unlink(missing_ok=True)
    require_success(enc.startFilm(bytes(p), 1920, 1080), "startFilm")
    for n in range(a, b):
        r.frame(len(passes) - 1, n)
        require_success(enc.submitFilmFrame(r.out.glo), "submitFilmFrame")
    require_success(enc.endFilm(), "endFilm")
    p.rename(work / "grand" / "coronation.mp4")


if __name__ == "__main__":
    render()
