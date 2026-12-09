"""Render the original six Earth/coda passages with just their expression draws muted."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success


here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "FirstLight"))
import render

work = Path("/private/tmp/s10-locked")
ranges = [(4777, 5024), (6721, 6980), (8900, 9238), (10376, 10646), (11869, 12143), (12143, 13620)]


class Muted:
    def render(self, *args, **kwargs):
        pass


class GPUOutput:
    def __init__(self, target):
        self.target = target

    def use(self):
        self.target.use()

    def read(self, **kwargs):
        pass


def render_clean():
    f = render.Film(1920, 1080)
    f.symbols = Muted()
    f.cards.hearts = Muted()
    target = f.out
    f.out = GPUOutput(target)
    lib = native_library()

    for a, b in ranges:
        path = work / f"clean-{a}.mp4"
        if path.is_file():
            continue
        tmp = work / f"{a}-writing.mp4"
        tmp.unlink(missing_ok=True)
        require_success(lib.startFilm(bytes(tmp), 1920, 1080), "startFilm")
        for n in range(a, b):
            f.frame(n / 60)
            require_success(lib.submitFilmFrame(target.glo), "submitFilmFrame")
        require_success(lib.endFilm(), "endFilm")
        tmp.rename(path)
        print(a, b, flush=True)


if __name__ == "__main__":
    render_clean()
