"""A gardener gives a long-stem rose to a visitor."""
import math

import numpy as np
import moderngl as gl

import kit


VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat;
uniform mat4 vp, bones[33]; uniform float plane, reflecting;
out vec3 p,N; out vec2 uv; out float depth; flat out int part;
void main(){
    part=int(mat+.5); int joint=part==33?0:(part==34?16:(part==35?2:(part==36?18:part))); mat4 bone=bones[joint];
    p=(bone*vec4(pos,1.)).xyz; N=mat3(bone[0].xyz,normalize(bone[1].xyz),bone[2].xyz)*nrm; uv=st;
    vec3 q=p; if(reflecting>.5) q.y=2.*plane-q.y;
    gl_Position=vp*vec4(q,1.); depth=gl_Position.w;
}
"""
FRAG = """#version 330
in vec3 p,N; in vec2 uv; in float depth; flat in int part;
uniform vec3 eye; uniform float t,level,visibility,plane,reflecting;
out vec4 o;
void main(){
    if(reflecting>.5 && p.y<plane+.018) discard;
    vec3 normal=normalize(N);
    float facing=clamp(abs(dot(normalize(eye-p),normal)),0.,1.);
    vec3 key=normalize(vec3(-.7,.48,.76));
    vec3 tint=part<16?vec3(1.0,.66,.48):vec3(.76,.64,1.0);
    float drift=.94+.06*sin(uv.y*7.-t*.64);
    vec3 col=tint*(.30+.29*(1.-facing))*drift+vec3(1.,.94,.85)*pow(1.-facing,2.6)*1.6;
    if(part==32){
        vec3 dye=mix(vec3(.09,.35,.12),vec3(.95,.045,.094),smoothstep(.43,.50,uv.y));
        col=dye*(.35+.90*max(dot(normal,key),0.))+.12*pow(1.-facing,2.);
    }
    o=vec4(col*visibility*(.86+.14*level),max(depth,.05));
}
"""

STAR_VERT = """#version 330
in vec3 at,nrm; in float region,seed;
uniform mat4 vp,bones[33]; uniform vec3 eye;
uniform float time,reflecting,plane,pixels,visibility;
out vec3 tint; out float power,ray,depth;
void main(){
    int part=int(region+.5);
    int joint=part==33?0:(part==34?16:(part==35?2:(part==36?18:part)));
    mat4 m=bones[joint];
    vec3 norm=normalize(mat3(m[0].xyz,normalize(m[1].xyz),m[2].xyz)*nrm);
    vec3 p=(m*vec4(at,1.)).xyz+norm*.003;
    vec3 view=normalize(eye-p);
    float front=dot(view,norm),rim=pow(1.-clamp(abs(front),0.,1.),2.15);
    float edge=(part==33||part==34)?1.-smoothstep(.04,.14,abs(at.y-(part==33?-.89:-1.41))):0.;
    bool hand=part%16==6||part%16==9;
    float detail=hand?.76:edge;
    float tw=.78+.22*cos(time*(.9+seed*.7)+seed*41.);
    power=visibility*(.075+1.36*rim+.74*detail)*(.45+.67*seed)*tw;
    ray=smoothstep(.990,.999,seed)*max(rim,detail);
    tint=mix(vec3(.92,.52,.22),vec3(1.0,.93,.77),smoothstep(.22,.90,seed+.24*rim));
    if(part>=16 && part<=31 || part==34 || part==36)
        tint=mix(vec3(.76,.51,.35),vec3(1.,.97,.84),smoothstep(.25,.93,seed+.21*rim));
    if(reflecting>.5)p.y=2.*plane-p.y;
    gl_Position=vp*vec4(p,1.);depth=gl_Position.w;
    // Move the luminous grain a hair above its occluding fabric.
    gl_Position.z-=.000015*gl_Position.w;
    gl_PointSize=clamp(pixels/max(.1,depth)*(.0038+.0045*seed+.023*ray),1.2,34.);
}
"""
STAR_FRAG = """#version 330
in vec3 tint; in float power,ray,depth; out vec4 o;
void main(){
    vec2 p=2.*gl_PointCoord-1.;float r=length(p);
    float core=1.-smoothstep(.03,.94,r);
    float arms=exp(-22.*min(abs(p.x),abs(p.y)))*exp(-2.6*r)*ray;
    o=vec4(tint*power*(1.9*core*core+3.1*arms),max(.05,depth));
}
"""


def surface_stars(mesh,count=2600):
    """Area-sample the clothed actors in rest space; points keep their bones and never reseed."""
    v,faces=mesh
    faces=faces[v[faces[:,0],8]!=32]
    pts=v[faces,:3].copy()
    mat=np.rint(v[faces[:,0],8]).astype(int)
    # y is normalized per articulated segment; restore its metric for fair sampling.
    scales=np.array([.54,.097,.27,.06,.28,.25,.112,.28,.25,.112,.42,.41,.165,.42,.41,.165])
    yscale=scales[np.minimum(mat,31)%16]
    yscale=np.where(np.isin(mat,[33,34]),.54,yscale)
    yscale=np.where(np.isin(mat,[35,36]),.27,yscale)
    pts[:,:,1]*=yscale[:,None]
    area=np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)
    area*=np.where(np.isin(mat,[6,9,22,25]),2.8,1.)
    rng=np.random.default_rng(3277)
    chosen=faces[rng.choice(len(faces),size=count,p=area/area.sum())]
    a,b=rng.random((2,count))
    a=np.sqrt(a)
    bary=np.column_stack((1.-a,a*(1.-b),a*b))
    samples=(v[chosen,:6]*bary[:,:,None]).sum(axis=1)
    return np.column_stack((samples,v[chosen[:,0],8],rng.random(count))).astype('f4')


def body_mesh(offset):
    # One continuous chest profile, a blank ovoid head and plain mitten hands.
    torso = [(.004,-.49),(.133,-.465),(.218,-.40),(.218,-.34),(.208,-.14),
             (.187,.43),(.188,.70),(.178,.84),(.143,.95),(.084,1.02),(.004,1.065)]
    neck = [(.046,-.16),(.056,.18),(.056,.69),(.036,1.15)]
    skull = [(.012,-.04),(.068,.06),(.102,.25),(.116,.48),(.109,.69),(.078,.86),(.004,.94)]
    leg = [(.044,-.08),(.079,.12),(.072,.52),(.048,1.11)]
    shin = [(.040,-.10),(.053,.17),(.050,.48),(.032,1.13)]
    arm = [(.033,-.13),(.061,.07),(.061,.25),(.047,.63),(.036,1.12)]
    forearm = [(.029,-.12),(.043,.19),(.038,.62),(.027,1.10)]
    hand = [(.016,-.12),(.031,.18),(.041,.48),(.030,.74),(.004,1.02)]
    foot = [(.027,-.12),(.057,.29),(.047,.67),(.004,1.03)]
    profiles = [torso,neck,skull,None,arm,forearm,hand,arm,forearm,hand,leg,shin,foot,leg,shin,foot]
    pieces = []
    for i,profile in enumerate(profiles):
        if profile is not None:
            mesh=kit.lathe([profile], around=32, mat=offset+i)
            if i==0:
                mesh[0][:,2]*=.67
            pieces.append(mesh)
    return kit.join(pieces)


def transform(start, end, facing):
    start, end = np.asarray(start), np.asarray(end)
    axis = end-start
    side = np.cross(kit.unit(axis), facing)
    if np.linalg.norm(side)<.05:
        side = np.cross(kit.unit(axis), [0,1,0])
    side=kit.unit(side)
    front=np.cross(side,kit.unit(axis))
    matrix=np.eye(4)
    matrix[:3,:]=np.column_stack((side,axis,front,start))
    return matrix.T


def flower():
    """A thornless stem, two folded leaves and fluted petals wound around a heart."""
    pieces = [kit.tube([(0,-.18,0),(.012,.13,.004),(.022,.32,0),(.012,.48,-.01)], .009, 8, 32)]
    for sign in (-1,1):
        a = np.linspace(0,1,15)[:,None]
        u = np.linspace(-1,1,11)[None,:]
        x = sign*(.008+.14*a) + 0*u
        y = .24 + .081*a + .022*(1-u*u)*np.sin(math.pi*a)
        z = .006+.060*u*np.sin(math.pi*a) + .012*a
        pieces.append(kit.sheet(np.stack((x,y,z),-1),32))
    theta = math.pi*(3-math.sqrt(5))
    v = np.linspace(0,1,16)[:,None]
    u = np.linspace(-1,1,18)[None,:]
    for i in range(23):
        q=(i+1)/23
        radius=.014+(.033+.089*q)*v**1.2+.025*u*u*v*v
        angle=i*theta+.81*u*np.maximum(v,.003)**.48+.37*(1-v)
        y=.435+(.13+.025*q)*v-.047*q*v**3-.032*u*u*v*v
        xyz=np.stack([.012+radius*np.cos(angle),y,-.01+radius*np.sin(angle)],-1)
        uv=np.stack(np.broadcast_arrays((u+1)/2,.54+.4*v),-1)
        pieces.append(kit.sheet(xyz,32,uv=uv))
    return kit.join(pieces)


def pose(t,anchor):
    offer=kit.smooth(49.2,55.6,t)
    accept=kit.smooth(54.9,58.2,t)
    release=kit.smooth(57.6,61.6,t)
    bow=kit.smooth(59.8,62.5,t)*(1-kit.smooth(63.8,67.2,t))
    settle=kit.smooth(65,68,t)
    gift=np.array([-.56+.52*offer+.44*release,1.12+.20*offer-.07*release-.12*bow,.21])
    matrices=[]
    for actor in (0,1):
        side=1 if actor==0 else -1
        x=side*(-.88+.055*(offer if actor==0 else accept))
        breath=.008*math.sin(t*1.25+actor)
        lean=.15*offer*(1-release) if actor==0 else .095*accept+.12*bow
        hip=np.array([x,.88+breath-.045*bow*actor,0.])
        shoulder=hip+[side*lean,.54-.131*bow*actor,.110*bow*actor]
        direction=side*(.65+.40*offer+.16*bow*actor-.30*settle)
        facing=np.array([math.sin(direction),0.,math.cos(direction)])
        head=shoulder+[0,.097,0]
        tip=head+[side*(.014+.093*bow*actor),.27-.045*bow*actor,.059*bow*actor]
        nose=head+(tip-head)*.43+facing*.108
        segments=[(hip,shoulder),(shoulder,head),(head,tip),(nose,nose+facing*.06)]
        for arm in (-1,1):
            root=shoulder+[arm*.176,-.075,0]
            rest=hip+[arm*.235,-.10,.12]
            if arm==side:
                holding=1-release if actor==0 else accept
                wrist=rest*(1-holding)+(gift+[side*-.03,0,.005])*holding
            else:
                wrist=rest+facing*(.09+.10*bow*actor)+[0,.32*bow*actor,.03]
            elbow=(root+wrist)*.5+[arm*.08,-.125,.053]
            segments.extend([(root,elbow),(elbow,wrist),(wrist,wrist+[side*.090,-.042,.052])])
        for leg in (-1,1):
            thigh=hip+[leg*.085,0,0]
            ankle=np.array([x+leg*.115,.075,leg*.06])
            knee=(ankle+thigh)*.5+[0,0,.08+.034*bow*actor]
            segments.extend([(thigh,knee),(knee,ankle),(ankle,ankle+facing*.165+[0,-.05,0])])
        matrices.extend(transform(a+anchor,b+anchor,facing) for a,b in segments)
    matrices.append(transform(anchor+gift,anchor+gift+[.11*(offer-release),1,.02],[0,0,1]))
    return np.asarray(matrices,'f4')


class FlowerGift:
    def __init__(self, stage, settings):
        self.anchor=np.asarray(settings["anchor"])
        self.program=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        model=kit.join([body_mesh(0),body_mesh(16),flower()])
        self.mesh=stage.mesh(self.program,model)
        self.stars_program=stage.ctx.program(vertex_shader=STAR_VERT,fragment_shader=STAR_FRAG)
        stars=surface_stars(model)
        self.star_count=len(stars)
        self.stars=stage.ctx.vertex_array(self.stars_program,[
            (stage.ctx.buffer(stars.tobytes()),'3f 3f 1f 1f','at','nrm','region','seed')])
        self.stage=stage

    def draw(self,t,view,mirror,level,pixels):
        # A long entrance and exit take place outside the close shot.
        visibility=float(kit.smooth(35,42,t)*(1-kit.smooth(91,104,t)))
        if visibility>.001:
            joints=pose(t,self.anchor)
            kit.put(self.program, **view, t=t, level=level, visibility=visibility,
                    bones=joints, reflecting=float(mirror<0), plane=0.)
            self.mesh.render()
            ctx=self.stage.ctx
            ctx.enable(gl.BLEND|gl.PROGRAM_POINT_SIZE)
            ctx.blend_func=(gl.ONE,gl.ONE,gl.ZERO,gl.ONE)
            ctx.fbo.depth_mask=False
            kit.put(self.stars_program,**view,time=t,bones=joints,reflecting=float(mirror<0),
                    plane=0.,pixels=pixels,visibility=visibility)
            self.stars.render(gl.POINTS,vertices=self.star_count)
            ctx.fbo.depth_mask=True
            ctx.disable(gl.BLEND)
