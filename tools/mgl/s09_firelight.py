"""Permanent flecks of light sampled on the two animated, skinned surfaces."""
import moderngl as gl
import numpy as np

import kit


VERT = """#version 330
uniform mat4 vp;
uniform vec3 eye, fw, origin, across, facing;
uniform float pixelScale;
in vec3 p,n;
in float seed;
out float weight,grain,depth,highlight;
void main(){
    mat3 basis=mat3(across,vec3(0,1,0),facing);
    vec3 norm=normalize(basis*n);
    vec3 world=origin + basis*p + norm*.0016;
    vec3 view=normalize(eye-world);
    float nv=dot(norm,view);
    float grazing=pow(1.-abs(nv),1.32);
    grain=seed;
    depth=dot(world-eye,fw);
    highlight=pow(seed,13.);
    weight=smoothstep(-.11,.04,nv)*(.065+1.93*grazing+.15*max(0.,norm.y));
    gl_Position=vp*vec4(world,1.);
    float radius=mix(.0017,.0048,seed)+.005*highlight;
    gl_PointSize=clamp(radius*pixelScale/max(.1,depth),1.05,12.);
}"""

FRAG = """#version 330
in float weight,grain,depth,highlight;
uniform float appear;
uniform vec3 shade;
out vec4 outColour;
void main(){
    vec2 xy=gl_PointCoord*2.-1.;
    float r2=dot(xy,xy);
    float core=exp(-2.75*r2);
    float gain=weight*appear*core;
    if(r2>1. || gain<.05) discard;
    vec3 colour=mix(shade,vec3(1.,.90,.71),grain*.92);
    colour *= gain*(1.65+3.2*highlight);
    outColour=vec4(colour,max(.05,depth));
}"""


class Firelight:
    def __init__(self, ctx, program, surface, count, seed):
        rng = np.random.default_rng(seed)
        triangles = surface.indices.reshape(-1,3)
        points = surface.vertices[triangles,:3]
        area = np.linalg.norm(np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0]),axis=1)
        self.faces = triangles[rng.choice(len(triangles),count,p=area/area.sum())]
        u,v = rng.uniform(size=(2,count))
        u = np.sqrt(u)
        self.weights = np.column_stack((1-u,u*(1-v),u*v)).astype("f4")
        self.pixels = np.empty((count,7), "f4")
        self.pixels[:,6] = rng.random(count)
        self.program = program
        self.buffer = ctx.buffer(reserve=self.pixels.nbytes,dynamic=True)
        self.vao = ctx.vertex_array(program, [(self.buffer,"3f 3f f","p","n","seed")])
        self.surface = surface

    def draw(self, values):
        self.pixels[:,:6] = np.einsum("ni,nij->nj", self.weights,
                                      self.surface.vertices[self.faces,:6])
        self.buffer.write(self.pixels.tobytes())
        kit.put(self.program, **values)
        self.vao.render(mode=gl.POINTS)
