"""Song 1's two neighbours, woven from light on separate folded paper stars."""
import numpy as np
import moderngl as gl

import kit
from p3d.actor import Actor
from p3d import cloth, assets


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
    float displacement = sin(h*9. + cloth.x*3.) + .48*sin(h*18.-cloth.z*11.);
    float spun = filament(h*46. + cloth.x*12. + displacement*2.2);
    float silk = filament(cloth.x*27.+cloth.z*21.+2.7*sin(h*9.)+1.3*sin(cloth.z*12.));
    vec3 keyDir = normalize(vec3(-.54,.51,-.66));
    float key = max(dot(n,keyDir),0.);
    float broad = pow(max(1.-facing,0.),2.35);
    float edge = pow(max(1.-facing,0.),5.2);
    float rimKey=.38+.62*max(dot(n,normalize(vec3(-.4,.7,.2))),0.);
    vec3 gold=mix(threadColour,vec3(1.,.87,.59),.53);
    vec3 pearl=mix(gold,vec3(1.,.96,.79),.72);
    // Matte blue-black within the silhouette makes the outline continuous in a
    // wide shot. The narrow, warmer specular line follows the actual surface.
    float pores = sin(cloth.x*42.+h*54.)+.45*sin(cloth.z*47.+h*33.);
    if (edge < .12 && spun + silk < .08 && pores < -.24) discard;
    vec3 body=mix(vec3(.004,.006,.022),threadColour*.043,.28+.64*key);
    body+=threadColour*(.052*key+.14*spun+.08*silk)*(.42+.58*broad)*lit;
    body+=gold*broad*(.48+1.10*rimKey)*lit + pearl*edge*(1.08+.80*max(pores,0.))*lit;
    float knot=pow(max(sin(time*.72+dot(cloth,vec3(12.,19.,16.))),0.),6.)*spun*silk;
    body+=pearl*(2.4*knot+.32*exp(-abs(h-arrival)*54.));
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

HAIR_FRAG = """#version 330
in vec3 place,surface,cloth;
uniform vec3 eye,fw,threadColour;
uniform float arrival,lit;
out vec4 colour;
void main(){
    if(cloth.y>arrival+.035) discard;
    vec3 n=normalize(surface),v=normalize(eye-place);
    float rim=pow(max(0.,1.-abs(dot(n,v))),2.15);
    float direction=cloth.x+.15*sin(4.8*cloth.z+cloth.x*1.8)-.36*cloth.z;
    float wave=fract(direction*38.);
    float footprint=max(fwidth(direction)*38.,.012);
    float striation=(1.-smoothstep(.026,.026+footprint,abs(wave-.5)))/(1.+footprint);
    vec3 silk=mix(threadColour,vec3(1.,.87,.66),.52);
    vec3 c=vec3(.009,.010,.029)+silk*(rim*1.85+.20*striation)*lit;
    colour=vec4(c,max(.05,dot(place-eye,fw)));
}
"""

