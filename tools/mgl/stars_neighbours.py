"""Song 1's two neighbours, woven from light on separate folded paper stars."""
import numpy as np
import moderngl as gl

import kit
from p3d.actor import Actor
from p3d import assets
from light_figure import silhouette


SKIN_VERT = """#version 330
in vec3 position, normal, pattern;
uniform mat4 vp;
out vec3 place, surface, cloth;
void main() {
    place = position;
    surface = normal;
    cloth = pattern;
    gl_Position = vp * vec4(place, 1.);
}
"""

SKIN_FRAG = """#version 330
in vec3 place, surface, cloth;
uniform vec3 eye, fw, threadColour;
uniform float lit, time, arrival;
out vec4 colour;
void main() {
    if (cloth.y > arrival + .035) discard;
    float facing = abs(dot(normalize(surface), normalize(eye-place)));
    float rim = pow(1.-facing, 2.7);
    vec3 white = vec3(1.,.94,.83);
    vec3 glow = mix(threadColour, white, .58);
    float drift = .93 + .07*sin(cloth.y*11. - time*.72);
    vec3 light = glow*(.34 + .33*(1.-facing))*drift;
    light += mix(glow,white,.62)*rim*1.65;
    colour = vec4(light*lit, max(.05,dot(place-eye,fw)));
}
"""

FOLD_VERT = """#version 330
in vec3 pos;
uniform mat4 vp;
uniform vec3 foot;
uniform float size;
out vec3 place;
void main() {place=foot+vec3(pos.x,.45*pos.z,pos.y)*size; gl_Position=vp*vec4(place,1.);}
"""

FOLD_FRAG = """#version 330
in vec3 place;
uniform vec3 eye, fw, foot, threadColour;
uniform float lit, size;
out vec4 colour;
void main(){
    vec3 n=normalize(cross(dFdx(place),dFdy(place)));
    if(n.y<0.) n=-n;
    vec2 p=(place.xz-foot.xz)/size;
    float d=length(p);
    float key=max(0.,dot(n,normalize(vec3(-.45,.60,.65))));
    float crease=abs(sin(5.*atan(p.x,p.y)));
    float gilt=(1.-smoothstep(.01,.06+fwidth(crease),crease))*smoothstep(.07,.20,d);
    // The perforations in the neighbour's star pool light around their feet.
    vec3 c=vec3(.047,.073,.13)*(.4+.9*key) + threadColour*lit*(.43*exp(-d*d*8.)+.32*gilt);
    colour=vec4(c,max(.05,dot(place-eye,fw)));
}
"""


BEAD_VERT = """#version 330
in vec3 pos, nrm;
in float seed;
uniform mat4 vp;
uniform vec3 eye, fw;
uniform float size, pixels, time, arrival;
out float energy, sparkle;
void main(){
    vec3 v=normalize(eye-pos);
    float rim=pow(1.-clamp(abs(dot(nrm,v)),0.,1.),1.4);
    vec3 p=pos+nrm*size*.001;
    float distanceTo=max(dot(p-eye,fw),.05);
    gl_Position=vp*vec4(p,1.);
    sparkle=pow(max(0.,sin(time*.86+seed*619.)),12.)*smoothstep(.975,1.,seed);
    float radius=(.0015+.0035*seed*seed+.006*sparkle)*size;
    float projected=radius*pixels/distanceTo;
    gl_PointSize=clamp(projected,1.,10.);
    energy=(.10+1.5*rim+3.0*sparkle)*min(1.,projected*projected)*arrival;
}
"""
BEAD_FRAG = """#version 330
in float energy,sparkle; uniform vec3 tint; out vec4 colour;
void main(){
    vec2 q=abs(gl_PointCoord*2.-1.);
    float pearl=exp(-dot(q,q)*5.)+.35*sparkle*(exp(-q.x*24.-q.y*3.)+exp(-q.y*24.-q.x*3.));
    colour=vec4(mix(tint,vec3(1.,.91,.7),.72)*pearl*energy,0.);
}
"""

def light_body(rig):
    names = {"trunk": "root", "chest": "neck", "head": "head"}
    segments = ("upperarm01", "lowerarm01", "wrist", "metacarpal2",
                "upperleg01", "lowerleg01", "foot", "foot")
    for i, side in enumerate(("L", "R")):
        for part, bone in zip(("shoulder", "elbow", "wrist", "finger", "hip", "knee", "ankle", "toe"), segments):
            names[part + str(i)] = bone + "." + side
    if names["chest"] not in rig.idx:
        names["chest"] = rig.names[rig.parent[rig.idx["head"]]]
    joints = {name: rig.idx[key] for name, key in names.items()}
    points = {key: rig.head[joint].copy() for key, joint in joints.items()}
    for i in ("0", "1"):
        wrist = points["wrist"+i]
        points["finger"+i] = wrist + 1.12*(rig.tail[joints["finger"+i]] - wrist)
        points["toe"+i] = rig.tail[joints["toe"+i]]
    return silhouette(points, joints, np.array([0.,1.,0.]), np.array([0.,0.,1.]))


