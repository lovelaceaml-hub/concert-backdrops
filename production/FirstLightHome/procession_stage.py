"""Illuminate the scored ensemble from actual singer and instrument positions."""

from pathlib import Path
import sys
import numpy as np
import procession, spectrum

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import require_success

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "FirstLightCrescendo"))
import scene_render as stage
from scene_render import cast, performers as people

# First and last eye, look point, lens and live fraction of the original cast.
SHOTS = {
    2947: (3187, 26.55, 0.46, 0, [-8.0, 4.3, 41.0], [2.0, 5.8, 38.0], [0.0, 2.6, 10.0], 47.0),
    3387: (3476, 30.2, 0.65, 0, [14.0, 4.8, 36.0], [11.0, 4.4, 35.0], [1.0, 2.5, 11.0], 49.0),
    4283: (4503, 246.5, 0.83, 0, [-13.0, 4.2, 38.0], [-5.0, 5.3, 37.0], [0.0, 2.0, 9.0], 47.0),
    4843: (5006, 247.7, 0.83, 2, [3.0, 4.0, 36.0], [-2.0, 4.9, 35.0], [0.0, 2.8, 9.0], 49.0),
    5498: (5661, 249.2, 1.0, 2, [-16.0, 6.6, 43.0], [-8.0, 5.9, 41.0], [0.0, 2.8, 8.0], 53.0),
    6936: (7127, 248.15, 1.0, 2, [-28.0, 5.8, 33.0], [-18.0, 4.9, 34.0], [0.0, 3.1, 7.0], 53.0),
    7941: (8118, 247.8, 1.0, 4, [12.0, 9.0, 60.0], [1.0, 8.0, 56.0], [0.0, 3.4, 6.0], 57.0),
    9882: (10150, 27.2, 1.0, 4, [-16.0, 10.0, 68.0], [2.0, 8.7, 65.0], [0.0, 3.5, 4.0], 57.0),
    10802: (10995, 248.4, 1.0, 6, [-14.0, 11.0, 74.0], [4.0, 13.0, 77.0], [0.0, 4.4, 2.0], 61.0),
}


def ranks(a):
    out = old_ranks(a)
    for side in (-1, 1) if people.sections[a][1] >= 6 else ():
        m = np.eye(4)
        m[:3, :3] = stage.performers.yaw(-side * 0.81) * 0.79
        m[:3, 3] = [side * 54.0, 7.8, -27.0]
        out.append(m)
    return out


old_ranks = people.stage_matrices


