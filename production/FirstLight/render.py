"""Render the FirstLight edition and its proof frames."""

from first_light_scene import (
    BLIT as BLIT,
    SURFACE as SURFACE,
    Film as Film,
    render_reels,
    sphere as sphere,
    view_matrix as view_matrix,
)
from reel_paths import FIRST_LIGHT_WORK, work_dir

work = work_dir(FIRST_LIGHT_WORK)
work.mkdir(parents=True, exist_ok=True)


def main():
    render_reels(Film, work)


if __name__ == "__main__":
    main()