class Hair:
    """A short brushed crown and a longer swept nape, rooted to the skinned head."""
    def __init__(self,ctx,program,rig):
        rings,cols=19,60
        angle,u=np.meshgrid(np.arange(cols)*2*np.pi/cols,np.linspace(.008,1.,rings))
        scale=rig.height/1.6
        front=.5+.5*np.cos(angle)
        limit=2.24-1.08*front+.11*np.sin(2.*angle)
        phi=u*limit
        radius=1.+.028*np.sin(10.*angle+1.9*u)
        self.rest=np.stack([.089*radius*np.sin(phi)*np.sin(angle),
                            .12*np.cos(phi)-.10,
                            .102*radius*np.sin(phi)*np.cos(angle)],axis=-1)*scale
        if rig.shape=="woman":
            locks=u**4*(1.-front)**1.35
            self.rest[...,1]-=scale*.21*locks
            self.rest[...,2]-=scale*.044*locks
        self.rest[...,1]+=rig.height
        self.rest[...,2]+=rig.head_centre[2]-.004*scale
        du=np.gradient(self.rest,axis=0)
        da=np.roll(self.rest,-1,axis=1)-np.roll(self.rest,1,axis=1)
        normals=np.cross(du,da)
        normals/=np.maximum(np.linalg.norm(normals,axis=-1,keepdims=True),1e-8)
        patterns=np.stack([angle/(2*np.pi),self.rest[...,1]/rig.height,u],axis=-1)
        self.rest=self.rest.reshape(-1,3)
        self.normals=normals.reshape(-1,3)
        self.head=rig.idx["head"]
        ids=np.arange(rings*cols,dtype='i4').reshape(rings,cols)
        a,c=ids[:-1],ids[1:]; b,d=np.roll(a,-1,axis=1),np.roll(c,-1,axis=1)
        self.data=ctx.buffer(reserve=self.rest.shape[0]*24,dynamic=True)
        self.mesh=ctx.vertex_array(program,[(self.data,'3f 3f','position','normal'),
            (ctx.buffer(patterns.astype('f4').tobytes()),'3f','pattern')],
            ctx.buffer(np.stack([a,b,c,c,b,d],-1).tobytes()))

    def draw(self,matrices,scale,base):
        M=matrices[self.head]
        pos=(self.rest@M[:,:3].T+M[:,3])*scale+base
        n=self.normals@M[:,:3].T
        self.data.write(np.column_stack([pos,n]).astype('f4').tobytes())
        self.mesh.render(gl.TRIANGLES)


class Neighbours:
    def __init__(self, ctx, cast):
        self.ctx = ctx
        self.skin = ctx.program(vertex_shader=SKIN_VERT, fragment_shader=SKIN_FRAG)
        self.pleats = ctx.program(vertex_shader=PLEAT_VERT,fragment_shader=SKIN_FRAG)
        self.hair = ctx.program(vertex_shader=SKIN_VERT,fragment_shader=HAIR_FRAG)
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
            surface=assets.Surface(rig,3300,salt=spec['seed'],density={'hand':1.5,'torso':.85})
            pts=ctx.buffer(reserve=surface.n*24,dynamic=True)
            dots=ctx.vertex_array(self.beads,[(pts,'3f 3f','pos','nrm'),
                                  (ctx.buffer(surface.seed.astype('f4').tobytes()),'1f','seed')])
            self.figures.append((spec,actor,moving,mesh,coat,surface,pts,dots,Hair(ctx,self.hair,rig)))

    def draw(self,lens,t):
        for spec,actor,moving,mesh,coat,surface,pts,dots,hair in self.figures:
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
            v,n = actor.rig.skin(matrices,with_normals=True)
            v = v * (spec['size']/actor.rig.height) + foot + [0,spec['size']*.04,0]
            moving.write(np.column_stack([v,n]).astype('f4').tobytes())
            kit.put(self.skin,time=t,arrival=reveal*1.20-.11,**common)
            mesh.render(gl.TRIANGLES)
            kit.put(self.pleats,phase=t*.74,heading=np.radians(spec['facing']),
                    actorScale=spec['size']/actor.rig.height,height=actor.rig.height,
                    coatHem=.05 if spec['shape']=='woman' else .38,
                    time=t,arrival=reveal*1.20-.11,**dict(common,foot=tuple(foot+[0,spec['size']*.04,0])))
            coat.render(gl.TRIANGLES)
            kit.put(self.hair,arrival=reveal*1.20-.11,**common)
            hair.draw(matrices,spec['size']/actor.rig.height,foot+[0,spec['size']*.04,0])
            pts.write(np.column_stack([surface.at(v),surface.at(n)]).astype('f4').tobytes())
            self.ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
            self.ctx.blend_func=(gl.ONE,gl.ONE,gl.ZERO,gl.ONE)
            target=self.ctx.fbo
            target.depth_mask=False
            kit.put(self.beads,size=spec['size'],pixels=self.ctx.viewport[3]/(2*lens.tan),time=t,
                    arrival=reveal,tint=tuple(spec['colour']),**kit.lens_values(lens))
            dots.render(gl.POINTS,vertices=surface.n)
            target.depth_mask=True
            self.ctx.disable(gl.BLEND)
