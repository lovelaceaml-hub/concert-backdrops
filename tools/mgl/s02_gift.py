"""A gardener gives a long-stem rose to a visitor."""
import math

import numpy as np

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
    o=vec4(clamp(col*visibility,0.,24.),max(depth,.05));
}
"""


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
        self.mesh=stage.mesh(self.program, kit.join([body_mesh(0),body_mesh(16),flower()]))

    def draw(self,t,view,mirror,level):
        # A long entrance and exit take place outside the close shot.
        visibility=float(kit.smooth(35,42,t)*(1-kit.smooth(91,104,t)))
        if visibility>.001:
            kit.put(self.program, **view, t=t, level=level, visibility=visibility,
                    bones=pose(t,self.anchor), reflecting=float(mirror<0), plane=0.)
            self.mesh.render()
