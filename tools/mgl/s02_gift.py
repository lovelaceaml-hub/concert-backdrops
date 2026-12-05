"""A gardener gives a long-stem rose to a visitor."""
import math

import numpy as np
import moderngl as gl

import kit
from s02_anatomy import extremities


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
float ridge(float v){
    float width=max(.065,fwidth(v)*.60);
    return (1.-smoothstep(.018,.018+width,abs(fract(v+.5)-.5))) / (1.+width);
}
void main(){
    if(reflecting>.5 && p.y<plane+.018) discard;
    vec3 normal=N*inversesqrt(max(dot(N,N),.0001));
    vec3 view=normalize(eye-p);
    float facing=abs(dot(view,normal)), rim=pow(1.-min(facing,1.),2.6);
    float flute=uv.x*14.+1.5*sin(uv.y*4.1+.21*float(part));
    float threads=ridge(flute)+.24*ridge(uv.y*14.+2.4*sin(uv.x*8.+uv.y));
    vec2 cell=vec2(flute,uv.y*33.);
    vec2 d=abs(fract(cell)-.5);
    float seed=fract(sin(dot(floor(cell),vec2(23.17,97.23)))*1834.473);
    float pearl=(1.-smoothstep(.06,.24+min(.12,length(fwidth(cell))*.25),length(d)))
                *smoothstep(.66,.96,seed)*(.65+.35*cos(t*1.4+seed*16.));
    int joint=part%16;
    bool first=part<16||part==33||part==35;
    vec3 dye=first?vec3(.36,.10,.075):vec3(.16,.105,.30);
    float thread=.33;
    if(joint==1 || joint==2 || joint==3 || joint==6 || joint==9){
        dye=first?vec3(.24,.088,.042):vec3(.22,.12,.16);thread=.12;
    }
    if(part==33||part==34){dye=first?vec3(.34,.16,.10):vec3(.21,.14,.38);thread=.16;}
    if(part==35||part==36){dye=vec3(.115,.05,.036);thread=.071;}
    if(part==32) dye=mix(vec3(.09,.35,.12),vec3(.95,.045,.094),smoothstep(.43,.50,uv.y));
    vec3 key=normalize(vec3(-.7,.48,.76));
    vec3 col=dye*(.20+.91*max(dot(normal,key),0.));
    vec3 flame=first?vec3(1.45,.68,.285):vec3(1.10,.72,1.08);
    float leaf=.5+.5*cos(12.56*uv.x-5.*uv.y);
    float contour=pow(1.-min(facing,1.),3.4);
    col+=flame*(.49*contour+.095*threads*(.4+.6*leaf))*(.83+.17*level);
    col+=flame*.09*pow(max(0.,dot(normal,normalize(view+key))),17.);
    col+=mix(dye,vec3(1.,.80,.52),.35)*(thread*threads+.46*rim);
    col+=vec3(1.15,.86,.53)*pearl*(.42+.41*level);
    if(part!=32){
        // Dark silk supplies the weight; the moving surface constellation carries the outline.
        float opening=.5+.5*sin(uv.x*15.+sin(uv.y*11.))*cos(13.*uv.y+.3*sin(7.*uv.x));
        if(facing>.49 && opening>.8) discard;
        col=.060*col+vec3(.020,.010,.009)+flame*(.061*contour+.018*threads);
    }
    o=vec4(clamp(col*visibility,0.,24.),max(depth,.05));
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


def surface_stars(mesh,count=58000):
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
    # Profile radii are in metres; y is fractional along the moving bone.
    torso = [(.135,0),(.16,.14),(.128,.37),(.184,.70),(.224,.79),(.21,.87),(.158,.94),(.085,1)]
    neck = [(.078,0),(.067,.45),(.075,1)]
    skull = [(.045,0),(.083,.09),(.115,.29),(.136,.49),(.14,.70),(.11,.87),(.005,1)]
    leg = [(.072,0),(.087,.19),(.070,.63),(.056,1)]
    shin = [(.034,-.055),(.061,.045),(.070,.28),(.058,.49),(.035,1)]
    arm = [(.042,-.075),(.069,.015),(.076,.13),(.067,.24),(.048,.53),(.038,1)]
    forearm = [(.02,-.045),(.041,.016),(.050,.18),(.035,.75),(.027,1)]
    hand = [(.033,0),(.040,.33),(.030,.73),(.008,1)]
    foot = [(.048,0),(.075,.32),(.066,.72),(.023,1)]
    nose = [(.026,0),(.023,.49),(.011,1)]
    profiles = [torso,neck,skull,nose,arm,forearm,hand,arm,forearm,hand,leg,shin,foot,leg,shin,foot]
    pieces = extremities(offset)
    for i,profile in enumerate(profiles):
        if i in (2,3,6,9): continue
        mesh=kit.lathe([profile], around=24, mat=offset+i)
        if i==0:
            mesh[0][:,2]*=.66
        pieces.append(mesh)
    # An apron dress for the visitor and a buttoned gardener's coat. Both
    # have a weighted hem and move from the pelvis with the actor's bow.
    tailor = 33 if offset == 0 else 34
    hem = -.89 if offset == 0 else -1.41
    profile=[(.23 if offset==0 else .32,hem),(.245 if offset==0 else .327,hem+.035),
             (.221 if offset==0 else .266,hem*.56),(.198,-.20),(.16,.10)]
    cloth=kit.lathe([profile],around=54,mat=tailor,
       bump=lambda a,y,r:r*(1.+.055*np.cos(12*a+.5*y)*(1-y/2)))
    cloth[0][:,2]*=.76
    pieces.append(cloth)
    for side in (-1,1):
        pieces.append(kit.tube([(side*.057,1.0,.065),(side*.093,.91,.100),
                                (side*.112,.79,.115),(side*.026,.58,.126)],.008,6,tailor))
    for y in (.51,.35,.19):
        pieces.append(kit.tube([(-.017,y,.146),(.015,y,.145)],.008,6,tailor))
    # A separate hair cap leaves the forehead, ears and nose in the light.
    angles=np.linspace(0,2*math.pi,35)
    band=np.linspace(0,1,12)[:,None]
    low=.30+.42*(.5+.5*np.cos(angles))**2
    h=low+band*(1.045-low)
    radius=.151*np.sqrt(np.maximum(0.,1.-((h-.52)/.533)**2))
    scalp=np.stack([radius*np.sin(angles),h,radius*np.cos(angles)],-1)
    pieces.append(kit.sheet(scalp,35 if offset==0 else 36))
    # A crown of fine strands follows the vault and frames the face. The line
    # stays broken in front so the head turn reads against the other carrier.
    hair=[(.88,.105),(.78,.134),(.70,.145),(.61,.149),(.50,.144)]
    for angle in np.linspace(.59,2*math.pi-.59,18):
        strand=[(r*math.sin(angle+.14*(1-h)),h,r*math.cos(angle+.14*(1-h)))
                for h,r in hair]
        pieces.append(kit.tube(strand,.0048,5,35 if offset==0 else 36))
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
