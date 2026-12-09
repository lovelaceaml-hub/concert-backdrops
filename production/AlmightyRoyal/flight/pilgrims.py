"""Use the Song 11 walking prototypes, particle sizes, colours and glint pass."""

import numpy as np
import moderngl as gl
from stage import m
from geometry import vec, setu
from shot import proc


def singers_on_the_road():
    class Captured(Exception):
        pass

    class Capture:
        def add(self, name, layer, **kwargs):
            if name == "proc nations":
                self.layer = layer
                raise Captured()

    scene = Capture()
    try:
        proc.add(scene)
    except Captured:
        return scene.layer
    raise ValueError("Missing original procession of nations")


class Walker:
    def __init__(self, c, pr, layer):
        pr.bake()
        gait = pr.seg["loop"][0].copy()
        gait[:, :, [0, 2]] *= -1
        self.passes = []
        for kind, selection in enumerate(
            (pr.seed_pt <= 1 - layer.glints, pr.seed_pt > 1 - layer.glints)
        ):
            seed = pr.seed_pt[selection]
            positions = vec(gait[:, selection])
            frames, count = positions.shape[:2]
            pose = c.texture((count, frames), 3, positions.tobytes(), dtype="f4")
            size = np.full(count, 0.010) if kind else pr.size[selection] * layer.grain
            alpha = 0.30 * (1.0 + 1.6 * pr.edge[selection]) * layer.bright * (1.4 if kind else 1.0)
            light = (0.75 + 0.5 * seed) * np.where(seed < 0.25, 0.3, 1.0)
            shape = np.c_[size, alpha, seed, np.zeros(count)]
            dye = np.c_[np.repeat(light[:, None], 3, axis=1), np.full(count, 1.6 if kind else 1.0)]
            style = c.texture((count, 2), 4, vec([shape, dye]).tobytes(), dtype="f4")
            self.passes.append((pose, style, frames, count, 1.0 if kind else layer.twinkle))

    def draw(self, film, rows, skip, mirror):
        for off in range(0, len(rows), 5000):
            chunk = rows[off : off + 5000]
            film.actors.write(
                vec(chunk.reshape(-1, 3, 4).transpose(1, 0, 2)), viewport=(0, 0, len(chunk), 3)
            )
            film.actors.use(2)
            for kind, (pose, style, frames, count, twinkle) in enumerate(self.passes):
                stride = min(skip, count)
                n = (count - 1) // stride + 1
                pose.use(0)
                style.use(1)
                setu(
                    film.sh,
                    poses=0,
                    style=1,
                    actors=2,
                    npt=n,
                    skip=stride,
                    frames=frames,
                    uKind=kind,
                    uTwinkle=twinkle,
                    realScale=1.13 * stride**0.5,
                    uGain=(0.18 if mirror else 1.65),
                    uMirror=float(mirror),
                    uFogAmt=0.32,
                    uDofAmt=0.25,
                    uBack=0.05,
                )
                film.va.render(gl.TRIANGLE_STRIP, vertices=4, instances=len(chunk) * n)


# An invisible depth pass keeps light on a marcher behind another from shining
# through the one in front. All visible colour still comes from the point pass.
class CrowdDepth:
    def __init__(self, c):
        self.c = c
        self.fbo = c.framebuffer([c.texture(m.dims, 4, dtype="f2")], c.depth_renderbuffer(m.dims))
        self.shader = c.program(
            vertex_shader="""#version 330
in vec2 corner;in vec4 root,action;uniform mat4 vp;uniform vec3 eye;
out vec2 uv;out float depth;flat out float stepPhase;
void main(){vec3 r=normalize(cross(vec3(0,1,0),eye-root.xyz));uv=corner;
 vec3 p=root.xyz+root.w*(r*corner.x*.41+vec3(0.,(corner.y+1.)*.88,0.));
 gl_Position=vp*vec4(p,1.);depth=gl_Position.w;stepPhase=action.x*6.283;}""",
            fragment_shader="""#version 330
in vec2 uv;in float depth;flat in float stepPhase;out vec4 mask;
void main(){float y=(uv.y+1.)*.88;float x=uv.x*.41;
 float head=length(vec2(x/.115,(y-1.51)/.155));
 float torso=length(vec2(x/.205,(y-1.03)/.44));
 float leg=abs(abs(x)-(.074+.024*sin(stepPhase)))/.075;
 if(head>1.&&torso>1.&&(y<.08||y>.91||leg>1.))discard;
 mask=vec4(1.,0.,0.,depth);}""",
        )
        self.buf = c.buffer(reserve=150000 * 32, dynamic=True)
        from geometry import buffer

        self.va = c.vertex_array(
            self.shader,
            [
                (buffer(c, [[-1, -1], [1, -1], [-1, 1], [1, 1]]), "2f", "corner"),
                (self.buf, "4f 4f /i", "root", "action"),
            ],
        )

    def draw(self, film, cam, rows):
        c = self.c
        self.fbo.use()
        self.fbo.clear()
        c.disable(gl.BLEND)
        c.enable(gl.DEPTH_TEST)
        if len(rows):
            self.buf.write(vec(rows[:, :8]))
            setu(self.shader, eye=cam.pos, vp=cam.proj() @ cam.view())
            self.va.render(gl.TRIANGLE_STRIP, vertices=4, instances=len(rows))
        c.disable(gl.DEPTH_TEST)
        film.em.use()
        c.enable(gl.BLEND)
        c.blend_func = gl.ONE, gl.ONE
        self.fbo.color_attachments[0].use(7)
        setu(film.sh, uMaskOn=1.0, uMaskK=(1.0, 0.0, 0.0), uMaskBias=0.65, uMaskTex=7, uMaskTexM=7)
