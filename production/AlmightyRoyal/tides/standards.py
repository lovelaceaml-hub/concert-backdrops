"""The same national standards on poles carried by the arriving outer companies."""

import numpy as np
import moderngl as gl
from registered import buffer, vec, setu, work

VS = """#version 330
in vec2 uv;in vec4 path;in vec2 info;uniform mat4 vp;uniform vec3 eye;uniform float t,phase,travel;
out vec2 st;out float fold;flat out float id;flat out float fade;flat out float pole;
void main(){float u=uv.x,v=uv.y;pole=float(u<0.);float h=info.x,layer=info.y;
 vec3 base=vec3(path.x+path.z*travel,0.,path.y+travel);
 float dist=length(eye-base);fade=(1.-.67*smoothstep(35.,170.,dist))*smoothstep(9.,18.,dist);
 float a=6.1*u-3.3*t+path.w*6.28;float bob=.032*cos(phase*6.283+path.w);
 vec3 p;
 if(u<0.)p=vec3(.27+(u+1.5)*.041,.83+v*2.46+bob,.05);
 else p=vec3(.27+1.40*u,3.25-v*1.05-.13*u*u+.085*u*sin(a+.5*v)+bob,.06+u*.34*sin(a+.5*v)+.28*u);
 gl_Position=vp*vec4(base+h*p,1.);st=vec2(max(0.,u),v);fold=.65+.19*cos(a+.45*v)+.09*u;id=layer;
 if(gl_Position.w<2.||fade<.01)gl_Position=vec4(4,4,4,1);
}"""
FS = """#version 330
uniform sampler2DArray flags;in vec2 st;in float fold;flat in float pole;flat in float id;flat in float fade;out vec4 pixel;
void main(){vec3 c=vec3(.74,.57,.38);
 if(pole<.5){c=texture(flags,vec3(st,id)).rgb;c=mix(vec3(dot(c,vec3(.25,.65,.1))),c,.82)*fold;}
 float a=fade*.90;pixel=vec4(c*a,a);}"""


class Standards:
    def __init__(self, c, rows):
        self.p = c.program(vertex_shader=VS, fragment_shader=FS)
        texels = np.load(work / "atlas.npy")
        self.tex = c.texture_array((384, 288, len(texels)), 3, texels.tobytes())
        self.tex.build_mipmaps()
        rng = np.random.default_rng(2218)
        # Space separate banners in world coordinates; nearby rank members carry them.
        zcell = np.floor((rows[:, 1] + 260) / 13.0).astype(int)
        xcell = np.floor((rows[:, 0] + 240) / 13.0).astype(int)
        key = zcell * 128 + xcell
        perm = rng.permutation(len(key))
        _, idx = np.unique(key[perm], return_index=True)
        bearers = rows[perm[idx]]
        self.instances = vec(np.c_[bearers[:, :5], rng.permutation(len(bearers)) % len(texels)])
        verts = []
        for j in range(15):
            a = j / 15
            b = (j + 1) / 15
            verts.extend([(a, 0), (b, 0), (a, 1), (b, 0), (b, 1), (a, 1)])
        verts.extend([(-2, 0), (-1, 0), (-2, 1), (-1, 0), (-1, 1), (-2, 1)])
        self.buf = c.buffer(reserve=self.instances.nbytes, dynamic=True)
        self.va = c.vertex_array(
            self.p, [(buffer(c, verts), "2f", "uv"), (self.buf, "4f 2f /i", "path", "info")]
        )

    def draw(self, cam, vp, t, phase, tr, stage):
        r = self.instances
        p = np.column_stack([r[:, 0] + r[:, 2] * tr, r[:, 4] * 2.7, r[:, 1] + tr])
        xy, z = cam.project(p)
        v = (
            (z > 7)
            & (z < 180)
            & (xy[:, 0] > -0.08)
            & (xy[:, 0] < 1.08)
            & (xy[:, 1] > -0.08)
            & (xy[:, 1] < 1.08)
        )
        if stage > 30.0:
            v &= np.cos(r[:, 0] * 0.047 + r[:, 1] * 0.024) > -0.27
        ids = np.flatnonzero(v)
        if not len(ids):
            return
        ids = ids[np.argsort(-z[ids])]
        self.buf.write(np.ascontiguousarray(r[ids]))
        self.tex.use(3)
        setu(self.p, vp=vp, eye=cam.pos, t=t, phase=phase, travel=tr, flags=3)
        self.va.render(gl.TRIANGLES, instances=len(ids))
