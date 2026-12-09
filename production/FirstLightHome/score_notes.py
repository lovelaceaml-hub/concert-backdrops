"""Score-onset notes, drawn as constellations along the choir and orchestra's ribbons."""

import numpy as np
from pathlib import Path


def make(stage, starts):
    path = Path(__file__).parent
    pr = stage.c.program(
        vertex_shader=(path / "score_notes.vert").read_text(),
        fragment_shader=(path.parent / "FirstLightConstellations/star.frag").read_text(),
    )
    rng = np.random.default_rng(8294)

    def brush(p):
        p = np.asarray(p)
        return np.c_[p, np.ones(len(p))]

    a = np.linspace(0, 2 * np.pi, 92)
    head = brush(np.c_[0.19 * np.cos(a) + 0.082 * np.sin(a), 0.105 * np.sin(a) + 0.052 * np.cos(a)])
    inner = head.copy()
    inner[:, :2] *= 0.67
    t = np.linspace(0, 1, 62)
    stem = brush(np.c_[0.177 + 0.019 * t, 0.035 + 0.85 * t])
    flag = brush(
        np.c_[
            0.195 + 0.35 * np.sin(np.pi * t * 0.92), 0.885 - 0.39 * t - 0.10 * np.sin(2 * np.pi * t)
        ]
    )
    single = np.vstack([head, inner, stem, flag])
    plain = np.vstack([head, inner, stem])
    colors = np.array(
        [
            [0.34, 1.15, 1.75],
            [1.6, 0.37, 0.86],
            [1.4, 0.99, 0.32],
            [0.53, 0.42, 1.7],
            [0.40, 1.36, 0.83],
        ]
    )
    shots = {}
    for a, b in starts.items():
        hits = stage.score_light.hits
        hits = hits[(hits >= a - 650) & (hits <= b)]
        event = []
        for j, hit in enumerate(hits):
            pitch = int(
                np.argmax([stage.music.low[hit], stage.music.voice[hit], stage.music.shimmer[hit]])
            )
            seed = rng.random(3)
            glyph = single if j % 3 else plain
            # A long comet wake for every note. Its particles sample earlier positions on
            # that note's own curve, so the wake describes the performed phrase.
            delay = np.sort(rng.uniform(0.0, 1.0, 460))
            wake = np.c_[
                rng.normal(0.0, 0.021 + 0.11 * delay), rng.normal(0.0, 0.012 + 0.060 * delay), delay
            ]
            glyph = np.vstack([np.c_[glyph[:, :2], np.zeros(len(glyph))], wake])
            event.append(
                np.c_[
                    glyph,
                    np.tile([hit / 60, pitch, seed[0], seed[1]], (len(glyph), 1)),
                    np.tile(colors[(j + pitch) % 5], (len(glyph), 1)),
                    rng.random(len(glyph)),
                ]
            )
        arr = np.concatenate(event).astype("f4")
        shots[a] = stage.c.vertex_array(
            pr, [(stage.c.buffer(arr.tobytes()), "3f 4f 3f f", "mark", "event", "tint", "seed")]
        )

    def draw(n, a, vp):
        stage.setu(pr, vp=vp, t=n / 60)
        shots[a].render(stage.gl.POINTS)

    return draw
