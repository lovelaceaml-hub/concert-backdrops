"""Two short performance responses in the recurring US award passages."""

from pathlib import Path
import sys
import numpy as np

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import require_success

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "FirstLightCrescendo"))
import scene_render as stage
import spectrum


def render():
    dest = Path("/private/tmp/s10-home/spectrum")
    parts = [
        (4843, 5006, 5498, 247.70, [4.1, 4.4, 34.0], [-0.8, 4.0, 32.5], [0.0, 2.6, 11.0], 49.0),
        (6936, 7127, 7494, 248.15, [-22.0, 4.6, 21.0], [-16.0, 3.1, 23.0], [-1.0, 2.3, 10.0], 49.0),
    ]
    for a, b, cast_id, source, start, finish, aim, lens in parts:
        path = dest / f"stage-{a}.mp4"
        if path.exists():
            continue
        stage.performers.sections[a] = stage.performers.sections[cast_id]

        def viewpoint(kind, u, cue):
            q = 0.18 * u + 0.82 * stage.ease(u)
            return stage.mix(start, finish, q), np.asarray(aim) + [1.35 * q, 0.0, 0.0], lens

        stage.camera = viewpoint
        partial = path.with_suffix(".partial.mp4")
        partial.unlink(missing_ok=True)
        require_success(stage.cast.encoder.startFilm(bytes(partial), stage.W, stage.H), "startFilm")
        right = None
        for n in range(a, b):
            j = n - a
            if j % 4 == 0:
                t = source + j / 60
                left = right if right is not None else stage.performers.pose(t, a)
                right = stage.performers.pose(t + 4 / 60, a)
                count = stage.cast.upload(left, right)
                lead = stage.performers.lead_points(left, right)
            body, edge = spectrum.palette(n / 60)
            stage.setu(stage.sky, bandColor=body, rimColor=edge, stageColor=1.0)
            stage.draw(n, a, "hall", b, count, (j % 4) / 4, lead)
            require_success(stage.cast.encoder.submitFilmFrame(stage.out.glo), "submitFilmFrame")
        require_success(stage.cast.encoder.endFilm(), "endFilm")
        partial.replace(path)
        print(path.name, b - a, flush=True)


if __name__ == "__main__":
    render()