def install():
    people.stage_matrices = ranks
    palette = np.array(
        [
            [0.56, 0.11, 1.8],
            [0.04, 1.2, 1.35],
            [1.5, 0.23, 0.53],
            [1.5, 0.85, 0.12],
            [0.20, 1.35, 0.60],
            [0.13, 0.45, 1.85],
            [1.6, 0.52, 0.14],
            [0.76, 0.43, 1.85],
        ]
    )
    pr = stage.c.program(
        vertex_shader=(
            here / ("ribbon_light.vert" if stage.cards.radiant else "music_light.vert")
        ).read_text(),
        fragment_shader=(here.parent / "FirstLightConstellations/star.frag").read_text(),
    )
    source = np.vstack(
        [
            cast.stage.CHOIR_ALL - people.origin + [0, 1.54, 0],
            cast.stage.ORCH_P - people.origin + [0, 1.05, 0],
        ]
    )
    dye = np.r_[(np.arange(len(cast.stage.CHOIR_ALL)) // 9) % 4, cast.stage.ORCH_SEC % 4 + 4]
    groups = ("choir", "orchestra")
    all_ranks = np.r_[people.ranks[groups[0]][1], people.ranks[groups[1]][1]]
    clouds = {}
    for frac in {x[2] for x in SHOTS.values()}:
        rng = np.random.default_rng(151)
        at = np.where(all_ranks < frac)[0].repeat(90 if stage.cards.radiant else 38)
        data = np.c_[
            source[at] + rng.normal(0, 0.078, (len(at), 3)),
            palette[dye[at]],
            rng.random((len(at), 4)),
        ].astype("f4")
        clouds[frac] = stage.c.vertex_array(
            pr, [(stage.c.buffer(data.tobytes()), "3f 3f 4f", "source", "dyecolor", "seed")]
        )
    if stage.cards.radiant:
        from score_notes import make

        phrasing = make(stage, {a: v[0] for a, v in SHOTS.items()})

    def draw(n, a, vp, placements):
        stage.setu(
            pr,
            t=n / 60,
            strength=0.77 + 0.35 * n / 11420,
            voice=float(stage.music.voice[n]),
            air=float(stage.music.shimmer[n]),
            loud=float(stage.music.low[n]),
            **stage.score_light.cues(n),
        )
        if stage.cards.radiant:
            phrasing(n, a, vp)
        for m in placements:
            stage.setu(pr, vp=vp @ m)
            clouds[people.sections[a][0]].render(stage.gl.POINTS)

    stage.ensemble_lights = draw
    for j, (a, b) in {2: (49.12, 53.10), 6: (164.72, 169.12)}.items():
        stage.captions[j] = (a, b, *stage.captions[j][2:])
    procession.signature_assets(stage.cards, stage.c, cast.root, stage.text_layer)
    if stage.cards.radiant:
        from radiant_titles import story_assets, place

        story_assets(stage.cards, cast.root, stage.captions, "stage")

        def large_titles(t):
            stage.c.enable(stage.gl.BLEND)
            stage.c.blend_func = (stage.gl.SRC_ALPHA, stage.gl.ONE_MINUS_SRC_ALPHA)
            stage.cards.show("logo", (-0.9, -0.85), 0.11, 0.98)
            procession.signature(stage.cards, t)
            for j, (a, b, _, __) in enumerate(stage.captions):
                if a < t < b:
                    place(
                        stage.cards,
                        ("stage", j),
                        69,
                        844,
                        stage.ease((t - a) / 0.36) * stage.ease((b - t) / 0.44),
                    )

        stage.titles = large_titles
        return
    titles = stage.titles

    def sign(t):
        titles(t)
        procession.signature(stage.cards, t)

    stage.titles = sign


def render():
    install()
    for a, (b, source, frac, wings, start, end, target, lens) in SHOTS.items():
        if a in (4283, 7941):
            continue
        dest = (
            procession.WORK
            / ("score-trails" if stage.cards.radiant else "chorus")
            / f"ensemble-{a}.mp4"
        )
        dest.parent.mkdir(exist_ok=True)
        if dest.exists():
            continue
        people.sections[a] = frac, wings
        stage.camera = lambda kind, u, cue: (
            stage.mix(start, end, 0.22 * u + 0.78 * stage.ease(u)),
            np.array(target),
            lens,
        )
        draft = dest.with_suffix(".partial.mp4")
        draft.unlink(missing_ok=True)
        require_success(cast.encoder.startFilm(bytes(draft), 1920, 1080), "startFilm")
        right = None
        for n in range(a, b):
            j = n - a
            if j % 4 == 0:
                t = source + j / 60
                left = right if right is not None else people.pose(t, a)
                right = people.pose(t + 4 / 60, a)
                count = cast.upload(left, right)
                lead = people.lead_points(left, right)
            body, edge = spectrum.palette(n / 60)
            stage.setu(stage.sky, bandColor=body, rimColor=edge, stageColor=1.0)
            stage.draw(n, a, "hall", b, count, (j % 4) / 4, lead)
            require_success(cast.encoder.submitFilmFrame(stage.out.glo), "submitFilmFrame")
        require_success(cast.encoder.endFilm(), "endFilm")
        draft.replace(dest)
        print(a, b, flush=True)


if __name__ == "__main__":
    render()
