"""Moving prologue and early arrivals using the Procession galaxy and starlight city."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import ENGINE, native_library, require_success

import os
import numpy as np
import moderngl as gl
from scipy.interpolate import PchipInterpolator

here = Path(__file__).resolve().parent
prod = here.parent
root = Path(
    os.environ.get(
        "CONCERT_BACKDROPS_ROOT", prod.parent if (prod.parent / "engine").is_dir() else ENGINE
    )
).expanduser()
sys.path[:0] = [
    str(root / "engine"),
    str(prod / "FirstLight"),
    str(prod / "FirstLightCrescendo"),
    str(prod / "FirstLightJerusalem"),
]
from p3d import brand
from card import Cards
from skyline import metropolis
from primary import primary
from procession import OPENING, city_fan
from radiant_titles import story_assets, place

w = (
    Path(os.environ.get("FIRST_LIGHT_WORK", "/private/tmp/firstlight-return"))
    .expanduser()
    .resolve()
)


def unit(v):
    return v / np.linalg.norm(v)


def camera(eye, aim, fov, roll):
    fw = unit(aim - eye)
    rt = unit(np.cross(fw, [0, 1, 0]))
    up = np.cross(rt, fw)
    a = np.radians(roll)
    rt, up = rt * np.cos(a) + up * np.sin(a), up * np.cos(a) - rt * np.sin(a)
    view = np.eye(4)
    view[:3, :3] = [rt, up, -fw]
    view[:3, 3] = -view[:3, :3] @ eye
    lens = np.tan(np.radians(fov) / 2)
    m = np.diag([9 / (16 * lens), 1 / lens, -1.0002, 0.0])
    m[2, 3] = -0.10
    m[3, 2] = -1.0
    return fw, rt, up, lens, m @ view


def setu(p, **values):
    for k, v in values.items():
        if k not in p:
            continue
        if isinstance(v, np.ndarray) and v.ndim == 2:
            p[k].write(np.ascontiguousarray(v.T, "f4").tobytes())
        else:
            p[k].value = tuple(v) if isinstance(v, np.ndarray) else v


def curve(rows):
    return PchipInterpolator([r[0] for r in rows], [r[1:] for r in rows])


paths = {
    "opening": curve(
        [
            (0, 16, 3.1, 13, 2, 0, -0.6, 62, -10),
            (0.23, 11, 8, 17, 0, 0, 0, 61, -5),
            (0.48, 1, 18, 18, 0, 0, 0, 62, 4),
            (0.67, -9, 13, 15, -0.5, 0, 0, 59, 9),
            (0.85, -13, 4.5, 8, -6, 0, 2, 60, 5),
            (1, -10, 1.4, 1, -5, 0.3, -4, 58, -3),
        ]
    ),
    "arrival": curve(
        [
            (0, 1.22, 0.91, 3.5, 0, 0.19, -0.45, 57, -4),
            (0.55, 0.58, 0.48, 2.89, 0, 0.20, -0.50, 55, -1),
            (1, 0.18, 0.22, 2.45, 0, 0.22, -0.55, 52, 2),
        ]
    ),
    "river": curve(
        [
            (0, 0.11, 0.18, 2.34, 0.02, 0.18, 0.58, 57, 2),
            (0.55, 0.04, 0.15, 1.66, -0.03, 0.17, 0.18, 55, 0),
            (1, -0.11, 0.22, 1.11, 0.03, 0.32, -0.55, 57, -2),
        ]
    ),
}


def render():
    c = gl.create_standalone_context(require=330)
    quad = c.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], "f4").tobytes())
    vs = "#version 330\nin vec2 p;out vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0,1);}"

    def full(path):
        p = c.program(vertex_shader=vs, fragment_shader=path.read_text())
        return p, c.vertex_array(p, [(quad, "2f", "p")])

    sky, sq = full(prod / "FirstLightOverture/aurora.frag")
    lens, lq = full(here / "lens.frag")
    pr = c.program(
        vertex_shader=(here / "light.vert").read_text(),
        fragment_shader=(prod / "FirstLightConstellations/star.frag").read_text(),
    )

    def cloud(data):
        return c.vertex_array(
            pr, [(c.buffer(np.ascontiguousarray(data, "f4").tobytes()), "3f 4f", "pos", "seed")]
        )

    rng = np.random.default_rng(71010)
    deep = rng.normal(size=(7400, 3))
    deep /= np.linalg.norm(deep, axis=1)[:, None]
    bg = cloud(np.c_[deep * rng.uniform(120, 200, (len(deep), 1)), rng.random((len(deep), 4))])
    gal = cloud(primary(dict(time=12.0, radius=12.0, angle=0.0))[0])
    town = city_fan(metropolis())
    town[:, :3] *= 0.027
    city = cloud(town)
    tex = c.texture((1920, 1080), 3, dtype="f2")
    tex.repeat_x = tex.repeat_y = False
    tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
    scene = c.framebuffer([tex])
    out = c.framebuffer([c.texture((1920, 1080), 3)])
    cards = Cards(c, 1920, 1080, brand, root)
    story_assets(cards, root, OPENING, "history")
    w.mkdir(parents=True, exist_ok=True)
    enc = native_library()
    for kind, a, b in [("opening", 717, 1740), ("arrival", 9090, 9494), ("river", 10150, 10394)]:
        if (w / (kind + ".mp4")).exists():
            continue
        dst = w / (kind + ".partial.mp4")
        dst.unlink(missing_ok=True)
        require_success(enc.startFilm(bytes(dst), 1920, 1080), "startFilm")
        for n in range(a, b):
            u = (n - a) / (b - a - 1)
            t = n / 60
            v = paths[kind](u)
            eye = v[:3]
            fw, rt, up, ln, vp = camera(eye, v[3:6], *v[6:])
            cityshot = kind != "opening"
            scene.use()
            c.disable(gl.BLEND | gl.DEPTH_TEST)
            setu(
                sky,
                fw=fw,
                rt=rt,
                up=up,
                lens=ln,
                seconds=t,
                power=0.44,
                breath=0.15,
                wind=0.25,
                rise=0.10,
                finale=0.0,
            )
            sq.render(gl.TRIANGLE_STRIP)
            c.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
            c.blend_func = (gl.ONE, gl.ONE)
            setu(
                pr,
                vp=vp,
                t=t,
                eye=eye,
                px=1.0,
                level=1.15 if cityshot else 0.91,
                wake=-5.0,
                cityLight=0.0,
                energy=0.6,
                waveAge=3.0,
                coloring=1.0,
                bandColor=(0.13, 0.14, 0.64),
                rimColor=(0.08, 0.80, 1.03),
            )
            for vao, group, op in [
                (bg, 1, 0.68),
                (gal, 0, 0.14 if cityshot else 0.80),
                (city, 3, 0.96 if cityshot else 0.0),
            ]:
                if op:
                    setu(pr, group=float(group), visible=op)
                    vao.render(gl.POINTS)
            c.disable(gl.BLEND)
            tex.build_mipmaps()
            out.use()
            tex.use(0)
            clip = vp @ np.array([0, 0.23 if cityshot else 0.0, 0.0, 1.0])
            pt = tuple(clip[:2] / max(0.01, clip[3]) * 0.5 + 0.5)
            setu(
                lens,
                hdr=0,
                exposureControl=1.0,
                visibility=0.0,
                light=1.22 if cityshot else 1.0,
                beacon=pt,
                distanceToBeacon=float(np.linalg.norm(eye)),
                atCity=float(cityshot),
                beaconPower=0.68 if clip[3] > 0 else 0.0,
                glory=0.12 if cityshot else 0.0,
                t=t,
            )
            lq.render(gl.TRIANGLE_STRIP)
            c.enable(gl.BLEND)
            c.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
            cards.show("logo", (-0.855, 1.0 - 963 / 540), 0.185, min(1.0, (n - 716) / 24))
            if not cityshot:
                for j, (start, end, _, __) in enumerate(OPENING):
                    alpha = np.clip(min((t - start) / 0.32, (end - t) / 0.32), 0.0, 1.0)
                    if alpha:
                        place(cards, ("history", j), 55, 823, float(alpha))
            require_success(enc.submitFilmFrame(out.glo), "submitFilmFrame")
        require_success(enc.endFilm(), "endFilm")
        dst.replace(w / (kind + ".mp4"))
        print(kind, flush=True)


if __name__ == "__main__":
    render()
