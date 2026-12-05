"""Song 1's two neighbours, woven from light on separate folded paper stars."""
import numpy as np
import moderngl as gl

import kit
from p3d.actor import Actor
from p3d import cloth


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

float filament(float turns) {
    float edge = abs(fract(turns + .5) - .5);
    float footprint = max(fwidth(turns), .002);
    return (1. - smoothstep(.016, .016 + footprint, edge)) / (1. + 2. * footprint);
}
void main() {
    vec3 n = normalize(surface), view = normalize(eye - place);
    float facing = abs(dot(n, view));
    float rim = pow(max(1. - facing, 0.), 1.7);
    float h = cloth.y;
    if(h > arrival + .035) discard;
    float breadth = sin(cloth.y * 5. + cloth.x * 1.3);
    float spun = filament(h * 32. + cloth.x * 2.2 + breadth * 1.20 + .45*sin(cloth.z*8.));
    float silk = filament(cloth.x * 14. + cloth.z * 11. + 1.65 * sin(h * 8.));
    float crest = exp(-abs(h - arrival) * 48.);
    float key = max(dot(n, normalize(vec3(-.35,.68,.58))), 0.);
    // Fine cross-stitches catch only at the regular crossings of the two threads.
    float knot = pow(max(sin(time * 1.3 + dot(cloth, vec3(7.,15.,9.))),0.), 5.) * spun * silk;
    vec3 body = threadColour * (.075 + .23 * key + .16 * rim);
    vec3 light = mix(threadColour, vec3(1.,.81,.53), .53);
    body += light * lit * (.34 * spun + .19 * silk + .80 * rim + 4.7 * knot + crest);
    colour = vec4(clamp(body, 0., 10.), max(.05, dot(place-eye, fw)));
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


PLEAT_VERT = """#version 330
in vec3 rest;
uniform mat4 vp;
uniform vec3 foot;
uniform float phase, heading, actorScale, height, coatHem;
out vec3 place, cloth, surface;
void main() {
    vec3 p=rest;
    float angle=atan(p.x,p.z);
    float drop=clamp((.65 - p.y/height)/(.65-coatHem),0.,1.);
    float pleats=cos(13.*angle+.44*sin(3.*angle)+drop*.95);
    p.xz *= 1.+drop*(.08*pleats+.04*sin(phase+.8*angle));
    p.x += drop*drop*.034*sin(phase+2.*drop);
    mat2 turn=mat2(cos(heading),-sin(heading),sin(heading),cos(heading));
    p.xz=turn*p.xz;
    place=foot+p*actorScale;
    cloth=vec3(.075*angle,p.y/height,.2*pleats);
    surface=normalize(vec3(p.x+.16*p.z*pleats,.072,p.z-.16*p.x*pleats));
    gl_Position=vp*vec4(place,1.);
}
"""

class Neighbours:
    def __init__(self, ctx, cast):
        self.ctx = ctx
        self.skin = ctx.program(vertex_shader=SKIN_VERT, fragment_shader=SKIN_FRAG)
        self.pleats = ctx.program(vertex_shader=PLEAT_VERT,fragment_shader=SKIN_FRAG)
        self.fold = ctx.program(vertex_shader=FOLD_VERT, fragment_shader=FOLD_FRAG)
        angles = np.arange(10) * np.pi / 5
        radius = np.where(np.arange(10) % 2, .49, 1.)
        ring = np.column_stack([radius*np.sin(angles), radius*np.cos(angles), np.zeros(10)])
        paper = np.array([p for j in range(10) for p in ([0,0,.16],ring[j],ring[(j+1)%10])], 'f4')
        self.paper = ctx.simple_vertex_array(self.fold, ctx.buffer(paper.tobytes()), 'pos')
        self.figures = []
        for spec in cast:
            actor = Actor(shape=spec['shape'], facing=spec['facing'], seed=spec['seed'],
                          gesture=[(*spec['wave'], 'wave', {'side': spec['hand'], 'fingers':'spread',
                                                              'period':1.55,'ease':.85})])
            rig = actor.rig
            # Bind the weave to the neutral surface. It moves with the sleeve and fingers.
            fixed = ctx.buffer((rig.verts0/rig.height).astype('f4').tobytes())
            moving = ctx.buffer(reserve=len(rig.verts0)*24, dynamic=True)
            mesh = ctx.vertex_array(self.skin, [(moving,'3f 3f','position','normal'),(fixed,'3f','pattern')],
                                    ctx.buffer(rig.tris.astype('i4').tobytes()))
            long = spec['shape'] == 'woman'
            garment = cloth.skirt(rig, hem=.08 if long else .63, flare=1.72 if long else 1.38,
                                  top=.65, cols=52, rows=22, margin=.035)
            rings = np.arange(garment.rows*garment.cols,dtype='i4').reshape(garment.rows,garment.cols)
            a,c = rings[:-1],rings[1:]
            b,d = np.roll(a,-1,axis=1),np.roll(c,-1,axis=1)
            faces = np.stack([a,b,c,c,b,d],-1)
            coat = ctx.vertex_array(self.pleats,[(ctx.buffer(garment.rest.astype('f4').tobytes()),'3f','rest')],
                                    ctx.buffer(faces.tobytes()))
            self.figures.append((spec,actor,moving,mesh,coat))

    def draw(self,lens,t):
        for spec,actor,moving,mesh,coat in self.figures:
            start,end = spec['visible']
            if not start < t < end: continue
            reveal = kit.smooth(start,start+1.6,t)*(1.-kit.smooth(end-1.6,end,t))
            foot = np.array(spec['foot'])
            light = .52 + .6 * kit.smooth(*spec['brighten'], t)
            common = dict(foot=tuple(foot),threadColour=tuple(spec['colour']), lit=light,
                          **kit.lens_values(lens))
            # Each folded star grows into place as its point of light coalesces.
            kit.put(self.fold,size=spec['size']*.55*reveal,**common)
            self.paper.render(gl.TRIANGLES)
            v,n = actor.rig.skin(actor.frame(t-start)['M'],with_normals=True)
            v = v * (spec['size']/actor.rig.height) + foot + [0,spec['size']*.04,0]
            moving.write(np.column_stack([v,n]).astype('f4').tobytes())
            kit.put(self.skin,time=t,arrival=reveal*1.20-.11,**common)
            mesh.render(gl.TRIANGLES)
            kit.put(self.pleats,phase=t*.74,heading=np.radians(spec['facing']),
                    actorScale=spec['size']/actor.rig.height,height=actor.rig.height,
                    coatHem=.05 if spec['shape']=='woman' else .38,
                    time=t,arrival=reveal*1.20-.11,**dict(common,foot=tuple(foot+[0,spec['size']*.04,0])))
            coat.render(gl.TRIANGLES)
