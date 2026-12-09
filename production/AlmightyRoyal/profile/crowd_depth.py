"""Depth silhouettes follow the same walking poses as the luminous surface points."""

from pathlib import Path
import numpy as np
import moderngl as gl
from geometry import buffer, vec, setu

VERT = """#version 330
uniform sampler2D poses,normals;uniform mat4 vp; uniform vec3 eye;in float id;in vec4 root,action,dye;
out float depth,rim,light,variation;
void main(){
 int frames=textureSize(poses,0).y;float phase=fract(action.x)*frames;
 ivec2 a=ivec2(int(id),int(phase)),b=ivec2(int(id),(int(phase)+1)%frames);
 vec3 p=mix(texelFetch(poses,a,0).xyz,texelFetch(poses,b,0).xyz,fract(phase));
 vec3 n=normalize(mix(texelFetch(normals,a,0).xyz,texelFetch(normals,b,0).xyz,fract(phase)));
 mat2 rot=mat2(cos(action.z),-sin(action.z),sin(action.z),cos(action.z));
 p.xz=rot*p.xz;n.xz=rot*n.xz;p=p*root.w+root.xyz;
 gl_Position=vp*vec4(p,1);depth=gl_Position.w;
 rim=pow(1.-abs(dot(n,normalize(eye-p))),2.2);light=abs(dot(n,normalize(vec3(-.6,.62,-.51))));
 variation=action.w;
}"""
FRAG = """#version 330
in float depth,rim,light,variation;out vec4 pixel;
void main(){pixel=vec4(1.,(.015+.077*rim+.031*light)*(.8+.34*variation),variation,depth);}"""


class WalkDepth:
    def __init__(self, c, size):
        self.c = c
        self.targets = c.framebuffer([c.texture(size, 4, dtype="f2")], c.depth_renderbuffer(size))
        self.p = c.program(vertex_shader=VERT, fragment_shader=FRAG)
        self.parts = []
        for tier in ("near", "mid", "far"):
            data = np.load(Path("/private/tmp/s11-cavalcade") / f"escort{tier}.npz")
            p = data["p"]
            n = data["n"]
            f, lenp, _ = p.shape
            tex = [c.texture((lenp, f), 3, vec(a).tobytes(), dtype="f4") for a in (p, n)]
            rows = c.buffer(reserve=4500 * 48, dynamic=True)
            va = c.vertex_array(
                self.p,
                [
                    (buffer(c, np.arange(lenp)), "1f", "id"),
                    (rows, "4f 4f 16x /i", "root", "action"),
                ],
                index_buffer=c.buffer(data["tri"].astype("u4").tobytes()),
            )
            self.parts.append((tex, rows, va))

    def draw(self, cam, groups):
        c = self.c
        self.targets.use()
        self.targets.clear(depth=1.0)
        c.disable(gl.BLEND)
        c.enable(gl.DEPTH_TEST)
        setu(self.p, vp=cam.proj() @ cam.view(), eye=cam.pos, poses=0, normals=1)
        for key, rows, skip in groups:
            if key != "pilgrim" or not len(rows):
                continue
            tex, buf, va = self.parts[0 if skip <= 1 else 1 if skip <= 5 else 2]
            tex[0].use(0)
            tex[1].use(1)
            buf.write(vec(rows))
            va.render(instances=len(rows))
        c.disable(gl.DEPTH_TEST)
        c.enable(gl.BLEND)
        c.blend_func = gl.ONE, gl.ONE
