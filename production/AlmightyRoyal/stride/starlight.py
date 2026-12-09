"""Bind the film's marching kings' particle material to the animated chariot teams."""

from pathlib import Path
import sys
import numpy as np
import moderngl as gl
from shot import (
    Car,
    Shot,
    QUAD,
    begin,
    end,
    original_time,
    render,
    song,
    proc,
    folder,
    buffer,
    setu,
)
from horse_walk import Gait
from p3d import shaders
from p3d.api import Scene, normalize
from p3d.world import World

work = Path("/private/tmp/s11-king-light")
prior = folder / "Almighty God - Chariot Motion Revision 1080p60.mp4"


def kings_material():
    # Stop at the native layer's registration. Later layers load unrelated scenery.
    class Found(Exception):
        pass

    class Capture(Scene):
        def add(self, name, points, **options):
            if name == "kings":
                self.material = points
                raise Found()
            return super().add(name, points, **options)

    scene = Capture()
    try:
        proc.add(scene)
    except Found:
        return scene.material
    raise ValueError("Song 11 is missing its kings layer")


def sample_surface(faces, count, rng, emphasis):
    cross = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    area = np.linalg.norm(cross, axis=1).astype("f8") * emphasis
    face = rng.choice(len(area), count, p=area / area.sum())
    u, v = rng.random((2, count))
    r = np.sqrt(u)
    weights = np.column_stack((1 - r, r * (1 - v), r * v)).astype("f4")
    return face, weights


def place(points, center, yaw):
    c, s = np.cos(yaw), np.sin(yaw)
    world = points.copy()
    world[:, 0] = points[:, 0] * c + points[:, 2] * s
    world[:, 2] = points[:, 2] * c - points[:, 0] * s
    return world + np.asarray(center, "f4")


COMPOSITE = """#version 330
uniform sampler2D plate, crowd, light;
uniform float fade;
in vec2 st;out vec4 pixel;
void main(){
 vec2 flip=vec2(st.x,1.-st.y);
 vec3 src=texture(plate,flip).rgb;
 src+=(1.-src)*texture(crowd,flip).rgb*(fade*1.05);
 vec3 linear=texture(light,st).rgb;
 vec2 d=1./vec2(textureSize(light,0));
 vec3 glow=vec3(0.);
 for(int i=0;i<8;++i){
   float angle=float(i)*.785398;vec2 dir=vec2(cos(angle),sin(angle))*d;
   glow+=texture(light,st+dir*3.).rgb*.012+texture(light,st+dir*8.).rgb*.006;
 }
 vec3 exposure=1.-exp(-(linear+glow)*2.5);
 pixel=vec4(src+(1.-src)*exposure*fade,1.);
}
"""


