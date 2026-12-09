"""Directional, animated depth-tested silhouettes for walkers smaller than 50 screen pixels."""

import moderngl as gl
import numpy as np
from geometry import buffer, setu, vec
from models import work

BAKE = """#version 330
uniform sampler2D gait,normalMap;in float vid;out vec3 N,look;out float height;
void main(){
 int row=gl_InstanceID/17,frame=gl_InstanceID%17;
 float a=float(row%12)*6.283185/12.,e=radians(25.*float(row/12));
 vec3 az=vec3(sin(a)*cos(e),sin(e),cos(a)*cos(e));
 vec3 r=vec3(cos(a),0,-sin(a)),up=cross(az,r);
 vec3 p=texelFetch(gait,ivec2(int(vid),frame),0).rgb;
 N=texelFetch(normalMap,ivec2(int(vid),frame),0).rgb;
 height=p.y;look=az;p.y-=.90;
 vec2 local=vec2(dot(p,r),dot(p,up))/2.55+.5;
 gl_Position=vec4((vec2(frame,row)+local)/vec2(17,36)*2.-1.,-.65*dot(p,az),1.);
}"""
SHADE = """#version 330
in vec3 N,look;in float height;out vec4 pixel;
void main(){vec3 n=normalize(N);if(dot(n,look)<0.)n=-n;
 float rim=pow(1.-abs(dot(n,look)),2.3);
 float v=.26+.43*max(dot(n,normalize(vec3(-.61,.69,-.46))),0.)+.17*max(dot(n,normalize(vec3(.56,.43,.71))),0.);
 pixel=vec4(vec3(v)+vec3(.58,.72,.97)*(.09+.46*rim),1);}
"""
PLACE = """#version 330
uniform mat4 vp;uniform vec3 eye;uniform float dz,dp;
in vec2 corner;in vec4 at;in vec4 cues;in vec3 dye;
out vec2 uv;flat out vec3 tint;flat out vec3 cells;flat out float seed,depthVal;
void main(){vec3 p=at.xyz+vec3(tan(at.w)*dz,0,dz);vec3 dir=normalize(eye-(p+vec3(0,.9*cues.x,0)));
 vec3 r=normalize(cross(vec3(0,1,0),dir));vec3 up=cross(dir,r);
 float az=atan(dir.x,dir.z)-at.w;
 int a=int(mod(floor(az*12./6.283185+.5),12.));
 int e=int(clamp(floor((degrees(asin(clamp(dir.y,-1.,1.)))+12.5)/25.),0.,2.));
 float f=fract(cues.y+dp)*17.;cells=vec3(floor(f),float(e*12+a),fract(f));
 tint=dye;seed=cues.w;uv=corner*.5+.5;
 gl_Position=vp*vec4(p+cues.x*(vec3(0,.90,0)+1.275*(r*corner.x+up*corner.y)),1.);
 depthVal=gl_Position.w;
}"""
PIXEL = """#version 330
uniform sampler2D atlas;uniform float clock;
in vec2 uv;flat in vec3 tint;flat in vec3 cells;flat in float seed,depthVal;
out vec4 pixel;
void main(){
 vec2 shape=vec2(17,36);
 vec4 a=texture(atlas,(vec2(cells.x,cells.y)+uv)/shape);
 vec4 b=texture(atlas,(vec2(mod(cells.x+1.,17.),cells.y)+uv)/shape);
 vec4 s=mix(a,b,cells.z);if(s.a<.43)discard;
 vec3 rgb=s.rgb/max(.45,s.a)*tint;
 float beat=pow(.5+.5*sin(clock*2.73+seed*59.),8.);
 float spark=exp(-dot(uv-vec2(.52,.73),uv-vec2(.52,.73))*650.)*beat;
 rgb=mix(rgb+vec3(.12,.14,.20)*spark,vec3(.32,.32,.46),.40*smoothstep(65.,245.,depthVal));
 pixel=vec4(rgb,1.);
}"""


class Distant:
    def __init__(self, c):
        self.p = c.program(vertex_shader=PLACE, fragment_shader=PIXEL)
        bake = c.program(vertex_shader=BAKE, fragment_shader=SHADE)
        self.buf = c.buffer(reserve=11 * 4 * 46000, dynamic=True)
        q = buffer(c, [(-1, -1), (1, -1), (-1, 1), (1, 1)])
        self.quad = c.vertex_array(
            self.p, [(q, "2f", "corner"), (self.buf, "4f 4f 3f /i", "at", "cues", "dye")]
        )
        self.tex = {}
        for key in ("escort", "pilgrim"):
            d = np.load(work / (key + "mid.npz"))
            frames, n, _ = d["p"].shape
            g = c.texture((n, frames), 3, d["p"].tobytes(), dtype="f4")
            nm = c.texture((n, frames), 3, d["n"].tobytes(), dtype="f4")
            size = (17 * 64, 36 * 64)
            out = c.texture(size, 4)
            depth = c.depth_renderbuffer(size)
            fb = c.framebuffer([out], depth)
            fb.use()
            fb.clear(depth=1.0)
            c.enable(gl.DEPTH_TEST)
            c.disable(gl.BLEND)
            va = c.vertex_array(
                bake, [(buffer(c, np.arange(n)), "1f", "vid")], c.buffer(d["tri"].tobytes())
            )
            g.use(0)
            nm.use(1)
            setu(bake, gait=0, normalMap=1)
            va.render(instances=17 * 36)
            out.build_mipmaps()
            self.tex[key + "far"] = out
            va.release()
            fb.release()
            depth.release()
            g.release()
            nm.release()

    def draw(self, key, vp, cam, clock, rows, dz, dp):
        self.tex[key].use(4)
        self.buf.write(vec(rows))
        setu(self.p, vp=vp, eye=cam.pos, clock=clock, atlas=4, dz=dz, dp=dp)
        self.quad.render(gl.TRIANGLE_STRIP, vertices=4, instances=len(rows))