class Neighbours:
    def __init__(self, ctx, cast):
        self.ctx = ctx
        self.skin = ctx.program(vertex_shader=SKIN_VERT, fragment_shader=SKIN_FRAG)
        self.beads = ctx.program(vertex_shader=BEAD_VERT, fragment_shader=BEAD_FRAG)
        self.fold = ctx.program(vertex_shader=FOLD_VERT, fragment_shader=FOLD_FRAG)
        angles = np.arange(10) * np.pi / 5
        radius = np.where(np.arange(10) % 2, .49, 1.)
        ring = np.column_stack([radius*np.sin(angles), radius*np.cos(angles), np.zeros(10)])
        paper = np.array([p for j in range(10) for p in ([0,0,.16],ring[j],ring[(j+1)%10])], 'f4')
        self.paper = ctx.simple_vertex_array(self.fold, ctx.buffer(paper.tobytes()), 'pos')
        self.figures = []
        shapes = {}
        for spec in cast:
            shape = spec["shape"]
            if shape not in shapes:
                shapes[shape] = assets.Rig(shape)
            rig = shapes[shape]
            start = spec["visible"][0]
            gestures = [(on-start,off-start,action,opts)
                        for on,off,action,opts in spec["actions"]]
            actor = Actor(rig=rig, facing=spec['facing'], seed=spec['seed'], gesture=gestures)
            rest, normal, joints, weights, faces = light_body(rig)
            fixed = ctx.buffer((rest/rig.height).astype('f4').tobytes())
            moving = ctx.buffer(reserve=len(rest)*24, dynamic=True)
            mesh = ctx.vertex_array(self.skin, [(moving,'3f 3f','position','normal'),(fixed,'3f','pattern')],
                                    ctx.buffer(faces.astype('i4').tobytes()))
            rng = np.random.default_rng(spec["seed"])
            pick = rng.choice(len(rest), 430, replace=False)
            pts = ctx.buffer(reserve=len(pick)*24, dynamic=True)
            dots = ctx.vertex_array(self.beads, [(pts,'3f 3f','pos','nrm'),
                                    (ctx.buffer(rng.random(len(pick)).astype('f4').tobytes()),'1f','seed')])
            self.figures.append((spec, actor, rest, normal, joints, weights, moving, mesh, pick, pts, dots))

    def draw(self,lens,t):
        for spec,actor,rest,normal,joints,weights,moving,mesh,pick,pts,dots in self.figures:
            start,end = spec['visible']
            if not start < t < end: continue
            reveal = kit.smooth(start,start+1.6,t)*(1.-kit.smooth(end-1.6,end,t))
            foot = np.array(spec['foot'])
            light = .74 + .23 * kit.smooth(start+1.,start+4.,t)
            common = dict(foot=tuple(foot),threadColour=tuple(spec['colour']), lit=light,
                          **kit.lens_values(lens))
            # Each folded star grows into place as its point of light coalesces.
            kit.put(self.fold,size=spec['size']*.55*reveal,**common)
            self.paper.render(gl.TRIANGLES)
            matrices=actor.frame(t-start)['M']
            transforms = np.einsum("vk,vkij->vij", weights, matrices[joints])
            v = np.einsum("vij,vj->vi", transforms[:,:,:3], rest) + transforms[:,:,3]
            n = np.einsum("vij,vj->vi", transforms[:,:,:3], normal)
            v = v * (spec['size']/actor.rig.height) + foot + [0,spec['size']*.04,0]
            moving.write(np.column_stack([v,n]).astype('f4').tobytes())
            kit.put(self.skin,time=t,arrival=reveal*1.20-.11,**common)
            mesh.render(gl.TRIANGLES)
            pts.write(np.column_stack([v[pick], n[pick]]).astype('f4').tobytes())
            self.ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
            self.ctx.blend_func=(gl.ONE,gl.ONE,gl.ZERO,gl.ONE)
            target=self.ctx.fbo
            target.depth_mask=False
            kit.put(self.beads,size=spec['size'],pixels=self.ctx.viewport[3]/(2*lens.tan),time=t,
                    arrival=reveal,tint=tuple(spec['colour']),**kit.lens_values(lens))
            dots.render(gl.POINTS,vertices=len(pick))
            target.depth_mask=True
            self.ctx.disable(gl.BLEND)