class Starlight:
    formation = Shot.formation

    def __init__(self):
        self.c = c = gl.create_standalone_context(require=330)
        self.plate, self.old = [c.texture((1920, 1080), 3) for _ in range(2)]
        self.emission = c.framebuffer([c.texture((1920, 1080), 4, dtype="f2")])
        self.out = c.framebuffer([c.texture((1920, 1080), 4)])
        corners = buffer(c, [(-1, -1), (1, -1), (-1, 1), (1, 1)])
        self.comp = c.program(vertex_shader=QUAD, fragment_shader=COMPOSITE)
        self.quad = c.vertex_array(self.comp, [(corners, "2f", "p")])
        self.shader = c.program(vertex_shader=shaders.SPRITE_VS, fragment_shader=shaders.SPRITE_FS)
        self.team = Gait()
        self.front = proc.king_base(0, 148.60)[2]
        rng = np.random.default_rng(811)
        tri = self.team.walk["tri"]
        horse = self.team.xyz[0, tri]
        x, y, z = horse.mean(axis=1).T
        bridle = (np.abs(z - 0.63 * (y - 1.8) + 1.37) < 0.055) & (y > 1.62)
        collar = (np.abs(z + 0.27 * (y - 1.05) + 0.64) < 0.06) & (y > 1.05)
        emphasis = 1 + 1.8 * (y < 0.87) + 0.55 * (y > 1.78) + 3 * (bridle | collar)
        horse_faces, weights = sample_surface(horse, 14500, rng, emphasis)
        joints = tri[horse_faces]
        self.walk = np.stack(
            [np.einsum("ijk,ij->ik", pose[joints], weights) for pose in self.team.xyz]
        )
        mesh = Car()
        mesh.build()
        faces = np.asarray(mesh.v, "f4").reshape(-1, 3, 11)
        wheel = np.isin(faces[:, 0, 9], [1, 2])
        gilt = faces[:, 0, 6] > 0.80
        emphasis = 1 + wheel * 2.2 + gilt * 1.0
        picked, weights = sample_surface(faces[:, :, :3], 32000, rng, emphasis)
        self.car = np.einsum("ijk,ij->ik", faces[picked, :, :3], weights)
        self.wheel = np.isin(faces[picked, 0, 9], [1, 2])
        self.king = kings_material()
        self.world = World(song.P3D["world"])
        self.layers = []
        count = len(self.positions(begin))
        batches = [normalize(layer) for layer in self.king.sample(original_time(begin + 100))]
        for b in batches:
            spark = b["kind"] == "spark"
            n = round(count * b["n"] / sum(group["n"] for group in batches))
            index = rng.choice(count, n, replace=False) if spark else np.arange(count)
            take = rng.integers(b["n"], size=len(index))
            attr = np.column_stack(
                [b[k][take] for k in ("size", "color", "alpha", "emit", "seed", "rot")]
            )
            pos = c.buffer(reserve=12 * len(index), dynamic=True)
            array = c.vertex_array(
                self.shader,
                [
                    (corners, "2f", "aCorner"),
                    (pos, "3f /i", "aPos"),
                    (
                        buffer(c, attr),
                        "1f 3f 1f 1f 1f 2f /i",
                        "aSize",
                        "aColor",
                        "aAlpha",
                        "aEmit",
                        "aSeed",
                        "aRot",
                    ),
                ],
            )
            self.layers.append((spark, b, index, pos, array))

    def positions(self, n):
        groups, traces, _ = self.formation(n)
        result = []
        for center, yaw, meters, horses in groups:
            car = self.car.copy()
            a = -meters / 0.952
            yz = car[self.wheel, 1:] - [0.98, 0.68]
            car[self.wheel, 1:] = yz @ np.array(
                [[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]
            ) + [0.98, 0.68]
            car[~self.wheel, 1] += 0.005 * np.sin(meters * 6.2) * (car[~self.wheel, 2] - 0.68)
            result.append(place(car, center, yaw))
            for hc, cycle in horses:
                k = int(cycle)
                phase = cycle - k
                pose = self.walk[k] * (1 - phase) + self.walk[(k + 1) % len(self.walk)] * phase
                result.append(place(pose, hc, yaw))
        lines = np.asarray(traces, "f4").reshape(-1, 2, 3)
        for fraction in (0.15, 0.5, 0.85):
            result.append(lines[:, 0] * (1 - fraction) + lines[:, 1] * fraction)
        return np.concatenate(result)

    def frame(self, n):
        t = original_time(n)
        cam = song.CAMERA.state(t)
        w = self.world.state(t)
        xyz = self.positions(n)
        self.plate.use(0)
        self.emission.use()
        self.emission.clear()
        c = self.c
        c.enable(gl.BLEND)
        c.blend_func = gl.ONE, gl.ONE
        setu(
            self.shader,
            uView=cam.view(),
            uProj=cam.proj(),
            uCamPos=cam.pos,
            uRes=(1920, 1080),
            uFocal=1 / np.tan(np.deg2rad(cam.fov * 0.5)),
            uFocus=cam.focus,
            uAperture=cam.aperture,
            uNear=max(0.02, cam.near),
            uCocMax=216.0,
            uSigMin=0.60,
            uPx=1.0,
            uIdxK=(0.0, 1.0),
            uBokeh=(w["bokeh_ring"], w["bokeh_hex"]),
            uFogP=(w["haze"] * 0.0011, w["mist"] * 0.020, w["mist_height"], 0.0),
            uSunDir=w["sun_dir"],
            uGain=self.king.gain(t),
            uT=t,
        )
        for spark, b, index, pos, array in self.layers:
            pos.write(np.ascontiguousarray(xyz[index] if spark else xyz, "f4"))
            setu(
                self.shader,
                uKind=int(spark),
                uFogAmt=float(b["fog"]),
                uDofAmt=b["dof"],
                uTwinkle=b["twinkle"],
                uBack=b["backlight"],
                uBirth=(b["fade"], b["flash"]),
            )
            array.render(gl.TRIANGLE_STRIP, vertices=4, instances=len(index))
        c.disable(gl.BLEND)
        self.flatten(min(1.0, (n - begin + 1) / 8, (end - n) / 9))

    def flatten(self, g):
        self.out.use()
        for slot, texture in enumerate([self.plate, self.old, self.emission.color_attachments[0]]):
            texture.use(slot)
        setu(self.comp, plate=0, crowd=1, light=2, fade=g)
        self.quad.render(gl.TRIANGLE_STRIP)


if __name__ == "__main__":
    work.mkdir(parents=True, exist_ok=True)
    render("--proof" in sys.argv, Starlight, work, prior)
