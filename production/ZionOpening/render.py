"""Render the ZionOpening edition and its proof frames."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "FirstLight"))
from first_light_scene import Film as LandscapeFilm, render_reels
from reel_paths import ZION_OPENING_WORK, work_dir
from stage import Stage


class Film(LandscapeFilm):
    def __init__(self, width, height):
        super().__init__(width, height, stage_factory=Stage)

    def frame(self, t):
        staged = self.stage.frame(t)
        if staged is not None:
            return staged
        return super().frame(t)


work = work_dir(ZION_OPENING_WORK)
work.mkdir(parents=True, exist_ok=True)


def main():
    render_reels(Film, work)


if __name__ == "__main__":
    main()
